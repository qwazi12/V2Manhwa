"""Connect both discovered layout returns to the ordinary scene declarations.

Temporary text and JSON only. The signed path must refuse the unsigned graph.
The separate static path uses labelled stand-ins, never approvals or workers.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_scene_discovery as discovery, typed_scene_successor as replay
from studio import typed_actor_requests as actors, typed_multi_plan as multi

T, S, TP = discovery.T, replay.S, multi.TP


class Tests(unittest.TestCase):
    def unsigned(self, result):
        self.assertEqual(result['status'],'HELD')
        self.assertIsNone(result['next_project'])
        self.assertTrue(result['holds'])
        self.assertFalse(result['production_ready'] or result['release_authorized']
                         or result['executed_next_graph'])

    def test_two_discovered_returns_keep_separate_runtime_and_department_inputs(self):
        p,h,g,fields,layout,work,source,pins = discovery.fixture(self,discovery.F.A,with_inputs=True)
        selected,aid,model,extra,_ = T.selection(p,h,g,fields,layout,work)
        self.assertEqual(len(selected),2)
        self.unsigned(T.after_layout(None,p,h,None,None,[],g,fields,source,layout))
        self.unsigned(S.CA.after_run(None,p,h,None,None,[]))

        # Inert documentary return envelopes on this very graph. No evidence
        # or grant is supplied to the runner on the positive static path.
        local = replay.TP.local_packet(g,dict(scene_bindings=selected),source,pins)
        left,right = local['metric_returns']
        self.assertEqual(local['audio_intent']['pin']['id'],aid)
        self.assertEqual(local['segment_model']['id'],model)
        self.assertEqual([T.audio.KIND,model,left['record']['pin']['id'],right['record']['pin']['id']],extra)
        scope = actors.runtime_scope(p,h)
        result = multi.plan(p,scope,h,inputs=local,current_pins=pins)['continuation']
        self.assertFalse(result['can_execute'] or result['actual_source_grant_verified']
                         or result['production_release'] or result['media_authorized'])
        doc = replay.TP.L.Tests.declared(self,h,p,local,pins)
        self.assertEqual(doc,result['project'])
        rows = result['scope'][TP.FIELD]
        self.assertEqual([(r['scene'],r['local_metric']) for r in rows],
                         [(s['scene'],s['metric_return']) for s in selected])
        self.assertEqual(rows[0]['native_range'][1],rows[1]['native_range'][0])
        self.assertEqual(rows[1]['native_range'][1]+1,work['clock']['native_samples'])

        # replay() requires an exhausted continuation, then calls the real
        # scope rebuild and department batch on the CLI's reloaded graph.
        restored,orders,(next_doc,requests,_) = replay.replay(self,h,doc,local,pins,rows)
        self.assertEqual(restored['bindings'],scope['bindings'])
        self.assertTrue(set(TP.GLOBAL).isdisjoint(restored['bindings']))
        self.assertEqual([s['scene'] for s in orders['scenes']],[r['scene'] for r in rows])
        self.assertEqual(next_doc['stages'][:len(doc['stages'])],doc['stages'])
        self.assertCountEqual([q['mode'] for q in requests],[*S.TSR.PRIOR,S.TSR.KIND]*2)
        by_id = {q['id']:q for q in requests}
        self.assertEqual(len(by_id),len(requests))
        graph = replay.graph_for(doc,h)
        original, = graph[1][T.audio.ROOTS[0]]
        self.assertEqual(original['id'],aid)
        for row,scene in zip(rows,orders['scenes'],strict=True):
            for mode in S.TSR.PRIOR:
                order, = [o for o in scene['orders'] if o['role']==mode]
                q = by_id[S.DS._params(order,scene)['output_id']]
                self.assertEqual(q['mode'],mode)
                expected = [row['plan']] if mode==S.TSR.PRIOR[0] else [row['motion'],row['camera']]
                self.assertEqual(q['inputs'][:len(expected)],expected)
            audio = S.TSR._private(row,original,graph)
            self.assertEqual(by_id[audio['id']],audio)
        self.unsigned(S.CA.after_run(None,next_doc,h,None,None,[]))

        def resume(returns):
            return TP.advance(p,h,dict(local,metric_returns=returns),pins,scope=scope)

        missing = resume([left])
        self.assertIsNone(missing['project'])
        self.assertEqual(missing['requests'],[])
        self.assertIn(right['scene'],missing['holds'][0])
        for fault,returns in (
                ('order',[right,left]),
                ('duplicate scene',[left,left]),
                ('duplicate return',[left,dict(right,record=left['record'])]),
                ('exchanged returns',[dict(left,record=right['record']),dict(right,record=left['record'])])):
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                resume(returns)


if __name__=='__main__':
    unittest.main()
