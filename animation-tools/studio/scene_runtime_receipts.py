"""Closed private source-local runtime metadata receipt contract.

Unlike the previous generic in-process-metadata receipt, each exact worker
states its selected and guard roster, and the lineage writer and reader
independently verify it against the registered parent records, declaration,
actual files and diagnostic status. Receipts are provenance, not proof of
source, physical, visual or owner approval. Legacy short receipts refuse.
"""
import hashlib,importlib,re
FORMAT='scene-runtime-metadata-receipt-1'
EXECUTION='in-process-metadata'
RT='motion/scene_runtime.py'
CHAPTER_ASSET='series/chapter_scene_asset_source.py'
CHAPTER_DESIGN='assets/chapter_scene_design_dispatch.py'
CHAPTER_INTRINSIC='assets/chapter_scene_actor_intrinsic.py'
CHAPTER_ENV='world/chapter_environment_intrinsic.py'
CHAPTER_PROP='world/chapter_scene_prop_intrinsic.py'
SCENE_ORDINARY_GEOMETRY='motion/scene_ordinary_geometry.py'
SCENE_ORDINARY_MOTION='motion/scene_ordinary_motion.py'
MULTI_MODE_WORKERS=('narration/chapter_scene_narration_record.py','film/scene_global_final_review.py','motion/chapter_scene_runtime.py','studio/chapter_scene_ordinary.py','motion/chapter_scene_local_metric.py','narration/global_narrator_production.py','finish/scene_global_audio_mix.py',SCENE_ORDINARY_MOTION,SCENE_ORDINARY_GEOMETRY,RT,CHAPTER_ASSET,CHAPTER_DESIGN,CHAPTER_INTRINSIC,CHAPTER_PROP,CHAPTER_ENV)
MOTION='typed-scene-runtime-motion-candidate'
CAMERA='typed-scene-runtime-camera-world-candidate'
ENV='typed-scene-local-environment-input'
VIEW='typed-scene-local-environment-view-work'
PHYSICAL='typed-scene-runtime-physical-work-order'
REVIEW='typed-scene-runtime-plan-review'
PLAN='approved-typed-scene-runtime-plan'
STAGE='approved-typed-scene-runtime-stage'
SPECS={
 'source-weather-work-orders':('world/source_weather_work.py',True,('plan-2',)),
 'approved-scene-global-final-playback-review':('film/scene_global_final_review.py',False,()),
 'approved-scene-global-final-playback-complete':('film/scene_global_final_review.py',False,()),
 'approved-chapter-scene-ordinary-actor-binding':('assets/chapter_scene_ordinary_actor_binding.py',False,()),
 'chapter-scene-runtime-plan-review':('motion/chapter_scene_runtime.py',False,()),
 'approved-chapter-scene-runtime-plan':('motion/chapter_scene_runtime.py',False,()),
 'approved-chapter-scene-runtime-stage':('motion/chapter_scene_runtime.py',False,()),
 'approved-chapter-scene-ordinary-plan':('studio/chapter_scene_ordinary.py',False,()),
 'approved-chapter-scene-ordinary-layout':('studio/chapter_scene_ordinary.py',False,()),
 'approved-chapter-scene-ordinary-stage':('studio/chapter_scene_ordinary.py',False,()),
 'approved-scene-global-visual-master':('film/scene_global_visual_master.py',False,()),
 'approved-scene-global-visual-review':('film/scene_global_visual_review.py',False,()),
 'approved-scene-global-visual-admission':('film/scene_global_visual_admission.py',False,()),
 'chapter-scene-local-metric-review':('motion/chapter_scene_local_metric.py',False,()),
 'approved-chapter-scene-local-metric-return':('motion/chapter_scene_local_metric.py',False,()),
 'chapter-scene-local-metric-work-orders':('plan/chapter_scene_intrinsic_metric_work.py',False,()),
 'approved-scene-ordinary-actor-binding':('assets/scene_ordinary_actor_binding.py',False,()),
 'approved-scene-ordinary-motion':(SCENE_ORDINARY_MOTION,False,()),
 'approved-scene-ordinary-camera':(SCENE_ORDINARY_MOTION,False,()),
 'approved-scene-ordinary-layout':(SCENE_ORDINARY_GEOMETRY,False,()),
 'approved-scene-ordinary-stage':(SCENE_ORDINARY_GEOMETRY,False,()),
 'chapter-scene-narration-timing-request':('narration/chapter_scene_narration_record.py',False,()),
 'approved-chapter-scene-narration-timing':('narration/chapter_scene_narration_record.py',False,()),
 'approved-global-narrator-request':('narration/global_narrator_production.py',False,()),
 'approved-global-original-narrator':('narration/global_narrator_production.py',False,()),
 'approved-chapter-local-audio-intent':('finish/chapter_local_audio_intent.py',False,()),
 'chapter-local-audio-work':('finish/chapter_local_audio_work.py',True,()),
 'chapter-global-audio-work':('finish/chapter_global_audio_work.py',True,()),
 'approved-chapter-scene-completion':('studio/chapter_scene_completion.py',False,()),
 'approved-chapter-global-state-admission':('world/chapter_global_state_admission.py',False,()),
 'approved-chapter-global-source-scope':('studio/chapter_global_source_scope.py',False,()),
 'approved-scene-global-state-admission':('world/scene_global_state_admission.py',False,()),
 'approved-scene-global-audio-admission':('finish/scene_global_audio_production.py',False,()),
 'approved-scene-global-audio-pcm':('finish/scene_global_audio_mix.py',False,()),
 'approved-scene-global-audio-master':('finish/scene_global_audio_mix.py',False,()),
 'typed-scene-global-audio-assembly':('finish/scene_global_audio_assembly.py',True,('typed-scene-runtime-sound-roster','scene-narration-reviewed-global')),
 'approved-scene-local-effects-master':('finish/scene_local_effects_master.py',False,()),
 'approved-scene-local-audio-intent':('finish/scene_local_audio_intent.py',False,()),
 'chapter-environment-documentary-review':(CHAPTER_ENV,False,()),
 'approved-chapter-environment-documentary-binding':(CHAPTER_ENV,False,()),
 'chapter-scene-prop-geometry-review':(CHAPTER_PROP,False,()),
 'approved-chapter-scene-prop-intrinsic-binding':(CHAPTER_PROP,False,()),
 'approved-scene-ordinary-plan':('studio/scene_ordinary_plan.py',False,()),
 'typed-scene-local-finishing-work':('finish/scene_finishing_work.py',True,('typed-scene-global-department-join','typed-scene-runtime-department-join')),
 'chapter-scene-actor-intrinsic-review':(CHAPTER_INTRINSIC,False,()),
 'approved-chapter-scene-actor-intrinsic-binding':(CHAPTER_INTRINSIC,False,()),
 'chapter-scene-design-dispatch-request':(CHAPTER_DESIGN,False,()),
 'chapter-scene-design-art-jobs':(CHAPTER_DESIGN,False,()),
 'chapter-local-environment-work':('world/chapter_environment_scope.py',True,('chapter-local-metric-scope',)),
 'chapter-local-metric-scope':('plan/chapter_scene_metric_scope.py',True,('chapter-native-schedule','chapter-coverage')),
 'typed-story-global-physical-work-roster':('motion/scene_global_physical_work.py',True,(PHYSICAL,'typed-scene-runtime-physical-calibration-candidate')),
 'chapter-scene-asset-source-authority':(CHAPTER_ASSET,False,()),
 'chapter-scene-design-work-orders':(CHAPTER_ASSET,False,()),
 'typed-scene-global-department-join':('studio/scene_global_department_join.py',True,('typed-scene-runtime-department-join','typed-scene-runtime-sound-roster','typed-scene-runtime-acoustic-work','typed-scene-global-actor-work-roster','typed-scene-local-environment-roster','typed-story-global-physical-work-roster')),
 REVIEW:(RT,False,()),PLAN:(RT,False,()),STAGE:(RT,False,()),
 MOTION:('motion/scene_runtime_motion.py',True,()),
 CAMERA:('motion/scene_runtime_camera.py',True,(MOTION,)),
 ENV:('world/scene_environment_input.py',True,()),
 VIEW:('world/scene_environment_views.py',True,(ENV,CAMERA)),
 'typed-scene-local-environment-roster':('world/scene_environment_roster.py',True,(ENV,VIEW)),
 PHYSICAL:('motion/scene_runtime_physical_work.py',True,(MOTION,)),
 'typed-scene-runtime-physical-calibration-candidate':('motion/scene_runtime_physical_intake.py',True,(PHYSICAL,)),
}
PIN=('id','kind','version','fp','sha256')
HEX=re.compile(r'[a-f0-9]{64}\Z')
def need(ok,why):
    if not ok:raise ValueError(why)
