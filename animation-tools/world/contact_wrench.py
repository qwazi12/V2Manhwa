"""Bounded contact-wrench feasibility on explicit observed support patches.

This is a numerical draft contract, not a body model, contact detector, source
approval, or inverse-dynamics certification. Inertia and dH/dt require external
measurement/validated articulated model evidence; this module never infers
angular momentum from a COM path or a static projection.

Forces at actual convex contact patch vertices are combined. No free torque,
extra support, coefficient increase, or after-solve clamp is introduced.
"""
import itertools, math
import numpy as np
from scipy.optimize import linprog
from scipy.spatial import ConvexHull
RULES='contact-wrench-feasibility-1'
EPS=1e-6

class Missing(ValueError):pass

def finite(x, shape):
    a=np.asarray(x,float)
    if a.shape!=shape or not np.isfinite(a).all():raise Missing('missing/invalid finite numeric evidence')
    return a

def intervals(x, n, *, positive=False):
    a=finite(x,(n,2))
    if np.any(a[:,0]>a[:,1]) or (positive and np.any(a[:,0]<=0)):raise Missing('invalid interval')
    return a

def _evidence(e, check):
    if not isinstance(e,dict) or e.get('status') not in ('VERIFIED','PROVISIONAL'):
        raise Missing('required evidence missing')
    refs=e.get('refs')
    if not isinstance(refs,list) or not refs or any(not isinstance(r,dict) or set(r)!= {'path','sha256'} or not isinstance(r['path'],str) or not isinstance(r['sha256'],str) or len(r['sha256'])!=64 or any(c not in '0123456789abcdef' for c in r['sha256']) for r in refs):
        raise Missing('exact evidence references required')
    # Only a caller with external provenance authority can authenticate these
    # references. Without that callback a claimed VERIFIED is unverified.
    ok=bool(check and all(check(r) for r in refs))
    return e['status']=='VERIFIED' and ok

def _corners(a):
    return itertools.product(*[list(dict.fromkeys(float(v) for v in pair)) for pair in a])

def basis(n):
    n=finite(n,(3,)); norm=np.linalg.norm(n)
    if abs(norm-1)>1e-5:raise Missing('contact normal must be explicit unit vector')
    axes=np.eye(3);seed=axes[np.argmin(abs(axes@n))]
    t=seed-n*(seed@n);t/=np.linalg.norm(t);u=np.cross(n,t)
    return np.column_stack([t,u,n])

def polygon(c):
    if c.get('mode')!='FIXED':raise Missing('only declared fixed support is implemented')
    v=np.asarray(c.get('observed_vertices_m'),float)
    a=np.asarray(c.get('anchor_vertices_m'),float)
    if v.ndim!=2 or v.shape[1:]!=(3,) or not 1<=len(v)<=8 or not np.isfinite(v).all() or a.shape!=v.shape or not np.isfinite(a).all():raise Missing('contact patch vertices missing')
    if np.max(np.linalg.norm(a-v,axis=1))>EPS:raise ValueError('actual support patch detached from its anchor')
    if len(np.unique(np.round(v,9),axis=0))!=len(v):raise ValueError('duplicate support vertices')
    B=basis(c.get('normal_world')); local=(v-v[0])@B
    if np.max(abs(local[:,2]))>EPS:raise ValueError('non-planar support patch')
    if len(v)>=3:
        if np.linalg.matrix_rank(local[:,:2],tol=1e-8)<2:raise ValueError('polygon is degenerate')
        if len(ConvexHull(local[:,:2]).vertices)!=len(v):raise ValueError('nonconvex/redundant patch vertices require explicit convex pieces')
        # Ordered convex perimeter, never silently replace a concave polygon
        # with convex support area.
        q=local[:,:2];edge=np.roll(q,-1,axis=0)-q;ne=np.roll(edge,-1,axis=0);z=edge[:,0]*ne[:,1]-edge[:,1]*ne[:,0]
        if not (np.all(z>1e-10) or np.all(z< -1e-10)):raise ValueError('support polygon not ordered convex')
    mu=float(c.get('mu',float('nan')));nl=intervals([c.get('normal_load_N')],1)[0]
    if not math.isfinite(mu) or not 0<=mu<=2 or nl[0]<0 or nl[1]<=0:raise Missing('explicit traction/contact normal limits required')
    sid=c.get('feature');phase=c.get('phase_id')
    if not isinstance(sid,str) or not sid or not isinstance(phase,str) or not phase:raise Missing('feature and phase IDs required')
    return v,B,mu,nl

