"""Jointed grey figures. Every joint of every person at any moment, from a path (where they are) and pose keys (what the body does).
World: x screen right, y up, z away. Yaw 0 faces +x, 180 faces -x, -90 faces the viewer. Pose numbers are parts of body height."""
import math, bisect, numpy as np
V=lambda *a:np.array(a,float); UP=V(0,1,0)
THIGH,SHIN,TORSO,UPPER,FORE,ANK=.245,.245,.30,.172,.157,.04
import json,pathlib; RUN=json.loads(pathlib.Path(__file__).with_name('run_table.json').read_text())
def ease(u): u=min(1,max(0,u)); return u*u*(3-2*u)
def fr(a): a=math.radians(a); f=V(math.cos(a),0,math.sin(a)); return f,V(f[2],0,-f[0])          # forward, right
def angmix(a,b,u): return a+((b-a+180)%360-180)*u if abs(b-a)<=180 else a+(b-a)*u
def lerp(K,t,smooth=False):
    if t<=K[0][0]: return V(*K[0][1:])
    for a,b in zip(K,K[1:]):
        if t<=b[0]: u=(t-a[0])/(b[0]-a[0]); u=ease(u) if smooth else u; return V(*a[1:])+(V(*b[1:])-V(*a[1:]))*u
    return V(*K[-1][1:])
POLE2=.42   # sine of 25 degrees: within this of the hint's own line, the second hint takes over smoothly
def ik(a,b,l1,l2,hint,floor=None,hint2=None):
    """Middle joint between a and b, bent toward hint. BOTH BONES KEEP THEIR LENGTH, always: when the target is too far or too near, the end
    moves to where the limb can reach, and no joint is moved after the solve.
    floor: the middle joint is kept at or above this height INSIDE the solve, by turning the bend about the line a-b by the least angle that
    clears it. If no direction clears it, the joint is put at its highest and `short` says by how much it is still under: the caller must then
    raise the root and solve again (Figure.at does).
    WHEN THE QUESTION HAS NO ANSWER the solve still returns a whole limb and says so in `pole`, it never returns a broken one:
      pole 1: the hint lies along the limb (parallel, antiparallel, nearly so, or no direction at all), so it says nothing about which way to
              bend. The bend is taken toward the first of up, x, z that is clearly not along the limb. Deterministic, and arbitrary: a reviewer
              should look at it.
      pole 2: the two ends are in one place, so the limb has no direction either. It is taken to hang straight down.
    hint2: a second direction, well away from the first. A limb that swings THROUGH the line of its hint would have its bend flip from one
    side to the other in an instant there (the hint stops saying anything, then says the opposite). With hint2, inside 25 degrees of that
    line the bend turns smoothly toward hint2 instead, so the bend direction is a continuous function of where the limb points. Outside
    25 degrees the answer is exactly the answer without it. Still a function of one frame alone: nothing is remembered between frames.
    Returns the middle joint, the reachable end, how far the end is from the target (too far OR too near), the turn in degrees, short, pole."""
    d=b-a; n=float(np.linalg.norm(d)); hi=(l1+l2)*.999; n2=min(max(n,abs(l1-l2)+1e-4),hi); pole=0
    if n>1e-9: e=d/n
    else: e=-UP; pole=2
    end=b if n2==n else a+e*n2; over=float(np.linalg.norm(b-end))
    c=(l1*l1+n2*n2-l2*l2)/(2*n2); h=math.sqrt(max(0,l1*l1-c*c)); q=hint-e*(hint@e); qn=float(np.linalg.norm(q)); C=a+e*c; turn=0.; short=0.; ref=max(float(np.linalg.norm(hint)),1e-300)
    if hint2 is not None and qn<POLE2*ref:
        u=1-qn/(POLE2*ref); h2=hint2/float(np.linalg.norm(hint2)); q=q/ref+(h2-e*(h2@e))*(u*u*(3-2*u)*POLE2); qn=float(np.linalg.norm(q)); ref=POLE2
    if not qn>1e-6*ref:
        for ax in(UP,V(1,0,0),V(0,0,1)):
            q=ax-e*(ax@e); qn=float(np.linalg.norm(q))
            if qn>.5: break
        pole=max(pole,1)
    q=q/qn; q=q-e*(q@e); q=q/float(np.linalg.norm(q))       # squared up to the limb a second time: a long pole nearly along the limb leaves rounding error in the first
    if floor is not None and h>1e-9:
        k=(floor-C[1])/h
        if k>q[1]:                                                  # the plain bend would put the joint under the floor
            v=np.cross(e,q); R=math.hypot(q[1],v[1]); ph=math.atan2(v[1],q[1])
            if k>=R: th=ph; short=(k-R)*h                           # no direction clears it
            else: w=math.acos(max(-1.,min(1.,k/R))); th=ph-w if ph>0 else ph+w      # the edge of the clear arc nearest the plain bend
            q=q*math.cos(th)+v*math.sin(th); turn=math.degrees(th)
    return C+q*h,end,over,turn,short,pole
