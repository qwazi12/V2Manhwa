"""Single original, single projected plan, one exact source-wide state record.

Disposable JSON declarations only. No state, grants, signatures or work run.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_state as S
from studio import scene_production_roles as R

T,G,RUN = S.T,S.G,S.RUN


def fixture(test):
    h,p,scope,orders = S.fixture(test)
    doc,requests,holds = T.global_batch(p,h,G(p,h),scope,orders)
    test.assertFalse(holds)
    q, = requests
    row, = scope[T.TW.TP.FIELD]
    test.assertEqual(q['mode'],T.GLOBAL)
    test.assertEqual(q['inputs'],[row['metric_work'],p['stages'][-1]['makes'][0]['id']])
    test.assertEqual(doc['stages'][:-1],p['stages'])
    test.assertEqual(R.global_mode(doc['stages'][-1]),T.GLOBAL)
    return h,doc,S.W.repin(doc,scope),orders


class Tests(unittest.TestCase):
    def test_exact_global_and_local_roles(self):
        h,p,scope,orders = fixture(self)
        ref = S.F.ref(h,'global-declarations.json',p)
        loaded,*_ = RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(loaded,p)
        graph = G(p,h)
        by,out,_,anc,selected,guards = graph
        self.assertEqual(T.global_batch(p,h,graph,scope,orders),(p,[],[]))
        design,row = R.typed_design_pair(p)
        self.assertEqual([row],scope[T.TW.TP.FIELD])
        self.assertNotEqual(design,row['plan'])
        self.assertEqual(scope['rates'],[24,48,60])
        self.assertEqual(row['native_range'],[0,row['global_frames'][1]*10])
        sid = p['stages'][-1]['id']
        self.assertIn(row['stages']['plan'],anc[sid])
        self.assertFalse(guards[sid] or by[sid].get('diagnostic'))
        self.assertEqual([o['kind'] for _,o in selected[sid].values()],
                         [R.MW.KIND,T.TW.state.STATE_JOIN])
        self.assertNotIn(design,selected[sid])
        blocked = T.TW.scenes.CA.after_run(None,p,h,ref['path'],ref['sha256'],[])
        self.assertEqual((blocked['status'],blocked['next_project']),('HELD',None))
        self.assertFalse(blocked['executed_next_graph'] or blocked['release_authorized'])

        # Isolate the selector boundary. A correctly shaped declaration still
        # owes its independent original plan witness before any scene selection.
        design_stage, = scope['bindings']['plan']
        st = by[design_stage]
        a = dict(id=design,kind='plan-2',version=1,fp='1'*64,sha256='2'*64,draft=False,
                 path=str(Path('.store')/design_stage/'1'/out[design_stage][0]['path']),
                 parents=[dict(id=i) for i in st['inputs']])
        records = {i:dict(kind=o['kind']) for i,(_,o) in selected[design_stage].items()}
        records[design] = a
        m = SimpleNamespace(d=dict(artifacts=records),source_ok=lambda:True)
        files = {design:dict(version=1,fingerprint=a['fp'],sha256=a['sha256'])}
        calls = []
        def refused(i,g):
            calls.append((i,g))
            return False
        result = R.select(m,p,files,witness=refused)
        self.assertEqual(calls,[(design,'plan')])
        self.assertIn('witness missing',result['problems'][0]['detail'])
        self.assertFalse(result['roles'] or result['production_release'])

        for fault in ('foreign','aliased','changed-design','changed-join','hidden-global','duplicate-global'):
            with self.subTest(fault=fault):
                bad = deepcopy(p)
                stages = {s['id']:s for s in bad['stages']}
                old = stages[design_stage]
                if fault=='foreign':
                    extra = deepcopy(old)
                    extra['id'] = 'extra-design'
                    extra['makes'][0].update(id='foreign-design',path='foreign-design.json')
                    bad['stages'].append(extra)
                elif fault=='aliased':
                    old['makes'][0]['id'] = row['plan']
                elif fault=='changed-design':
                    old['inputs'].reverse()
                elif fault=='changed-join':
                    stages[sid]['needs'][-1] = design_stage
                    stages[sid]['inputs'][-1] = design
                elif fault=='hidden-global':
                    stages[sid]['makes'][0]['kind'] = 'data'
                else:
                    extra = deepcopy(stages[sid])
                    extra['id'] = 'another-admission'
                    extra['makes'] = [R.global_module(T.GLOBAL).declaration(extra['id'])]
                    bad['stages'].append(extra)
                with self.assertRaises((ValueError,RUN.Invalid)):
                    if fault in ('foreign','aliased','changed-design'):
                        R.typed_design_pair(bad)
                    else:
                        T.global_batch(bad,h,G(bad,h),S.W.repin(bad,scope),orders)


if __name__=='__main__':
    unittest.main(verbosity=2)
