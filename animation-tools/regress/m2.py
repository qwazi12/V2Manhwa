"""M2 REGRESSION SUITE: movement repairs. Grows with each repair.   python3 regress/m2.py [OUT.json]      exit 1 if any test fails.
Needs only this repository. Made-up bodies and the grey sample scene; no character design values.

Limb solve (grey3d/figure.py). The fault it repairs: knees and elbows were pushed up to a floor height AFTER the limb was solved, which
shortened the bone (73 findings in the sample). Now the floor is a limit inside the solve: the bend turns about the hip-ankle
(shoulder-hand) line by the least angle that clears it; if no direction clears it the whole body rises and every limb is solved again.
Each test of the new solve has a negative control: the old way (solve, then push the joint up), kept here only to show the test sees it.

Paths (GroundPath). The fault: a path was straight lines between keys, so a body changed speed in an instant at every key. Now every change
of velocity is spread over |dv|/a seconds; a blow the plan authors stays sharp; a thrown body flies at one speed and friction stops it only
after it lands.
Feet (Figure.feet). The fault: a foot in a pose rode along with the body, so it slid whenever the body moved, turned or changed pose. Now a
planted foot stays on its mark and steps when it must; it slides only inside a skid the plan authors.
Shots D, L, M, U, V of the sample failed the blocking gate on exactly these two faults."""
import sys,os,json,math,random,numpy as np; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'gates'),str(R/'grey3d'),str(R/'studio')]; DEST=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None; os.chdir(R/'grey3d')
import figure as FG, movement as MV, planfile
OUT=[]
def report(i,name,ok,detail): OUT.append(dict(id=i,name=name,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:9}{name}  |  {detail}',flush=True)
V=FG.V; N=np.linalg.norm
def old(a,b,l1,l2,hint,floor):                                  # the fault, for the negative controls: solve, then move the joint up
    m,end,over,_,_,_=FG.ik(a,b,l1,l2,hint); m=m.copy(); m[1]=max(m[1],floor); return m,end
rnd=random.Random(7); L1,L2,FL=.44,.44,.063; worst=0.; under=0.; off_end=0.; n_turn=0; n_short=0; old_bad=0; cases=[]
for _ in range(4000):
    a=V(rnd.uniform(-1,1),rnd.uniform(.02,1.1),rnd.uniform(-1,1)); b=a+V(rnd.uniform(-1,1),rnd.uniform(-1.1,.4),rnd.uniform(-1,1))*rnd.uniform(.05,1.2); b[1]=max(b[1],.07); hint=V(rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-1,1)); cases.append((a,b,hint))
    m,end,over,turn,short,_=FG.ik(a,b,L1,L2,hint,floor=FL); worst=max(worst,abs(N(m-a)-L1),abs(N(end-m)-L2)); n_turn+=turn!=0; n_short+=short>0
    if not short: under=max(under,FL-m[1])
    n=N(b-a)
    if abs(L1-L2)+1e-4<=n<=(L1+L2)*.999: off_end=max(off_end,N(end-b))
    mo,eo=old(a,b,L1,L2,hint,FL); old_bad+=abs(N(mo-a)-L1)>1e-6 or abs(N(eo-mo)-L2)>1e-6
report('IK-01','both bones keep their exact length in 4000 made-up solves with a floor, whatever the target; the old way (solve, then push the joint up) does not',worst<1e-9 and old_bad>0 and n_turn>100,f"largest error of a bone's length: {worst:.1e}; the bend was turned in {n_turn} of them; negative control, the old way: a bone the wrong length in {old_bad}")
report('IK-02','the middle joint is never under its floor when some bend direction clears it, and a target in reach is reached exactly (so a planted foot or a held hand does not move)',under<1e-9 and off_end<1e-12 and n_short>0,f'deepest under the floor: {max(under,0):.1e}; furthest an in-reach end is from its target: {off_end:.1e}; solves where no direction clears (reported as short, never hidden): {n_short}')
least=True; same=True; k=0
for a,b,hint in cases:
    m0,_,_,_,_,_=FG.ik(a,b,L1,L2,hint); m,_,_,turn,short,_=FG.ik(a,b,L1,L2,hint,floor=FL)
    if m0[1]>=FL: same=same and turn==0 and N(m-m0)<1e-12
    elif not short: k+=1; least=least and abs(m[1]-FL)<1e-9
report('IK-03','least turn: a bend that already clears the floor is left exactly as it was; one that does not is turned only until the joint is ON the floor, no further',same and least and k>100,f'bends already clear, left untouched: {same}; turned ones resting exactly on the floor: {least} ({k} cases)')
a=V(0,1,0); far=V(2,1,0); m,end,over,_,_,_=FG.ik(a,far,.4,.3,V(0,1,0)); near=a+V(.02,0,0); m2,end2,over2,_,_,_=FG.ik(a,near,.4,.3,V(0,1,0)); e1=max(abs(N(m-a)-.4),abs(N(end-m)-.3)); e2=max(abs(N(m2-a)-.4),abs(N(end2-m2)-.3))
report('IK-04','a target too far or too near moves the END of the limb, never a bone: too far is reported as out of reach; too near (inside the difference of the two bones) used to leave the second bone the wrong length',e1<1e-9 and e2<1e-9 and over>0 and N(end-far)>1 and N(end2-near)>.05 and abs(over2-N(end2-near))<1e-12,f'too far: bones exact (error {e1:.1e}), out of reach by {over:.2f}; too near: bones exact (error {e2:.1e}), end {N(end2-near):.3f} from the target')
FG.P['m2 flat']=dict(hu=0.,hf=0,lean=80,LH=(.2,-.1,-.1),RH=(.2,-.1,.1),LF=(.6,0,-.06),RF=(.6,0,.06)); f=FG.Figure('dummy',1.7,[[0,0,0]],[[0,0]],[(0,'m2 flat')]); J=f.at(0.); h=1.7
bl=max(abs(N(J[s+'knee']-J[s+'hip'])-FG.THIGH*h) for s in 'LR'); bs=max(abs(N(J[s+'ankle']-J[s+'knee'])-FG.SHIN*h) for s in 'LR'); kn=min(J[s+'knee'][1] for s in 'LR')
report('IK-05','when no bend direction clears the floor (a made-up body lying with its pelvis in the ground and legs straight) the whole body rises and every limb is solved again: knees clear, bones exact, the rise is in the rig report',J['lift']>0 and kn>=.035*h-1e-9 and bl<1e-9 and bs<1e-9,f"body raised {J['lift']*h:.3f} m; lowest knee {kn:.4f} m against a floor of {.035*h:.4f} m; largest error of a leg bone's length: {max(bl,bs):.1e}")
# ---- the degenerate cases (found by Dot at 1898b04: random sampling does not land on them). The old code divided a zero vector by 1e-9 and returned a limb with bones the wrong length and nothing in the report.
def bones(a,b,l1,l2,hint,**k): m,end,over,turn,short,pole=FG.ik(V(*a),V(*b),l1,l2,V(*hint),**k); return max(abs(N(m-V(*a))-l1),abs(N(end-m)-l2)),m,end,over,pole
def old_plain(a,b,l1,l2,hint):
    a,b,hint=V(*a),V(*b),V(*hint); d=b-a; n=np.linalg.norm(d); hi=(l1+l2)*.999; n2=min(max(n,abs(l1-l2)+1e-4),hi); e=d/max(n,1e-9); end=b if n2==n else a+e*n2
    c=(l1*l1+n2*n2-l2*l2)/(2*n2); h=math.sqrt(max(0,l1*l1-c*c)); q=hint-e*(hint@e); q=q/max(np.linalg.norm(q),1e-9); m=a+e*c+q*h; return max(abs(N(m-a)-l1),abs(N(end-m)-l2))
DEG=[('pole along the limb',(0,0,0),(1,0,0),(1,0,0)),('pole against the limb',(0,0,0),(1,0,0),(-1,0,0)),('no pole at all',(0,0,0),(1,0,0),(0,0,0)),('pole along a vertical limb',(0,1,0),(0,0,0),(0,-3,0)),('pole along a slanted limb',(.2,.9,.1),(.7,.3,.5),(.5,-.6,.4))]
res=[(nm,)+bones(a,b,.6,.7,h_) for nm,a,b,h_ in DEG]; again=[bones(a,b,.6,.7,h_)[1] for nm,a,b,h_ in DEG]; oldw=max(old_plain(a,b,.6,.7,h_) for nm,a,b,h_ in DEG)
report('IK-06','the pole lies along the limb (parallel, antiparallel) or is no direction at all: both bones exact, the limb still bends (the joint is off the line), the same answer every time, and the solve says the bend direction was its own choice (pole 1)',all(r[1]<1e-12 and r[5]==1 for r in res) and all(N(r[2]-g)==0 for r,g in zip(res,again)) and all(N(np.cross(r[2]-V(*d_[1]),V(*d_[2])-V(*d_[1])))>.05 for r,d_ in zip(res,DEG)) and oldw>.05,f"largest bone error {max(r[1] for r in res):.1e} over {len(res)} cases, all flagged pole 1; negative control, the solve as it was: a bone wrong by {oldw:.3f}")
r0=bones((0,0,0),(0,0,0),.6,.7,(0,1,0)); r1=bones((.3,.4,.5),(.3,.4,.5),.6,.7,(1,0,0)); r2=bones((0,0,0),(0,0,0),.6,.6,(0,0,0)); o0=old_plain((0,0,0),(0,0,0),.6,.7,(0,1,0))
report('IK-07','both ends in one place: both bones exact, the end is moved to the nearest place the limb can reach and that distance is reported as out of reach, flagged pole 2',all(r[0]<1e-12 and r[4]==2 for r in(r0,r1,r2)) and abs(r0[3]-(.1+1e-4))<1e-9 and abs(N(r0[2]-V(0,0,0))-r0[3])<1e-12 and r1[4]==2 and o0>.05,f"bone errors {r0[0]:.1e}, {r1[0]:.1e}, {r2[0]:.1e}; end moved {r0[3]:.4f} from the target and reported as such; negative control, the solve as it was: a bone wrong by {o0:.3f}")
rnd2=random.Random(11); worst_n=0.; wrong_side=0; fb=0; n_n=0; old_n=0.
for _ in range(3000):
    a=V(rnd2.uniform(-1,1),rnd2.uniform(0,1),rnd2.uniform(-1,1)); e=V(rnd2.gauss(0,1),rnd2.gauss(0,1),rnd2.gauss(0,1)); e/=N(e); b=a+e*rnd2.uniform(.2,1.2); p_=np.cross(e,V(rnd2.gauss(0,1),rnd2.gauss(0,1),rnd2.gauss(0,1))); p_/=N(p_)
    ang=10**rnd2.uniform(-15,-2); hint=(e*math.cos(ang)+p_*math.sin(ang))*rnd2.choice((1,-1))*10**rnd2.uniform(-3,3); m,end,over,turn,short,pole=FG.ik(a,b,.6,.7,hint); n_n+=1
    worst_n=max(worst_n,abs(N(m-a)-.6),abs(N(end-m)-.7)); fb+=pole==1; old_n=max(old_n,old_plain(a,b,.6,.7,hint))
    if pole==0 and ang>1e-5: q=m-a-e*((m-a)@e); wrong_side+=(q@(hint-e*(hint@e)))<=0
