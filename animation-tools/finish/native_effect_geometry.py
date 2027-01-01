"""Exact source-bound effect work -> finite author-shaped numerical recipes.

No pixels, alpha/mattes, renderer, codec, source media decoding or write.
A signed author style states a candidate interpretation, never physical truth
or measured art. Future actual raster access requires separate MA authority.
"""
import sys,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import signer as SG
from finish import native_effect_work as NW,production_cels as PC,production_cel_worker as CW
from render import raster_provenance as RPV
from gates import motion_camera as CAM
from world import background_plan as B,background_gate as G
RULES='native-effect-geometry-1'
KIND='native-effect-geometry'
STYLE='native-effect-style'
need=PC.need
EPS=1e-7
MAX_ROWS=200000
SHAPES={'dust':('sphere',),'leaf':('leaf-quad','tether-ribbon'),'hair':('tether-capsule',),'cloth':('tether-ribbon',),'rain':('sphere','velocity-capsule')}

def style_facts(project,d,a,role):
    return SG.facts(action='review-native-effect-style',project=project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],
        gate='native-effect-style-'+role,rule='NES-01',rule_version=RULES,entity=a['id'],unit='effect-style',units=[r['target'] for r in d['styles']],decision='PASS',
        evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def style_shape(d,work_ref,work,source_refs,*,rain_material_source=None):
    PC.keys(d,'format work sources styles owner reviewer authority','effect style')
    need(d['format']==STYLE+'-1' and d['work']==work_ref and d['sources']==source_refs and source_refs and d['authority']=='AUTHOR_DECLARED_FINITE_APPEARANCE_CANDIDATE','foreign/unsupported authored effect source')
    native={r['id']:r for r in work['orders'] if r['status']!='RIGID_NOT_EFFECT'}
    rain={r['event'] for r in work['precipitation']['source_event_schedule'] if r['verb']=='rain'} if work['precipitation'] else set()
    out={}
    for r in d['styles']:
        PC.keys(r,'target kind material_source visual_source shape dimensions_m axis_world rgba_u8 authority','effect style row')
        target=r['target'];kind=r['kind'];shape=r['shape']
        need(isinstance(target,str) and target and target not in out and kind in SHAPES and shape in SHAPES[kind] and r['authority']=='AUTHOR_CREATED_OPTICAL_DESIGN_ONLY','duplicate or unsupported effect shape/authority')
        if kind=='rain':
            need(target in rain and isinstance(rain_material_source,str) and rain_material_source and r['material_source']==rain_material_source,'rain style needs actual source event/material, not individual drop count')
        else:
            need(target in native and native[target]['kind']==kind and native[target]['source']['material_source']==r['material_source'],'style foreign native entity/material')
            need((shape.startswith('tether-'))==(native[target]['mode']=='tether'),'style incompatible with native point/tether mode')
        need(r['visual_source'] in source_refs,'style source not independently registered selected evidence')
        dims=r['dimensions_m'];PC.keys(dims,{'sphere':'radius','tether-capsule':'radius','velocity-capsule':'radius length','leaf-quad':'width length','tether-ribbon':'width'}[shape],'explicit finite dimensions')
        need(all(type(v) in (int,float) and math.isfinite(v) and EPS<v<=2 for v in dims.values()),'unbounded/invalid explicit optical dimensions')
        axis=r['axis_world']
        if shape in ('tether-ribbon','leaf-quad'):
            # Leaf AIR solves no rotation. These orientation axes are explicitly
            # authored world directions, not inferred from wind.
            n=1 if shape=='tether-ribbon' else 2
            v=np.asarray(axis,float);need(v.shape==(n,3) and np.isfinite(v).all() and np.allclose(np.linalg.norm(v,axis=1),1.,atol=EPS,rtol=0) and (n==1 or abs(v[0]@v[1])<=EPS),'invalid authored shape axes')
        else:need(axis is None,'unneeded/unsupported free orientation')
        rgba=r['rgba_u8'];need(isinstance(rgba,list) and len(rgba)==4 and all(type(v) is int and 0<=v<=255 for v in rgba) and rgba[3]>0,'explicit optical color/opacity required')
        out[target]=r
    return out

