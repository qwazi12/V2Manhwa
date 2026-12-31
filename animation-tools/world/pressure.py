"""Opt-in retarded-time native world pressure pulse. No body, camera or art adoption.

A proposed pressure config must be compiled to native per-instance events and
verified by an exact static replay. Plain World rejects explicit pressure
config rather than silently using instantaneous timing. No new global force
law: attenuation and material response remain the native World.field/run.
"""
import copy,hashlib,json,math
from pathlib import Path
import numpy as np
from engine import World,key
RULES='retarded-pressure-1';STEP=1/48
def require(ok,why):
    if not ok:raise ValueError(why)
def finite(v):return isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def near(a,b,tol=1e-8):return abs(float(a)-float(b))<=tol
def radius(p,c):return float(np.linalg.norm((np.asarray(p)-np.asarray(c))[[0,2]]))
def signed_gap(p,c,t,launch,speed):return radius(p,c)-speed*(t-launch)
def event_vector(p,c,spec):
    d=np.asarray(p,float)-np.asarray(c,float);d[1]=0.;r=float(np.linalg.norm(d));require(r>1e-5,'pressure instance exactly at center has no outward direction')
    v=d/r*spec['horizontal_speed_mps'];v[1]=spec['vertical_speed_mps'];return v.tolist()
