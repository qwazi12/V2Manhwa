"""Single-world C2 declaration and refusal through prepare and next-metadata.

Only the existing disposable reader ceremony signs its test metadata. Tool
inputs are inert JSON. No job, approval, provider or media worker is created.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import setup_design_frontier as DF, setup_standstill as ST, typed_stage_requests as T
from regress import typed_audio_intent as AT, reader_stage_requests as R
from studio import typed_single_design as S, typed_actor_requests as TA

F, TD, DWI, PC = DF.F, S.TD, S.DWI, S.PC


class Tests(unittest.TestCase):
    next_metadata = AT.Tests.next_metadata

    def test_existing_dispatch_requires_the_distinct_plan_work(self):
        home,_,_,_,_,base,initial = DF.prepare(self,F.B,ST.relocate)
        offer = self.next_metadata(home,base,initial)
        self.assertNotIn(TD.ROLE,[r['role'] for r in offer['roles']])
        result = T.Tests.compose(self,home,base,initial,128)
        self.assertFalse(result['limit_reached'])
        project,scope = result['project'],result['scope']
        bound = scope['bindings']
        graph = PC.project_structure(project,T.RUN.PL.POLICY,ROOT,home)
        by,out,_,_,selected,guards = graph
        self.assertTrue(S.ready(project,scope,graph,home))
        self.assertEqual([s for s in by if T.RUN.coordinator_mode(by[s])=='design-art-jobs'],[TD.JOB])
        self.assertEqual(by[TD.JOB],R.stage(base,TD.JOB))
        self.assertNotIn(TD.JOB,bound)
        self.assertNotIn(TD.ROLE,bound)
        self.assertFalse(any(k.startswith(('design-provider-request@','design-art-jobs@')) for k in bound))
        sid, = [r['stage'] for r in result['added'] if r['role']==TD.ROLE]
        st = by[sid]
        self.assertIn(sid,scope['auxiliary'])
        self.assertTrue(TD.verify_declaration(project,st))
        work, = bound[DWI.WORK]
        self.assertLess(list(by).index(work),list(by).index(sid))
        self.assertEqual(list(selected[sid])[:5],[TD.JOB,*by[TD.JOB]['inputs']])
        self.assertEqual({s for s,_ in guards[sid].values()},{bound[k][0] for k in TD.TOOLS})
        self.assertEqual(len(guards[sid]),4)
        self.assertEqual({s for s,_ in guards[work].values()},{DWI.ROOTS[DWI.PROFILE]})
        self.assertEqual(out[work][0]['kind'],S.DJ.KIND)
        self.assertIn(bound[S.OA.KIND][0],by[work]['needs'])
        self.assertNotIn(TD.SI.MODE,by[work]['needs'])
        from studio import character_stage_requests as CSR, next_metadata as NM
        orders = CSR._current(scope,project['character_order_scope'])
        raw = PC.canon(project)
        expected = S.restore(project,NM.prepared_scope(raw,orders,home),home)
        recovered = TA.runtime_scope(project,home)
        self.assertEqual(recovered,expected)
        self.assertEqual(raw,PC.canon(project))
        bad = deepcopy(project)
        R.stage(bad,work)['guard_inputs'].clear()
        with self.assertRaises((ValueError,T.RUN.Invalid)):
            TA.runtime_scope(bad,home)
        self.assertEqual(TA.runtime_scope(project,home),expected)
        for key in S.MODES:
            self.assertEqual(recovered['bindings'][key],bound[key])
        _,mapped = TD.context(project,recovered,{},graph,home)
        self.assertEqual(mapped[TD.ROLE],[sid])
        self.assertEqual(T.Tests.compose(self,home,project,scope,1)['added'],[])
        with self.assertRaisesRegex(ValueError,'signed single-world source'):
            S.authority(None,project,dict(authority=S.SINGLE))
        with self.assertRaises(ValueError):
            S.observed(None,dict(authority='unknown'))

        for fault in ('wrong-reader','raw-register','missing-work','hidden-work','draft',
                      'choice-source','source-substitution','source-intent','guard-swap',
                      'missing-profile','tool-guard','duplicate-work'):
            with self.subTest(fault=fault):
                p,s = deepcopy((project,scope))
                w = R.stage(p,work)
                if fault=='wrong-reader':
                    w['inputs'][4],w['inputs'][5] = w['inputs'][5],w['inputs'][4]
                elif fault=='raw-register':
                    w['needs'][6] = 'src-reader-register'
                    w['inputs'][6] = out['src-reader-register'][0]['id']
                elif fault=='missing-work':
                    p['stages'].remove(w)
                    del s['bindings'][DWI.WORK]
                elif fault=='hidden-work':
                    s['auxiliary'].extend(s['bindings'].pop(DWI.WORK))
                elif fault=='draft':
                    w['diagnostic'] = True
                elif fault=='choice-source':
                    intent = R.stage(p,bound[S.OA.KIND][0])
                    intent['needs'][-1] = TD.DISPATCH
                    intent['inputs'][-1] = out[TD.DISPATCH][0]['id']
                elif fault=='source-substitution':
                    w['needs'][2] = TD.CHOICE
                    w['inputs'][2] = out[TD.CHOICE][0]['id']
                elif fault=='source-intent':
                    w['needs'][3] = TD.SI.MODE
                    w['inputs'][3] = out[TD.SI.MODE][0]['id']
                elif fault=='guard-swap':
                    w['inputs'][-1],w['guard_inputs'][0] = w['guard_inputs'][0],w['inputs'][-1]
                elif fault=='missing-profile':
                    w['needs'].pop()
                    w['guard_inputs'].clear()
                elif fault=='tool-guard':
                    q = R.stage(p,sid)
                    q['needs'][-1] = work
                    q['guard_inputs'].remove(out[bound[TD.TOOLS[-1]][0]][0]['id'])
                    q['guard_inputs'].append(out[work][0]['id'])
                else:
                    copy = deepcopy(w)
                    copy['id'] = 'other-design-work'
                    _,_,copy['makes'] = S.TS.DG.declaration('design-jobs',copy['id'],
                                                          dict(output_id=copy['id'],scoped=True))
                    p['stages'].append(copy)
                    s['auxiliary'].append(copy['id'])
                self.next_metadata(home,p,s,status=3)


if __name__=='__main__':
    unittest.main(verbosity=2)
