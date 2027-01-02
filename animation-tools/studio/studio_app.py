"""Single front door for the data-only studio while production is under build.

`prepare`: exact local story/chapter evidence to the generic factory entry.
`run-data`: independently rederive exact prepared graph, then run only its
closed data-stage worker set. No arbitrary project commands or media output.
`status`: report actual saved runner outcome, never 'production ready' based on
metadata. Live animation/provider/render/release remains a separate explicit
approved workflow; run-production is explicit and independently signed.
"""
import argparse,datetime,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'studio'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from studio import chapter_project_entry as ENTRY,project_factory as FACTORY,run as RUN,signer as SG
from series import reader_bridge as RB
RULES='studio-app-1'
# Explicit implemented data-only stage entrypoints. Unknown additions are held,
# not silently executed simply because an output has a JSON extension.
DATA_WORKERS=frozenset(('motion/native_turn_worker.py','motion/navigation_worker.py','studio/project_factory.py','studio/source_normalization.py','series/chapter_source_record.py','studio/capability_record.py','motion/layout_author.py','motion/layout_author_record.py','motion/layout.py','motion/worker.py','motion/camera_intent_worker.py','world/plan_world.py','world/track_worker.py','world/visibility_worker.py','world/record_worker.py','world/wind_worker.py','world/precipitation_record.py','world/precipitation_exposure.py','finish/shot_plan.py','finish/xsheet.py','finish/layerplan.py','finish/soundplan.py','finish/native_guides.py','finish/sound_editorial.py','finish/sound_assets.py','narration/plan_timing_record.py','narration/timing_record.py'))
class Held(ValueError):pass
def need(ok,why):
    if not ok:raise Held(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path,pin,home):
    p=Path(path);need(p.is_absolute() and p.resolve(strict=True)==p and p.is_file() and p.is_relative_to(home),'source is not an exact local project file')
    b=p.read_bytes();need(sha(b)==pin,'pinned source/project changed');return b
def ref(x,home):
    need(type(x) is dict and set(x)=={'path','sha256'},'invalid path/hash reference');return read(x['path'],x['sha256'],home)
