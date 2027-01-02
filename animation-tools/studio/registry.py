"""THE RULE REGISTRY: one list of every rule the studio can judge by, and what each one is missing.

Two sources. (1) Gate modules that export REGISTRY (FOUNDATION.md, "Rule registration") are found and read. (2) Rules written before that
contract are in the LEGACY table below. A legacy row states purpose, limit, tests and checker; it never states whether the rule is wired.

`wired` is worked out from the code each time: starting at the functions in gateset.ROUTES (only for gates the policy requires and does not
mark not-built) and at run.run, every function they reach is followed. A checker that is not reached is not wired, whatever anybody says.

That a test is written down, or that a checker can be reached, is not proof that either ever ran. A RECEIPT is: run_suites() runs a suite and writes
down which of its tests ran and how each ended, tied to the digest of the suite and of every checker, each with everything it imports or opens by
name. Change any of those files and the receipt no longer holds. A rule whose control or fault case has no receipt that holds is NOT RUN, and blocks.

    python3 studio/registry.py                    the gaps, counted and listed (exit 1 while there are any)
    python3 studio/registry.py --json             the whole registry
    python3 studio/registry.py --run [NAME ...]   run these suites (all of SUITES by default) and write their receipts to out/receipts
    python3 studio/registry.py --keep-logs --run [NAME ...]   also retain exact captured stdout + newline + stderr locally

What this does not prove: that a test which ran really exercises its rule (a person still reads the tests), or that a receipt was not typed by hand:
receipts are plain files, and whoever can write into out/receipts can forge one. In a real project the runner's own record of the gates it ran
in this process is asked for as well (obligations.findings_from_run)."""
import ast, bisect, dis, hashlib, io, importlib, importlib.util, json, os, platform, re, subprocess, sys, types
from pathlib import Path
from functools import lru_cache
R = Path(__file__).resolve().parent.parent
VERSION = 'registry-2'
RECEIPTS = R / 'out' / 'receipts'
SKIP = {'out', 'archive', 'audit', 'projects', 'regress', '__pycache__', '.store'}

FIELDS = ('id', 'family', 'purpose', 'applies_to', 'inputs', 'unit', 'tolerance', 'tolerance_source', 'department', 'severity', 'controls', 'faults')

# What a rule can apply to. obligations.py makes the entities; this is the shared vocabulary for `applies_to`.
KINDS = {
    'story': ['beat', 'panel', 'action', 'dialogue', 'narration'],
    'people': ['character', 'body-part', 'joint', 'finger', 'facial-feature', 'physical-state', 'narrative-state'],
    'things': ['costume', 'accessory', 'prop', 'weapon', 'material', 'attachment'],
    'world': ['environment', 'terrain', 'weather', 'light', 'shadow', 'wind', 'particles', 'effect'],
    'relations': ['contact', 'collision', 'support', 'force', 'reaction'],
    'camera': ['camera-position', 'camera-move', 'lens', 'eyeline', 'screen-direction', 'composition', 'cut'],
    'drawing': ['key-pose', 'breakdown', 'inbetween', 'exposure'],
    'edit': ['asset', 'layer', 'frame', 'shot', 'transition', 'sound-cue', 'export'],
}
ALL_KINDS = {k for group in KINDS.values() for k in group}
STUDIO = 'studio'                                       # applies_to for a rule about the studio's own records, not about anything in a film
# Exact current source-runtime emitters. Multiple gate roles may share one
# checker file/function, but a finding of one role cannot qualify another.
# Rule coverage still requires genuine current regression receipt evidence.
SCENE_SOURCE_EMITTERS={
    'chapter-scene-runtime-plan-review/chapter-runtime-plan-review-data':('motion/chapter_scene_runtime.py',('CSRT-01',)),
    'approved-chapter-scene-runtime-plan/chapter-runtime-plan':('motion/chapter_scene_runtime.py',('CSRT-02',)),
    'approved-chapter-scene-runtime-stage/chapter-runtime-stage':('motion/chapter_scene_runtime.py',('CSRT-03',)),
    'chapter-scene-local-metric-review/chapter-local-metric-review-data':('motion/chapter_scene_local_metric.py',('CILR-01',)),
    'approved-chapter-scene-local-metric-return/chapter-local-metric-return':('motion/chapter_scene_local_metric.py',('CILR-02',)),
    'chapter-scene-local-metric-work-orders/chapter-intrinsic-metric-work':('plan/chapter_scene_intrinsic_metric_work.py',('CILM-01',)),
    'film/continuity':('film/finished_review.py',('FIN-CONT',)),
    'film/audiovisual-review':('film/finished_review.py',('FIN-AV',)),
    'chapter-scene-narration-timing-request/chapter-narration-timing-request':('narration/chapter_scene_narration_record.py',('CNTR-01',)),
    'approved-chapter-scene-narration-timing/chapter-narration-timing':('narration/chapter_scene_narration_record.py',('CNTR-02',)),
    'approved-global-narrator-request/global-narrator-request':('narration/global_narrator_production.py',('GNR-01',)),
    'approved-global-original-narrator/global-original-narrator':('narration/global_narrator_production.py',('GNR-02',)),
    'approved-chapter-local-audio-intent/chapter-local-audio-intent':('finish/chapter_local_audio_intent.py',('CLAI-01',)),
    'chapter-local-audio-work/chapter-local-audio-work':('finish/chapter_local_audio_work.py',('CLAW-01','CLAW-02')),
    'chapter-global-audio-work/chapter-global-audio-work':('finish/chapter_global_audio_work.py',('CGAW-01','CGAW-02')),
    'approved-chapter-scene-completion/chapter-scene-completion':('studio/chapter_scene_completion.py',('CSCO-01',)),
    'approved-chapter-global-state-admission/chapter-global-state-admission':('world/chapter_global_state_admission.py',('CGSA-01','CGSA-02')),
    'approved-chapter-global-source-scope/chapter-global-source-scope':('studio/chapter_global_source_scope.py',('CGSS-01',)),
    'approved-scene-global-state-admission/global-state-admission':('world/scene_global_state_admission.py',('SGSA-01','SGSA-02')),
    'approved-scene-global-final-playback-review/global-final-playback-review':('film/scene_global_final_review.py',('TSGF-01',)),
    'approved-scene-global-final-playback-complete/global-final-playback-complete':('film/scene_global_final_review.py',('TSGF-02',)),
    'approved-scene-global-mux-admission/global-av-mux-admission':('film/scene_global_mux.py',('GMUX-01',)),
    'approved-scene-global-mux-output/global-av-mux-output':('film/scene_global_mux.py',('GMUX-02',)),
    'approved-scene-global-mux-decoded/global-av-mux-decoded':('film/scene_global_mux.py',('GMUX-03',)),
    'approved-scene-global-audio-admission/global-audio-admission':('finish/scene_global_audio_production.py',('GAA-01',)),
    'approved-scene-global-audio-pcm/global-audio-pcm':('finish/scene_global_audio_mix.py',('GAM-01',)),
    'approved-scene-global-audio-master/global-audio-master':('finish/scene_global_audio_mix.py',('GAM-02',)),
    'scene-global-visual-clip/global-visual-clip':('film/scene_global_visual_master.py',('TSGVC-01',)),
    'approved-scene-global-visual-master/global-visual-master':('film/scene_global_visual_master.py',('TSGVM-01',)),
    'approved-scene-global-visual-review/global-visual-review':('film/scene_global_visual_review.py',('TSGVR-01',)),
    'approved-scene-global-visual-admission/global-visual-admission':('film/scene_global_visual_admission.py',('TSGVA-01',)),
    'typed-scene-global-audio-assembly/scene-global-audio-assembly':('finish/scene_global_audio_assembly.py',('TSGAA-01','TSGAA-02')),
    'approved-scene-local-effects-master/scene-local-effects-master':('finish/scene_local_effects_master.py',('TSLEM-01',)),
    'approved-scene-local-audio-intent/scene-local-audio-intent':('finish/scene_local_audio_intent.py',('TSLAI-01',)),
    'typed-scene-local-finishing-work/scene-finishing-work':('finish/scene_finishing_work.py',('TSFW-01','TSFW-02')),
    'chapter-environment-documentary-review/chapter-env-documentary-review':('world/chapter_environment_intrinsic.py',('CEI-01',)),
    'approved-chapter-environment-documentary-binding/chapter-env-documentary-binding':('world/chapter_environment_intrinsic.py',('CEI-02',)),
    'chapter-scene-prop-geometry-review/chapter-prop-intrinsic-review':('world/chapter_scene_prop_intrinsic.py',('CSPI-01',)),
    'approved-chapter-scene-prop-intrinsic-binding/chapter-prop-intrinsic-binding':('world/chapter_scene_prop_intrinsic.py',('CSPI-02',)),
    'chapter-scene-actor-intrinsic-review/chapter-actor-intrinsic-review':('assets/chapter_scene_actor_intrinsic.py',('CSAI-01',)),
    'approved-chapter-scene-actor-intrinsic-binding/chapter-actor-intrinsic-binding':('assets/chapter_scene_actor_intrinsic.py',('CSAI-02',)),
    'chapter-scene-design-dispatch-request/chapter-scene-design-request':('assets/chapter_scene_design_dispatch.py',('CSD-01',)),
    'source-weather-work-orders/source-weather-work-orders':('world/source_weather_work.py',('SCWW-01','SCWW-02')),
    'chapter-local-environment-work/chapter-local-environment-work':('world/chapter_environment_scope.py',('CLEW-01','CLEW-02')),
    'chapter-local-metric-scope/chapter-local-metric-scope':('plan/chapter_scene_metric_scope.py',('CLMS-01','CLMS-02')),
    'chapter-scene-asset-source-authority/chapter-scene-source-context':('series/chapter_scene_asset_source.py',('CSAS-01',)),
    'chapter-scene-design-work-orders/chapter-scene-design-work':('series/chapter_scene_asset_source.py',('CSAS-02',)),
    'typed-story-global-physical-work-roster/global-physical-work':('motion/scene_global_physical_work.py',('TSGP-01','TSGP-02')),
    'typed-scene-global-department-join/global-department-join':('studio/scene_global_department_join.py',('TSGD-01','TSGD-02')),
    'typed-scene-global-actor-work-roster/global-actor-work':('assets/scene_actor_global_work.py',('TSAG-01','TSAG-02')),
    'typed-scene-local-environment-roster/scene-environment-roster':('world/scene_environment_roster.py',('TSER-01','TSER-02')),
    'typed-scene-runtime-camera-world-candidate/runtime-camera-world-candidate':('motion/scene_runtime_camera.py',('TSCW-01','TSCW-02')),
    'typed-scene-runtime-acoustic-work/runtime-acoustic-work':('finish/scene_runtime_acoustic_work.py',('TSRAW-01','TSRAW-02')),
    'typed-scene-runtime-sound-roster/runtime-sound-roster':('finish/scene_runtime_sound_roster.py',('TSRSR-01','TSRSR-02')),
    'typed-scene-runtime-sound-work/runtime-sound-work':('finish/scene_runtime_sound.py',('TSRS-01','TSRS-02')),
    'typed-scene-runtime-actor-view-work/actor-view-work':('assets/scene_actor_view_work.py',('TSAV-01','TSAV-02')),
    'typed-scene-runtime-actor-drawing-work/actor-drawing-work':('assets/scene_actor_drawing_work.py',('TSAW-01','TSAW-02')),
    'typed-scene-runtime-department-join/runtime-department-join':('studio/scene_department_join.py',('TSDJ-01','TSDJ-02')),
    'typed-scene-runtime-physical-calibration-candidate/runtime-physical-calibration':('motion/scene_runtime_physical_intake.py',('TSRC-01','TSRC-02')),
    'typed-scene-runtime-physical-work-order/runtime-physical-work':('motion/scene_runtime_physical_work.py',('TSRP-01','TSRP-02')),
    'typed-scene-runtime-motion-candidate/runtime-motion-candidate':('motion/scene_runtime_motion.py',('TSRM-01','TSRM-02')),
    'typed-scene-runtime-plan-review/runtime-plan-review-data':('motion/scene_runtime.py',('TSRT-01',)),
    'approved-typed-scene-runtime-plan/runtime-plan':('motion/scene_runtime.py',('TSRT-02',)),
    'approved-typed-scene-runtime-stage/runtime-stage':('motion/scene_runtime.py',('TSRT-03',)),
    'typed-scene-local-environment-view-work/scene-environment-view-work':('world/scene_environment_views.py',('TSVE-01','TSVE-02')),
    'typed-scene-local-environment-input/scene-environment-input':('world/scene_environment_input.py',('TSLE-01','TSLE-02')),
    'typed-scene-local-metric-review/local-metric-review-data':('motion/scene_local_metric.py',('TSLR-01',)),
    'approved-typed-scene-local-metric-return/local-metric-return':('motion/scene_local_metric.py',('TSLR-02',)),
    'typed-scene-performance-asset-work-orders/performance-asset-work':('assets/scene_performance_work.py',('TSPA-01',)),
    'typed-scene-local-metric-work-orders/local-metric-work':('plan/scene_metric_work.py',('TSLM-01',)),
    'approved-typed-scene-intrinsic-asset-binding/intrinsic-asset-binding':('plan/scene_intrinsic_binding.py',('TSAI-COMBINED-01',)),
    'typed-scene-prop-geometry-review/intrinsic-source-data':('world/scene_prop_intrinsic.py',('TSPI-01',)),
    'approved-typed-scene-prop-intrinsic-binding/intrinsic-source-binding':('world/scene_prop_intrinsic.py',('TSPI-02',)),
    'approved-chapter-scene-ordinary-actor-binding/chapter-ordinary-local-actor-binding':('assets/chapter_scene_ordinary_actor_binding.py',('CSOA-01',)),
    'approved-scene-ordinary-actor-binding/ordinary-local-actor-binding':('assets/scene_ordinary_actor_binding.py',('TSOA-01',)),
    'approved-typed-scene-actor-intrinsic-binding/actor-intrinsic-binding':('assets/scene_actor_intrinsic.py',('TSAI-01',)),
    'typed-scene-asset-source-authority/source-context':('series/scene_asset_source.py',('TSAS-01',)),
    'typed-scene-design-work-orders/source-design-work':('series/scene_asset_source.py',('TSDW-01',)),
    'scene-narration-alignment-metadata/scene-narration-alignment-metadata':('narration/scene_narration_record.py',('SNR-01','SNR-02')),
    'scene-narration-review-requirements/scene-narration-review-requirements':('narration/scene_narration_record.py',('SNR-03','SNR-04')),
    'scene-local-narration-timing/scene-local-narration-timing':('narration/scene_local_timing.py',('SNL-01','SNL-02')),
    'scene-narration-reviewed-global/scene-narration-reviewed-global':('narration/scene_narration_review.py',('SNRG-01','SNRG-02')),
    'scene-narration-pre-native-requirements/scene-narration-pre-native-requirements':('narration/scene_narration_pre_native.py',('SNP-01','SNP-02')),
    'department-work-roster/department-roster':('studio/department_work_roster_record.py',('DWR-01','DWR-02')),
    'recurring-source-state-work/recurring-source-state-work':('studio/recurring_state_work_record.py',('RECURRING-STATE-WORK-01',)),
    'chapter-panel-state-work/chapter-panel-state-work':('studio/panel_state_work_record.py',('PANEL-STATE-WORK-01',)),
    'source-population-work-order/source-population-work-order':('studio/population_work_record.py',('POPULATION-WORK-01',)),
}
SCENE_RULE_GATES={(file,rule):pair.split('/',1)[1] for pair,(file,ids) in SCENE_SOURCE_EMITTERS.items() for rule in ids}
# Conditional canonical chapter ordinary gates share existing plan/layout/stage
# callbacks. Do not narrow the entire old gate to only the chapter rule.
CHAPTER_ORDINARY_DELEGATES={
    'plan-2/plan':('studio/source_routes.py','plan_gate','PLAN','CSOP-01'),
    'metric-layout/layout':('studio/native_gates.py','layout','LAYOUT','CSOG-01'),
    'stage/stage':('studio/native_gates.py','stage','STAGE','CSOG-02'),
}
SCENE_RULE_GATES.update({('studio/chapter_scene_ordinary.py',r):p.split('/',1)[1] for p,(_,_,_,r) in CHAPTER_ORDINARY_DELEGATES.items()})
def chapter_ordinary_delegate(pair,fn,files):
    """Exact private conditional callback and declared actual checker closure."""
    import inspect,textwrap
    try:
        f,name,mode,_=CHAPTER_ORDINARY_DELEGATES[pair];target='studio/chapter_scene_ordinary.py'
        if fn.__name__!=name or Path(fn.__code__.co_filename).resolve()!=(R/f).resolve() or target not in files:return False
        from studio import chapter_scene_ordinary as Q
        if Path(Q.__file__).resolve()!=(R/target).resolve():return False
        t=ast.parse(textwrap.dedent(inspect.getsource(fn)));body=t.body[0].body
        alias=next((a.asname or a.name for n in body if isinstance(n,ast.ImportFrom) and n.module=='studio' for a in n.names if a.name=='chapter_scene_ordinary'),None)
        def shape(call,method,args):return ast.dump(call,include_attributes=False)==ast.dump(ast.parse(alias+'.'+method+'('+args+')',mode='eval').body,include_attributes=False)
        return bool(alias and any(isinstance(n,ast.If) and shape(n.test,'applies','c,'+alias+'.'+mode) and len(n.body)==1 and isinstance(n.body[0],ast.Return) and shape(n.body[0].value,'gate','c') for n in body))
    except (KeyError,AttributeError,StopIteration,SyntaxError,TypeError,ValueError,OSError):return False


