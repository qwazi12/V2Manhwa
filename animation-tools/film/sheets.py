"""sheets.py guide NAME... | draw NAME... : one sheet = six moments of one movement, drawn as the real characters over the checked poses, then cut into cells.
Every cell remembers its window in the 1280x720 frame, so the drawing goes back exactly where the rig stood."""
if __name__=='__main__':
    raise SystemExit('RETIRED LEGACY MEDIA CLI: use the signed current studio route')
import sys,json,cv2,subprocess,os,math,numpy as np; from pathlib import Path
O=Path(__file__).resolve().parent; G=O.parent/'grey3d'; sys.path[:0]=[str(O.parent/'gate'),str(G)]; import cam as CAM
from common import ask; from jobs import JOBS,LOOK,FACTS
B=json.load(open(G/'bake.json')); W,H=1280,720; CW,CH=720,600
def proj(F,p): return CAM.project(np.array(F['eye']),np.array(F['look']),F['fov'],F.get('roll',0),p)
from shots34 import SHOTS
def fi(t):
    """nearest frame to t inside the same shot, never across the cut"""
    n=CAM.shot(SHOTS,t)['id']; return min((k for k,f in enumerate(B['frames']) if f['n'].split()[0]==n),key=lambda k:abs(B['frames'][k]['t']-t))
def fr(j,t):
    F=dict(B['frames'][fi(t)]); d=np.array(j.get('shift',(0,0,0)))                 # shift: draw someone at the picture edge from straight in front, so nothing is cut off
    F['eye']=(np.array(F['eye'])+d).tolist(); F['look']=(np.array(F['look'])+d).tolist(); return F
def pts(F,who): return np.array([proj(F,p)[0] for i in who for k,p in F['J'][i].items() if k in('head','Lhand','Rhand','Lankle','Rankle','Lknee','Rknee','Lelbow','Relbow','hip')])
def anchor(F,who): return np.mean([proj(F,F['J'][i]['hip'])[0] for i in who],0)
def windows(j):
    """same size window for all six cells. follow=True: it travels with the figure (a cycle). Otherwise it is fixed in the picture."""
    Fs=[fr(j,t) for t in j['t']]; w=j['who']; P=[pts(F,w) for F in Fs]; m=proj(Fs[0],Fs[0]['J'][w[0]]['hip'])[1]*j.get('pad',.38)
    if j.get('follow'): A=[anchor(F,w) for F in Fs]; R=np.vstack([p-a for p,a in zip(P,A)])
    else: A=[np.zeros(2)]*6; R=np.clip(np.vstack(P),[-30,-30],[W+30,H+30])
    x0,y0=R.min(0)-m; x1,y1=R.max(0)+m
    if not j.get('follow') : x0,y0=max(x0,-60),max(y0,-60); x1,y1=min(x1,W+60),min(y1,H+60)
    w_,h_=x1-x0,y1-y0; s=max(w_/CW,h_/CH); cx,cy=(x0+x1)/2,(y0+y1)/2
    return [[float(a[0]+cx-CW*s/2),float(a[1]+cy-CH*s/2),float(CW*s),float(CH*s)] for a in A]
def save(n,ws,cams=None):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    j=JOBS[n]; q=[]
    for i,(w,t) in enumerate(zip(ws,j['t'])):
        F=fr(j,t); F.update((cams or {})); q.append(dict(win=w,t=t,anchor=[float(v) for v in anchor(F,j['who'])],k=float(np.mean([proj(F,F['J'][x]['hip'])[1] for x in j['who']]))))
    json.dump(q,open(O/'guides'/f'{n}.json','w'))
def guide(names):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    L=[]
    for n in names:
        j=JOBS[n]
        for i,t in enumerate(j['t']): L.append(dict(frame=fr(j,t),who=j['who'],out=str(O/'guides'/f'{n}-{i+1}.jpg')))
    json.dump(L,open(O/'guides/list.json','w')); r=subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender','-b','--factory-startup','-P','render.py','--',str(O/'guides'),str(O/'guides/list.json')],cwd=G,capture_output=True,text=True); assert 'Error' not in r.stdout+r.stderr,(r.stdout+r.stderr)[-1500:]
    for n in names:
        S=np.full((CH*2,CW*3,3),255,np.uint8); ws=windows(JOBS[n])
        for i,(x,y,w,h) in enumerate(ws): m=cv2.imread(str(O/'guides'/f'{n}-{i+1}.jpg')); s=CW/w; c=cv2.warpAffine(m,np.float32([[s,0,-x*s],[0,s,-y*s]]),(CW,CH),flags=cv2.INTER_CUBIC,borderValue=(255,255,255)); r_,q=divmod(i,3); S[r_*CH:(r_+1)*CH,q*CW:(q+1)*CW]=c
        for q in(1,2): S[:,q*CW-1:q*CW+1]=200
        S[CH-1:CH+1]=200; cv2.imwrite(str(O/'guides'/f'{n}.png'),S); save(n,ws)
