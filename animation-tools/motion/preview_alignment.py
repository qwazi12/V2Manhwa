"""Independent numerical comparison for a future private Blender readback.

Finite triangles, metric camera-forward depth, exact integer labels and named
joint coordinates. This code never launches a renderer or writes a picture.
It judges a renderer's *separately acquired* ID/depth/joint readback; deriving
an expected array and calling it an observed array does not confer authority.
"""
import math
import numpy as np
from motion import blender_preview_worker as BP
RULES='preview-alignment-1'
MAX_PIXELS=1920*1080
NEAR_EPS=1e-7;DEPTH_TIE=1e-5
PIXEL_TOL=.25;JOINT_DEPTH_TOL=.001

class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def bound(ok,msg):
    if not ok:raise Hold(msg)

def projected(camera,vertices):
    # Independently reconstruct projection from native 3x4 matrix; Blender
    # coordinate conversion is inverse of z-up (x,z,-y).
    v=np.asarray(vertices,dtype=np.float64);need(v.ndim==2 and v.shape[1]==3 and np.isfinite(v).all(),'nonfinite mesh vertex')
    native=v[:,[0,2,1]].copy();native[:,2]*=-1
    P=np.asarray(camera['projection_matrix'],float);need(P.shape==(3,4) and np.isfinite(P).all(),'invalid camera matrix')
    q=np.c_[native,np.ones(len(native))]@P.T
    return q

def triangles(primitive):
    if primitive['primitive']=='capsule':
        V,F=BP.capsule_mesh(primitive['a_blender_m'],primitive['b_blender_m'],primitive['radius_m'])
    elif primitive['primitive']=='finite_polygon':V=primitive['vertices_blender_m'];F=[primitive['face']]
    else:raise Hold('unsupported preview primitive')
    # Explicit fan for convex planar mesh faces only. Degenerate or
    # nonplanar triangulation uncertainty cannot be certified as renderer truth.
    v=np.asarray(V,float);out=[]
    for f in F:
        need(len(f)>=3 and len(set(f))==len(f) and all(type(i) is int and 0<=i<len(v) for i in f),'invalid primitive face')
        face=v[f];n=np.cross(face[1]-face[0],face[2]-face[0]);norm=np.linalg.norm(n)
        if norm<1e-12:continue
        unit=n/norm;bound(np.max(np.abs((face-face[0])@unit))<=1e-6,'nonplanar polygon triangulation unknown')
        bound(all(np.dot(np.cross(face[(j+1)%len(face)]-face[j],face[(j+2)%len(face)]-face[(j+1)%len(face)]),unit)>=-1e-9 for j in range(len(face))),'concave polygon triangulation unknown')
        out.extend((f[0],f[j],f[j+1]) for j in range(1,len(f)-1))
    return v,out

def expected_frame(frame,canvas):
    W,H=canvas;need(type(W)is int and type(H)is int and W>0 and H>0,'bad canvas');bound(W*H<=MAX_PIXELS,'full reference readback exceeds bounded pixel scope')
    BP.camera_check(frame['camera'],canvas,[])
    labels=np.zeros((H,W),np.int32);depth=np.full((H,W),np.inf);ties=np.zeros((H,W),bool)
    parts=frame['primitives'];ids=[p['id'] for p in parts];need(len(ids)==len(set(ids)) and all(isinstance(i,str) and i for i in ids),'duplicate or invalid primitive identity')
    roster={i:j+1 for j,i in enumerate(sorted(ids))};near=frame['camera']['clip_start_m'];far=frame['camera']['clip_end_m']
    for p in parts:
        V,F=triangles(p);q=projected(frame['camera'],V);ident=roster[p['id']]
        for f in F:
            xyz=q[list(f)];z=xyz[:,2]
            if np.max(z)<near or np.min(z)>far:continue
            bound(np.min(z)>near+NEAR_EPS and np.max(z)<far-NEAR_EPS,'mesh crosses clip plane; exact independent clipping proof required')
            uv=xyz[:,:2]/z[:,None];lo=np.maximum(0,np.floor(np.min(uv,axis=0)-.5).astype(int));hi=np.minimum([W-1,H-1],np.ceil(np.max(uv,axis=0)-.5).astype(int))
            if np.any(hi<lo):continue
            a,b,c=uv;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-10:continue
            x,y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
            w0=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den;w1=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den;w2=1-w0-w1
            covered=(w0>=-1e-9)&(w1>=-1e-9)&(w2>=-1e-9);inv=w0/z[0]+w1/z[1]+w2/z[2]
            zz=np.full(inv.shape,np.inf);np.divide(1.,inv,out=zz,where=covered&(inv>0))
            sl=np.s_[lo[1]:hi[1]+1,lo[0]:hi[0]+1];cur=depth[sl];lab=labels[sl];tie=ties[sl]
            both=covered&np.isfinite(cur);diff=np.full(cur.shape,np.inf);np.subtract(zz,cur,out=diff,where=both)
            equal=both&(np.abs(diff)<=DEPTH_TIE)&(lab!=ident);tie[equal]=True
            nearer=covered&(zz<cur-DEPTH_TIE);cur[nearer]=zz[nearer];lab[nearer]=ident;tie[nearer]=False
    # Subpixel rasterization ambiguity is limited to a single-pixel band on
    # expected boundaries. Only interior or background away from that band
    # supports exact comparison; tiny objects with no resolved interior HOLD.
    boundary=ties.copy()
    for dy,dx in ((1,0),(0,1),(-1,0),(0,-1)):
        shift=np.roll(labels,(dy,dx),(0,1));diff=shift!=labels
        if dy>0:diff[0,:]=False
        if dy<0:diff[-1,:]=False
        if dx>0:diff[:,0]=False
        if dx<0:diff[:,-1]=False
        boundary|=diff
    return labels,depth,~boundary,roster

