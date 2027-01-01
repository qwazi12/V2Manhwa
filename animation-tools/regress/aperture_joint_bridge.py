"""Actual gate-source ready arm and bounded C2 bridge numeric rerun."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from motion import aperture_joint_bridge as B
from regress.aperture_stance import fixture,author
from regress.native_aperture import pin
from regress.f6_motion import numeric_skeleton
import numpy as np
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.f=fixture(1);cls.a=author(1,cls.f);cls.a.update(positions_xz_m=[[.22,.38]],facings_deg=[45.],allowed_handle_faces=[6])
        cls.paths={'rig':numeric_skeleton(Path(cls.tmp.name),'small')};cls.prior=B.S.run(*cls.f,cls.a,cls.paths);cls.pp=pin('prior',B.S.KIND,cls.prior)
        cls.rd=dict(format=B.READY.AUTHOR,authority='AUTHOR_BOUNDED_INITIAL_READY_ARM_CANDIDATE',prior_stance=cls.pp,actor=cls.a['actor'],target=cls.a['target'],side='L',near_event=cls.a['near_event'],near_source=cls.a['near_source'],source_ref='original fixture ready pose',joint_offsets_deg=[{'Lshoulder':{'abd':1.}}],max_abs_offset_deg=1.)
        cls.ready=B.READY.run(*cls.f,cls.a,cls.prior,cls.pp,cls.rd,cls.paths);cls.rp=pin('ready',B.READY.KIND,cls.ready)
        cls.bd=dict(format=B.AUTHOR,authority='AUTHOR_BOUNDED_FREE_REACH_PATH_CANDIDATE',prior_ready=cls.rp,policy='QUINTIC_JOINT_SPACE_FREE_APPROACH_WITHDRAW_ONLY',source_ref='original fixture smooth authored free reach',max_joint_speed_deg_s=1200.,max_joint_accel_deg_s2=30000.)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_source_bridge_scope(self):
        self.assertEqual(self.ready['status'],'HOLD_ACTUAL_COUPLED_PATH')
        B.author_scope(self.ready,self.rp,self.rd,self.bd)
        for k in ('prior','policy','speed'):
            a=copy.deepcopy(self.bd)
            if k=='prior':a['prior_ready']['version']=2
            elif k=='policy':a['policy']='unbounded'
            else:a['max_joint_speed_deg_s']=-1
            with self.assertRaises(ValueError):B.author_scope(self.ready,self.rp,self.rd,a)
        self.assertFalse(B.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):B.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
    def test_actual_coupled_joint_bridge(self):
        d=B.run(*self.f,self.a,self.prior,self.pp,self.rd,self.ready,self.rp,self.bd,self.paths)
        print('BRIDGE',d['status'],d['faults'],flush=True)
        self.assertFalse(d['production_release']);self.assertFalse(d['physical_force_approved']);self.assertEqual(d['prior_failure'],self.ready['coupled_attempt']['faults'])
        if d['status']=='HOLD_ACTUAL_BRIDGE_PATH':
            self.assertTrue(d['faults']);self.assertFalse(d['event_tracks'])
            self.assertEqual(d['faults'][0]['i'],176);self.assertIn('handle/Lforearm',d['faults'][0]['why'])
            self.assertGreater(d['faults'][0]['evidence']['subdivisions'],0)
            self.assertIsNotNone(d['faults'][0]['evidence']['first_conservative_bound_failure'])
        else:self.assertEqual(len(d['event_tracks']),2);self.assertTrue(all(q['continuous_numeric_intervals_checked']>0 for q in d['event_tracks']))
    def test_rotation_bound(self):
        from regress.f6_vertical_pose import fixture
        with tempfile.TemporaryDirectory() as t:
            sk,_,base,_,_=fixture(Path(t),0,'L');side='L'
            end,_,_=B.READY.ready_row(sk,base,{'Lshoulder':{'abd':1.0}})
            br=B.Bridge(self.bd);q,J,F=br.pose(sk,base,side,end,.5)
            self.assertEqual(q['root'],base['root']);self.assertTrue(all(q['local'][j]==v for j,v in base['local'].items() if j not in B.arm_joints(side)))
            g=sk.parts['Lforearm'];a0,A0=B.C.V.exact_row(sk,base);p0=a0[g['frame']]+A0[g['frame']]@np.asarray(g['b']);p1=J[g['frame']]+F[g['frame']]@np.asarray(g['b'])
            self.assertLessEqual(float(np.linalg.norm(p1-p0)),B.displacement_bounds(sk,base,end,g)/2+1e-7)
    def test_exact_rigid_midpoint_and_bound(self):
        f=[(str(i),x) for i,x in enumerate(B.N.box_faces([-.2,0.,-.1],[.2,.4,.1]))]
        A0=B.C.solid(f,np.eye(3),np.zeros(3));R=B.SK.root_matrix(35.);B0=B.C.solid(f,R,np.array([.03,.01,0.]))
        mid=B.midpoint_solids([('box',A0)],[('box',B0)])[0][1]
        va=np.asarray([p for f in A0.faces for p in f.points]);vm=np.asarray([p for f in mid.faces for p in f.points])
        self.assertLessEqual(float(np.max(np.linalg.norm(vm-va,axis=1))),B.solid_motion_bound(A0,B0)/2+1e-7)
        self.assertTrue(np.allclose(np.linalg.norm(vm[:,None]-vm[None,:],axis=2),np.linalg.norm(va[:,None]-va[None,:],axis=2)))
if __name__=='__main__':unittest.main(verbosity=2)