report('IK-08','near the singularity: 3000 made-up limbs with the pole between a millionth of a billionth of a radian and half a degree off the limb line, at any scale: both bones exact every time; where the pole still says a side, the bend is on that side',worst_n<1e-12 and wrong_side==0 and 0<fb<n_n and old_n>.01,f"largest bone error {worst_n:.1e}; bends on the wrong side of a usable pole: {wrong_side}; treated as no usable pole: {fb} of {n_n}; negative control, the solve as it was: a bone wrong by up to {old_n:.3f}")
prev=None; big=0.; st_=set(); K=6000
for j in range(K+1):
    ay=.45-.35*j/K; m,end,over,turn,short,pole=FG.ik(V(0,ay,0),V(.82,.068,.03),.42,.42,V(.2,0,1),floor=.2); st_.add('short' if short>0 else 'turned' if turn else 'clear')
    if prev is not None: big=max(big,N(m-prev))
    prev=m
report('IK-09','continuity at the joint limit: a hip is lowered in 6000 small steps (a made-up limb and a made-up floor) so the knee goes from clear, to resting on its floor, to no direction clearing; the knee never jumps from one step to the next',st_=={'clear','turned','short'} and big<.02,f"states passed through: {sorted(st_)}; hip step {.35/K*1000:.3f} mm; largest knee step {big*1000:.2f} mm (a flip to the other side would be about {2*.42*1000*.5:.0f} mm)")
del FG.P['m2 flat']
# ---- the sample scene, every frame: the repair changes knees and elbows only
SC=planfile.load('scene34.py'); P=planfile.load('shots34.py'); N_=int(round((SC.T1-SC.T0)*SC.FPS)); real=FG.ik
def run(fn):
    FG.ik=fn
    try: return [SC.frame(SC.T0+n/SC.FPS) for n in range(N_)]
    finally: FG.ik=real
NEW=run(real); FREE=run(lambda a,b,l1,l2,hint,floor=None,hint2=None:real(a,b,l1,l2,hint,hint2=hint2))          # the same scene with no floor limit at all
def oldik(a,b,l1,l2,hint,floor=None,hint2=None):
    m,end,over,_,_,_=real(a,b,l1,l2,hint,hint2=hint2); m=m.copy(); m[1]=max(m[1],floor) if floor is not None else m[1]; return m,end,over,0.,0.,0
OLD=run(oldik); SEG=dict(thigh=('hip','knee',FG.THIGH),shin=('knee','ankle',FG.SHIN),upper=('sh','elbow',FG.UPPER),fore=('elbow','hand',FG.FORE))
def lens(FR): return max(abs(N(j[s+p]-j[s+q])/(L*SC.F[w].h)-1) for fr in FR for w,j in fr.items() for s in 'LR' for p,q,L in SEG.values())
def lowest(FR,k,fl): return min((j[s+k][1]-fl*SC.F[w].h) for fr in FR for w,j in fr.items() for s in 'LR')
moved=max(N(a[w][k]-b[w][k]) for a,b in zip(NEW,FREE) for w in a for k in('hip','neck','head','Lankle','Rankle','Lhand','Rhand','Lhip','Rhip','Lsh','Rsh')); ln,lo=lens(NEW),lens(OLD); kn,el=lowest(NEW,'knee',.035),lowest(NEW,'elbow',.02); fk=lowest(FREE,'knee',.035)
tu=[j['turn'] for fr in NEW for j in fr.values() if j['turn']]; li=[j['lift'] for fr in NEW for j in fr.values() if j['lift']]
report('LIMB-01',f'the sample scene, all {N_} frames, every figure: every thigh, shin, upper arm and forearm is its exact length; the old way shortened them',ln<1e-9 and lo>.03,f'largest error now: {ln:.1e} of the bone; negative control, the old way: {lo:.0%} short at worst')
report('LIMB-02','no knee or elbow is under its floor, and the scene without any floor limit does put knees under it (so the limit is doing the work, not luck)',kn>-1e-9 and el>-1e-9 and fk<-.01,f'lowest knee against its floor: {kn:+.4f} m, lowest elbow: {el:+.4f} m; with no limit the lowest knee is {fk:+.3f} m')
report('LIMB-03','the repair moves knees and elbows only: pelvis, spine, head, shoulders, hip joints, ankles and hands are where they are with no floor limit at all, in every frame (planted feet and held hands are untouched)',moved<1e-12 and not li,f'largest difference of any of those joints: {moved:.1e} m; frames in which the body had to rise: {len(li)}')
def bake(FR): return dict(fps=SC.FPS,unit='m',h={i:SC.F[i].h for i in SC.F},frames=[dict(J={w:{k:[float(x) for x in v] for k,v in j.items() if getattr(v,'ndim',0)==1} for w,j in fr.items()},diag={w:dict(over=float(j['over']),arm=float(j.get('overarm',0)),neck=float(j['neckyaw']),moving=False,root=[0.,0.,0.],pole=int(j.get('pole',0)),motion=str(j.get('motion',''))) for w,j in fr.items()},eye=[0,1,-5],look=[0,1,0],fov=40) for fr in FR])
def mov(FR): r=MV.check(bake(FR),P.SHOTS); return {x:sum(1 for q in r if q['rule']==x and q['verdict']=='FAIL') for x in('MOV-01','MOV-08')}
g_new,g_old,g_free=mov(NEW),mov(OLD),mov(FREE)
report('LIMB-04','the movement gate on the same three versions of the scene: repaired, no limb changes length and nothing is through the floor; the old way fails on length; with no limit the lengths hold but joints go through the ground',g_new=={'MOV-01':0,'MOV-08':0} and g_old['MOV-08']>0 and g_free['MOV-08']==0 and g_free['MOV-01']>0,f'repaired: {g_new}; the old way: {g_old}; no floor limit: {g_free}')
a=sorted(tu); report('LIMB-05','reported, not judged: how far the bend had to turn to keep a knee or an elbow off the ground. A large turn means the pose itself asks for a joint under the ground',bool(a),f'turned in {len(a)} figure-frames of {sum(len(fr) for fr in NEW)}; median {a[len(a)//2]:.0f} degrees, largest {a[-1]:.0f}; it is in the baked rig report as turn and lift')
# ---- the bend-flip and joint-speed rules of the movement gate (MOV-10, MOV-11, MOV-12), on one made-up leg. Asked for by Dot after the limb repair.
def leg(theta,phi=lambda n:0.,root=lambda n:V(0,1,0),yaw=lambda n:0.,pole=lambda n:0,n_=24,l=.45):
    """a made-up left leg hanging from a hip: theta = how far the knee is bent, phi = the side it bends to (about the leg, in the body's own frame), yaw = the whole body turned"""
    Fm=[]
    for n in range(n_):
        th=math.radians(theta(n)); ph=math.radians(phi(n)+yaw(n)); y=math.radians(yaw(n)); r=root(n); L=2*l*math.cos(th/2)
        Fm.append(dict(J={'dummy':dict(Lhip=r,Lknee=r+V(0,-L/2,0)+V(math.cos(ph),0,math.sin(ph))*l*math.sin(th/2),Lankle=r+V(0,-L,0),spine=V(0,1,0),chestf=V(math.cos(y),0,math.sin(y)))},diag={'dummy':dict(pole=pole(n))}))
    return Fm
