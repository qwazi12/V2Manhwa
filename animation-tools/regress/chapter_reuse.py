"""Static chapter declaration reuse and documentary evidence. No worker execution."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import chapter_registered_continuation as adapter
from studio import chapter_pipeline_requests as planner
from studio import chapter_state_requests as state
from regress.chapter_visual_requests import Fixture as VisualFixture


def pin(name, kind, raw=None):
    digest = planner.W.sha(raw if raw is not None else name.encode())
    return dict(id=name, kind=kind, version=1, fp=digest, sha256=digest)


def design_project(home):
    """Only source role stubs are inert. The planner builds real DG requests."""
    project = dict(name='chapter', fps=[24, 48, 60], stages=[])
    stages, pins = project['stages'], {}
    for kind in planner.DD.TOOL:
        path = str(home / (kind + '.json'))
        digest = planner.W.sha(kind.encode())
        stage = dict(id='given-' + kind, kind=kind, department='intake',
                     files=[path], assets={path: dict(sha256=digest)})
        stages.append(stage)
        name = planner.RUN.stage_artifact_ids(stage, home)[0]
        pins[name] = pin(name, kind, kind.encode())
    refs = {}
    for name, kind in (('normalized', 'story-source'), ('reading', 'story-reading'),
                       ('chapter_record', 'chapter-source-record'), ('research', 'series-research'),
                       ('source', 'data'), ('source_authority', planner.C.SOURCE)):
        artifact = name.replace('_', '-')
        refs[name] = pins[artifact] = pin(artifact, kind)
        stages.append(dict(id=artifact, department='intake', run=['{py}', 'plan/schema.py'],
                           makes=[dict(id=artifact, kind=kind, path=artifact + '.json')]))
    subject = dict(subject=dict(kind='character', canonical_entity='actor'), registry={},
                   source_panels=[dict(panel='a')], scene_uses=[dict(panels=['a'])],
                   identity_coverage=dict(unresolved=False), source_state_facts=[],
                   source_state_candidate=dict(state='base'),
                   requirements=dict(views=['front'], expressions=[], hand_views=[],
                                     foot_views=[], unresolved_expression_roles=[]),
                   holds=['CURRENT_PANEL_BY_PANEL_WARDROBE_HAIR_PALETTE_REVIEW_REQUIRED'])
    scope = dict(series_id='series', chapter=1, edition='ed', variant='v',
                 subjects=[subject], scenes=[dict(scene='here')],
                 manifest_sha256='a'*64, registry_sha256='b'*64,
                 context_sha256='c'*64, as_of_sha256='d'*64)
    work = dict(**refs, format=planner.C.WORK_RULE, jobs=planner.C.jobs(scope),
                scene_scope=scope, source_event='event', production_release=False,
                provider_authorized=False)
    raw = planner.W.canon(work)
    pins['work'] = pin('work', planner.C.WORK, raw)
    stages.append(dict(id='work', department='character-design',
                       needs=['source-authority'], inputs=['source-authority'],
                       run=['{py}', planner.C.WORKER, planner.C.WORK],
                       makes=[planner.C.declaration(planner.C.WORK, 'work')]))
    return project, dict(source_work=dict(pin=pins['work'], raw=raw)), pins


class Tests(unittest.TestCase):
    def visual_graph(self):
        fixture = VisualFixture()
        self.assertFalse(fixture.declare(*fixture.scene('here'))['holds'])
        project = fixture.graph()['project']
        return project, fixture.requests

    def resume(self, project, home, request):
        # Exercise the planner's actual match and reconstruction under a new ID.
        _, _, _, _, selected, guards = planner.PC.project_structure(
            project, planner.PL.POLICY, ROOT, home)
        lookup = planner._reuse_lookup(project, home, ROOT, selected, guards)
        q = dict(request, id='resume', params=dict(request['params'], output_id='resume'))
        worker, _, outputs = planner.DG.declaration(q['mode'], q['id'], q['params'])
        return lookup(q, worker, outputs[0], ())

    def test_exposure_reuses_implicit_inputs_only_if_exact(self):
        project, requests = self.visual_graph()
        q = next(r for r in requests if r['mode'] == 'native-exposure-record')
        exposure = next(s for s in project['stages'] if s['id'] == q['id'])
        self.assertNotIn('inputs', exposure)
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            self.assertEqual(self.resume(project, home, q), exposure)
            exposure['retries'] = 1
            with self.assertRaisesRegex(ValueError, 'stage differs'):
                self.resume(project, home, q)

    def test_video_reuses_same_rate_only_and_rejects_duplicates(self):
        project, requests = self.visual_graph()
        clips = [r for r in requests if r['mode'] == 'visual-video']
        self.assertEqual([r['params']['fps'] for r in clips], [24, 48, 60])
        self.assertEqual(len({tuple(r['inputs']) for r in clips}), 1)
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            for q in clips:
                self.assertEqual(self.resume(project, home, q)['id'], q['id'])
            last = next(i for i, s in enumerate(project['stages']) if s['id'] == clips[-1]['id'])
            partial = dict(project, stages=project['stages'][:last])
            self.assertIsNone(self.resume(partial, home, clips[-1]))
            duplicate = dict(clips[0], id='repeat', params=dict(clips[0]['params'], output_id='repeat'))
            repeated = planner.DG.extend(project, [duplicate], home)['project']
            with self.assertRaisesRegex(ValueError, 'ambiguous repeated'):
                self.resume(repeated, home, clips[0])

    def test_untagged_roots_are_not_packets(self):
        roots = {'locator': {'paths': []}, 'signed': {'subject': {'format': 'nested'}},
                 'geometry': {'format': adapter.E.GEOMETRY},
                 'metric': {'format': adapter.LM.PACKET}}
        for name in ('geometry', 'metric'):
            self.assertEqual(list(adapter.documents(roots, roots[name]['format'])),
                             [(name, roots[name])])
        self.assertFalse(list(adapter.documents(roots, adapter.E.APPEARANCE)))
        self.assertIn('signed', roots)
        roots['second'] = dict(roots['metric'])
        self.assertEqual(len(list(adapter.documents(roots, adapter.LM.PACKET))), 2)

    def test_design_request_reused_only_if_exact_and_unique(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            project, inputs, pins = design_project(home)
            first = planner.continuation(project, home, inputs, pins)
            self.assertEqual([q['mode'] for q in first['requests']], [planner.DD.REQUEST])
            self.assertEqual(first['design_work'][0]['required_roles'], ['turnaround:front'])
            self.assertTrue(first['holds'])
            self.assertFalse(first['can_execute'] or first['production_release'])
            self.assertEqual(planner.continuation(first['project'], home, inputs, pins)['requests'], [])
            older = dict(first['requests'][0], id='prior', params=dict(output_id='prior-work'))
            prior = planner.DG.extend(project, [older], home)['project']
            result = planner.continuation(prior, home, inputs, pins)
            self.assertEqual(result['requests'], [])
            self.assertEqual(result['global_roles']['design_request'], 'prior-work')
            duplicate = planner.DG.extend(first['project'], [older], home)['project']
            with self.assertRaisesRegex(ValueError, 'ambiguous repeated'):
                planner.continuation(duplicate, home, inputs, pins)
            changed = copy.deepcopy(prior)
            changed['stages'][-1]['retries'] = 1
            with self.assertRaisesRegex(ValueError, 'stage differs'):
                planner.continuation(changed, home, inputs, pins)
            missing = {i:p for i,p in pins.items() if p['kind'] != planner.DD.TOOL[0]}
            blocked = planner.continuation(project, home, inputs, missing)
            self.assertEqual(blocked['requests'], [])
            self.assertIn('design-tools', [h['scope'] for h in blocked['holds']])

    def plan_state(self, overrides):
        roots = {name:pin(name, 'data') for name in state.SINGLE}
        support = [pin('sheet', 'character-sheet'), pin('catalog', 'asset-catalog'), pin('raw', 'data')]
        current = {p['id']:p for p in [*roots.values(), *support]}
        evidence = dict(roots, world_directive_support=support, wind_support=support)
        evidence.update(overrides)
        requests = {}
        def role(p, kind, source=False):
            planner.SP.exact_pin(current, p)
            self.assertEqual(p['kind'], kind)
            self.assertEqual(source, kind == 'data')
            return p['id']
        def add(scene, name, mode, ids, guards, params):
            requests[name] = ids
            return name
        scene = dict(scene='here', plan='plan', stage='stage', motion='motion', camera='camera')
        holds = []
        row = state.continue_state(add, scene, 'here', 'story', 'reading', ['rig'], ['art'],
                                   evidence, 240, lambda _, msg:holds.append(msg), role, prop_count=0)
        self.assertNotIn('state_join', row)
        self.assertTrue(any('air_material_references' in h for h in holds))
        return requests

    def test_world_design_facts_are_selected_but_do_not_prove_air(self):
        requests = self.plan_state({})
        for name in ('world-evidence', 'wind-evidence'):
            self.assertEqual(requests[name][-3:], ['sheet', 'catalog', 'raw'])

    def test_wrong_duplicate_and_stale_support_rejected(self):
        sheet = pin('sheet', 'character-sheet')
        for evidence in (dict(air_material_references=[sheet]), dict(prop_measurements=[sheet]),
                         dict(wind_support=[pin('actor', 'skeleton')]),
                         dict(world_directive_support=[sheet, sheet]),
                         dict(wind_support=[dict(sheet, version=2)])):
            with self.subTest(evidence=evidence), self.assertRaises(ValueError):
                self.plan_state(evidence)


if __name__ == '__main__':
    unittest.main(verbosity=2)
