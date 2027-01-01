"""Calibrated rigid-load angular dynamics, numerical reference only.

One fully held, upright rigid object; source-constrained translate/turn
sublegs with zero endpoint velocities/accelerations. The explicit discrete
mass distribution and body-coordinate inertia tensor must agree and lie in
the actual closed convex material volume. No inferred human inertia, angular
rate limits, source approval, grasp, or native actor motion. Existing studio
loaded-turn refusal is unchanged until a real FK/contact/source route exists.
"""
import hashlib,json,math
from types import SimpleNamespace
import numpy as np
from grey3d.motion3_clock import MotionClock
from gates.convex_solid import Solid
CAL='rigid-angular-calibration-1';PATH='rigid-loaded-turn-path-1'
RULES='rigid-angular-numeric-1';G=9.81;Y=np.array([0.,1.,0.])

def need(ok,why):
    if not ok:raise ValueError(why)
def exact(o,keys,label):need(type(o) is dict and set(o)==set(keys.split()),'invalid '+label)
def num(x,positive=False):return type(x) in (int,float) and math.isfinite(x) and (x>0 if positive else True)
def finite(x,shape):
    a=np.asarray(x,dtype=object);need(a.shape==shape and all(num(v) for v in a.flat),'invalid finite numeric record');return a.astype(float)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def hexsha(x):return type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def label(x):return type(x) is str and bool(x.strip())
def norm(x):return np.linalg.norm(x,axis=-1)

def faces(raw):
    """Exact supplied closed convex volume, outward face normals and edge tests."""
    need(type(raw) is list and 4<=len(raw)<=64,'closed material face inventory required')
    F={}
    for d in raw:
        exact(d,'id vertices','material face');k=d['id'];need(label(k) and k not in F,'duplicate material face')
        need(type(d['vertices']) is list and 3<=len(d['vertices'])<=32,'bad finite face polygon')
        p=finite(d['vertices'],(len(d['vertices']),3));v=np.roll(p,-1,axis=0)-p;n=np.sum(np.cross(p-p[0],np.roll(p,-1,axis=0)-p[0]),axis=0);need(norm(n)>1e-12,'degenerate face')
        n/=norm(n);need(np.max(np.abs((p-p[0])@n))<=1e-9,'nonplanar material face')
        edge=np.cross(n,v);need(np.min(norm(edge))>1e-9,'duplicate material vertex');edge/=norm(edge)[:,None]
        need(np.min(np.array([(p-a)@u for a,u in zip(p,edge)]))>=-1e-9 and np.min(np.cross(v,np.roll(v,-1,axis=0))@n)>1e-12,'nonconvex material face')
        F[k]=SimpleNamespace(points=p,n=n,edges=edge)
    solid=Solid(list(F.values()));return F,solid

def calibration(c,geometry):
    exact(c,'format object geometry_sha256 mass_kg com_local_m inertia_local_kg_m2 mass_distribution evidence max_angular_speed_rad_s max_angular_accel_rad_s2','angular calibration')
    need(c['format']==CAL and label(c['object']) and c['geometry_sha256']==digest(geometry),'stale or foreign angular geometry')
    fs,solid=faces(geometry);e=c['evidence'];exact(e,'kind sha256','mass/inertia evidence')
    need(e['kind'] in ('synthetic-fixture','unverified-calibration') and hexsha(e['sha256']),'explicit numeric calibration evidence required')
    need(num(c['mass_kg'],True) and num(c['max_angular_speed_rad_s'],True) and num(c['max_angular_accel_rad_s2'],True),'missing calibrated mass/angular bounds')
    C=finite(c['com_local_m'],(3,));I=finite(c['inertia_local_kg_m2'],(3,3));need(np.max(np.abs(I-I.T))<=1e-12,'inertia tensor not symmetric')
    ev=np.linalg.eigvalsh(I);need(ev[0]>0 and ev[2]<=ev[0]+ev[1]+1e-12,'nonphysical principal inertia')
    rows=c['mass_distribution'];need(type(rows) is list and 4<=len(rows)<=256,'explicit finite mass distribution required')
    ids=set();p=[];m=[]
    for r in rows:
        exact(r,'id mass_kg local_m','mass parcel');need(label(r['id']) and r['id'] not in ids and num(r['mass_kg'],True),'duplicate or nonpositive mass parcel')
        ids.add(r['id']);x=finite(r['local_m'],(3,));need(np.max(x@solid.normals.T-solid.offsets)<=1e-6,'mass parcel outside actual solid');p.append(x);m.append(r['mass_kg'])
    p=np.asarray(p);m=np.asarray(m);need(np.linalg.matrix_rank(p-p.mean(0))==3,'mass model not spatially distributed')
    mass=m.sum();com=m@p/mass;d=p-com
    inertia=np.sum(m[:,None,None]*(norm(d)[:,None,None]**2*np.eye(3)-np.einsum('ni,nj->nij',d,d)),axis=0)
    need(abs(mass-c['mass_kg'])<=1e-10*mass and norm(com-C)<=1e-9 and np.max(np.abs(inertia-I))<=1e-10*max(float(np.max(np.abs(I))),1e-12),'mass distribution/COM/inertia tensor disagree')
    return mass,C,I,fs,solid

