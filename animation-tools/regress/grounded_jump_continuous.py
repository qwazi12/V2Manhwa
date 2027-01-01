"""Continuous reduced-control source jump diagnostics, actual numeric tests."""
import copy,sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_force as fixture
from motion import grounded_jump_continuous as CC,layout_approved as AAG
class PureControls(unittest.TestCase):
    def test_exact_source_phase_and_hard_pressure_residual(self):
        b,probes=CC.phase_basis(20,100,{'takeoff':[40,60],'flight':[60,75],'absorb':[75,90]},240)
        self.assertTrue(np.array_equal(b[[0,-1]],np.zeros_like(b[[0,-1]])));self.assertLessEqual(b.sum(1).max(),1+1e-12);self.assertEqual(probes[0],20);self.assertEqual(probes[-1],100)
        C=np.zeros((9,3));C[:,1]=1.;A=np.zeros_like(C);H=np.zeros_like(C);E=np.zeros(9)
        B=np.zeros((7,1));resp=tuple(np.zeros((7,3,6)) for _ in range(4));lo=np.zeros(6);hi=np.zeros(6)
        ps=[]
        for side,x in (('L',.15),('R',-.15)):
            z=[[x-.1,0.,-.1],[x-.1,0.,.1],[x+.1,0.,.1],[x+.1,0.,-.1]];ps.append(dict(group=side,vertices=z,normal=[0.,1.,0.],capacity_N=1000.,pressure_Pa=100000.,mu=.65))
        patches={k:copy.deepcopy(ps) for k in range(1,8)}
        d=CC.controls_lp(C,A,H,E,A,resp,B,patches,1,7,240,70.,1.,lo,hi);self.assertEqual(d['status'],'LINEARIZED_ZERO_RESIDUAL_CANDIDATE');self.assertTrue(d['pressure_caps_unchanged'])
        for p in patches.values():
            for q in p:q['capacity_N']=1.
        d=CC.controls_lp(C,A,H,E,A,resp,B,patches,1,7,240,70.,1.,lo,hi);self.assertEqual(d['status'],'LINEARIZED_NONZERO_RESIDUAL_DIAGNOSTIC_CANDIDATE');self.assertGreater(d['minimum_normalized_residual'],.9);self.assertTrue(d['pressure_caps_unchanged'])
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.Tests.setUpClass();cls.addClassCleanup(fixture.Tests.doClassCleanups)
    def test_actual_two_source_continuous_control_remeasurement(self):
        for m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig in fixture.Tests.controls:
            M=AAG.CEL.read(m.file('motion'));d=CC.attempt(S,M,order,{cal['action']:cal},m.root)
            compact={k:v for k,v in d.items() if k not in ('actual_FK_probe_evidence','independent_force_model_failures','independent_F3_failures','actual_ankle_IK_failed_ticks')}
            print('continuous whole body source control',compact,'actual IK fail',len(d.get('actual_ankle_IK_failed_ticks',[])),d.get('actual_ankle_IK_failed_ticks',[])[:2],'F3',len(d.get('independent_F3_failures',[])),d.get('independent_F3_failures',[])[:2],'force',len(d.get('independent_force_model_failures',[])),d.get('independent_force_model_failures',[])[:2],flush=True)
            self.assertFalse(d['production_release']);self.assertFalse(d['physical_force_approved']);self.assertFalse(d['pressure_cap_relaxed']);self.assertFalse(d['friction_relaxed']);self.assertFalse(d['source_retimed']);self.assertFalse(d['actual_candidate_returned'])
            self.assertEqual(d['native_i'],[150,920]);self.assertGreater(d['source_phase_control_coefficients'],0);self.assertTrue(d['actual_FK_probe_evidence'])
            if d['status'].startswith('NUMERIC_CONTINUOUS'):self.assertTrue(d['independent_force_model_feasible']);self.assertTrue(d['independent_source_geometry_pass']);self.assertFalse(d['independent_F3_failures']);self.assertLessEqual(max(d['material_sole_max_drift_m'].values()),1e-5)
            else:self.assertIn('HOLD_',d['status'])
if __name__=='__main__':unittest.main(verbosity=2)
