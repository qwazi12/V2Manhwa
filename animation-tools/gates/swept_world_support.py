"""Finite world vs articulated body swept numeric geometry.

Exact registered static/moving polygons and independently closed convex
solids; no infinite floor or bounding-box penetration assumption. Check
the same shortest local-quaternion/linear-root interpolant as SWB, plus a
defined shortest world-object rigid interpolant. Model axial crossing
is a numerical failure; shell-only overlap, ordinary claimed contact,
unknown physical substep/material and possible boundary intersection
are held. No actual material/force/art/release authority.
"""
from pathlib import Path
import math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'character',ROOT/'gates'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from gates import swept_body as B,temporal as T
from gates.convex_solid import Solid
from character import skeleton as SK
from motion import worker as W
from grey3d.motion3_clock import MotionClock
RULES='swept-world-support-1';WORKER='gates/swept_world_support.py'
EPS=B.EPS;SINK=.001 # existing SUP-02 / MOV-01 threshold
AXIAL_MARGIN=SINK+EPS # numerical uncertainty band is HOLD, never permission
need=B.need
def dot(a,b):return B.dot(a,b)
def norm(a):return B.norm(a)
def safe_div(a,b):return np.divide(a,b,out=np.zeros_like(a,dtype=float),where=np.abs(b)>1e-15)

class Polygon:
    """Strict finite planar convex local geometry, consistent winding."""
    def __init__(self,d):
        self.id=d['id'];self.object=d['object'];P=np.asarray(d['local'],float)
        need(P.ndim==2 and P.shape[1]==3 and len(P)>=3 and np.isfinite(P).all(),'invalid finite polygon '+self.id)
        self.points=P;E=np.roll(P,-1,axis=0)-P
        Q=P-P[0];area=np.sum(np.cross(Q,np.roll(Q,-1,axis=0)),axis=0)/2
        need(norm(area)>1e-12 and np.all(norm(E)>1e-12),'zero/degenerate finite polygon '+self.id)
        self.n=area/norm(area);self.edges=np.cross(self.n,E);self.edges/=norm(self.edges)[:,None]
        # Existing support permits small serialization deviations; this
        # finer exact swept proof cannot infer an exact plane beyond its
        # numeric geometry tolerance. Caller declares that scope held.
        self.planar=bool(np.max(abs((P-P[0])@self.n))<=EPS)
        turns=np.cross(E,np.roll(E,-1,axis=0))@self.n
        need(np.all(turns>1e-12) and np.min(np.einsum('ijk,ik->ij',P[None,:,:]-P[:,None,:],self.edges))>=-EPS,'nonconvex or inconsistent finite polygon '+self.id)
    def height(self,p):return (np.asarray(p)-self.points[0])@self.n
    def inside(self,p):return np.min(np.stack([(p-a)@e for a,e in zip(self.points,self.edges)]),axis=0)
    def distance(self,a,b):
        """Exact finite segment-to-polygon distance: face projection at
        endpoints or plane intersection, and all finite edge segments."""
        h,k=self.height(a),self.height(b)
        da=self.inside(a-h[...,None]*self.n);db=self.inside(b-k[...,None]*self.n)
        u=safe_div(h,h-k);p=a+u[...,None]*(b-a)
        cross=(h*k<=0)&(np.abs(h-k)>1e-15)&(self.inside(p)>=-EPS)
        edges=[B.segdist(a,b,c,d) for c,d in zip(self.points,np.roll(self.points,-1,axis=0))]
        return np.minimum.reduce([np.where(da>=-EPS,abs(h),np.inf),np.where(db>=-EPS,abs(k),np.inf),np.where(cross,0.,np.inf),*edges])
    def axial(self,a,b):
        h,k=self.height(a),self.height(b);u=safe_div(h,h-k);p=a+u[...,None]*(b-a)
        return (((h>AXIAL_MARGIN)&(k< -AXIAL_MARGIN))|((k>AXIAL_MARGIN)&(h< -AXIAL_MARGIN)))&(self.inside(p)>EPS)
    def temporal(self,a,b,D):
        """IVT proof of a continuous axial point crossing. Exact endpoints
        opposite signed heights and BOTH endpoints farther from every
        finite boundary edge than the nearest-endpoint movement bound.
        Thus the entire projected path remains within the polygon."""
        h,k=self.height(a),self.height(b)
        return (((h>AXIAL_MARGIN)&(k< -AXIAL_MARGIN))|((k>AXIAL_MARGIN)&(h< -AXIAL_MARGIN)))&(np.minimum(self.inside(a),self.inside(b))>D/2+EPS)

