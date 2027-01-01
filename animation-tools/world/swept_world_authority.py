"""Independent source documentary finite world/material/path calibration.

Pre-motion guard binds stable intended plan/stage semantic content and independently
anticipated native motion, eliminating source-grant/graph-fingerprint cycles.
The live verifier independently replays and binds the current full manifest pins. After actual
motion, reconstruct all finite world geometry and exact continuous rigid
model bounds. Measured source outer/path errors are explicit; a numeric
clearance candidate is NOT proof of contact, actual actor material or force.
No material, friction, load, opacity or instrument facts are fabricated.
"""
import math
import numpy as np
from world import swept_body_authority as SBA,background_plan as B,prop_continuity as PCW,geometry_roles as GR,swept_source_intent as SI
from gates import swept_world_support as SWW
from finish import production_cels as PC
from motion import worker as W
from plan import schema as PS
from grey3d.motion3_clock import MotionClock,exact_index,rational
from studio import signer as SG,source_review_identity as SRI

PACKET='swept-world-source-review-2';LEGACY_PACKET='swept-world-source-review-1';MATERIAL='swept-world-material-source-1';PATH_SOURCE='swept-world-path-source-1'
RULES='swept-world-calibration-2';NUMERIC='swept-world-calibrated-geometry-1';WORKER='world/swept_world_authority.py'
INTERPOLANT='SHORTEST_RIGID_OBJECT_QUATERNION_LINEAR_ORIGIN_DEFINED_MODEL_ONLY'
need=PC.need;wait=PC.wait
def digest(x):return W.sha(W.canon(x))
def same(a,b):return W.canon(a)==W.canon(b)
def number(v):return type(v) in (int,float) and math.isfinite(v) and v>=0
def text(v):return isinstance(v,str) and bool(v.strip())
def keys(x,s,label):need(type(x) is dict and set(x)==set(s.split()),'wrong exact '+label+' schema')
def by(rows,label):
    d={x['id']:x for x in rows};need(len(d)==len(rows),'duplicate '+label+' identity');return d

def work(P,S,expected):
    need(P['format']=='plan-2' and P['plan_sha256']==PS.sha({k:v for k,v in P.items() if k!='plan_sha256'}) and S['format']=='stage-1' and S['source']['plan_sha256']==P['plan_sha256'] and PC.hx(expected),'foreign exact source plan/stage/anticipated native motion')
    clock=MotionClock(S['hz'],S['samples_n']);per=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'source world native clock')
    need(clock.terminal_i==P['timing']['frames']*per,'foreign native world clock')
    wait(clock.samples_n<=30000 and len(S['objects'])+len(S['things'])<=128,'explicit calibrated world clock/object resource budget')
    objects=by(S['objects'],'stage set');props=by(S['things'],'stage prop');surfaces=by(S['surfaces'],'stage surface')
    need(not set(objects)&set(props) and all(v['object'] in objects for v in surfaces.values()) and bool(objects),'foreign native set/prop identity')
    result={}
    for oid,o in sorted(objects.items()):
        faces=[v for v in surfaces.values() if v['object']==oid]
        wait(faces and o['static'] is True,'stationary stage object missing exact finite boundary')
        result[oid]=dict(role='stage-set',shape=None,material_source=None,surfaces=faces,static_transform=dict(p=o['p'],q=o['q']))
    for oid,o in sorted(props.items()):
        result[oid]=dict(role='stage-prop',shape=o['shape'],material_source=o.get('material_source'),material=o.get('material'),surfaces=None,static_transform=None)
    return dict(plan_sha256=P['plan_sha256'],stage_sha256=digest(S),motion_commitment=expected,hz=S['hz'],interval_start_i=[0,clock.terminal_i],objects=result)

def common(d,w,capture,fmt):
    need(d['format']==fmt and d['capture_class']==capture and all(d[k]==w[k] for k in ('plan_sha256','stage_sha256','motion_commitment','hz','interval_start_i')),'foreign exact source world material/path clock or commitment')
    wait(all(text(d[k]) for k in ('instrument','source_identity','method','source_reference')),'independent documentary material/path origin required')
    if capture=='INDEPENDENT_MEASURED':
        methods={'CALIBRATED_FINITE_BOUNDARY_OUTER_CONTAINMENT','INDEPENDENT_CERTIFIED_FINITE_MATERIAL_OUTER_MODEL'} if fmt==MATERIAL else {'CALIBRATED_RIGID_PATH_TRACKING_WITH_CONTINUOUS_INTERVAL_ERROR','INDEPENDENT_CERTIFIED_SHORTEST_RIGID_INTERPOLANT'}
        wait(d['method'] in methods,'unsupported independent world calibration method; nominal model not instrument evidence')

