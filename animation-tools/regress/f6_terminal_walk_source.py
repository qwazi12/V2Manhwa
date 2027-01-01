"""Independent ordinary source walk→stop terminal proposal diagnostics."""
import sys,tempfile,unittest,copy
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'motion'),str(R/'studio')]
import f6_motion as F
from regress.f6_foot_roll import fixture as foot
from motion import terminal_proposal as P,terminal_balance as TB,stage as ST,locomotion_chain as LC

def inputs(root,k,offset=0.,center_line=False,seconds=4):
    txt=('In a corridor, a guard walks forward. The guard stops.' if k==0 else 'In a garden, a gardener walks forward. The gardener stops.')
    p=F.planner.make(F.story.text_source(txt),seconds=seconds,delivery_rates=(24,48,60));need=TB.need;need(not p['unresolved'],str(p['unresolved']));actor=p['characters'][0]['id'];surf=p['opening']['people'][actor]['support'];_,rig=foot(root,k);rig=str(rig);name='tall' if k==0 else 'small';yaw=0. if k==0 else 90.;rot=F.SK.root_matrix(yaw);tr=np.array([0.,0.,0.] if k==0 else [-1.,.15,2.]);q=F.SK.to_quaternion(rot);distance=.4 if k==0 else .23
    L=dict(people={actor:dict(skeleton=name,at=tr[[0,2]].tolist(),surface=surf,facing=yaw)},objects=[dict(id='floor',static=True,p=tr.tolist(),q=q)],surfaces={surf:dict(object='floor',local=[[-1.,0.,-1.],[-1.,0.,2.],[1.,0.,2.],[1.,0.,-1.]],friction=dict(value=.8,source='independent synthetic calibrated support'))},requests={p['actions'][0]['id']:dict(target=dict(distance=distance),part='R' if k==0 else 'L')});s=ST.from_plan(p,L);raw=(TB.canon(p),TB.canon(L),TB.canon(s),{name:rig});I=P.inspect(*raw);forward=LC.A.heading(yaw)[[0,2]];side=np.array([forward[1],-forward[0]]);future=[]
    for g in I['groups']:
        if not g['future']:continue
        o=np.asarray(g['nominal_m']);v=o+offset*forward;target=np.asarray(I['terminal']['terminal_position_m']);lat_extent=.03 if not center_line else .2*I['leg_length_m'];v=v+side*((target-o)@side) if center_line else v;poly=[(o+side*x+forward*z).tolist() for x,z in ((-lat_extent,-.06),(lat_extent,-.06),(lat_extent,.06),(-lat_extent,.06))];future.append(dict(id=g['id'],foot=g['foot'],nominal_m=g['nominal_m'],candidates_m=[v.tolist()],admissible_polygon_xz_m=poly,source_sha256='e'*64))
    a=dict(format=P.AUTHOR,inspection_sha256=TB.sha(I),pins=I['pins'],actor=I['actor'],source_actions=I['source_actions'],support=I['support'],stop_effect_i=I['stop_effect_i'],limits=dict(speed_mps=1.,accel_mps2=3.,jerk_mps3=30.,support_margin_m=.002),footprint_margin_m=.002,max_trials=1,future_anchors=future,reach=[dict(a=x,b=y,max_distance_m=.75*I['leg_length_m'],source_sha256='c'*64) for x,y in I['reach_pairs']],evidence=dict(kind='synthetic-fixture',sha256='b'*64,description='independent ordinary walking terminal metric anchor alternative; no actual actor pressure/source authority'))
    return raw,I,a
class Tests(unittest.TestCase):
    def test_collocated_walk_terminal_candidate_refused_by_actual_material_gate(self):
        with tempfile.TemporaryDirectory() as d:
            raw,I,a=inputs(Path(d),1,0.,True)
            q=P.propose(*raw,a)
            self.assertEqual(q['status'],'REDUCED_ORDER_FOOTFALL_CANDIDATE')
            rb=P.rebuild(*raw,a,q)
            pf=P.native_proof(*raw,a,q,rb)
            print('ACTUAL WALK SOURCE REBUILD',pf,flush=True)
            self.assertEqual(pf['status'],'HOLD_NATIVE_REBUILD')
            self.assertIn('SUP-12',[f['rule'] for f in pf['original_f3_failures']])
            self.assertFalse(pf['production_eligible'])
    def test_independently_authored_noncentral_anchors_remain_unresolved(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d)/str(k);h.mkdir()
                raw,I,a=inputs(h,k,0.,False)
                q=P.propose(*raw,a)
                print('walk source ordinary noncentral proposal',k,q['status'],flush=True)
                self.assertNotEqual(q['status'],'REDUCED_ORDER_FOOTFALL_CANDIDATE')
                self.assertFalse(q['production_eligible'])
if __name__=='__main__':unittest.main(verbosity=2)
