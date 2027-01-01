"""Actual disposable permission-reviewed original catalog coverage controls."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from series import approved_chapter_coverage as A,chapter_coverage_record as C,catalog as CAT
from a1_series_catalog import Fixture,P1,P2
import keys
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.h=Path(self.tmp.name).resolve();self.trust,self.people=keys.make(self.h/'trust',{'owner':'owner','reviewer':'reviewer'})
    def d(self,k):
        f=Fixture(self.h/k,k,self.people['owner'],self.trust);p=f.plan()
        if k=='harbor':
            p['events'][0].update(actor='dock-worker',recipient=None,props=['rope']);p['events'][1].update(actor='dock-worker')
        return dict(format=C.RULES,production_blocking=True,assembly_sha256=None,coverage=f.cov(),semantic_findings=f.sem(p))
    def test_actual_catalog_coverage_controls(self):
        for k in ('orchard','harbor'):
            z=A.evaluate(self.d(k));self.assertEqual(z['panel_count'],2);self.assertFalse(z['rendered_visual_verified']);self.assertFalse(z['narration_verified'])
    def test_bad_or_held_source_coverage(self):
        d=self.d('orchard');q=copy.deepcopy(d);q['coverage']['rows'].append(q['coverage']['rows'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'):A.evaluate(q)
        q=copy.deepcopy(d);q['semantic_findings'].append(dict(verdict='FAIL',rule='source discrepancy'))
        with self.assertRaisesRegex(ValueError,'coverage/semantics fail'):A.evaluate(q)
        q=copy.deepcopy(d);q['semantic_findings'].append(dict(verdict='NEEDS REVIEW',rule='unresolved source'))
        self.assertTrue(A.evaluate(q)['unresolved'])
if __name__=='__main__':unittest.main()
