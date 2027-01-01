"""Actual all-rate optical counterpart of the native face/hand evidence gate.

Consumes only the already independently witnessed distinct optical part
observation and exact current optical execution/source/native pose. Replays
its approved drawn tick and actual independent typed masks; never invokes an
observer or treats a baseline/ordinary render as optical picture evidence.
"""
from fractions import Fraction
import numpy as np
from finish import face_hand_proof as F,production_cels as PC,sound_master as SM,mouth_frame_proof as MF
from character import skeleton as SK
from motion import worker as W
from grey3d.motion3_clock import MotionClock
from narration import source_review as SR
KIND='optical-face-hand-coverage';RULES=KIND+'-9';WORKER='finish/optical_face_hand.py'
REVIEW='optical-face-hand-raw-observation';REVIEW_RULE=REVIEW+'-3'
BASE={'plan-2':'plan','stage':'stage','motion':'motion','camera':'camera','picture-plan':'picture','production-optical-part-observation':'parts'}
need=F.need;hold=F.hold

def direct(m,ids):
    A=m.d['artifacts'];ids=[i for i in ids if A[i]['kind']!='code'];g={}
    need(len(ids)==len(set(ids)) and all(not A[i]['draft'] for i in ids),'duplicate or diagnostic optical face-hand sources')
    for i in ids:g.setdefault(A[i]['kind'],[]).append(i)
    need(set(g)==set(BASE)|{'asset-pack','skeleton'} and all(len(g[k])==1 for k in BASE) and len(g['asset-pack'])==len(g['skeleton'])>0,'exact optical part observation, native source and all current actor pack/rig roles required')
    return {BASE[k]:g[k][0] for k in BASE},g['asset-pack'],g['skeleton']

def authorized(c,roles,declared=None):
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    from render import optical_parts as O
    try:
        MA.active(KIND)
        if declared is None:declared=HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
        else:MA.require(c.m,c.project,KIND,declared)
        HA.require_read_scope(c.m,c.project,roles['parts'],'render/optical_parts.py',O.KIND)
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('exact current signed optical observation and face-hand source read authorization absent') from e
    return declared

def frame_roster(motion,execution,parts):
    """Independent exact all-rate native frame/optical execution identity."""
    from render import optical_parts as O
    C=MotionClock.from_motion(motion);rates=sorted(int(k) for k in parts['rates'])
    need(parts['format']==O.KIND+'-1' and rates==[24,48,60] and set(parts['rates'])=={'24','48','60'},'distinct all three actual optical part observation rates required')
    er={}
    for z in execution['frames']:
        c=z['clock'];need(type(c['n']) is int and type(c['i']) is int and type(c['rate']) is str,'invalid exact optical execution tick');k=(c['rate'],c['n']);need(k not in er,'duplicate optical execution frame');er[k]=z
    owed={}
    for r in rates:
        fs=parts['rates'][str(r)]['frames'];ticks=list(C.full_export(r));need(len(fs)==len(ticks),'incomplete optical independently observed frame roster')
        for n,(i,f) in enumerate(zip(ticks,fs)):
            k=(str(r),n);z=er.pop(k,None)
            need(z is not None and type(f['frame']) is int and type(f['i']) is int and f['format']==O.FRAME_FORMAT and f['observed']['source']=='observer' and f['rate']==str(r) and f['fps']==[r,1] and f['i']==z['clock']['i']==i and f['frame']==n and f['shot']==z['clock']['shot'] and f['image']['sha256']==z['image_sha256'] and [f['image']['width'],f['image']['height']]==[z['width'],z['height']],'foreign/substituted actual observed optical image/frame/clock')
            owed[k]=f
    need(not er,'extra actual optical execution frames')
    return owed

def current_masks(m,rec,parts_id,execution_pin,scope,frame):
    """Actual independent optical masks, exact selected role and clock. The
    native background/ordinary renderer masks cannot satisfy this role."""
    from studio import media_authority as MA
    from render import optical_parts as O,native_render_assets as NA
    import cv2
    MA.active(KIND,'optical-mouth-coverage');A=m.d['artifacts'];rows={x['id']:x for x in frame['observed']['parts']};need(len(rows)==len(frame['observed']['parts']),'duplicate optical observed part')
    selected=PC.selected(A[parts_id]);cache={};w,h=frame['image']['width'],frame['image']['height']
    def mask(id,role):
        k=(id,role)
        if k in cache:return cache[k]
        ref=rows.get(id,{}).get(role)
        if ref is None:return None
        p=NA.path_ref(m.root,ref['path'],ref['sha256']).resolve()
        ids=[j for j in selected if A[j]['kind']==O.MASK and A[j]['sha256']==ref['sha256'] and rec[j][0]==p]
        need(len(ids)==1,'missing/foreign actual independently observed optical mask')
        j=ids[0];O.mask_scope(A[j],scope,id,role,execution_pin)
        b=SM.read(p,ref['sha256']);z=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
        need(z is not None and z.dtype==np.uint8 and z.shape==(h,w) and np.all((z==0)|(z==255)),'invalid actual optical independent binary mask')
        cache[k]=z==255;return cache[k]
    return mask

