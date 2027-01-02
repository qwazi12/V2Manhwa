"""Bind independently checked ordinary chapter departments to one local scene.

Declaration is static. Publication needs existing signed private read authority,
the actual scene's approved inputs, and current immutable production receipts.
No local record substitutes for full-story continuity, playback or release.
"""
from collections import Counter
from pathlib import Path
from studio import role_output as RO

WORKER = 'studio/chapter_scene_completion.py'
MODE = KIND = 'approved-chapter-scene-completion'
RULES = KIND + '-1'
RATES = (24, 48, 60)
ROLES = dict(runtime_plan='approved-chapter-scene-runtime-plan', plan='plan-2', layout='metric-layout',
             stage='stage', actor_binding='approved-chapter-scene-ordinary-actor-binding',
             motion='motion', camera='camera', state_join='approved-native-state-join',
             audio_intent='approved-chapter-local-audio-intent', shot_plan='shot-plan',
             sound_plan='sound-plan', effects_master='approved-scene-local-effects-master',
             xsheet='xsheet', picture='picture-plan', guide='native-guide-numerical-record',
             native_obligation_intent='native-obligation-intent', background_layout='background-layout',
             light='environment-light-design', background_observation='background-observation',
             cel_jobs='production-cel-job-set', cel_returns='production-cel-return-set',
             render_request='renderrequest', rendered='rendered')
MANY = dict(rigs='skeleton', articulations='articulation', preview_accepts='native-preview-acceptance')
TYPED = dict(ROLES, runtime_plan='approved-typed-scene-runtime-plan',
             actor_binding='approved-scene-ordinary-actor-binding',
             audio_intent='approved-scene-local-audio-intent')
TYPED_PROP = dict(TYPED, rendered='ordinary-prop-rendered')
KEY = {v: k for table in (ROLES, TYPED, TYPED_PROP, MANY) for k, v in table.items()}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def declaration(i):
    return dict(id=i, kind=KIND, path=RO.scoped(i, KIND + '.json'))


def roles(kinds):
    count = Counter(kinds)
    n = count.pop(MANY['rigs'], 0)
    return (n > 0 and count.pop(MANY['articulations'], 0) == n
            and count.pop(MANY['preview_accepts'], 0) == 2 * len(RATES)
            and count in (Counter(ROLES.values()), Counter(TYPED.values()), Counter(TYPED_PROP.values())))


def _group(ids, owners):
    need(len(ids) == len(set(ids)) and all(i in owners for i in ids)
         and roles(owners[i][1]['kind'] for i in ids), 'missing, extra or duplicate scene role')
    result = {k: [] for k in MANY}
    for i in ids:
        key = KEY[owners[i][1]['kind']]
        if key in MANY:
            result[key].append(i)
        else:
            result[key] = i
    return result


def extend_local_requests(add, local, owners, selected, guards):
    """Use only the current continuation and the exact registered scene edges.

    Existing aggregate returns may be present without re-supplying every
    component. Resolve missing IDs only from their exact producer edges.
    """
    z = dict(local)
    scene = z['scene']
    RO.scoped(scene, 'scene.json')

    def recover(key, parent, edges):
        if not z.get(parent):
            return
        sid = owners[z[parent]][0]
        if sid not in edges:  # pending stage, no registered parent to consult
            return
        wanted = (ROLES | MANY)[key]
        found = [i for i, (_, o) in edges[sid].items() if o['kind'] == wanted]
        if key in MANY:
            need(not z.get(key) or set(z[key]) == set(found), 'conflicting scene ' + key)
            z[key] = sorted(found)
        else:
            need(len(found) <= 1 and (not z.get(key) or found == [z[key]]),
                 'conflicting or ambiguous scene ' + key)
            if found:
                z[key] = found[0]

    recover('background_observation', 'render_request', guards)
    recover('cel_returns', 'render_request', guards)
    recover('cel_jobs', 'cel_returns', selected)
    recover('preview_accepts', 'cel_jobs', guards)
    recover('background_layout', 'background_observation', selected)
    recover('background_layout', 'light', selected)
    if z.get('background_layout') and not z.get('light'):
        # Light is a consumer of this exact layout. No other scene's design
        # or inferred default may fill it, even if there is only one design.
        matches = [i for i, (sid, o) in owners.items() if o['kind'] == ROLES['light']
                   and z['background_layout'] in selected.get(sid, {})]
        need(len(matches) <= 1, 'ambiguous light designs for this scene layout')
        if matches:
            z['light'] = matches[0]
    missing = [k for k in (*ROLES, *MANY) if not z.get(k)]
    if missing:
        return dict(roles={}, holds=['missing current scene evidence: ' + ', '.join(missing)],
                    can_execute=False, production_release=False)
    need(all(type(z[k]) is list for k in MANY), 'expected exact scene rig and review lists')
    ids = [z[k] for k in ROLES] + [i for k in MANY for i in z[k]]
    need(_group(ids, owners) == {k: z[k] for k in (*ROLES, *MANY)}, 'scene role substitution')
    # If all roles already exist, reject conflicts before proposing even
    # a static record. RUN.load repeats this check for pending declarations.
    if all(owners[i][0] in selected and owners[i][0] in guards for i in ids):
        check_links(z, owners, lambda i: list(selected[owners[i][0]]),
                    lambda i: list(guards[owners[i][0]]))
    i = add(scene, 'scene-completion', MODE, ids)
    need(i not in ids, 'aliased scene record')
    return dict(roles={**{k:z[k] for k in (*ROLES,*MANY)}, 'scene_completion': i},
                holds=[], can_execute=False, production_release=False)


