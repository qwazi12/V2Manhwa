"""Exact finite passive rectangular box geometry, no grip/contact approximation.

Square-plan boxes/prisms keep their existing solver code. A truly unequal
horizontal box has face-specific distances: do not pass a scalar apothem to
any reach, grip, transport, drop or impact calculation. Passive rectangles
stand at the exact authored base coordinate and support height, axis aligned
in the current stage contract, with all six finite outward faces. Placement
may use the enclosing circle (conservative), never a replacement solid.
"""
import math
from types import SimpleNamespace
import numpy as np
SQUARE_EPS=1e-9 # existing native solver exact square tolerance
CLEARANCE=.001002 # 1mm passive no-contact margin + 2um native geometry serialization

class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
def rectangular(shape):
    if not isinstance(shape,dict) or shape.get('kind')!='box':return False
    s=shape.get('size');need(isinstance(s,(list,tuple)) and len(s)==3 and all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in s),'finite positive x/y/z box size required');return abs(s[0]-s[2])>SQUARE_EPS

def faces(name,shape):
    need(rectangular(shape),'rectangle helper requires unequal horizontal dimensions');x,h,z=map(float,shape['size']);x/=2;z/=2
    # Same face labels / winding as the old square, without its radial trig
    # representation: +X, +Z, -X, -Z, top and underside.
    V=[(x,z),(-x,z),(-x,-z),(x,-z)]
    v=lambda j,y:[V[j][0],float(y),V[j][1]]
    f=[(f'{name}_side{j}',[v(j-1,0),v(j-1,h),v(j,h),v(j,0)]) for j in range(4)]
    f += [(f'{name}_top',[v(j,h) for j in range(4)][::-1]),(f'{name}_base',[v(j,0) for j in range(4)])]
    # Verify the exact encoded 6-decimal geometry meets existing surface
    # limits. Tiny faces that would disappear at native quantization HOLD.
    from motion import prop_grasp as PG
    encoded=[(i,np.round(p,6).tolist()) for i,p in f]
    need(all(PG.area(np.array(p))>=1e-4 for _,p in encoded),'rectangular box has a face below supported finite native geometry area')
    PG.Solid(PG.transformed_faces(encoded,np.eye(3),np.zeros(3)))
    return f

def passive(stage,thing):
    if not rectangular(thing['shape']):return
    name=thing['id'];at=thing.get('at',{});need('surface' in at and 'p' in at and 'held_by' not in at,f'thing {name}: unequal rectangular box initial grip/transport needs face-specific contact calibration; HOLD')
    for r in stage.get('requests',[]):
        target=r.get('target') or {}
        if target.get('thing')!=name:continue
        if r.get('verb')=='look' and set(target)=={'thing'}:continue
        if r.get('verb')=='point' and set(target)=={'thing'}:
            from motion import hand_point as HP
            try:HP.stage_record(stage,r);continue
            except (ValueError,TypeError,KeyError,StopIteration):pass
        if r.get('verb')=='turn' and set(target)=={'thing'}:
            from motion import grounded_turn as GT
            try:GT.stage_record(stage,r);continue
            except (ValueError,TypeError,KeyError,StopIteration):pass
        raise Refused(f"thing {name}: unequal rectangular box {r.get('verb')} contact/handling needs independent face-specific calibration; HOLD ({r.get('id')})")

def plan_passive(plan,pid,shape,*,held=(),visual_only=None):
    if not rectangular(shape):return
    need(pid not in held,f'thing {pid}: unequal rectangular box initial grip/transport needs face-specific contact calibration; HOLD')
    for a in plan['actions']:
        if a.get('target')!=pid:continue
        # This permits only a noncontact source target relation; the exact
        # grounded turn metric stage and actual finite solid clearance are
        # separately checked. It cannot authorize handling or a raw angle.
        if a.get('verb')=='point':
            from motion import hand_point as HP
            prop=next((q for q in plan['props'] if q['id']==pid),None)
            if prop and prop['kind']=='fixed' and prop['name'].casefold() in HP.FIXTURES and prop['prov']['kind']=='source' and not prop.get('owner') and a['role']=='told' and a['read_as']=='point' and a['prov']['kind']=='source' and a['prov']['quote'].casefold() in ('point','points','pointed','pointing') and a.get('hand') in ('Lhand','Rhand') and not any(a.get(k) for k in ('recipient','target_part','mutual')):continue
        if a.get('verb') in ('look','notice') or (a.get('verb')=='turn' and a.get('role')=='told' and (a.get('prov') or {}).get('kind')=='source' and 'toward '+pid in a.get('manner',[])) or (visual_only is not None and visual_only(plan,a)):continue
        raise Refused(f"thing {pid}: unequal rectangular box {a.get('verb')} contact/handling needs independent face-specific calibration; HOLD ({a['id']})")

def clear_actors(thing,people,joints):
    """Actual solved native joint/part capsule/patch clearance against exact
    finite closed passive material. Broad-phase AABB never misses a close
    capsule; near candidates use independent convex distance/plane clipping.
    Conservative no-touch buffer is not tissue/contact calibration.
    """
    from motion import prop_grasp as PG
    if not rectangular(thing.raw['shape']):return None
    need(thing.start is not None and np.isfinite(thing.start).all(),'passive rectangle has no actual base coordinate')
    encoded=[(i,np.round(p,6)) for i,p in thing.surfaces()]
    # Geometry in encoded world-local axes, not an assumed square; origin
    # includes serialized world position, so compare to actual rounded native
    # actor position with conservative extra quantization buffer.
    solid=PG.Solid(PG.transformed_faces(encoded,np.eye(3),np.zeros(3)));base=np.round(thing.start,6);checked=0
    def possible(q,r):
        return (q.max(1)>=solid.lo-r).all(1)&(q.min(1)<=solid.hi+r).all(1)
    for actor,P in people.items():
        J=np.asarray(P.J,float);F=np.asarray(P.F,float);need(J.ndim==3 and F.shape[:2]==J.shape[:2] and np.isfinite(J).all() and np.isfinite(F).all(),'passive rectangle clearance requires complete finite solved body tracks')
        index={j:i for i,j in enumerate(joints)}
        for name,p in P.sk.parts.items():
            i=index[p['frame']];q=J[:,i,None,:]+np.einsum('nij,kj->nki',F[:,i],np.array([p['a'],p['b']],float))-base;rad=float(p['radius'])+CLEARANCE
            for k in np.flatnonzero(possible(q,rad)):
                if solid.segment_distance(q[k,0],q[k,1])<=rad:raise Refused(f'thing {thing.id}: passive rectangular volume too close to {actor} capsule {name}, native sample {int(k)}; contact/handling requires calibration')
        for name,p in P.sk.patches.items():
            i=index[p['frame']];q=J[:,i,None,:]+np.einsum('nij,kj->nki',F[:,i],np.array(p['points'],float))-base
            for k in np.flatnonzero(possible(q,CLEARANCE)):
                if solid.patch_depth(q[k],-CLEARANCE):raise Refused(f'thing {thing.id}: passive rectangular volume too close to {actor} patch {name}, native sample {int(k)}; contact/handling requires calibration')
        for j,name in enumerate(joints):
            q=J[:,j,None,:]-base
            for k in np.flatnonzero(possible(q,CLEARANCE)):
                if solid.segment_inside(q[k,0],q[k,0],-CLEARANCE):raise Refused(f'thing {thing.id}: passive rectangular volume too close to {actor} joint {name}, native sample {int(k)}')
        checked+=len(J)
    return dict(object=thing.id,actor_ticks=checked,geometry='exact finite rectangular solid',minimum_clearance_m=CLEARANCE)
