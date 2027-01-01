"""Two actual source-informed native seat-downs; synthetic calibrated contact.
No media or provider. Source timing remains exact; unsupported geometry fails.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'motion'),str(ROOT/'regress')]
from plan import planner,story,schema
from motion import stage as ST,solve as S,posture_stage as PS,supported_posture as SP
from f6_supported_posture import fixture as anatomy
import f6_motion as F

def fixture(root,k):
    name=('tall','small')[k];_,base,path=anatomy(root,name,'sit_to_stand')
    txt=('A guard waits by a stool in a corridor. The guard sits down on the stool.' if k==0 else 'A cook waits beside a bench in a kitchen. The cook sits down on the bench.')
    p=planner.make(story.text_source(txt,'typed story'),seconds=5,delivery_rates=(24,48,60));assert not p['unresolved'],p['unresolved']
    who=p['characters'][0]['id'];chair=p['props'][0]['id'];ground=p['opening']['people'][who]['support'];action=next(a for a in p['actions'] if a['verb']=='sit');T=p['timing']['actions'][action['id']]
    world=base['objects'][0];transform=world['transforms'][0];chair_local=np.array(base['surfaces'][1]['local']);center=chair_local.mean(axis=0);center[1]=0;world_center=PS.rotation(transform['q'])@center+transform['p'];size=[float(np.ptp(chair_local[:,0])),float(chair_local[0,1]),float(np.ptp(chair_local[:,2]))]
    b=dict(format=PS.DOWN_BINDING,source='independently authored synthetic seat bearing and calibrated contact limits',actor=who,chair=chair,skeleton_sha256=base['skeleton_sha256'],chair_yaw_deg=base['yaw_deg'],chair_friction=base['surfaces'][1]['friction'],seat_anchor_m=base['seat_anchor_m'],sole_anchors_m=base['sole_anchors_m'],stand_root_m=base['stand_root_m'],lean_end_i=T['effect']*10,lean_deg=base['lean_deg'],breath=base['breath'],normal_capacity_N=base['normal_capacity_N'],initial_min_seat_bw=base['initial_min_seat_bw'],source_action=action['id'],plan_sha256=p['plan_sha256'])
    floor=copy.deepcopy(base['surfaces'][0]);floor.pop('id')
    L=dict(objects=[dict(id=world['id'],static=True,p=transform['p'],q=transform['q'])],surfaces={ground:floor},people={who:dict(skeleton=name,at=[base['stand_root_m'][0],base['stand_root_m'][2]],surface=ground,facing=base['yaw_deg'],posture='standing')},things={chair:dict(shape=dict(kind='box',size=size),mass=dict(value=10,source='explicit synthetic fixed seat fixture'),at=dict(surface=ground,p=[float(world_center[0]),float(world_center[2])]))},requests={},seat_support=b)
    return p,L,path,action
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[]
        for k in (0,1):
            h=c.root/str(k);h.mkdir();p,L,path,a=fixture(h,k);stage=ST.from_plan(p,L);assert not ST.problems(stage),ST.problems(stage)
            m,r=S.solve(stage,{stage['people'][0]['skeleton']:str(path)});print('native seat down',k,'PASS' if m is not None else r,flush=True);c.controls.append((h,p,L,path,a,stage,m,r))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_two_source_seats_and_load_transfer(self):
        for h,p,L,path,a,s,m,r in self.controls:
            self.assertIsNotNone(m,r);w=a['actor'];q=m['solver']['supported_posture_report'];self.assertFalse(q['strict_f3_failures']);self.assertEqual(m['solver']['independent_native_checks']['failed'],0)
            self.assertTrue(q['usable']);self.assertFalse(q['production_approved'])
            first=q['seat_first_touch_i'];self.assertGreater(first,s['supported_posture']['spec']['phases']['stand_end_i']);self.assertLessEqual(first,p['timing']['actions'][a['id']]['effect']*10)
            self.assertEqual(q['seat_last_touch_i'],m['samples_n']-1)
            f=q['provisional_loads'];self.assertEqual(q['seat_bearing_start_i'],p['timing']['actions'][a['id']]['effect']*10);self.assertTrue(all(x['seat_N']==0 for x in f[:q['seat_bearing_start_i']]));self.assertGreater(f[-1]['seat_N'],0.);self.assertGreater(f[0]['feet_N'],f[-1]['feet_N']);print('actual source seat',w,'measured first',first,'effect',p['timing']['actions'][a['id']]['effect']*10,'last',q['seat_last_touch_i'],'initial/final seat N',f[0]['seat_N'],f[-1]['seat_N'],'F3 reviews',q['strict_f3_reviews'],flush=True)
            obs=F.temporal.Motion(m,h);self.assertGreater(float(obs.joint(w,'pelvis')[0,1]-obs.joint(w,'pelvis')[-1,1]),.1)
            for side in 'LR':
                patch=obs.patch(w,side+'sole');pts=obs.place(w,patch,patch['points']);self.assertLess(float(np.linalg.norm(pts-pts[0],axis=2).max()),F.support.DRIFT[0])
            for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(m).full_export(fps)),5*fps)
            self.assertFalse([x for x in schema.check(p) if x['verdict']=='FAIL'])
    def test_world_actor_state_tracks_actual_seat_acquisition(self):
        from world import plan_world as PW
        from f6_plan_world import compile
        for h,p,L,path,a,s,m,r in self.controls:
            who=a['actor'];chair=a['target'];end=s['samples_n']-1
            d=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(s)),actors={who:[dict(i=[0,end],condition='healthy',intent='independently authored standing, lowering and sitting',attention=dict(kind='point',point_m=[0.,1.,3.]),breathing=True,still_reason='seated after acquisition',source='numeric world fixture')]},props={chair:dict(source='explicit fixed seat',max_speed_mps=1.,attachments=[])},air=None)
            report=compile(p,s,d,m,diagnostic=True);self.assertIsNotNone(report['actor_state_plan'],report['unresolved'])
            states=report['actor_state_plan']['cast'][0]['states'];first=m['solver']['supported_posture_report']['seat_bearing_start_i']
            self.assertEqual(states[0]['posture'],'standing');self.assertEqual(states[-1]['posture'],'seated')
            self.assertEqual(next(q for q in states if q['i'][0]<=first<=q['i'][1])['posture'],'seated')
            self.assertEqual(next(q for q in states if q['i'][0]<=first-1<=q['i'][1])['posture'],'moving')
            self.assertTrue(report['production_blocking'])
    def test_wrong_seat_timing_source_and_capacity_refused(self):
        h,p,L,path,a,s,m,r=self.controls[0];rig={s['people'][0]['skeleton']:str(path)}
        for op in ('missing','stale_source','wrong_seat','wrong_action','wrong_time','incorrect_anchor','stale_rig','overload'):
            q=copy.deepcopy(L);b=q['seat_support']
            if op=='missing':q.pop('seat_support')
            elif op=='stale_source':b['plan_sha256']='0'*64
            elif op=='wrong_seat':b['chair']='other'
            elif op=='wrong_action':b['source_action']='a01'
            elif op=='wrong_time':b['lean_end_i']-=40
            elif op=='incorrect_anchor':b['seat_anchor_m'][1]+=.3
            elif op=='stale_rig':b['skeleton_sha256']='0'*64
            elif op=='overload':
                for x in b['normal_capacity_N'].values():x['value']=1.
            m,r=S.solve(ST.from_plan(p,q),rig);self.assertIsNone(m,(op,r))
if __name__=='__main__':unittest.main(verbosity=2)
