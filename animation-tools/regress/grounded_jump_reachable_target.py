"""Exact sphere-constrained necessary target, pure/actual numeric tests only."""
import copy,sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_force as fixture
from motion import grounded_jump_constraints as GC,layout_approved as AAG
from motion.supported_posture import accel
class PureControls(unittest.TestCase):
    def test_reachable_ballistic_and_outer_relaxation_infeasible(self):
        hz=240;C=np.zeros((9,3));C[:,1]=1.;C[4,1]+=9.81/(2*hz**2);A=accel(C,hz);H=np.zeros_like(C)
        ps=[]
        for side,x in (('L',.15),('R',-.15)):
            v=[[x-.1,0.,-.1],[x-.1,0.,.1],[x+.1,0.,.1],[x+.1,0.,-.1]]
            ps.append(dict(group=side,vertices=v,normal=[0.,1.,0.],capacity_N=1000.,pressure_Pa=100000.,mu=.65))
        patches={k:[] if k==4 else copy.deepcopy(ps) for k in range(1,8)}
        d=GC.model(C,A,H,patches,1,7,hz,70.,1.,reachable=(C.copy(),.001,0.))
        self.assertEqual(d['status'],'NECESSARY_DYNAMIC_TARGET_FEASIBLE_IK_AND_PHYSICS_HELD');self.assertTrue(d['fixed_lower_body_reachable_outer_sphere']);self.assertLessEqual(d['max_reach_sphere_numerical_residual_m'],1e-9);self.assertFalse(d['articulated_pose_realized'])
        self.assertTrue(d['reach_search_trace']);self.assertGreater(d['outer_planes'],0)
        # Static original COM, actual required zero-force flight at center.
        # The tiny exact sphere cannot satisfy the required central second
        # difference, so even the outer halfspace relaxation is infeasible.
        C[:,1]=1.;A=accel(C,hz)
        d=GC.model(C,A,H,patches,1,7,hz,70.,1.,reachable=(C.copy(),1e-7,0.))
        self.assertEqual(d['status'],'HOLD_FIXED_LOWER_BODY_OUTER_RELAXATION_NUMERICALLY_INFEASIBLE');self.assertEqual(d['rows'],[]);self.assertEqual(d['solver_status'],2);self.assertFalse(d['pressure_cap_relaxed'])
        bad=C.copy();bad[2,0]=.1
        with self.assertRaises(Exception):GC.model(C,A,H,patches,1,7,hz,70.,1.,reachable=(bad,.001,0.))
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.Tests.setUpClass();cls.addClassCleanup(fixture.Tests.doClassCleanups)
    def test_actual_two_source_reachable_target(self):
        for m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig in fixture.Tests.controls:
            M=AAG.CEL.read(m.file('motion'));doc=GC.propose(S,M,order,{cal['action']:cal},m.root,upper_only=True);q=next(iter(doc['jumps'].values()))
            self.assertTrue(doc['upper_only']);self.assertTrue(q['fixed_lower_body_reachable_outer_sphere']);self.assertFalse(q['pressure_cap_relaxed']);self.assertFalse(q['friction_relaxed']);self.assertFalse(q['normal_capacity_relaxed']);self.assertFalse(q['source_retimed']);self.assertFalse(q['physical_force_approved']);self.assertFalse(q['articulated_pose_realized'])
            print('actual source reachable constraint target',q['status'],{k:v for k,v in q.items() if k not in ('rows','limitations')},flush=True)
            if q['status']=='NECESSARY_DYNAMIC_TARGET_FEASIBLE_IK_AND_PHYSICS_HELD':
                self.assertLessEqual(q['max_reach_sphere_numerical_residual_m'],1e-9);self.assertEqual(len(q['rows']),771);self.assertTrue(q['endpoint_COM_position_and_velocity_preserved']);self.assertLess(np.linalg.norm(q['angular_impulse_residual_Nms']),1e-5)
            else:self.assertIn(q['status'],('HOLD_FIXED_LOWER_BODY_OUTER_RELAXATION_NUMERICALLY_INFEASIBLE','HOLD_REACHABLE_OPTIMIZER_UNRESOLVED'));self.assertEqual(q['rows'],[])
if __name__=='__main__':unittest.main(verbosity=2)
