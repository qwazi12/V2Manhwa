"""Registered chapter declarations only, including exact local input boundaries.

The shared fixture copies the repository's inert 24-byte dimensions record
to the temporary source tree. There are no pixels, generated headers or
audio. The return envelopes model input shapes only. No signatures, grants,
worker calls, live registration, media access or actual reviews are made.
"""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'regress'), str(ROOT / 'studio'), str(ROOT)]
from motion import worker as W
from regress import chapter_department_orders as D, chapter_pipeline_requests as F
from regress.source_fixture_helpers import pin
from studio import chapter_pipeline_requests as B, department_stage_requests as DS
from studio import department_graph as DG, policy as PL, production_contract as PC


def chapter(home, multiple):
    args = (('oak', 'Mira', 'waits', ['shop', 'yard'], ['cup', 'crate']) if multiple
            else ('ash', 'Niko', 'waits', ['hall'], ['clock']))
    g, data, inputs = F.fixture(home, args)
    q, source, reading = data[:3]
    docs, reg = D.F.envelopes(q, *args[1:])
    comparison = D.RD.compare(q['text'], docs, reg, chapter_request=q)
    preview = D.DO.prepare(q['text'], comparison, D.CHAPTER, chapter=q)
    profile = preview['profile']
    profile_pin = g.raw('department-profile', digest=W.sha(D.PF.canon(profile)))
    g.p['stages'][-1]['id'] = 'src-department-profile'
    g.owners[profile_pin['id']] = 'src-department-profile'
    inputs['department_profile'] = g.doc(profile_pin, profile)
    inputs['audio_intent'] = F.intent(g, 'wordless')
    inputs['segment_model'] = g.raw('model', 'data', W.sha(W.MODEL.read_bytes()), W.MODEL)
    # Other, well-typed rig declarations must never satisfy this actor.
    for sid, mode in (('other-rig', 'canonical-skeleton'), ('other-joints', 'articulation-adopt')):
        worker, dept, outputs = DG.declaration(mode, sid, dict(output_id=sid, scoped=True))
        g.stage(sid, worker, mode, outputs[0], g.dummy(1))
        g.p['stages'][-1]['department'] = dept

    # As in chapter_pipeline_requests, this input exercises the metadata
    # boundary without invoking private source or metric approval workers.
    metric = B.M.compile_scope(*data)
    metric['actual_source_coverage_verified'] = True
    metric['scope_sha256'] = D.X.sha({k: v for k, v in metric.items() if k != 'scope_sha256'})
    work = g.stage('metric-work', B.M.WORKER, B.M.MODE, B.M.declaration('metric-work'),
                   ['source-work', 'actor', 'environment', 'prop'])
    inputs['metric_work'] = g.doc(work, metric)
    plan = D.planner.make(source, reading=reading, delivery_rates=tuple(D.RATES))
    schedule = D.CN.propose_schedule(plan, reading, q)
    plans = {s['scene']: s['plan'] for s in schedule['scenes']}

    # Obtain the review and return producer declarations from the ordinary
    # continuation itself. Only that prefix exists at the second entry.
    packets = {s: [g.raw(s + '-doc-' + str(i)) for i in range(5)] for s in plans}
    pending = B.continuation(g.p, home, dict(inputs, metric_documents=packets), g.pins)
    if pending['department_orders']:
        raise AssertionError('a pending review was counted as a registered metric return')
    prefix = [r for r in pending['requests'] if r['mode'] in B.LM.MODES]
    project = DG.extend(g.p, prefix, home)['project']
    returns = {z['scene']: z['local_metric'] for z in pending['scenes']}
    inputs['metric_returns'] = {}
    for item in metric['scenes']:
        scene = item['scene']
        proof = dict(intent=B.LM.intent(metric, item), source_plan=plans[scene])
        doc = dict(format=B.LM.AR, work=inputs['metric_work']['pin'], source_event=metric['source_event'],
                   proof=proof, production_release=False)
        inputs['metric_returns'][scene] = g.doc(pin(returns[scene], B.LM.RETURN), doc)
    return g, project, inputs, preview['scenes']


def continuation(g, project, inputs):
    return B.continuation(project, g.h, inputs, g.pins)


def replay(result):
    # Exercise the existing-stage branch too. A changed role cannot get
    # through simply because the runner has no new requests to append.
    return dict(result, requests=[], scenes=[dict(z) for z in result['scenes']])


