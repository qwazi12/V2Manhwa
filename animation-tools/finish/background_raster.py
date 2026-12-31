"""Read-only in-memory background receiver compositor.

Never writes images, calls a renderer or promotes a background preflight to
production. Pixel arrays use explicit straight-alpha sRGB RGBA; the legacy
layers stack uses BGRA and expects a known opaque bottom. A transparent
diagnostic unknown cannot become a valid legacy stack bottom.
"""
import sys
from pathlib import Path
import numpy as np
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from manifest import Manifest,sha
from finish import background_projection_preflight as P,background_observation as V,layers
from world import background_gate as G,background_plan as B
RULES='background-raster-memory-1'
need=G.need

def opaque_source(a,digest):
    need(isinstance(a,np.ndarray) and a.dtype==np.uint8 and a.ndim==3 and a.shape[2] in (3,4),'source must be explicit sRGB8 RGB/RGBA')
    if a.shape[2]==4:need(np.all(a[:,:,3]==255),'registered source has nonopaque alpha')
    rgb=np.ascontiguousarray(a[:,:,:3]);need(V.digest(rgb)==digest,'decoded source RGB differs from observation')
    return rgb

def mapping_scope(q,expected):
    which=q['which'];texel=q['texel'];g=q['geometry']
    w,h=expected['size'];need(which.shape==texel.shape==(h,w) and which.dtype==np.int32 and texel.dtype==np.int64,'map shape/dtype differs')
    ids=q['plate_ids'];need(ids==expected['plates']==sorted(set(ids)),'map plate roster differs')
    known=which>=0;need(np.all((which>=-1)&(which<len(ids))) and np.all(texel[~known]==-1) and np.all((texel[known]>=0)&(texel[known]<w*h)),'foreign source index or invalid unknown sentinel')
    need(not np.any(known&g['tie']),'ambiguous target credited')
    need(V.digest(which.astype('<i4'))==expected['source_plate_sha256'] and V.digest(texel.astype('<i8'))==expected['source_texel_sha256'],'map digest differs from exact preflight')
    need(V.digest(g['labels'].astype('<i4'))==expected['background_labels_sha256'] and V.digest(V.canonical_depth(g['depth']))==expected['background_depth_sha256'] and V.digest(g['front'].astype('<i4'))==expected['foreground_labels_sha256'] and V.digest(V.canonical_depth(g['front_depth']))==expected['foreground_depth_sha256'],'geometry/depth differs from exact preflight')
    need(int(known.sum())==expected['known'] and int((~known).sum())==expected['unknown'] and int(g['tie'].sum())==expected['ambiguous'] and expected['source_counts']=={k:int((which==i).sum()) for i,k in enumerate(ids)},'coverage counts differ')
    return known

def compose_pixels(q,expected,source_rgba,source_digests):
    """Pure array core. Copy only independently mapped source texels, never
    approximate inpaint/filter. No standalone production authority: callers
    must obtain q and expected from registered independent preflight replay."""
    known=mapping_scope(q,expected);g=q['geometry'];w,h=expected['size']
    used={p for i,p in enumerate(q['plate_ids']) if np.any(q['which']==i)}
    need(set(source_rgba)==set(source_digests)==used,'missing, foreign or unused source raster')
    out=np.zeros((h,w,4),np.uint8)
    for i,p in enumerate(q['plate_ids']):
        m=q['which']==i
        if not np.any(m):continue
        a=opaque_source(source_rgba[p],source_digests[p]);need(a.shape==(h,w,3),'source raster dimensions differ')
        out[m,:3]=a.reshape(-1,3)[q['texel'][m]];out[m,3]=255
    props={};front_unknown=np.zeros((h,w),bool)
    for i,sid in enumerate(g['ids']):
        surface=g['geometry'].get(sid)
        if surface is not None and surface['role']=='prop':
            m=(g['front']==i)&~g['tie']
            if np.any(m):
                props[sid]=m;front_unknown|=m
    # Background is deliberately behind the finite prop, which must have
    # independent art. Rendering a solid depth proxy is not prop artwork.
    return dict(rgba=out,background_known=known.copy(),unknown_background=~known,
                unknown_foreground=front_unknown,visible_prop_receivers=props,
                ambiguous=g['tie'].copy(),production_eligible=False)

def composite_foreground(bg,rgba,known,mask):
    """Apply one already depth-ordered straight-alpha RGBA layer inside exact
    receiver mask. Undefined support never becomes known from a semiopaque
    overlay; opaque foreground may determine displayed color but never
    satisfy missing-background obligations. Unobserved matte stays zero."""
    need(bg.shape==rgba.shape and bg.dtype==rgba.dtype==np.uint8 and bg.ndim==3 and bg.shape[2]==4,'RGBA layer mismatch')
    h,w=bg.shape[:2];need(known.shape==mask.shape==(h,w) and known.dtype==mask.dtype==bool,'receiver mask shape/type')
    need(np.all(bg[:,:,3][known]==255) and np.all(bg[~known]==0),'unknown bottom must be transparent zero')
    a=rgba[:,:,3];need(not np.any((a>0)&~mask),'foreground paint outside exact depth receiver')
    rgb=np.zeros_like(bg);rgb[known]=bg[known]
    # Same deterministic integer arithmetic as layers.over on opaque bottom.
    rgb[known,:3]=layers.over(bg[:,:,:3],rgba)[known]
    opaque=(a==255)&mask;rgb[opaque]=rgba[opaque]
    display_known=known|opaque
    rgb[~display_known]=0
    return rgb,display_known

