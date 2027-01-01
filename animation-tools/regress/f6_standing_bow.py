"""Actual source-conditioned shallow standing bow, data only."""
import copy,hashlib,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'motion'),str(ROOT/'plan'),str(ROOT/'character'),str(ROOT/'world'),str(ROOT/'grey3d'),str(ROOT/'gates'),str(ROOT)]
from regress import f6_motion as F
from motion import standing_bow as SB,stage as ST,solve as SOL
from plan import planner,story
from gates import temporal as T,support as SUP,grasp as G

def fixture(root,k):
    name='tall' if k==0 else 'small';txt='In a temple, a monk waits. The monk bows.' if k==0 else 'In a hall, a musician waits. The musician bows.'
    P=planner.make(story.text_source(txt),seconds=6,delivery_rates=(24,48,60));who=P['characters'][0]['id'];a=next(x for x in P['actions'] if x['verb']=='bow');surf=P['opening']['people'][who]['support'];path=Path(F.numeric_skeleton(root,name));clock=P['timing']['actions'][a['id']]
    q=dict(format=SB.FORMAT,plan_sha256=P['plan_sha256'],source_hz=P['timing']['hz'],action=a['id'],actor=who,surface=surf,rig_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),angle_deg=12 if k==0 else 10,hold_end_f=clock['effect']+(10 if k==0 else 9),evidence=dict(kind='synthetic-fixture',sha256='c'*64,description='explicit independently authored synthetic shallow bow, no real physical calibration'))
    L=dict(people={who:dict(skeleton=name,at=[0,0],surface=surf,facing=0 if k==0 else 45)},surfaces={surf:dict(object='platform',friction=dict(value=.8,source='synthetic finite floor fixture'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],requests={a['id']:dict(params={SB.PARAM:q})})
    return P,L,a,{name:str(path)}
class Tests(unittest.TestCase):
    def test_actual_native_distinct_source_bows_and_refusals(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for k in (0,1):
                P,L,a,rig=fixture(root,k);S=ST.from_plan(P,L);self.assertFalse(ST.problems(S),ST.problems(S));M,why=SOL.solve(S,rig);self.assertIsNotNone(M,why)
                w=M['solver']['standing_bow_witness'][a['id']];self.assertFalse(w['production_eligible']);self.assertEqual(w['source_effect_i'],P['timing']['actions'][a['id']]['effect']*10);self.assertEqual(w,SB.measure(M,S,root)[a['id']]);self.assertLess(w['foot_drift_m'],.001)
                for gate in T.check,SUP.check,G.check:self.assertFalse([v for v in gate(M,base=root) if v['verdict']=='FAIL'])
                from grey3d.motion3_clock import MotionClock
                c=MotionClock.from_motion(M);self.assertEqual([len(c.full_export(x)) for x in (24,48,60)],[144,288,360]);print('actual source bow',k,w,flush=True)
                for key,value in (('rig_sha256','e'*64),('hold_end_f',0),('angle_deg',50),('plan_sha256','d'*64)):
                    x=copy.deepcopy(L);x['requests'][a['id']]['params'][SB.PARAM][key]=value;z=ST.from_plan(P,x);v,why=SOL.solve(z,rig);self.assertIsNone(v,(key,why))
                x=copy.deepcopy(M);who=a['actor'];mid=w['source_effect_i'];x['samples'][mid]['actors'][who]['local']['chest']=[1,0,0,0]
                with self.assertRaises(ValueError):SB.measure(x,S,root)
    def test_registered_independent_bow_proof(self):
        import json,subprocess
        from regress.f6_terminal_route import write,snap,ctx
        from regress.f6_motion_worker import ENV
        from manifest import Manifest
        from motion import standing_bow_record as R,worker as W
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            for k in (0,1):
                h=root/str(k);h.mkdir();P,L,a,rig=fixture(h,k);S=ST.from_plan(P,L);M,why=SOL.solve(S,rig);self.assertIsNotNone(M,why)
                m=Manifest(h/'manifest.json',project='bow-fixture-'+str(k));pp=write(h/'plan.json',P);lp=write(h/'layout.json',dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source='independent synthetic authored bow metric fixture',plan_sha256=W.sha(pp.read_bytes()),plan_semantic_sha256=P['plan_sha256'],layout=L));sp=write(h/'stage.json',S);mp=write(h/'motion.json',M)
                for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout'))):m.register(i,kind,str(f),parents=parents,draft=True)
                rigs=[]
                for key,f in rig.items():i='rig-'+key;m.register(i,'skeleton',str(f),draft=True);rigs.append(i)
                m.register('model','data',str(W.MODEL),draft=True);sem=['plan','layout','stage',*rigs,'model','motion'];m.register('motion','motion',str(mp),parents=sem[:-1],draft=True)
                code=['src:'+x for x in R.CODE];m.register_source_batch([(i,'code',str(ROOT/v)) for i,v in zip(code,R.CODE)])
                E=snap(m,sem+code);fp=write(h/'snapshot.json',E);attempt=h/'proof-attempt';proc=subprocess.run([sys.executable,'-I',str(ROOT/'motion/standing_bow_record.py'),'--inputs',str(fp),'--output',str(attempt),'--diagnostic'],cwd=ROOT,env=ENV,capture_output=True,text=True,timeout=120);self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
                file=attempt/'proof.json';q=json.loads(file.read_bytes());m.register('proof',R.KIND,str(file),parents=sem+code,draft=True);self.assertEqual(R.gate(ctx(m,'proof'))[0]['verdict'],'PASS');self.assertFalse(q['production_eligible']);self.assertEqual(q['measurements']['original_F3_failures'],0)
                self.assertTrue(R.production_hold(m,['motion','proof'],['renderrequest']));self.assertTrue(R.production_hold(m,['plan'],['stage']));self.assertTrue(R.production_hold(m,['stage'],['motion']));self.assertFalse(R.production_hold(m,['plan'],['metric-layout']))
                with self.assertRaises(ValueError):R.build({i:v for i,v in E.items() if i!=rigs[0]},diagnostic=True)
                bad=copy.deepcopy(q);bad['production_eligible']=True;f=write(h/'forged.json',bad);m.register('forged',R.KIND,str(f),parents=sem+code,draft=True);self.assertEqual(R.gate(ctx(m,'forged'))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
