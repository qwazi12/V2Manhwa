"""Generate actual fixed production worker declarations from typed artifact roles.

No scene-specific source, arbitrary commands or authority. A stage is a request
to the ordinary runner, never a signature or an assertion of successful work.
"""
import copy,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
import run as RUN
from studio import production_contract as PC
from finish import sound_coordinator as SC
RULES='department-graph-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def identifier(x):
    return isinstance(x,str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',x) is not None
# The declared inputs are artifact identities, not arbitrary files. Exact worker
# role schemas, current receipts and owner permissions are independently replayed
# at runtime by their actual coordinators.
SINGLE={
 RUN.ORIGINAL_INTENT_MODE:(RUN.ORIGINAL_INTENT_WORKER,'character-design','original-design-intent','original-design-intent.json'),
 'reader-work-orders':(RUN.NORMALIZATION_WORKER,'intake','reader-work-orders','reader-work-orders.json'),
 'normalize-source':(RUN.NORMALIZATION_WORKER,'intake','story-source','story-source.json'),
 'normalize-reading':(RUN.NORMALIZATION_WORKER,'planning','story-reading','story-reading.json'),
 'compile-plan':(RUN.NORMALIZATION_WORKER,'planning','plan-2','plan.json'),
 'approved-render-request':(RUN.APPROVED_RENDER_REQUEST_WORKER,'render','renderrequest','approved-render-request.json'),
 'native-guide-numerical-record':(RUN.NATIVE_GUIDE_WORKER,'layout','native-guide-numerical-record','native-guides.json'),
 'native-guide-record':(RUN.NATIVE_GUIDE_WORKER,'layout','native-guides','native-guides.json'),
 'native-character-reuse-proof':(RUN.CHAR_REUSE_WORKER,'character-design','native-character-reuse-proof','native-character-reuse-proof.json'),
 'articulation-assembly-jobs':(RUN.ARTICULATION_WORKER,'character-design','articulation-assembly-jobs','articulation-assembly-jobs.json'),
 'articulation-pose-evidence':(RUN.ARTICULATION_WORKER,'character-design','articulation-pose-evidence','articulation-pose-evidence.json'),
 'articulation-adopt':(RUN.ARTICULATION_WORKER,'character-design','articulation','articulation.json'),
 'environment-light-design':(RUN.ENVIRONMENT_WORKER,'lighting','environment-light-design','environment-light-design.json'),
 'canonical-skeleton':(RUN.RIG_SUCCESSOR_WORKER,'character-design','skeleton','skeleton.json'),
 'articulation-work-orders':(RUN.RIG_SUCCESSOR_WORKER,'character-design','articulation-work-orders','articulation-work-orders.json'),
 'canonical-asset-catalog':(RUN.RIG_SUCCESSOR_WORKER,'character-design','asset-catalog','asset-catalog.json'),
 'canonical-asset-pack':(RUN.RIG_SUCCESSOR_WORKER,'character-design','asset-pack','asset-pack.json'),
 'c2-design-draft':(RUN.C2_METADATA_WORKER,'character-design','c2-design-draft','design-set-draft.json'),
 'c2-design-set':(RUN.C2_METADATA_WORKER,'character-design','c2-design-set','design-set.json'),
 'c2-model-sheet':(RUN.C2_METADATA_WORKER,'character-design','c2-model-sheet','model-sheet.json'),
 'c2-sheet-unsigned':(RUN.C2_METADATA_WORKER,'character-design','c2-sheet-unsigned','character-sheet-unsigned.json'),
 'c2-sheet-signature':(RUN.C2_METADATA_WORKER,'character-design','c2-sheet-signature','character-sheet-signature.json'),
 'c2-sheet-approved':(RUN.C2_METADATA_WORKER,'character-design','character-sheet','character-sheet.json'),
 'rank-provider':(RUN.CANDIDATE_WORKER,'render','depth-ranked-candidate-provider','ranked-provider.json'),
 **{k:(RUN.READER_PROTOCOL_WORKER,'intake',k,k+'.json') for k in RUN.READER_PROTOCOL_MODES},
 RUN.APPROVED_CHAPTER_COVERAGE_MODE:(RUN.APPROVED_CHAPTER_COVERAGE_WORKER,'planning','approved-chapter-coverage','approved-chapter-coverage.json'),
 RUN.CHAPTER_COVERAGE_MODE:(RUN.CHAPTER_COVERAGE_WORKER,'planning','chapter-coverage','chapter-coverage.json'),
 RUN.SOURCE_INTEGRITY_MODE:(RUN.SOURCE_INTEGRITY_WORKER,'intake','chapter-source-integrity','chapter-source-integrity.json'),
 RUN.SERIES_CONTINUITY_MODE:(RUN.SERIES_RESEARCH_WORKER,'intake','series-research-continuity','series-research-continuity.json'),
 RUN.SERIES_RESEARCH_MODE:(RUN.SERIES_RESEARCH_WORKER,'intake','series-research','series-research.json'),
 RUN.NARRATOR_BODY_CANDIDATE:(RUN.NARRATOR_BODY_WORKER,'planning','narrator-body-review','narrator-body-review.json'),
 RUN.NARRATOR_BODY_MODE:(RUN.NARRATOR_BODY_WORKER,'planning','narrator-disposition','narrator-disposition.json'),
 'narration-set':(RUN.NARRATION_WORKER,'sound','narration','narration-set.json'),
 'reviewed-narration-timing':(RUN.NARRATION_WORKER,'planning','reviewed-narration-timing','reviewed-narration-timing.json'),
 'reviewed-narration-plan':(RUN.NARRATION_WORKER,'planning','plan-2','reviewed-narration-plan.json'),
 'c2-unsigned-package':(RUN.C2_PACKAGE_WORKER,'character-design','c2-unsigned-package','c2-unsigned-package.json'),
 'environment-rank-ledger':(RUN.ENV_RANK_CONSUMER,'compositing','environment-depth-ranked-ledger','environment-ranked-ledger.json'),
 'depth-rank-ledger':(RUN.DEPTH_RANK_WORKER,'compositing','depth-ranked-layer-ledger','depth-ranked-layer-ledger.json'),
 'continuity-authoring':(RUN.CONTINUITY_WORKER,'world','continuity-authoring','continuity-authoring.json'),
 'continuity-directives':(RUN.CONTINUITY_WORKER,'world','world-directives','world-directives.json'),
 'source-continuity-requirements':(RUN.CONTINUITY_WORKER,'world','source-continuity-requirements','source-continuity-requirements.json'),
 'approved-source-continuity':(RUN.CONTINUITY_WORKER,'world','approved-source-continuity','approved-source-continuity.json'),
 'approved-continuity-authoring':(RUN.CONTINUITY_WORKER,'world','approved-continuity-authoring','approved-continuity-authoring.json'),
 'approved-continuity-compile':(RUN.APPROVED_CONTINUITY_COMPILE_WORKER,'world','approved-continuity-compile','approved-continuity-compile.json'),
 'approved-actor-state-plan':(RUN.APPROVED_WORLD_WORKER,'world','actor-state-plan','actor-state-plan.json'),
 'approved-air-roster':(RUN.APPROVED_WORLD_WORKER,'world','air-roster','air-roster.json'),
 'approved-air-spec':(RUN.APPROVED_WORLD_WORKER,'world','air-spec','air-spec.json'),
 'approved-world-compile':(RUN.APPROVED_WORLD_WORKER,'world','world-compile','world-compile.json'),
 'approved-wind-source':(RUN.APPROVED_WIND_WORKER,'world','wind-source','wind.json'),
 'approved-wind-contract':(RUN.APPROVED_WIND_WORKER,'world','wind-contract','wind-contract.json'),
 'approved-wind-pin':(RUN.APPROVED_WIND_WORKER,'world','wind-pin','wind-pin.json'),
 'approved-wind-field':(RUN.APPROVED_WIND_WORKER,'world','wind-field','wind-field.json'),
 'approved-native-state-join':(RUN.STATE_JOIN_WORKER,'world','approved-native-state-join','approved-native-state-join.json'),
 **{k:(RUN.NATIVE_APERTURE_WORKER,'world',k,k+'.json') for k in RUN.NATIVE_APERTURE_MODES},
 'coupled-aperture-candidate':(RUN.COUPLED_APERTURE_WORKER,'motion','coupled-aperture-candidate','coupled-aperture-candidate.json'),
 'aperture-motion-candidate':(RUN.APERTURE_ADAPTER_WORKER,'motion','aperture-motion-candidate','aperture-motion-candidate.json'),
 'aperture-work':(RUN.APERTURE_WORKER,'world','aperture-work','aperture-work.json'),
 'precipitation-retention-model':(RUN.PRECIP_RETENTION_WORKER,'effects','precipitation-retention-model','precipitation-retention-model.json'),
 'qualified-precipitation-work':(RUN.QUAL_PRECIP_WORKER,'effects','qualified-precipitation-work','qualified-precipitation-work.json'),
 'precipitation-model-request':(RUN.PRECIP_MODEL_WORKER,'world','precipitation-model-request','precipitation-model-request.json'),
 'precipitation-model-qualification':(RUN.PRECIP_MODEL_WORKER,'world','precipitation-model-qualification','precipitation-model-qualification.json'),
 'air-model-calibration-request':(RUN.AIR_MODEL_WORKER,'world','air-model-calibration-request','air-model-calibration-request.json'),
 'air-model-calibration':(RUN.AIR_MODEL_WORKER,'world','air-model-calibration','air-model-calibration.json'),
 'world-source-evidence-adopt':(RUN.NATIVE_WSP_WORKER,'world','world-source-evidence','world-source-evidence.json'),
 'approved-world-directives':(RUN.APPROVED_DIRECTIVES_WORKER,'world','world-directives','world-directives.json'),
 'source-continuity':(RUN.CONTINUITY_WORKER,'world','source-continuity','source-continuity.json'),
 'native-continuity-proof':(RUN.CONTINUITY_WORKER,'world','native-continuity-proof','native-continuity-proof.json'),
 'continuity-compile':(RUN.CONTINUITY_WORKER,'world','continuity-world-compile','continuity-world-compile.json'),
 'reviewed-sfx-binding':(RUN.REVIEWED_SOUND_WORKER,'sound','reviewed-sfx-binding','sound/reviewed-bindings/reviewed-sfx-binding.json'),
 **{x:(RUN.COMPONENT_WORKER,'character-design',x,x+'.json') for x in RUN.COMPONENT_META},
 'speech-mouth-work':(RUN.PERFORMANCE_WORKER,'drawing','speech-mouth-work-draft','speech-mouth-work.json'),
 'speech-performance':(RUN.PERFORMANCE_WORKER,'animation','speech-performance-draft','speech-performance.json'),
 'performance-exposure':(RUN.PERFORMANCE_WORKER,'animation','performance-exposure','performance-exposure.json'),
 'performance-work-orders':(RUN.PERFORMANCE_WORKER,'drawing','performance-native-work-orders','performance-work-orders.json'),
 'local-master':(RUN.LOCAL_PACKAGE_WORKER,'sound','local-sfx-master','sound/local-master/local-sfx-master.json'),
 'local-sfx-duck-intent':(RUN.DUCK_WORKER,'sound','local-sfx-duck-intent','local-sfx-duck-intent.json'),
 'local-sfx-plan':(RUN.LOCAL_SFX_WORKER,'sound','local-sfx-mix-plan','sound/local-mix-plan/local-sfx-mix-plan.json'),
 'original-source':(RUN.ORIGINAL_SOURCE_WORKER,'intake','original-story-source-record','original-source-record.json'),
 'design-jobs':(RUN.DESIGN_JOB_WORKER,'character-design','design-job-set','design-jobs.json'),
 'design-art-jobs':(RUN.DESIGN_ART_WORKER,'character-design','design-art-job-set','design-art-jobs.json'),
 'design-candidate-batch':(RUN.DESIGN_RETURN_WORKER,'character-design','design-art-candidate-set','design-candidate-batch.json'),
 'design-candidate-pack':(RUN.DESIGN_RETURN_WORKER,'character-design','design-art-candidate-pack','design-candidate-pack.json'),
 'character-sheet-recipe':(RUN.DESIGN_ADOPTION_WORKER,'character-design','character-sheet-recipe','character-sheet-recipe.json'),
 'candidate-design-adoption':(RUN.DESIGN_ADOPTION_WORKER,'character-design','candidate-design-adoption','candidate-design-adoption.json'),
 'jobs':(RUN.CEL_WORKER,'drawing','production-cel-job-set','production-cel-jobs.json'),
 'returns':(RUN.CEL_WORKER,'drawing','production-cel-return-set','production-cel-returns.json'),
 'ledger':(RUN.RASTER_WORKER,'compositing','bloodshotlayers','native-layer-ledger.json'),
 'candidate':(RUN.CANDIDATE_WORKER,'render','bloodshot-render-candidate','candidate/render-candidate.json'),
 'sound-delivery-credit-work':(RUN.SOUND_CREDIT_WORKER,'sound','sound-delivery-credit-work','sound-delivery-credit-work.json'),
 'sound-procurement':(RUN.SOUND_WORKER,'sound','sound-procurement-draft','sound-procurement.json'),
 'sound-master':(RUN.SOUND_WORKER,'sound','sound-master',SC.MASTER)}
from world import track_worker as TRACK
NATIVE_TRACK_MODES={'actor-visibility':('world/visibility_worker.py',None,'actor-visibility.json'),
                    **{kind:(TRACK.WORKER,lane,name) for kind,(lane,name) in TRACK.TRACK_MODES.items()}}
def declaration(mode,sid,params):
    if mode==RUN.PROVIDER_REQUEST_MODE:
        from studio import provider_request_stage as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_POSITION_MODE:
        from studio import provider_position as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_PREFLIGHT_MODE:
        from studio import provider_preflight_stage as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_READINESS_MODE:
        from studio import provider_readiness_stage as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_ELIGIBILITY_MODE:
        from finish import art_execution as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_START_MODE:
        from studio import art_executor_runtime as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_TERMINAL_MODE:
        from studio import provider_terminal_stage as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_SETTLEMENT_MODE:
        from studio import provider_settlement_stage as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_ATTEST_MODE:
        from studio import provider_attestation as V
        return V.dg_declaration(mode,sid,params)
    if mode==RUN.PROVIDER_TOOL_MODE:
        from studio import provider_tool_validation as V
        return V.dg_declaration(mode,sid,params)
    from finish import native_picture_record as NP
    if mode in NP.MODES:
        need(set(params)=={'output_id'} or set(params)=={'output_id','scoped'} and params['scoped'] is True,'exact native exposure/picture output scope')
        return NP.WORKER,'animation' if mode==NP.MODES[0] else 'compositing',[NP.declaration(mode,params['output_id'],params.get('scoped',False))]
    if mode=='sound-plan':
        from studio import chapter_sound_requests as sound
        return sound.sound_plan_declaration(params)
    if mode=='shot-plan':
        from studio import role_output as RO
        need(set(params)=={'output_id'} or set(params)=={'output_id','scoped'} and params['scoped'] is True,'exact native shot plan output identity or deterministic scope required')
        i=params['output_id'];return 'finish/shot_plan.py','planning',[dict(id=i,kind='shot-plan',path=RO.scoped(i,'shots.json') if params.get('scoped') else 'shots.json')]
    if mode in NATIVE_TRACK_MODES:
        from studio import role_output as RO
        need(set(params)=={'output_id'} or set(params)=={'output_id','scoped'} and params['scoped'] is True,'exact native track output identity or deterministic scope required')
        worker,_,name=NATIVE_TRACK_MODES[mode];i=params['output_id']
        return worker,'world',[dict(id=i,kind=mode,path=RO.scoped(i,name) if params.get('scoped') else name)]
    if mode in RUN.PROP_PLAYBACK_MODES:
        from film import ordinary_prop_playback as PB
        need(set(params)=={'output_id','fps'},'exact distinct prop playback output and delivery rate')
        return RUN.PROP_PLAYBACK_WORKER,'final',[PB.declaration(mode,params['output_id'],params['fps'])]
    if mode in getattr(RUN,'PROP_MASTER_MODES',()):
        from film import ordinary_prop_master as PM
        need(set(params)=={'output_id','fps'},'exact distinct prop master output and delivery rate')
        return RUN.PROP_MASTER_WORKER,'final',[PM.declaration(mode,params['output_id'],params['fps'])]
    if mode==RUN.RENDERER_ADVICE_MODE:
        from studio import renderer_profile_advice as A
        need(set(params)=={'output_id'},'exact renderer advisory identity')
        return A.WORKER,'render',[A.declaration(params['output_id'])]
    if mode==RUN.RECURRING_STATE_MODE:
        from studio import recurring_state_work_record as RS
        need(set(params)=={'output_id'},'exact recurring-state work identity');return RS.WORKER,'intake',[RS.declaration(params['output_id'])]
    if mode==RUN.PANEL_STATE_MODE:
        from studio import panel_state_work_record as PS
        need(set(params)=={'output_id'},'exact panel-state work identity');return PS.WORKER,'intake',[PS.declaration(params['output_id'])]
    if mode==RUN.POPULATION_MODE:
        from studio import population_work_record as PW
        need(set(params)=={'output_id'},'exact population work order identity');return PW.WORKER,'intake',[PW.declaration(params['output_id'])]
    if mode==RUN.DEPARTMENT_ROSTER_MODE:
        from studio import department_work_roster_record as DWR
        need(set(params)=={'output_id'},'exact department work roster identity')
        return DWR.WORKER,'planning',[DWR.declaration(params['output_id'])]
    if mode==RUN.ELEVATED_FORCE_MODE:
        from motion import elevated_step_force_work as EFW
        need(set(params)=={'output_id'},'exact elevation force procurement work role')
        return EFW.WORKER,'motion',[EFW.declaration(params['output_id'])]
    if mode==RUN.SEAT_FORCE_MODE:
        from motion import seat_cycle_force_work as SFW
        need(set(params)=={'output_id'},'exact seat force procurement work role')
        return SFW.WORKER,'motion',[SFW.declaration(params['output_id'])]
    if mode in ('seat-diagnostic-stage','seat-diagnostic-motion'):
        required={'output_id'}|({'rig_bindings'} if mode=='seat-diagnostic-motion' else set())
        need(set(params)==required,'exact seat native diagnostic output and rig binding scope');i=params['output_id']
        if mode=='seat-diagnostic-motion':
            m=params['rig_bindings'];need(type(m) is dict and len(m)==1 and all(identifier(k) and isinstance(v,str) and v for k,v in m.items()),'exact one explicit logical rig binding')
        k='stage' if mode=='seat-diagnostic-stage' else 'motion'
        return 'motion/worker.py','layout' if k=='stage' else 'motion',[dict(id=i,kind=k,path=i+'/'+k+'.json'),dict(id=i+'-receipt',kind='report',path=i+'/receipt.json')]
    if mode=='seat-cycle-proof':
        need(set(params)=={'output_id'},'exact seat diagnostic identity');i=params['output_id']
        return 'motion/seat_cycle_record.py','motion',[dict(id=i,kind=mode,path=i+'/proof.json')]
    if mode in ('grounded-turn-proof','head-action-proof','hand-wave-proof','standing-bow-proof','hand-point-proof','passive-support-proof','elevated-step-proof'):
        need(set(params)=={'output_id'},'exact native action diagnostic identity');i=params['output_id']
        return {'grounded-turn-proof':'motion/grounded_turn_record.py','head-action-proof':'motion/head_action_record.py','hand-wave-proof':'motion/hand_wave_record.py','standing-bow-proof':'motion/standing_bow_record.py','hand-point-proof':'motion/hand_point_record.py','passive-support-proof':'motion/passive_support_record.py','elevated-step-proof':'motion/elevated_step_record.py'}[mode],'motion',[dict(id=i,kind=mode,path=i+'/proof.json')]
    if mode in ('terminal-diagnostic-stage','terminal-route-proposal','terminal-route-proof'):
        need(set(params)=={'output_id'},'exact terminal diagnostic identity');i=params['output_id']
        if mode=='terminal-diagnostic-stage':return 'motion/worker.py','layout',[dict(id=i,kind='stage',path=i+'/stage.json'),dict(id=i+'-report',kind='report',path=i+'/receipt.json')]
        return 'motion/terminal_route.py','motion',[dict(id=i,kind=mode,path=i+'/'+('proposal.json' if mode=='terminal-route-proposal' else 'proof.json'))]
    if mode==RUN.BACKGROUND_SEED_MODE:
        from world import environment_layout_seed as ES
        need(set(params)=={'output_id'},'exact source environment layout seed identity')
        return ES.WORKER,'background',[ES.declaration(params['output_id'])]
    if mode==RUN.SCENE_ACTOR_INTRINSIC_MODE:
        from assets import scene_actor_intrinsic as A
        need(set(params)=={"output_id"},"exact actor intrinsic binding identity")
        return A.WORKER,"character-design",[A.declaration(params["output_id"])]
    if mode==RUN.CHAPTER_ORDINARY_ACTOR_MODE:
        from assets import chapter_scene_ordinary_actor_binding as A
        need(set(params)=={'output_id'},'exact chapter ordinary actor identity')
        return A.WORKER,'character-design',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_ORDINARY_ACTOR_MODE:
        from assets import scene_ordinary_actor_binding as A
        need(set(params)=={'output_id'},'exact local ordinary actor identity')
        return A.WORKER,'character-design',[A.declaration(params['output_id'])]
    if mode in RUN.SCENE_ORDINARY_MOTION_MODES:
        from motion import scene_ordinary_motion as A
        need(set(params)=={'output_id'},'exact local ordinary native identity')
        return A.WORKER,'animation' if mode==A.MOTION else 'camera',[A.declaration(mode,params['output_id'])]
    if mode in RUN.SCENE_ORDINARY_GEOMETRY_MODES:
        from motion import scene_ordinary_geometry as A
        need(set(params)=={'output_id'},'exact local ordinary geometry identity')
        return A.WORKER,'layout',[A.declaration(mode,params['output_id'])]
    if mode==RUN.SCENE_ORDINARY_PLAN_MODE:
        from studio import scene_ordinary_plan as A
        need(set(params)=={'output_id'},'exact local ordinary plan identity')
        return A.WORKER,'planning',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_FINISHING_WORK_MODE:
        from finish import scene_finishing_work as A
        need(set(params)=={'output_id'},'exact local finishing work identity')
        return A.WORKER,'exposure',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_GLOBAL_DEPARTMENT_JOIN_MODE:
        from studio import scene_global_department_join as A
        need(set(params)=={'output_id'},'exact global source department join identity')
        return A.WORKER,'planning',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_ENVIRONMENT_ROSTER_MODE:
        from world import scene_environment_roster as A
        need(set(params)=={'output_id'},'exact whole-source local environment roster identity')
        return A.WORKER,'background',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_ENVIRONMENT_VIEW_MODE:
        from world import scene_environment_views as A
        need(set(params)=={'output_id'},'exact source-local environment view-work identity')
        return A.WORKER,'background',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_ENVIRONMENT_MODE:
        from world import scene_environment_input as A
        need(set(params)=={'output_id'},'exact source-local environment input identity')
        return A.WORKER,'background',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_GLOBAL_PHYSICAL_WORK_MODE:
        from motion import scene_global_physical_work as A
        need(set(params)=={'output_id'},'exact source-global physical work roster identity')
        return A.WORKER,'animation',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_GLOBAL_ACTOR_WORK_MODE:
        from assets import scene_actor_global_work as A
        need(set(params)=={'output_id'},'exact source-global actor work roster identity')
        return A.WORKER,'character-design',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_ACTOR_VIEW_WORK_MODE:
        from assets import scene_actor_view_work as A
        need(set(params)=={'output_id'},'exact local source actor view work identity')
        return A.WORKER,'animation',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_ACTOR_DRAWING_WORK_MODE:
        from assets import scene_actor_drawing_work as A
        need(set(params)=={'output_id'},'exact local source actor drawing work identity')
        return A.WORKER,'character-design',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_RUNTIME_CAMERA_MODE:
        from motion import scene_runtime_camera as A
        need(set(params)=={'output_id'},'exact local runtime camera/world candidate identity')
        return A.WORKER,'camera',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_RUNTIME_ACOUSTIC_WORK_MODE:
        from finish import scene_runtime_acoustic_work as A
        need(set(params)=={'output_id'},'exact runtime acoustic work identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_RUNTIME_SOUND_ROSTER_MODE:
        from finish import scene_runtime_sound_roster as A
        need(set(params)=={'output_id'},'exact runtime sound roster identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.CHAPTER_LOCAL_AUDIO_INTENT_MODE:
        from finish import chapter_local_audio_intent as A
        need(set(params)=={'output_id'},'exact approved chapter-local audio intent identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.CHAPTER_LOCAL_AUDIO_WORK_MODE:
        from finish import chapter_local_audio_work as A
        need(set(params)=={'output_id'},'exact canonical chapter-local audio work identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.CHAPTER_GLOBAL_AUDIO_WORK_MODE:
        from finish import chapter_global_audio_work as A
        need(set(params)=={'output_id'},'exact canonical chapter audio work identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.CHAPTER_SCENE_COMPLETION_MODE:
        from studio import chapter_scene_completion as CSCO
        need(set(params)=={'output_id'},'exact chapter scene record identity required')
        return CSCO.WORKER,'planning',[CSCO.declaration(params['output_id'])]
    if mode==RUN.CHAPTER_GLOBAL_STATE_MODE:
        from world import chapter_global_state_admission as A
        need(set(params)=={'output_id'},'exact global canonical chapter state artifact identity')
        return A.WORKER,'world',[A.declaration(params['output_id'])]
    if mode==RUN.CHAPTER_GLOBAL_SOURCE_MODE:
        from studio import chapter_global_source_scope as A
        need(set(params)=={'output_id'},'exact global canonical chapter source identity')
        return A.WORKER,'director',[A.declaration(params['output_id'])]
    if mode==RUN.GLOBAL_STATE_ADMISSION_MODE:
        from world import scene_global_state_admission as A
        need(set(params)=={'output_id'},'exact global approved source state identity')
        return A.WORKER,'world',[A.declaration(params['output_id'])]
    if mode in RUN.CHAPTER_NARRATOR_MODES:
        from narration import chapter_scene_narration_record as N
        need(set(params)=={'output_id'},'exact chapter narrator timing identity')
        return N.WORKER,'sound',[N.declaration(mode,params['output_id'])]
    if mode in RUN.GLOBAL_NARRATOR_MODES+RUN.GLOBAL_AUDIO_MIX_MODES+(RUN.GLOBAL_AUDIO_ADMISSION_MODE,):
        from narration import global_narrator_production as N
        from finish import scene_global_audio_production as A,scene_global_audio_mix as M
        need(set(params)=={'output_id'},'exact global approved source/audio identity')
        if mode in N.MODES:return N.WORKER,'sound',[N.declaration(mode,params['output_id'])]
        if mode in M.MODES:return M.WORKER,'sound',[M.declaration(mode,params['output_id'])]
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode in RUN.GLOBAL_VISUAL_MODES:
        from film import scene_global_visual_master as G,scene_global_visual_review as Q
        need(set(params)=={'output_id','fps'},'exact global visual source per-rate identity')
        return (Q.WORKER if mode==Q.MODE else G.WORKER),'final',[Q.declaration(params['output_id'],params['fps']) if mode==Q.MODE else G.declaration(mode,params['output_id'],params['fps'])]
    if mode in RUN.GLOBAL_FINAL_PLAYBACK_MODES:
        from film import scene_global_final_review as A
        need(set(params)==({'output_id','fps'} if mode==A.REVIEW else {'output_id'}),'exact final whole-source mixed playback identity')
        return A.WORKER,'final',[A.declaration(mode,params['output_id'],params.get('fps'))]
    if mode in RUN.GLOBAL_MUX_MODES:
        from film import scene_global_mux as A
        need(set(params)=={'output_id','fps'} and type(params['fps']) is int and params['fps'] in (24,48,60),'exact source-global AV mux identity and rate')
        return A.WORKER,'final',[A.declaration(mode,params['output_id'],params['fps'])]
    if mode==RUN.SCENE_GLOBAL_VISUAL_ADMISSION_MODE:
        from film import scene_global_visual_admission as A
        need(set(params)=={'output_id'},'exact whole-source visual admission identity')
        return A.WORKER,'final',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE:
        from finish import scene_global_audio_assembly as A
        need(set(params)=={'output_id'},'exact diagnostic global audio assembly identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_LOCAL_EFFECTS_MASTER_MODE:
        from finish import scene_local_effects_master as A
        need(set(params)=={'output_id'},'exact approved local effects master identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_LOCAL_AUDIO_INTENT_MODE:
        from finish import scene_local_audio_intent as A
        need(set(params)=={'output_id'},'exact approved-source local audio scope identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_RUNTIME_SOUND_MODE:
        from finish import scene_runtime_sound as A
        need(set(params)=={'output_id'},'exact runtime sound work identity')
        return A.WORKER,'sound',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_DEPARTMENT_JOIN_MODE:
        from studio import scene_department_join as A
        need(set(params)=={'output_id'},'exact local department join identity')
        return A.WORKER,'planning',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_RUNTIME_CALIBRATION_MODE:
        from motion import scene_runtime_physical_intake as A
        need(set(params)=={'output_id'},'exact local physical calibration candidate identity')
        return A.WORKER,'animation',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_RUNTIME_PHYSICAL_MODE:
        from motion import scene_runtime_physical_work as A
        need(set(params)=={'output_id'},'exact local runtime physical work identity')
        return A.WORKER,'animation',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_RUNTIME_MOTION_MODE:
        from motion import scene_runtime_motion as A
        need(set(params)=={'output_id'},'exact local runtime motion candidate identity')
        return A.WORKER,'animation',[A.declaration(params['output_id'])]
    if mode in RUN.SCENE_RUNTIME_MODES:
        from motion import scene_runtime as A
        need(set(params)=={'output_id'},'exact local runtime plan/stage identity')
        return A.WORKER,'planning',[A.declaration(mode,params['output_id'])]
    if mode in RUN.SCENE_LOCAL_METRIC_MODES:
        from motion import scene_local_metric as A
        need(set(params)=={'output_id'},'exact scene-local metric review/return identity')
        return A.WORKER,'layout',[A.declaration(mode,params['output_id'])]
    if mode in RUN.PERFORMANCE_REFERENCE_MODES:
        from assets import performance_reference_assets as A
        need(set(params)==({"output_id"} if mode in (A.REQUEST,A.JOBS) else {"output_id","job"}),"exact supplemental performance reference output identity")
        return A.WORKER,"character-design",[A.declaration(mode,params["output_id"],params.get("job"))]
    if mode==RUN.SCENE_PERFORMANCE_WORK_MODE:
        from assets import scene_performance_work as A
        need(set(params)=={"output_id"},"exact scene performance work identity")
        return A.WORKER,"character-design",[A.declaration(params["output_id"])]
    if mode==RUN.SCENE_METRIC_WORK_MODE:
        from plan import scene_metric_work as A
        need(set(params)=={'output_id'},'exact scene-local metric work identity')
        return A.WORKER,'planning',[A.declaration(params['output_id'])]
    if mode==RUN.TYPED_SCENE_INTRINSIC_MODE:
        from plan import scene_intrinsic_binding as A
        need(set(params)=={'output_id'},'exact combined source intrinsic binding identity')
        return A.WORKER,'planning',[A.declaration(params['output_id'])]
    if mode in RUN.TYPED_SCENE_PROP_MODES:
        from world import scene_prop_intrinsic as A
        need(set(params)=={'output_id'},'exact source intrinsic prop review identity')
        return A.WORKER,'layout',[A.declaration(mode,params['output_id'])]
    if mode==RUN.SCENE_DESIGN_INTENT_MODE:
        from assets import scene_design_intent_worker as A
        need(set(params)=={'output_id'},'exact source-first original design intent identity');return A.WORKER,'character-design',[A.declaration(params['output_id'])]
    if mode in RUN.CHAPTER_RUNTIME_MODES+RUN.CHAPTER_ORDINARY_MODES:
        from motion import chapter_scene_runtime as R
        from studio import chapter_scene_ordinary as O
        A=R if mode in R.MODES else O;need(set(params)=={'output_id'},'exact chapter source-local runtime/ordinary identity')
        return A.WORKER,'planning' if mode in R.MODES or mode==O.PLAN else 'layout',[A.declaration(mode,params['output_id'])]
    if mode in RUN.CHAPTER_LOCAL_METRIC_MODES:
        from motion import chapter_scene_local_metric as A
        need(set(params)=={'output_id'},'exact chapter local metric review/return identity')
        return A.WORKER,'layout',[A.declaration(mode,params['output_id'])]
    if mode==RUN.CHAPTER_INTRINSIC_METRIC_MODE:
        from plan import chapter_scene_intrinsic_metric_work as A
        need(set(params)=={'output_id'},'exact chapter intrinsic metric work identity')
        return A.WORKER,'planning',[A.declaration(params['output_id'])]
    if mode in RUN.CHAPTER_ENV_INTRINSIC_MODES:
        from world import chapter_environment_intrinsic as A
        need(set(params)=={'output_id'},'exact chapter environment documentary identity')
        return A.WORKER,'background',[A.declaration(mode,params['output_id'])]
    if mode in RUN.CHAPTER_PROP_INTRINSIC_MODES:
        from world import chapter_scene_prop_intrinsic as A
        need(set(params)=={'output_id'},'exact chapter prop intrinsic identity')
        return A.WORKER,'layout',[A.declaration(mode,params['output_id'])]
    if mode in RUN.CHAPTER_ACTOR_INTRINSIC_MODES:
        from assets import chapter_scene_actor_intrinsic as A
        need(set(params)=={'output_id'},'exact chapter actor intrinsic output identity')
        return A.WORKER,'character-design',[A.declaration(mode,params['output_id'])]
    if mode in RUN.CHAPTER_DESIGN_MODES:
        from assets import chapter_scene_design_dispatch as A
        need(set(params)=={'output_id'},'exact chapter design stage identity')
        return A.WORKER,'character-design',[A.declaration(mode,params['output_id'])]
    if mode==RUN.SOURCE_WEATHER_WORK_MODE:
        from world import source_weather_work as A
        need(set(params)=={'output_id'},'exact source weather work identity')
        return A.WORKER,'effects',[A.declaration(params['output_id'])]
    if mode==RUN.CHAPTER_ENVIRONMENT_MODE:
        from world import chapter_environment_scope as A
        need(set(params)=={'output_id'},'exact chapter environment work identity')
        return A.WORKER,'background',[A.declaration(params['output_id'])]
    if mode==RUN.CHAPTER_LOCAL_SCOPE_MODE:
        from plan import chapter_scene_metric_scope as A
        need(set(params)=={'output_id'},'exact chapter local scope identity')
        return A.WORKER,'planning',[A.declaration(params['output_id'])]
    if mode in RUN.CHAPTER_SCENE_ASSET_MODES:
        from series import chapter_scene_asset_source as A
        need(set(params)=={'output_id'},'exact canonical chapter scene source/work identity')
        return A.WORKER,'character-design',[A.declaration(mode,params['output_id'])]
    if mode in RUN.TYPED_SCENE_SOURCE_MODES:
        from series import scene_asset_source as A
        need(set(params)=={'output_id'},'exact original source scene design identity')
        return A.WORKER,'planning',[A.declaration(mode,params['output_id'])]
    if mode==RUN.TYPED_STORY_ASSET_MODE:
        from plan import story_scene_asset_binding as A
        need(set(params)=={'output_id'},'exact typed global scene asset identity')
        return A.WORKER,'planning',[A.declaration(params['output_id'])]
    if mode==RUN.SCENE_LOCAL_NARRATION_MODE:
        from narration import scene_local_timing as T
        need(set(params)=={'output_id'},'exact private local narrator timing identity')
        return T.WORKER,'sound',[T.declaration(params['output_id'])]
    if mode==RUN.SCENE_NARRATION_REVIEW_MODE:
        from narration import scene_narration_review as T
        need(set(params)=={'output_id'},'exact private global narrator review identity')
        return T.WORKER,'sound',[T.declaration(params['output_id'])]
    if mode==RUN.SCENE_NARRATION_PRE_NATIVE_MODE:
        from narration import scene_narration_pre_native as T
        need(set(params)=={'output_id'},'exact pre-native source narrator identity')
        return T.WORKER,'sound',[T.declaration(params['output_id'])]
    if mode==RUN.SCENE_NARRATION_MODE:
        from narration import scene_narration_record as T
        need(set(params)=={'output_id'},'exact narration review requirements identity')
        return T.WORKER,'sound',[T.declaration(params['output_id'])]
    if mode==RUN.TYPED_STORY_SOUND_MODE:
        from finish import source_scene_sound_record as T
        need(set(params)=={'output_id'},'exact source scene sound work identity')
        return T.WORKER,'sound',[T.declaration(params['output_id'])]
    if mode==RUN.TYPED_STORY_NATIVE_MODE:
        from plan import story_scene_native_candidate as T
        need(set(params)=={'output_id'},'exact native local scene candidate identity')
        return T.WORKER,'motion',[T.declaration(params['output_id'])]
    if mode in (RUN.TYPED_STORY_JOBS_MODE,RUN.TYPED_STORY_JOIN_MODE,RUN.FINITE_FRACTURE_MODE):
        from plan import story_scene_jobs_record as SJ,story_scene_join_record as SCENES_JOIN
        from world import finite_fracture as FF
        u={RUN.TYPED_STORY_JOBS_MODE:SJ,RUN.TYPED_STORY_JOIN_MODE:SCENES_JOIN,RUN.FINITE_FRACTURE_MODE:FF}[mode]
        need(set(params)=={'output_id'},'exact source-bound diagnostic identity')
        return u.WORKER,'world' if mode==RUN.FINITE_FRACTURE_MODE else 'planning',[u.declaration(params['output_id'])]
    if mode==getattr(RUN,'TYPED_STORY_SCENE_MODE','typed-story-scene-assembly'):
        from plan import story_scene_record as SR
        need(set(params)=={'output_id'},'exact typed-story scene assembly output')
        return SR.WORKER,'planning',[SR.declaration(params['output_id'])]
    if mode in RUN.PROP_ACTOR_SEMANTICS_MODES:
        from render import ordinary_prop_actor_semantics as AS
        need(set(params)==({'output_id','clock'} if mode==AS.FRAME else {'output_id'}),'exact prop actor semantic native scope')
        return RUN.PROP_ACTOR_SEMANTICS_WORKER,'visual-qc',[AS.declaration(mode,params['output_id'],params.get('clock'))]
    if mode==RUN.ACTOR_PERCEPTION_MODE:
        from world import actor_perception as AP
        need(set(params)=={'output_id'},'exact actor-relative source perception output')
        return RUN.ACTOR_PERCEPTION_WORKER,'world',[AP.declaration(params['output_id'])]
    if mode in RUN.PROP_SCENE_MEDIA_MODES:
        from render import ordinary_prop_scene_media as PM
        need(set(params)=={'output_id','draws','shot','fps','frame','logical'},'exact distinct prop scene materialization output scope')
        r=params['fps'];n=params['frame'];d=params['draws'];need(type(r) is int and r in (24,48,60) and type(n) is int and n>=0 and RUN.design_draws(d),'invalid exact native mask scope')
        i=n*(240//r);oid=params['output_id'];o=dict(id=oid,kind=mode,path=oid+'/'+mode+'-'+d['item']+('.json' if mode==PM.JOB else '.png'),draws=d,shot=params['shot'],frames=[i,i+1],fps=r,frame=n,logical=params['logical'])
        return RUN.PROP_SCENE_MEDIA_WORKER,'visual-qc',[o]
    if mode==RUN.WORLD_GEOMETRY_ROLE_MODE:
        from world import geometry_roles as WG
        need(set(params)=={'output_id'},'exact world geometry role diagnostic output')
        return RUN.WORLD_GEOMETRY_ROLE_WORKER,'world',[WG.declaration(params['output_id'])]
    if mode in RUN.ENV_REUSE_MODES:
        from assets import environment_reuse_catalog as ER
        need(set(params)=={'output_id'},'exact recurring environment reference identity')
        return RUN.ENV_REUSE_WORKER,'layout',[ER.declaration(mode,params['output_id'])]
    if mode==RUN.FINITE_OCCLUSION_MODE:
        from world import finite_occlusion as FO
        need(set(params)=={'output_id'},'exact finite visibility diagnostic output identity')
        return RUN.FINITE_OCCLUSION_WORKER,'world',[FO.declaration(params['output_id'])]
    if mode in RUN.PROP_VISUAL_STORY_MODES:
        from render import ordinary_prop_visual_story_review as VS
        need(set(params)=={'output_id'},'exact independent visual story output')
        return RUN.PROP_VISUAL_STORY_WORKER,'visual-qc',[VS.declaration(mode,params['output_id'])]
    if mode in RUN.PROP_SCENE_MODES:
        from render import ordinary_prop_scene_bridge as SB
        need(set(params)==({'output_id'} if mode==SB.RENDERED else {'output_id','clock'}),'exact private whole prop scene output')
        return RUN.PROP_SCENE_WORKER,'visual-qc',[SB.declaration(mode,params['output_id'],params.get('clock'))]
    if mode==RUN.PROP_VISUAL_MODE:
        from film import ordinary_prop_visual_video as PV
        need(set(params)=={'output_id','fps'},'exact private prop visual output')
        return RUN.PROP_VISUAL_WORKER,'render',[PV.declaration(dict(id=params['output_id'],kind=mode,path=f"prop-visual-{params['fps']}.mov",fps=params['fps']))]
    if mode==RUN.SOURCE_REACTION_MODE:
        from world import source_reaction_scope as SR
        need(set(params)=={'output_id'},'exact source/native reaction output identity')
        return SR.WORKER,'world',[SR.declaration(params['output_id'])]
    if mode in RUN.SOURCE_PERFORMANCE_MODES:
        from motion import source_performance as SF
        need(set(params)=={'output_id'},'exact source performance output identity')
        return RUN.SOURCE_PERFORMANCE_WORKER,'planning' if mode==SF.KIND else 'motion',[SF.declaration(mode,params['output_id'])]
    if mode==RUN.NATIVE_OBLIGATION_MODE:
        from studio import native_obligation_intent as NOI
        need(set(params) in ({'output_id'},{'output_id','scoped'}) and type(params.get('scoped',False)) is bool,'exact native obligation intent output ID')
        return RUN.NATIVE_OBLIGATION_WORKER,'quality',[NOI.declaration(params['output_id'],scoped=params.get('scoped',False))]
    if mode==RUN.NATIVE_PROP_FORCE_MODE:
        from world import native_prop_contact_force as NF
        need(set(params)=={'output_id'},'exact private native prop force output ID')
        return RUN.NATIVE_PROP_FORCE_WORKER,'world',[NF.declaration(params['output_id'])]
    if mode in RUN.ORDINARY_PROP_AMODAL_MODES:
        from render import ordinary_prop_amodal as PA
        need(set(params)==({'output_id'} if mode==PA.ALL else {'output_id','clock','logical'}),'exact private prop amodal stage declaration')
        return RUN.ORDINARY_PROP_AMODAL_WORKER,'visual-qc',[PA.declaration(mode,params['output_id'],params.get('clock'),params.get('logical'))]
    if mode in RUN.ORDINARY_PROP_PROOF_MODES+RUN.ORDINARY_PROP_RUNTIME_MODES:
        from render import ordinary_prop_proof as PP,ordinary_prop_runtime as RT
        need(set(params)=={"output_id"},"exact prop runtime/scene/readback output ID")
        return (RUN.ORDINARY_PROP_RUNTIME_WORKER if mode in RUN.ORDINARY_PROP_RUNTIME_MODES else RUN.ORDINARY_PROP_PROOF_WORKER),"render" if mode!=PP.PROOF else "visual-qc",[RT.backend_declaration(params["output_id"]) if mode==RT.KIND else PP.declaration(mode,params["output_id"])]
    if mode==RUN.ORDINARY_PROP_RASTER_MODE:
        from render import prop_raster_requests as PR
        need(set(params)=={"output_id","fps","shot","i","logical"},"exact native whole-prop raster request")
        return RUN.ORDINARY_PROP_RASTER_WORKER,"compositing",[PR.output(PR.ORDINARY_RAW,params["output_id"],dict(rate=str(params["fps"]),shot=params["shot"],i=params["i"]),params["logical"])]
    if mode==RUN.ORDINARY_PROP_LEDGER_MODE:
        from render import ordinary_prop_ledger as OPL
        need(set(params)=={"output_id"},"exact whole-prop ordered ledger ID")
        return RUN.ORDINARY_PROP_LEDGER_WORKER,"compositing",[OPL.declaration(params["output_id"])]
    if mode==RUN.PROP_RASTER_REQUEST_MODE:
        from render import prop_raster_requests as PR
        need(set(params)=={"output_id"},"exact prop raster request set ID required");return RUN.PROP_RASTER_REQUEST_WORKER,"render",[PR.declaration(params["output_id"])]
    if mode==RUN.PROP_LAYER_MODE:
        from render import prop_layer_scope as PLS
        need(set(params)=={'output_id'},'exact prop layer scope ID required');return RUN.PROP_LAYER_WORKER,'render',[PLS.declaration(params['output_id'])]
    if mode==RUN.PROP_RENDER_MODE:
        from render import prop_render_work as PRW
        need(set(params)=={'output_id'},'exact prop render work ID required');return RUN.PROP_RENDER_WORKER,'render',[PRW.declaration(params['output_id'])]
    if mode=='precipitation-contact-budget':
        need(set(params)=={'output_id','terminal_i'} and type(params['terminal_i']) is int and params['terminal_i']>0,'exact full native collector contact scope required')
        return 'world/precipitation_contact.py','world',[dict(id=params['output_id'],kind=mode,path='precipitation-contact-budget.json',frames=[0,params['terminal_i']])]
    if mode=='source-ambient-response':
        need(set(params)=={'output_id','terminal_i'} and type(params['terminal_i']) is int and params['terminal_i']>0,'exact full native ambient scope required')
        return 'world/source_ambient_response.py','world',[dict(id=params['output_id'],kind=mode,path='source-ambient-response.json',frames=[0,params['terminal_i']])]
    if mode=='prop-continuity-production':
        from studio import role_output as RO
        need((set(params)=={'output_id','terminal_i'} or set(params)=={'output_id','terminal_i','scoped'} and params['scoped'] is True) and type(params['terminal_i']) is int and params['terminal_i']>0,'exact full native prop proof scope required')
        i=params['output_id'];name='prop-continuity-production.json'
        return 'world/prop_production.py','world',[dict(id=i,kind=mode,path=RO.scoped(i,name) if params.get('scoped') else name,frames=[0,params['terminal_i']])]

    if mode in RUN.NATIVE_ENV_INTENT_MODES:
        from world import native_environment_intent as NEI
        need(set(params)==({'output_id'} if mode==NEI.REQUEST else {'output_id','partition'}),'exact typed environment intent declaration')
        return RUN.NATIVE_ENV_INTENT_WORKER,'background',[NEI.declaration(mode,params['output_id'],params.get('partition'))]
    if mode in RUN.APPROVED_NATIVE_MODES:
        from motion import approved_native as AN
        need(set(params)=={'output_id'},'exact approved native geometry role')
        return RUN.APPROVED_NATIVE_WORKER,{'approved-native-stage':'layout','approved-native-motion':'motion','approved-native-camera':'camera'}[mode],[AN.declaration(mode,params['output_id'])]
    if mode==RUN.GROUND_JUMP_DIAG_MODE:
        from motion import grounded_jump_force_diagnostics as GD
        need(set(params)=={'output_id'},'exact native force failure localization role')
        return RUN.GROUND_JUMP_DIAG_WORKER,'motion',[GD.declaration(params['output_id'])]
    if mode in RUN.GROUND_TURN_FORCE_MODES:
        from motion import grounded_turn_force_authority as GTRF
        need(set(params)=={'output_id'},'exact source turn force metadata output')
        return RUN.GROUND_TURN_FORCE_WORKER,'motion',[GTRF.declaration(mode,params['output_id'])]
    if mode in RUN.GROUND_JUMP_FORCE_MODES:
        from motion import grounded_jump_force as GJF
        need(set(params)=={'output_id'},'exact native jump force record role')
        return RUN.GROUND_JUMP_FORCE_WORKER,'motion',[GJF.declaration(mode,params['output_id'])]
    if mode in RUN.GROUND_JUMP_AUTH_MODES:
        from motion import grounded_jump_authority as GJA
        need(set(params)=={'output_id'},'exact grounded jump source calibration role')
        return RUN.GROUND_JUMP_AUTH_WORKER,'layout',[GJA.declaration(mode,params['output_id'])]
    if mode==RUN.SUPPLIED_FRAME_PROOF:
        from world import supplied_background_frame_proof as SFP
        need(set(params)=={'output_id'},'exact supplied source/frame proof output')
        return SFP.WORKER,'visual-qc',[SFP.declaration(params['output_id'])]
    if mode==RUN.SUPPLIED_PROJECTION_PLATE:
        from world import supplied_background_projection as SBP
        need(set(params)=={'output_id','job','use'},'exact projected target plate use')
        return SBP.WORKER,'background',[SBP.plate_declaration(params['output_id'],params['job'],params['use'])]
    if mode in (RUN.SUPPLIED_PROJECTION_REQUEST,)+RUN.SUPPLIED_PROJECTION_MEDIA:
        from world import supplied_background_projection as SBP
        need(set(params)==({'output_id','job','use'} if mode==SBP.REQUEST else {'output_id'}),'exact supplied projection target job/use')
        return SBP.WORKER,'background',[SBP.declaration(mode,params['output_id'],params.get('job'),params.get('use'))]
    if mode==RUN.SUPPLIED_BACKGROUND_PLATE_MODE:
        from world import supplied_background_adoption as SBA
        need(set(params)=={'output_id','job','use'},'exact supplied source plate use')
        return SBA.WORKER,'background',[SBA.plate_declaration(params['output_id'],params['job'],params['use'])]
    if mode in RUN.SUPPLIED_BACKGROUND_MEDIA_MODES:
        from world import supplied_background_adoption as SBA
        need(set(params)=={'output_id'},'exact supplied source observation/adoption output')
        return SBA.WORKER,'background',[SBA.declaration(mode,params['output_id'])]
    if mode==RUN.SUPPLIED_BACKGROUND_REQUEST_MODE:
        from world import supplied_background_adoption as SBA
        need(set(params)=={'output_id','job'},'exact supplied background job request')
        return SBA.WORKER,'background',[SBA.declaration(mode,params['output_id'],params['job'])]
    if mode==RUN.NATIVE_LIGHT_MODE:
        from render import native_light_authoring as NL
        need(set(params)=={'output_id'},'exact current light authoring request output')
        return NL.WORKER,'lighting',[NL.declaration(params['output_id'])]
    if mode==RUN.GENERATED_METRIC_MODE:
        from motion import layout_input_claims as IC
        need(set(params)=={'output_id'},'exact generated source calibration claim output')
        return IC.WORKER,'layout',[IC.declaration(params['output_id'])]
    if mode in RUN.METRIC_SOURCE_MODES:
        from motion import layout_requirements_record as MR
        need(set(params)=={"output_id"},"exact source metric role")
        return RUN.METRIC_SOURCE_WORKER,"layout",[MR.declaration(mode,params["output_id"])]
    if mode in RUN.APPROVED_LAYOUT_MODES:
        from motion import layout_approved as AAG
        need(set(params)=={'output_id'},'exact approved adaptive geometry role')
        return RUN.APPROVED_LAYOUT_WORKER,'layout',[AAG.declaration(mode,params['output_id'])]
    if mode in RUN.NATIVE_LAYOUT_AUTHOR_MODES:
        from world import native_layout_authoring as NLA
        need(set(params)=={'output_id'},'exact native layout authoring request')
        return RUN.NATIVE_LAYOUT_AUTHOR_WORKER,'background',[NLA.declaration(mode,params['output_id'])]
    if mode in RUN.PRECIP_MODES:
        from world import precipitation_coordinator as PP
        need(set(params)=={'output_id'} or set(params)=={'output_id','scoped'} and params['scoped'] is True,'exact diagnostic precipitation output declaration')
        return RUN.PRECIP_WORKER,'world',[PP.declaration(mode,params['output_id'],params.get('scoped',False))]
    if mode==RUN.FIXED_BACKEND_MODE:
        from render import backend_qualification as BQ
        from studio import role_output as RO
        need(set(params)=={'output_id'} or set(params)=={'output_id','scoped'} and params['scoped'] is True,'exact fixed isolated backend output')
        o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],BQ.OUT) if params.get('scoped') else BQ.OUT);BQ.declaration(o);return RUN.FIXED_BACKEND_WORKER,'render',[o]
    if mode==RUN.SOURCE_SHADOW_MODE:
        from render import source_shadow_proof as S
        need(set(params)=={"output_id","fps","shot","i"},"exact independent full-shadow scope")
        j=params["output_id"];o=dict(id=j,kind=mode,path=f"source-shadow/{j}.json",fps=params["fps"],shot=params["shot"],frames=[params["i"],params["i"]],logical="all")
        S.declaration(o);return S.WORKER,"visual-qc",[o]
    if mode==RUN.OPTICAL_REFERENCE_REQUEST_MODE:
        from render import optical_calibrated_reference_request as RR
        need(set(params)=={'output_id','fps','shot','i','logical'},'exact native scoped calibrated reference request')
        return RR.WORKER,'quality',[RR.declaration(params['output_id'],params['fps'],params['shot'],params['i'],params['logical'])]
    if mode==RUN.OPTICAL_VIEW_REQUEST_MODE:
        from render import optical_calibrated_view_request as VR
        need(set(params)=={'output_id','fps','shot','i','logical','view'},'exact native scoped calibrated view request')
        return VR.WORKER,'quality',[VR.declaration(params['output_id'],params['fps'],params['shot'],params['i'],params['logical'],params['view'])]
    if mode==RUN.OPTICAL_CAMERA_REQUEST_MODE:
        from render import optical_calibrated_camera_request as CR
        need(set(params)=={'output_id','fps','shot','i','logical','view'},'exact native scoped calibrated camera request')
        return CR.WORKER,'quality',[CR.declaration(params['output_id'],params['fps'],params['shot'],params['i'],params['logical'],params['view'])]
    if mode==RUN.OPTICAL_FRAME_REQUEST_MODE:
        from render import optical_frame_attestation_request as FR
        need(set(params)=={'output_id','fps','shot','i'},'exact native scoped frame attestation request')
        return FR.WORKER,'quality',[FR.declaration(params['output_id'],params['fps'],params['shot'],params['i'])]
    if mode==RUN.OPTICAL_METRIC_REQUEST_MODE:
        from render import optical_metric_request as OMR
        need(set(params)=={'output_id','fps','shot','i','logical'},'exact scoped independent native metric request')
        return OMR.WORKER,'visual-qc',[OMR.declaration(params['output_id'],params['fps'],params['shot'],params['i'],params['logical'])]
    if mode==RUN.SHADOW_REQUEST_MODE:
        from render import source_shadow_request as SSR
        need(set(params)=={'output_id','fps','shot','i'},'exact native shadow visibility request')
        return SSR.WORKER,'visual-qc',[SSR.declaration(params['output_id'],params['fps'],params['shot'],params['i'])]
    if mode==RUN.OPTICAL_LIGHT_REQUEST_MODE:
        from render import optical_light_request as OLR
        need(set(params)=={'output_id','fps','shot','i'},'exact scoped independent physical measurement request')
        return OLR.WORKER,'visual-qc',[OLR.declaration(params['output_id'],params['fps'],params['shot'],params['i'])]
    if mode==RUN.OPTICAL_LIGHT_MODE:
        from render import optical_physical_light as L
        need(set(params)=={"output_id","fps","shot","i"},"exact physical light declaration")
        j=params["output_id"];o=dict(id=j,kind=mode,path=f"optical-light/{j}.json",fps=params["fps"],shot=params["shot"],frames=[params["i"],params["i"]],logical="all")
        L.declaration(o);return L.WORKER,"visual-qc",[o]
    if mode in RUN.OPTICAL_CALIBRATION_MODES:
        from render import optical_calibrated_acquisition as C
        need(set(params)==({'output_id','fps','shot','i','logical','view'} if mode in (C.JOB,C.VIEW) else {'output_id','fps','shot','i','logical'}),'exact calibrated source scope')
        id=params['output_id'];o=dict(id=id,kind=mode,path=f'optical-calibration/{id}'+('.png' if mode==C.VIEW else '.json'),fps=params['fps'],shot=params['shot'],frames=[params['i'],params['i']],logical=params['logical'])
        if mode in (C.JOB,C.VIEW):o['view']=params['view']
        C.declaration(mode,o);return C.WORKER,'visual-qc',[o]

    if mode in RUN.NATIVE_BG_MODES:
        from world import native_background_coverage as NB
        need(set(params)=={'output_id'},'exact native background coverage request')
        return RUN.NATIVE_BG_WORKER,'background' if mode==NB.PLAN else 'visual-qc',[NB.declaration(mode,params['output_id'])]
    if mode==RUN.ENV_PACKAGE_MODE:
        from render import native_environment_package as EP
        need(set(params)=={'output_id'},'exact native environment package request')
        return RUN.ENV_PACKAGE_WORKER,'background',[EP.declaration(params['output_id'])]
    if mode in RUN.OPTICAL_METRIC_MODES:
        from render import optical_metric_worker as M
        need(set(params)==({'output_id'} if mode==M.ER.KIND else {'output_id','fps','shot','i','logical'}),'exact optical metric declaration params')
        id=params['output_id'];o=dict(id=id,kind=mode,path=f'optical-metric/{id}'+('.png' if mode==M.EV.RAW_KIND else '.json'))
        if mode!=M.ER.KIND:o.update(fps=params['fps'],shot=params['shot'],frames=[params['i'],params['i']],logical=params['logical'])
        M.declaration(mode,o)
        return M.WORKER,'background' if mode in (M.ER.KIND,M.EV.RAW_KIND) else 'visual-qc',[o]

    if mode in RUN.OPTICAL_PARTS_MODES:
        from render import optical_parts as OPART
        if mode in (OPART.PLATE,OPART.VIDEO):
            from render import optical_auxiliary as AUX
            need(set(params)==({'output_id','fps'} if mode==OPART.VIDEO else {'output_id','fps','shot','i','frame'}),'exact optical auxiliary scope')
            r=params['fps'];o=dict(id=params['output_id'],kind=mode,fps=r,path=f'optical-visual-{r}.mov' if mode==OPART.VIDEO else f'optical-empty-{r}-{params["frame"]}.png')
            if mode==OPART.PLATE:o.update(shot=params['shot'],frames=[params['i'],params['i']],frame=params['frame'])
            AUX.declaration(mode,o)
        elif mode==OPART.MASK:
            need(set(params)=={'output_id','fps','shot','i','draws'},'exact optical observed mask scope');o=dict(id=params['output_id'],kind=mode,path=f'optical-observer-masks/{params["output_id"]}-{params["fps"]}-{params["i"]}.png',shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps'],draws=params['draws']);OPART.mask_decl(o)
        else:
            need(set(params)=={'output_id'},'exact optical part observation output');o=dict(id=params['output_id'],kind=mode,path=OPART.PATH);OPART.declaration(o)
        return RUN.OPTICAL_PARTS_WORKER,'quality',[o]
    if mode==RUN.SEMANTIC_REVIEW_MODE:
        from film import semantic_jobs_record as SJR
        need(set(params)=={'output_id','fps'},'exact semantic review roster request')
        return RUN.SEMANTIC_REVIEW_WORKER,'visual-qc',[SJR.declaration(params['output_id'],params['fps'])]
    if mode in RUN.ENV_ART_JOBS_MODES+RUN.ENV_ART_RETURN_MODES:
        from world import environment_art_jobs as EJ,environment_art_returns as ER
        if mode in RUN.ENV_ART_JOBS_MODES:
            need(set(params)=={'output_id'},'exact environment metadata request')
            return RUN.ENV_ART_JOBS_WORKER,'background',[EJ.declaration(mode,params['output_id'])]
        if mode==ER.CATALOG:
            need(set(params)=={'output_id'},'exact environment catalog request')
            return RUN.ENV_ART_RETURN_WORKER,'background',[ER.catalog_declaration(params['output_id'])]
        need(set(params)==({'output_id','job'} if mode==ER.OBS else {'output_id','job','use'}),'exact environment artifact request')
        return RUN.ENV_ART_RETURN_WORKER,'background',[ER.declaration(mode,params['output_id'],params['job'],params.get('use'))]
    if mode in RUN.OPTICAL_MASTER_MODES:
        from film import optical_master as OM
        need(set(params)=={'output_id','fps'},'exact optical master output rate');r=params['fps'];o=dict(id=params['output_id'],kind=OM.INTENT if mode==OM.INTENT else 'film',path=f'optical-master-intents/{r}/intent.json' if mode==OM.INTENT else f'optical-masters/{r}/master.mov',fps=r);OM.declaration(mode,o);return RUN.OPTICAL_MASTER_WORKER,'finishing',[o]
    if mode in RUN.OPTICAL_REVIEW_MODES:
        from render import optical_review as OR
        if mode==OR.REVIEW:
            need(set(params)=={'output_id'},'exact optical review output');o=dict(id=params['output_id'],kind=mode,path=OR.REVIEW_PATH)
        else:
            need(set(params)=={'output_id','fps'},'exact optical admission rate');o=dict(id=params['output_id'],kind=mode,path=f'optical-mux-admissions/{params["fps"]}/admission.json',fps=params['fps'])
        OR.declaration(mode,o);return RUN.OPTICAL_REVIEW_WORKER,'quality',[o]
    if mode in RUN.OPTICAL_PRODUCTION_MODES:
        from render import optical_production as OP
        if mode==OP.RAW:
            need(set(params)=={'output_id','shot','i','fps'},'exact native approved raw frame output');o=dict(id=params['output_id'],kind=mode,path=f'production-optical-source-frames/{params["output_id"]}-{params["fps"]}-{params["i"]}.png',shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps'])
        else:
            need(set(params)=={'output_id'},'exact production optical output');o=dict(id=params['output_id'],kind=mode,path=OP.SOURCE_PATH if mode==OP.SOURCE else OP.EXEC_PATH)
        OP.declaration(mode,o);return RUN.OPTICAL_PRODUCTION_WORKER,'render',[o]
    if mode==RUN.OPTICAL_QUALIFICATION_MODE:
        from render import optical_qualification as OQ
        need(set(params)=={'output_id'},'exact optical qualification output');o=dict(id=params['output_id'],kind=OQ.KIND,path=OQ.PATH);OQ.declaration(o);return RUN.OPTICAL_QUALIFICATION_WORKER,'render',[o]
    if mode=='optical-candidate':
        from render import optical_candidate as OC
        need(set(params)=={'output_id'},'exact optical candidate output ID');o=dict(id=params['output_id'],kind=OC.KIND,path=OC.PATH);OC.declaration(o)
        return RUN.OPTICAL_CANDIDATE_WORKER,'render',[o]
    if mode in RUN.ORDINARY_AUX_MODES:
        from render import ordinary_auxiliary as OA
        from studio import role_output as RO
        need(set(params)=={'output_id'},'exact ordinary auxiliary output')
        o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],'ordinary-auxiliary-recipe.json' if mode==OA.RECIPE else 'ordinary-auxiliary-paint.png'));OA.declaration(mode,o);return RUN.ORDINARY_AUX_WORKER,'compositing',[o]
    if mode==RUN.OPTICAL_MOUTH_MODE:
        from finish import optical_mouth as OM
        need(set(params)=={'output_id'},'exact whole optical mouth coverage output')
        o=dict(id=params['output_id'],kind=mode,path=mode+'.json');OM.declaration(o);return OM.WORKER,'quality',[o]
    if mode==RUN.OPTICAL_FACE_HAND_MODE:
        from finish import optical_face_hand as FH
        need(set(params)=={'output_id'},'exact whole optical face-hand coverage output')
        o=dict(id=params['output_id'],kind=mode,path=mode+'.json');FH.declaration(o);return FH.WORKER,'quality',[o]
    if mode in RUN.FACE_HAND_MODES:
        from finish import face_hand_proof as F,face_hand_coverage as FC
        from studio import role_output as RO
        if mode==F.KIND:
            need(set(params)=={'output_id','fps','shot','i'},'exact actual frame face-hand rate/shot/tick')
            o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],mode+'.json'),fps=params['fps'],shot=params['shot'],frames=[params['i'],params['i']+1]);F.declaration(o);return RUN.FACE_HAND_FRAME_WORKER,'visual-qc',[o]
        need(set(params)=={'output_id'},'exact complete face-hand coverage output')
        o=dict(id=params['output_id'],kind=mode,path=mode+'.json');FC.declaration(o);return RUN.FACE_HAND_COVER_WORKER,'visual-qc',[o]
    if mode in RUN.MOUTH_MODES:
        from finish import mouth_frame_proof as MP,mouth_coverage as MC,mouth_source_requirements as MS,mouth_calibration as CL
        from studio import role_output as RO
        if mode==MP.KIND:
            need(set(params)=={'output_id','fps','shot','i'},'exact mouth proof rate/shot/native tick')
            o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],mode+'.json'),fps=params['fps'],shot=params['shot'],frames=[params['i'],params['i']+1]);MP.declaration(o);return RUN.MOUTH_FRAME_WORKER,'visual-qc',[o]
        scoped=mode==MS.KIND and set(params)=={'output_id','scoped'} and params['scoped'] is True
        need(set(params)=={'output_id'} or scoped,'exact mouth source/calibration/coverage output')
        o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],mode+'.json') if mode==CL.KIND or scoped else mode+'.json')
        q={x.KIND:x for x in (MS,CL,MC)}[mode];q.declaration(o);return q.WORKER,('planning' if mode==MS.KIND else 'visual-qc'),[o]
    if mode in RUN.NATIVE_OBS_MODES:
        from render import native_render_acquisition as NRA
        from studio import role_output as RO
        need(set(params)=={'output_id','fps','shot','i'},'exact native rendered observation rate and tick')
        o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],mode+'.json'),fps=params['fps'],shot=params['shot'],frames=[params['i'],params['i']+1]);NRA.declaration(mode,o);return RUN.NATIVE_OBS_WORKER,'visual-qc',[o]
    if mode=='visual-video':
        from film import visual_video as VV
        from studio import role_output as RO
        need(set(params)=={'output_id','fps'} or set(params)=={'output_id','fps','scoped'} and params['scoped'] is True,'exact visual clip rate or explicit artifact scope')
        path=f"visual-{params['fps']}.mov";o=dict(id=params['output_id'],kind='video',path=RO.scoped(params['output_id'],path) if params.get('scoped') is True else path,fps=params['fps']);VV.declaration(o);return RUN.VISUAL_VIDEO_WORKER,'render',[o]
    if mode=='observed-render':
        from render import observed_render as OR
        from studio import role_output as RO
        need(set(params)=={'output_id'} or set(params)=={'output_id','scoped'} and params['scoped'] is True,'exact observed render output or explicit artifact scope')
        path='observed-render.json';o=dict(id=params['output_id'],kind='rendered',path=RO.scoped(params['output_id'],path) if params.get('scoped') is True else path);OR.declaration(o);return RUN.OBSERVED_RENDER_WORKER,'visual-qc',[o]
    if mode in RUN.PREVIEW_VISUAL_MODES:
        from motion import preview_visual as PV
        from studio import role_output as RO
        need(set(params)=={'output_id','fps','shot','frame'},'exact independent image-only preview frame and rate required')
        o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],PV.PATHS[mode]),fps=params['fps'],shot=params['shot'],frames=[params['frame'],params['frame']]);PV.declaration(mode,o);return RUN.PREVIEW_VISUAL_WORKER,'visual-qc',[o]
    if mode in RUN.OPTICAL_SUCCESSOR_MODES:
        from render import optical_successor as OSP
        if mode==OSP.REVIEW:
            need(set(params)=={'output_id','shot','i','fps'},'exact actual optical pixel review rate/tick required')
            o=dict(id=params['output_id'],kind=mode,path=f"{mode}/{params['output_id']}-{params['fps']}-{params['i']}.json",shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps']);OSP.review_declaration(o)
        else:
            need(set(params)=={'output_id'},'exact complete optical successor output identity');o=dict(id=params['output_id'],kind=mode,path='optical-successor-provider.json');OSP.declaration(o)
        return RUN.OPTICAL_SUCCESSOR_WORKER,'render' if mode==OSP.MODE else 'effects',[o]
    if mode==RUN.OPTICAL_RASTER_MODE:
        from render import native_optical_consumer as NCR
        need(set(params)=={'output_id','shot','i','fps'},'exact private optical raster rate/tick required')
        o=dict(id=params['output_id'],kind=NCR.KIND,path=f"native-optical-rasters/{params['output_id']}-{params['fps']}-{params['i']}.png",shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps'])
        NCR.declaration(o);return RUN.OPTICAL_RASTER_WORKER,'effects',[o]
    if mode in RUN.OPTICAL_PROOF_MODES:
        from render import native_optical_proof as NOP
        need(set(params)=={'output_id','shot','i','fps'},'exact optical proof rate/tick required')
        o=dict(id=params['output_id'],kind=mode,path=f"{mode}/{params['output_id']}-{params['fps']}-{params['i']}.json",shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps'])
        NOP.declaration(mode,o);return RUN.OPTICAL_PROOF_WORKER,'effects',[o]
    if mode==RUN.OPTICAL_RECIPE_MODE:
        from render import native_optical_recipe as NOR
        need(set(params)=={'output_id','shot','i','fps'},'exact optical recipe rate/native tick required')
        o=dict(id=params['output_id'],kind=NOR.KIND,path=f"native-optical-recipes/{params['output_id']}-{params['fps']}-{params['i']}.json",shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps'])
        NOR.declaration(o);return RUN.OPTICAL_RECIPE_WORKER,'effects',[o]
    if mode in RUN.PREVIEW_EXEC_MODES:
        from motion import preview_execution as PVX
        from studio import role_output as RO
        if mode==PVX.MODE:
            need(set(params)=={'output_id','fps'},'exact preview execution rate');o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],PVX.PATH),fps=params['fps'])
        else:
            need(set(params)=={'output_id','fps','shot','frame'},'exact preview readback rate/shot/delivered frame');o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],'preview-'+PVX.C.SUFFIX[mode]),fps=params['fps'],shot=params['shot'],frames=[params['frame'],params['frame']])
        PVX.declaration(mode,o);return RUN.PREVIEW_EXEC_WORKER,'layout',[o]
    if mode in RUN.PREVIEW_TECH_MODES:
        from motion import preview_technical as PVT
        from studio import role_output as RO
        need(set(params)=={'output_id','fps'},'exact preview technical rate role required')
        o=dict(id=params['output_id'],kind=mode,path=RO.scoped(params['output_id'],PVT.PATHS[mode]),fps=params['fps']);PVT.output_declaration(mode,o)
        return RUN.PREVIEW_TECH_WORKER,('layout' if mode==PVT.MODE else 'visual-qc'),[o]
    if mode in RUN.EFFECT_GEOMETRY_MODES:
        from finish import native_effect_geometry as NEG
        need(set(params)=={'output_id','shot','i','fps'},'exact effect geometry/style rate and native tick required')
        o=dict(id=params['output_id'],kind=mode,path=NEG.path_for(params['output_id'],str(params['fps']),params['i'],mode),shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps'])
        NEG.declaration(mode,o);return RUN.EFFECT_GEOMETRY_WORKER,'effects',[o]
    if mode==RUN.EFFECT_WORK_MODE:
        from finish import native_effect_work as NEW
        need(set(params)=={'output_id','shot','i','fps'},'exact native effect rate/tick required')
        o=dict(id=params['output_id'],kind=NEW.KIND,path=NEW.path_for(params['output_id'],str(params['fps']),params['i']),shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps'])
        NEW.declaration(o);return RUN.EFFECT_WORKER,'effects',[o]
    if mode==RUN.ACTOR_SHADOW_MODE:
        from render import actor_shadow as ASG
        need(set(params)=={'output_id','shot','i','fps'},'exact actor shadow rate and native tick required')
        o=dict(id=params['output_id'],kind=ASG.KIND,path=ASG.path_for(params['output_id'],str(params['fps']),params['i']),shot=params['shot'],frames=[params['i'],params['i']],fps=params['fps'])
        ASG.declaration(o);return RUN.ACTOR_SHADOW_WORKER,'lighting',[o]
    if mode in RUN.NATIVE_RENDER_EVIDENCE_MODES:
        from render import native_render_media_worker as NM
        need(set(params)=={'output_id','scope','logical'},'exact independent native frame/logical role')
        return RUN.NATIVE_RENDER_EVIDENCE_WORKER,'visual-qc',[NM.declaration(mode,params['output_id'],params['scope'],params['logical'])]
    if mode in RUN.CEL_OBSERVER_MODES:
        from finish import cel_independent_observer as IO
        need(set(params)==({'output_id','job'} if mode==IO.OBS else {'output_id'}),'exact independent colored observer declaration')
        return RUN.CEL_OBSERVER_WORKER,'drawing',[IO.declaration(mode,params['output_id'],params.get('job'))]
    if mode in RUN.CEL_DELIVERY_MODES:
        from finish import production_cel_delivery as CD
        need(set(params)==({'output_id'} if mode==CD.DELIVERY else {'output_id','job'}),'exact native cel return declaration')
        return RUN.CEL_DELIVERY_WORKER,'drawing',[CD.declaration(mode,params['output_id'],params.get('job'))]
    if mode in RUN.GENERATED_OBSERVATION_MODES:
        from assets import generated_design_observation as GO
        need(set(params)=={'output_id'},'exact generated observation mode output role required')
        return RUN.GENERATED_OBSERVATION_WORKER,'character-design',[GO.declaration(mode,params['output_id'])]
    if mode in RUN.HISTORICAL_OBSERVATION_MODES:
        from assets import historical_character_observation as HCO
        need(set(params)==({'output_id','job'} if mode==HCO.IND else {'output_id'}),'exact historical observation mode output role required')
        return RUN.HISTORICAL_OBSERVATION_WORKER,'character-design',[HCO.declaration(mode,params['output_id'],params.get('job'))]
    if mode==RUN.HISTORICAL_READOPT_MODE:
        from assets import historical_character_readoption as HCR
        need(set(params)=={'output_id'},'exact historical re-adoption output role required')
        return RUN.HISTORICAL_READOPT_WORKER,'character-design',[HCR.declaration(params['output_id'])]
    if mode in RUN.HISTORICAL_CHAR_MODES:
        from assets import historical_character_archive as HCA
        need(set(params)==({'output_id','item'} if mode==HCA.CANDIDATE else {'output_id'}),'exact historical archive or candidate item declaration required')
        return RUN.HISTORICAL_CHAR_WORKER,'character-design',[HCA.declaration(mode,params['output_id'],params.get('item'))]
    if mode==RUN.TYPED_DIRECTIVE_MODE:
        from studio import typed_directive_intake as I
        need(set(params)=={'output_id','scope_sha256','packet_sha256'},'exact world subject and review digest required')
        return I.WORKER,'world',[I.declaration(params['output_id'],params['scope_sha256'],params['packet_sha256'])]
    if mode==RUN.TYPED_AIR_MODE:
        from studio import typed_air_intake as I
        need(set(params)=={'output_id','scope_sha256','packet_sha256'},'exact world subject and review digest required')
        return I.WORKER,'world',[I.declaration(params['output_id'],params['scope_sha256'],params['packet_sha256'])]
    if mode==RUN.TYPED_PROP_MODE:
        from studio import typed_prop_intake as I
        need(set(params)=={'output_id','scope_sha256','packet_sha256'},'exact world subject and review digest required')
        return I.WORKER,'world',[I.declaration(params['output_id'],params['scope_sha256'],params['packet_sha256'])]
    if mode==RUN.TYPED_CONTINUITY_MODE:
        from studio import typed_continuity_intake as I
        need(set(params)=={'output_id','scope_sha256','packet_sha256'},'exact continuity subject and review digest required')
        return I.WORKER,'world',[I.declaration(params['output_id'],params['scope_sha256'],params['packet_sha256'])]
    if mode==RUN.TYPED_POSE_INTAKE_MODE:
        from studio import typed_pose_intake as I
        need(set(params)=={'output_id','scope_sha256','packet_sha256'},'exact independent packet scope and digest required')
        return I.WORKER,'character-design',[I.declaration(params['output_id'],params['scope_sha256'],params['packet_sha256'])]
    if mode in RUN.AMODAL_INTAKE_MODES:
        from assets import articulation_amodal_intake as AMI
        need(set(params)=={'output_id','job'},'exact independent amodal group job required')
        return RUN.AMODAL_INTAKE_WORKER,'character-design',[AMI.declaration(mode,params['output_id'],params['job'])]
    if mode in RUN.POSE_ACQUISITION_MODES:
        from assets import articulation_acquisition as ACQ
        need(set(params)==({'output_id','job','unit'} if mode==ACQ.AO.VISIBLE else {'output_id','job'}),'exact signed pose acquisition job/unit required')
        return RUN.POSE_ACQUISITION_WORKER,'character-design',[ACQ.declaration(mode,params['output_id'],params['job'],params.get('unit'))]
    if mode in RUN.POSE_OBSERVER_MODES:
        from assets import articulation_observer as AO
        need(set(params)=={'output_id','job'},'exact independent observer pose/group job required')
        return RUN.POSE_OBSERVER_WORKER,'character-design',[AO.declaration(mode,params['output_id'],params['job'])]
    if mode==RUN.ENV_RANK_MODE:
        from render import environment_rank_layers as ERL
        need(set(params)=={'output_id','shot','i'},'exact native environment rank tick required')
        o=dict(id=params['output_id'],kind=ERL.KIND,path=ERL.path_for(params['output_id']),shot=params['shot'],frames=[params['i'],params['i']])
        ERL.declaration(o);return RUN.ENV_RANK_WORKER,'compositing',[o]
    if mode in RUN.POSE_RASTER_MODES:
        from assets import articulation_raster as PR
        group=None
        if mode in (PR.LAYER_MODE,PR.MASK_MODE):
            need(set(params)=={'output_id','job','actor','side','part'},'exact pose group role parameters required')
            group={k:params[k] for k in ('job','actor','side','part')}
        else:need(set(params)=={'output_id','job'},'exact pose/calibration job required')
        return RUN.POSE_RASTER_WORKER,'character-design',[PR.declaration(mode,params['output_id'],params['job'],group)]
    if mode=='environment-frame-plan':
        from render import environment_frame_plan as EF
        need(set(params) in ({'output_id'},{'output_id','shot','frames'}),'environment work needs exact output or inclusive native shot scope')
        out=dict(id=params['output_id'],kind=EF.KIND,path=EF.PATH)
        if 'shot' in params:out.update(shot=params['shot'],frames=copy.deepcopy(params['frames']))
        EF.declaration(out)
        return RUN.ENVIRONMENT_WORKER,'background',[out]
    if mode in SINGLE:
        scopable=mode in (RUN.ORIGINAL_INTENT_MODE,'environment-light-design',*RUN.PRECIP_MODEL_MODES,RUN.PRECIP_RETENTION_MODE,RUN.QUAL_PRECIP_MODE,*RUN.AIR_MODEL_MODES,*RUN.APPROVED_WIND_MODES,*RUN.CONTINUITY_APPROVED_MODES,*RUN.APPROVED_WORLD_MODES,RUN.NATIVE_WSP_MODE,RUN.APPROVED_DIRECTIVES_MODE,RUN.STATE_JOIN_MODE,RUN.CHAR_REUSE_MODE,*RUN.NATIVE_GUIDE_MODES,'approved-render-request','ledger','candidate','jobs','returns') or mode in RUN.ARTICULATION_MODES+RUN.RIG_SUCCESSOR_MODES+RUN.C2_METADATA_MODES+RUN.COMPONENT_META+RUN.DESIGN_METADATA+RUN.DESIGN_ADOPTION+('c2-unsigned-package','design-jobs','design-art-jobs')
        need(set(params)=={'output_id'} or scopable and set(params)=={'output_id','scoped'} and params['scoped'] is True,'exact metadata output identity or explicit artifact scope required')
        worker,dept,kind,path=SINGLE[mode]
        if params.get('scoped') is True:
            from studio import role_output as RO
            path=RO.scoped(params['output_id'],Path(path).name if mode=='candidate' else path)
        return worker,dept,[dict(id=params['output_id'],kind=kind,path=path)]
    if mode=='environment-rank-raster':
        from render import environment_rank_consumer as ERC
        need(set(params)=={'output_id','shot','draws'} and isinstance(params['draws'],dict) and 'i' in params['draws'],'exact environment rank raster parameters')
        i=params['output_id'];d=params['draws'];o=dict(id=i,kind=ERC.RASTER,path=ERC.PATH+i+'.png',shot=params['shot'],frames=[d['i'],d['i']],draws=copy.deepcopy(d))
        ERC.declaration(mode,o);return RUN.ENV_RANK_CONSUMER,'compositing',[o]
    if mode=='depth-rank-raster':
        need(set(params)=={'output_id','shot','draws'} and isinstance(params['output_id'],str) and re.fullmatch('depth-rank-[a-f0-9]{64}',params['output_id']),'exact computed depth rank raster identity')
        i=params['output_id'];d=params['draws'];return RUN.DEPTH_RANK_WORKER,'compositing',[dict(id=i,kind='depth-ranked-raster',path='rank-rasters/'+i+'.png',shot=params['shot'],frames=[d['i'],d['i']],draws=copy.deepcopy(d))]
    if mode=='design-view-materialized':
        need((set(params)=={'output_id','role'} or set(params)=={'output_id','role','scoped'} and params['scoped'] is True) and isinstance(params['role'],str) and re.fullmatch(r'(turnaround|expression|hand|foot):[A-Za-z0-9][A-Za-z0-9._:-]{0,127}',params['role']),'exact derived design view role required')
        from assets import design_adoption as DA
        path=DA.viewfile(params['role'])
        if params.get('scoped') is True:
            from studio import role_output as RO
            path=RO.scoped(params['output_id'],path)
        return RUN.DESIGN_VIEW_WORKER,'character-design',[dict(id=params['output_id'],kind=mode,path=path)]
    if mode=='component-materialized':
        need(set(params)=={'output_id','job'} and isinstance(params['job'],str) and re.fullmatch('[a-f0-9]{64}',params['job']),'exact derived component job required')
        return RUN.COMPONENT_WORKER,'character-design',[dict(id=params['output_id'],kind=mode,path='component-'+params['job']+'.png')]
    if mode=='local-stems':
        from finish import local_sfx_package as LP
        need(set(params)=={'output_ids'} and type(params['output_ids']) is dict and set(params['output_ids'])==set(LP.FILES),'exact individual local sound output roster required')
        return RUN.LOCAL_PACKAGE_WORKER,'sound',[dict(id=params['output_ids'][p],kind=k,path=p) for p,k in LP.FILES.items()]
    if mode=='sound-stems':
        need(set(params) in ({'output_ids'},{'output_ids','scoped'}) and type(params.get('scoped',False)) is bool,'exact individual sound output roster required')
        return RUN.SOUND_WORKER,'sound',SC.stem_declarations(params['output_ids'],scoped=params.get('scoped',False))
    if mode in RUN.DESIGN_MEDIA:
        need(set(params)=={'output_id','draws'} and RUN.design_draws(params['draws']),'exact returned design identity/role required')
        tag='design-return-' if mode=='design-art-return-bytes' else 'design-raw-'
        d=params['draws'];return RUN.DESIGN_RETURN_WORKER,'character-design',[dict(id=params['output_id'],kind=mode,path=tag+d['item']+'.png',draws=copy.deepcopy(d))]
    if mode=='raster':
        need(set(params)=={'output_id'} and isinstance(params['output_id'],str) and re.fullmatch('native-raster-[a-f0-9]{64}',params['output_id']),'exact computed native raster identity required')
        i=params['output_id'];return RUN.RASTER_WORKER,'compositing',[dict(id=i,kind='bloodshot-raster',path='rasters/'+i+'.png')]
    if mode in ('intent','master'):
        need(set(params)=={'output_id','fps'} and type(params['fps']) is int and params['fps'] in (24,48,60),'exact selected delivery rate required')
        f=params['fps'];k,p=('final-mux-intent',f'mux-intents/{f}/final-mux-intent.json') if mode=='intent' else ('film',f'masters/{f}/master.mov')
        return RUN.MUX_WORKER,'final',[dict(id=params['output_id'],kind=k,path=p,fps=f)]
    raise ValueError('unknown fixed production department mode')
def selected_roles(selectors,needs,outputs):
    """Deterministically select typed outputs of named exact direct stages.

    Count is explicit, including multi-output roles. A ambiguous/foreign/stale
    declaration is refused rather than choosing the first similarly named
    artifact. Omitted sibling outputs remain ordinary runner guards. This is
    graph construction only; actual workers independently verify current bytes,
    actor/time identities, approvals and source ownership on execution.
    """
    need(type(selectors) is list and selectors,'exact ordered typed role selectors required')
    selected=[]
    for q in selectors:
        need(type(q) is dict and set(q) in ({'stage','kind','count'},{'stage','kind','count','fps'}),'closed role selector shape')
        n,k,c=q['stage'],q['kind'],q['count']
        need(n in needs and n in outputs and isinstance(k,str) and k and type(c) is int and 1<=c<=100000,'selector must name existing direct stage and exact positive typed count')
        if 'fps' in q:need(type(q['fps']) is int and q['fps'] in (24,48,60),'exact native export rate required')
        ids=sorted(a['id'] for a in outputs[n] if a['kind']==k and ('fps' not in q or a.get('fps')==q['fps']))
        need(len(ids)==c,'typed role count differs for '+n+'/'+k+'; no arbitrary first match')
        selected.extend(ids)
    need(len(selected)==len(set(selected)),'duplicate typed role selection')
    return selected

def extend(project,requests,home,*,root=ROOT,policy=None,render_mode=None):
    """Append typed, topologically ordered fixed worker stages to an existing graph.

    Each request explicitly names selected artifact IDs and full dependency
    stage IDs. Omitted siblings remain guard-only; they are never silently
    treated as selected source data. No file writes or executor calls here.
    """
    from studio import policy as P
    policy=P.POLICY if policy is None else policy
    doc=copy.deepcopy(project);need(type(requests) is list and requests,'empty stage request roster')
    from studio import optical_profile as OPT
    profile=doc.get('render_mode')
    if render_mode is not None:
        need(render_mode in OPT.MODES and profile in (None,render_mode),'explicit render profile cannot be replaced')
        doc['render_mode']=profile=render_mode
    if profile is not None:need(profile in OPT.MODES,'unknown explicit project render profile')
    # Each request appends only a closed declaration. Cache exact current
    # stage/artifact descriptors, then run the complete independent structural
    # validator once again before returning. Never expose an intermediate graph.
    root,home=Path(root).resolve(),Path(home).resolve()
    by,out,_,_,_,_=PC.project_structure(doc,policy,root,home)
    kinds_present={x['kind'] for rows in out.values() for x in rows}
    for q in requests:
        need(type(q) is dict and set(q) in ({'id','mode','needs','inputs','params'},{'id','mode','needs','selectors','params'}),'closed department request shape; no arbitrary command or output path')
        sid,mode=q['id'],q['mode']
        need(identifier(sid) and type(q['params']) is dict,'invalid stage/parameter identity')
        need(sid not in by and isinstance(q['needs'],list) and len(q['needs'])==len(set(q['needs'])) and all(n in by for n in q['needs']),'existing exact acyclic dependencies required')
        available={a['id'] for n in q['needs'] for a in out[n]};selected=q['inputs'] if 'inputs' in q else selected_roles(q['selectors'],q['needs'],out)
        need(isinstance(selected,list) and selected and all(isinstance(x,str) for x in selected) and len(selected)==len(set(selected)) and set(selected)<=available,'selected role must be an actual direct dependency artifact')
        worker,dept,makes=declaration(mode,sid,q['params'])
        need(all(identifier(o['id']) or (mode=='raster' and re.fullmatch('native-raster-[a-f0-9]{64}',o['id'])) or (mode=='depth-rank-raster' and re.fullmatch('depth-rank-[a-f0-9]{64}',o['id'])) or (mode=='environment-rank-raster' and re.fullmatch('environment-rank-[a-f0-9]{64}',o['id'])) or (mode==RUN.ORDINARY_PROP_RASTER_MODE and re.fullmatch('prop-[a-f0-9]{64}',o['id'])) for o in makes),'invalid output identity')
        need(all(o['kind'] in policy['gates'] or (mode in ('terminal-diagnostic-stage','seat-diagnostic-stage','seat-diagnostic-motion') and o['kind']=='report') for o in makes),'typed actual gate not registered yet')
        if profile is not None:
            prior=kinds_present;added={x['kind'] for x in makes}
            forbidden=OPT.forbidden(profile)
            need(not ((prior|added)&forbidden) and (mode!='master' if profile=='optical' else mode!='optical-master'),'mixed ordinary and optical production finishing profiles')

        if mode==RUN.GENERATED_METRIC_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};c=Counter(kinds[i] for i in selected);raw=c.pop('data',0)
            need(raw>=4 and c==Counter({'plan-2':1,'story-source':1}) and set(selected)==available,'exact current source, plan and calibration data roles')
        if mode in RUN.METRIC_SOURCE_MODES:
            from collections import Counter
            from motion import layout_requirements_record as MR
            kinds={o["id"]:o["kind"] for n in q["needs"] for o in out[n]};c=Counter(kinds[i] for i in selected)
            need(c["story-source"]==c["plan-2"]==1,"exact source normalized story and plan")
            auth=sum(c[k] for k in MR.SOURCE_KINDS);need(auth<=1,"exact one documentary source authority")
            if mode==MR.REQUEST:need(sum(c.values())==2+auth and set(selected)==available,"exact direct metric work-order roles")
            else:need(c[MR.REQUEST]==1 and c["skeleton"]>0 and c[RUN.GENERATED_METRIC_MODE]<=1 and c["data"]+c[RUN.GENERATED_METRIC_MODE]>=5 and all(kinds[i]=="articulation" for i in available-set(selected)),"exact work order, measured inputs and articulation guards")
        if mode==RUN.SUPPLIED_FRAME_PROOF:
            from world import supplied_background_frame_proof as SFP
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(SFP.roles([kinds[i] for i in selected]) and set(selected)==available,'exact source/renderer/independent occlusion proof inputs')
        if mode==RUN.SUPPLIED_PROJECTION_PLATE:
            from world import supplied_background_projection as SBP
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==SBP.PLATE_ROLES and set(selected)==available,'exact projected target source and native geometry')
        if mode in (RUN.SUPPLIED_PROJECTION_REQUEST,)+RUN.SUPPLIED_PROJECTION_MEDIA:
            from world import supplied_background_projection as SBP
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==SBP.ROLES[mode] and set(selected)==available,'exact original source projection inputs')
        if mode==RUN.SUPPLIED_BACKGROUND_PLATE_MODE:
            from world import supplied_background_adoption as SBA
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==SBA.PLATE_ROLES and set(selected)==available,'exact supplied adopted source and geometry selected roles')
        if mode in RUN.SUPPLIED_BACKGROUND_MEDIA_MODES:
            from world import supplied_background_adoption as SBA
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(SBA.media_roles(mode,[kinds[i] for i in selected]) and set(selected)==available,'exact supplied source observation/adoption roles')
        if mode==RUN.SUPPLIED_BACKGROUND_REQUEST_MODE:
            from world import supplied_background_adoption as SBA
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==[SBA.SOURCE,SBA.J.KIND] and set(selected)==available,'exact ordered original supplied root and environment work order only')
            need(any(by[n].get('kind')==SBA.SOURCE and 'run' not in by[n] for n in q['needs']),'supplied original root cannot be generated')
        if mode==RUN.NATIVE_LIGHT_MODE:
            from render import native_light_authoring as NL
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            need(len(roles)>=2 and roles[0]=='background-layout' and all(k in NL.SOURCE_KINDS for k in roles[1:]) and selected[1:]==sorted(selected[1:]) and set(selected)==available,'exact ordered current native layout and independent source evidence')
        if mode==RUN.SOURCE_REACTION_MODE:
            from collections import Counter
            from world import source_reaction_scope as SR
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};c=Counter(kinds[i] for i in selected);rig=c.pop('skeleton',0)
            need(rig>0 and c==Counter(SR.ROLES) and set(selected)==available,'exact current source/native reaction roles and all scene rigs')
        if mode==RUN.ACTOR_PERCEPTION_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};c=Counter(kinds[i] for i in selected)
            need(c['skeleton']>0 and c==Counter({'plan-2':1,'story-source':1,'story-reading':1,'audio-intent':1,'source-performance-requirements':1,'stage':1,'motion':1,'skeleton':c['skeleton']}) and set(selected)==available,'exact current source perception and native rig scope')
        if mode==RUN.WORLD_GEOMETRY_ROLE_MODE:
            from world import geometry_roles as WG
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(tuple(kinds[i] for i in selected)==WG.ROLES and set(selected)==available,'exact ordered current world geometry author scope')
        if mode in RUN.ENV_REUSE_MODES:
            from collections import Counter
            from assets import environment_reuse_catalog as ER
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            expect={ER.PRIOR:Counter({'series-research':1,'data':1}),ER.CANDIDATE:Counter({ER.PRIOR:1,'series-research':2,'series-research-continuity':1}),ER.ADOPTION:Counter({ER.CANDIDATE:1})}
            need(Counter(kinds[i] for i in selected)==expect[mode] and set(selected)==available,'exact historical current recurring documentary roles')
        if mode==RUN.FINITE_OCCLUSION_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            from world import finite_occlusion as FO
            need(tuple(kinds[i] for i in selected) in (FO.ROLES,(*FO.ROLES,'world-geometry-role-candidate')) and set(selected)==available,'exact ordered current finite source/material geometry scope')
        if mode in RUN.PROP_PLAYBACK_MODES:
            from film import ordinary_prop_playback as PB
            records={o['id']:o for n in q['needs'] for o in out[n]};z=PB.roles({i:(None,o) for i,o in records.items()},selected,mode)
            need(set(selected)==available and all(records[z[k]].get('fps')==makes[0]['fps'] for k in ('master','decoded','intent','job','review') if k in z),'exact selected distinct same-rate audiovisual playback scope')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'prop playback rate outside project')
        if mode in getattr(RUN,'PROP_MASTER_MODES',()):
            from film import ordinary_prop_master as PM
            kinds={o['id']:o for n in q['needs'] for o in out[n]}
            z=PM.roles({i:(None,v) for i,v in kinds.items()},selected,mode)
            rate=makes[0]['fps'];need(all(kinds[z[k]].get('fps')==rate for k in ('clip','intent','master') if k in z),'foreign prop master exact delivery rate')
            extra=available-set(selected)
            snd=[n for n in q['needs'] if z['report'] in {o['id'] for o in out[n]} and z['mix'] in {o['id'] for o in out[n]}]
            need(not extra or (len(snd)==1 and extra=={o['id'] for o in out[snd[0]]}-{z['report'],z['mix']} and {Path(kinds[i]['path']).name for i in extra} in ({'effects.wav','voice.wav'},{'effects.wav','voice.wav','soundtrack.json'})),'only exact same-stage sound siblings may be guards')
        if mode==RUN.RENDERER_ADVICE_MODE:
            from studio import renderer_profile_advice as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(tuple(kinds[i] for i in selected) in (A.ROLES,(*A.ROLES,A.PROP_WORK_KIND)) and set(selected)==available,'exact ordered source renderer advisory roles and optional current prop-render work')
        if mode==RUN.RECURRING_STATE_MODE:
            from studio import recurring_state_work_record as RS
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(set(selected)==available,'recurring state work may not use guard-only source roles');RS.roles([kinds[i] for i in selected])
        if mode==RUN.PANEL_STATE_MODE:
            from studio import panel_state_work_record as PS
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(set(selected)==available,'panel-state work may not use guard-only source roles');PS.roles([kinds[i] for i in selected])
        if mode==RUN.POPULATION_MODE:
            from studio import population_work_record as PW
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(set(selected)==available,'population work may not use guard-only source roles');PW.roles([kinds[i] for i in selected])
        if mode==RUN.DEPARTMENT_ROSTER_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};c=Counter(kinds[i] for i in selected)
            need(c in (Counter({'story-source':1,'story-reading':1,'plan-2':1,'data':1}),Counter({'typed-story-scene-join':1,'data':1})) and set(selected)==available,'exact current department source/profile roster')
        if mode in RUN.GROUND_TURN_FORCE_MODES:
            from motion import grounded_turn_force_authority as GTRF
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};counts=Counter(kinds[i] for i in selected)
            extra=available-set(selected)
            need(not extra or (mode==GTRF.WORK and all(kinds[i]=='articulation' for i in extra)) or (mode==GTRF.DIAG_WORK and all(kinds[i]=='report' for i in extra)),'exact selected grounded force roles; work articulation or diagnostic receipt guards only')
            if mode==GTRF.DIAG_WORK or mode==GTRF.WORK:
                rig=counts.pop('skeleton',0);want=Counter({'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1})
                if mode==GTRF.DIAG_WORK:want['grounded-turn-proof']=1
                need(rig>0 and counts==want,'exact native force source/rig/work roles')
            elif mode==GTRF.REVIEW:
                need(counts.pop('data',0)>0 and counts==Counter({GTRF.WORK:1}),'exact work plus owner source calibration observations')
            else:need(counts==Counter({GTRF.WORK:1,GTRF.REVIEW:1,'motion':1}),'exact source force authority review/work/motion')
        if mode in ('seat-diagnostic-stage','seat-diagnostic-motion'):
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};counts=Counter(kinds[i] for i in selected)
            expected=Counter({'plan-2':1,'metric-layout':1})
            if mode=='seat-diagnostic-motion':
                expected+=Counter({'stage':1,'skeleton':1,'data':1})
                need(set(q['params']['rig_bindings'].values())=={i for i in selected if kinds[i]=='skeleton'},'exact explicitly selected current rig binding differs')
            need(counts==expected and all(kinds[i]=='report' for i in available-set(selected)),'exact selected native seat diagnostic roles; nonsemantic report siblings only')
        if mode in ('seat-cycle-proof',RUN.SEAT_FORCE_MODE):
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};counts=Counter(kinds[i] for i in selected)
            expected=Counter({'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':1})
            if mode==RUN.SEAT_FORCE_MODE:expected['seat-cycle-proof']=1
            counts.pop('report',0)
            need(counts==expected and all(kinds[i]=='report' for i in available-set(selected)),'exact native single supported seat scope; only declared nonsemantic receipt siblings')
        if mode==RUN.ELEVATED_FORCE_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};counts=Counter(kinds[i] for i in selected)
            rig=counts.pop('skeleton',0);counts.pop('report',0)
            need(rig>0 and counts==Counter({'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'elevated-step-proof':1}) and all(kinds[i]=='report' for i in available-set(selected)),'exact current native elevation proof, scene rigs and nonsemantic receipt siblings only')
        if mode in ('grounded-turn-proof','head-action-proof','hand-wave-proof','standing-bow-proof','hand-point-proof','passive-support-proof','elevated-step-proof'):
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};counts=Counter(kinds[i] for i in selected)
            rig=counts.pop('skeleton',0);need(rig>0 and counts==Counter({'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1}) and all(kinds[i]=='report' for i in available-set(selected)),'exact current source and actual native action/scene rigs')
        if mode in ('terminal-diagnostic-stage','terminal-route-proposal','terminal-route-proof'):
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};counts=Counter(kinds[i] for i in selected);extra=available-set(selected)
            if mode=='terminal-diagnostic-stage':need(counts==Counter({'plan-2':1,'metric-layout':1}) and not extra,'exact source plan/layout draft terminal stage')
            else:
                rig=counts.pop('skeleton',0);want=Counter({'plan-2':1,'metric-layout':1,'stage':1,'data':4})
                if mode=='terminal-route-proof':want['terminal-route-proposal']=1
                need(rig>0 and counts==want and all(kinds[i]=='report' for i in extra),'exact source/rig/model/phase/anchor/selection and optional stage report guard')
        if mode==RUN.NATIVE_LAYOUT_AUTHOR_MODES[0]:
            from world import native_layout_authoring as NLA
            from series import scene_asset_source as SA
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};counts=Counter(kinds[i] for i in selected)
            from studio import scene_ordinary_plan as OP,chapter_scene_ordinary as CRO
            from series import chapter_scene_asset_source as CA
            if SA.SOURCE in counts or CA.SOURCE in counts or any(kinds[i]=='plan-2' and RUN.coordinator_mode(by[n]) in (OP.MODE,CRO.PLAN) for n in q['needs'] for i in selected if any(o['id']==i for o in out[n])):
                need(set(selected)==available,'exact direct ordinary local NLA context roles')
                fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
                need(RUN.native_layout_source_inputs(fake,list(by.values()),selected,home),'ordinary local NLA producer mismatch')
        if mode==RUN.BACKGROUND_SEED_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(len(selected)==1 and kinds[selected[0]]=='background-layout-authoring-request' and set(selected)==available,'exact current native layout authoring request only')
        if mode==RUN.SCENE_ACTOR_INTRINSIC_MODE:
            from assets import scene_actor_intrinsic as A
            kinds={o["id"]:o["kind"] for n in q["needs"] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,"exact current source actor roles and independent approved design/rig/pose evidence required")
        if mode==RUN.CHAPTER_ORDINARY_ACTOR_MODE:
            from assets import chapter_scene_ordinary_actor_binding as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact chapter ordinary local actor package')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_ordinary_actor_inputs(fake,list(by.values()),selected),'exact current chapter ordinary actor source producers')
        if mode==RUN.SCENE_ORDINARY_ACTOR_MODE:
            need(RUN.scene_ordinary_actor_inputs(q,list(by.values()),selected) and set(selected)==available,'exact current ordinary local actor producer')
        if mode in RUN.SCENE_ORDINARY_MOTION_MODES:
            from motion import scene_ordinary_motion as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            if A.CHAPTER_ACTOR in (kinds[i] for i in selected):
                from studio import chapter_scene_ordinary as O
                want={'plan-2':O.PLAN,'metric-layout':O.LAYOUT,'stage':O.STAGE,'motion':A.MOTION,A.CHAPTER_ACTOR:A.CHAPTER_ACTOR}
            else:want={'plan-2':A.G.OP.MODE,'metric-layout':A.G.LAYOUT,'stage':A.G.STAGE,'motion':A.MOTION,A.ACTOR:A.ACTOR}
            need(A.roles(mode,(kinds[i] for i in selected)) and A.guard_roles(mode,(kinds[i] for i in available-set(selected)),rigs=sum(kinds[i]=='skeleton' for i in selected)) and all(not producers[i].get('diagnostic') and (kinds[i] not in want or RUN.coordinator_mode(producers[i])==want[kinds[i]]) for i in selected),'exact selected non-draft same-source local native and current actor/guard roles required')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected,guard_inputs=sorted(available-set(selected)))
            need(RUN.chapter_ordinary_motion_inputs(fake,list(by.values()),selected,home),'exact chapter-origin ordinary native producer')
        if mode in RUN.SCENE_ORDINARY_GEOMETRY_MODES:
            from motion import scene_ordinary_geometry as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            want={'plan-2':A.OP.MODE,A.LM.RETURN:A.LM.RETURN,'metric-layout':A.LAYOUT,A.RT.STAGE:A.RT.STAGE}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available and all(not producers[i].get('diagnostic') and RUN.coordinator_mode(producers[i])==want[kinds[i]] for i in selected),'exact selected non-draft same-source ordinary local geometry roles required')
        if mode==RUN.SCENE_ORDINARY_PLAN_MODE:
            from studio import scene_ordinary_plan as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available and all(not producers[i].get('diagnostic') and RUN.coordinator_mode(producers[i])==A.RT.PLAN for i in selected),'exact selected non-draft source-local runtime plan required')
        if mode==RUN.SCENE_FINISHING_WORK_MODE:
            from finish import scene_finishing_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact selected global and same-scene local work required')
        if mode==RUN.SCENE_GLOBAL_DEPARTMENT_JOIN_MODE:
            from studio import scene_global_department_join as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact all current source-local joins and complete global actor/environment/sound/acoustic roles required')
        if mode==RUN.SCENE_ENVIRONMENT_ROSTER_MODE:
            from world import scene_environment_roster as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact direct whole-source metric and all local environment/view pairs required')
        if mode==RUN.SCENE_ENVIRONMENT_VIEW_MODE:
            from world import scene_environment_views as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact direct scene-local diagnostic environment and camera input scope required')
        if mode==RUN.SCENE_ENVIRONMENT_MODE:
            from world import scene_environment_input as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact direct approved scene-local runtime and metric environment input scope required')
        if mode==RUN.SCENE_GLOBAL_PHYSICAL_WORK_MODE:
            from motion import scene_global_physical_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available and all(bool(producers[i].get('diagnostic'))==(kinds[i] in (A.Q.KIND,A.C.KIND)) and RUN.coordinator_mode(producers[i])==kinds[i] for i in selected),'exact source metric and all distinct local diagnostic physical work/calibration producers')
        if mode==RUN.SCENE_GLOBAL_ACTOR_WORK_MODE:
            from assets import scene_actor_global_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available and all(bool(producers[i].get('diagnostic'))==(kinds[i]==A.V.KIND) and RUN.coordinator_mode(producers[i])==kinds[i] for i in selected),'exact source metric and all distinct local diagnostic actor view producers')
        if mode==RUN.SCENE_ACTOR_VIEW_WORK_MODE:
            from assets import scene_actor_view_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available and all(producers[i].get('diagnostic') is True and RUN.coordinator_mode(producers[i])==kinds[i] for i in selected),'exact diagnostic actor and camera-view candidate source siblings')
        if mode==RUN.SCENE_ACTOR_DRAWING_WORK_MODE:
            from assets import scene_actor_drawing_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available and all(bool(producers[i].get('diagnostic'))==(kinds[i]==A.N.KIND) for i in selected),'exact approved local source actors and only diagnostic native candidate')
        if mode==RUN.SCENE_RUNTIME_CAMERA_MODE:
            from motion import scene_runtime_camera as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact current local runtime plan/stage, motion candidate and rig/articulation scope')
        if mode==RUN.SCENE_RUNTIME_ACOUSTIC_WORK_MODE:
            from finish import scene_runtime_acoustic_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact exact current source sound roster role required')
        if mode==RUN.SCENE_RUNTIME_SOUND_ROSTER_MODE:
            from finish import scene_runtime_sound_roster as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact all ordered runtime sound work roles required')
        if mode in (RUN.CHAPTER_LOCAL_AUDIO_INTENT_MODE,RUN.CHAPTER_LOCAL_AUDIO_WORK_MODE):
            need(RUN.chapter_local_audio_inputs(dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected,diagnostic=True),list(by.values()),selected,home) and set(selected)==available,'exact current chapter-local plan/source and original given audio intent/optional independently approved narrator')
        if mode==RUN.CHAPTER_GLOBAL_AUDIO_WORK_MODE:
            need(RUN.chapter_global_audio_inputs(dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected,diagnostic=True),list(by.values()),selected,home) and set(selected)==available,'exact current canonical chapter source and original given audio intent')
        if mode==RUN.CHAPTER_SCENE_COMPLETION_MODE:
            from studio import chapter_scene_completion as CSCO
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(set(selected)==available and CSCO.roles(kinds[i] for i in selected),
                 'exact chapter scene departments and all distinct review inputs required')
            RUN.chapter_scene_completion_inputs(dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],
                                                makes=makes,inputs=selected),list(by.values()),selected,home)
        if mode==RUN.CHAPTER_GLOBAL_STATE_MODE:
            need(RUN.chapter_global_state_inputs(dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected),list(by.values()),selected) and set(selected)==available,'exact canonical chapter whole-source and all current local state joins required')
        if mode==RUN.CHAPTER_GLOBAL_SOURCE_MODE:
            need(RUN.chapter_global_source_inputs(dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected),list(by.values()),selected) and set(selected)==available,'exact current canonical chapter source work and all ordinary plan/runtime pairs required')
        if mode==RUN.GLOBAL_STATE_ADMISSION_MODE:
            from world import scene_global_state_admission as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact original metric work and all current ordinary state join roles required')
        if mode in RUN.CHAPTER_NARRATOR_MODES:
            from narration import chapter_scene_narration_record as N
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            ks=[kinds[i] for i in selected]
            need(N.roles(mode,ks) and (mode!=N.NARRATOR or ks==[N.REQUEST,N.AUDIO]) and set(selected)==available,'exact current canonical chapter narrator roles only')
        if mode in RUN.GLOBAL_NARRATOR_MODES+RUN.GLOBAL_AUDIO_MIX_MODES+(RUN.GLOBAL_AUDIO_ADMISSION_MODE,):
            from narration import global_narrator_production as N
            from finish import scene_global_audio_production as A,scene_global_audio_mix as M
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            ks=[kinds[i] for i in selected]
            ok=(N.roles(mode,ks) and (mode!=N.NARRATOR or ks==[N.REQUEST,N.AUDIO])) if mode in N.MODES else M.roles(mode,ks) if mode in M.MODES else A.roles(ks)
            from studio import chapter_sound_requests as sound
            extra = available - set(selected)
            need(ok and (not extra or mode == M.PCM and sound.pcm_siblings(by.values(), selected, extra)),
                 'exact current approved source-global audio/narrator roles only')
            if mode==RUN.GLOBAL_AUDIO_ADMISSION_MODE:need(RUN.global_audio_admission_inputs(dict(id=sid,needs=q['needs']),list(by.values()),selected,home),'exact canonical chapter audio producers')
        if mode in RUN.GLOBAL_VISUAL_MODES:
            need(RUN.global_visual_successor_inputs(dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected),list(by.values()),selected,profile) and set(selected)==available,'exact current whole-source visual per-rate source producers required')
        if mode in RUN.GLOBAL_FINAL_PLAYBACK_MODES:
            need(RUN.global_final_playback_inputs(dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected),list(by.values()),selected) and set(selected)==available,'exact current whole-source final mixed playback roles required')
        if mode in RUN.GLOBAL_MUX_MODES:
            need(RUN.scene_global_mux_inputs(dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected),list(by.values()),selected) and set(selected)==available,'exact approved whole-source state, visual review/clip and global audio master/PCM roles')
        if mode==RUN.SCENE_GLOBAL_VISUAL_ADMISSION_MODE:
            need(RUN.scene_global_visual_admission_inputs(q,list(by.values()),selected,profile) and set(selected)==available,'exact all-source native local visual producers required')
        if mode==RUN.SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE:
            from finish import scene_global_audio_assembly as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact global source roster and exact local effects masters, optional single original narrator proof')
        if mode==RUN.SCENE_LOCAL_EFFECTS_MASTER_MODE:
            from finish import scene_local_effects_master as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact approved local native effects master and exact independently listened source package')
        if mode==RUN.SCENE_LOCAL_AUDIO_INTENT_MODE:
            from finish import scene_local_audio_intent as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact approved local runtime plan and original global audio intent')
        if mode==RUN.SCENE_RUNTIME_SOUND_MODE:
            from finish import scene_runtime_sound as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact current runtime sound plan/stage and global intent/narrator roles required')
        if mode==RUN.SCENE_DEPARTMENT_JOIN_MODE:
            from studio import scene_department_join as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact all local source department work roles required')
        if mode==RUN.SCENE_RUNTIME_CALIBRATION_MODE:
            from motion import scene_runtime_physical_intake as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact current local physical work and independent calibration data, no semantic guard')
        if mode==RUN.SCENE_RUNTIME_PHYSICAL_MODE:
            from motion import scene_runtime_physical_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact sole local native candidate, no additional semantic or guard scope')
        if mode==RUN.SCENE_RUNTIME_MOTION_MODE:
            from motion import scene_runtime_motion as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact current local native motion plan/stage, rig/articulation and model diagnostic scope required')
        if mode in RUN.SCENE_RUNTIME_MODES:
            from motion import scene_runtime as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current source-local metric return and approved runtime plan scope required')
        if mode in RUN.SCENE_LOCAL_METRIC_MODES:
            from motion import scene_local_metric as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact local metric source work, rigs, articulations and calibrated roots or review required')
        if mode in RUN.PERFORMANCE_REFERENCE_MODES:
            from assets import performance_reference_assets as A
            kinds={o["id"]:o["kind"] for n in q["needs"] for o in out[n]};producers={o["id"]:by[n] for n in q["needs"] for o in out[n]}
            guards=available-set(selected);need(A.roles(mode,(kinds[i] for i in selected)) and all(not producers[i].get("diagnostic") for i in available),"exact current non-draft source work and supplemental reference roles required")
            need(not guards or mode==A.JOBS and all(kinds[i]==A.DD.JOB_KIND and RUN.coordinator_mode(producers[i])==A.JOBS for i in guards),"only exact prior supplemental design jobsets may be guarded for duplicate-work reconciliation")
            for i in selected:
                expected={A.P.KIND:RUN.SCENE_PERFORMANCE_WORK_MODE,A.REQUEST:A.REQUEST,A.OBS:A.OBS,A.APPROVED:A.APPROVED}.get(kinds[i])
                if expected is not None:need(RUN.coordinator_mode(producers[i])==expected,"foreign supplemental source producer")
                if mode==A.OBS and kinds[i]==A.DD.JOB_KIND:need(RUN.coordinator_mode(producers[i])==A.JOBS,"only exact supplemental candidate jobset")
        if mode==RUN.SCENE_PERFORMANCE_WORK_MODE:
            from assets import scene_performance_work as A
            kinds={o["id"]:o["kind"] for n in q["needs"] for o in out[n]}
            producers={o["id"]:by[n] for n in q["needs"] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available and all(not producers[i].get("diagnostic") for i in selected),"exact current non-draft local reviewed plan, source timing and approved intrinsic actor roles required")
            need(all(RUN.coordinator_mode(producers[i])==expected for i in selected for kind,expected in ((A.I.KIND,RUN.TYPED_SCENE_INTRINSIC_MODE),(A.M.KIND,RUN.SCENE_METRIC_WORK_MODE),(A.MS.KIND,A.MS.KIND)) if kinds[i]==kind),"exact trusted current source and local speech scope producers required")
        if mode==RUN.SCENE_METRIC_WORK_MODE:
            from plan import scene_metric_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact current normalized source, reading and approved combined intrinsic roles required')
        if mode==RUN.TYPED_SCENE_INTRINSIC_MODE:
            from plan import scene_intrinsic_binding as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact current source work and independently approved actor/prop intrinsic roles required')
        if mode in RUN.TYPED_SCENE_PROP_MODES:
            from world import scene_prop_intrinsic as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current approved source work and independent prop calibration roots or review required')
        if mode==RUN.ORIGINAL_INTENT_MODE:
            from assets import original_design_intent_worker as A
            need(set(selected)==available and A.graph(by,out,q['needs'],selected),
                 'exact plan, source, owner choices and current original source record required')
        if mode==RUN.SCENE_DESIGN_INTENT_MODE:
            from assets import scene_design_intent_worker as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact source-first original owner choices roles')
        if mode in RUN.CHAPTER_RUNTIME_MODES+RUN.CHAPTER_ORDINARY_MODES:
            from motion import chapter_scene_runtime as R
            from studio import chapter_scene_ordinary as O
            A=R if mode in R.MODES else O;kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current chapter source-local runtime/ordinary roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_runtime_ordinary_inputs(fake,list(by.values()),selected),'exact chapter source-local runtime/ordinary producer')
        if mode in RUN.CHAPTER_LOCAL_METRIC_MODES:
            from motion import chapter_scene_local_metric as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current canonical chapter scene local metric review/return roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_local_metric_inputs(fake,list(by.values()),selected,home),'exact chapter local metric producer')
        if mode==RUN.CHAPTER_INTRINSIC_METRIC_MODE:
            from plan import chapter_scene_intrinsic_metric_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact current chapter intrinsic source metric procurement roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_intrinsic_metric_inputs(fake,list(by.values()),selected),'exact current chapter intrinsic source metric producer')
        if mode in RUN.CHAPTER_ENV_INTRINSIC_MODES:
            from world import chapter_environment_intrinsic as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current chapter environment source/independent calibration roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_environment_intrinsic_inputs(fake,list(by.values()),selected,home),'exact current chapter environment intrinsic producer')
        if mode in RUN.CHAPTER_PROP_INTRINSIC_MODES:
            from world import chapter_scene_prop_intrinsic as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current chapter prop source/independent calibration roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_prop_intrinsic_inputs(fake,list(by.values()),selected,home),'exact current chapter prop intrinsic producer')
        if mode in RUN.CHAPTER_ACTOR_INTRINSIC_MODES:
            from assets import chapter_scene_actor_intrinsic as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current chapter actor package/review roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_actor_intrinsic_inputs(fake,list(by.values()),selected),'exact current chapter actor producer')
        if mode in RUN.CHAPTER_DESIGN_MODES:
            from assets import chapter_scene_design_dispatch as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current chapter design source/tool/panel roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_design_inputs(fake,list(by.values()),selected,home),'exact current chapter design producer')
        if mode==RUN.SOURCE_WEATHER_WORK_MODE:
            from world import source_weather_work as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact source weather roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected,diagnostic=True)
            need(RUN.source_weather_inputs(fake,list(by.values()),selected,home),'actual current source weather roles')
        if mode==RUN.CHAPTER_ENVIRONMENT_MODE:
            from world import chapter_environment_scope as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact chapter environment source roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected,diagnostic=True)
            need(RUN.chapter_environment_inputs(fake,list(by.values()),selected),'actual current chapter environment source roles')
        if mode==RUN.CHAPTER_LOCAL_SCOPE_MODE:
            from plan import chapter_scene_metric_scope as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact chapter local metric scope source roles')
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected,diagnostic=True)
            need(RUN.chapter_local_scope_inputs(fake,list(by.values()),selected),'actual current chapter local source roles')
        if mode in RUN.CHAPTER_SCENE_ASSET_MODES:
            from series import chapter_scene_asset_source as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact canonical chapter package/source/research/current independent reader or source authority')
            # Ordinary loader applies same exact role/producer guard.
            fake=dict(id=sid,needs=q['needs'],run=['{py}',worker,mode],makes=makes,inputs=selected)
            need(RUN.chapter_scene_asset_inputs(fake,list(by.values()),selected,home),'current non-draft canonical chapter source role producer differs')
        if mode in RUN.TYPED_SCENE_SOURCE_MODES:
            from series import scene_asset_source as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(mode,(kinds[i] for i in selected)) and set(selected)==available,'exact current approved original source or source authority only')
        if mode==RUN.TYPED_STORY_ASSET_MODE:
            from plan import story_scene_asset_binding as A
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(A.roles(kinds[i] for i in selected) and set(selected)==available,'exact current source scene jobs, prop geometry and numeric rigs required')
        if mode==RUN.SCENE_LOCAL_NARRATION_MODE:
            from narration import scene_local_timing as T
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(T.roles(kinds[i] for i in selected) and set(selected)==available,'exact reviewed global and same local narrator source jobs required')
            producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(RUN.coordinator_mode(producers[selected[0]])==RUN.SCENE_NARRATION_REVIEW_MODE and RUN.coordinator_mode(producers[selected[1]])==RUN.TYPED_STORY_JOBS_MODE,'exact trusted global narrator review and local source jobs producers required')
        if mode==RUN.SCENE_NARRATION_REVIEW_MODE:
            from narration import scene_narration_review as T
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(T.roles(kinds[i] for i in selected) and set(selected)==available,'exact scene narrator requirements and one original audio source')
            producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(RUN.coordinator_mode(producers[selected[0]])==T.requirement_module(kinds[selected[0]]).MODE and producers[selected[1]].get('kind')==T.AUDIO and 'run' not in producers[selected[1]],'exact trusted original narrator audio and review requirements producers')
        if mode==RUN.SCENE_NARRATION_PRE_NATIVE_MODE:
            from narration import scene_narration_pre_native as T
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(T.roles(kinds[i] for i in selected) and set(selected)==available,'exact source join, original narrator alignment metadata and global audio intent')
            producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(RUN.coordinator_mode(producers[selected[0]])==RUN.TYPED_STORY_JOIN_MODE and producers[selected[1]].get('kind')==T.R.SOURCE and 'run' not in producers[selected[1]] and producers[selected[2]].get('kind')=='audio-intent' and 'run' not in producers[selected[2]],'exact trusted pre-native source join and original narrator metadata/intent producers required')
        if mode==RUN.SCENE_NARRATION_MODE:
            from narration import scene_narration_record as T
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(T.roles(kinds[i] for i in selected) and set(selected)==available,'exact scene sound and one original narrator metadata source')
            producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(RUN.coordinator_mode(producers[selected[0]])==RUN.TYPED_STORY_SOUND_MODE and producers[selected[1]].get('kind')==T.SOURCE and 'run' not in producers[selected[1]],'exact trusted narrator metadata and scene sound producers required')
        if mode==RUN.TYPED_STORY_SOUND_MODE:
            from finish import source_scene_sound_record as T
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(T.roles(kinds[i] for i in selected) and set(selected)==available,'exact joined source, one global audio intent and ordered native scene roles required')
            producers={o['id']:by[n] for n in q['needs'] for o in out[n]}
            need(RUN.coordinator_mode(producers[selected[0]])==RUN.TYPED_STORY_JOIN_MODE and all(RUN.coordinator_mode(producers[i])==RUN.TYPED_STORY_NATIVE_MODE for i in selected[2:]),'typed scene sound requires exact trusted scene join/native producers')
            need(producers[selected[1]].get('kind')=='audio-intent' and 'run' not in producers[selected[1]],'scene sound global audio intent must be explicit source artifact')
        if mode==RUN.TYPED_STORY_NATIVE_MODE:
            from plan import story_scene_native_candidate as T
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(T.roles(kinds[i] for i in selected) and set(selected)==available,'exact native local scene job/metric input/rig sources required')
        if mode in (RUN.TYPED_STORY_JOBS_MODE,RUN.TYPED_STORY_JOIN_MODE,RUN.FINITE_FRACTURE_MODE):
            from world import finite_fracture as FF
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            expected={RUN.TYPED_STORY_JOBS_MODE:(RUN.TYPED_STORY_SCENE_MODE,),RUN.TYPED_STORY_JOIN_MODE:(RUN.TYPED_STORY_JOBS_MODE,),RUN.FINITE_FRACTURE_MODE:FF.ROLES}
            need(tuple(kinds[i] for i in selected)==tuple(expected[mode]) and set(selected)==available,'exact source-only diagnostic roster')
        if mode==getattr(RUN,'TYPED_STORY_SCENE_MODE','typed-story-scene-assembly'):
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(Counter(kinds[i] for i in selected)==Counter({'story-source':1,'story-reading':1}) and set(selected)==available,'exact typed source and independent reading input')
        if mode in RUN.PROP_ACTOR_SEMANTICS_MODES:
            from render import ordinary_prop_actor_semantics as AS
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};rec={i:(None,{'kind':k}) for i,k in kinds.items()};AS.grouped(rec,selected,mode);need(set(selected)==available,'exact selected current prop actor semantic roles')
        if mode in RUN.PROP_SCENE_MEDIA_MODES:
            from render import ordinary_prop_scene_media as PM,ordinary_prop_scene_bridge as SB
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};c=Counter(kinds[i] for i in selected);base=Counter({SB.ACQ:1,'ordinary-prop-render-candidate':1})
            ok=(c==base if mode in (PM.VISIBLE,PM.JOB) else c in (base+Counter({PM.JOB:1}),base+Counter({'ordinary-prop-amodal-proof':1})) if mode==PM.AMODAL else c==base+Counter({'plate':1,'background-plate-catalog':1}))
            need(ok and set(selected)==available,'exact current independent materialization sources')
        if mode in RUN.PROP_VISUAL_STORY_MODES:
            from collections import Counter
            from render import ordinary_prop_visual_story_review as VS
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};extra=available-set(selected)
            if mode==VS.JOB:
                VS.job_roles({i:(None,{'kind':k}) for i,k in kinds.items()},selected);need(Counter(kinds[i] for i in extra)==Counter({'ordinary-prop-actor-sequence-semantics':1}),'exact independent actor sequence guard')
            else:need(Counter(kinds[i] for i in selected)==Counter({VS.JOB:1,'ordinary-prop-render-candidate':1}) and not extra,'exact current independent reviewed candidate')
        if mode in RUN.PROP_SCENE_MODES:
            from render import ordinary_prop_scene_bridge as SB
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};rec={i:(None,{'kind':k}) for i,k in kinds.items()}
            SB.groups(rec,selected,mode);extra=available-set(selected);need((len(extra)==2 and {kinds[i] for i in extra}=={'ordinary-prop-actor-sequence-semantics','ordinary-prop-visual-story-review'}) if mode==SB.RENDERED else not extra,'exact distinct prop scene proof selection and sequence guard')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates]
            if mode!=SB.RENDERED:need(makes[0]['fps'] in rates,'native prop scene rate outside project')
        if mode==RUN.PROP_VISUAL_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(Counter(kinds[i] for i in selected)==Counter({'ordinary-prop-render-candidate':1,'motion':1,'shot-plan':1,'ordinary-prop-amodal-complete':1}) and set(selected)==available,'exact independent prop visual scope')
        if mode==RUN.NATIVE_OBLIGATION_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(Counter(kinds[i] for i in selected)==Counter({'plan-2':1,'motion':1,'xsheet':1,'picture-plan':1,'sound-plan':1}) and set(selected)==available,'exact native expected obligation input roster')
        if mode==RUN.NATIVE_PROP_FORCE_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(Counter(kinds[i] for i in selected)==Counter({'plan-2':1,'stage':1,'motion':1,'actor-state-tracks':1,'prop-continuity-production':1}) and set(selected)==available,'exact independent current native prop force ancestry')
        if mode in RUN.ORDINARY_PROP_AMODAL_MODES:
            from render import ordinary_prop_amodal as PA
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};c=Counter(kinds[i] for i in selected)
            base=Counter({'renderrequest':1,'prop-raster-request-set':1,'ordinary-prop-render-candidate':1,'ordinary-prop-render-readback':1,'environment-prop-rgba':1})
            if mode==PA.JOB:ok=c['panel']>0 and c==base+Counter({'panel':c['panel']})
            elif mode==PA.ACQ:ok=c==Counter({PA.JOB:1,PA.CAP:1})
            elif mode==PA.PROOF:ok=c==Counter({PA.JOB:1,PA.ACQ:1})
            else:ok=PA.complete_roles(c)
            need(ok and set(selected)==available,'exact independently authorized prop amodal and source input roster')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates]
            if mode!=PA.ALL:need(makes[0]['fps'] in rates,'native prop evidence rate not in project')
        if mode in RUN.ORDINARY_PROP_PROOF_MODES+RUN.ORDINARY_PROP_RUNTIME_MODES:
            from render import ordinary_prop_proof as PP,ordinary_prop_runtime as RT
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};c=Counter(kinds[i] for i in selected)
            base=['renderrequest','prop-raster-request-set','ordinary-prop-ledger']
            expect=base if mode==PP.SCENE else base+[PP.SCENE,'bloodshot-executable','bloodshot-runtime-observation'] if mode==RT.KIND else base+[PP.SCENE,RT.KIND] if mode==PP.CANDIDATE else base+[PP.SCENE,PP.CANDIDATE,'native-render-observer-capability']
            need(c==Counter(expect) and set(selected)==available,'exact current distinct prop runtime/scene/candidate/readback proof roster')
        if mode in (RUN.ORDINARY_PROP_RASTER_MODE,RUN.ORDINARY_PROP_LEDGER_MODE):
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};c=Counter(kinds[i] for i in selected)
            if mode==RUN.ORDINARY_PROP_RASTER_MODE:
                need(c==Counter({'renderrequest':1,'prop-raster-request-set':1,'environment-prop-rgba':1}) and set(selected)==available,'exact native prop request and independently source-approved prop paint')
                rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'native prop rate outside exact project')
            elif c['prop-layer-rgba']:
                need(c['renderrequest']==c['prop-raster-request-set']==1 and c['bloodshot-raster']>0 and c['prop-layer-rgba']>0 and set(c)=={'renderrequest','prop-raster-request-set','bloodshot-raster','prop-layer-rgba'} and set(selected)==available,'exact current base+prop raster ledger selected roles')
            else:
                # The empty case selects both independent work and layer scope.
                # The ledger replays every signed input and all clocks before use.
                need(profile=='ordinary-prop' and doc.get('fps')==[24,48,60]
                     and c['bloodshot-raster']>0 and set(selected)==available
                     and c==Counter({'renderrequest':1,'prop-raster-request-set':1,
                                     'bloodshot-raster':c['bloodshot-raster'],
                                     'prop-render-work':1,'prop-layer-scope':1}),
                     'empty roster requires current prop work and layer scope')
                parents={o['id']:by[n] for n in q['needs'] for o in out[n]}
                def exact(kind,mode,required):
                    i,=[i for i in selected if kinds[i]==kind]
                    s=parents[i]
                    need(not s.get('diagnostic') and RUN.coordinator_mode(s)==mode
                         and not s.get('guard_inputs') and len(s['inputs'])==len(required)
                         and set(s['inputs'])==set(required),'foreign empty prop '+kind)
                    return i
                rq,=[i for i in selected if kinds[i]=='renderrequest']
                work,=[i for i in selected if kinds[i]=='prop-render-work']
                need(RUN.coordinator_mode(parents[work])==RUN.PROP_RENDER_MODE
                     and rq in parents[work]['inputs'] and len(parents[work]['inputs'])==5
                     and not parents[work].get('diagnostic'),'exact empty prop work required')
                layer=exact('prop-layer-scope',RUN.PROP_LAYER_MODE,[rq,work])
                exact('prop-raster-request-set',RUN.PROP_RASTER_REQUEST_MODE,[rq,work,layer])
        if mode==RUN.PROP_RASTER_REQUEST_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(Counter(kinds[i] for i in selected)==Counter({'renderrequest':1,'prop-render-work':1,'prop-layer-scope':1}) and set(selected)==available,'exact current request/work/layer scope selected')
        if mode==RUN.PROP_LAYER_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(Counter(kinds[i] for i in selected)==Counter({'renderrequest':1,'prop-render-work':1}),'exact current prop render work and native request required')
        if mode==RUN.PROP_RENDER_MODE:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected)
            need(all(cnt.pop(k,0)==1 for k in ('renderrequest','background-layout','prop-continuity-production','stage','actor-state-tracks')) and set(cnt)<= {'environment-prop-rgba'},'exact current native prop world, approved scoped art and request roles required')
        if mode in (RUN.NATIVE_WSP_MODE,RUN.APPROVED_DIRECTIVES_MODE):
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected);guard=Counter(kinds[i] for i in available-set(selected))
            if mode==RUN.NATIVE_WSP_MODE:
                if RUN.TYPED_DIRECTIVE_MODE in cnt:
                    from studio import typed_directive_intake as I
                    need(len(selected)>=7 and kinds[selected[6]]==I.KIND and cnt[I.KIND]==1 and not guard,
                         'one direct world review required in the signed packet slot')
                    review=selected[6]
                    rest=selected[:6]+selected[7:]
                    need(review in by and RUN.coordinator_mode(by[review])==I.MODE
                         and by[review]['inputs']==rest and I.roles([kinds[i] for i in rest]),
                         'world review does not match original source and ordered evidence')
                else:
                    need(all(cnt[k]==1 for k in ('story-source','story-reading','plan-2','stage')) and cnt['motion']<=1 and cnt['data']>=2 and (not guard or (cnt['motion']==1 and guard==Counter({'grounded-turn-force-authority':1}))),'exact typed source/reading/plan/stage, raw target and signed packet plus claim evidence selected; optional current turn authority only for motion')
            else:need(cnt==Counter({'plan-2':1,'stage':1,'motion':1,'data':1,'world-source-evidence':1}) and guard==Counter({'approved-continuity-compile':1}),'exact reviewed raw directive and continuity guard roles')
        if mode==RUN.STATE_JOIN_MODE:
            from world import approved_native_state_join as NJ
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected)
            need(cnt.pop('skeleton',0)>0 and cnt==Counter(NJ.ROLES.values()) and set(selected)==available,'exact current approved independent native state join roles')
        if mode in RUN.NATIVE_APERTURE_MODES:
            from world import native_aperture as NAP
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};k=[kinds[i] for i in selected];expected=NAP.ROLE_REVIEW if mode==NAP.REVIEW else [NAP.REVIEW] if mode==NAP.AUTH else [NAP.AUTH]
            need(k==expected and set(selected)==available,'exact ordered independent finite hinge review/authority/native state')
        if mode==RUN.COUPLED_APERTURE_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};k=[kinds[i] for i in selected]
            need(k[:6]==['native-aperture-state','story-source','story-reading','plan-2','metric-layout','data'] and k[6:] and all(x=='skeleton' for x in k[6:]) and set(selected)==available,'exact current finite handle/source/native rig roles')
        if mode==RUN.APERTURE_ADAPTER_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};k=[kinds[i] for i in selected]
            need(k[:3]==['native-aperture-state','plan-2','metric-layout'] and k[3:] and all(x=='skeleton' for x in k[3:]) and set(selected)==available,'exact diagnostic partial solver source/layout/current aperture geometry and rig scope')
        if mode==RUN.APERTURE_MODE:
            from world import aperture_work as APW
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==APW.ROLES and set(selected)==available,'exact ordered independently reviewed source/plan/layout/author aperture candidate')
        if mode==RUN.PRECIP_RETENTION_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==['precipitation-model-qualification','data','data'] and set(selected)==available,'exact qualified receiver, material and independent review selected roster')
        if mode==RUN.QUAL_PRECIP_MODE:
            from finish import qualified_precipitation_work as QPW
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==QPW.ROLES and set(selected)==available,'exact ordered model/guide/picture qualified weather work roster')
        if mode in RUN.PRECIP_MODEL_MODES:
            from world import precipitation_model_qualification as PM
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected)
            if mode==PM.REQUEST:need(cnt.pop('skeleton',0)>0 and cnt==Counter(PM.BASE.values()) and set(selected)==available,'exact current finite model, source, wind, AIR and measured rig roster')
            else:need(cnt==Counter({PM.REQUEST:1,'data':2}) and set(selected)==available,'exact reviewed documentary precipitation model request/reference/packet')
        if mode in RUN.AIR_MODEL_MODES:
            from world import air_model_qualification as AQ
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected)
            if mode==AQ.REQUEST:need(cnt==Counter(AQ.ROLES.values()) and set(selected)==available,'exact current motion/material/field model request role roster')
            elif RUN.TYPED_AIR_MODE in cnt:
                from studio import typed_air_intake as I
                need(len(selected)>=4 and set(selected)==available and kinds[selected[1]]==I.KIND,
                     'exact private air review roster required')
                review,rest=selected[1],selected[:1]+selected[2:]
                need(review in by and RUN.coordinator_mode(by[review])==I.MODE
                     and by[review]['inputs']==rest and I.roles([kinds[i] for i in rest]),
                     'private air review differs from selected inputs')
            else:need(cnt[AQ.REQUEST]==1 and cnt['data']>=2 and set(cnt)=={AQ.REQUEST,'data'} and set(selected)==available,'exact model request plus independent raw signed calibration and reference docs')
        if mode in RUN.APPROVED_WIND_MODES:
            from world import approved_wind as AW
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected)
            need(cnt==Counter(AW.role_set(AW.KINDS[mode]).values()) and set(selected)==available,'exact approved wind source/transition evidence and predecessor selection required')
        if mode in RUN.APPROVED_WORLD_MODES:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected)
            want=Counter({'plan-2':1,'stage':1,'motion':1,'world-directives':1})
            if mode=='approved-air-spec':want['air-roster']=1
            need(cnt==want and set(selected)==available,'exact selected approved world, current native motion and current material roster roles')
        if mode in ('source-continuity-requirements','approved-source-continuity','approved-continuity-authoring','approved-continuity-compile'):
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected);guard=Counter(kinds[i] for i in available-set(selected))
            if mode=='source-continuity-requirements':need(cnt==Counter({'plan-2':1}) and guard in (Counter(),Counter({'approved-chapter-coverage':1})),'exact current plan and chapter-only current approved panel coverage guard')
            elif mode=='approved-source-continuity':need(cnt==Counter({'plan-2':1,'source-continuity-requirements':1}) and not guard,'exact current plan and approved symbolic requirements directly selected')
            elif mode=='approved-continuity-authoring':
                need(cnt==Counter({'plan-2':1,'stage':1,'approved-source-continuity':1,'data':1}),
                     'exact selected plan, stage, ledger and source required')
                if guard==Counter({RUN.TYPED_CONTINUITY_MODE:1}):
                    review, = available-set(selected)
                    need(review in by and RUN.coordinator_mode(by[review])==RUN.TYPED_CONTINUITY_MODE
                         and by[review]['inputs']==selected and 'src-continuity-author-review' not in by,
                         'private review must match the exact current author inputs')
                else:
                    need(guard==Counter(data=1),'one independent signed review guard required')
            else:need(cnt==Counter({'plan-2':1,'stage':1,'motion':1,'approved-source-continuity':1,'approved-continuity-authoring':1}) and guard in (Counter(),Counter({'grounded-turn-force-authority':1})),'exact current approved symbolic source, author and native plan/stage/motion; optional exact turn authority')
        if mode in RUN.NARRATION_MODES:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};guard=Counter(kinds[i] for i in available-set(selected))
            if mode=='narration-set':
                from narration import reviewed_coordinator as NR
                need(all(i in NR.STATIC_TOOL_GUARDS and kinds[i]=='data' for i in available-set(selected)),'only exact immutable source tool table guards permitted; not semantic guard')
            else:need(guard in (Counter(),Counter({'approved-chapter-coverage':1})),'exact chapter-only approved original coverage guard required')
        if mode in RUN.NORMALIZATION_MODES:
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};cnt=Counter(kinds[i] for i in selected)
            guards=Counter(kinds[i] for i in available-set(selected))
            if mode=='normalize-source':need(cnt in (Counter(data=1),Counter({'data':1,'chapter-source-record':1})) and not guards,'exact raw source/chapter context required')
            elif mode=='reader-work-orders':
                typed=Counter({'data':2,'story-source':1});chapter=typed+Counter({'chapter-source-record':1})
                need((cnt==typed and not guards) or (cnt==chapter and guards==Counter({'series-research-continuity':1})),'exact source, reader roster and chapter-only history guard required')
            elif mode=='normalize-reading':
                base=Counter({'data':6,'story-source':1})
                protocol=Counter({'data':5,'story-source':1,'reader-work-orders':1,'reader-reveal-set':1,'reader-reveal-register':1,'reader-reveal-comparison':1})
                need(cnt in (base,base+Counter({'reader-work-orders':1}),protocol) and not guards,'exact independently accountable reader roles and current native work order/protocol')
            else:
                base=Counter({'data':6,'story-source':1,'story-reading':1});native=base+Counter({'reader-work-orders':1});chapter=Counter({'chapter-source-record':1,'series-research':1})
                protocol=Counter({'data':5,'story-source':1,'story-reading':1,'reader-work-orders':1,'reader-reveal-set':1,'reader-reveal-register':1,'reader-reveal-comparison':1})
                need(cnt in (base,base+chapter+Counter({'series-research-continuity':1}),native,native+chapter+Counter({'series-research-continuity':1}),protocol,protocol+chapter+Counter({'series-research-continuity':1})) and not guards,'exact normalized source/reader, native work order/protocol, and current chapter history selected')
        if mode in RUN.READER_PROTOCOL_MODES:
            from studio import reader_commit_reveal as RC
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};k=[kinds[i] for i in selected]
            expected=['reader-work-orders','data','data'] if mode==RC.COMMIT_SET else [RC.COMMIT_SET,*['data']*4] if mode==RC.REVEAL_SET else [RC.REVEAL_SET]
            need(k==expected and set(selected)==available,'exact ordered addressed reader commitments/reveals and raw response scopes')
        if mode==RUN.CHAPTER_COVERAGE_MODE:
            from series import chapter_coverage_record as CC
            st0=dict(id=sid,department=dept,needs=q['needs'],inputs=selected,guard_inputs=sorted(available-set(selected)),run=['{py}',CC.WORKER,CC.MODE],makes=makes,diagnostic=True)
            CC.graph_scope(st0,list(by.values())+[st0],home,root)
        if mode==RUN.APPROVED_CHAPTER_COVERAGE_MODE:
            from series import approved_chapter_coverage as AC
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(Counter(kinds[i] for i in selected)==Counter(AC.ROLES.values()) and set(selected)==available,'exact current source, approved history, original plan and chapter research scope')
        if mode==RUN.SOURCE_INTEGRITY_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            need(len(roles)>=3 and roles[:2]==['data','data'] and all(k in ('panel','data') for k in roles[2:]) and set(selected)==available,'exact raw chapter package/replay spec/original evidence only')
        if mode==RUN.SERIES_CONTINUITY_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(len(selected) in (1,2) and all(kinds[i]=='series-research' for i in selected) and set(selected)==available,'exact current and optional immediate prior selected research, no guard alias')
        if mode==RUN.SERIES_RESEARCH_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(sorted(kinds[i] for i in selected)==['chapter-source-record','data'],'exact series research chapter source and package')
        if mode==RUN.NARRATOR_BODY_CANDIDATE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(sorted(kinds[i] for i in selected)==sorted(['plan-2','audio-intent','narration','reviewed-narration-timing']),'exact narrator body candidate source roles required')
        if mode==RUN.NARRATOR_BODY_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(sorted(kinds[i] for i in selected)==sorted(['plan-2','audio-intent','narration','reviewed-narration-timing','narrator-body-review']),'exact narrator source and independent body selected roles required')
        if mode in RUN.OPTICAL_MASTER_MODES:
            from film import optical_master as OM
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};OM.typed_roles([kinds[i] for i in selected],mode)
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'optical master rate outside project')
        if mode==RUN.FIXED_BACKEND_MODE:
            from render import backend_qualification as BQ
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};BQ.roles([kinds[i] for i in selected])
        if mode in (RUN.SHADOW_REQUEST_MODE,RUN.SOURCE_SHADOW_MODE):
            from render import source_shadow_request as SSR
            parents={o['id']:o for n in q['needs'] for o in out[n]}
            shape=lambda o: (o.get('fps'),o.get('shot'),o.get('frames'))
            kinds=[parents[j]['kind'] for j in selected]
            if mode==RUN.SHADOW_REQUEST_MODE or SSR.KIND in kinds:
                parents={o['id']:o for s in doc['stages'] if s['id'] in q['needs'] for o in s.get('makes',())}
                expected=SSR.BASE if mode==RUN.SHADOW_REQUEST_MODE else [*SSR.BASE,SSR.KIND]
                rates=doc.get('fps',24)
                need(kinds==expected and set(selected)==available==set(parents) and makes[0]['fps'] in (rates if isinstance(rates,list) else [rates])
                     and all(shape(parents[j])==shape(makes[0]) for j in selected[1:]),
                     'native source shadow needs exact matching depth and physical light clocks')
                if mode==RUN.SOURCE_SHADOW_MODE:
                    stage,=[s for s in doc['stages'] if s.get('makes')==[parents[selected[-1]]]]
                    need(stage.get('inputs')==list(selected[:-1]),'foreign shadow request inputs')
        if mode==RUN.SOURCE_SHADOW_MODE:
            from render import source_shadow_proof as S
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};S.roles([kinds[i] for i in selected])
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'source shadow rate outside project')
        if mode==RUN.OPTICAL_REFERENCE_REQUEST_MODE:
            from render import optical_calibrated_reference_request as RR
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};RR.source_roles([kinds[i] for i in selected]);need(set(selected)==available,'exact native calibrated reference selected sources, no semantic guards')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'native calibrated reference request rate outside project')
        if mode==RUN.OPTICAL_VIEW_REQUEST_MODE:
            from render import optical_calibrated_view_request as VR
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};VR.source_roles([kinds[i] for i in selected]);need(set(selected)==available,'exact native calibrated view selected sources, no semantic guards')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'native calibrated view request rate outside project')
        if mode==RUN.OPTICAL_CAMERA_REQUEST_MODE:
            from render import optical_calibrated_camera_request as CR
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};CR.source_roles([kinds[i] for i in selected]);need(set(selected)==available,'exact native calibrated camera selected sources, no semantic guards')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'native calibrated camera request rate outside project')
        if mode==RUN.OPTICAL_FRAME_REQUEST_MODE:
            from render import optical_frame_attestation_request as FR
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};FR.source_roles([kinds[i] for i in selected]);need(set(selected)==available,'exact native frame attestation selected sources, no semantic guards')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'native frame request rate outside project')
        if mode==RUN.OPTICAL_METRIC_REQUEST_MODE:
            from render import optical_metric_request as OMR
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};OMR.source_roles([kinds[i] for i in selected]);need(set(selected)==available,'exact scoped native metric request selected sources, no semantic guards')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'native metric request rate outside project')
        if mode==RUN.OPTICAL_LIGHT_REQUEST_MODE:
            from render import optical_light_request as OLR,optical_physical_light as L
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};L.roles([kinds[i] for i in selected]+[OLR.KIND]);need(set(selected)==available,'exact scoped current physical light request roles, no semantic guards')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'physical light request rate outside project')
        if mode==RUN.OPTICAL_LIGHT_MODE:
            from render import optical_physical_light as L
            kinds={o["id"]:o["kind"] for n in q["needs"] for o in out[n]};L.roles([kinds[i] for i in selected])
            rates=doc.get("fps",24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]["fps"] in rates,"physical-light rate outside project")
        if mode in RUN.OPTICAL_CALIBRATION_MODES:
            from render import optical_calibrated_acquisition as C
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};C.roles(mode,[kinds[i] for i in selected])
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates]
            need(makes[0]['fps'] in rates,'calibrated source rate outside project')
        if mode in RUN.OPTICAL_METRIC_MODES:
            from render import optical_metric_worker as M
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};M.roles(mode,[kinds[i] for i in selected])
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates]
            need('fps' not in makes[0] or makes[0]['fps'] in rates,'optical metric rate outside project')
        if mode in RUN.OPTICAL_PARTS_MODES:
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need('fps' not in makes[0] or makes[0]['fps'] in rates,'optical part evidence rate outside project')
            from render import optical_parts as OPART
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            if mode in (OPART.PLATE,OPART.VIDEO):
                from render import optical_auxiliary as AUX
                need(roles==AUX.roles(mode),'exact optical auxiliary selected roles')
            elif mode==OPART.MASK:need(roles==['renderrequest','bloodshotlayers',OPART.Q.EXECUTION,OPART.DELIVERY],'exact optical mask delivery roles required')
            else:OPART.part_roles(roles)
        if mode==RUN.OPTICAL_MOUTH_MODE:
            from studio import optical_profile as OPT
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(OPT.exact_roles('optical-mouth-coverage',[kinds[i] for i in selected],native=True),'exact current optical source/narration/part/rig and approved mouth roles')
        if mode==RUN.OPTICAL_FACE_HAND_MODE:
            from studio import optical_profile as OPT
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need(OPT.exact_roles('optical-face-hand-coverage',[kinds[i] for i in selected],native=True),'exact current optical part/native source and actor pack/rig roles')
        if mode in RUN.OPTICAL_REVIEW_MODES:
            from render import optical_review as OR
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need([kinds[i] for i in selected]==(OR.ROLES if mode==OR.REVIEW else OR.ADMISSION_ROLES),'exact approved-only optical review/admission roles')
        if mode in RUN.ORDINARY_AUX_MODES:
            from render import ordinary_auxiliary as OA
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};OA.role_set([kinds[i] for i in selected],mode)
        if mode in RUN.OPTICAL_PRODUCTION_MODES:
            from render import optical_production as OP
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            if mode==OP.SOURCE:OP.source_roles(roles)
            else:need(roles==(['renderrequest','bloodshotlayers',OP.N.KIND,'world-source-evidence',OP.DELIVERY] if mode==OP.RAW else ['renderrequest',OP.SOURCE,OP.IB.EXE_KIND,OP.BACKEND]),'exact approved optical source roles required')
        if mode==RUN.OPTICAL_QUALIFICATION_MODE:
            from render import optical_qualification as OQ
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need([kinds[i] for i in selected]==OQ.ROLES,'exact approved-only optical qualification roles required')
        if mode in RUN.OPTICAL_SUCCESSOR_MODES:
            from render import optical_successor as OSP
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            if mode=='optical-candidate':
                need(roles==['renderrequest',OSP.ERC.LEDGER,OSP.IB.EXE_KIND,OSP.KIND,'optical-backend-intent'],'exact optical candidate request/base/executable/provider required')
            elif mode==OSP.REVIEW:
                need(roles==[OSP.C.KIND,OSP.C.R.KIND,OSP.C.STYLE_PROOF,OSP.C.RECEIVER_PROOF,OSP.INTENT],'exact candidate, recipe, independent source proofs and pixel review intent required')
                rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'optical pixel review rate outside project')
            else:
                n=roles.count(OSP.C.KIND);z=roles.count(OSP.REVIEW);need(n>0 and n==z and roles==['renderrequest',OSP.ERC.LEDGER,OSP.IB.EXE_KIND]+[OSP.C.KIND]*n+[OSP.REVIEW]*z,'exact whole source ledger, executable, optical candidate and review roster required')
        if mode==RUN.OPTICAL_RASTER_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need([kinds[i] for i in selected]==['renderrequest','native-optical-recipe','native-optical-style-proof','native-optical-receiver-proof'],'exact request, optical recipe and two independent source proofs required')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'optical raster rate outside project')
        if mode in RUN.OPTICAL_PROOF_MODES:
            from render import native_optical_proof as NOP
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            need(roles[:2]==[NOP.R.KIND,NOP.INTENT] and all(k in ('panel','plate','production-cel','bloodshot-raster','environment-prop-rgba','depth-ranked-raster','environment-depth-ranked-raster') for k in roles[2:]) and selected[2:]==sorted(selected[2:]),'exact optical recipe, independent intent and ordered observed pictures required')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'optical proof rate outside project')
        if mode==RUN.OPTICAL_RECIPE_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need([kinds[i] for i in selected]==['renderrequest','native-effect-geometry','native-occlusion-observation','environment-rank-layer-plan'],'exact optical recipe request, geometry, NOC, receiver roles required')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'native optical recipe rate outside project')
        if mode in RUN.ENV_RANK_MEDIA:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            if mode=='environment-rank-raster':need(roles==['renderrequest','environment-rank-layer-plan'],'exact environment rank selected request and plan required')
            else:
                j=roles.count('environment-rank-layer-plan');k=roles.count('environment-depth-ranked-raster')
                need(j>0 and k>0 and roles==['renderrequest']+['environment-rank-layer-plan']*j+['environment-depth-ranked-raster']*k,'exact request, all environment plans then all individual rank rasters required')
        if mode in RUN.EFFECT_GEOMETRY_MODES:
            from finish import native_effect_geometry as NEG
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            need(len(roles)>2 and roles[:2]==[NEG.NW.KIND,NEG.INTENT if mode==NEG.STYLE else NEG.STYLE] and all(k in ('panel','data','world-source-evidence','asset-pack') for k in roles[2:]) and selected[2:]==sorted(selected[2:]),'exact effect work, style/intent and ordered source refs required')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'effect geometry/style rate outside project')
        if mode in RUN.PRECIP_MODES:
            from world import precipitation_coordinator as PP
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(PP.roles(mode,[kinds[i] for i in selected]),'exact selected precipitation role order required')
        if mode==RUN.EFFECT_WORK_MODE:
            from finish import native_effect_work as NEW
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};need([kinds[i] for i in selected] in NEW.ROLE_SETS,'exact native effect source role order required')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(makes[0]['fps'] in rates,'effect work rate outside project')
        if mode==RUN.ACTOR_SHADOW_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==['renderrequest','environment-frame-plan','native-guides'],'exact request/EFP/native guide order required')
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates]
            need(makes[0]['fps'] in rates,'actor shadow rate outside project')
        if mode==RUN.ENV_RANK_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            roles=[kinds[i] for i in selected]
            need(roles in (['renderrequest','environment-frame-plan','native-occlusion-observation','depth-ranked-layer-ledger'],['renderrequest','environment-frame-plan','native-occlusion-observation','depth-ranked-layer-ledger','static-shadow-receiver-design']),'exact selected request/EFP/NOC/DRC and optional shadow receiver required')
        if mode in RUN.ENVIRONMENT_MODES:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            roles=[kinds[i] for i in selected]
            if mode=='environment-frame-plan':need(roles in (['renderrequest','environment-surface-package'],['renderrequest','environment-surface-package','environment-light-design']),'exact ordered environment request, source package and optional light design required')
            else:need(roles[:2] in (['background-layout','environment-light-intent'],['background-layout','environment-light-authoring-request']) and len(roles)>2 and all(k in (('panel','data','world-source-evidence','story-source') if roles[1]=='environment-light-authoring-request' else ('panel','data','world-source-evidence')) for k in roles[2:]) and selected[2:]==sorted(selected[2:]),'light design needs selected layout, signed given intent and exact ordered source refs')
        if mode==RUN.TYPED_DIRECTIVE_MODE:
            from studio import typed_directive_intake as I
            need(I.dependencies(q['needs'],selected) and set(selected)==available
                 and all(len(out[n])==1 and out[n][0]['id']==i
                         for n,i in zip(q['needs'],selected,strict=True))
                 and I.roles([out[n][0]['kind'] for n in q['needs']])
                 and all(out[n][0].get('source') for n in q['needs'][5:])
                 and not any(o['kind']==I.KIND and by[n]['needs'][5]==q['needs'][5]
                             for n,items in out.items() for o in items),
                 'one private review required for the exact world or wind source and support')
        if mode==RUN.TYPED_AIR_MODE:
            from studio import typed_air_intake as I
            need(I.dependencies(q['needs'],selected) and set(selected)==available
                 and all(len(out[n])==1 and out[n][0]['id']==i
                         for n,i in zip(q['needs'],selected,strict=True))
                 and I.roles([out[n][0]['kind'] for n in q['needs']])
                 and all(out[n][0].get('source') for n in q['needs'][1:])
                 and not any(o['kind']==I.KIND
                             for n,items in out.items() for o in items),
                 'one private review required for the exact air input roster')
        if mode==RUN.TYPED_PROP_MODE:
            from studio import typed_prop_intake as I
            need(I.dependencies(q['needs'],selected) and set(selected)==available
                 and all(len(out[n])==1 and out[n][0]['id']==i
                         for n,i in zip(q['needs'],selected,strict=True))
                 and I.roles([out[n][0]['kind'] for n in q['needs']])
                 and all(not out[n][0].get('source') for n in q['needs'])
                 and not any(o['kind']==I.KIND
                             for n,items in out.items() for o in items),
                 'one private review required for the exact prop input roster')
        if mode==RUN.TYPED_CONTINUITY_MODE:
            from studio import typed_continuity_intake as I
            need(q['needs']==selected[:3]+['src-continuity-author-source'] and len(selected)==4
                 and all(len(out[n])==1 and out[n][0]['id']==i and out[n][0]['kind']==k
                         for n,i,k in zip(q['needs'],selected,I.KINDS,strict=True))
                 and out[q['needs'][-1]][0].get('source')
                 and not any(o['kind']==I.KIND for items in out.values() for o in items)
                 and 'src-continuity-author-review' not in by,
                 'one private review over the original continuity source, ledger, stage and plan required')
        if mode==RUN.TYPED_POSE_INTAKE_MODE:
            from studio import typed_pose_intake as I
            need(list(q['needs'])==list(selected) and len(selected)==3
                 and all(len(out[n])==1 and out[n][0]['id']==n and out[n][0]['kind']==k
                         for n,k in zip(selected,I.KINDS)), 'exact observer, layer and picture producers required')
        if mode==RUN.RANK_PROVIDER_MODE:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need([kinds[i] for i in selected]==['renderrequest','depth-ranked-layer-ledger','bloodshot-executable'],'rank provider exact selected request, ranked ledger, executable order required')
        if mode in ('intent','master'):
            rates=doc.get('fps',24);rates=rates if isinstance(rates,list) else [rates]
            need(makes[0]['fps'] in rates,'requested output rate outside project scope')
        st=dict(id=sid,department=dept,needs=list(q['needs']),inputs=list(selected),guard_inputs=sorted(available-set(selected)),run=['{py}',worker,'plan' if mode=='local-sfx-plan' else 'build' if mode in ('reviewed-sfx-binding',RUN.NARRATOR_BODY_MODE) else 'candidate' if mode==RUN.NARRATOR_BODY_CANDIDATE else mode],makes=makes,retries=0)
        if mode in ('terminal-diagnostic-stage','terminal-route-proposal','terminal-route-proof'):
            i=q['params']['output_id'];directory='{stage}/'+i
            if mode=='terminal-diagnostic-stage':
                plan=next(j for j in selected if kinds[j]=='plan-2');layout=next(j for j in selected if kinds[j]=='metric-layout')
                st['run']=['{py}',worker,'--inputs','{inputs}','--mode','stage','--plan',plan,'--layout',layout,'--output',directory,'--diagnostic']
            else:st['run']=['{py}',worker,'--mode','proposal' if mode=='terminal-route-proposal' else 'proof','--inputs','{inputs}','--output',directory,'--diagnostic']
            st['diagnostic']=True
        if mode in (RUN.GROUND_TURN_FORCE_MODES[0],RUN.SEAT_FORCE_MODE,RUN.ELEVATED_FORCE_MODE):st['diagnostic']=True
        if mode in ('seat-diagnostic-stage','seat-diagnostic-motion'):
            k='stage' if mode=='seat-diagnostic-stage' else 'motion';directory='{stage}/'+q['params']['output_id']
            plan=next(i for i in selected if kinds[i]=='plan-2');layout=next(i for i in selected if kinds[i]=='metric-layout')
            st['run']=['{py}',worker,'--inputs','{inputs}','--mode',k,'--plan',plan,'--layout',layout,'--output',directory,'--diagnostic']
            if k=='motion':
                stage=next(i for i in selected if kinds[i]=='stage');model=next(i for i in selected if kinds[i]=='data');rig=next(iter(q['params']['rig_bindings'].items()))
                st['run']+=['--stage',stage,'--model',model,'--skeleton',rig[0]+'='+rig[1]]
            st['diagnostic']=True
        if mode in ('grounded-turn-proof','seat-cycle-proof','head-action-proof','hand-wave-proof','standing-bow-proof','hand-point-proof','passive-support-proof','elevated-step-proof'):
            st['run']=['{py}',worker,'--inputs','{inputs}','--output','{stage}/'+q['params']['output_id'],'--diagnostic'];st['diagnostic']=True
        if mode=='precipitation-contact-budget':
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};roles=[kinds[i] for i in selected]
            need(roles.count('skeleton')>=1 and sorted(x for x in roles if x!='skeleton')==sorted(['story-source','story-reading','plan-2','motion','wind-source','wind-contract','wind-pin','wind-field','precipitation-spec','precipitation-tracks','precipitation-exposure','stage']),'exact selected source/native collector geometry roles')
            st['run']=['{py}',worker,'--inputs','{inputs}','--output','{stage}','--diagnostic'];st['diagnostic']=True
        if mode=='source-ambient-response':
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            need(sorted(kinds[i] for i in selected)==sorted(['story-source','story-reading','plan-2','motion','air-spec','air-tracks','wind-source','wind-contract','wind-pin','data']),'exact selected source/native wind/ambient request roles')
            st['run']=['{py}',worker,'--inputs','{inputs}','--output','{stage}','--diagnostic'];st['diagnostic']=True
        from finish import native_picture_record as NP
        if mode in NP.MODES:
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};g=[kinds[i] for i in available-set(selected)]
            need(NP.roles(mode,[kinds[i] for i in selected]) and (not g if mode==NP.MODES[0] else bool(g) and set(g)=={'articulation'} and len(g)==sum(kinds[i]=='skeleton' for i in selected)),'exact native exposure or picture/skeleton selected and articulation guard scope')
            st['run']=['{py}',worker,'--mode',mode,'--inputs','{inputs}','--output','{stage}']+(['--output-id',makes[0]['id']] if q['params'].get('scoped') else [])
        if mode=='sound-plan':
            from studio import chapter_sound_requests as sound
            st['run']=sound.sound_plan_command(st,out)
        if mode=='shot-plan':
            from collections import Counter
            from finish import local_audio_scope as LA
            from motion import grounded_turn_force_authority as GTRF
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            cnt=Counter(kinds[i] for i in selected);guard=Counter(kinds[i] for i in available-set(selected))
            intent=[k for k in ('audio-intent',*sorted(LA.KINDS)) if cnt[k]]
            # This ordinary snapshot compiler supports exact effects-only
            # local scope (and legacy explicit wordless intent); any actual
            # global narration archive still requires its dedicated source
            # worker and exact actual reader gate. No arbitrary raw audio.
            need(len(intent)==1 and cnt==Counter({'plan-2':1,'stage':1,'motion':1,intent[0]:1}) and set(guard)<={GTRF.KIND} and sum(guard.values())<=1,'exact selected source-local shot plan/stage/motion/effects intent required; only exact turn qualification guard permitted')
            st['run']=['{py}',worker,'--inputs','{inputs}','--output','{stage}']+(['--output-id',makes[0]['id']] if q['params'].get('scoped') else [])
        if mode in NATIVE_TRACK_MODES:
            from collections import Counter
            from world import air_model_qualification as AQ
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]}
            cnt=Counter(kinds[i] for i in selected);guard=Counter(kinds[i] for i in available-set(selected))
            if mode=='actor-visibility':
                n=cnt.pop('skeleton',0)
                need(n>0 and cnt==Counter({'motion':1,'camera':1}) and guard==Counter({'articulation':n}),'exact native visibility motion/camera, same-count selected skeletons and articulation-only guards required')
            else:
                expect={'plan-2':1,'stage':1,'motion':1,'actor-state-plan':1,'actor-visibility':1} if mode=='actor-state-tracks' else {'motion':1,'stage':1,'air-roster':1,'air-spec':1,AQ.KIND:1}
                need(cnt==Counter(expect) and not guard,'exact selected current native tracks role roster; no semantic guard aliases')
            _,lane,_=NATIVE_TRACK_MODES[mode]
            st['run']=['{py}',worker,'--inputs','{inputs}']+(['--mode',lane] if lane else [])+['--output','{stage}']+(['--output-id',makes[0]['id']] if q['params'].get('scoped') else [])
            if mode!='actor-visibility':st.pop('guard_inputs',None)
            else:need(RUN.articulation_guard_worker(st)=='visibility','exact guarded native visibility declaration')
        if mode=='prop-continuity-production':
            from world import prop_production as PPP
            from collections import Counter
            kinds={o['id']:o['kind'] for n in q['needs'] for o in out[n]};counts=Counter(kinds[i] for i in selected)
            if RUN.TYPED_PROP_MODE in counts:
                from studio import typed_prop_intake as I
                need(len(selected)==12 and set(selected)==available and kinds[selected[11]]==I.KIND,
                     'exact private prop review roster required')
                review,rest=selected[11],selected[:11]
                need(review in by and RUN.coordinator_mode(by[review])==I.MODE
                     and by[review]['inputs']==rest and I.roles([kinds[i] for i in rest]),
                     'private prop review differs from selected inputs')
            else:
                need(all(counts.pop(kind,0)==1 for kind in PPP.ROLES.values()) and counts.get('data',0)>=1 and set(counts)<={'data','asset-pack','environment-prop-rgba'} and set(selected)==available,'exact selected native roles and supplied review/calibration/art required')
            st['run']=['{py}',worker,'--inputs','{inputs}','--output','{stage}']+(['--output-id',makes[0]['id']] if q['params'].get('scoped') else [])

        if mode==RUN.SEMANTIC_REVIEW_MODE:
            need(roles==['film'],'exact selected film for independent review roster');st['diagnostic']=True
        if mode in (RUN.SOURCE_WEATHER_WORK_MODE,RUN.CHAPTER_LOCAL_AUDIO_WORK_MODE,RUN.CHAPTER_GLOBAL_AUDIO_WORK_MODE,RUN.CHAPTER_COVERAGE_MODE,RUN.CHAPTER_ENVIRONMENT_MODE,RUN.CHAPTER_LOCAL_SCOPE_MODE,RUN.SCENE_FINISHING_WORK_MODE,RUN.SCENE_GLOBAL_DEPARTMENT_JOIN_MODE,RUN.SCENE_ENVIRONMENT_ROSTER_MODE,RUN.SCENE_GLOBAL_PHYSICAL_WORK_MODE,RUN.SCENE_GLOBAL_ACTOR_WORK_MODE,RUN.SCENE_RUNTIME_CALIBRATION_MODE,RUN.SCENE_RUNTIME_ACOUSTIC_WORK_MODE,RUN.SCENE_DEPARTMENT_JOIN_MODE,RUN.SCENE_ACTOR_VIEW_WORK_MODE,RUN.SCENE_RUNTIME_PHYSICAL_MODE,RUN.SCENE_ACTOR_DRAWING_WORK_MODE,RUN.SCENE_ENVIRONMENT_VIEW_MODE,RUN.SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE,RUN.SCENE_RUNTIME_SOUND_ROSTER_MODE,RUN.SCENE_RUNTIME_SOUND_MODE,RUN.SCENE_ENVIRONMENT_MODE,RUN.SCENE_RUNTIME_CAMERA_MODE,RUN.SCENE_RUNTIME_MOTION_MODE,RUN.POPULATION_MODE,RUN.RENDERER_ADVICE_MODE,RUN.DEPARTMENT_ROSTER_MODE,RUN.WORLD_GEOMETRY_ROLE_MODE,RUN.FINITE_OCCLUSION_MODE,RUN.TYPED_STORY_JOBS_MODE,RUN.TYPED_STORY_JOIN_MODE,RUN.TYPED_STORY_SOUND_MODE,RUN.SCENE_NARRATION_MODE,RUN.SCENE_NARRATION_PRE_NATIVE_MODE,RUN.SCENE_NARRATION_REVIEW_MODE,RUN.SCENE_LOCAL_NARRATION_MODE,RUN.TYPED_STORY_NATIVE_MODE,RUN.TYPED_STORY_ASSET_MODE,RUN.BACKGROUND_SEED_MODE,RUN.FINITE_FRACTURE_MODE,getattr(RUN,'TYPED_STORY_SCENE_MODE','typed-story-scene-assembly')):st['diagnostic']=True
        if mode not in RUN.CONTINUITY_APPROVED_MODES and mode in (RUN.GROUND_JUMP_DIAG_MODE,RUN.GROUND_JUMP_FORCE_MODES[2])+RUN.PRECIP_MODES+RUN.PERFORMANCE_MODES+RUN.CONTINUITY_MODES+RUN.RANK_MODES+RUN.PRIVATE_SOURCE_READ_MODES+(RUN.NARRATOR_BODY_MODE,RUN.RANK_PROVIDER_MODE,'sound-procurement','sound-delivery-credit-work',RUN.DUCK_MODE,RUN.QUAL_PRECIP_MODE,RUN.PRECIP_RETENTION_MODE,RUN.SOURCE_INTEGRITY_MODE,RUN.APERTURE_MODE,RUN.APERTURE_ADAPTER_MODE,RUN.COUPLED_APERTURE_MODE,'environment-frame-plan',RUN.ENV_RANK_MODE,RUN.ACTOR_SHADOW_MODE,RUN.EFFECT_WORK_MODE)+RUN.EFFECT_GEOMETRY_MODES:st['diagnostic']=True
        legacy=mode in (*NP.MODES,'sound-plan','shot-plan','prop-continuity-production','source-ambient-response','precipitation-contact-budget','terminal-diagnostic-stage','terminal-route-proposal','terminal-route-proof','grounded-turn-proof','head-action-proof','hand-wave-proof','standing-bow-proof','hand-point-proof','passive-support-proof','elevated-step-proof','seat-cycle-proof','seat-diagnostic-stage','seat-diagnostic-motion')
        if mode in (NP.MODES[0], 'shot-plan', 'actor-state-tracks', 'air-tracks',
                    'prop-continuity-production') and set(selected)==available:
            # Only whole-roster CLIs without omitted siblings can rely
            # on the runner's default all-input selection.
            st.pop('inputs')
        if legacy and mode not in (NP.MODES[1],'sound-plan'):
            # These exact CLI workers use selected inputs plus naturally
            # checked omitted siblings; explicit coordinator guard declarations
            # are not a privilege of legacy commands.
            st.pop('guard_inputs',None)
        need(RUN.coordinator_mode(st)==(None if legacy or mode in NATIVE_TRACK_MODES else mode),'declaration does not match actual trusted runner')
        if mode==RUN.PROVIDER_REQUEST_MODE:
            from studio import provider_request_stage as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_POSITION_MODE:
            from studio import provider_position as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_PREFLIGHT_MODE:
            from studio import provider_preflight_stage as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_READINESS_MODE:
            from studio import provider_readiness_stage as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_ELIGIBILITY_MODE:
            from finish import art_execution as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_START_MODE:
            from studio import art_executor_runtime as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_TERMINAL_MODE:
            from studio import provider_terminal_stage as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_SETTLEMENT_MODE:
            from studio import provider_settlement_stage as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_ATTEST_MODE:
            from studio import provider_attestation as V
            V.validate_inputs(st,doc['stages'],selected,home)
        if mode==RUN.PROVIDER_TOOL_MODE:
            from studio import provider_tool_validation as V
            V.validate_inputs(st,doc['stages'],selected,home)
        doc['stages'].append(st)
        by[sid]=st;out[sid]=PC.source_outputs(st,home,policy,root)
        kinds_present.update(x['kind'] for x in out[sid])
    # Full output-ID/path-prefix collision checks, selected/guard structure,
    # exact worker scope and profile/fence all remain mandatory. No partially
    # invalid graph is returned or written, regardless of batch size.
    need(not OPT.profile_issues(doc),'mixed production render profile')
    PC.project_structure(doc,policy,root,home)
    return dict(format=RULES,status='UNEXECUTED_PRODUCTION_DECLARATIONS',project=doc,media_authorized=False,release_authorized=False,requests=len(requests))

