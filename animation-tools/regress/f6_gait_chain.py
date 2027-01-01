"""Exact source forward walk/run/stop numerical chain. No media."""
import sys,hashlib,tempfile,copy,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'motion'),str(R/'studio')]
import f6_motion as F
from motion import locomotion_chain as C,stage as ST,solve as S
from grey3d.motion3_clock import exact_index,rational

def fixture(root,k):
    txt=('In a corridor, a guard walks forward. The guard walks forward. The guard runs forward. The guard runs forward. The guard stops.' if k==0 else 'In a garden, a gardener walks forward. The gardener walks forward. The gardener runs forward. The gardener runs forward. The gardener stops.')
    p=F.planner.make(F.story.text_source(txt),seconds=8,delivery_rates=(24,48,60));assert not p['unresolved'],p['unresolved'];actor=p['characters'][0]['id'];surf=p['opening']['people'][actor]['support'];name='tall' if k==0 else 'small';from regress.f6_foot_roll import fixture as foot
    _,rig=foot(root,k);sk=F.SK.load(rig);rig=str(rig);leg=sk.length('Lknee')+sk.length('Lankle');w=C.A.STEP_MAX*leg/(1.2*np.sqrt(leg/C.A.G));rv=C.A.STANCE_RUN*leg/(.60*np.sqrt(leg/C.A.G));speeds=[0.,w*.45,w*.65,w*1.2,w*1.2,0.];actions=p['actions'];per=exact_index(rational(240)/rational(p['timing']['hz']),'test ratio');ticks=[p['timing']['actions'][q['id']]['f'][0]*per for q in actions]+[p['timing']['actions'][actions[-1]['id']]['effect']*per];dist=[float((b-a)/240*(x+y)*.5) for a,b,x,y in zip(ticks,ticks[1:],speeds,speeds[1:])];record=dict(format=C.FORMAT,plan_sha256=p['plan_sha256'],rig_sha256=hashlib.sha256(Path(rig).read_bytes()).hexdigest(),actor=actor,actions=[a['id'] for a in actions],surface=surf,speed_mps=[float(x) for x in speeds],distances_m=dist,stop_effect_i=ticks[-1],first_foot='R' if k==0 else 'L',heel_roll=dict(pitch_deg=20. if k==0 else 18.,rise_ticks=29,brake_hold_ticks=34 if k==0 else 15,toe_capacity_N={s:sk.data['mass_kg']*20. for s in 'LR'},normal_capacity_N={s:sk.data['mass_kg']*20. for s in 'LR'}),evidence=dict(kind='synthetic-fixture',sha256='d'*64,description='explicit independent bounded metric route and speed endpoints'))
    yaw=0. if k==0 else 90.;rot=F.SK.root_matrix(yaw);tr=np.array([0.,0.,0.] if k==0 else [-1.,.15,2.]);q=F.SK.to_quaternion(rot);L=dict(people={actor:dict(skeleton=name,at=tr[[0,2]].tolist(),surface=surf,facing=yaw)},objects=[dict(id='floor',static=True,p=tr.tolist(),q=q)],surfaces={surf:dict(object='floor',local=[[-2.,0.,-2.],[-2.,0.,sum(dist)+2.],[2.,0.,sum(dist)+2.],[2.,0.,-2.]],friction=dict(value=.8,source='explicit synthetic finite support'))},requests={a['id']:dict(target=dict(distance=dist[i])) for i,a in enumerate(actions[:-1])});L['requests'][actions[0]['id']].update(params={C.PARAM:record},part=record['first_foot'])
    return p,L,rig,record

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.controls=[]
        for k in (0,1):
            h=Path(c.tmp.name)/str(k);h.mkdir();p,L,r,record=fixture(h,k);st=ST.from_plan(p,L);assert not ST.problems(st),ST.problems(st);c.controls.append((p,L,r,record,st))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_exact_source_continuous_profile_not_rest_at_seam(self):
        for p,L,r,record,st in self.controls:
            qs,ticks,ri=C.chain(st,record);P=C.Profile(ticks,record['speed_mps']);self.assertEqual(P.speed(ticks[0]/240),0.);self.assertEqual(P.speed(ticks[-1]/240),0.)
            self.assertTrue(np.all(P.speed(np.asarray(ticks[1:-1])/240)>0.));np.testing.assert_allclose(P.dist(np.asarray(ticks)/240),np.r_[0.,np.cumsum(record['distances_m'])],atol=1e-10,rtol=0.)
            for k,t in enumerate(ticks[1:-1],1):self.assertAlmostEqual(P.speed(t/240),record['speed_mps'][k]);self.assertAlmostEqual(P.accel(t/240),0.)
    def test_actual_two_gait_candidates_refuse_remaining_physical_gap(self):
        expected=('actual source stop effect still moving','planned run flight has no sustained measured airborne interval')
        for k,(p,L,r,record,st) in enumerate(self.controls):
            m,why=S.solve(st,{st['people'][0]['skeleton']:r});print('actual calibrated gait HOLD',k,why,flush=True);self.assertIsNone(m);self.assertTrue(any(expected[k] in q['why'] for q in why),why)
    def test_stale_noncontiguous_speed_stop_and_uncalibrated_roll_refused(self):
        p,L,r,record,st=self.controls[0];q=record['actions'][0]
        for field,value in (('plan_sha256','0'*64),('stop_effect_i',record['stop_effect_i']+1),('actions',list(reversed(record['actions']))),('speed_mps',[0.,0.,1.,1.,1.,0.]),('heel_roll',None),('distances_m',[1.]*len(record['actions']))):
            bad=copy.deepcopy(L);bad['requests'][q]['params'][C.PARAM][field]=value;s=ST.from_plan(p,bad);self.assertTrue(ST.problems(s),(field,s))
        bad=copy.deepcopy(st);bad['requests'][1]['i'][0]+=1;self.assertTrue(ST.problems(bad))
if __name__=='__main__':unittest.main(verbosity=2)
