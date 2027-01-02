"""Chapter sound declarations for the ordinary department graph.

The caller binds source, reader, narrator and same-scene roles to current
declarations. No effects are made here. The private workers still require
source replay, signed media authority and independent listening.
"""
from collections import Counter
from pathlib import PurePosixPath

from finish import (sound_coordinator as SC, procedural_sound_source as PS,
                    local_audio_scope as LA, scene_local_effects_master as LM,
                    scene_global_audio_production as A, scene_global_audio_mix as MIX)
from narration import chapter_scene_narration_record as N
from studio import role_output as RO

WIND = ('wind_source', 'wind_pin', 'wind_contract', 'wind_field')
PLAN = ('motion', 'shot_plan', *WIND)
EFFECTS = next(p for p in SC.STEMS if PurePosixPath(p).stem == 'effects')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def distinct(ids):
    for i in ids:
        RO.scoped(i, 'metadata.json')
    need(len(set(ids)) == len(ids), 'aliased exact chapter sound roles')


def given(i, kind):
    need(isinstance(i, str) and i.startswith(kind + ':'), 'expected original given ' + kind)
    distinct([i.split(':', 1)[1]])


def sound_plan_declaration(params):
    need(set(params) == {'output_id', 'scoped'} and params['scoped'] is True,
         'exact scoped native sound plan output required')
    i = params['output_id']
    # The existing build CLI writes a file directly in its attempt folder.
    # A flat artifact-specific basename avoids relying on absent subfolders.
    path = RO.scoped(i, 'soundplan.json').replace('/', '-')
    return 'finish/soundplan.py', 'sound', [dict(id=i, kind='sound-plan', path=path)]


def sound_plan_command(st, out):
    """Build the existing closed CLI from declared dependencies only."""
    worker, _, makes = sound_plan_declaration(dict(output_id=st['makes'][0]['id'], scoped=True))
    need(st['makes'] == makes, 'foreign chapter sound plan output')
    rows = {o['id']: o for dep in st['needs'] for o in out[dep]}
    ids, guards = st['inputs'], st['guard_inputs']
    need(len(rows) == len(ids) + len(guards) and set(rows) == set(ids + guards),
         'incomplete direct sound plan scope')
    kinds = [rows[i]['kind'] for i in ids]
    need(guards and all(rows[i]['kind'] == 'articulation' for i in guards)
         and kinds == ['motion', 'shot-plan', *(k.replace('_', '-') for k in WIND),
                       *(['skeleton'] * len(guards))], 'exact movement, shots, wind, rigs and articulation guards required')
    def path(i):
        p = rows[i]['path']
        q = PurePosixPath(p)
        need(not rows[i].get('source') and q.parts and not q.is_absolute() and str(q) == p
             and not any(x.startswith('.') for x in q.parts) and not set('{}\\\x00').intersection(p),
             'sound plan requires a registered native worker output')
        return '{out}/' + p
    # wind-field is a real selected prerequisite, independently replayed by
    # the coordinator. The CLI derives it from raw wind, pin and contract.
    return ['{py}', worker, 'build', path(ids[0]), path(ids[1]), '{stage}/' + makes[0]['path'],
            *(path(i) for i in ids[2:5]), *(path(i) for i in ids[6:])]


def _package(outputs):
    need(len(outputs) == len(SC.STEMS), 'incomplete local sound output package')
    mapping = {p: o['id'] for p, o in zip(SC.STEMS, outputs)}
    distinct(list(mapping.values()))
    need(SC.stem_declarations(mapping, scoped=True) == outputs, 'split or reordered local sound outputs')
    return mapping


def register_stems(sid, ids, guard_ids, params, deps, project, home, root,
                   requests, owners, out, selected, guards):
    """The chapter entry always requires the chapter runtime and local intent."""
    return _register_stems(LA.CHAPTER_KIND, sid, ids, guard_ids, params, deps, project, home, root,
                           requests, owners, out, selected, guards)