# Which file holds the tests a `controls` or `faults` entry names, written suite:TEST-ID.
SUITES = {
    'typed_prop_requests':'regress/typed_prop_requests.py',
    'typed_component_catalog':'regress/typed_component_catalog.py',
    'typed_component_returns':'regress/typed_component_returns.py',
    'typed_component_integrity':'regress/typed_component_integrity.py',
    'typed_single_actor_setup':'regress/typed_single_actor_setup.py',
    'typed_single_catalog':'regress/typed_single_catalog.py',
    'typed_component_prerequisites':'regress/typed_component_prerequisites.py',
    'typed_single_adoption':'regress/typed_single_adoption.py',
    'typed_single_layout':'regress/typed_single_layout.py',
    'typed_resume_scope':'regress/typed_resume_scope.py',
    'typed_full_scene_scope':'regress/typed_full_scene_scope.py',
    'typed_preview_acceptance':'regress/typed_preview_acceptance.py',
    'typed_single_wind':'regress/typed_single_wind.py',
    'typed_single_sound':'regress/typed_single_sound.py',
    'typed_wind_entry':'regress/typed_wind_entry.py',
    'typed_sound_ancestry':'regress/typed_sound_ancestry.py',
    'typed_scene_evidence':'regress/typed_scene_evidence.py',
    'typed_single_stems':'regress/typed_single_stems.py',
    'typed_sound_record':'regress/typed_sound_record.py',
    'typed_runner_fence':'regress/typed_runner_fence.py',
    'typed_single_state':'regress/typed_single_state.py',
    'typed_global_state':'regress/typed_global_state.py',
    'typed_single_cels':'regress/typed_single_cels.py',
    'typed_cel_returns':'regress/typed_cel_returns.py',
    'typed_single_composite':'regress/typed_single_composite.py',
    'typed_single_plates':'regress/typed_single_plates.py',
    'typed_single_performance':'regress/typed_single_performance.py',
    'typed_native_plan_scope':'regress/typed_native_plan_scope.py',
    'typed_single_render_request':'regress/typed_single_render_request.py',
    'typed_single_light':'regress/typed_single_light.py',
    'typed_prop_render_requests':'regress/typed_prop_render_requests.py',
    'typed_single_layers':'regress/typed_single_layers.py',
    'typed_empty_prop_scope':'regress/typed_empty_prop_scope.py',
    'typed_single_auxiliary':'regress/typed_single_auxiliary.py',
    'typed_empty_readback':'regress/typed_empty_readback.py',
    'typed_empty_amodal':'regress/typed_empty_amodal.py',
    'typed_single_ledger':'regress/typed_single_ledger.py',
    'typed_shadow_source':'regress/typed_shadow_source.py',
    'typed_single_frames':'regress/typed_single_frames.py',
    'typed_single_candidate':'regress/typed_single_candidate.py',
    'typed_single_shadow':'regress/typed_single_shadow.py',
    'typed_single_frame_proof':'regress/typed_single_frame_proof.py',
    'typed_single_clip':'regress/typed_single_clip.py',
    'typed_single_receiver':'regress/typed_single_receiver.py',
    'typed_single_record':'regress/typed_single_record.py',
    'typed_prop_visual_admission':'regress/typed_prop_visual_admission.py',
    'typed_prop_visual_master':'regress/typed_prop_visual_master.py',
    'typed_global_visual':'regress/typed_global_visual.py',
    'typed_single_final':'regress/typed_single_final.py',
    'typed_source_asset_coverage':'regress/typed_source_asset_coverage.py',
    'typed_single_review':'regress/typed_single_review.py',
    'typed_advance_guards':'regress/typed_advance_guards.py',
    'typed_story_advance':'regress/typed_story_advance.py',
    'typed_motion_coverage':'regress/typed_motion_coverage.py',
    'typed_inventory_projection':'regress/typed_inventory_projection.py',
    'typed_design_projection':'regress/typed_design_projection.py',
    'typed_story_retake':'regress/typed_story_retake.py',
    'typed_edit_coverage':'regress/typed_edit_coverage.py',
    'typed_reserved_replay':'regress/typed_reserved_replay.py',
    'typed_settled_replay':'regress/typed_settled_replay.py',
    'typed_source_inventory':'regress/typed_source_inventory.py',
    'typed_source_continuity':'regress/typed_source_continuity.py',
    'media_preflight':'regress/media_preflight.py',
    'typed_command_guards':'regress/typed_command_guards.py',
    'typed_component_inputs':'regress/typed_component_inputs.py',
    'typed_component_projection':'regress/typed_component_projection.py',
    'typed_evidence_projection':'regress/typed_evidence_projection.py',
    'typed_actor_projection':'regress/typed_actor_projection.py',
    'typed_component_lineage':'regress/typed_component_lineage.py',
    'typed_actor_inputs':'regress/typed_actor_inputs.py',
    'typed_catalog_projection':'regress/typed_catalog_projection.py',
    'typed_catalog_return_guard':'regress/typed_catalog_return_guard.py',
    'typed_actor_membership':'regress/typed_actor_membership.py',
    'typed_cast_projection':'regress/typed_cast_projection.py',
    'typed_actor_views':'regress/typed_actor_views.py',
    'typed_cast_settlement':'regress/typed_cast_settlement.py',
    'typed_actor_view_roles':'regress/typed_actor_view_roles.py',
    'typed_cast_retake':'regress/typed_cast_retake.py',
    'typed_design_rejection':'regress/typed_design_rejection.py',
    'typed_light_guard':'regress/typed_light_guard.py',
    'typed_scene_record_link':'regress/typed_scene_record_link.py',
    'typed_scene_link':'regress/typed_scene_link.py',
    'typed_prop_handoff':'regress/typed_prop_handoff.py',
    'typed_preview_receipt':'regress/typed_preview_receipt.py',
    'typed_actor_intent':'regress/typed_actor_intent.py',
    'typed_retry_quote':'regress/typed_retry_quote.py',
    'typed_pose_intake':'regress/typed_pose_intake.py',
    'typed_rejection_submission':'regress/typed_rejection_submission.py',
    'typed_retake_scope':'regress/typed_retake_scope.py',
    'typed_advance_problems':'regress/typed_advance_problems.py',
    'typed_setup_frontier':'regress/typed_setup_frontier.py',
    'typed_multi_plan':'regress/typed_multi_plan.py',
    'typed_multi_setup':'regress/typed_multi_setup.py',
    'typed_multi_advance':'regress/typed_multi_advance.py',
    'typed_multi_successor':'regress/typed_multi_successor.py',
    'typed_preview_review':'regress/typed_preview_review.py',
    'typed_pose_projection':'regress/typed_pose_projection.py',
    'typed_cel_settlement':'regress/typed_cel_settlement.py',
    'typed_painted_handoff':'regress/typed_painted_handoff.py',
    'typed_cel_provider':'regress/typed_cel_provider.py',
    'typed_drawing_resume':'regress/typed_drawing_resume.py',
    'typed_plate_provider':'regress/typed_plate_provider.py',
    'typed_plate_settlement':'regress/typed_plate_settlement.py',
    'typed_provider_partitions':'regress/typed_provider_partitions.py',
    'typed_review_retake':'regress/typed_review_retake.py',
    'typed_review_desk':'regress/typed_review_desk.py',
    'typed_painted_layers':'regress/typed_painted_layers.py',
    'typed_painted_layer_binding':'regress/typed_painted_layer_binding.py',
    'qualified_shadow_inputs':'regress/qualified_shadow_inputs.py',
    'typed_occlusion_requests':'regress/typed_occlusion_requests.py',
    'typed_shadow_intent':'regress/typed_shadow_intent.py',
    'typed_setup_census':'regress/typed_setup_census.py',
    'typed_calibrated_requests':'regress/typed_calibrated_requests.py',
    'typed_reader_bootstrap':'regress/typed_reader_bootstrap.py',
    'typed_pose_approvals':'regress/typed_pose_approvals.py',
    'typed_reader_resume':'regress/typed_reader_resume.py',
    'typed_reader_commitments':'regress/typed_reader_commitments.py',
    'typed_retake_history':'regress/typed_retake_history.py',
    'typed_retake_projection':'regress/typed_retake_projection.py',
    'typed_reader_registration':'regress/typed_reader_registration.py',
    'typed_reader_pair':'regress/typed_reader_pair.py',
    'typed_path_coverage':'regress/typed_path_coverage.py',
    'typed_reader_reveals':'regress/typed_reader_reveals.py',
    'typed_reader_disclosure':'regress/typed_reader_disclosure.py',
    'typed_reader_accountability':'regress/typed_reader_accountability.py',
    'typed_reader_entry':'regress/typed_reader_entry.py',
    'typed_reader_expansion':'regress/typed_reader_expansion.py',
    'typed_reader_roundtrip':'regress/typed_reader_roundtrip.py',
    'typed_reader_private':'regress/typed_reader_private.py',
    'typed_setup_progress':'regress/typed_setup_progress.py',
    'typed_paint_sequence':'regress/typed_paint_sequence.py',
    'typed_paint_route':'regress/typed_paint_route.py',
    'typed_paint_projection':'regress/typed_paint_projection.py',
    'typed_component_calibration':'regress/typed_component_calibration.py',
    'typed_world_inputs':'regress/typed_world_inputs.py',
    'typed_multi_wind':'regress/typed_multi_wind.py',
    'typed_visible_identity':'regress/typed_visible_identity.py',
    'typed_visible_replay':'regress/typed_visible_replay.py',
    'typed_continuity_intake':'regress/typed_continuity_intake.py',
    'typed_wind_intake':'regress/typed_wind_intake.py',
    'typed_directive_intake':'regress/typed_directive_intake.py',
    'typed_air_intake':'regress/typed_air_intake.py',
    'typed_prop_intake':'regress/typed_prop_intake.py',
    'typed_pending_amodal':'regress/typed_pending_amodal.py',
    'typed_continuity_proposals':'regress/typed_continuity_proposals.py',
    'typed_pose_requirements':'regress/typed_pose_requirements.py',
    'typed_native_segment':'regress/typed_native_segment.py',
    'typed_native_tail':'regress/typed_native_tail.py',
    'typed_table_lineage':'regress/typed_table_lineage.py',
    'typed_actor_owner_requests':'regress/typed_actor_owner_requests.py',
    'typed_paint_batch_requests':'regress/typed_paint_batch_requests.py',
    'typed_paint_charges':'regress/typed_paint_charges.py',
    'typed_pose_declarations':'regress/typed_pose_declarations.py',
    'typed_actor_view_inputs':'regress/typed_actor_view_inputs.py',
    'typed_calibrated_path':'regress/typed_calibrated_path.py',
    'typed_choice_resume':'regress/typed_choice_resume.py',
    'typed_paint_quote':'regress/typed_paint_quote.py',
    'typed_present_shadow_link':'regress/typed_present_shadow_link.py',
    'typed_component_evidence':'regress/typed_component_evidence.py',
    'typed_pose_requests':'regress/typed_pose_requests.py',
    'typed_metric_integrity':'regress/typed_metric_integrity.py',
    'typed_component_transport':'regress/typed_component_transport.py',
    'typed_cast_integrity':'regress/typed_cast_integrity.py',
    'provider_settlement_stage':'regress/provider_settlement_stage.py',
    'typed_single_design':'regress/typed_single_design.py',
    'typed_component_requests':'regress/typed_component_requests.py',
    'typed_setup_successor':'regress/typed_setup_successor.py',
    'provider_terminal_stage':'regress/provider_terminal_stage.py',
    'provider_start_requests':'regress/provider_start_requests.py',
    'typed_actor_requests':'regress/typed_actor_requests.py',
    'typed_return_requests':'regress/typed_return_requests.py',
    'provider_eligibility':'regress/provider_eligibility.py',
    'setup_actor_hold':'regress/setup_actor_hold.py',
    'provider_readiness_stage':'regress/provider_readiness_stage.py',
    'provider_preflight_stage':'regress/provider_preflight_stage.py',
    'typed_design_requests':'regress/typed_design_requests.py',
    'typed_metric_discovery':'regress/typed_metric_discovery.py',
    'provider_position':'regress/provider_position.py',
    'typed_narration_requests':'regress/typed_narration_requests.py',
    'provider_quote_input':'regress/provider_quote_input.py',
    'provider_spending_envelope':'regress/provider_spending_envelope.py',
    'typed_preview_requests':'regress/typed_preview_requests.py',
    'typed_picture_requests':'regress/typed_picture_requests.py',
    'typed_scene_successor':'regress/typed_scene_successor.py',
    'typed_shot_requests':'regress/typed_shot_requests.py',
    'typed_plan_bindings':'regress/typed_plan_bindings.py',
    'typed_scene_discovery':'regress/typed_scene_discovery.py',
    'provider_attestation':'regress/provider_attestation.py',
    'provider_request_stage':'regress/provider_request_stage.py',
    'typed_layout_discovery':'regress/typed_layout_discovery.py',
    'typed_layout_inputs':'regress/typed_layout_inputs.py',
    'provider_tool_inputs':'regress/provider_tool_inputs.py',
    'provider_request_input':'regress/provider_request_input.py',
    'typed_layout_requests':'regress/typed_layout_requests.py',
    'chapter_environment_returns':'regress/chapter_environment_returns.py',
    'typed_audio_intent':'regress/typed_audio_intent.py',
    'typed_metric_requests':'regress/typed_metric_requests.py',
    'provider_tool_validation':'regress/provider_tool_validation.py',
    'setup_standstill':'regress/setup_standstill.py',
    'typed_local_requests':'regress/typed_local_requests.py',
    'chapter_setup_report':'regress/chapter_setup_report.py',
    'chapter_advance':'regress/chapter_advance.py',
    'provider_stage_requests':'regress/provider_stage_requests.py',
    'prop_plan_scope':'regress/prop_plan_scope.py',
    'character_inventory':'regress/character_inventory.py',
    'character_code_guards':'regress/character_code_guards.py',
    'setup_shortfall':'regress/setup_shortfall.py',
    'chapter_prop_requests':'regress/chapter_prop_requests.py',
    'design_work_inputs':'regress/design_work_inputs.py',
    'prop_frame_clock':'regress/prop_frame_clock.py',
    'chapter_frame_requests':'regress/chapter_frame_requests.py',
    'original_design_intent_worker':'regress/original_design_intent_worker.py',
    'prop_request_profile':'regress/prop_request_profile.py',
    'typed_stage_requests':'regress/typed_stage_requests.py',
    'local_plan_scope':'regress/local_plan_scope.py',
    'character_raster_scope':'regress/character_raster_scope.py',
    'chapter_light_requests':'regress/chapter_light_requests.py',
    'automatic_stage_audit':'regress/automatic_stage_audit.py',
    'character_batch_requests':'regress/character_batch_requests.py',
    'department_stage_bindings':'regress/department_stage_bindings.py',
    'registered_stage_setup':'regress/registered_stage_setup.py',
    'reader_stage_requests':'regress/reader_stage_requests.py',
    'character_pose_requests':'regress/character_pose_requests.py',
    'department_stage_requests':'regress/department_stage_requests.py',
    'stage_one_coverage':'regress/stage_one_coverage.py',
    'chapter_scene_record_checks':'regress/chapter_scene_record_checks.py',
    'chapter_scene_completion':'regress/chapter_scene_completion.py',
    'independent_reviewer':'regress/independent_reviewer.py',
    'chapter_visual_discovery':'regress/chapter_visual_discovery.py',
    'character_stage_requests':'regress/character_stage_requests.py',
    'chapter_department_orders':'regress/chapter_department_orders.py',
    'chapter_state_requests':'regress/chapter_state_requests.py',
    'chapter_sound_requests':'regress/chapter_sound_requests.py',
    'character_orders':'regress/character_orders.py',
    'chapter_final_requests':'regress/chapter_final_requests.py',
    'finish_list':'regress/finish_list.py',
    'chapter_join':'regress/chapter_join.py',
    'character_setup':'regress/character_setup.py',
    'chapter_folder':'regress/chapter_folder.py',
    'chapter_pipeline_requests':'regress/chapter_pipeline_requests.py',
    'chapter_visual_continuation':'regress/chapter_visual_continuation.py',
    'chapter_visual_requests':'regress/chapter_visual_requests.py',
    'chapter_narrator_selector':'regress/chapter_narrator_selector.py',
    'chapter_reuse':'regress/chapter_reuse.py',
    'chapter_two_location':'regress/chapter_two_location.py',
    'ci_package_resolution':'regress/ci_package_resolution.py',
    'weather_rule_identity':'regress/weather_rule_identity.py',
    'f5_weather_subject':'regress/f5_weather_subject.py',
    'receipt_binding':'regress/receipt_binding.py',
    'scene_runtime_receipt_binding':'regress/scene_runtime_receipt_binding.py',
    'scene_source_registry_scope':'regress/scene_source_registry_scope.py',
    'finishing_department_chain':'regress/finishing_department_chain.py',
    'finishing_department_duties':'regress/finishing_department_duties.py',
    'finished_review':'regress/finished_review.py',
    'finishing_department_duties_coverage':'regress/finishing_department_duties_coverage.py',
    'studio_integration_audit':'regress/studio_integration_audit.py',
    'studio_integration_source_pairs':'regress/studio_integration_source_pairs.py',
    'studio_integration_stale_retake':'regress/studio_integration_stale_retake.py',
    'scene_pipeline_requests':'regress/scene_pipeline_requests.py',
    'ordinary_scene_read_fence':'regress/ordinary_scene_read_fence.py',
    'ordinary_scene_visual_scope':'regress/ordinary_scene_visual_scope.py',
    'legacy_fence':'regress/legacy_fence.py',
    'review_rewitness':'regress/review_rewitness.py',
    'chapter_scene_authority_factory':'regress/chapter_scene_authority_factory.py',
    'chapter_scene_source_alias':'regress/chapter_scene_source_alias.py',
    'chapter_scene_source_metadata':'regress/chapter_scene_source_metadata.py',
    'chapter_coverage_department_graph':'regress/chapter_coverage_department_graph.py',
    'chapter_scene_pipeline':'regress/chapter_scene_pipeline.py',
    'chapter_environment_work':'regress/chapter_environment_work.py',
    'typed_story_single_scene':'regress/typed_story_single_scene.py',
    'finishing_department_light_field':'regress/finishing_department_light_field.py',
    'next_metadata':'regress/next_metadata.py',
    'action_specialization':'regress/action_specialization.py','run_source':'regress/run_source.py','source_location_state':'regress/source_location_state.py',
    'world_identity':'regress/world_identity.py',
    'f_camera_legacy_numeric':'regress/f_camera_legacy_numeric.py',
    'f_legacy_balance_joint_source':'regress/f_legacy_balance_joint_source.py',
    'continuity_authority':'regress/continuity_authority.py',
    'approved_symbolic_continuity':'regress/approved_symbolic_continuity.py',
    'approved_continuity_compile':'regress/approved_continuity_compile.py',
    'approved_world_compile':'regress/approved_world_compile.py',
    'approved_wind':'regress/approved_wind.py','source_wind_transition':'regress/source_wind_transition.py',
    'sound_event_reuse':'regress/sound_event_reuse.py',
    'source_acoustic_coverage':'regress/source_acoustic_coverage.py',
    'sound_loaded_carry':'regress/sound_loaded_carry.py',
    'grounded_jump_constraints':'regress/grounded_jump_constraints.py',
    'grounded_jump_inverse_bounds':'regress/grounded_jump_inverse_bounds.py',
    'local_sfx_ducking':'regress/local_sfx_ducking.py',
    'reader_commit_reveal':'regress/reader_commit_reveal.py',
    'approved_native_state_join':'regress/approved_native_state_join.py',
    'f6_foot_roll_lazy':'regress/f6_foot_roll_lazy.py',
    'ordinary_prop_amodal_routes':'regress/ordinary_prop_amodal_routes.py',
    'native_prop_contact_force':'regress/native_prop_contact_force.py',
    'f_ordinary_prop_playback':'regress/f_ordinary_prop_playback.py',
    'f_ordinary_prop_master':'regress/f_ordinary_prop_master.py',
    'ordinary_prop_visual_story_routes':'regress/ordinary_prop_visual_story_routes.py',
    'f_ordinary_prop_visual_story_review':'regress/f_ordinary_prop_visual_story_review.py',
    'swept_contact_route':'regress/swept_contact_route.py','swept_contact_authority':'regress/swept_contact_authority.py','swept_clearance_authority':'regress/swept_clearance_authority.py',
    'swept_world_authority':'regress/swept_world_authority.py',
    'swept_world_solids':'regress/swept_world_solids.py',
    'swept_world_support':'regress/swept_world_support.py',
    'grounded_turn_downstream_contract':'regress/grounded_turn_downstream_contract.py','grounded_turn_force_routes':'regress/grounded_turn_force_routes.py','f6_seat_cycle_force_work':'regress/f6_seat_cycle_force_work.py','f6_elevated_step_force_work':'regress/f6_elevated_step_force_work.py','f6_elevated_step_force':'regress/f6_elevated_step_force.py','f6_seat_cycle_force':'regress/f6_seat_cycle_force.py','f6_grounded_turn_force':'regress/f6_grounded_turn_force.py','f6_grounded_turn_trajectory':'regress/f6_grounded_turn_trajectory.py','f6_grounded_turn_record':'regress/f6_grounded_turn_record.py',
    'f6_grounded_turn_runner':'regress/f6_grounded_turn_runner.py',
    'f6_grounded_turn':'regress/f6_grounded_turn.py',
    'swept_body_authority':'regress/swept_body_authority.py','swept_source_local_geometry':'regress/swept_source_local_geometry.py',
    'swept_body':'regress/swept_body.py',
    'f_ordinary_prop_actor_semantics':'regress/f_ordinary_prop_actor_semantics.py',
    'f_ordinary_prop_scene_media':'regress/f_ordinary_prop_scene_media.py',
    'sound_cause_completeness':'regress/sound_cause_completeness.py',
    'actor_perception':'regress/actor_perception.py',
    'runtime_identity':'regress/runtime_identity.py',
    'render_request_art_guards':'regress/render_request_art_guards.py',
    'native_preart_routes':'regress/native_preart_routes.py',
    'native_chapter_coverage':'regress/native_chapter_coverage.py',
    'native_chapter_selection':'regress/native_chapter_selection.py',
    'native_future_narration_scope':'regress/native_future_narration_scope.py',
    'native_semantic_coverage':'regress/native_semantic_coverage.py',
    'native_final_coverage':'regress/native_final_coverage.py',
    'f_owner_playback':'regress/f_owner_playback.py',
    'f_mux_prepare_native':'regress/f_mux_prepare_native.py',
    'native_narration_coverage':'regress/native_narration_coverage.py',
    'f5_chapter_narration':'regress/f5_chapter_narration.py',
    'f_cel_review_identity':'regress/f_cel_review_identity.py',
    'native_asset_coverage':'regress/native_asset_coverage.py',
    'native_role_selection':'regress/native_role_selection.py',
    'native_role_source_route':'regress/native_role_source_route.py',
    'native_motion_coverage':'regress/native_motion_coverage.py',
    'native_actor_coverage':'regress/native_actor_coverage.py',
    'actor_review_handoff':'regress/actor_review_handoff.py',
    'sound_listening_work_order':'regress/sound_listening_work_order.py',
    'semantic_manual_review':'regress/f_semantic_manual_review.py',
    'f_cel_picture_review_work_order':'regress/f_cel_picture_review_work_order.py',
    'f_cel_independent_review_work_order':'regress/f_cel_independent_review_work_order.py',
    'f_cel_transparent_sequence':'regress/f_cel_transparent_sequence.py',
    'f_blank_cel_contract':'regress/f_blank_cel_contract.py',
    'f_blank_inventory_route':'regress/f_blank_inventory_route.py',
    'f_cel_dispatch_work_order':'regress/f_cel_dispatch_work_order.py',
    'source_backed_render_declarations':'regress/source_backed_render_declarations.py',
    'optical_world_source':'regress/optical_world_source.py',
    'native_sound_coverage':'regress/native_sound_coverage.py',
    'optical_light_request':'regress/optical_light_request.py',
    'optical_calibrated_reference_request':'regress/optical_calibrated_reference_request.py',
    'optical_calibrated_view_request':'regress/optical_calibrated_view_request.py',
    'optical_calibrated_camera_request':'regress/optical_calibrated_camera_request.py',
    'optical_frame_attestation_request':'regress/optical_frame_attestation_request.py',
    'absent_actor_metric':'regress/absent_actor_metric.py',
    'optical_metric_request':'regress/optical_metric_request.py',
    'supplied_background_frame_proof':'regress/supplied_background_frame_proof.py','supplied_background_profile':'regress/supplied_background_profile.py',
    'supplied_background_projection':'regress/supplied_background_projection.py',
    'supplied_background_adoption':'regress/supplied_background_adoption.py',
    'native_light_authoring':'regress/native_light_authoring.py',
    'native_light_local_source':'regress/native_light_local_source.py',
    'render_request_pack_authority':'regress/render_request_pack_authority.py',
    'pack_gate_routing':'regress/pack_gate_routing.py',
    'source_reaction_scope':'regress/source_reaction_scope.py',
    'environment_layout_seed':'regress/environment_layout_seed.py',
    'f6_head_action_record':'regress/f6_head_action_record.py',
    'f6_hand_wave':'regress/f6_hand_wave.py','f6_hand_wave_route':'regress/f6_hand_wave_route.py',
    'f6_standing_bow':'regress/f6_standing_bow.py','f6_standing_bow_route':'regress/f6_standing_bow_route.py',
    'f6_hand_point':'regress/f6_hand_point.py','f6_hand_point_route':'regress/f6_hand_point_route.py',
    'f6_passive_support_native':'regress/f6_passive_support_native.py','f6_passive_support_route':'regress/f6_passive_support_route.py',
    'layout_input_claims':'regress/layout_input_claims.py',
    'layout_requirements_record':'regress/layout_requirements_record.py',
    'metric_source_routes':'regress/metric_source_routes.py',
    'metric_candidate_layout_binding':'regress/metric_candidate_layout_binding.py',
    'layout_requirements':'regress/layout_requirements.py',
    'f6_terminal_proposal':'regress/f6_terminal_proposal.py',
    'native_source_coverage':'regress/native_source_coverage.py',
    'f_ordinary_prop_scene_bridge':'regress/f_ordinary_prop_scene_bridge.py',
    'f_ordinary_prop_amodal':'regress/f_ordinary_prop_amodal.py',
    'design_reader_protocol':'regress/design_reader_protocol.py',
    'f6_gait_chain':'regress/f6_gait_chain.py',
    'f6_terminal_balance':'regress/f6_terminal_balance.py',
    'aperture_waypoint':'regress/aperture_waypoint.py',
    'sound_grounded_landing':'regress/sound_grounded_landing.py',
    'f6_rectangular_props':'regress/f6_rectangular_props.py',
    'unseen_reader_routes':'regress/unseen_reader_routes.py',
    'sound_loose_material':'regress/sound_loose_material.py',
    'source_performance':'regress/source_performance.py',
    'source_performance_local_origin':'regress/source_performance_local_origin.py',
    'sound_relative_slide':'regress/sound_relative_slide.py',
    'f6_gait_terminal_candidate':'regress/f6_gait_terminal_candidate.py',
    'native_obligation_intent':'regress/native_obligation_intent.py',
    'typed_story_native_candidate':'regress/typed_story_native_candidate.py',
    'typed_story_scene_jobs':'regress/typed_story_scene_jobs.py',
    'typed_story_scene_join':'regress/typed_story_scene_join.py',
    'source_dialogue_work':'regress/source_dialogue_work.py',
    'scene_gap_scope':'regress/scene_gap_scope.py',
    'scene_local_timing':'regress/scene_local_timing.py',
    'scene_local_timing_route':'regress/scene_local_timing_route.py',
    'scene_narration_review':'regress/scene_narration_review.py',
    'scene_narration_review_route':'regress/scene_narration_review_route.py',
    'scene_narration_pre_native':'regress/scene_narration_pre_native.py',
    'scene_narration_record':'regress/scene_narration_record.py',
    'scene_narration_projection':'regress/scene_narration_projection.py',
    'source_scene_sound_record':'regress/source_scene_sound_record.py',
    'source_scene_sound_join':'regress/source_scene_sound_join.py',
    'department_seat_conditional':'regress/department_seat_conditional.py','department_turn_conditional':'regress/department_turn_conditional.py','department_work_roster':'regress/department_work_roster.py',
    'review_retake':'regress/review_retake.py',
    'ci_source_cache':'regress/ci_source_cache.py',
    'environment_light_calibration':'regress/environment_light_calibration.py',
    'renderer_profile_advice':'regress/renderer_profile_advice.py',
    'finite_fracture':'regress/finite_fracture.py',
    'terminal_scene_diagnostic_routes':'regress/terminal_scene_diagnostic_routes.py',
    'typed_story_scene_factory':'regress/typed_story_scene_factory.py',
    'chapter_scene_actor_intrinsic':'regress/chapter_scene_actor_intrinsic.py',
    'chapter_scene_design_dispatch':'regress/chapter_scene_design_dispatch.py',
    'chapter_scene_asset_source':'regress/chapter_scene_asset_source.py',
    'chapter_scene_runtime':'regress/chapter_scene_runtime.py',
    'chapter_scene_ordinary':'regress/chapter_scene_ordinary.py',
    'chapter_scene_local_metric':'regress/chapter_scene_local_metric.py',
    'chapter_scene_intrinsic_metric_work':'regress/chapter_scene_intrinsic_metric_work.py',
    'chapter_environment_intrinsic':'regress/chapter_environment_intrinsic.py',
    'chapter_environment_native_material':'regress/chapter_environment_native_material.py',
    'chapter_stage_material_adoption':'regress/chapter_stage_material_adoption.py',
    'chapter_scene_prop_intrinsic':'regress/chapter_scene_prop_intrinsic.py',
    'source_weather_work':'regress/source_weather_work.py',
    'chapter_environment_scope':'regress/chapter_environment_scope.py',
    'chapter_scene_metric_scope':'regress/chapter_scene_metric_scope.py',
    'chapter_actor_global_boundary':'regress/chapter_actor_global_boundary.py',
    'typed_scene_asset_source':'regress/typed_scene_asset_source.py',
    'scene_global_visual_master':'regress/scene_global_visual_master.py',
    'scene_global_visual_review':'regress/scene_global_visual_review.py',
    'scene_global_visual_admission':'regress/scene_global_visual_admission.py',
    'chapter_global_visual_admission':'regress/chapter_global_visual_admission.py',
    'chapter_scene_ordinary_actor_binding':'regress/chapter_scene_ordinary_actor_binding.py',
    'scene_ordinary_actor_binding':'regress/scene_ordinary_actor_binding.py',
    'scene_actor_intrinsic':'regress/scene_actor_intrinsic.py',
    'typed_scene_prop_intrinsic':'regress/typed_scene_prop_intrinsic.py',
    'scene_environment_roster':'regress/scene_environment_roster.py',
    'scene_environment_graph':'regress/scene_environment_graph.py',
    'scene_environment_views':'regress/scene_environment_views.py',
    'scene_environment_input':'regress/scene_environment_input.py',
    'scene_runtime_camera':'regress/scene_runtime_camera.py',
    'scene_runtime_acoustic_work':'regress/scene_runtime_acoustic_work.py',
    'scene_runtime_sound_roster':'regress/scene_runtime_sound_roster.py',
    'global_narrator_production':'regress/global_narrator_production.py',
    'chapter_scene_narration_record':'regress/chapter_scene_narration_record.py',
    'chapter_scene_timing':'regress/chapter_scene_timing.py',
    'chapter_global_state_admission':'regress/chapter_global_state_admission.py',
    'chapter_recurrence_review':'regress/chapter_recurrence_review.py',
    'chapter_global_source_scope':'regress/chapter_global_source_scope.py',
    'chapter_global_audio_work':'regress/chapter_global_audio_work.py',
    'chapter_local_audio_work':'regress/chapter_local_audio_work.py',
    'chapter_local_audio_intent':'regress/chapter_local_audio_intent.py',
    'scene_global_state_admission':'regress/scene_global_state_admission.py',
    'scene_global_final_review':'regress/scene_global_final_review.py',
    'chapter_final_playback_scope':'regress/chapter_final_playback_scope.py',
    'scene_global_mux':'regress/scene_global_mux.py',
    'source_recurrence_review':'regress/source_recurrence_review.py',
    'source_causal_order':'regress/source_causal_order.py',
    'scene_global_audio_production':'regress/scene_global_audio_production.py',
    'scene_global_audio_mix':'regress/scene_global_audio_mix.py',
    'scene_global_audio_assembly':'regress/scene_global_audio_assembly.py',
    'scene_local_effects_master':'regress/scene_local_effects_master.py',
    'scene_local_audio_consumer':'regress/scene_local_audio_consumer.py',
    'scene_local_audio_intent':'regress/scene_local_audio_intent.py',
    'scene_runtime_sound':'regress/scene_runtime_sound.py',
    'scene_actor_global_work':'regress/scene_actor_global_work.py',
    'scene_actor_view_work':'regress/scene_actor_view_work.py',
    'scene_actor_drawing_work':'regress/scene_actor_drawing_work.py',
    'scene_global_physical_work':'regress/scene_global_physical_work.py',
    'scene_finishing_work':'regress/scene_finishing_work.py',
    'scene_ordinary_plan':'regress/scene_ordinary_plan.py',
    'scene_ordinary_geometry':'regress/scene_ordinary_geometry.py',
    'scene_ordinary_motion':'regress/scene_ordinary_motion.py',
    'scene_production_roles':'regress/scene_production_roles.py',
    'scene_production_obligations':'regress/scene_production_obligations.py',
    'scene_global_department_join':'regress/scene_global_department_join.py',
    'scene_department_join':'regress/scene_department_join.py',
    'scene_runtime_physical_intake':'regress/scene_runtime_physical_intake.py',
    'scene_runtime_physical_work':'regress/scene_runtime_physical_work.py',
    'scene_runtime_motion':'regress/scene_runtime_motion.py',
    'scene_runtime':'regress/scene_runtime.py',
    'scene_local_metric':'regress/scene_local_metric.py',
    'original_scene_material_scope':'regress/original_scene_material_scope.py',
    'performance_reference_assets':'regress/performance_reference_assets.py',
    'scene_performance_work':'regress/scene_performance_work.py',
    'scene_metric_work':'regress/scene_metric_work.py',
    'scene_intrinsic_binding':'regress/scene_intrinsic_binding.py',
    'scene_design_intent_live':'regress/scene_design_intent_live.py',
    'typed_story_scene_assembly':'regress/typed_story_scene_assembly.py',
    'typed_story_scene_record':'regress/typed_story_scene_record.py',
    'environment_reuse_catalog':'regress/environment_reuse_catalog.py','f_environment_state_compatibility':'regress/f_environment_state_compatibility.py',
    'world_geometry_routes':'regress/world_geometry_routes.py',
    'world_geometry_roles':'regress/world_geometry_roles.py',
    'finite_occlusion':'regress/finite_occlusion.py',
    'f6_terminal_footfall':'regress/f6_terminal_footfall.py',
    'f6_terminal_proposal':'regress/f6_terminal_proposal.py',
    'f6_terminal_walk_source':'regress/f6_terminal_walk_source.py',
    'f6_terminal_route':'regress/f6_terminal_route.py',
    'f6_terminal_phase':'regress/f6_terminal_phase.py',
    'studio_generality':'regress/studio_generality.py',
    'reader_commit_reveal_routes':'regress/reader_commit_reveal_routes.py',
    'f_ordinary_prop_proof':'regress/f_ordinary_prop_proof.py',
    'f_ordinary_prop_consumer':'regress/f_ordinary_prop_consumer.py',
    'f_prop_raster_requests':'regress/f_prop_raster_requests.py',
    'aperture_joint_bridge':'regress/aperture_joint_bridge.py',
    'aperture_ready_arm':'regress/aperture_ready_arm.py',
    'grounded_jump_coupled_inverse':'regress/grounded_jump_coupled_inverse.py',
    'aperture_stance':'regress/aperture_stance.py',
    'sound_acoustic_perspective_desk':'regress/sound_acoustic_perspective_desk.py',
    'sound_scene_coverage':'regress/sound_scene_coverage.py',
    'grounded_jump_continuous':'regress/grounded_jump_continuous.py',
    'sound_waveform_qc':'regress/sound_waveform_qc.py',
    'sound_acoustic_perspective':'regress/sound_acoustic_perspective.py',
    'coupled_aperture':'regress/coupled_aperture.py',
    'sound_background_context':'regress/sound_background_context.py',
    'grounded_jump_reachable_target':'regress/grounded_jump_reachable_target.py',
    'grounded_jump_upper_inverse':'regress/grounded_jump_upper_inverse.py',
    'native_aperture':'regress/native_aperture.py',
    'aperture_adapter':'regress/aperture_adapter.py',
    'aperture_work':'regress/aperture_work.py',
    'approved_chapter_coverage':'regress/approved_chapter_coverage.py',
    'chapter_integrity_routes':'regress/chapter_integrity_routes.py',
    'chapter_source_integrity':'regress/chapter_source_integrity.py',
    'precipitation_retention':'regress/precipitation_retention.py',
    'qualified_precipitation_work':'regress/qualified_precipitation_work.py',
    'precipitation_model_qualification':'regress/precipitation_model_qualification.py',
    'air_model_qualification':'regress/air_model_qualification.py',
    'native_world_source_proof':'regress/native_world_source_proof.py',
    'approved_world_directives':'regress/approved_world_directives.py',
    'production_profile_graph':'regress/production_profile_graph.py',
    'exact_syntax_cache':'regress/exact_syntax_cache.py',
    'cel_work_orders':'regress/cel_work_orders.py',
    'f_prop_render_work':'regress/f_prop_render_work.py',
    'f_prop_layer_scope':'regress/f_prop_layer_scope.py',
    'adopted_cel_identity':'regress/adopted_cel_identity.py',
    'dag_worker_runtime':'regress/dag_worker_runtime.py',
    'static_route_inventory':'regress/static_route_inventory.py',
    'backend_qualification':'regress/backend_qualification.py',
    'dag_linux_qualification':'regress/dag_linux_qualification.py',
    'f6_grounded_jump':'regress/f6_grounded_jump.py',
    'grounded_jump_force_diagnostics':'regress/grounded_jump_force_diagnostics.py',
    'grounded_jump_force':'regress/grounded_jump_force.py',
    'grounded_jump_native_motion':'regress/grounded_jump_native_motion.py',
    'grounded_jump_authority':'regress/grounded_jump_authority.py',
    'f6_grounded_jump_record':'regress/f6_grounded_jump_record.py',
    'selected_art_package':'regress/selected_art_package.py',
    'approved_render_request':'regress/approved_render_request.py',
    'render_request_native_origin':'regress/render_request_native_origin.py',
    'registry_byte_digests':'regress/registry_byte_digests.py',
    'profile_gate_inventory':'regress/profile_gate_inventory.py',
    'repair_batch':'regress/repair_batch.py',
    'f_native_environment_intent':'regress/f_native_environment_intent.py',
    'native_layout_local_source':'regress/native_layout_local_source.py',
    'chapter_local_world_source':'regress/chapter_local_world_source.py',
    'chapter_precipitation_projection':'regress/chapter_precipitation_projection.py',
    'f_native_layout_authoring':'regress/f_native_layout_authoring.py',
    'provider_live_gates':'regress/provider_live_gates.py','f_environment_partition':'regress/f_environment_partition.py',
    'set_landmark_continuity':'regress/set_landmark_continuity.py','f_environment_art_role_roster':'regress/f_environment_art_role_roster.py','f_environment_art_jobs':'regress/f_environment_art_jobs.py','f_native_environment':'regress/f_native_environment.py','f_optical_native_environment_profile':'regress/f_optical_native_environment_profile.py',
    'f5_chapter_coverage_routes':'regress/f5_chapter_coverage_routes.py','f5_scene_native':'regress/f5_scene_native.py','source_batch':'regress/source_batch.py',
    'm0': 'regress/m0.py', 'm1': 'regress/m1.py', 'm2': 'regress/m2.py', 'm3': 'regress/m3_design.py', 'm4': 'regress/m4_finish.py',
    'm5': 'regress/m5_assemble.py', 'm6': 'regress/m6_world.py', 'm7': 'regress/m7_air.py', 'm8': 'regress/m8_composition.py',
    'm9': 'regress/m9_art.py', 'm10': 'regress/m10_worker.py', 'm11': 'regress/m11_qa.py', 'm12': 'regress/m12_series.py',
    'collision': 'regress/articulated_collision.py', 'dynamics': 'regress/articulated_dynamics.py', 'centroidal': 'regress/centroidal_solver.py',
    'wrench': 'regress/contact_wrench.py', 'continuity': 'regress/support_continuity.py', 'braking': 'regress/test_translational_braking.py',
    'reg': 'regress/run.py', 'world': 'world/test_world.py', 'plan': 'gate/test_plan_gate.py',
    'f1': 'regress/f1_coverage.py', 'f2': 'regress/f2_character.py', 'f2_character': 'regress/f2_character.py', 'f3': 'regress/f3_checkers.py', 'f4': 'regress/f4_evidence.py', 'f5': 'regress/f5_planner.py',
    'f5_scene_world_routes':'regress/f5_scene_world_routes.py','f5_scene_world':'regress/f5_scene_world.py',
    'series_research_record':'regress/series_research_record.py','series_research_continuity':'regress/series_research_continuity.py','f6_native_turn_runner':'regress/f6_native_turn_runner.py','f6_native_loaded_turn':'regress/f6_native_loaded_turn.py','f_generated_design_observation':'regress/f_generated_design_observation.py','historical_native_profile':'regress/historical_native_profile.py','f5_chapter_intent':'regress/f5_chapter_intent.py','narrator_body':'regress/narrator_body.py','narrator_body_review':'regress/narrator_body_review.py','fall':'regress/f_all.py','f_routes':'regress/f_routes.py','f_pipeline':'regress/f_pipeline.py','shot_plan':'regress/f_native_shots.py','native_guides':'regress/native_guides.py','preview_proof':'regress/preview_proof.py','background_observation':'regress/background_observation.py','pack_visual_review':'regress/pack_visual_review.py','blender_preview_worker':'regress/blender_preview_worker.py','legacy_on_record':'regress/legacy_on_record.py','f5_reader_provider':'regress/f5_reader_provider.py','code_closure':'regress/f_code_closure.py','cel_on_record':'regress/cel_on_record.py','cel_visual_review':'regress/cel_visual_review.py','cel_geometry_qc':'regress/cel_geometry_qc.py','cel_join_qc':'regress/cel_join_qc.py','actor_performance':'regress/f_actor_performance.py','prop_continuity':'regress/prop_continuity.py','source_state_effects':'regress/source_state_effects.py','f_world_record_worker':'regress/f_world_record_worker.py','semantic_frame_scope':'regress/semantic_frame_scope.py','effect_raster':'regress/effect_raster.py','f_chapter_project_entry':'regress/f_chapter_project_entry.py','art_dispatch_store':'regress/art_dispatch_store.py','native_cel_project_schema':'regress/native_cel_project_schema.py','a1_series_catalog':'regress/a1_series_catalog.py','e5_render_on_record':'regress/e5_render_on_record.py','e5_raster_provenance':'regress/e5_raster_provenance.py','idle_breathing':'regress/idle_breathing.py','art_execution':'regress/art_execution.py','art_terminal_verifier':'regress/art_terminal_verifier.py','provider_executor_preflight':'regress/provider_executor_preflight.py','provider_source_record':'regress/provider_source_record.py','provider_doc_record':'regress/provider_doc_record.py','precipitation':'regress/precipitation.py','precipitation_record':'regress/precipitation_record.py','native_raster_plan':'regress/native_raster_plan.py','adaptive_factory':'regress/adaptive_factory.py','layout_author':'regress/layout_author.py','narration_timing_record':'regress/narration_timing_record.py','semantic_review_jobs':'regress/semantic_review_jobs.py','semantic_jobs_record':'regress/semantic_jobs_record.py','capability_record':'regress/capability_record.py','source_supported_posture':'regress/source_supported_posture.py','candidate_coordinator':'regress/candidate_coordinator.py','f_chapter_source_record':'regress/f_chapter_source_record.py','f_design_jobs':'regress/f_design_jobs.py','source_routes':'regress/source_routes.py','source_normalization':'regress/source_normalization.py','f_design_job_worker':'regress/f_design_job_worker.py','f_design_dispatch':'regress/f_design_dispatch.py','f_design_returns':'regress/f_design_returns.py','design_return_runner':'regress/design_return_runner.py','environment_recipe':'regress/environment_recipe.py','environment_visual':'regress/environment_visual.py','native_occlusion':'regress/native_occlusion.py','native_occlusion_record':'regress/native_occlusion_record.py','depth_rank_consumer':'regress/depth_rank_consumer.py','f_component_jobs':'regress/f_component_jobs.py','f_component_catalog':'regress/f_component_catalog.py','sound_coordinator':'regress/sound_coordinator.py','sound_editorial':'regress/sound_editorial.py','sound_assets':'regress/sound_assets.py','local_sfx_mix':'regress/local_sfx_mix.py','local_sfx_package':'regress/local_sfx_package.py','studio_app':'regress/studio_app.py','f5_performance_exposure':'regress/f5_performance_exposure.py','f5_performance_work_orders':'regress/f5_performance_work_orders.py','f5_performance_normalized':'regress/f5_performance_normalized.py','original_source_record':'regress/original_source_record.py','f_original_design':'regress/f_original_design.py','f_design_adoption':'regress/f_design_adoption.py','performance_record':'regress/performance_record.py','f6_prop_solid':'regress/f6_prop_solid.py','f6_supported_posture':'regress/f6_supported_posture.py','f6_supported_acquisition':'regress/f6_supported_acquisition.py','capability_preflight':'regress/capability_preflight.py','f5_narration_plan_timing':'regress/f5_narration_plan_timing.py','f4_project_factory':'regress/f4_project_factory.py','native_raster_materialize':'regress/native_raster_materialize.py','f5_common_clock':'regress/f5_common_clock.py','art_live_authority':'regress/art_live_authority.py','production_cels':'regress/production_cels.py','camera_intent':'regress/camera_intent.py','camera_intent_record':'regress/camera_intent_record.py','background_projection_preflight':'regress/background_projection_preflight.py','e5_bloodshot_registry':'regress/e5_bloodshot_registry.py','sound_worker_registry':'regress/sound_worker_registry.py','f6_vertical_preflight':'regress/f6_vertical_preflight.py','f5_source_plan_effects':'regress/f5_source_plan_effects.py','f5_source_continuity':'regress/f5_source_continuity.py','f6_continuity_directives':'regress/f6_continuity_directives.py','f6_continuity_channels':'regress/f6_continuity_channels.py','f6_living_freeze':'regress/f6_living_freeze.py','continuity_record':'regress/continuity_record.py','native_continuity_proof':'regress/native_continuity_proof.py','retired_media_entry':'regress/retired_media_entry.py','e5_render_proof':'regress/e5_render_proof.py','d4_semantic_observer':'regress/d4_semantic_observer.py','semantic_witness':'regress/semantic_witness.py','manifest_guard_parents':'regress/manifest_guard_parents.py','f_guard_gate_closure':'regress/f_guard_gate_closure.py','f_static_checker_dependency':'regress/f_static_checker_dependency.py','c4_art_dispatch':'regress/c4_art_dispatch.py','production_contract':'regress/production_contract.py','f_dag_runner_integration':'regress/f_dag_runner_integration.py','source_permission':'regress/source_permission.py','f4_release_boundary':'regress/f4_release_boundary.py','c3_pack_gate':'regress/c3_pack_gate.py','f6_bodies':'regress/f6_bodies.py','reviewed_sound':'regress/reviewed_sound.py','reviewed_sound_optional_sources':'regress/reviewed_sound_optional_sources.py','media_authority':'regress/media_authority.py','direct_media_authority':'regress/direct_media_authority.py','f_design_media_authority':'regress/f_design_media_authority.py','continuity_adoption':'regress/continuity_adoption.py','local_sound_mux':'regress/local_sound_mux.py','f6_prop_transport':'regress/f6_prop_transport.py','motion_snapshot_guards':'regress/motion_snapshot_guards.py','f5_detail_camera_plan':'regress/f5_detail_camera_plan.py','f5_supported_lift':'regress/f5_supported_lift.py','f_design_view_materialization':'regress/f_design_view_materialization.py','f_c2_package':'regress/f_c2_package.py','bnd_binding':'regress/bnd_binding.py','sound_wind_clock':'regress/sound_wind_clock.py','sound_acoustic_source':'regress/sound_acoustic_source.py','procedural_sound_source':'regress/procedural_sound_source.py','novel_acoustic_work':'regress/novel_acoustic_work.py','sound_world_events':'regress/sound_world_events.py','f_c2_metadata':'regress/f_c2_metadata.py','c2_routes':'regress/c2_routes.py','f_rig_successors':'regress/f_rig_successors.py','f_articulation_pipeline':'regress/f_articulation_pipeline.py','f_observer_root_masks':'regress/f_observer_root_masks.py','articulation_routes':'regress/articulation_routes.py','rig_routes':'regress/rig_routes.py','ranked_candidate':'regress/ranked_candidate.py','ranked_provider_route':'regress/ranked_provider_route.py','narration_source_review':'regress/narration_source_review.py','reviewed_narration_route':'regress/reviewed_narration_route.py','environment_frame_plan':'regress/environment_frame_plan.py','environment_light_route':'regress/environment_light_route.py','native_layer_provenance':'regress/native_layer_provenance.py','native_mask_applicability':'regress/native_mask_applicability.py','native_render_assets':'regress/native_render_assets.py','f6_navigation_runner':'regress/f6_navigation_runner.py','actor_shadow':'regress/actor_shadow.py','environment_rank_consumer':'regress/environment_rank_consumer.py','environment_rank_layers':'regress/environment_rank_layers.py','f_articulation_raster':'regress/f_articulation_raster.py','articulation_raster_routes':'regress/articulation_raster_routes.py','f_articulation_observer':'regress/f_articulation_observer.py','articulation_observer_routes':'regress/articulation_observer_routes.py','native_effect_material':'regress/native_effect_material.py','native_effect_work':'regress/native_effect_work.py','native_character_reuse':'regress/native_character_reuse.py','native_character_contract':'regress/native_character_contract.py','native_articulation_guard':'regress/native_articulation_guard.py','native_articulation_motion':'regress/native_articulation_motion.py','f_articulation_acquisition':'regress/f_articulation_acquisition.py','articulation_acquisition_routes':'regress/articulation_acquisition_routes.py','native_effect_geometry':'regress/native_effect_geometry.py','speech_performance':'regress/speech_performance.py','f_articulation_amodal_intake':'regress/f_articulation_amodal_intake.py','articulation_amodal_intake_routes':'regress/articulation_amodal_intake_routes.py','native_guide_production':'regress/native_guide_production.py','speech_mouth_work':'regress/speech_mouth_work.py','mouth_calibration':'regress/mouth_calibration.py','native_optical_recipe':'regress/native_optical_recipe.py','f_historical_character_readoption':'regress/f_historical_character_readoption.py','historical_character_readoption_routes':'regress/historical_character_readoption_routes.py','f_historical_character_archive':'regress/f_historical_character_archive.py','historical_character_archive_routes':'regress/historical_character_archive_routes.py','sound_procurement':'regress/sound_procurement.py','preview_technical':'regress/preview_technical.py','native_optical_proof':'regress/native_optical_proof.py','native_optical_consumer':'regress/native_optical_consumer.py','f_historical_character_observation':'regress/f_historical_character_observation.py','historical_character_observation_routes':'regress/historical_character_observation_routes.py','sound_review_handoff':'regress/sound_review_handoff.py','optical_successor':'regress/optical_successor.py','preview_execution':'regress/preview_execution.py','preview_visual_receipt_scope':'regress/preview_visual_receipt_scope.py','sound_design_rank_receipts':'regress/sound_design_rank_receipts.py','optical_candidate':'regress/optical_candidate.py','optical_qualification':'regress/optical_qualification.py','f_cel_delivery':'regress/f_cel_delivery.py','preview_visual':'regress/preview_visual.py','optical_production':'regress/optical_production.py','f5_scene_assembly_routes':'regress/f5_scene_assembly_routes.py','optical_review':'regress/optical_review.py','f_cel_independent_observer':'regress/f_cel_independent_observer.py','visual_video':'regress/visual_video.py','optical_master':'regress/optical_master.py','native_render_acquisition':'regress/native_render_acquisition.py','native_nonactor_observation':'regress/native_nonactor_observation.py','f_native_render_media_worker':'regress/f_native_render_media_worker.py','optical_parts':'regress/optical_parts.py','ordinary_auxiliary':'regress/ordinary_auxiliary.py','optical_auxiliary':'regress/optical_auxiliary.py','f5_scene_native_routes':'regress/f5_scene_native_routes.py','f5_scene_native':'regress/f5_scene_native.py','f5_chapter_coverage_routes':'regress/f5_chapter_coverage_routes.py','optical_metric_worker':'regress/optical_metric_worker.py','precipitation_exposure':'regress/precipitation_exposure.py','optical_metric_proof':'regress/optical_metric_proof.py','f6_elevated_step_record':'regress/f6_elevated_step_record.py','f6_elevated_sequence':'regress/f6_elevated_sequence.py','f6_elevated_sequence_record':'regress/f6_elevated_sequence_record.py',
    'f6_foot_roll':'regress/f6_foot_roll.py',
    'f6_aligned_stair_roll':'regress/f6_aligned_stair_roll.py',
    'f6_aligned_stair_roll_record':'regress/f6_aligned_stair_roll_record.py',
    'f6_stair_descent':'regress/f6_stair_descent.py',
    'f6_stair_descent_record':'regress/f6_stair_descent_record.py',
    'f6_foot_clearance':'regress/f6_foot_clearance.py',
    'f_face_hand_proof': 'regress/f_face_hand_proof.py', 'f_optical_face_hand': 'regress/f_optical_face_hand.py', 'f_optical_mouth': 'regress/f_optical_mouth.py', 'f_mouth_frame_proof': 'regress/f_mouth_frame_proof.py', 'f_mouth_coverage': 'regress/f_mouth_coverage.py',
    'approved_adaptive_layout': 'regress/approved_adaptive_layout.py',
    'prop_production': 'regress/prop_production.py',
    'f_mouth_component_jobs': 'regress/f_mouth_component_jobs.py',
    'approved_native': 'regress/approved_native.py',
    'f6_native_turn_effects':'regress/f6_native_turn_effects.py',
    'f6_grounded_jump':'regress/f6_grounded_jump.py', 'f6_grounded_jump_record':'regress/f6_grounded_jump_record.py',
    'f6_seat_cycle':'regress/f6_seat_cycle.py', 'f6_seat_cycle_record':'regress/f6_seat_cycle_record.py',
    'production_launch':'regress/production_launch.py',
    'f_character_state_compatibility':'regress/f_character_state_compatibility.py','f_source_palette':'regress/f_source_palette.py','f_source_identity':'regress/f_source_identity.py','f_adopted_actor_binding':'regress/f_adopted_actor_binding.py','f_adopted_performance_identity':'regress/f_adopted_performance_identity.py','f_cel_performance_binding':'regress/f_cel_performance_binding.py','f_cel_appearance':'regress/f_cel_appearance.py','f_xsheet_semantic':'regress/f_xsheet_semantic.py','f_semantic_raster_binding':'regress/f_semantic_raster_binding.py',
    'adaptive_supported_surfaces':'regress/adaptive_supported_surfaces.py',
    'f_body_topology':'regress/f_body_topology.py',
    'f_final_attachment_evidence':'regress/f_final_attachment_evidence.py',
    'f_final_feature_temporal':'regress/f_final_feature_temporal.py',
    'f_attached_prop_binding':'regress/f_attached_prop_binding.py',
    'f_runner_import_identity':'regress/f_runner_import_identity.py',
    'f_actor_material_palette':'regress/f_actor_material_palette.py',
    'f_rendered_visible_ownership':'regress/f_rendered_visible_ownership.py',
    'f_rendered_cut_continuity':'regress/f_rendered_cut_continuity.py',
    'data_worker_review':'regress/data_worker_review.py',
    'optical_review_identity':'regress/optical_review_identity.py',
    'source_review_identity':'regress/source_review_identity.py',
    'native_timing_registry':'regress/native_timing_registry.py',
    'source_continuity_requirements':'regress/source_continuity_requirements.py',
    'raster_source_evidence':'regress/raster_source_evidence.py',
    'moving_respiration':'regress/moving_respiration.py',
    'prop_calibration':'regress/prop_calibration.py',
    'approved_plan_routes':'regress/approved_plan_routes.py','reader_attestation':'regress/reader_attestation.py','event_ledger':'regress/event_ledger.py','reader_work_orders':'regress/reader_work_orders.py',
    'precipitation_coordinator': 'regress/precipitation_coordinator.py',
    'source_shadow_proof':'regress/source_shadow_proof.py',
    'optical_physical_light':'regress/optical_physical_light.py',
    'optical_calibrated_acquisition': 'regress/optical_calibrated_acquisition.py',
    'precipitation_contact':'regress/precipitation_contact.py',
    'sound_delivery_credit':'regress/sound_delivery_credit.py',
    'source_ambient_response':'regress/source_ambient_response.py',
    'native_layout_weather':'regress/native_layout_weather.py','native_layout_lighting':'regress/native_layout_lighting.py',
    'sound_receiver_material':'regress/sound_receiver_material.py',
    'sound_contact_lifecycle':'regress/sound_contact_lifecycle.py',
    'sound_contact_owner':'regress/sound_contact_owner.py',
    'f5_passive_placement':'regress/f5_passive_placement.py',
    'f5_source_population':'regress/f5_source_population.py',
    'recurring_source_state':'regress/recurring_source_state.py','recurring_state_work_record':'regress/recurring_state_work_record.py',
    'chapter_panel_state_scope':'regress/chapter_panel_state_scope.py','panel_state_work_routes':'regress/panel_state_work_routes.py',
    'f5_population_work':'regress/f5_population_work.py','population_work_routes':'regress/population_work_routes.py',
    'f6_population_preflight':'regress/f6_population_preflight.py',
    'f_observer_legacy_scope':'regress/f_observer_legacy_scope.py',
    'f_mode_boundary_inventory':'regress/f_mode_boundary_inventory.py',
    'f5_reaction_source':'regress/f5_reaction_source.py',
    'f_scene_design_adoption':'regress/f_scene_design_adoption.py',
    'sound_weather_fact':'regress/sound_weather_fact.py',
    'sound_weather_residual':'regress/sound_weather_residual.py',
    'f_legacy_background_projection_work_order':'regress/f_legacy_background_projection_work_order.py',
    'f_environment_prop_set_state':'regress/f_environment_prop_set_state.py',
    'source_weather_evidence': 'regress/source_weather_evidence.py', 'precipitation_lineage': 'regress/precipitation_lineage.py',
    'source_profile_routes': 'regress/source_profile_routes.py',
    'f6_turn_authority': 'regress/f6_turn_authority.py',
    'c3_pack': 'regress/c3_pack.py', 'e3_backgrounds': 'regress/e3_backgrounds.py', 'e3_background_gate': 'regress/e3_background_gate.py','background_contracts':'regress/f_background_contracts.py',
    'source_held_support':'regress/source_held_support.py',
    'finite_prop_contact':'regress/finite_prop_contact.py',
    'prop_rest_anchor':'regress/prop_rest_anchor.py',
    'offscreen_transit':'regress/offscreen_transit.py',
    'f6_population_native':'regress/f6_population_native.py',
    'f6_world_on_record': 'regress/f6_world_on_record.py','f6_plan_world':'regress/f6_plan_world.py','world_source_proof':'regress/world_source_proof.py','dag_runner_adapter':'regress/dag_runner_adapter.py','f4_provider_guard':'regress/f4_provider_guard.py', 'actor_source_presence':'regress/actor_source_presence.py','source_actor_state_scope':'regress/source_actor_state_scope.py','actor_condition_continuity':'regress/actor_condition_continuity.py','f6_actor_state': 'regress/f6_actor_state.py', 'f6_air': 'regress/f6_air.py',
    'f6_motion': 'regress/f6_motion.py', 'f6_motion_worker': 'regress/f6_motion_worker.py', 'f6_wind_adapter': 'regress/f6_wind_adapter.py','wind_physical':'regress/f_wind_physical.py','wind_worker':'regress/f_wind_worker.py','air_invariants':'regress/f_air_invariants.py','visibility_worker':'regress/visibility_worker.py',
    'final_on_record':'regress/final_on_record.py','semantic_on_record':'regress/f_semantic_on_record.py','f_world_tracks_worker':'regress/f_world_tracks_worker.py','mux_worker':'regress/mux_worker.py','mux_execute':'regress/mux_execute.py','sound_master':'regress/sound_master.py','manager':'regress/manager.py','dag_scheduler':'regress/dag_scheduler.py','f8': 'regress/f8_finish.py', 'f8_bloodshot_scene': 'regress/f8_bloodshot_scene.py', 'f8_bloodshot_layers': 'regress/f8_bloodshot_layers.py', 'f8_bloodshot_worker':'regress/f8_bloodshot_worker.py',
    'narration_cut_sound':'regress/narration_cut_sound.py',
    'f8_sound_worker': 'regress/f8_sound_worker.py','terminal_contact':'regress/terminal_contact.py', 'f5_reader_launch': 'regress/f5_reader_launch.py', 'f5_narration': 'regress/f5_narration.py',
    'f3_takeover': 'regress/f3_takeover.py', 'f_integration': 'regress/f_integration.py', 'f3_reuse': 'regress/f3_reuse.py',
    'f_routes': 'regress/f_routes.py', 'f6_camera_gate': 'regress/f6_camera_gate.py', 'f6_metric_layout': 'regress/f6_metric_layout.py',
    'f5_chapter_reader_bridge': 'regress/f5_chapter_reader_bridge.py',

}
UNTOUCHED = 'untouched'                                 # the fault test also asserts that the same data without the fault passes
DEFAULT = 'number in the checker; a working default, not calibrated on measured footage'
LOGIC = 'exact; no number to tune'
BY_MODEL = 'none: an image model gives the verdict'