def source_scope(c,m,rec,role):
    """Already current independently witnessed OPART lineage; never invoke its observer. Both final anatomy and dialogue gates use this exact optical draw scope."""
    from render import optical_parts as O,raster_provenance as RPV
    A=m.d['artifacts'];read=lambda i:RPV.jd(rec,i)
    d={k:read(role[k]) for k in BASE.values()};plan,stage,motion,camera,picture,parts=(d[k] for k in ('plan','stage','motion','camera','picture','parts'))
    need(stage['source']['plan_sha256']==plan['plan_sha256'] and motion['parents']['stage']==W.sha(W.canon(stage)) and role['plan'] in m._upstream(role['stage']) and role['stage'] in m._upstream(role['motion']),'detached optical actual source/native pose')
    parents=PC.selected(A[role['parts']]);O.part_roles([A[i]['kind'] for i in parents]);qi,li,si,ei,vi,ii=parents[:6]
    req,src,exe,rev=(read(j) for j in (qi,si,ei,vi))
    need(all(parts[k]==PC.pin(A[j]) for k,j in [('request',qi),('baseline',li),('source',si),('execution',ei),('review',vi)]) and src['plan']==PC.pin(A[role['plan']]) and exe['source']==parts['source'] and rev['execution']==parts['execution'] and rev['source']==parts['source'],'foreign actual optical source/execution/review chain')
    need(all(req['inputs'][k]['id']==role[v] and req['inputs'][k]['sha256']==A[role[v]]['sha256'] for k,v in [('movement','motion'),('camera','camera'),('layerplan','picture')]),'foreign exact approved optical native movement/camera/picture request')
    frames=frame_roster(motion,exe,parts)
    # Source-scope replay only. Do not call O.prepare/witnessed_frame: those
    # may launch an observer. Its current existing machine gate has already
    # independently approved every exact mask and landmark.
    q,source,scoped=O.source_scopes(m,c,rec,qi,li,ei)
    need(set(scoped)==set(frames) and source['movement']==motion and source['camera']==camera and source['layerplan']==picture,'optical native draw evidence differs')
    return dict(plan=plan,stage=stage,motion=motion,camera=camera,picture=picture,parts=parts,request=req,source=src,execution=exe,frames=frames,scoped=scoped)

def verified_frame(context,k):
    from render import optical_parts as O,proof_on_record as RP
    f=context['frames'][k];ex,z,image,path=context['scoped'][k];req=context['request'];motion=context['motion'];parts=context['parts'];src=context['source']
    bound=dict(motion=req['inputs']['movement']['sha256'],camera=req['inputs']['camera']['sha256'],plan=req['inputs']['layerplan']['sha256'],skeleton={a:x['sha256'] for a,x in motion['skeletons'].items()},layers=z['layers'],optical_source=parts['source'],optical_execution=parts['execution'],optical_review=parts['review'],story_plan=src['plan'])
    O.frame_shape(f,ex,image,bound);need(z['candidate_image']==image,'foreign actual optical execution image')
    need(RP.sha(RP.safe_bytes(path,RP.MAX_PNG))==image['sha256'],'actual current optical picture bytes changed after independent frame observation')
    return ex,z,image,path

