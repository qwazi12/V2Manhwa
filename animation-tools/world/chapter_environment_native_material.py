"""Exact scene-local chapter environment documentary material adoption.

No source plan material is relabelled. Only a current independently reviewed
canonical chapter environment document can fill an explicit unknown named
source surface, or corroborate its exact known material. Palette and panel
appearance observations stay documentary, never native weather/light/visibility.
The approved local metric stage must independently replay the same material
inputs; no draft promotion, pre-render material authority or prop substitution.
"""
from motion import stage as ST,worker as W
from grey3d.motion3_clock import MotionClock,exact_index,rational
from plan import schema as X
from world import chapter_environment_intrinsic as E
from finish import production_cels as PC
FORMAT='chapter-environment-native-material-adoption-1'
need=PC.need
UNKNOWN=(None,'','unknown','not stated','unresolved')

def material_contract(check,local_plan):
    """Pure exact numeric/source metadata contract; live gate remains separate."""
    need(check['physical_verified'] is False and check['actual_background_layout_approved'] is False and check['local_plan_sha256']==local_plan['plan_sha256']==X.sha({k:v for k,v in local_plan.items() if k!='plan_sha256'}),'wrong current chapter local source plan or claimed environment approval')
    need(len(local_plan['places'])==1 and local_plan['places'][0]['id']==check['location_source_entity'] and check['canonical_location'],'exact source-local chapter location required')
    declared={s['id']:s['material'] for p in local_plan['places'] for s in p['surfaces']};mats=check['surface_materials'];doc=check['appearance_document'];need(len(declared)==sum(len(p['surfaces']) for p in local_plan['places']) and declared and set(mats)==set(declared),'missing or foreign exact source-named finite surface materials')
    need(doc['method'] in ('surveyed-metric','calibrated-reference') and doc['anchor_sha256']==check['anchor_sha256'] and W.ishex(doc['sha256']) and PC.AD.ident(doc['id']),'invalid exact independent appearance document scope')
    out={}
    for sid,v in sorted(mats.items()):
        need(declared[sid] in UNKNOWN or declared[sid]==v,'documentary material cannot override exact source surface material '+sid)
        # The existing generic stage source-material shape is preserved.
        # The live caller must prove exact document bytes + distinct approval.
        out[sid]=ST.prop_material(dict(id=v,source='canonical chapter environment documentary appearance '+doc['id']+' scene '+check['scene'],sha256=doc['sha256']))
    return out

def material_inputs(binding,scene,local_plan,kit):return material_contract(E.check_kit(binding,scene,local_plan,kit),local_plan)
def live_material_inputs(m,c,rec,i,workpin,scene,local_plan,kit):
    check=E.live_check_kit(m,c,rec,i,workpin,scene,local_plan,kit)
    return dict(format=FORMAT,environment=check,environment_surface_materials=material_contract(check,local_plan),physical_verified=False,production_release=False)

def stage_material_scope(local_plan,kit,stage,proof):
    """Verify actual native stage finite geometry and adopted material source.
    Complete metric stage replay is a separate mandatory predecessor. This
    check never modifies stage, invents a surface or chooses a weather state.
    """
    need(proof['format']==FORMAT and proof['physical_verified'] is False and proof['production_release'] is False,'wrong documentary material adoption scope')
    check=proof['environment'];mats=material_contract(check,local_plan)
    need(mats==proof['environment_surface_materials'],'wrong current exact adopted documentary surface material inputs')
    need(stage['source']['plan_sha256']==local_plan['plan_sha256'] and stage['format']==ST.FORMAT and not ST.problems(stage),'invalid or foreign actual native stage')
    clock=MotionClock(stage['hz'],stage['samples_n']);step=exact_index(clock.hz/rational(local_plan['timing']['hz'],positive=True),'exact local environment stage clock');need(clock.terminal_i==step*local_plan['timing']['frames'],'different current native stage clock')
    G={k:kit[k] for k in ('objects','surfaces','anchors')};need(kit['format']==E.LA.FORMAT and E.sha(G)==check['geometry_sha256'] and E.geometry(G,local_plan)==G,'foreign exact approved chapter finite environment geometry')
    objects={o['id']:o for o in stage['objects']};surfaces={s['id']:s for s in stage['surfaces']};need(len(objects)==len(stage['objects']) and len(surfaces)==len(stage['surfaces']),'duplicate native object or surface')
    need({o['id'] for o in G['objects']}<=set(objects) and all(objects[o['id']]==o for o in G['objects']),'native finite set objects moved or differ from approved documentary geometry')
    need(set(G['surfaces'])==set(mats) and set(mats)<=set(surfaces),'missing exact named native surface material coverage')
    rows=[]
    for sid,s in sorted(G['surfaces'].items()):
        a=surfaces[sid];need(all(a[k]==s[k] for k in ('object','local','friction')),'native finite surface geometry/friction differs from approved documentary evidence '+sid)
        PC.wait(a.get('material') not in UNKNOWN and a.get('material_source') is not None,'native stage has not adopted exact independently reviewed material '+sid)
        need(a['material']==mats[sid]['id'] and a['material_source']==mats[sid],'native stage material differs from approved source material document '+sid)
        rows.append(dict(surface=sid,object=a['object'],geometry_sha256=E.sha({k:a[k] for k in ('object','local','friction')}),material=a['material'],material_source=a['material_source']))
    # Other actual stage surfaces (e.g. fixed prop support) are not covered
    # by this source-local set binding and still require separately approved
    # exact source material and visibility. They cannot be painted as floor.
    extra=sorted(set(surfaces)-set(mats));need(not any(surfaces[i]['object'] in {o['id'] for o in G['objects']} for i in extra),'unreviewed extra face on bound environment object')
    return dict(format=FORMAT,scene=check['scene'],source_plan_sha256=local_plan['plan_sha256'],stage_sha256=E.sha(stage),environment=check,local_native_interval=[0,clock.terminal_i],named_set_surfaces=rows,other_surface_obligations=extra,palette_reference=check['palette'],panel_state_references=check['panel_states'],actual_illumination_verified=False,actual_weather_verified=False,physical_verified=False,actual_visibility_verified=False,actual_background_layout_approved=False,production_release=False)

