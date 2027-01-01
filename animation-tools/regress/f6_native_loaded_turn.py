"""Actual source-derived articulated loaded turn candidate, no media.
Synthetic independent metric geometry and material parcel calibration only.
"""
import sys,math,copy,tempfile,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f6_loaded_turn_author import fixture
from f6_supported_acquisition import setup as legacy_setup
import f6_hand_continuity as HC
from unittest.mock import patch
def setup(k,candidate,root):
    orig=HC.stage_for
    def diagnostic(*a,**kw):
        s,w,side=orig(*a,**kw)
        # This geometry fixture deliberately changes source timeline/actor
        # actions. Do not retain stale source continuity claims.
        for p in s['people']:p.pop('source_living',None)
        if k in (2,3):
            name='medium' if k==2 else 'tall';s['people'][0]['skeleton']=name
            ratio=(medium if k==2 else tall)['height']/small['height']
            sh=s['things'][0]['shape'];sh['radius']*=ratio;sh['height']*=ratio
        return s,w,side
    # Distinct independently specified adult fixture morphology, not a
    # mutation of the earlier failing small source calibration.
    tall=F.F.BODIES['tall'];small=F.F.BODIES['small'];medium={key:.8*tall[key]+.2*small[key] for key in tall};medium['height']=1.65
    with patch.object(HC,'stage_for',diagnostic),patch.dict(F.F.BODIES,{'medium':medium}):return legacy_setup(min(k,1),candidate,root)
from f5_prop_handoff import layout
import f6_motion as F
from motion import native_loaded_turn as N,worker as W,loaded_turn_author as AU
from plan import loaded_turn_source as LS
from world import rigid_angular as A,prop_transport as PT,body_parcels as BP
from f6_loaded_navigation import rect

def body_model(sk,who,rig):
    # Independently calibrated synthetic parcel model on every capsule,
    # major body-segment mass fractions distributed through actual local
    # capsule volumes. Not a real measured human or production authority.
    shares={}
    for (kind,a,z),mass in zip(F.S.SEGMENTS,F.S.SHARE):
        if kind=='head_neck':shares.update(head=float(mass*.82),neck=float(mass*.18))
        elif kind=='trunk':shares.update(torso=float(mass*.78),pelvis=float(mass*.22))
        else:
            side=a[0]
            if kind=='upper_arm':shares[side+'upperarm']=float(mass)
            elif kind=='hand':
                shares[side+'hand']=float(mass*.65)
                for f in F.SK.FINGERS:
                    for j in (1,2,3):shares[side+f+str(j)]=float(mass*.35/15)
            elif kind=='foot':shares[side+'foot']=float(mass*.85);shares[side+'toes']=float(mass*.15)
            else:shares[side+('shin' if kind=='shank' else kind)]=float(mass)
    mass=sk.data['mass_kg'];assert set(shares)==set(sk.parts),(set(sk.parts)-set(shares),set(shares)-set(sk.parts))
    vals={}
    for k,part in sk.parts.items():
        c=(np.array(part['a'])+part['b'])/2;radius=part['radius']*.35
        vals[k]=[dict(local_m=(c+sign*axis*radius).tolist(),mass_kg=float(mass*shares[k]/6)) for axis in np.eye(3) for sign in (-1,1)]
    return dict(format=BP.FORMAT,actor=who,rig_sha256=W.sha(Path(rig).read_bytes()),mass_kg=mass,evidence=dict(kind='synthetic-fixture',sha256='d'*64),parcels=vals)

