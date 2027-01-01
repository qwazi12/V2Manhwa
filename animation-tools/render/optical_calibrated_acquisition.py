"""Scoped calibrated posed source acquisition (not monocular reconstruction).

A job is only a proposed camera and independently approved source controls.
The delivered view must be a newly supplied current posed source picture
(not a final renderer depth/mask or a rig proxy). A blind enrolled observer
sees anonymous pixels; the independent reviewer maps its measured
landmarks/facets to world control and across-view physical identities.
The reference compiler triangulates only observed correspondences and
requires independently observed complete planar faces, including interior
fiducials. Missing/hidden/smooth/unmeasured material stays HOLD.
"""
from pathlib import Path
from types import MappingProxyType
import sys,tempfile
from finish import production_cels as PC,production_cel_worker as CW,cel_visual_review as CVR
from render import optical_metric_proof as MP,optical_metric_worker as M,environment_recipe as ER,optical_production as OP,optical_qualification as Q,optical_review as OR,native_raster_worker as W,raster_provenance as RPV,proof_on_record as P
from world import background_plan as B
from motion import worker as MW
from studio import media_authority as MA,observer as OB,signer as SG
WORKER='render/optical_calibrated_acquisition.py';RULES='optical-calibrated-acquisition-1'
JOB='optical-calibrated-view-job';VIEW='optical-calibrated-pose-view';REF=MP.REFERENCE
CAMERA_REQUEST='optical-calibrated-camera-request'
VIEW_REQUEST='optical-calibrated-view-request'
REF_REQUEST='optical-calibrated-reference-request'
CAMERA_INTENT='optical-calibrated-camera-intent';DELIVERY='optical-calibrated-view-delivery';VIEW_INTENT='optical-calibrated-view-intent';REF_INTENT='optical-calibrated-reference-intent'
MODES=(JOB,VIEW,REF);GIVEN=(CAMERA_INTENT,DELIVERY,VIEW_INTENT,REF_INTENT)
CAPABILITIES=MappingProxyType({});AUTH='INDEPENDENT_CALIBRATED_MULTIVIEW_SOURCE_ONLY'
BASE=['renderrequest',ER.KIND,'bloodshot-raster','production-cel','picture-plan','camera']
need=PC.need
MAX_MARKS=8192

def declaration(mode,o):
    need(mode in MODES and o.get('kind')==mode and PC.AD.ident(o.get('id')),'exact calibrated source declaration')
    fields='id kind path fps shot frames logical'+(' view' if mode in (JOB,VIEW) else '')
    PC.keys(o,fields,'calibrated posed scope')
    f=o['frames'];need(type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(f,list) and len(f)==2 and type(f[0]) is int and f[0]>=0 and f[0]==f[1] and isinstance(o['shot'],str) and o['shot'] and isinstance(o['logical'],str) and o['logical'],'exact calibrated source native part/tick')
    if mode in (JOB,VIEW):need(PC.AD.ident(o['view']),'exact calibrated viewpoint ID')
    need(o['path']==f'optical-calibration/{o["id"]}'+('.png' if mode==VIEW else '.json'),'exact calibrated source output path')
    return o

def roles(mode,kinds):
    if mode==JOB:need(kinds[:6]==BASE and kinds[6:] in ([k,'background-layout',j] for k in ('asset-pack','approved-multiview-asset-pack') for j in (CAMERA_INTENT,CAMERA_REQUEST)),'exact current native actor pack and world controls required')
    elif mode==VIEW:need(kinds in ([JOB,DELIVERY,VIEW_INTENT],[JOB,DELIVERY,VIEW_REQUEST]),'exact approved calibrated job/delivery/observed pose intent')
    elif mode==REF:need(kinds[:6]==BASE and 2<=len(kinds[6:-1])<=16 and all(k==VIEW for k in kinds[6:-1]) and kinds[-1] in (REF_INTENT,REF_REQUEST),'exact current native part and 2–16 calibrated independent source views')
    else:raise ValueError('unsupported calibrated source mode')

def clock(o,n):return dict(shot=o['shot'],frame=n,i=o['frames'][0],fps=o['fps'])
def ref(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return RPV.jd(rec,i)
def one(rec,ids,k):return M.one(rec,ids,k)
def scope_match(a,b):return all(a[k]==b[k] for k in ('fps','shot','frames','logical'))
def signatures(m,d,role):
    a=d['inputs'][0];return SG.facts(action='independent-calibrated-posed-source',project=m.project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='calibrated-source-'+role,rule='OCA-INTENT',rule_version=RULES,entity=d['output']['id'],unit='native-calibrated-view',units=[d['output']['id']],decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))
def intent_shape(d,kind,o,pins):
    PC.keys(d,'format output inputs payload owner reviewer','calibrated source intent')
    need(d['format']==kind+'-1' and d['output']==o and PC.same(d['inputs'],pins) and isinstance(d['payload'],dict),'foreign current calibrated source intent')
    for p in pins:MP.exact_pin(p)
    return d['payload']

