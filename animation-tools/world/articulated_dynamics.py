"""Provisional axisymmetric segment dynamics, not source-measured mass/kinetics.
Orbital Hdot per mass = sum f (r-C) x (a-A).
Spin Hdot per mass = f L² [k_perp² e x e'' + k_axial² (tau' e + tau e')].
Here e is segment long axis; unobserved axial twist is explicitly bounded or
unknown. Fixed segment inertia, no clothing, joint torque or exact human model.
Interval arithmetic deliberately conservative, not statistical confidence.
"""
import hashlib,json,math
from pathlib import Path
import numpy as np
RULES='articulated-dynamics-sensitivity-1'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_model(path,expected_sha):
    p=Path(path)
    if sha(p)!=expected_sha:raise ValueError('stale anatomical model')
    r=json.loads(p.read_text())
    if sha(p)!=expected_sha or r.get('format')!='provisional-axisymmetric-body-model-1':raise ValueError('invalid model')
    return r
def finite(x,shape):
    a=np.asarray(x,float)
    if a.shape!=shape or not np.isfinite(a).all():raise ValueError('invalid finite model/trajectory data')
    return a
def pair(x,lo=0,hi=float('inf')):
    a=finite(x,(2,))
    if not lo<=a[0]<=a[1]<=hi:raise ValueError('invalid interval')
    return a
def iv(lo,hi=None):
    a=np.asarray(lo,float);b=a if hi is None else np.asarray(hi,float)
    return np.stack([a,b],axis=0)
def plus(a,b):return iv(a[0]+b[0],a[1]+b[1])
def minus(a,b):return iv(a[0]-b[1],a[1]-b[0])
def times(a,b):
    a,b=np.asarray(a),np.asarray(b)
    q=np.stack([a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]])
    return iv(q.min(0),q.max(0))
def summ(xs):
    xs=list(xs)
    return np.sum(xs,axis=0) if xs else iv(np.zeros(3))
def cross(a,b):
    out=[]
    for j in range(3):
        k=(j+1)%3;l=(j+2)%3
        out.append(minus(times(a[:,k],b[:,l]),times(a[:,l],b[:,k])))
    return np.stack(out,axis=1)
def fmt(a):return np.asarray(a).T.tolist()
def weighted_interval(fracs, values):
    # Exact scalar extrema of a positive mass-fraction weighted interval with
    # sum f = 1. Greedy residual allocation preserves translation invariance,
    # unlike independently summing absolute-coordinate products.
    fs=np.asarray(fracs);a=np.asarray(values);lo=fs[:,0];cap=fs[:,1]-lo
    out=[]
    for endpoint in (0,1):
        vals=a[:,endpoint,:];q=[]
        for axis in range(vals.shape[1]):
            x=vals[:,axis];order=np.argsort(x if endpoint==0 else -x);w=lo.copy();left=1-w.sum()
            for j in order:
                add=min(left,cap[j]);w[j]+=add;left-=add
            if abs(left)>1e-8:raise ValueError('infeasible mass fractions')
            q.append(float(w@x))
        out.append(q)
    return np.asarray(out)
def unit(x):
    n=np.linalg.norm(x)
    if n<=1e-8:raise ValueError('zero-length segment')
    return x/n
def centered(q0,q1,q2,dt):
    return (q2-q0)/(2*dt),(q2-2*q1+q0)/dt**2
def blur(q,err):return iv(q-err,q+err)
def _weights(types):
    bounds=np.asarray([pair(r['mass_fraction'],0,1) for r in types])
    if bounds[:,0].sum()>1+1e-9 or bounds[:,1].sum()<1-1e-9:raise ValueError('segment mass intervals cannot sum to one')
    lo=bounds[:,0];span=bounds[:,1]-lo
    if span.sum()<1e-12:return lo
    return lo+(1-lo.sum())/span.sum()*span

