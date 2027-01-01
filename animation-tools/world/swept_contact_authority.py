"""Narrow bearing-contact successor for independently calibrated sweeps.

Only static finite open bearing planes, explicit primary sole or source
static prop base, and independent exact continuous force/pressure envelope
records. No pressure inferred from a capsule or generic contact exemption.
For a flat closed base the expanded whole material stays on the permitted side;
every possible near-interface point must fit the named finite contact
region. Any uncertainty or nonzero possible penetration remains held.
"""
import math,copy
import numpy as np
from gates import swept_world_support as SWW,swept_world_solids as SWO,temporal as T
from world import swept_body_authority as SBA,swept_world_authority as SWA,prop_calibration as PCAL
from studio import signer as SG,source_review_identity as SRI
from finish import production_cels as PC
from motion import worker as W

PACKET='swept-bearing-contact-source-3';PARCEL_SOURCE='bearing-body-parcel-source-1';RULES='swept-bearing-contact-3';WORKER='world/swept_contact_authority.py'
need=PC.need;wait=PC.wait
def sha(x):return W.sha(W.canon(x))
def num(x):return type(x) in (float,int) and math.isfinite(x) and x>=0
def keys(x,k,label):need(type(x) is dict and set(x)==set(k.split()),'wrong exact '+label+' scope')

def footprint(plane,region,points,radius,displacement,error):
    """Prove finite clear-side envelope with no axial/shell penetration.
    Each endpoint cloud is the rigid axis/vertices. Minkowski dilation by
    radius and the certified relative path error bounds every point.
    Use projected entire cloud (stronger, conservative), not its centroid.
    Exact zero penetration allowed only with independently bounded model;
    no positive geometric uncertainty tolerance is subtracted from the test.
    """
    X=np.asarray(points,float);need(X.ndim==2 and X.shape[1]==3 and np.isfinite(X).all() and all(num(x) for x in (radius,displacement,error)),'invalid calibrated continuous contact region geometry')
    margin=radius+displacement+error
    lower=float(np.min(plane.height(X))-margin)
    P=X-plane.height(X)[:,None]*plane.n
    # Region must itself lie on the exact finite receiver. Its boundary is
    # not an infinite plane or a generic global collision exclusion.
    need(abs(float(region.n@plane.n)-1)<=1e-9 and np.max(abs(plane.height(region.points)))<=1e-10 and np.min(plane.inside(region.points))>=0.,'named finite contact region outside its receiver')
    # For an axis with positive height, the possible cross section in the
    # contact-height plane is narrower than the full capsule. Keep the
    # entire possible near-interface projection for a robust safe bound.
    gap=max(0.,float(np.min(plane.height(X)))-displacement-error)
    shell=math.sqrt(max(0.,radius*radius-gap*gap)) if gap<=radius else 0.
    pad=shell+displacement+error
    inside=float(np.min(region.inside(P))-pad)
    return dict(no_penetration=lower>=0.,region_contained=inside>=0.,min_signed_clearance_m=lower,min_region_margin_m=inside)

