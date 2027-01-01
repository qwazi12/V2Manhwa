"""Bounded finite candidate terminal foot placement + reduced COM feasibility.

Input candidate anchors, local material support polygons, finite world surface
boundaries, contact windows and reach bounds must be independently authored.
No invented route, no pressure allocation or articulated swing proof. An exact
candidate receives only a numerical diagnostic. Failure to search every
candidate is HOLD_SEARCH_LIMIT, not an impossible-motion conclusion.
"""
from __future__ import annotations
import itertools,math
import numpy as np
from scipy.spatial import ConvexHull,QhullError
from motion import terminal_balance as TB
FORMAT='terminal-footfall-search-1';OUTPUT='terminal-footfall-candidate-1'
need=TB.need;finite=TB.finite;vector=TB.vector;seal=TB.seal

def validate(s):
    need(type(s) is dict and set(s)=={'format','terminal','surfaces','anchors','contacts','reach','max_trials','footprint_margin_m','evidence'} and s['format']==FORMAT,'exact bounded terminal footfall contract required')
    t=s['terminal'];need(type(t) is dict and set(t)=={'format','hz','ticks','support_plane_y_m','start','terminal_position_m','limits','samples','reference_position_m','evidence','assumptions'} and t['format']==TB.FORMAT and type(t['ticks']) is list and 8<=len(t['ticks'])<=1441 and all(type(x) is int for x in t['ticks']) and t['ticks']==list(range(t['ticks'][0],t['ticks'][0]+len(t['ticks']))),'exact terminal native clock/dynamics required')
    need(type(t['samples']) is list and len(t['samples'])==len(t['ticks']) and all(type(r) is dict and set(r)=={'i','height_m','normal_accel_mps2','friction','external_accel_xz_mps2'} and r['i']==i for i,r in zip(t['ticks'],t['samples'])),'no unregistered support polygon override or missing native dynamics')
    need(type(s['max_trials']) is int and 1<=s['max_trials']<=64 and finite(s['footprint_margin_m']) and 0<s['footprint_margin_m']<=.05,'bounded search budget and explicit finite footprint margin required')
    ev=s['evidence'];need(type(ev) is dict and set(ev)=={'kind','sha256','description'} and ev['kind'] in ('synthetic-fixture','metric-draft') and seal(ev['sha256']) and isinstance(ev['description'],str) and ev['description'].strip(),'independent material/route calibration required')
    need(type(s['surfaces']) is list and 1<=len(s['surfaces'])<=16,'finite supporting material surfaces required');surf={}
    for r in s['surfaces']:
        need(type(r) is dict and set(r)=={'id','plane_y_m','polygon_xz_m','friction','source_sha256'} and isinstance(r['id'],str) and r['id'] and r['id'] not in surf and finite(r['plane_y_m']) and r['plane_y_m']==t['support_plane_y_m'] and finite(r['friction']) and r['friction']>0 and seal(r['source_sha256']),'foreign/duplicate/sloped/uncalibrated finite supports')
        TB.polygon(r['polygon_xz_m']);surf[r['id']]=r
    need(type(s['anchors']) is list and 1<=len(s['anchors'])<=16,'explicit finite anchor groups required');anchors={}
    for a in s['anchors']:
        need(type(a) is dict and set(a)=={'id','foot','nominal_m','candidates_m','admissible_polygon_xz_m','source_sha256'} and isinstance(a['id'],str) and a['id'] and a['id'] not in anchors and a['foot'] in ('L','R') and vector(a['nominal_m']) and seal(a['source_sha256']),'exact unique actor foot/author anchor binding required')
        candidates=a['candidates_m'];need(type(candidates) is list and 1<=len(candidates)<=8 and all(vector(v) for v in candidates) and len({tuple(v) for v in candidates})==len(candidates),'finite unique authored anchor candidates required')
        _,n,b=TB.polygon(a['admissible_polygon_xz_m']);need(all(np.min(b-n@np.asarray(v))>=-TB.EPS for v in candidates),'anchor candidate outside independently authored admissible region')
        anchors[a['id']]=a
    need(type(s['contacts']) is list and 1<=len(s['contacts'])<=48,'exact material contact intervals required');contact_ids=set();used=set();coverage={i:{} for i in t['ticks']}
    for c in s['contacts']:
        need(type(c) is dict and set(c)=={'id','anchor','foot','surface','patch','yaw_deg','i','local_polygon_xz_m'} and isinstance(c['id'],str) and c['id'] and c['id'] not in contact_ids and c['anchor'] in anchors and c['foot']==anchors[c['anchor']]['foot'] and c['surface'] in surf and c['patch'] in ('sole','toe') and finite(c['yaw_deg']),'foreign/duplicate/unproved support contact')
        q=c['i'];need(type(q) is list and len(q)==2 and all(type(i) is int for i in q) and t['ticks'][0]<=q[0]<=q[1]<=t['ticks'][-1],'contact clock outside exact terminal window');TB.polygon(c['local_polygon_xz_m']);contact_ids.add(c['id']);used.add(c['anchor'])
        for i in range(q[0],q[1]+1):
            need(c['foot'] not in coverage[i],'simultaneous competing same-foot support');coverage[i][c['foot']]=c
    need(used==set(anchors) and all(coverage[i] for i in t['ticks']),'missing/unused anchor or unsupported airborne native tick')
    need(type(s['reach']) is list and 1<=len(s['reach'])<=32,'explicit finite endpoint reach constraints required');reach_keys=set();reach_anchors=set()
    for r in s['reach']:
        need(type(r) is dict and set(r)=={'a','b','max_distance_m','source_sha256'} and r['a'] in anchors and r['b'] in anchors and r['a']!=r['b'] and finite(r['max_distance_m']) and r['max_distance_m']>0 and seal(r['source_sha256']),'invalid independent calibrated anchor reach constraint');k=tuple(sorted((r['a'],r['b'])));need(k not in reach_keys,'duplicate reach constraint');reach_keys.add(k);reach_anchors.update(k)
    need(reach_anchors==set(anchors),'every anchor must have at least one exact reach constraint')
    # A new material anchor must have an explicit measured reach relation
    # to the actual opposite support when acquired, not an arbitrary unused
    # anchor elsewhere in the candidate graph.
    seen=set()
    for c in sorted(s['contacts'],key=lambda x:(x['i'][0],x['id'])):
        if c['anchor'] in seen:continue
        i=c['i'][0];other='R' if c['foot']=='L' else 'L';opp=coverage[i].get(other) or coverage.get(i-1,{}).get(other)
        if i>t['ticks'][0] or opp is not None:
            need(opp is not None and tuple(sorted((c['anchor'],opp['anchor']))) in reach_keys,'new material anchor lacks calibrated reach to actual opposite support')
        seen.add(c['anchor'])
    return surf,anchors,coverage

