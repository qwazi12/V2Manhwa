"""Focused invocation of the full two-location runner case within CI's timeout."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from regress import chapter_scene_metric_scope


def load_tests(loader, tests, pattern):
    return unittest.TestSuite([chapter_scene_metric_scope.Tests(
        "test_actual_disposable_multiscene_chapter_source_private_scope")])


if __name__ == '__main__':
    unittest.main(verbosity=2)