# Only the intersections with other selected scene roles are specified here.
# Full producer-specific checks still run, including all private art, world,
# signed review, measurement and audio gates.
EDGES = {
    'plan': ('runtime_plan',),
    'layout': ('plan',),
    'stage': ('plan', 'layout'),
    'actor_binding': ('plan', 'layout', 'stage', 'rigs', 'articulations'),
    'motion': ('plan', 'layout', 'stage', 'actor_binding', 'rigs', 'articulations'),
    'camera': ('plan', 'stage', 'motion', 'actor_binding', 'rigs'),
    'state_join': ('plan', 'stage', 'motion', 'camera', 'rigs'),
    'audio_intent': ('plan',),
    'shot_plan': ('plan', 'stage', 'motion', 'audio_intent'),
    'sound_plan': ('motion', 'shot_plan', 'rigs'),
    'effects_master': ('motion', 'shot_plan', 'sound_plan', 'audio_intent'),
    'xsheet': ('plan', 'motion', 'shot_plan'),
    'picture': ('motion', 'camera', 'xsheet', 'rigs'),
    'guide': ('stage', 'motion', 'camera', 'xsheet', 'picture', 'rigs'),
    'native_obligation_intent': ('plan', 'motion', 'xsheet', 'picture', 'sound_plan'),
    'background_layout': ('motion', 'camera', 'picture'),
    'light': ('background_layout',),
    'background_observation': ('background_layout', 'motion', 'camera', 'picture'),
    'cel_jobs': ('motion', 'camera', 'xsheet', 'picture', 'shot_plan'),
    'cel_returns': ('cel_jobs',),
    'render_request': ('motion', 'camera', 'xsheet', 'picture'),
    'rendered': ('motion', 'camera', 'picture'),
}
GUARDS = {k: ('articulations',) for k in ('camera', 'picture', 'sound_plan', 'guide')}
GUARDS.update(cel_jobs=('preview_accepts',),
              render_request=('state_join', 'native_obligation_intent', 'cel_returns', 'background_observation'))


