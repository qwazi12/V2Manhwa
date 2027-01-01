"""Native straight load and honest curved route HOLD; no media."""
import copy,hashlib,tempfile,sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f6_prop_carry import source
from motion import loaded_navigation as N,route_layout as Q

def rect(x0,z0,x1,z1):return [[float(x),float(z)] for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
def row(v):return dict(polygon_xz=v,source='synthetic author navigation zone')
def spec(p,l,w,rig):
    k=l['people'][w['actor']]['skeleton'];r=l['requests'][w['carry']]['params']['carry_route'];a,b=map(np.asarray,(r['origin_xz'],r['goal_xz']));x=float(a[0]);z0=float(a[1]);z1=float(b[1])
    return dict(format=N.FORMAT,source='independent synthetic set navigation authoring',plan_sha256=Q.digest(p),layout_sha256=Q.digest(l),skeleton_sha256={k:hashlib.sha256(Path(rig).read_bytes()).hexdigest()},actor=w['actor'],carry=w['carry'],ground_surface=r['ground_surface'],ground_clearance_m=.01,corridors={'hall':row(rect(x-.6,z0-.2,x+.6,z1+.2))},excluded_regions={},waypoints={})
def detour(s,l,w):
    s=copy.deepcopy(s);r=l['requests'][w['carry']]['params']['carry_route'];a,b=map(np.asarray,(r['origin_xz'],r['goal_xz']));x=float(a[0]);z0=float(a[1]);z1=float(b[1]);z=(z0+z1)/2
    s['excluded_regions']['no-travel']=row(rect(x-.05,z-.04,x+.05,z+.04))
    s['waypoints']={'left_approach':dict(xz=[x-.2,z-.08],source='synthetic exact marked centre waypoint'),'left_departure':dict(xz=[x-.2,z+.08],source='synthetic exact marked centre waypoint')}
    return s

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[source(k,c.root) for k in (0,1)]
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_native_straight_two_morphologies_positive_and_collision_hold(self):
        for n,(_,rig,p,l,w) in enumerate(self.controls):
            k=l['people'][w['actor']]['skeleton'];before=copy.deepcopy(l);s=spec(p,l,w,rig);motion,r=N.propose(p,l,s,{k:rig});self.assertFalse(r['production_eligible']);self.assertEqual(l,before)
            if n==0:
                self.assertIsNotNone(motion,r);self.assertEqual(r['status'],'NATIVE_DRAFT');self.assertEqual(r['native_checks']['failed'],0);self.assertTrue(r['unresolved_reviews'])
            else:
                self.assertIsNone(motion);self.assertEqual(r['status'],'HOLD');self.assertTrue(r['why'])
    def test_real_source_geometry_detour_is_not_a_native_turn(self):
        for _,rig,p,l,w in self.controls:
            k=l['people'][w['actor']]['skeleton'];s=detour(spec(p,l,w,rig),l,w);m,r=N.propose(p,l,s,{k:rig})
            self.assertIsNone(m);self.assertEqual(r['status'],'HOLD_TURN_REQUIRED',r);self.assertGreater(len(r['waypoints_xz']),2)
            direct=next(x for x in r['geometry_edges'] if {x['a'],x['b']}=={'origin','goal'});self.assertEqual(direct['status'],'BLOCKED')
            self.assertIn('excluded',direct['why']);self.assertNotIn('native_checks',r)
            self.assertEqual(r['source_witness']['carry'],w['carry'])
    def test_continuous_segment_narrow_gap_touch_and_finite_support(self):
        g=N.polygon(rect(-1,-1,1,1));a=np.array([0.,-.8]);b=np.array([0.,.8])
        c={'a':N.polygon(rect(-.5,-1,.5,-.000001)),'b':N.polygon(rect(-.5,.000001,.5,1))}
        self.assertFalse(N.segment(a,b,g,c,{},.01)[0]) # 2 micron gap must not disappear
        c={'a':N.polygon(rect(-.5,-1,.5,0)),'b':N.polygon(rect(-.5,0,.5,1))}
        self.assertTrue(N.segment(a,b,g,c,{},.01)[0])
        e={'touch':N.polygon(rect(.01,-.1,.05,.1))};self.assertFalse(N.segment(a,b,g,c,e,.01)[0])
        self.assertFalse(N.segment(np.array([0.,-.999]),b,g,c,{},.01)[0])
        # Disjoint near edge does not create a spurious collision.
        self.assertTrue(N.segment(a,b,g,c,{'clear':N.polygon(rect(.011,-.1,.05,.1))},.01)[0])
    def test_invalid_authority_geometry_refused_before_native(self):
        _,rig,p,l,w=self.controls[0];k=l['people'][w['actor']]['skeleton'];s=spec(p,l,w,rig)
        for key,val in [('plan_sha256','0'*64),('layout_sha256','0'*64),('carry','other'),('ground_surface','other'),('ground_clearance_m',True),('skeleton_sha256',{k:'0'*64}),('corridors',{'bad':row(rect(-7,-1,1,1))}),('waypoints',{'origin':dict(xz=[0,0],source='bad')})]:
            m,r=N.propose(p,l,dict(s,**{key:val}),{k:rig});self.assertIsNone(m);self.assertEqual(r['status'],'HOLD');self.assertNotIn('geometry_edges',r)
        # A derived route is permitted from authorized map geometry, but
        # remains a turn HOLD without any manually supplied waypoints.
        z=detour(s,l,w);z['waypoints']={};m,r=N.propose(p,l,z,{k:rig});self.assertIsNone(m);self.assertEqual(r['status'],'HOLD_TURN_REQUIRED',r);self.assertTrue(r['derived_waypoints'])
        # Forbidden strip across full allowed corridor has no detour.
        x=l['people'][w['actor']]['at'][0];z['excluded_regions']['no-travel']=row(rect(x-.7,.16,x+.7,.29))
        m,r=N.propose(p,l,z,{k:rig});self.assertIsNone(m);self.assertEqual(r['status'],'HOLD');self.assertIn('no authorized',r['why'])
if __name__=='__main__':unittest.main(verbosity=2)
