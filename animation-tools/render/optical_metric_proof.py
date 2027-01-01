"""Independent metric evidence. No depth is inferred from isolated RGBA.

For approved finite set surfaces, optical depth is a separate calibrated
camera-ray measurement, conditional on an actual anonymous ownership
observer. Actors need a separately approved *posed* physical surface
reference; neither authored skeleton capsules, generic 2D viewpoints nor
renderer depth passes qualify. Actual observer and reference enrollments
are intentionally empty. These gates never manufacture live evidence.
"""
from pathlib import Path
from types import MappingProxyType
import sys,tempfile
from finish import production_cels as PC,production_cel_worker as CW
from render import environment_recipe as ER,environment_visual as EV,native_occlusion_record as N,raster_provenance as RPV,proof_on_record as P,optical_metric_worker as M,optical_qualification as Q,optical_production as OP,optical_review as OR
from world import background_plan as B
from studio import observer as OB,media_authority as MA,signer as SG
RULES='optical-independent-metric-1';WORKER='render/optical_metric_proof.py'
REFERENCE='optical-actor-metric-surface-reference'
# Real code-owned external capability descriptors only. Fixture registry,
# caller-provided scripts, signed prose or model confidence cannot enroll.
CAPABILITIES=MappingProxyType({})
REFERENCE_CAPABILITIES=MappingProxyType({})
need=PC.need
MAX_PIXELS=2_100_000
MAX_VERTICES=4096
MAX_TRIANGLES=8192
UNITS=('anonymous-layer-ownership','visible-role','visible-completeness')
def ref(rec,i):return PC.pin(rec[i][1])
def exact_pin(p):
    need(isinstance(p,dict) and set(p)=={'id','kind','version','fp','sha256'} and isinstance(p['id'],str) and p['id'] and isinstance(p['kind'],str) and type(p['version']) is int and p['version']>0 and PC.hx(p['fp']) and PC.hx(p['sha256']),'exact immutable calibrated source pin')
def runs_mask(runs,w,h):
    need(0<w*h<=MAX_PIXELS,'bounded exact metric raster dimensions')
    return N.binary(runs,(h,w))
def parts_shape(parts,role,geometry,size):
    """Anonymous observed support only. Semantic IDs are not furnished to
    the observer; actual association is made here against independent scope."""
    need(isinstance(parts,list) and [x.get('id') for x in parts]==list(UNITS),'missing independent anonymous observation units')
    a,b,c=parts;PC.keys(a,'id runs','anonymous ownership');PC.keys(b,'id role','observed material role');PC.keys(c,'id verdict','independent appearance')
    need(b['role'] in ('background','prop','actor') and b['role']==role,'observed role disagrees with independently derived source role')
    need(c['verdict'] in ('COMPLETE','UNKNOWN','MISMATCH'),'invalid visual observation')
    need(c['verdict']!='MISMATCH','independent source appearance mismatch')
    PC.wait(c['verdict']=='COMPLETE','independent visible layer completeness unresolved')
    import numpy as np
    mask=runs_mask(a['runs'],*size)
    need(np.array_equal(mask,geometry),'anonymous observed ownership differs from independent source geometry')
    return mask

def record_shape(witness,method,binding,clock,size,role,geometry):
    if witness is None:raise PC.Hold('independent calibrated source observation missing')
    PC.keys(witness,'format method capability scope clock observer','metric witness')
    need(witness['format']==RULES and witness['method']==method and PC.same(witness['scope'],binding) and PC.same(witness['clock'],clock) and isinstance(witness['capability'],str),'foreign/stale metric witness scope or method')
    r=witness['observer'];need(isinstance(r,dict) and r.get('source')=='observer','independent observer output required')
    parts_shape(r.get('parts'),role,geometry,size)
    return r

