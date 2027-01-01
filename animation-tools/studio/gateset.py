"""GATE ROUTING. The one place where a gate the policy requires is wired to the check that answers it.
A tool does not decide which gates it gets: the policy (studio/policy.py POLICY) says what a kind of file must pass, and this table says what
runs for each. A required gate with no route here is answered by a person or by a stage that is not built yet, and blocks until then.
The tool named on each verdict is derived here from the checker's own code (gate@hash of its files), never from a string a caller passes.
A check that crashes, or stops the process, is a FAIL on record. A check that returns nothing is NEEDS REVIEW.
All of a gate's evidence is kept on the verdict, the passing lines too, so what was covered can be read back."""
import sys,json,hashlib,importlib.util; from pathlib import Path
# Single live authority object for historical CLI and package imports.
if __name__ in ('gateset','studio.gateset'):
    _authority_module=sys.modules[__name__]
    for _authority_alias in ('gateset','studio.gateset'):
        if _authority_alias in sys.modules and sys.modules[_authority_alias] is not _authority_module:
            raise RuntimeError('duplicate studio authority module: '+_authority_alias)
        sys.modules[_authority_alias]=_authority_module
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'world')]
import policy as CK, timeline, continuity, blocking, movement, interaction_check, rigcontract, world_actors, composition, soundtrack, bodies, signer, art_on_record, conversion, voice
from findings import shaped
from manifest import sha
rec=CK.rec
SEEN={}                                                         # machine verdicts observed in this process
SEEN_ROWS={}                                                    # exact full canonical evidence, never loaded from a manifest
SEEN_TOOLS={}

def reset_witness(m):
    path=str(Path(m.path).resolve())
    for store in (SEEN,SEEN_ROWS,SEEN_TOOLS):
        for k in list(store):
            if k[0]==path:store.pop(k,None)

def _key(m,i,version,fp,gate,rv): return (str(Path(m.path).resolve()),i,version,fp,gate,rv)
def _canon(rows): return json.dumps(rows,sort_keys=True,separators=(',',':'),allow_nan=False)
def witness_rows(m,i,version,fp,gate,rv):
    """Exact rows from this process, only if current record matches byte for byte in canonical JSON. No record-only witness."""
    k=_key(m,i,version,fp,gate,rv); body=SEEN_ROWS.get(k)
    if body is None:return None
    from manifest import Manifest
    try: current=Manifest(m.path,project=m.project,trust=m.trust)
    except Exception:return None
    a=current.d['artifacts'].get(i)
    if not a or a['version']!=version or a['fp']!=fp or body is None:return None
    v=current.verdict(i,gate,rv);route=routed(a['kind'],gate)
    if not v or not route or v['verdict']!=SEEN.get(k) or v.get('tool')!=SEEN_TOOLS.get(k) or v.get('tool')!=f'{gate}@{ident(route[1])}' or _canon(v['evidence'])!=body:return None
    return json.loads(body)
def witness(m):
    """Verdict only when the exact fresh rows are still the ones on record."""
    return lambda i,version,fp,gate,rv: SEEN.get(_key(m,i,version,fp,gate,rv)) if witness_rows(m,i,version,fp,gate,rv) is not None else None
class Ctx:
    """what a check may look at: the file being judged, the project it belongs to, and a way to make the file again"""
    def __init__(s,root,project,file,rerun=None,m=None,id=None): s.root=Path(root); s.project=project; s.file=Path(file); s.rerun=rerun; s.m=m; s.id=id; s._c={}
    def parents(s,kind):
        """the files of this kind that the file being judged was made from, as the record has them: [(artifact id, path)]"""
        if s.m is None or s.id is None: return []
        A=s.m.d['artifacts']; return [(p['id'],s.m.file(p['id'])) for p in A[s.id]['parents'] if p['id'] in A and A[p['id']]['kind']==kind]
    def found(s,i,gate):
        """the verdict THIS process found for the version of i now on record, or None"""
        a=s.m.d['artifacts'].get(i); rv=(CK.POLICY['gates'].get(a['kind']) or {}).get(gate) if a else None; return witness(s.m)(i,a['version'],a['fp'],gate,rv) if a else None
    def bake(s):
        if 'b' not in s._c: s._c['b']=json.loads(s.file.read_text())
        return s._c['b']
    def plan(s):
        if 'p' not in s._c:
            p=s.root/s.project['plan']; sp=importlib.util.spec_from_file_location('plan_'+hashlib.sha1(str(p).encode()).hexdigest()[:8],p); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); s._c['p']=m
        return s._c['p']
def g_coverage(c):
    """the coverage file can be read and says only what it may say. Whether it is true is obligations.py's to judge, every time"""
    import obligations as OB
    d=json.loads(c.file.read_text()); odd=sorted(set(d)-set(OB.EXTRA)) if isinstance(d,dict) else ['it is not an object']; ok=not odd
    return [dict(rec('COV-FILE','PASS' if ok else 'FAIL','only parts it may hold' if ok else f"it holds what it may not: {', '.join(odd)[:160]}",'assets, layers, exposures, sound, export and waivers, and nothing else'),entity=c.id,unit='item',units=[c.id] if ok else [],missing=[] if ok else [c.id],evidence=dict(kind='measured',source='the file itself'))]
CHAR=['gates/bodies.py','studio/observe.py','studio/observer.py','character/common.py','character/skeleton.py']
ORIG=['assets/c2_metadata.py','assets/c2_package.py','assets/design_paths.py','assets/original_provenance.py','assets/original_authoring.py','series/original_source_record.py','assets/design_adoption.py','assets/design_returns.py','assets/design_view_materialization.py']
def ident(files): h=hashlib.sha256(); [h.update((R/f).read_bytes()) for f in files]; return h.hexdigest()[:12]
def g_source(c):
    import tempfile
    if not c.rerun: return [rec('SRC-01','NEEDS REVIEW','no way to make this file again was given, so it cannot be shown to be what its inputs produce')]
    with tempfile.TemporaryDirectory() as t: p=c.rerun(t); same=p.exists() and sha(p)==sha(c.file)
    return [rec('SRC-01','PASS' if same else 'FAIL','made again from its inputs, the file comes out byte for byte the same' if same else 'made again from its inputs, the file comes out different (or not at all)','the file on record is exactly what its inputs produce')]
def g_camera(c):
    import camera_gate as CG; P=c.plan(); K=CG.Baked(c.bake(),P.SHOTS); X,_=CG.run(P.SHOTS,K,getattr(P,'ANCHORS',{}).get('axis')); V=dict(FAIL='FAIL',EXCEPTION='NEEDS REVIEW',REVIEW='NEEDS REVIEW')
    return [rec('CAM-'+rule,V[sev],('the plan asks for an exception; a person decides it against the baked frames: ' if sev=='EXCEPTION' else '')+msg[:230],'the measured camera matches the plan' if sev!='REVIEW' else 'the plan names the anchor of its line of action',shot=i,frames=list(K.G[i])) for i,sev,rule,msg in X if sev in V] or [rec('CAM','PASS',f'no camera fault in {len(P.SHOTS)} shots')]
def g_blocking(c):
    F=c.bake()['frames']; E=blocking.paths(c.bake(),c.plan().SHOTS,c.bake().get('fps',24))
    for s in c.plan().SHOTS: held=[b for (a,h),(b,j) in zip(s.get('meet',[])[::2],s.get('meet',[])[1::2])]+s.get('falling',[]); E+=blocking.check(F,s,held=held)[0]
    return E
def g_world(c):
    import qa; b,_=qa.check(json.loads(c.file.read_text()))
    return [rec('WORLD-'+x['check'].replace(' ','-'),'FAIL',f"{x['time']} s, {x['thing']}: {x['defect']}"[:220],x['fix']) for x in b] or [rec('WORLD','PASS','the world holds together: no fault in scale, collision, support, cause, continuity, light or camera')]
def g_movement(c):
    """the contract is read only from the rig contract file on record as an input of this bake. A contract written into the plan,
    or lying beside it, is not one: nothing says which model sheet it was made from."""
    rigs=c.parents('rig'); P=c.plan(); rig=None; note=''
    if len(rigs)==1:
        try: rig=json.loads(rigs[0][1].read_text())
        except Exception: rig={}
    elif len(rigs)>1: note='more than one rig contract file is an input of this bake, so it is not known which one applies'
    elif getattr(P,'RIG',None) is not None: note='the plan carries a contract of its own. That does not count: a contract is a file made from a model sheet (gates/rigcontract.py extract), on record, and given to the bake as an input'
    return movement.check(c.bake(),P.SHOTS,rig=rig,rig_note=note)
def g_sheetdata(c):
    try: s=json.loads(c.file.read_text())
    except Exception as x: return [rec('SHEET-01','FAIL',f'the file cannot be read as model sheet data ({type(x).__name__})','model sheet data that can be read')]
    P=rigcontract.sheet_problems(s); a=c.m.d['artifacts'].get(c.id,{}) if c.m is not None else {}
    if not P and bool(s.get('fixture'))!=bool(a.get('draft')): P=['it is marked a fixture but is not on record as a draft' if s.get('fixture') else 'it is on record as a draft but is not marked a fixture']
    if P: return [rec('SHEET-01','FAIL',q[:220],'complete, well-formed model sheet data') for q in P]
    return [rec('SHEET-01','PASS',f"model sheet {s['id']} version {s['version']} for {s['character']}: all {len(rigcontract.SKELETONS[s['skeleton']])} bones of the {s['skeleton']} schema, in {s['unit']}"+('. A FIXTURE: for grey development and tests, a draft that can never be released' if s.get('fixture') else '. Whether it is the design is the owner\'s signature, not this line'),'complete, well-formed model sheet data')]
def g_rig(c):
    try: rig=json.loads(c.file.read_text())
    except Exception as x: return [rec('RIG-01','FAIL',f'the file cannot be read as a rig contract set ({type(x).__name__})','a rig contract set that can be read')]
    P,ok=rigcontract.bind(rig,c.parents('design')); W='every contract is, number for number, a model sheet on record as an input of this file'
    return [rec('RIG-01','FAIL',q[:240],W) for q in P] or [rec('RIG-01','PASS','; '.join(ok)[:400],W)]
import xsheet as XS, layerplan as LP, soundplan as SP, request as RQ, backends as RB, bloodshot_layers as BS, native_gates as NG
from assets import pack_gate as PG, pack_visual_review as PAV
from motion import layout_approved as AAG,layout_input_claims as IC
from motion import layout_requirements_record as MR
from world import geometry_roles as WGR
from assets import environment_reuse_catalog as HERC
from render import ordinary_prop_visual_story_review as OVS
from film import ordinary_prop_master as OPM,ordinary_prop_playback as OPAV
from world import environment_layout_seed as ESEED,source_reaction_scope as REACT,supplied_background_adoption as SBGA,supplied_background_projection as SBGP,supplied_background_frame_proof as SBFP
from motion import head_action_record as HEAD,hand_wave_record as WAVE,standing_bow_record as BOW,hand_point_record as POINT,passive_support_record as PASSIVE
from finish import source_scene_sound_record as TSSW
from narration import scene_narration_record as SNR
from narration import scene_narration_pre_native as SNP
from narration import scene_narration_review as SNRG
from narration import scene_local_timing as SNL
from plan import story_scene_record as TSA,story_scene_jobs_record as TSJ,story_scene_join_record as TSC,story_scene_native_candidate as TSN,story_scene_asset_binding as TSAB
from series import scene_asset_source as TSAS
from world import scene_prop_intrinsic as TSPI
from assets import scene_actor_intrinsic as TSAI, scene_performance_work as TSPA, performance_reference_assets as PRA
from plan import scene_intrinsic_binding as TSIB, scene_metric_work as TSLM
from finish import scene_runtime_sound as TSRS
from assets import scene_actor_drawing_work as TSAW
from motion import scene_local_metric as TSLR,scene_runtime as TSRT,scene_runtime_motion as TSRM
from world import scene_environment_input as TSLE,scene_environment_views as TSVE
from motion import scene_runtime_camera as TSCW
from world import finite_fracture as FFR
from studio import renderer_profile_advice as RPA
from gates import swept_body as SWB,swept_world_support as SWW,swept_world_solids as SWO
from world import swept_body_authority as SBA,swept_clearance_authority as SCA
from motion import terminal_route as TR,grounded_turn_record as GTR,grounded_turn_force_authority as GTRF,seat_cycle_force_work as SFW,elevated_step_force_work as EFW
from world import native_continuity_proof as NCP
from finish import sound_delivery_credit as SDC
from world import source_ambient_response as SAR, precipitation_contact as PCB
from world import precipitation_coordinator as PPA, precipitation_exposure as PPE, precipitation_record as PREC, state_gate as WG, background_gate as BG, background_contracts as BGC, wind_physical as WPH, wind_worker as WW, source_proof as WSP, air_invariants as AINV, visibility_worker as VIS, actor_performance as APERF, prop_continuity as PCW, prop_production as PPP, source_state_effects as SSE, continuity_record as CR
from finish import sound_worker as SW, sound_master as SM, sound_editorial as SED, sound_assets as SAS, local_sfx_mix as LSM, local_sfx_package as LSP, reviewed_sound as RSB
from finish import acoustic_review as ACR
import motion_camera as MCAM
from narration import timing_record as NTR,source_review as NRW
from film import semantic_jobs_record as SJR
from studio import capability_record as CAP,source_routes as CSR,source_normalization as SN,reader_work_orders as RWO
from plan import chapter_scene_record as CHSC,chapter_native_record as CHNR
from world import chapter_scene_world_record as CWR
from series import chapter_coverage_record as CHC
from finish import cel_on_record as CEL, shot_plan as SHOTS, native_guides as NGUIDE, cel_visual_review as CVR, background_observation as BGO, background_projection_preflight as BPP, production_cels as PCR, art_execution as AEX
from series import research_record as SERSEARCH,research_continuity as SERHIST
from motion import narrator_disposition as ND,native_turn_record as NTURN,elevated_step_record as ESTEP,native_turn_authority as NTSA,grounded_jump_record as GJUMP,grounded_jump_authority as GJA,grounded_jump_force as GJF,grounded_jump_force_diagnostics as GD,seat_cycle_record as SCYCLE
from finish import sound_procurement as SPQ
from finish import performance_record as PERFREC,speech_performance as SPE,mouth_calibration as MCL,speech_mouth_work as SMW,mouth_frame_proof as MFP,mouth_coverage as MCV,mouth_source_requirements as MSR,face_hand_proof as FHP,face_hand_coverage as FHC,optical_face_hand as OFH,optical_mouth as OMC
from motion import blender_preview_worker as BP, preview_proof as PRV, camera_intent_worker as CAMI, layout_author_record as LAR
from studio import legacy_on_record as LEG,provider_source_record as PSR,provider_doc_record as PDR
from finish import native_effect_work as NEW
from finish import native_effect_material as NEM, native_effect_geometry as NEG
from render import native_optical_recipe as NOR, native_optical_proof as NOP, native_optical_consumer as NCR, optical_successor as OSP
from render import environment_light_calibration as ELC,native_light_authoring as NLA_LIGHT
from render import raster_source_evidence as NRS, worker as RW, proof_on_record as RPO, raster_provenance as RPV, native_raster_plan as NRP, isolated_backend as IB, candidate_coordinator as BSC, environment_recipe as ENV, environment_visual as EV, native_occlusion_record as NOC, depth_rank_consumer as DRC, ranked_candidate as RC, environment_frame_plan as EFP, environment_rank_layers as ERL, environment_rank_consumer as ERC, actor_shadow as ASG
from render import backend_qualification as BQ
sys.path.insert(0,str(R/'film')); import final_on_record as FIN, mux_worker as MUX, semantic_on_record as SEM; sys.path.remove(str(R/'film'))
NATIVE=['studio/native_gates.py','motion/native_turn_record.py','motion/native_turn_worker.py','motion/native_loaded_turn.py','motion/loaded_turn_author.py','plan/loaded_turn_source.py','world/body_parcels.py','world/rigid_angular.py','plan/chapter_intent.py','series/source_text.py','gates/rendered.py','motion/narrator_disposition.py','finish/speech_performance.py','narration/source_review.py']
LEGCODE=['studio/legacy_on_record.py','plan/coverage.py','gates/timeline.py','world/state_gate.py']
WINDCODE=['world/air_model_qualification.py','world/approved_wind.py','world/approved_world_compile.py','world/source_proof.py','world/wind_worker.py','world/wind_adapter.py','world/motion3_air.py','motion/worker.py','grey3d/motion3_clock.py','gates/rendered.py']
WSPCODE=['world/air_model_qualification.py','world/approved_world_directives.py','studio/source_normalization.py','studio/plan_compilation.py','studio/reader_attestation.py','studio/reader_work_orders.py','world/approved_wind.py','world/approved_world_compile.py','world/source_proof.py','assets/pack_gate.py','world/plan_world.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','world/wind_adapter.py','finish/cel_on_record.py']+list(GTRF.required_code(GTRF.KIND))
WORLDPLAN=NATIVE+['motion/foot_roll.py','world/approved_world_compile.py','world/source_proof.py','world/source_fixed_support.py','motion/elevated_step.py','world/plan_world.py','world/actor_state.py','world/motion3_air.py','motion/stage.py','motion/place_scope.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','grey3d/motion3_clock.py']
ARTPOSE=['assets/articulation_amodal_intake.py','assets/articulation_acquisition.py','studio/media_authority.py','assets/articulation_observer.py','assets/articulation_raster.py','assets/articulation_pipeline.py','assets/rig_successors.py','character/articulation.py','character/assembly.py','character/parts.py','character/skeleton.py','character/sheet.py','character/common.py','assets/design_paths.py','studio/observer.py','studio/observe.py','studio/source_routes.py','finish/production_cels.py','studio/manifest.py','studio/signer.py']
PACK=['assets/character_state_compatibility.py','assets/historical_character_observation.py','assets/historical_character_readoption.py','assets/historical_character_archive.py','assets/component_jobs.py','finish/mouth_source_requirements.py','studio/media_authority.py','assets/pack_gate.py','assets/rig_successors.py','assets/pack.py','character/sheet.py','character/skeleton.py','design/provenance.py','assets/component_catalog.py']+ORIG
PREVIEW=['motion/preview_proof.py','motion/blender_preview_worker.py','finish/native_guides.py','motion/rectangular_props.py','finish/cel_on_record.py','studio/manager.py','grey3d/motion3_clock.py','gates/rendered.py','studio/manifest.py','studio/signer.py']
CELCODE=['finish/cel_performance_binding.py','finish/performance_exposure.py','finish/mouth_frame_proof.py','finish/cel_on_record.py','assets/pack_gate.py','assets/pack.py','finish/xsheet.py','finish/layerplan.py','gates/rendered.py']
def cel_independent_observer_gate(c):
    from finish import cel_independent_observer as CIO
    return CIO.gate(c)
CEL_OBSERVER_CODE=['finish/cel_review_identity.py','studio/signer.py','finish/cel_independent_observer.py','motion/preview_visual.py','studio/observer.py','observer/cel_rgba_topology.py','studio/media_authority.py']
def provider_live_gate(c):
    from studio import provider_live_gates as PLG
    return PLG.gate(c)
def provider_cel_live_gate(c):
    from studio import provider_live_gates as PLG
    return PLG.cel_delivery_gate(c)
PROVIDERLIVE=['studio/provider_live_gates.py','studio/art_terminal_verifier.py','studio/art_executor_runtime.py','studio/provider_guard.py','studio/manifest.py','studio/signer.py','studio/manager.py','finish/art_execution.py','finish/art_dispatch_store.py','finish/art_dispatch.py','finish/production_cel_delivery.py','finish/production_cels.py']
def native_render_media_gate(c):
    from render import native_render_media_worker as NRM
    return NRM.gate(c)
NATIVE_RENDER_MEDIA_CODE=['studio/source_review_identity.py','render/ordinary_auxiliary.py','world/environment_art_returns.py','render/native_render_media_worker.py','render/native_render_evidence.py','render/native_render_assets.py','studio/role_output.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','render/native_nonactor_observation.py','render/native_render_acquisition.py','render/raster_provenance.py','finish/semantic_raster_binding.py','motion/preview_visual.py','studio/media_authority.py','studio/art_terminal_verifier.py']
def environment_jobs_gate(c):
    from world import environment_art_jobs as EAJ
    return EAJ.gate(c)
def environment_return_gate(c):
    from world import environment_art_returns as EAR
    return EAR.gate(c)
def environment_plate_gate(c):
    from world import environment_art_returns as EAR
    return EAR.plate_gate(c)
def environment_catalog_visual_gate(c):
    from world import environment_art_returns as EAR
    return EAR.catalog_visual_gate(c)
def native_bg_plan_gate(c):
    from world import native_background_coverage as N
    return N.plan_gate(c)
def native_bg_obs_gate(c):
    from world import native_background_coverage as N
    return N.obs_gate(c)
def native_bg_source_gate(c):
    from world import native_background_coverage as N
    return N.gate(c)
