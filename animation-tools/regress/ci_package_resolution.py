"""Inspect inert source text only."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ci_source as ci


class Imports(unittest.TestCase):
    def test_exact_sibling_and_ambiguous_module(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tests = root / 'regress'
            tests.mkdir()
            (root / 'studio').mkdir()
            (root / 'studio' / 'worker.py').write_text('VALUE = 1')
            (tests / 'worker.py').write_text('import wave')
            suite = tests / 'suite.py'
            with patch.multiple(ci, ROOT=root, HERE=tests):
                for statement in ('from studio import worker', 'import studio.worker',
                                  'from studio.worker import VALUE'):
                    suite.write_text(statement + '\nprint(1)')
                    self.assertEqual(ci.classify(ci.index())['suite.py']['defer'], [])
                for statement in ('from regress import worker', 'import worker',
                                  'from worker import VALUE', 'import regress.worker',
                                  'from missing import worker', 'from . import worker',
                                  'import studio.worker\nimport worker'):
                    suite.write_text(statement + '\nprint(1)')
                    self.assertIn('worker.py imports wave', ci.classify(ci.index())['suite.py']['defer'])


if __name__ == '__main__':
    unittest.main()