def _prop_raster_links(z, owners, direct, guarded, by):
    """Reconcile the typed scene's empty-prop work with its guarded native request.

    Registered semantic parents are unordered and omit implementation code.
    Require the same exact data edges in the declaration, without relying on
    stage IDs or replacing any of the independent ledger and raster checks.
    """
    from render import ordinary_prop_scene_bridge as SB
    PR = SB.PR

    def kind(i):
        return owners[i][1]['kind']

    def one(ids, role):
        found = [i for i in ids if kind(i) == role]
        need(len(found) == 1, 'missing or ambiguous native prop parent ' + role)
        return found[0]

    def parents(i):
        need(all(kind(j) == 'code' for j in guarded(i)), 'hidden native prop guard')
        return [j for j in direct(i) if kind(j) != 'code']

    rq = z['render_request']
    guards = [i for i in guarded(rq) if kind(i) != 'code']
    required = [PR.PW.PPP.KIND, 'source-performance-requirements', 'source-reaction-scope',
                *(TYPED_PROP[k] for k in GUARDS['render_request'])]
    need(Counter(map(kind, guards)) == Counter(required)
         and not set(guards).intersection(direct(rq)), 'wrong native render request guards')
    proof = one(guards, PR.PW.PPP.KIND)
    performance = one(guards, 'source-performance-requirements')
    reaction = direct(one(guards, 'source-reaction-scope'))
    observation = one(guards, TYPED_PROP['background_observation'])
    layout = one(direct(observation), TYPED_PROP['background_layout'])
    join = direct(one(guards, TYPED_PROP['state_join']))
    physics = direct(proof)
    tracks = one(physics, 'actor-state-tracks')
    need(layout == z['background_layout'] and one(join, PR.PW.PPP.KIND) == proof
         and one(join, 'actor-state-tracks') == tracks
         and one(reaction, 'actor-state-tracks') == tracks
         and one(reaction, 'source-performance-requirements') == performance
         and one(direct(performance), TYPED_PROP['plan']) == z['plan']
         and all(one(physics, TYPED_PROP[k]) == z[k] for k in ('plan', 'stage', 'motion', 'camera')),
         'foreign native prop layout, physics or actor tracks')

    raster, = by[PR.KIND]
    selected = parents(raster)
    work = one(selected, PR.PW.KIND)
    layer = one(selected, PR.PLS.KIND)
    need(Counter(selected) == Counter([rq, work, layer])
         and Counter(parents(layer)) == Counter([rq, work])
         and Counter(parents(work)) == Counter([rq, layout, proof, z['stage'], tracks]),
         'foreign native prop raster request, layer scope or work')
    ledger, = by[SB.LED.KIND]
    candidate, = by[SB.PP.CANDIDATE]
    complete, = by[SB.OPA.ALL]
    for child, required in ((ledger, [rq, raster, work, layer]),
                            (candidate, [rq, raster, ledger]), (complete, [candidate, raster])):
        selected = parents(child)
        need(all(one(selected, kind(i)) == i for i in required),
             'different native prop scope in ledger, candidate or readback')


def prop_links(z, owners, direct, guarded):
    """Only the exact native candidate, guarded visual review and independent clips."""
    from film import ordinary_prop_visual_video as VV
    from render import ordinary_prop_scene_bridge as SB, ordinary_prop_actor_semantics as AS
    from render import ordinary_prop_visual_story_review as SR
    def kind(i):
        return owners[i][1]['kind']
    observed = list(direct(z['rendered']))
    by = SB.groups(owners, observed, SB.RENDERED)
    for k in ('render_request','motion','camera','picture'):
        need(by[TYPED_PROP[k]] == [z[k]], 'different native scene ' + k)
    candidate, = by[SB.PP.CANDIDATE]
    complete, = by[SB.OPA.ALL]
    _prop_raster_links(z, owners, direct, guarded, by)
    videos = by[VV.MODE]
    need(Counter(owners[i][1]['fps'] for i in videos)==Counter(RATES),
         'missing or repeated native scene clip rate')
    for i in videos:
        need(Counter(list(direct(i)))==Counter([candidate,complete,z['motion'],z['shot_plan']])
             and not guarded(i), 'foreign native scene clip')
    guards = list(guarded(z['rendered']))
    need(Counter(map(kind,guards))==Counter([AS.SEQUENCE,SR.REVIEW]),'incomplete actor or visual review guards')
    seq, = [i for i in guards if kind(i)==AS.SEQUENCE]
    review, = [i for i in guards if kind(i)==SR.REVIEW]
    jobs, = [i for i in direct(review) if kind(i)==SR.JOB]
    need(Counter(list(direct(review)))==Counter([candidate,jobs])
         and Counter(list(direct(jobs)))==Counter([*observed,z['plan'],z['shot_plan']])
         and list(guarded(jobs))==[seq], 'visual review does not cover these frames and clips')
    expected = [candidate,complete,z['plan'],z['stage'],z['motion'],z['camera'],z['picture']]
    kinds = set(map(kind,expected))
    need(Counter(i for i in direct(seq) if kind(i) in kinds)==Counter(expected),
         'foreign actor sequence')
    frames = by[SB.FRAME]
    common = {i for i in observed if kind(i) in SB.COMMON}
    need(all({i for i in direct(f) if kind(i) in SB.COMMON}==common for f in frames)
         and {owners[i][1]['fps'] for i in frames}==set(RATES),
         'frame proof missing native scene parents or rate')
    return videos


