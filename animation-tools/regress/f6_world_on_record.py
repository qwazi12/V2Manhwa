"""Real Manifest and normal gate path on invented state/air fixtures; no media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import state_gate as G,actor_state as ACT,motion3_air as AIR
from f6_actor_state import fixture as actor_fixture
from f6_air import fixture as air_fixture
from manifest import Manifest
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.d=Path(self.tmp.name);self.m=Manifest(self.d/'manifest.json',project='world-test')
    def tearDown(self):self.tmp.cleanup()
    def reg(self,i,k,o,parents=(),draft=False):
        p=self.d/(i+'.json');p.write_text(json.dumps(o,allow_nan=False));self.m.register(i,k,p.name,parents=parents,draft=draft);return p
    def run_gate(self,kind,fn):
        old=GS.ROUTES.get(kind);op=PL.POLICY['gates'].get(kind)
        try:
            GS.ROUTES[kind]={'world':(fn,['world/state_gate.py','world/actor_state.py','world/motion3_air.py','grey3d/motion3_clock.py'])};PL.POLICY['gates'][kind]={'world':G.RULES,'visual':'not-built'}
            g=GS.run_gates(self.m,'tracks',PL.POLICY,GS.Ctx(self.d,{},self.d/'tracks.json',m=self.m,id='tracks'))
            return g,self.m.verdict('tracks','world',G.RULES)
        finally:
            if old is None:GS.ROUTES.pop(kind,None)
            else:GS.ROUTES[kind]=old
            if op is None:PL.POLICY['gates'].pop(kind,None)
            else:PL.POLICY['gates'][kind]=op
    def actor(self,modify=None):
        M,P=actor_fixture(hz=120,sec=4)
        stage=dict(format='stage-1',people=[{'id':x['id']} for x in P['cast']],things=[{'id':x['id']} for x in P['props']],objects=[{'id':x} for x in P['world_object_ids']],shots=[dict(id='S1',i=[0,P['cuts'][1]]),dict(id='S2',i=[P['cuts'][1],M['samples_n']-1])])
        story=dict(format='plan-2',characters=copy.deepcopy(stage['people']),props=copy.deepcopy(stage['things']))
        o=ACT.compile_state(M,P);parents=['story','stage','motion','state']
        if modify:modify(M,P,stage,story,o,parents)
        self.reg('story','story-plan',story);self.reg('stage','motion-stage',stage,['story']);self.reg('motion','motion',M,['stage']);self.reg('state','actor-state-plan',P,['story','stage']);self.reg('tracks',G.ACT_KIND,o,parents,True)
        return self.run_gate(G.ACT_KIND,G.actors)
    def air(self,modify=None):
        M,P=air_fixture(sec=1);stage=dict(format='stage-1')
        E=[{k:x[k] for k in ('id','mode','kind','anchor') if k in x}|{'source':'invented independent design ledger'} for x in P['entities']]
        roster=dict(format='air-roster-1',entities=E)
        o=AIR.simulate(M,P);parents=['stage','motion','roster','spec']
        if modify:modify(M,P,roster,o,parents)
        self.reg('stage','motion-stage',stage);self.reg('motion','motion',M,['stage']);self.reg('roster','air-roster',roster,['stage']);self.reg('spec','air-spec',P,['roster']);self.reg('tracks',G.AIR_KIND,o,parents,True)
        return self.run_gate(G.AIR_KIND,G.air)
    def test_actor_control(self):
        g,v=self.actor();self.assertEqual(v['verdict'],'NEEDS REVIEW',v);self.assertTrue(any(f['rule']=='WREC-ACT' and f['verdict']=='PASS' and f['entity']=='back' for f in v['evidence']));self.assertIn('NOT RUN',g['visual'])
    def test_other_cast(self):
        _,v=self.actor(lambda M,P,st,S,o,pp:S['characters'].pop());self.assertEqual(v['verdict'],'FAIL');self.assertIn('cast differs',v['evidence'][0]['observed'])
    def test_missing_plan_parent(self):
        _,v=self.actor(lambda M,P,st,S,o,pp:pp.remove('story'));self.assertEqual(v['verdict'],'FAIL');self.assertIn('exact one direct story-plan',v['evidence'][0]['observed'])
    def test_stale_actor_track(self):
        _,v=self.actor(lambda M,P,st,S,o,pp:o['tracks'][0]['samples'].pop());self.assertEqual(v['verdict'],'FAIL');self.assertTrue(any(f['rule']=='ACT-00' for f in v['evidence']))
    def test_air_control(self):
        g,v=self.air();self.assertEqual(v['verdict'],'NEEDS REVIEW',v);self.assertTrue(any(f['rule']=='WREC-AIR' and f['verdict']=='PASS' for f in v['evidence']));self.assertIn('NOT RUN',g['visual'])
    def test_air_missing_from_spec(self):
        _,v=self.air(lambda M,P,R,o,pp:P['entities'].pop());self.assertEqual(v['verdict'],'FAIL');self.assertIn('independent roster',v['evidence'][0]['observed'])
    def test_air_wrong_anchor(self):
        _,v=self.air(lambda M,P,R,o,pp:R['entities'][0].update(anchor={'actor':'hero','joint':'chest'}));self.assertEqual(v['verdict'],'FAIL');self.assertIn('anchor differs',v['evidence'][0]['observed'])
    def test_air_forged_track(self):
        _,v=self.air(lambda M,P,R,o,pp:o['tracks'][0]['samples'][1]['points_m'][0].__setitem__(0,.6));self.assertEqual(v['verdict'],'FAIL');self.assertTrue(any(f['rule']=='AIR3-05' for f in v['evidence']))
if __name__=='__main__':unittest.main(verbosity=2)
