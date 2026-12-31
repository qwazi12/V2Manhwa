"""Real registered native cel requests; original synthetic C3 art and keys only."""
import copy,json,sys,unittest
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio'),str(R/'finish'),str(R/'character')]
import c3_pack_gate as C3
from finish import cel_on_record as G
import gateset as GS,policy as PL,skeleton as SK
from manifest import sha

class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):C3.Tests.setUpClass()
    @classmethod
    def tearDownClass(cls):C3.Tests.tearDownClass()
    def setUp(self):
        self.c=C3.Tests('test_exact_catalog_and_pack');self.c.setUp();self.m=self.c.m;self.base=self.c.base
        self.c.verify_c2();self.assertEqual(self.c.run_gate('catalog')['catalog'],'PASS');self.pack=self.c.derive_pack()
        self.actor=self.pack['actor'];self.put('model','data',dict(format=G.MODEL,provider='fixture',model='synthetic-no-execution',version='1',adapter='fixture-only'))
        s=SK.load(self.base/'skeleton.json');pose=s.grounded({});J={k:v.tolist() for k,v in s.fk(pose).items()}
        a=self.actor;sk=sha(self.base/'skeleton.json');W,H=128,72
        self.M=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=21,skeletons={a:dict(sha256=sk,path='skeleton.json',species='human')},
                    samples=[dict(i=i,actors={a:dict(joints=J,root=dict(p=[0,0,0],q=[1,0,0,0]),local={})}) for i in range(21)],
                    objects=[],surfaces=[],contacts=[],presence={a:[dict(i=[0,20],state='present',reason='original fixture')]})
        self.put('motion','motion',self.M,['skeleton'])
        self.C=dict(format='camera-1',samples={'S':[dict(i=i,matrix=G.RD.camera_matrix([0,1,4],[0,1,0],50,W,H).tolist()) for i in range(20)]})
        self.put('camera','camera',self.C,['motion'])
        self.shots=dict(format='shots-1',shots=[dict(id='S',i=[0,20])]);self.put('shots','data',self.shots)
        h={k:sha(self.m.file(k)) for k in ('motion','camera')}
        self.X=G.XS.build(self.M,self.shots,motion_sha=h['motion'])
        self.put('xsheet','xsheet',self.X,['motion','shots'])
        h['xsheet']=sha(self.m.file('xsheet'));h['skeletons']={a:sk}
        self.P=G.LP.build(self.M,self.C,self.X,{a:json.loads((self.base/'skeleton.json').read_text())},(W,H),hashes=h)
        self.put('plan','picture-plan',self.P,['motion','camera','xsheet','skeleton'])
        self.jobparents=['motion','camera','xsheet','plan','shots','model','pack']
        self.jobs=G.prepare(self.m,self.jobparents,R,{});self.put('jobs','cel-job-set',self.jobs,self.jobparents,draft=True)
        self.j=next(j for j in self.jobs['jobs'] if j['state']=='visible' and j['geometry'] and 'p' in j['geometry'])
        self.make_return(self.j)
    def tearDown(self):self.c.tearDown()
    def ctx(self,i):return GS.Ctx(R,{},self.m.file(i),m=self.m,id=i)
    def put(self,i,k,d,parents=(),**kw):
        f='celtest-'+i+('.png' if isinstance(d,bytes) else '.json');p=self.base/f
        p.write_bytes(d if isinstance(d,bytes) else G.canonical(d));self.m.register(i,k,f,parents=parents,**kw)
    def pin(self,i):return G.pin(self.m.d['artifacts'][i])
    def make_return(self,j,actor=None,model=None,shift=False):
        W,H=j['canvas'];g=j['geometry'];mask=G.RD.stamp((H,W),dict(g,p=np.array(g['p'],float)))
        img=np.zeros((H,W,4),np.uint8);img[mask]=[30,50,80,255]
        if shift:
            img[:]=0; img[0,0]=[30,50,80,255]
        ok,b=cv2.imencode('.png',img);self.assertTrue(ok)
        self.put('raster','cel-candidate',b.tobytes(),['jobs','model'],draft=True,shot=j['shot'],frames=[j['i'],j['i']+1],draws=dict(actor=actor or j['actor'],side=j['side'],part=j['part'],item=j['id']))
        d=dict(format=G.RECEIPT,job_set=self.pin('jobs'),job=j['id'],model=model or self.pin('model'),cel=self.pin('raster'),status='DRAFT_DECLARATION')
        self.put('receipt','data',d,['jobs','model','raster'])
        self.ret=dict(format=G.RETURNS,version=G.RULES,job_set=self.pin('jobs'),returns=[dict(job=j['id'],cel=self.pin('raster'),receipt=self.pin('receipt'))],authority='DIAGNOSTIC_DECLARED_PAINTER_RECEIPTS_ONLY',production_eligible=False)
        self.put('returns','cel-return-set',self.ret,['jobs','raster','receipt'],draft=True)
    def gate(self,i):
        fn=G.jobs_gate if i=='jobs' else G.returns_gate
        kind='cel-job-set' if i=='jobs' else 'cel-return-set'; g='cel-jobs' if i=='jobs' else 'cel-returns'
        old=GS.ROUTES.get(kind);pol=PL.POLICY['gates'].get(kind)
        try:
            GS.ROUTES[kind]={g:(fn,['finish/cel_on_record.py','assets/pack_gate.py','assets/pack.py','finish/xsheet.py','finish/layerplan.py','gates/rendered.py'])}
            PL.POLICY['gates'][kind]={g:G.RULES,'visual-art':'not-built'}
            GS.run_gates(self.m,i,PL.POLICY,self.ctx(i))
            return self.m.verdict(i,g,G.RULES)
        finally:
            if old is None:GS.ROUTES.pop(kind,None)
            else:GS.ROUTES[kind]=old
            if pol is None:PL.POLICY['gates'].pop(kind,None)
            else:PL.POLICY['gates'][kind]=pol
    def fail(self,i,why):
        v=self.gate(i);self.assertEqual(v['verdict'],'FAIL',v);self.assertIn(why,v['evidence'][0]['observed'])
    def test_control(self):
        j=self.gate('jobs');self.assertEqual(j['verdict'],'NEEDS REVIEW',j)
        self.assertEqual(j['evidence'][0]['verdict'],'PASS')
        r=self.gate('returns');self.assertEqual(r['verdict'],'NEEDS REVIEW',r);self.assertEqual(r['evidence'][0]['verdict'],'PASS')
        self.assertTrue(any(len(k['uses'])>1 for k in self.jobs['jobs']))
        self.assertTrue(any(k['rule']=='CELR-03' for k in r['evidence']))
    def test_wrong_actor(self):
        self.make_return(self.j,actor='other');self.fail('returns','actor/side/part')
    def test_wrong_model(self):
        self.make_return(self.j,model=dict(self.pin('model'),sha256='1'*64));self.fail('returns','painter receipt')
    def test_wrong_projection(self):
        self.make_return(self.j,shift=True);self.fail('returns','detached')
    def test_forged_job(self):
        self.jobs['jobs'][0]['actor']='other';self.put('jobs','cel-job-set',self.jobs,self.jobparents,draft=True);self.fail('jobs','differs from exact')
    def test_stale_camera(self):
        p=self.m.file('camera');p.write_bytes(p.read_bytes()+b' ');self.fail('jobs','changed registered bytes')
    def test_relabel_raster_for_other_job(self):
        self.ret['returns'][0]['job']=next(j['id'] for j in self.jobs['jobs'] if j['id']!=self.j['id'])
        self.put('returns','cel-return-set',self.ret,['jobs','raster','receipt'],draft=True);self.fail('returns','actor/side/part')
    def test_duplicate_pixels_for_other_part(self):
        # Find an actually overlapping projected part: simple alpha intersection
        # alone cannot detect that the same pixels were relabelled.
        path=self.m.file('raster');other=None
        for j in self.jobs['jobs']:
            if j['i']==self.j['i'] and j['part']!=self.j['part'] and j['state'] in ('visible','partial'):
                try:G.measure_cel(path,j)
                except ValueError:continue
                other=j;break
        self.assertIsNotNone(other);j=other
        self.put('raster2','cel-candidate',path.read_bytes(),['jobs','model'],draft=True,shot=j['shot'],frames=[j['i'],j['i']+1],draws=dict(actor=j['actor'],side=j['side'],part=j['part'],item=j['id']))
        d=dict(format=G.RECEIPT,job_set=self.pin('jobs'),job=j['id'],model=self.pin('model'),cel=self.pin('raster2'),status='DRAFT_DECLARATION')
        self.put('receipt2','data',d,['jobs','model','raster2'])
        self.ret['returns'].append(dict(job=j['id'],cel=self.pin('raster2'),receipt=self.pin('receipt2')))
        self.put('returns','cel-return-set',self.ret,['jobs','raster','receipt','raster2','receipt2'],draft=True)
        self.fail('returns','same nonempty pixels reused')
    def test_missing_raster_parent(self):
        self.put('returns','cel-return-set',self.ret,['jobs','receipt'],draft=True);self.fail('returns','missing/foreign')
if __name__=='__main__':unittest.main(verbosity=2)
