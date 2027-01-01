"""Bounded physical-model numerical attempt only; no rendered or approved output."""
import sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_force as fixture
from motion import grounded_jump_upper_inverse as UI,layout_approved as AAG
from character import skeleton as SK
class PureControls(unittest.TestCase):
    def test_exact_source_phase_bounded_flex_basis(self):
        b=UI.basis(20,100,{'takeoff':[40,60],'flight':[60,75],'absorb':[75,90]})
        self.assertTrue(np.all(b>=0));self.assertTrue(np.array_equal(b[[0,-1]],np.zeros_like(b[[0,-1]])));self.assertLessEqual(b.sum(1).max(),1+1e-12)
        k='spine1';moves=SK.movements(k,SK.turn(k,{'flex':4.}))[0];d={a:np.full(3,v) for a,v in moves.items()}
        actual=UI.turns(k,d,np.array([-1.,0.,2.]));expect=np.stack([SK.turn(k,{**moves,'flex':moves['flex']+v}) for v in [-1.,0.,2.]])
        self.assertLess(np.max(np.abs(actual-expect)),1e-12)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.Tests.setUpClass();cls.addClassCleanup(fixture.Tests.doClassCleanups)
    def test_actual_two_source_upper_inverse_remeasurement(self):
        for m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig in fixture.Tests.controls:
            M=AAG.CEL.read(m.file('motion'));d=UI.attempt(S,M,order,{cal['action']:cal},m.root);q=d['result']
            print('actual bounded upper inverse',q['status'],{k:v for k,v in q.items() if k not in ('independent_force_model_failures','actual_flex_coefficients')},flush=True)
            self.assertFalse(d['production_release']);self.assertFalse(q['physical_force_approved']);self.assertFalse(q['actual_candidate_returned']);self.assertEqual(q['native_i'],[150,920]);self.assertGreater(q['optimization_evaluations'],0)
            self.assertLessEqual(q['candidate_residual_l2'],q['initial_residual_l2']+1e-6)
            if q['status'].startswith('NUMERIC_ARTICULATED'):self.assertFalse(q['independent_F3_failures']);self.assertTrue(q['independent_source_geometry_pass']);self.assertEqual(q['independent_force_model_failed_ticks'],0)
            else:self.assertTrue(q['independent_F3_failures'] or not q['independent_source_geometry_pass'] or q['independent_force_model_failed_ticks'])
if __name__=='__main__':unittest.main(verbosity=2)
