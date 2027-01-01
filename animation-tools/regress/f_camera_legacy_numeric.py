"""Legacy camera checker: two unrelated data-only baked geometry fixtures.

These are checks on projected points, declared setup fields, clock and camera
path, not evidence of occlusion, artistic pacing or production image quality.
No diagram/report generation, media, or renderer.
"""
import copy, math, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'grey3d'))
import camera_gate as C

class Tests(unittest.TestCase):
    def case(self,k,intervals=((0,1),)):
        actor='librarian' if not k else 'gardener'
        scene='library' if not k else 'garden'
        x,z,h=(0.,0.,1.7) if not k else (3.,5.,1.9)
        eye=[x,1.5,z-6.];look=[x,1.5,z]
        shots=[];frames=[]
        for n,(a,b) in enumerate(intervals):
            shots.append(dict(id=f'{scene}-{n}',t=[a,b],focus=actor,part='head',contact=[(actor,'wrist')],size='full',angle='eye',move='static',beat='approach book' if not k else 'inspect seedling',feel='focused',why='show action',compose='subject centered',light='ambient',cam=[eye,look,50,0]))
        for i in range(math.ceil((intervals[-1][1]-intervals[0][0])*24)):
            frames.append(dict(eye=eye[:],look=look[:],fov=50,roll=0,J={actor:{'head':[x,1.5,z],'wrist':[x+.25,1.2,z]}},diag={actor:{'seen':1.}}))
        return shots,dict(fps=24,h={actor:h},frames=frames),[x+1,1.5,z+1],actor
    def rows(self,s,b,g):
        return C.run(s,C.Baked(b,s),g)[0]
    def assert_rule(self,tag,mutate,intervals=((0,1),)):
        for k in (0,1):
            with self.subTest(project=k,rule=tag):
                s,b,g,a=self.case(k,intervals)
                self.assertFalse(any(r[2]==tag for r in self.rows(s,b,g)))
                ss,bb=copy.deepcopy(s),copy.deepcopy(b);mutate(ss,bb,a)
                self.assertTrue(any(r[1]=='FAIL' and r[2]==tag for r in self.rows(ss,bb,g)),self.rows(ss,bb,g))
    def test_plan(self):
        for field in ('beat','feel','why','compose','light'):
            self.assert_rule('plan',lambda s,b,a:s[0].pop(field))
    def test_time(self):
        self.assert_rule('time',lambda s,b,a:s[0]['t'].__setitem__(1,.75),((0,1),(1,2)))
        self.assert_rule('time',lambda s,b,a:s[1]['t'].__setitem__(0,.75),((0,1),(1,2)))
    def test_move(self):
        def drift(s,b,a):
            for i,f in enumerate(b['frames']):
                f['eye'][0]+=i*.025;f['look'][0]+=i*.025
        self.assert_rule('move',drift)
    def test_size(self):
        # Actually move the camera further away, not only edit shot label.
        self.assert_rule('size',lambda s,b,a:[f['eye'].__setitem__(2,f['eye'][2]-20) for f in b['frames']])
    def test_angle(self):
        self.assert_rule('angle',lambda s,b,a:[f['eye'].__setitem__(1,5) for f in b['frames']])
    def test_headroom(self):
        self.assert_rule('headroom',lambda s,b,a:b['frames'][-1]['J'][a]['head'].__setitem__(1,5))
    def test_contact(self):
        self.assert_rule('contact',lambda s,b,a:[f['J'][a]['wrist'].__setitem__(0,100) for f in b['frames']])
    def test_pacing(self):
        self.assert_rule('pacing',lambda s,b,a:(s[0]['t'].__setitem__(1,5),b['frames'].extend(copy.deepcopy(b['frames'])*4)))
        # Long uniform setup run across individually short shots.
        for k in (0,1):
            s,b,g,a=self.case(k,((0,1.5),(1.5,3),(3,4.5)))
            self.assertTrue(any(r[2]=='pacing' and 'without a change' in r[3] for r in self.rows(s,b,g)))
            s[1]['size']='medium'
            for f in b['frames'][36:72]:f['eye'][2]=f['look'][2]-2.5
            self.assertFalse(any(r[2]=='size' for r in self.rows(s,b,g)))
            self.assertFalse(any(r[2]=='pacing' for r in self.rows(s,b,g)))
    def test_repeat(self):
        for k in (0,1):
            s,b,g,a=self.case(k,((0,1),(1,2),(2,3)))
            self.assertTrue(any(r[2]=='repeat' and r[1]=='FAIL' for r in self.rows(s,b,g)))
            s[1]['size']='medium'
            for f in b['frames'][24:48]:f['eye'][2]=f['look'][2]-2.5
            self.assertFalse(any(r[2]=='size' for r in self.rows(s,b,g)))
            self.assertFalse(any(r[2]=='repeat' for r in self.rows(s,b,g)))
    def test_jump_cut(self):
        # Same subject with almost exact view at cut vs very different actual
        # optical direction; not a general artistic edit-quality judgment.
        for k in (0,1):
            s,b,g,a=self.case(k,((0,1),(1,2)))
            self.assertTrue(any(r[2]=='jump cut' and r[1]=='FAIL' for r in self.rows(s,b,g)))
            for f in b['frames'][24:]:
                x,z=f['look'][0],f['look'][2];f['eye']=[x-6,1.5,z]
            self.assertFalse(any(r[2]=='jump cut' for r in self.rows(s,b,g)))

if __name__=='__main__':unittest.main(verbosity=2)
