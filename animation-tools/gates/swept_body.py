"""Conservative swept native articulated capsule-model collision check.

Checks the defined shortest local-quaternion + linear root interpolant, not
an unsupplied physical substep path. Every co-present part pair is owed.
Capsule radii approximate design widths; shell overlap is a model review,
not proven material interpenetration. A definite non-attachment axial
intersection is a numerical model failure; intent never waives it.
"""
from itertools import combinations
from pathlib import Path
import math,sys
from collections import OrderedDict
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT/'character') not in sys.path:sys.path.insert(0,str(ROOT/'character'))
from character import skeleton as SK
from gates import temporal as T
from grey3d.motion3_clock import MotionClock
from motion import worker as W
RULES='swept-body-collision-1';WORKER='gates/swept_body.py'
EPS=1e-4 # existing articulated_collision.EPS (m), numerical model tolerance
MAX_DEPTH=3 # finite adaptive proof budget, exhaustion is HOLD
MAX_CACHE=4096 # bounded memoization only; changes no classifications
def need(test,msg):
    if not test:raise ValueError(msg)
def dot(a,b):return np.einsum('...i,...i->...',a,b)
def norm(a):return np.sqrt(np.maximum(0,dot(a,a)))
def segdist(a,b,c,d):
    """Minimum exact finite segment distance, batched; constrained edges
    plus interior stationary point. Degenerate/parallel segments supported."""
    u=b-a;v=d-c;w=a-c;A=dot(u,u);B=dot(u,v);C=dot(v,v);D=dot(u,w);E=dot(v,w);den=A*C-B*B
    def div(x,y):return np.divide(x,y,out=np.zeros_like(x,dtype=float),where=y>1e-30)
    def f(s,t):return norm(w+np.asarray(s)[...,None]*u-np.asarray(t)[...,None]*v)
    clip=lambda x:np.clip(x,0.,1.)
    edges=[f(0.,clip(div(E,C))),f(1.,clip(div(E+B,C))),f(clip(div(-D,A)),0.),f(clip(div(B-D,A)),1.)]
    s=div(B*E-C*D,den);t=div(A*E-B*D,den)
    inside=(den>1e-30)&(0<=s)&(s<=1)&(0<=t)&(t<=1)
    return np.minimum(np.minimum.reduce(edges),np.where(inside,f(s,t),np.inf))
def angle(q,r):
    # shortest quaternion path, both signs equivalent; antipodal sign is not motion
    a=q/np.maximum(norm(q)[...,None],1e-30);b=r/np.maximum(norm(r)[...,None],1e-30)
    return 2*np.arccos(np.clip(abs(dot(a,b)),0.,1.))
def quaternion(a,b):
    a=np.asarray(a,float);b=np.asarray(b,float);a/=np.linalg.norm(a);b/=np.linalg.norm(b)
    if a@b<0:b=-b
    q=a+b;n=np.linalg.norm(q);need(n>1e-12,'undefined native quaternion midpoint')
    return (q/n).tolist()
def midpoint(a,b):
    need(set(a['local'])==set(b['local']),'native local rotation roster differs')
    return dict(root=dict(p=((np.asarray(a['root']['p'])+np.asarray(b['root']['p']))/2).tolist(),q=quaternion(a['root']['q'],b['root']['q'])),local={j:quaternion(a['local'][j],b['local'][j]) for j in a['local']})
def path_bound(offset,a,b,part):
    f=part['frame'];length=max(float(norm(np.asarray(part[k]))) for k in ('a','b'))
    d=float(norm(np.asarray(a['root']['p'])-np.asarray(b['root']['p'])))
    while f!='pelvis':
        d+=float(angle(np.asarray(a['local'][f]),np.asarray(b['local'][f])))*length
        length+=float(norm(offset[f]));f=SK.PARENT[f]
    return d+float(angle(np.asarray(a['root']['q']),np.asarray(b['root']['q'])))*length

