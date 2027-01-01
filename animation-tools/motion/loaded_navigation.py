"""Source-bound conservative navigation proposal for existing upright loaded walk.

Author-provided convex centre corridors, excluded regions and explicit candidate
waypoints are policy geometry, NOT invented obstacles or a full body clearance
model. The finite ground itself is independently reconstructed from the bound
stage. Segment checks are continuous (including narrow gaps and boundary
touches), not a discretely sampled line. Curved/turn routes have no physical
solver or source-action suballocation and therefore remain HOLD. A straight
route must still execute the actual full source native solver/F3; geometric
clearance is not an animation or loaded contact acceptance.
"""
import hashlib, math, copy, heapq
from pathlib import Path
import numpy as np
from motion import route_layout as Q, stage as ST, solve as S, layout as L
from plan import approach, schema as X

FORMAT='loaded-navigation-1'
EPS=1e-10
MAX_NODES=64

def need(ok,why):
    if not ok:raise ValueError(why)

def polygon(v):
    Q.region(v)
    return L.polygon(v,'navigation region')

def clip(a,b,p,margin=0.):
    """Closed parameter interval of a continuous segment in convex halfplanes.
    Positive margin shrinks; negative margin conservatively expands.
    Return None if disjoint. Tolerances enforce forbidden edges conservatively.
    """
    lo,hi=0.,1.;v=b-a
    for n,d in zip(p['N'],p['D']):
        f=float(n@a-d-margin);r=float(n@v)
        if abs(r)<=EPS:
            if f < -EPS:return None
            continue
        k=(-EPS-f)/r
        if r>0:lo=max(lo,k)
        else:hi=min(hi,k)
        if lo>hi:return None
    return lo,hi

def segment(a,b,ground,corridors,excluded,margin):
    g=clip(a,b,ground,margin)
    if g is None or g[0]>EPS or g[1]<1-EPS:return False,'outside finite ground clearance'
    for name,p in excluded.items():
        if clip(a,b,p,-margin) is not None:return False,'crosses excluded region '+name
    # Union of allowed centre corridor intervals must cover every point,
    # including boundaries; no silently jumping an uncovered interval.
    spans=sorted(x for p in corridors.values() if (x:=clip(a,b,p)) is not None);end=0.
    for lo,hi in spans:
        if lo>end+EPS:return False,'uncovered corridor gap'
        end=max(end,hi)
    return (True,'continuous authorized geometric corridor') if end>=1-EPS else (False,'uncovered corridor endpoint')

def derive_nodes(origin,goal,explicit,ground,corridors,excluded,margin):
    """Deterministic geometric candidates, not authored turns or animation.
    Overlap portals and expanded no-go corners are generated only from the
    independently supplied polygons. Recheck every proposed point/edge.
    """
    nodes=dict(explicit);evidence={};seen={tuple(x) for x in (origin,goal,*nodes.values())}
    candidates=[]
    items=sorted(corridors.items())
    for k,p in items:candidates.append(('centre:'+k,p['center'],'authorized convex corridor centroid'))
    for i,(k,p) in enumerate(items):
        for j,q in items[i+1:]:
            cut=S.clip_convex(p['P'],q['P'])
            if len(cut)>=3 and S.area(cut)>EPS:
                candidates.append(('portal:'+k+':'+j,np.mean(cut,axis=0),'overlap of authorized corridor polygons'))
    for k,p in sorted(excluded.items()):
        for j in range(len(p['P'])):
            ii=[j-1,j];N=p['N'][ii]
            if abs(np.linalg.det(N))<=EPS:continue
            # Additional full authored margin beyond conservative expanded
            # forbidden polygon; no candidate follows its forbidden boundary.
            q=np.linalg.solve(N,p['D'][ii]-2*margin)
            candidates.append(('corner:'+k+':'+str(j),q,'offset corner of exact authored excluded region'))
    for name,p,why in candidates:
        if len(nodes)>=MAX_NODES-2:break
        if not np.isfinite(p).all() or tuple(p) in seen:continue
        if not segment(p,p,ground,corridors,excluded,margin)[0]:continue
        key='derived:'+name
        if key in nodes:continue
        nodes[key]=p;seen.add(tuple(p));evidence[key]=dict(xz=p.tolist(),why=why)
    return nodes,evidence


