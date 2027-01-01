"""Generic actual fixed-contact articulated COM reaction and force path.
Optional slower edge/grip stress fixture (numeric only, no media).
"""
import math,tempfile,unittest,sys,copy,os
from pathlib import Path
import numpy as np
from f6_vertical_pose import fixture
import vertical_pose as P
import edge_ingress as E

class Tests(unittest.TestCase):
    def test_actual_load_response_two_morphologies(self):
        # Not a scene result: exact articulated response, fixed soles and
        # material anchor, two body morphologies/handedness.
        with tempfile.TemporaryDirectory() as t:
            for k,s in [(0,'L'),(1,'R')]:
                h,o,H,O,patch=fixture(Path(t),k,s);pose=P.angles(h,H)
                for a in 'LR':
                    pose[a+'hip'].update(flex=10.);pose[a+'knee'].update(flex=20.);pose[a+'ankle'].update(flex=-10.)
                H=P.serialize(h,pose);J,F=P.exact_row(h,H);Q,U=P.exact_row(o,O);C=P.SOL.mass_centre(J);m0=o.patch(patch,Q,U)['center'];v0=J[s+'wrist']-m0
                # Source-authored COM response differs from displaced held
                # body. The IK physically lowers pelvis and bends legs.
                u=np.linspace(0,1,49);f=10*u**3-15*u**4+6*u**5
                rows=P.extend_rows(h,o,H,O,s,patch,-.035*f,-.022*f)
                for (a,b),dy in zip(rows,-.022*f):
                    A,B=P.exact_row(h,a);X,Y=P.exact_row(o,b);m=o.patch(patch,X,Y)['center']
                    self.assertLess(np.linalg.norm(P.SOL.mass_centre(A)-(C+[0,dy,0])),.000005)
                    self.assertLess(np.linalg.norm(A[s+'wrist']-m-v0),.00003)
                    for hand in 'LR':
                        self.assertLess(np.linalg.norm(A[hand+'ankle']-J[hand+'ankle']),.00001)
                        self.assertLess(np.linalg.norm(B[hand+'ankle']-F[hand+'ankle']),.00005)
                dip=H['root']['p'][1]-rows[-1][0]['root']['p'][1]
                self.assertGreater(dip,.012)  # measured real reaction, not a claim
    def test_generic_force_integral_two_rates(self):
        for hz in (120,240,480):
            n=hz//5;T=n/hz;t=np.arange(n+1)/hz
            C=np.array([.2,1.03,.4]);v=np.array([.18,-.02,-.13]);a=np.array([-.1,-.4,.2]);p,A=E.force_path(C,v,a,T,.24,t)
            self.assertLess(np.linalg.norm(p[0]-C),1e-10)
            self.assertAlmostEqual(A(0),a[1],places=10);self.assertAlmostEqual(A(1),-E.S.G,places=10)
            self.assertAlmostEqual(v[1]+T*A.integ()(1.),.24,places=10)
            self.assertTrue(np.all(A(np.linspace(0,1,100))>=-E.S.G))
            self.assertLess(np.linalg.norm((3*p[-1,[0,2]]-4*p[-2,[0,2]]+p[-3,[0,2]])*hz/2),.003)
    def test_force_negative_support_refused(self):
        with self.assertRaises(ValueError):E.force_path(np.zeros(3),np.zeros(3),[0,-11,0],.2,.2,[0,.2])
        with self.assertRaisesRegex(ValueError,'exceeds explicit capacity'):E.force_path(np.zeros(3),np.zeros(3),np.zeros(3),.2,.2,[0,.2],9.81)
    def test_holder_accel_native_coverage(self):
        a=np.full(121,-.2);y=P.integrate_holder(a,240);self.assertAlmostEqual(y[-1],-.025,places=10)
        with self.assertRaises(ValueError):P.integrate_holder([0,float('nan')],240)
    @unittest.skipUnless(os.environ.get('RUN_EDGE_STRESS')=='1','optional full actual numerical stress (no media)')
    def test_actual_edge_stress_refuses_temporal_fault(self):
        # One reusable geometric stress, not a production story or tuned
        # accepted scene. Existing generic grasp route yields true material
        # acquisition and measured supported/ballistic ingress, but native
        # finger jerk must block the prefix.
        import f6_motion as F
        from f6_loaded_catch import scene
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s=scene();m,why=F.S.solve(s,{'tall':F.numeric_skeleton(p,'tall')});self.assertIsNotNone(m,why)
            path=p/'source.json';path.write_text(F.S.text(m));M=E.T.Motion(path)
            def surf(i,x0,x1,z0,z1):return dict(id=i,object='world',material='fixture',friction=dict(value=.7,source='synthetic test'),local=[[x0,0,z0],[x0,0,z1],[x1,0,z1],[x1,0,z0]])
            author=dict(format='edge-ingress-1',reference_sha256=M.sha,grip_id='grip_grip',push_i=486,leave_i=510,acquire_i=542,launch_v_y_mps=.22,push_normal_capacity_N=dict(value=3000.,evidence=dict(kind='synthetic',source='numeric push fixture only',sha256='1'*64)),foot_path=dict(lift_m=.17,advance_m=.26,advance_start_i=520,direction_xz=[1.,0.]),
                objects=[dict(id='world',static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])])],
                surfaces=[surf('holder-ground',-.2,.2,-.15,.2),surf('edge',-.25,.14,.43,.77)],
                surface_for={'helper':'holder-ground','receiver':'edge'})
            out,report=E.diagnostic_candidate(path,author);self.assertEqual(report['last_support'],(515,'edge'));self.assertAlmostEqual(report['incoming_velocity_y_mps'],-1.088,places=3)
            self.assertFalse(report['usable_prefix']);self.assertFalse(report['production_approved'])
            self.assertTrue(any(f['rule']=='TMP-06' for f in report['strict_f3']['failed']))
            self.assertTrue(all(not f['rule'].startswith(('SUP','GRP')) for f in report['strict_f3']['failed']))
            with self.assertRaisesRegex(ValueError,'strict native F3 refuses'):E.prepare(path,author)

if __name__=='__main__':unittest.main(verbosity=2)
