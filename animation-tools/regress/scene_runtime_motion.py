import sys,unittest,tempfile,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import scene_runtime_motion as N,scene_runtime as T,scene_local_metric as L,worker as W
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import pin
from regress.typed_story_scene_assembly import A,B
def source_case(text,h):
    args=case(text,h);z=L.numeric(*args);w=args[2];wp=pin('work',T.M.KIND);mp=pin('metric',L.RETURN)
    met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=w['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
    r=T.source_plan(args[0],args[1],w,wp,met,mp);pp=pin('runtime',T.PLAN);sp=pin('stage',T.STAGE)
    plan=dict(format=T.rules(T.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r)
    stage=T.numeric_stage(plan,pp,met,mp)
    return plan,pp,stage,sp,met,mp,args[7],W.MODEL.read_bytes()
class Tests(unittest.TestCase):
    def test_two_native_source_cases(self):
        with tempfile.TemporaryDirectory() as t:
            for n,text in enumerate((A,B)):
                h=Path(t)/str(n);h.mkdir();args=source_case(text,h);d=N.scope(*args)
                self.assertEqual(d['status'],'NUMERIC_CANDIDATE',d['refusals']);self.assertTrue(d['checks']);self.assertTrue(d['source_transition']['actors'])
                self.assertFalse(d['production_release']);self.assertFalse(d['physical_support_verified']);self.assertTrue(d['holds'])
                self.assertEqual(N.scope(*args),d)  # exact independent candidate readback
                self.assertFalse(any(q['verdict']=='FAIL' for q in d['checks']));self.assertEqual(set(d['motion']['skeletons']),{q['id'] for q in args[2]['stage']['people']})
                for f in ('scene','rig','clock','model','plan','metric'):
                    q=copy.deepcopy(list(args))
                    if f=='scene':q[2]['scene']='foreign'
                    elif f=='rig':k=next(iter(q[6]));q[6][k]+=b' '
                    elif f=='clock':q[2]['stage']['samples_n']+=1
                    elif f=='model':q[7]+=b' '
                    elif f=='plan':q[0]['format']='plan-2'
                    elif f=='metric':q[5]={**q[5],'id':'foreign'}
                    with self.subTest(f=f):self.assertRaises(ValueError,N.scope,*q)
                # Actual solver output is never a generic idle if refused.
                with patch.object(N.SOL,'solve',return_value=(None,[{'request':'x','why':'planted solver refusal'}])):
                    x=N.scope(*args);self.assertEqual(x['status'],'REFUSED');self.assertIsNone(x['motion']);self.assertFalse(x['production_release'])
    def test_private_read_refused(self):
        with patch.object(N.MA,'active',side_effect=N.MA.Refused('no owner scope')),patch.object(N.PC,'exact') as read,patch.object(N.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=N.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(N.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):N.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN,department_graph as DG
        st=dict(run=['{py}',N.WORKER,N.MODE],inputs=['p','s','rig','art','model'],makes=[N.declaration('o')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),N.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(N.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(N.MODE,'s',{'output_id':'o'})[2],st['makes'])
        self.assertTrue(N.roles([T.PLAN,T.STAGE,'skeleton','articulation','data']))
        self.assertFalse(N.roles([T.PLAN,T.STAGE,'skeleton','data']))
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=['p','s'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
if __name__=='__main__':unittest.main(verbosity=2)