def world_controls(L,shot,i):
    loc=L.shotloc[shot]['location'];g=L.geometry(loc,i);items={}
    for k,s in sorted(g.items()):
        # Explicit approved stationary finite environment material controls,
        # not skeleton joints, prop proxy, renderer pixels or invented target.
        if s['role']!='set-static':continue
        for j,p in enumerate(s['world']):items[f'{k}:{j}']=[float(x) for x in p]
    return items

def propose_camera(payload,available):
    import numpy as np
    PC.keys(payload,'camera size controls','requested independently calibratable source view')
    Mx=MP.metric_camera(payload['camera']);size=payload['size'];need(isinstance(size,list) and len(size)==2 and all(type(z) is int and 0<z<=3840 for z in size) and size[0]*size[1]<=MP.MAX_PIXELS,'bounded calibration image canvas')
    ids=payload['controls'];need(isinstance(ids,list) and 6<=len(ids)<=64 and len(set(ids))==len(ids) and set(ids)<=set(available),'at least six distinct approved world control landmarks')
    points=np.asarray([available[k] for k in ids],float);need(len(np.unique(points,axis=0))==len(points),'duplicated physical world control point');PC.wait(np.linalg.matrix_rank(points-points.mean(axis=0),tol=1e-8)==3,'coplanar/degenerate source controls cannot establish metric calibration')
    u=np.c_[points,np.ones(len(points))]@Mx.T;need(np.all(u[:,2]>1e-8),'proposed calibration controls behind camera')
    xy=u[:,:2]/u[:,2,None];PC.wait(np.all(xy>=0) and np.all(xy<np.asarray(size)),'required calibration control off view')
    return dict(matrix=payload['camera'],size=size,controls={k:available[k] for k in ids})

def base_scope(m,c,rec,ids,o):
    qi,pi,ri,ci,li,ca=ids[:6];q,F=Q.D.verified_request(m,c,rec,qi);common,e=M.actor_scope(m,c,rec,ids,q,F,o)
    need(common['cel']==ref(rec,ci) and q['inputs']['layerplan']['id']==li and q['inputs']['camera']['id']==ca,'foreign native part/camera or actual returned cel')
    PC.wait(e['part'] is not None and e['part'].get('state') not in ('absent','out'),'no source posed actor part at this native tick')
    ra=rec[ri][1];ret=one(rec,PC.selected(ra),PC.RETURN_KIND);jid=one(rec,PC.selected(rec[ret][1]),PC.JOB_KIND);job=CVR.job_for(rec[ci][1],PC.numeric_view(read(rec,jid)))
    need(job['layer']==o['logical'] and job['actor']==e['layer']['actor'],'foreign source part drawing/identity')
    _,_,_,target=M.expected_environment(m,c,rec,qi,pi,o)
    cl=clock(o,e['entry']['n']);refs={k:ref(rec,x) for k,x in zip(('request','package','raster','cel','plan','camera'),ids[:6])}
    return refs,cl,job,target,q,F

def job_doc(m,c,rec,ids,o):
    pack,layout,intent=ids[6:];pi=ids[1]
    from render import native_environment_package as NEP
    if NEP.source_scope(m,c,pi):
        from render import optical_calibrated_camera_request as CR
        need(rec[intent][1]['kind']==CAMERA_REQUEST,'native calibrated camera requires exact current derived request')
        p=CR.response(m,c,rec,ids,o)
    else:
        need(rec[intent][1]['kind']==CAMERA_INTENT,'legacy calibrated camera requires legacy independently supplied camera intent')
        d=read(rec,intent);p=intent_shape(d,CAMERA_INTENT,o,[ref(rec,i) for i in ids[:-1]]);OP.signatures(m,d,signatures)
    # Actual source art replay remains required, and is reached only after
    # exact current intended pose/camera/source role and signed response.
    base,cl,j,target,q,F=base_scope(m,c,rec,ids,o)
    need(j['design']==ref(rec,pack),'foreign approved source actor design pack')
    need(layout in PC.selected(rec[pi][1]),'foreign independent environment layout')
    from gateset import Ctx
    loaded=ER.load(Ctx(c.root,c.project,rec[pi][0],m=m,id=pi));L=loaded[4](str(o['fps']))
    camera=propose_camera(p,world_controls(L,o['shot'],o['frames'][0]))
    return dict(format=JOB+'-1',base=base,clock=cl,layer=o['logical'],view=o['view'],source_pose_sha256=B.digest(j),actor=j['actor'],side=j['side'],part=j['part'],design=j['design'],material=j['material'],part_art=j['part_art'],source_views_sha256=j['source_views_sha256'],receiver_scope_sha256=B.digest(target),layout=ref(rec,layout),proposed=camera,authority='PROPOSED_VIEW_NOT_ACQUIRED')

