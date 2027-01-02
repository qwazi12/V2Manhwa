"""EXACT WORKER RECEIPT BINDING for the private evidence and finishing modes of studio/run.py.

lineage.write_receipt() publishes nothing without an execution class it knows, and lineage.broken() replays that check on every later read.
Each mode below has one worker, one receipt format and one set of fixed statements. matches() is true only when the receipt has exactly those keys
and those statements, and names the one declared output by its real hash (and its real size, where the worker states one). Where the worker states
its selected and guard inputs they must be exactly the ones on record. Anything else, or anything unreadable, is a refusal.

This binds who wrote what from what. It is no evidence that the content is right and approves nothing: the gates of policy.py still have to answer."""
import importlib
from types import SimpleNamespace

PRIVATE=('in-process-private-directive-review','in-process-private-air-review','in-process-private-prop-review','in-process-private-continuity-review','in-process-private-cel-return','in-process-private-environment-art','in-process-private-generated-observation','in-process-private-historical-source',
 'in-process-private-independent-prop-evidence','in-process-private-native-render-evidence','in-process-private-observer-media','in-process-private-prop-mixed-master','in-process-private-prop-playback')
FINISH=('speech-mouth-frame-proof','speech-mouth-coverage','mouth-component-calibration','optical-mouth-coverage','optical-face-hand-coverage','face-hand-frame-proof','face-hand-coverage')
PIN={'id','kind','version','fp','sha256'}

# worker file -> (attribute that holds the receipt format or None, states its mode, states its inputs, what it always says)
NOT_RELEASED=dict(production_release=False)
NO_PROVIDER=dict(NOT_RELEASED,provider_authorized=False)
NO_ART=dict(NOT_RELEASED,art_approved=False)
TYPED=('RULES',True,True,dict(release=False,provider_authorized=False))
PROP=('RULES',True,False,NOT_RELEASED)
WORKERS={
 'assets/original_design_intent_worker.py':('RULES',True,True,dict(NO_PROVIDER,art_approved=False,owner_approved=False)),
 'finish/mouth_frame_proof.py':TYPED,'finish/mouth_coverage.py':TYPED,'finish/mouth_calibration.py':TYPED,'finish/optical_mouth.py':TYPED,
 'finish/optical_face_hand.py':TYPED,'finish/face_hand_proof.py':TYPED,'finish/face_hand_coverage.py':TYPED,
 'finish/cel_independent_observer.py':(None,True,False,NO_ART),
 'finish/production_cel_delivery.py':('RULES',True,False,dict(NO_ART,provider_invoked=False)),
 'finish/production_cel_worker.py':('RULES',True,True,dict(NO_PROVIDER,requires_existing_pc_gate=True,authority='NEW_METADATA_ONLY_UNAPPROVED')),
 'render/native_environment_package.py':(None,True,False,NO_PROVIDER),
 'world/environment_art_returns.py':(None,True,False,dict(NO_PROVIDER,art_approved=False)),
 'world/native_background_coverage.py':(None,True,False,NO_PROVIDER),
 'assets/component_catalog.py':('RECIPE',True,True,dict(NO_PROVIDER,art_approved=False)),
 'assets/design_adoption.py':('RECIPE',True,True,dict(NO_PROVIDER,authority='METADATA_ONLY_NO_NEW_ART_OR_OWNER_APPROVAL')),
 'assets/generated_design_observation.py':('INPUT',True,False,dict(NO_PROVIDER,art_approved=False,authority='INDEPENDENT_SUBMITTED_MEASUREMENT_ONLY_REVIEW_REQUIRED')),
 'assets/historical_character_archive.py':(None,True,False,dict(NOT_RELEASED,approval_transferred=False)),
 'assets/historical_character_observation.py':(None,False,False,NO_ART),
 'assets/historical_character_readoption.py':(None,False,False,NO_ART),
 'assets/articulation_acquisition.py':(None,True,False,NO_PROVIDER),
 'studio/typed_directive_intake.py':(None,True,False,NO_PROVIDER),
 'studio/typed_air_intake.py':(None,True,False,NO_PROVIDER),
 'studio/typed_prop_intake.py':(None,True,False,NO_PROVIDER),
 'studio/typed_continuity_intake.py':(None,True,False,NO_PROVIDER),
 'studio/typed_pose_intake.py':(None,True,False,NO_PROVIDER),
 'assets/articulation_amodal_intake.py':(None,True,False,NO_PROVIDER),
 'render/ordinary_prop_amodal.py':PROP,'render/ordinary_prop_actor_semantics.py':PROP,'render/ordinary_prop_scene_bridge.py':PROP,
 'render/ordinary_prop_scene_media.py':PROP,'world/native_prop_contact_force.py':PROP,
 'render/ordinary_prop_visual_story_review.py':('RULES',True,False,dict(NOT_RELEASED,audio_verified=False)),
 'render/native_render_media_worker.py':(None,True,False,NO_PROVIDER),
 'film/ordinary_prop_playback.py':('RULES',True,False,dict(NOT_RELEASED,owner_release=False)),
 'film/ordinary_prop_master.py':PROP,
}
# The two modes that publish a clip return the codec coordinator's own receipt.
CLIP_WORKER='film/mux_coordinator.py'
CLIPS=('ordinary-prop-visual-video','ordinary-prop-mixed-master')
CLIP=('RULES',True,True,dict(provider_authorized=False,release=False,authority='STAGED_CANDIDATE_ONLY_EXISTING_RUNNER_MUST_REGISTER_AND_GATE'))

