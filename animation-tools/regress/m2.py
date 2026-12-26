"""M2 REGRESSION SUITE: movement repairs. Grows with each repair.   python3 regress/m2.py [OUT.json]      exit 1 if any test fails.
Needs only this repository. Made-up bodies and the grey sample scene; no character design values.

Limb solve (grey3d/figure.py). The fault it repairs: knees and elbows were pushed up to a floor height AFTER the limb was solved, which
shortened the bone (73 findings in the sample). Now the floor is a limit inside the solve: the bend turns about the hip-ankle
(shoulder-hand) line by the least angle that clears it; if no direction clears it the whole body rises and every limb is solved again.
Each test of the new solve has a negative control: the old way (solve, then push the joint up), kept here only to show the test sees it."""
import sys,os,json,math,random,numpy as np; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'gates'),str(R/'grey3d'),str(R/'studio')]; DEST=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None; os.chdir(R/'grey3d')
import figure as FG, movement as MV, planfile
OUT=[]
def report(i,name,ok,detail): OUT.append(dict(id=i,name=name,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:9}{name}  |  {detail}',flush=True)
V=FG.V; N=np.linalg.norm
def old(a,b,l1,l2,hint,floor):                                  # the fault, for the negative controls: solve, then move the joint up
    m,end,over,_,_=FG.ik(a,b,l1,l2,hint); m=m.copy(); m[1]=max(m[1],floor); return m,end
rnd=random.Random(7); L1,L2,FL=.44,.44,.063; worst=0.; under=0.; off_end=0.; n_turn=0; n_short=0; old_bad=0; cases=[]
for _ in range(4000):
    a=V(rnd.uniform(-1,1),rnd.uniform(.02,1.1),rnd.uniform(-1,1)); b=a+V(rnd.uniform(-1,1),rnd.uniform(-1.1,.4),rnd.uniform(-1,1))*rnd.uniform(.05,1.2); b[1]=max(b[1],.07); hint=V(rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-1,1)); cases.append((a,b,hint))
    m,end,over,turn,short=FG.ik(a,b,L1,L2,hint,floor=FL); worst=max(worst,abs(N(m-a)-L1),abs(N(end-m)-L2)); n_turn+=turn!=0; n_short+=short>0
    if not short: under=max(under,FL-m[1])
    n=N(b-a)
    if abs(L1-L2)+1e-4<=n<=(L1+L2)*.999: off_end=max(off_end,N(end-b))
    mo,eo=old(a,b,L1,L2,hint,FL); old_bad+=abs(N(mo-a)-L1)>1e-6 or abs(N(eo-mo)-L2)>1e-6
report('IK-01','both bones keep their exact length in 4000 made-up solves with a floor, whatever the target; the old way (solve, then push the joint up) does not',worst<1e-9 and old_bad>0 and n_turn>100,f"largest error of a bone's length: {worst:.1e}; the bend was turned in {n_turn} of them; negative control, the old way: a bone the wrong length in {old_bad}")
report('IK-02','the middle joint is never under its floor when some bend direction clears it, and a target in reach is reached exactly (so a planted foot or a held hand does not move)',under<1e-9 and off_end<1e-12 and n_short>0,f'deepest under the floor: {max(under,0):.1e}; furthest an in-reach end is from its target: {off_end:.1e}; solves where no direction clears (reported as short, never hidden): {n_short}')
least=True; same=True; k=0
for a,b,hint in cases:
    m0,_,_,_,_=FG.ik(a,b,L1,L2,hint); m,_,_,turn,short=FG.ik(a,b,L1,L2,hint,floor=FL)
    if m0[1]>=FL: same=same and turn==0 and N(m-m0)<1e-12
    elif not short: k+=1; least=least and abs(m[1]-FL)<1e-9
report('IK-03','least turn: a bend that already clears the floor is left exactly as it was; one that does not is turned only until the joint is ON the floor, no further',same and least and k>100,f'bends already clear, left untouched: {same}; turned ones resting exactly on the floor: {least} ({k} cases)')
a=V(0,1,0); far=V(2,1,0); m,end,over,_,_=FG.ik(a,far,.4,.3,V(0,1,0)); near=a+V(.02,0,0); m2,end2,over2,_,_=FG.ik(a,near,.4,.3,V(0,1,0)); e1=max(abs(N(m-a)-.4),abs(N(end-m)-.3)); e2=max(abs(N(m2-a)-.4),abs(N(end2-m2)-.3))
report('IK-04','a target too far or too near moves the END of the limb, never a bone: too far is reported as out of reach; too near (inside the difference of the two bones) used to leave the second bone the wrong length',e1<1e-9 and e2<1e-9 and over>0 and N(end-far)>1 and N(end2-near)>.05,f'too far: bones exact (error {e1:.1e}), out of reach by {over:.2f}; too near: bones exact (error {e2:.1e}), end {N(end2-near):.3f} from the target')
FG.P['m2 flat']=dict(hu=0.,hf=0,lean=80,LH=(.2,-.1,-.1),RH=(.2,-.1,.1),LF=(.6,0,-.06),RF=(.6,0,.06)); f=FG.Figure('dummy',1.7,[[0,0,0]],[[0,0]],[(0,'m2 flat')]); J=f.at(0.); h=1.7
bl=max(abs(N(J[s+'knee']-J[s+'hip'])-FG.THIGH*h) for s in 'LR'); bs=max(abs(N(J[s+'ankle']-J[s+'knee'])-FG.SHIN*h) for s in 'LR'); kn=min(J[s+'knee'][1] for s in 'LR')
report('IK-05','when no bend direction clears the floor (a made-up body lying with its pelvis in the ground and legs straight) the whole body rises and every limb is solved again: knees clear, bones exact, the rise is in the rig report',J['lift']>0 and kn>=.035*h-1e-9 and bl<1e-9 and bs<1e-9,f"body raised {J['lift']*h:.3f} m; lowest knee {kn:.4f} m against a floor of {.035*h:.4f} m; largest error of a leg bone's length: {max(bl,bs):.1e}")
del FG.P['m2 flat']
# ---- the sample scene, every frame: the repair changes knees and elbows only
SC=planfile.load('scene34.py'); P=planfile.load('shots34.py'); N_=int(round((SC.T1-SC.T0)*SC.FPS)); real=FG.ik
def run(fn):
    FG.ik=fn
    try: return [SC.frame(SC.T0+n/SC.FPS) for n in range(N_)]
    finally: FG.ik=real
NEW=run(real); FREE=run(lambda a,b,l1,l2,hint,floor=None:real(a,b,l1,l2,hint))          # the same scene with no floor limit at all
def oldik(a,b,l1,l2,hint,floor=None):
    m,end,over,_,_=real(a,b,l1,l2,hint); m=m.copy(); m[1]=max(m[1],floor) if floor is not None else m[1]; return m,end,over,0.,0.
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
bad=[o for o in OUT if o['state']=='FAIL']
if DEST: DEST.parent.mkdir(parents=True,exist_ok=True); json.dump(dict(total=len(OUT),passed=len(OUT)-len(bad),tests=OUT),open(DEST,'w'),indent=1)
print(f"\nM2 suite: {len(OUT)-len(bad)} of {len(OUT)} passed"+(('; FAILED: '+', '.join(o['id'] for o in bad)) if bad else '')); sys.exit(1 if bad else 0)