class Convex:
    def __init__(self,faces):
        self.solid=Solid(faces);self.faces=faces;self.object=faces[0].object;self.id=self.object+'/closed-volume';self.vertices=self.solid.vertices
    def inside_segment(self,a,b,margin):
        o=self.solid;x=a@o.normals.T-o.offsets+margin;v=(b-a)@o.normals.T
        z=safe_div(-x,v);lo=np.maximum(0.,np.max(np.where(v< -1e-15,z,-np.inf),axis=-1));hi=np.minimum(1.,np.min(np.where(v>1e-15,z,np.inf),axis=-1))
        return ~np.any((abs(v)<=1e-15)&(x>0),axis=-1)&(lo<=hi)
    def distance(self,a,b):
        return np.where(self.inside_segment(a,b,0.),0.,np.minimum.reduce([f.distance(a,b) for f in self.faces]))
    def axial(self,a,b):return self.inside_segment(a,b,AXIAL_MARGIN)
    def temporal(self,a,b,D):return np.zeros(np.asarray(D).shape,dtype=bool)

class WorldObject:
    def __init__(self,d,n):
        self.id=d['id'];rows=d['transforms'];self.static=d['static'];need(type(self.static) is bool and len(rows)==(1 if self.static else n),'invalid exact native object transform roster')
        if not self.static and any('i' in q for q in rows):need(all(type(q.get('i')) is int and q['i']==i for i,q in enumerate(rows)),'native world transform tick missing')
        self.p=np.asarray([q['p'] for q in rows],float);self.q=np.asarray([q['q'] for q in rows],float)
        need(self.p.shape==(len(rows),3) and self.q.shape==(len(rows),4) and np.isfinite(self.p).all() and np.isfinite(self.q).all() and np.all(abs(norm(self.q)-1)<=T.QUATERNION),'foreign non-unit world transform')
        if self.static:self.p=np.broadcast_to(self.p,(n,3));self.q=np.broadcast_to(self.q,(n,4))
        self.R=T.matrices(self.q);self.translation=norm(np.diff(self.p,axis=0));self.angle=B.angle(self.q[:-1],self.q[1:])
    def into(self,P):
        return np.einsum('nij,nki->nkj',self.R,P-self.p[:,None])
    def at(self,i,t):
        if t==0:return self.p[i],self.R[i],self.q[i]
        if t==1:return self.p[i+1],self.R[i+1],self.q[i+1]
        a=self.q[i]/norm(self.q[i]);b=self.q[i+1]/norm(self.q[i+1]);cos=float(a@b)
        if cos<0:b=-b;cos=-cos
        h=math.acos(max(-1.,min(1.,cos)))
        if h<1e-9:q=(1-t)*a+t*b
        else:q=(math.sin((1-t)*h)*a+math.sin(t*h)*b)/math.sin(h)
        q=q/norm(q);return (1-t)*self.p[i]+t*self.p[i+1],SK.from_quaternion(q.tolist()),q
def into(point,R,p):return (point-p)@R
def relative_bound(x,y,pa,pb,translation,angle,actor):
    """Path length in moving object's local frame <= path of body point
    and object origin + shortest rotation angle times max relative distance.
    Applies to either capsule endpoint (taking maximum), including rotation
    and translation measured at all exact native ticks; no assumed straight
    interpolation of world joint positions."""
    L=np.maximum(norm(x-pa),norm(y-pb))+actor+translation
    return actor+translation+angle*L

