"""Actual source-driven single-foot raised step onto finite calibrated solid.
No media, no rendering, two unrelated stories/body sizes/facing and floors.
"""
import sys,copy,tempfile,unittest,hashlib
from pathlib import Path
import numpy as np
import f6_motion as F
from motion import elevated_step as ES,stage as ST,solve as S
def fixture(root,k):
    name='tall' if k==0 else 'small';txt=('A gardener waits by a stone step in a garden. The gardener steps up onto the step.' if k==0 else 'A clerk waits beside a stair in a hall. The clerk steps up onto the stair.')
    p=F.planner.make(F.story.text_source(txt),seconds=5,delivery_rates=(24,48,60));assert not p['unresolved'],p['unresolved'];who=p['characters'][0]['id'];a=next(q for q in p['actions'] if q['verb']=='step');floor=p['opening']['people'][who]['support'];dst=a['target'];body=F.F.BODIES[name];offsets=F.F.offsets(body);widths=F.F.widths(body);r=widths['foot']/2
    envelope={}
    for side in 'LR':
        for part in ('foot','toes'):
            aa=np.array(offsets[side+'heel'] if part=='foot' else [0.,0.,0.],float);bb=np.array(offsets[side+'ball'] if part=='foot' else offsets[side+'toe'],float);aa[1]+=r;bb[1]+=r
            envelope[side+part]=dict(a_m=aa.tolist(),b_m=bb.tolist(),radius_m=r,evidence=dict(kind='synthetic',source='explicit fixture material envelope at bearing plane, not actual owner calibration',sha256='c'*64))
    sd=F.SK.build(dict(character='fixture-'+name,id='fixture-sheet-'+name,version=1,fixture=True,height=body['height'],offsets=offsets,widths=widths,foot_envelopes=envelope),'0'*64);sd['mass_kg']=70 if k==0 else 48;rig=str(root/(name+'.json'));F.SK.save(sd,rig);sk=F.SK.load(rig)
    yaw=0. if k==0 else 90.;rot=F.SK.root_matrix(yaw);tr=np.array([0.,0.,0.] if k==0 else [2.,.18,-1.]);q=F.SK.to_quaternion(rot)
    x=abs(sk.offset['Lhip'][0]);side='R' if k==0 else 'L';height=.075 if k==0 else .052;start_z=-.24 if k==0 else -.12;end_z=.10 if k==0 else .055
    def surf(y,z0,z1):return [[-.8,y,z0],[-.8,y,z1],[.8,y,z1],[.8,y,z0]]
    a0=rot@np.array([0.,0.,start_z])+tr;target=(rot@np.array([x if side=='L' else -x,height,end_z])+tr).tolist()
    L=dict(people={who:dict(skeleton=name,at=a0[[0,2]].tolist(),surface=floor,facing=yaw)},objects=[dict(id='lower',static=True,p=tr.tolist(),q=q),dict(id='upper',static=True,p=tr.tolist(),q=q)],
        surfaces={floor:dict(object='lower',local=surf(0.,-1.5,0.),friction=dict(value=.8,source='synthetic fixture')),dst:dict(object='upper',local=surf(height,0.,1.),friction=dict(value=.7,source='synthetic fixture'))},requests={a['id']:dict(params=dict(elevated_step=dict(format=ES.FORMAT,plan_sha256=p['plan_sha256'],rig_sha256=hashlib.sha256(Path(rig).read_bytes()).hexdigest(),action=a['id'],actor=who,source_surface=floor,destination_surface=dst,foot=side,sole_center_m=target,base_local_y=0.,normal_capacity_N={side:(70 if k==0 else 48)*20. for side in 'LR'},min_upper_load_bw=.05,evidence=dict(kind='synthetic-fixture',sha256='f'*64,description='independent finite solid step metric fixture'))))})
    return p,L,rig,a
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[]
        for k in (0,1):
            h=c.root/str(k);h.mkdir();p,L,rig,a=fixture(h,k);stage=ST.from_plan(p,L);assert not ST.problems(stage),ST.problems(stage)
            m,r=S.solve(stage,{stage['people'][0]['skeleton']:rig});print('actual elevated step',k,'PASS' if m is not None else r,flush=True);c.controls.append((h,p,L,rig,a,stage,m,r))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_two_source_elevations(self):
        for h,p,L,rig,a,s,m,r in self.controls:
            self.assertIsNotNone(m,r);w=a['actor'];step=next(x for x in s['requests'] if x['id']==a['id']);metric=step['params']['elevated_step'];side=metric['foot'];other='L' if side=='R' else 'R';obs=F.temporal.Motion(m,h)
            self.assertEqual(m['solver']['independent_native_checks']['failed'],0);force=m['solver']['elevated_step_witness'][a['id']];self.assertEqual(force['status'],'PROVISIONAL_NUMERIC_WRENCH');self.assertFalse(force['production_eligible']);self.assertGreater(force['loads'][-1]['upper_N'],0.)
            self.assertTrue(any(c['a'].get('patch')==side+'sole' and c['mode']=='plant' and c['b']['surface']==metric['destination_surface'] for c in m['contacts']))
            self.assertTrue(any(c['a'].get('patch')==other+'sole' and c['mode']=='plant' and c['i']['hold']==[0,m['samples_n']-1] for c in m['contacts']))
            patch=obs.patch(w,side+'sole');q=obs.place(w,patch,[np.mean(patch["points"],axis=0)]);land=step['phases']['swing'][1];self.assertLess(float(np.linalg.norm(q[land,0]-metric['sole_center_m'])),.001)
            self.assertLess(float(np.linalg.norm(q[land:]-q[land],axis=2).max()),F.support.DRIFT[0])
            self.assertTrue(any(s['id'].startswith(metric['destination_surface']+'_wall') for s in m['surfaces']));K=F.support.Contacts(obs);self.assertIn('upper',K.solids)
            print('actual elevated step',w,'upper height',metric['sole_center_m'][1]-s['objects'][0]['p'][1],'land',land,'terminal upper N',force['loads'][-1]['upper_N'],'F3 reviews',m['solver']['independent_native_checks']['review'],flush=True)
            for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(m).full_export(fps)),5*fps)
    def test_world_state_is_one_step_not_walk_cycle(self):
        from world import plan_world as PW
        from f6_plan_world import compile
        for h,p,L,rig,a,s,m,r in self.controls:
            w=a['actor'];end=s['samples_n']-1;step=next(x for x in s['requests'] if x['id']==a['id']);lift,land=step['phases']['swing']
            d=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(s)),actors={w:[dict(i=[0,end],condition='healthy',intent='independent one-foot elevated step source',attention=dict(kind='point',point_m=[0.,1.,3.]),breathing=True,still_reason='standing before and after exact step',source='numeric directive fixture')]},props={},air=None)
            report=compile(p,s,d,m,diagnostic=True);self.assertIsNotNone(report['actor_state_plan'],report['unresolved']);q=report['actor_state_plan']['cast'][0]['states']
            self.assertFalse(any(v['action']=='walk' for v in q));self.assertTrue(any(v['action']=='elevated_step' for v in q))
            self.assertEqual(next(v for v in q if v['i'][0]<=lift<=v['i'][1])['posture'],'moving');self.assertEqual(next(v for v in q if v['i'][0]<=land<=v['i'][1])['posture'],'standing')
    def test_wrong_stale_geometry_and_source_refused(self):
        h,p,L,rig,a,s,m,r=self.controls[0]
        for op in ('missing','stale','stale_rig','wrong_surface','wrong_height','outside','base','overload'):
            q=copy.deepcopy(L);ex=q['requests'][a['id']];x=ex['params']['elevated_step']
            if op=='missing':ex.pop('params')
            elif op=='stale':x['plan_sha256']='0'*64
            elif op=='stale_rig':x['rig_sha256']='0'*64
            elif op=='wrong_surface':x['destination_surface']='nope'
            elif op=='wrong_height':x['sole_center_m'][1]+=.2
            elif op=='outside':x['sole_center_m'][2]+=2
            elif op=='overload':x['normal_capacity_N']={'L':1.,'R':1.}
            else:x['base_local_y']-=.2
            m,r=S.solve(ST.from_plan(p,q),{s['people'][0]['skeleton']:rig});self.assertIsNone(m,(op,r))
        olddir=h/'old';olddir.mkdir();old=F.numeric_skeleton(olddir,'tall');m,r=S.solve(s,{'tall':old});self.assertIsNone(m);self.assertTrue(any('material' in x['why'] for x in r),r)
    def test_actual_closed_step_penetration_is_caught(self):
        h,p,L,rig,a,s,m,r=self.controls[0];q=copy.deepcopy(m)
        next(v for v in q['objects'] if v['id']=='upper')['transforms'][0]['p'][1]+=.02
        self.assertTrue(any(v['rule']=='SUP-02' and v['verdict']=='FAIL' for v in F.support.check(q,base=h)))
if __name__=='__main__':unittest.main(verbosity=2)