def compose_prop_candidates(result,by_surface):
    """Optional numeric *candidate* prop art over exact front receiver masks.
    No artist/pose/identity proof. Missing visible ownership remains unknown;
    never place a nearer prop's art behind a farther one via list order."""
    receivers=result['visible_prop_receivers']
    need(set(by_surface)<=set(receivers),'foreign or occluded prop raster')
    rgb=result['rgba'].copy();known=result['background_known'].copy()
    missing=result['unknown_foreground'].copy()
    # Masks are disjoint pixel-centre depth winners by construction.
    occupied=np.zeros_like(known)
    for sid,m in sorted(receivers.items()):
        need(not np.any(occupied&m),'ambiguous overlapping foreground receiver')
        occupied|=m
        if sid not in by_surface:continue
        a=by_surface[sid];rgb,known=composite_foreground(rgb,a,known,m)
        # Only fully opaque candidate art settles the numeric visible prop
        # pixel; partial alpha cannot erase a required geometry obligation.
        missing[m&(a[:,:,3]==255)]=False
    known &= ~missing & ~result['ambiguous'];rgb[~known]=0
    return dict(rgba=rgb,display_known=known,unknown_foreground=missing,
       unknown_background=result['unknown_background'].copy(),production_eligible=False,
       authority='DRAFT_DEPTH_CANDIDATE_NOT_APPROVED_PROP_ART')

def legacy_bottom(result):
    """Existing layers-1 bottom can consume only truly complete BGRA;
    missing foreground, depth ambiguity and source holes remain blocked."""
    need(not np.any(result['unknown_background']) and not np.any(result['unknown_foreground']) and not np.any(result['ambiguous']),'receiver art or geometry still unknown; cannot provide opaque production bottom')
    need(np.all(result['rgba'][:,:,3]==255),'background is not fully opaque')
    return result['rgba'][:,:,[2,1,0,3]].copy()

def registered_frame(c,frame):
    """Recompute registered preflight and exact selected decoded plate bytes.
    Returns arrays in memory only. No execution/visual approval or release.
    An authored draft cannot be returned as a production layers artifact."""
    from gateset import Ctx
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    rec=G.closure(m,c.id,G.declared_paths(c));a=rec[c.id][1]
    pre=P.derive(c);need(B.same(pre,B.read(c.file)),'changed registered preflight')
    need(type(frame) is int and 0<=frame<len(pre['frames']),'frame not in exact registered scope');expected=pre['frames'][frame]
    rid=pre['request']['id'];vid=pre['observation']['id']
    need(pre['request']==V.ref(rec[rid][1]) and pre['observation']==V.ref(rec[vid][1]),'foreign registered parent')
    result=G.exact(Ctx(c.root,c.project,rec[rid][0],m=m,id=rid));f=result['frames'][frame]
    ra=rec[rid][1];refs={k:G.direct(ra,rec,kind)[0] for k,(kind,fmt) in G.KINDS.items()}
    motion,camera,plan,layout,cat=(B.read(rec[refs[k]][0]) for k in ('motion','camera','plan','layout','plates'))
    w,h=expected['size'];L=B.Layout(motion,layout,plan,camera,B.MotionClock.from_motion(motion),B.export_rate(result['fps']),w,h)
    plates={p['id']:p for p in cat['plates'] if p['id'] in result['approved_plate_sources']}
    source_anc=set(G.closure(m,refs['plan'],G.declared_paths(c)))|set(G.closure(m,refs['layout'],G.declared_paths(c)))
    obs={};observed={}
    for r in B.read(rec[vid][0])['observations']:
        i=r['id'];p,b=rec[i];d=B.read(p);aid=d['asset']['id']
        need(aid in plates and aid not in obs and r==V.ref(b),'foreign observation or duplicate')
        obs[aid]=V.validate_observation(d,rec[aid][1],plates[aid],L,rec,m,source_anc,{x['id'] for x in b['parents']},c.m.ledger())
        observed[aid]=d
    q=P.registration(L,f,plates,obs);used={p for i,p in enumerate(q['plate_ids']) if np.any(q['which']==i)}
    buffers={};digests={};pins={}
    for i in sorted(used):
        p,b=rec[i];need(not b.get('draft') and observed[i]['asset']==V.ref(b),'unapproved or stale source plate')
        need(sha(p)==b['sha256'],'changed registered source')
        buf=cv2.imdecode(np.frombuffer(p.read_bytes(),np.uint8),cv2.IMREAD_UNCHANGED)
        need(buf is not None and buf.ndim==3 and buf.shape[2] in (3,4),'plate decode refused')
        buffers[i]=buf[:,:,[2,1,0] if buf.shape[2]==3 else [2,1,0,3]]
        digests[i]=observed[i]['rgb_sha256'];pins[i]=V.ref(b)
    out=compose_pixels(q,expected,buffers,digests)
    again=Manifest(m.path,project=m.project,trust=m.trust);need(G.closure(again,c.id,G.declared_paths(c))==rec,'record changed during raster replay')
    receipt=dict(format=RULES,preflight=V.ref(a),frame=frame,shot=expected['shot'],i=expected['i'],source_plates=pins,
       expected_sha256=B.digest(expected),rgba_sha256=V.digest(out['rgba']),unknown_background_sha256=V.digest(out['unknown_background']),
       unknown_foreground_sha256=V.digest(out['unknown_foreground']),upstream_standing=pre['upstream_standing'],
       production_eligible=False,authority='DRAFT_MEMORY_ONLY_NO_ART_APPROVAL')
    return out,receipt