def raw_observation(parts,size):
    """Anonymous independently observed point/facet identifiers; expected
    world/actor IDs, camera, material and topology are never passed in."""
    need(isinstance(parts,list) and 0<len(parts)<=MAX_MARKS,'bounded anonymous calibrated observation roster')
    result={}
    for x in parts:
        k=x.get('id');need(isinstance(k,str) and k and k not in result,'duplicate/invalid anonymous mark')
        if x.get('kind')=='point':
            PC.keys(x,'id kind xy','anonymous observed point');p=x['xy']
            need(isinstance(p,list) and len(p)==2 and all(type(z) in (float,int) and 0<=z<size[i] for i,z in enumerate(p)),'invalid observed calibrated landmark')
        else:
            PC.keys(x,'id kind corners interior visibility','anonymous observed planar facet')
            need(x['kind']=='planar-facet' and isinstance(x['corners'],list) and len(set(x['corners']))==len(x['corners'])==3 and x['interior'] not in x['corners'] and x['visibility'] in ('fully-visible','unknown','occluded'),'invalid independently observed planar facet')
        result[k]=x
    for x in result.values():
        if x['kind']=='planar-facet':need(all(result.get(p,{}).get('kind')=='point' for p in x['corners']+[x['interior']]),'facet has missing actual observed landmarks')
    return result

def view_report(job,payload):
    import numpy as np
    PC.keys(payload,'raw_observation capability control_map physical_map facet_map other_facets visual_review source_origin','independent calibrated observed view')
    need(payload['source_origin']=='INDEPENDENT_OBSERVED_POSED_REFERENCE_NOT_RENDERER_OR_PROXY','source view origin not independently established')
    proposed=job['proposed'];parts=payload['raw_observation'].get('parts') if isinstance(payload['raw_observation'],dict) else None;obs=raw_observation(parts,proposed['size'])
    review=payload['visual_review'];need(isinstance(review,dict) and set(review)=={'same_held_pose','exact_actor_part_identity','same_design_material','actual_calibrated_view','distinct_independent_source'} and all(x in ('OBSERVED_MATCH','UNKNOWN','MISMATCH') for x in review.values()),'missing independent current pose/material/calibration review')
    need('MISMATCH' not in review.values(),'independent view identity/pose/source mismatch');PC.wait('UNKNOWN' not in review.values(),'independent view identity/material/pose unresolved')
    cm=payload['control_map'];pm=payload['physical_map'];fm=payload['facet_map'];other=payload['other_facets']
    need(isinstance(cm,dict) and set(cm)==set(proposed['controls']) and isinstance(pm,dict) and pm and isinstance(fm,dict) and fm,'missing exact world/physical/facet correspondence')
    ids=list(cm.values())+list(pm.values())+list(fm.values());need(len(ids)==len(set(ids)) and set(ids)<=set(obs),'foreign/reused anonymous source observation')
    need(isinstance(other,dict) and not(set(other)&set(fm.values())) and set(other)|set(fm.values())=={k for k,x in obs.items() if x['kind']=='planar-facet'} and all(v in ('out-of-target-context','unknown') for v in other.values()),'missing or foreign raw calibrated facet disposition')
    PC.wait('unknown' not in other.values(),'unresolved actual source facet ownership cannot be ignored')
    Mx=MP.metric_camera(proposed['matrix']);world=[];xy=[]
    for k,j in sorted(cm.items()):
        x=obs[j];need(x['kind']=='point','world control does not identify observed point')
        p=np.r_[proposed['controls'][k],1];u=Mx@p
        need(u[2]>0 and np.linalg.norm(u[:2]/u[2]-x['xy'])<=.25,'observed world-control reprojection contradicts metric camera')
        world.append(p);xy.append(x['xy'])
    # Independently solve projective camera from measured 3D/2D controls,
    # compare reprojection and exact normalized proposed matrix.
    A=[]
    for p,(u,v) in zip(world,xy):A.extend([np.r_[p,np.zeros(4),-u*p],np.r_[np.zeros(4),p,-v*p]])
    _,s,V=np.linalg.svd(np.asarray(A),full_matrices=True);PC.wait(len(s)>=11 and s[-2]>1e-8,'degenerate independent camera control equations')
    measured=V[-1].reshape(3,4);measured/=np.linalg.norm(measured[2,:3])
    if np.sum(measured*Mx)<0:measured=-measured
    # Camera coefficients may change from noisy subpixel landmark data; a
    # physically calibrated view is accepted only within bounded residual.
    PC.wait(np.linalg.norm(measured-Mx)/max(1.,np.linalg.norm(Mx))<=.005,'independently solved calibration differs from proposed metric view')
    physical={}
    for k,j in pm.items():need(isinstance(k,str) and k and obs[j]['kind']=='point','invalid physical observed landmark mapping');physical[k]=obs[j]['xy']
    facets={}
    inv={v:k for k,v in pm.items()}
    for k,j in fm.items():
        x=obs[j];need(x['kind']=='planar-facet' and all(v in inv for v in x['corners']+[x['interior']]),'facet missing exact measured physical landmarks')
        PC.wait(x['visibility']=='fully-visible','unobserved/occluded planar material face')
        facets[k]=dict(corners=[inv[v] for v in x['corners']],interior=inv[x['interior']])
    need({x for f in facets.values() for x in f['corners']+[f['interior']]}==set(physical),'unobserved/hidden physical point outside independently complete visible facet')
    return dict(physical=physical,facets=facets,context_facets=other,control_pixels={k:obs[v]['xy'] for k,v in cm.items()})

