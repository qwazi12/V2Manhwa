"""Durable production management metadata for the existing studio runner.

No command is executed here. A claim reserves a specific stage/snapshot and
budget; it is not authority to spend, generate art, enroll an observer, or
release. The runner remains publication/gate authority. Receipts are exact
scheduler receipts, verified against current registered manifest artifacts.

State is an atomically replaced, lock-protected, hash-chained event journal.
Its head may be externally pinned; without that independent pin a full local
journal replacement is not cryptographically detectable. Worker names are local
coordination identities, not owner/reviewer signatures.
"""
import argparse,contextlib,fcntl,hashlib,json,os,sys,tempfile,time,uuid
from pathlib import Path
from dataclasses import asdict
ROOT=Path(__file__).resolve().parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
if str(ROOT.parent) not in sys.path:sys.path.insert(0,str(ROOT.parent))
import dag_scheduler as D
import accounting as AC
from studio import attempt_accounting as AA
from manifest import Manifest,record_fingerprint,dependency_refs,gates_for

FORMAT='production-manager-1';PLAN='manager-plan-1'
class ManagerError(ValueError):pass
def need(ok,why):
    if not ok:raise ManagerError(why)
def canonical(x):return AC.canonical(x)
def digest(x):return AC.sha(canonical(x))
def strict(raw):return json.loads(raw,object_pairs_hook=AC.pairs,parse_constant=AC.invalid_constant)
def valid_id(x):return isinstance(x,str) and bool(AC.ID.fullmatch(x))
def int_ge(x,n=0):return type(x) is int and x>=n
def hash_ok(x):return isinstance(x,str) and bool(AC.SHA.fullmatch(x))
def exact_fields(x,keys,what):need(isinstance(x,dict) and set(x)==set(keys.split()),'invalid '+what+' fields')
def stage_from(x):
    exact_fields(x,'id needs outputs resources definition_sha256 max_attempts timeout diagnostic','stage')
    need(isinstance(x['outputs'],list) and isinstance(x['needs'],list) and isinstance(x['resources'],dict),'malformed stage lists')
    return D.Stage(x['id'],tuple(x['needs']),tuple(D.Output(**o) for o in x['outputs']),tuple(x['resources'].items()),x['definition_sha256'],x['max_attempts'],x['timeout'],x['diagnostic'])
def normalize_plan(p):
    exact_fields(p,'format project policy_sha256 budget quotas departments workers required_stages release_requested jobs','manager plan')
    need(p['format']==PLAN and valid_id(p['project']) and hash_ok(p['policy_sha256']) and type(p['release_requested']) is bool,'bad project/policy identity')
    b=p['budget'];exact_fields(b,'cap_micro wall_ns','budget');need(int_ge(b['cap_micro']) and int_ge(b['wall_ns'],1),'invalid budget')
    dep=p['departments'];need(isinstance(dep,dict) and dep and all(valid_id(k) and int_ge(v,1) for k,v in dep.items()),'invalid department quotas')
    workers=p['workers'];need(isinstance(workers,dict),'workers roster required')
    for w,q in workers.items():
        exact_fields(q,'departments capabilities slots no_paid','worker')
        need(valid_id(w) and isinstance(q['departments'],list) and len(set(q['departments']))==len(q['departments']) and set(q['departments'])<=set(dep) and isinstance(q['capabilities'],list) and all(valid_id(c) for c in q['capabilities']) and len(set(q['capabilities']))==len(q['capabilities']) and int_ge(q['slots'],1) and type(q['no_paid']) is bool,'invalid worker declaration')
    need(isinstance(p['required_stages'],list) and all(valid_id(x) for x in p['required_stages']) and len(set(p['required_stages']))==len(p['required_stages']),'invalid required stage roster')
    need(isinstance(p['jobs'],list) and p['jobs'],'queue needs jobs')
    jobs={};stages=[]
    for row in p['jobs']:
        fields='stage department inputs output_kinds capabilities quote_micro'+(' selected_inputs' if 'selected_inputs' in row else '')
        exact_fields(row,fields,'job')
        if 'selected_inputs' in row:
            need(list(row.get('output_kinds',{}).values()) in (['reviewed-sfx-binding'],['local-sfx-mix-plan'],['sound-procurement-draft']),'selected role extension is reserved for exact sound decision jobs')
            need(isinstance(row['selected_inputs'],list) and row['selected_inputs'] and all(valid_id(v) for v in row['selected_inputs']) and len(set(row['selected_inputs']))==len(row['selected_inputs']),'invalid exact selected input scope')
        s=stage_from(row['stage']);need(row['department'] in dep and s.id not in jobs,'foreign department or duplicate job')
        for key in ('inputs','capabilities'):
            need(isinstance(row[key],list) and all(valid_id(v) for v in row[key]) and len(set(row[key]))==len(row[key]),'invalid job '+key)
        need(isinstance(row['output_kinds'],dict) and set(row['output_kinds'])=={o.id for o in s.outputs} and all(valid_id(v) for v in row['output_kinds'].values()),'output kinds must cover exact stage outputs')
        need(int_ge(row['quote_micro']),'cost quote must be known integer; no unknown zero')
        jobs[s.id]=(s,row);stages.append(s)
    by,closure=D.validate(stages,p['quotas']);return jobs,closure

def plan_from_validated_project(project,policy,*,source_ids,code_ids,requirements,workers,departments,quotas,budget,required_stages,release_requested=False):
    """Adapter helper AFTER run.load() and existing runner source registration.

    Source/given stages never become invented executable stages. Their actual
    registered ids (provided by runner) are folded into dependent command
    snapshots. Exact imported code closure ids are supplied by runner, not
    guessed from command strings. A stage's command/cwd/makes and config are
    hashed as its definition. No commands, registrations or gates run here.
    """
    need(isinstance(project,dict) and isinstance(project.get('stages'),list),'validated runner project required')
    src={x['id'] for x in project['stages'] if 'files' in x}
    run={x['id'] for x in project['stages'] if 'run' in x}
    need(src.isdisjoint(run) and len(src)+len(run)==len(project['stages']),'bad runner stage set')
    need(set(source_ids)==src and set(code_ids)==set(requirements)==run,'runner must supply exact source/code and worker requirement roster')
    need(all(isinstance(ids,list) and ids and all(valid_id(i) for i in ids) for ids in source_ids.values()),'source/given stages require actual registered ids')
    jobs=[]
    for z in project['stages']:
        sid=z['id']
        if sid in src:continue
        q=requirements[sid];exact_fields(q,'department capabilities resources quote_micro','runner worker requirement')
        need(isinstance(code_ids[sid],list) and all(valid_id(i) for i in code_ids[sid]),'code refs must be exact registered ids')
        deps=z.get('needs',[]);need(all(i in src|run for i in deps),'unknown declared runner dependency')
        inputs=list(dict.fromkeys([i for j in deps if j in src for i in source_ids[j]]+code_ids[sid]))
        spec=D.Stage(sid,tuple(i for i in deps if i in run),tuple(D.Output(x['id'],x['path']) for x in z['makes']),tuple(q['resources'].items()),digest(dict(project=project['name'],stage=z,requirements=q)),1+z.get('retries',1),z.get('timeout',3600),bool(z.get('diagnostic')))
        row=dict(stage=spec.record(),department=q['department'],inputs=inputs,output_kinds={x['id']:x['kind'] for x in z['makes']},capabilities=q['capabilities'],quote_micro=q['quote_micro'])
        if list(row['output_kinds'].values()) in (['reviewed-sfx-binding'],['local-sfx-mix-plan'],['sound-procurement-draft']) and 'inputs' in z:row['selected_inputs']=list(z['inputs'])
        jobs.append(row)
    # A required given/source stage is represented by its already registered
    # ids rather than an invented command/witness.
    p=dict(format=PLAN,project=project['name'],policy_sha256=digest(policy),budget=budget,quotas=quotas,departments=departments,workers=workers,required_stages=[i for i in required_stages if i not in src],release_requested=release_requested,jobs=jobs)
    normalize_plan(p);return p

def metadata_output(kind,path):
    # Same narrow reservation policy used by the production desk. This does
    # not authorize a worker, even if output suffix/kind is metadata.
    return Path(path).suffix.lower() in {'.json','.md','.txt','.csv'} and kind not in ('film','video','rendered','production-cel','production-art-raw','sound-worker-pcm','art-execution-authorization','final-mux-intent') and not kind.startswith(('provider-','bloodshot-','native-preview-'))

def assignment_current(c,pin):
    need(pin==c['assignment_event'] or (pin is None and c['assignment_generation']==0),'stale or missing current assignment event')