def contact_scope(M,A,part,obj,faces):
    out={}
    for c in M.contacts:
        for u,v in ('ab','ba'):
            a,b=c[u],c[v]
            if a.get('actor')!=A.w or a.get('part')!=part or b.get('object')!=obj or b.get('surface') not in faces:continue
            patch=M.patch(A.w,a.get('patch'))
            need(patch and patch['part']==part,'invalid exact world contact patch scope')
            h=c['i']['hold'];need(type(h) is list and len(h)==2 and all(type(i) is int for i in h) and 0<=h[0]<=h[1]<M.n,'invalid source world contact interval')
            out[c['id']]=h
    return out
def radius_of(shape):return float(np.max(norm(shape.vertices if isinstance(shape,Convex) else shape.points)))

def pair(M,A,part,O,shape):
    X,r=A.parts[part];P=O.into(X);D=A.bounds[part];world_radius=radius_of(shape)
    W_bound=O.translation+O.angle*world_radius;total=D+W_bound
    localD=np.stack([relative_bound(X[:-1,j],X[1:,j],O.p[:-1],O.p[1:],O.translation,O.angle,D) for j in (0,1)],axis=1)
    use=A.use;both=use[:-1]&use[1:];possible=use[:-1]|use[1:]
    state=np.full(M.n-1,'ABSENT_ENDPOINT_SCOPE',dtype='<U48');state[possible&~both]='LIFECYCLE_BOUNDARY_HOLD'
    d=shape.distance(P[:,0],P[:,1]);ax=shape.axial(P[:,0],P[:,1])
    faces=[f.id for f in shape.faces] if isinstance(shape,Convex) else [shape.id]
    named=contact_scope(M,A,part,O.id,set(faces));witness=[]
    def ct(i):return sorted(k for k,(a,b) in named.items() if a<=i and i+1<=b)
    def fail(i,t,what):
        if len(witness)<8:witness.append(dict(i=int(i),fraction=t,kind=what,contact_ids=ct(i) if i<M.n-1 else []))
        return 'FINITE_AXIAL_CROSSING_FAIL'
    lo=np.minimum(d[:-1],d[1:])-total/2
    clear=both&(lo>r+EPS);state[clear]='CLEAR_FINITE_DEFINED_INTERPOLANT'
    # A witnessed axial penetration cannot be hidden by claimed contact,
    # although ordinary shell contact and uncertain clearance stay REVIEW.
    sample_bad=both&(ax[:-1]|ax[1:])
    temporal_bad=np.zeros(M.n-1,bool)
    if isinstance(shape,Polygon):
        temporal_bad=both&np.any(np.stack([shape.temporal(P[:-1,j],P[1:,j],localD[:,j]) for j in (0,1)]),axis=0)
    for i in np.flatnonzero(sample_bad|temporal_bad):
        state[i]=fail(i,0. if ax[i] else 1. if ax[i+1] else None,'SAMPLED_FINITE_AXIAL_INTERSECTION' if sample_bad[i] else 'CONTINUOUS_FINITE_POINT_CROSSING')
    active=np.flatnonzero(both&~clear&~sample_bad&~temporal_bad)
    def pose(i,t):
        a,_,points=A.exact(i,t);p,R,q=O.at(i,t);world=points[part]
        return a,p,q,world,into(world,R,p)
    def rec(i,t0,t1,depth):
        a,pa,qa,x,U=pose(i,t0);b,pb,qb,y,V=pose(i,t1)
        if shape.axial(*U):return fail(i,t0,'SUBSTEP_FINITE_AXIAL_INTERSECTION')
        if shape.axial(*V):return fail(i,t1,'SUBSTEP_FINITE_AXIAL_INTERSECTION')
        B0=B.path_bound(A.sk.offset,a,b,A.sk.parts[part]);T0=float(norm(pa-pb));theta=float(B.angle(qa,qb));WB=T0+theta*world_radius
        RD=[relative_bound(x[j],y[j],pa,pb,T0,theta,B0) for j in (0,1)]
        if any(shape.temporal(U[j],V[j],RD[j]) for j in (0,1)):return fail(i,None,'CONTINUOUS_FINITE_POINT_CROSSING_SUBINTERVAL')
        d0,d1=float(shape.distance(*U)),float(shape.distance(*V));gap=min(d0,d1)-(B0+WB)/2
        if gap>r+EPS:return 'CLEAR_FINITE_DEFINED_INTERPOLANT'
        # If axis is separated from finite geometry but shell proxy is
        # not, independently classify that unresolved shell without wasting
        # recursive evaluations, not as actual physical penetration.
        if gap>EPS and min(d0,d1)<r-EPS:return 'CONTACT_PROXY_HOLD' if ct(i) else 'WORLD_SHELL_PROXY_HOLD'
        if isinstance(shape,Polygon):
            h=np.r_[shape.height(U),shape.height(V)];pad=max(RD)/2
            if min(h)-pad>=-SINK or max(h)+pad<=SINK:
                return 'CONTACT_PROXY_HOLD' if ct(i) else 'WORLD_SHELL_PROXY_HOLD' if min(d0,d1)<r+EPS else 'FINITE_SWEEP_BOUND_HOLD'
        if depth>=B.MAX_DEPTH:return 'CONTACT_PROXY_HOLD' if ct(i) else 'FINITE_SWEEP_BOUND_HOLD'
        mid=(t0+t1)/2;c=rec(i,t0,mid,depth+1)
        if c=='FINITE_AXIAL_CROSSING_FAIL':return c
        d=rec(i,mid,t1,depth+1)
        if d=='FINITE_AXIAL_CROSSING_FAIL':return d
        if c==d:return c
        if c=='CLEAR_FINITE_DEFINED_INTERPOLANT':return d
        if d=='CLEAR_FINITE_DEFINED_INTERPOLANT':return c
        return 'FINITE_SWEEP_BOUND_HOLD'
    for i in active:
        i=int(i)
        if lo[i]>EPS and min(d[i:i+2])<r-EPS:
            state[i]='CONTACT_PROXY_HOLD' if ct(i) else 'WORLD_SHELL_PROXY_HOLD';continue
        # Vectorized safe axial sign bound for a simple support plane. Valid
        # for feet planted on it; shell still explicitly held.
        if isinstance(shape,Polygon):
            h=shape.height(P[i:i+2]);delta=max(localD[i])/2
            if np.min(h)-delta>=-SINK or np.max(h)+delta<=SINK:
                state[i]='CONTACT_PROXY_HOLD' if ct(i) else 'WORLD_SHELL_PROXY_HOLD' if min(d[i:i+2])<r+EPS else 'FINITE_SWEEP_BOUND_HOLD';continue
        state[i]=rec(i,0.,1.,0)
    isolated=np.flatnonzero(use&~np.r_[both,False]&~np.r_[False,both])
    for i in isolated:
        if ax[i]:fail(i,0.,'ISOLATED_NATIVE_FINITE_AXIAL_INTERSECTION')
    return dict(actor=A.w,part=part,geometry=shape.id,object=O.id,kind='closed-volume' if isinstance(shape,Convex) else 'finite-plane',contact_scope=named,intervals=B.ranges(state),isolated_native_ticks=isolated.tolist(),failed=bool(witness),witness=witness,held=bool(isolated.size) or bool(np.any((state!='ABSENT_ENDPOINT_SCOPE')&(state!='CLEAR_FINITE_DEFINED_INTERPOLANT')&(state!='FINITE_AXIAL_CROSSING_FAIL'))))

