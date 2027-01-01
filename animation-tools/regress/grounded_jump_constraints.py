"""Actual two source-native dynamics target controls; no media/physical approval."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_force as fixture
from motion import grounded_jump_constraints as GC,layout_approved as AAG
from motion.supported_posture import accel
class PureControls(unittest.TestCase):
    def test_exact_whole_jump_endpoint_impulse_and_caps(self):
        hz=240;C=np.zeros((9,3));C[:,1]=1.;C[4,1]+=9.81/(2*hz**2);A=accel(C,hz);H=np.zeros_like(C)
        ps=[]
        for side,x in (('L',.15),('R',-.15)):
            v=[[x-.1,0.,-.1],[x-.1,0.,.1],[x+.1,0.,.1],[x+.1,0.,-.1]]
            ps.append(dict(group=side,vertices=v,normal=[0.,1.,0.],capacity_N=1000.,pressure_Pa=100000.,mu=.65))
        patches={k:[] if k==4 else copy.deepcopy(ps) for k in range(1,8)}
        d=GC.model(C,A,H,patches,1,7,hz,70.,1.);self.assertIn('TARGET_FEASIBLE',d['status']);self.assertTrue(d['endpoint_COM_position_and_velocity_preserved']);self.assertLess(d['peak_COM_correction_m'],1e-8);self.assertFalse(d['articulated_pose_realized']);self.assertFalse(d['physical_force_approved'])
        self.assertEqual(d['rows'][3]['force_N'],[0.,0.,0.]);self.assertLess(np.linalg.norm(d['angular_impulse_residual_Nms']),1e-6)
        for p in patches.values():
            for q in p:q['capacity_N']=1.
        d=GC.model(C,A,H,patches,1,7,hz,70.,1.);self.assertEqual(d['status'],'HOLD_NECESSARY_DYNAMIC_TARGET_INFEASIBLE');self.assertEqual(d['rows'],[])
        bad=A.copy();bad[4,1]+=1
        with self.assertRaises(Exception):GC.model(C,bad,H,patches,1,7,hz,70.,1.)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.Tests.setUpClass();cls.addClassCleanup(fixture.Tests.doClassCleanups)
    def test_actual_two_source_localized_constraint_targets(self):
        for m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig in fixture.Tests.controls:
            M=AAG.CEL.read(m.file('motion'));d=GC.propose(S,M,order,{cal['action']:cal},m.root);q=next(iter(d['jumps'].values()))
            print('full native constrained necessary target',q['status'],{k:v for k,v in q.items() if k not in ('rows','limitations')},flush=True)
            self.assertFalse(d['production_release']);self.assertFalse(q['production_release']);self.assertFalse(q['articulated_pose_realized']);self.assertFalse(q['physical_force_approved'])
            self.assertFalse(q['pressure_cap_relaxed']);self.assertFalse(q['friction_relaxed']);self.assertFalse(q['normal_capacity_relaxed']);self.assertFalse(q['source_retimed'])
            if 'TARGET_FEASIBLE' in q['status']:
                self.assertEqual([r['i'] for r in q['rows']],list(range(q['native_i'][0],q['native_i'][1]+1)))
                self.assertTrue(q['endpoint_COM_position_and_velocity_preserved']);self.assertLess(np.linalg.norm(q['angular_impulse_residual_Nms']),1e-5)
                self.assertTrue(all(r['force_N']==[0.,0.,0.] and r['moment_about_COM_Nm']==[0.,0.,0.] for r in q['rows'] if r['support']=='SOURCE_EXACT_FREE_FLIGHT'))
            else:self.assertIn('HOLD_',q['status'])
if __name__=='__main__':unittest.main(verbosity=2)
