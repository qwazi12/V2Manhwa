"""Deterministic background-only registration map, no raster synthesis.

E3 selects a source plate at sparse rays; BVO independently validates full
pixel coverage. This additional preflight pins exactly WHICH source texel
would supply each target pixel and where the mapping is blocked. No implicit
inpainting, filtering, relighting, actor/prop removal or artifact approval.
"""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from manifest import Manifest,guard,Blocked
from world import background_gate as G,background_plan as B
from finish import background_observation as V
RULES='background-projection-preflight-1'
KIND='background-projection-preflight'
REGISTRY=[dict(id='BPP-01',family='world',department='background',
 purpose='exact deterministic camera/observed texel mapping and blocked disocclusion',applies_to=['environment','frame','material'],
 checker='finish/background_projection_preflight.py:gate',inputs=['background-requests','background-observation','background-plate-catalog','plate'],
 unit='background-frame',tolerance='integer source texel ownership; metric reprojection <1e-6m',
 tolerance_source='native projection finite same-side ray and registered source texel',
 severity='blocking',controls=['background_projection_preflight:test_identity'],faults=['background_projection_preflight:test_occluded','background_projection_preflight:test_changed_dynamic_set_forbids_stale_plate_reuse'])]
need=G.need
MAX_TOTAL=100_000_000

def continuous(cam,geo,uv,sid,z):
    """Independent continuous source ray, exact nearest background receiver.
    No full source-pixel ownership inference from a single projected point."""
    d=np.c_[uv,np.ones(len(uv))]@cam[2].T
    closest=np.full(len(uv),np.inf);owner=np.full(len(uv),-1,int)
    second=closest.copy();ids=sorted(k for k,v in geo.items() if v['role']!='prop')
    for j,k in enumerate(ids):
        p=geo[k]['world'];n=geo[k]['normal'];den=d@n
        with np.errstate(invalid='ignore',divide='ignore'):
            t=((p[0]-cam[1])@n)/den;point=cam[1]+d*t[:,None]
            inside=np.isfinite(t)&(abs(den)>B.EPS)&(t>B.EPS)
            for a,b in zip(p,np.roll(p,-1,axis=0)):
                inside &= np.cross(b-a,point-a)@n>=-B.EPS
        t=np.where(inside,t,np.inf);better=t<closest
        second=np.where(better,closest,np.minimum(second,t))
        closest=np.minimum(closest,t);owner[better]=j
    if sid not in ids:return owner<0
    with np.errstate(invalid='ignore'):
        return (owner==ids.index(sid))&(second-closest>B.EPS)&(abs(closest-z)<=1e-6)

def registration(L,f,plates,observed):
    """Return maps, not RGB. Source texel index is floor of continuous
    projected coordinate (pixel-centre convention). No interpolation across
    boundaries; source observed ownership, continuous guides and visibility
    must all agree. Source selection is stable by sorted immutable plate ID."""
    w,h=L.w,L.h;shot,i=f['shot'],f['i'];g=V.rays(L,shot,i)
    n=w*h;labels=g['labels'].ravel();tie=g['tie'].ravel()
    plate_ids=sorted(plates);which=np.full(n,-1,np.int32);texel=np.full(n,-1,np.int64)
    # Requested surface identity remains even for unknown mappings.
    for index,pid in enumerate(plate_ids):
        p=plates[pid]
        if pid not in observed or p['location']!=f['location'] or p['state']!=f['state']['id']:continue
        old,mask,valid=observed[pid]
        if not valid or not B.same_dynamic_set(g['geometry'],old['geometry']):continue
        for sid in p['surfaces']:
            if sid not in g['ids'] or sid not in old['ids']:continue
            idx=np.flatnonzero((labels==g['ids'].index(sid))&~tie&(which<0))
            if not len(idx):continue
            d=g['dirs'].reshape(n,3)[idx]
            if sid in g['geometry']:
                if sid not in old['geometry']:continue
                a,b=g['geometry'][sid],old['geometry'][sid]
                need(a['object']==b['object'] and a['role']==b['role'] and a['role']!='prop','receiver identity changed')
                point=g['cam'][1]+d*g['depth'].ravel()[idx,None]
                local=(point-a['p'])@a['R'];q=local@b['R'].T+b['p']
                qz=q@old['cam'][0][:,:3].T+old['cam'][0][:,3]
                side=(d@a['normal'])*((q-old['cam'][1])@b['normal'])>0
            else:
                qz=d@old['cam'][0][:,:3].T;side=np.ones(len(idx),bool)
            with np.errstate(divide='ignore',invalid='ignore'):uv=qz[:,:2]/qz[:,2,None]
            ok=side&(qz[:,2]>B.EPS)&np.isfinite(uv).all(axis=1)&(uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h)
            k=np.flatnonzero(ok)
            if not len(k):continue
            x=uv[k,0].astype(int);y=uv[k,1].astype(int)
            keep=(mask[y,x]==old['ids'].index(sid))&~old['tie'][y,x]
            k=k[keep];x=x[keep];y=y[keep]
            if not len(k):continue
            keep=continuous(old['cam'],old['geometry'],uv[k],sid,qz[k,2])
            ids=idx[k[keep]];which[ids]=index;texel[ids]=y[keep]*w+x[keep]
    return dict(plate_ids=plate_ids,which=which.reshape(h,w),texel=texel.reshape(h,w),geometry=g)

