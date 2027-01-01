"""Actual two-source loaded walk/carry on named metric supports.
Synthetic geometry/calibration, no media or production approval.
"""
import sys,tempfile,copy,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from plan import planner,story,approach
from f5_prop_handoff import layout
from f6_supported_acquisition import setup
import f6_motion as F
import prop_transport as PT
TEXTS=('In a kitchen, a cook waits by a cup on the counter. The cook reaches for the cup with his right hand. The cook grips the cup with his right hand. The cook lifts the cup with his right hand. The cook carries the cup. The cook puts the cup down on the table. The cook releases the cup.',
'In a shop, a clerk waits beside a box on the table. The clerk reaches for the box with his left hand. The clerk grips the box with his left hand. The clerk lifts the box with his left hand. The clerk carries the box. The clerk puts down the box on the counter. The clerk releases the box.')
def source(k,root):
 stage,rig=setup(k,np.zeros(3),root);p=planner.make(story.text_source(TEXTS[k]),seconds=10,delivery_rates=(24,48,60));assert not p['unresolved'],p['unresolved']
 reach=next(a for a in p['actions'] if a['verb']=='reach');wit,why=approach.supported_lift(p,reach['id']);assert wit,why
 l=layout(p);w=wit['actor'];obj=wit['target'];support=wit['source_support'];dest=wit['destination_support'];r=next(a for a in stage['requests'] if a['verb']=='grab')['params']['supported_contact'];l['people'][w]['skeleton']=stage['people'][0]['skeleton']
 t=stage['things'][0];l['things'][obj].update(shape=t['shape'],at=t['at']);ground=l['people'][w]['surface'];D=.45 if k==0 else .32
 # Explicit metric clearance of the narrow source/destination support.
 # Source text places actor beside the prop, not at an invented fixed offset.
 origin_x=0. if k==0 else -.8*F.SK.load(rig).length('Lhand');l['people'][w]['at']=[float(origin_x),0.]
 l['objects'] += [dict(id=support,static=True,p=[0,0,0],q=[1,0,0,0]),dict(id=dest,static=True,p=[0,0,0],q=[1,0,0,0])];top=next(s for s in stage['surfaces'] if s['id']=='table_top')
 l['supported_surfaces']={support:dict(id='table_top',object=support,local=top['local'],friction=top['friction'],source='synthetic exact finite source fixture'),dest:dict(id='destination_top',object=dest,local=(np.asarray(top['local'])+[0,0,D]).tolist(),friction=top['friction'],source='synthetic exact finite destination fixture')}
 l['requests'][wit['grip']]=dict(params=dict(supported_contact=r))
 temp=copy.deepcopy(stage);temp['objects'].append(dict(id='support_table',static=True,p=[0,0,0],q=[1,0,0,0]));temp['things'][0]['id']=obj;W=F.S.World(temp);thing=W.things[obj];sk=F.SK.load(rig)
 cal=dict(format=PT.CAL,evidence=dict(kind='synthetic',source='numeric fixture known mass/friction and capacity only',sha256='a'*64),object_mass_kg=l['things'][obj]['mass']['value'],object_com_m=[0.,thing.h/2,0.],geometry_sha256=PT.geom_sha(thing.surfaces()),holder_mass_kg=sk.data['mass_kg'],skeleton_sha256=F.S.hashlib.sha256(Path(rig).read_bytes()).hexdigest(),material_mu=.65,digit_normal_capacity_N={d:20. for d in PT.DIGITS},ground_normal_capacity_N={'L':1000.,'R':1000.},source_support_capacity_N=30.,destination_support_capacity_N=30.)
 l['requests'][wit['lift']]=dict(params=dict(lift_height_m=.045 if k==0 else .03,load_calibration=cal))
 l['requests'][wit['carry']]=dict(params=dict(carry_route=dict(origin_xz=[float(origin_x),0.],goal_xz=[float(origin_x),D],ground_surface=ground,first_foot='L' if k==0 else 'R',source='authored synthetic exact route fixture')))
 l['requests'][wit['put_down']]=dict(params=dict(destination_surface='destination_top',destination_xz=[float(t['at']['p'][0]),float(t['at']['p'][1])+D]))
 T=p['timing']['actions'][wit['grip']];a,b=[x*10 for x in T['f']];e=T['effect']*10;l['requests'][wit['grip']]['motion_phases']=dict(approach=[a,a+10],close=[a+10,e],hold=[e,b])
 T=p['timing']['actions'][wit['release']];a,b=[x*10 for x in T['f']];e=T['effect']*10;l['requests'][wit['release']]=dict(motion_phases=dict(hold_before_open=[a,e-1],open=[e-1,e-1+(b-e+1)//2],withdraw=[e-1+(b-e+1)//2,b]))
 st=F.ST.from_plan(p,l);assert not F.ST.problems(st),F.ST.problems(st)
 return st,rig,p,l,wit

from motion3_clock import MotionClock

def failures(report,rule=None):return [r for r in report if r['verdict']=='FAIL' and (rule is None or r['rule']==rule)]

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[]
        for k in (0,1):
            s,rig,p,l,w=source(k,c.root);m,why=F.S.solve(s,{s['people'][0]['skeleton']:rig})
            if m is None:raise AssertionError(why)
            c.controls.append((s,rig,p,l,w,m))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_source_route_and_coupled_wrenches(self):
        for s,rig,p,l,w,m in self.controls:
            g=next(c for c in m['contacts'] if c['mode']=='grip');tr=m['supported_grips'][g['id']]['transport'];route=tr['route'];a,b=tr['phases']['carry'];target=np.asarray(route['goal_xz'])-np.asarray(route['origin_xz'])
            self.assertNotEqual(tr['source_surface'],tr['destination_surface']);self.assertEqual(route['request'],w['carry'])
            o=next(o for o in m['objects'] if o['id']==w['target']);P=np.asarray([t['p'] for t in o['transforms']]);self.assertTrue(np.allclose(P[b,[0,2]]-P[a,[0,2]],target,atol=3e-6))
            self.assertGreater(P[a,1]-P[0,1],.02);self.assertTrue(np.allclose(P[-1],tr['destination_m'],atol=3e-6))
            M=F.temporal.Motion(m,self.root);q0=np.mean([M.joint(w['actor'],side+'ankle')[a,[0,2]] for side in 'LR'],axis=0);q1=np.mean([M.joint(w['actor'],side+'ankle')[b,[0,2]] for side in 'LR'],axis=0)
            self.assertTrue(np.allclose(q1-q0,target,atol=.005));self.assertGreaterEqual(m['solver']['measures'][w['actor']]['travel']['steps'],2)
            states=m['things'][w['target']]['grip_state'];self.assertEqual(states[-1]['support'],tr['destination_surface']);self.assertIsNone(states[-1]['holder'])
            self.assertIn('prop_carry_started',[v['kind'] for v in m['things'][w['target']]['events']])
            fs=[v for gate in (F.temporal,F.support,F.grasp) for v in gate.check(m,base=self.root)]
            self.assertFalse(failures(fs),[(v['rule'],v['observed']) for v in failures(fs)])
            self.assertTrue(any(v['rule']=='SUP-03' and v['verdict']=='PASS' and 'coupled actual prop/holder native wrench' in v['observed'] for v in fs))
            self.assertTrue(any(v['rule']=='SUP-11' and v['verdict']=='NEEDS REVIEW' for v in fs));self.assertTrue(m['solver']['diagnostic_only'])
            c=MotionClock.from_motion(m)
            for fps in (24,48,60):self.assertEqual(len(list(c.full_export(fps))),int(c.duration*fps))
    def test_independent_small_source_release_native_continuity(self):
        s,rig,p,l,w,m=self.controls[1]
        self.assertFalse(F.ST.problems(s));self.assertIsNotNone(m)
        actor=w['actor'];side=w['hand'][0];scope=m['solver']['measures'][actor]['supported_hand_paths'][0]
        self.assertEqual(scope['modes']['withdraw']['kind'],'continuous_waypoint')
        self.assertEqual(scope['withdraw_window'],next(q for q in s['requests'] if q['id']==w['release'])['phases']['withdraw'])
        motion=F.temporal.Motion(m,self.root);trace=motion.joint(actor,side+'middle4')
        i,j=scope['withdraw_window'];accel=np.linalg.norm(np.diff(trace,n=2,axis=0),axis=1)*240**2
        self.assertLessEqual(float(accel[i-1:j].max()),480.)
        self.assertTrue(any(q['field'].endswith('material_wrench') for q in m['unknown']))
    def test_exact_source_effects_and_prior_layout_refused(self):
        s,rig,p,l,w,m=self.controls[0];tim=p['timing']['actions']
        obj=m['things'][w['target']];events={e['kind']:e['i'] for e in obj['events']}
        for event,role in (('grasp_acquired','grip'),('prop_lifted','lift'),('prop_placed','put_down'),('grasp_released','release')):
            self.assertEqual(events[event],tim[w[role]]['effect']*10)
        r=copy.deepcopy(l);t=tim[w['release']];a,b=[i*10 for i in t['f']];e=t['effect']*10
        r['requests'][w['release']]['motion_phases']=dict(open=[a,e],withdraw=[e,b])
        self.assertTrue(any('exact source effect' in x for x in F.ST.problems(F.ST.from_plan(p,r))))
        for role,wrong in (('lift',{'take_load':[490,720],'raise':[720,950]}),('put_down',{'lower':[1710,1900],'unload':[1900,2090]})):
            q=copy.deepcopy(l);q['requests'][w[role]]['motion_phases']=wrong
            self.assertTrue(any('exact source effect' in x for x in F.ST.problems(F.ST.from_plan(p,q))))

    def test_source_timed_pickup_living_replay(self):
        from f6_plan_world import data,compile
        from world import plan_world as PW,prop_continuity as PC
        s,rig,p,l,w,m=self.controls[0];_,_,d=data(1);who=w['actor'];n=m['samples_n'];obj=w['target'];grip=next(iter(m['supported_grips'].values()));a,b=grip['hold'];joint=grip['side']+'wrist'
        d['stage_sha256']=PW.raw_sha(PW.canon(s));d['plan_sha256']=PW.raw_sha(PW.canon(p))
        d['actors']={who:[dict(i=[0,n-1],condition='healthy',intent='author-inferred standing pickup fixture',attention=dict(kind='point',point_m=[0.,1.,2.]),breathing=True,still_reason='source stationary waiting and grip',source='synthetic exact test directive')]}
        t=next(o for o in m['objects'] if o['id']==obj)
        d['props']={obj:dict(source='synthetic native attachment fixture',max_speed_mps=5.,attachments=[dict(i=[a,b],actor=who,joint=joint,offset_world_m=(np.asarray(t['transforms'][a]['p'])-np.asarray(m['samples'][a]['actors'][who]['joints'][joint])).tolist())])}
        air=d['air'];eid=who+'-hair';air['scope']=[dict(id=eid,kind='hair',mode='tether',anchor=dict(actor=who,joint='head'),source='synthetic material fixture',source_sha256='1'*64,fixture=True)]
        e=air['entities'][0];e.update(id=eid,anchor=dict(actor=who,joint='head'))
        e['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(m['samples'][0]['actors'][who]['joints']['head'],m['samples'][1]['actors'][who]['joints']['head'])]
        air['field']['samples']=[dict(i=i,velocity_mps=[0,0,0]) for i in range(n)];e['exposure']['samples']=[dict(i=i,factor=1.) for i in range(n)]
        air['coverage']=[dict(id=x['id'],effects=[eid] if x['id']==who else [],source='synthetic exact material roster',fixture=True,none_reason='rigid fixed source item') for x in s['people']+s['things']+s['objects']]
        out=compile(p,s,d,m,diagnostic=True);self.assertEqual(out['native_prop_owner_conflicts'],[]);self.assertFalse(any(x['verdict']=='FAIL' for x in out['tracks']['actor_findings']),out['unresolved'])
        cam=F.C.solve_camera(s,m)
        # Ordinary registered replay receives JSON-native Python numbers;
        # the layout fixture may hold NumPy scalar coordinates before writing.
        import json
        args=[p,s,m,out['actor_state_plan'],out['tracks']['actor'],out['air_roster'],out['air_spec'],out['tracks']['air'],cam]
        args=[json.loads(PW.canon(x)) for x in args]
        pc=PC.analyze(*args[:-1],CAM=args[-1])
        self.assertEqual(pc['props'][obj]['attached'],b-a+1);self.assertFalse(pc['production_eligible'])
        # Held hand/object remain exact; all actual movement is FK and IK.
        dec=next(x for x in m['declared'] if x['field'].endswith('supported_pickup_torso_settle'));self.assertEqual(dec['value']['peak_lean_deg'],.4)
        assert out['status']=='NEEDS REVIEW' # synthetic material source never production permission

    def test_missing_or_wrong_metric_route_and_loaded_turn(self):
        s,rig,p,l,w,m=self.controls[0]
        q=copy.deepcopy(l);q['requests'][w['carry']]['params'].pop('carry_route')
        self.assertTrue(F.ST.problems(F.ST.from_plan(p,q)))
        for fault in ('origin','turn','ground'):
            q=copy.deepcopy(s);r=next(t for t in q['requests'] if t['verb']=='prop_carry')['params']['carry_route']
            if fault=='origin':r['origin_xz'][0]+=.2
            elif fault=='turn':r['goal_xz'][0]+=.2
            else:r['ground_surface']='destination_top'
            out,why=F.S.solve(q,{q['people'][0]['skeleton']:rig})
            self.assertIsNone(out,fault);self.assertTrue(why,fault)
    def test_native_carry_route_forgery_and_detached_object(self):
        s,rig,p,l,w,m=self.controls[0];gid=next(iter(m['supported_grips']));obj=w['target']
        for fault in ('route','event','detach'):
            q=copy.deepcopy(m);tr=q['supported_grips'][gid]['transport'];a,b=tr['phases']['carry']
            if fault=='route':tr['route']['goal_xz'][1]+=.1
            elif fault=='event':q['things'][obj]['events']=[e for e in q['things'][obj]['events'] if e['kind']!='prop_carry_ended']
            else:next(o for o in q['objects'] if o['id']==obj)['transforms'][(a+b)//2]['p'][0]+=.05
            self.assertTrue(failures(F.support.check(q,base=self.root),'SUP-03'),fault)
    def test_exact_native_analytic_route_rate_and_no_step_in_force(self):
        for hz in (120,240,480):
            c=MotionClock([hz,1],5*hz+1);ph={'take_load':[0,hz],'raise':[hz,2*hz],'carry':[2*hz,3*hz],'lower':[3*hz,4*hz],'unload':[4*hz,5*hz]}
            route=dict(origin_xz=[0.,0.],goal_xz=[0.,.5],ground_surface='fixture',first_foot='R',source='pure numeric',request='carry')
            tr=PT.trajectory(c,[0,0,0],[0,0,.5],.05,ph,1.,route=route)
            self.assertTrue(np.allclose(tr['pos'][3*hz]-tr['pos'][2*hz],[0,0,.5]))
            self.assertTrue(np.allclose(tr['vel'][2*hz],0));self.assertTrue(np.allclose(tr['vel'][3*hz],0));self.assertTrue(np.allclose(tr['acc'][2*hz],0));self.assertTrue(np.allclose(tr['acc'][3*hz],0))
            self.assertTrue(np.allclose(tr['hand']+tr['base'][:,None]*[0,1,0],tr['acc']+[0,9.81,0]))
if __name__=='__main__':unittest.main(verbosity=2)