def actual_observer(m,witness,method,binding,clock,size,role,geometry,picture,pin,mode):
    """Fixed isolated observer on anonymous source pixels. It sees no
    expected ownership/depth, scope, file name, actor or source IDs.
    Caller independently derived these and verifies exact actual raw answer.
    """
    MA.active(mode)
    r=record_shape(witness,method,binding,clock,size,role,geometry)
    cap=CAPABILITIES.get(witness['capability']);PC.wait(cap is not None,'actual calibrated metric visual observer not enrolled')
    PC.keys(cap,'name method role code tests_sha256','calibrated role observer enrollment')
    need({k:cap[k] for k in ('name','method','role','code')}==dict(name=r.get('receipt',{}).get('observer'),method=method,role=role,code=r.get('receipt',{}).get('code')),'foreign calibrated observer enrollment')
    name=cap['name'];en=OB.enrollment(name);PC.wait(en['origin']=='real','actual independent source visual observer unavailable')
    tested=en['entry']['tested'];need(cap['tests_sha256']==B.digest(tested),'observer calibration benchmark version changed')
    PC.wait({role+'-ownership',role+'-complete'}<={x['id'] for x in tested['controls']} and {'wrong-visible-role','ownership-offset','occluded-or-unobserved'}<={x['id'] for x in tested['faults']},'observer lacks calibrated role ownership/completeness fault coverage')
    b=P.safe_bytes(picture,P.MAX_PNG);need(P.sha(b)==pin['sha256'],'actual anonymous source picture changed')
    import cv2,numpy as np
    im=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
    need(im is not None and im.dtype==np.uint8 and im.ndim==3 and im.shape[:2]==(size[1],size[0]) and im.shape[2] in (3,4),'wrong exact reviewed source canvas')
    ok,why=OB.trusted(r,pin['sha256'],clock,binding,list(UNITS))
    if not ok:
        job=OB.begin(name)
        with tempfile.TemporaryDirectory(prefix='optical-metric-observer-') as tmp:
            folder=Path(tmp).resolve();need(cv2.imwrite(str(folder/'picture.png'),im),'neutral independent observer pixels unavailable')
            answer,pid=OR.observer_process([sys.executable,'-I',job['script'],*job['command'],'picture.png','observed.json'],folder,mode=mode)
            PC.keys(answer,'parts','raw independent optical source observation');parts=answer['parts'];parts_shape(parts,role,geometry,size)
            need(PC.same(parts,r['parts']),'current anonymous observer output differs from exact signed measurement')
        OB.finish(job,b,im.tobytes(),clock,binding,list(UNITS),parts,pid,0)
        ok,why=OB.trusted(r,pin['sha256'],clock,binding,list(UNITS))
    PC.wait(ok,'actual independent source visual observation unavailable: '+why)

def actor_reference_shape(d):
    """A calibrated *posed* surface is distinct from a skeleton/mesh guess.
    The reference is a complete closed triangulated part boundary from
    current independently acquired calibrated visible views. Hidden vertices
    without at least two actual observed calibrated views are not allowed.
    """
    PC.keys(d,'format request package raster cel plan clock layer camera vertices triangles views measurements capability owner reviewer','actor metric surface reference')
    need(d['format']==REFERENCE+'-1' and isinstance(d['layer'],str) and d['layer'] and isinstance(d['capability'],str),'invalid reference authority')
    for k in ('request','package','raster','cel','plan','camera'):exact_pin(d[k])
    need([d[k]['kind'] for k in ('request','package','raster','cel','plan','camera')]==['renderrequest',ER.KIND,'bloodshot-raster','production-cel','picture-plan','camera'],'wrong calibrated physical reference source roles')
    c=d['clock'];PC.keys(c,'shot frame i fps','reference clock')
    need(type(c['frame']) is int and c['frame']>=0 and type(c['fps']) is int and c['fps'] in (24,48,60) and type(c['i']) is int and c['i']>=0 and isinstance(c['shot'],str) and c['shot'],'wrong reference native moment')
    return d

def mesh(d):
    import numpy as np
    v=np.asarray(d['vertices'],float);t=d['triangles']
    need(v.ndim==2 and v.shape[1]==3 and 4<=len(v)<=MAX_VERTICES and np.isfinite(v).all(),'finite measured part vertices required')
    need(isinstance(t,list) and 4<=len(t)<=MAX_TRIANGLES and all(isinstance(f,list) and len(set(f))==len(f)==3 and all(type(i) is int and 0<=i<len(v) for i in f) for f in t),'wrong measured part triangle topology')
    need(len({tuple(sorted(f)) for f in t})==len(t) and {i for f in t for i in f}==set(range(len(v))),'duplicate or unreferenced measured vertex')
    edges={}
    for f in t:
        a,b,c=v[f];need(np.linalg.norm(np.cross(b-a,c-a))>1e-9,'degenerate measured physical surface')
        for x,y in zip(f,f[1:]+f[:1]):edges.setdefault(tuple(sorted((x,y))),[]).append((x,y))
    PC.wait(all(len(rows)==2 and rows[0]==rows[1][::-1] for rows in edges.values()),'open/non-manifold or inconsistent measured surface; hidden anatomy not inferred')
    return v,np.asarray(t,int)

