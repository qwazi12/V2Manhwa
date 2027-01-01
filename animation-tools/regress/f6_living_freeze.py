"""Actual source-native background idle gap and exact freeze fault controls."""
import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT)]
import f6_continuity_channels as BASE
from world import actor_state as ACT,continuity_directives as CD,plan_world as PW
from motion import living_continuity as LC,stage as ST
from f6_motion import S
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        BASE.Tests.setUpClass();cls.C=BASE.Tests
        cls.p,cls.s,cls.m=cls.C.p,cls.C.s,cls.C.m;cls.clock=cls.C.clock
    @classmethod
    def tearDownClass(cls):BASE.Tests.tearDownClass()
    def compile(self,stage,motion):
        b=self.C.B.copy();b[1]=PW.canon(stage);b[2]=PW.canon(motion)
        u=copy.deepcopy(self.C.u);u['stage_sha256']=CD.digest(b[1]);b[4]=PW.canon(u)
        return CD.compile(*b,{k:CD.digest(v) for k,v in zip(('plan','stage','motion','ledger','author'),b)},diagnostic=True)
    @staticmethod
    def longest(m,actor):
        poses=[tuple(round(v,6) for j in r['actors'][actor]['joints'].values() for v in j) for r in m['samples']]
        run=best=1
        for a,b in zip(poses,poses[1:]):
            run=run+1 if a==b else 1;best=max(best,run)
        return best
    def test_source_actor_nod_then_off_camera_has_distinct_native_living_idle(self):
        p=next(q for q in self.s['people'] if q['id']=='clerk')
        self.assertTrue(LC.valid(p,self.s,self.clock.terminal_i))
        self.assertEqual(p['source_living']['authority'],'SOURCE_PLAN_CONTINUITY_DIAGNOSTIC_ONLY')
        self.assertTrue(any(e['verb']=='nod' for r in p['source_living']['spans'] for e in r['evidence']))
        self.assertLess((self.longest(self.m,'clerk')-1)/float(self.clock.hz),ACT.FROZEN_SECONDS)
        self.assertNotEqual(self.m['samples'][-1]['actors']['clerk']['joints'],self.m['samples'][-2]['actors']['clerk']['joints'])
        self.assertTrue(any(x['field']=='people.clerk.living_continuity_basis' for x in self.m['declared']))
        z=self.compile(self.s,self.m)
        self.assertFalse(any(r['verdict']=='FAIL' for r in z['world']['tracks']['actor_findings']));self.assertFalse(z['production_eligible'])
    def test_omitted_source_living_scope_actual_551_tick_freeze_blocks(self):
        stage=copy.deepcopy(self.s);p=next(q for q in stage['people'] if q['id']=='clerk');p.pop('source_living')
        m,c,why=S.solve_bundle(stage,self.C.paths,width=160,height=120)
        self.assertIsNotNone(m,why);self.assertGreaterEqual(self.longest(m,'clerk'),551)
        z=self.compile(stage,m)
        bad=[r for r in z['world']['tracks']['actor_findings'] if r['rule']=='ACT-02' and r['entity']=='clerk' and r['verdict']=='FAIL']
        self.assertTrue(any('consecutive near-static' in r['observed'] for r in bad),bad)
    def test_near_static_jitter_and_intentional_claim_do_not_bypass_native_freeze(self):
        m=copy.deepcopy(self.m);i=m['samples_n']-551;actor='clerk';first=copy.deepcopy(m['samples'][i]['actors'][actor])
        for k in range(i,m['samples_n']):
            row=copy.deepcopy(first);jitter=(1 if k%2 else -1)*.00005
            for v in row['joints'].values():v[0]+=jitter
            m['samples'][k]['actors'][actor]=row
        # Test this exact gate independently of other (also legitimate)
        # rejections: corrupting the target geometry may additionally invalidate
        # another actor's measured gaze composition.
        P=self.compile(self.s,self.m)['world']['actor_state_plan']
        T=ACT.compile_state(m,P);findings=ACT.check(m,P,T)
        bad=[r for r in findings if r['rule']=='ACT-02' and r['entity']==actor and r['verdict']=='FAIL']
        self.assertTrue(any('consecutive near-static' in r['observed'] for r in bad),bad)
    def test_foreign_or_stale_physiology_binding_refused(self):
        stage=copy.deepcopy(self.s);p=next(q for q in stage['people'] if q['id']=='clerk')
        p['source_living']['plan_sha256']='0'*64
        self.assertTrue(any('malformed source living' in r for r in ST.problems(stage)))
        stage=copy.deepcopy(self.s);p=next(q for q in stage['people'] if q['id']=='clerk')
        p['source_living']['spans'][0]['evidence'][0]['id']=next(q['id'] for q in stage['requests'] if q['actor']=='cook')
        self.assertTrue(any('malformed source living' in r for r in ST.problems(stage)))
if __name__=='__main__':unittest.main(verbosity=2)
