"""Read-only review of one independently measured source-local preview.

The pending human finding is never treated as a passed gate. The live
runner supplies the exact approved ancestors and the current measurement.
Only independent_reviewer may project questions or check signed replies.
"""
from contextvars import ContextVar

from motion import preview_technical as T, preview_visual as PV
from studio import independent_reviewer as R, typed_preview_acceptance as A

HUMAN, HUMAN_RULE = T.REVIEW, T.REVIEW_RULE
GATE = 'preview-acceptance'
need, PC, MA = A.need, A.PC, A.MA
_LIVE = ContextVar('typed_preview_review',default=None)


def measurement(scope,rows):
    """Only the measured frame roster plus the outstanding review is eligible."""
    pin = R._pin(scope['artifact'])
    frames = scope['frames']
    need(pin['kind']==T.ACCEPT and type(frames) is list and frames
         and PC.canon(frames)==PC.canon(list(range(len(frames))))
         and type(rows) is list and len(rows)==2,'missing complete live preview measurement')
    for row,rule,verdict,kind in zip(rows,('PVT-ACCEPT-01','PVT-ACCEPT-02'),
                                   ('PASS','NEEDS REVIEW'),('measured','declared'),strict=True):
        ev = row['evidence']
        need((row['rule'],row['verdict'],row['entity'],row['unit'])==(rule,verdict,pin['id'],'item')
             and (ev['checker'],ev['checker_version'],ev['kind'])==(T.COMMAND,T.ACCEPT_RULE,kind)
             and type(ev['version']) is int
             and (ev['artifact'],ev['version'],ev['fingerprint'],ev['sha256'])==
                 (pin['id'],pin['version'],pin['fp'],pin['sha256']),
             'foreign, stale or conflicting preview evidence')
    need(rows[0]['units']==[str(n) for n in frames] and rows[0]['missing']==[]
         and rows[1]['units']==[] and rows[1]['missing']==[pin['id']],
         'technical evidence does not cover the ordered frame roster')


