"""Jointed grey figures. Every joint of every person at any moment, from a path (where they are) and pose keys (what the body does).
World: x screen right, y up, z away. Yaw 0 faces +x, 180 faces -x, -90 faces the viewer. Pose numbers are parts of body height."""
import math, numpy as np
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
def ik(a,b,l1,l2,hint,floor=None):
    """Middle joint between a and b, bent toward hint. BOTH BONES KEEP THEIR LENGTH, always: when the target is too far or too near, the end
    moves to where the limb can reach, and no joint is moved after the solve.
    floor: the middle joint is kept at or above this height INSIDE the solve, by turning the bend about the line a-b by the least angle that
    clears it. If no direction clears it, the joint is put at its highest and `short` says by how much it is still under: the caller must then
    raise the root and solve again (Figure.at does).
    Returns the middle joint, the reachable end, how far the target was out of reach, the turn in degrees, and short."""
    d=b-a; n=np.linalg.norm(d); hi=(l1+l2)*.999; n2=min(max(n,abs(l1-l2)+1e-4),hi); over=max(0,n-hi); e=d/max(n,1e-9); end=b if n2==n else a+e*n2
    c=(l1*l1+n2*n2-l2*l2)/(2*n2); h=math.sqrt(max(0,l1*l1-c*c)); q=hint-e*(hint@e); q=q/max(np.linalg.norm(q),1e-9); C=a+e*c; turn=0.; short=0.
    if floor is not None and h>1e-9:
        k=(floor-C[1])/h
        if k>q[1]:                                                  # the plain bend would put the joint under the floor
            v=np.cross(e,q); R=math.hypot(q[1],v[1]); ph=math.atan2(v[1],q[1])
            if k>=R: th=ph; short=(k-R)*h                           # no direction clears it
            else: w=math.acos(max(-1.,min(1.,k/R))); th=ph-w if ph>0 else ph+w      # the edge of the clear arc nearest the plain bend
            q=q*math.cos(th)+v*math.sin(th); turn=math.degrees(th)
    return C+q*h,end,over,turn,short