def observe_view(m,job,payload,delivery,bytes_,path):
    MA.active(VIEW);report=view_report(job,payload);record=payload['raw_observation'];cap=CAPABILITIES.get(payload['capability'])
    PC.wait(cap is not None,'actual independent calibrated pose/facet observer not enrolled')
    PC.keys(cap,'name code version tests_sha256 protocol','actual calibrated observer enrollment')
    need(cap['protocol']=='anonymous-calibrated-point-facet-1','foreign calibrated observation capability protocol')
    name=cap['name'];en=OB.enrollment(name);PC.wait(en['origin']=='real','calibrated pose-view observer is not real')
    need(cap['code']==en['entry']['code'] and cap['version']==str(en['entry']['version']) and cap['tests_sha256']==B.digest(en['entry']['tested']),'calibrated observer capability code/test revision changed')
    need(record.get('source')=='observer' and record.get('receipt',{}).get('observer')==name,'foreign independent raw calibrated observer')
    tests=en['entry']['tested'];PC.wait({'calibrated-world-markers','posed-material-facets'}<={x['id'] for x in tests['controls']} and {'wrong-camera','wrong-held-pose','occluded-facet','landmark-swap','renderer-proxy'}<={x['id'] for x in tests['faults']},'calibrated pose observer benchmark incomplete')
    units=[x['id'] for x in record['parts']];binding=dict(delivery=delivery,job_sha256=B.digest(job),observed_scope_sha256=B.digest(report));cl=job['clock']
    import cv2,numpy as np
    im=cv2.imdecode(np.frombuffer(bytes_,np.uint8),cv2.IMREAD_UNCHANGED);w,h=job['proposed']['size'];need(im is not None and im.dtype==np.uint8 and im.shape[:2]==(h,w) and im.ndim==3 and im.shape[2] in (3,4),'actual delivered view canvas differs')
    ok,why=OB.trusted(record,delivery['sha256'],cl,binding,units)
    if not ok:
        obs=OB.begin(name)
        with tempfile.TemporaryDirectory(prefix='calibrated-source-view-') as tmp:
            folder=Path(tmp).resolve();need(cv2.imwrite(str(folder/'picture.png'),im),'neutral calibrated source image write failed')
            answer,pid=OR.observer_process([sys.executable,'-I',obs['script'],*obs['command'],'picture.png','observed.json'],folder,mode=VIEW)
            PC.keys(answer,'parts','anonymous observed calibrated source answer');raw_observation(answer['parts'],[w,h])
            need(PC.same(answer['parts'],record['parts']),'actual independent calibrated view observations changed')
        OB.finish(obs,bytes_,im.tobytes(),cl,binding,units,answer['parts'],pid,0);ok,why=OB.trusted(record,delivery['sha256'],cl,binding,units)
    PC.wait(ok,'actual independent calibrated source view unavailable: '+why)
    return report

def view_payload(m,c,rec,ids,o):
    ji,di,ii=ids;job=read(rec,ji);need(job['format']==JOB+'-1' and job['authority']=='PROPOSED_VIEW_NOT_ACQUIRED' and job['view']==o['view'] and job['layer']==o['logical'] and job['clock']['shot']==o['shot'] and job['clock']['i']==o['frames'][0] and job['clock']['fps']==o['fps'],'foreign exact native posed viewpoint')
    from render import native_environment_package as NEP
    pi=job['base']['package']['id'];need(pi in rec and ref(rec,pi)==job['base']['package'],'foreign exact calibrated view package')
    if NEP.source_scope(m,c,pi):
        from render import optical_calibrated_view_request as VR
        need(rec[ii][1]['kind']==VIEW_REQUEST,'native calibrated view requires exact current derived view request')
        payload=VR.response(m,c,rec,ids,o)
    else:
        need(rec[ii][1]['kind']==VIEW_INTENT,'legacy calibrated view requires separate supplied view intent')
        p=read(rec,ii);payload=intent_shape(p,VIEW_INTENT,o,[ref(rec,ji),ref(rec,di)]);OP.signatures(m,p,signatures)
    return job,payload

