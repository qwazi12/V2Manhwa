"""Real unrelated numeric unittest suites, not synthetic successful receipts."""
import copy,tempfile,unittest
from pathlib import Path
from studio import registry as R

class Tests(unittest.TestCase):
    def test_exact_unittest_name_and_single_occurrence(self):
        for k in (0,1):
            with self.subTest(context=k),tempfile.TemporaryDirectory() as t:
                root=Path(t);folder=root/'receipts';checker=root/'check.py';suite=root/'suite.py'
                checker.write_text('def check(x):return 3<=x<=6\n' if not k else 'def check(x):return x%7==0\n')
                good,bad=(4,9) if not k else (21,15)
                header=f'import unittest\nfrom check import check\nclass A(unittest.TestCase):\n def test_pair(self):\n  self.assertTrue(check({good}))\n  self.assertFalse(check({bad}))\n def test_pair_extended(self):\n  self.assertTrue(check({good}))\n'
                kw=dict(names=['actual'],folder=folder,suites={'actual':'suite.py'},checkers={'check.py'},root=root)
                row={'checker':'check.py:check'}
                def check(name='test_pair'):return R.not_run('actual:'+name,row,R.read_receipts(folder),R.Digests(root),kw['suites'])
                suite.write_text(header+'if __name__=="__main__":unittest.main(defaultTest="A.test_pair_extended")\n')
                self.assertTrue(R.run_suites(**kw)['actual'].startswith('exit 0'))
                self.assertEqual(check('test_pair_extended'),'')
                self.assertIn('no such test',check())
                dup=f'class B(unittest.TestCase):\n def test_pair(self):\n  self.assertTrue(check({good}))\n'
                suite.write_text(header+dup+'if __name__=="__main__":unittest.main()\n')
                self.assertTrue(R.run_suites(**kw)['actual'].startswith('exit 0'))
                self.assertIn('ambiguous',check())
                self.assertEqual(check('test_pair_extended'),'')
                suite.write_text(header+'if __name__=="__main__":unittest.main()\n')
                self.assertTrue(R.run_suites(**kw)['actual'].startswith('exit 0'))
                self.assertEqual(check(),'');self.assertEqual(check('test_pair_extended'),'')
                self.assertIn('no such test',check('test_PAIR'))
                rec=R.read_receipts(folder)
                for malformed in (None,{'test':5,'state':'ok'},{'test':'test_pair','state':None}):
                    badrec=copy.deepcopy(rec);badrec['suite.py']['ran'].append(malformed)
                    self.assertIn('malformed test rows',R.not_run('actual:test_pair',row,badrec,R.Digests(root),kw['suites']))
    def test_legacy_report_id_with_description_unchanged(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);folder=root/'receipts';(root/'check.py').write_text('x=3\n');(root/'suite.py').write_text('from check import x\nprint("ok CASE-1 measured three" if x==3 else "FAIL CASE-1 wrong")\n')
            kw=dict(names=['actual'],folder=folder,suites={'actual':'suite.py'},checkers={'check.py'},root=root)
            self.assertTrue(R.run_suites(**kw)['actual'].startswith('exit 0'))
            self.assertEqual(R.not_run('actual:CASE-1',{'checker':'check.py'},R.read_receipts(folder),R.Digests(root),kw['suites']),'')
if __name__=='__main__':unittest.main(verbosity=2)
