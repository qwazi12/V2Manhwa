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
from finish import production_cels as PC, production_cel_worker as CW
from world import source_proof as SP, geometry_roles as GR
from studio import role_output as RO
from pathlib import Path
from motion import worker as W
from finish import native_guides as NG

KIND='finite-world-occlusion-candidate'
FORMAT=KIND+'-3';RULES=FORMAT;WORKER='world/finite_occlusion.py'
ROLES=('background-layout','motion','camera','picture-plan',J.KIND)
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
    fragments=[('visible' if target.get('opaque_blocker',True) else 'ambiguous',target['poly'])]
    for other in others:
        if not other:continue
        next_frag=[];near_status='occluded' if other.get('opaque_blocker',True) else 'ambiguous'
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
                z=b;next_frag.append((near_status if z>tol else 'ambiguous' if z>=-tol else status,overlap));continue
            close=clip(overlap,n,b-tol);far=clip(overlap,-n,-b-tol)
            tie=clip(clip(overlap,n,b+tol),-n,-b+tol)
            for st,q in ((near_status,close),(status,far),('ambiguous',tie)):
                if nonempty(q):next_frag.append((st,q))
        wait(len(next_frag)<=MAX_FRAGMENTS,'finite visibility partitions exceed explicit bound; no sampled replacement')
        before=sum(area(q) for _,q in fragments);after=sum(area(q) for _,q in next_frag)
        wait(abs(before-after)<=max(1e-6,before*1e-8),'finite visibility partition numerical area loss')
        fragments=next_frag
    return fragments

def frame(L,shot,i,*,surface_scope=None,material_roles=None):
    need(shot in L.shotloc and type(i) is int and i in L.cams[shot],'foreign native shot/tick')
    loc=L.shotloc[shot]['location'];cam=L.cams[shot][i];geo=L.geometry(loc,i)
    if surface_scope is not None:
        need(set(surface_scope)<=set(geo),'foreign isolated work face')
        geo={sid:g for sid,g in geo.items() if sid in surface_scope}
    wait(len(geo)<=MAX_FACES,'finite world face roster exceeds explicit bound')
    projected={sid:project_face(cam,g['world'],L.w,L.h) for sid,g in sorted(geo.items())}
    if material_roles is not None:
        need(set(geo)<=set(material_roles),'missing exact finite material role scope')
        for sid,p in projected.items():
            if p is not None:p['opaque_blocker']=material_roles[sid]['conditional_opaque_blocker']
    rows=[];total=0
    for sid,g in sorted(geo.items()):
        p=projected[sid];pieces=[];counts=dict(visible=0.,occluded=0.,ambiguous=0.)
        if p is not None:
            for status,q in partition(p,[v for k,v in projected.items() if k!=sid and v is not None]):
                total+=1;counts[status]+=area(q)
                pieces.append(dict(status=status,polygon_px=q.tolist()))
        rows.append(dict(id=sid,object=g['object'],role=g['role'],material=L.mat[sid],world_m=g['world'].tolist(),side=None if p is None else p['side'],
            clipped_polygon_px=None if p is None else p['poly'].tolist(),inverse_depth_coeff=None if p is None else p['inverse_depth'].tolist(),area_px2=counts,
            material_role=None if material_roles is None else material_roles[sid],fragments=pieces,status='OUTSIDE_OR_EDGE_ON' if p is None else 'VISIBLE' if counts['visible']>AREA_EPS else 'AMBIGUOUS' if counts['ambiguous']>AREA_EPS else 'OCCLUDED'))
    wait(total<=MAX_TOTAL_FRAGMENTS,'finite world frame fragment bound')
    return dict(shot=shot,i=i,location=loc,camera_sha256=B.digest(cam[0].tolist()),object_ledger=L.ledger(i),state=L.state(loc,i),surfaces=rows)

