"""Current selected chapter package/record requirement, metadata only."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from manifest import Manifest
from studio import source_routes as R
from motion import worker as W
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def test_current_signed_record_exact_plan(self):
        import f_chapter_source_record as T
        T.Tests.setUpClass();self.addCleanup(T.Tests.tearDownClass)
        f=T.Tests();f.setUp();self.addCleanup(f.doCleanups);f.build();m=f.m
        p=f.d/'plan.json';p.write_bytes(W.canon({'format':'plan-2'}));m.register('plan','plan-2',p.name,parents=['package','record'])
        c=GS.Ctx(ROOT,{},p,m=m,id='plan')
        self.assertEqual(R.chapter_plan(c)[0]['verdict'],'PASS')
        raw=Path(f.source['catalog']['path']);raw.write_bytes(raw.read_bytes()+b' ')
        self.assertEqual(R.chapter_plan(c)[0]['verdict'],'FAIL')
    def test_missing_or_foreign_record(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t);m=Manifest(h/'manifest.json','fixture')
            def put(i,k,d,parents=(),guards=(),draft=False):
                p=h/(i+'.json');p.write_bytes(W.canon(d));m.register(i,k,p.name,parents=parents,guard_parents=guards,draft=draft);return p
            put('pkg','data',{'format':'chapter-reader-package-1','fixture':True})
            p=put('plan','plan-2',{'format':'plan-2'},['pkg'])
            c=GS.Ctx(ROOT,{},p,m=m,id='plan');self.assertEqual(R.chapter_plan(c)[0]['verdict'],'FAIL')
            m.register('plan','plan-2',p.name,parents=['pkg'],draft=True);self.assertEqual(R.chapter_plan(c)[0]['verdict'],'NEEDS REVIEW')
            put('replay','chapter-source-record',{'package':{'id':'foreign'}},['pkg'])
            m.register('plan','plan-2',p.name,parents=['pkg','replay'],draft=True);self.assertEqual(R.chapter_plan(c)[0]['verdict'],'FAIL')
            m.register('plan','plan-2',p.name,parents=['pkg'],guard_parents=['replay'],draft=True);self.assertEqual(R.chapter_plan(c)[0]['verdict'],'NEEDS REVIEW')
            self.assertEqual(PL.POLICY['gates']['chapter-source-record']['source-context'],R.CSR_RULE)
if __name__=='__main__':unittest.main(verbosity=2)