def lm(Fm): r=MV.limb_motion(Fm,24,lambda n:'S',set()); return {x:sorted({q['verdict'] for q in r if q['rule']==x}) for x in('MOV-10','MOV-11','MOV-12')},' / '.join(q['observed'][7:95] for q in r if q['verdict']!='PASS')
walkon=lambda n:V(.05*n,1,0); T60=lambda n:60.; P_=['PASS']; F_=['FAIL']; NR=['NEEDS REVIEW']
c0,_=lm(leg(lambda n:30+40*n/23)); c1,_=lm(leg(lambda n:30+40*n/23,phi=lambda n:8.*n,root=walkon))
report('CHK-01','control: a made-up leg that bends smoothly, and one whose knee swings round slowly while the body walks on: no finding',c0==c1=={'MOV-10':P_,'MOV-11':P_,'MOV-12':P_},f'{c0}')
a1,d1=lm(leg(T60,phi=lambda n:180.*(n>=12),root=walkon)); a2,d2=lm(leg(T60,phi=lambda n:60.*(n>=12),root=walkon)); a3,d3=lm(leg(T60,phi=lambda n:60.*(n==12),root=walkon)); a4,d4=lm(leg(T60,phi=lambda n:50.*n,root=walkon))
report('CHK-02','the knee changes the side it bends to: straight to the other side in one frame, a jump of 60 degrees that stays, and 60 degrees for one frame and back, all fail; the same 50 degrees every frame, sustained, is left for a person',a1['MOV-10']==F_ and a2['MOV-10']==F_ and a3['MOV-10']==F_ and a4['MOV-10']==NR and 'other' not in d4,f'other side: {d1[:70]} | stays: {d2[:60]} | and back: {d3[:75]} | sustained: {a4["MOV-10"]}')
b1,_=lm(leg(T60,yaw=lambda n:120.*(n>=12))); b2,e2=lm(leg(T60,phi=lambda n:120.*(n>=12)))
report('CHK-03','measured in the body\'s own frame: the whole body turns 120 degrees in one frame with the leg unchanged in it, and this rule says nothing (other rules judge a body that turns that fast); the knee alone turning 120 degrees fails',b1['MOV-10']==P_ and b2['MOV-10']==F_,f'whole body turned: {b1["MOV-10"]}; knee alone: {b2["MOV-10"]}')
h1,g1=lm(leg(T60,phi=lambda n:35.*(n>=12))); h2,_=lm(leg(T60,phi=lambda n:35.*(n>=12),root=walkon))
report('CHK-04','contact-aware: with the foot and the hip still, a knee that swings 35 degrees round in one frame fails; the same 35 degrees while the body walks on does not',h1['MOV-10']==F_ and 'held still' in g1 and h2['MOV-10']==P_,f'held still: {g1[:105]}; walking on: {h2["MOV-10"]}')
f1,k1=lm(leg(lambda n:20.+90*(n>=12),root=walkon)); f2,_=lm(leg(lambda n:20.+55*(n>=12)+55*(n>=13),root=walkon)); f3,k3=lm(leg(lambda n:60.+30*(n==12),root=walkon)); f4,_=lm(leg(lambda n:40.+55*(n%2),root=walkon)); sq=lambda n:40.+36*(n>=12)+36*(n>=13); f5,k5=lm(leg(sq,root=lambda n:V(0,.9*math.cos(math.radians(sq(n))/2),0)))
report('CHK-05','a knee closes 90 degrees in one frame (2160 degrees a second): fails. 55 degrees a frame for two frames (1320): left for a person. 30 degrees out and back on a quiet leg: fails as a snap. Back and forth every frame at 55 degrees (a fast cycle): not a snap, left for a person. 36 degrees a frame (864) with the foot planted and the body dropping: left for a person',f1['MOV-11']==F_ and f2['MOV-11']==NR and f3['MOV-11']==F_ and 'snaps' in k3 and f4['MOV-11']==NR and f5['MOV-11']==NR and 'held still' in k5,f'{k1[:70]} | {f2["MOV-11"]} | {k3[:75]} | cycle {f4["MOV-11"]} | planted {f5["MOV-11"]}')
p1,q1=lm(leg(lambda n:30+40*n/23,pole=lambda n:int(n==5)))
report('CHK-06','a frame in which the rig chose the bend side itself (the plan gave none) is a finding for a person, not a silent pass',p1['MOV-12']==NR and p1['MOV-10']==P_,q1[:90])
# ---- paths: a body cannot change velocity in an instant
K=[[0,0,0],[2,10,0],[3,10,0],[5,10,6]]; GP=FG.GroundPath(K); hz=960; ts=[i/hz for i in range(int(5.5*hz))]; X=np.array([GP.at(t) for t in ts]); Vv=np.diff(X,axis=0)*hz; Aa=np.linalg.norm(np.diff(Vv,axis=0),axis=1)*hz
lin=lambda t:np.array(FG.lerp(K,t)); away=max(N(GP.at(t)-lin(t)) for t in(.3,1.0,2.5,4.0)); Xl=np.array([lin(t) for t in ts]); Al=np.linalg.norm(np.diff(np.diff(Xl,axis=0)*hz,axis=0),axis=1)*hz
report('PATH-01','a made-up path with three corners: the body never gains or loses speed faster than 7 m/s^2, and away from the corners it is exactly where and when the keys say; straight lines between keys change speed in an instant',Aa.max()<7.01 and away<1e-12 and Al.max()>1000,f'largest acceleration {Aa.max():.2f} m/s^2; furthest from the authored line away from corners {away:.1e} m; negative control, straight lines: {Al.max():.0f} m/s^2 at a key')
GS=FG.GroundPath([[0,0,0],[1,0,0,'sharp'],[2,5,0],[4,5,0]]); v0=N(GS.at(1.01)-GS.at(1.0))/.01; ve=N(GS.at(2.4)-GS.at(2.39))/.01; e_=N(GS.at(9)-V(5,0)); G1=FG.GroundPath([[0,0,0],[1,4,0]]); st=N(G1.at(.005)-G1.at(0))/.005
report('PATH-02','a key marked sharp (a blow the plan authors) changes velocity at once; a path that opens already moving is not slowed; at the last key the body comes to rest on the key',abs(v0-5)<1e-6 and ve<.01 and e_<1e-9 and abs(st-4)<1e-6,f'speed just after the sharp key {v0:.2f} m/s (authored 5); speed after the stop {ve:.3f}; distance from the last key at rest {e_:.1e} m; opening speed {st:.2f} m/s (authored 4)')
GO=FG.GroundPath([[0,0,0],[1,6,0],[1.2,6,0],[1.4,0,0],[3,0,0]]); gap=min((GO.t[i+1]-GO.h[i+1])-(GO.t[i]+GO.h[i]) for i in range(len(GO.t)-1)); Xo=np.array([GO.at(i/hz) for i in range(3*hz)]); jump=np.linalg.norm(np.diff(Xo,axis=0),axis=1).max()*hz
report('PATH-03','keys too close together for their blends: the blends are shortened to share the stretch, they never overlap, and the position has no jump',gap>-1e-12 and jump<31,f'smallest gap between neighbouring blends {gap:.1e} s; fastest the body ever moves {jump:.1f} m/s (authored 30)')
(tl,lx,lz,_),(tk,rx,rz,ak)=FG.throw(0,(0,0),.8,(-7,1)); GT=FG.GroundPath([[-1,0,0],[0,0,0,'sharp'],[tl,lx,lz,'sharp'],[tk,rx,rz,ak],[9,rx,rz]]); sp=[N(GT.at(i/hz+1/hz)-GT.at(i/hz))*hz for i in range(int(3*hz))]; fl=sp[5:int(.8*hz)-5]; dec=[(sp[i]-sp[i+48])*hz/48 for i in range(int(.82*hz),int((.8+2*(tk-tl))*hz)-60,24)]
report('PATH-04','a thrown body: one steady speed all the way through the air (nothing slows it there), then friction alone stops it after it lands, exactly at the place authored',max(fl)-min(fl)<1e-6 and all(abs(d-6.5)<.02 for d in dec) and N(GT.at(8)-V(-7,1))<1e-9,f'speed in the air {min(fl):.3f} to {max(fl):.3f} m/s; slowing after landing {min(dec):.2f} to {max(dec):.2f} m/s^2 (authored 6.5); distance from the authored resting place {N(GT.at(8)-V(-7,1)):.1e} m')
# ---- feet: a planted foot stays on its mark
def walkfeet(f,t0,t1,hz=96):
    """how far each foot moves along the ground between samples while it is down, and whether both are ever up at once"""
    slide=0.; both=0; lifts=0; up_={k:False for k in('LF','RF')}; prev=None; jump=0.
    for i in range(int((t1-t0)*hz)):
        F=f.feet(t0+i/hz); dn={k:F[k][1]<=FG.ANK*f.h+.001 for k in F}
        if prev:
            for k in F:
                d=N((F[k]-prev[0][k])*V(1,0,1)); jump=max(jump,d)
                if dn[k] and prev[1][k]: slide=max(slide,d)
                if not dn[k] and not up_[k]: lifts+=1
                up_[k]=not dn[k]
        both+=not any(dn.values()); prev=(F,dn)
    return slide*hz/24,both,lifts,jump*hz
