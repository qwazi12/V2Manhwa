"""Put the approved drawings together. Refuses any frame that did not pass the gate."""
# Historical production entry is retired; use signed current studio routes.
raise SystemExit('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
import sys,cv2,subprocess,numpy as np; from pathlib import Path
O=Path(__file__).resolve().parent; sys.path[:0]=[str(O.parent/'gate'),str(O)]; from lock import need_pass
FPS=24; ON=[0,7,10,14,16,18,20,22,24,26,30,36]; END=66; W,H=1280,720; SC=1.12; FX,FY=640,640   # front toe and ground in the picture
bg=cv2.imread(str(O.parent.parent/'ai-art/03-storyboard/grid-5.png')); h,w=bg.shape[:2]; bg=bg[2:int(.496*h),int(.503*w):w-2]; bg=cv2.resize(bg,(W,H),interpolation=2).astype(np.float32); bg=cv2.GaussianBlur(bg,(0,0),1.0)
D=[]
for i in range(1,13):
    f=O/f'draw-{i:02d}.png'; need_pass(f,f'fall {i:02d}',O/'gate-log'); m=cv2.imread(str(f)).astype(np.float32); b,g,r=m[...,0],m[...,1],m[...,2]
    a=1-np.clip((g-np.maximum(b,r)-20)/90,0,1); m[...,1]=np.minimum(g,np.maximum(b,r)*1.03+3); solid=(a>.9).astype(np.uint8); y=np.where(solid.any(1))[0].max()
    k=cv2.connectedComponentsWithStats(solid[y-22:y+1]); toe=min((s[0] for s in k[2][1:] if s[4]>300 and 330<s[0]<370),default=351)
    M=np.float32([[SC,0,FX-toe*SC],[0,SC,FY-y*SC]]); m=cv2.warpAffine(m*a[...,None],M,(W,H),flags=cv2.INTER_CUBIC); a=np.clip(cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_CUBIC),0,1)
    D.append((np.clip(m,0,255),a))
rng=np.random.default_rng(3); N=[cv2.resize(cv2.GaussianBlur(rng.random((90,320)).astype(np.float32),(0,0),s),(2560,720),interpolation=2) for s in(9,5)]; N=[(n-n.min())/(n.max()-n.min()) for n in N]
G=(np.linspace(0,1,H)[:,None]**2).astype(np.float32); P=rng.random((40,6)); tint=np.float32([1.10,.98,.86])
def frame(f):
    i=max(k for k,o in enumerate(ON) if o<=f); m,a=D[i]; im=bg.copy()
    s=np.zeros((H,W),np.float32); c=a[540:FY+4].max(0); cols=np.where(c>.5)[0]; low=np.where(a[FY-26:FY+2].max(0)>.5)[0]
    for x in low[::6]: cv2.ellipse(s,(int(x),FY-3),(16,5),0,0,360,.62,-1)
    if len(cols): cv2.ellipse(s,(int((cols.min()+cols.max())/2),FY-2),(int((cols.max()-cols.min())/2),11),0,0,360,.38,-1) if s.max()==0 else None
    s=cv2.GaussianBlur(s,(0,0),6); im*=1-s[...,None]
    im=im*(1-a[...,None])+m*tint*.93
    for n,v,k in((N[0],1.1,.30),(N[1],2.3,.16)): x=int(f*v)%1280; q=(np.clip(n[:,x:x+W]-.35,0,1)*k*G)[...,None]; im=im*(1-q)+np.float32([205,150,112])*q
    for t0,x0,n in((24,735,16),(26,480,12)):                         # dust when the knee, then the hand, lands
        u=(f-t0)/14
        if 0<=u<1:
            d=np.zeros((H,W),np.float32)
            for q in P[:n] if n>12 else P[20:20+n]: cv2.circle(d,(int(x0+(q[0]-.5)*150*(.4+u)),int(FY-4-q[1]*34*u)),int(5+13*u*q[2]),float(.5*(1-u)),-1)
            d=cv2.GaussianBlur(d,(0,0),7)[...,None]; im=im*(1-d)+np.float32([190,150,125])*d
    z=1+.035*min(1,f/END)+0; dy=5*np.exp(-(f-24)/3)*np.cos((f-24)*2.2) if f>=24 else 0
    return np.clip(cv2.warpAffine(im,np.float32([[z,0,(1-z)*600],[0,z,(1-z)*520+dy]]),(W,H),flags=1,borderMode=cv2.BORDER_REFLECT),0,255).astype(np.uint8)
F=[frame(f) for f in range(END)]
def out(name,fr):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{fr[0].shape[1]}x{fr[0].shape[0]}','-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(O/name)],stdin=subprocess.PIPE); [p.stdin.write(x.tobytes()) for x in fr]; p.stdin.close(); p.wait()
from grey import pic
gr=[cv2.resize(pic(ON and min(f/24,2.35)),(640,360),interpolation=3) for f in range(END)]
hold=[F[-1]]*8; out('test-shot-1.mp4',(F+hold)*3); out('test-shot-1-grey-and-final.mp4',[np.hstack([g,cv2.resize(x,(640,360),interpolation=3)]) for g,x in zip(gr,F)]*2)
cv2.imwrite(str(O/'c.png'),np.vstack([np.hstack([cv2.resize(F[k],(640,360),interpolation=3) for k in q]) for q in((0,15,19),(23,26,31),(37,50,65))]))
