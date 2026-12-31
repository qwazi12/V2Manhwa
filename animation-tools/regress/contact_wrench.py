import copy,pathlib,sys,unittest,hashlib
import numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'world'))
from contact_wrench import evaluate_frame,evaluate_candidates
REF={'path':'synthetic-test-fixture','sha256':hashlib.sha256(b'synthetic-test-fixture').hexdigest()}
E={'status':'VERIFIED','refs':[REF]}
def evidence(r):return r==REF
def body():return {'mass_kg':[60,60],'principal_inertia_kg_m2':[[5,5],[8,8],[6,6]],'mass_evidence':E,'inertia_evidence':E}
def support(feature='foot',phase='p1',center=0,mu=.65,maxN=1000):
 v=[[center-.1,0,-.1],[center+.1,0,-.1],[center+.1,0,.1],[center-.1,0,.1]]
 return {'feature':feature,'phase_id':phase,'mode':'FIXED','observed_vertices_m':v,'anchor_vertices_m':copy.deepcopy(v),'normal_world':[0,1,0],'mu':mu,'normal_load_N':[0,maxN],'geometry_evidence':E,'load_evidence':E}
def frame(n=0,contacts=None):
 return {'frame':n,'actual_com_world_m':[0,1,0],'com_accel_world_mps2':[0,0,0],'gravity_world_mps2':[0,-9.81,0],'external_accel_world_mps2':[0,0,0],'angular_momentum_rate_world_Nm':[[0,0]]*3,'external_torque_world_Nm':[[0,0]]*3,'com_evidence':E,'external_force_evidence':E,'angular_momentum_evidence':E,'external_torque_evidence':E,'supports':[support()] if contacts is None else contacts,'feature_modes':{'foot':'FIXED'} if contacts is None else {'foot':'FIXED'} if contacts else {'foot':'SWING'}}
