"""Finite optical geometry -> depth-qualified per-ray numeric work spans.

No actual pixels, shader, art, alpha image, encoder or renderer. Full geometry
means the finite author proxy, not real hair/leaf/rain appearance. Future
registered receiver read requires exact separately authorized diagnostic scope.
"""
import sys,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import native_effect_geometry as NEG,production_cels as PC,production_cel_worker as CW,background_observation as V
from render import native_occlusion_record as N,native_occlusion as O,depth_rank_consumer as D,raster_provenance as RPV,environment_rank_layers as ERL,actor_shadow as ASG
from world import background_plan as B
from gates import motion_camera as CAM
from studio import media_authority as MA
RULES='native-optical-recipe-1';KIND='native-optical-recipe';MODE=KIND
need=PC.need
EPS=1e-7
MAX_RAYS=2_100_000
MAX_PAIRS=30_000_000

def sphere_interval(o,d,c,r):
    w=o-c;b=d@w;disc=b*b-(w@w-r*r);hit=disc>=-EPS
    s=np.sqrt(np.maximum(disc,0));return np.where(hit,-b-s,np.inf),np.where(hit,-b+s,-np.inf)

def capsule_interval(o,d,a,b,r):
    """Union of finite cylinder and two spherical caps. Convex capsule
    intersection is one interval. Parallel side case uses the axial range."""
    u=b-a;length=float(np.linalg.norm(u))
    if length<=EPS:return sphere_interval(o,d,a,r)
    axis=u/length;w=o-a;du=d@axis;wu=float(w@axis);dp=d-du[:,None]*axis;wp=w-wu*axis
    A=np.einsum('ij,ij->i',dp,dp);Bv=dp@wp;C=float(wp@wp-r*r);disc=Bv*Bv-A*C
    parallel=A<=EPS**2
    rad_ok=(~parallel&(disc>=-EPS))|(parallel&(C<=EPS))
    safe=np.where(parallel,1,A);root=np.sqrt(np.maximum(disc,0))
    radial_lo=np.where(parallel,-np.inf,(-Bv-root)/safe);radial_hi=np.where(parallel,np.inf,(-Bv+root)/safe)
    axial_parallel=abs(du)<=EPS**2;axial_ok=~axial_parallel|((wu>=-EPS)&(wu<=length+EPS))
    safe=np.where(axial_parallel,1,du);t0=-wu/safe;t1=(length-wu)/safe
    lo=np.maximum(radial_lo,np.where(axial_parallel,-np.inf,np.minimum(t0,t1)))
    hi=np.minimum(radial_hi,np.where(axial_parallel,np.inf,np.maximum(t0,t1)))
    valid=rad_ok&axial_ok&(lo<=hi+EPS)
    lo=np.where(valid,lo,np.inf);hi=np.where(valid,hi,-np.inf)
    for c in (a,b):
        x,y=sphere_interval(o,d,c,r);lo=np.minimum(lo,x);hi=np.maximum(hi,y)
    return lo,hi

def intervals(o,d,shape):
    """Unit rays, output positive metric ray parameters. Near-plane geometry
    is a separate projection hold. For finite quad, exact center-ray depth."""
    o=np.asarray(o,float);d=np.asarray(d,float)
    need(o.shape==(3,) and np.isfinite(o).all() and d.ndim==2 and d.shape[1]==3 and np.isfinite(d).all() and 0<len(d)<=MAX_RAYS and np.allclose(np.linalg.norm(d,axis=1),1.,atol=EPS,rtol=0),'invalid optical rays')
    kind=shape['primitive']
    if kind in ('sphere','capsule'):
        pts=np.asarray(shape['centers_m'],float);r=shape['radius_m'];need(pts.shape==((1 if kind=='sphere' else 2),3) and np.isfinite(pts).all() and type(r) in (int,float) and math.isfinite(r) and r>EPS,'invalid finite optical volume')
        lo,hi=sphere_interval(o,d,pts[0],r) if kind=='sphere' else capsule_interval(o,d,*pts,r)
        tangent=(hi-lo)<=EPS
        if kind=='capsule':
            tmax=np.where(np.isfinite(hi)&(hi>0),hi,0);dist=ASG.distances(np.broadcast_to(o,d.shape),d,*pts,tmax)
            tangent|=abs(dist-r)<=EPS
    else:
        need(kind=='finite-quad','unknown optical primitive');p,n=B.polygon(shape['vertices_m'],'effect quad')
        need(len(p)==4,'exact finite quad required')
        den=d@n;safe=np.where(abs(den)>EPS,den,1.);t=float((p[0]-o)@n)/safe;point=o+t[:,None]*d
        inside=abs(den)>EPS;edge=np.zeros(len(d),bool)
        for a,b in zip(p,np.roll(p,-1,axis=0)):
            edge_d=np.cross(b-a,point-a)@n;inside&=edge_d>=-EPS;edge|=abs(edge_d)<=EPS
        coplanar=(abs(den)<=EPS)&(abs(float((p[0]-o)@n))<=EPS)
        lo=np.where(coplanar,EPS,np.where(inside,t,np.inf));hi=np.where(coplanar,2*EPS,np.where(inside,t,-np.inf));tangent=edge|coplanar
    hit=np.isfinite(lo)&np.isfinite(hi)&(hi>EPS)&(lo<=hi+EPS)
    # Origin inside/tangent or surface grazing cannot be assigned a draw depth.
    unknown=hit&((lo<=EPS)|tangent)
    valid=hit&~unknown
    return dict(hit=hit,unknown=unknown,near=np.where(valid,lo,np.nan),far=np.where(valid,hi,np.nan))