def summary(L,f,plates,obs):
    q=registration(L,f,plates,obs);g=q['geometry'];w,h=L.w,L.h;where=q['which'];mapped=where>=0
    return dict(frame=f['frame'],i=f['i'],shot=f['shot'],size=[w,h],location=f['location'],state=f['state'],
        camera_sha256=B.digest(f['camera_matrix']),material_sha256=B.digest(f['surface_materials']),
        palette_sha256=B.digest(f['palette']),world_sha256=B.digest(f['object_ledger']),
        plates=q['plate_ids'],source_plate_sha256=V.digest(where.astype('<i4')),source_texel_sha256=V.digest(q['texel'].astype('<i8')),
        background_labels_sha256=V.digest(g['labels'].astype('<i4')),background_depth_sha256=V.digest(V.canonical_depth(g['depth'])),
        foreground_labels_sha256=V.digest(g['front'].astype('<i4')),foreground_depth_sha256=V.digest(V.canonical_depth(g['front_depth'])),
        known=int(mapped.sum()),unknown=int((~mapped).sum()),ambiguous=int(g['tie'].sum()),
        source_counts={p:int((where==i).sum()) for i,p in enumerate(q['plate_ids'])},no_surface_objects=f['no_surface_objects'])

def derive(c):
    from gateset import Ctx
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));path,a=rec[c.id]
    need(a['kind']==KIND and a.get('draft') is True and path==Path(c.file).resolve(),'preflight draft kind/path required')
    need(all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'stale manifest')
    ids=G.direct(a,rec,V.KIND);need(len(ids)==1,'exact current background observation required')
    vid=ids[0];va=rec[vid][1];rid=G.direct(va,rec,G.KIND);need(len(rid)==1,'exact E3 request missing');rid=rid[0]
    need({x['id'] for x in a['parents'] if rec[x['id']][1]['kind']!='code'}=={vid,rid},'unexpected or missing preflight parents')
    vc=Ctx(c.root,c.project,rec[vid][0],m=m,id=vid);observ=V.derive(vc,vid)
    need(B.same(observ,B.read(rec[vid][0])),'background observation result not exact')
    result=G.exact(Ctx(c.root,c.project,rec[rid][0],m=m,id=rid));ra=rec[rid][1]
    refs={k:G.direct(ra,rec,kind)[0] for k,(kind,fmt) in G.KINDS.items()}
    motion,camera,plan,layout,cat=(B.read(rec[refs[k]][0]) for k in ('motion','camera','plan','layout','plates'))
    clock=B.MotionClock.from_motion(motion);w,h=plan['size'];need(w*h<=2_100_000 and w*h*len(result['frames'])<=MAX_TOTAL,'full pixel preflight resource limit; no subsampling')
    L=B.Layout(motion,layout,plan,camera,clock,B.export_rate(result['fps']),w,h)
    plates={p['id']:p for p in cat['plates'] if p['id'] in result['approved_plate_sources']}
    source_anc=set(G.closure(m,refs['plan'],G.declared_paths(c)))|set(G.closure(m,refs['layout'],G.declared_paths(c)))
    obs={}
    for ref in observ['observations']:
        j=ref['id'];b=rec[j][1];d=B.read(rec[j][0]);aid=d['asset']['id'];need(aid in plates and aid not in obs and ref==V.ref(b),'invalid observation mapping')
        obs[aid]=V.validate_observation(d,rec[aid][1],plates[aid],L,rec,m,source_anc,{x['id'] for x in b['parents']},c.m.ledger())
    rows=[summary(L,f,plates,obs) for f in result['frames']]
    for x,y in zip(rows,observ['frames']):
        need(x['frame']==y['frame'] and x['known']==y['known'] and x['background_depth_sha256']==y['background_depth_sha256'] and x['foreground_depth_sha256']==y['front_depth_sha256'],'independent observation/registration disagreement')
    need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,len(rows)-1]),'full frame scope required')
    again=Manifest(m.path,project=m.project,trust=m.trust);need(G.closure(again,c.id,G.declared_paths(c))==rec,'record changed during preflight')
    # The observation remains explicitly draft. Independently record whether
    # underlying native geometry/material/camera and catalog/source are
    # currently production-authorized; never credit the draft request itself.
    from policy import POLICY
    from gateset import witness
    try:
        guard(m,[refs[k] for k in ('motion','camera','plan','layout','plates')],POLICY,'release',witness(m))
        standing='CURRENT_APPROVED_UPSTREAM'
    except Blocked:
        standing='UPSTREAM_APPROVAL_BLOCKED'
    return dict(upstream_standing=standing,format=KIND+'-1',version=RULES,request=V.ref(ra),observation=V.ref(va),frames=rows,authority='NUMERICAL_REGISTRATION_ONLY',production_eligible=False,provider_authorized=False,limitations=['no raster projection executed or verified','foreground props/actors, incident illumination and final visual approval require independent current evidence'])
def finding(c,v,why,units):
    r=V.row(c,'BPP-01',v,why,units);r['evidence'].update(checker='finish/background_projection_preflight.py',checker_version=RULES);return r
def gate(c):
    try:
        d=derive(c);need(B.same(d,B.read(c.file)),'preflight differs from exact replay')
        f=[x['frame'] for x in d['frames']];bad=[x['frame'] for x in d['frames'] if x['unknown'] or x['ambiguous'] or x['no_surface_objects']]
        return [finding(c,'PASS','exact native per-pixel source texel mapping',f),
                finding(c,'NEEDS REVIEW','coverage/occlusion unfilled; actual raster execution/art/lighting not verified' if bad else 'actual raster execution/art/lighting not verified',bad or f)]
    except (Exception,SystemExit) as e:return [finding(c,'FAIL',str(e)[:240],[c.id])]
