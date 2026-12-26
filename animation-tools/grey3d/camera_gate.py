"""CAMERA GATE. camera_gate.py PLAN_MODULE BAKE.json OUT_DIR      (a scene module name in place of BAKE.json measures the live scene: for authoring only)
Measures the camera and the bodies AS BAKED against the shot plan: the gate reads the movement data, never the scene.
A written reason (ok='...') in the plan does NOT pass a fault. It turns it into an EXCEPTION the plan asks for, which is a NEEDS REVIEW finding:
a person decides it against the baked frames. The author of the plan cannot waive it.
The line of action is the scene's own: the plan names its anchor (ANCHORS=dict(axis=(x,y,z))). With none named, screen direction is not
judged against any default and that is itself a NEEDS REVIEW finding. Exit 1 on any fault.
IN THE PICTURE means the viewer can see it: inside the frame AND at a strength of 0.25 or more (SEEN) in the rig report's seen
(someone still forming out of haze, fainter than that, is not yet in the picture, whatever the frame's edges say)."""
import sys,importlib,math,numpy as np; from pathlib import Path
from cam import *
FPS=24; W,H=1280,720; LIM=(2,4); RULES='cam-4'; SEEN=.25
class Live:
    """the scene itself, for authoring. Not what the gate is recorded from."""
    def __init__(s,sc): s.sc=sc; s.fps=FPS
    def h(s,i): return s.sc.F[i].h
    def shot(s,q):
        root=lambda i,t:s.sc.F[i].root(t); a,b=q['t']; n=round((b-a)*FPS); T=[a+i/FPS for i in range(n)]
        return n,[path(q,t,root) for t in T],[s.sc.frame(t) for t in T],[root(q['on'],t)*A((1,0,1)) if q.get('on') else A((0,0,0)) for t in T]
    def strength(s,q):
        a,b=q['t']; f=getattr(s.sc,'seen',lambda i,t:1.); return [{i:float(f(i,a+k/FPS)) for i in s.sc.F} for k in range(round((b-a)*FPS))]
class Baked:
    """the baked movement data: camera, bodies and path points exactly as every later stage will receive them"""
    def __init__(s,B,shots): s.B=B; s.fps=B['fps']; T0=shots[0]['t'][0]; c=lambda t:int(math.ceil((t-T0)*B['fps']-1e-6)); s.G={q['id']:(c(q['t'][0]),c(q['t'][1])) for q in shots}
    def h(s,i): return s.B['h'][i]
    def shot(s,q):
        a,b=s.G[q['id']]; F=s.B['frames'][a:b]; on=q.get('on')
        if on and any(on not in f.get('diag',{}) for f in F): raise SystemExit(f"shot {q['id']}: the movement data has no path point for {on}, which the camera travels with. Bake again.")
        return len(F),[(A(f['eye']),A(f['look']),f['fov'],f['roll']) for f in F],[{w:{k:A(v) for k,v in j.items() if isinstance(v,list) and len(v)==3 and not isinstance(v[0],list)} for w,j in f['J'].items()} for f in F],[A(f['diag'][on]['root'])*A((1,0,1)) if on else A((0,0,0)) for f in F]
    def strength(s,q):
        a,b=s.G[q['id']]; return [{w:float(d.get('seen',1.)) for w,d in f.get('diag',{}).items()} for f in s.B['frames'][a:b]]
