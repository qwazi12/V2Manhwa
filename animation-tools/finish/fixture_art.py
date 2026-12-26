"""FIXTURE DRAWINGS for the synthetic control: made-up pictures drawn by code over the joints of a guide pack, to prove the chain from
guides to video without any real art. They follow the layer contract of the pack (one actor a file, 1280 x 720 RGBA, named by film frame).
  python3 finish/fixture_art.py GUIDES_DIR OUT_DIR [--ones]
A fixture is never a drawing of the film. Everything made from one is a draft."""
import sys,json; from pathlib import Path
import numpy as np, cv2
COL=dict(hero=(60,60,220),younghoon=(200,120,40),topknot=(60,170,60),ponytail=(170,60,170),spiky=(40,170,200),fourth=(120,120,120),fifth=(90,60,30))
BONES=(('hip','neck',26),('neck','head',12),('Lsh','Rsh',14),('Lsh','Lelbow',11),('Lelbow','Lhand',9),('Rsh','Relbow',11),('Relbow','Rhand',9),('Lhip','Lknee',15),('Lknee','Lankle',12),('Rhip','Rknee',15),('Rknee','Rankle',12))
def figure(P,col,W,H,only=None,scale=1.0):
    a=np.zeros((H,W,4),np.uint8); k=max(.35,scale)
    for p,q,w in BONES:
        if only and not (p.startswith(only) and q.startswith(only) and ('hand' in q or 'elbow' in q)): continue
        if p in P and q in P: cv2.line(a,(int(P[p][0]),int(P[p][1])),(int(P[q][0]),int(P[q][1])),(*col,255),max(2,int(w*k)),cv2.LINE_AA)
    if not only and 'head' in P: cv2.circle(a,(int(P['head'][0]),int(P['head'][1])),max(3,int(15*k)),(min(col[0]+60,255),min(col[1]+60,255),min(col[2]+60,255),255),-1,cv2.LINE_AA)
    a[a[...,3]<255,3]=0; a[a[...,3]==0]=0; return a      # hard edge: fully opaque or fully clear
def tinted(guide_picture,col):
    """the actor's own guide picture as a flat coloured cut-out: exactly where the guide shows the figure, shaded by the guide's grey"""
    g=cv2.imread(str(guide_picture)); m=g.min(axis=2)<235; a=np.zeros((*g.shape[:2],4),np.uint8); k=(g.mean(axis=2)/255.0)[...,None]; a[...,:3]=np.clip(np.array(col,float)*(.45+.75*k),0,255).astype(np.uint8); a[...,3]=255; a[~m]=0; return a
def put(p,a): p.parent.mkdir(parents=True,exist_ok=True); cv2.imwrite(str(p),a,[cv2.IMWRITE_PNG_COMPRESSION,3])
def build(guides,out,ones=False):
    G=Path(guides); M=json.loads((G/'guides.json').read_text()); W,H=M['canvas']; out=Path(out); n=0
    if out.exists() and any(out.iterdir()): raise SystemExit(f'{out} is not empty')
    for s in M['shots']:
        want=set(r['n'] for r in s['frame_list']) if ones else set(s['proposed_drawings']['frames']); first={}; prev={}
        for r in s['frame_list']:
            for w in r['in_picture']:
                P=r['joints_px'][w]; new=w not in first; first.setdefault(w,r['n'])
                if not (r['n'] in want or new): continue                 # an actor's first frame in the picture always gets a drawing
                sc=(abs(P['head'][1]-P['hip'][1])/150) if 'head' in P and 'hip' in P else 1; a=tinted(G/r['files']['actors'][w],COL.get(w,(128,128,128)))
                if not a[...,3].any(): first.pop(w,None) if new else None; continue      # nothing of them is in the canvas yet
                if w in prev and np.array_equal(prev[w],a): continue                          # the same picture again is a hold, not a new drawing
                prev[w]=a; put(out/s['id']/w/f"{w}-{r['n']:04d}.png",a); n+=1
                if w=='younghoon' and 'neck' in P and 'hip' in P:
                    b=np.zeros((H,W,4),np.uint8); c=((P['neck'][0]+P['hip'][0])/2,(P['neck'][1]+P['hip'][1])/2); cv2.circle(b,(int(c[0]+((r['n']*7)%5)),int(c[1])),max(3,int(7*sc)),(20,20,170,255),-1); put(out/s['id']/'younghoon-injury'/f"younghoon-injury-{r['n']:04d}.png",b); n+=1
            for o in r['limb_in_front']:
                if r['n'] in want or (o['actor'],o['limb']) not in first:
                    first[(o['actor'],o['limb'])]=r['n']; P=r['joints_px'][o['actor']]; sc=(abs(P['head'][1]-P['hip'][1])/150) if 'head' in P and 'hip' in P else 1; a=figure(P,COL.get(o['actor'],(128,128,128)),W,H,only=o['limb'][0],scale=sc)
                    if a[...,3].any(): put(out/s['id']/f"{o['actor']}-over"/f"{o['actor']}-over-{r['n']:04d}.png",a); n+=1
        g=cv2.imread(str(G/s['bg']['guide'])); g=cv2.resize(g,(g.shape[1]*2,g.shape[0]*2),interpolation=cv2.INTER_CUBIC); g=cv2.addWeighted(g,.8,np.full_like(g,(120,90,60)),.2,0); put(out/s['id']/'bg'/'bg.png',g); n+=1
    (out/'FIXTURE.txt').write_text('Made-up pictures drawn by code (finish/fixture_art.py). Not art, not the film.\n'); return n
if __name__=='__main__':
    A=[a for a in sys.argv[1:] if a!='--ones']
    if len(A)!=2: print(__doc__.split('\n')[3]); sys.exit(2)
    print(build(A[0],A[1],'--ones' in sys.argv),'fixture pictures written')
