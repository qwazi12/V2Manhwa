"""One existing checker route with a declared static JSON dependency, no gate call."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import production_preflight as P
class Tests(unittest.TestCase):
    def test_actual_motion_route_static_dependency(self):
        policy={'gates':{'motion':{'bound':P.PL.POLICY['gates']['motion']['bound']}},'human':{},'raw':[]}
        inv=P.route_inventory(policy,{'motion':{'bound':P.GS.ROUTES['motion']['bound']}})
        row=inv['rows'][0]
        self.assertEqual(row['state'],'CONNECTED',row)
        path='world/anatomical_segment_model_v1.json'
        self.assertEqual(row['static_dependency_fingerprints'][path],P.OB.dependency_fingerprint(ROOT/path,root=ROOT))
        self.assertNotIn(path,row['checker_closure_sha256'])
        self.assertTrue(row['checker_closure_sha256'])
    def test_unknown_extension_rejected(self):
        fn,_=P.GS.ROUTES['motion']['bound'];policy={'gates':{'motion':{'bound':'test'}},'human':{},'raw':[]}
        inv=P.route_inventory(policy,{'motion':{'bound':(fn,['FOUNDATION.md'])}})
        self.assertEqual(inv['rows'][0]['state'],'INVALID_ROUTE')
if __name__=='__main__':unittest.main(verbosity=2)
