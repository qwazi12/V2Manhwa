"""Numerical original fixture; only existing E3 synthetic blank PNG fixture bytes."""
import copy,sys,tempfile,unittest,uuid
from pathlib import Path
import numpy as np,cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from finish import background_observation as V
from world import background_plan as B,background_gate as G
from e3_backgrounds import Fixtures
from manifest import Manifest
from gateset import Ctx
import keys

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        cls.trust,cls.people=keys.make(cls.root/'keys',{'owner':'owner','reviewer':'reviewer'})
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=self.root);self.base=Path(self.tmp.name)
        self.f=Fixtures(self.base,self.people['owner']);self.req,self.reg=self.f.build()
        self.m=Manifest(self.base/'manifest.json',project='original-test',trust=self.trust)
        self.put('source','data',{'fixture':'original synthetic source observation'},[])
        up=['motion','camera','plan']
        for id,kind in [('motion','motion'),('camera','camera'),('plan','picture-plan')]:
            self.m.register(id,kind,self.reg['artifacts'][id]['path'],parents=['source'] if id=='plan' else [])
        self.m.register('layout','background-layout','layout.json',parents=up)
        for id in ('p1','p2'):self.m.register(id,'plate',id+'.png',parents=up+['layout'])
        self.m.register('plates','background-plate-catalog','plates.json',parents=up+['layout','p1','p2'])
        self.put('request','data',self.req,[])
        self.put('result','background-requests',B.run(self.req,self.reg,self.base,self.trust),up+['layout','plates','request'],True)
        self.L=B.Layout(self.f.m,self.f.l,self.f.p,self.f.c,B.MotionClock.from_motion(self.f.m),24,*self.f.p['size'])
        self.obs=[]
    def tearDown(self):self.tmp.cleanup()
    def put(self,id,kind,d,parents,draft=False,frames=None):
        file=id+'.json';(self.base/file).write_bytes(B.canon(d))
        self.m.register(id,kind,file,parents=parents,draft=draft,frames=frames)
    def obs_data(self,pid):
        p=next(x for x in B.read(self.base/'plates.json')['plates'] if x['id']==pid)
        g=V.rays(self.L,p['guide_shot'],p['guide_i'])
        ll=np.where(g['tie'],-1,g['labels']);rgb=cv2.imread(str(self.base/(pid+'.png')))[:,:,::-1].copy()
        runs=[]
        for n in ll.flat:
            v=g['ids'][n] if n>=0 else None
            if runs and runs[-1][1]==v:runs[-1][0]+=1
            else:runs.append([1,v])
        d=dict(format=V.OBS,asset=V.ref(self.m.d['artifacts'][pid]),guide_shot=p['guide_shot'],guide_i=p['guide_i'],size=p['size'],
            rgb_sha256=V.digest(rgb),surface_runs=runs,surface_rgb={g['ids'][j]:dict(pixels=int((ll==j).sum()),rgb_sha256=V.digest(rgb[ll==j])) for j in np.unique(ll) if j>=0},
            source_refs=[V.ref(self.m.d['artifacts']['source'])],source_and_state_review={k:'OBSERVED_MATCH' for k in ('source_material','palette_and_light','actor_prop_free','location_weather_damage')},signature=None)
        return d
    def add(self,pid,mutate=lambda d:None,person='reviewer'):
        d=self.obs_data(pid);mutate(d)
        if person:
            d['signature']=B.CM.signed(V.plate_facts(d,self.m.d['artifacts'][pid],self.m.project),self.people[person],'2000-01-01T00:00:00Z',uuid.uuid4().hex)
        id='obs-'+pid;self.put(id,'data',d,[pid,'result','source']);self.obs.append(id)
    def ctx(self):
        return Ctx(self.base,{},self.base/'visual.json',m=self.m,id='visual')
    def reserve(self,frames=None):
        self.put('visual',V.KIND,{},['result']+self.obs,True,frames)
    def build(self):
        self.reserve();d=V.derive(self.ctx(),'visual')
        self.put('visual',V.KIND,d,['result']+self.obs,True)
        return d,V.gate(self.ctx())
    def test_control(self):
        self.add('p1');self.add('p2');d,rows=self.build()
        self.assertEqual(rows[0]['verdict'],'PASS')
        self.assertEqual(len(d['frames']),4)
        self.assertTrue(all(f['pixels']==640 and f['known']>0 for f in d['frames']))
        self.assertNotEqual(d['frames'][0]['object_ledger_sha256'],d['frames'][-1]['object_ledger_sha256'])
        self.assertEqual(rows[-1]['verdict'],'NEEDS REVIEW')
    def test_missing(self):
        d,rows=self.build();self.assertTrue(all(x['unknown']==640 for x in d['frames']))
        self.assertEqual(rows[1]['verdict'],'NEEDS REVIEW')
    def test_changed_result(self):
        d,_=self.build();d['frames'][0]['known']=640
        self.put('visual',V.KIND,d,['result'],True)
        self.assertEqual(V.gate(self.ctx())[0]['verdict'],'FAIL')
    def test_bad_mask(self):
        self.add('p1',lambda d:d.update(surface_runs=[[640,'cartface']]))
        self.reserve();self.assertEqual(V.gate(self.ctx())[0]['verdict'],'FAIL')
    def test_wrong_rgb(self):
        self.add('p1',lambda d:d.update(rgb_sha256='0'*64));self.reserve()
        self.assertIn('RGB digest',V.gate(self.ctx())[0]['observed'])
    def test_same_owner_not_independent(self):
        self.add('p1',person='owner');self.reserve()
        self.assertIn('independent source reviewer must be enrolled reviewer, not owner',V.gate(self.ctx())[0]['observed'])
    def test_unsigned_unknown(self):
        self.add('p1',person=None);d,rows=self.build()
        self.assertTrue(all(x['known']==0 for x in d['frames']))
        self.assertEqual(rows[1]['verdict'],'NEEDS REVIEW')
    def test_wrong_scope(self):
        self.reserve([1,3]);self.assertIn('scope mismatch',V.gate(self.ctx())[0]['observed'])
    def test_stale(self):
        self.add('p1');self.reserve()
        (self.base/'p1.png').write_bytes((self.base/'p1.png').read_bytes()+b'changed')
        self.m.register('p1','plate','p1.png',parents=['motion','camera','plan','layout'])
        self.assertIn('stale ancestor',V.gate(self.ctx())[0]['observed'])
    def test_normal_gate(self):
        import gateset as GS,policy as CK
        self.add('p1');self.add('p2');self.build()
        old=GS.ROUTES.get(V.KIND);oldp=CK.POLICY['gates'].get(V.KIND)
        try:
            GS.ROUTES[V.KIND]={'background-observation':(V.gate,['finish/background_observation.py','world/background_gate.py','world/background_plan.py'])}
            CK.POLICY['gates'][V.KIND]={'background-observation':V.RULES,'production-visual':'not-built'}
            result=GS.run_gates(self.m,'visual',CK.POLICY,self.ctx())
            v=self.m.verdict('visual','background-observation',V.RULES)
            self.assertEqual(v['verdict'],'NEEDS REVIEW',v)
            self.assertEqual(v['evidence'][0]['verdict'],'PASS',v)
            self.assertIn('NOT RUN',result['production-visual'])
        finally:
            if old is None:GS.ROUTES.pop(V.KIND,None)
            else:GS.ROUTES[V.KIND]=old
            if oldp is None:CK.POLICY['gates'].pop(V.KIND,None)
            else:CK.POLICY['gates'][V.KIND]=oldp
    def test_numeric_independence(self):
        for shot,i in [('first',0),('second',20)]:
            g=V.rays(self.L,shot,i)
            for y,x in np.ndindex((20,32)):
                h=B.hits(g['cam'],x+.5,y+.5,g['geometry'],background_only=True)
                if not h:self.assertEqual(g['labels'][y,x],-1)
                else:
                    self.assertEqual(g['ids'][g['labels'][y,x]],h[0][1]);self.assertAlmostEqual(g['depth'][y,x],h[0][0])
if __name__=='__main__':unittest.main()
