"""Independent source-local runtime plan and numerical stage successor.

Projected local reader data stays explicitly a projection, never an enrolled
reader response. Distinct current local semantic review is required before a
runtime plan; stage replays exact metric inputs and local clock. No physical
motion, force, source observation, rendered pixels or release approval.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from motion import chapter_scene_local_metric as L,stage as ST,worker as W
from world import chapter_environment_native_material as N
from series import chapter_coverage_record as CV
from plan import chapter_scene_intrinsic_metric_work as M,chapter_scene_native as CN,planner as PP,schema as X,story
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from studio.reader_attestation import principal_identity
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
VERSION='chapter-scene-runtime-1';WORKER='motion/chapter_scene_runtime.py'
REVIEW='chapter-scene-runtime-plan-review';PLAN='approved-chapter-scene-runtime-plan';STAGE='approved-chapter-scene-runtime-stage'
MODES=(REVIEW,PLAN,STAGE);OWNER='chapter-scene-runtime-source-owner';REVIEWER='chapter-scene-runtime-source-reviewer'
OWNER_RULE=OWNER+'-1';REVIEWER_RULE=REVIEWER+'-1'
need=PC.need
def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid exact source local runtime output id')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    return mode in MODES and Counter(kinds)==Counter({REVIEW:1} if mode==PLAN else {L.RETURN:1} if mode==REVIEW else {PLAN:1,L.RETURN:1})
def sha(d):return W.sha(W.canon(d))
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact local runtime role')
def source_plan(q,source,reading,work,workpin,metric,metricpin):
    """Exact canonical chapter panel/reader projection, not local live reading."""
    need(metric['format']==L.AR and metric['authority']=='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY' and metric['work']==workpin and metric['source_event']==work['source_event'] and metricpin['kind']==L.RETURN and metricpin['sha256']==W.sha(W.canon(metric)+b'\n'),'foreign or unreviewed chapter local metric return')
    need(metric['physical_state_verified'] is False and metric['physical_support_verified'] is False and metric['production_release'] is False,'metric cannot authorize physical/visual state')
    p=metric['proof'];scene=p['scene'];j,l=L.local_scope(q,source,reading,work,scene)
    need(p['origin']=='canonical-chapter-panels' and p['source_coverage']==work['actual_source_coverage_verified'] and p['intent']==L.intent(work,j) and p['source_plan']==l['plan'],'foreign source-local chapter metric intent')
    need(l['reading']['recorded_as']=='fixture' and l['reading']['review'] is None and l['plan']['reader']['recorded_as']=='fixture' and l['plan']['reader']['review'] is None and l['plan']['reader']['source_sha256']==l['reading']['source_sha256'] and story.ledger(l['reading'])==l['plan']['reader']['events'],'chapter projection must not claim independent local reader enrollment')
    told=[x for x in l['plan']['actions'] if x['role']=='told'];need({x['event'] for x in told}==set(j['source_events']) and len(told)==len(j['source_events']) and {u for shot in j['shots'] for u in shot['source_units']}==set(j['source_units']),'local source event or shot inventory mismatch')
    need([u['id'] for u in l['source']['units']]==j['source_units'] and l['panels']==j['source_panels'] and {x['canonical_id'] for x in l['identity']}=={r['canonical_entity'] for r in j['actor_intrinsics']+j['prop_intrinsics']}|{j['canonical_location']},'source panel/local identity inventory mismatch')
    out=dict(format=rules(REVIEW),origin='canonical-chapter-panels',work=workpin,metric_return=metricpin,source_event=work['source_event'],scene=scene,location=j['canonical_location'],location_source_entity=j['location_source_entity'],
        source=work['source'],normalized=work['normalized'],reading=work['reading'],chapter_record=work['chapter_record'],series=work['series'],chapter=work['chapter'],request_sha256=work['request_sha256'],source_units=j['source_units'],source_panels=j['source_panels'],source_events=j['source_events'],original_global_frames=j['original_global_frames'],global_frames=j['global_frames'],local_native_range=j['local_native_range'],
        projection_source=l['source'],projected_reader=l['reading'],plan=l['plan'],source_projection_sha256=l['local_sha256'],source_scene_scope_sha256=j['local_source_scope_sha256'],source_action_map=j['source_action_map'],source_panel_roles=j['source_panel_roles'],source_shots=j['shots'],source_occurrences=l['identity'],
        source_panel_coverage_verified=work['actual_source_coverage_verified'],cross_cut_transitions=[x for x in work['edits'] if scene in (x['from_scene'],x['to_scene'])],
        environment_binding=work['environment_binding'],environment_material_scope_sha256=sha(p['environment_scope']),metric_proof_sha256=sha(p),physical_state_verified=False,physical_transfer_verified=False,narration_timing_verified=False,production_release=False,authority='CURRENT_CANONICAL_CHAPTER_LOCAL_RUNTIME_PLAN_REVIEW_REQUEST')
    if 'narration_timing' in work:
        out['narration_clock_binding']=dict(pin=work['narration_timing'],timing_sha256=work['narration_record']['timing']['timing_sha256'],authority=work['clock']['authority'],global_frames=j['global_frames'],local_native_range=j['local_native_range'],actual_local_audio_verified=False)
    return out
def decision(role,d):
    need(role in (OWNER,REVIEWER),'unknown local runtime source reviewer')
    return [dict(rule=role,verdict='PASS',observed='Exact source-local projected plan, event/actor/shot ownership and editorial timing reviewed independently; no physical, spoken audio, visual or release approval',scope_sha256=sha(d),source_event=d['source_event'],plan_sha256=d['plan']['plan_sha256'])]
def verified(m,a,d):
    o=signed(m,a,OWNER,OWNER_RULE,'owner');r=signed(m,a,REVIEWER,REVIEWER_RULE,'reviewer');g=m.d['source']
    need(principal_identity(o['by'])==principal_identity(g['by']) and o['key_id']==g['key_id'] and principal_identity(o['by'])!=principal_identity(r['by']) and o['key_id']!=r['key_id'] and o['evidence']==decision(OWNER,d) and r['evidence']==decision(REVIEWER,d),'distinct exact current owner/source-reviewer local semantics required')
    return dict(owner_event=o['event'],review_event=r['event'])
def numeric_stage(plan_review,planpin,metric,metricpin,kit):
    need(plan_review['format']==rules(PLAN) and plan_review['authority']=='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY' and planpin['kind']==PLAN and planpin['sha256']==W.sha(W.canon(plan_review)+b'\n'),'no current approved chapter runtime plan')
    r=plan_review['scope'];p=r['plan'];mp=metric['proof'];need(r['origin']==mp['origin']=='canonical-chapter-panels' and r['metric_return']==metricpin and metricpin['kind']==L.RETURN and metricpin['sha256']==W.sha(W.canon(metric)+b'\n') and r['work']==metric['work'] and r['source_event']==metric['source_event'] and r['scene']==mp['scene'] and p==mp['source_plan'] and r['metric_proof_sha256']==sha(mp),'runtime plan/metric return scope changed or foreign scene')
    L0=mp['layout'];material=mp['environment_material_proof'];need(r['environment_binding']==material['environment']['binding'] and r['environment_material_scope_sha256']==sha(mp['environment_scope']),'wrong literal approved documentary material scope')
    need(mp['metric_candidate']['inputs']['kit']==W.sha(W.canon(kit)),'foreign exact reviewed local set kit')
    d=ST.from_plan(p,L0['layout'],environment_surface_materials=material['environment_surface_materials'])
    need(not ST.problems(d) and d==mp['stage'] and N.numeric_stage_scope(p,L0,kit,d,material)==mp['environment_scope'],'chapter runtime stage/geometry/material differs from independently reviewed numeric source')
    a,b=r['local_native_range'];need(d['samples_n']==b-a+1 and d['source']['plan_sha256']==p['plan_sha256'],'native local source/timing drift')
    need({x['id'] for x in d['people']}=={x['id'] for x in p['characters']} and {x['id'] for x in d['things']}=={x['id'] for x in p['props']},'lost chapter source-local entity')
    return dict(format=rules(STAGE),origin='canonical-chapter-panels',plan=planpin,metric_return=metricpin,work=r['work'],source_event=r['source_event'],scene=r['scene'],location=r['location'],series=r['series'],chapter=r['chapter'],source_panels=r['source_panels'],source_units=r['source_units'],source_events=r['source_events'],source_action_map=r['source_action_map'],source_shots=r['source_shots'],local_native_range=r['local_native_range'],global_frames=r['global_frames'],
        stage=d,source_plan_sha256=p['plan_sha256'],environment_scope=mp['environment_scope'],environment_material_proof=material,authority='EXACT_CHAPTER_SOURCE_LOCAL_NUMERIC_STAGE_NO_NATIVE_MOTION_QUALIFICATION',physical_state_verified=False,physical_transfer_verified=False,physical_support_verified=False,production_release=False)

def kit_for(rec,d):
    ri=d['review']['id'];need(ri in rec and pin(rec,ri)==d['review'] and rec[ri][1]['kind']==L.REVIEW,'foreign exact local metric review')
    review=read(rec,ri);need(review['proof']==d['proof'],'foreign review proof')
    docs=review['documents'];need(len({z['id'] for z in docs})==len(docs),'duplicate source metric documents')
    roots={}
    for z in docs:
        i=z['id'];need(i in rec and pin(rec,i)==z and rec[i][1]['kind']=='data' and not rec[i][1]['parents'] and not PC.guarded(rec[i][1]),'foreign exact local metric review source root');roots[i]=read(rec,i)
    packets=[z for z in roots.values() if z.get('format')==L.PACKET];need(len(packets)==1 and packets[0]['intent']==d['proof']['intent'] and packets[0]['kit'] in roots,'missing exact reviewed source metric kit')
    return roots[packets[0]['kit']]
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
        for k in ('source','normalized','reading','chapter_record'):
            z=work[k];need(z['id'] in rec and pin(rec,z['id'])==z and z['id'] in m._upstream(wi),'foreign exact current canonical chapter source cohort')
        need(work['actual_source_coverage_verified'] is True,'current actual canonical chapter source panel coverage required')
        q,ctx=CV.registered_context(m,c.root,c.project,work['chapter_record']['id'],work['source']['id'])
        source=read(rec,work['normalized']['id']);reading=read(rec,work['reading']['id'])
        need(M.coverage(q,ctx,source,reading)==work['source_panel_crosswalk'],'current canonical chapter source coverage differs')
        return source_plan(q,source,reading,work,pin(rec,wi),d,pin(rec,mi))
    if mode==PLAN:
        i=by[REVIEW];import sys
        prior_gate(c,m,rec,i,sys.modules[__name__],REVIEW)
        d=read(rec,i);return dict(format=rules(PLAN),review=pin(rec,i),scope=d,reviews=verified(m,rec[i][1],d),authority='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY',production_release=False,physical_state_verified=False)
    pi,mi=by[PLAN],by[L.RETURN];import sys
    prior_gate(c,m,rec,pi,sys.modules[__name__],PLAN);prior_gate(c,m,rec,mi,L,L.RETURN)
    MA.active(mode)
    metric=read(rec,mi);return numeric_stage(read(rec,pi),pin(rec,pi),metric,pin(rec,mi),kit_for(rec,metric))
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
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={REVIEW:'CSRT-01',PLAN:'CSRT-02',STAGE:'CSRT-03'}[mode];version=rules(mode)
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

REGISTRY=[dict(id=i,family='chapter-scene-source-runtime',department='planning',purpose=p,applies_to=['studio'],inputs=[L.RETURN,REVIEW,PLAN,STAGE],unit='artifact',tolerance='exact local source/actor/event/editorial clock and reviewed numeric stage; no physical or visual approval',tolerance_source='current original source and independent reviewed local metric and semantic witnesses',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved current private actor art/metric source and enrolled reviewers unavailable; pure numeric source controls do not confer authority',faults=['chapter_scene_runtime:test_two_source_runtime_scopes','chapter_scene_runtime:test_private_read_and_review_scope']) for i,p in [('CSRT-01','exact current local source runtime plan review'),('CSRT-02','distinct enrolled current source owner and reviewer local plan scope'),('CSRT-03','exact current local source and reviewed metric numeric stage replay')]]