mk=lambda path,yaw,**k:FG.Figure('dummy',1.7,path,yaw,[(0,'stand')],**k)
f=mk([[0,0,0,'sharp'],[4,2,0]],[[0,0]]); sl,both,lifts,_=walkfeet(f,0,5); ride=max(N((f.mix(t+1/24)[0][k]-f.mix(t)[0][k])*V(1,0,1)) for t in(1.,2.,3.) for k in('LF','RF')); end=max(N((f.feet(8.)[k]-f.mix(8.)[0][k])*V(1,0,1)) for k in('LF','RF'))
report('FOOT-01','a made-up body in a standing pose is moved 2 m: a foot on the ground does not slide, it stays and then steps, one foot at a time, and ends where the pose wants it; a foot that rides with the body slides the whole way',sl<1e-9 and both==0 and lifts>=4 and end<FG.Figure.TOL*1.7 and ride>.015,f'furthest a foot on the ground moves in one frame: {sl:.1e} m; steps taken: {lifts}; moments with both feet up: {both}; feet end {end:.3f} m from the pose; negative control, riding with the body: {ride:.3f} m every frame')
f=mk([[0,0,0],[9,0,0]],[[0,0],[1,0],[2.5,120],[9,120]]); sl,both,lifts,_=walkfeet(f,0,5)
report('FOOT-02','the same body turns 120 degrees on the spot: no foot pivots along the ground under it; it steps round',sl<1e-9 and both==0 and lifts>=2,f'furthest a foot on the ground moves in one frame: {sl:.1e} m; steps taken: {lifts}; moments with both feet up: {both}')
f=mk([[0,0,0,'sharp'],[4,2,0]],[[0,0]]); f.slides=[(1.,3.,'both')]; sl,both,lifts,jump=walkfeet(f,1.25,2.95); body=N(f.root(2.)-f.root(2.-1/24)); _,_,_,j2=walkfeet(f,.5,3.5)
report('FOOT-03','a skid the plan authors: inside it the feet are carried along the ground with the body, no faster; going into it and out of it no foot jumps',abs(sl-body)<1e-3 and lifts==0 and j2<3.,f'inside the skid a foot moves {sl:.4f} m a frame, the body {body:.4f} m; steps inside it: {lifts}; fastest a foot ever moves across the whole move: {j2:.2f} m/s')
FG.P['m2 low']=dict(FG.P['stand'],hu=.2,lean=60); f=FG.Figure('dummy',1.7,[[0,0,0,'sharp'],[4,2,0]],[[0,0]],[(0,'stand'),(2,'m2 low',{},.6)]); _,_,_,jump=walkfeet(f,0,4.5); late=max(N((f.feet(3.5+i/24)[k]-f.mix(3.5+i/24)[0][k])*V(1,0,1)) for i in range(6) for k in('LF','RF')); del FG.P['m2 low']
report('FOOT-04','the body drops to hands and knees while moving: its feet stop carrying it and go with the pose, settling there without a jump',jump<3. and late<.01,f'fastest a foot ever moves: {jump:.2f} m/s; once down, feet are within {late:.4f} m of the pose')
# ---- the five shots that failed the blocking gate
import blocking as BL
def frames(FR): return [dict(t=SC.T0+n/SC.FPS,J={w:{k:[float(x) for x in v] for k,v in j.items() if getattr(v,'ndim',0)==1} for w,j in fr.items()}) for n,fr in enumerate(FR)]
def blk(FR):
    F_=frames(FR); out={}
    for s_ in P.SHOTS:
        held=[b for (a,h),(b,j) in zip(s_.get('meet',[])[::2],s_.get('meet',[])[1::2])]+s_.get('falling',[])
        for r in BL.check(F_,s_,held=held)[0]:
            if r['verdict']!='PASS': out.setdefault(r['verdict'],{}).setdefault(s_['id'],[]).append(r['rule'])
    return out
def fresh():
    for f in SC.F.values(): f._src=None; f._fsrc=None
b_new=blk(NEW); gp,ft=FG.GroundPath.__init__,FG.Figure.feet
def flat(s,K,a=FG.AMAX): gp(s,K,a); s.h=[0.]*len(s.h)
FG.GroundPath.__init__=flat; FG.Figure.feet=lambda s,t:{k:s.mix(t)[0][k] for k in('LF','RF')}; fresh()
try: b_old=blk(run(real))
finally: FG.GroundPath.__init__=gp; FG.Figure.feet=ft; fresh()
nf=b_new.get('FAIL',{}); of=b_old.get('FAIL',{}); nr=b_new.get('NEEDS REVIEW',{})
nf8={k:v for k,v in nf.items() if 'BLK-08' in v}; nf={k:[r for r in v if r!='BLK-08'] for k,v in nf.items()}; nf={k:v for k,v in nf.items() if v}; of={k:[r for r in v if r!='BLK-08'] for k,v in of.items()}; of={k:v for k,v in of.items() if v}
report('SHOT-01','the sample scene through the blocking gate: no shot fails a rule of paths, stops, jumps, feet, balance or shared space; with straight-line paths and feet that ride the body (the two old faults put back) shots fail again. Limbs through bodies (BLK-08) are judged apart, in SHOT-03',not nf and len(of)>=3,f"fails now: {dict(nf) or 'none'}; negative control: {({k:sorted(set(v)) for k,v in of.items()})}")
report('SHOT-03','the sample scene through the blocking gate: in no shot does an arm or a leg pass through another person (BLK-08). It was left red, on purpose, from the day the rule was written until shots K and L were re-spaced (see SEQ-09 for the staging and its negative control); it is not to be relaxed',not nf8,f"shots that fail now: {sorted(nf8) or 'none'}")
report('SHOT-02','reported, not judged: what the blocking gate leaves for a person to look at in grey at speed',True,'; '.join(f"{k}: {', '.join(f'{r} x{v.count(r)}' for r in sorted(set(v)))}" for k,v in nr.items()) or 'nothing')
# ---- calibrated per motion (MOV-10, MOV-11): the rig says when a figure is in its run cycle; only the review levels move, never a hard limit
def asrun(Fm):
    for f in Fm: f['diag']['dummy']['motion']='run'
    return Fm
pop=lambda n:60. if n==12 else 0.; flip=lambda n:100. if n>=12 else 0.; fast=lambda n:30+(55*(n-10) if 10<=n<=12 else 110 if n>12 else 0); slam=lambda n:30+(90 if n>=12 else 0)
r1,_=lm(leg(T60,phi=pop,root=walkon)); r2,_=lm(asrun(leg(T60,phi=pop,root=walkon))); r3,_=lm(asrun(leg(T60,phi=flip,root=walkon))); r4,_=lm(leg(fast,root=walkon)); r5,_=lm(asrun(leg(fast,root=walkon))); r6,_=lm(asrun(leg(slam,root=walkon)))
report('CHK-07','calibrated per motion: a knee turning 60 degrees for one frame and back fails on a figure the rig does not report as running, and is within the run cycle on one it does; a knee changing sides by 100 degrees in one frame fails in the run cycle too. A knee closing at 1320 degrees a second is left for a person outside the run cycle and passes inside it; 2160 fails inside it',r1['MOV-10']==F_ and r2['MOV-10']==P_ and r3['MOV-10']==F_ and r4['MOV-11']==NR and r5['MOV-11']==P_ and r6['MOV-11']==F_,f"60 degree pop: not running {r1['MOV-10']}, running {r2['MOV-10']}; 100 degrees, running {r3['MOV-10']}; 1320 a second: not running {r4['MOV-11']}, running {r5['MOV-11']}; 2160 running {r6['MOV-11']}")
gs=MV.check(bake(NEW),P.SHOTS); lim=lambda rs:{x:sorted({q['verdict'] for q in rs if q['rule']==x}) for x in('MOV-10','MOV-11','MOV-12')}; g0=lim(gs)
BRK=[{w:dict(j) for w,j in fr.items()} for fr in NEW]; n0=int(round((26.6-SC.T0)*SC.FPS))
for fr in BRK[n0:]:
    j=fr['fourth']; a_,k_,e_=j['Lhip'],j['Lknee'],j['Lankle']; ax=(e_-a_)/N(e_-a_); c_=a_+ax*((k_-a_)@ax); j['Lknee']=c_-(k_-c_)                # the fault, for the negative control: from one frame on, his left knee is on the other side of the leg
g1=lim(MV.check(bake(BRK),P.SHOTS)); nrs=sorted({(q['shot'],q['rule']) for q in gs if q['rule'] in('MOV-10','MOV-11','MOV-12') and q['verdict']=='NEEDS REVIEW'})
report('SEQ-01','the sample scene, every frame, every figure: no knee or elbow changes the side it bends to in one frame, none snaps, and the rig never had to choose a bend side itself; with one knee put on the other side of its leg from one frame on (the fault put back) the gate fails',not any('FAIL' in v for v in g0.values()) and g0['MOV-12']==P_ and 'FAIL' in g1['MOV-10'],f"sample: {g0}; left for a person: {nrs or 'nothing'}; negative control: {g1['MOV-10']}")
# ---- getting up off the ground (shot N) and coming out of the haze (shot O)
ANKY=lambda w:FG.ANK*SC.F[w].h+.004
def ground(FR,w,a,b):
    """the furthest a foot that is on the ground moves along it between two frames, frames a to b"""
    m=0.
    for x,y in zip(FR[a:b],FR[a+1:b+1]):
        if w in x and w in y:
            for k in('Lankle','Rankle'):
                if x[w][k][1]<=ANKY(w) and y[w][k][1]<=ANKY(w): m=max(m,N((y[w][k]-x[w][k])*V(1,0,1)))
    return m
fN=lambda t:int(round((t-SC.T0)*SC.FPS)); nN=[s_ for s_ in P.SHOTS if s_['id']=='N'][0]; a_,b_=fN(nN['t'][0]),fN(nN['t'][1])-1; c_=fN([s_ for s_ in P.SHOTS if s_['id']=='O'][0]['t'][1])-1; up=[w for w in NEW[a_] if NEW[c_][w]['hip'][1]>NEW[a_][w]['hip'][1]+.1]
gl={w:ground(NEW,w,a_,c_) for w in up}; hy=[fr['hero']['hip'][1] for fr in NEW[a_:b_+1]]; fc=[fr['hero']['face'] for fr in NEW[a_:b_+1]]; tn=[k for k in range(1,len(fc)) if math.degrees(math.acos(max(-1,min(1,float(fc[k]@fc[k-1])))))>1]; low=max(hy[k] for k in tn)/SC.F['hero'].h if tn else 9
report('SEQ-02','shots N and O, getting up: every figure that rises does it with no foot sliding on the ground (a foot that changes place is lifted and put down), and the hero turns round while he is still low, before he stands',max(gl.values())<.02 and len(up)>=3 and low<.42 and hy[-1]/SC.F['hero'].h>.48,f"rising: {', '.join(up)}; furthest a foot on the ground moves in one frame: {max(gl.values())*100:.1f} cm; the hero's pelvis is at most {low:.2f} of his height while he turns, {hy[-1]/SC.F['hero'].h:.2f} at the end of the shot")
def lowfig(step):
    f=FG.Figure('t',1.8,[[0,0,0]],[[0,0]],[[0,'elbows'],[1.0,'dig',{},.4]+(['step'] if step else [])]); sl=0.; hi=0.; pv=None
    for i in range(int(1.5*96)):
        j=f.at(i/96,{}); q={k:j[k] for k in('Lankle','Rankle')}
        if pv:
            for k in q:
                if q[k][1]<=FG.ANK*1.8+.004 and pv[k][1]<=FG.ANK*1.8+.004: sl+=N((q[k]-pv[k])*V(1,0,1))
                hi=max(hi,q[k][1]-FG.ANK*1.8)
        pv=q
    return sl,hi
