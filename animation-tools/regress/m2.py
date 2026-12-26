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
NEW=run(real); FREE=run(lambda a,b,l1,l2,hint,floor=None:real(a,b,l1,l2,hint))          # the same scene with no floor limit at all
def oldik(a,b,l1,l2,hint,floor=None):
    m,end,over,_,_,_=real(a,b,l1,l2,hint); m=m.copy(); m[1]=max(m[1],floor) if floor is not None else m[1]; return m,end,over,0.,0.,0
OLD=run(oldik); SEG=dict(thigh=('hip','knee',FG.THIGH),shin=('knee','ankle',FG.SHIN),upper=('sh','elbow',FG.UPPER),fore=('elbow','hand',FG.FORE))
def lens(FR): return max(abs(N(j[s+p]-j[s+q])/(L*SC.F[w].h)-1) for fr in FR for w,j in fr.items() for s in 'LR' for p,q,L in SEG.values())
def lowest(FR,k,fl): return min((j[s+k][1]-fl*SC.F[w].h) for fr in FR for w,j in fr.items() for s in 'LR')
moved=max(N(a[w][k]-b[w][k]) for a,b in zip(NEW,FREE) for w in a for k in('hip','neck','head','Lankle','Rankle','Lhand','Rhand','Lhip','Rhip','Lsh','Rsh')); ln,lo=lens(NEW),lens(OLD); kn,el=lowest(NEW,'knee',.035),lowest(NEW,'elbow',.02); fk=lowest(FREE,'knee',.035)
tu=[j['turn'] for fr in NEW for j in fr.values() if j['turn']]; li=[j['lift'] for fr in NEW for j in fr.values() if j['lift']]
report('LIMB-01',f'the sample scene, all {N_} frames, every figure: every thigh, shin, upper arm and forearm is its exact length; the old way shortened them',ln<1e-9 and lo>.03,f'largest error now: {ln:.1e} of the bone; negative control, the old way: {lo:.0%} short at worst')
report('LIMB-02','no knee or elbow is under its floor, and the scene without any floor limit does put knees under it (so the limit is doing the work, not luck)',kn>-1e-9 and el>-1e-9 and fk<-.01,f'lowest knee against its floor: {kn:+.4f} m, lowest elbow: {el:+.4f} m; with no limit the lowest knee is {fk:+.3f} m')
report('LIMB-03','the repair moves knees and elbows only: pelvis, spine, head, shoulders, hip joints, ankles and hands are where they are with no floor limit at all, in every frame (planted feet and held hands are untouched)',moved<1e-12 and not li,f'largest difference of any of those joints: {moved:.1e} m; frames in which the body had to rise: {len(li)}')
def bake(FR): return dict(fps=SC.FPS,unit='m',h={i:SC.F[i].h for i in SC.F},frames=[dict(J={w:{k:[float(x) for x in v] for k,v in j.items() if getattr(v,'ndim',0)==1} for w,j in fr.items()},diag={w:dict(over=float(j['over']),arm=float(j.get('overarm',0)),neck=float(j['neckyaw']),moving=False,root=[0.,0.,0.]) for w,j in fr.items()},eye=[0,1,-5],look=[0,1,0],fov=40) for fr in FR])
def mov(FR): r=MV.check(bake(FR),P.SHOTS); return {x:sum(1 for q in r if q['rule']==x and q['verdict']=='FAIL') for x in('MOV-01','MOV-08')}
g_new,g_old,g_free=mov(NEW),mov(OLD),mov(FREE)
report('LIMB-04','the movement gate on the same three versions of the scene: repaired, no limb changes length and nothing is through the floor; the old way fails on length; with no limit the lengths hold but joints go through the ground',g_new=={'MOV-01':0,'MOV-08':0} and g_old['MOV-08']>0 and g_free['MOV-08']==0 and g_free['MOV-01']>0,f'repaired: {g_new}; the old way: {g_old}; no floor limit: {g_free}')
a=sorted(tu); report('LIMB-05','reported, not judged: how far the bend had to turn to keep a knee or an elbow off the ground. A large turn means the pose itself asks for a joint under the ground',bool(a),f'turned in {len(a)} figure-frames of {sum(len(fr) for fr in NEW)}; median {a[len(a)//2]:.0f} degrees, largest {a[-1]:.0f}; it is in the baked rig report as turn and lift')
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
report('SHOT-01','the sample scene through the blocking gate: no shot fails; with straight-line paths and feet that ride the body (the two old faults put back) shots fail again',not nf and len(of)>=3,f"fails now: {dict(nf) or 'none'}; negative control: {({k:sorted(set(v)) for k,v in of.items()})}")
report('SHOT-02','reported, not judged: what the blocking gate leaves for a person to look at in grey at speed',True,'; '.join(f"{k}: {', '.join(f'{r} x{v.count(r)}' for r in sorted(set(v)))}" for k,v in nr.items()) or 'nothing')
bad=[o for o in OUT if o['state']=='FAIL']
if DEST: DEST.parent.mkdir(parents=True,exist_ok=True); json.dump(dict(total=len(OUT),passed=len(OUT)-len(bad),tests=OUT),open(DEST,'w'),indent=1)
print(f"\nM2 suite: {len(OUT)-len(bad)} of {len(OUT)} passed"+(('; FAILED: '+', '.join(o['id'] for o in bad)) if bad else '')); sys.exit(1 if bad else 0)
