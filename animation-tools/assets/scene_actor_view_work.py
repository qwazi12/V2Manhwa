"""Diagnostic source-local actor guide/view and exposure work obligations.

Every source export sample has real candidate geometry and camera projection.
No selected directional artwork, exposure hold, visibility claim, renderer,
provider or final approval: independent physical/visual qualification owed.
"""
from pathlib import Path
from collections import Counter
import math
import numpy as np
from manifest import Manifest
from assets import scene_actor_drawing_work as D
from motion import scene_runtime as RT,scene_runtime_motion as N,scene_runtime_camera as C,worker as W
from grey3d.motion3_clock import MotionClock,exact_index,rational
from gates import motion_camera as MC
from character import skeleton as SK
from studio import media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='assets/scene_actor_view_work.py'
KIND=MODE='typed-scene-runtime-actor-view-work'
RULES=KIND+'-1'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid actor view work identifier')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return Counter(kinds)==Counter({D.KIND:1,C.KIND:1})
def sha(x):return W.sha(W.canon(x))
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact source-local actor view work input')

def point(cam,p,w,h):
    v=cam['M']@np.r_[p,1.]
    need(all(math.isfinite(float(q)) for q in v),'nonfinite projected native point')
    if v[2]<=MC.NEAR:return dict(depth_m=float(v[2]),pixel=None,frustum='BEHIND_OR_NEAR_CLIP')
    x,y=map(float,v[:2]/v[2]);return dict(depth_m=float(v[2]),pixel=[x,y],frustum='INSIDE' if 0<=x<w and 0<=y<h else 'OUTSIDE')

def geometry(pose,sk,actor,cam,w,h):
    joints,frames=sk.fk_local(pose['root'],pose['local'],frames=True)
    need(set(joints)==set(pose['joints']) and max(float(np.linalg.norm(joints[j]-MC.arr(pose['joints'][j],(3,),j))) for j in joints)<=1e-5,'native pose joints disagree with canonical FK')
    a=actor['asset_scope'];need(set(a['body'])==set(sk.parts),'incomplete actor part roster')
    out={}
    for part,p in sorted(sk.parts.items()):
        q=a['body'][part];f=p['frame'];need(q['geometry']==p and q['socket']==f and q['actor']==actor['asset_actor'],'foreign actor source part geometry')
        u,v=[joints[f]+frames[f]@MC.arr(p[k],(3,),part) for k in ('a','b')];radius=p['radius']
        clearance=MC.capsule_clearance(cam,np.asarray([u,v]),np.asarray([radius,radius]),w,h)
        out[part]=dict(source_part=part,side=q['side'],socket=f,source_art_sha256=q['art']['sha256'],source_material=q['material'],endpoint_pixels=[point(cam,u,w,h),point(cam,v,w,h)],radius_m=radius,frustum_clearance_m=clearance,frustum='CAPSULE_INSIDE' if clearance>0 else 'CLIP_OR_OUTSIDE_UNRESOLVED',actual_visibility=None)
    # Exact numeric head/body orientation relative to actual camera. A
    # direction descriptor is not an approved source view or nearest warp.
    direction={}
    for k in ('pelvis','head'):
        view=frames[k].T@(cam['eye']-joints[k]);view=MC.unit(view)
        direction[k]=dict(camera_ray_in_local_frame=view.tolist(),azimuth_deg=math.degrees(math.atan2(float(view[0]),float(view[2]))),elevation_deg=math.degrees(math.asin(float(np.clip(view[1],-1.,1.)))))
    return dict(joints={k:point(cam,v,w,h) for k,v in sorted(joints.items())},body_parts=out,relative_view=direction,source_view_candidates=a['source_views']['turnarounds'],chosen_view=None,actual_visibility=None,occlusion_verified=False)

