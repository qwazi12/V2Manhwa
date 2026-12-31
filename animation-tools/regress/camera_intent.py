"""Numeric-only actual native source/plan/layout/movement/camera controls."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import f6_motion as F
from motion import camera_intent as I
from f6_camera_gate import put_camera
def serial(d):return json.dumps(d,sort_keys=True,separators=(',',':')).encode()
def layout(p,l):return dict(format='metric-layout-1',basis='rh-yup-m',unit='m',units={'position':'m','mass':'kg','facing':'deg','lens':'mm','friction':'dimensionless','quaternion':'wxyz'},source='original metric geometry fixture',plan_sha256=I.sha(serial(p)),plan_semantic_sha256=p['plan_sha256'],layout=l)
def pack(p,l,s,m,c):
    raw={k:serial(v) for k,v in zip(I.KINDS,(p['source'],p,layout(p,l),s,m,c))}
    return raw,{k:dict(id='test:'+k,kind=I.KINDS[k],version=1,fp='1'*64,sha256=I.sha(v)) for k,v in raw.items()}
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name);cls.paths={n:F.numeric_skeleton(root,n) for n in ('tall','small')};cls.controls=[]
        for k in range(2):
            p,l,s=F.fixture(k);m,c,f=F.S.solve_bundle(s,cls.paths)
            assert m is not None,f
            cls.controls.append((p,l,s,m,c))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_real_walk_and_reaction(self):
        for k,C in enumerate(self.controls):
            raw,pins=pack(*C);r=I.build(raw,pins);self.assertEqual(r['verdict'],'NEEDS REVIEW',r['failures']);self.assertEqual(I.verify(raw,pins,r),'NEEDS REVIEW')
            self.assertEqual(r['scope'],[0,720]);self.assertFalse(r['release'])
            acts=[a for s in r['rows'] for a in s['actions']]
            a=next(x for x in acts if x['verb']==('walk' if k==0 else 'look'))
            self.assertIn('wide' if k==0 else 'close-up',a['framing_alternatives']);self.assertIn('Ltoe' if k==0 else 'head_top',next(iter(a['required_actor_joints'].values())))
    def test_authored_reach_and_prop_coverage(self):
        # Actual source requires an actor insert; current camera engine refuses
        # unbound insert geometry. Explicit author fixture alternative, not an
        # automatic recut of the source plan.
        p,l,s=F.fixture(1,'A clerk reaches for a clock.')
        for a in p['actions']:
            l['requests'][a['id']]=dict(target=dict(distance=.12) if a['verb']=='walk' else dict(point=[-.16,.77,.25]),part='R')
        l['things']['clock']['at']['p']=[-.16,.25];l['things']['clock']['shape']['size']=[.035,.14,.035]
        for q in p['shots']:
            if q['size']=='insert':q.update(size='full',extra=['clock'],part='body',compose='fixture author choice both hands and clock visible')
        p['plan_sha256']=I.G.digest({k:v for k,v in p.items() if k!='plan_sha256'},False)
        s=F.ST.from_plan(p,l);m,c,f=F.S.solve_bundle(s,self.paths);self.assertTrue(m,f)
        raw,pins=pack(p,l,s,m,c);r=I.build(raw,pins)
        a=next(a for row in r['rows'] for a in row['actions'] if a['verb']=='reach')
        self.assertEqual(a['required_objects'],['clock'])
        self.assertTrue(any('Rindex4' in x for x in a['required_actor_joints'].values()))
        self.assertEqual(a['native_contact_ids'],[]) # reach is not proof of a grip
        self.assertFalse(r['release'])
    def test_valid_matrix_crops_critical_feet(self):
        p,l,s,m,c=copy.deepcopy(self.controls[0]);who=p['characters'][0]['id'];row=c['samples'][s['shots'][0]['id']][100]
        J=m['samples'][100]['actors'][who]['joints'];target=J['head'];eye=[target[0],target[1],target[2]+.7]
        put_camera(row,eye,target,30,c['width'],c['height']);raw,pins=pack(p,l,s,m,c);r=I.build(raw,pins)
        self.assertEqual(r['verdict'],'FAIL');self.assertIn(100,r['failures'][0]['ticks'])
    def test_stale_source_and_layout(self):
        raw,pins=pack(*self.controls[0]);raw['source']+=b' '
        with self.assertRaises(I.Refused):I.build(raw,pins)
        p,l,s,m,c=copy.deepcopy(self.controls[0]);next(iter(l['people'].values()))['at']=[1,1]
        raw,pins=pack(p,l,s,m,c)
        with self.assertRaises(I.Refused):I.build(raw,pins)
    def test_missing_tick(self):
        p,l,s,m,c=copy.deepcopy(self.controls[1]);c['samples'][s['shots'][0]['id']].pop();raw,pins=pack(p,l,s,m,c)
        with self.assertRaises(ValueError):I.build(raw,pins)
    def test_receipt_wrong_motivation(self):
        raw,pins=pack(*self.controls[0]);r=I.build(raw,pins);r['rows'][0]['authored']['move']='tracking'
        with self.assertRaises(I.Refused):I.verify(raw,pins,r)
    def test_terminal_contact_scope_and_parts(self):
        c={'i':{'acquire':10,'hold':[10,20],'release':None}}
        self.assertEqual(I.contact_span(c,20),(10,20))
        c['i']['acquire']=None;self.assertEqual(I.contact_span(c,20),(10,20))
        self.assertIn('Lindex4',I.part_joints('Lhand'));self.assertIn('Lwrist',I.part_joints('Lforearm'))
        self.assertEqual(I.part_joints('unknown'),())
if __name__=='__main__':unittest.main()
