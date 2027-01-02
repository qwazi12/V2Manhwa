"""Read-only independent observations on a pending typed global review.

A declaration can describe a hold. A separately authorized review stage
can prepare a blind work order or check a reply for the existing gate.
Neither path signs, records a verdict, runs a provider or releases work.
"""
from film import scene_global_visual_review as VR
from studio import independent_reviewer as R, typed_final_requests as TF

M,F,PC,MA,need = TF.M,TF.F,TF.PC,TF.A.MA,TF.need
MODES = (VR.MODE,F.REVIEW)


def _selection(project,home,q):
    """Check the exact last proposal and its ordered producer links, without opening sources."""
    stages = project['stages']
    st = stages[-1]
    mode,sid = q['mode'],q['id']
    need(mode in MODES and project.get('render_mode')=='ordinary-prop'
         and project['source']['origin']==TF.S.TP.SAS.OS.ORIGIN
         and PC.rates_of(project)==list(TF.FR.RATES),'expected an original ordinary scene review')
    by = {s['id']:s for s in stages}
    outputs = [o for s in stages for o in s.get('makes',())]
    owners = {o['id']:s for s in stages for o in s.get('makes',())}
    need(len(owners)==len(outputs) and len(by)==len(stages),'repeated review stage or artifact')
    rate = q['params']['fps']
    need(type(rate) is int and rate in TF.FR.RATES and st['id']==sid
         and q==dict(id=sid,mode=mode,inputs=st['inputs'],needs=st['needs'],
                     params=dict(output_id=sid,fps=rate)),'wrong pending review order')
    def sole(kind,fps=None):
        i, = [o['id'] for o in outputs if o['kind']==kind and o.get('fps')==fps]
        return i
    def check(i,kind,ids,fps=None):
        producer = owners[i]
        params = dict(output_id=i)
        if fps is not None:
            params['fps'] = fps
        worker,dept,makes = TF.DG.declaration(kind,producer['id'],params)
        deps = [owners[j]['id'] for j in ids]
        need(sole(kind,fps)==i and type(producer.get('retries')) is int
             and (fps is None or type(producer['makes'][0].get('fps')) is int)
             and len(set(deps))==len(ids) and producer==dict(
             id=producer['id'],department=dept,run=['{py}',worker,kind],needs=deps,inputs=ids,
             guard_inputs=[],makes=makes,retries=0) and TF.RUN.coordinator_mode(producer)==kind,
             'changed or guarded review predecessor '+kind)
    metric,v = sole(TF.GS.MW.KIND),sole(M.V_ADMISSION)
    source = owners[v]['inputs']
    need(source[:1]==[metric] and len(source)==10 and
         [owners[i]['makes'][0]['kind'] for i in source[1:]]==
         ['plan-2','motion','camera','shot-plan','native-obligation-intent',
          'ordinary-prop-rendered',*(['ordinary-prop-visual-video']*3)]
         and [owners[i]['makes'][0]['fps'] for i in source[-3:]]==list(TF.FR.RATES),
         'foreign visual source, scene or delivery rates')
    # A later rate cannot become the review frontier by deleting, inserting
    # or exchanging an earlier branch. Check only declaration metadata here.
    from studio import typed_global_visual_requests as visual
    check(v,M.V_ADMISSION,source)
    expected = [v]
    rates = TF.FR.RATES
    through = rates[:rates.index(rate)+1]
    for n,fps in enumerate(rates if mode==F.REVIEW else through):
        c,master = sole(M.V_CLIP,fps),sole(M.V_MASTER,fps)
        check(c,M.V_CLIP,[v,source[-3:][n]],fps)
        check(master,M.V_MASTER,[v,c],fps)
        ids = [v,c,master]
        review = sole(VR.MODE,fps)
        check(review,VR.MODE,ids,fps)
        expected.extend((c,master,review))
    if mode==F.REVIEW:
        for fps in through:
            base = [sole(k,fps if k in (M.V_CLIP,M.V_MASTER,M.V_REVIEW) else None)
                    for k in M.BASE.values()]
            ids = []
            for kind in M.MODES:
                i = sole(kind,fps)
                check(i,kind,[*base,*ids],fps)
                TF.RUN.scene_global_mux_inputs(owners[i],stages,owners[i]['inputs'])
                ids.append(i)
            review = sole(F.REVIEW,fps)
            check(review,F.REVIEW,ids,fps)
            expected.extend([*ids,review])
    kinds = set(visual.GATES).union(TF.FINAL)
    workers = {visual.V.WORKER,visual.VM.WORKER,VR.WORKER,M.WORKER,F.WORKER}
    actual = [s['id'] for s in stages if any(o['kind'] in kinds for o in s.get('makes',()))
              or workers.intersection(s.get('run',()))]
    need(actual==expected==[s['id'] for s in stages[-len(expected):]],
         'missing, out-of-order or unrelated whole-story review stage')
    need(owners[sid] is st and sid==sole(mode,rate),'foreign pending stage')
    return st['makes'][0],metric,v,ids