def world_patch(c,xy):
    a=math.radians(c['yaw_deg']);co=math.cos(a);si=math.sin(a);R=np.array([[co,si],[-si,co]])
    return np.asarray(c['local_polygon_xz_m'])@R.T+np.asarray(xy)

def materialize(s,assignment):
    surf,anchors,cover=validate(s);need(type(assignment) is dict and set(assignment)==set(anchors) and all(vector(v) and v in anchors[k]['candidates_m'] for k,v in assignment.items()),'selected anchor is not exact finite authorized candidate')
    for r in s['reach']:need(np.linalg.norm(np.asarray(assignment[r['a']])-assignment[r['b']])<=r['max_distance_m']+TB.EPS,'candidate endpoint exceeds exact calibrated reach')
    patches={}
    for c in s['contacts']:
        v=world_patch(c,assignment[c['anchor']]);_,n,b=TB.polygon(surf[c['surface']]['polygon_xz_m']);need(float(np.min(b[:,None]-n@v.T))>=s['footprint_margin_m']-TB.EPS,'actual candidate material footprint off finite tread/edge');patches[c['id']]=v
    t=dict(s['terminal'],samples=[])
    for row in s['terminal']['samples']:
        i=row['i'];active=list(cover[i].values());pts=np.vstack([patches[c['id']] for c in active]);need(finite(row['friction']) and row['friction']<=min(surf[c['surface']]['friction'] for c in active),'terminal ground friction exceeds actual selected material')
        try:h=ConvexHull(pts)
        except QhullError as e:raise TB.Refused('degenerate exact support hull') from e
        v=pts[h.vertices].tolist()
        # Qhull can retain numerically almost-collinear boundary vertices
        # when rotated sole patches share an edge. Removing such vertices
        # only SHRINKS the convex support set (never extends support).
        while len(v)>3:
            remove=None
            for j in range(len(v)):
                a,b,c=map(np.asarray,(v[j-1],v[j],v[(j+1)%len(v)]));edge=c-a;length=float(np.linalg.norm(edge))
                if length>TB.EPS and abs(float(edge[0]*(b-a)[1]-edge[1]*(b-a)[0]))/length<=2*TB.EPS:remove=j;break
            if remove is None:break
            v.pop(remove)
        poly=v;TB.polygon(poly);t['samples'].append(dict(row,support_polygon_xz_m=poly))
    return t

