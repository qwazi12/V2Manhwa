"""Numeric actual rig/source and independent mark controls; no media."""
import sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'gates')]
import numpy as np
from finish import final_feature_temporal as T,face_hand_proof as F,production_cels as PC
from f_rendered_visible_ownership import rig,camera
from gates.rendered import landmark_limit
from motion import worker as W

class Tests(unittest.TestCase):
    def test_two_source_held_marks_nonshared_ticks(self):
        for shape,actor,side,rate in [('tall','station-clerk','L',48),('small','harbor-sailor','R',60)]:
            P,_,J=rig(shape,actor,side+'hand');k=side+'index4';M=camera(J[k]);p=F.px(M,J[k],80,80).tolist();step=240//rate
            # Actual independent marks remain individually plausible under
            # existing 1080p per-joint tolerance, yet drift on identical art.
            self.assertGreater(landmark_limit(k,1080),4.)
            def frame(n,delta,*,new=False,hidden=False,view=False,eye=True):
                a=dict(actor=actor,drawn_i=step*n if new else 0,pose_sha256='a'*64,projection_sha256='c'*64 if view else 'b'*64,projected_hand_joints={k:p},face=dict(visible=eye,eye_visible=eye,view='front',expression='relief',eyes='open'),hands=[dict(side=side,joints=dict(visible={} if hidden else {k:[p[0]+delta,p[1]]}))]);raw=dict(face=dict(eye_marks={'L':[40.+delta,35.]}) if eye else {})
                return dict(clock=dict(fps=[rate,1],frame=n,i=n*step,shot='s'),features=[T.capture(a,raw)])
            self.assertEqual(T.temporal([frame(1,0),frame(2,1)])['checked_held_marks'],2)
            with self.assertRaisesRegex(PC.Hold,'held source eye/hand mark jumps'):T.temporal([frame(1,0),frame(2,4)])
            with self.assertRaisesRegex(PC.Hold,'accumulates drift'):T.temporal([frame(j,d) for j,d in enumerate([0,1.5,3.,4.5])])
            self.assertEqual(T.temporal([frame(1,0),frame(2,4,new=True)])['checked_held_marks'],0)
            self.assertEqual(T.temporal([frame(1,0),frame(2,4,hidden=True,eye=False)])['checked_held_marks'],0)
            self.assertEqual(T.temporal([frame(1,0,eye=False),frame(2,0,view=True,eye=False)])['source_joint_camera_transports'],1)
            with self.assertRaisesRegex(PC.Hold,'changed camera lacks qualified local point transport'):T.temporal([frame(1,0),frame(2,0,view=True)])
            with self.assertRaisesRegex(PC.Hold,'changed camera lacks qualified local point transport'):T.temporal([frame(1,0,eye=False),frame(2,2,view=True,eye=False)])
if __name__=='__main__':unittest.main()
