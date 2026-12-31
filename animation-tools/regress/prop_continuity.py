"""Two unrelated existing native numerical fixture stories; no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from f6_plan_world import data,compile,numeric_skeleton,S
from world import prop_continuity as G, actor_state as ACT, motion3_air as AIR,background_plan as B
from manifest import Manifest
import gateset as GS,policy as PL

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);paths={n:numeric_skeleton(cls.root,n) for n in ('tall','small')};cls.controls=[]
        for k in (0,1):
            p,s,d=data(k);m,c,e=S.solve_bundle(s,paths);assert m is not None,e
            who=p['characters'][0]['id'];a=m['samples'][0]['actors'][who]['joints']['head'];b=m['samples'][1]['actors'][who]['joints']['head']
            d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
            w=compile(p,s,d,m,diagnostic=True)
            cls.controls.append((p,s,m,w['actor_state_plan'],w['tracks']['actor'],w['air_roster'],w['air_spec'],w['tracks']['air']))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def get(self,k=1):return copy.deepcopy(self.controls[k])
    def test_two_stories(self):
        for k in (0,1):
            out=G.analyze(*self.get(k));self.assertEqual(out['samples_n'],721)
            self.assertFalse(out['production_eligible'])
            if k: self.assertTrue(all(x['rest']==721 and x['unknown_support']==0 for x in out['props'].values()),out)
    def bad(self,mutator,match):
        q=list(self.get());mutator(q)
        # Recompute both independently derived native tracks after mutation so
        # stale hash alone cannot satisfy the negative control.
        q[4]=ACT.compile_state(q[2],q[3]);q[7]=AIR.simulate(q[2],q[6])
        with self.assertRaisesRegex(ValueError,match):G.analyze(*q)
    def test_world_jump(self):
        self.bad(lambda q:q[2]['objects'][0]['transforms'][0].update(p=[1,0,0]),'fixed world transform changed')
    def test_material(self):
        self.bad(lambda q:q[2]['surfaces'][0].update(material='foreign'),'stage surface/material changed')
    def test_shape(self):
        self.bad(lambda q:q[2]['surfaces'][-1]['local'][0].__setitem__(0,99),'polygon|prop vertex')
    def test_rest_float(self):
        q=list(self.get());p=q[1]['things'][0]['id'];o=next(x for x in q[2]['objects'] if x['id']==p);o['transforms'][0]['p'][1]+=2
        q[4]=ACT.compile_state(q[2],q[3]);q[7]=AIR.simulate(q[2],q[6])
        with self.assertRaisesRegex(ValueError,'floats above named finite support'):G.analyze(*q)
    def test_air_alias(self):
        q=list(self.get());pid=q[1]['things'][0]['id'];q[5]['entities'][0]['id']=pid;q[6]['entities'][0]['id']=pid
        q[7]=AIR.simulate(q[2],q[6])
        with self.assertRaisesRegex(ValueError,'air/world competing trajectory'):G.analyze(*q)
    def test_grip(self):
        q=self.get();m=q[2];p=q[1]['things'][0]['id'];w=q[1]['people'][0]['id'];f=next(x['id'] for x in m['surfaces'] if x['object']==p)
        m['contacts'].append(dict(id='test-hold',mode='grip',a=dict(actor=w,part='Rhand',patch='Rpalm'),b=dict(object=p,surface=f),i=dict(hold=[0,12])))
        r=G.contact_roster(m,ACT.ids(m['objects'],'objects'),ACT.ids(m['surfaces'],'surfaces'),{p},ACT.MotionClock.from_motion(m))
        self.assertEqual(r[p][12],[(w,'R','test-hold')]);self.assertFalse(r[p][13])
    def test_false_grip(self):
        def mut(q):
            m=q[2];p=q[1]['things'][0]['id'];w=q[1]['people'][0]['id'];f=next(x['id'] for x in m['surfaces'] if x['object']==p)
            m['contacts'].append(dict(id='test-hold',mode='grip',a=dict(actor=w,part='Rhand',patch='Rpalm'),b=dict(object=p,surface=f),i=dict(hold=[0,12])))
        self.bad(mut,'native grip while semantic prop is rest')
    def test_rigid_relative_rotation(self):
        import numpy as np
        old=(np.zeros(3),np.eye(3))
        self.assertTrue(G.rigid_attachment_unchanged(old,(np.zeros(3),np.eye(3))))
        self.assertFalse(G.rigid_attachment_unchanged(old,(np.zeros(3),G.B.rot([0,1,0,0]))))
    def test_prop_overlap(self):
        q=self.get();stage=q[1];m=q[2];t=stage['things'][0];faces=[x for x in m['surfaces'] if x['object']==t['id']]
        v,F=G.hull_shape(t,faces)
        self.assertTrue(G.overlap(v,F,v,F))
        self.assertFalse(G.overlap(v,F,v+[4,0,0],[(p+[4,0,0],n) for p,n in F]))
    def test_registered(self):
        with tempfile.TemporaryDirectory(dir=self.root) as dd:
            d=Path(dd);m=Manifest(d/'manifest.json',project='original-test')
            p,s,mb,ap,at,ar,asp,aa=self.get(0)
            def put(i,k,o,parents=(),draft=False):
                (d/(i+'.json')).write_bytes(B.canon(o));m.register(i,k,i+'.json',parents=parents,draft=draft)
            put('plan','plan-2',p);put('stage','stage',s,['plan']);put('motion','motion',mb,['stage'])
            put('ap','actor-state-plan',ap,['plan','stage']);put('at','actor-state-tracks',at,['plan','stage','motion','ap'],True)
            put('ar','air-roster',ar,['stage']);put('as','air-spec',asp,['ar']);put('aa','air-tracks',aa,['stage','motion','ar','as'],True)
            parents=['plan','stage','motion','ap','at','ar','as','aa'];put('result',G.KIND,{},parents,True)
            ctx=lambda:GS.Ctx(d,{},d/'result.json',m=m,id='result')
            out=G.derive(ctx());put('result',G.KIND,out,parents,True)
            old=GS.ROUTES.get(G.KIND);op=PL.POLICY['gates'].get(G.KIND)
            try:
                GS.ROUTES[G.KIND]={'prop-continuity':(G.gate,['world/prop_continuity.py','world/actor_state.py','world/motion3_air.py','world/background_gate.py'])}
                PL.POLICY['gates'][G.KIND]={'prop-continuity':G.RULES,'production':'not-built'}
                gs=GS.run_gates(m,'result',PL.POLICY,ctx());v=m.verdict('result','prop-continuity',G.RULES)
                self.assertEqual(v['verdict'],'NEEDS REVIEW',v);self.assertEqual(v['evidence'][0]['verdict'],'PASS')
                self.assertIn('NOT RUN',gs['production'])
                out['samples_n']-=1;put('result',G.KIND,out,parents,True)
                self.assertEqual(G.gate(ctx())[0]['verdict'],'FAIL')
            finally:
                if old is None:GS.ROUTES.pop(G.KIND,None)
                else:GS.ROUTES[G.KIND]=old
                if op is None:PL.POLICY['gates'].pop(G.KIND,None)
                else:PL.POLICY['gates'][G.KIND]=op
if __name__=='__main__':unittest.main()
