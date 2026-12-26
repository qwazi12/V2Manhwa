"""comp.py [every Nth] : puts the drawings into the world. Layers, back to front: painted plate (re-projected for camera moves), storm, cast shadows, characters, flying stones, dust, haze, light, streaks, subtitles.
Every position comes from the checked rig and the world physics. python3 comp.py -> film-silent.mp4 ; python3 comp.py look 12 -> contact sheet"""
import sys,json,cv2,math,subprocess,numpy as np; from pathlib import Path
import sheets as S; import cam as CAM; from shots34 import SHOTS; from PIL import Image,ImageDraw,ImageFont
O=S.O; B=S.B; J=S.JOBS; W,H=1280,720; N=len(B['frames']); PC=json.load(open(O/'plates/cams.json')); rng=np.random.default_rng(5)
CYC={'A_all':.466,'B_hero':.48,'B_ponytail':.465,'B_spiky':.47,'B_fourth':.459,'B_topknot':.454}
BOIL={'F_pair':4,'F_rest':3,'F_topknot':4,'E_rest':3,'G_hand':3}                    # held poses: hair and cloth keep whipping, frames per drawing
STEP={'H_hero1':([0,1,0,1,2,1,2,3,2,3,4,3,4,5,4,5],3.3)}
ORDER=dict(A=['A_all'],B=['B_topknot','B_fourth','B_hero','B_spiky','B_ponytail'],D=['D_pair','D_rest'],E=['E_rest','E_pair1','E_pair2'],F=['F_topknot','F_rest','F_pair'],L=['L_rest','L_pair'],N=['N_rest','N_hero'],O=['O_yh','O_hero'])
def names(s): return ORDER.get(s) or [n for n in J if n[0]==s]
_c={}
def cell(n,i):
    if (n,i) not in _c:
        m=cv2.imread(str(O/'cells'/f'{n}-{i+1}.png')).astype(np.float32); b,g,r=m[...,0],m[...,1],m[...,2]; a=1-np.clip((g-np.maximum(b,r)-24)/80,0,1); a=cv2.GaussianBlur(a,(0,0),.6); a=np.clip((a-.12)/.8,0,1); m[...,1]=np.minimum(g,np.maximum(b,r)*1.02+2); q=(a>.5).astype(np.uint8); k,l,st,_=cv2.connectedComponentsWithStats(q)
        for z in range(1,k):
            if st[z,4]<30: a[l==z]=0
        _c[n,i]=(m*a[...,None],a)
    return _c[n,i]
WJ={}
def sheet_at(n,t):
    """which drawing, and where the figure is now"""
    j=J[n]; T=j['t']
    if n in CYC: return int((((t-T[0])/CYC[n])%1)*6)%6
    if n in BOIL: s0=CAM.shot(SHOTS,T[0]+1e-3)['t'][0]; q=int((t-s0)*24/BOIL[n])%10; return q if q<6 else 10-q
    if n in STEP: q,f=STEP[n]; s0=CAM.shot(SHOTS,T[0])['t'][0]; return q[min(len(q)-1,int((t-s0)*24/f))]
    return min(5,max([0]+[i for i,x in enumerate(T) if x<=t+.02]))      # U: the sixth drawing falls further than the next shot begins
def place(n,i,F,t):
    if n not in WJ: WJ[n]=json.load(open(O/'guides'/f'{n}.json'))
    w=WJ[n][i]; j=J[n]; 
    if n in CYC or j.get('follow'): G=F
    else: G=dict(F); G['J']=B['frames'][S.fi(j['t'][i])]['J']                                                          # pose holds, only the camera moves
    a=S.anchor(G,j['who']); k=float(np.mean([S.proj(G,G['J'][x]['hip'])[1] for x in j['who']])); s=k/w['k']; x,y,ww,hh=w['win']; return np.float32([[ww/720*s,0,a[0]+(x-w['anchor'][0])*s],[0,hh/600*s,a[1]+(y-w['anchor'][1])*s]]),s
SH={s['id']:s for s in SHOTS}
def camera(t,sid): e,l,f,r=CAM.path(SH[sid],t,S_root); return np.array(e),np.array(l),f,r
def S_root(i,t):
    k=(t-10.2)*24; a=int(max(0,min(N-1,math.floor(k)))); b=min(N-1,a+1); u=k-a; return np.array(B['frames'][a]['J'][i]['hip'])*(1-u)+np.array(B['frames'][b]['J'][i]['hip'])*u
