"""Bounded source-local grounded-body force calibration intake.

Uses existing actual body-parcel FK, finite clipped material contact patches
and distributed pressure/friction wrench. No actual force measurement is
created by numerical feasibility. Unsupported contact/action types remain
explicit work obligations. Current review/owner packet is unsigned and held.
"""
import tempfile,math,re
from pathlib import Path
import numpy as np
from manifest import Manifest
from motion import scene_runtime_physical_work as Q,scene_runtime_motion as N,scene_runtime as RT,worker as W,grounded_jump_force as JF
from world import body_parcels as BP,prop_calibration as PF,prop_transport as PT,precipitation_coordinator as TREE
from gates import temporal as T,support as SUP
from studio import media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
WORKER='motion/scene_runtime_physical_intake.py';KIND=MODE='typed-scene-runtime-physical-calibration-candidate';RULES=KIND+'-1'
CAL='scene-runtime-grounded-support-calibration-1';RECIPE='scene-runtime-grounded-support-recipe-1';RESULT='scene-runtime-grounded-support-numeric-1';DECISION='scene-runtime-physical-review-work-packet-1'
MAX_TICKS=14401;HEX=re.compile('[a-f0-9]{64}\\Z');need=PC.need
FAMILIES={'STATIONARY_BODY_SUPPORT','HEAD_GAZE_AND_BODY_SUPPORT','HEAD_GESTURE_AND_BODY_SUPPORT','HAND_GESTURE_AND_BODY_SUPPORT','INDICATIVE_GESTURE_AND_BODY_SUPPORT','TORSO_GESTURE_AND_BODY_SUPPORT'}
def digest(x):return W.sha(W.canon(x))
def exact(v,keys,label):need(type(v) is dict and set(v)==set(keys.split()),'invalid exact '+label)
def declaration(i):need(PC.AD.ident(i),'invalid local physical intake id');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return sorted(kinds)==sorted((Q.KIND,'data'))
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact local physical calibration input')
def sha_pin(pin,kind,doc):need(pin.get('kind')==kind and pin.get('sha256')==W.sha(W.canon(doc)+b'\n'),'stale exact registered '+kind+' bytes')

