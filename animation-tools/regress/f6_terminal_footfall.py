"""Two independent numeric terminal footfall alternatives; source authority held."""
import copy,sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'motion'),str(R/'regress')]
from motion import terminal_footfall as F,terminal_balance as B
from f6_terminal_balance import fixture as balance_fixture

def fixture(k):
    t=balance_fixture(k);N=len(t['ticks']);first,last=t['ticks'][0],t['ticks'][-1];o=np.asarray(t['start']['position_m']);g=np.asarray(t['terminal_position_m']);direction=(g-o)/np.linalg.norm(g-o);side=np.array([direction[1],-direction[0]]);length=float(np.linalg.norm(g-o));yaw=float(np.degrees(np.arctan2(direction[0],direction[1])));f0='L' if k==0 else 'R';f1='R' if k==0 else 'L'
    def rectangle(c,x,z):return [(np.asarray(c)+side*a+direction*b).tolist() for a,b in ((-x,-z),(x,-z),(x,z),(-x,z))]
    def patch(x,z):return [[-x,-z],[x,-z],[x,z],[-x,z]]
    for r in t['samples']:r.pop('support_polygon_xz_m')
    # Explicitly distinct nominal and independently admissible alternatives.
    # Initial proposed anchor is too far behind goal; physically valid
    # alternative puts final COM inside the exact material footprint.
    nominal=o+direction*length*.18;candidate=g+direction*.035
    if k==1:nominal=o-direction*.12
    anchors=[dict(id='old',foot=f0,nominal_m=o.tolist(),candidates_m=[o.tolist()],admissible_polygon_xz_m=rectangle(o,.04,.04),source_sha256='c'*64),dict(id='next',foot=f1,nominal_m=nominal.tolist(),candidates_m=[nominal.tolist(),candidate.tolist()],admissible_polygon_xz_m=rectangle(o+direction*length*.5,.12,length+.2),source_sha256='d'*64)]
    surface=dict(id='floor',plane_y_m=t['support_plane_y_m'],polygon_xz_m=rectangle(o+direction*length*.45,.5,length+.35),friction=.8,source_sha256='a'*64)
    contacts=[dict(id='old-bearing',anchor='old',foot=f0,surface='floor',patch='sole',yaw_deg=yaw,i=[first,first+int((N-1)*.65)],local_polygon_xz_m=patch(.13,.26)),dict(id='new-bearing',anchor='next',foot=f1,surface='floor',patch='sole',yaw_deg=yaw,i=[first+int((N-1)*.25),last],local_polygon_xz_m=patch(.12,.15))]
    return dict(format=F.FORMAT,terminal=t,surfaces=[surface],anchors=anchors,contacts=contacts,reach=[dict(a='old',b='next',max_distance_m=.65,source_sha256='e'*64)],max_trials=5,footprint_margin_m=.01,evidence=dict(kind='synthetic-fixture',sha256='f'*64,description='explicit calibrated finite anchor candidate and material footprints; no actual owner calibration'))
class Tests(unittest.TestCase):
    def test_actual_two_candidate_searches_and_independent_replay(self):
        for k in (0,1):
            p=fixture(k);c=F.search(p);print('footfall actual numerical',k,c['status'],c.get('assignment'),[(x['status'],x.get('reason','')) for x in c['attempts']],flush=True);self.assertEqual(c['status'],'REDUCED_ORDER_FOOTFALL_CANDIDATE',c);self.assertEqual(len(c['attempts']),2);self.assertFalse(c['production_eligible']);self.assertEqual(c['assignment']['next'],p['anchors'][1]['candidates_m'][1]);self.assertGreaterEqual(F.verify(p,c)['minimum_support_margin_m'],.005-1e-7)
            bad=copy.deepcopy(c);bad['assignment']['next'][0]+=.01
            with self.assertRaises(B.Refused):F.verify(p,bad)
            bad=copy.deepcopy(c);bad['total_candidates']+=1
            with self.assertRaises(B.Refused):F.verify(p,bad)
            bad=copy.deepcopy(c);bad['terminal_candidate']['velocity_mps'][-1][0]=.1
            with self.assertRaises(B.Refused):F.verify(p,bad)
            p0=copy.deepcopy(p);p0['max_trials']=1;held=F.search(p0);self.assertEqual(held['status'],'HOLD_SEARCH_LIMIT')
    def test_unknown_optimizer_is_not_declared_infeasible(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        p=fixture(0)
        with patch.object(B,'linprog',return_value=SimpleNamespace(success=False,x=None,status=4,message='The HiGHS status code was not recognized. model_status is Unknown; primal_status is Infeasible')):
            d=F.search(p);self.assertEqual(d['status'],'HOLD_UNRESOLVED_NUMERICAL');self.assertTrue(all(x['status']=='UNRESOLVED' for x in d['attempts']))
    def test_geometry_footfall_timing_load_reach_and_unknown_hold(self):
        p=fixture(0)
        for field in ('missing_support','double_foot','stale_material','unknown_anchor','bad_polygon','airborne','friction'):
            q=copy.deepcopy(p)
            if field=='missing_support':q['contacts'][0]['i'][1]=q['contacts'][1]['i'][0]-2
            elif field=='double_foot':q['contacts'][1]['foot']='L';q['anchors'][1]['foot']='L'
            elif field=='stale_material':q['surfaces'][0]['source_sha256']='unknown'
            elif field=='unknown_anchor':q['contacts'][1]['anchor']='other'
            elif field=='bad_polygon':q['contacts'][0]['local_polygon_xz_m'].reverse()
            elif field=='airborne':q['terminal']['samples'][10]['normal_accel_mps2']=0.
            else:q['terminal']['samples'][10]['friction']=1.
            if field in ('airborne','friction'):self.assertEqual(F.search(q)['status'],'HOLD_NO_FEASIBLE_AUTHORED_CANDIDATE')
            else:
                with self.assertRaises(B.Refused,msg=field):F.search(q)
        q=copy.deepcopy(p);q['reach'][0]['max_distance_m']=.02;self.assertEqual(F.search(q)['status'],'HOLD_NO_FEASIBLE_AUTHORED_CANDIDATE')
        from unittest.mock import patch
        with patch.object(F.TB,'solve',side_effect=B.Refused('HiGHS time limit reached')):
            self.assertEqual(F.search(p)['status'],'HOLD_UNRESOLVED_NUMERICAL')
        q=copy.deepcopy(p);q['footprint_margin_m']=.05;q['surfaces'][0]['polygon_xz_m']=[[-.05,-.5],[.05,-.5],[.05,.5],[-.05,.5]];self.assertEqual(F.search(q)['status'],'HOLD_NO_FEASIBLE_AUTHORED_CANDIDATE')
if __name__=='__main__':unittest.main(verbosity=2)
