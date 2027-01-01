"""Actual code-only subprocess receipt/log capture, never publishes logs."""
import hashlib,json,tempfile,unittest,sys
from unittest.mock import patch
from pathlib import Path
from studio import registry as R

class Tests(unittest.TestCase):
    def test_actual_stdout_stderr_success_failure_and_default(self):
        for k in (0,1):
            with self.subTest(case=k),tempfile.TemporaryDirectory() as t:
                root=Path(t);folder=root/'receipts';suite=root/'test.py';checker=root/'check.py'
                checker.write_text('x=1\n')
                marker='library' if not k else 'orchard'
                suite.write_text(f'import sys\nprint("ok {marker} α")\nprint("diagnostic {marker} β", file=sys.stderr)\nsys.exit({k})\n')
                kw=dict(names=['actual'],folder=folder,suites={'actual':'test.py'},checkers={'check.py'},root=root)
                result=R.run_suites(**kw,keep_logs=True)
                self.assertTrue(result['actual'].startswith('exit '+str(k)))
                log=folder/'actual.log';receipt=folder/'actual.json';expected=f'ok {marker} α\n\ndiagnostic {marker} β\n'.encode()
                self.assertEqual(log.read_bytes(),expected)
                row=json.loads(receipt.read_text());self.assertEqual(row['log_sha256'],hashlib.sha256(expected).hexdigest())
                self.assertEqual(row['exit'],k);self.assertEqual(row['ran'],R.tests_that_ran(expected.decode()))
                # Default keeps no raw log, including removal of stale log.
                R.run_suites(**kw);self.assertFalse(log.exists());self.assertTrue(receipt.is_file())
    def test_changed_source_and_timeout_leave_no_pair(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);folder=root/'receipts';folder.mkdir();suite=root/'test.py';checker=root/'check.py';checker.write_text('x=1\n')
            raw='from pathlib import Path\nPath("check.py").write_text("x=2\\n")\nprint("ok changed")\n'
            suite.write_text(raw);kw=dict(names=['actual'],folder=folder,suites={'actual':'test.py'},checkers={'check.py'},root=root,keep_logs=True)
            log=folder/'actual.log';receipt=folder/'actual.json'
            for case in ('changed','timeout','missing'):
                if case=='timeout':suite.write_text('import time\ntime.sleep(2)\n')
                if case=='missing':suite.unlink()
                log.write_text('old raw log');receipt.write_text('old receipt')
                result=R.run_suites(**kw,timeout=.1 if case=='timeout' else 10)
                self.assertFalse(log.exists());self.assertFalse(receipt.exists())
                self.assertIn({'changed':'files changed','timeout':'stopped','missing':'no such suite'}[case],result['actual'])
    def test_cli_opt_in_only_before_run(self):
        for argv,expected in ((['registry.py','--run','actual'],False),(['registry.py','--keep-logs','--run','actual'],True)):
            with patch.object(sys,'argv',argv),patch.object(R,'run_suites',return_value={'actual':'exit 0; 1 of 1 tests ok'}) as run:
                with self.assertRaises(SystemExit) as e:R.main()
                self.assertEqual(e.exception.code,0);run.assert_called_once_with(['actual'],keep_logs=expected)
        with patch.object(sys,'argv',['registry.py','--run','actual','--keep-logs']),patch.object(R,'run_suites') as run:
            with self.assertRaises(SystemExit):R.main()
            run.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
