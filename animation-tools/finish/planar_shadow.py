"""Hard directional-light finite planar shadow proof, no media writer.

Opaque planar blockers only. Direction toward light is explicit RH y-up
world vector. No point light, soft penumbra, volume, inferred body silhouette,
material opacity, illumination strength or production claims. Background
alpha/projection holes remain unknown; camera foreground depth is separate.
"""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import background_observation as V,background_projection_preflight as P,background_raster as R
from world import background_plan as B,background_gate as G
from manifest import Manifest
RULES='planar-shadow-memory-1'
KIND='planar-shadow-declaration-1'
need=G.need
MAX_PIXELS=2_100_000
EPS=1e-7

def exact(d,fields):
    need(isinstance(d,dict) and set(d)==set(fields.split()),'unknown or missing shadow declaration fields')

def geometry_sha(g):
    return B.digest({k:dict(object=v['object'],role=v['role'],world=np.asarray(v['world']).tolist(),normal=np.asarray(v['normal']).tolist()) for k,v in sorted(g.items())})

def geometry_check(g):
    for k,s in g.items():
        need(isinstance(k,str) and k and isinstance(s['object'],str) and s['object'],'invalid geometry identity')
        p,n=B.polygon(np.asarray(s['world']).tolist(),k)
        need(np.allclose(n,s['normal'],atol=EPS,rtol=0),'caster/receiver normal differs from finite oriented polygon')

def declaration(d,f,geo,actor_ids):
    exact(d,'format frame shot i location state camera_sha256 world_sha256 geometry_sha256 actor_ids light receivers casters unsupported_actors authority')
    need(d['format']==KIND and d['authority']=='AUTHOR_DECLARED_DIRECTIONAL_LIGHT_CANDIDATE','wrong shadow authority')
    for k in ('frame','shot','i','location','state'):need(d[k]==f[k],'shadow frame/world state differs '+k)
    need(d['camera_sha256']==B.digest(f['camera_matrix']) and d['world_sha256']==B.digest(f['object_ledger']) and d['geometry_sha256']==geometry_sha(geo),'shadow camera/world/geometry digest differs')
    need(d['actor_ids']==sorted(set(actor_ids)) and d['unsupported_actors']==d['actor_ids'],'native actor shape unsupported or omitted; no inferred capsule silhouettes')
    light=d['light'];exact(light,'kind toward_world source_ref opacity_u8')
    need(light['kind']=='directional-hard','unsupported light type')
    v=np.asarray(light['toward_world'],dtype=float)
    need(v.shape==(3,) and np.isfinite(v).all() and abs(np.linalg.norm(v)-1)<1e-8,'light direction must be unit vector')
    need(type(light['opacity_u8']) is int and 0<=light['opacity_u8']<=255,'explicit illustrative opacity invalid')
    ref=light['source_ref'];need(isinstance(ref,dict) and set(ref)=={'id','kind','version','fp','sha256'},'explicit independent registered light source reference required')
    need(isinstance(d['receivers'],list) and d['receivers']==sorted(set(d['receivers'])) and set(d['receivers'])<=set(geo) and d['receivers'],'unknown or duplicate receiver')
    need(all(geo[i]['role']!='prop' for i in d['receivers']),'background shadow receiver must be background, props separate')
    need(isinstance(d['casters'],dict) and set(d['casters'])==set(geo),'missing or foreign caster opacity declaration')
    need(all(x in ('opaque','nonblocking','unknown') for x in d['casters'].values()),'invalid/unsupported caster opacity')
    return v

def light_record(d,e):
    """A separate authored light contract, not OCR/panel pixels or arbitrary
    text as light authority. Opacity is explicitly illustrative."""
    exact(e,'format location state basis kind toward_world opacity_u8 provenance authority')
    need(e['format']=='directional-light-evidence-1' and e['authority']=='AUTHOR_DECLARED_NOT_PHYSICAL_APPROVAL' and e['basis']=='rh-yup-m','unsupported independent light evidence')
    need(e['location']==d['location'] and e['state']==d['state'],'light location/weather state differs')
    need(all(e[k]==d['light'][k] for k in ('kind','toward_world','opacity_u8')),'light vector/strength differs from independently declared source')
    need(isinstance(e['provenance'],dict) and set(e['provenance'])=={'kind','source_ref'} and e['provenance']['kind'] in ('AUTHOR_INFERRED','SOURCE_REFERENCE_AUTHOR_INTERPRETATION'),'light provenance missing')
    return e['provenance']['source_ref']

