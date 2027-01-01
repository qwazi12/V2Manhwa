"""Data-only boundary checks; no IO, provider or actual media generated."""
import sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from assets import design_returns as DR,component_catalog as CC
class Tests(unittest.TestCase):
    def test_bare_true_cannot_authorize_actual_media_copy(self):
        for f in (DR.stage_raw,DR.stage_original,CC.stage_materialized):
            with self.subTest(f=f.__name__),self.assertRaisesRegex(ValueError,'authorized current stage'):
                f(None,None,None,[],[],None,{},approved_media=True)
    def test_default_refused(self):
        for f in (DR.stage_raw,DR.stage_original,CC.stage_materialized):
            with self.subTest(f=f.__name__),self.assertRaises(ValueError):f(None,None,None,[],[],None,{})
if __name__=='__main__':unittest.main()
