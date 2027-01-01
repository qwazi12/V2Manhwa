"""Actual two source seat/rise anatomical finite support controls, data only."""
import copy,sys,tempfile,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from regress.f6_seat_cycle import fixture
from regress.f6_native_loaded_turn import body_model
from motion import seat_cycle_force as F,stage as ST,solve as SOL
from character import skeleton as SK
class Controls(unittest.TestCase):
    def test_actual_two_calibrated_numeric_seat_cycles(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=Path(td)/str(k);h.mkdir();P,L,rig,a,r=fixture(h,k);S=ST.from_plan(P,L);M,why=SOL.solve(S,{S['people'][0]['skeleton']:str(rig)});self.assertIsNotNone(M,why)
                order=F.recipe(P,S,M);sk=SK.load(rig);body=body_model(sk,a['actor'],rig)
                c=dict(format=F.CAL,source_kind='SYNTHETIC_NUMERIC',recipe_sha256=F.sha(order),actor=a['actor'],chair=a['target'],rig_sha256=order['rig_sha256'],body_parcels=body,pressure_Pa={p:250000. for p in F.PATCHES},normal_capacity_N={p:order['source_capacity'][p]['value'] for p in F.PATCHES},friction={p:min(.65,order['support'][p]['surface']['friction']['value']) for p in F.PATCHES},contact_m={p:dict(max_gap_m=.006,max_compression_m=.001) for p in F.PATCHES})
                z=F.numeric(P,S,M,order,c,h)
                print('actual full angular seat-cycle fixture',k,'ticks',z['native_ticks'],'F3 failures',z['original_F3_failures'],'pressure wrench failures',len(z['failures']),'example',z['failures'][:2],flush=True)
                self.assertEqual(z['original_F3_failures'],0);self.assertEqual(z['native_ticks'],1921);self.assertEqual([v['i'] for v in z['rows']],list(range(1921)));self.assertFalse(z['production_eligible']);self.assertFalse(z['measurements_verified']);self.assertFalse(z['model_feasible']);self.assertGreater(len(z['failures']),0)
                touch,le=order['phases']['seat_touch_i'],order['phases']['lean_end_i'];self.assertTrue(all('seat_bottom' not in v['active_patches'] for v in z['rows'][:touch]+z['rows'][le:]))
                self.assertTrue(any(v['witness'] and v['witness']['normal_N'].get('seat_bottom',0.)>0 for v in z['rows'][touch:le]))
                # Exact raw source scope and material evidence cannot be forged.
                for field,value in [('source_kind','INDEPENDENT_MEASURED'),('actor','other'),('rig_sha256','0'*64),('normal_capacity_N',dict(c['normal_capacity_N'],seat_bottom=1e7)),('contact_m',dict(c['contact_m'],seat_bottom=dict(max_gap_m=.02,max_compression_m=.001)))]:
                    with self.assertRaises(ValueError):F.validate(dict(c,**{field:value}),order,sk)
                changed=copy.deepcopy(S);changed['supported_posture']['spec']['seat_anchor_m'][1]+=.05
                with self.assertRaises(ValueError):F.recipe(P,changed,M)
                changed=copy.deepcopy(M);changed['surfaces'][-1]['local'][0][0]+=.2
                with self.assertRaises(ValueError):F.recipe(P,S,changed)
    def test_independent_finite_pressure_and_minimum_seat_load(self):
        patches=[]
        for k,x,y,z,lo in [('Lsole',.15,0.,.1,0.),('Rsole',-.15,0.,.1,0.),('seat_bottom',0.,.5,-.25,100.)]:
            v=np.array([[-.1,0.,-.1],[-.1,0.,.1],[.1,0.,.1],[.1,0.,-.1]])+[x,y,z]
            patches.append(dict(group=k,vertices=v,normal=np.array([0.,1.,0.]),capacity_N=500.,min_N=lo,pressure_Pa=100000.,mu=.65))
        C=np.array([0.,1.,0.]);force=[0.,700.,0.];tau=[0.,0.,0.]
        q=F.wrench(patches,force,tau,C);self.assertIsNotNone(q);self.assertGreaterEqual(q['normal_N']['seat_bottom'],100.-1e-6)
        bad=copy.deepcopy(patches);bad[-1]['pressure_Pa']=1.
        self.assertIsNone(F.wrench(bad,force,tau,C))
        self.assertIsNone(F.wrench(patches,force,[0.,1000.,0.],C))
        self.assertIsNone(F.wrench(patches,force,[1000.,0.,0.],C))
        with self.assertRaises(ValueError):F.wrench(patches+[patches[0]],force,tau,C)
if __name__=='__main__':unittest.main(verbosity=2)
