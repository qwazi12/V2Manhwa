"""Declaration-only local shot plans and exposure from the existing typed setup.

No cut, voice, approval or media is authored here. The original private effects
intent has its own authority, distinct from the factory's global audio check.
The ordinary metadata bundle never includes a private worker request.
"""
from pathlib import Path

from finish import local_audio_scope as LA, native_picture_record as NP, speech_performance as speech
from studio import department_graph as DG, department_stage_requests as DS
from studio import department_work_roster as DW, production_contract as PC, run as RUN
from studio import typed_audio_intent as TAI, typed_plan_bindings as TP

need = PC.need
KIND = LA.KIND
SHOT = 'shot-plan'
EXPOSURE = NP.MODES[0]
PRIOR = ('source-continuity-requirements','actor-visibility')
SLOTS = ('shots','exposure')


def _check_slots(scene,row,plan,profile,report):
    TP._match_scene(row,scene,profile)
    offset = row['global_frames'][0]
    need(row['source_plan_sha256']==plan['plan_sha256']==report['source_plan_sha256']
         and scene['scene']==report['scene']
         and PC.canon(scene['shots'])==PC.canon(DW.shot_scope(plan,profile['rates'],offset))
         and PC.canon(report['frame_scopes'])==PC.canon(list(DS.frame_scopes(scene))),
         'different typed scene, source shot, editorial cut or delivery tick')
    # Both shot_plan.derive and native_picture_record.derive require all
    # three grids, even when the project exports a subset.
    DW.shot_scope(plan,[24,48,60],offset)
    need(len({s['id'] for s in scene['shots']})==len(scene['shots'])>0,
         'missing or repeated source shot')


def _holds(plan,intent):
    reasons = {}
    if DW.turn_owed(DW.turn_force_scope(plan)):
        # No ordinary typed camera guard currently carries this qualification.
        # Never treat a reviewed turn in another scene as this scene's evidence.
        reasons[DW.TURN_AUTHORITY] = 'Current native turn stage and its qualified shot guard required.'
    if intent['narration']=='spoken':
        # The current shot CLI does not accept the production contract's
        # narration archive. A local effects record cannot satisfy that role.
        reasons['reviewed-narration-timing'] = 'Global narrated timing and a supported local shot binding required.'
    try:
        treatment = speech.treatment(plan,intent)
    except ValueError as e:
        reasons['source-speech'] = str(e)
    else:
        if treatment['events'] or treatment['mode']!='no_source_speech':
            reasons['source-speech'] = 'Independent source speech treatment required before local exposure.'
    return reasons


def _setup(project,home,graph,profile,bound,rows,scenes,reports):
    by,out = graph[:2]
    shared = {'shots','exposure',*PRIOR}.intersection(bound)
    if len(scenes)==1 and TP.design_continuity(graph,bound):
        shared.remove('source-continuity-requirements')
    need(not shared and
         [s['scene'] for s in scenes]==list(rows) and len(reports)==len(scenes)>0,
         'singleton shot role or incomplete local scope')
    current = TAI.bindings(project,by,out,home,profile)
    need(current and all(bound.get(k)==v for k,v in current.items()),
         'exact original audio intent and factory check required')
    original, = out[TAI.ROOTS[0]]
    raw = TAI._read(dict(path=original['path'],sha256=original['hash']),home,TAI.INTENT)
    intent = TAI._intent(raw,profile['audio_mode'])
    _,_,assembly = TP._original(project,home,graph)
    if len(scenes)==1:
        from studio import typed_single_design as SD
        need(all(bound.get(k)==[s] for k,s in SD._stages(by).items()),
             'missing or different original design plan before shot setup')
    need(PC.canon(TP._rows(graph,assembly,project))==PC.canon(list(rows.values())),
         'changed ordinary scene metadata or producer')
    return original,intent,assembly


def _private(row,original,graph):
    by,out = graph[:2]
    runtime = row['runtime_plan']
    owner, = [s for s,items in out.items() for o in items if o['id']==runtime]
    need(RUN.coordinator_mode(by[owner])==TP.SP.RT.PLAN and len(out[owner])==1,
         'exact non-draft runtime plan required')
    sid = 'ts-audio-'+PC.digest([row['scene'],runtime,original['id'],original['hash']])[:32]
    return dict(id=sid,mode=RUN.SCENE_LOCAL_AUDIO_INTENT_MODE,
                needs=[owner,TAI.ROOTS[0]],inputs=[runtime,original['id']],params=dict(output_id=sid))


def _prior(report,graph,row):
    """Only resume from the checked TP.department_scene results."""
    waiting = {}
    by,out,_,_,selected,guards = graph
    for k in PRIOR:
        rec = report['roles'][k]
        if rec['status']=='DECLARATION_READY_NOT_APPROVED':
            waiting[k]='Declare the exact local '+k+' predecessor.'
            continue
        need(rec['status']=='DECLARED_NOT_APPROVED' and rec['scene']==row['scene'],
             'missing current local predecessor '+k)
        sid, = rec['stages']
        need(len(out[sid])==1 and out[sid][0]['kind']==k and not by[sid].get('diagnostic'),
             'wrong local predecessor '+k)
        if k=='actor-visibility':
            camera = row['stages']['camera']
            rigs = [i for i,(_,o) in selected[camera].items() if o['kind']=='skeleton']
            need(list(selected[sid])==[row['motion'],row['camera'],*rigs]
                 and set(guards[sid])==set(guards[camera]), 'foreign local visibility or omitted rig guard')
        else:
            need(list(selected[sid])==[row['plan']] and not guards[sid],
                 'foreign source continuity requirements')
    return waiting


