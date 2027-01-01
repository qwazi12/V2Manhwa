"""Independent calibrated outer-envelope clearance, not contact/dynamics.

The source document constrains the actual material to a conservative outer
envelope throughout each native interval. A positive separation lower bound
after subtracting BOTH path/geometry errors proves only disjointness.
Intersecting outer bounds cannot prove actual collision. Original model
failures are immutable and named contact never qualifies as clearance.
"""
import copy
from itertools import combinations
import numpy as np
from gates import swept_body as B, swept_world_support as SWW, swept_world_solids as SWO, temporal as T
from world import swept_body_authority as SBA, swept_world_authority as SWA
from motion import worker as W
from finish import production_cels as PC

WORKER='world/swept_clearance_authority.py'
BODY_RULES='swept-world-support-5';WORLD_RULES='swept-world-solids-5'
RULES='swept-calibrated-clearance-1'
need=PC.need;wait=PC.wait

def contact_mask(n,scope):
    """Any contact at either endpoint of the interval is owed. Even a
    single-tick source contact must not be relabeled as clearance."""
    held=np.zeros(n-1,bool)
    for v in scope.values():
        a,b=v['hold'] if isinstance(v,dict) else v
        held[max(0,a-1):min(n-1,b+1)]=True
    return held

def world_errors(bounds,O,G,n):
    rows=[bounds.one(O.id,G.id,i) for i in range(n-1)]
    return np.asarray([r['outer_error_upper_m'] for r in rows]),np.asarray([r['nominal_travel_upper_m'] for r in rows])

def class_row(identity,clear,contact,absent=None):
    # The contact region is explicitly independently unresolved, not merely
    # an absent measurement of clearance. An absent/lifecycle scope is held.
    state=np.full(len(clear),'EXPANDED_ENVELOPE_HOLD',dtype='<U40')
    state[clear]='CALIBRATED_CLEAR'
    state[contact]='CONTACT_MATERIAL_HOLD'
    if absent is not None:state[absent]='LIFECYCLE_SCOPE_HOLD'
    return dict(**identity,intervals=B.ranges(state),full_clear=bool(np.all(state=='CALIBRATED_CLEAR')))

def body_pair(M,A,part,O,G,bounds):
    X,r=A.parts[part];P=O.into(X)
    error,travel=world_errors(bounds,O,G,M.n);D=A.bounds[part]+travel
    # At each instant the union of both actual material sets is within
    # its independent bound around the nominal model. The nearest endpoint
    # is at most half the nominal arc traversal away.
    d=G.distance(P[:,0],P[:,1]);gap=np.minimum(d[:-1],d[1:])-D/2-r-error
    faces={f.id for f in G.faces} if isinstance(G,SWW.Convex) else {G.id}
    contact=contact_mask(M.n,SWW.contact_scope(M,A,part,O.id,faces))
    absent=~(A.use[:-1]&A.use[1:])
    return class_row(dict(actor=A.w,part=part,object=O.id,geometry=G.id),gap>SWW.EPS,contact,absent)

def object_pair(M,A,C,bounds):
    ea,ta=world_errors(bounds,A.O,A.G,M.n);eb,tb=world_errors(bounds,C.O,C.G,M.n)
    error=ea+eb;travel=ta+tb
    g=SWO.broad(A,C);clear=np.minimum(g[:-1],g[1:])-travel/2-error>SWW.EPS
    # Exact finite separation-axis lower bound for remote oriented shapes,
    # even where coordinate-axis boxes overlap. Recompute each end from
    # actual geometry; no negative SAT overlap treated as material proof.
    cache={}
    def end(i):
        if i not in cache:
            j=min(i,M.n-2);t=0. if i<M.n-1 else 1.
            cache[i]=SWO.projection_gap(A.at(j,t),C.at(j,t))
        return cache[i]
    for i in np.flatnonzero(~clear):
        i=int(i);clear[i]=min(end(i),end(i+1))-travel[i]/2-error[i]>SWW.EPS
    return class_row(dict(objects=[A.O.id,C.O.id],geometries=[A.id,C.id]),clear,contact_mask(M.n,SWO.pair_contact(M,A,C)))