SIZE={'extreme close-up':(.62,9),'close-up':(.27,.72),'medium':(.125,.32),'over-shoulder':(.08,.3),'full':(.05,.135),'wide':(.018,.07),'extreme wide':(0,.03)}      # head height as a part of picture height
ORDER=['extreme close-up','close-up','medium','over-shoulder','full','wide','extreme wide']
def run(S,sc,goal):
    FPS=sc.fps                                                  # the frame rate of what is being measured, not a built-in one
    X=[]; add=lambda s,rule,msg,sev='FAIL':X.append((s['id'],'EXCEPTION' if sev=='FAIL' and rule in s.get('ok',{}) else sev,rule,msg+(f" | reason: {s['ok'][rule]}" if rule in s.get('ok',{}) else '')))
    M=[]
    for k,s in enumerate(S):
        a,b=s['t']; n,C,J,o=sc.shot(s); SV=sc.strength(s) if hasattr(sc,'strength') else [{}]*n; m=dict(s=s,n=n,C=C)
        for f in('beat','feel','why','compose','light'):
            if not s.get(f): add(s,'plan',f'no {f} written')
        if k and abs(S[k-1]['t'][1]-a)>1e-6: add(s,'time','gap or overlap with the shot before')
        if b-a>LIM[1]: add(s,'pacing',f'{b-a:.1f} s in one setup')
        # what the camera really does, relative to what it travels with
        E=np.array([c[0]-q for c,q in zip(C,o)]); D=np.array([(c[1]-c[0])/np.linalg.norm(c[1]-c[0]) for c in C]); d=E[-1]-E[0]; dist=np.linalg.norm(d); turn=math.degrees(math.acos(min(1,D[0]@D[-1]))); fv=C[-1][2]-C[0][2]
        along=(d@D[0])/dist if dist>1e-6 else 0; kind=[]
        if dist>.05: kind.append('dolly in' if along>.7 else 'dolly out' if along<-.7 else 'boom' if abs(d[1])>.7*dist else 'truck')
        elif turn>1: kind.append('tilt' if abs(D[-1][1]-D[0][1])>math.hypot(*(D[-1]-D[0])[[0,2]]) else 'pan')
        if abs(fv)>.5: kind.append('zoom')
        if s.get('on') and np.linalg.norm(o[-1]-o[0])>.3 and not kind: kind.append('tracking')
        real=kind[0] if kind else 'static'; m['real']=real
        if real!=s['move']: add(s,'move',f"plan says {s['move']}, the path is {real}")
        sp=np.linalg.norm(np.diff(E,axis=0),axis=1)*FPS
        if len(sp)>3:
            ac=np.abs(np.diff(sp))*FPS
            if ac.max()>22: add(s,'smooth',f'camera jerks, {ac.max():.0f} m/s2')
        m['speed']=float(sp.max()) if len(sp) else 0
        if min(c[0][1] for c in C)<.08: add(s,'ground','camera under the floor')
        # subject
        fo=s.get('focus'); m['size']=None
        if fo:
            r=[]; inside=0; seen=0
            for c,j,sv in zip(C,J,SV):
                if fo not in j: continue
                seen+=1; h=sc.h(fo); p,q=project(*c,j[fo][s.get('part','head')]); r.append(q*.135*h/H); inside+=(20<p[0]<W-20 and 10<p[1]<H-10 and q>0 and sv.get(fo,1.)>=SEEN)
            if seen<n*.95: add(s,'focus',f'{fo} is not in the scene for the whole shot')
            elif inside<seen*.92: add(s,'focus',f"{fo} {s.get('part','head')} is in the picture only {inside} of {seen} frames")
            m['size']=float(np.median(r)) if r else 0
            if s['size'] in SIZE:
                lo,hi=SIZE[s['size']]
                if not lo<=m['size']<=hi: add(s,'size',f"called {s['size']}, head fills {m['size']*100:.0f}% of the height, expected {lo*100:.0f} to {hi*100:.0f}")
            if s['size'] not in('extreme close-up','insert'):
                j=J[-1].get(fo); 
                if j: p,q=project(*C[-1],j['head']+A((0,.09*sc.h(fo),0))); (p[1]<4) and add(s,'headroom','top of the head is cut at the end of the shot')
            for x in s.get('extra',[]):
                v=sum(1 for c,j,sv in zip(C,J,SV) if x in j and sv.get(x,1.)>=SEEN and (lambda p:0<p[0]<W and 0<p[1]<H)(project(*c,j[x]['head'])[0]))
                if v<n*.4: add(s,'focus',f'{x} should be seen, is in only {v} of {n} frames')
        for w,j_ in s.get('contact',[]):
            v=sum(1 for c,j in zip(C,J) if w in j and (lambda p:0<p[0]<W and 0<p[1]<H)(project(*c,j[w][j_])[0]))
            if v<n*.6: add(s,'contact',f'{w} {j_} is out of the picture, the grip cannot be understood')
        v=C[0][1]-C[0][0]; el=math.degrees(math.asin(v[1]/np.linalg.norm(v))); real_a='high' if el<-9 else 'low' if el>1.5 else 'eye'; m['el']=el
        if real_a!=s['angle']: add(s,'angle',f"called {s['angle']}, camera looks {'down' if el<0 else 'up'} {abs(el):.0f} degrees",'FAIL' if abs(el)>12 or s['angle']!='eye' and real_a!=s['angle'] and not(s['angle']=='low' and C[0][0][1]<.75) else 'note')
        right=np.cross([0,1,0],D[0]); at=None if goal is None else A(goal)-(C[0][1]); m['side']=None if at is None else float(right@at)/np.linalg.norm(at); m['D']=D[0]; m['E']=C[0][0]; m['Eend']=C[-1][0]; m['Dend']=D[-1]; m['look']=C[0][1]
        M.append(m)
    # across cuts
    for p,m in zip([None]+M[:-1],M):
        s=m['s']
        if m['side'] is not None and m['side']<-.05: add(s,'axis','camera crossed the line of action: its anchor is now on the left of the screen')
        if p and (p['s'].get('focus'),p['s'].get('part','head'))==(s.get('focus'),s.get('part','head')) and s.get('focus') and p['size'] and m['size']:
            g=math.degrees(math.acos(max(-1,min(1,p['Dend']@m['D'])))); q=max(p['size'],m['size'])/max(1e-6,min(p['size'],m['size']))
            if g<30 and q<1.5: add(s,'jump cut',f"same subject, {g:.0f} degrees and {q:.1f}x size from shot {p['s']['id']}")
    for i in range(2,len(M)):
        q=[(x['s']['size'],x['s']['angle'],x['s']['move']) for x in M[i-2:i+1]]
        if q[0]==q[1]==q[2]: add(M[i]['s'],'repeat',f'third {q[0]} in a row')
    st=0; prev=None
    for m in M:                                                     # longest run with the same size, angle and place
        key=(m['s']['size'],m['s']['angle'],m['s']['move']); st=st+m['n'] if key==prev else m['n']; prev=key
        if st/FPS>LIM[1]: add(m['s'],'pacing',f'{st/FPS:.1f} s without a change of size, angle or movement')
    if goal is None and S: X.append((S[0]['id'],'REVIEW','axis','the plan names no line-of-action anchor (ANCHORS axis), so screen direction across cuts was not judged'))
    return X,M