def clock_title(C):return C['origin_seconds']+C['launch_frame']/C['fps']
def state_hash(W):return digest(dict(track=W.track,hits=W.hits,log=W.log))
def validate(d,compiled=False):
    cfg=d.get('pressure_propagation');require(isinstance(cfg,dict) and cfg.get('format')==RULES,'invalid pressure schema')
    require(cfg.get('state')==('COMPILED' if compiled else 'PROPOSED'),'pressure state must be compiled for replay or proposed for compilation')
    c=cfg.get('clock',{});fps=c.get('fps');orig=c.get('origin_seconds');start=c.get('launch_frame');end=c.get('end_frame')
    require(type(fps) is int and fps==24 and finite(orig) and orig>=0 and type(start) is int and type(end) is int and 0<=start<end,'invalid exact 24fps pressure clock')
    require(near(max(x['t1'] for x in d['shots']),orig+end/fps),'pressure clock end differs from world shots')
    refs=c.get('source_refs');require(isinstance(refs,list) and bool(refs),'source-linked event clock needs evidence')
    panels=set()
    for r in refs:
        require(isinstance(r,dict) and isinstance(r.get('id'),str) and r.get('id') not in panels and r.get('role') in ('source_panel','timing','prior_world'),'invalid/duplicate source anchor')
        panels.add(r['id']);require(Path(r['path']).is_file() and file_sha(r['path'])==r['sha256'],'pressure source/clock bytes changed')
    require(any(r['role']=='source_panel' for r in refs) and any(r['role']=='timing' for r in refs),'need source panel and exact timing refs')
    if 'point_emitter' in cfg:raise ValueError('retarded pressure config does not authorize unobserved beam emitter')
    center=cfg.get('center_xyz');require(isinstance(center,list) and len(center)==3 and all(finite(x) for x in center),'invalid pressure center')
    require(finite(cfg.get('speed_mps')) and cfg['speed_mps']>0,'invalid propagation speed')
    require(cfg.get('distance_metric')=='horizontal_xz' and cfg.get('attenuation')=='native-radius-over-radius-plus-distance','unsupported propagation/attenuation, never silently substitute')
    ids=[f['id'] for f in d['forces']];require(len(ids)==len(set(ids)),'duplicate force')
    forces={f['id']:f for f in d['forces']};launch=clock_title(c)
    pulse=forces.get(cfg.get('pulse_force_id'));cut=forces.get(cfg.get('cutoff_force_id'));require(pulse is not None and pulse['kind']=='push','pulse force must be a named native push')
    # Preserve exact legacy y-coordinate for force law; propagation center
    # shares horizontal origin with both existing pulse and draw.
    for f in [pulse]+([cut] if cfg.get('cutoff_force_id') is not None and cut is not None else []):
        require(np.linalg.norm((np.asarray(f['pos'])-np.asarray(center))[[0,2]])<1e-8 and finite(f.get('radius')) and f['radius']>0,'native pressure/cutoff origin or radius mismatch')
        K=f.get('strength');require(isinstance(K,list) and len(K)>=2 and all(isinstance(x,list) and len(x)==2 and all(finite(y) for y in x) and x[1]>=0 for x in K) and all(a[0]<b[0] for a,b in zip(K,K[1:])),'invalid native strength envelope')
    require(pulse['strength'][0][0]>=launch-1e-8 and pulse['strength'][0][1]==0 and pulse['strength'][-1][1]==0 and any(x[1]>0 for x in pulse['strength']),'pulse must start at zero on/after launch, then end at zero')
    if cfg.get('cutoff_force_id') is not None:
        require(cut is not None and cut['kind']=='pull' and cut['id']!=pulse['id'],'cutoff force must name native pull')
        after=[x for x in cut['strength'] if x[0]>=launch-1e-8]
        require(bool(after) and near(after[0][0],launch) and after[0][1]>0 and after[-1][1]==0 and all(a[1]>=b[1] for a,b in zip(after,after[1:])),'pull must preserve prior growth and decline from exact launch to zero')
    specs=cfg.get('instances');require(isinstance(specs,list) and bool(specs),'pressure response needs explicit instance inventory')
    entities={x['id']:x for x in d['entities']};seen=set()
    for spec in specs:
        i=spec.get('id');require(i in entities and entities[i]['kind']=='debris' and i not in seen,'unknown, duplicate or non-debris pressure instance')
        seen.add(i);require(all(finite(spec.get(k)) for k in ('horizontal_speed_mps','vertical_speed_mps','spin_deg_s')) and spec['horizontal_speed_mps']>0 and spec['vertical_speed_mps']>=0,'invalid authored impulse parameters')
        require(spec.get('source_ref_id') in panels,'instance impulse missing source/provenance anchor')
    tagged=[]
    for e in d['events']:
        if 'pressure_pulse' in e:
            require(e['pressure_pulse']==cfg['pulse_force_id'],'foreign tagged pressure event')
            tagged.append(e)
        elif e['t']>=launch and any(x['id'] in seen and 'impulse' in x for x in e['effects']):
            raise ValueError('ambiguous extra post-launch impulse on pressure instance; double impulse refused')
    if not compiled:require(not tagged,'proposed pressure must not include compiled impulses');return cfg
    proof=cfg.get('receipt');require(isinstance(proof,dict),'compiled pulse receipt missing')
    body={k:v for k,v in proof.items() if k!='receipt_sha256'};require(digest(body)==proof.get('receipt_sha256'),'compiled pressure receipt changed')
    require(digest(tagged)==proof.get('events_sha256'),'compiled pressure event bytes changed')
    require(len(tagged)==len(specs)==len(proof.get('arrivals',[])),'missing/extra compiled event')
    by={s['id']:s for s in specs};found=set();A={a['id']:a for a in proof['arrivals']};require(len(A)==len(specs),'duplicate arrival evidence')
    for e in tagged:
        require(len(e['effects'])==1 and near(e['t']/STEP,round(e['t']/STEP),1e-6),'pressure event must be single instance on exact native step')
        x=e['effects'][0];i=x['id'];require(i in by and i not in found and i in A,'duplicate or wrong pressure instance')
        found.add(i);a=A[i];require(near(a['arrival_seconds'],e['t']) and a['prior_step_gap_m']>0 and a['current_step_gap_m']<=1e-8 and e['t']>=launch,'not first causal crossing')
        g=signed_gap(a['position_before'],center,e['t'],launch,cfg['speed_mps']);require(near(g,a['current_step_gap_m'],1e-7),'arrival geometry contradicts front clock')
        require(np.allclose(x['impulse'],event_vector(a['position_before'],center,by[i]),atol=1e-8,rtol=0) and near(x.get('spin'),by[i]['spin_deg_s']),'compiled impulse vector or spin changed')
    return cfg
class _OneForce:
    def __init__(s,W,f):s.d={'forces':[f]};s.law=W.law;s.lee=W.lee
