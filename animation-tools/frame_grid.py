"""Usage: frame_grid.py BOARD.json OUT_PREFIX [columns]
Draws a frame grid. BOARD.json: {"title","root","frames":[{"id","shot","kind":"manhwa"|"new"|"grey"|"final","image","box":[x0,y0,x1,y1] (0-1, optional),"seconds","what","moves","note"}]}
Start times are added up from "seconds". Fails loudly on a missing image, a bad box or an empty caption. Six rows per page."""
import sys,json,cv2,textwrap,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'gate')); from lock import need_pass
B=json.loads(Path(sys.argv[1]).read_text()); pre=sys.argv[2]; N=int(sys.argv[3]) if len(sys.argv)>3 else 4; root=Path(B['root']).expanduser()
W,H,C=480,270,390; COL=dict(manhwa=(80,220,255),new=(120,235,130),grey=(190,190,190),final=(255,150,90)); t=0; cells=[]; bad=[]
for f in B['frames']:
    p=Path(f['image']).expanduser(); p=p if p.is_absolute() else root/p; m=cv2.imread(str(p))
    if m is None: bad.append(f"{f['id']}: no image {p.name}"); continue
    if f['kind']=='final': need_pass(p,f['id'],root/B['gate_log'])
    h,w=m.shape[:2]; b=f.get('box',[0,0,1,1])
    if not(0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1) or not f['what'] or not f['moves']: bad.append(f"{f['id']}: bad box or empty caption"); continue
    m=m[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)]; s=min(W/m.shape[1],H/m.shape[0]); m=cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
    c=np.full((C,W+10,3),26,np.uint8); y=(H-m.shape[0])//2; x=5+(W-m.shape[1])//2; c[y+4:y+4+m.shape[0],x:x+m.shape[1]]=m; k=COL[f['kind']]; cv2.rectangle(c,(3,2),(W+6,H+6),k,2)
    tag=f['kind'].upper(); cv2.rectangle(c,(5,4),(16+11*len(tag),24),(0,0,0),-1); cv2.putText(c,tag,(9,19),0,.5,k,1,cv2.LINE_AA)
    cv2.putText(c,f"{f['id']}   {t:05.2f}s  +{f['seconds']:.1f}s   {f['shot']}",(6,H+24),0,.46,(255,255,255),1,cv2.LINE_AA); y=H+42
    for txt,q in((f['what'],(235,235,235)),('MOVES '+f['moves'],(150,240,150)),(('FIX '+f['note']) if f.get('note') else '',(110,140,255))):
        for l in textwrap.wrap(txt,66): cv2.putText(c,l,(6,y),0,.41,q,1,cv2.LINE_AA); y+=16
    if y>C+10: bad.append(f"{f['id']}: caption too long")
    t+=f['seconds']; cells.append(c)
if bad: sys.exit('\n'.join(bad))
while len(cells)%N: cells.append(np.full((C,W+10,3),26,np.uint8))
rows=[np.hstack(cells[i:i+N]) for i in range(0,len(cells),N)]
for i in range(0,len(rows),6):
    g=np.vstack(rows[i:i+6]); T=np.full((46,g.shape[1],3),26,np.uint8); cv2.putText(T,f"{B['title']}   {t:.1f}s   page {i//6+1}",(10,31),0,.8,(255,255,255),2,cv2.LINE_AA); cv2.imwrite(f'{pre}-{i//6+1}.png',np.vstack([T,g]))
print(len(B['frames']),'frames,',round(t,1),'seconds,',sum(f['kind']=='new' for f in B['frames']),'new,',sum(f['kind']=='manhwa' for f in B['frames']),'manhwa')