def rule(id, purpose, unit, tolerance, controls='', faults='', **over):
    return dict(id=id, purpose=purpose, unit=unit, tolerance=tolerance, controls=controls, faults=faults, **over)


def stated_version(file, _cache={}):
    """the VERSION a gate module states, or RULES in modules from before the contract"""
    path = R / file
    if path not in _cache:
        body = ast.parse(path.read_text()).body if path.is_file() else []
        said = {t.id: n.value.value for n in body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) for t in n.targets if isinstance(t, ast.Name)}
        _cache[path] = said.get('VERSION') or said.get('RULES')
    return _cache[path]


def family(name, file, func, applies_to, inputs, department, rules, gate='', severity='block', tolerance_source=DEFAULT):
    """rows of one family with what they share filled in. ids become name/ID: INT-01 exists in two modules and means two things"""
    out = []
    for r in rules:
        faults = r['faults'].split()
        controls = [f'{f}#{UNTOUCHED}' for f in faults] if r['controls'] == UNTOUCHED else r['controls'].split()
        row = dict(family=name, applies_to=applies_to, inputs=inputs, department=department, severity=severity, tolerance_source=tolerance_source)
        row.update(r)
        where = row.pop('at', None) or f'{file}:{func}'
        row.update(id=f"{name}/{r['id']}", emits=r['id'], token=row.pop('token', r['id']), controls=controls, faults=faults, gate=gate, checker=where, version=stated_version(where.partition(':')[0]), legacy=True)
        out.append(row)
    return out


