"""Actual bounded coupled dual-COM and material-ankle inverse jump attempt.

Preserve original nominal source COM and target calibrated COM simultaneously
using actual metric rig, fixed material ankle position and orientation, root
translation, permitted upper-body flex and exact whole-leg IK. Numerical
Newton search is an attempt, never global joint feasibility proof. Full
independent geometry, force, pressure and F3 are still decisive. No source
motion document is changed or emitted by this module.
"""
import copy
from pathlib import Path
import numpy as np
from motion import grounded_jump_constraints as GC,grounded_jump_force as GJF,grounded_jump_force_diagnostics as GD,grounded_jump_upper_inverse as UI
from motion import grounded_jump as GJ,grounded_jump_motion as GJP,vertical_pose as VP
from world import body_parcels as BP,prop_transport as PT
from gates import temporal as T,support as F,grasp
from character import skeleton as SK
from finish import production_cels as PC
need=PC.need
FORMAT='grounded-jump-coupled-inverse-1'
# Numerical FK/central difference precision only, NOT physical limits.
POSITION_NUMERICAL_M=1e-6
def material_com(J,R,groups,mass):
    return sum(J[j]*m+R[j]@p for j,m,p in groups)/mass
def local_model(N,who,cal):
    v=BP.validate(cal,N.skeleton[who],N.data['skeletons'][who]['sha256'],who)
    return [(j,float(sum(m)),np.einsum('k,kj->j',m,p)) for j,p,m in v]
def root_box(sk,root_position,root_orientation,feet):
    lo=np.full(3,-np.inf);hi=np.full(3,np.inf)
    for side,(ankle,_) in feet.items():
        reach=float(np.linalg.norm(sk.offset[side+'knee'])+np.linalg.norm(sk.offset[side+'ankle']))
        center=ankle-root_orientation@sk.offset[side+'hip']-root_position
        lo=np.maximum(lo,center-reach);hi=np.minimum(hi,center+reach)
    need(np.isfinite([lo,hi]).all() and np.all(lo<=1e-8) and np.all(hi>=-1e-8),'original source root outside both actual bone-length reaches')
    return np.minimum(lo,0.),np.maximum(hi,0.)
def channels(base_pose):
    roles=[];lo=[];hi=[]
    for ch in UI.CHANNELS:
        a=-np.inf;b=np.inf
        for j in ch:
            value=base_pose[j]['flex'];lim=SK.limit(j,'flex');a=max(a,lim.hard_lo-value);b=min(b,lim.hard_hi-value)
        need(a<=1e-5 and b>=-1e-5,'original source flex outside hard rig limits')
        a=min(a,0.);b=max(b,0.)
        if b-a>1e-7:roles.append(ch);lo.append(np.radians(a));hi.append(np.radians(b))
    return roles,np.array(lo),np.array(hi)
def damped(evaluate,x0,lo,hi,*,max_iterations=7,tolerance=POSITION_NUMERICAL_M):
    """Deterministic local actual-FK equality solver with bounded trials.
    No failed IK sample becomes evidence or a point on the curve.
    """
    x=np.clip(np.asarray(x0,float),lo,hi);r,pose=evaluate(x);blocked=set();n_eval=1
    if np.max(np.abs(r))<=tolerance:return x,pose,r,dict(iterations=0,evaluations=n_eval,blocked_columns=[],status='DUAL_COM_IK_NUMERIC_TARGET_MET')
    k=-1;why='local iteration budget exhausted'
    for k in range(max_iterations):
        cols=[]
        for c in range(len(x)):
            eps=1e-5 if c<3 else 1e-4;col=None
            for sign in (1.,-1.):
                v=x.copy();v[c]=np.clip(v[c]+eps*sign,lo[c],hi[c]);step=v[c]-x[c]
                if abs(step)<1e-10:continue
                try:rr,p=evaluate(v);n_eval+=1;col=(rr-r)/step;break
                except (ValueError,ArithmeticError,RuntimeError):blocked.add(c)
            cols.append(np.zeros_like(r) if col is None else col)
        A=np.array(cols).T;delta=np.linalg.lstsq(A,-r,rcond=1e-8)[0]
        if not np.isfinite(delta).all() or np.linalg.norm(delta)<1e-10:why='finite local rig Jacobian lacks needed dual-COM correction direction';break
        old=float(np.linalg.norm(r));changed=False
        for shrink in range(9):
            v=np.clip(x+delta*(.5**shrink),lo,hi)
            if np.array_equal(v,x):continue
            try:rr,p=evaluate(v);n_eval+=1
            except (ValueError,ArithmeticError,RuntimeError):continue
            if np.linalg.norm(rr)<old-1e-12:x,r,pose=v,rr,p;changed=True;break
        if not changed:why='all source-rig legal trials failed to reduce dual-COM residual';break
        if np.max(np.abs(r))<=tolerance:return x,pose,r,dict(iterations=k+1,evaluations=n_eval,blocked_columns=sorted(blocked),status='DUAL_COM_IK_NUMERIC_TARGET_MET')
    return x,pose,r,dict(iterations=k+1,evaluations=n_eval,blocked_columns=sorted(blocked),status='HOLD_DUAL_COM_LOCAL_IK_UNRESOLVED',reason=why)
