"""Memo structure only; no current production proof, images or provider."""
import sys,unittest
from types import SimpleNamespace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from render import return_cache as C
class Tests(unittest.TestCase):
    def setUp(self):C._CACHE.clear();self.calls=0
    def compute(self):self.calls+=1;return {'measure':[1,2,3]}
    def test_same_exact_scope_only_one_expensive_computation(self):
        k=('/fixture/manifest','returns','a');a=C._memo(k,self.compute);a['measure'][0]=999
        self.assertEqual(C._memo(k,self.compute),{'measure':[1,2,3]});self.assertEqual(self.calls,1)
    def test_scope_or_approval_change_recomputes_and_run_reset(self):
        a=('/fixture/manifest','returns','source-a');b=('/fixture/manifest','returns','changed-trust-or-version');C._memo(a,self.compute);C._memo(b,self.compute);self.assertEqual(self.calls,2)
        C.clear(SimpleNamespace(path='/fixture/manifest'));C._memo(a,self.compute);self.assertEqual(self.calls,3)
    def test_bounded_cache_never_assumes_failed_measurement(self):
        for i in range(C.MAX_ENTRIES+2):C._memo(('/fixture/manifest','returns',str(i)),self.compute)
        self.assertEqual(len(C._CACHE),C.MAX_ENTRIES)
        with self.assertRaises(ValueError):C._memo(('other','ret','x'),lambda:(_ for _ in ()).throw(ValueError('bad')))
        self.assertNotIn(('other','ret','x'),C._CACHE)
if __name__=='__main__':unittest.main()