def reassignment_valid(plan,jobs,claims,c,b,now):
    sid=c['stage'];s,row=jobs[sid];w=plan['workers'].get(b['new_worker'])
    need(c['status']=='CLAIMED' and 'begin' not in c and now<c['expires_ns'],'begun, expired or settled claim requires independent recovery, not reassignment')
    need(b['old_worker']==c['worker'] and b['new_worker']!=c['worker'] and b['prior_assignment']==c['assignment_event'] and b['snapshot_sha256']==digest(c['snapshot']) and b['definition_sha256']==s.definition_sha256,'stale/foreign assignment or checkpoint')
    need(isinstance(b['reason'],str) and b['reason'].strip() and len(b['reason'])<=500,'explicit reassignment reason required')
    need(c['reserved_micro']==row['quote_micro']==0 and all(metadata_output(row['output_kinds'][o.id],o.path) for o in s.outputs),'only no-cost metadata reservations can be reassigned')
    need(w and w['no_paid'] and c['department'] in w['departments'] and set(row['capabilities'])<=set(w['capabilities']),'new worker lacks exact no-paid department/capability')
    need(sum(x['status']=='CLAIMED' and x['worker']==b['new_worker'] for x in claims.values())<w['slots'],'new worker quota busy')

def event_hash(e):return digest({k:v for k,v in e.items() if k!='sha256'})
def replay(d,*,typed_head=None):
    history=()
    if typed_head is not None:
        need(hash_ok(typed_head) and d.get('head')==typed_head,'independent Manager history head required')
    exact_fields(d,'format events head','journal');need(d['format']==FORMAT and isinstance(d['events'],list) and d['events'],'invalid/empty manager journal')
    prev='0'*64;last=-1;plan=None;claims={};latest={};costs={};receipts={};ordinal={};rewitnesses={};begun_attempts=set()
    for n,e in enumerate(d['events']):
        exact_fields(e,'seq time_ns type body prev sha256','event')
        need(type(e['seq']) is int and e['seq']==n and e['prev']==prev and e['sha256']==event_hash(e) and int_ge(e['time_ns']) and e['time_ns']>=last,'manager journal hash/clock chain invalid')
        prev=e['sha256'];last=e['time_ns'];typ=e['type'];b=e['body']
        if n==0:
            exact_fields(b,'plan','initial event');need(typ=='INIT','first event must install plan');plan=b['plan'];jobs,closure=normalize_plan(plan)
            created=e['time_ns'];continue
        if typ=='APPEND_TYPED':
            # Structural inspection only. load() and append() deliberately
            # keep using default replay until both live desks are verified.
            need(typed_head is not None,'typed history requires a pinned read-only replay')
            from studio import typed_retake_history as TH
            plan,history=TH.replay(plan,claims,latest,receipts,ordinal,history,e,rewitnesses=rewitnesses)
            jobs,closure=normalize_plan(plan)
            continue
        need(typ in ('CLAIM','BEGIN','RENEW','FINISH','RECOVER','REWITNESS','REASSIGN'),'unknown manager event')
        i=b['claim_id'];sid=b['stage'];need(sid in jobs,'unknown claimed stage')
        if typ=='REWITNESS':
            exact_fields(b,'claim_id stage proof','re-witness event')
            need(i in claims and latest.get(sid)==i and claims[i]['stage']==sid and claims[i]['status']=='COMPLETE','re-witness may only refer to completed original claim')
            original=D.Receipt.from_dict(claims[i]['settlement']['receipt']);proof=b['proof'];s,row=jobs[sid]
            exact_fields(proof,'format stage project_path project_sha256 prior_receipt_sha256 outputs source_sha256 gates reviewers'+(' desk' if 'desk' in proof else ''),'re-witness proof')
            if 'desk' in proof:
                exact_fields(proof['desk'],'scope_path scope_sha256 config_path config_sha256','desk re-witness context')
                need(all(isinstance(proof['desk'][k+'_path'],str) and Path(proof['desk'][k+'_path']).is_absolute() and hash_ok(proof['desk'][k+'_sha256']) for k in ('scope','config')),'invalid exact desk pin')
            need(original.blocked and not s.diagnostic and row['quote_micro']==0 and proof['format']=='metadata-review-rewitness-1' and proof['stage']==sid and proof['prior_receipt_sha256']==digest(original.record()) and proof['outputs']==[asdict(x) for x in original.outputs],'foreign/nonblocked original receipt')
            need(isinstance(proof['project_path'],str) and Path(proof['project_path']).is_absolute() and all(hash_ok(proof[k]) for k in ('project_sha256','source_sha256')),'invalid proof project/source identity')
            need(isinstance(proof['gates'],list) and proof['gates'] and isinstance(proof['reviewers'],list) and proof['reviewers'],'missing exact gate/reviewer roster')
            keys=set()
            for item in proof['gates']:
                exact_fields(item,'artifact gate rule_version verdict_sha256','gate pin');k=(item['artifact'],item['gate']);need(k not in keys and hash_ok(item['verdict_sha256']) and all(isinstance(item[x],str) and item[x] for x in ('artifact','gate','rule_version')),'invalid/duplicate gate pin');keys.add(k)
            review_keys=set()
            for item in proof['reviewers']:
                exact_fields(item,'artifact gate event sha256','reviewer pin');k=(item['artifact'],item['gate']);need(k in keys and k not in review_keys and item['artifact'] in {x.id for x in original.outputs} and hash_ok(item['sha256']) and isinstance(item['event'],str) and item['event'],'invalid/foreign reviewer evidence');review_keys.add(k)
            rewitnesses[sid]=proof
            receipts[sid]=D.Receipt(original.stage,original.key,original.attempt,original.number,original.snapshot,original.outputs,False)
            continue
        if typ=='CLAIM':
            exact_fields(b,'claim_id stage worker department snapshot key target_ids expires_ns reserved_micro ordinal','claim')
            s,row=jobs[sid];w=plan['workers'].get(b['worker']);need(w and w['no_paid'] and b['department']==row['department'] and b['department'] in w['departments'] and set(row['capabilities'])<=set(w['capabilities']),'foreign claim worker/department')
            need(valid_id(i) and int_ge(b['ordinal'],1) and b['ordinal']==ordinal.get(sid,0)+1<=s.max_attempts and b['reserved_micro']==0==row['quote_micro'] and b['target_ids']==[o.id for o in s.outputs],'bad claim ordinal/cost/targets')
            snap=b['snapshot'];exact_fields(snap,'refs policy_key','claim snapshot');ss=D.Snapshot(tuple(D.Ref.from_dict(r) for r in snap['refs']),snap['policy_key']);need(b['key']==D.key(s,ss),'claim key differs from typed input/stage')
            need(int_ge(b['expires_ns']) and e['time_ns']<b['expires_ns']<=created+plan['budget']['wall_ns'] and b['expires_ns']<=e['time_ns']+int(s.timeout*1e9),'claim lease invalid')
            active_claims=[c for c in claims.values() if c['status']=='CLAIMED']
            leases={k:0 for k in plan['quotas']}
            for c in active_claims:
                for k,v in jobs[c['stage']][0].demand().items():leases[k]+=v
            need(all(leases[k]+v<=plan['quotas'][k] for k,v in s.demand().items()),'journal exceeded resource quota')
            need(sum(c['department']==b['department'] for c in active_claims)<plan['departments'][b['department']] and sum(c['worker']==b['worker'] for c in active_claims)<w['slots'],'journal exceeded worker/department quota')
            need(i not in claims and (sid not in latest or claims[latest[sid]]['status'] not in ('CLAIMED',)),'duplicate active claim')
            targets=set(b['target_ids']);read_ids={r.id for r in ss.refs}
            need(not any(targets.intersection(r['id'] for r in c['snapshot']['refs']) or read_ids.intersection(c['target_ids']) or sid in closure[c['stage']] or c['stage'] in closure[sid] for c in active_claims),'journal overlapping active producer/consumer claims')
            rewitnesses.pop(sid,None)
            claim=dict(b,status='CLAIMED',started_ns=e['time_ns'],assignment_event=e['sha256'],assignment_generation=0);claims[i]=claim;latest[sid]=i;ordinal[sid]=ordinal.get(sid,0)+1
        else:
            need(i in claims and claims[i]['stage']==sid and claims[i]['status']=='CLAIMED' and latest.get(sid)==i,'event does not belong to active claim')
            claim=claims[i]
            if typ=='REASSIGN':
                exact_fields(b,'claim_id stage old_worker new_worker prior_assignment snapshot_sha256 definition_sha256 reason','reassignment')
                reassignment_valid(plan,jobs,claims,claim,b,e['time_ns'])
                claim.update(worker=b['new_worker'],assignment_event=e['sha256'],assignment_generation=claim['assignment_generation']+1)
            elif typ=='BEGIN':
                exact_fields(b,'claim_id stage worker attempt definition_sha256 snapshot_sha256 deadline_ns'+(' assignment_event' if 'assignment_event' in b else ''),'execution begin');assignment_current(claim,b.get('assignment_event'))
                need('begin' not in claim and b['worker']==claim['worker'] and D.token(b['attempt']) and b['definition_sha256']==jobs[sid][0].definition_sha256 and b['snapshot_sha256']==digest(claim['snapshot']) and int_ge(b['deadline_ns']) and e['time_ns']<b['deadline_ns']<=claim['expires_ns'],'duplicate/foreign/stale execution begin')
                need(b['attempt'] not in begun_attempts,'physical execution attempt id already consumed by another claim')
                begun_attempts.add(b['attempt'])
                claim['begin']=dict(b,event=e['sha256']);claim['begin_event_ns']=e['time_ns']
            elif typ=='RENEW':
                exact_fields(b,'claim_id stage expires_ns'+(' assignment_event' if 'assignment_event' in b else ''),'renewal');assignment_current(claim,b.get('assignment_event'))
                need(e['time_ns']<claim['expires_ns'] and int_ge(b['expires_ns']) and e['time_ns']<b['expires_ns']<=created+plan['budget']['wall_ns'] and b['expires_ns']<=claim['started_ns']+int(jobs[sid][0].timeout*1e9),'invalid lease renewal')
                claim['expires_ns']=b['expires_ns']
            else:
                exact_fields(b,'claim_id stage outcome receipt error cost '+('reap_evidence' if typ=='RECOVER' else 'terminal_evidence')+(' assignment_event' if 'assignment_event' in b else ''),'settlement');assignment_current(claim,b.get('assignment_event'))
                need((typ=='RECOVER' and b['outcome']=='PAUSED' and b['receipt'] is None) or (typ=='FINISH' and b['outcome'] in ('COMPLETE','FAILED') and (b['receipt'] is not None)==(b['outcome']=='COMPLETE') and e['time_ns']<claim['expires_ns']),'settlement state invalid')
                if b['receipt'] is not None:
                    rr=D.Receipt.from_dict(b['receipt']);need(rr.stage==sid and rr.key==claim['key'] and rr.snapshot.record()==claim['snapshot'] and {x.id for x in rr.outputs}==set(claim['target_ids']) and ('begin' in claim and rr.attempt==claim['begin']['attempt'] and e['time_ns']<claim['begin']['deadline_ns']),'settlement receipt differs from claim or exact consuming attempt')
                if typ=='RECOVER' or b['outcome']=='FAILED':
                    D.Ref.from_dict(b['reap_evidence'] if typ=='RECOVER' else b['terminal_evidence'])
                cst=b['cost'];need(isinstance(cst,dict) and all(k in cst for k in ('exact_micro','measured_micro','refs','pins')) and all(cst[k] is None or int_ge(cst[k]) for k in ('exact_micro','measured_micro')),'malformed settlement accounting')
                claim.update(status=b['outcome'],ended_ns=e['time_ns'],settlement=b)
                costs[i]=b['cost']
                if b.get('receipt') is not None:receipts[sid]=D.Receipt.from_dict(b['receipt'])
    need(d['head']==prev,'journal head does not match event chain')
    return dict(plan=plan,jobs=jobs,closure=closure,created=created,last=last,claims=claims,latest=latest,costs=costs,receipts=receipts,rewitnesses=rewitnesses,ordinals=ordinal,head=prev,**(dict(typed_history=history) if history else {}))

