"""Exact pre-paint semantic obligations on canonical native part cel work.
No body/exposure relabel, no supplied visual approval or pixel generation.
Body-only held drawings cannot conceal a changed source expression/hand state;
the studio must re-plan the exposure or provide a proven part-specific successor.
"""
import math
from fractions import Fraction
import numpy as np
from finish import performance_exposure as PE,production_cels as PC
from grey3d.motion3_clock import MotionClock,exact_index
from character import skeleton as SK
from motion import worker as W
need=PC.need;hold=PC.wait

def roles(part):
    if part=='head':return 'head'
    for s in 'LR':
        if part==s+'hand' or part in {s+d+str(n) for d in SK.FINGERS for n in (1,2,3)}:return s+'hand'
    return None

def semantic_grid(plan,motion,shots):
    PE._pin_plan(plan);hold(not plan['unresolved'],'source semantic reading unresolved before art work')
    C=MotionClock.from_motion(motion);C.require_ticks(motion['samples']);g=C.export_step(24);per=exact_index(C.hz/Fraction(*plan['fps']),'native samples per plan frame')
    cut=[dict(id=q['id'],i=[i*per for i in q['f']]) for q in plan['shots']]
    need(shots.get('parents',{}).get('plan')==plan['plan_sha256'] and shots['parents'].get('motion')==W.sha(W.canon(motion)),'foreign source plan/motion identity in exact typed shot plan')
    need(cut==shots['shots'] and cut[-1]['i'][1]==C.terminal_i,'source semantic plan/held exposure shot clock differs')
    speech=shots.get('source_speech') or {}
    hold(speech.get('mode') in (None,'narrator_only','no_source_speech') and not shots.get('dialogue'),'diegetic actor speech requires independently timed approved mouth/part exposure before art dispatch')
    cast={a['id'] for a in plan['characters']};need(cast==set(motion['skeletons']),'exact source semantic cast differs from exposure')
    frames={};V=PE.X.View(plan)
    for actor in sorted(cast):
        _,tx,pp=PE.transitions(plan,C,actor,V);need(pp==per,'semantic transition timebase differs')
        scene=plan['opening'];event=0
        for q in cut:
            shot=q['id'];lo,hi=q['i'];need(lo%g==hi%g==0,'semantic exposure cut not on common 24 grid')
            for i in range(lo,hi,g):
                while event<len(V.order) and V.T[V.order[event]]['effect']*per<=i:
                    scene=V.after[V.order[event]];event+=1
                st=PE._sample_state(scene['people'][actor],i,tx)
                need(st['present']==(actor in motion['samples'][i]['actors']),'source/native actor presence differs on exposure grid')
                if st['present']:hold(st['expression_role'] is not None,'unknown source expression semantics; no neutral substitute')
                frames[(actor,shot,i)]=st
    return dict(frames=frames,grid=g,source_plan_sha256=plan['plan_sha256'],mouth_policy='NO_ACTOR_LIP_SYNC_NARRATOR_OR_WORDLESS')

def source_grid(plan,motion,xsheet,shots):
    out=semantic_grid(plan,motion,shots);frames=out['frames'];drawings={}
    need(xsheet['shots']==shots['shots'] and set(xsheet['drawings'])==set(motion['skeletons']),'exact semantic exposure shot/cast differs')
    for actor in xsheet['drawings']:
        for d in xsheet['drawings'][actor]:
            k=(actor,d['id']);need(k not in drawings and (actor,d['shot'],d['i']) in frames,'foreign/duplicate source drawing exposure');drawings[k]=d
    return dict(out,drawings=drawings)

def state_token(st,role):
    if role=='head':return {k:st[k] for k in ('expression_role','eyes','attention','transitions')}
    need(role in ('Lhand','Rhand') and role in st['hands'],'source side-specific hand state missing')
    return dict(target=st['hands'][role],pose='grip' if st['hands'][role] else 'neutral')