def verify_data_graph(project):
    from studio import typed_audio_intent as TAI
    need(type(project) is dict and isinstance(project.get('stages'),list) and project['stages'],'missing actual project graph')
    for st in project['stages']:
        need(st.get('kind') not in (RUN.AMODAL_PACKET,'production-optical-source-delivery','production-optical-mask-delivery','optical-calibrated-view-delivery'),'private material source not code-only')
        if 'run' not in st:continue
        cmd=st['run']
        need(isinstance(cmd,list) and len(cmd)>=2 and cmd[0]=='{py}','invalid data graph command')
        metadata={RUN.SUPPLIED_PROJECTION_REQUEST,RUN.ORIGINAL_INTENT_MODE,RUN.SCENE_DESIGN_INTENT_MODE,*RUN.TYPED_SCENE_PROP_MODES,*RUN.TYPED_SCENE_SOURCE_MODES,RUN.SUPPLIED_BACKGROUND_REQUEST_MODE,RUN.OPTICAL_REFERENCE_REQUEST_MODE,RUN.OPTICAL_VIEW_REQUEST_MODE,RUN.OPTICAL_CAMERA_REQUEST_MODE,RUN.OPTICAL_FRAME_REQUEST_MODE,RUN.OPTICAL_METRIC_REQUEST_MODE,'source-continuity-requirements',*RUN.NORMALIZATION_MODES,RUN.APPROVED_RENDER_REQUEST_MODE,*RUN.APPROVED_NATIVE_MODES,*RUN.APPROVED_LAYOUT_MODES,*RUN.GROUND_JUMP_AUTH_MODES,*RUN.GROUND_JUMP_FORCE_MODES[:2],*RUN.NATIVE_ENV_INTENT_MODES,*RUN.NATIVE_LAYOUT_AUTHOR_MODES,*RUN.ENV_ART_JOBS_MODES,RUN.SERIES_RESEARCH_MODE,RUN.CHAR_REUSE_MODE,*RUN.NATIVE_GUIDE_MODES,'native-preview-technical-plan','native-preview-acceptance',RUN.NARRATOR_BODY_MODE,RUN.NARRATOR_BODY_CANDIDATE}|set(RUN.POSE_OBSERVER_MODES)|set(RUN.POSE_RASTER_META)|set(RUN.ARTICULATION_MODES)|set(RUN.NARRATION_MODES)|set(RUN.READER_PROTOCOL_MODES)|set(RUN.RIG_SUCCESSOR_MODES)|set(RUN.C2_METADATA_MODES)|{'environment-light-design','c2-unsigned-package','reviewed-sfx-binding','sound-procurement','component-catalog-recipe','multiview-component-catalog','approved-multiview-asset-pack','local-master','local-sfx-plan','sound-master','design-jobs','design-art-jobs','design-candidate-batch','design-candidate-pack','character-sheet-recipe','candidate-design-adoption','original-source'}
        try:mode=RUN.coordinator_mode(st)
        except (ValueError,TypeError,KeyError) as e:raise Held('invalid trusted metadata coordinator: '+str(e)) from e
        need(mode not in (RUN.CHAPTER_LOCAL_AUDIO_INTENT_MODE,RUN.CHAPTER_LOCAL_AUDIO_WORK_MODE,RUN.CHAPTER_SCENE_COMPLETION_MODE,RUN.CHAPTER_GLOBAL_STATE_MODE,RUN.CHAPTER_GLOBAL_AUDIO_WORK_MODE,*RUN.CHAPTER_NARRATOR_MODES,RUN.CHAPTER_GLOBAL_SOURCE_MODE,RUN.GLOBAL_STATE_ADMISSION_MODE,RUN.SCENE_NARRATION_REVIEW_MODE,RUN.SCENE_LOCAL_NARRATION_MODE,RUN.SCENE_RUNTIME_SOUND_MODE,RUN.SCENE_RUNTIME_SOUND_ROSTER_MODE,RUN.SCENE_RUNTIME_ACOUSTIC_WORK_MODE,RUN.SCENE_LOCAL_AUDIO_INTENT_MODE,RUN.SCENE_LOCAL_EFFECTS_MASTER_MODE,RUN.SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE,RUN.GLOBAL_AUDIO_ADMISSION_MODE,*RUN.GLOBAL_NARRATOR_MODES,*RUN.GLOBAL_AUDIO_MIX_MODES,*RUN.GLOBAL_MUX_MODES),"original narrator audio read requires exact signed private media scope")
        need(mode not in RUN.PERFORMANCE_REFERENCE_MODES,"actual performance reference source/candidate ancestry requires signed private media scope")
        need(mode!=RUN.SCENE_PERFORMANCE_WORK_MODE,"actual local speech and actor ancestry require exact signed private media read scope")
        need(mode!=RUN.SCENE_GLOBAL_PHYSICAL_WORK_MODE,'source-global physical work requires exact signed private source read scope; not code-only')
        need(mode not in (RUN.CHAPTER_INTRINSIC_METRIC_MODE,)+RUN.CHAPTER_ENV_INTRINSIC_MODES+RUN.CHAPTER_PROP_INTRINSIC_MODES+(RUN.CHAPTER_ENVIRONMENT_MODE,RUN.CHAPTER_LOCAL_SCOPE_MODE,)+RUN.CHAPTER_ACTOR_INTRINSIC_MODES+RUN.CHAPTER_DESIGN_MODES+RUN.CHAPTER_SCENE_ASSET_MODES,'actual canonical chapter source/cast ancestry requires exact signed private source scope')
        need(mode!=RUN.SCENE_GLOBAL_ACTOR_WORK_MODE,'actual source-global actor work ancestry requires exact signed private media scope')
        need(mode!=RUN.SCENE_ACTOR_VIEW_WORK_MODE,'actual source-local actor view ancestry requires exact signed private media scope')
        need(mode!=RUN.SCENE_ACTOR_DRAWING_WORK_MODE,'actual source-local actor drawing ancestry requires exact signed private media scope')
        need(mode not in RUN.GLOBAL_FINAL_PLAYBACK_MODES,'whole-source final mixed playback requires exact signed private scope; not code-only')
        need(mode not in RUN.GLOBAL_VISUAL_MODES,'whole-source visual clip/master/review requires exact signed private scope; not code-only')
        need(mode!=RUN.SCENE_GLOBAL_VISUAL_ADMISSION_MODE,'whole-source visual admission requires exact signed private visual source read; not code-only')
        need(mode!=RUN.SCENE_ORDINARY_ACTOR_MODE,'source-local ordinary actor binding requires exact signed private source read scope; not code-only')
        need(mode not in RUN.SCENE_ORDINARY_MOTION_MODES,'source-local ordinary native requires exact signed private source read scope; not code-only')
        need(mode not in RUN.SCENE_ORDINARY_GEOMETRY_MODES,'source-local ordinary geometry requires exact signed private source read scope; not code-only')
        need(mode!=RUN.SCENE_ORDINARY_PLAN_MODE,'source-local ordinary plan requires exact signed private source read scope; not code-only')
        need(mode!=RUN.SCENE_FINISHING_WORK_MODE,'local finishing work requires exact signed private source read scope; not code-only')
        need(mode!=RUN.SCENE_GLOBAL_DEPARTMENT_JOIN_MODE,'whole-source department join requires exact signed private source read scope; not code-only')
        need(mode!=RUN.SCENE_DEPARTMENT_JOIN_MODE,'scene department join requires exact signed private source read scope; not code-only')
        need(mode!=RUN.SCENE_RUNTIME_CALIBRATION_MODE,'local physical calibration requires exact signed private source read scope; not code-only')
        need(mode!=RUN.SCENE_RUNTIME_PHYSICAL_MODE,'local physical procurement requires exact signed private source read scope; not code-only')
        need(mode!=RUN.SCENE_ACTOR_INTRINSIC_MODE,"actual private actor ancestry requires exact signed media read scope")
        need(mode!=RUN.SEMANTIC_REVIEW_MODE,'actual private final film review requires owner signed media scope')
        need(mode not in (RUN.SUPPLIED_FRAME_PROOF,RUN.SUPPLIED_PROJECTION_PLATE)+RUN.SUPPLIED_PROJECTION_MEDIA+RUN.SUPPLIED_BACKGROUND_MEDIA_MODES+(RUN.SUPPLIED_BACKGROUND_PLATE_MODE,),'actual supplied source observation/adoption requires authorized media scope')
        need(mode not in RUN.ENV_ART_RETURN_MODES+RUN.NATIVE_BG_MODES+(RUN.ENV_PACKAGE_MODE,),'signed actual environment artwork scope required')
        need(mode not in (RUN.OPTICAL_MOUTH_MODE,RUN.OPTICAL_FACE_HAND_MODE)+RUN.FACE_HAND_MODES+RUN.MOUTH_MODES+RUN.ORDINARY_AUX_MODES+RUN.NATIVE_OBS_MODES+RUN.VISUAL_FINISH_MODES,'signed actual visual media scope required')
        need(mode not in RUN.PREVIEW_VISUAL_MODES,'independent image-only preview observation requires exact signed media stage')
        need(mode not in RUN.PREVIEW_EXEC_MODES,'actual isolated preview media requires signed media stage')
        need(all(o.get('kind') not in ('optical-calibrated-pose-view','optical-actor-metric-surface-reference') for o in st.get('makes',[])),'actual calibrated pose/reference acquisition requires signed media scope; no code-only source')
        need(mode not in (RUN.FIXED_BACKEND_MODE,RUN.SOURCE_SHADOW_MODE,RUN.OPTICAL_LIGHT_MODE) and mode not in RUN.OPTICAL_CALIBRATION_MODES,'calibrated source acquisition requires actual signed independent source media scope')
        need(mode not in RUN.OPTICAL_METRIC_MODES,'approved optical metric source bytes require independent signed media scope')
        need(mode not in RUN.OPTICAL_PRODUCTION_MODES+(RUN.OPTICAL_QUALIFICATION_MODE,),'actual production optical source/execution requires signed media stage')
        need(mode not in RUN.GENERATED_PRIVATE_MODES,'actual generated source observations and recipe pixel checks require signed media stage')
        need(mode not in RUN.POSE_ACQUISITION_MODES+RUN.AMODAL_INTAKE_MODES+RUN.HISTORICAL_CHAR_MODES+RUN.HISTORICAL_OBSERVATION_MODES+RUN.GENERATED_PRIVATE_MODES+RUN.CEL_PRIVATE_MODES+RUN.NATIVE_RENDER_EVIDENCE_MODES+(RUN.HISTORICAL_READOPT_MODE,),'pose acquisition including private embedded media JSON requires signed media run only')
        need(mode not in RUN.PRIVATE_SOURCE_READ_MODES+RUN.PREVIEW_TECH_MEDIA,'environment rank stage reads or writes actual raster bytes; signed media run only')
        if mode==RUN.SOURCE_PERFORMANCE_MODES[0]:
            from studio import typed_stage_requests as TS
            try:TS.verify_performance(project,st)
            except (ValueError,KeyError,TypeError,IndexError,RUN.Invalid) as error:
                raise Held('invalid typed performance requirements: '+str(error)) from error
        elif mode in (RUN.PROVIDER_REQUEST_MODE,RUN.PROVIDER_ATTEST_MODE,RUN.PROVIDER_PREFLIGHT_MODE,RUN.PROVIDER_POSITION_MODE):
            from studio import typed_design_requests as TD
            try:need(TD.verify_declaration(project,st),'invalid shared design metadata')
            except (ValueError,KeyError,TypeError,IndexError,RUN.Invalid) as exc:
                raise Held('current shared source design declaration required') from exc
        elif mode==RUN.PROVIDER_START_MODE:
            from studio import art_executor_runtime as RT
            try:need(RT.verify_declaration(project,st),'invalid shared design start')
            except (ValueError,KeyError,TypeError,IndexError,RUN.Invalid) as exc:
                raise Held('current shared design start declaration required') from exc
        elif mode==RUN.PROVIDER_TERMINAL_MODE:
            from studio import provider_terminal_stage as PT
            try:need(PT.verify_declaration(project,st),'invalid shared design terminal')
            except (ValueError,KeyError,TypeError,IndexError,RUN.Invalid) as exc:
                raise Held('current shared design terminal declaration required') from exc
        elif mode==RUN.PROVIDER_SETTLEMENT_MODE:
            from studio import provider_settlement_stage as PBS
            try:need(PBS.verify_declaration(project,st),'invalid shared design settlement')
            except (ValueError,KeyError,TypeError,IndexError,RUN.Invalid) as exc:
                raise Held('current shared design settlement declaration required') from exc
        elif mode==RUN.PROVIDER_ELIGIBILITY_MODE:
            from finish import art_execution as AE
            from studio import typed_design_requests as TD
            try:
                by={s['id']:s for s in project['stages']}
                need(st['makes'][0]['request_role']==TD.ROLE and
                     AE.validate_inputs(st,by,st['inputs'],TD._home(by)),
                     'invalid shared design eligibility')
            except (ValueError,KeyError,TypeError,IndexError,RUN.Invalid) as exc:
                raise Held('current shared design eligibility required') from exc
        elif mode==RUN.PROVIDER_READINESS_MODE:
            from studio import provider_readiness_stage as RD
            try:need(RD.verify_declaration(project,st),'invalid shared design readiness')
            except (ValueError,KeyError,TypeError,IndexError,RUN.Invalid) as exc:
                raise Held('current shared design readiness declaration required') from exc
        elif mode==RUN.PROVIDER_TOOL_MODE:
            from studio import provider_tool_validation as V
            try:V.validate_inputs(st,project['stages'],st['inputs'],None)
            except (ValueError,KeyError,TypeError) as error:raise Held('invalid tool proof: '+str(error)) from error
        elif mode==RUN.METRIC_SOURCE_MODES[0]:
            from studio import typed_stage_requests as TS
            by={s['id']:s for s in project['stages']}
            need(len(by)==len(project['stages']),'repeated typed stage')
            try:TS.verify_metric(by,st)
            except (ValueError,KeyError,TypeError,RUN.Invalid) as e:raise Held('invalid metric work: '+str(e)) from e
        elif mode=='approved-source-continuity':
            # This registered symbolic ledger is distinct from the diagnostic
            # source-continuity mode. Only the exact typed plan and its own
            # obligation set may enter the closed data route.
            owners={}
            for stage in project['stages']:
                for o in stage.get('makes',()):
                    need(o['id'] not in owners,'ambiguous symbolic plan producer')
                    owners[o['id']]=(stage,o)
            need(not st.get('diagnostic') and not RUN.media_stage(st) and st['department']=='world'
                 and all(i in owners for i in st['inputs']),'exact symbolic plan inputs required')
            (plan,p),(req,q)=[owners[i] for i in st['inputs']]
            need([p['kind'],q['kind']]==['plan-2','source-continuity-requirements']
                 and not (plan.get('diagnostic') or req.get('diagnostic') or req.get('guard_inputs'))
                 and RUN.coordinator_mode(plan)=='compile-plan'
                 and RUN.coordinator_mode(req)=='source-continuity-requirements'
                 and req['inputs']==[p['id']] and req['needs']==[plan['id']]
                 and st['needs']==[plan['id'],req['id']],
                 'symbolic continuity requires its exact current typed plan and selected obligations')
        elif mode!='source-continuity-requirements' and mode in RUN.PRECIP_MODES+RUN.PERFORMANCE_MODES+RUN.CONTINUITY_MODES+(RUN.RENDERER_ADVICE_MODE,RUN.DEPARTMENT_ROSTER_MODE,RUN.TYPED_STORY_SCENE_MODE,RUN.TYPED_STORY_JOBS_MODE,RUN.TYPED_STORY_JOIN_MODE,RUN.TYPED_STORY_SOUND_MODE,RUN.SCENE_NARRATION_MODE,RUN.SCENE_NARRATION_PRE_NATIVE_MODE,RUN.TYPED_STORY_ASSET_MODE,RUN.TYPED_STORY_NATIVE_MODE,RUN.GROUND_JUMP_DIAG_MODE,RUN.GROUND_JUMP_FORCE_MODES[2],RUN.NARRATOR_BODY_MODE,'sound-procurement','depth-rank-ledger','rank-provider','environment-frame-plan','environment-rank-layer-plan','actor-shadow-geometry','native-effect-work','native-effect-style','native-effect-geometry'):
            need(st.get('diagnostic') is True,'performance/world continuity/rank coordinator is diagnostic metadata only')
        elif mode==RUN.ELEVATED_FORCE_MODE:
            need(st.get('diagnostic') is True,'exact elevation force procurement is diagnostic metadata only')
        elif mode is not None:
            need(mode in metadata and (not st.get('diagnostic') or mode in RUN.NORMALIZATION_MODES),'only closed non-diagnostic metadata coordinators are supported: '+st['id'])
        elif st['id']==TAI.KIND:
            TAI.exact_stage(project)
        elif cmd[1]=='motion/elevated_step_record.py':
            outs=st.get('makes');o=outs[0] if isinstance(outs,list) and len(outs)==1 and isinstance(outs[0],dict) else {}
            i=o.get('id','');folders=[i]+(['elevated-step'] if i=='elevated-step-proof' else [])
            need(st.get('diagnostic') is True and isinstance(i,str) and FACTORY.ID.fullmatch(i) and any(cmd==['{py}','motion/elevated_step_record.py','--inputs','{inputs}','--output','{stage}/'+folder,'--diagnostic'] and o==dict(id=i,kind='elevated-step-proof',path=folder+'/proof.json') for folder in folders),'invalid exact elevation diagnostic declaration')
        elif cmd[1]=='motion/hand_point_record.py':
            # Exact metadata-only benign indicative point diagnostic.
            outs=st.get('makes');o=outs[0] if isinstance(outs,list) and len(outs)==1 and isinstance(outs[0],dict) else {}
            i=o.get('id','');folders=[i]+(['hand-point'] if i=='hand-point-proof' else [])
            need(st.get('diagnostic') is True and isinstance(i,str) and FACTORY.ID.fullmatch(i) and any(cmd==['{py}','motion/hand_point_record.py','--inputs','{inputs}','--output','{stage}/'+folder,'--diagnostic'] and o==dict(id=i,kind='hand-point-proof',path=folder+'/proof.json') for folder in folders),'invalid exact indicative point diagnostic declaration')
        elif cmd[1]=='motion/passive_support_record.py':
            # Exact metadata-only passive source support diagnostic.
            outs=st.get('makes');o=outs[0] if isinstance(outs,list) and len(outs)==1 and isinstance(outs[0],dict) else {}
            i=o.get('id','');folders=[i]+(['passive-support'] if i=='passive-support-proof' else [])
            need(st.get('diagnostic') is True and isinstance(i,str) and FACTORY.ID.fullmatch(i) and any(cmd==['{py}','motion/passive_support_record.py','--inputs','{inputs}','--output','{stage}/'+folder,'--diagnostic'] and o==dict(id=i,kind='passive-support-proof',path=folder+'/proof.json') for folder in folders),'invalid exact passive source support diagnostic declaration')
        elif cmd[1]=='motion/standing_bow_record.py':
            # Closed metadata-only standing bow diagnostic; exact declaration.
            outs=st.get('makes');o=outs[0] if isinstance(outs,list) and len(outs)==1 and isinstance(outs[0],dict) else {}
            i=o.get('id','');folders=[i]+(['standing-bow'] if i=='standing-bow-proof' else [])
            need(st.get('diagnostic') is True and isinstance(i,str) and FACTORY.ID.fullmatch(i) and any(cmd==['{py}','motion/standing_bow_record.py','--inputs','{inputs}','--output','{stage}/'+folder,'--diagnostic'] and o==dict(id=i,kind='standing-bow-proof',path=folder+'/proof.json') for folder in folders),'invalid exact standing bow diagnostic declaration')
        elif cmd[1]=='motion/hand_wave_record.py':
            # Closed metadata-only native wave diagnostic. Do not permit generic
            # script arguments, output names, media or a non-diagnostic privilege.
            outs=st.get('makes');o=outs[0] if isinstance(outs,list) and len(outs)==1 and isinstance(outs[0],dict) else {}
            i=o.get('id','');folders=[i]+(['hand-wave'] if i=='hand-wave-proof' else [])
            need(st.get('diagnostic') is True and isinstance(i,str) and FACTORY.ID.fullmatch(i) and any(cmd==['{py}','motion/hand_wave_record.py','--inputs','{inputs}','--output','{stage}/'+folder,'--diagnostic'] and o==dict(id=i,kind='hand-wave-proof',path=folder+'/proof.json') for folder in folders),'invalid exact hand wave diagnostic declaration')
        else:
            need(st.get('diagnostic') is True and cmd[1] in DATA_WORKERS,'stage is not a known diagnostic data-only worker: '+st['id'])
        for o in st['makes']:
            need(Path(o['path']).suffix.lower() in ('.json','.txt','.md','.csv') and o['kind'] not in (*RUN.NATIVE_RENDER_MEDIA,*RUN.POSE_ACQUISITION_MODES,*RUN.AMODAL_INTAKE_MODES,*RUN.HISTORICAL_CHAR_MODES,RUN.HISTORICAL_READOPT_MODE,'historical-current-component-geometry','historical-character-asset-observation',RUN.AMODAL_PACKET,'film','video','soundtrack','plate','production-art-raw','production-cel','bloodshot-raster','native-preview-frame','rendered','sound-worker-pcm','design-art-raw','design-art-return-bytes','environment-prop-rgba','environment-layer-rgba','local-sfx-source','local-sfx-stem-pcm','depth-ranked-raster','depth-ranked-render-candidate','component-materialized','design-view-materialized'),'data graph contains a media/production output')
    return True