def pressure(trace,limits,vertices,normal,center):
    """Independent observed per-interval force/moment and pressure bounds,
    verified against actual finite patch by existing conservative distributed
    friction/normal-pressure LP. Source pressure is not inferred by LP.
    """
    keys(limits,'mu capacity_N pressure_Pa','calibrated material pressure limits')
    need(all(num(limits[k]) and limits[k]>0 for k in limits) and limits['mu']<=2,'invalid positive independently calibrated pressure limits')
    keys(trace,'i force_N moment_Nm normal_lower_N normal_upper_N tangential_upper_N peak_pressure_upper_Pa gap_upper_m penetration_upper_m area_lower_m2 whole_material_negative_extent_upper_m unlocalized_contact_upper_area_m2 evidence_ref','independent continuous interval contact trace')
    need(type(trace['i']) is int and all(num(trace[k]) for k in ('normal_lower_N','normal_upper_N','tangential_upper_N','peak_pressure_upper_Pa','gap_upper_m','penetration_upper_m','area_lower_m2','whole_material_negative_extent_upper_m','unlocalized_contact_upper_area_m2')) and isinstance(trace['evidence_ref'],str) and bool(trace['evidence_ref'].strip()),'invalid independent calibrated interval trace')
    F=np.asarray(trace['force_N'],float);Q=np.asarray(trace['moment_Nm'],float);n=np.asarray(normal,float);v=np.asarray(vertices,float)
    need(F.shape==Q.shape==n.shape==(3,) and np.isfinite(F).all() and np.isfinite(Q).all() and abs(np.linalg.norm(n)-1)<1e-8,'invalid finite observed force/moment')
    area=sum(t['area_m2'] for t in PCAL.pressure_cells(v));normal_force=float(F@n);tangential=float(np.linalg.norm(F-normal_force*n))
    if not (trace['penetration_upper_m']==trace['whole_material_negative_extent_upper_m']==trace['unlocalized_contact_upper_area_m2']==0. and trace['gap_upper_m']<=.006 and 0<trace['normal_lower_N']<=normal_force<=trace['normal_upper_N']<=limits['capacity_N'] and tangential<=trace['tangential_upper_N']<=limits['mu']*trace['normal_lower_N'] and 0<trace['area_lower_m2']<=area+1e-12 and trace['normal_upper_N']<=trace['peak_pressure_upper_Pa']*trace['area_lower_m2'] and trace['peak_pressure_upper_Pa']<=limits['pressure_Pa']):
        return False
    # LP independently checks actual finite location, not force capacity
    # alone. Continuous measured trace upper bounds above remain separate.
    patch=dict(group='actual-contact',vertices=v,normal=n,mu=limits['mu'],capacity_N=limits['capacity_N'],pressure_Pa=trace['peak_pressure_upper_Pa'])
    return PCAL.distributed_wrench([patch],F,Q,np.asarray(center,float)) is not None

def source_face(world,oid,sid):
    hits=[r for r in world['materials'][oid]['faces'] if r['surface']['id']==sid]
    need(len(hits)==1 and hits[0]['role']=='SUPPORT_CANDIDATE','finite receiver not exact independently calibrated support role')
    return hits[0]['surface']

def prop_region(M,S,prop,receiver,base_id):
    """Static prop on the exact source-named support from initial placement.
    This does not infer a support from proximity. Moving or transferred
    props require a different complete source lifecycle/force contract."""
    q=[x for x in S['things'] if x['id']==prop.O.id]
    wait(len(q)==1 and q[0]['at'].get('surface')==receiver.id,'source static prop placement is not the named finite receiver')
    wait(prop.closed and prop.O.static and q[0]['mass']['value']==M.data['things'][prop.O.id]['mass_kg'] and not M.data['things'][prop.O.id]['events'],'dynamic or unbound source prop support')
    wait(not any(any(c[k].get('object')==prop.O.id for k in ('a','b')) for c in M.contacts),'external load/contact on stationary source prop unsupported')
    face=next((f for f in prop.G.faces if f.id==base_id),None);need(face is not None,'foreign static prop base face')
    # Caller transforms into receiver space. No negative normal label
    # assumed from object convention, actual opposing face is required.
    return q[0],face

def prop_interval(M,S,prop,receiver,base_id,region,trace,limits,bounds):
    wait(not receiver.closed and receiver.O.static,'closed/moving receiving support not independently covered')
    G=receiver.G;q,face=prop_region(M,S,prop,G,base_id);i=trace['i']
    p,R,_=prop.O.at(i,0.);o,U,_=receiver.O.at(i,0.);X=(prop.v@R.T+p-o)@U
    V=(face.points@R.T+p-o)@U
    need(float((face.n@R.T@U)@G.n)<-1+1e-9,'named prop base not opposed to receiver')
    need(np.max(abs(G.height(V)))<=1e-10,'named prop base is not the touching finite face')
    # All actual base polygon vertices fit the region; no broad permission.
    need(np.min(region.inside(V))>=0.,'source base footprint outside permitted contact region')
    # For the whole convex prop only vertices near the receiver can contact;
    # vertical sides are bounded by the static exact base polygon projection
    # here. Stronger full projected hull bound required, including overhang.
    w=bounds.pair(prop.O.id,prop.id,receiver.O.id,receiver.id,i)
    z=footprint(G,region,X,0.,w['nominal_relative_travel_upper_m']/2,w['source_outer_path_error_sum_m'])
    if not z['no_penetration'] or not z['region_contained']:return False
    center=V.mean(0);world=V@U.T+o;C=center@U.T+o;n=G.n@U.T
    # Known homogeneous-mass center is NOT assumed. The exact independent
    # trace must include zero torque about an explicitly calibrated COM;
    # caller separately proves equilibrium with supplied COM.
    return pressure(trace,limits,world,n,C)