AMAX=7.0   # m/s^2: about the most a shoe on stone can give a body (the blocking gate's figure too)
class GroundPath:
    """Where a body is on the ground at any moment. Keys are [t,x,z] or [t,x,z,opt]: straight lines at steady speed between keys, as authored.
    A BODY CANNOT CHANGE VELOCITY IN AN INSTANT, so every change of velocity at a key is spread evenly over |dv|/a seconds centred on the key
    (a parabolic blend): a = AMAX unless the key says otherwise. Away from a key's blend the path and its timing are exactly the authored ones.
    opt, per key: a number = the acceleration available at that key (more than AMAX only where the plan authors a force that adds to it);
    'sharp' = the velocity really does change at once there (a blow the plan authors as an impulse). The first key is sharp unless it says
    otherwise (the body is already moving when the scene opens); at the last key the body comes to rest over its blend.
    Two neighbouring keys share the stretch between them: if their blends would overlap, both are shortened in proportion. A blend shortened
    that way is sharper than a, and the blocking gate will say so if it is too sharp."""
    def __init__(s,K,a=AMAX):
        n=len(K); s.opt=[(K[i][3] if len(K[i])>3 else ('sharp' if i==0 else a)) for i in range(n)]; s.t=[float(k[0]) for k in K]; s.p=[V(k[1],k[2]) for k in K]; z=V(0,0); s.v=[z]+[(s.p[i+1]-s.p[i])/max(s.t[i+1]-s.t[i],1e-9) for i in range(n-1)]+[z]; s.h=[0.]*n   # v[i]: velocity into key i; v[i+1]: out of it
        for i in range(n):
            o=K[i][3] if len(K[i])>3 else ('sharp' if i==0 else a)
            if o=='sharp' or n<2: continue
            s.h[i]=float(np.linalg.norm(s.v[i+1]-s.v[i]))/float(o)/2
        for i in range(n-1):
            d=s.t[i+1]-s.t[i]; w=s.h[i]+s.h[i+1]
            if w>d: s.h[i]*=d/w; s.h[i+1]*=d/w
        if n: s.h[0]=min(s.h[0],9e9)
    def report(s):
        """per key, exactly (not sampled at frames): the change of velocity there, the acceleration its blend really uses (None where the velocity changes at once), and the acceleration the key was allowed"""
        R=[]
        for i in range(len(s.t)):
            dv=float(np.linalg.norm(s.v[i+1]-s.v[i])); sharp=s.opt[i]=='sharp' or len(s.t)<2
            R.append(dict(t=round(s.t[i],4),half=round(float(s.h[i]),4),dv=round(dv,4),accel=None if sharp or s.h[i]<=0 else round(dv/(2*s.h[i]),3),allowed=None if sharp else float(s.opt[i]),sharp=bool(sharp),first=i==0,dir=[round(float(x),4) for x in (s.v[i+1]-s.v[i])]))
        return R
    def at(s,t):
        i=min(max(bisect.bisect_right(s.t,t)-1,0),len(s.t)-1)
        for c in(i,i+1):
            if c<len(s.t) and s.h[c]>0 and abs(t-s.t[c])<s.h[c]: h=s.h[c]; u=t-(s.t[c]-h); return s.p[c]-s.v[c]*h+s.v[c]*u+(s.v[c+1]-s.v[c])*u*u/(4*h)
        if t<=s.t[0]: return s.p[0]+s.v[0]*(t-s.t[0])
        return s.p[i]+s.v[i+1]*(t-s.t[i])
def skid(t,p,v,a=6.5):
    """The path key at which a body that is at ground point p=(x,z) at time t, sliding with velocity v=(vx,vz), comes to rest when friction slows
    it by a m/s^2 from t on (not before: nothing slows a body in the air). Put it after the key [t,*p]; the body is at rest from t+|v|/a."""
    p,v=V(*p),V(*v); T=float(np.linalg.norm(v))/a; q=p+v*T/2; return [t+T/2,float(q[0]),float(q[1]),a]
