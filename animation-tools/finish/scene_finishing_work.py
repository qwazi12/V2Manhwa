"""Exact scene-local numerical exposure/finishing work bridge.

Existing ordinary production gates remain authoritative and cannot consume a
relabeled diagnostic. Actual X-sheet cadence and source semantic boundary
replay only; no depth raster, renderer, image, audio or art generation.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from studio import scene_global_department_join as G,scene_department_join as J,media_authority as MA,role_output as RO,production_contract as PCON
from motion import scene_runtime as RT,scene_runtime_motion as N,worker as W
from assets import scene_actor_view_work as V,scene_actor_drawing_work as D
from finish import scene_runtime_sound as S,shot_plan as SH,xsheet as XS,layerplan as LP,speech_performance as SP,production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
from grey3d.motion3_clock import MotionClock
WORKER='finish/scene_finishing_work.py';KIND=MODE='typed-scene-local-finishing-work';RULES=KIND+'-1'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid exact local finishing work identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return Counter(kinds)==Counter({G.KIND:1,J.KIND:1})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact scene finishing work role')
def sha(d):return W.sha(W.canon(d))
def contract_work(cast,audio_mode):
    # Actual existing canonical roles, not a fabricated runnable project.
    # Choose explicit ordinary native Bloodshot target for this work
    # inventory; the owner has yet to approve any render execution profile.
    q=PCON.requirements('typed-text',audio_mode,cast,[24,48,60],character_mode='native-generated')
    core={'plan','layout','stage','motion','camera','shots','exposure','picture','guides','cel-jobs','cel-raw','cel-delivery','cel-observed','cel-painted','cel-transparent','cel-sequence','cel-returns','render-request','native-raster-plan','actor-raster','background-raster','transparent-raster','effect-raster','layer-ledger','renderer-backend','render-candidate','observed-render','sound-plan','sound-editorial','sound-worker','sound-master','world-directives','world-compile','actor-plan','actor-tracks','actor-visibility','approved-native-state-join','prop-continuity','prop-continuity-production','wind-source','wind-contract','wind-pin','wind-field','air-roster','air-spec','air-tracks','source-performance-requirements','source-reaction-scope','source-performance-treatment','background-requests','background-observation','background-catalog','native-obligation-intent','face-hand-frame-proof','face-hand-coverage'}
    pick=[i for i in q if i in core or i.startswith(('preview-','film@','native-amodal-','native-observed-','visual-video@','mux-intent@','semantic-review-jobs@'))]
    need(core<=set(q),'actual native finishing canonical production contracts missing')
    return [dict(role=i,department=q[i].department,artifact_kinds=list(q[i].kinds),mode=q[i].mode,direct=list(q[i].direct),guards=list(q[i].guard_direct),workers=list(q[i].workers),rate=q[i].rate,status='HOLD_EXACT_ORDINARY_PRODUCTION_ANCESTRY_AND_INDEPENDENT_AUTHORITY') for i in pick]
def visual_shot_scope(P,st,m,intent):
    speech=SP.treatment(P,intent)
    visual_shots=dict(format='scene-local-visual-shot-clock-1',shots=[dict(id=q['id'],i=q['i']) for q in st['shots']],parents=dict(plan=P['plan_sha256'],stage=sha(st),motion=sha(m)),source_speech=speech,narration=None,dialogue=None,ordinary_shot_plan_approved=False)
    ordinary_shots=None;holds=[]
    if intent['narration']=='wordless':
        try:ordinary_shots=SH.derive(P,st,m,intent)
        except (ValueError,KeyError,TypeError,AttributeError) as e:holds.append('ORDINARY_SHOT_PLAN_HELD:'+str(e)[:180])
    else:holds.append('EXACT_ORIGINAL_LOCAL_NARRATOR_ALIGNMENT_AND_ORDINARY_SHOT_PLAN_SUCCESSOR_OWED')
    return speech,visual_shots,ordinary_shots,holds

def scope(global_doc,gpin,join,jpin,plan,stage,native,camera,drawing,view,sound,rigs):
    need(global_doc['format']==G.RULES and global_doc['authority']=='EXACT_GLOBAL_SOURCE_DEPARTMENT_WORK_ROSTER_ONLY' and global_doc['production_ready'] is False and global_doc['production_release'] is False,'exact complete current global source work only')
    need(join['format']==J.RULES and join['authority']=='EXACT_DIAGNOSTIC_SCENE_DEPARTMENT_DEPENDENCY_ROSTER_ONLY' and join['production_ready'] is False and join['production_release'] is False,'exact current nine-role local department scope only')
    need(gpin['kind']==G.KIND and jpin['kind']==J.KIND and gpin['sha256']==W.sha(W.canon(global_doc)+b'\n') and jpin['sha256']==W.sha(W.canon(join)+b'\n'),'stale exact global/local work bytes')
    sid=join['scene'];r=next((x for x in global_doc['scenes'] if x['scene']==sid),None)
    need(r is not None and r['join']==jpin and r['roles']==join['roles'] and r['global_native_range']==join['global_native_range'] and r['source_units']==join['source_units'] and r['source_events']==join['source_events'],'foreign or omitted exact local join in global source roster')
    p=plan['scope'];P=p['plan'];st=stage['stage'];m=native['motion'];cam=camera['camera'];clk=MotionClock.from_motion(m)
    roles0=join['roles']
    for k,q in zip(('plan','stage','motion','camera_world','actor_drawing','actor_view','sound'),(plan,stage,native,camera,drawing,view,sound)):
        need(roles0[k]['sha256']==W.sha(W.canon(q)+b'\n'),'stale exact local finishing role '+k)
    need(p['work']==global_doc['metric_work'] and p['scene']==stage['scene']==native['scene']==camera['scene']==drawing['scene']==view['scene']==sound['scene']==sid and p['source_event']==join['source_event']==global_doc['source_event'],'foreign exact local source scope')
    need(native['status']=='NUMERIC_CANDIDATE' and native['plan']==roles0['plan'] and native['stage']==roles0['stage'] and camera['native']==drawing['motion_candidate']==view['native']==roles0['motion'] and view['drawing_work']==roles0['actor_drawing'] and view['camera_candidate']==roles0['camera_world'] and stage['plan']==roles0['plan'] and sound['plan']==roles0['plan'] and sound['stage']==roles0['stage'],'foreign exact local finishing input roles')
    need(not any(x['verdict']=='FAIL' for x in native['checks']+camera['camera_checks']) and all(q['production_release'] is False for q in (native,camera,drawing,view,sound)) and not any(q['production_ready'] for q in (native,camera,drawing,view)) and camera['actual_visibility_verified'] is False and view['chosen_exposures'] is False and sound['actual_audio_verified'] is False,'refused or promoted diagnostic cannot prepare finishing')
    lo,hi=join['global_native_range'];need(clk.terminal_i==hi-lo and stage['local_native_range']==native['native_range']==view['native_range']==join['global_native_range'] and sound['global_editorial_native_range']==[lo,hi],'wrong actual native and editorial clock')
    need(set(rigs)==set(m['skeletons']) and all(W.sha(W.canon(rigs[i]))==m['skeletons'][i]['sha256'] for i in rigs),'foreign local canonical source rig')
    intent=sound['global_audio_intent'];speech,visual_shots,ordinary_shots,holds=visual_shot_scope(P,st,m,intent)
    holds+=['INDEPENDENT_ACTUAL_SOURCE_PHYSICAL_AND_NATIVE_CAMERA_QUALIFICATION_REQUIRED','CURRENT_APPROVED_ORDINARY_PLAN_STAGE_MOTION_CAMERA_AND_WORLD_ANCESTRY_REQUIRED','ACTUAL_EXPOSURE_AND_DIRECTIONAL_ART_REVIEW_REQUIRED','ACTUAL_NUMERICAL_PICTURE_PLAN_AND_INDEPENDENT_PREVIEW_PHYSICAL_DRAWING_PROOF_REQUIRED','ACTUAL_CEL_PROVIDER_ART_BACKGROUND_EFFECT_LAYER_AND_VISUAL_QC_REQUIRED']
    shot_input=ordinary_shots or dict(visual_shots,dialogue=[])
    allowed=speech['mode'] in ('narrator_only','no_source_speech') and (not speech['events'] or speech['mode']=='narrator_only')
    exposure=None;checks=[];rows=[];parts={};status='HOLD_SOURCE_SEMANTIC_EXPOSURE'
    guides={q['native']:q for q in view['guide_rows']};actors={q['source_entity']:q for q in drawing['actors']}
    if allowed:
        try:
            exposure=XS.build(m,shot_input,motion_sha=sha(m),source_plan=P)
            checks=XS.check(exposure,m,shot_input,motion_sha=sha(m),source_plan=P)
            if any(q['verdict']=='FAIL' for q in checks):
                holds.append('ACTUAL_XSHEET_INDEPENDENT_NUMERICAL_CHECK_REFUSED');exposure=None
            else:
                status='NUMERIC_EXPOSURE_CANDIDATE'
                for a,draws in exposure['drawings'].items():
                    for q in draws:
                        i=q['i'];g=guides.get(i);need(g is not None and g['shot']==q['shot'],'proposed exposure has no exact local camera guide')
                        x=next(z for z in g['actors'] if z['source_entity']==a);need(x['pose_sha256']==sha(m['samples'][i]['actors'][a]) and x['rig']==actors[a]['rig'] and x['pack']==actors[a]['pack'] and x['geometry']['chosen_view'] is None,'foreign source-local exposure pose/actor or approved view assertion')
                        rows.append(dict(id=sid+':'+q['id'],actor=a,shot=q['shot'],drawn_i=i,until_i=q['until'],global_drawn_i=lo+i,pose_sha256=x['pose_sha256'],camera_sha256=g['camera_sha256'],rig=x['rig'],pack=x['pack'],appearance_sha256=x['appearance_sha256'],drawing_class=q['class'],reason=q['why'],source_view_work=roles0['actor_view'],art_approved=False,exposure_approved=False))
                need(set(exposure['rates'])=={'24','48','60'},'actual exposure lost delivery rate')
                for rate,R in exposure['rates'].items():
                    h=clk.export_step(int(rate));want=join['delivery'][rate];need([q['i'] for q in R['frames']]==want['local_native_ticks'] and [q['n']+lo//h for q in R['frames']]==list(range(*want['global_frame_range'])),'actual local exposure global export clock differs')
        except (ValueError,KeyError,TypeError,AttributeError,XS.Bad) as e:
            exposure=None;rows=[];status='HOLD_SOURCE_SEMANTIC_EXPOSURE';holds.append('ACTUAL_XSHEET_SOURCE_SEMANTIC_REFUSED:'+str(e)[:200])
    else:holds.append('DIEGETIC_OR_UNRESOLVED_SOURCE_SPEECH_EXPOSURE_NEEDS_INDEPENDENT_MOUTH_TIMING')
    # Named canonical body layers from the existing picture plan kernel,
    # without running layerplan.build's depth-picture rasterization.
    for a,rig in sorted(rigs.items()):
        try:parts[a]=dict(parts=LP.parts_of(a,rig),actual_depth_or_mask=None,production_approved=False)
        except (ValueError,KeyError,TypeError,LP.Bad) as e:parts[a]=dict(parts=None,hold='source canonical picture-part geometry refused: '+str(e)[:180],production_approved=False)
    return dict(format=RULES,authority='EXACT_SCENE_LOCAL_NUMERICAL_EXPOSURE_AND_FINISHING_PREREQUISITES_ONLY',global_work=gpin,local_join=jpin,scene=sid,source_event=join['source_event'],source=join['source'],reading=join['reading'],global_native_range=join['global_native_range'],global_frames=join['global_frames'],roles=roles0,
        visual_shot_clock=visual_shots,ordinary_shot_plan_candidate=ordinary_shots,exposure_status=status,exposure_candidate=exposure,exposure_checks=checks,proposed_drawing_uses=rows,picture_part_scope=parts,canonical_contract_target=dict(character_mode='native-generated',target_renderer='bloodshot',sound_mode='procedural',approved=False,required_roles=contract_work(sorted(rigs),intent['narration'])),holds=holds,
        native_motion_approved=False,exposure_approved=False,actual_visibility_verified=False,actual_picture_plan_built=False,provider_authorized=False,production_ready=False,production_release=False)

def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact selected current global and local department work required')
    gi=next(i for i in ids if rec[i][1]['kind']==G.KIND);ji=next(i for i in ids if rec[i][1]['kind']==J.KIND)
    for i,mod,r1,r2 in ((gi,G,'TSGD-01','TSGD-02'),(ji,J,'TSDJ-01','TSDJ-02')):
        o=mod.declaration(i);ds=[q for st in c.project['stages'] if st.get('run')==['{py}',mod.WORKER,mod.MODE] for q in st.get('makes',[]) if q['id']==i]
        need(ds==[o] and rec[i][1]['draft'],'exact prior private draft department proof required')
        with MA.stage_scope(m,c.project,mod.MODE,o):
            rows=mod.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([(q['rule'],q['verdict']) for q in rows]==[(r1,'PASS'),(r2,'NEEDS REVIEW')],'current exact department replay and mandatory independent holds required')
    MA.active(MODE);G0=read(rec,gi);J0=read(rec,ji)
    need(ji in PC.selected(rec[gi][1]) and J0['source_event']==m.d['source']['event'],'local join is not the current exact selected global source scope')
    refs=J0['roles'];names=('plan','stage','motion','camera_world','actor_drawing','actor_view','sound')
    need(all(refs[k]['id'] in PC.selected(rec[ji][1]) and refs[k]==pin(rec,refs[k]['id']) for k in names),'foreign current selected local role')
    p,z,n,c0,d,v,sw=[read(rec,refs[k]['id']) for k in names]
    by={q['sha256']:q for q in n['rigs']};need(len(by)==len(n['rigs']),'ambiguous source rig identity')
    rigs={}
    for i,r in n['motion']['skeletons'].items():
        a=by[r['sha256']];need(a==pin(rec,a['id']) and rec[a['id']][1]['kind']=='skeleton' and not rec[a['id']][1]['draft'],'foreign current approved canonical rig')
        raw=rec[a['id']][0].read_bytes();need(W.sha(raw)==a['sha256'],'rig bytes changed')
        rigs[i]=W.exact_json(raw,'canonical source rig')
    return scope(G0,pin(rec,gi),J0,pin(rec,ji),p,z,n,c0,d,v,sw,rigs)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact scene finishing work declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic scene finishing work candidate declaration required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private scene finishing work source read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current local native source changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'scene finishing work candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,True,declared,b,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently replayed actual scene finishing work candidate, no physical/visual production qualification',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact global/local source department work and numerical exposure replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'native local candidate must remain draft')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale scene finishing work candidate')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local native output path')
        # Prior diagnostic work remains draft and must be independently replayed.
        # Do not substitute this output for an input.
        q={i:r for i,r in rec.items() if i!=c.id}
        d=derive(m,c,q,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','scene finishing work candidate differs from actual independent replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current local native source ancestry changed')
        return [row('TSFW-01','PASS','exact numerical local finishing work and independently held exposure/visual/source authority'),row('TSFW-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSFW-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSFW-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-local-finishing-work',department='exposure',purpose=p,applies_to=['studio'],inputs=[G.KIND,J.KIND,KIND],unit='artifact',tolerance='exact current local source scene and numeric exposure proposal plus actual canonical finishing dependency roles; no art, depth raster, media or production clearance',tolerance_source='current independent source department work, exact native clock, numeric exposure kernel and canonical role contract',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved current private media and source-calibrated production authority unavailable; numerical controls only',faults=['scene_finishing_work:test_two_actual_scene_exposure_proposals','scene_finishing_work:test_private_read_refused']) for i,p in [('TSFW-01','actual numeric source-local finishing exposure preparation'),('TSFW-02','independent production physical visual and source authority held')]]