def _setup(frame, body, evidence_check):
    mass=intervals([body.get('mass_kg')],1,positive=True)[0]
    inertia=intervals(body.get('principal_inertia_kg_m2'),3,positive=True)
    verified=_evidence(body.get('mass_evidence'),evidence_check) and _evidence(body.get('inertia_evidence'),evidence_check)
    # Even if one evidence item is provisional, check presence of every other.
    if not verified:
        _evidence(body.get('mass_evidence'),evidence_check);_evidence(body.get('inertia_evidence'),evidence_check)
    com=finite(frame.get('actual_com_world_m'),(3,))
    a=finite(frame.get('com_accel_world_mps2'),(3,))
    g=finite(frame.get('gravity_world_mps2'),(3,))
    ext=finite(frame.get('external_accel_world_mps2'),(3,))
    H=intervals(frame.get('angular_momentum_rate_world_Nm'),3)
    torque=intervals(frame.get('external_torque_world_Nm'),3)
    for key in ('com_evidence','external_force_evidence','angular_momentum_evidence','external_torque_evidence'):
        verified=_evidence(frame.get(key),evidence_check) and verified
    # dH/dt and external torque intervals are independent inputs, not fabricated
    # from inertia. Their difference is an enclosing torque box.
    T=np.column_stack([H[:,0]-torque[:,1],H[:,1]-torque[:,0]])
    raw=frame.get('supports')
    if not isinstance(raw,list):raise Missing('support state missing')
    contacts=[]
    for c in raw:
        if not isinstance(c,dict):raise Missing('support record invalid')
        verified=_evidence(c.get('geometry_evidence'),evidence_check) and verified
        verified=_evidence(c.get('load_evidence'),evidence_check) and verified
        contacts.append((c,*polygon(c)))
    if len({c[0]['feature'] for c in contacts})!=len(contacts):raise ValueError('duplicate support feature')
    return mass,inertia,com,a-g-ext,T,contacts,verified

def _form(com,contacts,facets):
    nv=sum(len(v) for _,v,_,_,_ in contacts);K=3*nv
    force=np.zeros((3,K));moment=np.zeros((3,K));ub=[];rhs=[];bounds=[];groups=[];idx=0
    for c,v,B,mu,nl in contacts:
        indices=[]
        for p in v:
            sl=slice(idx,idx+3);force[:,sl]=B
            moment[:,sl]=np.column_stack([np.cross(p-com,B[:,k]) for k in range(3)])
            for j in range(facets):
                th=2*math.pi*j/facets;row=np.zeros(K)
                # Inscribed friction polygon (conservative); no larger mu.
                row[sl]=[math.cos(th),math.sin(th),-mu*math.cos(math.pi/facets)]
                ub.append(row);rhs.append(0.)
            bounds += [(None,None),(None,None),(0,None)]
            indices.append(idx+2);idx+=3
        row=np.zeros(K);row[indices]=1;ub.extend([row,-row]);rhs.extend([float(nl[1]),float(-nl[0])])
        groups.append((c,v,B,mu,indices))
    return force,moment,np.asarray(ub).reshape((-1,K)) if K else np.empty((0,0)),np.asarray(rhs),bounds,groups

