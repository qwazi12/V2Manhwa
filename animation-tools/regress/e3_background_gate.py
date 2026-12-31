"""E3 ordinary runner binding controls; synthetic original finite scene only."""
import copy, sys, tempfile, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from world import background_gate as G, background_plan as B
from e3_backgrounds import Fixtures
from manifest import Manifest
import gateset as GS, policy as CK
import keys

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.tmp.name)
        cls.trust,cls.people=keys.make(cls.root/'keys',{'owner':'owner'})
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.d=tempfile.TemporaryDirectory(dir=self.root)
        self.base=Path(self.d.name)
        self.f=Fixtures(self.base,self.people['owner'])
        signed=self._testMethodName=='test_signed_control'
        if not signed:
            for p in self.f.plates:p['approval']='unsigned'
        self.req,self.reg=self.f.build()
        self.m=Manifest(self.base/'manifest.json',project='E3-test',trust=self.trust)
        def reg(id,kind,parents=(),draft=False):
            self.m.register(id,kind,self.reg['artifacts'][id]['path'],parents=parents,draft=draft)
        for id,kind in [('motion','motion'),('camera','camera'),('plan','picture-plan')]:reg(id,kind)
        up=['motion','camera','plan']
        reg('layout','background-layout',up)
        for id in ('p1','p2'):reg(id,'plate',up+['layout'],not signed)
        reg('plates','background-plate-catalog',up+['layout','p1','p2'])
        (self.base/'request.json').write_bytes(B.canon(self.req))
        self.m.register('request','data','request.json')
        self.out=B.run(self.req,self.reg,self.base,self.trust)
        (self.base/'output.json').write_bytes(B.canon(self.out))
        self.parents=up+['layout','plates','request']
        self.output()
    def tearDown(self):self.d.cleanup()
    def output(self,frames=None):
        self.m.register('result',G.KIND,'output.json',parents=self.parents,frames=frames,draft=True)
    def context(self):
        return GS.Ctx(self.base,{},self.base/'output.json',m=self.m,id='result')
    def run_gate(self):
        old=GS.ROUTES.get(G.KIND);old_policy=CK.POLICY['gates'].get(G.KIND)
        try:
            GS.ROUTES[G.KIND]={'background-plan':(G.gate,['world/background_gate.py','world/background_plan.py','grey3d/motion3_clock.py','character/common.py'])}
            CK.POLICY['gates'][G.KIND]={'background-plan':G.RULES,'visual':'not-built'}
            result=GS.run_gates(self.m,'result',CK.POLICY,self.context())
            verdict=self.m.verdict('result','background-plan',G.RULES)
            return result,verdict
        finally:
            if old is None:GS.ROUTES.pop(G.KIND,None)
            else:GS.ROUTES[G.KIND]=old
            if old_policy is None:CK.POLICY['gates'].pop(G.KIND,None)
            else:CK.POLICY['gates'][G.KIND]=old_policy
    def expect_fail(self,why):
        _,v=self.run_gate()
        self.assertEqual(v['verdict'],'FAIL',v)
        self.assertIn(why,v['evidence'][0]['observed'])
    def test_control(self):
        r,v=self.run_gate()
        self.assertEqual(v['verdict'],'NEEDS REVIEW',v)
        self.assertEqual(v['evidence'][0]['verdict'],'PASS')
        self.assertEqual(v['evidence'][0]['units'],[0,1,2,3])
        self.assertTrue(any(x['rule']=='BGR-03' for x in v['evidence']))
        self.assertIn('NOT RUN',r['visual'])
    def test_signed_control(self):
        r,v=self.run_gate()
        self.assertEqual(v['verdict'],'NEEDS REVIEW',v)
        self.assertEqual(v['evidence'][0]['verdict'],'PASS')
        self.assertEqual(set(self.out['approved_plate_sources']),{'p1','p2'})
        self.assertTrue(all(f['coverage']['covered']==160 for f in self.out['frames']))
        self.assertFalse(any(x['rule']=='BGR-03' for x in v['evidence']))
        self.assertIn('NOT RUN',r['visual'])
    def test_stale(self):
        p=self.base/'camera.json'
        p.write_bytes(p.read_bytes()+b' ')
        self.expect_fail('changed registered bytes')
    def test_partial_scope(self):
        self.output([1,3])
        self.expect_fail('scope differs')
    def test_detached(self):
        self.parents.remove('camera');self.output()
        self.expect_fail('exact one direct camera')
    def test_wrong_coverage(self):
        self.out['frames'][0]['coverage']['covered']=160
        (self.base/'output.json').write_bytes(B.canon(self.out));self.output()
        self.expect_fail('differs from exact')
    def test_catalog_missing_plate_parent(self):
        self.m.register('plates','background-plate-catalog','plates.json',parents=['motion','camera','plan','layout','p1'])
        # Register fresh output to ensure stale request binding is also checked.
        self.output()
        self.expect_fail('request parent differs')
    def test_stale_parent_version(self):
        self.m.register('p1','plate','p1.png',parents=['motion','camera','plan','layout'],draft=False)
        self.expect_fail('stale ancestor')
    def test_draft_label_cannot_be_approved(self):
        cat=B.read(self.base/'plates.json')
        cat['plates'][0]['approval']={'invented':True}
        (self.base/'plates.json').write_bytes(B.canon(cat))
        v=self.m.register('plates','background-plate-catalog','plates.json',parents=['motion','camera','plan','layout','p1','p2'])
        self.req['parents']['plates']=G.pin(v)
        (self.base/'request.json').write_bytes(B.canon(self.req));self.m.register('request','data','request.json')
        self.output()
        self.expect_fail('draft plate cannot carry approval')
if __name__=='__main__':unittest.main()
