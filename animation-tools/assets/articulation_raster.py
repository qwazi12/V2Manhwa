"""Future deterministic, calibrated articulation raster candidates.
No arbitrary view substitution, mirror, non-rigid stretching, invented source
landmarks, or artist/observer approvals. Actual media requires exact signed
runner scope and the independently verified component calibration/recipe. Four
source views and uncalibrated costume/hair cannot cover arbitrary pose: HOLD.
"""
import math,re
from pathlib import Path
import numpy as np
from assets import articulation_pipeline as AP,design_adoption as DA,pack as P,component_catalog as CC
from character import skeleton as SK,common as CM
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from manifest import Manifest
CAL='articulation-component-calibration';CAL_RULE='articulation-component-calibration-2';CAL_REVIEW='component-calibration-review';CAL_REVIEW_RULE='component-calibration-review-1'
PLAN='articulation-pose-raster-plan';PLAN_RULE='articulation-pose-raster-plan-1';RENDER_MASK='articulation-renderer-mask';RULES='articulation-pose-raster-1'
CAL_MODE=CAL;PLAN_MODE='articulation-pose-raster-plan';LAYER_MODE='articulation-pose-layer';PICTURE_MODE='articulation-pose-picture';MASK_MODE='articulation-renderer-mask';MODES=(CAL_MODE,PLAN_MODE,LAYER_MODE,PICTURE_MODE,MASK_MODE)
ANGLE_DEG=2.0;SIMILARITY_TOL_PX=1.0;DEPTH_TIE_M=.0001
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def hold(ok,msg):
    if not ok:raise Hold(msg)
def vec(x,n):
    need(isinstance(x,(tuple,list,np.ndarray)) and len(x)==n and all(isinstance(v,(int,float,np.integer,np.floating)) and not isinstance(v,(bool,np.bool_)) and math.isfinite(float(v)) for v in x),'finite vector required');a=np.array(x,float);return a
def unit(a):
    n=np.linalg.norm(a);need(n>1e-8,'degenerate native vector');return a/n

def native_triple(geometry,view):
    need(type(geometry) is dict and set(geometry)=={'frame','a','b','radius'} and type(geometry['radius']) in (int,float) and geometry['radius']>0,'native metric capsule geometry required; no invented costume/hair surface')
    a,b=vec(geometry['a'],3),vec(geometry['b'],3);axis=unit(b-a);v=unit(vec(view,3));side=unit(np.cross(axis,v));mid=(a+b)/2
    return np.stack((a,b,mid+side*geometry['radius']))

def fit_similarity(source,target):
    a=np.asarray(source,float);b=np.asarray(target,float);need(a.shape==b.shape==(3,2) and np.isfinite(a).all() and np.isfinite(b).all(),'exact finite calibrated source/target triples')
    ac=a-a.mean(0);bc=b-b.mean(0);need(abs(np.linalg.det(np.stack((a[1]-a[0],a[2]-a[0]))))>1e-3 and abs(np.linalg.det(np.stack((b[1]-b[0],b[2]-b[0]))))>1e-3,'degenerate projected component anchors')
    U,S,Vt=np.linalg.svd(ac.T@bc);Q=Vt.T@U.T;hold(np.linalg.det(Q)>0,'component projection would mirror source art');scale=float(S.sum()/np.sum(ac*ac));need(.1<=scale<=10,'source calibration scale outside bounded raster fit');M=scale*Q;t=b.mean(0)-M@a.mean(0);err=np.max(np.linalg.norm(a@M.T+t-b,axis=1));hold(err<=SIMILARITY_TOL_PX,'component needs non-rigid stretch/foreshortening beyond calibrated similarity');return np.column_stack((M,t))