def native_layout_author_gate(c):
    from world import native_layout_authoring as NLA
    return NLA.gate(c)
def native_environment_intent_gate(c):
    from world import native_environment_intent as NEI
    return NEI.gate(c)
ENVART=['world/supplied_background_projection.py','world/supplied_background_adoption.py','world/set_landmark_continuity.py','studio/source_review_identity.py','world/native_environment_intent.py','world/native_layout_authoring.py','world/environment_art_partition.py','world/native_background_coverage.py','render/native_environment_package.py','render/environment_recipe.py','render/environment_raster.py','render/raster_provenance.py','finish/semantic_raster_binding.py','world/environment_art_jobs.py','world/environment_art_dispatch.py','world/environment_art_returns.py','world/source_proof.py','world/background_plan.py','world/background_contracts.py','finish/background_observation.py','studio/art_terminal_verifier.py','studio/media_authority.py']
PRODUCTIONCEL=ENVART+['motion/preview_technical.py',*CEL_OBSERVER_CODE,'finish/production_cel_delivery.py','finish/cel_picture_observation.py','motion/preview_alignment.py','finish/production_cels.py','render/request.py','finish/art_authority_shape.py','assets/design_dispatch.py']+CELCODE+['finish/cel_visual_review.py','finish/cel_geometry_qc.py','finish/cel_join_qc.py','finish/art_dispatch.py','finish/art_execution.py','finish/art_dispatch_store.py','studio/art_executor_runtime.py','studio/art_terminal_verifier.py','studio/provider_guard.py','studio/manifest.py','studio/signer.py']
BLOOD=['studio/source_review_identity.py','render/ordinary_auxiliary.py','render/bloodshot_layers.py','render/bloodshot_scene.py','render/request.py','gates/rendered.py']
PDRCODE=['studio/provider_doc_record.py','studio/provider_source_record.py','studio/provider_guard.py','studio/manifest.py','studio/signer.py','assets/pack_gate.py','finish/art_dispatch.py']
CSRCODE=['series/chapter_source_record.py','series/catalog.py','series/reader_bridge.py','series/legacy_catalog_adapter.py','studio/chapter_project_entry.py','studio/signer.py','studio/source_routes.py','studio/manifest.py']
BSCODE=['render/prop_layer_scope.py','render/prop_render_work.py','world/prop_continuity.py','motion/rectangular_props.py','studio/source_review_identity.py','studio/art_terminal_verifier.py','render/backend_qualification.py','render/isolated_backend.py','render/candidate_coordinator.py','render/worker.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py','render/request.py','finish/production_cels.py','studio/manifest.py']
SNCODE=list(dict.fromkeys(['studio/reader_commit_reveal.py','series/source_integrity.py','studio/source_normalization.py','series/source_text.py','plan/story.py','plan/readings.py','plan/schema.py','plan/planner.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/source_state_effects.py','studio/plan_compilation.py','studio/reader_attestation.py','studio/reader_work_orders.py','plan/reader_launch.py','series/research_record.py','series/research_continuity.py','plan/chapter_intent.py','world/state_gate.py','studio/signer.py','studio/manifest.py']+CSRCODE))
CHSCCODE=list(dict.fromkeys(['plan/chapter_scene_record.py','plan/chapter_scene_assembly.py','plan/chapter_intent.py','plan/grounding_guard.py','plan/coverage.py','grey3d/motion3_clock.py']+SNCODE+CSRCODE))
PERFCODE=['finish/adopted_performance.py','finish/speech_performance.py','finish/performance_record.py','finish/performance_exposure.py','finish/performance_work_orders.py','finish/native_guides.py','motion/rectangular_props.py','assets/design_jobs.py','studio/project_factory.py']+CELCODE+PACK+SNCODE
NOCCODE=['render/absent_actor_metric.py','render/prop_layer_scope.py','render/prop_render_work.py','world/prop_continuity.py','motion/rectangular_props.py','studio/source_review_identity.py','assets/historical_character_archive.py','studio/media_authority.py','render/optical_metric_worker.py','render/native_occlusion_record.py','render/native_occlusion.py','render/environment_recipe.py','render/environment_visual.py','render/native_raster_worker.py','finish/semantic_raster_binding.py','render/native_raster_materialize.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py','studio/observer.py','studio/signer.py','finish/background_observation.py','studio/manifest.py']+PRODUCTIONCEL
DRCCODE=['render/depth_rank_consumer.py','render/bloodshot_layers.py','render/request.py']+NOCCODE
ERLCODE=['render/environment_rank_layers.py','render/environment_frame_plan.py','render/environment_recipe.py','render/environment_visual.py','render/environment_raster.py','finish/planar_shadow.py','finish/background_projection_preflight.py']+DRCCODE
EFPCODE=['render/environment_frame_plan.py','render/environment_recipe.py','render/environment_visual.py','render/environment_raster.py','finish/planar_shadow.py','finish/background_projection_preflight.py','world/background_contracts.py','studio/signer.py']+NOCCODE
ASGCODE=list(dict.fromkeys(['render/actor_shadow.py','finish/production_cel_worker.py']+list(ASG.NG.GUIDE_CODE_FILES)+ERLCODE))
NEWCODE=list(dict.fromkeys(['world/precipitation_exposure.py','finish/native_effect_work.py','world/wind_worker.py','world/wind_adapter.py','world/source_state_effects.py','world/precipitation.py','world/precipitation_record.py','world/motion3_air.py','world/record_worker.py']+ASGCODE))
NEGCODE=list(dict.fromkeys(['finish/native_effect_geometry.py','studio/signer.py']+NEWCODE))
NORCODE=list(dict.fromkeys(['render/native_optical_recipe.py','studio/media_authority.py']+NEGCODE+ERLCODE))
NOPCODE=list(dict.fromkeys(['studio/source_review_identity.py','render/native_optical_proof.py','render/native_optical_consumer.py','studio/observer.py','studio/signer.py']+NORCODE))
NCRCODE=list(dict.fromkeys(['render/native_optical_consumer.py']+NOPCODE+NORCODE))
from render import optical_candidate as OC,optical_qualification as OQ,optical_production as OP,optical_review as OR,optical_parts as OPART
from film import optical_master as OM
from render import optical_auxiliary as AUX
from render import optical_metric_worker as OMW
from render import optical_metric_proof as OMP
from render import optical_calibrated_acquisition as OCA
from render import optical_physical_light as OPL,optical_light_request as OLR,optical_metric_request as OMR,optical_frame_attestation_request as FR,optical_calibrated_camera_request as OCRQ,optical_calibrated_view_request as OCVQ,optical_calibrated_reference_request as OCRFQ
from render import source_shadow_proof as SSV
OSPCODE=list(dict.fromkeys(['render/optical_successor.py','render/ranked_candidate.py','render/bloodshot_scene.py','studio/lineage.py','studio/observer.py']+NCRCODE))
ERCCODE=['render/environment_rank_consumer.py','studio/media_authority.py']+ERLCODE
RCCODE=['render/ranked_candidate.py','render/candidate_coordinator.py','render/isolated_backend.py','render/worker.py','render/bloodshot_scene.py']+DRCCODE
LSPCODE=['finish/sound_review_handoff.py','finish/local_sfx_package.py','finish/sound_waveform_qc.py','finish/local_sfx_mix.py','finish/sound_assets.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','finish/sound_worker.py','finish/sound_master.py','studio/manifest.py','studio/signer.py','gates/soundtrack.py']
CCCODE=['assets/component_catalog.py','assets/generated_design_observation.py','assets/component_jobs.py','finish/mouth_source_requirements.py','assets/design_adoption.py','assets/design_returns.py','assets/design_dispatch.py','studio/source_routes.py']+PRODUCTIONCEL+PACK+CSRCODE
from world import continuity_authority as CAUTH
from world import approved_continuity_compile as ACC
def duck_intent_gate(c):
    from finish import local_sfx_ducking as D
    return D.gate(c)
def reader_commit_reveal_gate(c):
    from studio import reader_commit_reveal as RC
    return RC.gate(c)
def approved_chapter_coverage_gate(c):
    from series import approved_chapter_coverage as AC
    return AC.gate(c)
def chapter_source_integrity_gate(c):
    from series import source_integrity as SI
    return SI.gate(c)
def approved_native_state_join_gate(c):
    from world import approved_native_state_join as NJ
    return NJ.gate(c)
def native_aperture_gate(c):
    from world import native_aperture as NAP
    return NAP.gate(c)
def aperture_joint_bridge_gate(c):
    from motion import aperture_joint_bridge as AB
    return AB.gate(c)
def aperture_ready_arm_gate(c):
    from motion import aperture_ready_arm as AR
    return AR.gate(c)
def aperture_stance_gate(c):
    from motion import aperture_stance as AS
    return AS.gate(c)
def coupled_aperture_gate(c):
    from motion import coupled_aperture as CAP
    return CAP.gate(c)
def aperture_adapter_gate(c):
    from motion import aperture_adapter as AP
    return AP.gate(c)
def aperture_work_gate(c):
    from world import aperture_work as APW
    return APW.gate(c)
def precipitation_retention_gate(c):
    from world import precipitation_retention as PRM
    return PRM.gate(c)
def qualified_precipitation_work_gate(c):
    from finish import qualified_precipitation_work as QPW
    return QPW.gate(c)
def precipitation_model_gate(c):
    from world import precipitation_model_qualification as PM
    return PM.gate(c)
def air_model_gate(c):
    from world import air_model_qualification as AQ
    return AQ.gate(c)
def actor_perception_gate(c):
    from world import actor_perception as AP
    return AP.gate(c)
def finite_occlusion_gate(c):
    from world import finite_occlusion as FO
    return FO.gate(c)
def whole_prop_actor_semantic_gate(c):
    from render import ordinary_prop_actor_semantics as AS
    return AS.gate(c)
def whole_prop_scene_media_gate(c):
    from render import ordinary_prop_scene_media as PM
    return PM.gate(c)
def whole_prop_scene_gate(c):
    from render import ordinary_prop_scene_bridge as SB
    return SB.gate(c)
def prop_visual_video_gate(c):
    from film import ordinary_prop_visual_video as PV
    return PV.gate(c)
def source_performance_gate(c):
    from motion import source_performance as SF
    return SF.gate(c)
def native_obligation_gate(c):
    from studio import native_obligation_intent as NOI
    return NOI.gate(c)
def native_prop_contact_force_gate(c):
    from world import native_prop_contact_force as NF
    return NF.gate(c)
def ordinary_prop_amodal_gate(c):
    from render import ordinary_prop_amodal as PA
    return PA.gate(c)
def ordinary_prop_proof_gate(c):
    from render import ordinary_prop_proof as PP
    return PP.gate(c)
def ordinary_prop_runtime_gate(c):
    from render import ordinary_prop_runtime as RT
    return RT.gate(c)
def ordinary_prop_raster_gate(c):
    from render import ordinary_prop_raster as OPR
    return OPR.gate(c)
def ordinary_prop_ledger_gate(c):
    from render import ordinary_prop_ledger as OPL
    return OPL.gate(c)
def prop_raster_request_gate(c):
    from render import prop_raster_requests as PR
    return PR.gate(c)
def prop_layer_scope_gate(c):
    from render import prop_layer_scope as PLS
    return PLS.gate(c)
def prop_render_work_gate(c):
    # Deferred import keeps source/design module initialization acyclic.
    from render import prop_render_work as PRW
    return PRW.gate(c)
CONT_CODE=['world/approved_continuity_compile.py','world/continuity_record.py','studio/native_chapter_coverage.py','series/approved_chapter_coverage.py','world/continuity_authority.py','world/continuity_adoption.py','world/continuity_directives.py','motion/source_transition.py','world/continuity_channels.py','plan/continuity_obligations.py','world/plan_world.py','world/actor_state.py','grey3d/motion3_clock.py','studio/manifest.py']+list(GTRF.required_code(GTRF.KIND))
from motion import preview_technical as PVT,preview_execution as PVX
PREVIEWTECH=['motion/preview_visual.py','motion/preview_execution.py','motion/preview_child.py','motion/preview_technical.py','motion/preview_alignment.py','motion/blender_preview_worker.py','motion/preview_proof.py','finish/native_guide_worker.py','finish/native_guides.py','motion/rectangular_props.py','finish/production_cels.py','finish/production_cel_worker.py','studio/media_authority.py','studio/manifest.py','studio/signer.py']
from motion import preview_visual as PVO
from film import visual_video as VV
from render import observed_render as OBR
from render import native_render_acquisition as NRA
from render import ordinary_auxiliary as OA
PREVIEWVISUAL=['motion/preview_visual.py','motion/preview_alignment.py','observer/preview_regions.py','studio/observer.py','studio/media_authority.py','studio/signer.py','studio/manifest.py','motion/preview_technical.py','finish/production_cels.py','finish/production_cel_worker.py','finish/native_guides.py','motion/rectangular_props.py']
def approved_render_request_gate(c):
    from render import request_production as ARQ
    return ARQ.gate(c)
def panel_state_work_gate(c):
    from studio import panel_state_work_record as PS
    return PS.gate(c)
def population_work_gate(c):
    from studio import population_work_record as PW
    return PW.gate(c)
def department_roster_gate(c):
    from studio import department_work_roster_record as DWR
    return DWR.gate(c)

