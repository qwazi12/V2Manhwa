"""Generic passive rectangular native props, no media or inferred material.
Two unrelated actual source plans, explicit metric fixtures, strict native
finite clearance. Old square and prism face bytes remain unchanged.
"""
import copy,math,sys,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'motion'),str(ROOT/'gates'),str(ROOT)]
from f6_metric_layout import contract_fixture,G,ST,S,W
from motion import rectangular_props as RP
import support
CASES=[('In a museum, a visitor waits. The visitor looks at a painting.',[.4,1.6,.15]),('In a library, a librarian waits. The librarian looks at a shelf.',[.85,1.15,.28])]
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t=tempfile.TemporaryDirectory();cls.tmp=t;cls.root=Path(t.name);cls.data=[]
        for k,(text,size) in enumerate(CASES):
            home=cls.root/str(k);home.mkdir();p,raw,c,ss,paths=contract_fixture(1,home,text);target=next(a['target'] for a in p['actions'] if a['verb']=='look');c['props'][target]['shape']=dict(kind='box',size=size);out=G.generate(raw,c,ss);stage=ST.from_plan(p,out['layout']);m,cam,ref=S.solve_bundle(stage,paths,width=160,height=120)
            if m is None:raise AssertionError((text,ref))
            cls.data.append((text,size,p,raw,c,ss,paths,out,stage,m,cam,target))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_actual_source_rectangles(self):
        for k,(text,size,p,raw,c,ss,paths,o,stage,m,cam,target) in enumerate(self.data):
            with self.subTest(text=text):
                self.assertEqual(o['layout']['things'][target]['shape']['size'],size);self.assertTrue(any(r['verb']=='look' and r['target']=={'thing':target} for r in stage['requests']));self.assertFalse(ST.problems(stage));fs=[f for f in m['surfaces'] if f['object']==target];self.assertEqual(len(fs),6);vertices=np.array([v for f in fs for v in f['local']]);self.assertTrue(np.allclose(np.ptp(vertices,0),size,atol=1e-6));self.assertEqual(vertices[:,1].min(),0);base=next(f for f in fs if f['id']==target+'_base');self.assertAlmostEqual(S.area(np.array(base['local'])[:,[0,2]]),size[0]*size[2]);obj=next(x for x in m['objects'] if x['id']==target);self.assertTrue(obj['static']);self.assertEqual(len(obj['transforms']),1);self.assertFalse(any(c.get('b',{}).get('object')==target for c in m['contacts']));self.assertEqual(len(m['things'][target]['events']),0);self.assertTrue(cam['diagnostic_only'])
                f=self.root/str(k)/'motion.json';f.write_text(S.text(m));F=support.check(f);bad=[x for x in F if x['verdict']=='FAIL'];self.assertEqual(bad,[],[(x['rule'],x['observed']) for x in bad]);self.assertTrue(any(x['rule']=='SUP-02' and x['verdict']=='PASS' for x in F))
    def test_independent_world_continuity_rectangle(self):
        from f6_plan_world import data,compile
        from world import prop_continuity as PC,plan_world as PW,actor_state as ACT,motion3_air as AIR
        from fractions import Fraction
        for text,size,p,raw,c,ss,paths,out,stage,m,cam,target in self.data:
            who=p['characters'][0]['id'];n=m['samples_n'];end=n-1;clock=ACT.MotionClock.from_motion(m)
            action=next(a for a in p['actions'] if a['verb']=='look');i=int(p['timing']['actions'][action['id']]['effect']*(clock.hz/Fraction(*p['timing']['hz'])))
            _,_,d=data(1,text)
            d['plan_sha256']=PW.raw_sha(PW.canon(p));d['stage_sha256']=PW.raw_sha(PW.canon(stage))
            old=d['actors'][who][0];d['actors'][who]=[dict(old,i=[0,i-1]),dict(old,i=[i,end],attention=dict(kind='prop',prop=target))]
            d['air']['field']['samples']=[dict(i=j,velocity_mps=[0,0,0]) for j in range(n)]
            e=d['air']['entities'][0];e['exposure']['samples']=[dict(i=j,factor=1.) for j in range(n)]
            a,b=AIR.anchor_rows(clock,m,e['anchor'])[:2];e['initial_tip_velocity_mps']=[float((v-u)*clock.hz) for u,v in zip(a,b)]
            d['air']['coverage']=[dict(id=x['id'],effects=[e['id']] if x['id']==who else [],source='synthetic exact effect inventory',fixture=True,none_reason='rigid fixture') for x in stage['people']+stage['things']+stage['objects']]
            w=compile(p,stage,d,m,diagnostic=True);self.assertIsNotNone(w['actor_state_plan'],w['unresolved']);self.assertIsNotNone(w['air_spec'],w['unresolved'])
            args=[p,stage,m,w['actor_state_plan'],w['tracks']['actor'],w['air_roster'],w['air_spec'],w['tracks']['air']]
            r=PC.analyze(*args,CAM=cam);self.assertEqual(r['props'][target]['rest'],n);self.assertEqual(r['props'][target]['unknown_support'],0);self.assertFalse(r['production_eligible'])
            t=stage['things'][0];faces=[v for v in m['surfaces'] if v['object']==target];verts,F=PC.hull_shape(t,faces);self.assertTrue(np.allclose(np.ptp(verts,0),size))
            bad=copy.deepcopy(faces);bad[0]['local'].reverse();self.assertRaisesRegex(ValueError,'outward',PC.hull_shape,t,bad)
            bad=copy.deepcopy(faces);bad[0]['local'][0][0]+=.1;self.assertRaises(ValueError,PC.hull_shape,t,bad)
            # Independent current-track replay after mutation; do not accept
            # mere hash mismatch as proof of static physics rejection.
            q=copy.deepcopy(args);o=next(x for x in q[2]['objects'] if x['id']==target);o['transforms'][0]['p'][1]+=1
            q[4]=ACT.compile_state(q[2],q[3]);q[7]=AIR.simulate(q[2],q[6]);self.assertRaisesRegex(ValueError,'complete finite named support',PC.analyze,*q)
            q=copy.deepcopy(args);o=next(x for x in q[2]['objects'] if x['id']==target);o['transforms'][0]['q']=[0,0,1,0]
            q[4]=ACT.compile_state(q[2],q[3]);q[7]=AIR.simulate(q[2],q[6]);self.assertRaisesRegex(ValueError,'static orientation/track',PC.analyze,*q)
            q=copy.deepcopy(args);q[2]['contacts'].append(dict(id='false-contact',mode='grip',a=dict(actor=who,part='Rhand',patch='Rpalm'),b=dict(object=target,surface=faces[0]['id']),i=dict(acquire=None,hold=[0,end],release=None,approach=None)))
            q[4]=ACT.compile_state(q[2],q[3]);q[7]=AIR.simulate(q[2],q[6]);self.assertRaisesRegex(ValueError,'native contact',PC.analyze,*q)
    def test_unsupported_rectangular_contact_and_base(self):
        text,size,p,raw,c,ss,paths,o,stage,m,cam,target=self.data[0]
        # The original actual source target is changed only in this explicit
        # attack; no generic contact implementation or square surrogate.
        q=copy.deepcopy(p);look=next(a for a in q['actions'] if a['verb']=='look');look['verb']='grip'
        self.assertRaisesRegex(RP.Refused,'HOLD',RP.plan_passive,q,target,c['props'][target]['shape'],held=())
        q=copy.deepcopy(stage);look=next(a for a in q['requests'] if a['verb']=='look');look['verb']='reach';M,F=S.solve(q,paths);self.assertIsNone(M);self.assertTrue(any('face-specific' in str(x) for x in F),F)
        q=copy.deepcopy(stage);q['things'][0]['at']={'held_by':q['people'][0]['id'],'hand':'R'};M,F=S.solve(q,paths);self.assertIsNone(M);self.assertTrue(any('face-specific' in str(x) for x in F),F)
        q=copy.deepcopy(stage);q['things'][0]['at']['p']=[5.95,3];M,F=S.solve(q,paths);self.assertIsNone(M);self.assertTrue(any('full finite base' in str(x) for x in F),F)
        q=copy.deepcopy(stage);q['things'][0]['at']['p']=[.1,.25];M,F=S.solve(q,paths);self.assertIsNone(M);self.assertTrue(any('passive rectangular volume too close' in str(x) for x in F),F)
    def test_old_square_prism_surface_bytes(self):
        _,_,p,raw,c,ss,paths,o,stage,*_=self.data[0];q=copy.deepcopy(stage);q['things'][0]['shape']=dict(kind='box',size=[.23,.9,.23]);T=S.World(q).things[q['things'][0]['id']];self.assertFalse(T.rectangular);self.assertEqual(T.ap,math.hypot(.23,.23)/2*math.cos(math.pi/4));old=lambda t:self.old_faces(t.id,t.m,t.rc,t.h);self.assertEqual(W.canon(T.surfaces()),W.canon(old(T)))
        q['things'][0]['shape']=dict(kind='prism',sides=8,radius=.125,height=.9);U=S.World(q).things[q['things'][0]['id']];self.assertFalse(U.rectangular);self.assertEqual(W.canon(U.surfaces()),W.canon(old(U)))
    def old_faces(self,id,m,rc,h):
        a=lambda j:2*math.pi*(j+.5)/m;v=lambda j,y:[rc*math.cos(a(j)),y,rc*math.sin(a(j))];out=[(f'{id}_side{j}',[v(j-1,0),v(j-1,h),v(j,h),v(j,0)]) for j in range(m)];return out+[(f'{id}_top',[v(j,h) for j in range(m)][::-1]),(f'{id}_base',[v(j,0) for j in range(m)])]
if __name__=='__main__':unittest.main(verbosity=2)