def calibration_shape(d,source):
    base={'format','component','role','geometry','view_local','source_xy','canvas','independent_method'}
    need(type(d) is dict and set(d) in (base,base|{'source_observation','review_sha256','raw','source_job'}) and d['format']==CAL_RULE and d['component']==source['art'] and d['role']==source['role'] and d['geometry']==source['geometry'],'calibration does not name exact current component role/geometry')
    v=vec(d['view_local'],3);need(abs(np.linalg.norm(v)-1)<1e-6,'unit independently calibrated local camera direction required');native_triple(d['geometry'],v)
    w,h=d['canvas'];need(type(w) is int and type(h) is int and 64<=w<=4096 and 64<=h<=4096 and type(d['source_xy']) is list and len(d['source_xy'])==3 and all(DA.point(p,w,h) for p in d['source_xy']) and isinstance(d['independent_method'],str) and len(d['independent_method'].strip())>=8,'calibrated source pixel triple/measurement method required')
    need(np.linalg.norm(np.array(d['source_xy'][0])-np.array(source['anchor_xy']))<=2,'source capsule root anchor differs from separately observed artwork anchor')
    return d

def projection_basis(K,pose,g):
    """Exact native frame and local viewing direction shared with intake planning."""
    sk=SK.Skeleton(K);P0,M=sk.fk(pose['pose'],frames=True);cam=CM.Camera(pose['camera']);need(not cam.mirrored,'mirrored native camera refused');R=M[g['frame']];origin=P0[g['frame']];a,b=vec(g['a'],3),vec(g['b'],3);world_a=origin+R@a;world_b=origin+R@b
    view=unit(R.T@(cam.eye-(world_a+world_b)/2))
    return cam,R,origin,world_a,world_b,view

def projection(K,pose,source,cal):
    g=source['geometry']
    calibration_shape(cal,source)
    cam,R,origin,world_a,world_b,view=projection_basis(K,pose,g)
    cv=vec(cal['view_local'],3);hold(float(np.dot(view,cv))>=math.cos(math.radians(ANGLE_DEG)),'actual local view lacks exact independently calibrated directional art; no nearest-view substitution')
    local=native_triple(g,cv);world=[origin+R@p for p in local];target=[]
    for p in world:
        xy,ppm=cam.project(p);need(ppm>0 and np.isfinite(xy).all(),'component behind camera or nonfinite projection');target.append(xy)
    matrix=fit_similarity(cal['source_xy'],target)
    return dict(component=source['art'],role=source['role'],geometry=g,matrix=matrix.tolist(),world_a=world_a.tolist(),world_b=world_b.tolist(),radius=g['radius'],target_xy=[x.tolist() for x in target],source_canvas=cal['canvas'])

def make_plan(J,K,job,calibrations):
    q=AP.item(J,job);need(not q['numeric_faults'] and not q['solver_problem'],'canonical pose numerical fault prevents assembly')
    out=[];used=set()
    for group in q['layers']:
        sources=group['source_components'];body=[x for x in sources if x['role'].startswith('component-body:')];hold(body and all(x['role'].startswith(('component-body:','component-foot:')) for x in sources),'hair/costume group has no independently calibrated native metric surface')
        native={x['role'].split(':')[1] for x in body};spec=[]
        for name in sorted(native):
            matches=[]
            for x in body:
                if x['role'].split(':')[1]!=name:continue
                cid=x['art']['id'];c=calibrations.get(cid)
                if c is None:continue
                try:matches.append((cid,projection(K,q,x,c['doc']),c['pin']))
                except Hold:continue
            hold(len(matches)==1,'missing or ambiguous exact calibrated source for '+name)
            cid,r,pin=matches[0];used.add(cid);r['calibration']=pin;spec.append(r)
        out.append(dict(job=group['job'],actor=group['actor'],side=group['side'],part=group['part'],components=spec))
    need(used==set(calibrations),'unused or unrelated selected calibration inputs');return dict(format=PLAN_RULE,job=job,job_set=None,size=J['size'],camera=q['camera'],groups=out,authority='CALIBRATED_RASTER_CANDIDATE_ONLY_NO_ART_OR_OBSERVER_APPROVAL',production_release=False)