ROUTES={
 'chapter-panel-state-work':{'chapter-panel-state-work':(panel_state_work_gate,SNCODE+['studio/panel_state_work_record.py','series/panel_state_scope.py','plan/source_population_work.py','series/catalog.py','finish/production_cel_worker.py','finish/production_cels.py','studio/role_output.py'])},
 'source-population-work-order':{'source-population-work-order':(population_work_gate,SNCODE+['studio/population_work_record.py','plan/source_population_work.py','plan/source_population.py','finish/production_cel_worker.py','finish/production_cels.py','studio/role_output.py'])},
 **{k:{'reader-protocol':(reader_commit_reveal_gate,SNCODE+['studio/reader_commit_reveal.py','studio/reader_attestation.py','studio/reader_work_orders.py','studio/manifest.py','studio/signer.py','plan/readings.py'])} for k in ('reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison')},
 'approved-chapter-coverage':{'approved-chapter-coverage':(approved_chapter_coverage_gate,['series/approved_chapter_coverage.py','series/chapter_coverage_record.py','series/research_continuity.py','series/research_record.py','series/catalog.py','plan/chapter_intent.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py']+CSRCODE)},
 'chapter-source-integrity':{'source-integrity':(chapter_source_integrity_gate,['series/source_integrity.py','series/chapter_source_record.py','series/catalog.py','series/reader_bridge.py','series/source_text.py','studio/signer.py','studio/manifest.py']+CSRCODE)},
 SERSEARCH.KIND:{'series-research':(SERSEARCH.gate,['series/research_record.py','series/chapter_source_record.py','series/source_text.py','plan/chapter_intent.py','world/state_gate.py']+CSRCODE)},
 SERHIST.KIND:{'series-research-continuity':(SERHIST.gate,['series/research_continuity.py','series/research_record.py','series/chapter_source_record.py','series/source_text.py','plan/chapter_intent.py','world/state_gate.py','series/catalog.py']+CSRCODE)},
 NTURN.AUTHOR:{'turn-author':(NTURN.author,NATIVE+['motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/stage.py','motion/place_scope.py','motion/worker.py','world/loaded_turn_transport.py','world/state_gate.py','gates/support.py','gates/prop_transport_gate.py'])},
 NTURN.PROOF:{'turn-proof':(NTURN.replay,NATIVE+['motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/stage.py','motion/place_scope.py','motion/worker.py','world/loaded_turn_transport.py','world/state_gate.py','gates/support.py','gates/prop_transport_gate.py'])},
 NTSA.KIND:{NTSA.SG:(NTSA.gate,NATIVE+['motion/native_turn_authority.py','motion/native_turn_source_lifecycle.py','motion/native_turn_record.py','motion/native_turn_worker.py','world/state_gate.py','studio/manifest.py','studio/signer.py'])},
 ESTEP.KIND:{'elevated-step':(ESTEP.gate,NATIVE+['motion/foot_roll.py','motion/elevated_step_record.py','motion/elevated_step.py','motion/worker.py','motion/stage.py','motion/place_scope.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','character/skeleton.py','world/contact_wrench.py','world/state_gate.py','gates/support.py','gates/temporal.py','gates/grasp.py'])},
 GD.KIND:{'force-diagnosis':(GD.gate,NATIVE+['motion/grounded_jump_force_diagnostics.py','motion/grounded_jump_force.py','motion/grounded_jump_motion.py','motion/grounded_jump_authority.py','world/body_parcels.py','world/prop_calibration.py','gates/support.py','gates/temporal.py','world/contact_wrench.py'])},
 SFW.KIND:{SFW.GATE:(SFW.gate,SFW.CODE)},
 EFW.KIND:{EFW.GATE:(EFW.gate,EFW.CODE)},
 GTRF.DIAG_WORK:{GTRF.DG:(GTRF.diagnostic_work_gate,GTRF.required_code(GTRF.DIAG_WORK))},
 GTRF.WORK:{GTRF.WG:(GTRF.work_gate,GTRF.required_code(GTRF.WORK))},
 GTRF.REVIEW:{GTRF.QG:(GTRF.review_gate,GTRF.required_code(GTRF.REVIEW))},
 GTRF.KIND:{GTRF.SG:(GTRF.authority_gate,GTRF.required_code(GTRF.KIND))},
 GJF.WORK:{GJF.W_GATE:(GJF.gate,NATIVE+['motion/grounded_jump_force.py','motion/grounded_jump_motion.py','motion/grounded_jump_authority.py','world/body_parcels.py','world/prop_calibration.py','gates/support.py','gates/temporal.py','world/contact_wrench.py'])},
 GJF.REVIEW:{GJF.R_GATE:(GJF.gate,NATIVE+['motion/grounded_jump_force.py','motion/grounded_jump_motion.py','motion/grounded_jump_authority.py','world/body_parcels.py','world/prop_calibration.py','gates/support.py','gates/temporal.py','world/contact_wrench.py'])},
 GJF.PROOF:{GJF.P_GATE:(GJF.gate,NATIVE+['motion/grounded_jump_force.py','motion/grounded_jump_motion.py','motion/grounded_jump_authority.py','world/body_parcels.py','world/prop_calibration.py','gates/support.py','gates/temporal.py','world/contact_wrench.py'])},
 GJA.REVIEW:{GJA.TECH:(GJA.gate,NATIVE+['motion/grounded_jump_authority.py','motion/grounded_jump.py','motion/approved_native.py','motion/layout_approved.py','studio/art_terminal_verifier.py','gates/bodies.py'])},
 GJA.KIND:{GJA.SG:(GJA.gate,NATIVE+['motion/grounded_jump_authority.py','motion/grounded_jump.py','motion/approved_native.py','motion/layout_approved.py','studio/art_terminal_verifier.py','gates/bodies.py'])},
 GJUMP.KIND:{'grounded-jump':(GJUMP.gate,NATIVE+['motion/grounded_jump_record.py','motion/grounded_jump_authority.py','motion/grounded_jump.py','motion/worker.py','motion/stage.py','motion/place_scope.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','character/skeleton.py','world/contact_wrench.py','world/state_gate.py','gates/support.py','gates/temporal.py','gates/grasp.py'])},
 SCYCLE.KIND:{'seat-cycle':(SCYCLE.gate,NATIVE+['motion/seat_cycle_record.py','motion/supported_posture.py','motion/posture_stage.py','motion/worker.py','motion/stage.py','motion/place_scope.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','character/skeleton.py','world/contact_wrench.py','world/state_gate.py','gates/support.py','gates/temporal.py','gates/grasp.py'])},
 SDC.KIND:{'credit-work':(SDC.gate,['finish/sound_delivery_credit.py','finish/sound_assets.py','finish/sound_review_handoff.py','finish/reviewed_sound.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_master.py','studio/manifest.py','studio/signer.py'])},
 SPQ.KIND:{'procurement':(SPQ.gate,['finish/sound_procurement.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_assets.py','finish/reviewed_sound.py','finish/sound_world_events.py','finish/sound_master.py','finish/narrator_inputs.py','studio/manifest.py','world/state_gate.py']),'source-asset-clearance':(SPQ.clearance_gate,['finish/sound_procurement.py','finish/sound_editorial.py','finish/reviewed_sound.py','finish/sound_assets.py','studio/manifest.py','studio/signer.py','world/state_gate.py'])},
 RSB.KIND:{'reviewed-binding':(RSB.gate,['finish/sound_review_handoff.py','finish/reviewed_sound.py','finish/sound_assets.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','finish/local_sfx_mix.py','studio/manifest.py','studio/signer.py'])},
 NCP.KIND:{'native-continuity-proof':(NCP.gate,CONT_CODE+['world/native_continuity_proof.py','world/state_gate.py','world/visibility_worker.py','world/source_state_effects.py','world/prop_continuity.py','motion/rectangular_props.py','world/motion3_air.py','finish/production_cel_worker.py','world/source_fixed_support.py'])},
 CR.SOURCE_REQUIREMENTS:{'source-obligations':(CR.requirements_gate,CONT_CODE+['studio/plan_compilation.py','finish/production_cels.py','finish/production_cel_worker.py'])},
 'approved-source-continuity':{'approved-source-continuity':(CR.source,CONT_CODE+['studio/plan_compilation.py','finish/production_cels.py','finish/production_cel_worker.py'])},
 'approved-continuity-authoring':{'approved-continuity-authoring':(CR.author,CONT_CODE+['finish/production_cels.py','finish/production_cel_worker.py']),'source-authority':(CAUTH.gate,CONT_CODE+['studio/signer.py','finish/production_cels.py','world/actor_state.py'])},
 ACC.KIND:{'approved-continuity-compile':(ACC.gate,CONT_CODE+['finish/production_cels.py','finish/production_cel_worker.py'])},
 'approved-native-state-join':{'native-state-join':(approved_native_state_join_gate,['world/approved_native_state_join.py','world/actor_review_handoff.py','world/actor_performance.py','world/source_proof.py','studio/source_review_identity.py','world/native_continuity_proof.py','world/approved_continuity_compile.py','world/approved_world_compile.py','world/air_model_qualification.py','world/source_state_effects.py','world/visibility_worker.py','world/actor_state.py','world/prop_production.py','studio/manifest.py','studio/signer.py'])},
 'aperture-kinematic-review':{'aperture-kinematic':(native_aperture_gate,['world/native_aperture.py','world/aperture_work.py','studio/source_normalization.py','studio/native_gates.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','studio/signer.py','studio/manifest.py'])},
 'aperture-source-authority':{'aperture-source-authority':(native_aperture_gate,['world/native_aperture.py','world/aperture_work.py','studio/art_terminal_verifier.py','studio/signer.py','studio/manifest.py'])},
 'native-aperture-state':{'native-aperture-state':(native_aperture_gate,['world/native_aperture.py','world/aperture_work.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','studio/signer.py','studio/manifest.py'])},
 'aperture-joint-bridge-candidate':{'aperture-joint-bridge':(aperture_joint_bridge_gate,['motion/aperture_joint_bridge.py','motion/aperture_ready_arm.py','motion/aperture_stance.py','motion/coupled_aperture.py','motion/aperture_adapter.py','world/native_aperture.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/stage.py','motion/place_scope.py','studio/native_gates.py','studio/manifest.py','studio/signer.py'])},
 'aperture-ready-arm-candidate':{'aperture-ready-arm':(aperture_ready_arm_gate,['motion/aperture_ready_arm.py','motion/aperture_stance.py','motion/coupled_aperture.py','motion/aperture_adapter.py','world/native_aperture.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/stage.py','motion/place_scope.py','studio/native_gates.py','studio/manifest.py','studio/signer.py'])},
 'aperture-stance-candidate':{'aperture-stance':(aperture_stance_gate,['motion/aperture_stance.py','motion/coupled_aperture.py','motion/aperture_adapter.py','world/native_aperture.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/stage.py','motion/place_scope.py','studio/native_gates.py','studio/manifest.py','studio/signer.py'])},
 'coupled-aperture-candidate':{'coupled-aperture':(coupled_aperture_gate,['motion/coupled_aperture.py','motion/aperture_adapter.py','world/native_aperture.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/stage.py','motion/place_scope.py','studio/native_gates.py','studio/manifest.py','studio/signer.py'])},
 'aperture-motion-candidate':{'aperture-motion-candidate':(aperture_adapter_gate,['motion/aperture_adapter.py','world/native_aperture.py','world/aperture_work.py','motion/stage.py','motion/place_scope.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/layout_approved.py','studio/native_gates.py','studio/manifest.py'])},
 'aperture-work':{'aperture-work':(aperture_work_gate,['world/aperture_work.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','motion/layout_approved.py','world/source_state_effects.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 'precipitation-retention-model':{'precipitation-retention-model':(precipitation_retention_gate,['world/precipitation_retention.py','world/precipitation_model_qualification.py','finish/qualified_precipitation_work.py','world/precipitation.py','world/precipitation_exposure.py','world/precipitation_contact.py','world/air_model_qualification.py','world/approved_wind.py','studio/source_review_identity.py','studio/manifest.py','studio/signer.py'])},
 'qualified-precipitation-work':{'qualified-precipitation-work':(qualified_precipitation_work_gate,['finish/qualified_precipitation_work.py','world/precipitation_model_qualification.py','world/precipitation.py','world/precipitation_exposure.py','world/precipitation_contact.py','finish/native_guides.py','motion/rectangular_props.py','finish/native_guide_worker.py','finish/layerplan.py','grey3d/motion3_clock.py','studio/manifest.py'])},
 'precipitation-model-request':{'precipitation-model-request':(precipitation_model_gate,['world/precipitation_model_qualification.py','world/precipitation.py','world/precipitation_exposure.py','world/precipitation_contact.py','world/air_model_qualification.py','world/approved_wind.py','world/source_proof.py','studio/source_normalization.py','studio/source_review_identity.py','studio/manifest.py','studio/signer.py'])},
 'precipitation-model-qualification':{'precipitation-model-qualification':(precipitation_model_gate,['world/precipitation_model_qualification.py','world/precipitation.py','world/precipitation_exposure.py','world/precipitation_contact.py','world/air_model_qualification.py','world/approved_wind.py','world/source_proof.py','studio/source_normalization.py','studio/source_review_identity.py','studio/manifest.py','studio/signer.py'])},
 'air-model-calibration-request':{'air-model-request':(air_model_gate,['world/air_model_qualification.py','world/approved_wind.py','world/approved_world_compile.py','world/source_proof.py','world/motion3_air.py','world/air_invariants.py','studio/signer.py','studio/manifest.py','grey3d/motion3_clock.py'])},
 'air-model-calibration':{'air-model-qualification':(air_model_gate,['world/air_model_qualification.py','world/approved_wind.py','world/approved_world_compile.py','world/source_proof.py','world/motion3_air.py','world/air_invariants.py','studio/signer.py','studio/manifest.py','grey3d/motion3_clock.py'])},
 'prop-layer-rgba':{'prop-raster-source':(ordinary_prop_raster_gate,['render/ordinary_prop_raster.py','render/prop_raster_requests.py','render/prop_render_work.py','render/prop_layer_scope.py','render/raster_provenance.py','world/environment_art_returns.py','studio/media_authority.py','studio/manifest.py','assets/historical_character_archive.py'])},
 'actor-perception-envelope':{'perception-envelope':(actor_perception_gate,['world/actor_perception.py','motion/source_performance.py','world/actor_state.py','world/visibility_worker.py','motion/worker.py','plan/schema.py','finish/production_cels.py','finish/production_cel_worker.py','studio/role_output.py','studio/manifest.py','studio/signer.py'])},
 **{k:{'historical-environment':(HERC.gate,['assets/environment_reuse_catalog.py','assets/historical_character_archive.py','series/research_record.py','series/research_continuity.py','series/registry.py','studio/manifest.py','studio/signer.py'])} for k in HERC.MODES},
 'world-geometry-role-candidate':{'geometry-role':(WGR.gate,['world/geometry_roles.py','world/background_plan.py','world/source_proof.py','finish/native_guides.py','gates/articulated_collision.py','studio/manifest.py','studio/signer.py'])},
 'finite-world-occlusion-candidate':{'finite-occlusion':(finite_occlusion_gate,['world/finite_occlusion.py','world/geometry_roles.py','world/background_plan.py','world/environment_art_jobs.py','finish/native_guides.py','motion/stage.py','motion/place_scope.py','studio/manifest.py','studio/signer.py'])},
 **{k:{g:(whole_prop_actor_semantic_gate,['render/ordinary_prop_actor_semantics.py','render/ordinary_prop_scene_media.py','render/ordinary_prop_scene_bridge.py','studio/role_output.py','render/ordinary_prop_amodal.py','gates/body_topology.py','finish/face_hand_proof.py','finish/mouth_frame_proof.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])} for k,g in (('ordinary-prop-actor-frame-semantics','actor-frame-semantics'),('ordinary-prop-actor-sequence-semantics','actor-sequence-semantics'))},
 **{k:{g:(whole_prop_scene_media_gate,['render/ordinary_prop_scene_media.py','render/ordinary_prop_scene_bridge.py','studio/role_output.py','render/ordinary_prop_amodal.py','render/ordinary_prop_runtime.py','render/native_render_media_worker.py','render/native_render_acquisition.py','render/native_layer_provenance.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])} for k,g in (('ordinary-prop-scene-visible-mask','observer-delivery'),('ordinary-prop-scene-amodal-job','amodal-job'),('ordinary-prop-scene-amodal-mask','independent-amodal'),('ordinary-prop-scene-empty-plate','plate-replay'))},
 REACT.KIND:{'reaction-scope':(REACT.gate,NATIVE+['world/source_reaction_scope.py','world/reaction_head_scope.py',*HEAD.CODE,'world/actor_perception.py','world/actor_state.py','world/plan_world.py','world/visibility_worker.py','world/state_gate.py','motion/source_performance.py','plan/actions.json','finish/production_cels.py','finish/production_cel_worker.py','studio/source_normalization.py','studio/role_output.py','studio/manifest.py','studio/signer.py'])},
 'background-layout-seed':{'background-layout-seed':(ESEED.gate,NATIVE+['world/environment_layout_seed.py','world/native_layout_authoring.py','world/geometry_roles.py','studio/manifest.py','studio/signer.py'])},
 'head-action-proof':{'head-action':(HEAD.gate,list(HEAD.CODE))},
 'hand-wave-proof':{'hand-wave':(WAVE.gate,list(WAVE.CODE))},
 'standing-bow-proof':{'standing-bow':(BOW.gate,list(BOW.CODE))},
 'hand-point-proof':{'hand-point':(POINT.gate,list(POINT.CODE))},
 'passive-support-proof':{'passive-support':(PASSIVE.gate,list(PASSIVE.CODE))},
 'typed-story-native-candidate':{'typed-story-native-candidate':(TSN.gate,NATIVE+['plan/story_scene_native_candidate.py','plan/story_scene_asset_binding.py','world/anatomical_segment_model_v1.json','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/source_state_effects.py','motion/layout_requirements.py','motion/layout_approved.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 'typed-scene-runtime-plan-review':{'runtime-plan-review-data':(TSRT.gate,NATIVE+['motion/scene_runtime.py','motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'approved-typed-scene-runtime-plan':{'runtime-plan':(TSRT.gate,NATIVE+['motion/scene_runtime.py','motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'typed-scene-local-environment-view-work':{'scene-environment-view-work':(TSVE.gate,NATIVE+['world/scene_environment_input.py', 'world/source_fixed_support.py', 'world/background_plan.py', 'motion/scene_runtime.py', 'motion/scene_local_metric.py', 'motion/layout_approved.py', 'studio/art_terminal_verifier.py', 'studio/reader_attestation.py', 'plan/scene_metric_work.py', 'plan/story_scene_assembly.py', 'plan/story_scene_jobs.py', 'motion/layout_requirements.py', 'studio/source_normalization.py', 'plan/scene_intrinsic_binding.py', 'assets/scene_actor_intrinsic.py', 'world/scene_prop_intrinsic.py', 'series/scene_asset_source.py', 'studio/media_authority.py', 'assets/design_adoption.py', 'assets/component_catalog.py', 'assets/articulation_pipeline.py', 'studio/signer.py', 'motion/scene_runtime_camera.py', 'motion/camera.py', 'gates/motion_camera.py', 'world/source_state_effects.py', 'world/continuity_directives.py', 'world/actor_state.py', 'plan/continuity_obligations.py', 'motion/scene_runtime_motion.py', 'motion/source_transition.py', 'motion/solve.py', 'gates/temporal.py', 'gates/support.py', 'gates/grasp.py', 'world/anatomical_segment_model_v1.json', 'world/scene_environment_views.py'])},
 'typed-scene-local-environment-input':{'scene-environment-input':(TSLE.gate,NATIVE+['world/scene_environment_input.py','world/source_fixed_support.py','world/background_plan.py','motion/scene_runtime.py','motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'typed-scene-runtime-camera-world-candidate':{'runtime-camera-world-candidate':(TSCW.gate,NATIVE+['motion/scene_runtime_camera.py','motion/camera.py','gates/motion_camera.py','world/source_fixed_support.py','world/source_state_effects.py','world/continuity_directives.py','world/actor_state.py','plan/continuity_obligations.py','motion/scene_runtime_motion.py','motion/source_transition.py','motion/solve.py','gates/temporal.py','gates/support.py','gates/grasp.py','world/anatomical_segment_model_v1.json','motion/scene_runtime.py','motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'typed-scene-runtime-sound-work':{'runtime-sound-work':(TSRS.gate,NATIVE+['finish/scene_runtime_sound.py', 'finish/sound_editorial.py', 'finish/speech_performance.py', 'gates/voice.py', 'plan/story_scene_join.py', 'motion/scene_runtime.py', 'motion/scene_local_metric.py', 'motion/layout_approved.py', 'studio/art_terminal_verifier.py', 'studio/reader_attestation.py', 'plan/scene_metric_work.py', 'plan/story_scene_assembly.py', 'plan/story_scene_jobs.py', 'motion/layout_requirements.py', 'studio/source_normalization.py', 'plan/scene_intrinsic_binding.py', 'assets/scene_actor_intrinsic.py', 'world/scene_prop_intrinsic.py', 'series/scene_asset_source.py', 'studio/media_authority.py', 'assets/design_adoption.py', 'assets/component_catalog.py', 'assets/articulation_pipeline.py', 'studio/signer.py', 'narration/scene_gap_scope.py', 'narration/source_dialogue_work.py', 'narration/scene_narration_pre_native.py', 'narration/scene_local_timing.py', 'narration/scene_narration_review.py', 'studio/source_review_identity.py', 'finish/sound_master.py', 'narration/scene_narration_record.py', 'narration/scene_narration_projection.py', 'narration/plan_timing.py', 'narration/source_review.py', 'finish/source_scene_sound_record.py', 'finish/source_scene_sound_join.py', 'finish/source_acoustic_coverage.py', 'finish/sound_scene_coverage.py', 'finish/soundplan.py', 'finish/shot_plan.py', 'finish/sound_world_events.py', 'finish/sound_spatial_context.py', 'finish/sound_cause_completeness.py', 'finish/sound_loose_material.py', 'finish/reviewed_sound.py', 'finish/sound_worker.py', 'finish/sound_assets.py', 'world/wind_adapter.py', 'world/source_ambient_response.py', 'world/source_state_effects.py', 'plan/story_scene_native_candidate.py', 'plan/story_scene_asset_binding.py', 'plan/story_scene_join_record.py', 'plan/story_scene_jobs_record.py', 'plan/story_scene_record.py', 'plan/source_location_state.py', 'world/anatomical_segment_model_v1.json', 'narration/align.py', 'studio/manifest.py'])},
 TSAW.KIND:{'actor-drawing-work':(TSAW.gate,NATIVE+['motion/scene_runtime_motion.py','motion/source_transition.py','motion/solve.py','gates/temporal.py','gates/support.py','gates/grasp.py','world/anatomical_segment_model_v1.json','motion/scene_runtime.py','motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py']+PACK+PRODUCTIONCEL+['assets/scene_actor_drawing_work.py','assets/scene_performance_work.py','finish/performance_exposure.py','render/request.py','assets/pack_gate.py','assets/pack_visual_review.py','assets/design_adoption.py','studio/media_authority.py','studio/manifest.py','studio/role_output.py','world/precipitation_coordinator.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py'])},
 'typed-scene-runtime-motion-candidate':{'runtime-motion-candidate':(TSRM.gate,NATIVE+['motion/scene_runtime_motion.py','motion/source_transition.py','motion/solve.py','gates/temporal.py','gates/support.py','gates/grasp.py','world/anatomical_segment_model_v1.json','motion/scene_runtime.py','motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'approved-typed-scene-runtime-stage':{'runtime-stage':(TSRT.gate,NATIVE+['motion/scene_runtime.py','motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'typed-scene-local-metric-review':{'local-metric-review-data':(TSLR.gate,NATIVE+['motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'approved-typed-scene-local-metric-return':{'local-metric-return':(TSLR.gate,NATIVE+['motion/scene_local_metric.py','motion/layout_approved.py','studio/art_terminal_verifier.py','studio/reader_attestation.py','plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 **{k:{g:(PRA.gate,SNCODE+PACK+PRODUCTIONCEL+[PRA.WORKER,'assets/scene_performance_work.py','assets/design_dispatch.py','assets/design_returns.py','assets/design_review_identity.py','assets/generated_design_observation.py','assets/historical_character_archive.py','assets/design_paths.py','finish/mouth_calibration.py','finish/speech_performance.py','finish/cel_review_identity.py','world/native_environment_intent.py','studio/art_terminal_verifier.py','studio/media_authority.py','studio/role_output.py','studio/manifest.py','studio/signer.py'])} for k,g in [(PRA.REQUEST,'reference-request'),(PRA.OBS,'reference-observation'),(PRA.APPROVED,'approved-reference'),(PRA.REUSE,'reference-reuse')]},
 TSPA.KIND:{'performance-asset-work':(TSPA.gate,SNCODE+PACK+[TSPA.WORKER,'plan/scene_intrinsic_binding.py','plan/scene_metric_work.py','assets/scene_actor_intrinsic.py','assets/design_adoption.py','assets/component_catalog.py','assets/historical_character_archive.py','finish/mouth_source_requirements.py','finish/speech_performance.py','finish/performance_exposure.py','finish/sound_master.py','narration/source_review.py','narration/align.py','narration/timing_record.py','narration/plan_timing.py','finish/production_cels.py','finish/production_cel_worker.py','world/precipitation_coordinator.py','studio/role_output.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])},
 'typed-scene-local-metric-work-orders':{'local-metric-work':(TSLM.gate,NATIVE+['plan/scene_metric_work.py','plan/story_scene_assembly.py','plan/story_scene_jobs.py','motion/layout_requirements.py','studio/source_normalization.py','plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'approved-typed-scene-intrinsic-asset-binding':{'intrinsic-asset-binding':(TSIB.gate,NATIVE+['plan/scene_intrinsic_binding.py','assets/scene_actor_intrinsic.py','world/scene_prop_intrinsic.py','series/scene_asset_source.py','studio/media_authority.py','assets/design_adoption.py','assets/component_catalog.py','assets/articulation_pipeline.py','studio/signer.py'])},
 'typed-scene-prop-geometry-review':{'intrinsic-source-data':(TSPI.gate,SNCODE+['world/scene_prop_intrinsic.py','series/scene_asset_source.py','plan/story_scene_asset_binding.py','motion/layout_requirements.py','motion/layout.py','motion/stage.py','studio/art_terminal_verifier.py','studio/signer.py'])},
 TSAI.KIND:{'actor-intrinsic-binding':(TSAI.gate,SNCODE+[TSAI.WORKER,'series/scene_asset_source.py','assets/original_authoring.py','assets/design_adoption.py','assets/design_dispatch.py','assets/component_catalog.py','assets/articulation_pipeline.py','assets/historical_character_archive.py','character/skeleton.py','finish/production_cels.py','finish/production_cel_worker.py','finish/cel_review_identity.py','motion/worker.py','studio/native_character_contract.py','studio/role_output.py','studio/media_authority.py','world/precipitation_coordinator.py','studio/manifest.py','studio/signer.py'])},
 'approved-typed-scene-prop-intrinsic-binding':{'intrinsic-source-binding':(TSPI.gate,SNCODE+['world/scene_prop_intrinsic.py','series/scene_asset_source.py','plan/story_scene_asset_binding.py','motion/layout_requirements.py','motion/layout.py','motion/stage.py','studio/art_terminal_verifier.py','studio/signer.py'])},
 'typed-scene-asset-source-authority':{'source-context':(TSAS.gate,SNCODE+['series/scene_asset_source.py','series/original_source_record.py','assets/original_authoring.py','assets/design_adoption.py','motion/layout_requirements.py','finish/performance_exposure.py','character/sheet.py','character/skeleton.py'])},
 'typed-scene-design-work-orders':{'source-design-work':(TSAS.gate,SNCODE+['series/scene_asset_source.py','series/original_source_record.py','assets/original_authoring.py','assets/design_adoption.py','motion/layout_requirements.py','finish/performance_exposure.py','character/sheet.py','character/skeleton.py'])},
 'typed-story-scene-asset-binding':{'typed-story-scene-asset-binding':(TSAB.gate,NATIVE+['plan/story_scene_asset_binding.py','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/source_state_effects.py','motion/layout_requirements.py','motion/layout.py','character/skeleton.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 'typed-story-scene-jobs':{'typed-story-scene-jobs':(TSJ.gate,['plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/source_state_effects.py','motion/layout_requirements.py','motion/stage.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 SNR.SOURCE:{SNR.SOURCE:(SNR.source_gate,NATIVE+['narration/scene_gap_scope.py','narration/source_dialogue_work.py','narration/scene_narration_record.py','narration/scene_narration_projection.py','narration/plan_timing.py','narration/source_review.py','finish/source_scene_sound_record.py','finish/source_scene_sound_join.py','finish/source_acoustic_coverage.py','finish/sound_scene_coverage.py','finish/sound_editorial.py','finish/soundplan.py','finish/shot_plan.py','finish/sound_world_events.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_cause_completeness.py','finish/sound_loose_material.py','finish/reviewed_sound.py','finish/sound_worker.py','finish/sound_assets.py','world/wind_adapter.py','world/source_ambient_response.py','world/source_state_effects.py','gates/voice.py','plan/story_scene_native_candidate.py','plan/story_scene_asset_binding.py','plan/story_scene_join_record.py','plan/story_scene_join.py','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/anatomical_segment_model_v1.json','motion/layout_requirements.py','motion/layout_approved.py','narration/align.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 SNL.KIND:{SNL.KIND:(SNL.gate,NATIVE+['narration/scene_gap_scope.py','narration/source_dialogue_work.py','narration/scene_narration_pre_native.py','narration/scene_local_timing.py','narration/scene_narration_review.py','studio/media_authority.py','studio/source_review_identity.py','finish/sound_master.py','narration/scene_narration_record.py','narration/scene_narration_projection.py','narration/plan_timing.py','narration/source_review.py','finish/source_scene_sound_record.py','finish/source_scene_sound_join.py','finish/source_acoustic_coverage.py','finish/sound_scene_coverage.py','finish/sound_editorial.py','finish/soundplan.py','finish/shot_plan.py','finish/sound_world_events.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_cause_completeness.py','finish/sound_loose_material.py','finish/reviewed_sound.py','finish/sound_worker.py','finish/sound_assets.py','world/wind_adapter.py','world/source_ambient_response.py','world/source_state_effects.py','gates/voice.py','plan/story_scene_native_candidate.py','plan/story_scene_asset_binding.py','plan/story_scene_join_record.py','plan/story_scene_join.py','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/anatomical_segment_model_v1.json','motion/layout_requirements.py','motion/layout_approved.py','narration/align.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 SNRG.KIND:{SNRG.KIND:(SNRG.gate,NATIVE+['narration/scene_gap_scope.py','narration/source_dialogue_work.py','narration/scene_local_timing.py','narration/scene_narration_pre_native.py','narration/scene_narration_review.py','studio/media_authority.py','studio/source_review_identity.py','finish/sound_master.py','narration/scene_narration_record.py','narration/scene_narration_projection.py','narration/plan_timing.py','narration/source_review.py','finish/source_scene_sound_record.py','finish/source_scene_sound_join.py','finish/source_acoustic_coverage.py','finish/sound_scene_coverage.py','finish/sound_editorial.py','finish/soundplan.py','finish/shot_plan.py','finish/sound_world_events.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_cause_completeness.py','finish/sound_loose_material.py','finish/reviewed_sound.py','finish/sound_worker.py','finish/sound_assets.py','world/wind_adapter.py','world/source_ambient_response.py','world/source_state_effects.py','gates/voice.py','plan/story_scene_native_candidate.py','plan/story_scene_asset_binding.py','plan/story_scene_join_record.py','plan/story_scene_join.py','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/anatomical_segment_model_v1.json','motion/layout_requirements.py','motion/layout_approved.py','narration/align.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 SNP.KIND:{SNP.KIND:(SNP.gate,NATIVE+['narration/scene_gap_scope.py','narration/source_dialogue_work.py','narration/scene_narration_pre_native.py','narration/scene_narration_record.py','narration/scene_narration_projection.py','narration/plan_timing.py','narration/source_review.py','finish/source_scene_sound_record.py','finish/source_scene_sound_join.py','finish/source_acoustic_coverage.py','finish/sound_scene_coverage.py','finish/sound_editorial.py','finish/soundplan.py','finish/shot_plan.py','finish/sound_world_events.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_cause_completeness.py','finish/sound_loose_material.py','finish/reviewed_sound.py','finish/sound_worker.py','finish/sound_assets.py','world/wind_adapter.py','world/source_ambient_response.py','world/source_state_effects.py','gates/voice.py','plan/story_scene_native_candidate.py','plan/story_scene_asset_binding.py','plan/story_scene_join_record.py','plan/story_scene_join.py','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/anatomical_segment_model_v1.json','motion/layout_requirements.py','motion/layout_approved.py','narration/align.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 SNR.KIND:{SNR.KIND:(SNR.gate,NATIVE+['narration/scene_gap_scope.py','narration/source_dialogue_work.py','narration/scene_narration_record.py','narration/scene_narration_projection.py','narration/plan_timing.py','narration/source_review.py','finish/source_scene_sound_record.py','finish/source_scene_sound_join.py','finish/source_acoustic_coverage.py','finish/sound_scene_coverage.py','finish/sound_editorial.py','finish/soundplan.py','finish/shot_plan.py','finish/sound_world_events.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_cause_completeness.py','finish/sound_loose_material.py','finish/reviewed_sound.py','finish/sound_worker.py','finish/sound_assets.py','world/wind_adapter.py','world/source_ambient_response.py','world/source_state_effects.py','gates/voice.py','plan/story_scene_native_candidate.py','plan/story_scene_asset_binding.py','plan/story_scene_join_record.py','plan/story_scene_join.py','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/anatomical_segment_model_v1.json','motion/layout_requirements.py','motion/layout_approved.py','narration/align.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 TSSW.KIND:{TSSW.KIND:(TSSW.gate,NATIVE+['finish/source_scene_sound_record.py','finish/source_scene_sound_join.py','finish/source_acoustic_coverage.py','finish/sound_scene_coverage.py','finish/sound_editorial.py','finish/soundplan.py','finish/shot_plan.py','finish/sound_world_events.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_cause_completeness.py','finish/sound_loose_material.py','finish/reviewed_sound.py','finish/sound_worker.py','finish/sound_assets.py','world/wind_adapter.py','world/source_ambient_response.py','world/source_state_effects.py','gates/voice.py','plan/story_scene_native_candidate.py','plan/story_scene_asset_binding.py','plan/story_scene_join_record.py','plan/story_scene_join.py','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/anatomical_segment_model_v1.json','motion/layout_requirements.py','motion/layout_approved.py','narration/align.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 'typed-story-scene-join':{'typed-story-scene-join':(TSC.gate,['plan/story_scene_join_record.py','plan/story_scene_join.py','plan/story_scene_jobs_record.py','plan/story_scene_jobs.py','plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/source_state_effects.py','narration/align.py','studio/manifest.py','studio/signer.py'])},
 'renderer-profile-recommendation':{'renderer-advice':(RPA.gate,['studio/renderer_profile_advice.py','studio/production_contract.py','studio/optical_profile.py','studio/source_normalization.py','studio/native_gates.py','world/source_state_effects.py','world/source_proof.py','world/source_fixed_support.py','render/prop_render_work.py','studio/manifest.py','studio/signer.py','finish/production_cel_worker.py','finish/production_cels.py'])},
 'finite-fracture-candidate':{'finite-fracture':(FFR.gate,['world/finite_fracture.py','world/source_state_effects.py','world/source_proof.py','world/background_plan.py','gates/articulated_collision.py','studio/manifest.py','studio/signer.py'])},
 'department-work-roster':{'department-roster':(department_roster_gate,['studio/department_work_roster_record.py','studio/department_work_roster.py','series/scene_asset_source.py','plan/story_scene_asset_binding.py','plan/story_scene_jobs.py','motion/stage.py','motion/grounded_turn.py','motion/posture_stage.py','plan/schema.py','studio/production_contract.py','studio/department_graph.py','studio/production_desk.py','studio/source_normalization.py','studio/plan_compilation.py','plan/story_scene_join_record.py','studio/manifest.py','studio/signer.py'])},
 'grounded-turn-proof':{'grounded-turn':(GTR.gate,['motion/grounded_turn_record.py','motion/grounded_turn.py','motion/stage.py','motion/solve.py','motion/worker.py','gates/support.py','gates/foot_clearance.py','gates/temporal.py','gates/grasp.py'])},
 'terminal-route-proposal':{'terminal-proposal':(TR.proposal_gate,['motion/terminal_route.py','motion/terminal_proposal.py','motion/terminal_phase.py','motion/terminal_footfall.py','motion/terminal_balance.py','motion/worker.py','motion/solve.py','motion/stage.py','gates/support.py','gates/foot_clearance.py','gates/temporal.py','gates/grasp.py'])},
 'terminal-route-proof':{'terminal-proof':(TR.proof_gate,['motion/terminal_route.py','motion/terminal_proposal.py','motion/terminal_phase.py','motion/terminal_footfall.py','motion/terminal_balance.py','motion/worker.py','motion/solve.py','motion/stage.py','gates/support.py','gates/foot_clearance.py','gates/temporal.py','gates/grasp.py'])},
 'typed-story-scene-assembly':{'typed-story-scenes':(TSA.gate,['plan/story_scene_record.py','plan/story_scene_assembly.py','plan/source_location_state.py','world/source_state_effects.py','plan/planner.py','plan/readings.py','plan/schema.py','studio/source_normalization.py','studio/plan_compilation.py','studio/manifest.py','studio/signer.py'])},
 **{k:{g:(OPAV.gate,['film/ordinary_prop_playback.py','film/ordinary_prop_master.py','finish/sound_master.py','finish/local_sfx_package.py','finish/local_sfx_mix.py','film/mux_worker.py','render/ordinary_prop_scene_bridge.py','studio/role_output.py','render/ordinary_prop_visual_story_review.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])} for k,g in OPAV.GATES.items()},
 **{k:{g:(OPM.gate,['film/ordinary_prop_master.py','film/ordinary_prop_visual_video.py','film/visual_video.py','studio/role_output.py','film/optical_master.py','film/mux_coordinator.py','film/mux_worker.py','film/final_on_record.py','film/local_sound_mux.py','render/ordinary_prop_scene_bridge.py','render/ordinary_prop_visual_story_review.py','studio/prop_codec_registry.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])} for k,g in ((OPM.INTENT,OPM.INTENT_GATE),(OPM.MASTER,OPM.MASTER_GATE),(OPM.DECODED,OPM.DECODE_GATE))},
 **{k:{g:(OVS.gate,['render/ordinary_prop_visual_story_review.py','render/ordinary_prop_scene_bridge.py','studio/role_output.py','render/ordinary_prop_actor_semantics.py','film/semantic_on_record.py','film/ordinary_prop_visual_video.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])} for k,g in ((OVS.JOB,'visual-story-jobs'),(OVS.REVIEW,'visual-story-review'))},
 **{k:{g:(whole_prop_scene_gate,['render/ordinary_prop_scene_bridge.py','studio/role_output.py','render/ordinary_prop_visual_story_review.py','render/ordinary_prop_actor_semantics.py','render/ordinary_prop_scene_media.py','render/ordinary_prop_amodal.py','render/ordinary_prop_runtime.py','render/native_render_acquisition.py','render/native_layer_provenance.py','render/native_nonactor_observation.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])} for k,g in (('ordinary-prop-scene-frame-acquisition','scene-acquisition'),('ordinary-prop-scene-frame-proof','scene-frame'),('ordinary-prop-rendered','scene-rendered'))},
 'ordinary-prop-visual-video':{'delivered':(prop_visual_video_gate,['film/ordinary_prop_visual_video.py','film/visual_video.py','studio/role_output.py','film/mux_worker.py','render/ordinary_prop_scene_bridge.py','render/ordinary_prop_amodal.py','render/ordinary_prop_runtime.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])},
 'source-performance-requirements':{'source-performance':(source_performance_gate,['motion/source_performance.py','motion/narrator_disposition.py','motion/stage.py','motion/place_scope.py','motion/performance.py','plan/schema.py','plan/planner.py','plan/story.py','studio/source_normalization.py','studio/plan_compilation.py','finish/speech_performance.py','narration/source_review.py','gates/rendered.py','studio/manifest.py','finish/production_cels.py','finish/production_cel_worker.py'])},
 'source-performance-treatment':{'source-treatment':(source_performance_gate,['motion/source_performance.py','motion/narrator_disposition.py','motion/stage.py','motion/place_scope.py','motion/performance.py','plan/schema.py','plan/planner.py','plan/story.py','studio/source_normalization.py','studio/plan_compilation.py','finish/speech_performance.py','narration/source_review.py','gates/rendered.py','studio/manifest.py','finish/production_cels.py','finish/production_cel_worker.py'])},
 'native-obligation-intent':{'native-obligations':(native_obligation_gate,['studio/native_obligation_intent.py','studio/obligations.py','finish/xsheet.py','finish/layerplan.py','finish/soundplan.py','grey3d/motion3_clock.py','studio/manifest.py','studio/signer.py'])},
 'native-prop-contact-force-proof':{'contact-force':(native_prop_contact_force_gate,['world/native_prop_contact_force.py','world/prop_production.py','world/prop_calibration.py','world/prop_continuity.py','motion/rectangular_props.py','gates/support.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])},
 **{k:{'prop-amodal':(ordinary_prop_amodal_gate,['render/ordinary_prop_amodal.py','world/native_prop_contact_force.py','world/prop_calibration.py','render/ordinary_prop_readback.py','render/ordinary_prop_proof.py','render/ordinary_prop_runtime.py','render/prop_raster_requests.py','render/native_render_acquisition.py','world/environment_art_returns.py','studio/observer.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])} for k in ('ordinary-prop-amodal-capability','ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete')},
 'ordinary-prop-scene':{'prop-scene':(ordinary_prop_proof_gate,['render/ordinary_prop_proof.py','render/ordinary_prop_ledger.py','render/ordinary_prop_raster.py','render/prop_raster_requests.py','render/bloodshot_scene.py','studio/media_authority.py','studio/manifest.py'])},
 'ordinary-prop-backend':{'prop-backend':(ordinary_prop_runtime_gate,['render/ordinary_prop_runtime.py','render/ordinary_prop_proof.py','render/isolated_backend.py','render/backend_qualification.py','studio/media_authority.py','studio/signer.py','studio/manifest.py'])},
 'ordinary-prop-render-candidate':{'prop-candidate':(ordinary_prop_runtime_gate,['render/ordinary_prop_runtime.py','render/ordinary_prop_proof.py','render/ordinary_prop_ledger.py','render/isolated_backend.py','render/backend_qualification.py','render/worker.py','studio/media_authority.py','studio/manifest.py'])},
 'ordinary-prop-render-readback':{'prop-independent-readback':(ordinary_prop_proof_gate,['render/ordinary_prop_proof.py','render/ordinary_prop_readback.py','render/ordinary_prop_runtime.py','render/native_render_acquisition.py','studio/observer.py','studio/media_authority.py','studio/manifest.py'])},
 'ordinary-prop-ledger':{'prop-layer-ledger':(ordinary_prop_ledger_gate,['render/ordinary_prop_ledger.py','render/ordinary_prop_raster.py','render/prop_raster_requests.py','render/native_raster_worker.py','render/raster_provenance.py','render/bloodshot_scene.py','studio/media_authority.py','studio/manifest.py'])},
 'prop-raster-request-set':{'prop-raster-requests':(prop_raster_request_gate,['render/prop_raster_requests.py','render/prop_render_work.py','render/prop_layer_scope.py','render/request.py','render/raster_provenance.py','studio/media_authority.py','studio/manifest.py','assets/historical_character_archive.py'])},
 'prop-layer-scope':{'prop-layer-scope':(prop_layer_scope_gate,['render/prop_layer_scope.py','render/prop_render_work.py','world/prop_continuity.py','motion/rectangular_props.py','render/raster_provenance.py','render/request.py','finish/production_cels.py','studio/media_authority.py'])},
 'prop-render-work':{'prop-render-work':(prop_render_work_gate,['render/prop_render_work.py','world/prop_production.py','world/environment_art_returns.py','world/environment_art_jobs.py','render/raster_provenance.py','render/request.py','finish/production_cels.py','finish/production_cel_worker.py','assets/historical_character_archive.py','studio/media_authority.py','motion/stage.py','motion/place_scope.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','gates/motion_camera.py','finish/xsheet.py'])},
 CR.LEDGER:{'source-continuity':(CR.source,CONT_CODE)},
 CR.AUTHOR:{'continuity-authoring':(CR.author,CONT_CODE),'source-authority':(CAUTH.gate,CONT_CODE+['studio/signer.py','finish/production_cels.py','world/actor_state.py'])},
 CR.COMPILE:{'continuity-compile':(CR.compile_gate,CONT_CODE)},
 'component-art-observation':{'component-observation-data':(CSR.component_observation_gate,CCCODE)},
 'component-catalog-recipe':{'component-catalog-recipe':(CSR.component_recipe_gate,CCCODE)},
 'component-materialized':{'component-materialized':(CSR.component_materialized_gate,CCCODE)},
 'multiview-component-catalog':{'multiview-component-data':(CSR.component_multiview_gate,CCCODE)},
 'approved-multiview-asset-pack':{'approved-multiview-link':(CSR.component_link_gate,CCCODE)},
 RC.PROVIDER:{'rank-provider':(RC.provider_gate,RCCODE)},
 RC.CANDIDATE:{'rank-candidate-pixels':(RC.candidate_gate,RCCODE)},
 DRC.KIND:{'rank-ledger':(DRC.gate,DRCCODE)},
 DRC.RASTER:{'rank-raster':(DRC.rank_gate,DRCCODE)},
 LSP.PCM:{'pcm':(LSP.pcm_gate,LSPCODE)},
 LSP.REPORT:{'package':(LSP.report_gate,LSPCODE),'listening':(LSP.listening_gate,LSPCODE)},
 LSP.MASTER:{'master':(LSP.master_gate,LSPCODE)},
 'local-sfx-duck-intent':{'duck-intent':(duck_intent_gate,['finish/local_sfx_ducking.py','finish/sound_review_handoff.py','finish/reviewed_sound.py','finish/sound_assets.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/local_sfx_mix.py','finish/sound_master.py','finish/shot_plan.py','finish/speech_performance.py','finish/narrator_inputs.py','studio/media_authority.py','studio/manifest.py','studio/signer.py'])},
 LSM.KIND:{'mix-intent':(LSM.gate,['finish/sound_review_handoff.py','finish/local_sfx_mix.py','finish/reviewed_sound.py','finish/sound_assets.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','finish/sound_master.py','finish/sound_worker.py','studio/signer.py','studio/manifest.py'])},
 NOC.KIND:{'production-depth':(OMP.occlusion_gate,['studio/source_review_identity.py','render/optical_production.py',OMP.WORKER,OMW.WORKER,OMR.WORKER,'render/absent_actor_metric.py','finish/cel_independent_observer.py','finish/production_cel_delivery.py','assets/historical_character_archive.py','studio/media_authority.py','render/optical_review.py','studio/observer.py','render/environment_visual.py','render/native_occlusion_record.py']),'optical-metric-writer':(OMW.gate,[OMW.WORKER,OMR.WORKER,'render/absent_actor_metric.py','render/environment_visual.py','render/environment_recipe.py','render/native_occlusion_record.py']),'native-occlusion':(NOC.gate,NOCCODE)},
 NOC.COVER:{'independent-observer':(OMP.actor_gate,['studio/source_review_identity.py','render/optical_production.py',OMP.WORKER,OMW.WORKER,OMR.WORKER,'render/absent_actor_metric.py','finish/cel_independent_observer.py','finish/production_cel_delivery.py','assets/historical_character_archive.py','studio/media_authority.py','render/optical_review.py','studio/observer.py','render/environment_visual.py','render/native_occlusion_record.py']),'optical-metric-writer':(OMW.gate,[OMW.WORKER,OMR.WORKER,'render/absent_actor_metric.py','render/environment_visual.py','render/environment_recipe.py','render/native_occlusion_record.py']),'coverage-observation':(NOC.coverage_gate,NOCCODE)},
 NOC.DEPTH:{'independent-observer':(OMP.actor_gate,['studio/source_review_identity.py','render/optical_production.py',OMP.WORKER,OMW.WORKER,OMR.WORKER,'render/absent_actor_metric.py','finish/cel_independent_observer.py','finish/production_cel_delivery.py','assets/historical_character_archive.py','studio/media_authority.py','render/optical_review.py','studio/observer.py','render/environment_visual.py','render/native_occlusion_record.py']),'optical-metric-writer':(OMW.gate,[OMW.WORKER,OMR.WORKER,'render/absent_actor_metric.py','render/environment_visual.py','render/environment_recipe.py','render/native_occlusion_record.py']),'depth-observation':(NOC.depth_gate,NOCCODE)},
 SED.KIND:{'editorial':(SED.gate,['finish/sound_editorial.py','finish/mix_requirements.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','finish/soundplan.py','finish/sound_worker.py','world/wind_adapter.py','studio/source_normalization.py','grey3d/motion3_clock.py','studio/manifest.py']),'acoustic-review':(ACR.gate,['finish/novel_acoustic_work.py','finish/acoustic_review.py','finish/sound_editorial.py','finish/reviewed_sound.py','finish/sound_review_handoff.py','finish/sound_assets.py','studio/manifest.py'])},
 SAS.KIND:{'bindings':(SAS.gate,['finish/sound_assets.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','studio/manifest.py','grey3d/motion3_clock.py']),'rights-listening':(SAS.binding_rights_gate,['finish/sound_assets.py','finish/sound_editorial.py','studio/manifest.py','studio/signer.py','world/state_gate.py'])},
 'local-sfx-source':{'source':(SAS.source_gate,['finish/sound_assets.py','studio/manifest.py','world/state_gate.py']),'rights-listening':(SAS.source_review_gate,['finish/sound_assets.py','studio/manifest.py','studio/signer.py','world/state_gate.py'])},
 ND.KIND:{'narrator-disposition':(ND.gate,['motion/narrator_disposition.py','motion/layout.py','motion/place_scope.py','motion/rectangular_props.py','motion/stage.py','motion/locomotion_chain.py','finish/speech_performance.py','narration/source_review.py','studio/manifest.py','world/state_gate.py'])},
 MSR.KIND:{'mouth-source-requirements':(MSR.gate,['finish/mouth_source_requirements.py','finish/speech_performance.py','finish/performance_exposure.py','narration/source_review.py','finish/sound_master.py','studio/media_authority.py','assets/historical_character_archive.py','studio/manifest.py','studio/role_output.py','narration/align.py','narration/plan_timing.py','narration/timing_record.py'])},
 MCL.KIND:{'mouth-calibration':(MCL.gate,['finish/mouth_calibration.py','studio/art_terminal_verifier.py','finish/sound_master.py','studio/media_authority.py','assets/historical_character_archive.py']+CCCODE)},
 SMW.KIND:{'mouth-work':(SMW.gate,['finish/speech_mouth_work.py','finish/mouth_calibration.py','narration/source_review.py','finish/sound_master.py']+PERFCODE+CCCODE)},
 SPE.KIND:{'speech-performance':(SPE.gate,['finish/speech_performance.py','narration/source_review.py','narration/align.py','narration/timing_record.py','narration/plan_timing.py','plan/schema.py','studio/manifest.py','world/state_gate.py','finish/sound_master.py'])},
 PERFREC.EXPOSURE:{'performance-exposure':(PERFREC.exposure,PERFCODE)},
 PERFREC.WORK:{'performance-work-orders':(PERFREC.work,PERFCODE)},
 SN.SOURCE:{'normalize-source':(SN.source_gate,SNCODE)},
 SN.READING:{'normalize-reading':(SN.reading_gate,SNCODE)},
 RWO.KIND:{'reader-work-orders':(RWO.gate,SNCODE+['studio/reader_work_orders.py','plan/reader_launch.py','studio/reader_attestation.py'])},
 CHSC.SOURCE:{'scene-source-replay':(CHSC.source_gate,CHSCCODE)},
 CHSC.KIND:{'scene-assembly-replay':(CHSC.assembly_gate,CHSCCODE)},
 **{k:{'chapter-native-replay':(CHNR.gate,list(dict.fromkeys(['plan/chapter_native_record.py','plan/chapter_scene_native.py','motion/layout.py','motion/place_scope.py','motion/rectangular_props.py','motion/stage.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/camera.py','series/research_record.py']+CHSCCODE)))} for k in CHNR.MODES},
 **{k:{'chapter-scene-world-replay':(CWR.gate,list(dict.fromkeys(['world/chapter_scene_world_record.py','world/chapter_scene_world.py','world/continuity_directives.py','motion/source_transition.py','world/plan_world.py','world/actor_state.py','world/visibility_worker.py','world/motion3_air.py','finish/shot_plan.py','plan/chapter_native_record.py','plan/chapter_scene_native.py','motion/layout.py','motion/place_scope.py','motion/rectangular_props.py','motion/stage.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/camera.py']+CHSCCODE)))} for k in CWR.MODES},
 CHC.KIND:{'chapter-coverage-replay':(CHC.gate,list(dict.fromkeys(['series/chapter_coverage_record.py','series/research_record.py','series/catalog.py','plan/coverage.py']+CHSCCODE)))},
 'design-art-job-set':{'design-art-jobs':(CSR.design_art_gate,[PRA.WORKER,'assets/scene_performance_work.py','assets/design_review_identity.py','world/native_environment_intent.py','assets/design_dispatch.py','assets/component_jobs.py','finish/mouth_source_requirements.py','assets/design_adoption.py','assets/design_jobs.py','assets/original_authoring.py','series/original_source_record.py','assets/design_job_worker.py','finish/art_authority_shape.py','studio/source_routes.py']+PRODUCTIONCEL+SNCODE)},
 'design-art-candidate-set':{'design-candidate':(CSR.design_candidate_gate,[PRA.WORKER,'assets/design_dispatch.py','assets/design_returns.py','assets/component_jobs.py','finish/mouth_source_requirements.py','finish/art_authority_shape.py','studio/source_routes.py']+PRODUCTIONCEL+CSRCODE)},
 'design-art-return-bytes':{'design-return-source':(CSR.design_return_source_gate,[PRA.WORKER,'assets/design_dispatch.py','assets/design_returns.py','studio/source_routes.py']+PRODUCTIONCEL+CSRCODE)},
 'design-art-raw':{'raw-provenance':(CSR.design_raw_gate,[PRA.WORKER,'assets/design_dispatch.py','assets/design_returns.py','studio/source_routes.py']+PRODUCTIONCEL+CSRCODE)},
 'design-art-candidate-pack':{'design-candidate-pack':(CSR.design_candidate_pack_gate,[PRA.WORKER,'assets/design_dispatch.py','assets/design_returns.py','studio/source_routes.py']+PRODUCTIONCEL+CSRCODE)},
 EFP.INTENT:{'light-intent':(EFP.intent_gate,EFPCODE)},
 NLA_LIGHT.REQUEST:{'light-authoring-request':(NLA_LIGHT.gate,EFPCODE+['render/native_light_authoring.py','world/native_layout_authoring.py','world/background_contracts.py','studio/art_terminal_verifier.py','studio/manifest.py','studio/signer.py'])},
 EFP.LIGHT:{'light-design':(EFP.light_gate,EFPCODE+['render/native_light_authoring.py','render/environment_light_calibration.py','render/native_light_authoring.py']),'physical-light':(ELC.gate,EFPCODE+['render/environment_light_calibration.py','render/optical_physical_light.py','render/environment_rank_layers.py','world/background_plan.py','studio/source_review_identity.py'])},
 NEG.INTENT:{'effect-style-intent':(NEG.intent_gate,NEGCODE)},
 NEG.STYLE:{'effect-style':(NEG.style_gate,NEGCODE)},
 OSP.INTENT:{'optical-pixel-review-intent':(OSP.intent_gate,OSPCODE)},
 OSP.REVIEW:{'independent-optical-pixel-review':(OSP.review_gate,OSPCODE)},
 OM.INTENT:{'optical-master-intent':(OM.intent_gate,['film/optical_master.py','film/mux_worker.py','film/final_on_record.py','finish/sound_master.py','finish/shot_plan.py','motion/worker.py','film/local_sound_mux.py','finish/local_sfx_package.py','finish/sound_waveform_qc.py']+OSPCODE)},
 OPART.INTENT:{'optical-part-input':(OPART.input_gate,['render/optical_parts.py']+OSPCODE)},
 OPART.DELIVERY:{'optical-part-input':(OPART.input_gate,['render/optical_parts.py']+OSPCODE)},
 OPART.MASK:{'optical-mask-copy':(OPART.mask_gate,['render/optical_parts.py']+OSPCODE)},
 AUX.INTENT:{'optical-empty-plate-input':(AUX.input_gate,['render/optical_auxiliary.py']+OSPCODE)},
 OPART.PLATE:{'optical-empty-plate-proof':(AUX.gate,['render/optical_auxiliary.py','render/optical_parts.py','film/visual_video.py','studio/role_output.py']+OSPCODE)},
 OPART.VIDEO:{'optical-visual-video':(AUX.gate,['render/optical_auxiliary.py','film/visual_video.py','studio/role_output.py']+OSPCODE)},
 OPART.KIND:{'optical-part-scope':(OPART.scope_gate,['render/optical_parts.py','render/optical_review.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','gates/rendered.py']+OSPCODE),'optical-rnd':(OPART.rnd_gate,['render/optical_parts.py','gates/rendered.py','gates/body_topology.py','finish/cel_on_record.py','gates/bodies.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','studio/observer.py']+OSPCODE)},
 OR.INTENT:{'optical-review-intent':(OR.intent_gate,['render/optical_review.py']+OSPCODE)},
 OR.REVIEW:{'independent-optical-production-review':(OR.review_gate,['render/optical_review.py','render/optical_qualification.py','render/optical_production.py']+OSPCODE)},
 OMC.KIND:{'optical-mouth-coverage':(OMC.gate,['finish/adopted_performance.py','finish/cel_on_record.py','finish/optical_mouth.py','finish/optical_face_hand.py','finish/mouth_frame_proof.py','finish/mouth_coverage.py','finish/mouth_calibration.py','finish/speech_performance.py','finish/performance_exposure.py','finish/production_cels.py','render/optical_parts.py','render/optical_review.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','studio/media_authority.py','studio/art_terminal_verifier.py','assets/historical_character_archive.py','character/skeleton.py','grey3d/motion3_clock.py','narration/source_review.py','studio/manifest.py']+OSPCODE)},
 OFH.KIND:{'optical-face-hand-coverage':(OFH.gate,['finish/adopted_performance.py','finish/cel_on_record.py','finish/optical_face_hand.py','finish/face_hand_proof.py','finish/mouth_frame_proof.py','finish/production_cels.py','render/optical_parts.py','render/optical_review.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','render/native_render_assets.py','studio/role_output.py','studio/media_authority.py','studio/art_terminal_verifier.py','assets/historical_character_archive.py','character/skeleton.py','character/sheet.py','grey3d/motion3_clock.py','narration/source_review.py','studio/manifest.py','gates/rendered.py']+OSPCODE)},
 OR.ADMISSION:{'optical-mux-input':(OR.admission_gate,['finish/adopted_performance.py','finish/cel_on_record.py','finish/optical_mouth.py','finish/optical_face_hand.py','finish/face_hand_proof.py','render/optical_review.py','render/optical_qualification.py','render/optical_production.py']+OSPCODE)},
 OP.DELIVERY:{'optical-input':(OP.input_gate,['render/optical_production.py']+OSPCODE)},
 OP.INTENT:{'optical-input':(OP.input_gate,['render/optical_production.py']+OSPCODE)},
 OP.BACKEND:{'optical-input':(OP.input_gate,['render/optical_production.py']+OSPCODE)},
 OP.RAW:{'optical-raw-copy':(OP.raw_gate,['render/optical_production.py','world/source_proof.py','world/approved_native_state_join.py']+OSPCODE)},
 OP.SOURCE:{'independent-optical-production-source':(OP.source_gate,[FR.WORKER,'studio/source_review_identity.py','render/optical_production.py','world/source_proof.py','world/approved_native_state_join.py','render/optical_qualification.py']+OSPCODE)},
 OP.EXECUTION:{'independent-optical-production-execution':(OP.execution_gate,['studio/source_review_identity.py','render/optical_production.py','render/optical_qualification.py']+OSPCODE)},
 OQ.KIND:{'optical-qualification':(OQ.gate,['render/optical_qualification.py','film/semantic_on_record.py','film/semantic_manual_review.py','studio/signer.py','studio/manifest.py','studio/policy.py','plan/continuity_obligations.py','film/semantic_frame_scope.py']+OSPCODE)},
 OC.BACKEND:{'optical-backend-intent':(OC.backend_gate,['render/optical_candidate.py']+OSPCODE)},
 OC.KIND:{'optical-candidate-execution':(OC.gate,['render/optical_candidate.py']+OSPCODE)},
 OSP.KIND:{'optical-successor-provider':(OSP.gate,OSPCODE)},
 NCR.KIND:{'native-optical-raster':(NCR.gate,NCRCODE)},
 NOP.INTENT:{'optical-observation-intent':(NOP.intent_gate,NOPCODE)},
 NOP.STYLE:{'independent-optical-style':(NOP.style_gate,NOPCODE)},
 NOP.RECEIVER:{'independent-optical-receiver':(NOP.receiver_gate,NOPCODE)},
 NOR.KIND:{'native-optical-recipe':(NOR.gate,NORCODE)},
 NEG.KIND:{'effect-geometry':(NEG.gate,NEGCODE)},
 NEW.KIND:{'native-effect-work':(NEW.gate,NEWCODE),'source-material':(NEM.gate,NEWCODE+WSPCODE+[NEM.WORKER])},
 ASG.KIND:{'actor-shadow-geometry':(ASG.gate,ASGCODE)},
 ERC.RASTER:{'environment-rank-raster':(ERC.raster_gate,ERCCODE)},
 ERC.LEDGER:{'environment-rank-ledger':(ERC.gate,ERCCODE)},
 ERL.KIND:{'environment-rank-layers':(ERL.gate,ERLCODE)},
 ERL.RECEIVER:{'shadow-receiver-design':(ERL.receiver_gate,ERLCODE)},
 EFP.KIND:{'environment-frame-plan':(EFP.gate,EFPCODE)},
 EV.RAW_KIND:{'source-art':(OMP.raw_visual,['studio/source_review_identity.py','render/optical_production.py',OMP.WORKER,OMW.WORKER,OMR.WORKER,'assets/historical_character_archive.py','studio/media_authority.py','render/optical_review.py','studio/observer.py','render/prop_raster_requests.py','render/prop_render_work.py','render/prop_layer_scope.py','render/environment_visual.py','render/native_occlusion_record.py']),'optical-metric-writer':(OMW.gate,[OMW.WORKER,OMR.WORKER,'render/prop_raster_requests.py','render/prop_render_work.py','render/prop_layer_scope.py','render/environment_visual.py','render/environment_recipe.py','render/native_occlusion_record.py'])},
 EV.OBS_KIND:{'independent-depth':(OMP.environment_depth,['studio/source_review_identity.py','render/optical_production.py',OMP.WORKER,OMW.WORKER,OMR.WORKER,'assets/historical_character_archive.py','studio/media_authority.py','render/optical_review.py','studio/observer.py','render/prop_raster_requests.py','render/prop_render_work.py','render/prop_layer_scope.py','render/environment_visual.py','render/native_occlusion_record.py']),'optical-metric-writer':(OMW.gate,[OMW.WORKER,OMR.WORKER,'render/prop_raster_requests.py','render/prop_render_work.py','render/prop_layer_scope.py','render/environment_visual.py','render/environment_recipe.py','render/native_occlusion_record.py'])},
 SSV.INTENT:{'source-shadow-input':(SSV.input_gate,[SSV.WORKER])},
 SSV.KIND:{'independent-shadow-visibility':(SSV.gate,['studio/source_review_identity.py','render/optical_production.py',SSV.WORKER,OPL.WORKER,OMP.WORKER,'render/ordinary_auxiliary.py'])},
 OCRFQ.KIND:{'calibrated-reference-request':(OCRFQ.gate,[OCRFQ.WORKER,OMP.WORKER,OCVQ.WORKER,OCRQ.WORKER,OCA.WORKER,'render/native_environment_package.py','render/native_raster_worker.py','render/native_raster_plan.py','render/optical_qualification.py','render/depth_rank_consumer.py','world/background_plan.py','world/background_gate.py','world/native_layout_authoring.py','finish/cel_visual_review.py','finish/production_cels.py','finish/production_cel_worker.py','studio/art_terminal_verifier.py','studio/manifest.py','studio/signer.py','studio/source_review_identity.py'])},
 OCVQ.KIND:{'calibrated-view-request':(OCVQ.gate,[OCVQ.WORKER,OCRQ.WORKER,OCA.WORKER,'render/native_environment_package.py','render/native_raster_worker.py','render/native_raster_plan.py','render/optical_qualification.py','render/depth_rank_consumer.py','world/background_plan.py','world/background_gate.py','world/native_layout_authoring.py','finish/cel_visual_review.py','finish/production_cels.py','finish/production_cel_worker.py','studio/art_terminal_verifier.py','studio/manifest.py','studio/signer.py','studio/source_review_identity.py'])},
 OCRQ.KIND:{'calibrated-camera-request':(OCRQ.gate,[OCRQ.WORKER,OCA.WORKER,'render/native_environment_package.py','render/native_raster_worker.py','render/native_raster_plan.py','render/optical_qualification.py','render/depth_rank_consumer.py','world/background_plan.py','world/background_gate.py','world/native_layout_authoring.py','finish/cel_visual_review.py','finish/production_cels.py','finish/production_cel_worker.py','studio/art_terminal_verifier.py','studio/manifest.py','studio/signer.py','studio/source_review_identity.py'])},
 FR.KIND:{'frame-attestation-request':(FR.gate,[FR.WORKER,'render/optical_production.py','render/optical_qualification.py','render/optical_physical_light.py','render/depth_rank_consumer.py','render/native_raster_worker.py','world/source_proof.py','world/approved_native_state_join.py','world/native_layout_authoring.py','studio/art_terminal_verifier.py','studio/role_output.py','studio/manifest.py','studio/signer.py','finish/production_cels.py','finish/production_cel_worker.py','studio/source_review_identity.py']+OSPCODE)},
 OMR.KIND:{'metric-request':(OMR.gate,[OMR.WORKER,OMW.WORKER,'render/native_environment_package.py','render/environment_visual.py','render/native_occlusion_record.py','world/native_layout_authoring.py','studio/art_terminal_verifier.py','studio/role_output.py','studio/manifest.py','studio/signer.py','finish/production_cels.py'])},
 OLR.KIND:{'physical-light-request':(OLR.gate,[OLR.WORKER,OPL.WORKER,'render/native_light_authoring.py','render/environment_frame_plan.py','world/native_layout_authoring.py','studio/art_terminal_verifier.py','studio/manifest.py','studio/signer.py',OCA.WORKER,OMP.WORKER])},
 OPL.INTENT:{'physical-light-input':(OPL.input_gate,[OPL.WORKER])},
 OPL.KIND:{'independent-physical-light':(OPL.gate,['studio/source_review_identity.py','render/optical_production.py',OPL.WORKER,OLR.WORKER,OCA.WORKER,OMP.WORKER,'render/environment_frame_plan.py','render/environment_light_calibration.py'])},
 OCA.JOB:{'calibrated-view-job':(OCA.gate,[OCRQ.WORKER,'studio/source_review_identity.py','render/optical_production.py',OCA.WORKER,OMP.WORKER,'render/environment_recipe.py','studio/observer.py'])},
 OCA.VIEW:{'calibrated-source-acquisition':(OCA.gate,[OCVQ.WORKER,OCRQ.WORKER,'studio/source_review_identity.py','render/optical_production.py',OCA.WORKER,OMP.WORKER,'render/optical_review.py','studio/observer.py'])},
 OCA.REF:{'calibrated-surface-proof':(OCA.gate,[OCRFQ.WORKER,OCVQ.WORKER,OCRQ.WORKER,'studio/source_review_identity.py','render/optical_production.py',OCA.WORKER,OMP.WORKER,'studio/observer.py'])},
 **{k:{'calibrated-source-input':(OCA.input_gate,['studio/source_review_identity.py','render/optical_production.py',OCA.WORKER,OMP.WORKER])} for k in OCA.GIVEN},
 OMW.INTENT:{'optical-metric-input':(OMW.input_gate,[OMW.WORKER])},
 ENV.KIND:{'production-visual':(OMP.source_visual,['studio/source_review_identity.py','render/optical_production.py',OMP.WORKER,OMW.WORKER,OMR.WORKER,'assets/historical_character_archive.py','studio/media_authority.py','render/optical_review.py','studio/observer.py','render/environment_visual.py','render/native_occlusion_record.py']),'optical-metric-writer':(OMW.gate,[OMW.WORKER,OMR.WORKER,'render/environment_visual.py','render/environment_recipe.py','render/native_occlusion_record.py']),'environment-source':(ENV.gate,ENVART+PRODUCTIONCEL+['render/native_environment_package.py','render/environment_recipe.py','render/request.py','world/background_contracts.py','world/background_plan.py','studio/manifest.py','gates/rendered.py'])},
 EV.KIND:{'production-visual':(OMP.environment_aggregate,['studio/source_review_identity.py','render/optical_production.py',OMP.WORKER,OMW.WORKER,OMR.WORKER,'assets/historical_character_archive.py','studio/media_authority.py','render/optical_review.py','studio/observer.py','render/environment_visual.py','render/native_occlusion_record.py']),'optical-metric-writer':(OMW.gate,[OMW.WORKER,OMR.WORKER,'render/environment_visual.py','render/environment_recipe.py','render/native_occlusion_record.py']),'environment-visual':(EV.gate,['assets/historical_character_archive.py','studio/media_authority.py','render/optical_metric_worker.py']+['render/environment_visual.py','render/environment_recipe.py','render/request.py','studio/observer.py','studio/manifest.py','gates/rendered.py'])},
 'original-design-intent':{'original-intent-data':(CSR.original_design_intent_gate,['assets/original_authoring.py','series/original_source_record.py','studio/source_routes.py','assets/design_jobs.py','studio/manifest.py','studio/signer.py']+PRODUCTIONCEL+SNCODE)},
 'original-story-source-record':{'source-context':(CSR.original_source_gate,['series/original_source_record.py','assets/design_jobs.py','studio/source_routes.py','studio/project_factory.py','studio/signer.py','studio/manifest.py']+SNCODE)},
 'character-design-observation':{'design-observation-data':(CSR.design_observation_gate,['assets/design_adoption.py','assets/design_jobs.py','assets/generated_design_observation.py','assets/design_returns.py','assets/design_dispatch.py','studio/source_routes.py']+PRODUCTIONCEL+PACK+CSRCODE)},
 'character-sheet-recipe':{'design-recipe':(CSR.design_recipe_gate,['assets/design_adoption.py','assets/design_jobs.py','assets/generated_design_observation.py','assets/design_returns.py','character/sheet.py','studio/source_routes.py']+PRODUCTIONCEL+PACK+CSRCODE)},
 'articulation-work-orders':{'articulation-work-orders':(CSR.articulation_orders_gate,['assets/rig_successors.py','studio/source_routes.py','character/articulation.py','character/skeleton.py']+PACK+CSRCODE)},
 'articulation-assembly-jobs':{'assembly-jobs':(CSR.articulation_assembly_jobs_gate,ARTPOSE+PACK+CSRCODE+['assets/design_dispatch.py','finish/speech_performance.py'])},
 'articulation-pose-evidence':{'pose-evidence':(CSR.articulation_pose_evidence_gate,ARTPOSE+PACK+CSRCODE)},
 **{k:{g:(CSR.articulation_amodal_intake_gate,ARTPOSE+PACK+CSRCODE)} for k,g in (('articulation-independent-amodal-source','amodal-intake-source'),('articulation-pose-amodal-mask','amodal-intake-mask'))},
 **{k:{g:(CSR.articulation_acquisition_gate,ARTPOSE+PACK+CSRCODE)} for k,g in (('articulation-observer-acquisition','acquisition'),('articulation-pose-visible-mask','visible-acquisition'),('articulation-observer-response-source','response-acquisition'))},
 **{k:{g:(CSR.articulation_observer_gate,ARTPOSE+PACK+CSRCODE)} for k,g in (('articulation-observer-job','observer-job'),('articulation-observer-return','observer-return'),('articulation-amodal-proof','amodal-proof'),('articulation-pose-observation','pose-observation'))},
 **{k:{g:(CSR.articulation_raster_gate,ARTPOSE+PACK+CSRCODE)} for k,g in (('articulation-component-calibration','calibration-data'),('articulation-pose-raster-plan','pose-raster-plan'),('articulation-pose-layer','pose-layer'),('articulation-pose-picture','pose-picture'),('articulation-renderer-mask','renderer-mask'))},
 **{kind:{'c2-metadata':(CSR.c2_metadata_gate,['assets/c2_metadata.py','studio/source_routes.py']+PACK+CSRCODE)} for kind in ('c2-design-draft','c2-design-set','c2-model-sheet','c2-sheet-unsigned')},
 'c2-sheet-signature':{'c2-sheet-signature':(CSR.c2_metadata_gate,['assets/c2_metadata.py','studio/source_routes.py']+PACK+CSRCODE)},
 'c2-unsigned-package':{'c2-package':(CSR.c2_package_gate,['assets/c2_package.py','studio/source_routes.py']+PACK+CSRCODE)},
 'design-view-materialized':{'view-materialized':(CSR.design_view_materialized_gate,['assets/design_view_materialization.py','assets/design_adoption.py','assets/design_returns.py','studio/media_authority.py','studio/source_routes.py']+PRODUCTIONCEL+ORIG+CSRCODE)},
 'candidate-design-adoption':{'design-adoption':(CSR.design_adoption_gate,['assets/design_adoption.py','assets/component_catalog.py','assets/design_returns.py','character/sheet.py','studio/source_routes.py']+PRODUCTIONCEL+PACK+CSRCODE)},
 'chapter-source-record':{'source-context':(CSR.csr_gate,CSRCODE)},
 'design-job-set':{'design-jobs':(CSR.design_gate,['assets/character_state_compatibility.py','assets/design_jobs.py','assets/original_authoring.py','series/original_source_record.py','assets/design_job_worker.py','finish/performance_exposure.py','studio/source_routes.py','assets/pack_gate.py','character/sheet.py','character/skeleton.py']+SNCODE)},
 BQ.KIND:{'runtime-qualification':(BQ.gate,BSCODE)},
 IB.EXE_KIND:{'source-record':(IB.executable_gate,BSCODE)},
 IB.KIND:{'backend':(IB.backend_gate,BSCODE)},
 'capability-preflight':{'inventory':(CAP.gate,['studio/capability_record.py','studio/capability_preflight.py','motion/action_envelope.py','motion/action_specialization.py','plan/source_location_state.py','motion/run_source.py','motion/handoff_source.py','motion/elevated_step.py','motion/posture_stage.py','motion/grounded_turn.py','motion/approved_native.py','motion/adaptive_support.py','world/source_fixed_support.py','motion/moving_respiration.py','studio/project_factory.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','motion/actions.py','motion/grounded_turn.py','world/source_state_effects.py'])},
 'semantic-review-job-set':{'semantic-jobs':(SJR.gate,['film/semantic_jobs_record.py','film/semantic_review_jobs.py','film/semantic_on_record.py','film/semantic_manual_review.py','studio/signer.py','studio/manifest.py','studio/policy.py','plan/continuity_obligations.py','film/semantic_frame_scope.py','studio/semantic_witness.py','studio/manifest.py']),'dispatch':(SJR.dispatch,['film/semantic_jobs_record.py','film/semantic_review_jobs.py','film/semantic_on_record.py','studio/semantic_witness.py','studio/art_terminal_verifier.py','studio/media_authority.py','studio/manifest.py'])},
 'narration-source-audio':{'source-audio':(NTR.audio_gate,['narration/timing_record.py','narration/align.py','world/state_gate.py','studio/manifest.py'])},
 NRW.KIND:{'reviewed-timing':(NRW.gate,['narration/source_review.py','narration/reviewed_coordinator.py','studio/native_chapter_coverage.py','series/approved_chapter_coverage.py','series/chapter_coverage_record.py','studio/plan_compilation.py','finish/speech_performance.py','narration/timing_record.py','narration/align.py','narration/plan_timing.py','world/source_state_effects.py','finish/sound_master.py','studio/manifest.py','plan/planner.py','world/state_gate.py'])},
 'narration-plan-timing':{'timing':(NTR.timing_gate,['narration/timing_record.py','narration/align.py','narration/plan_timing.py','plan/planner.py','world/state_gate.py','studio/manifest.py'])},
 **{k:{g:(CSR.historical_character_observation_gate,['assets/historical_character_observation.py','assets/historical_character_archive.py','assets/historical_character_readoption.py','assets/design_adoption.py','assets/component_jobs.py','finish/mouth_source_requirements.py','assets/component_catalog.py','studio/media_authority.py','studio/source_routes.py']+ARTPOSE+PACK+CSRCODE)} for k,g in (('historical-current-component-geometry','historical-component-geometry'),('historical-character-asset-observation','historical-observation-data'))},
 'historical-character-readoption-jobs':{'historical-readoption-jobs':(CSR.historical_character_readoption_gate,['assets/historical_character_readoption.py','assets/historical_character_archive.py','assets/design_jobs.py','studio/media_authority.py','studio/source_routes.py']+ARTPOSE+PACK+CSRCODE)},
 **{k:{g:(CSR.historical_character_archive_gate,['assets/historical_character_archive.py','assets/native_character_reuse.py','assets/articulation_pipeline.py','assets/design_jobs.py','studio/media_authority.py','series/source_text.py','studio/source_routes.py']+ARTPOSE+PACK+CSRCODE)} for k,g in (('historical-character-archive','historical-archive'),('historical-character-asset-candidate','historical-candidate'))},
 'native-character-reuse-proof':{'current-reuse':(CSR.native_character_reuse_gate,['assets/native_character_reuse.py','assets/historical_character_roles.py','assets/historical_character_observation.py','assets/historical_character_readoption.py','assets/historical_character_archive.py','assets/design_jobs.py','assets/design_adoption.py','assets/articulation_pipeline.py','studio/native_character_contract.py','series/chapter_source_record.py','studio/source_routes.py']+PACK+CSRCODE)},
 'navigation-proposal':{'proposal':(CSR.navigation_proposal_gate,['motion/navigation_record.py','motion/navigation_worker.py','motion/route_layout.py','motion/loaded_navigation.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/stage.py','motion/place_scope.py','motion/actions.py','world/prop_transport.py','motion/worker.py','plan/approach.py','gates/support.py','gates/foot_clearance.py','gates/grasp.py','gates/temporal.py','studio/source_routes.py','world/state_gate.py'])},
 IC.KIND:{IC.GATE:(IC.gate,['motion/layout_input_claims.py','motion/layout_approved.py','motion/layout_requirements.py','studio/source_normalization.py','studio/manifest.py','studio/signer.py'])},
 AAG.REVIEW:{'geometry-review':(AAG.gate,['motion/layout_approved.py','motion/layout_requirements_record.py','motion/layout_requirements.py','assets/design_jobs.py','assets/design_adoption.py','assets/design_dispatch.py','assets/historical_character_readoption.py','motion/layout_author.py','motion/adaptive_support.py','world/source_fixed_support.py','plan/approach.py','motion/layout_author_record.py','motion/layout.py','motion/place_scope.py','motion/rectangular_props.py','motion/worker.py','world/source_proof.py','studio/art_terminal_verifier.py','finish/production_cels.py','gates/bodies.py'])},
 AAG.CONSTRAINT:{'approved-constraints':(AAG.gate,['motion/layout_approved.py','motion/layout_requirements_record.py','motion/layout_requirements.py','assets/design_jobs.py','assets/design_adoption.py','assets/design_dispatch.py','assets/historical_character_readoption.py','motion/layout_author.py','motion/adaptive_support.py','world/source_fixed_support.py','plan/approach.py','motion/layout_author_record.py','motion/layout.py','motion/place_scope.py','motion/rectangular_props.py','motion/worker.py','world/source_proof.py','studio/art_terminal_verifier.py','finish/production_cels.py','gates/bodies.py'])},
 'adaptive-constraints':{'author':(LAR.gate,['motion/layout_author_record.py','motion/layout_author.py','motion/adaptive_support.py','world/source_fixed_support.py','plan/approach.py','motion/layout.py','motion/place_scope.py','motion/rectangular_props.py','motion/worker.py','world/state_gate.py','world/record_worker.py','studio/manifest.py'])},
 'native-raster-plan':{'native-raster-plan':(NRP.gate,['render/native_raster_plan.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py','finish/production_cels.py','finish/background_projection_preflight.py','render/request.py','gates/rendered.py']),'materialization':(NRP.materialization_gate,['render/native_raster_plan.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py','render/native_raster_worker.py','finish/semantic_raster_binding.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','render/ordinary_auxiliary.py','studio/manifest.py','studio/signer.py','gates/rendered.py'])},
 **{k:{'source-record':(PDR.source,PDRCODE)} for k in PDR.TOOL+PDR.EVIDENCE},
 **{k:{'document':(PDR.docs,PDRCODE)} for k in PDR.DOC},
 'world-source-evidence':{'source-evidence':(WSP.ledger_gate,WSPCODE)},
 'world-directives':{'source-proof':(CR.world_directives_source_proof,WSPCODE+CONT_CODE)},
 'plan':{'coverage':(LEG.coverage,LEGCODE),'frames':(LEG.frames,LEGCODE)},
 'sheet':{'sheet':(LEG.artifact,LEGCODE)},
 'cel':{'cel':(LEG.artifact,LEGCODE)},
 'plate':{'plate':(environment_plate_gate,LEGCODE+ENVART+PRODUCTIONCEL),'migration':(environment_return_gate,ENVART+PRODUCTIONCEL)},
 'supplied-background-frame-proof':{'supplied-background-frame-proof':(SBFP.gate,ENVART+PRODUCTIONCEL+['world/supplied_background_frame_proof.py','render/native_occlusion_record.py','render/environment_visual.py','render/optical_metric_proof.py','render/optical_qualification.py','render/optical_production.py','render/observed_render.py','render/proof_on_record.py'])},
 'supplied-background-projection-request':{'supplied-projection-request':(SBGP.gate,ENVART+PRODUCTIONCEL+['world/supplied_background_projection.py'])},
 'supplied-background-projection-candidate':{'supplied-projection-candidate':(SBGP.gate,ENVART+PRODUCTIONCEL+['world/supplied_background_projection.py','finish/background_projection_preflight.py','finish/background_raster.py'])},
 'supplied-background-projection-observation':{'supplied-projection-observation':(SBGP.gate,ENVART+PRODUCTIONCEL+['world/supplied_background_projection.py','finish/background_projection_preflight.py','finish/background_raster.py'])},
 'supplied-background-source-observation':{'supplied-background-observation':(SBGA.media_gate,ENVART+PRODUCTIONCEL+['world/supplied_background_adoption.py'])},
 'supplied-background-adoption':{'supplied-background-adoption':(SBGA.media_gate,ENVART+PRODUCTIONCEL+['world/supplied_background_adoption.py'])},
 'supplied-background-source':{'supplied-background-source':(SBGA.source_gate,['world/supplied_background_adoption.py','studio/manifest.py'])},
 'supplied-background-adoption-request':{'supplied-background-request':(SBGA.request_gate,['world/supplied_background_adoption.py','world/environment_art_jobs.py','studio/manifest.py'])},
 'background-layout-authoring-request':{'layout-authoring-request':(native_layout_author_gate,ENVART+PRODUCTIONCEL)},
 'background-layout-authoring-result':{'layout-authoring-result':(native_layout_author_gate,ENVART+PRODUCTIONCEL)},
 'environment-art-intent-request':{'environment-intent-request':(native_environment_intent_gate,ENVART+PRODUCTIONCEL)},
 'environment-art-dispatch-intent':{'environment-intent-result':(native_environment_intent_gate,ENVART+PRODUCTIONCEL)},
 'environment-art-work-orders':{'environment-art-jobs':(environment_jobs_gate,ENVART+PRODUCTIONCEL)},
 'environment-art-observation':{'environment-art-observation':(environment_return_gate,ENVART+PRODUCTIONCEL)},
 'environment-prop-rgba':{'source-art':(environment_return_gate,ENVART+PRODUCTIONCEL)},
 'sound':{'sound':(LEG.artifact,LEGCODE)},
 'plan-2':{'plan':(CSR.plan_gate,NATIVE+['plan/schema.py','plan/story.py','plan/continuity_obligations.py','narration/timing_record.py','narration/align.py','narration/plan_timing.py','narration/source_review.py','narration/reviewed_coordinator.py','studio/native_chapter_coverage.py','series/approved_chapter_coverage.py','series/chapter_coverage_record.py','studio/plan_compilation.py','finish/speech_performance.py','world/source_state_effects.py','finish/sound_master.py']+CSRCODE+SNCODE)},
 **{k:{'metric-source':(MR.gate,NATIVE+['motion/layout_requirements_record.py','motion/layout_input_claims.py','motion/layout_requirements.py','motion/layout_approved.py','motion/layout_author.py','motion/layout.py','motion/place_scope.py','assets/design_jobs.py','assets/design_adoption.py','studio/manifest.py','studio/signer.py'])} for k in MR.MODES},
 'metric-layout':{'layout':(NG.layout,NATIVE+['motion/stage.py','motion/locomotion_chain.py','motion/layout.py','motion/place_scope.py','motion/rectangular_props.py','motion/worker.py','character/skeleton.py','motion/layout_approved.py','motion/layout_requirements_record.py','motion/layout_requirements.py','assets/design_jobs.py','assets/design_adoption.py','assets/design_dispatch.py','assets/historical_character_readoption.py','motion/layout_author.py','motion/adaptive_support.py','world/source_fixed_support.py','plan/approach.py','motion/layout_author_record.py','world/source_proof.py','studio/art_terminal_verifier.py','finish/production_cels.py','gates/bodies.py'])},
 'stage':{'stage':(NG.stage,NATIVE+['motion/approved_native.py','world/swept_source_intent.py','world/swept_body_authority.py','world/swept_world_authority.py','world/swept_contact_authority.py','world/body_parcels.py','motion/grounded_jump_force.py','motion/grounded_jump_authority.py','motion/grounded_jump_motion.py','motion/grounded_jump.py','world/prop_calibration.py','motion/moving_respiration.py','motion/layout_approved.py','motion/layout_requirements_record.py','motion/layout_requirements.py','assets/design_jobs.py','assets/design_adoption.py','assets/design_dispatch.py','assets/historical_character_readoption.py','motion/layout_author.py','motion/adaptive_support.py','world/source_fixed_support.py','plan/approach.py','motion/layout_author_record.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','motion/actions.py','motion/grounded_turn.py','motion/living_continuity.py','plan/continuity_obligations.py','grey3d/motion3_clock.py','character/common.py','character/skeleton.py','finish/cel_on_record.py','finish/production_cel_worker.py','finish/production_cels.py','gates/bodies.py','gates/prop_transport_gate.py','gates/support.py','gates/swept_body.py','gates/swept_world_solids.py','gates/swept_world_support.py','gates/temporal.py','motion/__init__.py','motion/camera.py','motion/solve.py','motion/supported_posture.py','motion/worker.py','plan/actions.json','plan/schema.py','studio/art_terminal_verifier.py','studio/gateset.py','studio/manifest.py','studio/policy.py','studio/role_output.py','studio/signer.py','studio/source_review_identity.py','world/anatomical_segment_model_v1.json','world/background_gate.py','world/background_plan.py','world/environment_art_returns.py','world/geometry_roles.py','world/precipitation_coordinator.py','world/prop_continuity.py','world/prop_transport.py','world/record_worker.py'])},
 'camera':{'camera':(MCAM.gate,['gates/motion_camera.py','gates/rendered.py','grey3d/motion3_clock.py','studio/manifest.py','motion/camera.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','grey3d/motion3_coordinates.py','motion/actions.py','plan/continuity_obligations.py']+list(GTRF.required_code(GTRF.KIND)))},
 'wind-source':{'wind-source':(WW.gate,WINDCODE)},
 'wind-contract':{'wind-contract':(WW.gate,WINDCODE)},
 'wind-pin':{'wind-pin':(WW.gate,WINDCODE)},
 'wind-field':{'wind':(NG.wind,NATIVE+['world/air_model_qualification.py','world/approved_wind.py','world/approved_world_compile.py','world/source_proof.py','world/wind_adapter.py','world/motion3_air.py','grey3d/motion3_clock.py']),'physical-wind':(WPH.gate,['world/air_model_qualification.py','world/approved_wind.py','world/wind_physical.py','world/wind_adapter.py','world/motion3_air.py','studio/native_gates.py','grey3d/motion3_clock.py']),'source-proof':(WSP.gate,WSPCODE)},
 'actor-state-plan':{'plan':(NG.world_compile,WORLDPLAN),'source-proof':(WSP.gate,WSPCODE)},
 'air-spec':{'spec':(NG.world_compile,WORLDPLAN),'material-proof':(WSP.gate,WSPCODE)},
 'air-roster':{'roster':(NG.world_compile,WORLDPLAN),'material-proof':(WSP.gate,WSPCODE)},
 'world-compile':{'compile':(NG.world_compile,WORLDPLAN),'source-proof':(WSP.gate,WSPCODE)},
 'actor-visibility':{'visibility':(VIS.gate,['world/visibility_worker.py','world/state_gate.py','world/actor_state.py','gates/motion_camera.py','motion/worker.py','grey3d/motion3_clock.py'])},
 PPA.AUTH:{'author':(PPA.author_gate,['world/precipitation_coordinator.py','world/precipitation_record.py','world/precipitation.py','studio/source_normalization.py','world/record_worker.py','world/state_gate.py','plan/planner.py'])},
 PPE.KIND:{'exposure':(PPE.gate,['world/precipitation_exposure.py','world/precipitation_record.py','world/precipitation.py','world/record_worker.py','world/state_gate.py','world/visibility_worker.py','world/wind_adapter.py','world/motion3_air.py','grey3d/motion3_clock.py','plan/planner.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','character/skeleton.py'])},
 'precipitation-spec':{'spec':(PREC.spec_gate,['world/precipitation_coordinator.py','world/precipitation_record.py','world/precipitation.py','world/record_worker.py','world/state_gate.py','world/wind_adapter.py','world/motion3_air.py','grey3d/motion3_clock.py','plan/planner.py'])},
 'precipitation-tracks':{'transport':(PREC.tracks_gate,['world/precipitation_coordinator.py','world/precipitation_record.py','world/precipitation.py','world/record_worker.py','world/state_gate.py','world/wind_adapter.py','world/motion3_air.py','grey3d/motion3_clock.py','plan/planner.py'])},
 PCB.KIND:{'contact-budget':(PCB.gate,['world/precipitation_contact.py','world/precipitation.py','world/precipitation_exposure.py','world/precipitation_record.py','world/motion3_air.py','world/state_gate.py','world/record_worker.py','world/visibility_worker.py','world/wind_adapter.py','plan/planner.py'])},
 SAR.KIND:{'ambient-response':(SAR.gate,['world/source_ambient_response.py','world/source_state_effects.py','world/motion3_air.py','world/wind_adapter.py','world/record_worker.py','world/background_gate.py','plan/story.py','plan/planner.py','motion/worker.py'])},
 'source-state-effects':{'source-state-effects':(SSE.gate,['world/source_weather_evidence.py','world/precipitation_exposure.py','world/precipitation_record.py','world/source_state_effects.py','world/record_worker.py','plan/planner.py','plan/schema.py','plan/story.py','world/actor_state.py','world/motion3_air.py','world/background_gate.py']),'physical-execution':(NCP.physical_execution,CONT_CODE+['world/native_continuity_proof.py','world/source_state_effects.py','world/actor_state.py','world/motion3_air.py','world/background_gate.py','world/source_weather_evidence.py','world/precipitation_exposure.py','world/precipitation_record.py'])},
 'prop-continuity':{'prop-continuity':(PCW.gate,['world/prop_continuity.py','motion/rectangular_props.py','world/prop_continuity_scope.py','world/source_fixed_support.py','gates/motion_camera.py','world/record_worker.py','world/actor_state.py','world/motion3_air.py','world/background_gate.py','world/background_plan.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','plan/schema.py','character/skeleton.py'])},
 PPP.KIND:{'production':(PPP.gate,WSPCODE+ENVART+PRODUCTIONCEL+['world/prop_production.py','world/prop_continuity.py','motion/rectangular_props.py','world/prop_continuity_scope.py','world/source_fixed_support.py','world/prop_transport.py','gates/prop_transport_gate.py','gates/motion_camera.py','world/record_worker.py','world/actor_state.py','world/motion3_air.py','world/background_gate.py','world/background_plan.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','motion/worker.py','plan/schema.py','character/skeleton.py','character/common.py','studio/signer.py','studio/manifest.py'])},
 'actor-state-tracks':{'actors':(WG.actors,['world/state_gate.py','world/source_actor_state_scope.py','motion/source_transition.py','world/plan_world.py','world/actor_review_handoff.py','world/actor_performance.py','world/source_proof.py','studio/manifest.py','studio/signer.py','studio/source_review_identity.py','plan/continuity_obligations.py','plan/schema.py','plan/planner.py','world/continuity_record.py','world/actor_state.py','motion/living_continuity.py','world/motion3_air.py','world/visibility_worker.py','grey3d/motion3_clock.py']),'actor-art':(APERF.gate,['world/actor_performance.py','world/actor_review_handoff.py','studio/source_review_identity.py','studio/signer.py','world/state_gate.py','world/actor_state.py','world/visibility_worker.py','world/source_proof.py','grey3d/motion3_clock.py','plan/schema.py'])},
 'air-tracks':{'air':(WG.air,['world/air_model_qualification.py','world/state_gate.py','world/actor_state.py','world/motion3_air.py','grey3d/motion3_clock.py']),'physical-air':(AINV.gate,['world/air_model_qualification.py','world/air_invariants.py','world/state_gate.py','world/motion3_air.py','world/source_proof.py','grey3d/motion3_clock.py'])},
 'background-layout':{'layout':(BGC.layout,ENVART+PRODUCTIONCEL+['world/background_contracts.py','world/background_gate.py','world/background_plan.py','grey3d/motion3_clock.py','character/common.py']),'source-proof':(WSP.gate,WSPCODE+ENVART+PRODUCTIONCEL)},
 'background-plate-catalog':{'catalog':(BGC.catalog,ENVART+PRODUCTIONCEL+['world/background_gate.py','grey3d/motion3_clock.py','character/common.py']),'visual-art':(environment_catalog_visual_gate,ENVART+PRODUCTIONCEL)},
 'background-observation':{'background-observation':(native_bg_obs_gate,ENVART+PRODUCTIONCEL+['finish/background_observation.py','world/background_gate.py','world/background_plan.py','studio/signer.py']),'production-visual':(native_bg_source_gate,ENVART+PRODUCTIONCEL)},
 'background-projection-preflight':{'background-projection-preflight':(BPP.gate,['finish/background_projection_preflight.py','finish/background_observation.py','world/background_gate.py','world/background_plan.py','world/background_contracts.py','studio/manifest.py'])},
 'camera-intent':{'intent':(CAMI.gate,['motion/camera_intent_worker.py','motion/camera_intent.py','motion/stage.py','motion/place_scope.py','motion/locomotion_chain.py','motion/worker.py','world/source_state_effects.py','world/record_worker.py','world/state_gate.py','gates/motion_camera.py','grey3d/motion3_clock.py','plan/planner.py'])},
 'background-requests':{'background-plan':(native_bg_plan_gate,ENVART+PRODUCTIONCEL+['world/background_gate.py','world/background_plan.py','grey3d/motion3_clock.py','character/common.py']),'visual':(native_bg_source_gate,ENVART+PRODUCTIONCEL)},
 'sound-worker-pcm':{'sound-worker-pcm':(SW.pcm_gate,['finish/procedural_sound_source.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','world/record_worker.py','world/source_state_effects.py','finish/narrator_inputs.py','finish/sound_worker.py','finish/shot_plan.py','motion/worker.py','finish/sound_coordinator.py','finish/soundplan.py','gates/soundtrack.py','narration/align.py','grey3d/motion3_clock.py','world/wind_adapter.py','world/motion3_air.py'])},
 'sound-worker-report':{'sound-worker-report':(SW.gate,['finish/procedural_sound_source.py','finish/sound_master.py','studio/signer.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','world/record_worker.py','world/source_state_effects.py','finish/narrator_inputs.py','finish/sound_worker.py','finish/shot_plan.py','motion/worker.py','finish/sound_coordinator.py','finish/soundplan.py','gates/soundtrack.py','narration/align.py','grey3d/motion3_clock.py','world/wind_adapter.py','world/motion3_air.py']), 'listening':(SM.listening_gate,['finish/sound_worker.py','finish/procedural_sound_source.py','finish/sound_editorial.py','finish/sound_world_events.py','world/record_worker.py','world/source_state_effects.py','finish/narrator_inputs.py','finish/sound_master.py','finish/shot_plan.py','motion/worker.py','finish/sound_coordinator.py','narration/align.py','grey3d/motion3_clock.py','gates/rendered.py','studio/manifest.py','studio/signer.py'])},
 'sound-master':{'sound-master':(SM.gate,['finish/mix_requirements.py','finish/sound_worker.py','finish/procedural_sound_source.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','world/record_worker.py','world/source_state_effects.py','finish/narrator_inputs.py','finish/sound_master.py','finish/shot_plan.py','motion/worker.py','finish/sound_coordinator.py','narration/align.py','grey3d/motion3_clock.py','gates/rendered.py','studio/manifest.py','studio/signer.py'])},
 'asset-catalog':{'catalog':(PG.catalog,PACK)},
 'asset-pack':{'pack':(PG.gate,PACK),'visual-art':(PAV.gate,['assets/pack_visual_review.py']+PACK)},
 'cel-job-set':{'cel-jobs':(CEL.jobs_gate,CELCODE)},
 'cel-return-set':{'cel-returns':(CEL.returns_gate,CELCODE),'visual-art':(CVR.return_set,CELCODE+['finish/cel_visual_review.py','finish/cel_geometry_qc.py','finish/cel_join_qc.py'])},
 'cel-candidate':{'visual-art':(CVR.candidate,CELCODE+['finish/cel_visual_review.py','finish/cel_geometry_qc.py','finish/cel_join_qc.py'])},
 'art-execution-authorization':{'live-authority':(AEX.authorization_gate,PRODUCTIONCEL)},
 'provider-request':{'source-record':(PSR.request_gate,['studio/provider_source_record.py','studio/provider_guard.py','studio/manifest.py','assets/pack_gate.py','finish/art_dispatch.py'])},
 'provider-billing-record':{'source-record':(PSR.billing_gate,['studio/provider_source_record.py','finish/production_cels.py','studio/provider_guard.py','studio/manifest.py','assets/pack_gate.py','studio/run.py'])},
 'production-cel-job-set':{'cel-jobs':(PCR.jobs_gate,PRODUCTIONCEL)},
 'native-cel-observer-capability':{'cel-observer-capability':(cel_independent_observer_gate,CEL_OBSERVER_CODE)},
 'native-cel-picture-observation':{'cel-picture-observation':(cel_independent_observer_gate,CEL_OBSERVER_CODE+PRODUCTIONCEL)},
 'native-cel-sequence-observation':{'cel-sequence-observation':(cel_independent_observer_gate,CEL_OBSERVER_CODE+PRODUCTIONCEL)},
 'native-render-visible-mask':{'observer-delivery':(native_render_media_gate,NATIVE_RENDER_MEDIA_CODE)},
 'native-render-amodal-job':{'amodal-work-order':(native_render_media_gate,NATIVE_RENDER_MEDIA_CODE)},
 'native-render-amodal-mask':{'independent-amodal':(native_render_media_gate,NATIVE_RENDER_MEDIA_CODE)},
 'native-render-empty-plate':{'plate-replay':(native_render_media_gate,NATIVE_RENDER_MEDIA_CODE)},
 'production-art-raw':{'raw-delivery':(PCR.raw_gate,PRODUCTIONCEL),'live-delivery':(provider_cel_live_gate,PROVIDERLIVE+PRODUCTIONCEL)},
 'production-cel-delivery':{'delivery':(PCR.delivery_gate,PRODUCTIONCEL),'live-delivery':(provider_cel_live_gate,PROVIDERLIVE+PRODUCTIONCEL)},
 'provider-terminal-delivery-evidence':{'live-provider-content':(provider_live_gate,PROVIDERLIVE)},
 'provider-terminal-attestation':{'live-executor-attestation':(provider_live_gate,PROVIDERLIVE)},
 'provider-charge-attestation':{'live-provider-charge':(provider_live_gate,PROVIDERLIVE)},
 'production-cel':{'visual-art':(PCR.candidate_gate,PRODUCTIONCEL)},
 'production-cel-return-set':{'visual-art':(PCR.returns_gate,PRODUCTIONCEL)},
 'native-preview-plan':{'preview-plan':(BP.gate,['motion/blender_preview_worker.py','finish/native_guides.py','motion/rectangular_props.py','finish/cel_on_record.py','grey3d/motion3_clock.py','studio/manifest.py']),'visual':(PRV.plan_visual_gate,PREVIEW)},
 'native-preview-frame':{'identity':(PRV.frame_gate,PREVIEW)},
 'native-preview-proof':{'proof':(PRV.gate,PREVIEW)},
 PVT.RENDER:{'actual-renderer-execution':(PVX.execution_gate,PREVIEWTECH)},
 PVT.RGBA:{'actual-readback':(PVX.readback_gate,PREVIEWTECH)},PVT.LABEL:{'actual-readback':(PVX.readback_gate,PREVIEWTECH)},PVT.DEPTH:{'actual-readback':(PVX.readback_gate,PREVIEWTECH)},PVT.JOINTS:{'actual-readback':(PVX.readback_gate,PREVIEWTECH)},
 PVO.CAP:{'preview-observer-capability':(PVO.capability_gate,PREVIEWVISUAL)},PVO.JOB:{'preview-visual-job':(PVO.gate,PREVIEWVISUAL)},PVO.OBS:{'preview-visual-observation':(PVO.gate,PREVIEWVISUAL)},PVO.JUDGE:{'preview-visual-judgement':(PVO.gate,PREVIEWVISUAL)},
 PVT.BACKEND:{'backend-record':(PVT.backend_gate,PREVIEWTECH)},
 PVT.KIND:{'preview-technical-plan':(PVT.gate,PREVIEWTECH)},
 PVT.ALIGN:{'preview-alignment':(PVT.alignment_gate,PREVIEWTECH)},
 PVT.ACCEPT:{'preview-acceptance':(PVT.acceptance_gate,PREVIEWTECH)},
 'native-guide-numerical-record':{'native-guides':(NGUIDE.gate,['finish/native_guide_worker.py','finish/production_cels.py','finish/production_cel_worker.py','gates/bodies.py','finish/native_guides.py','motion/rectangular_props.py','finish/cel_on_record.py','world/background_plan.py','gates/motion_camera.py','finish/layerplan.py','finish/xsheet.py','assets/pack_gate.py'])},
 'native-guides':{'native-guides':(NGUIDE.gate,['finish/native_guide_worker.py','finish/production_cels.py','finish/production_cel_worker.py','gates/bodies.py','finish/native_guides.py','motion/rectangular_props.py','finish/cel_on_record.py','world/background_plan.py','gates/motion_camera.py','finish/layerplan.py','finish/xsheet.py','assets/pack_gate.py']),'renderer':(PRV.guide_renderer_gate,PREVIEW)},
 'shot-plan':{'shots':(SHOTS.gate,['finish/shot_plan.py','finish/mix_requirements.py','finish/speech_performance.py','narration/source_review.py','narration/timing_record.py','narration/plan_timing.py','motion/worker.py','grey3d/motion3_clock.py','narration/align.py','gates/rendered.py']+list(GTRF.required_code(GTRF.KIND)))},
 'xsheet':{'xsheet':(XS.gate,['finish/xsheet.py','finish/cel_performance_binding.py','finish/performance_exposure.py','plan/planner.py','plan/story.py','motion/worker.py','grey3d/motion3_clock.py','gates/rendered.py'])},
 'picture-plan':{'layerplan':(LP.gate,['finish/layerplan.py','finish/xsheet.py','grey3d/motion3_clock.py','gates/rendered.py'])},
 'sound-plan':{'soundplan':(SP.gate,['finish/soundplan.py','finish/mix_requirements.py','finish/xsheet.py','world/wind_adapter.py','world/motion3_air.py','grey3d/motion3_clock.py','gates/rendered.py'])},
 'renderrequest':{'request':(approved_render_request_gate,['render/request.py','render/request_production.py','world/native_background_coverage.py','world/environment_art_jobs.py','finish/production_cels.py','assets/pack.py','assets/pack_gate.py','assets/pack_visual_review.py','assets/original_provenance.py','assets/design_adoption.py','character/sheet.py','character/common.py','finish/cel_on_record.py','studio/signer.py','world/source_reaction_scope.py','studio/native_obligation_intent.py','motion/source_performance.py','series/approved_chapter_coverage.py','world/approved_native_state_join.py','world/prop_production.py','studio/manifest.py','studio/signer.py','gates/rendered.py'])},
 'renderresult':{'backend':(RB.gate,['render/backends.py','render/request.py','gates/rendered.py'])},
 'bloodshot-raster':{'bloodshot-raster':(BS.raster_gate,BLOOD+['studio/source_review_identity.py','render/raster_source_evidence.py','studio/media_authority.py','assets/historical_character_archive.py']),'raster-source-evidence':(NRS.gate,BLOOD+['studio/source_review_identity.py','render/raster_source_evidence.py','render/native_raster_worker.py','finish/semantic_raster_binding.py','render/native_raster_materialize.py','render/raster_provenance.py','finish/semantic_raster_binding.py','studio/media_authority.py','assets/historical_character_archive.py'])},
 'bloodshotlayers':{'bloodshot-pixels':(BS.gate,BLOOD+['studio/source_review_identity.py','render/raster_source_evidence.py','studio/media_authority.py','assets/historical_character_archive.py']),'raster-provenance':(RPV.gate,['studio/source_review_identity.py','render/raster_source_evidence.py','studio/media_authority.py','assets/historical_character_archive.py','render/ordinary_auxiliary.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py','render/bloodshot_layers.py','render/request.py','finish/cel_on_record.py','finish/cel_visual_review.py','finish/production_cels.py','finish/art_execution.py','studio/art_terminal_verifier.py','world/background_contracts.py','world/background_plan.py','studio/manifest.py','grey3d/motion3_clock.py','gates/rendered.py'])},
 'bloodshot-render-candidate':{'bloodshot-render-worker':(RW.gate,BLOOD+['render/worker.py','grey3d/motion3_clock.py','studio/manifest.py']),'isolated-execution':(BSC.gate,BSCODE),'render-proof':(RPO.gate,['render/proof_on_record.py','render/request.py','render/bloodshot_layers.py','finish/layerplan.py','finish/xsheet.py','grey3d/motion3_clock.py','studio/manifest.py','gates/rendered.py']),'render-raster-provenance':(RPV.candidate_gate,['studio/source_review_identity.py','render/raster_source_evidence.py','studio/media_authority.py','assets/historical_character_archive.py','render/ordinary_auxiliary.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py','render/bloodshot_layers.py','render/request.py','finish/cel_on_record.py','finish/cel_visual_review.py','finish/production_cels.py','finish/art_execution.py','studio/art_terminal_verifier.py','world/background_contracts.py','world/background_plan.py','studio/manifest.py','grey3d/motion3_clock.py','gates/rendered.py'])},
 'final-mux-intent':{'master-intent':(MUX.gate,['film/mux_worker.py','film/final_on_record.py','film/local_sound_mux.py','finish/local_sfx_package.py','finish/sound_waveform_qc.py','finish/local_sfx_mix.py','finish/sound_review_handoff.py','finish/reviewed_sound.py','finish/sound_assets.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','finish/narrator_inputs.py','finish/sound_master.py','finish/shot_plan.py','motion/worker.py','gates/timeline.py','gates/rendered.py','studio/manifest.py','grey3d/motion3_clock.py'])},
 'bake':{'source':(g_source,['grey3d/bake.py']),
         'joints':(lambda c:CK.tool('JNT',['joint_check.py',c.file],R/'grey3d'),['grey3d/joint_check.py']),
         'movement':(g_movement,['gates/movement.py','gates/rigcontract.py']),
         'camera':(g_camera,['grey3d/camera_gate.py','grey3d/cam.py']),
         'blocking':(g_blocking,['gates/blocking.py']),
         'contact':(lambda c:interaction_check.events(c.bake()['frames'],c.plan().SHOTS),['gates/interaction_check.py']),
         'timeline':(lambda c:timeline.check_plan(c.plan().SHOTS,c.bake()['fps'])+timeline.check_bake(c.bake(),c.plan().SHOTS),['gates/timeline.py']),
         'continuity':(lambda c:continuity.check(c.bake()['frames'],c.plan().SHOTS,c.bake()['fps']),['gates/continuity.py']),
         'actors':(lambda c:world_actors.check(c.bake(),c.plan()),['gates/world_actors.py']),
         'composition':(lambda c:composition.check(c.bake(),c.plan(),composition.load_records(c.root/c.project['records'] if c.project.get('records') else None)),['gates/composition.py'])},   # the panel records are the project's ("records": a folder); with none given every shot made from a panel is NEEDS REVIEW
 'world':{'world':(g_world,['world/qa.py','world/engine.py'])},
 'design':{'sheetdata':(g_sheetdata,['gates/rigcontract.py'])},
 'rig':{'rig':(g_rig,['gates/rigcontract.py'])},
 'rendered':{'rendered':(OBR.check_native,['gates/body_topology.py','finish/adopted_performance.py','finish/cel_on_record.py','finish/face_hand_coverage.py','finish/face_hand_proof.py','finish/mouth_coverage.py','finish/mouth_frame_proof.py','render/native_nonactor_observation.py','render/observed_render.py','film/visual_video.py','studio/role_output.py','studio/semantic_witness.py','studio/media_authority.py','gates/rendered.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','render/native_render_assets.py','render/native_render_media_worker.py','render/native_render_evidence.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py','render/bloodshot_layers.py','finish/xsheet.py','finish/layerplan.py','finish/exposure.py','gates/bodies.py','studio/observe.py','studio/observer.py'])},
 'character-sheet':{'character-sheet':(bodies.character_sheet,['character/sheet.py']+CHAR+ORIG)},
 'skeleton':{'skeleton':(bodies.skeleton,CHAR)},
 'articulation':{'articulation':(bodies.articulation,['character/articulation.py','character/assembly.py','character/sheet.py']+CHAR+ORIG+ARTPOSE+PACK+CSRCODE)},
 'motion':{'temporal':(bodies.g_temporal,['gates/temporal.py','gates/bodies.py']),      # the clock first: while TMP-01 does not pass, support and grasp are not asked (gates/bodies.py)
           'support':(bodies.g_support,['motion/foot_roll.py','character/skeleton.py','gates/support.py','gates/foot_clearance.py','gates/convex_solid.py','gates/prop_transport_gate.py','world/prop_transport.py','world/loaded_turn_transport.py','world/body_parcels.py','world/rigid_angular.py','motion/native_loaded_turn.py','motion/loaded_turn_author.py','gates/temporal.py','gates/bodies.py','world/prop_calibration.py','world/swept_source_intent.py','world/swept_body_authority.py','world/swept_world_authority.py','world/background_gate.py','plan/approach.py','plan/schema.py','studio/manifest.py','studio/signer.py','character/common.py','finish/cel_on_record.py']),
           'swept-world-solids':(SCA.world_gate,['world/swept_clearance_authority.py','world/swept_contact_authority.py','world/body_parcels.py','world/prop_calibration.py','motion/grounded_jump_force.py','world/swept_world_authority.py','world/swept_source_intent.py','world/swept_body_authority.py','studio/manifest.py','studio/signer.py','gates/swept_world_solids.py','gates/swept_world_support.py','gates/swept_body.py','gates/convex_solid.py','gates/temporal.py','gates/bodies.py','character/skeleton.py','motion/worker.py','grey3d/motion3_clock.py','character/common.py','finish/cel_on_record.py','finish/production_cel_worker.py','finish/production_cels.py','gates/prop_transport_gate.py','gates/rendered.py','gates/support.py','motion/__init__.py','motion/actions.py','motion/adaptive_support.py','motion/approved_native.py','motion/camera.py','motion/grounded_jump_authority.py','motion/grounded_jump_motion.py','motion/layout_approved.py','motion/moving_respiration.py','motion/solve.py','motion/stage.py','motion/supported_posture.py','plan/actions.json','plan/approach.py','plan/schema.py','studio/art_terminal_verifier.py','studio/gateset.py','studio/policy.py','studio/role_output.py','studio/source_review_identity.py','world/anatomical_segment_model_v1.json','world/background_gate.py','world/background_plan.py','world/environment_art_returns.py','world/geometry_roles.py','world/precipitation_coordinator.py','world/prop_continuity.py','world/prop_transport.py','world/record_worker.py','world/rigid_angular.py','world/source_fixed_support.py']),
           'swept-world-support':(SCA.body_gate,['world/swept_clearance_authority.py','world/swept_contact_authority.py','world/body_parcels.py','world/prop_calibration.py','motion/grounded_jump_force.py','world/swept_world_authority.py','world/swept_source_intent.py','world/swept_body_authority.py','studio/manifest.py','studio/signer.py','gates/swept_world_support.py','gates/swept_body.py','gates/convex_solid.py','gates/temporal.py','gates/bodies.py','character/skeleton.py','motion/worker.py','grey3d/motion3_clock.py','character/common.py','finish/cel_on_record.py','finish/production_cel_worker.py','finish/production_cels.py','gates/prop_transport_gate.py','gates/rendered.py','gates/support.py','gates/swept_world_solids.py','motion/__init__.py','motion/actions.py','motion/adaptive_support.py','motion/approved_native.py','motion/camera.py','motion/grounded_jump_authority.py','motion/grounded_jump_motion.py','motion/layout_approved.py','motion/moving_respiration.py','motion/solve.py','motion/stage.py','motion/supported_posture.py','plan/actions.json','plan/approach.py','plan/schema.py','studio/art_terminal_verifier.py','studio/gateset.py','studio/policy.py','studio/role_output.py','studio/source_review_identity.py','world/anatomical_segment_model_v1.json','world/background_gate.py','world/background_plan.py','world/environment_art_returns.py','world/geometry_roles.py','world/precipitation_coordinator.py','world/prop_continuity.py','world/prop_transport.py','world/record_worker.py','world/rigid_angular.py','world/source_fixed_support.py']),
           'swept-body':(SBA.authority_gate,['world/swept_source_intent.py','world/swept_body_authority.py','motion/layout_approved.py','finish/production_cels.py','finish/cel_on_record.py','studio/manifest.py','studio/signer.py','character/common.py','plan/schema.py','gates/swept_body.py','gates/bodies.py','gates/temporal.py','gates/articulated_collision.py','character/skeleton.py','motion/worker.py','grey3d/motion3_clock.py']),
           'grasp':(bodies.g_grasp,['gates/grasp.py','gates/temporal.py','gates/bodies.py','world/contact_wrench.py']),
           'export':(bodies.export,['gates/timeline.py','gates/bodies.py']),
           'bound':(bodies.bound,['gates/bodies.py','motion/approved_native.py','world/swept_source_intent.py','world/swept_body_authority.py','world/swept_world_authority.py','world/swept_contact_authority.py','world/body_parcels.py','motion/grounded_jump_force.py','motion/grounded_jump_authority.py','motion/grounded_jump_motion.py','motion/grounded_jump.py','world/prop_calibration.py','motion/moving_respiration.py','motion/layout_approved.py','motion/layout_requirements_record.py','motion/layout_requirements.py','assets/design_jobs.py','assets/design_adoption.py','assets/design_dispatch.py','assets/historical_character_readoption.py','motion/layout_author.py','motion/adaptive_support.py','world/source_fixed_support.py','plan/approach.py','motion/layout_author_record.py','motion/worker.py','motion/solve.py','motion/grounded_turn.py','motion/locomotion_chain.py','motion/rectangular_props.py','motion/stage.py','motion/place_scope.py','motion/actions.py','gates/temporal.py','gates/support.py','gates/foot_clearance.py','gates/grasp.py','world/anatomical_segment_model_v1.json','character/common.py','character/skeleton.py','finish/cel_on_record.py','finish/production_cel_worker.py','finish/production_cels.py','gates/prop_transport_gate.py','gates/rendered.py','gates/swept_body.py','gates/swept_world_solids.py','gates/swept_world_support.py','grey3d/motion3_clock.py','motion/__init__.py','motion/camera.py','motion/supported_posture.py','plan/actions.json','plan/schema.py','studio/art_terminal_verifier.py','studio/gateset.py','studio/manifest.py','studio/policy.py','studio/role_output.py','studio/signer.py','studio/source_review_identity.py','world/background_gate.py','world/background_plan.py','world/environment_art_returns.py','world/geometry_roles.py','world/precipitation_coordinator.py','world/prop_continuity.py','world/prop_transport.py','world/record_worker.py','world/rigid_angular.py'])},
 'drawings':{'assembly':(bodies.drawings,['character/assembly.py']+CHAR)},
 'art-records':{'actors':(art_on_record.gate,['finish/art_on_record.py','finish/art_actors.py','finish/guides.py','finish/fixture_art.py','grey3d/cam.py'])},
 OA.DESIGN:{'ordinary-auxiliary-design':(OA.design_gate,['render/ordinary_auxiliary.py'])},
 OA.RECIPE:{'ordinary-auxiliary-recipe':(OA.recipe_gate,['studio/source_review_identity.py','render/ordinary_auxiliary.py','render/native_raster_worker.py','finish/semantic_raster_binding.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/native_optical_recipe.py','render/actor_shadow.py','finish/native_effect_work.py','finish/native_effect_geometry.py','finish/planar_shadow.py','world/motion3_air.py','world/wind_worker.py','studio/media_authority.py','studio/signer.py'])},
 OA.PAINT:{'ordinary-auxiliary-paint':(OA.paint_gate,['studio/source_review_identity.py','render/ordinary_auxiliary.py','render/native_raster_worker.py','finish/semantic_raster_binding.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/native_optical_recipe.py','render/actor_shadow.py','finish/native_effect_work.py','finish/native_effect_geometry.py','finish/planar_shadow.py','world/motion3_air.py','world/wind_worker.py','studio/media_authority.py','studio/signer.py'])},
 FHP.KIND:{'face-hand-frame-proof':(FHP.gate,['finish/adopted_performance.py','finish/cel_on_record.py','finish/face_hand_proof.py','finish/mouth_frame_proof.py','finish/performance_exposure.py','finish/layerplan.py','finish/production_cels.py','studio/media_authority.py','studio/art_terminal_verifier.py','assets/historical_character_archive.py','character/skeleton.py','character/sheet.py','grey3d/motion3_clock.py','render/native_render_acquisition.py','render/native_render_assets.py','studio/role_output.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','narration/source_review.py','studio/manifest.py','gates/rendered.py'])},
 FHC.KIND:{'face-hand-coverage':(FHC.gate,['finish/adopted_performance.py','finish/cel_on_record.py','finish/face_hand_coverage.py','finish/face_hand_proof.py','finish/production_cels.py','studio/media_authority.py','assets/historical_character_archive.py','grey3d/motion3_clock.py','narration/source_review.py','studio/manifest.py'])},
 'speech-mouth-frame-proof':{'mouth-frame-proof':(MFP.gate,['finish/adopted_performance.py','finish/cel_on_record.py','finish/mouth_frame_proof.py','finish/mouth_calibration.py','finish/speech_performance.py','finish/performance_exposure.py','finish/sound_master.py','finish/production_cels.py','studio/media_authority.py','studio/art_terminal_verifier.py','assets/historical_character_archive.py','character/skeleton.py','grey3d/motion3_clock.py','render/native_render_acquisition.py','render/native_render_assets.py','studio/role_output.py','narration/source_review.py','studio/manifest.py'])},
 'speech-mouth-coverage':{'mouth-coverage':(MCV.gate,['finish/adopted_performance.py','finish/cel_on_record.py','finish/mouth_coverage.py','finish/mouth_frame_proof.py','finish/speech_performance.py','finish/sound_master.py','finish/production_cels.py','studio/media_authority.py','assets/historical_character_archive.py','grey3d/motion3_clock.py','narration/source_review.py','studio/manifest.py'])},
 NRA.CAP:{'native-render-capability':(NRA.capability_gate,['render/native_nonactor_observation.py','render/native_render_acquisition.py','motion/preview_visual.py','studio/observer.py','studio/signer.py','studio/manifest.py'])},
 NRA.ACQ:{'native-visible-acquisition':(NRA.gate,['render/native_nonactor_observation.py','render/native_render_acquisition.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','render/native_render_assets.py','studio/role_output.py','motion/preview_visual.py','finish/cel_independent_observer.py','studio/observer.py','studio/semantic_witness.py','studio/media_authority.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py'])},
 NRA.FRAME:{'independent-observation':(NRA.gate,['render/native_nonactor_observation.py','render/native_render_acquisition.py','render/native_layer_provenance.py','finish/semantic_raster_binding.py','render/native_render_assets.py','studio/role_output.py','render/native_render_media_worker.py','render/native_render_evidence.py','motion/preview_visual.py','finish/cel_independent_observer.py','studio/observer.py','studio/semantic_witness.py','studio/media_authority.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py'])},
 'video':{'delivered':(VV.delivered,['film/visual_video.py','studio/role_output.py','film/mux_coordinator.py','film/final_on_record.py','studio/media_authority.py','render/proof_on_record.py','gates/timeline.py','gates/bodies.py'])},
 'film':{'timeline':(bodies.delivered,['gates/timeline.py','gates/bodies.py']), 'final-decoded':(FIN.gate,['film/final_on_record.py','film/optical_master.py','render/optical_review.py','render/optical_production.py','render/optical_qualification.py','film/mux_worker.py','film/local_sound_mux.py','finish/local_sfx_package.py','finish/sound_waveform_qc.py','finish/local_sfx_mix.py','finish/sound_review_handoff.py','finish/reviewed_sound.py','finish/sound_assets.py','finish/sound_editorial.py','world/source_ambient_response.py','finish/sound_loose_material.py','finish/sound_cause_completeness.py','finish/sound_spatial_context.py','finish/speech_performance.py','finish/sound_world_events.py','finish/narrator_inputs.py','finish/sound_master.py','finish/shot_plan.py','motion/worker.py','gates/rendered.py','gates/timeline.py','grey3d/motion3_clock.py','studio/manifest.py','studio/policy.py']), 'sequence':(SEM.sequence,['film/semantic_on_record.py','film/semantic_manual_review.py','studio/signer.py','studio/manifest.py','studio/policy.py','plan/continuity_obligations.py','film/semantic_frame_scope.py','studio/semantic_witness.py','film/final_on_record.py','world/state_gate.py','plan/schema.py','grey3d/motion3_clock.py']), 'shot':(SEM.shot,['film/semantic_on_record.py','film/semantic_manual_review.py','studio/signer.py','studio/manifest.py','studio/policy.py','plan/continuity_obligations.py','film/semantic_frame_scope.py','studio/semantic_witness.py','film/final_on_record.py','world/state_gate.py','plan/schema.py','grey3d/motion3_clock.py'])},
 'coverage':{'coverage-file':(g_coverage,['studio/obligations.py'])},
 'audio-intent':{'audio-intent':(voice.intent,['gates/voice.py','finish/mix_requirements.py'])},
 'narration':{'narration':(voice.timing,['gates/voice.py','narration/align.py','narration/source_review.py','finish/speech_performance.py','world/source_state_effects.py','finish/sound_master.py','studio/manifest.py','grey3d/motion3_clock.py'])},
 'conversion':{'conversion':(conversion.gate,['gates/conversion.py','grey3d/motion3_conversion.py','grey3d/motion3_coordinates.py'])},
 'soundtrack':{'soundtrack':(soundtrack.gate,['gates/soundtrack.py','grey3d/motion3_clock.py','finish/mix_requirements.py','finish/sound_master.py','finish/sound_worker.py','finish/procedural_sound_source.py','studio/manifest.py','studio/signer.py','gates/rendered.py','studio/observer.py'])},
}
# Reviewer identity is a transitive dependency of every affected native design gate.
_design_identity_dependencies={'assets/c2_metadata.py','assets/component_catalog.py','assets/design_adoption.py','assets/generated_design_observation.py','assets/rig_successors.py'}
for _gate_map in ROUTES.values():
    for _gate_name,(_callback,_files) in _gate_map.items():
        # Some exact worker dependency constants are tuples. Extend a local
        # mutable copy, not the worker's exported immutable code list.
        if not isinstance(_files,list):
            _files=list(_files);_gate_map[_gate_name]=(_callback,_files)
        if set(('assets/original_authoring.py','assets/design_dispatch.py','assets/design_adoption.py','assets/component_jobs.py')).intersection(_files):
            for _dep in ('assets/scene_design_intent_worker.py','series/scene_asset_source.py','assets/original_authoring.py','assets/design_review_identity.py'):
                if _dep not in _files:_files.append(_dep)
        if _design_identity_dependencies.intersection(_files) and 'assets/design_review_identity.py' not in _files:
            _files.append('assets/design_review_identity.py')
        # Layout and final visible ownership now share one conservative
        # continuous capsule proof; include the actual helper in each digest.
        if 'finish/layerplan.py' in _files and 'gates/rendered.py' not in _files:
            _files.append('gates/rendered.py')
        if 'studio/obligations.py' in _files:
            for _dep in ('studio/native_chapter_final_coverage.py','studio/native_chapter_coverage.py','studio/native_role_selection.py','series/approved_chapter_coverage.py'):
                if _dep not in _files:_files.append(_dep)
        if 'finish/mouth_frame_proof.py' in _files:
            for _dep in ('render/native_layer_provenance.py','render/raster_provenance.py','finish/semantic_raster_binding.py','render/proof_on_record.py','render/request.py','render/native_render_assets.py','render/bloodshot_layers.py'):
                if _dep not in _files:_files.append(_dep)
        if any(x in _files for x in ('finish/face_hand_proof.py','finish/optical_face_hand.py','render/ordinary_prop_actor_semantics.py')) and 'finish/final_attachment_evidence.py' not in _files:
            _files.append('finish/final_attachment_evidence.py')
        if any(x in _files for x in ('finish/face_hand_proof.py','finish/optical_face_hand.py','render/ordinary_prop_actor_semantics.py')) and 'finish/final_feature_temporal.py' not in _files:
            _files.append('finish/final_feature_temporal.py')
        if any(x in _files for x in ('finish/face_hand_proof.py','finish/optical_face_hand.py','render/ordinary_prop_actor_semantics.py')) and 'assets/attached_prop_binding.py' not in _files:
            _files.append('assets/attached_prop_binding.py')
        if any(x in _files for x in ('plan/story.py','plan/readings.py','plan/planner.py','plan/schema.py','plan/continuity_obligations.py','motion/layout.py','motion/stage.py')) and 'plan/passive_placement.py' not in _files:
            _files.append('plan/passive_placement.py')
        if any(x in _files for x in ('plan/story.py','plan/readings.py','plan/planner.py','plan/schema.py','plan/continuity_obligations.py','motion/source_performance.py','world/continuity_compile.py')) and 'plan/reaction_source.py' not in _files:
            _files.append('plan/reaction_source.py')
        if any(x in _files for x in ('plan/story.py','plan/readings.py','plan/planner.py','plan/schema.py','plan/continuity_obligations.py','motion/source_performance.py','world/continuity_compile.py','motion/layout.py','motion/stage.py')) and 'plan/source_population.py' not in _files:
            _files.append('plan/source_population.py')
        if any(x in _files for x in ('motion/layout.py','motion/stage.py','motion/worker.py')) and 'motion/population_preflight.py' not in _files:
            _files.append('motion/population_preflight.py')
        if any(x in _files for x in ('assets/original_authoring.py','assets/design_dispatch.py','assets/design_adoption.py','assets/component_jobs.py','assets/scene_design_intent_worker.py')) and 'series/scene_asset_source.py' not in _files:
            _files.append('series/scene_asset_source.py')
        if any(x in _files for x in ('render/native_layer_provenance.py','render/native_render_acquisition.py','render/optical_parts.py','render/ordinary_prop_scene_bridge.py','gates/rendered.py')) and 'render/actor_material_palette.py' not in _files:
            _files.append('render/actor_material_palette.py')
def routed(kind,gate): return ROUTES.get(kind,{}).get(gate)
def run_gates(m,i,policy,ctx):
    """answer every routed gate the policy requires of this file. Every gate is run every time: a verdict already on record is never taken
    on trust. Identical findings do not rewrite verdicts, but newly observed signed event bindings are always durably committed.
    If it differs, the check's own result replaces it and the difference is reported. Returns {gate: verdict or why it was not run}."""
    from manifest import gates_for, finding_id
    a=m.d['artifacts'][i]; gates,bad=gates_for(policy,a['kind']); out={}
    # Invalidate prior in-process evidence before *any* live ledger read or
    # checker can refuse. No stale witness survives a fresh failed recheck.
    for gate,version in gates.items():
        key=_key(m,i,a['version'],a['fp'],gate,version);SEEN.pop(key,None);SEEN_ROWS.pop(key,None);SEEN_TOOLS.pop(key,None)
    signer.USED=m.ledger()      # any signed review read by a checker uses this project's exact event ledger
    file=dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
    for g,rv in gates.items():
        r=routed(a['kind'],g)
        if not r: out[g]='NOT RUN: answered by a person, or by a stage that is not built yet'; continue
        fn,files=r
        try: E=list(fn(ctx))
        except (Exception,SystemExit) as x: E=[rec(g.upper(),'FAIL',f'the check itself stopped without a verdict: {type(x).__name__}: {x}'[:220],'the check runs to the end and returns its evidence')]
        if not E: E=[rec(g.upper(),'NEEDS REVIEW','the check produced no evidence')]
        # Only the trusted motion adapter may declare the hash of a
        # transformed payload (canonical registered skeleton path rebind).
        mh=ctx._c.get('verified_motion_sha') if a['kind']=='motion' and g in ('temporal','support','grasp') else None
        transforms={'in memory':mh} if mh else {}
        if a['kind']=='plan-2' and g=='plan' and ctx._c.get('verified_plan_sha'):transforms['plan']=ctx._c['verified_plan_sha']
        E=shaped(E,file,files[0] if files else 'studio/gateset.py',rv,allowed_checkers=files or ['studio/gateset.py'],verified_transforms=transforms)
        for e in E:
            if e['verdict'] in ('FAIL','NEEDS REVIEW'): e['finding']=finding_id(e)
        v=CK.agg(E); k=_key(m,i,a['version'],a['fp'],g,rv); keep=E; tool=f'{g}@{ident(files)}'; was=m.verdict(i,g,rv); K=_canon
        # A re-witness can have identical findings yet newly consume a signed
        # event. Persist it under the current manifest lock BEFORE exposing the
        # in-process witness, including scoped verification and DAG paths.
        SEEN.pop(k,None);SEEN_ROWS.pop(k,None);SEEN_TOOLS.pop(k,None)
        same=bool(was and was['verdict']==v and was.get('tool')==tool and K(was['evidence'])==K(keep))
        if m._held:raise ValueError('cannot expose a gate witness from an uncommitted manifest transaction')
        m.keep_events()
        if m.d['artifacts'].get(i)!=a:raise ValueError('registered gate input changed while persisting signed event ledger')
        if not same:m.record(i,g,v,keep,rule_version=rv,tool=tool)
        SEEN[k]=v;SEEN_ROWS[k]=K(keep);SEEN_TOOLS[k]=tool
        out[g]=v if not was or was['verdict']==v else f"{v} (the record said {was['verdict']} by {was.get('tool') or 'an unnamed tool'}; it did not match the check and was replaced)"
    return out