def prepared(entry_spec_path,entry_spec_sha,report_path,report_sha):
    """Current verified prepared graph; no unsigned frozen authorization."""
    p=Path(entry_spec_path).resolve();home=p.parent;sraw=read(p,entry_spec_sha,home);spec=ENTRY.parse(sraw,'entry spec')
    r=ENTRY.parse(read(Path(report_path).resolve(),report_sha,home),'entry report');need(r['format']=='chapter-project-entry-report-1' and r['entry_spec_sha256']==entry_spec_sha and r['name']==spec['name'] and r['production_blocking'] is True,'entry report belongs to another source or claims production')
    need(isinstance(r.get('project'),dict),'entry held before project generation')
    fs=ref(r['outputs']['factory-spec.json'],home);praw=ref(r['project'],home);project=ENTRY.parse(praw,'project')
    if spec['mode']=='chapter':
        # Permissions may have been withdrawn after preparation. Repeat the
        # actual local as-of and current source permission/byte check now.
        F=RB.Files([home]);when=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        package,source_status,_=ENTRY.chapter(spec['source'],F,SG.PINNED,when);need(package is not None and source_status==r['source'],'current chapter source permission/evidence no longer stands');need(ENTRY.parse(ref(r['outputs']['chapter-package.json'],home),'original chapter package')==package,'chapter source or catalog changed since preparation');F.verify()
    elif spec['mode']=='typed-text':need(sha(ref(spec['source']['ref'],home))==r['source']['sha256'],'typed source changed')
    else:raise Held('unknown source mode')
    from studio import provider_tool_inputs as PTI
    PTI.verify_report(spec,ENTRY.parse(fs,'factory spec'))
    from studio import typed_preview_requests as TPV
    from studio import typed_wind_requests as TW
    factory_spec=ENTRY.parse(fs,'factory spec')
    need(('reader_prefix' in spec)==('reader_prefix' in factory_spec)
         and spec.get('reader_prefix')==factory_spec.get('reader_prefix'),
         'Saved reader prefix differs from the entry')
    from studio import typed_calibrated_requests as TCAL
    TCAL.verify_report(spec,factory_spec)
    TPV.verify_report(spec,factory_spec)
    from studio import typed_cel_requests as TCE, typed_state_requests as TST, typed_auxiliary_requests as TAX, typed_candidate_requests as TCA
    TCE.verify_report(spec,factory_spec)
    TAX.verify_report(spec,factory_spec)
    TCA.verify_report(spec,factory_spec)
    need((TST.FIELD in spec['factory'])==(TST.FIELD in factory_spec)
         and spec['factory'].get(TST.FIELD)==factory_spec.get(TST.FIELD),
         'state sources differ from original entry')
    need((TW.FIELD in spec['factory'])==(TW.FIELD in factory_spec)
         and spec['factory'].get(TW.FIELD)==factory_spec.get(TW.FIELD),
         'world sources differ from original entry')
    current=FACTORY.create(fs,sha(fs),home);need(current['production_blocking'] is True and current['project']==project,'prepared graph is not current factory output');verify_data_graph(project)
    if spec['mode']=='typed-text' and spec['factory'].get('typed_scene_source_authority') is True:
        from studio import character_setup as CS
        CS.verify_prepared(spec,r,home)
    from studio import chapter_department_orders as DO
    DO.verify_prepared(spec,r,home,current)
    from studio import typed_audio_intent as TAI
    TAI.verify_prepared(spec,r,home)
    from studio import typed_layout_inputs as TLI, typed_prop_requests as TPR, typed_world_inputs as TWI
    TLI.verify_prepared(spec,r,home,current)
    TWI.verify_prepared(spec,r,home,current)
    TPR.verify_prepared(spec,r,home,current)
    if 'character_order_scope' in project:
        from studio import next_metadata as NM
        scope=NM.prepared_scope(praw,r['character_setup']['character_work'],home)
        need(ref(r['outputs']['production-scope.json'],home)==FACTORY.canon(scope),
             'prepared scope differs from current source and work orders')
    else:
        need('production-scope.json' not in r['outputs'],'unexpected prepared production scope')
    return r,project,current

