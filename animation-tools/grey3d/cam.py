"""Camera path from a shot plan: eased, never constant speed. path(shot,t,root) -> eye, look, fov, roll"""
import numpy as np, math
A=lambda v:np.array(v,float)
def ease(u): u=max(0,min(1,u)); return u*u*u*(u*(6*u-15)+10)          # starts and stops with no jerk
def path(s,t,root=None):
    e,l,f,r=s['cam']
    if 'to' in s: a,b=s['over']; u=ease((t-a)/(b-a)); E,L,F,R=s['to']; e,l=A(e)+(A(E)-A(e))*u,A(l)+(A(L)-A(l))*u; f+=(F-f)*u; r+=(R-r)*u
    o=root(s['on'],t)*A((1,0,1)) if s.get('on') else 0
    return A(e)+o,A(l)+o,f,r
def shot(S,t): return next(s for s in S if s['t'][0]<=t+1e-6<s['t'][1])
def project(e,l,f,r,p,W=1280,H=720):
    d=l-e; d=d/np.linalg.norm(d); x=np.cross([0,1,0],d); x/=np.linalg.norm(x); y=np.cross(d,x); q=A(p)-e; k=W/2/math.tan(math.radians(f)/2); z=q@d; u,v=k*(q@x)/z,-k*(q@y)/z; a=math.radians(r); return np.array([W/2+u*math.cos(a)-v*math.sin(a),H/2+u*math.sin(a)+v*math.cos(a)]),k/z if z>.05 else -1
