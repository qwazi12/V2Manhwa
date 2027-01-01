"""Source-grounded, slow two-foot crouching movement contract.

The source establishes a standing→crouching transition, not depth or load.
Depth is an independent *draft* metric input tied to exact source and floor.
The normal articulated solver executes FK/IK and original physical gates.
No loaded, one-foot, kneeling, deep squat or ballistic interpretation.
"""
import math
FORMAT='grounded-crouch-1'
def need(x,msg):
    if not x:raise ValueError(msg)
def source(plan,action,metric):
    keys={'format','plan_sha256','action','actor','surface','lower_m','evidence'}
    need(type(metric) is dict and set(metric)==keys and metric['format']==FORMAT,'exact grounded crouch metric record required')
    person=plan['opening']['people'][action['actor']]
    need(metric['plan_sha256']==plan['plan_sha256'] and metric['action']==action['id'] and metric['actor']==action['actor'] and metric['surface']==person['support'],'stale/foreign crouch source, actor or support')
    need(action['role']=='told' and action['prov']['kind']=='source' and action['verb']=='crouch' and action['target'] is None and action.get('recipient') is None,'only an explicit untargeted body crouch is solved')
    event=next(e for e in plan['reader']['events'] if e['id']==action['event'])
    need(event['actor']==action['actor'] and event['verb']=='crouch' and event['already'] is False and event['target'] is None,'opening crouch or ambiguous source verb is not a transition')
    v=metric['lower_m'];need(type(v) in (int,float) and math.isfinite(v) and v>0,'positive finite sourced crouch depth required')
    ev=metric['evidence'];need(type(ev) is dict and set(ev)=={'kind','sha256','description'} and ev['kind'] in ('synthetic-fixture','metric-draft') and isinstance(ev['sha256'],str) and len(ev['sha256'])==64 and all(c in '0123456789abcdef' for c in ev['sha256']) and isinstance(ev['description'],str) and ev['description'].strip(),'crouch depth has no explicit draft calibration provenance')
    i=plan['timing']['actions'][action['id']]
    a,b=i['f'];effect=i['effect'];start=i['phases']['action'][0]
    need(a<start<effect<b and i['phases']['action'][1]==effect,'source anticipation/lower/effect/hold timing not supported exactly')
    # No concurrent source action imposing alternate legs/load. Independent
    # gaze or another actor is allowed only if the usual geometry/F3 permits.
    for q in plan['actions']:
        if q['actor']!=action['actor'] or q['id']==action['id']:continue
        u,w=plan['timing']['actions'][q['id']]['f']
        if max(a,u)<min(b,w):need(q['verb'] in ('look','notice','breathe','wait'),'overlapping crouch and other body/load action not solved')
    return dict(anticipate=[a,start],lower=[start,effect],hold=[effect,b])

def native(rq,leg,hz):
    metric=(rq.get('params') or {}).get('grounded_crouch')
    need(type(metric) is dict and metric.get('format')==FORMAT,'missing exact grounded crouch contract')
    need(metric.get('action')==rq['id'] and metric.get('actor')==rq['actor'],'native crouch role differs')
    d=metric['lower_m'];need(type(d) in (int,float) and math.isfinite(d) and .02*leg<=d<=.22*leg,'crouch depth exceeds bounded flat-footed morphology')
    phase=rq['phases']['lower'];T=(phase[1]-phase[0])/hz;need(T>0,'crouch lower duration absent')
    # Quintic second derivative has maximum 10/sqrt(3). Never ask the
    # existing flat-foot model for acceleration over its original limit.
    need((10/math.sqrt(3))*d/(T*T)<=7.,'crouch depth/timing exceeds supported vertical acceleration')
    return float(d),metric['surface']

def measure(motion,stage,people,world):
    """Independently measure actual native FK pelvis and hold, not requested depth."""
    import numpy as np
    # Existing world-actor posture band; use actual finite supporting floor
    # elevation instead of absolute world y. No threshold relaxation.
    from gates.world_actors import POSTURES
    lo,hi=POSTURES['crouching'];standing=POSTURES['standing'][0]
    out={}
    for r in stage['requests']:
        if r['verb']!='crouch':continue
        who=r['actor'];p=people[who];metric=r['params']['grounded_crouch'];floor=world.surfaces[metric['surface']]['y'];height=p.sk.height
        y=np.array([f['actors'][who]['joints']['pelvis'][1] for f in motion['samples']],float);rat=(y-floor)/height
        a,b=r['phases']['hold'];need(np.all((rat[a:b+1]>=lo)&(rat[a:b+1]<=hi)),f"{who}: actual grounded crouching pelvis outside existing posture band; [{float(rat[a:b+1].min()):.4f}, {float(rat[a:b+1].max()):.4f}]")
        need(float(y[r['i'][0]]-y[a])>=metric['lower_m']*.65,'actual crouch did not lower by requested depth')
        rise=next((q for q in stage['requests'] if q['actor']==who and q['verb']=='stand_up' and q['i'][0]>=r['i'][1]),None)
        if rise:
            c,d=rise['phases']['settle'];need(np.all(rat[c:d+1]>=standing),'actual rise did not restore standing at source effect')
        out[r['id']]=dict(actor=who,hold_i=[a,b],pelvis_height_ratio=[float(rat[a:b+1].min()),float(rat[a:b+1].max())],lowering_m=float(y[r['i'][0]]-y[a]),rise_i=rise['phases']['settle'] if rise else None,production_eligible=False)
    return out