def graph(origin,goal,nodes,ground,corridors,excluded,margin):
    pts={'origin':origin,'goal':goal,**nodes};adj={k:[] for k in pts};edges=[]
    keys=sorted(pts)
    for i,k in enumerate(keys):
        for j in keys[i+1:]:
            ok,why=segment(pts[k],pts[j],ground,corridors,excluded,margin)
            d=float(np.linalg.norm(pts[k]-pts[j]))
            if ok and d>EPS:adj[k].append((j,d));adj[j].append((k,d))
            edges.append(dict(a=k,b=j,status='CLEAR_CENTRE_ONLY' if ok else 'BLOCKED',why=why))
    # Deterministic shortest route (distance then lexicographic path).
    queue=[(0.,('origin',))];best={};selected=None
    while queue:
        cost,path=heapq.heappop(queue);k=path[-1]
        if k in best:continue
        best[k]=cost
        if k=='goal':selected=(cost,path);break
        for j,d in adj[k]:
            if j not in path and j not in best:heapq.heappush(queue,(cost+d,path+(j,)))
    return selected,pts,edges

def prepare(plan,layout,spec,skeletons):
    keys='format plan_sha256 layout_sha256 skeleton_sha256 actor carry source ground_surface ground_clearance_m corridors excluded_regions waypoints'.split()
    need(type(spec) is dict and set(spec)==set(keys) and spec['format']==FORMAT,'invalid exact navigation authority schema')
    need(type(spec['source']) is str and spec['source'].strip(),'independently authored navigation geometry/source missing')
    need(spec['plan_sha256']==Q.digest(plan) and spec['layout_sha256']==Q.digest(layout),'stale source or metric layout')
    need(plan.get('format')=='plan-2' and plan.get('status')=='COMPLETE' and not plan.get('unresolved') and plan['plan_sha256']==X.sha({k:v for k,v in plan.items() if k!='plan_sha256'}),'invalid source plan seal')
    need(type(spec['skeleton_sha256']) is dict and set(skeletons)==set(spec['skeleton_sha256']) and all(hashlib.sha256(Path(v).read_bytes()).hexdigest()==spec['skeleton_sha256'][k] for k,v in skeletons.items()),'missing/stale exact skeleton')
    matches=[]
    for a in plan['actions']:
        if a['verb']=='reach':
            w,_=approach.supported_lift(plan,a['id'])
            if w and w.get('carry')==spec['carry'] and w['actor']==spec['actor']:matches.append(w)
    need(len(matches)==1,'missing exact told source supported carry')
    w=matches[0];p=layout['people'][w['actor']];r=layout['requests'][w['carry']]['params']['carry_route'];origin=Q.point(r['origin_xz']);goal=Q.point(r['goal_xz'])
    need(p['skeleton'] in skeletons and np.array_equal(Q.point(p['at']),origin),'actor opening metric route disagreement')
    need(spec['ground_surface']==r['ground_surface']==p['surface'],'route not on authored exact ground')
    need(np.linalg.norm(goal-origin)>=.02,'zero route displacement')
    stage=ST.from_plan(plan,layout);errors=ST.problems(stage);need(not errors,'stage geometry/source blocked: '+str(errors)[:300])
    W=S.World(stage);g=W.surfaces.get(spec['ground_surface']);need(g is not None and g['level'] and g['mu'] is not None and g['mu']>0,'unknown/moving/nonlevel loaded ground')
    ob=next(o for o in stage['objects'] if o['id']==g['object']);need(ob['static'] is True,'moving support unsupported')
    ground=polygon(g['poly'].tolist());margin=spec['ground_clearance_m'];need(type(margin) in (float,int) and math.isfinite(margin) and 0<margin<=2,'positive authored ground/no-go clearance needed')
    regs=[]
    for name in ('corridors','excluded_regions'):
        rows=spec[name];need(type(rows) is dict and len(rows)<=32 and (name!='corridors' or bool(rows)),'invalid named navigation regions')
        pol={}
        for k,v in rows.items():
            need(type(k) is str and k.strip() and type(v) is dict and set(v)=={'polygon_xz','source'} and type(v['source']) is str and v['source'].strip(),'region provenance missing')
            pol[k]=polygon(v['polygon_xz'])
            # Regions are explicit map policy, never silently extend beyond
            # finite floor or turn a non-floor surface into a travel support.
            need(all(clip(x,x,ground) is not None for x in pol[k]['P']),'navigation region lies outside finite ground')
        regs.append(pol)
    raw=spec['waypoints'];need(type(raw) is dict and len(raw)<=MAX_NODES-2,'too many waypoint candidates')
    nodes={}
    for k,v in raw.items():
        need(type(k) is str and k.strip() and k not in ('origin','goal') and not k.startswith('derived:') and type(v) is dict and set(v)=={'xz','source'} and type(v['source']) is str and v['source'].strip(),'invalid explicit waypoint provenance')
        nodes[k]=Q.point(v['xz'])
    need(len({tuple(x) for x in (origin,goal,*nodes.values())})==len(nodes)+2,'duplicate route waypoint')
    return w,stage,origin,goal,nodes,ground,*regs,float(margin)