MOVEMENT = family('movement', 'gates/movement.py', 'check', ['character'], ['bake', 'plan'], 'animation', gate='movement', rules=[
    rule('MOV-00', 'every figure in every frame is whole: finite joints and a complete rig report', 'field', 'none missing', UNTOUCHED, 'm1:MOV-N8 m1:MOV-N10 m1:MOV-N11 m1:MOV-N12', tolerance_source=LOGIC),
    rule('MOV-01', 'nothing goes through the floor', 'm', 'in checker', UNTOUCHED, 'm1:MOV-N1', applies_to=['support']),
    rule('MOV-02', 'no joint moves faster than a body can', 'm/s', 'hip 9.5, head 11, hands and feet 17; x1.2 under an authored force', 'm1:MOV-P1', 'm1:MOV-N2 m1:MOV-N3', applies_to=['joint']),
    rule('MOV-03', "the rig REPORTS it reached what it was asked to reach (the rig's own account, not a measurement)", 'm', 'in checker', 'm1:MOV-P2 m1:MOV-R1', 'm1:MOV-N4 m1:MOV-N5', applies_to=['contact']),
    rule('MOV-04', 'the head turns no further from the chest than a neck allows', 'deg', '80', 'm1:MOV-P3', 'm1:MOV-N6', applies_to=['body-part']),
    rule('MOV-05', 'two heads, or two bodies, are never in the same place', 'm', 'in checker', UNTOUCHED, 'm1:MOV-N7', applies_to=['collision']),
    rule('MOV-06', 'who is in the picture in each shot', 'person', 'reported only', applies_to=['composition'], severity='report', note='by design it never fails, so it cannot have a fault case'),
    rule('MOV-08', 'no limb changes length', 'share of length', '0.03', 'm1:MOV-R1', 'm1:MOV-N9 m2:LIMB-04', applies_to=['body-part']),
    rule('MOV-09', 'every limb measures the rest length in the approved rig contract', 'share of length', "the contract's own tol", 'm1:RIG-P1 m1:RIG-P2 m1:RIG-P3 m1:RIG-P4', 'm1:RIG-N1 m1:RIG-N2 m1:RIG-N3 m1:RIG-N4 m1:RIG-N5 m1:RIG-N6 m1:RIG-N7', at='gates/rigcontract.py:compare', applies_to=['body-part'], tolerance_source='the signed model sheet'),
    rule('MOV-10', 'no knee or elbow changes the side it bends to from one frame to the next', 'deg per frame', '90; 45 for a jump or a pop; 30 while the end is held still', 'm2:CHK-01 m2:CHK-03 m2:CHK-08', 'm2:CHK-02 m2:CHK-04 m2:CHK-07 m2:CHK-09', at='gates/movement.py:limb_motion', applies_to=['joint'], note='the limit is per frame, so it means something else at another frame rate'),
    rule('MOV-11', 'no knee or elbow opens or closes faster than a body can, or snaps back', 'deg/s', 'knee 2000, elbow 2500', 'm2:CHK-01', 'm2:CHK-05 m2:CHK-07', at='gates/movement.py:limb_motion', applies_to=['joint']),
    rule('MOV-12', 'the plan, not the rig, chose the side a limb bends to', 'frame', 'none chosen by the rig', 'm2:CHK-01 m2:SEQ-01', 'm2:CHK-06', at='gates/movement.py:limb_motion', applies_to=['joint'], severity='review', tolerance_source=LOGIC),
    rule('MOV-13', 'every arm and leg can be measured in every frame', 'frame', 'none unmeasured', f'm2:CHK-10#{UNTOUCHED}', 'm2:CHK-10 m2:CHK-11', at='gates/movement.py:limb_motion', applies_to=['body-part'], tolerance_source=LOGIC),
])

BLOCKING = family('blocking', 'gates/blocking.py', 'check', ['character'], ['bake', 'plan'], 'animation', gate='blocking', rules=[
    rule('BLK-01', 'braking distance fits the speed', 'm', 'd = v^2/2a, a = 7 m/s^2', f'reg:REG-05#{UNTOUCHED}', 'reg:REG-05', note='REG-05 accepts BLK-01 or BLK-02, so it does not prove BLK-01 alone'),
    rule('BLK-02', 'no instant stop or start', 'm/s^2', '7', 'm0:PHY-00', 'm0:PHY-01 m0:PHY-02 m0:PHY-04 m0:PHY-05 m0:PHY-06 m0:PHY-07'),
    rule('BLK-03', 'no body passes through another', 'm', 'in checker', f'reg:REG-06#{UNTOUCHED}', 'reg:REG-06', applies_to=['collision']),
    rule('BLK-04', 'no position jump', 'm per frame', 'in checker', 'm2:BLK-PART', 'm2:BLK-PART reg:REG-04'),
    rule('BLK-05', 'planted feet do not slide', 'm per frame', 'in checker; per frame, so a slow slide passes', 'm0:PHY-00', 'm0:PHY-08 m0:PHY-10 m0:PHY-11 m0:PHY-12', applies_to=['support']),
    rule('BLK-06', 'slow unheld standing pelvis stays within a horizontal proxy distance of ankle midpoint; excess requires review', 'm', '0.42', 'f_legacy_balance_joint_source:test_balance', 'f_legacy_balance_joint_source:test_balance', applies_to=['support']),
    rule('BLK-07', 'no jerk at the keys of a ground path', 'm/s^2', '7', 'm2:PATH-05', 'm2:PATH-05', at='gates/blocking.py:paths'),
    rule('BLK-08', 'no limb inside another person', 'm', 'trunk .06 fail / .10 review, head .07 / .11', 'm2:BLK-08a', 'm2:BLK-08a m2:BLK-08b reg:REG-10', applies_to=['collision']),
    rule('FRC-04', 'a body off the ground falls', 'm/s^2', 'at least 5 downward', 'm0:PHY-14 m0:PHY-16', 'm0:PHY-13 m0:PHY-15', applies_to=['force']),
])

CONTACT = family('contact', 'gates/interaction_check.py', 'events', ['contact'], ['bake', 'plan'], 'animation', gate='contact', rules=[
    rule('INT-01', 'the one who arrives slows before the touch, and the reach is on screen', 'm', 'reach .10, keep .14', f'reg:REG-01#{UNTOUCHED}', 'reg:REG-01', note='REG-01 accepts any of four rules, so it does not prove this one alone'),
    rule('INT-02', 'the hand reaches what it holds and stays on it', 'm', 'reach .10, keep .14', f'reg:REG-03#{UNTOUCHED}', 'reg:REG-03'),
    rule('INT-03', 'load transfer: the held body moves into the support and the supporter gives', 'm', '.04 / .012', f'reg:REG-02#{UNTOUCHED}', 'reg:REG-02'),
    rule('INT-04', 'after the touch both keep a foot or knee on the ground', 'm', '.16', f'reg:REG-07#{UNTOUCHED}', 'reg:REG-07', applies_to=['support']),
    rule('INT-05', 'nobody runs past the person they help, nobody jumps', 'm', 'in checker', f'reg:REG-01#{UNTOUCHED}', 'reg:REG-01 reg:REG-04', note='both tests accept other rules too'),
])

