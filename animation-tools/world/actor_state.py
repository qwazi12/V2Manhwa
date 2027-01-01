"""Persistent actor/prop state department for motion-3, not a motion solver.

The frozen `actor-state-plan-1` contains independent cast/lifecycle, state spans,
world events and their required actor responses, prop ownership/attachment spans,
and a complete inventory of other world objects. This module expands explicitly
planned state spans to EVERY native sample (including the terminal). It never
invents motives, actions, sources, cast members or event reactions.

Plan schema (all i:[a,b] inclusive; partition spans cover 0..terminal):
 cast:[{id,role:'foreground'|'background', lifecycle:[{i,present,reason,event?}],
        states:[{i,id,state,condition,conscious,intent,attention,posture,action,
                 source,still_reason?,breathing?,responds_to:[],transition_event?}]}]
 events:[{id,kind,i,subjects:[actor IDs],source,reason,
          responses:[{actor,window:[a,b],action,behavior,reason?}],
          scope?:{kind:"global"|"radius",point_m?,radius_m?},
          prop?,from_owner?,to_owner?}]
 props:[{id,max_speed_mps,states:[{i,owner:null|actor ID,mode:'attached'|'free'|'rest',
         attachment:null|{actor,joint,offset_world_m},transition_event?,source}]}]
 world_object_ids:[IDs], cuts:[native start indexes, beginning with 0]
 attention:{kind:'actor',actor}|{kind:'point',point_m}|{kind:'none',reason}
 Text evidence must contain a visible letter or number. Exact authored strings
 remain bound by digest. This checks evidence presence, not the truth of prose.
 Absence requires a reason in both the plan and motion. Each lifecycle event
 can witness one change per named actor. Optional moved_by:{event,reason}
 must cite an external cause for this actor overlapping the state.
 states for absent actors MUST be absent; life and state spans can't bridge gaps.
 motion-3 objects: static one transform or moving transform per native sample;
 all props and world objects persist for their entire scene (creation/disposal unsupported here).
 Optional `actor-visibility-1` witness has source, motion_sha256 and per-actor
 native tracks {i,state:visible|partial|occluded|out|unknown|not_present}; it is
 recorded separately and NEVER exempts state checks. Camera/visibility validity
 remains another department's responsibility.

`compile_state(motion,plan,visibility=None)` produces a bound native artifact.
`check(motion,plan,artifact,visibility=None)` validates independently planned
 obligations against motion and output; missing/unsupported proof is REVIEW.
All PASS are limited diagnostic checks, not source/medical/anatomy or film approval.
"""
import argparse
import copy
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from typing import Mapping

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from grey3d.motion3_clock import MotionClock, ClockError, integer

VERSION='actor-state-1.6'
INPUT='actor-state-plan-1'; OUTPUT='actor-state-tracks-1'; VIS='actor-visibility-1'
# Existing WLD engineering thresholds, not universally calibrated anatomy.
CALM=.06; CALM_SECONDS=3.; BREATH=.004;
# Native world geometry below this total displacement is effectively static.
# Per-span test catches frozen tails even when an earlier gesture moved chest.
FROZEN_SECONDS=.75; FROZEN_RADIUS_M=.00025; ATTENTION_ANGLE=45.; ATTENTION_SHARE=.6
MAX_ROOT_SPEED=16.; MAX_RELATIVE_JOINT_SPEED=17.; COPY_SECONDS=.25; COPY_TOL=1e-8
# Native joint positions are serialized at micrometre resolution. This bound
# applies only to inverse rigid-frame reconstruction plus exact local pose
# quaternions, not similarity of arbitrary animated poses.
COPY_FRAME_TOL_M=8e-6
RESPONSE_MOVE=.02; RESPONSE_SPEED=.20; RESPONSE_TURN=20.; ATTACH_TOL=.01
CONDITIONS={'healthy','injured','exhausted','unconscious','dead'}
POSTURES={'standing','kneeling','crouching','lying','moving','carried','thrown','floating','seated'}
ACTIONS={'grounded_jump','elevated_step','sit_down','idle','watch','rest','walk','run','brace','reach','grip','pull','release','lift','put_down','fall','recover','look','flinch','carry','carried','stop','turn','gesture','speak','react','sleep'}
MOVEMENT_CAUSES={'force','carry','impact','blast','wind','fall'}
LIFE_EVENTS={'enter','leave'}; CONDITION_EVENTS={'injury','death','recover','unconscious','exhaustion','wake'}
PROP_EVENTS={'transfer','release','acquire','drop','attach','detach'}
OTHER_EVENTS={'impact','wind','sound','threat','turn','fall','jump','arrival','gesture','blast','dialogue','observation','force','signal','environment','carry'}
EVENT_KINDS=LIFE_EVENTS|CONDITION_EVENTS|PROP_EVENTS|OTHER_EVENTS
VIS_STATES={'visible','partial','occluded','out','unknown','not_present'}
COPY_JOINTS=('pelvis','spine2','chest','neck','head','Lshoulder','Rshoulder','Lelbow','Relbow','Lwrist','Rwrist','Lhip','Rhip','Lknee','Rknee','Lankle','Rankle')

class StateError(ValueError): pass
class ReviewRequired(StateError): pass

def need(ok,msg):
    if not ok: raise StateError(msg)
def obj(x,label): need(isinstance(x,Mapping),f'{label} must be object'); return x
def arr(x,label): need(isinstance(x,list),f'{label} must be list'); return x
# As in motion3_air, keep the authored text (and its digest) verbatim.
# Hangul fillers are classified as letters. They cannot witness visible text.
_BLANK_GLYPHS='\u115f\u1160\u3164\uffa0\u2800'
def visible_text(x):
    return isinstance(x,str) and any(c.isalnum() and c not in _BLANK_GLYPHS for c in x)
def txt(x,label):
    need(visible_text(x),f'{label} needs a visible letter or number')
    return x
