"""Model-neutral bounded discrete centroidal translation LP (draft).
Exact start/end position and velocity samples, explicit active contact or
ballistic, no added force or higher friction. Fixed field samples may be
iteratively replayed; angular moment/COP and limb geometry are separate.
"""
import numpy as np,math
from scipy.optimize import linprog
def solve(reference,ambient,contacts,*,fps=24,mu=.65,coupling=.6,gravity=9.81,normal_max=24.525,normal_min=.25,max_deviation=.25):
 ref=np.asarray(reference,dtype=float);F=np.asarray(ambient,dtype=float)*coupling;N=len(ref)
 if N<4 or ref.shape!=(N,3) or F.shape!=(N,3) or len(contacts)!=N or not np.isfinite(ref).all() or not np.isfinite(F).all():raise ValueError('invalid finite trajectory/field shape')
 if any(type(x) not in (bool,np.bool_) for x in contacts):raise ValueError('unknown support phase cannot imply contact or ballistic')
 if type(fps) is not int or fps<=0 or any(not math.isfinite(x) for x in (mu,coupling,gravity,normal_max,normal_min,max_deviation)) or mu<0 or not 0<=coupling<=1 or gravity<=0 or not 0<normal_min<=normal_max or max_deviation<0:raise ValueError('invalid explicit provisional parameters')
 # Only interior ticks have two-sided acceleration. First two and last two
 # samples are immutable, hence exact entrance and exit velocities.
 K=3*N;M=2*K;c=np.r_[np.zeros(K),np.ones(K)];eq=[];rhs=[];ineq=[];ibr=[]
 def row():return np.zeros(M)
 def add(a,b,kind):
  (eq if kind=='eq' else ineq).append(a);(rhs if kind=='eq' else ibr).append(b)
 for i in range(N):
  for j in range(3):
   x=i*3+j
   a=row();a[x]=1;a[K+x]=-1;add(a,ref[i,j],'ub')
   a=row();a[x]=-1;a[K+x]=-1;add(a,-ref[i,j],'ub')
 for i in range(1,N-1):
  acc=np.zeros((3,M))
  for j in range(3):
   for off,val in [(-1,1),(0,-2),(1,1)]:acc[j,(i+off)*3+j]=val*fps**2
  if not contacts[i]:
   target=F[i]+[0,-gravity,0]
   for j in range(3):add(acc[j],float(target[j]),'eq')
  else:
   # positive normal floor reaction; explicit provisional maximum bound.
   const=gravity-F[i,1]
   add(-acc[1],float(const-normal_min),'ub');add(acc[1],float(normal_max-const),'ub')
   # Inscribed 16-direction friction polytope: exact Euclidean demand cannot
   # exceed mu*N if all directional inequalities satisfy mu*cos(pi/16)*N.
   eff=mu*math.cos(math.pi/16)
   for k in range(16):
    theta=k*2*math.pi/16;u=np.array([math.cos(theta),math.sin(theta)])
    a=u[0]*acc[0]+u[1]*acc[2]-eff*acc[1]
    add(a,float(u@F[i,[0,2]]+eff*const),'ub')
 bounds=[]
 for i in range(N):
  for j in range(3):
   x=ref[i,j]
   if i in (0,1,N-2,N-1):bounds.append((x,x))
   else:bounds.append((x-max_deviation,x+max_deviation))
 bounds += [(0,None)]*K
 r=linprog(c,A_ub=np.array(ineq),b_ub=np.array(ibr),A_eq=np.array(eq) if eq else None,b_eq=np.array(rhs) if eq else None,bounds=bounds,method='highs')
 if not r.success:return {'status':'INFEASIBLE','message':r.message}
 q=r.x[:K].reshape(N,3);return {'status':'PROVISIONAL_TRANSLATION_FEASIBLE','com':q.tolist(),'approved':False,'requires_actual_field_requery':True,'requires_body_realization':True,'requires_contact_load_and_angular_dynamics':True,'max_reference_shift_m':float(np.max(np.linalg.norm(q-ref,axis=1))),'sum_l1_offset_m':float(r.fun)}

