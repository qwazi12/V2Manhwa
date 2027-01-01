"""Real data-only suite outputs; a successful row in failed suite is held."""
import copy,tempfile,unittest
from pathlib import Path
from studio import registry as R

class Tests(unittest.TestCase):
    def test_two_actual_suite_runs_successful_row_nonzero_exit_is_held(self):
        for k in (0,1):
            with self.subTest(context=k),tempfile.TemporaryDirectory() as t:
                root=Path(t);folder=root/'receipts';checker=root/'check.py';suite=root/'test.py'
                checker.write_text('def check(x):return 0<x<3\n' if not k else 'def check(x):return x % 5 == 0\n')
                good,bad=(2,8) if not k else (15,7)
                code=f'from check import check\nimport unittest\nclass T(unittest.TestCase):\n def test_pair(self):\n  self.assertTrue(check({good}))\n  self.assertFalse(check({bad}))\n def test_z_other(self):\n  self.assertTrue(check({{value}}))\nif __name__=="__main__":unittest.main()\n'
                kw=dict(names=['actual'],folder=folder,suites={'actual':'test.py'},checkers={'check.py'},root=root,keep_logs=True)
                row={'checker':'check.py:check'}
                def check(rec=None):
                    return R.not_run('actual:test_pair',row,rec if rec is not None else R.read_receipts(folder),R.Digests(root),kw['suites'])
                suite.write_text(code.format(value=bad));result=R.run_suites(**kw)
                self.assertTrue(result['actual'].startswith('exit 1'))
                rec=R.read_receipts(folder)['test.py']
                self.assertIn(dict(test='test_pair',state='ok'),rec['ran'])
                self.assertIn(dict(test='test_z_other',state='FAIL'),rec['ran'])
                self.assertIn('suite exit',check())
                suite.write_text(code.format(value=good));result=R.run_suites(**kw)
                self.assertTrue(result['actual'].startswith('exit 0'));self.assertEqual(check(),'')
                # Explicit invalid metadata controls, never an accepted fake
                # receipt. These are built only from the genuine positive.
                rec=R.read_receipts(folder)
                for status in (False,True,'0',None,0.0,1,-9):
                    altered=copy.deepcopy(rec);altered['test.py']['exit']=status
                    self.assertIn('suite exit',check(altered))
                altered=copy.deepcopy(rec);del altered['test.py']['exit'];self.assertIn('suite exit',check(altered))

if __name__=='__main__':unittest.main(verbosity=2)
