"""Performance-only syntax cache: no stale source or resolved path cache."""
import os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio.code_closure import imports,parsed_imports
import lineage
class Tests(unittest.TestCase):
    def test_exact_bytes_edit_revert_and_new_local_module_discovery(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();p=root/'main.py';a=root/'aaaa.py';b=root/'bbbb.py'
            p.write_bytes(b'import aaaa\n');a.write_text('x=1')
            self.assertIn(a,imports(p,root));self.assertNotIn(b,imports(p,root))
            orig=p.stat();p.write_bytes(b'import bbbb\n');os.utime(p,ns=(orig.st_atime_ns,orig.st_mtime_ns))
            self.assertNotIn(a,imports(p,root));self.assertNotIn(b,imports(p,root))
            b.write_text('x=2');self.assertIn(b,imports(p,root)) # same code, new filesystem candidate
            b.unlink();self.assertNotIn(b,imports(p,root))
            p.write_bytes(b'import aaaa\n');os.utime(p,ns=(orig.st_atime_ns,orig.st_mtime_ns));self.assertIn(a,imports(p,root))
    def test_exact_named_file_edit_and_new_or_removed_candidate(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();p=root/'code.py';a=root/'aaaa.json';b=root/'bbbb.json'
            p.write_bytes(b'X="aaaa.json"\n');a.write_text('{}')
            self.assertEqual(lineage.files_named([p],root),[('code.py names the file aaaa.json',a)])
            orig=p.stat();p.write_bytes(b'X="bbbb.json"\n');os.utime(p,ns=(orig.st_atime_ns,orig.st_mtime_ns))
            self.assertEqual(lineage.files_named([p],root),[])
            b.write_text('{}');self.assertEqual(lineage.files_named([p],root),[('code.py names the file bbbb.json',b)])
            b.unlink();self.assertEqual(lineage.files_named([p],root),[])
            p.write_bytes(b'X="aaaa.json"\n');self.assertEqual(lineage.files_named([p],root),[('code.py names the file aaaa.json',a)])
if __name__=='__main__':unittest.main(verbosity=2)