TIMELINE = family('timeline', 'gates/timeline.py', 'check_bake', ['frame'], ['bake', 'plan'], 'editing', gate='timeline', tolerance_source=LOGIC, rules=[
    rule('TL-01', 'the movement data has every frame', 'frame', 'none missing', UNTOUCHED, 'm0:REG-10'),
    rule('TL-02', 'no frame of the movement data is repeated or out of order', 'frame', 'none', UNTOUCHED, 'm0:REG-10b'),
    rule('TL-03', 'shots follow each other with no gap or overlap', 's', 'none', UNTOUCHED, 'm0:REG-10c', at='gates/timeline.py:check_plan', applies_to=['shot'], inputs=['plan']),
    rule('TL-04', 'the delivered film has exactly the planned frames', 'frame', 'none', 'm0:REG-10d', 'm0:REG-10d m0:REG-10e', at='gates/timeline.py:check_video', applies_to=['export'], inputs=['film']),
    rule('TL-05', 'every shot is a whole number of frames', 'frame', 'none', f'm0:REG-10f#{UNTOUCHED}', 'm0:REG-10f', at='gates/timeline.py:check_rows', applies_to=['shot'], inputs=['plan']),
    rule('TL-06', 'rounding shots does not make the film drift', 'frame', 'in checker', f'm0:REG-10g#{UNTOUCHED}', 'm0:REG-10g', at='gates/timeline.py:check_rows', applies_to=['export'], inputs=['plan']),
])

CONTINUITY = family('continuity', 'gates/continuity.py', 'check', ['cut'], ['bake', 'plan'], 'layout', gate='continuity', rules=[
    rule('CON-01', 'a hold does not let go in the middle of a shot without a release', 'm', 'touch .10, keep .14', UNTOUCHED, 'm0:REG-12b', applies_to=['contact']),
    rule('CON-02', 'a declared release leaves gradually', 'm per frame', '.15', 'm0:POS-03', 'm0:REG-12c', applies_to=['contact']),
    rule('CUT-01', 'people stay in place across a cut', 'm', 'in checker', 'm0:POS-02', 'm0:REG-11'),
    rule('CUT-02', 'nobody vanishes on a cut without an exit', 'person', 'none', 'm0:POS-05', 'm0:REG-13c', tolerance_source=LOGIC),
    rule('CUT-03', 'a hold carries across a cut', 'm', 'keep .14', 'm0:POS-03', 'm0:REG-12'),
    rule('PRES-01', 'everyone the shot names is in the movement data', 'person', 'none missing', 'm0:POS-04', 'm0:REG-13 m0:REG-13b', applies_to=['character'], tolerance_source=LOGIC),
    rule('PRES-02', 'nobody appears in view without a visible cause', 'person', 'none', 'm0:POS-09', 'm0:REG-13d m0:REG-13e', applies_to=['character'], tolerance_source=LOGIC),
    rule('PRES-03', 'something that forms does so where and when the plan says', 'm', '.1 / .06', 'm2:PRES-03', 'm2:PRES-03', at='gates/continuity.py:formed', applies_to=['effect']),
])

COMPOSITION = family('composition', 'gates/composition.py', 'check', ['composition'], ['bake', 'plan', 'panel records'], 'layout', gate='composition', rules=[
    rule('CMP-00', "a shot made from a panel has that panel's record, and the record shows the shot's subject", 'record', 'none missing', 'm8:CMP-P1', 'm8:CMP-N4 m8:CMP-N5', tolerance_source=LOGIC, applies_to=['panel']),
    rule('CMP-01', 'the shot size the plan states is the size the record states', 'size name', 'same', 'm8:CMP-P1', 'm8:CMP-N1 m8:CMP-N1c', tolerance_source=LOGIC),
    rule('CMP-02', "the size the record states is what the camera shows", 'head share of picture height', 'camera gate SIZE bands, edge .10', 'm8:CMP-P1', 'm8:CMP-N1 m8:CMP-N1b', applies_to=['composition', 'lens']),
    rule('CMP-03', 'the subject faces the side of the screen the record says', 'side', 'exact', 'm8:CMP-P1', 'm8:CMP-N2 m8:CMP-N2b', applies_to=['screen-direction']),
    rule('CMP-04', 'the subject sits in the same third of the frame as in the panel', '% of width', '38 / 62', 'm8:CMP-P1', 'm8:CMP-N3'),
    rule('CMP-05', 'in a full shot the subject is in the picture from head to foot', 'share of frames', '.10', 'm8:CMP-P2', 'm8:CMP-N6 m8:CMP-N8'),
    rule('CMP-06', 'the subject is seen from the side the record says', 'deg', 'band of the view, edge 10', 'm8:CMP-P1', 'm8:CMP-N7'),
    rule('CMP-07', "the subject has a head to measure in the shot's frames", 'frame', 'in checker', 'm8:CMP-N8', 'm8:CMP-N8 m8:CMP-W3'),
])

ACTORS = family('actors', 'gates/world_actors.py', 'check', ['character'], ['bake', 'plan'], 'animation', gate='actors', rules=[
    rule('WLD-01', 'every actor has a complete state for every frame they exist, and nobody the plan names is missing', 'person', 'none missing', 'm6:WLD-P1 m6:WLD-P2', 'm6:WLD-N9 m6:WLD-N10', at='gates/world_actors.py:w01', applies_to=['character', 'physical-state'], tolerance_source=LOGIC),
    rule('WLD-02', 'someone conscious who barely moves has a reason, breathes, and looks where the plan says', 'm/s, s, m', 'under .06 for 3 s; breath .004', 'm6:WLD-P1 m6:WLD-P2', 'm6:WLD-N1 m6:WLD-N2 m6:WLD-N3 m6:WLD-N4 m6:WLD-N5', at='gates/world_actors.py:w02', applies_to=['character', 'eyeline']),
    rule('WLD-03', 'someone conscious within reach of an event answers it, or the plan says why not', 's', '.1 to 1.2 after it', 'm6:WLD-P3 m6:WLD-P4 m6:WLD-P5', 'm6:WLD-N6', at='gates/world_actors.py:w03', applies_to=['reaction']),
    rule('WLD-04', 'nobody jumps, vanishes or appears between two frames, on screen or off', 'm/s', '16', 'm6:WLD-P6', 'm6:WLD-N7 m6:WLD-N8', at='gates/world_actors.py:w04'),
    rule('WLD-05', 'the body has the posture the state says and does nothing the state forbids', 'share of time', '.7', UNTOUCHED, 'm6:WLD-N11', at='gates/world_actors.py:w05', applies_to=['character', 'physical-state']),
    rule('WLD-06', 'two actors do not move as copies of each other', 'm', '.01 over 2 s', 'm6:WLD-N12', 'm6:WLD-N12', at='gates/world_actors.py:w06'),
    rule('WLD-07', 'states that are our own choice, not from the source, are listed for a person', 'state', 'all listed', f'm6:WLD-R4#{UNTOUCHED}', 'm6:WLD-R4', at='gates/world_actors.py:w07', severity='review', tolerance_source=LOGIC),
])

AIR = family('air', 'world/air.py', 'check', ['wind'], ['air tracks', 'world file'], 'effects', rules=[
    rule('AIR-00', 'the tracks are whole: every entity, every frame, every number finite', 'frame', 'none missing', UNTOUCHED, 'm7:AIR-N13', tolerance_source=LOGIC, applies_to=['wind', 'particles']),
    rule('AIR-01', 'everything the air can move has a known material and attachment', 'field', 'none missing', 'm7:AIR-P1', 'm7:AIR-N9 m7:AIR-N11', tolerance_source=LOGIC, applies_to=['material', 'attachment']),
    rule('AIR-02', 'an exposed thing that can move does move in an air event', 'm', '.02', 'm7:AIR-P1', 'm7:AIR-N1 m7:AIR-N10'),
    rule('AIR-03', 'it moves the way the air goes there', 'deg', '60', 'm7:AIR-P1', 'm7:AIR-N2'),
    rule('AIR-04', 'a rigid thing does not move; a sheltered one moves less', 'share', '.5', 'm7:AIR-P3 m7:AIR-P4', 'm7:AIR-N7 m7:AIR-N12'),
    rule('AIR-05', 'a root stays on its anchor and a strand keeps its length', 'm, share', '.001, .03', 'm7:AIR-P3', 'm7:AIR-N6', applies_to=['attachment']),
    rule('AIR-06', 'nothing moves before the air does, and things settle after it', 's', '4, to .35', 'm7:AIR-P1', 'm7:AIR-N4 m7:AIR-N5'),
    rule('AIR-07', 'with no air moving, nothing moves', 'm', '.004', 'm7:AIR-P5', 'm7:AIR-N3'),
    rule('AIR-08', 'no jumps between frames, and grains are never recreated', 'm/s', '12', 'm7:AIR-N8', 'm7:AIR-N8', applies_to=['particles', 'wind']),
])

DESIGN = family('design', 'design/provenance.py', 'check', ['asset'], ['design set', 'image'], 'design', tolerance_source=LOGIC, rules=[
    rule('DSN-01', 'the set file is well formed', 'field', 'none wrong', 'm3:D01-P', ' '.join(f'm3:D01-N{n}' for n in range(1, 11))),
    rule('DSN-02', 'every asset file exists, is a picture, and has its declared size and SHA-256', 'file', 'exact', 'm3:D02-P', 'm3:D02-N1 m3:D02-N2 m3:D02-N3 m3:D02-N4', at='design/provenance.py:files_rule'),
    rule('DSN-03', 'every asset cites a source panel region, or says it is inferred and why', 'asset', 'none missing', 'm3:D03-P', ' '.join(f'm3:D03-N{n}' for n in range(1, 11)), at='design/provenance.py:sources_rule', applies_to=['asset', 'panel']),
    rule('DSN-04', 'the set is complete: four views and a neutral expression; a prop has a view and what it attaches to', 'view', 'none missing', 'm3:D04-P m3:D04-P2', ' '.join(f'm3:D04-N{n}' for n in range(1, 10)), at='design/provenance.py:complete_rule', applies_to=['character', 'prop']),
    rule('DSN-05', 'the turnaround views agree with each other, measured from the pixels', 'share', '.02, never above .05', 'm3:D05-P m3:D05-P2', ' '.join(f'm3:D05-N{n}' for n in range(1, 9)), at='design/provenance.py:views_rule', applies_to=['character'], tolerance_source=DEFAULT),
    rule('DSN-06', 'the model sheet names these views as parents and its bone lengths follow from their landmarks', 'share', '.02, never above .05', 'm3:D06-P m3:D06-P2 m3:D06-P3 m3:D06-P4', ' '.join(f'm3:D06-N{n}' for n in range(1, 15)), at='design/provenance.py:sheets_rule', applies_to=['character', 'body-part'], tolerance_source=DEFAULT),
    rule('DSN-07', 'the approval covers exactly these files and this data', 'record', 'exact', 'm3:D07-P1 m3:D07-P2', ' '.join(f'm3:D07-N{n}' for n in range(1, 7)), at='design/provenance.py:approval_rule'),
])

EXPOSURE = family('exposure', 'finish/exposure.py', 'problems', ['exposure'], ['exposure sheet', 'image'], 'animation', rules=[
    rule('EXP-01', 'the sheet can be read and uses known layer kinds and motion classes', 'field', 'none wrong', 'm4:EXP-P1', ' '.join(f'm4:EXP-01-N{n}' for n in range(1, 9)), tolerance_source=LOGIC),
    rule('EXP-02', 'every frame of every layer shows exactly one drawing', 'frame', 'none missing', 'm4:EXP-P1', ' '.join(f'm4:EXP-02-N{n}' for n in range(1, 6)), at='finish/exposure.py:_coverage', tolerance_source=LOGIC),
    rule('EXP-03', 'no drawing is held longer than its motion class allows; a hold has a reason', 'frames held', 'cadence table in the checker', 'm4:EXP-P1 m4:EXP-03-P2 m4:EXP-03-P3', 'm4:EXP-03-N1 m4:EXP-03-N2 m4:EXP-03-N3', at='finish/exposure.py:_cadence', applies_to=['exposure', 'key-pose', 'breakdown', 'inbetween'], tolerance_source="the owner's cadence table"),
    rule('EXP-04', 'two neighbouring drawings with different ids are different pictures', 'level, pixels', '2, 4', 'm4:EXP-P1', 'm4:EXP-04-N1 m4:EXP-04-N2 m4:EXP-04-N3', at='finish/exposure.py:_genuine', applies_to=['inbetween', 'exposure']),
    rule('EXP-05', 'every drawing file is there with its declared size and hash', 'file', 'exact', 'm4:EXP-P1', ' '.join(f'm4:EXP-05-N{n}' for n in range(1, 7)), at='finish/exposure.py:_files', tolerance_source=LOGIC),
    rule('EXP-06', 'every character drawing names the design set and the movement it was drawn from', 'record', 'none missing', 'm4:EXP-P1', ' '.join(f'm4:EXP-06-N{n}' for n in range(1, 6)), at='finish/exposure.py:_origin', tolerance_source=LOGIC),
])

LAYERS = family('layers', 'finish/layers.py', 'check', ['layer'], ['layer', 'image'], 'compositing', tolerance_source=LOGIC, rules=[
    rule('LAY-01', 'the stack can be read, with layers in the allowed order of kinds', 'field', 'none wrong', 'm4:LAY-P1', ' '.join(f'm4:LAY-01-N{n}' for n in range(1, 9))),
    rule('LAY-02', 'every file is there, is the canvas size and has its declared hash', 'file', 'exact', 'm4:LAY-P1', ' '.join(f'm4:LAY-02-N{n}' for n in range(1, 7))),
    rule('LAY-03', 'the bottom layer is opaque on every frame', 'pixel', 'none transparent', 'm4:LAY-P1', 'm4:LAY-03-N1 m4:LAY-03-N2', applies_to=['layer', 'environment']),
    rule('LAY-04', 'compositing a frame twice gives the same bytes', 'frame', 'exact', 'm4:LAY-04-P1 m4:LAY-04-P2', 'm4:LAY-04-N1 m4:LAY-04-N2', applies_to=['layer', 'frame']),
    rule('LAY-05', 'a layer is visible where its exposure sheet shows a drawing', 'pixel', 'at least one', 'm4:LAY-P1', 'm4:LAY-05-N1'),
    rule('EXPORT-01', 'the export folder holds exactly the frames its manifest lists, and no input has changed', 'frame', 'exact', 'm4:EXPORT-P1', ' '.join(f'm4:EXPORT-N{n}' for n in range(1, 10)), at='finish/layers.py:verify', applies_to=['export', 'frame']),
])

ASSEMBLE = family('assemble', 'finish/assemble.py', 'shot', ['layer'], ['layer', 'image', 'bake'], 'compositing', rules=[
    rule('ASM-01', 'the guide pack was made from this movement and this plan', 'file', 'exact', 'm5:ASM-P1', 'm5:ASM-N2 m5:ASM-N3 m5:ASM-N3b m5:BKD-N3', tolerance_source=LOGIC),
    rule('ASM-02', 'every layer has a drawing from the first frame the guides show it', 'drawing', 'none missing', 'm5:GRP-P1', 'm5:ASM-N1 m5:ASM-N5 m5:GRP-N2', tolerance_source=LOGIC),
    rule('ASM-03', 'two actors who overlap keep the same front-to-back order through the shot', 'order', 'exact', tolerance_source=LOGIC),
    rule('ASM-05', 'a painted background plate was given', 'plate', 'one', 'm5:BKD-P1', applies_to=['environment'], severity='review', tolerance_source=LOGIC, note='a missing plate is only sent to a person, and the test that shows it is a control for other rules'),
    rule('ASM-06', "the plate sits on the set as each frame's camera sees it", 'pixel', '1.5', 'm5:BKD-P1', 'm5:BKD-N1 m5:BKD-N2', at='finish/assemble.py:depth_check', applies_to=['environment', 'terrain']),
    rule('ASM-07', 'the plate has paint for the whole frame', 'share of frame', '.005', 'm5:BKD-P1', 'm5:BKD-P2 m5:BKD-N4', applies_to=['environment']),
    rule('ASM-08', 'every layer was drawn over this guide pack, or one in which its actor is unchanged', 'file', 'exact', 'm5:LIN-P1', 'm5:LIN-N1 m5:LIN-N2', at='finish/assemble.py:lineage', tolerance_source=LOGIC),
    rule('ASM-09', 'the prop layer has paint where the camera sees each loose thing', 'share', '.8', 'm5:PRP-P1', 'm5:PRP-N1 m5:PRP-N2', at='finish/assemble.py:props_check', applies_to=['prop']),
    rule('ASM-10', 'a conscious actor is not one held drawing for long', 'frame', '24', 'm6:ASM-10', 'm6:ASM-10', at='finish/assemble.py:alive', applies_to=['exposure']),
    rule('VID-01', 'the video decodes to exactly the exported frames, in order', 'level of 255', '2.5', 'm5:ASM-P1', 'm5:VID-N1', at='finish/assemble.py:film', applies_to=['export', 'frame']),
    rule('GDE-01', "every joint lies near its actor in that actor's own guide picture", 'pixel', '14', 'm5:GDE-P1', 'm5:GDE-N1', at='finish/guides.py:agree', applies_to=['asset']),
])

ART_WORKER = family('art_worker', 'finish/art_worker.py', 'do_sheet', ['asset'], ['image', 'guide'], 'drawing', rules=[
    rule('WRK-00', 'the job is complete and bound to its guide, else no drawing is spent on it', 'file', 'exact', 'm10:WRK-P1', 'm10:WRK-N1', tolerance_source=LOGIC),
    rule('WRK-01', 'a picture of the right shape came back', 'picture', 'exact', 'm10:WRK-P1', 'm10:WRK-N2 m10:WRK-N3', tolerance_source=LOGIC),
    rule('WRK-02', 'each cel has paint and is not cut by its window', 'share of border', '.012', 'm10:WRK-P1', 'm10:WRK-N4', at='finish/art_worker.py:measure'),
    rule('WRK-03', "the cel's silhouette is where its own guide's is", 'head heights', '.5 pass, 1.0 fail; size .72 to 1.4', 'm10:WRK-P1', 'm10:WRK-N5 m10:WRK-N6', at='finish/art_worker.py:measure'),
    rule('WRK-04', "the cel's overall colour is the anchor's", 'Lab units', '12', 'm10:WRK-P10', 'm10:WRK-P10', severity='review'),
])

ART_ACTORS = family('art_actors', 'finish/art_actors.py', 'check', ['character'], ['image', 'landmarks', 'guide'], 'drawing', rules=[
    rule('ART-00', 'the observation record names a shot, frames, canvas and the hash of the drawing', 'record', 'exact', 'm9:ART-P1', 'm9:ART-N7', tolerance_source=LOGIC),
    rule('ART-01', 'every member of a drawing has a record of their own', 'person', 'none missing', 'm9:ART-P1', 'm9:ART-N5 m9:ART-N7', tolerance_source=LOGIC),
    rule('ART-02', 'each landmark is a known point on paint, and a claimed occlusion is true', 'head heights', 'uncertainty .25', 'm9:ART-P4', 'm9:ART-N6 m9:ART-N6b m9:ART-N7 m9:ART-N13', applies_to=['joint']),
    rule('ART-03', 'an observed point is where the guide puts that joint', 'head heights', '.5 pass, 1.0 fail', 'm9:ART-P2', 'm9:ART-N9', applies_to=['joint']),
    rule('ART-04', 'the drawing moves as the guide moves', 'share of motion', 'at least .45, within .6', 'm9:ART-P1', 'm9:ART-N1 m9:ART-N2 m9:ART-N3 m9:ART-N10', applies_to=['character', 'inbetween']),
    rule('ART-05', 'head, pelvis, wrists and ankles in view are observed', 'landmark', 'none missing', 'm9:ART-P1', 'm9:ART-W3', applies_to=['body-part'], tolerance_source=LOGIC),
    rule('ART-06', "landmarks are not the guide's own numbers copied", 'pixel', '.25', 'm9:ART-P1', 'm9:ART-N4 m9:ART-N4c'),
    rule('ART-07', "everybody on the plan's own list is observed on every frame it names", 'exposure', 'none missing', 'm9:ART-P5', 'm9:ART-N11 m9:ART-N12 m9:ART-N14', applies_to=['character', 'exposure'], tolerance_source=LOGIC),
])

SEQUENCE = family('sequence', 'qa/sequence.py', 'check', ['inbetween'], ['image', 'observations', 'guide'], 'animation', rules=[
    rule('SEQ-00', 'there are at least two drawings to compare', 'drawing', '2', 'm11:SEQ-P1', tolerance_source=LOGIC),
    rule('SEQ-01', "the colour of hair, skin and costume stays the actor's own", 'Lab distance', '5 review, 10 fail', 'm11:SEQ-P1', 'm11:SEQ-N1', applies_to=['costume', 'character']),
    rule('SEQ-02', 'the head keeps its size against the guide', 'share', '.15 / .30', 'm11:SEQ-P1', 'm11:SEQ-N2', applies_to=['body-part', 'inbetween']),
    rule('SEQ-03', 'the figure keeps its size against the guide', 'share', '.08 / .16', 'm11:SEQ-P1', 'm11:SEQ-N3'),
    rule('SEQ-04', 'nothing jumps one way and straight back', 'head heights', '.2', 'm11:SEQ-P1', 'm11:SEQ-N4'),
    rule('SEQ-05', 'every head, hand and foot in view has paint near it', 'limb', 'none missing', 'm11:SEQ-P1', 'm11:SEQ-N5', applies_to=['body-part']),
    rule('SEQ-06', "no paint further from the guide's limbs than hair and cloth reach", 'head heights', '1.5', 'm11:SEQ-P1', 'm11:SEQ-N6', applies_to=['body-part', 'costume']),
    rule('SEQ-07', 'the face is on the side of the head the guide faces', 'share of head', '.2', 'm11:SEQ-P7', 'm11:SEQ-N7', applies_to=['facial-feature', 'eyeline']),
    rule('SEQ-08', 'drawings change while the guide moves and hold while it holds', 'overlap', '.97', 'm11:SEQ-P1', 'm11:SEQ-N8', applies_to=['inbetween', 'exposure']),
    rule('SEQ-09', "the figure's middle travels as the guide's does", 'head heights', 'in checker', 'm11:SEQ-P1', 'm11:SEQ-N9'),
])

