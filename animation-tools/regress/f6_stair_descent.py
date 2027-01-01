"""Numerical source-bound downward traversal, not an ascent replay.
Exact authored finite treads and calibrated material toe contacts only.
"""
import copy,hashlib,sys,tempfile,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'motion'),str(R/'studio')]
from regress.f6_foot_roll import fixture as foot,F
from motion import elevated_step as E,stage as ST,solve as S

def fixture(root,k):
    txt=('A guard waits on a platform. The guard steps down onto a step. The guard steps down onto a stair.' if k==0 else 'A gardener waits on a bridge. The gardener steps down onto a stair. The gardener steps down onto a step.')
    p=F.planner.make(F.story.text_source(txt),seconds=8,delivery_rates=(24,48,60));assert not p['unresolved'],p['unresolved'];place=p['places'][0];assert place['kind']=='raised',place
    actor=p['characters'][0]['id'];opening=p['opening']['people'][actor]['support'];base=next(s['id'] for s in place['surfaces'] if s['id'].endswith('_below'));A=[a for a in p['actions'] if a['verb']=='step'];dests=[a['target'] for a in A]
    adult=dict(F.F.BODIES['tall'],height=1.65,hips=.046,shin=.26,thigh=.255,foot=.108,bulk=.9) if k==1 else None
    _,path=foot(root,k,body_override=adult);sk=F.SK.load(path);name='adult2' if k==1 else 'tall';side='R' if k==0 else 'L';yaw=0. if k==0 else 65.;rot=F.SK.root_matrix(yaw);tr=np.array([0.,0.,0.] if k==0 else [2.,.18,-1.]);q=F.SK.to_quaternion(rot);half=abs(sk.offset['Lhip'][0]);w=sk.parts[side+'foot']['radius'];z=sk.patches[side+'sole']['center'][2];fore=sk.offset[side+'ball'][2]+sk.offset[side+'toe'][2]-z+w;back=z-sk.offset[side+'heel'][2]+w
    start=-fore-.015;z1=back+.015;edge=z1+fore+.015;z2=edge+back+.015;end=z2+fore+.015
    at=rot@np.array([0.,0.,start])+tr;heights=[.105,.07,.035] if k==0 else [.09,.06,.03]
    def plane(y,a,b):return [[-.8,y,a],[-.8,y,b],[.8,y,b],[.8,y,a]]
    def surface(obj,y,a,b):return dict(object=obj,local=plane(y,a,b),friction=dict(value=.8,source='synthetic metric fixture'))
    objects=[dict(id=n,static=True,p=tr.tolist(),q=q) for n in ('base','opening','middle','lower')]
    surfaces={opening:surface('opening',heights[0],-1.5,0.),base:surface('base',0.,-1.5,end),dests[0]:surface('middle',heights[1],0.,edge),dests[1]:surface('lower',heights[2],edge,end)}
    L=dict(people={actor:dict(skeleton=name,at=at[[0,2]].tolist(),surface=opening,facing=yaw)},objects=objects,surfaces=surfaces,requests={})
    for i,(a,s,zz,hh) in enumerate(zip(A,(side,'L' if side=='R' else 'R'),(z1,z2),heights[1:])):
        T=p['timing']['actions'][a['id']];rec=dict(format=E.FORMAT4,plan_sha256=p['plan_sha256'],rig_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),action=a['id'],actor=actor,source_surface=opening,destination_surface=dests[i],foot=s,sole_center_m=(rot@np.array([half if s=='L' else -half,hh,zz])+tr).tolist(),base_local_y=0.,normal_capacity_N={x:sk.data['mass_kg']*20. for x in 'LR'},min_upper_load_bw=.05,evidence=dict(kind='synthetic-fixture',sha256='f'*64,description='independent finite downward support geometry and calibrated toe material numeric fixture'),previous_action=A[i-1]['id'] if i else None,other_surface=dests[i-1] if i else opening,base_surface=base,opening_surface=opening,terminal_roll=(dict(start_i=T['phases']['action'][0]*10,raise_end_i=T['effect']*10,pitch_deg=18. if k==0 else 14.,toe_capacity_N=sk.data['mass_kg']*20.,min_toe_load_bw=.05) if i else None),heel_roll=dict(start_i=(p['timing']['actions'][A[i-1]['id']]['phases']['action'][0] if i else T['f'][0])*10,raise_end_i=(p['timing']['actions'][A[i-1]['id']]['effect'] if i else T['phases']['action'][0])*10,pitch_deg=18. if k==0 else 14.,toe_capacity_N=sk.data['mass_kg']*20.,min_toe_load_bw=.05))
        L['requests'][a['id']]=dict(params=dict(elevated_step=rec))
    return p,L,path,A

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.controls=[]
        for k in (0,1):
            h=Path(c.tmp.name)/str(k);h.mkdir();p,L,r,A=fixture(h,k);st=ST.from_plan(p,L);assert not ST.problems(st),ST.problems(st);m,why=S.solve(st,{st['people'][0]['skeleton']:r});print('descent actual',k,bool(m),why,flush=True);assert m is not None,why;c.controls.append((h,p,L,r,A,st,m))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_two_independent_source_descents(self):
        from motion import foot_roll as FR
        from world import plan_world as PW
        from f6_plan_world import compile
        for h,p,L,r,A,st,m in self.controls:
            obs=F.temporal.Motion(m,h);K=F.support.Contacts(obs);who=A[0]['actor'];self.assertEqual(m['solver']['independent_native_checks']['failed'],0);self.assertEqual(len(m['heel_roll_transitions']),3);self.assertTrue({'opening','middle','lower'}<=set(K.solids))
            for q in m['heel_roll_transitions']:FR.measured_roll_scope(obs,K,q)
            for a in A:
                q=next(q for q in st['requests'] if q['id']==a['id']);r0=q['params']['elevated_step'];v=m['solver']['elevated_step_witness'][a['id']];self.assertEqual(v['direction'],'down');self.assertFalse(v['production_eligible']);self.assertEqual(v['landing_i'],q['phases']['swing'][1]);self.assertGreater(v['loads'][-1]['destination_N'],0.);self.assertTrue(all(z['destination_N']==0. for z in v['loads'] if z['i']<v['landing_i']));self.assertGreater(v['heel_roll']['max_toe_load_N'],0.)
                self.assertEqual(E.descent_contacts(st,q,m)[v['landing_i'],r0['foot']],(r0['foot']+'sole',r0['destination_surface']))
            term=next(z for z in m['heel_roll_transitions'] if z.get('terminal_hold'));end=st['samples_n']-1;self.assertEqual(term['lift_i'],end);self.assertGreater(m['solver']['elevated_step_witness'][A[-1]['id']]['loads'][-1]['terminal_toe_N'],0.)
            for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(m).full_export(fps)),8*fps)
            D=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(st)),actors={who:[dict(i=[0,end],condition='healthy',intent='source controlled downward steps',attention=dict(kind='point',point_m=[0.,1.,3.]),breathing=True,still_reason='standing before and after source descent',source='numeric fixture')]},props={},air=None)
            world=compile(p,st,D,m,diagnostic=True);self.assertIsNotNone(world['actor_state_plan'],world['unresolved']);self.assertTrue(any(x['action']=='elevated_step' for x in world['actor_state_plan']['cast'][0]['states']))
    def test_adversarial_airborne_landing_calibration_acceleration(self):
        h,p,L,r,A,st,m=self.controls[0];q=next(q for q in st['requests'] if q['id']==A[0]['id']);r0=q['params']['elevated_step'];who=A[0]['actor'];opp='L' if r0['foot']=='R' else 'R';land=q['phases']['swing'][1]
        # Removing the opposite primary support creates an unplanned airborne
        # span while the moving foot is swinging. Exact ledger refuses.
        bad=copy.deepcopy(m);bad['contacts']=[z for z in bad['contacts'] if not(z['a'].get('actor')==who and z['a'].get('patch') in (opp+'sole',opp+'toe') and z['mode']=='plant')]
        with self.assertRaises(ValueError):E.descent_contacts(st,q,bad)
        bad=copy.deepcopy(m);z=next(z for z in bad['contacts'] if z['a'].get('actor')==who and z['a'].get('patch')==r0['foot']+'sole' and z['b'].get('surface')==r0['destination_surface'] and z['mode']=='plant');z['i']['hold'][0]+=1
        with self.assertRaises(ValueError):E.descent_contacts(st,q,bad)
        bad=copy.deepcopy(m);bad['samples'][land]['actors'][who]['root']['p'][1]+=.2
        self.assertTrue(any(v['verdict']=='FAIL' for v in F.temporal.check(bad,base=h)))
        for field,val in (('base_surface','foreign'),('rig_sha256','0'*64),('opening_surface','foreign')):
            bad=copy.deepcopy(L);bad['requests'][A[0]['id']]['params']['elevated_step'][field]=val;stage=ST.from_plan(p,bad);motion,why=S.solve(stage,{st['people'][0]['skeleton']:r});self.assertIsNone(motion,(field,why))
        # Native metric target outside actual lower tread; do not guess/move
        # geometry to make the source pose fit.
        bad=copy.deepcopy(L);bad['requests'][A[0]['id']]['params']['elevated_step']['sole_center_m'][0]+=5.;stage=ST.from_plan(p,bad);motion,why=S.solve(stage,{st['people'][0]['skeleton']:r});self.assertIsNone(motion,why)
        # Cross-action heel rise must be source bounded, not a freely extended
        # background pose. Missing terminal hold never passes as flat contact.
        bad=copy.deepcopy(L);bad['requests'][A[-1]['id']]['params']['elevated_step']['heel_roll']['start_i']=0;stage=ST.from_plan(p,bad);self.assertTrue(ST.problems(stage))
        bad=copy.deepcopy(m);term=next(z for z in bad['heel_roll_transitions'] if z.get('terminal_hold'));term['raise_end_i']-=20;obs=F.temporal.Motion(bad,h);K=F.support.Contacts(obs)
        from motion import foot_roll as FR
        with self.assertRaises(ValueError):FR.measured_roll_scope(obs,K,term)
if __name__=='__main__':unittest.main(verbosity=2)