def write_project(project_file,project_sha,request_file,request_sha,output_file):
    """Write only a newly named JSON project, bound to explicit input bytes."""
    from motion import worker as W
    a=Path(project_file).resolve(strict=True);b=Path(request_file).resolve(strict=True);c=Path(output_file).absolute()
    need(a.parent==b.parent==c.parent and c.resolve()==c and c.suffix=='.json' and c not in (a,b) and not c.exists(),'new JSON project must be in the same exact project folder')
    x=a.read_bytes();y=b.read_bytes()
    need(W.sha(x)==project_sha and W.sha(y)==request_sha,'project/request bytes changed since approval of declaration scope')
    q=W.exact_json(y,'department requests')
    need(type(q) is dict and set(q) in ({'format','requests'},{'format','requests','render_mode'}) and q['format']==RULES,'wrong exact request bundle')
    r=extend(W.exact_json(x,'project graph'),q['requests'],a.parent,render_mode=q.get('render_mode'))
    payload=W.canon(r['project'])+b'\n'
    created=False
    try:
        with c.open('xb') as f:f.write(payload);created=True
        RUN.load(c,None)
        need(a.read_bytes()==x and b.read_bytes()==y,'source graph or requests changed during declaration')
    except BaseException:
        if created and c.is_file() and not c.is_symlink() and c.read_bytes()==payload:c.unlink()
        raise
    return dict(format=RULES,status=r['status'],project_path=str(c),project_sha256=W.sha(payload),requests=r['requests'],media_authorized=False,release_authorized=False)
def main(argv=None):
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',required=True);p.add_argument('--project-sha256',required=True);p.add_argument('--requests',required=True);p.add_argument('--requests-sha256',required=True);p.add_argument('--output',required=True)
    n=p.parse_args(argv)
    try:
        print(json.dumps(write_project(n.project,n.project_sha256,n.requests,n.requests_sha256,n.output),indent=1));return 0
    except (ValueError,TypeError,KeyError,OSError,RUN.Invalid) as e:print('REFUSED:',str(e)[:500],file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
