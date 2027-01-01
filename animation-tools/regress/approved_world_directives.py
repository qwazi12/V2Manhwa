"""Actual registered exact directive copy and mutation; independent signed
upstream gate standing simulated, no actual source signature or media."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from manifest import Manifest
from finish import production_cels as PC
from world import approved_world_directives as A,source_proof as SP,approved_continuity_compile as ACC,plan_world as PW
from motion import worker as W
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.m=Manifest(self.h/'manifest.json','directives-fixture');self.ids=['plan','stage','motion','raw','ledger'];self.guards=['compile']
        self.project={'name':self.m.project,'stages':[dict(id='directives',run=['{py}',A.WORKER,A.MODE],inputs=self.ids,guard_inputs=self.guards,makes=[A.declaration(A.MODE,'directives')])]}
        self.put('plan','plan-2',{});self.put('stage','stage',{},['plan']);self.put('motion','motion',{},['stage'])
        self.put('raw','data',dict(format=SP.TARGETS[A.KIND],actors={},props={},air=None))
        self.put('ledger',SP.KIND,{},self.ids[:4])
        self.put('compile',ACC.KIND,dict(compiled={'directives_sha256':self.pin('raw')['sha256']},roles={k:self.pin(k) for k in ('plan','stage','motion')}),self.ids[:3])
        self.proof={'ledger':{'format':SP.NATIVE_FORMAT,'context':{k:self.pin(k) for k in ('plan','stage','motion')}},'raw':self.m.d['artifacts']['raw'],'missing':[]}
    def put(self,i,k,d,parents=(),draft=False):
        p=self.h/(i+'.json');p.write_bytes(PW.canon(d));self.m.register(i,k,p.name,parents=parents,draft=draft)
    def pin(self,i):return PC.pin(self.m.d['artifacts'][i])
    def scoped(self,proof=None,rows=None):
        from contextlib import ExitStack
        st=ExitStack();st.enter_context(patch.object(Manifest,'source_ok',return_value=True));st.enter_context(patch.object(PC,'approved'));st.enter_context(patch.object(SP,'ledger_inspect',return_value=self.proof if proof is None else proof));st.enter_context(patch.object(ACC,'gate',return_value=[{'verdict':'PASS'}] if rows is None else rows));return st
    def test_exact_registered_approved_directive_adoption(self):
        with self.scoped():
            raw=A.derive(self.m,R,self.project,self.ids,self.guards);self.assertEqual(raw,self.m.file('raw').read_bytes())
            p=self.h/'.staging'/('fixture-'+str(os.getpid()))/'directives-1';p.mkdir(parents=True);r=A.stage_metadata(self.m,R,self.project,self.ids,self.guards,p,A.declaration(A.MODE,'directives'),mode=A.MODE,code_only=False)
            self.assertEqual((p/A.PATH).read_bytes(),raw);self.assertFalse(r['physical_verified']);self.assertFalse(r['visual_verified']);self.assertFalse(r['production_release'])
    def test_missing_or_foreign_source_and_guard(self):
        with self.scoped():
            with self.assertRaisesRegex(ValueError,'continuity guard'):A.derive(self.m,R,self.project,self.ids,[])
            with self.assertRaisesRegex(ValueError,'selected only'):A.derive(self.m,R,self.project,self.ids[:-1],[*self.guards,self.ids[-1]])
        bad=copy.deepcopy(self.proof);bad['ledger']['context']['motion']['sha256']='0'*64
        with self.scoped(proof=bad):
            with self.assertRaisesRegex(ValueError,'foreign reviewed'):A.derive(self.m,R,self.project,self.ids,self.guards)
        with self.scoped(rows=[{'verdict':'NEEDS REVIEW'}]):
            with self.assertRaises(PC.Hold):A.derive(self.m,R,self.project,self.ids,self.guards)
        with self.scoped():
            self.put('compile',ACC.KIND,dict(compiled={'directives_sha256':'0'*64},roles={k:self.pin(k) for k in ('plan','stage','motion')}),self.ids[:3])
            with self.assertRaisesRegex(ValueError,'directive differs'):A.derive(self.m,R,self.project,self.ids,self.guards)
if __name__=='__main__':unittest.main(verbosity=2)