def metric_camera(matrix):
    import numpy as np
    M=np.asarray(matrix,float)
    need(M.shape==(3,4) and np.isfinite(M).all() and abs(np.linalg.det(M[:,:3]))>1e-9 and abs(np.linalg.norm(M[2,:3])-1)<1e-8,'invalid normalized metric camera projection')
    z=M[2,:3];x=M[0,:3]-(M[0,:3]@z)*z;y=M[1,:3]-(M[1,:3]@z)*z
    need(np.linalg.norm(x)>1e-8 and np.linalg.norm(y)>1e-8 and abs((x@y)/(np.linalg.norm(x)*np.linalg.norm(y)))<1e-7,'unsupported skew or degenerate calibrated axes')
    return M

def calibration(d):
    """Independent per-vertex reprojection across two or more measured
    calibrated views. Merely supplying a triangle mesh is not evidence.
    Uses target-camera-independent original measured views, with meters
   /positive-depth pinhole projection and non-collinear baselines.
    """
    import numpy as np
    v,t=mesh(d);views=d['views'];need(isinstance(views,list) and 2<=len(views)<=16,'multiple calibrated independent measured pose viewpoints required')
    mats={};observed_views=set()
    for x in views:
        PC.keys(x,'id source matrix size','calibrated reference view');exact_pin(x['source'])
        need(x['id'] not in mats and x['source']['id'] not in observed_views,'reused reference viewpoint')
        # Source-view evidence must be actual independently calibrated,
        # not a renderer mask/depth pass nor an uncalibrated design picture.
        need(x['source']['kind']=='optical-calibrated-pose-view','unsupported or uncalibrated actor source view')
        Mx=metric_camera(x['matrix']);size=x['size'];need(isinstance(size,list) and len(size)==2 and all(type(z) is int and z>0 for z in size),'invalid calibrated reference matrix')
        eye=np.linalg.solve(Mx[:,:3],-Mx[:,3]);mats[x['id']]=(Mx,eye,size);observed_views.add(x['source']['id'])
    rows=d['measurements'];need(isinstance(rows,list) and len(rows)==len(v),'missing independently observed physical vertices')
    for j,x in enumerate(rows):
        PC.keys(x,'vertex samples','calibrated physical vertex measurements');need(type(x['vertex']) is int and x['vertex']==j,'foreign/reordered physical vertex')
        seen=set();directions=[]
        for a in x['samples']:
            PC.keys(a,'view xy','independent vertex view measurement');k=a['view'];need(k in mats and k not in seen,'foreign/duplicate calibrated vertex view');seen.add(k)
            Mc,eye,size=mats[k];u=np.asarray(a['xy'],float);need(u.shape==(2,) and np.isfinite(u).all() and np.all(u>=0) and np.all(u<np.asarray(size)),'invalid calibrated observed source landmark')
            p=Mc@np.r_[v[j],1];need(p[2]>1e-8 and np.linalg.norm(p[:2]/p[2]-u)<=.25,'calibrated physical vertex reprojection differs')
            direction=v[j]-eye;n=np.linalg.norm(direction);need(n>1e-8,'camera lies on measured vertex');directions.append(direction/n)
        PC.wait(len(directions)>=2 and any(np.linalg.norm(np.cross(a,b))>.05 for n,a in enumerate(directions) for b in directions[n+1:]),'hidden or near-collinear calibrated vertex evidence')
    return v,t

