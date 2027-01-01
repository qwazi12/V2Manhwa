"""Exact opening source passive placement, independently authored finite box.

A source says an inert prop is ON a named fixed support, not its dimensions.
Only a separately supplied, explicit closed diagnostic support cuboid, exact
floor transform and material/friction record is admitted. No invented floor
fallback, inferred shelf structure, load capacity or production approval.
"""
import math,re
from pathlib import Path
import numpy as np
from plan import passive_placement as PS,schema as X
FORMAT='passive-support-box-1';PARAM='passive_supports';HEX=re.compile('[0-9a-f]{64}\\Z')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def num(v):return type(v) in (int,float) and math.isfinite(v)
def vec(x,n):need(type(x) is list and len(x)==n and all(num(v) for v in x),'finite explicitly authored support vector required');return np.asarray(x,float)
def sha(x):return X.sha(x)
def claims(P):
    c,bad=PS.collect(P['source'],P['reader'].get('relations',[]),P['props'],P['reader']['events'])
    need(not bad and not PS.missing_named_clause(P['source'],P['props'],c),'invalid or missing passive source support assertion; no metric fallback')
    return c
def record(q):
    keys={'format','plan_sha256','claim','top','floor_surface','bounds_m','material','evidence'}
    need(type(q) is dict and set(q)==keys and q['format']==FORMAT and type(q['plan_sha256']) is str and HEX.fullmatch(q['plan_sha256']),'exact draft passive support metric record required')
    c=q['claim'];need(type(c) is dict and c.get('authority')=='OPENING_SOURCE_RELATION_ONLY_NO_METRIC_CONTACT' and all(type(c.get(k)) is str and c[k] for k in ('target','support','unit','quote')),'exact source passive placement claim required')
    t=q['top'];need(type(t) is dict and set(t)=={'id','object','local','friction','source'} and all(type(t[k]) is str and t[k] for k in ('id','object','source')) and t['object']==c['support'] and type(q['floor_surface']) is str and q['floor_surface'] and t['id']!=q['floor_surface'],'exact distinct source support top/floor required')
    f=t['friction'];need(type(f) is dict and set(f)=={'value','source'} and num(f['value']) and f['value']>0 and type(f['source']) is str and f['source'].strip(),'known independent support friction evidence required')
    mat=q['material'];need(type(mat) is dict and set(mat)=={'id','source'} and all(type(mat[k]) is str and mat[k].strip() for k in mat) and mat['id'].casefold() not in ('unknown','not stated','unspecified'),'explicit support material source required')
    e=q['evidence'];need(type(e) is dict and set(e)=={'kind','sha256','description'} and e['kind'] in ('synthetic-fixture','metric-draft') and type(e['sha256']) is str and HEX.fullmatch(e['sha256']) and type(e['description']) is str and e['description'].strip(),'independent draft closed support geometry provenance required')
    b=q['bounds_m'];need(type(b) is list and len(b)==2,'explicit independently authored cuboid bounds required');lo,hi=[vec(x,3) for x in b];need(np.min(hi-lo)>.001 and min((hi-lo)[0]*(hi-lo)[1],(hi-lo)[0]*(hi-lo)[2],(hi-lo)[1]*(hi-lo)[2])>=1e-4,'unsupported degenerate independently authored support volume')
    top=vertices(q)[0][1];need(type(t['local']) is list and len(t['local'])==4 and np.array_equal(np.asarray([vec(x,3) for x in t['local']]),np.asarray(top)),'exact top face must equal explicit authored closed cuboid, not separate guessed plane')
    return q
def vertices(q):
    x,y,z=q['bounds_m'][0];X,Y,Z=q['bounds_m'][1];v=[[x,z],[x,Z],[X,Z],[X,z]];top=[[a,Y,b] for a,b in v];base=[[a,y,b] for a,b in v]
    sid=q['top']['id'];out=[(sid,top),(sid+'_base',base[::-1])]
    for i in range(4):
        j=(i+1)%4;out.append((sid+'_wall_'+str(i),[top[j],top[i],base[i],base[j]]))
    return out