def view_source(m,c,rec,ids,o):
    ji,di,ii=ids;job,payload=view_payload(m,c,rec,ids,o)
    PC.wait(payload['visual_review'].get('distinct_independent_source')=='OBSERVED_MATCH','source picture must be independent newly observed pose view')
    PC.wait(payload['capability'] in CAPABILITIES,'actual independent calibrated pose/facet observer not enrolled')
    raw=P.safe_bytes(rec[di][0],P.MAX_PNG);source_sha=P.sha(raw);need(source_sha==rec[di][1]['sha256'],'actual delivered calibrated source changed')
    need(not any(a['sha256']==source_sha and a['kind'] in ('bloodshot-raster','production-cel','design-view-materialized','native-preview-rgba','native-preview-depth-map','native-preview-label-map','environment-layer-rgba') for i,(_,a) in rec.items() if i!=di),'calibrated source is copied renderer/cel/proxy or old source-view bytes')
    # Exact approved actor source re-encoding is not new source evidence.
    import cv2,numpy as np
    candidate=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);need(candidate is not None,'invalid calibrated source image')
    for k in ('raster','cel'):
        p0=job['base'][k];sid=p0['id'];need(sid in rec and ref(rec,sid)==p0,'foreign actor base image')
        old=cv2.imdecode(np.frombuffer(RPV.stable(rec,sid,P.MAX_PNG),np.uint8),cv2.IMREAD_UNCHANGED)
        need(old is not None,'missing exact current approved actor source image')
        if old.shape==candidate.shape:need(not np.array_equal(old,candidate),'calibrated source duplicate of exact actor source pixels')
    report=observe_view(m,job,payload,ref(rec,di),raw,rec[di][0])
    return raw,job,report

def triangulate(reports,views,ids):
    """Unique current landmark correspondence from actual observed views,
    evaluated by independent multi-camera projective least-squares."""
    import numpy as np
    points={}
    for k in ids:
        eq=[];sample=[];dirs=[]
        for vid in sorted(reports):
            p=reports[vid]['physical'].get(k)
            if p is None:continue
            C=MP.metric_camera(views[vid]['matrix']);u,v=p
            eq += [u*C[2]-C[0],v*C[2]-C[1]];sample.append(dict(view=vid,xy=p))
        PC.wait(len(sample)>=2,'hidden or unmeasured physical landmark '+k)
        A=np.asarray(eq);_,s,V=np.linalg.svd(A,full_matrices=True);PC.wait(len(s)>=3 and s[2]>1e-8 and abs(V[-1,3])>1e-8,'degenerate calibrated landmark triangulation')
        P0=V[-1,:3]/V[-1,3];need(np.isfinite(P0).all(),'nonfinite independently measured vertex')
        for row in sample:
            C=MP.metric_camera(views[row['view']]['matrix']);z=C@np.r_[P0,1];need(z[2]>1e-8 and np.linalg.norm(z[:2]/z[2]-row['xy'])<=.25,'independently measured view landmarks inconsistent')
            eye=np.linalg.solve(C[:,:3],-C[:,3]);d=P0-eye;dirs.append(d/np.linalg.norm(d))
        PC.wait(any(np.linalg.norm(np.cross(a,b))>.05 for n,a in enumerate(dirs) for b in dirs[n+1:]),'near-collinear source view rays')
        points[k]=(P0,sample)
    return points

def area(poly):
    import numpy as np
    p=np.asarray(poly,float)
    return (np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))*.5) if len(p)>2 else 0.
def clip_polygon(subject,clip):
    """Convex image-space overlap; exact shared edges have zero area."""
    import numpy as np
    ans=[np.asarray(x,float) for x in subject];p=np.asarray(clip,float)
    if area(p)<0:p=p[::-1]
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        old=ans;ans=[]
        if not old:break
        d=b-a
        def side(x):return d[0]*(x[1]-a[1])-d[1]*(x[0]-a[0])
        for x,y in zip(old,old[1:]+old[:1]):
            u,v=side(x),side(y)
            if (u>=0)!=(v>=0):ans.append(x+(y-x)*u/(u-v))
            if v>=0:ans.append(y)
    return ans

def visible_facet(v,t,idx,C,size):
    """Conservative whole continuous triangle visibility against measured
    actor surface; no centroid-only visibility claim."""
    import numpy as np
    C=MP.metric_camera(C);eye=np.linalg.solve(C[:,:3],-C[:,3]);z=np.c_[v,np.ones(len(v))]@C.T
    PC.wait(np.all(z[:,2]>1e-8),'calibrated actor surface crosses source near plane')
    uv=z[:,:2]/z[:,2,None];a,b,c=v[t[idx]];n=np.cross(b-a,c-a)
    PC.wait(n@(eye-a)>1e-9,'independently claimed facet faces away from calibrated view')
    target=uv[t[idx]];PC.wait(abs(area(target))>1e-5 and np.all(target>=0) and np.all(target<np.asarray(size)),'calibrated facet clipped or degenerate')
    D=np.linalg.inv(C[:,:3])
    for j,f in enumerate(t):
        if j==idx:continue
        poly=clip_polygon(target,uv[f])
        if abs(area(poly))<=1e-8:continue
        Q=np.asarray(poly);other=v[f];nn=np.cross(other[1]-other[0],other[2]-other[0]);r=np.c_[Q,np.ones(len(Q))]@D.T
        with np.errstate(divide='ignore',invalid='ignore'):
            x=(n@(a-eye))/(r@n);y=(nn@(other[0]-eye))/(r@nn)
        PC.wait(np.isfinite(x).all() and np.isfinite(y).all() and np.all(y>=x-1e-7),'other measured face occludes claimed complete visible facet')
        # Shared edge depth ties are tolerated only on overlap polygon
        # boundary; a coincident covering face must not receive credit.
        center=np.mean(Q,axis=0);d=D@np.r_[center,1]
        PC.wait((nn@(other[0]-eye))/(d@nn)>(n@(a-eye))/(d@n)+1e-7,'ambiguous/coincident complete calibrated face visibility')
    return True