def derive(data,base,bounds,*,body=None):
    """Pure numerical helper; a fixture bounds object never confers trust."""
    M=T.Motion(data,base)
    need(SBA.commitment(data)==bounds.motion_commitment,'foreign calibrated native motion')
    need(not M.skeleton_problem and not any(x['verdict']=='FAIL' for x in T.timeline(M)),'actual native clock/rig scope invalid')
    shapes,unknown=SWW.geometry(M);wait(not unknown,'unknown geometry cannot supply calibrated clearance scope')
    if body is not None:
        P,S,materials,path,capture=body;rigs=SBA.source_rig_map(P,S,data,base)
        SBA.validate(P,S,rigs,materials,path,SBA.commitment(data),capture=capture)
        actors=SBA.calibrated_actors(M,rigs,materials,path)
        pairs=[body_pair(M,a,p,o,g,bounds) for a in actors.values() for p in sorted(a.parts) for o,g in shapes]
    else:
        world=[SWO.Shape(o,g) for o,g in shapes]
        pairs=[object_pair(M,a,c,bounds) for a,c in combinations(world,2) if a.O.id!=c.O.id]
    counts={}
    for r in pairs:
        for k,v in r['intervals'].items():counts[k]=counts.get(k,0)+sum(b-a+1 for a,b in v)
    return dict(format=RULES,mode='body-world' if body is not None else 'world-world',
        motion_commitment=bounds.motion_commitment,world_scope_sha256=bounds.scope_sha256,pairs=pairs,categories=counts,
        full_clear=all(r['full_clear'] for r in pairs),native_samples=M.n,physical_contact_force_approved=False,visual_approved=False,production_release=False)

def adjudicate(c,data,base,rows,world,body):
    raw=W.exact_json(c.file.read_bytes(),'exact unrelocated current motion')
    # checked_motion uses stable copied rig filenames. Commitment excludes
    # only these paths, so no actual motion field can be substituted.
    need(SBA.commitment(data)==SBA.commitment(raw),'registered native motion differs from checked rig copy')
    bounds=SWA.current_world_bounds(c,raw,world)
    need(bounds.source_capture_class=='INDEPENDENT_MEASURED' and bounds.source_review_sha256==world['packet_sha256'],'current independent world proof absent')
    body_input=None
    if body is not None:
        now=SBA.live_review(c)
        wait(now is not None and now['packet_sha256']==body['packet_sha256'] and now['record_scope']==body['record_scope'],'independent current body source changed')
        need(now['expected_motion']==bounds.motion_commitment and now['rigs']=={a:r['sha256'] for a,r in data['skeletons'].items()},'body/world source path/rig mismatch')
        body_input=(now['plan'],now['stage'],now['materials'],now['path'],'INDEPENDENT_MEASURED')
    result=derive(data,base,bounds,body=body_input)
    from world import swept_contact_authority as SCA
    result=SCA.apply(c,data,base,result,bounds,world,body)
    again=SWA.live_review(c)
    need(again is not None and again['packet_sha256']==world['packet_sha256'] and again['record_scope']==world['record_scope'] and again['actual_target']==world['actual_target'],'current world source changed during numeric proof')
    if body is not None:
        latest=SBA.live_review(c)
        need(latest is not None and latest['packet_sha256']==body['packet_sha256'] and latest['record_scope']==body['record_scope'] and latest['actual_target']==body['actual_target'] and latest['actual_rig_pins']==body['actual_rig_pins'],'current body source changed during numeric proof')
    rule='SWW-02' if body is not None else 'SWO-02'
    prior=[r for r in rows if r['rule']==rule];need(len(prior)==1 and prior[0]['verdict']=='NEEDS REVIEW' and prior[0]['evidence']['kind']=='declared','unexpected original clearance scope')
    r=copy.deepcopy(prior[0]);r.update(calibrated_scope_sha256=W.sha(W.canon(result)),calibrated_world_review_sha256=bounds.source_review_sha256,calibrated_world_target_sha256=W.sha(W.canon(world['actual_target'])),
        calibrated_pair_count=len(result['pairs']),calibrated_categories=result['categories'],calibrated_held_pair_count=sum(not p['full_clear'] for p in result['pairs']))
    if body is not None:r.update(calibrated_body_review_sha256=body['packet_sha256'],calibrated_body_target_sha256=W.sha(W.canon(body['actual_target'])),calibrated_body_rig_pins_sha256=W.sha(W.canon(body['actual_rig_pins'])))
    if 'bearing_source_review_sha256' in result:r.update(bearing_source_review_sha256=result['bearing_source_review_sha256'],bearing_numeric_scope_sha256=result['bearing_numeric_scope_sha256'],bearing_actual_target_sha256=result['bearing_actual_target_sha256'])
    if result['full_clear'] and all(x['verdict']=='PASS' for x in rows if x is not prior[0]):
        r.update(verdict='PASS',units=list(prior[0]['missing_units']),missing_units=[],observed='complete independently calibrated continuous disjoint envelopes and exact limited bearing regions if any; no general contact, dynamics or visual approval implied')
        r['evidence'].update(kind='measured',source='independently replayed signed current conservative continuous material clearance and strictly scoped bearing evidence where applicable')
    else:
        r['observed']+='; measured calibrated clearance categories '+str(result['categories'])+'; contact/material/unknown envelope scope remains held'
    return [r if x is prior[0] else x for x in rows]

