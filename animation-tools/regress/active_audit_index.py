"""Exact read-only audit test index parity and mutation refusal."""
import sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio')]
from studio.active_gate_audit import AuditTestIndex
import registry as REG
class Tests(unittest.TestCase):
    def test_matches_exact_registry_metadata(self):
        idx=AuditTestIndex()
        for ref in ('f3:a sample number twice: no verdict on a broken clock','f6_aligned_stair_roll:test_aligned_two_native_source_stairs','f3:unknown imaginary test','unregistered:missing', 'm1:CHK-01'):
            self.assertEqual(idx.one(ref),REG.test_exists(ref))
        for name in ('test_two_sources_and_exact_alpha','still','unrelated impossible metadata'):
            self.assertEqual(idx.paths(name),[p for k,p in REG.SUITES.items() if k.startswith('f') and REG.test_exists(k+':'+name)==''])
        self.assertEqual(idx.changed(),[])
    def test_edits_invalidate_snapshot(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);p=r/'suite.py';p.write_text('def test_control():pass\n');i=AuditTestIndex(r,{'f':'suite.py','f-missing':'none.py'})
            self.assertEqual(i.one('f:test_control'),'');self.assertNotEqual(i.one('f:wrong'),'');i.one('f-missing:test_missing');p.write_text('def test_changed():pass\n');(r/'none.py').write_text('def test_missing():pass\n')
            self.assertEqual(set(i.changed()),{'suite.py','none.py'})
if __name__=='__main__':unittest.main()
