"""SEQUENCE GATE (temporal continuity and action-reaction). sequence_gate.py [IDS]
Judges the frames IN ORDER, never one by one. For each shot: every second frame of the finished film (the drawing rate), with the last two frames of the shot before, laid out in reading order;
measurements of how much the picture changes from one drawing to the next; and, for every planned contact, how the hand closes on its target and what the other body does afterwards.
Fail closed. -> gate/seq/ID.json and gate/seq/ID-n.png"""
import sys,json,time,cv2,math,numpy as np; from concurrent.futures import ThreadPoolExecutor
import comp as M; from common import *
O=M.O; D=O/'gate/seq'; D.mkdir(parents=True,exist_ok=True); FR=M.B['frames']
KIND=e('pop: a pose, size or position changes with no in-between','missing anticipation','missing reaction or consequence','contact without reach or grip','weight or balance not shown','speed does not ease in or out','repeat: drawings the same while the action should progress','reset: something shrinks or restarts without cause','identity or costume changes','foot slides or floats','cut breaks continuity')
SC=o(what_happens={'type':'string'},defects=a(o(from_frame=I,to_frame=I,subject={'type':'string'},kind=KIND,defect={'type':'string'},correction={'type':'string'},severity=e('impossible','wrong','minor'),confidence=e('certain','likely','unsure'))))
def frames(i): return [n for n in range(len(FR)) if M.CAM.shot(M.SHOTS,FR[n]['t'])['id']==i]
def measure(i,ns):
    """numbers the judge is given, and hard fails of its own"""
    S_=M.SH[i]; out=[]; hard=[]
    C=S_.get('contact',[])+S_.get('meet',[])
    for (w1,h1),(w2,j2) in zip(C[::2],C[1::2]):
        d=[(FR[n]['t'],float(np.linalg.norm(np.array(FR[n]['J'][w1][h1])-np.array(FR[n]['J'][w2][j2])))) for n in ns if w1 in FR[n]['J'] and w2 in FR[n]['J']]
        if not d: continue
        lo=min(x for _,x in d); tc=next((t for t,x in d if x<lo+.05),None) if lo<.4 else None; tc=None if tc==d[0][0] else tc; out.append(f"{w1}'s {h1} to {w2}'s {j2}: starts {d[0][1]:.2f} m apart, closest {min(x for _,x in d):.2f} m"+(f", touches at {tc:.2f}s" if tc else ", never touches in this shot"))
        if tc:
            pre=[(t,x) for t,x in d if t<tc]
            if len(pre)>=3:
                v=[(pre[k][1]-pre[k+1][1])*24 for k in range(len(pre)-1)]; out.append(f"   reach is on screen for {len(pre)} frames before the touch; closing speed {max(v):.1f} m/s at most, {v[-1]:.1f} m/s in the last frame")
                if v[-1]>4.5: hard.append(dict(subject=f"{w1}'s {h1}",kind='speed does not ease in or out',defect=f'hand arrives at {v[-1]:.1f} m/s with no slowing',correction='ease the hand in over at least three frames'))
            h0=[FR[n]['J'][w2]['hip'][1] for n in ns if FR[n]['t']<tc]; h1_=[FR[n]['J'][w2]['hip'][1] for n in ns if FR[n]['t']>=tc]
            if h0 and h1_: out.append(f"   {w2}'s hips: {h0[-1]:.2f} m high before the touch, {min(h1_):.2f} to {max(h1_):.2f} m after")
    for w in S_.get('extra',[])+[S_['focus']] if S_.get('focus') else []:
        v=[float(np.linalg.norm(np.array(FR[b]['J'][w]['hip'])-np.array(FR[a_]['J'][w]['hip']))*24) for a_,b in zip(ns,ns[1:]) if w in FR[a_]['J'] and w in FR[b]['J']]
        if v:
            out.append(f"{w} moves at {v[0]:.1f} m/s at the start, {max(v):.1f} at most, {v[-1]:.1f} at the end"); j=max(abs(b-a_) for a_,b in zip(v,v[1:])) if len(v)>1 else 0
            if j>3.2: hard.append(dict(subject=w,kind='speed does not ease in or out',defect=f'speed changes by {j:.1f} m/s within one frame',correction='spread the change over more frames'))
    return out,hard