def propose(plan,layout,spec,skeletons):
    """-> (native motion or None, explicit draft route receipt). No mutations."""
    try:
        w,st,a,b,n,g,c,e,m=prepare(plan,layout,spec,skeletons)
        n,derived=derive_nodes(a,b,n,g,c,e,m)
        found,pts,edges=graph(a,b,n,g,c,e,m)
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError,StopIteration,S.Refused) as error:
        return None,dict(format=FORMAT,status='HOLD',why=str(error),production_eligible=False)
    receipt=dict(format=FORMAT,plan_sha256=Q.digest(plan),layout_sha256=Q.digest(layout),navigation_sha256=Q.digest(spec),stage_sha256=S.stage_sha(st),source_witness=w,geometry_edges=edges,derived_waypoints=derived,geometry_status='CENTRE_ONLY',production_eligible=False)
    if found is None:return None,dict(receipt,status='HOLD',why='no authorized continuous centre route through finite ground')
    dist,path=found;vertices=[pts[k].tolist() for k in path];receipt.update(route_nodes=list(path),waypoints_xz=vertices,length_m=dist)
    direct=segment(a,b,g,c,e,m)[0]
    if not direct:
        return None,dict(receipt,status='HOLD_TURN_REQUIRED',why='geometric detour only: source carry lacks independently allocated gait/turn subphases and loaded rotational dynamics/inertia proof')
    # Choose direct route regardless of collinear graph tie; preserve all
    # original route coords, actions, prop placements, calibration.
    receipt.update(route_nodes=['origin','goal'],waypoints_xz=[a.tolist(),b.tolist()],length_m=float(np.linalg.norm(b-a)))
    M,why=S.solve(st,skeletons)
    if M is None:return None,dict(receipt,status='HOLD',why=why)
    checked=M.get('solver',{}).get('independent_native_checks',{})
    if why or checked.get('failed')!=0 or checked.get('diagnostic_only') is not True:
        return None,dict(receipt,status='HOLD',why=why or 'missing independent native physical checks')
    if any(hashlib.sha256(Path(v).read_bytes()).hexdigest()!=spec['skeleton_sha256'][k] for k,v in skeletons.items()):return None,dict(receipt,status='HOLD',why='rig changed during solve')
    return M,dict(receipt,status='NATIVE_DRAFT',native_checks=checked,unresolved_reviews=copy.deepcopy(M.get('unknown',[])))
