"""Two generic source stories, actual metric solver, no image/audio/video."""
import sys,tempfile,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'motion'),str(R/'regress')]
from motion import layout_author as A,worker as W
from f6_metric_layout import contract_fixture
from f6_motion import ST,S as Solver,MotionClock
class Tests(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name)
    def fixture(self,k):
        P,raw,c,S,_=contract_fixture(k,self.root)
        K=dict(format=A.FORMAT,source='original test set geometry',clearance_m=c['clearance_m'],objects=c['objects'],surfaces=c['surfaces'],anchors=c['anchors'],routes=c['routes'],default_facing={'spawn':{'bearing_deg':0}},action_bindings=c['action_constraints'])
        rigs={w:a['skeleton'] for w,a in c['actors'].items()};props={p:{k:v for k,v in a.items() if k!='anchor'} for p,a in c['props'].items()}
        return P,raw,K,S,rigs,props
    def build(self,raw,K,S,rigs,props):
        b=W.canon(K);return A.compile(raw,b,pins={'plan':W.sha(raw),'kit':W.sha(b)},skeletons=S,rig_bindings=rigs,prop_assets=props)
    def test_two_actual_independent_source_layouts(self):
        for k in range(2):
            p,r,K,S,rigs,props=self.fixture(k);c,l,q=self.build(r,K,S,rigs,props)
            self.assertFalse(q['production_eligible']);self.assertFalse(ST.from_plan(p,l['layout'])['unresolved']);self.assertEqual(set(l['layout']['people']),set(rigs));self.assertEqual(set(l['layout']['things']),set(props));self.assertEqual((c,l,q),self.build(r,K,S,rigs,props))
    def test_actual_native_camera_with_adaptive_layout(self):
        for k in range(2):
            p,r,K,S,rigs,props=self.fixture(k);c,l,q=self.build(r,K,S,rigs,props);paths={}
            for name,b in S.items():
                file=self.root/(name+'-adaptive.json');file.write_bytes(b);paths[name]=str(file)
            motion,camera,report=Solver.solve_bundle(ST.from_plan(p,l['layout']),paths)
            self.assertIsNotNone(motion,report);self.assertIsNotNone(camera,report)
            for rate in (24,48,60):self.assertTrue(MotionClock.from_motion(motion).full_export(rate))
    def test_source_roles_are_not_fixed_coordinates(self):
        p,r,K,S,rigs,props=self.fixture(0);_,l,_=self.build(r,K,S,rigs,props)
        for a in K['anchors'].values():a['polygon_xz']=[[x+1,z+1] for x,z in a['polygon_xz']]
        _,m,_=self.build(r,K,S,rigs,props);who=next(iter(rigs));self.assertAlmostEqual(m['layout']['people'][who]['at'][0]-l['layout']['people'][who]['at'][0],1)
    def test_unknown_or_missing_geometry_blocks(self):
        p,r,K,S,rigs,props=self.fixture(0)
        for case in ('spawn','rig','route','stale'):
            b=copy.deepcopy(K);rr=copy.deepcopy(rigs)
            if case=='spawn':b['anchors'].pop('spawn');b['default_facing']={}
            elif case=='rig':rr={}
            elif case=='route':b['routes']={}
            else:
                with self.assertRaises(A.Hold):
                    A.compile(r,W.canon(K),pins={'plan':'0'*64,'kit':W.sha(W.canon(K))},skeletons=S,rig_bindings=rigs,prop_assets=props)
                continue
            with self.subTest(case=case),self.assertRaises(A.Hold):self.build(r,b,S,rr,props)
if __name__=='__main__':unittest.main()
