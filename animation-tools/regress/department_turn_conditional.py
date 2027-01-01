"""Current source-conditioned department turn work, data-only controls."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import department_work_roster as DW,plan_compilation as AP
from regress.department_work_roster import pair,profile
from regress.f6_grounded_turn import fixture
from plan import schema as X

class Tests(unittest.TestCase):
    def test_two_unrelated_complete_nonturn_native_profiles(self):
        for prop in (False,True):
            _,S,R,*_=pair(prop)
            P=AP.compile_semantics(S,R,{'fps':[24,48,60]})
            pr=profile(S,R,P['plan_sha256'],prop);pr['character_mode']='native-generated'
            sc=DW.compile(S,R,P,pr,{})['scenes'][0];rows={r['role']:r for r in sc['roles']}
            self.assertEqual(sc['turn_force_scope']['status'],DW.TURN_NO)
            for role in DW.TURN_ROLES:
                r=rows[role]
                self.assertEqual(r['state'],DW.TURN_NO);self.assertFalse(r['production_blocking']);self.assertEqual(r['unknown_prerequisites'],[])
                self.assertEqual(r['next_action'],'NO_TURN_WORK_ORDER')
            for k in ('camera','world-directive-evidence','approved-continuity-compile','wind-transition-evidence','shots'):
                self.assertNotIn(DW.TURN_AUTHORITY,rows[k]['unknown_prerequisites'])
                self.assertNotIn(DW.TURN_AUTHORITY,DW.active_guards(rows[k]['contract'],sc['turn_force_scope']))
    def test_real_numeric_target_turn_and_exact_stage(self):
        with tempfile.TemporaryDirectory() as td:
            # Actual generic native stage formation on two distinct target
            # geometries, not a measured dynamics or production witness.
            for k in (0,1):
                h=Path(td)/str(k);h.mkdir();P,L,S,rigs,a=fixture(h,k)
                q=DW.turn_force_scope(P)
                self.assertEqual(q['status'],DW.TURN_PENDING);self.assertIn(a['id'],q['source_turn_actions'])
                x=DW.turn_force_scope(P,S)
                self.assertEqual(x['status'],DW.TURN_REQUIRED);self.assertEqual(x['native_target_actions'],[a['id']]);self.assertFalse(x['measurement_authorized'])
                self.assertIn(DW.TURN_AUTHORITY,DW.active_guards({'guard_direct':[DW.TURN_AUTHORITY]},x))
                bad=copy.deepcopy(S);bad['source']['plan_sha256']='0'*64
                with self.assertRaises(ValueError):DW.turn_force_scope(P,bad)
                bad=copy.deepcopy(S);bad['requests']=[r for r in bad['requests'] if r['id']!=a['id']]
                with self.assertRaises(ValueError):DW.turn_force_scope(P,bad)
if __name__=='__main__':unittest.main(verbosity=2)
