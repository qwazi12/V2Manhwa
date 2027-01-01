"""Metadata-only contact-source localization, not acoustic simulation.
A planned background role is not absence from the world or actual visibility.
Do not derive audibility, pan, gain, acoustic occlusion, room tone or silence.
"""
from fractions import Fraction
import math
from grey3d.motion3_clock import MotionClock,exact_index,rational
RULES='source-contact-shot-context-2'
RATE=48000

def need(ok,msg):
    if not ok:raise ValueError(msg)

def unique(rows):
    d={x['id']:x for x in rows};need(len(d)==len(rows),'duplicate spatial context identity');return d

def contact_presence_context(motion,contact,kind):
    """Physical presence is not camera visibility. Never infer an onset
    from the pose carried over an absent interval; sustained contact must
    remain supported across its whole native bed. A one-shot decay is not
    another physical contact and can outlast a later exit.
    """
    from finish.xsheet import Motion
    M=Motion(motion);C=M.clock;a,_,end=M.contact_span(contact)
    out=[];reasons=[]
    for who in dict.fromkeys(x.get('actor') for x in (contact['a'],contact['b']) if x.get('actor') is not None):
        need(who in M.actors,'foreign contact actor lifecycle')
        rows=motion.get('presence',{}).get(who,[]);last=-1;absent=[]
        for r in rows:
            lo,hi=map(C.sample_i,r['i'])
            need(lo==last+1 and lo<=hi and r['state'] in ('present','absent'),'malformed contact actor lifecycle')
            if r['state']=='absent':absent.append([lo,hi])
            last=hi
        need(last==C.terminal_i and not any(lo<=a<=hi for lo,hi in absent),'contact actor absent or lifecycle incomplete')
        prior=a>0 and not any(lo<=a-1<=hi for lo,hi in absent)
        gaps=[ [max(a,lo),min(end,hi)] for lo,hi in absent if max(a,lo)<=min(end,hi)] if kind=='slide' else []
        if not prior:reasons.append('no preceding present native actor sample for contact onset; reappearance or initial state is not measured acoustic acquisition')
        if gaps:reasons.append('persistent contact sound crosses absent native actor lifecycle; no continuous physical occurrence')
        out.append(dict(actor=who,onset_i=a,preceding_i=a-1 if a>0 else None,preceding_present=prior,slide_absent_native_ranges=gaps))
    return out,list(dict.fromkeys(reasons))

def derive(plan,motion,shots,source_rows,cues):
    C=MotionClock.from_motion(motion)
    def sample(i):return exact_index(C.time(i)*RATE,'contact source sample')
    N=sample(C.terminal_i)
    ps=unique(plan['shots']);ns=unique(shots['shots'])
    need(list(ps)==list(ns),'source/native shot roster differs')
    fps=rational(plan['fps'],positive=True);cursor=0
    for i,s in ns.items():
        a,b=s['i'];need(a==cursor and a<b and [a,b]==[exact_index(Fraction(f)*C.hz/fps,'contact shot') for f in ps[i]['f']],'contact source shot cut differs')
        cursor=b
    need(cursor==C.terminal_i,'incomplete contact shot coverage')
    actor_ids=set(unique(plan['characters']));contacts=unique(motion.get('contacts',[]));surfaces=unique(motion.get('surfaces',[]))
    src=unique(source_rows);result={}
    for q in cues:
        if q['kind'] not in ('footstep','slide'):continue
        cause=q['cause'];need(cause['type']=='contact' and cause['id'] in contacts,'missing actual foot contact')
        t=contacts[cause['id']];actor=q['actor'];i=C.sample_i(q['native_i']);a,b=q['samples']
        need(actor in actor_ids and actor==t['a']['actor'] and t['i']['acquire']==cause['i']==i and a==sample(i),'foreign foot actor or source onset')
        surface=surfaces.get(t['b'].get('surface'));need(surface is not None and surface['object']==t['b']['object'] and surface.get('material')==q['material'],'foreign contact receiver/material')
        lifecycle,lifecycle_reasons=contact_presence_context(motion,t,q['kind'])
        joints=motion['samples'][i]['actors'][actor]['joints'];part=t['a']['part']
        side=part[:1];need(side in ('L','R') and side+'ankle' in joints,'unsupported exact contact foot role')
        ankle=joints[side+'ankle'];need(len(ankle)==3 and all(type(v) in (float,int) and math.isfinite(v) for v in ankle),'invalid native ankle position')
        linked=[e for e in src.values() if q['id'] in e['candidate_cues']]
        need(all(e['actor']==actor and e['native_window'][0]<=i<e['native_window'][1] for e in linked),'foreign source actor/time link')
        related=[r for r in plan['reader'].get('relations',[]) if r['type']=='offscreen' and r['of']==actor and r['unit'] in {e['source']['unit'] for e in linked}]
        cut=[]
        for sid,s in ns.items():
            x,y=max(a,sample(s['i'][0])),min(b,sample(s['i'][1]))
            if x>=y:continue
            p=ps[sid];off=[r for r in p.get('off_camera',[]) if r['who']==actor];extra=actor in p.get('extra',[]);focus=p.get('focus')==actor
            need(sum([bool(off),extra,focus])<=1 and len(off)<=1,'ambiguous planned contact source role')
            role='FOCUS' if focus else 'BACKGROUND_EXTRA' if extra else 'OFF_CAMERA' if off else 'UNSPECIFIED'
            cut.append(dict(shot=sid,samples=[x,y],planned_role=role,planned_off_camera=off,source_shot_units=p['units']))
        if 0<=a<b<=N:need(sum(z['samples'][1]-z['samples'][0] for z in cut)==b-a,'missing cue cut coverage')
        reasons=list(lifecycle_reasons)
        if len(linked)!=1:reasons.append('no unique exact source action owner for contact cue')
        if related:reasons.append('explicit source offscreen relation needs independent localization review')
        if any(z['planned_role'] in ('OFF_CAMERA','UNSPECIFIED') for z in cut):reasons.append('off-camera or unspecified shot acoustic perspective needs independent localization review')
        result[q['id']]=dict(format=RULES,actor=actor,contact=cause['id'],native_i=i,sample=a,receiver=dict(surface=surface['id'],object=surface['object'],material=q['material']),native_ankle_m=ankle,native_contact_lifecycle=lifecycle,source_event_ids=[e['id'] for e in linked],source_offscreen_relations=related,shot_intersections=cut,actual_pixel_visibility=None,acoustic_emitter_position=None,acoustic_pan=None,acoustic_gain=None,quiet_verified=False,status='HOLD_LOCALIZATION_OR_SOURCE' if reasons else 'SOURCE_AND_PLANNED_SHOT_CONTEXT_ONLY',reasons=reasons)
    return result