def geometry(M):
    objects={d['id']:WorldObject(d,M.n) for d in M.data['objects']}
    by={};unknown=[]
    for d in M.surfaces:
        need(d['object'] in objects,'finite geometry object missing')
        q=Polygon(d);by.setdefault(q.object,[]).append(q)
    required={n for n,q in M.data.get('things',{}).items() if q.get('geometry')=='closed-convex'}
    for c in M.contacts:
        if c.get('mode')=='grip':
            for a,b in ('ab','ba'):
                if 'actor' in c[a] and c[b].get('object') in M.data.get('things',{}):required.add(c[b]['object'])
    need(required<=set(by),'required native closed world geometry absent')
    out=[]
    for oid,o in objects.items():
        polys=by.get(oid,[])
        if not polys:unknown.append(oid+'/no-finite-surface');continue
        if not all(p.planar for p in polys):
            # Exact geometric path cannot be measured from an approximate
            # nonplanar polygon. An independently required closed volume
            # with a nonplanar face fails its own geometry contract.
            if oid in required:raise ValueError('required closed world geometry nonplanar '+oid)
            unknown.extend(p.id+'/nonplanar' for p in polys if not p.planar)
            polys=[p for p in polys if p.planar]
            for p in polys:out.append((o,p))
            continue
        try:
            solid=Convex(polys)
            out.append((o,solid))
        except (ValueError,ArithmeticError):
            need(oid not in required,'required closed convex world boundary is not independently valid '+oid)
            out.extend((o,p) for p in polys)
    return out,unknown