def hard_hits(points,toward,poly,normal):
    """Ray origin is exact receiver surface; any intersection ahead in
    direction toward light blocks it. Coplanar/grazing uncertainty withheld."""
    den=float(normal@toward);num=(poly[0]-points)@normal
    if abs(den)<=EPS:
        # An almost parallel but nonzero ray can intersect a *finite*
        # caster at a long, positive distance. The previous plane-distance
        # test falsely marked such rays lit. Conversely a coplanar ray far
        # from the polygon need not be held by its infinite supporting plane.
        # Conservative sphere encloses the actual polygon: only a disjoint
        # forward ray is clear; any possible grazing/contact stays unknown.
        center=poly.mean(axis=0);radius=float(np.max(np.linalg.norm(poly-center,axis=1)))
        v=center-points;along=v@toward
        miss_distance=np.linalg.norm(v-np.maximum(along,0)[:,None]*toward,axis=1)
        margin=EPS*(1+radius+np.linalg.norm(v,axis=1))
        possible=miss_distance<=radius+margin
        if den==0.:
            # Exact parallel and separated supporting planes cannot meet.
            possible &= abs(num)<=margin
        return np.zeros(len(points),bool),possible
    t=num/den;world=points+t[:,None]*toward
    inside=np.ones(len(points),bool)
    boundary=np.zeros(len(points),bool)
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        cross=np.cross(b-a,world-a)@normal
        inside &= cross>=-EPS;boundary |= abs(cross)<=EPS
    return (t>EPS)&inside&~boundary,((t>EPS)&inside&boundary)|((abs(t)<=EPS)&inside)

def shadow_geometry(g,known,toward,receivers,casters,unsupported_actors=()):
    """Pure in-memory geometric core: actual finite polygons, no proxy
    creation. Receiver points derive from exact native pixel centre/depth."""
    geometry=g['geometry'];geometry_check(geometry)
    h,w=g['labels'].shape;need(h*w<=MAX_PIXELS and known.shape==(h,w) and known.dtype==bool,'receiver mask invalid or too large')
    direction=np.asarray(toward,float);need(direction.shape==(3,) and np.isfinite(direction).all() and abs(np.linalg.norm(direction)-1)<1e-8,'invalid light vector')
    need(set(receivers)<=set(geometry) and set(casters)==set(geometry) and all(k in ('opaque','nonblocking','unknown') for k in casters.values()),'receiver/caster roster differs')
    lit=np.zeros((h,w),bool);shadow=lit.copy();unknown=lit.copy();visible=lit.copy();receiver_mask=lit.copy()
    for sid in receivers:
        j=g['ids'].index(sid);sel=g['labels']==j;receiver_mask|=sel
        # Only a front-facing receiver illuminated by this exact directional
        # light is in scope. Unobserved/ambiguous paint does not receive art.
        good=sel&known&~g['tie']&np.isfinite(g['depth'])
        unknown|=sel&~good
        # Opaque painted source pixels identify ownership, not transmission
        # or BRDF. A receiver declared nonblocking/unknown has no supported
        # opaque material model, even if the candidate paint is opaque.
        if casters[sid]!='opaque' or float(geometry[sid]['normal']@direction)<=EPS:
            unknown|=good;continue
        visible|=good&(g['front']==j)
        idx=np.flatnonzero(good.ravel());n=len(idx)
        if not n:continue
        point=g['cam'][1]+g['dirs'].reshape(h*w,3)[idx]*g['depth'].ravel()[idx,None]
        blocked=np.zeros(n,bool);uncertain=np.full(n,bool(unsupported_actors))
        for k,s in geometry.items():
            if k==sid or casters[k]=='nonblocking':continue
            hit,edge=hard_hits(point,direction,s['world'],s['normal'])
            if casters[k]=='unknown':uncertain|=hit|edge
            else:blocked|=hit;uncertain|=edge
        # An established opaque blocker suffices even if another unsupported
        # blocker exists. Real lighting remains diagnostic, not measured.
        shadow.ravel()[idx]=blocked
        unknown.ravel()[idx]=~blocked&uncertain
        lit.ravel()[idx]=~blocked&~uncertain
    need(not np.any(lit&shadow|lit&unknown|shadow&unknown),'shadow classification overlap')
    need(np.array_equal(lit|shadow|unknown,receiver_mask),'shadow classification omitted receiver pixels')
    return dict(shadow=shadow,lit=lit,unknown=unknown,receiver=receiver_mask,visible_receiver=visible,
        production_eligible=False,authority='HARD_SHADOW_GEOMETRY_ONLY')

