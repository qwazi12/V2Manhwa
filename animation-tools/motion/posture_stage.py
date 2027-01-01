"""Source-specific roles to generic finite seated-support solver (single actor).
No synthesized furniture/physics; unsupported actions, additional people and
props, unknown seat geometry or source calibration stay blocked.
"""
import copy,math
import numpy as np
RULE='source-supported-posture-1'
BINDING='seat-support-binding-1'
def need(x,msg):
    if not x:raise ValueError(msg)
def vec(x,n):return isinstance(x,(tuple,list)) and len(x)==n and all(type(v) in (float,int) and math.isfinite(v) for v in x)
def rotation(q):
    w,x,y,z=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
def compile(stage,b):
    need(type(b) is dict and set(b)=={'format','source','actor','chair','skeleton_sha256','chair_yaw_deg','chair_friction','seat_anchor_m','sole_anchors_m','stand_root_m','lean_end_i','lean_deg','breath','normal_capacity_N','initial_min_seat_bw'} and b['format']==BINDING and isinstance(b['source'],str) and b['source'].strip(),'exact source-authored seat/support binding required')
    need(len(stage['people'])==len(stage['things'])==1,'seated physical lane supports one actor and one fixed named chair; additional actors/props require coupled solver')
    p,t=stage['people'][0],stage['things'][0];need(p['id']==b['actor'] and t['id']==b['chair'] and p['posture']=='sitting','source actor/chair/posture differs')
    need(t['shape'].get('kind')=='box' and vec(t['shape'].get('size'),3) and all(x>0 for x in t['shape']['size']),'finite authored chair bearing top shape required')
    need('surface' in t['at'] and t['at']['surface']==p['surface'] and vec(t['at'].get('p'),2),'chair must be fixed on actor floor')
    need(type(b['skeleton_sha256']) is str and len(b['skeleton_sha256'])==64 and all(x in '0123456789abcdef' for x in b['skeleton_sha256']),'exact seat-bearing source skeleton SHA required')
    need(vec(b['seat_anchor_m'],3) and vec(p['at'],2) and np.linalg.norm(np.array(p['at'])-np.array(b['seat_anchor_m'])[[0,2]])<=1e-6,'seated actor placement must be exact authored bearing anchor, not arbitrary floor position')
    floor=next(s for s in stage['surfaces'] if s['id']==p['surface']);o=next(o for o in stage['objects'] if o['id']==floor['object']);R=rotation(o['q']);P=np.array(floor['local'])@R.T+o['p']
    need(np.ptp(P[:,1])<1e-6 and STMONO(P),'chair floor must be a finite up-facing level support')
    y=float(P[:,1].mean());cx,cz=t['at']['p'];q=b['chair_yaw_deg'];need(type(q) in (int,float) and math.isfinite(q),'chair bearing is unknown');a=math.radians(q)/2
    # The visible prop keeps its exact source ID. Surface top dimensions are
    # derived from the declared box, not from actor's requested contact point.
    objects=[dict(id=o['id'],static=True,transforms=[dict(p=o['p'],q=o['q'])]) for o in stage['objects']]
    need(t['id'] not in {o['id'] for o in objects},'chair has duplicate world object ID')
    objects.append(dict(id=t['id'],static=True,transforms=[dict(p=[cx,y,cz],q=[math.cos(a),0,math.sin(a),0])]))
    sx,h,sz=t['shape']['size'];fr=b['chair_friction'];need(type(fr) is dict and set(fr)=={'value','source'} and type(fr['value']) in (int,float) and math.isfinite(fr['value']) and fr['value']>=0 and isinstance(fr['source'],str) and fr['source'].strip(),'source chair friction not known')
    seat_id=t['id']+'_seat_top';need(seat_id not in {x['id'] for x in stage['surfaces']},'duplicate seat surface')
    surfaces=copy.deepcopy(stage['surfaces'])+[dict(id=seat_id,object=t['id'],material='source-authored chair bearing top',friction=fr,local=[[-sx/2,h,-sz/2],[-sx/2,h,sz/2],[sx/2,h,sz/2],[sx/2,h,-sz/2]])]
    Rq=stage['requests'];need(Rq and all(r['actor']==p['id'] and r['verb'] in ('idle','stand_up') for r in Rq),'only seated idle and a single explicit sit-to-stand currently supported; no proxy actions')
    rise=[r for r in Rq if r['verb']=='stand_up'];need(len(rise)<=1,'multiple/posture transitions not built')
    for r in Rq:
        if r['verb']=='idle':need(r.get('target') in (None,{'thing':t['id']}),'idle target differs from exact named source chair')
        else:need(r.get('target') is None,'unsupported rise target')
    if rise:
        t0,t1=rise[0]['i'];mid=b['lean_end_i'];need(type(mid) is int and 0<=t0<mid<t1<stage['samples_n'] and vec(b['stand_root_m'],3),'actual authored lean/rise phases must lie in exact source action window')
        need(all(r['i'][1]<=t0 or r['i'][0]>=t1 for r in Rq if r['verb']=='idle'),'overlapping idle and rise source actions')
        phases=dict(sit_end_i=t0,lean_end_i=mid,rise_end_i=t1);mode='sit_to_stand'
    else:
        need(b['stand_root_m'] is None and b['lean_end_i'] is None,'idle cannot invent rise');phases={};mode='seated_idle'
    # Spec's full timeline, chair, floor, phases and facing are derived from
    # actual stage data; the remaining calibrated author inputs stay explicit.
    return dict(format='supported-posture-1',actor=p['id'],skeleton_sha256=b['skeleton_sha256'],hz=stage['hz'],samples_n=stage['samples_n'],mode=mode,objects=objects,surfaces=surfaces,seat_surface=seat_id,floor_surface=floor['id'],yaw_deg=p['facing'],seat_anchor_m=b['seat_anchor_m'],sole_anchors_m=b['sole_anchors_m'],stand_root_m=b['stand_root_m'],phases=phases,lean_deg=b['lean_deg'],breath=b['breath'],normal_capacity_N=b['normal_capacity_N'],initial_min_seat_bw=b['initial_min_seat_bw'])
def STMONO(P):
    return len(P)>=3 and np.linalg.norm(np.cross(P[1]-P[0],P[2]-P[0]))>1e-8 and np.cross(P[1]-P[0],P[2]-P[0])[1]>0
def from_plan(plan,stage,b):
    need(len(plan['characters'])==len(plan['props'])==1,'seated lane one exact actor and source chair')
    who=plan['characters'][0]['id'];prop=plan['props'][0];opening=plan['opening']['people'][who]
    need(opening['posture']=='sitting' and opening['near']==prop['id'] and prop['kind']=='fixed' and opening['support']==stage['people'][0]['surface'],'source opening must establish sitting on exact named fixed chair')
    need(any(a['actor']==who and a['verb']=='wait' and a.get('target')==prop['id'] for a in plan['actions']),'source sitting/seat role not explicitly established')
    v=compile(stage,b);return dict(rule=RULE,binding=copy.deepcopy(b),spec=v)
def validate(stage):
    x=stage.get('supported_posture');need(type(x) is dict and set(x)=={'rule','binding','spec'} and x['rule']==RULE,'missing supported posture physical geometry')
    want=compile(stage,x['binding']);need(want==x['spec'],'supported posture differs from current native world/actor/action geometry');return want