def run_data(entry_spec_path,entry_spec_sha,report_path,report_sha,out):
    r,p,cur=prepared(entry_spec_path,entry_spec_sha,report_path,report_sha);home=Path(entry_spec_path).resolve().parent;out=Path(out).resolve();need(out.is_relative_to(home) and out!=home,'data output must be dedicated project subfolder')
    report,code=RUN.run(r['project']['path'],out,quiet=True,release=None,dag=None,expected_project_sha=r['project']['sha256'])
    need(report.get('released') is None,'data-only application may never release')
    return dict(format=RULES,status='DATA_RUN_BLOCKED' if report.get('release',{}).get('blocked') else 'DATA_RUN_COMPLETE_NOT_PRODUCTION',production_ready=False,runner_exit=code,stages=report.get('stages',[]),factory_holds=cur['holds'],release=report.get('release'))

def composed_data(entry_spec_path,entry_spec_sha,report_path,report_sha,request_path,request_sha,composed_path,composed_sha):
    """Verify exact factory base + declared fixed worker extension at execution.

    A composed project cannot be self-authorizing: rederive its graph from
    independently pinned input bytes, recheck all current source permissions,
    and refuse every materializing mode before invoking the real runner.
    """
    from studio import department_graph as DG
    r,p,cur=prepared(entry_spec_path,entry_spec_sha,report_path,report_sha)
    home=Path(entry_spec_path).resolve().parent
    rq=ENTRY.parse(read(Path(request_path).absolute(),request_sha,home),'department request bundle')
    need(type(rq) is dict and set(rq) in ({'format','requests'},{'format','requests','render_mode'}) and rq['format']==DG.RULES,'invalid exact department request bundle')
    path=Path(composed_path).absolute()
    need(path.parent==home and path.suffix=='.json' and path not in (Path(entry_spec_path).resolve(),Path(report_path).resolve(),Path(request_path).resolve(),Path(r['project']['path']).resolve()),'composed project must have its own local JSON identity')
    raw=read(path,composed_sha,home);actual=ENTRY.parse(raw,'composed graph')
    expected=DG.extend(p,rq['requests'],home,render_mode=rq.get('render_mode'))['project']
    need(actual==expected,'composed graph is not current fixed extension of the verified factory base')
    verify_data_graph(actual)
    need(not any(RUN.media_stage(st) for st in actual['stages'] if 'run' in st),'composed data graph contains a materializing worker')
    RUN.load(path,None,composed_sha)
    return r,cur,path

