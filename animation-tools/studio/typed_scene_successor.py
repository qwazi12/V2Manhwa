"""Continue an exhausted original typed scene handoff, without executing it.

Preparation is replayed from the signed project's own roots. The static helpers
cannot write or authorize a successor. Only after_scenes can store one, inside
the ordinary runner's still-current metric-work authority and live witnesses.
"""
from pathlib import Path

from finish import local_audio_scope as LA, native_picture_record as NP
from plan import readings as RD
from studio import character_stage_requests as CSR, next_metadata as NM
from studio import chapter_department_orders as DO, department_graph as DG
from studio import department_stage_requests as DS, production_contract as PC
from studio import project_factory as PF, typed_audio_intent as TAI, typed_layout_discovery as D
from studio import typed_plan_bindings as TP, typed_shot_requests as TSR, typed_picture_requests as TPR

CA, CEL, MA, RUN, SP, W = D.CA, D.CEL, D.MA, D.RUN, D.SP, D.W
need = PC.need
KINDS = {*TPR.KINDS,*TSR.PRIOR,TSR.KIND,TSR.SHOT,NP.KINDS[TSR.EXPOSURE]}


def evidence(graph,local_plans):
    """Collect existing ordinary producers and the complete selected/guard closure.

    Source comparison also opens the original planning register, which is not
    the production commit/reveal register. Both must be in current source scope.
    """
    by,out,_,anc,_,_ = graph
    need(local_plans,'ordered typed scene roster required')
    ids = {s for s,items in out.items() if any(o['kind'] in KINDS or
           (o.get('source') and o['kind']=='data') for o in items)}
    ids.add(TAI.KIND)
    if len(local_plans)==1:
        from studio import typed_single_design as SD
        ids.update(SD._stages(by).values())
    for row in local_plans:
        for k in TP.LOCAL:
            s = row['stages'][k]
            need(len(out[s])==1 and out[s][0]['id']==row[k]
                 and RUN.coordinator_mode(by[s])==TP.MODES[k] and not by[s].get('diagnostic'),
                 'missing or wrong local producer '+k)
            ids.add(s)
    extra = [o['id'] for s,items in out.items() if s in ids for o in items]
    return ids.union(*(anc[s] for s in ids)),extra


def rebuild(project,home,graph,packet,pins,successor,local_plans):
    """Reconstruct the original factory scope without trusting saved report files."""
    home = Path(home).resolve()
    by,out = graph[:2]
    need(not successor['requests'] and successor['project']==project and
         successor['can_execute'] is False and successor['media_authorized'] is False
         and successor['production_release'] is False and successor['actual_source_grant_verified'] is False
         and local_plans and 'character_order_scope' in project,
         'ordinary local continuation still pending or foreign')
    def source(key):
        sid = DS.ROOTS[key]
        o, = out[sid]
        need(o.get('source') and o['kind']=='data' and not by[sid].get('diagnostic')
             and by[sid]['files']==[o['path']], 'wrong frozen source role '+key)
        return TAI._read(dict(path=o['path'],sha256=o['hash']),home,
                         'story' if key=='source' else key)

    profile = W.exact_json(source('department-work-profile'),'original department profile')
    text,chapter = PF.source_text(source('source'),'typed-text')
    need(chapter is None and profile['source_mode']=='typed-text'
         and profile['render_mode']==project['render_mode'] and profile['rates']==PC.rates_of(project),
         'wrong original typed production profile')
    comparison = RD.compare(text,[source('reader-first'),source('reader-second')],
        W.exact_json(source('reader-register'),'original register'),
        review=W.exact_json(source('reader-review'),'original comparison review'))
    orders = DO.prepare(text,comparison,profile)
    binding = project['character_order_scope']
    # The production profile is frozen across two roots. Rebuild character
    # work and check the original digest, including explicit environment mode.
    context = dict(profile,source_sha256=out['src-story'][0]['hash'],
                   cast=sorted(binding['actors']),environment_mode=project['environment_mode'])
    work = CSR._current(context,binding)
    scope = NM.prepared_scope(PC.canon(project),work,home)
    if len(local_plans)==1:
        from studio import typed_single_design as SD
        scope = SD.restore(project,scope,home)
    scope = TP.bind(scope,project,home,packet,pins,successor)
    need(PC.canon(scope[TP.FIELD])==PC.canon(local_plans)
         and [s['scene'] for s in orders['scenes']]==[r['scene'] for r in local_plans],
         'changed issued scope or source scene order')
    return scope,orders


