"""Source-only setup through the real CLI. Never manufacture an actor package.

The existing reader fixture signs only its disposable reader project. All
later records are inert test metadata. No worker, enrollment or provider runs.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import setup_design_frontier as DF, setup_standstill as ST
from regress import typed_stage_requests as T

F,PC = DF.F,DF.PC


class Tests(unittest.TestCase):
    def check_story(self,scenes):
        h,_,_,_,_,base,initial = DF.prepare(self,scenes,ST.relocate)
        products = ST.records(base,initial,h,{})
        result = T.Tests.compose(self,h,base,initial,128)
        self.assertFalse(result['limit_reached'])
        project,scope = result['project'],result['scope']
        self.assertEqual(project['stages'][:len(base['stages'])],base['stages'])
        self.assertEqual([s['id'] for s in project['stages'][len(base['stages']):]],
                         [a['stage'] for a in result['added']])
        products = ST.records(project,scope,h,products)
        self.assertEqual(T.Tests.compose(self,h,project,scope,1)['added'],[])
        observed = DF.observe(self,h,project,scope,products,result['added'])
        self.assertEqual(observed['actor_hold'],DF.MISSING)
        self.assertFalse(observed['continuation_requests'] or observed['actual_approval_verified'])
        self.assertEqual(bool(observed['auxiliary_design_roles']),scenes==F.A)
        rows = {r['role']:r for r in result['remaining']}
        if scenes==F.A:
            self.assertEqual(rows['plan']['status'],'WAIT_LOCAL_PLAN')
            self.assertEqual(len(rows['plan']['local_plans']),len(scenes))
            self.assertNotIn('local_plans',scope)
        else:
            self.assertNotIn('plan',rows)
            self.assertIn('plan',scope['bindings'])

        graph = PC.project_structure(project,DF.TM.RUN.PL.POLICY,ROOT,h)
        packet,multi = DF.request(h,project,scope,products,graph)
        self.assertEqual(multi,scenes==F.A)
        self.assertEqual(packet['inputs']['adoptions'],[])
        changed = deepcopy(products)
        source = changed[DF.SAS.SOURCE]
        source['guards'].append(source['parents'].pop())
        source['sha256'] = PC.digest({k:v for k,v in source.items() if k!='sha256'})
        with self.assertRaisesRegex(ValueError,'selected or guarded ancestry'):
            DF.request(h,project,scope,changed,graph)
        # A different failure cannot satisfy the missing-adoption control.
        for fault in ('wrong-event','stale-work','intent-as-adoption','missing-reader'):
            with self.subTest(fault=fault):
                bad = deepcopy(packet)
                if fault=='wrong-event':
                    bad['source_event'] = 'TEST_ONLY_CHANGED'
                elif fault=='stale-work':
                    bad['inputs']['source_work']['raw_utf8'] += ' '
                elif fault=='intent-as-adoption':
                    bad['inputs']['adoptions'].append(bad['inputs']['owner_intent'])
                else:
                    sid, = scope['bindings']['reader-first']
                    reader = graph[1][sid][0]['id']
                    del bad['current_pins'][reader]
                rc,out,err = DF.invoke(self,h,project,bad)
                if fault=='missing-reader':
                    self.assertEqual(rc,3,err)
                    self.assertEqual(json.loads(out)['holds'],['missing current typed prerequisite '+reader])
                else:
                    self.assertEqual(rc,2,err)
                    self.assertIn('REFUSED',err)
                    self.assertEqual(out,'')

    def test_separate_scenes(self):
        self.check_story(F.A)

    def test_one_scene(self):
        self.check_story(F.B)


if __name__=='__main__':
    unittest.main()