def derive(data,base):
    M=T.Motion(data,base);cl=MotionClock.from_motion(M.data);cl.require_ticks(M.samples)
    need(cl.samples_n==M.n and set(M.actors)==set(M.data['skeletons'])==set(M.data['presence']) and not any(x['verdict']=='FAIL' for x in T.timeline(M)),'actual native timeline/lifecycle invalid')
    need(not M.skeleton_problem,'actual exact native rigs unavailable')
    actors={}
    for w in M.actors:
        raw=(Path(base)/M.data['skeletons'][w]['path']).read_bytes();need(W.sha(raw)==M.data['skeletons'][w]['sha256'],'native skeleton bytes changed')
        actors[w]=B.Actor(M,w,SK.Skeleton(W.exact_json(raw,'actual swept world rig')))
    shapes,unknown=geometry(M)
    rows=[pair(M,a,p,o,s) for a in actors.values() for p in sorted(a.parts) for o,s in shapes]
    return dict(format=RULES,motion_sha256=W.sha(W.canon(M.data)),native_samples=M.n,body_interpolant='SHORTEST_LOCAL_QUATERNION_LINEAR_ROOT_DEFINED_MODEL_ONLY',world_interpolant='SHORTEST_RIGID_OBJECT_QUATERNION_LINEAR_ORIGIN_DEFINED_MODEL_ONLY',rows=rows,unknown_geometry=unknown,physical_continuous_motion_approved=False,material_collision_approved=False,production_release=False)

