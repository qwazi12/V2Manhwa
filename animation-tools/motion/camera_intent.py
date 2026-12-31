"""Supplemental action-aware camera requirements; no rendering or camera adoption.

Existing motion_camera independently checks lens, axes, metric frustum and
movement. Here source events and actual native contact windows control which
geometry must also be visible, even when the nominal shot ROI omits it.
Typed selected pins must be verified by the caller (including guard closure
and source/plan approvals). No implied source truth or visual approval.
"""
import hashlib
import numpy as np
from gates import motion_camera as G
from motion import stage as ST
from world import source_state_effects as SSE
from grey3d.motion3_clock import rational,exact_index
VERSION='camera-intent-1'
KINDS={'source':'data','plan':'plan-2','layout':'metric-layout','stage':'stage','motion':'motion','camera':'camera'}
LOCOMOTION={'walk','run','step','stop','fall','land','slip','rise','recover','brace'}
HAND={'reach','grip','hold','take','give','release','drop','put_down','carry','pull','support','open','close'}
REACTION={'look','notice','turn','react','flinch','smile','fear','cry','laugh','speak'}
FOOT={'L':('Lankle','Lheel','Lball','Ltoe'),'R':('Rankle','Rheel','Rball','Rtoe')}
HANDS={'L':('Lwrist','Lhand','Lthumb4','Lindex4','Lmiddle4','Lring4','Llittle4'),'R':('Rwrist','Rhand','Rthumb4','Rindex4','Rmiddle4','Rring4','Rlittle4')}
FACE=('neck','head','head_top')
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def equal(a,b):return G.canon(a)==G.canon(b)
def read(raw,pins):
    need(set(raw)==set(pins)==set(KINDS),'exact selected source/plan/layout/stage/motion/camera roles required')
    docs={};seen=set()
    for role,k in KINDS.items():
        p=pins[role];need(set(p)=={'id','kind','version','fp','sha256'} and p['kind']==k and type(p['id']) is str and p['id'] and p['id'] not in seen and type(p['version']) is int and p['version']>0 and G.exactsha(p['fp']) and G.exactsha(p['sha256']),'wrong/duplicate selected role '+role)
        need(type(raw[role]) is bytes and sha(raw[role])==p['sha256'],'stale '+role+' bytes')
        docs[role]=G.parse(raw[role]);seen.add(p['id'])
    return docs

def target_points(m,i,entity):
    """Existing gate's exact finite transformed object vertices, not its sphere
    or arbitrary image location. No actor ROI approximation for props."""
    return G.Geometry(m,None).get(entity,i,'full')[0]

def part_joints(part):
    if not isinstance(part,str):return ()
    for side in ('L','R'):
        if part in (side+'hand',side+'wrist'):return HANDS[side]
        if part in (side+'foot',side+'toes',side+'ankle'):return FOOT[side]
        if part==side+'forearm':return (side+'elbow',side+'wrist')
        if part==side+'upperarm':return (side+'shoulder',side+'elbow')
    return {'head':FACE,'neck':FACE,'torso':('pelvis','chest','neck'),'pelvis':('pelvis',)}.get(part,())

def contact_span(c,terminal):
    z=c['i'];a=z['acquire'];h=z['hold'];r=z.get('release')
    need((a is None or type(a) is int) and isinstance(h,list) and len(h)==2 and all(type(i) is int for i in h) and 0<=h[0]<=h[1]<=terminal and (a is None or 0<=a<=h[0]) and (r is None or type(r) is int and h[1]<=r<=terminal),'malformed contact interval')
    # Inclusive native hold/release, rendered interval clipped to terminal.
    return h[0] if a is None else a,min(terminal,(h[1] if r is None else r)+1)

