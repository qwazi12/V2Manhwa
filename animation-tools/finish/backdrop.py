"""THE PAINTED BACKGROUND AS EACH FRAME'S CAMERA SEES IT (version bkd-2).

One plate is painted over the pack's bg-guide picture: the set from one fixed wide camera. A frame's camera stands somewhere else, so one crop of
the plate cannot be right for both the ground at the actors' feet and the wall behind them. Here the plate is laid on the set the movement file
states (the ground at height 0, every wall and building as a box, the sky at no distance) and looked at again from the frame's camera. Near
ground then slides more than the far wall, by exactly what the camera move makes it. Every pixel is plate paint; nothing is invented.

  look(guide_camera, guide_size, camera, size, places) -> where in the guide picture the paint for every pixel of the frame is, what the pixel shows
      (0 sky, 1 ground, 2+ the place with that index + 2), and whether the plate can have paint for it (hidden behind something in the guide, or outside it)
  paint(plate, gx, gy, scale)  -> the frame's background picture
  seen(gx, gy, ok, g)          -> the frame pixel that shows guide point g (used to check an anchor against the camera's own projection)

Limits, stated: only what the movement file lists has depth. A thing painted on the plate that the set does not hold (rubble, a cart) is treated as
paint on whatever is behind it, and leans when the camera moves. Where the frame's camera sees round a corner that hid something from the guide
camera, the plate has no paint: that share of the frame is measured and reported."""
import math
import numpy as np, cv2
RULES='bkd-2'
def basis(C):
    e=np.array(C['eye'],float); d=np.array(C['look'],float)-e; d/=np.linalg.norm(d); x=np.cross([0,1,0],d); x/=np.linalg.norm(x); return e,d,x,np.cross(d,x)
def rays(C,W,H):
    """the eye and, for every pixel centre of a W by H frame, the direction it looks along (the same camera rule as cam.project, turned round)"""
    e,d,x,y=basis(C); k=W/2/math.tan(math.radians(C['fov'])/2); a=math.radians(C.get('roll',0) or 0)
    px,py=np.meshgrid(np.arange(W)+.5-W/2,np.arange(H)+.5-H/2); u=px*math.cos(a)+py*math.sin(a); v=-px*math.sin(a)+py*math.cos(a)
    return e,d*k+u[...,None]*x-v[...,None]*y
def hit(e,R,places):
    """the first thing each ray from e along R meets -> t (the point is e + t R; inf for the sky) and what (0 sky, 1 ground, 2+i place i)"""
    t=np.full(R.shape[:-1],np.inf); what=np.zeros(R.shape[:-1],np.int16)
    with np.errstate(divide='ignore',invalid='ignore'):
        tg=-e[1]/R[...,1]; ok=(R[...,1]<0)&(tg>1e-9); t=np.where(ok,tg,t); what=np.where(ok,1,what)
        for i,p in enumerate(places):
            if p.get('kind')=='floor': continue
            x0,z0,x1,z1=p['foot']; lo=np.array([min(x0,x1),0,min(z0,z1)],float); hi=np.array([max(x0,x1),p['h'],max(z0,z1)],float)
            a=(lo-e)/R; b=(hi-e)/R; tn=np.nanmax(np.minimum(a,b),axis=-1); tf=np.nanmin(np.maximum(a,b),axis=-1); ok=(tf>=tn)&(tn>1e-9)&(tn<t); t=np.where(ok,tn,t); what=np.where(ok,i+2,what)
    return t,what
def to_guide(Cg,gsize,q,point=True):
    """world points (or, point=False, directions) -> their place in the guide picture, and the depth along the guide lens"""
    eg,dg,xg,yg=basis(Cg); kg=gsize[0]/2/math.tan(math.radians(Cg['fov'])/2); q=np.asarray(q,float)-eg if point else np.asarray(q,float); z=q@dg
    a=math.radians(Cg.get('roll',0) or 0)                 # the guide camera may be rolled too: the same rule as cam.project
    with np.errstate(divide='ignore',invalid='ignore'): u,v=kg*(q@xg)/z,-kg*(q@yg)/z; return gsize[0]/2+u*math.cos(a)-v*math.sin(a),gsize[1]/2+u*math.sin(a)+v*math.cos(a),z
def look(Cg,gsize,C,size,places):
    W,H=size; e,R=rays(C,W,H); t,what=hit(e,R,places); solid=what>0; P=e+R*np.where(solid,t,0)[...,None]; eg=basis(Cg)[0]
    gx,gy,z=to_guide(Cg,gsize,np.where(solid[...,None],P-eg,R),point=False); out=~(z>1e-6)|(gx<0)|(gx>gsize[0])|(gy<0)|(gy>gsize[1])
    t2,_=hit(eg,P-eg,places); hidden=solid&(np.where(np.isfinite(t2),1-t2,0)*np.linalg.norm(P-eg,axis=-1)>.03)          # something stands between the guide camera and that spot
    return np.nan_to_num(gx).astype(np.float32),np.nan_to_num(gy).astype(np.float32),what,hidden,out
def paint(plate,gx,gy,scale): return cv2.remap(plate,gx*scale-.5,gy*scale-.5,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def seen(gx,gy,ok,g):
    """the frame pixel (centre, in pixels) whose paint comes from guide point g, and how far its paint is from g in guide pixels; None when no pixel may be used"""
    if not ok.any(): return None,None
    d=np.where(ok,(gx-g[0])**2+(gy-g[1])**2,np.inf); i=np.unravel_index(int(np.argmin(d)),d.shape); return [i[1]+.5,i[0]+.5],float(d[i])**.5