def batch(project,home,graph,scope,orders):
    """Admit only DS's explicit scene proposals into this append-only phase."""
    setup = DS.prepare(project,home,orders,W.sha(PF.canon(orders)),
                       scope=(PC.canon(scope),PC.digest(scope)))
    return _proposals(project,home,graph,scope,setup)


def _proposals(project,home,graph,scope,setup):
    need(setup['project_sha256']==PC.digest(project)
         and all(setup[k] is False for k in ('execution_authorized','provider_authorized',
                  'media_authorized','production_ready','production_release'))
         and [r['scene'] for r in setup['scenes']]==[r['scene'] for r in scope[TP.FIELD]],
         'different or authorizing department setup')
    modes = {k:k for k in TSR.PRIOR}
    modes.update(shots=TSR.SHOT,exposure=TSR.EXPOSURE)
    modes.update(TPR.MODES)
    expected = {s for s,items in graph[1].items() if any(o['kind'] in KINDS for o in items)}
    present,ordinary,private,waiting = [],[],[],[]
    original = TP.design_continuity(graph,scope['bindings'])
    if original is not None:
        need(len(scope[TP.FIELD])==1,'original continuity order outside a one-world source')
        present.append(original)
    for scene in setup['scenes']:
        for k,mode in modes.items():
            rec = scene['roles'][k]
            if rec['status']=='DECLARED_NOT_APPROVED':
                sid, = rec['stages']
                present.append(sid)
            elif rec['status']=='DECLARATION_READY_NOT_APPROVED':
                q = rec['proposal']
                need(q['mode']==mode and q['params'].get('scoped') is True,
                     'foreign or unscoped department proposal')
                ordinary.append(q)
            else:
                need(k in (*TSR.SLOTS,*TPR.MODES) and rec['status']=='WAIT_DEPENDENCIES'
                     and rec['proposal'] is None and rec['missing'],'incomplete local declaration')
        detail = scene['shot_setup']
        if detail['local_audio_stage'] is not None:
            present.append(detail['local_audio_stage'])
        for q in detail['private_requests']:
            need(q['mode']==RUN.SCENE_LOCAL_AUDIO_INTENT_MODE and not detail['media_authorized'],
                 'foreign or authorized private proposal')
            private.append(q)
        waiting.extend(dict(scope=scene['scene'],reason=reason) for reason in detail['holds'].values())
    need(set(present)==expected and len(present)==len(expected)
         and len(ordinary)==len(setup['bundle']['requests'])
         and sorted(map(PC.digest,ordinary))==sorted(map(PC.digest,setup['bundle']['requests'])),
         'foreign, hidden or repeated downstream producer')
    requests = [*setup['bundle']['requests'],*private]
    doc = project
    if requests:
        doc = DG.extend(project,requests,home)['project']
        new = doc['stages'][len(project['stages']):]
        need([st['id'] for st in new]==[q['id'] for q in requests]
             and all(not st.get('diagnostic') and RUN.media_stage(st)==
                     (q['mode']==RUN.SCENE_LOCAL_AUDIO_INTENT_MODE) for st,q in zip(new,requests)),
             'wrong local worker or missing private authorization boundary')
    return doc,requests,waiting


def _proof(m,project,base_sha,stages,graph,fields,local_plans):
    MA.active(SP.M.MODE)
    _,target = D._target(project)
    grant = MA.require(m,project,SP.M.MODE,target)
    need(grant['project_sha256']==base_sha and m.source_ok()
         and D.Manifest(m.path,project=m.project,trust=m.trust).d==m.d,
         'changed current execution grant, source or manifest')
    sids,extra = evidence(graph,local_plans)
    D._roster(graph,sids,stages,grant)
    pins,products,owners = D._records(graph,sids,fields,m.d['artifacts'],m.d['source'],extra=extra)
    need(all(D.LN.proven(m,i,graph[0][owners[i][0]]) for i in products),
         'unproven ordinary scene or ancestor')
    TAI._replay(m,project)
    CEL.approved(None,m,extra)
    return pins