def sole_interval(M,actor,part,O,G,region,trace,limits,bounds,claim,patch_points):
    wait(O.static and isinstance(G,SWW.Polygon),'moving/closed sole receiver unsupported')
    i=trace['i'];a,b=claim['i']['hold'];need(claim['mode']=='plant' and a<=i and i+1<=b,'sole interval not claimed continuously')
    need(actor.use[i] and actor.use[i+1],'actor lifecycle incomplete at contact')
    X,r=actor.parts[part];p=O.into(X)[i:i+2].reshape(-1,3)
    row=bounds.one(O.id,G.id,i);D=float(actor.bounds[part][i]+row["nominal_travel_upper_m"])/2
    z=footprint(G,region,p,r,D,row['outer_error_upper_m'])
    # A flat sole cannot be inferred from a tangent capsule: it has
    # no positive-area plane intersection. The packet explicitly measures
    # whole-part zero negative extent and zero unlocalized contact area,
    # while this independently proves every possible model shell contact
    # lies entirely inside the certified region and no model axis crosses.
    # An uncertain shell elsewhere is never waived.
    if not z['region_contained'] or np.min(G.height(p))-D-row['outer_error_upper_m']<=0.:return False
    # Every independently measured exact named local material patch point
    # must lie in region and touching band at both native endpoints.
    Q=O.into(patch_points)[i:i+2]
    if np.min(region.inside(Q))<D or np.min(G.height(Q))<0. or np.max(G.height(Q))>.006:return False
    # Exact named flat patch must actually fit the independently measured
    # capsule outer envelope at both ticks. This rejects a tangent sphere
    # with a fictitiously positive patch area.
    Y=O.into(X)[i:i+2]
    for axis,pts0 in zip(Y,Q):
        pts=pts0-G.height(pts0)[:,None]*G.n
        u=axis[1]-axis[0];den=float(u@u)
        t=np.clip((pts-axis[0])@u/den,0,1) if den>1e-20 else np.zeros(len(pts))
        if np.max(np.linalg.norm(pts-axis[0]-t[:,None]*u,axis=1))>r:return False
    V=Q[0]-G.height(Q[0])[:,None]*G.n;o,R,_=O.at(i,0.);world=V@R.T+o;C=world.mean(0)
    return pressure(trace,limits,world,G.n@R.T,C)

def facts(d,project,stage,review):
    from world import swept_source_intent as SI
    subject=SI.signing_target(d['stage'])
    if stage is not None:need(stage['id']==subject['id'] and stage['version']==subject['version'],'foreign signed expected bearing stage identity/version')
    return SG.facts(action=('review' if review else 'author')+'-independent-swept-bearing-contact-semantic-intent',project=project,artifact=subject['id'],version=subject['version'],fingerprint=subject['fp'],sha256=subject['sha256'],gate='swept-bearing-contact',rule_version=RULES,unit='contact',units=sorted(d['contacts']),decision=('independently-reviewed' if review else 'authored')+'-exact-continuous-bearing-pressure-traces-and-expected-native-intent',evidence=sha({k:v for k,v in d.items() if k not in (('approval',) if review else ('approval','author_statement'))}))
def verify_signers(d,m,stage):
    for v,review in ((d['author_statement'],False),(d['approval'],True)):
        f=facts(d,m.project,stage,review);need(type(v) is dict and all(SWA.same(v[k],z) for k,z in f.items() if k not in ('signer','key_id','event','time')),'foreign independent bearing signature facts')
        SRI.role(m,v,'reviewer')
    a,r=d['author_statement'],d['approval'];need(d['author']==a['signer'] and a['signer']!=r['signer'] and a['event']!=r['event'],'self-reviewed bearing source')
    SRI.apart(r['key_id'],a['key_id'],m.d['source']['key_id'])