s0,h0=lowfig(False); s1,h1=lowfig(True)
report('FOOT-05','a body low to the ground changes pose and its feet change place (a made-up figure going from its elbows to a crouch): marked step in the plan, each foot is lifted and put down; unmarked (the old way) the feet are dragged along the ground',s1<.03 and h1>.01 and s0>.15,f'marked step: {s1*100:.1f} cm along the ground in all, lifted {h1*100:.1f} cm; unmarked: {s0*100:.1f} cm along the ground')
import continuity as CN
def cf(seen,forms=True,n_=60):
    fr=[dict(t=n/24,eye=[0,1.5,-6],look=[0,1,0],fov=40,J={'a':{k:[0,y,0] for k,y in(('head',1.7),('hip',1.),('Lhand',1.),('Rhand',1.))},**({'b':{k:[1+.03*(n-10),y,2] for k,y in(('head',1.7),('hip',1.),('Lhand',1.),('Rhand',1.))}} if n>=10 else {})},diag={'b':dict(seen=seen(n))}) for n in range(n_)]
    r=CN.check(fr,[dict(id='S',t=(0,n_/24),focus='a',enter=[dict(who='b',cause='a shape forms in the haze',panel='made up',**(dict(forms=(10/24,2.)) if forms else {}))])])
    return {x:sorted({q['verdict'] for q in r if q['rule']==x}) for x in('PRES-02','PRES-03')},' / '.join(q['observed'] for q in r if q['rule']=='PRES-03')
sm=lambda N_:(lambda n:(lambda u:u*u*(3-2*u))(min(1.,max(0.,(n-10)/N_))))
e1,o1=cf(sm(36)); e2,o2=cf(lambda n:1.); e3,o3=cf(sm(6)); e4,o4=cf(lambda n:1.,forms=False); e5,o5=cf(lambda n:.5+.5*sm(36)(n))
report('PRES-03','someone the plan says forms out of the haze (a made-up shot): fading up over 36 frames passes this rule and is still left for a person by PRES-02; at full strength on the first frame, up in 6 frames, or starting half visible all fail (the plan says he forms, the data has him pop); with no forms in the plan and full strength at once it is left for a person, and the finding says the data shows nothing',e1=={'PRES-02':NR,'PRES-03':P_} and e2['PRES-03']==F_ and e3['PRES-03']==F_ and e5['PRES-03']==F_ and e4['PRES-03']==NR and 'nothing in the data' in o4,f"36 frames: {e1}; at once: {e2['PRES-03']}; 6 frames: {e3['PRES-03']} ({o3[:80]}); half visible: {e5['PRES-03']}; undeclared: {e4['PRES-03']}")
nO=[s_ for s_ in P.SHOTS if s_['id']=='O'][0]; k0=next(n for n,fr in enumerate(NEW) if 'younghoon' in fr); yv=[N((NEW[n+1]['younghoon']['hip']-NEW[n]['younghoon']['hip'])*V(1,0,1))*SC.FPS for n in range(k0,fN(31.6))]; sn=[SC.seen('younghoon',SC.T0+n/SC.FPS) for n in range(k0,len(NEW))]; full=next(n for n,v in zip(range(k0,len(NEW)),sn) if v>=.999); gy=ground(NEW,'younghoon',k0,fN(31.6))
report('SEQ-03','shot O, the man in the haze: he is first there inside shot O, already walking, as faint as nothing; he grows no faster than the gate allows and is at full strength only in the shot the chapter shows him in (006_006); he never jumps and his feet do not slide',nO['t'][0]<=SC.T0+k0/SC.FPS<nO['t'][1] and sn[0]<=.01 and max(b-a for a,b in zip(sn,sn[1:]))<=CN.FORMSTEP and min(yv[:12])>.4 and max(yv)<2. and gy<.02 and 29.8<=SC.T0+full/SC.FPS<31.6 and SC.seen('younghoon',nO['t'][1])<.5,f"first frame {k0} ({SC.T0+k0/SC.FPS:.2f} s) at strength {sn[0]:.2f}, walking at {yv[0]:.2f} m/s; strength at the end of shot O {SC.seen('younghoon',nO['t'][1]):.2f}; full at {SC.T0+full/SC.FPS:.2f} s; largest growth in one frame {max(b-a for a,b in zip(sn,sn[1:])):.3f}; fastest {max(yv):.2f} m/s; furthest a planted foot moves in a frame {gy*100:.1f} cm")
# ---- someone who enters part-way through a shot is judged by the blocking gate like anyone else
def part(jump):
    body=lambda x:{k:[x+dx,y,2.+dz] for k,(dx,y,dz) in dict(hip=(0,.95,0),neck=(0,1.5,0),head=(0,1.7,0),Lankle=(0,.07,-.1),Rankle=(0,.07,.1),Lhand=(0,.9,-.2),Rhand=(0,.9,.2)).items()}
    fr=[dict(t=n/24,J={'a':body(0.),**({'b':body(3.+(1.2 if jump and n>=20 else 0.))} if n>=10 else {})}) for n in range(36)]
    r,_,_,who=BL.check(fr,dict(id='S',t=(0,1.5)),held=[]); return sorted({(q['rule'],q['verdict']) for q in r if q['observed'].startswith('b:') and q['verdict']!='PASS'}),who,sum(1 for q in r if q['observed'].startswith('b:'))
p0,w0,n0_=part(False); p1,w1,n1_=part(True)
report('BLK-PART','someone who enters part-way through a shot (a made-up shot, a second figure there from frame 10): the blocking gate judges them for the frames they are in. Standing still they pass; jumping 1.2 m in one frame they fail. Before, only people there for the whole shot were looked at',not p0 and n0_>=3 and 'b' in w0 and ('BLK-04','FAIL') in p1,f"standing: {n0_} checks on the newcomer, none failing; jumping: {p1}")
yo=[q for s_ in P.SHOTS if s_['id']=='O' for q in BL.check(frames(NEW),s_,held=[])[0] if q['observed'].startswith('younghoon')]
report('SEQ-04','shot O: the man in the haze is now judged by the blocking gate from his first frame (speed, jumps, planted feet), and passes',len(yo)>=3 and all(q['verdict']=='PASS' for q in yo),f"{[(q['rule'],q['verdict']) for q in yo]}")
# ---- asked for by Dot at a1598d5: a nearly straight limb has no bend side to flip; motion is judged across cuts; exact acceleration at path keys
st1,_=lm(leg(lambda n:6.,phi=lambda n:180. if n>=12 else 0.,root=walkon)); st2,_=lm(leg(lambda n:40.,phi=lambda n:180. if n>=12 else 0.,root=walkon))
report('CHK-08','control: on a nearly straight leg (bent 6 degrees) the side it bends to is not defined, so swapping it says nothing and is not called a flip; the same swap on a leg bent 40 degrees fails',st1['MOV-10']==P_ and st2['MOV-10']==F_,f'bent 6 degrees: {st1["MOV-10"]}; bent 40 degrees: {st2["MOV-10"]}')
def lmcut(Fm,gap=0.):
    for n,f in enumerate(Fm): f['t']=n/24+(gap if n>=12 else 0.)
    r=MV.limb_motion(Fm,24,lambda n:'A' if n<12 else 'B',set()); return sorted({q['verdict'] for q in r if q['rule']=='MOV-10'}),sorted({q['shot'] for q in r if q['rule']=='MOV-10' and q['verdict']=='FAIL'})
x1,s1_=lmcut(leg(T60,phi=flip,root=walkon)); x2,_=lmcut(leg(T60,phi=flip,root=walkon),gap=2.)
report('CHK-09','across a cut: a knee that changes sides on the very frame the shot changes (time running on) fails, and the finding is on the new shot; where two seconds really pass between the two frames nothing is compared',x1==F_ and s1_==['B'] and x2==P_,f'on a cut: {x1}, reported on shot {s1_}; across a gap of 2 s: {x2}')
def sweep(h2):
    """an arm of two bones whose hand passes straight through the line of its hint, in 2000 small steps: the largest jump of the elbow between steps"""
    a=V(0,1.4,0); hint=V(0,-.6,-.7); hn=hint/N(hint); side=np.cross(hn,V(1,0,0)); side/=N(side); pv=None; big=0.; far=0.
    for i in range(2001):
        th=math.radians(-40+80*i/2000); d=hn*math.cos(th)+side*math.sin(th); m,_,_,_,_,pl=FG.ik(a,a+d*.5,.3,.27,hint,hint2=h2); m0=FG.ik(a,a+d*.5,.3,.27,hint)[0]
        if pv is not None: big=max(big,N(m-pv))
        if abs(math.degrees(th))>=25.01: far=max(far,N(m-m0))
        pv=m
    return big,far
j_new,f_new=sweep(V(1,.6,0)); j_old,_=sweep(None)
report('IK-10','an arm swings straight through the line of its bend hint (a made-up arm, 2000 steps of 0.04 degree): with the second hint the elbow never jumps; with one hint (the old way) it flips to the other side in a single step. More than 25 degrees from that line the two give exactly the same elbow',j_new<.004 and j_old>.2 and f_new<1e-12,f'largest elbow step with the second hint: {j_new*1000:.2f} mm; with one hint: {j_old*1000:.0f} mm; largest difference beyond 25 degrees: {f_new:.1e} m')
def staged(keys,fn):
    """the whole sample with some figures' pose keys, path or yaw replaced, solved with fn; everything is put back afterwards"""
    old={(w,a):getattr(SC.F[w],a) for w in keys for a in keys[w]}
    try:
        for w in keys:
            for a,v in keys[w].items(): setattr(SC.F[w],a,v)
        return run(fn)
    finally:
        for (w,a),v in old.items(): setattr(SC.F[w],a,v)