def face_models(d,expected,oid):
    rows=d['faces'];need(type(rows) is list and rows,'missing complete finite material face roster')
    faces=[];refs={}
    for r in rows:
        keys(r,'surface role material_reference outer_error_m evidence_ref','world measured finite face')
        s=r['surface'];keys(s,'id object material friction local','finite native surface')
        k=s['id'];need(s['object']==oid and k not in refs and isinstance(k,str) and k and r['role'] in ('SUPPORT_CANDIDATE','MATERIAL_BOUNDARY'),'foreign/unknown physical material surface')
        wait(text(s['material']) and s['material'] not in ('unknown','not stated') and text(r['material_reference']) and text(r['evidence_ref']) and number(r['outer_error_m']),'actual named finite material outer source missing')
        B.polygon(s['local'],k);refs[k]=r;faces.append(s)
    if expected['role']=='stage-set':
        need(same(by(faces,'documented faces'),by(expected['surfaces'],'exact stage faces')),'documented set vertices/material/friction differ from exact stage')
    else:
        wait(expected['material_source'] is not None and expected['material']==expected['material_source']['id'],'native prop lacks exact independently documented material identity')
        need(all(s['material']==expected['material'] for s in faces),'foreign documented prop material')
        PCW.hull_shape({'id':oid,'shape':expected['shape']},faces)
    # Use the exact existing SWW finite shape kernel to ensure the
    # independently documented topology matches what the current checker uses.
    polys=[SWW.Polygon(s) for s in faces]
    wait(all(p.planar for p in polys),'nonplanar finite source material held')
    closed=None
    try:closed=SWW.Convex(polys)
    except (ValueError,ArithmeticError):pass
    if d['topology']=='CLOSED_CONVEX_VOLUME':
        wait(closed is not None,'documented volume not a complete exact outward closed convex boundary')
        # Independent exact unrounded manifold verifies no hidden weld/face.
        GR.closed_volume(faces);geometries={closed.id:dict(radius_m=SWW.radius_of(closed),outer_error_m=max(r['outer_error_m'] for r in rows),faces=sorted(refs))}
    else:
        wait(d['topology']=='FINITE_OPEN_SURFACES' and closed is None and expected['role']=='stage-set','unknown or contradictory finite material occupancy; closed prop cannot be treated as sheets')
        geometries={p.id:dict(radius_m=SWW.radius_of(p),outer_error_m=refs[p.id]['outer_error_m'],faces=[p.id]) for p in polys}
    return faces,refs,geometries

def path_rows(doc,w,oid,model):
    keys(doc,'geometry_sha256 static expected_transforms intervals evidence_ref','world continuous object reference')
    need(doc['geometry_sha256']==model['geometry_sha256'] and type(doc['static']) is bool and text(doc['evidence_ref']),'foreign geometry/path reference scope')
    n=w['interval_start_i'][1]+1;T=doc['expected_transforms']
    need(type(T) is list and len(T)==(1 if doc['static'] else n),'missing continuous object transform model')
    for t in T:
        keys(t,'p q','source rigid model transform');B.array(t['p'],(3,),'source object origin');B.rot(t['q'])
    if model['static_transform'] is not None:need(doc['static'] and T==[model['static_transform']],'documented fixed set moves or changes origin')
    if model['opening_surface'] is not None:
        # Held/transported physical initial attachment is not a metric
        # support assumption. Check only exact explicitly staged placement.
        need(np.allclose(T[0]['p'],model['opening_surface'],atol=1e-8,rtol=0),'documentary prop opening origin differs from exact support placement')
    rows=doc['intervals'];need(type(rows) is list and len(rows)==n-1,'missing continuous rigid object interval coverage')
    model_obj=SWW.WorldObject(dict(id=oid,static=doc['static'],transforms=T),n)
    out=[]
    for i,r in enumerate(rows):
        keys(r,'i origin_error_m orientation_error_rad max_model_origin_travel_m max_model_rotation_rad evidence_ref','world continuous source interval')
        need(type(r['i']) is int and r['i']==i and text(r['evidence_ref']) and all(number(r[k]) for k in ('origin_error_m','orientation_error_rad','max_model_origin_travel_m','max_model_rotation_rad')) and r['orientation_error_rad']<=math.pi and r['max_model_rotation_rad']<=math.pi+1e-8,'invalid/missing exact calibrated interval')
        t=float(model_obj.translation[i]);a=float(model_obj.angle[i])
        need(t<=r['max_model_origin_travel_m']+1e-8 and a<=r['max_model_rotation_rad']+1e-8,'actual shortest rigid model exceeds independent source path domain')
        shapes={}
        for sid,g in model['geometries'].items():
            radius=g['radius_m'];inflate=g['outer_error_m']+r['origin_error_m']+2*radius*math.sin(r['orientation_error_rad']/2)
            shapes[sid]=dict(model_travel_upper_m=t+a*radius,source_outer_path_error_upper_m=inflate,geometry_outer_error_m=g['outer_error_m'])
        out.append(dict(i=i,origin_travel_m=t,rotation_rad=a,origin_error_m=r['origin_error_m'],orientation_error_rad=r['orientation_error_rad'],shapes=shapes))
    return out

