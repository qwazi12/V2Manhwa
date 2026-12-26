"""Test shot 1 inside the world: wind, light, shadow, dust and leftovers all come from ch34-courtyard.json. Layers saved separately. Locked: every drawing must have passed its gate, and the world must pass its own."""
import sys,json,cv2,subprocess,shutil,numpy as np; from pathlib import Path
O=Path(__file__).resolve().parent; sys.path[:0]=[str(O.parent/'gate'),str(O.parent/'world')]; from lock import need_pass; from qa import check; from engine import *
d=json.loads((O.parent/'world/ch34-courtyard.json').read_text()); b,W=check(d); assert not b,b
FPS=24; ON=[0,7,10,14,16,18,20,22,24,26,30,36]; END=74; T0=35.25; w,h=1280,720; SC=1.12; FX,FY=640,640; P0=W.at('younghoon',T0)['p']; PX=1.80*0+SC*270      # pixels per metre at his feet
air=[i for i,e in W.ent.items() if e['kind']=='debris' and not W.at(i,T0)['rest'] and W.at(i,T0)['loose']]; red=[l['id'] for l,k in W.lights(T0) if l['colour'][0]>200 and l['colour'][2]<100]; print('world at',T0,'s: in the air',len(air),'| red lights alive',red)
bg=cv2.imread(str(O.parent.parent/'ai-art/03-storyboard/grid-5.png')); H_,W_=bg.shape[:2]; bg=cv2.resize(bg[2:int(.496*H_),int(.503*W_):W_-2],(w,h),interpolation=2)
if not air:                                                      # nothing flies: take painted flying stones out of the plate
    g=cv2.cvtColor(bg,cv2.COLOR_BGR2GRAY); dark=cv2.morphologyEx(g,cv2.MORPH_BLACKHAT,cv2.getStructuringElement(2,(41,41))); k=(dark>26).astype(np.uint8); k[:, :880]=0; k[430:]=0; k[:150]=0; k=cv2.dilate(k,np.ones((7,7),np.uint8)); bg=cv2.inpaint(bg,k,5,cv2.INPAINT_TELEA)
if not red:                                                      # the glow is dead: its light leaves the stones
    q=bg.astype(int); r=((q[...,2]-q[...,0])>-18).astype(np.uint8); r[:330]=0; r=cv2.dilate(r,np.ones((13,13),np.uint8)); r[:, :560]=0; bg=cv2.inpaint(bg,r,5,cv2.INPAINT_TELEA)
bg=cv2.GaussianBlur(bg.astype(np.float32),(0,0),1.0); LY=O/'layers'; shutil.rmtree(LY,ignore_errors=True); LY.mkdir(); cv2.imwrite(str(LY/'1-background.png'),bg)
D=[]
for i in range(1,13):
    f=O/f'draw-{i:02d}.png'; need_pass(f,f'fall {i:02d}',O/'gate-log'); m=cv2.imread(str(f)).astype(np.float32); B,G,R=m[...,0],m[...,1],m[...,2]; a=1-np.clip((G-np.maximum(B,R)-20)/90,0,1); m[...,1]=np.minimum(G,np.maximum(B,R)*1.03+3); so=(a>.9).astype(np.uint8); y=np.where(so.any(1))[0].max(); k=cv2.connectedComponentsWithStats(so[y-22:y+1]); toe=min((s[0] for s in k[2][1:] if s[4]>300 and 330<s[0]<370),default=351)
    M=np.float32([[SC,0,FX-toe*SC],[0,SC,FY-y*SC]]); m=cv2.warpAffine(m*a[...,None],M,(w,h),flags=2); a=np.clip(cv2.warpAffine(a,M,(w,h),flags=2),0,1)
    L=W.light_at(P0+V(0,1.3,0),T0)[0]; tint=np.array(L[0]['colour'][::-1],float)/np.mean(L[0]['colour']); hx=(L[2]@Camera(d['shots'][6],T0).r); x=np.arange(w); c=np.average(x,weights=a.sum(0)+1e-6); side=1+.10*np.clip((c-x)/170,-1,1)*(1 if hx<0 else -1); m=np.clip(m*(.55+.45*tint)*side[None,:,None],0,255)
    s=W.shadow(P0,1.,T0); sv=(s[0]-P0) if s else V(.5,0,0); hy=(FY-np.where((a>.5).any(1))[0].min()); sh=cv2.warpAffine(a,np.float32([[1,-sv[0]*.75,sv[0]*.75*FY],[0,-.13,FY*1.13-3]]),(w,h)); sh[FY+30:]=0; sh=cv2.GaussianBlur(sh,(0,0),5)*.42
    low=np.where(a[FY-24:FY+2].max(0)>.5)[0]; ct=np.zeros((h,w),np.float32); [cv2.ellipse(ct,(int(q),FY-2),(13,4),0,0,360,.6,-1) for q in low[::6]]; sh=np.maximum(sh,cv2.GaussianBlur(ct,(0,0),4)); D.append((m,a,sh)); cv2.imwrite(str(LY/f'3-character-{i:02d}.png'),np.dstack([np.clip(m/np.maximum(a,.02)[...,None],0,255),a*255]).astype(np.uint8)); cv2.imwrite(str(LY/f'2-shadow-{i:02d}.png'),(sh*255).astype(np.uint8))
