"""Actual source plan to registered native seated action physics, no media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'motion'),str(ROOT/'regress')]
from plan import planner,story
from motion import stage as ST,solve as S,posture_stage as PS,worker as W
from f6_supported_posture import fixture as anatomy
class Tests(unittest.TestCase):
    def fixture(self,k,mode='sit_to_stand'):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve()
        name=('tall','small')[k];sheet,base,path=anatomy(h,name,mode)
        who=('clerk','gardener')[k];source=f'In a room, a {who} sits on a chair.'+(f' The {who} stands up.' if mode=='sit_to_stand' else '')
        p=planner.make(story.text_source(source,'typed story'),seconds=4 if mode=='sit_to_stand' else 3,delivery_rates=(24,48,60))
        self.assertEqual(p['status'],'COMPLETE');actor=p['characters'][0]['id'];chair=p['props'][0]['id'];ground=p['opening']['people'][actor]['support'];world=base['objects'][0];transform=world['transforms'][0];chair_local=np.array(base['surfaces'][1]['local']);center=chair_local.mean(axis=0);center[1]=0;world_center=PS.rotation(transform['q'])@center+transform['p'];size=[float(np.ptp(chair_local[:,0])),float(chair_local[0,1]),float(np.ptp(chair_local[:,2]))]
        native_rise=next((p['timing']['actions'][a['id']]['f'] for a in p['actions'] if a['verb']=='rise'),None)
        binding=dict(format=PS.BINDING,source='independently authored synthetic measured seat bearing and contact limits; no production permission',actor=actor,chair=chair,skeleton_sha256=base['skeleton_sha256'],chair_yaw_deg=base['yaw_deg'],chair_friction=base['surfaces'][1]['friction'],seat_anchor_m=base['seat_anchor_m'],sole_anchors_m=base['sole_anchors_m'],stand_root_m=base['stand_root_m'],lean_end_i=native_rise[0]*10+150 if native_rise else None,lean_deg=base['lean_deg'],breath=base['breath'],normal_capacity_N=base['normal_capacity_N'],initial_min_seat_bw=base['initial_min_seat_bw'])
        floor=copy.deepcopy(base['surfaces'][0]);floor.pop('id');L=dict(objects=[dict(id=world['id'],static=True,p=transform['p'],q=transform['q'])],surfaces={ground:floor},people={actor:dict(skeleton=name,at=[base['seat_anchor_m'][0],base['seat_anchor_m'][2]],surface=ground,facing=base['yaw_deg'],posture='sitting')},things={chair:dict(shape=dict(kind='box',size=size),mass=dict(value=10,source='explicit synthetic fixed chair fixture'),at=dict(surface=ground,p=[float(world_center[0]),float(world_center[2])]))},requests={},seat_support=binding)
        return p,L,path
    def test_two_source_seated_rises_and_camera(self):
        for k in range(2):
            p,L,path=self.fixture(k);stage=ST.from_plan(p,L);self.assertFalse(ST.problems(stage),stage['unresolved']);m,c,r=S.solve_bundle(stage,{stage['people'][0]['skeleton']:str(path)})
            self.assertTrue(m is not None and c is not None,r)
            self.assertTrue(m['solver']['supported_posture_report']['usable'])
            self.assertFalse(m['solver']['supported_posture_report']['strict_f3_failures'])
            self.assertTrue(m['unknown']);self.assertEqual(m['parents']['stage'],S.stage_sha(stage))
            self.assertEqual({o['id'] for o in m['objects']},{'world',p['props'][0]['id']})
    def test_actual_registered_factory(self):
        from studio import project_factory as F
        from f6_motion_worker import runner,row,artifact
        p,L,path=self.fixture(0);home=path.parent
        def put(name,b):
            f=home/name;f.write_bytes(b if type(b) is bytes else W.canon(b));return dict(path=str(f),sha256=W.sha(f.read_bytes()))
        source=put('story.txt',' '.join(u['text'] for u in p['source']['units']).encode())
        plan=put('plan.json',W.canon(p));layout=put('layout.json',dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source='authored independent numeric chair/seat/floor geometry',plan_sha256=plan['sha256'],plan_semantic_sha256=p['plan_sha256'],layout=L))
        spec=dict(format=F.FORMAT,name='seated-source-diagnostic',source=dict(format='typed-text',ref=source),plan=plan,metric_layout=layout,skeletons={'tall':dict(rig=dict(path=str(path),sha256=W.sha(path.read_bytes())))},fps=[24,48,60],width=160,height=120,sensor_width_mm=36.)
        b=F.canon(spec);f=F.create(b,F.sha(b),home);proj=f['project'];cut=next(i for i,x in enumerate(proj['stages']) if x['id']=='camera');proj['stages']=proj['stages'][:cut+1];project=home/'project.json';project.write_bytes(F.canon(proj))
        proc,report,m=runner(project,home/'out')
        for sid in ('metric-layout','stage','motion','camera'):
            self.assertIn(row(report,sid)['state'],('RAN','CURRENT'),(sid,row(report,sid),proc.stdout[-1000:],proc.stderr[-1200:],((home/'out'/'logs'/f'{sid}.log').read_text()[-2500:] if (home/'out'/'logs'/f'{sid}.log').exists() else '')))
        M=artifact(home/'out',m,'motion');self.assertTrue(M['solver']['supported_posture_report']['usable']);self.assertTrue(report['release']['blocked'])
    def test_world_actual_seat_release_state(self):
        from world import plan_world as PW
        from f6_plan_world import compile
        p,L,path=self.fixture(0);stage=ST.from_plan(p,L);M,why=S.solve(stage,{stage['people'][0]['skeleton']:str(path)});self.assertIsNotNone(M,why)
        who=p['characters'][0]['id'];chair=p['props'][0]['id'];n=stage['samples_n'];end=n-1
        d=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(stage)),actors={who:[dict(i=[0,end],condition='healthy',intent='independently authored sit and rise',attention=dict(kind='point',point_m=[0.,1.,3.]),breathing=True,still_reason='seated before standing',source='test world intent fixture')]},props={chair:dict(source='explicit static chair',max_speed_mps=1.,attachments=[])},air=None)
        report=compile(p,stage,d,M,diagnostic=True)
        self.assertIsNotNone(report['actor_state_plan'],report['unresolved'])
        states=report['actor_state_plan']['cast'][0]['states']
        self.assertEqual(states[0]['posture'],'seated');self.assertEqual(states[-1]['posture'],'standing')
        last=M['solver']['supported_posture_report']['seat_last_touch_i'];self.assertEqual(next(x for x in states if x['i'][0]<=last<=x['i'][1])['posture'],'seated')
        if last+1<stage['supported_posture']['spec']['phases']['rise_end_i']:self.assertEqual(next(x for x in states if x['i'][0]<=last+1<=x['i'][1])['posture'],'moving')
        self.assertFalse(report['production_eligible'] if 'production_eligible' in report else not report['production_blocking'])
    def test_supported_seated_idle(self):
        p,L,path=self.fixture(1,'seated_idle');stage=ST.from_plan(p,L);self.assertFalse(ST.problems(stage),stage['unresolved']);m,r=S.solve(stage,{stage['people'][0]['skeleton']:str(path)})
        self.assertIsNotNone(m,r);self.assertEqual(m['solver']['supported_posture_report']['seat_last_touch_i'],m['samples_n']-1)
    def test_no_geometry_or_wrong_source_refused(self):
        p,L,path=self.fixture(0)
        for mutation in ('missing','foreign','wrong_anchor','wrong_phase','stale_rig'):
            x=copy.deepcopy(L)
            if mutation=='missing':x.pop('seat_support')
            elif mutation=='foreign':x['seat_support']['chair']='bench'
            elif mutation=='wrong_anchor':x['seat_support']['seat_anchor_m'][0]+=.1
            elif mutation=='wrong_phase':x['seat_support']['lean_end_i']=0
            else:x['seat_support']['skeleton_sha256']='0'*64
            stage=ST.from_plan(p,x);m,r=S.solve(stage,{stage['people'][0]['skeleton']:str(path)});self.assertIsNone(m,(mutation,r))
if __name__=='__main__':unittest.main(verbosity=2)