INTAKE = family('intake', 'series/intake.py', 'manifest', ['panel'], ['source pages', 'script'], 'story', tolerance_source=LOGIC, rules=[
    rule('INT-01', 'panel ids are well formed, unique and in reading order', 'panel', 'none wrong', f'm12:M12-04#{UNTOUCHED}', 'm12:M12-04'),
    rule('INT-02', 'every panel has a crop picture on disk', 'panel', 'none missing', f'm12:M12-04#{UNTOUCHED}', 'm12:M12-04 m12:M12-05'),
    rule('INT-03', 'a crop is the file listed, at the size described', 'file', 'same SHA-256', f'm12:M12-04#{UNTOUCHED}', 'm12:M12-04'),
    rule('INT-04', 'the script and segments name only panels that exist', 'panel', 'none wrong', f'm12:M12-04#{UNTOUCHED}', 'm12:M12-04', applies_to=['panel', 'narration']),
    rule('INT-05', "an analysis record names a panel that exists and states that panel's size", 'record', 'exact'),
    rule('INT-06', 'every art panel has an analysis record', 'panel', 'none missing', f'm12:M12-03#{UNTOUCHED}', 'm12:M12-03'),
])

SERIES = family('series', 'series/registry.py', 'validate', ['asset'], ['series registry'], 'design', tolerance_source=LOGIC, rules=[
    rule('SER-01', 'an entry has an id, a known kind and a known status', 'entry', 'none wrong', f'm12:M12-09#{UNTOUCHED}', 'm12:M12-09'),
    rule('SER-02', 'source-confirmed has evidence with chapter, panel and a SHA-256', 'entry', 'none missing', f'm12:M12-09#{UNTOUCHED}', 'm12:M12-09'),
    rule('SER-03', 'source-confirmed on text records alone is said to be so', 'entry', 'all listed', f'm12:M12-10#{UNTOUCHED}', 'm12:M12-10', severity='review'),
    rule('SER-04', 'inferred says from what; designed says why', 'entry', 'none missing', f'm12:M12-09#{UNTOUCHED}', 'm12:M12-09'),
    rule('SER-05', 'a character has a level 1, 2 or 3', 'entry', 'none missing', f'm12:M12-10#{UNTOUCHED}', 'm12:M12-10', applies_to=['character']),
    rule('SER-06', 'a costume or state names an owner that exists', 'entry', 'none wrong', f'm12:M12-09#{UNTOUCHED}', 'm12:M12-09', applies_to=['costume']),
    rule('SER-07', 'an asset names its files with hashes, and an approval covers exactly those files', 'file', 'exact', f'm12:M12-15#{UNTOUCHED}', 'm12:M12-15'),
    rule('SER-08', "an asset's files are on disk with the recorded hashes", 'file', 'exact', f'm12:M12-21#{UNTOUCHED}', 'm12:M12-21', at='series/registry.py:Registry.check'),
    rule('SER-09', "evidence points at a panel of a registered chapter, with that panel's hash", 'panel', 'exact', f'm12:M12-21#{UNTOUCHED}', 'm12:M12-21', at='series/registry.py:Registry.check', applies_to=['asset', 'panel']),
    rule('SER-10', 'an asset is current', 'asset', 'exact', 'm12:M12-20', 'm12:M12-19', at='series/registry.py:Registry.check'),
    rule('SER-11', 'nothing first seen after a chapter is given to that chapter', 'asset', 'none', f'm12:M12-17#{UNTOUCHED}', 'm12:M12-17', at='series/registry.py:Registry.design_asset'),
    rule('SER-12', 'a draft asset is not the approved design', 'asset', 'none', f'm12:M12-13#{UNTOUCHED}', 'm12:M12-13', at='series/registry.py:Registry.check'),
])

PANEL_COVERAGE = family('coverage', 'plan/coverage.py', 'coverage', ['panel'], ['plan', 'source pages'], 'story', gate='coverage', tolerance_source=LOGIC, rules=[
    rule('COV-01', 'a panel the narration script relies on is in a shot, or left out with a reason', 'panel', 'none missing', f'm0:REG-17#{UNTOUCHED}', 'm0:REG-17'),
    rule('COV-02', 'every other panel of the chapter is in a shot, or left out with a reason', 'panel', 'none missing'),
    rule('COV-03', 'a reason for leaving a panel out says something', 'characters', '8', f'm0:REG-17#{UNTOUCHED}', 'm0:REG-17b'),
    rule('COV-04', 'a shot is staged from a panel that exists', 'panel', 'none wrong', f'm0:REG-17#{UNTOUCHED}', 'm0:REG-17c', applies_to=['shot']),
    rule('COV-05', 'a carried panel names its shot, kind, line and reason', 'field', 'none missing', 'm0:POS-10', 'm0:REG-17d'),
    rule('COV-06', 'carried panels stay in story order', 'panel', 'none out of order', 'm0:POS-10', 'm0:REG-17e'),
    rule('COV-07', 'a shot is long enough for the words it carries', 'words/s', '3', 'm0:POS-10', 'm0:REG-17f', applies_to=['dialogue', 'narration'], tolerance_source=DEFAULT),
])


def camera(name, purpose, unit, tolerance, controls='', faults='', **over):
    return rule('CAM-' + name, purpose, unit, tolerance, controls, faults, token=name, **over)


CAMERA = family('camera', 'grey3d/camera_gate.py', 'run', ['camera-position'], ['bake', 'plan'], 'layout', gate='camera', rules=[
    camera('plan', 'each shot has nonempty beat, feeling, reason, composition and light fields', 'field', 'none missing', 'f_camera_legacy_numeric:test_plan', 'f_camera_legacy_numeric:test_plan', applies_to=['shot', 'light'], tolerance_source=LOGIC),
    camera('time', 'adjacent declared shot intervals do not gap or overlap', 's', 'none wrong', 'f_camera_legacy_numeric:test_time', 'f_camera_legacy_numeric:test_time', applies_to=['shot'], tolerance_source=LOGIC),
    camera('pacing', 'declared shot duration and consecutive same setup stay within four seconds', 's', '4', 'f_camera_legacy_numeric:test_pacing', 'f_camera_legacy_numeric:test_pacing', applies_to=['shot', 'cut']),
    camera('move', 'endpoint-based relative camera move classification matches declared mode', 'm', 'in checker', 'f_camera_legacy_numeric:test_move', 'f_camera_legacy_numeric:test_move', applies_to=['camera-move']),
    camera('smooth', 'no jerk', 'm/s^2', '22', UNTOUCHED, 'm1:CAM-N2', applies_to=['camera-move']),
    camera('ground', 'the camera stays above the floor', 'm', '.08', UNTOUCHED, 'm1:CAM-N1'),
    camera('focus', 'the person the shot is about is in the picture', 'share', 'in checker', UNTOUCHED, 'm1:CAM-N3', applies_to=['composition']),
    camera('size', 'median projected head-height proxy matches declared shot-size band', 'share of height', 'bands in the checker', 'f_camera_legacy_numeric:test_size', 'f_camera_legacy_numeric:test_size', applies_to=['composition', 'lens']),
    camera('headroom', 'end-of-shot approximate head top clears upper picture edge', 'share', 'in checker', 'f_camera_legacy_numeric:test_headroom', 'f_camera_legacy_numeric:test_headroom', applies_to=['composition']),
    camera('contact', 'declared contact joint projects inside canvas in at least 60% of sampled frames', 'share', 'in checker', 'f_camera_legacy_numeric:test_contact', 'f_camera_legacy_numeric:test_contact', applies_to=['composition', 'contact']),
    camera('angle', 'initial optical-axis elevation agrees with declared angle within legacy tolerance', 'deg', 'in checker', 'f_camera_legacy_numeric:test_angle', 'f_camera_legacy_numeric:test_angle'),
    camera('axis', 'screen direction is kept across cuts', 'side', 'exact', UNTOUCHED, 'm1:CAM-N7', applies_to=['screen-direction']),
    camera('jump cut', 'same-focus cut changes optical direction or measured size proxy sufficiently', 'deg', '30, and 1.5x size', 'f_camera_legacy_numeric:test_jump_cut', 'f_camera_legacy_numeric:test_jump_cut', applies_to=['cut']),
    camera('repeat', 'three consecutive declared size/angle/move tuples are not identical', 'shot', 'in checker', 'f_camera_legacy_numeric:test_repeat', 'f_camera_legacy_numeric:test_repeat', applies_to=['composition']),
])

JOINTS = family('joints', 'grey3d/joint_check.py', 'measure', ['joint'], ['bake'], 'animation', gate='joints', rules=[
    rule('JNT', 'measured elbow and knee bend, and hip bend/knee direction where chest direction exists, are within the legacy hard angle chart', 'deg', 'elbow 155, knee 155, hip flexion 180/extension 66, wrong-way knee 1', 'f_legacy_balance_joint_source:test_joint', 'f_legacy_balance_joint_source:test_joint', token='', tolerance_source='range chart in the checker',
         note='Numeric bend proxy only; not all anatomical degrees of freedom or art. Legacy chart stretch may be reported without FAIL.'),
])


def world_rule(name, purpose, applies_to, tests):
    faults = ' '.join('world:' + t.replace(' ', '_') for t in tests)
    return rule('WORLD-' + name.replace(' ', '-'), purpose, 'see checker', 'in checker', 'world:ALL_PASS', faults, token=name, applies_to=applies_to)


WORLD = family('world', 'world/qa.py', 'check', ['environment'], ['world file'], 'layout', gate='world', rules=[
    world_rule('missing fact', 'every place and thing states its facts and source', ['environment', 'prop', 'material'], ['fact left out']),
    rule('WORLD-identity','every thing is one thing with one id','see checker','in checker','world_identity:test_two_unique_actor_worlds_and_event_targets world_identity:test_future_event_target_validated_without_executing_outside_clock','world_identity:test_duplicate_and_unknown_event_target_fail_exact_identity world_identity:test_future_event_target_validated_without_executing_outside_clock',token='identity',applies_to=['prop','character']),
    world_rule('world law', 'magic has a law', ['effect', 'force'], ['magic with no law']),
    world_rule('scale', 'people and things are a believable size', ['character', 'prop', 'environment'], ['giant in a normal street', 'door too low for them', 'drawn too big']),
    world_rule('collision', 'nobody walks through things', ['collision'], ['walks through a wall']),
    world_rule('speed', 'nobody moves too fast, or too slowly for a run', ['character'], ['teleports', 'a run at strolling speed']),
    world_rule('cause', 'movement and events have a cause', ['character', 'force'], ['moves for no reason', 'event without a cause']),
    world_rule('support', 'things rest on something', ['support', 'attachment'], ['crate floats', 'sign held by nothing real']),
    world_rule('reaction', 'a loud event is noticed', ['reaction'], ['nobody reacts to the crash']),
    world_rule('camera', 'the camera is not inside anything', ['camera-position'], ['camera inside the shop']),
    world_rule('screen direction', 'the camera stays on its side of the line', ['screen-direction'], ['camera crosses the line']),
    world_rule('continuity', 'things stay as they were left', ['cut', 'prop'], ['sign mends itself after the cut', 'something drawn that does not exist', 'stands in a shot by accident']),
    world_rule('forces', 'hair and cloth go with the wind', ['wind', 'costume'], ['hair against the wind']),
    world_rule('light', 'figures are lit from the side the light is on', ['light', 'shadow'], ['lit from the wrong side']),
    world_rule('timeline', 'shots follow with no gap', ['shot'], ['gap in time']),
])

STUDIO_RULES = [
    *family('gateset', 'studio/gateset.py', 'g_source', ['asset'], ['artifact'], 'studio', tolerance_source=LOGIC, rules=[
        rule('SRC-01', 'file on record matches bytes produced by supplied independent rerun', 'file', 'same SHA-256', 'f_legacy_balance_joint_source:test_source_exact_bytes', 'f_legacy_balance_joint_source:test_source_exact_bytes'),
        rule('COV-FILE', 'coverage record contains only allowed independent ledger fields', 'file', 'exact allowed keys', 'f_routes:test_exact_coverage_file_schema', 'f_routes:test_exact_coverage_file_schema', at='studio/gateset.py:g_coverage',gate='coverage-file',applies_to=[STUDIO]),
        rule('SHEET-01', 'numeric model sheet schema and fixture draft status are consistent, not design approval', 'field', 'none wrong', 'm1:RIGW-01 f_legacy_balance_joint_source:test_sheet', 'f_legacy_balance_joint_source:test_sheet', at='studio/gateset.py:g_sheetdata', applies_to=['character']),
        rule('RIG-01', 'a rig contract is, number for number, a model sheet on record', 'number', 'exact', 'm1:RIGW-01', 'm1:RIGW-03', at='studio/gateset.py:g_rig', applies_to=['character', 'joint']),
    ]),
    *family('runner', 'studio/run.py', 'run', [STUDIO], ['project file'], 'studio', tolerance_source=LOGIC, rules=[
        rule('RUNNER', 'one runner: hashes inputs, blocks failed or stale work', 'stage', 'exact', 'm1:RUN-01', 'm1:RUN-06 m1:RUN-07 m1:RUN-10 m1:RUN-14 m1:RUN-16 m1:RUN-19', token=''),
        rule('MANIFEST', 'every file records what it was made from', 'file', 'same SHA-256', 'm0:POS-06', 'm0:REG-15 m0:REG-18 m0:REG-19', token='', at='studio/manifest.py:Manifest.problems'),
        rule('RELEASE', 'only the owner can permit a release', 'signature', 'exact', 'm1:SIG-01', 'm1:SIG-02 m1:SIG-04 m1:SIG-11 m1:SIG-13', token='', at='studio/signer.py:verify'),
        rule('PLAYBACK', 'the owner watches the whole film at speed and signs', 'signature', 'exact', 'm1:SIG-01', 'm1:SIG-02', token='', at='studio/manifest.py:Manifest.own', applies_to=['export']),
    ]),
    *family('judges', 'gate/plan_gate.py', 'check', ['character', 'key-pose'], ['drawing plan'], 'drawing', rules=[
        rule('PLAN-GATE', 'anatomy and plan are checked before a drawing is asked for', 'deg and m', 'species.json and the checker', 'plan:ALL_PASS', 'plan:head_turned_backwards plan:elbow_bends_backwards plan:knee_bends_backwards plan:collar_vanishes', token='', gate=''),
        rule('IMAGE-GATE', 'every drawing is judged before use', 'drawing', 'an image model decides', token='', at='gate/image_gate.py:', applies_to=['asset', 'finger', 'facial-feature', 'costume'], inputs=['image'], tolerance_source=BY_MODEL),
        rule('LOCK', 'only approved references are used', 'file', 'exact', token='', at='gate/lock.py:need_pass', applies_to=['asset'], inputs=['image'], tolerance_source=LOGIC),
        rule('SEQUENCE-JUDGE', 'consecutive frames are judged as a sequence', 'frame', 'an image model decides', token='', at='film/sequence_gate.py:gate', applies_to=['inbetween', 'frame'], inputs=['frame', 'image'], tolerance_source=BY_MODEL),
        rule('SHOT-JUDGE', 'each shot is judged against its plan', 'shot', 'an image model decides', token='', at='film/shot_gate.py:gate', applies_to=['shot'], inputs=['frame', 'image'], tolerance_source=BY_MODEL),
    ]),
]


def kernel(name, file, func, purpose, applies_to, inputs, unit, tolerance, suite, controls, faults, **over):
    refs = lambda names: ' '.join(f'{suite}:test_{n}' for n in names.split())
    return rule(name, purpose, unit, tolerance, refs(controls), refs(faults), at=f'{file}:{func}', applies_to=applies_to, inputs=inputs, token='', **over)


# Physics kernels taken over from another branch: built and tested on their own, called by no gate. Their own files call them drafts that approve nothing.
KERNELS = family('kernels', '', '', ['support'], ['movement'], 'animation', tolerance_source='set in the kernel; its own text calls it a draft', rules=[
    kernel('CONTACT-WRENCH', 'world/contact_wrench.py', 'evaluate_frame', 'the forces a body needs can come from the patches it touches, within friction', ['contact', 'support', 'force'], ['support patches', 'inertia', 'friction'], 'N, N m', '1e-6',
           'wrench', 'static_patch airborne_ballistic', 'outside_patch_no_torque frozen_airborne traction_limit normal_limit missing_inertia detached_support'),
    kernel('CENTROIDAL', 'world/centroidal_solver.py', 'solve', "the body's centre can travel as asked with the contacts it has", ['support', 'force'], ['contacts', 'friction', 'centre of mass'], 'm, N', 'exact start and end',
           'centroidal', 'stationary_contact ballistic_exact', 'frozen_airborne_fails friction_limit_fails unknown_phase_fails nan_fails'),
    kernel('SEGMENT-DYNAMICS', 'world/articulated_dynamics.py', 'estimate', 'momentum of the body segments, as bounds', ['force'], ['joints', 'segment model'], 'kg m^2/s^2', 'bounds, not a limit',
           'dynamics', 'static rotation_constant ballistic_translation', 'missing_axial model_stale mass_fraction_invalid length_invalid', note='an estimator: it gives numbers to other checks and judges nothing itself'),
    kernel('PRESSURE', 'world/pressure.py', 'verify_compiled', 'a pressure wave reaches each thing when it should', ['force', 'reaction'], ['world file'], 's', 'in the kernel', '', '', '', note='no test of its own came with it'),
    kernel('ARTICULATED-COLLISION', 'gates/articulated_collision.py', 'validate', 'no two body parts or objects share space', ['collision', 'body-part'], ['part meshes', 'movement'], 'm', '1e-4',
           'collision', 'clean_review', 'hand_shoe shoulder_knee cross_actor missing_frame missing_feature motion_limit'),
    kernel('BRAKING', 'gates/translational_braking.py', 'audit', 'a stop is possible with the ground force there is', ['support', 'force'], ['trajectory', 'world field'], 'm/s^2', '1e-6',
           'braking', 'feasible_never_approval', 'ground_friction_exceeded air_traction_impossible ground_negative_normal exact_clock missing_actor'),
    kernel('SUPPORT-CONTINUITY', 'gates/support_continuity.py', 'validate', 'every body is held up, and contacts neither drift nor vanish', ['support', 'contact'], ['bake', 'support plan'], 'm', 'surface .035, attach .04, drift .03',
           'continuity', 'ground ballistic palm_plant', 'hover_no_force off_floor foot_drift attachment_gap cut_undeclared_release missing_actor', note='it reports SCN-01, SCN-02 or SCN-03 (SUP-01 to 03 until it was joined with gates/support.py) for pass, fail or review: those are verdicts, not three rules'),
])

LEGACY = [*KERNELS, *MOVEMENT, *BLOCKING, *CONTACT, *TIMELINE, *CONTINUITY, *COMPOSITION, *ACTORS, *AIR, *DESIGN, *EXPOSURE, *LAYERS, *ASSEMBLE, *ART_WORKER,
          *ART_ACTORS, *SEQUENCE, *INTAKE, *SERIES, *PANEL_COVERAGE, *CAMERA, *JOINTS, *WORLD, *STUDIO_RULES]


# ---- new gate modules: find REGISTRY, read it

def modules_with_registry(root=R):
    """every .py file under the tools with REGISTRY assigned at the top level"""
    found = []
    for p in sorted(Path(root).rglob('*.py')):
        parts = p.relative_to(root).parts
        if set(parts[:-1]) & SKIP or p.resolve() == Path(__file__).resolve() or 'REGISTRY' not in p.read_text(errors='replace'):
            continue
        try:
            tree = ast.parse(p.read_text())
        except SyntaxError:
            found.append(p)                             # it mentions REGISTRY and cannot be read: importing it will say so
            continue
        targets = [t for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign)) for t in (n.targets if isinstance(n, ast.Assign) else [n.target])]
        if any(isinstance(t, ast.Name) and t.id == 'REGISTRY' for t in targets):
            found.append(p)
    return found


def load_module(path, root=R):
    name = 'registry_of_' + re.sub(r'\W', '_', str(path))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    # Gate modules may import sibling packages (assets.pack, grey3d.clock).
    # Script execution of studio/run.py otherwise puts only studio/ on sys.path.
    # Restore precisely the previous import path even if a module added paths.
    before = list(sys.path)
    sys.path[:0] = [str(Path(path).parent), str(Path(root).resolve())]
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = before
    return module


# Explicit semantic aliases only for these previously reviewed checker families.
# Retain the originating declared scope in each row: an arbitrary new unknown
# scope is still a registry blocker. No change to route authority or unit sets.
_SCOPE_ALIASES = {
 'PVP-': {'preview-frame':('frame',)},
 'BSR-': {'artifact':('studio',)},
 'BSL-': {'artifact':('studio',)},
 'BSW-': {'artifact':('studio',)},
 'RPV-': {'artifact':('studio',)},
 'NRP-': {'artifact':('studio',)},
 'TL-': {'film':('export',)},
 'FIN-': {'film':('export',)},
 'DSN-': {'every character':('character',)},
 'SHT-': {'every character':('character',)},
 'ART-': {'every character before it is animated':('character',)},
 'TMP-': {'actor':('character',),'event':('action',)},
 'SUP-': {'actor':('character',),'actor or joined actors':('character',),'plant, grip, touch, rest':('contact',),'plant, slide or hold':('contact',),'slide':('contact',),'surface':('terrain',),'surface contact':('contact',)},
 'GRP-': {'grip':('contact',),'pair of actors':('character',),'touch or rest':('contact',)},
 'MCAM-': {'camera':('camera-position','camera-move')},
 'ASM-': {'every character in every drawn frame':('character','frame')},
}
def canonical_scope(row):
    aliases=next((a for p,a in _SCOPE_ALIASES.items() if str(row.get('id','')).startswith(p)),{})
    raw=kinds_of(row)
    normalized=list(dict.fromkeys(k for label in raw for k in aliases.get(label,(label,))))
    if normalized!=raw:row.update(applies_to=normalized,declared_applies_to=raw)
    return row

