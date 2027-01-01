"""SUP-12: independently measured same-actor left/right material foot clearance.

A common support surface is recognized from actual finite contact outlines,
not declared contact labels. Same-foot sole/heel/ball/toe overlap is normal
and never compared. Between different surfaces a possible 3D material overlap
is REVIEW (e.g. intentional stacking/uncalibrated relation), not a blanket FAIL.
Exact pinned calibrated foot material capsules give 3D clearance; the contact
outlines additionally prove actual same-plane footprint intersection. Legacy
unmeasured material envelopes cannot PASS by using a joint proxy.
"""
import hashlib
from pathlib import Path
import numpy as np
try:
    from . import temporal as T
except ImportError:
    import temporal as T
RULE='SUP-12';SIDES='LR';PARTS=('foot','toes');PATCHES=('sole','heel','ball','toe')

def calibration(M,w):
    ref=(M.data.get('skeletons') or {}).get(w);need=set(s+n for s in SIDES for n in PARTS)
    if w not in M.skeleton or not isinstance(ref,dict) or not ref.get('path'):return None,'actor has no exact readable skeleton'
    root=M.base.resolve();rel=Path(ref['path']);p=root/rel
    if rel.is_absolute() or '..' in rel.parts or not p.resolve().is_relative_to(root):raise ValueError('unsafe calibrated foot skeleton path')
    q=root
    for x in rel.parts:
        q=q/x
        if q.is_symlink():raise ValueError('symlink calibrated foot skeleton path')
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ref.get('sha256'):raise ValueError('exact calibrated foot skeleton changed during support check')
    d=T.strict_json(raw);parts=d.get('parts') or {};env={k:parts.get(k,{}).get('material_envelope_evidence') for k in need};found={k for k,v in env.items() if v is not None}
    if not found:return False,'exact pinned rig has no calibrated full foot/toes material envelopes'
    if found!=need:raise ValueError('incomplete declared bilateral foot material calibration')
    offsets={j['name']:np.asarray(j['offset'],float) for j in d.get('joints',[])};width=float(parts['Lfoot']['radius'])*2
    for k,e in env.items():
        if not (type(e) is dict and set(e)=={'kind','source','sha256'} and e['kind'] in ('synthetic','calibration') and (e['kind']!='synthetic' or d.get('fixture') is True) and isinstance(e['source'],str) and e['source'].strip() and isinstance(e['sha256'],str) and len(e['sha256'])==64 and all(c in '0123456789abcdef' for c in e['sha256'])):raise ValueError('invalid exact material calibration evidence '+k)
        part=M.part(w,k);data=parts[k]
        if not part or part['joint']!=k[0]+('ankle' if k.endswith('foot') else 'ball') or part['axis']!=[data.get('a'),data.get('b')] or part['radius']!=data.get('radius') or not np.isfinite(np.asarray(part['axis'],float)).all() or np.linalg.norm(np.diff(part['axis'],axis=0))<1e-6:raise ValueError('calibrated material capsule geometry differs from actual rig '+k)
        a,b=np.asarray(part['axis'],float);r=part['radius'];side=k[0];toe=k.endswith('toes');plane=0. if toe else min(offsets[side+'heel'][1],offsets[side+'ball'][1]);z0=0. if toe else offsets[side+'heel'][2];z1=offsets[side+'toe'][2] if toe else offsets[side+'ball'][2]
        if abs(2*r-width)>2e-6 or abs(min(a[1],b[1])-r-plane)>2e-6 or max(abs(a[0]),abs(b[0]))>2e-6 or min(a[2],b[2])<min(z0,z1)-r or max(a[2],b[2])>max(z0,z1)+r:raise ValueError('calibrated material capsule contradicts exact sole plane and rig offsets '+k)
    return True,'exact pinned bilateral calibrated full foot/toes capsules'

