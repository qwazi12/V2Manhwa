"""Measured source look + nod compatibility, data-only actual native solver."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT)]
from f5_generality import contract
from f6_motion import numeric_skeleton,S,ST
from f6_continuity_directives import CASES
from motion import layout as L
from plan import planner,story,continuity_obligations as CO
from world import continuity_channels as C,continuity_directives as CD,plan_world as PW
from grey3d.motion3_clock import MotionClock
import math
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();base=Path(cls.tmp.name).resolve()
        case=copy.deepcopy(CASES[1]);case['text']=case['text'].replace('The cook waits.','The cook nods. The cook waits.')
        cls.paths={k:numeric_skeleton(base,k) for k in ('tall','small')}
        p=planner.make(story.text_source(case['text']),delivery_rates=(24,48,60))
        raw,ct,ss=contract(p,case,cls.paths);s=ST.from_plan(json.loads(raw),L.generate(raw,json.loads(PW.canon(ct)),ss)['layout'])
        m,c,why=S.solve_bundle(s,cls.paths,width=160,height=120);assert m is not None,why
        cls.p,cls.s,cls.m=p,s,m;cls.clock=MotionClock.from_motion(m)
        cls.actions=[a for a in p['actions'] if a['actor']=='cook' and a['verb'] in ('look','nod')]
        l=CO.derive(p);B=[PW.canon(x) for x in (p,s,m,l)]
        u=dict(format=CD.FORMAT,plan_sha256=CD.digest(B[0]),stage_sha256=CD.digest(B[1]),ledger_sha256=CD.digest(B[3]),actors={},props={},air=None)
        for who,(_,x,z,yaw) in case['actors'].items():
            point=[x+5*math.sin(math.radians(yaw)),1.45,z+5*math.cos(math.radians(yaw))]
            u['actors'][who]=[dict(i=[0,m['samples_n']-1],condition='healthy',breathing=True,source='independent numeric world control',
                fallback_attention=dict(kind='point',point_m=point),idle_intent='stands quietly',still_reason='individual native breath')]
        for who in case['props']:u['props'][who]=dict(source='independent finite test fixture',max_speed_mps=2.,attachments=[])
        cls.B=B+[PW.canon(u)];cls.u=u
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def compile(self,b=None):
        b=b or self.B
        return CD.compile(*b,{k:CD.digest(v) for k,v in zip(('plan','stage','motion','ledger','author'),b)},diagnostic=True)
    def test_exact_compatible_source_channels_actual_native(self):
        z=C.compatible(self.actions,self.s,self.m,clock=self.clock)
        self.assertIsNotNone(z)
        self.assertEqual({x['action'] for x in z['channels']},{a['id'] for a in self.actions})
        self.assertLess(z['measurement']['max_native_angle_error_deg'],C.ANGLE_ERROR_DEG)
        d=self.compile();self.assertFalse(d['holds']);self.assertIsNotNone(d['world']['actor_state_plan'])
        self.assertFalse(d['production_eligible']);self.assertEqual(d['world']['status'],'BLOCKED')
        rows=[r for r in d['actor_provenance']['cook'] if 'source_channels' in r]
        self.assertTrue(rows);self.assertEqual({q['action'] for q in rows[0]['source_channels']},{a['id'] for a in self.actions})
        self.assertTrue(all(r['native_composition']['authority']=='NATIVE_HEAD_PROXY_NOT_EYE_OR_ART_PROOF' for r in rows))
    def test_conflicting_or_unmeasured_channels_remain_held(self):
        a=copy.deepcopy(self.actions)
        a[1]['verb']='look';a[1]['target']='clerk'
        self.assertIsNone(C.compatible(a,self.s,self.m,clock=self.clock)) # two direction channels are not this compatible pair
        a=copy.deepcopy(self.actions);a[1]['verb']='nod';a[0]['verb']='nod'
        self.assertIsNone(C.compatible(a,self.s,self.m,clock=self.clock)) # two gestures cannot be blindly added
        a=copy.deepcopy(self.actions);a[0]['target']='cup'
        self.assertIsNone(C.compatible(a,self.s,self.m,clock=self.clock))
        M=copy.deepcopy(self.m);z=C.compatible(self.actions,self.s,M,clock=self.clock);i=sum(z['measurement']['i'])//2
        M['samples'][i]['actors']['cook']['local']['neck']=[1.,0.,0.,0.]
        self.assertIsNone(C.compatible(self.actions,self.s,M,clock=self.clock))
        b=self.B.copy();b[2]=PW.canon(M);out=self.compile(b)
        self.assertTrue(any('overlapping source actions' in r['why'] for r in out['holds']))
        self.assertIsNone(out['world']['actor_state_plan'])
        u=copy.deepcopy(self.u);u['actors']['cook'][0]['action_choice']=self.actions[1]['id']
        b[-1]=PW.canon(u);out=self.compile(b)
        self.assertTrue(any('lack compatible native channel proof' in r['why'] for r in out['holds']))
        self.assertIsNone(out['world']['actor_state_plan'])
    def test_actual_native_solver_refuses_planted_same_channel_overlap(self):
        stage=copy.deepcopy(self.s)
        look=next(q for q in stage['requests'] if q['id']==self.actions[0]['id'])
        # Test-only native fault: change the directed look into a second nod
        # in exactly the same window. Do not claim changed source provenance.
        look['verb']='nod';look['target']=None;look['params']={};look['phases']={}
        m,c,why=S.solve_bundle(stage,self.paths,width=160,height=120)
        self.assertIsNone(m);self.assertIn('overlapping head gestures',str(why))
    def test_conflicting_authored_priority_does_not_override_measured_composition(self):
        u=copy.deepcopy(self.u);u['actors']['cook'][0]['action_choice']=self.actions[0]['id']
        b=self.B.copy();b[-1]=PW.canon(u);out=self.compile(b)
        self.assertTrue(any('contradicts independently measured' in r['why'] for r in out['holds']))
        self.assertIsNone(out['world']['actor_state_plan'])
if __name__=='__main__':unittest.main(verbosity=2)
