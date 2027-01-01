"""Two unrelated actual plan->metric-stage fixtures, no media/provider."""
import copy,tempfile,unittest,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f6_motion import fixture,numeric_skeleton,S
from world import plan_world as W,actor_state as A,motion3_air as AIR

def data(k,source_text=None):
    p,l,s=fixture(k,source_text);n=s['samples_n'];end=n-1;who=p['characters'][0]['id']
    d=dict(format=W.FORMAT,plan_sha256=W.raw_sha(W.canon(p)),stage_sha256=W.raw_sha(W.canon(s)),
           actors={who:[dict(i=[0,end],condition='healthy',intent='authored diagnostic movement',attention=dict(kind='point',point_m=[1.,1.55,3.]),breathing=True,still_reason='waiting by counter',source='independent synthetic test directive')]},
           props={x['id']:dict(source='synthetic metric prop fixture',max_speed_mps=5.,attachments=[]) for x in p['props']},
           air=dict(source='synthetic diagnostic scope',scope=[dict(id=who+'-hair',kind='hair',mode='tether',anchor=dict(actor=who,joint='head'),source='synthetic material fixture',source_sha256='1'*64,fixture=True)],
                    gravity_mps2=[0,-9.81,0],field=dict(source='synthetic calm sample field',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(n)]),
                    entities=[dict(id=who+'-hair',kind='hair',mode='tether',anchor=dict(actor=who,joint='head'),material_source='synthetic material fixture',mass_kg=.025,drag_kg_s=.1,length_m=.2,rest_world=[0,-1,0],stiffness_N_m=.4,damping_kg_s=.1,initial_tip_offset_m=[0,-.2,0],initial_tip_velocity_mps=[0,0,0],exposure=dict(source='synthetic exposure',samples=[dict(i=i,factor=1.) for i in range(n)]))]))
    d['air']['coverage']=[dict(id=x['id'],effects=[who+'-hair'] if x['id']==who else [],source='synthetic authored effect inventory',fixture=True,none_reason='rigid fixture asset has no moving hair, cloth or particles') for x in s['people']+s['things']+s['objects']]
    return p,s,d

def compile(p,s,d,m=None,**kw):
    b=[W.canon(x) for x in (p,s,d)];pins={k:W.raw_sha(x) for k,x in zip(('plan','stage','directives'),b)}
    if m is not None:b_m=W.canon(m);pins['motion']=W.raw_sha(b_m)
    else:b_m=None
    return W.compile_world(*b,pins,motion_bytes=b_m,**kw)