def run_composed_data(entry_spec_path,entry_spec_sha,report_path,report_sha,request_path,request_sha,composed_path,composed_sha,out):
    r,cur,path=composed_data(entry_spec_path,entry_spec_sha,report_path,report_sha,request_path,request_sha,composed_path,composed_sha)
    home=Path(entry_spec_path).resolve().parent;out=Path(out).resolve()
    need(out.is_relative_to(home) and out!=home,'data output must be dedicated project subfolder')
    # Re-read exact declaration immediately before ordinary runner starts.
    need(sha(path.read_bytes())==composed_sha,'composed graph changed before invocation')
    report,code=RUN.run(path,out,quiet=True,release=None,dag=None,expected_project_sha=composed_sha)
    need(sha(path.read_bytes())==composed_sha and report.get('released') is None,'composed graph changed during invocation or unexpected release')
    return dict(format=RULES,status='DATA_RUN_BLOCKED' if report.get('release',{}).get('blocked') else 'DATA_RUN_COMPLETE_NOT_PRODUCTION',production_ready=False,runner_exit=code,stages=report.get('stages',[]),factory_holds=cur['holds'],release=report.get('release'),composed_sha256=composed_sha)

def status(report_path,report_sha):
    p=Path(report_path).resolve();r=ENTRY.parse(read(p,report_sha,p.parent),'runner report');need(type(r) is dict and isinstance(r.get('stages'),list),'wrong runner report');states={}
    for s in r['stages']:states[s['state']]=states.get(s['state'],0)+1
    return dict(format=RULES,report_sha256=report_sha,reported_stage_states=states,reported_release=r.get('release'),production_ready=False,authority='saved runner result only; no current gate or playback certification')

