"""Real manifest, synthetic raster ledger; no renderer, no production approval."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from f8_bloodshot_scene import fixture
import bloodshot_scene as BS,bloodshot_layers as BL
import keys,policy as PL,gateset as GS
from manifest import Manifest

class GateCases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name).resolve(); self.p=self.root/'project'; self.p.mkdir()
        trust,people=keys.make(self.root/'people',{'fixture-owner':'owner','fixture-reviewer':'reviewer'}); self.owner=people['fixture-owner']; self.reviewer=people['fixture-reviewer']; self.m=Manifest(self.p/'manifest.json',project='original synthetic only',trust=trust)
        self.policy=copy.deepcopy(PL.POLICY); self.policy['human'].update({'design':'owner','render':'owner','bloodshot-art':'owner'}); self.policy['gates'].update({k:{'fixture-check':'fixture-only'} for k in ('movement','xsheet','pictureplan','camera')}); self.policy['gates'].update(design={'design':'owner-1'},renderrequest={'request':BS.RQ.RULES,'render':'owner-1'},bloodshotlayers={'bloodshot-pixels':BL.RULES,'bloodshot-art':'owner-1'},**{'bloodshot-raster':{'bloodshot-raster':BL.RASTER_RULES}})
        q,F,A,images=fixture(); self.A=A; self.q=q
        def put(i,k,d,par=()):
            b=d if isinstance(d,bytes) else json.dumps(d).encode(); (self.p/i).write_bytes(b); self.m.register(i,k,i,parents=par); return BS.sha(b)
        mh=put('movement','movement',dict(format='motion-3',skeletons={})); ch=put('camera','camera',dict(format='camera-1')); X=F['xsheet']; X.update(format='xsheet-2',motion={'sha256':mh}); X['rates']['24'].update(fps=[24,1],frames_n=3); xh=put('xsheet','xsheet',X,['movement']); P=F['layerplan']; P.update(format='picture-plan-2',motion={'sha256':mh},camera={'sha256':ch},xsheet={'sha256':xh},skeletons={},size=q['size']); put('layerplan','pictureplan',P,['movement','camera','xsheet']); put('design','design',{'fixture':True})
        for i in ('movement','camera','xsheet','layerplan'): self.m.record(i,'fixture-check','PASS',[PL.rec('TEST','PASS','synthetic inputs only')],rule_version='fixture-only')
        self.m.record('design','design','PASS',[PL.rec('TEST','PASS','temporary fixture owner')],rule_version='owner-1',by=self.owner)
        q=BS.RQ.build(self.m,self.policy,dict(movement='movement',camera='camera',xsheet='xsheet',layerplan='layerplan',designs=['design'])); self.q=q; A.update(request=q['id'],inputs=q['inputs']); put('request','renderrequest',q,['movement','camera','xsheet','layerplan','design']); self.m.record('request','request','PASS',[PL.rec('TEST','PASS','fixture exact request only')],rule_version=BS.RQ.RULES); self.m.record('request','render','PASS',[PL.rec('TEST','PASS','fixture owner not real approval')],rule_version='owner-1',by=self.owner); self.m.source('original synthetic fixture',True,by=self.owner,note='test only')
        for rid,b in images.items():
            put(rid,'bloodshot-raster',b,['request']); E=BL.raster_findings(self.m,self.policy,rid); self.assertEqual(E[0]['verdict'],'PASS'); self.m.record(rid,'bloodshot-raster','PASS',E,rule_version=BL.RASTER_RULES)
        self.parents=['request',*images]; self.put=put; self.reledger()
    def tearDown(self):self.tmp.cleanup()
    def reledger(self,parents=None): self.put('ledger','bloodshotlayers',self.A,self.parents if parents is None else parents)
    def findings(self): return BL.findings(self.m,self.policy,'ledger')
    def test_typed_raster_live(self):
        self.assertEqual(BL.raster_findings(self.m,self.policy,'a')[0]['verdict'],'PASS'); (self.p/'a').write_bytes(b'wrong'); self.assertEqual(BL.raster_findings(self.m,self.policy,'a')[0]['verdict'],'FAIL')
    def test_actual_live_review(self):
        d=BL.inspect(self.m,self.policy,'ledger'); self.assertEqual(d['rasters'],4); self.assertEqual(d['groups'][0]['frames'],[0,1,2]); self.assertEqual([f['verdict'] for f in self.findings()],['PASS','NEEDS REVIEW'])
    def test_real_runner_gate(self):
        old=GS.ROUTES.get('bloodshotlayers'); pol=PL.POLICY; PL.POLICY=self.policy
        GS.ROUTES['bloodshotlayers']={'bloodshot-pixels':(BL.gate,['render/bloodshot_layers.py','render/bloodshot_scene.py','render/request.py'])}
        try:
            self.assertEqual(GS.run_gates(self.m,'ledger',self.policy,GS.Ctx(self.p,{},self.m.file('ledger'),None,self.m,'ledger'))['bloodshot-pixels'],'NEEDS REVIEW'); self.assertTrue(self.m.problems(['ledger'],self.policy)); self.assertEqual(len(self.m.findings('ledger','bloodshot-pixels')),1)
        finally:
            PL.POLICY=pol
            if old is None: GS.ROUTES.pop('bloodshotlayers')
            else: GS.ROUTES['bloodshotlayers']=old
    def test_changed_pixel(self): (self.p/'a').write_bytes((self.p/'b').read_bytes()); self.assertEqual(self.findings()[0]['verdict'],'FAIL')
    def test_missing_parent(self): self.reledger(self.parents[:-1]); self.assertEqual(self.findings()[0]['verdict'],'FAIL')
    def test_append_parent(self): self.put('foreign','bloodshot-raster',b'irrelevant'); self.reledger(self.parents+['foreign']); self.assertEqual(self.findings()[0]['verdict'],'FAIL')
    def test_stale_request(self): (self.p/'camera').write_bytes(b'{}'); self.assertEqual(self.findings()[0]['verdict'],'FAIL')
    def test_foreign_frame(self): self.A['rates']['24'][0]['shot']='elsewhere'; self.reledger(); self.assertEqual(self.findings()[0]['verdict'],'FAIL')
    def test_symlink(self): (self.p/'a').rename(self.p/'same'); (self.p/'a').symlink_to('same'); self.assertEqual(self.findings()[0]['verdict'],'FAIL')
    def test_reviewed_fixture_export_only(self):
        E=self.findings(); self.m.record('ledger','bloodshot-pixels','NEEDS REVIEW',E,rule_version=BL.RULES)
        finding=self.m.findings('ledger','bloodshot-pixels')[0]['finding']; self.m.resolve('ledger','bloodshot-pixels',finding,self.reviewer,'synthetic review test only','synthetic alpha/pose fixture evidence',rule_version=BL.RULES)
        self.m.record('ledger','bloodshot-art','PASS',[PL.rec('TEST','PASS','temporary fixture owner')],rule_version='owner-1',by=self.owner)
        # This executable is intentionally not Bloodshot: export must not execute it.
        exe=Path('/usr/bin/false'); o=self.p/'export'; d=BS.export(self.m,self.policy,'request','ledger',o,exe,BS.sha(exe.read_bytes())); self.assertEqual(d['authority'],'EXPORT_ONLY_NO_RENDER_OR_PIXEL_APPROVAL'); self.assertTrue((o/'scene-24.txt').is_file()); self.assertFalse((o/'result.json').exists())
    def test_fake_review_pass_cannot_export(self):
        self.m.record('ledger','bloodshot-pixels','PASS',[PL.rec('BSL-01','PASS','forged semantic PASS')],rule_version=BL.RULES); self.m.record('ledger','bloodshot-art','PASS',[PL.rec('TEST','PASS','temporary owner')],rule_version='owner-1',by=self.owner)
        with self.assertRaises(BS.RQ.Refused) as e: BS.export(self.m,self.policy,'request','ledger',self.p/'out','/no-exe','0'*64)
        self.assertIn('live raster evidence',str(e.exception)); self.assertFalse((self.p/'out').exists())
if __name__=='__main__':unittest.main(verbosity=2)
