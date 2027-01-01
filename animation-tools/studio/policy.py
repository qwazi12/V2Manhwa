"""THE RELEASE POLICY: what each kind of file must pass, and under which rule version, before it may go into a release.
General to every project. A gate listed here that no tool records yet blocks on purpose: nothing of that kind can be released until
the stage that answers it is built. `human` names the gates only a person answers, and the role that may (studio/signer.py)."""
import sys,subprocess; from pathlib import Path
# Single live authority object for historical CLI and package imports.
if __name__ in ('policy','studio.policy'):
    _authority_module=sys.modules[__name__]
    for _authority_alias in ('policy','studio.policy'):
        if _authority_alias in sys.modules and sys.modules[_authority_alias] is not _authority_module:
            raise RuntimeError('duplicate studio authority module: '+_authority_alias)
        sys.modules[_authority_alias]=_authority_module
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'plan')]
import film  # pin native package before legacy modules alter sys.path
import timeline,continuity,blocking,coverage,movement,rigcontract,world_actors,composition,rendered,soundtrack,temporal,support,grasp,bodies
sys.path+=[str(R),str(R/'character'),str(R/'finish'),str(R/'render'),str(R/'assets'),str(R/'world')]; import art_on_record, conversion, voice, sheet as _SH,skeleton as _SK,articulation as _AR,assembly as _AS
import xsheet as XS, layerplan as LP, soundplan as SP, request as RQ, backends as RB, bloodshot_layers as BS, native_gates as NG
from assets import pack_gate as PG, pack_visual_review as PAV
from motion import layout_approved as AAG
from world import native_continuity_proof as NCP
from finish import sound_delivery_credit as SDC
from world import source_ambient_response as SAR, precipitation_contact as PCB
from world import precipitation_coordinator as PPA, precipitation_exposure as PPE, precipitation_record as PREC, state_gate as WG, background_gate as BG, background_contracts as BGC, wind_physical as WPH, wind_worker as WW, source_proof as WSP, air_invariants as AINV, visibility_worker as VIS, actor_performance as APERF, prop_continuity as PCW, prop_production as PPP, source_state_effects as SSE, continuity_record as CR
from finish import sound_worker as SW, sound_master as SM, sound_editorial as SED, sound_assets as SAS, local_sfx_mix as LSM, local_sfx_package as LSP, reviewed_sound as RSB
from finish import acoustic_review as ACR
import motion_camera as MCAM
from narration import timing_record as NTR,source_review as NRW
from film import semantic_jobs_record as SJR
from studio import capability_record as CAP,source_routes as CSR,source_normalization as SN
from plan import chapter_scene_record as CHSC,chapter_native_record as CHNR
from world import chapter_scene_world_record as CWR
from series import chapter_coverage_record as CHC
from finish import cel_on_record as CEL, shot_plan as SHOTS, native_guides as NGUIDE, cel_visual_review as CVR, background_observation as BGO, background_projection_preflight as BPP, production_cels as PCR, art_execution as AEX, art_dispatch as AD
from motion import narrator_disposition as ND,native_turn_record as NTURN,elevated_step_record as ESTEP,native_turn_authority as NTSA,grounded_jump_record as GJUMP,grounded_jump_authority as GJA,grounded_jump_force as GJF,grounded_jump_force_diagnostics as GD,seat_cycle_record as SCYCLE
from finish import performance_record as PERFREC,speech_performance as SPE,mouth_calibration as MCL,speech_mouth_work as SMW
from motion import blender_preview_worker as BP, preview_proof as PRV, camera_intent_worker as CAMI, layout_author_record as LAR
from studio import legacy_on_record as LEG,provider_source_record as PSR,provider_doc_record as PDR
from finish import native_effect_material as NEM
from finish import native_effect_work as NEW, native_effect_geometry as NEG
from render import native_optical_recipe as NOR, native_optical_proof as NOP, native_optical_consumer as NCR, optical_successor as OSP
from render import worker as RW, proof_on_record as RPO, raster_provenance as RPV, native_raster_plan as NRP, isolated_backend as IB, candidate_coordinator as BSC, environment_recipe as ENV, environment_visual as EV, native_occlusion_record as NOC, depth_rank_consumer as DRC, ranked_candidate as RC, environment_frame_plan as EFP, environment_rank_layers as ERL, environment_rank_consumer as ERC, actor_shadow as ASG
from render import backend_qualification as BQ
sys.path.insert(0,str(R/'film')); import final_on_record as FIN, mux_worker as MUX, semantic_on_record as SEM; sys.path.remove(str(R/'film'))

