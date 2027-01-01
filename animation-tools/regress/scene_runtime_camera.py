import sys,tempfile,unittest,copy
from types import SimpleNamespace as NS
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import scene_runtime_camera as C,scene_runtime_motion as N,worker as W
from regress.scene_runtime_motion import source_case
from regress.scene_intrinsic_binding import pin
from regress.typed_story_scene_assembly import A,B
class Tests(unittest.TestCase):
    def test_two_actual_local_camera_worlds(self):
        with tempfile.TemporaryDirectory() as t:
            for i,text in enumerate((A,B)):
                h=Path(t)/str(i);h.mkdir();a=source_case(text,h);n=N.scope(*a)
                self.assertEqual(n['status'],'NUMERIC_CANDIDATE')
                p,pp,s,sp=a[:4];rigs={q['id']:a[6][q['skeleton']] for q in s['stage']['people']};np=pin('native',N.KIND)
                args=[p,pp,s,sp,n,np,rigs,[160,120]]
                d=C.scope(*args);self.assertFalse(d['production_release']);self.assertFalse(d['actual_visibility_verified']);self.assertTrue(d['world_timing']['measured_presence'])
                self.assertTrue(d['world_timing']['shots']);self.assertTrue(d['world_timing']['holds'])
                self.assertFalse(any(f['verdict']=='FAIL' for f in d['camera_checks']))
                self.assertEqual(C.scope(*args),d)
                for f in ('scene','rig','source','native','canvas'):
                    z=copy.deepcopy(args)
                    if f=='scene':z[4]['scene']='foreign'
                    elif f=='rig':z[6][next(iter(z[6]))]+=b' '
                    elif f=='source':z[1]={**z[1],'id':'foreign'}
                    elif f=='native':z[4]['status']='REFUSED'
                    elif f=='canvas':z[7]=[0,120]
                    with self.subTest(f=f):self.assertRaises(ValueError,C.scope,*z)
                # Independently recompute matrix, not declared camera telemetry.
                bad=copy.deepcopy(d['camera']);sid=next(iter(bad['samples']));bad['samples'][sid][0]['i']+=1
                self.assertTrue(any(f['verdict']=='FAIL' for f in C.MC.check(bad,s['stage'],n['motion'],p['scope']['plan'],rig_bytes=rigs)))
                import numpy as np
                clipped=copy.deepcopy(d['camera']);row=clipped['samples'][sid][0]
                target=np.array(row['target_m']);eye=target+.005*(np.array(row['eye_m'])-target)
                row['eye_m']=eye.tolist();row['matrix']=C.CAM.projection(eye,target,row['horizontal_fov_deg'],160,120).tolist()
                self.assertTrue(any(f['rule']=='MCAM-04' and f['verdict']=='FAIL' for f in C.MC.check(clipped,s['stage'],n['motion'],p['scope']['plan'],rig_bytes=rigs)))
                # Off-camera world actors cannot disappear from the world.
                m=copy.deepcopy(n['motion']);actor=next(iter(m['samples'][0]['actors']));m['samples'][0]['actors'].pop(actor)
                self.assertRaises(ValueError,C.world_timing,p['scope']['plan'],s['stage'],m,d['camera'],p['scope']['projected_reader'])
    def test_private_read_refused(self):
        with patch.object(C.MA,'active',side_effect=C.MA.Refused('no owner scope')),patch.object(C.PC,'exact') as read,patch.object(C.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=C.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(C.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):C.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN,department_graph as DG
        st=dict(run=['{py}',C.WORKER,C.MODE],inputs=['p','s','m','rig','art'],makes=[C.declaration('o')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),C.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(C.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(C.MODE,'stage',{'output_id':'o'})[2],st['makes'])
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=['p','s'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
if __name__=='__main__':unittest.main(verbosity=2)
