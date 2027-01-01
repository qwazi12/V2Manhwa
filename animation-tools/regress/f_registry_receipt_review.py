"""Actual data-only unittest runs and exact local Git metadata; no media."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from studio import registry_receipt_review as R

def git(p,*args):
    return subprocess.check_output(['git','-C',str(p),*args],stderr=subprocess.STDOUT).decode().strip()
class Tests(unittest.TestCase):
    def test_two_distinct_genuine_scopes_stale_and_modified(self):
        for k in (0,1):
            with self.subTest(context=k),tempfile.TemporaryDirectory() as t:
                repo=Path(t);root=repo/'tools';root.mkdir();(root/'regress').mkdir()
                git(repo,'init','-q');git(repo,'config','user.name','Fixture');git(repo,'config','user.email','fixture@example.invalid')
                # Two unrelated numerical predicates, actual unittest output
                # captured exactly. Receipt created by actual registry helper.
                checker=root/'check.py';suite=root/'regress'/'case.py';other=root/'unrelated.txt'
                checker.write_text('def check(n): return 0 <= n < 4\n' if not k else 'def check(n): return n % 5 == 0\n')
                good,bad=(2,9) if not k else (15,13)
                suite.write_text(f'import sys,unittest\nfrom pathlib import Path\nsys.path.insert(0,str(Path(__file__).resolve().parents[1]))\nfrom check import check\nclass T(unittest.TestCase):\n def test_pair(self):\n  self.assertTrue(check({good}))\n  self.assertFalse(check({bad}))\nif __name__=="__main__":unittest.main()\n')
                other.write_text('original');git(repo,'add','.');git(repo,'commit','-qm','fixture code');commit=git(repo,'rev-parse','HEAD')
                p=subprocess.run([sys.executable,str(suite),'-v'],cwd=root,capture_output=True,text=True,check=True)
                log=p.stdout+'\n'+p.stderr;lb=log.encode();receipt=R.REG.receipt('regress/case.py',R.REG.tests_that_ran(log),{'check.py'},p.returncode,log,root)
                raw=json.dumps(receipt).encode();row=dict(id='fixture/rule',checker='check.py:check',controls=['case:test_pair'],faults=['case:test_pair'])
                def review(rr=raw,ll=lb,**edits):
                    kw=dict(receipt_sha256=R.sha(raw),log_sha256=R.sha(lb),source_commit=commit,root=root,row=row,ref='case:test_pair',suites={'case':'regress/case.py'})
                    kw.update(edits);return R.verify(rr,ll,**kw)
                v=review();self.assertEqual(v['status'],'EXACT_PINNED_RECEIPT_AND_CODE_MATCH');self.assertFalse(v['production_eligible'])
                self.assertIn('NOT_AUTHENTICATED',v['run_provenance'])
                # Exact unchanged closure remains portable after unrelated commit.
                other.write_text('new unrelated text');git(repo,'add','.');git(repo,'commit','-qm','other change');self.assertNotEqual(review()['current_commit'],commit)
                with self.assertRaises(ValueError):review(ll=lb+b'altered')
                with self.assertRaises(ValueError):review(rr=raw+b' ')
                badrec=dict(receipt,exit=1);bb=json.dumps(badrec).encode()
                with self.assertRaises(ValueError):review(rr=bb,receipt_sha256=R.sha(bb))
                badrec=dict(receipt,ran=[dict(test='different',state='ok')]);bb=json.dumps(badrec).encode()
                with self.assertRaises(ValueError):review(rr=bb,receipt_sha256=R.sha(bb))
                pristine=checker.read_bytes();checker.write_text('def check(n): return True\n')
                with self.assertRaises(ValueError):review()
                checker.write_bytes(pristine);self.assertEqual(review()['status'],'EXACT_PINNED_RECEIPT_AND_CODE_MATCH')
                with self.assertRaises(ValueError):review(source_commit='0'*40)
if __name__=='__main__':unittest.main(verbosity=2)
