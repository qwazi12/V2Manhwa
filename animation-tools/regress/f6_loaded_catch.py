"""Numerical person-to-person grip/catch/load transfer proof, no production media."""
import copy,tempfile,unittest
from pathlib import Path
import numpy as np
import f6_motion as F
from f6_hard_actions import request
from motion3_clock import MotionClock

def scene(full=False):
    _,_,s=F.fixture(0);s['people'][0].update(id='helper',at=[0,-3 if full else 0]);s['people'].append(dict(s['people'][0],id='receiver',at=[0,.6],facing=90));s['things']=[]
    end,shift=(2880,1320) if full else (1440,0)
    s['samples_n']=end+1;s['shots']=[dict(s['shots'][0],i=[0,end],subject=['helper','receiver'],size='wide' if full else s['shots'][0]['size'],axis=None,move='static' if full else s['shots'][0]['move'])]
    t=dict(person='receiver',part='Lforearm',patch='Lwrist_ring_front')
    def rq(name,actor,verb,a,b,part=None,target=None,phases=None,params=None):
        ph={k:[v[0]+shift,v[1]+shift] for k,v in phases.items()} if phases else None
        return request(name,actor,verb,a+shift,b+shift,part,target,ph,params)
    s['requests']=[
      rq('offer-arm','receiver','reach',0,end-shift,'L',dict(point=[.074,-.377,.35]),dict(extend=[0,240],hover=[240,end-shift]),dict(point_space='shoulder')),
      rq('reach','helper','reach',240,408,'L',t),
      rq('grip','helper','grab',408,600,'L',t),
      rq('slip','receiver','slip',490,700,'R',None,dict(unweight=[490,542],slide=[542,632],lost=[632,700]),dict(distance=.06,direction=90)),
      rq('support','helper','support',544,800,'L',dict(person='receiver'),dict(take_load=[544,650],hold=[650,800]),dict(lower_m=.02,lean_deg=5.) if full else None),
      rq('pull','helper','pull',800,1080,'L',dict(person='receiver'),dict(load=[800,850],draw=[850,1000],settle=[1000,1080])),
      rq('release','helper','release',1100,1420 if full else 1320,'L',t)]
    if full:
        s['requests'][:0]=[request('run','helper','run',0,720,'R',dict(distance=3.)),request('brake','helper','stop',720,960),request('brace','helper','brace',1080,1320,'R',None,None,dict(step_m=.02,lower_m=.005,lean_deg=.5))]
    return s

class Tests(unittest.TestCase):
    def test_real_loaded_grip_native(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rigs={'tall':F.numeric_skeleton(p,'tall')}
            s=scene();m,c,r=F.S.solve_bundle(s,rigs);self.assertTrue(m,r);self.assertFalse(r)
            self.assertEqual(m['solver']['independent_native_checks']['failed'],0)
            contact=next(q for q in m['contacts'] if q['mode']=='grip');load=m['solver']['loads'][contact['id']]
            self.assertTrue(load['feasible']);self.assertTrue(load['diagnostic_only']);self.assertGreater(load['newtons'],1.)
            self.assertAlmostEqual(contact['load']['claim'],load['newtons'],delta=.01)
            trace=load['trace'];a,b=contact['i']['hold'];self.assertEqual([q['i'] for q in trace],list(range(a,b+1)))
            self.assertTrue(all(np.linalg.norm(np.array(q['on_held_N'])+np.array(q['on_holder_N']))<1e-9 for q in trace))
            self.assertGreater(load['fixed_support_ticks'],0);self.assertTrue(load['unresolved_slide_ticks'])
            self.assertEqual(load['fixed_support_ticks']+len(load['unresolved_slide_ticks']),len(trace))
            self.assertTrue(all(q['wrench'].startswith('NEEDS REVIEW') for q in trace if q['i'] in load['unresolved_slide_ticks']))
            self.assertEqual(trace[load['sample']-a]['wrench'],'PROVISIONAL_FEASIBLE')
            q=MotionClock.from_motion(m)
            for fps in (24,48,60):
                self.assertEqual(len(list(q.full_export(fps))),fps*6)
                self.assertEqual(len(c['samples'][s['shots'][0]['id']]),1440)
            pth=p/'motion.json';pth.write_text(F.S.text(m));findings=F.grasp.check(pth)
            self.assertTrue({'GRP-04','GRP-05','GRP-07','GRP-08'}<={q['rule'] for q in findings if q['verdict']=='PASS'})
            self.assertFalse([q for q in findings if q['verdict']=='FAIL'])
    def test_integrated_run_brake_brace_catch_and_loaded_release(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rigs={'tall':F.numeric_skeleton(p,'tall')};s=scene(True);m,c,r=F.S.solve_bundle(s,rigs);self.assertTrue(m,r);self.assertFalse(r)
            self.assertEqual(m['solver']['independent_native_checks']['failed'],0)
            self.assertGreaterEqual(len(m['solver']['airborne_run_witness']['helper']),5)
            self.assertTrue({'run','stop','brace','reach','grab','support','pull','release'}<={q['action'] for q in m['state']['helper']})
            self.assertTrue({'slip','held','pulled'}<={q['action'] for q in m['state']['receiver']})
            grip=next(q for q in m['contacts'] if q['mode']=='grip');load=m['solver']['loads'][grip['id']]
            self.assertGreater(load['newtons'],1);self.assertTrue(load['feasible']);self.assertTrue(load['unresolved_slide_ticks'])
            q=MotionClock.from_motion(m)
            for fps in (24,48,60):
                self.assertEqual(len(list(q.full_export(fps))),fps*12)
                self.assertEqual(len(c['samples'][s['shots'][0]['id']]),2880)
            pth=p/'motion.json';pth.write_text(F.S.text(m));findings=F.grasp.check(pth)
            self.assertTrue({'GRP-04','GRP-05','GRP-07','GRP-08'}<={q['rule'] for q in findings if q['verdict']=='PASS'})
    def test_unsupported_load_lifecycle_refuses(self):
        with tempfile.TemporaryDirectory() as d:
            rigs={'tall':F.numeric_skeleton(Path(d),'tall')}
            for kind in ('unheld','early-release','missing-friction','vertical-fall'):
                s=scene()
                if kind=='unheld':s['requests']=[r for r in s['requests'] if r['verb']!='grab']
                elif kind=='early-release':
                    r=s['requests'][-1];r['i']=[700,790]
                elif kind=='missing-friction':s['surfaces'][0]['friction']={'value':None,'source':''}
                else:
                    r=next(r for r in s['requests'] if r['verb']=='slip');r['verb']='fall';r['phases']=None;r['params']={}
                m,r=F.S.solve(s,rigs);self.assertIsNone(m,kind);self.assertTrue(r)

if __name__=='__main__':unittest.main(verbosity=2)
