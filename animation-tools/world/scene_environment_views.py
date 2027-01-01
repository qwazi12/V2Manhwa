"""Local environment view-work diagnostic, not an art/plate or media route.

Project only current finite candidate geometry against the actual separately
replayed numerical camera. Geometry clipping is not occlusion, radiometry,
visibility, source pixel coverage or physical/environment approval. No raster.
"""
from collections import Counter
from pathlib import Path
import numpy as np
from manifest import Manifest
from motion import scene_runtime as RT,scene_runtime_motion as N,scene_runtime_camera as C,camera as CAM,worker as W
from world import scene_environment_input as E,background_plan as B,precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from grey3d.motion3_clock import MotionClock,exact_index,rational
KIND=MODE='typed-scene-local-environment-view-work';RULES=KIND+'-1';WORKER='world/scene_environment_views.py'
need=PC.need;wait=PC.wait
MAX_USES=150000;MAX_PROJECTIONS=350000;NEAR=1e-6

def declaration(i):
    need(PC.AD.ident(i),'exact scene environment view work identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return Counter(kinds)==Counter({E.KIND:1,C.KIND:1})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact source-local environment/camera work role')
def clip_face(matrix,world,w,h):
    """Finite convex polygon in homogeneous pixel/depth space; near and
    viewport clipping, not a visible mask or opaque receiver assumption."""
    q=list(np.column_stack((world,np.ones(len(world))))@matrix.T)
    for plane in (lambda v:v[2]-NEAR,lambda v:v[0],lambda v:w*v[2]-v[0],lambda v:v[1],lambda v:h*v[2]-v[1]):
        if not q:break
        out=[];a=q[-1];fa=plane(a)
        for b in q:
            fb=plane(b)
            if (fa>=0)!=(fb>=0):out.append(a+(b-a)*(fa/(fa-fb)))
            if fb>=0:out.append(b)
            a,fa=b,fb
        q=out
    if len(q)<3:return None
    p=np.asarray(q);need(np.isfinite(p).all() and np.min(p[:,2])>=NEAR*0.999999,'invalid clipped metric face')
    uv=p[:,:2]/p[:,2,None]
    need(np.isfinite(uv).all() and np.min(uv)>=-1e-5 and np.max(uv[:,0])<=w+1e-5 and np.max(uv[:,1])<=h+1e-5,'invalid clipped numeric view extent')
    area=abs(float(uv[:,0]@np.roll(uv[:,1],-1)-uv[:,1]@np.roll(uv[:,0],-1)))/2
    if area<=1e-8:return None
    return dict(bbox_px=[round(float(np.clip(uv[:,0].min(),0,w)),8),round(float(np.clip(uv[:,1].min(),0,h)),8),round(float(np.clip(uv[:,0].max(),0,w)),8),round(float(np.clip(uv[:,1].max(),0,h)),8)],forward_depth_m=[round(float(p[:,2].min()),8),round(float(p[:,2].max()),8)],projected_area_px2=round(area,8),clipped_vertices=len(q),projected_vertices_px_depth=[[round(float(u),8),round(float(v),8),round(float(z),8)] for (u,v),z in zip(uv,p[:,2])],authority='FINITE_PROJECTED_SUPPORT_NOT_VISIBILITY_OR_DEPTH_ORDER')