def ray_grid(cam,size):
    w,h=size;need(type(w) is int and type(h) is int and 0<w*h<=MAX_RAYS,'optical ray budget')
    yy,xx=np.mgrid[0:h,0:w];inv=np.linalg.inv(cam['M'][:,:3]);d=np.stack([xx+.5,yy+.5,np.ones_like(xx)],axis=-1).reshape(-1,3)@inv.T
    d/=np.linalg.norm(d,axis=1)[:,None]
    scale=d@cam['d'];need(np.all(scale>EPS),'camera ray back-facing')
    return d,scale

def commit_receiver(layers):
    """Numerical independent support/alpha/depth commitments, no RGBA bytes.
    Actual callback uses NOC observations behind MA. Fixtures pass only numeric
    commitment arrays, never claim independent enrolled observation."""
    out={}
    for sid,l in layers.items():
        active,finite,sky=O.arrays(l,l['support'].shape)
        out[sid]=dict(active=active,known=l['alpha_known'],opaque=l['rgba'][:,:,3]==255,near=l['near'],far=l['far'])
    return out

def receiver_shape(rec,shape):
    need(isinstance(rec,dict) and O.BACKGROUND in rec,'missing actual receiver background')
    for sid,r in rec.items():
        PC.keys(r,'active known opaque near far','receiver commitment')
        need(all(isinstance(r[k],np.ndarray) and r[k].shape==shape and r[k].dtype==bool for k in ('active','known','opaque')) and all(isinstance(r[k],np.ndarray) and r[k].shape==shape and r[k].dtype==np.float64 for k in ('near','far')),'invalid receiver arrays')
        n,f=r['near'],r['far'];finite=np.isfinite(n)&np.isfinite(f);sky=np.isposinf(n)&np.isposinf(f);missing=np.isnan(n)&np.isnan(f)
        need(np.all(finite|sky|missing) and np.all(n[finite]>0) and np.all(n[finite]<=f[finite]) and not np.any(r['opaque']&(~r['known']|~r['active'])),'invalid receiver interval/opacity')
        need(sid==O.BACKGROUND or not np.any(sky),'non-background infinite receiver')
    need(np.all(rec[O.BACKGROUND]['active']),'background receiver coverage omitted')
    return rec

def classify(hit,receivers,display_known,unknown_actor_coverage):
    """Whole proxy ray interval vs all independent receiver/actor depths.
    Source unknown stays unknown even if a known foreground occludes it.
    Actor coverage with no enrolled metric observer is not safe to assume
    elsewhere in the image; registered mode supplies a global hold."""
    shape=display_known.shape;receiver_shape(receivers,shape)
    active=hit['hit'];need(active.shape==shape and hit['unknown'].shape==shape,'optical receiver scope differs')
    near,far=hit['near'],hit['far'];unknown=hit['unknown'].copy()|active&~display_known
    behind=np.zeros(shape,bool);potential=np.zeros(shape,bool)
    for sid,r in receivers.items():
        overlap=active&r['active'];n,f=r['near'],r['far']
        ordered=(far+EPS<n)|(f+EPS<near)
        unknown|=overlap&(~r['known']|np.isnan(n)|~ordered)
        behind|=overlap&r['known']&r['opaque']&(f+EPS<near)
        potential|=overlap&r['known']&~r['opaque']&(f+EPS<near)
    # Layer-before ordering of translucent material needs an actual rank
    # consumer; do not produce a precomposited overlay over nearer layers.
    unknown|=potential
    if unknown_actor_coverage:unknown|=active
    return dict(proxy_hit=active,withheld=active&unknown,hidden=active&behind&~unknown,front_candidate=active&~(behind|unknown))

