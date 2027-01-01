"""Adapter of the existing studio runner to its parallel DAG scheduler.

No subprocess implementation and no separate release path. Caller supplies:
* already validated project stages/definitions and registered source/code IDs;
* same runner blockers, views, logging and gateset callbacks;
* a nonblocking one-process backend (start/poll/cancel must enforce process
  group isolation, input read-only and attempt-only writes, media/provider
  permission and actual resource quota).
All filesystem publication and gate callbacks are serial on coordinator thread.
The adapter uses the existing Manifest transaction, lineage receipt and seal.
The backend must not mutate manifest, OUT aliases, the immutable registered
files, or other attempt directories. File rechecks detect changes, not an OS
sandbox; a real backend must enforce this before parallel mode is enabled.

Minimal run.py integration (keep serial mode until non-media integration passes):
1. Run existing load(), register source/given/code closure and gate given
   artifacts first. Build manager.plan_from_validated_project with actual
   source_ids, code_ids and explicit per-stage resource/capability requirements;
   construct D.Stage from its jobs. Preserve existing lineage.required checks
   for undeclared reads, including script-side implicit file reads.
2. direct_inputs maps each raw stage's declared needs to actual given/source IDs
   or dependency receipt output IDs, plus its exact code closure. No registration
   inside that callback. Existing blockers/views/log closures pass directly.
3. gate_outputs(st,ids,prepared) calls existing gateset.run_gates with the
   same Ctx/root/project/manifest and real current witness; source/replay gates
   needing a rerun must use a separately authorized isolated backend attempt.
   Never invent a rerun result. Gate callback is serial, not a worker.
4. Supply a backend that actually constrains one process group, timeouts,
   immutable inputs/private write directories, provider authorization and
   quota; no backend is supplied by this module. Use the caller's existing
   OUT/.staging/runId-PID root. Existing logging supplies RAN for lineage.
5. Run D.Scheduler(...,Adapter(...)).run(resume=manager.scheduler_receipts()
   if manager present, ...). Translate states/receipts into existing run report.
   Retain normal lineage/accountability/obligations/release checks and owner
   signatures. Any fatal/uncertain or nonterminal state blocks release.
   Do not sweep unproven live versions or bypass worker/capability controls.

The pure regression backend creates only text fixtures. Actual process sandbox,
media compatibility, real rerun/gate wiring and throughput are NOT certified
by these tests.
"""
from dataclasses import dataclass,field
from pathlib import Path
import datetime,json,os,re,shutil,stat,sys,time
ROOT=Path(__file__).resolve().parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
import dag_scheduler as D
import manager as M
import lineage
import gateset
import run as RUN
import policy as PL

class AdapterError(ValueError):pass
def need(ok,why):
    if not ok:raise AdapterError(why)
def now():return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def clean(path):
    if Path(path).exists():RUN.rm(Path(path))

@dataclass(frozen=True)
class Launch:
    attempt_id:str
    stage_id:str
    command:tuple[str,...]
    cwd:Path
    output:Path
    input_file:Path
    view:Path
    input_sha256:str
    deadline:float
    resources:tuple[tuple[str,int],...]
    claim_id:str|None
    definition_sha256:str
    outputs:tuple[tuple[str,str],...]
    guard_refs:tuple[D.Ref,...]=()

@dataclass(frozen=True)
class Exit:
    """Backend must return only an actual terminal, reaped worker."""
    returncode:int
    reaped:bool
    detail:str=''
    def __post_init__(self):
        need(type(self.returncode) is int and type(self.reaped) is bool and isinstance(self.detail,str),'invalid worker exit')

@dataclass
class Prepared:
    attempt:D.Attempt
    path:Path
    output:Path
    input_file:Path
    view:Path
    inputs:tuple[str,...]
    draft:bool
    serial_key:str
    command:tuple[str,...]
    cwd:Path
    started:str
    input_hash:str
    aliases:dict
    claim:dict|None=None
    exit:Exit|None=None
    handle:object=None
    outcome:str='PREPARED'
    published:tuple[D.Ref,...]=field(default_factory=tuple)
    prior_outputs:dict=field(default_factory=dict)

@dataclass(frozen=True)
class Handle:
    attempt_id:str
    worker:object

def stable_inputs(m,ids):
    return M.read_tree(m,ids)