def ev(f,b=None):return evaluate_frame(f,b or body(),evidence_check=evidence)
class Cases(unittest.TestCase):
 def test_static_patch(self):
  r=ev(frame());self.assertEqual(r['mathematical_status'],'ROBUST_FEASIBLE_CONDITIONAL');self.assertFalse(r['approved']);self.assertAlmostEqual(r['existential_witness']['contact_witnesses'][0]['normal_N'],588.6)
 def test_outside_patch_no_torque(self):
  f=frame();f['actual_com_world_m']=[.4,1,0];r=ev(f);self.assertEqual(r['mathematical_status'],'INFEASIBLE_OVER_DECLARED_INTERVAL')
 def test_angular_momentum_changes_result(self):
  f=frame();f['actual_com_world_m']=[.4,1,0];f['angular_momentum_rate_world_Nm']=[[0,0],[0,0],[-235.44,-235.44]]
  self.assertEqual(ev(f)['mathematical_status'],'ROBUST_FEASIBLE_CONDITIONAL')
 def test_airborne_ballistic(self):
  f=frame(contacts=[]);f['com_accel_world_mps2']=[0,-9.81,0];self.assertEqual(ev(f)['mathematical_status'],'ROBUST_FEASIBLE_CONDITIONAL')
  f['angular_momentum_rate_world_Nm']=[[1,1],[0,0],[0,0]];self.assertEqual(ev(f)['mathematical_status'],'INFEASIBLE_OVER_DECLARED_INTERVAL')
 def test_frozen_airborne(self):
  self.assertEqual(ev(frame(contacts=[]))['mathematical_status'],'INFEASIBLE_OVER_DECLARED_INTERVAL')
 def test_traction_limit(self):
  f=frame();f['com_accel_world_mps2']=[7,0,0];self.assertEqual(ev(f)['mathematical_status'],'INFEASIBLE_OVER_DECLARED_INTERVAL')
 def test_normal_limit(self):
  self.assertEqual(ev(frame(contacts=[support(maxN=500)]))['mathematical_status'],'INFEASIBLE_OVER_DECLARED_INTERVAL')
 def test_mass_interval_robust(self):
  b=body();b['mass_kg']=[50,65];r=ev(frame(),b);self.assertEqual(r['mathematical_status'],'ROBUST_FEASIBLE_CONDITIONAL');self.assertEqual(r['tested_corners'],2)
 def test_interval_possible_not_robust(self):
  b=body();b['mass_kg']=[50,80];r=ev(frame(contacts=[support(maxN=600)]),b);self.assertEqual(r['mathematical_status'],'POSSIBLE_NOT_ROBUST');self.assertTrue(r['existential_witness']['feasible'])
 def test_torque_interval_interior_existential(self):
  f=frame();f['angular_momentum_rate_world_Nm']=[[0,0],[0,0],[-100,100]]
  r=ev(f);self.assertEqual(r['mathematical_status'],'POSSIBLE_NOT_ROBUST');self.assertTrue(r['existential_witness']['feasible'])
 def test_missing_inertia(self):
  b=body();del b['principal_inertia_kg_m2'];self.assertEqual(ev(frame(),b)['status'],'UNKNOWN_MISSING_REQUIRED_INPUT')
 def test_untrusted_verified_is_unknown(self):
  r=evaluate_frame(frame(),body());self.assertEqual(r['status'],'UNKNOWN_OR_PROVISIONAL');self.assertTrue(r['existential_witness']['feasible'])
 def test_provisional_reference_not_approval(self):
  f=frame();f['angular_momentum_evidence']={'status':'PROVISIONAL','refs':[REF]};r=ev(f);self.assertEqual(r['status'],'UNKNOWN_OR_PROVISIONAL');self.assertFalse(r['angular_model_approved'])
 def test_detached_support(self):
  f=frame();f['supports'][0]['observed_vertices_m'][0][0]+=.02;self.assertEqual(ev(f)['status'],'FAIL_INPUT_CONTRACT')
 def test_concave_support_rejected(self):
  f=frame();v=[[0,0,0],[1,0,0],[.4,0,.2],[1,0,1],[0,0,1]];f['supports'][0]['observed_vertices_m']=v;f['supports'][0]['anchor_vertices_m']=copy.deepcopy(v)
  self.assertEqual(ev(f)['status'],'FAIL_INPUT_CONTRACT')
 def test_timing_candidate_different_site(self):
  a=frame();a['actual_com_world_m']=[.4,1,0]
  b=frame(contacts=[support(center=.4)]);b['actual_com_world_m']=[.4,1,0]
  out=evaluate_candidates([{'id':'a','features':['foot'],'fps':24,'frames':[a]},{'id':'b','features':['foot'],'fps':24,'frames':[b]}],body(),evidence_check=evidence)
  self.assertEqual(out['candidates'][0]['status'],'BLOCKED_OR_UNKNOWN');self.assertEqual(out['candidates'][1]['status'],'NEEDS_REVIEW_NUMERIC_SEQUENCE');self.assertIsNone(out['selected_candidate'])
 def test_fixed_support_site_cannot_slide(self):
  a=frame(0);b=frame(1,contacts=[support(center=.04)])
  r=evaluate_candidates([{'id':'a','features':['foot'],'fps':24,'frames':[a,b]}],body(),evidence_check=evidence)
  self.assertEqual(r['candidates'][0]['status'],'FAIL_INPUT_CONTRACT')
 def test_release_new_site_allowed(self):
  a=frame(0);b=frame(1,contacts=[]);b['com_accel_world_mps2']=[0,-9.81,0];c=frame(2,contacts=[support(center=.04,phase='p2')]);c['actual_com_world_m']=[0,1-9.81/576,0]
  r=evaluate_candidates([{'id':'a','features':['foot'],'fps':24,'frames':[a,b,c]}],body(),evidence_check=evidence)
  self.assertEqual(r['candidates'][0]['status'],'NEEDS_REVIEW_NUMERIC_SEQUENCE')
 def test_backdated_phase_id(self):
  a=frame(0);b=frame(1,contacts=[]);b['com_accel_world_mps2']=[0,-9.81,0];c=frame(2,contacts=[support()]);c['actual_com_world_m']=[0,1-9.81/576,0]
  r=evaluate_candidates([{'id':'a','features':['foot'],'fps':24,'frames':[a,b,c]}],body(),evidence_check=evidence)
  self.assertEqual(r['candidates'][0]['status'],'FAIL_INPUT_CONTRACT')
 def test_budget(self):
  b=body();b['mass_kg']=[50,60];r=evaluate_frame(frame(),b,evidence_check=evidence,max_lp_calls=1);self.assertEqual(r['mathematical_status'],'UNKNOWN_BUDGET');self.assertFalse(r['approved'])
 def test_false_acceleration_sequence(self):
  a=frame(0);b=frame(1);c=frame(2);b['com_accel_world_mps2']=[1,0,0]
  r=evaluate_candidates([{'id':'a','features':['foot'],'fps':24,'frames':[a,b,c]}],body(),evidence_check=evidence)
  self.assertEqual(r['candidates'][0]['status'],'FAIL_INPUT_CONTRACT')
if __name__=='__main__':unittest.main()
