"""Native hard-action diagnostic controls, not a finished catch or production.
Two unrelated hand-supplied metric action plans (fictional numeric bodies).
The hard person-to-person grip found by investigation must refuse its real
independent collision failures. No render, no external provider.
"""
import copy,tempfile,unittest
from pathlib import Path
import f6_motion as F
from motion3_clock import MotionClock
import numpy as np

def request(name,actor,verb,a,b,part=None,target=None,phases=None,params=None):
    return dict(id=name,actor=actor,verb=verb,i=[a,b],part=part,target=target,phases=phases,params=params)
def movement(k):
    _,_,s=F.fixture(k);s=copy.deepcopy(s);who=s['people'][0]['id'];s['things']=[];s['samples_n']=1441
    sh=dict(s['shots'][0],i=[0,1440],subject=[who],size='full',angle='eye',move='static',axis=None)
    s['shots']=[sh];D=.4 if k==0 else .25
    s['requests']=[request('walk',who,'walk',0,720,'R',dict(distance=D)),request('brake',who,'stop',720,960),
        request('brace',who,'brace',960,1200,'R'),request('reach',who,'reach',1200,1440,'R',dict(point=[-.25 if k==0 else -.16,1.35 if k==0 else .77,D+.25 if k==0 else D+.13]))]
    return s
def contact():
    _,_,s=F.fixture(0);s['samples_n']=721;who=s['people'][0]['id']
    s['people'][0]['posture']='crouching';s['people'].append(dict(s['people'][0],id='receiver',skeleton='tall',at=[.35,.3],facing=180,posture='standing'));s['shots'][0]['subject']=[who,'receiver'];t=dict(person='receiver',part='Lforearm',patch='Lforearm_inner')
    s['requests']=[request('reach',who,'reach',0,168,'L',t),request('grip',who,'grab',168,360,'L',t),request('release',who,'release',480,660,'L',t),request('wait','receiver','idle',0,720)]
    return s
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.rigs={n:F.numeric_skeleton(c.root,n) for n in ('tall','small')}
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_two_metric_walk_brake_brace_reach_controls(self):
        for k in (0,1):
            s=movement(k);m,c,r=F.S.solve_bundle(s,self.rigs);self.assertTrue(m,r);self.assertFalse(r)
            p=self.root/f'm{k}.json';p.write_text(F.S.text(m))
            for g in (F.temporal,F.support,F.grasp):
                self.assertFalse([x for x in g.check(p) if x['verdict']=='FAIL'],g.__name__)
            q=MotionClock.from_motion(m);self.assertEqual(q.samples_n,1441)
            for fps in (24,48,60):
                self.assertEqual(len(list(q.full_export(fps))),6*fps)
                self.assertEqual(len(c['samples'][s['shots'][0]['id']]),1440)
            states=[v['action'] for v in next(iter(m['state'].values()))]
            self.assertTrue({'walk','stop','brace','reach'}<=set(states))
    def test_real_colliding_grip_refused(self):
        m,c,r=F.S.solve_bundle(contact(),self.rigs);self.assertIsNone(m);self.assertIsNone(c)
        self.assertTrue(r)
        if 'findings' in r[0]:
            self.assertTrue({'GRP-05','GRP-08','GRP-10'}&{f['rule'] for f in r[0]['findings']})
        else:
            self.assertTrue(any(t in r[0]['why'] for t in ('wrist','arm','reach','route','continuity','continuous','hand','leg','joint')),r)
    def test_bad_phase_bad_run_bad_support(self):
        for kind in ('phase','run','support','slip','brace'):
            s=movement(0);w=s['people'][0]['id']
            if kind=='phase':s['requests'][2]['phases']={'set':[960,1080]}
            elif kind=='run':s['requests'][0]['verb']='run'
            elif kind=='support':s['requests']=[request('no-grip',w,'support',0,480,target=dict(person=w))]
            elif kind=='slip':s['requests']=[request('no-friction',w,'slip',0,480,'R',params=dict(distance=.05))];s['surfaces'][0]['friction']={'value':None,'source':''}
            else:s['requests'][2]['params']={'step_m':5.}
            m,r=F.S.solve(s,self.rigs);self.assertIsNone(m,kind);self.assertTrue(r,kind)

if __name__=='__main__':unittest.main(verbosity=2)