def validate(P,S,materials,path,expected,*,capture):
    need(capture in ('SYNTHETIC_NUMERIC','INDEPENDENT_MEASURED'),'unknown source measurement class')
    w=work(P,S,expected);need(set(materials)==set(w['objects']),'incomplete exact source finite object material roster')
    keys(path,'format capture_class plan_sha256 stage_sha256 motion_commitment hz interval_start_i interpolant coverage instrument source_identity method source_reference objects','world continuous path source')
    need(path['interpolant']==INTERPOLANT and path['coverage']=='COMPLETE_CONTINUOUS_NATIVE_INTERVAL_RIGID_WORLD_BOUNDARY' and set(path['objects'])==set(materials),'foreign/interpolant/incomplete source object path coverage');common(path,w,capture,PATH_SOURCE)
    models={};supports=by(S['surfaces'],'stage supports')
    st_objs=by(S['objects'],'native set')
    props=by(S['things'],'native prop')
    for oid,e in w['objects'].items():
        d=materials[oid];keys(d,'format capture_class plan_sha256 stage_sha256 motion_commitment hz interval_start_i object topology material_coverage native_material_source instrument source_identity method source_reference faces','world finite material source')
        need(d['object']==oid and d['material_coverage']=='FULL_FINITE_PHYSICAL_BOUNDARY_OUTER_CONTAINMENT','foreign/incomplete actual source finite material scope');common(d,w,capture,MATERIAL)
        need(same(d['native_material_source'],e['material_source']),'foreign exact native material source reference')
        faces,refs,geometries=face_models(d,e,oid)
        opening=None
        if oid in props and 'surface' in props[oid]['at']:
            a=props[oid]['at'];s=supports[a['surface']];o=st_objs[s['object']]
            v,n=B.polygon(s['local'],s['id']);R=B.rot(o['q']);p=np.asarray(o['p']);v=v@R.T+p;n=R@n
            wait(n[1]>B.EPS,'unknown source initial bearing normal')
            x,z=a['p'];y=float(v[0,1]-(n[0]*(x-v[0,0])+n[2]*(z-v[0,2]))/n[1])
            need(B.inside(v,n,np.array([x,y,z])),'prop initial finite support does not contain origin');opening=[x,y,z]
        models[oid]=dict(topology=d['topology'],faces=faces,roles={k:r['role'] for k,r in refs.items()},geometry_sha256=GR.geometry_digest(faces),static_transform=e['static_transform'],opening_surface=opening,geometries=geometries)
    for q in S['people']+[dict(surface=x['at']['surface']) for x in S['things'] if 'surface' in x['at']]:
        sid=q['surface'];oid=supports[sid]['object'];wait(models[oid]['roles'][sid]=='SUPPORT_CANDIDATE','initial bearing lacks exact independent material support role')
    wait((w['interval_start_i'][1])*sum(len(o['geometries']) for o in models.values())<=500000,'calibrated world full interval geometry budget; no silent sampling')
    transport={'take','give','carry','lift','put_down','drop','throw','release','forced_release','grip'}
    for oid,model in models.items():
        po=path['objects'][oid]
        if not po['static']:
            # This bounded documentary branch never invents an ambient prop
            # drive from a changing transform. Existing exact source prop
            # lifecycle remains mandatory; unsupported implicit motion held.
            ev=[a for a in P['actions'] if a.get('role')=='told' and a.get('target')==oid and a.get('verb') in transport]
            wait(oid in props and ev,'moving finite source object lacks exact explicit source transport/contact event')
            per=exact_index(rational(w['hz'])/rational(P['timing']['hz']),'world source frame/native tick')
            model['source_transport_actions']=[dict(action=a['id'],i=[x*per for x in P['timing']['actions'][a['id']]['f']]) for a in ev]
        else:model['source_transport_actions']=[]
        model['intervals']=path_rows(po,w,oid,model)
        if not po['static']:
            wait(all((r['origin_travel_m']<=1e-8 and r['rotation_rad']<=1e-8) or any(v['i'][0]<=r['i']<v['i'][1] for v in model['source_transport_actions']) for r in model['intervals']),'native object movement outside exact source transport action windows; causal continuation unsupported')
    return w,models