def _register_stems(local, sid, ids, guard_ids, params, deps, project, home, root,
                    requests, owners, out, selected, guards):
    """Five outputs from one real request, with exact continuation replay."""
    from studio import department_graph as DG
    need(params == {'scoped': True} and params['scoped'] is True, 'exact scoped stems only')
    distinct([*ids, *guard_ids])
    need(local in LA.KINDS, 'exact local intent family required')
    kinds = [k if k != 'audio-intent' else local for k in SC.BASE.values()]
    expected = Counter([*kinds, *PS.EXTRA, LA.runtime_kind(local), *(k.replace('_', '-') for k in WIND),
                        *(['skeleton'] * len(guard_ids))])
    need(guard_ids and all(owners[i][1]['kind'] == 'articulation' for i in guard_ids)
         and Counter(owners[i][1]['kind'] for i in ids) == expected, 'foreign chapter stem role or rig guard')
    previous = []
    for ix, st in enumerate(project['stages']):
        key = st['id']
        if (st.get('run') == ['{py}', SC.COMMAND, 'sound-stems'] and set(selected[key]) == set(ids)
                and set(guards[key]) == set(guard_ids) and set(st['needs']) == set(deps)):
            previous.append((ix, st))
    need(len(previous) <= 1, 'ambiguous repeated chapter sound job')
    if previous:
        ix, st = previous[0]
        mapping = _package(st['makes'])
        q = dict(id=st['id'], mode='sound-stems', needs=st['needs'], inputs=list(ids),
                 params=dict(output_ids=mapping, scoped=True))
        prefix = dict(project, stages=project['stages'][:ix])
        expected_stage = DG.extend(prefix, [q], home, root=root)['project']['stages'][-1]
        need(st == expected_stage and (sid == st['id'] or sid not in out and sid not in owners),
             'existing sound stage differs or shadows another role')
        return mapping
    mapping = {p: sid + '-' + str(n) for n, p in enumerate(SC.STEMS)}
    need(not ({sid, *mapping.values()} & (set(out) | set(owners))), 'chapter sound output collision')
    params = dict(output_ids=mapping, scoped=True)
    _, _, makes = DG.declaration('sound-stems', sid, params)
    need(_package(makes) == mapping, 'unexpected scoped sound declaration')
    requests.append(dict(id=sid, mode='sound-stems', needs=list(deps), inputs=list(ids), params=params))
    out[sid] = makes
    for o in makes:
        owners[o['id']] = (sid, o)
    return mapping


def pcm_guard_shape(st):
    """Structural check only. pcm_siblings verifies each actual producer."""
    ids, guards = st.get('inputs'), st.get('guard_inputs')
    if (st.get('run') != ['{py}', MIX.WORKER, MIX.PCM] or type(ids) is not list or type(guards) is not list
            or not ids or not guards or not all(isinstance(i, str) and i for i in ids + guards)):
        return False
    voices = [i for i in ids if i.startswith(N.AUDIO + ':')]
    return (voices in ([], [ids[-1]]) and len(set(ids + guards)) == len(ids) + len(guards)
            and len(guards) == (len(ids) - 1 - len(voices)) * (len(SC.STEMS) - 1))