def after_scenes(m,project,home,project_path,base_sha,stages,graph,packet,successor,local_plans,*,review=None):
    """Only from typed_scene_discovery.after_layout after the exact no-op replay."""
    phase = 'current signed typed scene continuation required'
    try:
        MA.active(SP.M.MODE)
        need(type(m) is D.Manifest and m.trust==MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha),phase)
        home = Path(home).resolve()
        target,_ = D._target(project)
        need(graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),phase)
        fields,_ = D.selection(graph,target)
        phase = 'current ordinary scene outputs, grants, receipts and independent reviews required'
        proof = _proof(m,project,base_sha,stages,graph,fields,local_plans)
        pins = {i:CEL.pin(a) for i,a in m.d['artifacts'].items()}
        need(SP.from_manifest(m,project,home,packet)==successor,phase)
        phase = 'original typed profile, reader evidence or ordered local scope differs'
        scope,orders = rebuild(project,home,graph,packet,pins,successor,local_plans)
        TP.verify_scope(project,scope,home,graph,manifest=m)
        if len(local_plans)==1 and any(st.get('run',[])[1:]==[RUN.TYPED_POSE_INTAKE_WORKER,
                RUN.TYPED_POSE_INTAKE_MODE] for st in project['stages']):
            from studio import typed_pose_projection as TPP
            phase = 'Verified actor settlement and complete independently observed pose records required.'
            raw,serialized = PC.canon(project),PC.canon(scope)
            inventory = PC.examine(raw,serialized,PC.sha(serialized),policy=RUN.PL.POLICY,
                                   routes=RUN.gateset.ROUTES,home=home,current_manifest=m,current_stages=stages)
            actors = inventory['current_actor_design_scope']
            need(actors and actors.get('pose_evidence') and not any(
                row['code']=='UNPROVEN_TYPED_POSE_INTAKE' or row['role'].startswith(TPP.PREFIX)
                for row in inventory['structural_faults']), phase)
            MA.active(SP.M.MODE)
        phase = 'current local effects approval and plan replay required'
        for sid,items in graph[1].items():
            for o in items:
                if o['kind']==TSR.KIND:
                    row, = [r for r in local_plans if r['runtime_plan'] in graph[4][sid]]
                    LA.current_scope(m,PC.ROOT,project,o['id'],row['plan'])
        phase = 'current scoped continuity, visibility, shot or exposure declarations disagree'
        doc,requests,waiting = batch(project,home,graph,scope,orders)
        phase = 'typed source, approvals or execution records changed during scene setup'
        need(_proof(m,project,base_sha,stages,graph,fields,local_plans)==proof,phase)
        MA.active(SP.M.MODE)
        if not requests and not waiting:
            from studio import typed_preview_requests as TPV
            return TPV.after_guides(m,project,home,project_path,base_sha,stages,graph,scope,orders,review=review)
        if not requests:
            held = CA.held('current independent preview evidence required for all scoped picture plans and guides')
            if waiting:
                held['holds'] = waiting
            return held
        phase = 'original graph changed or append-only typed continuation cannot be stored'
        need(review is None,'review cannot write any successor')
        path = CA.store_next(project_path,doc,base_sha)
        holds = [dict(scope='typed-scenes',reason=x) for x in successor['holds']]
        holds.extend(waiting)
        holds.append(dict(scope='typed-scenes',reason='Fresh exact authorization and independent checks required.'))
        return dict(format=CA.FORMAT,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',holds=holds,
                    request_count=len(requests),next_project=path,local_plans=local_plans,
                    execution_authorized=False,media_authorized=False,provider_authorized=False,
                    production_ready=False,release_authorized=False,executed_next_graph=False)
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,OSError,D.Blocked,RUN.Invalid,CEL.Hold):
        return CA.held(phase)