def ray_sphere(o,d,c,r):
    z=o-c;b=d@z;c0=float(z@z-r*r);disc=b*b-c0;root=np.sqrt(np.maximum(disc,0));t=-b-root;t2=-b+root;return np.where(disc>=0,np.where(t>1e-8,t,np.where(t2>1e-8,t2,np.inf)),np.inf)

def ray_capsule(o,d,a,b,r):
    """Positive near ray intersection with finite cylinder plus end spheres."""
    o,a,b=vec(o,3),vec(a,3),vec(b,3);d=np.asarray(d,float);axis=unit(b-a);L=float(np.linalg.norm(b-a));z=o-a;pa=d@axis;za=float(z@axis);dp=d-pa[:,None]*axis;zp=z-za*axis;A=np.sum(dp*dp,axis=1);B=dp@zp;C=float(zp@zp-r*r);disc=B*B-A*C;root=np.sqrt(np.maximum(disc,0));safe=np.where(A>1e-12,A,1.0);ts=[]
    for t in ((-B-root)/safe,(-B+root)/safe):
        axial=za+t*pa;ts.append(np.where((A>1e-12)&(disc>=0)&(t>1e-8)&(axial>=0)&(axial<=L),t,np.inf))
    return np.minimum.reduce([*ts,ray_sphere(o,d,a,r),ray_sphere(o,d,b,r)])

def ray_depth(camera,alpha,components):
    cam=CM.Camera(camera);h,w=alpha.shape;need((w,h)==(cam.w,cam.h) and not cam.mirrored,'wrong calibrated pose canvas');yy,xx=np.where(alpha>0);out=np.full((h,w),np.inf,np.float64)
    if len(xx)==0:return out
    rays=np.column_stack((xx.astype(float),yy.astype(float),np.ones(len(xx))))@np.linalg.inv(cam.M[:,:3]).T;rays/=np.linalg.norm(rays,axis=1)[:,None];ts=np.minimum.reduce([ray_capsule(cam.eye,rays,p['world_a'],p['world_b'],p['radius']) for p in components]);hold(np.isfinite(ts).all(),'paint outside calibrated native surface: cannot assign physical depth');out[yy,xx]=ts;return out

# Actual future pixel transforms, never invoked by build-only tests.
def transform_rgba(image,matrix,size):
    import cv2
    w,h=size;need(image.ndim==3 and image.shape[2]==4 and image.dtype==np.uint8,'exact source RGBA required');a=image[:,:,3].astype(np.float32)/255.;rgb=image[:,:,:3].astype(np.float32)*a[:,:,None];M=np.asarray(matrix,float)
    aa=cv2.warpAffine(a,M,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0);rr=cv2.warpAffine(rgb,M,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0);out=np.zeros((h,w,4),np.uint8);visible=aa>0.5/255;out[:,:,3]=np.clip(np.round(aa*255),0,255).astype(np.uint8);out[:,:,:3][visible]=np.clip(np.round(rr[visible]/aa[visible,None]),0,255).astype(np.uint8);return out

def composite(arrays,depths):
    """Exact per-pixel depth ordering and straight-alpha output; ambiguous tie holds."""
    need(arrays and len(arrays)==len(depths),'empty raster group');A=np.stack(arrays);D=np.stack(depths);need(A.ndim==4 and A.shape[-1]==4 and D.shape==A.shape[:3],'inconsistent pose raster/depth canvas');H,W=A.shape[1:3];valid=A[:,:,:,3]>0;need(np.isfinite(D[valid]).all(),'paint without native depth')
    order=np.argsort(-D,axis=0,kind='stable');yy,xx=np.indices((H,W));dst=np.zeros((H,W,4),np.float64);last=np.full((H,W),np.inf);last_alpha=np.zeros((H,W),bool)
    for rank in order:
        src=A[rank,yy,xx].astype(float)/255.;z=D[rank,yy,xx];ink=src[:,:,3]>0;hold(not np.any(ink&last_alpha&(np.abs(np.where(ink,z,0)-np.where(last_alpha,last,0))<DEPTH_TIE_M)),'ambiguous coincident physical surface depth: explicit pose repair required');last=np.where(ink,z,last);last_alpha|=ink
        dst[:,:,:3]=src[:,:,:3]*src[:,:,3,None]+dst[:,:,:3]*(1-src[:,:,3,None]);dst[:,:,3]=src[:,:,3]+dst[:,:,3]*(1-src[:,:,3])
    visible=dst[:,:,3]>0;out=np.zeros((H,W,4),np.uint8);out[:,:,3]=np.clip(np.rint(dst[:,:,3]*255),0,255).astype(np.uint8);out[:,:,:3][visible]=np.clip(np.rint(dst[:,:,:3][visible]/dst[:,:,3][visible,None]*255),0,255).astype(np.uint8);return out