def verdict(X): return 'FAIL' if any(x[1]=='FAIL' for x in X) else 'NEEDS REVIEW' if any(x[1] in('EXCEPTION','REVIEW') for x in X) else 'PASS'
def report(S,X,M,out,name,start):
    L=[f'# Shot list and camera check: {name}','',f'Verdict: **{verdict(X)}**. {len(S)} shots, {sum(m["n"] for m in M)} frames at 24 a second, average {sum(m["n"] for m in M)/len(M)/24:.2f} s per shot.','',"The check measures the camera path and framing. It does not judge taste: that needs a person watching at normal speed.",'','| Shot | Time (s) | Frames | Drawings on twos | Source | Size, angle, lens | Move, top speed | Beat | Audience feels | Composition | Why this camera | Light |','|---|---|---|---|---|---|---|---|---|---|---|---|']
    f=0
    for s,m in zip(S,M): L.append(f"| {s['id']} | {s['t'][0]-start:.2f} to {s['t'][1]-start:.2f} | {f} to {f+m['n']-1} | {math.ceil(m['n']/2)} | {s['panel']} | {s['size']}, {s['angle']}, {s['cam'][2]} deg | {s['move']}, {m['speed']:.1f} m/s | {s['beat']} | {s['feel']} | {s['compose']} | {s['why']} | {s['light']} |"); f+=m['n']
    L+=['','## Camera positions (metres: right, up, away)','| Shot | From | Looking at | To | Travels with |','|---|---|---|---|---|']+[f"| {s['id']} | {tuple(round(float(v),2) for v in m['E'])} | {tuple(round(float(v),2) for v in m['look'])} | {tuple(round(float(v),2) for v in m['Eend'])} | {s.get('on','')} |" for s,m in zip(S,M)]
    L+=['','## Findings']+([f'- {a} {b}: {c}, {d}' for a,b,c,d in X] or ['- none']); Path(out,'SHOT-LIST-AND-CAMERA-CHECK.md').write_text('\n'.join(L)+'\n')
