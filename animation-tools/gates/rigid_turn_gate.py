"""Independent numeric rigid-turn observation and wrench validation.

Consumes actual transform/contact polygon records, not claimed producer torque.
The explicit holder COM and angular-momentum-rate observation is required; it
is not inferred from a COM or a claimed stationary foot. A successful solve
remains diagnostic, never a native actor/production approval. Source route,
real body FK and independent physical calibration remain required separately.
"""
from pathlib import Path
import sys
import numpy as np
from world import rigid_angular as A
from world import prop_transport as P
from grey3d.motion3_clock import MotionClock
from gates.convex_solid import clip
from gates import support as SUP
FORMAT='rigid-turn-observation-1';WORLD='rigid-turn-world-1';CAP='rigid-turn-contact-calibration-1'
RULES='rigid-turn-measured-numeric-1'
need=A.need;exact=A.exact;finite=A.finite;norm=A.norm;digest=A.digest
EPS=1e-8

def poly(v,n):
    need(type(v) is list and 3<=len(v)<=32,'finite convex contact polygon required')
    q=finite(v,(len(v),3));e=np.roll(q,-1,axis=0)-q
    need(np.max(np.abs((q-q[0])@n))<=1e-8,'contact polygon not planar')
    cross=np.cross(e,np.roll(e,-1,axis=0))@n
    need(np.all(cross>1e-12) or np.all(cross<-1e-12),'contact polygon not ordered strictly convex')
    inward=np.cross(n,e)*(1 if np.all(cross>0) else -1);need(np.min(norm(inward))>EPS,'degenerate contact edge')
    inward/=norm(inward)[:,None]
    need(np.min([(q-p)@u for p,u in zip(q,inward)])>=-EPS,'nonconvex or crossing patch')
    return q,inward

def disjoint(q,others,n):
    for p in others:
        _,inward=poly(p.tolist(),n);cut=q
        for v,u in zip(p,inward):cut=clip(cut,-u,float(-v@u))
        if len(cut)>=3:
            a=.5*abs(float(np.sum(np.cross(cut-cut[0],np.roll(cut,-1,axis=0)-cut[0]),axis=0)@n))
            need(a<=1e-10,'overlapping contact patches duplicate material/support area')


def contained(q,face):
    need(np.max(np.abs((q-face.points[0])@face.n))<=1e-8 and np.min([(q-p)@u for p,u in zip(face.points,face.edges)])>=-EPS,'contact patch outside exact material face')

def derivatives(x,clock,legs):
    """Independent local 5-point differentiation of actual observed samples.
    At a C2 subleg boundary differentiate within the corresponding leg. No
    hidden smoothing/cut or fake zero acceleration at a boundary.
    """
    n=clock.samples_n;dt=1/float(clock.hz);v=np.empty_like(x);a=np.empty_like(x);err=0.
    for leg in legs:
        first,last=leg['i'];need(last-first>=4,'insufficient native samples for differentiation')
        for k in range(first,last+1):
            j=max(first,min(k-2,last-4));ii=np.arange(j,j+5);t=ii-k
            M=np.array([t**p for p in range(5)],float)
            d=np.linalg.solve(M,[0.,1.,0.,0.,0.])/dt
            dd=np.linalg.solve(M,[0.,0.,2.,0.,0.])/dt**2
            v[k]=np.tensordot(d,x[ii],axes=1);a[k]=np.tensordot(dd,x[ii],axes=1)
            err=max(err,float(np.sum(np.abs(dd))))
    return v,a,err

def sat_separated(v,R,solid,other):
    """Exact convex polyhedron separation axes: face normals and edge pairs.
    Return positive separating distance, or None for overlap/contact.
    """
    axes=list(solid.normals@R.T)+list(other['solid'].normals@other['R'].T)
    ed=(solid.edges[:,1]-solid.edges[:,0])@R.T
    ov=(other['solid'].edges[:,1]-other['solid'].edges[:,0])@other['R'].T
    axes.extend(np.cross(a,b) for a in ed for b in ov)
    clear=0.
    for ax in axes:
        d=norm(ax)
        if d<1e-12:continue
        ax=ax/d;p=v@ax;q=other['vertices']@ax
        clear=max(clear,float(max(q.min()-p.max(),p.min()-q.max())))
    return clear if clear>EPS else None

