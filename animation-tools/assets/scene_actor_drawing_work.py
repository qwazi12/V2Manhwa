"""Exact image-free actor work preparation from source-local native candidate.

No camera/visibility/pose drawing decision before approved qualified motion,
camera and exposure. This is an explicit diagnostic departmental input only:
no material acquisition, provider, render, drawing or release authorization.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from motion import scene_runtime as RT,scene_runtime_motion as N,worker as W,source_transition as TR
from plan import scene_metric_work as LM,scene_intrinsic_binding as I
from assets import design_adoption as DA,pack as PK
from grey3d.motion3_clock import MotionClock,exact_index,rational
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from world import precipitation_coordinator as TREE
WORKER='assets/scene_actor_drawing_work.py'
KIND=MODE='typed-scene-runtime-actor-drawing-work'
RULES=KIND+'-1'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid exact scene actor work identifier')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    q=Counter(kinds);n=q.pop('asset-pack',0)
    return n>0 and q==Counter({RT.PLAN:1,RT.STAGE:1,N.KIND:1,I.KIND:1,'skeleton':n})

def sha(obj):return W.sha(W.canon(obj))
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact source-local actor drawing metadata')
def unique(rows,k):
    d={r[k]:r for r in rows};need(len(d)==len(rows),'duplicate actor/asset identity');return d
def art(row):
    a=row['art'];need(type(a) is dict and W.ishex(a.get('sha256')) and isinstance(a.get('file'),str),'missing exact current approved part artwork descriptor')
    return a

def asset_scope(actor,pack,rig):
    need(actor['asset_actor']==DA.stable_actor(actor['canonical_entity'])==pack['actor']==rig['character'] and pack['format']==PK.PACK and pack['active_state']==actor['state'] and pack['sheet']['sha256']==actor['sheet']['sha256'] and pack['skeleton']['sha256']==actor['rig']['sha256'] and sha(rig)==actor['source_geometry_sha256'],'foreign actor wardrobe, C2/C3 or canonical native geometry')
    body=unique(pack['body'],'part');need(set(body)==set(rig['parts']),'missing/foreign exact canonical body parts')
    for k,b in body.items():
        want=rig['parts'][k]
        need(b['actor']==actor['asset_actor'] and b['side']==PK.side_of(k) and b['socket']==want['frame'] and b['geometry']==want and b['material'] in pack['materials'],'foreign body actor/side/socket/material/geometry')
        art(b)
    feet=pack['feet'];need(len(feet)==4 and {(f['side'],f['view']) for f in feet}=={(s,v) for s in 'LR' for v in ('sole','profile')},'incomplete approved directional feet')
    for f in feet:
        need(f['part']==f['side']+'foot' and f['socket']==rig['parts'][f['part']]['frame'],'wrong foot side/socket');art(f)
    st=unique(pack['states'],'id');need(actor['state'] in st,'exact source wardrobe state missing')
    active=st[actor['state']]
    for part in active['costume']:
        need(part['material'] in pack['materials'] and part['anchor'] in {j['name'] for j in rig['joints']},'foreign costume material/socket');art(part)
    need(len({(p['name'],p['side']) for p in active['costume']})==len(active['costume']),'duplicate costume source identity')
    hair=active['hair'];need(hair['anchor']=='head' and hair['status'] in ('present','absent'),'unknown hair state')
    if hair['status']=='present':need(hair['material'] in pack['materials'],'foreign hair material');art(hair)
    else:need(hair['art'] is None and hair['material'] is None,'absent state contains hair art')
    sv=pack['source_views'];turn=sv['turnarounds'];expr=sv['expressions'];hands=sv['hands']
    need(set(turn)=={'front','side','back','threequarter'} and 'neutral' in expr and {(x['side'],x['face']) for x in hands}=={(s,f) for s in 'LR' for f in ('palm','back')},'incomplete exact source views/expressions/hands')
    # Binding descriptors only; these are not projected layers, visible masks,
    # independent shot art or permission to use an alternate direction.
    return dict(body=body,feet=feet,costume=active['costume'],hair=hair,source_views=sv,materials=pack['materials'],prop_references=pack['props'])

def prepare(P,pp,S,sp,C,cp,work,wp,intrinsic,ip,assets):
    need(P['format']==RT.rules(RT.PLAN) and P['authority']=='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY' and S['format']==RT.rules(RT.STAGE) and S['plan']==pp and C['format']==N.RULES and C['plan']==pp and C['stage']==sp,'foreign local runtime plan/stage/candidate')
    p=P['scope'];scene=p['scene'];event=p['source_event']
    need(S['scene']==C['scene']==scene and S['source_event']==C['source_event']==event==work['source_event']==intrinsic['source_event'] and S['metric_return']==C['metric_return']==p['metric_return'] and S['work']==p['work']==wp and work['intrinsic']==ip,'foreign exact original source scene/metric/intrinsic')
    need(intrinsic['format']==I.RULES and intrinsic['asset_identity_authority']=='EXACT_CURRENT_INTRINSIC_SOURCE_BINDINGS_ONLY' and not intrinsic['physical_state_verified'] and not intrinsic['provider_authorized'],'unapproved intrinsic source claim')
    need(C['authority']=='NUMERICAL_NATIVE_LOCAL_CANDIDATE_ONLY' and C['status']=='NUMERIC_CANDIDATE' and C['motion'] is not None and not C['refusals'] and C['holds'] and all(C[k] is False for k in ('production_ready','physical_state_verified','physical_support_verified','production_release')) and not any(r['verdict']=='FAIL' for r in C['checks']),'refused or wrongly promoted local motion candidate')
    need(p['global_frames']==S['global_frames']==C['global_frames'] and p['local_native_range']==S['local_native_range']==C['native_range'],'foreign scene clock')
    W0=unique(work['scenes'],'scene')[scene];need(W0['source_plan_sha256']==p['plan']['plan_sha256'] and W0['source_events']==p['source_events'] and W0['global_frames']==p['global_frames'],'wrong current local source work')
    from assets.scene_performance_work import source_scene
    from finish import performance_exposure as PE
    source_scene(intrinsic,work,ip,p['plan'],p['plan']);pl=p['plan'];st=S['stage'];m=C['motion'];transition=TR.scope(pl,st,m);need(transition==C['source_transition'],'stale exact native source transitions')
    clk=MotionClock.from_motion(m);base=rational(pl['timing']['hz']);per=exact_index(clk.hz/base,'scene native ratio')
    need(C['native_range']==[f*per for f in p['global_frames']] and C['native_range'][1]-C['native_range'][0]==clk.terminal_i,'scene export/local native clock mismatch')
    people=unique(st['people'],'id');local=unique(W0['actor_intrinsics'],'source_entity');baseactors=unique(intrinsic['actors'],'source_entity')
    need(set(people)==set(local)==set(assets)==set(m['skeletons']),'missing/foreign local actor')
    shots=[];cursor=0
    for q in pl['shots']:
        lo,hi=(f*per for f in q['f']);need(lo==cursor and hi>lo,'source-local shot range gap/overlap')
        shots.append(dict(shot=q['id'],scene=scene,local_frames=q['f'],global_frames=[p['global_frames'][0]+f for f in q['f']],native=[lo,hi],source_actions=q['actions'],source_units=q['units'],view_intent=dict(size=q['size'],angle=q['angle'],part=q['part'],focus=q['focus'],off_camera=q['off_camera']),visibility_verified=False));cursor=hi
    need(cursor==clk.terminal_i,'incomplete source-local shot coverage')
    exports={}
    for rate in (24,48,60):
        offset=exact_index(rational(p['global_frames'][0])*rate/base,'global local scene cut')
        exports[str(rate)]=[dict(frame=offset+k,native=i,global_native=C['native_range'][0]+i,shot=next(q['shot'] for q in shots if q['native'][0]<=i<q['native'][1])) for k,i in enumerate(clk.full_export(rate))]
    rows=[]
    for i,a in sorted(local.items()):
        src=baseactors[i];need(all(a[k]==src[k] for k in ('source_entity','canonical_entity','asset_actor','source_work_job','rig','source_geometry_sha256')),'foreign source-local intrinsic actor identity')
        x=assets[i];need(x['pack_pin']==src['pack'] and x['rig_pin']==src['rig'] and C['rig_sha256'][people[i]['skeleton']]==src['rig']['sha256']==m['skeletons'][i]['sha256'] and m['skeletons'][i]['character']==src['asset_actor'],'stale/foreign native actor rig bytes')
        scope=asset_scope(src,x['pack'],x['rig']);required=PE.source_role_keys(pl,i)
        poses=[]
        for sample in m['samples']:
            need(set(sample['actors'])==set(people),'native pose omitted or foreign local actor')
            pose=sample['actors'][i];need(set(pose['joints'])=={j['name'] for j in x['rig']['joints']},'actual native canonical joint roster differs')
            poses.append(dict(i=sample['i'],global_native=C['native_range'][0]+sample['i'],pose_sha256=sha(pose)))
        rows.append(dict(source_entity=i,canonical_entity=src['canonical_entity'],asset_actor=src['asset_actor'],state=src['state'],source_work_job=src['source_work_job'],sheet=src['sheet'],rig=src['rig'],pack=src['pack'],adoption=src['adoption'],articulation=src['articulation'],source_geometry_sha256=src['source_geometry_sha256'],asset_scope=scope,appearance_sha256=sha(dict(actor=src,state=src['state'],assets=scope)),pose_ticks=poses,source_presence=m['presence'][i],source_actions=transition['actors'][i],required_source_expression_roles=required,missing_expression_roles=sorted(set(required)-set(scope['source_views']['expressions'])),visibility=None,drawing_exposures=None,provider_authorized=False))
    return dict(format=RULES,authority='DIAGNOSTIC_SCENE_ACTOR_DRAWING_INPUT_PREPARATION_ONLY',plan=pp,stage=sp,motion_candidate=cp,work=wp,intrinsic=ip,scene=scene,source_event=event,global_frames=p['global_frames'],native_range=C['native_range'],motion_sha256=sha(m),clock=dict(hz=[clk.hz.numerator,clk.hz.denominator],terminal_i=clk.terminal_i,export_frames=exports),shots=shots,actors=rows,prop_requirements=W0['prop_intrinsics'],holds=sorted(set(C['holds'])|{'ACTUAL_QUALIFIED_NATIVE_MOTION_AND_PHYSICAL_SOURCE_GATE_OWED','ACTUAL_NATIVE_CAMERA_PROJECTION_AND_VISIBILITY_OWED','EXACT_EXPOSURE_AND_INDEPENDENT_SHOT_DRAWING_SCOPE_OWED','CURRENT_OWNER_DRAWING_DISPATCH_APPROVAL_OWED'}),camera_verified=False,motion_approved=False,art_approved=False,provider_authorized=False,production_ready=False,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact current source-local actor drawing roles')
    def one(k):return next(i for i in ids if rec[i][1]['kind']==k)
    pi,si,ci,ii=(one(k) for k in (RT.PLAN,RT.STAGE,N.KIND,I.KIND))
    need(rec[ci][1]['draft'] and all(not a['draft'] for i,(_,a) in rec.items() if i!=ci),'only exact native candidate may remain diagnostic')
    PC.approved(c,m,[i for i in ids if i!=ci])
    # A draft cannot satisfy ordinary production guard. This one named
    # diagnostic consumer independently replays only its actual numeric gate.
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',N.WORKER,N.MODE] for o in st.get('makes',[]) if o['id']==ci]
    need(ds==[N.declaration(ci)],'wrong exact candidate producer')
    from gateset import Ctx
    with MA.stage_scope(m,c.project,N.MODE,ds[0]):
        f=N.gate(Ctx(c.root,c.project,rec[ci][0],m=m,id=ci))
        PC.wait([(x['rule'],x['verdict']) for x in f]==[('TSRM-01','PASS'),('TSRM-02','NEEDS REVIEW')],'actual candidate numeric replay missing or failed')
    MA.active(MODE)
    P,S,C,intrinsic=(read(rec,i) for i in (pi,si,ci,ii));wi=P['scope']['work']['id']
    need(wi in m._upstream(pi) and pin(rec,wi)==P['scope']['work'] and ii in m._upstream(wi),'foreign source local work/intrinsic selected lineage')
    work=read(rec,wi);local=unique(unique(work['scenes'],'scene')[C['scene']]['actor_intrinsics'],'source_entity');actors=unique(intrinsic['actors'],'source_entity')
    from render.request import pack_authority
    from policy import POLICY
    assets={};used=set()
    for i,a in local.items():
        src=actors[i];pk,rig=src['pack']['id'],src['rig']['id'];need(pk in ids and rig in ids and pk in m._upstream(ii) and rig in m._upstream(ii) and pin(rec,pk)==src['pack'] and pin(rec,rig)==src['rig'],'foreign actual current source pack/rig')
        PC.wait(not pack_authority(m,POLICY,pk),'actual independent native C3 visual approval missing')
        assets[i]=dict(pack=read(rec,pk),rig=read(rec,rig),pack_pin=pin(rec,pk),rig_pin=pin(rec,rig));used|={pk,rig}
    need({q['id'] for q in C['rigs']}=={x['rig_pin']['id'] for x in assets.values()} and all(pin(rec,q['id'])==q for q in C['rigs']) and {q['id'] for q in C['articulations']}=={actors[i]['articulation']['id'] for i in local} and all(pin(rec,q['id'])==q for q in C['articulations']),'native candidate current rig/articulation pin roster differs')
    need(used==set(ids)-{pi,si,ci,ii} and PC.selected(rec[ci][1]).count(pi)==1 and PC.selected(rec[ci][1]).count(si)==1,'unused/foreign current actor work role')
    return prepare(P,pin(rec,pi),S,pin(rec,si),C,pin(rec,ci),work,pin(rec,wi),intrinsic,pin(rec,ii),assets)

def declared_scope(project,o,s,g,rec):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact draft actor work declaration')
    return hits[0]

def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact signed private actor source scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        again,ctx,now=TREE.selected_tree(live,root,project,s,g)
        need(now==rec and again.source_ok(),'source actor work changed')
        PC.approved(ctx,again,[i for i in s if now[i][1]['kind']!=N.KIND])
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'source actor work bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,diagnostic=True,output={**declared,'sha256':W.sha(b)},selected=[pin(rec,i) for i in s],guards=[pin(rec,i) for i in g],provider_authorized=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current source-local numeric actor drawing input, not qualified art',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual current source-local native numerical candidate and separately approved C2/C3 actor assets',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'only explicit draft actor drawing work')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign actor work output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'stale actor drawing work source')
        return [row('TSAW-01','PASS','exact diagnostic actor pose/asset/shot/time inputs'),row('TSAW-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSAW-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSAW-01','FAIL',e)]
REGISTRY=[dict(id=i,family='source-local-actor-drawing-input',department='character-design',purpose=p,applies_to=['studio'],inputs=[RT.PLAN,RT.STAGE,N.KIND,I.KIND,'asset-pack','skeleton'],unit='artifact',tolerance='exact source rig, state, current independent asset pins, native times and source shot scope',tolerance_source='current original source, reviewed local plan/stage and independently replayed candidate, current C2/C3',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual current signed private media and independently qualified motion/art not authorized',faults=['scene_actor_drawing_work:test_two_real_numeric_sources','scene_actor_drawing_work:test_private_read_refused']) for i,p in [('TSAW-01','exact diagnostic source-local native actor work preparation'),('TSAW-02','mandatory independent physical/camera/visual and drawing approval held')]]
