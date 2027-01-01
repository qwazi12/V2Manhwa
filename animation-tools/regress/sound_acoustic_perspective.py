"""Two original native geometry fixtures + finite segment controls; no media."""
import copy,json,sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from finish import sound_acoustic_perspective as A
import sound_background_context as B
class Geometry(unittest.TestCase):
    def test_plane_interior_outside_and_uncertain(self):
        p=[[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]]
        self.assertEqual(A.crossing(np.array([0,0,-2]),np.array([0,0,2]),p),('crosses',.5))
        self.assertEqual(A.crossing(np.array([2,0,-2]),np.array([2,0,2]),p),('clear',None))
        self.assertEqual(A.crossing(np.array([1,0,-2]),np.array([1,0,2]),p),('uncertain',.5))
        self.assertEqual(A.crossing(np.array([0,0,0]),np.array([0,0,1]),p),('uncertain',0.))
        self.assertEqual(A.crossing(np.array([0,0,0]),np.array([1,0,0]),p),('uncertain',None))
        concave=[[-1,-1,0],[1,-1,0],[0,0,0],[1,1,0],[-1,1,0]]
        self.assertEqual(A.crossing(np.array([0,0,-2]),np.array([0,0,2]),concave),('uncertain',None))
    def test_declared_model_numeric_only(self):
        x=A.declared_relative_loss(2.,1.,[dict(loss_db_interval=[3.,5.])],[])
        self.assertAlmostEqual(x[0],9.020599913,places=8);self.assertAlmostEqual(x[1],11.020599913,places=8)
        self.assertIsNone(A.declared_relative_loss(.5,1.,[],[]))
        self.assertIsNone(A.declared_relative_loss(2.,1.,[],['unknown material']))
class Native(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        B.Tests.setUpClass();cls.rows=[]
        for p,st,m,sh,ed in B.Tests.rows:
            rigs={a:(Path(B.Tests.tmp.name)/x['path']).read_bytes() for a,x in m['skeletons'].items()}
            camera=A.CAM.solve_camera(st,m,width=160,height=120)
            feet=[q for q in ed['cues'] if q['kind']=='footstep'];second=next((q for q in feet[1:] if any(x['planned_role']=='OFF_CAMERA' for x in q['source_spatial_context']['shot_intersections'])),feet[1])
            req=dict(format=A.REQUEST,parents=A.pins(p,m,sh,camera,ed,rigs),cues=[feet[0]['id'],second['id']],listener=dict(kind='DECLARED_EDITORIAL_CAMERA_EYE_PROXY',purpose='Original numeric editorial perspective fixture; no physical listener'),model=None)
            cls.rows.append((p,m,sh,camera,ed,rigs,req))
    @classmethod
    def tearDownClass(cls):B.Tests.tearDownClass()
    def test_two_exact_native_geometry_proxies(self):
        for p,m,sh,cam,ed,rigs,req in self.rows:
            out=A.derive(p,m,sh,cam,ed,rigs,req);self.assertEqual(len(out['rows']),2);self.assertFalse(out['production_eligible'])
            for row in out['rows']:
                self.assertGreater(row['distance_m'],0);self.assertIsNone(row['measured_audibility']);self.assertIsNone(row['approved_mix_gain']);self.assertIsNone(row['declared_model_relative_loss_db_interval']);self.assertFalse(row['production_eligible'])
            self.assertEqual(out,A.derive(p,m,sh,cam,ed,rigs,req))
            print([(r['actor'],r['shot'],r['distance_m'],r['unknown_transmission_or_geometry']) for r in out['rows']])
    def test_exact_native_mutation_and_unknown_model(self):
        p,m,sh,cam,ed,rigs,req=self.rows[0]
        for fault in ('camera','source','cue','listener','foreign_loss'):
            c=copy.deepcopy(cam);e=copy.deepcopy(ed);r=copy.deepcopy(req)
            if fault=='camera':
                q=next(x for x in e['cues'] if x['id']==r['cues'][0]);i=q['native_i']
                row=next(x for ss in c['samples'].values() for x in ss if x['i']==i);row['eye_m'][0]+=.1
                r['parents']=A.pins(p,m,sh,c,e,rigs)
            elif fault=='source':
                q=next(x for x in e['cues'] if x['id']==r['cues'][0]);q['source_spatial_context']['actor']='forged';r['parents']=A.pins(p,m,sh,c,e,rigs)
            elif fault=='cue':r['cues']=['unknown']
            elif fault=='listener':r['listener']['kind']='implicit real ear'
            else:r['model']=dict(kind='AUTHOR_DECLARED_DIRECT_PATH_MODEL_NOT_MEASURED',reference_distance_m=1.,documentation='test metadata only',transmission=[dict(surface='foreign',object='foreign',material='stone',loss_db_interval=[0,1],document_sha256='0'*64)])
            with self.subTest(fault=fault),self.assertRaises(ValueError):A.derive(p,m,sh,c,e,rigs,r)
if __name__=='__main__':unittest.main()
