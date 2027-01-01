"""Actual independent source phase/weight transfer candidates, no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'motion'),str(R)]
from regress.f6_grounded_turn import fixture
from regress.f6_native_loaded_turn import body_model
from motion import grounded_turn_trajectory as A,grounded_turn_force as F
from character import skeleton as SK
def author_fixture(root,k):
    p,L,st,rigs,a=fixture(root,k);I=A.inspect(p,L,st,rigs);rig=next(iter(rigs.values()));sk=SK.load(rig)
    cal=dict(format=F.FORMAT,source_kind='SYNTHETIC_NUMERIC',recipe_sha256='0'*64,actor=I['actor'],action=I['action'],rig_sha256=I['rig_sha256'],body_parcels=body_model(sk,I['actor'],rig),sole_pressure_Pa={'L':250000.,'R':250000.},normal_capacity_N={'L':sk.data['mass_kg']*20.,'R':sk.data['mass_kg']*20.},ground_friction=.65,sole_contact_m={s:dict(max_gap_m=.006,max_compression_m=.001) for s in 'LR'},ground_material=F.material(st['surfaces'][0],st['objects'][0]))
    first=I['first_side'];second='R' if first=='L' else 'L';aa,bb=I['source_action_i']
    # Independently sampled numeric fixture candidate timings and clearance,
    # not a choreography table in the reusable solver.
    (lift1,land1),(lift2,land2),height=((165,250),(280,382),.045) if k==0 else ((180,264),(291,381),.038)
    steps=[dict(side=s,lift_i=lo,land_i=hi,target_origin_m=I['nominal_steps'][s]['terminal_origin_m'],yaw_deg=I['target_yaw_deg'],clearance_m=height) for s,lo,hi in ((first,lift1,land1),(second,lift2,land2))]
    author=dict(format=A.FORMAT,inspection_sha256=A.sha(I),actor=I['actor'],action=I['action'],rig_sha256=I['rig_sha256'],source_effect_i=bb,steps=steps,yaw_keys=[[aa,I['opening_yaw_deg']],[bb,I['target_yaw_deg']]],evidence=dict(kind='synthetic-fixture',sha256='c'*64,description='independent numeric turn support phase and clearance control'))
    return (p,L,st,rigs,I,author,cal)
class Tests(unittest.TestCase):
    def test_actual_two_source_calibrated_weight_transfer_and_torque_feedback(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d)/str(k);h.mkdir();p,L,st,rigs,I,author,cal=author_fixture(h,k);runs=A.refine(p,L,st,rigs,author,cal,iterations=1)
                self.assertEqual(len(runs),2);first,last=runs
                for r in runs:
                    self.assertEqual(r['status'],'HOLD_CALIBRATED_NUMERIC_WRENCH');self.assertFalse(r['production_eligible']);self.assertFalse(r['original_f3_failures'])
                    self.assertEqual(r['source_effect_i'],390);self.assertEqual(len(r['model']['turns'][I['action']]['rows']),1201);self.assertFalse(r['model']['measurements_verified'])
                    self.assertEqual(r['native_heading'][I['action']]['source_effect_i'],390)
                print('actual improved calibrated weight transfer',k,len(first['model']['failures']),len(last['model']['failures']),flush=True)
                self.assertLess(len(last['model']['failures']),len(first['model']['failures']))
                self.assertLess(len(last['model']['failures']),(150,39)[k])
                self.assertTrue(last['feedback_sha256']);self.assertTrue(last['model']['full_numeric_coverage'])
    def test_source_phase_author_forgery_and_unsupported_geometry_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p,L,st,rigs,I,author,cal=author_fixture(Path(d),0)
            for op in ('effect','overlap','foreign','clearance','wrong_yaw','post_effect','stale'):
                q=copy.deepcopy(author)
                if op=='effect':q['source_effect_i']+=1
                elif op=='overlap':q['steps'][1]['lift_i']=q['steps'][0]['lift_i']+1
                elif op=='foreign':q['rig_sha256']='0'*64
                elif op=='clearance':q['steps'][0]['clearance_m']=-.2
                elif op=='wrong_yaw':q['yaw_keys'][-1][1]+=20
                elif op=='post_effect':q['steps'][-1]['land_i']=I['source_effect_i']+1
                else:q['inspection_sha256']='0'*64
                with self.assertRaises(ValueError,msg=op):A.validate(I,q)
if __name__=='__main__':unittest.main(verbosity=2)
