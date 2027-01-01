"""Two actual numeric source-jump inverse-envelope controls, no real approvals."""
import sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_force as fixture
from motion import grounded_jump_inverse_bounds as IB,layout_approved as AAG
class PureControls(unittest.TestCase):
    def test_reachable_chain_bound(self):
        parents={'root':None,'upper':'root','fore':'upper','hand':'fore','leg':'root'}
        offsets={'upper':[0.,1.,0.],'fore':[0.,.3,0.],'hand':[0.,.4,0.],'leg':[0.,-1.,0.]}
        self.assertAlmostEqual(IB.chain('hand','upper',parents,offsets),.7)
        self.assertEqual(IB.chain('upper','upper',parents,offsets),0.)
        self.assertIsNone(IB.chain('leg','upper',parents,offsets))
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.Tests.setUpClass();cls.addClassCleanup(fixture.Tests.doClassCleanups)
    def test_two_actual_rig_upper_body_only_target_envelopes(self):
        for m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig in fixture.Tests.controls:
            M=AAG.CEL.read(m.file('motion'));d=IB.exact_target(S,M,order,{cal['action']:cal},m.root);q=next(iter(d['jumps'].values()));print('actual upper-only inverse feasibility',q['status'],{k:v for k,v in q.items() if k not in ('outside','unrestricted_upper_body_candidate_frames','fixed_pelvis_and_lower_body_frames')},flush=True)
            self.assertFalse(d['production_release']);self.assertFalse(q['physical_force_approved']);self.assertFalse(q['articulated_pose_realized'])
            self.assertIn(q['status'],('UPPER_BODY_ONLY_TARGET_EXCLUDED','HOLD_TARGET_NOT_EXCLUDED_NO_INVERSE_POSE'))
            self.assertIn('pelvis',q['fixed_pelvis_and_lower_body_frames']);self.assertIn('Lankle',q['fixed_pelvis_and_lower_body_frames']);self.assertIn('chest',q['unrestricted_upper_body_candidate_frames'])
            self.assertEqual(q['excluded_ticks'],len(q['outside']))
            if q['outside']:self.assertGreater(q['max_outside_m'],0.);self.assertTrue(all(x['minimum_outside_m']>0. for x in q['outside']))
if __name__=='__main__':unittest.main(verbosity=2)