def source_row(sk,row0,groups,mass,cal_target,nom_target,seed=None):
    base=VP.angles(sk,row0);J,R=sk.fk(base,frames=True);root=np.array(base['root']['pos']);rootR=R['pelvis'];feet={s:(J[s+'ankle'].copy(),R[s+'ankle'].copy()) for s in 'LR'}
    lo,hi=root_box(sk,root,rootR,feet);roles,l,h=channels(base);lo=np.r_[lo,l];hi=np.r_[hi,h];cache={}
    target=np.r_[cal_target,nom_target]
    def evaluate(x):
        shift=x[:3].copy();key=tuple(float(v) for v in shift)
        if key not in cache:
            if np.array_equal(shift,np.zeros(3)):p=base
            else:
                p=dict(base);p['root']=dict(base['root'],pos=(root+shift).tolist())
                for s,(pt,orient) in feet.items():p=VP.fixed_leg(sk,p,s,pt,orient)
            cache[key]=p
        p=dict(cache[key])
        for ch,v in zip(roles,x[3:]):
            for j in ch:p[j]=dict(base[j],flex=base[j]['flex']+float(np.degrees(v)))
        J,R=sk.fk(p,frames=True)
        need(all(np.linalg.norm(J[s+'ankle']-pt)<=.000004 and np.linalg.norm(R[s+'ankle']-orient)<=.00004 for s,(pt,orient) in feet.items()),'actual material ankle anchor/orientation detached')
        actual=np.r_[material_com(J,R,groups,mass),F.mass_centre(lambda a:J[a])]
        return actual-target,(p,J,R)
    x0=np.zeros(len(lo))
    r0,p0=evaluate(x0)
    if seed is not None and len(seed)==len(x0):
        x=np.clip(np.asarray(seed),lo,hi)
        try:r,p=evaluate(x)
        except (ValueError,ArithmeticError,RuntimeError):r,p=r0,p0
        else:
            if np.linalg.norm(r)<np.linalg.norm(r0):x0=x
    x,(pose,J,R),res,status=damped(evaluate,x0,lo,hi)
    row=VP.serialize(sk,pose);row['root']['p']=np.round(row['root']['p'],6).tolist();row['root']['q']=np.round(row['root']['q'],9).tolist()
    row['joints']={k:np.round(v,6).tolist() for k,v in row['joints'].items()};row['local']={k:np.round(v,9).tolist() for k,v in row['local'].items()}
    return row,x,res,status