def verify_signatures(m,d,a):
    ids=[]
    for role in ('owner','reviewer'):
        s=d[role];PC.wait(s is not None,'independent authored effect style signature missing')
        want=style_facts(m.project,d,a,role)
        need(isinstance(s,dict) and set(s)==set(SG.FORM)|{'sig'} and all(s.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'style signature from different content/source')
        need(not SG.counts({k:s[k] for k in SG.FORM},s['sig'],m.trust,role,m.ledger()),'untrusted effect style signature')
        ids.append(s['key_id'])
    need(ids[0]!=ids[1],'style owner and reviewer must be independent')

def finite_shape(style,points,velocity):
    """Exact bounded primitive. No inferred leaf spin or cloth topology.
    Rain length is authored optical streak geometry, not extra trajectory."""
    shape=style['shape'];dims=style['dimensions_m'];p=np.asarray(points,float);v=np.asarray(velocity,float)
    need(p.ndim==2 and p.shape[1]==3 and v.shape==p.shape and np.isfinite(p).all() and np.isfinite(v).all(),'invalid native point/velocity')
    if shape=='sphere':
        need(len(p)==1,'sphere requires point');return dict(primitive='sphere',centers_m=p.tolist(),radius_m=dims['radius'])
    if shape=='tether-capsule':
        need(len(p)==2,'tether requires endpoints');return dict(primitive='capsule',centers_m=p.tolist(),radius_m=dims['radius'])
    if shape=='velocity-capsule':
        need(len(p)==1,'rain point required');speed=float(np.linalg.norm(v[0]))
        if speed<=EPS:return None # no invented direction in calm
        # Optical streak trails actual velocity; no inferred prior drop position.
        return dict(primitive='capsule',centers_m=[p[0].tolist(),(p[0]-dims['length']*v[0]/speed).tolist()],radius_m=dims['radius'])
    axes=np.asarray(style['axis_world'],float)
    if shape=='leaf-quad':
        need(len(p)==1,'free leaf point required');a=axes[0]*dims['width']/2;b=axes[1]*dims['length']/2
        return dict(primitive='finite-quad',vertices_m=[(p[0]+s*a+t*b).tolist() for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))])
    need(shape=='tether-ribbon' and len(p)==2,'unsupported tether shape')
    direction=p[1]-p[0];norm=float(np.linalg.norm(direction))
    if norm<=EPS:return None
    direction/=norm;axis=axes[0]-direction*(axes[0]@direction);length=float(np.linalg.norm(axis))
    if length<=EPS:return None
    a=axis/length*dims['width']/2
    return dict(primitive='finite-quad',vertices_m=[(p[0]-a).tolist(),(p[0]+a).tolist(),(p[1]+a).tolist(),(p[1]-a).tolist()])

def bounds(shape,cam,size):
    """Conservative full primitive projective AABB: surround capsule/sphere
    by world AABB corners (not ellipse guess), finite quad vertices exact.
    Near-plane intersection stays HOLD; never extrapolate a clipped streak."""
    if shape['primitive']=='finite-quad':p=np.asarray(shape['vertices_m'],float)
    else:
        a=np.asarray(shape['centers_m'],float);r=shape['radius_m'];lo=a.min(0)-r;hi=a.max(0)+r
        p=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
    h=np.column_stack((p,np.ones(len(p))))@cam['M'].T
    depth=[float(h[:,2].min()),float(h[:,2].max())]
    if depth[1]<=CAM.NEAR:return dict(status='OUT_BEHIND_COMPLETE_BOUND',depth_m=depth,xy_bounds=None)
    if depth[0]<=CAM.NEAR:return dict(status='HOLD_NEAR_PLANE_INTERSECTION',depth_m=depth,xy_bounds=None)
    xy=h[:,:2]/h[:,2,None];lo=xy.min(0);hi=xy.max(0)
    off=hi[0]<0 or hi[1]<0 or lo[0]>=size[0] or lo[1]>=size[1]
    return dict(status='OUTSIDE_CONSERVATIVE_BOUND' if off else 'FINITE_CANDIDATE_OCCLUSION_HOLD',depth_m=depth,xy_bounds=[lo.tolist(),hi.tolist()])

