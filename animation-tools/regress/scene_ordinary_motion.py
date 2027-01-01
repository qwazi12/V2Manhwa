"""Ordinary local motion/explicit current role controls, no source or art approval."""
import sys,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import scene_ordinary_motion as O,approved_native as AN,worker as W
from regress.scene_ordinary_geometry import docs
from regress.scene_local_metric import case
from regress.scene_pipeline_requests import source
from regress.scene_intrinsic_binding import pin

class Tests(unittest.TestCase):
    def test_source_local_role_roster(self):
        motion=['plan-2','metric-layout','stage','data',O.ACTOR,'skeleton','character-sheet','articulation']
        camera=['plan-2','stage','motion',O.ACTOR,'skeleton']
        self.assertTrue(O.roles(O.MOTION,motion));self.assertTrue(O.roles(O.CAMERA,camera))
        for mode,ks in ((O.MOTION,motion),(O.CAMERA,camera)):
            for i in range(len(ks)):self.assertFalse(O.roles(mode,ks[:i]+ks[i+1:]))
            self.assertFalse(O.roles(mode,ks+['typed-scene-runtime-motion-candidate']));self.assertFalse(O.roles(mode,ks+['data']))
        self.assertTrue(O.guard_roles(O.MOTION,['data']));self.assertFalse(O.guard_roles(O.MOTION,['skeleton']))
        self.assertTrue(O.guard_roles(O.CAMERA,['articulation'],rigs=1));self.assertFalse(O.guard_roles(O.CAMERA,[],rigs=1));self.assertFalse(O.guard_roles(O.CAMERA,['data']))
    def test_two_actual_local_numeric_unreviewed_physiology_holds(self):
        # Actual source-local semantic planning, reviewed-layout numeric replay,
        # strict AN stage phases, real AN native motion solver. Mock only
        # unavailable live private source/actor art boundary and nonfixture rig
        # acceptance; never replace solver, declaration checks, force gates or
        # upgrade result. Actual current source approvals do not exist.
        with tempfile.TemporaryDirectory() as tmp:
            for k in (0,1):
                h=Path(tmp)/str(k);h.mkdir();text,src,r=source(k);args=case(text,h,scene_index=k,source_pair=(src,r));d=docs(args,explicit=True)
                S=O.G.stage_scope(*d);L=d[5];rigkey=next(iter(args[7]));raw=args[7][rigkey];sha=W.sha(raw)
                rec={}
                def put(i,kind,b,parents=()):
                    f=h/(i+'.json');f.write_bytes(b if isinstance(b,bytes) else W.canon(b));a=dict(id=i,kind=kind,sha256=W.sha(f.read_bytes()),version=1,fp='a'*64,draft=False,parents=[{'id':j} for j in parents],guard_parents=[]);rec[i]=(f,a)
                put('runtime',O.G.RT.PLAN,d[1]);put('plan','plan-2',d[0],['runtime'])
                put('layout','metric-layout',L,['plan']);put('stage','stage',S,['plan','layout'])
                put('actor-binding',O.ACTOR,{});put('rig','skeleton',raw);put('sheet','character-sheet',{});put('art','articulation',{})
                rec['model']=(W.MODEL,dict(id='model',kind='data',sha256=W.sha(W.MODEL.read_bytes()),version=1,fp='a'*64,draft=False,parents=[],guard_parents=[]))
                chosen=['plan','layout','stage','actor-binding','rig','sheet','art','model']
                m=NS(d={'artifacts':{i:a for i,(_,a) in rec.items()}});c=NS(id='local-motion-'+str(k))
                with patch.object(O.MA,'active'),patch.object(AN.AAG,'approved_inputs'),patch.object(O,'actor_scope',return_value=('actor-binding',{rigkey:'rig'})),patch.object(AN,'stage_context',return_value=S),patch.object(W,'skeleton_inputs',return_value={rigkey:('rig',W.exact_json(raw,'source numeric fixture'),raw)}):
                    self.assertRaisesRegex(ValueError,'unknown/default/independently unreviewed',O.derive,m,c,rec,chosen,[],O.MOTION)
                rec['actor-binding'][1]['draft']=True
                with patch.object(O.MA,'active'),patch.object(AN,'derive') as actual:
                    self.assertRaises(ValueError,O.derive,m,c,rec,chosen,[],O.MOTION);actual.assert_not_called()
    def test_private_scope_refusal(self):
        for mode in O.MODES:
            o=O.declaration(mode,'x');st=dict(run=['{py}',O.WORKER,mode],makes=[o]);c=NS(m=NS(d={'artifacts':{'x':dict(kind=o['kind'],draft=False,version=1,sha256='a'*64,fp='b'*64)}}),project={'stages':[st]},id='x')
            with patch.object(O.MA,'active',side_effect=O.MA.Refused('no private scope')),patch.object(O.PC,'exact') as read,patch.object(O.TREE,'selected_tree') as tree:
                self.assertRaises(ValueError,O.rederive,c,mode)
                self.assertRaises(ValueError,O.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True)
                read.assert_not_called();tree.assert_not_called()
    def test_actual_route_contract(self):
        from studio import run as RUN,department_graph as DG,scene_runtime_receipts as R
        for mode,n in ((O.MOTION,8),(O.CAMERA,5)):
            o=O.declaration(mode,'x');st=dict(run=['{py}',O.WORKER,mode],makes=[o],inputs=['x'+str(i) for i in range(n)],guard_inputs=['art'] if mode==O.CAMERA else [])
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st));self.assertEqual(RUN.coordinator_execution(mode),R.EXECUTION)
            for modes in (RUN.CODE_GUARD_MODES,RUN.MEDIA_MODES,RUN.PRIVATE_GATE_READ_MODES):self.assertIn(mode,modes)
            self.assertEqual(DG.declaration(mode,'x',{'output_id':'x'})[2],[o])
            for fault in (dict(st,diagnostic=True),dict(st,inputs=[])):
                self.assertRaises(ValueError,RUN.coordinator_mode,fault)
if __name__=='__main__':unittest.main(verbosity=2)
