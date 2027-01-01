"""Actual immutable source-only capability worker, no media."""
import sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from manifest import Manifest
from studio import capability_record as C
from motion import worker as W
from f_world_record_worker import entries
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();m=Manifest(h/'manifest.json','fixture');f=h/'source.txt';f.write_text('In a garden, a gardener walks. The gardener stops.');m.register('source','data',f.name);return m,h
    def test_worker_actual_gate(self):
        m,h=self.fixture();snap=h/'inputs.json';snap.write_bytes(W.canon(entries(m,['source'])));out=h/'out';r=subprocess.run([sys.executable,str(ROOT/'studio/capability_record.py'),'--inputs',str(snap),'--source','source','--mode','typed-text','--output',str(out),'--diagnostic'],cwd=ROOT,capture_output=True,text=True,timeout=90)
        self.assertEqual(r.returncode,0,r.stderr+r.stdout);p=out/'capability.json';m.register('cap',C.KIND,str(p.relative_to(h)),parents=['source'],draft=True)
        self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='cap'))['inventory'],'NEEDS REVIEW')
        self.assertTrue(any(x['verdict']=='PASS' for x in m.verdict('cap','inventory')['evidence']))
    def test_foreign_or_tampered(self):
        m,h=self.fixture();d=C.derive(entries(m,['source']),'source','typed-text');p=h/'cap.json';d['report']['production_ready']=True;p.write_bytes(W.canon(d));m.register('cap',C.KIND,p.name,parents=['source'],draft=True)
        self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='cap'))['inventory'],'FAIL')
        d=C.derive(entries(m,['source']),'source','typed-text');p.write_bytes(W.canon(d));m.register('cap',C.KIND,p.name,guard_parents=['source'],draft=True)
        self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='cap'))['inventory'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