def authority_gate(c,*,body_world,initial_rows=None):
    module=SWW if body_world else SWO;version=BODY_RULES if body_world else WORLD_RULES
    rows=module.gate(c) if initial_rows is None else initial_rows
    if not any(r['verdict']=='FAIL' for r in rows):
        try:
            world=SWA.live_review(c);body=SBA.live_review(c) if body_world else None
            if world is not None and (not body_world or body is not None):
                import bodies
                rows=bodies.checked_motion(c,lambda d,base:adjudicate(c,d,base,rows,world,body))
        except PC.Hold as exc:
            rows[-1]['observed']+='; '+str(exc)
        except (Exception,SystemExit) as exc:
            rows[-1].update(verdict='FAIL',observed='invalid exact current independent clearance source: '+str(exc))
            rows[-1]['evidence']['kind']='measured'
    for r in rows:
        r['evidence']['checker_version']=version
        if r['rule'] in ('SWW-02','SWO-02'):r['evidence']['checker']=WORKER
    return rows

def body_gate(c):
    # Exact SWW-01/SWW-02 scope, not a new generic approval.
    return authority_gate(c,body_world=True,initial_rows=SWW.gate(c))
def world_gate(c):
    # Exact SWO-01/SWO-02 scope, not a new generic approval.
    return authority_gate(c,body_world=False,initial_rows=SWO.gate(c))

# Preserve original numerical check metadata. Replace only the source
# authority rule's purpose, checker and exact test names.
SOURCE_RULES=[]
for module,rule in ((SWW,'SWW-02'),(SWO,'SWO-02')):
    row=copy.deepcopy(next(r for r in module.REGISTRY if r['id']==rule))
    row.update(purpose='independent continuous calibrated outer clearance and strictly scoped finite bearing proof only; unresolved contact/force/path held',
        checker=WORKER+':authority_gate',
        controls=['swept_clearance_authority:test_two_actual_native_source_calibrated_numeric_scopes','swept_clearance_authority:test_exact_disjoint_positive_and_contact_negative','swept_contact_authority:test_actual_native_source_static_prop_bearing_replay','swept_contact_authority:test_finite_sole_bearing_geometry_and_pressure_faults','swept_contact_authority:test_parcel_source_exact_raw_bytes_and_mixed_lane_scoping'],
        faults=['swept_clearance_authority:test_calibration_expansion_cannot_create_clearance','swept_clearance_authority:test_actual_registered_no_source_and_model_fail_never_waived','swept_clearance_authority:test_exact_disjoint_positive_and_contact_negative','swept_contact_authority:test_exact_static_closed_base_not_wrong_face_or_penetration','swept_contact_authority:test_disposable_signature_scope_and_synthetic_guard_denied','swept_contact_authority:test_parcel_source_exact_raw_bytes_and_mixed_lane_scoping','swept_contact_route:test_actual_registered_routed_sweeps_no_source_cannot_pass','swept_contact_route:test_exact_source_root_grant_circularity_two_native_sources'])
    SOURCE_RULES.append(row)