def derive(c,m,rec,ids,guards):
    from render import raster_provenance as RPV
    from plan import schema as X
    role,pids,sids=direct(m,ids);PC.approved(c,m,[*ids,*guards]);A=m.d['artifacts'];read=lambda i:RPV.jd(rec,i)
    ctx=source_scope(c,m,rec,role);plan,motion,camera,parts,frames,scoped=(ctx[k] for k in ('plan','motion','camera','parts','frames','scoped'))
    from finish import cel_on_record as CEL,adopted_performance as AP
    identity=CEL.actor_scope(c,m,rec,role['motion'],motion)
    packs=AP.pack_rows(m,rec,role['motion'],motion,role['parts'],pids,identity,read)
    skels=AP.rig_rows(m,rec,role['motion'],motion,sids,identity,read)
    need(set(skels)=={a['id'] for a in plan['characters']},'incomplete exact optical actor registry')
    out=[];C=MotionClock.from_motion(motion);V=X.View(plan)
    from assets import attached_prop_binding as APB
    local,bindings=APB.current(c,m,rec,packs,identity,plan,role['plan'],role['parts'])
    for k,f in frames.items():
        ex,z,image,path=verified_frame(ctx,k);i=f['i'];n=f['frame'];rate=f['fps'][0]
        mask=current_masks(m,rec,role['parts'],parts['execution'],ex,f)
        cams=[x for x in camera['samples'][f['shot']] if x['i']==i];need(len(cams)==1,'exact optical native camera missing')
        states=V.state_at(int(Fraction(i)*Fraction(*plan['fps'])/C.hz))['people'];actors=[]
        for actor,(sj,sk) in sorted(skels.items()):
            pj,pack=packs[actor];ref=motion['skeletons'][actor]
            need(ref['sha256']==A[sj]['sha256']==pack['skeleton']['sha256']==f['bound_to']['skeleton'][actor],'optical actor rig differs')
            present=actor in motion['samples'][i]['actors'];need(present==states[actor]['present'],'source optical actor presence differs')
            if not present:continue
            drawn=z['drawn'][actor];need(type(drawn) is int and 0<=drawn<=i and actor in motion['samples'][drawn]['actors'],'invalid actual optical drawn exposure')
            x=F.actor_scope(actor,sk,pack,motion['samples'][drawn]['actors'][actor],cams[0],states[actor],f,mask,identity=identity);x['drawn_i']=drawn;x['pack']=SR.pin(m,pj);x['skeleton']=SR.pin(m,sj);actors.append(x)
        F.distinct_actor_fingertips(actors)
        prop_bindings=APB.check_frame(local,bindings,motion,i,states,{a:sk for a,(_,sk) in skels.items()})
        out.append(dict(clock={v:f[v] for v in ('shot','frame','i','fps')},image=image,actors=actors,attached_prop_bindings=prop_bindings))
    d=dict(format=RULES,authority='ACTUAL_ALL_RATE_OPTICAL_FACE_HAND_SCOPE_ONLY',inputs={k:SR.pin(m,j) for k,j in sorted(role.items())},request=parts['request'],source=parts['source'],execution=parts['execution'],review=parts['review'],rates=[24,48,60],frames=out,production_release=False)
    # Do not retain decoded per-frame mask arrays across a whole film.
    return d,lambda k:current_masks(m,rec,role['parts'],parts['execution'],scoped[k][0],frames[k])

def review_rows(doc,rows,masks,*,capture=False):
    owed={}
    for f in doc['frames']:
        q=f['clock'];r=q['fps'][0];n=q['frame']
        for a in f['actors']:
            if F.owed_actor(a):owed[(r,n,a['actor'])]=(f,a)
    seen=set();last=None;mask=None;measured={};features={}
    for row in rows:
        need(type(row) is dict and set(row)=={'rule','verdict','observed','measurement'} and row['rule']==REVIEW and row['verdict']=='PASS','invalid independent actual optical raw face-hand observation')
        x=row['measurement'];q=x['clock'];k=(q['fps'][0],q['frame'],x['actor']);fields={'image_sha256','clock','actor','face','hands','observed','method'}|({'appearance'} if k in owed and 'appearance' in owed[k][1] else set());need(set(x)==fields and x['method']=='INDEPENDENT_ACTUAL_OPTICAL_GROUP_MEASUREMENT_NO_RENDERER_LABELS_OR_PROJECTED_MARKS','raw observation cannot be projected or ordinary candidate proxy')
        need(k in owed and k not in seen,'duplicate/foreign actual optical frame actor observation')
        f,a=owed[k];need(PC.same(q,f['clock']) and x['image_sha256']==f['image']['sha256'],'wrong actual optical frame identity')
        fk=(str(k[0]),k[1])
        if fk!=last:mask=masks(fk);last=fk
        raw={v:x[v] for v in fields-{'image_sha256','clock','method'}};F.raw_actor(a,raw,mask);seen.add(k)
        if capture:
            from finish import final_feature_temporal as FT
            features.setdefault((k[0],k[1]),[]).append(FT.capture(a,raw))
        if capture and a.get('appearance',{}).get('owed'):
            from finish import final_attachment_evidence as FA
            measured.setdefault((k[0],k[1]),[]).append(FA.measurements(a,raw))
    hold(seen==set(owed),'actual all-rate optical face-hand reviewer coverage incomplete: missing '+str(len(set(owed)-seen)))
    if capture:
        from finish import final_attachment_evidence as FA
        frames=[dict(clock=f['clock'],image_sha256=f['image']['sha256'],actors=measured.get((f['clock']['fps'][0],f['clock']['frame']),[]),features=features.get((f['clock']['fps'][0],f['clock']['frame']),[])) for f in doc['frames']]
        from finish import final_feature_temporal as FT
        return len(seen),{**FA.temporal(frames),'held_face_hand':FT.temporal(frames)}
    return len(seen)

