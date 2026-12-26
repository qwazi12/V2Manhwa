"""Story sheet from the finished film: for every shot the manhwa panel it comes from (yellow) or NEW (green), three film frames in order, timing, what moves, and each gate's verdict.
story_sheet.py OUT_PREFIX"""
import sys,os,json,cv2,numpy as np; from pathlib import Path
sys.path.insert(0,'../grey3d'); from shots34 import SHOTS
P=Path(os.environ['MANHWA_PROJECT'])/'crops'
cap=cv2.VideoCapture('film-silent.mp4'); T0=10.2; CW,CH=400,225
def fr(t): cap.set(cv2.CAP_PROP_POS_FRAMES,int(round((t-T0)*24))); ok,m=cap.read(); return cv2.resize(m,(CW,CH),interpolation=cv2.INTER_AREA)
def box(m,c): return cv2.copyMakeBorder(m,5,5,5,5,cv2.BORDER_CONSTANT,value=c)
def J(p): return json.loads(p.read_text()) if p.exists() else None
def wrap(s,n):
    o=[''];
    for w in s.split(): o.append(w) if len(o[-1])+len(w)>n else o.__setitem__(-1,(o[-1]+' '+w).strip())
    return o
COL={'PASS':(60,170,60),'FAIL':(50,50,230),'REVIEW':(0,170,230),'NEEDS REVIEW':(0,170,230),'-':(150,150,150)}
rows=[]
for s in SHOTS:
    i=s['id']; a,b=s['t']; pan=s.get('panel','new'); f=P/f"page{pan[:3]}_panel_{pan[4:]}.png"
    if pan!='new' and f.exists():
        m=cv2.imread(str(f)); h,w=m.shape[:2]; k=min(CW/w,CH/h); m=cv2.resize(m,(int(w*k),int(h*k)),interpolation=cv2.INTER_AREA); c=np.full((CH,CW,3),20,np.uint8); y,x=(CH-m.shape[0])//2,(CW-m.shape[1])//2; c[y:y+m.shape[0],x:x+m.shape[1]]=m; L=box(c,(0,215,255)); tag='MANHWA '+pan
    else: c=np.full((CH,CW,3),40,np.uint8); cv2.putText(c,'NEW: fills the gap',(60,120),0,.8,(120,230,120),2,16); L=box(c,(80,200,80)); tag='NEW'
    cells=[L]+[box(fr(a+(b-a)*u),(80,200,80)) for u in(.08,.5,.92)]
    q=J(Path(f'gate/seq/{i}.json')); sh=J(Path(f'gate/shots/{i}.json')); bl=J(Path(f'../ch34/blocking/{i}.json')) or []
    vs=(q or {}).get('verdict','-'); vb='FAIL' if any(r['verdict']=='FAIL' for r in bl) else 'NEEDS REVIEW' if any(r['verdict']!='PASS' for r in bl) else 'PASS' if bl else '-'
    side=np.full((CH+10,560,3),250,np.uint8); cv2.putText(side,f"{i}  {a-T0:.1f}-{b-T0:.1f}s  ({b-a:.1f}s)  {tag}",(8,22),0,.6,(0,0,0),2,16)
    y=44
    for l in wrap(s['beat'],58)[:2]: cv2.putText(side,l,(8,y),0,.45,(0,0,0),1,16); y+=17
    for l in wrap('MOVES: '+str(s.get('move','')),62)[:1]: cv2.putText(side,l,(8,y),0,.42,(90,60,0),1,16); y+=18
    for name,v in(('sequence',vs),('blocking',vb)): cv2.rectangle(side,(8,y-12),(22,y+2),COL.get(v,COL['-']),-1); cv2.putText(side,f'{name}: {v}',(28,y),0,.45,(0,0,0),1,16); y+=18
    d=[x for x in (q or {}).get('defects',[]) if x['severity']!='minor'][:2]
    for x in d:
        for l in wrap(f"{x['from_frame']}-{x['to_frame']} {x['subject']}: {x['defect']}",74)[:2]: cv2.putText(side,l,(8,y),0,.36,(40,40,200),1,16); y+=14
    rows.append(np.hstack(cells+[side]))
W_=rows[0].shape[1]; n=(len(rows)+1)//2
for pg in range(2):
    R=rows[pg*n:(pg+1)*n]; head=np.full((50,W_,3),26,np.uint8); cv2.putText(head,f"Chapter 34 sample, review cut 2   story sheet page {pg+1}   yellow = manhwa panel, green = our frames   verdicts from the sequence and blocking gates",(10,32),0,.62,(255,255,255),1,16)
    cv2.imwrite(f'{sys.argv[1]}-{pg+1}.jpg',np.vstack([head]+R),[cv2.IMWRITE_JPEG_QUALITY,88])
