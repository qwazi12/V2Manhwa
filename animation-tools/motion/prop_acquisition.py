"""Numerical supported-rigid grasp acquisition/release path, no force claim.
Finite material geometry, exact native shutter, actual finger capsules and
palm patches; no object carry/drop/transfer. Candidate trajectories must be
verified by complete articulated F3 and separate calibrated wrench evidence.
"""
from pathlib import Path
import sys,math
import numpy as np
HERE=Path(__file__).resolve().parent
for d in ('character','gates'):
    if str(HERE.parent/d) not in sys.path:sys.path.insert(0,str(HERE.parent/d))
import skeleton as SK
import prop_grasp as PG
from convex_solid import Solid

def clearance_curve(sk,side,faces,R,p,shape,*,samples=129,above_base=False,support_polygon=None):
    """A continuous stand-off polynomial, common to all native rates.
    Search candidate curves in measured hand lengths, not scene distances.
    Verify all actual digit capsules at dense samples including both ends.
    This is a sampled geometric check, not a certified continuous swept
    volume proof; actual native gate coverage and calibrated force remain necessary.
    Unsupported geometry is refused, never clamped into contact.
    """
    palm=sk.patches[side+'palm'];normal=-np.asarray(palm['normal']);length=sk.length(side+'hand')
    if samples<65:raise ValueError('material path requires dense trajectory samples')
    ls=np.linspace(0.,1.,samples)
    solid=Solid([PG.Face(name,q) for name,q in faces]);R=np.asarray(R);p=np.asarray(p)
    support=PG.Face('finite_support',support_polygon) if support_polygon is not None else None
    def valid(alpha,away):
        def local(q):return (np.asarray(q)-p+normal*away)@R
        palm_q=local(palm['points'])
        if solid.patch_depth(palm_q,.001) or above_base and palm_q[:,1].min()<.006:return False
        if support is not None and PG.contact_share(palm_q,support)>1e-8:return False
        for f in SK.FINGERS:
            fields=PG.digit_fields(side,f);x=[shape[j][m]*alpha for j,m in fields];_,q,pts,_,_=PG.chain(sk,side,f,x,fields)
            q=local(q);pts=local(pts)
            if solid.patch_depth(pts,.001) or support is not None and PG.contact_share(pts,support)>1e-8:return False
            for n,(a,b) in enumerate(zip(q,q[1:]),1):
                r=sk.parts[side+f+str(n)]['radius']
                if solid.capsule_hits(a,b,r,.001) or above_base and min(a[1],b[1])-r<.006:return False
                if support is not None:
                    for v in np.linspace(a,b,5):
                        h=support.height(v);proj=v-h*support.n
                        if h-r<-.001 and support.inside(proj)>-.000001:return False
        return True
    # alpha is the separate C2 finger closure. Curve is polynomial in alpha
    # and thus stays C2 even at the grip/acquisition and release boundaries.
    # Try physically meaningful, monotone clearance scalings first.
    for power in (1,2,3):
        for ratio in (.6,1.,1.5,2.):
            A=length*ratio
            if all(valid(float(a),A*(1-float(a))**power) for a in ls):
                return dict(stand_off_m=A,power=power,clearance_samples=samples)
    raise ValueError('no continuous collision-free finger closure/withdrawal curve in bounded material search')

def distance(curve,alpha):
    if not isinstance(alpha,(float,int)) or not math.isfinite(alpha) or not 0<=alpha<=1:
        raise ValueError('material closure fraction invalid')
    return curve['stand_off_m']*(1-alpha)**curve['power']
