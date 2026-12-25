"""GATE 1, before drawing. plan_gate.py PLAN.json [PREVIOUS_PLAN.json]    exit 0 = may be drawn, exit 1 = blocked.
Pure arithmetic and bookkeeping, no AI. Angles in degrees. Yaw: 0 faces the camera, 90 faces screen right, -90 screen left, 180 faces away."""
import sys,json
from pathlib import Path
from common import *
ARM=o(doing=S,offscreen=T,holds=S,shoulder_raise=N,elbow_bend=N,wrist_bend=N,palm_faces=S,contact=S)
LEG=o(doing=S,offscreen=T,hip_bend=N,knee_bend=N,ankle_bend=N,foot_points_yaw=N,contact=e('flat','ball','heel','knee','side','none'),x_from_pelvis_m=N)
DIR=e('left','right','up','down','toward camera','away','none')
CH=o(who=S,species=S,pelvis_yaw=N,spine_twist=N,spine_bend=N,neck_turn=N,neck_tilt=N,gaze_yaw=N,gaze_at=S,state=e('standing','moving','braced','airborne','supported','lying'),mass_centre_x_from_pelvis_m=N,balance_reason=S,left_arm=ARM,right_arm=ARM,left_leg=LEG,right_leg=LEG,hair_streams=DIR,cloth_streams=DIR,stream_reason=S,reacting_to=S,expression=S,touched_by=a(S),dominant_hand=e('left','right','unknown'),costume_marks=a(S),change_reason=S)
PLAN=o(frame=S,seconds_since_previous=N,shot=S,camera=S,main_force=o(name=S,pushes_or_pulls_to=DIR),characters=a(CH))
SP=json.loads((Path(__file__).parent/'species.json').read_text())
wrap=lambda d:(d+180)%360-180
def check(p,prev=None):
    B=[]; bad=lambda c,part,why,fix:B.append(dict(frame=p['frame'],character=c,body_part=part,defect=why,correction=fix))
    names=[c['who'] for c in p['characters']]
    if len(set(names))!=len(names): bad('-','cast','the same character is listed twice','list each once')
    for c in p['characters']:
        w=c['who']; sp=SP.get(c['species'])
        if not sp: bad(w,'whole body',f"no anatomy rules for species '{c['species']}'",'add them to species.json from the source panels'); continue
        k=sp['margin']
        def lim(part,v,lo,hi):
            if not lo*(k if lo<0 else 1)-.01<=v<=hi*k+.01: bad(w,part,f'{v:g} degrees, possible is {lo:g} to {hi:g}','bring it into range')
        lim('neck turn',c['neck_turn'],-sp['neck_turn'],sp['neck_turn']); lim('neck tilt',c['neck_tilt'],-sp['neck_down'],sp['neck_up']); lim('spine twist',c['spine_twist'],-sp['spine_twist'],sp['spine_twist']); lim('spine bend',c['spine_bend'],-sp['spine_bend_back'],sp['spine_bend_forward'])
        head=c['pelvis_yaw']+c['spine_twist']+c['neck_turn']
        if abs(wrap(c['gaze_yaw']-head))>40: bad(w,'eyes and head',f"looks {abs(wrap(c['gaze_yaw']-head)):.0f} degrees away from where the head points (limit 40)",'turn the neck, spine or pelvis toward the target')
        for s in('left','right'):
            A,L=c[s+'_arm'],c[s+'_leg']
            for part in('shoulder_raise','elbow_bend','wrist_bend'): lim(f'{s} {part}',A[part],*sp[part])
            for part in('hip_bend','knee_bend','ankle_bend'): lim(f'{s} {part}',L[part],*sp[part])
            for lab,q in((s+' arm',A),(s+' leg',L)):
                if len(q['doing'].strip())<4 or q['doing'].strip().lower() in('unknown','n/a','none','not visible'): bad(w,lab,'nothing says what it is doing','state its action, even offscreen')
            if abs(wrap(L['foot_points_yaw']-c['pelvis_yaw']))>85: bad(w,s+' foot',f"points {abs(wrap(L['foot_points_yaw']-c['pelvis_yaw'])):.0f} degrees away from the pelvis (limit 85)",'turn the foot or the pelvis')
            t=A['contact']
            for q in names:
                if q!=w and q.lower() in t.lower():
                    other=next(x for x in p['characters'] if x['who']==q)
                    if not any(w.lower() in z.lower() for z in other['touched_by']): bad(q,'reaction',f'{w} touches them but their plan does not react','add the contact and the reaction')
        on=[c[s+'_leg'] for s in('left','right') if c[s+'_leg']['contact']!='none']; hands=[s for s in('left','right') if any(z in c[s+'_arm']['contact'].lower() for z in('ground','stone','floor','paving'))]
        if c['state']=='airborne' and (on or hands): bad(w,'feet','airborne but touching the ground','lift the feet or change the state')
        if c['state'] in('standing','moving','braced') and not on: bad(w,'feet','on the ground but no foot or knee touches it','plant a foot or mark airborne')
        if on and c['state']!='airborne':
            x=[l['x_from_pelvis_m'] for l in on]; m=c['mass_centre_x_from_pelvis_m']; out=max(min(x)-m,m-max(x),0)
            cap=.12 if c['state']=='standing' else .6
            if c['state'] in('standing','moving','braced') and not hands and out>cap: bad(w,'balance',f'weight is {out:.2f} m outside the feet (limit {cap})','move a foot under the weight or add support')
            if out>.12 and len(c['balance_reason'])<8: bad(w,'balance','off balance with no reason given','name the force or motion that holds them')
        for l in('left_leg','right_leg'):
            if abs(c[l]['x_from_pelvis_m'])>1.05: bad(w,l,'foot is farther from the pelvis than a leg is long','bring it closer')
        f=p['main_force']['pushes_or_pulls_to']
        if f!='none':
            for part in('hair_streams','cloth_streams'):
                if c[part]!=f and len(c['stream_reason'])<12: bad(w,part.split('_')[0],f'streams {c[part]} but the force goes {f}','follow the force or give the reason')
        if len(c['reacting_to'])<4: bad(w,'reaction','reacts to nothing','say what they react to')
        if prev:
            q=next((x for x in prev['characters'] if x['who']==w),None)
            if q:
                why=len(c['change_reason'])>7
                if c['dominant_hand']!=q['dominant_hand']: bad(w,'dominant hand','changed since the last frame','keep it')
                if sorted(c['costume_marks'])!=sorted(q['costume_marks']) and not why: bad(w,'costume','changed since the last frame','keep it or give the story reason')
                for s in('left_arm','right_arm'):
                    if c[s]['holds']!=q[s]['holds'] and not why: bad(w,s,f"held '{q[s]['holds']}' before, now '{c[s]['holds']}'",'keep it or show the change')
                dt=max(p['seconds_since_previous'],.04); r=abs(wrap(c['pelvis_yaw']-q['pelvis_yaw']))/dt
                if r>720: bad(w,'pelvis',f'turns {r:.0f} degrees a second (limit 720)','add frames or time')
    return B
if __name__=='__main__':
    p=json.loads(Path(sys.argv[1]).read_text()); b=check(p,json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv)>2 else None)
    for x in b: print(f"BLOCKED {x['frame']} | {x['character']} | {x['body_part']} | {x['defect']} | {x['correction']}")
    print('PLAN BLOCKED' if b else 'PLAN MAY BE DRAWN'); sys.exit(bool(b))
