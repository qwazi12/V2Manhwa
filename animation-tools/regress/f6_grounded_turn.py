"""Two unrelated actual source-bound grounded target turns, no media."""
import copy,hashlib,sys,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'motion')]
import f6_motion as F
from regress.f6_foot_roll import fixture as foot
from motion import grounded_turn as GT,stage as ST,solve as S
def fixture(home,k):
    text=('In a shop, a clerk waits near a clock. The clerk turns toward the clock.' if k==0 else 'In a garden, a gardener waits. The gardener turns toward the bench.')
    p=F.planner.make(F.story.text_source(text),seconds=5,delivery_rates=(24,48,60));who=p['characters'][0]['id'];a=next(a for a in p['actions'] if a['verb']=='turn');thing=a['target'];surf=p['opening']['people'][who]['support'];_,rig=foot(home,k);key='tall' if k==0 else 'small'
    origin=np.array([0.,0.,0.] if k==0 else [-1.,.2,2.]);yaw=0 if k==0 else 65;angle=yaw+(25 if k==0 else -22);target=origin+F.SK.root_matrix(angle)@np.array([0.,0.,1.2 if k==0 else 1.1])
    L=dict(people={who:dict(skeleton=key,at=origin[[0,2]].tolist(),surface=surf,facing=yaw)},objects=[dict(id='floor',static=True,p=origin.tolist(),q=[1.,0.,0.,0.])],surfaces={surf:dict(object='floor',local=[[-3.,0.,-3.],[-3.,0.,3.],[3.,0.,3.],[3.,0.,-3.]],friction=dict(value=.8,source='synthetic independent metric floor'))},things={thing:dict(shape=dict(kind='box',size=[.18,.8,.18] if k==0 else [.65,.6,.22]),mass=dict(value=5.,source='synthetic independent static target'),at=dict(surface=surf,p=target[[0,2]].tolist()))},requests={a['id']:dict(params={GT.PARAM:dict(format=GT.FORMAT,plan_sha256=p['plan_sha256'],actor=who,action=a['id'],target=thing,surface=surf,rig_sha256=hashlib.sha256(rig.read_bytes()).hexdigest(),evidence=dict(kind='synthetic-fixture',sha256='f'*64,description='independent calibrated numeric target and body'))})})
    return p,L,ST.from_plan(p,L),{key:str(rig)},a
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[]
        for k in (0,1):
            h=c.root/str(k);h.mkdir();p,L,st,rigs,a=fixture(h,k);m,f=S.solve(st,rigs)
            if m is None:raise AssertionError(f)
            c.controls.append((h,p,L,st,rigs,a,m))
            print('actual target turn',k,m['solver']['grounded_target_turn_witness'],flush=True)
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_two_named_source_turns_measured(self):
        for h,p,L,st,rigs,a,m in self.controls:
            w=m['solver']['grounded_target_turn_witness'][a['id']]
            self.assertFalse(w['production_eligible']);self.assertEqual(w['force_authority'],'HOLD_ACTUAL_ARTICULATED_TORQUE_AND_PRESSURE')
            self.assertEqual(w['source_effect_i'],p['timing']['actions'][a['id']]['effect']*10)
            self.assertGreater(w['initial_target_error_deg'],20);self.assertLess(w['effect_target_error_deg'],2)
            self.assertEqual(w['actual_positive_ground_scope'][-1],1200);self.assertGreaterEqual(w['min_actual_finite_sole_share'],.999)
            self.assertTrue(w['material_foot_witness']);self.assertTrue(all(x['verdict']=='PASS' for x in w['material_foot_witness']))
            self.assertEqual(m['solver']['independent_native_checks']['failed'],0)
            if a['target']=='bench':
                self.assertTrue(any(q['object']=='bench' and q['id']=='bench_base' for q in m['surfaces']))
                self.assertEqual(len([q for q in m['surfaces'] if q['object']=='bench']),6)
            for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(m).full_export(fps)),5*fps)
    def test_missing_foreign_metric_and_retimed_sources_refused(self):
        h,p,L,st,rigs,a,m=self.controls[0]
        for fault in ('missing','wrong_target','wrong_actor','stale_plan','wrong_surface','wrong_rig','raw_angle','raw_phase','coincident'):
            Q=copy.deepcopy(L);r=Q['requests'][a['id']];c=r['params'][GT.PARAM]
            if fault=='missing':r.pop('params')
            elif fault=='wrong_target':c['target']='foreign'
            elif fault=='wrong_actor':c['actor']='unknown'
            elif fault=='stale_plan':c['plan_sha256']='0'*64
            elif fault=='wrong_surface':c['surface']='other'
            elif fault=='wrong_rig':c['rig_sha256']='0'*64
            elif fault=='raw_angle':r['target']={'facing':90.}
            elif fault=='raw_phase':r['motion_phases']={'pivot':[0,1]}
            elif fault=='coincident':Q['things'][a['target']]['at']['p']=Q['people'][a['actor']]['at']
            s=ST.from_plan(p,Q);M,F_=S.solve(s,rigs);self.assertIsNone(M,(fault,F_));self.assertTrue(F_)
        q=copy.deepcopy(st);r=next(v for v in q['requests'] if v['id']==a['id']);r['source_phases']['action'][1]-=10
        M,F_=S.solve(q,rigs);self.assertIsNone(M);self.assertTrue(F_)
        q=F.planner.make(F.story.text_source('In a shop, a clerk waits near a clock. The clerk spins toward the clock.'),seconds=5,delivery_rates=(24,48,60))
        ca=next(x for x in q['actions'] if x['verb']=='turn');bad=copy.deepcopy(L);bad['requests'][ca['id']]['params'][GT.PARAM]['plan_sha256']=q['plan_sha256']
        M,F_=S.solve(ST.from_plan(q,bad),rigs);self.assertIsNone(M);self.assertTrue(F_)
    def test_actual_native_target_forgery_not_source_proof(self):
        h,p,L,st,rigs,a,m=self.controls[0]
        b=copy.deepcopy(m);t=next(q for q in b['objects'] if q['id']==a['target']);t['transforms'][0]['p'][0]+=.2
        with self.assertRaises(ValueError):GT.measure(b,st,h)
if __name__=='__main__':unittest.main(verbosity=2)
