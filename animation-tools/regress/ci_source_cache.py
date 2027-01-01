"""Frozen source classifier regression, only inert text is inspected, not run."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ci_source as C

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.here=self.root/'regress';self.here.mkdir();(self.root/'tools').mkdir()
        self.context=patch.multiple(C,ROOT=self.root,HERE=self.here);self.context.start();self.addCleanup(self.context.stop)
    def put(self,path,text):
        p=self.root/path;p.write_text(text);return p
    def fixture(self):
        # These are inert source files. No source code is executed.
        self.put('tools/first.py','import second\n')
        self.put('tools/second.py','import first\nimport wave\n')
        self.put('regress/helper.py','import first\ndef useful(): return 1\n')
        self.put('regress/suite_a.py','from helper import useful\np.write_bytes(data)\nprint("test.mov")\n')
        self.put('tools/direct.py','import PIL\n')
        self.put('regress/suite_cmd.py','subprocess.run(["python","tools/direct.py"])\n')
        self.put('regress/suite_runs.py','subprocess.run(["python","regress/suite_a.py"])\n')
        self.put('regress/suite_doc.py','"""ffmpeg wave RIFF are mentioned only in docs."""\nprint("test")\n')
        self.put('regress/suite_bad.py','def syntax(\n')
        self.put('regress/suite_no_command.py','unused = "tools/direct.py"\nprint(1)\n')
    def test_preserve_direct_transitive_command_and_helper(self):
        self.fixture();r=C.classify(C.index())
        self.assertEqual(r['helper.py'],dict(kind='HELPER',defer=[]))
        self.assertEqual(r['suite_a.py']['defer'],['it names media files (.mov), writes binary files and reaches wave through its imports'])
        self.assertEqual(r['suite_cmd.py']['defer'],['its commands name tools/direct.py: direct.py imports PIL'])
        self.assertEqual(r['suite_runs.py']['runs'],['suite_a.py'])
        self.assertEqual(r['suite_runs.py']['defer'],['it runs suite_a.py, which is deferred'])
        self.assertEqual(r['suite_doc.py']['defer'],[])
        self.assertEqual(r['suite_no_command.py']['defer'],[])
        self.assertEqual(r['suite_bad.py']['defer'],['it cannot be parsed, so it cannot be read before it is run'])
    def test_modified_and_reverted_source_between_runs(self):
        self.fixture();old=C.classify(C.index());p=self.root/'tools/second.py';original=p.read_bytes()
        p.write_text('import first\n')
        changed=C.classify(C.index());self.assertEqual(changed['suite_a.py']['defer'],[]);self.assertEqual(changed['suite_runs.py']['defer'],[])
        p.write_bytes(original);self.assertEqual(C.classify(C.index()),old)
    def test_new_module_invalidates_old_index(self):
        self.put('regress/suite.py','import future\np.write_bytes(data)\nprint("x.mov")\n')
        by=C.index();self.assertEqual(C.classify(by)['suite.py']['defer'],[])
        self.put('tools/future.py','import wave\n')
        with self.assertRaises(C.AnalysisChanged):C.classify(by)
        self.assertTrue(C.classify(C.index())['suite.py']['defer'])
    def test_changed_and_restored_during_one_analysis_refuses(self):
        self.fixture();p=self.root/'tools/second.py';raw=p.read_bytes();st=p.stat()
        original=C.FrozenAnalysis.verify_unchanged
        def changed(a):
            p.write_bytes(b'import first\n');p.write_bytes(raw)
            os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
            original(a)
        with patch.object(C.FrozenAnalysis,'verify_unchanged',changed):
            with self.assertRaises(C.AnalysisChanged):C.classify(C.index())
    def test_changed_named_script_reclassified(self):
        self.fixture();r=C.classify(C.index());p=self.root/'tools/direct.py';p.write_text('import pathlib\n')
        self.assertEqual(C.classify(C.index())['suite_cmd.py']['defer'],[])
        p.write_text('import PIL\n');self.assertEqual(C.classify(C.index()),r)

if __name__=='__main__':unittest.main()
