"""Source-grounded shallow standing bow: actual articulated diagnostic.

Source says bow, not its amplitude or material/force authority. The exact
draft metric is independently supplied with the rig, finite support and
source clock. Generic two-foot whole-body flexion with the normal COM and IK
solver. No deep bow, kneel, directed ritual or loaded version.
"""
import math,re
from fractions import Fraction
import numpy as np
FORMAT='standing-bow-1';PARAM='standing_bow';PHASES=('prepare','bend','hold','return')
HEX=re.compile('[0-9a-f]{64}\\Z')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def valid(q):
    keys={'format','plan_sha256','source_hz','action','actor','surface','rig_sha256','angle_deg','hold_end_f','evidence'}
    need(type(q) is dict and set(q)==keys and q['format']==FORMAT,'exact independently authored bow metric required')
    need(all(isinstance(q[k],str) and q[k] for k in ('action','actor','surface')) and all(isinstance(q[k],str) and HEX.fullmatch(q[k]) for k in ('plan_sha256','rig_sha256')),'invalid exact bow source/actor/surface/rig')
    need(type(q['source_hz']) is list and len(q['source_hz'])==2 and all(type(x) is int and x>0 for x in q['source_hz']),'explicit positive exact source clock')
    need(type(q['angle_deg']) in (float,int) and math.isfinite(q['angle_deg']) and 8<=q['angle_deg']<=22 and type(q['hold_end_f']) is int and q['hold_end_f']>=0,'bounded independently authored shallow bow angle and exact hold end required')
    e=q['evidence'];need(type(e) is dict and set(e)=={'kind','sha256','description'} and e['kind'] in ('synthetic-fixture','metric-draft') and isinstance(e['sha256'],str) and HEX.fullmatch(e['sha256']) and isinstance(e['description'],str) and e['description'].strip(),'bow has no explicit independent draft metric provenance')
    return q
def source(P,a,q):
    q=valid(q);p=P['opening']['people'][a['actor']]
    need(q['plan_sha256']==P['plan_sha256'] and q['source_hz']==P['timing']['hz'] and q['action']==a['id'] and q['actor']==a['actor'] and q['surface']==p['support'],'stale/foreign exact source bow')
    need(a['role']=='told' and a['verb']==a['read_as']=='bow' and a['prov']['kind']=='source' and a['prov']['quote'].casefold() in ('bow','bows','bowed','bowing') and not any(a.get(k) for k in ('target','recipient','hand','target_part','mutual')),'only exact told untargeted standing bow')
    e=next(x for x in P['reader']['events'] if x['id']==a['event'])
    need(e['actor']==a['actor'] and e['verb']=='bow' and e['quote'].casefold()==a['prov']['quote'].casefold() and e.get('already') is False and not e.get('target') and not e.get('recipient'),'ambiguous or target-directed source bow')
    need(p.get('posture')=='standing' and p.get('balance')=='steady' and p.get('present') is True and p.get('conscious') is True and not any(p.get('hands',{}).values()) and not p.get('held_by'),'only unloaded conscious standing bow')
    T=P['timing']['actions'][a['id']];a0,b=T['f'];s,e=T['phases']['action'];h=q['hold_end_f'];hz=Fraction(*q['source_hz'])
    need(T['effect']==e and a0<s<e<h<=T['phases']['contact'][1] and h<b and all(Fraction(y-x)/hz>=Fraction(1,5) for x,y in ((s,e),(e,h),(h,b))),'exact bow preparation/bend/hold/return source timing not feasible')
    for x in P['actions']:
        if x['actor']!=a['actor'] or x['id']==a['id']:continue
        u,v=P['timing']['actions'][x['id']]['f']
        need(max(a0,u)>=min(b,v),'overlapping source action needs separate coupled bow solve')
    return dict(zip(PHASES,([a0,s],[s,e],[e,h],[h,b])))
def stage_record(S,r):
    from motion import actions as A
    q=valid(r['params'][PARAM]);need(set(r['params'])=={PARAM} and r['verb']=='bow' and r['actor']==q['actor'] and r['id']==q['action'] and q['plan_sha256']==S['source']['plan_sha256'] and all(r.get(k) is None for k in ('part','target','recipient')),'native bow source/actor/targets differ')
    person=next(p for p in S['people'] if p['id']==r['actor']);need(person['surface']==q['surface'] and any(s['id']==q['surface'] for s in S['surfaces']),'native bow finite supporting surface absent')
    ph=A.phases(r);s,e=r['source_phases']['action'];hz=Fraction(*S['hz']);step=hz/Fraction(*q['source_hz'])
    need(step.denominator==1 and ph['bend']==[s,e] and ph['hold'][1]==q['hold_end_f']*step and ph['hold'][1]<=r['source_phases']['contact'][1],'native bow exact source effect/hold differs')
    need(all(Fraction(ph[k][1]-ph[k][0])/hz>=Fraction(1,5) for k in PHASES[1:]),'native bow too brief')
    return q
