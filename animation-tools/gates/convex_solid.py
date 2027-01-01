"""Independent finite closed convex volume geometry, no prop exceptions.
A closed boundary is certified by every undirected edge occurring exactly
twice in opposite directions, convex outward planes, positive volume and
finite vertices. Open support planes retain their original semantics.
"""
import numpy as np
from collections import defaultdict
from scipy.spatial import ConvexHull
EPS=2e-6 # coordinate serialization resolution (not penetration tolerance)

def clip(poly,n,d):
    if not len(poly):return poly
    out=[];h=poly@n-d
    for i,p in enumerate(poly):
        j=(i+1)%len(poly)
        if h[i]<=0:out.append(p)
        if h[i]*h[j]<0:out.append(p+(poly[j]-p)*h[i]/(h[i]-h[j]))
    return np.asarray(out,float).reshape(-1,3)

class Solid:
    def __init__(self,faces):
        self.faces=faces
        if len(faces)<4:raise ValueError('closed convex solid needs four or more faces')
        uniq={tuple(np.round(p,6)) for f in faces for p in f.points};v=np.asarray(sorted(uniq));self.vertices=v
        if len(v)<4 or np.linalg.matrix_rank(v-v.mean(0))<3:raise ValueError('solid has no three-dimensional interior')
        edges=defaultdict(list)
        for f in faces:
            keys=[tuple(np.round(p,6)) for p in f.points]
            for a,b in zip(keys,keys[1:]+keys[:1]):
                edges[tuple(sorted((a,b)))].append((a,b))
        if any(len(e)!=2 or e[0]!=e[1][::-1] for e in edges.values()):raise ValueError('boundary is not a closed consistently oriented manifold')
        self.normals=np.asarray([f.n for f in faces]);self.offsets=np.asarray([f.points[0]@f.n for f in faces]);self.lo=v.min(0);self.hi=v.max(0)
        if np.max(v@self.normals.T-self.offsets)>EPS or np.max(v.mean(0)@self.normals.T-self.offsets)>=-EPS:
            raise ValueError('face normals do not bound a convex outward volume')
        if ConvexHull(v).volume<=EPS**3:raise ValueError('zero enclosed volume')
        self.edges=np.asarray(list(edges))
    def patch_depth(self,p,margin):
        # Intersect the whole patch, not just vertices, with the inward
        # offset polytope. A nonempty intersection proves penetration.
        q=p
        for n,d in zip(self.normals,self.offsets):
            q=clip(q,n,d-margin)
            if not len(q):return False
        return True
    def segment_inside(self,a,b,margin):
        # exact interval clipping against all inward/outward offset planes
        x=a@self.normals.T-self.offsets+margin;v=(b-a)@self.normals.T
        if np.any((np.abs(v)<1e-15)&(x>0)):return False
        lo=max(0.,np.max(-x[v< -1e-15]/v[v< -1e-15],initial=-np.inf))
        hi=min(1.,np.min(-x[v> 1e-15]/v[v> 1e-15],initial=np.inf))
        return lo<=hi
    def segment_distance(self,a,b):
        if self.segment_inside(a,b,0):return 0.
        # Minimum of segment-to-face interior, and segment-to-edge pairs.
        # Endpoint orthogonal projection is sufficient for parallel
        # segment-to-plane interior; crossing is tested independently.
        best=np.inf
        for f in self.faces:
            for x in (a,b):
                h=float(f.height(x));q=x-h*f.n
                if f.inside(q)>=-EPS:best=min(best,abs(h))
            u=float(f.height(a));v=float(f.height(b))
            if u*v<=0 and abs(u-v)>1e-15:
                q=a+(b-a)*u/(u-v)
                if f.inside(q)>=-EPS:return 0.
        for p,q in self.edges:best=min(best,segment_segment(a,b,p,q))
        return best
    def capsule_hits(self,a,b,r,margin):
        # Radius is actual calibrated capsule. Distance to finite volume is
        # exact; even a segment crossing the object with endpoints outside
        # is caught. For zero radius require the interior offset.
        if r<=margin:return self.segment_inside(a,b,margin-r)
        return self.segment_distance(a,b)<r-margin

def segment_segment(a,b,c,d):
    u=b-a;v=d-c;w=a-c;A=u@u;B=u@v;C=v@v;D=u@w;E=v@w
    def dist(s,t):return np.linalg.norm(w+s*u-t*v)
    out=[dist(0,np.clip(E/max(C,1e-30),0,1)),dist(1,np.clip((E+B)/max(C,1e-30),0,1)),dist(np.clip(-D/max(A,1e-30),0,1),0),dist(np.clip((B-D)/max(A,1e-30),0,1),1)]
    den=A*C-B*B
    if den>1e-20:
        s=(B*E-C*D)/den;t=(A*E-B*D)/den
        if 0<=s<=1 and 0<=t<=1:out.append(dist(s,t))
    return min(out)
