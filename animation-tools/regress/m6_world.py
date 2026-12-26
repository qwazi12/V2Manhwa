"""M6 WORLD ACTOR SUITE: everybody in the scene is somebody, on screen or off (gates/world_actors.py, and ASM-10 in finish/assemble.py).
  python3 regress/m6_world.py [OUT.json]
Two kinds of test. Made-up scenes, built here joint by joint, each with one thing wrong or right. And the real sample: the scene as it was before
26 Dec, when every disciple stopped for good 18 s in (the scene file with its recovery block cut out, baked now), must FAIL; the scene as it is must not.
Exit 0 only when every test passes."""
import sys,json,copy,math,types,shutil,tempfile,subprocess,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'finish'),str(R/'gates'),str(R/'grey3d'),str(R/'studio')]
import world_actors as WA, planfile, cam as CAM
T=Path(tempfile.mkdtemp(prefix='m6-')); OUT=[]
def report(i,name,ok,detail): OUT.append(dict(id=i,name=name,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:10}{name}  |  {detail}',flush=True)
def v(F,rule,actor=None):
    G=[f for f in F if f['rule']==rule and (actor is None or f.get('actor')==actor)]; return WA.verdict(G) if G else 'absent'
def said(F,rule,actor=None): return next((f['observed'] for f in F if f['rule']==rule and f['verdict']!='PASS' and (actor is None or f.get('actor')==actor)),'')[-260:]
FPS=24; H=1.75
def body(p,yaw=0.,hip=.52,breath=0.,look=None):
    """a plain standing (or lower) figure at p on the ground, facing yaw degrees; breath lifts chest and shoulders by that many metres; look: a point the nose is turned to"""
    a=math.radians(yaw); f=np.array([math.cos(a),0,math.sin(a)]); r=np.array([f[2],0,-f[0]]); up=np.array([0,1.,0]); o=np.array([p[0],0,p[1]],float); hp=o+up*hip*H; nk=hp+up*(.30*H+breath); hd=nk+up*.095*H
    J=dict(hip=hp,neck=nk,head=hd,nose=f if look is None else (np.array(look,float)-hd)/np.linalg.norm(np.array(look,float)-hd))
    for s,sg in (('L',-1),('R',1)):
        J[s+'sh']=nk-up*.03*H+r*sg*.2; J[s+'elbow']=J[s+'sh']-up*.3; J[s+'hand']=J[s+'elbow']-up*.27+f*.05; J[s+'hip']=hp+r*sg*.09; J[s+'knee']=J[s+'hip']-up*min(.43,hip*H*.5)+f*.02; J[s+'ankle']=o+r*sg*.09+up*.07
    return {k:[float(x) for x in q] for k,q in J.items()}
def scene(N,actors,cam=None):
    """actors: {name: fn(n) -> body or None}. cam: fn(n) -> (eye, look)"""
    cam=cam or (lambda n:((0,1.5,-6),(0,1,0))); FR=[]
    for n in range(N):
        e,l=cam(n); FR.append(dict(t=round(n/FPS,4),n='S',eye=list(map(float,e)),look=list(map(float,l)),fov=50,roll=0,J={w:b for w,b in ((w,f(n)) for w,f in actors.items()) if b is not None},diag={},st={}))
    return dict(fps=FPS,unit='m',h={w:H for w in actors},hair={},places=[],stones={},frames=FR)
def plan(states,events=(),shots=None): return types.SimpleNamespace(STATES=states,EVENTS=list(events),SHOTS=shots or [dict(id='S',t=(0,999))])
def st(t0,t1,state='waiting',posture='standing',**k): return dict(dict(t=(t0,t1),state=state,posture=posture,conscious=True,condition='well',support='both feet',goal='wait',attention=None,source='panel 1'),**k)
BR=lambda n:.006*math.sin(2*math.pi*.3*n/FPS)             # a breath: 6 mm, 0.3 a second
N=5*FPS; TG=(4.,1.6,0.); NOEV=[dict(id='far',t=(1.0,1.2),at=(90.,1.,0.),by=[],reach=2,what='something too far off to notice',source='panel 9')]
# ---- stillness
B=scene(N,{'a':lambda n:body((0,0),0,breath=BR(n),look=TG)}); F=WA.check(B,plan({'a':[st(0,99,attention=TG,still='waiting for the gate to open')]},NOEV))
report('WLD-P1','waiting is not a fault: a conscious actor who stands still for 5 s, breathing, watching what the plan says they watch, with a stated reason, passes',WA.verdict(F)=='PASS' and v(F,'WLD-02')=='PASS',f"verdict {WA.verdict(F)}; WLD-02 {v(F,'WLD-02')} | {next(f['observed'] for f in F if f['rule']=='WLD-02')[:200]}")
Bf=scene(N,{'a':lambda n:body((0,0),0,look=TG)}); F=WA.check(Bf,plan({'a':[st(0,99,attention=TG,still='waiting for the gate to open')]}))
report('WLD-N1','a conscious actor of whom nothing moves for 5 s fails, reason or no reason: not breathing',v(F,'WLD-02')=='FAIL' and 'not breathing' in said(F,'WLD-02'),f"WLD-02 {v(F,'WLD-02')} | {said(F,'WLD-02')}")
F=WA.check(B,plan({'a':[st(0,99,attention=TG)]}))
report('WLD-N2','a conscious actor who is still for 5 s with no reason in the plan fails, breathing or not: nobody stops like a prop',v(F,'WLD-02')=='FAIL' and 'no reason' in said(F,'WLD-02'),f"WLD-02 {v(F,'WLD-02')} | {said(F,'WLD-02')}")
Ba=scene(N,{'a':lambda n:body((0,0),180,breath=BR(n))}); F=WA.check(Ba,plan({'a':[st(0,99,attention=TG,still='watching the gate')]}))
report('WLD-N3','the plan says they watch something and they face away from it: fails',v(F,'WLD-02')=='FAIL' and 'not looking' in said(F,'WLD-02'),f"WLD-02 {v(F,'WLD-02')} | {said(F,'WLD-02')}")
cam_truck=lambda n:((-6+12*n/N,1.5,-6),(-6+12*n/N,1,0)); Bc=scene(N,{'a':lambda n:body((0,0),0,look=TG)},cam_truck); F=WA.check(Bc,plan({'a':[st(0,99,attention=TG,still='waiting')]}))
px=[CAM.project(np.array(f['eye']),np.array(f['look']),50,0,np.array(f['J']['a']['hip']),1280,720)[0][0] for f in (Bc['frames'][0],Bc['frames'][-1])]
report('WLD-N4','the camera is never acting: a frozen actor the camera trucks past crosses the picture and still fails exactly as with a locked camera',v(F,'WLD-02')=='FAIL' and abs(px[1]-px[0])>300 and [f['observed'].split('. Reason')[0].split('for ')[1][:6] for f in F if f['rule']=='WLD-02']==[f['observed'].split('. Reason')[0].split('for ')[1][:6] for f in WA.check(Bf,plan({'a':[st(0,99,attention=TG,still='waiting')]})) if f['rule']=='WLD-02'],f"the actor travels {abs(px[1]-px[0]):.0f} px across the picture and not a millimetre in the world; WLD-02 {v(F,'WLD-02')} | {said(F,'WLD-02')[:110]}")
Bl=scene(12*FPS,{'a':lambda n:body((0,0),0,breath=BR(n),look=TG)}); F=WA.check(Bl,plan({'a':[st(0,99,attention=TG,still='waiting for the gate to open')]}))
report('WLD-R3','a long stillness is looked at, not waved through: 12 s of justified, breathing, attentive waiting is NEEDS REVIEW, never PASS',v(F,'WLD-02')=='NEEDS REVIEW',f"WLD-02 {v(F,'WLD-02')} | {said(F,'WLD-02')[-150:]}")
lie=lambda n:body((0,0),0,hip=.08); Bu=scene(N,{'a':lie}); F=WA.check(Bu,plan({'a':[st(0,99,'knocked out','lying',conscious=False,condition='unconscious',support='the ground',goal='none')]},NOEV))
report('WLD-P2','someone the source shows unconscious lies perfectly still and passes',WA.verdict(F)=='PASS',f"verdict {WA.verdict(F)}; WLD-02 | {next(f['observed'] for f in F if f['rule']=='WLD-02')[:150]}")
Bt=scene(N,{'a':lambda n:dict(lie(n),Lhand=[.3+(.05 if 50<=n<54 else 0),.05+(.06 if 50<=n<54 else 0),0])}); F=WA.check(Bt,plan({'a':[st(0,99,'knocked out','lying',conscious=False,condition='unconscious',support='the ground',goal='none')]}))
report('WLD-N5','an unconscious body does not twitch: a hand that jumps with nothing said to move it fails',v(F,'WLD-02')=='FAIL' and 'moves by themself' in said(F,'WLD-02'),f"WLD-02 {v(F,'WLD-02')} | {said(F,'WLD-02')}")
F=WA.check(Bu,plan({'a':[st(0,99,'knocked out','lying',conscious=False,condition='unconscious',support='the ground',goal='none',source='own choice')]}))
report('WLD-R4','deciding that someone is unconscious is not ours to do quietly: when the source does not show it, a person confirms it',v(F,'WLD-02')=='NEEDS REVIEW' and v(F,'WLD-07')=='NEEDS REVIEW',f"WLD-02 {v(F,'WLD-02')}, WLD-07 {v(F,'WLD-07')} | {said(F,'WLD-02')[-120:]}")
# ---- answering what happens
EV=[dict(id='bang',t=(2.0,2.2),at=(4.,1.6,0.),by=[],reach=10,what='a door slams',source='panel 2')]
turn=lambda n:body((0,0),180-150*min(1,max(0,(n-54)/14)),breath=BR(n)); Br=scene(N,{'a':turn}); F=WA.check(Br,plan({'a':[st(0,99)]},EV))
report('WLD-P3','an actor who turns to what happens has answered it, and how long they took is measured',v(F,'WLD-03')=='PASS' and 'answers 0.' in next(f['observed'] for f in F if f['rule']=='WLD-03'),f"WLD-03 {v(F,'WLD-03')} | {next(f['observed'] for f in F if f['rule']=='WLD-03')[-150:]}")
F=WA.check(Ba,plan({'a':[st(0,99,still='waiting')]},EV)); G=WA.check(Ba,plan({'a':[st(0,99,still='waiting',ignores={'bang':'deaf, and facing away'})]},EV))
report('WLD-N6','an actor within reach of an event who neither turns nor moves fails; with a stated reason not to answer it goes to a person, it never passes by itself',v(F,'WLD-03')=='FAIL' and v(G,'WLD-03')=='NEEDS REVIEW',f"no reason: WLD-03 {v(F,'WLD-03')} | {said(F,'WLD-03')[-110:]}; with a reason: {v(G,'WLD-03')}")
far=[dict(EV[0],reach=2)]; F=WA.check(Ba,plan({'a':[st(0,99,still='waiting')]},far))
report('WLD-P4','nobody is made to answer what they could not notice: 4 m from an event that carries 2 m, no answer is asked',v(F,'WLD-03')=='absent',f"WLD-03 {v(F,'WLD-03')} for an actor 4.0 m from an event with a reach of 2 m")
walk=lambda n:body((-3+ (1.2*n/FPS if n<50 else 1.2*50/FPS),0),0,breath=BR(n)); F=WA.check(scene(N,{'a':walk}),plan({'a':[st(0,99,'walking, then stops dead at the bang','moving')]},EV))
report('WLD-P5','someone already moving answers by changing what they do: a walker who stops at the bang has answered it',v(F,'WLD-03')=='PASS',f"WLD-03 {v(F,'WLD-03')} | {next(f['observed'] for f in F if f['rule']=='WLD-03')[-130:]}")
# ---- continuity on and off screen
shots=[dict(id='S1',t=(0,2.5)),dict(id='S2',t=(2.5,999))]; cut=lambda n:((0,1.5,-6),(0,1,0)) if n<60 else ((40,1.5,-6),(40,1,0)); stroll=lambda n:body((-2+1.0*n/FPS,0),0); Bo=scene(N,{'a':stroll},cut); F=WA.check(Bo,plan({'a':[st(0,99,'walking past','moving')]},shots=shots))
report('WLD-P6','out of the picture is not out of the world: an actor who keeps walking after the camera cuts away is followed frame by frame and passes',v(F,'WLD-04')=='PASS' and 'followed just the same' in next(f['observed'] for f in F if f['rule']=='WLD-04'),f"WLD-04 {v(F,'WLD-04')} | {next(f['observed'] for f in F if f['rule']=='WLD-04')}")
hop=lambda n:body((-2+1.0*n/FPS+(3 if n>=60 else 0),0),0); F=WA.check(scene(N,{'a':hop},cut),plan({'a':[st(0,99,'walking past','moving')]},shots=shots))
report('WLD-N7','no jump behind a cut: an actor who is 3 m further on at the first frame of the next shot fails, though nobody saw it',v(F,'WLD-04')=='FAIL' and 'jumps' in said(F,'WLD-04'),f"WLD-04 {v(F,'WLD-04')} | {said(F,'WLD-04')}")
gone=lambda n:stroll(n) if n<70 else None; F=WA.check(scene(N,{'a':gone,'b':lambda n:body((2,1),90,breath=BR(n))}),plan({'a':[st(0,99,'walking past','moving')],'b':[st(0,99,still='waiting')]})); G=WA.check(scene(N,{'a':gone,'b':lambda n:body((2,1),90,breath=BR(n))}),plan({'a':[st(0,99,'walking past','moving',leaves='walks out through the gate')],'b':[st(0,99,still='waiting')]}))
report('WLD-N8','nobody vanishes: an actor who stops existing mid-film fails unless the plan says where they went',v(F,'WLD-04','a')=='FAIL' and v(G,'WLD-04','a')=='PASS',f"WLD-04 {v(F,'WLD-04','a')} | {said(F,'WLD-04','a')}; with leaves= in the plan: {v(G,'WLD-04','a')}")
F=WA.check(B,plan({'a':[st(0,99,attention=TG,still='waiting')],'c':[st(0,99,still='waiting')]})); G=WA.check(scene(N,{'a':lambda n:body((0,0),0,breath=BR(n),look=TG),'x':lambda n:body((2,0),0,breath=BR(n))}),plan({'a':[st(0,99,attention=TG,still='waiting')]})); K=WA.check(B,types.SimpleNamespace(SHOTS=[]))
report('WLD-N9','a missing background actor, an actor with no state, and a plan with no states at all each fail',v(F,'WLD-01','c')=='FAIL' and v(G,'WLD-01','x')=='FAIL' and WA.verdict(K)=='FAIL',f"named in the plan, not in the movement: {v(F,'WLD-01','c')} | {said(F,'WLD-01','c')[:80]}; in the movement, no state: {v(G,'WLD-01','x')}; no STATES: {WA.verdict(K)}")
F=WA.check(B,plan({'a':[dict(st(0,99,still='waiting'),condition='')]}))
report('WLD-N10','a state is complete or it is not a state: one with no condition fails',v(F,'WLD-01')=='FAIL' and 'condition' in said(F,'WLD-01'),f"WLD-01 {v(F,'WLD-01')} | {said(F,'WLD-01')}")
# ---- the body agrees with the state
F=WA.check(Bu,plan({'a':[st(0,99,'standing guard','standing',still='on guard')]})); G=WA.check(B,plan({'a':[st(0,99,'both legs broken','standing',still='x',attention=TG,cannot=['stand'])]}))
report('WLD-N11','the body is in the posture its state says, and does not do what the state says it cannot: said to stand and lying fails; legs broken and standing fails',v(F,'WLD-05')=='FAIL' and v(G,'WLD-05')=='FAIL' and 'cannot stand' in said(G,'WLD-05'),f"said standing, lying: {v(F,'WLD-05')} | {said(F,'WLD-05')[:90]}; cannot stand, stands: {v(G,'WLD-05')} | {said(G,'WLD-05')[-80:]}")
wave=lambda p,ph:(lambda n:dict(body(p,0,breath=BR(n)),Rhand=[p[0]+.3,1.2+.3*math.sin(2*math.pi*(n/FPS+ph)),p[1]])); S2={'a':[st(0,99,'waving')],'b':[st(0,99,'waving')]}; F=WA.check(scene(N,{'a':wave((0,0),0),'b':wave((2,0),0)}),plan(S2)); G=WA.check(scene(N,{'a':wave((0,0),0),'b':wave((2,0),.3)}),plan(S2))
report('WLD-N12','nobody is a copy: two actors whose every joint moves the same at the same time fail; the same wave a third of a second apart passes',v(F,'WLD-06')=='FAIL' and v(G,'WLD-06')=='PASS',f"in step: {v(F,'WLD-06')} | {said(F,'WLD-06')}; out of step: {v(G,'WLD-06')}")
# ---- the drawing schedule is held to the same states (finish/assemble.py ASM-10)
import assemble as AS
P10=plan({'a':[st(0,99,still='waiting')],'u':[st(0,99,'knocked out','lying',conscious=False)]}); FR=B['frames']; lay=lambda who,n:[dict(name=who,kind='character',actor=who,exposures=[dict(drawing=who+'-0000',first=0,last=n-1)])]
a10,u10,s10,x10=AS.alive(P10,FR,'S',0,59,lay('a',60)),AS.alive(P10,FR,'S',0,59,lay('u',60)),AS.alive(P10,FR,'S',0,59,lay('a',12)),AS.alive(types.SimpleNamespace(),FR,'S',0,59,lay('a',60))
report('ASM-10','the drawing schedule is held to it too: one drawing of a conscious actor held 60 frames fails; of an unconscious one it passes; held 12 frames it passes; a plan with no states adds no finding (the exposure gate still sends the hold to a person)',WA.verdict(a10)=='FAIL' and WA.verdict(u10)=='PASS' and WA.verdict(s10)=='PASS' and x10==[],f"conscious, 60 frames: {WA.verdict(a10)} | {a10[0]['observed'][:120]}; unconscious, 60: {WA.verdict(u10)}; conscious, 12: {WA.verdict(s10)}")
# ---- the real sample, before and after
OLD_SHA='dbaf255fd047532a7b2beead4f76fd0664bfff12039ac454e01607fa4f32f92d'      # every joint, hair point and stone, frame by frame, of the movement the frozen group was drawn over (25 to 26 Dec, file sha256 b5d2fe57...). Not the whole file: four shots' cameras were re-framed to their panels later the same day
src=(R/'grey3d'/'scene34.py').read_text(); i,j=src.index('# >>> recovery'),src.index('# <<< recovery'); src0='\n'.join(l for l in (src[:i]+src[j:]).split('\n') if not l.startswith('HAIR_AIR=')); (R/'grey3d'/'_m6_before.py').write_text(src0)   # and hair on its own wind, as it was then
try:
    subprocess.run([sys.executable,'bake.py','_m6_before.py',str(T/'before.json')],cwd=R/'grey3d',capture_output=True); subprocess.run([sys.executable,'bake.py','scene34.py',str(T/'now.json')],cwd=R/'grey3d',capture_output=True)
finally: (R/'grey3d'/'_m6_before.py').unlink()
P=planfile.load(str(R/'grey3d'/'shots34.py')); B0=json.loads((T/'before.json').read_text()); B1=json.loads((T/'now.json').read_text()); F0=WA.check(B0,P); F1=WA.check(B1,P); sha0=hashlib.sha256(json.dumps([[f['J'],f.get('st')] for f in B0['frames']],sort_keys=True).encode()).hexdigest()
report('WLD-R0','the rig changes of 26 Dec (a head that follows, a chest that breathes) change nobody they are not given to: the scene with the recovery cut out (and hair on its own wind, as then) bakes to the very movement the old drawings were made over, in every joint, hair point and stone on every frame',sha0==OLD_SHA,f"fingerprint of all joints, hair and stones {sha0[:16]}, wanted {OLD_SHA[:16]}")
tk=next((f for f in F0 if f['rule']=='WLD-02' and f.get('actor')=='topknot' and f['verdict']=='FAIL'),None); ev0=[f for f in F0 if f['rule']=='WLD-03' and f['verdict']=='FAIL' and f.get('actor')=='topknot']
report('WLD-R1','KNOWN MISTAKE, 26 Dec: the kneeling disciple held as one drawing for 91 frames while the hero catches a falling man 2.6 m away. Before the repair the gate fails him: barely moving for 11.04 s over film frames 443 to 707, with no answer to the cough or to the catch',tk is not None and tk['frames']==[443,707] and '11.04 s' in tk['observed'] and len(ev0)==2,f"WLD-02 {tk['verdict'] if tk else 'absent'} frames {tk['frames'] if tk else ''} | {tk['observed'][:95] if tk else ''}; unanswered events: {len(ev0)}")
late=sorted({f.get('actor') for f in F0 if f['verdict']=='FAIL' and f['rule'] in ('WLD-02','WLD-03')})
report('WLD-R2','it was never only him: before the repair all five disciples and the hero fail, each by name',set(late)>={'topknot','ponytail','spiky','fourth','fifth','hero'},f"failing before the repair: {', '.join(late)} ({sum(f['verdict']=='FAIL' for f in F0)} findings)")
ans={e['id']:{f.get('actor'):float(f['observed'].split('answers ')[1].split(' s')[0]) for f in F1 if f['rule']=='WLD-03' and f['verdict']!='FAIL' and e['what'] in f['observed'] and 'answers ' in f['observed']} for e in P.EVENTS}
quick=[f"{f.get('actor')} ({f['observed'].split('answers ')[1][:6]})" for f in F1 if f['rule']=='WLD-03' and f['verdict']=='NEEDS REVIEW']
report('WLD-R5','the scene as it is now: nothing fails; every disciple answers the steps, the cough and the catch, nobody answers sooner than a person can react, and no two of them answer the catch at the same moment',not any(f['verdict']=='FAIL' for f in F1) and not quick and all(len(ans[k])>=5 for k in ('steps','cough','catch')) and len(set(ans['catch'].values()))==len(ans['catch']),f"verdict {WA.verdict(F1)}; answered too soon: {quick or 'nobody'}; seconds to answer the catch: "+', '.join(f'{w} {t:.2f}' for w,t in sorted(ans['catch'].items(),key=lambda x:x[1])))
import parents; same={s:[w for w in ('hero','younghoon') if parents.actor_sha(B0,a,b,w,'body')==parents.actor_sha(B1,a,b,w,'body')] for s,(a,b) in (('V',(617,647)),('W',(648,707)))}; moved={s:[w for w in ('topknot','ponytail','spiky') if parents.actor_sha(B0,a,b,w)!=parents.actor_sha(B1,a,b,w)] for s,(a,b) in (('V',(617,647)),('W',(648,707)))}
report('WLD-R6','the repair touches who it is for: in shots V and W the bodies of the hero and the wounded man are the same joints on every frame as before, and the disciples are not',same=={'V':['hero','younghoon'],'W':['hero','younghoon']} and all(len(x)==3 for x in moved.values()),f"body unchanged: {same}; changed: {moved}")
import policy as PO, gateset as GS
report('RUN-W1','it is a gate of the pipeline, not a note: the release policy requires it of every movement file and the runner has a check wired to it',PO.POLICY['gates']['bake'].get('actors')==WA.RULES and GS.routed('bake','actors') is not None,f"policy bake gates: {', '.join(PO.POLICY['gates']['bake'])}")
ok=sum(o['state']=='ok' for o in OUT); bad=[o['id'] for o in OUT if o['state']!='ok']; print(f"M6 world actor suite: {ok} of {len(OUT)} passed"+(f"; FAILED: {', '.join(bad)}" if bad else ''))
if len(sys.argv)>1: Path(sys.argv[1]).parent.mkdir(parents=True,exist_ok=True); Path(sys.argv[1]).write_text(json.dumps(dict(suite='m6-world',rules=dict(world=WA.RULES,assemble=AS.RULES),passed=ok,of=len(OUT),tests=OUT),indent=1))
shutil.rmtree(T,ignore_errors=True); sys.exit(0 if not bad else 1)