def segment_distance(a,b,c,d):
    """Exact minimum between finite segments, batched in 2D or 3D."""
    u=b-a;v=d-c;w=a-c;dot=lambda x,y:np.sum(x*y,axis=-1);A=dot(u,u);B=dot(u,v);C=dot(v,v);D=dot(u,w);E=dot(v,w)
    def dist(s,t):return np.linalg.norm(w+s[...,None]*u-t[...,None]*v,axis=-1)
    z=np.zeros_like(A);o=np.ones_like(A);out=np.minimum.reduce([dist(z,np.clip(E/np.maximum(C,1e-30),0,1)),dist(o,np.clip((E+B)/np.maximum(C,1e-30),0,1)),dist(np.clip(-D/np.maximum(A,1e-30),0,1),z),dist(np.clip((B-D)/np.maximum(A,1e-30),0,1),o)])
    den=A*C-B*B;ss=(B*E-C*D)/np.maximum(den,1e-30);tt=(A*E-B*D)/np.maximum(den,1e-30);inside=(den>1e-20)&(ss>=0)&(ss<=1)&(tt>=0)&(tt<=1)
    return np.minimum(out,np.where(inside,dist(ss,tt),np.inf))

def patch_depth(p,q,hull):
    """Minimum positive planar SAT intersection depth; exact outlines."""
    p=hull(p);q=hull(q)
    if len(p)<3 or len(q)<3:return 0.
    e=np.vstack((np.roll(p,-1,axis=0)-p,np.roll(q,-1,axis=0)-q));n=np.column_stack((e[:,1],-e[:,0]));norm=np.linalg.norm(n,axis=1);n=n[norm>1e-10]/norm[norm>1e-10,None]
    if not len(n):return 0.
    u=p@n.T;v=q@n.T;over=np.minimum(u.max(0),v.max(0))-np.maximum(u.min(0),v.min(0));return max(0.,float(over.min()))

def common_pairs(M,K,w,hull):
    same=np.zeros(M.n,bool);all_l=np.zeros(M.n,bool);all_r=np.zeros(M.n,bool);depth=np.zeros(M.n);known=np.ones(M.n,bool);have={'L':False,'R':False}
    for surface in K.good:
        normal=np.asarray(surface.n,float);seed=np.eye(3)[int(np.argmin(abs(normal)))];e=np.cross(normal,seed);e/=np.linalg.norm(e);basis=np.column_stack((e,np.cross(normal,e)));up=surface.up(M)[:,1]>.3;rows={}
        for side in SIDES:
            for patch in PATCHES:
                k=(w,side+patch,surface.id);r=K.rows.get(k)
                if r is None:continue
                have[side]=True;known&=r['known'];mask=up&r['known']&K.down(w,side+patch,surface.id)&(r['on']>1e-12)&(r['normal_dot']<-1e-6)
                rows[side,patch]=(r,mask)
        l=np.zeros(M.n,bool);r=np.zeros(M.n,bool)
        for (side,p),(row,mask) in rows.items():
            if side=='L':l|=mask
            else:r|=mask
        all_l|=l;all_r|=r;same|=l&r
        if not (l&r).any():continue
        bounds={}
        for key,(row,mask) in rows.items():
            if mask.any():
                pts=row['points']@basis;bounds[key]=(pts.min(axis=1),pts.max(axis=1))
        for lp in PATCHES:
            if ('L',lp) not in bounds:continue
            l0,lm=rows['L',lp];lo,hi=bounds['L',lp]
            for rp in PATCHES:
                if ('R',rp) not in bounds:continue
                r0,rm=rows['R',rp];mask=lm&rm
                if not mask.any():continue
                rlo,rhi=bounds['R',rp];over=np.minimum(hi,rhi)-np.maximum(lo,rlo);possible=mask&(over>0.).all(axis=1)
                for i in np.flatnonzero(possible):depth[i]=max(depth[i],patch_depth(l0['outline'][int(i)]@basis,r0['outline'][int(i)]@basis,hull))
    if K.good and not all(have.values()):known[:]=False
    if not K.good and K.surfaces:known[:]=False
    return same,all_l&all_r&~same,depth,known