def pcm_receipt_siblings(selected, guards, artifacts):
    """Verify registered package paths and common lineage without file I/O.

    Runtime receipt rosters are sorted pins. They cannot use graph position
    or the producer declaration alone to infer a particular generation.
    """
    effects = {p['id'] for p in selected if p['kind'] == SC.STEMS[EFFECTS]}
    extra = {p['id'] for p in guards if p['kind'] != 'code'}
    need(effects and not effects & extra and len(extra) == (len(SC.STEMS) - 1) * len(effects),
         'exact number of guarded local sound siblings required')
    by_name = {PurePosixPath(p).name: p for p in SC.STEMS}
    groups = {}
    for i in effects | extra:
        a = artifacts[i]
        path = PurePosixPath(a['path'])
        need(path.as_posix() == a['path'] and len(path.parts) == 6 and path.parts[0] == '.store'
             and '..' not in path.parts and path.name in by_name, 'invalid stored sound sibling path')
        group = groups.setdefault(path.parts[:3], {})
        p = by_name[path.name]
        need(p not in group and (p == EFFECTS) == (i in effects), 'duplicate or wrong guarded sound stem')
        group[p] = i
    for generation, mapping in groups.items():
        outputs = SC.stem_declarations(mapping, scoped=True)
        ref = artifacts[mapping[EFFECTS]]
        need(ref['parents'], 'missing real local sound generation parents')
        for o in outputs:
            a = artifacts[o['id']]
            need(a['path'] == str(PurePosixPath(*generation, o['path'])) and a['kind'] == o['kind']
                 and a['parents'] == ref['parents'] and a.get('guard_parents', []) == ref.get('guard_parents', []),
                 'foreign package generation, path, kind or sound sibling parents')
    return True


def pcm_siblings(stages, selected, guards):
    """Only the four unselected, co-produced siblings of each effects input.

    No guard may substitute for a selected source. Admission and master replay
    still verify exact current pins, cuts, scene order and original voice.
    """
    stages = list(stages)
    ids, extra = set(selected), set(guards)
    need(extra and len(ids) == len(selected) and len(extra) == len(guards) and not ids & extra,
         'invalid global sound selected and guarded roster')
    want = set()
    packages = {}
    admissions = []
    for st in stages:
        outputs = st.get('makes', [])
        chosen = [o for o in outputs if o['id'] in ids]
        if not chosen:
            continue
        if any(o['kind'] == A.KIND for o in chosen):
            need(st.get('run') == ['{py}', A.WORKER, A.MODE] and not st.get('diagnostic')
                 and outputs == [A.declaration(chosen[0]['id'])], 'foreign chapter audio admission')
            admissions.append(st)
            continue
        SC.declaration('sound-stems', {'stages': [st]}, outputs)
        package = _package(outputs)
        i = package[EFFECTS]
        need([o['id'] for o in chosen] == [i] and i not in packages, 'global sound requires each exact effects stem')
        packages[i] = set(package.values())
        want.update(set(package.values()) - {i})
    effects = set(packages)
    need(len(admissions) == 1 and effects and extra == want and len(want) == len(effects) * (len(SC.STEMS) - 1),
         'incomplete or unrelated global sound sibling guards')
    aid = admissions[0]['makes'][0]['id']
    original = ids - effects - {aid}
    need(len(original) <= 1, 'foreign whole chapter sound source')
    for i in original:
        given(i, N.AUDIO)
    admitted = admissions[0]['inputs']
    masters = {o['id']: st for st in stages if st.get('run') == ['{py}', LM.WORKER, LM.MODE]
               for o in st['makes'] if o['id'] in admitted}
    ordered = []
    for mid in admitted:
        if mid not in masters:
            continue
        st = masters[mid]
        package = set(st['inputs']) & (effects | extra)
        hit = effects & package
        need(not st.get('diagnostic') and st['makes'] == [LM.declaration(mid)] and len(hit) == 1
             and package == packages[next(iter(hit))], 'effects missing from exact local master in admission')
        ordered.extend(hit)
    need(len(ordered) == len(effects) and set(ordered) == effects, 'wrong chapter local effects count')
    if isinstance(selected, (list, tuple)):
        need(list(selected) == [aid, *ordered, *original], 'wrong admitted chapter effects order')
    return True


def result(roles=None, holds=()):
    return dict(roles=roles or {}, holds=list(holds), can_execute=False, production_release=False)