P={ # hu pelvis height, hf pelvis ahead of feet, lean chest forward, tw chest turned from pelvis, hd head turned from chest, hp nose down. Hands: 3 numbers from the shoulder, 4 = from the ground under the root.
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
    def __init__(s,id,h,path,yaw,poses,gait=(),y=None,style=None,hair=0,hands=()): s.id,s.h,s.path,s.yaw,s.poses,s.gait,s.yk,s.style,s.hair,s.hands=id,h,path,yaw,poses,gait,y or [[0,0]],style or {},hair,hands
    def root(s,t): x,z=lerp(s.path,t); return V(x,lerp(s.yk,t)[0],z)
    def face(s,t):
        for a,b in zip(s.yaw,s.yaw[1:]):
            if a[0]<=t<=b[0]: return a[1]+(b[1]-a[1])*ease((t-a[0])/(b[0]-a[0]))
        return s.yaw[0][1] if t<s.yaw[0][0] else s.yaw[-1][1]
    def raw(s,p,t):
        """One pose placed at the body's position at time t: scalars plus world targets for hands and feet."""
        h=s.h; o=s.root(t); y=s.face(t); f,r=fr(y); g=lambda q:o+f*q[0]*h+UP*q[1]*h+r*q[2]*h
        hip=o+f*p.get('hf',0)*h+UP*p['hu']*h; tw=p.get('tw',0); cf,cr=fr(y+tw); L=math.radians(p['lean']); neck=hip+(cf*math.sin(L)+UP*math.cos(L))*TORSO*h; out={}
        for k,sg in(('LH',-1),('RH',1)):
            q=p[k]; sh=neck-(cf*math.sin(L)+UP*math.cos(L))*.03*h+cr*sg*.115*h; out[k]=g(q) if len(q)==4 else sh+cf*q[0]*h+UP*q[1]*h+cr*q[2]*h
        return dict(hip=hip,lean=p['lean'],tw=tw,hd=p.get('hd',0),hp=p.get('hp',0),LF=g(p['LF'])+UP*ANK*h,RF=g(p['RF'])+UP*ANK*h,**out)
    def dist(s,t,a): # ground covered since a
        n=max(1,int((t-a)*48)); Q=[s.root(a+(t-a)*i/n)*V(1,0,1) for i in range(n+1)]; return sum(np.linalg.norm(y-x) for x,y in zip(Q,Q[1:]))
    def runstep(s,g,t):
        """The owner-approved eight-pose run, tabulated by run_table.py. Phase follows ground covered, so planted feet hold their marks. Each runner has a seed, so no two run alike."""
        h=s.h; L=RUN['seeds'][str(int(s.style.get('seed',0))%8)]; n=RUN['per_cycle']; m=len(L)-1; k=(s.dist(t,g['t0'])/(RUN['stride']*h)+g.get('phase',0))*n; k=k%m if k>m else k; i=min(int(k),m-1); u=k-i; q={x:[p+(w-p)*u for p,w in zip(L[i][x],L[i+1][x])] for x in L[i]}
        f,r=fr(s.face(t)); o=s.root(t); W=lambda v:o+f*v[0]*h+UP*v[1]*h+r*v[2]*h; e=math.degrees(math.atan2(q['neck'][0]-q['hip'][0],q['neck'][1]-q['hip'][1]))
        return dict(hip=W(q['hip']),lean=e,tw=q['tw'][0],hd=0,hp=g.get('hp',-8),LF=W(q['LF']),RF=W(q['RF']),LH=W(q['LH']),RH=W(q['RH']))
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
        return dict(hip=hip,lean=lean,tw=tw,hd=0,hp=g.get('hp',-8),**H,**F)
    def at(s,t,others=None):
        K=s.poses; i=max([j for j,k in enumerate(K) if k[0]<=t],default=0); a=K[i]; b=K[i+1] if i+1<len(K) else a
        def one(k): return s.step(next(g for g in s.gait if g['name']==k[1]),t) if k[1] not in P else s.raw(dict(P[k[1]],**(k[2] if len(k)>2 else {})),t)
        A=one(a); take=(b[3] if len(b)>3 else .3); u=ease((t-(b[0]-take))/take) if b is not a else 0      # each move into the next pose takes 'take' seconds
        if u>0: B=one(b); A={k:A[k]+(B[k]-A[k])*u for k in A}
        h=s.h; y=s.face(t); f,r=fr(y); lv=t*1.6+s.style.get('seed',0); L=math.radians(A['lean']+1.2*math.sin(lv*1.7)); cf,cr=fr(y+A['tw']); up=cf*math.sin(L)+UP*math.cos(L)
        for (t0,t1,k,who,joint) in s.hands:                                             # a hand that must stay on someone
            if t0<=t<=t1 and others: w=ease((t-t0)/.25)*ease((t1-t)/.2) if t1<90 else ease((t-t0)/.25); J=others[who]; A[k]=A[k]+(joint(J)-A[k])*w
        hp=math.radians(A['hp']+A['lean']*.35); hf,hr=fr(y+A['tw']+A['hd']); hdir=hf*math.sin(hp)*.5+UP*math.cos(hp)*.9+up*.3; hdir/=np.linalg.norm(hdir); nose=hf*math.cos(hp)-UP*math.sin(hp); lift=0.
        for _ in range(8):      # knees and elbows stay above the ground inside the solve. Only if no bend direction clears it does the whole body rise (lift) and every limb is solved again. No joint is moved afterwards.
            hip=A['hip']+V(0,.004*h*math.sin(lv*2.1)+lift,0); neck=hip+up*TORSO*h; head=neck+hdir*.095*h; need=0.
            J=dict(hip=hip,neck=neck,head=head,nose=nose,up=hdir,chestf=cf,chestr=cr,spine=up,face=f,right=r,over=0.,turn=0.,lift=lift/h)
            for n,sg in(('L',-1),('R',1)):
                a0=hip+r*sg*.05*h; tgt=A[n+'F'].copy(); tgt[1]=max(tgt[1],ANK*h) ; kn,an,ov,tk,sk=ik(a0,tgt,THIGH*h,SHIN*h,f+r*sg*.18+UP*.15,floor=.035*h)
                sh=neck-up*.03*h+cr*sg*.115*h; ht=A[n+'H'].copy(); ht[1]=max(ht[1],.018*h); el,ha,oa,te,se=ik(sh,ht,UPPER*h,FORE*h,-cf*.7-UP*.6+cr*sg*.5,floor=.02*h)
                J.update({n+'hip':a0,n+'knee':kn,n+'ankle':an,n+'sh':sh,n+'elbow':el,n+'hand':ha}); J['over']=max(J['over'],ov/h); J['overarm']=max(J.get('overarm',0),oa/h); J['neckyaw']=A['hd']; J['turn']=max(J['turn'],abs(tk),abs(te)); need=max(need,sk,se)
            if need<=1e-9: break
            lift+=2*need+1e-4*h
        return J
