"""Exact source-bound fixed support regions for straight supported transport.

A counter/table is not a movable prop. This adapter only recognizes current
sealed supported-lift/source relations and separately reviewed finite plane
geometry. No inferred surface height, object volume, hand grip or force.
"""
from plan import schema as PS,approach
from world import source_fixed_support as FS
from character import skeleton as SK
import numpy as np
import math
RULE='adaptive-fixed-support-1'
class Hold(ValueError):pass
def need(v,msg):
    if not v:raise Hold(msg)
def scope(P,provided):
    need(type(provided) is dict,'exact fixed support map required')
    witnesses=[]
    for a in P['actions']:
        if a['verb']!='reach':continue
        w,_=approach.supported_lift(P,a['id'])
        if w is not None:witnesses.append(w)
        elif provided:
            w,_=approach.supported_reach(P,a['id'])
            need(w is None,'standalone supported reach not yet admitted by straight lift/carry bridge')
    if not provided:
        need(not witnesses,'exact independently authored fixed support geometry required for source transport')
        return None
    need(len(witnesses)==1,'exact one independently derived straight supported lift/carry relation required')
    w=witnesses[0];need(w['format']=='supported-lift-source-1','unknown source support relation')
    fixed={w['source_support'],w['destination_support']};need(set(provided)==fixed,'missing, duplicate or unrelated fixed source support')
    Q={q['id']:q for q in P['props']};V=PS.View(P)
    for i,d in provided.items():
        need(i in Q and Q[i]['kind']=='fixed' and type(d) is dict and set(d)=={'id','object','local','friction','source'} and d['object']==i and isinstance(d['id'],str) and d['id'] and isinstance(d['source'],str) and d['source'].strip(),'wrong exact source fixed support geometry')
        initial=P['opening']['things'][i]
        for st in [P['opening'],*(V.after[j] for j in V.order)]:
            q=st['things'][i];need(q.get('held_by') is None and q.get('motion')=='still' and q.get('at')==initial.get('at') and q.get('condition')==initial.get('condition'),'source fixed support moves, changes or is held '+i)
    need(len({q['id'] for q in provided.values()})==len(fixed),'two source supports alias one surface')
    return w

def standing_clearance(sk,ground_y,at,yaw,prop_y,prop_xz,prop_radius,prop_height,gap):
    """Conservative height-aware neutral capsule vs bounding prop cylinder.
    Only intended source holder/prop pair can use this more precise test.
    No claim actual moving IK clearance, table volume, grip or load."""
    pose={'root':{'pos':[float(at[0]),0.,float(at[1])],'yaw':float(yaw)}}
    J,F=sk.fk(pose,frames=True)
    # Floor translation derived from actual neutral foot support patches,
    # not a guessed root height or camera-plane bounding box.
    floor=min(float(q[1]) for name in ('Lsole','Rsole') for q in sk.patch(name,J,F)['points'])
    dy=ground_y-floor;center=np.asarray(prop_xz,float);bounds=[prop_y,prop_y+prop_height];checks=[]
    for part,x in sk.parts.items():
        frame=x.get('frame',x.get('joint'));a,b=x.get('axis',[x.get('a'),x.get('b')]);rad=float(x['radius'])
        need(frame in J and rad>0,'unknown exact neutral rig capsule')
        p=J[frame]+F[frame]@np.asarray(a,float)+[0,dy,0];q=J[frame]+F[frame]@np.asarray(b,float)+[0,dy,0]
        # Determine exact segment portion whose radius+gap could overlap
        # the prop's vertical interval. Then conservative x,z distance to
        # the entire overlapping segment, not a single joint or pixel.
        lo=bounds[0]-rad-gap;hi=bounds[1]+rad+gap;dy0=float(q[1]-p[1])
        if abs(dy0)<1e-12:
            if not lo<=p[1]<=hi:continue
            t0,t1=0.,1.
        else:
            t0,t1=sorted(((lo-p[1])/dy0,(hi-p[1])/dy0));t0=max(0.,t0);t1=min(1.,t1)
            if t0>t1:continue
        v=p+t0*(q-p);w=p+t1*(q-p);x0=v[[0,2]];x1=w[[0,2]];d=x1-x0
        t=float(np.clip((center-x0)@d/max(float(d@d),1e-20),0,1));dist=float(np.linalg.norm(center-(x0+t*d)))
        need(dist>=rad+prop_radius+gap-2e-6,'actual neutral rig capsule intersects supported prop footprint '+part)
        checks.append(dict(part=part,clearance_m=dist-rad-prop_radius))
    need(checks,'no overlapping height scope for intended supported reach')
    return dict(rule=RULE,scope='NEUTRAL_RIG_CAPSULES_ONLY',capsules=checks,metric_clearance_m=min(x['clearance_m'] for x in checks),limitation='finite plane and neutral actor/prop clearance only; actual native contact, force, volume and visual checks still required')
