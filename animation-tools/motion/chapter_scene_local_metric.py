"""Current source-reviewed local documentary metric return and actual numeric
layout/stage replay. No global physical plan; no production native motion,
calibrated force, render, cross-scene transit or approval from a fixture.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import layout_approved as LA,layout_requirements as Q,stage as ST,worker as W
from plan import chapter_scene_intrinsic_metric_work as M,chapter_scene_native as CN,chapter_scene_metric_scope as CLMS,planner as PP,schema as X
from world import chapter_environment_intrinsic as E,chapter_environment_native_material as N
from series import chapter_coverage_record as CV
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from studio.reader_attestation import principal_identity
from world import precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
WORKER='motion/chapter_scene_local_metric.py'
REVIEW='chapter-scene-local-metric-review';RETURN='approved-chapter-scene-local-metric-return';MODES=(REVIEW,RETURN)
RR=REVIEW+'-1';AR=RETURN+'-1';OWNER='chapter-scene-local-metric-owner';REVIEWER='chapter-scene-local-metric-reviewer'
OWNER_RULE=OWNER+'-1';REVIEWER_RULE=REVIEWER+'-1';PACKET='chapter-scene-local-metric-input-1'
need=PC.need
def sha(d):return W.sha(W.canon(d))
def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid local metric review/return identity')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    q=Counter(kinds)
    if mode==RETURN:return q==Counter({REVIEW:1})
    n=q.pop('data',0);r=q.pop('skeleton',0);a=q.pop('articulation',0)
    return mode==REVIEW and n>=5 and r>=1 and a==r and q==Counter({M.KIND:1,E.BIND:1})
def intent(work,j):
    # Stable source, canonical panel/scene clock and exact intrinsic digests.
    # No volatile source grant event or approval-version cycle in source roots.
    e=j['environment_intrinsic']
    return dict(origin=work['origin'],raw_source_sha256=work['source']['sha256'],series=work['series'],chapter=work['chapter'],request_sha256=work['request_sha256'],
        scene=j['scene'],location=j['canonical_location'],local_plan_sha256=j['local_plan_sha256'],metric_request_sha256=sha(j['metric_request']),
        source_units=j['source_units'],source_panels=j['source_panels'],source_action_map=j['source_action_map'],original_global_frames=j['original_global_frames'],global_frames=j['global_frames'],native_range=j['local_native_range'],
        environment_geometry_sha256=e['geometry_sha256'],environment_appearance_sha256=e['appearance_sha256'],
        actor_intrinsics=[dict(entity=a['source_entity'],canonical=a['canonical_entity'],rig_sha256=a['rig']['sha256']) for a in j['actor_intrinsics']],
        prop_intrinsics=[dict(entity=p['source_entity'],canonical=p['canonical_entity'],intrinsic_sha256=p['intrinsic_sha256']) for p in j['prop_intrinsics']])
def local_scope(q,source,reading,work,scene):
    need(work['origin']=='canonical-chapter-panels' and work['scope_sha256']==X.sha({k:v for k,v in work.items() if k!='scope_sha256'}) and work['production_release'] is False,'stale or foreign canonical chapter work')
    hits=[j for j in work['scenes'] if j['scene']==scene];need(len(hits)==1,'unknown or duplicate current local scene');j=hits[0]
    need(j['scene_work_sha256']==X.sha({k:v for k,v in j.items() if k!='scene_work_sha256'}),'stale source-local procurement row')
    p=PP.make(source,reading=reading,delivery_rates=(24,48,60));sc=CN.propose_schedule(p,reading,q)
    timing=work.get('narration_record')
    if timing is not None:
        from narration import chapter_scene_timing as NT
        pin=work['narration_timing'];need(pin['kind']=='approved-chapter-scene-narration-timing' and pin['sha256']==W.sha(W.canon(timing)+b'\n') and timing['work']==work['source_work'] and timing['source_event']==work['source_event'],'foreign exact timed source metric ancestor')
        sc=NT.schedule_from_reviewed(q,source,reading,timing)
    else:need('narration_timing' not in work,'missing exact timed source record')
    need(sc['schedule_sha256']==work['schedule_sha256'] and p['plan_sha256']==work['source_plan_sha256'] and q['request_sha256']==work['request_sha256'],'foreign canonical chapter plan/schedule/source')
    locals=[l for l in sc['scenes'] if l['scene']==scene];need(len(locals)==1,'foreign source scene')
    l=locals[0];from series import chapter_scene_asset_source as C
    scope=C.source_scope(q,source,reading);z=CLMS.compile_scope(q,source,reading,scope,C.jobs(scope),sc,narration_record=timing)
    ls=next(s for s in z['scenes'] if s['scene']==scene)
    need(z['scope_sha256']==work['source_scene_scope_sha256'] and j['local_source_scope_sha256']==ls['scene_scope_sha256'] and j['local_record_sha256']==l['local_sha256'] and j['local_plan_sha256']==l['plan']['plan_sha256'],'foreign exact canonical chapter panel/local source plan')
    need(j['source_panels']==ls['panels'] and j['source_units']==ls['source_units'] and j['source_action_map']==ls['source_action_map'] and j['source_events']==ls['source_events'] and j['canonical_location']==ls['canonical_location'] and j['global_frames']==ls['new_global_frames'] and j['original_global_frames']==ls['original_global_frames'] and j['local_native_range']==ls['local_native_range'],'canonical panel/action/scene/clock mapping differs')
    return j,l

def numeric(q,source,reading,work,packet,kit,binding,props,rigs,claims,cals,material):
    """Actual numerical helper. Only registered review supplies live authority."""
    j,l=local_scope(q,source,reading,work,packet['intent']['scene']);p=l['plan'];sr=W.canon(l['source']);pr=W.canon(p)
    need(packet['format']==PACKET and packet['intent']==intent(work,j),'foreign canonical chapter local metric intent')
    want=j['actor_intrinsics'];b=LA.LR.bindings(W.canon(binding),rigs)
    need(set(b)=={x['source_entity'] for x in want} and len(set(b.values()))==len(b),'missing/extra/aliased local source rig')
    for x in want:
        i=x['source_entity'];need(W.sha(rigs[b[i]])==x['rig']['sha256'],'foreign current local source rig')
        from character import skeleton as SK
        r=W.exact_json(rigs[b[i]],'exact rig');need(r['character']==x['asset_actor'] and abs(SK.Skeleton(r).height-x['height_m'])<=1e-8,'source rig identity or height differs')
    need(set(props['props'])=={x['source_entity'] for x in j['prop_intrinsics']} and all(sha(props['props'][x['source_entity']])==x['intrinsic_sha256'] for x in j['prop_intrinsics']),'wrong exact chapter local prop geometry')
    expected=dict(j['environment_intrinsic'],source_work=work['source_work'],source_event=work['source_event'])
    need(material['environment']==expected and material['format']==N.FORMAT and material['physical_verified'] is False and material['production_release'] is False,'foreign exact chapter documentary material proof')
    clean={}
    for i,cal in cals.items():
        need(cal['scene_intent']==packet['intent'],'foreign canonical chapter documentary calibration')
        clean[i]={k:v for k,v in cal.items() if k!='scene_intent'}
    fields=LA.claim_scope(l['source'],kit,binding,props,claims,clean)
    proof,C,L=Q.compare_candidate(j['metric_request'],sr,pr,W.canon(kit),W.canon(binding),W.canon(props),rigs)
    stage=ST.from_plan(p,L['layout'],environment_surface_materials=material['environment_surface_materials']);need(not ST.problems(stage),'native chapter local stage refused: '+str(ST.problems(stage)[:2]))
    need(stage['samples_n']==j['local_native_range'][1]-j['local_native_range'][0]+1 and stage['source']['plan_sha256']==p['plan_sha256'],'wrong local native clock or source')
    env=N.numeric_stage_scope(p,L,kit,stage,material)
    return dict(origin='canonical-chapter-panels',scene=j['scene'],intent=packet['intent'],fields=fields,constraints=C,layout=L,stage=stage,metric_candidate=proof,source_plan=p,environment_scope=env,environment_material_proof=material,source_coverage=work['actual_source_coverage_verified'],
        authority='EXACT_CANONICAL_CHAPTER_LOCAL_DOCUMENTARY_NUMERIC_CANDIDATE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact local metric source record')
def pin(rec,i):return PC.pin(rec[i][1])
def review(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(REVIEW,RETURN)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(REVIEW,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact non-draft selected local metric work, source roots and rigs required')
    need(m.source_ok(),'current original source grant required');PC.approved(c,m,ids)
    wi=next(i for i in ids if rec[i][1]['kind']==M.KIND);ds=[o for st in c.project['stages'] if st.get('run')==['{py}',M.WORKER,M.MODE] for o in st.get('makes',[]) if o['id']==wi]
    need(ds==[M.declaration(wi)],'wrong current local metric work producer')
    with MA.stage_scope(m,c.project,M.MODE,ds[0]):
        F=M.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));PC.wait([x['verdict'] for x in F]==['PASS'],'current local metric work not independently verified')
    MA.active(REVIEW,RETURN)
    work=read(rec,wi);need(work['source_event']==m.d['source']['event'] and work['actual_source_coverage_verified'] is True,'foreign current source event or missing actual panel coverage')
    roots={i:read(rec,i) for i in ids if rec[i][1]['kind']=='data'}
    need(all(not rec[i][1]['parents'] and not PC.guarded(rec[i][1]) and i in {q['id'] for q in m.source_scope()['inputs']} for i in roots),'all local metric documents must be direct immutable owner-authorized source roots')
    pp=[i for i,d in roots.items() if d.get('format')==PACKET];need(len(pp)==1,'exact one local metric return packet')
    packet=roots[pp[0]];PC.keys(packet,'format intent kit binding claims calibrations','local metric return packet')
    need(type(packet['calibrations']) is list and packet['calibrations'] and all(PC.AD.ident(i) for i in [packet['kit'],packet['binding'],packet['claims'],*packet['calibrations']]),'exact named independent local calibration documents required')
    docids=[packet['kit'],packet['binding'],packet['claims'],*packet['calibrations']]
    need(len(docids)==len(set(docids)) and set(docids)==set(roots)-set(pp),'exact selected local metric return document roles')
    j=next((j for j in work['scenes'] if j['scene']==packet['intent']['scene']),None);need(j is not None,'foreign work scene')
    rb=roots[packet['binding']];want={a['source_entity']:a for a in j['actor_intrinsics']};rids=[i for i in ids if rec[i][1]['kind']=='skeleton']
    need(set(rids)=={a['rig']['id'] for a in want.values()} and all(pin(rec,a['rig']['id'])==a['rig'] for a in want.values()),'wrong direct selected exact source rigs')
    aids=[i for i in ids if rec[i][1]['kind']=='articulation']
    need(set(aids)=={a['articulation']['id'] for a in want.values()} and all(pin(rec,a['articulation']['id'])==a['articulation'] for a in want.values()),'exact selected current intrinsic articulation per canonical actor required')
    EI=next(i for i in ids if rec[i][1]['kind']==E.BIND)
    need(pin(rec,EI)==work['environment_binding']==j['environment_intrinsic']['binding'],'wrong selected exact current canonical chapter environment documentary binding')
    need(type(rb.get('bindings')) is dict and set(rb['bindings'])==set(want) and len(set(rb['bindings'].values()))==len(want),'foreign or aliased exact local rig bindings')
    rigs={rb['bindings'][i]:rec[a['rig']['id']][0].read_bytes() for i,a in want.items()}
    need(all(W.exact_json(b,'current chapter rig')['fixture'] is False for b in rigs.values()),'diagnostic source rig is not eligible for independently reviewed chapter local candidate')
    # The current intrinsic documentary prop roster is a selected ancestor,
    # never a fresh arbitrary per-room copy or shape override.
    pr={'format':'metric-prop-geometry-1','props':{}}
    if j['prop_intrinsics']:
        pi=work['prop_binding']['id'];need(pin(rec,pi)==work['prop_binding'],'stale intrinsic prop record')
        gp=read(rec,pi)['geometry'];need(pin(rec,gp['id'])==gp,'foreign intrinsic prop bytes')
        allprops=read(rec,gp['id'])['props'];pr['props']={x['source_entity']:allprops[x['source_entity']] for x in j['prop_intrinsics']}
    source=read(rec,work['normalized']['id']);reading=read(rec,work['reading']['id'])
    q,ctx=CV.registered_context(m,c.root,c.project,work['chapter_record']['id'],work['source']['id'])
    j,l=local_scope(q,source,reading,work,packet['intent']['scene'])
    need(M.coverage(q,ctx,source,reading)==work['source_panel_crosswalk'],'current canonical chapter coverage mismatch')
    kit=roots[packet['kit']];material=N.live_material_inputs(m,c,rec,EI,work['source_work'],j['scene'],l['plan'],kit)
    z=numeric(q,source,reading,work,packet,kit,rb,pr,rigs,roots[packet['claims']],{i:roots[i] for i in packet['calibrations']},material)
    return dict(format=RR,work=pin(rec,wi),source_event=work['source_event'],documents=[pin(rec,i) for i in sorted(roots)],rigs=[pin(rec,i) for i in sorted(rids)],articulations=[pin(rec,i) for i in sorted(aids)],proof=z,authority='LOCAL_DOCUMENTARY_REVIEW_REQUEST_ONLY',production_release=False)
def decision(role,d):
    need(role in (OWNER,REVIEWER),'invalid local metric reviewer')
    return [dict(rule=role,verdict='PASS',scope_sha256=sha(d),source_event=d['source_event'],observed='Exact local documentary metric inputs and source-bound numeric layout/stage candidate reviewed; no physical support, movement, art or release approval')]
def verify_reviews(m,a,d):
    o=signed(m,a,OWNER,OWNER_RULE,'owner');r=signed(m,a,REVIEWER,REVIEWER_RULE,'reviewer');grant=m.d['source']
    need(principal_identity(o['by'])==principal_identity(grant['by']) and o['key_id']==grant['key_id'] and principal_identity(o['by'])!=principal_identity(r['by']) and o['key_id']!=r['key_id'] and o['evidence']==decision(OWNER,d) and r['evidence']==decision(REVIEWER,d),'missing distinct exact local documentary owner/reviewer scope')
    return dict(owner_event=o['event'],review_event=r['event'])
def derive(m,c,rec,s,g,mode):
    if mode==REVIEW:return review(m,c,rec,s,g)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(RETURN,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact current local metric review only')
    i=ids[0];a=rec[i][1];PC.approved(c,m,[i]);ds=[o for st in c.project['stages'] if st.get('run')==['{py}',WORKER,REVIEW] for o in st.get('makes',[]) if o['id']==i]
    need(ds==[declaration(REVIEW,i)],'exact current metric review declaration required')
    with MA.stage_scope(m,c.project,REVIEW,ds[0]):
        d=review(m,c,rec,PC.selected(a),PC.guarded(a))
    need(d==read(rec,i),'current reviewed local source metric proof differs')
    return dict(format=AR,review=pin(rec,i),source_event=d['source_event'],work=d['work'],proof=d['proof'],reviews=verify_reviews(m,a,d),authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
def declared_scope(project,o,s,g,rec,mode):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact local metric declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft local metric declaration required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit signed private local metric source scope required')
    MA.active(mode);MA.require(m,project,mode,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec,mode)
    d=derive(live,c,rec,selected,guards,mode);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards,mode)==d,'source geometry calibration or review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local metric metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(mode,False,declared,b,rec,selected,guards)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='CILR-01' if mode==REVIEW else 'CILR-02';version=RR if mode==REVIEW else AR
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current independently reviewed local scene documentary metric inputs, no art or physical support proof',evidence=dict(kind='measured',source='current registered source work, exact independent calibration docs and current signed review',checker=WORKER,checker_version=version,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'],'local metric approval is not draft metadata')
        MA.active(mode);MA.require(c.m,c.project,mode,declaration(mode,c.id))
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local metric record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(mode,c.id);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local metric output path')
        d=derive(m,c,rec,s,g,mode);need(c.file.read_bytes()==W.canon(d)+b'\n','local metric record differs from independent exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'local metric current source ancestry changed')
        return [row('PASS','current source-specific exact documentary geometry review' if mode==REVIEW else 'exact separately signed current intrinsic documentary scope; art, physical support and release not approved')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id=i,family='chapter-scene-local-metric-review',department='layout',purpose=p,applies_to=['studio'],inputs=[M.KIND,E.BIND,REVIEW,RETURN],unit='artifact',tolerance='exact source-local scope, current calibrated documentary fields and independently rederived numeric layout/stage; not physical or visual approval',tolerance_source='current source and signed independent metric scope',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual source approved actor media and independent calibrated source not available; pure numeric fixture cannot verify production gate',faults=['chapter_scene_local_metric:test_two_actual_numeric_source_scopes','chapter_scene_local_metric:test_private_read_refused','chapter_scene_local_metric:test_exact_review_scope_and_roles']) for i,p in [('CILR-01','exact local source metric documentary review request'),('CILR-02','exact distinct current owner/reviewer local documentary metric return')]]