def check_links(z, owners, direct, guarded):
    """Apply identical identity checks to declared and registered edges."""
    from studio import chapter_visual_requests as V, chapter_global_source_scope as CG
    typed = owners[z['runtime_plan']][1]['kind'] == TYPED['runtime_plan']
    prop = typed and owners[z['rendered']][1]['kind']==TYPED_PROP['rendered']
    schema = TYPED_PROP if prop else TYPED if typed else ROLES
    need(all(owners[z[k]][1]['kind'] == v for k, v in schema.items()),
         'mixed chapter and typed story producers')
    dependencies = dict(EDGES, audio_intent=('runtime_plan',)) if typed else EDGES
    for edges, parents in ((dependencies, direct), (GUARDS, guarded)):
        for target, required in edges.items():
            seen = parents(z[target])
            need(len(seen) == len(set(seen)), 'duplicate scene dependency for ' + target)
            for key in required:
                wanted = z[key] if key in MANY else [z[key]]
                kind = (schema | MANY)[key]
                got = [i for i in seen if owners[i][1]['kind'] == kind]
                need(set(got) == set(wanted), 'foreign or missing ' + key + ' for ' + target)
    chapter = [i for i in direct(z['audio_intent']) if owners[i][1]['kind'] == CG.KIND]
    render_chapter = [i for i in guarded(z['render_request']) if owners[i][1]['kind'] == CG.KIND]
    if typed:
        need(not chapter and not render_chapter
             and Counter(owners[i][1]['kind'] for i in direct(z['audio_intent'])) ==
                 Counter([TYPED['runtime_plan'], 'audio-intent'])
             and list(direct(z['plan'])) == [z['runtime_plan']],
             'typed sound and picture must use this exact original runtime')
    else:
        need(len(chapter) == 1 and render_chapter == chapter
             and {z['plan'], z['runtime_plan']} <= set(direct(chapter[0])),
             'sound and picture must share the same chapter and ordinary local runtime')
    V.preview_sources(z['preview_accepts'], z['guide'], owners, direct)
    if prop:
        return prop_links(z, owners, direct, guarded)
    observed = direct(z['rendered'])
    candidates = [i for i in observed if owners[i][1]['kind'] == V.EVIDENCE_ROLES['candidate']]
    need(len(candidates) == 1 and [i for i in direct(candidates[0])
         if owners[i][1]['kind'] == ROLES['render_request']] == [z['render_request']],
         'observed result does not use this scene render request')
    videos = [i for i in observed if owners[i][1]['kind'] == 'video']
    need(Counter(owners[i][1].get('fps') for i in videos) == Counter(RATES),
         'missing or repeated observed delivery rate')
    for clip in videos:
        need(Counter(list(direct(clip))) == Counter([candidates[0], z['motion'], z['shot_plan']]),
             'foreign scene delivery source')
    return videos


def validate_stage(st):
    """Closed coordinator declaration for RUN.coordinator_mode."""
    selected, makes = st.get('inputs'), st.get('makes')
    need(st.get('run') == ['{py}', WORKER, MODE] and st.get('cwd', '.') == '.'
         and not st.get('diagnostic') and not st.get('guard_inputs')
         and type(selected) is list and all(type(i) is str and i for i in selected)
         and len(selected) == len(set(selected)) >= len(ROLES) + 2 + 2 * len(RATES)
         and type(makes) is list and len(makes) == 1 and type(makes[0]) is dict
         and makes[0] == declaration(makes[0].get('id')), 'invalid chapter scene completion declaration')
    return MODE


def inputs(st, stages, chosen, home):
    """RUN.load admission. No file content, a candidate receipt or a worker."""
    from studio import run as RUN
    validate_stage(st)
    by = {s['id']: s for s in stages}
    made = {i: RUN.stage_artifact_ids(s, home) for i, s in by.items()}
    owners = {}
    out = {}
    for sid, producer in by.items():
        outputs = producer.get('makes', [dict(id=i, kind=producer.get('kind', 'code'))
                                          for i in made[sid]])
        out[sid] = outputs
        for o in outputs:
            need(o['id'] not in owners, 'duplicate chapter artifact declaration')
            owners[o['id']] = (sid, o)
    need(len(by) == len(stages) and chosen == st['inputs'] == RUN.selected_inputs(st, made),
         'wrong declared chapter scene input set')
    z = _group(chosen, owners)
    need(Counter(st['needs']) == Counter(owners[i][0] for i in chosen),
         'unexpected scene producer, sibling or guard')
    _producers(chosen, owners, by, out)

    def direct(i):
        return RUN.selected_inputs(by[owners[i][0]], made)

    def guarded(i):
        return by[owners[i][0]].get('guard_inputs', [])

    clips = check_links(z, owners, direct, guarded)
    clip_mode = ('ordinary-prop-visual-video' if owners[z['rendered']][1]['kind']==TYPED_PROP['rendered']
                 else 'visual-video')
    for i in clips:
        producer = by[owners[i][0]]
        need(not producer.get('diagnostic') and RUN.coordinator_mode(producer) == clip_mode,
             'foreign local clip producer')
    return True