def numeric(P,S,M,materials,path,*,capture):
    expected=SBA.commitment(M)
    w,models=validate(P,S,materials,path,expected,capture=capture)
    clock=MotionClock.from_motion(M);clock.require_ticks(M['samples'])
    need(M['parents']['stage']==digest(S) and M['basis']=='rh-yup-m' and M['format']=='motion-3' and M['hz']==S['hz'] and clock.samples_n==S['samples_n'],'foreign native motion/stage')
    objects=by(M['objects'],'actual native world');faces=by(M['surfaces'],'actual native surfaces')
    need(set(objects)==set(models) and set(faces)=={f['id'] for v in models.values() for f in v['faces']},'actual native world object/surface missing or foreign')
    for oid,o in objects.items():
        p=path['objects'][oid];r=models[oid]
        need(o['static']==p['static'] and same(o['transforms'],p['expected_transforms']) and same(by(r['faces'],'measured faces'),{sid:v for sid,v in faces.items() if v['object']==oid}),'actual native object pose/geometry differs from independent source scope')
    for c in M.get('contacts',[]):
        for a,b in ((c['a'],c['b']),(c['b'],c['a'])):
            if 'surface' not in b:continue
            sid=b['surface'];oid=b.get('object');need(sid in faces and faces[sid]['object']==oid and oid in models,'foreign actual world contact geometry')
            if c['mode'] in ('plant','slide','rest'):wait(models[oid]['roles'][sid]=='SUPPORT_CANDIDATE','actual native bearing not independently calibrated as source support')
    return dict(format=NUMERIC,clock=dict(hz=M['hz'],samples_n=clock.samples_n),motion_commitment=expected,source_scope=w,
        objects={oid:{k:r[k] for k in ('topology','geometry_sha256','geometries','intervals','source_transport_actions')} for oid,r in models.items()},
        capture_class=capture,numeric_geometry_outer_bound_contract_verified=True,numeric_path_bound_contract_verified=True,real_measurement_authority=False,
        actual_body_world_clearance=False,actual_contact_material_approved=False,actual_friction_load_opacity_approved=False,production_release=False)

def signing_subject(d,stage):
    need(d.get('format')==PACKET and same(d.get('stage'),stage),'world source signature requires current stable semantic stage intent, not old artifact pin')
    return SI.signing_target(stage)

def author_facts(d,project,stage):
    subject=signing_subject(d,stage)
    return SG.facts(action='author-swept-world-finite-material-and-path-semantic-intent',project=project,artifact=subject['id'],version=subject['version'],fingerprint=subject['fp'],sha256=subject['sha256'],gate='swept-world-support',rule_version=RULES,unit='object',units=sorted(d['materials']),decision='authored-independent-finite-material-and-rigid-path-reference-roster-on-stable-intended-stage-semantics',evidence=digest({k:v for k,v in d.items() if k not in ('author_statement','approval')}))

