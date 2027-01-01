"""Actual local metadata scope preparation. No media or worker."""
import tempfile,sys,unittest,json
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import media_preflight as P,media_authority as A
import run as R
class Tests(unittest.TestCase):
 def test_prepare_exact_sources_and_code_no_worker(self):
    with tempfile.TemporaryDirectory() as d:
      h=Path(d).resolve();src=h/'source.json';src.write_text('{}');p=h/'project.json';out=h/'out'
      project=dict(name='fixture',stages=[dict(id='source',kind='data',files=[str(src)]),dict(id='master',needs=['source'],inputs=['src:source.json'],run=['{py}',R.MUX_WORKER,'master'],makes=[dict(id='master-file',kind='film',path='masters/24/master.mov',fps=24)])])
      p.write_text(json.dumps(project));digest=A.sha(p.read_bytes())
      with patch.object(R,'coordinator_call',side_effect=AssertionError('must not execute')) as w:
        r=P.prepare(p,digest,out,['master']);w.assert_not_called()
      self.assertFalse(r['media_authorized']);self.assertTrue(r['source_authorization_required'])
      self.assertGreater(r['registered_roots'],1);self.assertFalse(any(out.rglob('*.mov')))
      again=P.prepare(p,digest,out,['master']);self.assertEqual(r['scope_sha256'],again['scope_sha256'])
      src.write_text('{"changed":true}')
      changed=P.prepare(p,digest,out,['master']);self.assertNotEqual(changed['scope_sha256'],r['scope_sha256'])
      with self.assertRaises(ValueError):P.prepare(p,'0'*64,out,['master'])
if __name__=='__main__':unittest.main()