class Tests(unittest.TestCase):
    def test_two_stories_data_and_native_kernels(self):
        with tempfile.TemporaryDirectory() as t:
            paths={n:numeric_skeleton(Path(t),n) for n in ('tall','small')}
            for k in (0,1):
                p,s,d=data(k);m,c,e=S.solve_bundle(s,paths);self.assertIsNotNone(m,e)
                who=p['characters'][0]['id'];a=m['samples'][0]['actors'][who]['joints']['head'];b=m['samples'][1]['actors'][who]['joints']['head']
                d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
                w=compile(p,s,d,m,diagnostic=True)
                self.assertIsNotNone(w['actor_state_plan'],w['unresolved']);self.assertIsNotNone(w['air_spec'],w['unresolved'])
                self.assertEqual(w['status'],'NEEDS REVIEW',w['unresolved']);self.assertTrue(w['production_blocking'])
                self.assertEqual(len(w['tracks']['actor']['tracks'][0]['samples']),s['samples_n'])
                self.assertEqual(w['tracks']['air']['samples_n'],s['samples_n'])
                self.assertEqual(w['air_roster']['format'],'air-roster-1')
                self.assertEqual(w['actor_state_plan']['cuts'],[x['i'][0] for x in s['shots']])
                self.assertEqual(W.digest(w),W.digest(compile(p,s,d,m,diagnostic=True)))
    def test_source_fixed_support_bridge_and_release_fault(self):
        from f6_prop_carry import source
        from world import source_fixed_support as SFS
        from plan import schema as PS
        from fractions import Fraction
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                stage,rig,p,l,w=source(k,Path(t));r=SFS.derive(p,stage)
                self.assertEqual(r['movable'],[w['target']]);self.assertEqual(set(r['fixed']),{w['source_support'],w['destination_support']})
                self.assertEqual(r['transport'][w['lift']],'prop_lift');self.assertEqual(r['transport'][w['carry']],'prop_carry');self.assertEqual(r['transport'][w['put_down']],'prop_place')
                wrong=copy.deepcopy(stage);next(x for x in wrong['objects'] if x['id']==w['source_support'])['static']=False
                with self.assertRaisesRegex(ValueError,'not exact static fixed object'):SFS.derive(p,wrong)
                wrong=copy.deepcopy(stage);next(x for x in wrong['requests'] if x['id']==w['grip'])['params']['supported_contact']['source_relation']['source_support']='foreign'
                with self.assertRaisesRegex(ValueError,'foreign/resealed'):SFS.derive(p,wrong)
                wrong=copy.deepcopy(stage);wrong['things']=[]
                with self.assertRaisesRegex(ValueError,'omitted without exact fixed-support relation'):SFS.derive(p,wrong)
                # Metadata-only planted early release against exact source
                # effect clock. This is not measured native/grasp approval.
                clock=AIR.MotionClock(stage['hz'],stage['samples_n'])
                per=int(clock.hz/Fraction(*p['timing']['hz']));g=p['timing']['actions'][w['grip']]['effect']*per;rel=p['timing']['actions'][w['release']]['effect']*per
                V=PS.View(p);at=0;state=p['opening'];states=[]
                for i in range(clock.samples_n):
                    while at<len(V.order) and p['timing']['actions'][V.order[at]]['effect']*per<=i:state=V.after[V.order[at]];at+=1
                    states.append(state)
                hand=next(h[0] for h,v in states[g]['people'][w['actor']]['hands'].items() if v==w['target'])
                def track(r_i):
                    lift=p['timing']['actions'][w['lift']]['effect']*per;place=p['timing']['actions'][w['put_down']]['effect']*per
                    return {'things':{w['target']:{'grip_state':[dict(i=[0,g-1],holder=None,hand=None,support='table_top'),dict(i=[g,lift-1],holder=w['actor'],hand=hand,support='table_top'),dict(i=[lift,place-1],holder=w['actor'],hand=hand,support=None),dict(i=[place,r_i-1],holder=w['actor'],hand=hand,support='destination_top'),dict(i=[r_i,clock.terminal_i],holder=None,hand=None,support='destination_top')]}}}
                self.assertEqual(SFS.owner_conflicts(p,track(rel),r,states,clock),[])
                for left,right in ((1,2),(2,3)):
                    wrong=track(rel);ph=wrong['things'][w['target']]['grip_state'];event=ph[right]['i'][0];ph[left]['i'][1]-=3;ph[right]['i'][0]-=3
                    drift=SFS.owner_conflicts(p,wrong,r,states,clock);self.assertEqual(len(drift),1);self.assertEqual(drift[0]['i'],[event-3,event-1]);self.assertEqual(drift[0]['native_owner'],drift[0]['source_owner']);self.assertTrue(drift[0]['source_support_known'])
                conflict=SFS.owner_conflicts(p,track(rel-3),r,states,clock);self.assertEqual(len(conflict),1);self.assertEqual(conflict[0]['i'],[rel-3,rel-1]);self.assertIsNone(conflict[0]['native_owner'])
                held=dict(diagnostic=True,status='BLOCKED',native_prop_owner_conflicts=conflict,actor_state_plan=None)
                self.assertIn('world-compile.json',W.serialized_outputs(held,'world-compile'))
                with self.assertRaises(ValueError):W.serialized_outputs(held,'actor-state-plan')
                with self.assertRaises(ValueError):W.serialized_outputs(dict(held,native_prop_owner_conflicts=[]),'world-compile')
    def test_registered_thing_gaze_static_and_dynamic_hold(self):
        # Named prop from actual stage/solver, not a hand-supplied gaze pixel
        # or point; the stage's finite surface and height define its centre.
        p,s,d=data(1,'A clerk waits by a wooden counter in a room. The clerk looks at a clock.')
        who=p['characters'][0]['id'];target=next(a['target'] for a in p['actions'] if a['verb']=='look')
        request=next(a for a in s['requests'] if a['verb']=='look');request['target']={'thing':target}
        d['actors'][who][0]['attention']={'kind':'prop','prop':target}
        d['stage_sha256']=W.raw_sha(W.canon(s))
        with tempfile.TemporaryDirectory() as tmp:
            M,_,why=S.solve_bundle(s,{'small':numeric_skeleton(Path(tmp),'small')});self.assertIsNotNone(M,why)
            x=M['samples'][0]['actors'][who]['joints']['head'];y=M['samples'][1]['actors'][who]['joints']['head']
            d['air']['entities'][0]['initial_tip_velocity_mps']=[(b-a)*240 for a,b in zip(x,y)]
            out=compile(p,s,d,M,diagnostic=True)
            self.assertIsNotNone(out['actor_state_plan'],out['unresolved'])
            thing=next(t for t in s['things'] if t['id']==target);expected=[thing['at']['p'][0],thing['shape']['size'][1]/2,thing['at']['p'][1]]
            self.assertTrue(all(st['attention']=={'kind':'point','point_m':expected} for st in out['actor_state_plan']['cast'][0]['states']))
            bad=copy.deepcopy(d);bad['actors'][who][0]['attention']={'kind':'point','point_m':[expected[0],expected[1]+.1,expected[2]]}
            with self.assertRaisesRegex(W.WorldPlanError,'attention point differs'):compile(p,s,bad,M,diagnostic=True)
            wrong=copy.deepcopy(d);wrong['actors'][who][0]['attention']={'kind':'prop','prop':'counter'}
            with self.assertRaisesRegex(W.WorldPlanError,'identity contradicts'):compile(p,s,wrong,M,diagnostic=True)
            shifted=copy.deepcopy(M);next(x for x in shifted['objects'] if x['id']==target)['transforms'][0]['p'][0]+=.05
            self.assertIsNone(compile(p,s,d,shifted,diagnostic=True)['actor_state_plan'])
            dynamic=copy.deepcopy(M);obj=next(x for x in dynamic['objects'] if x['id']==target);obj['static']=False
            obj['transforms']=[copy.deepcopy(obj['transforms'][0]) for _ in range(M['samples_n'])];obj['transforms'][-1]['p'][0]+=.2
            out=compile(p,s,d,dynamic,diagnostic=True);self.assertIsNone(out['actor_state_plan']);self.assertTrue(any('static metric target' in q['why'] for q in out['unresolved']))
    def test_missing_author_state_blocks(self):
        p,s,d=data(0);d['actors']={};w=compile(p,s,d,diagnostic=True)
        self.assertIsNone(w['actor_state_plan']);self.assertEqual(w['status'],'BLOCKED')
        self.assertTrue(any('condition/intent' in r['why'] for r in w['unresolved']))
    def test_material_no_approval_never_production_spec(self):
        p,s,d=data(0);w=compile(p,s,d)
        self.assertIsNone(w['air_spec']);self.assertIsNone(w['air_roster']);self.assertEqual(w['status'],'BLOCKED')
    def test_missing_effect_even_resealed(self):
        p,s,d=data(0);d['air']['entities']=[]
        with self.assertRaisesRegex(W.WorldPlanError,'omits'):compile(p,s,d,diagnostic=True)
    def test_bad_stage_parent_and_cast_refused(self):
        p,s,d=data(0);s['people']=[]
        d['stage_sha256']=W.raw_sha(W.canon(s))
        with self.assertRaisesRegex(W.WorldPlanError,'roster'):compile(p,s,d,diagnostic=True)
    def test_wrong_pin_and_stale_directive(self):
        p,s,d=data(0);d['stage_sha256']='0'*64
        with self.assertRaisesRegex(W.WorldPlanError,'stale'):compile(p,s,d,diagnostic=True)
    def test_missing_prop_handling_blocks(self):
        p,s,d=data(1);d['props'].pop(next(iter(d['props'])))
        w=compile(p,s,d,diagnostic=True);self.assertIsNone(w['actor_state_plan']);self.assertEqual(w['status'],'BLOCKED')
    def test_missing_background_reaction_is_independently_owed(self):
        from plan import planner,story,schema
        from motion import stage
        p=planner.make(story.text_source('A guard waves at a clerk. The clerk looks at the guard.'),seconds=4)
        self.assertTrue(p['reactions']);p['reactions']=[];schema.seal(p)
        # Deliberately unsupported wave still must not suppress its target's
        # independently owed reaction or the background actor roster.
        s=stage.from_plan(p,{})
        d=dict(format=W.FORMAT,plan_sha256=W.raw_sha(W.canon(p)),stage_sha256=W.raw_sha(W.canon(s)),actors={},props={},air=None)
        r=compile(p,s,d,diagnostic=True)
        self.assertEqual(r['status'],'BLOCKED');self.assertIsNone(r['actor_state_plan'])
        self.assertIn('clerk',{o['actor'] for o in r['reaction_obligations']})
        self.assertTrue(any('reaction to' in x['why'] for x in r['unresolved']))
    def test_air_effect_scope_and_unknown_mass(self):
        p,s,d=data(0);d['air']['coverage'].pop()
        with self.assertRaisesRegex(W.WorldPlanError,'does not account'):compile(p,s,d,diagnostic=True)
        p,s,d=data(0);d['air']['entities'][0].pop('mass_kg')
        v=compile(p,s,d,diagnostic=True)
        self.assertIsNone(v['air_spec']);self.assertTrue(any('incomplete material' in r['why'] for r in v['unresolved']))
    def test_registered_snapshot_exact_outputs_and_no_overwrite(self):
        from motion import worker
        p,s,d=data(0)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();entries={}
            for ident,kind,obj in [('plan','plan-2',p),('stage','stage',s),('directives','world-directives',d)]:
                raw=W.canon(obj);q=root/(ident+'.json');q.write_bytes(raw)
                entries[ident]=dict(version=1,fingerprint='1'*64,sha256=W.raw_sha(raw),path=str(q),kind=kind,draft=True,draws=None,parents=[])
            snap=root/'inputs.json';snap.write_bytes(W.canon(entries))
            out=W.compile_snapshot(snap,'plan','stage','directives')
            artifacts=W.serialized_outputs(out);self.assertEqual(set(artifacts),{'actor-state-plan.json','air-roster.json','air-spec.json','world-compile.json'})
            dest=root/'attempt';worker.atomic_output(dest,artifacts)
            self.assertEqual((dest/'actor-state-plan.json').read_bytes(),artifacts['actor-state-plan.json'])
            with self.assertRaises(worker.Refused):worker.atomic_output(dest,artifacts)
            (root/'stage.json').write_bytes(b'{}')
            with self.assertRaises(worker.Refused):W.compile_snapshot(snap,'plan','stage','directives')
    def test_split_spec_requires_exact_registered_typed_roster(self):
        import subprocess,os
        from motion import worker
        p,s,d=data(0)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();entries={}
            def add(i,kind,raw):
                q=root/(i+'.json');q.write_bytes(raw)
                entries[i]=dict(version=1,fingerprint='1'*64,sha256=W.raw_sha(raw),path=str(q),kind=kind,draft=True,draws=None,parents=[])
            for i,kind,obj in [('plan','plan-2',p),('stage','stage',s),('directives','world-directives',d)]:add(i,kind,W.canon(obj))
            snap=root/'inputs.json';snap.write_bytes(W.canon(entries))
            out=W.compile_snapshot(snap,'plan','stage','directives')
            with self.assertRaisesRegex(W.WorldPlanError,'registered typed roster'):W.serialized_outputs(out,'air-spec')
            roster=W.serialized_outputs(out,'air-roster')['air-roster.json'];add('roster','air-roster',roster);snap.write_bytes(W.canon(entries))
            with_roster=W.compile_snapshot(snap,'plan','stage','directives',roster_id='roster')
            self.assertEqual(with_roster['registered_roster']['sha256'],W.raw_sha(roster))
            self.assertEqual(W.serialized_outputs(with_roster,'air-spec')['air-spec.json'],W.serialized_outputs(out)['air-spec.json'])
            cmd=[sys.executable,str(R/'world/plan_world.py'),'--inputs',str(snap),'--plan','plan','--stage','stage','--directives','directives','--diagnostic','--output',str(root/'spec'),'--emit','air-spec','--roster','roster']
            proc=subprocess.run(cmd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            self.assertEqual(proc.returncode,0,proc.stderr.decode());self.assertEqual([x.name for x in (root/'spec').iterdir()],['air-spec.json'])
            # A new raw pin on changed roster cannot replace the independent
            # expected compiled bytes.
            bad=copy.deepcopy(out['air_roster']);bad['entities'][0]['kind']='cloth'
            add('roster','air-roster',W.canon(bad)+b'\n');snap.write_bytes(W.canon(entries))
            with self.assertRaisesRegex(W.WorldPlanError,'differs from independent'):W.compile_snapshot(snap,'plan','stage','directives',roster_id='roster')
            add('roster','data',roster);snap.write_bytes(W.canon(entries))
            with self.assertRaises(worker.Refused):W.compile_snapshot(snap,'plan','stage','directives',roster_id='roster')
if __name__=='__main__':unittest.main(verbosity=2)
