"""Finite world-object vs world-object swept geometry.

Independent from actor/part SWW and sampled PCW. Actual registered convex
solid boundaries and finite open polygons. Positive separating projection
gap + summed rigid arc bound proves model clearance, never actual material.
Closed-volume model penetration requires an independently rechecked inward
convex witness, not AABB overlap, a halfspace or a guessed object class.
Open/open or intentional contact/material unknown stays held. No dynamics.
"""
from pathlib import Path
import math,sys
from itertools import combinations
import numpy as np
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'gates',ROOT/'character'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from gates import swept_world_support as SWW,swept_body as SWB,temporal as T
from gates.convex_solid import clip
from motion import worker as W
from grey3d.motion3_clock import MotionClock
RULES='swept-world-solids-1';WORKER='gates/swept_world_solids.py'
EPS=SWW.EPS;MARGIN=SWW.AXIAL_MARGIN
CONTACT_MARGIN=.006 # existing SUP-03 finite named contact tolerance
need=SWW.need
def norm(x):return SWB.norm(x)

class Shape:
    def __init__(self,O,G):
        self.O=O;self.G=G;self.closed=isinstance(G,SWW.Convex);self.id=G.id
        if self.closed:
            self.v=G.solid.vertices;self.normals=G.solid.normals;edges=G.solid.edges
            self.e=edges[:,1]-edges[:,0]
        else:
            self.v=G.points;self.normals=G.n[None];self.e=np.roll(self.v,-1,axis=0)-self.v
        self.e=self.e/norm(self.e)[:,None]
        # Include explicit in-plane edge normals for finite polygon
        # separation, particularly disjoint coplanar polygons.
        self.axes=self.normals if self.closed else np.vstack([self.normals,G.edges])
        self.rad=float(np.max(norm(self.v)));self.bound=O.translation+O.angle*self.rad
        # Static geometry needs no per-tick vertex allocation. Dynamic
        # broadphase is chunked and retains only finite AABB bounds, not
        # an entire chapter's transformed vertices.
        if O.static:
            v=self.v@O.R[0].T+O.p[0];self.lo=np.broadcast_to(v.min(0),(len(O.p),3));self.hi=np.broadcast_to(v.max(0),(len(O.p),3))
        else:
            self.lo=np.empty((len(O.p),3));self.hi=np.empty_like(self.lo)
            for i in range(0,len(O.p),256):
                j=min(len(O.p),i+256);v=np.einsum('nij,kj->nki',O.R[i:j],self.v)+O.p[i:j,None]
                self.lo[i:j]=v.min(1);self.hi[i:j]=v.max(1)
    def at(self,i,t):
        p,R,q=self.O.at(i,t);return dict(v=self.v@R.T+p,n=self.normals@R.T,axes=self.axes@R.T,e=self.e@R.T,p=p,R=R,q=q)
