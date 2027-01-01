"""Bounded native convex power-grasp fitting on actual anatomical rig.

Consumes finite outward material faces in wrist coordinates. No arbitrary
skin compliance, hand size, force capacity or scene semantics. Each finger
uses its real articulated chain and allowed axes; contact witness is geometric
only and must survive independent full body/world F3 and material calibration.
"""
import itertools,math,sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
HERE=Path(__file__).resolve().parent
for d in ('character','gates'):
    if str(HERE.parent/d) not in sys.path:sys.path.insert(0,str(HERE.parent/d))
import skeleton as SK
from convex_solid import Solid,clip

class Face:
    def __init__(self,name,points):
        self.id=name;self.points=np.asarray(points,float);e=np.roll(self.points,-1,axis=0)-self.points
        self.n=np.cross(e[0],e[1]);self.n/=np.linalg.norm(self.n)
        self.edges=np.cross(self.n,e);self.edges/=np.linalg.norm(self.edges,axis=1)[:,None]
    def height(self,q):return (q-self.points[0])@self.n
    def inside(self,q):return np.min(np.sum((q-self.points)*self.edges,axis=-1))

def transformed_faces(faces,R,p):
    return [Face(name,np.asarray(q)@R.T+p) for name,q in faces]

def chain(sk,side,f,x,fields):
    prefix=side+f;angles={}
    for (j,m),v in zip(fields,x):angles.setdefault(j,{})[m]=float(v)
    j0=prefix+'1';q=sk.offset[j0];R=np.eye(3);points=[q];frames={}
    for i in (1,2,3):
        j=prefix+str(i);R=R@SK.turn(j,angles[j]);frames[j]=(q,R);q=q+R@sk.offset[prefix+str(i+1)];points.append(q)
    pad=sk.patches[prefix+'_pad'];pos,U=frames[pad['frame']];pts=np.asarray(pad['points'])@U.T+pos
    normal=U@pad['normal'];center=U@pad['center']+pos
    return angles,np.asarray(points),pts,center,normal

def digit_fields(side,f):
    p=side+f
    return [(p+'1','opp'),(p+'1','flex'),(p+'2','flex'),(p+'3','flex')] if f=='thumb' else [(p+str(i),'flex') for i in (1,2,3)]

def area(poly):
    if len(poly)<3:return 0.
    return float(np.linalg.norm(np.sum(np.cross(poly[1:-1]-poly[0],poly[2:]-poly[0]),axis=0))/2)

def contact_share(pts,face):
    full=area(pts)
    if full<=1e-10:return 0.
    a=pts
    for p,e in zip(face.points,face.edges):a=clip(a,-e,-e@p)
    a=clip(a,-face.n,-face.points[0]@face.n+.001)
    a=clip(a,face.n,face.points[0]@face.n+.006)
    return area(a)/full

