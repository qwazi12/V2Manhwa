"""Finite environment and independently observed opaque prop faces, memory only.

Source arrays/ownership are independent supplied observations, NOT approval.
Use the actual registered background preflight for the background. Every
visible prop pixel needs its own source-face observation, never a colored
proxy. Unknown depth, source holes, hidden surfaces and actor shapes remain
explicit. No writer, model, renderer, or production standing is provided.
"""
import numpy as np
from finish import background_raster as R, background_observation as V
from finish import background_projection_preflight as P, planar_shadow as S
from world import background_plan as B

RULES='environment-raster-memory-2'
need=R.need

def sky_binding(L,f):
    # Explicit infinite environment receiver, not a finite polygon or
    # derived color. The whole descriptor (including source) is immutable.
    sky=L.locations[f['location']]['sky']
    if sky is None:return None
    B.keys(sky,{'id','material','source'},'explicit sky')
    B.ident(sky['id'],'sky id');B.ident(sky['material'],'sky material')
    need(sky['id'] not in f['surface_materials'] and sky['material'] in f['palette'] and isinstance(sky['source'],str) and len(sky['source'].strip())>=8,'incomplete or foreign explicit sky material/source')
    return sky

def observation_materials(L,f,ids):
    mats=dict(f['surface_materials']);sky=sky_binding(L,f)
    if sky is not None:mats[sky['id']]=sky['material']
    need(all(sid in mats and isinstance(mats[sid],str) and mats[sid] and mats[sid] in f['palette'] for sid in ids),'foreign or missing exact observed receiver material')
    return {sid:mats[sid] for sid in ids}

def scope(L,f):
    need(type(L.w) is int and type(L.h) is int and 0<L.w*L.h<=S.MAX_PIXELS,'frame resource bound')
    g=V.rays(L,f['shot'],f['i'])
    S.geometry_check(g['geometry'])
    need(f['location']==L.shotloc[f['shot']]['location'] and
         B.same(f['camera_matrix'],g['cam'][0].tolist()),'frame camera/location differs')
    need(set(f['surface_materials'])==set(g['geometry']),'missing/foreign surface material binding')
    if isinstance(L,B.Layout):
        i=f['i'];loc=f['location'];step=L.clock.export_step(L.fps)
        no_surfaces=[o for o,row in L.roles.items() if row['location']==loc and not any(s['object']==o for s in L.surfaces.values())]
        need(i%step==0 and f['frame']==i//step and f['scheduled_pts']==B.ratio(L.clock.time(i))
            and B.same(f['state'],L.state(loc,i)) and B.same(f['object_ledger'],L.ledger(i))
            and B.same(f['surface_materials'],{sid:L.mat[sid] for sid in g['geometry']})
            and B.same(f['palette'],L.locations[loc]['palette']) and f['no_surface_objects']==no_surfaces,
            'frame state/material/object clock differs from native layout')
    sky=sky_binding(L,f)
    return g,dict(frame=f['frame'],shot=f['shot'],i=f['i'],location=f['location'],
        state=f['state'],size=[L.w,L.h],camera_sha256=B.digest(f['camera_matrix']),
        world_sha256=B.digest(f['object_ledger']),materials_sha256=B.digest(f['surface_materials']),
        palette_sha256=B.digest(f['palette']),geometry_sha256=S.geometry_sha(g['geometry']),
        pose_sha256=B.digest({k:{'p':np.asarray(v['p']).tolist(),'R':np.asarray(v['R']).tolist()} for k,v in sorted(g['geometry'].items())}),
        no_surface_objects=f['no_surface_objects'],**({'sky_sha256':B.digest(sky)} if sky is not None else {}))