def same(a,b):
    if type(a) is not type(b):return False
    if type(a) is dict:return set(a)==set(b) and all(same(a[k],b[k]) for k in a)
    if type(a) is list:return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b
def owns(mode):return mode in SPECS
def module(worker):return importlib.import_module(worker[:-3].replace('/','.'))
def pin(a):
    d={k:a[k] for k in PIN}
    need(type(d['id']) is str and d['id'] and type(d['kind']) is str and d['kind'] and type(d['version']) is int and d['version']>=1 and all(type(d[k]) is str and HEX.fullmatch(d[k]) for k in ('fp','sha256')),'malformed exact runtime parent pin')
    return d
def roster(rows):
    need(type(rows) is list,'exact runtime receipt roster required')
    ids=[]
    for r in rows:
        need(type(r) is dict and set(r)==set(PIN) and same(r,pin(r)),'malformed exact runtime receipt parent')
        ids.append(r['id'])
    need(ids==sorted(set(ids)),'runtime receipt parent roster not unique and canonical')
    return rows
def rules(mode,u):
    return u.MASTER_RULE if mode=='approved-scene-global-visual-master' else u.rules(mode) if SPECS[mode][0] in MULTI_MODE_WORKERS else u.RULES
def roles(mode,kinds,u):
    return u.roles(mode,kinds) if mode=='approved-scene-global-visual-master' or SPECS[mode][0] in MULTI_MODE_WORKERS else u.roles(kinds)