def illustrative_matte(result,opacity):
    """A separate authored alpha-only black layer, not calibrated radiance.
    Occluded/tied/unknown regions receive no invented matte. Underlying
    shadow is preserved in geometry result for later correct layer ordering."""
    need(type(opacity) is int and 0<=opacity<=255,'invalid alpha')
    shadow=result['shadow']&result['visible_receiver']&~result['unknown']
    out=np.zeros((*shadow.shape,4),np.uint8);out[:,:,3][shadow]=opacity
    return out

def registered_frame(c,frame,declaration_id):
    """Exact registered preflight + separately supplied source/time bounded
    light declaration. No new stage, no image writer or approval. The existing
    native actor roster is mandatory; actual body geometry is unsupported."""
    from gateset import Ctx
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    rec=G.closure(m,c.id,G.declared_paths(c));aid=rec[c.id][1]
    need(aid['kind']=='planar-shadow-preflight' and aid.get('draft') is True,'shadow is draft only')
    ids=G.direct(aid,rec,P.KIND);need(len(ids)==1,'exact registered projection preflight required')
    pid=ids[0];need(declaration_id in G.direct(aid,rec,'data') and {x['id'] for x in aid['parents'] if rec[x['id']][1]['kind']!='code'}=={pid,declaration_id},'wrong shadow selected parents')
    pc=Ctx(c.root,c.project,rec[pid][0],m=m,id=pid);pre=P.derive(pc)
    need(B.same(pre,B.read(pc.file)),'stale projection proof')
    need(type(frame) is int and 0<=frame<len(pre['frames']),'wrong frame scope');expected=pre['frames'][frame];need(expected['frame']==frame,'wrong native frame index')
    rid=pre['request']['id'];result=G.exact(Ctx(c.root,c.project,rec[rid][0],m=m,id=rid));f=result['frames'][frame]
    ra=rec[rid][1];re={k:G.direct(ra,rec,kind)[0] for k,(kind,fmt) in G.KINDS.items()}
    motion,camera,plan,layout=(B.read(rec[re[k]][0]) for k in ('motion','camera','plan','layout'))
    w,h=expected['size'];L=B.Layout(motion,layout,plan,camera,B.MotionClock.from_motion(motion),B.export_rate(result['fps']),w,h)
    g=V.rays(L,f['shot'],f['i']);d=B.read(rec[declaration_id][0]);b=rec[declaration_id][1]
    src=d['light']['source_ref'];need(src['id'] in {x['id'] for x in b['parents']} and src==V.ref(rec[src['id']][1]) and src['id']!=pid,'light source not exact independently registered declaration parent')
    lp,la=rec[src['id']];need(la['kind']=='data','typed independent light declaration required, not raw source pixels')
    ev=light_record(d,B.read(lp))
    need(isinstance(ev,dict) and ev.get('id') in {x['id'] for x in la['parents']} and ev==V.ref(rec[ev['id']][1]),'light source evidence missing exact registered ancestry')
    need(rec[ev['id']][1]['kind'] in ('data','panel','world-source-evidence'),'unsupported light source evidence kind')
    actor_ids=sorted(motion['samples'][f['i']]['actors'])
    toward=declaration(d,f,g['geometry'],actor_ids)
    bg,receipt=R.registered_frame(pc,frame)
    s=shadow_geometry(g,bg['background_known'],toward,d['receivers'],d['casters'],d['unsupported_actors'])
    mat=illustrative_matte(s,d['light']['opacity_u8'])
    again=Manifest(m.path,project=m.project,trust=m.trust);need(G.closure(again,c.id,G.declared_paths(c))==rec,'shadow lineage changed')
    return s,mat,dict(format=RULES,preflight=V.ref(rec[pid][1]),declaration=V.ref(b),background_receipt_sha256=B.digest(receipt),
        frame=frame,shot=f['shot'],i=f['i'],shadow_sha256=V.digest(s['shadow']),unknown_sha256=V.digest(s['unknown']),
        matte_sha256=V.digest(mat),production_eligible=False,limitations=['author-declared direction/opacity, no physical light approval','actual actor/capsule/hair/cloth shadow shapes unsupported','no rendered file or visual proof'])