def scope(P,provided):
    c=claims(P);need(type(provided) is dict,'exact passive source support mapping required')
    if not c:
        need(not provided,'foreign passive support mapping without exact source clause');return {}
    # A shared shelf with several products needs coupled object/footprint
    # authority, not an arbitrary selection. This first route is one exact
    # object on each support (many distinct supports allowed).
    need(len({r['support'] for r in c})==len(c) and set(provided)=={r['support'] for r in c},'PASSIVE_SOURCE_SUPPORT_GEOMETRY_HOLD: each exact passive clause needs a distinct independently authored closed finite support/placement')
    V=X.View(P);states=[P['opening'],*(V.after[i] for i in V.order)]
    for r in c:
        q=record(provided[r['support']]);need(q['claim']==r and q['plan_sha256']==P['plan_sha256'],'stale/foreign exact passive clause/metric plan')
        t,s=r['target'],r['support'];initial=P['opening']['things'][s]
        need(q['floor_surface']==initial.get('at'),'exact source support ground surface differs from opening state')
        for st in states:
            a,b=st['things'][t],st['things'][s]
            need(a.get('at')==s and a.get('held_by') is None and a.get('motion')=='still' and a.get('condition')==P['opening']['things'][t].get('condition'),'source passive prop changes placement/ownership/condition; independent dynamic motion required')
            need(b.get('at')==initial.get('at') and b.get('motion')=='still' and b.get('held_by') is None and b.get('condition')==initial.get('condition'),'source fixed support changes physical state')
        for a in P['actions']:
            need(a['actor'] not in (t,s),'passive source object/support is not an animated actor')
            if a.get('target') in (t,s) or a.get('recipient') in (t,s):need(a['target']==t and a['verb'] in ('look','notice','wait','point'),'passive source prop/support interaction needs independent contact/handling; no implicit motion')
    return provided
def rot(o):
    from scipy.spatial.transform import Rotation
    q=vec(o['q'],4);need(abs(float(q@q)-1)<1e-6 and o.get('static') is True,'exact static upright support transform')
    R=Rotation.from_quat(q[[1,2,3,0]]).as_matrix();need(np.max(abs(R[:,1]-[0,1,0]))<1e-7,'only explicitly level upright support/floor geometry')
    return R,vec(o['p'],3)
def world_points(s,objects):
    R,p=rot(objects[s['object']]);return np.asarray([vec(v,3) for v in s['local']])@R.T+p
def inside(points,poly):
    a=np.asarray(poly)[:,[0,2]];b=np.asarray(points)[:,[0,2]];edge=np.roll(a,-1,axis=0)-a
    cross=lambda u,v:u[0]*v[1]-u[1]*v[0]
    need(len(a)>=3 and all(np.linalg.norm(x)>1e-8 for x in edge),'invalid finite polygon')
    sign=1 if sum(cross(x,y) for x,y in zip(a,np.roll(a,-1,axis=0)))>0 else -1
    need(all(sign*cross(e,x-v)>=-1e-8 for e,v in zip(edge,a) for x in a),'nonconvex support polygon')
    return all(sign*cross(e,x-v)>=-2e-6*np.linalg.norm(e) for e,v in zip(edge,a) for x in b)
def base_vertices(shape,p):
    if shape['kind']=='box':
        x,y,z=vec(shape['size'],3);need(min(x,y,z)>0,'nonpositive prop geometry')
        points=np.array([[-x/2,0,-z/2],[-x/2,0,z/2],[x/2,0,z/2],[x/2,0,-z/2]])
    elif shape['kind']=='prism':
        radius,height,m=shape['radius'],shape['height'],shape['sides'];need(num(radius) and num(height) and min(radius,height)>0 and type(m) is int and 4<=m<=12,'unsupported finite prism')
        points=np.array([[radius*math.cos(2*math.pi*(i+.5)/m),0,radius*math.sin(2*math.pi*(i+.5)/m)] for i in range(m)])
    else:raise ValueError('unknown passive target material geometry')
    return points+np.asarray(p)
