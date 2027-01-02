"""One unsigned typed story through the full actor and ordinary scene graph.

The candidate, pose and layout records are test data. This exercises only
declarations and refusal, without opening assets or issuing a real grant.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_layout as L, typed_scene_successor as R
from studio import typed_actor_requests as TA, typed_component_transport as TC
from studio import typed_preview_requests as PV, typed_scene_discovery as discovery

S, TP = R.S, R.TP


def fixture(test):
    """Retain the original guarded actor requests on the projected scene."""
    h,project,graph,packet,pins = L.fixture(test,fps=24)
    scope = TA.runtime_scope(project,h)
    who, = scope['cast']
    requests = {o['role']:s for s,st in graph[0].items() for o in st.get('makes',())
                if o['kind']==TA.TD.PRQ.KIND}
    for role in (TA.TD.ROLE,TC.ROLE+who):
        sid = requests[role]
        test.assertIn(sid,scope['auxiliary'])
        test.assertNotIn(role,scope['bindings'])
        test.assertEqual(len(graph[5][sid]),len(TA.TD.TOOLS))
    layout = TP.B.advance(project,h,packet,pins)
    test.assertEqual([q['mode'] for q in layout['requests']],list(S.SP.LM.MODES))
    prepared = layout['project']
    test.assertEqual(prepared['stages'][:len(project['stages'])],project['stages'])
    g = R.graph_for(prepared,h)
    fields,_ = S.D.selection(g,S.D._target(prepared)[0])
    again = TP.B.advance(prepared,h,packet,pins)
    test.assertEqual(again['requests'],[])
    work = S.W.exact_json(packet['metric_work']['raw'],'inert scene metric work')
    selected,_,_,_,_ = discovery.selection(prepared,h,g,fields,again,work)
    test.assertEqual(selected,layout['scene_bindings'])
    local = TP.local_packet(g,layout,packet,pins)
    result = TP.B.advance(prepared,h,local,pins,scope=TA.runtime_scope(prepared,h))
    test.assertFalse(result['can_execute'] or result['actual_source_grant_verified']
                     or result['production_release'] or result['media_authorized'])
    doc = TP.L.Tests.declared(test,h,prepared,local,pins)
    test.assertEqual(doc,result['project'])
    test.assertEqual(result['scope']['bindings'],scope['bindings'])
    return h,doc,result['scope'],local,pins


class Tests(unittest.TestCase):
    def test_original_actor_history_survives_plan_shot_and_guide_replay(self):
        h,p,scope,packet,pins = fixture(self)
        rows = scope[TP.B.FIELD]
        row, = rows
        graph = R.graph_for(p,h)
        current = S.CA.after_run(None,p,h,None,None,[])
        self.assertEqual((current['status'],current['next_project']),('HELD',None))
        self.assertFalse(current['production_ready'] or current['release_authorized']
                         or current['executed_next_graph'])
        assembly, = [s for s,outputs in graph[1].items() if any(o['kind']==TA.A.AP.JOBS for o in outputs)]
        self.assertIn(assembly,graph[3][row['stages']['camera']])
        self.assertEqual(len(graph[5][assembly]),1)
        # Stale articulation evidence must stop local production even when
        # the original work and source declaration have not changed.
        joint, = graph[5][row['stages']['camera']]
        stale = deepcopy(pins)
        stale[joint]['version'] += 1
        with self.assertRaises(ValueError):
            TP.B.TL.continuation(p,h,packet,stale)
        for modes in ([*S.TSR.PRIOR,S.TSR.KIND],[S.TSR.SHOT,S.TSR.EXPOSURE],
                      list(S.TPR.MODES.values()),[]):
            restored,orders,(doc,requests,_) = R.replay(self,h,p,packet,pins,rows)
            self.assertEqual(restored['bindings'],scope['bindings'])
            self.assertCountEqual([q['mode'] for q in requests],modes)
            self.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
            p = doc
        scene, = orders['scenes']
        self.assertEqual(scene['clock']['rates'],[24,48,60])
        for rate in (24,48,60):
            at = 0
            for shot in scene['shots']:
                start,stop = shot['exports'][str(rate)]
                self.assertEqual(start,at)
                self.assertGreater(stop,start)
                at = stop
            self.assertEqual(at*240,row['native_range'][1]*rate)
        self.assertEqual(len(PV.guide_ids(R.graph_for(p,h),rows)),1)


if __name__=='__main__':
    unittest.main(verbosity=2)
