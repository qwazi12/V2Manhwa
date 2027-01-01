"""Generic everyday motion and camera; independent joint evidence, no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f5_generality import contract
from f6_motion import numeric_skeleton,S,ST,temporal,MotionClock
from motion import layout as L,performance as PF,actions as A
from character import skeleton as SK
import planner,story,schema
CASES=[
    dict(text='In a library, a librarian glances at a shelf and nods.',actors={'librarian':('small',0,0,0)},props={'shelf':(.5,3,[.3,1.6,.3])}),
    dict(text='In a market, Ada waits. Ben waits. Ada looks at Ben. Ben nods to Ada.',actors={'ada':('tall',-1,0,75),'ben':('small',1,1,240)},props={})
]
class Tests(unittest.TestCase):
    def test_two_unrelated_actual_source_performances(self):
        with tempfile.TemporaryDirectory() as d:
            paths={key:numeric_skeleton(Path(d),key) for key in ('tall','small')}
            for case in CASES:
                p=planner.make(story.text_source(case['text']),delivery_rates=(24,48,60));raw,c,ss=contract(p,case,paths);l=L.generate(raw,c,ss);st=ST.from_plan(p,l['layout'])
                with self.subTest(source=case['text']):
                    self.assertFalse(ST.problems(st));m,cam,ref=S.solve_bundle(st,paths,width=160,height=120)
                    self.assertIsNotNone(m,ref);self.assertIsNotNone(cam,ref);self.assertTrue(cam['diagnostic_only'])
                    self.assertEqual(set(m['skeletons']),set(case['actors']))
                    self.assertFalse([f for f in temporal.check(m,base=Path(d)) if f['verdict']=='FAIL'])
                    clock=MotionClock.from_motion(m);self.assertEqual(sum(len(v) for v in cam['samples'].values()),clock.terminal_i)
                    a=next(x for x in st['requests'] if x['verb']=='nod');meas=PF.measured_head(m,a['actor'],*a['i'])
                    # Measured geometry of the actual native local rotations.
                    if a['target']:
                        rig=SK.Skeleton.load(paths[case['actors'][a['actor']][0]]) if hasattr(SK.Skeleton,'load') else SK.Skeleton(__import__('json').loads(Path(paths[case['actors'][a['actor']][0]]).read_bytes()))
                        res,yaw=PF.directed_residual(m,a,rig)
                        self.assertGreater(float(res.max()),8);self.assertLess(abs(float(res[0])),1);self.assertLess(abs(float(res[-1])),1);self.assertLess(float(yaw.max()),3)
                    else:
                        self.assertGreater(float(meas[:,1].max()-max(meas[0,1],meas[-1,1])),8)
                    self.assertTrue(any(x['request']==a['id'] and x['purpose']=='nods' for x in m['state'][a['actor']]))
                    # Actual motion, not an asserted producer angle: replacing
                    # all neck/head poses with identity removes the gesture.
                    q=copy.deepcopy(m)
                    for row in q['samples']:
                        for j in ('neck','head'):row['actors'][a['actor']]['local'][j]=[1,0,0,0]
                    self.assertTrue(np.max(np.abs(PF.measured_head(q,a['actor'],*a['i'])))<1e-8)
    def test_speech_listener_exact_timing_but_no_lip_or_voice_claim(self):
        p=planner.make(story.text_source('In a classroom, a teacher speaks to a student. The student listens to the teacher and nods.'),delivery_rates=(24,48,60))
        self.assertEqual([e['verb'] for e in p['reader']['events']],['speak','listen','nod']);self.assertEqual(p['status'],'BLOCKED')
        st=ST.from_plan(p,{})
        obs=[x['value'] for x in st['declared'] if x['field'].endswith('.dialogue')]
        self.assertEqual([(r['role'],r['actor'],r['target']) for r in obs],[('speaker','teacher','student'),('listener','student','teacher')])
        for r in obs:
            self.assertEqual(r['physical_status'],'HOLD');self.assertTrue(r['native_range'][1]>r['native_range'][0]);self.assertTrue(any('phoneme' in x for x in r['missing']))
        self.assertFalse(any(x['verb'] in ('speak','listen') for x in st['requests']))
        self.assertTrue(any('speech/listening needs exact audio' in x['why'] for x in st['unresolved']))
        q=copy.deepcopy(p);a=next(x for x in q['actions'] if x['verb']=='speak');a['target']=None
        with self.assertRaises(ValueError):PF.speech_obligation(q,a,lambda n:n*10)
    def test_gesture_kernel_bounds_and_conflicting_targets(self):
        self.assertEqual(PF.envelope(0,0,60,120,12),0);self.assertEqual(PF.envelope(60,0,60,120,12),12);self.assertEqual(PF.envelope(120,0,60,120,12),0)
        g=dict(a=0,mid=60,b=120,deg=12)
        with self.assertRaises(ValueError):PF.pitch_at([g,g],30)
        class W:
            bodies={}
            def declare(self,*a):pass
        class B:
            id='actor';hz=240;head_gestures=[];gaze=[]
            def state(self,*a):pass
        for params,i in (({'nod_deg':80},[0,120]),({'nod_deg':10},[0,120]),({},[0,20])):
            with self.assertRaises(A.Refused):A.nod(B(),W(),dict(id='r',verb='nod',i=i,params=params))
if __name__=='__main__':unittest.main(verbosity=2)