def ray_intervals(reference,Mx,size):
    """Measured closed surface intersections; no proxy fill. Return support
    and extreme metric optical depths of actual intersections, not root
    bone z. Every unresolved edge/tangent is withheld (NaN).
    """
    import numpy as np
    v,t=calibration(reference);w,h=size;need(0<w*h<=MAX_PIXELS and w*h*len(t)<=20_000_000,'bounded metric ray/triangle proof')
    Mx=metric_camera(Mx)
    eye=np.linalg.solve(Mx[:,:3],-Mx[:,3]);need(np.all((v@Mx[2,:3]+Mx[2,3])>1e-8),'measured part crosses native near plane')
    y,x=np.indices((h,w));D=np.linalg.solve(Mx[:,:3],np.stack((x.ravel()+.5,y.ravel()+.5,np.ones(w*h)),axis=0)).T
    lo=np.full(w*h,np.inf);hi=np.full(w*h,-np.inf);hits=np.zeros(w*h,int);edge=np.zeros(w*h,bool)
    for f in t:
        a,b,c=v[f];e1=b-a;e2=c-a;H=np.cross(D,e2);det=H@e1
        with np.errstate(divide='ignore',invalid='ignore'):
            inv=1/det;S=eye-a;u=(H@S)*inv;Q0=np.cross(S,e1);vv=(D@Q0)*inv;z=(e2@Q0)*inv
        inside=(np.abs(det)>1e-9)&(z>1e-8)&(u>=-1e-9)&(vv>=-1e-9)&(u+vv<=1+1e-9)&np.isfinite(z)
        edge |=inside&((u<=1e-9)|(vv<=1e-9)|(u+vv>=1-1e-9));hits[inside]+=1;lo[inside]=np.minimum(lo[inside],z[inside]);hi[inside]=np.maximum(hi[inside],z[inside])
    support=hits>0;unknown=support&(edge|(hits!=2)|(hi-lo<=1e-9));lo[~support|unknown]=np.nan;hi[~support|unknown]=np.nan
    return support.reshape(h,w),lo.reshape(h,w),hi.reshape(h,w),unknown.reshape(h,w)

def reference_facts(m,d,role):
    a=d['raster'];return SG.facts(action='review-independent-calibrated-pose-surface',project=m.project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='optical-reference-'+role,rule='OMP-REFERENCE',rule_version=RULES,entity=d['layer'],unit='physical-surface',units=[d['layer'],str(d['clock']['i'])],decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def current_reference(m,c,rec,refid,expected,clock,layer):
    a=rec[refid][1];need(a['kind']==REFERENCE and not a['draft'],'foreign or draft physical surface reference')
    d=actor_reference_shape(RPV.jd(rec,refid));need(all(PC.same(d[k],v) for k,v in expected.items()) and d['clock']==clock and d['layer']==layer,'foreign native actor/pose/reference scope')
    OP.signatures(m,d,reference_facts);calibration(d)
    from render import optical_calibrated_acquisition as CA
    need(d['capability']==CA.RULES,'foreign unqualified calibrated acquisition proof')
    # Actual current calibrated-view source gates and reference re-derivation
    # are mandatory. A role label or geometry-only detached data never proves
    # calibrated source acquisition.
    # Source views must be actual independent calibrated posed artifacts,
    # exact registered selected ancestry; not candidate renderer labels.
    views=[x['source'] for x in d['views']]
    need(all(p['id'] in rec and ref(rec,p['id'])==p and p['id'] in PC.selected(a) for p in views),'foreign/unregistered calibrated source view')
    PC.approved(c,m,[refid,*[p['id'] for p in views]])
    return d

def active():
    return MA.active(*M.MODES,Q.SOURCE,'supplied-background-frame-proof')

def env_observation(m,c,rec,v,g,e,receipt,size,clock):
    ri=v['raster']['id'];need(ref(rec,ri)==v['raster'],'foreign observed layer raster')
    PC.wait(not EV.missing_coverage(e).any() and not g['tie'].any(),'independent receiver has unknown hidden paint or ambiguous depth')
    scope=dict(request=v['request'],package=v['package'],raster=v['raster'],surface=v['surface'],projection_scope_sha256=B.digest(receipt),geometry_sha256=B.digest(v['geometry']))
    need(v['expected_scope']==scope['projection_scope_sha256'],'foreign independently calibrated camera rays')
    w=v['depth_observation'];PC.wait(w is not None,'independent environment ownership observation unavailable')
    need(v['observer']==w.get('observer'),'conflicting source observation records')
    # Depth is analytically established by independent finite calibrated
    # camera geometry, never guessed from the anonymous PNG. EV.measure
    # independently checked exact actual pixels + complete ownership + depths.
    role='background' if v['surface']==EV.BACKGROUND else 'prop'
    actual_observer(m,w,'finite-source-camera-rays',scope,clock,size,role,e['known'],rec[ri][0],v['raster'],active())

def actor_observation(m,c,rec,cd,dd,common,scope,actual,shape,camera,clock,*,coverage_only=False):
    import numpy as np
    witness=cd.get('independent_coverage_witness') if coverage_only else dd.get('metric_depth_witness')
    PC.wait(witness is not None,'independent calibrated posed actor surface/support unavailable')
    PC.keys(witness,'reference observation','actor metric witness');p=witness['reference'];exact_pin(p);ri=p['id']
    need(p['kind']==REFERENCE and ri in rec and ref(rec,ri)==p,'foreign current actor calibrated surface')
    # Reference must be explicitly selected by the corresponding metric
    # document. It never comes from renderer masks or guard-only ancestry.
    ref_source=dict(request=common['request'],raster=common['raster'],cel=common['cel'],package=common['package'],plan=common['plan'],camera=common['camera'])
    d=current_reference(m,c,rec,ri,ref_source,clock,common['layer'])
    support,near,far,unknown=ray_intervals(d,camera,[shape[1],shape[0]])
    PC.wait(not unknown.any(),'physical actor reference boundary/tangent ambiguity; no concealed ownership')
    reported=N.binary(cd['support_runs'],shape)
    need(np.array_equal(reported,support),'independently calibrated actor support differs')
    # Independent actual raster ownership (not alpha from candidate as
    # expected support): raw anonymous observer must agree with these
    # source-calibrated support pixels and actual visible opaque/alpha.
    rgba=actual;known=rgba[:,:,3]>0
    need(not np.any(known&~support),'actual actor paint outside independently calibrated physical support')
    PC.wait(np.array_equal(known,support),'measured opaque physical part has missing source paint; transparent/cropped material not independently supported')
    if not coverage_only:
        k=N.binary(dd['observed_alpha_known_runs'],shape);lo=N.depth(dd['near_runs'],shape);hi=N.depth(dd['far_runs'],shape)
        PC.wait(k.all(),'actor opaque/transparent ownership not independently resolved')
        target=known;need(np.array_equal(np.isfinite(lo),target) and np.array_equal(np.isfinite(hi),target) and np.allclose(lo[target],near[target],atol=1e-6,rtol=0) and np.allclose(hi[target],far[target],atol=1e-6,rtol=0),'actual actor metric intervals differ from independent calibrated rays')
        need(dd['observer']==witness['observation'].get('observer'),'conflicting actor independent observation')
    bind=dict(common,reference=p,scope_sha256=B.digest(scope),measurement_sha256=B.digest({k:v for k,v in (cd if coverage_only else dd).items() if k not in ('reviewer','independent_coverage_witness','observer','metric_depth_witness')}))
    actual_observer(m,witness['observation'],'calibrated-posed-surface-rays',bind,clock,[shape[1],shape[0]],'actor',known,rec[common['raster']['id']][0],common['raster'],active())

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='actual current independent visual/source and calibrated finite physical geometry; unknown never waived',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))