def _producers(chosen, owners, by, out):
    from studio import run as RUN, chapter_scene_ordinary as O, chapter_visual_requests as V
    from studio import chapter_sound_requests as audio
    from finish import native_picture_record as NP
    from world import environment_art_jobs as EJ
    modes = dict(plan=O.PLAN, layout=O.LAYOUT, stage=O.STAGE,
                 motion=RUN.SCENE_ORDINARY_MOTION_MODES[0], camera=RUN.SCENE_ORDINARY_MOTION_MODES[1],
                 background_layout=EJ.LAYOUT_MODE, rigs='canonical-skeleton', articulations='articulation-adopt')
    if any(owners[i][1]['kind'] == TYPED['runtime_plan'] for i in chosen):
        layout, stage = RUN.SCENE_ORDINARY_GEOMETRY_MODES
        modes.update(plan=RUN.SCENE_ORDINARY_PLAN_MODE, layout=layout, stage=stage)
    for i in chosen:
        sid, o = owners[i]
        key, producer = KEY[o['kind']], by[sid]
        need(producer.get('makes') == [o] and not producer.get('diagnostic')
             and producer.get('cwd', '.') == '.', 'draft or non-unique scene producer for ' + key)
        if key in ('picture', 'xsheet'):
            mode = NP.MODES[1 if key == 'picture' else 0]
            need(o == NP.declaration(mode, i, True) and producer['run'] == [
                '{py}', NP.WORKER, '--mode', mode, '--inputs', '{inputs}', '--output', '{stage}',
                '--output-id', i], 'foreign local picture worker')
        elif key == 'shot_plan':
            need(producer['run'] == ['{py}', 'finish/shot_plan.py', '--inputs', '{inputs}', '--output',
                                     '{stage}', '--output-id', i]
                 and o == dict(id=i, kind='shot-plan', path=RO.scoped(i, 'shots.json')),
                 'foreign local shot worker')
        elif key == 'sound_plan':
            need(producer['run'] == audio.sound_plan_command(producer, out),
                 'foreign local sound plan worker')
        else:
            allowed = ((TYPED_PROP['rendered'],) if o['kind']==TYPED_PROP['rendered']
                       else V.PRODUCERS.get(key, (modes.get(key, o['kind']),)))
            need(RUN.coordinator_mode(producer) in allowed, 'wrong chapter scene producer for ' + key)


def _state(m, rec, z, src, scene):
    """Use the same physical, source and timing replay as whole-chapter admission."""
    from world import chapter_global_state_admission as S
    job_id = src['source_work']['id']
    need(S.pin(rec, job_id) == src['source_work'], 'stale chapter metric work')
    jobs = [q for q in S.read(rec, job_id)['scenes'] if q['scene'] == scene['scene']]
    need(len(jobs) == 1, 'missing or duplicate metric job for scene')
    join = S.read(rec, z['state_join'])
    items = dict(join=z['state_join'], runtime=z['runtime_plan'], plan=z['plan'], stage=z['stage'],
                 motion=z['motion'], camera=z['camera'])
    for name, role in [('air', 'air-tracks'), ('tracks', 'actor-tracks'), ('prop_proof', 'prop-proof')]:
        items[name] = join['roles'][role]['id']
        need(items[name] in S.selected(rec, z['state_join']), 'missing direct state input ' + role)
    payload = {k: S.read(rec, i) for k, i in items.items()}
    payload.update({('prop' if k == 'prop_proof' else k) + '_pin': S.pin(rec, i) for k, i in items.items()})
    payload['physical_witnesses'] = S.G.physical_witnesses(m, z['motion'], rec)
    return S.local(src, scene, jobs[0], payload)