def prepare(model,contract,frames):
    if model.get('format')!='provisional-axisymmetric-body-model-1' or contract.get('status')!='PROVISIONAL_REVIEW_REQUIRED':raise ValueError('unapproved model contract required')
    dt=1/contract['fps']
    if not isinstance(contract['fps'],int) or not 1<=contract['fps']<=240 or len(frames)<3:raise ValueError('invalid sample cadence')
    segs=contract['segments']
    if not segs or len({s['id'] for s in segs})!=len(segs):raise ValueError('unique segments required')
    ids=[s['id'] for s in segs];types=[model['types'][s['type']] for s in segs];weights=_weights(types)
    for s,t in zip(segs,types):
        pair(s['length_m'],1e-5);pair(t['com_fraction'],0,1);pair(t['k_perpendicular_length'],1e-5);pair(t['k_axial_length'],1e-5)
        for key in ('position_sample_error_m','axis_sample_error_rad'):
            if key not in s or not math.isfinite(s[key]) or s[key]<0:raise ValueError('explicit sample uncertainty required')
        for key in ('axial_rate_bound_rad_s','axial_accel_bound_rad_s2'):
            if s.get(key) is not None and (not math.isfinite(s[key]) or s[key]<0):raise ValueError('invalid explicit twist uncertainty')
    p=[];d=[];e=[]
    for f in frames:
        if type(f.get('frame'))is not int or not math.isfinite(f.get('time_s',float('nan'))) or set(f['segments'])!=set(ids):raise ValueError('missing segments/clock')
        P=[];D=[];E=[]
        for s in segs:
            x=f['segments'][s['id']];a=finite(x['proximal_world_m'],(3,));b=finite(x['distal_world_m'],(3,));l=float(np.linalg.norm(b-a));lo,hi=s['length_m']
            if not lo-1e-6<=l<=hi+1e-6:raise ValueError('segment length outside model contract: '+s['id'])
            P.append(a);D.append(b);E.append(unit(b-a))
        p.append(P);d.append(D);e.append(E)
    if len({f['frame'] for f in frames})!=len(frames):raise ValueError('duplicate sample')
    return segs,types,weights,np.array(p),np.array(d),np.array(e),dt

