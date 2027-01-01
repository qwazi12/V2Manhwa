"""Actual two unrelated source local projections; no live private approvals."""
import sys,unittest,copy,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import scene_ordinary_plan as O
from motion import scene_runtime as T,scene_local_metric as L,worker as W
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import pin
from regress.typed_story_scene_assembly import A,B

class Tests(unittest.TestCase):
    def test_source_projection_two_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n,text in enumerate((A,B)):
                h=Path(tmp)/str(n);h.mkdir();args=case(text,h);z=L.numeric(*args);w=args[2];wp=pin('work',T.M.KIND);mp=pin('metric',L.RETURN)
                met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=w['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
                r=T.source_plan(args[0],args[1],w,wp,met,mp)
                d=dict(format=T.rules(T.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r,production_release=False,physical_state_verified=False)
                p=pin('runtime',T.PLAN,W.sha(W.canon(d)+b'\n'));P=O.scope(d,p,args[0],args[1],w['source_event'])
                self.assertEqual(P,r['plan']);self.assertEqual(P['reader']['recorded_as'],'fixture');self.assertIsNone(P['reader']['review'])
                F=O.X.check(P);self.assertTrue(any(x['rule']=='PLN-18' and x['verdict']=='NEEDS REVIEW' for x in F))
                # Explicit pure fixture context only; registered gate verifies
                # actual live source-owner/reviewer and original reader witnesses.
                Q=O.source_findings(P,{'test_only':True})
                self.assertEqual([x for x in F if x['rule']!='PLN-18'],[x for x in Q if x['rule']!='PLN-18'])
                self.assertTrue(any(x['rule']=='PLN-18' and x['verdict']=='PASS' for x in Q))
                for field,value in [('source_event','foreign'),('scene','foreign'),('source_projection_sha256','f'*64),('global_frames',[1,2]),('local_native_range',[1,2]),('source_events',[]),('source_units',[]),('global_actions',[]),('global_shots',[]),('opening',{}),('closing',{}),('source_occurrences',[])]:
                    bad=copy.deepcopy(d);bad['scope'][field]=value
                    with self.subTest(field=field):self.assertRaises(ValueError,O.scope,bad,pin('runtime',T.PLAN,W.sha(W.canon(bad)+b'\n')),args[0],args[1],w['source_event'])
                self.assertRaises(ValueError,O.scope,d,{**p,'sha256':'f'*64},args[0],args[1],w['source_event'])
                bad=copy.deepcopy(d);bad['scope']['plan']['reader']['recorded_as']='live';self.assertRaises(ValueError,O.scope,bad,pin('runtime',T.PLAN,W.sha(W.canon(bad)+b'\n')),args[0],args[1],w['source_event'])
    def test_actual_route_contract(self):
        from studio import run as RUN,department_graph as DG,source_routes as SR,scene_runtime_receipts as R
        from studio import policy as PL
        import gateset as GS
        st=dict(run=['{py}',O.WORKER,O.MODE],inputs=['runtime'],makes=[O.declaration('local-plan')])
        self.assertEqual(RUN.coordinator_mode(st),O.MODE);self.assertTrue(RUN.media_stage(st));self.assertEqual(RUN.coordinator_execution(O.MODE),R.EXECUTION)
        for modes in (RUN.CODE_GUARD_MODES,RUN.MEDIA_MODES,RUN.PRIVATE_GATE_READ_MODES):self.assertIn(O.MODE,modes)
        self.assertEqual(DG.declaration(O.MODE,'stage',{'output_id':'local-plan'})[2],st['makes'])
        self.assertIs(GS.ROUTES['plan-2']['plan'][0],SR.plan_gate);self.assertIn(O.WORKER,GS.ROUTES['plan-2']['plan'][1]);self.assertIn(O.RULES,PL.POLICY['gates']['plan-2']['plan'])
        for fault in (dict(st,diagnostic=True),dict(st,guard_inputs=['runtime']),dict(st,inputs=[]),dict(st,makes=[dict(id='local-plan',kind='plan-2',path='foreign.json')])):
            self.assertRaises(ValueError,RUN.coordinator_mode,fault)
        # Ordinary wrapper cannot route a generic plan producer through the
        # local projection exception, even if output kind is identical.
        with patch.object(O,'gate') as special,patch('narration.timing_record.plan_gate',return_value=[]) as ordinary,patch.object(SR,'chapter_plan',return_value=[]),patch('studio.plan_compilation.gate',return_value=[]):
            c=NS(id='local-plan',project={'stages':[dict(st,run=['{py}','studio/source_normalization.py','compile-plan'])]})
            self.assertEqual(SR.plan_gate(c),[]);special.assert_not_called();ordinary.assert_called_once()
    def test_missing_private_scope(self):
        st=dict(run=['{py}',O.WORKER,O.MODE],makes=[O.declaration('local-plan')],inputs=['runtime'])
        c=NS(m=NS(d={'artifacts':{'local-plan':dict(kind=O.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='local-plan',project={'stages':[st]})
        with patch.object(O.MA,'active',side_effect=O.MA.Refused('missing independent private source scope')),patch.object(O.PC,'exact') as read,patch.object(O.TREE,'selected_tree') as tree:
            self.assertEqual(O.gate(c)[0]['verdict'],'NEEDS REVIEW')
            self.assertRaises(ValueError,O.stage_metadata,None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        self.assertTrue(O.applies(c));c.project['stages']=[];self.assertFalse(O.applies(c))
        self.assertFalse(O.roles(['plan-2']));self.assertFalse(O.roles([T.PLAN,'story-source']));self.assertFalse(O.roles([]))
if __name__=='__main__':unittest.main(verbosity=2)