def derive(m, c, rec, selected, guards, declared):
    """Only actual current registered evidence is accepted, never an order."""
    from gateset import Ctx
    from finish import production_cels as PC, scene_ordinary_visual_scope as visual
    from finish import local_audio_scope as audio, scene_local_effects_master as master
    from motion import preview_technical as preview
    from studio import media_authority as MA, lineage, native_obligation_intent as NOI
    from studio import chapter_global_source_scope as source
    from studio import native_role_selection as NRS, scene_production_roles as SPR
    from studio import production_contract as contract
    MA.active(MODE)
    need(contract.rates_of(c.project) == list(RATES), 'all three chapter export rates required')
    ids = [i for i in selected if rec[i][1]['kind'] != 'code']
    need(all(rec[i][1]['kind'] == 'code' for i in guards)
         and all(a['draft'] is False for _, a in rec.values()), 'guard-only or draft scene artifact')
    st = source.producer(c, declared['id'], WORKER, MODE, declared)
    validate_stage(st)
    need(ids == st['inputs'], 'wrong selected current scene record inputs')
    PC.wait(m.source_ok(), 'current owner source grant required')
    PC.wait(not lineage.unproven(m, ids, c.project['stages']), 'missing or changed scene production receipt')
    PC.approved(c, m, ids)
    ds = NRS.declarations(c.project)
    owners = {i: (None, dict(a, fps=ds[i][1].get('fps') if i in ds else None))
              for i, (_, a) in rec.items()}
    z = _group(ids, owners)
    by = {s['id']: s for s in c.project['stages']}
    _producers(ids, {i: (ds[i][0]['id'], ds[i][1]) for i in ids}, by,
               {sid: s.get('makes', []) for sid, s in by.items()})
    direct = lambda i: list(SPR.semantic(m, i))
    guarded = lambda i: list(SPR.semantic(m, i, True))
    clips = check_links(z, owners, direct, guarded)
    read = lambda i: source.read(rec, i)
    pin = lambda i: source.pin(rec, i)
    audio.current_scope(m, c.root, c.project, z['audio_intent'], z['plan'])
    MA.active(MODE)
    intent, mix = read(z['audio_intent']), read(z['effects_master'])
    typed = rec[z['runtime_plan']][1]['kind'] == TYPED['runtime_plan']
    if typed:
        from studio import typed_scene_evidence
        src,scene,state = typed_scene_evidence.current(m,c,rec,z,intent,mix)
    else:
        ci = intent['chapter_scope']['id']
        src = read(ci)
        need(pin(ci) == intent['chapter_scope'] and ci in direct(z['audio_intent'])
             and ci in guarded(z['render_request']) and src['source_event'] == m.d['source']['event']
             and src['current_source_scope_verified'] is True and src['source_panel_coverage_verified'] is True,
             'wrong or unapproved current chapter scope')
        scenes = [s for s in src['scenes'] if s['plan'] == pin(z['plan']) and s['runtime'] == pin(z['runtime_plan'])]
        need(len(scenes) == 1, 'missing or ambiguous chapter plan')
        scene = scenes[0]
        need(mix['format'] == master.RULES and mix['local_audio_intent'] == pin(z['audio_intent'])
             and mix['ordinary_plan'] == scene['plan'] and mix['chapter_scope'] == pin(ci)
             and mix['source_event'] == src['source_event'] and mix['local_mix_is_effects_only'] is True
             and mix['production_release'] is False
             and all(mix[k] == intent[k] == scene[k] for k in ('scene', 'source_panels', 'global_samples', 'local_samples')),
             'changed or foreign local listening and timing record')
        state = _state(m, rec, z, src, scene)
    PC.wait(not state['local_review_debts'], 'unresolved independent local state review')
    geometry = visual.verify(c, m, rec, z['motion'], z['camera'], z['xsheet'], z['picture'], read(z['motion']))
    need(geometry and geometry['actor_binding'] == pin(z['actor_binding'])
         and geometry['plan'] == scene['plan'], 'foreign ordinary chapter geometry')
    preview.require_drawing_guard(c, m, rec, rec[z['cel_jobs']][1])
    reviews = []
    for i in sorted(z['preview_accepts']):
        review = m.verdict(i, preview.REVIEW, preview.REVIEW_RULE)
        PC.wait(review and review['verdict'] == 'PASS' and NRS.witness_default(m, i, 'preview-acceptance'),
                'missing independently signed complete-scene preview acceptance')
        # Machine witness rows identify the measured alignment. Recheck the
        # current signed reviewer event as well, including exact frame scope.
        rows = preview.acceptance_gate(Ctx(c.root, c.project, rec[i][0], m=m, id=i))
        need([(r['rule'], r['verdict']) for r in rows] ==
             [('PVT-ACCEPT-01', 'PASS'), ('PVT-ACCEPT-02', 'PASS')],
             'stale or substituted independent scene review')
        reviews.append(dict(acceptance=pin(i), event=review['event'], rate=owners[i][1]['fps']))
    obligations = NOI.derive(m, c, rec, direct(z['native_obligation_intent']), guarded(z['native_obligation_intent']))
    need(read(z['native_obligation_intent']) == obligations
         and set(scene['exports']) == set(obligations['rates']) == {str(r) for r in RATES}
         and all(obligations['rates'][r]['frames'] == b-a for r, (a, b) in scene['exports'].items()),
         'current local numerical obligations or export windows differ')
    prop = owners[z['rendered']][1]['kind']==TYPED_PROP['rendered']
    need(prop==(c.project.get('render_mode')=='ordinary-prop'), 'foreign scene renderer profile')
    for i, gate in [(z['rendered'], 'scene-rendered' if prop else 'rendered'), (z['effects_master'], 'scene-local-effects-master'),
                    (z['background_observation'], 'production-visual'), (z['cel_returns'], 'visual-art'),
                    (z['light'], 'physical-light'), *[(i, 'delivered') for i in clips]]:
        PC.wait(NRS.witness_default(m, i, gate), 'missing actual independent scene evidence for ' + gate)
    identity = (dict(authority='CURRENT_REVIEWED_TYPED_SCENE_ONLY', origin='typed-original',
                     location=state['location'],
                     **{k:src[k] for k in ('source_work','source','reading','assembly_sha256')})
                if typed else dict(authority='CURRENT_REVIEWED_CHAPTER_SCENE_ONLY',
                                   chapter_scope=pin(ci), source_panels=scene['source_panels']))
    return dict(format=RULES, source_event=src['source_event'], **identity,
                **{k: scene[k] for k in ('scene', 'canonical_location', 'source_units',
                                        'source_events', 'local_native_range', 'global_native_range',
                                        'local_samples', 'global_samples', 'exports')},
                roles={k: [pin(i) for i in sorted(v)] if k in MANY else pin(v) for k, v in z.items()},
                clips={str(owners[i][1]['fps']): pin(i) for i in clips}, independent_reviews=reviews,
                production_release=False)


