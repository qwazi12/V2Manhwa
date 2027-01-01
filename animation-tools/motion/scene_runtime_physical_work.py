"""Source-local native physical calibration work order, not force inference.

Actual typed runtime motion already has an independent numerical F3 review.
Recheck the exact current motion, source-local action clock and contact inventory
against its own current stage and rigs. Identify which source measurements are
owed for that actual action/contact family. No synthetic values, signatures,
media or production qualification may be supplied by this module.
"""
import tempfile
from pathlib import Path
from manifest import Manifest
from motion import scene_runtime as RT,scene_runtime_motion as N,worker as W,stage as ST,source_transition as TR
from grey3d.motion3_clock import MotionClock,exact_index,rational
from gates import temporal,support,grasp
from studio import media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE,source_fixed_support as FS
from plan import schema as PS
WORKER='motion/scene_runtime_physical_work.py';KIND=MODE='typed-scene-runtime-physical-work-order';RULES=KIND+'-1'
need=PC.need
BASE=('CURRENT_SOURCE_ARTICULATED_MATERIAL_PARCEL_GEOMETRY_MASS_INERTIA','CONTINUOUS_BODY_WORLD_AND_INTERACTOR_CLEARANCE','INDEPENDENT_SOURCE_PERFORMANCE_AND_PHYSICAL_REVIEW')
CONTACT=('FINITE_ACTUAL_PATCH_GEOMETRY_CONTACT_PRESSURE_CAPACITY','MEASURED_MATERIAL_FRICTION_AND_SUPPORT_CAPACITY','COUPLED_FORCE_TORQUE_AND_BALANCE_CONTINUOUS_VALIDITY')
HAND=('CALIBRATED_HAND_AND_DIGIT_FORCE_PRESSURE_FRICTION','RIGID_PROP_MASS_COM_INERTIA_AND_MATERIAL','ACTUAL_HAND_PROP_OR_INTERACTOR_LOAD_TRANSFER')
# Named existing independent mathematical kernels, not case-based facts or
# a claim that this candidate has passed source-calibrated force.
FAMILIES={
 'idle':('STATIONARY_BODY_SUPPORT','LIVING_RESPIRATION_AND_WEIGHT_SHIFT'),
 'look':('HEAD_GAZE_AND_BODY_SUPPORT','EXACT_SOURCE_EYE_PERCEPTION_AND_BODY_RANGE'),
 'nod':('HEAD_GESTURE_AND_BODY_SUPPORT','CALIBRATED_HEAD_NECK_RANGE_AND_TIMING'),
 'wave':('HAND_GESTURE_AND_BODY_SUPPORT','CALIBRATED_HAND_ARM_ARTICULATION_AND_LOAD'),
 'point':('INDICATIVE_GESTURE_AND_BODY_SUPPORT','CALIBRATED_ARM_DIGIT_AND_TARGET_CLEARANCE'),
 'bow':('TORSO_GESTURE_AND_BODY_SUPPORT','CALIBRATED_TORSO_COM_AND_BALANCE'),
 'walk':('GROUND_LOCOMOTION','PER_FOOT_SUPPORT_PRESSURE_FRICTION_AND_BODY_ACCELERATION'),
 'run':('GROUND_LOCOMOTION','PER_FOOT_SUPPORT_PRESSURE_FRICTION_AND_BODY_ACCELERATION'),
 'stop':('GROUND_LOCOMOTION','PER_FOOT_SUPPORT_PRESSURE_FRICTION_AND_BRAKING_WRENCH'),
 'plant':('GROUND_LOCOMOTION','PER_FOOT_CONTACT_AND_LOAD_TRANSFER'),
 'turn':('GROUNDED_TURN','CALIBRATED_FOOT_PIVOT_PRESSURE_AND_TORSO_TORQUE'),
 'elevated_step':('ELEVATED_SUPPORT','CALIBRATED_FINITE_TREAD_HEEL_TOE_PRESSURE_AND_LOAD'),
 'grounded_jump':('BALLISTIC_JUMP','CALIBRATED_TAKEOFF_LANDING_IMPULSE_PRESSURE_AND_BODY_MASS'),
 'sit_down':('SEATED_SUPPORT','CALIBRATED_SEAT_FOOT_PRESSURE_AND_TRANSFER_WRENCH'),
 'stand_up':('SEATED_OR_GROUNDED_SUPPORT','CALIBRATED_SEAT_FOOT_PRESSURE_AND_TRANSFER_WRENCH'),
 'crouch':('BODY_POSTURE','CALIBRATED_COM_AND_FOOT_LOAD'),
 'reach':('HAND_APPROACH','CALIBRATED_REACH_RANGE_AND_DIGIT_CLEARANCE'),
 'grab':('MATERIAL_GRIP','CALIBRATED_CONTACT_PRESSURE_AND_GRIP_CAPACITY'),
 'hold_prop':('MATERIAL_GRIP','CALIBRATED_CONTACT_PRESSURE_AND_GRIP_CAPACITY'),
 'release':('MATERIAL_RELEASE','CALIBRATED_CONTACT_RELEASE_AND_REST_SUPPORT'),
 'prop_lift':('RIGID_PROP_TRANSPORT','CALIBRATED_COUPLED_BODY_PROP_WRENCH'),
 'prop_carry':('RIGID_PROP_TRANSPORT','CALIBRATED_COUPLED_BODY_PROP_WRENCH'),
 'prop_place':('RIGID_PROP_TRANSPORT','CALIBRATED_COUPLED_BODY_PROP_WRENCH'),
 'prop_route_leg':('RIGID_PROP_TRANSPORT_WITH_TURN','CALIBRATED_RIGID_ANGULAR_INERTIA_AND_COUPLED_WRENCH'),
}
MODELS={'STATIONARY_BODY_SUPPORT':['world/body_parcels.py','gates/support.py'], 'HEAD_GAZE_AND_BODY_SUPPORT':['motion/head_action_record.py','world/actor_perception.py'], 'HEAD_GESTURE_AND_BODY_SUPPORT':['motion/head_action_record.py'], 'HAND_GESTURE_AND_BODY_SUPPORT':['motion/hand_wave_record.py'], 'INDICATIVE_GESTURE_AND_BODY_SUPPORT':['motion/hand_point_record.py'], 'TORSO_GESTURE_AND_BODY_SUPPORT':['motion/standing_bow_record.py'], 'GROUND_LOCOMOTION':['gates/support.py','world/contact_wrench.py'], 'GROUNDED_TURN':['motion/grounded_turn_force.py'], 'ELEVATED_SUPPORT':['motion/elevated_step_force.py'], 'BALLISTIC_JUMP':['motion/grounded_jump_force.py'], 'SEATED_SUPPORT':['motion/seat_cycle_force.py'], 'SEATED_OR_GROUNDED_SUPPORT':['motion/seat_cycle_force.py','gates/support.py'], 'BODY_POSTURE':['gates/support.py','world/body_parcels.py'], 'HAND_APPROACH':['gates/grasp.py','gates/swept_world_support.py'], 'MATERIAL_GRIP':['gates/grasp.py','world/prop_calibration.py'], 'MATERIAL_RELEASE':['gates/grasp.py','world/prop_calibration.py'], 'RIGID_PROP_TRANSPORT':['world/prop_calibration.py'], 'RIGID_PROP_TRANSPORT_WITH_TURN':['world/rigid_angular.py','world/prop_calibration.py']}