_hh=SC.F['hero'].hands; _oh=[x for x in _hh if x[3]!='younghoon']+[(36.94,99,'LH','younghoon',lambda J:J['Lhand']),(36.8,99,'RH','younghoon',lambda J:J['neck']-J['spine']*.26-J['chestf']*.13+J['chestr']*.02)]      # the hero's holds on him as they were then
hk=SC.F['hero'].poses; yk=SC.F['younghoon'].poses; yp=SC.F['younghoon'].path; i_=next(i for i,k in enumerate(hk) if k[0]>36.8); j_=next(i for i,k in enumerate(yk) if k[0]>36.6)
OLDV=dict(hero=dict(hands=_oh,poles=[x for x in getattr(SC.F['hero'],'poles',[]) if x[3]=='ponytail'],poses=hk[:i_]+[[37.0,'carry',dict(hu=.425,lean=10),.26],[37.55,'carry',{},.5],[38.6,'carry',dict(hu=.485,lean=10),.9]]),younghoon=dict(poses=yk[:j_]+[[37.1,'carried',{},.36],[38.7,'carried',dict(hu=.42,lean=47),.9]],path=[k for k in yp if k[0]<36]+[[36.66,-21.3,3.22],[37.1,-21.8,2.68]]+[k for k in yp if k[0]>38],yaw=[k for k in SC.F['younghoon'].yaw if k[0]<36]+[[36.7,262]],hands=[],poles=[]))      # the catch as it was staged when the fault was found
onehint=lambda a,b,l1,l2,hint,floor=None,hint2=None:real(a,b,l1,l2,hint,floor=floor); fnd=lambda FR:[q for q in MV.check(bake(FR),P.SHOTS) if q['rule']=='MOV-10' and q['verdict']=='FAIL']
g2=fnd(staged(OLDV,onehint)); g3=fnd(staged(OLDV,real))
# ---- the shield and the throw, K and L (26 Dec): he stood so close that his forearm and thigh lay inside her, and the grip was let go and taken again mid-pull
_pp=SC.F['ponytail'].path; _Y=np.array([0,1,0.])
OLDKL=dict(ponytail=dict(path=[k for k in _pp if k[0]<22]+[[22.6,-17.95,1.75],[23.05,-18.1,1.8,'sharp'],*FG.throw(23.05,(-18.1,1.8),23.9,(-25.6,1.6))]),hero=dict(hands=[(14.62,22.3,'LH','ponytail',lambda J:J['neck']-J['spine']*.05+J['chestf']*.02+_Y*.09),(22.65,24.12,'LH','ponytail',lambda J:J['neck']-J['spine']*.2-J['chestf']*.12-J['chestr']*.08)]+[x for x in _hh if x[3]=='younghoon'],poles=[((x[0],24.12,*x[2:]) if x[3]=='ponytail' else x) for x in getattr(SC.F['hero'],'poles',[])]))      # as it was staged when the fault was found
def kl(FR):
    F_=frames(FR); ns=[n for n in range(fN(21.6),fN(24.3)) if 'hero' in F_[n]['J'] and 'ponytail' in F_[n]['J']]; T=BL.through_all(F_,ns,'hero','ponytail'); bad=sorted((l,k,round(o['d'],3),o['fail'][0],o['fail'][-1]) for (l,k),o in T.items() if o['fail'])
    hold=[float(N(FR[n]['hero']['Lhand']-FR[n]['ponytail']['neck'])) for n in range(fN(15.0),fN(23.9))]; side=min(float(N((FR[n]['hero']['hip']-FR[n]['ponytail']['hip'])[[0,2]])) for n in ns)
    return dict(bad=bad,near=min(o['d'] for o in T.values()),hold=max(hold),side=side)
k_new=kl(NEW); k_old=kl(staged(OLDKL,real))
report('SEQ-09','shots K and L, the shield and the throw: through the pull, the shield, the flight and the landing no limb of the hero comes nearer than 0.06 m to the middle of her trunk or 0.07 m to the middle of her head; his hand never leaves the back of her collar from the catch to the landing (one grip, on her back, not inside it); their hips are never nearer than half a metre across the ground. Negative control: the staging as it was (0.41 m apart, two holds with a gap between them, the second aimed inside her trunk) puts his forearm and his thigh inside her',not k_new['bad'] and k_new['hold']<.16 and k_new['side']>=.5 and len({b[0] for b in k_old['bad']})>=2 and k_old['hold']>.2,f"now: nearest any limb comes {k_new['near']:.3f} m; hand never more than {k_new['hold']:.2f} m from her neck joint; hips {k_new['side']:.2f} m apart at closest. As it was: {k_old['bad']}; hand up to {k_old['hold']:.2f} m from her neck; hips {k_old['side']:.2f} m")
report('SEQ-05','the fault that judging across cuts found, kept as a case: the catch as it was then staged, with arms solved the old way (one hint), has an elbow swinging round on a held hand exactly on the cut into the last shot, which the same-shot rule used to hide. The same staging with the second hint has none',len(g2)>=1 and all('elbow' in q['observed'] for q in g2) and not g3,('; '.join(f"shot {q['shot']}: {q['observed'][:110]}" for q in g2) or 'nothing found')+f'; with the second hint: {len(g3)} finding(s)')
GPx=FG.GroundPath([[0,0,0],[1,6,0],[1.2,6,0],[1.4,0,0],[3,0,0]]); rp=GPx.report(); hz2=9600; Xs=np.array([GPx.at(i/hz2) for i in range(3*hz2)]); acc=np.linalg.norm(np.diff(Xs,2,axis=0),axis=1)*hz2*hz2; ex=max(k['accel'] or 0 for k in rp)
def pth(K,forces=(),who='b'):
    g=FG.GroundPath(K); return sorted({q['verdict'] for q in BL.paths(dict(paths={who:g.report()},frames=[dict(t=0.)]),[dict(id='S',t=(0,9),forces=list(forces))])})
sq=[[0,0,0],[1,6,0],[1.2,6,0],[1.4,0,0],[3,0,0]]; ok_=[[0,0,0],[2,6,0],[4,6,0],[6,0,0],[8,0,0]]; pl=[[0,0,0],[4,12,0,12.],[8,12,0]]      # walking at 3 m/s, stopped at 12 m/s^2 at the key at 4 s
push=dict(name='a made-up wind',on=['b'],t=(3.8,4.3),dir=(-1,0,0),accel=8.); wrong=dict(push,dir=(1,0,0)); weak=dict(push,accel=2.); late_=dict(push,t=(4.0,4.3))
v=[pth(ok_),pth(sq),pth(sq,[dict(push,t=(0,9))]),pth(pl),pth(pl,[push]),pth(pl,[wrong]),pth(pl,[weak]),pth(pl,[late_])]; nopath=sorted({q['verdict'] for q in BL.paths(dict(frames=[dict(t=0.)]),[])})
report('PATH-05','acceleration at path keys, exactly: the rig\'s own figure agrees with the path sampled 9600 times a second. Keys with room pass. Keys squeezed together fail, with or without a force (never planned). A key the plan allows 12 m/s^2 fails with no force, is left for a person inside a force that pushes the same way and is strong enough, and fails if the force points the other way, is too weak, or does not cover the whole blend. Data with no path report is left for a person, not passed',abs(ex-acc.max())/ex<.01 and v==[P_,F_,F_,F_,NR,F_,F_,F_] and nopath==NR,f'reported {ex:.2f} m/s^2, sampled {acc.max():.2f}; room {v[0]}; squeezed {v[1]}, in a force {v[2]}; planned, no force {v[3]}; planned in a force {v[4]}; force the other way {v[5]}; too weak {v[6]}; blend not covered {v[7]}; no report {nopath}')
smp=BL.paths(dict(paths={i:SC.F[i].pathreport() for i in SC.F},frames=[dict(t=SC.T0)]),P.SHOTS)
report('PATH-06','the sample scene: no ground path asks for more than its keys allow; what the plan allows above 7 m/s^2 is inside its authored force and listed for a person',not any(q['verdict']=='FAIL' for q in smp),'; '.join(f"{q['observed'][:95]}" for q in smp if q['verdict']!='PASS')[:600] or 'nothing over 7 m/s^2')
# ---- asked for by Dot at bd19eaa: a limb the checker cannot measure is missing evidence, never a silent pass (MOV-13)
import copy as _cp
def whole(Fm):
    """the made-up leg given the rest of a body: the other leg and two bent arms, so all four limbs can be measured"""
    Fm=_cp.deepcopy(Fm)
    for f in Fm:
        j=f['J']['dummy']; d=V(0,0,.2); u=V(0,.5,0)
        j.update(Rhip=j['Lhip']+d,Rknee=j['Lknee']+d,Rankle=j['Lankle']+d,Lsh=j['Lhip']+u,Lelbow=j['Lhip']+u+V(.05,-.25,-.05),Lhand=j['Lhip']+u+V(.2,-.4,0),Rsh=j['Lhip']+u+d,Relbow=j['Lhip']+u+d+V(.05,-.25,.05),Rhand=j['Lhip']+u+d+V(.2,-.4,0))
    return Fm
def m13(Fm):
    r=MV.limb_motion(Fm,24,lambda n:'S',set()); g=lambda x:sorted({q['verdict'] for q in r if q['rule']==x}); return g('MOV-13'),g('MOV-10'),' / '.join(q['observed'][:80] for q in r if q['rule']=='MOV-13' and q['verdict']!='PASS')
def broke(fn,th=T60):
    Fm=whole(leg(th,root=walkon)); fn(Fm); return m13(Fm)
def nojoint(Fm):
    for f in Fm[12:]: del f['J']['dummy']['Lknee']
def nolength(Fm): Fm[9]['J']['dummy']['Rknee']=Fm[9]['J']['dummy']['Rhip'].copy()
def nofront(Fm):
    for f in Fm[5:9]: f['J']['dummy']['chestf']=f['J']['dummy']['spine'].copy()
