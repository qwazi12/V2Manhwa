"""Source metadata, scene orders and unexecuted department declarations only."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'regress'), str(ROOT / 'studio'), str(ROOT)]
from motion import worker as W
from plan import chapter_scene_native as CN, planner, readings as RD, schema as X, story
from regress import chapter_metadata_fixture as F
from regress.source_fixture_helpers import T, write_text
from series import chapter_scene_asset_source as C
from studio import chapter_department_orders as DO, department_graph as DG
from studio import department_work_roster as DW, production_contract as PC, project_factory as PF

RATES = [24, 48, 60]
TYPED = dict(source_mode='typed-text', character_mode='native-generated', render_mode='ordinary-prop',
             sound_mode='procedural', audio_mode='wordless', rates=RATES)
CHAPTER = dict(TYPED, source_mode='chapter-package')


def typed(*scenes):
    text = ' '.join(f'In a {room}, {actor} waits.' for room, actor in scenes)
    raw, reg = [], RD.new_register(text)
    for prefix in ('a', 'b'):
        rows = []
        for n, (room, actor) in enumerate(scenes, 1):
            key, unit = prefix + str(n), f'000_{n:03d}'
            rows.extend([dict(id=key+'place', type='entity', unit=unit, quote='a '+room,
                              what='place', name=room),
                         dict(id=key+'actor', type='entity', unit=unit, quote=actor,
                              what='person', name=actor),
                         dict(id=key+'wait', type='event', unit=unit, quote='waits',
                              actor=key+'actor', verb='wait', places=[['in', key+'place']])])
        record = W.canon(dict(format=RD.FORMAT, reader='reader-'+prefix, kind='person',
                              recorded_as='fixture', made_at=T, source_sha256=W.sha(text.encode()),
                              records=rows))
        RD.register(reg, record, text, T)
        raw.append(record)
    return text, RD.compare(text, raw, reg), raw, reg


class Tests(unittest.TestCase):
    def check_orders(self, result, count):
        self.assertEqual(len(result['scenes']), count)
        self.assertTrue(result['production_blocking'])
        self.assertFalse(result['execution_authorized'] or result['production_release']
                         or result['provider_authorized'])
        self.assertIn('FIXTURE_READING_NO_PRODUCTION_AUTHORITY', result['holds'])
        pr = result['profile']
        cursor = 0
        for scene in result['scenes']:
            roster = PC.requirements(pr['source_mode'], pr['audio_mode'], scene['actors'],
                                     RATES, pr['sound_mode'], pr['character_mode'], pr['render_mode'])
            self.assertEqual(cursor, scene['clock']['editorial_offset_native'])
            cursor += scene['clock']['native_samples'] - 1
            self.assertEqual(set(scene['shots'][-1]['exports']), set(map(str, RATES)))
            self.assertTrue(scene['holds'])
            prefix = scene['scene'] + ':'
            expected = {k for k, v in roster.items() if v.department != 'character-design'}
            self.assertEqual(len(scene['orders']), len(expected))
            self.assertEqual({r['role'] for r in scene['orders']}, expected)
            self.assertEqual(set(scene['character_roles']), {prefix+k for k in set(roster)-expected})
            for row in scene['orders']:
                self.assertEqual(row['id'], prefix + row['role'])
                self.assertTrue(PC.hash_ok(row['order_sha256']))
                role = roster[row['role']]
                deps = row['dependencies']
                for key, values in [('inputs', role.direct), ('ancestors', role.ancestors),
                                    ('any_direct', role.any_direct), ('any_ancestors', role.any_ancestors),
                                    ('guards', [k for k in role.guard_direct if k != DW.TURN_AUTHORITY])]:
                    self.assertEqual(deps[key], [prefix+k for k in values])
                if row['role'] in DW.TURN_ROLES | DW.SEAT_ROLES:
                    self.assertFalse(row['applicable'])

    def test_typed_one_many_and_local_change(self):
        text, c, *_ = typed(('station', 'Oren'))
        one = DO.prepare(text, c, TYPED)
        self.check_orders(one, 1)
        self.assertRaises(ValueError, DO.prepare, text, c, None)
        self.assertRaises(ValueError, DO.prepare, text, c, CHAPTER)
        self.assertRaises(ValueError, DO.prepare, text, dict(c, ungrounded=['missing']), TYPED)
        self.assertRaises(ValueError, DO.prepare, text, dict(c, source_sha256='0'*64), TYPED)
        self.assertRaises(ValueError, DO.prepare, text, c, dict(TYPED, shots=[]))
        self.assertRaises(ValueError, DO.prepare, text, c, dict(TYPED, rates=[48, 24, 60]))
        def edit(actor):
            t, comparison, *_ = typed(('greenhouse', 'Nia'), ('workshop', actor))
            return DO.prepare(t, comparison, TYPED)
        before, after = edit('Tari'), edit('Mira')
        self.check_orders(before, 2)
        self.assertNotEqual(before['orders_sha256'], after['orders_sha256'])
        self.assertRaises(ValueError, DO.prepare, text, c, before['profile'])
        def fingerprints(result, index):
            return {r['id']: r['order_sha256'] for r in result['scenes'][index]['orders']}
        self.assertEqual(fingerprints(before, 0), fingerprints(after, 0))
        self.assertNotEqual(fingerprints(before, 1), fingerprints(after, 1))

    def test_canonical_panel_scopes_and_registered_return_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Path(tmp).resolve()
            for series, who, places, props, n in [
                    ('amber', 'Tari', ['hall', 'hall'], ['box', 'pail'], 1),
                    ('maple', 'Tari', ['library', 'garden', 'library'], ['book', 'pail', 'lamp'], 3)]:
                q = F.fixture(h, series, who, 'waits', places, props)
                raw, reg = F.envelopes(q, who, 'waits', places, props)
                c = RD.compare(q['text'], raw, reg, chapter_request=q)
                result = DO.prepare(q['text'], c, CHAPTER, chapter=q)
                self.check_orders(result, n)
                self.assertEqual([p for s in result['scenes'] for p in s['panels']],
                                 q['chapter_context']['ordered_panels'])
                if n != 1:
                    continue
                source, reading = story.text_source(q['text'], 'typed story'), c['reading']
                scope = C.source_scope(q, source, reading)
                p = planner.make(source, reading=reading, delivery_rates=tuple(RATES))
                scene = CN.propose_schedule(p, reading, q)['scenes'][0]
                row, plan = scope['scenes'][0], scene['plan']
                item = dict(scene=row['scene'], source_units=row['source_units'],
                            source_panels=row['panel_ids'], source_panel_roles=row['panel_roles'],
                            canonical_location=row['source_location'], source_events=row['source_events'],
                            global_frames=scene['new_global_frames'], local_plan_sha256=plan['plan_sha256'],
                            local_native_range=[0, 10 * plan['timing']['frames']])
                work = dict(scene_scope=scope, source_event='fixture')
                metric = CN.sealed(dict(scenes=[item], source_event='fixture', request_sha256=q['request_sha256'],
                                       source_plan_sha256=p['plan_sha256'], actual_source_coverage_verified=True,
                                       production_release=False), 'scope_sha256')
                def current(plan, audio='wordless'):
                    return DO.chapter_return(work, metric, item, plan, result['profile'],
                                             dict(fps=RATES), audio)
                self.assertEqual(current(plan), result['scenes'][0])
                self.assertRaises(ValueError, current, dict(plan, plan_sha256='0'*64))
                self.assertRaises(ValueError, current, plan, 'spoken')
                item['global_frames'][1] += 2
                self.assertRaises(ValueError, current, plan)

    def test_factory_join_uses_existing_diagnostic_coordinator(self):
        text, c, raw, reg = typed(('station', 'Oren'))
        profile = PF.canon(DO.prepare(text, c, TYPED)['profile'])
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            def put(name, data):
                path = home / name
                write_text(path, data)
                return dict(path=str(path), sha256=W.sha(data))
            pair = dict(first=put('a.json', raw[0]), second=put('b.json', raw[1]),
                        register=put('pair.json', PF.canon(reg)))
            spec = PF.canon(dict(format=PF.FORMAT, name='metadata', fps=RATES, typed_scene_pipeline=True,
                                 source=dict(format='typed-text', ref=put('story.txt', text.encode())),
                                 reader_pair=pair))
            project = PF.create(spec, W.sha(spec), home)['project']
            ref = put('profile.json', profile)
            asset = {'sha256': ref['sha256'], 'is': 'explicit profile'}
            project['stages'].append(dict(id='profile', department='intake', kind='data',
                                          files=[ref['path']], assets={ref['path']: asset}))
            def proposal(graph, data):
                return DO.typed_roster_request(graph, home, 'src:profile.json', data)
            request = proposal(project, profile)
            graph = DG.extend(project, [request], home)['project']
            self.assertTrue(graph['stages'][-1]['diagnostic'])
            self.assertEqual(request['inputs'], ['typed-story-scene-join', 'src:profile.json'])
            self.assertIsNone(proposal(graph, profile))
            self.assertRaises(ValueError, proposal, project, profile + b' ')



    def test_front_door_scene_orders_and_frozen_replay(self):
        from regress import character_setup as CS
        from studio import studio_app as APP
        for scenes in (CS.A, CS.B):
            home = CS.Tests.home(self)
            spec, _ = CS.fixture(home, scenes)
            f = spec['factory']
            original = CS.load(f['typed_scene_design_profile'])
            original['production'] = dict({k:v for k,v in TYPED.items() if k not in ('rates','source_mode')},
                                          environment_mode='native-generated')
            f['typed_scene_design_profile'] = CS.ref(home, 'design.json', original)
            report, args = CS.Tests.prepare(self, home, spec)
            _, project, current = APP.prepared(*args)
            orders = CS.load(report['outputs']['department-orders.json'])
            self.assertEqual(len(orders['scenes']), len(scenes))
            self.assertEqual(current['department_orders_sha256'], report['department_orders_sha256'])
            self.assertTrue(all(row['orders'] for row in orders['scenes']))
            self.assertEqual([s['id'] for s in project['stages']].count('department-work-roster'), 1)
            self.assertTrue(project['stages'][-1]['diagnostic'])
            orders['scenes'][0]['orders'].pop()
            report['outputs']['department-orders.json'] = CS.ref(home, 'substituted.json', orders)
            report['department_orders_sha256'] = report['outputs']['department-orders.json']['sha256']
            r = CS.ref(home, 'altered.json', report)
            with self.assertRaisesRegex(ValueError, 'department work orders differ'):
                APP.prepared(*args[:2], r['path'], r['sha256'])

    def test_chapter_current_profile_only(self):
        from regress import chapter_pipeline_requests as CP
        from studio import character_orders as CO
        with tempfile.TemporaryDirectory() as t:
            g,data,inputs = CP.fixture(Path(t).resolve(), ('amber','Tari','waits',['hall'],['box']))
            scope = data[3]['scene_scope']
            profile = dict(CHAPTER, format=DW.PROFILE, source_sha256=scope['source_sha256'],
                           reading_sha256=scope['reading_sha256'], plan_scope_sha256=scope['semantic_plan_sha256'])
            root = g.raw('department-profile',digest=W.sha(PF.canon(profile)))
            g.p['stages'][-1]['id'] = 'src-department-profile'
            inputs['department_profile'] = g.doc(root,profile)
            inputs['audio_intent'] = CP.intent(g,'wordless')
            result = CP.B.continuation(g.p,g.h,inputs,g.pins)
            self.assertTrue(result['production_profile'])
            orders = CO.chapter(result['design_work'],result['production_profile'],RATES)
            self.assertTrue(orders['roles'])
            self.assertFalse(orders['can_execute'])
            g.p['stages'][-2]['id'] = 'unrelated-source'
            with self.assertRaisesRegex(ValueError, 'original factory source'):
                CP.B.continuation(g.p,g.h,inputs,g.pins)

if __name__ == '__main__':
    unittest.main()
