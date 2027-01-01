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
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);paths={n:numeric_skeleton(cls.root,n) for n in ('tall','small')};cls.controls=[];cls.cameras=[]
        for k in (0,1):
            p,s,d=data(k);m,c,e=S.solve_bundle(s,paths);assert m is not None,e
            who=p['characters'][0]['id'];a=m['samples'][0]['actors'][who]['joints']['head'];b=m['samples'][1]['actors'][who]['joints']['head']
            d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
            w=compile(p,s,d,m,diagnostic=True)
            cls.controls.append((p,s,m,w['actor_state_plan'],w['tracks']['actor'],w['air_roster'],w['air_spec'],w['tracks']['air']));cls.cameras.append(c)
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
        m['contacts'].append(dict(id='test-hold',mode='grip',a=dict(actor=w,part='Rhand',patch='Rpalm'),b=dict(object=p,surface=f),i=dict(acquire=None,hold=[0,12],release=12,approach=None)))
        r=G.contact_roster(m,ACT.ids(m['objects'],'objects'),ACT.ids(m['surfaces'],'surfaces'),{p},ACT.MotionClock.from_motion(m))
        self.assertEqual(r[p][12],[(w,'R','test-hold')]);self.assertFalse(r[p][13])
    def test_false_grip(self):
        def mut(q):
            m=q[2];p=q[1]['things'][0]['id'];w=q[1]['people'][0]['id'];f=next(x['id'] for x in m['surfaces'] if x['object']==p)
            m['contacts'].append(dict(id='test-hold',mode='grip',a=dict(actor=w,part='Rhand',patch='Rpalm'),b=dict(object=p,surface=f),i=dict(acquire=None,hold=[0,12],release=12,approach=None)))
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
    def test_scoped_camera_cut(self):
        # Actual independent camera/native from two unrelated fixtures. A
        # planner-motivated multi-shot case below exercises the real cut.
        for k in (0,1):
            q=self.get(k);cam=copy.deepcopy(self.cameras[k]);o=G.analyze(*q,CAM=cam)
            self.assertTrue(o['scope']['camera_measured']);self.assertEqual(o['scope']['rendered_camera_samples'],[0,719])
            for pid,z in o['scope']['props'].items():
                self.assertEqual(z['segments'][0]['i'],[0,720]);self.assertTrue(z['source_anchor']);self.assertTrue(z['holds'])
            bad=copy.deepcopy(cam);bad['parents']['motion_sha256']='0'*64
            with self.assertRaises(ValueError):G.analyze(*q,CAM=bad)
            bad=copy.deepcopy(cam);first=next(iter(bad['samples'].values()))[0];first['matrix'][0][0]+=1
            with self.assertRaises(ValueError):G.analyze(*q,CAM=bad)
        q=self.get(1);p=q[1]['things'][0]['id'];w=q[1]['people'][0]['id'];f=next(x['id'] for x in q[2]['surfaces'] if x['object']==p)
        q[2]['contacts'].append(dict(id='bad-grip-time',mode='grip',a=dict(actor=w,part='Rhand',patch='Rpalm'),b=dict(object=p,surface=f),i=dict(acquire=None,hold=[1,12],release=None)))
        with self.assertRaisesRegex(ValueError,'acquire contradicts hold'):G.contact_roster(q[2],ACT.ids(q[2]['objects'],'objects'),ACT.ids(q[2]['surfaces'],'surfaces'),{p},ACT.MotionClock.from_motion(q[2]))
    def test_two_source_prop_cut_actual(self):
        from plan import planner,story
        from motion import stage as ST
        from f5_prop_handoff import layout
        from world import plan_world as PW
        from fractions import Fraction
        for k,text in enumerate(('A cook waits by a wooden table. The cook looks at a cup.','A clerk waits by a wooden counter. The clerk looks at a clock.')):
            p=planner.make(story.text_source(text),seconds=6);self.assertEqual(len(p['shots']),2)
            l=layout(p);who=p['characters'][0]['id'];look=next(a for a in p['actions'] if a['verb']=='look');target=look['target']
            key='tall' if k==0 else 'small';l['people'][who]['skeleton']=key
            t=l['things'][target];x,z=t['at']['p'];l['requests'][look['id']]=dict(target=dict(point=[x,t['shape']['size'][1]/2,z]))
            stage=ST.from_plan(p,l);self.assertFalse(ST.problems(stage))
            rig=numeric_skeleton(self.root,key);m,cam,why=S.solve_bundle(stage,{key:rig});self.assertIsNotNone(m,why)
            _,_,d=data(1,text);n=m['samples_n'];end=n-1;clock=ACT.MotionClock.from_motion(m);per=clock.hz/Fraction(*p['timing']['hz']);i=int(p['timing']['actions'][look['id']]['effect']*per)
            d['plan_sha256']=PW.raw_sha(PW.canon(p));d['stage_sha256']=PW.raw_sha(PW.canon(stage))
            old=d['actors'][who][0];d['actors'][who]=[dict(old,i=[0,i-1]),dict(old,i=[i,end],attention=dict(kind='prop',prop=target))]
            d['air']['field']['samples']=[dict(i=j,velocity_mps=[0,0,0]) for j in range(n)]
            e=d['air']['entities'][0];e['exposure']['samples']=[dict(i=j,factor=1.) for j in range(n)]
            a,b=AIR.anchor_rows(clock,m,e['anchor'])[:2];e['initial_tip_velocity_mps']=[float((v-u)*clock.hz) for u,v in zip(a,b)]
            d['air']['coverage']=[dict(id=x['id'],effects=[e['id']] if x['id']==who else [],source='synthetic exact effect inventory',fixture=True,none_reason='rigid fixture') for x in stage['people']+stage['things']+stage['objects']]
            w=compile(p,stage,d,m,diagnostic=True);self.assertIsNotNone(w['actor_state_plan'],w['unresolved']);self.assertIsNotNone(w['air_spec'],w['unresolved'])
            out=G.analyze(p,stage,m,w['actor_state_plan'],w['tracks']['actor'],w['air_roster'],w['air_spec'],w['tracks']['air'],CAM=cam)
            self.assertFalse(out['production_eligible']);self.assertEqual(out['cuts'],[0,720])
            for prop,q in out['scope']['props'].items():
                self.assertEqual(q['segments'][0]['i'],[0,end]);self.assertEqual(len(q['cuts']),1);cut=q['cuts'][0]
                self.assertEqual(cut['before']['i'],719);self.assertEqual(cut['after']['i'],720);self.assertEqual(cut['before']['transform'],cut['after']['transform'])
                self.assertNotEqual(cut['before']['camera']['shot'],cut['after']['camera']['shot']);self.assertEqual(cut['before']['camera']['occlusion'],'UNKNOWN_NO_PIXEL_OR_OCCLUDER_PROOF')
    def test_registered(self):
        with tempfile.TemporaryDirectory(dir=self.root) as dd:
            d=Path(dd);m=Manifest(d/'manifest.json',project='original-test')
            p,s,mb,ap,at,ar,asp,aa=self.get(1)
            def put(i,k,o,parents=(),draft=False):
                (d/(i+'.json')).write_bytes(B.canon(o));m.register(i,k,i+'.json',parents=parents,draft=draft)
            put('plan','plan-2',p);put('stage','stage',s,['plan']);put('motion','motion',mb,['stage'])
            put('ap','actor-state-plan',ap,['plan','stage']);put('at','actor-state-tracks',at,['plan','stage','motion','ap'],True)
            put('ar','air-roster',ar,['stage']);put('as','air-spec',asp,['ar']);put('aa','air-tracks',aa,['stage','motion','ar','as'],True)
            put('cam','camera',self.cameras[1],['plan','stage','motion'],True)
            parents=['plan','stage','motion','ap','at','ar','as','aa','cam'];put('result',G.KIND,{},parents,True)
            ctx=lambda:GS.Ctx(d,{},d/'result.json',m=m,id='result')
            out=G.derive(ctx());put('result',G.KIND,out,parents,True)
            from world import record_worker as RW
            from manifest import reviewable
            entries={i:dict(path=str(m.file(i).resolve()),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=a['draft']) for i,a in m.d['artifacts'].items() if i in parents}
            from json import loads
            self.assertEqual(loads(RW.build(entries,'props',diagnostic=True)['prop-continuity.json']),out)
            gs=GS.run_gates(m,'result',PL.POLICY,ctx());v=m.verdict('result','prop-continuity',G.RULES)
            self.assertEqual(v['verdict'],'NEEDS REVIEW',v);self.assertEqual(v['evidence'][0]['verdict'],'PASS')
            self.assertTrue(any(r['rule']=='PCW-06' and r['entity'] in ('counter','clock') and r['verdict']=='PASS' for r in v['evidence']))
            held=[x for x in v['evidence'] if x['rule']=='PCW-07'];self.assertTrue(held);self.assertTrue(all(not reviewable(x) for x in held))
            self.assertIn('NOT RUN',gs['production'])
            out['samples_n']-=1;put('result',G.KIND,out,parents,True)
            self.assertEqual(G.gate(ctx())[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main()
