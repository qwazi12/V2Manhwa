import sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import media_authority as MA
from render import native_raster_materialize as NR, native_raster_worker as N,candidate_coordinator as C,isolated_backend as IB,worker as W
from film import mux_coordinator as M,mux_worker as MW
class Tests(unittest.TestCase):
 def test_direct_bare_flags_refused_before_access(self):
    calls=[lambda:NR.materialize_memory(None,code_only=False),lambda:N.staged_recipe(None,None,None,[],[],None,{},code_only=False),
           lambda:N.staged_ledger(None,None,None,[],[],None,{},code_only=False),
           lambda:C.staged_candidate(None,None,None,[],[],None,{},approved_media=True),
           lambda:IB.Supervisor(None,approved_media=True),
           lambda:W.render(None,None,None,None,None,None,None,approved_media=True,diagnostic_legacy=True),
           lambda:M.run_master(None,None,None,[],[],None,approved_media=True),
           lambda:MW.execute(None,None,None,None,None,None,None,None,production_enable=True)]
    for i,call in enumerate(calls):
      with self.subTest(i=i),self.assertRaisesRegex(MA.Refused,'exact independently authorized'):
        call()
if __name__=='__main__':unittest.main()