def candidate_digit(sk,side,f,solid,seed):
    fields=digit_fields(side,f);limits=[SK.limit(j,m) for j,m in fields]
    lo=np.array([a.lo for a in limits]);hi=np.array([a.hi for a in limits])
    x0=np.clip(np.array([seed.get(j,{}).get(m,0.) for j,m in fields]),lo+1e-8,hi-1e-8)
    radii=np.array([sk.parts[side+f+str(i)]['radius'] for i in (1,2,3)])
    # Conservative halfspace clearance in optimisation; exact finite
    # capsule/solid test is the independent post-fit discriminator.
    ts=np.linspace(0,1,5)
    def clearance(points):
        Q=(points[:-1,None]*(1-ts)[None,:,None]+points[1:,None]*ts[None,:,None])
        h=np.max(Q@solid.normals.T-solid.offsets,axis=-1)
        return np.minimum(h-radii[:,None]+.0005,0.).ravel()
    def feasible(points,pts):
        return not any(solid.capsule_hits(a,b,r,.001) for a,b,r in zip(points,points[1:],radii)) and not solid.patch_depth(pts,.001)
    out=[]
    for face in solid.faces:
        def residual(x):
            _,points,pts,c,n=chain(sk,side,f,x,fields)
            h=face.height(pts);edge=np.array([face.inside(p) for p in pts])
            return np.r_[face.height(c)-.002, np.minimum(h+.0005,0.)*3,
                np.maximum(h-.005,0.)*.4,np.minimum(edge,0.)*.3,
                (n+face.n)*.015,clearance(points)*4,.000002*(x-x0)]
        starts=[x0,(lo+hi)/2]
        for first in starts:
            fit=least_squares(residual,first,bounds=(lo,hi),max_nfev=70,ftol=1e-8,xtol=1e-8)
            a,points,pts,c,n=chain(sk,side,f,fit.x,fields)
            if -0.0005<=face.height(c)<=.005 and face.inside(c)>=-.002 and n@face.n<-.25 and contact_share(pts,face)>=.2 and feasible(points,pts):
                out.append((float(np.linalg.norm(fit.fun)),face,a));break
    # Contact is not mandatory for spare digits. Preserve a nonintersecting
    # rest/seed candidate instead of claiming a touch from mere proximity.
    for first in (x0,np.clip(np.zeros(len(lo)),lo,hi)):
        a,P,pts,*_=chain(sk,side,f,first,fields)
        if feasible(P,pts) and not any(contact_share(pts,face)>1e-6 for face in solid.faces):out.append((.05,None,a));break
    return sorted(out,key=lambda r:r[0])

def fit(sk,side,faces,seed):
    """Return real finger joint angles or refuse no geometric solution."""
    if side not in ('L','R'):raise ValueError('explicit left/right hand required')
    solid=Solid(faces)
    choices={f:candidate_digit(sk,side,f,solid,seed) for f in SK.FINGERS}
    if any(not v for v in choices.values()):raise ValueError('no collision-free articulated pose for every finger')
    best=None
    for records in itertools.product(*(choices[f] for f in SK.FINGERS)):
        thumb=records[0][1]
        if thumb is None or sum(q[1] is not None and q[1].n@thumb.n<-.25 for q in records[1:])<2:continue
        cost=sum(q[0] for q in records)
        if best is None or cost<best[0]:best=(cost,records)
    if best is None:raise ValueError('no measurable opposing thumb and two other digits on finite faces')
    return {k:v for _,_,a in best[1] for k,v in a.items()},best[0],{f:q[1].id for f,q in zip(SK.FINGERS,best[1]) if q[1] is not None}

def fit_initial(sk,side,material_faces,rotation,translation,seed,palm_face):
    """Search bounded source-relative positions in the actual palm patch.
    Palm shift is expressed as a fraction of measured hand length, never a
    world coordinate or character-specific constant. Input rotation is the
    authored prop orientation; not free to rotate a story prop arbitrarily.
    """
    palm=sk.patches[side+'palm'];pts=np.asarray(palm['points']);normal=np.asarray(palm['normal']);center=np.asarray(palm['center'])
    along=sk.offset[side+'hand'];along=along/np.linalg.norm(along)
    span=float(np.ptp(pts@along));base=np.asarray(translation,float);R=np.asarray(rotation,float)
    failures=[]
    for f in (0.,.1875,.375,.5):
        p=base+along*span*f
        try:
            faces=transformed_faces(material_faces,R,p);solid=Solid(faces)
            primary=next(z for z in faces if z.id==palm_face)
            if normal@primary.n>=-.25 or contact_share(pts,primary)<.2 or solid.patch_depth(pts,.001):
                raise ValueError('actual palm cannot remain on named face')
            shape,cost,contacts=fit(sk,side,faces,seed)
            gap={}
            for digit,name in contacts.items():
                fields=digit_fields(side,digit);values=[shape[j][m] for j,m in fields]
                _,_,_,center,_=chain(sk,side,digit,values,fields)
                hit=next(z for z in faces if z.id==name);gap[digit]=float(hit.height(center))
            return shape,(R,p),dict(objective=float(cost), palm_shift_m=float(span*f),faces=contacts,center_gap_m=gap,pressure='unmeasured')
        except (ValueError,StopIteration) as e:failures.append(str(e))
    raise ValueError('finite rigid power grip infeasible in bounded calibrated palm search: '+'; '.join(failures))
