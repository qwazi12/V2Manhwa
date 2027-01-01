"""Independent finite plane/closed convex prop contact at actual native ticks.

Every chord of a convex body lies inside it; all plane intersections of its
vertices' chords include the true edge intersections. Their planar hull is
therefore the exact cross-section (subject to existing native serialization
resolution). No inferred floor depth, material rigidity, force or swept proof.
"""
import numpy as np

def hull(points):
    # Monotone chain of exact 2-D points; discard collinear interior points.
    p=sorted(set(map(tuple,points)))
    if len(p)<=2:return np.asarray(p,float)
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def half(seq):
        out=[]
        for x in seq:
            while len(out)>=2 and cross(out[-2],out[-1],x)<=0:out.pop()
            out.append(x)
        return out
    return np.asarray(half(p)[:-1]+half(reversed(p))[:-1],float)

def positive_overlap(a,b,eps):
    if len(a)<3 or len(b)<3:return False
    # Convex SAT: require strictly positive overlap beyond serialization
    # resolution on every edge normal, not an isolated edge/point touch.
    for x in (a,b):
        for e in np.roll(x,-1,axis=0)-x:
            axis=np.asarray([-e[1],e[0]],float);l=np.linalg.norm(axis)
            if l<=1e-15:continue
            u,v=a@(axis/l),b@(axis/l)
            if min(u.max(),v.max())-max(u.min(),v.min())<=eps:return False
    return True

def crosses(vertices,poly,normal,eps):
    v=np.asarray(vertices,float);p=np.asarray(poly,float);n=np.asarray(normal,float)
    h=(v-p[0])@n
    if not (np.min(h)<-eps and np.max(h)>eps):return False
    # Construct the actual cross-section rather than projecting unrelated
    # extrema onto the plane. All pair intersections are internal chords.
    points=[v[i] for i,x in enumerate(h) if x==0.]
    neg=np.flatnonzero(h<0);pos=np.flatnonzero(h>0)
    for i in neg:
        for j in pos:
            t=h[i]/(h[i]-h[j]);points.append(v[i]+t*(v[j]-v[i]))
    # Build orthonormal plane basis; metric tolerance stays in metres even
    # for a shallow actual independently supplied support tilt.
    e=p[1]-p[0];u=e/np.linalg.norm(e);w=np.cross(n,u)
    basis=np.stack((u,w),axis=1)
    A=hull((np.asarray(points)-p[0])@basis);B=(p-p[0])@basis
    return positive_overlap(A,B,eps)
