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
    def test_queue_ack_scope(self):
        current=dict(status='CURRENT_DECODED_PIXELS_REVIEW_PENDING',authority='LIVE_TECHNICAL_WITNESS_ONLY',scope_id='a'*64,final_witness_sha256='b'*64,jobs=[{'id':'f1'},{'id':'f2'}],whole_shot_review=[{'id':'shot'}])
        a=R.acknowledgment(current);self.assertEqual(a[0]['jobs'],['f1','f2']);self.assertEqual(a[0]['whole_shot_units'],['shot'])
        self.assertNotEqual(a,R.acknowledgment(dict(current,scope_id='c'*64)))
        for bad in (dict(current,jobs=[]),dict(current,jobs=[{'id':'f1'},{'id':'f1'}]),dict(current,status='BLOCKED_NO_LIVE_DECODED_WITNESS'),dict(current,final_witness_sha256='fake')):
            self.assertRaises(ValueError,R.acknowledgment,bad)
    def test_no_media_stage_authority(self):
        from studio import run,media_authority as MA
        d=R.declaration('job',24);s=dict(id='job',diagnostic=True,inputs=['film'],run=['{py}',R.WORKER,R.KIND],makes=[d])
        self.assertEqual(run.coordinator_mode(s),R.KIND);self.assertTrue(run.media_stage(s))
        self.assertEqual(MA.roster({'stages':[s]},['job'],run.coordinator_mode,run.MEDIA_MODES)[0]['mode'],R.KIND)
        with self.assertRaises(ValueError):run.coordinator_mode(dict(s,diagnostic=False))
        with self.assertRaises(ValueError):run.coordinator_call(R.KIND,None,{},['film'],[],None,declared=d,approved_media=False)
        with self.assertRaises(ValueError):R.stage(None,None,{},['film'],[],None,d,approved_media=True)
        m,p,_=self.fixture();m.register('j',R.KIND,p.name,parents=['film'],draft=True)
        self.assertEqual(R.dispatch(GS.Ctx(ROOT,{},p,m=m,id='j'))[0]['verdict'],'NEEDS REVIEW')
if __name__=='__main__':unittest.main(verbosity=2)
