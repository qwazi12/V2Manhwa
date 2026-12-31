"""Two distinct hypothetical body morphologies under dynamically scaled gait.
Actual strict native physical checker, no image or video."""
import tempfile,unittest
from pathlib import Path
import f6_motion as F
from f6_hard_actions import request
from motion3_clock import MotionClock

class Tests(unittest.TestCase):
    def test_two_body_sizes_and_proportions(self):
        variants=(
            (dict(F.F.BODIES['tall'],height=1.62,shoulders=.119,hips=.053,bulk=.95),2.7,683,912,1440),
            (dict(F.F.BODIES['tall'],height=1.95,shoulders=.125,hips=.054,bulk=1.02),3.25,749,1000,1560))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for k,(body,D,run,stop,end) in enumerate(variants):
                name=f'body-{k}';sheet=dict(character=name,id=f'fixture-{name}',version=1,fixture=True,height=body['height'],offsets=F.F.offsets(body),widths=F.F.widths(body))
                rig=F.SK.build(sheet,'0'*64);rig['mass_kg']=70*(body['height']/1.8)**3;path=root/f'{name}.json';F.SK.save(rig,path)
                _,_,s=F.fixture(k);s['things']=[];w=s['people'][0]['id'];s['people'][0].update(skeleton=name,at=[-1.,1.],facing=90)
                s['samples_n']=end+1;s['shots']=[dict(s['shots'][0],i=[0,end],subject=[w],size='full',angle='eye',move='static',axis=None)]
                s['requests']=[request('run',w,'run',0,run,'R',dict(distance=D)),request('brake',w,'stop',run,stop)]
                m,c,r=F.S.solve_bundle(s,{name:str(path)});self.assertTrue(m,r);self.assertFalse(r)
                self.assertEqual(m['solver']['independent_native_checks']['failed'],0);witness=m['solver']['airborne_run_witness'][w];self.assertGreaterEqual(len(witness),5)
                self.assertTrue(all(abs(q['vertical_mps2']+9.81)<.5 and q['side_mps2']<.5 for q in witness))
                clock=MotionClock.from_motion(m)
                for fps in (24,48,60):self.assertEqual(len(list(clock.full_export(fps))),end*fps//240)
                self.assertEqual(len(c['samples'][s['shots'][0]['id']]),end)
if __name__=='__main__':unittest.main(verbosity=2)