def collect(root=R):
    """(rules, findings about modules that could not be read)"""
    rules, bad = [dict(r) for r in LEGACY], []
    for path in modules_with_registry(root):
        rel = path.relative_to(root).as_posix()
        try:
            rows = load_module(path, root).REGISTRY
            if not isinstance(rows, (list, tuple)) or not all(isinstance(r, dict) for r in rows):
                raise TypeError('REGISTRY is not a list of dicts')
        except (Exception, SystemExit) as x:
            bad.append(finding('UNREADABLE', rel, 'a gate module whose REGISTRY can be read', f'{type(x).__name__}: {x}'))
            continue
        if not rows:
            bad.append(finding('EMPTY', rel, 'a gate module registers its rules', 'REGISTRY is empty'))
        for r in rows:
            row = dict(r, legacy=False, module=rel)
            row.setdefault('emits', row.get('id'))
            row.setdefault('token', row.get('id'))
            row['version'] = stated_version(rel)
            row['checker'] = row.get('checker') or find_checker(path, rel, str(row.get('id') or ''))
            if row['id']=='BPP-01' and rel=='finish/background_projection_preflight.py':row['checker']=rel+':finding'
            # Existing f_all labels include their department prefix; these are
            # actual source test names, not new test receipts.
            if rel=='gates/conversion.py':
                for f in ('controls','faults'):row[f]=[x.replace('fall:','fall:conversion: ',1) if x.startswith('fall:') else x for x in row[f]]
            if rel=='gates/voice.py':
                for f in ('controls','faults'):
                    row[f]=[x.replace('fall:','fall:narration: ',1) if x.startswith('fall:') else x for x in row[f]]

            # The historical F5 script self-checks all of its own test IDs.
            # Additional independent suites belong in the studio-wide
            # inventory, not that historical test's local registry.
            if rel=='studio/lineage.py' and row['id']=='LIN-06' and (root/'regress/scene_runtime_receipt_binding.py').is_file():
                row['controls']=[*row['controls'],'scene_runtime_receipt_binding:test_actual_worker_receipt_writer_readback']
                row['faults']=[*row['faults'],'scene_runtime_receipt_binding:test_exact_receipt_faults_rejected']
            if rel=='plan/schema.py' and row['id']=='PLN-21' and (root/'regress/f5_weather_subject.py').is_file():
                row['controls']=list(dict.fromkeys([*row['controls'],'f5_weather_subject:test_exact_world_subjects_and_readable_locative_source']))
            if rel=='plan/schema.py' and row['id'] in ('PLN-02','PLN-21') and (root/'regress/f5_passive_placement.py').is_file():
                row['controls']=[*row['controls'],'f5_passive_placement:test_two_unrelated_source_contexts_and_sequence']
                row['faults']=[*row['faults'],'f5_passive_placement:test_ambiguity_negative_temporal_or_wrong_support_hold']
            rules.append(canonical_scope(row))
    # Enrollment-bound real authority cannot have a positive live regression
    # in code-only mode; retain that explicit missing proof rather than
    # mislabel a mocked eligible decision as the positive control.
    if (root/'finish/art_execution.py').is_file() and not any(r['id']=='AEA-01' for r in rules):
        rules.append(dict(id='AEA-01',emits='AEA-01',token='AEA-01',family='art-live-authority',purpose='exact independently enrolled isolated provider authorization',applies_to=['studio'],inputs=['art-execution-authorization','provider-request','provider-budget','provider-preflight','provider-readiness','provider-ledger'],department='studio',unit='authorization',tolerance='exact independent guard and enrolled execution scope',tolerance_source='authority rederive from signed original decision time',severity='blocking',checker='finish/art_execution.py:authorization_gate',version='art-live-authority-1',controls=[],no_control_reason='actual enrolled executor not available; no live positive control authorized',faults=['art_live_authority:test_actual_missing_enrollment_cannot_pass_even_mock_eligibility','art_live_authority:test_guard_only_pin_cannot_supply_required_role','art_live_authority:test_foreign_exact_request_refused','art_live_authority:test_actual_wrong_authorization_rederivation_refuses','f_environment_partition:test_actual_current_partition_overlap','f_environment_partition:test_stale_current_partition_refused','f_environment_partition:test_global_history_cost_and_zero_retry','art_dispatch_store:test_environment_same_view_cross_partition_durable_reserve'],legacy=False))
    return rules, bad


@lru_cache(maxsize=256)
def functions_text(text):
    """Cache by actual source text; AST columns are UTF-8 byte offsets."""
    out={};lines=[line.encode('utf-8') for line in text.splitlines(keepends=True)]
    def segment(node):
        a,b=node.lineno-1,node.end_lineno-1
        if a==b:return lines[a][node.col_offset:node.end_col_offset].decode('utf-8')
        return b''.join([lines[a][node.col_offset:],*lines[a+1:b],lines[b][:node.end_col_offset]]).decode('utf-8')
    def walk(body,prefix=''):
        for node in body:
            if isinstance(node,ast.ClassDef):walk(node.body,prefix+node.name+'.')
            elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):out[prefix+node.name]=segment(node)
    walk(ast.parse(text).body);return out

def functions(path):
    """Exact current qualified function source (including UTF-8)."""
    return dict(functions_text(Path(path).read_text()))


def names(text, token):
    return re.search(rf'(?<![\w-]){re.escape(token)}(?![\w-])', text) is not None


def find_checker(path, rel, rule_id):
    """the first function of the module that names the rule, or '' when none does"""
    if not rule_id:
        return ''
    return next((f'{rel}:{name}' for name, text in functions(path).items() if names(text, rule_id)), '')


# ---- wiring: what the runner really reaches

def code_objects(code):
    yield code
    for c in code.co_consts:
        if isinstance(c, types.CodeType):
            yield from code_objects(c)


def in_tools(module):
    f = getattr(module, '__file__', None)
    return bool(f) and Path(f).resolve().is_relative_to(R)


def references(fn):
    """functions and classes of the tools that the code of fn names, and the .py scripts it names"""
    found, scripts, local = set(), set(), {}
    # Two explicit lazy sibling imports avoid a genuine policy bootstrap
    # cycle. Python's IMPORT_FROM base package need not yet expose the
    # submodule attribute; load only these exact known local route modules.
    special={'historical_character_observation_gate':('assets.historical_character_observation','assets/historical_character_observation.py'),'historical_character_readoption_gate':('assets.historical_character_readoption','assets/historical_character_readoption.py'),'historical_character_archive_gate':('assets.historical_character_archive','assets/historical_character_archive.py'),'articulation_amodal_intake_gate':('assets.articulation_amodal_intake','assets/articulation_amodal_intake.py'),'articulation_observer_gate': ('assets.articulation_observer', 'assets/articulation_observer.py'), 'articulation_raster_gate': ('assets.articulation_raster', 'assets/articulation_raster.py'), 'navigation_proposal_gate': ('motion.navigation_record', 'motion/navigation_record.py'), 'articulation_assembly_jobs_gate': ('assets.articulation_pipeline', 'assets/articulation_pipeline.py'), 'articulation_pose_evidence_gate': ('assets.articulation_pipeline', 'assets/articulation_pipeline.py'), 'articulation_orders_gate': ('assets.rig_successors', 'assets/rig_successors.py'), 'c2_metadata_gate': ('assets.c2_metadata', 'assets/c2_metadata.py'), 'c2_package_gate': ('assets.c2_package', 'assets/c2_package.py'), 'csr_gate': ('series.chapter_source_record', 'series/chapter_source_record.py'), 'design_gate': ('assets.design_jobs', 'assets/design_jobs.py'), 'design_art_gate': ('assets.design_dispatch', 'assets/design_dispatch.py'), 'design_candidate_gate': ('assets.design_dispatch', 'assets/design_dispatch.py'), 'design_return_source_gate': ('assets.design_returns', 'assets/design_returns.py'), 'design_raw_gate': ('assets.design_returns', 'assets/design_returns.py'), 'design_candidate_pack_gate': ('assets.design_returns', 'assets/design_returns.py'), 'original_source_gate': ('series.original_source_record', 'series/original_source_record.py'), 'original_design_intent_gate': ('assets.original_authoring', 'assets/original_authoring.py'), 'design_observation_gate': ('assets.design_adoption', 'assets/design_adoption.py'), 'design_recipe_gate': ('assets.design_adoption', 'assets/design_adoption.py'), 'design_adoption_gate': ('assets.design_adoption', 'assets/design_adoption.py'), 'design_view_materialized_gate': ('assets.design_view_materialization', 'assets/design_view_materialization.py'), 'component_observation_gate': ('assets.component_catalog', 'assets/component_catalog.py'), 'component_recipe_gate': ('assets.component_catalog', 'assets/component_catalog.py'), 'component_materialized_gate': ('assets.component_catalog', 'assets/component_catalog.py'), 'component_multiview_gate': ('assets.component_catalog', 'assets/component_catalog.py'), 'component_link_gate': ('assets.component_catalog', 'assets/component_catalog.py'), 'native_character_reuse_gate': ('assets.native_character_reuse', 'assets/native_character_reuse.py'), 'articulation_acquisition_gate': ('assets.articulation_acquisition', 'assets/articulation_acquisition.py')}
    if Path(fn.__code__.co_filename).resolve()==(R/'studio/source_routes.py').resolve() and fn.__name__ in special:
        mod,file=special[fn.__name__]
        try:
            loaded=importlib.import_module(mod)
            if Path(loaded.__file__).resolve()==(R/file).resolve():found.add(getattr(loaded,{'articulation_assembly_jobs_gate':'jobs_gate','articulation_pose_evidence_gate':'pose_gate','articulation_orders_gate':'order_gate','design_candidate_gate':'return_gate','design_return_source_gate':'source_gate','design_raw_gate':'raw_gate','design_candidate_pack_gate':'pack_gate','design_observation_gate':'observation_gate','design_recipe_gate':'recipe_gate','design_adoption_gate':'adoption_gate','component_observation_gate':'observation_gate','component_recipe_gate':'recipe_gate','component_materialized_gate':'materialized_gate','component_multiview_gate':'multiview_gate','component_link_gate':'link_gate'}.get(fn.__name__,'gate')))
        except (Exception,SystemExit):pass

    # The ordinary plan route explicitly calls the lazy narration plan
    # wrapper; select its real callable from the exact local module. The
    # generic bytecode resolver can miss IMPORT_FROM aliases here.
    if Path(fn.__code__.co_filename).resolve()==(R/'studio/source_routes.py').resolve() and fn.__name__=='plan_gate':
        try:
            loaded=importlib.import_module('narration.timing_record')
            if Path(loaded.__file__).resolve()==(R/'narration/timing_record.py').resolve():found.add(loaded.plan_gate)
        except (Exception,SystemExit):pass

    # Exact lazy approved-chapter wrapper and its actual nested catalog
    # measures. No generic file-level gate claim: this traces the real
    # called functions for regression coverage/wiring.
    if Path(fn.__code__.co_filename).resolve()==(R/'studio/gateset.py').resolve() and fn.__name__=='recurring_state_work_gate':
        try:
            loaded=importlib.import_module('studio.recurring_state_work_record')
            if Path(loaded.__file__).resolve()==(R/'studio/recurring_state_work_record.py').resolve():found.add(loaded.gate)
        except (Exception,SystemExit):pass
    if Path(fn.__code__.co_filename).resolve()==(R/'studio/gateset.py').resolve() and fn.__name__=='panel_state_work_gate':
        try:
            loaded=importlib.import_module('studio.panel_state_work_record')
            if Path(loaded.__file__).resolve()==(R/'studio/panel_state_work_record.py').resolve():found.add(loaded.gate)
        except (Exception,SystemExit):pass
    if Path(fn.__code__.co_filename).resolve()==(R/'studio/gateset.py').resolve() and fn.__name__=='population_work_gate':
        try:
            loaded=importlib.import_module('studio.population_work_record')
            if Path(loaded.__file__).resolve()==(R/'studio/population_work_record.py').resolve():found.add(loaded.gate)
        except (Exception,SystemExit):pass
    if Path(fn.__code__.co_filename).resolve()==(R/'studio/gateset.py').resolve() and fn.__name__=='approved_chapter_coverage_gate':
        try:
            loaded=importlib.import_module('series.approved_chapter_coverage')
            if Path(loaded.__file__).resolve()==(R/'series/approved_chapter_coverage.py').resolve():found.add(loaded.gate)
        except (Exception,SystemExit):pass
    if Path(fn.__code__.co_filename).resolve()==(R/'series/chapter_coverage_record.py').resolve() and fn.__name__=='selected':
        try:
            loaded=importlib.import_module('series.catalog')
            if Path(loaded.__file__).resolve()==(R/'series/catalog.py').resolve():found.update((loaded.coverage,loaded.semantics,loaded.plan_events))
        except (Exception,SystemExit):pass

    if Path(fn.__code__.co_filename).resolve()==(R/'gates/bodies.py').resolve() and fn.__name__=='articulation':
        try:
            loaded=importlib.import_module('assets.articulation_pipeline')
            if Path(loaded.__file__).resolve()==(R/'assets/articulation_pipeline.py').resolve():found.add(loaded.readiness_gate)
        except (Exception,SystemExit):pass

    if Path(fn.__code__.co_filename).resolve()==(R/'world/continuity_record.py').resolve() and fn.__name__=='world_directives_source_proof':
        for mod,file in [('world.continuity_adoption','world/continuity_adoption.py'),('world.source_proof','world/source_proof.py')]:
            try:
                loaded=importlib.import_module(mod)
                if Path(loaded.__file__).resolve()==(R/file).resolve():found.add(loaded.gate)
            except (Exception,SystemExit):pass
    # Actual routed wrappers may hold an exact callable in a closure (e.g.
    # the post-clock support/grasp gates), not the globals table.
    for name,cell in zip(fn.__code__.co_freevars,fn.__closure__ or ()):
        try:local[name]=cell.cell_contents
        except ValueError:pass
    for code in code_objects(fn.__code__):
        current = None
        for ins in dis.get_instructions(code):
            op, arg = ins.opname, ins.argval
            if isinstance(arg, str) and op.startswith('LOAD_CONST') and arg.endswith('.py') and Path(arg).name != Path(code.co_filename).name:      # a module that writes its own name does not call itself
                scripts.add(Path(arg).name)
            if op == 'IMPORT_NAME':
                try:
                    current = importlib.import_module(arg) if arg and importlib.util.find_spec(arg) else None
                except (Exception, SystemExit):
                    current = None
                current = current if current is not None and in_tools(current) else None
            elif op == 'IMPORT_FROM':
                local[arg] = getattr(current, arg, None)
                if isinstance(local[arg], (types.FunctionType, type)):
                    found.add(local[arg])
            elif op.startswith('STORE_') and op != 'STORE_ATTR' and op != 'STORE_SUBSCR':
                stored, *then = arg if isinstance(arg, tuple) else (arg,)
                if current is not None:
                    local.setdefault(stored, current)
                current = local.get(then[0]) if then and op.endswith('LOAD_FAST') else None    # one instruction may store one name and load the next
            elif op.startswith(('LOAD_GLOBAL', 'LOAD_NAME')):
                current = local.get(arg, fn.__globals__.get(arg))
            elif op.startswith(('LOAD_FAST', 'LOAD_DEREF')):
                current = local.get(arg[-1] if isinstance(arg, tuple) else arg)
            elif op.startswith(('LOAD_ATTR', 'LOAD_METHOD')):
                current = getattr(current, arg, None) if isinstance(current, (types.ModuleType, type)) else None
            elif op not in ('PUSH_NULL', 'POP_TOP', 'NOP', 'CACHE', 'RESUME'):
                current = None
            if isinstance(current, (types.FunctionType, type)):
                found.add(current)
    return found, scripts


def where(fn):
    path = Path(fn.__code__.co_filename).resolve()
    return (path.relative_to(R).as_posix(), fn.__code__.co_qualname) if path.is_relative_to(R) else None


def reach(roots, files=(), refs_cache=None, where_cache=None):
    """every (file, function) reached from these functions; a script the code names counts whole when the route lists it in `files`"""
    seen, todo, got = set(), list(roots), set()
    # Route-declared scripts are selected by basename, including multiple
    # files sharing a basename. Index that fixed route once, not per node.
    file_index={};mentioned=set()
    for f in files:file_index.setdefault(Path(f).name,set()).add(f)
    refs_cache={} if refs_cache is None else refs_cache;where_cache={} if where_cache is None else where_cache
    while todo:
        item = todo.pop()
        if id(item) in seen:
            continue
        seen.add(id(item))
        if isinstance(item, type):
            todo += [f for f in vars(item).values() if isinstance(f, types.FunctionType)]
            continue
        if not isinstance(item,types.FunctionType):continue
        if item not in where_cache:where_cache[item]=where(item)
        position=where_cache[item]
        if position is None:continue
        got.add(position)
        if item not in refs_cache:refs_cache[item]=references(item)
        more,scripts=refs_cache[item]
        todo += more
        mentioned.update(scripts)
    got.update((f,'*') for name in mentioned for f in file_index.get(name,()))
    return got


def wiring(routes=None, policy=None, runner=None):
    """{(file, function): [kind/gate that reaches it]}. routes and policy default to the real ones"""
    sys.path[:0] = [str(R / d) for d in ('studio', 'gates', 'grey3d', 'world', 'plan') if str(R / d) not in sys.path]
    if routes is None or policy is None or runner is None:
        import gateset, run
        routes = gateset.ROUTES if routes is None else routes
        policy = gateset.CK.POLICY if policy is None else policy
        runner = run.run if runner is None else runner
    out = {};refs_cache={};where_cache={}
    for kind, gates in policy['gates'].items():
        for gate, version in gates.items():
            route = routes.get(kind, {}).get(gate)
            if route is None or str(version).startswith('not-'):
                continue
            for place in reach([route[0]], route[1],refs_cache,where_cache):
                out.setdefault(place, []).append(f'{kind}/{gate}')
            pair=f'{kind}/{gate}'
            if chapter_ordinary_delegate(pair,route[0],route[1]):out.setdefault(('studio/chapter_scene_ordinary.py','gate'),[]).append(pair)
    for place in reach([runner],refs_cache=refs_cache,where_cache=where_cache):
        out.setdefault(place, []).append('runner')
    return out


def wired(row, wires):
    file, _, func = str(row.get('checker') or '').partition(':')
    if not file:
        return []
    return sorted(set(wires.get((file, func), []) + wires.get((file, '*'), [])))


# ---- what a file rests on, and receipts of tests that ran

def tool_folders(root):
    return sorted(d for d in Path(root).iterdir() if d.is_dir() and d.name not in SKIP - {'regress'} and not d.name.startswith('.'))


def dependency_tokens(raw):
    """Parse actual script bytes, not a timestamp/size cache."""
    try:nodes=list(ast.walk(ast.parse(raw)))
    except SyntaxError:nodes=[]
    wanted={a.name for n in nodes if isinstance(n,ast.Import) for a in n.names}|{n.module for n in nodes if isinstance(n,ast.ImportFrom) and n.module}
    wanted|={f'{n.module}.{a.name}' if n.module else a.name for n in nodes if isinstance(n,ast.ImportFrom) for a in n.names}
    wanted={w.replace('.','/')+'.py' for w in wanted}|{w.replace('.','/')+'/__init__.py' for w in wanted}
    wanted|={n.value for n in nodes if isinstance(n,ast.Constant) and isinstance(n.value,str) and re.fullmatch(r'[\w./-]{1,120}\.(py|json)',n.value) and not n.value.startswith('/')}
    return wanted

def rests_on(path,root):
    """Fresh independent single-script dependency enumeration."""
    path,root=Path(path).resolve(),Path(root).resolve()
    if path.suffix!='.py':return set()
    wanted=dependency_tokens(path.read_bytes())
    found={(d/w).resolve() for d in [path.parent,root,*tool_folders(root)] for w in wanted if (d/w).is_file()}
    return {f for f in found if f.is_relative_to(root) and f!=path}

def digest(file,root=R):
    """Current code closure; no persistent stat-only dependency cache."""
    return Digests(root)[file]

class Digests(dict):
    """One read-only byte snapshot of distinct reachable files and edges.

    Reuse only within one audit/receipt side; a new instance for the next
    audit or post-test receipt reads actual bytes and resolves new paths.
    No cached metadata or digest persists across a test or project run.
    """
    def __init__(self,root=R):
        self.root=Path(root).resolve();self.folders=tool_folders(self.root)
        self.nodes={};self.absent=set();self.lookup={}
    def node(self,path):
        if path not in self.nodes:
            raw=path.read_bytes();wanted=dependency_tokens(raw) if path.suffix=='.py' else set()
            base={path.parent,self.root,*self.folders}
            found=set()
            for d in base:
                for w in wanted:
                    candidate=d/w
                    if candidate not in self.lookup:self.lookup[candidate]=candidate.resolve() if candidate.is_file() else None
                    hit=self.lookup[candidate]
                    if hit is not None:found.add(hit)
            self.nodes[path]=(hashlib.sha256(raw).hexdigest(),{f for f in found if f.is_relative_to(self.root) and f!=path})
        return self.nodes[path]
    def __missing__(self,file):
        first=(self.root/file).resolve()
        if not first.is_file():self.absent.add(first);self[file]='';return ''
        if not first.is_relative_to(self.root):raise ValueError('digest path outside tool root')
        seen=set();todo=[first]
        while todo:
            f=todo.pop()
            if f not in seen:
                seen.add(f);todo.extend(self.node(f)[1]-seen)
        lines=[f'{f.relative_to(self.root).as_posix()} {self.node(f)[0]}' for f in sorted(seen)]
        self[file]=hashlib.sha256('\n'.join(lines).encode()).hexdigest()
        return self[file]
    def changed(self):
        """Re-read every used code byte and exact dependency candidate name.
        This detects both edited content and new/replaced dependency resolution
        within the same audit. It does not treat timestamps as evidence."""
        bad=set()
        for p,(want,_) in self.nodes.items():
            try:actual=hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:actual=None
            if actual!=want:bad.add(p)
        for p in self.absent:
            if p.is_file():bad.add(p)
        for p,want in self.lookup.items():
            now=p.resolve() if p.is_file() else None
            if now!=want:bad.add(p)
        if tool_folders(self.root)!=self.folders:bad.add(self.root)
        return sorted(str(p.relative_to(self.root)) if p.is_relative_to(self.root) else str(p) for p in bad)