def basis(e,l): f=l-e; f=f/np.linalg.norm(f); r=np.cross([0,1,0],f); r/=np.linalg.norm(r); return r,np.cross(f,r),f
XX,YY=np.meshgrid(np.arange(W),np.arange(H)); XX=XX.astype(np.float32); YY=YY.astype(np.float32)
_p={}
def plate(n,e,l,fov,roll):
    if n not in _p: _p[n]=cv2.imread(str(O/'plates'/f'{n}.png'))
    m=_p[n]; c=PC[n]; E=np.array(c['eye']); r,u,f=basis(E,np.array(c['look'])); K=m.shape[1]/2/math.tan(math.radians(c['fov'])/2); R,U,Fw=basis(e,l); k=W/2/math.tan(math.radians(fov)/2); a=-math.radians(roll); x=XX-W/2; y=YY-H/2; x,y=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
    D=R[None,None]*(x/k)[...,None]+U[None,None]*(-y/k)[...,None]+Fw[None,None]; g=D[...,1]<-1e-3; tg=np.where(g,-e[1]/np.minimum(D[...,1],-1e-3),1e9); zb=np.where(D[...,2]>1e-3,(19.5-e[2])/np.maximum(D[...,2],1e-3),1e9); t_=np.minimum(np.minimum(tg,zb),4000.); P=e[None,None]+D*t_[...,None]
    def pr(P): q=P-E; z=np.maximum(q@f,.05); return m.shape[1]/2+K*(q@r)/z,m.shape[0]/2-K*(q@u)/z,q@f
    mx,my,z=pr(P); gr=tg<zb
    for st in((4,-4,8,-8,12,-12,16,-16) if n in 'AB' else ()):                                                                                 # slabs are on a 2 m grid, so ground outside the painting repeats on the seams
        o=gr&((mx<2)|(mx>m.shape[1]-3)|(my>m.shape[0]-3)|(z<.3))
        if o.sum()<50: break
        a2,b2,z2=pr(P+np.array([st,0,0])); ok=o&(a2>=2)&(a2<=m.shape[1]-3)&(b2<=m.shape[0]-3)&(z2>.3); mx=np.where(ok,a2,mx); my=np.where(ok,b2,my); z=np.where(ok,z2,z)
    return cv2.remap(m,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
FXI={n:cv2.imread(str(O/'fx'/f'{n}.png')).astype(np.float32) for n in('fx_storm','fx_beam','fx_boom','fx_dust')}
def screen(im,l): return 255-(255-im)*(255-np.clip(l,0,255))/255
def fxcell(n,i): r,q=divmod(i,3); c=FXI[n][r*600:(r+1)*600,q*720:(q+1)*720].copy(); return np.maximum(c-10,0)*1.04
def put(im,c,px,at,scale,gain=1.,over=False,edge=cv2.BORDER_CONSTANT):
    """at: picture point; px: matching point in the cell (fractions)"""
    M=np.float32([[scale,0,at[0]-px[0]*720*scale],[0,scale,at[1]-px[1]*600*scale]]); l=cv2.warpAffine(c,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=edge)
    if over: a=np.clip(l.max(2,keepdims=True)/255*gain,0,1); return im*(1-a)+l*a*.92
    return screen(im,l*gain)
def pj(F,p): return S.proj(F,p)
def noise(sig,seed): r=np.random.default_rng(seed).random((180,320)).astype(np.float32); r=np.tile(r,(1,3)); r=cv2.GaussianBlur(r,(0,0),sig)[:,320:640]; r=(r-r.min())/(r.max()-r.min()); r=cv2.resize(r,(W,H),interpolation=cv2.INTER_CUBIC); return np.tile(r,(1,2))
N1,N2=noise(16,1),noise(8,2); GRAD=(np.linspace(0,1,H)[:,None]**1.4).astype(np.float32)
def haze(im,t,col,amt,v=60,low=True): 
    for n,k,a in((N1,1.,.62),(N2,1.8,.38)): x=int(t*v*k)%W; q=np.clip(n[:,x:x+W]-.3,0,1)*amt*a*1.6; q=q*(GRAD*.8+.2 if low else 1); im=im*(1-q[...,None])+np.float32(col)*q[...,None]
    return im
STK=rng.random((90,6))
def streaks(im,t,col,n,ang=0,v=2600,gain=.6,dark=False,th=2):
    l=np.zeros((H,W),np.float32); f=int(t*24+1e-6)//2
    R=np.random.default_rng(1000+f); a=math.radians(ang)
    for _ in range(n): x,y=R.random()*W*1.2-W*.1,R.random()*H; L=60+R.random()**2*420; cv2.line(l,(int(x),int(y)),(int(x+L*math.cos(a)),int(y+L*math.sin(a))),float(.3+.7*R.random()),1+int(R.random()*th),16)
    l=cv2.GaussianBlur(l,(0,0),.8)[...,None]*gain; return im*(1-l) if dark else screen(im,l*np.float32(col))
def stones(im,F,red):
    for i,(x,y,z,r) in F['st'].items():
        if y<.13: continue                                                                               # at rest: the painted rubble takes over
        p,k=pj(F,(x,y,z)); 
        if k<=0 or not(-40<p[0]<W+40 and -40<p[1]<H+40): continue
        s=max(B['stones'][i][:2])*k*.75; 
        if s<1.2: continue
        R=np.random.default_rng(sum(map(ord,i))); an=np.sort(R.random(6))*6.283+math.radians(r); rd=s*(.55+.45*R.random(6)); q=np.array([[p[0]+d*math.cos(a),p[1]+d*.7*math.sin(a)] for a,d in zip(an,rd)],np.int32); cv2.fillPoly(im,[q],(44,34,32),16); cv2.polylines(im,[q],True,(70,60,170) if red else (170,130,95),1,16)
    return im
def shadows(im,F,who,red,g=.6):
    s=np.zeros((H,W),np.float32)
    for i in who:
        if i not in F['J']: continue
        for k in('Lankle','Rankle','Lknee','Rknee','Lhand','Rhand','hip','neck'):
            p=np.array(F['J'][i][k]); h=p[1]; 
            if h>1.6: continue
            for d in(0,.35,.7) if red else (0,):
                q,z=pj(F,(p[0]-d*(.4+h),0.0,p[2])); 
                if z>0: rr=(.12+.12*h+(.10 if k in('hip','neck') else 0))*z; w_=(.55 if h<.2 else .22)*(1-.8*d); o=np.zeros_like(s) if False else None; cv2.ellipse(s,(int(q[0]),int(q[1])),(max(1,int(rr*1.5)),max(1,int(rr*.38))),0,0,360,float(max(w_,.0)),-1) if s[int(np.clip(q[1],0,H-1)),int(np.clip(q[0],0,W-1))]<w_ else None
    k=max(2.,pj(F,F['J'][who[0]]['hip'])[1]*.03) if who[0] in F['J'] else 4; return im*(1-cv2.GaussianBlur(s,(0,0),k)[...,None]*g)
TINT={**{k:(.93,.90,1.03) for k in 'ADEFG'},'B':(.98,.93,1.0),'C':(.93,.88,1.0),'H':(1,1,1),'L':(1.0,.9,1.12),**{k:(1.10,.92,.78) for k in 'NOPQRSTUVW'}}
def chars(im,F,t,sid,red):
    L=[]
    for n in names(sid):
        if n in('E_pair1',) and t>=J['E_pair2']['t'][0]: continue
        if n[-1]=='2' and n[:-1]+'1' in J and t<J[n]['t'][0]: continue
        if n[-1]=='1' and n[:-1]+'2' in J and t>=J[n[:-1]+'2']['t'][0]: continue
        if n=='O_yh' and t<28.22: continue
        L.append(n)
    G=B['frames'][S.fi(math.floor((t-10.2)*12+1e-6)/12+10.2)] if False else F
    if sid not in 'CHPRST': im=shadows(im,F,[w for n in L for w in J[n]['who']],red)
    for n in L:
        i=sheet_at(n,t); M,s=place(n,i,G,t); m,a=cell(n,i)
        if sid in 'CGHPRSTW': z=1.12 if sid=='C' else 1.06; M=M*z; M[0,2]+=W*.38*(1-z); M[1,2]+=H*(.2 if sid=='C' else .42)*(1-z)                                    # figures cut by the frame run past its edge, so no cut line can show
        if n=='H_hero2': M=M*.9; M[0,2]+=W*.1; M[1,2]+=H*.1
        if n=='G_hand': u_=np.clip((t-17.35)/.6,0,1); M[0,2]+=70*u_*u_*(3-2*u_)                                                    # the whole hold slips toward the storm
        if n=='O_yh': M[0,2]+=165                                                                                               # clear of the hero's shoulder
        fl=cv2.INTER_AREA if M[0,0]<.7 else cv2.INTER_CUBIC; m=np.clip(cv2.warpAffine(m,M,(W,H),flags=fl),0,255); a=np.clip(cv2.warpAffine(a,M,(W,H),flags=fl),0,1)[...,None]
        m=m*np.float32(TINT.get(sid,(1,1,1))); 
        if n=='O_yh' or sid=='Q': k=(.62 if n=='O_yh' else .5*(1-(t-29.8)/2.2)); m=m*(1-k)+np.float32([205,165,130])*a*k                                 # deep in the haze, clearer as he comes
        if red and sid!='H':                                                                                                # light from the storm: catches the edges that face it
            e=np.clip(a[...,0]-np.roll(a[...,0],-3,1),0,1)*a[...,0]; m=m+np.float32([40,40,235])*cv2.GaussianBlur(e,(0,0),1.1)[...,None]*.42
        im=im*(1-a)+np.clip(m,0,255)
    return im
SUB=[(18.35,20.25,'"Damn it! If this keeps up, everyone will be drawn in!"'),(28.95,29.8,'"Who is it?"'),(31.7,32.4,'"Younghoon...!"'),(32.5,34.2,'"I\'m sure that I killed Makli Hwangshin..."'),(37.7,39.6,'"His wounds are severe."')]
FT=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
def subs(im,t):
    for a,b,x in SUB:
        if a<=t<b: p=Image.fromarray(im[...,::-1]); d=ImageDraw.Draw(p); w=d.textlength(x,font=FT); d.text(((W-w)/2,H-62),x,font=FT,fill=(255,255,255),stroke_width=3,stroke_fill=(8,8,14)); im=np.array(p)[...,::-1].copy()
    return im
VX=(9,0,5)
def storm(im,F,t,gain):
    p,k=pj(F,VX); 
    if k<=0: return im
    s=14.5*k/720; i=int(t*24+1e-6)//2%6; g=cv2.GaussianBlur(fxcell('fx_storm',i),(0,0),18); im=put(im,g,(.5,.97),p,s,gain*.9); return put(im,fxcell('fx_storm',i),(.5,.97),p,s,gain)
def abstract(t,left,right,mid=.5):
    x=np.clip((XX/W-mid)*2.2+.5,0,1)[...,None]; x=x*x*(3-2*x); return np.float32(left)*(1-x)+np.float32(right)*x
BN=np.random.default_rng(8).random((H,W)).astype(np.float32); BN=np.tile(BN,(1,3)); BN=cv2.GaussianBlur(cv2.GaussianBlur(BN,(0,0),sigmaX=150,sigmaY=1.6),(0,0),sigmaX=1,sigmaY=1.2)[:,W:2*W]; BN=np.clip((BN-BN.mean())/BN.std()*.22+.5,0,1)   # wraps round, so there is no seam
def band(t): return np.roll(BN,(int(t*24)//2*173)%W,1)                                                                     # long speed bands, as in panel 006_001
TL=[(4-22*a,3.6+1.6*b,14+4*c,-2-7*d,3+6*e_,-1-4*f_,g) for a,b,c,d,e_,f_,g in np.random.default_rng(21).random((110,7))]
def tiles(im,F,t):
    im=np.clip(im,0,255).astype(np.float32).copy()
    for n,(x,y,z,vx,vy,vz,g) in enumerate(TL):
        u=t-21.72-math.hypot(x-9,z-5)/38                                                                            # each piece lets go when the shock front reaches it
        if u<0: continue
                                                                                  # roof tiles and beams, free fall
        P=(x+vx*u,y+vy*u-4.9*u*u,z+vz*u*.5)
        if P[1]<.05: continue
        p,k=pj(F,P)
        if k<=0: continue
        L,b=((.34,.24) if n%11 else (1.3,.14)); a=g*6+u*(4+7*g); f=abs(math.cos(a*1.3))*.7+.3; q=cv2.boxPoints(((float(p[0]),float(p[1])),(max(2.,L*k),max(1.5,b*k*f)),math.degrees(a))).astype(np.int32); cv2.fillPoly(im,[q],(62,44,48) if n%11 else (44,40,96),16); cv2.line(im,tuple(int(v) for v in q[0]),tuple(int(v) for v in q[1]),(225,170,255),1,16)
    return im
FLK=np.random.default_rng(77).random((46,4))
def dust(im,F,at,t0,t,w=2.6,gain=.9):
    u=(t-t0)/.62
    if not 0<=u<1: return im
    p,k=pj(F,at); return put(im,fxcell('fx_dust',int(u*6)),(.5,.8),p,w*k/720,gain,over=True) if k>0 else im
def frame(n):
    F=B['frames'][n]; t=F['t']; s=CAM.shot(SHOTS,t); sid=s['id']; e,l,f,r=np.array(F['eye']),np.array(F['look']),F['fov'],F['roll']; red=sid in 'ABCDEFGH'
    if sid=='H' and t>20.25: q=B['frames'][S.fi(20.25)]; F=dict(F,eye=q['eye'],look=q['look'],fov=q['fov'],roll=q['roll'])                 # the push-in ends before the light arrives
    if sid in 'AB':                                                                                                       # half-frame shutter: the ground blurs along the real travel
        im=0
        for q in(0,.17,.33,.5): c=camera(t+q/24,sid); im=im+plate(sid,*c)/4
    elif sid=='C': im=cv2.GaussianBlur(plate('D',e+np.array([-4,0,0]),l,f,r),(0,0),6)*.8
    elif sid=='H':
        k=np.clip((t-20.3)/.35,0,1); im=abstract(t,(np.float32([105,58,34])*(1-k)+np.float32([235,160,96])*k),np.float32([120,96,214])*(1-.35*k),.52); b=band(t); im=im*(.62+.6*b[...,None]); im=streaks(im,t,(1,1,1),90,2,gain=.7,dark=True,th=4); im=streaks(im,t+.04,(235,195,255),70,2,gain=.8,th=3); im=cv2.GaussianBlur(im.astype(np.float32),(9,1),0)
    elif sid=='P': im=haze(abstract(t,(70,42,26),(190,128,78),.6),t,(225,170,125),.5,26,False)
    elif sid=='R': im=haze(abstract(t,(60,36,24),(150,98,60),.6),t,(200,150,110),.35,40,False); im=streaks(im,t,(1,1,1),26,0,gain=.35,dark=True)
    else:
        if sid=='K': PC.setdefault('K1',PC['K'])
        im=plate('K1' if sid=='K' else sid,e,l,f,r)                                                       # before the blast nothing lies on the ground
    if sid=='K' and t>21.72 and (O/'plates/K2.png').exists():
        PC.setdefault('K2',PC['K']); p,k=pj(F,VX); u=np.clip((np.hypot(XX-p[0],(YY-p[1])*1.5)<(t-21.72)*38*k*.9).astype(np.float32),0,1); u=cv2.GaussianBlur(u,(0,0),14)[...,None]; im=im*(1-u)+plate('K2',e,l,f,r)*u
    if sid=='A': im=storm(im,F,t,.95)
    if sid=='D': im=storm(im,F,t,1.)
    if sid=='J': im=storm(im,F,t,.85)
    if sid=='M': im=storm(im,F,t,.5*max(0,1-(t-24)/.7)**1.5)
    if sid=='K':                                                                                     # one blast: it opens at the size the flash hid and only grows
        im=storm(im,F,t,max(0,1-(t-21.6)/.35)); p,k=pj(F,VX); u=float(np.clip((t-21.6)/1.4,0,1)); uq=math.floor((t-21.6)*12+1e-6)/12/1.4; ph=min(3.999,uq**.85*4.3); i=int(ph); w_=ph-i; w_=w_*w_*(3-2*w_); sc=1.6+1.15*u**.7; c=fxcell('fx_boom',i+1)*(1-w_)+fxcell('fx_boom',i+2)*w_; a_=.05*math.sin(uq*9); c=cv2.warpAffine(c,cv2.getRotationMatrix2D((396,360),math.degrees(a_),1+.04*w_),(720,600)); k_=int(uq*12*1.4); gx,gy=np.meshgrid(np.arange(720,dtype=np.float32),np.arange(600,dtype=np.float32)); nx=cv2.resize(N1[60:660,(k_*97)%500:(k_*97)%500+720],(720,600)); ny=cv2.resize(N2[40:640,(k_*61)%500:(k_*61)%500+720],(720,600)); c=cv2.remap(c,gx+(nx-.5)*46*u-(gx-396)*.05*w_,gy+(ny-.5)*46*u-(gy-360)*.05*w_,cv2.INTER_LINEAR)      # the cloud edges keep rolling      # each drawing melts into the next, on twos
        gl=np.exp(-(((XX-p[0])/(420+500*u))**2+((YY-p[1]+60)/(260+300*u))**2))[...,None]*np.float32([190,120,255])*(.95*(1-u)**.6+.15); im=screen(im*(1+.55*(1-u)),gl)
        R=3+(t-21.6)*30; q=[pj(F,(9+R*math.cos(a_),.05,5+R*.999*math.sin(a_))) for a_ in np.linspace(0,6.283,72)]                              # the shock runs out along the ground and lifts the dust
        if all(z>0 for _,z in q) and u<.75: l_=np.zeros((H,W),np.float32); cv2.polylines(l_,[np.int32([x for x,_ in q])],True,1.,max(2,int(9*(1-u))),16); l_=cv2.GaussianBlur(l_,(0,0),5+14*u)[...,None]*(1-u/.75)*2.2; im=im*(1-.5*np.clip(l_,0,1))+np.float32([225,190,215])*np.clip(l_,0,1)*.5
        im=tiles(im,F,t); im=put(im,cv2.GaussianBlur(c,(0,0),10),(.55,.6),(p[0],p[1]-20),sc,.7); im=put(im,c,(.55,.6),(p[0],p[1]-20),sc)
        if u>.45: im=haze(im,t,(150,120,150),.5*(u-.45)/.55,-160)
    if sid in 'EFG': im=haze(im,t,(58,44,150),.42,-420)
    if sid=='L': im=im*(1+.9*max(0,1-(t-23)/.5)); im=screen(im,np.clip((XX/W-.35),0,1)[...,None]*np.float32([190,140,255])*1.3*max(0,1-(t-23)/.8))
    if sid=='M': im=haze(im,t,(190,140,105),.55,45)
    if sid=='C': im=stones(im.astype(np.float32).copy(),F,red)                                                              # behind him, never across the face
    if sid not in 'JKM': im=chars(im,F,t,sid,red)
    if sid not in 'CHKPRTW': im=stones(im.astype(np.float32).copy(),F,red)
    if sid=='J':
        p,k=pj(F,(9,0,5)); p=(p[0]-78,p[1]); u=(t-20.9)*24; pool=np.exp(-(((XX-p[0])/(2.6*k))**2+((YY-p[1]-.12*k)/(.55*k))**2)*1.6)[...,None]; im=screen(im,pool*np.float32([20,14,190])*(.9 if u<4 else .4)); g=np.clip((u-3)/8,0,1); fl_=np.exp(-(((XX-p[0])/(3+9*g)/k)**2+((YY-p[1])/(1+2.6*g)/k)**2))[...,None]*np.clip((YY-p[1]+.5*k)/(.9*k),0,1)[...,None]; im=im*(1+1.6*fl_*(u>3)) + fl_*np.float32([210,165,110])*(.75 if u>3 else 0)      # the beam lights the stone it hits
        u=(t-20.9)*24; T=[2,4,6,8,11,14]; i=[q for q,x in enumerate(T) if x<=u]
        if i: p,k=pj(F,(9,.05,5)); p=(p[0]-78,p[1]); i=i[-1]; im=im*(.75 if i<2 else .6); im=put(im,cv2.GaussianBlur(fxcell('fx_beam',i),(0,0),12),(.655,.715),p,1.95,.6,edge=cv2.BORDER_REPLICATE); im=put(im,fxcell('fx_beam',i),(.655,.715),p,1.95,edge=cv2.BORDER_REPLICATE)
    if sid=='D': [dust_ for dust_ in ()]; im=dust(im,F,F['J']['hero']['Rhand'],13.86,t,2.0,.55); im=dust(im,F,F['J']['ponytail']['Rhand'],13.9,t,1.8,.5); im=dust(im,F,F['J']['spiky']['Rhand'],13.88,t,1.8,.5)
    if sid=='L': im=dust(im,F,F['J']['ponytail']['hip'][:1]+[0]+F['J']['ponytail']['hip'][2:],23.72,t,3.4); im=dust(im,F,F['J']['spiky']['hip'][:1]+[0]+F['J']['spiky']['hip'][2:],23.76,t,3.0)
    if sid in 'ABDEF': im=streaks(im,t,(70,70,255),7 if sid in'AB' else 16,{'A':-14,'D':-3}.get(sid,1),gain=.5); im=streaks(im,t+.05,(1,1,1),10,{'A':-14}.get(sid,1),gain=.4,dark=True)
    if sid in 'NOQSUVW': im=haze(im,t,(200,150,112),{'N':.42,'O':.34,'Q':.42,'S':.3,'U':.34,'V':.32,'W':.34}[sid],38)
    if sid=='Q':
        q=float(np.clip((31.0-t)/1.2,0,1)); im=haze(im,t,(215,175,140),.95*q,70,False) if q>0 else im
        for x,y,z,a in FLK: X=(x*W*1.1+z*55*(t-29.8)+9*math.sin(t*2+a*6))%(W*1.1); Y=(y*H+z*26*(t-29.8)+6*math.sin(t*1.7+a*9))%H; cv2.circle(im:=np.ascontiguousarray(im,dtype=np.float32),(int(X),int(Y)),int(1+1.8*z),(120,84,58),-1,16)
    if sid=='W': im=im+np.clip(YY/H-.7,0,1)[...,None]*np.float32([60,10,70])*1.4
    fl=0
    if 21.42<=t<21.72: fl=max(0,1-abs(t-21.6)/.14)
    if 23.0<=t<23.12: fl=.8*(1-(t-23)/.12)
    if fl: im=im*(1-fl)+np.float32([255,244,250])*fl
    sh=5*max(0,1-(t-21)/.5) if 21<=t<21.5 else 9*max(0,1-(t-21.75)/1.1) if 21.75<=t<23 else 8*max(0,1-(t-23)/.6) if 23<=t<23.6 else 0
    if sh: im=cv2.warpAffine(np.clip(im,0,255).astype(np.float32),np.float32([[1.02,0,-12.8+sh*math.sin(n*2.1)],[0,1.02,-7.2+sh*math.cos(n*2.9)]]),(W,H),borderMode=cv2.BORDER_REFLECT)
    return subs(np.clip(im,0,255).astype(np.uint8),t)
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='look':
        pick=[n for n in range(3,N,int(sys.argv[2]))] if sys.argv[2].isdigit() else [n for n in range(N) if B['frames'][n]['n'][0] in sys.argv[2]][::int(sys.argv[3])]; I=[]
        for n in pick:
            try: m=cv2.resize(frame(n),(480,270),interpolation=3)
            except Exception as x: m=np.zeros((270,480,3),np.uint8); cv2.putText(m,str(x)[-60:],(4,140),0,.4,(255,255,255),1)
            cv2.putText(m,f"{B['frames'][n]['n'].split()[0]} {B['frames'][n]['t']:.2f}",(5,16),0,.5,(0,255,255),1,16); I.append(m)
        while len(I)%4: I.append(I[0]*0)
        cv2.imwrite(str(O/'look.jpg'),np.vstack([np.hstack(I[k:k+4]) for k in range(0,len(I),4)]))
    else:
        # RELEASE GUARD (studio/manifest.py). --release: every sheet and the movement data must be registered, unchanged and passed, or nothing is written.
        # --draft: for diagnosis only; every frame is marked DRAFT, the file is named so, and it is recorded as never releasable.
        sys.path.insert(0,str(O.parent/'studio')); import check as CK; from manifest import guard
        mode='release' if '--release' in sys.argv else 'draft' if '--draft' in sys.argv else None; M=CK.open_manifest()
        ids=['bake']+['sheet:'+n for n in J]; P=guard(M,ids,CK.POLICY,mode); out=O/('film-silent.mp4' if mode=='release' else 'film-draft.mp4')
        if P: print(f'DRAFT: {len(P)} problems in the inputs; this file can never be released')
        from multiprocessing import Pool
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-crf','15','-preset','slow','-pix_fmt','yuv420p',str(out)],stdin=subprocess.PIPE)
        with Pool(6) as q:
            for m in q.imap(frame,range(N),4):
                if mode=='draft': cv2.putText(m,'DRAFT - NOT APPROVED',(20,H-24),0,.9,(0,0,0),5,16); cv2.putText(m,'DRAFT - NOT APPROVED',(20,H-24),0,.9,(0,220,255),2,16)
                p.stdin.write(m.tobytes())
        p.stdin.close(); p.wait(); print(N,'frames'); M.register('film' if mode=='release' else 'film-draft','film',out.name,parents=[i for i in ids if i in M.d['artifacts'] and M.file(i).exists()],frames=[0,N],draft=(mode=='draft'))