HANDS="Build every hand the same way: palm as a wedge, thumb from the wrist side of the palm, then four fingers fanning from the knuckle line, each with its own tip and three joints. A hand pressed on stone shows four separate fingertips and the thumb apart, on the side toward the other hand. A fist shows four knuckles in an arc with the thumb folded across. A gripping hand curls all fingers round what it holds, and the cloth creases under them."
FACES=dict(fear='brows raised and drawn together, inner ends up, eyes wide with white above the iris, lips stretched back',surprise='brows high and curved, eyes wide, jaw dropped, no tension',anger='brows down and together, hard stare, lids tight, teeth or pressed lips',pain='brows down and together, eyes squeezed, cheeks raised, mouth pulled wide',sadness='inner brows up, upper lids heavy, mouth corners down',horror='brows raised and drawn together, eyes wide, upper lip raised, mouth corners down')      # after the owner's expression chart
def draw(n,fix=None):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    j=JOBS[n]; refs=[O/'guides'/f'{n}.png']+[O/'refs'/f'{r}.png' for r in j['refs']]+[O/'sheets'/f'{r}.png' for r in j.get('like',[])]
    if j.get('handref'): refs=refs+[O/'refs/hand_bones.png']
    if fix: refs=[O/'sheets'/f'{n}.png']+refs[:4]+([O/'refs/hand_bones.png'] if j.get('handref') and O/'refs/hand_bones.png' not in refs[:4] else [])[:max(0,1)]
    names=' '.join(f"Image {i+2+bool(fix)} is {t}." for i,t in enumerate(j['reft'])); g='Image 2' if fix else 'Image 1'
    p=f"""Use your built-in image generation tool to make ONE picture and save it as {n}.png in this folder, 2160x1200. At most two tries; keep the better one. Do not install or browse.
{"Image 1 is the current sheet. Edit it: "+fix+" Change nothing else." if fix else ""}
{g} is a pose guide made with grey dummies: six moments of one movement, 3 across and 2 down, in reading order. {names}
{"" if fix else "Draw the real comic characters over the dummies, one moment per cell, in EXACTLY the guide's poses, positions in the cell, sizes, facing and camera angle. The six drawings will be played one after another as animation, so face, clothes, line and proportions must be identical in all six."}
WHO: {' '.join(LOOK[w] for w in j['who'])}
ACTION: {j['act']}
RULES
- Style: exactly the original comic art: sharp thin dark ink line, hard-edged cel shading in two or three tones, {j.get('light','cold blue night light')}.
- The dummies have no clothes or hands: you draw them. {FACTS} {HANDS}{' FACE: '+j['feel']+': '+FACES[j['feel']]+'.' if j.get('feel') else ''}
- Ignore the dummies' ball joints, bald cap and nose peg: the peg only shows where the face points. A dummy braid shows which way hair is pulled, not its length.
- Background is one flat pure green (0,255,0) everywhere. No ground, shadow, dust, speed lines, glow, borders, text or numbers. Where a figure is cut by the edge of a cell in the guide, cut it there too."""
    (O/'work'/f'{n}.png').unlink(missing_ok=True); ask(O/'work',n,None,p,refs,draw=True); m=cv2.imread(str(O/'work'/f'{n}.png')); assert m is not None,n; print(n,m.shape); m=cv2.resize(m,(CW*3,CH*2),interpolation=cv2.INTER_CUBIC); cv2.imwrite(str(O/'sheets'/f'{n}.png'),m)
    for i in range(6): r,q=divmod(i,3); cv2.imwrite(str(O/'cells'/f'{n}-{i+1}.png'),m[r*CH:(r+1)*CH,q*CW:(q+1)*CW])
if __name__=='__main__':
    if sys.argv[1]=='guide': guide(sys.argv[2:] or list(JOBS))
    else:
        from concurrent.futures import ThreadPoolExecutor
        import time
        def one(n):
            for _ in range(240):
                if all((O/'sheets'/f'{x}.png').exists() for x in JOBS[n].get('like',[])): break
                time.sleep(10)
            try: draw(n)
            except Exception as x: print('FAILED',n,str(x)[:200],flush=True)
        list(ThreadPoolExecutor(5).map(one,sys.argv[2:]))
