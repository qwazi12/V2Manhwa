"""Chapter planning sheet: every shot of the plan in order. Manhwa panel (yellow) or NEW gap drawing (green), start time, length, what we see, MOVES, and where the shot stands.
plan_sheet.py PLAN_FILE OUT_PREFIX   (needs MANHWA_PROJECT for the panel pictures)"""
import sys,os,cv2,importlib.util,textwrap,numpy as np; from pathlib import Path
sp=importlib.util.spec_from_file_location('plan',sys.argv[1]); M=importlib.util.module_from_spec(sp); sp.loader.exec_module(M); R=M.rows(); out=sys.argv[2]
P=Path(os.environ['MANHWA_PROJECT'])/'crops'; W,RH,TW=1800,132,150; Y,G,K=(0,215,255),(90,200,90),(40,40,40); F=cv2.FONT_HERSHEY_SIMPLEX
def thumb(r):
    c=np.full((RH-12,TW,3),245,np.uint8); k=r['panel'].split(',')[0].strip(); new=k.lower()=='new'
    if new: c[:]=(225,245,225); cv2.putText(c,'NEW',(38,52),F,.9,(40,130,40),2); cv2.putText(c,'fills a gap',(22,84),F,.5,(40,130,40),1)
    else:
        m=cv2.imread(str(P/f'page{k[:3]}_panel_{k[4:]}.png'))
        if m is not None:
            s=min(TW/m.shape[1],(RH-12)/m.shape[0]); m=cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); y=(RH-12-m.shape[0])//2; x=(TW-m.shape[1])//2; c[y:y+m.shape[0],x:x+m.shape[1]]=m
    return cv2.copyMakeBorder(c,6,6,6,6,cv2.BORDER_CONSTANT,value=G if new else Y)
def put(m,t,x,y,s=.55,c=K,b=1,w=70):
    for i,l in enumerate(textwrap.wrap(t,w)[:3]): cv2.putText(m,l,(x,y+i*int(34*s+4)),F,s,c,b,cv2.LINE_AA)
def row(r):
    m=np.full((RH+8,W,3),255,np.uint8); m[4:4+RH,8:8+TW+12]=thumb(r); x=TW+40
    put(m,r['id'],x,34,.85,b=2); put(m,r['panel'],x,62,.5,(110,110,110)); put(m,f"{int(r['t0']//60)}:{r['t0']%60:04.1f}  {r['sec']:.1f}s",x,92,.55)
    put(m,r['what'],x+150,34,.6,w=62); r['moves'] and put(m,'MOVES: '+r['moves'],x+150,104,.5,(150,70,20),w=74)
    st=r['state']; col=(30,150,30) if 'PASS' in st else (40,40,210) if 'FAIL' in st else (0,120,220) if 'review' in st else (120,120,120); put(m,st,W-330,34,.55,col,2,w=28); cv2.line(m,(0,RH+7),(W,RH+7),(210,210,210),1); return m
pages=[]; cur=[]; seq=None
for r in R:
    if r['seq']!=seq:
        seq=r['seq']; n=[s for s in M.SEQ if s[0]==seq][0]; q=[x for x in R if x['seq']==seq]; h=np.full((54,W,3),50,np.uint8); put(h,f"SEQUENCE {n[0]}: {n[1]}   ({n[2]}, {len(q)} shots, {sum(x['sec'] for x in q):.1f} s)",14,36,.8,(255,255,255),2,w=120); cur.append(h)
    cur.append(row(r))
    if sum(c.shape[0] for c in cur)>3300: pages.append(cur); cur=[]
if cur: pages.append(cur)
tot=sum(r['sec'] for r in R); new=sum(r['panel'].lower()=='new' for r in R)
for i,pg in enumerate(pages):
    t=np.full((70,W,3),255,np.uint8); put(t,f"Chapter 34 plan, sheet {i+1} of {len(pages)}: {len(R)} shots, {int(tot//60)} min {tot%60:.0f} s. Yellow = staged from a manhwa panel ({len(R)-new}). Green = new drawing that fills a gap ({new}).",14,42,.62,b=2,w=170)
    cv2.imwrite(f'{out}-{i+1}.jpg',np.vstack([t]+pg),[1,86]); print(f'{out}-{i+1}.jpg')
