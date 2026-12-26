"""Compare each drawing with its rig pose: size, place, and whether the planted front foot stays put."""
import cv2,numpy as np,sys; from pathlib import Path
O=Path(__file__).resolve().parent; sys.path.insert(0,str(O)); bad=0
def mask(m,green): 
    if green: b,g,r=[m[...,i].astype(int) for i in range(3)]; return ((g-np.maximum(b,r))<60).astype(np.uint8)
    q=(abs(m.astype(int)-235).max(2)>25).astype(np.uint8); h=q.sum(1); q[h>q.shape[1]*.9]=0; return q
def foot(k):   # left edge of the front shoe, in the 45 lowest rows
    y=np.where(k.any(1))[0].max(); c=np.where(k[y-22:y+1].sum(0)>3)[0]; n,l,s,_=cv2.connectedComponentsWithStats(k[y-22:y+1]); p=[(s[i][0],s[i][2]) for i in range(1,n) if s[i][4]>300]; return y,p
g=[cv2.imread(str(O/f'guide-{x}.png')) for x in 'AB']; res=[]
for i in range(12):
    G=g[i//6]; h,w=G.shape[0]//2,G.shape[1]//3; r,c=divmod(i%6,3); a=mask(G[r*h:(r+1)*h,c*w:(c+1)*w],0); f=O/f'draw-{i+1:02d}.png'
    if not f.exists(): continue
    m=cv2.resize(cv2.imread(str(f)),(w,h)); b=mask(m,1); ya,pa=foot(a); yb,pb=foot(b); top=lambda k:np.where(k.any(1))[0].min(); iou=(a&b).sum()/(a|b).sum(); head=lambda k:np.where(k[top(k):top(k)+45].any(0))[0].mean()
    print(f'{i+1:02d} overlap {iou:.2f}  head top {top(b)-top(a):+d}  head x {head(b)-head(a):+.0f}  ground {yb-ya:+d}  low parts rig {pa} drawing {pb}')
