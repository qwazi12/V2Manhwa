"""Actual per-scene independent world/air/visibility and episode transition
metadata. Synthetic exact source and metric fixtures, no media/provider."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import f5_scene_native as F
from plan import chapter_scene_native as CN
from world import chapter_scene_world as CW,continuity_directives as CD,actor_state as ACT
from motion import worker as W
from grey3d.motion3_clock import MotionClock
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f=F.Tests('test_actual_two_multiscene_native_schedules_and_edit_join');cls.f.setUp();cls.controls=[]
        for name,who,verb,places,props,rig in [('hazel','Mira','walks',['shop','yard'],['cup','crate'],'tall'),('elm','Niko','waits',['orchard','station'],['basket','bench'],'small')]:
            P,R,q=cls.f.source(name,who,verb,places,props);z=CN.propose_schedule(P,R,q);assert not z['unresolved'],z['unresolved'];bundles=[];inputs={};worlds=[];authors=[];rigby={W.sha(Path(cls.f.rigs[rig]).read_bytes()):Path(cls.f.rigs[rig]).read_bytes()}
            for n,s in enumerate(z['scenes']):
                metric=cls.f.metric(s,verb=='walks',rig,n);paths={rig:cls.f.rigs[rig]};inputs[s['scene']]=dict(metric=metric,skeleton_paths=paths);b=CN.numerical_scene(s,metric,paths);bundles.append(b)
                M=b['motion'];S=b['stage'];P=s['plan'];clock=MotionClock.from_motion(M);_,pin=CW.pins(s,b);a=dict(format=CD.FORMAT,plan_sha256=pin['plan'],stage_sha256=pin['stage'],ledger_sha256=pin['ledger'],actors={},props={},air=None)
                for x in S['people']:
                    w=x['id'];a['actors'][w]=[dict(i=[0,clock.terminal_i],condition='healthy',breathing=True,source='independent synthetic explicit condition/attention fixture',fallback_attention=dict(kind='point',point_m=[2*n,1.45,5.]),idle_intent='remains in this local scene independently',still_reason='source waiting with measured local movement')]
                for x in P['props']:a['props'][x['id']]=dict(source='synthetic independently authored prop state',max_speed_mps=3.,attachments=[])
                # Explicit material fixture, not inferred calm: one declared
                # hair tether plus complete independent subject inventory.
                if verb=='waits':
                    w=S['people'][0]['id'];nn=clock.samples_n;hair=w+'-hair';a['air']=dict(source='synthetic independent material inventory',scope=[dict(id=hair,kind='hair',mode='tether',anchor=dict(actor=w,joint='head'),source='synthetic explicit fixture',source_sha256='1'*64,fixture=True)],gravity_mps2=[0,-9.81,0],field=dict(source='explicit synthetic calm fixture',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(nn)]),entities=[dict(id=hair,kind='hair',mode='tether',anchor=dict(actor=w,joint='head'),material_source='synthetic explicit fixture',mass_kg=.025,drag_kg_s=.1,length_m=.2,rest_world=[0,-1,0],stiffness_N_m=.4,damping_kg_s=.1,initial_tip_offset_m=[0,-.2,0],initial_tip_velocity_mps=[0,0,0],exposure=dict(source='synthetic explicit exposure',samples=[dict(i=i,factor=1.) for i in range(nn)]))],coverage=[dict(id=x['id'],effects=[hair] if x['id']==w else [],source='explicit synthetic effect inventory',fixture=True,none_reason='rigid fixture has no moving material') for x in S['people']+S['things']+S['objects']])
                    j0=M['samples'][0]['actors'][w]['joints']['head'];j1=M['samples'][1]['actors'][w]['joints']['head'];a['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(j0,j1)]
                authors.append(a);world=CW.compile_scene(s,b,a,rigby);worlds.append(world)
            placement=CN.join_numerical(z,bundles,inputs);episode=CW.episode(z,placement,worlds);cls.controls.append((z,bundles,placement,worlds,authors,rigby,episode))
    @classmethod
    def tearDownClass(cls):cls.f.doCleanups()
    def test_two_real_scene_worlds_and_independent_global_shot_scope(self):
        for z,b,p,w,a,rig,e in self.controls:
            self.assertEqual(e['global_native_range'],[0,z['new_frames']*10]);self.assertTrue(e['production_blocking']);self.assertTrue(e['transitions'][0]['holds']);self.assertIn('DIEGETIC_ELAPSED_TIME_UNRESOLVED',e['transitions'][0]['holds']);self.assertIsNone(e['transitions'][0]['transport'])
            for world,scene,bundle in zip(w,z['scenes'],b):
                self.assertIsNotNone(world['actor_with_visibility'],world['world']['world']['unresolved']);self.assertFalse([r for r in world['actor_visibility_findings'] if r['verdict']=='FAIL'],world['actor_visibility_findings']);self.assertTrue(world['production_blocking']);actual=world['actor_with_visibility'];self.assertEqual(world['actor_visibility_findings'],ACT.check(bundle['motion'],world['world']['world']['actor_state_plan'],actual,visibility=world['visibility']))
                self.assertEqual(actual['samples_n'],bundle['motion']['samples_n']);self.assertEqual(world['shots'][0]['episode_native_range'][0],scene['new_global_frames'][0]*10)
            for link in e['transitions']:
                self.assertTrue(any(s['shared_identity'] for s in link['state_comparison']));self.assertTrue(all('location_m' not in (x['before'] or {}) and 'location_m' not in (x['after'] or {}) for x in link['state_comparison']))
        self.assertTrue(all(w['world']['world']['tracks'].get('air') is not None for w in self.controls[1][3]),[(w['world']['world']['unresolved']) for w in self.controls[1][3]])
    def test_stale_cross_world_authoring_and_fake_elapsed_transport_blocked(self):
        z,b,p,w,a,rig,e=self.controls[0];wrong=copy.deepcopy(a[0]);wrong['plan_sha256']='0'*64
        with self.assertRaises(ValueError):CW.compile_scene(z['scenes'][0],b[0],wrong,rig)
        with self.assertRaises(CW.Refused):CW.episode(z,p,w[::-1])
        tr=dict(format=CW.AUTHOR,schedule_sha256=z['schedule_sha256'],placement_sha256=p['placement_sha256'],world_sha256=[x['world_sha256'] for x in w],edits=[dict(from_scene='scene-001',to_scene='scene-002',elapsed=dict(unit=z['scenes'][1]['source']['units'][0]['id'],span=[0,4],quote='Mira',seconds=[60,1]),transport=[])])
        with self.assertRaises(CW.Refused):CW.episode(z,p,w,transitions=tr)
        src=z['scenes'][1]['reading']['events'][0];tr['edits'][0]['elapsed']=None;tr['edits'][0]['transport']=[dict(entity=z['edits'][0]['shared_identity'][0],event=src['id'],unit=src['unit'],span=src['prov']['span'],quote=src['prov']['quote'],destination=z['scenes'][1]['location'])]
        with self.assertRaises(CW.Refused):CW.episode(z,p,w,transitions=tr)
        self.assertEqual(CW.elapsed({'unit':{'text':'10 minutes later'}},dict(unit='unit',span=[0,16],quote='10 minutes later',seconds=[600,1]))['seconds'],[600,1])
        with self.assertRaises(CW.Refused):CW.elapsed({'unit':{'text':'10 minutes later'}},dict(unit='unit',span=[0,16],quote='10 minutes later',seconds=[60,1]))
if __name__=='__main__':unittest.main(verbosity=2)