def verify_realization(rows, target_com, *, features, frames, fps=24, mu=.65,
                       coupling=.6, gravity=9.81, normal_min=.25,
                       normal_max=24.525, ballistic_tol=.02,
                       com_tol=1e-5, anchor_tol=1e-6):
    """Draft-only actual body replay contract.
    Inputs must be bound by caller to exact body realization and independently
    queried field; actual pads/feet are measured reconstructed geometry, not
    desired endpoints. Supports are explicit fixed/swing per feature, every
    frame, including boundary witnesses. Missing/unknown support cannot pass.
    Does not check anatomy, collisions, torque, pressure, source or approvals.
    """
    if len(rows)<4 or [r.get('frame') for r in rows]!=list(frames) or any(b-a!=1 for a,b in zip(frames,frames[1:])):raise ValueError('missing/out-of-order frame evidence')
    if not features or len(features)!=len(set(features)):raise ValueError('invalid declared feature set')
    target=np.asarray(target_com,float)
    if target.shape!=(len(rows),3) or not np.isfinite(target).all():raise ValueError('invalid target COM')
    if type(fps) is not int or fps<=0 or any(not math.isfinite(x) for x in (mu,coupling,gravity,normal_min,normal_max,ballistic_tol,com_tol,anchor_tol)) or mu<0 or not 0<=coupling<=1 or gravity<=0 or not 0<normal_min<=normal_max or min(ballistic_tol,com_tol,anchor_tol)<0:raise ValueError('invalid explicit limits')
    actual=[];fields=[];active=[];prior={};used=set();findings=[]
    for i,r in enumerate(rows):
        q=np.asarray(r['actual_com_m'],float);F=np.asarray(r['ambient_field_mps2'],float)
        if q.shape!=(3,) or F.shape!=(3,) or not np.isfinite(q).all() or not np.isfinite(F).all():raise ValueError('missing/invalid actual COM or field')
        if np.linalg.norm(q-target[i])>com_tol:findings.append((r['frame'],'ACTUAL_COM_TARGET_MISMATCH'))
        if set(r['support'])!=set(features):raise ValueError('missing support feature')
        now={}
        for feature,s in r['support'].items():
            if s.get('mode')=='SWING':
                if s.get('anchor_id') is not None or s.get('anchor_world_m') is not None or s.get('observed_contact_world_m') is not None:raise ValueError('swing cannot assert support')
                continue
            if s.get('mode')!='FIXED' or not isinstance(s.get('anchor_id'),str) or not s['anchor_id']:raise ValueError('unknown or incomplete support phase')
            a=np.asarray(s['anchor_world_m'],float);p=np.asarray(s['observed_contact_world_m'],float)
            if a.shape!=(3,) or p.shape!=(3,) or not np.isfinite(a).all() or not np.isfinite(p).all():raise ValueError('invalid actual support geometry')
            aid=s['anchor_id'];key=(feature,aid)
            if np.linalg.norm(a-p)>anchor_tol:findings.append((r['frame'],'DETACHED_SUPPORT_ANCHOR',feature))
            if feature in prior:
                oldid,olda=prior[feature]
                if oldid!=aid or np.linalg.norm(olda-a)>anchor_tol:findings.append((r['frame'],'FIXED_SUPPORT_MOVED_WITHOUT_RELEASE',feature))
            elif key in used:findings.append((r['frame'],'REUSED_RELEASED_PHASE_ID',feature))
            used.add(key);now[feature]=(aid,a)
        prior=now;active.append(bool(now));actual.append(q);fields.append(F)
    actual=np.asarray(actual);fields=np.asarray(fields)*coupling
    for i in range(1,len(rows)-1):
        a=(actual[i+1]-2*actual[i]+actual[i-1])*fps**2;reaction=a-fields[i]+[0,gravity,0]
        if not active[i]:
            if np.linalg.norm(reaction)>ballistic_tol:findings.append((rows[i]['frame'],'AIRBORNE_NONBALLISTIC'))
        else:
            N=reaction[1]
            if N<normal_min-.001 or N>normal_max+.001:findings.append((rows[i]['frame'],'NORMAL_OUT_OF_BOUNDS'))
            elif np.linalg.norm(reaction[[0,2]])>mu*N+1e-5:findings.append((rows[i]['frame'],'TRACTION_EXCEEDS_BOUND'))
    return {'status':'FAIL_NUMERIC_CONTRACT' if findings else 'NEEDS_REVIEW_TRANSLATIONAL_AND_FIXED_ANCHOR_ONLY',
            'findings':findings,'approved':False,'pressure_load_approved':False,'angular_dynamics_approved':False,
            'source_pose_approved':False,'boundary_acceleration_unverified':[rows[0]['frame'],rows[-1]['frame']]}
