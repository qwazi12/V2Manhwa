"""Independent expected environment layer measurements, no media writer.

Expected depth/identity comes from exact native finite polygons, expected RGB
from independently signed source observations. Candidate art cannot define
either. Actual layer alpha/RGB and separately reported depth/ownership are
checked quantitatively. A declared depth array is not an observed physical
measurement, and the current picture observer has no metric-depth capability.
"""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import observer as OB
from finish import background_observation as V,production_cels as PC
from world import background_plan as B,background_gate as G
from render import environment_recipe as R,raster_provenance as RPV,proof_on_record as P
RULES='environment-visual-observation-2'
KIND='environment-layer-observation'
RAW_KIND='environment-layer-rgba'
OBS_KIND='environment-layer-measurement'
FORMAT='environment-layer-observation-1'
MEAS='environment-layer-measurement-1'
RULE='ENV-VIS-01';UNKNOWN_RULE='ENV-VIS-02'
need=PC.need
keys=PC.keys
pin=PC.pin
EPS=1e-6
MAX_PIXELS=2_100_000
BACKGROUND='__background__'

def independent_depth(L,shot,i):
    """Independent all-surface ray intersection, no BVO/BR dependency.
    Camera directions use solve of each pixel center; plane tests use
    oriented edge dot against independently calculated normals."""
    w,h=L.w,L.h;need(0<w*h<=MAX_PIXELS,'environment pixel cap')
    cam=L.cams[shot][i];loc=L.shotloc[shot]['location'];geo=L.geometry(loc,i)
    y,x=np.indices((h,w));uv=np.stack((x.ravel()+.5,y.ravel()+.5,np.ones(w*h)),axis=0)
    D=np.linalg.solve(cam[0][:,:3],uv).T;eye=np.linalg.solve(cam[0][:,:3],-cam[0][:,3])
    need(np.allclose(eye,cam[1],atol=1e-8,rtol=0),'camera centre inconsistent')
    ids=sorted(geo);need(BACKGROUND not in ids,'reserved environment layer id')
    closest=np.full((2,w*h),np.inf);runner=closest.copy()
    owner=np.full((2,w*h),-1,np.int32)
    for j,sid in enumerate(ids):
        s=geo[sid];p,n=B.polygon(s['world'].tolist(),sid)
        need(np.allclose(n,s['normal'],atol=1e-8,rtol=0),'surface normal inconsistent')
        with np.errstate(divide='ignore',invalid='ignore'):
            dn=D@n;z=(n@(p[0]-eye))/dn
            hit=(np.abs(dn)>B.EPS)&(z>B.EPS)&np.isfinite(z)
            q=eye+D*z[:,None]
            for a,b in zip(p,np.roll(p,-1,axis=0)):hit &= ((q-a)@np.cross(n,b-a))>=-B.EPS
        z=np.where(hit,z,np.inf)
        for k in (0,1) if s['role']!='prop' else (1,):
            first=z<closest[k]
            runner[k]=np.minimum(runner[k],np.where(first,closest[k],z))
            owner[k,first]=j;closest[k]=np.minimum(closest[k],z)
    with np.errstate(invalid='ignore'):tie=np.any(np.abs(runner-closest)<=B.EPS,axis=0)
    sky=L.locations[loc]['sky']
    if sky:
        owner[0,owner[0]<0]=len(ids);ids.append(sky['id'])
    return dict(ids=ids,bg=owner[0].reshape(h,w),front=owner[1].reshape(h,w),bg_depth=closest[0].reshape(h,w),front_depth=closest[1].reshape(h,w),tie=tie.reshape(h,w),geometry=geo)