def material_scope(M,layout,pins,roles):
    """Independent geometry-role result must name every current exact surface,
    object/pose/material and location. Pure numeric validation complements
    the actual registered upstream rederive, not a caller approval."""
    if roles is None:
        need(GR.KIND not in pins,'omitted explicitly selected geometry roles')
        return None
    need(GR.KIND in pins and pins[GR.KIND]['kind']==GR.KIND and pins[GR.KIND]['sha256']==W.sha(W.canon(roles)+b'\n') and roles['format']==GR.FORMAT and roles['production_release'] is False,'foreign exact diagnostic source geometry role pin')
    need(all(roles['inputs'][k]==pins[k] for k in ('motion','background-layout')),'foreign source geometry role motion/layout')
    obs=B.index(M['objects'],'id','motion geometry objects')
    geo=B.index(M['surfaces'],'id','motion geometry surfaces');loc=B.index(layout['objects'],'id','world locations')
    by=B.index(roles['objects'],'id','independent geometry-role objects')
    need(set(by)==set(obs)==set(loc),'incomplete registered source geometry role object scope')
    out={}
    for oid,o in by.items():
        native=obs[oid];faces=[s for s in geo.values() if s['object']==oid]
        need(o['location']==loc[oid]['location'] and o['role']==loc[oid]['role'] and o['static']==native['static'] and o['native_transforms_sha256']==B.digest(native['transforms']) and o['native_transforms_n']==len(native['transforms']) and o['geometry_sha256']==GR.geometry_digest(faces),'foreign location/pose/geometry in source role')
        need(o['topology'] in GR.TOPOLOGY,'unknown geometry topology model')
        rows=B.index(o['faces'],'id','geometry-role faces');need(set(rows)=={s['id'] for s in faces},'omitted/foreign location role face')
        for sid,r in rows.items():
            s=geo[sid]
            need(r['object']==oid and r['source_geometry_sha256']==B.digest(s) and r['material']==s['material'] and r['author_role'] in GR.BOUNDARY and r['optical_model'] in GR.OPTICAL,'foreign source role geometry/material')
            need(r['opaque_visibility_candidate']==(r['optical_model']=='OPAQUE_MODEL'),'contradictory source opaque model claim')
            opaque=o['topology']!='UNKNOWN' and r['author_role'] in ('CONTACT_BOUNDARY','SUPPORT_CANDIDATE') and r['optical_model']=='OPAQUE_MODEL'
            out[sid]=dict(object=oid,location=o['location'],topology=o['topology'],author_role=r['author_role'],optical_model=r['optical_model'],conditional_opaque_blocker=opaque,actual_opacity_verified=False)
    need(set(out)==set(geo),'omitted exact source role coverage')
    return out

def build(M,C,P,layout,pins,work,*,geometry_roles=None):
    # Work orders already contain exact independently reviewed source
    # claim IDs and complete all-rate view scope. Require exact common pins.
    need(work['format']==J.FORMAT and work['version']==J.RULES and W.sha(W.canon({k:v for k,v in work.items() if k!='jobs_sha256'}))==work['jobs_sha256'],'stale/incompatible exact environment work ledger')
    need(all(work['inputs'][k]==pins[k] for k in ('motion','camera','picture-plan','background-layout')),'foreign exact environment art work geometry')
    material_roles=material_scope(M,layout,pins,geometry_roles)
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
        L=models[uses[0]['rate']];f=frame(L,shot,i,material_roles=material_roles);expected={r['id']:r for r in f['surfaces']}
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
            # Actual art work isolates actor-free background and each prop.
            # Never use combined-scene occlusion to erase independent art
            # obligations: each isolated source view gets its own partition.
            obligations=[]
            for j in packet:
                s=j['scope'];own={r['id'] for r in s['surfaces']}
                isolated=frame(L,shot,i,surface_scope=own,material_roles=material_roles)
                q=[]
                for r in isolated['surfaces']:
                    scene=expected[r['id']]
                    q.append(dict(surface=r['id'],material_role=r['material_role'],isolated_visibility=r['status'],isolated_area_px2=r['area_px2'],
                        scene_visibility=scene['status'],scene_area_px2=scene['area_px2'],
                        visible_face_art_required_this_isolated_view=r['area_px2']['visible']>AREA_EPS,
                        source_art_obligation='VISIBLE_SOURCE_ART_REQUIRED' if r['area_px2']['visible']>AREA_EPS else 'AMBIGUOUS_SOURCE_ART_HOLD' if r['area_px2']['ambiguous']>AREA_EPS else 'HIDDEN_THIS_VIEW_ONLY_NO_ART_WAIVER',
                        unresolved_geometry_visibility=r['area_px2']['ambiguous']>AREA_EPS,
                        hidden_surface_art_not_waived=True))
                obligations.append(dict(job=j['job'],role=s['role'],identity=s['identity'],source_claims_sha256=j['source_claims_sha256'],faces=q,
                    explicit_sky=s['sky'] is not None,
                    geometry_visibility_only=True,actual_opaque_art_verified=False,actual_source_art_obligation_waived=False))
            bindings.append(dict(use=u,jobs=obligations))
        total+=sum(len(r['fragments']) for r in f['surfaces']);wait(total<=MAX_TOTAL_FRAGMENTS,'finite world production scope fragment budget')
        rows.append(dict(f,source_uses=bindings))
    return dict(format=FORMAT,inputs=pins,work_sha256=B.digest(work),rates=[str(x) for x in rates],frames=rows,authority='FINITE_OPAQUE_GEOMETRY_DIAGNOSTIC_ONLY' if geometry_roles is None else 'DOCUMENTARY_MATERIAL_ROLE_CONDITIONAL_FINITE_GEOMETRY_ONLY',production_release=False,holds=['visibility conditional on all selected finite faces being opaque; actual material opacity/lighting not observed' if geometry_roles is None else 'only explicit documentary opaque contact/support face candidates can conditionally occlude; nonopaque, unknown and visual-only face overlaps remain ambiguous; actual opacity/lighting not observed','actor/costume/effects/hidden geometry and painted disocclusion not proved','edge/near clipping and reciprocal depth numerical only, not raster or actual physical evidence'])