def checked(c,rule,call):
    try:
        result=call();return [finding(c,rule,'PASS',result if isinstance(result,str) else 'exact current independently approved source and calibrated observation proof')]
    except (PC.Hold,MA.Refused,RPV.Hold) as e:return [finding(c,rule,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,rule,'FAIL',str(e)[:300])]

def source_visual(c):
    def run():
        from render import native_environment_package as NEP
        native=[s for s in getattr(c,'project',{}).get('stages',[]) if s.get('run')==['{py}',NEP.WORKER,NEP.MODE] and not s.get('diagnostic') and any(o['id']==c.id for o in s.get('makes',[]))]
        if native:
            need(len(native)==1,'ambiguous native source producer');MA.active(NEP.MODE)
            need(NEP.source_scope(c.m,c,c.id),'native source producer lacks independently reviewed native source lineage')
        else:MA.active(ER.KIND)
        loaded=ER.load(c);m,rec,a,q,layout_at,rows,catalog,obs,back,digests,faces=loaded
        import numpy as np
        # Current independent source artwork only. Its signed per-surface
        # observation comes from approved input, never projected paint.
        for row in rows:
            j=row['asset']['id'];asset=rec[j][1]
            PC.approved(c,m,[j])
            if asset['kind']=='plate':
                geo,labels,_=obs[j];PC.wait(np.all(labels>=0) and not np.any(geo['tie']),'source plate has unobserved/ambiguous receiver material')
            else:
                # Actual source prop appearance is separately signed and
                # approved; complete visible chosen faces required.
                PC.wait(bool(row['surface_ids']),'no independently observed prop source faces')
        ER.fresh(c,m,rec)
    return checked(c,'OMP-SOURCE',run)

