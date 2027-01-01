"""Explicit diagnostic calibrated material parcel model on actual body FK."""
import numpy as np
from world import rigid_angular as A
FORMAT='articulated-body-parcel-calibration-1'
def validate(c,sk,rig_sha,actor):
    A.exact(c,'format actor rig_sha256 mass_kg evidence parcels','holder parcel calibration')
    A.need(c['format']==FORMAT and c['actor']==actor and c['rig_sha256']==rig_sha and c['mass_kg']==(sk.mass if hasattr(sk,'mass') else sk.data.get('mass_kg')) and A.num(c['mass_kg'],True),'body parcel calibration wrong actor/rig/mass')
    A.exact(c['evidence'],'kind sha256','body parcel evidence');A.need(c['evidence']['kind'] in ('synthetic-fixture','unverified-calibration') and A.hexsha(c['evidence']['sha256']),'explicit holder mass/angular evidence required')
    rows=c['parcels'];A.need(type(rows) is dict and set(rows)==set(sk.parts),'each calibrated anatomical capsule needs material mass parcels')
    out=[];total=0.
    for key,vals in rows.items():
        part=sk.parts[key];raw=part['axis'] if 'axis' in part else [part['a'],part['b']];p=np.asarray(raw[0]);q=np.asarray(raw[1]);d=q-p;rad=part['radius']
        A.need(type(vals) is list and 4<=len(vals)<=32,'each capsule requires spatially distributed calibrated mass parcels')
        points=[];mass=[]
        for r in vals:
            A.exact(r,'local_m mass_kg','body material parcel');x=A.finite(r['local_m'],(3,));m=r['mass_kg'];A.need(A.num(m,True),'nonpositive body parcel')
            t=float(np.clip((x-p)@d/max(d@d,1e-20),0,1));A.need(A.norm(x-p-t*d)<=rad+1e-9,'body parcel outside exact rig part capsule')
            points.append(x);mass.append(m);total+=m
        vv=np.asarray(points);A.need(len(set(tuple(x) for x in vv))==len(vv) and np.linalg.matrix_rank(vv-vv.mean(0))==3,'degenerate or duplicate body material mass distribution')
        out.append((part.get('frame',part.get('joint')),vv,np.asarray(mass)))
    A.need(abs(total-c['mass_kg'])<1e-8,'calibrated holder parcel mass not equal to source rig mass')
    return out
def measure(M,c,who,acceleration):
    rows=validate(c,M.skeleton[who],M.data['skeletons'][who]['sha256'],who);mass=c['mass_kg'];C=np.zeros((M.n,3));parts=[]
    for frame,points,m in rows:
        p=M.joint(who,frame)[:,None,:]+np.einsum('nij,kj->nki',M.turn[who][frame],points)
        A.need(np.isfinite(p).all(),'invalid actual parcel FK')
        C+=np.einsum('nki,k->ni',p,m)/mass;parts.append((p,m))
    acc=acceleration(M,C);Hdot=np.zeros_like(C)
    # Angular momentum derivative for the calibrated point masses, not a
    # free support moment allowance. Material points include axial motion.
    for p,m in parts:
        a=np.stack([acceleration(M,p[:,j]) for j in range(p.shape[1])],axis=1)
        Hdot+=np.einsum('nki,k->ni',np.cross(p-C[:,None],a-acc[:,None]),m)
    return C,acc,Hdot