def scope_attachments(sk,p,q):
    """Exact canonical shared socket identities only, not exempt pairs.
    The same hand/finger or torso adjacency is not an entire-part waiver."""
    rest={}
    for j in SK.JOINTS:
        par=SK.PARENT[j];rest[j]=sk.offset[j]+(rest[par] if par else 0.)
    def ends(n):
        a=sk.parts[n];out=set()
        for k in ('a','b'):
            hits=[j for j,x in rest.items() if norm(x-rest[a['frame']]-np.asarray(a[k]))<=EPS]
            if len(hits)==1:out.add(hits[0])
        return out
    anchors=ends(p)&ends(q)
    for side in 'LR':
        names={p,q}
        if names=={'torso',side+'upperarm'}:anchors.add(side+'shoulder')
        if names=={'pelvis',side+'thigh'}:anchors.add(side+'hip')
        if side+'hand' in names:
            n=next(iter(names-{side+'hand'}))
            if n in {side+x+'1' for x in SK.FINGERS}:anchors.add(n)
    return tuple(sorted(anchors))
def outside_sphere(a,b,z,r):
    """Exact finite centreline pieces outside a local attachment sphere."""
    u=b-a;w=a-z;A=float(u@u);B=float(u@w);C=float(w@w-r*r)
    if A<=1e-24:return [(a,b)] if C>EPS*EPS else []
    disc=B*B-A*C
    if disc<=0:return [(a,b)] if C>0 or float((b-z)@(b-z))>r*r else []
    l=(-B-math.sqrt(disc))/A;h=(-B+math.sqrt(disc))/A
    out=[]
    if l>0:out.append((a,a+min(1.,l)*u))
    if h<1:out.append((a+max(0.,h)*u,b))
    return out

def core_outside_attachment(a,b,z,w,anchors,radius):
    # A shared socket only explains a core intersection in its actual
    # local sphere. Any axial intersection outside ALL such spheres fails.
    pieces=[(a,b)]
    for x in anchors:pieces=[v for p,q in pieces for v in outside_sphere(p,q,x,radius)]
    if any(segdist(p,q,z,w)<=EPS for p,q in pieces):return True
    pieces=[(z,w)]
    for x in anchors:pieces=[v for p,q in pieces for v in outside_sphere(p,q,x,radius)]
    return any(segdist(a,b,p,q)<=EPS for p,q in pieces)

class Actor:
    def __init__(self,M,w,sk):
        self.w=w;self.sk=sk;self.use=M.need[w];self.rows=[r['actors'].get(w) for r in M.samples];need(np.array_equal(self.use,M.there[w]),'native actor presence differs '+w)
        self.J={};self.F=M.turn[w];self.J['pelvis']=M.root[w]
        for j in SK.JOINTS[1:]:
            par=SK.PARENT[j];self.J[j]=self.J[par]+np.einsum('nij,j->ni',self.F[par],sk.offset[j])
        for j in SK.JOINTS:
            a=self.J[j][self.use];b=M.joint(w,j)[self.use];need(np.isfinite(a).all() and np.isfinite(b).all() and (not len(a) or np.max(norm(a-b))<=T.AGREE),'actual native FK/joint mismatch '+w+'/'+j)
        self.parts={};self.bounds={}
        def q(j):
            return np.asarray([(r['root']['q'] if j=='pelvis' else r['local'][j]) if r is not None else [1,0,0,0] for r in self.rows],float)
        angles={j:angle(q(j)[:-1],q(j)[1:]) for j in ('pelvis',*T.TURNING)}
        root_d=norm(np.diff(M.root[w],axis=0))
        for n,p in sk.parts.items():
            f=p['frame'];r=float(p['radius']);need(f in self.F and r>0,'invalid exact capsule part')
            self.parts[n]=(np.stack([self.J[f]+np.einsum('nij,j->ni',self.F[f],np.asarray(p[k])) for k in ('a','b')],axis=1),r)
            length=max(float(norm(np.asarray(p[k]))) for k in ('a','b'));d=root_d.copy()
            while f!='pelvis':
                d+=angles[f]*length;length+=float(norm(sk.offset[f]));f=SK.PARENT[f]
            self.bounds[n]=d+angles['pelvis']*length
        self.cache=OrderedDict()
    def exact(self,i,t):
        if t==0:return self.rows[i],{j:p[i] for j,p in self.J.items()},{n:p[i] for n,(p,r) in self.parts.items()}
        if t==1:return self.rows[i+1],{j:p[i+1] for j,p in self.J.items()},{n:p[i+1] for n,(p,r) in self.parts.items()}
        key=(i,t)
        if key not in self.cache:
            # Dyadic midpoint on exactly the same shortest quaternion arc.
            # float dyadic fraction is exact. No alternate authored trajectory.
            k=round(t*(2**MAX_DEPTH));lo,hi=0,2**MAX_DEPTH
            a,b=self.rows[i],self.rows[i+1]
            while True:
                mid=(lo+hi)//2;m=midpoint(a,b)
                if mid==k:break
                if k<mid:b=m;hi=mid
                else:a=m;lo=mid
            J,F=self.sk.fk_local(m['root'],m['local'],frames=True)
            self.cache[key]=(m,J,{n:np.asarray([J[p['frame']]+F[p['frame']]@np.asarray(p[e]) for e in ('a','b')]) for n,p in self.sk.parts.items()})
            if len(self.cache)>MAX_CACHE:self.cache.popitem(last=False)
        self.cache.move_to_end(key)
        return self.cache[key]