def parcel_source(raw,*,capture,actor,rig_sha,sk,plan,stage,motion):
    """Reconstruct the legacy numerical mass-parcel model only from exact
    independently retained original observation bytes. The numerical
    evidence label is a legacy schema marker, NOT source standing.
    No caller-supplied hash, embedded calibration or self-referential
    evidence field is accepted. Live review additionally verifies the
    immutable source root, owner grant and exact dual signed packet.
    """
    from world import body_parcels as BP
    d=W.exact_json(raw,'independent body parcel measurement')
    keys(d,'format capture_class actor rig_sha256 plan_sha256 stage_sha256 motion_commitment mass_kg parcels instrument source_reference method','body parcel observation')
    need(d['format']==PARCEL_SOURCE and d['capture_class']==capture and d['actor']==actor and d['rig_sha256']==rig_sha and d['plan_sha256']==plan['plan_sha256'] and d['stage_sha256']==sha(stage) and d['motion_commitment']==motion,'foreign exact source parcel identity/source clock')
    wait(capture in ('SYNTHETIC_NUMERIC','INDEPENDENT_MEASURED') and all(isinstance(d[k],str) and d[k].strip() for k in ('instrument','source_reference','method')),'missing independent mass parcel measurement context')
    if capture=='INDEPENDENT_MEASURED':
        wait(d['method']=='INDEPENDENT_MEASURED_ARTICULATED_MASS_PARCELS' and sk.data.get('fixture') is not True,'synthetic fixture or unsupported mass parcel measurement method')
    # BP's schema deliberately calls measured candidates unverified until a
    # separate source authority proves their raw bytes. We supply that exact
    # byte hash, not the caller's calibration evidence field.
    cal=dict(format=BP.FORMAT,actor=actor,rig_sha256=rig_sha,mass_kg=d['mass_kg'],parcels=d['parcels'],evidence=dict(kind='unverified-calibration' if capture=='INDEPENDENT_MEASURED' else 'synthetic-fixture',sha256=W.sha(raw)))
    BP.validate(cal,sk,rig_sha,actor)
    return cal

def guard_roster(rec,guards):
    hit=[i for i in guards if rec[i][1]['kind']=='data' and rec[i][0].suffix=='.json' and isinstance(SBA.data(rec,i),dict) and SBA.data(rec,i).get('format')==PACKET]
    need(len(hit)<=1,'duplicate independent bearing scope')
    if not hit:return set()
    d=SBA.data(rec,hit[0]);need(type(d.get('body_parcels')) is dict,'malformed source parcel pin map')
    pins=[p['id'] for p in d['body_parcels'].values()]
    ids=[*hit,*pins];need(len(ids)==len(set(ids)) and set(ids)<=set(guards),'missing/aliased source body parcel guard role')
    return set(ids)