def source(k,root):
    _,_,p=fixture(k);w,why=LS.witness(p,'a02');assert w,why;who,obj=w['actor'],w['target'];src=w['source_support'];dst=w['destination_support']
    st,rig=setup(k,np.zeros(3),root);rig=Path(rig);sk=F.SK.load(rig);l=layout(p);key=st['people'][0]['skeleton'];l['people'][who]['skeleton']=key;ground=l['people'][who]['surface']
    t=st['things'][0];l['things'][obj].update(shape=t['shape'],at=t['at']);l['objects'] += [dict(id=k,static=True,p=[0,0,0],q=[1,0,0,0]) for k in (src,dst)]
    top=next(x for x in st['surfaces'] if x['id']=='table_top');src_y=top['local'][0][1];r=next(x for x in st['requests'] if x['verb']=='grab')['params']['supported_contact']
    height=.035 if k==0 else .025;a=np.array([0.,src_y+height,0.]);offset=np.array([t['at']['p'][0],0.,t['at']['p'][1]]);turn=.22 if k==0 else -.20
    mid=a+[0,0,.18 if k in (0,3) else .14];end=mid+A.rotation(turn)@np.array([0.,0.,.20 if k in (0,3) else .16]);prop_end=end+A.rotation(turn)@offset
    # Exact source goal bearing lies within the independently authored
    # destination support, beyond the last planted holder centre.
    target=(end+A.rotation(turn)@np.array([0.,0.,offset[2]]))[[0,2]]
    world=F.S.World(dict(objects=l['objects'],surfaces=[dict(id=k,**v) for k,v in l['surfaces'].items()]+[dict(top,object=src)],things=[]));thing=F.S.Thing(world,dict(id=obj,**l['things'][obj]));g=[dict(id=i,vertices=v) for i,v in thing.surfaces()]
    # A finite destination plate covering only intended material base and
    # exact toward-bearing point. All actor collision checks remain active.
    rad=thing.rc+.012;local=np.array([[min(offset[0],0.)-rad,0,offset[2]-rad],[min(offset[0],0.)-rad,0,offset[2]+rad],[max(offset[0],0.)+rad,0,offset[2]+rad],[max(offset[0],0.)+rad,0,offset[2]-rad]])
    plate=local@A.rotation(turn).T+np.array([end[0],src_y,end[2]])
    l['supported_surfaces']={src:dict(id='table_top',object=src,local=top['local'],friction=top['friction'],source='independently authored fixture source'),dst:dict(id='destination_top',object=dst,local=plate.tolist(),friction=top['friction'],source='independently authored fixture destination')}
    l['requests'][w['grip']]=dict(params=dict(supported_contact=r))
    mass=thing.mass;parcels=[];i=0
    for sx in (-1,1):
      for sy in (-1,1):
       for sz in (-1,1):
        parcels.append(dict(id=str(i),mass_kg=float(mass/8),local_m=[float(sx*thing.rc*.25),float(thing.h*(.5+sy*.2)),float(sz*thing.rc*.25)]));i+=1
    pp=np.asarray([x['local_m'] for x in parcels]);mm=np.asarray([x['mass_kg'] for x in parcels]);C=mm@pp/mass;d=pp-C;I=np.sum(mm[:,None,None]*(A.norm(d)[:,None,None]**2*np.eye(3)-np.einsum('ni,nj->nij',d,d)),0)
    cal=dict(format=A.CAL,object=obj,geometry_sha256=A.digest(g),mass_kg=mass,com_local_m=C.tolist(),inertia_local_kg_m2=I.tolist(),mass_distribution=parcels,evidence=dict(kind='synthetic-fixture',sha256='a'*64),max_angular_speed_rad_s=3.,max_angular_accel_rad_s2=12.)
    linear=dict(format=PT.CAL,evidence=dict(kind='synthetic',source='independent numeric fixture',sha256='b'*64),object_mass_kg=mass,object_com_m=C.tolist(),geometry_sha256=PT.geom_sha(thing.surfaces()),holder_mass_kg=sk.data['mass_kg'],skeleton_sha256=W.sha(rig.read_bytes()),material_mu=.65,digit_normal_capacity_N={d:20. for d in PT.DIGITS},ground_normal_capacity_N={'L':1000.,'R':1000.},source_support_capacity_N=30.,destination_support_capacity_N=30.)
    l['requests'][w['lift']]=dict(params=dict(lift_height_m=height,angular_calibration_sha256=A.digest(cal),load_calibration=linear));l['requests'][w['put_down']]=dict(params=dict(destination_surface='destination_top',destination_xz=prop_end[[0,2]].tolist()))
    T=p['timing']['actions'][w['grip']];aa,bb=[x*10 for x in T['f']];e=T['effect']*10;l['requests'][w['grip']]['motion_phases']=dict(approach=[aa,aa+10],close=[aa+10,e],hold=[e,bb])
    T=p['timing']['actions'][w['release']];aa,bb=[x*10 for x in T['f']];e=T['effect']*10;l['requests'][w['release']]=dict(motion_phases=dict(open=[aa,e],withdraw=[e,bb]))
    legs=[dict(action=x['action'],from_m=u.tolist(),to_m=v.tolist(),yaw_from_rad=q,yaw_to_rad=r) for x,u,v,q,r in zip(w['sublegs'],(a,mid,mid),(mid,mid,end),(0.,0.,turn),(0.,turn,turn))]
    intent=dict(format=AU.FORMAT,authority='INDEPENDENT_METRIC_DRAFT_UNVERIFIED',plan_sha256=A.digest(p),layout_sha256=A.digest(l),rig_sha256={key:W.sha(rig.read_bytes())},source_witness_sha256=A.digest(w),geometry_sha256=A.digest(g),calibration_sha256=A.digest(cal),reach=w['reach'],actor=who,object=obj,ground_surface=ground,object_origin_in_holder_m=offset.tolist(),turn_target_xz=target.tolist(),clearance_m=.01,corridors={'hall':dict(polygon_xz=rect(-2,-2,2,2),source_ref='independent metric fixture route')},excluded_regions={},sublegs=legs)
    body=body_model(sk,who,rig);feet={x['action']:('L' if k==0 else 'R') for x in w['sublegs'] if x['kind']=='translate'}
    stage=N.stage(p,l,{key:rig},g,cal,intent,feet,body)
    return stage,rig,p,l,w


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.temp=tempfile.TemporaryDirectory();c.root=Path(c.temp.name);c.controls=[]
        # Source-right cup, independent source-left box adult, and the
        # original divergent small body. The latter must remain blocked.
        for k in (0,3,1):
            h=c.root/str(k);h.mkdir();stage,rig,p,l,w=source(k,h)
            assert not F.ST.problems(stage), F.ST.problems(stage)
            M,why=F.S.solve(stage,{stage['people'][0]['skeleton']:rig})
            print('actual native source',k,'PASS' if M is not None else why,flush=True)
            c.controls.append((k,h,stage,rig,p,l,w,M,why))
    @classmethod
    def tearDownClass(c):c.temp.cleanup()
    def test_two_actual_source_native_angular_loads_and_planted_support(self):
        for k,h,s,rig,p,l,w,m,why in self.controls[:2]:
            self.assertIsNotNone(m,why);self.assertEqual(m['solver']['independent_native_checks']['failed'],0);self.assertTrue(m['solver']['diagnostic_only'])
            who,obj=w['actor'],w['target'];g=next(v for v in m['supported_grips'].values() if v['object']==obj);tr=g['transport'];self.assertEqual(g['side'],w['hand'][0]);self.assertEqual(tr['format'],'supported-angular-transport-1')
            self.assertEqual([v['source_action'] for v in tr['angular']['sublegs']],[v['action'] for v in w['sublegs']])
            load=m['things'][obj]['transport_load_track'];tau=np.asarray([v['hand_torque_Nm'] for v in load]);reaction=np.asarray([v['reaction_torque_Nm'] for v in load]);self.assertGreater(float(np.linalg.norm(tau,axis=1).max()),0.);self.assertTrue(np.array_equal(tau,-reaction))
            o=next(v for v in m['objects'] if v['id']==obj);self.assertFalse(o['static']);self.assertFalse(np.allclose(o['transforms'][0]['q'],o['transforms'][-1]['q']))
            obs=F.temporal.Motion(m,h);worst=0.
            for c,a,b in F.support.ground_claims(obs):
                if a['actor']!=who or c['mode']!='plant' or a.get('patch') not in ('Lsole','Rsole'):continue
                q=obs.place(who,obs.patch(who,a['patch']),obs.patch(who,a['patch'])['points'])[c['i']['hold'][0]:c['i']['hold'][1]+1]
                worst=max(worst,float(np.max(np.linalg.norm(q-q[0],axis=-1))))
            self.assertLess(worst,F.support.DRIFT[0]);print('actual sole drift mm',k,worst*1000,flush=True)
            self.assertTrue(any(v['action']=='prop_turn' for v in m['state'][who]))
            clock=F.MotionClock.from_motion(m)
            for fps in (24,48,60):self.assertEqual(len(clock.full_export(fps)),int(p['seconds']*fps))
            # Without the explicit source+metric+body candidate there is
            # still no native loaded-turn execution route.
            self.assertTrue(F.ST.problems(F.ST.from_plan(p,l)))
    def test_small_layout_collision_and_forged_stage_remain_blocked(self):
        k,h,s,rig,p,l,w,m,why=self.controls[-1];self.assertIsNone(m);self.assertTrue(any(v.get('surface')=='table_top' and v.get('joint')=='Lhip' for v in why),why)
        k,h,s,rig,p,l,w,m,why=self.controls[0];q=copy.deepcopy(s);leg=next(v for v in q['requests'] if v['verb']=='prop_route_leg');leg['params']['leg']['yaw_to_rad']+=.01
        result,refused=F.S.solve(q,{s['people'][0]['skeleton']:rig});self.assertIsNone(result);self.assertTrue(refused)
    def test_actual_native_torque_forgery_and_body_calibration_refused(self):
        from gates import prop_transport_gate as PTG
        # The actual native motion from the positive source, not a fixture
        # torque report: change only its equal/opposite torque ledger.
        _,h,s,rig,p,l,w,m,why=self.controls[0];q=copy.deepcopy(m);obj=w['target'];who=w['actor'];rec=next(iter(q['supported_grips'].values()));idx=rec['transport']['phases']['carry'][0]
        q['things'][obj]['transport_load_track'][idx]['hand_torque_Nm'][0]+=1.
        obs=F.temporal.Motion(q,h);K=F.support.Contacts(obs);grip=next(x for x in q['contacts'] if x['mode']=='grip')
        with self.assertRaisesRegex(ValueError,'native angular torque'):PTG.verify(obs,K,grip,rec,support=F.support)
        cal=copy.deepcopy(rec['transport']['angular']['body_calibration']);cal['parcels'].pop('head')
        with self.assertRaises(ValueError):BP.validate(cal,obs.skeleton[who],m['skeletons'][who]['sha256'],who)
if __name__=='__main__':unittest.main(verbosity=2)
