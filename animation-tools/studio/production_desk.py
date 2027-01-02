"""Actual metadata production desk over the existing validated runner/Manager.

No worker execution, provider dispatch, cost authorization, media, signing or
publication. The Manager is the sole durable lease/attempt journal. Missing
canonical roles are real blockers, not invented runnable stages. A handoff is
a reservation for bounded code/data-only work, never command execution.
"""
import argparse,json,os,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:]=[str(HERE),str(HERE.parent),*[x for x in sys.path if x not in (str(HERE),str(HERE.parent))]]
import manager as MG,dag_scheduler as D,run as RUN,policy as PL,gateset as GS
# The manager must be the real studio implementation, not a same-named
# regression/helper module encountered via a caller's path order.
if Path(MG.__file__).resolve()!=HERE/'manager.py':
    from studio import manager as MG
import production_contract as PC
FORMAT='production-desk-1';REPORT='production-desk-status-1'
# Metadata-only scope is deliberately narrower than all runner output types.
# Actual command execution remains unauthorized even in this list.
METADATA_SUFFIX={'.json','.md','.txt','.csv'}
class Refused(ValueError):pass
def need(x,why):
    if not x:raise Refused(why)
def sha(b):return PC.sha(b)
def strict_pin(path,pin):
    b=Path(path).read_bytes();need(PC.hash_ok(pin) and sha(b)==pin,'exact independent input byte pin differs');return b,MG.strict(b)
def safe_metadata(o):return MG.metadata_output(o['kind'],o['path'])
def srcid(path,home):
    p=Path(path).resolve();return 'src:'+os.path.relpath(p,RUN.R if RUN.inside(p,(RUN.R,)) else Path(home).resolve())
def actual_paths(project,home):
    """Same static code closure and source ID convention as the real runner.
    No registration or commands; absent code/source remains an explicit hold.
    """
    sources={};codes={};expected={};issues={};entries=[]
    def add(i,p,k,h):
        old=expected.get(i)
        need(old is None or old[:2]==(p,k) and (old[2] is None or h is None or old[2]==h),'colliding source/code artifact identity '+i)
        expected[i]=(p,k,h if h is not None else old[2] if old else None)
    for s in project['stages']:
        sid=s['id']
        if 'files' in s:
            rows=PC.source_outputs(s,home,PL.POLICY,RUN.R);sources[sid]=[r['id'] for r in rows]
            for r in rows:add(r['id'],Path(r['path']).resolve(),r['kind'],r.get('hash'))
        else:
            cwd=RUN.R/s.get('cwd','.');code_entries=[]
            for x in s['run'][1:]:
                if any(k in x for k in ('{stage}','{out}','{inputs}')):continue
                p=Path(x.replace('{root}',str(RUN.R)).replace('{py}',sys.executable));p=p if p.is_absolute() else cwd/p
                if p.suffix!='.py':continue
                if not RUN.inside(p,(RUN.R,home)) or not p.is_file():
                    issues.setdefault(sid,[]).append('unavailable or outside exact Python entry/closure');continue
                code_entries.append(p);entries.append((sid,p))
            if not code_entries:issues.setdefault(sid,[]).append('no actual registered Python code closure; arbitrary command not claimable')
            codes[sid]=[]
    # One immutable multi-root closure per actual_paths call, never across
    # freshness checks. First-read stamps/digests and positive/negative
    # import paths are verified before any per-stage result is returned.
    from studio.code_closure import FrozenClosure,ClosureChanged
    scan=FrozenClosure(RUN.R,RUN.SKIP)
    # A preview can declare the same worker for each frame. Keep distinct
    # lexical entry paths (including aliases) for independent path probes.
    roots=list(dict.fromkeys(p for _,p in entries))
    closures=scan.walk_many(roots,ignore_syntax=True)
    identities={};by_entry={}
    for p,paths in zip(roots,closures,strict=True):
        ids=[]
        for c in paths:
            if c not in identities:
                # walk_many returns canonical members. Register every distinct
                # path with add(), even if another path produced the same ID.
                i=srcid(c,home)
                if c.resolve()!=c:raise ClosureChanged('script path changed during desk inventory')
                add(i,c,'code',None)
                identities[c]=i
            ids.append(identities[c])
        by_entry[p]=tuple(ids)
    for sid,p in entries:
        codes[sid].append(p)
    for sid,paths in codes.items():
        # One closure is already unique. Several roots in a single command
        # can overlap, so retain the first appearance of each code ID.
        codes[sid]=(list(by_entry[paths[0]]) if len(paths)==1 else
                    list(dict.fromkeys(i for p in paths for i in by_entry[p])))
    # Cover the ID resolution and distribution window as well as traversal.
    scan.verify()
    return sources,codes,expected,issues

def configuration(p,scope_sha,project_raw,conf):
    need(set(conf)=={'format','project_sha256','scope_sha256','budget','departments','workers','quotas','jobs'} and conf['format']==FORMAT and conf['project_sha256']==sha(project_raw) and conf['scope_sha256']==scope_sha,'desk configuration not bound to exact project/source scope')
    executable={s['id']:s for s in p['stages'] if 'run' in s}
    need(set(conf['jobs'])==set(executable),'exact per-stage department capability/time/credit/priority roster required')
    req={};meta={}
    for sid,s in executable.items():
        q=conf['jobs'][sid];need(set(q)=={'department','capabilities','resources','quote_micro','credits_units','estimated_wall_ns','priority','work_mode'},'invalid job requirement fields')
        need(q['department']==s.get('department') and q['department'] in conf['departments'],'job department differs from validated project')
        need(type(q['credits_units']) is int and q['credits_units']>=0 and type(q['estimated_wall_ns']) is int and q['estimated_wall_ns']>0 and type(q['priority']) is int and 0<=q['priority']<=100,'unknown credit/time/priority estimate')
        need(q['work_mode'] in ('CODE_ONLY','PRODUCTION','INDEPENDENT_REVIEW','OWNER_DECISION'),'unknown worker mode')
        req[sid]={k:q[k] for k in ('department','capabilities','resources','quote_micro')};meta[sid]=q
    return req,meta