def diagram(S,M,sc,out,anchors):
    import cv2
    Z=36; ox,oz=34,18; w,h=int(48*Z),int(32*Z); m=np.full((h,w,3),250,np.uint8); P=lambda p:(int((p[0]+ox)*Z),int(h-(p[2]+oz)*Z))
    for i in range(-34,14,2): cv2.line(m,P((i,0,-18)),P((i,0,14)),(232,232,232),1)
    for i in range(-18,14,2): cv2.line(m,P((-34,0,i)),P((14,0,i)),(232,232,232),1)
    if anchors.get('line'): a_,b_=anchors['line']; cv2.line(m,P(a_),P(b_),(120,120,230),2); cv2.putText(m,'line of action: cameras stay on one side of it',P(((a_[0]+b_[0])/2-8,0,(a_[2]+b_[2])/2+1.6)),0,.55,(90,90,220),1,16)
    if anchors.get('axis'): g_=anchors['axis']; cv2.circle(m,P(g_),20,(60,60,220),3); cv2.putText(m,'axis anchor',P((g_[0]-1.4,0,g_[2]+1.1)),0,.55,(60,60,220),1,16)
    R=np.random.default_rng(4); used=[]
    for s,k in zip(S,M):
        c=tuple(int(v) for v in R.integers(20,170,3)); a,b=P(k['E']),P(k['Eend']); d=k['D']/np.hypot(k['D'][0],k['D'][2]); f=math.radians(s['cam'][2]/2)
        for g in(-f,f): q=(d[0]*math.cos(g)-d[2]*math.sin(g),d[0]*math.sin(g)+d[2]*math.cos(g)); cv2.line(m,a,(int(a[0]+q[0]*55),int(a[1]-q[1]*55)),c,1,16)
        cv2.circle(m,a,6,c,-1,16); (abs(a[0]-b[0])+abs(a[1]-b[1])>4) and cv2.arrowedLine(m,a,b,c,2,16,0,.12)
        x,y=a[0]-22,a[1]+20
        while any(abs(x-u)<22 and abs(y-v)<17 for u,v in used): y+=18
        used.append((x,y)); cv2.putText(m,s['id'],(x,y),0,.62,c,2,16)
    cv2.putText(m,'CAMERA PATHS FROM ABOVE   dot = start, arrow = travel, thin lines = view, 1 square = 2 m',(20,34),0,.75,(40,40,40),2,16); cv2.imwrite(str(Path(out,'camera-paths.png')),m)
if __name__=='__main__':
    import json
    if len(sys.argv)<4: sys.exit('usage: python3 camera_gate.py PLAN_MODULE BAKE.json|SCENE_MODULE OUT_DIR')
    P=importlib.import_module(sys.argv[1]); sc=Baked(json.loads(Path(sys.argv[2]).read_text()),P.SHOTS) if sys.argv[2].endswith('.json') else Live(importlib.import_module(sys.argv[2])); out=sys.argv[3]; Path(out).mkdir(parents=True,exist_ok=True); anchors=getattr(P,'ANCHORS',{})
    X,M=run(P.SHOTS,sc,anchors.get('axis')); report(P.SHOTS,X,M,out,sys.argv[1],P.SHOTS[0]['t'][0]); diagram(P.SHOTS,M,sc,out,anchors)
    for a,b,c,d in X: print('NEEDS REVIEW (the plan asks for an exception)' if b=='EXCEPTION' else 'NEEDS REVIEW' if b=='REVIEW' else b,a,c,'|',d)
    bad=sum(x[1]=='FAIL' for x in X); rev=sum(x[1] in('EXCEPTION','REVIEW') for x in X); print('CAMERA GATE:','FAIL, %d faults'%bad if bad else 'NEEDS REVIEW, %d to decide'%rev if rev else 'PASS'); sys.exit(bool(bad))