class Tests(unittest.TestCase):
    def setup_fixture(self, multiple):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        return chapter(Path(t.name).resolve(), multiple)

    def test_registered_one_and_two_scene_selection(self):
        for multiple in (False, True):
            with self.subTest(multiple=multiple):
                g, project, inputs, scenes = self.setup_fixture(multiple)
                result = continuation(g, project, inputs)
                self.assertEqual(len(scenes), 2 if multiple else 1)
                self.assertEqual(result['department_orders'], {s['scene']: s for s in scenes})
                report = DS.registered(project, g.h, result)
                self.assertEqual(set(report['scenes']), set(result['department_orders']))
                self.assertTrue(report['holds'])
                for key in ('execution_authorized', 'media_authorized', 'production_ready', 'production_release'):
                    self.assertIs(report[key], False)
                graph = result['project']
                _, out, _, _, selected, guards = PC.project_structure(graph, PL.POLICY, DG.ROOT, g.h)
                used = set()
                for local in result['scenes']:
                    key = local['scene']
                    scene = result['department_orders'][key]
                    rows = {r['role']: r for r in scene['orders'] if r['applicable']}
                    item = report['scenes'][key]
                    self.assertEqual(item['source_plan_sha256'], scene['source_plan_sha256'])
                    bound, missing = item['declarations'], item['outstanding']
                    self.assertFalse(set(bound) & set(missing))
                    self.assertEqual(set(bound) | set(missing), set(rows))
                    self.assertIn('audio-intent', missing)
                    # The global factory audio role cannot be replaced with
                    # the chapter's effects-only local declaration.
                    self.assertEqual(bound['shots']['selected'],
                                     [local[k] for k in ('plan', 'stage', 'motion', 'audio_intent')])
                    mapping = dict(plan='plan', layout='layout', stage='stage', motion='motion',
                                   camera='camera', shots='shot_plan', exposure='xsheet',
                                   picture='picture', guides='guide')
                    mapping['actor-visibility'] = 'actor_visibility'
                    for name, field in mapping.items():
                        declaration = bound[name]
                        sid = declaration['stage']
                        self.assertNotIn(sid, used)
                        used.add(sid)
                        self.assertEqual(declaration['order_sha256'], rows[name]['order_sha256'])
                        self.assertEqual(declaration['output'], local[field])
                        self.assertEqual([o['id'] for o in out[sid]], [local[field]])
                        self.assertEqual(declaration['selected'], list(selected[sid]))
                        self.assertEqual(declaration['guards'], list(guards[sid]))
                        if name in ('camera', 'actor-visibility', 'picture', 'guides'):
                            self.assertEqual(declaration['guards'], local['articulations'])
                            self.assertEqual([i for i, (_, o) in selected[sid].items()
                                              if o['kind'] == 'skeleton'], local['rigs'])
                    for rate in D.RATES:
                        parts = [p for p in item['frame_scopes'] if p['fps'] == rate]
                        self.assertEqual([p['shot'] for p in parts], [s['id'] for s in scene['shots']])
                        self.assertEqual(parts[0]['start'], 0)
                        self.assertEqual(parts[-1]['stop'] + 1, scene['clock']['native_samples'])
                        self.assertTrue(all(p['step'] == 240 // rate for p in parts))
                resumed = continuation(g, graph, inputs)
                self.assertFalse(resumed['requests'])
                self.assertEqual(DS.registered(graph, g.h, resumed), report)

    def test_missing_or_foreign_local_evidence(self):
        g, base, inputs, _ = self.setup_fixture(True)
        result = continuation(g, base, inputs)
        graph = result['project']
        DS.registered(base, g.h, result)
        first, second = result['scenes']
        for field, substitute in [('plan', None), ('plan', second['plan']),
                                  ('local_metric', second['local_metric']),
                                  ('rigs', None), ('rigs', []), ('rigs', ['other-rig']),
                                  ('rigs', [first['motion']]),
                                  ('rigs', first['rigs'] * 2), ('articulations', []),
                                  ('articulations', ['other-joints']), ('articulations', first['rigs'])]:
            with self.subTest(field=field, substitute=substitute):
                bad = replay(result)
                if substitute is None:
                    del bad['scenes'][0][field]
                else:
                    bad['scenes'][0][field] = substitute
                with self.assertRaises(ValueError):
                    DS.registered(graph, g.h, bad)
        # Swap both references so output uniqueness and kind still hold.
        # Both scenes deliberately share the same character and rig.
        self.assertEqual(first['rigs'], second['rigs'])
        for field in ('shot_plan', 'xsheet', 'picture', 'guide'):
            with self.subTest(swapped=field):
                bad = replay(result)
                left, right = bad['scenes']
                left[field], right[field] = right[field], left[field]
                with self.assertRaises(ValueError):
                    DS.registered(graph, g.h, bad)

    def test_graph_guard_cannot_disappear_or_change_owner(self):
        g, project, inputs, _ = self.setup_fixture(False)
        result = continuation(g, project, inputs)
        DS.registered(project, g.h, result)
        z = result['scenes'][0]
        for key in ('camera', 'actor_visibility', 'picture', 'guide'):
            with self.subTest(guard=key):
                graph = deepcopy(result['project'])
                st = next(s for s in graph['stages'] if s['id'] == z[key])
                self.assertEqual(set(st['guard_inputs']), set(z['articulations']))
                st['needs'] = [n for n in st['needs'] if n not in z['articulations']]
                st['guard_inputs'] = []
                with self.assertRaises(ValueError):
                    DS.registered(graph, g.h, dict(replay(result), project=graph))
                st['needs'].append('other-joints')
                st['guard_inputs'] = ['other-joints']
                # The ordinary selector still sees a structurally valid
                # articulation guard. It belongs to a different actor.
                _, _, _, _, _, guards = PC.project_structure(graph, PL.POLICY, DG.ROOT, g.h)
                self.assertEqual(list(guards[st['id']]), ['other-joints'])
                with self.assertRaises(ValueError):
                    DS.registered(graph, g.h, dict(replay(result), project=graph))

    def test_metric_return_must_supply_exact_local_plan(self):
        g, project, inputs, _ = self.setup_fixture(True)
        returns = inputs['metric_returns']
        left, right = returns
        # Repin the altered input. The wrong plan must fail independently
        # of file digest validation or a missing input byte.
        doc = W.exact_json(returns[left]['raw'], 'local return')
        foreign = W.exact_json(returns[right]['raw'], 'other scene return')
        self.assertNotEqual(doc['proof']['source_plan'], foreign['proof']['source_plan'])
        doc['proof']['source_plan'] = foreign['proof']['source_plan']
        returns[left] = g.doc(returns[left]['pin'], doc)
        with self.assertRaises(ValueError):
            continuation(g, project, inputs)


if __name__ == '__main__':
    unittest.main()