def reviewer_facts(d,project,stage):
    subject=signing_subject(d,stage)
    return SG.facts(action='review-swept-world-finite-material-and-path-semantic-intent',project=project,artifact=subject['id'],version=subject['version'],fingerprint=subject['fp'],sha256=subject['sha256'],gate='swept-world-support',rule_version=RULES,unit='object',units=sorted(d['materials']),decision='independently-reviewed-finite-material-and-rigid-path-reference-roster-on-stable-intended-stage-semantics',evidence=digest({k:v for k,v in d.items() if k!='approval'}))

def verify_signers(d,project,stage,trust,ledger,source_owner_key):
    from character.common import signature_problem
    a=d.get('author_statement');r=d.get('approval')
    wait(type(a) is dict and type(r) is dict,'independent source material/path author and reviewer signatures missing')
    for q,f,label in ((a,author_facts(d,project,stage),'author'),(r,reviewer_facts(d,project,stage),'reviewer')):
        need(set(q)==set(SG.FORM)|{'sig'} and all(same(q[k],v) for k,v in f.items() if k not in ('signer','key_id','event','time')),'foreign current signed world '+label+' facts')
        need(not signature_problem(q,'reviewer',trust,ledger),'invalid enrolled world '+label+' signature')
        role=SG.verify({k:v for k,v in q.items() if k!='sig'},q['sig'],trust,'reviewer');need(role in ('owner','reviewer') if label=='author' else role=='reviewer','actual independent world reviewer required')
    need(text(d['author']) and d['author']==a['signer'] and a['signer']!=r['signer'] and a['event']!=r['event'],'self-reviewed world source packet')
    SRI.apart(r['key_id'],a['key_id'],source_owner_key)
    return True

def guard_roster(rec,guards):
    packets=[]
    for i in guards:
        if rec[i][1]['kind']=='data' and rec[i][0].suffix=='.json':
            d=SBA.data(rec,i)
            if isinstance(d,dict):
                need(d.get('format')!=LEGACY_PACKET,'obsolete artifact-fingerprint signed world packet; fresh semantic-intent review required')
                if d.get('format')==PACKET:packets.append((i,d))
    if not packets:return set()
    need(len(packets)==1,'duplicate swept world source review packet')
    i,d=packets[0];ids=[i,d['path']['id'],*[r['id'] for r in d['materials'].values()]]
    need(len(ids)==len(set(ids)) and set(ids)<=set(guards),'missing/aliased/selected-not-guard-only finite world documentary source')
    return set(ids)

def current_intent_binding(m,c,rec,direct,guards,packet_id,*,result_id=None):
    """Structural source semantic binding (not source material/reviewer approval).
    Shared helper verifies current owner root plus current independent adaptive
    stage replay. No old signature/manifest fingerprint is reused.
    """
    return SI.bind(m,c,rec,direct,guards,packet_id,expected_format=PACKET,result_id=result_id)

def review_scope(m,c,rec,direct,guards,*,result_id=None):
    """Exact source-only guard for an actual native solve. No packet means
    no authority. Synthetic capture cannot become production even if signed.
    No new mandatory approval on the movement itself (avoids a cycle).
    """
    roster=guard_roster(rec,guards)
    if not roster:return None
    need(not set(direct)&set(guards) and all(i in rec for i in roster),'foreign selected/guard source scope')
    ids=[i for i in roster if SBA.data(rec,i)['format']==PACKET];need(len(ids)==1,'exact source world review packet')
    i=ids[0];d=SBA.data(rec,i)
    keys(d,'format capture_class project_identity plan stage materials path motion_commitment author author_statement approval','world material/path source packet')
    wait(d['capture_class']=='INDEPENDENT_MEASURED','synthetic world numerical source cannot become actual material/continuous path authority')
    wait(m.trust.resolve()==SG.PINNED.resolve(),'disposable fixture trust cannot authorize actual finite world source calibration')
    wait(m.source_ok(),'current owner source scope required')
    need(same(d['project_identity'],m.source_scope()['identity']),'foreign exact source world project')
    binding=current_intent_binding(m,c,rec,direct,guards,i,result_id=result_id)
    p=binding['actual_plan']['id'];s=binding['actual_stage']['id']
    P,S=SBA.data(rec,p),SBA.data(rec,s)
    need(binding['actual_plan']==PC.pin(rec[p][1]) and binding['actual_stage']==PC.pin(rec[s][1]),'current exact plan/stage runtime pins differ')
    for j in roster:
        SBA.approved_source_root(m,rec,j)
        need(result_id is None or result_id not in m._all_upstream(j),'cyclic world material/path source self-proof')
    materials={}
    for oid,q in d['materials'].items():
        j=SBA.current_id(rec,q,'data',roster);materials[oid]=SBA.data(rec,j)
    j=SBA.current_id(rec,d['path'],'data',roster);path=SBA.data(rec,j)
    validate(P,S,materials,path,d['motion_commitment'],capture=d['capture_class'])
    # A stage's explicit prop material hash must really resolve to a current
    # selected source ancestor, not a plausible free-text identifier or
    # evidence hidden in guard-only/unrelated artifacts.
    ancestry=m._upstream(s);source_materials=[]
    for prop in S['things']:
        h=prop['material_source']['sha256']
        hits=[j for j in ancestry if j in rec and rec[j][1]['sha256']==h and rec[j][1]['kind']=='data' and not rec[j][1]['draft']]
        wait(len(hits)==1,'native prop material source bytes absent/ambiguous in exact selected ancestry '+prop['id'])
        source_materials+=hits
    verify_signers(d,m.project,d['stage'],m.trust,m.ledger(),m.d['source']['key_id'])
    PC.approved(c,m,list(dict.fromkeys([p,s,*sorted(roster),*source_materials])))
    return dict(plan=P,stage=S,materials=materials,path=path,expected_motion=d['motion_commitment'],packet_sha256=rec[i][1]['sha256'],guard_ids=sorted(roster),record_scope=rec,actual_target=binding)