def on_record(m,c,rec,selected,guards):
    """Future ordinary diagnostic caller: no raw source or unchecked packet.
    All current selected approvals and exact existing work-order derivation
    must stand; no diagnostic/draft promotion."""
    ids={k:J.one(rec,selected,k) for k in ROLES}
    base=[ids[k] for k in ROLES]
    optional=list(selected[len(base):]);need(list(selected[:len(base)])==base and len(optional)<=1 and all(rec[i][1]['kind']=='code' for i in guards),'exact ordered selected world geometry/work and optional diagnostic material roles')
    PC.approved(c,m,[*base,*guards]);a=rec[ids[J.KIND]][1]
    work=J.data(rec,ids[J.KIND]);replay=J.derive(m,c,rec,PC.selected(a),PC.guarded(a))
    need(PC.same(work,replay),'existing source work differs from current approved independent replay')
    pins={k:PC.pin(rec[i][1]) for k,i in ids.items()};roles=None
    if optional:
        from gateset import Ctx
        i=optional[0];r=rec[i][1]
        need(r['kind']==GR.KIND and r.get('draft') is True,'exact diagnostic world geometry role record required')
        sub=Ctx(c.root,c.project,rec[i][0],m=m,id=i);st=GR.stage_declared(sub,r);s=PC.selected(r);g=PC.guarded(r)
        need(st['inputs']==s and s[1:3]==[ids['motion'],ids['background-layout']],'geometry role record has foreign exact motion/layout')
        roles=GR.derive(m,sub,rec,s,g)
        need(PC.same(roles,J.data(rec,i)),'geometry role record differs from actual independent current replay')
        pins[GR.KIND]=PC.pin(r)
    return build(*(J.data(rec,ids[k]) for k in ('motion','camera','picture-plan','background-layout')),pins,work,geometry_roles=roles)

def snapshot(live,c,rec,selected,guards):
    if len(selected)==len(ROLES):return CW.snapshot_same(live,c,rec,selected,guards)
    # Only the optional exact independently replayed draft is exempt from
    # production approval. Actual source/guard parents must still stand.
    now,ctx,fresh=CW.selected_tree(live,c.root,c.project,selected,guards)
    need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'],'finite material role source changed')
    r=fresh[selected[-1]][1];need(r['kind']==GR.KIND and r.get('draft') is True,'optional record is not diagnostic geometry roles')
    PC.approved(ctx,now,list(dict.fromkeys([*selected[:-1],*guards,*PC.selected(r),*PC.guarded(r)])))
    return now

def declaration(id):
    need(PC.AD.ident(id),'exact finite-world occlusion output id')
    return dict(id=id,kind=KIND,path=RO.scoped(id,KIND+'.json'))

def stage_declared(c,a):
    stages=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(stages)==1 and stages[0].get('diagnostic') is True and stages[0].get('run')==['{py}',WORKER,KIND] and stages[0].get('makes')==[declaration(a['id'])],'exact diagnostic finite visibility stage declaration required')
    return stages[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact finite-world visibility metadata mode')
    if code_only:
        need(output is None,'code-only cannot write finite visibility candidate')
        return dict(format=FORMAT,mode=mode,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact finite visibility output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    st=stage_declared(c,declared);need(st['inputs']==selected,'wrong exact ordered source roles')
    d=on_record(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    snapshot(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        snapshot(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'finite visibility candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=FORMAT,mode=mode,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)

def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current finite geometry and isolated source art obligations; no visual/opacity approval',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='registered approved source geometry/work orders and independent analytic clipping/depth replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c,KIND);need(a.get('draft') is True,'finite occlusion must remain diagnostic')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong ordered source roles')
        d=on_record(m,c,rec,s,g);need(PC.same(d,J.data(rec,c.id)),'finite occlusion result differs from exact independent replay');SP.unchanged(c,m,rec)
        return [line('FINITE-OCCLUSION-01','PASS',f"{len(d['frames'])} exact source camera/ticks; finite continuous geometry and isolated source obligations replayed"),line('FINITE-OCCLUSION-02','NEEDS REVIEW','conditional opaque geometry only; actual source artwork, actor masks, hidden or ambiguous surfaces and visual/physical source evidence held')]
    except (PC.Hold,J.Hold,SP.Hold) as e:return [line('FINITE-OCCLUSION-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('FINITE-OCCLUSION-01','FAIL',e)]

REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,*ROLES,GR.KIND],unit='artifact',tolerance='exact registered source views; continuous convex near/canvas clipping and conservative metric depth partition',tolerance_source='native source geometry and independent environment art work scope',department='background',severity='blocking',checker=WORKER+':gate',controls=['finite_occlusion:test_two_exact_source_layouts','finite_occlusion:test_crossing_depth_planes','finite_occlusion:test_registered_sources','finite_occlusion:test_registered_material_roles'],faults=['finite_occlusion:test_foreign_source_view_and_scope','finite_occlusion:test_registered_sources','finite_occlusion:test_registered_material_roles']) for i,p in [('FINITE-OCCLUSION-01','continuous finite source world geometry and artwork obligations'),('FINITE-OCCLUSION-02','actual material opacity/source art and actor scene visibility not approved')]]
