"""Continuous finite set/prop visibility, independent of paint and pixels.

Convex planar faces from exact reviewed native geometry are clipped in
homogeneous camera coordinates (including the native guide near plane).
Projected regions are partitioned by other finite faces and their affine
reciprocal metric-depth difference. No bounding-box/sparse-grid visibility
claim. No actor, translucent material, hidden underside, or artwork inferred.
"""
import math
import numpy as np
from world import background_plan as B, environment_art_jobs as J
from finish import production_cels as PC
from motion import worker as W
from finish import native_guides as NG

FORMAT='finite-world-occlusion-candidate-1'
NEAR=NG.NEAR
EPS=1e-10
AREA_EPS=1e-8
MAX_FRAGMENTS=4096
MAX_FACES=128
MAX_FRAMES=4096
MAX_TOTAL_FRAGMENTS=250000
need=PC.need;wait=PC.wait

def clip(poly,normal,bias=0.):
    """Clip convex numeric polygon by n·p+b >= 0 (any dimension)."""
    p=np.asarray(poly,float);n=np.asarray(normal,float)
    if len(p)==0:return np.empty((0,len(n)))
    out=[]
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        da=float(n@a+bias);db=float(n@b+bias)
        if da>=0:out.append(a)
        if (da<0<db) or (db<0<da):out.append(a+(b-a)*(da/(da-db)))
    if not out:return np.empty((0,len(n)))
    # Remove only numerically duplicate adjacent vertices.
    clean=[]
    for z in out:
        if not clean or np.linalg.norm(z-clean[-1])>EPS:clean.append(z)
    if len(clean)>1 and np.linalg.norm(clean[0]-clean[-1])<=EPS:clean.pop()
    return np.array(clean,float).reshape(-1,len(n))

def signed_area(poly):
    if len(poly)<3:return 0.
    return float(np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1))/2)
def area(poly):return abs(signed_area(poly))
def nonempty(poly):return len(poly)>=3 and area(poly)>AREA_EPS

def project_face(cam,world,w,h):
    """Exact frustum crossing edges retained, no invalid behind-camera pixel."""
    p,n=B.polygon(np.asarray(world,float).tolist(),'finite source world face')
    q=np.c_[p,np.ones(len(p))]@cam[0].T
    for z,b in (([0,0,1],-NEAR),([1,0,0],0),([-1,0,w],0),([0,1,0],0),([0,-1,h],0)):
        q=clip(q,z,b)
        if len(q)<3:return None
    need(np.isfinite(q).all() and np.min(q[:,2])>=NEAR-EPS,'invalid finite camera clipping')
    v=q[:,:2]/q[:,2,None]
    if not nonempty(v):return None
    if signed_area(v)<0:v=v[::-1];q=q[::-1]
    dn=float(n@(p[0]-cam[1]))
    wait(abs(dn)>EPS,'camera lies on nondegenerate finite face plane')
    inv=(n@cam[2])/dn
    need(np.allclose(np.c_[v,np.ones(len(v))]@inv,1/q[:,2],atol=1e-8,rtol=1e-8),'reciprocal metric depth projection mismatch')
    return dict(poly=v,inverse_depth=inv,zmin=float(q[:,2].min()),zmax=float(q[:,2].max()),side='front' if dn<0 else 'back')

def cut_convex(poly,region):
    """Disjoint outside convex pieces and convex overlap."""
    inside=poly;outside=[]
    for a,b in zip(region,np.roll(region,-1,axis=0)):
        if not nonempty(inside):break
        e=b-a;n=np.array([-e[1],e[0]]);t=-float(n@a)
        # Boundaries have zero area, no double ownership.
        o=clip(inside,-n,-t)
        if nonempty(o):outside.append(o)
        inside=clip(inside,n,t)
    return outside,inside if nonempty(inside) else None

