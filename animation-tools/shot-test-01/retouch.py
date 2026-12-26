"""Colour-only repair: darken the pale left forearm wrap to match the right one; drop loose scraps. No shapes change."""
import cv2,numpy as np
C=[(152,155),(486,153),(820,155),(1152,165),(1486,168),(1814,175),(157,558),(495,575),(836,590),(1170,597),(1502,597),(1834,600)]
for i,(x,y) in enumerate(C):
    m=cv2.imread(f'v2/draw-{i+1:02d}.png'); X=int((x*1.56)%520+120); Y=int(y*1.56-(560 if i>5 else 0)+40); H=cv2.cvtColor(m,cv2.COLOR_BGR2HSV)
    k=np.zeros(m.shape[:2],np.uint8); b=(slice(Y-50,Y+22),slice(X-2,X+68)); k[b]=((H[...,1]<62)&(H[...,2]>72))[b]
    k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)); n,l,s,_=cv2.connectedComponentsWithStats(k); 
    if n>1: k=(l==1+np.argmax(s[1:,4])).astype(np.uint8)
    a=cv2.GaussianBlur(k.astype(np.float32),(0,0),.6)[...,None]; d=m.astype(np.float32); g=d.mean(2,keepdims=True); dark=np.concatenate([g*.46+14,g*.42+8,g*.42+8],2); m=(d*(1-a)+dark*a).astype(np.uint8)
    b_,g_,r_=[m[...,q].astype(int) for q in range(3)]; f=((g_-np.maximum(b_,r_))<60).astype(np.uint8); n,l,s,_=cv2.connectedComponentsWithStats(f,connectivity=8); big=1+np.argmax(s[1:,4]); m[(f==1)&(l!=big)]=(0,255,0); print(i+1,int(k.sum()),'wrap px,',int(s[1:,4].sum()-s[big,4]),'loose px removed'); cv2.imwrite(f'draw-{i+1:02d}.png',m)
I=[cv2.imread(f'draw-{i:02d}.png') for i in range(1,13)]
cv2.imwrite('look.png',np.vstack([np.hstack([q[40:600,130:630] for q in I[k:k+4]]) for k in(0,4,8)]))