def stage_metadata(m, root, project, selected, guards, output, declared, *, approved_media=False):
    need(approved_media is True, 'signed private chapter scene scope required before read')
    from studio import media_authority as MA, scene_runtime_receipts as R
    from finish import production_cel_worker as CW
    from world import precipitation_coordinator as tree
    from motion import worker as W
    MA.active(MODE)
    MA.require(m, project, MODE, declared)
    folder = CW.attempt_folder(m, output)
    live, ctx, rec = tree.selected_tree(m, root, project, selected, guards)
    record = derive(live, ctx, rec, selected, guards, declared)
    raw = W.canon(record) + b'\n'
    receipt = R.build(MODE, False, declared, raw, rec, selected, guards)

    def fresh():
        MA.active(MODE)
        current, _, now = tree.selected_tree(live, root, project, selected, guards)
        need(now == rec and current.d == live.d and current.source_ok(), 'chapter scene inputs changed')

    fresh()
    W.atomic_output(folder, {declared['path']: raw})
    path = folder / declared['path']
    try:
        fresh()
        need(path.read_bytes() == raw, 'scene completion bytes changed')
    except Exception:
        if path.is_file() and not path.is_symlink() and path.read_bytes() == raw:
            path.unlink()
        raise
    return receipt


def gate(c):
    from manifest import Manifest
    from finish import production_cels as PC
    from motion import worker as W
    from studio import media_authority as MA, lineage
    a = c.m.d['artifacts'][c.id]

    def row(v, why):
        return [dict(rule='CSCO-01', verdict=v, entity=c.id, shot='all', unit='artifact',
                     units=[c.id] if v == 'PASS' else [], missing_units=[] if v == 'PASS' else [c.id],
                     expected='current exact chapter scene departments, independent reviews and delivery clocks',
                     observed=str(why)[:300], evidence=dict(kind='measured' if v == 'PASS' else 'declared',
                         source='signed chapter scene review and independent registered replay',
                         checker=WORKER, checker_version=RULES, artifact=c.id, version=a['version'],
                         fingerprint=a['fp'], sha256=a['sha256']))]

    try:
        o = declaration(c.id)
        need(a['kind'] == KIND and a['draft'] is False, 'non-draft scene record required')
        MA.active(MODE)
        MA.require(c.m, c.project, MODE, o)
        m = Manifest(c.m.path, project=c.m.project, trust=c.m.trust)
        rec = PC.exact(m, c, c.id)
        need(rec[c.id][1] == a and rec[c.id][0] == Path(c.file).resolve(), 'stale or foreign scene file')
        st = [s for s in c.project['stages'] if s.get('makes') == [o]]
        need(len(st) == 1 and lineage.proven(m, c.id, st[0]), 'missing exact production scene receipt')
        rel = Path(a['path'])
        need(rel.parts[:2] == ('.store', st[0]['id']) and rel.parts[3:] == Path(o['path']).parts
             and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0] == m.root.resolve() / rel,
             'wrong scoped chapter scene path')
        parents = {i: item for i, item in rec.items() if i != c.id}
        d = derive(m, c, parents, PC.selected(a), PC.guarded(a), o)
        fresh = Manifest(m.path, project=m.project, trust=m.trust)
        need(c.file.read_bytes() == W.canon(d) + b'\n' and fresh.d == m.d
             and PC.exact(fresh, c, c.id) == rec, 'changed scene or independent review evidence')
        return row('PASS', 'current chapter scene independently replayed. Full-story and release checks remain.')
    except (PC.Hold, MA.Refused) as error:
        return row('NEEDS REVIEW', error)
    except (Exception, SystemExit) as error:
        return row('FAIL', error)