def module(worker):return importlib.import_module(worker[:-3].replace('/','.'))

def owns(mode):
    """-> does this file have to answer for the receipt? Decided by the mode alone: a caller cannot name another class to get past it."""
    from studio import run as RUN
    return mode==RUN.ORIGINAL_INTENT_MODE or mode in FINISH or RUN.coordinator_execution(mode) in PRIVATE

def expected(worker,mode):
    """-> (the fixed part of the receipt, does it state its inputs)"""
    attr,named,rosters,says=CLIP if mode in CLIPS else WORKERS[worker]
    return dict(says,**({'format':getattr(module(CLIP_WORKER if mode in CLIPS else worker),attr)} if attr else {}),**({'mode':mode} if named else {})),rosters

def output_of(worker,mode,o,stated,have):
    """-> what the worker has to say about its one file"""
    if worker=='finish/production_cel_worker.py':
        n=stated.get('items')
        if type(n) is not int or n<1:raise ValueError('an empty return set is not a product')
        return dict(kind=o['kind'],path=o['path'],sha256=have['sha256'],items=n)
    return dict(o,sha256=have['sha256'],**({'bytes':have['bytes']} if mode in FINISH+CLIPS else {}))

def roster(rows):
    if not isinstance(rows,list) or any(type(q) is not dict or set(q)!=PIN for q in rows) or len({q['id'] for q in rows})!=len(rows):raise ValueError('invalid exact receipt roster')
    return {q['id']:q for q in rows}

def same(a,b):
    """Equality that keeps False apart from 0 and 1 apart from True."""
    if type(a) is not type(b):return False
    if type(a) is dict:return set(a)==set(b) and all(same(a[k],b[k]) for k in a)
    if type(a) is list:return len(a)==len(b) and all(map(same,a,b))
    return a==b