def stage_record(S):
    records=S.get(PARAM,{})
    need(type(records) is dict,'invalid passive geometry stage record')
    objects={o['id']:o for o in S['objects']};surfaces={s['id']:s for s in S['surfaces']};things={t['id']:t for t in S['things']}
    for pid,q in records.items():
        q=record(q);c=q['claim'];t=q['top'];need(pid==c['support'] and q['plan_sha256']==S['source']['plan_sha256'] and pid in objects and pid not in things and c['target'] in things and t['id'] in surfaces and q['floor_surface'] in surfaces,'missing exact current passive object/support/floor role')
        need(surfaces[t['id']]==dict(id=t['id'],object=pid,local=t['local'],friction=t['friction'],material=q['material']['id']),'native top differs from exact authored support cuboid')
        R,p=rot(objects[pid]);floor=world_points(surfaces[q['floor_surface']],objects);top=world_points(surfaces[t['id']],objects);lower=np.asarray(vertices(q)[1][1])@R.T+p
        need(np.ptp(floor[:,1])<1e-6 and abs(lower[0,1]-floor[0,1])<=1e-6 and inside(lower,floor),'authored closed support base does not rest completely on exact finite floor')
        v=things[c['target']];at=v['at'];need(set(at)=={'surface','p'} and at['surface']==t['id'],'passive source target must be on exact named support top; no floor fallback')
        x,z=vec(at['p'],2);base=base_vertices(v['shape'],[float(x),top[0,1],float(z)])
        need(inside(base,top),'passive target complete finite base must be contained in exact support top')
        for r in S['requests']:
            target=r.get('target') or {}
            if target.get('thing')==c['target']:need(r['verb'] in ('look','idle','point'),'actual passive target contact/handling action not supported')
            if target.get('thing')==pid:raise ValueError('actual passive fixed support is no movable thing target')
    return records
def extra_faces(S):
    return [dict(id=i,object=pid,local=v,friction=q['top']['friction'],material=q['material']['id']) for pid,q in stage_record(S).items() for i,v in vertices(q)[1:]]
def target_faces(t):
    # Reconstruct actual canonical static target solid from the independently
    # registered target shape, including all walls and underside; a correct
    # base alone cannot certify a distorted prop.
    from motion import rectangular_props as RP
    name=t['id'];shape=t['shape']
    if RP.rectangular(shape):return dict(RP.faces(name,shape))
    if shape['kind']=='box':
        x,h,z=shape['size'];m=4;radius=math.hypot(x,z)/2
    else:radius,h,m=shape['radius'],shape['height'],shape['sides']
    def v(j,y):
        a=2*math.pi*(j+.5)/m;return [radius*math.cos(a),y,radius*math.sin(a)]
    out={name+'_side'+str(j):[v(j-1,0),v(j-1,h),v(j,h),v(j,0)] for j in range(m)}
    out[name+'_top']=[v(j,h) for j in range(m)][::-1];out[name+'_base']=[v(j,0) for j in range(m)]
    return out
