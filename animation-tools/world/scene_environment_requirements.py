"""Exact evidence work roster from already re-derived local ENV and VIEW1.

No additional queue, no provider, no image, no optical/physical/source approval.
Callers must first independently replay the actual current registered parents;
this pure metadata inspector cannot approve or substitute them. Keep geometry
sharing separate from any future independently authorized source artwork reuse.
"""
from collections import Counter,defaultdict
from fractions import Fraction
from grey3d.motion3_clock import exact_index
from motion import scene_runtime as RT
from world import scene_environment_input as E,scene_environment_views as V
from finish import production_cels as PC
RULES='scene-environment-evidence-requirements-1'
need=PC.need

def requirements(view,vpin,environment,epin):
    need(view['format']==V.RULES and environment['format']==E.RULES and view['environment_input']==epin and vpin['kind']==V.KIND and epin['kind']==E.KIND,'exact independently replayed local VIEW/ENV input required')
    need(all(view[k]==environment[k] for k in ('runtime_plan','runtime_stage','source','reading','source_event','scene','location','local_native_interval','global_native_range')) and view['source_environment_events']==environment['environment_source_events'],'foreign current scene/source/clock/event scope')
    need(all(view[k] is False for k in ('actual_visibility_verified','physical_verified','visual_verified','complete_layout','production_release')) and all(environment[k] is False for k in ('complete_layout','physical_verified','visual_verified','production_release')),'diagnostic inputs cannot imply approved material, layout or artwork')
    rows=[];ids=set();base={k:view[k] for k in ('source','reading','source_event','scene','location','global_native_range','local_native_interval','runtime_plan','runtime_stage')};base.update(environment_input=epin,view_work=vpin,camera_candidate=view['camera_candidate'])
    def request(role,target,scope,required,depends=()):
        identity=dict(context=base,role=role,target=target,scope=scope);i=RT.sha(identity)
        need(i not in ids,'duplicate exact environment evidence work');ids.add(i);need(set(depends)<=ids-{i},'foreign or cyclic local evidence work dependency')
        row=dict(id=i,role=role,target=target,scope=scope,prerequisites=list(depends),required_evidence=list(required),status='HOLD_INDEPENDENT_EVIDENCE_OWED',provider_authorized=False,production_ready=False)
        rows.append(row);return i
    loc=environment['location'];event_rows=environment['environment_source_events'];clock=dict(local_native_interval=environment['local_native_interval'],global_native_range=environment['global_native_range'],native_terminal_state_required=True)
    loc_scope=dict(location_source=environment['location_source'],source_units=environment['source_units'],source_events=event_rows,clock=clock)
    geometry=request('approved-native-camera-world',loc,dict(runtime_plan=view['runtime_plan'],runtime_stage=view['runtime_stage'],native=view['native_candidate'],camera=view['camera_candidate'],clock=clock),('CURRENT_INDEPENDENT_NATIVE_MOTION_CAM_WORLD_AUTHORITY','EXACT_LOCAL_PICTURE_PLAN_ALL_RATES'))
    palette=request('source-palette',loc,loc_scope,('INDEPENDENT_SOURCE_REFERENCE_PALETTE_AND_REVIEW','NO_DEFAULT_TINT_FROM_MATERIAL_NAME'))
    sky=request('source-sky-or-explicit-absence',loc,loc_scope,('INDEPENDENT_EXACT_SOURCE_SKY_OR_SUPPORTED_ABSENCE','UNKNOWN_IS_NOT_ABSENT'))
    state=request('source-environment-state-timeline',loc,loc_scope,('COMPLETE_REVIEWED_NATIVE_WEATHER_LIGHT_STATE_AND_TERMINAL','SOURCE_EVENT_CLOCK_AND_PREHISTORY_IF_CONTINUING','NO_QUIET_DRY_CLEAR_CALM_DEFAULT'))
    effects=[]
    if event_rows:
        for e in event_rows:effects.append(request('source-environment-effect',e['event'],dict(event=e,clock=clock),('CURRENT_EXACT_EVENT_FIELD_MATERIAL_RESPONSE_AND_CAUSAL_CLOCK','INDEPENDENT_PHYSICAL_AND_VISUAL_PROOF','NO_SOURCE_CUE_TO_ASSUMED_FORCE_OR_PARTICLE_COUNT'),(geometry,state)))
    else:effects.append(request('unobserved-environment-effect-scope',loc,loc_scope,('EXPLICIT_REVIEWED_SOURCE_EFFECT_OR_NO_EFFECT_DISPOSITION','SOURCE_ABSENCE_IS_NOT_PHYSICAL_STILLNESS_OR_SILENCE'),(geometry,state)))
    faces=E.index(environment['surfaces'],'source finite face');objects=E.index(environment['set_objects'],'source set objects');props=E.index(environment['props'],'source props')
    need(all(r['object'] in objects for r in faces.values()) and not set(objects)&set(props),'foreign or aliased source appearance roles')
    mat={};prop={};prop_material={}
    for sid,q in sorted(faces.items()):
        mat[sid]=request('finite-source-face-material',sid,dict(object=q['object'],source_surface=q['source_surface'],stage_geometry_sha256=RT.sha(q['stage_geometry']),material_candidate=q['material_candidate'],optical_material_verified=False,clock=clock),('INDEPENDENT_SOURCE_MATERIAL_PALETTE_OPACITY_AND_RECEIVER_CALIBRATION','EXACT_CURRENT_UNCHANGED_FACE_AND_STATE','NO_OPACITY_OR_WETNESS_ASSUMPTION'),(geometry,palette,state))
    for oid,q in sorted(props.items()):
        prop_material[oid]=request('distinct-source-prop-material',oid,dict(source=q['source'],stage_geometry_sha256=RT.sha(q['stage_geometry']),material_candidate=q['stage_geometry'].get('material'),clock=clock),('INDEPENDENT_SOURCE_PROP_MATERIAL_OPACITY_AND_LIGHT_RESPONSE','SHAPE_OR_MATERIAL_NAME_NOT_CALIBRATED_OPTICS'),(geometry,palette,state))
        prop[oid]=request('distinct-source-prop-art-and-material',oid,dict(source=q['source'],stage_geometry_sha256=RT.sha(q['stage_geometry']),material_candidate=q['stage_geometry'].get('material'),clock=clock,opening=q['opening'],closing=q['closing']),('CURRENT_SOURCE_PROP_MATERIAL_SHAPE_ART_AND_OWNERSHIP','INDEPENDENT_NATIVE_ATTACHMENT_DEPTH_VISIBILITY','NOT_BAKED_INTO_BACKGROUND'),(geometry,palette,state,prop_material[oid]))
    light=request('source-light-material-field',loc,dict(loc_scope,source_lighting=[e for e in event_rows if e['verb']=='darken']),('INDEPENDENT_CURRENT_SOURCE_RECEIVER_CASTER_LIGHT_CALIBRATION','SOURCE_RELATIVE_STATE_IS_NOT_RADIOMETRY'),(geometry,state,*[mat[x] for x in sorted(mat)],*[prop_material[x] for x in sorted(prop_material)]))
    # Source scene assembly uses the canonical 24fps author frame clock;
    # derive native rate from exact source range instead of assuming 240Hz.
    end=environment['local_native_interval'][1];a,b=environment['global_frames'];need(b>a and end>0 and environment['local_native_samples']==end+1,'invalid source/local environment clock')
    hz=Fraction(24*end,b-a);steps={rate:exact_index(hz/rate,'environment work delivery/native clock') for rate in view['delivery_rates']}
    need(environment['global_native_range']==[exact_index(hz*a/24,'global native start'),exact_index(hz*b/24,'global native end')],'foreign global scene/native clock')
    jobs=E.index(view['geometry_jobs'],'candidate view geometry');per=defaultdict(list);tick_seen=set();frames=defaultdict(set);views={q['shot']:q for q in view['views']};es={q['id']:q for q in environment['shots']}
    need(len(views)==len(view['views']) and set(views)==set(es),'missing or foreign source view geometry roster')
    for u in view['uses']:
        j=u['job'];shot=u['shot'];i=u['local_native_i'];rate=u['rate'];need(j in jobs and shot in views and rate in view['delivery_rates'] and u['scene']==view['scene'] and u['source_units']==es[shot]['source_units'],'foreign source geometry use')
        g=jobs[j]['geometry'];lo,hi=views[shot]['local_native_half_open'];start=view['global_native_range'][0];need(g['shot']==shot and i in jobs[j]['native_use_ticks'] and lo<=i<hi and u['global_native_i']==start+i and u['local_frame']*steps[rate]==i and u['global_frame']*steps[rate]==start+i,'foreign source-local geometry tick')
        tick=(rate,u['local_frame']);need(tick not in tick_seen,'duplicate local view-work delivery use');tick_seen.add(tick);frames[rate].add(u['local_frame']);per[j].append(u)
    need(all(end%steps[rate]==0 and frames[rate]==set(range(end//steps[rate])) for rate in view['delivery_rates']),'incomplete exact per-delivery view work roster')
    need(set(per)==set(jobs),'unused candidate view geometry job')
    for ji,j in sorted(jobs.items()):
        g=j['geometry'];need(ji==RT.sha(g) and g['scene']==view['scene'] and g['location']==loc and g['shot'] in views and g['appearance_state'] is None and g['source_units']==es[g['shot']]['source_units'] and g['source_event_scope']==event_rows,'foreign or forged source view/appearance guide')
        needed={r['id'] for r in g['set_faces']};need(needed==set(faces) and all(r['object']==faces[r['id']]['object'] and not r['optical_material_verified'] for r in g['set_faces']),'foreign set material geometry or invented calibrated opacity')
        need(set(g['prop_transform_sha256'])==set(props) and all(r['object'] in props and not r['optical_material_verified'] for r in g['prop_faces']),'foreign movable prop scope or baked prop approval')
        want_ticks=sorted({u['local_native_i'] for u in per[ji]});need(j['native_use_ticks']==want_ticks,'view work omitted/duplicated native use')
        need(all(g['source_effects_elapsed']==[e['event'] for e in event_rows if e['local_effect_i']<=i] for i in want_ticks),'foreign symbolic event clock in candidate view')
        request('source-view-clean-background-and-layer-proof',ji,dict(shot=g['shot'],source_units=g['source_units'],geometry_sha256=ji,uses_sha256=RT.sha(per[ji]),delivery_uses_n=len(per[ji]),local_native_ticks=want_ticks,source_effects_elapsed=g['source_effects_elapsed'],actual_visibility_verified=False),('INDEPENDENT_SOURCE_APPROVED_CLEAN_BG_AND_DISOCCLUSION','EXACT_CURRENT_VISIBLE_SET_PROP_ACTOR_LAYER_DEPTH_AND_OPACITY','INDEPENDENT_FRAME_LIGHT_EFFECT_AND_ALL_RATE_OBSERVATION','GEOMETRY_GUIDE_DUPLICATION_IS_NOT_ART_REUSE'),(geometry,palette,sky,state,light,*effects,*[mat[x] for x in sorted(needed)],*[prop[x] for x in sorted(props)]))
    return dict(format=RULES,context=base,work=rows,counts=dict(sorted(Counter(q['role'] for q in rows).items())),all_dependencies_held=True,actual_visibility_verified=False,physical_verified=False,visual_verified=False,provider_authorized=False,production_release=False)
