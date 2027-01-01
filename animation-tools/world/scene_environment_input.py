"""Source-local environment authoring inputs from exact reviewed native geometry.

No camera, pixels, weather inference or material calibration is synthesized. A
metric runtime stage is not a background-layout. This private diagnostic work
preserves local/global source ownership and only prepares the missing fields of
that later independently reviewed layout; no cross-scene state transfer.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from motion import scene_runtime as RT,scene_local_metric as LM,worker as W
from world import source_fixed_support as FS,background_plan as BG,precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from grey3d.motion3_clock import MotionClock,exact_index,rational

KIND=MODE='typed-scene-local-environment-input';RULES=KIND+'-1';WORKER='world/scene_environment_input.py'
need=PC.need;wait=PC.wait

def declaration(i):
    need(PC.AD.ident(i),'exact local environment work identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return Counter(kinds)==Counter({RT.PLAN:1,RT.STAGE:1,LM.RETURN:1})
def index(rows,label):
    d={q['id']:q for q in rows};need(len(d)==len(rows),'duplicate '+label);return d
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact local environment role')
def source_inputs(plan,pp,stage,sp,metric,mp):
    """Actual deterministic metadata binding. Live approval is checked by derive."""
    need(stage==RT.numeric_stage(plan,pp,metric,mp),'runtime stage differs from independent exact reviewed local metric/plan')
    r=plan['scope'];P=r['plan'];S=stage['stage'];scene=r['scene'];loc=r['location'];clock=MotionClock(S['hz'],S['samples_n']);step=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'exact local environment plan clock')
    a,b=r['global_frames'];need(r['local_native_range']==[a*step,b*step] and clock.terminal_i==(b-a)*step,'foreign local/global scene clock')
    # The projected source uses original unit IDs and spans unchanged; the
    # independent runtime gate replays those from actual original reader bytes.
    U=index(r['projection_source']['units'],'projected source unit');need(r['projection_source']==P['source'] and list(U)==r['source_units'],'foreign or reordered exact local source unit roster')
    places=index(P['places'],'source place');wait(set(places)=={loc},'one exact named source place in current local runtime required')
    source_occ=index(r['source_occurrences'],'source occurrence');need(loc in source_occ,'missing reviewed current source place occurrence')
    occurrence=source_occ[loc];need(occurrence['local_provenance']==places[loc]['prov'],'source place differs from local canonical source occurrence')
    def quote(v):
        u=v['unit'];span=v['span'];need(u in U and type(span) is list and len(span)==2 and 0<=span[0]<span[1]<=len(U[u]['text']) and U[u]['text'][slice(*span)]==v['quote'],'foreign local source quote/span')
        return v
    quote(occurrence['local_provenance'])
    surfaces=index(S['surfaces'],'native surface');objects=index(S['objects'],'native object');things=index(S['things'],'native prop');fixed=FS.derive(P,S)
    source_faces=index(places[loc]['surfaces'],'source location surface')
    need(set(source_faces)<=set(surfaces),'missing exact named source finite support surfaces')
    holds=[];rows=[];faces=[]
    for i,o in sorted(objects.items()):
        own=[k for k,v in surfaces.items() if v['object']==i];supported=sorted(set(own)&set(source_faces));f=fixed['fixed'].get(i)
        linked=bool(supported or f);role='fixed-source-support' if f else 'set-static' if o['static'] else 'set-dynamic'
        if not linked:holds.append(dict(role='set-location',id=i,why='exact named source surface or independent location assignment owed'))
        if not own:holds.append(dict(role='set-geometry',id=i,why='finite authored faces missing'))
        rows.append(dict(id=i,role=role,location_candidate=loc if linked else None,stage_geometry=o,finite_faces=sorted(own),source_faces=supported,source_support=f))
    for sid,v in sorted(surfaces.items()):
        need(v['object'] in objects,'foreign finite set surface owner')
        mat=v.get('material');mat=mat if isinstance(mat,str) and mat.strip().lower() not in ('','not stated','unknown','unresolved') else None
        if mat is None:holds.append(dict(role='surface-material',id=sid,why='independent source receiver material and palette owed'))
        faces.append(dict(id=sid,object=v['object'],stage_geometry=v,source_surface=source_faces.get(sid),material_candidate=mat,calibrated_optical_material=False))
    props=[]
    for i,o in sorted(things.items()):
        need(i in source_occ,'missing current movable prop source occurrence');quote(source_occ[i]['local_provenance'])
        props.append(dict(id=i,source=source_occ[i],stage_geometry=o,opening=r['opening']['props'][i],closing=r['closing']['props'][i],native_attachment_verified=False))
    # Shot IDs can repeat in OTHER scenes. Keep explicit scene + global range
    # and every local scene camera cut in chronological order.
    ps=index(P['shots'],'local planned shot');ss=index(S['shots'],'local stage shot');gs={q['local_shot']:q for q in r['global_shots']}
    need(len(gs)==len(r['global_shots']) and set(ps)==set(ss)==set(gs),'foreign local/global shot roster')
    shots=[];cursor=0
    for i,q in ps.items():
        lo,hi=q['f'];local=[lo*step,hi*step];glob=[a+lo,a+hi];g=gs[i]
        need(lo*step==cursor and hi>lo and ss[i]['i']==local and g['scene']==scene and g['global_frames']==glob and g['source_units']==q['units'] and set(q['units'])<=set(U),'foreign or interrupted source-local shot clock')
        cursor=hi*step;shots.append(dict(scene=scene,id=i,location=loc,local_native_half_open=local,global_frames=glob,global_native_half_open=[v*step for v in glob],source_units=q['units'],camera=None,source_view_authority='CURRENT_SOURCE_SHOT_NOT_MEASURED_CAMERA_OR_VISIBILITY'))
    need(cursor==clock.terminal_i,'local environment shot partition does not cover runtime')
    # Typed source atmospheric actions only. No default sunshine, quiet, dry
    # ground or global field. Continuation at new scene needs separate evidence.
    source_events=index(P['reader']['events'],'local source event');told={q['event']:q for q in P['actions'] if q['role']=='told'}
    need(set(source_events)==set(told)==set(r['source_events']),'foreign local source event ownership')
    events=[]
    for e in source_events.values():
        action=told[e['id']];verb=e['verb']
        if verb not in ('rain','rain_stop','snow','runoff','gust','calm','darken'):continue
        prov=quote(action['prov']);need(e['actor']==action['actor']=='world' and e['target']==action['target'] and e['prov']==prov,'foreign environment event/source')
        t=P['timing']['actions'][action['id']];local=t['effect']*step;need(0<=local<=clock.terminal_i,'environment effect outside local runtime')
        events.append(dict(event=e['id'],verb=verb,source=prov,local_effect_i=local,global_effect_i=a*step+local,already=e['already'],target=e['target'],continuing_pre_history_required=bool(e['already']),authority='SOURCE_SYMBOLIC_ONLY_NO_FORCE_OR_APPEARANCE'))
    # This is a genuinely usable partial authoring template for later NLA/EJ,
    # not a valid B.Layout. None means owed, never a fabricated material/state.
    template=dict(target_format=BG.LAYOUT,scene=scene,parents=None,locations=[dict(id=loc,palette=None,sky={'status':'UNKNOWN_NOT_ABSENCE'},states=None)],objects=[dict(id=q['id'],role='set-static' if q['role']=='fixed-source-support' else q['role'],location=q['location_candidate']) for q in rows]+[dict(id=q['id'],role='prop',location=None) for q in props],surface_materials={q['id']:q['material_candidate'] for q in faces},anchors=None,shots=[dict(id=q['id'],location=loc) for q in shots])
    holds.extend(dict(role=k,id=scene,why=v) for k,v in [('native-camera','actual independently approved local motion, exact camera and picture-plan not yet available'),('appearance','independent source palette, sky, light/weather/material state and source claims required'),('physical-effects','actual local field, water/material/force/occlusion not verified'),('prop-art','current prop attachment/visibility and independently sourced art required'),('cross-scene','no earlier scene weather, light, coordinates, geometry or material state imported'),('background-layout','existing NLA/EJ require actual approved native motion/camera/picture/world and reviewed complete layout'),('art','independent source artwork and all-rate frame observation required')])
    return dict(format=RULES,runtime_plan=pp,runtime_stage=sp,metric_return=mp,work=r['work'],source_event=r['source_event'],source=r['source'],reading=r['reading'],scene=scene,location=loc,location_source=occurrence,global_frames=r['global_frames'],local_native_range=r['local_native_range'],local_native_interval=[0,clock.terminal_i],global_native_range=[a*step,b*step],local_native_samples=clock.samples_n,stage_sha256=RT.sha(S),source_plan_sha256=P['plan_sha256'],source_projection_sha256=r['source_projection_sha256'],source_units=r['source_units'],source_events=r['source_events'],shots=shots,set_objects=rows,surfaces=faces,props=props,environment_source_events=events,authoring_template=template,next_stage_requirements=dict(existing_layout_request='background-layout-authoring-request',existing_art_work='environment-art-work-orders',required_current_local_roles=['story-source','plan-2','stage','motion','camera','picture-plan','world-directives','original-story-source-record'],ready=False,canonical_role_adapter_required=True),holds=holds,authority='REVIEWED_SOURCE_LOCAL_METRIC_INPUTS_ONLY',complete_layout=False,physical_verified=False,visual_verified=False,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact current approved local runtime plan/stage and metric return, no guard-only scope')
    need(m.source_ok(),'current exact original source grant required');PC.approved(c,m,ids)
    by={rec[i][1]['kind']:i for i in ids};pi,si,mi=(by[x] for x in (RT.PLAN,RT.STAGE,LM.RETURN))
    for i,module,mode in ((pi,RT,RT.PLAN),(si,RT,RT.STAGE),(mi,LM,LM.RETURN)):RT.prior_gate(c,m,rec,i,module,mode)
    MA.active(MODE);P,S,M=(read(rec,i) for i in (pi,si,mi))
    need({pi,mi}=={i for i in PC.selected(rec[si][1]) if rec[i][1]['kind']!='code'} and S['source_event']==P['scope']['source_event']==M['source_event']==m.d['source']['event'],'foreign current local runtime lineage or original source grant')
    for k in ('work','source','reading'):
        q=P['scope'][k];need(q==pin(rec,q['id']),'stale current source evidence '+k)
    return source_inputs(P,pin(rec,pi),S,pin(rec,si),M,pin(rec,mi))
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong local environment input declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic source-local environment declaration required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private local environment source read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);MA.require(live,project,MODE,declared)
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d['source']==live.d['source'] and derive(n,ct,re,selected,guards)==d,'current source-local environment evidence changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local environment input changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RECEIPT
    return RECEIPT.build(MODE,True,declared,b,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact local source/metric environment authoring inputs; approved complete native layout, physical and art proof separate',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact reviewed local runtime and independent metric source stage',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'local environment input must remain diagnostic')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local environment record')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local environment output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','local environment record differs from independently exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current local environment source scope changed')
        return [row('TSLE-01','PASS','exact reviewed local environment authoring input geometry/source clock'),row('TSLE-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSLE-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSLE-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-local-environment',department='background',purpose=p,applies_to=['studio'],inputs=[RT.PLAN,RT.STAGE,LM.RETURN,KIND],unit='artifact',tolerance='exact current local source event and independently reviewed metric stage clock; no physical or visual qualification',tolerance_source='current reviewed original source local plan and independent documentary metric scope',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual owner-approved private source and independent calibration absent; numerical fixtures do not confer live authority',faults=['scene_environment_graph:test_two_ordinary_static_source_graphs','scene_environment_graph:test_no_scope_no_source_read','scene_environment_input:test_two_source_environment_scopes','scene_environment_input:test_private_route_and_fail_closed']) for i,p in [('TSLE-01','exact source-local finite set/prop/environment input binding'),('TSLE-02','complete source appearance/actual native camera, physical and artwork proof still required')]]
