"""Metadata-only independent review job boundaries; no film generated."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from manifest import Manifest
from film import semantic_jobs_record as R,semantic_review_jobs as J
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name);m=Manifest(h/'manifest.json','fixture')
        f=h/'not-a-film.json';f.write_text('{"fixture":"not a playable film"}');m.register('film','film',f.name,draft=True)
        d={'format':J.VERSION,'batch_frames':12,'status':'BLOCKED_NO_LIVE_DECODED_WITNESS','provider_dispatch':False}
        p=h/'jobs.json';p.write_bytes(J.canon(d));return m,p,d
    def test_no_film_or_guard_only(self):
        m,p,d=self.fixture();m.register('j',R.KIND,p.name,guard_parents=['film'],draft=True)
        self.assertEqual(GS.run_gates(m,'j',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='j'))['semantic-jobs'],'FAIL')
    def test_current_missing_witness_stays_hold(self):
        m,p,d=self.fixture();m.register('j',R.KIND,p.name,parents=['film'],draft=True)
        # Explicit metadata-only mock expected scope, cannot confer actual decode.
        with patch.object(R,'prepare',return_value=d):
            self.assertEqual(GS.run_gates(m,'j',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='j'))['semantic-jobs'],'NEEDS REVIEW')
            forged=dict(d,status='CURRENT_DECODED_PIXELS_REVIEW_PENDING');p.write_bytes(J.canon(forged));m.register('j',R.KIND,p.name,parents=['film'],draft=True)
            self.assertEqual(GS.run_gates(m,'j',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='j'))['semantic-jobs'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
