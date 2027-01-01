"""Current registered adapter safety checks. No private media/work execution."""
import copy,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import chapter_registered_continuation as R
from regress.chapter_pipeline_requests import fixture

class Tests(unittest.TestCase):
    def test_before_read_without_actual_signed_scope(self):
        with tempfile.TemporaryDirectory() as t:
            g,data,inputs=fixture(Path(t).resolve(),('oak','Mira','waits',['shop','yard'],['cup','crate']))
            pins=g.pins;m=NS(d={'artifacts':{i:dict(p,draft=False) for i,p in pins.items()}})
            for fn in ('source_ok','file'):setattr(m,fn,lambda *a:(_ for _ in ()).throw(AssertionError('private current source read before scope')))
            with patch.object(R.CEL,'approved',side_effect=AssertionError('gate before private scope')) as gate:
                out=R.continuation_registered(m,g.p,g.h)
                self.assertEqual(out['status'],'HELD_CURRENT_SOURCE_OR_METADATA_VERIFICATION');self.assertFalse(out['can_execute']);self.assertEqual(out['requests'],[]);gate.assert_not_called()
    def test_missing_or_foreign_registered_source_role(self):
        with tempfile.TemporaryDirectory() as t:
            g,data,inputs=fixture(Path(t).resolve(),('elm','Niko','waits',['hall'],['clock']))
            m=NS(d={'artifacts':{}})
            out=R.continuation_registered(m,g.p,g.h);self.assertEqual(out['requests'],[]);self.assertFalse(out['production_release'])
if __name__=='__main__':unittest.main()