def measure(M,K,hull):
    out=[];exp='actual left/right foot material on common finite support does not overlap; same-foot patches are not compared';tol=max(1e-6,3*M.q)
    for w in M.actors:
        present=M.need[w].copy();same,different,depth,known=common_pairs(M,K,w,hull);same&=present;different&=present;unknown=present&~known
        calibrated,why=calibration(M,w);geometry_known=np.zeros(M.n,bool);gap=np.full(M.n,np.nan)
        if calibrated:
            ix=np.flatnonzero(same|different);axes={}
            for name in (s+n for s in SIDES for n in PARTS):
                part=M.part(w,name);joint=part['joint'];axes[name]=M.joint(w,joint)[ix,None]+np.einsum('nij,kj->nki',M.turn[w][joint][ix],np.asarray(part['axis']))
            geometry_known[ix]=np.logical_and.reduce([np.isfinite(a).all((1,2)) for a in axes.values()]);g=[]
            for l in PARTS:
                for r in PARTS:
                    p=axes['L'+l];q=axes['R'+r];g.append(segment_distance(p[:,0],p[:,1],q[:,0],q[:,1])-M.part(w,'L'+l)['radius']-M.part(w,'R'+r)['radius'])
            gap[ix]=np.min(g,axis=0)
        if not same.any():
            suspicious=different&(~geometry_known|(gap < -tol))
            unresolved=unknown|suspicious
            if unresolved.any():out.append(T.finding(M,RULE,'NEEDS REVIEW',w,exp,'incomplete material support scope or possible material overlap on different support planes; exact relationship not established',unresolved&known,unresolved,source='actual support and pinned material geometry'))
            else:
                f=T.finding(M,RULE,'NOT APPLICABLE',w,exp,'no simultaneous left/right measured contact on the same surface',same,same,source='actual finite support geometry');f['reason']=dict(type='nothing of this kind',text='no simultaneous left/right measured contact on the same finite support surface');out.append(f)
            continue
        if calibrated:
            ready=same&known&geometry_known;bad=ready&(gap < -tol);border=ready&~bad&((gap < tol)|(depth>0));ok=ready&~bad&~border
            if bad.any():out.append(T.finding(M,RULE,'FAIL',w,exp,f'{bad.sum()} native samples overlap; worst actual capsule penetration {max(0.,-float(gap[bad].min())):.6f} m; same-plane contact intersection depth {float(depth[bad].max()):.6f} m',bad,bad,source='actual FK calibrated bilateral foot/toes capsules and clipped same-surface contact polygons'))
            if ok.any():out.append(T.finding(M,RULE,'PASS',w,exp,f'{ok.sum()} native samples have measured separate bilateral material footprints; minimum actual capsule clearance {float(gap[ok].min()):.6f} m',ok,ok,source='actual pinned calibrated material geometry'))
            unresolved=(same&~ready)|border|unknown|(different&(~geometry_known|(gap < -tol)))
            if unresolved.any():out.append(T.finding(M,RULE,'NEEDS REVIEW',w,exp,'near-touch within native quantization, contact polygon/capsule disagreement, missing material geometry, or ambiguous different-support relationship',unresolved&known&geometry_known,unresolved,source='actual material support scope'))
        else:
            ready=same&known;overlap=ready&(depth>tol)
            if overlap.any():out.append(T.finding(M,RULE,'NEEDS REVIEW',w,exp,f'{overlap.sum()} native samples have overlapping declared support patches (depth {float(depth[overlap].max()):.6f} m) but full material calibration absent',overlap,overlap,source='measured declared support patches, uncalibrated material'))
            rest=ready&~overlap
            if rest.any():out.append(T.finding(M,RULE,'PASS',w,exp,why+'; measured legacy support patches do not overlap beyond quantization',rest,rest,kind='proxy',source='uncalibrated support patch proxy only'))
            missing=(same&~ready)|unknown|different
            if missing.any():out.append(T.finding(M,RULE,'NEEDS REVIEW',w,exp,'missing actual material/contact geometry',missing&known,missing,source='actual finite support scope'))
    return out