class Adapter:
    def __init__(self,*,manifest,project,home,out,staging,run_id,stages,requirements,
                 direct_inputs,blockers,gate_outputs,views,log,backend,
                 manager=None,worker_for=None,terminal_evidence=None,accounting_for=None,
                 clock=time.monotonic,cancelled=lambda:False,policy=None,
                 witness=None,guard_inputs=None,guard_blockers=None,preclaimed=None,definition_context=None):
        self.m=manifest;self.project=project;self.home=Path(home);self.out=Path(out).resolve();self.staging=Path(staging).resolve();self.run_id=run_id
        self.stages={s.id:s for s in stages};self.raw={s['id']:s for s in project['stages'] if 'run' in s};self.req=requirements
        self.direct_inputs=direct_inputs;self.blockers=blockers;self.gate_outputs=gate_outputs;self.views=views;self.log=log;self.backend=backend
        self.manager=manager;self.worker_for=worker_for;self.terminal_evidence=terminal_evidence;self.accounting_for=accounting_for
        self.preclaimed=dict(preclaimed or {});self.definition_context=definition_context
        need(not self.preclaimed or manager is not None,'preclaimed handoff requires durable manager')
        need(all(k in self.stages and type(v) is dict and set(v)=={'claim_id','journal_head'} and D.token(v['claim_id']) and D.sha(v['journal_head']) for k,v in self.preclaimed.items()),'invalid independently pinned handoff roster')
        if definition_context is not None:need(manager is not None and type(definition_context) is dict and set(definition_context)=={'scope_sha256','config_sha256'} and all(D.sha(v) for v in definition_context.values()),'exact production desk definition context required')
        self.clock=clock;self.cancelled=cancelled;self.policy=PL.POLICY if policy is None else policy
        self.witness=witness or (lambda:gateset.witness(self.m))
        self.guard_inputs=guard_inputs or (lambda z,deps,ids:ids)
        self.guard_blockers=guard_blockers or (lambda ids,kinds,allids:self.blockers(allids,kinds))
        self.prepared={};self.active={};self.dependencies={};self.stage_plans={}
        need(self.m.root.resolve()==self.out and self.staging.parent==self.out/'.staging' and self.staging.is_dir(),'runner must provide its private staging root under OUT/.staging')
        need(self.staging.name==f'{run_id}-{os.getpid()}','staging directory must be this existing runner identity/PID')
        need(re.fullmatch('[A-Za-z0-9]{8,64}',run_id or '') is not None,'runner run identity must be exact plain token')
        need(set(self.stages)==set(self.raw)==set(requirements),'exact validated command stage and resource definition roster required')
        need(M.digest(self.policy)==M.digest(PL.POLICY),'adapter must use same current runner policy as lineage')
        if manager is not None:
            need(callable(worker_for) and callable(terminal_evidence),'durable manager requires worker identity and terminal/reap evidence adapter')
            need(Path(manager.manifest_path).resolve()==Path(self.m.path).resolve() and self.m.project==project['name'] and M.digest(manager.policy)==M.digest(self.policy),'foreign manager manifest/project/current policy')

        for sid,s in self.stages.items():
            z=self.raw[sid];q=requirements[sid]
            definition=M.digest(dict(project=project['name'],stage=z,requirements=q))
            if self.definition_context is not None:definition=M.digest([definition,self.definition_context['config_sha256'],self.definition_context['scope_sha256']])
            need(s.definition_sha256==definition,'stage definition differs from actual validated runner command '+sid)
            need(s.diagnostic==bool(z.get('diagnostic')) and s.max_attempts==1+z.get('retries',1) and s.timeout==z.get('timeout',3600),'stage execution policy differs '+sid)
            need(dict(s.resources)==q['resources'] and [(o.id,o.path) for o in s.outputs]==[(o['id'],o['path']) for o in z['makes']],'stage outputs/resources differ '+sid)
            need(set(s.needs)=={x for x in z.get('needs',[]) if x in self.raw},'DAG differs from validated runner stage')
        self.aliases={o['id']:o['path'] for s in self.raw.values() for o in s['makes']}
    def reload(self):self.m._load()
    def get_inputs(self,s,deps):
        # Runner callback resolves only actual registered direct stage inputs
        # including code closure; no writes/registers in this callback.
        ids=self.direct_inputs(self.raw[s.id],deps)
        need(isinstance(ids,(tuple,list)) and len(set(ids))==len(ids) and all(isinstance(i,str) for i in ids),'bad actual runner input roster')
        # Existing lineage command reader is the authority for declared
        # source/code closure and {out} path reads. Refuse a parallel worker
        # with hidden mutable/public path dependencies rather than inventing
        # a registration or assuming an input from its command text.
        paths={os.path.normpath(p):i for i,p in self.aliases.items()}
        given={}
        for i,a in self.m.d['artifacts'].items():
            if Path(a['path']).parts[:1]!=('.store',):given.setdefault(self.m.file(i).resolve(),set()).add(i)
        scripts,reads=lineage.command_reads(self.raw[s.id],self.home,paths,given)
        need(all(lineage.source_id(p,self.home) in ids for p in scripts),'registered direct code closure omitted from stage')
        need(all(i is not None and i in ids for _,i in reads),'command reads a file outside exact declared direct inputs')
        return tuple(sorted(ids))
    def _snapshot(self,s,deps):
        ids=self.get_inputs(s,deps)
        # Scheduler receipts must retain their full exact dependency closure,
        # even when the worker receives only selected direct artifact IDs.
        # Guard-only siblings are not worker aliases, inputs or direct parents.
        guard_ids=self.guard_inputs(self.raw[s.id],deps,ids)
        refs=stable_inputs(self.m,tuple(dict.fromkeys([*ids,*guard_ids,*[r.id for d in deps.values() for r in (*d.outputs,*d.snapshot.refs)]])))
        if self.manager is not None:
            # The ordinary Manager is the authority for current human review,
            # independently resolved findings and exact late sound scope. A
            # bare policy/definition key silently omits that authority. Use
            # its data-only snapshot replay, never another claimed receipt.
            _,q=self.manager.load()
            need(q['plan']['project']==self.m.project and q['plan']['policy_sha256']==M.digest(self.policy)==M.digest(self.manager.policy) and q['jobs'][s.id][0]==s,'manager project/policy/definition changed')
            live=self.manager.manifest(q['plan']['project'])
            need(live.d==self.m.d and Path(live.trust).resolve()==Path(self.m.trust).resolve(),'manager/adapter exact current manifest and trust differ')
            need(all(q['receipts'].get(i)==r for i,r in deps.items()),'foreign/stale scheduler dependency receipt')
            expected=self.manager.stage_snapshot(live,q,s.id,extra_refs=refs)
            need(expected.refs==tuple(sorted(refs.values())),'manager and adapter exact data/guard closure differs')
            snap=D.check_snapshot(s,expected,deps)
        else:
            key=M.digest({'policy':M.digest(self.policy),'definition':s.definition_sha256})
            snap=D.check_snapshot(s,D.Snapshot(tuple(refs.values()),key),deps)

        return snap,ids
    def snapshot(self,stage,dependencies):
        self.reload();snap,ids=self._snapshot(stage,dependencies)
        self.dependencies[stage.id]=dict(dependencies)
        self.stage_plans[stage.id]=(snap,ids)
        return snap
    def _draft(self,z,ids):
        p=self.guard_blockers(ids,[o['kind'] for o in z['makes']],self.guard_inputs(z,self.dependencies.get(z['id'],{}),ids))
        need(isinstance(p,list),'runner blocker callback must report findings')
        need(not p or bool(z.get('diagnostic')),'runner input gates blocked: '+str(p[:3]))
        return bool(z.get('diagnostic')) or bool(p)
    def _guard_ids(self,z,ids):
        return tuple(i for i in self.guard_inputs(z,self.dependencies.get(z['id'],{}),ids) if i not in ids)
    def _key(self,z,ids,draft):
        A=self.m.d['artifacts']
        refs=lambda roster:[dict(id=i,fp=A[i]['fp'],version=A[i]['version'],sha256=A[i]['sha256']) for i in roster]
        return lineage.key_of(z,dict(draft=draft,parents=refs(ids),guard_parents=refs(self._guard_ids(z,ids))))
    def _inputs_json(self,ids):
        A=self.m.d['artifacts'];return {i:dict(version=A[i]['version'],fingerprint=A[i]['fp'],sha256=A[i]['sha256'],path=str(self.m.file(i).resolve()),kind=A[i]['kind'],draft=bool(A[i].get('draft')),draws=A[i].get('draws'),parents=A[i]['parents'],**(dict(guard_parents=A[i]['guard_parents']) if A[i].get('guard_parents') else {})) for i in ids}
    def prepare(self,t):
        need(t.stage.id in self.raw and t.id not in self.prepared,'foreign or duplicate attempt')
        s=t.stage;z=self.raw[s.id];self.reload()
        deps=self.dependencies.get(s.id,{})
        snap,ids=self._snapshot(s,deps)
        need(snap==t.snapshot and t.key==D.key(s,snap),'attempt exact input snapshot differs before launch')
        need(self.clock()<t.deadline and not self.cancelled(),'attempt cancelled or timed out before launch')
        draft=self._draft(z,ids);k=self._key(z,ids,draft)
        folder=self.staging/('attempt-'+t.id);need(not folder.exists(),'attempt folder collision');folder.mkdir(mode=0o700)
        output=folder/'work';output.mkdir();view=folder/'view';view.mkdir();ip=folder/'inputs.json'
        aliases={}
        # Only actual dependency outputs get immutable symlink aliases, no
        # mutable public OUT link, no unrelated sibling output directories.
        for r in snap.refs:
            if r.id not in self.aliases or r.id not in ids:continue
            alias=view/self.aliases[r.id];target=self.m.file(r.id).resolve()
            rec=self.m.d['artifacts'][r.id]
            need(Path(rec['path']).parts[:1]==('.store',) and not target.is_symlink(),'dependency view requires sealed registered output '+r.id)
            need(not stat.S_IMODE(target.stat().st_mode)&0o222,'dependency output not read only')
            alias.parent.mkdir(parents=True,exist_ok=True);os.symlink(str(target),alias);aliases[str(alias.relative_to(view))]=str(target)
        for d,_,_ in os.walk(view,topdown=False):os.chmod(d,0o555)
        ip.write_bytes(M.canonical(self._inputs_json(ids)));os.chmod(ip,0o444);h=M.AC.sha(ip.read_bytes())
        def fmt(x):return x.replace('{py}',sys.executable).replace('{root}',str(RUN.R)).replace('{stage}',str(output)).replace('{inputs}',str(ip)).replace('{out}',str(view))
        # Raw literal public OUT references are unsupported in parallel mode.
        need(not any(str(self.out) in x for x in z['run']),'command directly reads/writes public OUT rather than attempt view')
        cmd=tuple(fmt(x) for x in z['run']);cwd=(RUN.R/z.get('cwd','.')).resolve()
        need(cmd[0]==sys.executable and cwd.is_dir() and RUN.inside(cwd,(RUN.R,)),'worker command/cwd not existing validated Python workflow')
        p=Prepared(t,folder,output,ip,view,ids,draft,k,cmd,cwd,now(),h,aliases)
        p.prior_outputs=self.output_versions(s)
        self.prepared[t.id]=p
        return p
    def start(self,t):
        try:
            p=self.prepare(t)
            launch_deadline=t.deadline
            if self.manager is not None:
                ns=max(1,int((t.deadline-self.clock())*1e9));who=self.worker_for(t.stage)
                handoff=self.preclaimed.get(t.stage.id)
                if handoff:
                    # Never replace a rejected/consumed external claim by a
                    # new claim silently. BEGIN is a one-time durable CAS.
                    p.claim=self.manager.begin(handoff['claim_id'],who,t.id,t.snapshot,t.stage.definition_sha256,ns,prior_head=handoff['journal_head'])
                    self.preclaimed.pop(t.stage.id)
                else:
                    p.claim=self.manager.claim(t.stage.id,who,t.snapshot,ns,retry_stale=True)
                    p.claim=self.manager.begin(p.claim['claim_id'],who,t.id,t.snapshot,t.stage.definition_sha256,ns)
                launch_deadline=min(launch_deadline,self.clock()+max(0,(p.claim['begin']['deadline_ns']-self.manager.clock())/1e9))
            launch=Launch(t.id,t.stage.id,p.command,p.cwd,p.output,p.input_file,p.view,p.input_hash,launch_deadline,tuple(sorted(t.stage.demand().items())),p.claim['claim_id'] if p.claim else None,t.stage.definition_sha256,tuple((o.id,o.path) for o in t.stage.outputs),tuple(r for r in t.snapshot.refs if r.id in self._guard_ids(self.raw[t.stage.id],p.inputs)))
            need(self.clock()<launch_deadline and not self.cancelled(),'attempt cancelled or timed out before backend start')
        except (Exception,SystemExit) as e:
            # No backend process has been invoked yet. Cleanup via scheduler
            # discard (including any completed manager claim).
            if t.id in self.prepared:self.prepared[t.id].exit=Exit(-1,True,'refused before launch')
            else:clean(self.staging/('attempt-'+t.id))
            raise D.LaunchRejected(str(e)) from e
        try:
            h=self.backend.start(launch)
        except D.LaunchRejected:
            p.exit=Exit(-1,True,'backend refused without surviving process');raise
        except SystemExit as e:raise AdapterError('backend launch state uncertain: '+str(e)) from e
        need(h is not None,'backend returned no provable process handle')
        need(not any(h is a or (type(h) in (int,str) and type(a) is type(h) and h==a) for a in self.active.values()),'backend returned duplicate live process handle')
        p.handle=h;self.active[t.id]=h;p.outcome='RUNNING';return Handle(t.id,h)
    def _validate(self,p):
        need(p.path.parent==self.staging and p.path.resolve()==p.path and p.path.is_dir() and not p.path.is_symlink(),'attempt root replaced or escaped')
        need(all(x.resolve()==x for x in (p.output,p.input_file,p.view)),'attempt path traverses a symlink')
        need(p.input_file.is_file() and not p.input_file.is_symlink() and p.input_file.stat().st_nlink==1 and M.AC.sha(p.input_file.read_bytes())==p.input_hash,'attempt input snapshot altered')
        need(not stat.S_IMODE(p.input_file.stat().st_mode)&0o222,'attempt input snapshot writable')
        need(p.output.is_dir() and not p.output.is_symlink() and p.view.is_dir() and not p.view.is_symlink() and not stat.S_IMODE(p.view.stat().st_mode)&0o222,'attempt output/view not safe directories')
        view={}
        for f in p.view.rglob('*'):
            if f.is_symlink():view[str(f.relative_to(p.view))]=os.readlink(f)
            else:need(f.is_dir() and not stat.S_IMODE(f.stat().st_mode)&0o222,'unexpected or writable dependency view entry')
        need(view==p.aliases,'dependency view was altered')
        need(not (p.output/lineage.RECEIPT).exists(),'worker tried to write reserved lineage receipt')
        for f in p.output.rglob('*'):
            mode=f.lstat().st_mode;need(not stat.S_ISLNK(mode) and (stat.S_ISDIR(mode) or (stat.S_ISREG(mode) and f.stat().st_nlink==1)),'unsafe output alias or special file: '+str(f))
        for o in p.attempt.stage.outputs:
            f=p.output/o.path;need(f.is_file() and f.stat().st_size>0,'attempt missing output '+o.id)
            raw=next(x for x in self.raw[p.attempt.stage.id]['makes'] if x['id']==o.id)
            need(raw['kind'] not in self.policy['raw'] or not RUN.media_signature(f),'raw media bytes disguised as data '+o.id)
    def _handle(self,h):
        need(isinstance(h,Handle) and h.attempt_id in self.active and self.active[h.attempt_id] is h.worker,'unknown/noncurrent worker handle')
        return self.prepared[h.attempt_id]
    def poll(self,h):
        p=self._handle(h)
        try:exit=self.backend.poll(h.worker)
        except SystemExit as e:raise AdapterError('backend poll state uncertain: '+str(e)) from e
        if exit is None:return None
        need(isinstance(exit,Exit) and exit.reaped,'backend completion is not proven reaped')
        p.exit=exit;self.active.pop(h.attempt_id);p.outcome='REAPED'
        if exit.returncode!=0:return D.Completed(False,detail=exit.detail or f'exit {exit.returncode}')
        try:self._validate(p)
        except Exception as e:return D.Completed(False,detail=str(e))
        return D.Completed(True,payload=h.attempt_id)
    def cancel(self,h):
        p=self._handle(h)
        try:exit=self.backend.cancel(h.worker)
        except SystemExit as e:raise AdapterError('backend reap state uncertain: '+str(e)) from e
        need(isinstance(exit,Exit) and exit.reaped,'backend cannot prove process reaped after cancellation')
        p.exit=exit;p.outcome='REAPED';self.active.pop(h.attempt_id)
    def output_versions(self,s):
        # Immutable record identities only. Old corrupt bytes can be rebuilt
        # deliberately, but a concurrently changed output record is conflict.
        return {o.id:tuple(self.m.d['artifacts'][o.id].get(k) for k in ('version','fp','sha256')) if o.id in self.m.d['artifacts'] else None for o in s.outputs}
    def _current(self,z,ids,k,draft):
        A=self.m.d['artifacts'];parents=[(i,A[i]['version'],A[i]['fp'],A[i]['sha256']) for i in sorted(ids)]
        guards=[(i,A[i]['version'],A[i]['fp'],A[i]['sha256']) for i in sorted(self._guard_ids(z,ids))]
        out=[]
        for o in z['makes']:
            i=o['id'];a=A.get(i)
            if not a:return None
            if a['kind']!=o['kind'] or a.get('draft',False)!=draft or not a.get('note','').endswith('key '+k):return None
            if Path(a['path']).parts[:2]!=('.store',z['id']) or Path(*Path(a['path']).parts[3:])!=Path(o['path']):return None
            if (a.get('shot'),a.get('frames'),a.get('draws'))!=(o.get('shot'),o.get('frames'),o.get('draws')):return None
            if [(x['id'],x['version'],x['fp'],x['sha256']) for x in sorted(a['parents'],key=lambda x:x['id'])]!=parents:return None
            if [(x['id'],x['version'],x['fp'],x['sha256']) for x in sorted(a.get('guard_parents',[]),key=lambda x:x['id'])]!=guards:return None
            if not lineage.proven(self.m,i,z) or (o['kind'] in self.policy['raw'] and RUN.media_signature(self.m.file(i))):return None
            out.append(M.fresh_ref(self.m,i))
        return tuple(sorted(out,key=lambda r:r.id))
    def _gates(self,z,refs,p):
        ids=[r.id for r in refs]
        # Existing runner calls gateset.run_gates on every output; callback
        # must witness actual checks of current registered bytes. Do not let
        # a boolean supplied by worker replace this.
        self.gate_outputs(z,ids,p)
        self.reload()
        need(all(M.fresh_ref(self.m,r.id)==r for r in refs),'output changed while actual gates ran')
        return bool(self.m.problems(ids,self.policy) or self.m.unwitnessed(ids,self.policy,self.witness()))
    def _accounting(self,p,receipt):
        if self.accounting_for is None:return {}
        x=self.accounting_for(p,receipt);need(isinstance(x,dict) and set(x)<=set(('bundle','pins','verify_accounting')),'bad accounting adapter')
        return x
    def publish(self,t,result):
        try:return self._publish(t,result)
        except SystemExit as e:raise AdapterError('publication or gate state uncertain: '+str(e)) from e
    def _publish(self,t,result):
        p=self.prepared.get(t.id);z=self.raw[t.stage.id]
        need(p is not None and p.attempt==t and p.exit is not None and p.exit.reaped and p.exit.returncode==0 and result.ok and result.payload==t.id,'no actual reaped successful attempt to publish')
        try:
            self._validate(p);need(self.clock()<t.deadline and not self.cancelled() and (self.manager is None or self.manager.clock()<p.claim['begin']['deadline_ns']),'deadline/cancellation before publication')
            if self.manager is not None:self.manager.verify_publication_claim(p.claim['claim_id'],p.claim['worker'],t.id,t.snapshot)
        except Exception as e:raise D.PublishRejected(str(e)) from e
        # Only failures proven before any rename/manifest change are safe
        # PublishRejected. Exceptions after rename/tx start are ambiguous
        # and must be reconciled; never delete a potentially registered folder.
        existing=None;committing=False;gen=None
        try:
            with self.m._tx():
                snap,ids=self._snapshot(t.stage,self.dependencies.get(t.stage.id,{}))
                need(snap==t.snapshot and ids==p.inputs,'input closure changed before atomic publication')
                need(self._draft(z,ids)==p.draft and self._key(z,ids,p.draft)==p.serial_key,'effective policy/draft or serial key changed')
                need(self.clock()<t.deadline and not self.cancelled() and (self.manager is None or self.manager.clock()<p.claim['begin']['deadline_ns']),'cancel/deadline inside publication lock')
                self._validate(p)
                existing=self._current(z,ids,p.serial_key,p.draft)
                if existing is None:
                    need(self.output_versions(t.stage)==p.prior_outputs,'conflicting output version appeared while attempt was running')
                    gen=self.out/'.store'/t.stage.id/f'{p.serial_key}-{self.run_id}-{t.number}'
                    need(not gen.exists(),'version directory collision; reconcile existing record')
                    slip=lineage.write_receipt(self.m,z,p.serial_key,self.run_id,t.number,ids,p.output,p.command,p.started,guard_ids=self._guard_ids(z,ids))
                    # Existing lineage receipt may have inspected all ancillary
                    # files. Seal only this attempt folder and atomically rename.
                    need(self.clock()<t.deadline and not self.cancelled(),'cancel/deadline before rename')
                    gen.parent.mkdir(parents=True,exist_ok=True);committing=True;os.rename(p.output,gen);RUN.seal(gen)
                    for o in z['makes']:
                        self.m.register(o['id'],o['kind'],os.path.relpath(gen/o['path'],self.out),parents=ids,shot=o.get('shot'),frames=o.get('frames'),draft=p.draft,note=f"stage {t.stage.id}; receipt {slip}; key {p.serial_key}",draws=o.get('draws'),guard_parents=self._guard_ids(z,ids))
        except (Exception,SystemExit) as e:
            if not committing:raise D.PublishRejected(str(e)) from e
            raise AdapterError('publication may have committed; reconcile manifest and store: '+str(e)) from e
        self.reload()
        if existing is None:
            self.log('INFO','ran',stage=t.stage.id,state='RAN')
            refs=tuple(sorted((M.fresh_ref(self.m,o.id) for o in t.stage.outputs),key=lambda r:r.id))
        else:
            self.log('INFO','made by another run meanwhile',stage=t.stage.id,state='CURRENT');refs=existing
        p.published=refs;p.outcome='PUBLISHED'
        # public views are maintained only by caller, never worker. If a view
        # repair fails it is reported and cannot falsely make release clean.
        lost=self.views();need(not lost,'published but public view repair failed: '+str(lost))
        blocked=self._gates(z,refs,p) or p.draft
        rec=D.Receipt(t.stage.id,t.key,t.id,t.number,t.snapshot,refs,blocked)
        if self.manager is not None:
            self.manager.finish(p.claim['claim_id'],p.claim['worker'],receipt=rec,assignment_event=p.claim.get('assignment_event'),verify_receipt=lambda m,s,r:r==rec and p.exit.reaped and self._current(z,p.inputs,p.serial_key,p.draft)==refs,**self._accounting(p,rec))
        clean(p.path);self.prepared.pop(t.id)
        return D.Published(refs,blocked)
    def current(self,stage,snapshot,receipt):
        try:return self._resume_current(stage,snapshot,receipt)
        except SystemExit as e:raise AdapterError('current gate state uncertain: '+str(e)) from e
    def _resume_current(self,stage,snapshot,receipt):
        if self.manager is not None and not self.manager.cache_receipt_current(receipt):return False
        self.reload();z=self.raw[stage.id];snap,ids=self._snapshot(stage,self.dependencies.get(stage.id,{}))
        need(snap==snapshot,'cache input snapshot stale')
        draft=self._draft(z,ids);k=self._key(z,ids,draft);refs=self._current(z,ids,k,draft)
        if refs!=receipt.outputs:return False
        blocked=self._gates(z,refs,None) or draft
        return blocked==receipt.blocked
    def discard(self,t,result):
        try:return self._discard(t,result)
        except SystemExit as e:raise AdapterError('discard/manager settlement uncertain: '+str(e)) from e
    def _discard(self,t,result):
        p=self.prepared.get(t.id)
        if p is None:return
        need(t.id not in self.active and p.exit is not None and p.exit.reaped and not p.published,'attempt cannot be discarded while active/uncertain/published')
        if self.manager is not None and p.claim is not None:
            e=self.terminal_evidence(p,result);need(isinstance(e,D.Ref),'runner terminal evidence must be exact registered ref')
            why=(result.detail if result is not None else p.exit.detail) or 'attempt did not publish'
            kw=self._accounting(p,None)
            # Failed/expired/capped claim may require recovery, never assume
            # lease expiry means process dead.
            if self.manager.clock()>=p.claim['expires_ns']:
                self.manager.recover(p.claim['claim_id'],evidence=e,assignment_event=p.claim.get('assignment_event'),verify_reaped=lambda c,r:p.exit.reaped and r==e,reason=why,**kw)
            else:
                self.manager.finish(p.claim['claim_id'],p.claim['worker'],error=why,terminal_evidence=e,assignment_event=p.claim.get('assignment_event'),verify_terminal=lambda c,r:p.exit.reaped and r==e,**kw)
        clean(p.path);self.prepared.pop(t.id)
