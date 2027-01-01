"""Conservative necessary reachability of a dynamic target by fixed-leg rig.

Uses exact current calibrated parcel masses and kinematic chain lengths.
Allow every rotation in the upper-body subtree without any joint, contact,
or collision limit (strict overapproximation). If even that envelope excludes
a COM target, no torso/arm-only solution exists for that target. Inclusion
does not prove a pose, joint-angle continuity, torque, or contact feasibility.
"""
import numpy as np
from gates import temporal as T
from world import body_parcels as BP
from finish import production_cels as PC
from motion import grounded_jump_force as GJF,grounded_jump_force_diagnostics as GD
need=PC.need
FORMAT='grounded-jump-upper-body-reach-envelope-1'
def chain(frame,anchor,parents,offsets):
    radius=0.;j=frame
    while j!=anchor:
        if j not in parents or parents[j] is None:return None
        d=np.asarray(offsets[j],float);need(d.shape==(3,) and np.isfinite(d).all(),'invalid exact source bone length')
        radius+=float(np.linalg.norm(d));j=parents[j]
    return radius
def envelope(M,cal,who,anchor='spine1'):
    sk=M.skeleton[who];mass=sk.mass;rows=BP.validate(cal,sk,M.data['skeletons'][who]['sha256'],who)
    fixed=np.zeros((M.n,3));moving_mass=0.;radius_mass=0.;mutable=set();fixed_frames=set();anchor_pos=M.joint(who,anchor)
    for j,p,m in rows:
        d=chain(j,anchor,T.PARENT,sk.offsets)
        if d is None:
            pts=M.joint(who,j)[:,None,:]+np.einsum('nij,kj->nki',M.turn[who][j],p);fixed+=np.einsum('nki,k->ni',pts,m);fixed_frames.add(j)
        else:
            # The exact per-parcel norm from its frame adds at most one
            # additional radial segment. No joint angle is restricted.
            moving_mass+=float(sum(m));radius_mass+=float(np.dot(np.linalg.norm(p,axis=1)+d,m));mutable.add(j)
    need(0<moving_mass<mass and radius_mass>0 and np.isfinite(fixed).all() and np.isfinite(anchor_pos).all(),'invalid upper-body/fixed-leg parcel partition')
    return (fixed+moving_mass*anchor_pos)/mass,radius_mass/mass,tuple(sorted(mutable)),tuple(sorted(fixed_frames)),moving_mass
def exact_target(S,M,order,cals,base):
    from motion import grounded_jump_constraints as GC
    target=GC.propose(S,M,order,cals,base)
    baseline=GJF.numeric(S,M,order,cals,base);need(target['format']=='grounded-jump-constrained-target-1-bundle' and target['source_model_sha256']==GD.sha(baseline) and target['motion_semantic_sha256']==baseline['motion_semantic_sha256'] and target['source_recipe_sha256']==baseline['recipe_sha256'] and set(target['jumps'])==set(order['jumps']),'foreign exact target/source model')
    N=T.Motion(M,base);results={}
    for aid,q in order['jumps'].items():
        a=target['jumps'][aid];who=q['actor'];i,j=q['native_i'];need(a['native_i']==[i,j],'different exact native jump scope')
        if a['status']!='NECESSARY_DYNAMIC_TARGET_FEASIBLE_IK_AND_PHYSICS_HELD':
            results[aid]=dict(status='HOLD_NO_DYNAMIC_TARGET',source_status=a['status']);continue
        need([r['i'] for r in a['rows']]==list(range(i,j+1)) and a['articulated_pose_realized'] is False and a['production_release'] is False,'untrusted native candidate target scope')
        center,r,mutable,fixed,mass_moving=envelope(N,cals[aid]['body_parcels'],who)
        actual,*_=GJF.force_traces(N,cals[aid]['body_parcels'],who)
        # Actual known rig pose must already be included in the envelope.
        # Quantized FK discrepancy is bounded from the existing measured
        # serialization, NOT a physical or anatomical tolerance.
        err=2*np.sqrt(3)*float(N.q)
        need(np.max(np.linalg.norm(actual-center,axis=1)-r)<=err,'measured native FK outside conservative exact source rig envelope')
        proposed=np.array([v['COM_m'] for v in a['rows']],float);need(proposed.shape==(j-i+1,3) and np.isfinite(proposed).all(),'invalid target COM')
        excess=np.linalg.norm(proposed-center[i:j+1],axis=1)-r-err;bad=[dict(i=i+k,distance_m=float(excess[k]+r+err),minimum_outside_m=float(excess[k]),target_COM_m=proposed[k].tolist(),envelope_center_m=center[i+k].tolist()) for k in np.flatnonzero(excess>0.)]
        results[aid]=dict(status='UPPER_BODY_ONLY_TARGET_EXCLUDED' if bad else 'HOLD_TARGET_NOT_EXCLUDED_NO_INVERSE_POSE',native_i=[i,j],fixed_pelvis_and_lower_body_frames=list(fixed),unrestricted_upper_body_candidate_frames=list(mutable),upper_body_parcel_mass_kg=mass_moving,source_whole_body_mass_kg=N.skeleton[who].mass,COM_envelope_radius_m=r,serialization_position_bound_m=err,excluded_ticks=len(bad),max_outside_m=max([v['minimum_outside_m'] for v in bad],default=0.),outside=bad,required_solver_DOFs=['actual lower-body/pelvis kinematic re-solve retaining exact material sole positions, contact phases and source calibration'] if bad else ['actual continuous calibrated inverse joint trajectory within rig limits, exact pressure and angular momentum re-measurement'],articulated_pose_realized=False,physical_force_approved=False,production_release=False)
    return dict(format=FORMAT,target=target,source_target_sha256=GD.sha(target),source_model_sha256=GD.sha(baseline),jumps=results,physical_force_approved=False,production_release=False,limitation='only this target under fixed pelvis/lower-body is bounded; not all possible whole-body targets or valid articulated motion')