def recipe(P,S,M,W0):
    need(W0['format']==Q.RULES and W0['status']=='HOLD_INDEPENDENT_LOCAL_PHYSICAL_CALIBRATION' and W0['authority']=='EXACT_NUMERICAL_SOURCE_LOCAL_WORK_ORDER_ONLY' and W0['motion_sha256']==digest(M),'foreign/stale physical work motion')
    need(all(W0.get(k) is False for k in ('production_ready','physical_support_verified','production_release')) and W0['actual_numeric_evidence']['original_F3_failures']==0,'unauthorized source physical work qualification')
    need(P['plan_sha256']==S['source']['plan_sha256'] and M['parents']['stage']==digest(S) and M['samples_n']==S['samples_n'] and M['hz']==S['hz'] and 8<=M['samples_n']<=MAX_TICKS,'wrong/oversized exact local physical clock')
    acts=W0['source_actions'];people={q['id']:q for q in S['people']};surfs={q['id']:q for q in M['surfaces']};objs={q['id']:q for q in M['objects']};raw={q['id']:q for q in M['contacts']};need(set(people)==set(W0['actor_scope']) and set(acts)=={q['id'] for q in S['requests']} and set(raw)==set(W0['contact_scope']),'missing independent source action/contact roster')
    eligible={};held={}
    for who,p in sorted(people.items()):
        reasons=[];own=[(i,q) for i,q in acts.items() if q['source_actor']==who];cids=W0['actor_scope'][who]['contacts'];need(set(cids)=={i for i,c in raw.items() if any(x.get('actor')==who for x in (c['a'],c['b']))},'foreign physical work actor contact roster')
        if any(q['family'] not in FAMILIES for i,q in own):reasons.append('non-stationary/unsupported action-specific source force model required')
        if p.get('posture')!='standing':reasons.append('standing grounded load model does not represent a seat or other body support')
        surfaces={};plants=[];aux=[]
        for i in cids:
            c=raw[i];need(W0['contact_scope'][i]['contact_sha256']==digest(c),'actual native contact differs from work')
            ends=[c['a'],c['b']];a=next(x for x in ends if x.get('actor')==who);b=ends[1] if a is ends[0] else ends[0];patch=a.get('patch')
            if b.get('object') not in objs or b.get('surface') not in surfs or surfs[b['surface']]['object']!=b['object'] or objs[b['object']]['static'] is not True:
                reasons.append('external, moving or unknown support needs coupled contact force model');continue
            sid=b['surface'];s=surfs[sid];o=objs[b['object']]
            if (c['mode']=='plant' and patch in ('Lsole','Rsole')):
                if not PT.num((c.get('load') or {}).get('claim'),True) or c['load'].get('unit') not in ('N','BW'):reasons.append('actual primary sole contact lacks explicit diagnostic load cap')
                plants.append(dict(id=i,side=patch[0],patch=patch,surface=sid,i=c['i']['hold'],load=c.get('load')))
            elif c['mode']=='touch' and patch in {side+j for side in 'LR' for j in ('heel','ball','toe')} and (c.get('load') or {}).get('claim') is None:aux.append(dict(id=i,side=patch[0],patch=patch,surface=sid,i=c['i']['hold']))
            else:reasons.append('unmodeled non-sole/loaded material contact needs independent coupled physics');continue
            surfaces[sid]=dict(id=sid,object=b['object'],geometry_sha256=digest(s['local']),transform_sha256=digest(o['transforms']),material=s.get('material'),friction=s['friction'])
        if not plants:reasons.append('no actual primary planted sole support')
        active=[{} for _ in range(M['samples_n'])]
        for c in plants:
            for i in range(c['i'][0],c['i'][1]+1):
                if c['side'] in active[i]:reasons.append('duplicate primary support in native force scope');break
                active[i][c['side']]=c
        if not all(active):reasons.append('unsupported flight/unloaded native interval in stationary support model')
        if any(any(c['side'] not in active[i] or active[i][c['side']]['surface']!=c['surface'] for i in range(c['i'][0],c['i'][1]+1)) for c in aux):reasons.append('auxiliary contact not on same actual primary support')
        q=dict(actor=who,rig_sha256=M['skeletons'][who]['sha256'],action_ids=sorted(i for i,_ in own),native_i=[0,M['samples_n']-1],surfaces=surfaces,primary=plants,auxiliary=aux)
        if reasons:held[who]=dict(q,reasons=sorted(set(reasons)))
        else:eligible[who]=q
    # Stable measurement content commitment: registration/event IDs are not
    # a circular source-root hash. Current work/candidate pins and live
    # independently replayed source separately remain mandatory.
    return dict(format=RECIPE,scene=W0['scene'],global_frames=W0['global_frames'],plan_semantic_sha256=P['plan_sha256'],stage_semantic_sha256=digest(S),motion_semantic_sha256=digest(M),native_hz=M['hz'],samples_n=M['samples_n'],segment_model_sha256=W0['segment_model_sha256'],source_actions_sha256=digest(acts),actual_contact_scope_sha256=digest(W0['contact_scope']),eligible=eligible,held=held,production_release=False)