def declaration(i):
    need(PC.AD.ident(i),'invalid local physical work identity');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return list(kinds)==[N.KIND]
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact current local physical work source')
def digest(x):return W.sha(W.canon(x))
def overlap(a,b):return max(a[0],b[0])<=min(a[1],b[1])
def exact_ids(rows,label):
    out={q['id']:q for q in rows};need(len(out)==len(rows) and all(isinstance(i,str) and i for i in out),'duplicate or invalid '+label);return out

def scope(Pdoc,pp,Sdoc,sp,candidate,cp,metric,mp,rigs,model):
    need(cp.get('kind')==N.KIND and cp.get('sha256')==W.sha(W.canon(candidate)+b'\n'),'stale exact numeric candidate bytes')
    need(candidate['format']==N.RULES and candidate['status']=='NUMERIC_CANDIDATE' and candidate['authority']=='NUMERICAL_NATIVE_LOCAL_CANDIDATE_ONLY','actual numeric source-local candidate required; no refused motion or source authority')
    need(all(candidate.get(k) is False for k in ('physical_state_verified','physical_support_verified','production_ready','production_release')) and not candidate['refusals'],'candidate claims unauthorized physical/source production qualification')
    need(candidate['plan']==pp and candidate['stage']==sp and candidate['metric_return']==mp and Sdoc==RT.numeric_stage(Pdoc,pp,metric,mp),'foreign source-local plan/stage/metric')
    need(all(candidate[k]==Sdoc[v] for k,v in [('scene','scene'),('global_frames','global_frames'),('source_event','source_event'),('native_range','local_native_range')]),'foreign exact local source scene/clock')
    P=Pdoc['scope']['plan'];S=Sdoc['stage'];M=candidate['motion'];clock=MotionClock.from_motion(M);end=clock.terminal_i;per=exact_index(clock.hz/rational(P['timing']['hz']),'exact physical source clock')
    need(clock.samples_n==S['samples_n'] and clock.hz==ST.clock(S).hz and candidate['rig_sha256']=={k:W.sha(v) for k,v in sorted(rigs.items())} and candidate['segment_model_sha256']==W.sha(model) and model==W.MODEL.read_bytes(),'stale local candidate clock/rig/model')
    actors=exact_ids(S['people'],'actors');req=exact_ids(S['requests'],'requests');source=exact_ids(P['actions'],'source actions');objects=exact_ids(M['objects'],'objects');surfaces=exact_ids(M['surfaces'],'surfaces');contacts=exact_ids(M['contacts'],'contacts');things=exact_ids(S['things'],'props')
    need(set(rigs)=={q['skeleton'] for q in actors.values()} and set(M['skeletons'])==set(actors),'foreign local physical rig roles')
    # Actual independent native F3, not candidate's stored PASS list. Model
    # remains the shipped segment estimate; real source calibrated parcels
    # and pressure capacities must not be inferred from it.
    with tempfile.TemporaryDirectory(prefix='scene-runtime-physical-') as td:
        base=Path(td)
        for who,a in actors.items():
            k=a['skeleton'];ref=M['skeletons'][who];need(Path(k).name==k and ref['path']==k+'.json' and ref['sha256']==W.sha(rigs[k]),'foreign actual local native rig')
            path=base/ref['path'];path.write_bytes(rigs[k])
        checks=[r for gate in (temporal.check,support.check,grasp.check) for r in gate(M,base)]
    need(W.canon(checks)==W.canon(candidate['checks']) and not any(x['verdict']=='FAIL' for x in checks),'candidate independent native physical observations differ or failed')
    need(TR.scope(P,S,M)==candidate['source_transition'],'candidate exact native action clock/state replay differs')
    roles0=FS.derive(P,S);FS.verify_native_supports(S,M,roles0)
    V=PS.View(P);states=[];at=0;cur=P['opening']
    for i in range(clock.samples_n):
        while at<len(V.order) and P['timing']['actions'][V.order[at]]['effect']*per<=i:cur=V.after[V.order[at]];at+=1
        states.append(cur)
    need(not FS.owner_conflicts(P,M,roles0,states,clock),'actual candidate source support/holder state differs')
    cs={};prop_ids=set(things)
    for i,c in sorted(contacts.items()):
        h=c['i']['hold'];a,b=[clock.sample_i(x) for x in h];need(a<=b,'invalid physical contact interval')
        involved=[];ob=[];parts=[]
        for r in (c['a'],c['b']):
            if 'actor' in r:need(r['actor'] in actors,'foreign actual contact actor');involved.append(r['actor']);parts.append(dict(actor=r['actor'],part=r.get('part'),patch=r.get('patch'),rig_sha256=M['skeletons'][r['actor']]['sha256']))
            else:
                o=r['object'];sid=r['surface'];need(o in objects and sid in surfaces and surfaces[sid]['object']==o,'foreign actual contact object/surface')
                ob.append(dict(object=o,role='MOVABLE_PROP' if o in prop_ids else 'FIXED_OR_WORLD',surface=sid,static=objects[o]['static'],geometry_sha256=digest(surfaces[sid]),diagnostic_material=surfaces[sid].get('material'),diagnostic_friction=surfaces[sid].get('friction')))
        hand=c['mode']=='grip' or len(involved)>1
        cs[i]=dict(id=i,mode=c['mode'],native_i=[a,b],actors=sorted(set(involved)),actor_parts=parts,objects=ob,clock_record=c['i'],contact_sha256=digest(c),load_claim_diagnostic=c.get('load'),contact_measurement_requirements=list(CONTACT)+ (list(HAND) if hand else []),physical_status='UNMEASURED_SOURCE_CALIBRATION_REQUIRED')
    # Full native contact inventory is independent of action assignment;
    # a background actor/idle gap cannot erase material support obligations.
    actions={};by_actor={w:dict(rig_sha256=M['skeletons'][w]['sha256'],native_i=[0,end],required=list(BASE),contacts=[i for i,c in cs.items() if w in c['actors']]) for w in sorted(actors)}
    for i,r in sorted(req.items()):
        a=source[i];f,extra=FAMILIES.get(r['verb'],('UNQUALIFIED_ACTION_FAMILY','INDEPENDENT_ACTION_SPECIFIC_PHYSICAL_MODEL_REQUIRED'))
        owed=[*BASE,extra];matching=[c for c,q in cs.items() if r['actor'] in q['actors'] and overlap(r['i'],q['native_i'])]
        if matching:owed+=list(CONTACT)
        if any(cs[c]['mode']=='grip' or len(cs[c]['actors'])>1 for c in matching) or f.startswith('RIGID_PROP') or f.startswith('MATERIAL_'):owed+=list(HAND)
        actions[i]=dict(action=i,source_actor=a['actor'],source_verb=a['verb'],native_verb=r['verb'],source_anchor=a.get('prov'),source_effect_i=P['timing']['actions'][i]['effect']*per,native_i=r['i'],source_phases=r['source_phases'],source_target=a.get('target'),contact_ids=matching,family=f,required=sorted(set(owed)),existing_numerical_checker_paths=MODELS.get(f,[]),physical_status='SOURCE_CALIBRATION_AND_CONTINUOUS_EVIDENCE_OWED')
    # Existing force work recipes may be attached to exact compatible native
    # source contracts, but remain numerical draft and do not execute a
    # force solve or infer missing material calibration.
    specialized={}
    families={x['family'] for x in actions.values()}
    for family in ('ELEVATED_SUPPORT','SEATED_SUPPORT'):
        if family not in families:continue
        if family=='ELEVATED_SUPPORT':from motion import elevated_step_force as lib
        else:from motion import seat_cycle_force as lib
        try:specialized[family]=dict(status='EXACT_DRAFT_RECIPE_ONLY',recipe=lib.recipe(P,S,M))
        except (ValueError,KeyError,TypeError,ArithmeticError) as e:specialized[family]=dict(status='HOLD_SEPARATE_EXACT_MODEL_INPUT',reason=str(e)[:300])
    if any((r.get('params') or {}).get('supported_contact',{}).get('source_relation',{}).get('format')=='supported-lift-source-1' for r in req.values()):
        from world import prop_calibration
        try:specialized['RIGID_PROP_TRANSPORT']=dict(status='EXACT_DRAFT_RECIPE_ONLY',recipe=prop_calibration.work_order(P,S,candidate['rig_sha256']))
        except (ValueError,KeyError,TypeError,ArithmeticError) as e:specialized['RIGID_PROP_TRANSPORT']=dict(status='HOLD_SEPARATE_EXACT_MODEL_INPUT',reason=str(e)[:300])
    counts={}
    for r in checks:
        if r['rule'].startswith(('SUP-','GRP-','TMP-')):key=r['rule'];counts.setdefault(key,{});counts[key][r['verdict']]=counts[key].get(r['verdict'],0)+1
    return dict(format=RULES,status='HOLD_INDEPENDENT_LOCAL_PHYSICAL_CALIBRATION',authority='EXACT_NUMERICAL_SOURCE_LOCAL_WORK_ORDER_ONLY',candidate=cp,plan=pp,stage=sp,metric_return=mp,scene=candidate['scene'],source_event=candidate['source_event'],global_frames=candidate['global_frames'],native_i=[0,end],native_hz=S['hz'],motion_sha256=digest(M),rig_sha256=candidate['rig_sha256'],segment_model_sha256=candidate['segment_model_sha256'],source_actions=actions,actor_scope=by_actor,contact_scope=cs,source_fixed_supports=roles0['fixed'],props={i:dict(shape=q['shape'],mass=q['mass'],material=q.get('material'),material_source=q.get('material_source'),native_holder_support=M['things'][i].get('grip_state'),native_event_claims=M['things'][i].get('events',[]),physical_status='MEASURED_MATERIAL_MASS_DISTRIBUTION_AND_CONTINUOUS_CONTACT_OWED') for i,q in sorted(things.items())},existing_specialized_recipes=specialized,actual_numeric_evidence=dict(check_sha256=digest(checks),original_F3_failures=0,counts=counts,unknowns=M.get('unknown',[]),declared=M.get('declared',[])),source_authority='UNVERIFIED_PHYSICAL_CALIBRATION',production_ready=False,physical_support_verified=False,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'],'exact sole direct source-local candidate, no semantic guards')
    i=ids[0];a=rec[i][1];need(a['draft'] is True and m.source_ok(),'current draft numeric candidate and owner source scope required')
    from gateset import Ctx
    o=N.declaration(i);need(any(st.get('makes')==[o] and st.get('run')==['{py}',N.WORKER,N.MODE] for st in c.project['stages']),'exact prior source-local candidate declaration required')
    with MA.stage_scope(m,c.project,N.MODE,o):
        f=N.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));need([(r['rule'],r['verdict']) for r in f]==[('TSRM-01','PASS'),('TSRM-02','NEEDS REVIEW')],'current independently remeasured numeric candidate plus physical hold required')
    MA.active(MODE);D=read(rec,i);pi=D['plan']['id'];si=D['stage']['id'];mi=D['metric_return']['id'];P=read(rec,pi);S=read(rec,si);metric=read(rec,mi)
    need(all(pin(rec,j)==D[k] for j,k in [(pi,'plan'),(si,'stage'),(mi,'metric_return')]),'stale exact candidate parents')
    ids0={j for j in PC.selected(a) if rec[j][1]['kind']!='code'};rids={r['id'] for r in D['rigs']};aids={r['id'] for r in D['articulations']};model=D['segment_model']['id']
    need(ids0=={pi,si,model,*rids,*aids} and all(pin(rec,r['id'])==r for r in [*D['rigs'],*D['articulations'],D['segment_model']]),'foreign exact local rig/articulation/model roles')
    # Bind each logical rig to explicit source actor intrinsic role, not
    # nearest hash/filename or a single shared rig selection.
    wi=metric['work']['id'];need(pin(rec,wi)==metric['work'],'stale local metric work');work=read(rec,wi)
    scene=next(q for q in work['scenes'] if q['scene']==D['scene']);by={q['source_entity']:q for q in scene['actor_intrinsics']}
    need(set(by)=={q['id'] for q in S['stage']['people']} and set(rids)=={q['rig']['id'] for q in by.values()},'foreign exact local actor intrinsic rig roster')
    rigs={}
    for q in S['stage']['people']:
        k=q['skeleton'];r=by[q['id']]['rig'];j=r['id'];need(pin(rec,j)==r and r['sha256']==D['rig_sha256'][k],'foreign exact selected local source actor rig');rigs[k]=rec[j][0].read_bytes()
    need(rec[model][0].resolve()==W.MODEL.resolve(),'foreign shipped model record')
    return scope(P,pin(rec,pi),S,pin(rec,si),D,pin(rec,i),metric,pin(rec,mi),rigs,rec[model][0].read_bytes())

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact local physical work declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic local physical work declaration required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit authorized private source read required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current local physical source changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local physical work changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RECEIPT
    return RECEIPT.build(MODE,True,declared,b,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact native scene physical procurement scope, no source calibration or production approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current independent local native F3 and exact action/contact source replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'local physical work always draft');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local physical work')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local physical work output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','local physical work differs from independently remeasured candidate');need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current local physical work ancestry changed')
        return [row('TSRP-01','PASS','exact diagnostic local source action/contact/force measurement procurement scope'),row('TSRP-02','NEEDS REVIEW','mandatory independent actual material, pressure, continuous force/body/scene measurements and source authority remain held')]
    except (PC.Hold,MA.Refused) as e:return [row('TSRP-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSRP-01','FAIL',e)]
REGISTRY=[dict(id=i,family=KIND,department='movement',purpose=p,applies_to=['studio'],inputs=[N.KIND,RT.PLAN,RT.STAGE,'skeleton','articulation'],unit='artifact',tolerance='exact current local action clock and contact inventory, actual independent F3; no physical qualification',tolerance_source='current independently checked source-local runtime native candidate and measured numerical contact ledger',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved private source scope absent; pure numerical work-order tests do not establish registered production authority',faults=['scene_runtime_physical_work:test_two_native_source_work_orders','scene_runtime_physical_work:test_private_read_refused']) for i,p in [('TSRP-01','exact source-local physical measurements owed for actions and full native contacts'),('TSRP-02','independent actual calibrated source physics held')]]