def propose(project,home,graph,profile,scenes,local_rows,bound,reports):
    """Called by DS.prepare after source/reader replay and TP.department_scene.

    Return only ordinary DG requests. Keep the private local-intent declarations
    individually available for a separately authorized project successor.
    """
    from studio.chapter_pipeline_requests import _reuse_lookup
    home = Path(home).resolve()
    original,intent,assembly = _setup(project,home,graph,profile,bound,local_rows,scenes,reports)
    by,out,_,_,selected,guards = graph
    reuse = _reuse_lookup(project,home,DG.ROOT,selected,guards)
    inventory = {s for s,items in out.items() for o in items
                 if o['kind'] in (KIND,SHOT,NP.KINDS[EXPOSURE])}
    used,requests,private = set(),[],[]

    def existing(q,kind):
        worker,_,makes = DG.declaration(q['mode'],q['id'],q['params'])
        need(len(makes)==1 and makes[0]['kind']==kind,'wrong local shot output kind')
        st = reuse(q,worker,makes[0],[])
        if st is None:
            return None
        sid = st['id']
        need(sid not in used and not st.get('diagnostic') and not guards[sid]
             and RUN.media_stage(st)==(kind==KIND)
             and (q['id'] not in by or sid==q['id'])
             and all(o['id']!=q['id'] or s==sid for s,items in out.items() for o in items),
             'ambiguous, stale or foreign local shot declaration')
        used.add(sid)
        return sid

    for scene,report,canonical in zip(scenes,reports,assembly['scenes']):
        row = local_rows[scene['scene']]
        plan = canonical['plan']
        _check_slots(scene,row,plan,profile,report)
        req = DS.contract(scene,profile)
        orders = {o['role']:o for o in scene['orders']}
        proof = dict(scene=row['scene'],plan=row['plan'],runtime_plan=row['runtime_plan'],
                     private_requests=[],local_audio_stage=None,holds={},
                     execution_authorized=False,media_authorized=False,production_release=False)
        report['shot_setup'] = proof
        reasons = _holds(plan,intent)
        # A legitimate local intent may already exist for other departments
        # even when this scene still owes a turn or global voice review.
        q = _private(row,original,graph)
        local_audio = existing(q,KIND)
        proof['local_audio_stage'] = local_audio
        if not reasons and local_audio is None:
            private.append(q)
            proof['private_requests'].append(q)
            reasons[KIND] = 'Separate authorized scene-local effects scope required.'
        reasons.update(_prior(report,graph,row))
        if reasons:
            proof['holds'] = reasons
            for k in SLOTS:
                report['roles'][k].update(status='WAIT_DEPENDENCIES',proposal=None,
                    missing=list(reasons) if k=='shots' else ['shots'],
                    reason=' '.join(reasons.values()) if k=='shots' else 'Exact local shot plan required.')
            continue

        local = {k:[sid] for k,sid in row['stages'].items()}
        local[KIND] = [local_audio]
        doc,g = project,graph
        for k,mode,kind in (('shots',SHOT,SHOT),('exposure',EXPOSURE,NP.KINDS[EXPOSURE])):
            order = orders[k]
            deps = DS._active(order,req,local)
            need(order['applicable'] and req[k].mode=='production' and DS._mode(order)==mode
                 and not any(deps[x] for x in ('guards','ancestors','any_direct','any_ancestors')),
                 'unsupported guarded or alternate local shot input')
            if k=='shots':
                need(deps['inputs']==['plan','stage','motion',TAI.INTENT],
                     'global narration cannot be dropped from local shots')
                # The approved local worker alone selects the original source.
                # Preserve its distinct kind throughout this local declaration.
                deps['inputs'] = ['plan','stage','motion',KIND]
            else:
                need(deps['inputs']==['motion','shots','plan'],'wrong native exposure contract')
            ids = [local[d][0] for d in deps['inputs']]
            params = DS._params(order,scene)
            q = dict(id=params['output_id'],mode=mode,needs=ids,
                     inputs=[g[1][sid][0]['id'] for sid in ids],params=params)
            old = existing(q,kind)
            record = report['roles'][k]
            record.update(missing=[],scene=row['scene'],guards=[],selected=q['inputs'])
            record.pop('reason',None)
            if old is None:
                need(DS._offer(doc,home,scene,order,req[k],deps,local,g,None)==q,
                     'changed local scoped metadata proposal')
                requests.append(q)
                record.update(status='DECLARATION_READY_NOT_APPROVED',proposal=q)
                local[k] = [q['id']]
                if k=='shots':
                    doc = DG.extend(doc,[q],home)['project']
                    g = PC.project_structure(doc,RUN.PL.POLICY,DG.ROOT,home)
            else:
                local[k] = [old]
                DS._check_edges(order,deps,local,g)
                record.update(status='DECLARED_NOT_APPROVED',proposal=None,stages=[old])
            report['manual_stage_types'].pop(k,None)
    need(inventory==used,'unmatched, duplicated or foreign local audio, shot or exposure stage')
    if private:
        # Verify their union, never dispatch it or add it to ordinary metadata.
        new = DG.extend(project,private,home)['project']['stages'][len(project['stages']):]
        need(len(new)==len(private) and all(RUN.media_stage(s) and not s.get('diagnostic')
             and RUN.coordinator_mode(s)==RUN.SCENE_LOCAL_AUDIO_INTENT_MODE for s in new),
             'local audio must retain its separate signed authority')
    return requests