def numeric_stage_scope(local_plan,layout,kit,stage,proof):
    """Mandatory current source-local approved metric stage rederive, using
    the sole explicit approved environment material input. No raw layout
    material fallback. Legacy stage before that input remains held."""
    import inspect
    PC.wait('environment_surface_materials' in inspect.signature(ST.from_plan).parameters,'native stage material-source adapter not available; no inferred stage material')
    check=stage_material_scope(local_plan,kit,stage,proof)
    need(ST.from_plan(local_plan,layout['layout'],environment_surface_materials=proof['environment_surface_materials'])==stage,'actual native stage differs from independently rederived local metric/material input')
    return check

def motion_material_scope(stage,motion,adoption):
    """Native solve must retain exact adopted named surfaces and static
    transforms. The motion gate verifies all other world/contact state."""
    need(adoption['format']==FORMAT and adoption['stage_sha256']==E.sha(stage) and adoption['physical_verified'] is False and adoption['production_release'] is False,'foreign current documentary native stage')
    need(motion['format']=='motion-3' and motion['basis']=='rh-yup-m' and motion['parents']['stage']==E.sha(stage) and MotionClock.from_motion(motion)==MotionClock(stage['hz'],stage['samples_n']),'foreign exact native motion stage or clock')
    A={s['id']:s for s in stage['surfaces']};B={s['id']:s for s in motion['surfaces']};O={o['id']:o for o in stage['objects']};M={o['id']:o for o in motion['objects']}
    need(len(A)==len(stage['surfaces']) and len(B)==len(motion['surfaces']) and len(O)==len(stage['objects']) and len(M)==len(motion['objects']),'duplicate actual native material face/object')
    need(adoption['named_set_surfaces'] and {r['surface'] for r in adoption['named_set_surfaces']}==set(adoption['environment']['surface_materials']),'missing exact adopted named set surface roster')
    for r in adoption['named_set_surfaces']:
        sid=r['surface'];oid=r['object'];need(sid in A and sid in B and A[sid]==B[sid] and A[sid]['material']==r['material'] and A[sid]['material_source']==r['material_source'],'native solve lost exact documented surface material source '+sid)
        need(oid in O and oid in M and M[oid]['static'] is True and M[oid]['transforms']==[dict(p=O[oid]['p'],q=O[oid]['q'])],'native set geometry moved after documentary source binding '+oid)
    return dict(format=FORMAT,scene=adoption['scene'],canonical_location=adoption['environment']['canonical_location'],location_source_entity=adoption['environment']['location_source_entity'],stage_sha256=adoption['stage_sha256'],motion_sha256=E.sha(motion),stage_adoption_sha256=E.sha(adoption),named_set_surfaces=adoption['named_set_surfaces'],other_surface_obligations=sorted(set(B)-{r['surface'] for r in adoption['named_set_surfaces']}),palette_reference=adoption['palette_reference'],panel_state_references=adoption['panel_state_references'],actual_illumination_verified=False,actual_weather_verified=False,physical_verified=False,actual_visibility_verified=False,production_release=False)

def background_material_scope(layout,location,motion,motion_proof):
    """Independent chapter material reference check in addition to existing
    NLA/B.Layout. No claim that candidate layout state matches unseen pixels,
    no synthetic per-tick weather or lighting state. Additional palette
    materials and prop surfaces still need independent existing gates.
    """
    need(motion_proof['format']==FORMAT and motion_proof['motion_sha256']==E.sha(motion) and motion_proof['physical_verified'] is False,'foreign current native documentary material reference')
    need(layout['format']==E.BG.LAYOUT and layout['scene']==motion_proof['scene'] and location==motion_proof['location_source_entity'],'foreign source-local background layout scene/location')
    locs=[l for l in layout['locations'] if l['id']==location];need(len(locs)==1 and len(layout['locations'])==1 and all(s['location']==location for s in layout['shots']),'background location or shot scope differs')
    palette=locs[0]['palette'];mats=layout['surface_materials']
    for r in motion_proof['named_set_surfaces']:need(mats.get(r['surface'])==r['material'],'background layout replaces exact native chapter set material')
    for mid,rgb in motion_proof['palette_reference'].items():need(palette.get(mid)==rgb,'background layout replaces exact documentary reference palette')
    return dict(scene=motion_proof['scene'],motion_sha256=motion_proof['motion_sha256'],layout_sha256=E.sha(layout),source_materials={r['surface']:r['material'] for r in motion_proof['named_set_surfaces']},source_palette=motion_proof['palette_reference'],panel_state_references=motion_proof['panel_state_references'],unbound_palette_materials=sorted(set(palette)-set(motion_proof['palette_reference'])),other_surface_obligations=motion_proof['other_surface_obligations'],actual_source_art_verified=False,actual_illumination_verified=False,actual_weather_verified=False,actual_visibility_verified=False,production_release=False)