def runs(mask):
    """Canonical sparse row-major runs, numerical support only."""
    ids=np.flatnonzero(mask.ravel())
    if not len(ids):return []
    cuts=np.flatnonzero(np.diff(ids)>1)+1;groups=np.split(ids,cuts)
    return [[int(g[0]),int(len(g))] for g in groups]

def make(geometry,cam,size,receivers,display_known,*,unknown_actor_coverage):
    need(geometry['authority']=='FINITE_EFFECT_RASTER_RECIPE_METADATA_ONLY' and geometry['production_eligible'] is False and geometry['raster_authorized'] is False,'wrong candidate geometry authority')
    w,h=size;shape=(h,w);need(display_known.shape==shape and display_known.dtype==bool,'invalid observed receiver canvas')
    receiver_shape(receivers,shape);d,scale=ray_grid(cam,size)
    candidates=[r for r in geometry['rows'] if r.get('geometry') is not None]
    need(max(len(candidates),len(candidates)*(len(candidates)-1)//2)*w*h<=MAX_PAIRS,'effect ray/pair budget; no sampled fallback')
    rows=[];intervals_by={}
    for r in geometry['rows']:
        if r.get('geometry') is None:rows.append(dict(id=r['id'],status=r['status'],support=None));continue
        g=r['geometry'];projection=NEG.bounds(g,cam,size);need(PC.same(r['projection'],projection),'effect geometry projection differs from exact current camera')
        if projection['status']!='FINITE_CANDIDATE_OCCLUSION_HOLD':
            rows.append(dict(id=r['id'],status=projection['status'],support=None));continue
        z=intervals(cam['eye'],d,g)
        z={k:(v*scale if k in ('near','far') else v).reshape(shape) for k,v in z.items()}
        masks=classify(z,receivers,display_known,unknown_actor_coverage)
        intervals_by[r['id']]=(z,masks)
        rows.append(dict(id=r['id'],status='FINITE_PROXY_RAY_RECIPE_ONLY',style_sha256=r['style_sha256'],geometry_sha256=B.digest(g),optical_rgba_u8=r['rgba_u8'],near_sha256=O.depth_hash(z['near']),far_sha256=O.depth_hash(z['far']),support={k:dict(pixels=int(v.sum()),runs=runs(v),mask_sha256=V.digest(v)) for k,v in masks.items()}))
    # Independent effect-to-effect depth: any overlapping or uncertain interval
    # cannot be painter-ordered, even when both source shapes are declared.
    amb=np.zeros(shape,bool);ids=sorted(intervals_by)
    for j,k in enumerate(ids):
        a,am=intervals_by[k]
        for l in ids[j+1:]:
            b,bm=intervals_by[l];ordered=(a['far']+EPS<b['near'])|(b['far']+EPS<a['near'])
            amb|=am['proxy_hit']&bm['proxy_hit']&~ordered
    for r in rows:
        if r['id'] not in intervals_by:continue
        z,m=intervals_by[r['id']];blocked=m['proxy_hit']&amb
        if blocked.any():
            m['withheld']|=blocked;m['hidden']&=~blocked;m['front_candidate']&=~blocked
            r['support']={k:dict(pixels=int(v.sum()),runs=runs(v),mask_sha256=V.digest(v)) for k,v in m.items()}
    # Deterministic far-to-near ranks among only the proven front candidates.
    # Each rank is sparse numeric support, not an actual alpha or renderer layer.
    rank_rows=[]
    for sid in ids:
        z,m=intervals_by[sid];active=m['front_candidate'];rank=np.zeros(shape,np.int32)
        for other in ids:
            if other==sid:continue
            oz,om=intervals_by[other];rank+=active&om['front_candidate']&(oz['near']>z['far']+EPS)
        for j in np.unique(rank[active]):
            mask=active&(rank==j);rank_rows.append(dict(id=sid,rank_from_far=int(j),support_runs=runs(mask),support_sha256=V.digest(mask)))
    support_runs=sum(len(z['runs']) for r in rows if r['support'] is not None for z in r['support'].values())+sum(len(r['support_runs']) for r in rank_rows)
    need(support_runs<=1_000_000,'numeric optical span budget; no sampled fallback')
    return dict(format=RULES,rank_recipe=rank_rows,geometry_sha256=B.digest(geometry),size=size,rows=rows,receiver_commitment_sha256=B.digest({s:{k:(O.depth_hash(x) if k in ('near','far') else V.digest(x)) for k,x in r.items()} for s,r in sorted(receivers.items())}),
        effect_overlap_unknown_sha256=V.digest(amb),effect_overlap_unknown_pixels=int(amb.sum()),actor_coverage_unknown=bool(unknown_actor_coverage),production_eligible=False,raster_authorized=False,authority='FINITE_OPTICAL_RAY_RECIPE_METADATA_ONLY',
        holds=geometry['holds']+['all synthetic author shape/opacity remain optical candidates; independent actual silhouette and material observer absent','full shape ray support is not texture or shaded artwork; overlapping depth and unknown receiver paint withheld','future depth-ranked effect consumer and verified execution missing'])

def declaration(o):
    import re
    need(isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames','fps'} and o['kind']==KIND and isinstance(o['id'],str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,63}',o['id']) and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]>=0 and o['frames'][0]==o['frames'][1] and isinstance(o['shot'],str) and o['shot'] and o['shot']!='all','exact diagnostic native optical recipe declaration required')
    need(o['path']==f"native-optical-recipes/{o['id']}-{o['fps']}-{o['frames'][0]}.json",'wrong exact optical recipe path')
    return o