def build(raw,pins):
    d=read(raw,pins);src,p,l,s,m,c=(d[k] for k in KINDS)
    clock,shots,ps,W,H=G.initial_parents(c,s,m,p)
    need(type(l) is dict and set(l)=={'format','basis','unit','units','source','plan_sha256','plan_semantic_sha256','layout'} and l['format']=='metric-layout-1' and l['basis']=='rh-yup-m' and l['unit']=='m' and l['units']=={'position':'m','mass':'kg','facing':'deg','lens':'mm','friction':'dimensionless','quaternion':'wxyz'} and isinstance(l['source'],str) and l['source'].strip(),'invalid metric layout')
    need(l['plan_sha256']==sha(raw['plan']) and l['plan_semantic_sha256']==p['plan_sha256'] and equal(ST.from_plan(p,l['layout']),s),'metric layout or stage is not exact rederived source')
    units,events,actions,independent=SSE.event_map(src,p,None)
    per=exact_index(clock.hz/rational(p['timing']['hz'],positive=True),'native ticks per plan frame')
    actors=set(m['skeletons']);objects={o['id'] for o in m['objects']}
    need(clock.terminal_i*max(1,len(actors))<=200000,'camera review budget')
    need(set(c['samples'])==set(shots) and [(q['id'],q['i']) for q in c['shots']]==[(k,v['i']) for k,v in shots.items()],'camera record scope differs from shot roster')
    cams={}
    for sid,S in shots.items():
        rows=G.ticks(c['samples'][sid],*S['i']);cams.update({r['i']:G.read_projection(r,W,H) for r in rows})
    contacts={x['id']:x for x in m.get('contacts',[])}
    need(len(contacts)==len(m.get('contacts',[])),'duplicate contact IDs')
    spans={k:contact_span(v,clock.terminal_i) for k,v in contacts.items()}
    rows=[];holds=[];faults=[]
    if not independent:holds.append('source reading not independently reproduced; intent cannot establish meaning')
    if s.get('unresolved'):holds.append('metric stage contains unresolved inputs')
    if src.get('gaps'):holds.append('source has unresolved coverage gaps')
    for sid,S in shots.items():
        Q=ps[sid];a,b=S['i'];work=[];off={x['who'] for x in Q.get('off_camera',[]) if isinstance(x,dict) and x.get('doing')}
        for eid,A in actions.items():
            T=p['timing']['actions'][A['id']];lo,hi=[v*per for v in T['f']];u,v=max(a,lo),min(b,hi)
            if u>=v:continue
            actor=A['actor'];target=A.get('target');verb=A['verb'];req={};objs=set();reason=[];cs=[]
            if actor not in actors:
                holds.append(f'{sid}/{eid}: no native actor for source event');continue
            if actor in off and actor not in S['subject']:
                holds.append(f'{sid}/{eid}: explicitly offscreen action, no visible coverage established');continue
            if verb in LOCOMOTION:
                req[actor]=set(FOOT['L']+FOOT['R']+('pelvis',));reason.append('locomotion/support: preserve feet and centre')
                for k,C in contacts.items():
                    x,y=spans[k]
                    if x<v and y>u and C['a'].get('actor')==actor and C.get('mode') in ('plant','slide'):
                        cs.append(k)
                if not cs and verb in {'walk','run','land','step','brace'}:holds.append(f'{sid}/{eid}: native support contacts absent')
            elif verb in HAND:
                side={'left':'L','right':'R','L':'L','R':'R','Lhand':'L','Rhand':'R'}.get(A.get('hand'));req[actor]=set(HANDS[side] if side else HANDS['L']+HANDS['R']);reason.append('hand action: preserve hand/target geometry')
                if target in objects:objs.add(target)
                elif target in actors: req[target]=set(('pelvis','chest','head'))
                else:holds.append(f'{sid}/{eid}: hand-action target geometry unknown')
                for k,C in contacts.items():
                    x,y=spans[k];ca,cb=C['a'],C['b']
                    if x>=v or y<=u or ca.get('actor')!=actor or target not in (cb.get('actor'),cb.get('object')):continue
                    if C.get('mode') not in ('grip','support','hold','touch'):continue
                    if side and not ca.get('part','').startswith(side):holds.append(f'{sid}/{eid}/{k}: native contact side differs from source intent');continue
                    cs.append(k)
                    if C['i']['acquire'] is None and not events[eid].get('already'):holds.append(f'{sid}/{eid}/{k}: initial hold cannot prove a new acquisition')
                    r=part_joints(ca.get('part'));req[actor].update(r)
                    if cb.get('actor') in actors:
                        r=part_joints(cb.get('part'))
                        if not r:holds.append(f'{sid}/{eid}/{k}: unknown target contact part')
                        req.setdefault(cb['actor'],set()).update(r)
                if verb in {'grip','hold','take','give','release','carry','pull','support'} and not cs:holds.append(f'{sid}/{eid}: no matching declared native contact within action interval')
            elif verb in REACTION:
                req[actor]=set(FACE);reason.append('reaction/attention: preserve face/eyeline context')
                # Attention target may be offscreen or later reverse-angle.
                # Do not force an invented two-shot or target to appear early.
                if target is not None:holds.append(f'{sid}/{eid}: target/eyeline continuity needs source-aware editorial review')
            else:
                req[actor]=set(('pelvis','chest','head'));reason.append('source action has no specific camera policy')
                holds.append(f'{sid}/{eid}: unsupported or quiet action requires deliberate composition review')
            # Every visible event claims coverage independently of nominal
            # shot.actions (which records onset, not all overlapping action).
            critical={k:sorted(vv) for k,vv in req.items()};bad=[];missing=[];minmargin=None
            for i in range(u,v):
                geom=[]
                for who,names in critical.items():
                    J=m['samples'][i]['actors'].get(who,{}).get('joints',{})
                    for name in names:
                        if name not in J:missing.append((i,who,name));continue
                        geom.append(G.arr(J[name],(3,),who+'/'+name))
                for obj in sorted(objs):
                    try:geom.extend(target_points(m,i,obj))
                    except (G.Bad,KeyError,ValueError):missing.append((i,obj,'surface vertices'))
                if geom:
                    px,z=G.projected(cams[i],np.asarray(geom))
                    margin=float(np.min(np.column_stack((px[:,0],W-px[:,0],px[:,1],H-px[:,1]))));minmargin=margin if minmargin is None else min(minmargin,margin)
                    if float(z.min())<=G.NEAR or margin<0:bad.append(i)
            if missing:holds.append(f'{sid}/{eid}: {len(missing)} required native landmarks missing')
            if bad:faults.append(dict(shot=sid,event=eid,reason='critical native action points/vertices clipped or behind near plane',ticks=bad))
            alternatives=['full','wide'] if verb in LOCOMOTION else ['medium','full','wide'] if verb in HAND else ['close-up','medium'] if verb in REACTION else [Q['size']]
            work.append(dict(event=eid,action=A['id'],beat=A['beat'],unit=A['unit'],source=A['prov'],verb=verb,native_interval=[u,v],required_actor_joints=critical,required_objects=sorted(objs),native_contact_ids=cs,reason=reason,measured_min_canvas_margin_px=minmargin,clipped_ticks=bad,missing_landmarks=missing,framing_alternatives=alternatives))
        rows.append(dict(shot=sid,native_interval=[a,b],source_units=Q['units'],authored=dict(focus=Q['focus'],purpose=Q['purpose'],compose=Q['compose'],size=Q['size'],lens_mm=Q['lens'],angle=Q['angle'],move=Q['move'],axis=Q['axis'],eyelines=Q['eyelines']),actions=work,motivation='retain authored cut; alternatives require independent source-aware lens/framing/axis/depth review, no automatic recut'))
    holds.append('native point/vertex coverage is not alpha/art visibility; registered capsule/occlusion, contact and source eyeline gate still required')
    return dict(format=VERSION,parents=pins,scope=[0,clock.terminal_i],size=[W,H],rows=rows,holds=holds,failures=faults,verdict='FAIL' if faults else 'NEEDS REVIEW',diagnostic_only=True,release=False)

def verify(raw,pins,candidate):
    need(equal(build(raw,pins),candidate),'camera intent receipt differs from independent exact replay')
    return candidate['verdict']
