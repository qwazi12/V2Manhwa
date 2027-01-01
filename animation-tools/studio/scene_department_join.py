"""Current exact scene-local department dependency roster.

A diagnostic work join, never a completed film, physical readiness, art,
actual audio or owner release. Every departmental predecessor must preserve
its independently rederived hold; a same-named scene from another source or
a different native clock is not substitutable.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import scene_runtime as RT,scene_runtime_motion as N,scene_runtime_camera as C,scene_runtime_physical_work as F,worker as W
from world import scene_environment_views as E,precipitation_coordinator as TREE
from assets import scene_actor_drawing_work as A,scene_actor_view_work as V
from finish import scene_runtime_sound as S,production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from grey3d.motion3_clock import MotionClock
WORKER='studio/scene_department_join.py';KIND=MODE='typed-scene-runtime-department-join';RULES=KIND+'-2'
need=PC.need
ROLES={'plan':RT.PLAN,'stage':RT.STAGE,'motion':N.KIND,'camera_world':C.KIND,'actor_drawing':A.KIND,'environment_views':E.KIND,'sound':S.KIND,'physical':F.KIND,'actor_view':V.KIND}
DRAFTS={'motion':(N,'TSRM-01','TSRM-02'),'camera_world':(C,'TSCW-01','TSCW-02'),'actor_drawing':(A,'TSAW-01','TSAW-02'),'environment_views':(E,'TSVE-01','TSVE-02'),'sound':(S,'TSRS-01','TSRS-02'),'physical':(F,'TSRP-01','TSRP-02'),'actor_view':(V,'TSAV-01','TSAV-02')}
def declaration(i):
    need(PC.AD.ident(i),'invalid exact scene department join output identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return Counter(kinds)==Counter(ROLES.values())
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact scene department work')
def sha(x):return W.sha(W.canon(x))
def index(rows,key):
    d={x[key]:x for x in rows};need(len(d)==len(rows),'duplicate departmental identity '+key);return d

def scope(d,pins):
    """Pure cross-department scope reconciliation, not signature evidence."""
    need(set(d)==set(pins)==set(ROLES) and all(pins[k]['kind']==v for k,v in ROLES.items()) and len({p['id'] for p in pins.values()})==len(pins),'missing, substituted or duplicated exact department role')
    P,Z,N0,C0,A0,E0,S0,F0,V0=(d[k] for k in ROLES);p=P['scope'];scene=p['scene'];event=p['source_event'];gf=p['global_frames'];go=p['local_native_range'];a,b=go;end=b-a
    need(P['format']==RT.rules(RT.PLAN) and P['authority']=='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY' and Z['format']==RT.rules(RT.STAGE) and Z['plan']==pins['plan'],'exact current source-local plan/stage required')
    need(all(q['scene']==scene and q['source_event']==event for q in (Z,N0,C0,A0,E0,S0,F0,V0)),'mixed scene or original source event')
    need(all(q['plan']==pins['plan'] and q['stage']==pins['stage'] for q in (N0,C0,A0,S0,F0,V0)) and E0['runtime_plan']==pins['plan'] and E0['runtime_stage']==pins['stage'],'foreign current local plan/stage role')
    need(N0['metric_return']==Z['metric_return']==p['metric_return']==F0['metric_return']==S0['metric_return'],'foreign local documentary metric scope')
    need(N0['format']==N.RULES and N0['status']=='NUMERIC_CANDIDATE' and N0['motion'] is not None and not N0['refusals'] and not any(x['verdict']=='FAIL' for x in N0['checks']),'no current actual numerical native candidate')
    need(C0['format']==C.RULES and C0['native']==pins['motion'] and A0['format']==A.RULES and A0['motion_candidate']==pins['motion'] and E0['format']==E.RULES and E0['native_candidate']==pins['motion'] and E0['camera_candidate']==pins['camera_world'] and S0['format']==S.RULES and F0['format']==F.RULES and F0['candidate']==pins['motion'] and V0['format']==V.RULES and V0['native']==pins['motion'] and V0['drawing_work']==pins['actor_drawing'] and V0['camera_candidate']==pins['camera_world'],'mixed motion or camera department predecessor')
    need(all(q.get('production_release') is False for q in d.values()) and all(q.get('production_ready') is False for q in (N0,C0,A0,F0,V0)) and S0['production_blocking'] is True and E0['complete_layout'] is False,'department work cannot claim production readiness')
    need(N0['physical_state_verified'] is False and C0['physical_state_verified'] is False and C0['actual_visibility_verified'] is False and E0['actual_visibility_verified'] is False and E0['physical_verified'] is False and E0['visual_verified'] is False and S0['actual_audio_verified'] is False and F0['physical_support_verified'] is False and A0['provider_authorized'] is False and all(V0[k] is False for k in ('chosen_exposures','art_approved','provider_authorized')),'department work contains unauthorized physical, art or audio assertion')
    clk=MotionClock.from_motion(N0['motion'])
    need(clk.terminal_i==end and all(q['global_frames']==gf for q in (Z,N0,C0,A0,F0,V0)) and Z['local_native_range']==N0['native_range']==C0['native_range']==A0['native_range']==V0['native_range']==E0['global_native_range']==S0['global_editorial_native_range']==go,'mixed global editorial/native scene interval')
    need(E0['local_native_interval']==S0['local_native_range']==F0['native_i']==[0,end] and C0['world_timing']['native_terminal_i']==A0['clock']['terminal_i']==end and A0['motion_sha256']==sha(N0['motion']) and F0['motion_sha256']==sha(N0['motion']),'mixed local native terminal, actors or motion bytes')
    need(S0['global_samples']==[a*200,b*200] and S0['local_samples']==[0,end*200] and S0['source_units']==p['source_units'] and {x['event'] for x in S0['source_events']}==set(p['source_events']) and len(S0['source_events'])==len(p['source_events']),'foreign local sound source coverage or 48k clock')
    need(E0['source']==p['source'] and E0['reading']==p['reading'] and E0['location']==S0['location']==p['location'],'foreign original source/location')
    shots=index(p['plan']['shots'],'id');ast=index(A0['shots'],'shot');est=index(E0['views'],'shot');cst=index(C0['world_timing']['shots'],'shot')
    need(set(shots)==set(ast)==set(est)==set(cst)==set(C0['camera']['samples']),'missing or duplicated departmental source shot')
    for i,q in shots.items():
        lo,hi=[x*10 for x in q['f']]
        need(ast[i]['native']==est[i]['local_native_half_open']==cst[i]['native_range']==[lo,hi] and ast[i]['source_units']==est[i]['source_units']==q['units'] and est[i]['global_native_half_open']==[a+lo,a+hi] and len(C0['camera']['samples'][i])==hi-lo,'local department shot/time/source mismatch')
    need(E0['delivery_rates']==[24,48,60] and set(A0['clock']['export_frames'])=={'24','48','60'},'all delivery rates required')
    per_rate={};guide_uses={}
    for rate in (24,48,60):
        h=clk.export_step(rate);ticks=list(clk.full_export(rate));need(a%h==0 and b%h==0,'global cut off requested rate grid')
        ar=A0['clock']['export_frames'][str(rate)];er=[q for q in E0['uses'] if q['rate']==rate]
        want=[(i,a+i,(a+i)//h,next(s for s,q in cst.items() if q['native_range'][0]<=i<q['native_range'][1])) for i in ticks]
        need([(q['native'],q['global_native'],q['frame'],q['shot']) for q in ar]==want and [(q['local_native_i'],q['global_native_i'],q['global_frame'],q['shot']) for q in er]==want,'local drawing/environment delivery frame coverage differs')
        for i,gi,frame,sid in want:guide_uses.setdefault(i,[]).append(dict(rate=rate,frame=frame))
        per_rate[str(rate)]=dict(frames=len(ticks),global_frame_range=[a//h,b//h],local_native_ticks=ticks)
    actors={q['source_entity'] for q in A0['actors']};need(len(actors)==len(A0['actors']) and actors=={q['id'] for q in Z['stage']['people']}==set(F0['actor_scope'])==set(N0['motion']['skeletons']),'local actor drawing/physical roster differs')
    guides=V0['guide_rows'];need([q['native'] for q in guides]==sorted(guide_uses) and V0['canvas']==E0['canvas'],'missing/extra actor view native export union or canvas')
    for q in guides:
        i=q['native'];sid=next(s for s,r in cst.items() if r['native_range'][0]<=i<r['native_range'][1]);lo=cst[sid]['native_range'][0]
        need(q['global_native']==a+i and q['shot']==sid and q['export_uses']==guide_uses[i] and q['camera_sha256']==sha(C0['camera']['samples'][sid][i-lo]),'foreign actor view camera/scene/export use')
        need({r['source_entity'] for r in q['actors']}==actors and len(q['actors'])==len(actors),'missing actor view scope')
        for r in q['actors']:
            who=r['source_entity'];ar=next(v for v in A0['actors'] if v['source_entity']==who)
            need(r['pose_sha256']==ar['pose_ticks'][i]['pose_sha256'] and r['appearance_sha256']==ar['appearance_sha256'] and r['pack']==ar['pack'] and r['rig']==ar['rig'],'foreign actor view pose/appearance/rig')
            need(r['geometry']['chosen_view'] is None and r['geometry']['actual_visibility'] is None and r['geometry']['occlusion_verified'] is False,'unapproved actor view or visibility')
    need(set(V0['exposure_review'])==actors,'missing actor exposure review')
    for i,review in V0['exposure_review'].items():
        need(review==V.obligations(next(q for q in A0['actors'] if q['source_entity']==i),A0['shots'],clk),'actor exposure review differs from exact source boundaries/pose grid')
    need(set(F0['source_actions'])=={q['id'] for q in Z['stage']['requests']},'local source action physical work missing')
    holds={k:d[k].get('holds') for k in ('motion','environment_views','actor_drawing','actor_view','sound')}
    need(all(holds[k] for k in holds) and C0['world_timing']['holds'] and F0['status']=='HOLD_INDEPENDENT_LOCAL_PHYSICAL_CALIBRATION','missing explicit departmental hold')
    holds['camera_world']=C0['world_timing']['holds'];holds['physical']=dict(status=F0['status'],source_authority=F0['source_authority'],required={i:q['required'] for i,q in F0['source_actions'].items()})
    deps=[
        ('physical-source-calibration','physics',['motion','physical'],['CURRENT_INDEPENDENT_BODY_WORLD_MATERIAL_AND_CONTINUOUS_CONTACT_FORCE']),
        ('approved-native-motion','animation',['motion','physical'],['ACTUAL_SOURCE_CALIBRATED_NATIVE_MOTION_AND_CURRENT_INDEPENDENT_CHECKS']),
        ('approved-camera-world','camera',['camera_world','motion','physical'],['ACTUAL_SOURCE_CALIBRATED_CAMERA_AND_WORLD_STATE_VISIBILITY']),
        ('actor-view-drawing-exposure','character-design',['actor_drawing','actor_view','camera_world'],['EXACT_LOCAL_DIRECTIONAL_VIEW_AND_FULL_BODY_EXPOSURE_REVIEW','CURRENT_ART_AND_INDEPENDENT_ANATOMY_EXPRESSION_HAND_QA']),
        ('environment-art-and-projection','background',['environment_views','camera_world'],['ACTUAL_SOURCE_APPROVED_PLATE_PROP_DEPTH_LIGHT_EFFECT_AND_OCCLUSION']),
        ('sound-assets-and-mix','sound',['sound','motion','physical'],['ACTUAL_SOURCE_AUTHORIZED_AUDIO_ASSETS_NARRATOR_CUE_CLOCK_MIX_LISTENING']),
        ('render-and-final-review','finishing',['actor_drawing','actor_view','environment_views','camera_world','sound','physical'],['ACTUAL_ALL_RATE_RENDER_DECODE_SEMANTIC_AND_OWNER_RELEASE'])]
    jobs=[]
    for i,department,ks,req in deps:
        jobs.append(dict(job=scene+':'+i,department=department,selected_work=[pins[k] for k in ks],required_independent=req,state='HOLD_NOT_YET_APPROVED'))
    return dict(format=RULES,authority='EXACT_DIAGNOSTIC_SCENE_DEPARTMENT_DEPENDENCY_ROSTER_ONLY',scene=scene,location=p['location'],source_event=event,source=p['source'],reading=p['reading'],source_units=p['source_units'],source_events=p['source_events'],global_frames=gf,global_native_range=go,local_native_range=[0,end],global_audio_samples=S0['global_samples'],local_audio_samples=S0['local_samples'],delivery=per_rate,roles=pins,shots=[dict(id=i,local_native_range=cst[i]['native_range'],source_units=q['units']) for i,q in shots.items()],actors=sorted(actors),department_holds=holds,required_work=jobs,production_ready=False,production_release=False,actual_audio_verified=False,actual_visibility_verified=False,physical_state_verified=False)

def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'],'exact direct all local department roles, no guard-only substitute')
    need(m.source_ok(),'current owner source required')
    by={rec[i][1]['kind']:i for i in ids};ri={k:by[v] for k,v in ROLES.items()}
    # Prior work is intentionally draft, so require actual independent
    # current two-finding technical+HOLD witnesses, not PC.approved on draft.
    PC.approved(c,m,[ri['plan'],ri['stage']]);RT.prior_gate(c,m,rec,ri['plan'],RT,RT.PLAN);RT.prior_gate(c,m,rec,ri['stage'],RT,RT.STAGE)
    for k,(mod,r1,r2) in DRAFTS.items():
        i=ri[k];o=mod.declaration(i);ds=[x for st in c.project['stages'] if st.get('run')==['{py}',mod.WORKER,mod.MODE] for x in st.get('makes',[]) if x['id']==i]
        need(ds==[o] and rec[i][1]['draft'] is True,'exact prior draft department producer required '+k)
        with MA.stage_scope(m,c.project,mod.MODE,o):
            rows=mod.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
            PC.wait([(q['rule'],q['verdict']) for q in rows]==[(r1,'PASS'),(r2,'NEEDS REVIEW')],'current department technical replay and physical/visual hold required '+k)
    MA.active(MODE)
    d={k:read(rec,i) for k,i in ri.items()};pins={k:pin(rec,i) for k,i in ri.items()}
    need(d['plan']['scope']['source_event']==m.d['source']['event'],'foreign current original source event')
    return scope(d,pins)
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact scene department join declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic scene department join candidate declaration required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private scene department join source read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current local native source changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'scene department join candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,diagnostic=True,output={**declared,'sha256':W.sha(b)},selected=[pin(rec,i) for i in selected],guards=[pin(rec,i) for i in guards],production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently replayed actual scene department join candidate, no physical/visual production qualification',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact source-local plan/stage, diagnostic motion/camera/actor/env/sound/physical work',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'native local candidate must remain draft')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale scene department join candidate')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local native output path')
        # Prior diagnostic work remains draft and must be independently replayed.
        # Do not substitute this output for an input.
        q={i:r for i,r in rec.items() if i!=c.id}
        d=derive(m,c,q,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','scene department join candidate differs from actual independent replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current local native source ancestry changed')
        return [row('TSDJ-01','PASS','exact current same-source scene department work and timing replay'),row('TSDJ-02','NEEDS REVIEW',d['department_holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSDJ-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSDJ-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-runtime-departments',department='planning',purpose=p,applies_to=['studio'],inputs=[*ROLES.values(),KIND],unit='artifact',tolerance='exact current same-source scene, native/export/audio clock and departmental work scope; no production clearance',tolerance_source='current independent source-local runtime and actual diagnostic department witnesses',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual current approved private source art and physical evidence unavailable; pure numeric work scope does not confer production authority',faults=['scene_department_join:test_two_actual_source_department_scopes','scene_department_join:test_private_read_refused']) for i,p in [('TSDJ-01','exact local department prerequisites and timeline'),('TSDJ-02','all independent production work and approval held')]]