def rigid_trim(A,p,anchor,radius):
    """Trim only a geometrically exact rigid attached end. Child offset
    or own frame origin is fixed in the part's frame for every interpolant
    pose. No approximation to a moving nonrigid joint.
    Return None for unsupported attachment, or empty distal segment.
    """
    g=A.sk.parts[p];f=g['frame']
    if anchor==f:z=np.zeros(3)
    elif SK.PARENT[anchor]==f:z=A.sk.offset[anchor]
    else:return None
    ends=[np.asarray(g[k]) for k in ('a','b')]
    match=[i for i,x in enumerate(ends) if norm(x-z)<=1e-9]
    if len(match)!=1:return None
    e=match[0];length=float(norm(ends[1-e]-ends[e]))
    if length<=radius:return False
    points=A.parts[p][0];a,b=points[:,e],points[:,1-e]
    return np.stack([a+(radius/length)*(b-a),b],axis=1)

def rigid_attachment_distal_bound(A,p,B,q,anchors,R,D):
    if len(anchors)!=1 or A is not B:return None
    anchor=anchors[0];x=rigid_trim(A,p,anchor,R+EPS);y=rigid_trim(B,q,anchor,R+EPS)
    if x is None or y is None:return None
    gaps=[]
    if x is not False:
        b=B.parts[q][0];gaps.append(segdist(x[:,0],x[:,1],b[:,0],b[:,1]))
    if y is not False:
        a=A.parts[p][0];gaps.append(segdist(a[:,0],a[:,1],y[:,0],y[:,1]))
    if not gaps:return np.ones(len(D),bool)
    d=np.minimum.reduce(gaps)
    # Clipping endpoints are fixed local convex combinations: their
    # ancestor arc bound cannot exceed the original full segment bound.
    return np.minimum(d[:-1],d[1:])-D>EPS

def contacts(M,A,B):
    """Only actual named exact part/patch records, full hold spanning interval.
    Scope never authorizes penetration or suppresses a failed axial check."""
    out={}
    for c in M.contacts:
        a,b=c['a'],c['b']
        if 'actor' not in a or 'actor' not in b:continue
        key=tuple(sorted(((a['actor'],a.get('part')),(b['actor'],b.get('part')))))
        if key!=tuple(sorted((A,B))):continue
        for e in (a,b):
            p=M.patch(e['actor'],e.get('patch'));need(p and p['part']==e.get('part'),'contact patch cannot exempt wrong exact anatomy')
        h=c['i']['hold'];need(type(h) is list and len(h)==2 and all(type(i) is int for i in h),'invalid contact hold interval')
        out[c['id']]=h
    return out

def ranges(state):
    out={}
    for k in sorted(set(state)):
        out[k]=[list(x) for x in T.runs(np.asarray(state)==k)]
    return out

