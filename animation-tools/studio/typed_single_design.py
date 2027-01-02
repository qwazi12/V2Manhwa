"""Require the single-world plan *in addition to* the source-first C2 job.

The provider contract selects the exact job inputs and guards four tools.
Keep those edges unchanged. Independently check the approved plan branch
at request and return replay. Never bind a scene job as a plan job.
"""
from pathlib import Path

from assets import design_jobs as DJ, original_authoring as OA, original_design_intent_worker as OI
from finish import production_cels as CEL
from studio import design_work_inputs as DWI, typed_stage_requests as TS
from studio import typed_design_requests as TD, production_contract as PC, run as RUN

need = PC.need
MULTI = 'ORIGINAL_TYPED_MULTISCENE_SOURCE_IDENTITY_AUTHORITY_ONLY'
SINGLE = 'ORIGINAL_TYPED_SINGLE_SCENE_SOURCE_IDENTITY_AUTHORITY_ONLY'
MODES = {'plan':'compile-plan', TS.CONTEXT:'original-source', OA.KIND:OI.MODE, DWI.WORK:'design-jobs'}
CONTINUITY = 'source-continuity-requirements'
FOLLOW = ('metric-source-work-order',CONTINUITY,'approved-source-continuity','source-performance-requirements')


def _stages(by):
    """One declaration per role, in order. Match by producer, never by output kind alone."""
    roles = {}
    for key,mode in MODES.items():
        matches = [s for s in by.values() if s.get('run',[None])[-1]==mode]
        need(len(matches)==1,'one exact single-world producer required for '+key)
        st, = matches
        need(not st.get('diagnostic') and len(st.get('makes',()))==1 and RUN.coordinator_mode(st)==mode
             and not RUN.media_stage(st), 'wrong or draft singleton producer '+key)
        roles[key] = st['id']
    need(len(set(roles.values()))==len(roles), 'aliased singleton producer')
    need(set(DWI.ROOTS.values())<=by.keys(), 'incomplete single-world design roots')
    work = by[roles[DWI.WORK]]
    home = TD._home(by)
    def one(sid):
        i, = RUN.stage_artifact_ids(by[sid],home)
        return i
    profile = DWI.ROOTS[DWI.PROFILE]
    required = [roles['plan'],roles[TS.CONTEXT],TD.STORY,roles[OA.KIND],
                *(TS.DS.ROOTS.get(k,k) for k in DWI.READERS),
                DWI.ROOTS[DWI.SELECT],DWI.ROOTS[DWI.INTENT]]
    need(work['needs']==required+[profile] and work['inputs']==[one(i) for i in required]
         and work['guard_inputs']==[one(profile)], 'wrong singleton design work inputs or profile guard')
    original = by[roles[OA.KIND]]
    need(not original.get('guard_inputs') and original['needs']==[roles[TS.CONTEXT],TD.STORY,
         roles['plan'],TD.CHOICE] and original['inputs']==[one(i) for i in original['needs']],
         'wrong single-world original intent or choice root')
    context = by[roles[TS.CONTEXT]]
    plan = by[roles['plan']]
    need(not context.get('guard_inputs') and not plan.get('guard_inputs')
         and context['inputs']==[one(TD.STORY),one('source-normalization'),one('reading-normalization'),one(plan['id'])]
         and set(plan['inputs'])==set(by['reading-normalization']['inputs'])|{one('reading-normalization')},
         'foreign reading, source or plan behind the independent design branch')
    need(not any(o.get('role','').startswith('design-provider-request@')
                 for s in by.values() for o in s.get('makes',()) if o['kind']==TD.PRQ.KIND),
         'a second design acquisition cannot replace the source dispatch')
    # The factory can stop at any earlier declaration. When present, these
    # successors belong to the original plan, never to its local projection.
    from studio import typed_performance_requests as performance
    local_performance = performance.local_stage(by)
    for key in FOLLOW:
        sid = 'auto-'+key
        hits = [s['id'] for s in by.values() if s.get('run',[None])[-1]==key
                and not (key==performance.P.KIND and s['id']==local_performance)
                and (key not in (CONTINUITY,'approved-source-continuity') or plan['id'] in s['needs'])]
        need(hits==([sid] if sid in by else []),'duplicate or substituted original '+key)
        if hits:
            roles[key] = sid
    return roles


