"""Actual native numerical continuity scope through normal registered gate."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R),str(R/'studio')]
import f6_continuity_directives as N
from world import continuity_record as CR,plan_world as PW
from manifest import Manifest
from gateset import Ctx
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):N.Tests.setUpClass()
    @classmethod
    def tearDownClass(cls):N.Tests.tearDownClass()
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name).resolve()
        self.m=Manifest(self.root/'manifest.json',project='continuity-record-fixture')
        _,_,_,_,_,B,u=N.Tests.controls[0]
        for i,k,b,parents in [('plan','plan-2',B[0],[]),('stage','stage',B[1],['plan']),('motion','motion',B[2],['stage']),('ledger',CR.LEDGER,B[3],['plan']),('author',CR.AUTHOR,PW.canon(u),['plan','stage','ledger'])]:
            self.put(i,k,b,parents)
        self.ids=['plan','stage','motion','ledger','author']
        self.derived=CR.compile_selected(self.m,R,{},self.ids)
    def put(self,i,k,b,parents,guards=()):
        p=self.root/(i+'.json');p.write_bytes(b if type(b) is bytes else PW.canon(b));self.m.register(i,k,p.name,parents=parents,guard_parents=guards,draft=True);return Ctx(R,{},p,m=self.m,id=i)
    def test_exact_registered_replay(self):
        for i,fn in [('ledger',CR.source),('author',CR.author)]:
            self.assertEqual([f['verdict'] for f in fn(Ctx(R,{},self.m.file(i),m=self.m,id=i))],['PASS','NEEDS REVIEW'])
        c=self.put('compiled',CR.COMPILE,self.derived,self.ids)
        self.assertEqual([f['verdict'] for f in CR.compile_gate(c)],['PASS','NEEDS REVIEW'])
    def test_wrong_or_guard_only_scope(self):
        c=self.put('guarded',CR.COMPILE,self.derived,self.ids[1:],self.ids[:1]);self.assertEqual(CR.compile_gate(c)[0]['verdict'],'FAIL')
        bad=copy.deepcopy(self.derived);bad['production_eligible']=True
        c=self.put('forged',CR.COMPILE,bad,self.ids);self.assertEqual(CR.compile_gate(c)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