def gate(i):
    ns=frames(i); pick=ns[::2]; pre=[max(0,ns[0]-3),max(0,ns[0]-1)] if ns[0]>0 else []; im={n:cv2.resize(M.frame(n),(480,270),interpolation=cv2.INTER_AREA) for n in pre+pick}
    g=[cv2.cvtColor(im[n],cv2.COLOR_BGR2GRAY).astype(np.float32) for n in pick]; ch=[float(np.abs(b-a_).mean()) for a_,b in zip(g,g[1:])]; med=float(np.median(ch)) if ch else 0
    same=[k+1 for k,c in enumerate(ch) if c<.35]; jump=[k+1 for k,c in enumerate(ch) if med>0 and c>max(4*med,9)]
    cells=[]; 
    for n in pre: m=im[n].copy(); m=(m*.6).astype(np.uint8); cv2.putText(m,'before',(8,22),0,.7,(0,200,255),2,16); cells.append(m)
    for k,n in enumerate(pick): m=im[n].copy(); cv2.putText(m,f"{k+1}  {FR[n]['t']:.2f}s",(8,22),0,.7,(0,255,255),2,16); cells.append(m)
    P=[]
    for s in range(0,len(cells),20):
        c=cells[max(0,s-1):s+20]; 
        while len(c)%4: c.append(np.zeros_like(c[0]))
        p=D/f'{i}-{len(P)+1}.png'; cv2.imwrite(str(p),np.vstack([np.hstack(c[k:k+4]) for k in range(0,len(c),4)])); P.append(p)
    num,hard=measure(i,ns); S_=M.SH[i]
    facts='\\n'.join(num+[f"picture change between drawings (0 = identical): {' '.join(f'{c:.1f}' for c in ch)}",f"drawings that are the same as the one before: {same or 'none'}",f"sudden large changes after drawing: {jump or 'none'}"])
    try: r=ask(O/'gate/work','seq-'+i,SC,f"""You are the continuity checker for hand-drawn animation. Do not run commands. The image(s) show ONE shot as consecutive drawings in reading order, left to right, top to bottom, each numbered with its time; drawings are 1/12 second apart. Dimmed cells marked "before" are the end of the previous shot.
Judge the drawings ONLY as a sequence: follow each person, limb and object from one drawing to the next.
SHOT: {S_['beat']}. Feeling: {S_.get('feel','')}. Camera: {S_['move']}.
WORLD: the red storm is toward screen RIGHT and pulls everything right until the blast; the blast throws people LEFT; afterwards blue haze.
MEASURED, from the movement plan and from these pictures:
{facts}
Reject when: a pose, size, expression or position changes with no in-between; an action has no anticipation before it or no reaction after it; someone touches, grabs or supports another without a visible reach, grip and the other body responding; a body sinks, rises or stops without its weight shifting and feet or knees doing the work; something grows then shrinks or restarts without cause; drawings repeat while the action should progress (a deliberate held pose with moving hair or cloth is allowed); clothing, blood, hair or size change; a foot slides; the first drawing does not follow from the "before" cells.
Name the drawing numbers. severity: "impossible", "wrong" = seen at normal speed, "minor" = not seen in motion. Report only what you can point to.""",P[:5],effort='high')
    except Exception as x: r=dict(what_happens='',defects=[dict(from_frame=0,to_frame=0,subject='check',kind=KIND['enum'][0],defect='no answer: '+str(x)[:120],correction='run again',severity='wrong',confidence='certain')])
    r['defects']+= [dict(from_frame=0,to_frame=0,severity='wrong',confidence='certain',**h) for h in hard]
    bad=[d for d in r['defects'] if d['severity']!='minor']; v='FAIL' if any(d['confidence']!='unsure' for d in bad) else 'REVIEW' if bad else 'PASS'
    (D/f'{i}.json').write_text(json.dumps(dict(shot=i,verdict=v,drawings=len(pick),measured=num,change=ch,checked=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),sha256=sha(P[0]),**r),indent=1,ensure_ascii=False)); print(f"{i}: {v} | {r['what_happens'][:140]}",flush=True); [print(f"   {d['from_frame']}-{d['to_frame']} {d['severity']} {d['confidence']} | {d['subject']} | {d['kind'].split(':')[0]} | {d['defect']} | FIX {d['correction']}",flush=True) for d in bad]
if __name__=='__main__': list(ThreadPoolExecutor(5).map(gate,sys.argv[1:] or [s['id'] for s in M.SHOTS]))
