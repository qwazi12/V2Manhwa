"""Bounded data-only placement search for source-authorized upright carry.

The independently authored constraint record supplies a finite origin region and
explicit allowable positions; it does not authorize changing the named props,
support geometry, direction, route displacement, material or story. This search
may propose a new *draft* layout, never edit its input or accept a failed pose.
Every tried candidate goes through the native solver and its independent F3
checks. Unknown angular load limits and real calibration remain review items.
"""
import copy, hashlib, math, json
from pathlib import Path
import numpy as np
from motion import stage as ST, solve as S
from plan import approach, schema as X

FORMAT='loaded-route-placement-1'
MAX_TRIALS=8

def need(ok,why):
    if not ok:raise ValueError(why)

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def point(v):
    need(type(v) is list and len(v)==2 and all(type(x) in (int,float) and math.isfinite(x) for x in v),'invalid exact metric xz point')
    return np.array(v,dtype=float)

def region(v):
    need(type(v) is list and 3<=len(v)<=32,'finite convex origin region required')
    p=np.array([point(x) for x in v]);d=np.roll(p,-1,axis=0)-p
    need(np.min(np.linalg.norm(d,axis=1))>1e-8,'duplicate/degenerate region edge')
    # Every vertex must be strictly to one side of every nonadjacent edge.
    # This also excludes self crossing and repeated nonadjacent vertices.
    c=np.array([e[0]*(p[:,1]-a[1])-e[1]*(p[:,0]-a[0]) for a,e in zip(p,d)])
    w=1 if np.max(c)>0 else -1
    for k,row in enumerate(w*c):
        others=[j for j in range(len(p)) if j not in (k,(k+1)%len(p))]
        need(np.min(row[others])>1e-10,'region must be strictly convex and consistently wound')
    return p,d,w

def contains(x,r):
    p,d,w=r;return bool(np.min(w*(d[:,0]*(x[1]-p[:,1])-d[:,1]*(x[0]-p[:,0])))>=-1e-10)

def candidates(plan,layout,constraints,skeletons):
    """Validate independently authorized layout perturbation before any solve."""
    need(type(constraints) is dict and set(constraints)==set('format plan_sha256 layout_sha256 skeleton_sha256 actor carry origin_region_xz origin_points_xz destination_region_xz source max_trials'.split()),'placement constraints fields incomplete/foreign')
    need(constraints['format']==FORMAT and type(constraints['source']) is str and constraints['source'].strip(),'missing independent placement authority')
    need(plan.get('format')=='plan-2' and plan.get('status')=='COMPLETE' and not plan.get('unresolved') and plan['plan_sha256']==X.sha({k:v for k,v in plan.items() if k!='plan_sha256'}),'source plan incomplete/unsealed')
    need(constraints['plan_sha256']==digest(plan) and constraints['layout_sha256']==digest(layout),'stale plan/layout bytes')
    need(type(constraints['skeleton_sha256']) is dict and set(constraints['skeleton_sha256'])==set(skeletons),'rig roster differs')
    need(all(hashlib.sha256(Path(v).read_bytes()).hexdigest()==constraints['skeleton_sha256'][k] for k,v in skeletons.items()),'stale rig bytes')
    need(type(constraints['max_trials']) is int and 1<=constraints['max_trials']<=MAX_TRIALS,'invalid bounded trial budget')
    # Exactly one source witness resolves this actor/action. No unrelated actor
    # may be repositioned by this narrow operator.
    matches=[]
    for a in plan['actions']:
        if a['verb']!='reach':continue
        try:w,_=approach.supported_lift(plan,a['id'])
        except ValueError:continue
        if w and w.get('carry')==constraints['carry'] and w['actor']==constraints['actor']:matches.append(w)
    need(len(matches)==1,'candidate not bound to exact source carry witness')
    w=matches[0];a=w['actor'];rid=w['carry'];people=layout['people']
    need(a in people and people[a]['skeleton'] in skeletons,'missing source actor rig')
    # Other actor positions cannot be optimized by this operation; native
    # collision gate enforces their existence and motion.
    base=layout['requests'][rid]['params']['carry_route'];orig=point(base['origin_xz']);goal=point(base['goal_xz']);delta=goal-orig
    need(np.array_equal(point(people[a]['at']),orig),'source layout actor and route origin disagree')
    need(base['ground_surface']==people[a]['surface'],'route ground and actor floor disagree')
    need(float(np.linalg.norm(delta))>0,'missing loaded route displacement')
    oreg=region(constraints['origin_region_xz']);greg=region(constraints['destination_region_xz'])
    raw=constraints['origin_points_xz'];need(type(raw) is list and 1<=len(raw)<=32,'finite explicit candidate list required')
    pts=[point(z) for z in raw];need(len(set(tuple(x) for x in pts))==len(pts),'duplicate placement candidates')
    need(all(contains(x,oreg) and contains(x+delta,greg) for x in pts),'candidate leaves independently authorized origin/goal region')
    # Nearest native layout first, deterministic tie break on coordinate.
    pts.sort(key=lambda p:(float(np.linalg.norm(p-orig)),float(p[0]),float(p[1])))
    out=[]
    for p in pts[:constraints['max_trials']]:
        l=copy.deepcopy(layout);l['people'][a]['at']=p.tolist();r=l['requests'][rid]['params']['carry_route']
        r['origin_xz']=p.tolist();r['goal_xz']=(p+delta).tolist()
        # Request/source geometry/calibration remain byte-equivalent apart
        # from those three coordinates, never labels that imply approval.
        out.append(l)
    return w,out