def attempt(S,M,order,cals,base):
    need(len(order['jumps'])==1,'exact one stationary source jump')
    target=GC.propose(S,M,order,cals,base,upper_only=True);aid=next(iter(order['jumps']));q=target['jumps'][aid]
    if q['status']!='NECESSARY_DYNAMIC_TARGET_FEASIBLE_IK_AND_PHYSICS_HELD':return dict(format=FORMAT,status='HOLD_NECESSARY_REACH_TARGET_NOT_AVAILABLE',target=q['status'],physical_force_approved=False,production_release=False)
    src=order['jumps'][aid];who=src['actor'];i,j=src['native_i'];N=T.Motion(M,base);sk=SK.load(Path(base)/M['skeletons'][who]['path']);mass=N.skeleton[who].mass
    groups=local_model(N,who,cals[aid]['body_parcels']);nominal=F.mass_centre(lambda k:N.joint(who,k));C0,*_=GJF.force_traces(N,cals[aid]['body_parcels'],who)
    desired=np.array([r['COM_m'] for r in q['rows']]);candidate=copy.deepcopy(M);seed=None;unresolved=[];progress=[]
    for k in range(i+1,j):
        c=desired[k-i];n=nominal[k];row0=M['samples'][k]['actors'][who]
        # Preserve original bytes exactly when target already met within
        # source positional serialization; no fake altered source row.
        if np.max(np.abs(c-C0[k]))<=POSITION_NUMERICAL_M:continue
        try:
            row,x,res,st=source_row(sk,row0,groups,mass,c,n,seed);seed=x
        except (ValueError,ArithmeticError,RuntimeError) as exc:
            unresolved.append(dict(i=k,status='HOLD_SOURCE_RIG_IK_TRIAL_REFUSED',reason=str(exc)[:220]));seed=None;continue
        candidate['samples'][k]['actors'][who]=row
        progress.append(dict(i=k,iterations=st['iterations'],evaluations=st['evaluations'],root_delta_m=x[:3].tolist(),upper_flex_delta_deg=np.degrees(x[3:]).tolist(),max_dual_COM_numeric_residual_m=float(np.max(np.abs(res)))))
        if st['status']!='DUAL_COM_IK_NUMERIC_TARGET_MET':unresolved.append(dict(i=k,**st,calibrated_delta_m=res[:3].tolist(),nominal_delta_m=res[3:].tolist()))
    # Candidate remains a separate in-memory motion test; strip old exact
    # proof receipts; original source, source phase, contact geometry and ID
    # roster must remain unchanged.
    for k in ('grounded_jump_witness','independent_native_checks',GJP.RECEIPT):candidate.get('solver',{}).pop(k,None)
    need(all(candidate[k]==M[k] for k in ('contacts','objects','surfaces','events','parents','skeletons','hz','samples_n')),'native source clock/contact/world scope changed')
    need(candidate['samples'][i]==M['samples'][i] and candidate['samples'][j]==M['samples'][j],'exact source action boundary pose changed')
    O=T.Motion(candidate,base);ca,aa,ha,*_=GJF.force_traces(O,cals[aid]['body_parcels'],who);no=F.mass_centre(lambda k:O.joint(who,k))
    sole={}
    for s in 'LR':
        patch=N.patch(who,s+'sole');new=O.patch(who,s+'sole');p=N.place(who,patch,patch['points']);pn=O.place(who,new,new['points']);sole[s]=float(np.linalg.norm(pn-p,axis=2).max())
    finds=[f for checker in (T,F,grasp) for f in checker.check(candidate,base=base)];fails=[dict(rule=f['rule'],entity=f.get('entity'),at=f.get('at'),observed=f.get('observed')) for f in finds if f['verdict']=='FAIL']
    try:geom=GJ.measure(candidate,S,base);geometry=True;why=None
    except Exception as exc:geometry=False;why=str(exc)[:400]
    try:report=GJF.numeric(S,candidate,order,cals,base);r=report['jumps'][aid];force_feasible=r['model_feasible'];force_fails=r['failures'];force_reason=None
    except Exception as exc:force_feasible=False;force_fails=[];force_reason=str(exc)[:400]
    c_err=float(np.linalg.norm(ca[i:j+1]-desired,axis=1).max());n_err=float(np.linalg.norm(no[i:j+1]-nominal[i:j+1],axis=1).max())
    ref_force=np.array([v['force_N'] for v in q['rows']]);ref_moment=np.array([v['moment_about_COM_Nm'] for v in q['rows']]);actual_force=mass*(aa[i:j+1]+[0,PT.G,0])
    okay=not unresolved and not fails and geometry and force_feasible and all(v<=1e-5 for v in sole.values())
    return dict(format=FORMAT,status='NUMERIC_COUPLED_CANDIDATE_REMEASURED_PHYSICAL_ART_HELD' if okay else 'HOLD_ACTUAL_COUPLED_NATIVE_CANDIDATE_UNRESOLVED',native_i=[i,j],source_motion_sha256=target['motion_semantic_sha256'],source_target_sha256=GD.sha(target),candidate_motion_sha256=GD.sha(candidate),source_retimed=False,pressure_cap_relaxed=False,friction_relaxed=False,material_sole_max_drift_m=sole,actual_dual_COM_local_unresolved_ticks=unresolved,actual_dual_COM_solved_ticks=len(progress)-sum(x['status']=='HOLD_DUAL_COM_LOCAL_IK_UNRESOLVED' for x in unresolved),numeric_source_pose_preserved_ticks=j-i-1-len(progress)-sum(x['status']=='HOLD_SOURCE_RIG_IK_TRIAL_REFUSED' for x in unresolved),max_calibrated_COM_target_error_m=c_err,max_nominal_source_COM_error_m=n_err,peak_force_target_error_N=float(np.linalg.norm(actual_force-ref_force,axis=1).max()),peak_moment_target_error_Nm=float(np.linalg.norm(ha[i:j+1]-ref_moment,axis=1).max()),actual_root_flex_progress=progress,independent_F3_failures=fails,independent_source_geometry_pass=geometry,source_geometry_reason=why,independent_force_model_feasible=force_feasible,independent_force_model_failures=force_fails,independent_force_model_reason=force_reason,actual_candidate_returned=False,physical_force_approved=False,production_release=False,required_solver_constraints=['continuous whole-body angular momentum / exact calibrated pressure-capacity across all native ticks, in addition to dual COM and fixed material soles; remeasure actual full FK and strict F3'] if not okay else ['independent actual source dynamic force/calibration and visual acceptance'])
