"""Data-only pre-art performance scope tests, no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from world import actor_performance as AP,actor_state as ACT
from f6_plan_world import data,compile
from f6_motion import numeric_skeleton,S
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='pre-art-scope-');h=Path(cls.tmp.name).resolve();p,s,d=data(0);m,_,_=S.solve_bundle(s,{'tall':numeric_skeleton(h,'tall')})
        who=p['characters'][0]['id'];a=m['samples'][0]['actors'][who]['joints']['head'];b=m['samples'][1]['actors'][who]['joints']['head'];d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
        w=compile(p,s,d,m,diagnostic=True);cls.story=p;cls.motion=m;cls.plan=w['actor_state_plan'];cls.track=ACT.compile_state(m,cls.plan)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_actor_scope(self):
        q=AP.scope(self.plan,self.motion,self.track,None,self.story)
        self.assertTrue(q);self.assertEqual({x['actor'] for x in q},{self.story['characters'][0]['id']});self.assertTrue(any(x['geometry_unknown'] for x in q))
        self.assertTrue(all(x['native_range'][0]<x['native_range'][1] for x in q))
    def test_missing_changed_scope(self):
        t=copy.deepcopy(self.track);t['tracks']=[]
        with self.assertRaises(ValueError):AP.scope(self.plan,self.motion,t,None,self.story)
        t=copy.deepcopy(self.track);t['tracks'][0]['samples'][15]['state']['intent']='fabricated different intent'
        with self.assertRaises(ValueError):AP.scope(self.plan,self.motion,t,None,self.story)
    def test_witness_coverage(self):
        f=dict(rule='WREC-ACT',entity='guard',verdict='PASS',units=[[0,721]],missing_units=[],evidence={'kind':'measured'})
        self.assertTrue(AP.ready_witness([f],'WREC-ACT','guard',[[0,721]]))
        for k,v in [('units',[[1,721]]),('missing_units',[[0,1]]),('evidence',{'kind':'declared'})]:
            x=dict(f,**{k:v});self.assertFalse(AP.ready_witness([x],'WREC-ACT','guard',[[0,721]]))
if __name__=='__main__':unittest.main(verbosity=2)
