"""Single-scene source declarations in the ordinary static contract audit.

The fixture supplies inert catalog, pose and layout metadata only. All
remaining unclassified production work must still block the inventory.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_full_scene_scope as F
from studio import typed_inventory_projection as I

PC,TD,SAS,SI = I.PC,I.TD,I.SAS,I.SI


class Tests(unittest.TestCase):
    def test_distinct_authority_work_and_dispatch(self):
        home,p,s,_,_ = F.fixture(self)
        graph = F.R.graph_for(p,home)
        prior = deepcopy(s)
        requirements = PC.requirements(**{k:s[k] for k in (
            'cast','rates','character_mode','render_mode','environment_mode',
            'sound_mode','audio_mode','source_mode')})
        expected = {SAS.SOURCE:[SAS.SOURCE],SAS.WORK:[SAS.WORK],SI.MODE:[SI.MODE],
                    I.DISPATCH:[TD.DISPATCH],TD.JOB:[TD.JOB]}
        rules,audit = I.project(p,s,home,graph,requirements)
        self.assertEqual(s,prior)
        self.assertEqual(rules.keys()-requirements.keys(),expected.keys())
        self.assertTrue(all(rules[k]==v for k,v in requirements.items()))
        self.assertEqual(audit['bindings'],{**prior['bindings'],**expected})
        stages = {v[0] for v in expected.values()}
        self.assertEqual(audit['auxiliary'],[i for i in s['auxiliary'] if i not in stages])
        original, = audit['bindings'][TD.OA.KIND]
        self.assertNotEqual(original,SI.MODE)
        self.assertEqual(rules[SI.MODE].kinds,rules[TD.OA.KIND].kinds)
        self.assertNotEqual(rules[SI.MODE].direct,rules[TD.OA.KIND].direct)

        # Exercise examine with the unmodified continuation scope, never
        # accept a caller-provided projection as authority for its own audit.
        from gateset import ROUTES
        report = PC.examine(PC.canon(p),PC.canon(s),PC.digest(s),
            policy=F.R.RUN.PL.POLICY,routes=ROUTES,root=ROOT,home=home)
        rows = {x['role']:x for x in report['bound_rows'] if x['role'] in expected}
        self.assertEqual({k:[v['stage']] for k,v in rows.items()},expected)
        self.assertEqual(rows[TD.JOB]['selected_inputs'],graph[0][TD.JOB]['inputs'])
        self.assertFalse(any(f['role'] in expected for f in report['structural_faults']))
        self.assertFalse(report['shape_complete'] or report['production_ready'])
        self.assertIsNone(report['contract'])
        row, = s[I.TP.FIELD]
        metric, = [sid for sid,outputs in graph[1].items()
                   if any(o['id']==row['metric_work'] for o in outputs)]
        self.assertIn(metric,audit['auxiliary'])
        faults = report['structural_faults']
        self.assertTrue(any(f['code']=='AUXILIARY_BYPASS' and f['stage']==metric for f in faults))
        self.assertTrue(any(f['code']=='MISSING_ROLE' and f['role']=='design-art-jobs@'+s['cast'][0]
                            for f in faults))

        for key,(stage,) in expected.items():
            with self.subTest(omitted=key),self.assertRaises(ValueError):
                missing = dict(s,auxiliary=[i for i in s['auxiliary'] if i!=stage])
                I.project(p,missing,home,graph,requirements)
        with self.assertRaises(ValueError):
            I.project(p,audit,home,graph,requirements)
        wrong = deepcopy(p)
        job, = [st for st in wrong['stages'] if st['id']==TD.JOB]
        # The factory intent has exactly the same kind. Re-pin both the
        # selected output and its producer so a shape-only check would pass.
        job['needs'][1] = original
        job['inputs'][1] = graph[1][original][0]['id']
        with self.assertRaises(ValueError):
            I.project(wrong,dict(s,project_sha256=PC.digest(wrong)),home,
                      F.R.graph_for(wrong,home),requirements)


if __name__=='__main__':
    unittest.main(verbosity=2)