def boolean(x,label): need(type(x) is bool,f'{label} must be bool'); return x
def number(x,label): need(type(x) in (int,float) and math.isfinite(x),f'{label} not finite number'); return float(x)
def vec(x,label): need(isinstance(x,(list,tuple)) and len(x)==3,f'{label} must be xyz'); return tuple(number(v,label) for v in x)
def digest(x):
    try:return sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    except (TypeError,ValueError) as e: raise StateError(f'noncanonical input: {e}') from e
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,c):return tuple(x*c for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return math.sqrt(dot(a,a))
def angle(a,b):
    if min(norm(a),norm(b))<1e-9:return None
    return math.degrees(math.atan2(norm(cross(a,b)),dot(a,b)))
def finding(rule,verdict,entity,observed,i=None):return dict(rule=rule,verdict=verdict,entity=entity,observed=observed,i=i,diagnostic_only=True)
def verdict(F):return 'FAIL' if any(x['verdict']=='FAIL' for x in F) else 'NEEDS REVIEW' if any(x['verdict']=='NEEDS REVIEW' for x in F) else 'PASS'

def span(clock,r,label):
    need(isinstance(r,list) and len(r)==2,label+' needs inclusive [a,b]')
    a,b=(clock.sample_i(k) for k in r);need(a<=b,label+' reversed');return a,b

def ids(rows,label):
    out={}
    for r in arr(rows,label):
        r=obj(r,label);k=txt(r.get('id'),label+' id');need(k not in out,f'duplicate {label} id {k}');out[k]=r
    return out

def id_list(rows,label,allowed):
    out=[txt(k,label+' id') for k in arr(rows,label)];need(len(out)==len(set(out)),label+' duplicate id');need(set(out)<=set(allowed),label+' unregistered id');return out

def partition(clock,rows,label,*,covered=None):
    """No overlap/gap/order repair; expected membership independently supplied."""
    covered=[True]*clock.samples_n if covered is None else covered
    out=[None]*clock.samples_n; last=-1
    for r in arr(rows,label):
        r=obj(r,label);a,b=span(clock,r.get('i'),label);need(a>last,label+' unordered/overlapping intervals');last=b
        need(all(covered[k] for k in range(a,b+1)),label+' spans absent actor')
        for k in range(a,b+1):out[k]=r
    need(all((r is not None)==want for r,want in zip(out,covered)),label+' does not cover required ticks exactly')
    return out

def actor_joint(motion,k,w,j):
    a=(motion['samples'][k]['actors']).get(w);need(a is not None,f'{w} absent at tick {k}')
    return vec(obj(a.get('joints'),w+' joints').get(j),f'{w}/{j} at {k}')
def actor_location(motion,k,w):
    a=motion['samples'][k]['actors'][w];p=vec(obj(a.get('root'),w+' root').get('p'),w+' root location')
    j=actor_joint(motion,k,w,'pelvis');need(norm(sub(p,j))<=.001,f'{w} root/pelvis mismatch at {k}');return p

def qmul(a,b):
    w,x,y,z=a;u,v,r,s=b;return (w*u-x*v-y*r-z*s,w*v+x*u+y*s-z*r,w*r-x*s+y*u+z*v,w*s+x*r-y*v+z*u)
def quat(q):
    if not isinstance(q,(list,tuple)) or len(q)!=4:return None
    try: q=tuple(number(x,'rotation') for x in q)
    except StateError:return None
    return q if abs(dot(q,q)-1)<=1e-6 else None

def head_dir(motion,k,w):
    a=motion['samples'][k]['actors'][w];q=quat((a.get('root') or {}).get('q'))
    if q is None:return None
    local=a.get('local') or {}
    for j in ('spine1','spine2','chest','neck','head'):
        r=quat(local.get(j));
        if r is None:return None
        q=qmul(q,r)
    _,x,y,z=q;v=(x,y,z);p=(0.,0.,1.);return add(p,add(mul(cross(v,p),2*q[0]),mul(cross(v,cross(v,p)),2)))

def attention(q,cast,w):
    t=obj(q.get('attention'),w+' attention');kind=t.get('kind')
    if kind=='actor':need(t.get('actor') in cast and t['actor']!=w,w+' invalid attention target')
    elif kind=='point':vec(t.get('point_m'),w+' attention point')
    elif kind=='none':txt(t.get('reason'),w+' no-attention reason')
    else:raise StateError(w+' unknown attention type')
    if q['conscious'] and kind=='none':raise ReviewRequired(w+' conscious attention not spatially witnessed')

def transition(events,event_id,k,subject,allowed,label):
    need(isinstance(event_id,str) and event_id in events,label+' missing registered transition event')
    e=events[event_id];need(e['kind'] in allowed and subject in e['subjects'] and e['i'][0]<=k<=e['i'][1],label+' event kind/subject/tick contradiction');return e

def visibility_rows(clock,motion,cast,life,visibility):
    if visibility is None:return {w:['unknown' if p else 'not_present' for p in life[w]] for w in cast}
    v=obj(visibility,'visibility witness');need(v.get('format')==VIS and v.get('motion_sha256')==digest(motion),'visibility witness stale/wrong format');txt(v.get('source'),'visibility witness source')
    records=obj(v.get('actors'),'visibility actors');need(set(records)==set(cast),'visibility cast mismatch')
    out={}
    for w in cast:
        clock.require_ticks(records[w]);out[w]=[]
        for k,row in enumerate(records[w]):
            x=row.get('state');need(x in VIS_STATES,w+' invalid visibility state');need((x=='not_present')==(not life[w][k]),w+' visibility cannot redefine existence');out[w].append(x)
    return out



def object_transforms(clock,o,pid):
    static=boolean(o.get('static'),pid+' static');rows=arr(o.get('transforms'),pid+' transforms')
    need(len(rows)==(1 if static else clock.samples_n),pid+' missing transform tick')
    if not static and any('i' in obj(r,'object transform') for r in rows):clock.require_ticks(rows)
    out=[]
    for k in range(clock.samples_n):
        r=obj(rows[0 if static else k],'object transform');p=vec(r.get('p'),pid+' location');q=quat(r.get('q'))
        need(q is not None,pid+' missing/invalid unit rotation')
        out.append(dict(i=k,location_m=list(p),rotation_wxyz=list(q)))
    return out

def model(motion,plan,visibility=None):
    clock=MotionClock.from_motion(motion);need(motion.get('basis')=='rh-yup-m','motion basis must be rh-yup-m')
    need(isinstance(plan,Mapping) and plan.get('format')==INPUT,'wrong actor-state plan format')
    cast=ids(plan.get('cast'),'cast');need(bool(cast),'frozen cast missing/empty');events=ids(plan.get('events'),'events');props=ids(plan.get('props'),'props')
    for e in events.values():
        need(e.get('kind') in EVENT_KINDS,'unsupported event kind '+str(e.get('kind')));span(clock,e.get('i'),e['id']);id_list(e.get('subjects'),e['id']+' subjects',cast);txt(e.get('source'),e['id']+' event source');txt(e.get('reason'),e['id']+' event reason')
        if e['kind'] in LIFE_EVENTS|CONDITION_EVENTS:
            need(e['subjects'],e['id']+' transition needs an affected actor')
        seen=set()
        for r in arr(e.get('responses'),e['id']+' responses'):
            r=obj(r,'response');w=r.get('actor');need(w in cast and w not in seen,e['id']+' unknown/duplicate response actor');seen.add(w)
            a,b=span(clock,r.get('window'),'response window');need(a>=e['i'][0],e['id']+' response precedes cause')
            txt(r.get('action'),'response action');txt(r.get('behavior'),'response behavior')
            if r['behavior']=='ignore' or 'reason' in r:txt(r.get('reason'),'response reason')
        scope=e.get('scope')
        if scope is not None:
            scope=obj(scope,e['id']+' scope');need(scope.get('kind') in ('global','radius'),e['id']+' unsupported event scope')
            if scope['kind']=='radius':
                vec(scope.get('point_m'),e['id']+' scope origin');need(number(scope.get('radius_m'),e['id']+' scope radius')>0,e['id']+' scope radius <=0')
        if e['kind'] in PROP_EVENTS:
            need(e.get('prop') in props,e['id']+' unknown prop');need('from_owner' in e and 'to_owner' in e,e['id']+' missing ownership endpoints')
            for k in ('from_owner','to_owner'):
                need(e[k] is None or e[k] in cast,e['id']+' unknown owner')
                need(e[k] is None or e[k] in e['subjects'],e['id']+' owner omitted from event subjects')
    cuts=[clock.sample_i(k) for k in arr(plan.get('cuts'),'cuts')];need(cuts and cuts[0]==0 and cuts==sorted(set(cuts)) and all(k<clock.terminal_i for k in cuts),'invalid cut start indexes')
    life={}; lifecycle_rows={}; states={}; loc={}; F=[]
    for w,c in cast.items():
        need(c.get('role') in ('foreground','background'),w+' unknown actor role')
        rows=partition(clock,c.get('lifecycle'),w+' lifecycle');lifecycle_rows[w]=rows;life[w]=[boolean(r.get('present'),w+' presence') for r in rows]
        used=set()
        for r in c['lifecycle']:
            k=r['i'][0]
            txt(r.get('reason'),w+' lifecycle reason')
            if k and life[w][k]!=life[w][k-1]:
                transition(events,r.get('event'),k,w,{'enter'} if life[w][k] else {'leave'},w+' lifecycle')
                need(r['event'] not in used,w+' lifecycle event reused')
                used.add(r['event'])
            else:
                need(r.get('event') is None,w+' lifecycle event without a presence change')
        q=partition(clock,c.get('states'),w+' state',covered=life[w]); states[w]=q
        seen_state=set()
        for k,r in enumerate(q):
            if r is None:continue
            if k and q[k-1] is r:continue
            sid=txt(r.get('id'),w+' state id');need(sid not in seen_state,w+' repeated state id');seen_state.add(sid)
            for key in ('state','intent','source','action','posture','condition'):txt(r.get(key),w+' '+key)
            if 'still_reason' in r:txt(r['still_reason'],w+' still reason')
            if 'moved_by' in r:
                cause=obj(r['moved_by'],w+' movement cause')
                txt(cause.get('reason'),w+' movement reason')
                e=events.get(txt(cause.get('event'),w+' movement event'))
                need(e is not None and w in e['subjects'] and e['kind'] in MOVEMENT_CAUSES
                     and e['i'][0]<=r['i'][1] and k<=e['i'][1],w+' movement event inconsistent with state')
            if r['condition'] not in CONDITIONS or r['posture'] not in POSTURES or r['action'] not in ACTIONS:F.append(finding('ACT-05','NEEDS REVIEW',w,'unsupported condition/posture/action',r['i']))
            cns=boolean(r.get('conscious'),w+' conscious');need(not cns if r['condition'] in ('dead','unconscious') else cns,w+' condition/conscious contradiction')
            try:attention(r,cast,w)
            except ReviewRequired as exc:F.append(finding('ACT-05','NEEDS REVIEW',w,str(exc),r['i']))
            related=id_list(r.get('responds_to'),w+' event links',events)
            for eid in related:
                e=events[eid];req=[x for x in e['responses'] if x['actor']==w]
                need(bool(req),w+' links unassigned response '+eid);need(any(x['window'][0]<=r['i'][0]<=x['window'][1] for x in req),w+' response state starts outside event window')
            if k and q[k-1] is not None and q[k-1]['condition']!=r['condition']:
                old=q[k-1]['condition'];new=r['condition'];need(old!='dead',w+' cannot recover from death in this model')
                kind={'injured':'injury','dead':'death','unconscious':'unconscious','exhausted':'exhaustion','healthy':'wake' if old=='unconscious' else 'recover'}.get(new)
                if kind is None:F.append(finding('ACT-05','NEEDS REVIEW',w,'unsupported condition transition',r['i']))
                else:transition(events,r.get('transition_event'),k,w,{kind},w+' condition')
            else:
                need(r.get('transition_event') is None,w+' condition event without a condition change')
    actual_presence=obj(motion.get('presence'),'motion presence');need(set(actual_presence)==set(cast),'motion presence cast differs from independent frozen cast')
    for w in cast:
        p=partition(clock,actual_presence[w],w+' motion presence');need(all(r.get('state')==('present' if expected else 'absent') for r,expected in zip(p,life[w])),w+' motion presence contradicts frozen lifecycle')
        for r in actual_presence[w]:
            if r['state']=='absent' or 'reason' in r:txt(r.get('reason'),w+' motion presence reason')
    for k,row in enumerate(motion['samples']):
        actual=obj(row.get('actors'),'motion actors');want={w for w in cast if life[w][k]};need(set(actual)==want,f'tick {k}: motion cast != independent expected cast')
    for w in cast:loc[w]=[actor_location(motion,k,w) if life[w][k] else None for k in range(clock.samples_n)]
    vis=visibility_rows(clock,motion,cast,life,visibility)
    objects=ids(motion.get('objects'),'motion objects');world=id_list(plan.get('world_object_ids'),'world object inventory',objects);need(not set(world)&set(props),'prop also listed as world object');need(set(world)|set(props)==set(objects),'motion object inventory differs from frozen world/prop inventory')
    prop_states={};prop_locs={};prop_rotations={};world_tracks={pid:object_transforms(clock,objects[pid],pid) for pid in world}
    for pid,p in props.items():
        q=partition(clock,p.get('states'),pid+' prop state');prop_states[pid]=q
        vmax=number(p.get('max_speed_mps'),pid+' speed bound');need(vmax>0,pid+' speed bound <=0')
        o=objects[pid]; transforms=object_transforms(clock,o,pid); pos=[tuple(r['location_m']) for r in transforms];prop_locs[pid]=pos;prop_rotations[pid]=[r['rotation_wxyz'] for r in transforms]
        rest_anchor=None;rest_reported=set()
        for k,r in enumerate(q):
            txt(r.get('source'),pid+' prop source');mode=r.get('mode');need(mode in ('attached','free','rest'),pid+' prop mode');need('owner' in r and 'attachment' in r,pid+' missing owner/attachment');owner=r['owner'];need(owner is None or owner in cast,pid+' unknown prop owner')
            if owner is not None:need(life[owner][k],pid+' owner absent at '+str(k))
            if mode=='attached':
                a=obj(r['attachment'],pid+' attachment');need(owner is not None and a.get('actor')==owner,pid+' attachment and ownership disagree');j=txt(a.get('joint'),pid+' attachment joint');offset=vec(a.get('offset_world_m'),pid+' world offset')
                actual=add(actor_joint(motion,k,owner,j),offset)
                if norm(sub(pos[k],actual))>ATTACH_TOL:F.append(finding('ACT-PROP','FAIL',pid,'prop origin misses declared actor joint offset (proxy)',[k,k]))
            else:need(r['attachment'] is None and owner is None,pid+' detached physical prop mode cannot claim an attached owner')
            if not k or q[k-1] is not r:
                old=q[k-1] if k else r
                change=(old['owner'],old['mode'],old['attachment'])!=(owner,mode,r['attachment'])
                if change:
                    eid=r.get('transition_event');need(isinstance(eid,str) and eid in events,pid+' prop transition missing event');e=events[eid]
                    need(e['kind'] in PROP_EVENTS and e.get('prop')==pid and e['i'][0]<=k<=e['i'][1] and e['from_owner']==old['owner'] and e['to_owner']==owner,pid+' prop transition contradicts event')
                else:need(r.get('transition_event') is None,pid+' prop event without an ownership or attachment change')
            if mode=='rest':
                if rest_anchor is None:rest_anchor=k;rest_reported=set()
                # Compare the whole consecutive physical rest interval, not
                # adjacent ticks or provenance/shot changes. No support
                # motion is inferred by this generic state kernel.
                if 'position' not in rest_reported and norm(sub(pos[k],pos[rest_anchor]))>.001:
                    F.append(finding('ACT-PROP','NEEDS REVIEW',pid,'cumulative resting prop displacement needs independent support-motion evidence',[rest_anchor,k]));rest_reported.add('position')
                qa,qb=prop_rotations[pid][rest_anchor],prop_rotations[pid][k]
                if 'rotation' not in rest_reported and min(norm(sub(qa,qb)),norm(add(qa,qb)))>2e-6:
                    F.append(finding('ACT-PROP','NEEDS REVIEW',pid,'cumulative resting prop rotation needs independent support-motion evidence',[rest_anchor,k]));rest_reported.add('rotation')
            else:rest_anchor=None
            if k and q[k-1] is r and mode=='rest' and norm(sub(pos[k],pos[k-1]))>.001:F.append(finding('ACT-PROP','NEEDS REVIEW',pid,'moving resting prop needs support-motion evidence',[k-1,k]))
            if k and norm(sub(pos[k],pos[k-1]))*float(clock.hz)>vmax:F.append(finding('ACT-PROP','FAIL',pid,'prop position jump beyond declared speed bound',[k-1,k]))
    return dict(clock=clock,cast=cast,events=events,life=life,lifecycle_rows=lifecycle_rows,states=states,loc=loc,vis=vis,props=props,prop_states=prop_states,prop_locs=prop_locs,prop_rotations=prop_rotations,world_tracks=world_tracks,findings=F)


def emit(motion,plan,visibility,M):
    clock=M['clock'];tracks=[];prop_tracks=[]
    for w,c in M['cast'].items():
        rows=[]
        for k,q in enumerate(M['states'][w]):
            base=dict(i=k,present=M['life'][w][k],visibility=M['vis'][w][k]);
            if q is not None:
                base.update(state=copy.deepcopy({key:val for key,val in q.items() if key!='i'}),location_m=list(M['loc'][w][k]))
            else:base.update(state=None,location_m=None)
            rows.append(base)
        tracks.append(dict(id=w,role=c['role'],samples=rows))
    for pid in M['props']:
        rows=[dict(i=k,state=copy.deepcopy({key:val for key,val in q.items() if key!='i'}),location_m=list(M['prop_locs'][pid][k]),rotation_wxyz=M['prop_rotations'][pid][k]) for k,q in enumerate(M['prop_states'][pid])]
        prop_tracks.append(dict(id=pid,samples=rows))
    return dict(format=OUTPUT,version=VERSION,hz=[clock.hz.numerator,clock.hz.denominator],samples_n=clock.samples_n,basis='rh-yup-m',diagnostic_only=True,inputs=dict(motion_sha256=digest(motion),plan_sha256=digest(plan),visibility_sha256=digest(visibility) if visibility is not None else None),tracks=tracks,props=prop_tracks,world_objects=[dict(id=pid,samples=rows) for pid,rows in M['world_tracks'].items()])


def compile_state(motion,plan,visibility=None):
    return emit(motion,plan,visibility,model(motion,plan,visibility))


def runs(mask):
    start=None
    for i,x in enumerate(list(mask)+[False]):
        if x and start is None:start=i
        if not x and start is not None:yield start,i-1;start=None


def speed_evidence(motion,M):
    clock=M['clock']; hz=float(clock.hz); F=[]; speeds={}; joint_data={}
    for w in M['cast']:
        p=M['loc'][w]; present=M['life'][w]; speed=[None]*clock.samples_n; jrows=[]
        for k in range(clock.samples_n):
            if not present[k]:jrows.append(None);continue
            a=motion['samples'][k]['actors'][w];joints=obj(a.get('joints'),w+' joints')
            jrows.append({j:sub(vec(v,w+'/'+j),p[k]) for j,v in joints.items()})
            if k==0 or not present[k-1]:continue
            root_speed=norm(sub(p[k],p[k-1]))*hz
            if root_speed>MAX_ROOT_SPEED:F.append(finding('ACT-04','FAIL',w,f'root crosses world at {root_speed:.3g} m/s; no cut exemption',[k-1,k]))
            last=jrows[k-1]; now=jrows[k]; common=set(last)&set(now)
            if set(last)!=set(now):F.append(finding('ACT-04','FAIL',w,'joint inventory changes between present ticks',[k-1,k]))
            rel=max([norm(sub(now[j],last[j]))*hz for j in common] or [0.])
            if rel>MAX_RELATIVE_JOINT_SPEED:F.append(finding('ACT-04','FAIL',w,f'body-relative joint jumps at {rel:.3g} m/s',[k-1,k]))
            speed[k]=max([root_speed]+[norm(sub(add(now[j],p[k]),add(last[j],p[k-1])))*hz for j in common])
        speeds[w]=speed;joint_data[w]=jrows
    return F,speeds,joint_data


def frozen_pose_intervals(q,p,J,clock):
    # Anchor each consecutive physically near-identical pose; a train of
    # microscopic jitter cannot stand in for calibrated breath/weight motion.
    # Compare WORLD joint positions and body root, without visibility or cuts.
    for lo,hi in runs([bool(r and r['conscious'] and J[k] is not None) for k,r in enumerate(q)]):
        anchor=lo
        for k in range(lo+1,hi+2):
            still=False
            if k<=hi and set(J[k])==set(J[anchor]):
                still=norm(sub(p[k],p[anchor]))<=FROZEN_RADIUS_M and all(
                    norm(sub(add(J[k][j],p[k]),add(J[anchor][j],p[anchor])))<=FROZEN_RADIUS_M for j in J[k])
            if not still:
                last=k-1
                if (last-anchor)/clock.hz>=FROZEN_SECONDS:yield anchor,last
                anchor=k

def calm_check(motion,M,speeds,joint_data):
    clock=M['clock'];F=[]
    for w in M['cast']:
        q=M['states'][w];speed=speeds[w];J=joint_data[w]
        for a,b in frozen_pose_intervals(q,M['loc'][w],J,clock):
            F.append(finding('ACT-02','FAIL',w,'conscious actor has consecutive near-static world pose without measured native respiration/weight proxy; off-camera/intentional stillness is not an exemption',[a,b]))
        for a,b in runs([bool(r and r['conscious'] and r['action'] in ('idle','watch','rest')) for r in q]):
            # A deliberate short hold may not be long enough to measure breathing,
            # but it still requires explicit purpose and a breathing state.
            if any(not visible_text(q[k].get('still_reason')) or q[k].get('breathing') is not True for k in range(a,b+1)):
                F.append(finding('ACT-02','FAIL',w,'conscious calm state lacks explicit still reason or breathing expectation',[a,b]))
            elif (b-a)/clock.hz<CALM_SECONDS:
                points=[J[k].get('chest') for k in range(a,b+1)]
                if any(x is None for x in points) or norm(tuple(max(v[j] for v in points)-min(v[j] for v in points) for j in range(3)))<BREATH:
                    F.append(finding('ACT-02','NEEDS REVIEW',w,'brief calm span lacks measurable chest-motion proxy',[a,b]))
        still=[bool(k and q[k] and q[k-1] and q[k]['conscious'] and q[k-1]['conscious'] and speed[k] is not None and speed[k]<CALM) for k in range(clock.samples_n)]
        for a,b in runs(still):
            a-=1
            if (b-a)/clock.hz<CALM_SECONDS:continue
            if any(not visible_text(q[k].get('still_reason')) or q[k].get('breathing') is not True for k in range(a,b+1)):
                F.append(finding('ACT-02','FAIL',w,'frozen conscious actor across native ticks lacks still reason/breathing expectation',[a,b]));continue
            breath=[J[k].get('chest') for k in range(a,b+1)]
            if any(x is None for x in breath):F.append(finding('ACT-02','NEEDS REVIEW',w,'no measured chest track to evaluate breathing proxy',[a,b]));continue
            amplitude=norm(tuple(max(v[j] for v in breath)-min(v[j] for v in breath) for j in range(3)))
            if amplitude<BREATH:F.append(finding('ACT-02','FAIL',w,'conscious stillness lacks chest motion proxy',[a,b]));continue
            excursion_axis=max(range(3),key=lambda j:max(v[j] for v in breath)-min(v[j] for v in breath));vel=[breath[k+1][excursion_axis]-breath[k][excursion_axis] for k in range(len(breath)-1)]
            if not (any(x>1e-8 for x in vel) and any(x< -1e-8 for x in vel)):
                F.append(finding('ACT-02','NEEDS REVIEW',w,'monotonic chest drift does not establish breathing proxy',[a,b]));continue
            known=[];missing=False
            for k in range(a,b+1):
                t=q[k]['attention'];d=head_dir(motion,k,w)
                if d is None or t['kind']=='none':missing=True;continue
                if t['kind']=='actor':
                    v=t['actor'];target=actor_joint(motion,k,v,'head') if M['life'][v][k] else None
                else:target=vec(t['point_m'],'attention point')
                if target is None:missing=True;continue
                off=angle(d,sub(target,actor_joint(motion,k,w,'head')))
                if off is None:missing=True;continue
                known.append(off<=ATTENTION_ANGLE)
            if missing or not known:F.append(finding('ACT-02','NEEDS REVIEW',w,'attention has missing spatial witness in calm interval',[a,b]))
            elif sum(known)/len(known)<ATTENTION_SHARE:F.append(finding('ACT-02','FAIL',w,'head direction does not support declared attention',[a,b]))
            else:F.append(finding('ACT-02','PASS',w,'reason, chest-motion proxy and attention geometry observed (not actual breath certification)',[a,b]))
        # Actor action label does not establish motion: obvious stationary run/walk fails.
        for a,b in runs([bool(r and r['action'] in ('walk','run')) for r in q]):
            if (b-a)/clock.hz>=1 and all(x is None or x<CALM for x in speed[a:b+1]):F.append(finding('ACT-05','FAIL',w,'planned walking/running actor is stationary',[a,b]))
        for a,b in runs([bool(r and not r['conscious']) for r in q]):
            first_move=None
            for k in range(max(1,a),b+1):
                if speed[k] is None or speed[k]<=.12:continue
                cause=q[k].get('moved_by')
                if not isinstance(cause,Mapping) or cause.get('event') not in M['events']:
                    F.append(finding('ACT-05','FAIL',w,'unconscious/dead body moves without registered external cause',[k-1,k]));break
                e=M['events'][cause['event']]
                if not e['i'][0]<=k<=e['i'][1]:
                    F.append(finding('ACT-05','FAIL',w,'unconscious movement cause inconsistent with event',[k-1,k]));break
                # A valid first tick cannot cover a later missing or expired cause.
                if first_move is None:first_move=k
            else:
                if first_move is not None:
                    F.append(finding('ACT-05','NEEDS REVIEW',w,'inert-body external force/load is not independently verified here',[first_move-1,b]))
        # Consciousness and life conditions are planned semantics; motion cannot establish death.
        for k,r in enumerate(q):
            if r is None or (k and q[k-1] is r):continue
            if r['condition'] in ('dead','injured','unconscious','exhausted'):
                F.append(finding('ACT-05','NEEDS REVIEW',w,'condition has source record but is not independently diagnosed by joints',r['i']))
            if r['action'] in ('gesture','speak','react','sleep'):
                F.append(finding('ACT-05','NEEDS REVIEW',w,'action semantics not independently demonstrated by this module',r['i']))
    return F


def response_check(motion,M,speeds):
    F=[];clock=M['clock'];E=M['events'];states=M['states'];life=M['life'];loc=M['loc']
    for eid,e in E.items():
        obligations={r['actor']:r for r in e['responses']}
        def report(v,w,text,i):
            # Exact source event and declared response row, not inferred
            # later from human-facing observed text. Native i remains inclusive.
            return dict(finding('ACT-03',v,w,text,i),reaction_scope=dict(event_id=eid,event_i=copy.deepcopy(e['i']),actor=w,response=copy.deepcopy(obligations.get(w))))
        # Subjects of non-lifecycle/non-prop events are explicitly frozen affected
        # actors. A missing response cannot be excused by staying off-camera.
        if e['kind'] in OTHER_EVENTS:
            affected=set(e['subjects']);scope=e.get('scope')
            if scope:
                for w in M['cast']:
                    if scope['kind']=='global' or any(life[w][k] and norm(sub(loc[w][k],vec(scope['point_m'],'scope point')))<=scope['radius_m'] for k in range(e['i'][0],e['i'][1]+1)):affected.add(w)
            for w in sorted(affected):
                if any(life[w][k] and states[w][k]['conscious'] for k in range(e['i'][0],e['i'][1]+1)) and w not in obligations:
                    F.append(report('FAIL',w,f'{eid} omitted required affected-actor response',e['i']))
        for w,r in obligations.items():
            a,b=r['window'];valid=[k for k in range(a,b+1) if life[w][k] and eid in states[w][k]['responds_to'] and states[w][k]['action']==r['action']]
            if not valid:F.append(report('FAIL',w,f'{eid} lacks named action/event link in required timing window',[a,b]));continue
            # The plan's link is a claim. Measure a separately recorded motion trajectory.
            first,last=valid[0],valid[-1];baseline=max(0,min(e['i'][0]-1,first-1));p0=loc[w][baseline]
            if p0 is None:F.append(report('NEEDS REVIEW',w,f'{eid} response lacks pre-event motion witness',[first,last]));continue
            behavior=r['behavior'];ok=None
            if behavior=='move':
                travel=max(norm(sub(loc[w][k],p0)) for k in valid);before=speeds[w][baseline]
                peak=max([speeds[w][k] or 0. for k in valid]);ok=travel>=RESPONSE_MOVE and peak>=RESPONSE_SPEED
                if ok and before is not None and before>=RESPONSE_SPEED and peak<before*1.5:
                    # Continuing a prior motion is not evidence of event causality.
                    ok=None
            elif behavior=='fall':ok=min(loc[w][k][1] for k in valid)<=p0[1]-RESPONSE_MOVE
            elif behavior=='turn':
                pre=head_dir(motion,baseline,w);turns=[angle(pre,d) for k in valid if pre is not None and (d:=head_dir(motion,k,w)) is not None]
                ok=any(v is not None and v>=RESPONSE_TURN for v in turns) if len(turns)==len(valid) else None
            elif behavior=='stop':
                old=speeds[w][baseline];now=[speeds[w][k] for k in valid if speeds[w][k] is not None];ok=old>=RESPONSE_SPEED and min(now)<=CALM if old is not None and now else None
            elif behavior=='ignore':
                F.append(report('NEEDS REVIEW',w,f'{eid} deliberate nonresponse has authored reason; causality not measured',[first,last]));continue
            if ok is None:F.append(report('NEEDS REVIEW',w,f'{eid} {behavior} response lacks independent observable evidence',[first,last]))
            elif not ok:F.append(report('FAIL',w,f'{eid} {behavior} response not observed in motion',[first,last]))
            else:F.append(report('PASS',w,f'{eid} required {behavior} measured in native window',[first,last]))
    return F


def qinv(q):return (q[0],-q[1],-q[2],-q[3])
def qrot(q,v):return qmul(qmul(q,(0.,*v)),qinv(q))[1:]
def same_rotation(a,b):return min(norm(sub(a,b)),norm(add(a,b)))<=COPY_TOL

def actor_frame(motion,w,k,joints):
    a=motion['samples'][k]['actors'][w];q=quat(a.get('root',{}).get('q'));local=a.get('local') or {}
    names=set(COPY_JOINTS)-{'pelvis'}
    # Require exact full observed articulated core. Legacy partial-local
    # fixtures retain existing world-pose comparison; no new certainty.
    if q is None or not names<=set(local) or not set(COPY_JOINTS)<=set(joints):return None
    r={j:quat(local[j]) for j in names}
    if any(v is None for v in r.values()):return None
    q=mul(q,1/norm(q));return q,{j:qrot(qinv(q),joints[j]) for j in COPY_JOINTS},r


def rotated_copy(a,b,pa,pb,prev_a,prev_b):
    if a is None or b is None:return False
    qa,ja,ra=a;qb,jb,rb=b
    if not all(same_rotation(ra[j],rb[j]) for j in ra):return False
    if not all(norm(sub(ja[j],jb[j]))<=COPY_FRAME_TOL_M for j in ja):return False
    if prev_a is None or prev_b is None:return True
    u,v=prev_a[0],prev_b[0]
    return (same_rotation(qmul(qinv(u),qa),qmul(qinv(v),qb)) and norm(sub(qrot(qinv(u),pa),qrot(qinv(v),pb)))<=COPY_FRAME_TOL_M)


def clones(M,speeds,J,motion=None):
    F=[];clock=M['clock'];names=list(M['cast']);q=M['states'];p=M['loc']
    frames={w:[actor_frame(motion,w,k,J[w][k]) if J[w][k] is not None else None for k in range(clock.samples_n)] for w in names} if motion is not None else {}
    for idx,w in enumerate(names):
        for v in names[idx+1:]:
            same=[];rotated=[];incomplete=[]
            for k in range(clock.samples_n):
                if not q[w][k] or not q[v][k]:same.append(False);rotated.append(False);incomplete.append(False);continue
                a,b=J[w][k],J[v][k];common=set(COPY_JOINTS)&set(a)&set(b)
                # Avoid certifying similarity from a couple of points. Compare
                # full shared core plus changes from the previous native tick.
                incomplete.append(len(common)<8)
                eq=len(common)>=8 and all(norm(sub(a[j],b[j]))<=COPY_TOL for j in common)
                if k and q[w][k-1] and q[v][k-1]:eq=eq and norm(sub(sub(p[w][k],p[w][k-1]),sub(p[v][k],p[v][k-1])))<=COPY_TOL
                same.append(eq)
                frame_eq=False
                if frames:
                    prev=k and q[w][k-1] and q[v][k-1]
                    frame_eq=rotated_copy(frames[w][k],frames[v][k],sub(p[w][k],p[w][k-1]) if prev else None,sub(p[v][k],p[v][k-1]) if prev else None,frames[w][k-1] if prev else None,frames[v][k-1] if prev else None)
                rotated.append(frame_eq)
            if any(incomplete):F.append(finding('ACT-06','NEEDS REVIEW',w+'|'+v,'insufficient core joints to distinguish co-present actor motion'))
            for a,b in runs(same):
                motion=max([speeds[w][k] or 0 for k in range(a,b+1)])
                if motion>=BREATH and (b-a)/clock.hz>=COPY_SECONDS:F.append(finding('ACT-06','FAIL',w+'|'+v,'identical root-relative anatomy and translation changes across animated native interval',[a,b]))
                elif motion>=BREATH and a==0 and b==clock.terminal_i:F.append(finding('ACT-06','NEEDS REVIEW',w+'|'+v,'entire short sequence is identical; insufficient duration to judge clone',[a,b]))
            for a,b in runs(rotated):
                if all(same[k] for k in range(a,b+1)):continue # existing exact world comparator owns this span
                activity=max([max(speeds[w][k] or 0,speeds[v][k] or 0) for k in range(a,b+1)])
                if activity>=BREATH and (b-a)/clock.hz>=COPY_SECONDS:
                    F.append(finding('ACT-06','FAIL',w+'|'+v,'constant-frame rotated copy of exact full local pose and body-relative displacement across animated native interval',[a,b]))
                elif activity>=BREATH and a==0 and b==clock.terminal_i:
                    F.append(finding('ACT-06','NEEDS REVIEW',w+'|'+v,'entire short rotated copy needs longer native scope to distinguish motion',[a,b]))
            # Suspicious synchronized unrelated action spans get REVIEW, not
            # false certainty (two people can coincidentally start together).
            seen=set()
            for k,(a,b) in enumerate(zip(q[w],q[v])):
                if not a or not b:continue
                key=(a['id'],b['id'])
                if key in seen:continue
                seen.add(key)
                if a['action']==b['action'] and a['action'] not in ('idle','watch','rest') and a['i']==b['i'] and not set(a['responds_to'])&set(b['responds_to']):
                    F.append(finding('ACT-06','NEEDS REVIEW',w+'|'+v,'synchronized unrelated action timing needs distinct behavior evidence',a['i']))
    return F


def transitions_check(M):
    F=[];states=M['states'];life=M['life'];E=M['events']; props=M['prop_states']
    # Identity persists through explicit scene absence. An enter/leave
    # witness authorizes a presence change, never a medical-condition reset.
    # No interpolated/guessed offscreen condition is created. A different
    # condition on return needs a separately supported transition outside
    # this contiguous native observation; this is a missing numeric scope,
    # not the ordinary independent medical review of an unchanged condition.
    for w,track in states.items():
        last=None
        for k,row in enumerate(track):
            if row is None:continue
            if last is not None and k>last+1:
                # Both endpoints belong to this one exact scene-local native
                # metric motion; never compare coordinates of distinct scenes.
                # Straight-line distance is a conservative lower bound on an
                # unknown offscreen route. Enter/leave source cues authorize
                # no unseen instantaneous transit or alternative physical clock.
                dt=float((k-last)/M['clock'].hz)
                distance=norm(sub(M['loc'][w][k],M['loc'][w][last]))
                if distance>MAX_ROOT_SPEED*dt:
                    F.append(finding('ACT-04','FAIL',w,f'same-world return across source absence requires at least {distance/dt:.3g} m/s, beyond native root speed bound; no missing-path exemption',[last,k]))
                # A feasible lower bound is never proof of actual offscreen
                # route, obstacle clearance, entry/exit force, or visibility.
                # Existing lifecycle REVIEW remains mandatory.
                old,new=track[last]['condition'],row['condition']
                if old!=new:
                    if old=='dead':
                        F.append(finding('ACT-05','FAIL',w,'same actor cannot recover from death in this model across an absence',[last,k]))
                    else:
                        F.append(finding('ACT-05','NEEDS REVIEW',w,'condition changed across absence without native transition evidence: '+old+' -> '+new,[last,k]))
            last=k
    for eid,e in E.items():
        a,b=e['i'];kind=e['kind']
        if kind in LIFE_EVENTS:
            for w in e['subjects']:
                expected=kind=='enter';hits=[k for k in range(max(1,a),b+1) if life[w][k]==expected and life[w][k-1]!=expected and M['lifecycle_rows'][w][k].get('event')==eid]
                if not hits:F.append(finding('ACT-04','FAIL',w,f'{eid} planned {kind} not represented by lifecycle',[a,b]))
                else:F.append(finding('ACT-04','NEEDS REVIEW',w,f'{eid} lifecycle transition explicit; entry/exit visual causality not witnessed',[hits[0],hits[-1]]))
        elif kind in CONDITION_EVENTS:
            for w in e['subjects']:
                hits=[k for k in range(max(1,a),b+1) if states[w][k] is not None and states[w][k-1] is not None and states[w][k]['condition']!=states[w][k-1]['condition'] and states[w][k].get('transition_event')==eid]
                if not hits:F.append(finding('ACT-05','FAIL',w,f'{eid} planned condition event not applied',[a,b]))
        elif kind in PROP_EVENTS:
            pid=e['prop'];q=props[pid];hits=[k for k in range(max(1,a),b+1) if q[k] is not q[k-1] and q[k].get('transition_event')==eid and (q[k]['owner'],q[k]['mode'],q[k]['attachment'])!=(q[k-1]['owner'],q[k-1]['mode'],q[k-1]['attachment'])]
            if not hits:F.append(finding('ACT-PROP','FAIL',pid,f'{eid} planned prop transition not applied',[a,b]))
            else:
                k=hits[0];old=q[k-1];new=q[k]
                if kind=='transfer' and (old['owner'] is None or new['owner'] is None or old['owner']==new['owner']):F.append(finding('ACT-PROP','FAIL',pid,'transfer must change distinct present owners',[k,k]))
                elif kind=='acquire' and (old['owner'] is not None or new['owner'] is None):F.append(finding('ACT-PROP','FAIL',pid,'acquire must establish owner',[k,k]))
                elif kind in ('release','drop','detach') and (old['mode']!='attached' or new['mode']=='attached'):F.append(finding('ACT-PROP','FAIL',pid,'release/drop/detach must break attachment',[k,k]))
                elif kind=='attach' and (old['mode']=='attached' or new['mode']!='attached'):F.append(finding('ACT-PROP','FAIL',pid,'attach event must establish attachment',[k,k]))
                else:F.append(finding('ACT-PROP','NEEDS REVIEW',pid,'ownership/anchor transition is recorded; actual hand/material contact and force not proved here',[k,k]))
    return F


def check(motion,plan,artifact=None,visibility=None):
    """Fail closed on malformed obligations; distinguish unobserved semantics."""
    try:
        M=model(motion,plan,visibility);expected=emit(motion,plan,visibility,M)
        F=list(M['findings']); speed,speeds,J=speed_evidence(motion,M);F+=speed+calm_check(motion,M,speeds,J)+response_check(motion,M,speeds)+clones(M,speeds,J,motion)+transitions_check(M)
        if artifact is None:F.append(finding('ACT-00','NEEDS REVIEW','all','no emitted state artifact to inspect'))
        elif digest(artifact)!=digest(expected):F.append(finding('ACT-00','FAIL','all','artifact missing, stale, altered, duplicated or misordered relative to independently frozen cast/events and native motion'))
        else:F.append(finding('ACT-00','PASS','all','exact native cast/state/prop coverage, position lineage and stored provenance',[0,M['clock'].terminal_i]))
        # The visibility record, if supplied, is external witness; no camera geometry check here.
        if visibility is not None:F.append(finding('ACT-VIS','NEEDS REVIEW','all','visibility witness recorded but visibility geometry is not judged by this department'))
        return F
    except ReviewRequired as e:return [finding('ACT-00','NEEDS REVIEW','all',str(e))]
    except (StateError,ClockError,TypeError,ValueError,KeyError,AttributeError,ArithmeticError) as e:return [finding('ACT-00','FAIL','all',str(e))]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('motion');parser.add_argument('plan');parser.add_argument('--artifact');parser.add_argument('--visibility');a=parser.parse_args()
    load=lambda p:json.loads(Path(p).read_text()) if p else None
    m,p,v=load(a.motion),load(a.plan),load(a.visibility)
    if a.artifact:
        r=check(m,p,load(a.artifact),v);print(json.dumps(r));return {'PASS':0,'FAIL':1,'NEEDS REVIEW':3}[verdict(r)]
    try:print(json.dumps(compile_state(m,p,v),allow_nan=False));return 0
    except ReviewRequired as e:print(json.dumps(finding('ACT-00','NEEDS REVIEW','all',str(e))));return 3
    except (StateError,ClockError,TypeError,ValueError,KeyError,AttributeError,ArithmeticError) as e:print(json.dumps(finding('ACT-00','FAIL','all',str(e))));return 1

if __name__=='__main__':sys.exit(main())