def fresh_ref(m,i):
    a=m.d['artifacts'].get(i);need(a is not None,'unregistered input '+i)
    p=m.file(i);need(p.is_file() and Path(os.path.abspath(Path(m.root).resolve()/a['path']))==p.resolve() and not p.is_symlink(),'missing/unsafe artifact '+i)
    before=p.stat()
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    after=p.stat();need((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns),'artifact changed during verification '+i)
    need(h.hexdigest()==a['sha256'],'changed artifact bytes '+i)
    try: expected_fp=record_fingerprint(a)
    except (ValueError,TypeError,KeyError) as e:raise ManagerError('malformed manifest dependency identity '+i) from e
    need(a['fp']==expected_fp,'changed manifest fingerprint '+i)
    return D.Ref(i,a['version'],a['fp'],a['sha256'])
def read_tree(m,ids):
    refs={};active=set()
    def visit(i):
        need(i not in active,'manifest cycle in '+i)
        if i in refs:return
        active.add(i);r=fresh_ref(m,i);a=m.d['artifacts'][i]
        for p in dependency_refs(a):
            visit(p['id']);v=refs[p['id']]
            need((v.version,v.fingerprint,v.sha256)==(p['version'],p['fp'],p['sha256']),'stale parent '+p['id']+' of '+i)
        active.remove(i);refs[i]=r
    for i in ids:visit(i)
    return refs

def terminal_ref(claim):
    st=claim.get('settlement') or {}
    raw=st.get('terminal_evidence') if claim['status']=='FAILED' else st.get('reap_evidence') if claim['status']=='PAUSED' else None
    return D.Ref.from_dict(raw) if raw is not None else None

def check_terminal(m,q,c,r):
    need(isinstance(r,D.Ref),'exact independently verified terminal/reap metadata required')
    a=m.d['artifacts'].get(r.id,{})
    need(a.get('kind') in ('data','report') and r.id not in {x['id'] for x in c['snapshot']['refs']}|set(c['target_ids']),'terminal evidence must be distinct typed metadata, not a source/output alias')
    need(fresh_ref(m,r.id)==r,'terminal/reap evidence changed')
    for old in q['claims'].values():
        if old['claim_id']==c['claim_id']:continue
        prev=terminal_ref(old)
        need(prev is None or (prev.id!=r.id and prev.sha256!=r.sha256),'terminal/reap evidence reused across physical claims')
    return r

def retry_terminal(m,q,c):
    if c and c['status'] in ('FAILED','PAUSED'):
        return check_terminal(m,q,c,terminal_ref(c))
    return None

def retry_evidence_holds(m,q,sid,*,before_ordinal=None):
    faults=[]
    for old in q['claims'].values():
        if old['stage']!=sid or (before_ordinal is not None and old['ordinal']>=before_ordinal):continue
        if old['status'] not in ('FAILED','PAUSED'):continue
        try:retry_terminal(m,q,old)
        except (ValueError,TypeError,KeyError,OSError) as e:
            try:r=terminal_ref(old);pin=asdict(r) if r else None
            except (ValueError,TypeError,KeyError):pin=None
            faults.append(dict(claim=old['claim_id'],ordinal=old['ordinal'],attempt=old.get('begin',{}).get('attempt'),terminal_ref=pin,reason=str(e)))
    return faults

def require_retry_history(m,q,sid,*,before_ordinal=None):
    faults=retry_evidence_holds(m,q,sid,before_ordinal=before_ordinal)
    need(not faults,'prior terminal evidence requires independent reconciliation: '+str(faults[:1]))

def retry_predecessor(q,c):
    prior=[x for x in q['claims'].values() if x['stage']==c['stage'] and x['ordinal']==c['ordinal']-1]
    need(len(prior)==(1 if c['ordinal']>1 else 0),'missing/ambiguous previous claim history')
    return prior[0] if prior else None

def active_retry_conflicts(q,sid,*,ignore=None):
    targets={o.id for o in q['jobs'][sid][0].outputs}
    return sorted({x['stage'] for x in q['claims'].values() if x['status']=='CLAIMED' and x['claim_id']!=ignore and
                  (sid in q['closure'][x['stage']] or targets.intersection(r['id'] for r in x['snapshot']['refs']))})