class Desk:
    def __init__(self,project,out,scope,scope_sha,config,config_sha,*,journal=None,head=None,clock=time.time_ns):
        self.project_file=Path(project).resolve();self.project_raw=self.project_file.read_bytes();MG.strict(self.project_raw)
        self.scope_raw,_=strict_pin(scope,scope_sha);self.scope_sha=scope_sha;self.config_raw,self.conf=strict_pin(config,config_sha);self.config_sha=config_sha
        self.P,self.home,self.out=RUN.load(self.project_file,out);need(MG.strict(self.project_raw)==self.P,'project changed during validation')
        self.manifest_path=self.out/'manifest.json';self.journal=Path(journal or self.out/'manager.json').resolve();need(self.journal.parent==self.out.resolve(),'journal must remain beside exact project manifest')
        self.manager=MG.Manager(self.journal,self.manifest_path,PL.POLICY,clock=clock,trusted_head=head)
        self.config_path=Path(config).resolve();self.scope_path=Path(scope).resolve()
        self.contract=PC.examine(self.project_raw,self.scope_raw,scope_sha,policy=PL.POLICY,routes=GS.ROUTES,root=RUN.R,home=self.home)
        need(not any(x['code']=='SOURCE_PIN_MISMATCH' for x in self.contract['structural_faults']),'canonical source bytes disagree with independently pinned scope')
        req,self.meta=configuration(self.P,scope_sha,self.project_raw,self.conf);self.requirements=req
        self.source_ids,self.code_ids,self.paths,self.static_issues=actual_paths(self.P,self.home)
        self.stages={s['id']:s for s in self.P['stages']}
        # Every actual executable stage is owed. Missing canonical roles are
        # separately reported by the canonical contract, not fake jobs.
        self.plan=MG.plan_from_validated_project(self.P,PL.POLICY,source_ids=self.source_ids,code_ids=self.code_ids,requirements=req,workers=self.conf['workers'],departments=self.conf['departments'],quotas=self.conf['quotas'],budget=self.conf['budget'],required_stages=list(self.stages),release_requested=False)
        # Bind coordination-only priority/credit/time/scope metadata into the
        # existing immutable stage definition, without inventing a second
        # queue/journal. Any later runner adapter must consume these exact
        # Manager Stage records rather than recompute its old default key.
        for row in self.plan['jobs']:
            row['stage']['definition_sha256']=MG.digest([row['stage']['definition_sha256'],self.config_sha,self.scope_sha])
        MG.normalize_plan(self.plan)
    def fresh(self):
        need(self.project_file.read_bytes()==self.project_raw and self.scope_path.read_bytes()==self.scope_raw and self.config_path.read_bytes()==self.config_raw,'desk source/project/config changed; rebuild exact work plan')
        need(actual_paths(self.P,self.home)==(self.source_ids,self.code_ids,self.paths,self.static_issues),'current static code closure or declared source paths changed; explicit Manager reconciliation required')
    def initialize(self):
        self.fresh();self.manager.initialize(self.plan);return self.status()
    def _record(self):
        self.fresh();_,q=self.manager.load();need(MG.digest(q['plan'])==MG.digest(self.plan),'persistent Manager plan differs from validated graph/requirements; explicit reconciliation required')
        return q,self.manager.manifest(self.P['name'])
    def path_problems(self,m,ids):
        out=[]
        for i in sorted(set(ids)&set(self.paths)):
            p,kind,h=self.paths[i];a=m.d['artifacts'].get(i)
            try:
                need(a and a['kind']==kind and m.file(i).resolve()==p,'registered source/code role or path differs')
                r=MG.fresh_ref(m,i);need(h is None or h==r.sha256,'declared source asset hash differs')
            except (ValueError,TypeError,KeyError,OSError) as e:out.append(dict(artifact=i,reason=str(e)))
        return out
    def witness_problems(self,m,ids):
        return m.unwitnessed(ids,PL.POLICY,GS.witness(m))
    def _jobs(self,q,m,st):
        plan=q['plan'];active=[c for c in q['claims'].values() if c['status']=='CLAIMED'];used={k:0 for k in plan['quotas']}
        for c in active:
            for k,v in q['jobs'][c['stage']][0].demand().items():used[k]+=v
        result=[]
        for sid,row in st['jobs'].items():
            spec,job=q['jobs'][sid];mode=self.meta[sid];s=self.stages[sid];state=row['state'];reasons=list(row['reasons']);eligible=[];snap=None;repair=False
            if state=='COMPLETE':
                ids=[o.id for o in spec.outputs]
                w=self.witness_problems(m,ids)
                if w:state='AWAITING_REWITNESS';reasons.extend(x['code']+' '+x['artifact']+'/'+str(x['gate']) for x in w)
                else:state='CURRENT_RECEIPT_ONLY'
            elif state=='REVIEW':
                late=next((z for z in st.get('sound_decisions',[]) if z['stage']==sid and not z['ready']),None)
                state='AWAITING_OWNER_DECISION' if late and any(t['role']=='owner' and t['actionable'] for t in late['tasks']) else 'AWAITING_INDEPENDENT_REVIEW'
            elif state in ('READY','STALE'):
                if state=='STALE' or row['attempts']>0:state='REPAIR_REQUIRED';repair=True
                if row['attempts']>=row['max_attempts']:state='FAILED';reasons.append('bounded attempts exhausted')
                try:snap=self.manager.stage_snapshot(m,q,sid)
                except Exception as e:state='BLOCKED';reasons.append(str(e))
                if snap:
                    ids=[r.id for r in snap.refs];source=self.path_problems(m,ids)
                    guards=self.manager.issues(m,ids);w=self.witness_problems(m,ids)
                    if source:state='BLOCKED';reasons.extend(x['artifact']+': '+x['reason'] for x in source)
                    if guards or w:
                        state='AWAITING_INDEPENDENT_REVIEW' if not any(x['code']=='FAIL' for x in guards) else 'BLOCKED'
                        reasons.extend(x['code']+' '+x['artifact']+'/'+str(x.get('gate')) for x in guards+w)
            if state in ('READY','REPAIR_REQUIRED') and mode['work_mode']!='CODE_ONLY':
                state={'PRODUCTION':'PRODUCTION_HELD','INDEPENDENT_REVIEW':'AWAITING_INDEPENDENT_REVIEW','OWNER_DECISION':'AWAITING_OWNER_DECISION'}[mode['work_mode']]
            if state in ('READY','REPAIR_REQUIRED'):
                if st['budget']['historical_recorded_floor_micro']+st['budget']['reserved_micro']>st['budget']['cap_micro']:
                    state='BLOCKED';reasons.append('known/reserved cost exceeds cap; current work requires budget reconciliation')
                elif mode['quote_micro']!=0 or mode['credits_units']!=0:state='PAID_OR_CREDIT_HELD';reasons.append('zero authorized paid/credit execution only')
                elif self.static_issues.get(sid):state='BLOCKED';reasons+=self.static_issues[sid]
                elif RUN.media_stage(s):
                    state='PRODUCTION_HELD';reasons.append('stage requires actual independently authorized media access or execution, even if it only emits JSON')
                elif any(not safe_metadata(o) for o in s['makes']):
                    state='PRODUCTION_HELD';reasons.append('output is not a code-only metadata handoff; no media/production authorization')
                elif mode['estimated_wall_ns']>min(int(spec.timeout*1e9),max(0,st['budget']['wall_budget_ns']-st['budget']['elapsed_wall_ns'])):
                    state='TIME_HELD';reasons.append('declared estimate exceeds remaining job/project wall budget')
                else:
                    enough=all(used[k]+v<=plan['quotas'][k] for k,v in spec.demand().items()) and sum(c['department']==job['department'] for c in active)<plan['departments'][job['department']]
                    if enough:
                        eligible=[w for w in self.manager.capability(q,sid) if sum(c['worker']==w for c in active)<plan['workers'][w]['slots']]
                    if not eligible:state='WAIT_CAPACITY';reasons.append('current worker/department/resource lease quota unavailable')
                    elif not repair:state='READY_CODE_ONLY'
            role=[r['role'] for r in self.contract['bound_rows'] if r['stage']==sid]
            result.append(dict(stage=sid,department=row['department'],roles=role,state=state,manager_state=row['state'],reasons=list(dict.fromkeys(reasons)),needs=row['needs'],outputs=row['outputs'],attempts=row['attempts'],max_attempts=row['max_attempts'],last_claim=q['latest'].get(sid),last_outcome=row['last_outcome'],worker=row['worker'],assignment_event=row['assignment_event'],assignment_generation=row['assignment_generation'],eligible_workers=sorted(eligible),capabilities=job['capabilities'],resources=dict(spec.resources),quote_micro=mode['quote_micro'],credits_units=mode['credits_units'],estimated_wall_ns=mode['estimated_wall_ns'],priority=mode['priority'],downstream_count=sum(sid in v for v in q['closure'].values()),snapshot_sha256=MG.digest(snap.record()) if snap else None))
        return sorted(result,key=lambda x:(x['state']!='READY_CODE_ONLY',-x['priority'],-x['downstream_count'],x['estimated_wall_ns'],x['stage']))
    def status(self):
        q,m=self._record();st=self.manager.status(routes=GS.ROUTES);need(q['head']==st['head'],'manager changed during desk status; refresh')
        rows=self._jobs(q,m,st)
        from studio import population_work_record as PW
        population_work=PW.current(m,RUN.R,self.P)
        from studio import panel_state_work_record as PS
        panel_state_work=PS.current(m,RUN.R,self.P)
        from studio import recurring_state_work_record as RS
        recurring_state_work=RS.current(m,RUN.R,self.P)
        q2,m2=self._record();need(q2['head']==q['head'] and m2.d==m.d,'current manager/manifest changed during desk planning')
        return dict(format=REPORT,project=self.P['name'],project_sha256=sha(self.project_raw),scope_sha256=self.scope_sha,config_sha256=self.config_sha,head=q['head'],head_independently_pinned=self.manager.trusted_head is not None,queue=rows,budget=st['budget'],stage_accounting=st['stage_accounting'],owner_decisions=st['owner_decisions'],reviewer_decisions=st['reviewer_decisions'],sound_decisions=st.get('sound_decisions',[]),source_population_work=population_work,chapter_panel_state_work=panel_state_work,recurring_source_state_work=recurring_state_work,canonical_inventory=dict(status=self.contract['status'],faults=self.contract['structural_faults'],holds=self.contract['holds']),doctor=st['doctor'],release_ready=False,authority='COORDINATION_ONLY_NO_MEDIA_PROVIDER_OR_WORKER_EXECUTION')
    def claim(self,worker,lease_ns,*,stage=None,head,retry_claim=None,repair_reason=None,execution_task_id=None,retake_artifact=None,retake_task_id=None):
        st=self.status();need(st['head']==head,'stale desk journal head; refresh')
        # A scoped recovery request is not a request for the next arbitrary
        # ready job. Filter by exact prior claim before applying queue priority.
        retry_requested=any(v is not None for v in (retry_claim,repair_reason,execution_task_id,retake_artifact,retake_task_id))
        if retry_requested:
            need(isinstance(retry_claim,str) and retry_claim and isinstance(repair_reason,str) and repair_reason.strip(),'repair requires explicit prior claim and reason')
        rows=[r for r in st['queue'] if (stage is None or r['stage']==stage) and worker in r['eligible_workers'] and ((r['state']=='REPAIR_REQUIRED' and retry_claim==r['last_claim']) if retry_requested else r['state']=='READY_CODE_ONLY')]
        need(rows,'no exact eligible code-only claim (repair requires explicit prior claim and reason)')
        row=rows[0];need(not RUN.media_stage(self.stages[row['stage']]),'signed media scope cannot be reserved as code-only')
        need(type(lease_ns) is int and lease_ns>=row['estimated_wall_ns'],'claim lease shorter than declared work estimate')
        q,m=self._record();need(q['head']==head,'manager changed before claim')
        execution_scope=None
        if row['state']=='REPAIR_REQUIRED':
            prior=q['claims'][row['last_claim']]
            if prior['status'] in ('FAILED','PAUSED'):
                need(retake_artifact is None and retake_task_id is None,'execution retry cannot include unrelated artifact retake scope')
                report=self.retake_status(stage=row['stage']);need(report['head']==head,'stale execution retake head')
                hits=[t for t in report['execution_tasks'] if t['prior_claim']==retry_claim and t['actionable']]
                need(len(hits)==1 and (execution_task_id is None or hits[0]['id']==execution_task_id),'exact current scoped execution retake unavailable')
                execution_scope=hits[0]
            else:
                need(execution_task_id is None and retake_artifact and retake_task_id,'stale completed artifact requires exact scoped retake task only')
                report=self.retake_status(artifact=retake_artifact);need(report['head']==head,'stale artifact retake head')
                hits=[t for t in report['tasks'] if t['id']==retake_task_id and t['target_stage']==row['stage'] and t['prior_claim']==retry_claim and t['actionable'] and t['category'] in ('STALE_ARTIFACT_RECOMPUTE_REQUIRED','CODE_ONLY_RETAKE_REQUIRED')]
                need(len(hits)==1,'exact current artifact retake unavailable')
        else:need(not retry_requested,'retry scope cannot reserve an unrelated first claim')

        snap=self.manager.snapshot_for(row['stage']);ids=[r.id for r in snap.refs]
        need(not self.path_problems(m,ids) and not self.manager.issues(m,ids) and not self.witness_problems(m,ids),'current independent closure changed or missing witness')
        if row['snapshot_sha256'] is not None:need(MG.digest(snap.record())==row['snapshot_sha256'],'snapshot changed before claim')
        # Manager atomically revalidates snapshot, resource, capability, lease
        # and attempt bounds. It alone writes the durable claim.
        # Independent expected-head pin is verified *inside* Manager's
        # lock by its existing trusted_head API, no duplicate lease logic.
        pinned=MG.Manager(self.journal,self.manifest_path,PL.POLICY,clock=self.manager.clock,trusted_head=head,manifest_factory=self.manager.manifest_factory)
        c=pinned.claim(row['stage'],worker,snap,lease_ns,retry_stale=(row['manager_state']=='STALE'))
        if self.manager.trusted_head is not None:self.manager.trusted_head=pinned.trusted_head
        h=self.handoff(c['claim_id'],worker)
        if execution_scope:h['execution_retake_scope']=execution_scope
        if retry_claim:h['repair_request']=dict(prior_claim=retry_claim,reason=repair_reason,authority='explicit coordination note only; no repair or gate pass')
        return h
    def episode_schedule(self):
        from studio import episode_schedule as ES
        q,m=self._record();st=self.status()
        report=ES.build(q,st)
        q2,m2=self._record();need(q2['head']==q['head'] and m2.d==m.d,'current schedule changed; refresh')
        return report
    def claim_scheduled(self,assignment_id,*,head):
        # One explicit reservation at a time. Replan after each changed
        # head; existing Manager alone owns all concurrency/leases.
        need(MG.hash_ok(assignment_id) and MG.hash_ok(head),'exact assignment/head required')
        report=self.episode_schedule();need(report['head']==head,'stale episode schedule')
        selected=[r for r in report['dispatch_wave'] if r['id']==assignment_id]
        need(len(selected)==1,'current exact dispatch assignment not available')
        r=selected[0]
        out=self.claim(r['worker'],r['lease_ns'],stage=r['stage'],head=head)
        out['episode_assignment']=r;return out
    def _retake_code_only(self):
        return {sid for sid,z in self.stages.items() if sid in self.meta and self.meta[sid]['work_mode']=='CODE_ONLY' and self.meta[sid]['quote_micro']==0 and self.meta[sid]['credits_units']==0 and not RUN.media_stage(z) and all(safe_metadata(o) for o in z['makes']) and not self.static_issues.get(sid)}
    def next_work_status(self,artifact=None):
        """Read-only source-derived department recommendations.

        No graph mutation, lease, re-witness, worker execution, cost approval
        or media. The proposed declarations are never added to the Manager.
        A fresh CLI process does not inherit an earlier machine witness.
        """
        from studio import department_work_roster_record as DR,department_resolver as RES,source_normalization as SN
        q,m=self._record();managed={o.id for st,_ in q['jobs'].values() for o in st.outputs}
        declared=[o['id'] for st in self.P['stages'] if st.get('run')==['{py}',DR.WORKER,DR.MODE] and st.get('diagnostic') is True for o in st.get('makes',[]) if o['kind']==DR.KIND]
        need(len(declared)==len(set(declared)) and set(declared)<=managed,'exact managed department roster declarations required')
        if artifact is not None:need(artifact in declared,'foreign or unmanaged department roster')
        else:
            need(len(declared)<=1,'multiple current department roster declarations; select exact artifact')
            artifact=declared[0] if declared else None
        base=dict(format='production-desk-next-work-1',head=q['head'],project_sha256=sha(self.project_raw),scope_sha256=self.scope_sha,config_sha256=self.config_sha,
                  production_blocking=True,execution_authorized=False,lease_created=False,release=False,authority='READ_ONLY_NEXT_WORK_RECOMMENDATIONS_NO_PROJECT_OR_MANAGER_MUTATION')
        if artifact is None or artifact not in m.d['artifacts']:
            out=dict(**base,state='MISSING_REGISTERED_DEPARTMENT_ROSTER',artifact=artifact,recommendations=[],scenes=[],holds=['exact current source-derived registered draft department work roster required'])
        else:
            a=m.d['artifacts'][artifact];need(a['kind']==DR.KIND and a['draft'] is True,'exact current draft department roster required')
            # Resolver verifies the registered worker/gate before exposing any
            # work recommendation. Independent desk scope must agree with that
            # exact source/profile and cast; no invented profile or role binding.
            z=RES.resolve(GS.Ctx(RUN.R,self.P,m.file(artifact),m=m,id=artifact),self.home)
            record=PC.strict(m.file(artifact).read_bytes());roster=record['roster'];profile=roster['profile'];scope=PC.strict(self.scope_raw)
            for k,default in [('source_mode',None),('audio_mode',None),('character_mode','supplied'),('render_mode','bloodshot'),('sound_mode','procedural'),('rates',None)]:
                need(profile[k]==scope.get(k,default),'department roster differs from independently pinned desk '+k)
            cast={i for s in roster['scenes'] for i in s['actors']};need(cast==set(scope['cast']),'department roster differs from independent desk cast scope')
            norm=roster['known_context']['source-normalized']['id'];raw=[i for i in SN._direct(m,norm) if m.d['artifacts'][i]['kind']=='data']
            need(len(raw)==1 and m.d['artifacts'][raw[0]]['sha256']==scope['source_sha256'],'department roster differs from independent desk source bytes')
            # Keep declared graph unchanged. Show exact candidate stage(s)
            # and request metadata; caller must explicitly adopt a new project
            # with separately pinned scope/config, code closure and approval.
            added=z['project']['stages'][len(self.P['stages']):]
            need(z['project']['stages'][:len(self.P['stages'])]==self.P['stages'] and len(added)==len(z['proposed']),'resolver changed prior declared graph')
            rec=[dict(r,stage=st,requires_new_project_scope_config=True,execution_authorized=False) for r,st in zip(z['proposed'],added)]
            # Proposed records already carry execution_authorized: False; avoid
            # duplicate keyword expansion in Python and never upgrade authority.
            out=dict(**base,state='RECOMMENDATIONS_ONLY' if rec or z.get('project_scope_alignment') else 'CURRENT_INPUTS_HELD_OR_MISSING',artifact=artifact,roster=z['roster'],scenes=z['scenes'],global_scene_source_work=z.get('global_scene_source_work',[]),project_scope_alignment=z.get('project_scope_alignment'),recommendations=rec,
                     candidate_project_sha256=PC.sha(PC.canon(z['project'])) if rec or z.get('project_scope_alignment') else None,holds=z['holds'])
        q2,m2=self._record();need(q2['head']==q['head'] and m2.d==m.d,'department recommendation source or Manager changed; refresh')
        return out

    def acoustic_review_status(self,artifact,*,binding=None):
        """Read exact managed acoustic work orders, not a new claim queue."""
        from types import SimpleNamespace
        from finish import acoustic_review as ACR
        q,m=self._record();managed={i for s,r in q['jobs'].values() for i in [*r['inputs'],*(o.id for o in s.outputs)]}
        need(artifact in managed and artifact in m.d['artifacts'],'exact managed current editorial required')
        need(binding is None or binding in managed and binding in m.d['artifacts'],'reviewed binding must be a current managed artifact')
        out=ACR.review_queue(SimpleNamespace(m=m,id=artifact,file=m.file(artifact)),binding)
        q2,m2=self._record();need(q2['head']==q['head'] and m2.d==m.d,'acoustic source/review scope changed; refresh')
        return dict(**out,head=q['head'],project_sha256=sha(self.project_raw),scope_sha256=self.scope_sha,config_sha256=self.config_sha)
    def review_retake_status(self,*,artifact=None,diagnoses=(),verify_current=False):
        from studio import review_retake_desk as RD
        return RD.status(self,artifact=artifact,diagnoses=diagnoses,verify_current=verify_current)
    def retake_status(self,*,artifact=None,stage=None):
        from studio import retake_queue as RQ
        q,m=self._record();st=self.status();need(st['head']==q['head'],'manager changed during retake planning')
        d=RQ.build(m,q,PL.POLICY,job_states={r['stage']:r for r in st['queue']},code_only=self._retake_code_only(),only_artifact=artifact,only_stage=stage,declarations={i:z.get('makes',[]) for i,z in self.stages.items() if i in q['jobs']})
        from studio import review_retake_desk as RD
        # Existing retake tasks remain unchanged. Surface recorded negative
        # playback reviews separately so a review job itself is not rerun.
        if artifact is None and stage is None:
            d['reviewed_defects']=RD.discover(m,q)
        elif artifact is not None and m.d['artifacts'].get(artifact,{}).get('kind') in RD.CHECKERS and artifact in RD.managed(q):
            d['reviewed_defects']=RD.discover(m,q,artifact=artifact)
        elif stage is not None and stage in q['jobs']:
            d['reviewed_defects']=RD.discover(m,q,stage=stage)
        q2,m2=self._record();need(q2['head']==q['head'] and m2.d==m.d,'retake scope changed during current review; refresh')
        return dict(**d,project_sha256=sha(self.project_raw),scope_sha256=self.scope_sha,config_sha256=self.config_sha)
    def recheck_artifact(self,artifact,task_id,*,head):
        """Explicit named safe metadata gate recheck only. No worker, attempt,
        output regeneration, human resolution or media. Historical receipts
        remain immutable; ordinary reviewed receipt re-witness stays separate.
        """
        from studio import retake_queue as RQ
        from finish import sound_worker as SW
        self.fresh();need(MG.hash_ok(head) and MG.hash_ok(task_id),'exact task/head required')
        pinned=MG.Manager(self.journal,self.manifest_path,PL.POLICY,clock=self.manager.clock,trusted_head=head,manifest_factory=self.manager.manifest_factory)
        with pinned.lock():
            _,q=pinned.load();m=pinned.manifest(self.P['name']);need(MG.digest(q['plan'])==MG.digest(self.plan),'persistent exact project plan changed')
            report=RQ.build(m,q,PL.POLICY,only_artifact=artifact);hits=[t for t in report['tasks'] if t['id']==task_id and t['category']=='RECHECK_CURRENT_METADATA' and t['actionable']];need(len(hits)==1,'current exact safe metadata recheck task absent/stale/affected worker active')
            t=hits[0];a=m.d['artifacts'][artifact];before=MG.read_tree(m,[artifact]);need(m.source_ok() and RQ.safe_recheck(a,PL.POLICY) and not self.path_problems(m,before),'current source or code/metadata scope unavailable')
            grant=MG.digest(m.d['source'])
            with SW.ST.no_codec_scope():result=GS.run_gates(m,artifact,PL.POLICY,GS.Ctx(RUN.R,self.P,m.file(artifact),None,m,artifact))
            fresh=pinned.manifest(self.P['name']);need(MG.read_tree(fresh,[artifact])==before and fresh.source_ok() and MG.digest(fresh.d['source'])==grant,'source/metadata bytes changed while gate rechecked')
            return dict(format='desk-scoped-metadata-recheck-1',task_id=task_id,artifact=t['artifact'],head=q['head'],gates=result,affected=t['impact'],no_new_attempt=True,authority='ACTUAL_CURRENT_GATE_RECHECK_ONLY_NO_WORKER_OR_APPROVAL',release=False)
    def claim_retake(self,artifact,task_id,worker,lease_ns,*,head):
        """Reserve only an exact already-eligible scoped stale/failed retry.
        Current failed artifact alone is not permission to rerun unchanged
        deterministic input. No automatic dependent restart or generic claim.
        """
        need(MG.hash_ok(head) and MG.hash_ok(task_id),'exact task/head required');report=self.retake_status(artifact=artifact);need(report['head']==head,'stale retake desk head')
        hits=[t for t in report['tasks'] if t['id']==task_id and t['actionable'] and t['category'] in ('STALE_ARTIFACT_RECOMPUTE_REQUIRED','CODE_ONLY_RETAKE_REQUIRED') and t['target_stage'] and t['prior_claim']]
        need(len(hits)==1,'current scoped bounded code-only retake reservation unavailable; fix source/recheck or reconcile existing work first');t=hits[0]
        # Ordinary claim independently revalidates source, current witnesses,
        # same manager head, prior attempt, capacity and exact snapshot.
        out=self.claim(worker,lease_ns,stage=t['target_stage'],head=head,retry_claim=t['prior_claim'],repair_reason='Exact current scoped retake '+task_id+' for '+artifact,retake_artifact=artifact,retake_task_id=task_id)
        out['retake_scope']=t;return out
    def claim_execution_retake(self,stage,task_id,worker,lease_ns,*,head):
        need(MG.hash_ok(head) and MG.hash_ok(task_id),'exact stage execution task/head required')
        report=self.retake_status(stage=stage);need(report['head']==head,'stale execution retake desk head')
        hits=[t for t in report['execution_tasks'] if t['id']==task_id and t['category']=='CODE_ONLY_EXECUTION_RETAKE' and t['actionable']]
        need(len(hits)==1,'exact current bounded execution retry not available')
        t=hits[0]
        return self.claim(worker,lease_ns,stage=stage,head=head,retry_claim=t['prior_claim'],repair_reason='Exact independent terminal-evidence retake '+task_id,execution_task_id=task_id)
    def reconcile_review(self,stage,*,head,claim_stage=None,worker=None,lease_ns=None):
        """Explicit operator-directed late review. Recompute only the named
        metadata receipt and optionally reserve one named dependent code-only
        job in this same process. No worker execution, media, charges/retries.
        """
        need(MG.hash_ok(head),'independent current journal head required')
        q,m=self._record();need(q['head']==head,'stale desk journal head; refresh')
        need(stage in q['jobs'],'unknown review stage')
        z=self.stages[stage];meta=self.meta[stage]
        need(meta['quote_micro']==0 and meta['credits_units']==0 and not RUN.media_stage(z) and all(safe_metadata(o) for o in z['makes']),'review re-witness must be no-cost safe metadata')
        requested=claim_stage is not None or worker is not None or lease_ns is not None
        if requested:
            need(isinstance(claim_stage,str) and isinstance(worker,str) and type(lease_ns) is int and lease_ns>0,'explicit dependent stage, worker and lease required together')
            need(claim_stage in q['jobs'] and stage in q['closure'][claim_stage],'claim must be an exact descendant of the named reviewed stage')
            cm=self.meta[claim_stage];cz=self.stages[claim_stage]
            need(cm['work_mode']=='CODE_ONLY' and cm['quote_micro']==0 and cm['credits_units']==0 and not RUN.media_stage(cz) and all(safe_metadata(o) for o in cz['makes']),'dependent must be exact no-cost CODE_ONLY metadata')
            need(worker in self.manager.capability(q,claim_stage,worker),'dependent worker does not have declared no-paid capability')
        pins=dict(scope_path=str(self.scope_path),scope_sha256=self.scope_sha,config_path=str(self.config_path),config_sha256=self.config_sha)
        pinned=MG.Manager(self.journal,self.manifest_path,PL.POLICY,clock=self.manager.clock,trusted_head=head,manifest_factory=self.manager.manifest_factory)
        result=pinned.rewitness(stage,self.project_file,sha(self.project_raw),desk=pins)
        newhead=result['head']
        if self.manager.trusted_head is not None:self.manager.trusted_head=newhead
        response=dict(format='desk-review-reconciliation-1',stage=stage,prior_head=head,head=newhead,project_sha256=sha(self.project_raw),scope_sha256=self.scope_sha,config_sha256=self.config_sha,reconciliation=result,claim=None,claim_state='NOT_REQUESTED',authority='CODE_ONLY_COORDINATION_NO_MEDIA_OR_WORKER_EXECUTION',release=False)
        if requested:
            try:
                response['claim']=self.claim(worker,lease_ns,stage=claim_stage,head=newhead)
                response.update(head=response['claim']['journal_head'],claim_state='CLAIMED')
            except (ValueError,TypeError,KeyError,OSError,RUN.Invalid) as e:
                # Review already reconciled; report that honestly even if
                # the optional dependent remains blocked or concurrent work
                # changes the head. Never retry or claim another stage.
                current=MG.Manager(self.journal,self.manifest_path,PL.POLICY,clock=self.manager.clock,manifest_factory=self.manager.manifest_factory)
                _,after=current.load();response.update(head=after['head'],claim_state='BLOCKED_OR_RECONCILIATION_REQUIRED',claim_reason=str(e)[:500])
                claim=after['claims'].get(after['latest'].get(claim_stage))
                if claim and claim['status']=='CLAIMED' and claim['worker']==worker and claim['claim_id'] not in q['claims']:
                    response['current_claim_id']=claim['claim_id']
        return response
    def handoff(self,claim_id,worker):
        q,m=self._record();c=q['claims'].get(claim_id)
        need(c and c['worker']==worker and c['status']=='CLAIMED' and 'begin' not in c,'no current unconsumed exact worker claim')
        state,_=self.manager.readiness(m,q,c['stage']);need(state=='CLAIMED','expired/stale claim requires actual reconciliation')
        spec,_=q['jobs'][c['stage']];need(self.meta[c['stage']]['work_mode']=='CODE_ONLY' and c['reserved_micro']==0 and self.meta[c['stage']]['credits_units']==0,'not a permitted code-only reservation')
        ids=[r['id'] for r in c['snapshot']['refs']]
        need(not RUN.media_stage(self.stages[c['stage']]) and not self.static_issues.get(c['stage']) and all(safe_metadata(o) for o in self.stages[c['stage']]['makes']),'not exact safe metadata scope; actual media stage requires separate authority')
        need(not self.path_problems(m,ids) and not self.manager.issues(m,ids) and not self.witness_problems(m,ids),'current input integrity/witness missing; stop and reconcile')
        prior=MG.retry_predecessor(q,c);proof=MG.retry_terminal(m,q,prior)
        retry_history=None if prior is None else dict(claim=prior['claim_id'],ordinal=prior['ordinal'],status=prior['status'],
            settlement_sha256=MG.digest(prior.get('settlement')),terminal=None if proof is None else dict(id=proof.id,version=proof.version,fingerprint=proof.fingerprint,sha256=proof.sha256))
        return dict(format='production-desk-handoff-1',claim_id=claim_id,worker=worker,stage=c['stage'],department=c['department'],ordinal=c['ordinal'],max_attempts=spec.max_attempts,expires_ns=c['expires_ns'],snapshot=c['snapshot'],definition_sha256=spec.definition_sha256,target_ids=c['target_ids'],retry_history=retry_history,assignment_event=c['assignment_event'],assignment_generation=c['assignment_generation'],journal_head=q['head'],project_sha256=sha(self.project_raw),scope_sha256=self.scope_sha,config_sha256=self.config_sha,authority='CODE_ONLY_COORDINATION_RESERVATION',instructions=['Work only within exact assigned source/code inputs and own isolated code/data metadata workspace.','No media/image/audio generation, paid calls, model invocation, installation, upload, main/deploy, owner/reviewer signature or production approval.','Do not execute the runner stage or write Manifest/Manager verdicts from this handoff. Return evidence to existing runner/manager verifier; no self-completion.','If blocked or expired, report exact blocker and reconcile existing lease; never invent worker terminal evidence.'],release=False)


    def reassign(self,handoff,new_worker,*,head,reason):
        """Move a never-consumed CODE_ONLY reservation, not ongoing work."""
        binding=self.runner_binding([handoff]);need(binding['journal_head']==head,'stale desk reassignment head')
        q,m=self._record();need(q['head']==head,'manager changed before reassignment')
        sid=handoff['stage'];need(sid in self._retake_code_only(),'only current no-cost CODE_ONLY metadata reservation may transfer')
        pinned=MG.Manager(self.journal,self.manifest_path,PL.POLICY,clock=self.manager.clock,trusted_head=head,manifest_factory=self.manager.manifest_factory)
        result=pinned.reassign(handoff['claim_id'],handoff['worker'],new_worker,expected_head=head,expected_assignment=handoff['assignment_event'],snapshot_sha256=MG.digest(handoff['snapshot']),reason=reason)
        if self.manager.trusted_head is not None:self.manager.trusted_head=result['journal_head']
        h=self.handoff(handoff['claim_id'],new_worker)
        return dict(format='production-desk-reassignment-1',prior_head=head,head=h['journal_head'],same_claim=True,no_new_attempt=True,handoff=h,
            revoked_assignment=handoff['assignment_event'],authority='UNCONSUMED_CODE_ONLY_CHECKPOINT_RESERVATION_TRANSFER_NOT_EXECUTION_OR_STOP_PROOF',release=False)

    def runner_binding(self,handoffs):
        """Exact adapter stage/definition and preclaim pins, no execution.
        The adapter must atomically BEGIN each claim, verify backend authority,
        and finish via actual independently rechecked receipt.
        """
        self.fresh();need(isinstance(handoffs,list) and handoffs,'at least one exact desk handoff required')
        d,q=self.manager.load();pins={};workers={}
        for h in handoffs:
            need(type(h) is dict and h.get('authority')=='CODE_ONLY_COORDINATION_RESERVATION' and h.get('release') is False,'invalid desk handoff authority')
            now=self.handoff(h['claim_id'],h['worker'])
            fields=('format','claim_id','worker','stage','department','ordinal','max_attempts','expires_ns','snapshot','definition_sha256','target_ids','retry_history','assignment_event','assignment_generation','project_sha256','scope_sha256','config_sha256')
            need(all(h.get(k)==now[k] for k in fields),'stale/foreign/edited desk handoff')
            heads=[e['sha256'] for e in d['events']];prior=h.get('journal_head')
            need(prior in heads and now['assignment_event'] in heads[:heads.index(prior)+1],'handoff does not pin exact current assignment event')
            sid=h['stage'];need(sid not in pins,'duplicate stage handoff')
            pins[sid]=dict(claim_id=h['claim_id'],journal_head=prior);workers[sid]=h['worker']
        self.fresh();need(self.manager.load()[1]['head']==q['head'],'manager changed during binding; refresh')
        return dict(format='production-desk-runner-binding-1',project_sha256=sha(self.project_raw),journal_head=q['head'],definition_context=dict(scope_sha256=self.scope_sha,config_sha256=self.config_sha),
                    stages=[s.record() for s,r in q['jobs'].values()],requirements=self.requirements,preclaimed=pins,worker_for=workers,
                    authority='EXACT_PRECLAIM_METADATA_ONLY',may_execute=False,release=False)

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--project',required=True);a.add_argument('--out',required=True);a.add_argument('--scope',required=True);a.add_argument('--scope-sha256',required=True);a.add_argument('--config',required=True);a.add_argument('--config-sha256',required=True);a.add_argument('--journal');a.add_argument('--head')
    sub=a.add_subparsers(dest='cmd',required=True);sub.add_parser('init');sub.add_parser('status');sub.add_parser('schedule');nw=sub.add_parser('next-work');nw.add_argument('--artifact');rr=sub.add_parser('review-retakes');rr.add_argument('--artifact');rr.add_argument('--verify-current',action='store_true');rr.add_argument('--diagnoses');rr.add_argument('--diagnoses-sha256');ar=sub.add_parser('acoustic-review');ar.add_argument('artifact');ar.add_argument('--binding');z=sub.add_parser('claim-scheduled');z.add_argument('assignment_id');z.add_argument('--expected-head',required=True);c=sub.add_parser('claim');c.add_argument('worker');c.add_argument('--lease-ns',type=int,required=True);c.add_argument('--expected-head',required=True);c.add_argument('--stage');c.add_argument('--retry-claim');c.add_argument('--repair-reason');r=sub.add_parser('reconcile-review');r.add_argument('stage');r.add_argument('--expected-head',required=True);r.add_argument('--claim-stage');r.add_argument('--worker');r.add_argument('--lease-ns',type=int);h=sub.add_parser('handoff');h.add_argument('claim_id');h.add_argument('worker');t=sub.add_parser('retakes');t.add_argument('--artifact');t.add_argument('--stage');t=sub.add_parser('recheck');t.add_argument('artifact');t.add_argument('task_id');t.add_argument('--expected-head',required=True);t=sub.add_parser('claim-retake');t.add_argument('artifact');t.add_argument('task_id');t.add_argument('worker');t.add_argument('--lease-ns',type=int,required=True);t.add_argument('--expected-head',required=True);e=sub.add_parser('claim-execution-retake');e.add_argument('stage');e.add_argument('task_id');e.add_argument('worker');e.add_argument('--lease-ns',type=int,required=True);e.add_argument('--expected-head',required=True);v=sub.add_parser('reassign');v.add_argument('--handoff',required=True);v.add_argument('--handoff-sha256',required=True);v.add_argument('--worker',required=True);v.add_argument('--expected-head',required=True);v.add_argument('--reason',required=True);b=sub.add_parser('bind-handoffs');b.add_argument('--handoffs',required=True);b.add_argument('--handoffs-sha256',required=True);ns=a.parse_args(argv)
    try:
        d=Desk(ns.project,ns.out,ns.scope,ns.scope_sha256,ns.config,ns.config_sha256,journal=ns.journal,head=ns.head)
        if ns.cmd=='init':r=d.initialize()
        elif ns.cmd=='status':r=d.status()
        elif ns.cmd=='schedule':r=d.episode_schedule()
        elif ns.cmd=='next-work':r=d.next_work_status(ns.artifact)
        elif ns.cmd=='acoustic-review':r=d.acoustic_review_status(ns.artifact,binding=ns.binding)
        elif ns.cmd=='claim-scheduled':r=d.claim_scheduled(ns.assignment_id,head=ns.expected_head)
        elif ns.cmd=='claim':r=d.claim(ns.worker,ns.lease_ns,head=ns.expected_head,stage=ns.stage,retry_claim=ns.retry_claim,repair_reason=ns.repair_reason)
        elif ns.cmd=='review-retakes':
            need(bool(ns.diagnoses)==bool(ns.diagnoses_sha256),'diagnosis packet and exact SHA required together')
            diagnoses=[]
            if ns.diagnoses:
                need(ns.verify_current and ns.artifact and Path(ns.diagnoses).suffix=='.json','exact current registered review and bounded metadata diagnosis required')
                path=Path(ns.diagnoses).absolute();need(path.resolve()==path and path.is_file() and not path.is_symlink() and path.stat().st_size<=8*1024*1024,'bounded exact local diagnosis metadata required');raw,doc=strict_pin(path,ns.diagnoses_sha256);need(len(raw)<=8*1024*1024 and isinstance(doc,list),'bounded diagnosis list required');diagnoses=doc
            r=d.review_retake_status(artifact=ns.artifact,verify_current=ns.verify_current,diagnoses=diagnoses)
        elif ns.cmd=='retakes':r=d.retake_status(artifact=ns.artifact,stage=ns.stage)
        elif ns.cmd=='recheck':r=d.recheck_artifact(ns.artifact,ns.task_id,head=ns.expected_head)
        elif ns.cmd=='claim-execution-retake':r=d.claim_execution_retake(ns.stage,ns.task_id,ns.worker,ns.lease_ns,head=ns.expected_head)
        elif ns.cmd=='claim-retake':r=d.claim_retake(ns.artifact,ns.task_id,ns.worker,ns.lease_ns,head=ns.expected_head)
        elif ns.cmd=='reconcile-review':r=d.reconcile_review(ns.stage,head=ns.expected_head,claim_stage=ns.claim_stage,worker=ns.worker,lease_ns=ns.lease_ns)
        elif ns.cmd=='reassign':
            raw,doc=strict_pin(ns.handoff,ns.handoff_sha256);r=d.reassign(doc,ns.worker,head=ns.expected_head,reason=ns.reason)
        elif ns.cmd=='bind-handoffs':
            raw,doc=strict_pin(ns.handoffs,ns.handoffs_sha256);r=d.runner_binding(doc)
        else:r=d.handoff(ns.claim_id,ns.worker)
        print(json.dumps(r,sort_keys=True,indent=2));return 0
    except (ValueError,TypeError,KeyError,OSError,RUN.Invalid) as e:print('REFUSED:',e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