def pending(project,home,q):
    """A metadata-only hold for a newly appended review, never a review packet."""
    declared,_,_,_ = _selection(project,home,q)
    gate = VR.HUMAN if q['mode']==VR.MODE else F.HUMAN
    need(R.routes().get(gate)==R.REVIEW,'missing independent reviewer route')
    return dict(scope=q['id'],stage=q['id'],gate=gate,rate=declared['fps'],
        reason='A qualified independent reviewer, a fresh assignment and current technical witnesses are required.',
        approved=False,release=False,provider_authorized=False)


def preview_roster(project):
    """Check review metadata only. Replay all signed scene selections before exchange."""
    from studio import typed_preview_acceptance as A
    T,run = A.T,A.D.RUN
    stages = project['stages']
    need(stages and project.get('render_mode')=='ordinary-prop' and PC.rates_of(project)==[24,48,60]
         and len({s['id'] for s in stages})==len(stages),'invalid preview review project')
    producers = [(o['id'],(s,o)) for s in stages for o in s.get('makes',())]
    owners = dict(producers)
    need(len(owners)==len(producers),'duplicate preview output')
    groups,plans,proofs = {},set(),set()
    by = {s['id']:s for s in stages}
    for i,(s,o) in producers:
        if o['kind']!=T.ACCEPT:
            continue
        need(run.coordinator_mode(s)==T.ACCEPT and s['id']==i and not s['guard_inputs']
             and not s.get('diagnostic') and s['retries']==0,'invalid preview acceptance')
        plan,*evidence = s['inputs']
        p,d = owners[plan]
        need(plan==p['id'] and plan not in plans and run.coordinator_mode(p)==T.KIND
             and o['fps']==d['fps'] and not p['guard_inputs'] and not p.get('diagnostic')
             and s['needs']==[owners[j][0]['id'] for j in s['inputs']],
             'repeated or wrong preview plan')
        guide,request,backend = p['inputs']
        need(len(p['needs'])==3 and owners[guide][0]['id']==p['needs'][0],
             'wrong guide producer or preview source roster')
        # Resolve the kinds of the two declared file inputs without opening
        # any path. Signed replay verifies their exact IDs and live contents.
        for key,sid,kind in zip((request,backend),p['needs'][1:],('data',T.BACKEND),strict=True):
            root = by[sid]
            need(root['kind']==kind and len(root['files'])==1 and
                 (key not in owners or owners[key][0] is root),'foreign preview source dependency')
            owners[key] = (root,dict(id=key,kind=kind))
        n = len(evidence)//2
        need(n and len(evidence)==2*n and not proofs.intersection(evidence)
             and [owners[j][1]['kind'] for j in evidence]==[T.ALIGN]*n+[A.DB.PV.JUDGE]*n
             and all(plan in owners[j][0]['inputs'] for j in evidence),
             'incomplete, foreign or repeated frame proofs')
        plans.add(plan)
        proofs.update(evidence)
        groups.setdefault(guide,[]).append(i)
    need(groups and is_preview(project) and plans=={i for i,(_,o) in producers if o['kind']==T.KIND},
         'incomplete preview review roster')
    for guide,ids in groups.items():
        A.VR.preview_sources(ids,guide,owners,lambda i:owners[i][0]['inputs'])
        need(sorted(owners[i][1]['fps'] for i in ids)==[24,24,48,48,60,60],
             'both poses and all preview rates required')
    return [i for ids in groups.values() for i in ids]


def is_preview(project):
    from motion import preview_technical as T
    return project['stages'][-1]['makes'][0]['kind']==T.ACCEPT


def preview_grant(project,grant):
    """Require the complete private inventory before any review or source input."""
    from studio import run
    ids = [s['id'] for s in project['stages'] if 'run' in s and run.coordinator_mode(s) in run.MEDIA_MODES]
    need(grant and grant['stages']==MA.roster(project,ids,run.coordinator_mode,run.MEDIA_MODES),
         'missing or stale private declaration in the preview review grant')


def preview_frontier(project):
    from studio import typed_layout_discovery as D
    need(D.applies(project) and project['source']['origin']==TF.S.TP.SAS.OS.ORIGIN,
         'original typed preview scope required')
    return preview_roster(project)