def matches(st,w,files,inputs,guards):
    try:
        from studio import run as RUN
        mode=RUN.coordinator_mode(st);worker=st['run'][1];o=st['makes'][0]                # refuses a foreign command, a diagnostic stage and a wrong output declaration
        if not owns(mode) or len(st['makes'])!=1 or type(w) is not dict:return False
        fixed,rosters=expected(worker,mode)
        if set(w)!=set(fixed)|{'output'}|({'selected','guards'} if rosters else set()) or not all(same(w[k],v) for k,v in fixed.items()):return False
        if set(files)!={o['path']} or not same(w['output'],output_of(worker,mode,o,w['output'],files[o['path']])):return False
        S,G=roster(inputs),roster(guards)
        if set(S)&set(G) or {i for i,q in S.items() if q['kind']!='code'}!=set(st['inputs']):return False
        if mode==RUN.TYPED_DIRECTIVE_MODE:
            from studio import typed_directive_intake as I
            _,digest=I.validate_declaration(o)
            if (not G or any(p['kind']!='code' for p in G.values())
                    or len(S)!=len(st['inputs']) or not I.roles([S[i]['kind'] for i in st['inputs']])
                    or w['output']['sha256']!=digest):return False
        if mode==RUN.TYPED_AIR_MODE:
            from studio import typed_air_intake as I
            _,digest=I.validate_declaration(o)
            if (not G or any(p['kind']!='code' for p in G.values())
                    or len(S)!=len(st['inputs']) or not I.roles([S[i]['kind'] for i in st['inputs']])
                    or w['output']['sha256']!=digest):return False
        if mode==RUN.TYPED_PROP_MODE:
            from studio import typed_prop_intake as I
            _,digest=I.validate_declaration(o)
            if (not G or any(p['kind']!='code' for p in G.values())
                    or len(S)!=len(st['inputs']) or not I.roles([S[i]['kind'] for i in st['inputs']])
                    or w['output']['sha256']!=digest):return False
        if mode in (RUN.TYPED_POSE_INTAKE_MODE,RUN.TYPED_CONTINUITY_MODE):
            if mode==RUN.TYPED_CONTINUITY_MODE:
                from studio import typed_continuity_intake as I
            else:
                from studio import typed_pose_intake as I
            _,digest=I.validate_declaration(o)
            if (not G or any(p['kind']!='code' for p in G.values())
                    or tuple(S[i]['kind'] for i in st['inputs'])!=I.KINDS or len(S)!=len(I.KINDS)
                    or w['output']['sha256']!=digest):return False
        if rosters and (roster(w['selected'])!=S or roster(w['guards'])!=G):return False
        if mode in FINISH:                                                                # the worker's own statement of which roles it may be made from
            module(worker).direct(SimpleNamespace(d=dict(artifacts={i:dict(q,draft=False) for i,q in S.items()})),list(st['inputs']))
        return True
    except (KeyError,TypeError,ValueError,AttributeError,IndexError):return False


# ---------------------------------------------------------------- the floor under every other metadata step
# These statements may be absent, but a step that makes one may only say no: no metadata step releases, clears for production or spends.
NEVER=('release','production_release','production_eligible','provider_authorized')

def floor(st,w,files,inputs,guards):
    """-> does the receipt of an in-process metadata step at least speak of this run? It has to name exactly the files the step made, by their real hashes, the
    mode that ran and, where it lists them, the records it read. It says nothing about whether the content is right: that is the gate of each kind."""
    try:
        from studio import run as RUN
        mode=RUN.coordinator_mode(st);makes={o['id']:o for o in st['makes']}
        if mode is None or RUN.coordinator_execution(mode)!='in-process-metadata' or type(w) is not dict or len(makes)!=len(st['makes']) or set(files)!={o['path'] for o in st['makes']}:return False
        if any(k in w and w[k] is not False for k in NEVER) or ('mode' in w and w['mode'] not in (mode,st['run'][2])):return False
        if 'output' in w and 'outputs' in w:return False
        if 'output' in w:rows=[w['output']]
        elif 'outputs' in w:
            if type(w['outputs']) is not dict or any(type(r) is not dict or r.get('id',i)!=i for i,r in w['outputs'].items()):return False
            rows=[dict(r,id=i) for i,r in w['outputs'].items()]
        else:rows=[dict(st['makes'][0],sha256=w.get('sha256'))] if len(makes)==1 else []
        if len(rows)!=len(makes) or any(type(r) is not dict for r in rows) or {r.get('id') for r in rows}!=set(makes):return False
        for r in rows:
            o=makes[r['id']];have=files[o['path']]
            if not {'id','kind','path','sha256'}<=set(r) or any(k in r and not same(r[k],o[k]) for k in o) or r['sha256']!=have['sha256'] or ('bytes' in r and not same(r['bytes'],have['bytes'])):return False
        for k,given in (('selected',inputs),('guards',guards)):
            if k in w and (type(w[k]) is not list or key(w[k])!=key(given)):return False
        return True
    except Exception:return False

def key(rows):
    """the records of a list whatever order a worker keeps them in, each with its version and its bytes"""
    return sorted((r['id'],r['kind'],r['version'],r['sha256']) for r in rows)