def native(B,W,r):
    from motion import actions as A
    q=valid(r['params'][PARAM]);a,b=r['i'];ph=A.phases(r)
    need(B.skeleton_sha256==q['rig_sha256'] and not B.grips and not B.holds_me and not B.spans and B.loose_from is None and np.all(B.push[a:b+1]==1) and not np.any(abs(B.crouch[a:b+1])>.01) and not np.any(abs(B.lean[a:b+1])>.01) and not any(B.arm[s]['goals'] for s in 'LR'),'bow requires unloaded stable upright exact rig with empty hands')
    for side in 'LR':
        st=B.stance(side,a);need(st and st['b']>=b and st['surface']==q['surface'] and st['mode']=='plant' and st.get('path') is None,'bow requires unchanged both-foot finite support')
    # Ordinary solver computes pelvis/COM and two leg IK against material
    # sole constraints. Never reposition feet to make the bow appear valid.
    A.ramp(B.lean,*ph['bend'],q['angle_deg']);A.ramp(B.lean,*ph['return'],-q['angle_deg']);B.state(r,'bows')
    W.declare('requests.'+r['id']+'.standing_bow',dict(angle_deg=q['angle_deg'],effect_i=ph['bend'][1],evidence=q['evidence']),'explicit draft shallow bow; source/pressure/torque/visual authority not established')
def measure(M,S,base):
    from gates import temporal as T
    N=T.Motion(M,base);out={}
    for r in S['requests']:
        if r['verb']!='bow':continue
        q=stage_record(S,r);w=r['actor'];a,b=r['i'];ph=r['phases'];e=ph['bend'][1];h=ph['hold'][1];s=ph['bend'][0]
        need(w in N.skeleton and M['skeletons'][w]['sha256']==q['rig_sha256'] and all(N.need[w][a:b+1]),'actual bow actor/rig absent')
        J=N.joint;rot=N.turn[w];person=next(x for x in S['people'] if x['id']==w);yaw=math.radians(person['facing']);fore=np.array([math.sin(yaw),0.,math.cos(yaw)]);up=np.array([0.,1.,0.]);lateral=np.array([math.cos(yaw),0.,-math.sin(yaw)])
        axes=rot['chest']@up;pitch=np.degrees(np.arctan2(axes@fore,axes@up));roll=np.degrees(np.arctan2(axes@lateral,axes@up))
        # Exact known trunk model relationship, independently remeasure from actual
        # local FK, not the producer's lean track or label. This catches
        # an isolated malformed spine even if net torso tilt looks plausible.
        import skeleton as SK
        pelvis_axis=rot['pelvis']@up;pelvis_pitch=np.degrees(np.arctan2(pelvis_axis@fore,pelvis_axis@up));max_joint_error=0.
        for j in ('spine1','spine2','chest'):
            for k in range(s,b+1):
                angle,off=SK.movements(j,rot[T.PARENT[j]][k].T@rot[j][k]);need(off<.02 and 'flex' in angle,'actual bow trunk joint off anatomical axis')
                max_joint_error=max(max_joint_error,abs(angle['flex']-pelvis_pitch[k]/7),*(abs(v) for m,v in angle.items() if m!='flex'))
        need(max_joint_error<=.05,'actual bow isolated trunk component disagrees with articulated flexion model')
        # Body lean from actual serialized chest orientation, not request
        # label. The existing solver may add a small leg-reach accommodation
        # to the authored bend; no large drift or omitted hold is allowed.
        amp=float(q['angle_deg']);target=pitch[e:h+1];need(np.all(abs(target-amp)<=2.0) and max(abs(pitch[s]),abs(pitch[b]))<=2. and np.max(abs(roll[a:b+1]))<=2.,f'actual bow chest angle/hold/recovery differs: peak {pitch[e]:.4f} terminal {pitch[b]:.4f}')
        need(np.max(pitch[a:b+1])<=amp+2 and np.min(pitch[a:b+1])>=-2 and np.min(np.diff(pitch[s:e+1]))>=-.03 and np.max(np.diff(pitch[h:b+1]))<=.03,'actual bow does not follow ordered bend and recovery')
        neck=J(w,'neck');pelvis=J(w,'pelvis');forward=(neck-pelvis)@fore;torso=float(np.linalg.norm(neck[s]-pelvis[s]));need(forward[e]-forward[s]>=.07*torso,'actual torso did not bend forward')
        drift=max(float(np.max(np.linalg.norm(J(w,t+'ankle')[a:b+1]-J(w,t+'ankle')[a],axis=1))) for t in 'LR');need(drift<=.001,'bow moved planted feet')
        for x in 'LR':need(sum(c.get('mode')=='plant' and c['a'].get('actor')==w and c['a'].get('patch')==x+'sole' and c['b'].get('surface')==q['surface'] and c['i']['hold'][0]<=a<=b<=c['i']['hold'][1] for c in M['contacts'])==1,'actual unchanged bow both-foot support absent')
        out[r['id']]=dict(status='PROVISIONAL_ACTUAL_STANDING_BOW',production_eligible=False,source_effect_i=e,hold_end_i=h,measured_pitch_deg=[float(pitch[s]),float(target.min()),float(target.max()),float(pitch[b])],forward_torso_m=float(forward[e]-forward[s]),max_joint_error_deg=float(max_joint_error),foot_drift_m=drift,holds='INDEPENDENT_BODY_INERTIA_GROUND_PRESSURE_TORQUE_SOURCE_VISUAL')
    return out