def check(data,base):
    def row(r,v,why,units,required,kind='measured'):
        return dict(rule=r,verdict=v,entity='all',unit='item',shot='all',units=units,missing_units=[i for i in required if i not in units],observed=why,expected='exact finite world geometry and native articulated model sweep, no indefinite plane or material/force waiver',evidence=dict(kind=kind,source='actual native rigid FK/capsule model and registered finite convex geometry over defined interpolant',checker=WORKER,checker_version=RULES))
    try:
        d=derive(data,base);units=[q['actor']+'/'+q['part']+'|'+q['object']+'|'+q['geometry'] for q in d['rows']];need(len(set(units))==len(units),'duplicate finite world pair scope')
        bad=[q for q in d['rows'] if q['failed']];held=[q for q in d['rows'] if q['held']]
        counts={}
        for q in d['rows']:
            for k,sp in q['intervals'].items():counts[k]=counts.get(k,0)+sum(b-a+1 for a,b in sp)
        result=[row('SWW-01','FAIL' if bad else 'PASS' if units else 'NEEDS REVIEW',('finite axial model crossing '+str([(q['actor'],q['part'],q['geometry'],q['witness']) for q in bad[:3]]))[:1000] if bad else 'exact '+str(len(units))+' finite articulated world pair intervals independently classified',units,units or ['finite-geometry'])]
        result[0].update(scope_sha256=W.sha(W.canon(d)),native_interval_start_i=[0,d['native_samples']-1],pair_count=len(units),categories=counts,failed_pair_count=len(bad),held_pair_count=len(held),unknown_geometry=d['unknown_geometry'])
        result.append(row('SWW-02','NEEDS REVIEW','actual physical/material continuous clearance, finite source geometry and unresolved contact envelope review owed; '+str(len(held))+' pair(s) held plus '+str(len(d['unknown_geometry']))+' unknown geometry region(s)',[],['physical-continuous-path','calibrated-body-world-material'],kind='declared'))
        return result
    except (Exception,SystemExit) as exc:return [row('SWW-01','FAIL',str(exc),[],['exact-native-world-sweep'])]
def gate(c):
    import bodies
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']=='motion','wrong exact motion scope')
        raw=c.file.read_bytes();need(W.sha(raw)==a['sha256'],'stale actual motion bytes')
        d=W.exact_json(raw,'native world sweep');wanted={r['sha256'] for r in d['skeletons'].values()}
        direct=[r for r in a['parents'] if c.m.d['artifacts'][r['id']]['kind']=='skeleton']
        need(len(direct)==len(wanted) and set(bodies.by_sha(c,'skeleton'))==wanted,'missing, foreign, duplicate or guard-only source rig')
    except (Exception,SystemExit) as exc:
        return [dict(rule='SWW-01',verdict='FAIL',entity=c.id,unit='item',shot='all',units=[],missing_units=['exact-direct-motion-rig'],observed=str(exc),expected='exact current selected motion and rig geometry',evidence=dict(kind='measured',source='registered native direct geometry roles',checker=WORKER,checker_version=RULES))]
    return bodies.after_the_clock(check,REGISTRY)(c)
REGISTRY=[dict(id=i,family='swept-world-support',purpose=p,applies_to=['studio'],inputs=['motion-3','skeleton-1'],unit='item',tolerance='exact finite convex plane/volume and summed rigid ancestor/transform arc bound; existing 1mm support sinking plus 1e-4m model uncertainty; bounded uncertain scope HOLD',tolerance_source='SUP-02 MOV-01 and actual registered metric rigid geometry',department='motion',severity='blocking',checker=WORKER+':gate',controls=['swept_world_support:test_actual_two_source_native_world_scopes','swept_world_support:test_finite_plane_between_tick_crossing_and_upper_floor','swept_world_support:test_moving_closed_volume_between_ticks','swept_world_support:test_registered_gate_exact_source_rig_and_scope'],faults=['swept_world_support:test_finite_plane_between_tick_crossing_and_upper_floor','swept_world_support:test_moving_closed_volume_between_ticks','swept_world_support:test_finite_geometry_unknown_and_contact_no_waiver','swept_world_support:test_registered_gate_exact_source_rig_and_scope']) for i,p in [('SWW-01','exact swept finite model axial crossings and classification'),('SWW-02','independent actual physical/material world clearance still held')]]

REGISTRY[1].update(purpose='independently calibrated continuous disjoint outer material clearance only; unresolved contact/force/path held',checker='world/swept_clearance_authority.py:authority_gate',controls=['swept_clearance_authority:test_two_actual_native_source_calibrated_numeric_scopes','swept_clearance_authority:test_exact_disjoint_positive_and_contact_negative'],faults=['swept_clearance_authority:test_calibration_expansion_cannot_create_clearance','swept_clearance_authority:test_actual_registered_no_source_and_model_fail_never_waived','swept_clearance_authority:test_exact_disjoint_positive_and_contact_negative'])