PDR_EVIDENCE_GATES={k:k+'-review' for k in PDR.EVIDENCE}
from motion import preview_technical as PVT,preview_execution as PVX
from motion import preview_visual as PVO
from film import visual_video as VV
from render import observed_render as OBR
from render import native_render_acquisition as NRA
from render import ordinary_auxiliary as OA
from studio import provider_live_gates as PLG
from motion import grounded_turn_force_authority as GTRF,seat_cycle_force_work as SFW,elevated_step_force_work as EFW
POLICY=dict(
 human={'scene-prop-geometry-owner':'owner','scene-prop-geometry-reviewer':'reviewer','supplied-background-observed-owner':'owner','supplied-background-source-review':'reviewer','supplied-background-source-owner':'owner','film-independent-playback-review':'reviewer','film-semantic-sequence-review':'reviewer','film-semantic-shot-review':'reviewer','optical-calibrated-reference-request-owner':'owner','optical-calibrated-reference-request-review':'reviewer','optical-calibrated-view-request-owner':'owner','optical-calibrated-view-request-review':'reviewer','optical-calibrated-camera-request-owner':'owner','optical-calibrated-camera-request-review':'reviewer','production-optical-frame-attestation-request-owner':'owner','production-optical-frame-attestation-request-review':'reviewer','optical-metric-observation-request-owner':'owner','optical-metric-observation-request-review':'reviewer','optical-physical-light-request-owner':'owner','optical-physical-light-request-review':'reviewer','environment-light-authoring-owner':'owner','environment-light-authoring-review':'reviewer',GTRF.RG:'reviewer',GTRF.OG:'owner','ordinary-prop-audiovisual-review':'reviewer','typed-scene-editorial-review':'reviewer','ordinary-prop-master-owner':'owner','historical-env-prior-owner':'owner','historical-env-prior-reviewer':'reviewer','historical-env-current-owner':'owner','historical-env-current-reviewer':'reviewer','ordinary-prop-whole-visual-review':'reviewer','ordinary-prop-body-raw-observation':'reviewer','ordinary-prop-amodal-capability-review':'reviewer','ordinary-prop-amodal-review':'reviewer','prop-isolation-review':'reviewer','prop-render-owner':'owner','aperture-kinematic-owner':'owner','aperture-kinematic-reviewer':'reviewer',GJF.RG:'reviewer',GJF.OG:'owner',GJA.RG:'reviewer',GJA.OG:'owner','mouth-component-raw-calibration':'reviewer',NTSA.RG:'reviewer',NTSA.OG:'owner','optical-mouth-raw-observation':'reviewer','optical-face-hand-raw-observation':'reviewer','face-hand-raw-observation':'reviewer','speech-mouth-raw-observation':'reviewer','environment-intent-owner':'owner','environment-intent-review':'reviewer','layout-authoring-owner':'owner','layout-source-review':'reviewer',SJR.ACK:'reviewer','production-optical-delivery-owner':'owner','production-optical-source-owner':'owner','production-optical-source-reviewer':'reviewer','production-optical-execution-owner':'owner','production-optical-execution-reviewer':'reviewer',PVO.REVIEW:'reviewer','cel-picture-review':'reviewer','design-measurement-intake':'reviewer',PVT.OWNER:'owner',PVT.ISOLATION:'reviewer',PVT.REVIEW:'reviewer',ND.GATE:'reviewer',MCL.REVIEW:'reviewer',CSR.AMI_PACKET_REVIEW:'reviewer',CSR.AMODAL_REVIEW:'reviewer',NRW.GATE:'reviewer',CSR.C2_DESIGN_OWNER:'owner',CSR.C2_SHEET_OWNER:'owner','source-rights':'owner','source-listening':'reviewer','component-observation-review':'reviewer','multiview-component-owner':'owner',CSR.ODI_OWNER:'owner','design-observation-review':'reviewer',IB.REVIEW:'reviewer',IB.OWNER:'owner',**{g: 'reviewer' for g in PDR_EVIDENCE_GATES.values()},'playback':'owner','review':'reviewer','design':'owner','render':'owner','bloodshot-art':'owner','master-mux':'owner','preview-render':'owner','art-dispatch':'owner','executor-isolation':'reviewer','executor-started':'reviewer','executor-terminal':'reviewer','provider-art-charge':'reviewer','provider-charge-source':'reviewer','executor-delivery-content':'reviewer','executor-settlement':'reviewer','production-optical-final-owner':'owner','production-optical-final-reviewer':'reviewer','production-optical-admission-owner':'owner','cel-sequence-review':'reviewer','cel-observer-capability-review':'reviewer','production-optical-master-owner':'owner',NRA.REVIEW:'reviewer','native-amodal-packet-review':'reviewer','optical-mask-delivery-owner':'owner',OA.OWNER:'owner',OA.REVIEW:'reviewer',OA.ART:'reviewer','environment-art-owner':'owner','calibrated-view-delivery-owner':'owner',AAG.OWNER:'owner',AAG.REVIEWER:'reviewer'},
 given=['supplied-background-source',BQ.KIND,'source-shadow-visibility-intent','optical-physical-light-intent','production-optical-source-delivery','production-optical-frame-attestation','production-optical-backend-intent',PVO.CAP,'optical-backend-intent',OSP.INTENT,PVT.BACKEND,'articulation-amodal-review-packet',NEG.INTENT,EFP.INTENT,'local-sfx-source',IB.EXE_KIND,'narration-source-audio','design','character-sheet','coverage','cel','audio-intent','production-optical-independent-review-intent','native-cel-observer-capability',NRA.CAP,'production-optical-part-intent','production-optical-mask-delivery',OA.DESIGN,'production-optical-empty-plate-intent','optical-metric-observation-intent','optical-calibrated-camera-intent','optical-calibrated-view-delivery','optical-calibrated-view-intent','optical-calibrated-reference-intent'],
 parts=['design','sheet','rig','world','character-sheet','skeleton','articulation','cel','conversion','asset-catalog','asset-pack','cel-job-set','cel-return-set','cel-candidate','production-cel-job-set','production-art-raw','production-cel','production-cel-return-set','metric-layout','stage','background-layout','background-plate-catalog','actor-state-plan','actor-visibility','air-spec','air-roster'],    # kinds a film is made with. A project that has only these and raw files makes no film and owes nothing as one; any other kind, a plan or a coverage file makes it a film, and everything the film owes must be covered (studio/obligations.py)
 left_handed=['bake'],                               # kinds in the older left-handed world. None of them may meet motion-3 (right-handed) in one stage: studio/run.py always refuses a bake, because no converter exists for one; older geometry records come in through a conversion
 picture=['drawings','rendered','video','film'],     # kinds that show the movement: a stage that makes one must have a movement among everything it is made from
 internal=['supplied-background-source-observation','supplied-background-adoption','supplied-background-adoption-request',EFW.KIND,SFW.KIND,*GTRF.MODES,'renderer-profile-recommendation','department-work-roster','ordinary-prop-playback-jobs','ordinary-prop-playback-review','ordinary-prop-owner-review-work-order','grounded-turn-proof','typed-story-scene-jobs','typed-story-scene-join','typed-story-native-candidate','typed-story-scene-asset-binding','typed-scene-asset-source-authority','typed-scene-design-work-orders','typed-scene-prop-geometry-review','approved-typed-scene-prop-intrinsic-binding','background-layout-seed','head-action-proof','hand-wave-proof','standing-bow-proof','hand-point-proof','source-reaction-scope','environment-light-authoring-request','optical-physical-light-request','optical-calibrated-reference-request','optical-calibrated-view-request','optical-calibrated-camera-request','production-optical-frame-attestation-request','optical-metric-observation-request','finite-fracture-candidate','terminal-route-proposal','terminal-route-proof','typed-story-scene-assembly','ordinary-prop-master-intent','ordinary-prop-mixed-master','ordinary-prop-master-decoded','historical-environment-source-proof','historical-environment-candidate','historical-environment-readoption','ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review','world-geometry-role-candidate','metric-source-work-order','metric-source-candidate','adaptive-geometry-claims-generated','ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics','actor-perception-envelope','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate','finite-world-occlusion-candidate','ordinary-prop-scene-frame-acquisition','ordinary-prop-scene-frame-proof','ordinary-prop-rendered','ordinary-prop-visual-video','source-performance-requirements','source-performance-treatment','native-obligation-intent','native-prop-contact-force-proof','ordinary-prop-amodal-capability','ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete','aperture-joint-bridge-candidate','aperture-ready-arm-candidate','aperture-stance-candidate','coupled-aperture-candidate','ordinary-prop-scene','ordinary-prop-backend','ordinary-prop-render-candidate','ordinary-prop-render-readback','approved-chapter-coverage','prop-layer-rgba','ordinary-prop-ledger','aperture-kinematic-review','aperture-source-authority','native-aperture-state','aperture-motion-candidate','reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison','approved-native-state-join','prop-raster-request-set','aperture-work',GD.KIND,GJF.WORK,GJF.REVIEW,GJF.PROOF,'chapter-source-integrity','precipitation-retention-model','qualified-precipitation-work','series-research-continuity','precipitation-model-request','precipitation-model-qualification','local-sfx-duck-intent','air-model-calibration-request','air-model-calibration','prop-layer-scope','prop-render-work','reader-work-orders',GJA.REVIEW,GJA.KIND,SDC.KIND,PCB.KIND,SAR.KIND,CR.SOURCE_REQUIREMENTS,GJUMP.KIND,SCYCLE.KIND,BQ.KIND,'mouth-source-requirements','source-shadow-visibility-intent','source-shadow-visibility-proof',NTSA.REVIEW,NTSA.OWNER,NTSA.KIND,'optical-mouth-coverage','optical-face-hand-coverage','face-hand-frame-proof','face-hand-coverage','speech-mouth-frame-proof','speech-mouth-coverage','optical-physical-light-intent','optical-physical-light-proof',*CWR.MODES,CHSC.SOURCE,CHSC.KIND,'series-research','production-optical-source-delivery','production-optical-frame-attestation','production-optical-backend-intent','production-optical-source-frame',PVO.CAP,PVO.JOB,PVO.OBS,PVO.JUDGE,NTURN.AUTHOR,NTURN.PROOF,'production-optical-qualification','production-optical-source-proof','production-optical-render-execution','production-optical-independent-review','optical-backend-intent','optical-render-candidate',OSP.INTENT,OSP.REVIEW,OSP.KIND,'historical-current-component-geometry','historical-character-asset-observation',NCR.KIND,NOP.INTENT,NOP.STYLE,NOP.RECEIVER,PVT.BACKEND,PVT.KIND,PVT.RENDER,PVT.RGBA,PVT.LABEL,PVT.DEPTH,PVT.JOINTS,PVT.ALIGN,PVT.ACCEPT,'sound-procurement-draft',NOR.KIND,ND.BODY,ND.KIND,MCL.KIND,SMW.KIND,'articulation-amodal-review-packet',SPE.KIND,NEG.INTENT,NEG.STYLE,NEG.KIND,'articulation-observer-acquisition','historical-character-readoption-jobs','historical-character-archive','historical-character-asset-candidate','native-character-reuse-proof',NEW.KIND,ASG.KIND,ERC.RASTER,ERC.LEDGER,ERL.KIND,ERL.RECEIVER,'navigation-proposal','native-render-visible-mask','native-render-amodal-mask','native-render-empty-plate',EFP.KIND,EFP.LIGHT,EFP.INTENT,NRW.KIND,'articulation-observer-job','articulation-observer-return','articulation-amodal-proof','articulation-observer-response-source','articulation-pose-visible-mask','articulation-pose-amodal-mask','articulation-independent-amodal-source','articulation-component-calibration','articulation-pose-raster-plan','articulation-renderer-mask','articulation-assembly-jobs','articulation-pose-evidence','articulation-pose-layer','articulation-pose-picture','articulation-pose-mask','articulation-pose-observation','articulation-work-orders','c2-design-draft','c2-design-set','c2-model-sheet','c2-sheet-unsigned','c2-sheet-signature','c2-unsigned-package','design-view-materialized',RSB.KIND,CR.LEDGER,CR.AUTHOR,CR.COMPILE,'component-art-observation','component-catalog-recipe','component-materialized','multiview-component-catalog','approved-multiview-asset-pack',DRC.KIND,DRC.RASTER,RC.PROVIDER,RC.CANDIDATE,LSP.PCM,LSP.REPORT,LSP.MASTER,'original-design-intent',LSM.KIND,NOC.KIND,NOC.COVER,NOC.DEPTH,SED.KIND,SAS.KIND,'local-sfx-source','original-story-source-record','character-design-observation','character-sheet-recipe','candidate-design-adoption',PERFREC.EXPOSURE,PERFREC.WORK,SN.SOURCE,SN.READING,IB.EXE_KIND,IB.KIND,'chapter-source-record','design-job-set','design-art-job-set','design-art-candidate-set','design-art-raw','design-art-return-bytes','design-art-candidate-pack',ENV.KIND,ENV.PROP_KIND,EV.KIND,EV.RAW_KIND,EV.OBS_KIND,'capability-preflight','semantic-review-job-set','narration-source-audio','narration-plan-timing','native-raster-plan','adaptive-constraints','production-optical-independent-review-intent','production-optical-mux-admission','native-cel-observer-capability','native-cel-picture-observation','native-cel-sequence-observation',OBR.KIND,'production-optical-master-intent',NRA.CAP,NRA.ACQ,'native-render-amodal-job',CHC.KIND,'production-optical-part-intent','production-optical-mask-delivery','production-optical-observed-mask','production-optical-part-observation','production-optical-empty-plate','production-optical-visual-video',OA.DESIGN,OA.RECIPE,OA.PAINT,'production-optical-empty-plate-intent','environment-art-work-orders','environment-art-observation',*CHNR.MODES,'optical-metric-observation-intent','optical-actor-metric-surface-reference','optical-calibrated-pose-view','background-layout-authoring-request','background-layout-authoring-result',ESTEP.KIND,'environment-art-intent-request','environment-art-dispatch-intent','optical-calibrated-camera-intent','optical-calibrated-view-delivery','optical-calibrated-view-intent','optical-calibrated-reference-intent','optical-calibrated-view-job',NCP.KIND,AAG.REVIEW,AAG.CONSTRAINT]+list(PDR.TOOL + PDR.EVIDENCE + PDR.DOC)+['asset-catalog', 'asset-pack', 'cel-job-set', 'cel-return-set', 'cel-candidate', 'production-cel-job-set', 'production-art-raw', 'production-cel', 'production-cel-return-set', 'production-cel-delivery', 'art-execution-authorization', 'provider-terminal-delivery-evidence', 'provider-terminal-attestation', 'provider-charge-attestation', 'provider-settlement-attestation', 'provider-executor-attestation', 'provider-process-start-attestation', 'provider-charge-source', 'provider-request', 'provider-billing-record', 'metric-layout', 'stage', 'shot-plan', 'native-guides', 'native-preview-plan', 'native-preview-frame', 'native-preview-proof', 'xsheet', 'picture-plan', 'sound-plan', 'renderrequest', 'renderresult', 'bloodshot-raster', 'bloodshotlayers', 'bloodshot-render-candidate', 'final-mux-intent', 'actor-state-tracks', 'world-compile', 'world-directives', 'world-source-evidence', 'actor-state-plan', 'actor-visibility', 'air-tracks', 'air-spec', 'air-roster', 'wind-field', 'wind-source', 'wind-contract', 'wind-pin', 'sound-worker-pcm', 'sound-worker-report', 'sound-master', 'background-layout', 'background-plate-catalog', 'background-requests', 'background-observation', 'prop-continuity',PPP.KIND, 'source-state-effects', 'precipitation-spec', 'precipitation-tracks', 'camera-intent', 'background-projection-preflight', 'video', PPE.KIND],
 raw=['panel','code','data','report'],            # inputs and by-products: source panels (release permission is judged on the source record), tool code, plain data, reports
 gates={
  'supplied-background-source-observation':{'supplied-background-observation':'supplied-background-observation-1','supplied-background-observed-owner':'supplied-background-observation-adoption-1'},
  'supplied-background-adoption':{'supplied-background-adoption':'supplied-background-observation-adoption-1'},
  'supplied-background-source':{'supplied-background-source':'supplied-background-adoption-1'},
  'supplied-background-adoption-request':{'supplied-background-request':'supplied-background-adoption-1','supplied-background-source-review':'supplied-background-adoption-1','supplied-background-source-owner':'supplied-background-adoption-1'},
  'mouth-source-requirements':{'mouth-source-requirements':'mouth-source-requirements-1'},
  'optical-mouth-coverage':{'optical-mouth-coverage':'optical-mouth-coverage-2'},
  'optical-face-hand-coverage':{'optical-face-hand-coverage':'optical-face-hand-coverage-9'},
  'face-hand-frame-proof':{'face-hand-frame-proof':'face-hand-frame-proof-11'},
  'face-hand-coverage':{'face-hand-coverage':'face-hand-coverage-3'},
  'speech-mouth-frame-proof':{'mouth-frame-proof':'speech-mouth-frame-proof-3'},
  'speech-mouth-coverage':{'mouth-coverage':'speech-mouth-coverage-1'},
  PVO.CAP:{'preview-observer-capability':PVO.CAP_RULE,PVO.REVIEW:PVO.REVIEW_RULE},
  PVO.JOB:{'preview-visual-job':PVO.JOB_RULE},PVO.OBS:{'preview-visual-observation':PVO.OBS_RULE},PVO.JUDGE:{'preview-visual-judgement':PVO.JUDGE_RULE},
  PVT.BACKEND:{'backend-record':PVT.BACKEND_RULE,PVT.ISOLATION:PVT.ISOLATION_RULE},
  PVT.KIND:{'preview-technical-plan':PVT.RULES,PVT.OWNER:PVT.OWNER_RULE},
  PVT.RENDER:{'actual-renderer-execution':PVX.RULES},
  PVT.RGBA:{'actual-readback':PVX.READ_RULE},PVT.LABEL:{'actual-readback':PVX.READ_RULE},PVT.DEPTH:{'actual-readback':PVX.READ_RULE},PVT.JOINTS:{'actual-readback':PVX.READ_RULE},
  PVT.ALIGN:{'preview-alignment':PVT.ALIGN_RULE},PVT.ACCEPT:{'preview-acceptance':PVT.ACCEPT_RULE,PVT.REVIEW:PVT.REVIEW_RULE},
  ND.BODY:{ND.GATE:ND.RULES},
  ND.KIND:{'narrator-disposition':ND.RULES,'physical-visual-audio':'not-built'},
  MCL.KIND:{'mouth-calibration':MCL.RULES,MCL.REVIEW:MCL.REVIEW_RULE},
  SMW.KIND:{'mouth-work':SMW.RULES,'actual-mouth-art':'not-built'},
  SPE.KIND:{'speech-performance':SPE.RULES,'actual-mouth-art':'not-built'},
  PERFREC.EXPOSURE:{'performance-exposure':PERFREC.RULES,'art-proof':'not-built'},
  PERFREC.WORK:{'performance-work-orders':PERFREC.RULES,'paint-proof':'not-built'},
  SN.SOURCE:{'normalize-source':SN.RULES},
  SN.READING:{'normalize-reading':SN.RULES},
  'reader-work-orders':{'reader-work-orders':'reader-work-orders-1'},
  CHSC.SOURCE:{'scene-source-replay':CHSC.RULES},
  CHSC.KIND:{'scene-assembly-replay':CHSC.RULES},
  CHC.KIND:{'chapter-coverage-replay':CHC.RULES},
  **{k:{'chapter-native-replay':CHNR.RULES} for k in CHNR.MODES},
  **{k:{'chapter-scene-world-replay':CWR.RULES} for k in CWR.MODES},
  SED.KIND:{'editorial':SED.RULES,'acoustic-review':ACR.RULES},
  'series-research':{'series-research':'series-research-1'},
  'series-research-continuity':{'series-research-continuity':'series-research-continuity-1'},
  NTURN.AUTHOR:{'turn-author':NTURN.RULES,'source-authority':'not-built'},
  NTURN.PROOF:{'turn-proof':NTURN.PROOF_RULES,'source-authority':'not-built'},
  NTSA.REVIEW:{NTSA.RG:NTSA.RR},NTSA.OWNER:{NTSA.OG:NTSA.OR},NTSA.KIND:{NTSA.SG:NTSA.RULES,'production-source-calibration':'not-built'},
  ESTEP.KIND:{'elevated-step':ESTEP.RULES,'source-authority':'not-built'},
  GD.KIND:{'force-diagnosis':GD.RULES},
  SFW.KIND:{SFW.GATE:SFW.RULES},
  EFW.KIND:{EFW.GATE:EFW.RULES},
  GTRF.DIAG_WORK:{GTRF.DG:GTRF.DIAG_RULES},GTRF.WORK:{GTRF.WG:GTRF.WORK_RULES},GTRF.REVIEW:{GTRF.QG:GTRF.REVIEW_RULES,GTRF.RG:GTRF.RR,GTRF.OG:GTRF.OR},GTRF.KIND:{GTRF.SG:GTRF.RULES},
  GJF.WORK:{GJF.W_GATE:GJF.RULES},GJF.REVIEW:{GJF.R_GATE:GJF.RULES,GJF.RG:GJF.RR,GJF.OG:GJF.OR},GJF.PROOF:{GJF.P_GATE:GJF.RULES},
  GJA.REVIEW:{GJA.TECH:GJA.RULES,GJA.OG:GJA.OR,GJA.RG:GJA.RR},GJA.KIND:{GJA.SG:GJA.RULES},
  GJUMP.KIND:{'grounded-jump':GJUMP.RULES,'source-authority':'not-built'},
  SCYCLE.KIND:{'seat-cycle':SCYCLE.RULES,'source-authority':'not-built'},
  SDC.KIND:{'credit-work':SDC.RULES},
  'sound-procurement-draft':{'procurement':'sound-procurement-2','source-asset-clearance':'sound-procurement-source-clearance-2'},
  RSB.KIND:{'reviewed-binding':RSB.RULES},
  LSP.PCM:{'pcm':LSP.PCM_RULES},
  LSP.REPORT:{'package':LSP.RULES,'listening':LSP.LISTEN_RULES},
  LSP.MASTER:{'master':LSP.MASTER_RULES},
  'local-sfx-duck-intent':{'duck-intent':'local-sfx-narration-duck-intent-1'},
  LSM.KIND:{'mix-intent':LSM.RULES},
  SAS.KIND:{'bindings':SAS.RULES,'rights-listening':SAS.BIND_REVIEW},
  'local-sfx-source':{'source':SAS.SOURCE_RULES,'source-rights':SAS.SOURCE_RIGHTS,'source-listening':SAS.SOURCE_LISTEN,'rights-listening':SAS.SOURCE_REVIEW},
  'original-design-intent':{'original-intent-data':CSR.ODI_RULE,CSR.ODI_OWNER:CSR.ODI_OWNER_RULE},
  'original-story-source-record':{'source-context':CSR.OSR_RULE},
  'component-art-observation':{'component-observation-data':CSR.CCO_RULE,'component-observation-review':'component-observation-review-1'},
  'component-catalog-recipe':{'component-catalog-recipe':CSR.CCR_RULE},
  'component-materialized':{'component-materialized':CSR.CCM_RULE},
  'multiview-component-catalog':{'multiview-component-data':CSR.CCV_RULE,'multiview-component-owner':'owner-multiview-component-1'},
  'approved-multiview-asset-pack':{'approved-multiview-link':CSR.CCL_RULE},
  'character-design-observation':{'design-observation-data':CSR.CDO_RULE,'design-observation-review':'design-observation-review-1'},
  'character-sheet-recipe':{'design-recipe':CSR.CDR_RULE},
  OA.DESIGN:{'ordinary-auxiliary-design':OA.DESIGN_RULE},
  OA.RECIPE:{'ordinary-auxiliary-recipe':OA.RECIPE_RULE,OA.OWNER:OA.OWNER_RULE,OA.REVIEW:OA.REVIEW_RULE},
  OA.PAINT:{'ordinary-auxiliary-paint':OA.PAINT_RULE,OA.ART:OA.ART_RULE},
  NRA.CAP:{'native-render-capability':NRA.CAP_RULE,NRA.REVIEW:NRA.REVIEW_RULE},
  NRA.ACQ:{'native-visible-acquisition':NRA.ACQ_RULE},
  OBR.KIND:{'independent-observation':NRA.FRAME_RULE},
  'native-render-visible-mask':{'observer-delivery':'native-render-visible-delivery-2'},
  'native-render-amodal-job':{'amodal-work-order':'native-render-amodal-job-2','native-amodal-packet-review':'native-amodal-packet-review-1'},
  'native-render-amodal-mask':{'independent-amodal':'native-render-independent-amodal-2'},
  'native-render-empty-plate':{'plate-replay':'native-render-empty-plate-replay-1'},
  'articulation-work-orders':{'articulation-work-orders':CSR.AWO_RULE},
  'articulation-assembly-jobs':{'assembly-jobs':CSR.AAJ_RULE},
  'articulation-pose-evidence':{'pose-evidence':CSR.APE_RULE},
  'articulation-component-calibration':{'calibration-data':CSR.PCL_RULE},
  'articulation-pose-raster-plan':{'pose-raster-plan':CSR.PRP_RULE},
  'articulation-pose-layer':{'pose-layer':CSR.PRR_RULE},
  'articulation-pose-picture':{'pose-picture':CSR.PRR_RULE},
  'articulation-renderer-mask':{'renderer-mask':CSR.PRR_RULE},
  'articulation-observer-job':{'observer-job':CSR.AOJ_RULE},
  'articulation-observer-return':{'observer-return':CSR.AOR_RULE},
  'articulation-amodal-proof':{'amodal-proof':CSR.AAP_RULE},
  'articulation-pose-observation':{'pose-observation':CSR.AOB_RULE},
  'articulation-observer-acquisition':{'acquisition':CSR.AOX_RULE},
  'articulation-pose-visible-mask':{'visible-acquisition':CSR.AOX_MASK_RULE},
  'articulation-observer-response-source':{'response-acquisition':CSR.AOX_RESPONSE_RULE},
  'articulation-pose-mask':{'production':'not-built'},
  'articulation-amodal-review-packet':{CSR.AMI_PACKET_REVIEW:CSR.AMI_PACKET_REVIEW_RULE},
  'articulation-independent-amodal-source':{'amodal-intake-source':CSR.AMI_SOURCE_RULE},
  'articulation-pose-amodal-mask':{'amodal-intake-mask':CSR.AMI_MASK_RULE},
  'c2-design-draft':{'c2-metadata':CSR.C2M_RULE,CSR.C2_DESIGN_OWNER:CSR.C2_DESIGN_OWNER_RULE},
  'c2-design-set':{'c2-metadata':CSR.C2M_RULE},
  'c2-model-sheet':{'c2-metadata':CSR.C2M_RULE},
  'c2-sheet-unsigned':{'c2-metadata':CSR.C2M_RULE,CSR.C2_SHEET_OWNER:CSR.C2_SHEET_OWNER_RULE},
  'c2-sheet-signature':{'c2-sheet-signature':CSR.C2SIG_RULE},
  'c2-unsigned-package':{'c2-package':CSR.C2P_RULE},
  'design-view-materialized':{'view-materialized':CSR.DVM_RULE},
  'candidate-design-adoption':{'design-adoption':CSR.CDA_RULE},
  **{k:{'reader-protocol':'reader-commit-reveal-1'} for k in ('reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison')},
  'approved-chapter-coverage':{'approved-chapter-coverage':'approved-chapter-coverage-1'},
  'chapter-source-integrity':{'source-integrity':'chapter-source-integrity-1'},
  'chapter-source-record':{'source-context':CSR.CSR_RULE},
  'design-job-set':{'design-jobs':CSR.DJ_RULE},
  'design-art-job-set':{'design-art-jobs':CSR.DAJ_RULE,AD.AUTH_GATE:AD.AUTH_RULES},
  'design-art-return-bytes':{'design-return-source':CSR.DRS_RULE},
  'design-art-raw':{'raw-provenance':CSR.DAR_RULE},
  'design-art-candidate-pack':{'design-candidate-pack':CSR.DCP_RULE,'design-measurement-intake':'design-measurement-intake-1'},
  EFP.INTENT:{'light-intent':EFP.RULES},
  EFP.LIGHT:{'light-design':EFP.RULES,'physical-light':'environment-source-physical-light-1'},
  NEG.INTENT:{'effect-style-intent':NEG.RULES},
  NEG.STYLE:{'effect-style':NEG.RULES,'actual-material':'not-built'},
  OSP.INTENT:{'optical-pixel-review-intent':OSP.RULES},
  OSP.REVIEW:{'independent-optical-pixel-review':OSP.RULES},
  'production-optical-source-delivery':{'optical-input':'production-optical-upstream-2','production-optical-delivery-owner':'owner-1'},
  'production-optical-frame-attestation':{'optical-input':'production-optical-upstream-2'},
  'production-optical-backend-intent':{'optical-input':'production-optical-upstream-2'},
  'production-optical-source-frame':{'optical-raw-copy':'production-optical-upstream-2'},
  'production-optical-source-proof':{'independent-optical-production-source':'production-optical-upstream-2','production-optical-source-owner':'owner-1','production-optical-source-reviewer':'review-1'},
  'production-optical-render-execution':{'independent-optical-production-execution':'production-optical-upstream-2','production-optical-execution-owner':'owner-1','production-optical-execution-reviewer':'review-1'},
  'production-optical-independent-review':{'independent-optical-production-review':'production-optical-review-1','production-optical-final-owner':'owner-1','production-optical-final-reviewer':'review-1'},
  'production-optical-qualification':{'optical-qualification':'production-optical-qualification-1'},
  'production-optical-part-intent':{'optical-part-input':'production-optical-parts-2'},
  'production-optical-mask-delivery':{'optical-part-input':'production-optical-parts-2','optical-mask-delivery-owner':'owner-1'},
  'production-optical-observed-mask':{'optical-mask-copy':'production-optical-parts-2'},
  'production-optical-empty-plate-intent':{'optical-empty-plate-input':'optical-auxiliary-1'},
  'production-optical-empty-plate':{'optical-empty-plate-proof':'optical-auxiliary-1'},
  'production-optical-visual-video':{'optical-visual-video':'optical-auxiliary-1'},
  'production-optical-part-observation':{'optical-part-scope':'production-optical-parts-2','optical-rnd':rendered.RULES+'+'+bodies.RULES},
  'production-optical-independent-review-intent':{'optical-review-intent':'production-optical-review-1'},
  'production-optical-mux-admission':{'optical-mux-input':'production-optical-admission-3','production-optical-admission-owner':'owner-1'},
  'production-optical-master-intent':{'optical-master-intent':'production-optical-master-1','production-optical-master-owner':'owner-1'},
  'optical-backend-intent':{'optical-backend-intent':'optical-candidate-2'},
  'optical-render-candidate':{'optical-candidate-execution':'optical-candidate-2','production-visual':'not-built','final-sequence':'not-built'},
  OSP.KIND:{'optical-successor-provider':OSP.RULES,'render-execution':'not-built','production-visual':'not-built'},
  NCR.KIND:{'native-optical-raster':NCR.RULES,'effect-visual':'not-built','rank-consumer':'not-built'},
  NOP.INTENT:{'optical-observation-intent':NOP.RULES},
  NOP.STYLE:{'independent-optical-style':NOP.RULES},
  NOP.RECEIVER:{'independent-optical-receiver':NOP.RULES},
  NOR.KIND:{'native-optical-recipe':NOR.RULES,'effect-visual':'not-built','rank-consumer':'not-built'},
  NEG.KIND:{'effect-geometry':NEG.RULES,'effect-visual':'not-built','rank-consumer':'not-built'},
  NEW.KIND:{'native-effect-work':NEW.RULES,'effect-visual':'not-built','source-material':NEM.RULES},
  ASG.KIND:{'actor-shadow-geometry':ASG.RULES,'physical-light':'not-built','costume-shadow':'not-built'},
  ERC.RASTER:{'environment-rank-raster':ERC.RULES,'production-depth':'not-built'},
  ERC.LEDGER:{'environment-rank-ledger':ERC.RULES,'production-depth':'not-built'},
  ERL.KIND:{'environment-rank-layers':ERL.RULES,'production-visual':'not-built','rank-consumer':'not-built'},
  ERL.RECEIVER:{'shadow-receiver-design':ERL.RULES,'physical-light':'not-built'},
  EFP.KIND:{'environment-frame-plan':EFP.RULES,'production-visual':'not-built'},
  'optical-metric-observation-intent':{'optical-metric-input':'optical-metric-writer-1'},
  'source-shadow-visibility-intent':{'source-shadow-input':'source-shadow-visibility-1'},
  'source-shadow-visibility-proof':{'independent-shadow-visibility':'source-shadow-visibility-1'},
  'optical-calibrated-reference-request':{'calibrated-reference-request':'optical-calibrated-reference-request-1','optical-calibrated-reference-request-owner':'optical-calibrated-reference-request-owner-1','optical-calibrated-reference-request-review':'optical-calibrated-reference-request-review-1'},
  'optical-calibrated-view-request':{'calibrated-view-request':'optical-calibrated-view-request-1','optical-calibrated-view-request-owner':'optical-calibrated-view-request-owner-1','optical-calibrated-view-request-review':'optical-calibrated-view-request-review-1'},
  'optical-calibrated-camera-request':{'calibrated-camera-request':'optical-calibrated-camera-request-1','optical-calibrated-camera-request-owner':'optical-calibrated-camera-request-owner-1','optical-calibrated-camera-request-review':'optical-calibrated-camera-request-review-1'},
  'production-optical-frame-attestation-request':{'frame-attestation-request':'production-optical-frame-attestation-request-1','production-optical-frame-attestation-request-owner':'production-optical-frame-attestation-request-owner-1','production-optical-frame-attestation-request-review':'production-optical-frame-attestation-request-review-1'},
  'optical-metric-observation-request':{'metric-request':'optical-metric-observation-request-1','optical-metric-observation-request-owner':'optical-metric-observation-request-owner-1','optical-metric-observation-request-review':'optical-metric-observation-request-review-1'},
  'optical-physical-light-request':{'physical-light-request':'optical-physical-light-request-1','optical-physical-light-request-owner':'optical-physical-light-request-owner-1','optical-physical-light-request-review':'optical-physical-light-request-review-1'},
  'optical-physical-light-intent':{'physical-light-input':'optical-physical-light-1'},
  'optical-physical-light-proof':{'independent-physical-light':'optical-physical-light-1'},
  'optical-actor-metric-surface-reference':{'calibrated-surface-proof':'optical-calibrated-acquisition-1'},
  'optical-calibrated-pose-view':{'calibrated-source-acquisition':'optical-calibrated-acquisition-1'},
  'optical-calibrated-view-job':{'calibrated-view-job':'optical-calibrated-acquisition-1'},
  'optical-calibrated-view-delivery':{'calibrated-source-input':'optical-calibrated-acquisition-1','calibrated-view-delivery-owner':'owner-1'},
  'optical-calibrated-camera-intent':{'calibrated-source-input':'optical-calibrated-acquisition-1'},
  'optical-calibrated-view-intent':{'calibrated-source-input':'optical-calibrated-acquisition-1'},
  'optical-calibrated-reference-intent':{'calibrated-source-input':'optical-calibrated-acquisition-1'},
  ENV.KIND:{'optical-metric-writer':'optical-metric-writer-1','environment-source':ENV.RULES,'production-visual':'optical-independent-metric-1'},
  ENV.PROP_KIND:{'source-art':'environment-art-return-2','environment-art-owner':'environment-art-owner-1'},
  'background-layout-authoring-request':{'layout-authoring-request':'native-layout-authoring-2','layout-authoring-owner':'layout-authoring-owner-1','layout-source-review':'layout-source-review-1'},
  'background-layout-authoring-result':{'layout-authoring-result':'native-layout-authoring-2'},
  'environment-art-intent-request':{'environment-intent-request':'native-environment-intent-1','environment-intent-owner':'environment-intent-owner-1','environment-intent-review':'environment-intent-review-1'},
  'environment-art-dispatch-intent':{'environment-intent-result':'native-environment-intent-1'},
  'environment-art-work-orders':{'environment-art-jobs':'environment-art-work-orders-4'},
  'environment-art-observation':{'environment-art-observation':'environment-art-return-2'},
  RC.PROVIDER:{'rank-provider':RC.RULES,'ranked-runtime':'not-built'},
  RC.CANDIDATE:{'rank-candidate-pixels':RC.RULES,'ranked-runtime':'not-built','production-visual':'not-built'},
  DRC.KIND:{'rank-ledger':DRC.RULES,'production-depth':'not-built'},
  DRC.RASTER:{'rank-raster':DRC.RULES,'production-depth':'not-built'},
  NOC.KIND:{'optical-metric-writer':'optical-metric-writer-1','native-occlusion':NOC.RULES,'production-depth':'optical-independent-metric-1'},
  NOC.COVER:{'optical-metric-writer':'optical-metric-writer-1','coverage-observation':NOC.RULES,'independent-observer':'optical-independent-metric-1'},
  NOC.DEPTH:{'optical-metric-writer':'optical-metric-writer-1','depth-observation':NOC.RULES,'independent-observer':'optical-independent-metric-1'},
  EV.KIND:{'optical-metric-writer':'optical-metric-writer-1','environment-visual':EV.RULES,'production-visual':'optical-independent-metric-1'},
  EV.RAW_KIND:{'optical-metric-writer':'optical-metric-writer-1','source-art':'optical-independent-metric-1'},
  EV.OBS_KIND:{'optical-metric-writer':'optical-metric-writer-1','independent-depth':'optical-independent-metric-1'},
  'design-art-candidate-set':{'design-candidate':CSR.DAC_RULE},
  BQ.KIND:{'runtime-qualification':BQ.RULES},
  IB.EXE_KIND:{'source-record':IB.RULES},
  IB.KIND:{'backend':IB.RULES,IB.REVIEW:IB.REVIEW_RULE,IB.OWNER:IB.OWNER_RULE},
  'capability-preflight':{'inventory':CAP.RULES},
  'semantic-review-job-set':{'semantic-jobs':SJR.RULES,SJR.ACK:SJR.ACK_RULE,'dispatch':SJR.DISPATCH_RULE},
  **{k:{'source-record':PDR.RULES} for k in PDR.TOOL},
  **{k:{'source-record':PDR.RULES,PDR_EVIDENCE_GATES[k]:PDR_EVIDENCE_GATES[k]+'-1'} for k in PDR.EVIDENCE},
  **{k:{'document':PDR.RULES} for k in PDR.DOC},
  'plan':  {'coverage':coverage.RULES+'+'+LEG.RULES,'frames':timeline.RULES+'+'+LEG.RULES},
  'plan-2':{'plan':NG.PLAN.RULES+'+'+NG.RULES+'+'+NTR.RULES+'+'+CSR.PLAN_RULE+'+'+SN.RULES+'+approved-plan-compilation-2'},
  'historical-current-component-geometry':{'historical-component-geometry':CSR.HCG_RULE},
  'historical-character-asset-observation':{'historical-observation-data':CSR.HCO_RULE},
  'historical-character-readoption-jobs':{'historical-readoption-jobs':CSR.HCR_RULE},
  'historical-character-archive':{'historical-archive':CSR.HCA_RULE},
  'historical-character-asset-candidate':{'historical-candidate':CSR.HCC_RULE},
  'native-character-reuse-proof':{'current-reuse':CSR.NCR_RULE},
  'navigation-proposal':{'proposal':CSR.NAV_RULE,'source-authority':'not-built'},
  AAG.REVIEW:{'geometry-review':AAG.RULES,AAG.OWNER:AAG.OWNER_RULE,AAG.REVIEWER:AAG.SRC_RULE},
  AAG.CONSTRAINT:{'approved-constraints':AAG.RULES},
  'adaptive-constraints':{'author':LAR.RULES,'source-authority':'not-built'},
  'metric-layout':{'layout':NG.RULES,'review':'review-1'},
  'stage':{'stage':NG.RULES},
  'native-raster-plan':{'native-raster-plan':NRP.RULES,'materialization':NRP.MATERIAL_RULE},
  PPA.AUTH:{'author':PPA.RULES,'source-authority':'not-built'},
  PPE.KIND:{'exposure':PPE.RULES,'physical-execution':'not-built'},
  'precipitation-spec':{'spec':PREC.RULES,'source-authority':'not-built'},
  'precipitation-tracks':{'transport':PREC.RULES,'physical-execution':'not-built'},
  PCB.KIND:{'contact-budget':PCB.RULES},
  SAR.KIND:{'ambient-response':SAR.RULES},
  'source-state-effects':{'source-state-effects':SSE.RULES,'physical-execution':NCP.PHYSICAL_RULE},
  'prop-continuity':{'prop-continuity':PCW.RULES,'production':'not-built'},
  PPP.KIND:{'production':PPP.RULES},
  'actor-state-tracks':{'actors':WG.RULES,'actor-art':APERF.RULES},
  'actor-state-plan':{'plan':NG.RULES,'source-proof':WSP.RULES}, 'actor-visibility':{'visibility':VIS.RULES},
  'air-tracks':{'air':WG.RULES,'physical-air':AINV.RULES},
  'air-spec':{'spec':NG.RULES,'material-proof':WSP.RULES},'air-roster':{'roster':NG.RULES,'material-proof':WSP.RULES},
  'world-compile':{'compile':NG.RULES,'source-proof':WSP.RULES},
  NCP.KIND:{'native-continuity-proof':NCP.RULES},
  CR.SOURCE_REQUIREMENTS:{'source-obligations':CR.SOURCE_RULES},
  'approved-source-continuity':{'approved-source-continuity':'approved-continuity-symbolic-1'},
  'approved-continuity-authoring':{'approved-continuity-authoring':'approved-continuity-symbolic-1','source-authority':'continuity-authority-2'},
  'approved-continuity-compile':{'approved-continuity-compile':'approved-continuity-compile-3'},
  'prop-render-work':{'prop-render-work':'prop-render-work-1'},
  'prop-layer-scope':{'prop-layer-scope':'prop-layer-scope-1'},
  'approved-native-state-join':{'native-state-join':'approved-native-state-join-2'},
  'prop-layer-rgba':{'prop-raster-source':'ordinary-prop-raster-1'},
  'ordinary-prop-ledger':{'prop-layer-ledger':'ordinary-prop-ledger-2'},
  'ordinary-prop-scene':{'prop-scene':'ordinary-prop-proof-4'},
  'ordinary-prop-backend':{'prop-backend':'ordinary-prop-runtime-1','prop-isolation-review':'prop-isolation-review-1','prop-render-owner':'prop-render-owner-1'},
  'ordinary-prop-render-candidate':{'prop-candidate':'ordinary-prop-runtime-1'},
  'ordinary-prop-scene-visible-mask':{'observer-delivery':'ordinary-prop-scene-media-1'},
  'ordinary-prop-scene-amodal-job':{'amodal-job':'ordinary-prop-scene-media-1','native-amodal-packet-review':'native-amodal-packet-review-1'},
  'ordinary-prop-scene-amodal-mask':{'independent-amodal':'ordinary-prop-scene-media-1'},
  'ordinary-prop-scene-empty-plate':{'plate-replay':'ordinary-prop-scene-media-1'},
  'ordinary-prop-actor-frame-semantics':{'actor-frame-semantics':'ordinary-prop-actor-semantics-7'},
  'ordinary-prop-actor-sequence-semantics':{'actor-sequence-semantics':'ordinary-prop-actor-semantics-7'},
  'actor-perception-envelope':{'perception-envelope':'actor-perception-envelope-2'},
  'adaptive-geometry-claims-generated':{'generated-metric-claims':'adaptive-geometry-claims-generated-1'},
  'metric-source-work-order':{'metric-source':'registered-metric-source-requirements-1'},
  'metric-source-candidate':{'metric-source':'registered-metric-source-requirements-1'},
  'historical-environment-source-proof':{'historical-environment':'historical-environment-source-2','historical-env-prior-owner':'historical-environment-metadata-scope-1','historical-env-prior-reviewer':'historical-environment-metadata-scope-1'},
  'historical-environment-candidate':{'historical-environment':'historical-environment-source-2','historical-env-current-owner':'historical-environment-metadata-scope-1','historical-env-current-reviewer':'historical-environment-metadata-scope-1'},
  'historical-environment-readoption':{'historical-environment':'historical-environment-source-2'},
  'world-geometry-role-candidate':{'geometry-role':'world-geometry-role-candidate-1'},
  'finite-world-occlusion-candidate':{'finite-occlusion':'finite-world-occlusion-candidate-3'},
  'ordinary-prop-scene-frame-acquisition':{'scene-acquisition':'ordinary-prop-scene-bridge-3'},
  'ordinary-prop-scene-frame-proof':{'scene-frame':'ordinary-prop-scene-bridge-3'},
  'department-work-roster':{'department-roster':'department-work-roster-record-4'},
  'ordinary-prop-playback-jobs':{'playback-jobs':'ordinary-prop-playback-2','ordinary-prop-audiovisual-review':'ordinary-prop-audiovisual-review-2'},
  'ordinary-prop-playback-review':{'playback-review':'ordinary-prop-playback-2'},
  'ordinary-prop-owner-review-work-order':{'owner-review-preparation':'ordinary-prop-playback-2'},
  'grounded-turn-proof':{'grounded-turn':'grounded-turn-record-1'},
  'environment-light-authoring-request':{'light-authoring-request':'environment-light-authoring-request-1','environment-light-authoring-owner':'environment-light-authoring-owner-1','environment-light-authoring-review':'environment-light-authoring-review-1'},
  'source-reaction-scope':{'reaction-scope':'source-reaction-scope-4'},
  'background-layout-seed':{'background-layout-seed':'background-layout-seed-1'},
  'head-action-proof':{'head-action':'source-head-action-record-1'},
  'hand-wave-proof':{'hand-wave':'source-hand-wave-record-1'},
  'standing-bow-proof':{'standing-bow':'source-standing-bow-record-1'},
  'hand-point-proof':{'hand-point':'source-hand-point-record-1'},
  'typed-scene-prop-geometry-review':{'intrinsic-source-data':'typed-scene-prop-geometry-review-1','scene-prop-geometry-owner':'scene-prop-geometry-owner-1','scene-prop-geometry-reviewer':'scene-prop-geometry-reviewer-1'},
  'approved-typed-scene-prop-intrinsic-binding':{'intrinsic-source-binding':'approved-typed-scene-prop-intrinsic-binding-1'},
  'typed-scene-asset-source-authority':{'source-context':'typed-scene-asset-source-authority-1'},
  'typed-scene-design-work-orders':{'source-design-work':'typed-scene-design-work-orders-1'},
  'typed-story-scene-asset-binding':{'typed-story-scene-asset-binding':'typed-story-scene-asset-binding-record-1'},
  'typed-story-native-candidate':{'typed-story-native-candidate':'typed-story-native-candidate-4'},
  'typed-story-scene-jobs':{'typed-story-scene-jobs':'typed-story-scene-jobs-record-2'},
  'typed-story-scene-join':{'typed-story-scene-join':'typed-story-scene-join-record-3','typed-scene-editorial-review':'typed-story-scene-join-record-3'},
  'renderer-profile-recommendation':{'renderer-advice':'renderer-profile-recommendation-1'},
  'finite-fracture-candidate':{'finite-fracture':'finite-fracture-candidate-1'},
  'terminal-route-proposal':{'terminal-proposal':'terminal-route-proposal-replay-1'},
  'terminal-route-proof':{'terminal-proof':'terminal-route-native-replay-1'},
  'typed-story-scene-assembly':{'typed-story-scenes':'typed-story-scene-assembly-record-2'},
  'ordinary-prop-master-intent':{'prop-master-intent':'ordinary-prop-master-1','ordinary-prop-master-owner':'ordinary-prop-master-owner-1'},
  'ordinary-prop-mixed-master':{'prop-master-candidate':'ordinary-prop-master-1'},
  'ordinary-prop-master-decoded':{'prop-master-decoded':'ordinary-prop-master-1'},
  'ordinary-prop-visual-story-jobs':{'visual-story-jobs':'ordinary-prop-visual-story-review-1','ordinary-prop-whole-visual-review':'ordinary-prop-whole-visual-review-1'},
  'ordinary-prop-visual-story-review':{'visual-story-review':'ordinary-prop-visual-story-review-1'},
  'ordinary-prop-rendered':{'scene-rendered':'ordinary-prop-scene-bridge-3'},
  'ordinary-prop-visual-video':{'delivered':'ordinary-prop-visual-video-1'},
  'source-performance-requirements':{'source-performance':'source-performance-requirements-1'},
  'source-performance-treatment':{'source-treatment':'source-performance-treatment-1'},
  'native-obligation-intent':{'native-obligations':'native-obligation-intent-1'},
  'native-prop-contact-force-proof':{'contact-force':'native-prop-contact-force-proof-1'},
  'ordinary-prop-amodal-capability':{'prop-amodal':'ordinary-prop-amodal-3','ordinary-prop-amodal-capability-review':'ordinary-prop-amodal-capability-review-1'},
  'ordinary-prop-amodal-job':{'prop-amodal':'ordinary-prop-amodal-3'},
  'ordinary-prop-amodal-acquisition':{'prop-amodal':'ordinary-prop-amodal-3','ordinary-prop-amodal-review':'ordinary-prop-amodal-review-1'},
  'ordinary-prop-amodal-proof':{'prop-amodal':'ordinary-prop-amodal-3'},
  'ordinary-prop-amodal-complete':{'prop-amodal':'ordinary-prop-amodal-3'},
  'ordinary-prop-render-readback':{'prop-independent-readback':'ordinary-prop-proof-4'},
  'prop-raster-request-set':{'prop-raster-requests':'prop-raster-requests-2'},
  'aperture-kinematic-review':{'aperture-kinematic':'native-aperture-1','aperture-kinematic-owner':'aperture-kinematic-owner-1','aperture-kinematic-reviewer':'aperture-kinematic-reviewer-1'},
  'aperture-source-authority':{'aperture-source-authority':'native-aperture-1'},
  'native-aperture-state':{'native-aperture-state':'native-aperture-1'},
  'aperture-joint-bridge-candidate':{'aperture-joint-bridge':'aperture-joint-bridge-candidate-1'},
  'aperture-ready-arm-candidate':{'aperture-ready-arm':'aperture-ready-arm-candidate-1'},
  'aperture-stance-candidate':{'aperture-stance':'aperture-stance-candidate-1'},
  'coupled-aperture-candidate':{'coupled-aperture':'coupled-aperture-1'},
  'aperture-motion-candidate':{'aperture-motion-candidate':'aperture-motion-candidate-1'},
  'aperture-work':{'aperture-work':'aperture-work-1'},
  'precipitation-retention-model':{'precipitation-retention-model':'precipitation-retention-model-1'},
  'qualified-precipitation-work':{'qualified-precipitation-work':'qualified-precipitation-work-1'},
  'precipitation-model-request':{'precipitation-model-request':'precipitation-model-qualification-1'},
  'precipitation-model-qualification':{'precipitation-model-qualification':'precipitation-model-qualification-1'},
  'air-model-calibration-request':{'air-model-request':'air-model-qualification-1'},
  'air-model-calibration':{'air-model-qualification':'air-model-qualification-1'},
  CR.LEDGER:{'source-continuity':CR.RULES,'native-proof':'not-built'},
  CR.AUTHOR:{'continuity-authoring':CR.RULES,'source-authority':'continuity-authority-1'},
  CR.COMPILE:{'continuity-compile':CR.RULES,'native-visual-proof':'not-built'},
  'world-directives':{'source-proof':WSP.RULES+'+'+CR.ADOPT_RULE+'+approved-continuity-compile-3+approved-world-directives-1'},
  'world-source-evidence':{'source-evidence':WSP.RULES},
  'wind-source':{'wind-source':WW.RULES},
  'wind-contract':{'wind-contract':WW.RULES},
  'wind-pin':{'wind-pin':WW.RULES},
  'wind-field':{'wind':NG.RULES,'physical-wind':WPH.RULES,'source-proof':WSP.RULES},
  'asset-catalog':{'catalog':PG.RULES},
  'asset-pack':{'pack':PG.RULES,'visual-art':PAV.RULES},
  'cel-job-set':{'cel-jobs':CEL.RULES,'dispatch':'not-built'},
  'cel-return-set':{'cel-returns':CEL.RULES,'visual-art':CVR.RULES},
  'cel-candidate':{'visual-art':CVR.RULES},
  'production-cel-job-set':{'cel-jobs':PCR.RULES},
  'native-cel-observer-capability':{'cel-observer-capability':'native-cel-observer-capability-1','cel-observer-capability-review':'cel-observer-capability-review-3'},
  'native-cel-picture-observation':{'cel-picture-observation':'native-cel-picture-observation-1'},
  'native-cel-sequence-observation':{'cel-sequence-observation':'native-cel-sequence-observation-2'},
  'production-art-raw':{'raw-delivery':PCR.RULES,'live-delivery':PLG.RULES},
  'production-cel-delivery':{'delivery':PCR.RULES,'live-delivery':PLG.RULES},
  'production-cel':{'visual-art':PCR.RULES},
  'production-cel-return-set':{'visual-art':PCR.RULES},
  'art-execution-authorization':{'live-authority':AEX.LIVE_RULE},
  'provider-executor-attestation':{'executor-isolation':'executor-isolation-1'},
  'provider-process-start-attestation':{'executor-started':'executor-started-1'},
  'provider-terminal-delivery-evidence':{'executor-delivery-content':'executor-delivery-content-1','live-provider-content':PLG.RULES},
  'provider-terminal-attestation':{'executor-terminal':'executor-terminal-1','live-executor-attestation':PLG.RULES},
  'provider-charge-attestation':{'provider-art-charge':'provider-art-charge-1','live-provider-charge':PLG.RULES},
  'provider-charge-source':{'provider-charge-source':'provider-charge-source-1'},
  'provider-settlement-attestation':{'executor-settlement':'executor-settlement-1'},
  'provider-request':{'source-record':PSR.RULES},
  'provider-billing-record':{'source-record':PSR.RULES},
  'background-layout':{'layout':BGC.RULES,'source-proof':WSP.RULES},
  'background-plate-catalog':{'catalog':BGC.RULES,'visual-art':'environment-native-plate-catalog-1'},
  'background-requests':{'background-plan':BG.RULES,'visual':'native-background-coverage-2'},
  'background-observation':{'background-observation':BGO.RULES,'production-visual':'native-background-coverage-2'},
  'background-projection-preflight':{'background-projection-preflight':BPP.RULES,'actual-raster':'not-built'},
  'camera-intent':{'intent':CAMI.RULES},
  'shot-plan':{'shots':SHOTS.RULES},
  'native-guide-numerical-record':{'native-guides':NGUIDE.RULES},
  'native-guides':{'native-guides':NGUIDE.RULES,'renderer':PRV.RULES},
  'native-preview-plan':{'preview-plan':BP.RULES,'preview-render':'preview-owner-1','visual':PRV.RULES},
  'native-preview-frame':{'identity':PRV.RULES},
  'native-preview-proof':{'proof':PRV.RULES},
  'xsheet':{'xsheet':XS.RULES},
  'renderrequest':{'request':RQ.RULES,'render':'owner-render-1'},
  'renderresult':{'backend':RB.RULES},
  'bloodshot-raster':{'bloodshot-raster':BS.RASTER_RULES,'raster-source-evidence':'native-raster-source-1'},
  'bloodshot-render-candidate':{'bloodshot-render-worker':RW.RULES,'isolated-execution':BSC.RULES,'render-proof':RPO.RULES,'render-raster-provenance':RPV.RULES},
  'final-mux-intent':{'master-intent':MUX.RULES,'master-mux':'owner-master-1'},
  'bloodshotlayers':{'bloodshot-pixels':BS.RULES,'raster-provenance':RPV.RULES,'bloodshot-art':'owner-art-1'},
  'sound-worker-pcm':{'sound-worker-pcm':SW.PCM_RULES},
  'sound-worker-report':{'sound-worker-report':SW.RULES,'listening':SM.LISTEN_RULES},
  'sound-master':{'sound-master':SM.RULES},
  'bake':  {'source':'src-1','joints':'jnt-1','movement':movement.RULES,'camera':'cam-4','blocking':blocking.RULES,'contact':'int-1','timeline':timeline.RULES,'continuity':continuity.RULES,
            'actors':world_actors.RULES,             # everybody in the scene has a state, a reason and an answer to what happens, on screen or off (gates/world_actors.py)
            'composition':composition.RULES},        # a shot made from a source panel is framed as the panel is (size, facing, place), measured against the panel's record (gates/composition.py)
  'sheet': {'sheet':LEG.RULES,'migration':'not-built'},
  'design':{'sheetdata':rigcontract.SHEET_RULES,   # model sheet data: complete and well formed (gates/rigcontract.py)
            'design':'owner-design-1'},           # and it is the design: only the owner's signature says so
  'rig':   {'rig':rigcontract.RULES},             # a rig contract set: every contract is, number for number, a model sheet on record as its input
  'world': {'world':'world-2'},                   # a world file passes the world gate (scale, collision, support, cause, continuity, light, camera)
  'character-sheet':{'character-sheet':_SH.VERSION},   # a whole character sheet; the owner's signature is in the sheet itself and this gate checks it (character/sheet.py)
  'skeleton':{'skeleton':_SK.VERSION+'+'+bodies.RULES},   # built from the sheet on record
  'articulation':{'articulation':_AR.VERSION},    # every pose and view put together and approved: before this passes the character is not animated (character/articulation.py readiness)
  'motion':{'temporal':temporal.RULES,'support':support.RULES,'swept-body':'swept-body-collision-3','swept-world-support':'swept-world-support-5','swept-world-solids':'swept-world-solids-5','grasp':grasp.RULES,'export':timeline.RULES,'bound':bodies.RULES},      # motion-3
  'camera':{'camera':MCAM.RULES},
  'picture-plan':{'layerplan':LP.RULES},            # exact registered motion/camera/exposure/skeletons
  'sound-plan':{'soundplan':SP.RULES},              # exact current motion/shots/wind adapter/skeletons
  'cel':{'cel':LEG.RULES,'migration':'not-built'},                      # one drawn layer. The picture it ends up in is judged; the layer by itself has no gate here yet: blocks
  'drawings':{'assembly':_AS.VERSION+'+'+bodies.RULES},   # drawn actors, part by part, on the skeleton (character/assembly.py judge)
  'art-records':{'actors':art_on_record.RULES},   # what an observer saw in drawings made on the older movement: can fail them, can never pass or cover them (finish/art_on_record.py)
  'video':{'delivered':timeline.RULES+'+'+VV.RULES},           # a delivered video: every frame, in time, at the project's rate
  'coverage':{'coverage-file':'cov-1'},           # the parts of what is owed that no other file holds, and the signed excuses
  'audio-intent':{'audio-intent':voice.RULES},    # spoken or wordless, said by the project and never guessed from missing files (gates/voice.py)
  'narration-source-audio':{'source-audio':NTR.RULES},
  'narration-plan-timing':{'timing':NTR.RULES,'timing-witness':'not-built'},
  NRW.KIND:{'reviewed-timing':NRW.RULES},
  'narration':{'narration':voice.RULES,NRW.GATE:NRW.RULES},          # the voice, its words and their times, against the shots
  'conversion':{'conversion':conversion.RULES},   # the receipt of older left-handed geometry turned into the right-handed world, once (gates/conversion.py)
  'preview':{'review':'review-1'},                # a grey preview is for looking at: only a reviewer's recorded look could clear it, and it is never the film
  'plate': {'plate':LEG.RULES,'migration':'environment-art-return-2','environment-art-owner':'environment-art-owner-1'},                 # no background check exists yet: blocks until one is built (M3)
  'sound': {'sound':LEG.RULES,'migration':'not-built'},                 # no sound check exists yet: blocks until one is built (M4)
  'rendered':  {'rendered':rendered.RULES+'+'+bodies.RULES+'+'+OBR.RULES},       # the finished pictures, part by part (F4)
  'soundtrack':{'soundtrack':soundtrack.RULES},   # the planned cues against the decoded sound (F4)
  'film':  {'timeline':timeline.RULES,'final-decoded':FIN.RULES,
            'sequence':SEM.RULES,                 # exact semantic scope of actual decoded source; independent review mandatory
            'shot':SEM.RULES,
            'playback':'owner-playback-2'},                # the owner watches the whole film at speed; only a person can record this
 })
PY=sys.executable
def agg(E):
    """the verdict of a gate. No evidence is never a pass; NOT APPLICABLE lines count for nothing, and a gate with nothing else is NOT APPLICABLE as a whole"""
    V={e['verdict'] for e in E}; return 'FAIL' if 'FAIL' in V else 'NEEDS REVIEW' if not E or 'NEEDS REVIEW' in V else 'PASS' if 'PASS' in V else 'NOT APPLICABLE'
def rec(rule,verdict,obs,exp='',shot='all',frames=None): return dict(rule=rule,verdict=verdict,shot=shot,frames=frames,expected=exp,observed=obs)
def tool(rule,cmd,cwd,ok=None,keep=('FAIL','stretch','EXCEPTION')):
    p=subprocess.run([PY,*map(str,cmd)],cwd=cwd,capture_output=True,text=True); o=p.stdout+p.stderr; good=(p.returncode==0) if ok is None else (ok in o)
    return [rec(rule,'PASS' if good else 'FAIL',l.strip()[:200]) for l in o.splitlines() if any(k in l for k in keep)] or [rec(rule,'PASS' if good else 'FAIL',o.strip().splitlines()[-1][:200] if o.strip() else 'no output')]