def verify_no_crossing(v,t):
    """Closed topology alone doesn't rule out interpenetrating sheets.
    Check all AABB-overlapping faces with exact shared seam exemption and
    bounded pair budget; no inferred invisible surface contact allowed."""
    import numpy as np
    PC.wait(len(t)*len(t)<=4_000_000,'calibrated physical surface intersection budget; split independently observed parts')
    need(len(np.unique(v,axis=0))==len(v),'duplicate physical vertex coordinates')
    tri=v[t];lo=tri.min(axis=1);hi=tri.max(axis=1);eps=1e-8
    def intersection(x,y,a,b,c):
        d=y-x;e1=b-a;e2=c-a;H=np.cross(d,e2);det=e1@H
        if abs(det)<=eps:return None
        S=x-a;u=(S@H)/det;Q=np.cross(S,e1);vv=(d@Q)/det;z=(e2@Q)/det
        if -eps<=u and -eps<=vv and u+vv<=1+eps and -eps<=z<=1+eps:return x+z*d
        return None
    for i,f in enumerate(t):
        for j in np.flatnonzero(np.all((lo<=hi[i]+eps)&(hi>=lo[i]-eps),axis=1)):
            if j<=i:continue
            g=t[j];shared=set(f)&set(g);a,b,c=v[f];p,q,r=v[g];n=np.cross(b-a,c-a);nn=np.cross(q-p,r-p)
            cop=np.linalg.norm(np.cross(n,nn))<=eps*np.linalg.norm(n)*np.linalg.norm(nn) and max(abs((p-a)@n),abs((q-a)@n),abs((r-a)@n))<=eps*np.linalg.norm(n)
            if cop:
                axis=int(np.argmax(np.abs(n)));x=np.delete(v[f],axis,axis=1);y=np.delete(v[g],axis,axis=1)
                PC.wait(abs(area(clip_polygon(x,y)))<=eps,'overlapping coplanar measured material faces')
                seam=np.delete(v[list(shared)],axis,axis=1)
                def allowed(pt):
                    if len(seam)==1:return np.linalg.norm(pt-seam[0])<=eps
                    if len(seam)==2:
                        d=seam[1]-seam[0];u=np.dot(pt-seam[0],d)/np.dot(d,d)
                        return -eps<=u<=1+eps and np.linalg.norm(pt-seam[0]-u*d)<=eps
                    return False
                def cross(a,b):return a[0]*b[1]-a[1]*b[0]
                for a,b in zip(x,np.roll(x,-1,axis=0)):
                    for c,d in zip(y,np.roll(y,-1,axis=0)):
                        u=b-a;w=d-c;det=cross(u,w);hits=[]
                        if abs(det)>eps:
                            t0=cross(c-a,w)/det;t1=cross(c-a,u)/det
                            if -eps<=t0<=1+eps and -eps<=t1<=1+eps:hits.append(a+t0*u)
                        else:
                            for q0,h0,h1 in ((a,c,d),(b,c,d),(c,a,b),(d,a,b)):
                                d0=h1-h0;k0=np.dot(q0-h0,d0)/np.dot(d0,d0)
                                if -eps<=k0<=1+eps and np.linalg.norm(q0-h0-k0*d0)<=eps:hits.append(q0)
                        PC.wait(all(allowed(pt) for pt in hits),'non-seam coplanar physical contact unresolved')
                continue
            for e,s in ((v[f],v[g]),(v[g],v[f])):
                for x,y in zip(e,np.roll(e,-1,axis=0)):
                    pt=intersection(x,y,*s)
                    if pt is None:continue
                    if len(shared)==1 and np.linalg.norm(pt-v[next(iter(shared))])<=eps:continue
                    if len(shared)==2:
                        q0,q1=v[list(shared)];d=q1-q0;u=np.dot(pt-q0,d)/np.dot(d,d)
                        if -eps<=u<=1+eps and np.linalg.norm(pt-(q0+u*d))<=eps:continue
                    raise PC.Hold('independently measured surface has non-seam physical triangle intersection')