class PressureWorld(World):
    _explicit_pressure_adapter=True
    def __init__(s,d,step=STEP):
        d=json.loads(Path(d).read_text()) if not isinstance(d,dict) else copy.deepcopy(d);require(near(step,STEP),'pressure compile/replay requires native 48Hz step')
        s.cfg=validate(d,compiled=True);s.center=s.cfg['center_xyz'];s.speed=s.cfg['speed_mps'];s.launch=clock_title(s.cfg['clock']);super().__init__(d,step)
        require(state_hash(s)==s.cfg['receipt']['trajectory_sha256'],'compiled pressure replay trajectory mismatch')
    def field(s,p,t,gain=None):
        if not hasattr(s,'_oneforce'):s._oneforce=[(f,_OneForce(s,f)) for f in s.d['forces']]
        out=np.zeros(3);delay=radius(p,s.center)/s.speed
        for f,q in s._oneforce:
            local=t
            if f['id']==s.cfg['pulse_force_id']:local=t-delay
            elif f['id']==s.cfg.get('cutoff_force_id') and t>s.launch:local=max(s.launch,t-delay)
            out+=World.field(q,p,local,gain)
        return out
class _DynamicPressureWorld(PressureWorld):
    def __init__(s,d):
        d=copy.deepcopy(d);s.cfg=validate(d,compiled=False);s.center=s.cfg['center_xyz'];s.speed=s.cfg['speed_mps'];s.launch=clock_title(s.cfg['clock'])
        s.specs={x['id']:x for x in s.cfg['instances']};s.arrivals=[];s.generated=[];s.seen=set();s.last_gap={}
        World.__init__(s,d,STEP)
    def rain(s,t):
        # Native World.run's per-substep hook before integrating all instances.
        # Use exact pre-step state, not rounded 24fps positions. Do not alter
        # positions, reset velocities, or add a second pulse.
        for i,spec in s.specs.items():
            if i in s.seen:continue
            p=s.S[i]['p'].copy();g=signed_gap(p,s.center,t,s.launch,s.speed)
            if t>=s.launch and g<=0:
                prev=s.last_gap.get(i);require(prev is not None and prev>0,'pressure already reached before recorded prior step')
                v=event_vector(p,s.center,spec);e=dict(t=t,cause='source-timed pressure front reaches persistent instance',pressure_pulse=s.cfg['pulse_force_id'],effects=[dict(id=i,impulse=v,spin=spec['spin_deg_s'])])
                s.apply(e);s.generated.append(e);s.seen.add(i);s.arrivals.append(dict(id=i,arrival_seconds=t,position_before=p.tolist(),prior_step_gap_m=prev,current_step_gap_m=g))
            s.last_gap[i]=g
        return World.rain(s,t)
def compile_world(doc):
    """Return compiled typed document and exact evidence. Explicit, no side effects."""
    d=copy.deepcopy(doc);dyn=_DynamicPressureWorld(d);require(len(dyn.generated)==len(dyn.specs),'some pressure instances did not arrive before scene ends')
    # Camera-independent exact pre-launch state vs same native laws without
    # pressure delay. A typed propagation may not alter earlier world state.
    baseline=copy.deepcopy(d);baseline.pop('pressure_propagation');base=World(baseline,STEP)
    n=int(math.ceil(dyn.launch*24-1e-8));require(all(dyn.track[i][:n]==base.track[i][:n] for i in dyn.track),'pressure changed pre-launch native state')
    d['events']+=dyn.generated;d['events'].sort(key=lambda x:x['t']);c=d['pressure_propagation'];c['state']='COMPILED'
    tagged=[e for e in d['events'] if 'pressure_pulse' in e];receipt=dict(rule=RULES,events_sha256=digest(tagged),trajectory_sha256=state_hash(dyn),arrivals=dyn.arrivals,prelaunch_matching_samples=n*len(dyn.track),native_step_s=STEP)
    receipt['receipt_sha256']=digest(receipt);c['receipt']=receipt
    static=PressureWorld(d,STEP);require(state_hash(static)==state_hash(dyn) and static.track==dyn.track and static.log==dyn.log and static.hits==dyn.hits,'dynamic/static replay differs')
    return d,receipt
def verify_compiled(doc):
    """Re-derive all arrivals/impulses from source clock, not just saved claims."""
    d=copy.deepcopy(doc);cfg=validate(d,compiled=True);receipt=cfg['receipt'];d['events']=[x for x in d['events'] if 'pressure_pulse' not in x];cfg.pop('receipt');cfg['state']='PROPOSED'
    rebuilt,r=compile_world(d);require(rebuilt==doc and r==receipt,'compiled pressure evidence is stale or fabricated')
    return r