def main(argv=None):
    argv=sys.argv[1:] if argv is None else argv
    if argv[:1]==['chapter-folder']:
        from studio import chapter_folder
        return chapter_folder.main(argv[1:])
    if argv[:1]==['desk']:
        from studio import production_desk
        return production_desk.main(argv[1:])
    if argv[:1]==['compose']:
        from studio import department_graph
        return department_graph.main(argv[1:])
    if argv[:1]==['continue-scene']:
        from studio import scene_pipeline_requests
        return scene_pipeline_requests.main(argv[1:])
    if argv[:1]==['retake']:
        from studio import retake_report
        return retake_report.main(argv[1:])
    if argv[:1]==['film-playback-review']:
        from film import owner_playback
        return owner_playback.main(argv[1:])
    if argv[:1]==['film-semantic-review']:
        from film import semantic_manual_review
        return semantic_manual_review.main(argv[1:])
    if argv[:1]==['sound-listening-review']:
        from studio import sound_listening_work_order
        return sound_listening_work_order.main(argv[1:])
    if argv[:1]==['sound-review-packet']:
        from studio import sound_review_packet
        return sound_review_packet.main(argv[1:])
    if argv[:1]==['sound-reuse-desk']:
        from studio import sound_reuse_desk
        return sound_reuse_desk.main(argv[1:])
    if argv[:1]==['performance-reference-review']:
        from studio import performance_reference_review
        return performance_reference_review.main(argv[1:])
    if argv[:1]==['design-independent-review']:
        from studio import design_independent_review_work_order
        return design_independent_review_work_order.main(argv[1:])
    if argv[:1]==['design-owner-review']:
        from studio import design_owner_work_order
        return design_owner_work_order.main(argv[1:])
    if argv[:1]==['supplied-background-adoption-request']:
        from world import supplied_background_adoption
        return supplied_background_adoption.main(argv[1:])
    if argv[:1]==['background-projection-work-order']:
        from finish import background_projection_work_order
        return background_projection_work_order.main(argv[1:])
    if argv[:1]==['cel-join-work-orders']:
        from studio import cel_join_work_orders
        return cel_join_work_orders.main(argv[1:])
    if argv[:1]==['cel-return-work-orders']:
        from studio import cel_return_work_orders
        return cel_return_work_orders.main(argv[1:])
    if argv[:1]==['cel-dispatch-review']:
        from studio import cel_dispatch_work_order
        return cel_dispatch_work_order.main(argv[1:])
    if argv[:1]==['cel-independent-review']:
        from studio import cel_independent_review_work_order
        return cel_independent_review_work_order.main(argv[1:])
    if argv[:1]==['cel-picture-review']:
        from studio import cel_picture_review_work_order
        return cel_picture_review_work_order.main(argv[1:])
    if argv[:1]==['cel-work-orders']:
        from studio import cel_work_orders
        return cel_work_orders.main(argv[1:])
    if argv[:1]==['next-metadata']:
        from studio import next_metadata
        return next_metadata.main(argv[1:])
    if argv[:1]==['advance-story']:
        from studio import typed_story_advance
        return typed_story_advance.main(argv[1:])
    if argv[:1]==['advance-chapter']:
        from studio import chapter_advance_entry
        return chapter_advance_entry.main(argv[1:])
    if argv[:1]==['run-production']:
        from studio import production_launch
        return production_launch.main(argv[1:])
    if argv[:1]==['prepare-media']:
        from studio import media_preflight
        return media_preflight.main(argv[1:])
    p=argparse.ArgumentParser(description=__doc__+'\nUse desk for the production job desk; compose and continue-scene for exact pinned department declarations without execution.');sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('prepare');a.add_argument('--entry-spec',required=True,type=Path);a.add_argument('--entry-sha256',required=True)
    a=sub.add_parser('run-data');a.add_argument('--entry-spec',required=True,type=Path);a.add_argument('--entry-sha256',required=True);a.add_argument('--report',required=True,type=Path);a.add_argument('--report-sha256',required=True);a.add_argument('--out',required=True,type=Path)
    a=sub.add_parser('run-composed-data')
    for arg in ('entry-spec','report','requests','composed','out'):a.add_argument('--'+arg,required=True,type=Path)
    for arg in ('entry','report','requests','composed'):a.add_argument('--'+arg+'-sha256',required=True)
    a=sub.add_parser('status');a.add_argument('--report',required=True,type=Path);a.add_argument('--report-sha256',required=True)
    n=p.parse_args(argv)
    try:
        if n.action=='prepare':
            s=n.entry_spec.resolve();result=ENTRY.entry(read(s,n.entry_sha256,s.parent),n.entry_sha256,s.parent)
        elif n.action=='run-data':result=run_data(n.entry_spec,n.entry_sha256,n.report,n.report_sha256,n.out)
        elif n.action=='run-composed-data':result=run_composed_data(n.entry_spec,n.entry_sha256,n.report,n.report_sha256,n.requests,n.requests_sha256,n.composed,n.composed_sha256,n.out)
        else:result=status(n.report,n.report_sha256)
        print(json.dumps(result,indent=2,default=str));return 3 if n.action!='status' and result.get('status')!='DATA_RUN_COMPLETE_NOT_PRODUCTION' else 0
    except (ValueError,KeyError,TypeError,OSError,RUN.Invalid) as e:print(json.dumps({'status':'BLOCKED','production_ready':False,'reason':str(e)[:350]}),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