def validate(cal,order,N):
    exact(cal,'format source_kind recipe_sha256 evidence actors production_release','source grounded calibration packet')
    need(cal['format']==CAL and cal['recipe_sha256']==digest(order) and cal['source_kind'] in ('SYNTHETIC_NUMERIC_DIAGNOSTIC','UNVERIFIED_INDEPENDENT_MEASUREMENT') and cal['production_release'] is False,'foreign, source-approving or stale calibration packet')
    ev=cal['evidence'];exact(ev,'source_identity method sha256','calibration source metadata');need(all(type(ev[k]) is str and ev[k].strip() for k in ('source_identity','method')) and type(ev['sha256']) is str and HEX.fullmatch(ev['sha256']),'unidentified calibration source evidence')
    need(set(cal['actors'])==set(order['eligible']),'missing or foreign eligible source actor calibration')
    for who,a in cal['actors'].items():
        q=order['eligible'][who];exact(a,'rig_sha256 body_parcels surfaces','body/support calibration')
        need(a['rig_sha256']==q['rig_sha256'] and set(a['surfaces'])==set(q['surfaces']),'stale/missing exact actor and support material calibration')
        BP.validate(a['body_parcels'],N.skeleton[who],q['rig_sha256'],who)
        need(a['body_parcels']['evidence']['kind']==('synthetic-fixture' if cal['source_kind']=='SYNTHETIC_NUMERIC_DIAGNOSTIC' else 'unverified-calibration'),'measurement class cannot relabel synthetic mass parcels')
        for sid,c in a['surfaces'].items():
            exact(c,'material_binding ground_friction sole_pressure_Pa normal_capacity_N sole_contact_m evidence','ground material calibration')
            need(c['material_binding']==q['surfaces'][sid],'foreign exact finite support material/shape/transform');e=c['evidence'];exact(e,'kind sha256','support evidence');need(e['kind']==a['body_parcels']['evidence']['kind'] and type(e['sha256']) is str and HEX.fullmatch(e['sha256']),'foreign or missing independent material evidence')
            mu=q['surfaces'][sid]['friction']['value'];need(PT.num(mu,True) and PT.num(c['ground_friction'],True) and c['ground_friction']<=min(mu,2),'calibrated friction unknown or exceeds exact source diagnostic surface bound')
            for k in ('sole_pressure_Pa','normal_capacity_N','sole_contact_m'):need(type(c[k]) is dict and set(c[k])=={'L','R'},'missing bilateral '+k)
            need(all(PT.num(x,True) for k in ('sole_pressure_Pa','normal_capacity_N') for x in c[k].values()),'invalid calibrated pressure/capacity')
            for band in c['sole_contact_m'].values():
                exact(band,'max_gap_m max_compression_m','calibrated contact band');need(all(PT.num(v) and v>=0 for v in band.values()) and band['max_gap_m']<=.006 and band['max_compression_m']<=.001,'contact calibration exceeds existing finite material band')
            if cal['source_kind']=='UNVERIFIED_INDEPENDENT_MEASUREMENT':
                material=q['surfaces'][sid]['material'];need(isinstance(material,str) and material.strip().casefold() not in ('','not stated','unknown','unspecified'),'actual material source not established; do not label as measured')

def numeric(P,S,M,order,cal,base):
    N=T.Motion(M,base);K=SUP.Contacts(N);surfs={s.id:s for s in K.good};validate(cal,order,N);result={};failures=[]
    for who,q in sorted(order['eligible'].items()):
        a=cal['actors'][who];mass=N.skeleton[who].mass;C,A,H,E,I,principal=JF.force_traces(N,a['body_parcels'],who);active=[{} for i in range(N.n)]
        for c in q['primary']:
            for i in range(c['i'][0],c['i'][1]+1):active[i][c['side']]=c
        rows=[];bad=[]
        for k,co in enumerate(active):
            f=mass*(A[k]+[0.,PT.G,0.]);moment=H[k];patches=[]
            for side,c in sorted(co.items()):
                s=surfs[c['surface']];p=a['surfaces'][s.id];v=PF.contact_patch(N,K,SUP,who,c['patch'],s,k,p['sole_contact_m'][side]);claim=c['load']['claim']*(mass*PT.G if c['load']['unit']=='BW' else 1.)
                if v is None:bad.append(dict(i=k,side=side,reason='actual finite calibrated sole contact geometry unavailable'));continue
                patches.append(dict(group=c['id'],vertices=v,normal=s.up(N)[k],capacity_N=min(p['normal_capacity_N'][side],claim*(1+SUP.ROOM)),pressure_Pa=p['sole_pressure_Pa'][side],mu=min(s.mu,p['ground_friction'],SUP.AMAX/PT.G)))
            model=PF.distributed_wrench(patches,f,moment,C[k]) if len(patches)==len(co) and patches else None
            if model is None:bad.append(dict(i=k,reason='actual calibrated articulated body support pressure/wrench infeasible'))
            rows.append(dict(i=k,source_contact_ids={s:v['id'] for s,v in sorted(co.items())},demand_force_N=f.tolist(),demand_moment_Nm=moment.tolist(),model_feasible=model is not None,**(dict(model_peak_pressure_Pa=model['peak_pressure_Pa'],model_residual=model['residual']) if model is not None else {})))
        result[who]=dict(native_i=q['native_i'],rig_sha256=q['rig_sha256'],action_ids=q['action_ids'],calibration_sha256=digest(a),body_com_sha256=digest(C.tolist()),angular_rate_sha256=digest(H.tolist()),principal_inertia_min_kg_m2=principal.min(0).tolist(),rows=rows,model_feasible=not bad,failures=bad,auxiliary_no_separate_load_contact_ids=sorted(c['id'] for c in q['auxiliary']))
        failures.extend(dict(actor=who,**x) for x in bad)
    return dict(format=RESULT,recipe_sha256=digest(order),calibration_sha256=digest(cal),actors=result,unmodeled_actors=order['held'],model_feasible=bool(result) and not failures and not order['held'],full_eligible_native_coverage=True,actual_observed_force_trace_verified=False,measurements_verified=False,production_release=False,failures=failures)

