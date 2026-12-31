"""Pure mocked Linux probe results, no namespace commands launched by tests."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
import dag_sandbox_preflight as P
class Tests(unittest.TestCase):
    def probe(self,bwrap,unshare):
        calls=[]
        def run(argv,**kw):
            calls.append(argv);return SimpleNamespace(returncode=bwrap if 'bwrap' in argv[0] else unshare,stderr=b'refused fixture' if bwrap and 'bwrap' in argv[0] else b'')
        with patch.object(P.platform,'system',return_value='Linux'),patch.object(Path,'is_file',return_value=True),patch.object(Path,'is_dir',return_value=True),patch.object(P.subprocess,'run',side_effect=run):
            r=P.inspect_linux()
        self.assertFalse(r['available']);self.assertEqual(len(calls),2)
        self.assertIn('--unshare-all',calls[0]);self.assertNotIn('--share-net',calls[0]);self.assertIn('--net',calls[1]);self.assertNotIn('--map-root-user',calls[1])
        self.assertEqual(calls[0][-1],'/usr/bin/true');self.assertEqual(calls[1][-1],'/usr/bin/true')
        return r
    def test_strict_bwrap_refusal_not_replaced_by_unshare(self):
        r=self.probe(1,0);self.assertEqual(r['probes']['bubblewrap_strict']['status'],'REFUSED');self.assertEqual(r['probes']['unshare_namespace_only']['status'],'PASS_NOOP')
    def test_noop_success_never_labels_backend_ready(self):
        r=self.probe(0,0);self.assertFalse(r['available']);self.assertIn('not implemented/verified',r['reason'])
    def test_missing_binaries_and_nonlinux(self):
        with patch.object(P.platform,'system',return_value='Linux'),patch.object(Path,'is_file',return_value=False),patch.object(P.subprocess,'run',side_effect=AssertionError('no executable')):
            self.assertFalse(P.inspect_linux()['available'])
        with patch.object(P.platform,'system',return_value='Darwin'),patch.object(P.subprocess,'run',side_effect=AssertionError('not Linux')):
            self.assertEqual(P.inspect_linux()['probes'],{})
if __name__=='__main__':unittest.main(verbosity=2)