def assemble_surface(views,reports,topology):
    import numpy as np
    PC.keys(topology,'vertices faces','independently reviewed observed surface topology')
    ids=topology['vertices'];faces=topology['faces'];need(isinstance(ids,list) and ids==sorted(set(ids)) and 4<=len(ids)<=MP.MAX_VERTICES and isinstance(faces,list) and 4<=len(faces)<=MP.MAX_TRIANGLES,'bounded exact observed vertex/face roster')
    face_ids=set();interiors=set();all_marked=set()
    for face in faces:
        PC.keys(face,'id corners interior views','independently observed complete face')
        c=face['corners'];vs=face['views'];k=face['id'];p=face['interior']
        need(isinstance(k,str) and k and k not in face_ids and isinstance(c,list) and len(c)==len(set(c))==3 and set(c)<=set(ids) and isinstance(p,str) and p and p not in ids and p not in interiors and isinstance(vs,list) and 2<=len(vs)==len(set(vs)) and set(vs)<=set(views),'foreign/duplicate/unobserved calibrated face')
        face_ids.add(k);interiors.add(p)
        for vid in vs:
            f=reports[vid]['facets'].get(k)
            PC.wait(f is not None,'face not independently observed in calibrated source view')
            need(set(f['corners'])==set(c) and f['interior']==p and set(c+[p])<=set(reports[vid]['physical']),'face witness correspondence differs')
            all_marked.add((vid,k))
    # Every annotated facet and physical landmark is accounted for. Extra
    # raw point marks may be unrelated; mapped marks must not disappear.
    need(all_marked=={(vid,k) for vid,r in reports.items() for k in r['facets']},'unconsumed or duplicate observed source facets')
    need(set().union(*(set(r['physical']) for r in reports.values()))==set(ids)|interiors,'unconsumed/foreign physical landmark correspondence')
    points=triangulate(reports,views,ids+sorted(interiors));v=np.array([points[k][0] for k in ids]);idx={k:i for i,k in enumerate(ids)}
    t=[[idx[k] for k in x['corners']] for x in faces]
    geom=dict(vertices=v.tolist(),triangles=t,views=[dict(id=k,**views[k]) for k in sorted(views)],measurements=[dict(vertex=j,samples=points[k][1]) for j,k in enumerate(ids)])
    MP.calibration(geom);t=np.asarray(t,int);verify_no_crossing(v,t)
    # Outward oriented closed piece; no auto-flipping inconsistent source.
    need(sum(float(v[a]@np.cross(v[b],v[c])) for a,b,c in t)>1e-9,'nonpositive/inverted measured closed physical volume')
    for j,f in enumerate(faces):
        a,b,c=v[t[j]];p=points[f['interior']][0];basis=np.stack((b-a,c-a),axis=1);coeff=np.linalg.lstsq(basis,p-a,rcond=None)[0]
        PC.wait(np.linalg.norm(basis@coeff-(p-a))<=.001 and coeff[0]>.01 and coeff[1]>.01 and coeff.sum()<.99,'measured interior fiducial is missing, nonplanar, or off facet')
        for vid in f['views']:visible_facet(v,t,j,views[vid]['matrix'],views[vid]['size'])
    return geom

def declared(c,i,mode):
    rows=[(s,o) for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==i]
    need(len(rows)==1 and rows[0][0].get('run')==['{py}',WORKER,mode] and not rows[0][0].get('diagnostic'),'foreign calibrated source producer')
    return declaration(mode,rows[0][1])
def reference_doc(m,c,rec,ids,o):
    ri=ids[-1]
    from render import native_environment_package as NEP
    if NEP.source_scope(m,c,ids[1]):
        from render import optical_calibrated_reference_request as RR
        need(rec[ri][1]['kind']==REF_REQUEST,'native calibrated reference requires exact derived reference request')
        payload=RR.response(m,c,rec,ids,o)
    else:
        need(rec[ri][1]['kind']==REF_INTENT,'legacy calibrated reference requires separate supplied intent')
        d=read(rec,ri);payload=intent_shape(d,REF_INTENT,o,[ref(rec,i) for i in ids[:-1]]);OP.signatures(m,d,signatures)
    # Actual source/receiver replay remains separate and mandatory.
    base,cl,j,target,q,F=base_scope(m,c,rec,ids,o)
    PC.keys(payload,'topology reference_owner reference_reviewer','independent observed topology/reference signatures')
    views={};reports={};seen_bytes=set()
    for vi in ids[6:-1]:
        a=rec[vi][1];vo=declared(c,vi,VIEW);need(scope_match(o,vo),'foreign posed source frame/layer');parents=PC.selected(a);roles(VIEW,[rec[x][1]['kind'] for x in parents]);ji,di,ii=parents
        job=read(rec,ji);need(job['base']==base and job['clock']==cl and job['layer']==o['logical'] and job['source_pose_sha256']==B.digest(j) and job['receiver_scope_sha256']==B.digest(target),'calibrated view of different exact pose/receiver')
        PC.approved(c,m,[vi,ji,di,ii]);checked_job,p=view_payload(m,c,rec,parents,vo);need(checked_job==job,'current independently scoped view job changed')
        need(a['sha256']==rec[di][1]['sha256'] and a['sha256'] not in seen_bytes,'view raster differs or is duplicated across independent calibrated perspectives');seen_bytes.add(a['sha256'])
        vid=job['view'];need(vid not in views,'duplicate calibrated pose viewpoint')
        views[vid]=dict(source=ref(rec,vi),matrix=job['proposed']['matrix'],size=job['proposed']['size']);reports[vid]=view_report(job,p)
    geom=assemble_surface(views,reports,payload['topology'])
    doc=dict(format=REF+'-1',**base,clock=cl,layer=o['logical'],**geom,capability=RULES,owner=payload['reference_owner'],reviewer=payload['reference_reviewer'])
    MP.actor_reference_shape(doc);OP.signatures(m,doc,MP.reference_facts)
    return doc