def observe(L,f,sid,rgba,mask):
    """Bind proposed observed pixels to the exact source camera and face.
    The caller must independently supply observed art (not infer from geometry).
    Outside support must be exactly zero, inside completely opaque."""
    g,pin=scope(L,f);geo=g['geometry']
    need(sid in geo and geo[sid]['role']=='prop','unknown or nonprop source face')
    h,w=L.h,L.w
    need(isinstance(rgba,np.ndarray) and rgba.shape==(h,w,4) and rgba.dtype==np.uint8
         and isinstance(mask,np.ndarray) and mask.shape==(h,w) and mask.dtype==bool,'invalid source RGBA/mask')
    need(np.any(mask) and np.all(rgba[mask,3]==255) and not np.any(rgba[~mask]),'source support must be exactly opaque with transparent zero remainder')
    need(np.all((g['front'][mask]==g['ids'].index(sid))&~g['tie'][mask]),'source face ownership occluded or ambiguous')
    return dict(format=RULES,source=pin,surface=sid,object=geo[sid]['object'],
                material=f['surface_materials'][sid],mask_sha256=V.digest(mask),
                rgba_sha256=V.digest(rgba),pixels=int(mask.sum()),authority='OBSERVATION_CANDIDATE_ONLY')

def continuous_front(cam,geo,uv,sid,z):
    """Verify the continuous source point, including nearer props and
    environment. Pixel-center ownership alone does not prove subpixel visibility."""
    dirs=np.c_[uv,np.ones(len(uv))]@cam[2].T
    closest=np.full(len(uv),np.inf);second=closest.copy();owner=np.full(len(uv),-1,int)
    ids=sorted(geo)
    for j,k in enumerate(ids):
        p=geo[k]['world'];n=geo[k]['normal'];den=dirs@n
        with np.errstate(invalid='ignore',divide='ignore'):
            t=((p[0]-cam[1])@n)/den;point=cam[1]+dirs*t[:,None]
            inside=np.isfinite(t)&(abs(den)>B.EPS)&(t>B.EPS)
            for a,b in zip(p,np.roll(p,-1,axis=0)):inside &= np.cross(b-a,point-a)@n>=-B.EPS
        t=np.where(inside,t,np.inf);better=t<closest
        second=np.where(better,closest,np.minimum(second,t))
        closest=np.minimum(closest,t);owner[better]=j
    with np.errstate(invalid='ignore'):
        return (owner==ids.index(sid))&(second-closest>B.EPS)&(abs(closest-z)<=1e-6)

def rigid(a,b):
    for x in (a,b):
        p=np.asarray(x['p']);r=np.asarray(x['R'])
        need(p.shape==(3,) and r.shape==(3,3) and np.isfinite(p).all() and
             np.isfinite(r).all() and np.allclose(r@r.T,np.eye(3),atol=1e-8,rtol=0) and
             abs(np.linalg.det(r)-1)<1e-8,'nonrigid/incomplete face pose')
    # Geometry must be exactly the same local oriented polygon, not a new
    # object of similar appearance. No scaling, bending or topology transfer.
    aa=(a['world']-a['p'])@a['R'];bb=(b['world']-b['p'])@b['R']
    return aa.shape==bb.shape and np.allclose(aa,bb,atol=1e-7,rtol=0)

def project_face(L,f,source_f,sid,rgba,mask,receipt):
    need(B.same(receipt,observe(L,source_f,sid,rgba,mask)),'changed source face/observation receipt')
    cur,target=scope(L,f);old,_=scope(L,source_f)
    h,w=L.h,L.w;texels=np.full((h,w),-1,np.int64)
    # Offscreen absence is not destruction. Same source surface cannot authorize
    # any other role, object, material, world state or changed geometry.
    a=cur['geometry'].get(sid);b=old['geometry'][sid]
    if a is None:return texels
    need(a['object']==b['object'] and a['role']==b['role']=='prop','face identity changed')
    # Actual native Layout.state carries the verified native row index.
    # Scope() already checks the complete state at its own tick. Compare only
    # semantic payload across ticks, never only a possibly reused state label.
    state=lambda x:{k:v for k,v in x['state'].items() if k!='i'}
    if (f['location']!=source_f['location'] or state(f)!=state(source_f)
        or f['palette']!=source_f['palette'] or f['surface_materials'][sid]!=source_f['surface_materials'][sid]
        or not rigid(a,b) or not B.same_dynamic_set(cur['geometry'],old['geometry'])):return texels
    idx=np.flatnonzero((cur['front']==cur['ids'].index(sid))&~cur['tie'])
    d=cur['dirs'].reshape(h*w,3)[idx]
    point=cur['cam'][1]+d*cur['front_depth'].ravel()[idx,None]
    q=(point-a['p'])@a['R']@b['R'].T+b['p']
    z=q@old['cam'][0][:,:3].T+old['cam'][0][:,3]
    same_side=(d@a['normal'])*((q-old['cam'][1])@b['normal'])>0
    with np.errstate(invalid='ignore',divide='ignore'):uv=z[:,:2]/z[:,2,None]
    ok=same_side&(z[:,2]>B.EPS)&np.isfinite(uv).all(axis=1)&(uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h)
    k=np.flatnonzero(ok)
    x,y=uv[k,0].astype(int),uv[k,1].astype(int)
    good=mask[y,x];k,x,y=k[good],x[good],y[good]
    good=continuous_front(old['cam'],old['geometry'],uv[k],sid,z[k,2])
    texels.ravel()[idx[k[good]]]=y[good]*w+x[good]
    return texels

