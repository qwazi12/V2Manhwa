"""Bounded actual upper-body inverse-trajectory attempt for source jump.

Tries continuous symmetric flex tracks in actual source rig coordinates. It
does not alter material soles, pelvis, legs, source timing, body masses or
contact constraints. Every candidate is independently remeasured using the
existing strict F3 and full calibrated force model. An attempted trajectory
is not a production motion or a claim of globally feasible inverse dynamics.
"""
import copy
from pathlib import Path
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from motion import grounded_jump_constraints as GC,grounded_jump_force as GJF,grounded_jump_force_diagnostics as GD
from motion import grounded_jump_inverse_bounds as IB
from world import body_parcels as BP,prop_transport as PT
from gates import temporal as T,support as F,grasp
from character import skeleton as SK
from finish import production_cels as PC
need=PC.need
FORMAT='grounded-jump-bounded-upper-inverse-1'
CHANNELS=(('spine1','spine2','chest'),('Lshoulder','Rshoulder'),('Lelbow','Relbow'))
def rot_axis(axis,v):
    c=np.cos(v);s=np.sin(v);z=np.zeros_like(v);o=np.ones_like(v)
    rows={'x':(o,z,z,z,c,-s,z,s,c),'y':(c,z,s,z,o,z,-s,z,c),'z':(c,-s,z,s,c,z,z,z,o)}[axis]
    return np.stack(rows,1).reshape(-1,3,3)
def turns(j,angles,delta):
    order,signs=SK._signs(j);about={a:np.zeros(len(delta)) for a in 'xyz'}
    for key,(a,sgn) in signs.items():about[a]=np.radians(sgn*(angles[key]+(delta if key=='flex' else 0.)))
    out=np.broadcast_to(np.eye(3),(len(delta),3,3)).copy()
    for a in order:out=out@rot_axis(a,about[a])
    return out
def basis(i,j,phases):
    # Knots are derived from exact native source phase boundaries and their
    # midpoint, not absolute chapter timing or media frame counts.
    x=sorted({i,j,*[k for v in phases.values() if isinstance(v,(tuple,list)) and len(v)==2 for k in v if i<=k<=j]})
    knots=sorted({*x,*[(a+b)/2 for a,b in zip(x,x[1:])]})
    t=np.r_[[i]*4,knots[1:-1],[j]*4];b=BSpline.design_matrix(np.arange(i,j+1),t,3).toarray()[:,2:-2]
    need(b.shape[1]>0 and np.all(b>=-1e-12) and np.max(b.sum(1))<=1+1e-12 and np.max(np.abs(b[[0,-1]]))<=1e-12,'invalid continuous source phase flex basis')
    return b
def arrays(N,who,cal,i,j):
    sk=N.skeleton[who];slice_=slice(i-1,j+2);m=j-i+3
    parts=BP.validate(cal,sk,N.data['skeletons'][who]['sha256'],who)
    mutable=[k for k in T.PARENT if IB.chain(k,'spine1',T.PARENT,sk.offsets) is not None]
    loc={};pos={};world={}
    for k in T.PARENT:
        pos[k]=N.joint(who,k)[slice_].copy()
        if k=='pelvis':world[k]=N.turn[who][k][slice_].copy();continue
        parent=T.PARENT[k]
        if k in N.turn[who]:
            world[k]=N.turn[who][k][slice_].copy();loc[k]=np.swapaxes(world[parent],1,2)@world[k]
        else:loc[k]=np.broadcast_to(np.eye(3),(m,3,3)).copy();world[k]=world[parent].copy()
    return sk,parts,mutable,loc,pos,world
