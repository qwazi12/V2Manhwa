"""Performance-only syntax cache: no stale source or resolved path cache."""
import os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio.code_closure import imports,parsed_imports,FrozenClosure,ClosureChanged
from unittest.mock import patch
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
    def test_frozen_traversal_exact_order_and_hashes(self):
        import hashlib
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();(root/'pkg').mkdir()
            files={'main.py':'import pkg.a\nimport extra\n','pkg/__init__.py':'from . import a\n','pkg/a.py':'from . import b\n','pkg/b.py':'import extra\n','extra.py':'x=1\n'}
            for name,raw in files.items():(root/name).write_text(raw)
            def old(p,seen):
                if p not in seen:
                    seen[p]=hashlib.sha256(p.read_bytes()).hexdigest()
                    for child in imports(p,root):old(child,seen)
                return seen
            p=root/'main.py';expected=old(p,{})
            got=FrozenClosure(root).walk(p,{},hashes=True)
            self.assertEqual(list(got.items()),list(expected.items()))
            self.assertEqual(len(got),len(files))
    def test_frozen_traversal_source_edit_revert_detected_and_fresh(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();p=root/'main.py';a=root/'a.py'
            p.write_text('import a\n');a.write_text('x=1\n')
            verify=FrozenClosure.verify
            def mutate(scan):
                old=a.stat();a.write_text('x=2\n');a.write_text('x=1\n')
                os.utime(a,ns=(old.st_atime_ns,old.st_mtime_ns))
                return verify(scan)
            with patch.object(FrozenClosure,'verify',mutate):
                with self.assertRaises(ClosureChanged):FrozenClosure(root).walk(p,{})
            self.assertEqual(set(FrozenClosure(root).walk(p,{})),{p,a})
    def test_frozen_traversal_new_candidate_detected_and_fresh(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();p=root/'main.py';a=root/'a.py'
            p.write_text('import a\n')
            verify=FrozenClosure.verify
            def mutate(scan):
                a.write_text('x=1\n')
                return verify(scan)
            with patch.object(FrozenClosure,'verify',mutate):
                with self.assertRaises(ClosureChanged):FrozenClosure(root).walk(p,{})
            self.assertEqual(set(FrozenClosure(root).walk(p,{})),{p,a})
    def test_frozen_multi_entry_order_and_first_read_provenance(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t).resolve();a=r/'a.py';b=r/'b.py';shared=r/'common.py';new=r/'newmodule.py'
            a.write_text('import common\n');b.write_text('import common\nimport newmodule\n');shared.write_text('x=1\n')
            paths=[a,b,a]
            old=[FrozenClosure(r).walk(x,{},hashes=True) for x in paths]
            got=FrozenClosure(r).walk_many(paths,hashes=True)
            self.assertEqual([list(x.items()) for x in old],[list(x.items()) for x in got])
            first=FrozenClosure(r);actual=first.children;seen=[]
            def changed(p,raw):
                seen.append(p)
                if p==b:
                    stamp=shared.stat();shared.write_text('x=2\n');shared.write_text('x=1\n');os.utime(shared,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
                return actual(p,raw)
            with patch.object(first,'children',side_effect=changed):
                with self.assertRaises(ClosureChanged):first.walk_many(paths)
            self.assertEqual(seen.count(shared),1) # never overwrite first-read stamp
            self.assertEqual(FrozenClosure(r).walk_many(paths,hashes=True),old)
            scan=FrozenClosure(r);verify=scan.verify
            def added():
                new.write_text('x=2\n');return verify()
            with patch.object(scan,'verify',side_effect=added):
                with self.assertRaises(ClosureChanged):scan.walk_many(paths)
            self.assertIn(new,FrozenClosure(r).walk_many(paths)[1]);self.assertNotIn(new,FrozenClosure(r).walk_many(paths)[0])
if __name__=='__main__':unittest.main(verbosity=2)
