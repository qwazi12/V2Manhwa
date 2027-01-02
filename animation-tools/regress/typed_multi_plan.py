"""Unsigned metadata. No production approvals, physical inputs or worker execution."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_plan_bindings as B, typed_stage_requests as S
from regress import setup_standstill as setup
from studio import typed_multi_plan as M

PC,TP,F = M.PC,M.TP,S.F


class Tests(unittest.TestCase):
    def test_prepared_worlds_get_separate_metric_orders_and_keep_the_adoption_hold(self):
        home,p,s = S.Tests.prepare(self,F.A)
        rows = list(S.Tests.propose(self,home,p,s).values())
        held, = [r for r in M.enrich(p,s,home,rows) if r['role']=='plan']
        self.assertEqual(held['status'],'WAIT_LOCAL_PLAN')
        self.assertIsNone(held['proposal'])
        self.assertFalse(set(TP.GLOBAL).intersection(s['bindings']))
        plan = held['local_work']
        self.assertTrue(plan['production_blocking'])
        for k in ('execution_authorized','media_authorized','release_authorized','provider_authorized'):
            self.assertIs(plan[k],False)
        first,second = plan['scenes']
        self.assertNotEqual(first['location_design_job'],second['location_design_job'])
        self.assertNotEqual(first['actor_jobs'],second['actor_jobs'])
        self.assertEqual(first['native_range'][1],second['native_range'][0])
        self.assertEqual(second['native_range'][1]+1,plan['clock']['native_samples'])
        self.assertEqual(set(plan['clock']['exports']),{'24','48','60'})
        cut, = plan['cuts']
        self.assertEqual(cut['native_tick'],second['native_range'][0])
        self.assertTrue(cut['holds'])
        for order in plan['scenes']:
            req = order['metric_request']
            self.assertFalse(req['production_eligible'])
            self.assertEqual(req['semantic_plan_sha256'],order['source_plan_sha256'])
            self.assertTrue(order['dependencies'])
            self.assertTrue(all(r['scene']==order['scene'] and r['production_blocking']
                                for r in order['dependencies']))
        graph = PC.project_structure(p,TP.RUN.PL.POLICY,ROOT,home)
        envelope,multi = setup.DF.request(home,p,s,setup.records(p,s,home,{}),graph)
        self.assertTrue(multi)
        inputs,pins = M.SP.decode_request(envelope)
        result = M.plan(p,s,home,inputs=inputs,current_pins=pins)['continuation']
        self.assertEqual(result['holds'],[setup.DF.MISSING])
        self.assertIsNone(result['project'])
        self.assertEqual(result['requests'],[])

    def test_exact_local_runtime_requests_only(self):
        home,p,s,inputs,pins = B.fixture(self)
        def resume(d):
            return M.plan(p,s,home,inputs=d,current_pins=pins)['continuation']
        result = resume(inputs)
        self.assertFalse(result['can_execute'] or result['actual_source_grant_verified'])
        self.assertFalse(set(TP.GLOBAL).intersection(result['scope']['bindings']))
        expected = result['scope'][TP.FIELD]
        self.assertEqual(len(expected),2)
        q = [x for x in result['requests'] if x['mode']==TP.TL.OP.MODE]
        self.assertEqual([x['inputs'] for x in q],[[r['runtime_plan']] for r in expected])
        self.assertEqual([x['id'] for x in q],[r['stages']['plan'] for r in expected])
        self.assertFalse(any(x['mode']=='compile-plan' for x in result['requests']))
        self.assertIsNone(resume(dict(inputs,metric_returns=[]))['project'])
        with self.assertRaises(ValueError):
            resume(dict(inputs,metric_returns=inputs['metric_returns'][::-1]))
        bad = deepcopy(inputs)
        bad['metric_work']['raw'] += b' '
        with self.assertRaises(ValueError):resume(bad)
        wrong = deepcopy(result['scope'])
        wrong[TP.FIELD].reverse()
        with self.assertRaises(ValueError):M.plan(result['project'],wrong,home)
        with self.assertRaises(ValueError):M.plan(result['project'],result['scope'],home,manifest={})

    def test_global_or_unrelated_inputs_never_enter_this_branch(self):
        home,p,s = S.Tests.prepare(self,F.B)
        with self.assertRaises(ValueError):M.plan(p,s,home)
        home,p,s = S.Tests.prepare(self,F.A)
        for bad in (dict(s,source_mode='chapter-package'),dict(s,audio_mode='spoken'),
                    dict(s,bindings=dict(s['bindings'],plan=[M.DS.TYPED[0]]))):
            with self.assertRaises(ValueError):M.plan(p,bad,home)
        copy = deepcopy(p)
        stage, = [t for t in copy['stages'] if t['id']==M.DS.TYPED[0]]
        stage['diagnostic'] = False
        with self.assertRaises((ValueError,TP.RUN.Invalid)):
            M.plan(copy,dict(s,project_sha256=PC.digest(copy)),home)


if __name__=='__main__':
    unittest.main()
