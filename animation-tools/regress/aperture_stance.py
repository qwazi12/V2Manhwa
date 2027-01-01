"""Two original bounded author stance calibrations, no media or real keys."""
import copy,sys,tempfile,unittest,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from motion import aperture_stance as S
from regress.coupled_aperture import fixture
from regress.f6_motion import numeric_skeleton
def author(k,f):
    src,r,p,l,q,state,sp,hd=f;actor=next(iter(l['people']));event=next(x for x in r['events'] if x['id']=='nearby')
    if not k:
        positions=list(itertools.product((-.20,0.,.15),(-.18,0.,.18)));facings=[-75.,-45.,-15.,15.,45.,75.];faces=[0,2,4,6,8]
    else:
        positions=list(itertools.product((.12,.22,.32),(-.15,.05,.25,.38)));facings=[-90.,-45.,0.,45.,90.,135.,180.];faces=[0,2,4,6]
    return dict(format=S.AUTHOR,authority='AUTHOR_BOUNDED_STANCE_GEOMETRY_CANDIDATE',state=sp,actor=actor,target=hd['handles'][0]['target'],near_event=event['id'],near_source=event['prov'],support_surface=l['people'][actor]['surface'],source_ref='original fixture independently authored fixed stance options near target',region_xz_m=[-.3,-.25,.4,.45],positions_xz_m=[list(x) for x in positions],facing_interval_deg=[-180.,180.],facings_deg=facings,max_displacement_m=.6,allowed_handle_faces=faces)
class Cases(unittest.TestCase):
    def test_bounds_and_source_faults(self):
        f=fixture(0);a=author(0,f);src,r,p,l,q,state,sp,hd=f
        S.bound_author(src,r,p,l,q['mechanisms'][0],hd['handles'][0],sp,a)
        for k in ('position','yaw','face','source','distance','version'):
            z=copy.deepcopy(a)
            if k=='position':z['positions_xz_m'][0]=[99.,99.]
            elif k=='yaw':z['facings_deg'][0]=181.
            elif k=='face':z['allowed_handle_faces']=[99]
            elif k=='source':z['near_event']='foreign'
            elif k=='distance':z['max_displacement_m']=.01
            else:z['state']['version']=2
            with self.subTest(k=k),self.assertRaises((ValueError,S.PC.Hold)):S.bound_author(src,r,p,l,q['mechanisms'][0],hd['handles'][0],sp,z)
    def test_code_only_and_outside_prospective(self):
        f=fixture(0);a=author(0,f);_,_,p,l,q,state,sp,h=f
        with self.assertRaises(ValueError):S.prospective(p,l,q,state,h,a,dict(position_xz_m=[99.,99.],facing_deg=0.,handle_face=0))
        self.assertFalse(S.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):S.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
    def test_two_actual_bounded_source_contexts(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                f=fixture(k);a=author(k,f);rig=numeric_skeleton(Path(t),'tall' if not k else 'small');d=S.run(*f,a,{'rig':rig})
                from collections import Counter
                print('STANCE',k,d['status'],'feasible',len(d['search']['feasible']),'trial',len(d['search']['trials']),Counter(q.get('why','PASS') for q in d['search']['trials']).most_common(5),flush=True)
                if d['chosen']:print('CHOSEN',d['chosen'],'FAULTS',d['coupled_attempt']['faults'],flush=True)
                self.assertFalse(d['production_release']);self.assertFalse(d['physical_force_approved'])
                self.assertTrue(d['search']['trials'])
                if d['chosen']:
                    c=d['chosen'];self.assertIn(c['position_xz_m'],a['positions_xz_m']);self.assertIn(c['facing_deg'],a['facings_deg']);self.assertIn(c['handle_face'],a['allowed_handle_faces'])
                    self.assertNotEqual(d['prior_state']['id'],'INLINE_STANCE_STATE_NOT_REGISTERED')
                    self.assertFalse(d['coupled_attempt']['native_full_motion_approved'])
                    self.assertEqual(k,1);self.assertGreater(c['minimum_reach_margin_m'],.04)
                    self.assertEqual(d['status'],'HOLD_ACTUAL_COUPLED_PATH')
                    self.assertIn('Lforearm/Lthigh',d['coupled_attempt']['faults'][0]['why'])
                    self.assertEqual(d['coupled_attempt']['faults'][0]['i'],150)
                else:self.assertEqual(k,0);self.assertEqual(d['status'],'HOLD_NO_AUTHORED_STANCE_ENDPOINTS')
if __name__=='__main__':unittest.main(verbosity=2)