def nobody(Fm):
    for f in Fm: del f['J']['dummy']['spine'],f['J']['dummy']['chestf']
def backwards(Fm):
    j=Fm[12]['J']['dummy']
    for k in('Lknee','Lankle'): j[k]=2*j['Lhip']-j[k]
g0=m13(whole(leg(T60,root=walkon))); g1=broke(nojoint); g2=broke(nolength); g3=broke(nofront); g4=broke(nobody); g5=broke(backwards); g6=m13(leg(T60,root=walkon)); g7=m13(whole(leg(lambda n:6.,phi=lambda n:180. if n>=12 else 0.,root=walkon)))
report('CHK-10','a limb that cannot be measured is never a pass. Control: a whole made-up body passes. A knee missing from the data, and a thigh with no length: FAIL. A chest pointing along the spine: left for a person. A body with no spine or chest at all (before, every limb was skipped and the gate passed): FAIL, and a second finding says no limb was compared. A body that has only one leg in the data: FAIL. A bent leg that points the opposite way in the next frame: MOV-10 fails. The one exception stays: a nearly straight leg whose side swaps raises nothing',g0[0]==P_ and g1[0]==F_ and g2[0]==F_ and g3[0]==NR and g4[0]==['FAIL','NEEDS REVIEW'] and g6[0]==F_ and g5[1]==F_ and g7[0]==P_ and g7[1]==P_,f'whole body {g0[0]}; no knee {g1[0]} ({g1[2][:60]}); no length {g2[0]}; no front {g3[0]} ({g3[2][:70]}); no spine or chest {g4[0]}; one leg only {g6[0]}; reversed leg: MOV-10 {g5[1]}; nearly straight: MOV-13 {g7[0]}, MOV-10 {g7[1]}')
e0=MV.limb_motion([dict(J={'dummy':dict(hip=V(0,1,0))},diag={}) for n in range(6)],24,lambda n:'S',set()); e1=sorted({q['verdict'] for q in e0 if q['rule']=='MOV-13'}); e2=MV.limb_motion(bake(NEW)['frames'],24,lambda n:'S',set()); e3=[q for q in e2 if q['rule']=='MOV-13']
report('CHK-11','what was compared is stated, not assumed: data in which no limb can be compared at all does not pass MOV-10 to MOV-13 by default, and the sample\'s pass says how many limb comparisons it rests on',e1==['FAIL','NEEDS REVIEW'] and len(e3)==1 and e3[0]['verdict']=='PASS' and 'limb comparisons' in e3[0]['observed'],f"nothing to compare: MOV-13 {e1}; the sample: {e3[0]['observed']}")
# ---- shots L and V posed in grey (Dot, 05:15): the thrown bodies act in the air and land hands first; the catch shows the weight changing hands
def swap(keys,a,b):
    """the sample's frames a..b with some figures' pose keys replaced (a negative control), then put back"""
    old={w:SC.F[w].poses for w in keys}
    try:
        for w,k in keys.items(): SC.F[w].poses=k
        return {n:SC.frame(SC.T0+n/SC.FPS) for n in range(a,b+1)}
    finally:
        for w,k in old.items(): SC.F[w].poses=k
THROWN=['hero','ponytail','topknot','spiky','fourth','fifth']; fa,fb,fc_=fN(23.1),fN(23.85),fN(24.9)
def acts(FR,w,b=None): R=range(fa,(b or fb)+1); return max(max(N(FR[n][w][k]-FR[n][w]['hip']) for n in R)-min(N(FR[n][w][k]-FR[n][w]['hip']) for n in R) for k in('Lhand','Rhand','Lankle','Rankle'))/SC.F[w].h
def leans(FR,w,b):
    A=[math.degrees(math.acos(max(-1,min(1,float((FR[n][w]['neck']-FR[n][w]['hip'])[1]/N(FR[n][w]['neck']-FR[n][w]['hip'])))))) for n in range(fa,b+1)]; return max(A)-min(A)     # how much the trunk tips, degrees
def handsfirst(FR,w):
    h=SC.F[w].h; rest=FR[fc_][w]['hip'][1]; n=next((n for n in range(fa,fc_) if min(FR[n][w]['Lhand'][1],FR[n][w]['Rhand'][1])<=.045*h),None); return n is not None and FR[n][w]['hip'][1]>rest+.05*h
def tips(FR,w): return max(math.degrees(math.asin(max(-1,min(1,float((FR[n][w]['hip']-FR[n][w]['neck'])[1]/N(FR[n][w]['hip']-FR[n][w]['neck'])))))) for n in range(fa,fc_))     # how far the chest is below the pelvis, degrees under level
ac={w:acts(NEW,w) for w in THROWN}; hf_=[w for w in THROWN if handsfirst(NEW,w)]; tp=max(tips(NEW,w) for w in THROWN); dn=max(NEW[fc_][w]['hip'][1]/SC.F[w].h for w in THROWN)
fe=fN(23.6); statue=swap(dict(hero=[k for k in SC.F['hero'].poses if k[1] not in('struck','wrap','brace','touch','downed')],ponytail=[k for k in SC.F['ponytail'].poses if k[1] not in('jolt','tuck','untuck','touch','crash','slide')]),0,fe); st={w:leans(statue,w,fe) for w in('hero','ponytail')}; early=min(leans(NEW,w,fe) for w in('hero','ponytail'))
report('SEQ-06','shot L, the blast: every thrown body acts in the air (hands and feet move against the pelvis, not a held pose carried along), puts its hands down before its body is down, never turns head-under, and ends on the ground. Negative control: the hero and the disciple with their old keys are carried through the air as one held pose',min(ac.values())>.08 and early>12 and len(hf_)==6 and tp<15 and dn<.16 and max(st.values())<2,f"least movement of a hand or foot against the pelvis in the air: {min(ac.values()):.2f} of body height ({min(ac,key=ac.get)}); hands down first: {len(hf_)} of 6; furthest the chest goes under the pelvis: {tp:.0f} degrees; highest pelvis at 24.9 s: {dn:.2f} of height; up to 23.6 s the trunks of the pair tip through {early:.0f} degrees or more, with the old keys {max(st.values()):.1f}")
def catch(FR):
    hh,yh=SC.F['hero'].h,SC.F['younghoon'].h; H=lambda t:FR[fN(t)]['hero']['hip'][1]/hh; Y=lambda t:FR[fN(t)]['younghoon']['hip'][1]/yh
    ym=min(range(fN(36.7),fN(37.25)+1),key=lambda n:FR[n]['younghoon']['hip'][1]); hm=min(range(fN(36.8),fN(37.5)+1),key=lambda n:FR[n]['hero']['hip'][1])
    wide=N((FR[hm]['hero']['Lankle']-FR[hm]['hero']['Rankle'])*V(1,0,1)); stand=N((FR[fN(39.2)]['hero']['Lankle']-FR[fN(39.2)]['hero']['Rankle'])*V(1,0,1))
    return dict(fall=Y(36.6)-FR[ym]['younghoon']['hip'][1]/yh,sink=H(36.6)-FR[hm]['hero']['hip'][1]/hh,order=hm-ym,lift_h=H(38.3)-FR[hm]['hero']['hip'][1]/hh,lift_y=Y(38.1)-FR[ym]['younghoon']['hip'][1]/yh,wide=wide/max(stand,1e-6))
def seg2(p1,q1,p2,q2): return min(N(p1+(q1-p1)*a-p2-(q2-p2)*b) for a in np.linspace(0,1,11) for b in np.linspace(0,1,11))
cg=catch(NEW); gap=min(seg2(NEW[n]['hero']['hip'],NEW[n]['hero']['neck'],NEW[n]['younghoon']['hip'],NEW[n]['younghoon']['neck']) for n in range(fN(35.9),fN(39.6)))
oldc_=staged({w:dict(poses=OLDV[w]['poses']) for w in OLDV},real); oc=catch(oldc_)
report('SEQ-07','shot V, the catch: the falling man drops before he is held, the hero sinks under the weight after it arrives and on a wider base than he stands on, then both rise together; their torsos never share space. Negative control: with the old keys the falling man never drops, he is lifted as he arrives',cg['fall']>.04 and cg['sink']>.05 and cg['order']>=0 and cg['lift_h']>.04 and cg['lift_y']>.08 and cg['wide']>1.3 and gap>=.16 and oc['fall']<.02,f"he drops {cg['fall']:.2f} of his height; the hero sinks {cg['sink']:.2f} of his, {cg['order']} frame(s) after, feet {cg['wide']:.1f} times as wide as when he stands; then they rise {cg['lift_h']:.2f} and {cg['lift_y']:.2f}; closest the torsos come: {gap:.2f} m; old keys: he drops {oc['fall']:.2f}")
# ---- BLK-08: no arm or leg through another person (26 Dec: in the carry the injured man's arm lay through the hero's chest for sixty frames and the hero's through his, and every gate passed: only the two trunks were compared)
def thru(elbow,hand):
    body=lambda x:{k:[x+dx,y,2.+dz] for k,(dx,y,dz) in dict(hip=(0,.95,0),neck=(0,1.5,0),head=(0,1.7,0),Lankle=(0,.07,-.1),Rankle=(0,.07,.1),Lhand=(0,.9,-.2),Rhand=(0,.9,.2)).items()}
    a=body(0.); a.update(Lsh=[.15,1.45,2.],Lelbow=list(elbow),Lhand=list(hand)); fr=[dict(t=n/24,J={'a':a,'b':body(.5)}) for n in range(12)]
    return sorted({(q['verdict'],q['observed'].split("'s ")[-1]) for q in BL.check(fr,dict(id='S',t=(0,.5)),held=[])[0] if q['rule']=='BLK-08' and q['observed'].startswith('a:')})
