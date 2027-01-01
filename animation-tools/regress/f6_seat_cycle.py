"""Exact source stood→sat→rose cycle on calibrated named seat, numerical only."""
import copy,sys,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'motion'),str(ROOT/'regress')]
from f6_seat_down_source import fixture as down_fixture,F
from plan import planner,story
from motion import posture_stage as PS,stage as ST,solve as S,supported_posture as SP

def fixture(root,k,calibrated=True):
    _,L,path,_=down_fixture(root,k)
    txt=('A guard waits by a stool in a corridor. The guard sits down on the stool. The guard waits. The guard rises.' if k==0 else 'A cook waits beside a bench in a kitchen. The cook sits down on the bench. The cook waits. The cook stands up.')
    P=planner.make(story.text_source(txt,'typed story'),seconds=8,delivery_rates=(24,48,60));assert not P['unresolved'],P['unresolved']
    a=next(v for v in P['actions'] if v['verb']=='sit');r=next(v for v in P['actions'] if v['verb']=='rise')
    t=P['timing']['actions'];b=L['seat_support'];b.update(format=PS.CYCLE_BINDING,plan_sha256=P['plan_sha256'],source_action=a['id'],rise_action=r['id'],lean_end_i=t[a['id']]['effect']*10,rise_effect_i=t[r['id']]['effect']*10)
    # Exact source action window supplies time; independent fixture chooses
    # a finite lean/load-unload subphase. No source effects are moved.
    b['rise_lean_end_i']=t[r['id']]['f'][0]*10+(b['rise_effect_i']-t[r['id']]['f'][0]*10)//3
    if not calibrated:return P,L,path,a,r
    # Feet calibrated closer to seat for actual unloaded rise; old farther
    # anchors retained as a fault below. Exact same standing/seat actor geometry.
    delta=.035 if k==0 else .025
    angle=np.deg2rad(b['chair_yaw_deg']);shift=np.array([np.sin(angle),0.,np.cos(angle)])*delta
    b['stand_root_m']=(np.asarray(b['stand_root_m'])-shift).tolist()
    L['people'][a['actor']]['at']=np.asarray(b['stand_root_m'])[[0,2]].tolist()
    for side in 'LR':b['sole_anchors_m'][side]=(np.asarray(b['sole_anchors_m'][side])-shift).tolist()
    # A higher measured bearing top gives the actor sufficient ankle range.
    rise=.08 if k==0 else .06
    b['seat_anchor_m'][1]+=rise
    L['things'][a['target']]['shape']['size'][1]+=rise
    if k==1:
        # Independent shallow bench top: remove only forward edge outside
        # the pelvis bearing patch, retain a finite measured support.
        trim=.024;seat=L['things'][a['target']];seat['shape']['size'][2]-=trim;seat['at']['p']=(np.asarray(seat['at']['p'])-np.array([np.sin(angle),np.cos(angle)])*trim/2).tolist()
    return P,L,path,a,r

class Tests(unittest.TestCase):
    def test_two_actual_source_complete_seat_cycles(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d)/str(k);h.mkdir();P,L,path,a,r=fixture(h,k);s=ST.from_plan(P,L);self.assertFalse(ST.problems(s),ST.problems(s));M,why=S.solve(s,{s['people'][0]['skeleton']:str(path)})
                print('actual seat cycle',k,'PASS' if M else why,flush=True);self.assertIsNotNone(M,why);q=M['solver']['supported_posture_report'];self.assertTrue(q['usable']);self.assertFalse(q['strict_f3_failures']);self.assertFalse(q['production_approved'])
                ph=s['supported_posture']['spec']['phases'];self.assertEqual(q['seat_bearing_start_i'],ph['seat_touch_i']);self.assertEqual(q['seat_load_end_i'],ph['lean_end_i']);self.assertEqual(q['stand_effect_i'],ph['rise_end_i'])
                load=q['provisional_loads'];self.assertTrue(all(v['seat_N']==0 for v in load[:ph['seat_touch_i']]));self.assertGreater(load[ph['settle_end_i']]['seat_N'],0);self.assertTrue(all(v['seat_N']==0 for v in load[ph['lean_end_i']:]))
                obs=F.temporal.Motion(M,h);who=a['actor'];pelvis=obs.joint(who,'pelvis');self.assertGreater(float(pelvis[0,1]-pelvis[ph['seat_touch_i'],1]),.03);self.assertAlmostEqual(float(pelvis[0,1]-pelvis[ph['seat_touch_i'],1]),float(s['supported_posture']['spec']['stand_root_m'][1]-s['supported_posture']['spec']['seat_anchor_m'][1]+SP.SK.load(path).patches['seat_bottom']['center'][1]),delta=.001);self.assertLess(float(np.linalg.norm(pelvis[0]-pelvis[ph['rise_end_i']])),.001)
                for side in 'LR':
                    patch=obs.patch(who,side+'sole');q0=obs.place(who,patch,patch['points']);self.assertLess(float(np.linalg.norm(q0-q0[0],axis=2).max()),F.support.DRIFT[0])
                for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(M).full_export(fps)),8*fps)
                from world import plan_world as PW
                from f6_plan_world import compile
                chair=a['target'];end=s['samples_n']-1;D=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(P)),stage_sha256=PW.raw_sha(PW.canon(s)),actors={who:[dict(i=[0,end],condition='healthy',intent='source seated cycle',attention=dict(kind='point',point_m=[0.,1.,3.]),breathing=True,still_reason='standing or seated at source hold',source='numeric fixture')]},props={chair:dict(source='explicit fixed seat',max_speed_mps=1.,attachments=[])},air=None)
                w=compile(P,s,D,M,diagnostic=True);self.assertIsNotNone(w['actor_state_plan'],w['unresolved'])
                rows=w['actor_state_plan']['cast'][0]['states']
                for i,posture in ((0,'standing'),(ph['seat_touch_i'],'seated'),(ph['lean_end_i'],'moving'),(ph['rise_end_i'],'standing')):
                    self.assertEqual(next(v['posture'] for v in rows if v['i'][0]<=i<=v['i'][1]),posture)
                from motion import seat_cycle_record as SCR
                self.assertEqual(SCR.measure(M,s['supported_posture']['spec'],h)['status'],'PROVISIONAL_NUMERIC_SEAT_CYCLE')
                tampered=copy.deepcopy(M);tampered['solver']['supported_posture_report']['provisional_loads'][ph['lean_end_i']]['seat_N']=10.
                with self.assertRaises(ValueError):SCR.measure(tampered,s['supported_posture']['spec'],h)

    def test_original_farther_foot_geometry_refused_after_actual_unload(self):
        with tempfile.TemporaryDirectory() as d:
            P,L,path,a,r=fixture(Path(d),0,calibrated=False);s=ST.from_plan(P,L)
            M,why=S.solve(s,{s['people'][0]['skeleton']:str(path)})
            self.assertIsNone(M,why);self.assertTrue(any('support wrench not possible' in v['why'] for v in why),why)
    def test_stale_and_wrong_source_cycle_refused(self):
        with tempfile.TemporaryDirectory() as d:
            P,L,path,a,r=fixture(Path(d),0);s=ST.from_plan(P,L)
            for key,val in (('rise_action',a['id']),('rise_effect_i',0),('rise_lean_end_i',0),('plan_sha256','0'*64),('chair','foreign')):
                q=copy.deepcopy(L);q['seat_support'][key]=val;M,why=S.solve(ST.from_plan(P,q),{s['people'][0]['skeleton']:str(path)});self.assertIsNone(M,(key,why))
if __name__=='__main__':unittest.main()