def check_pair(M,A,p,B,q):
    x,r=A.parts[p];y,s=B.parts[q];R=r+s
    use=A.use&B.use;both=use[:-1]&use[1:]
    # Opposing enter/leave at adjacent samples also have an unmeasured
    # potential co-presence boundary, even if no sampled tick is co-present.
    possible=(A.use[:-1]|A.use[1:])&(B.use[:-1]|B.use[1:]);transition=possible&~both;n=M.n-1
    witness=[];state=np.full(n,'ABSENT_ENDPOINT_SCOPE',dtype='<U48');state[transition]='LIFECYCLE_BOUNDARY_HOLD'
    anchors=scope_attachments(A.sk,p,q) if A is B else ();named=contacts(M,(A.w,p),(B.w,q))
    d=segdist(x[:,0],x[:,1],y[:,0],y[:,1]);D=(A.bounds[p]+B.bounds[q])/2
    # For every interpolated point, the nearest sampled endpoint can move
    # at most half the full summed ancestor arc + translation bound. Exact
    # capsule distance is 1-Lipschitz under each segment Hausdorff movement.
    lo=np.minimum(d[:-1],d[1:])-D
    clear=both&(lo>R+EPS);state[clear]='CLEAR_DEFINED_INTERPOLANT'
    structural=rigid_attachment_distal_bound(A,p,B,q,anchors,R,D)
    if structural is not None:
        # Independently proven distal core separation; common joint shell
        # remains declared HOLD, never classified clear.
        attached=both&~clear&structural;state[attached]='ATTACHMENT_PROXY_HOLD'
    else:attached=np.zeros(n,bool)
    active=np.flatnonzero(both&~clear&~attached)
    def rec(i,t0,t1,depth):
        ra,JA,xa=A.exact(i,t0);rb,JB,xb=B.exact(i,t0);za,ZA,ya=A.exact(i,t1);zb,ZB,yb=B.exact(i,t1)
        l=xa[p];r0=xb[q];h=ya[p];r1=yb[q]
        d0=float(segdist(*l,*r0));d1=float(segdist(*h,*r1))
        # Exact contact/adjacency scoped at measured points; no blanket ignore.
        touch=sorted(c for c,(a,b) in named.items() if a<=i and i+1<=b)
        for t,j,k,v in ((t0,JA,(l,r0),d0),(t1,ZA,(h,r1),d1)):
            if v<=EPS:
                if not anchors or core_outside_attachment(*k[0],*k[1],[j[a] for a in anchors],R):
                    return ('AXIAL_INTERSECTION_FAIL',dict(i=i,fraction=t,axis_gap_m=v,contact_ids=touch,attachment_joints=anchors))
        disp=(path_bound(A.sk.offset,ra,za,A.sk.parts[p])+path_bound(B.sk.offset,rb,zb,B.sk.parts[q]))/2
        gap=min(d0,d1)-disp
        if gap>R+EPS:return ('CLEAR_DEFINED_INTERPOLANT',None)
        # A measured shell overlap is not a calibrated material collision;
        # if the core is independently separated then no deeper subdivision
        # can turn that shell observation into verified material.
        if min(d0,d1)<R-EPS and gap>EPS:return ('CONTACT_PROXY_HOLD' if touch else 'SHELL_PROXY_OVERLAP_HOLD',None)
        # Exact shared socket overlap must still review distal crossing; all
        # unresolved interpolation remains HOLD even if it is ordinary anatomy.
        if anchors and min(d0,d1)<=EPS and depth>=1:return ('ATTACHMENT_PROXY_HOLD',None)
        if depth>=MAX_DEPTH:
            return ('CONTACT_PROXY_HOLD' if touch and min(d0,d1)<R+EPS else 'ATTACHMENT_PROXY_HOLD' if anchors else 'SWEEP_BOUND_UNRESOLVED',None)
        mid=(t0+t1)/2;v1,w1=rec(i,t0,mid,depth+1)
        if v1=='AXIAL_INTERSECTION_FAIL':return v1,w1
        v2,w2=rec(i,mid,t1,depth+1)
        if v2=='AXIAL_INTERSECTION_FAIL':return v2,w2
        if v1==v2:return v1,None
        if v1=='CLEAR_DEFINED_INTERPOLANT':return v2,None
        if v2=='CLEAR_DEFINED_INTERPOLANT':return v1,None
        return 'SWEEP_BOUND_UNRESOLVED',None
    for i in active:
        i=int(i)
        # Self adjacency cannot be passed as clear from intentional contact.
        # Exact endpoint samples are checked for an axial collapse first.
        if lo[i]>EPS and min(d[i:i+2])<R-EPS:
            z=[k for k,(a,b) in named.items() if a<=i and i+1<=b];state[i]='CONTACT_PROXY_HOLD' if z else 'SHELL_PROXY_OVERLAP_HOLD';continue
        v,w=rec(i,0.,1.,0);state[i]=v
        if w and len(witness)<8:witness.append(w)
    # Isolated present tick at lifecycle boundary still needs sampled scope.
    isolated=np.flatnonzero(use&~np.r_[both,False]&~np.r_[False,both])
    for i in isolated:
        if d[i]<=EPS:
            if not anchors or core_outside_attachment(*x[i],*y[i],[A.J[a][i] for a in anchors],R):
                witness.append(dict(i=int(i),fraction=0.,axis_gap_m=float(d[i]),contact_ids=[],attachment_joints=anchors))
    return dict(parts=[A.w+'/'+p,B.w+'/'+q],attachment_joints=anchors,contacts=named,intervals=ranges(state),isolated_ticks=isolated.tolist(),axial_witness=witness,failed=bool(witness),held=bool(isolated.size) or bool(np.any((state!='ABSENT_ENDPOINT_SCOPE')&(state!='CLEAR_DEFINED_INTERPOLANT')&(state!='AXIAL_INTERSECTION_FAIL'))))