def approved_view(pack,rig,pose,cam):
    from finish import mouth_frame_proof as MF
    J,R=rig.fk_local(pose['root'],pose['local'],frames=True)
    need(np.allclose(J['head'],pose['joints']['head'],atol=SK.FK_TOL,rtol=0),'native held head pose differs from exact approved skeleton')
    v=R['head'].T@(np.array(cam['eye_m'],float)-J['head']);need(np.isfinite(v).all() and np.linalg.norm(v)>0,'invalid actual projected head direction')
    yaw=math.degrees(math.atan2(v[0],v[2]));pitch=math.degrees(math.atan2(v[1],math.hypot(v[0],v[2])))
    hits=[(name,ref) for name,ref in pack['source_views']['turnarounds'].items() if abs((yaw-ref['yaw']+180)%360-180)<=MF.VIEW_TOL_DEG]
    hold(len(hits)==1 and abs(pitch)<=MF.VIEW_TOL_DEG,'no exact independently approved directional head view for current held pose and camera before paint')
    name,ref=hits[0];return dict(role=name,reference=ref,yaw=yaw,pitch=pitch,authority='SOURCE_DIRECTIONAL_REFERENCE_NOT_PIXEL_OBSERVATION')

def attach(grid,plan_pin,job,pack,rig,motion,cam,identity):
    role=roles(job['part'])
    if role is None or job['disposition']=='TRANSPARENT_ONLY':return None
    actor=job['actor'];i=job['i'];shot=job['shot'];drawn=job['drawn_i'];k=(i//grid['grid'])*grid['grid']
    d=grid['drawings'].get((actor,job['drawing']));need(d is not None and d['shot']==shot and d['i']==drawn and d['i']<=k<d['until'],'foreign held body exposure or shot for source semantic part')
    now=grid['frames'][(actor,shot,k)];then=grid['frames'][(actor,shot,drawn)];need(now['present'] and then['present'],'absent actor has source semantic painting job')
    current=state_token(now,role);prior=state_token(then,role)
    hold(PC.same(current,prior),f'{actor}/{shot}/{i}/{role}: source performance changed inside held body drawing {job["drawing"]}; fresh exact exposure or independently proven part-specific drawing required before paint')
    # Only source-art references already proved current by the approved pack;
    # no renderer label or synthetic mouth/eye/hand proxy grants approval.
    from finish import cel_on_record as CEL
    asset=CEL.asset_actor(actor,identity);need(pack['actor']==asset==rig.character,'foreign canonical asset actor for source semantic part')
    E,H=PE._refs(pack,actor,motion,identity);refs={};view=None
    if role=='head':
        owed={current['expression_role'],'eyes-'+current['eyes'],'head-turn','head-tilt'}
        for t in current['transitions']:
            if t['field']=='expression':owed.update((PE.expression_role(t['from_value']),PE.expression_role(t['to_value'])))
            if t['field']=='eyes':owed.update(('eyes-'+t['from_value'],'eyes-'+t['to_value']))
        hold(None not in owed and owed<=set(E),'exact approved source expression/eye/transition drawing references missing before paint')
        refs={r:pack['source_views']['expressions'][r] for r in sorted(owed)}
        view=approved_view(pack,rig,motion['samples'][drawn]['actors'][actor],cam)
    else:
        side=role[0];pose=current['pose'];owed={(side,f,pose) for f in ('palm','back')}
        hold(owed<=set(H),'exact independently approved current side/pose hand references missing before paint')
        for x in pack['source_views']['hands']:
            key=(x['side'],x['face'],x['pose'])
            if key in owed:refs[':'.join(key)]=x
    return dict(authority='SOURCE_BOUND_PAINT_REQUIREMENTS_ONLY',source_plan=plan_pin,source_plan_seal=grid['source_plan_sha256'],plan_actor=actor,asset_actor=asset,canonical_entity=identity[actor]['canonical_entity'],actor_binding=identity[actor],role=role,source_grid_i=k,body_drawn_i=drawn,source_state=current,source_refs=refs,directional_view=view,mouth_policy=grid['mouth_policy'],actual_visual_approval=False)