t1=thru((.5,1.3,2.),(.8,1.3,2.)); t2=thru((.3,1.3,1.8),(.55,1.3,1.82)); t3=thru((.3,1.3,1.92),(.7,1.3,1.92)); t4=thru((.3,1.3,1.75),(.5,1.3,1.9)); t5=thru((.3,1.7,2.),(.7,1.7,2.))
report('BLK-08a','a made-up pair: an arm straight through the other trunk fails; the same arm bent round behind it passes; one passing 0.08 m from its middle is left for a person; a hand laid on the chest passes (the hand end of a forearm is not counted); an arm through the head fails',('FAIL','trunk') in t1 and all(v=='PASS' for v,_ in t2) and ('NEEDS REVIEW','trunk') in t3 and not any(v=='FAIL' for v,_ in t3) and all(v=='PASS' for v,_ in t4) and ('FAIL','head') in t5,f"through: {t1}; round behind: {t2}; 0.08 m: {t3}; hand on chest: {t4}; through the head: {t5}")
def thru2():      # two limbs of a inside b at once: the forearm for frames 3 to 8 only, the thigh throughout
    body=lambda x:{k:[x+dx,y,2.+dz] for k,(dx,y,dz) in dict(hip=(0,.95,0),neck=(0,1.5,0),head=(0,1.7,0),Lankle=(0,.07,-.1),Rankle=(0,.07,.1),Lhand=(0,.9,-.2),Rhand=(0,.9,.2)).items()}; fr=[]
    for n in range(12):
        a=body(0.); a.update(Lsh=[.15,1.45,2.],Lhip=[.05,.95,1.95],Lknee=[.75,1.15,2.],Lankle=[.78,.1,2.05],Lelbow=[.3,1.3,2.] if 3<=n<=8 else [.3,1.3,1.8],Lhand=[.8,1.3,2.] if 3<=n<=8 else [.55,1.3,1.82]); fr.append(dict(t=n/24,J={'a':a,'b':body(.5)}))
    return [q for q in BL.check(fr,dict(id='S',t=(0,.5)),held=[])[0] if q['rule']=='BLK-08' and q['observed'].startswith('a:') and q['observed'].endswith('trunk')],BL.through(fr,list(range(12)),'a','b')
q8,w8=thru2(); f8=sorted((q['observed'].split(',')[0][3:],tuple(q['frames']),q['verdict']) for q in q8)
report('BLK-08b','every limb that is inside another person is its own finding, with the pair, the limb, its own frames and its own clearance (Dot, 26 Dec 08:00: only the worst limb of a pair was reported, and a thigh hid behind a forearm in shot L). A made-up pair: the forearm is through the trunk for frames 3 to 8 and the thigh for all twelve. Negative control: the closest-limb measure the rule used before names one limb only',f8==[('Lelbow to Lhand',(3,8),'FAIL'),('Lhip to Lknee',(0,11),'FAIL')] and all('(6 frames' in q['observed'] or '(12 frames' in q['observed'] for q in q8) and all('comes within 0.0' in q['observed'] for q in q8) and w8['trunk'][2] in('Lelbow to Lhand','Lhip to Lknee'),f"findings: {f8}; observed: {[q['observed'] for q in q8]}; the old measure names only: {w8['trunk'][2]}")
FB=frames(NEW); cw=[n for n in range(fN(35.9),len(FB)) if 'younghoon' in FB[n]['J'] and 'hero' in FB[n]['J']]; c1=BL.through(FB,cw,'younghoon','hero'); c2=BL.through(FB,cw,'hero','younghoon')
def hf(n,j,w='younghoon',o='hero'):      # a joint of w in o's own frame: right, up, forward, from the middle of o's shoulders
    h=NEW[n][o]; up=h['spine']/N(h['spine']); fw=h['chestf']-up*(h['chestf']@up); fw=fw/N(fw); rt=np.cross(up,fw); d=NEW[n][w][j]-(h['Lsh']+h['Rsh'])/2; return np.array([d@rt,d@up,d@fw])
late=range(fN(38.0),len(NEW)); eb=max(hf(n,'Lelbow')[2] for n in late); hd=[hf(n,'Lhand') for n in late]; hb=max(hf(n,'Rhand','hero','younghoon')[2] for n in late)
OLD=[{w:dict(j) for w,j in fr.items()} for fr in NEW]      # negative control: the arm as it lay before, straight across the front of the hero's chest (the measured places, in the hero's frame)
for n in cw[fN(37.2)-cw[0]:]:
    h=NEW[n]['hero']; up=h['spine']/N(h['spine']); fw=h['chestf']-up*(h['chestf']@up); fw=fw/N(fw); rt=np.cross(up,fw); c=(h['Lsh']+h['Rsh'])/2; OLD[n]['younghoon']['Lsh']=c+rt*.29-up*.21+fw*.03; OLD[n]['younghoon']['Lelbow']=c-rt*.02-up*.26+fw*.02; OLD[n]['younghoon']['Lhand']=c-rt*.28-up*.18+fw*.10
o1=BL.through(frames(OLD),cw,'younghoon','hero')
report('SEQ-08','shots V and W, the carry (source panel 008_001): the injured man\'s arm lies behind the hero\'s neck, not through him. Through the catch and the carry no limb of either comes nearer than 0.06 m to the middle of the other\'s trunk or 0.07 m to the middle of his head; from 38.0 s his elbow is behind the hero\'s shoulders, his hand in front of the hero\'s far shoulder, and the hero\'s other hand is behind his back. Negative control: the arm laid straight across from his shoulder to the hero\'s far side, as it was (it measured 0.02 to 0.03 m from the middle of the hero\'s trunk), comes within 0.06 m and fails',all(c1[k][0]>=BL.THRU[k][0] and c2[k][0]>=BL.THRU[k][0] for k in('trunk','head')) and eb<-.05 and all(h_[2]>.03 and h_[0]<-.08 for h_ in hd) and hb<-.05 and o1['trunk'][0]<BL.THRU['trunk'][0],f"his limbs to the hero: trunk {c1['trunk'][0]:.3f} m (frame {c1['trunk'][1]}, {c1['trunk'][2]}), head {c1['head'][0]:.3f} m; the hero's to him: trunk {c2['trunk'][0]:.3f} m (frame {c2['trunk'][1]}, {c2['trunk'][2]}), head {c2['head'][0]:.3f} m; his elbow is at least {-eb:.2f} m behind the hero's shoulders; his hand {min(h_[2] for h_ in hd):.2f} m or more in front and {min(-h_[0] for h_ in hd):.2f} m or more to the hero's left; the hero's right hand at least {-hb:.2f} m behind his back; the old arm: {o1['trunk'][0]:.3f} m")
# ---- the grey preview: who it shows, and what its contact sheet holds (Dot, 26 Dec 06:46: a far-off actor shrank the action to nothing, actors shared colours, the sheet could miss a shot's last frame)
F_=frames(NEW); allc={w for f in F_ for w in f['J']}; col=BL.colours(allc); pv=[]; named_out=[]; far=[]
for s_ in P.SHOTS:
    _,_,ns_,who_=BL.check(F_,s_,held=[]); present={w for n in ns_ for w in F_[n]['J']}; g_=BL.group(F_,s_,ns_,[w for w in who_ if w in present]); named={w for w in [s_.get('focus'),*s_.get('extra',[]),*[a for a,_ in s_.get('meet',[])]] if w in present}
    pv.append((s_['id'],present-set(who_),set(g_)-set(who_))); named_out+=[(s_['id'],w) for w in named-set(g_)]; far+=[(s_['id'],w) for w in set(who_)&present-set(g_)]
old_pick=lambda n:list(range(0,n,max(1,n//12)))[:12]      # the fault: twelve cells taken from the front of the shot
report('PRE-01','grey preview: every actor present in a shot is in its overview and camera view, the action crop is a subset that holds every actor the plan names, and at least one shot leaves a far-off actor out of the crop (so the crop is doing something)',all(not a and not b for _,a,b in pv) and not named_out and len(far)>0,f"{len(pv)} shots; present but not drawn: {sum(len(a) for _,a,_ in pv)}; plan-named actors outside the crop: {named_out or 'none'}; actors kept out of a crop: {len(far)}, e.g. {far[0] if far else 'none'}")
report('PRE-02','grey preview: the contact sheet of a shot of any length holds its first and its LAST frame, at most twelve cells, none twice. Negative control: taking twelve cells from the front misses the last frame of a 31-frame shot',all((c:=BL.sheet_cells(n))[0]==0 and c[-1]==n-1 and len(c)<=12 and len(set(c))==len(c) and c==sorted(c) for n in range(1,400)) and BL.sheet_cells(0)==[] and old_pick(31)[-1]!=30,f"checked 1 to 399 frames; a 31-frame shot: {BL.sheet_cells(31)}; the old rule ended on frame {old_pick(31)[-1]} of 30")
report('PRE-03','grey preview: no two actors of the film share a colour, and none is the red kept for arrows and touch marks. Negative control: a palette of three colours for this cast does repeat',len(set(col.values()))==len(allc) and all(c[2]<235 or c[0]>40 or c[1]>40 for c in col.values()) and len({BL.PAL[i%3] for i in range(len(allc))})<len(allc),f"{len(allc)} actors, {len(set(col.values()))} colours")
bad=[o for o in OUT if o['state']=='FAIL']
sys.path.insert(0,str(R/'regress')); import evidence; EV=evidence.stamp(R); print(evidence.line(EV))      # which code this run judged: the movement is made in process from these files
if DEST: DEST.parent.mkdir(parents=True,exist_ok=True); json.dump(dict(total=len(OUT),passed=len(OUT)-len(bad),evidence=EV,tests=OUT),open(DEST,'w'),indent=1)
print(f"\nM2 suite: {len(OUT)-len(bad)} of {len(OUT)} passed"+(('; FAILED: '+', '.join(o['id'] for o in bad)) if bad else '')); sys.exit(1 if bad else 0)