def review_scope(m,c,rec,direct,guards,world,*,body=None,result_id=None,check_body=False):
    roster=guard_roster(rec,guards)
    if not roster:return None
    need(world is not None and not set(direct)&set(guards),'missing independently documented world/contact role scope')
    packet=[i for i in roster if SBA.data(rec,i).get('format')==PACKET];need(len(packet)==1,'ambiguous exact bearing packet');j=packet[0];d=SBA.data(rec,j)
    keys(d,'format capture_class project_identity plan stage motion_commitment world_review_sha256 body_review_sha256 instrument method contacts body_parcels author author_statement approval','independent bearing source')
    wait(d['capture_class']=='INDEPENDENT_MEASURED' and d['method']=='INDEPENDENT_CONTINUOUS_CONTACT_FORCE_PRESSURE_INTERVAL_BOUNDS' and m.trust.resolve()==SG.PINNED.resolve() and m.source_ok(),'actual independent current bearing source not authorized')
    need(SWA.same(d['project_identity'],m.source_scope()['identity']) and d['motion_commitment']==world['expected_motion'] and d['world_review_sha256']==world['packet_sha256'] and isinstance(d['instrument'],str) and bool(d['instrument'].strip()),'foreign independent bearing measurement context')
    from world import swept_source_intent as SI
    bound=SI.bind(m,c,rec,direct,guards,j,expected_format=PACKET,result_id=result_id)
    p=bound['actual_plan']['id'];s=bound['actual_stage']['id']
    need(world.get('actual_target') is not None and SI.same_target(bound,world['actual_target']),'foreign current world/contact full target binding')
    if check_body and body is not None:
        need(SI.same_target(bound,body['actual_target']),'foreign current body/contact full target binding')
    need(SWA.same(SBA.data(rec,p),world['plan']) and SWA.same(SBA.data(rec,s),world['stage']),'foreign bearing plan/stage')
    need(type(d['contacts']) is dict and d['contacts'] and all(type(v) is dict and v.get('kind') in ('sole','static-prop-base') for v in d['contacts'].values()),'foreign or empty bearing contact classes')
    need(type(d['body_parcels']) is dict and set(d['body_parcels'])=={v.get('actor') for v in d['contacts'].values() if v['kind']=='sole'},'foreign/incomplete independent body mass parcel source map')
    if any(v['kind']=='sole' for v in d['contacts'].values()):
        need(PC.hx(d['body_review_sha256']),'missing exact independently calibrated body material source')
        if check_body:need(body is not None and d['body_review_sha256']==body['packet_sha256'] and body['expected_motion']==world['expected_motion'],'foreign independently calibrated source body contact path')
    else:need(d['body_review_sha256'] is None and not d['body_parcels'],'unexpected body material in world-only bearing packet')
    # Independently bind and validate every raw mass measurement, even
    # mixed packets when the world-only consumer selects its static rows.
    # Actual body role identity is checked by the body wrapper/pre-motion
    # source gate before this calibration can be used in a sole proof.
    parcel_calibrations={}
    for who,pin in d['body_parcels'].items():
        i=SBA.current_id(rec,pin,'data',roster)
        raw=rec[i][0].read_bytes();need(W.sha(raw)==pin['sha256'],'stale source parcel observation bytes')
        source=W.exact_json(raw,'bearing parcel source');rig_sha=source['rig_sha256']
        hits=[r for r in direct if rec[r][1]['kind']=='skeleton' and rec[r][1]['sha256']==rig_sha and not rec[r][1]['draft']]
        need(len(hits)==1,'missing, aliased or guard-only exact current parcel skeleton')
        if 'local_geometry' in bound:
            require=bound['local_geometry']['actors'].get(who)
            need(require is not None and require['rig']==PC.pin(rec[hits[0]][1]),'foreign local actor-to-parcel skeleton identity')
        rig_raw=rec[hits[0]][0].read_bytes();need(W.sha(rig_raw)==rig_sha,'stale parcel skeleton bytes')
        from character import skeleton as SK
        sk=SK.Skeleton(W.exact_json(rig_raw,'actual parcel skeleton'))
        if check_body:need(body['rigs'].get(who)==rig_sha and body['actual_rig_pins'].get(who)==PC.pin(rec[hits[0]][1]),'foreign exact current body calibration actor/rig identity')
        parcel_calibrations[who]=parcel_source(raw,capture=d['capture_class'],actor=who,rig_sha=rig_sha,sk=sk,plan=world['plan'],stage=world['stage'],motion=world['expected_motion'])
    for i in roster:
        SBA.approved_source_root(m,rec,i);need(result_id is None or result_id not in m._all_upstream(i),'cyclic self-certified contact proof')
    verify_signers(d,m,rec[s][1]);PC.approved(c,m,[p,s,*sorted(roster)])
    return dict(doc=d,packet_sha256=rec[j][1]['sha256'],record_scope=rec,parcel_calibrations=parcel_calibrations,actual_target=bound)

def live_review(c,world):
    from manifest import Manifest
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id]
    rec=PC.exact(m,c,c.id);need(rec==world['record_scope'],'foreign current world/contact registered closure')
    result=review_scope(m,c,rec,PC.selected(a),PC.guarded(a),world,result_id=c.id)
    if result is not None:
        current=c.m.ledger();accepted=m.ledger();need(all(k not in current or current[k]==v for k,v in accepted.items()),'bearing source signature event replay changed');current.update(accepted)
    return result