def estimate(model,contract,frames):
    segs,types,w,p,d,e,dt=prepare(model,contract,frames);rows=[];count=len(segs)
    al=np.array([np.mean(t['com_fraction']) for t in types]);fmid=w
    pos=p+al[None,:,None]*(d-p);com=np.einsum('j,ijk->ik',w,pos)
    L=np.array([np.mean(s['length_m']) for s in segs])
    mass=None if contract.get('mass_interval_kg') is None else pair(contract['mass_interval_kg'],1e-6)
    # Edge positions and 3-point differences only when time and world continuity
    # are explicit; a camera cut alone is neither a physical cut nor proof.
    for n,f in enumerate(frames):
        out={'frame':f['frame'],'time_s':f['time_s'],'nominal_com_world_m':com[n].tolist(),'approved':False}
        valid=n>0 and n<len(frames)-1 and all(frames[i].get('continuous_world_from_previous') is True and frames[i]['frame']==frames[i-1]['frame']+1 and abs((frames[i]['time_s']-frames[i-1]['time_s'])-dt)<1e-6 for i in (n,n+1))
        if not valid:
            out.update(status='UNKNOWN_TEMPORAL_BOUNDARY',reason='missing continuous physical world neighbors');rows.append(out);continue
        vp,ap=centered(p[n-1],p[n],p[n+1],dt);vd,ad=centered(d[n-1],d[n],d[n+1],dt);ed,edd=centered(e[n-1],e[n],e[n+1],dt)
        a=ap+al[:,None]*(ad-ap);A=w@a
        orb=sum(w[j]*np.cross(pos[n,j]-com[n],a[j]-A) for j in range(count))
        orbH=sum(w[j]*np.cross(pos[n,j]-com[n],vp[j]+al[j]*(vd[j]-vp[j])-(w@(vp+al[:,None]*(vd-vp)))) for j in range(count))
        spin=np.zeros(3);spinH=np.zeros(3);I=np.zeros((3,3));ri=[];ai=[];fi=[];ei=[];edi=[];eddi=[];spin_bounds=[];twist_unknown=[];inertia_trace_upper=0.;inertia_min_lower=0.
        for j,(s,t) in enumerate(zip(segs,types)):
            frac=pair(t['mass_fraction'],0,1);alpha=pair(t['com_fraction'],0,1);length=pair(s['length_m'],1e-5);kp=pair(t['k_perpendicular_length'],1e-5);ka=pair(t['k_axial_length'],1e-5)
            kpm=float(np.mean(kp));kam=float(np.mean(ka));jp=w[j]*(kpm*L[j])**2;ja=w[j]*(kam*L[j])**2;E=e[n,j]
            spin+=jp*np.cross(E,edd[j]);spinH+=jp*np.cross(E,ed[j])
            # Nominal axial spin set to zero ONLY as sensitivity baseline.
            dr=pos[n,j]-com[n];I+=jp*(np.eye(3)-np.outer(E,E))+ja*np.outer(E,E)+w[j]*((dr@dr)*np.eye(3)-np.outer(dr,dr))
            fiv=iv(*frac)
            # COM location and acceleration: constant alpha range, explicit
            # per-sample position uncertainty, derivative amplification 4/dt².
            r=plus(iv(p[n,j]),times(iv(*alpha),iv(d[n,j]-p[n,j])));err=s['position_sample_error_m'];r=plus(r,iv(-err,err));ri.append(r)
            aa=plus(iv(ap[j]),times(iv(*alpha),iv(ad[j]-ap[j])));aa=plus(aa,iv(-4*err/dt**2,4*err/dt**2));ai.append(aa);fi.append(fiv)
            # Norm/angle error bound converted conservatively to component
            # error; finite-difference uncertainty explicit, no hidden smooth.
            u=min(2.,float(s['axis_sample_error_rad']));Eiv=blur(E,u);Ed=blur(ed[j],u/dt);Edd=blur(edd[j],4*u/dt**2);ei.append(Eiv);edi.append(Ed);eddi.append(Edd)
            ip=iv(float(frac[0]*(kp[0]*length[0])**2),float(frac[1]*(kp[1]*length[1])**2))
            ia=iv(float(frac[0]*(ka[0]*length[0])**2),float(frac[1]*(ka[1]*length[1])**2))
            inertia_min_lower+=min(ip[0],ia[0])
            inertia_trace_upper+=2*ip[1]+ia[1]
            tr=s.get('axial_rate_bound_rad_s');ta=s.get('axial_accel_bound_rad_s2')
            if tr is None or ta is None:twist_unknown.append(s['id'])
            else:
                axial=plus(times(iv(-ta,ta),Eiv),times(iv(-tr,tr),Ed))
                spin_bounds.append(plus(times(ip,cross(Eiv,Edd)),times(ia,axial)))
        C=weighted_interval(fi,ri);Acc=weighted_interval(fi,ai)
        # COM and acceleration bounds enforce mass sum exactly. Subsequent
        # interval cross-products ignore correlations and conservatively overbound.
        ob=summ(times(ff,cross(minus(rr,C),minus(aa,Acc))) for ff,rr,aa in zip(fi,ri,ai))
        for ff,rr in zip(fi,ri):
            rel=minus(rr,C);rmax=np.maximum(abs(rel[0]),abs(rel[1]));inertia_trace_upper+=2*ff[1]*float(rmax@rmax)
        total=None if twist_unknown else plus(ob,summ(spin_bounds))
        # Five-point versus three-point derivative sensitivity, only if both
        # extra neighbors are continuous. Not a truncation proof.
        stencil_delta=None
        if n>=2 and n+2<len(frames) and all(frames[i].get('continuous_world_from_previous') is True and frames[i]['frame']==frames[i-1]['frame']+1 and abs(frames[i]['time_s']-frames[i-1]['time_s']-dt)<1e-6 for i in range(n-1,n+3)):
            a5=(-com[n+2]+16*com[n+1]-30*com[n]+16*com[n-1]-com[n-2])/(12*dt*dt);stencil_delta=float(np.linalg.norm(a5-A))
        out.update(status='NEEDS_REVIEW_PROVISIONAL_ARTICULATED_SENSITIVITY',nominal_com_accel_mps2=A.tolist(),
          nominal_orbital_H_per_kg=orbH.tolist(),nominal_spin_H_transverse_per_kg=spinH.tolist(),nominal_Hdot_orbital_per_kg=orb.tolist(),
          nominal_Hdot_transverse_spin_per_kg=spin.tolist(),nominal_Hdot_total_zero_axial_baseline_per_kg=(orb+spin).tolist(),
          com_interval_world_m=fmt(C),com_accel_interval_mps2=fmt(Acc),orbital_Hdot_interval_per_kg=fmt(ob),
          total_Hdot_interval_per_kg=None if total is None else fmt(total),total_Hdot_interval_Nm=None if total is None or mass is None else fmt(times(total,iv(*mass))),
          unbounded_axial_twist_segments=twist_unknown,nominal_principal_inertia_per_kg_m2=np.linalg.eigvalsh(I).tolist(),
          conservative_principal_inertia_envelope_per_kg_m2=[float(inertia_min_lower),float(inertia_trace_upper)],
          stencil_com_accel_difference_mps2=stencil_delta,segment_nominal_com_world_m={s['id']:pos[n,j].tolist() for j,s in enumerate(segs)})
        # Separate external field moment hypothesis; unresolved distributed
        # aerodynamic/cloth torque is never silently zero.
        ext=f.get('segment_external_accel_intervals_mps2')
        residual=f.get('additional_external_torque_per_kg_interval')
        if isinstance(ext,dict) and set(ext)=={s['id'] for s in segs}:
            ev=[]
            for s,ff,rr in zip(segs,fi,ri):
                aint=finite(ext[s['id']],(3,2)).T
                if np.any(aint[0]>aint[1]):raise ValueError('invalid external field interval')
                ev.append(times(ff,cross(minus(rr,C),aint)))
            prox=summ(ev);out['distributed_field_torque_interval_per_kg']=fmt(prox)
            if residual is not None:
                res=finite(residual,(3,2)).T
                if np.any(res[0]>res[1]):raise ValueError('invalid residual torque interval')
                out['total_external_torque_interval_per_kg']=fmt(plus(prox,res))
            else:out['total_external_torque_interval_per_kg']=None
        else:out['distributed_field_torque_interval_per_kg']=None;out['total_external_torque_interval_per_kg']=None
        rows.append(out)
    return {'rule':RULES,'status':'DRAFT_NEEDS_REVIEW_ONLY','approved':False,'body_mass_observed':False,
            'body_mass_hypothesis_kg':None if mass is None else mass.tolist(),'nominal_mass_fractions':dict(zip([s['id'] for s in segs],w.tolist())),
            'rows':rows,'limitations':'Axisymmetric rigid segments, no true anatomical mass or inertia calibration; interval bounds conditional on declared geometry/uncertainty/twist/field approximations. Nominal zero axial spin is a baseline only. Unknown residual aerodynamic torque remains unknown. No source, pressure, force, contact, collision, angular dynamics or release approval.'}

def estimate_pinned(model_ref,contract_ref,trajectory_ref):
    # File-level adapter for caller registration. Exact current bytes verified
    # before and after computation; no evidence/approval authority implied.
    refs=(model_ref,contract_ref,trajectory_ref)
    for r in refs:
        if not isinstance(r,dict) or set(r)!= {'path','sha256'} or sha(r['path'])!=r['sha256']:raise ValueError('stale pinned dynamics input')
    m=load_model(model_ref['path'],model_ref['sha256'])
    c=json.loads(Path(contract_ref['path']).read_text());f=json.loads(Path(trajectory_ref['path']).read_text())
    out=estimate(m,c,f)
    if any(sha(r['path'])!=r['sha256'] for r in refs):raise ValueError('dynamics input changed while estimating')
    out['exact_input_refs']=list(refs)
    return out
