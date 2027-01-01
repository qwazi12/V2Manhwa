"""Actual unrelated numeric run receipts; duplicate identities cannot be chosen."""
import copy,json,tempfile,unittest
from pathlib import Path
from studio import registry as R

class Tests(unittest.TestCase):
    def test_current_and_stale_duplicate_suite_records_hold_both_orders(self):
        for k in (0,1):
            with self.subTest(context=k),tempfile.TemporaryDirectory() as t:
                root=Path(t);failed=root/'failed';good=root/'good';shared=root/'shared';shared.mkdir()
                checker=root/'check.py';checker.write_text('def check(x):return 3<=x<=6\n' if not k else 'def check(x):return x%7==0\n')
                a,b=(4,8) if not k else (21,15)
                suite=root/'suite.py';other=root/'other.py'
                other.write_text(f'from check import check\nprint("ok OTHER" if check({a}) else "FAIL OTHER")\n')
                def script(x):return f'from check import check\nimport unittest\nclass T(unittest.TestCase):\n def test_pair(self):self.assertTrue(check({x}))\nif __name__=="__main__":unittest.main()\n'
                suites={'actual':'suite.py','other':'other.py'};kw=dict(suites=suites,checkers={'check.py'},root=root)
                row={'checker':'check.py:check'}
                def current(receipts,ref='actual:test_pair'):return R.not_run(ref,row,receipts,R.Digests(root),suites)
                suite.write_text(script(b));self.assertTrue(R.run_suites(['actual'],folder=failed,**kw)['actual'].startswith('exit 1'))
                suite.write_text(script(a));self.assertTrue(R.run_suites(['actual','other'],folder=good,**kw)['actual'].startswith('exit 0'))
                fail=R.read_receipts(failed)['suite.py'];ok=R.read_receipts(good)['suite.py'];unrelated=R.read_receipts(good)['other.py']
                self.assertEqual(current(R.read_receipts(good)),'')
                self.assertTrue(current(R.read_receipts(failed)))
                for sequence in ([fail,ok,unrelated],[ok,fail,unrelated],[ok,copy.deepcopy(ok),unrelated],[ok,dict(fail,ran=None),unrelated]):
                    merged=R.read_receipts(sequence)
                    self.assertIn('duplicate receipt',current(merged))
                    self.assertEqual(current(merged,'other:OTHER'),'')
                # Directory merge order is also not a tie-break policy.
                (shared/'a.json').write_text(json.dumps(fail));(shared/'z.json').write_text(json.dumps(ok))
                self.assertIn('duplicate receipt',current(R.read_receipts(shared)))
if __name__=='__main__':unittest.main(verbosity=2)