def expected(L,shot,i,projected):
    """Geometry-independent measurement of the expected source-render buffers.
    Source holes remain unknown even if a candidate has opaque paint."""
    q=independent_depth(L,shot,i);h,w=L.h,L.w;ids=q['ids']
    need(ids==projected['surface_ids'] and np.array_equal(q['front'],projected['front_labels']) and
         np.array_equal(q['tie'],projected['ambiguous']) and np.array_equal(V.canonical_depth(q['front_depth']),V.canonical_depth(projected['front_depth'])) and
         np.array_equal(q['bg'],projected['background_labels']) and np.array_equal(V.canonical_depth(q['bg_depth']),V.canonical_depth(projected['background_depth'])),
         'source recipe depth disagrees with independent geometry')
    bg=projected['background_rgba'];known=projected['background_known'];need(bg.shape==(h,w,4) and known.shape==(h,w) and known.dtype==bool,'invalid source-derived background buffer')
    need(np.array_equal(bg[:,:,3]==255,known) and not np.any(bg[~known]) and not np.any(known&(q['tie']|(q['bg']<0))),'background alpha differs from source ownership')
    # Every geometric visible prop face is required, including an entirely
    # unknown one. No disappearance by omitted layer or new arbitrary paint.
    # A frame needs a receiver behind every pixel, even if no finite
    # receiver or explicit sky is registered there. This is an obligation,
    # not new geometry: keep labels/depth/physical support unchanged.
    out={BACKGROUND:dict(rgba=bg,geometric=(q['bg']>=0)&~q['tie'],required=np.ones((h,w),bool),known=known,
                         labels=q['bg'],depth=q['bg_depth'])}
    for j,sid in enumerate(ids):
        if q['geometry'].get(sid,{}).get('role')!='prop':continue
        visible=(q['front']==j)&~q['tie']
        if not np.any(visible):continue
        a=projected['prop_rgba'].get(sid,np.zeros_like(bg));k=a[:,:,3]==255
        need(a.shape==bg.shape and not np.any(a[~k]) and not np.any(k&~visible),'source prop RGBA lies outside independent front surface')
        out[sid]=dict(rgba=a,known=k,geometric=visible,required=visible.copy(),labels=np.where(visible,j,-1),depth=np.where(visible,q['front_depth'],np.inf))
    need(set(projected['prop_rgba'])<=set(out)-{BACKGROUND},'foreign source prop layer')
    return q,out

def unpack_depth(rows,n):
    need(isinstance(rows,list),'missing independently reported depth runs')
    z=np.empty(n,float);i=0
    for row in rows:
        need(isinstance(row,list) and len(row)==2 and type(row[0]) is int and row[0]>0 and i+row[0]<=n,'invalid depth run')
        count,value=row
        need(value is None or type(value) in (int,float) and np.isfinite(value) and value>0,'invalid metric depth value')
        z[i:i+count]=np.inf if value is None else value;i+=count
    need(i==n,'depth runs incomplete')
    return z

def missing_coverage(layer):
    # Missing receiver geometry and missing paint both remain held, but
    # only actual geometrically identified source pixels may be known.
    g=layer['geometric'];k=layer['known'];r=layer['required']
    need(g.shape==k.shape==r.shape and all(x.dtype==bool for x in (g,k,r)) and not np.any(g&~r) and not np.any(k&~g),'invalid environment receiver coverage obligation')
    return r&~k

def measure(layer,ids,actual,observed):
    """Numerical checks only. Unknown areas/independent runtime evidence
    remain holds, even when declared arrays happen to match expected."""
    h,w=layer['known'].shape;geo=layer['geometric'];known=layer['known'];labels=layer['labels'];z=layer['depth']
    need(actual.shape==(h,w,4) and actual.dtype==np.uint8,'wrong actual RGBA canvas')
    need(np.array_equal(actual,layer['rgba']),'actual decoded pixels differ from independently mapped source pixels (including unknown/alpha)')
    keys(observed,'surface_runs depth_runs','measured geometry')
    mask=V.unpack(observed['surface_runs'],w*h,ids).reshape(h,w)
    measured=mask>=0
    need(np.array_equal(measured,known) and np.all(mask[known]==labels[known]),'independently reported ownership/mask contradicts known source/native surface')
    d=unpack_depth(observed['depth_runs'],w*h).reshape(h,w)
    want=known&np.isfinite(z)
    need(np.array_equal(np.isfinite(d),want) and np.allclose(d[want],z[want],atol=EPS,rtol=0),'metric depth differs from exact camera-ray depth')
    need(not np.any(known&~geo),'source ownership outside finite geometry')
    return dict(known=int(known.sum()),unknown=int(missing_coverage(layer).sum()),rgba_sha256=V.digest(actual),mask_sha256=V.digest(mask),
        depth_sha256=V.digest(V.canonical_depth(d)),metric_depth_pixels=int(want.sum()),authority='NUMERIC_COMPARISON_ONLY')

def require_source_scope(c):
    # Check exact typed registered role shape using metadata only; no image
    # path lookup, closure hash, codec or reader before independent signed
    # current stage and original layer-observation producer permission.
    a=c.m.d['artifacts'][c.id];A=c.m.d['artifacts'];ids=[r['id'] for r in a['parents']]
    kinds=[A[i]['kind'] for i in ids]
    need(a['kind']==KIND and len(ids)==len(set(ids)) and kinds.count(R.KIND)==kinds.count('renderrequest')==1 and kinds.count(RAW_KIND)==kinds.count(OBS_KIND)>0 and len(kinds)==2+kinds.count(RAW_KIND)+kinds.count(OBS_KIND),'exact package/request and one raw/measurement pair per required layer')
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    from render import optical_metric_worker as OMW
    try:
        MA.active(KIND,'native-occlusion-observation','production-optical-source-proof','supplied-background-frame-proof')
        HA.require_read_scope(c.m,c.project,c.id,OMW.WORKER,KIND)
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('independently signed current optical source-layer observation read scope required') from e

