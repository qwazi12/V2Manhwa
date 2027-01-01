"""Independent actual visible eye/hand mark continuity on identical held
source artwork. No invented 3D eye coordinates or motion from hidden marks.
"""
import numpy as np
from finish import production_cels as PC
need=PC.need;hold=PC.wait

def capture(actor,raw):
    # Hand marks come from current actual independent region observation;
    # eyes come from separate signed actual group observation, not the rig.
    f=actor.get('face',{});out={}
    if f.get('eye_visible') and f.get('visible'):
        for k,v in raw['face']['eye_marks'].items():
            out['eye:'+k]=dict(point=v,source=[f['view'],f['expression'],f['eyes']],anchor=None)
    projected=actor.get('projected_hand_joints',{})
    for h in actor.get('hands',[]):
        for k,v in h.get('joints',{}).get('visible',{}).items():
            if k.startswith(h['side']):out['hand:'+k]=dict(point=v,source=[h['side']],anchor=projected.get(k))
    return dict(actor=actor['actor'],drawn_i=actor.get('drawn_i'),pose_sha256=actor.get('pose_sha256'),projection_sha256=actor.get('projection_sha256',actor.get('appearance',{}).get('projection_sha256')),marks=out)

def temporal(frames):
    previous={};baseline={};counts=dict(checked_held_marks=0,source_joint_camera_transports=0,new_or_visibility_changes=0)
    seen=set()
    def dist(a,b):return float(np.linalg.norm(np.asarray(a,float)-np.asarray(b,float)))
    def point(p):return type(p) is list and len(p)==2 and all(type(x) in (float,int) and np.isfinite(x) for x in p)
    for frame in sorted(frames,key=lambda x:(x['clock']['fps'][0],x['clock']['frame'])):
        q=frame['clock'];r,n=q['fps'][0],q['frame'];need((r,n) not in seen and r in (24,48,60) and q['fps']==[r,1],'duplicate or foreign actual feature clock');seen.add((r,n))
        actors=frame['features'];need(type(actors) is list and len(actors)==len({a['actor'] for a in actors}),'duplicate actual temporal actor feature scope')
        last=previous.get(r);now={};nextbase={}
        for a in actors:
            who=a['actor'];old=last[2].get(who) if last and last[:2]==(n-1,q['shot']) else None
            marks=a['marks'];need(type(marks) is dict and all(point(v['point']) and (v['anchor'] is None or point(v['anchor'])) for v in marks.values()),'nonfinite actual independent feature point')
            if marks:need(type(a['drawn_i']) is int and 0<=a['drawn_i']<=q['i'] and all(PC.hx(a[k]) for k in ('pose_sha256','projection_sha256')),'foreign actual held feature source/camera')
            if old is not None and old['drawn_i']==a['drawn_i']:
                need(old['pose_sha256']==a['pose_sha256'],'same source held artwork changed exact pose')
                same_view=old['projection_sha256']==a['projection_sha256']
                for k,v in marks.items():
                    b=old['marks'].get(k)
                    if b is None or b['source']!=v['source']:
                        counts['new_or_visibility_changes']+=1;continue
                    if not same_view:
                        # Only source-approved rig joints have exact local
                        # coordinates available for reprojection. Eye feature
                        # transport needs its own independently calibrated
                        # local eye geometry, never a head-facing proxy.
                        hold(k.startswith('hand:') and v['anchor'] is not None and b['anchor'] is not None and dist(v['point'],v['anchor'])<=1. and dist(b['point'],b['anchor'])<=1.,'held actual feature across changed camera lacks qualified local point transport: '+who+'/'+k)
                        counts['source_joint_camera_transports']+=1;continue
                    first=baseline.get((r,who,k),b['point']);hold(dist(v['point'],b['point'])<=2. and dist(v['point'],first)<=3.,'independently observed held source eye/hand mark jumps or accumulates drift: '+who+'/'+k)
                    nextbase[r,who,k]=first;counts['checked_held_marks']+=1
            elif old is not None:counts['new_or_visibility_changes']+=len(marks)
            for k,v in marks.items():nextbase.setdefault((r,who,k),v['point'])
            now[who]=a
        baseline={k:v for k,v in baseline.items() if k[0]!=r};baseline.update(nextbase);previous[r]=(n,q['shot'],now)
    return {**counts,'authority':'ACTUAL_COMPARABLE_HELD_VISIBLE_MARK_TRAJECTORY_ONLY_NO_HIDDEN_EYE_OR_GAZE_CALIBRATION'}
