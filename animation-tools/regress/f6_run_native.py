"""Actual solve -> native strict F3 -> camera numerical controls, no media."""
import copy,tempfile,unittest
from pathlib import Path
import numpy as np
import f6_motion as F
from f6_hard_actions import request
from motion3_clock import MotionClock

def scene(k):
    _,_,s=F.fixture(k);s=copy.deepcopy(s);w=s['people'][0]['id'];s['things']=[]
    s['people'][0]['skeleton']='tall'
    if k:s['people'][0].update(at=[-1.,1.],facing=90)
    terminal=1440 if k else 1560;s['samples_n']=terminal+1
    s['shots']=[dict(s['shots'][0],i=[0,terminal],subject=[w],size='full',angle='eye',move='static',axis=None)]
    s['requests']=[request('run',w,'run',0,720,'R',dict(distance=3.)),request('brake',w,'stop',720,960)]
    if not k:s['requests'] += [request('brace',w,'brace',1080,1320,'R'),request('reach',w,'reach',1320,1560,'R',dict(point=[-.25,1.35,3.25]))]
    return s
class Tests(unittest.TestCase):
    def test_native_two_scenes_with_true_airborne_witnesses(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rigs={'tall':F.numeric_skeleton(p,'tall')}
            for k in (0,1):
                s=scene(k);w=s['people'][0]['id'];m,c,r=F.S.solve_bundle(s,rigs);self.assertTrue(m,r);self.assertFalse(r)
                self.assertEqual(m['solver']['independent_native_checks']['failed'],0)
                witness=m['solver']['airborne_run_witness'][w];self.assertGreaterEqual(len(witness),5)
                self.assertTrue(all(b-a>=10 and abs(q['vertical_mps2']+9.81)<.5 and q['side_mps2']<.5 for q in witness for a,b in [q['measured']]))
                self.assertTrue(all(x['load']['claim']<=3.5+1e-3 for x in m['contacts'] if x['load']['claim'] is not None and x['load']['unit']=='BW'))
                clock=MotionClock.from_motion(m)
                for fps in (24,48,60):
                    self.assertEqual(len(list(clock.full_export(fps))),s['shots'][0]['i'][1]*fps//240)
                    self.assertEqual(len(c['samples'][s['shots'][0]['id']]),clock.terminal_i)
                first=m['samples'][0]['actors'][w]['root']['p'];stop=m['samples'][960]['actors'][w]['root']['p']
                self.assertAlmostEqual(stop[0 if k else 2]-first[0 if k else 2],3.,delta=.12)
                self.assertEqual(m['solver']['measures'][w]['travel']['flights'],len(witness))
                if not k:self.assertTrue({'run','stop','brace','reach'}<={v['action'] for v in m['state'][w]})
                # Independent actual output contact check with no use of solver summary.
                pth=p/'motion.json';pth.write_text(F.S.text(m));M=F.temporal.Motion(pth);K=F.support.Contacts(M);U=F.support.Units(M,K);under,known=U.under((w,));air=known&~np.array([bool(x) for x in under])
                self.assertTrue(all(air[q['measured'][0]:q['measured'][1]+1].all() for q in witness))
    def test_refuse_nominal_and_missing_friction_and_short_stop(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rigs={'tall':F.numeric_skeleton(p,'tall')}
            for kind in ('no-flight','edge','short-stop'):
                s=scene(0)
                if kind=='no-flight':s['requests'][0]['target']['distance']=.3
                elif kind=='edge':s['people'][0]['at']=[0.,5.8]
                else:s['requests'][1]['i'][1]=740
                m,r=F.S.solve(s,rigs);self.assertIsNone(m,kind);self.assertTrue(r)
if __name__=='__main__':unittest.main(verbosity=2)
