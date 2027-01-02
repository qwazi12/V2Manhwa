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
        need(sole(kind,fps)==i and len(set(deps))==len(ids) and producer==dict(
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
    check(v,M.V_ADMISSION,source)
    c,master = sole(M.V_CLIP,rate),sole(M.V_MASTER,rate)
    check(c,M.V_CLIP,[v,source[-3:][TF.FR.RATES.index(rate)]],rate)
    check(master,M.V_MASTER,[v,c],rate)
    ids = [v,c,master]
    if mode==F.REVIEW:
        check(sole(VR.MODE,rate),VR.MODE,ids,rate)
        base = [sole(k,rate if k in (M.V_CLIP,M.V_MASTER,M.V_REVIEW) else None)
                for k in M.BASE.values()]
        ids = []
        for kind in M.MODES:
            i = sole(kind,rate)
            check(i,kind,[*base,*ids],rate)
            TF.RUN.scene_global_mux_inputs(owners[i],stages,owners[i]['inputs'])
            ids.append(i)
    check(sid,mode,ids,rate)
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


def _last(project,home):
    st = project['stages'][-1]
    declared, = st['makes']
    q = dict(id=st['id'],mode=declared['kind'],inputs=st['inputs'],needs=st['needs'],
             params=dict(output_id=declared['id'],fps=declared['fps']))
    return declared,q,pending(project,home,q)


def frontier(m,project,home,proof):
    """Only replay the declared predecessors, never invoke a producer."""
    declared,q,_ = _last(project,home)
    MA.require(m,project,q['mode'],declared)
    R._assignment(m,proof,dict(m.ledger()))
    return [s['id'] for s in project['stages'][:-1]]


def exchange(m,project,home,proof,reply):
    """Review fresh technical witnesses without recording a verdict."""
    declared,q,hold = _last(project,home)
    with MA.stage_scope(m,project,q['mode'],declared):
        result = stage(m,project,home,q,proof,reply)
    return dict(status='HELD',holds=[hold],review=result,production_ready=False,
                execution_authorized=False,release_authorized=False,provider_authorized=False)


def stage(m,project,home,q,proof=None,reply=None):
    """Use the existing signed stage context for both blind issuance and reply.

    The request compiler reopens the current native roster and live decoder
    measurements. Only the independent reviewer's filtered output may leave.
    """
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
    result = R.stage_review(c,live,rec,ids,[],declared,proof,reply)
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