def authorized_prepare(m,root,project,selected,guards,declared):
    """Future exact signed diagnostic owner stage only, before any actual
    registered raster read. Returns numeric metadata; never emits a pixel."""
    MA.active(MODE);MA.require(m,project,MODE,declared)
    declaration(declared);hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}','render/native_optical_recipe.py',MODE] and s.get('diagnostic') is True]
    need(len(hits)==1 and hits[0]['inputs']==list(selected),'owner declared source roles differ')
    from gateset import Ctx
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards) and [rec[i][1]['kind'] for i in selected]==['renderrequest',NEG.KIND,N.KIND,ERL.KIND],'exact request/native geometry/NOC/environment-rank receiver roles required')
    qi,gi,ni,ei=selected;q,F=D.verified_request(live,c,rec,qi)
    ga=rec[gi][1];need(ga.get('draft') is True,'geometry is candidate-only')
    gd=RPV.jd(rec,gi);g2=NEG.derive(live,root,project,PC.selected(ga),PC.guarded(ga));need(PC.same(gd,g2),'geometry candidate differs from registered independent replay')
    need((gd['rate'],gd['shot'],gd['i'])==(str(declared['fps']),declared['shot'],declared['frames'][0]),'owner declared native scope differs')
    obs=RPV.jd(rec,ni);need((gd['rate'],gd['shot'],gd['i'])==(obs['rate'],obs['shot'],obs['i']) and obs['request']==PC.pin(rec[qi][1]) and gd['native_camera']==PC.pin(rec[q['inputs']['camera']['id']][1]),'geometry/NOC native camera or scope differs')
    MA.active(MODE);MA.require(live,project,MODE,declared)
    result,layers,holds,source=N.inputs(Ctx(root,project,rec[ni][0],m=live,id=ni))
    ea=rec[ei][1];ed=RPV.jd(rec,ei);need(ea.get('draft') is True and ed['request']==PC.pin(rec[qi][1]) and ed['noc']==PC.pin(rec[ni][1]) and (ed['rate'],ed['shot'],ed['i'])==(gd['rate'],gd['shot'],gd['i']),'foreign environment receiver/hidden underpaint')
    MA.active(MODE);MA.require(live,project,MODE,declared)
    er,_,_=ERL.derive(live,root,project,PC.selected(ea),PC.guarded(ea),ea.get('shot'),ea.get('frames'));need(PC.same(er,ed),'environment receiver proof changed')
    # Actual current observer explicitly lacks independent metric actor depth.
    # Do not treat signed proxy support as full known actor coverage.
    unknown_actor_coverage=bool(source['actor_sources'])
    camera=F['camera'];rows=[r for r in camera['samples'][gd['shot']] if r['i']==gd['i']];need(len(rows)==1,'missing native camera');cam=CAM.read_projection(rows[0],*q['size'])
    recipe=make(gd,cam,q['size'],commit_receiver(layers),result['display_known'],unknown_actor_coverage=unknown_actor_coverage)
    MA.active(MODE);MA.require(live,project,MODE,declared)
    _,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'optical source changed')
    return dict(recipe,request=PC.pin(rec[qi][1]),geometry=PC.pin(ga),receiver=PC.pin(rec[ni][1]),environment_rank=PC.pin(ea),source=source,receiver_holds=holds,hidden_clean_underpaint_unknown_sha256=ed['environment']['hidden_clean_underpaint_unknown_sha256'],hidden_clean_underpaint_unknown_pixels=ed['environment']['hidden_clean_underpaint_unknown_pixels'])

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    """Future trusted coordinator only. Reads actual receiver source bytes
    under exact diagnostic MA scope, writes exclusively numeric JSON recipe.
    No pixel materialization or actual optical consumer authority."""
    from motion import worker as MW
    from render import native_raster_worker as W,proof_on_record as P
    need(approved_media is True,'code-only: optical recipe reads actual receiver ancestry')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    p=CW.attempt_folder(m,output);d=authorized_prepare(m,root,project,selected,guards,declared)
    raw=MW.canon(d)+b'\n';MA.active(MODE);MA.require(m,project,MODE,declared)
    f=W.atomic_stage(m,p,declared['path'],raw)
    try:
        again=authorized_prepare(m,root,project,selected,guards,declared);MA.active(MODE);MA.require(m,project,MODE,declared)
        need(PC.same(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'optical recipe changed')
    except Exception:
        # Never inspect staged bytes after authority expired. Failed work is
        # not registered; ordinary coordinator reconciles immutable staging.
        raise
    return dict(format=RULES,mode=MODE,output=dict(id=declared['id'],kind=KIND,path=declared['path'],sha256=P.sha(raw)),scope=dict(rate=str(declared['fps']),shot=declared['shot'],frames=declared['frames']),selected=[PC.pin(m.d['artifacts'][i]) for i in selected],guards=[PC.pin(m.d['artifacts'][i]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_FINITE_OPTICAL_RECIPE_METADATA_ONLY')

RULE='NOR-01';HOLD='NOR-02'

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact numerical optical recipe and independently replayed receivers; no physical or raster approval',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='current signed native style, finite geometry and measured receiver records',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/native_optical_recipe.py',checker_version=RULES))

def gate(c):
    try:
        # Scope first: no selected ancestry or even artifact bytes are opened
        # in the independent replay unless the live owner token covers this
        # exact declaration. Gate shape metadata itself remains read-only.
        MA.active(MODE)
        hits=[o for s in c.project['stages'] if s.get('diagnostic') is True for o in s.get('makes',[]) if o['id']==c.id]
        need(len(hits)==1,'missing exact original optical recipe stage');o=declaration(hits[0]);MA.require(c.m,c.project,MODE,o)
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==KIND and a.get('draft') is True and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==z for i,(_,z) in rec.items()),'stale/wrong optical recipe scope')
        d=authorized_prepare(m,c.root,c.project,PC.selected(a),PC.guarded(a),o);MA.active(MODE);MA.require(m,c.project,MODE,o)
        need(PC.same(d,RPV.jd(rec,c.id)) and G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'optical recipe differs from independent source replay')
        return [finding(c,RULE,'PASS','exact finite proxy ray intervals and source-qualified rank support only'),finding(c,HOLD,'NEEDS REVIEW','; '.join(d['holds']+d['receiver_holds'])[:500])]
    except (PC.Hold,MA.Refused) as e:return [finding(c,HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,RULE,'FAIL',str(e)[:300])]