def try_one(S,M,order,cals,base,target,aid):
    q=order['jumps'][aid];who=q['actor'];i,j=q['native_i'];cal=cals[aid]['body_parcels'];N=T.Motion(M,base);sk,parts,mutable,loc,pos,world=arrays(N,who,cal,i,j)
    actual=target['jumps'][aid];need(actual['status']=='NECESSARY_DYNAMIC_TARGET_FEASIBLE_IK_AND_PHYSICS_HELD' and actual['fixed_lower_body_reachable_outer_sphere'] and [r['i'] for r in actual['rows']]==list(range(i,j+1)),'current exact reach target required')
    b=basis(i,j,q['native_phases']);n=b.shape[1];mass=sk.mass;hz=N.hz;weight=mass*PT.G;length=float(np.linalg.norm(N.joint(who,'pelvis')[i]-N.joint(who,'Lankle')[i]));angles={};channels=[];lo=[];hi=[]
    for ch in CHANNELS:
        l=-np.inf;h=np.inf
        for k in ch:
            aa=[SK.movements(k,r) for r in loc[k][1:-1]]
            need(max(v for _,v in aa)<=1e-5,'actual source local flex basis not canonical')
            d={name:np.array([x[name] for x,_ in aa]) for name in aa[0][0]};need('flex' in d,'source canonical flex absent')
            need(np.max(np.abs(turns(k,d,np.zeros(j-i+1))-loc[k][1:-1]))<=1e-6,'actual source flex basis reconstruction differs')
            L=SK.limit(k,'flex');l=max(l,float(np.max(L.hard_lo-d['flex'])));h=min(h,float(np.min(L.hard_hi-d['flex'])));angles[k]=d
            need(l<=1e-6 and h>=-1e-6,'source actual joint outside native hard flex limits')
        # Preserve original source offsets and exact hard joint limits over
        # all native ticks. Nonnegative B-spline bases convex-combine controls.
        l=min(l,0.);h=max(h,0.)
        if h-l>1e-7:channels.append(ch);lo.extend([l]*n);hi.extend([h]*n)
    need(channels,'no independently legal upper-body flex DOF')
    target_C=np.array([r['COM_m'] for r in actual['rows']]);target_F=np.array([r['force_N'] for r in actual['rows']]);target_H=np.array([r['moment_about_COM_Nm'] for r in actual['rows']])
    fixed=[]
    for k,p,mass_rows in parts:
        if k not in mutable:fixed.append((pos[k][:,None,:]+np.einsum('nij,kj->nki',world[k],p),mass_rows))
    def state(x,full=False):
        Q={};R={};newlocal={}
        for ch,c in zip(channels,np.asarray(x).reshape(-1,n)):
            dt=b@c
            for k in ch:
                z=loc[k].copy();z[1:-1]=turns(k,angles[k],dt);newlocal[k]=z
        # Exact source anchor positions/rotations at action-adjacent and
        # endpoint ticks unchanged. Remaining upper joints recompute using
        # immutable calibrated metric offsets and canonical local rotations.
        for k in mutable:
            parent=T.PARENT[k];P=Q.get(parent,pos[parent]);W=R.get(parent,world[parent])
            q=P+np.einsum('nij,j->ni',W,sk.offsets[k]);r=W@newlocal.get(k,loc[k])
            q[[0,1,-2,-1]]=pos[k][[0,1,-2,-1]];r[[0,1,-2,-1]]=world[k][[0,1,-2,-1]]
            Q[k]=q;R[k]=r
        pts=list(fixed)
        for k,p,m in parts:
            if k in mutable:pts.append((Q[k][:,None,:]+np.einsum('nij,kj->nki',R[k],p),m))
        C=sum(np.einsum('nki,k->ni',p,m)/mass for p,m in pts);A=(C[2:]-2*C[1:-1]+C[:-2])*hz**2;Fq=mass*(A+[0,PT.G,0]);H=sum(np.einsum('nki,k->ni',np.cross(p[1:-1]-C[1:-1,None],(p[2:]-2*p[1:-1]+p[:-2])*hz**2-A[:,None]),m) for p,m in pts)
        if full:return Q,R,newlocal,C[1:-1],Fq,H
        return np.r_[((C[1:-1]-target_C)/length).ravel(),((Fq-target_F)/weight).ravel(),((H-target_H)/(weight*length)).ravel()]
    x0=np.zeros(len(lo));before=state(x0);solution=least_squares(state,x0,bounds=(lo,hi),max_nfev=16,ftol=1e-5,xtol=1e-5,gtol=1e-5)
    x=solution.x;Q,R,newlocal,C,Fq,H=state(x,True);candidate=copy.deepcopy(M)
    # Re-serialize only the actual canonical upper-body candidate scope,
    # never mutate source, stage, lower limbs, contact or timing records.
    for k in range(i+1,j):
        idx=k-i+1;src=candidate['samples'][k]['actors'][who]
        for a in mutable:src['joints'][a]=np.round(Q[a][idx],6).tolist()
        for a,z in newlocal.items():
            quat=Rotation.from_matrix(z[idx]).as_quat();quat=np.r_[quat[3],quat[:3]]
            if quat[0]<0:quat=-quat
            src['local'][a]=np.round(quat,9).tolist()
    # Strip previous source-motion attestations; this is an in-memory
    # numeric candidate, not a resealed exact source-motion output.
    from motion import grounded_jump_motion as GJP
    for k in ('grounded_jump_witness','independent_native_checks',GJP.RECEIPT):candidate.get('solver',{}).pop(k,None)
    for k,(a,b0) in enumerate(zip(M['samples'],candidate['samples'])):
        u=a['actors'][who];v=b0['actors'][who];need(u['root']==v['root'] and all(u['joints'][p]==v['joints'][p] for p in u['joints'] if p not in mutable),'fixed source pelvis or legs changed')
        if k<=i or k>=j:need(a==b0,'exact action boundary pose changed')
    findings=[f for checker in (T,F,grasp) for f in checker.check(candidate,base=base)];fails=[dict(rule=f['rule'],entity=f.get('entity'),at=f.get('at'),observed=f.get('observed')) for f in findings if f['verdict']=='FAIL']
    model=GJF.numeric(S,candidate,order,cals,base);fr=model['jumps'][aid]
    # Independent geometry witness may fail (e.g. calibrated COM ballistic
    # or nominal support after upper-body change); no reuse of old witness.
    from motion import grounded_jump as GJ
    try:GJ.measure(candidate,S,base);geometry=True;why=None
    except Exception as exc:geometry=False;why=str(exc)[:300]
    okay=not fails and geometry and fr['model_feasible']
    return dict(status='NUMERIC_ARTICULATED_CANDIDATE_REMEASURED_PHYSICAL_ART_HELD' if okay else 'HOLD_BOUNDED_UPPER_BODY_CANDIDATE_FAILED_INDEPENDENT_REMEASUREMENT',channels=[list(v) for v in channels],source_phase_basis_coefficients=n,actual_flex_coefficients=x.reshape(-1,n).tolist(),native_i=[i,j],optimization_evaluations=int(solution.nfev),optimization_success=bool(solution.success),initial_residual_l2=float(np.linalg.norm(before)),candidate_residual_l2=float(np.linalg.norm(state(x))),peak_COM_target_error_m=float(np.linalg.norm(C-target_C,axis=1).max()),peak_force_target_error_N=float(np.linalg.norm(Fq-target_F,axis=1).max()),peak_angular_target_error_Nm=float(np.linalg.norm(H-target_H,axis=1).max()),independent_F3_failures=fails,independent_source_geometry_pass=geometry,source_geometry_reason=why,independent_force_model_failed_ticks=len(fr['failures']),independent_force_model_failures=fr['failures'],candidate_motion_sha256=GD.sha(candidate),actual_candidate_returned=False,physical_force_approved=False,production_release=False,required_solver_DOFs=['fully coupled pelvis, leg, shoulder, torso and ankle IK plus constrained dynamic trajectory; no source retiming or pressure relaxation'] if not okay else ['independent actual dynamic pressure, tissue, visual and current signed source approval'])
def attempt(S,M,order,cals,base):
    need(len(order['jumps'])==1,'bounded upper inverse currently one exact stationary source jump')
    target=GC.propose(S,M,order,cals,base,upper_only=True);aid=next(iter(order['jumps']));q=target['jumps'][aid]
    if q['status']!='NECESSARY_DYNAMIC_TARGET_FEASIBLE_IK_AND_PHYSICS_HELD':return dict(format=FORMAT,status='HOLD_NECESSARY_TARGET_NOT_AVAILABLE',target=q['status'],production_release=False)
    report=try_one(S,M,order,cals,base,target,aid)
    return dict(format=FORMAT,source_target_sha256=GD.sha(target),source_motion_semantic_sha256=target['motion_semantic_sha256'],result=report,physical_force_approved=False,production_release=False)
