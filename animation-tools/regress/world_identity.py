"""Actual numerical legacy world identity/causal target checks, no media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'world'),str(R)]
import gateset as GS
from manifest import Manifest
from qa import check

def scene(k):
    who,prop,place,material,size,state=(('clerk','ledger','station','wood',[.3,.12,.24],'closed'),('gardener','basket','courtyard','metal',[.4,.36,.28],'open'))[k]
    own='independent synthetic source identity fixture'
    d=dict(laws=dict(world=place,gravity=9.81,exceptions=[]),places=[dict(id=place,kind='floor',foot=[-5,-5,5,5],h=0,material='stone',source=own)],entities=[dict(id=who,kind='character',size=[.5,1.7,.4],material='flesh',source=own,path=[[0,-1,0],[2,-1,0]]),dict(id=prop,kind='object',size=size,material=material,source=own,pos=[1,size[1]/2,0],loose=False,state={'condition':'unchanged'})],forces=[],lights=[],events=[dict(t=.5,cause='explicit test source state change',effects=[dict(id=prop,set={'condition':state})])],shots=[dict(id='view',t0=0,t1=2,eye=[0,1.6,-4],look=[0,1,0],fov=55)])
    return d,who,prop,place,state

class Tests(unittest.TestCase):
    def actual(self,d):
        with tempfile.TemporaryDirectory() as q:
            root=Path(q).resolve();m=Manifest(root/'manifest.json','inert world identity');p=root/'world.json';p.write_text(json.dumps(d));m.register('world','world',p.name,draft=True)
            c=GS.Ctx(root,{},p,m=m,id='world')
            return GS.g_world(c)
    def test_two_unique_actor_worlds_and_event_targets(self):
        for k in (0,1):
            d,who,prop,place,state=scene(k);B,W=check(d)
            self.assertEqual(B,[]);self.assertEqual(set(W.ent),{who,prop});self.assertEqual(W.at(prop,0)['state']['condition'],'unchanged');self.assertEqual(W.at(prop,1)['state']['condition'],state)
            self.assertEqual([(r['rule'],r['verdict']) for r in self.actual(d)],[('WORLD','PASS')])
    def test_duplicate_and_unknown_event_target_fail_exact_identity(self):
        for k in (0,1):
            d,who,prop,place,state=scene(k)
            for fault in ('same-entity','place-alias','missing-event-target'):
                with self.subTest(k=k,fault=fault):
                    bad=copy.deepcopy(d)
                    if fault=='same-entity':bad['entities'].append(copy.deepcopy(bad['entities'][0]));actual=who
                    elif fault=='place-alias':bad['entities'][0]['id']=place;actual=place
                    else:bad['events'][0]['effects'][0]['id']='unregistered-target';actual='unregistered-target'
                    B,W=check(bad);self.assertIsNone(W);self.assertTrue(any(x['check']=='identity' and actual in x['thing'] for x in B),B)
                    F=self.actual(bad);self.assertTrue(any(r['rule']=='WORLD-identity' and r['verdict']=='FAIL' and actual in r['observed'] for r in F),F)
                    self.assertFalse(any(r['verdict']=='PASS' for r in F))
    def test_future_event_target_validated_without_executing_outside_clock(self):
        for k in (0,1):
            d,who,prop,place,state=scene(k);d['events'][0]['t']=3
            # A known future event remains valid, but is not executed or
            # retimed inside the observed two-second world.
            B,W=check(d);self.assertEqual(B,[]);self.assertEqual(W.at(prop,2)['state']['condition'],'unchanged');self.assertEqual(W.log,[])
            self.assertEqual([(r['rule'],r['verdict']) for r in self.actual(d)],[('WORLD','PASS')])
            for target in ('unregistered-target',place,None):
                with self.subTest(k=k,target=target):
                    bad=copy.deepcopy(d);bad['events'][0]['effects'][0]['id']=target
                    B,W=check(bad);self.assertIsNone(W);self.assertTrue(any(x['check']=='identity' and x['time']==3 and x['thing']==str(target) for x in B),B)
                    F=self.actual(bad);self.assertTrue(any(r['rule']=='WORLD-identity' and r['verdict']=='FAIL' for r in F),F)
if __name__=='__main__':unittest.main(verbosity=2)