REGISTRY = [dict(id='CSCO-01', family='chapter-scene-completion', department='planning',
                 purpose='reject incomplete, foreign or unreviewed ordinary chapter scene records',
                 applies_to=['studio'], checker=WORKER+':gate', inputs=[*ROLES.values(), *MANY.values()],
                 unit='artifact', tolerance='exact', tolerance_source='current signed chapter source and scene',
                 severity='blocking', controls=[],
                 no_control_reason='actual independently signed chapter art, effects and private reviews required',
                 faults=['chapter_scene_record_checks:test_missing_wrong_and_guard_only',
                         'chapter_scene_record_checks:test_no_private_read'])]


def check_delivery(records, admission):
    """The current signed local reviews must cover the same shots as this mux."""
    scenes=admission['scenes']
    need(scenes and len(records)==len(scenes) and
         len({s['scene'] for s in scenes})==len(scenes),'incomplete or repeated scene records')
    columns=('scene','source_units','source_events','source_panels','global_native_range','global_samples')
    roles={'plan':'ordinary_plan','motion':'native_motion','rendered':'visual',
           'effects_master':'local_effects_master','state_join':'state_join'}
    typed = admission.get('state_admission',{}).get('kind') == 'approved-scene-global-state-admission'
    if typed:
        columns=tuple(k for k in columns if k!='source_panels')
        need(admission['source_work']['kind']=='typed-scene-local-metric-work-orders'
             and 'origin' not in admission, 'mixed full-story and chapter authority')
    for record,scene in zip(records,scenes):
        if typed:
            need(record['authority']=='CURRENT_REVIEWED_TYPED_SCENE_ONLY' and record['origin']=='typed-original'
                 and not {'chapter_scope','source_panels'}.intersection(record)
                 and 'source_panels' not in scene
                 and all(record[k]==admission[k] for k in ('source_work','source','reading','assembly_sha256')),
                 'typed scene differs from approved metric work or original reading')
        else:
            need('chapter_scope' in record and record['chapter_scope']==admission['source_work']
                 and 'origin' not in record, 'wrong chapter scene scope')
        need(record['format']==RULES and record['source_event']==admission['source_event']
             and record['production_release'] is False
             and all(record[k]==scene[k] for k in columns)
             and record['location' if typed else 'canonical_location']==scene['location']
             and all(record['roles'][k]==scene[v] for k,v in roles.items())
             and record['exports'][str(admission['rate'][0])]==scene['destination_frames'],
             'reviewed scene scope or timing differs from the global admission')


def current_delivery(m, project, admission):
    """Recheck local receipts and independent witnesses before each use."""
    from studio import media_authority as MA, lineage
    from finish import production_cels as PC
    from motion import worker as W
    from manifest import Manifest
    need(admission['source_event']==m.d['source']['event'] and m.source_ok(),
         'missing current chapter source grant')
    matching={}
    for st in project['stages']:
        if not any(o['kind']==KIND for o in st.get('makes',[])):
            continue
        validate_stage(st)
        i=st['makes'][0]['id']
        with MA.stage_scope(m,project,MODE,declaration(i)):
            MA.active(MODE)
            need(i in m.d['artifacts'] and lineage.proven(m,i,st),'unproven current scene record')
            PC.approved(None,m,[i])
            p=PC.pin(m.d['artifacts'][i])
            path=m.file(i)
            need(path.is_file() and not path.is_symlink() and path.stat().st_size<=32*1024*1024
                 and path.suffix=='.json','expected bounded scene metadata')
            raw=path.read_bytes()
            need(W.sha(raw)==p['sha256'],'stale current scene bytes')
            record=W.exact_json(raw,'current scene completion')
            need(record['scene'] not in matching,'ambiguous chapter scene completion')
            matching[record['scene']]=(p,record)
    need(set(matching)=={s['scene'] for s in admission['scenes']},'missing or extra chapter scene completion')
    ordered=[matching[s['scene']] for s in admission['scenes']]
    check_delivery([d for _,d in ordered],admission)
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'scene records changed during verification')
    return [p for p,_ in ordered]