def scope(Pdoc,pp,Sdoc,sp,candidate,cp,work,wp,metric,mp,rigs,model,cal,calpin):
    sha_pin(cp,N.KIND,candidate);sha_pin(wp,Q.KIND,work);sha_pin(calpin,'data',cal)
    need(work==Q.scope(Pdoc,pp,Sdoc,sp,candidate,cp,metric,mp,rigs,model),'current physical work differs from independently remeasured exact candidate')
    P=Pdoc['scope']['plan'];S=Sdoc['stage'];M=candidate['motion'];order=recipe(P,S,M,work)
    with tempfile.TemporaryDirectory(prefix='scene-grounded-cal-') as td:
        base=Path(td)
        for a in S['people']:
            k=a['skeleton'];r=M['skeletons'][a['id']];need(r['path']==k+'.json' and r['sha256']==W.sha(rigs[k]),'foreign calibration rig');(base/r['path']).write_bytes(rigs[k])
        result=numeric(P,S,M,order,cal,base)
    packet=dict(format=DECISION,status='AWAIT_INDEPENDENT_SOURCE_REVIEW_AND_OWNER_WORK_DECISION',work=wp,candidate=cp,calibration=calpin,recipe_sha256=digest(order),numeric_result_sha256=digest(result),scope=dict(scene=order['scene'],global_frames=order['global_frames'],native_i=[0,order['samples_n']-1],actor_rigs=work['rig_sha256'],eligible_models=sorted(order['eligible']),unmodeled=sorted(order['held'])),required_independent_evidence=['source actor rig/material parcel measurements and material/contact instruments with uncertainty bounds','actual continuous per-contact force/moment/peak pressure trace, not LP result','continuous body/world/interactor geometry and source-supported dynamic action validity','independent enrolled human reviewer principal/key distinct owner, exact current scope and artifacts','owner work disposition retained as draft; actual physical/source approval separate'],reviewer_decisions_allowed=['REQUEST_MISSING_MEASUREMENTS','REJECT_NUMERIC_MODEL','ACKNOWLEDGE_DRAFT_NUMERIC_MODEL_ONLY'],owner_decisions_allowed=['KEEP_DRAFT_FOR_REVIEW','AUTHORIZE_SEPARATE_MEASUREMENT_WORK','REJECT_CALIBRATION'],reviewer_decision=None,owner_decision=None,production_release=False)
    return dict(format=RULES,status='HOLD_ACTUAL_PHYSICAL_CALIBRATION_AND_REVIEW',work=wp,candidate=cp,calibration=calpin,recipe=order,numeric=result,decision_packet=packet,physical_support_verified=False,production_ready=False,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'],'exact current physical work plus calibration source root only')
    wi=next(i for i in ids if rec[i][1]['kind']==Q.KIND);ci=next(i for i in ids if rec[i][1]['kind']=='data');wa=rec[wi][1];ca=rec[ci][1]
    need(wa['draft'] is True and ca['draft'] is False and not ca['parents'] and not ca.get('guard_parents') and m.source_ok(),'current exact draft work and independent raw calibration source root required')
    from gateset import Ctx
    qo=Q.declaration(wi);need(any(st.get('makes')==[qo] and st.get('run')==['{py}',Q.WORKER,Q.MODE] for st in c.project['stages']),'exact previous local physical work producer required')
    with MA.stage_scope(m,c.project,Q.MODE,qo):
        f=Q.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));need([(r['rule'],r['verdict']) for r in f]==[('TSRP-01','PASS'),('TSRP-02','NEEDS REVIEW')],'exact current numerical physical work plus independent physical HOLD required')
    MA.active(MODE);work=read(rec,wi);ni=work['candidate']['id'];need(pin(rec,ni)==work['candidate'] and {i for i in PC.selected(wa) if rec[i][1]['kind']!='code'}=={ni},'foreign source-local physical candidate parent')
    candidate=read(rec,ni);pi,si,mi=[candidate[k]['id'] for k in ('plan','stage','metric_return')];P=read(rec,pi);S=read(rec,si);metric=read(rec,mi);wsrc=read(rec,metric['work']['id']);scene=next(q for q in wsrc['scenes'] if q['scene']==work['scene']);by={q['source_entity']:q for q in scene['actor_intrinsics']}
    rigs={}
    for a in S['stage']['people']:
        r=by[a['id']]['rig'];need(pin(rec,r['id'])==r,'foreign exact source rig');rigs[a['skeleton']]=rec[r['id']][0].read_bytes()
    model=candidate['segment_model']['id'];need(pin(rec,model)==candidate['segment_model'] and rec[model][0].resolve()==W.MODEL.resolve(),'foreign exact segment model')
    return scope(P,pin(rec,pi),S,pin(rec,si),candidate,pin(rec,ni),work,pin(rec,wi),metric,pin(rec,mi),rigs,rec[model][0].read_bytes(),read(rec,ci),pin(rec,ci))
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact local physical calibration declaration');hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic local physical calibration declaration required');return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit owner-scoped private source read required');MA.active(MODE);MA.require(m,project,MODE,declared);folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current physical calibration source changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local physical calibration changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,True,declared,b,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact calibrated local numerical support model and unsigned human review work packet; no source physical approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current native body parcel/finite support model and exact current source calibration input',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'local physical calibration always draft');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local physical calibration')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local physical calibration output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','local physical calibration differs from independently remeasured native scope');need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'local physical calibration ancestry changed')
        return [row('TSRC-01','PASS','exact diagnostic numerical model and unsigned decision packet reproduced; result may be infeasible'),row('TSRC-02','NEEDS REVIEW','actual measured forces/material/continuous contact source qualification and independent human review/owner work decision remain held')]
    except (PC.Hold,MA.Refused) as e:return [row('TSRC-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSRC-01','FAIL',e)]
REGISTRY=[dict(id=i,family=KIND,department='movement',purpose=p,applies_to=['studio'],inputs=[Q.KIND,N.KIND,'data','skeleton'],unit='artifact',tolerance='exact source-local native scope, full eligible contact wrench diagnostics, no physical qualification',tolerance_source='actual native calibrated point-mass parcels and finite clipped pressure/friction model',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent source/private measurement scope absent; disposable numerical model tests never establish registered authority',faults=['scene_runtime_physical_intake:test_two_actual_local_calibration_work_packets','scene_runtime_physical_intake:test_private_scope_refused']) for i,p in [('TSRC-01','actual bounded numerical source support calibration model and exact unsigned decision packet'),('TSRC-02','mandatory independent measured physical source and owner/reviewer disposition held')]]