ENDED = {'ok': 'ok', 'pass': 'ok', 'caught': 'ok', 'caught:': 'ok', 'fail': 'FAIL', 'bad': 'FAIL', 'missed': 'FAIL', 'error': 'FAIL', 'skip': 'SKIP', 'skipped': 'SKIP'}


def tests_that_ran(text):
    """[{test, state}] from what a suite printed: 'ok  ID ...', 'FAIL ID ...', 'caught: name', 'ALL PASS', or unittest's 'test_x (...) ... ok'"""
    out = []
    for line in text.splitlines():
        unit = re.match(r'(test_\w+) \(.*?\).*? \.\.\. (\w+)', line)
        word, _, rest = line.strip().partition(' ')
        if unit:
            out.append(dict(test=unit[1], state=ENDED.get(unit[2].lower(), 'FAIL')))
        elif line.strip() == 'ALL PASS':
            out.append(dict(test='ALL PASS', state='ok'))
        elif word.lower() in ENDED and rest.strip():
            out.append(dict(test=re.sub(r'^(control|fault) +', '', rest.strip())[:120], state=ENDED[word.lower()]))
    return out


def receipt(suite, ran, checkers, exit=0, log='', root=R):
    """the record of one suite that ran just now. suite and checkers are paths under the tools"""
    now=Digests(root)
    return dict(format='receipt-1', suite=suite, suite_digest=now[suite], checkers={c: now[c] for c in sorted(set(checkers))}, python=platform.python_version(), exit=exit,
                ran=ran, log_sha256=hashlib.sha256(log.encode()).hexdigest())


def checker_file(row):
    return str(row.get('checker') or '').partition(':')[0]


def run_suites(names=None, folder=RECEIPTS, suites=None, checkers=None, root=R, timeout=1800, *, keep_logs=False):
    """Run suites sequentially. Optional local .log is exactly the UTF-8
    captured text hashed by the receipt (stdout + newline + stderr, including
    failed runs). No receipt or log survives a changed-code or timed-out run.
    No provenance or publication authority is implied.
    """
    suites, folder = SUITES if suites is None else suites, Path(folder)
    checkers = {checker_file(r) for r in collect()[0]} - {''} if checkers is None else set(checkers)
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for name in names or suites:
        keep = folder / f'{name}.json'
        log_path = folder / f'{name}.log'
        # Clear previous log even without opt-in: never pair old log with a
        # new receipt or leave it after a failed/changed run.
        log_path.unlink(missing_ok=True)
        keep.unlink(missing_ok=True)                        # what an earlier run said does not outlive the start of this one
        path = Path(root) / suites.get(name, '')
        if name not in suites or not path.is_file():
            out[name] = 'no such suite'
            continue
        before = receipt(suites[name], [], checkers, root=root)
        verbose = ['-v'] if 'unittest.main' in path.read_text() else []
        try:
            p = subprocess.run([sys.executable, str(path), *verbose], cwd=root, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        except subprocess.TimeoutExpired:
            out[name] = f'stopped after {timeout} s: no receipt'
            continue
        text = p.stdout + '\n' + p.stderr
        after = receipt(suites[name], tests_that_ran(text), checkers, p.returncode, text, root)
        if any(before[k] != after[k] for k in ('suite_digest', 'checkers')):
            out[name] = 'files changed while it ran: no receipt'
            continue
        try:
            # Write log before receipt so a missing receipt cannot look like
            # a complete pair. Binary write avoids any newline conversion.
            if keep_logs:log_path.write_bytes(text.encode('utf-8'))
            keep.write_text(json.dumps(after, indent=1))
        except OSError:
            keep.unlink(missing_ok=True);log_path.unlink(missing_ok=True)
            out[name]='receipt/log write failed: no receipt'
            continue
        out[name] = f"exit {p.returncode}; {sum(t['state'] == 'ok' for t in after['ran'])} of {len(after['ran'])} tests ok"
    return out


def read_receipts(source):
    """Read receipts by exact suite path; duplicate identity is an explicit hold.
    Missing/unreadable rows do not count as evidence. Never choose by order,
    apparent freshness, or success when multiple records claim one suite.
    """
    rows = source
    if not isinstance(source, (list, tuple)):
        rows = []
        for f in sorted(Path(source).glob('*.json')) if Path(source).is_dir() else []:
            try:
                rows.append(json.loads(f.read_text()))
            except (OSError, ValueError):
                continue
    result={};seen={}
    for r in rows:
        if not isinstance(r,dict) or r.get('format')!='receipt-1' or not isinstance(r.get('suite'),str):continue
        suite=r['suite'];seen[suite]=seen.get(suite,0)+1
        if seen[suite]>1:
            # Include malformed-but-identifiable claimants in ambiguity;
            # a conflicting record cannot disappear behind a valid one.
            result[suite]=dict(format='receipt-conflict-1',suite=suite,count=seen[suite])
        elif isinstance(r.get('ran'),list) and isinstance(r.get('checkers'),dict):
            result[suite]=r
    return result


def not_run(ref, row, receipts, now, suites=SUITES):
    """'' if this test ran and passed on the suite and the checker as they are now (now: Digests), else why that is not shown"""
    suite, colon, name = str(ref).partition('#')[0].partition(':')
    tries = [suites.get(suite)] if colon else [suites[s] for s in suites if s.startswith('f')]
    want, why, file = (name if colon else suite).lower().replace('_', ' '), '', checker_file(row)
    # unittest method names are identifiers, not legacy report prose.
    exact_name=name if colon else suite
    unittest_name=bool(re.fullmatch(r'test_\w+',exact_name))
    for path in filter(None, tries):
        r = receipts.get(path)
        if r is None:
            why = why or f'{path} has no receipt'
            continue
        if r.get('format')=='receipt-conflict-1':
            why=f'{path} has duplicate receipt records; select independently pinned exact run outside registry'
            continue
        # A named test may have printed an ok row before another test,
        # teardown or process failed. The suite's exact exit must succeed.
        if type(r.get('exit')) is not int or r['exit']!=0:
            why = f'{path} has nonzero or invalid suite exit {r.get("exit")!r}'
            continue
        if not isinstance(r.get('ran'),list) or any(not isinstance(t,dict) or not isinstance(t.get('test'),str) or not isinstance(t.get('state'),str) for t in r['ran']):
            why = f'{path} has malformed test rows'
            continue
        if unittest_name:
            hits=[t for t in r['ran'] if t['test']==exact_name]
            if len(hits)>1:
                why=f'{path} has ambiguous duplicate exact unittest name {exact_name}'
                continue
        else:
            hits = [t for t in r['ran'] if re.match(re.escape(want) + r'(?![\w-])', t['test'].lower().replace('_', ' '))]
        if not hits:
            why = why or f'the receipt of {path} has no such test'
        elif r.get('suite_digest') != now[path]:
            why = f'{path}, or something it uses, has changed since it ran'
        elif not now[file] or r['checkers'].get(file) != now[file]:
            why = f'{file}, or something it uses, has changed since {path} ran'
        elif r.get('python') != platform.python_version():
            why = f"{path} ran under Python {r.get('python')}"
        elif any(t.get('state') != 'ok' for t in hits):
            why = f"it ended {next(t.get('state') for t in hits if t.get('state') != 'ok')}"
        else:
            return ''
    return f'{ref}: {why or "no such suite"}'


# ---- validation

def finding(code, about, expected, observed):
    own = Path(__file__).resolve()
    digest = hashlib.sha256(own.read_bytes()).hexdigest()
    return dict(rule='REG-' + code, verdict='FAIL', shot='all', frames=None, expected=expected, observed=str(observed)[:300], entity=str(about), code=code,
                key='|'.join([f'REG-{code}', str(about), str(about), 'studio/registry.py', VERSION, digest, digest, VERSION, VERSION]), units=[str(about)], unit='rule',
                evidence=dict(kind='measured', artifact='studio/registry.py', sha256=digest, checker='studio/registry.py:validate', checker_version=VERSION, source='the code of the gates, routes and suites'))


def test_exists(ref, suites=SUITES, _cache={}):
    """'' if the suite contains that test, else why not. Upper and lower case are the same; _ stands for a space in a test named by words"""
    suite, _, name = str(ref).partition('#')[0].partition(':')
    if suite not in suites:
        return f'{ref}: no such suite'
    path = R / suites[suite]
    if not path.is_file():
        return f'{ref}: {suites[suite]} does not exist'
    text=path.read_text();identity=hashlib.sha256(text.encode()).hexdigest()
    if path not in _cache or _cache[path][0]!=identity:
        tree=list(ast.walk(ast.parse(text)))
        _cache[path]=(identity,[n.value.lower() for n in tree if isinstance(n,ast.Constant) and isinstance(n.value,str)]+[n.name.lower() for n in tree if isinstance(n,ast.FunctionDef)])
    want = {name.lower(), name.lower().replace('_', ' ')}
    if name and any(text in want or any(re.match(re.escape(w) + r'(?![\w-])', text) for w in want) for text in _cache[path][1]):
        return ''
    return f'{ref}: no such test in {suites[suite]}'


class StaticTestIndex:
    """One validation's test-source facts only, never verdicts/receipts.

    Exact name/prefix semantics match test_exists(). Every positive and
    missing suite path is independently rechecked at the end of validation.
    """
    def __init__(self,root=None,suites=None):
        self.root=Path(R if root is None else root)
        self.suites=dict(SUITES if suites is None else suites)
        self.files={}
        self.matches={}

    @staticmethod
    def stamp(path):
        s=path.stat()
        return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

    @staticmethod
    def contains(texts,want):
        i=bisect.bisect_left(texts,want)
        while i<len(texts) and texts[i].startswith(want):
            text=texts[i]
            if len(text)==len(want) or not re.match(r'[\w-]',text[len(want)]):
                return True
            i+=1
        return False

    def source(self,path):
        if path not in self.files:
            if not path.is_file():
                self.files[path]=(None,None,None)
            else:
                stamp=self.stamp(path)
                raw=path.read_bytes()
                # Match Path.read_text's decoding and universal newline semantics.
                text=io.TextIOWrapper(io.BytesIO(raw)).read()
                if self.stamp(path)!=stamp:
                    raise ValueError(f'test suite changed while reading: {path}')
                tree=list(ast.walk(ast.parse(text)))
                texts=sorted(set([n.value.lower() for n in tree if isinstance(n,ast.Constant) and isinstance(n.value,str)]+[n.name.lower() for n in tree if isinstance(n,ast.FunctionDef)]))
                self.files[path]=(stamp,hashlib.sha256(raw).hexdigest(),texts)
        return self.files[path]

    def one(self,ref):
        suite,_,name=str(ref).partition('#')[0].partition(':')
        if suite not in self.suites:return f'{ref}: no such suite'
        path=self.root/self.suites[suite]
        _,digest,texts=self.source(path)
        if digest is None:return f'{ref}: {self.suites[suite]} does not exist'
        key=(path,name.lower())
        if key not in self.matches:
            wants={name.lower(),name.lower().replace('_',' ')}
            self.matches[key]=bool(name and any(self.contains(texts,w) for w in wants))
        return '' if self.matches[key] else f'{ref}: no such test in {self.suites[suite]}'

    def own(self,name):
        name=str(name)
        # Preserve original suite eligibility, including missing-path
        # classification. Read each distinct suite only once.
        hits=[self.one(f'{s}:{name}') for s in self.suites if s.startswith('f')]
        return '' if any(t=='' for t in hits) else f'{name}: no regress/f*.py suite contains it'

    def verify(self):
        for p,(stamp,digest,_) in self.files.items():
            if stamp is None:
                if p.is_file():raise ValueError(f'test suite appeared during validation: {p}')
            else:
                if not p.is_file() or self.stamp(p)!=stamp:
                    raise ValueError(f'test suite changed during validation: {p}')
                actual=hashlib.sha256(p.read_bytes()).hexdigest()
                if actual!=digest or self.stamp(p)!=stamp:
                    raise ValueError(f'test suite changed during validation: {p}')

def checker_problem(row, _cache={}):
    file, _, func = str(row.get('checker') or '').partition(':')
    if not file:
        return 'no function of the module names this rule' if not row.get('legacy') else 'none stated'
    path = R / file
    if not path.is_file():
        return f'{file} does not exist'
    source=path.read_text();identity=hashlib.sha256(source.encode()).hexdigest()
    if path not in _cache or _cache[path][0]!=identity:_cache[path]=(identity,functions_text(source))
    if func and func not in _cache[path][1]:
        return f'{file} has no function {func}'
    text=_cache[path][1][func] if func else source
    if row.get('token') and not names(text, row['token']):
        return f"{file}:{func} never names {row['token']}"
    return ''


def gaps(row, wires, receipts, now, test_index=None):
    """[(code, detail)] of one rule"""
    out = []
    missing = [f for f in FIELDS if f not in ('controls', 'faults') and row.get(f) in (None, '', [])]
    if missing:
        out.append(('INCOMPLETE', 'not stated: ' + ', '.join(missing)))
    unknown = [k for k in kinds_of(row) if k not in ALL_KINDS and k != STUDIO]
    if unknown:
        out.append(('UNKNOWN KIND', f"applies_to {', '.join(map(str, unknown))} is not in registry.KINDS, so nothing in a project would be held to it"))
    problem = checker_problem(row)
    if problem:
        out.append(('NO CHECKER', problem))
    for field, code in (('controls', 'NO CONTROL'), ('faults', 'NO FAULT')):
        refs = row.get(field) or []
        refs = [refs] if isinstance(refs, str) else list(refs)
        dead = [(test_index.one(x) if test_index is not None else test_exists(x)) for x in refs] if row.get('legacy') or all(':' in str(x) for x in refs) else [(test_index.own(x) if test_index is not None else own_test(row,x)) for x in refs]
        dead = [d for d in dead if d]
        if not refs:
            out.append((code, 'none named'))
        elif dead:
            out.append((code, '; '.join(dead)))
        elif not problem:
            idle = [w for w in (not_run(x, row, receipts, now) for x in refs) if w]
            if idle:
                out.append(('NOT RUN', f'{field}: ' + '; '.join(idle)))
    if not row.get('legacy') and not row.get('version'):
        out.append(('NO VERSION', 'its module states no VERSION, so old evidence cannot be told from new'))
    if not wired(row, wires):
        out.append(('NOT WIRED', 'nothing the runner calls reaches its checker'))
    return out


def own_test(row, name):
    """new modules may name a test without its suite: any f-suite that contains it will do"""
    name = str(name)
    tries = [test_exists(f'{s}:{name}') for s in SUITES if s.startswith('f') and (R / SUITES[s]).is_file()]
    return '' if any(t == '' for t in tries) else f'{name}: no regress/f*.py suite contains it'


def kinds_of(row):
    a = row.get('applies_to') or []
    return [a] if isinstance(a, str) else list(a)


def validate(rules, wires=None, extra=(), receipts=None, now=None):
    """blocking findings: one line for each gap of each rule. No rules at all is a finding too"""
    wires = wiring() if wires is None else wires
    receipts = read_receipts(RECEIPTS if receipts is None else receipts)
    now = Digests() if now is None else now
    out = list(extra)
    test_index=StaticTestIndex()
    if not rules:
        out.append(finding('EMPTY', 'registry', 'at least one rule', 'the registry holds no rules'))
    seen = {}
    for row in rules:
        seen.setdefault(row.get('id'), []).append(row)
    for id, rows in seen.items():
        if len(rows) > 1:
            out.append(finding('DUPLICATE ID', id, 'one meaning for one id', f"{len(rows)} rules: " + '; '.join(str(r.get('purpose')) for r in rows)))
    for row in rules:
        for code, detail in gaps(row, wires, receipts, now, test_index):
            out.append(finding(code, row.get('id'), 'a rule with a checker, a control, a fault case and a route from the runner', detail))
    test_index.verify()
    return out


def own_gates():
    """file -> the gates that are this file: the first file of their route, or the one their function is in. A gate that only borrows
    something from a file does not speak for that file's rules"""
    import gateset
    own = {}
    for gates in gateset.ROUTES.values():
        for gate, (function, files) in gates.items():
            module = sys.modules.get(getattr(function, '__module__', None))
            home = Path(getattr(module, '__file__', None) or R).resolve()
            for file in {files[0], home.relative_to(R).as_posix() if home.is_relative_to(R) else ''} - {'studio/gateset.py', '', '.'}:
                own.setdefault(file, set()).add(gate)
    return own


def active_rule_successors(by_id):
    # Exact current scoped replacement; historical broad rule stays registered.
    if {'PAC-03','PAV-02'} <= set(by_id):
        from assets import pack_gate as PG
        if PG.visual_successor_live():return {'PAC-03':'PAV-02'}
    return {}

class Registry:
    """the rules with their gaps and wiring worked out once"""

    def __init__(self, rules=None, wires=None, receipts=None, extra=()):
        """receipts: a folder or a list of them (default out/receipts). extra: findings about modules that could not be read"""
        bad = list(extra)
        if rules is None:
            rules, more = collect()
            bad += more
        self.rules = rules
        self.wires = wiring() if wires is None else wires
        self.now = Digests()
        self.findings = validate(rules, self.wires, bad, receipts, self.now)
        self.by_id = {r.get('id'): r for r in rules}
        # Explicit migration: retain PAC-03 historical fallback and registry
        # record; only exact current visual successor makes it non-duplicative.
        self.superseded = active_rule_successors(self.by_id) if wires is None else {}
        self.gaps = {}
        for f in self.findings:
            self.gaps.setdefault(f['entity'], []).append(f"{f['code']}: {f['observed']}")
        # a fault of the registry itself: nobody knows which rules are missing, so nothing judged by it can pass
        self.faults = [f for f in self.findings if f['entity'] not in self.by_id or f['code'] in ('UNREADABLE', 'EMPTY', 'DUPLICATE ID')]
        self.own = own_gates() if wires is None else {}
        self.said_by = {}                                   # file -> the gates of the policy that reach it
        for (file, _), routes in self.wires.items():
            self.said_by.setdefault(file, set()).update(r.partition('/')[2] for r in routes if '/' in r)

    def for_kind(self, kind):
        return [r for r in self.rules if r.get('id') not in getattr(self,'superseded',{}) and kind in kinds_of(r)]

    def stamp(self, id):
        """what a decision about this rule rests on: its version, its checker's, and the digest of the checker with everything it uses"""
        row = self.by_id.get(id) or {}
        version = row.get('version') if row else VERSION
        return dict(rule_version=version, checker_version=version, checker_digest=self.now[checker_file(row)] if checker_file(row) else '')

    def qualify(self, name, gate=None):
        """the id of the rule a finding names. When the gate that reported it is known, the rule must be one of that gate's, even if the name
        fits only one rule or is spelled out in full. A bare name two families use is settled by the gate, or not at all"""
        hits = [self.by_id[name]] if name in self.by_id else [r for r in self.rules if r.get('emits') == name]
        if gate:
            def emitters(r):
                f=checker_file(r)
                exact=SCENE_RULE_GATES.get((f,r.get('id')))
                if exact is not None:return {exact}
                # Rendered findings are emitted by the trusted native visual
                # and optical part wrappers, not every helper that imports
                # rendered.finding/stamp_all (soundtrack, camera, narration).
                # This is an explicit rule-family route, not file-level
                # transitive dependency authority.
                if f=='gates/rendered.py' and r.get('id','').startswith('RND-'):
                    return {'rendered','optical-rnd'}
                if f=='narration/timing_record.py' and r.get('id') in ('NTR-01','NTR-02','NTR-03','NTR-04'):
                    return {{'NTR-01':'source-audio','NTR-02':'timing','NTR-03':'timing','NTR-04':'plan'}[r['id']]}
                return {r.get('gate'),r.get('family')} | (self.own.get(f) or self.said_by.get(f,set()))
            hits = [r for r in hits if gate in emitters(r)]
        return hits[0]['id'] if len(hits) == 1 else None

    def summary(self):
        legacy = [r for r in self.rules if r.get('legacy')]
        count = lambda rows, code: len({f['entity'] for f in self.findings if f['code'] == code} & {r['id'] for r in rows})
        codes = ('NO CHECKER', 'NO CONTROL', 'NO FAULT', 'NOT WIRED', 'DUPLICATE ID', 'INCOMPLETE', 'UNKNOWN KIND', 'NO VERSION', 'NOT RUN')
        rows = {'legacy': legacy, 'registered by modules': [r for r in self.rules if not r.get('legacy')]}
        return {name: dict(total=len(rs), clean=sum(1 for r in rs if r.get('id') not in self.gaps), **{c: count(rs, c) for c in codes}) for name, rs in rows.items()}


def main():
    if '--run' in sys.argv:
        run_index=sys.argv.index('--run')
        if '--keep-logs' in sys.argv[run_index+1:]:sys.exit('--keep-logs belongs before --run')
        went = run_suites(sys.argv[run_index + 1:] or None,keep_logs='--keep-logs' in sys.argv[1:run_index])
        for name, how in went.items():
            print(f'{name:14} {how}')
        sys.exit(0 if went and all(h.startswith('exit 0') for h in went.values()) else 1)
    reg = Registry()
    if '--json' in sys.argv:
        print(json.dumps(dict(summary=reg.summary(), rules=[dict(r, wired=wired(r, reg.wires), gaps=reg.gaps.get(r.get('id'), [])) for r in reg.rules], findings=reg.findings), indent=1))
    else:
        for name, s in reg.summary().items():
            print(name + ': ' + ', '.join(f'{k} {v}' for k, v in s.items()))
        for f in reg.findings:
            print(f"{f['verdict']} {f['code']:13} {f['entity']:28} {f['observed']}")
    sys.exit(1 if reg.findings else 0)


if __name__ == '__main__':
    main()
