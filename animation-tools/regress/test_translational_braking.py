import unittest,sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gates'))
from translational_braking import *
def fixture(mode='GROUND_HYPOTHESIS',role='source_run_stance_hypothesis',a=0.,field=(0,0,0),method='semi_implicit_state'):
 support=['Lfoot'] if mode=='GROUND_HYPOTHESIS' else []
 F=[];p=0.;v=0.
 for i in range(4):
  F.append(dict(frame=i,t=i/2,actors={'A':dict(p=[p,0,0],v=[v,0,0] if method=='semi_implicit_state' else None,field_point_m=[p,1,0],field_offset_m=[0,1,0],mode=mode,contact_role=role,support_features=support,claimed=None)}))
  v+=a/2;p+=v/2
 T=dict(format=TRAJ,draft_only=True,native_sha256='native',world_sha256='w',method=method,rate_hz=2,source_basis={'synthetic':True},actor_ids=['A'],samples=F)
 A=dict(format=ASSUME,draft_only=True,trajectory_sha256='t',world_sha256='w',native_sha256='native',coupling=.6,mu=.65,gravity=9.81,vertical_acceleration_basis='ZERO_COM_ACCEL_HYPOTHESIS',material_provisional=True,role_basis='native root translation proxy; articulated COM unresolved',actors={'A':'anonymous source role candidate'},force_bound_basis='coupled typed ambient field only; no extra hidden horizontal force')
 return T,A,lambda p,t:field
def run(T,A,F):return audit(T,A,F,'t','a','w','eng','pressure')
class Test(unittest.TestCase):
 def test_feasible_never_approval(self):
  R=run(*fixture(a=3.));self.assertEqual(R['status'],'NEEDS REVIEW');self.assertEqual(R['counts'],{'NEEDS REVIEW':3});self.assertEqual(R['unscored_boundary_actor_samples'],1)
 def test_ground_friction_exceeded(self):
  R=run(*fixture(a=10.));self.assertEqual(R['counts'],{'FAIL':3});self.assertIn('EXCEEDS_PROVISIONAL_GROUNDED_TRANSLATIONAL_FRICTION',R['rows'][0]['findings'])
 def test_air_field_only(self):
  R=run(*fixture(mode='AIR_HYPOTHESIS',role='source_run_flight_hypothesis',a=3.,field=(5,0,0)));self.assertEqual(R['status'],'NEEDS REVIEW');self.assertEqual(R['rows'][0]['normal_hypothesis_per_mass_mps2'],0)
 def test_air_traction_impossible(self):
  R=run(*fixture(mode='AIR_HYPOTHESIS',role='source_run_flight_hypothesis',a=3.,field=(0,0,0)));self.assertIn('AIR_HORIZONTAL_TRACTION_IMPOSSIBLE_UNDER_DECLARED_FIELD',R['rows'][0]['findings'])
 def test_ground_negative_normal(self):
  R=run(*fixture(a=0.,field=(0,20,0)));self.assertIn('GROUND_NORMAL_WOULD_REQUIRE_TENSION_UNDER_PROVISIONAL_COM',R['rows'][0]['findings'])
 def test_unknown_cannot_claim_support(self):
  t,a,f=fixture(mode='UNKNOWN',role='legacy_unknown');t['samples'][0]['actors']['A']['support_features']=['Lfoot']
  with self.assertRaisesRegex(ValueError,'unknown contact'):run(t,a,f)
 def test_hidden_air_support(self):
  t,a,f=fixture(mode='AIR_HYPOTHESIS',role='source_run_flight_hypothesis');t['samples'][0]['actors']['A']['support_features']=['Rfoot']
  with self.assertRaisesRegex(ValueError,'air cannot'):run(t,a,f)
 def test_phase_role_mismatch(self):
  with self.assertRaisesRegex(ValueError,'source role'):run(*fixture(mode='AIR_HYPOTHESIS',role='terminal_stance_hypothesis'))
 def test_exact_clock(self):
  t,a,f=fixture();t['samples'][2]['t']=1.3
  with self.assertRaisesRegex(ValueError,'clock'):run(t,a,f)
 def test_integration_disconnected(self):
  t,a,f=fixture();t['samples'][1]['actors']['A']['p']=[.1,0,0];t['samples'][1]['actors']['A']['field_point_m']=[.1,1,0]
  r=run(t,a,f);self.assertIn('ROOT_POSITION_INTEGRATION_MISMATCH',r['rows'][0]['findings'])
 def test_forged_force(self):
  t,a,f=fixture(a=3.);t['samples'][0]['actors']['A']['claimed']=dict(ambient_mps2=[9,0,0],normal_per_mass_mps2=9.81,traction_mps2=[0,0],net_horizontal_mps2=[0,0],friction_ratio=0)
  r=run(t,a,f);self.assertIn('TYPED_FIELD_CLAIM_MISMATCH',r['rows'][0]['findings']);self.assertIn('TRACTION_CLAIM_MISMATCH',r['rows'][0]['findings'])
 def test_world_and_assumption_pins(self):
  t,a,f=fixture();a['world_sha256']='wrong'
  with self.assertRaisesRegex(ValueError,'pins'):run(t,a,f)
 def test_no_hidden_force_override(self):
  t,a,f=fixture();a['force_bound_basis']='extra mysterious force'
  with self.assertRaisesRegex(ValueError,'unsupported force'):run(t,a,f)
 def test_field_position_detached(self):
  t,a,f=fixture();t['samples'][0]['actors']['A']['field_point_m']=[9,1,0]
  with self.assertRaisesRegex(ValueError,'detached'):run(t,a,f)
 def test_missing_actor(self):
  t,a,f=fixture();t['samples'][2]['actors']={}
  with self.assertRaisesRegex(ValueError,'actor sample'):run(t,a,f)
 def test_centered_boundaries_and_acceleration(self):
  t,a,f=fixture(a=4.,method='centered_position',mode='UNKNOWN',role='legacy_unknown');r=run(t,a,f);self.assertEqual(r['unscored_boundary_actor_samples'],2);self.assertEqual(len(r['rows']),2);self.assertAlmostEqual(r['rows'][0]['root_proxy_acceleration_mps2'][0],4.)
 def test_nonfinite_assumption(self):
  t,a,f=fixture();a['mu']=float('inf')
  with self.assertRaisesRegex(ValueError,'invalid provisional'):run(t,a,f)
 def test_root_vertical_sensitivity(self):
  t,a,f=fixture(a=3.,method='centered_position',mode='UNKNOWN',role='legacy_unknown')
  for i,s in enumerate(t['samples']):
   q=s['actors']['A'];y=-i*i*.4;q['p'][1]=y;q['field_point_m'][1]=1+y
  old=run(t,a,f);a['vertical_acceleration_basis']='ROOT_PROXY_AS_COM_HYPOTHESIS';new=run(t,a,f)
  self.assertGreater(new['rows'][0]['required_mu'],old['rows'][0]['required_mu']);self.assertEqual(old['status'],'NEEDS REVIEW')
if __name__=='__main__':unittest.main(verbosity=2)
