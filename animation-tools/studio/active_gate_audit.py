"""Read-only build preflight over the actual policy/callback rule universe.

Historical registry rules not reached by a current route are not counted as
active. A route without mapped controls is a real gap, not a guessed pass.
This never runs tests, invokes media/providers, changes policy or approves
artifacts. Evidence is current existing regression receipt data only.
"""
import argparse,ast,hashlib,importlib.util,inspect,json,re,sys,textwrap
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
import registry as REG
import gateset as GS
import policy as PL
# Shared lazy dispatcher callbacks may cover many routes. File-order is not
# evidence of ownership. Scope the specific declared rule to the exact
# routed callback and declared source closure; no positive receipt invented.
LOCALIZED={
    'design-art-job-set/design-art-jobs':('assets/design_dispatch.py','DAJ-01'),
    'design-art-return-bytes/design-return-source':('assets/design_returns.py','DRS-01'),
    'design-art-raw/raw-provenance':('assets/design_returns.py','DAR-01'),
    'design-art-candidate-pack/design-candidate-pack':('assets/design_returns.py','DCP-01'),
    'design-art-candidate-set/design-candidate':('assets/design_dispatch.py','DAC-01'),
    'recurring-source-state-work/recurring-source-state-work':('studio/recurring_state_work_record.py','RECURRING-STATE-WORK-01'),
    'chapter-panel-state-work/chapter-panel-state-work':('studio/panel_state_work_record.py','PANEL-STATE-WORK-01'),
    'source-population-work-order/source-population-work-order':('studio/population_work_record.py','POPULATION-WORK-01'),
    'supplied-background-projection-request/supplied-projection-request':('world/supplied_background_projection.py','SBP-REQUEST-01'),
    'supplied-background-projection-candidate/supplied-projection-candidate':('world/supplied_background_projection.py','SBP-CANDIDATE-01'),
    'supplied-background-projection-observation/supplied-projection-observation':('world/supplied_background_projection.py','SBP-OBS-01'),
    'supplied-background-source/supplied-background-source':('world/supplied_background_adoption.py','SBA-SOURCE-01'),
    'supplied-background-adoption-request/supplied-background-request':('world/supplied_background_adoption.py','SBA-REQUEST-01'),
    'supplied-background-source-observation/supplied-background-observation':('world/supplied_background_adoption.py','SBA-OBS-01'),
    'supplied-background-adoption/supplied-background-adoption':('world/supplied_background_adoption.py','SBA-ADOPT-01'),
    'design-job-set/design-jobs':('assets/design_jobs.py','DJ-01'),
    'elevated-step-force-work-order/elevated-step-force-work':('motion/elevated_step_force_work.py','ESTEPFORCE-WORK-01'),
    'grounded-turn-force-diagnostic-work-order/grounded-turn-force-diagnostic-work':('motion/grounded_turn_force_authority.py','GTRF-DIAG-01'),
    'grounded-turn-force-work-order/grounded-turn-force-work':('motion/grounded_turn_force_authority.py','GTRF-WORK-01'),
    'grounded-turn-force-source-review/grounded-turn-force-review':('motion/grounded_turn_force_authority.py','GTRF-REVIEW-01'),
    'grounded-turn-force-authority/grounded-turn-force-authority':('motion/grounded_turn_force_authority.py','GTRF-AUTH-01'),
    'renderer-profile-recommendation/renderer-advice':('studio/renderer_profile_advice.py',('RENDERER-ADVICE-01','RENDERER-ADVICE-02')),
    'department-work-roster/department-roster':('studio/department_work_roster_record.py',('DWR-01','DWR-02')),
    'ordinary-prop-playback-jobs/playback-jobs':('film/ordinary_prop_playback.py','OPAV-01'),
    'ordinary-prop-playback-review/playback-review':('film/ordinary_prop_playback.py','OPAV-02'),
    'ordinary-prop-owner-review-work-order/owner-review-preparation':('film/ordinary_prop_playback.py','OPAV-03'),
    'grounded-turn-proof/grounded-turn':('motion/grounded_turn_record.py','GTRN-01'),
    'hand-wave-proof/hand-wave':('motion/hand_wave_record.py','WAVE-01'),
    'standing-bow-proof/standing-bow':('motion/standing_bow_record.py','BOW-01'),
    'typed-scene-runtime-camera-world-candidate/runtime-camera-world-candidate':('motion/scene_runtime_camera.py','TSCW-01'),
    'typed-scene-runtime-acoustic-work/runtime-acoustic-work':('finish/scene_runtime_acoustic_work.py','TSRAW-01'),
    'typed-scene-runtime-sound-roster/runtime-sound-roster':('finish/scene_runtime_sound_roster.py','TSRSR-01'),
    'typed-scene-runtime-sound-work/runtime-sound-work':('finish/scene_runtime_sound.py','TSRS-01'),
    'typed-scene-global-actor-work-roster/global-actor-work':('assets/scene_actor_global_work.py',('TSAG-01','TSAG-02')),
    'typed-scene-runtime-actor-view-work/actor-view-work':('assets/scene_actor_view_work.py',('TSAV-01','TSAV-02')),
    'typed-scene-runtime-actor-drawing-work/actor-drawing-work':('assets/scene_actor_drawing_work.py',('TSAW-01','TSAW-02')),
    'typed-scene-runtime-department-join/runtime-department-join':('studio/scene_department_join.py',('TSDJ-01','TSDJ-02')),
    'typed-scene-runtime-physical-calibration-candidate/runtime-physical-calibration':('motion/scene_runtime_physical_intake.py',('TSRC-01','TSRC-02')),
    'typed-scene-runtime-physical-work-order/runtime-physical-work':('motion/scene_runtime_physical_work.py',('TSRP-01','TSRP-02')),
    'typed-scene-runtime-motion-candidate/runtime-motion-candidate':('motion/scene_runtime_motion.py','TSRM-01'),
    'typed-scene-runtime-plan-review/runtime-plan-review-data':('motion/scene_runtime.py','TSRT-01'),
    'approved-typed-scene-runtime-plan/runtime-plan':('motion/scene_runtime.py','TSRT-02'),
    'approved-typed-scene-runtime-stage/runtime-stage':('motion/scene_runtime.py','TSRT-03'),
    'typed-scene-local-metric-review/local-metric-review-data':('motion/scene_local_metric.py','TSLR-01'),
    'approved-typed-scene-local-metric-return/local-metric-return':('motion/scene_local_metric.py','TSLR-02'),
    'performance-reference-request/reference-request':('assets/performance_reference_assets.py','PRA-01'),
    'performance-reference-observation/reference-observation':('assets/performance_reference_assets.py','PRA-02'),
    'approved-performance-reference/approved-reference':('assets/performance_reference_assets.py','PRA-03'),
    'performance-reference-reuse/reference-reuse':('assets/performance_reference_assets.py','PRA-04'),
    'typed-scene-performance-asset-work-orders/performance-asset-work':('assets/scene_performance_work.py','TSPA-01'),
    'typed-scene-local-metric-work-orders/local-metric-work':('plan/scene_metric_work.py','TSLM-01'),
    'approved-typed-scene-intrinsic-asset-binding/intrinsic-asset-binding':('plan/scene_intrinsic_binding.py','TSAI-COMBINED-01'),
    'typed-scene-prop-geometry-review/intrinsic-source-data':('world/scene_prop_intrinsic.py','TSPI-01'),
    'approved-typed-scene-actor-intrinsic-binding/actor-intrinsic-binding':('assets/scene_actor_intrinsic.py','TSAI-01'),
    'approved-typed-scene-prop-intrinsic-binding/intrinsic-source-binding':('world/scene_prop_intrinsic.py','TSPI-02'),
    'typed-scene-asset-source-authority/source-context':('series/scene_asset_source.py','TSAS-01'),
    'typed-scene-design-work-orders/source-design-work':('series/scene_asset_source.py','TSDW-01'),
    'typed-story-scene-asset-binding/typed-story-scene-asset-binding':('plan/story_scene_asset_binding.py',('TSAB-01','TSAB-02')),
    'typed-story-native-candidate/typed-story-native-candidate':('plan/story_scene_native_candidate.py',('TSN-01','TSN-02')),
    'hand-point-proof/hand-point':('motion/hand_point_record.py','POINT-01'),
    'passive-support-proof/passive-support':('motion/passive_support_record.py','PAS-SUP-01'),
    'typed-story-scene-jobs/typed-story-scene-jobs':('plan/story_scene_jobs_record.py',('TSJ-01','TSJ-02')),
    'scene-narration-alignment-metadata/scene-narration-alignment-metadata':('narration/scene_narration_record.py',('SNR-01','SNR-02')),
    'scene-local-narration-timing/scene-local-narration-timing':('narration/scene_local_timing.py',('SNL-01','SNL-02')),
    'scene-narration-reviewed-global/scene-narration-reviewed-global':('narration/scene_narration_review.py',('SNRG-01','SNRG-02')),
    'scene-narration-pre-native-requirements/scene-narration-pre-native-requirements':('narration/scene_narration_pre_native.py',('SNP-01','SNP-02')),
    'scene-narration-review-requirements/scene-narration-review-requirements':('narration/scene_narration_record.py',('SNR-03','SNR-04')),
    'typed-story-scene-sound-work/typed-story-scene-sound-work':('finish/source_scene_sound_record.py',('TSSW-01','TSSW-02')),
    'typed-story-scene-join/typed-story-scene-join':('plan/story_scene_join_record.py',('TSC-01','TSC-02')),
    'environment-light-design/physical-light':('render/environment_light_calibration.py','ELC-01'),
    'finite-fracture-candidate/finite-fracture':('world/finite_fracture.py',('FINITE-FRACTURE-01','FINITE-FRACTURE-02')),
    'terminal-route-proposal/terminal-proposal':('motion/terminal_route.py','TERM-ROUTE-01'),
    'terminal-route-proof/terminal-proof':('motion/terminal_route.py','TERM-ROUTE-02'),
    'typed-story-scene-assembly/typed-story-scenes':('plan/story_scene_record.py',('TSA-01','TSA-02')),
    'ordinary-prop-master-intent/prop-master-intent':('film/ordinary_prop_master.py','OPM-01'),
    'ordinary-prop-mixed-master/prop-master-candidate':('film/ordinary_prop_master.py','OPM-02'),
    'ordinary-prop-master-decoded/prop-master-decoded':('film/ordinary_prop_master.py','OPM-03'),
    'ordinary-prop-visual-story-jobs/visual-story-jobs':('render/ordinary_prop_visual_story_review.py','OVS-01'),
    'ordinary-prop-visual-story-review/visual-story-review':('render/ordinary_prop_visual_story_review.py','OVS-02'),
    'ordinary-prop-actor-frame-semantics/actor-frame-semantics':('render/ordinary_prop_actor_semantics.py','OPAS-01'),
    'ordinary-prop-actor-sequence-semantics/actor-sequence-semantics':('render/ordinary_prop_actor_semantics.py','OPAS-02'),
    'actor-perception-envelope/perception-envelope':('world/actor_perception.py',('APE-SRC-01','APE-SRC-02')),
    'ordinary-prop-scene-visible-mask/observer-delivery':('render/ordinary_prop_scene_media.py','OPSM-01'),
    'ordinary-prop-scene-amodal-job/amodal-job':('render/ordinary_prop_scene_media.py','OPSM-02'),
    'ordinary-prop-scene-amodal-mask/independent-amodal':('render/ordinary_prop_scene_media.py','OPSM-03'),
    'ordinary-prop-scene-empty-plate/plate-replay':('render/ordinary_prop_scene_media.py','OPSM-04'),
    'metric-source-work-order/metric-source':('motion/layout_requirements_record.py','MSW-01'),
    'metric-source-candidate/metric-source':('motion/layout_requirements_record.py','MSC-01'),
    'historical-environment-source-proof/historical-environment':('assets/environment_reuse_catalog.py','HER-01'),
    'historical-environment-candidate/historical-environment':('assets/environment_reuse_catalog.py','HER-02'),
    'historical-environment-readoption/historical-environment':('assets/environment_reuse_catalog.py','HER-03'),
    'world-geometry-role-candidate/geometry-role':('world/geometry_roles.py',('WORLD-GEOMETRY-ROLE-01','WORLD-GEOMETRY-ROLE-02')),
    'finite-world-occlusion-candidate/finite-occlusion':('world/finite_occlusion.py',('FINITE-OCCLUSION-01','FINITE-OCCLUSION-02')),
    'ordinary-prop-scene-frame-acquisition/scene-acquisition':('render/ordinary_prop_scene_bridge.py','OPS-01'),
    'ordinary-prop-scene-frame-proof/scene-frame':('render/ordinary_prop_scene_bridge.py','OPS-02'),
    'ordinary-prop-rendered/scene-rendered':('render/ordinary_prop_scene_bridge.py','OPS-03'),
    'ordinary-prop-visual-video/delivered':('film/ordinary_prop_visual_video.py','PVV-01'),
    'source-performance-requirements/source-performance':('motion/source_performance.py','SPREQ-01'),
    'source-performance-treatment/source-treatment':('motion/source_performance.py',('SPT-01','SPT-02')),
    'native-obligation-intent/native-obligations':('studio/native_obligation_intent.py','NOI-01'),
    'native-prop-contact-force-proof/contact-force':('world/native_prop_contact_force.py',('NPCF-01','NPCF-02')),
    'aperture-joint-bridge-candidate/aperture-joint-bridge':('motion/aperture_joint_bridge.py',('APERTURE-JOINT-BRIDGE-01','APERTURE-JOINT-BRIDGE-02')),
    'aperture-ready-arm-candidate/aperture-ready-arm':('motion/aperture_ready_arm.py',('APERTURE-READY-ARM-01','APERTURE-READY-ARM-02')),
    'ordinary-prop-amodal-capability/prop-amodal':('render/ordinary_prop_amodal.py','OPA-00'),
    'ordinary-prop-amodal-job/prop-amodal':('render/ordinary_prop_amodal.py','OPA-01'),
    'ordinary-prop-amodal-acquisition/prop-amodal':('render/ordinary_prop_amodal.py','OPA-02'),
    'ordinary-prop-amodal-proof/prop-amodal':('render/ordinary_prop_amodal.py','OPA-03'),
    'ordinary-prop-amodal-complete/prop-amodal':('render/ordinary_prop_amodal.py',('OPA-04', 'OPL-02')),
    'aperture-stance-candidate/aperture-stance':('motion/aperture_stance.py',('APERTURE-STANCE-01','APERTURE-STANCE-02')),
    'approved-chapter-coverage/approved-chapter-coverage':('series/approved_chapter_coverage.py','APPROVED-CHAPTER-COVERAGE-01'),
    'ordinary-prop-scene/prop-scene':('render/ordinary_prop_proof.py','OPPS-01'),
    'ordinary-prop-backend/prop-backend':('render/ordinary_prop_runtime.py','OPRT-01'),
    'ordinary-prop-render-candidate/prop-candidate':('render/ordinary_prop_runtime.py','OPRT-02'),
    'ordinary-prop-render-readback/prop-independent-readback':('render/ordinary_prop_proof.py','OPPV-01'),
    'coupled-aperture-candidate/coupled-aperture':('motion/coupled_aperture.py',('COUPLED-APERTURE-01','COUPLED-APERTURE-02')),
    'local-sfx-duck-intent/duck-intent':('finish/local_sfx_ducking.py', ('DUCK-01', 'DUCK-02')),
    'chapter-source-integrity/source-integrity':('series/source_integrity.py', ('CSI-01', 'CSI-02')),
    'prop-render-work/prop-render-work':('render/prop_render_work.py', ('PRW-01', 'PRW-02')),
    'prop-layer-scope/prop-layer-scope':('render/prop_layer_scope.py', ('PLS-01', 'PLS-02')),
    'prop-raster-request-set/prop-raster-requests':('render/prop_raster_requests.py', ('PRRS-01', 'PRRS-02')),
    'prop-layer-rgba/prop-raster-source':('render/ordinary_prop_raster.py', 'OPR-01'),
    'ordinary-prop-ledger/prop-layer-ledger':('render/ordinary_prop_ledger.py', 'OPL-01'),
    'aperture-work/aperture-work':('world/aperture_work.py', ('APW-01', 'APW-02')),
    'aperture-kinematic-review/aperture-kinematic':('world/native_aperture.py', 'NAP-01'),
    'aperture-source-authority/aperture-source-authority':('world/native_aperture.py', 'NAP-02'),
    'native-aperture-state/native-aperture-state':('world/native_aperture.py', 'NAP-03'),
    'aperture-motion-candidate/aperture-motion-candidate':('motion/aperture_adapter.py', ('APM-01', 'APM-02')),
    'precipitation-retention-model/precipitation-retention-model':('world/precipitation_retention.py', ('PRECIP-RETENTION-01', 'PRECIP-RETENTION-02')),
    'qualified-precipitation-work/qualified-precipitation-work':('finish/qualified_precipitation_work.py', ('QPW-01', 'QPW-02')),
    'precipitation-model-request/precipitation-model-request':('world/precipitation_model_qualification.py', 'PRECIP-MODEL-REQUEST'),
    'precipitation-model-qualification/precipitation-model-qualification':('world/precipitation_model_qualification.py', 'PRECIP-MODEL-QUALIFICATION'),
    'air-model-calibration-request/air-model-request':('world/air_model_qualification.py', 'AIR-MODEL-REQUEST'),
    'air-model-calibration/air-model-qualification':('world/air_model_qualification.py', 'AIR-MODEL-QUALIFICATION'),
    'approved-native-state-join/native-state-join':('world/approved_native_state_join.py', 'NATIVE-STATE-JOIN-01'),
    'reader-commitment-set/reader-protocol':('studio/reader_commit_reveal.py', 'RCR-01'),
    'reader-reveal-set/reader-protocol':('studio/reader_commit_reveal.py', 'RCR-02'),
    'reader-reveal-register/reader-protocol':('studio/reader_commit_reveal.py', 'RCR-03'),
    'reader-reveal-comparison/reader-protocol':('studio/reader_commit_reveal.py', 'RCR-04'),
    'renderrequest/request':('render/request_production.py', 'ARQ-01'),
    'motion/swept-world-solids':('gates/swept_world_solids.py',('SWO-01','SWO-02')),
    'motion/swept-world-support':('gates/swept_world_support.py',('SWW-01','SWW-02')),
    'motion/swept-body':('gates/swept_body.py',('SWB-01','SWB-02')),
    'motion/support':('gates/support.py', ('SUP-01', 'SUP-02', 'SUP-03', 'SUP-04', 'SUP-05', 'SUP-06', 'SUP-07', 'SUP-08', 'SUP-09', 'SUP-10', 'SUP-11', 'SUP-12')),

    'articulation-assembly-jobs/assembly-jobs':('assets/articulation_pipeline.py','AAJ-01'),
    'articulation-pose-evidence/pose-evidence':('assets/articulation_pipeline.py','APE-01'),
    'articulation-component-calibration/calibration-data':('assets/articulation_raster.py','PCL-01'),
    'articulation-pose-raster-plan/pose-raster-plan':('assets/articulation_raster.py','PRP-01'),
    'articulation-pose-layer/pose-layer':('assets/articulation_raster.py','PRL-01'),
    'articulation-pose-picture/pose-picture':('assets/articulation_raster.py','PRP-02'),
    'articulation-renderer-mask/renderer-mask':('assets/articulation_raster.py','PRM-01'),
    'articulation-observer-job/observer-job':('assets/articulation_observer.py','AOJ-01'),
    'articulation-observer-return/observer-return':('assets/articulation_observer.py','AOR-01'),
    'articulation-amodal-proof/amodal-proof':('assets/articulation_observer.py','AAP-01'),
    'articulation-pose-observation/pose-observation':('assets/articulation_observer.py','AOB-01'),
    'articulation-observer-acquisition/acquisition':('assets/articulation_acquisition.py','AOX-01'),
    'articulation-pose-visible-mask/visible-acquisition':('assets/articulation_acquisition.py','AOX-02'),
    'articulation-observer-response-source/response-acquisition':('assets/articulation_acquisition.py','AOX-03'),
    'articulation-independent-amodal-source/amodal-intake-source':('assets/articulation_amodal_intake.py','AMI-01'),
    'articulation-pose-amodal-mask/amodal-intake-mask':('assets/articulation_amodal_intake.py','AMI-02'),
    'historical-character-archive/historical-archive':('assets/historical_character_archive.py','HCA-01'),
    'historical-character-asset-candidate/historical-candidate':('assets/historical_character_archive.py','HCA-02'),
    'historical-character-asset-observation/historical-observation-data':('assets/historical_character_observation.py','HCO-01'),
    'historical-current-component-geometry/historical-component-geometry':('assets/historical_character_observation.py','HCO-02'),
    'chapter-scene-source-plan/scene-source-replay':('plan/chapter_scene_record.py','CSA-01'),
    'chapter-scene-assembly/scene-assembly-replay':('plan/chapter_scene_record.py',('CSA-02','CSA-03')),
    'native-turn-authoring/turn-author':('motion/native_turn_record.py','NTA-01'),
    'native-turn-motion-proof/turn-proof':('motion/native_turn_record.py','NTURN-REPLAY-01'),
    'native-render-visible-mask/observer-delivery':('render/native_render_media_worker.py','NRM-01'),
    'native-render-amodal-job/amodal-work-order':('render/native_render_media_worker.py','NRM-02'),
    'native-render-amodal-mask/independent-amodal':('render/native_render_media_worker.py','NRM-03'),
    'native-render-empty-plate/plate-replay':('render/native_render_media_worker.py','NRM-04'),
    'native-cel-observer-capability/cel-observer-capability':('finish/cel_independent_observer.py','CCO-03'),
    'native-cel-picture-observation/cel-picture-observation':('finish/cel_independent_observer.py','CCO-04'),
    'native-cel-sequence-observation/cel-sequence-observation':('finish/cel_independent_observer.py','CCO-05'),
    'chapter-native-schedule/chapter-native-replay':('plan/chapter_native_record.py',('CNS-01','CNS-05')),
    'chapter-native-local-plan/chapter-native-replay':('plan/chapter_native_record.py',('CNS-02','CNS-05')),
    'chapter-native-scene-bundle/chapter-native-replay':('plan/chapter_native_record.py',('CNS-03','CNS-05')),
    'chapter-native-placement/chapter-native-replay':('plan/chapter_native_record.py',('CNS-04','CNS-05')),
    'environment-prop-rgba/source-art':('world/environment_art_returns.py','EAR-02'),
    'environment-art-work-orders/environment-art-jobs':('world/environment_art_jobs.py','EAJ-01'),
    'environment-art-observation/environment-art-observation':('world/environment_art_returns.py','EAR-01'),
    'background-plate-catalog/visual-art':('world/environment_art_returns.py','EAR-03'),
    'background-requests/background-plan':('world/native_background_coverage.py','NBC-01'),
    'background-requests/visual':('world/native_background_coverage.py','NBC-01'),
    'background-observation/background-observation':('world/native_background_coverage.py','NBC-02'),
    'background-observation/production-visual':('world/native_background_coverage.py','NBC-02'),
    'plate/plate':('world/environment_art_returns.py','EAR-02'),
    'plate/migration':('world/environment_art_returns.py','EAR-02'),
    'background-layout-authoring-request/layout-authoring-request':('world/native_layout_authoring.py','NLA-01'),
    'background-layout-authoring-result/layout-authoring-result':('world/native_layout_authoring.py','NLA-02'),
    'environment-art-intent-request/environment-intent-request':('world/native_environment_intent.py','NEI-01'),
    'environment-art-dispatch-intent/environment-intent-result':('world/native_environment_intent.py','NEI-02'),
    'provider-terminal-delivery-evidence/live-provider-content':('studio/provider_live_gates.py','PLC-01'),
    'provider-terminal-attestation/live-executor-attestation':('studio/provider_live_gates.py','PLC-02'),
    'provider-charge-attestation/live-provider-charge':('studio/provider_live_gates.py','PLC-03'),
    'production-art-raw/live-delivery':('studio/provider_live_gates.py','PLD-01'),
    'production-cel-delivery/live-delivery':('studio/provider_live_gates.py','PLD-02'),
    'production-optical-part-observation/optical-rnd':('gates/rendered.py',tuple(f'RND-{i:02d}' for i in range(1,16))+('BND-06',)),

}
def verified_delegate(f,checker,rule,pair,files):
    # Some real gates are intentionally lazy imports; AST wiring only sees
    # module-level aliases. Validate the exact import and call before mapping
    # an explicitly known checker rule. This is audit routing, not evidence.
    if checker not in files:return False
    try:
        t=ast.parse(textwrap.dedent(inspect.getsource(f)))
        if pair=='production-optical-part-observation/optical-rnd' and checker=='gates/rendered.py':
            if f.__module__!='render.optical_parts' or f.__name__!='rnd_gate':return False
            mod=f.__globals__.get('RD')
            if Path(getattr(mod,'__file__','')).resolve()!=(ROOT/checker).resolve():return False
            return any(isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and isinstance(x.func.value,ast.Name) and x.func.value.id=='RD' and x.func.attr=='check' and any(k.arg=='optical' and isinstance(k.value,ast.Constant) and k.value.value is True for k in x.keywords) for x in ast.walk(t))
        if pair=='motion/support' and checker=='gates/support.py':
            if f.__module__!='bodies' or f.__name__!='g_support':return False
            delegate=f.__globals__.get('_plain_support')
            if not callable(delegate) or not getattr(delegate,'__closure__',None):return False
            cells=dict(zip(delegate.__code__.co_freevars,[x.cell_contents for x in delegate.__closure__]));check=cells.get('check')
            return callable(check) and check.__name__=='check' and Path(inspect.getfile(check)).resolve()==(ROOT/checker).resolve() and any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='_plain_support' for x in ast.walk(t))
        if pair=='renderrequest/request' and checker=='render/request.py':
            if f.__module__!='gateset' or f.__name__!='approved_render_request_gate':return False
            from render import request_production as ARQ
            if Path(ARQ.__file__).resolve()!=(ROOT/'render/request_production.py').resolve() or Path(ARQ.RQ.__file__).resolve()!=(ROOT/checker).resolve():return False
            dt=ast.parse(textwrap.dedent(inspect.getsource(ARQ.gate)))
            return any(isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and isinstance(x.func.value,ast.Name) and x.func.value.id=='RQ' and x.func.attr=='gate' for x in ast.walk(dt)) and any(isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and isinstance(x.func.value,ast.Name) and x.func.value.id=='ARQ' and x.func.attr=='gate' for x in ast.walk(t))
        fn=str(rule.get('checker','')).partition(':')[2]
        if not fn:return False
        module=Path(checker).stem;pkg=Path(checker).parent.as_posix().replace('/','.')
        aliases={a.asname or a.name for n in ast.walk(t) if isinstance(n,ast.ImportFrom) and n.module==pkg for a in n.names if a.name==module}
        direct={x.value.func.attr for x in ast.walk(t) if isinstance(x,ast.Return) and isinstance(x.value,ast.Call) and isinstance(x.value.func,ast.Attribute) and isinstance(x.value.func.value,ast.Name) and x.value.func.value.id in aliases}
        if fn in direct:return True
        # Current legacy/native split wrappers may dispatch to one local
        # function in the actual target module, which calls the declared gate.
        # Verify both links and exact target module file, never infer from name.
        import importlib
        target=importlib.import_module(pkg+'.'+module)
        if Path(target.__file__).resolve()!=(ROOT/checker).resolve():return False
        for name in direct:
            delegate=getattr(target,name,None)
            if not callable(delegate):continue
            dt=ast.parse(textwrap.dedent(inspect.getsource(delegate)))
            if any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id==fn for x in ast.walk(dt)):return True
        return False
    except (SyntaxError,TypeError,ValueError,OSError):return False
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def read_ci():
    spec=importlib.util.spec_from_file_location('_active_ci_source',ROOT/'regress/ci_source.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.DATA_ONLY_REVIEWED,module.classify(module.index())
def refs_of(r,field):
    x=r.get(field) or []
    return [x] if isinstance(x,str) else list(x)
class AuditTestIndex:
    """One byte-pinned test inventory for this read-only audit, never reused
    between audits. Identical name match semantics to registry.test_exists.
    At return, check every indexed byte again; changed source invalidates the
    audit instead of allowing stale test metadata."""
    def __init__(self,root=ROOT,suites=None):
        self.root=Path(root);self.suites=REG.SUITES if suites is None else suites;self.files={};self.matches={}
    def one(self,ref):
        suite,_,name=str(ref).partition('#')[0].partition(':')
        if suite not in self.suites:return f'{ref}: no such suite'
        path=self.root/self.suites[suite]
        if path not in self.files:
            if not path.is_file():self.files[path]=(None,None)
            else:
                raw=path.read_bytes();tree=list(ast.walk(ast.parse(raw.decode())))
                texts=[n.value.lower() for n in tree if isinstance(n,ast.Constant) and isinstance(n.value,str)]+[n.name.lower() for n in tree if isinstance(n,ast.FunctionDef)]
                self.files[path]=(hashlib.sha256(raw).hexdigest(),texts)
        digest,texts=self.files[path]
        if digest is None:return f'{ref}: {self.suites[suite]} does not exist'
        key=(path,name.lower())
        if key not in self.matches:
            wants={name.lower(),name.lower().replace('_',' ')};patterns=[re.compile(re.escape(w)+r'(?![\w-])') for w in wants]
            self.matches[key]=bool(name and any(x in wants or any(p.match(x) for p in patterns) for x in texts))
        return '' if self.matches[key] else f'{ref}: no such test in {self.suites[suite]}'
    def paths(self,name):
        return [p for k,p in self.suites.items() if k.startswith('f') and self.one(k+':'+name)=='']
    def changed(self):
        return [str(p.relative_to(self.root)) for p,(h,_) in self.files.items() if (hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None)!=h]

def check_ref(ref,r,receipts,now,approved,ci,index):
    ref=str(ref);suite,colon,name=ref.partition(':')
    if colon:
        missing=index.one(ref)
        paths=[REG.SUITES[suite]] if suite in REG.SUITES else []
    else:
        paths=index.paths(ref)
        missing='' if paths else f'{ref}: no regress/f*.py suite contains it'
    if missing:return dict(ref=ref,status='MISSING_TEST',why=missing)
    why=REG.not_run(ref,r,receipts,now)
    if not why:return dict(ref=ref,status='CURRENT_RECEIPT',paths=paths)
    review=[Path(x).name for x in paths]
    safe=[x for x in review if x in approved and not ci.get(x,{}).get('defer') and ci.get(x,{}).get('kind')=='SUITE']
    return dict(ref=ref,status='DEFERRED_CURRENT_RECEIPT' if safe else 'DEFERRED_CODE_ONLY_REVIEW',
                paths=paths,why=why,defer_reasons={x:ci.get(x,{}).get('defer',[]) for x in review if x not in safe})
def rule_meta(r,receipts,now,approved,ci,index):
    tests={}
    for field in ('controls','faults'):
        refs=refs_of(r,field)
        tests[field]=[check_ref(x,r,receipts,now,approved,ci,index) for x in refs] if refs else [dict(ref='',status='MISSING_TEST',why='no '+field+' named')]
    checker=REG.checker_file(r)
    return dict(rule=r['id'],checker=r.get('checker'),checker_problem=REG.checker_problem(r),
                checker_closure_sha256=now[checker] if checker else '',legacy=bool(r.get('legacy')),
                applies_to=r.get('applies_to'),unknown_kinds=[x for x in REG.kinds_of(r) if x not in REG.ALL_KINDS and x!=REG.STUDIO],tests=tests)
def pair_status(row):
    if row['type']=='SIGNER':return 'SOURCE_MISMATCH' if row.get('source_error') else 'SIGNER_REQUIRED'
    if row['type']=='MISSING_ROUTE':return 'MISSING_ROUTE'
    if row.get('source_error'):return 'SOURCE_MISMATCH'
    if not row['rules']:return 'NO_MAPPED_ACTIVE_RULE'
    if any(x['checker_problem'] or not x['checker_closure_sha256'] for x in row['rules']):return 'CHECKER_METADATA_GAP'
    if any(x.get('mapping')=='module-declared-unlocalized' for x in row['rules']):return 'RULE_SCOPE_UNLOCALIZED'
    if any(x.get('unknown_kinds') for x in row['rules']):return 'SCOPE_TAXONOMY_GAP'
    all_tests=[t for x in row['rules'] for s in x['tests'].values() for t in s]
    if any(t['status']=='MISSING_TEST' for t in all_tests):return 'TEST_METADATA_GAP'
    if any(t['status']!='CURRENT_RECEIPT' for t in all_tests):return 'DEFERRED_CURRENT_EVIDENCE'
    return 'CURRENT_REGRESSION_RECEIPTS'  # not production/visual acceptance
# The actual combined callbacks each emit one original defined-model result
# and a distinct independent calibrated-source result. Keep exact identities,
# not every unrelated rule imported by the source authority module.
MULTI_LOCALIZED={
    'motion/swept-body':{'gates/swept_body.py':{'SWB-01'},'world/swept_body_authority.py':{'SWB-02'}},
    'motion/swept-world-support':{'gates/swept_world_support.py':{'SWW-01'},'world/swept_clearance_authority.py':{'SWW-02'}},
    'motion/swept-world-solids':{'gates/swept_world_solids.py':{'SWO-01'},'world/swept_clearance_authority.py':{'SWO-02'}},
}
def build(receipt_source=REG.RECEIPTS):
    rules,errors=REG.collect();wires=REG.wiring();now=REG.Digests()
    receipts=REG.read_receipts(receipt_source);approved,ci=read_ci()
    superseded=REG.active_rule_successors({r['id']:r for r in rules})
    meta={};out=[];functions={};index=AuditTestIndex();by_checker={}
    for position,rule in enumerate(rules):by_checker.setdefault(REG.checker_file(rule),[]).append((position,rule))
    pairs=PL.POLICY['gates'];human=PL.POLICY['human']
    for kind,gates in pairs.items():
        for gate,rv in gates.items():
            pair=f'{kind}/{gate}';route=GS.ROUTES.get(kind,{}).get(gate);r=dict(kind=kind,gate=gate,rule_version=rv,rules=[])
            if gate in human:
                r.update(type='SIGNER',signer=human[gate],source_error='unexpected machine route for human gate' if route else '')
            elif route is None or str(rv).startswith('not-'):
                r.update(type='MISSING_ROUTE',source_error='listed not-built' if str(rv).startswith('not-') else 'no exact callback')
            else:
                f,files=route;module=Path(f.__code__.co_filename).resolve();files=list(files)
                own=module.relative_to(ROOT).as_posix() if module.is_relative_to(ROOT) else ''
                digests={i:now[i] for i in sorted(set(files+[own])) if i}
                valid=bool(own) and bool(files) and all(digests.values())
                r.update(type='MACHINE',callback=f.__module__+'.'+f.__qualname__,callback_file=own,route_files=files,
                         route_tool=f'{gate}@{GS.ident(files)}' if valid else '',route_closure_sha256=sha(digests) if valid else '',
                         source_error='' if valid else 'missing actual callback or declared source closure')
                owners={own,*files[:1]}
                explicit=LOCALIZED.get(pair)
                multi=MULTI_LOCALIZED.get(pair)
                if multi:owners.update(k for k in multi if k in files);explicit=None
                if explicit and explicit[0] in files:owners.add(explicit[0])
                if pair=='renderrequest/request' and 'render/request.py' in files:owners.add('render/request.py')
                if pair=='production-cel/visual-art' and own=='finish/production_cels.py' and 'finish/cel_picture_observation.py' in files:
                    owners.add('finish/cel_picture_observation.py') # actual independent cel observation subgate emits CELV-07
                if pair=='world-directives/source-proof' and own=='world/continuity_record.py' and f.__name__=='world_directives_source_proof' and 'world/continuity_adoption.py' in files:
                    owners.add('world/continuity_adoption.py') # exact conditional diagnostic adoption + existing WSP
                if pair=='plan-2/plan' and own=='studio/source_routes.py' and f.__name__=='plan_gate' and 'narration/timing_record.py' in files:
                    owners.add('narration/timing_record.py')  # explicit independent retiming adoption callback in the plan gate chain
                # This one legacy wrapper deliberately delegates the ART-xx
                # records to the older mapped-point checker; it downgrades
                # visual conclusions to proxy and is not current artistic QA.
                if pair=='art-records/actors' and own=='finish/art_on_record.py' and f.__name__=='gate' and 'finish/art_actors.py' in files:
                    owners.add('finish/art_actors.py')
                r['legacy_proxy_only']=pair=='art-records/actors'
                # A gate which calls a dependency does not become owner of
                # all dependency rules (e.g. source proof inspecting C2).
                # Function-level metadata is precise; file-level declarations
                # map to token-bearing reachable functions when possible.
                for _,rule in sorted([q for owner in owners for q in by_checker.get(owner,[])],key=lambda x:x[0]):
                    ck=REG.checker_file(rule)
                    if rule['id'] in superseded or ck not in owners:continue
                    if multi and rule['id'] not in multi.get(ck,set()):continue
                    if explicit and (ck!=explicit[0] or rule['id'] not in ((explicit[1],) if isinstance(explicit[1],str) else explicit[1])) and not (pair=='renderrequest/request' and ck=='render/request.py' and rule['id']=='RQ-01'):continue
                    qualified=bool(str(rule.get('checker','')).partition(':')[2])
                    reached=REG.wired(rule,wires)
                    token=rule.get('token') or rule.get('emits') or rule['id']
                    delegate=bool(explicit and verified_delegate(f,ck,rule,pair,files))
                    if qualified:
                        if pair not in reached and not delegate:continue
                        mapping='verified-lazy-delegate' if delegate else 'reachable-checker-function'
                    else:
                        if ck not in functions:functions[ck]=REG.functions(ROOT/ck)
                        localized={x for name,text in functions[ck].items() if REG.names(text,token) for x in wires.get((ck,name),[])}
                        # An explicitly module-level rule is mapped to the
                        # owning declared callback, but if its emitting
                        # function cannot be localized that is an open gap.
                        if localized:
                            if pair not in localized and not delegate:continue
                            mapping='verified-lazy-delegate' if delegate else 'reachable-rule-token'
                        else:mapping='module-declared-unlocalized'
                    key=(rule['id'],rule.get('module'),rule.get('checker'))
                    if key not in meta:meta[key]=rule_meta(rule,receipts,now,approved,ci,index)
                    r['rules'].append(dict(meta[key],mapping=mapping))
                r['rules'].sort(key=lambda q:q['rule'])
                r['historical_compatibility']=own=='studio/legacy_on_record.py'
            r['status']=pair_status(r);out.append(r)
    changed=index.changed()
    code_changed=now.changed()
    if code_changed:errors=[*errors,dict(error='checker/dependency bytes changed during audit',files=code_changed)]
    if changed:errors=[*errors,dict(error='test inventory bytes changed during audit',files=changed)]
    extra=[f'{k}/{g}' for k,gs in GS.ROUTES.items() for g in gs if g not in pairs.get(k,{})]
    return dict(format='active-gate-audit-1',status='BLOCKED' if errors or extra or any(x['status'] not in ('CURRENT_REGRESSION_RECEIPTS','SIGNER_REQUIRED') for x in out) else 'ROUTED_REGRESSIONS_CURRENT',
                no_media_or_provider_invoked=True,policy_sha256=sha(PL.POLICY),scope='current policy/callback routes; historical unreachable registry rules excluded',
                policy_pairs=len(out),counts=dict(Counter(x['status'] for x in out)),module_errors=errors,unused_routes=extra,
                pairs=out)
def main():
    p=argparse.ArgumentParser();p.add_argument('--json',action='store_true');p.add_argument('--receipts',type=Path,default=REG.RECEIPTS);a=p.parse_args()
    d=build(a.receipts)
    if a.json:print(json.dumps(d,indent=1))
    else:
        print(d['status'],d['policy_pairs'],d['counts'])
        for x in d['pairs']:
            if x['status'] not in ('CURRENT_REGRESSION_RECEIPTS','SIGNER_REQUIRED'):print(f"{x['kind']}/{x['gate']}: {x['status']} ({len(x['rules'])} active mapped rules)")
    return 0 if d['status']=='ROUTED_REGRESSIONS_CURRENT' else 1
if __name__=='__main__':sys.exit(main())