def units(scope,plan,acceptance,visuals,pins):
    """Compile a fixed question per actual image, with no prior findings."""
    seen = set()
    def check(p,kind,doc=None):
        p = R._pin(p)
        need(p['kind']==kind and p['id'] not in seen and PC.canon(pins.get(p['id']))==PC.canon(p),
             'duplicate, foreign or stale preview input')
        seen.add(p['id'])
        if doc is not None:
            need(T.W.sha(T.W.canon(doc)+b'\n')==p['sha256'],'changed preview metadata')
        return p

    artifact = check(scope['artifact'],T.ACCEPT,acceptance)
    tech = check(scope['plan'],T.KIND,plan)
    guide = check(scope['guide'],T.NG.NUMERICAL_KIND)
    scene = plan['scene']
    rate,pose = scope['rate'],scope['pose']
    frames = scene['frames']
    count = len(frames)
    need(type(rate) is int and rate in (24,48,60) and pose in T.BP.POSES
         and 0<count<=T.BP.MAX_FRAMES and type(visuals) is list
         and count==len(visuals)==len(plan['alignment_scope'])==len(acceptance['alignments'])
         ==len(acceptance['visuals']) and PC.canon(scope['frames'])==PC.canon(list(range(count))),
         'missing, extra or unordered preview frames')
    need(plan['format']==T.FORMAT and plan['version']==T.RULES
         and plan['authority']=='NONRELEASE_TECHNICAL_PREVIEW_PLAN_ONLY'
         and plan['production_release'] is plan['provider_authorized'] is False
         and acceptance['format']=='native-preview-acceptance-1'
         and acceptance['production_release'] is scope['production_release'] is False
         and scope['authority']==acceptance['authority']=='PRIVATE_MEASURED_PREVIEW_ALIGNMENT_ONLY'
         and acceptance['plan']==tech and scene['guide']==acceptance['guide']==guide
         and scene['rate']==acceptance['rate']==rate and scene['pose']==acceptance['pose']==pose
         and T.BP.digest(acceptance['alignments'])==scope['alignment_scope_sha256']
         and T.BP.digest(acceptance['visuals'])==scope['visual_scope_sha256'],
         'wrong approved plan, guide, clock or measured acceptance')
    result = []
    for n,(frame,geometry,alignment,judge,visual) in enumerate(zip(
            frames,plan['alignment_scope'],acceptance['alignments'],acceptance['visuals'],visuals,strict=True)):
        tick = n*(240//rate)
        shot = frame['shot']
        need(PC.ident(shot) and all(type(r['n']) is int and r['n']==n
             for r in (frame,geometry,alignment,judge))
             and all(type(r['i']) is int and r['i']==tick for r in (frame,geometry))
             and geometry['shot']==shot and geometry['geometry_sha256']==T.BP.digest(frame),
             'preview frame, shot, geometry or native tick differs')
        check(alignment['artifact'],T.ALIGN)
        check(judge['artifact'],PV.JUDGE,visual)
        clock = dict(frame=n,i=tick,fps=rate,shot=shot)
        need(visual['format']==PV.JUDGE_RULE and visual['authority']=='INDEPENDENT_VISUAL_PREVIEW_ONLY'
             and visual['production_release'] is False and visual['measurement']['verdict']=='PASS'
             and visual['plan']==tech and visual['guide']==guide
             and PC.canon(visual['scope'])==PC.canon(clock),'wrong or unverified preview frame')
        picture = check(visual['picture'],T.RGBA)
        unit = dict(id='preview-'+str(n),frames=[n,n+1],frame_ids=[n],rate=rate,
                    pose=pose,clock=clock,picture=picture,acceptance=artifact,plan=tech)
        result.append(dict(id=unit['id'],scope=unit,scope_sha256=R.SEM.sha(unit),
                           frame_ids_sha256=R.SG.digest([n]),frames=unit['frames'],rate=rate,
                           question='Compare this '+pose+' frame with the approved preview plan. '
                                    'Describe the visible poses, placement and occlusion, including any defects.'))
    return result


def request(c,*,stages):
    """Private assignment input only. Reopen the exact authorized pending work."""
    from studio import gateset, scene_production_roles as SPR, typed_single_design as SD
    D = A.D
    MA.active(A.MODE)
    m,project,i = c.m,c.project,c.id
    need(type(m) is D.Manifest and m.trust==MA.SG.PINNED.resolve() and c.root==PC.ROOT
         and m.project==project['name'] and project['render_mode']=='ordinary-prop'
         and PC.rates_of(project)==[24,48,60],'current ordinary typed preview required')
    _,target = D._target(project)
    grant = MA.require(m,project,A.MODE,target)
    need(m.source_ok() and D.Manifest(m.path,project=m.project,trust=m.trust).d==m.d,
         'changed preview manifest or source')
    home = SD.TD._home({s['id']:s for s in project['stages']})
    graph = PC.project_structure(project,R.policy.POLICY,PC.ROOT,home)
    by,out,_,anc,selected,guards = graph
    need(i in by and len(out[i])==1 and out[i][0]['id']==i and out[i][0]['kind']==T.ACCEPT
         and not guards[i] and D.RUN.coordinator_mode(by[i])==T.ACCEPT,
         'expected an exact preview acceptance target')
    required = {i,*anc[i]}
    D._roster(graph,required,stages,grant)
    pins,products,owners = D._records_for(graph,required,[i],m.d['artifacts'],m.d['source'])
    need(all(D.LN.proven(m,j,by[owners[j][0]]) for j in products),
         'unproven preview prerequisite or acceptance')
    _,_,assembly = A.TP._original(project,home,graph)
    if len(assembly['scenes'])==1:
        _,row = SPR.typed_design_pair(project)
        guide, = A.V.guide_ids(graph,[row])
    else:
        rows = A.TP._rows(graph,assembly,project)
        guides = A.V.guide_ids(graph,rows)
        tech, = [j for j,(_,o) in selected[i].items() if o['kind']==T.KIND]
        (row,guide), = [(r,g) for r,g in zip(rows,guides,strict=True) if g in selected[tech]]
    a = m.d['artifacts'][i]
    need(R.routes().get(HUMAN)==R.REVIEW and gateset.routed(T.ACCEPT,GATE)[0] is T.acceptance_gate
         and R.policy.POLICY['gates'][T.ACCEPT]=={GATE:T.ACCEPT_RULE,HUMAN:HUMAN_RULE}
         and not any(v.get('artifact')==i and v.get('gate')==HUMAN and
                     v.get('version')==a['version'] and v.get('fp')==a['fp']
                     for v in m.d['verdicts']),
         'review is already decided or conflicts with a prior finding')
    # acceptance_review_scope checks all selected and guard ancestors with
    # live witnesses. The acceptance itself must still await human review.
    scope = T.acceptance_review_scope(c)
    live = R._witness(m,pins[i],GATE)
    measurement(scope,live)
    need(gateset.witness(m)(i,a['version'],a['fp'],GATE,T.ACCEPT_RULE)=='NEEDS REVIEW',
         'preview must still await the independent decision')
    tech,rate = scope['plan']['id'],scope['rate']
    start,stop = row['native_range']
    need(type(rate) is int and rate in (24,48,60) and scope['artifact']==pins[i] and scope['guide']==pins[guide]
         and list(selected[tech])[:1]==[guide] and row['plan'] in pins
         and 0<=start<stop and stop-start==len(scope['frames'])*(240//rate)
         and out[i][0]['fps']==rate,'preview outside the original projected plan or clock')
    read = T.NG.CEL.read
    acceptance = read(c.file)
    alignments = [r['artifact']['id'] for r in acceptance['alignments']]
    judgements = [r['artifact']['id'] for r in acceptance['visuals']]
    need(list(selected[i])==[tech,*alignments,*judgements],
         'changed technical, alignment or visual input order')
    plan = read(m.file(tech))
    visuals = [read(m.file(j)) for j in judgements]
    owed = units(scope,plan,acceptance,visuals,pins)
    need(all(v['picture']['id'] in selected[j] and v['picture']['id'] in selected[k]
             for j,k,v in zip(judgements,alignments,visuals,strict=True)),
         'independent observation and measurement require the same picture')
    excluded = R.SEM.owners(m,i,R.policy.POLICY)
    need(MA.require(m,project,A.MODE,target)==grant and m.source_ok()
         and D.Manifest(m.path,project=m.project,trust=m.trust).d==m.d
         and R._witness(m,pins[i],GATE)==live,'preview changed during review preparation')
    MA.active(A.MODE)
    return dict(format=HUMAN_RULE,gate=HUMAN,project=m.project,project_sha256=grant['project_sha256'],
                scope_id=m.d['scope_id'],source_event=m.d['source']['event'],
                source_scope_sha256=R.SG.digest(m.d['source']['scope']),excluded_owners=excluded,
                acceptance=pins[i],source_work=pins[tech],local_plan=pins[row['plan']],
                review_scope=scope,measurement_sha256=R.SG.digest(live),
                rate=rate,frames_n=len(owed),units=owed,approved=False,release=False)


def current(m,req):
    """The shared reviewer calls this on issuance and again on signed return."""
    context = _LIVE.get()
    need(context is not None and context[0].m is m,'live preview review context required')
    c,stages = context
    need(PC.canon(request(c,stages=stages))==PC.canon(req),
         'changed preview scope, frame roster, question or evidence')


def stage(c,proof,reply=None,retake=None,*,stages=None):
    """Only inside the signed inventory replay. Never produce a gate verdict."""
    need(retake is None or reply is not None,'Retake without a signed review reply.')
    need(R.QUALIFICATIONS and proof is not None and stages,
         'current qualified assignment and live preview inventory required')
    MA.active(A.MODE)
    R._assignment(c.m,proof,dict(c.m.ledger()))
    token = _LIVE.set((c,stages))
    try:
        req = request(c,stages=stages)
        if reply is None:
            return R.review_request(c.m,req,proof)
        from studio import typed_review_retake as TR
        return TR.checked(c.m,req,proof,reply,reference=retake)
    finally:
        _LIVE.reset(token)
