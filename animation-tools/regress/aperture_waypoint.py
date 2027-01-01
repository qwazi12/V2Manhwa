"""Unrelated actual source geometry and independent capsule controls."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from motion import aperture_waypoint as P, aperture_joint_bridge as B
from regress import aperture_joint_bridge as bridge_fixture
def fixture_cls():return bridge_fixture.Tests
from regress.aperture_stance import fixture,author
from regress.native_aperture import pin
from regress.f6_motion import numeric_skeleton
import numpy as np

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture_cls().setUpClass()
        f=fixture_cls()
        cls.args=(*f.f,f.a,f.prior,f.pp,f.rd,f.ready,f.rp,f.bd)
        cls.baseline=B.run(*cls.args,f.paths)
        cls.bp=pin('bridge',B.KIND,cls.baseline)
        cls.author=dict(format=P.FORMAT,authority='AUTHOR_BOUNDED_FREE_WAYPOINT_CANDIDATE',prior_bridge=cls.bp,source_ref='original fixture authored symmetric free approach offsets',side='L',max_abs_offset_deg=10.,options=[dict(numerator=1,denominator=2,offsets_deg={'Lshoulder':{'abd':x}}) for x in (-10.,10.)])
    @classmethod
    def tearDownClass(cls):fixture_cls().tearDownClass()
    def test_actual_bounded_gate(self):
        d=P.run(*self.args,self.baseline,self.bp,self.author,fixture_cls().paths)
        print('WAYPOINT GATE',d['status'],d['trials'],flush=True)
        self.assertEqual(self.baseline['faults'][0]['i'],176)
        self.assertIn('handle/Lforearm',self.baseline['faults'][0]['why'])
        self.assertEqual(d['prior_faults'],self.baseline['faults'])
        self.assertFalse(d['production_release'])
        self.assertTrue(all(x['option'] in self.author['options'] for x in d['trials']))
        if not d['chosen']:self.assertEqual(len(d['trials']),2);self.assertEqual(d['event_tracks'],[])
    def test_unrelated_lid_endpoint_hold(self):
        with tempfile.TemporaryDirectory() as t:
            f=fixture(0);a=author(0,f)
            d=B.S.run(*f,a,{'rig':numeric_skeleton(Path(t),'tall')})
            print('WAYPOINT LID',d['status'],len(d['search']['trials']),flush=True)
            # No free approach can rescue an impossible required endpoint.
            self.assertEqual(d['status'],'HOLD_NO_AUTHORED_STANCE_ENDPOINTS');self.assertEqual(len(d['search']['trials']),270)
    def test_scope_faults(self):
        P.validate(self.author,self.baseline,self.bp,fixture_cls().bd,'L')
        for k in ('side','pin','angle','fraction','digit','duplicate'):
            a=copy.deepcopy(self.author)
            if k=='side':a['side']='R'
            elif k=='pin':a['prior_bridge']['version']+=1
            elif k=='angle':a['options'][0]['offsets_deg']['Lshoulder']['abd']=31.
            elif k=='fraction':a['options'][0]['numerator']=0
            elif k=='digit':a['options'][0]['offsets_deg']={'Lindex1':{'flex':1.}}
            elif k=='duplicate':a['options'].append(a['options'][0])
            with self.subTest(k=k),self.assertRaises(ValueError):P.validate(a,self.baseline,self.bp,fixture_cls().bd,'L')
    def test_exact_free_phase_endpoint_and_clock(self):
        from regress.f6_vertical_pose import fixture as rig_fixture
        with tempfile.TemporaryDirectory() as t:
            sk,_,base,_,_=rig_fixture(Path(t),0,'L')
            end,_,_=B.READY.ready_row(sk,base,{'Lshoulder':{'abd':1.}})
            w=P.Waypoint(fixture_cls().bd,self.author['options'][0])
            life=dict(approach_i=10,close_i=50,open_i=80,withdraw_i=120)
            for tick,key in ((10,base),(50,end),(80,end),(120,base)):
                q,_,_=w.phase_pose(sk,base,'L',end,tick,life)
                self.assertEqual(q['root'],base['root'])
                for j,v in key['local'].items():
                    self.assertLess(B.angle_rad(v,q['local'][j]),1e-6)
            q,_,_=w.phase_pose(sk,base,'L',end,30,life)
            self.assertEqual(w.phase_ticks,{'approach':30,'withdraw':100})
            self.assertTrue(all(q['local'][j]==v for j,v in base['local'].items() if j not in B.arm_joints('L')))
            with self.assertRaises(ValueError):w.phase_pose(sk,base,'L',end,65,life)
    def test_independent_capsule_geometry(self):
        # Two differently shaped finite boxes. Straight mid-capsule crosses
        # both; explicitly displaced route has measured positive clearance.
        # Segment-distance endpoint Lipschitz bound proves its straight
        # subintervals, not just collision-free sampled points.
        for lo,hi in (([-.1,-.1,-.1],[.1,.1,.1]),([-.25,-.06,-.04],[.25,.06,.04])):
            solid=B.C.solid([(str(i),f) for i,f in enumerate(B.N.box_faces(lo,hi))],np.eye(3),np.zeros(3))
            radius=.02
            def cap(p):return np.asarray(p)+[0,0,-.02],np.asarray(p)+[0,0,.02]
            self.assertTrue(solid.capsule_hits(*cap([0,0,0]),radius,.001))
            pts=[[-.6,0,0],[-.6,.3,0],[.6,.3,0],[.6,0,0]]
            for p,q in zip(pts,pts[1:]):
                p=np.array(p);q=np.array(q)
                for i in range(20):
                    a=p+(q-p)*i/20;b=p+(q-p)*(i+1)/20
                    self.assertGreaterEqual(min(solid.segment_distance(*cap(a)),solid.segment_distance(*cap(b)))-radius+.001,np.linalg.norm(b-a)/2)
            # Direct path endpoints clear; actual midpoint is not.
            for z in (pts[0],pts[-1]):self.assertFalse(solid.capsule_hits(*cap(z),radius,.001))
class DirectHelperTests(unittest.TestCase):
    def test_internal_waypoint_guard(self):
        o=dict(numerator=1,denominator=2,offsets_deg={'Lshoulder':{'abd':10.}})
        P.check_option(o,'L',10.)
        for bad in ({'Rshoulder':{'abd':1.}},{'pelvis':{'rot':1.}},{'Lshoulder':{'abd':31.}},{'Lindex1':{'flex':1.}}):
            z=dict(o,offsets_deg=bad)
            with self.assertRaises(ValueError):P.check_option(z,'L',30.)
if __name__=='__main__':unittest.main(verbosity=2)