def declared(c):
    oo=[x for s in c.project['stages'] for x in s.get('makes',[]) if x['id']==c.id];need(len(oo)==1,'exact scoped metric declaration required');return oo[0]
def selected(c,mode):
    MA.active(mode);o=declared(c);M.declaration(mode,o);a=c.m.d['artifacts'][c.id]
    ids=PC.selected(a);gs=PC.guarded(a);m,ctx,rec=CW.selected_tree(c.m,c.root,c.project,ids,gs);Q.no_drafts(rec);M.roles(mode,[rec[i][1]['kind'] for i in ids]);PC.approved(ctx,m,[*ids,*gs])
    return m,ctx,rec,ids,gs,o
def output_bytes(c,m,cap):
    p=Path(c.file);need(p.resolve()==m.file(c.id).resolve() and not p.is_symlink(),'foreign actual registered metric output')
    b=P.safe_bytes(p,cap);need(P.sha(b)==m.d['artifacts'][c.id]['sha256'],'registered metric output bytes changed')
    return b

def raw_visual(c):
    def run():
        m,ctx,rec,ids,gs,o=selected(c,EV.RAW_KIND);qi=M.one(rec,ids,'renderrequest');pi=M.one(rec,ids,ER.KIND)
        g,layers,receipt,target=M.expected_environment(m,ctx,rec,qi,pi,o);need(o['logical'] in layers,'foreign finite environment layer')
        e=layers[o['logical']];M.require_complete_surface(e,g)
        b=output_bytes(c,m,P.MAX_PNG)
        import numpy as np
        im=RPV.decode_image(b,[e['known'].shape[1],e['known'].shape[0]],'raster')[:,:,[2,1,0,3]]
        need(np.array_equal(im,e['rgba']),'actual source projection rgba differs from approved source')
        CW.snapshot_same(m,ctx,rec,ids,gs)
    return checked(c,'OMP-RAW',run)
def environment_depth(c):
    def run():
        m,ctx,rec,ids,gs,o=selected(c,EV.OBS_KIND);qi=M.one(rec,ids,'renderrequest');pi=M.one(rec,ids,ER.KIND);ri=M.one(rec,ids,EV.RAW_KIND)
        g,layers,receipt,target=M.expected_environment(m,ctx,rec,qi,pi,o);q,F=Q.D.verified_request(m,ctx,rec,qi);d=P.json_bytes(output_bytes(c,m,P.MAX_JSON));M.check_scope(d,o)
        s=o['logical'];need(d['surface']==s and s in layers and d['raster']==ref(rec,ri) and d['package']==ref(rec,pi) and d['request']==ref(rec,qi),'wrong actual measurement scope')

        rows=M.frame_entries(q,F,o);n=next(iter(rows.values()))['entry']['n'];clock0=dict(shot=o['shot'],frame=n,i=o['frames'][0],fps=o['fps'])
        rgba=RPV.decode_image(RPV.stable(rec,ri,P.MAX_PNG),q['size'],'raster')[:,:,[2,1,0,3]]
        EV.measure(layers[s],g['ids'],rgba,d['geometry']);env_observation(m,ctx,rec,d,g,layers[s],receipt,q['size'],clock0)
        CW.snapshot_same(m,ctx,rec,ids,gs)
    return checked(c,'OMP-ENV',run)

def environment_aggregate(c):
    def run():
        MA.active(EV.KIND);results,holds=EV.inspect(c);PC.wait(not holds and bool(results),'independent environment coverage unresolved: '+'; '.join(holds)[:300])
    return checked(c,'OMP-ENV-ALL',run)