def prepare(m,root,project,ids,guards,o):
    mode=o['kind'];MA.active(mode);MA.require(m,project,mode,o);declaration(mode,o)
    st=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}',WORKER,mode] and not s.get('diagnostic')]
    need(len(st)==1 and st[0]['inputs']==list(ids),'exact scoped calibrated acquisition stage')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec);roles(mode,[rec[i][1]['kind'] for i in ids]);need(all(rec[i][1]['kind']=='code' for i in guards),'exact code-only guards')
    PC.approved(c,live,[*ids,*guards])
    if mode==JOB:raw=MW.canon(job_doc(live,c,rec,ids,o))+b'\n'
    elif mode==VIEW:raw,_,_=view_source(live,c,rec,ids,o)
    else:raw=MW.canon(reference_doc(live,c,rec,ids,o))+b'\n'
    CW.snapshot_same(live,c,rec,ids,guards);MA.active(mode)
    return live,c,rec,raw
def stage(m,root,project,ids,guards,output,o,*,mode,approved_media=False):
    need(approved_media is True and mode==o.get('kind'),'explicit future signed calibrated source read authority required');MA.active(mode)
    live,c,rec,raw=prepare(m,root,project,ids,guards,o);f=W.atomic_stage(live,output,o['path'],raw)
    CW.snapshot_same(live,c,rec,ids,guards);MA.active(mode);need(P.sha(f.read_bytes())==P.sha(raw),'calibrated source staged bytes changed')
    return dict(format=RULES,mode=mode,output=o|{'sha256':P.sha(raw)},selected=[ref(rec,i) for i in ids],guards=[ref(rec,i) for i in guards],production_eligible=False,authority='CALIBRATED_SOURCE_SCOPE_ONLY')
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind']
    def f(v,msg):return [dict(rule='OCA-REPLAY',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact independently observed complete calibrated posed source, or scoped proposed camera work order',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        MA.active(mode);o=declared(c,c.id,mode);need(not a['draft'],'draft calibrated source cannot qualify')
        live,ctx,rec,raw=prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),o);p=Path(c.file).resolve()
        need(p==live.file(c.id).resolve() and P.sha(raw)==a['sha256'] and P.safe_bytes(p,P.MAX_PNG if mode==VIEW else P.MAX_JSON)==raw,'registered calibrated source replay differs')
        return f('PASS','exact current calibrated pose/source proof; no inferred hidden surface or film approval' if mode!=JOB else 'exact proposed calibrated camera work order only')
    except (PC.Hold,MA.Refused,RPV.Hold) as e:return f('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return f('FAIL',str(e)[:250])
def input_gate(c):
    a=c.m.d['artifacts'][c.id];v='PASS';msg='exact supplied independent source role only'
    try:
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c))
        need(rec[c.id][0]==Path(c.file).resolve() and a['kind'] in GIVEN and not a['draft'],'foreign calibrated source input')
        if a['kind']==DELIVERY:need(Path(c.file).suffix.lower()=='.png','explicit supplied independent posed source PNG required')
        else:
            d=read(rec,c.id);o=d['output'];declaration(o['kind'],o);need((a['kind'],o['kind']) in ((CAMERA_INTENT,JOB),(VIEW_INTENT,VIEW),(REF_INTENT,REF)),'foreign calibrated source intent kind');intent_shape(d,a['kind'],o,d['inputs'])
    except (Exception,SystemExit) as e:v='FAIL';msg=str(e)[:250]
    return [dict(rule='OCA-INPUT',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact typed supplied calibrated source input; real measurement verification separate',evidence=dict(kind='measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
REGISTRY=[dict(id=r,family='render',department='quality',purpose='exact posed calibrated source acquisition and observed finite surface',applies_to=['studio'],checker=WORKER+':'+f,inputs=[*MODES,*GIVEN],unit='item',tolerance='exact pose/current source/independent observed controls and faces',tolerance_source='approved world controls, actual independent pose views and source-bound triangulation',severity='blocking',controls=[],note='No actual observer enrollment or positive live acquired view has been proven',faults=['optical_calibrated_acquisition:test_wrong_calibration','optical_calibrated_acquisition:test_no_scope']) for r,f in [('OCA-REPLAY','gate'),('OCA-INPUT','input_gate')]]