def projection_gap(a,b):
    # Every positive projection gap on a unit axis is a lower bound on
    # true finite-model separation. Negative gap is NEVER the penetration
    # witness. Chunking the complete candidate set changes no result.
    best=-np.inf
    def eval_axes(axes):
        nonlocal best
        length=norm(axes);axes=axes[length>1e-12]/length[length>1e-12,None]
        for i in range(0,len(axes),1024):
            q=axes[i:i+1024];x=a['v']@q.T;y=b['v']@q.T
            best=max(best,float(np.max(np.maximum(y.min(0)-x.max(0),x.min(0)-y.max(0)))))
    eval_axes(np.concatenate([a['axes'],b['axes']]))
    # Bound temporary cross-axis memory even for a many-faced convex prop.
    block=max(1,1024//max(1,len(b['e'])))
    for i in range(0,len(a['e']),block):
        for j in range(0,len(b['e']),1024):
            eval_axes(np.cross(a['e'][i:i+block,None],b['e'][None,j:j+1024]).reshape(-1,3))
    need(math.isfinite(best),'no finite separating axis scope')
    return best

def penetration(a,A,b,B):
    """Return actual model finite intersection witness, or None. No
    claim of contact pressure, actual material overlap or physical path."""
    if A.closed and B.closed:
        # Exact inward halfspaces of both independent finite closed volumes
        # in world coordinates. Solve for an interior point, then verify the
        # returned point against every independently constructed plane.
        n=np.r_[a['n'],b['n']]
        d=np.r_[A.G.solid.offsets+a['n']@a['p'],B.G.solid.offsets+b['n']@b['p']]
        sol=linprog(np.zeros(3),A_ub=n,b_ub=d-MARGIN,bounds=[(None,None)]*3,method='highs')
        if sol.success and np.isfinite(sol.x).all() and np.min(d-n@sol.x)>=MARGIN-EPS/4:
            return dict(kind='CLOSED_CONVEX_INWARD_INTERSECTION',point_m=sol.x.tolist(),min_model_inward_distance_m=float(np.min(d-n@sol.x)))
        return None
    if not A.closed and not B.closed:return None # open planes do not certify volume collision
    if not A.closed:a,A,b,B=b,B,a,A
    # Actual finite open polygon clipped within the independently verified
    # inward solid halfspaces; a mere base on the supporting plane is not
    # a deep interior intersection.
    Q=(b['v']-a['p'])@a['R'];solid=A.G.solid
    for n,d in zip(solid.normals,solid.offsets):
        Q=clip(Q,n,d-MARGIN)
        if not len(Q):return None
    for pt in Q:
        h=solid.offsets-solid.normals@pt
        if np.isfinite(pt).all() and np.min(h)>=MARGIN-EPS/4:
            return dict(kind='FINITE_POLYGON_INWARD_SOLID_INTERSECTION',point_m=(a['R']@pt+a['p']).tolist(),min_model_inward_distance_m=float(np.min(h)))
    return None

def broad(A,B):return np.max(np.maximum(B.lo-A.hi,A.lo-B.hi),axis=1)
def pair_contact(M,A,B):
    out={};fa={f.id for f in A.G.faces} if A.closed else {A.id};fb={f.id for f in B.G.faces} if B.closed else {B.id}
    for c in M.contacts:
        for a,b in ('ab','ba'):
            x,y=c[a],c[b]
            if x.get('object')!=A.O.id or y.get('object')!=B.O.id:continue
            need(x.get('surface') in fa or any(s['id']==x.get('surface') and s['object']==A.O.id for s in M.surfaces),'foreign named object contact source surface')
            need(y.get('surface') in fb or any(s['id']==y.get('surface') and s['object']==B.O.id for s in M.surfaces),'foreign named object contact destination surface')
            if x.get('surface') not in fa or y.get('surface') not in fb:continue
            h=c['i']['hold'];need(type(h) is list and len(h)==2 and all(type(i) is int for i in h) and 0<=h[0]<=h[1]<M.n,'invalid world object contact interval')
            out[c['id']]=dict(hold=h,surfaces=[x['surface'],y['surface']])
    return out

def classify(M,A,B):
    scope=pair_contact(M,A,B);gap=broad(A,B);D=A.bound+B.bound
    state=np.full(M.n-1,'UNRESOLVED_SWEEP_HOLD',dtype='<U48');proof=[]
    def ct(i):return sorted(k for k,v in scope.items() if v['hold'][0]<=i and i+1<=v['hold'][1])
    def hold(i):return 'NAMED_CONTACT_MATERIAL_HOLD' if ct(i) else 'OPEN_SURFACE_RELATION_HOLD' if not A.closed and not B.closed else 'FINITE_MATERIAL_OR_SUPPORT_HOLD'
    def observe(i,t,why):
        a=A.at(i,t);b=B.at(i,t);g=projection_gap(a,b);p=None if g> -MARGIN else penetration(a,A,b,B)
        if p is not None and len(proof)<8:proof.append(dict(i=int(i),fraction=t,reason=why,contact_ids=ct(i),**p))
        return g,p
    if A.O.static and B.O.static:
        g,p=observe(0,0.,'STATIC_FINITE_MODEL_INTERSECTION')
        state[:]='FINITE_MODEL_INTERSECTION_FAIL' if p is not None else 'CLEAR_FINITE_DEFINED_INTERPOLANT' if g>EPS else 'OPEN_SURFACE_RELATION_HOLD' if not A.closed and not B.closed else 'FINITE_MATERIAL_OR_SUPPORT_HOLD'
        # Named exact contact still may carry a distinct scope per native
        # interval, and cannot suppress a proven model penetration.
        if p is None and g<=EPS:
            for k,v in scope.items():a,b=v['hold'];state[a:b]='NAMED_CONTACT_MATERIAL_HOLD'
    else:
        # Cheap coordinate-axis bound for remote objects. If insufficient,
        # independently evaluate finite SAT projections at both endpoints.
        clear=np.minimum(gap[:-1],gap[1:])-D/2>EPS
        state[clear]='CLEAR_FINITE_DEFINED_INTERPOLANT'
        samples={}
        def endpoint(i):
            if i not in samples:
                k=min(i,M.n-2);t=0. if i<M.n-1 else 1.;samples[i]=observe(k,t,'NATIVE_FINITE_MODEL_INTERSECTION')
            return samples[i]
        def rec(i,lo,hi,depth,g0=None,g1=None):
            if g0 is None:g0,p=observe(i,lo,'SUBSTEP_FINITE_MODEL_INTERSECTION')
            else:p=None
            if p is not None:return 'FINITE_MODEL_INTERSECTION_FAIL'
            if g1 is None:g1,p=observe(i,hi,'SUBSTEP_FINITE_MODEL_INTERSECTION')
            else:p=None
            if p is not None:return 'FINITE_MODEL_INTERSECTION_FAIL'
            # Exact shortest quaternion rotation and linear translation:
            # full subinterval arc displacement scales with its fraction.
            if min(g0,g1)-D[i]*(hi-lo)/2>EPS:return 'CLEAR_FINITE_DEFINED_INTERPOLANT'
            if depth>=SWB.MAX_DEPTH:return hold(i) if min(g0,g1)<=EPS else 'UNRESOLVED_SWEEP_HOLD'
            mid=(lo+hi)/2;gm,p=observe(i,mid,'SUBSTEP_FINITE_MODEL_INTERSECTION')
            if p is not None:return 'FINITE_MODEL_INTERSECTION_FAIL'
            x=rec(i,lo,mid,depth+1,g0,gm)
            if x=='FINITE_MODEL_INTERSECTION_FAIL':return x
            y=rec(i,mid,hi,depth+1,gm,g1)
            if y=='FINITE_MODEL_INTERSECTION_FAIL':return y
            if x==y:return x
            if x=='CLEAR_FINITE_DEFINED_INTERPOLANT':return y
            if y=='CLEAR_FINITE_DEFINED_INTERPOLANT':return x
            return 'UNRESOLVED_SWEEP_HOLD'
        for i in np.flatnonzero(~clear):
            i=int(i);a,pa=endpoint(i);b,pb=endpoint(i+1)
            if pa is not None or pb is not None:
                state[i]='FINITE_MODEL_INTERSECTION_FAIL';continue
            if D[i]<=1e-12 and min(a,b)<=EPS:
                state[i]=hold(i);continue
            state[i]=rec(i,0.,1.,0,a,b)
    # Exact named finite face claim is independent of volumetric contact:
    # even touching bodies cannot attest the wrong face. Positive projection
    # separation is a conservative lower bound on the actual face gap.
    def face(X,i):
        p=next(q for q in (X.G.faces if X.closed else [X.G]) if q.id==i)
        return Shape(X.O,p)
    conflict=False
    for cid,record in scope.items():
        a,b=record['hold'];X,Y=[face(owner,i) for owner,i in zip((A,B),record['surfaces'])]
        g=broad(X,Y)
        for i in range(a,b+1):
            v=float(g[i])
            if v<=CONTACT_MARGIN+EPS:
                j=min(i,M.n-2);t=0. if i<M.n-1 else 1.;v=projection_gap(X.at(j,t),Y.at(j,t))
            if v>CONTACT_MARGIN+EPS:
                conflict=True
                if len(proof)<8:proof.append(dict(i=i,fraction=0.,kind='NAMED_FINITE_FACE_CONTACT_CONTRADICTION',contact_ids=[cid],surfaces=record['surfaces'],face_gap_lower_bound_m=v))
                # A single claimed tick is still a definitive sample
                # contradiction, even if no full interval is claimed.
                for k in (i-1,i):
                    if a<=k<b and 0<=k<M.n-1 and state[k]!='FINITE_MODEL_INTERSECTION_FAIL':state[k]='NAMED_CONTACT_GEOMETRY_CONFLICT_FAIL'
    failed=conflict or bool(np.any(state=='FINITE_MODEL_INTERSECTION_FAIL'))
    return dict(objects=[A.O.id,B.O.id],geometries=[A.id,B.id],kinds=['closed' if A.closed else 'open','closed' if B.closed else 'open'],intervals=SWB.ranges(state),contact_scope=scope,witness=proof,failed=failed,held=bool(np.any((state!='CLEAR_FINITE_DEFINED_INTERPOLANT')&(state!='FINITE_MODEL_INTERSECTION_FAIL')&(state!='NAMED_CONTACT_GEOMETRY_CONFLICT_FAIL'))))

def derive(data,base):
    M=T.Motion(data,base);cl=MotionClock.from_motion(M.data);cl.require_ticks(M.samples)
    need(cl.samples_n==M.n and set(M.actors)==set(M.data['skeletons'])==set(M.data['presence']) and not any(x['verdict']=='FAIL' for x in T.timeline(M)),'exact native clock/lifecycle invalid')
    need(not M.skeleton_problem,'actual exact native rig scope unavailable')
    shapes,unknown=SWW.geometry(M);world=[Shape(o,s) for o,s in shapes]
    rows=[classify(M,A,B) for A,B in combinations(world,2) if A.O.id!=B.O.id]
    return dict(format=RULES,motion_sha256=W.sha(W.canon(M.data)),native_samples=M.n,world_geometry_count=len(shapes),object_count=len(M.data['objects']),pairs=rows,unknown_geometry=unknown,interpolant='SHORTEST_RIGID_OBJECT_QUATERNION_LINEAR_ORIGIN_DEFINED_MODEL_ONLY',continuous_physical_motion_approved=False,material_collision_approved=False,production_release=False)

def check(d,base):
    def row(r,v,why,units,required,kind='measured'):
        return dict(rule=r,verdict=v,entity='all',unit='item',shot='all',units=units,missing_units=[i for i in required if i not in units],observed=why,expected='independent exact finite object-object swept model geometry and current material/support limits',evidence=dict(kind=kind,source='actual native registered rigid convex volume and finite open polygon geometry',checker=WORKER,checker_version=RULES))
    try:
        x=derive(d,base);units=['|'.join(q['objects']+q['geometries']) for q in x['pairs']];need(len(units)==len(set(units)),'duplicate finite object pair identity')
        bad=[q for q in x['pairs'] if q['failed']];held=[q for q in x['pairs'] if q['held']];counts={}
        for q in x['pairs']:
            for k,sp in q['intervals'].items():counts[k]=counts.get(k,0)+sum(b-a+1 for a,b in sp)
        # A genuine single-object world has no independent object pair.
        # Scope is still explicit and not represented as clearance against
        # unknown or absent real geometry.
        n=units or ['exact-object-roster-no-distinct-geometric-pair']
        unknown=['unmeasured-geometry:'+i for i in x['unknown_geometry']]
        status='FAIL' if bad else 'NEEDS REVIEW' if unknown else 'PASS'
        observed='finite model solid intersection or exact contact contradiction '+str([(q['geometries'],q['witness']) for q in bad[:3]])[:1000] if bad else 'exact '+str(len(units))+' distinct finite object pair intervals independently classified'
        if unknown:observed+='; unknown finite source regions: '+str(unknown)
        res=[row('SWO-01',status,observed,n if units or not unknown else [],[*n,*unknown],kind='declared' if unknown and not bad else 'measured')]
        res[0].update(scope_sha256=W.sha(W.canon(x)),native_interval_start_i=[0,x['native_samples']-1],pair_count=len(units),categories=counts,failed_pair_count=len(bad),held_pair_count=len(held),unknown_geometry=x['unknown_geometry'])
        res.append(row('SWO-02','NEEDS REVIEW','actual material, source world support/contacts and physical between-tick path unproved; '+str(len(held))+' held finite pairs and '+str(len(x['unknown_geometry']))+' unknown geometry regions',[],['actual-continuous-world-object-path','actual-material-support-contact-scope'],kind='declared'))
        return res
    except (Exception,SystemExit) as e:return [row('SWO-01','FAIL',str(e),[],['exact-finite-object-scope'])]
def gate(c):
    import bodies
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']=='motion','wrong motion scope');raw=c.file.read_bytes();need(W.sha(raw)==a['sha256'],'stale motion bytes')
        d=W.exact_json(raw,'exact world object sweep');want={q['sha256'] for q in d['skeletons'].values()}
        direct=[q for q in a['parents'] if c.m.d['artifacts'][q['id']]['kind']=='skeleton']
        need(len(direct)==len(want) and set(bodies.by_sha(c,'skeleton'))==want,'missing, foreign, duplicate or guard-only native rig')
    except (Exception,SystemExit) as e:
        return [dict(rule='SWO-01',verdict='FAIL',entity=c.id,unit='item',shot='all',units=[],missing_units=['exact-motion-rig'],observed=str(e),expected='actual current native motion and direct rig scope',evidence=dict(kind='measured',source='exact selected registered geometry',checker=WORKER,checker_version=RULES))]
    # TMP-01 includes the separate declared object-object physical-contact
    # limitation. This geometric lane independently rechecks exact native
    # clock/lifecycle in derive and need not pretend a diagnostic contact
    # limitation is a broken clock. SWO02 remains unwaivable.
    return bodies.checked_motion(c,check)
REGISTRY=[dict(id=i,family='swept-world-solids',purpose=p,applies_to=['studio'],inputs=['motion-3','skeleton-1'],unit='item',tolerance='actual finite rigid convex projection gap and summed arc conservative bounds, inward model penetration >1mm plus 1e-4m numerical band; uncertainty HOLD',tolerance_source='existing SUP-02 MOV-01 / finite convex geometry source',department='world',severity='blocking',checker=WORKER+':gate',controls=['swept_world_solids:test_two_actual_native_passive_prop_worlds','swept_world_solids:test_prop_prop_between_tick_and_clear','swept_world_solids:test_moving_prop_crosses_finite_support_plane','swept_world_solids:test_actual_registered_exact_scope_and_named_contact_conflict'],faults=['swept_world_solids:test_prop_prop_between_tick_and_clear','swept_world_solids:test_moving_prop_crosses_finite_support_plane','swept_world_solids:test_exact_contact_not_intersection_waiver','swept_world_solids:test_actual_registered_exact_scope_and_named_contact_conflict']) for i,p in [('SWO-01','exact distinct finite rigid world-object swept model classification'),('SWO-02','actual independent physical/material/support scope remains held')]]

REGISTRY[1].update(purpose='independently calibrated continuous disjoint outer material clearance only; unresolved contact/force/path held',checker='world/swept_clearance_authority.py:authority_gate',controls=['swept_clearance_authority:test_two_actual_native_source_calibrated_numeric_scopes','swept_clearance_authority:test_exact_disjoint_positive_and_contact_negative'],faults=['swept_clearance_authority:test_calibration_expansion_cannot_create_clearance','swept_clearance_authority:test_actual_registered_no_source_and_model_fail_never_waived','swept_clearance_authority:test_exact_disjoint_positive_and_contact_negative'])