def actor_gate(c):
    def run():
        mode=c.m.d['artifacts'][c.id]['kind'];m,ctx,rec,ids,gs,o=selected(c,mode)
        qi=M.one(rec,ids,'renderrequest');ri=M.one(rec,ids,'bloodshot-raster');pi=M.one(rec,ids,ER.KIND);q,F=Q.D.verified_request(m,ctx,rec,qi)
        d=P.json_bytes(output_bytes(c,m,P.MAX_JSON))
        common,e=M.actor_scope(m,ctx,rec,ids,q,F,o);_,_,_,target=M.expected_environment(m,ctx,rec,qi,pi,o)
        common.update(package=ref(rec,pi),plan=ref(rec,q['inputs']['layerplan']['id']),camera=ref(rec,q['inputs']['camera']['id']))
        cd=d if mode==N.COVER else RPV.jd(rec,M.one(rec,ids,N.COVER));dd=None if mode==N.COVER else d
        from render import absent_actor_metric as AAM
        if AAM.absent_scope(e,F['movement']):
            # Actual current zero-RGBA cel witness, exact native absence and
            # independently measured literal empty raster. No absent surface
            # is reconstructed, no actor/prop/offscreen physical proof waived.
            refs=[j for j in ids if rec[j][1]['kind']==REFERENCE]
            if mode==N.DEPTH:
                refs += [j for j in PC.selected(rec[M.one(rec,ids,N.COVER)][1]) if rec[j][1]['kind']==REFERENCE]
            AAM.source(m,ctx,rec,common,e,F['movement'])
            AAM.measurement_scope(cd,dd,common,target,ref(rec,M.one(rec,ids,N.COVER)) if dd is not None else None)
            N.checked_review(m,cd,rec[ri][1])
            AAM.measurements(cd,dd,(q['size'][1],q['size'][0]),refs)
            import numpy as np
            actual=RPV.decode_image(RPV.stable(rec,ri,P.MAX_PNG),q['size'],'raster')
            need(not np.any(actual),'approved source-absent raster contains nonzero RGBA')
            CW.snapshot_same(m,ctx,rec,ids,gs)
            return 'exact source-absent native part and independently witnessed transparent cel/empty raster; no posed reference owed'
        witness=cd.get('independent_coverage_witness') if mode==N.COVER else dd.get('metric_depth_witness')
        PC.wait(witness is not None,'independent calibrated actor reference unavailable')
        need(witness['reference']['id'] in ids,'reference must be exact selected source')
        actual=RPV.decode_image(RPV.stable(rec,ri,P.MAX_PNG),q['size'],'raster')[:,:,[2,1,0,3]]
        camera=[x['matrix'] for x in F['camera']['samples'][o['shot']] if x['i']==o['frames'][0]];need(len(camera)==1,'exact native camera missing')
        clock0=dict(shot=o['shot'],frame=e['entry']['n'],i=o['frames'][0],fps=o['fps'])
        actor_observation(m,ctx,rec,cd,dd,common,target,actual,(q['size'][1],q['size'][0]),camera[0],clock0,coverage_only=mode==N.COVER)
        CW.snapshot_same(m,ctx,rec,ids,gs)
    return checked(c,'OMP-ACTOR',run)
def occlusion_gate(c):
    def run():
        MA.active(N.KIND);r,ls,holds,source=N.inputs(c)
        PC.wait(not holds and r['display_known'].all() and not r['geometry_unknown'] and not r['underlying_environment_unknown'].any() and not any(x.any() for x in r['underlying_unknown'].values()) and not any(x.any() for x in r['underlying_depth_overlap'].values()),'unknown/overlap/hidden world or actor metric coverage remains unresolved')
    return checked(c,'OMP-OCCLUSION',run)

def reference_gate(c):
    from render import optical_calibrated_acquisition as CA
    return CA.gate(c)

REGISTRY=[dict(id=r,family='render',department='quality',purpose='exact source or independently calibrated native metric observation',applies_to=['studio'],checker=WORKER+':'+f,inputs=[REFERENCE,N.COVER,N.DEPTH,EV.KIND,EV.OBS_KIND],unit='item',tolerance='approved source pixels, exact native scope, independent current observation and finite camera geometry',tolerance_source='registered source and actual calibrated independent observation',severity='blocking',controls=[],note='Pure finite numerical two-shape control is not an actual independently enrolled observer/source acquisition; no live positive coverage',faults=['optical_metric_proof:test_bad_calibration','optical_metric_proof:test_missing_observer','optical_review_identity:test_optical_physical_and_pose_roles']+(['absent_actor_metric:test_two_absent_native_sources_and_actual_metric_gate_frontier'] if r=='OMP-ACTOR' else [])) for r,f in [('OMP-SOURCE','source_visual'),('OMP-RAW','raw_visual'),('OMP-ENV','environment_depth'),('OMP-ENV-ALL','environment_aggregate'),('OMP-ACTOR','actor_gate'),('OMP-OCCLUSION','occlusion_gate')]]