def propose(plan,layout,constraints,skeletons):
    try:w,ls=candidates(plan,layout,constraints,skeletons)
    except (ValueError,KeyError,TypeError,OSError,ArithmeticError) as e:
        return None,None,dict(format=FORMAT,status='HOLD',why=str(e),attempts=[],production_eligible=False)
    attempts=[]
    def report(status,**extra):
        return dict(format=FORMAT,status=status,production_eligible=False,plan_sha256=digest(plan),base_layout_sha256=digest(layout),constraints_sha256=digest(constraints),source_witness=w,attempts=attempts,**extra)
    for l in ls:
        r=l['requests'][w['carry']]['params']['carry_route'];entry=dict(origin_xz=r['origin_xz'],goal_xz=r['goal_xz'],layout_sha256=digest(l))
        stage=ST.from_plan(plan,l);problems=ST.problems(stage)
        if problems:entry.update(status='BLOCKED',why=problems);attempts.append(entry);continue
        m,why=S.solve(stage,skeletons)
        if m is None:
            entry.update(status='BLOCKED',why=why);attempts.append(entry);continue
        # The actual solver independently runs all three F3 families for the
        # grip/release actions. Refuse missing proof or unresolved action.
        checked=m.get('solver',{}).get('independent_native_checks',{})
        if why or checked.get('failed')!=0 or checked.get('diagnostic_only') is not True:
            entry.update(status='BLOCKED',why=why or ['missing independent native proof or unresolved action']);attempts.append(entry);continue
        if any(hashlib.sha256(Path(v).read_bytes()).hexdigest()!=constraints['skeleton_sha256'][k] for k,v in skeletons.items()):
            entry.update(status='BLOCKED',why=['rig changed during solve']);attempts.append(entry);return None,None,report('HOLD',why='source rig changed')
        entry.update(status='NATIVE_DRAFT',stage_sha256=S.stage_sha(stage),native_checks=checked,unresolved_reviews=copy.deepcopy(m.get('unknown',[])));attempts.append(entry)
        return l,m,report('NATIVE_DRAFT',selected_layout_sha256=digest(l))
    return None,None,report('HOLD',why='no tried placement passed native F3; no source geometry changed')
