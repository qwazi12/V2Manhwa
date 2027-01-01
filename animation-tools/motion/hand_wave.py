"""Bounded source-grounded stationary open-palm wave.

The source says who waves, which hand, and when; independent metric authoring
must provide the exact rig, calibrated pose and oscillation phases. This is a
numerical articulated diagnostic, never a source-approved performance, measured
joint torque, force/pressure, contact, eye target or visual approval.
"""
import math,re
from fractions import Fraction
import numpy as np
FORMAT='stationary-hand-wave-1';PARAM='hand_wave'
MOVES={'shoulder':{'flex','abd','rot'},'elbow':{'flex','pron'},'wrist':{'flex','dev'}}
PHASES=('prepare','raise','swing_out','swing_back','lower')
HEX=re.compile('[0-9a-f]{64}\\Z')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def valid(metric):
    keys={'format','plan_sha256','action','actor','hand','surface','rig_sha256','pose_deg','swing_deg','raise_end_f','wave_end_f','evidence'}
    need(type(metric) is dict and set(metric)==keys and metric['format']==FORMAT,'exact independent wave metric record required')
    need(all(isinstance(metric[k],str) and metric[k] for k in ('action','actor','surface')) and metric['hand'] in ('L','R') and all(isinstance(metric[k],str) and HEX.fullmatch(metric[k]) for k in ('plan_sha256','rig_sha256')),'invalid exact wave actor/source/rig/support roles')
    p=metric['pose_deg'];need(type(p) is dict and set(p)==set(MOVES) and all(type(p[j]) is dict and set(p[j])==v and all(finite(a) for a in p[j].values()) for j,v in MOVES.items()),'full explicit calibrated shoulder/elbow/wrist pose required')
    need(finite(metric['swing_deg']) and 5<=metric['swing_deg']<=20 and all(type(metric[k]) is int and metric[k]>=0 for k in ('raise_end_f','wave_end_f')),'bounded nonzero diagnostic oscillation and exact integer source phase boundaries required')
    ev=metric['evidence'];need(type(ev) is dict and set(ev)=={'kind','sha256','description'} and ev['kind'] in ('synthetic-fixture','metric-draft') and isinstance(ev['sha256'],str) and HEX.fullmatch(ev['sha256']) and isinstance(ev['description'],str) and ev['description'].strip(),'independent draft wave pose/timing provenance required')
    return metric

def source(plan,a,metric):
    q=valid(metric);p=plan['opening']['people'][a['actor']];side={'Rhand':'R','Lhand':'L'}.get(a.get('hand'));hand=q['hand']
    need(q['plan_sha256']==plan['plan_sha256'] and q['action']==a['id'] and q['actor']==a['actor'] and q['surface']==p['support'] and side==hand,'stale/foreign calibrated source wave hand/actor/support')
    need(a['verb']==a['read_as']=='wave' and a['role']=='told' and a['prov']['kind']=='source' and a['prov']['quote'].casefold() in ('wave','waves','waved','waving') and not a.get('target') and not a.get('recipient') and not a.get('target_part') and not a.get('mutual'),'only explicitly told untargeted one-handed wave; not beckon or bilateral gesture')
    ev=next(x for x in plan['reader']['events'] if x['id']==a['event']);need(ev['actor']==a['actor'] and ev['verb']=='wave' and ev['quote'].casefold()==a['prov']['quote'].casefold() and ev.get('own_hand')=={'L':'left','R':'right'}[hand] and ev.get('already') is False and not ev.get('target') and not ev.get('recipient'),'source reader hand/timing/verb differs or already waving')
    need(p.get('posture')=='standing' and p.get('balance')=='steady' and p.get('conscious') is True and p.get('present') is True and not any(p.get('hands',{}).values()) and not p.get('held_by'),'only empty-handed stationary standing source wave is supported')
    T=plan['timing']['actions'][a['id']];lo,hi=T['f'];start,effect=T['phases']['action'];ce=T['phases']['contact'][1];r,z=q['raise_end_f'],q['wave_end_f'];need(T['effect']==effect and lo<start<r<effect<z<=ce<hi,'wave phases must preserve exact source effect and authored action window')
    hz=Fraction(*plan['timing']['hz']);need(all(Fraction(b-a,1)/hz>=Fraction(15,100) for a,b in ((start,r),(r,effect),(effect,z),(z,hi))),'wave raise/swing/return phases too brief for supported bounded movement')
    for x in plan['actions']:
        if x['actor']!=a['actor'] or x['id']==a['id']:continue
        u,v=plan['timing']['actions'][x['id']]['f']
        if max(lo,u)<min(hi,v):need(x['verb'] in ('wait','breathe','look','notice','nod'),'overlapping body/hand/load action needs separate coupled solve')
    return dict(zip(PHASES,([lo,start],[start,r],[r,effect],[effect,z],[z,hi])))

