"""Actual 3D skeleton FK/IK numerical extension, no media. Synthetic seed
pose controls prove actual wrist trajectory, not physical grip acquisition."""
import sys,tempfile,unittest,copy
from pathlib import Path
import numpy as np
from f6_motion import numeric_skeleton
import vertical_pose as P
SK=P.SK

def fixture(root,morph,side):
    h=SK.load(numeric_skeleton(root,'tall' if morph==0 else 'small'));o=SK.load(numeric_skeleton(root,'small' if morph==0 else 'tall'))
    a=dict(root=dict(pos=[.15,1.,-.2],yaw=0,pitch=0,roll=0),**{side+'shoulder':dict(flex=35.,abd=15.,rot=10.),side+'elbow':dict(flex=70.,pron=5.),side+'wrist':dict(flex=3.,dev=2.)})
    b=dict(root=dict(pos=[.55,.95,.3],yaw=35 if morph else -15,pitch=0,roll=0),**{side+'shoulder':dict(flex=12.),side+'elbow':dict(flex=20.)})
    return h,o,P.serialize(h,a),P.serialize(o,b),side+'wrist_ring_front'

class Tests(unittest.TestCase):
    def test_two_morphologies_and_sides_native_fk_ik(self):
        with tempfile.TemporaryDirectory() as t:
            for morph,side in [(0,'L'),(1,'R')]:
                h,o,H,O,patch=fixture(Path(t),morph,side);J,F=P.exact_row(h,H);Q,U=P.exact_row(o,O);p=o.patch(patch,Q,U)['center'];w=J[side+'wrist'];rot=F[side+'wrist']
                u=np.linspace(0.,1.,49);y=-(.022 if morph else .035)*(10*u**3-15*u**4+6*u**5)
                rows=P.extend_rows(h,o,H,O,side,patch,y)
                self.assertEqual(len(rows),len(y))
                for (a,b),dy in zip(rows,y):
                    A,B=P.exact_row(h,a);C,D=P.exact_row(o,b)
                    self.assertLess(np.linalg.norm((A[side+'wrist']-o.patch(patch,C,D)['center'])-(w-p)),.00003)
                    self.assertLess(np.linalg.norm(B[side+'wrist']-rot),.0001)
                    for j in ('Lankle','Rankle','Ltoe','Rtoe'):
                        self.assertLess(np.linalg.norm(A[j]-J[j]),.00002)
                    for j in SK.JOINTS[1:]:
                        parent=SK.PARENT[j];self.assertAlmostEqual(np.linalg.norm(C[j]-C[parent]),o.length(j),places=6)
                self.assertGreater(np.linalg.norm(rows[-1][0]['joints'][side+'wrist']-np.asarray(w)),.02)
    def test_actual_strict_temporal_fk_not_physical_grip_pass(self):
        # Actual native articulated motion from new extension, measured by
        # original gates. A synthetic material transform is NOT a real grip
        # acquisition, and absent support/held body must remain a refusal.
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);h,o,H,O,patch=fixture(root,0,'L')
            u=np.linspace(0.,1.,97);y=-.035*(10*u**3-15*u**4+6*u**5);rows=P.extend_rows(h,o,H,O,'L',patch,y);n=len(rows)
            refs={w:dict(path=f'{k}.json',sha256=P.V.hashlib.sha256((root/f'{k}.json').read_bytes()).hexdigest(),species='human') for w,k in [('holder','tall'),('held','small')]}
            motion=dict(format='motion-3',version=1,hz=240,samples_n=n,basis='rh-yup-m',skeletons=refs,objects=[],surfaces=[],contacts=[],events=[],presence={w:[dict(i=[0,n-1],state='present',reason='synthetic native control')] for w in refs},samples=[dict(i=i,actors=dict(holder=a,held=b)) for i,(a,b) in enumerate(rows)])
            f=P.T.check(motion,base=root);fail=[(v['rule'],v['observed']) for v in f if v['verdict']=='FAIL']
            self.assertEqual(fail,[],fail)
            f=P.S.check(motion,base=root)+P.G.check(motion,base=root);self.assertTrue(any(v['verdict'] in ('FAIL','NEEDS REVIEW') for v in f))
            # Full FK translational jerk still fails the genuine temporal gate.
            q=motion['samples'][40]['actors']['held'];q['root']['p'][1]-=.3
            for p in q['joints'].values():p[1]-=.3
            f=P.T.check(motion,base=root);self.assertTrue(any(v['verdict']=='FAIL' for v in f))
    def test_unreachable_refused(self):
        with tempfile.TemporaryDirectory() as t:
            h,o,H,O,patch=fixture(Path(t),0,'L')
            with self.assertRaises(ValueError):P.extend_rows(h,o,H,O,'L',patch,[0.,-.1,-2.0])
    def test_nonmonotonic_and_stale_fk_refused(self):
        with tempfile.TemporaryDirectory() as t:
            h,o,H,O,patch=fixture(Path(t),0,'L')
            with self.assertRaises(ValueError):P.extend_rows(h,o,H,O,'L',patch,[0.,-.03,-.02])
            H['joints']['Lwrist'][1]+=.02
            with self.assertRaisesRegex(ValueError,'seed joints'):P.extend_rows(h,o,H,O,'L',patch,[0.,-.01])
    def test_unknown_material_anchor_refused(self):
        with tempfile.TemporaryDirectory() as t:
            h,o,H,O,patch=fixture(Path(t),0,'L')
            with self.assertRaisesRegex(ValueError,'valid hand/material'):P.extend_rows(h,o,H,O,'L','invented',[0.,-.01])
if __name__=='__main__':unittest.main(verbosity=2)
