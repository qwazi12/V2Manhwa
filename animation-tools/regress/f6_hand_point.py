"""Two distinct source/rig/hand/fixture indicative point data controls."""
import copy,hashlib,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'motion'),str(ROOT/'plan'),str(ROOT/'character'),str(ROOT/'world'),str(ROOT/'grey3d'),str(ROOT/'gates'),str(ROOT)]
from regress import f6_motion as F
from motion import hand_point as HP,stage as ST,solve as SOL
from plan import planner,story
from gates import temporal as T,support as SUP,grasp as G
def fixture(root,k):
    side,name=('R','tall') if k==0 else ('L','small');txt='In a library, a librarian waits. The librarian points at a shelf with her right hand.' if k==0 else 'In a station, a clerk waits. The clerk points at a bench with his left hand.'
    P=planner.make(story.text_source(txt),seconds=6,delivery_rates=(24,48,60));a=next(x for x in P['actions'] if x['verb']=='point');who=a['actor'];obj=a['target'];surface=P['opening']['people'][who]['support'];rig=Path(F.numeric_skeleton(root,name));clock=P['timing']['actions'][a['id']]
    # Independent numerical authored candidate, not measured real material.
    target=dict(shape=dict(kind='box',size=[.55,1.8,.4] if k==0 else [.42,.80,.45]),mass=dict(value=20. if k==0 else 10.,source='synthetic fixture'),at=dict(surface=surface,p=[-.36,1.63] if k==0 else [.84,.96]))
    pose=dict(shoulder=dict(flex=77 if k==0 else 50,abd=8,rot=0),elbow=dict(flex=12,pron=0),wrist=dict(flex=0,dev=0));digits={side+f+str(n):dict(flex=0 if f=='index' else 10 if f=='thumb' else (35,55,30)[n-1]) for f in ('thumb','index','middle','ring','little') for n in (1,2,3)};digits[side+'thumb1']['opp']=20
    q=dict(format=HP.FORMAT,plan_sha256=P['plan_sha256'],source_hz=P['timing']['hz'],action=a['id'],actor=who,hand=side,surface=surface,rig_sha256=hashlib.sha256(rig.read_bytes()).hexdigest(),target=obj,target_geometry_sha256=HP.geometry(target),target_local_m=[0.,1.54,0.] if k==0 else [0.,.34,0.],pose_deg=pose,digits_deg=digits,hold_end_f=clock['effect']+(11 if k==0 else 10),evidence=dict(kind='synthetic-fixture',sha256='c'*64,description='explicit synthetic arm/digit source metric and static benign fixture target'))
    L=dict(people={who:dict(skeleton=name,at=[0,0],surface=surface,facing=0 if k==0 else 30)},surfaces={surface:dict(object='platform',friction=dict(value=.8,source='synthetic finite floor'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],things={obj:target},requests={a['id']:dict(params={HP.PARAM:q})})
    return P,L,a,{name:str(rig)}
class Tests(unittest.TestCase):
    def test_two_native_indicative_points_and_refusals(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for k in (0,1):
                P,L,a,rig=fixture(root,k);S=ST.from_plan(P,L);self.assertFalse(ST.problems(S),ST.problems(S));M,why=SOL.solve(S,rig);self.assertIsNotNone(M,why)
                q=M['solver']['hand_point_witness'][a['id']];self.assertEqual(q,HP.measure(M,S,root)[a['id']]);self.assertFalse(q['production_eligible']);self.assertEqual(q['source_effect_i'],P['timing']['actions'][a['id']]['effect']*10);self.assertLess(q['foot_drift_m'],.001)
                for gate in (T.check,SUP.check,G.check):self.assertFalse([v for v in gate(M,base=root) if v['verdict']=='FAIL'])
                from grey3d.motion3_clock import MotionClock
                c=MotionClock.from_motion(M);self.assertEqual([len(c.full_export(x)) for x in (24,48,60)],[144,288,360]);print('actual native indicative point',k,q,flush=True)
                for field,value in (('rig_sha256','e'*64),('target_geometry_sha256','d'*64),('hand','L' if k==0 else 'R'),('hold_end_f',0)):
                    x=copy.deepcopy(L);x['requests'][a['id']]['params'][HP.PARAM][field]=value;v,why=SOL.solve(ST.from_plan(P,x),rig);self.assertIsNone(v,(field,why))
                if k==1:
                    # Frozen original independently authored source target
                    # was above the actual index direction. It remains an
                    # honest physical refusal instead of being accepted by
                    # a broad directional tolerance.
                    x=copy.deepcopy(L);x['requests'][a['id']]['params'][HP.PARAM]['target_local_m']=[0.,.60,0.]
                    v,why=SOL.solve(ST.from_plan(P,x),rig);self.assertIsNone(v);self.assertTrue(any('does not indicate' in z['why'] for z in why))
                x=copy.deepcopy(M);mid=q['source_effect_i'];who=a['actor'];x['samples'][mid]['actors'][who]['local'][q['hand']+'index2']=[.9238795,0,0,.3826834]
                with self.assertRaises(ValueError):HP.measure(x,S,root)
                x=copy.deepcopy(P);a0=next(v for v in x['actions'] if v['id']==a['id']);a0['prov']['quote']='aims'
                with self.assertRaises(ValueError):HP.source(x,a0,L['requests'][a['id']]['params'][HP.PARAM])
    def test_registered_independent_point_proof(self):
        import json,subprocess
        from regress.f6_terminal_route import write,snap,ctx
        from regress.f6_motion_worker import ENV
        from manifest import Manifest
        from motion import hand_point_record as R,worker as W
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            for k in (0,1):
                h=root/str(k);h.mkdir();P,L,a,rig=fixture(h,k);S=ST.from_plan(P,L);M,why=SOL.solve(S,rig);self.assertIsNotNone(M,why)
                m=Manifest(h/'manifest.json',project='point-fixture-'+str(k));pp=write(h/'plan.json',P);lp=write(h/'layout.json',dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source='independent synthetic authored indicative point metric fixture',plan_sha256=W.sha(pp.read_bytes()),plan_semantic_sha256=P['plan_sha256'],layout=L));sp=write(h/'stage.json',S);mp=write(h/'motion.json',M)
                for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout'))):m.register(i,kind,str(f),parents=parents,draft=True)
                rigs=[]
                for key,f in rig.items():i='rig-'+key;m.register(i,'skeleton',str(f),draft=True);rigs.append(i)
                m.register('model','data',str(W.MODEL),draft=True);sem=['plan','layout','stage',*rigs,'model','motion'];m.register('motion','motion',str(mp),parents=sem[:-1],draft=True)
                code=['src:'+x for x in R.CODE];m.register_source_batch([(i,'code',str(ROOT/v)) for i,v in zip(code,R.CODE)])
                E=snap(m,sem+code);fp=write(h/'snapshot.json',E);attempt=h/'proof-attempt';proc=subprocess.run([sys.executable,'-I',str(ROOT/'motion/hand_point_record.py'),'--inputs',str(fp),'--output',str(attempt),'--diagnostic'],cwd=ROOT,env=ENV,capture_output=True,text=True,timeout=120);self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
                file=attempt/'proof.json';q=json.loads(file.read_bytes());m.register('proof',R.KIND,str(file),parents=sem+code,draft=True);self.assertEqual(R.gate(ctx(m,'proof'))[0]['verdict'],'PASS');self.assertFalse(q['production_eligible']);self.assertEqual(q['measurements']['original_F3_failures'],0)
                self.assertTrue(R.production_hold(m,['motion','proof'],['renderrequest']));self.assertTrue(R.production_hold(m,['plan'],['stage']));self.assertTrue(R.production_hold(m,['stage'],['motion']));self.assertFalse(R.production_hold(m,['plan'],['metric-layout']))
                with self.assertRaises(ValueError):R.build({i:v for i,v in E.items() if i!=rigs[0]},diagnostic=True)
                bad=copy.deepcopy(q);bad['production_eligible']=True;f=write(h/'forged.json',bad);m.register('forged',R.KIND,str(f),parents=sem+code,draft=True);self.assertEqual(R.gate(ctx(m,'forged'))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
