"""Runner security controls: byte prefixes only, no playable media or release."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
import run as R

class Cases(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.d=Path(self.temp.name)
        self.project=self.d/'project.json';self.out=self.d/'out'
    def project_for(self,kind,path,raw=b'ordinary data',diagnostic=False):
        # Tiny Python writes data/header bytes only. No actual encoded media.
        self.project.write_text(json.dumps(dict(name='test',source=dict(origin='fixture'),stages=[
            dict(id='work',run=['{py}','-c',
                'import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(bytes.fromhex(sys.argv[2]))',
                '{stage}/'+path,raw.hex()],makes=[dict(id='result',kind=kind,path=path)],retries=0,diagnostic=diagnostic)])))
    def preflight(self,kind,path,dest='final.mp4',diagnostic=False):
        self.project_for(kind,path,diagnostic=diagnostic)
        with patch.object(R.subprocess,'run',side_effect=AssertionError('must not start worker')):
            rep,code=R.run(self.project,self.out,quiet=True,release=('result',self.d/dest))
        self.assertEqual(code,3)
        self.assertIsNone(rep['released'])
        self.assertEqual(rep['release']['problems'][0]['code'],'NOT FINAL FILM')
        self.assertFalse((self.d/dest).exists());self.assertFalse(self.out.exists())
    def test_raw_extensionless_release(self):self.preflight('data','output')
    def test_raw_renamed_release(self):self.preflight('report','output.json')
    def test_unexpected_typed_kind_release(self):self.preflight('world','output.json')
    def test_raw_m4v_rejected_before_run(self):
        self.project_for('data','output.m4v')
        rep,code=R.run(self.project,self.out,quiet=True,release=('result',self.d/'final.mp4'))
        self.assertEqual(code,2);self.assertFalse(self.out.exists())
    def test_diagnostic_film_refused(self):self.preflight('film','movie.mp4',diagnostic=True)
    def test_container_extension_mismatch(self):self.preflight('film','movie.mov')
    def test_undeclared_target(self):
        self.project_for('film','movie.mp4')
        rep,code=R.run(self.project,self.out,quiet=True,release=('unknown',self.d/'final.mp4'))
        self.assertEqual(code,3);self.assertFalse(self.out.exists())
    def test_valid_target_preflight_still_requires_gates(self):
        self.project_for('film','movie.mov')
        p,_,_=R.load(self.project,self.out)
        self.assertIsNone(R.release_target(p,('result',self.d/'final.mov'),R.PL.POLICY))
        policy=dict(R.PL.POLICY,human={})
        self.assertIsNotNone(R.release_target(p,('result',self.d/'final.mov'),policy))
    def test_staged_raw_media_header_disguised(self):
        hdr=b'\x00\x00\x00\x10ftypisom\x00\x00\x00\x00'
        self.project_for('data','output',hdr)
        rep,code=R.run(self.project,self.out,quiet=True)
        self.assertEqual(code,1);self.assertEqual(rep['stages'][0]['state'],'FAILED')
        self.assertIn('media bytes disguised',rep['stages'][0]['why'][0])
        self.assertNotIn('result',rep['files']);self.assertFalse((self.out/'output').exists())
    def test_data_control_remains_supported(self):
        self.project_for('data','output.json',b'{"test":true}')
        rep,code=R.run(self.project,self.out,quiet=True)
        self.assertEqual(rep['stages'][0]['state'],'RAN')
        self.assertEqual((self.out/'output.json').read_bytes(),b'{"test":true}')
    def test_prefix_is_not_film_approval(self):
        p=self.d/'header';p.write_bytes(b'\x89PNG\r\n\x1a\n')
        self.assertTrue(R.media_signature(p));self.assertFalse(R.movie_signature(p))
        p.write_bytes(b'\x00\x00\x00\x10ftypisom\x00\x00\x00\x00')
        self.assertTrue(R.movie_signature(p))
if __name__=='__main__':unittest.main()