def stage_record(stage,r):
    metric=valid(r['params'][PARAM]);need(set(r['params'])=={PARAM} and r['verb']=='wave' and r['actor']==metric['actor'] and r['id']==metric['action'] and metric['plan_sha256']==stage['source']['plan_sha256'] and r['part']==metric['hand'] and r.get('target') is None and r.get('recipient') is None,'foreign or overridden exact native wave source')
    who=next(x for x in stage['people'] if x['id']==r['actor']);need(who['surface']==metric['surface'] and any(x['id']==metric['surface'] for x in stage['surfaces']),'missing wave stationary finite support')
    a,b=r['i'];p=r['phases'];src=r['source_phases'];need(set(p)==set(PHASES) and p['prepare'][0]==a and p['lower'][1]==b and p['raise'][0]==src['action'][0] and p['swing_out'][1]==src['action'][1] and p['swing_back'][1]<=src['contact'][1],'native wave changed exact source effect or phases')
    ticks=Fraction(*stage['hz']);need(ticks.denominator==1,'unsupported fractional wave native clock')
    need(all(Fraction(p[n][1]-p[n][0],1)/ticks>=Fraction(15,100) for n in PHASES[1:]),'native wave phases too brief')
    return metric

def joint_pose(metric,side):
    return {side+j:dict(v) for j,v in metric['pose_deg'].items()}
def ease(x):x=min(1.,max(0.,float(x)));return x*x*x*(10-15*x+6*x*x)
def pose_at(metric,ph,k,rest):
    side=metric['hand'];neutral={side+'shoulder':dict(flex=0.,abd=0.,rot=0.),side+'elbow':dict(flex=float(rest),pron=0.),side+'wrist':dict(flex=0.,dev=0.)};raised=joint_pose(metric,side);amp=metric['swing_deg'];wrist=side+'wrist'
    ra,rb=ph['raise'];sa,sb=ph['swing_out'];ba,bb=ph['swing_back'];la,lb=ph['lower']
    def blend(x,y,t):return {j:{m:float(v+(y[j][m]-v)*t) for m,v in ang.items()} for j,ang in x.items()}
    if k<=ra:return neutral
    if k<rb:return blend(neutral,raised,ease((k-ra)/(rb-ra)))
    positive=joint_pose(metric,side);positive[wrist]['dev']+=amp
    negative=joint_pose(metric,side);negative[wrist]['dev']-=amp
    if k<=sb:return blend(raised,positive,ease((k-sa)/(sb-sa)))
    if k<=bb:return blend(positive,negative,ease((k-ba)/(bb-ba)))
    return blend(negative,neutral,ease((k-la)/(lb-la)))

def apply(B,W,r):
    from motion import actions as A
    import skeleton as SK
    q=valid(r['params'][PARAM]);side=q['hand'];a,b=r['i'];p=A.phases(r)
    need(B.skeleton_sha256==q['rig_sha256'] and r['part']==side,'stale/foreign exact calibrated wave rig or hand')
    need(B.loose_from is None and not B.grips and not B.holds_me and not B.spans and not any(B.arm[x]['goals'] for x in 'LR') and not np.any(np.abs(B.crouch[a:b+1])>.01) and np.all(B.push[a:b+1]==1),'wave requires unloaded standing, empty hands and no concurrent arm/load')
    for x in 'LR':
        s=B.stance(x,a);need(s and s['b']>=b and s['surface']==q['surface'] and s['mode']=='plant' and s.get('path') is None,'wave requires unchanged both-foot finite support')
    need(all(max(a,g['i'][0])>=min(b,g['i'][1]) for g in B.hand_waves),'overlap of independently authored hand waves not supported')
    for k in (p['raise'][1],p['swing_out'][1],p['swing_back'][1]):
        for j,ang in pose_at(q,p,k,B.M['elbow_rest']).items():
            for m,v in ang.items():
                L=SK.limit(j,m);need(L.lo<=v<=L.hi,f'calibrated wave {j}.{m} outside original anatomical joint limit')
    B.hand_waves.append(dict(i=[a,b],request=r['id'],metric=q,phases=p));B.state(r,'waves')
    W.declare('requests.'+r['id']+'.hand_wave',dict(hand=side,source_effect_i=p['swing_out'][1],evidence=q['evidence']),'explicit draft calibrated joint/timing wave; actual material/force/visual/source approval still held')