def recipe(work,styles,cam,size):
    rows=[];used=set()
    def add(id,target,kind,points,vel,center,source,hold=None):
        st=styles.get(target);used.add(target)
        row=dict(id=id,target=target,kind=kind,source=source,center_occlusion=center)
        if hold or st is None:
            rows.append(dict(row,status=hold or 'HOLD_MISSING_EXPLICIT_STYLE',geometry=None));return
        geom=finite_shape(st,points,vel)
        if geom is None:rows.append(dict(row,status='HOLD_DEGENERATE_AUTHORED_AXIS_OR_VELOCITY',geometry=None));return
        rows.append(dict(row,status='FINITE_AUTHOR_CANDIDATE_ONLY',geometry=geom,projection=bounds(geom,cam,size),style_sha256=B.digest(st),rgba_u8=st['rgba_u8']))
    for r in work['orders']:
        if r['status']=='RIGID_NOT_EFFECT':rows.append(dict(id=r['id'],kind=r['kind'],status='RIGID_NOT_EFFECT',geometry=None));continue
        hold='HOLD_ABSENT_ATTACHMENT_ACTOR' if r['status']=='HOLD_ABSENT_ATTACHMENT_ACTOR' else None
        add(r['id'],r['id'],r['kind'],r['points_m'],r['velocities_mps'],r['projected_centers'],r['source'],hold)
    rain=work['precipitation']
    if rain:
        for p in rain['weighted_parcels']:
            add(p['id'],p['source_event'],'rain',[p['position_m']],[p['velocity_mps']],[p['projected_center']],dict(source_event=p['source_event'],born_i=p['born_i'],mass_kg=p['mass_kg'],weighted_parcel_not_drop_count=True))
    need(len(rows)<=MAX_ROWS and len({x['id'] for x in rows})==len(rows),'effect geometry duplicate or budget exceeded')
    return dict(format=RULES,shot=work['shot'],i=work['i'],rows=rows,source_work_sha256=B.digest(work),unused_style_targets=sorted(set(styles)-used),effect_layer_ids=work['effect_layer_ids'],source_findings=work['source_findings'],
        source_obligations=work['source_obligations'],production_eligible=False,raster_authorized=False,authority='FINITE_EFFECT_RASTER_RECIPE_METADATA_ONLY',holds=work['holds']+['full finite shape occlusion and material/alpha appearance unverified','author orientation/streak dimensions not native physical shape','weather weighted parcel not actual optical drop count','future owner media scope and independent native raster consumer absent'])

def derive(m,root,project,selected,guards):
    from gateset import Ctx
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);need(all(rec[i][1]['kind']=='code' for i in guards),'implementation guards only')
    need(len(selected)>=3 and [rec[i][1]['kind'] for i in selected[:2]]==[NW.KIND,STYLE],'exact effect work then signed style source and source evidence required')
    wid,sid=selected[:2];wa=rec[wid][1];sa=rec[sid][1];sources=selected[2:]
    need(wa.get('draft') is True and sa.get('draft') is True and sources==sorted(sources) and set(sources)<=set(live._upstream(wid)) and all(rec[i][1]['kind'] in ('panel','data','world-source-evidence','asset-pack') for i in sources),'foreign/later style evidence')
    need(PC.selected(sa)==[wid,*sources],'style missing exact selected work and source refs')
    work=RPV.jd(rec,wid);restore=NW.derive(live,root,project,PC.selected(wa),PC.guarded(wa),work['rate'],work['shot'],work['i'])
    need(PC.same(restore,work),'effect work differs from independent source replay')
    rain_material_source=None
    if work['precipitation'] is not None:
        ids=[i for i in PC.selected(wa) if rec[i][1]['kind']==NW.PR.TRACK];need(len(ids)==1,'missing exact precipitation source')
        from gateset import Ctx
        _,_,rain_raw,_=NW.PR.context(Ctx(root,project,rec[ids[0]][0],m=live,id=ids[0]),NW.PR.TRACK)
        rain_material_source=NW.PREC.WA.raw_json(rain_raw['spec'])['drop']['material_source']
    raw=RPV.jd(rec,sid);styles=style_shape(raw,PC.pin(wa),work,[PC.pin(rec[i][1]) for i in sources],rain_material_source=rain_material_source);verify_signatures(live,raw,wa)
    ci=work['native_camera']['id'];need(work['native_camera']==PC.pin(rec[ci][1]),'stale native camera');camera=RPV.jd(rec,ci);rows=[r for r in camera['samples'][work['shot']] if r['i']==work['i']];need(len(rows)==1,'missing native camera')
    size=[camera['width'],camera['height']];cam=CAM.read_projection(rows[0],*size)
    d=recipe(work,styles,cam,size);_,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'effect style/source changed')
    return dict(d,work=PC.pin(wa),style=PC.pin(sa),sources=[PC.pin(rec[i][1]) for i in sources],rate=work['rate'],frame=work['frame'],native_camera=work['native_camera'])

def future_raster(m,project,declared):
    """No actual raster consumer exists. Even a future signed mode must not
    read source pixels or invoke a renderer through this metadata module."""
    from studio import media_authority as MA
    MA.active('native-effect-raster');MA.require(m,project,'native-effect-raster',declared)
    PC.wait(False,'complete independent optical geometry/alpha/depth renderer proof unavailable')