def throw(t0,p0,t1,rest,a=6.5):
    """A body thrown at t0 from ground point p0 that lands at t1 and slides to rest exactly at `rest`: the two keys after [t0,*p0,'sharp'].
    It flies at one steady speed (nothing slows it in the air) and friction stops it after it lands."""
    p0,r=V(*p0),V(*rest); D=float(np.linalg.norm(r-p0)); T=t1-t0; v=a*(-T+math.sqrt(T*T+2*D/a)); d=(r-p0)/max(D,1e-9); land=p0+d*v*T; return [[t1,float(land[0]),float(land[1]),'sharp'],skid(t1,land,d*v,a)]
def roll(up,cf,cr,side):
    """the trunk tipped sideways: turned by `side` degrees about its own front-to-back line (cf), + toward its right. Returns the spine and the line of the shoulders, which tips with it. 0 changes nothing."""
    if not side: return up,cr
    a=math.radians(side); c,s_=math.cos(a),math.sin(a); k=float(up@cf); u0=up-cf*k; return cf*k+u0*c+cr*(s_*float(np.linalg.norm(u0))),cr*c-(u0/max(float(np.linalg.norm(u0)),1e-9))*s_
P={ # hu pelvis height, hf pelvis ahead of feet, lean chest forward, side chest tipped to its right (- to its left), tw chest turned from pelvis, hd head turned from chest, hp nose down, ht head tipped to its right. Hands: 3 numbers from the shoulder, 4 = from the ground under the root.
 'stand':dict(hu=.52,hf=0,lean=2,LH=(.03,-.31,-.04),RH=(.03,-.31,.04),LF=(.02,0,-.06),RF=(-.03,0,.07)),
 'guard':dict(hu=.50,hf=0,lean=6,tw=-12,LH=(.16,-.18,-.02),RH=(.1,-.24,.06),LF=(.13,0,-.08),RF=(-.12,0,.1)),
 'push off':dict(hu=.36,hf=.02,lean=24,LH=(-.2,-.16,-.1),RH=(-.2,-.16,.1),LF=(.1,0,-.07),RF=(-.12,0,.07)),
 'air':dict(hu=.44,hf=0,lean=-4,hp=4,LH=(.2,-.04,-.16),RH=(-.12,-.2,.16),LF=(.3,.12,-.06),RF=(.2,.03,.08)),
 'land':dict(hu=.215,hf=-.2,lean=60,hp=-22,LH=(.16,-.1,-.12),RH=(.07,.02,.16,1),LF=(.2,0,-.09),RF=(-.08,0,.1)),
 'brace':dict(hu=.225,hf=-.2,lean=60,hp=-24,LH=(.2,-.02,-.1),RH=(.07,.02,.17,1),LF=(.2,0,-.1),RF=(-.12,0,.1)),
 'brace low':dict(hu=.2,hf=-.2,lean=64,hp=-26,LH=(.1,.02,-.16,1),RH=(.02,.02,.18,1),LF=(.16,0,-.1),RF=(-.16,0,.11)),
 'brace two feet':dict(hu=.34,hf=-.2,lean=2,LH=(.22,-.06,-.12),RH=(.12,-.2,.1),LF=(.2,0,-.1),RF=(.06,0,.1)),
 'slip':dict(hu=.09,hf=-.2,lean=-32,hp=14,LH=(.22,.03,-.12),RH=(-.27,.02,.12,1),LF=(.27,.03,-.07),RF=(.14,0,.1)),
 'held up':dict(hu=.2,hf=-.16,lean=58,hp=-14,LH=(.14,.02,-.15,1),RH=(.06,.02,.17,1),LF=(.2,0,-.09),RF=(-.06,0,.1)),
 'support':dict(hu=.28,hf=-.07,lean=24,hp=4,LH=(.2,-.1,-.04),RH=(.14,-.24,.05),LF=(.18,0,-.12),RF=(-.14,0,.1)),
 'shield':dict(hu=.36,hf=0,lean=36,hp=22,LH=(.22,-.12,.06),RH=(.22,-.14,-.06),LF=(.14,.03,-.08),RF=(-.02,.02,.1)),
 'sheltered':dict(hu=.32,hf=0,lean=34,hp=30,LH=(.12,-.1,.02),RH=(.12,-.12,-.02),LF=(.16,.02,-.07),RF=(.04,.02,.08)),
 'flung':dict(hu=.42,hf=0,lean=-34,hp=20,LH=(.24,.04,-.16),RH=(.2,.1,.18),LF=(.36,.22,-.1),RF=(.28,.1,.12)),
 'on back':dict(hu=.075,hf=0,lean=-80,hp=20,LH=(-.1,.03,-.3,1),RH=(-.12,.03,.3,1),LF=(.4,.0,-.08),RF=(.26,.0,.1)),
 'on side':dict(hu=.085,hf=0,lean=74,hp=-10,LH=(.42,.02,-.12,1),RH=(.34,.02,.14,1),LF=(-.42,0,-.08),RF=(-.3,0,.08)),
 'elbows':dict(hu=.11,hf=0,lean=66,hp=-24,LH=(.34,.02,-.14,1),RH=(.34,.02,.14,1),LF=(-.42,0,-.08),RF=(-.34,0,.09)),
 'knee':dict(hu=.27,hf=0,lean=30,hp=10,LH=(.13,-.2,-.02),RH=(.08,-.27,.05),LF=(.18,0,-.09),RF=(-.24,.02,.08)),
 'sit up':dict(hu=.085,hf=0,lean=-14,hp=34,LH=(-.13,.02,-.15,1),RH=(.12,-.14,-.02),LF=(.34,0,-.1),RF=(.28,0,.1)),
 'hurt':dict(hu=.49,hf=0,lean=24,hp=14,LH=(.10,-.20,.10),RH=(.10,-.23,-.08),LF=(.08,0,-.08),RF=(-.08,0,.09)),
 'cough':dict(hu=.47,hf=-.02,lean=36,hp=30,LH=(.10,-.20,.10),RH=(.10,-.23,-.08),LF=(.09,0,-.08),RF=(-.09,0,.09)),
 'head back':dict(hu=.48,hf=.0,lean=-6,hp=-34,LH=(.10,-.20,.10),RH=(.10,-.23,-.08),LF=(.12,0,-.08),RF=(-.1,0,.1)),
 'knees go':dict(hu=.36,hf=.07,lean=10,hp=16,LH=(.1,-.2,.08),RH=(.02,-.28,.05),LF=(.06,0,-.08),RF=(-.09,0,.1)),
 'kneel':dict(hu=.265,hf=-.02,lean=24,hp=30,LH=(.1,-.18,.08),RH=(.1,-.26,.04),LF=(-.24,.03,-.08),RF=(-.26,.03,.09)),
 'yanked':dict(hu=.43,hf=.04,lean=-14,hp=-4,LH=(.24,-.02,-.12),RH=(.18,.06,.14),LF=(.26,.02,-.07),RF=(.02,0,.08)),
 'dig':dict(hu=.23,hf=-.1,lean=70,hp=-30,LH=(.27,.02,-.13,1),RH=(.22,.02,.14,1),LF=(.02,0,-.1),RF=(-.30,0,.1)),
 'dig low':dict(hu=.2,hf=-.12,lean=74,hp=-34,LH=(.26,.02,-.14,1),RH=(.32,.02,.13,1),LF=(-.32,0,-.1),RF=(-.02,0,.11)),
 'dig one':dict(hu=.245,hf=-.1,lean=70,hp=-22,LH=(.2,-.03,-.1),RH=(.17,.02,.13,1),LF=(.06,0,-.11),RF=(-.28,0,.1)),
 'slide':dict(hu=.12,hf=-.12,lean=76,hp=-34,LH=(.38,.02,-.12,1),RH=(.30,.02,.13,1),LF=(-.46,0,-.08),RF=(-.34,0,.09)),
 'gripped':dict(hu=.2,hf=-.12,lean=72,hp=-28,LH=(.26,.02,-.15,1),RH=(.3,.02,.12,1),LF=(-.36,0,-.1),RF=(-.06,0,.1)),
 'brake':dict(hu=.465,hf=-.03,lean=-9,hp=8,LH=(.25,-.1,-.12),RH=(.27,-.1,.1),LF=(.2,0,-.1),RF=(-.06,0,.1)),
 'sag':dict(hu=.40,hf=.02,lean=34,hp=28,LH=(.10,-.20,.10),RH=(.10,-.23,-.08),LF=(.12,0,-.08),RF=(-.1,0,.1)),
 'carried':dict(hu=.43,hf=-.02,lean=44,hp=40,LH=(-.02,.03,-.32),RH=(.06,-.31,.03),LF=(.08,0,-.08),RF=(-.1,0,.1)),
 'carry':dict(hu=.5,hf=0,lean=6,hp=10,LH=(.14,-.14,.04),RH=(.1,-.12,.2),LF=(.06,0,-.12),RF=(-.03,0,.1)),
 'caught':dict(hu=.265,hf=-.02,lean=32,hp=28,LH=(.1,-.18,.08),RH=(.26,-.08,.0),LF=(-.24,.03,-.08),RF=(-.26,.03,.09)),
 'catch':dict(hu=.25,hf=0,lean=20,hp=16,LH=(.2,-.1,-.02),RH=(.2,-.12,.02),LF=(.16,0,-.13),RF=(-.24,.03,.08)),
}
class Figure:
    def __init__(s,id,h,path,yaw,poses,gait=(),y=None,style=None,hair=0,hands=()): s.id,s.h,s.path,s.yaw,s.poses,s.gait,s.yk,s.style,s.hair,s.hands=id,h,path,yaw,poses,gait,y or [[0,0]],style or {},hair,hands; s.slides=[]   # slides: [(t0,t1,'L'|'R'|'both')] skids the plan authors; nothing else lets a planted foot slide
    def root(s,t):
        if getattr(s,'_src',None) is not s.path: s._src=s.path; s._path=GroundPath(s.path,s.style.get('accel',AMAX))
        x,z=s._path.at(t); return V(x,lerp(s.yk,t)[0],z)
    def face(s,t):
        for a,b in zip(s.yaw,s.yaw[1:]):
            if a[0]<=t<=b[0]: return a[1]+(b[1]-a[1])*ease((t-a[0])/(b[0]-a[0]))
        return s.yaw[0][1] if t<s.yaw[0][0] else s.yaw[-1][1]
    def raw(s,p,t):
        """One pose placed at the body's position at time t: scalars plus world targets for hands and feet."""
        h=s.h; o=s.root(t); y=s.face(t); f,r=fr(y); g=lambda q:o+f*q[0]*h+UP*q[1]*h+r*q[2]*h
        hip=o+f*p.get('hf',0)*h+UP*p['hu']*h; tw=p.get('tw',0); cf,cr=fr(y+tw); L=math.radians(p['lean']); sp,sr=roll(cf*math.sin(L)+UP*math.cos(L),cf,cr,p.get('side',0)); neck=hip+sp*TORSO*h; out={}
        for k,sg in(('LH',-1),('RH',1)):
            q=p[k]; sh=neck-sp*.03*h+sr*sg*.115*h; out[k]=g(q) if len(q)==4 else sh+cf*q[0]*h+UP*q[1]*h+cr*q[2]*h
        return dict(hip=hip,lean=p['lean'],side=p.get('side',0),ht=p.get('ht',0),tw=tw,hd=p.get('hd',0),hp=p.get('hp',0),LF=g(p['LF'])+UP*ANK*h,RF=g(p['RF'])+UP*ANK*h,**out)
    def dist(s,t,a): # ground covered since a
        n=max(1,int((t-a)*48)); Q=[s.root(a+(t-a)*i/n)*V(1,0,1) for i in range(n+1)]; return sum(np.linalg.norm(y-x) for x,y in zip(Q,Q[1:]))
    def runstep(s,g,t):
        """The owner-approved eight-pose run, tabulated by run_table.py. Phase follows ground covered, so planted feet hold their marks. Each runner has a seed, so no two run alike."""
        h=s.h; L=RUN['seeds'][str(int(s.style.get('seed',0))%8)]; n=RUN['per_cycle']; m=len(L)-1; k=(s.dist(t,g['t0'])/(RUN['stride']*h)+g.get('phase',0))*n; k=k%m if k>m else k; i=min(int(k),m-1); u=k-i; q={x:[p+(w-p)*u for p,w in zip(L[i][x],L[i+1][x])] for x in L[i]}
        f,r=fr(s.face(t)); o=s.root(t); W=lambda v:o+f*v[0]*h+UP*v[1]*h+r*v[2]*h; e=math.degrees(math.atan2(q['neck'][0]-q['hip'][0],q['neck'][1]-q['hip'][1]))
        return dict(hip=W(q['hip']),lean=e,side=0,ht=0,tw=q['tw'][0],hd=0,hp=g.get('hp',-8),LF=W(q['LF']),RF=W(q['RF']),LH=W(q['LH']),RH=W(q['RH']))
    def step(s,g,t):
        """Walk or run. Feet are placed by ground covered, so a planted foot cannot skate."""
        if g.get('run',True): return s.runstep(g,t)
        h=s.h; st=s.style; D=g['cycle']*h; T=g['stance']; d=s.dist(t,g['t0'])/D+g.get('phase',0); run=g.get('run',True); y=s.face(t); f,r=fr(y); o=s.root(t); F={}; bob=0
        for k,sg,off in(('LF',-1,0),('RF',1,.5)):
            c=(d+off)%1; reach=T*g['cycle']/2; w=.045 if run else .055
            if c<T: ff,u=reach-c*g['cycle'],0.; bob=max(bob,math.sin(math.pi*c/T))
            else: q=(c-T)/(1-T); ff=-reach+2*reach*ease(q)+(.1 if run else 0)*math.sin(2*math.pi*q)*-1; u=(g.get('lift',.24)*math.sin(math.pi*q)**1.0*(1.25-.6*q))
            F[k]=o+f*ff*h+r*sg*w*h+UP*(u+ANK)*h
        s1=math.cos(2*math.pi*d); A=st.get('arm',.2)*(1 if run else .6); lean=g.get('lean',18)+st.get('lean',0); hu=g.get('hu',.475)-.025*bob; hip=o+UP*hu*h; tw=-s1*9; cf,cr=fr(y+tw); L=math.radians(lean); neck=hip+(cf*math.sin(L)+UP*math.cos(L))*TORSO*h; H={}
        for k,sg,q in(('LH',-1,-s1),('RH',1,s1)): sh=neck-UP*.03*h+cr*sg*.115*h; H[k]=sh+cf*(A*q+.05)*h+UP*((-.17+.09*q) if run else -.29)*h+cr*sg*-.01*h
        if g.get('hold'): H.update({k:v for k,v in s.raw(P[g['hold']],t).items() if k in('LH','RH')})
        return dict(hip=hip,lean=lean,side=0,ht=0,tw=tw,hd=0,hp=g.get('hp',-8),**H,**F)
    def pathreport(s):
        s.root(s.path[0][0]); return s._path.report() if len(s.path)>1 else []
    def motion(s,t):
        """what the figure is doing at t, for the rig report: 'run' or 'walk' while a gait drives it, '' while a pose does"""
        k=s.poses[max([j for j,k in enumerate(s.poses) if k[0]<=t],default=0)][1]
        return '' if k in P else 'run' if next(g for g in s.gait if g['name']==k).get('run',True) else 'walk'
    def mix(s,t):
        """The pose at time t before any limb is solved: scalars and world targets, blended between pose keys. Each move into the next pose takes
        its 'take' seconds. free: a walk or a run, or a move into or out of one, is placing the feet (the gait keeps them on their marks itself)."""
        K=s.poses; i=max([j for j,k in enumerate(K) if k[0]<=t],default=0); a=K[i]; b=K[i+1] if i+1<len(K) else a
        def one(k): return s.step(next(g for g in s.gait if g['name']==k[1]),t) if k[1] not in P else s.raw(dict(P[k[1]],**(k[2] if len(k)>2 else {})),t)
        A=one(a); take=(b[3] if len(b)>3 else .3); lin=min(1,max(0,(t-(b[0]-take))/take)) if b is not a else 0; u=ease(lin)
        if u>0:
            B=one(b); M={k:A[k]+(B[k]-A[k])*u for k in A}
            if (a[1] in P)!=(b[1] in P) or (len(b)>4 and b[4]=='step'):      # into or out of a walk or run, or a change of pose the scene marks 'step' (a fifth entry in the pose key; for a body so low its feet are not held to marks): a foot that has to change its place on the ground is lifted and put there, left then right, not slid
                for k,w0 in(('LF',0.),('RF',.4)):
                    d=float(np.linalg.norm((B[k]-A[k])*V(1,0,1)))
                    if d>.03*s.h and max(A[k][1],B[k][1])<=(ANK+.012)*s.h: q=min(1,max(0,(lin-w0)/.6)); M[k]=A[k]+(B[k]-A[k])*ease(q)+UP*min(.5*d,.06*s.h,.25*max(0.,M['hip'][1]-ANK*s.h))*math.sin(math.pi*q)      # no higher than a quarter of the room under the pelvis: a foot lifted high under a body that is nearly on the ground folds the knee past what a knee does
            A=M
        return A,(a[1] not in P or (u>0 and b[1] not in P))
    STEP,TOL,LOW=.18,.06,.30     # a step takes 0.18 s; a planted foot steps when it is 0.06 of body height from where the pose wants it; with the pelvis below 0.30 of body height the body is on hands and knees or lower and its feet are not carrying it on a mark
    def feet(s,t):
        """A PLANTED FOOT STAYS ON ITS MARK. A pose says where each foot belongs relative to the body; when the body moves or turns, a foot on the
        ground does not ride along with it. It stays where it is in the world until it is too far (TOL) from where the pose wants it, and then it
        STEPS there: lifted, one foot at a time, the further one first, aimed at where the pose will want it when it lands.
        A foot rides with the pose only when it is not carrying weight on a mark: in the air, in a walk or run (the gait plants it), or with the
        body on hands and knees or lower. Coming off its mark it is carried to the pose over one step's time, lifted; it never jumps. Inside a skid the plan authors (s.slides) the foot is carried along from wherever it is: it moves as the pose's foot
        moves, it does not jump to it. Worked out once per figure by walking through its whole timeline."""
        src=(s.path,s.poses,s.yaw,s.yk,len(s.slides))
        if getattr(s,'_fsrc',None) is None or any(a is not b for a,b in zip(s._fsrc[:4],src[:4])) or s._fsrc[4]!=src[4]:
            s._fsrc=src; hz=96; t0=min(s.path[0][0],s.poses[0][0]) if len(s.path)>1 else s.poses[0][0]; t1=max(s.path[-1][0],s.poses[-1][0])+3; n=int((t1-t0)*hz)+1; h=s.h; pos={}; stp={}; out={k:np.zeros((n,3)) for k in('LF','RF')}
            sl=lambda k,u:any(a<=u<=b and f in(k[0],'both') for a,b,f in s.slides); flat=V(1,0,1); gz=lambda v:float(np.linalg.norm(v*flat)); was={}; off={}; cur={}
            for i in range(n):
                u=t0+i/hz; A,free=s.mix(u); low=A['hip'][1]<s.LOW*h; ride={k:free or low or A[k][1]>(ANK+.012)*h or k not in cur for k in out}
                for k in out:
                    a=A[k]
                    if ride[k]:                                             # not on a mark: it goes with the pose. Coming off a mark (or out of a step) it is carried there over one step's time, lifted; it never jumps and never slides along the ground
                        stp.pop(k,None)
                        if k not in off: o=(cur[k]-was[k]) if k in cur else V(0,0,0); off[k]=(u,o,min(.5*gz(o),.06*h))
                        b,o,lift=off[k]; w=min(1.,(u-b)/s.STEP); cur[k]=a+o*(1-ease(w))+UP*lift*math.sin(math.pi*w); pos[k]=cur[k].copy()
                    else:
                        off.pop(k,None); w=None
                        if k in stp:
                            b,e,p_,q,lift=stp[k]; w=(u-b)/(e-b)
                            if w>=1: pos[k]=q; del stp[k]; w=None
                        if w is not None: c=p_+(q-p_)*ease(w); cur[k]=V(c[0],a[1]+lift*math.sin(math.pi*w),c[2])      # a step in progress is finished even if a skid begins under it
                        else:
                            if sl(k,u): pos[k]=pos[k]+(a-was[k])*flat; ride[k]=True     # an authored skid: carried along the ground from where it is, exactly as far as the pose's foot moves
                            cur[k]=V(pos[k][0],a[1],pos[k][2])               # on its mark: the ground position is held; only its height is the pose's
                    was[k]=a; out[k][i]=cur[k]
                if not stp:
                    far=max((k for k in out if not ride[k]),key=lambda k:gz(A[k]-pos[k]),default=None)
                    if far and gz(A[far]-pos[far])>s.TOL*h: q=s.mix(u+s.STEP)[0][far]; d=gz(q-pos[far]); stp[far]=(u,u+s.STEP,pos[far].copy(),q.copy(),min(.5*d,.06*h))
            s._ft=(t0,hz,n,out)
        t0,hz,n,out=s._ft; x=min(max((t-t0)*hz,0),n-1); i=min(int(x),n-2) if n>1 else 0; w=x-i if n>1 else 0
        return {k:(out[k][i]*(1-w)+out[k][i+1]*w if n>1 else out[k][0]) for k in out}
    def at(s,t,others=None):
        A,_=s.mix(t); A.update(s.feet(t))
        h=s.h; y=s.face(t); f,r=fr(y); lv=t*1.6+s.style.get('seed',0); L=math.radians(A['lean']+1.2*math.sin(lv*1.7)); cf,cr=fr(y+A['tw']); up=cf*math.sin(L)+UP*math.cos(L); up,cr=roll(up,cf,cr,A.get('side',0))
        for (t0,t1,k,who,joint) in s.hands:                                             # a hand that must stay on someone
            if t0<=t<=t1 and others: w=ease((t-t0)/.25)*ease((t1-t)/.2) if t1<90 else ease((t-t0)/.25); J=others[who]; A[k]=A[k]+(joint(J)-A[k])*w
        pol={}; lev=fr(y+A['tw'])[1]      # the level line across the chest, for the usual bend side of an arm (the shoulders may be tipped)
        for (t0,t1,k,who,way) in getattr(s,'poles',()):                                 # an authored bend side for one arm over a stretch of time (s.poles, set by the scene): which way its elbow points, given from someone's body. For an arm laid over another's shoulders, where the usual 'back and down' would put the elbow through them. Blended in and out like a held hand; a function of the time and the scene only
            if t0<=t<=t1 and others: pol.setdefault(k,[]).append((way(others[who]),ease((t-t0)/.25)*ease((t1-t)/.2) if t1<90 else ease((t-t0)/.25)))      # in the order written: a later one takes over from an earlier one smoothly
        for (t0,t1,tg,lim) in getattr(s,'watch',()):                                     # opt-in (s.watch, set by the scene): the head follows someone or a point of the world, as far as a neck turns (lim degrees from the chest). Eased in, and out if it ends
            p=(others or {}).get(tg,{}).get('head') if isinstance(tg,str) else V(*tg)
            if t0<=t<=t1 and p is not None:
                w=ease((t-t0)/.45)*(ease((t1-t)/.45) if t1<90 else 1); d=p-(A['hip']+up*TORSO*h+UP*.08*h); rel=max(-lim,min(lim,((math.degrees(math.atan2(d[2],d[0]))-(y+A['tw'])+180)%360)-180)); dn=-math.degrees(math.atan2(d[1],math.hypot(d[0],d[2])))
                A['hd']=A['hd']+(rel-A['hd'])*w; A['hp']=A['hp']+((dn-A['lean']*.35)-A['hp'])*w
        bz=0.; br=s.style.get('breath')                                                 # opt-in (style breath=(from, breaths a second, depth as a share of body height)): the chest rises and falls. Nobody has it unless the scene gives it
        if br and t>=br[0]: bz=br[2]*h*ease((t-br[0])/1.)*math.sin(2*math.pi*br[1]*(t-br[0])+s.style.get('seed',0))
        hp=math.radians(A['hp']+A['lean']*.35); hf,hr=fr(y+A['tw']+A['hd']); hdir=hf*math.sin(hp)*.5+UP*math.cos(hp)*.9+up*.3
        if A.get('ht',0): hdir=hdir+hr*math.tan(math.radians(A['ht']))*float(np.linalg.norm(hdir))      # the head tipped to its own right
        hdir/=np.linalg.norm(hdir); nose=hf*math.cos(hp)-UP*math.sin(hp); lift=0.
        for _ in range(8):      # knees and elbows stay above the ground inside the solve. Only if no bend direction clears it does the whole body rise (lift) and every limb is solved again. No joint is moved afterwards.
            hip=A['hip']+V(0,.004*h*math.sin(lv*2.1)+lift,0); neck=hip+up*(TORSO*h+bz); head=neck+hdir*.095*h; need=0.
            J=dict(hip=hip,neck=neck,head=head,nose=nose,up=hdir,chestf=cf,chestr=cr,spine=up,face=f,right=r,over=0.,turn=0.,lift=lift/h,pole=0,motion=s.motion(t))
            for n,sg in(('L',-1),('R',1)):
                a0=hip+r*sg*.05*h; tgt=A[n+'F'].copy(); tgt[1]=max(tgt[1],ANK*h) ; kn,an,ov,tk,sk,pk=ik(a0,tgt,THIGH*h,SHIN*h,f+r*sg*.18+UP*.15,floor=.035*h)
                sh=neck-up*.03*h+cr*sg*.115*h; ht=A[n+'H'].copy(); ht[1]=max(ht[1],.018*h); hn=-cf*.7-UP*.6+lev*sg*.5
                for way_,w_ in pol.get(n,()): hn=hn*(1-w_)+way_*w_
                el,ha,oa,te,se,pe=ik(sh,ht,UPPER*h,FORE*h,hn,floor=.02*h,hint2=lev*sg*.8+UP*.6)      # second hint: outward and up, square to the first
                J.update({n+'hip':a0,n+'knee':kn,n+'ankle':an,n+'sh':sh,n+'elbow':el,n+'hand':ha}); J['over']=max(J['over'],ov/h); J['overarm']=max(J.get('overarm',0),oa/h); J['neckyaw']=A['hd']; J['turn']=max(J['turn'],abs(tk),abs(te)); J['pole']=max(J['pole'],pk,pe); need=max(need,sk,se)
            if need<=1e-9: break
            lift+=2*need+1e-4*h
        return J