def measure(motion,stage,base):
    """Independent actual serialized FK, not intended angles or a label."""
    from gates import temporal as T
    import skeleton as SK
    N=T.Motion(motion,base);out={}
    for r in stage['requests']:
        if r['verb']!='wave':continue
        q=stage_record(stage,r);w=r['actor'];side=q['hand'];a,b=r['i'];p=r['phases'];effect=p['swing_out'][1];back=p['swing_back'][1]
        need(w in N.skeleton and motion['skeletons'][w]['sha256']==q['rig_sha256'],'actual wave rig different from exact metric');need(all(N.need[w][a:b+1]),'wave actor absent from actual native data')
        J=N.joint;turn=N.turn[w];wrist=J(w,side+'wrist');shoulder=J(w,side+'shoulder');idx=J(w,side+'index4')-J(w,side+'index1');palm=N.patch(w,side+'palm');need(palm is not None,'actual wave palm calibration missing')
        # Reconstruct actual original FK joint rotation for every native tick;
        # calibrated target is compared in the local anatomical frame.
        rest=12.;error=0.;finger_error=0.;dev=[]
        for k in range(a,b+1):
            expected=pose_at(q,p,k,rest)
            for j,ang in expected.items():
                local=turn[T.PARENT[j]][k].T@turn[j][k];actual,off=SK.movements(j,local)
                need(off<.02 and set(actual)==set(ang),'actual wave rotation cannot be expressed within joint axes')
                error=max(error,max(abs(actual[m]-v) for m,v in ang.items()))
                if j==side+'wrist':dev.append(actual['dev'])
            for f in SK.FINGERS:
                for n in (1,2,3):
                    j=side+f+str(n);R=turn[T.PARENT[j]][k].T@turn[j][k];finger_error=max(finger_error,float(np.linalg.norm(R-np.eye(3))))
        need(error<=.05 and finger_error<=.002,'actual hand wave pose differs from independently authored open-hand trajectory')
        arm=np.linalg.norm(shoulder[a]-J(w,side+'elbow')[a])+np.linalg.norm(J(w,side+'elbow')[a]-wrist[a]);normal=turn[palm['joint']]@np.asarray(palm['normal']);idx=idx/np.linalg.norm(idx,axis=1)[:,None];up=turn['pelvis']@np.array([0.,1.,0.]);forward=turn['pelvis']@np.array([0.,0.,1.]);peaks=[effect,back]
        raised=[float((wrist[k]-shoulder[k])@up[k]) for k in peaks];orient=[float(normal[k]@forward[k]) for k in peaks];finger_up=[float(idx[k]@up[k]) for k in peaks]
        need(all(x>=-.1*arm for x in raised) and all(x>=.35 for x in orient) and all(x>=.55 for x in finger_up) and min(float((wrist[k]-wrist[a])@up[k]) for k in peaks)>=.35*arm,'actual open palm not raised and visibly facing forward for wave')
        want=q['pose_deg']['wrist']['dev'];amp=q['swing_deg'];need(abs(dev[effect-a]-(want+amp))<.05 and abs(dev[back-a]-(want-amp))<.05,'actual alternating wave not at exact source effect and authored return')
        drift=max(float(np.max(np.linalg.norm(J(w,x+'ankle')[a:b+1]-J(w,x+'ankle')[a],axis=1))) for x in 'LR');need(drift<=.001,'wave moved a planted foot')
        for x in 'LR':need(sum(c.get('mode')=='plant' and c.get('a',{}).get('actor')==w and c['a'].get('patch')==x+'sole' and c.get('b',{}).get('surface')==q['surface'] and c['i']['hold'][0]<=a<=b<=c['i']['hold'][1] for c in motion['contacts'])==1,'wave stationary support lifecycle absent')
        out[r['id']]=dict(status='PROVISIONAL_ACTUAL_ARTICULATED_WAVE',production_eligible=False,hand=side,source_effect_i=effect,negative_peak_i=back,wrist_dev_deg=[float(dev[effect-a]),float(dev[back-a])],raised_shoulder_relative_m=raised,palm_forward_cos=orient,finger_up_cos=finger_up,actual_local_error_deg=error,open_finger_rotation_error=finger_error,foot_drift_m=drift,force_material_visual='HOLD_INDEPENDENT_CALIBRATION_AND_SOURCE_REVIEW')
    return out
