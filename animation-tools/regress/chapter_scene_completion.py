"""Runner admission and numeric obligations for inert chapter declarations.

Input placeholders have no files or executable producer. RUN.load checks
the local graph. The chapter fixture exercises the runner's chapter-specific
selectors directly, since its upstream metric and runtime are placeholders.
No stage execution, media, approvals, signatures or production evidence.
"""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import chapter_state_requests as state, chapter_sound_requests as sound
from studio import department_graph as DG, native_obligation_intent as intent, run as RUN


def local_requests(count):
    project, requests, holds, lanes, role, add = state.fixture(count, props=True)
    rows = []
    for scene, (base, rigs, arts, evidence, terminal) in lanes.items():
        z = state.Q.continue_state(add, base, scene, 'normalized', 'reading', rigs, arts,
                                   evidence, terminal, lambda *v: holds.append(v), role, prop_count=1)
        z.update(rig=rigs[0], articulation=arts[0], terminal=terminal)
        for key, kind in (('intent', 'audio-intent'), ('layout', 'background-layout'),
                          ('lighting', 'environment-light-intent')):
            i = z[key] = scene + '-' + key
            project['stages'].append(dict(id=i, department='world', needs=[],
                run=['{py}', 'unavailable_state_input.py'], makes=[dict(id=i, kind=kind, path=i+'.json')]))

        def declare(key, mode, selected, guarded=False):
            z[key] = add(scene, key, mode, [z[k] for k in selected], arts if guarded else [],
                         dict(scoped=True))

        declare('shots', 'shot-plan', ['plan', 'stage', 'motion', 'intent'])
        declare('exposure', 'native-exposure-record', ['plan', 'motion', 'shots'])
        declare('picture', 'native-picture-record', ['motion', 'camera', 'exposure', 'rig'], True)
        declare('guide', RUN.NATIVE_GUIDE_NUMERICAL,
                ['stage', 'motion', 'camera', 'exposure', 'picture', 'rig'], True)
        declare('sound', 'sound-plan', ['motion', 'shots', 'wind_source', 'wind_pin',
                                        'wind_contract', 'wind_field', 'rig'], True)
        declare('light', 'environment-light-design', ['layout', 'lighting', 'world_evidence'])
        declare('obligations', RUN.NATIVE_OBLIGATION_MODE, list(intent.ROLES))
        rows.append(z)
    if holds:
        raise AssertionError(holds)
    return project, requests, rows