def validate_request(by,st):
    """RUN.load has stage declarations but no externally supplied role map."""
    if set(DWI.ROOTS.values()).intersection(by) or any(
            s.get('run',[None])[-1] in MODES.values() for s in by.values()):
        work = _stages(by)[DWI.WORK]
        # DG calls this before the append. A persisted request must also
        # follow the independent plan work in the runner's actual order.
        need(st['id'] not in by or list(by).index(work)<list(by).index(st['id']),
             'single-world design work must precede the request')


def ready(project,scope,graph,home):
    """An incomplete plan never enables the shared request. No approvals here."""
    from studio import character_stage_requests as CSR
    by,out = graph[:2]
    b = scope['bindings']
    if DWI.WORK not in b:
        need(not any(o['kind']==DJ.KIND for v in out.values() for o in v),
             'unbound single-world design work')
        return False
    if scope['audio_mode']=='spoken':
        # A retimed narration plan has a different ancestry from compile-plan.
        return False
    need(scope['source_mode']=='typed-text' and scope['character_mode']=='native-generated'
         and 'original-plan' not in b
         and not TS._scene_required(project,scope,Path(home).resolve(),graph),
         'one applicable original typed plan required')
    if 'local_plans' in scope:
        # The projected scene is independently checked, including disjoint
        # ownership. A local plan can never supply the factory design job.
        from studio import typed_plan_bindings as TP
        need(len(scope[TP.FIELD])==1 and TP.verify_scope(project,scope,home,graph),
             'unverified or ambiguous projected scene beside original design')
    ids = _stages(by)
    need(all(b.get(k)==[sid] and sid not in scope['auxiliary']
             and sum(sid in group for group in b.values())==1 for k,sid in ids.items())
         and b.get('original-design-choices')==[TD.CHOICE],
         'unbound, hidden or substituted single-world plan work')
    work = CSR._current(scope,project['character_order_scope'])
    TD._chain(by)
    need(not CSR._typed(project,Path(home),work,by,out,graph[4],graph[5]),
         'current source jobs required')
    req = PC.requirements('typed-text',cast=scope['cast'],rates=scope['rates'],**work['profile'])
    for k in ('plan',TS.CONTEXT):
        TS._check(by[ids[k]],req[k],TS._request(req[k],MODES[k],b,graph))
    for k in FOLLOW:
        if k not in ids:
            continue
        sid = ids[k]
        rule = req[k]
        need(all(len(b.get(key,()))==1 for key in rule.direct)
             and not (rule.any_direct or rule.guard_direct or rule.ancestors or rule.any_ancestors),
             'incomplete original source inputs for '+k)
        deps = [b[key][0] for key in rule.direct]
        q = dict(id=sid,mode=k,needs=deps,inputs=[o['id'] for s in deps for o in out[s]],
                 params=dict(output_id=sid))
        TS._check(by[sid],rule,q)
        if k=='source-performance-requirements':
            TS.verify_performance(project,by[sid])
        if k=='metric-source-work-order':
            TS.verify_metric(by,by[sid])
    DWI.verify(project,scope,home,by,out)
    for k in (OA.KIND,DWI.WORK):
        sid = ids[k]
        st = by[sid]
        rule = req[k]
        worker,dept,makes = TS.DG.declaration(MODES[k],sid,dict(output_id=sid,scoped=True))
        # CSR._canonical uses no actor token for either shared metadata role.
        need(sid=='char-'+PC.digest([k,None])[:32]
             and st['run']==['{py}',worker,MODES[k]] and worker in rule.workers and dept==st['department']
             and st['makes']==makes and st['needs']==[s for name in rule.direct+rule.guard_direct for s in b[name]],
             'changed single-world design work, direct roles or guards')
    st = by[ids[OA.KIND]]
    OI.graph(by,out,st['needs'],st['inputs'])
    return True


def restore(project,scope,home):
    """Restore only the original planning roles omitted by prepared_scope."""
    if DWI.PROFILE not in scope['bindings']:
        return scope
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,Path(home).resolve())
    return _restore(project,scope,home,graph)