def prove(data,base,bounds,world,body,doc,support_rows=(),*,parcel_calibrations=None):
    """Pure exact numerical replay. Source capture authority is supplied
    solely by current live_review; this function never grants trust.
    Existing model collision or source contact contradiction must have
    already blocked caller before any classification can be upgraded.
    """
    M=T.Motion(data,base);shapes,unknown=SWW.geometry(M);wait(not unknown,'unknown world geometry in bearing proof')
    by={(o.id,g.id):(o,g) for o,g in shapes};S=world['stage'];P=world['plan']
    need(doc['motion_commitment']==SBA.commitment(data)==bounds.motion_commitment,'foreign bearing motion scope')
    need(type(doc['contacts']) is dict and bool(doc['contacts']),'empty contact evidence')
    claims={x['id']:x for x in M.contacts};surfaces={x['id']:x for x in M.surfaces};out=[]
    actors={}
    if body is not None:
        need(doc['body_review_sha256']==body['packet_sha256'],'foreign exact body contact material source')
        rigs=SBA.source_rig_map(P,S,data,base);SBA.validate(P,S,rigs,body['materials'],body['path'],SBA.commitment(data),capture=doc['capture_class'])
        actors=SBA.calibrated_actors(M,rigs,body['materials'],body['path'])
    # Existing per-tick native support check and actual independently
    # calibrated load proof must be clear, not a caller's generic boolean.
    # A source trace alone cannot replace whole-body support dynamics.
    hard=('SUP-01','SUP-02','SUP-03','SUP-04','SUP-05','SUP-07','SUP-08','SUP-09','SUP-11','SUP-12')
    force_scope_complete=all(any(q['rule']==r and q['verdict']=='PASS' and q.get('evidence',{}).get('kind')=='measured' for q in support_rows) and not any(q['rule']==r and q['verdict'] not in ('PASS','NOT APPLICABLE') for q in support_rows) for r in hard)
    # An independent pressure trace must support the ACTUAL whole body
    # at each endpoint; a declared aggregate load or feasible LP alone
    # cannot validate the supplied observed load distribution.
    balances={}
    parcel_calibrations={} if parcel_calibrations is None else parcel_calibrations
    if body is not None and force_scope_complete:
        from motion.grounded_jump_force import force_traces
        for who in actors:
            rows={cid:v for cid,v in doc['contacts'].items() if v['kind']=='sole' and v['actor']==who}
            primary={cid:ct for cid,ct in claims.items() if any(ct[k].get('actor')==who and ct[k].get('patch') in ('Lsole','Rsole') for k in ('a','b')) and ct['mode']=='plant'}
            if not rows or set(rows)!=set(primary) or who not in doc['body_parcels'] or who not in parcel_calibrations:continue
            # Only primary soles and exact redundant auxiliary ground
            # touch may occur. Any hand/body/external force holds.
            unrelated=[]
            for cid,ct in claims.items():
                a,b=next(((ct[x],ct[y]) for x,y in ('ab','ba') if ct[x].get('actor')==who),({},{}))
                if not a or cid in primary:continue
                if ct['mode']!='touch' or a.get('patch') not in {z+n for z in 'LR' for n in ('heel','ball','toe')} or 'surface' not in b or (ct.get('load') or {}).get('claim') is not None:unrelated.append(cid);continue
                # exact redundant same-side primary full interval
                r=[p for p in rows.values() if p['patch'][0]==a['patch'][0] and p['receiver']==b['surface'] and p['scope'][0]<=ct['i']['hold'][0] and p['scope'][1]>=ct['i']['hold'][1]]
                if len(r)!=1:unrelated.append(cid)
            if unrelated:continue
            cals=parcel_calibrations[who];pin=doc['body_parcels'][who]
            need(cals['evidence']['sha256']==pin['sha256'] and cals['rig_sha256']==data['skeletons'][who]['sha256'],'foreign exact independently rederived parcel source or rig')
            need(cals['evidence']['kind']==('unverified-calibration' if doc['capture_class']=='INDEPENDENT_MEASURED' else 'synthetic-fixture'),'incorrect numerical parcel capture marker')
            C,A,H,E,*_=force_traces(M,cals,who);F=cals['mass_kg']*(A+np.asarray([0.,9.81,0.]))
            measured={}
            for cid,r in rows.items():
                ct=claims[cid];a,b=next(((ct[x],ct[y]) for x,y in ('ab','ba') if ct[x].get('actor')==who),({},{}))
                if a.get('patch')!=r['patch'] or b.get('surface')!=r['receiver'] or ct['i']['hold']!=r['scope']:continue
                patch=M.patch(who,r['patch']);Q=M.place(who,patch,patch['points']);sid=r['receiver'];o,g=by[surfaces[sid]['object'],sid]
                if not o.static:continue
                Z=o.into(Q);Z=Z-g.height(Z)[:,:,None]*g.n;world=np.einsum('nij,nkj->nki',o.R,Z)+o.p[:,None];centers=world.mean(1)
                for t in r['traces']:
                    i=t['i'];measured.setdefault(i,[]).append((cid,np.asarray(t['force_N'],float),np.asarray(t['moment_Nm'],float),centers[i]))
            ok=np.zeros(M.n-1,bool)
            for i,terms in measured.items():
                wanted={cid for cid,r in rows.items() if r['scope'][0]<=i and i+1<=r['scope'][1]}
                if not wanted or {t[0] for t in terms}!=wanted:continue
                for tick in (i,i+1):
                    total=sum((f for _,f,_,_ in terms),np.zeros(3));torque=sum((q+np.cross(z-C[tick],f) for _,f,q,z in terms),np.zeros(3))
                    if np.linalg.norm(total-F[tick])>1e-7 or np.linalg.norm(torque-H[tick])>E[tick]+1e-9:break
                else:ok[i]=True
            balances[who]=ok
    for name,row in doc['contacts'].items():
        keys(row,'kind receiver region limits scope traces actor part patch prop base center_of_mass_local_m material_contact_model','calibrated bearing contact row')
        sid=row['receiver'];need(sid in surfaces,'foreign named bearing surface')
        s=surfaces[sid];oid=s['object'];need(SWA.same(source_face(world,oid,sid),s),'foreign current independently documented bearing material')
        wait((oid,sid) in by,'bearing plane not exact open canonical geometry')
        O,G=by[oid,sid];region=SWW.Polygon(dict(id='exact-certified-contact-region',object=oid,local=row['region']))
        wait(O.static and isinstance(G,SWW.Polygon),'unsupported moving/closed receiver')
        limits=row['limits'];need(num(limits['mu']) and limits['mu']<=s['friction']['value'],'source friction capacity exceeds calibrated receiver')
        lo,hi=row['scope'];need(type(lo) is int and type(hi) is int and 0<=lo<hi<M.n and len(row['traces'])==hi-lo,'incomplete continuous bearing interval roster')
        need(all(type(t['i']) is int and t['i']==i for i,t in enumerate(row['traces'],lo)),'foreign/missing continuous bearing interval tick')
        clear=np.zeros(M.n-1,bool)
        if row['kind']=='sole':
            need(row['material_contact_model']=='INDEPENDENT_WHOLE_PART_CONTACT_LOCALIZATION','flat body contact localization not independently measured')
            need(name in claims and row['actor'] in actors and row['prop'] is None and row['base'] is None and row['center_of_mass_local_m'] is None,'foreign primary sole record')
            ct=claims[name];a,b=next(((ct[x],ct[y]) for x,y in ('ab','ba') if ct[x].get('actor')==row['actor'] and ct[y].get('object')==oid),({},{}))
            need(a.get('part')==row['part'] and a.get('patch')==row['patch'] and a.get('patch') in ('Lsole','Rsole') and b.get('surface')==sid and ct['i']['hold']==row['scope'],'wrong exact named primary sole/actor/face/clock')
            A=actors[row['actor']];patch=M.patch(A.w,row['patch']);need(patch and patch['part']==row['part'],'wrong exact calibrated sole part')
            # AUX touch is not an additional force. Exact current SUP
            # scope must positively resolve this primary calibrated load.
            if force_scope_complete:
                current=[q for q in support_rows if q['rule']=='SUP-11' and q.get('entity')==A.w+'|'+sid and q.get('unit')=='contact']
                actual_load=any(q['verdict']=='PASS' and name in q.get('units',[]) and q.get('evidence',{}).get('kind')=='measured' for q in current)
                if actual_load and A.w in balances:
                    pp=M.place(A.w,patch,patch['points'])
                    for trace in row['traces']:
                        i=trace['i'];clear[i]=bool(balances[A.w][i]) and sole_interval(M,A,row['part'],O,G,region,trace,limits,bounds,ct,pp)
            identity=dict(actor=A.w,part=row['part'],object=oid,geometry=sid)
        elif row['kind']=='static-prop-base':
            need(row['material_contact_model']=='INDEPENDENT_FINITE_STATIC_BASE_CONTACT','source static base contact scope not independently measured')
            need(row['actor'] is None and row['part'] is None and row['patch'] is None and name=='static-prop:'+row['prop']+':'+sid and row['scope']==[0,M.n-1],'wrong source static prop bearing scope')
            k=(row['prop'],row['prop']+'/closed-volume');need(k in by,'native static prop closed geometry unavailable')
            o,g=by[k];prop=SWO.Shape(o,g);receiver=SWO.Shape(O,G)
            q,face=prop_region(M,S,prop,G,row['base']);com=np.asarray(row['center_of_mass_local_m'],float)
            need(com.shape==(3,) and np.isfinite(com).all() and np.all(g.solid.normals@com<=g.solid.offsets),'independent calibrated static prop COM outside exact volume')
            # Gravity equilibrium on exact support. Static-only lane, no
            # unknown external force or unmodeled inertial claim accepted.
            pp,RR,_=o.at(0,0.);cc=com@RR.T+pp;centroid=face.points.mean(0)@RR.T+pp
            F=np.asarray([0.,q['mass']['value']*9.81,0.])
            for trace in row['traces']:
                i=trace['i'];force=np.asarray(trace['force_N'],float);moment=np.asarray(trace['moment_Nm'],float)
                # Moment measured ABOUT exact source base centroid. No
                # inferred COM or external torque for ordinary static prop.
                eq=np.linalg.norm(force-F)<=1e-7 and np.linalg.norm(moment-np.cross(cc-centroid,F))<=1e-7
                if eq:clear[i]=prop_interval(M,S,prop,receiver,row['base'],region,trace,limits,bounds)
            identity=dict(objects=[o.id,O.id],geometries=[g.id,sid])
        else:raise ValueError('unsupported finite bearing class')
        out.append(dict(**identity,source_contact=name,clear_intervals=[list(r) for r in T.runs(clear)],held_intervals=[list(r) for r in T.runs(~clear)],full_contact_scope_clear=bool(clear[lo:hi].all())))
    return dict(format=RULES,motion_commitment=bounds.motion_commitment,scope=out,physical_release=False,visual_approved=False)