def exact_source(J,id):
    hits={W.sha(W.canon(s)):s for q in J['items'] for g in q['layers'] for s in g['source_components'] if s['art']['id']==id};need(len(hits)==1,'source component role absent or aliased');return next(iter(hits.values()))

def reviewer_calibration(src,observed,verdict,materialized_pin,observation_pin):
    """Exact metadata extracted from independently verified reviewer evidence.
    Reviewer signs actual source observation and measured calibration together;
    no new source root or guessed view vector/endpoints.
    """
    need(verdict.get('verdict')=='PASS','actual independent reviewer decision required')
    hits=[x for x in observed['items'] if x['role']==src['role'] and x['raw']['sha256']==materialized_pin['sha256']];need(len(hits)==1,'wrong independently observed raw component role');o=hits[0]
    rows=[r for e in verdict['evidence'] for r in e.get('pose_calibrations',[]) if isinstance(r,dict) and r.get('job')==o['job']];hold(len(rows)==1,'independent reviewer has not measured exact directional component calibration');r=rows[0]
    need(set(r)=={'job','raw','role','geometry','view_local','source_xy','canvas','independent_method'} and r['raw']==o['raw'] and r['role']==src['role'] and r['geometry']==src['geometry'],'signed calibration belongs to another component/geometry')
    d=dict(format=CAL_RULE,component=materialized_pin,role=r['role'],geometry=r['geometry'],view_local=r['view_local'],source_xy=r['source_xy'],canvas=r['canvas'],independent_method=r['independent_method'],source_observation=observation_pin,review_sha256=W.sha(W.canon(verdict)),raw=r['raw'],source_job=r['job'])
    return calibration_shape(d,src)

def derive_calibration(m,c,rec,selected,guards):
    from studio.art_terminal_verifier import signed
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,AP.JOBS);ci=DA._role(rec,ids,'component-materialized');oi=DA._role(rec,ids,CC.OBS_KIND)
    need(set(ids)=={ji,ci,oi} and len(ids)==3 and DA.approved_live(m,ji,'assembly-jobs') and DA.approved_live(m,ci,'component-materialized') and DA.approved_live(m,oi,'component-observation-data'),'exact current job, source and independent observation required');PC.approved(c,m,[*selected,*guards]);J=DA._read(rec,ji);src=exact_source(J,ci);need(src['art']==PC.pin(rec[ci][1]) and ci in m._upstream(ji) and oi in m._upstream(ci),'source component/observation not current approved selected ancestry')
    v=signed(m,rec[oi][1],'component-observation-review','component-observation-review-1','reviewer');d=reviewer_calibration(src,DA._read(rec,oi),v,PC.pin(rec[ci][1]),PC.pin(rec[oi][1]));need(d['raw']['id'] in m._upstream(ci) and PC.pin(rec[d['raw']['id']][1])==d['raw'],'calibration raw candidate not actual selected materialized source');return d

