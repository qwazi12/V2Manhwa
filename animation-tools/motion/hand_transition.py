"""Native calibrated finger transition tracks (numeric only).

Angles are movements of real rig joints. A transition interpolates *only*
those degrees of freedom, never stretches finger segments, substitutes a
wrist, or asserts contact. The separately solved material wrist pose and
strict F3 contact/temporal gates remain authoritative. No scene names or
default hand dimensions enter the calculation.
"""
import math,sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
for d in ('character','grey3d'):
    if str(R/d) not in sys.path:sys.path.insert(0,str(R/d))
import skeleton as SK

def validate(side,shape):
    if side not in ('L','R') or not isinstance(shape,dict):
        raise ValueError('explicit hand side and calibrated joint movements required')
    allowed={side+f+str(n) for f in SK.FINGERS for n in (1,2,3)}
    if shape and set(shape)!=allowed:
        raise ValueError('complete real finger joint roster required')
    for j,moves in shape.items():
        required={'flex','opp'} if j==side+'thumb1' else {'flex'}
        if not isinstance(moves,dict) or set(moves)!=required:
            raise ValueError('unknown or incomplete finger movement')
        for m,v in moves.items():
            lim=SK.limit(j,m)
            if type(v) not in (int,float) or not math.isfinite(v) or not lim.lo<=v<=lim.hi:
                raise ValueError('finger movement outside anatomical calibration')
    return shape

def blend(side,closed,alpha):
    """Alpha already is the authored C2 closure from the native clock.
    Do not ease it a second time or clamp invalid values to make a pass."""
    if type(alpha) not in (int,float) or not math.isfinite(alpha) or not 0<=alpha<=1:
        raise ValueError('invalid finite closure fraction')
    validate(side,closed)
    if not closed and alpha>0:
        raise ValueError('closed hand has no calibrated shape')
    return {j:{m:float(v*alpha) for m,v in a.items()} for j,a in closed.items()}

def quintic_track(side,closed,clock,*,approach_i,acquire_i,release_i=None,open_i=None,initial=False):
    """Inclusive native finger lifecycle; acquisition and release anchor
    boundaries are exact. An already held material uses its closed pose on
    the initial tick rather than an artificial 1-tick closure.
    Opening/closing require explicit durations; no one-tick interpolation.
    This returns local finger angles only, never a physical grasp verdict.
    """
    validate(side,closed)
    end=clock.terminal_i
    for v in (approach_i,acquire_i):
        if type(v)is not int or not 0<=v<=end:raise ValueError('bad lifecycle tick')
    if initial:
        if approach_i!=0 or acquire_i!=0:raise ValueError('pre-existing grip must begin at native origin')
    elif acquire_i<=approach_i or (acquire_i-approach_i)/clock.hz<.1:
        raise ValueError('closure transition shorter than physical minimum')
    if (release_i is None)!=(open_i is None):raise ValueError('incomplete release lifecycle')
    if release_i is not None:
        if any(type(v)is not int for v in (release_i,open_i)) or not acquire_i<=release_i<open_i<=end or (open_i-release_i)/clock.hz<.1:
            raise ValueError('invalid release transition')
    def ease(u):return u**3*(10-15*u+6*u*u)
    result=[]
    for i in range(end+1):
        if i<approach_i:a=0.
        elif i<acquire_i:a=ease((i-approach_i)/(acquire_i-approach_i))
        elif release_i is None or i<=release_i:a=1.
        elif i<open_i:a=1-ease((i-release_i)/(open_i-release_i))
        else:a=0.
        result.append(blend(side,closed,a))
    return result

def material_wrist(material_center,material_frame,offset_local,orientation_local):
    """Exact wrist target relative to independently posed material anchor.
    No implicit mirroring, world-origin offset, or position-only contact."""
    c,M,d,L=map(lambda v:np.asarray(v,float),(material_center,material_frame,offset_local,orientation_local))
    if c.shape!=(3,) or d.shape!=(3,) or M.shape!=(3,3) or L.shape!=(3,3) or not all(np.isfinite(v).all() for v in (c,M,d,L)):
        raise ValueError('complete metric material transform required')
    for q in (M,L):
        if np.linalg.norm(q.T@q-np.eye(3))>1e-7 or abs(np.linalg.det(q)-1)>1e-7:
            raise ValueError('material basis must be proper rotation')
    return c+M@d,M@L

def follow_material(skeleton,side,seed_row,clock,materials,*,finger_track=None):
    """Solve actual articulated wrist using a full native material track.

    `seed_row` is the caller's independently validated real acquisition pose.
    Each tick is the observed metric center and proper material frame of the
    *same* named patch. Its identity and contact provenance must be checked
    upstream and on the combined output by F3; this function is only the
    geometric joint solver. It never fabricates a grip/contact claim.
    No later point can choose an independent elbow branch; each solution
    starts from the previous pose and conserves the acquired bend side.
    No clamping, length changes, or output upon an impossible wrist target.
    The seed's root and other joints stay fixed. Full-body load response is
    a separate simultaneous solver.
    """
    import vertical_pose as V
    if side not in ('L','R') or len(materials)!=clock.samples_n:
        raise ValueError('exact hand and native material tick coverage required')
    if finger_track is not None and len(finger_track)!=clock.samples_n:
        raise ValueError('finger track lacks full native coverage')
    J,F=V.exact_row(skeleton,seed_row);pose=V.angles(skeleton,seed_row)
    root=side+'shoulder';el=side+'elbow';w=side+'wrist'
    limb=J[w]-J[root];bend=J[el]-J[root];bend-=limb*(np.dot(bend,limb)/np.dot(limb,limb))
    if np.linalg.norm(bend)<1e-4:raise ValueError('material tracking requires a defined anatomical elbow bend')
    def record(i,r):
        if not isinstance(r,dict) or set(r)!={'i','center_m','frame'} or type(r['i'])is not int or r['i']!=i:
            raise ValueError('missing, repeated or out-of-order material tick')
        material_wrist(r['center_m'],r['frame'],[0,0,0],np.eye(3))
        return np.asarray(r['center_m'],float),np.asarray(r['frame'],float)
    c0,R0=record(0,materials[0]);d=R0.T@(J[w]-c0);L=R0.T@F[w]
    rows=[]
    for i,r in enumerate(materials):
        c,R=record(i,r);target,orientation=material_wrist(c,R,d,L)
        if finger_track is not None:
            f=validate(side,finger_track[i])
            if not f:raise ValueError('finger track must contain all joints, including explicit zero movements')
            if i==0 and any(abs(v-pose[j].get(k,0.))>1e-6 for j,m in f.items() for k,v in m.items()):
                raise ValueError('first finger pose differs from acquired seed')
            pose={**pose,**f}
        if i:
            pose,X,A=V.solve_hand(skeleton,pose,side,target,orientation,bend)
            # Check actual elbow direction, not just returned angles.
            axis=X[w]-X[root];bn=X[el]-X[root];bn-=axis*(np.dot(bn,axis)/np.dot(axis,axis))
            if float(bn@bend)<=0:raise ValueError('anatomical elbow side changed while tracking material')
        else:X,A=J,F
        if np.linalg.norm(X[w]-target)>2e-5 or np.linalg.norm(A[w]-orientation)>1e-4:
            raise ValueError('actual wrist lost acquired material transform')
        rows.append(V.serialize(skeleton,pose))
    return rows
