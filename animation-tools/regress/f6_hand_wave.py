"""Two unrelated source-grounded open-palm gestures at exact native time.
Numeric source fixtures only: no media, no calibrated real human torque,
source approval, eye target or visual evidence."""
import copy,hashlib,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'motion'),str(ROOT/'plan'),str(ROOT/'character'),str(ROOT/'world'),str(ROOT/'grey3d'),str(ROOT/'gates'),str(ROOT)]
from regress import f6_motion as F
from motion import hand_wave as HW,stage as ST,solve as SOL
from plan import planner,story
from gates import temporal as T,support as SUP,grasp as G

def fixture(root,k):
    name,side=('tall','R') if k==0 else ('small','L')
    txt='In a station, a clerk waits. The clerk waves with his right hand.' if k==0 else 'In a garden, a gardener waits. The gardener waves with his left hand.'
    P=planner.make(story.text_source(txt),seconds=6,delivery_rates=(24,48,60));who=P['characters'][0]['id'];a=next(x for x in P['actions'] if x['verb']=='wave');surf=P['opening']['people'][who]['support'];path=Path(F.numeric_skeleton(root,name));clock=P['timing']['actions'][a['id']];start,effect=clock['phases']['action']
    # Independently numerically measured two different raised hand poses
    # (actual FK, no real anatomical source authority). Both palms face
    # forward and fingers point up in this exact rig.
    pose=dict(shoulder=dict(flex=50 if k==0 else 48,abd=45 if k==0 else 50,rot=-30 if k==0 else -25),elbow=dict(flex=90 if k==0 else 100,pron=0),wrist=dict(flex=0,dev=0))
    q=dict(format=HW.FORMAT,plan_sha256=P['plan_sha256'],action=a['id'],actor=who,hand=side,surface=surf,rig_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),pose_deg=pose,swing_deg=12 if k==0 else 10,raise_end_f=start+(13 if k==0 else 12),wave_end_f=effect+(7 if k==0 else 6),evidence=dict(kind='synthetic-fixture',sha256='b'*64,description='independent exact numeric gesture pose and phase fixture, not real source calibration'))
    L=dict(people={who:dict(skeleton=name,at=[0,0],surface=surf,facing=0)},surfaces={surf:dict(object='platform',friction=dict(value=.8,source='synthetic finite floor fixture'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],requests={a['id']:dict(params={HW.PARAM:q})})
    return P,L,a,{name:str(path)}

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve();cls.controls=[]
        for k in range(2):
            P,L,a,rig=fixture(cls.root,k);S=ST.from_plan(P,L);bad=ST.problems(S)
            if bad or S['unresolved']:raise AssertionError((k,bad,S['unresolved']))
            M,why=SOL.solve(S,rig)
            if M is None:raise AssertionError((k,why))
            cls.controls.append((P,L,a,rig,S,M))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_native_source_waves_and_original_physical_gates(self):
        for P,L,a,rig,S,M in self.controls:
            who=a['actor'];w=M['solver']['hand_wave_witness'][a['id']];self.assertEqual(w['status'],'PROVISIONAL_ACTUAL_ARTICULATED_WAVE');self.assertFalse(w['production_eligible'])
            self.assertEqual(w['source_effect_i'],P['timing']['actions'][a['id']]['effect']*10)
            self.assertLess(w['actual_local_error_deg'],.05);self.assertLess(w['foot_drift_m'],.001);self.assertGreater(min(w['palm_forward_cos']),.35)
            self.assertEqual(HW.measure(M,S,self.root)[a['id']],w)
            for gate in (T.check,SUP.check,G.check):
                fs=gate(M,base=self.root);self.assertFalse([x for x in fs if x['verdict']=='FAIL'])
            self.assertTrue(M['solver']['diagnostic_only']);self.assertEqual(M['solver']['independent_native_checks']['failed'],0)
            from grey3d.motion3_clock import MotionClock
            clk=MotionClock.from_motion(M);self.assertEqual([len(list(clk.full_export(r))) for r in (24,48,60)],[144,288,360])
            print('actual native wave',who,w,flush=True)
    def test_registered_independent_wave_proof(self):
        import json,subprocess
        from regress.f6_terminal_route import write,snap,ctx
        from regress.f6_motion_worker import ENV
        from manifest import Manifest
        from motion import hand_wave_record as R,worker as W
        for k,(P,L,a,rig,S,M) in enumerate(self.controls):
            h=self.root/('proof-'+str(k));h.mkdir();m=Manifest(h/'manifest.json',project='wave-fixture-'+str(k))
            pp=write(h/'plan.json',P);layout=dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source='independent synthetic authored wave metric fixture',plan_sha256=W.sha(pp.read_bytes()),plan_semantic_sha256=P['plan_sha256'],layout=L);lp=write(h/'layout.json',layout);sp=write(h/'stage.json',S);mp=write(h/'motion.json',M)
            for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout'))):m.register(i,kind,str(f),parents=parents,draft=True)
            rigs=[]
            for key,f in rig.items():i='rig-'+key;m.register(i,'skeleton',str(f),draft=True);rigs.append(i)
            m.register('model','data',str(W.MODEL),draft=True);sem=['plan','layout','stage',*rigs,'model','motion'];m.register('motion','motion',str(mp),parents=sem[:-1],draft=True)
            code=['src:'+x for x in R.CODE];m.register_source_batch([(i,'code',str(ROOT/v)) for i,v in zip(code,R.CODE)])
            E=snap(m,sem+code);fp=write(h/'snapshot.json',E);attempt=h/'proof-attempt';proc=subprocess.run([sys.executable,'-I',str(ROOT/'motion/hand_wave_record.py'),'--inputs',str(fp),'--output',str(attempt),'--diagnostic'],cwd=ROOT,env=ENV,capture_output=True,text=True,timeout=120);self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            file=attempt/'proof.json';q=json.loads(file.read_bytes());m.register('proof',R.KIND,str(file),parents=sem+code,draft=True);self.assertEqual(R.gate(ctx(m,'proof'))[0]['verdict'],'PASS');self.assertFalse(q['production_eligible']);self.assertEqual(q['measurements']['original_F3_failures'],0)
            self.assertTrue(R.production_hold(m,['motion','proof'],['renderrequest']))
            self.assertTrue(R.production_hold(m,['plan'],['stage']));self.assertTrue(R.production_hold(m,['stage'],['motion']));self.assertFalse(R.production_hold(m,['plan'],['metric-layout']))
            with self.assertRaises(ValueError):R.build({i:v for i,v in E.items() if i!=rigs[0]},diagnostic=True)
            bad=copy.deepcopy(q);bad['production_eligible']=True;f=write(h/'forged.json',bad);m.register('forged',R.KIND,str(f),parents=sem+code,draft=True);self.assertEqual(R.gate(ctx(m,'forged'))[0]['verdict'],'FAIL')
    def test_missing_stale_foreign_phase_or_actual_pose_refused(self):
        P,L,a,rig,S,M=self.controls[0];aid=a['id'];who=a['actor']
        for fault in ('missing','foreign-hand','stale-rig','too-fast','wrong-source','foreign-phase'):
            q=copy.deepcopy(L);r=q['requests'][aid];m=r['params'][HW.PARAM]
            if fault=='missing':r['params']={}
            elif fault=='foreign-hand':m['hand']='L'
            elif fault=='stale-rig':m['rig_sha256']='c'*64
            elif fault=='too-fast':m['raise_end_f']=P['timing']['actions'][aid]['effect']-1
            elif fault=='wrong-source':m['plan_sha256']='d'*64
            else:r['motion_phases']={'raise':[0,1]}
            bad=ST.from_plan(P,q);v,why=SOL.solve(bad,rig);self.assertIsNone(v,(fault,why));self.assertTrue(why)
        bad=copy.deepcopy(M);k=M['solver']['hand_wave_witness'][aid]['source_effect_i'];bad['samples'][k]['actors'][who]['local']['Rwrist']=[1,0,0,0]
        with self.assertRaises(ValueError):HW.measure(bad,S,self.root)
        foreign=copy.deepcopy(P);x=next(x for x in foreign['actions'] if x['id']==aid);x['prov']['quote']='beckons';m=L['requests'][aid]['params'][HW.PARAM]
        with self.assertRaises(ValueError):HW.source(foreign,x,m)
if __name__=='__main__':unittest.main(verbosity=2)