def expected_joints(guide_frame,pose):
    chosen=guide_frame['physical_actors'] if pose=='physical' else guide_frame['drawing_actors'];out={}
    for a,d in chosen.items():
        for name,v in (d.get('joints') or {}).items():
            key=a+'::'+name;need(key not in out,'joint identity collision')
            out[key]=dict(world_m=v['world_m'],pixel=v['pixel'],depth_m=v['depth_m'],state=v['state'])
    return out

def compare(frame,canvas,joints,observed_labels,observed_depth,observed_joints,*,roster,depth_convention):
    """Numerical readback only. Caller must separately authenticate actual
    renderer/independent observer and exact registered source bytes."""
    need(depth_convention=='camera-forward-metres','ray range or normalized depth cannot substitute metric camera depth')
    L,Z,known,ids=expected_frame(frame,canvas);W,H=canvas
    need(roster==ids,'wrong measured independent object identity roster')
    A=np.asarray(observed_labels);D=np.asarray(observed_depth)
    need(A.shape==D.shape==L.shape and np.issubdtype(A.dtype,np.integer) and np.issubdtype(D.dtype,np.floating),'wrong actual readback array shape/type')
    need(np.isin(A,[0,*ids.values()]).all() and (np.isfinite(D[A!=0])&(D[A!=0]>0)).all() and (np.isposinf(D[A==0])).all(),'invalid label/depth data or background metric convention')
    need(isinstance(observed_joints,dict) and set(observed_joints)==set(joints),'wrong named joint roster')
    bad=[];missing=[];metrics={}
    silhouette=(known&(L!=A));bad.extend(['silhouette'] if np.any(silhouette) else [])
    compare_mask=known&(L!=0)&(L==A);tol=np.maximum(.001,np.where(np.isfinite(Z),Z,0)*1e-4)
    diff=np.zeros_like(Z);np.subtract(Z,D,out=diff,where=compare_mask)
    bad.extend(['metric-depth'] if np.any(compare_mask&(np.abs(diff)>tol)) else [])
    for name,n in ids.items():
        visible=(L==n);interior=visible&known
        metrics[name]=dict(expected_pixels=int(np.count_nonzero(visible)),comparable_pixels=int(np.count_nonzero(interior)),wrong_pixels=int(np.count_nonzero(interior&(A!=n))))
        if np.any(visible) and not np.any(interior):missing.append(name+'::silhouette-interior')
    for key,q in joints.items():
        p=observed_joints[key]
        need(isinstance(p,dict) and set(p)==set(q),'unknown joint readback schema')
        need(p['state']==q['state'] and type(p['depth_m']) in (int,float) and math.isfinite(p['depth_m']),'joint visibility/clip state or metric depth differs')
        if not BP.equal_vec(BP.vec(p['world_m'],3),BP.vec(q['world_m'],3),1e-5) or abs(float(p['depth_m'])-q['depth_m'])>JOINT_DEPTH_TOL:bad.append(key+'::metric')
        if (q['pixel'] is None)!=(p['pixel'] is None) or q['pixel'] is not None and not BP.equal_vec(BP.vec(p['pixel'],2),BP.vec(q['pixel'],2),PIXEL_TOL):bad.append(key+'::projection')
    return dict(verdict='FAIL' if bad else 'NEEDS REVIEW' if missing else 'PASS',wrong=sorted(set(bad)),missing=missing,object_metrics=metrics,compared_depth=int(np.count_nonzero(compare_mask)),boundary_pixels=int(np.count_nonzero(~known)),production_eligible=False,independent_execution_required=True)