def frame(L,f,plates,background_obs,bg_sources,bg_digests,faces,*,light=None,unsupported_actors=()):
    """Combine independently mapped background with exact projected prop
    observations (list of {source_frame,surface,rgba,mask,receipt}). Multiple
    source views are never silently averaged; agreeing overlapping exact RGB
    candidates use deterministic receipt order; disagreements stay unknown. Returns separate layer arrays,
    not production/art proof. Optional hard-shadow geometry remains separate."""
    g,pin=scope(L,f)
    need(0<L.w*L.h<=S.MAX_PIXELS,'frame resource bound')
    q=P.registration(L,f,plates,background_obs)
    expected=P.summary(L,f,plates,background_obs)
    base=R.compose_pixels(q,expected,bg_sources,bg_digests)
    rasters={};maps={};choices={};conflicts={};seen=set();source_holds=[]
    for d in sorted(faces,key=lambda v:B.digest(v['receipt'])):
        need(set(d)=={'source_frame','surface','rgba','mask','receipt'},'unknown face fields')
        sid=d['surface'];identity=B.digest(d['receipt']);need(identity not in seen,'duplicate source observation');seen.add(identity)
        idx=project_face(L,f,d['source_frame'],sid,d['rgba'],d['mask'],d['receipt'])
        if sid not in base['visible_prop_receivers']:continue
        sf=d['source_frame']
        if not B.same_dynamic_set(g['geometry'],L.geometry(sf['location'],sf['i'])):
            source_holds.append(dict(surface=sid,source_observation_sha256=identity,reason='changed dynamic set; current independent prop illumination/source art required'))

        a=rasters.setdefault(sid,np.zeros_like(base['rgba']))
        mapped=maps.setdefault(sid,np.full(idx.shape,-1,np.int64))
        chosen=choices.setdefault(sid,np.full(idx.shape,-1,np.int32))
        conflict=conflicts.setdefault(sid,np.zeros(idx.shape,bool))
        overlap=(idx>=0)&(chosen>=0)
        vals=d['rgba'].reshape(-1,4)
        conflict[overlap] |= np.any(a[overlap]!=vals[idx[overlap]],axis=1)
        select=(idx>=0)&(chosen<0)
        a[select]=vals[idx[select]]
        mapped[select]=idx[select];chosen[select]=len(seen)-1
    for sid,conflict in conflicts.items():
        rasters[sid][conflict]=0;maps[sid][conflict]=-1;choices[sid][conflict]=-1
    out=R.compose_prop_candidates(base,rasters)
    out.update(background_known=base['background_known'],ambiguous=base['ambiguous'],
               front_labels=g['front'],front_depth=g['front_depth'],surface_ids=g['ids'],
               prop_rgba=rasters,prop_texels=maps,prop_source_choice=choices,
               source_observations=sorted(seen),prop_source_conflicts=conflicts,prop_source_holds=source_holds,
               no_surface_objects=f['no_surface_objects'],unsupported_actors=list(unsupported_actors),
               target=pin,production_eligible=False)
    if light is not None:
        need(set(light)=={'toward_world','receivers','casters','opacity_u8'},'unknown light fields')
        s=S.shadow_geometry(g,base['background_known'],light['toward_world'],light['receivers'],light['casters'],unsupported_actors)
        out['shadow_geometry']=s;out['illustrative_shadow_rgba']=S.illustrative_matte(s,light['opacity_u8'])
    return out