def _lp(com,d,mass,T,contacts,facets,exact=None):
    F,M,U,b,bounds,groups=_form(com,contacts,facets);K=F.shape[1]
    if K==0:
        # Airborne: no force/moment contact. Positive mass means reaction zero
        # only if actual ballistic acceleration matches the declared field.
        if np.linalg.norm(d)>EPS or (exact is None and (np.any(T[:,0]>EPS) or np.any(T[:,1]<-EPS))) or (exact is not None and np.linalg.norm(exact[1])>EPS):return {'feasible':False}
        return {'feasible':True,'mass_kg':float(mass[0] if exact is None else exact[0]),'contact_witnesses':[],'force_residual_N':0.,'moment_residual_Nm':0.}
    if exact is None:
        # Existential solve over the entire mass/torque box, not merely some
        # sampled corners.  F f = m*d; torque in a bounded interval.
        U2=np.column_stack([U,np.zeros(len(U))])
        U2=np.vstack([U2,np.column_stack([M,np.zeros(3)]),np.column_stack([-M,np.zeros(3)])])
        b2=np.r_[b,T[:,1],-T[:,0]]
        eq=np.column_stack([F,-d]);er=np.zeros(3)
        res=linprog(np.zeros(K+1),A_ub=U2,b_ub=b2,A_eq=eq,b_eq=er,bounds=bounds+[tuple(mass)],method='highs')
        if not res.success:
            if res.status==2:return {'feasible':False}
            raise Missing('solver did not resolve feasibility')
        x=res.x[:K];m=float(res.x[K]);torque=M@x
    else:
        m,torque=exact;res=linprog(np.zeros(K),A_ub=U,b_ub=b,A_eq=np.vstack([F,M]),b_eq=np.r_[d*m,torque],bounds=bounds,method='highs')
        if not res.success:
            if res.status==2:return {'feasible':False}
            raise Missing('solver did not resolve feasibility')
        x=res.x
    fr=float(np.linalg.norm(F@x-d*m));mr=float(np.linalg.norm(M@x-torque))
    if fr>1e-5 or mr>1e-5 or np.any(U@x>b+1e-5):raise Missing('numeric witness replay failed')
    witnesses=[]
    offset=0
    for c,v,B,mu,ix in groups:
        local=x[offset:offset+3*len(v)].reshape(-1,3);offset+=3*len(v)
        world=local@B.T
        witnesses.append({'feature':c['feature'],'phase_id':c['phase_id'],'normal_N':float(local[:,2].sum()),
                          'net_force_world_N':world.sum(0).tolist(),'vertex_forces_world_N':world.tolist(),
                          'max_vertex_friction_ratio':max([float(np.linalg.norm(z[:2])/z[2]) for z in local if z[2]>EPS] or [0.]),'declared_mu':mu})
    return {'feasible':True,'mass_kg':m,'moment_world_Nm':np.asarray(torque).tolist(),'force_residual_N':fr,'moment_residual_Nm':mr,'contact_witnesses':witnesses}

def evaluate_frame(frame,body,*,evidence_check=None,facets=16,max_lp_calls=128):
    """Existential and robust corner feasibility; no approval.
    Robust feasibility means for every value in the independent mass/torque
    interval box an adaptive force allocation exists at the same support sites.
    It does NOT mean one force allocation or a dynamic controller is proven.
    """
    if type(facets)is not int or not 8<=facets<=32 or facets%2 or type(max_lp_calls)is not int or max_lp_calls<1:raise ValueError('invalid solver bounds')
    out={'frame':frame.get('frame'),'approved':False,'pressure_approved':False,'source_pose_approved':False,'angular_model_approved':False,'rule':RULES}
    try:
        mass,I,com,d,T,contacts,verified=_setup(frame,body,evidence_check)
        ex=_lp(com,d,mass,T,contacts,facets);count=1
        out.update(evidence_verified_by_caller=verified,existential_witness=ex,mass_interval_kg=mass.tolist(),principal_inertia_intervals_kg_m2=I.tolist(),required_contact_torque_interval_Nm=T.tolist())
        if not ex['feasible']:
            math_status='INFEASIBLE_OVER_DECLARED_INTERVAL'
        else:
            corners=[(float(m),np.array(t)) for m in dict.fromkeys(mass.tolist()) for t in _corners(T)]
            failed=[];tested=0
            for m,t in corners:
                if count>=max_lp_calls:break
                z=_lp(com,d,mass,T,contacts,facets,(m,t));count+=1;tested+=1
                if not z['feasible']:failed.append({'mass_kg':m,'moment_world_Nm':t.tolist()})
            out.update(interval_corners=len(corners),tested_corners=tested,infeasible_corners=failed)
            math_status='POSSIBLE_NOT_ROBUST' if failed else ('ROBUST_FEASIBLE_CONDITIONAL' if tested==len(corners) else 'UNKNOWN_BUDGET')
        out.update(mathematical_status=math_status,lp_calls=count,status=('INFEASIBLE_VERIFIED_INPUT' if verified and math_status.startswith('INFEASIBLE') else 'NEEDS_REVIEW_NUMERIC_WITNESS' if verified and math_status=='ROBUST_FEASIBLE_CONDITIONAL' else 'UNKNOWN_OR_PROVISIONAL'))
    except (Missing, TypeError, KeyError) as e:out.update(status='UNKNOWN_MISSING_REQUIRED_INPUT',reason=str(e),mathematical_status='NOT_SOLVED',lp_calls=0)
    except ValueError as e:out.update(status='FAIL_INPUT_CONTRACT',reason=str(e),mathematical_status='NOT_SOLVED',lp_calls=0)
    return out