def prepare(env,ep,cam,cp,native,npin,plan,stage,metric):
    """Actual projected numeric work against separately verified immutable inputs."""
    need(env['format']==E.RULES and env['authority']=='REVIEWED_SOURCE_LOCAL_METRIC_INPUTS_ONLY' and env['complete_layout'] is False and env['physical_verified'] is False and env['visual_verified'] is False and env['production_release'] is False,'environment input is not the exact diagnostic source-scope contract')
    need(cam['format']==C.RULES and cam['authority']=='LOCAL_NUMERIC_CAMERA_AND_SOURCE_WORLD_TIMING_CANDIDATE_ONLY' and cam['production_ready'] is False and cam['actual_visibility_verified'] is False and cam['physical_state_verified'] is False and cam['production_release'] is False and not any(q['verdict']=='FAIL' for q in cam['camera_checks']),'foreign/refused camera-world candidate')
    need(native['format']==N.RULES and native['status']=='NUMERIC_CANDIDATE' and native['production_ready'] is False and native['physical_state_verified'] is False and native['production_release'] is False and cam['native']==npin,'foreign/refused local native scope')
    r=plan['scope'];S=stage['stage'];P=r['plan'];M=native['motion'];K=cam['camera'];clock=MotionClock.from_motion(M)
    need(env==E.source_inputs(plan,env['runtime_plan'],stage,env['runtime_stage'],metric,env['metric_return']),'environment input differs from independently rederived source geometry, event or clock binding')
    need(plan['format']==RT.rules(RT.PLAN) and stage['format']==RT.rules(RT.STAGE) and env['runtime_plan']==cam['plan']==native['plan']==stage['plan'] and env['runtime_stage']==cam['stage']==native['stage'] and env['metric_return']==native['metric_return']==stage['metric_return'],'runtime plan/stage/metric identity differs')
    need(env['scene']==cam['scene']==native['scene']==stage['scene']==r['scene'] and env['location']==r['location'] and env['source_event']==cam['source_event']==native['source_event']==stage['source_event']==r['source_event'],'foreign source scene/place/event')
    need(env['source_plan_sha256']==P['plan_sha256'] and env['stage_sha256']==RT.sha(S) and env['source_projection_sha256']==r['source_projection_sha256'] and env['source_units']==r['source_units'] and env['source_events']==r['source_events'],'foreign source plan/projection ledger')
    need(env['global_frames']==cam['global_frames']==native['global_frames']==stage['global_frames']==r['global_frames'] and env['global_native_range']==cam['native_range']==native['native_range']==stage['local_native_range']==r['local_native_range'] and env['local_native_interval']==[0,clock.terminal_i] and env['local_native_samples']==clock.samples_n and clock==MotionClock(S['hz'],S['samples_n'])==MotionClock(K['hz'],K['samples_n']),'foreign local/global source clock')
    need(K['format']=='camera-1' and K['diagnostic_only'] is True and K['parents']==dict(stage_sha256=CAM.sha(S),motion_sha256=CAM.sha(M)),'camera lacks exact current solved native motion and stage')
    w,h=B.size([K['width'],K['height']],'numeric candidate camera canvas',maxv=16384)
    eo=E.index(env['set_objects'],'environment set object');ef=E.index(env['surfaces'],'environment set faces');ep0=E.index(env['props'],'source props');so=E.index(S['objects'],'stage objects');sf=E.index(S['surfaces'],'stage faces');st=E.index(S['things'],'stage props');mo=E.index(M['objects'],'native objects');mf=E.index(M['surfaces'],'native faces')
    need(set(eo)==set(so) and set(ef)==set(sf) and set(ep0)==set(st)==set(M['things']) and set(mo)==set(so)|set(st) and not set(so)&set(st),'missing/foreign native set or movable prop role')
    need(all(eo[i]['stage_geometry']==so[i] for i in eo) and all(ef[i]['stage_geometry']==sf[i]==mf.get(i) for i in ef) and all(ep0[i]['stage_geometry']==st[i] for i in ep0),'stage geometry/role differs from exact source-local input')
    need(all(v['object'] in mo and (i in sf or v['object'] in st) for i,v in mf.items()),'unowned/foreign finite face')
    for i,v in mo.items():
        need(type(v['static']) is bool and len(v['transforms'])==(1 if v['static'] else clock.samples_n),'incomplete native object transform roster')
        if i in so:need(v['static'] and v['transforms']==[dict(p=so[i]['p'],q=so[i]['q'])],'fixed source set transform changed in native motion')
    polys={i:B.polygon(v['local'],i)[0] for i,v in mf.items()}
    groups={};uses=[];views=[];cursor=0;projections=0
    rates=sorted({int(rate) for q in r['global_shots'] for rate in q['window']['exports']});need(rates and set(rates)<={24,48,60},'missing/unsupported exact local delivery rate roster')
    gshots={q['local_shot']:q for q in r['global_shots']};cshots=E.index(K['shots'],'camera shots');ss=E.index(S['shots'],'stage shots');worldshots={q['shot']:q for q in cam['world_timing']['shots']}
    need(len(gshots)==len(r['global_shots']) and len(worldshots)==len(cam['world_timing']['shots']) and set(cshots)==set(ss)==set(gshots)==set(K['samples'])==set(worldshots)=={q['id'] for q in env['shots']},'foreign or missing exact shot roster')
    start=env['global_native_range'][0]
    for q in env['shots']:
        sid=q['id'];lo,hi=q['local_native_half_open'];g=gshots[sid];world=worldshots[sid]
        need(lo==cursor and lo<hi<=clock.terminal_i and q['scene']==env['scene'] and q['location']==env['location'] and cshots[sid]['i']==ss[sid]['i']==world['native_range']==[lo,hi] and g['global_frames']==q['global_frames'] and g['window']['native_range']==q['global_native_half_open']==[start+lo,start+hi] and q['source_units']==g['source_units'],'foreign source/camera/world shot or range');cursor=hi
        rows=K['samples'][sid];need(len(rows)==hi-lo and all(row['i']==i for i,row in enumerate(rows,lo)),'incomplete native camera sample clock')
        clocks={rate:clock.export_step(rate) for rate in rates};need(all(lo%s==hi%s==start%s==0 for s in clocks.values()) and set(g['window']['exports'])=={str(x) for x in rates},'source cut/delivery tick not exactly representable')
        need(all(g['window']['exports'][str(rate)]==[(start+lo)//s,(start+hi)//s] for rate,s in clocks.items()),'global source delivery frame mapping differs')
        per=[]
        for row in rows:
            i=row['i'];shot_rates=[rate for rate,s in clocks.items() if i%s==0]
            matrix=B.projection(row['matrix'],w,h)[0];eye=B.array(row['eye_m'],(3,),'camera eye');target=B.array(row['target_m'],(3,),'camera look');want=CAM.projection(eye,target,row['horizontal_fov_deg'],w,h)
            need(np.allclose(matrix,want,rtol=0,atol=1e-9),'camera matrix differs from independently projected current authored eye/target/lens')
            if not shot_rates:continue
            projections+=len(mf);need(projections<=MAX_PROJECTIONS,'bounded numeric face-work budget exceeded')
            sets=[];props=[]
            for face,v in sorted(mf.items()):
                oid=v['object'];ob=mo[oid];R,t=B.xform(ob,i);verts=polys[face]@R.T+t;proj=clip_face(matrix,verts,w,h)
                mat=ef[face]['material_candidate'] if face in ef else st[oid].get('material');mat=mat if isinstance(mat,str) and mat.strip().lower() not in ('','not stated','unknown','unresolved') else None
                rec=dict(id=face,object=oid,world_vertices_sha256=RT.sha(verts.tolist()),source_geometry_sha256=RT.sha(v),projection=proj,material_candidate=mat,optical_material_verified=False)
                (sets if oid in so else props).append(rec)
            # Geometry-only sharing is within one scene and one exact native
            # shot/source context. Appearance state is unknown, always owed.
            scope=dict(scene=env['scene'],location=env['location'],shot=sid,source_units=q['source_units'],camera_matrix_sha256=RT.sha(row['matrix']),canvas=[w,h],set_faces=sets,prop_faces=props,prop_transform_sha256={p:RT.sha(mo[p]['transforms'][0 if mo[p]['static'] else i]) for p in sorted(st)},source_event_scope=env['environment_source_events'],source_effects_elapsed=[e['event'] for e in env['environment_source_events'] if e['local_effect_i']<=i],appearance_state=None)
            key=RT.sha(scope);job=groups.setdefault(key,dict(id=key,geometry=scope,native_use_ticks=[],authority='NUMERIC_GEOMETRY_GUIDE_ONLY_NO_REUSABLE_ART_OR_PLATE'))
            job['native_use_ticks'].append(i);per.append(key)
            for rate in shot_rates:
                need(len(uses)<MAX_USES,'bounded environment view work uses exceeded');s=clocks[rate];uses.append(dict(job=key,scene=env['scene'],shot=sid,source_units=q['source_units'],local_native_i=i,global_native_i=start+i,rate=rate,local_frame=i//s,global_frame=(start+i)//s))
        views.append(dict(scene=env['scene'],location=env['location'],shot=sid,source_units=q['source_units'],local_native_half_open=[lo,hi],global_native_half_open=q['global_native_half_open'],camera_native_sha256=RT.sha(rows),geometry_job_ids=list(dict.fromkeys(per)),off_subject_actors=world['off_subject_actors'],actual_visibility_verified=False))
    need(cursor==clock.terminal_i and all([x['local_frame'] for x in uses if x['rate']==rate]==list(range(clock.terminal_i//clock.export_step(rate))) for rate in rates),'missing/duplicate delivery geometry use')
    return dict(format=RULES,environment_input=ep,camera_candidate=cp,native_candidate=npin,runtime_plan=env['runtime_plan'],runtime_stage=env['runtime_stage'],source=env['source'],reading=env['reading'],source_event=env['source_event'],scene=env['scene'],location=env['location'],local_native_interval=env['local_native_interval'],global_native_range=env['global_native_range'],delivery_rates=rates,canvas=[w,h],geometry_jobs=list(groups.values()),uses=uses,views=views,source_environment_events=env['environment_source_events'],authoring_template=env['authoring_template'],holds=env['holds']+[dict(role='camera-approval',id=env['scene'],why='actual source-reviewed numerical camera, native movement and world calibration still owed'),dict(role='source-appearance-per-view',id=env['scene'],why='all candidate geometry guides require exact independent clean background/prop art, source palette/light/weather, depth and actual visibility; no guide is a valid plate'),dict(role='effects-per-source-event',id=env['scene'],why='independent source/material/event force and native effect evidence required; no inferred light, wind, wetness or particles')],authority='CURRENT_EXACT_DIAGNOSTIC_SOURCE_LOCAL_NUMERIC_VIEW_WORK_ONLY',actual_visibility_verified=False,physical_verified=False,visual_verified=False,complete_layout=False,production_release=False)

def prior_candidate(m,c,rec,i,module,expected):
    from gateset import Ctx
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',module.WORKER,module.MODE] for o in st.get('makes',[]) if o['id']==i]
    need(ds==[module.declaration(i)] and rec[i][1]['draft'] is True,'exact draft predecessor declaration required')
    with MA.stage_scope(m,c.project,module.MODE,ds[0]):
        F=module.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
        wait([(q['rule'],q['verdict']) for q in F]==expected,'current exact diagnostic predecessor gate refused '+i)
def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'],'exact direct environment and camera diagnostic inputs only')
    need(m.source_ok(),'current original source grant required');by={rec[i][1]['kind']:i for i in ids};ei,ci=by[E.KIND],by[C.KIND]
    prior_candidate(m,c,rec,ei,E,[('TSLE-01','PASS'),('TSLE-02','NEEDS REVIEW')]);prior_candidate(m,c,rec,ci,C,[('TSCW-01','PASS'),('TSCW-02','NEEDS REVIEW')]);MA.active(MODE)
    env,cam=read(rec,ei),read(rec,ci);pi,si,ni=cam['plan']['id'],cam['stage']['id'],cam['native']['id']
    need({pi,si,ni}<=set(PC.selected(rec[ci][1])) and {pi,si,env['metric_return']['id']}<=set(PC.selected(rec[ei][1])),'foreign or guard-only selected canonical local runtime roles')
    need(all(pin(rec,i)==p for i,p in ((pi,cam['plan']),(si,cam['stage']),(ni,cam['native']))) and pin(rec,pi)==env['runtime_plan'] and pin(rec,si)==env['runtime_stage'] and env['source_event']==cam['source_event']==m.d['source']['event'],'stale source/native/scene role')
    need(rec[ni][1]['draft'] and all(not a['draft'] for i,(_,a) in rec.items() if i not in (ei,ci,ni)),'other draft ancestor not authorized')
    mi=env['metric_return']['id'];need(pin(rec,mi)==env['metric_return'],'stale exact local metric input')
    return prepare(env,pin(rec,ei),cam,pin(rec,ci),read(rec,ni),pin(rec,ni),read(rec,pi),read(rec,si),read(rec,mi))
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact environment view-work declaration')
    hits=[x for x in project['stages'] if x.get('makes')==[o] and x.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic local environment view-work scope required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private local environment view-work source read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);MA.require(live,project,MODE,declared)
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d['source']==live.d['source'],'current source or scene scope changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'local environment view-work changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RECEIPT
    return RECEIPT.build(MODE,True,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source/metric/camera numeric view scope only; actual source/environment art/material/physical evidence independent',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current selected source-local environment and actual independently replayed diagnostic native camera',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'environment view-work must stay draft')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale environment view-work record')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong environment view-work output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','local environment view-work differs from independently exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'source-local environment view context changed')
        return [row('TSVE-01','PASS','exact finite candidate geometry/metric camera with all source-owned delivery uses'),row('TSVE-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSVE-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSVE-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-local-environment-view',department='background',purpose=p,applies_to=['studio'],inputs=[E.KIND,C.KIND,KIND],unit='artifact',tolerance='exact source-local numeric finite face/time/camera scope; no visibility, artwork or material qualification',tolerance_source='current reviewed local source geometry and independently replayed diagnostic native camera',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved private source/camera/art authority unavailable; numeric fixtures not live evidence',faults=['scene_environment_graph:test_two_ordinary_static_source_graphs','scene_environment_graph:test_no_scope_no_source_read','scene_environment_views:test_two_source_native_view_jobs','scene_environment_views:test_private_route_and_clipping']) for i,p in [('TSVE-01','exact finite local candidate geometry and complete all-rate source clock work'),('TSVE-02','independently calibrated and sourced environment state, actual visibility/art and approved native camera remain owed')]]