def world_validate(w):
    exact(w,'format floor obstacles coverage','finite world');need(w['format']==WORLD and w['coverage']=='NUMERIC_DECLARED_UNVERIFIED','missing explicit draft world coverage')
    f=w['floor'];exact(f,'id vertices friction','floor geometry');need(A.label(f['id']) and A.num(f['friction'],True) and f['friction']<=2,'unknown floor/friction')
    fp,edges=poly(f['vertices'],A.Y);need(np.ptp(fp[:,1])<=EPS,'only exact level floor supported')
    O=[];ids=set();need(type(w['obstacles']) is list and len(w['obstacles'])<=32,'unsupported world obstacle inventory')
    for o in w['obstacles']:
        exact(o,'id geometry p yaw_rad','obstacle');need(A.label(o['id']) and o['id'] not in ids and A.num(o['yaw_rad']),'duplicate/invalid obstacle')
        ids.add(o['id']);_,s=A.faces(o['geometry']);R=A.rotation(o['yaw_rad']);p=finite(o['p'],(3,));O.append(dict(id=o['id'],solid=s,R=R,vertices=s.vertices@R.T+p))
    return fp,edges,O

def witness(spec,cal,geometry,cap,w,obs):
    ref=A.trajectory(spec,cal,geometry);mass,com,I,faces,solid=A.calibration(cal,geometry);clock=ref['clock'];n=clock.samples_n
    exact(cap,'format holder object calibration_sha256 world_sha256 holder_mass_kg holder_angular_evidence grip_capacity_N grip_friction ground_capacity_N observation_resolution','contact/holder capacity')
    need(cap['format']==CAP and cap['holder']==spec['holder'] and cap['object']==spec['object'] and cap['calibration_sha256']==digest(cal) and cap['world_sha256']==digest(w),'foreign or stale contact calibration')
    need(A.num(cap['holder_mass_kg'],True) and A.num(cap['grip_friction'],True) and cap['grip_friction']<=2,'missing bounded holder/friction calibration')
    e=cap['holder_angular_evidence'];exact(e,'kind sha256','holder angular evidence');need(e['kind'] in ('synthetic-fixture','unverified-calibration') and A.hexsha(e['sha256']),'holder dH/dt calibration required, not default zero')
    digits=cap['grip_capacity_N'];feet=cap['ground_capacity_N'];need(type(digits) is dict and set(digits)==set(P.DIGITS) and type(feet) is dict and set(feet)=={'Lsole','Rsole'} and all(A.num(x,True) for x in (*digits.values(),*feet.values())),'per-digit and per-foot normal capacity required')
    res=cap['observation_resolution'];exact(res,'position_m yaw_rad accel_limit_mps2 angular_accel_limit_rad_s2','observation resolution')
    need(all(A.num(v,True) for v in res.values()) and res['position_m']<=3e-6 and res['yaw_rad']<=1e-6 and res['accel_limit_mps2']<=.02 and res['angular_accel_limit_rad_s2']<=.02,'numeric observation resolution insufficient; no relaxed F3')
    exact(obs,'format path_sha256 calibration_sha256 geometry_sha256 capacity_sha256 world_sha256 holder_angular_evidence_sha256 samples','actual numeric observation')
    need(obs['format']==FORMAT and obs['path_sha256']==digest(spec) and obs['calibration_sha256']==digest(cal) and obs['geometry_sha256']==digest(geometry) and obs['capacity_sha256']==digest(cap) and obs['world_sha256']==digest(w) and obs['holder_angular_evidence_sha256']==e['sha256'],'stale observation or holder angular evidence')
    rows=obs['samples'];clock.require_ticks(rows)
    origin=[];rot=[];hc=[];ht=[]
    for r in rows:
        exact(r,'i object_origin_m object_rotation holder_com_m holder_dH_dt_Nm material_contacts plants','native observation row')
        origin.append(finite(r['object_origin_m'],(3,)));R=finite(r['object_rotation'],(3,3))
        need(np.max(np.abs(R.T@R-np.eye(3)))<1e-8 and abs(np.linalg.det(R)-1)<1e-8 and norm(R@A.Y-A.Y)<1e-8,'actual object rotation not upright rigid SO3')
        rot.append(R);hc.append(finite(r['holder_com_m'],(3,)));ht.append(finite(r['holder_dH_dt_Nm'],(3,)))
    origin=np.asarray(origin);R=np.asarray(rot);hc=np.asarray(hc);ht=np.asarray(ht)
    need(np.max(norm(origin-ref['origin']))<=res['position_m'] and np.max(np.abs(R-ref['R']))<=res['yaw_rad'],'actual rigid transform differs from source-bound route')
    angles=np.unwrap(np.arctan2(R[:,0,2],R[:,0,0]));COM=origin+np.einsum('nij,j->ni',R,com)
    # Differentiate the actual rigid transforms separately from the analytic
    # trajectory. Measurement error amplification may force HOLD, not PASS.
    _,acc,gain=derivatives(COM,clock,spec['sublegs']);omega,alpha,again=derivatives(angles,clock,spec['sublegs'])
    _,hacc,hgain=derivatives(hc,clock,spec['sublegs'])
    need(max(gain,hgain)*(res['position_m']+res['yaw_rad']*norm(com))<res['accel_limit_mps2'] and again*res['yaw_rad']<res['angular_accel_limit_rad_s2'],'native quantization too coarse to resolve acceleration')
    om=omega[:,None]*A.Y;al=alpha[:,None]*A.Y;Iw=R@I@np.swapaxes(R,1,2)
    tau=np.einsum('nij,nj->ni',Iw,al)+np.cross(om,np.einsum('nij,nj->ni',Iw,om));force=mass*(acc-np.array(spec['gravity_world_mps2']))
    need(np.max(norm(acc-ref['acc']))<=res['accel_limit_mps2'] and np.max(norm(al-ref['alpha']))<=res['angular_accel_limit_rad_s2'],'observed native acceleration disagrees with analytic source path')
    need(np.max(np.abs(omega))<=cal['max_angular_speed_rad_s'] and np.max(np.abs(alpha))<=cal['max_angular_accel_rad_s2'],'actual angular acceleration/speed outside calibration')
    floor,edges,obs_solid=world_validate(w);ground=w['floor'];load=cap['holder_mass_kg'];history={};active={};closed=set();grip_identity=None;witnesses=[]
    # Conservative continuous sweep bound for the exact authored C2 reference
    # against static convex obstacles; native actual interpolation outside
    # the reference is not independently proven. Refuse unresolved near-edge.
    relative_R=A.rotation(spec['source_binding'].get('object_yaw_offset_rad',0.));rmax=float(norm(solid.vertices@relative_R.T+np.asarray(spec['object_origin_in_holder_m'])).max());sweeps=np.zeros(n)
    for leg in spec['sublegs']:
        lo,hi=leg['i'];T=(hi-lo)/float(clock.hz);speed=1.875*(norm(np.asarray(leg['to_m'])-leg['from_m'])+abs(leg['yaw_to_rad']-leg['yaw_from_rad'])*rmax)/T
        sweeps[lo:hi]=speed/float(clock.hz)
    position_margin=res['position_m']+res['yaw_rad']*rmax

    for k,r in enumerate(rows):
        p=origin[k];Q=R[k];v=solid.vertices@Q.T+p
        need(v[:,1].min()>floor[0,1]+EPS,'actual lifted solid crosses floor')
        for o in obs_solid:
            clear=sat_separated(v,Q,solid,o);need(clear is not None,'actual rotated solid collision '+o['id'])
            need(clear>sweeps[k]+position_margin,'continuous rotating solid clearance unresolved near '+o['id'])
        grip=[];ids=set();groups=set();ledger=[];material_polys={}
        for c in r['material_contacts']:
            exact(c,'id group face local_vertices observed_vertices','actual material patch');key=c['id'];group=c['group'];f=faces.get(c['face'])
            need(A.label(key) and key not in ids and group in digits and f is not None,'foreign/duplicate material patch');ids.add(key);groups.add(group)
            q,_=poly(c['local_vertices'],f.n);contained(q,f);disjoint(q,material_polys.setdefault(c['face'],[]),f.n);material_polys[c['face']].append(q)
            actual=finite(c['observed_vertices'],q.shape);need(np.max(norm(actual-(q@Q.T+p)))<=res['position_m'],'actual fingertip/palm detached from material anchor')
            ledger.append((key,group,c['face'],digest(c['local_vertices'])))
            grip.append(dict(group=group,vertices=actual,normal=-Q@f.n,mu=cap['grip_friction'],capacity_N=digits[group]))
        need('palm' in groups and 'thumb' in groups and len(groups-{'palm','thumb'})>=2,'actual opposing full-grasp patch roster missing')
        if grip_identity is None:grip_identity=sorted(ledger)
        need(sorted(ledger)==grip_identity,'grip material identity changed during loaded turn')
        # Opposing thumb vs another finger direction, not simply IDs.
        th=[g['normal'] for g in grip if g['group']=='thumb'];other=[g['normal'] for g in grip if g['group'] not in ('palm','thumb')]
        need(any(a@b<-.5 for a in th for b in other),'thumb lacks opposing contact orientation')
        gw=P.wrench(grip,force[k],tau[k],COM[k]);need(gw is not None,'actual digit material wrench cannot balance angular/linear load at '+str(k))
        support=[];new={};sids=set();ground_polys=[]
        for f in r['plants']:
            exact(f,'patch phase surface observed_vertices','actual plant patch');key=f['patch'];phase=f['phase'];pair=(key,phase)
            need(key in feet and key not in sids and A.label(phase) and f['surface']==ground['id'],'foreign or duplicate planted support');sids.add(key)
            q,_=poly(f['observed_vertices'],A.Y);need(np.max(np.abs(q[:,1]-floor[0,1]))<=res['position_m'] and np.min([(q-a)@u for a,u in zip(floor,edges)])>=-EPS,'actual plant outside finite ground')
            disjoint(q,ground_polys,A.Y);ground_polys.append(q)
            need(pair not in closed,'discontinuous plant phase reused')
            need(key not in active or active[key]==pair,'continuous planted foot changed phase without release')
            if pair in history:need(q.shape==history[pair].shape and np.max(norm(q-history[pair]))<=res['position_m'],'fixed support patch drifts')
            else:history[pair]=q.copy()
            new[key]=pair;support.append(dict(group=key,vertices=q,normal=A.Y,mu=min(ground['friction'],SUP.AMAX/A.G),capacity_N=feet[key]))
        closed|=set(active.values())-set(new.values());active=new
        need(support,'loaded holder has no actual planted support')
        # Object reaction at holder COM includes equal/opposite force AND
        # free moment about object COM, with exact moment-arm translation.
        F=load*(hacc[k]-np.array(spec['gravity_world_mps2']))+force[k]
        T=ht[k]+tau[k]+np.cross(COM[k]-hc[k],force[k])
        sw=P.wrench(support,F,T,hc[k]);need(sw is not None,'finite planted holder support cannot balance angular reaction at '+str(k))
        witnesses.append(dict(i=k,prop_force_N=force[k].tolist(),prop_torque_Nm=tau[k].tolist(),holder_reaction_force_N=(-force[k]).tolist(),holder_reaction_torque_about_prop_com_Nm=(-tau[k]).tolist(),holder_ground_force_N=F.tolist(),holder_ground_torque_Nm=T.tolist(),digit_normal_N=gw,sole_normal_N=sw))
    return dict(format=FORMAT,rule=RULES,status='NEEDS_REVIEW_NUMERIC_ANGULAR_ONLY',production_eligible=False,native_actor_accepted=False,source_turn_accepted=False,ticks=n,peak_prop_torque_Nm=float(norm(tau).max()),peak_angular_speed_rad_s=float(np.max(np.abs(omega))),peak_angular_accel_rad_s2=float(np.max(np.abs(alpha))),witnesses=witnesses,limitations='Observed numerical contact/source/calibration records are not independently authenticated real FK/body/world evidence. Existing native loaded turn remains held.')