def native_geometry(S,M):
    records=stage_record(S);objects={o['id']:o for o in M['objects']};surfaces={s['id']:s for s in M['surfaces']};stage_objects={o['id']:o for o in S['objects']};stage_surfaces={s['id']:s for s in S['surfaces']};things={t['id']:t for t in S['things']}
    out={}
    for pid,q in records.items():
        c=q['claim'];sid=q['top']['id'];t=c['target'];o=stage_objects[pid];need(objects.get(pid)==dict(id=pid,static=True,transforms=[dict(p=o['p'],q=o['q'])]),'actual static support moved or disappeared')
        exact={sid:stage_surfaces[sid],**{v['id']:v for v in extra_faces(S) if v['object']==pid}}
        need({s['id']:s for s in M['surfaces'] if s['object']==pid}==exact,'native complete closed support faces differ')
        R,p=rot(o);top=np.asarray(q['top']['local'])@R.T+p;row=objects.get(t);need(row and row['static'] is True and len(row['transforms'])==1,'actual passive target moved or vanished');tr=row['transforms'][0];at=things[t]['at'];want=[at['p'][0],float(top[0,1]),at['p'][1]]
        need(np.max(abs(np.asarray(tr['p'])-want))<=1e-6 and np.max(abs(np.asarray(tr['q'])-[1,0,0,0]))<=1e-8,'actual target is not at exact named source top placement')
        target=things[t];faces=target_faces(target);actual={s['id']:s for s in M['surfaces'] if s['object']==t}
        expected_faces={i:dict(id=i,object=t,material=target.get('material','not stated'),friction=dict(value=None,source=''),local=np.round(v,6).tolist()) for i,v in faces.items()}
        need(actual==expected_faces and M['things'][t]['mass_kg']==target['mass']['value'] and M['things'][t]['geometry']=='closed-convex','actual passive target complete authored material solid or mass differs')
        base=surfaces[t+'_base'];need(base['object']==t,'actual target base missing');pts=np.asarray(base['local'])+np.asarray(tr['p'])
        need(np.max(abs(pts[:,1]-top[0,1]))<=1e-6 and inside(pts,top),'actual target base floats/penetrates/protrudes beyond exact passive source top')
        expected=base_vertices(things[t]['shape'],want);need(len(expected)==len(pts) and all(min(np.linalg.norm(x-y) for y in expected)<=2e-6 for x in pts),'actual target footprint differs from exact authored shape')
        # Native static property/ownership track, no invented load or grips.
        state=M.get('things',{}).get(t,{}).get('grip_state');need(state==[dict(i=[0,M['samples_n']-1],holder=None,hand=None,support=sid)],'actual passive source support state not persistent')
        need(not any(z.get('a',{}).get('object') in (pid,t) or z.get('b',{}).get('object') in (pid,t) for z in M['contacts']),'unsupported actor/target material contact in passive source case')
        out[t]=dict(actor_free=True,source_support=pid,surface=sid,source_claim=c,native_i=[0,M['samples_n']-1],base_world_m=pts.tolist(),production_eligible=False,physical_status='HOLD_INDEPENDENT_SUPPORT_STRUCTURAL_CAPACITY_MATERIAL_SOURCE_AND_VISUAL_OCCLUSION')
    return out
def measure(S,M,base):
    from gates import temporal as T,support as SUP
    out=native_geometry(S,M);N=T.Motion(M,base);K=SUP.Contacts(N)
    for t,r in out.items():need(t in K.solids and r['source_support'] in K.solids,'independent closed finite support/target solid unavailable')
    # Whole static material volume separation. No extra support, collision,
    # or dynamic unrelated prop is inferred. AABB overlap is conservative
    # explicit hold, not a guessed physical contact solver.
    solids={}
    for obj in M['objects']:
        if obj['id'] not in K.solids:continue
        need(obj['static'] is True and len(obj['transforms'])==1,'passive geometry with concurrent moving solid needs coupled collision proof')
        face=K.solids[obj['id']].faces[0];points=np.concatenate([s.points for s in K.solids[obj['id']].faces]);R,p=face.at(N,face.R)[0],face.at(N,face.p)[0];world=points@R.T+p;solids[obj['id']]=(world.min(0),world.max(0))
    for t,r in out.items():
        for x in (t,r['source_support']):
            a,b=solids[x]
            for y,(c,d) in solids.items():
                if x==y:continue
                need(np.min(np.minimum(b,d)-np.maximum(a,c))<=1e-6,'actual passive support or target overlaps another closed material solid; independent collision/structure needed '+x+'/'+y)
    return out