def digest(doc):
    return hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def expected_work(z, rates):
    """In-memory values for the existing numerical coverage checker only."""
    last = z['terminal']
    actor, shot, drawing = z['rig'], z['shots'], z['guide']
    plan = dict(format='plan-2', plan_sha256=digest(z['plan']))
    motion = dict(format='motion-3', hz=240, samples_n=last+1, skeletons={actor: {}},
                  samples=[dict(i=i) for i in range(last+1)])
    times = [dict(id=shot, i=[0, last])]
    exposure = dict(format='xsheet-2', motion=dict(sha256=digest(motion)), shots=times,
                    source_semantics=dict(source_plan_sha256=plan['plan_sha256']),
                    drawings={actor: [dict(id=drawing, i=0, until=last, shot=shot)]}, rates={})
    picture = dict(format='picture-plan-2', shots=times, motion=dict(sha256=digest(motion)),
                   actors=[actor], layers=[dict(id=z['picture'])], expected={})
    for rate in rates:
        ticks = range(0, last, 240 // rate)
        exposure['rates'][str(rate)] = dict(fps=[rate, 1], frames_n=len(ticks),
            frames=[dict(n=n, i=i, shot=shot, show={actor: drawing}) for n, i in enumerate(ticks)])
        picture['expected'][str(rate)] = [dict(n=n, i=i, shot=shot,
            parts=[dict(actor=actor, layer=z['picture'])]) for n, i in enumerate(ticks)]
    picture['xsheet'] = dict(sha256=digest(exposure))
    audio = dict(format='sound-plan-2', motion=dict(sha256=digest(motion)), seconds_exact=[last, 240],
                 sample_rate=48000, cues=[dict(id=z['sound'], i=last-1, kind='effect')], slots=[])
    docs = dict(plan=plan, motion=motion, exposure=exposure, picture=picture, sound=audio)
    pins = {k: dict(id=z[k], kind=kind, sha256=digest(docs[k])) for k, kind in intent.ROLES.items()}
    return [*(docs[k] for k in intent.ROLES), pins, rates]


class Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()

    def load(self, project):
        path = self.home / 'project.json'
        path.write_text(json.dumps(project))
        loaded, home, out = RUN.load(path, self.home / 'out')
        self.assertEqual(loaded, project)
        self.assertEqual(home, self.home)
        self.assertFalse(out.exists())
        return {st['id']: st for st in loaded['stages']}

    def test_local_runner_admission_and_expected_work_only(self):
        for count in (1, 2):
            base, requests, rows = local_requests(count)
            graph = DG.extend(base, requests, self.home)
            self.assertFalse(graph['release_authorized'] or graph['media_authorized'])
            project = graph['project']
            stages = self.load(project)
            for z in rows:
                join = stages[z['state_join']]
                self.assertEqual(RUN.coordinator_mode(join), RUN.STATE_JOIN_MODE)
                for key in ('plan', 'stage', 'motion', 'camera', 'rig', 'world_compile',
                            'actor_tracks', 'air_tracks', 'prop_proof'):
                    self.assertIn(z[key], join['inputs'])
                for key in ('picture', 'sound', 'guide', 'actor_visibility'):
                    self.assertEqual(stages[z[key]]['guard_inputs'], [z['articulation']])
                self.assertEqual(stages[z['light']]['inputs'], [z['layout'], z['lighting'], z['world_evidence']])
                args = expected_work(z, project['fps'])
                owed = intent.derive_numeric(*args)
                self.assertFalse(owed['production_release'])
                self.assertEqual(owed['authority'], 'NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT')
                ids = [p['id'] for p in owed['roles'].values()]
                self.assertEqual(intent.exact_declared(project, z['obligations'], ids),
                                 stages[z['obligations']]['makes'][0])
                self.assertEqual({r: rec['frames'] for r, rec in owed['rates'].items()},
                                 {str(r): z['terminal'] * r // 240 for r in (24, 48, 60)})
                self.assertEqual(owed['coverage']['sound'][0]['id'], z['sound'])
                self.assertEqual(owed['coverage']['exposures'][0]['actor'], z['rig'])

    def test_loader_refuses_missing_and_substituted_direct_inputs(self):
        base, requests, (a, b) = local_requests(2)
        project = DG.extend(base, requests, self.home)['project']
        self.load(project)
        for target, role in (('state_join', 'rig'), ('state_join', 'world_compile'),
                             ('state_join', 'actor_tracks'), ('state_join', 'prop_proof'),
                             ('state_join', 'air_tracks'), ('guide', 'stage'), ('guide', 'motion'),
                             ('picture', 'camera'), ('picture', 'exposure'), ('sound', 'wind_field'),
                             ('light', 'layout'), ('light', 'lighting'), ('obligations', 'picture'),
                             ('obligations', 'sound')):
            for replacement in (None, a[role]):
                with self.subTest(target=target, role=role, replacement=replacement):
                    broken = copy.deepcopy(project)
                    st = next(s for s in broken['stages'] if s['id'] == b[target])
                    # Preserve the declared dependency roster. A selected ID
                    # from an earlier scene exists, but is not a direct parent.
                    ids = st['inputs']
                    if replacement is None:
                        ids.remove(b[role])
                    else:
                        ids[ids.index(b[role])] = replacement
                    with self.assertRaisesRegex(RUN.Invalid, b[target]):
                        self.load(broken)
        for target in ('actor_visibility', 'picture', 'sound', 'guide'):
            with self.subTest(guard=target):
                broken = copy.deepcopy(project)
                st = next(s for s in broken['stages'] if s['id'] == b[target])
                st['guard_inputs'] = [a['articulation']]
                with self.assertRaisesRegex(RUN.Invalid, b[target]):
                    self.load(broken)

    def test_wrong_kinds_even_when_every_parent_is_declared(self):
        base, requests, (z,) = local_requests(1)
        DG.extend(base, requests, self.home)
        for target, role, wrong in (('shots', 'stage', 'camera'), ('exposure', 'motion', 'camera'),
                                    ('picture', 'rig', 'stage'), ('sound', 'wind_pin', 'stage'),
                                    ('light', 'layout', 'stage'), ('state_join', 'air_tracks', 'intent'),
                                    ('obligations', 'picture', 'camera')):
            with self.subTest(target=target, role=role):
                changes = copy.deepcopy(requests)
                st = next(q for q in changes if q['id'] == z[target])
                for key in ('needs', 'inputs'):
                    st[key][st[key].index(z[role])] = z[wrong]
                with self.assertRaises(ValueError):
                    DG.extend(base, changes, self.home)

    def test_foreign_numeric_work_and_missing_layers_or_frames(self):
        base, _, (a, b) = local_requests(2)
        first, second = (expected_work(z, base['fps']) for z in (a, b))
        for i, role in enumerate(intent.ROLES):
            with self.subTest(replace=role):
                broken = copy.deepcopy(second)
                broken[i], broken[-2][role] = first[i], first[-2][role]
                with self.assertRaises(ValueError):
                    intent.derive_numeric(*broken)
        for rate in ('24', '48', '60'):
            for fault in ('exposure', 'actor', 'layer', 'frame'):
                with self.subTest(rate=rate, fault=fault):
                    args = copy.deepcopy(second)
                    source = args[2]['rates'][rate]['frames'][0]['show']
                    picture = args[3]['expected'][rate]
                    if fault == 'exposure':
                        source[b['rig']] = a['guide']
                    elif fault == 'actor':
                        source.clear()
                    elif fault == 'layer':
                        picture[0]['parts'][0]['layer'] = a['picture']
                    else:
                        picture.pop()
                    with self.assertRaises(ValueError):
                        intent.derive_numeric(*args)

    def test_chapter_selectors_require_every_state_join_and_effects_master(self):
        for count in (1, 2):
            f = sound.Fixture(self.home, count)
            sid = f.add('global', 'state', RUN.CHAPTER_GLOBAL_STATE_MODE,
                        [f.scope, *(z['state_join'] for z in f.rows)])
            graph = f.graph()
            self.assertFalse(f.holds)
            self.assertFalse(graph['release_authorized'] or graph['media_authorized'])
            stages = f.project['stages']
            source = f.by[f.scope]
            self.assertTrue(RUN.chapter_global_source_inputs(source, stages, source['inputs']))
            checks = ((sid, 'state_join', 'plan', RUN.chapter_global_state_inputs, ()),
                      (f.global_roles['audio_admission'], 'effects_master', 'audio_intent',
                       RUN.global_audio_admission_inputs, (self.home,)))
            for stage_id, role, parent, check, extra in checks:
                with self.subTest(count=count, role=role):
                    st = f.by[stage_id]
                    self.assertTrue(check(st, stages, st['inputs'], *extra))
                    missing = copy.deepcopy(st)
                    for key in ('needs', 'inputs'):
                        missing[key].remove(f.rows[-1][role])
                    with self.assertRaises(ValueError):
                        check(missing, stages, missing['inputs'], *extra)
                    if count == 2:
                        # Both needs and selected IDs are internally consistent.
                        # Only the chapter's full roster exposes this substitution.
                        a, b = f.rows
                        changed = copy.deepcopy(stages)
                        target = next(s for s in changed if s['id'] == b[role])
                        for key in ('needs', 'inputs'):
                            target[key][target[key].index(b[parent])] = a[parent]
                        with self.assertRaisesRegex(ValueError, 'missing/duplicate'):
                            check(st, changed, st['inputs'], *extra)


if __name__ == '__main__':
    unittest.main(verbosity=2)
