"""Inert global handoff. Structural stand-ins upstream. No signing or media."""
from pathlib import Path
import sys
import tempfile
import unittest
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import run as RUN, typed_global_visual_requests as T
from regress import typed_single_record as R

DG,SC = T.SR.S.DG,T.SR.CSCO


def fixture(home):
    doc,_,_,_,_,_,_,args = R.fixture(home)
    record,local = R.T._request(*args)
    row = dict(scene=local['scene'],plan=local['plan'],motion=local['motion'],
               camera=local['camera'],metric_work='metric')
    from regress import typed_metadata_fixture as metadata
    base,source,_ = metadata.base(home,0,single=True)
    row['metric_work'] = source['metric_work']['pin']['id']
    test = base['stages']
    def stub(i,kind='data'):
        test.append(dict(id=i,department='planning',needs=[],run=['{py}','studio/project_factory.py','fixture'],
                         makes=[dict(id=i,kind=kind,path='test-'+i+'.json')]))
    def declare(i,mode,inputs,guards=()):
        worker,dept,makes = DG.declaration(mode,i,dict(output_id=i))
        test.append(dict(id=i,department=dept,run=['{py}',worker,mode],makes=makes,
                         needs=[*inputs,*guards],inputs=inputs,guard_inputs=list(guards)))
    inputs = ['inert-'+str(n) for n in range(9)]
    for i in inputs:
        stub(i)
    from motion import scene_runtime as RT
    declare('runtime-review',RT.REVIEW,[source['metric_returns'][0]['record']['pin']['id']])
    declare(local['runtime_plan'],RT.PLAN,['runtime-review'])
    declare(local['plan'],RUN.SCENE_ORDINARY_PLAN_MODE,[local['runtime_plan']])
    declare(local['audio_intent'],RUN.SCENE_LOCAL_AUDIO_INTENT_MODE,
            [local['runtime_plan'],source['audio_intent']['pin']['id']])
    test[-1]['needs'] = [local['runtime_plan'],'audio-intent']
    declare(local['motion'],RUN.SCENE_ORDINARY_MOTION_MODES[0],[local['plan'],*inputs[:7]])
    declare(local['camera'],RUN.SCENE_ORDINARY_MOTION_MODES[1],[local['motion'],*inputs[:4]],inputs[-1:])
    declare(local['native_obligation_intent'],RUN.NATIVE_OBLIGATION_MODE,[local['motion'],*inputs[:4]])
    stub(local['shot_plan'],'shot-plan')
    test[-1]['run'] = ['{py}','finish/shot_plan.py','--inputs','{inputs}','--output','{stage}',
                       '--output-id',local['shot_plan']]
    kinds = {i:o['kind'] for i,(_,o) in args[0].items()}
    keep = {local['render_request'],local['rendered'],*local['clips'].values()}
    for s in doc['stages']:
        if any(o['id'] in keep for o in s.get('makes',())):
            for i in [*s['inputs'],*s.get('guard_inputs',[])]:
                if i not in {k['id'] for k in test}:
                    stub(i,kinds[i])
            test.append(dict(s,id=s['makes'][0]['id'],needs=[*s['inputs'],*s.get('guard_inputs',[])]))
    for i in record['inputs']:
        if i not in {s['id'] for s in test}:
            stub(i,kinds[i])
    declare(record['id'],SC.MODE,record['inputs'])
    return dict(doc,stages=test),row,local


class Tests(unittest.TestCase):
    def test_complete_visual_orders_and_unsigned_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            p,row,local = fixture(home)
            graph = lambda p:T.PC.project_structure(p,RUN.PL.POLICY,ROOT,home)
            q,visual = T.orders_for(graph(p),row,local)
            self.assertEqual(len(q),10)
            self.assertEqual(q[0]['inputs'][-3:],list(local['clips'].values()))
            self.assertEqual(list(visual['rates']),['24','48','60'])
            for j,item in enumerate(q):
                p,pending,existing = T.replay(p,home,graph(p),q)
                self.assertEqual(pending,[item])
                self.assertEqual(len(existing),j)
                self.assertEqual(RUN.coordinator_mode(p['stages'][-1]),item['mode'])
            self.assertEqual(T.replay(p,home,graph(p),q)[:2],(p,[]))
            same,pending,holds = T.after_record(None,p,home,None,[],graph(p),None,None,None,None,
                                               None,None,None,local,None)
            self.assertEqual((same,pending),(p,[]))
            self.assertIn('Signed',holds[0]['reason'])
            for fault in ('repeat','swap','missing','foreign','stale','profile'):
                bad = deepcopy(p)
                stages = bad['stages']
                if fault=='repeat':stages.append(stages[-1])
                if fault=='swap':stages[-1],stages[-2] = stages[-2],stages[-1]
                if fault=='missing':del stages[-4]
                if fault=='foreign':stages[-3]['inputs'][-1] = local['clips']['24']
                if fault=='stale':stages[-1]['makes'][0]['fps'] = 48
                if fault=='profile':bad['render_mode'] = 'optical'
                with self.subTest(fault=fault),self.assertRaises(ValueError):
                    T.replay(bad,home,graph(bad),q)


if __name__=='__main__':
    unittest.main()