def partition(target,others):
    """Conservative partial order: proven closer beats ambiguity; a tie band
    weaker than metric tolerance is unresolved, never assigned by row order."""
    fragments=[('visible',target['poly'])]
    for other in others:
        if not other:continue
        next_frag=[]
        delta=other['inverse_depth']-target['inverse_depth']
        # abs(z_a-z_b)>BG.EPS follows from inverse separation > this
        # conservative bound on the actual positive metric depth product.
        tol=B.EPS/(target['zmin']*other['zmin'])
        for status,p in fragments:
            if status=='occluded':next_frag.append((status,p));continue
            outside,overlap=cut_convex(p,other['poly'])
            next_frag.extend((status,q) for q in outside)
            if overlap is None:continue
            n=delta[:2];b=float(delta[2])
            # Constant-depth differences incl. exact coplanar ties: do not
            # duplicate the whole region on an equality-valued half-plane.
            if not np.any(n):
                z=b;next_frag.append(('occluded' if z>tol else 'ambiguous' if z>=-tol else status,overlap));continue
            close=clip(overlap,n,b-tol);far=clip(overlap,-n,-b-tol)
            tie=clip(clip(overlap,n,b+tol),-n,-b+tol)
            for st,q in (('occluded',close),(status,far),('ambiguous',tie)):
                if nonempty(q):next_frag.append((st,q))
        wait(len(next_frag)<=MAX_FRAGMENTS,'finite visibility partitions exceed explicit bound; no sampled replacement')
        before=sum(area(q) for _,q in fragments);after=sum(area(q) for _,q in next_frag)
        wait(abs(before-after)<=max(1e-6,before*1e-8),'finite visibility partition numerical area loss')
        fragments=next_frag
    return fragments

def frame(L,shot,i):
    need(shot in L.shotloc and type(i) is int and i in L.cams[shot],'foreign native shot/tick')
    loc=L.shotloc[shot]['location'];cam=L.cams[shot][i];geo=L.geometry(loc,i)
    wait(len(geo)<=MAX_FACES,'finite world face roster exceeds explicit bound')
    projected={sid:project_face(cam,g['world'],L.w,L.h) for sid,g in sorted(geo.items())}
    rows=[];total=0
    for sid,g in sorted(geo.items()):
        p=projected[sid];pieces=[];counts=dict(visible=0.,occluded=0.,ambiguous=0.)
        if p is not None:
            for status,q in partition(p,[v for k,v in projected.items() if k!=sid and v is not None]):
                total+=1;counts[status]+=area(q)
                pieces.append(dict(status=status,polygon_px=q.tolist()))
        rows.append(dict(id=sid,object=g['object'],role=g['role'],material=L.mat[sid],world_m=g['world'].tolist(),side=None if p is None else p['side'],
            clipped_polygon_px=None if p is None else p['poly'].tolist(),inverse_depth_coeff=None if p is None else p['inverse_depth'].tolist(),area_px2=counts,
            fragments=pieces,status='OUTSIDE_OR_EDGE_ON' if p is None else 'VISIBLE' if counts['visible']>AREA_EPS else 'AMBIGUOUS' if counts['ambiguous']>AREA_EPS else 'OCCLUDED'))
    wait(total<=MAX_TOTAL_FRAGMENTS,'finite world frame fragment bound')
    return dict(shot=shot,i=i,location=loc,camera_sha256=B.digest(cam[0].tolist()),object_ledger=L.ledger(i),state=L.state(loc,i),surfaces=rows)