def compact(doc):
    """Durable exact digest of each independently replayed scope, not a giant
    repeated source view/landmark dump or reviewer-supplied expected geometry.
    Raw independent reviewer sees only actual optical source frame artifact."""
    d={k:v for k,v in doc.items() if k!='frames'}
    d['frames']=[dict(clock=f['clock'],image=f['image'],actors=[a['actor'] for a in f['actors']],scope_sha256=W.sha(W.canon(f))) for f in doc['frames']]
    return d

def declaration(o):
    need(o==dict(id=o.get('id'),kind=KIND,path=KIND+'.json'),'exact optical face-hand coverage output');return o

def actual_review(m,parts_id,d,masks):
    from studio.art_terminal_verifier import signed
    owed=any(F.owed_actor(a) for f in d['frames'] for a in f['actors']);v=None
    if owed:
        try:v=signed(m,m.d['artifacts'][parts_id],REVIEW,REVIEW_RULE,'reviewer')
        except Exception as e:raise PC.Hold('independent actual all-rate optical face-hand reviewer absent') from e
    n,temporal=review_rows(d,v['evidence'] if v else [],masks,capture=True)
    return dict(reviewed_actors=n,review_sha256=W.sha(W.canon(v)) if v else None,attachments=temporal)

def gate(c):
    from finish import performance_record as PR
    from studio.art_terminal_verifier import signed
    def row(v,msg,kind='measured'):
        r=PR.row(c,'OPT-FACE-HAND-01',v,msg,kind);r['evidence'].update(checker=WORKER,checker_version=RULES);return r
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'exact actual optical face-hand coverage')
        ids=PC.selected(a);role,_,_=direct(c.m,ids);declaration(authorized(c,role));rec=PC.exact(c.m,c,c.id)
        d,masks=derive(c,c.m,rec,ids,PC.guarded(a));d['actual_review']=actual_review(c.m,role['parts'],d,masks);n=d['actual_review']['reviewed_actors'];need(W.exact_json(SM.read(c.file,a['sha256']),'optical face hand')==compact(d),'stored optical face-hand scope or actual signed attachment continuity differs')
        from studio.manifest import Manifest
        fresh=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);need(fresh.d==c.m.d and PC.exact(fresh,c,c.id)==rec,'optical actual source/reviewer changed')
        return [row('PASS','exact all-rate actual optical face-hand independent visible scope: '+str(n)+' reviewed actor frames; no hidden/gaze claims')]
    except PC.Hold as e:return [row('NEEDS REVIEW',e,'declared')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    from studio import media_authority as MA
    from finish import production_cel_worker as CW
    from film import mux_coordinator as MC
    from render import proof_on_record as RP
    from types import SimpleNamespace
    need(mode==KIND and approved_media is True,'code-only hold');MA.active(KIND)
    d=declaration(declared);role,_,_=direct(m,selected);authorized(SimpleNamespace(m=m,project=project),role,d)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    doc,masks=derive(c,live,rec,selected,guards);doc['actual_review']=actual_review(live,role['parts'],doc,masks);CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND)
    q=MC.target(p,d);raw=RP.canonical(compact(doc));MC.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    MC.assert_only(p,q)
    return dict(format=RULES,mode=KIND,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(d,sha256=RP.sha(raw),bytes=len(raw)))
REGISTRY=[dict(id='OPT-FACE-HAND-01',family='face-hand',department='quality',purpose='exact current independently observed optical composed-frame actual face/hand groups all requested rates',applies_to=['studio'],checker=WORKER+':gate',inputs=list(BASE)+['asset-pack','skeleton'],unit='item',tolerance='exact optical source/frame/role and actual independent geometry/digit/eye evidence; no baseline or inferred hidden gaze',tolerance_source='current approved optical part observation, independently signed actual picture group and exact approved native model',severity='blocking',controls=[],no_control_reason='actual independent optical group observer not enrolled/acquired',faults=['f_optical_face_hand:test_wrong_optical_frame_and_roster','f_optical_face_hand:test_raw_foreign_optical_group'])]