def verify(s,c):
    need(type(c) is dict and set(c)=={'format','spec_sha256','status','production_eligible','assignment','terminal_spec_sha256','terminal_candidate','attempts','total_candidates'} and c['format']==OUTPUT and c['spec_sha256']==TB.sha(s) and c['status']=='REDUCED_ORDER_FOOTFALL_CANDIDATE' and c['production_eligible'] is False,'stale/foreign or unqualified footfall candidate')
    _,anchors,_=validate(s);total=math.prod(len(a['candidates_m']) for a in anchors.values());attempts=c['attempts'];need(type(attempts) is list and 1<=len(attempts)<=s['max_trials'] and type(c['total_candidates']) is int and c['total_candidates']==total and len(attempts)<=total,'invalid bounded search receipt')
    for i,a in enumerate(attempts):
        selected=i==len(attempts)-1;need(type(a) is dict and set(a)==({'assignment','status'} if selected else {'assignment','status','reason'}) and (a['status']=='FEASIBLE_NUMERIC' if selected else a['status'] in ('REFUSED','UNRESOLVED') and isinstance(a['reason'],str) and a['reason']) and type(a['assignment']) is dict and set(a['assignment'])==set(anchors) and all(vector(v) and v in anchors[k]['candidates_m'] for k,v in a['assignment'].items()),'malformed advisory attempt trace')
    need(attempts[-1]['assignment']==c['assignment'] and len({TB.sha(a['assignment']) for a in attempts})==len(attempts),'selected/duplicated advisory attempt trace differs');t=materialize(s,c['assignment']);need(c['terminal_spec_sha256']==TB.sha(t),'published support hull not the exact selected material anchor geometry');return TB.verify(t,c['terminal_candidate'])

def search(s):
    _,anchors,_=validate(s);ids=sorted(anchors);choices=[sorted(anchors[k]['candidates_m'],key=lambda p:(float(np.linalg.norm(np.asarray(p)-anchors[k]['nominal_m'])**2),tuple(p))) for k in ids];total=math.prod(len(x) for x in choices)
    # Avoid combinatorial explosion: a bounded deterministic best-first heap
    # enumerates only needed index tuples, using additive nominal displacement.
    import heapq
    def score(ix):return sum(float(np.linalg.norm(np.asarray(choices[j][n])-anchors[ids[j]]['nominal_m'])**2) for j,n in enumerate(ix))
    start=(0,)*len(ids);q=[(score(start),start)];visited={start};attempts=[]
    while q and len(attempts)<s['max_trials']:
        _,ix=heapq.heappop(q);a={k:list(choices[j][ix[j]]) for j,k in enumerate(ids)}
        for j in range(len(ix)):
            if ix[j]+1<len(choices[j]):
                n=tuple(x+(z==j) for z,x in enumerate(ix))
                if n not in visited:visited.add(n);heapq.heappush(q,(score(n),n))
        try:
            t=materialize(s,a);o=TB.solve(t);c=dict(format=OUTPUT,spec_sha256=TB.sha(s),status='REDUCED_ORDER_FOOTFALL_CANDIDATE',production_eligible=False,assignment=a,terminal_spec_sha256=TB.sha(t),terminal_candidate=o,attempts=attempts+[dict(assignment=a,status='FEASIBLE_NUMERIC')],total_candidates=total);verify(s,c);return c
        except TB.Refused as e:
            reason=str(e);uncertain=isinstance(e,TB.NumericalUnresolved) or any(x in reason.lower() for x in ('time limit','not set','iteration limit','numerical difficulty','unknown model status','model_status is unknown','status code was not recognized'));attempts.append(dict(assignment=a,status='UNRESOLVED' if uncertain else 'REFUSED',reason=reason[:300]))
    status='HOLD_SEARCH_LIMIT' if q else 'HOLD_UNRESOLVED_NUMERICAL' if any(x['status']=='UNRESOLVED' for x in attempts) else 'HOLD_NO_FEASIBLE_AUTHORED_CANDIDATE'
    return dict(format=OUTPUT,spec_sha256=TB.sha(s),status=status,production_eligible=False,attempts=attempts,total_candidates=total)