def build(M,C,P,layout,pins,work):
    # Work orders already contain exact independently reviewed source
    # claim IDs and complete all-rate view scope. Require exact common pins.
    need(work['format']==J.FORMAT and work['version']==J.RULES and W.sha(W.canon({k:v for k,v in work.items() if k!='jobs_sha256'}))==work['jobs_sha256'],'stale/incompatible exact environment work ledger')
    need(all(work['inputs'][k]==pins[k] for k in ('motion','camera','picture-plan','background-layout')),'foreign exact environment art work geometry')
    clock=B.MotionClock.from_motion(M);rates=sorted(P['fps'],key=int);need(rates and len(set(rates))==len(rates),'incomplete native rates')
    by={};models={}
    for rate in rates:
        L=B.Layout(M,layout,P,C,clock,B.export_rate(rate),*P['size']);models[str(rate)]=L;step=clock.export_step(B.export_rate(rate))
        for shot in L.shots.values():
            for i in range(*shot['i'],step):
                k=(shot['id'],i);by.setdefault(k,[]).append(dict(rate=str(rate),i=i,frame=i//step,shot=shot['id']))
    wait(len(by)<=MAX_FRAMES,'explicit geometry scope exceeds native frame bound; split request')
    jobs={};seen=set()
    for j in work['jobs']:
        need(j['scope_sha256']==W.sha(W.canon(j['scope'])) and j['id']==W.sha(W.canon({k:v for k,v in j.items() if k!='id'})),'edited source work scope/job')
        for u in j['uses']:
            token=(j['scope']['role'],j['scope']['identity'],u['rate'],u['i'],u['shot'])
            need(token not in seen,'duplicate exact environment source job use');seen.add(token)
            k=(u['shot'],u['i']);need(k in by and {x:u[x] for x in ('rate','i','frame','shot')} in by[k],'foreign exact art work use')
            jobs.setdefault((k,u['rate']),[]).append(dict(job=j['id'],scope=j['scope'],source_claims_sha256=u['source_claims_sha256']))
    need(len(seen)==work['uses_n'],'exact environment source use count differs')
    rows=[];total=0
    for (shot,i),uses in sorted(by.items(),key=lambda v:v[0][1]):
        L=models[uses[0]['rate']];f=frame(L,shot,i);expected={r['id']:r for r in f['surfaces']}
        bindings=[]
        for u in uses:
            packet=jobs.get(((shot,i),u['rate']),[])
            wait(packet,'missing exact current source work view')
            got={}
            for j in packet:
                s=j['scope'];need(s['location']==f['location'] and B.same(s['camera'],L.cams[shot][i][0].tolist()) and s['canvas']==P['size'] and s['source_refs'] and s['scene']==L.scene and s['palette']==L.locations[f['location']]['palette'] and s['state']=={k:f['state'][k] for k in ('id','weather','lighting')},'current view source/camera/state absent or stale')
                need(s['role'] in ('background','prop') and (s['identity']==f['location'] if s['role']=='background' else s['identity'] in L.roles and L.roles[s['identity']]['role']=='prop' and L.roles[s['identity']]['location']==f['location']),'foreign role/location for exact surface')
                for r in s['surfaces']:
                    need(r['id'] not in got and r['id'] in expected,'omitted/duplicate/foreign art work surface')
                    e=expected[r['id']];need(all(B.same(r[a],e[a]) for a in ('object','role','material','world_m')) and ((e['role']!='prop') if s['role']=='background' else e['role']=='prop' and e['object']==s['identity']),'art work geometry/source surface changed');got[r['id']]=j['job']
                need(PC.hx(j['source_claims_sha256']),'invalid exact source claim digest')
            need(set(got)==set(expected),'incomplete finite world source work surface coverage')
            bindings.append(dict(use=u,jobs=[dict(job=j['job'],source_claims_sha256=j['source_claims_sha256']) for j in packet]))
        total+=sum(len(r['fragments']) for r in f['surfaces']);wait(total<=MAX_TOTAL_FRAGMENTS,'finite world production scope fragment budget')
        rows.append(dict(f,source_uses=bindings))
    return dict(format=FORMAT,inputs=pins,work_sha256=B.digest(work),rates=[str(x) for x in rates],frames=rows,authority='FINITE_OPAQUE_GEOMETRY_DIAGNOSTIC_ONLY',production_release=False,holds=['visibility conditional on all selected finite faces being opaque; actual material opacity/lighting not observed','actor/costume/effects/hidden geometry and painted disocclusion not proved','edge/near clipping and reciprocal depth numerical only, not raster or actual physical evidence'])

def on_record(m,c,rec,selected,guards):
    """Future ordinary diagnostic caller: no raw source or unchecked packet.
    All current selected approvals and exact existing work-order derivation
    must stand; no diagnostic/draft promotion."""
    ids={k:J.one(rec,selected,k) for k in ('motion','camera','picture-plan','background-layout',J.KIND)}
    need(set(selected)==set(ids.values()) and all(rec[i][1]['kind']=='code' for i in guards),'exact selected world geometry and existing source work only')
    PC.approved(c,m,[*selected,*guards]);a=rec[ids[J.KIND]][1]
    work=J.data(rec,ids[J.KIND]);replay=J.derive(m,c,rec,PC.selected(a),PC.guarded(a))
    need(PC.same(work,replay),'existing source work differs from current approved independent replay')
    pins={k:PC.pin(rec[i][1]) for k,i in ids.items()}
    return build(*(J.data(rec,ids[k]) for k in ('motion','camera','picture-plan','background-layout')),pins,work)