def extend_local_requests(add, scene, source_id, reading_id, local):
    need(callable(add) and type(local) is dict and local.get('scene') == scene,
         'exact canonical scene sound scope required')
    required = ('runtime_plan', 'plan', 'stage', 'audio_intent', *PLAN)
    rigs, arts = local.get('rigs', []), local.get('articulations', [])
    need(type(rigs) is list and type(arts) is list, 'exact rig and articulation lists required')
    inputs = [source_id, reading_id, *(local[k] for k in required if local.get(k)), *rigs, *arts]
    distinct([scene])
    distinct(inputs)
    missing = [k for k in required if not local.get(k)]
    if not rigs or len(rigs) != len(arts):
        missing += ['paired rigs and articulations']
    if missing:
        return result(holds=['missing exact scene sound inputs: ' + ', '.join(missing)])
    plan_inputs = [*(local[k] for k in PLAN), *rigs]
    plan = add(scene, 'sound-plan', 'sound-plan', plan_inputs, arts, dict(scoped=True))
    distinct([*inputs, plan])
    base = [local['motion'], local['shot_plan'], plan, local['audio_intent']]
    ids = [source_id, reading_id, local['runtime_plan'], local['plan'], local['stage'], *base, *plan_inputs[2:]]
    package = add(scene, 'sound-stems', 'sound-stems', ids, arts, dict(scoped=True))
    need(type(package) is dict and set(package) == set(SC.STEMS), 'missing exact scene sound package')
    distinct([*inputs, plan, *package.values()])
    master = add(scene, 'effects-master', LM.MODE, [*base, *(package[p] for p in SC.STEMS)])
    distinct([*inputs, plan, *package.values(), master])
    return result(dict(sound_plan=plan, sound_stems=package, effects_master=master))


def extend_global_requests(add, chapter_scope_id, intent_id, locals, *, expected_scenes,
                           spoken, narrator=None, narration_audio=None):
    return _global_requests(add, [chapter_scope_id], intent_id, locals, expected_scenes=expected_scenes,
                            spoken=spoken, narrator=narrator, narration_audio=narration_audio)


def _global_requests(add, source_ids, intent_id, locals, *, expected_scenes,
                     spoken, narrator=None, narration_audio=None):
    need(callable(add) and type(spoken) is bool and type(expected_scenes) is list and expected_scenes
         and type(locals) is list and all(type(z) is dict for z in locals), 'exact chapter sound roster required')
    distinct(expected_scenes)
    given(intent_id, 'audio-intent')
    if spoken and (not narrator or not narration_audio):
        return result(holds=['reviewed current chapter narrator timing and exact original audio required'])
    if spoken:
        given(narration_audio, N.AUDIO)
    else:
        need(narrator is None and narration_audio is None, 'wordless chapter cannot select narrator evidence')
    if [z.get('scene') for z in locals] != expected_scenes:
        return result(holds=['all canonical chapter scenes required once in source order before global sound'])
    admission = list(source_ids)
    effects, guards, missing = [], [], []
    for z in locals:
        package = z.get('sound_stems')
        if not package or not z.get('effects_master') or not z.get('audio_intent'):
            missing.append(z['scene'])
            continue
        need(type(package) is dict and set(package) == set(SC.STEMS), 'incomplete local stem roster')
        admission.extend([z['audio_intent'], z['effects_master']])
        effects.append(package[EFFECTS])
        guards.extend(package[p] for p in SC.STEMS if p != EFFECTS)
    if missing:
        return result(holds=['complete local effects packages and independent listening required for ' + ', '.join(missing)])
    if spoken:
        admission.append(narrator)
    current = [*admission, *effects, *guards]
    distinct(current)
    aid = add('global', 'audio-admission', A.MODE, [*admission, intent_id])
    distinct([*current, aid])
    pcm = add('global', 'audio-pcm', MIX.PCM, [aid, *effects, *([narration_audio] if spoken else [])], guards)
    distinct([*current, aid, pcm])
    master = add('global', 'audio-master', MIX.MASTER, [aid, pcm])
    distinct([*current, aid, pcm, master])
    return result(dict(audio_admission=aid, audio_pcm=pcm, audio_master=master))
