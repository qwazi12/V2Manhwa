"""Actual source dual-COM/sole inverse dynamic attempted controls; no media."""
import sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_force as fixture
from motion import grounded_jump_coupled_inverse as CI,layout_approved as AAG
class PureControls(unittest.TestCase):
    def test_actual_bounded_newton_positive_and_unresolved(self):
        def f(x):return np.array([x[0]+2*x[1]-.5,x[0]-x[1]-.2]),x.copy()
        x,p,r,st=CI.damped(f,np.zeros(2),np.array([-1.,-1.]),np.array([1.,1.]))
        self.assertEqual(st['status'],'DUAL_COM_IK_NUMERIC_TARGET_MET');self.assertLess(np.max(np.abs(r)),1e-6)
        x,p,r,st=CI.damped(f,np.zeros(2),np.array([-.01,-.01]),np.array([.01,.01]))
        self.assertEqual(st['status'],'HOLD_DUAL_COM_LOCAL_IK_UNRESOLVED');self.assertGreater(np.max(np.abs(r)),1e-6)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.Tests.setUpClass();cls.addClassCleanup(fixture.Tests.doClassCleanups)
    def test_two_actual_source_coupled_inverse_remeasure(self):
        for m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig in fixture.Tests.controls:
            M=AAG.CEL.read(m.file('motion'));d=CI.attempt(S,M,order,{cal['action']:cal},m.root)
            compact={k:v for k,v in d.items() if k not in ('actual_root_flex_progress','actual_dual_COM_local_unresolved_ticks','independent_force_model_failures','independent_F3_failures')}
            print('coupled inverse independently remeasured',compact,'unresolved',len(d['actual_dual_COM_local_unresolved_ticks']),d['actual_dual_COM_local_unresolved_ticks'][:2],'F3',len(d['independent_F3_failures']),d['independent_F3_failures'][:2],'force',len(d['independent_force_model_failures']),d['independent_force_model_failures'][:2],flush=True)
            self.assertFalse(d['production_release']);self.assertFalse(d['physical_force_approved']);self.assertFalse(d['actual_candidate_returned']);self.assertFalse(d['pressure_cap_relaxed']);self.assertFalse(d['friction_relaxed']);self.assertFalse(d['source_retimed'])
            self.assertEqual(d['native_i'],[150,920]);self.assertGreater(d['actual_dual_COM_solved_ticks']+len(d['actual_dual_COM_local_unresolved_ticks']),0)
            if d['status'].startswith('NUMERIC_COUPLED_CANDIDATE'):self.assertFalse(d['independent_F3_failures']);self.assertTrue(d['independent_source_geometry_pass']);self.assertTrue(d['independent_force_model_feasible']);self.assertFalse(d['actual_dual_COM_local_unresolved_ticks']);self.assertLessEqual(max(d['material_sole_max_drift_m'].values()),1e-5)
            else:self.assertIn('HOLD_',d['status'])
if __name__=='__main__':unittest.main(verbosity=2)