rng=np.random.default_rng(3); N=[cv2.resize(cv2.GaussianBlur(np.tile(rng.random((90,160)).astype(np.float32),(1,3)),(0,0),s)[:,160:320],(1280,720),interpolation=2) for s in(9,5)]; N=[np.tile((n-n.min())/(n.max()-n.min()),(1,2)) for n in N]; GR=(np.linspace(0,1,h)[:,None]**2).astype(np.float32); drift=0; hz=[]
for f in range(END+8): v=W.field(P0+V(0,.5,0),T0+f/24); drift+=v[0]*.62*PX/24*.35; hz.append(drift)                 # haze travels with the world's wind
LAND=[(24,FX+118,16,.52),(26,FX-165,11,.35)]; PT=rng.random((40,6))
def dust(f):
    o=np.zeros((h,w),np.float32)
    for t0,x0,n,s in LAND:
        u=(f-t0)/24
        if 0<=u<.75:
            for q in PT[:n]: an=q[0]*6.28; wv=W.field(P0,T0+f/24)[0]; px=x0+(math.cos(an)*s*q[3]*(1-math.exp(-4*u))+wv*u*u*.35)*PX; py=FY-4-(.16*q[1]*(1-math.exp(-5*u)))*PX; cv2.circle(o,(int(px),int(py)),int(5+15*u**.5*(.5+q[2])),float(.42*(1-u/.75)),-1)
    return cv2.GaussianBlur(o,(0,0),7)
def frame(f):
    i=max(k for k,o in enumerate(ON) if o<=f); m,a,s=D[i]; im=bg*(1-s[...,None]); im=im*(1-a[...,None])+m
    for n,v,k in((N[0],1.,.32),(N[1],1.9,.17)): x=int(-hz[f]*v)%1280; q=(np.clip(n[:,x:x+w]-.35,0,1)*k*GR)[...,None]; im=im*(1-q)+np.float32([205,150,112])*q
    q=dust(f)[...,None]; im=im*(1-q)+np.float32([190,150,125])*q; z=1+.03*f/END; dy=4*np.exp(-(f-24)/3)*np.cos((f-24)*2.2) if f>=24 else 0
    return np.clip(cv2.warpAffine(im,np.float32([[z,0,(1-z)*600],[0,z,(1-z)*520+dy]]),(w,h),borderMode=cv2.BORDER_REFLECT),0,255).astype(np.uint8)
F=[frame(f) for f in range(END)]
def out(n,fr):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(O/n)],stdin=subprocess.PIPE); [p.stdin.write(x.tobytes()) for x in fr]; p.stdin.close(); p.wait()
out('test-shot-1b-in-world.mp4',F*3); uniq=len({x.tobytes() for x in F}); print(len(F),'frames at 24 a second,',uniq,'different,',len(ON),'character drawings'); cam=Camera(d['shots'][6],T0+1); print('world size check: drawn %.0f px per metre, world camera %.0f'%(PX,cam.k/cam.pt(W.at('younghoon',T0+1)['p'])[2]))
cv2.imwrite(str(O/'c.png'),np.vstack([np.hstack([cv2.resize(F[k],(960,540),interpolation=3) for k in q]) for q in((0,23),(27,60))]))