def metric_source_kind(m,c,rec,pkg,intent):
    from render import native_environment_package as NEP,optical_metric_worker as OMW
    native=NEP.source_scope(m,c,pkg)
    if native:need(len(intent)==1 and rec[next(iter(intent))][1]['kind']==OMW.REQUEST,'current native environment measurement requires exact derived request')
    else:need(all(rec[j][1]['kind']==OMW.INTENT for j in intent),'foreign native request on legacy environment measurement')
    return native

def inspect(c):
    require_source_scope(c)
    from gateset import Ctx
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()) and a['kind']==KIND and p==Path(c.file).resolve(),'wrong/stale observation record')
    selected=PC.noncode(a,rec);need(len(selected)==len(PC.selected(a)),'code must be guard-only')
    packages=[i for i in selected if rec[i][1]['kind']==R.KIND];requests=[i for i in selected if rec[i][1]['kind']=='renderrequest']
    raw=[i for i in selected if rec[i][1]['kind']==RAW_KIND];meas=[i for i in selected if rec[i][1]['kind']==OBS_KIND]
    need(len(packages)==len(requests)==1 and len(raw)==len(meas)>0 and len(selected)==2+len(raw)+len(meas),'exact package/request and one raw/measurement pair per required layer')
    pkg,req=packages[0],requests[0]
    PC.approved(c,m,PC.selected(a)+PC.guarded(a))
    d=RPV.jd(rec,c.id);keys(d,'format package request rate shot i layers authority','environment-layer observation')
    need(d['format']==FORMAT and d['authority']=='INDEPENDENT_MEASUREMENT_ONLY' and d['package']==pin(rec[pkg][1]) and d['request']==pin(rec[req][1]),'observation source scope or authority differs')
    need(d['rate'] in ('24','48','60') and type(d['i']) is int and a.get('shot')==d['shot'] and a.get('frames')==[d['i'],d['i']],'wrong observation native clock')
    pc=Ctx(c.root,c.project,rec[pkg][0],m=m,id=pkg);loaded=R.load(pc)
    need(loaded[1][req][1]==rec[req][1] and req in PC.selected(rec[pkg][1]),'package from foreign native request')
    projected,receipt=R.expected_memory(pc,loaded,d['rate'],d['shot'],d['i']);L=loaded[4](d['rate']);g,expected_layers=expected(L,d['shot'],d['i'],projected)
    rows=d['layers'];need(isinstance(rows,list) and {r.get('surface') for r in rows}==set(expected_layers) and len(rows)==len(expected_layers),'omitted/foreign/duplicate required environment layers')
    seen_raw=set();seen_meas=set();results={};holds=[]
    for r in rows:
        keys(r,'surface raster measurement','layer pair');sid=r['surface'];ri,mi=r['raster']['id'],r['measurement']['id']
        need(ri in raw and mi in meas and ri not in seen_raw and mi not in seen_meas and r['raster']==pin(rec[ri][1]) and r['measurement']==pin(rec[mi][1]),'foreign/stale/duplicate layer evidence')
        seen_raw.add(ri);seen_meas.add(mi)
        ra,ma=rec[ri][1],rec[mi][1]
        for b in (ra,ma):need(b.get('shot')==d['shot'] and b.get('frames')==a.get('frames'),'layer evidence wrong native scope')
        mp=set(PC.noncode(ma,rec));mi_intent={j for j in mp if rec[j][1]['kind'] in ('optical-metric-observation-intent','optical-metric-observation-request')}
        raw_roles=set(PC.noncode(ra,rec));pr={j for j in raw_roles if rec[j][1]['kind']=='prop-raster-request-set'}
        need(raw_roles-pr=={pkg,req} and mp-mi_intent-pr=={pkg,req,ri} and pr<=mp and len(mi_intent)<=1 and len(pr)<=1,'measurement lacks exact raw layer and authorized source ancestry')
        from render import native_environment_package as NEP,prop_raster_requests as PR,optical_metric_worker as OMW
        native=metric_source_kind(m,c,rec,pkg,mi_intent)
        if native and sid!=BACKGROUND:
            PC.wait(len(pr)==1,'native prop face missing exact current raster request evidence')
            j=next(iter(pr));PC.approved(c,m,[j]);document=RPV.jd(rec,j)
            for outid,mode in ((ri,RAW_KIND),(mi,OBS_KIND)):
                decl=[o for stage in c.project['stages'] if stage.get('run')==['{py}',OMW.WORKER,mode] for o in stage.get('makes',[]) if o.get('id')==outid]
                need(len(decl)==1,'missing exact current prop raster/measurement producer declaration')
                bound=PR.match_optical(document,decl[0],pin(rec[req][1]))
                need(bound['scope']['prop']==g['geometry'][sid]['object'] and bound['scope']['source']==projected['prop_source_lineage'].get(sid),'actual approved native prop source differs from declared request')
        else:need(not pr,'foreign prop raster request on background/legacy observation')
        v=RPV.jd(rec,mi);keys(v,'format raster package request surface rate shot i expected_scope geometry observer depth_observation','observed layer')
        need(v['format']==MEAS and v['raster']==r['raster'] and v['package']==d['package'] and v['request']==d['request'] and (v['surface'],v['rate'],v['shot'],v['i'])==(sid,d['rate'],d['shot'],d['i']) and v['expected_scope']==B.digest(receipt),'measurement changed exact expected source scope')
        b=RPV.stable(rec,ri,P.MAX_PNG);rgba=RPV.decode_image(b,[L.w,L.h],'raster')[:,:,[2,1,0,3]].copy()
        results[sid]=measure(expected_layers[sid],g['ids'],rgba,v['geometry'])
        from render import optical_metric_proof as MP
        from studio import media_authority as MA
        clock=dict(shot=d['shot'],frame=d['i']//L.clock.export_step(L.fps),i=d['i'],fps=int(d['rate']))
        try:MP.env_observation(m,c,rec,v,g,expected_layers[sid],receipt,[L.w,L.h],clock)
        except (PC.Hold,MA.Refused) as ex:holds.append(sid+': '+str(ex))
        if results[sid]['unknown']:holds.append(sid+': unknown source/disocclusion')
    need(seen_raw==set(raw) and seen_meas==set(meas),'unused selected layer evidence')
    if projected['no_surface_objects'] or np.any(g['tie']):holds.append('unresolved world geometry/ambiguous depth')
    # Actor overlap is evaluated independently at the NOC aggregate.
    now=G.Manifest(m.path,project=m.project,trust=m.trust);need(G.closure(now,c.id,G.declared_paths(c))==rec,'observation ancestry changed')
    R.fresh(pc,loaded[0],loaded[1])
    return results,holds

def gate(c):
    def f(rule,v,msg,units):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,unit='environment-layer',shot=a.get('shot') or 'all',frames=a.get('frames'),
            units=units if v=='PASS' else [],missing=[] if v=='PASS' else units,observed=msg,
            expected='source-derived independent finite geometry, actual layer and observed ownership/depth, independent visual capability',
            evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='registered source and independent ray/pixel observation',
            artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/environment_visual.py',checker_version=RULES))
    try:
        results,holds=inspect(c)
        return [f(RULE,'PASS','exact source RGBA and independently computed geometry match declared layer measurements',sorted(results))]+([f(UNKNOWN_RULE,'NEEDS REVIEW','; '.join(holds)[:500],sorted(results))] if holds else [])
    except PC.Hold as e:return [f(UNKNOWN_RULE,'NEEDS REVIEW',str(e),[c.id])]
    except (Exception,SystemExit) as e:return [f(RULE,'FAIL',str(e)[:300],[c.id])]

REGISTRY=[
 dict(id=RULE,token='RULE',family='world',department='background',purpose='independent finite ray depth and exact source-derived layer RGBA/ownership',
      applies_to=['environment','frame'],checker='render/environment_visual.py:gate',
      inputs=[KIND,RAW_KIND,OBS_KIND,R.KIND,'renderrequest'],unit='environment-layer',
      tolerance='exact RGBA and observed ownership; finite camera depth ±1e-6m',
      tolerance_source='independent finite polygon ray intersection and registered source observation',
      severity='blocking',controls=['environment_visual:test_control','environment_visual:test_scalar_ray_oracle'],
      faults=['environment_visual:test_changed_candidate','environment_visual:test_mask_forgery','environment_visual:test_depth_forgery','environment_visual:test_forged_expected','environment_visual:test_unregistered_background_receiver']),
 dict(id=UNKNOWN_RULE,token='UNKNOWN_RULE',family='world',department='background',purpose='missing independent observer/metric depth and actor overlap never credited',
      applies_to=['environment','frame'],checker='render/environment_visual.py:gate',
      inputs=[KIND,OBS_KIND,R.KIND],unit='environment-layer',
      tolerance='independent capability and complete verified ownership mandatory',tolerance_source='observer enrollment, exact source and scope',
      severity='blocking',controls=['environment_visual:test_unknown_retained'],faults=['environment_visual:test_receipt_absent','environment_visual:test_manifest_missing_parents','environment_visual:test_unregistered_background_receiver','f_optical_native_environment_profile:test_source_read_fenced_before_hash_and_decode'])]
