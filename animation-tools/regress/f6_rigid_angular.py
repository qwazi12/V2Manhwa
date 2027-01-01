"""Calibrated rigid angular dynamics and independent actual observations.
Pure numerical controls, no human FK or production turn claims.
"""
import copy,math,sys,unittest
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from world import rigid_angular as A
from gates import rigid_turn_gate as K

def box(x,z,y):
    # Right-handed outward ordered convex faces.
    pts=[[-x,0,-z],[x,0,-z],[x,0,z],[-x,0,z],[-x,y,-z],[x,y,-z],[x,y,z],[-x,y,z]]
    return [dict(id=k,vertices=[pts[j] for j in ix]) for k,ix in [('bottom',[0,1,2,3]),('top',[4,7,6,5]),('left',[0,3,7,4]),('right',[1,5,6,2]),('front',[3,2,6,7]),('back',[0,4,5,1])]]
def rect(x,z,w,d,y):
    return [[x-w,y,z-d],[x-w,y,z+d],[x+w,y,z+d],[x+w,y,z-d]]
def fixture(k,hz):
    x,z,y,m=(.05,.038,.17,.3) if k==0 else (.035,.055,.12,.42);obj='wide-crate' if k==0 else 'deep-box';who='holder-a' if k==0 else 'holder-b';g=box(x,z,y)
    masses=[];i=0
    for sx in (-1,1):
      for sz in (-1,1):
       for sy in (-1,1):
        # Asymmetric interior mass distribution gives nonzero products of
        # inertia; gyroscopic torque cannot be assumed zero.
        masses.append(dict(id=str(i),mass_kg=float(m*(i+1)/36),local_m=[sx*x*.6,float(y*(.5+.3*sy)),sz*z*.7]));i+=1
    pp=np.asarray([v['local_m'] for v in masses]);mm=np.asarray([v['mass_kg'] for v in masses]);C=(pp.T@mm)/m
    I=np.zeros((3,3))
    for a,p in zip(mm,pp-C):
        I+=a*np.array([[p[1]**2+p[2]**2,-p[0]*p[1],-p[0]*p[2]],[-p[1]*p[0],p[0]**2+p[2]**2,-p[1]*p[2]],[-p[2]*p[0],-p[2]*p[1],p[0]**2+p[1]**2]])
    cal=dict(format=A.CAL,object=obj,geometry_sha256=A.digest(g),mass_kg=m,com_local_m=C.tolist(),inertia_local_kg_m2=I.tolist(),mass_distribution=masses,evidence=dict(kind='synthetic-fixture',sha256='1'*64),max_angular_speed_rad_s=3.,max_angular_accel_rad_s2=15.)
    turn=.4 if k==0 else -.5;origin=np.array([0.,.9 if k==0 else .8,0.]);mid=origin+[0,0,.03];end=mid+np.array([math.sin(turn)*.03,0,math.cos(turn)*.03]);T=hz//2
    legs=[dict(id=str(i),kind=kind,source_action='carry-1',i=[i*T,(i+1)*T],from_m=a.tolist(),to_m=b.tolist(),yaw_from_rad=u,yaw_to_rad=v) for i,(kind,a,b,u,v) in enumerate([('translate',origin,mid,0.,0.),('turn',mid,mid,0.,turn),('translate',mid,end,turn,turn)])]
    offset=np.array([.11 if k==0 else -.09,.08,.10]);s=dict(format=A.PATH,object=obj,holder=who,hz=[hz,1],samples_n=3*T+1,calibration_sha256=A.digest(cal),source_binding=dict(kind='synthetic-fixture',plan_sha256='2'*64,carry_action='carry-1',ordered_sublegs_sha256=A.digest(legs)),object_origin_in_holder_m=offset.tolist(),sublegs=legs,gravity_world_mps2=[0.,-9.81,0.],external_loads='NONE_DECLARED_DIAGNOSTIC')
    world=dict(format=K.WORLD,floor=dict(id='ground',vertices=rect(0,0,1,1,0),friction=.8),obstacles=[],coverage='NUMERIC_DECLARED_UNVERIFIED')
    caps=dict(format=K.CAP,holder=who,object=obj,calibration_sha256=A.digest(cal),world_sha256=A.digest(world),holder_mass_kg=60. if k==0 else 48.,holder_angular_evidence=dict(kind='synthetic-fixture',sha256='3'*64),grip_capacity_N={d:25. for d in ('palm','thumb','index','middle','ring','little')},grip_friction=.8,ground_capacity_N={'Lsole':1000.,'Rsole':1000.},observation_resolution=dict(position_m=1e-12,yaw_rad=1e-12,accel_limit_mps2=.02,angular_accel_limit_rad_s2=.02))
    # Independent continuous reference observation via scipy SO3, not A.trajectory.
    patches=[]
    for group,side,yc,zc in [('palm',1,.25,-.30),('thumb',-1,.50,0.),('index',1,.65,-.3),('middle',1,.65,.3),('ring',1,.25,.3)]:
        dy=y*.07;dz=z*.10;yy=y*yc;zz=z*zc
        pts=[[side*x,yy-dy,zz-dz],[side*x,yy+dy,zz-dz],[side*x,yy+dy,zz+dz],[side*x,yy-dy,zz+dz]]
        patches.append(dict(id=group,group=group,face='right' if side==1 else 'left',local_vertices=pts))
    rows=[]
    for i in range(3*T+1):
        a=min(i//T,2);u=(i-a*T)/T;L=legs[a];ease=10*u**3-15*u**4+6*u**5;dd=(60*u-180*u*u+120*u**3)/.5**2
        delta=L['yaw_to_rad']-L['yaw_from_rad'];yaw=L['yaw_from_rad']+delta*ease
        Q=Rotation.from_rotvec([0,yaw,0]).as_matrix();h=np.asarray(L['from_m'])+(np.asarray(L['to_m'])-L['from_m'])*ease;p=h+Q@offset
        mat=[dict(q,observed_vertices=(np.asarray(q['local_vertices'])@Q.T+p).tolist()) for q in patches]
        plants=[dict(patch=side,phase='fixed-base',surface='ground',observed_vertices=rect(xx,.02,.045,.20,0.)) for side,xx in [('Lsole',-.09),('Rsole',.09)]]
        rows.append(dict(i=i,object_origin_m=p.tolist(),object_rotation=Q.tolist(),holder_com_m=h.tolist(),holder_dH_dt_Nm=[0.,float(.2*delta*dd),0.],material_contacts=mat,plants=plants))
    obs=dict(format=K.FORMAT,path_sha256=A.digest(s),calibration_sha256=A.digest(cal),geometry_sha256=A.digest(g),capacity_sha256=A.digest(caps),world_sha256=A.digest(world),holder_angular_evidence_sha256='3'*64,samples=rows)
    return s,cal,g,caps,world,obs

class Tests(unittest.TestCase):
    def test_actual_two_numeric_loads_all_native_rates(self):
        for k in range(2):
            peaks=[]
            for hz in (120,240,480):
                s,c,g,b,w,o=fixture(k,hz);r=A.trajectory(s,c,g);out=K.witness(s,c,g,b,w,o)
                self.assertEqual(out['ticks'],s['samples_n']);self.assertFalse(out['source_turn_accepted']);self.assertFalse(out['native_actor_accepted'])
                self.assertGreater(out['peak_prop_torque_Nm'],0.);self.assertGreater(float(np.max(np.abs(r['torque'][:,[0,2]]))),1e-7)
                self.assertTrue(all(np.linalg.norm(np.asarray(v['prop_torque_Nm'])+v['holder_reaction_torque_about_prop_com_Nm'])<1e-10 for v in out['witnesses']))
                for fps in (24,48,60):
                    if hz%fps==0:self.assertEqual(len(r['clock'].full_export(fps)),int(fps*1.5))
                    else:
                        with self.assertRaises(ValueError):r['clock'].full_export(fps)
                peaks.append(out['peak_prop_torque_Nm'])
            self.assertLess(max(peaks)-min(peaks),1e-5)
    def test_bad_mass_tensor_and_source_order(self):
        s,c,g,b,w,o=fixture(0,120)
        for op in ('tensor','mass','outside','speed','accel','missing','nonsymmetric'):
            q=copy.deepcopy(c)
            if op=='tensor':q['inertia_local_kg_m2'][0][0]*=2
            elif op=='mass':q['mass_kg']*=2
            elif op=='outside':q['mass_distribution'][0]['local_m'][0]=2.
            elif op=='speed':q['max_angular_speed_rad_s']=.01
            elif op=='accel':q['max_angular_accel_rad_s2']=.01
            elif op=='missing':q.pop('mass_distribution')
            else:q['inertia_local_kg_m2'][0][1]+=.01
            p=dict(s,calibration_sha256=A.digest(q))
            with self.assertRaises(ValueError):A.trajectory(p,q,g)
        for op in ('gap','yaw','foreign','bool','missing'):
            q=copy.deepcopy(s)
            if op=='gap':q['sublegs'][1]['i'][0]+=1
            elif op=='yaw':q['sublegs'][1]['yaw_from_rad']+=.02
            elif op=='foreign':q['sublegs'][1]['source_action']='another'
            elif op=='bool':q['sublegs'][0]['i'][0]=False
            else:q['sublegs'].pop()
            q['source_binding']['ordered_sublegs_sha256']=A.digest(q['sublegs'])
            with self.assertRaises(ValueError):A.trajectory(q,c,g)
    def test_actual_material_rotation_support_and_collision_faults(self):
        for op in ('tick','rotate','detach','wrongface','overlap','absentplant','slide','phase_churn','unsupportedground','holder_torque','overload','collision','quantization'):
            s,c,g,b,w,o=fixture(0,120);row=o['samples'][2]
            if op=='tick':row['i']=1
            elif op=='rotate':row['object_rotation']=Rotation.from_rotvec([0,.2,0]).as_matrix().tolist()
            elif op=='detach':row['material_contacts'][0]['observed_vertices'][0][0]+=.02
            elif op=='wrongface':row['material_contacts'][0]['face']='left'
            elif op=='overlap':
                q=copy.deepcopy(row['material_contacts'][0]);q['id']='duplicate';q['group']='little';row['material_contacts'].append(q)
            elif op=='absentplant':row['plants']=[]
            elif op=='slide':
                for q in row['plants'][0]['observed_vertices']:q[0]+=.01
            elif op=='phase_churn':row['plants'][0]['phase']='forged-new-plant'
            elif op=='unsupportedground':
                for q in row['plants'][0]['observed_vertices']:q[0]+=2.
            elif op=='holder_torque':row['holder_dH_dt_Nm']=[0.,10000.,0.]
            elif op=='overload':b['grip_capacity_N']={k:.0001 for k in b['grip_capacity_N']}
            elif op=='collision':w['obstacles']=[dict(id='solid',geometry=g,p=o['samples'][0]['object_origin_m'],yaw_rad=0.)]
            else:b['observation_resolution']['position_m']=3e-6
            b['world_sha256']=A.digest(w);o['world_sha256']=A.digest(w);o['capacity_sha256']=A.digest(b)
            with self.subTest(op=op),self.assertRaises(ValueError):K.witness(s,c,g,b,w,o)

    def test_unresolved_swept_clearance_and_real_source_turn_hold(self):
        s,c,g,b,w,o=fixture(0,120)
        # At sample zero the static solid is separated by 0.3 mm; the
        # reference path bounds maximum point travel per tick at 0.469 mm.
        # It is not legitimate to declare continuous clearance from endpoints.
        p=np.asarray(o['samples'][0]['object_origin_m']);p[0]+=.1003
        w['obstacles']=[dict(id='near-obstacle',geometry=g,p=p.tolist(),yaw_rad=0.)]
        b['world_sha256']=A.digest(w);o['world_sha256']=A.digest(w);o['capacity_sha256']=A.digest(b)
        with self.assertRaisesRegex(ValueError,'continuous rotating solid clearance unresolved'):K.witness(s,c,g,b,w,o)
        from plan import planner,story,approach
        from f6_prop_carry import TEXTS
        text=TEXTS[0].replace('The cook carries the cup.','The cook turns. The cook carries the cup.')
        p=planner.make(story.text_source(text),seconds=10,delivery_rates=(24,48,60))
        reach=next(a for a in p['actions'] if a['verb']=='reach')
        wit,why=approach.supported_lift(p,reach['id'])
        self.assertIsNone(wit);self.assertTrue(why)
if __name__=='__main__':unittest.main(verbosity=2)