class Manager:
    def __init__(self,path,manifest_path,policy,*,clock=time.time_ns,lock_timeout=5.,trusted_head=None,manifest_factory=Manifest):
        self.path=Path(path);self.manifest_path=Path(manifest_path);self.policy=policy;self.clock=clock;self.lock_timeout=lock_timeout;self.trusted_head=trusted_head;self.manifest_factory=manifest_factory
        need(self.path.resolve()!=self.manifest_path.resolve(),'manager journal cannot be the project manifest')
        need(self.path.parent.resolve()==self.manifest_path.parent.resolve(),'manager journal must live beside project manifest')
    @contextlib.contextmanager
    def lock(self):
        self.path.parent.mkdir(parents=True,exist_ok=True);p=self.path.with_suffix(self.path.suffix+'.lock')
        need(not p.is_symlink() and not self.path.is_symlink(),'unsafe manager journal path')
        with open(p,'a+') as f:
            t=time.monotonic()
            while True:
                try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);break
                except BlockingIOError:
                    need(time.monotonic()-t<self.lock_timeout,'manager lock busy');time.sleep(.01)
            yield
    def load(self):
        need(self.path.is_file(),'manager not initialized')
        d=strict(self.path.read_bytes());s=replay(d)
        if self.trusted_head is not None:need(s['head']==self.trusted_head,'external manager head pin mismatch')
        return d,s
    def append(self,d,typ,body):
        prior=d['events'][-1]['time_ns'] if d['events'] else -1;n=self.clock()
        need(int_ge(n) and n>=prior,'wall clock rollback; manager needs reconciliation')
        e=dict(seq=len(d['events']),time_ns=n,type=typ,body=body,prev=d['head']);e['sha256']=event_hash(e);d['events'].append(e);d['head']=e['sha256']
        replay(d);tmp=None
        try:
            with tempfile.NamedTemporaryFile(dir=self.path.parent,prefix='.manager-',delete=False) as f:
                tmp=Path(f.name);f.write(canonical(d));f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path);tmp=None
            fd=os.open(self.path.parent,os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)
        finally:
            if tmp is not None:tmp.unlink(missing_ok=True)
        if self.trusted_head is not None:self.trusted_head=d['head']
        return e
    def manifest(self,project):
        need(self.manifest_path.is_file(),'project manifest is missing');m=self.manifest_factory(self.manifest_path,project=project);need(m.d.get('project')==project,'foreign project manifest');return m
    def initialize(self,plan):
        normalize_plan(plan);need(plan['policy_sha256']==digest(self.policy),'plan policy digest differs from current policy')
        with self.lock():
            need(not self.path.exists(),'manager already initialized; do not overwrite queue')
            self.manifest(plan['project']);d=dict(format=FORMAT,events=[],head='0'*64);return self.append(d,'INIT',dict(plan=plan))
    def current_receipt(self,m,s,r):
        if not isinstance(r,D.Receipt) or r.stage!=s.id or set(x.id for x in r.outputs)!={o.id for o in s.outputs}:return False
        try:
            got=read_tree(m,[x.id for x in r.outputs]+[x.id for x in r.snapshot.refs])
            return all(got.get(x.id)==x for x in (*r.outputs,*r.snapshot.refs))
        except (ValueError,TypeError,OSError,KeyError):return False
    def rewitness_current(self,m,q,sid):
        p=q['rewitnesses'].get(sid)
        if p is None:return True
        from studio import review_rewitness as RW
        return RW.live(m,q,sid,p,self.policy)
    def sound_state(self,m,q,sid,cache=None):
        if cache is not None and sid in cache:return cache[sid]
        _,row=q['jobs'][sid]
        if list(row['output_kinds'].values()) not in (['reviewed-sfx-binding'],['local-sfx-mix-plan']):return None
        from studio import sound_review_queue as S
        if digest(self.policy)!=q['plan']['policy_sha256']:
            return dict(format=S.RULES,stage=sid,kind=S.kind(row),ready=False,tasks=[],holds=['stale queue policy; immutable current replan required'],decision_sha256=None,authority='REVIEW_REQUEST_ONLY_NO_SIGNATURE_OR_EXECUTION')
        result=S.inspect(m,row,sid,[r for _,r in q['jobs'].values() if list(r['output_kinds'].values())==['sound-procurement-draft']]) if S.kind(row) else None
        if cache is not None:cache[sid]=result
        return result
    def review_scope(self,m,ids):
        # Current human verdict/resolution events are not artifact bytes.
        # Bind only exact input closure, never unrelated review records; no
        # digest is an approval or a substitute for current gate checks.
        A=m.d['artifacts'];human=self.policy.get('human',{});rows=[]
        for i in sorted(set(ids)):
            a=A[i]
            for g,rv in sorted(gates_for(self.policy,a['kind'])[0].items()):
                v=m.verdict(i,g,rv)
                if g in human:rows.append(dict(artifact=i,gate=g,rule_version=rv,decision_sha256=digest(v) if v else None))
                if v and v['verdict']=='NEEDS REVIEW':
                    current={e.get('finding') for e in v['evidence'] if e.get('verdict')=='NEEDS REVIEW'}
                    choices=[r for r in m.d.get('resolutions',[]) if r.get('artifact')==i and r.get('gate')==g and r.get('rule_version')==rv and r.get('version')==a['version'] and r.get('fp')==a['fp'] and r.get('finding') in current]
                    if choices:rows.append(dict(artifact=i,gate=g,rule_version=rv,resolution_sha256=[digest(r) for r in choices]))
        return rows
    def policy_key(self,m,q,sid,late=None,review_refs=()):
        s,_=q['jobs'][sid];z={'policy':q['plan']['policy_sha256'],'definition':s.definition_sha256}
        late=self.sound_state(m,q,sid) if late is None else late
        if late is not None:z['late_sound_decision_scope']=digest(late)
        decisions=self.review_scope(m,review_refs)
        if decisions:z['input_human_review_scope']=digest(decisions)
        # Current global owner grant still required by real source/release
        # guards. Signer redecisions on one artifact invalidate only consumers.
        return digest(z)
    def stage_snapshot(self,m,q,sid,*,extra_refs=(),sound_cache=None):
        s,row=q['jobs'][sid];refs=set(row['inputs'])
        deps={}
        for dep in q['closure'][sid]:
            r=q['receipts'].get(dep);last=q['claims'].get(q['latest'].get(dep));need(last and last['status']=='COMPLETE' and r is not None and self.current_receipt(m,q['jobs'][dep][0],r),'dependency has no current scheduler receipt '+dep)
            require_retry_history(m,q,dep,before_ordinal=last['ordinal'])
            if not self.rewitness_current(m,q,dep):raise ManagerError('dependency requires current independent re-witness '+dep)
            late=self.sound_state(m,q,dep,sound_cache)
            if late is not None:need(late['ready'],'dependency late signed sound decision/receipt changed '+dep)
            need(self.policy_key(m,q,dep,late,review_refs=[x.id for x in r.snapshot.refs])==r.snapshot.policy_key,'dependency current review decision/receipt changed '+dep)
            if r.blocked and not s.diagnostic:raise ManagerError('dependency is gate-blocked/draft '+dep)
            deps[dep]=r;refs.update(x.id for x in (*r.outputs,*r.snapshot.refs))
        refs.update(extra_refs)
        actual=read_tree(m,refs)
        late=self.sound_state(m,q,sid,sound_cache)
        if late is not None and row.get('selected_inputs'):need(set(row['selected_inputs'])<=set(actual),'exact selected sound role absent from current dependency tree')
        policy_key=self.policy_key(m,q,sid,late,review_refs=actual)
        return D.check_snapshot(s,D.Snapshot(tuple(actual.values()),policy_key),deps)
    @staticmethod
    def commitment_floor(q):
        # Historical recorded charges are a conservative floor even if the
        # exact current accounting proof later becomes stale or incomplete.
        known=sum(c['measured_micro'] for c in q['costs'].values() if c['measured_micro'] is not None)
        reserved=sum(c['reserved_micro'] for c in q['claims'].values() if c['status']=='CLAIMED')
        return known,reserved
    def over_budget(self,q,quote=0):
        known,reserved=self.commitment_floor(q)
        return known+reserved+quote>q['plan']['budget']['cap_micro']
    def totals(self,q,m=None,verified=None):
        active=[c for c in q['claims'].values() if c['status']=='CLAIMED']
        current,stale=verified if verified is not None else self.verified_accounting(q,m) if m is not None else ({},list(q['costs']))
        known,reserved=self.commitment_floor(q)
        observed=[c['measured_micro'] for c in current.values() if c['measured_micro'] is not None]
        unknown=sorted(i for i in q['costs'] if i not in current or current[i]['exact_micro'] is None)
        cap=q['plan']['budget']['cap_micro'];remain=None if unknown or active else cap-known-reserved
        return dict(cap_micro=cap,measured_micro=known,measured_subtotal_micro=sum(observed) if observed else None,
            historical_recorded_floor_micro=known,exact_total_micro=None if unknown or active else known,unknown_claims=unknown,active_unmeasured_claims=sorted(c['claim_id'] for c in active),stale_accounting_claims=sorted(stale),reserved_micro=reserved,remaining_micro=remain,elapsed_wall_ns=max(0,self.clock()-q['created']),wall_budget_ns=q['plan']['budget']['wall_ns'])
    def issues(self,m,ids):
        return m.problems(list(ids),self.policy)
    def capability(self,q,sid,worker=None):
        s,row=q['jobs'][sid];p=q['plan'];w=[]
        for i,x in p['workers'].items():
            if worker is not None and i!=worker:continue
            if row['department'] in x['departments'] and set(row['capabilities'])<=set(x['capabilities']) and x['no_paid']:w.append(i)
        return w
    def readiness(self,m,q,sid,*,sound_cache=None):
        if sound_cache is None:sound_cache={} # per invocation; never persistent approval cache
        s,row=q['jobs'][sid];now=self.clock();j=q['latest'].get(sid);c=q['claims'].get(j);r=q['receipts'].get(sid)
        if c and c['status']=='CLAIMED':
            if digest(self.policy)!=q['plan']['policy_sha256']:return 'RECOVERY_REQUIRED',['policy changed while claimed; stop/reconcile before new work']
            if now>=c['expires_ns']:return 'RECOVERY_REQUIRED',['lease expired; actual worker must be stopped/reconciled, budget reservation retained']
            # BEGIN fixes a consuming attempt deadline independent of its
            # reservation lease; renewal cannot resurrect an expired run.
            if 'begin' in c and now>=c['begin']['deadline_ns']:return 'RECOVERY_REQUIRED',['execution deadline expired; actual worker must be stopped/reconciled, budget reservation retained']
            if self.over_budget(q):return 'RECOVERY_REQUIRED',['known/reserved cost exceeds cap; stop/reconcile worker, budget reservation retained']
            try:
                require_retry_history(m,q,c['stage'],before_ordinal=c['ordinal'])
                if self.stage_snapshot(m,q,sid,extra_refs=[x['id'] for x in c['snapshot']['refs']],sound_cache=sound_cache)!=D.Snapshot(tuple(D.Ref.from_dict(x) for x in c['snapshot']['refs']),c['snapshot']['policy_key']):return 'RECOVERY_REQUIRED',['claimed snapshot changed; stop/reconcile worker before reassignment']
            except Exception as e:return 'RECOVERY_REQUIRED',[str(e)]
            return 'CLAIMED',[c['worker']]
        if digest(self.policy)!=q['plan']['policy_sha256']:return 'STALE',['policy revision changed; queue must be revised explicitly']
        if r and c and c['status']=='COMPLETE':
            try:require_retry_history(m,q,sid,before_ordinal=c['ordinal'])
            except (ValueError,TypeError,KeyError,OSError) as e:return 'BLOCKED',['historical terminal evidence requires independent reconciliation: '+str(e)]
            if not self.current_receipt(m,s,r):return 'STALE',['receipt or exact registered input/output is stale']
            try:need(self.stage_snapshot(m,q,sid,extra_refs=[x.id for x in r.snapshot.refs],sound_cache=sound_cache)==r.snapshot,'current dependency snapshot differs')
            except Exception as e:return 'STALE',[str(e)]
            p=self.issues(m,[x.id for x in r.outputs])
            if not p and not self.rewitness_current(m,q,sid):return 'REVIEWED_PENDING_REWITNESS',['independent review must be re-witnessed against current source, gate rows and immutable receipt']
            if not p and not r.blocked:return 'COMPLETE',['current receipt; live runner gate witness still required before release']
            if not p and r.blocked:return 'REVIEWED_PENDING_REWITNESS',['historical blocked receipt remains immutable; actual ordinary runner re-witness required before dependent claim']
            return 'REVIEW' if p and all(x['code'] in ('NEEDS REVIEW','NO VERDICT','UNSIGNED','BAD SIGNATURE','STALE VERDICT') for x in p) else 'BLOCKED',[f"{x['code']} {x['artifact']} {x.get('gate') or ''}" for x in p] or ['historical blocked/draft receipt still requires ordinary runner re-witness; a human signature does not refresh it']
        if q['ordinals'].get(sid,0)>=s.max_attempts:return 'FAILED',['bounded attempt budget exhausted; new plan/review required']
        if self.over_budget(q):return 'BLOCKED',['known/reserved cost exceeds cap; current work requires budget reconciliation']
        try:require_retry_history(m,q,sid)
        except (ValueError,TypeError,KeyError,OSError) as e:return 'BLOCKED',['prior terminal evidence must be independently reconciled: '+str(e)]
        if active_retry_conflicts(q,sid):return 'BLOCKED',['active affected dependent must be stopped/reconciled before claim or retry']

        if now>=q['created']+q['plan']['budget']['wall_ns']:return 'BLOCKED',['project wall-time budget exhausted']
        if row['quote_micro']>0:return 'BLOCKED',['paid quote requires separate owner authorization; manager does not authorize spend']
        if not self.capability(q,sid):return 'BLOCKED',['no declared authorized no-paid worker capability: '+', '.join(row['capabilities'])]
        try:snap=self.stage_snapshot(m,q,sid,sound_cache=sound_cache)
        except Exception as e:return 'BLOCKED',[str(e)]
        late=self.sound_state(m,q,sid,sound_cache)
        if late is not None and not late['ready']:
            why=late['holds']+[t['role']+' '+t['artifact']['id']+' '+t['gate']+': '+t['reason'] for t in late['tasks']]
            return ('REVIEW' if any(t['actionable'] for t in late['tasks']) else 'BLOCKED'),why or ['exact current late sound review unavailable']
        issues=self.issues(m,[r.id for r in snap.refs])
        if issues and not s.diagnostic:
            return 'REVIEW' if all(x['code'] in ('NEEDS REVIEW','NO VERDICT','UNSIGNED','BAD SIGNATURE','STALE VERDICT') for x in issues) else 'BLOCKED',[f"{x['code']} {x['artifact']} {x.get('gate') or ''}" for x in issues]
        return 'READY',['exact registered input closure available']
    def status(self,*,routes=None):
        with self.lock():
            _,q=self.load();m=self.manifest(q['plan']['project']);now=self.clock();need(now>=q['last'],'clock moved backward; reconcile manager')
            rows={};allids=set();sound_cache={}
            for sid,(s,row) in q['jobs'].items():
                state,reasons=self.readiness(m,q,sid,sound_cache=sound_cache);latest=q['claims'].get(q['latest'].get(sid))
                rows[sid]=dict(state=state,department=row['department'],needs=list(s.needs),outputs=[o.id for o in s.outputs],reasons=reasons,attempts=q['ordinals'].get(sid,0),max_attempts=s.max_attempts,worker=latest['worker'] if latest else None,assignment_event=latest['assignment_event'] if latest else None,assignment_generation=latest['assignment_generation'] if latest else None,last_outcome=latest['status'] if latest else None)
                allids.update(row['inputs']);allids.update(o.id for o in s.outputs if o.id in m.d['artifacts'])
            P=self.issues(m,sorted(allids));owner=[];reviewer=[];sound=[]
            for sid in q['jobs']:
                z=self.sound_state(m,q,sid,sound_cache)
                if z is not None:sound.append(z)
            H=self.policy.get('human',{})
            for x in P:
                if H.get(x.get('gate'))=='owner' and x['code'] in ('NO VERDICT','UNSIGNED','BAD SIGNATURE','STALE VERDICT','NEEDS REVIEW','OWNER PLAYBACK SCOPE'):
                    try:r=fresh_ref(m,x['artifact']);a=m.d['artifacts'][r.id];rv=self.policy['gates'][a['kind']][x['gate']]
                    except (ManagerError,OSError,KeyError,ValueError,TypeError):continue
                    # Only parallel distinct owner decisions on this exact
                    # artifact may be requested together. An unapproved
                    # ancestor owner gate is a prerequisite, not a waiver.
                    other=[y for y in self.issues(m,[r.id]) if not(y.get('artifact')==r.id and H.get(y.get('gate'))=='owner' and y['code'] in ('NO VERDICT','UNSIGNED','BAD SIGNATURE','STALE VERDICT','NEEDS REVIEW','OWNER PLAYBACK SCOPE'))]
                    source=m.d.get('source',{})
                    if not m.source_ok():other.append(dict(code='SOURCE PERMISSION',artifact=r.id,gate=x['gate'],detail='current exact owner source grant required before this approval work order'))
                    try:refs=read_tree(m,[r.id]);closure=digest([asdict(refs[j]) for j in sorted(refs)])
                    except (ManagerError,OSError,KeyError,ValueError,TypeError) as e:
                        closure=None;other.append(dict(code='CURRENT SOURCE CLOSURE',artifact=r.id,gate=x['gate'],detail=str(e)[:240]))
                    scope=dict(artifact=asdict(r),gate=x['gate'],rule_version=rv,project=m.project,scope_id=m.d.get('scope_id'),source_event=source.get('event'),source_scope_sha256=digest(source['scope']) if isinstance(source.get('scope'),dict) else None,closure_sha256=closure)
                    owner.append(dict(problem=x,artifact=asdict(r),scope=scope,actionable=not other and not a.get('draft'),remaining=other,authority='EXACT OWNER DECISION WORK ORDER ONLY; no approval or signature'))
                if H.get(x.get('gate'))=='reviewer' and x['code'] in ('NO VERDICT','UNSIGNED','BAD SIGNATURE','STALE VERDICT','NEEDS REVIEW'):
                    try:
                        r=fresh_ref(m,x['artifact']);a=m.d['artifacts'][r.id]
                        scope=dict(artifact=asdict(r),gate=x['gate'],rule_version=self.policy['gates'][a['kind']][x['gate']])
                        other=[y for y in self.issues(m,[r.id]) if y.get('artifact')!=r.id or y.get('gate')!=x['gate']]
                        if x['gate']=='narration-witness':
                            # Exact original plan/reader/source lives outside the
                            # five-parent narration set; never infer it from files.
                            # Only report a scope when the current manager has
                            # exactly one original plan with both direct roles.
                            A=m.d['artifacts'];candidate=[]
                            for sid,(stage,job) in q['jobs'].items():
                                if list(job['output_kinds'].values())!=['reviewed-narration-timing']:continue
                                dep_ids=set(job['inputs'])|{o.id for dep in stage.needs for o in q['jobs'][dep][0].outputs}
                                if r.id not in dep_ids:continue
                                for i in sorted(dep_ids):
                                    b=A.get(i,{})
                                    if b.get('kind')!='plan-2' or b.get('draft'):continue
                                    par=[z['id'] for z in b['parents']]
                                    sources=[j for j in par if A[j]['kind']=='story-source'];readers=[j for j in par if A[j]['kind']=='story-reading']
                                    if len(sources)==len(readers)==1 and set(sources+readers)<=dep_ids and not any(A[j]['kind']=='reviewed-narration-timing' for j in par):candidate.append((sid,i,sources[0],readers[0]))
                            if len(candidate)==1:
                                sid,plan,source,reader=candidate[0];scope['target_stage']=sid;scope['source_roles']={k:asdict(fresh_ref(m,i)) for k,i in [('original_plan',plan),('source',source),('reader',reader)]}
                                scope['narration_inputs']=[asdict(fresh_ref(m,z['id'])) for z in a['parents']]
                                other+=self.issues(m,[plan,source,reader])
                                if not m.source_ok():other.append(dict(code='SOURCE PERMISSION',artifact=r.id))
                                # NAR-03 itself is waiting for this same signed
                                # reviewer evidence. Neither a generic waiver nor
                                # a machine FAIL qualifies as an actionable task.
                                rv=self.policy['gates'][a['kind']]['narration'];v=m.verdict(r.id,'narration',rv)
                                rows=v['evidence'] if v else []
                                if {e['rule'] for e in rows if e['verdict']=='PASS'}>={'NAR-02','CUT-01'} and all(e['verdict']=='PASS' or (e['rule']=='NAR-03' and e['verdict']=='NEEDS REVIEW') for e in rows):
                                    other=[y for y in other if not (y.get('artifact')==r.id and y.get('gate')=='narration' and y['code']=='NEEDS REVIEW')]
                            else:other.append(dict(code='EXACT SOURCE REVIEW SCOPE MISSING',artifact=r.id))
                        reviewer.append(dict(problem=x,scope=scope,actionable=not other and not a.get('draft') and m.source_ok(),remaining=other,authority='INDEPENDENT REVIEW REQUEST ONLY; no approval or signature'))
                    except (ManagerError,OSError,KeyError,ValueError,TypeError):continue
            # Exact late sound tasks supersede the generic source-gate row
            # of the same artifact/gate; keep distinct target stage scopes.
            for z in sound:
                for t in z['tasks']:
                    target=owner if t['role']=='owner' else reviewer;aid=t['artifact']['id'];g=t['gate']
                    target[:]=[x for x in target if not(x.get('problem',{}).get('artifact')==aid and x.get('problem',{}).get('gate')==g and x.get('sound_task') is not True)]
                    target.append(dict(problem=dict(code='LATE SOUND DECISION',artifact=aid,gate=g,detail=t['reason']),artifact=t['artifact'],scope=t,actionable=t['actionable'],remaining=z['holds'],sound_task=True,authority='EXACT SOUND REVIEW REQUEST ONLY; no approval or signature'))
            if q['plan']['release_requested'] and not m.source_ok():owner.append(dict(problem={'code':'SOURCE PERMISSION','artifact':'source'},artifact=None,actionable=all(r['state']=='COMPLETE' for r in rows.values())))
            doctor=self.doctor_plan(q,routes)
            verified=self.verified_accounting(q,m)
            need(self.manifest(q['plan']['project']).d==m.d,'manifest changed during status; refresh')
            return dict(project=q['plan']['project'],head=q['head'],jobs=rows,counts={v:sum(r['state']==v for r in rows.values()) for v in sorted({r['state'] for r in rows.values()})},budget=self.totals(q,m,verified),stage_accounting=AA.current_summary(q,verified[0],head_pinned=self.trusted_head is not None),owner_decisions=owner,reviewer_decisions=reviewer,sound_decisions=sound,doctor=doctor,authority='COORDINATION ONLY; runner witnesses and owner release unchanged')
    def doctor_plan(self,q,routes):
        p=q['plan'];missing=sorted(set(p['required_stages'])-set(q['jobs']));caps=[];gaps=[]
        for sid,(s,row) in q['jobs'].items():
            if not self.capability(q,sid):caps.append(dict(stage=sid,department=row['department'],capabilities=row['capabilities']))
            for oid,kind in row['output_kinds'].items():
                G,bad=gates_for(self.policy,kind)
                if bad:gaps.append(dict(stage=sid,artifact=oid,kind=kind,gate=None,reason=bad[0]))
                for g,rv in G.items():
                    if str(rv).startswith('not-'):gaps.append(dict(stage=sid,artifact=oid,kind=kind,gate=g,reason=str(rv)))
                    elif routes is not None and g not in self.policy.get('human',{}) and g not in routes.get(kind,{}):gaps.append(dict(stage=sid,artifact=oid,kind=kind,gate=g,reason='machine route not connected'))
        return dict(missing_stages=missing,missing_worker_capabilities=caps,gate_gaps=gaps,complete=routes is not None and not(missing or caps or gaps),structural_only=True,worker_capability_scope='declared roster, not verified executable performance',route_scope='current supplied runner routes' if routes is not None else 'policy only; machine route inspection missing')
    def snapshot_for(self,sid,extra_refs=()):
        """Runner/adapter helper, no job execution or claim."""
        with self.lock():
            _,q=self.load();m=self.manifest(q['plan']['project']);return self.stage_snapshot(m,q,sid,extra_refs=extra_refs)
    def claim(self,sid,worker,snapshot,lease_ns,*,retry_stale=False):
        need(isinstance(snapshot,D.Snapshot) and int_ge(lease_ns,1) and type(retry_stale) is bool,'typed exact snapshot and positive lease required')
        with self.lock():
            d,q=self.load();p=q['plan'];m=self.manifest(p['project']);s,row=q['jobs'][sid];now=self.clock()
            state,why=self.readiness(m,q,sid)
            need(state=='READY' or (state=='STALE' and retry_stale and digest(self.policy)==p['policy_sha256'] and q['ordinals'].get(sid,0)<s.max_attempts),f'{sid} not claimable: {state} {why}')
            need(now>=q['last'] and now+lease_ns<=q['created']+p['budget']['wall_ns'] and lease_ns<=int(s.timeout*1e9),'lease exceeds job/project time budget')
            need(worker in self.capability(q,sid,worker),'worker does not have declared no-paid capability')
            actual=self.stage_snapshot(m,q,sid,extra_refs=[x.id for x in snapshot.refs]);need(snapshot==actual,'claim snapshot differs from exact current registered closure')
            probs=self.issues(m,[r.id for r in snapshot.refs]);need(not probs or s.diagnostic,'claimed inputs have unresolved gates')
            require_retry_history(m,q,sid)
            need(not active_retry_conflicts(q,sid),'active affected dependent must be stopped/reconciled before claim or retry')
            active=[c for c in q['claims'].values() if c['status']=='CLAIMED'];used={k:0 for k in p['quotas']}
            need(not any(set(x['target_ids'])&{r.id for r in snapshot.refs} for x in active),'current selected/guard input producer still active')

            for c in active:
                for k,v in q['jobs'][c['stage']][0].demand().items():used[k]+=v
            need(all(used[k]+v<=p['quotas'][k] for k,v in s.demand().items()),'resource quota busy')
            need(sum(c['department']==row['department'] for c in active)<p['departments'][row['department']],'department quota busy')
            need(sum(c['worker']==worker for c in active)<p['workers'][worker]['slots'],'worker quota busy')
            cap=self.totals(q,m);quote=row['quote_micro'];need(quote==0,'paid stage not authorized by this manager')
            need(not self.over_budget(q,quote),'known/reserved cost exceeds cap')
            # Unknown historic charges remain unknown. A declared no-paid stage
            # may proceed with zero reservation; it must not claim zero cost.
            require_retry_history(self.manifest(p['project']),q,sid)
            body=dict(claim_id=uuid.uuid4().hex,stage=sid,worker=worker,department=row['department'],snapshot=snapshot.record(),key=D.key(s,snapshot),target_ids=[o.id for o in s.outputs],expires_ns=now+lease_ns,reserved_micro=quote,ordinal=q['ordinals'].get(sid,0)+1)
            return self.append(d,'CLAIM',body)['body']
    def reassign(self,claim_id,old_worker,new_worker,*,expected_head,expected_assignment,snapshot_sha256,reason):
        """Explicit atomic transfer of an unconsumed metadata lease.
        Running work requires independent reap/recovery; no process transfer.
        """
        need(hash_ok(expected_head) and hash_ok(expected_assignment) and hash_ok(snapshot_sha256),'exact independent head/assignment/checkpoint pins required')
        with self.lock():
            d,q=self.load();need(q['head']==expected_head,'stale reassignment journal head')
            c=q['claims'].get(claim_id);need(c and q['latest'].get(c['stage'])==claim_id,'unknown/obsolete claim')
            sid=c['stage'];s,_=q['jobs'][sid];m=self.manifest(q['plan']['project']);now=self.clock()
            b=dict(claim_id=claim_id,stage=sid,old_worker=old_worker,new_worker=new_worker,prior_assignment=expected_assignment,snapshot_sha256=snapshot_sha256,definition_sha256=s.definition_sha256,reason=reason)
            reassignment_valid(q['plan'],q['jobs'],q['claims'],c,b,now)
            need(self.readiness(m,q,sid)[0]=='CLAIMED' and self.stage_snapshot(m,q,sid,extra_refs=[r['id'] for r in c['snapshot']['refs']]).record()==c['snapshot'],'current checkpoint or policy changed; reconcile instead')
            need(self.manifest(q['plan']['project']).d==m.d,'manifest changed during reassignment')
            e=self.append(d,'REASSIGN',b)
            return dict(claim_id=claim_id,stage=sid,worker=new_worker,ordinal=c['ordinal'],expires_ns=c['expires_ns'],assignment_event=e['sha256'],journal_head=e['sha256'])
    def begin(self,claim_id,worker,attempt,snapshot,definition_sha256,run_budget_ns,*,prior_head=None):
        """Atomically consume one exact active claim before a worker starts.
        Lost response is durable uncertainty. Independent predecessor head may
        be an ancestor because nonconflicting claims advance the shared journal.
        """
        need(isinstance(snapshot,D.Snapshot) and D.token(attempt) and int_ge(run_budget_ns,1),'exact attempt/snapshot/budget required')
        with self.lock():
            d,q=self.load();c=q['claims'].get(claim_id);need(c is not None,'unknown execution claim')
            sid=c['stage'];s,row=q['jobs'][sid];now=self.clock()
            need(c['status']=='CLAIMED' and q['latest'].get(sid)==claim_id and c['worker']==worker and 'begin' not in c and now<c['expires_ns'],'claim already consumed, foreign or expired')
            need(not any(x.get('begin',{}).get('attempt')==attempt for x in q['claims'].values()),'physical execution attempt id already consumed by another claim')
            if c['assignment_generation']>0:need(prior_head is not None,'reassigned claim requires exact current handoff head')
            if prior_head is not None:
                need(hash_ok(prior_head),'independent prior journal head required')
                heads=[e['sha256'] for e in d['events']]
                need(prior_head in heads and c['assignment_event'] in heads[:heads.index(prior_head)+1],'current assignment absent from exact prior handoff head')
            m=self.manifest(q['plan']['project']);state,_=self.readiness(m,q,sid)
            need(state=='CLAIMED' and digest(self.policy)==q['plan']['policy_sha256'],'stale execution claim policy or input state')
            current=self.stage_snapshot(m,q,sid,extra_refs=[x.id for x in snapshot.refs])
            need(current==snapshot and snapshot.record()==c['snapshot'] and s.definition_sha256==definition_sha256 and D.key(s,snapshot)==c['key'],'execution attempt differs from exact durable claimed inputs/definition')
            body=dict(claim_id=claim_id,stage=sid,worker=worker,attempt=attempt,definition_sha256=definition_sha256,snapshot_sha256=digest(snapshot.record()),deadline_ns=min(c['expires_ns'],now+run_budget_ns),assignment_event=c['assignment_event'])
            e=self.append(d,'BEGIN',body)
            return dict(c,begin=dict(body,event=e['sha256']),begin_event_ns=e['time_ns'])
    def renew(self,claim_id,worker,lease_ns,*,assignment_event=None):
        need(int_ge(lease_ns,1),'positive renewal duration required')
        with self.lock():
            d,q=self.load();c=q['claims'][claim_id];sid=c['stage'];s,_=q['jobs'][sid];now=self.clock()
            assignment_current(c,assignment_event)
            need(c['status']=='CLAIMED' and c['worker']==worker and now<c['expires_ns'],'expired or foreign claim cannot renew')
            m=self.manifest(q['plan']['project']);state,_=self.readiness(m,q,sid);need(state=='CLAIMED','stale claim cannot renew')
            expiry=now+lease_ns;need(expiry<=q['created']+q['plan']['budget']['wall_ns'] and expiry<=c['started_ns']+int(s.timeout*1e9),'renewal exceeds job/project budget')
            return self.append(d,'RENEW',dict(claim_id=claim_id,stage=sid,expires_ns=expiry,assignment_event=c['assignment_event']))
    def _accounting_readback(self,m,c,bundle,pins,receipt,upper_ns):
        need(isinstance(bundle,dict) and set(bundle)=={'plan','log','receipts','ledger'} and isinstance(pins,dict) and set(pins)==set(bundle),'exact four accounting references and independent pins required')
        need(all(isinstance(r,D.Ref) for r in bundle.values()) and len({r.id for r in bundle.values()})==4,'invalid/aliased accounting evidence roles')
        raw={}
        for k,r in bundle.items():
            need(m.d['artifacts'].get(r.id,{}).get('kind') in ('data','report'),'accounting evidence must be typed metadata')
            file=m.file(r.id);need(file.suffix=='.json' and file.stat().st_size<=16*1024*1024,'accounting evidence must be bounded local JSON')
            need(fresh_ref(m,r.id)==r and r.sha256==pins[k],'stale accounting proof '+k);raw[k]=file.read_bytes()
        try:report,log,execution=AA.exact(raw,pins,c,receipt,upper_ns)
        except (ValueError,TypeError,KeyError,AttributeError) as e:raise ManagerError(str(e)) from e
        return dict(exact_micro=report['cost']['exact_total_micro'],measured_micro=report['cost']['measured_subtotal_micro'],report_sha256=digest(report),refs={k:asdict(v) for k,v in bundle.items()},pins=pins,reason='independent pinned accounting structural report',run_id=log['run_id'],attempts=[dict(id=r['id'],status=r['status'],outputs=r['outputs']) for r in log['attempts']],findings=report['findings'],execution=execution)
    def accounting(self,m,c,bundle,pins,verify_accounting,receipt=None):
        unknown=dict(exact_micro=None,measured_micro=None,report_sha256=None,refs=None,pins=None,reason='no independent complete charge evidence; cost unknown')
        if bundle is None:
            need(pins is None,'partial accounting evidence')
            return unknown
        need(callable(verify_accounting) and verify_accounting(bundle,pins) is True,'accounting pins require independent caller verification')
        out=self._accounting_readback(m,c,bundle,pins,receipt,self.clock())
        need(self.manifest(m.project).d==m.d,'manifest changed during accounting readback')
        return out
    def verified_accounting(self,q,m):
        current={};stale=[]
        for i,v in q['costs'].items():
            if v['refs'] is None:continue
            try:
                c=q['claims'][i];receipt=D.Receipt.from_dict(c['settlement']['receipt']) if c['settlement']['receipt'] is not None else None
                need('execution' in v,'legacy accounting lacks exact consuming attempt/time binding')
                fresh=self._accounting_readback(m,c,{k:D.Ref.from_dict(r) for k,r in v['refs'].items()},v['pins'],receipt,c['ended_ns'])
                need(fresh==v,'current independent accounting differs from recorded result')
                current[i]=fresh
            except (ValueError,OSError,KeyError,TypeError,AttributeError):stale.append(i)
        need(self.manifest(m.project).d==m.d,'manifest changed during accounting status replay')
        return current,stale
    def verify_publication_claim(self,claim_id,worker,attempt,snapshot):
        with self.lock():
            _,q=self.load();c=q['claims'].get(claim_id);m=self.manifest(q['plan']['project'])
            need(c and c['status']=='CLAIMED' and c['worker']==worker and c.get('begin',{}).get('attempt')==attempt and self.clock()<c['begin']['deadline_ns'],'publication lacks current exact consuming claim')
            need(snapshot.record()==c['snapshot'] and self.readiness(m,q,c['stage'])[0]=='CLAIMED','publication claim/input/terminal history stale; stop and reconcile')
            return True
    def finish(self,claim_id,worker,*,receipt=None,error='',verify_receipt=None,terminal_evidence=None,verify_terminal=None,bundle=None,pins=None,verify_accounting=None,assignment_event=None):
        """Only runner adapter calls success. Exact closure is revalidated; an
        arbitrary signed name/hash or local claim never replaces runner gates.
        Every successful settlement requires a durable BEGIN; pre-BEGIN
        historical complete journals fail closed, never silently upgraded."""
        with self.lock():
            d,q=self.load();c=q['claims'][claim_id];sid=c['stage'];s,row=q['jobs'][sid];m=self.manifest(q['plan']['project'])
            assignment_current(c,assignment_event)
            need(c['status']=='CLAIMED' and c['worker']==worker and self.clock()<c['expires_ns'],'foreign/expired claim must be recovered, not finished')
            need(digest(self.policy)==q['plan']['policy_sha256'],'policy changed; stop/recover claim first')
            cost=self.accounting(m,c,bundle,pins,verify_accounting,receipt)
            rec=None
            if receipt is not None:
                require_retry_history(m,q,c['stage'],before_ordinal=c['ordinal'])
                need(isinstance(receipt,D.Receipt) and receipt.stage==sid and receipt.key==c['key'] and receipt.snapshot.record()==c['snapshot'] and ('begin' in c and receipt.attempt==c['begin']['attempt'] and self.clock()<c['begin']['deadline_ns']),'receipt is not this claimed stage/exact consuming attempt/inputs')
                need(self.current_receipt(m,s,receipt),'receipt stale against current manifest')
                need(callable(verify_receipt) and verify_receipt(m,s,receipt) is True,'runner must independently reverify actual publication and gate evidence')
                current_snapshot=self.stage_snapshot(m,q,sid,extra_refs=[x['id'] for x in c['snapshot']['refs']]);need(current_snapshot==receipt.snapshot,'inputs changed after claim')
                for x in receipt.outputs:
                    need(m.d['artifacts'][x.id]['kind']==row['output_kinds'][x.id],'wrong output artifact kind')
                    parent_tree=read_tree(m,[x.id]);need(all(parent_tree.get(r.id)==r for r in receipt.snapshot.refs),'output not descended from exact claimed inputs')
                issues=self.issues(m,[x.id for x in receipt.outputs]);need(not issues or receipt.blocked,'receipt hides unresolved output gates')
                if cost.get('attempts') is not None:
                    need(any(a['id']==receipt.attempt and a['status'] in ('success','cached') and a['outputs']=={x.id:x.sha256 for x in receipt.outputs} for a in cost['attempts']),'accounting proof missing exact scheduler attempt/output')
                require_retry_history(self.manifest(q['plan']['project']),q,sid,before_ordinal=c['ordinal'])
                rec=receipt.record();outcome='COMPLETE'
            else:
                need(isinstance(error,str) and error.strip(),'failed attempt must explain why')
                check_terminal(m,q,c,terminal_evidence);need(callable(verify_terminal) and verify_terminal(c,terminal_evidence) is True,'failed attempt requires current independent terminal/reaped evidence')
                check_terminal(self.manifest(q['plan']['project']),q,c,terminal_evidence)
                outcome='FAILED'
            return self.append(d,'FINISH',dict(claim_id=claim_id,stage=sid,outcome=outcome,receipt=rec,error=error[:500],cost=cost,terminal_evidence=asdict(terminal_evidence) if terminal_evidence else None,assignment_event=c['assignment_event']))
    def recover(self,claim_id,*,evidence,verify_reaped,bundle=None,pins=None,verify_accounting=None,reason='worker cap or crash',assignment_event=None):
        """Recovery never treats an expired lease as a dead worker. Adapter
        verifies process stopped/reaped or external session reconciliation."""
        with self.lock():
            d,q=self.load();c=q['claims'][claim_id];m=self.manifest(q['plan']['project'])
            assignment_current(c,assignment_event)
            need(c['status']=='CLAIMED','recovery requires active current claim');check_terminal(m,q,c,evidence)
            need(callable(verify_reaped) and verify_reaped(c,evidence) is True,'actual worker stop/reap must be independently verified')
            check_terminal(self.manifest(q['plan']['project']),q,c,evidence)
            cost=self.accounting(m,c,bundle,pins,verify_accounting)
            return self.append(d,'RECOVER',dict(claim_id=claim_id,stage=c['stage'],outcome='PAUSED',receipt=None,error=str(reason)[:500],reap_evidence=asdict(evidence),cost=cost,assignment_event=c['assignment_event']))
    def rewitness(self,sid,project_path,project_sha256,*,desk=None):
        """Append exact read-only metadata review proof after ordinary gate
        recomputation. No worker, lease, retry, charge, or old receipt edit."""
        from studio import review_rewitness as RW
        with self.lock():
            d,q=self.load();m=self.manifest(q['plan']['project']);s,row=q['jobs'][sid]
            need(sid in q['latest'],'no historical completed receipt')
            cid=q['latest'][sid];claim=q['claims'][cid]
            need(claim['status']=='COMPLETE' and claim['settlement']['receipt'] is not None,'no historical completed receipt')
            orig=D.Receipt.from_dict(claim['settlement']['receipt'])
            need(orig.blocked and not s.diagnostic and self.current_receipt(m,s,orig),'historical receipt not current blocked nondraft')
            need(not any(c['status']=='CLAIMED' for c in q['claims'].values()),'reconcile all active leases first')
            need(self.stage_snapshot(m,q,sid,extra_refs=[x.id for x in orig.snapshot.refs])==orig.snapshot,'current exact dependency snapshot differs')
            p=Path(project_path);need(p.is_absolute() and p.resolve()==p,'explicit exact project path required')
            proof=RW.derive(m,q,sid,orig,p,project_sha256,self.policy,recompute=True,desk=desk)
            fresh=self.manifest(q['plan']['project'])
            need(self.current_receipt(fresh,s,orig) and fresh.d==m.d,'source/gates changed during re-witness')
            RW.remember(fresh,proof)
            previous=q['rewitnesses'].get(sid)
            if previous==proof:return dict(format=RW.FORMAT,state='CURRENT_REWITNESS',stage=sid,head=q['head'],proof_sha256=digest(proof),no_new_attempt=True)
            e=self.append(d,'REWITNESS',dict(claim_id=cid,stage=sid,proof=proof))
            return dict(format=RW.FORMAT,state='REWITNESSED',stage=sid,head=e['sha256'],proof_sha256=digest(proof),no_new_attempt=True)
    def _resume_receipt_current(self,m,q,r):
        sid=r.stage;latest=q['claims'].get(q['latest'].get(sid))
        if digest(self.policy)!=q['plan']['policy_sha256'] or not latest or latest['status']!='COMPLETE' or q['receipts'].get(sid)!=r:return False
        if not self.current_receipt(m,q['jobs'][sid][0],r) or not self.rewitness_current(m,q,sid):return False
        try:
            require_retry_history(m,q,sid,before_ordinal=latest['ordinal'])
            # Same exact dependency/current review/re-witness closure as a
            # new ordinary claim. No bare frozen policy digest cache bypass.
            return self.stage_snapshot(m,q,sid,extra_refs=[x.id for x in r.snapshot.refs])==r.snapshot
        except (ValueError,TypeError,OSError,KeyError):return False
    def cache_receipt_current(self,r):
        with self.lock():
            _,q=self.load();m=self.manifest(q['plan']['project'])
            return self._resume_receipt_current(m,q,r)
    def scheduler_receipts(self):
        # Advisory cache; adapter also checks live bytes/lineage/gates.
        with self.lock():
            _,q=self.load();m=self.manifest(q['plan']['project'])
            return [r for r in q['receipts'].values() if self._resume_receipt_current(m,q,r)]

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',required=True);p.add_argument('--journal',required=True)
    sub=p.add_subparsers(dest='cmd',required=True);a=sub.add_parser('init');a.add_argument('plan')
    sub.add_parser('status');sub.add_parser('doctor');sub.add_parser('commands')
    a=sub.add_parser('rewitness');a.add_argument('stage');a.add_argument('--project',required=True);a.add_argument('--project-sha256',required=True)
    a=sub.add_parser('snapshot');a.add_argument('stage');a.add_argument('--extra',action='append',default=[])
    a=sub.add_parser('claim');a.add_argument('stage');a.add_argument('worker');a.add_argument('snapshot');a.add_argument('--lease-ns',type=int,required=True);a.add_argument('--retry-stale',action='store_true')
    a=sub.add_parser('renew');a.add_argument('claim_id');a.add_argument('worker');a.add_argument('--lease-ns',type=int,required=True);a.add_argument('--assignment-event')
    ns=p.parse_args(argv)
    try:
        import policy
        m=Manager(ns.journal,ns.manifest,policy.POLICY)
        if ns.cmd=='init':out=m.initialize(strict(Path(ns.plan).read_bytes()))
        elif ns.cmd in ('status','doctor'):
            import gateset
            out=m.status(routes=gateset.ROUTES);out=out['doctor'] if ns.cmd=='doctor' else out
        elif ns.cmd=='rewitness':out=m.rewitness(ns.stage,ns.project,ns.project_sha256)
        elif ns.cmd=='snapshot':out=m.snapshot_for(ns.stage,ns.extra).record()
        elif ns.cmd=='claim':
            d=strict(Path(ns.snapshot).read_bytes());out=m.claim(ns.stage,ns.worker,D.Snapshot(tuple(D.Ref.from_dict(r) for r in d['refs']),d['policy_key']),ns.lease_ns,retry_stale=ns.retry_stale)
        elif ns.cmd=='renew':out=m.renew(ns.claim_id,ns.worker,ns.lease_ns,assignment_event=ns.assignment_event)
        else:out=dict(commands=['init','status','doctor','rewitness','snapshot','claim','renew','commands'],note='metadata only; no executor. finish/recover require trusted runner callbacks; release is the existing runner.')
        print(json.dumps(out,indent=2,sort_keys=True));return 0
    except (ManagerError,D.ScheduleError,AC.AccountingError,ValueError,TypeError,KeyError,OSError) as e:print('REFUSED:',e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