def calibration_scope(m,c,rec,selected,guards,doc,*,pixels=False):
    d=derive_calibration(m,c,rec,selected,guards);need(d==doc,'calibration metadata differs from exact signed independent source measurement')
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,AP.JOBS);ci=DA._role(rec,ids,'component-materialized');J=DA._read(rec,ji);src=exact_source(J,ci)
    if pixels:
        im=decode_png(rec[ci][0],doc['canvas'],rec[ci][1]['sha256'])
        for p in doc['source_xy']:
            x,y=[int(round(v)) for v in p];need(0<=x<im.shape[1] and 0<=y<im.shape[0] and np.any(im[max(y-2,0):y+3,max(x-2,0):x+3,3]>=128),'independently measured calibration point outside actual visible source artwork')
    return src

def derive_plan(m,c,rec,selected,guards,job):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,AP.JOBS);ki=DA._role(rec,ids,'skeleton');cs=[i for i in ids if rec[i][1]['kind']==CAL];need(set(ids)=={ji,ki,*cs} and cs and len(ids)==len(set(ids)) and DA.approved_live(m,ji,'assembly-jobs') and DA.approved_live(m,ki,'skeleton'),'exact selected pose work order, canonical rig and component calibrations required');PC.approved(c,m,[*selected,*guards]);J=DA._read(rec,ji);K=DA._read(rec,ki);need(J['roles']['skeleton']==PC.pin(rec[ki][1]),'foreign actual pose rig')
    out={}
    for i in cs:
        doc=DA._read(rec,i);a=rec[i][1];need(DA.approved_live(m,i,'calibration-data'),'current actual source calibration witness missing');p=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];src=calibration_scope(m,c,rec,p,g,doc);cid=src['art']['id'];need(ji in p and cid not in out,'calibration belongs to another job set/duplicate source');out[cid]=dict(doc=doc,pin=PC.pin(a))
    d=make_plan(J,K,job,out);d['job_set']=PC.pin(rec[ji][1]);return d

def exact_plan(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,AP.JOBS);pi=DA._role(rec,ids,PLAN);need(DA.approved_live(m,ji,'assembly-jobs') and DA.approved_live(m,pi,'pose-raster-plan'),'current exact pose recipe missing');PC.approved(c,m,[*selected,*guards]);d=DA._read(rec,pi);need(d['job_set']==PC.pin(rec[ji][1]) and ji in m._upstream(pi),'wrong pose recipe job scope');return ids,ji,pi,d

def group_spec(d,job):
    x=[g for g in d['groups'] if g['job']==job];need(len(x)==1,'unknown exact group raster job');return x[0]

def declaration(mode,id,job,group=None):
    need(mode in MODES and DA.plain(id) and W.ishex(job),'exact pose raster declaration identity')
    if mode==CAL_MODE:return dict(id=id,kind=CAL,path='component-calibration-'+job+'.json')
    if mode==PLAN_MODE:return dict(id=id,kind=PLAN,path='pose-plan-'+job+'.json')
    if mode==PICTURE_MODE:return dict(id=id,kind=AP.PICTURE,path='pose-picture-'+job+'.png')
    need(group is not None and group['job']==job,'exact pose group raster required');kind=AP.LAYER if mode==LAYER_MODE else RENDER_MASK;tag='pose-layer-' if mode==LAYER_MODE else 'renderer-mask-'
    return dict(id=id,kind=kind,path=tag+job+'.png',draws=dict(actor=group['actor'],side=group['side'],part=group['part'],item=job))

def decode_png(path,size,expected):
    import cv2
    h,raw=W.regular(str(Path(path).resolve()),'exact currently registered source raster',capture=True);need(h==expected and raw[:8]==b'\x89PNG\r\n\x1a\n','invalid source PNG bytes/hash');im=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);need(im is not None and im.dtype==np.uint8 and im.ndim==3 and im.shape[2]==4 and list(im.shape[:2][::-1])==list(size),'exact source RGBA canvas mismatch');return im

def encode_png(arr):
    import cv2
    ok,b=cv2.imencode('.png',arr,[cv2.IMWRITE_PNG_COMPRESSION,3]);need(ok,'lossless pose candidate encoding failed');return b.tobytes()

