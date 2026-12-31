import copy,json,math,pathlib,sys,tempfile,unittest
import numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'world'))
from articulated_dynamics import estimate,load_model,sha,estimate_pinned
def model():
 return {'format':'provisional-axisymmetric-body-model-1','types':{'rod':{'mass_fraction':[1,1],'com_fraction':[.5,.5],'k_perpendicular_length':[.3,.3],'k_axial_length':[.1,.1]}}}
def contract():
 return {'status':'PROVISIONAL_REVIEW_REQUIRED','fps':24,'mass_interval_kg':[50,80],'segments':[{'id':'rod','type':'rod','length_m':[2,2],'position_sample_error_m':0.,'axis_sample_error_rad':0.,'axial_rate_bound_rad_s':0.,'axial_accel_bound_rad_s2':0.}]}
def samples(fn,n=9):
 a=[]
 for k in range(n):
  t=k/24;p,d=fn(t);a.append({'frame':k,'time_s':t,'continuous_world_from_previous':k>0,'segments':{'rod':{'proximal_world_m':list(p),'distal_world_m':list(d)}}})
 return a
class Tests(unittest.TestCase):
 def test_static(self):
  f=samples(lambda t:([0,0,0],[2,0,0]));r=estimate(model(),contract(),f)['rows'][4];self.assertTrue(np.allclose(r['nominal_com_world_m'],[1,0,0]));self.assertTrue(np.allclose(r['nominal_Hdot_total_zero_axial_baseline_per_kg'],0));self.assertFalse(r['approved'])
 def test_rotation_constant(self):
  fn=lambda t:(-np.array([math.cos(t),math.sin(t),0]),np.array([math.cos(t),math.sin(t),0]))
  r=estimate(model(),contract(),samples(fn))['rows'][4];self.assertAlmostEqual(r['nominal_spin_H_transverse_per_kg'][2],.36,delta=.001);self.assertLess(np.linalg.norm(r['nominal_Hdot_transverse_spin_per_kg']),1e-6)
 def test_rotation_angular_acceleration(self):
  fn=lambda t:(-np.array([math.cos(t*t),math.sin(t*t),0]),np.array([math.cos(t*t),math.sin(t*t),0]))
  r=estimate(model(),contract(),samples(fn))['rows'][4];self.assertAlmostEqual(r['nominal_Hdot_transverse_spin_per_kg'][2],.72,delta=.005)
 def test_ballistic_translation(self):
  fn=lambda t:(np.array([2*t,1-4.905*t*t,0]),np.array([2*t+2,1-4.905*t*t,0]))
  r=estimate(model(),contract(),samples(fn))['rows'][4];self.assertTrue(np.allclose(r['nominal_com_accel_mps2'],[0,-9.81,0],atol=1e-6));self.assertLess(np.linalg.norm(r['nominal_Hdot_total_zero_axial_baseline_per_kg']),1e-6)
 def test_cut(self):
  f=samples(lambda t:([0,0,0],[2,0,0]));f[4]['continuous_world_from_previous']=False;r=estimate(model(),contract(),f)['rows'];self.assertEqual(r[3]['status'],'UNKNOWN_TEMPORAL_BOUNDARY');self.assertEqual(r[4]['status'],'UNKNOWN_TEMPORAL_BOUNDARY')
 def test_missing_axial(self):
  c=contract();c['segments'][0]['axial_rate_bound_rad_s']=None
  r=estimate(model(),c,samples(lambda t:([0,0,0],[2,0,0])))['rows'][4];self.assertIsNone(r['total_Hdot_interval_per_kg']);selfob=r['unbounded_axial_twist_segments'];self.assertEqual(selfob,['rod'])
 def test_model_stale(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'model.json';p.write_text(json.dumps(model()));h=sha(p);p.write_text('{}')
   with self.assertRaises(ValueError):load_model(p,h)
 def test_mass_fraction_invalid(self):
  m=model();m['types']['rod']['mass_fraction']=[.1,.3]
  with self.assertRaises(ValueError):estimate(m,contract(),samples(lambda t:([0,0,0],[2,0,0])))
 def test_length_invalid(self):
  with self.assertRaises(ValueError):estimate(model(),contract(),samples(lambda t:([0,0,0],[3,0,0])))
 def test_external_torque_unknown_residual(self):
  f=samples(lambda t:([0,0,0],[2,0,0]));f[4]['segment_external_accel_intervals_mps2']={'rod':[[0,0],[0,0],[0,0]]}
  r=estimate(model(),contract(),f)['rows'][4];self.assertIsNone(r['total_external_torque_interval_per_kg']);self.assertTrue(np.allclose(r['distributed_field_torque_interval_per_kg'],0))
 def test_mass_not_observed(self):
  c=contract();c['mass_interval_kg']=None;r=estimate(model(),c,samples(lambda t:([0,0,0],[2,0,0])));self.assertIsNone(r['rows'][4]['total_Hdot_interval_Nm']);self.assertFalse(r['body_mass_observed'])
 def test_intervals_contain_nominal(self):
  m=model();m['types']['rod']['com_fraction']=[.4,.6];m['types']['rod']['k_perpendicular_length']=[.2,.4];c=contract();c['segments'][0]['axial_rate_bound_rad_s']=2.;c['segments'][0]['axial_accel_bound_rad_s2']=5.
  fn=lambda t:(-np.array([math.cos(t*t),math.sin(t*t),0]),np.array([math.cos(t*t),math.sin(t*t),0]))
  r=estimate(m,c,samples(fn))['rows'][4];v=np.array(r['nominal_Hdot_total_zero_axial_baseline_per_kg']);bounds=np.array(r['total_Hdot_interval_per_kg']);self.assertTrue(np.all(v>=bounds[:,0]-1e-8) and np.all(v<=bounds[:,1]+1e-8))
 def test_translate_uncertainty_invariant(self):
  m=model();m['types']['rod']['mass_fraction']=[.4,.6];c=contract();s=copy.deepcopy(c['segments'][0]);s['id']='rod2';c['segments'].append(s)
  def build(offset):
   q=samples(lambda t:([offset,0,0],[offset+2,0,0]))
   for f in q:f['segments']['rod2']={'proximal_world_m':[offset+3,0,0],'distal_world_m':[offset+5,0,0]}
   return q
  a=estimate(m,c,build(0))['rows'][4];b=estimate(m,c,build(100))['rows'][4]
  self.assertTrue(np.allclose(a['orbital_Hdot_interval_per_kg'],b['orbital_Hdot_interval_per_kg']))
  self.assertTrue(np.allclose(np.asarray(a['com_interval_world_m'])[0]+100,np.asarray(b['com_interval_world_m'])[0]))
 def test_pinned_contract_stale(self):
  with tempfile.TemporaryDirectory() as d:
   paths=[pathlib.Path(d)/x for x in ('m','c','f')]
   for p,q in zip(paths,[model(),contract(),samples(lambda t:([0,0,0],[2,0,0]))]):p.write_text(json.dumps(q))
   refs=[{'path':str(p),'sha256':sha(p)} for p in paths]
   self.assertFalse(estimate_pinned(*refs)['approved']);paths[1].write_text('{}')
   with self.assertRaises(ValueError):estimate_pinned(*refs)
if __name__=='__main__':unittest.main()
