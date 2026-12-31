"""Pure mocked execution boundary tests. No FFmpeg, media, render or source art.
A returned success receipt here is ONLY a fake process/decoder/staging control.
"""
import contextlib,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'film'));import mux_worker as MW, final_on_record as FIN

class FakeManifest:
    project='synthetic metadata only';path='/not-real/manifest.json';trust='/not-real/trust'
    @contextlib.contextmanager
    def _lock(self):yield
    def _load(self):pass

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.out=self.base/'master.mov';self.m=FakeManifest();self.I=dict(rate=[24,1],size=[320,180],master=MW.MASTER);self.rows=[dict(n=0,i=0,shot='s',time=[0,1])];self.D=dict(intent=dict(id='intent',version=1,fingerprint='e'*64,sha256='f'*64),parents={'motion':dict(id='motion',sha256='a'*64)},source_sha256='b'*64,pcm_sha256='c'*64,samples_per_channel=2000,frames_dir='/not-real/frames',mix_path='/not-real/mix.wav');self.pins={'ffmpeg':dict(path='/not-real/ffmpeg',sha256='d'*64),'ffprobe':dict(path='/not-real/ffprobe',sha256='e'*64)};self.findings=[dict(rule=r,verdict='PASS',observed='mocked decoder only') for r in ('FIN-02','FIN-03','FIN-04')]+[dict(rule='FIN-05',verdict='NEEDS REVIEW',observed='no playback')]
        self.fake={}
        for name,val in [('_fresh',(self.m,self.I,self.rows,self.D)),('preflight',(self.I,self.rows,self.D)),('_pins',self.pins),('command',['/not-real/ffmpeg','-n','mocked-only']),('_file_identity',dict(sha256='9'*64,bytes=123)),('_verify_child',self.findings),('_publish',self.out)]:
            p=mock.patch.object(MW,name,return_value=val);self.fake[name]=p.start();self.addCleanup(p.stop)
        p=mock.patch.object(MW.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=b'fake metadata',stderr=b''));self.run_fake=p.start();self.addCleanup(p.stop)
    def runit(self,enable=True,rule=FIN.RULES):return MW.execute(self.m,{'gates':{'film':{'final-decoded':rule}}},'intent',self.out,'/not-real/ffmpeg','d'*64,'/not-real/ffprobe','e'*64,production_enable=enable,timeout=10)
    def assert_no_media(self):self.assertFalse(self.out.exists());self.assertFalse(any(self.base.glob('.master-mux-*')))
    def test_guard_requires_explicit_enable(self):
        for v in (False,None,1,'yes'):
            with self.assertRaises(MW.Refused):self.runit(v)
        self.fake['_fresh'].assert_not_called();self.run_fake.assert_not_called();self.assert_no_media()
    def test_approved_mocked_process_and_decode(self):
        r=self.runit();self.assertEqual(r['status'],'NEEDS REVIEW');self.assertEqual(r['authority'],'LOCAL_CANDIDATE_NOT_RELEASE_OR_PLAYBACK_APPROVAL');self.assertEqual(r['output']['sha256'],'9'*64);self.assertEqual(r['registration']['required_parents'],['intent','motion']);self.assertEqual(r['registration']['gate'],'final-decoded');self.assertEqual(r['registration']['rule_version'],FIN.RULES);self.run_fake.assert_called_once();self.fake['_verify_child'].assert_called_once();self.fake['_publish'].assert_called_once();self.assert_no_media()
    def test_stale_final_decoder_policy(self):
        with self.assertRaises(MW.Refused):self.runit(rule='final-decoded-1')
        self.fake['_fresh'].assert_not_called();self.run_fake.assert_not_called();self.assert_no_media()
    def test_source_revoked_before_encode(self):
        self.fake['_fresh'].side_effect=[(self.m,self.I,self.rows,self.D),MW.Refused('source revoked')]
        with self.assertRaises(MW.MuxFailed) as e:self.runit()
        self.assertEqual(e.exception.receipt['status'],'FAIL_NO_OUTPUT_PUBLISHED');self.run_fake.assert_not_called();self.fake['_publish'].assert_not_called();self.assert_no_media()
    def test_process_failure(self):
        self.run_fake.return_value=SimpleNamespace(returncode=7,stdout=b'fake',stderr=b'failure')
        with self.assertRaises(MW.MuxFailed) as e:self.runit()
        self.assertEqual(e.exception.receipt['phase'],'encode');self.assertEqual(e.exception.receipt['exit'],7);self.fake['_verify_child'].assert_not_called();self.fake['_publish'].assert_not_called();self.assert_no_media()
    def test_wrong_decode_or_missing_evidence(self):
        for f in [[dict(rule='FIN-03',verdict='FAIL')],self.findings[:-1],self.findings[1:]]:
            self.fake['_verify_child'].return_value=f
            with self.assertRaises(MW.MuxFailed) as e:self.runit()
            self.assertEqual(e.exception.receipt['phase'],'decode');self.fake['_publish'].assert_not_called();self.assert_no_media()
    def test_changed_staged_movie(self):
        self.fake['_file_identity'].side_effect=[dict(sha256='a'*64,bytes=1),dict(sha256='b'*64,bytes=1)]
        with self.assertRaises(MW.MuxFailed) as e:self.runit()
        self.assertEqual(e.exception.receipt['phase'],'decode');self.fake['_publish'].assert_not_called();self.assert_no_media()
    def test_intent_changed_before_publish(self):
        self.fake['preflight'].return_value=(dict(self.I,rate=[48,1]),self.rows,self.D)
        with self.assertRaises(MW.MuxFailed) as e:self.runit()
        self.assertEqual(e.exception.receipt['phase'],'publish');self.fake['_publish'].assert_not_called();self.assert_no_media()
    def test_no_overwrite(self):
        self.out.mkdir() # existing directory, NOT a media file
        with self.assertRaises(MW.Refused):self.runit()
        self.fake['_fresh'].assert_not_called();self.run_fake.assert_not_called();self.assertTrue(self.out.is_dir())

class AtomicTextControl(unittest.TestCase):
    def test_publish_no_replace(self):
        # Actual atomic hard-link mechanism on text only; no audio/video/image.
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'original.txt';b=p/'result.txt';a.write_text('metadata');MW._publish(a,b);self.assertEqual(b.read_text(),'metadata');c=p/'other.txt';c.write_text('other')
            with self.assertRaises(FileExistsError):MW._publish(c,b)
            self.assertEqual(b.read_text(),'metadata')
if __name__=='__main__':unittest.main(verbosity=2)
