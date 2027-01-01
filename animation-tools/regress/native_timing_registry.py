"""Exact actual registry dispatch for reviewed narration successor, no audio/media."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
import registry as REG,gateset as GS
from narration import timing_record as NTR
from studio import source_routes as CSR
class Tests(unittest.TestCase):
    def test_native_timing_emits_only_actual_gates(self):
        r=REG.Registry();self.assertIs(GS.ROUTES['plan-2']['plan'][0],CSR.plan_gate)
        self.assertIn('plan-2/plan',r.wires[('narration/timing_record.py','adopt_gate')]);self.assertIn(NTR.plan_gate,REG.references(CSR.plan_gate)[0])
        for n,g in [('NTR-01','source-audio'),('NTR-02','timing'),('NTR-03','timing'),('NTR-04','plan')]:
            self.assertEqual(r.qualify(n,g),n)
            for foreign in {'source-audio','timing','plan','reviewed-timing','film'}-{g}:self.assertIsNone(r.qualify(n,foreign))
        self.assertFalse(any(x.startswith('NOT WIRED') for x in r.gaps.get('NTR-04',[])))
    def test_catalog_nested_scope_actual_route(self):
        from series import approved_chapter_coverage as A,chapter_coverage_record as C,catalog as CAT
        r=REG.Registry();route='approved-chapter-coverage/approved-chapter-coverage'
        self.assertIn(A.gate,REG.references(GS.approved_chapter_coverage_gate)[0])
        self.assertIn(CAT.coverage,REG.references(C.selected)[0])
        for fn in ('coverage','_agree'):self.assertIn(route,r.wires[('series/catalog.py',fn)])
        for n in range(1,8):self.assertFalse(any(x.startswith('NOT WIRED') for x in r.gaps.get(f'CAT-COV-{n:02d}',[])))
if __name__=='__main__':unittest.main()
