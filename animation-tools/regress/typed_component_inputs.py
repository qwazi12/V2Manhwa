"""Single-scene component declarations from inert unsigned metadata only."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_actor_setup as setup, typed_component_transport as F
from studio import typed_component_inputs as I

T,TA,TC,TD = F.T,F.TA,F.TC,F.TD


class Tests(unittest.TestCase):
    def test_original_pair_participates_in_job_and_request(self):
        project,home,scope,*evidence = setup.fixture(self,fps=24)
        who, = scope['cast']
        self.assertEqual(scope['rates'],[24,48,60])
        before = deepcopy(scope)
        jobs = T.continuation(project,home,scope,*evidence)
        job, = jobs['requests']
        self.assertEqual(scope,before)
        self.assertFalse(jobs['can_execute'] or jobs['provider_authorized'] or jobs['production_release'])
        p = jobs['project']
        by,out,_,_,selected,guards = TC.TR._graph(p,home)
        pair = [scope['bindings'][name][0] for name in I.PLAN]
        wanted = [out[sid][0]['id'] for sid in pair]
        self.assertEqual(I.planned(by),pair)
        self.assertEqual(I.targets(by),wanted)
        sid = job['id']
        st = by[sid]
        self.assertEqual(st['needs'][4:9],[I.SCENE[0],TD.STORY,I.SCENE[1],*pair])
        self.assertEqual(st['inputs'][7:9],wanted)
        self.assertFalse(guards[sid])
        ids = list(selected[sid])
        kinds = [o['kind'] for _,o in selected[sid].values()]
        self.assertEqual(I._roster(by,ids,kinds,ids[3]),wanted)
        self.assertEqual(I.references(by,st),ids[9:])
        self.assertTrue(set(ids[9:]).isdisjoint(wanted))
        plan = T.continuation(p,home,TA.runtime_scope(p,home),*evidence)
        request, = plan['requests']
        self.assertEqual(request['inputs'][:-len(TD.TOOLS)],[sid,*ids])
        self.assertEqual(request['params']['role'],T.ROLE+who)
        doc,units,pins = F.inert_batch(plan['project'],home,request,evidence[2],evidence[3][who]['state'])
        self.assertEqual([r['id'] for r in doc['references']],sorted(ids[9:]))
        T.complete(T.ROLE+who,plan['project'],doc,units,request['inputs'],pins)
        for n in (4,6,7,8):
            with self.subTest(index=n):
                bad = deepcopy(st)
                del bad['needs'][n]
                del bad['inputs'][n]
                with self.assertRaises(ValueError):
                    I.references(by,bad)
                with self.assertRaises(ValueError):
                    I._roster(by,bad['inputs'],kinds[:n]+kinds[n+1:],ids[3])
        for left,right in ((6,8),(7,8),(4,7),(8,9)):
            bad = deepcopy(st)
            for field in ('needs','inputs'):
                items = bad[field]
                items[left],items[right] = items[right],items[left]
            with self.subTest(pair=(left,right)),self.assertRaises(ValueError):
                I.references(by,bad)
        for i in wanted:
            changed = deepcopy(evidence)
            changed[2].pop(i)
            with self.subTest(missing=i),self.assertRaises((ValueError,KeyError)):
                T.continuation(project,home,scope,*changed)
        with self.assertRaises(ValueError):
            T.checked(None,p,home,TA.runtime_scope(p,home),[],{})


if __name__=='__main__':
    unittest.main(verbosity=2)
