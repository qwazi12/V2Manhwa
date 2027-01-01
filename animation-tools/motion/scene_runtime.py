"""Independent source-local runtime plan and numerical stage successor.

Projected local reader data stays explicitly a projection, never an enrolled
reader response. Distinct current local semantic review is required before a
runtime plan; stage replays exact metric inputs and local clock. No physical
motion, force, source observation, rendered pixels or release approval.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from motion import scene_local_metric as L,stage as ST,worker as W
from plan import scene_metric_work as M,story_scene_assembly as SA
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from studio.reader_attestation import principal_identity
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='motion/scene_runtime.py'
REVIEW='typed-scene-runtime-plan-review';PLAN='approved-typed-scene-runtime-plan';STAGE='approved-typed-scene-runtime-stage'
MODES=(REVIEW,PLAN,STAGE);OWNER='scene-runtime-source-owner';REVIEWER='scene-runtime-source-reviewer'
OWNER_RULE=OWNER+'-1';REVIEWER_RULE=REVIEWER+'-1'
need=PC.need
def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid exact source local runtime output id')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    return Counter(kinds)==Counter({REVIEW:1} if mode==PLAN else {L.RETURN:1} if mode==REVIEW else {PLAN:1,L.RETURN:1})
def sha(d):return W.sha(W.canon(d))
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact local runtime role')
def source_plan(source,reading,work,workpin,metric,metricpin):
    """Pure local plan and exact source/window derivation, not signature proof."""
    need(metric['format']==L.AR and metric['authority']=='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY' and metric['work']==workpin and metric['source_event']==work['source_event'],'foreign or unreviewed local metric return')
    need(metric['physical_state_verified'] is False and metric['physical_support_verified'] is False and metric['production_release'] is False,'metric scope does not authorize physical or visual state')
    p=metric['proof'];scene=p['scene'];j=next((x for x in work['scenes'] if x['scene']==scene),None);need(j is not None and p['intent']==L.intent(work,j),'foreign source local metric intent')
    a=SA.compile(source,reading);need(a['assembly_sha256']==work['assembly_sha256'],'foreign original source scene assembly')
    s=next(x for x in a['scenes'] if x['id']==scene)
    need(p['source_plan']==s['plan'] and j['source_plan_sha256']==s['plan']['plan_sha256'],'returned local plan differs from actual independent source projection')
    # Current normalised original text and readers are actual selected
    # witnesses of global source. Derived per-cut plan retains its projection
    # provenance and is not itself an independently authored reader response.
    need(s['reading']['recorded_as']=='fixture' and s['reading']['review'] is None and s['plan']['reader']['recorded_as']=='fixture' and s['plan']['reader']['review'] is None and s['plan']['reader']['source_sha256']==s['reading']['source_sha256'],'local source projection must not claim independent source-reader enrollment')
    told=[x for x in s['plan']['actions'] if x['role']=='told'];need({x['event'] for x in told}==set(j['source_events']) and len(told)==len(j['source_events']),'local source event inventory mismatch')
    return dict(format=rules(REVIEW),work=workpin,metric_return=metricpin,source_event=work['source_event'],scene=scene,location=j['source_location'],
        source=work['source'],reading=work['reading'],source_units=s['source_units'],source_events=j['source_events'],global_frames=s['global_frames'],local_native_range=j['native_range'],
        projection_source=s['source'],projected_reader=s['reading'],plan=s['plan'],source_projection_sha256=s['scene_sha256'],
        global_actions=[x for x in a['global_actions'] if x['scene']==scene],global_shots=[x for x in a['global_shots'] if x['scene']==scene],
        opening=s['opening_semantics'],closing=s['closing_semantics'],source_occurrences=s['identities'],
        cross_cut_transitions=[x for x in a['transitions'] if x['from_scene']==scene or x['to_scene']==scene],
        physical_state_verified=False,physical_transfer_verified=False,production_release=False,authority='CURRENT_ORIGINAL_SOURCE_LOCAL_RUNTIME_PLAN_REVIEW_REQUEST')
def decision(role,d):
    need(role in (OWNER,REVIEWER),'unknown local runtime source reviewer')
    return [dict(rule=role,verdict='PASS',observed='Exact source-local projected plan, event/actor/shot ownership and editorial timing reviewed independently; no physical, spoken audio, visual or release approval',scope_sha256=sha(d),source_event=d['source_event'],plan_sha256=d['plan']['plan_sha256'])]
def verified(m,a,d):
    o=signed(m,a,OWNER,OWNER_RULE,'owner');r=signed(m,a,REVIEWER,REVIEWER_RULE,'reviewer');g=m.d['source']
    need(principal_identity(o['by'])==principal_identity(g['by']) and o['key_id']==g['key_id'] and principal_identity(o['by'])!=principal_identity(r['by']) and o['key_id']!=r['key_id'] and o['evidence']==decision(OWNER,d) and r['evidence']==decision(REVIEWER,d),'distinct exact current owner/source-reviewer local semantics required')
    return dict(owner_event=o['event'],review_event=r['event'])
def numeric_stage(plan_review,planpin,metric,metricpin):
    need(plan_review['format']==rules(PLAN) and plan_review['authority']=='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY','no approved current local source plan')
    r=plan_review['scope'];need(r['metric_return']==metricpin and r['work']==metric['work'] and r['source_event']==metric['source_event'] and r['scene']==metric['proof']['scene'] and r['plan']==metric['proof']['source_plan'],'runtime plan/metric return scope changed or foreign scene')
    p=r['plan'];L0=metric['proof']['layout'];d=ST.from_plan(p,L0['layout'],environment_surface_materials=L.stage_materials(metric['proof']))
    need(not ST.problems(d) and d==metric['proof']['stage'],'local runtime stage differs from independently reviewed numeric source metric replay')
    a,b=r['local_native_range'];need(d['samples_n']==b-a+1 and d['source']['plan_sha256']==p['plan_sha256'],'native local source/timing drift')
    need({x['id'] for x in d['people']}=={x['id'] for x in p['characters']} and {x['id'] for x in d['things']}=={x['id'] for x in p['props']},'lost source-local entity')
    return dict(format=rules(STAGE),plan=planpin,metric_return=metricpin,work=r['work'],source_event=r['source_event'],scene=r['scene'],source_events=r['source_events'],local_native_range=r['local_native_range'],global_frames=r['global_frames'],
        stage=d,source_plan_sha256=p['plan_sha256'],authority='EXACT_REVIEWED_SOURCE_LOCAL_NUMERIC_STAGE_NO_NATIVE_MOTION_QUALIFICATION',physical_state_verified=False,physical_transfer_verified=False,physical_support_verified=False,production_release=False)
def prior_gate(c,m,rec,i,module,mode):
    from gateset import Ctx
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',module.WORKER,mode] for o in st.get('makes',[]) if o['id']==i]
    need(ds==[module.declaration(mode,i)],'exact current source-local predecessor declaration required')
    with MA.stage_scope(m,c.project,mode,ds[0]):
        F=module.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([x['verdict'] for x in F]==['PASS'],'current exact predecessor gate refused '+i)
def derive(m,c,rec,s,g,mode):
    MA.active(mode);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(mode in MODES and roles(mode,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'non-draft exact runtime roles only')
    need(m.source_ok(),'current exact original source scope required');PC.approved(c,m,ids);by={rec[i][1]['kind']:i for i in ids}
    if mode==REVIEW:
        mi=by[L.RETURN];prior_gate(c,m,rec,mi,L,L.RETURN);d=read(rec,mi);wi=d['work']['id'];need(pin(rec,wi)==d['work'],'foreign local metric work pin')
        work=read(rec,wi);need(work['source_event']==m.d['source']['event'],'foreign current source scope')
        si,ri=work['source']['id'],work['reading']['id'];need(pin(rec,si)==work['source'] and pin(rec,ri)==work['reading'],'foreign current independent source and reader')
        return source_plan(read(rec,si),read(rec,ri),work,pin(rec,wi),d,pin(rec,mi))
    if mode==PLAN:
        i=by[REVIEW];import sys
        prior_gate(c,m,rec,i,sys.modules[__name__],REVIEW)
        d=read(rec,i);return dict(format=rules(PLAN),review=pin(rec,i),scope=d,reviews=verified(m,rec[i][1],d),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',production_release=False,physical_state_verified=False)
    pi,mi=by[PLAN],by[L.RETURN];import sys
    prior_gate(c,m,rec,pi,sys.modules[__name__],PLAN);prior_gate(c,m,rec,mi,L,L.RETURN)
    MA.active(mode)
    return numeric_stage(read(rec,pi),pin(rec,pi),read(rec,mi),pin(rec,mi))
def declared_scope(project,o,s,g,rec,mode):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact local runtime declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft local runtime declaration required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit signed private local runtime source scope required')
    MA.active(mode);MA.require(m,project,mode,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec,mode)
    d=derive(live,c,rec,selected,guards,mode);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards,mode)==d,'source geometry calibration or review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local runtime metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RECEIPT
    return RECEIPT.build(mode,False,declared,b,rec,selected,guards)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={'typed-scene-runtime-plan-review':'TSRT-01','approved-typed-scene-runtime-plan':'TSRT-02','approved-typed-scene-runtime-stage':'TSRT-03'}[mode];version=rules(mode)
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently reviewed local source runtime plan/stage, no native motion or physical/visual proof',evidence=dict(kind='measured',source='current registered source work, exact independent calibration docs and current signed review',checker=WORKER,checker_version=version,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'],'local runtime approval is not draft metadata')
        MA.active(mode);MA.require(c.m,c.project,mode,declaration(mode,c.id))
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local runtime record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(mode,c.id);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local runtime output path')
        d=derive(m,c,rec,s,g,mode);need(c.file.read_bytes()==W.canon(d)+b'\n','local runtime record differs from independent exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'local runtime current source ancestry changed')
        return [row('PASS','exact independent current local source and numeric runtime scope; no native motion, physical or visual approval')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id=i,family='typed-scene-source-runtime',department='planning',purpose=p,applies_to=['studio'],inputs=[L.RETURN,REVIEW,PLAN,STAGE],unit='artifact',tolerance='exact local source/actor/event/editorial clock and reviewed numeric stage; no physical or visual approval',tolerance_source='current original source and independent reviewed local metric and semantic witnesses',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved current private actor art/metric source and enrolled reviewers unavailable; pure numeric source controls do not confer authority',faults=['scene_runtime:test_two_source_runtime_scopes','scene_runtime:test_private_read_and_review_scope']) for i,p in [('TSRT-01','exact current local source runtime plan review'),('TSRT-02','distinct enrolled current source owner and reviewer local plan scope'),('TSRT-03','exact current local source and reviewed metric numeric stage replay')]]