def live_review(c):
    from manifest import Manifest
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id]
    need(a['kind']=='motion','world calibration actual consumer must be motion artifact')
    direct=PC.selected(a);guards=PC.guarded(a)
    if not any(m.d['artifacts'].get(i,{}).get('kind')=='data' for i in guards):return None
    rec=PC.exact(m,c,c.id);need(all(c.m.d['artifacts'].get(i)==r for i,(_,r) in rec.items()),'current world source context changed')
    result=review_scope(m,c,rec,direct,guards,result_id=c.id)
    if result is not None:
        ledger=c.m.ledger();accepted=m.ledger();need(all(k not in ledger or ledger[k]==v for k,v in accepted.items()),'world signature event replay changed');ledger.update(accepted)
    return result

def actual_scope(c,M,authority):
    """Only current independently rederived signed source+numeric model.
    No promotion of SWW-02, actual contact/actor material or release proof;
    a later independent calibrated pair clearance checker must consume the
    per-shape exact outer Hausdorff error bounds and preserve prior failures.
    """
    now=live_review(c);wait(now is not None and now['packet_sha256']==authority['packet_sha256'] and now['record_scope']==authority['record_scope'] and now['actual_target']==authority['actual_target'],'current independent world authority absent/changed')
    need(SBA.commitment(M)==now['expected_motion'],'actual native motion differs from independently anticipated rigid path')
    need(same(M,SBA.data(now['record_scope'],c.id)),'actual world motion not current registered bytes')
    numeric_result=numeric(now['plan'],now['stage'],M,now['materials'],now['path'],capture='INDEPENDENT_MEASURED')
    latest=live_review(c);need(latest is not None and latest['packet_sha256']==now['packet_sha256'] and latest['record_scope']==now['record_scope'] and latest['actual_target']==now['actual_target'],'world source changed during exact numeric calibration')
    return dict(numeric_result,source_review_sha256=now['packet_sha256'],documentary_authority_verified=True,actual_target=now['actual_target'])

