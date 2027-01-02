"""Inert plan metadata and actual timeline checkers. No approval fixtures."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio')]
import obligations as OB
import policy
import registry
from manifest import Manifest
from motion import worker as W
from plan import story_scene_assembly as SA, schema as X
from regress import typed_metadata_fixture as fixture
from studio import typed_edit_coverage as E, scene_production_roles as SRS


def split(plan):
    """Editorial-only counterfixture. Never placed in an approved scene."""
    p = copy.deepcopy(plan)
    shot = p['shots'][0]
    p['shots'] = [dict(shot, id='01', start_i=0, f=[0, 24], transition='opening image'),
                  dict(shot, id='02', start_i=24, f=[24, 48], transition='cut')]
    p['timing'].update(frames=48, samples_n=49)
    p['seconds'] = 2
    return X.seal(p)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = registry.Registry()
        _, source, reading = fixture.source(0, single=True)
        cls.assembly = SA.compile(source, reading)
        scene, = cls.assembly['scenes']
        cls.plan = scene['plan']

    def test_actual_plan_windows_and_joins(self):
        original = copy.deepcopy(self.plan)
        cuts = E.roster(self.plan)
        self.assertEqual([r['window'] for r in cuts],
                         [s['window'] for s in self.assembly['global_shots']])
        self.assertEqual(cuts[0]['transition'], 'opening image')
        self.assertIsNone(cuts[0]['previous'])
        self.assertEqual(self.plan, original)
        for p in (self.plan, split(self.plan)):
            transitions = E.roster(p)
            measurements = E.measure(transitions)
            self.assertEqual(set(measurements), {'24','48','60'})
            for rate, row in measurements.items():
                self.assertEqual(list(row['shots']), [q['id'] for q in p['shots']])
                for rule in ('TL-03','TL-05'):
                    self.assertEqual(row['roster'][rule]['frames'],
                                     [0, p['timing']['frames'] * int(rate) // 24])
                    for r in transitions:
                        a,b = r['window']['exports'][rate]
                        result = row['shots'][r['shot']][rule]
                        self.assertEqual((result['verdict'], result['frames']), ('PASS', [0,b-a]))

    def test_missing_or_wrong_clock_and_edit_block(self):
        for mutate in (
            lambda p: p.update(transitions=[]),
            lambda p: p['shots'][0].update(transition='cut'),
            lambda p: p['shots'][1].pop('transition'),
            lambda p: p['shots'][1].update(transition='fade'),
            lambda p: p['shots'].reverse(),
            lambda p: p['shots'].pop(),
            lambda p: p['shots'][1].update(id='01'),
            lambda p: p['shots'][1].update(f=[22,48], start_i=22),
            lambda p: p['shots'][1].update(f=[26,48], start_i=26),
            lambda p: p['shots'][1].update(start_i=True),
            lambda p: p['shots'][1].update(sec_authored=3),
            lambda p: p['timing'].update(hz=[60,1]),
            lambda p: (p['shots'][0].update(f=[0,23]),p['shots'][1].update(f=[23,48],start_i=23)),
        ):
            p = split(self.plan)
            mutate(p)
            with self.assertRaises(ValueError):
                E.roster(X.seal(p))
        p = split(self.plan)
        p['shots'][1]['size'] = 'altered'
        with self.assertRaises(ValueError):
            E.roster(p)

    def test_missing_uncertain_failed_or_wrong_rate_checker_blocks(self):
        transitions = E.roster(split(self.plan))
        for fn in ('check_plan','check_rows'):
            original = getattr(E.TL, fn)
            for verdict in ('', 'NEEDS REVIEW', 'FAIL', 'wrong length', 'extra'):
                def attack(rows, fps):
                    out = original(rows, fps)
                    if fps != 60 or len(rows) != 1 or rows[0]['id'] != '02':
                        return out
                    if not verdict:
                        return []
                    if verdict == 'extra':
                        return out + out
                    if verdict == 'wrong length':
                        return [dict(out[0], frames=[0,24])]
                    return [dict(out[0], verdict=verdict)]
                with patch.object(E.TL, fn, attack), self.assertRaises(ValueError):
                    E.measure(transitions)

    def test_exact_reconciliation_no_film_or_panel_credit(self):
        # Exercise direct numeric checker binding, outside the authority boundary.
        p = split(self.plan)
        cuts = E.roster(p)
        self.assertEqual([(q['previous'],q['shot']) for q in cuts], [(None,'01'),('01','02')])
        self.assertEqual(cuts[1]['i'], [240,240])
        pin = dict(artifact='edit', version=1, fingerprint='d'*64, sha256=W.sha(W.canon(p)))
        info = dict(kind='plan-2', version=1, fingerprint=pin['fingerprint'], sha256=pin['sha256'])
        pack = dict(plan=p, files={'edit':info}, artifacts=dict(plan='edit'))
        before = OB.generate(pack, self.registry)
        plan = OB.generate(dict(pack, plan=dict(p, transitions=cuts)), self.registry)
        def debt(q):
            return {(o['rule'],o['kind'],o['entity'],o['role']) for o in q['obligations']}
        self.assertEqual(debt(before)-debt(plan), {(None,'transition','none:transition','plan')})
        added = debt(plan)-debt(before)
        self.assertTrue({('SEM-SEQ','transition',r['id'],'film') for r in cuts} <= added)
        self.assertTrue(any(k=='cut' and i=='01|02' for _,k,i,_ in debt(plan)))
        audit = dict(transitions=cuts)
        rows = E._findings(cuts, pin, self.registry, [], audit)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r['evidence']['audit_sha256'] == X.sha(audit) for r in rows))
        timing = {'timeline/TL-03', 'timeline/TL-05'}
        result = OB.reconcile(plan, rows, self.registry)
        checked = [o for o in result['obligations'] if o['rule'] in timing]
        self.assertEqual(len(checked), 4)
        for o in checked:
            self.assertEqual((o['judged'],o['missing']), (1,[]), o)
            self.assertEqual(o['state'], OB.REVIEW if o['gaps'] else OB.MET)
        self.assertFalse(any(o['state']==OB.MET and o['rule'] not in timing
                             for o in result['obligations']))
        failed = dict(rows[0], verdict='FAIL')
        others = E._findings(cuts, pin, self.registry, [failed], {})
        self.assertEqual(len(others), 3)
        self.assertEqual(OB.reconcile(plan, others+[failed], self.registry)['verdict'], 'FAIL')
        stale = E._findings(cuts, dict(pin, version=2), self.registry, [], {})
        self.assertFalse(OB.reconcile(plan, stale, self.registry)['counts'][OB.MET])

    def test_unsigned_record_no_local_or_global_credit(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            m = Manifest(home/'manifest.json', project='typed-edit-test')
            fixture.write_text(home/'plan.json',W.canon(self.plan))
            m.register('edit','plan-2','plan.json')
            project = dict(name=m.project, fps=[24,48,60], stages=[])
            problems, result = OB.run_problems(m, project, ROOT, policy.POLICY,
                                              inputs=['edit'], registry=self.registry)
            self.assertTrue(problems)
            self.assertIsNotNone(result, problems)
            self.assertTrue(any(o['entity']=='none:transition' for o in result['obligations']))
            self.assertFalse(any(o['state']==OB.MET for o in result['obligations']))
            selection = dict(format=SRS.RULES, scope='local-construction',
                             origin='typed-original', canonical_scenes=['local'])
            pack = dict(plan=self.plan, artifacts=dict(plan='edit'), native_role_selection=selection)
            for changes in ({}, {'scope':'whole-source'}, {'origin':'canonical-chapter-panels'},
                            {'canonical_scenes':['one','two']}):
                pack['native_role_selection'] = dict(selection, **changes)
                view, rows, audit = E.current(m, project, pack, policy.POLICY, {}, [],
                                              self.registry, ['edit'])
                self.assertIs(view, pack)
                self.assertFalse(rows)
                self.assertEqual('hold' in audit, not changes)


if __name__ == '__main__':
    unittest.main()