def declaration(mode,o,u):
    if SPECS[mode][0]=='film/scene_global_final_review.py':return u.declaration(mode,o['id'],o.get('fps'))
    if mode=='approved-scene-global-visual-master':return u.declaration(mode,o['id'],o['fps'])
    if mode=='approved-scene-global-visual-review':return u.declaration(o['id'],o['fps'])
    return u.declaration(mode,o['id']) if SPECS[mode][0] in MULTI_MODE_WORKERS else u.declaration(o['id'])
def inputs_ok(mode,S,G,A,*,st=None):
    worker,draft,draft_roles=SPECS[mode];u=module(worker)
    roster(S);roster(G);si={x['id'] for x in S};gi={x['id'] for x in G}
    semantic=[x for x in G if x['kind']!='code'];semantic_ids={x['id'] for x in semantic}
    allowed = not semantic
    if worker==SCENE_ORDINARY_MOTION:
        allowed = u.guard_roles(mode,(x['kind'] for x in semantic),rigs=sum(x['kind']=='skeleton' for x in S))
    elif mode=='approved-scene-global-audio-pcm' and semantic:
        from studio import chapter_sound_requests as sound
        allowed = sound.pcm_receipt_siblings(S,G,A)
    need(not si&gi and all(x['kind']!='code' for x in S) and allowed,
         'runtime semantic source/implementation guards overlap or wrong kind')
    need({'src:'+worker,'src:studio/scene_runtime_receipts.py'}<=gi,'exact worker and receipt implementation guards missing')
    need(roles(mode,[x['kind'] for x in S],u),'wrong exact runtime selected role kinds/count')
    if st is not None:need(type(st.get('inputs')) is list and len(st['inputs'])==len(si) and set(st['inputs'])==si and set(st.get('guard_inputs',[]))==semantic_ids and len(st.get('guard_inputs',[]))==len(semantic_ids),'runtime receipt selected role declaration differs')
    for r in S+G:
        a=A[r['id']]
        need(same(pin(a),r),'runtime receipt parent differs from actual registered current pin')
        need(type(a.get('draft')) is bool and a['draft']==(r['kind'] in draft_roles),'runtime receipt parent draft authority differs')
    return u
def build(mode,diagnostic,declared,raw,rec,selected,guards):
    """Called by actual worker after source/geometry/clock checks and fresh
    output verification. No worker-specific assumptions or approvals added."""
    worker,draft,_=SPECS[mode];need(type(diagnostic) is bool and diagnostic==draft and type(raw) is bytes and bool(raw),'runtime receipt output mode/draft/bytes differ')
    all_ids=[*selected,*guards];need(len(all_ids)==len(set(all_ids)),'duplicate runtime selected or guard ID')
    A={i:rec[i][1] for i in all_ids};S=[pin(A[i]) for i in sorted(selected)];G=[pin(A[i]) for i in sorted(guards)]
    u=inputs_ok(mode,S,G,A);need(same(declared,declaration(mode,declared,u)),'wrong runtime receipt output declaration')
    return dict(format=FORMAT,mode=mode,worker=worker,rules=rules(mode,u),diagnostic=draft,output=dict(declared,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw)),selected=S,guards=G,production_release=False)
def matches(st,w,files,inputs,guards,artifacts,*,output_artifact=None):
    """Same actual validator used before publication and on independent
    readback. Compare against live record kinds/draft too: receipt parent
    tuples alone did not include kind and a resealed kind substitution
    could otherwise be interpreted as a different source role."""
    try:
        from studio import run as RUN
        mode=RUN.coordinator_mode(st);need(owns(mode),'foreign runtime mode')
        worker,draft,_=SPECS[mode];need(st.get('diagnostic',False) is draft and st['run']==['{py}',worker,mode] and len(st['makes'])==1,'wrong exact runtime staging scope')
        u=inputs_ok(mode,inputs,guards,artifacts,st=st);o=st['makes'][0]
        need(same(o,declaration(mode,o,u)) and type(files) is dict and set(files)=={o['path']},'wrong exact runtime declared output roster')
        f=files[o['path']];need(type(f) is dict and set(f)=={'sha256','bytes'} and type(f['sha256']) is str and HEX.fullmatch(f['sha256']) and type(f['bytes']) is int and f['bytes']>0,'wrong runtime output file evidence')
        expected=dict(format=FORMAT,mode=mode,worker=worker,rules=rules(mode,u),diagnostic=draft,output=dict(o,**f),selected=inputs,guards=guards,production_release=False)
        need(same(w,expected),'runtime work receipt differs from exact worker statement')
        if output_artifact is not None:
            a=output_artifact;need(a['id']==o['id'] and a['kind']==o['kind'] and a['draft'] is draft and a['sha256']==f['sha256'],'runtime published artifact role/draft/hash differs')
        return True
    except (KeyError,TypeError,ValueError,AttributeError,IndexError):return False