class WorldBounds:
    """Exact canonical numerical per-interval bounds for both SWW and SWO.
    This data helper makes NO clearance decision. Consumers must call the
    live current_world_bounds wrapper for documentary source authority,
    then independently measure actual pair distances/contact scope.
    """
    def __init__(self,M,doc):
        from types import SimpleNamespace
        need(doc['format']==NUMERIC and doc['motion_commitment']==SBA.commitment(M) and doc['production_release'] is False and doc['actual_contact_material_approved'] is False,'foreign current numerical world calibration scope')
        clock=MotionClock.from_motion(M);need(doc['clock']==dict(hz=M['hz'],samples_n=clock.samples_n),'wrong exact current world clock')
        # Reuse SWW's actual canonical finite geometry selection, also used
        # by the independent SWO kernel. No caller-supplied shape alias.
        geom,unknown=SWW.geometry(SimpleNamespace(data=M,n=clock.samples_n,surfaces=M['surfaces'],contacts=M.get('contacts',[])))
        wait(not unknown,'unknown finite world geometry cannot supply complete calibrated source scope')
        models=doc['objects'];expected={}
        for o,s in geom:
            expected.setdefault(o.id,{})
            need(s.id not in expected[o.id],'duplicate canonical world shape')
            expected[o.id][s.id]=(o,s)
        need(set(expected)==set(models),'foreign/incomplete actual canonical world shape objects')
        rows={};self._interval_count=clock.samples_n-1
        for oid,shapes in expected.items():
            r=models[oid];need(set(shapes)==set(r['geometries']) and len(r['intervals'])==self._interval_count,'missing exact canonical source shape/interval')
            for sid,(o,s) in shapes.items():
                g=r['geometries'][sid];radius=SWW.radius_of(s)
                actual_faces=sorted(v.id for v in s.faces) if isinstance(s,SWW.Convex) else [s.id]
                need(abs(g['radius_m']-radius)<=1e-9 and g['faces']==actual_faces and number(g['outer_error_m']),'foreign exact shape radius/face roster')
                for i,v in enumerate(r['intervals']):
                    need(v['i']==i and set(v['shapes'])==set(shapes) and all(number(v[k]) for k in ('origin_travel_m','rotation_rad','origin_error_m','orientation_error_rad')) and v['orientation_error_rad']<=math.pi,'invalid exact world calibration interval')
                    t=float(o.translation[i]);a=float(o.angle[i]);need(abs(v['origin_travel_m']-t)<=1e-9 and abs(v['rotation_rad']-a)<=1e-9,'actual canonical nominal path differs from bound receipt')
                    q=v['shapes'][sid];inflate=g['outer_error_m']+v['origin_error_m']+2*radius*math.sin(v['orientation_error_rad']/2)
                    need(all(number(q[k]) for k in ('model_travel_upper_m','source_outer_path_error_upper_m','geometry_outer_error_m')) and abs(q['geometry_outer_error_m']-g['outer_error_m'])<=1e-12 and abs(q['model_travel_upper_m']-(t+a*radius))<=1e-9 and abs(q['source_outer_path_error_upper_m']-inflate)<=1e-9,'actual canonical shape travel/error bound mismatch')
                    rows[(oid,sid,i)]=dict(object=oid,shape=sid,i=i,outer_error_upper_m=inflate,nominal_travel_upper_m=t+a*radius)
        self._rows=rows
        self.scope_sha256=digest(dict(motion_commitment=doc['motion_commitment'],clock=doc['clock'],capture_class=doc['capture_class'],rows=[rows[k] for k in sorted(rows)]))
        self.motion_commitment=doc['motion_commitment']
        self.source_capture_class=doc['capture_class']
        self.diagnostic_only=True
        self.source_review_sha256=None

    def one(self,oid,sid,i):
        need(type(i) is int and 0<=i<self._interval_count and (oid,sid,i) in self._rows,'foreign object/shape/native interval')
        return dict(self._rows[(oid,sid,i)],scope_sha256=self.scope_sha256,source_review_sha256=self.source_review_sha256,actual_clearance_proved=False,production_release=False)

    def pair(self,oa,sa,ob,sb,i):
        need(oa!=ob,'world-world pair must name different exact native objects')
        a=self.one(oa,sa,i);b=self.one(ob,sb,i)
        return dict(a=a,b=b,i=i,source_outer_path_error_sum_m=a['outer_error_upper_m']+b['outer_error_upper_m'],
            nominal_relative_travel_upper_m=a['nominal_travel_upper_m']+b['nominal_travel_upper_m'],
            scope_sha256=self.scope_sha256,source_review_sha256=self.source_review_sha256,actual_clearance_proved=False,actual_contact_or_force_approved=False,production_release=False)

def current_world_bounds(c,M,authority):
    """Live registered source authority for SWW (one) and SWO (pair).
    No source calibration substitutes for current independent pair geometry.
    """
    doc=actual_scope(c,M,authority)
    need(doc['documentary_authority_verified'] is True and doc['capture_class']=='INDEPENDENT_MEASURED','unverified world documentary source scope')
    r=WorldBounds(M,doc)
    r.source_review_sha256=doc['source_review_sha256']
    return r
