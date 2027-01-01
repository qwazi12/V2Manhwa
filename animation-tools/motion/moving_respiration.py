"""Exact reviewed moving-torso respiration proxy for continuous source walking.

A calibrated geometric acting motion, NOT evidence of actual pulmonary tissue,
source health, measured respiration of a human, or a physical load waiver.
Requires exact current source span, metric rig, independent approved AAG
documentary calibration of angles, period, phase and observed excursion.
Every native tick is measured from actual local/world joint geometry, with
segment-model COM and existing F3 support/temporal/grasp gates still mandatory.
"""
import hashlib,json,math
from pathlib import Path
import numpy as np
from character import skeleton as SK
from grey3d.motion3_clock import MotionClock
FORMAT='moving-respiration-1';RULES='moving-respiration-geometry-1'
PARAM='moving_respiration'
class Refused(ValueError):pass
def need(x,why):
    if not x:raise Refused(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(d):return sha(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def hx(v):return isinstance(v,str) and len(v)==64 and all(c in '0123456789abcdef' for c in v)
def equal(a,b):return digest(a)==digest(b)
def requests_for(stage,actor):return [r for r in stage['requests'] if r['actor']==actor and PARAM in (r.get('params') or {})]
def model(stage,actor,*,plan=None):
    rs=requests_for(stage,actor)
    if not rs:return None
    rr=[r for r in stage['requests'] if r['actor']==actor];clock=MotionClock(stage['hz'],stage['samples_n'])
    # Deliberately one continuous, unencumbered, source-authored walk. Other
    # mixed/gap/contact physiology must be modelled independently later.
    need(len(rs)==len(rr)==1,'moving respiration requires one continuous source walk without overlapping action')
    r=rs[0];d=r['params'][PARAM]
    need(r['verb']=='walk' and r['i']==[0,clock.terminal_i] and r['part'] in ('L','R') and set(r['params'])=={PARAM},'moving respiration requires exact continuous source walk and authored foot')
    need(type(d) is dict and set(d)=={'format','actor','action','plan_sha256','rig_sha256','source','torso_length_m','amplitude_deg','period_s','phase_rad','chest_excursion_m','calibration'} and d['format']==FORMAT,'wrong moving physiology calibration schema')
    need(d['actor']==actor and d['action']==r['id'] and d['plan_sha256']==stage['source']['plan_sha256'] and hx(d['rig_sha256']),'moving physiology wrong actor/action/plan/rig scope')
    need(isinstance(d['calibration'],str) and d['calibration'].strip(),'independent source calibration citation required')
    for k in ('torso_length_m','amplitude_deg','period_s','phase_rad'):need(finite(d[k]),'nonfinite calibrated respiration '+k)
    need(d['torso_length_m']>0 and .25<=d['amplitude_deg']<=2.0 and 2.0<=d['period_s']<=6.0 and 0<=d['phase_rad']<2*math.pi,'unsupported calibrated torso/posture/amplitude/period/phase')
    lohi=d['chest_excursion_m'];need(type(lohi) is list and len(lohi)==2 and all(finite(x) for x in lohi) and .001<=lohi[0]<lohi[1]<=.035,'calibrated chest excursion scope missing/unsafe')
    need(clock.terminal_i/float(clock.hz)>=d['period_s'],'moving respiration source span lacks one complete calibrated period')
    people=[p for p in stage['people'] if p['id']==actor];need(len(people)==1,'foreign actor')
    p=people[0];living=p.get('source_living')
    need(p.get('posture')=='standing' and type(living) is dict and living.get('plan_sha256')==d['plan_sha256'] and len(living.get('spans',[]))==1,'exact source conscious standing continuity required')
    span=living['spans'][0];need(span['i'][0]==0 and 0<=span['i'][1]<=clock.terminal_i and len(span['evidence'])==1,'source initial standing eligibility not exact continuous walk origin')
    e=span['evidence'][0];need(e['id']==r['id'] and e['verb']=='walk' and e['source']==d['source'],'moving respiration exact told source occurrence differs')
    need(not any(t.get('holder') or t.get('held_by') or (t.get('at') or {}).get('held_by') for t in stage.get('things',[])),'moving respiration with held object not established')
    if plan is not None:
        a=[a for a in plan['actions'] if a['id']==r['id']]
        need(len(a)==1 and a[0]['actor']==actor and a[0]['role']=='told' and a[0]['verb']=='walk' and a[0]['prov']==d['source'] and plan['plan_sha256']==d['plan_sha256'],'exact authored plan source differs')
        from plan import continuity_obligations as CO
        rows=CO.derive(plan)['actors'][actor];cursor=0
        for x in rows:
            need(x['f'][0]==cursor and x['present'] and x['state']['conscious'] is True and x['state']['posture'] in ('standing','moving'),'source moving presence/condition/posture has unresolved interval')
            cursor=x['f'][1]
        need(cursor==plan['timing']['frames'],'incomplete continuous source actor scope')
        per=clock.terminal_i//cursor;effect=plan['timing']['actions'][d['action']]['effect']
        need(span['i'][1]==effect*per-1,'source standing-to-moving effect onset differs from initial living span')
    return d

def rig(d,raw):
    need(sha(raw)==d['rig_sha256'],'moving physiology calibrated rig bytes changed')
    sk=SK.Skeleton(json.loads(raw));length=sum(sk.length(j) for j in ('spine1','spine2','chest'))
    need(abs(length-d['torso_length_m'])<=2e-6 and .10<=length/sk.height<=.30,'independent torso calibration differs from exact anatomically proportional rig length')
    return sk

def lean_track(stage,d):
    clock=MotionClock(stage['hz'],stage['samples_n']);t=np.arange(clock.samples_n,dtype=float)/float(clock.hz)
    # Nonnegative geometric torso envelope (total calibrated torso flex divided
    # over three spine joints), separate from actual gait/root lean. The phase
    # is on the global native clock, never restarted at a shot cut.
    return .5*d['amplitude_deg']*(1+np.sin(2*np.pi*t/d['period_s']+d['phase_rad']))

def measure(stage,M,rigs):
    """Independent numerical readback from actual motion-3 arrays. Ignores
    the producer's receipt or proposed waveform, derives from selected
    stage/rig calibration. Existing independent F3 verifies actual COM
    support/contact forces; this report measures trajectory, not load."""
    from gates import support as SUP
    clock=MotionClock.from_motion(M);need((clock.hz,clock.samples_n)==(MotionClock(stage['hz'],stage['samples_n']).hz,stage['samples_n']),'moving respiration native clock differs')
    n=clock.samples_n;need(len(M['samples'])==n,'incomplete actual motion sample roster');out={}
    for p in stage['people']:
        a=p['id'];d=model(stage,a)
        if d is None:continue
        need(a in rigs and M['skeletons'][a]['sha256']==d['rig_sha256'],'wrong actual measured rig')
        sk=rig(d,rigs[a]);expected=lean_track(stage,d);J=[];neutral=[];delta=[];pitch=[];joint_error=0.
        for i,row in enumerate(M['samples']):
            need(row['i']==i and a in row['actors'],'actual moving actor missing')
            r=row['actors'][a];q=r['root']['q'];rootR=SK.from_quaternion(q)
            # Existing gait solver may add physical reach/crouch lean.
            # Derive its baseline from the actual measured root rotation;
            # the separate authored torso flex must match exactly on top.
            base_pitch=float(math.degrees(math.asin(np.clip(-rootR[1,2],-1,1))))
            base_lean=base_pitch/.7;pitch.append(base_pitch)
            baseline=dict(r['local'])
            for j in ('spine1','spine2','chest'):
                actual=SK.from_quaternion(r['local'][j]);want=SK.turn(j,{'flex':float(base_lean/10+expected[i]/3)})
                need(float(np.max(abs(actual-want)))<=2e-6,'actual calibrated torso joint rotation differs '+j+' tick '+str(i))
                baseline[j]=SK.to_quaternion(SK.turn(j,{'flex':base_lean/10}))
            world=sk.fk_local(r['root'],r['local']);obs={k:np.asarray(v,float) for k,v in r['joints'].items()}
            need(set(obs)==set(world),'actual full joint roster differs')
            error=max(float(np.linalg.norm(obs[k]-world[k])) for k in obs);joint_error=max(joint_error,error)
            need(error<=3e-6,'actual calibrated torso FK/world joint positions differ')
            zero=sk.fk_local(r['root'],baseline)
            # Independently reconstructed same measured pose without ONLY
            # the calibrated torso flex. This is geometry, not another
            # measured support trajectory or a counterfactual load proof.
            delta.append(rootR.T@(obs['chest']-zero['chest']))
            J.append(obs);neutral.append(zero)
        D=np.stack(delta);exc=float(np.linalg.norm(np.ptp(D,axis=0)))
        need(d['chest_excursion_m'][0]<=exc<=d['chest_excursion_m'][1],'actual native incremental torso excursion outside independent source calibration '+str(exc))
        # Reconstruct actual whole-body centre of mass only from native
        # measured joints and standard segment model, not producer label.
        com=SUP.mass_centre(lambda k:np.stack([x[k] for x in J]))
        need(com.shape==(n,3) and np.isfinite(com).all(),'actual COM trajectory unknown')
        neutral_com=SUP.mass_centre(lambda k:np.stack([x[k] for x in neutral]));effect=com-neutral_com
        need(np.isfinite(effect).all() and np.max(np.linalg.norm(effect,axis=1))>1e-6,'actual calibrated torso has no measurable geometric COM effect')
        vel=np.diff(com,axis=0)*float(clock.hz);acc=np.diff(vel,axis=0)*float(clock.hz)
        need(np.isfinite(vel).all() and np.isfinite(acc).all(),'actual moving COM derivative nonfinite')
        out[a]=dict(scope=[0,n-1],calibration_sha256=digest(d),rig_sha256=d['rig_sha256'],torso_m=d['torso_length_m'],actual_chest_excursion_m=exc,local_torso_fk_max_error_m=joint_error,actual_gait_root_pitch_range_deg=[min(pitch),max(pitch)],incremental_geometric_com_peak_m=float(np.max(np.linalg.norm(effect,axis=1))),native_com_sha256=digest(com.tolist()),native_com_speed_peak_mps=float(np.linalg.norm(vel,axis=1).max()),native_com_acceleration_peak_mps2=float(np.linalg.norm(acc,axis=1).max()),authority='CALIBRATED_GEOMETRIC_POSTURE_PROXY_ONLY')
    return dict(format=RULES,actors=out,production_release=False,limitation='actual joint/torso/native COM geometric replay only; no human tissue/condition/source visual truth, support load/friction or true respiratory measurement; existing independent F3 mandatory')