def evaluate_candidates(candidates,body,*,evidence_check=None,max_candidates=8,max_frames=120,max_lp_calls=1024):
    """Bounded explicit site/timing candidates; never invent an active support.
    Active feature modes must be declared on every frame. A fixed contact site
    may not slide/change phase before explicit SWING release.
    """
    if not isinstance(candidates,list) or not candidates or len(candidates)>max_candidates:raise ValueError('bounded candidate list required')
    out=[];remaining=max_lp_calls;ids=set()
    for c in candidates:
        cid=c.get('id')
        try:
            if not isinstance(cid,str) or not cid or cid in ids:raise ValueError('unique candidate ID required')
            ids.add(cid);frames=c['frames'];features=c['features']
            if not isinstance(frames,list) or not 1<=len(frames)<=max_frames or not isinstance(features,list) or len(features)!=len(set(features)) or not features:raise ValueError('invalid frame/features')
            fps=c.get('fps')
            if type(fps)is not int or not 1<=fps<=240:raise Missing('explicit candidate frame clock required')
            coms=[finite(f.get('actual_com_world_m'),(3,)) for f in frames]
            for i in range(1,len(frames)-1):
                observed=(coms[i+1]-2*coms[i]+coms[i-1])*fps**2
                if np.linalg.norm(observed-finite(frames[i].get('com_accel_world_mps2'),(3,)))>1e-4:raise ValueError('declared acceleration differs from actual central-difference COM trajectory')
            if any(type(f.get('frame'))is not int for f in frames) or any(y['frame']!=x['frame']+1 for x,y in zip(frames,frames[1:])):raise ValueError('noncontinuous candidate frames')
            # Geometry and phase validation precede all LP evaluations.
            prior={};seen=set()
            for f in frames:
                modes=f['feature_modes'];supports=f['supports']
                if set(modes)!=set(features) or any(v not in ('FIXED','SWING') for v in modes.values()):raise Missing('unknown feature support phase')
                if set(x['feature'] for x in supports)!={k for k,v in modes.items() if v=='FIXED'} or len(supports)!=len(set(x['feature'] for x in supports)):raise ValueError('support list/phase mismatch')
                now={}
                for x in supports:
                    v,B,mu,nl=polygon(x);key=x['feature'];phase=x['phase_id']
                    if key in prior:
                        oldphase,oldv,oldB,oldmu=prior[key]
                        if phase!=oldphase or oldv.shape!=v.shape or np.max(np.abs(v-oldv))>EPS or np.max(np.abs(B-oldB))>EPS or abs(oldmu-mu)>EPS:raise ValueError('locked support site/mode/traction changed without release')
                    elif (key,phase) in seen:raise ValueError('released phase ID reused')
                    now[key]=(phase,v,B,mu);seen.add((key,phase))
                prior=now
            rows=[]
            for f in frames:
                if remaining<=0:break
                r=evaluate_frame(f,body,evidence_check=evidence_check,max_lp_calls=min(128,remaining))
                remaining-=r['lp_calls'];rows.append(r)
            status='INCOMPLETE_BUDGET' if len(rows)!=len(frames) else ('NEEDS_REVIEW_NUMERIC_SEQUENCE' if all(r['status']=='NEEDS_REVIEW_NUMERIC_WITNESS' for r in rows) else 'BLOCKED_OR_UNKNOWN')
            out.append({'id':cid,'status':status,'frames':rows,'boundary_acceleration_witness_required':[frames[0]['frame'],frames[-1]['frame']],'approved':False})
        except (Missing,KeyError,TypeError) as e:out.append({'id':cid,'status':'UNKNOWN_MISSING_REQUIRED_INPUT','reason':str(e),'approved':False})
        except ValueError as e:out.append({'id':cid,'status':'FAIL_INPUT_CONTRACT','reason':str(e),'approved':False})
    return {'rule':RULES,'status':'DRAFT_CANDIDATE_EVALUATION_ONLY','candidates':out,'lp_calls':max_lp_calls-remaining,'selected_candidate':None,'approved':False}