def lane_scope(authority,body_world):
    """Filter a DERIVED numeric view, never the original signed packet.
    Whole mixed roster and raw parcel roots are already revalidated by
    live_review. A world-only consumer neither borrows nor needs an actor
    material verdict; a body-only consumer cannot use static prop contact.
    """
    d=copy.deepcopy(authority['doc']);kind='sole' if body_world else 'static-prop-base'
    d['contacts']={k:v for k,v in d['contacts'].items() if v['kind']==kind}
    if not body_world:
        d['body_parcels']={};d['body_review_sha256']=None;cal={}
    else:
        actors={v['actor'] for v in d['contacts'].values()}
        d['body_parcels']={k:v for k,v in d['body_parcels'].items() if k in actors}
        cal={k:v for k,v in authority['parcel_calibrations'].items() if k in actors}
        need(set(cal)==set(d['body_parcels'])==actors,'incomplete verified exact mixed packet body parcel roster')
    return d,cal

def apply(c,data,base,result,bounds,world,body):
    authority=live_review(c,world)
    if authority is None:return result
    d,cal=lane_scope(authority,body is not None)
    if not d['contacts']:return result
    if body is not None:
        import bodies
        rows=bodies.g_support(c)
    else:rows=[]
    proof=prove(data,base,bounds,world,body,d,rows,parcel_calibrations=cal)
    latest=live_review(c,world);need(latest is not None and latest['packet_sha256']==authority['packet_sha256'] and latest['record_scope']==authority['record_scope'] and latest.get('parcel_calibrations',{})==authority.get('parcel_calibrations',{}) and latest.get('actual_target')==authority.get('actual_target'),'bearing source changed during contact proof')
    for s in proof['scope']:
        by=[]
        for p in result['pairs']:
            if body is not None:
                if all(s[k]==p[k] for k in ('actor','part','object','geometry')):by.append(p)
            else:
                if set(zip(s['objects'],s['geometries']))==set(zip(p['objects'],p['geometries'])):by.append(p)
        need(len(by)==1,'foreign calibrated contact pair scope')
        p=by[0];state=np.full(result['native_samples']-1,'UNMAPPED',dtype='<U40')
        for k,sp in p['intervals'].items():
            for l,h in sp:state[l:h+1]=k
        need(not np.any(state=='UNMAPPED'),'incomplete original pair scope')
        for l,h in s['clear_intervals']:
            for i in range(l,h+1):
                if state[i] in ('CONTACT_MATERIAL_HOLD','EXPANDED_ENVELOPE_HOLD'):state[i]='CALIBRATED_BEARING_CONTACT'
        p['intervals']=SWW.B.ranges(state);p['full_clear']=bool(np.all(np.isin(state,['CALIBRATED_CLEAR','CALIBRATED_BEARING_CONTACT'])))
    counts={}
    for p in result['pairs']:
        for k,sp in p['intervals'].items():counts[k]=counts.get(k,0)+sum(h-l+1 for l,h in sp)
    result.update(categories=counts,full_clear=all(p['full_clear'] for p in result['pairs']),bearing_source_review_sha256=authority['packet_sha256'],bearing_numeric_scope_sha256=sha(proof),bearing_actual_target_sha256=sha(authority.get('actual_target')))
    return result
