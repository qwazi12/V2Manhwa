import unittest,sys,pathlib,numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'world'))
from centroidal_solver import solve,verify_realization
class Cases(unittest.TestCase):
 def test_stationary_contact(self):
  q=np.zeros((8,3));q[:,1]=1;r=solve(q,np.zeros_like(q),[True]*len(q));self.assertEqual(r['status'],'PROVISIONAL_TRANSLATION_FEASIBLE');self.assertFalse(r['approved']);self.assertTrue(np.allclose(r['com'],q))
 def test_ballistic_exact(self):
  t=np.arange(8)/24;q=np.zeros((8,3));q[:,1]=1-.5*9.81*t*t;r=solve(q,np.zeros_like(q),[False]*len(q));self.assertTrue(np.allclose(r['com'],q));self.assertFalse(r['approved'])
 def test_frozen_airborne_fails(self):
  q=np.zeros((4,3));q[:,1]=1;self.assertEqual(solve(q,np.zeros_like(q),[False]*4)['status'],'INFEASIBLE')
 def test_friction_limit_fails(self):
  t=np.arange(4)/24;q=np.zeros((4,3));q[:,0]=4*t*t;q[:,1]=1;self.assertEqual(solve(q,np.zeros_like(q),[True]*4)['status'],'INFEASIBLE')
 def test_exact_boundary(self):
  q=np.zeros((8,3));q[:,1]=1;r=solve(q,np.zeros_like(q),[True]*8);a=np.asarray(r['com']);self.assertTrue(np.array_equal(a[:2],q[:2]));self.assertTrue(np.array_equal(a[-2:],q[-2:]))
 def test_unknown_phase_fails(self):
  q=np.zeros((5,3));with_bad=[True,True,None,True,True]
  with self.assertRaises(ValueError):solve(q,np.zeros_like(q),with_bad)
 def test_invalid_limits(self):
  q=np.zeros((5,3))
  with self.assertRaises(ValueError):solve(q,np.zeros_like(q),[True]*5,normal_min=0)
 def test_nan_fails(self):
  q=np.zeros((5,3));q[2,0]=np.nan
  with self.assertRaises(ValueError):solve(q,np.zeros_like(q),[True]*5)
 def records(self,swing=False):
  return [dict(frame=i,actual_com_m=[0,1,0],ambient_field_mps2=[0,0,0],support={'foot':dict(mode='SWING',anchor_id=None,anchor_world_m=None,observed_contact_world_m=None) if swing else dict(mode='FIXED',anchor_id='phase1',anchor_world_m=[0,0,0],observed_contact_world_m=[0,0,0])}) for i in range(5)]
 def replay(self,r):return verify_realization(r,[[0,1,0]]*5,features=['foot'],frames=range(5))
 def test_replay_fixed(self):
  d=self.replay(self.records());self.assertEqual(d['status'],'NEEDS_REVIEW_TRANSLATIONAL_AND_FIXED_ANCHOR_ONLY');self.assertFalse(d['pressure_load_approved'])
 def test_replay_detached(self):
  r=self.records();r[2]['support']['foot']['observed_contact_world_m']=[.1,0,0]
  self.assertIn('DETACHED_SUPPORT_ANCHOR',[x[1] for x in self.replay(r)['findings']])
 def test_replay_moving_anchor(self):
  r=self.records();r[2]['support']['foot']['anchor_world_m']=[.1,0,0];r[2]['support']['foot']['observed_contact_world_m']=[.1,0,0]
  self.assertIn('FIXED_SUPPORT_MOVED_WITHOUT_RELEASE',[x[1] for x in self.replay(r)['findings']])
 def test_replay_missing(self):
  r=self.records();r[2]['support']={}
  with self.assertRaises(ValueError):self.replay(r)
 def test_replay_airborne_frozen(self):
  self.assertIn('AIRBORNE_NONBALLISTIC',[x[1] for x in self.replay(self.records(True))['findings']])
 def test_replay_reused_id_after_release(self):
  r=self.records();r[2]['support']=self.records(True)[2]['support']
  self.assertIn('REUSED_RELEASED_PHASE_ID',[x[1] for x in self.replay(r)['findings']])
if __name__=='__main__':unittest.main()
