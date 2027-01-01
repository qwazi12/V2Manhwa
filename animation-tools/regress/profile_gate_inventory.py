"""Current source, audio and render profiles; no media or execution."""
import sys,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import profile_gate_inventory as I,policy as PL,gateset as GS
class Tests(unittest.TestCase):
    def profile(self,**kw):
        p=dict(source='chapter-package',audio='spoken',cast=['a','b'],rates=[24,48,60],sound='local-sfx',character='native-generated',render='bloodshot');p.update(kw);return I.inventory(**p)
    def test_profiles_distinguish_real_wiring_not_readiness(self):
        a=self.profile();b=self.profile(render='optical');c=self.profile(source='typed-text',audio='wordless',character='supplied',sound='procedural')
        for r in (a,b,c):
            self.assertFalse(r['production_ready']);self.assertFalse(r['source_or_media_opened'])
            self.assertGreater(r['role_count'],0);self.assertGreater(r['unique_gate_counts']['WIRED_NOT_VERIFIED'],0)
            self.assertTrue(all(x['state']!='WIRED_NOT_VERIFIED' for x in r['missing_or_held_roles']))
        self.assertNotEqual(a['role_count'],b['role_count'])
    def test_policy_floor_and_callback_omissions_cannot_hide(self):
        p=copy.deepcopy(PL.POLICY);p['gates']['motion'].pop('support')
        a=self.profile(policy=p);self.assertTrue(any(x['kind']=='motion' and x['gate']=='support' and x['state']=='MISSING_POLICY' for x in a['missing_or_held_roles']))
        routes={k:dict(v) for k,v in GS.ROUTES.items()};routes['motion'].pop('support')
        b=self.profile(routes=routes);self.assertTrue(any(x['kind']=='motion' and x['gate']=='support' and x['state']=='MISSING_MACHINE_ROUTE' for x in b['missing_or_held_roles']))
    def test_legacy_projection_work_order_does_not_replace_actual_hold(self):
        for s,r in (('typed-text','bloodshot'),('chapter-package','optical')):
            x=self.profile(source=s,character='supplied',render=r);w=x['legacy_projection_successor']
            self.assertEqual(w['actual_raster_policy'],'not-built');self.assertFalse(w['production_eligible']);self.assertTrue(w['advisory_only'])
            self.assertIn('environment-layer-observation',w['required_actual_roles'])
            self.assertTrue(any(z['kind']=='background-projection-preflight' and z['gate']=='actual-raster' and not z['optional'] for z in x['missing_or_held_roles']))
        self.assertIsNone(self.profile()['legacy_projection_successor'])
    def test_declared_hold_and_human_role_not_machine_pass(self):
        a=self.profile();self.assertGreater(a['unique_gate_counts']['DECLARED_HOLD_NO_IMPLEMENTATION'],0);self.assertGreater(a['unique_gate_counts']['HUMAN_CURRENT_SIGNATURE_REQUIRED'],0)
        self.assertGreater(a['gate_instances']['mandatory:WIRED_NOT_VERIFIED'],0)
if __name__=='__main__':unittest.main(verbosity=2)