def compute_group(m,rec,d,g):
    layers=[];depths=[]
    for p in g['components']:
        i=p['component']['id'];a=rec[i][1];need(a['kind']=='component-materialized' and PC.pin(a)==p['component'] and DA.approved_live(m,i,'component-materialized'),'source component not exact approved current bytes');src=decode_png(rec[i][0],p['source_canvas'],a['sha256']);rgba=transform_rgba(src,p['matrix'],d['size']);need(np.any(rgba[:,:,3]>=16),'projected required component entirely absent');layers.append(rgba);depths.append(ray_depth(d['camera'],rgba[:,:,3],[p]))
    return composite(layers,depths),layers,depths

def render_layer(m,c,rec,selected,guards,job):
    ids,ji,pi,d=exact_plan(m,c,rec,selected,guards);g=group_spec(d,job);sources={p['component']['id'] for p in g['components']};need(set(ids)=={ji,pi,*sources} and len(ids)==len(set(ids)),'exact selected calibrated group component files required')
    value,_,_=compute_group(m,rec,d,g);return d,g,value

def picture_arrays(m,c,rec,selected,guards,job,*,mask=False):
    ids,ji,pi,d=exact_plan(m,c,rec,selected,guards);need(d['job']==job or mask,'wrong exact pose picture job');layers=[i for i in ids if rec[i][1]['kind']==AP.LAYER];by={}
    for i in layers:
        a=rec[i][1];g=group_spec(d,(a.get('draws') or {}).get('item'));need(a['draws']==declaration(LAYER_MODE,i,g['job'],g)['draws'] and DA.approved_live(m,i,'pose-layer') and ji in m._upstream(i) and pi in m._upstream(i) and g['job'] not in by,'wrong current exact posed group layer');by[g['job']]=i
    if mask:
        qi=DA._role(rec,ids,AP.PICTURE);g=group_spec(d,job);need(set(ids)=={ji,pi,qi,*layers} and len(layers)==1 and g['job'] in by and DA.approved_live(m,qi,'pose-picture') and layers[0] in m._upstream(qi),'renderer amodal mask exact posed layer/picture scope required');a=rec[layers[0]][1];arr=decode_png(rec[layers[0]][0],d['size'],a['sha256']);return d,g,(arr[:,:,3]>=128).astype(np.uint8)*255
    need(set(ids)=={ji,pi,*layers} and set(by)=={g['job'] for g in d['groups']},'incomplete or extra actual posed group layers');arr=[];depth=[]
    for g in d['groups']:
        i=by[g['job']];a=decode_png(rec[i][0],d['size'],rec[i][1]['sha256']);need({p['component']['id'] for p in g['components']}<=m._upstream(i),'group layer lacks exact selected source component ancestry');check,sub,z=compute_group(m,rec,d,g);need(np.array_equal(a,check),'group layer differs from exact calibrated subcomponent pixels');arr.extend(sub);depth.extend(z)
    return d,None,composite(arr,depth)

def selected_output(m,c,rec,selected,guards,declared,mode):
    if mode==CAL_MODE:
        d=derive_calibration(m,c,rec,selected,guards);need(declared==declaration(mode,declared.get('id'),d['source_job']),'wrong exact source calibration declaration');return W.canon(d)+b'\n'
    if mode==PLAN_MODE:
        name=declared.get('path','');hit=re.fullmatch(r'pose-plan-([a-f0-9]{64})\.json',name);need(hit is not None,'wrong pose raster plan filename');job=hit.group(1);need(declared==declaration(mode,declared['id'],job),'wrong pose plan declaration');d=derive_plan(m,c,rec,selected,guards,job);return W.canon(d)+b'\n'
    if mode==PICTURE_MODE:
        name=declared.get('path','');hit=re.fullmatch(r'pose-picture-([a-f0-9]{64})\.png',name);need(hit is not None,'wrong pose picture filename');job=hit.group(1);need(declared==declaration(mode,declared['id'],job),'wrong pose picture declaration');_,_,arr=picture_arrays(m,c,rec,selected,guards,job)
    else:
        job=(declared.get('draws') or {}).get('item');need(W.ishex(job),'wrong pose group identity');d,g,arr=render_layer(m,c,rec,selected,guards,job) if mode==LAYER_MODE else picture_arrays(m,c,rec,selected,guards,job,mask=True);need(declared==declaration(mode,declared['id'],job,g),'wrong exact pose group declaration')
    return encode_png(arr)

