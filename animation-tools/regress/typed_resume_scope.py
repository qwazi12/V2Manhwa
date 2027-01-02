"""One-world prepare, next-metadata and continue-scene on inert declarations.

The synthetic pose and layout history never carries a grant, a real receipt
or an approved work product. The runner must refuse this unsigned history.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_scene_successor as R
from studio import typed_single_design as SD, typed_preview_requests as PV

TP, S, F, PC = R.TP, R.S, R.F, R.PC


def fixture(test):
    h,history,_,packet,pins = TP.fixture(test,F.B)
    report = F.load(dict(path=h/'setup-entry-report.json'))
    original = F.load(dict(path=h/'setup-project.json'))
    scope = F.load(report['outputs']['production-scope.json'])
    # Compose the real metadata branch before appending any private test
    # declarations. The metadata front door must never load private history.
    prepared = TP.S.Tests.compose(test,h,original,scope,128)
    test.assertEqual(history['stages'][:len(original['stages'])],original['stages'])
    extra = history['stages'][len(original['stages']):]
    project = dict(prepared['project'],stages=prepared['project']['stages']+extra)
    initial = prepared['scope']
    scope = dict(initial,project_sha256=PC.digest(project),
                 auxiliary=initial['auxiliary']+[s['id'] for s in extra])
    result = TP.B.advance(project,h,packet,pins,scope=scope)
    test.assertEqual(result['project'],TP.L.Tests.declared(test,h,project,packet,pins))
    test.assertFalse(result['actual_source_grant_verified'] or result['can_execute']
                     or result['media_authorized'] or result['production_release'])
    return h,result['project'],result['scope'],packet,pins


class Tests(unittest.TestCase):
    def test_single_world_design_and_scene_remain_distinct(self):
        h,p,scope,packet,pins = fixture(self)
        rows = scope[TP.B.FIELD]
        row, = rows
        graph = R.graph_for(p,h)
        design = SD._stages(graph[0])
        self.assertEqual(set(design),{*SD.MODES,*SD.FOLLOW})
        self.assertEqual(scope['rates'],[24,48,60])
        self.assertNotEqual(design['plan'],row['stages']['plan'])
        self.assertEqual(list(graph[4][row['stages']['plan']]),[row['runtime_plan']])
        covered,extra = S.evidence(graph,rows)
        self.assertTrue(set(design.values())<=covered)
        self.assertTrue({graph[1][s][0]['id'] for s in design.values()}<=set(extra))
        for role,sid in design.items():
            self.assertEqual(scope['bindings'][role],[sid])
        for fault in ('alias','hidden','wrong-source','unsigned'):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                changed,proposal = deepcopy((scope,p))
                if fault=='alias':
                    changed[TP.B.FIELD][0]['stages']['plan'] = design['plan']
                if fault=='hidden':
                    changed['auxiliary'].extend(changed['bindings'].pop(SD.DWI.WORK))
                if fault=='wrong-source':
                    next(s for s in proposal['stages'] if s['id']==design['plan'])['diagnostic'] = True
                TP.B.verify_scope(proposal,changed,h,R.graph_for(proposal,h),
                                  manifest={} if fault=='unsigned' else None)

        stop = S.after_scenes(None,p,h,None,None,[],graph,packet,{},rows)
        self.assertEqual(stop['status'],'HELD')
        self.assertIsNone(stop['next_project'])
        self.assertFalse(stop['production_ready'] or stop['executed_next_graph'])
        batches = [[*S.TSR.PRIOR,S.TSR.KIND],[S.TSR.SHOT,S.TSR.EXPOSURE],
                   list(S.TPR.MODES.values()),[]]
        for modes in batches:
            recovered,orders,(doc,requests,_) = R.replay(self,h,p,packet,pins,rows)
            self.assertEqual(recovered['bindings'],scope['bindings'])
            self.assertCountEqual([q['mode'] for q in requests],modes)
            self.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
            scene, = orders['scenes']
            self.assertEqual(scene['shots'][0]['exports']['24'][0],0)
            self.assertEqual(scene['shots'][-1]['exports']['24'][1],row['global_frames'][1])
            p = doc
        self.assertEqual(len(PV.guide_ids(R.graph_for(p,h),rows)),1)
        final = R.graph_for(p,h)
        owners = {s for s,outputs in final[1].items() if any(o['kind']==SD.CONTINUITY for o in outputs)}
        local, = owners-{design[SD.CONTINUITY]}
        self.assertEqual(list(final[4][local]),[row['plan']])
        self.assertEqual(list(final[4][design[SD.CONTINUITY]]),[graph[1][design['plan']][0]['id']])


if __name__=='__main__':
    unittest.main(verbosity=2)
