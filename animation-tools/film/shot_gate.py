"""FINISHED-SHOT GATE. shot_gate.py [IDS]: six frames of the finished shot, the last frame before it and the original panel are inspected together. Fail closed. -> gate/shots/ID.json"""
import sys,json,time,cv2,numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
import comp as M; from common import *
O=M.O; D=O/'gate/shots'; D.mkdir(parents=True,exist_ok=True); FR=M.B['frames']
REF=dict(A='storm',B='hold',C='hero_shout',D='hold',E='hold',F='hold',G='hold',H='hero_profile',J='beam',K='boom',L='boom2',M='boom2',N='hero_full',O='yh_far',P='hero_eye',Q='yh_far',R='hero_eye',S='yh_front',T='yh_back',U='yh_front',V='catch',W='catch')
SC=o(what_happens={'type':'string'},defects=a(o(frame=I,subject={'type':'string'},defect={'type':'string'},correction={'type':'string'},kind=e('anatomy','contact','scale','light','continuity','source','picture edge','staging'),severity=e('impossible','wrong','minor'),confidence=e('certain','likely','unsure'))))
def strip(i):
    ns=[n for n in range(len(FR)) if M.CAM.shot(M.SHOTS,FR[n]['t'])['id']==i]; p=[ns[int(k)] for k in np.linspace(0,len(ns)-1,6)]; q=[cv2.resize(M.frame(n),(960,540),interpolation=3) for n in p]
    for k,m in enumerate(q): cv2.putText(m,str(k+1),(12,40),0,1.1,(0,255,255),3,16)
    s=D/f'{i}-strip.png'; cv2.imwrite(str(s),np.vstack([np.hstack(q[k:k+2]) for k in(0,2,4)])); b=D/f'{i}-before.png'; cv2.imwrite(str(b),M.frame(max(0,ns[0]-1))); return s,b
def gate(i):
    s,b=strip(i); S_=M.SH[i]
    try: r=ask(O/'gate/work','shot-'+i,SC,f'''You check finished animation shots before release. Do not run commands. Image 1: six frames of one shot in order (1-2 top, 3-4 middle, 5-6 bottom). Image 2: the last frame of the shot before it. Image 3: original comic art for this moment or these people.
SHOT: {S_['beat']}. The audience must understand: {S_.get('feel','')}. Reason for the framing: {S_.get('why','')}
WORLD: palace courtyard at night. The red storm (danger) is always toward screen RIGHT and pulls everything to the right until the blast; the beam comes from the upper LEFT; the blast throws people LEFT; afterwards blue haze.
Look for reasons to reject: impossible limbs, feet floating above or sinking in the ground, hands that miss what they hold, wrong size between people, light from the wrong side, cut-off body parts not at the picture edge, people or clothes changing between frames, screen direction breaking from image 2, facts that contradict image 3, an unclear main action. Subtitles are intended. Streaks and flying grit are intended.
severity: "impossible", "wrong" = seen at normal speed, "minor" = not seen in motion. Report only what you can point to.''',[s,b,O/'refs'/f'{REF[i]}.png'],effort='high')
    except Exception as x: r=dict(what_happens='',defects=[dict(frame=0,subject='check',defect='no answer: '+str(x)[:120],correction='run again',kind='staging',severity='wrong',confidence='certain')])
    bad=[d for d in r['defects'] if d['severity']!='minor']; v='FAIL' if any(d['confidence']!='unsure' for d in bad) else 'REVIEW' if bad else 'PASS'
    (D/f'{i}.json').write_text(json.dumps(dict(shot=i,verdict=v,strip_sha256=sha(s),checked=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**r),indent=1,ensure_ascii=False)); print(f"{i}: {v} | {r['what_happens'][:150]}",flush=True); [print(f"   f{d['frame']} {d['severity']} {d['confidence']} {d['kind']} | {d['subject']} | {d['defect']} | FIX {d['correction']}",flush=True) for d in bad]
if __name__=='__main__': list(ThreadPoolExecutor(6).map(gate,sys.argv[1:] or [s['id'] for s in M.SHOTS]))
