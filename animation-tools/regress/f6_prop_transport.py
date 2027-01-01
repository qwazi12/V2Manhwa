"""Actual source pickup/place, synthetic calibrated force and contact controls.
No media or production claims. Requires c7e2615 source lift semantics.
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
TEXTS=('In a kitchen, a cook waits by a cup on the counter. The cook reaches for the cup with his right hand. The cook grips the cup with his right hand. The cook lifts the cup with his right hand. The cook puts the cup down on the counter. The cook releases the cup.',
'In a shop, a clerk waits beside a box on the table. The clerk reaches for the box with his left hand. The clerk grips the box with his left hand. The clerk lifts the box with his left hand. The clerk puts down the box on the table. The clerk releases the box.')
def source(k,root):
 stage,rig=setup(k,np.zeros(3),root);p=planner.make(story.text_source(TEXTS[k]),seconds=8,delivery_rates=(24,48,60));assert not p['unresolved'],p['unresolved']
 reach=next(a for a in p['actions'] if a['verb']=='reach');wit,why=approach.supported_lift(p,reach['id']);assert wit,why
 l=layout(p);w=wit['actor'];obj=wit['target'];support=wit['source_support'];r=next(a for a in stage['requests'] if a['verb']=='grab')['params']['supported_contact'];l['people'][w]['skeleton']=stage['people'][0]['skeleton']
 t=stage['things'][0];l['things'][obj].update(shape=t['shape'],at=t['at'])
 l['objects'].append(dict(id=support,static=True,p=[0,0,0],q=[1,0,0,0]));top=next(s for s in stage['surfaces'] if s['id']=='table_top')
 l['supported_surfaces']={support:dict(id='table_top',object=support,local=top['local'],friction=top['friction'],source='synthetic exact finite support fixture')}
 l['requests'][wit['grip']]=dict(params=dict(supported_contact=r))
 # Independently specified diagnostic calibration, synthetic known homogeneous solid.
 temp=copy.deepcopy(stage);temp['objects'].append(dict(id='support_table',static=True,p=[0,0,0],q=[1,0,0,0]));temp['things'][0]['id']=obj;W=F.S.World(temp);thing=W.things[obj];sk=F.SK.load(rig)
 cal=dict(format=PT.CAL,evidence=dict(kind='synthetic',source='numeric fixture known mass/friction and capacity only',sha256='a'*64),object_mass_kg=l['things'][obj]['mass']['value'],object_com_m=[0.,thing.h/2,0.],geometry_sha256=PT.geom_sha(thing.surfaces()),holder_mass_kg=sk.data['mass_kg'],skeleton_sha256=F.S.hashlib.sha256(Path(rig).read_bytes()).hexdigest(),material_mu=.65,digit_normal_capacity_N={d:20. for d in PT.DIGITS},ground_normal_capacity_N={'L':1000.,'R':1000.},source_support_capacity_N=30.,destination_support_capacity_N=30.)
 l['requests'][wit['lift']]=dict(params=dict(lift_height_m=.045 if k==0 else .03,load_calibration=cal))
 l['requests'][wit['put_down']]=dict(params=dict(destination_surface='table_top',destination_xz=[float(v) for v in t['at']['p']]))
 T=p['timing']['actions'][wit['grip']];a,b=[x*10 for x in T['f']];e=T['effect']*10;l['requests'][wit['grip']]['motion_phases']=dict(approach=[a,a+10],close=[a+10,e],hold=[e,b])
 T=p['timing']['actions'][wit['release']];a,b=[x*10 for x in T['f']];e=T['effect']*10;mid=e-1+(b-e+1)//2;l['requests'][wit['release']]=dict(motion_phases=dict(hold_before_open=[a,e-1],open=[e-1,mid],withdraw=[mid,b]))
 st=F.ST.from_plan(p,l);assert not F.ST.problems(st),F.ST.problems(st)
 return st,rig,p,l,wit

from motion3_clock import MotionClock

def failures(r,rule=None):return [v for v in r if v['verdict']=='FAIL' and (rule is None or v['rule']==rule)]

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
    def test_two_source_native_load_transfer_controls(self):
        for s,rig,p,l,w,m in self.controls:
            g=next(c for c in m['contacts'] if c['mode']=='grip');r=m['supported_grips'][g['id']]['transport'];ph=r['phases'];obj=w['target']
            o=next(x for x in m['objects'] if x['id']==obj);self.assertFalse(o['static'])
            P=np.asarray([v['p'] for v in o['transforms']]);self.assertGreater(P[:,1].max()-P[0,1],.02)
            self.assertTrue(np.allclose(P[0],P[-1],atol=2e-6))
            L=m['things'][obj]['transport_load_track'];self.assertEqual(len(L),m['samples_n'])
            self.assertEqual([v['i'] for v in L],list(range(m['samples_n'])))
            H=np.asarray([v['hand_on_prop_N'] for v in L]);B=np.asarray([v['support_normal_N'] for v in L]);Q=np.asarray([v['prop_on_hand_N'] for v in L])
            self.assertTrue(np.allclose(H+Q,0));self.assertAlmostEqual(B[0],.2*9.81);self.assertEqual(B[ph['raise'][1]],0.)
            self.assertAlmostEqual(B[-1],.2*9.81);self.assertEqual(H[-1,1],0.);self.assertGreater(H[:,1].max(),.2*9.81)
            self.assertIn(None,[v['support'] for v in m['things'][obj]['grip_state']])
            obs=F.temporal.Motion(m,self.root);C=F.support.mass_centre(lambda j:obs.joint(w['actor'],j))
            self.assertGreater(np.linalg.norm(C[ph['raise'][0]]-C[ph['take_load'][0]]),.00001)
            fs=[v for gate in (F.temporal,F.support,F.grasp) for v in gate.check(m,base=self.root)]
            self.assertFalse(failures(fs),[(v['rule'],v['observed']) for v in failures(fs)])
            self.assertTrue(any(v['rule']=='SUP-03' and v['verdict']=='PASS' and 'coupled actual prop/holder native wrench' in v['observed'] for v in fs))
            self.assertTrue(any(v['rule']=='SUP-11' and v['verdict']=='NEEDS REVIEW' and 'angular' in v['observed'] for v in fs))
            self.assertTrue(m['solver']['diagnostic_only'])
            clock=MotionClock.from_motion(m)
            for fps in (24,48,60):self.assertEqual(len(list(clock.full_export(fps))),int(clock.duration*fps))
    def test_missing_or_wrong_calibration_and_exact_source(self):
        s,rig,p,l,w,m=self.controls[0];q=copy.deepcopy(l);q['requests'][w['lift']]['params'].pop('load_calibration')
        self.assertTrue(F.ST.problems(F.ST.from_plan(p,q)))
        q=copy.deepcopy(l);q['requests'][w['put_down']]['params']['destination_surface']='unknown'
        self.assertTrue(F.ST.problems(F.ST.from_plan(p,q)))
        # The prior fixture opened from the request start, releasing the
        # actual grip before the sealed source effect. It must still fail.
        q=copy.deepcopy(l);T=p['timing']['actions'][w['release']];a,b=[x*10 for x in T['f']];e=T['effect']*10
        q['requests'][w['release']]['motion_phases']=dict(open=[a,e],withdraw=[e,b])
        bad=F.ST.from_plan(p,q)
        self.assertTrue(F.ST.problems(bad))
        self.assertTrue(any(x.get('field')==f"requests.{w['release']}.source_transport_effect" for x in bad['unresolved']))
        g=next(iter(m['supported_grips'].values()))['transport'];cal=copy.deepcopy(g['calibration'])
        for fault in ('mass','rig','friction','capacity'):
            c=copy.deepcopy(cal)
            if fault=='mass':c['object_mass_kg']=2.
            elif fault=='rig':c['skeleton_sha256']='0'*64
            elif fault=='friction':c['material_mu']=None
            else:c['digit_normal_capacity_N'].pop('thumb')
            with self.assertRaises(ValueError):PT.calibration(c,cal['object_mass_kg'],cal['holder_mass_kg'],cal['skeleton_sha256'],cal['geometry_sha256'])
    def test_forged_native_load_and_capacity_refused(self):
        s,rig,p,l,w,m=self.controls[1];gid=next(iter(m['supported_grips']));obj=w['target']
        for fault in ('force','capacity','ground','teleport','event'):
            q=copy.deepcopy(m);tr=q['supported_grips'][gid]['transport'];i=tr['phases']['raise'][0]+1
            if fault=='force':q['things'][obj]['transport_load_track'][i]['hand_on_prop_N'][1]+=1
            elif fault=='capacity':tr['calibration']['digit_normal_capacity_N']={d:.01 for d in PT.DIGITS}
            elif fault=='ground':tr['calibration']['ground_normal_capacity_N']={'L':1.,'R':1.}
            elif fault=='teleport':next(o for o in q['objects'] if o['id']==obj)['transforms'][i]['p'][0]+=.1
            else:q['things'][obj]['events']=[e for e in q['things'][obj]['events'] if e['kind']!='prop_placed']
            self.assertTrue(failures(F.support.check(q,base=self.root),'SUP-03'),fault)
    def test_conservative_friction_cone_and_timing(self):
        points=[dict(group='L',vertices=[[-.01,0,0]],normal=[1,0,0],mu=.5,capacity_N=5.),dict(group='R',vertices=[[.01,0,0]],normal=[-1,0,0],mu=.5,capacity_N=5.)]
        self.assertIsNotNone(PT.wrench(points,[0,2,0],[0,0,0],[0,0,0]));self.assertIsNone(PT.wrench(points,[0,6,0],[0,0,0],[0,0,0]))
        for hz in (120,240,480):
            c=MotionClock([hz,1],4*hz+1);ph={'take_load':[0,hz],'raise':[hz,2*hz],'lower':[2*hz,3*hz],'unload':[3*hz,4*hz]}
            q=PT.trajectory(c,[0,0,0],[0,0,0],.05,ph,1.);self.assertEqual(len(q['pos']),4*hz+1);self.assertAlmostEqual(q['base'][0],9.81);self.assertAlmostEqual(q['base'][-1],9.81);self.assertEqual(q['base'][2*hz],0.)

if __name__=='__main__':unittest.main(verbosity=2)
