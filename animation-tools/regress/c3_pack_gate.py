"""C3 on-record adapter, original synthetic fixture and throwaway test identities only."""
import copy,sys,tempfile,unittest,shutil,json
from pathlib import Path
import cv2,numpy as np

R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'character'),str(R/'studio'),str(R/'regress')]
from assets import pack as P,pack_gate as G
import common as CM,fixture as X,keys,skeleton as SK
import gateset as GS
from manifest import Manifest
from policy import POLICY

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Deliberately do not monkeypatch schema pins or signing helpers. If
        # the adapter doesn't match C2, positive pack tests must fail closed.
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        cls.trust,cls.people=keys.make(cls.root/'TEST-keys',{'owner':'owner','reviewer':'reviewer'})
        cls.template=cls.root/'template'; b=cls.template
        sp=X.write_sheet(b,'tall',cls.people['owner']);s=P.read_json(sp);kp=b/'skeleton.json';SK.save(SK.build(s,CM.sha_file(sp)),kp);k=P.read_json(kp)
        d=P.read_json(b/'set.json');src={'id':'design:'+d['assets'][0]['id'],'sha256':d['assets'][0]['sha256']};n=[0]
        def art():
            v=n[0];n[0]+=1; im=np.zeros((16,20,4),np.uint8);im[2:14,3:14]=(v+5,70,130,255);im[3:8,4:6]=(50,v+10,100,255);p=b/f'piece-{v}.png';cv2.imwrite(str(p),im);return dict(file=p.name,sha256=CM.sha_file(p),size=[20,16],sources=[src],reason='synthetic fixture only')
        c=dict(format=P.CATALOG,id='test-catalog',version=1,actor=s['character'],sheet_sha256=CM.sha_file(sp),skeleton_sha256=CM.sha_file(kp),
               materials={x:P.material(x,s) for x in s['palette']['neutral']},
               body=[dict(actor=s['character'],part=p,side=P.side_of(p),socket=q['frame'],geometry=q,material=P.palette_name(p),art=art()) for p,q in k['parts'].items()],
               feet=[dict(side=side,view=v,part=side+'foot',socket=side+'ankle',art=art()) for side in 'LR' for v in ('sole','profile')],
               states=[dict(id='neutral',costume=[dict(**t,material=t['name'],art=art()) for t in s['costume']],hair=dict(status='absent',anchor='head',material=None,art=None,sources=[src],reason='synthetic bald fixture'))],props=[],active_state='neutral',approval=None)
        try:
            c['approval']=CM.signed(P.approval_facts(c),cls.people['owner'],'2000-01-01T00:00:00Z','TEST-catalog')
        except (TypeError,ValueError) as x:
            # Structural-negative tests do not require any signature. Retain
            # missing approval; positive gate may not pass this fixture.
            cls.signature_blocker=str(x)
            c['approval']=None
        (b/'catalog-original.json').write_bytes(P.canon(c))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=self.root);self.base=Path(self.temp.name)/'project';shutil.copytree(self.template,self.base)
        self.m=Manifest(self.base/'manifest.json',project='original-c3-fixture',trust=self.trust)
        self.reg={}; self.old_routes=copy.copy(GS.ROUTES);self.old_gates=copy.deepcopy(POLICY['gates'])
        # Exactly the ordinary gate runner, with only these two proposed routes
        # installed in this process. No handwritten PASS or observer stand-in.
        files=['assets/pack_gate.py','assets/pack.py']
        GS.ROUTES['asset-catalog']={'catalog':(G.catalog,files)}
        GS.ROUTES['asset-pack']={'pack':(G.gate,files)}
        POLICY['gates'].update({'asset-catalog':{'catalog':G.RULES},'asset-pack':{'pack':G.RULES,'visual-art':'not-built'}})
        for q in sorted(self.base.rglob('*')):
            if not q.is_file() or q.name in ('sheet.json','skeleton.json') or q.name.startswith('manifest'):continue
            rel=q.relative_to(self.base).as_posix();i='raw:'+rel;kind='panel' if rel.startswith('panels/') else 'data';self.m.register(i,kind,rel);self.reg[rel]=i
        self.m.register('sheet','character-sheet','sheet.json',parents=list(self.reg.values()))
        self.m.register('skeleton','skeleton','skeleton.json',parents=['sheet'])
        (self.base/'catalog-registered.json').write_bytes((self.base/'catalog-original.json').read_bytes())
        self.m.register('catalog','asset-catalog','catalog-registered.json',parents=['sheet','skeleton']+list(self.reg.values()))
    def tearDown(self):
        GS.reset_witness(self.m);GS.ROUTES.clear();GS.ROUTES.update(self.old_routes);POLICY['gates'].clear();POLICY['gates'].update(self.old_gates);self.temp.cleanup()
    def ctx(self,i):return GS.Ctx(R,{},self.m.file(i),m=self.m,id=i)
    def run_gate(self,i):return GS.run_gates(self.m,i,POLICY,self.ctx(i))
    def verdict(self,i,g):return self.m.verdict(i,g)['verdict']
    def cat(self):return G.catalog(self.ctx('catalog'))
    def extract(self,E,rule):return next(f for f in E if f['rule']==rule)
    def require_fail(self,E,rule,phrase):
        f=self.extract(E,rule);self.assertEqual(f['verdict'],'FAIL');self.assertIn(phrase,f['observed'])
    def verify_c2(self):
        self.assertEqual(self.run_gate('sheet')['character-sheet'],'PASS')
        self.assertEqual(self.run_gate('skeleton')['skeleton'],'PASS')
    def derive_pack(self):
        b=self.base;p=P.derive(b,b/'sheet.json',b/'skeleton.json',b/'catalog-original.json',panels_dir=b/'panels',trust=self.trust)
        (b/'pack.json').write_bytes(P.canon(p));self.m.register('pack','asset-pack','pack.json',parents=['sheet','skeleton','catalog']);return p
    def test_exact_catalog_and_pack(self):
        self.verify_c2();self.assertEqual(self.run_gate('catalog')['catalog'],'PASS')
        p=self.derive_pack();self.assertFalse(p['production_eligible'])
        self.assertEqual(self.run_gate('pack')['pack'],'NEEDS REVIEW')
        v=self.m.verdict('pack','pack');self.assertEqual([r['verdict'] for r in v['evidence']],['PASS','PASS','NEEDS REVIEW'])
        self.assertTrue(any(x['code']=='NOT BUILT' for x in self.m.problems(['pack'],POLICY)))
    def test_unregistered_art(self):
        # Remove registration from actual ancestor tree, not the file.
        rel=next(q for q in self.reg if q.startswith('piece-'));bad=self.reg[rel]
        ids=[i for i in self.reg.values() if i!=bad]
        self.m.register('sheet','character-sheet','sheet.json',parents=ids)
        self.m.register('skeleton','skeleton','skeleton.json',parents=['sheet'])
        self.m.register('catalog','asset-catalog','catalog-registered.json',parents=['sheet','skeleton']+ids)
        self.require_fail(self.cat(),'PAC-01','exact registered ancestor')
    def test_stale_parent(self):
        p=self.base/'piece-0.png';p.write_bytes(p.read_bytes()+b'x')
        self.require_fail(self.cat(),'PAC-01','changed registered bytes')
    def test_foreign_catalog(self):
        # Another data parent with same catalog format is ambiguous, even if
        # original byte copy still exists.
        p=self.base/'foreign.json';p.write_bytes((self.base/'catalog-original.json').read_bytes())
        self.m.register('foreign','data','foreign.json')
        self.m.register('catalog','asset-catalog','catalog-registered.json',parents=['sheet','skeleton','foreign']+list(self.reg.values()))
        self.require_fail(self.cat(),'PAC-01','one original signed catalog')
    def test_missing_witness(self):
        E=self.cat();f=self.extract(E,'PAC-02');self.assertEqual(f['verdict'],'NEEDS REVIEW');self.assertIn('fresh PASS witness',f['observed'])
    def test_forged_pack(self):
        self.verify_c2();self.assertEqual(self.run_gate('catalog')['catalog'],'PASS')
        p=self.derive_pack();p['catalog']['file']='foreign-not-registered.json';(self.base/'pack.json').write_bytes(P.canon(p));self.m.register('pack','asset-pack','pack.json',parents=['sheet','skeleton','catalog'])
        self.require_fail(G.gate(self.ctx('pack')),'PAC-02','different source paths/hash')
    def test_copied_catalog_mismatch(self):
        p=self.base/'catalog-registered.json';p.write_bytes(p.read_bytes()+b' ')
        self.m.register('catalog','asset-catalog','catalog-registered.json',parents=['sheet','skeleton']+list(self.reg.values()))
        self.require_fail(self.cat(),'PAC-01','not immutable original')
    def test_reregistered_same_bytes_stale_version(self):
        rel='piece-0.png';p=self.base/rel;old=p.read_bytes();p.write_bytes(old+b' ');self.m.register(self.reg[rel],'data',rel);p.write_bytes(old);self.m.register(self.reg[rel],'data',rel)
        self.require_fail(self.cat(),'PAC-01','stale registered parent')
    def test_unregistered_panel(self):
        bad=self.reg['panels/made-up-panel.png'];ids=[i for i in self.reg.values() if i!=bad];self.m.register('sheet','character-sheet','sheet.json',parents=ids);self.m.register('skeleton','skeleton','skeleton.json',parents=['sheet']);self.m.register('catalog','asset-catalog','catalog-registered.json',parents=['sheet','skeleton']+ids)
        self.require_fail(self.cat(),'PAC-01','source panel')
    def test_undeclared_external_parent(self):
        p=self.base.parent/'external.json';p.write_text('{}')
        self.m.register('external','data','../external.json');self.m.register('catalog','asset-catalog','catalog-registered.json',parents=['sheet','skeleton','external']+list(self.reg.values()))
        self.require_fail(self.cat(),'PAC-01','outside output root and declared source')
        c=self.ctx('catalog');c.project={'stages':[{'files':[str(p)]}]}
        # This exact declared file is admissible in the closure; no art or
        # signature success is asserted by this structural positive control.
        self.assertEqual(self.extract(G.catalog(c),'PAC-01')['verdict'],'PASS')
    def test_foreign_pack_path_never_read(self):
        b=self.base; p=dict(sheet=dict(file='unregistered-file.json',sha256='1'*64))
        (b/'pack.json').write_bytes(P.canon(p));self.m.register('pack','asset-pack','pack.json',parents=['sheet','skeleton','catalog'])
        self.require_fail(G.gate(self.ctx('pack')),'PAC-02','different source paths/hash')
    def test_wrong_kind_skeleton(self):
        # An exact copy of skeleton bytes as raw data is not a skeleton parent.
        self.m.register('sk-data','data','skeleton.json');self.m.register('catalog','asset-catalog','catalog-registered.json',parents=['sheet','sk-data']+list(self.reg.values()))
        self.require_fail(self.cat(),'PAC-01','one direct skeleton')

if __name__=='__main__':unittest.main(verbosity=2)
