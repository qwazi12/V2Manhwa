"""Current exact scoped retake/recheck work orders over existing manager graph.

Read-only planning; no verdicts, signatures, worker execution, new scheduler or
release. The existing Desk/Manager owns any explicit bounded reservation.
Already-recorded machine rows are NOT live failures without same-process
independent witness. Reverse selected/guard dependencies are authoritative;
shot/part bounds describe a failure, not permission to omit shared inputs.
"""
import copy
from pathlib import Path
from collections import defaultdict
from studio import manager as MG
from manifest import gates_for,reviewable
import gateset as GS
FORMAT='scoped-retake-queue-1';MAX_TASKS=200
# Closed reviewed metadata recheck path: all gates of these kinds are numeric
# or exact source/story metadata. Never render, decode audiovisual output,
# invoke provider/artist, or treat a new artifact type as safe by extension.
SAFE_RECHECK={'story-source','story-reading','plan-2','metric-layout','stage','motion','camera','camera-intent','shot-plan','xsheet','sound-plan'}

def pin(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def need(ok,msg):
    if not ok:raise ValueError(msg)

def scope(a,e=None):
    e=e or {};return dict(artifact_shot=a.get('shot'),artifact_frames=a.get('frames'),artifact_rate=a.get('fps'),shot=e.get('shot',a.get('shot')),frames=e.get('frames',a.get('frames')),rate=e.get('rate',a.get('fps')),entity=e.get('entity'),unit=e.get('unit'),units=e.get('units',[]),missing_units=e.get('missing_units',e.get('missing',[])),draws=a.get('draws'))

def safe_recheck(a,policy):
    gates,bad=gates_for(policy,a['kind']);return a['kind'] in SAFE_RECHECK and not bad and bool(gates) and all(g in policy.get('human',{}) or str(rv).startswith('not-') or GS.routed(a['kind'],g) is not None for g,rv in gates.items())

def _rules(e):
    # Existing repair engine/registry are the source of fault departments.
    # Never invent a cause from prose or a file suffix. Load once per report.
    import obligations
    if obligations._REGISTRY:return obligations._REGISTRY[0].rules
    # Fast exact module roster when the witnessed checker itself owns a
    # unique rule; legacy/indirect routed checkers use full existing registry.
    checker=(e.get('evidence') or {}).get('checker');reg=obligations.REG
    if isinstance(checker,str):
        p=(reg.R/checker.split(':',1)[0]).resolve()
        if p.is_relative_to(reg.R.resolve()) and p.suffix=='.py' and p.is_file():
            try:
                rows=reg.load_module(p).REGISTRY
                if len([r for r in rows if r.get('id')==e.get('rule')])==1:return rows
            except (Exception,SystemExit):pass
    return reg.Registry().rules

def build(m,q,policy,*,job_states=None,code_only=(),rules=None,max_tasks=MAX_TASKS,only_artifact=None):
    need(type(max_tasks) is int and 1<=max_tasks<=MAX_TASKS,'bounded retake scope required')
    A=m.d['artifacts'];states=job_states or {};managed=set();producer={};jobs=q['jobs'];active={c['stage'] for c in q['claims'].values() if c['status']=='CLAIMED'}
    for sid,(s,row) in jobs.items():
        managed.update(i for i in row['inputs'] if i in A)
        for o in s.outputs:
            need(o.id not in producer,'duplicate managed output identity');producer[o.id]=sid
            if o.id in A:managed.add(o.id)
    # Do not scan unrelated manifest artifacts as review requests. Include only
    # actual upstream selected AND guard records of managed current artifacts.
    for i in list(managed):
        try:managed.update(j for j in m._all_upstream(i) if j in A)
        except (ValueError,KeyError,TypeError,AttributeError):pass
    reverse=defaultdict(list)
    for i in sorted(managed):
        a=A[i]
        for field,label in [('parents','selected'),('guard_parents','guard')]:
            for r in a.get(field,[]):
                if r['id'] in managed:reverse[r['id']].append((i,label,r))
    def descendants(start):
        visited=set(start);work=list(sorted(start));edges=[]
        while work:
            a=work.pop(0)
            for b,label,ref in reverse[a]:
                edges.append(dict(source=a,dependent=b,edge=label,dependency_ref=ref,dependency_current=all(A[a][k]==ref[k] for k in ('version','fp','sha256'))))
                if b not in visited:visited.add(b);work.append(b)
        return visited,edges
    def impact(i,target,retake):
        primary={i};atomic=set()
        if retake and target in jobs:
            atomic={o.id for o in jobs[target][0].outputs};primary|={x for x in atomic if x in A}
        affected,edges=descendants(primary);stages={producer[x] for x in affected if x in producer};future={s for s in jobs if stages&set(q['closure'][s])}
        return dict(artifact_ids=sorted(affected),artifact_scopes={x:dict(kind=A[x]['kind'],shot=A[x].get('shot'),frames=A[x].get('frames'),draws=A[x].get('draws')) for x in sorted(affected)},atomic_output_ids=sorted(atomic),dependency_edges=edges,affected_stages=sorted(stages),declared_dependent_stages=sorted(future-stages),unrelated_managed_artifact_count=len(managed-affected),active_affected_stages=sorted(active&(stages|future)),authority='PROSPECTIVE_VERSION_INVALIDATION_ONLY' if retake else 'GATE_RECHECK_DEPENDENT_AUTHORITY_ONLY_NO_BYTE_CHANGE')
    cache=None if rules is None else list(rules);rule_cache={};tasks=[];source_scope=MG.digest(m.d.get('source',{}));source_current=m.source_ok()
    current_cache={}
    def current(i):
        if i not in current_cache:
            try:MG.read_tree(m,[i]);current_cache[i]=True
            except (ValueError,OSError,TypeError,KeyError,AttributeError):current_cache[i]=False
        return current_cache[i]
    def task(i,g,rv,category,reason,e=None,target=None,actionable=False,retake=False,role=None):
        a=A[i];im=impact(i,target,retake);prior=q['latest'].get(target) if target else None;attempt=q['ordinals'].get(target,0) if target else 0;limit=jobs[target][0].max_attempts if target else None
        s=scope(a,e);pin0=pin(a);v=m.verdict(i,g,rv) if g else None
        # Exact version, gate witness/finding, source/event, and declared target
        # stage definition. The task key cannot survive a stale re-registration
        # or review signature replacement with byte-identical output.
        identity=dict(artifact=pin0,gate=g,rule_version=rv,category=category,scope=s,finding=(e or {}).get('finding'),finding_sha256=MG.digest(e) if e is not None else None,verdict_sha256=MG.digest(v) if v else None,source_scope_sha256=source_scope,target_stage=target,definition_sha256=jobs[target][0].definition_sha256 if target else None,prior_claim=prior)
        key=MG.digest(identity);ready=bool(actionable and not im['active_affected_stages'])
        if retake:
            ready=ready and target in code_only and limit is not None and attempt<limit and states.get(target,{}).get('state') in ('REPAIR_REQUIRED','STALE')
        tasks.append(dict(id=key,**identity,reason=str(reason)[:350],role=role,actionable=ready,impact=im,attempts=attempt,max_attempts=limit,authority='EXACT_SCOPED_WORK_REQUEST_ONLY_NO_REPAIR_OR_REVIEW_APPROVAL'))
    def owner_stage(i,e):
        nonlocal cache
        if cache is None:
            ck=((e.get('evidence') or {}).get('checker'),e.get('rule'))
            if ck not in rule_cache:rule_cache[ck]=_rules(e)
            rows=rule_cache[ck]
        else:rows=cache
        matches=[r for r in rows if r.get('id')==e.get('rule')];
        if len(matches)!=1:return None,None
        r=matches[0];dep=(r.get('causes') or {}).get(e.get('fault'),{}).get('department') or r.get('department')
        try:near={i}|m._all_upstream(i)
        except (ValueError,TypeError,KeyError):return None,dep
        cand=[]
        for sid,(s,row) in jobs.items():
            if row['department']!=dep or not any(o.id in near for o in s.outputs):continue
            x={o.id for o in s.outputs if o.id in A};fall,_=descendants(x);cand.append((len(fall),sid))
        return min(cand)[1] if cand else None,dep
    H=policy.get('human',{});blocked_codes={'CHANGED','MISSING FILE','STALE INPUT','RECORD CHANGED','UNREGISTERED','CYCLE'}
    need(only_artifact is None or only_artifact in managed,'retake artifact not in managed exact closure')
    for i in sorted(managed if only_artifact is None else {only_artifact}):
        a=A[i];own=m.own(i,policy);fatal=[x for x in own if x['code'] in blocked_codes];target=producer.get(i)
        if fatal:
            task(i,None,None,'STALE_ARTIFACT_RECOMPUTE_REQUIRED','; '.join(x['detail'] for x in fatal),target=target,actionable=source_current,retake=target is not None);continue
        gates,bad=gates_for(policy,a['kind'])
        for g,rv in sorted(gates.items()):
            v=m.verdict(i,g,rv);role=H.get(g);problems=[x for x in own if x.get('gate')==g];why='; '.join(x['detail'] for x in problems)
            if str(rv).startswith('not-'):
                task(i,g,rv,'MISSING_IMPLEMENTATION_OR_EVIDENCE_HOLD',why or 'gate not built');continue
            if role in ('owner','reviewer'):
                if not problems:continue
                if v and v['verdict']=='FAIL' and not m._signed(v,role,action='verdict',i=i,gate=g,rule_version=rv,finding='',decision=v['verdict'],evidence=v['evidence']):
                    for e in v['evidence']:
                        if e['verdict']=='FAIL':task(i,g,rv,'HUMAN_REJECTED_RETAKE_REQUIRED',e.get('observed','negative independent decision'),e,target=target,retake=target is not None,role=role)
                else:
                    other=[x for x in own if x.get('gate')!=g];can=source_current and not a.get('draft') and not other and current(i)
                    # Existing manager prerequisite checks still apply; this
                    # is a scoped decision request, not a generic approval.
                    task(i,g,rv,'OWNER_DECISION' if role=='owner' else 'INDEPENDENT_REVIEW',why or 'current signed human decision required',actionable=can,role=role)
                continue
            rows=GS.witness_rows(m,i,a['version'],a['fp'],g,rv)
            if rows is None:
                task(i,g,rv,'RECHECK_CURRENT_METADATA' if safe_recheck(a,policy) else 'RECHECK_EXTERNAL_OR_PRODUCTION_HELD',why or 'current same-process independent checker evidence unavailable',actionable=safe_recheck(a,policy) and source_current and current(i));continue
            for e in rows:
                if e['verdict']=='FAIL':
                    if not current(i):task(i,g,rv,'RECHECK_CURRENT_METADATA' if safe_recheck(a,policy) else 'RECHECK_EXTERNAL_OR_PRODUCTION_HELD','finding source ancestry changed; do not retake stale failure',e);continue
                    sid,dep=owner_stage(i,e);task(i,g,rv,'CODE_ONLY_RETAKE_REQUIRED' if sid in code_only else 'DEPARTMENT_RETAKE_OR_EXTERNAL_REPAIR_REQUIRED',str(e.get('observed','current measured failure'))+('; registered '+dep if dep else '; repair department unresolved'),e,target=sid,actionable=source_current and sid is not None,retake=sid is not None)
                elif e['verdict']=='NEEDS REVIEW' and not (v and m._resolved(i,v,e)):
                    if reviewable(e):task(i,g,rv,'INDEPENDENT_FINDING_REVIEW',e.get('observed','exact reviewable measured/proxy finding'),e,actionable=source_current and current(i) and not a.get('draft'),role='reviewer')
                    else:task(i,g,rv,'MISSING_IMPLEMENTATION_OR_EVIDENCE_HOLD',e.get('observed','missing typed evidence cannot be signed away'),e)
    rank={'STALE_ARTIFACT_RECOMPUTE_REQUIRED':0,'CODE_ONLY_RETAKE_REQUIRED':1,'RECHECK_CURRENT_METADATA':2,'OWNER_DECISION':3,'INDEPENDENT_REVIEW':3,'INDEPENDENT_FINDING_REVIEW':3}
    tasks.sort(key=lambda x:(not x['actionable'],rank.get(x['category'],9),x['artifact']['id'],x['gate'] or '',x['id']))
    return dict(format=FORMAT,project=m.project,head=q['head'],tasks=tasks[:max_tasks],total=len(tasks),omitted=max(0,len(tasks)-max_tasks),managed_artifacts=len(managed),authority='CURRENT_ARTIFACT_REVIEW_RETAKE_COORDINATION_ONLY_NO_MEDIA_OR_EXECUTION',production_ready=False)