def _last(project,home):
    st = project['stages'][-1]
    declared, = st['makes']
    q = dict(id=st['id'],mode=declared['kind'],inputs=st['inputs'],needs=st['needs'],
             params=dict(output_id=declared['id'],fps=declared['fps']))
    return declared,q,pending(project,home,q)


def frontier(m,project,home,proof):
    """Only replay the declared predecessors, never invoke a producer."""
    if is_preview(project):
        from studio import typed_layout_discovery as D
        preview_frontier(project)
        MA.require(m,project,D.SP.M.MODE,D._target(project)[1])
        R._assignment(m,proof,dict(m.ledger()))
        return [s['id'] for s in project['stages']]
    declared,q,_ = _last(project,home)
    MA.require(m,project,q['mode'],declared)
    R._assignment(m,proof,dict(m.ledger()))
    return [s['id'] for s in project['stages'][:-1]]


def exchange(m,project,home,proof,reply,*,stages=None,base_sha=None,retake=None):
    """Review fresh technical witnesses without recording a verdict."""
    need(retake is None or reply is not None,'Retake without a signed review reply.')
    if is_preview(project):
        from studio import typed_layout_discovery as D
        preview_frontier(project)
        need(R.QUALIFICATIONS and stages and PC.hash_ok(base_sha),
             'qualified assignment and current preview replay required')
        review = (proof,reply) if retake is None else (proof,reply,retake)
        result = D.after_run(m,project,home,None,base_sha,stages,review=review)
        need(result.get('status')=='HELD' and 'review' in result and result.get('next_project') is None
             and result['production_ready'] is result['execution_authorized'] is result['release_authorized']
             is result['provider_authorized'] is False,'preview exchange held for technical evidence')
        return result
    declared,q,hold = _last(project,home)
    with MA.stage_scope(m,project,q['mode'],declared):
        result = stage(m,project,home,q,proof,reply,retake=retake)
    return dict(status='HELD',holds=[hold],review=result,production_ready=False,
                execution_authorized=False,release_authorized=False,provider_authorized=False)


def stage(m,project,home,q,proof=None,reply=None,*,retake=None):
    """Use the existing signed stage context for both blind issuance and reply.

    The request compiler reopens the current native roster and live decoder
    measurements. Only the independent reviewer's filtered output may leave.
    """
    need(retake is None or reply is not None,'Retake without a signed review reply.')
    if proof is None or not R.QUALIFICATIONS:
        need(reply is None,'reply without a qualified independent assignment')
        return pending(project,home,q)
    declared,metric,v,ids = _selection(project,home,q)
    mode = declared['kind']
    MA.active(mode)
    grant = MA.require(m,project,mode,declared)
    need(m.project==project['name'] and m.trust==MA.SG.PINNED.resolve()
         and R._identity(proof['assignment']['body']['reviewer']) in R.QUALIFICATIONS,
         'wrong original or unqualified reviewer')
    # Re-derive the exact stage from the signed graph, including the normal
    # runner selectors. A previous project's grant never covers this review.
    prefix = dict(project,stages=project['stages'][:-1])
    need(TF.DG.extend(prefix,[q],home)['project']==project,'changed current review declaration')
    live,c,rec = VR.TREE.selected_tree(m,PC.ROOT,project,ids,[])
    need(live.d==m.d and metric in rec and v in rec and live.source_ok(),
         'changed source or unregistered original review scope')
    visual = VR.V.read(rec,v)
    plan = VR.V.pins(rec,metric)
    need(plan['kind']==TF.GS.MW.KIND and visual['source_work']==plan
         and visual['source_event']==live.d['source']['event'] and 'origin' not in visual
         and visual['visual_profile']=='ordinary-prop','foreign current visual admission')
    for i in (metric,*ids):
        producer, = [s for s in project['stages'] if any(o['id']==i for o in s.get('makes',()))]
        need(TF.A.D.LN.proven(live,i,producer),'missing current registered review input')
    result = R.stage_review(c,live,rec,ids,[],declared,proof,reply,retake=retake)
    if reply is None:
        need(result['approved_plan']==plan and result['work']==VR.V.pins(rec,ids[1])
             and result['rate']==declared['fps'],'different original review work or clock')
    else:
        need(result['approved'] is result['release'] is result['provider_authorized'] is False
             and result['status'] in ('GATE_REPLAY_REQUIRED','RETAKE_REQUIRED'),
             'review cannot authorize final work')
    current = VR.CW.snapshot_same(live,c,rec,ids,[])
    MA.active(mode)
    need(current.d==live.d==m.d and MA.require(current,project,mode,declared)==grant,
         'review selection, authority or observations changed during handoff')
    return result