def obligations(actor,shots,clock):
    # These are exact review boundaries, not automatic exposure choices.
    # Retain every native action/effect edge (even between 24fps samples).
    end=clock.terminal_i;cut={q['native'][0] for q in shots}|{end};edges={}
    def add(i,why):
        need(type(i) is int and 0<=i<=end,'foreign native source transition boundary')
        edges.setdefault(i,set()).add(why)
    for i in cut:add(i,'SHOT_OR_TERMINAL_BOUNDARY')
    for r in actor['source_actions']['intervals']:
        a,b=r['i'];need(a<b,'invalid source action interval');add(a,'SOURCE_ACTION_INTERVAL_BEGIN');add(b,'SOURCE_ACTION_INTERVAL_END')
        if r['source_effects']:add(a,'SOURCE_EFFECT_BOUNDARY')
    t=actor['source_actions']['terminal'];need(t['i']==end,'wrong native terminal')
    if t['source_effects']:add(end,'SOURCE_EFFECT_BOUNDARY')
    ticks=actor['pose_ticks'];need(len(ticks)==clock.samples_n and all(q['i']==i for i,q in enumerate(ticks)),'incomplete actual native pose tick coverage')
    grid=clock.export_step(24);dialogue=[]
    for i,rs in sorted(edges.items()):
        lo=(i//grid)*grid;hi=min(end,((i+grid-1)//grid)*grid)
        dialogue.append(dict(i=i,reasons=sorted(rs),neighboring_24_grid=[lo,hi],exact_24_grid=lo==hi,exposure_decision=None))
    intervals=[]
    for lo in clock.full_export(24):
        hi=lo+grid;seq=[q['pose_sha256'] for q in ticks[lo:hi+1]]
        intervals.append(dict(native=[lo,hi],pose_sequence_sha256=sha(seq),distinct_native_pose_count=len(set(seq)),source_boundaries=sorted(i for i in edges if lo<=i<=hi),exposure_decision=None,hold_verified=False,source_expression_scope=actor['required_source_expression_roles']))
    return dict(required_reviews=dialogue,base_24_grid_review_intervals=intervals,actual_exposure_holds=None,chosen_drawn_ticks=None,physical_qualification_required=True,visual_art_review_required=True)

def prepare(d,dp,c,cp,n,npin,p,pp,s,sp,rigs,intrinsic,packs):
    need(d['format']==D.RULES and d['authority']=='DIAGNOSTIC_SCENE_ACTOR_DRAWING_INPUT_PREPARATION_ONLY' and c['format']==C.RULES and c['authority']=='LOCAL_NUMERIC_CAMERA_AND_SOURCE_WORLD_TIMING_CANDIDATE_ONLY','wrong draft source-local actor/camera candidates')
    need(d['plan']==c['plan']==n['plan']==pp and d['stage']==c['stage']==n['stage']==sp and d['motion_candidate']==c['native']==npin and d['scene']==c['scene']==n['scene']==p['scope']['scene']==s['scene'] and d['source_event']==c['source_event']==n['source_event']==p['scope']['source_event']==s['source_event'],'foreign source scene/native siblings')
    need(d['global_frames']==c['global_frames']==n['global_frames'] and d['native_range']==c['native_range']==n['native_range'] and not d['provider_authorized'] and not d['production_ready'] and not d['production_release'] and not c['production_ready'] and not c['production_release'] and not c['actual_visibility_verified'] and n['status']=='NUMERIC_CANDIDATE' and not n['production_ready'],'draft source scopes/clocks cannot confer production authority')
    m=n['motion'];pl=p['scope']['plan'];st=s['stage'];cam=c['camera'];need(d['motion_sha256']==sha(m) and c['world_timing']['transition']==n['source_transition'],'foreign actual native pose/state source')
    clk,ss,ps,w,h=MC.initial_parents(cam,st,m,pl)
    need(cam['diagnostic_only'] is True and len(c['camera_checks'])>0 and not any(f['verdict']=='FAIL' for f in c['camera_checks']) and c['world_timing']['native_terminal_i']==clk.terminal_i,'refused actual camera candidate')
    A=D.unique(d['actors'],'source_entity');need(set(A)==set(rigs)==set(m['skeletons'])==set(c['rig_sha256']),'missing or foreign actual actor/rig')
    current=D.unique(intrinsic['actors'],'source_entity');need(set(A)<=set(current) and set(A)==set(packs) and intrinsic['source_event']==d['source_event'],'foreign exact actor intrinsic scope')
    skeletons={i:SK.Skeleton(rig) for i,rig in rigs.items()}
    for i,a in A.items():
        src=current[i];scope=D.asset_scope(src,packs[i],rigs[i])
        need(all(a[k]==src[k] for k in ('source_entity','canonical_entity','asset_actor','state','sheet','rig','pack','adoption','articulation','source_work_job','source_geometry_sha256')) and a['asset_scope']==scope and a['appearance_sha256']==sha(dict(actor=src,state=src['state'],assets=scope)),'foreign source actor appearance or current costume state')
        need(a['rig']['sha256']==c['rig_sha256'][i]==m['skeletons'][i]['sha256']==W.sha(W.canon(rigs[i])) and rigs[i]['character']==a['asset_actor']==m['skeletons'][i]['character'],'foreign current canonical actor rig')
        need(a['source_geometry_sha256']==sha(rigs[i]) and a['source_actions']==n['source_transition']['actors'][i] and a['source_presence']==m['presence'][i],'foreign exact native actor geometry/action/presence')
        need(a['pose_ticks']==[dict(i=q['i'],global_native=n['native_range'][0]+q['i'],pose_sha256=sha(q['actors'][i])) for q in m['samples']],'actual complete native pose ticks differ from actor work')
    shots=D.unique(d['shots'],'shot');ws=D.unique(c['world_timing']['shots'],'shot');need(list(shots)==list(ss)==list(ws),'foreign camera/source shot partition')
    camrows={}
    for i,q in ss.items():
        lo,hi=q['i'];need(shots[i]['native']==ws[i]['native_range']==[lo,hi] and ws[i]['source_subjects']==sorted(q['subject']),'foreign camera shot/native subject interval')
        need(ws[i]['actual_visibility_verified'] is False,'camera intent cannot confer visibility')
        for r in MC.ticks(cam['samples'][i],lo,hi):camrows[r['i']]=(i,r)
    uses={};base=rational(pl['timing']['hz'])
    for rate in (24,48,60):
        offset=exact_index(rational(d['global_frames'][0])*rate/base,'global camera frame offset')
        actual=[dict(frame=offset+k,native=i,global_native=d['native_range'][0]+i,shot=camrows[i][0]) for k,i in enumerate(clk.full_export(rate))]
        need(actual==d['clock']['export_frames'][str(rate)],'wrong exact export rate frame/shot map')
        for r in actual:uses.setdefault(r['native'],[]).append(dict(rate=rate,frame=r['frame']))
    rows=[]
    for i,out in sorted(uses.items()):
        sid,row=camrows[i];v=MC.read_projection(row,w,h);actors=[]
        for actor,a in sorted(A.items()):
            pose=m['samples'][i]['actors'].get(actor);need(pose is not None,'current source actor native pose missing')
            actors.append(dict(source_entity=actor,asset_actor=a['asset_actor'],canonical_entity=a['canonical_entity'],state=a['state'],appearance_sha256=a['appearance_sha256'],pack=a['pack'],rig=a['rig'],pose_sha256=sha(pose),source_subject=actor in ss[sid]['subject'],geometry=geometry(pose,skeletons[actor],a,v,w,h)))
        rows.append(dict(shot=sid,native=i,global_native=d['native_range'][0]+i,camera_sha256=sha(row),export_uses=out,actors=actors))
    return dict(format=RULES,authority='DIAGNOSTIC_ACTOR_GUIDE_VIEW_AND_EXPOSURE_OBLIGATIONS_ONLY',drawing_work=dp,camera_candidate=cp,native=npin,plan=pp,stage=sp,source_event=d['source_event'],scene=d['scene'],global_frames=d['global_frames'],native_range=d['native_range'],canvas=[w,h],guide_rows=rows,exposure_review={i:obligations(a,d['shots'],clk) for i,a in A.items()},holds=sorted(set(d['holds'])|set(c['world_timing']['holds'])|{'ACTUAL_INDEPENDENT_VISIBILITY_OCCLUSION_AND_DIRECTIONAL_ART_REQUIRED','EXACT_REVIEWED_EXPOSURE_CADENCE_AND_POSE_SOURCE_REQUIRED'}),chosen_exposures=False,art_approved=False,provider_authorized=False,production_ready=False,production_release=False)

def replay(c,m,rec,i,module,key,rules):
    from gateset import Ctx
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',module.WORKER,module.MODE] for o in st.get('makes',[]) if o['id']==i]
    need(ds==[module.declaration(i)],'wrong exact diagnostic candidate producer')
    a=rec[i][1];need(a['draft'],'diagnostic candidate cannot be promoted')
    # Prior private reads are separately authorized. Replaying current
    # ancestors matters: a later independent reviewer decision can revoke
    # authority without changing the candidate file bytes. A prior technical
    # witness therefore isn't sufficient to replace the current replay.
    with MA.stage_scope(m,c.project,module.MODE,ds[0]):
        f=module.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
    PC.wait([(r['rule'],r['verdict']) for r in f]==[(rules[0],'PASS'),(rules[1],'NEEDS REVIEW')],'actual diagnostic source replay refused '+i)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact current selected diagnostic actor/camera source siblings')
    di,ci=[next(i for i in ids if rec[i][1]['kind']==k) for k in (D.KIND,C.KIND)]
    replay(c,m,rec,di,D,'actor-drawing-work',('TSAW-01','TSAW-02'));replay(c,m,rec,ci,C,'runtime-camera-world-candidate',('TSCW-01','TSCW-02'));MA.active(MODE)
    d,c0=read(rec,di),read(rec,ci)
    def common(k,kind,role):
        i=d[k]['id'];need(i in m._upstream(di) and i in m._upstream(ci) and rec[i][1]['kind']==kind and pin(rec,i)==d[k]==c0[role],'foreign common exact selected source ancestor');return i
    ni=common('motion_candidate',N.KIND,'native');pi=common('plan',RT.PLAN,'plan');si=common('stage',RT.STAGE,'stage')
    need(all(a['draft']==(i in (di,ci,ni)) for i,(_,a) in rec.items()),'unexpected draft or promoted source lineage')
    ii=d['intrinsic']['id'];need(ii in m._upstream(di) and rec[ii][1]['kind']==D.I.KIND and pin(rec,ii)==d['intrinsic'],'foreign exact source actor intrinsic binding')
    intrinsic=read(rec,ii);rigs={};packs={}
    for a in d['actors']:
        i=a['rig']['id'];need(i in m._upstream(di) and i in m._upstream(ci) and pin(rec,i)==a['rig'] and rec[i][1]['kind']=='skeleton','foreign actual source-local actor rig')
        rigs[a['source_entity']]=read(rec,i)
        pi0=a['pack']['id'];need(pi0 in m._upstream(di) and pi0 in m._upstream(ii) and rec[pi0][1]['kind']=='asset-pack' and pin(rec,pi0)==a['pack'],'foreign actual current source pack')
        packs[a['source_entity']]=read(rec,pi0)
    return prepare(d,pin(rec,di),c0,pin(rec,ci),read(rec,ni),pin(rec,ni),read(rec,pi),pin(rec,pi),read(rec,si),pin(rec,si),rigs,intrinsic,packs)

def declared_scope(project,o,s,g,rec):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic actor view-work declaration')
    return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact signed source read scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,ctx,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,ctx,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.source_ok() and n.d==live.d,'current actual source decision/ancestry changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'changed actor view-work bytes')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,diagnostic=True,output={**declared,'sha256':W.sha(b)},selected=[pin(rec,i) for i in s],guards=[pin(rec,i) for i in g],provider_authorized=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact diagnostic native camera/actor projection and exposure review obligations, no visual authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual current shared source native actor and numerical camera candidate',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'exact diagnostic actor view work only');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong exact actor view-work output')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale current actor/view/decision scope')
        return [row('TSAV-01','PASS','exact diagnostic candidate geometry and source exposure obligations'),row('TSAV-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSAV-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSAV-01','FAIL',e)]
REGISTRY=[dict(id=i,family='source-local-actor-view-work',department='animation',purpose=p,applies_to=['studio'],inputs=[D.KIND,C.KIND,N.KIND],unit='artifact',tolerance='exact source sample/shot/actor/rig, numerical projection and explicit unresolved exposure/visibility',tolerance_source='current source-local diagnostic motion/camera and actual current source asset scope',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent qualified source motion/camera/visual reviews and art unavailable; only numerical controls',faults=['scene_actor_view_work:test_two_actual_candidate_projections','scene_actor_view_work:test_private_scope_refusal']) for i,p in [('TSAV-01','exact numerical actor view/guide and exposure review scope'),('TSAV-02','physical/visual/drawing exposure and owner authority remain owed')]]