REGISTRY=[
 dict(id=RULE,token='RULE',family='world',department='effects',purpose='exact finite candidate optical ray-depth support and ordered numeric rank recipe',applies_to=['environment','frame'],checker='render/native_optical_recipe.py:gate',inputs=[KIND,'renderrequest',NEG.KIND,N.KIND,ERL.KIND],unit='environment-frame',tolerance='exact finite proxy ray intervals, receiver masks and camera/native scope',tolerance_source='registered signed geometry and independent native source receiver',severity='blocking',controls=['native_optical_recipe:test_two_layouts_and_unknown','native_optical_recipe:test_ordered_two_rank_recipe'],faults=['native_optical_recipe:test_effect_overlap_and_wrong_camera','native_optical_recipe:test_registered_no_scope']),
 dict(id=HOLD,token='HOLD',family='world',department='effects',purpose='actor depth, hidden underpaint, full optical art and renderer remain unresolved',applies_to=['environment','frame'],checker='render/native_optical_recipe.py:gate',inputs=[KIND],unit='environment-frame',tolerance='strict no unauthorized raster read or visual claim',tolerance_source='exact owner authorization, independent geometry and source coverage',severity='blocking',controls=['native_optical_recipe:test_two_layouts_and_unknown'],faults=['native_optical_recipe:test_registered_no_scope','native_optical_recipe:test_effect_overlap_and_wrong_camera'])]