def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True,approved_media=False):
    need(mode in MODES and type(code_only) is bool,'wrong pose raster mode or execution intent')
    if mode not in (PLAN_MODE,CAL_MODE):
        need(approved_media is True and code_only is False,'explicit signed actual pose media execution required')
        from studio import media_authority as MA
        MA.active(mode)
    elif code_only:
        need(output is None,'code-only preview cannot stage');return dict(authority='CODE_ONLY_NO_POSE_RASTER',production_release=False)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);raw=selected_output(live,c,rec,selected,guards,declared,mode);CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'pose raster output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],observer_approved=False,articulation_ready=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode={CAL:CAL,PLAN:PLAN_MODE,AP.LAYER:LAYER_MODE,AP.PICTURE:PICTURE_MODE,RENDER_MASK:MASK_MODE}.get(a['kind']);rv=CAL_RULE if mode==CAL else PLAN_RULE if mode==PLAN_MODE else RULES;rule={CAL:'PCL-01',PLAN_MODE:'PRP-01',LAYER_MODE:'PRL-01',PICTURE_MODE:'PRP-02',MASK_MODE:'PRM-01'}[mode]
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact calibrated physical geometry and independent approved source bytes; deterministic raster candidate only',evidence=dict(kind='measured',source='current exact source/calibrated native pose recipe and direct registered raster lineage',checker='assets/articulation_raster.py',checker_version=rv,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];need(not a['draft'],'draft pose raster not approved')
        if mode==CAL:
            doc=W.exact_json(c.file.read_bytes(),'source component calibration');need(c.file.name==declaration(CAL_MODE,c.id,doc['source_job'])['path'],'wrong exact source calibration filename');calibration_scope(m,c,rec,s,g,doc,pixels=True)
        else:
            decl=dict(id=c.id,kind=a['kind'],path=c.file.name)
            if mode in (LAYER_MODE,MASK_MODE):decl['draws']=a.get('draws')
            need(selected_output(m,c,rec,s,g,decl,mode)==c.file.read_bytes(),'actual pose raster differs from exact calibrated deterministic source recipe')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'pose raster scope changed');return row('PASS','exact calibrated candidate source/geometry/bytes; independent observer and amodal witness still separate')
    except Hold as e:
        out=row('NEEDS REVIEW',str(e)[:250]);out[0]['evidence']['kind']='declared';return out
    except (Exception,SystemExit):return row('FAIL','invalid current source/calibration/raster evidence')
REGISTRY=[dict(id=id,family='pose-raster',purpose=why,applies_to=['studio'],inputs=[CAL,PLAN,AP.LAYER,AP.PICTURE,RENDER_MASK],unit='item',tolerance='exact calibrated directional source, similarity residual <=1 pixel, physical ray-capsule depth',tolerance_source='conservative engineering limits no uncalibrated substitution',department='character',severity='blocking',checker='assets/articulation_raster.py:gate',controls=[],faults=['f_articulation_raster:test_mirror_and_stretch','f_articulation_raster:test_media_requires_signed_scope'],note='Actual media positive proof deferred; numeric and boundary tests are not proof of raster/image quality') for id,why in [('PCL-01','current calibrated native component source'),('PRP-01','exact calibrated pose candidate recipe'),('PRL-01','actual group candidate raster exact readback'),('PRP-02','actual posed candidate picture exact depth compositing'),('PRM-01','actual renderer-derived alpha mask candidate, not independent witness')]]
