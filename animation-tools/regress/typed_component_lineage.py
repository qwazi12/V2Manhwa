"""Unsigned actor declarations only. No signatures, workers or private files."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_catalog as F
from studio import typed_component_lineage as L


class Tests(unittest.TestCase):
    def test_current_gate_dependencies(self):
        from studio import gateset as GS
        design = GS.routed('design-art-job-set','design-art-jobs')[1]
        self.assertIn('studio/typed_component_inputs.py',design)
        files = GS.routed(L.TD.PRQ.KIND,L.TD.PRQ.GATE)[1]
        for name in ('inputs','transport','requests','evidence','returns','lineage'):
            self.assertIn('studio/typed_component_'+name+'.py',files)

    def test_partial_and_settled_actor_declarations(self):
        h,_,_,project,plan,_,_,_ = F.fixture(self)
        original = deepcopy(project)
        graph = F.R.TR._graph(project,h)
        (who,(rid,ids)), = F.R._selection(graph,plan).items()
        by,out,_,anc,selected,guards = graph
        job,auth = ids['job_set'],ids['authorization']
        self.assertEqual(by[rid]['makes'][0]['role'],F.R.TCT.ROLE+who)
        self.assertEqual(by[job]['inputs'][7:9],L.inputs.targets(by))
        self.assertEqual(len(guards[rid]),4)
        self.assertIn(F.R.TR.PACK,anc[auth])
        self.assertTrue(any(F.R.TR.RUN.media_stage(by[s]) for s in anc[auth] if 'run' in by[s]))
        self.assertEqual(L.scope(project,rid),(graph,ids,{i:i for i in ids.values()}))
        # The current declarations at RESERVE must stand on their own.
        # Neither an actor's future evidence nor C2's settlement can fill in.
        active = dict(project,stages=project['stages'][:list(by).index(auth)+1])
        earlier,pair,owners = L.scope(active,rid,settled=False)
        self.assertEqual(pair,dict(job_set=job,authorization=auth))
        self.assertEqual(owners,{job:job,auth:auth})
        self.assertEqual(list(earlier[4][auth]),list(selected[auth]))
        self.assertNotIn(ids['settlement_attestation'],earlier[0])
        with self.assertRaises(ValueError):
            L.scope(active,rid)
        with self.assertRaises(ValueError):
            L.scope(dict(active,stages=active['stages'][:-1]),rid,settled=False)
        with self.assertRaises(ValueError):
            L.records(None,active,earlier,[auth])
        with self.assertRaises(ValueError):
            L.records(None,project,graph,list(ids.values()))
        with self.assertRaisesRegex(ValueError,'no independently signed media execution scope'):
            L._grant(None,project,by,anc[auth]|{auth})
        shared, = [i for i,s in by.items() if any(o.get('role')==L.TD.ROLE for o in s.get('makes',()))]
        for other in (shared,job,auth):
            with self.subTest(foreign=other), self.assertRaises(ValueError):
                L.scope(project,other)
        for change in ('plan','proof','request','guard','settlement'):
            bad = deepcopy(project)
            stages = {s['id']:s for s in bad['stages']}
            if change=='plan':
                for field in ('inputs','needs'):
                    row = stages[job][field]
                    row[7:9] = reversed(row[7:9])
            elif change=='proof':
                stages[rid]['guard_inputs'].pop()
            elif change=='request':
                stages[auth]['makes'][0]['request_role'] = L.TD.ROLE
            elif change=='guard':
                other, = [s for s in anc[job] if any(o['kind']==L.E.RT.KIND for o in out[s])]
                terminal = stages[ids['terminal_attestation']]
                terminal['needs'][-1] = other
                terminal['guard_inputs'] = [other]
            else:
                stages[ids['settlement_attestation']]['inputs'].reverse()
            with self.subTest(change=change), self.assertRaises(ValueError):
                L.scope(bad,rid)
        self.assertEqual(project,original)


if __name__=='__main__':
    unittest.main(verbosity=2)