def rotation(yaw):
    a=np.asarray(yaw);c=np.cos(a);s=np.sin(a);R=np.zeros(a.shape+(3,3));R[...,0,0]=R[...,2,2]=c;R[...,0,2]=s;R[...,2,0]=-s;R[...,1,1]=1;return R

def trajectory(spec,c,geometry):
    mass,C,I,_,_=calibration(c,geometry)
    exact(spec,'format object holder hz samples_n calibration_sha256 source_binding object_origin_in_holder_m sublegs gravity_world_mps2 external_loads','loaded route')
    need(spec['format']==PATH and spec['object']==c['object'] and label(spec['holder']) and spec['holder']!=spec['object'] and spec['calibration_sha256']==digest(c),'foreign object/holder/calibration')
    need(spec['gravity_world_mps2']==[0.,-G,0.] and spec['external_loads']=='NONE_DECLARED_DIAGNOSTIC','only explicit gravity and no other field load supported')
    src=spec['source_binding'];need(type(src) is dict,'missing typed source binding');bound=src.get('kind')=='source-bound-sublegs-draft';object_yaw_offset=0.
    if bound:
        exact(src,'kind plan_sha256 source_witness_sha256 ordered_sublegs_sha256 native_origin_i source_actions object_yaw_offset_rad','source-bound subleg binding')
        need(hexsha(src['source_witness_sha256']) and type(src['native_origin_i']) is int and src['native_origin_i']>=0 and num(src['object_yaw_offset_rad']),'invalid exact source origin/witness/relative orientation')
        order=src['source_actions'];need(type(order) is list and len(order)==len(spec['sublegs']),'missing exact source action roster')
        for k,r in enumerate(order):
            exact(r,'action kind absolute_i','absolute source subleg')
            z=spec['sublegs'][k];need(type(z) is dict and type(z.get('i')) is list and len(z['i'])==2 and all(type(i) is int for i in z['i']),'invalid local native subleg')
            need(label(r['action']) and r['action']==z['source_action'] and r['kind']==z['kind'] and type(r['absolute_i']) is list and len(r['absolute_i'])==2 and all(type(i) is int for i in r['absolute_i']) and r['absolute_i']==[src['native_origin_i']+i for i in z['i']],'source action/absolute native interval differs')
        need(len({r['action'] for r in order})==len(order),'repeated source action subleg');object_yaw_offset=src['object_yaw_offset_rad']
    else:
        exact(src,'kind plan_sha256 carry_action ordered_sublegs_sha256','source subleg binding')
        need(src['kind'] in ('synthetic-fixture','unverified-source-order') and label(src['carry_action']),'unknown diagnostic source binding')
    need(hexsha(src['plan_sha256']) and src['ordered_sublegs_sha256']==digest(spec['sublegs']),'missing pinned ordered source/draft sublegs')
    clock=MotionClock(spec['hz'],spec['samples_n']);need(clock.hz in (120,240,480) and clock.samples_n<=28801,'unsupported exact native rate/duration')
    offset=finite(spec['object_origin_in_holder_m'],(3,));n=clock.samples_n;hz=float(clock.hz)
    p=np.empty((n,3));v=np.empty_like(p);a=np.empty_like(p);yaw=np.empty(n);w=np.empty(n);alpha=np.empty(n)
    legs=spec['sublegs'];need(type(legs) is list and 1<=len(legs)<=32,'missing ordered finite sublegs');last=0;ids=set();prev=None
    for t in legs:
        exact(t,'id kind source_action i from_m to_m yaw_from_rad yaw_to_rad','source subleg')
        k=t['id'];need(label(k) and k not in ids and (bound or t['source_action']==src['carry_action']),'duplicate or foreign carry subleg');ids.add(k)
        need(type(t['i']) is list and len(t['i'])==2,'invalid subleg ticks');lo,hi=map(clock.sample_i,t['i']);need(lo==last and hi>lo and (hi-lo)/hz>=.1,'subleg gaps/overlap or too short')
        u=finite(t['from_m'],(3,));z=finite(t['to_m'],(3,));d=z-u;y0=t['yaw_from_rad'];y1=t['yaw_to_rad'];need(num(y0) and num(y1),'invalid yaw');dy=y1-y0
        need(abs(d[1])<=1e-12,'unsupported elevation change')
        if t['kind']=='translate':
            need(norm(d)>=.02 and abs(dy)<=1e-12,'translation must keep calibrated yaw')
            # Forward-only grounded source segment; no arbitrary sideways
            # locomotion masquerading as the previously supported gait.
            direction=rotation(y0)@np.array([0.,0.,1.]);need(norm(d/norm(d)-direction)<1e-8,'translation not along declared facing')
        elif t['kind']=='turn':need(norm(d)<=1e-12 and 1e-5<abs(dy)<=math.pi,'bounded upright stationary pivot only')
        else:raise ValueError('unsupported angular subleg')
        if prev is not None:need(np.array_equal(u,prev[0]) and y0==prev[1],'subleg endpoints not continuous')
        prev=(z,y1);last=hi;T=(hi-lo)/hz;s=np.arange(hi-lo+1)/(hi-lo)
        e=s**3*(10-15*s+6*s*s);ed=30*s*s*(1-s)**2/T;edd=60*s*(1-s)*(1-2*s)/T**2
        q=slice(lo,hi+1);p[q]=u+e[:,None]*d;v[q]=ed[:,None]*d;a[q]=edd[:,None]*d;yaw[q]=y0+dy*e;w[q]=dy*ed;alpha[q]=dy*edd
        # Exact continuous peak acceleration/speed for quintic; sample peak
        # alone would miss an offending bound between ticks.
        need(1.875*abs(dy)/T<=c['max_angular_speed_rad_s'] and (10/math.sqrt(3))*abs(dy)/T**2<=c['max_angular_accel_rad_s2'],'calibrated angular speed/acceleration exceeded')
    need(last==clock.terminal_i,'native sublegs do not reach terminal')
    Href=rotation(yaw);R=rotation(yaw+object_yaw_offset);omega=w[:,None]*Y;al=alpha[:,None]*Y;off=np.einsum('nij,j->ni',Href,offset);r=off+np.einsum('nij,j->ni',R,C);origin=p+off;COM=p+r
    V=v+np.cross(omega,r);A=a+np.cross(al,r)+np.cross(omega,np.cross(omega,r));Iw=R@I@np.swapaxes(R,1,2)
    H=np.einsum('nij,nj->ni',Iw,omega);tau=np.einsum('nij,nj->ni',Iw,al)+np.cross(omega,H)
    F=mass*(A-np.array(spec['gravity_world_mps2']))
    return dict(clock=clock,holder_reference=p,holder_reference_accel=a,origin=origin,R=R,com=COM,vel=V,acc=A,omega=omega,alpha=al,angular_momentum=H,torque=tau,force=F)