def _restore(project,scope,home,graph):
    if DWI.PROFILE not in scope['bindings']:
        return scope
    ids = _stages(graph[0])
    need(not ids.keys() & scope['bindings'].keys() and set(ids.values())<=set(scope['auxiliary']),
         'plan role already bound or missing during actor resume')
    result = dict(scope,bindings={**scope['bindings'],**{k:[v] for k,v in ids.items()}},
                  auxiliary=[sid for sid in scope['auxiliary'] if sid not in ids.values()])
    need(ready(project,result,graph,home),'unverified single-world plan work')
    return result


def observed(m,source):
    """The C2 observation callback has no project parameter. Require current
    signed plan work and both original owner intents wherever it is replayed.
    """
    if source['authority']==MULTI:
        return True
    from studio import manifest as M, signer as SG
    need(source['authority']==SINGLE and type(m) is M.Manifest and m.trust==SG.PINNED.resolve()
         and m.source_ok() and source['source_event']==m.d['source']['event'],
         'signed single-world source and current production manifest required')
    records = m.d['artifacts']
    matches = [i for i,a in records.items() if a['kind']==DJ.KIND]
    need(len(matches)==1,'one independent approved single-world design job set required')
    i, = matches
    CEL.approved(None,m,[i,TD.SI.MODE])
    need(source['source']==CEL.pin(records[source['source']['id']]) and DJ.live(m,i,'design-jobs')
         and OA.authorized(m,TD.SI.MODE),'current source job approvals required')
    doc = PC.strict(DJ.pin(m,i)[1])
    r = doc['roles']
    owner = r['original_intent']
    need(doc['source_mode']=='typed-text' and doc['format']==DJ.FORMAT
         and doc['version']==DJ.RULES and doc['source_authorized'] is doc['plan_reviewed'] is True
         and doc['dispatch_authorized'] is False and r['source']==source['source']['id']
         and {owner,r['plan'],r['source'],r['source_record']}<=set(CEL.selected(records[i]))
         and owner!=TD.SI.MODE and OA.authorized(m,owner)
         and DJ.live(m,r['plan'],'plan') and DJ.live(m,r['source_record'],'source-context'),
         'wrong plan or owner approval for original design')
    original,local = (PC.strict(DJ.pin(m,j)[1]) for j in (owner,TD.SI.MODE))
    need(original['format']==OA.FORMAT and local['format']==OA.SCENE_FORMAT
         and original['subjects']==local['subjects'] and original['source']==local['source']==DJ.pin(m,r['source'])[0]
         and original['plan']==DJ.pin(m,r['plan'])[0] and original['source_record']==DJ.pin(m,r['source_record'])[0]
         and local['work_order']==DJ.pin(m,TD.SAS.WORK)[0], 'owner choices differ across design contracts')
    return True


def authority(m,project,source):
    """Replay the independent guard before request publication and on each return."""
    if source['authority']==MULTI:
        return True
    from studio import typed_actor_requests as TA, manifest as M
    from world import precipitation_coordinator as tree
    need(observed(m,source) and source==PC.strict(DJ.pin(m,TD.SAS.SOURCE)[1]),
         'current original authorizations required')
    home = TD._home({s['id']:s for s in project['stages']})
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    scope = TA.runtime_scope(project,home)
    need(DWI.WORK in scope['bindings'],'required single-world design scope missing')
    sid, = scope['bindings'][DWI.WORK]
    i = graph[1][sid][0]['id']
    ids = [i,TD.SI.MODE]
    TS._current(m,project,graph,ids)
    live,_,rec = tree.selected_tree(m,PC.ROOT,project,ids,[])
    need(live.d==m.d and rec[i][1]['kind']==DJ.KIND,'stale design work roster')
    # DWI.verify_live also replays CB._order for every actor, including
    # source spans, owner state, canonical IDs and the complete view roster.
    DWI.verify_live(live,project,rec,PC.strict(DJ.pin(live,i)[1]))
    need(M.Manifest(m.path,project=m.project,trust=m.trust).d==m.d and m.source_ok(),
         'source or original design work changed during replay')
    return True