def derive(data,base):
    M=T.Motion(data,base);cl=MotionClock.from_motion(M.data);cl.require_ticks(M.samples);need(cl.samples_n==M.n and set(M.actors)==set(M.data['skeletons'])==set(M.data['presence']),'incomplete native collision actor scope')
    need(not any(x['verdict']=='FAIL' for x in T.timeline(M)),'actual native timeline/presence invalid')
    need(not M.skeleton_problem,'actual exact skeleton binding unavailable '+str(M.skeleton_problem))
    actors={}
    for w in M.actors:
        path=Path(base)/M.data['skeletons'][w]['path'];raw=path.read_bytes();need(W.sha(raw)==M.data['skeletons'][w]['sha256'],'changed exact rig')
        actors[w]=Actor(M,w,SK.Skeleton(W.exact_json(raw,'exact native collision rig')))
    allparts=[(a,p) for a in actors.values() for p in sorted(a.parts)]
    pairs=[check_pair(M,a,p,b,q) for (a,p),(b,q) in combinations(allparts,2)]
    return dict(format=RULES,motion_sha256=W.sha(W.canon(M.data)),native_samples=M.n,interpolant='SHORTEST_LOCAL_QUATERNION_LINEAR_ROOT_DEFINED_MODEL_ONLY',pairs=pairs,physical_continuous_motion_approved=False,material_collision_approved=False,production_release=False)

def check(data,base):
    """Actual independent numeric gate callback for BND.checked_motion.
    Register as separate motion gate, never replace support/temporal/grasp."""
    def row(rule,v,why,units,required,kind='measured'):
        # bodies.checked_motion shapes current artifact evidence independently.
        return dict(rule=rule,verdict=v,entity='all',unit='item',shot='all',units=units,missing_units=[x for x in required if x not in units],observed=why,expected='complete native articulated pairwise swept proxy evidence, intentional contact not a waiver',evidence=dict(kind=kind,source='exact current native rigid FK/local capsule model; physical path and calibrated material unproved',checker=WORKER,checker_version=RULES))
    try:
        d=derive(data,base);ids=['|'.join(q['parts']) for q in d['pairs']];bad=[q for q in d['pairs'] if q['failed']];held=[q for q in d['pairs'] if q['held']]
        category={}
        for q in d['pairs']:
            for k,segments in q['intervals'].items():category[k]=category.get(k,0)+sum(b-a+1 for a,b in segments)
        out=[row('SWB-01','FAIL' if bad else 'PASS',('defined-model nonattachment axial intersection '+str([(x['parts'],x['axial_witness']) for x in bad[:3]]))[:1000] if bad else 'all '+str(len(ids))+' exact actor/part pair native intervals independently classified',ids,ids)]
        out[0].update(swept_scope_sha256=W.sha(W.canon(d)),native_interval_start_i=[0,d['native_samples']-1],native_interval_convention='half-open start tick roster: each i denotes i to i+1; pair range lists are inclusive start ticks',interval_categories=category,pair_count=len(ids),failed_pair_count=len(bad),held_pair_count=len(held))
        out.append(row('SWB-02','NEEDS REVIEW','actual between-tick physical path and material envelopes unproved; '+str(len(held))+' proxy/lifecycle/boundary pairs additionally held',[],['actual-continuous-path','calibrated-material-contact'],kind='declared'))
        return out
    except (Exception,SystemExit) as e:return [row('SWB-01','FAIL',str(e),[],['exact-native-sweep'])]
def gate(c):
    # gateset imports top-level bodies/temporal as the established module
    # instances; reuse same current checker cache and exact rig scope.
    import bodies
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']=='motion','wrong swept native movement kind')
        raw=c.file.read_bytes();need(W.sha(raw)==a['sha256'],'current exact native bytes changed')
        d=W.exact_json(raw,'actual registered swept native motion');want={q['sha256'] for q in d['skeletons'].values()}
        direct=[q for q in a['parents'] if c.m.d['artifacts'][q['id']]['kind']=='skeleton']
        need(len(direct)==len(want) and set(bodies.by_sha(c,'skeleton'))==want,'missing, duplicate, foreign or guard-only native rig')
    except (Exception,SystemExit) as exc:
        return [dict(rule='SWB-01',verdict='FAIL',entity=c.id,unit='item',shot='all',units=[],missing_units=['exact-native-rigs'],observed=str(exc),expected='actual exact directly selected native skeleton roster',evidence=dict(kind='measured',source='current exact native bytes and directly selected rig scope',checker=WORKER,checker_version=RULES))]
    return bodies.after_the_clock(check,REGISTRY)(c)
REGISTRY=[dict(id=i,family='swept-body',purpose=p,applies_to=['studio'],inputs=['motion-3','skeleton-1'],unit='item',tolerance='exact conservative ancestor arc and finite capsule distance; 1e-4m numeric geometric tolerance; bounded adaptive proof exhaustion HOLD',tolerance_source='existing articulated-collision numerical tolerance and exact local rigid geometry',department='motion',severity='blocking',checker=WORKER+':gate',controls=['swept_body:test_actual_two_native_controls','swept_body:test_between_tick_model_crossing','swept_body:test_actual_two_actor_source_native','swept_body:test_registered_gate_exact_direct_rig_and_scope'],faults=['swept_body:test_between_tick_model_crossing','swept_body:test_unknown_presence_or_bad_rig','swept_body:test_exact_contact_does_not_hide_axial_crossing_and_self_attachment','swept_body:test_registered_gate_exact_direct_rig_and_scope']) for i,p in [('SWB-01','exact native pair interval classification and axial crossing'),('SWB-02','actual independent physical/material scope remains held')]]

# Exact source authority is independently replayed, not a test-suite waiver.
REGISTRY[1].update(checker='world/swept_body_authority.py:authority_gate',controls=['swept_body_authority:test_two_actual_native_synthetic_outer_clearance_controls','swept_body_authority:test_local_joint_material_union_never_waives_distal_or_entire_pair'],faults=['swept_body_authority:test_missing_foreign_and_stale_source_bounds_and_fixture_refused','swept_body_authority:test_disposable_signature_scope_and_separate_roles','swept_body_authority:test_guard_only_roster_and_source_root','swept_body_authority:test_actual_wrapper_keeps_missing_and_synthetic_source_held'])

REGISTRY[1]['faults'].append('swept_contact_route:test_exact_source_root_grant_circularity_two_native_sources')
REGISTRY[1]['faults'].append('swept_source_local_geometry:test_two_actual_source_local_registered_identity_scopes')
