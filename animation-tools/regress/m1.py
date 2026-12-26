"""M1 REGRESSION SUITE: the production system itself. Grows with each M1 step; regress/m0.py stays the suite for the approval mechanism.
python3 regress/m1.py [OUT.json]      exit 1 if any test fails. Needs only this repository: it bakes the grey movement data into a temporary folder.

Step 1b: manifest writes under failure (a stale copy, a writer that dies, two writers and a file downstream).
Step 3: the one runner. Both projects go through the same command; outputs are reproducible; a second run does no work; an interrupted run
picks up where it stopped; a failed gate or a failed command blocks what depends on it; a diagnostic stage still runs but only as a DRAFT.

Step 2b (Dot's corrections): the neck and limb lengths are MEASURED from the baked joints, the rig's own report is not taken as proof; a
camera exception written in the plan is a finding for a person, not a pass; the line of action is the scene's own anchor; a promotion is
re-checked against the bytes actually copied; gates are run every time, so a verdict written into the manifest by hand does not stand.

Step 2: the movement and camera gates read the BAKED data, never the scene. Each negative test first shows the untouched baked data has no
failure of that rule IN THAT SHOT, then plants one fault in a copy of the baked data only. The scene code is not touched, so a gate that still read the
scene would miss every one of them."""
import sys,os,json,copy,tempfile,subprocess,shutil,numpy as np; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'plan')]; DEST=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None; os.chdir(R/'grey3d')
import movement as MV, timeline as TL, camera_gate as CG; from shots34 import SHOTS,ANCHORS
T=Path(tempfile.mkdtemp()); OUT=[]; p=subprocess.run([sys.executable,'bake.py',str(T/'bake.json')],cwd=R/'grey3d',capture_output=True,text=True)
if not (T/'bake.json').exists(): sys.exit('could not bake the movement data from this checkout:\n'+p.stdout+p.stderr)
BAKE=json.loads((T/'bake.json').read_text()); G=TL.ranges(SHOTS); span=lambda i:range(*G[i])
def report(i,name,ok,detail): OUT.append(dict(id=i,name=name,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:9}{name}  |  {detail}',flush=True)
def shift(F,w,d):
    for j,q in F['J'][w].items():
        if isinstance(q,list) and len(q)==3 and not isinstance(q[0],list) and j not in('face','right','up','chestf','chestr','spine','nose'): F['J'][w][j]=[q[0]+d[0],q[1]+d[1],q[2]+d[2]]
mfail=lambda b,sh=SHOTS:{(r['rule'],r['shot']) for r in MV.check(b,sh) if r['verdict']=='FAIL'}
MB=mfail(BAKE); print('--- baseline, movement gate on the untouched baked data:','clean' if not MB else f'ALREADY FAILS, and stays failed: {sorted(MB)}')
def mneg(i,name,plant,want,shots=None):
    b=copy.deepcopy(BAKE); sh=copy.deepcopy(shots or SHOTS); plant(b,sh); new=mfail(b,sh)-MB; report(i,name,want not in MB and want in new,f"untouched data already fails this rule there: {want in MB}; new failures: {sorted(new) or 'none'}; wanted {want}")
def mpos(i,name,plant):
    b=copy.deepcopy(BAKE); sh=copy.deepcopy(SHOTS); plant(b,sh); new=mfail(b,sh)-MB; report(i,name,not new,f"new failures: {sorted(new) or 'none'}; wanted none")
def f(b,s):
    for n in list(span('S'))[5:9]: b['frames'][n]['J']['hero']['Lankle'][1]=-.05
mneg('MOV-N1','a foot goes 5 cm under the floor in the baked data',f,('MOV-01','S'))
def f(b,s): n=list(span('S'))[10]; q=b['frames'][n]['J']['hero']['Rhand']; q[0]+=1.5
mneg('MOV-N2','a hand is 1.5 m somewhere else for one frame',f,('MOV-02','S'))
def glide(b,s):
    for k,n in enumerate(list(span('S'))[4:12]): shift(b['frames'][n],'spiky',(-.42*(k+1),0,0))
    for n in list(span('S'))[12:]: shift(b['frames'][n],'spiky',(-.42*8,0,0))
mneg('MOV-N3','a body travels at 10 m/s with nothing in the plan to throw it',glide,('MOV-02','S'))
def f(b,s): glide(b,s); a,_=next(q for q in s if q['id']=='S')['t']; next(q for q in s if q['id']=='S')['forces']=[dict(name='test shove',on=['spiky'],t=(a+4/24,a+12/24),dir=(-1,0,0),accel=40)]
mpos('MOV-P1','the same travel under an outside force authored in the plan is inside the raised limit (the blocking gate still judges the force)',f)
def f(b,s): b['frames'][list(span('S'))[6]]['diag']['hero']['over']=.05
mneg('MOV-N4','the rig could not reach a leg target',f,('MOV-03','S'))
def f(b,s): d=b['frames'][list(span('S'))[6]]['diag']['hero']; d['arm']=.05; d['moving']=False
mneg('MOV-N5','a settled hand is short of what it holds',f,('MOV-03','S'))
def f(b,s): d=b['frames'][list(span('S'))[6]]['diag']['hero']; d['arm']=.05; d['moving']=True
mpos('MOV-P2','a hand still travelling between poses is not judged for reach',f)
def turn(b,deg):
    j=b['frames'][list(span('S'))[6]]['J']['hero']; up=np.array(j['spine'],float); up/=np.linalg.norm(up); cf=np.array(j['chestf'],float); cf=cf-(cf@up)*up; cf/=np.linalg.norm(cf); a=np.radians(deg); j['nose']=list(map(float,cf*np.cos(a)+np.cross(up,cf)*np.sin(a)))
def f(b,s): turn(b,95); b['frames'][list(span('S'))[6]]['diag']['hero']['neck']=0.
mneg('MOV-N6','a head turned 95 degrees from the chest in the joints, while the rig reports 0',f,('MOV-04','S'))
def f(b,s): turn(b,70); b['frames'][list(span('S'))[6]]['diag']['hero']['neck']=95.
mpos('MOV-P3','the rig reports 95 degrees but the joints measure 70: the measurement decides, not the report',f)
def f(b,s):
    for n in list(span('S'))[5:9]: j=b['frames'][n]['J']['hero']; h_,k_=np.array(j['Lhip']),np.array(j['Lknee']); j['Lknee']=list(map(float,h_+(k_-h_)*.85))
mneg('MOV-N9','a thigh is 15% short for four frames while the rig reports nothing wrong',f,('MOV-08','S'))
def f(b,s): b['frames'][list(span('S'))[6]]['diag']['hero']['over']=float('nan')
mneg('MOV-N10','a rig report with a number that is not a number cannot be passed',f,('MOV-00','all'))
def f(b,s): b['frames'][list(span('S'))[6]]['J']['hero']['Rhand'][1]=float('inf')
mneg('MOV-N11','a joint at infinity cannot be passed',f,('MOV-00','all'))
def f(b,s): b['frames'][list(span('S'))[6]]['diag']['hero'].pop('root')
mneg('MOV-N12','a rig report with a field missing cannot be passed',f,('MOV-00','all'))
short=sorted({k[1] for k in MB if k[0]=='MOV-08'}); report('MOV-R1','measured from the joints, the real sample has limbs that change length; the rig never reported it',bool(short) and not any(k[0]=='MOV-03' for k in MB),f"limbs change length in shots {short}; the rig's own reach report (MOV-03) fails in: {sorted(k[1] for k in MB if k[0]=='MOV-03') or 'none'}")
def f(b,s):
    for n in span('S'): F_=b['frames'][n]; F_['J']['spiky']=copy.deepcopy(F_['J']['hero']); shift(F_,'spiky',(.05,0,0))      # standing inside the hero for the whole shot
mneg('MOV-N7','two bodies in the same place',f,('MOV-05','S'))
def f(b,s):
    for n in span('S'): b['frames'][n].pop('diag')
mneg('MOV-N8','baked data that carries no rig measurements cannot be passed',f,('MOV-00','all'))
# ---- camera, from the baked camera
def cfail(b,axis=ANCHORS['axis']): return {(i,rule) for i,sev,rule,msg in CG.run(SHOTS,CG.Baked(b,SHOTS),axis)[0] if sev=='FAIL'}
CB=cfail(BAKE); print('--- baseline, camera gate on the untouched baked data:','clean' if not CB else f'ALREADY FAILS {sorted(CB)}')
def cneg(i,name,plant,want):
    b=copy.deepcopy(BAKE); plant(b); new=cfail(b)-CB; report(i,name,not CB and want in new,f"baseline clean: {not CB}; new failures: {sorted(new) or 'none'}; wanted {want}")
def f(b):
    for n in span('B'): b['frames'][n]['eye'][1]=.02
cneg('CAM-N1','the baked camera is under the floor for a shot',f,('B','ground'))
def f(b):
    for n in list(span('K'))[8:]: b['frames'][n]['eye'][0]+=3.0
cneg('CAM-N2','the baked camera jumps 3 m in the middle of a shot',f,('K','smooth'))
foc=next(s for s in SHOTS if s.get('focus') and s['id'] not in('O',)); 
def f(b):
    for n in span(foc['id']): shift(b['frames'][n],foc['focus'],(0,0,60))
cneg('CAM-N3','the person the shot is about is not in the baked picture',f,(foc['id'],'focus'))
import scene34
live={(i,rule) for i,sev,rule,msg in CG.run(SHOTS,CG.Live(scene34),(9,1,5))[0] if sev=='FAIL'}; b=copy.deepcopy(BAKE)
for n in span('B'): b['frames'][n]['eye'][1]=.02
report('CAM-N4','the same fault is invisible to a check that reads the scene, which is why the gate reads the baked data',not live and ('B','ground') in cfail(b),f"scene-reading check: {sorted(live) or 'no failures'}; baked-data check: {sorted(cfail(b)-CB)}")
on=next(s for s in SHOTS if s.get('on')); b=copy.deepcopy(BAKE)
for n in span(on['id']): b['frames'][n]['diag'].pop(on['on'],None)
try: cfail(b); ok=False
except SystemExit: ok=True
report('CAM-N5','a travelling camera with no baked path point to travel with is refused, not guessed',ok,'refused' if ok else 'ran anyway')
# ================= step 2b: camera exception, scene anchors
import gateset, types
class Fix(gateset.Ctx):
    def __init__(s,b,plan): s._b=b; s._p=plan
    def bake(s): return s._b
    def plan(s): return s._p
PL=types.SimpleNamespace(SHOTS=SHOTS,ANCHORS=ANCHORS); E=gateset.g_camera(Fix(BAKE,PL)); o=[e for e in E if e['shot']=='O']
report('CAM-N6','a camera exception written in the plan is a finding for a person to decide, never a pass',bool(o) and all(e['verdict']=='NEEDS REVIEW' for e in o) and gateset.CK.agg(E)=='NEEDS REVIEW',f"shot O: {[(e['rule'],e['verdict']) for e in o]}; camera gate as a whole: {gateset.CK.agg(E)}")
E=gateset.g_camera(Fix(BAKE,types.SimpleNamespace(SHOTS=SHOTS))); a_=[e for e in E if e['rule']=='CAM-axis']
report('CAM-N7','a plan that names no line-of-action anchor is not judged against a built-in default; that is a finding',len(a_)==1 and a_[0]['verdict']=='NEEDS REVIEW' and not cfail(BAKE,None),f"axis: {[(e['verdict'],e['observed'][:60]) for e in a_]}")
x0,y0,z0=ANCHORS['axis']; mirror=cfail(BAKE,(x0,y0,-40.)); report('CAM-N8','the axis rule measures against the anchor the scene gives: with the anchor on the other side, cameras have crossed the line',any(r=='axis' for _,r in mirror) and not any(r=='axis' for _,r in CB),f"with the scene's own anchor: {sorted(i for i,r in CB if r=='axis') or 'no crossing'}; anchor moved behind the cameras: crossing in {len([1 for _,r in mirror if r=='axis'])} shots")
# ================= step 1b: manifest writes under failure
from manifest import Manifest,guard,Blocked; import check as CK, signal, time
def refuses(fn,exc=(ValueError,Blocked,SystemExit)):
    try: fn(); return False
    except exc: return True
EV=[dict(rule='T',verdict='PASS',observed='fixture')]; POL=dict(raw=['panel'],gates={'film':{'look':'t-1'}})
def mini():
    d=Path(tempfile.mkdtemp(dir=T)); m=Manifest(d/'manifest.json'); (d/'p').write_text('A'); m.register('p','panel','p'); (d/'f').write_text('film'); m.register('film','film','f',parents=['p']); m.record('film','look','PASS',EV,rule_version='t-1'); return d,m
d,m=mini(); old=Manifest(d/'manifest.json'); (d/'q').write_text('q'); m.register('q','panel','q'); old.d['artifacts'].pop('film'); r_=refuses(old.save); n=Manifest(d/'manifest.json')
report('TX-01','a stale whole copy cannot overwrite newer records (compare-and-swap on the revision)',r_ and 'film' in n.d['artifacts'] and 'q' in n.d['artifacts'],f"refused: {r_}; newer records still on file: {'q' in n.d['artifacts'] and 'film' in n.d['artifacts']}")
d,m=mini(); rev=Manifest(d/'manifest.json').d['rev']
DIE='import sys,os,fcntl,signal; p=sys.argv[1]; f=open(p+"/manifest.json.lock","w"); fcntl.flock(f,fcntl.LOCK_EX); open(p+f"/manifest.json.{os.getpid()}.tmp","w").write("{ half a rec"); os.kill(os.getpid(),signal.SIGKILL)'
subprocess.run([sys.executable,'-c',DIE,str(d)]); t0=time.time(); n=Manifest(d/'manifest.json'); (d/'z').write_text('z'); n.register('z','panel','z'); dt=time.time()-t0
report('TX-02','a writer killed while holding the lock, half way through writing: the manifest is whole and the next writer is not stuck',n.d['rev']==rev+1 and 'film' in Manifest(d/'manifest.json').d['artifacts'] and dt<5,f"file readable, revision {rev} -> {n.d['rev']}, next write took {dt:.2f} s")
def order(first):
    d,m=mini(); a=Manifest(d/'manifest.json'); b=Manifest(d/'manifest.json'); (d/'p').write_text('B')
    w1=lambda:a.register('p','panel','p'); w2=lambda:refuses(lambda:b.record('film','look','PASS',EV,rule_version='t-1'))
    (w1(),w2()) if first=='parent' else (w2(),w1()); return {x['code'] for x in Manifest(d/'manifest.json').problems(['film'],POL)}
a,b=order('parent'),order('child'); report('TX-03','two writers, one changing an input while the other approves the film made from it: the film is stale whichever lands first',{'STALE INPUT'}<=a and {'STALE INPUT'}<=b,f'input first: {sorted(a)}; approval first: {sorted(b)}')
import manifest as MF, shutil as SH
d,m=mini(); m.source('test fixture',True,by='test'); MF.promote(m,'film',POL,d/'release/film'); n=Manifest(d/'manifest.json')
report('TX-04','control: a clean, permitted file is released, read-only, and the release is on record',(d/'release/film').read_text()=='film' and not os.access(d/'release/film',os.W_OK) and len(n.d['releases'])==1 and len(list((d/'release').iterdir()))==1,f"released: {(d/'release/film').exists()}, writable: {os.access(d/'release/film',os.W_OK)}, releases on record: {len(n.d['releases'])}")
d,m=mini(); m.source('test fixture',True,by='test'); real=SH.copyfile
def swap(a,b,*k,**kw): Path(a).write_text('swapped after the check'); return real(a,b,*k,**kw)
SH.copyfile=swap
try: r_=refuses(lambda:MF.promote(m,'film',POL,d/'release/film'))
finally: SH.copyfile=real
report('TX-05','the file is swapped between the check and the copy: nothing reaches the release folder',r_ and not list((d/'release').iterdir()) and not Manifest(d/'manifest.json').d['releases'],f"refused: {r_}; files in the release folder: {len(list((d/'release').iterdir()))}; releases on record: {len(Manifest(d/'manifest.json').d['releases'])}")
d,m=mini(); m.source('test fixture',True,by='test'); stale=Manifest(d/'manifest.json'); Manifest(d/'manifest.json').record('film','look','FAIL',[dict(rule='T',verdict='FAIL',observed='fixture: failed after the first tool read the manifest')],rule_version='t-1'); r_=refuses(lambda:MF.promote(stale,'film',POL,d/'release/film'))
report('TX-06','a tool holding an older copy of the manifest, in which the film still passed, cannot release it',r_ and not (d/'release/film').exists(),f"refused: {r_}; released: {(d/'release/film').exists()}")
# ================= step 3: the one runner
RUN=[sys.executable,str(R/'studio/run.py')]
def go(pj,out): p=subprocess.run(RUN+[str(pj),'--out',str(out)],capture_output=True,text=True); rep=json.loads((Path(out)/'gate-report.json').read_text()) if (Path(out)/'gate-report.json').exists() else None; return p.returncode,rep
st=lambda rep:{r['stage']:r['state'] for r in rep['stages']}
c1,r1=go(R/'projects/storm-street.json',T/'storm'); c2,r2=go(R/'projects/ch34-sample.json',T/'ch34')
report('RUN-01','two unrelated projects through the same command: each ends in a grey film and a gate report',r1 and r2 and st(r1)=={'code':'REGISTERED','world':'RAN','grey':'RAN'} and st(r2)=={'code':'REGISTERED','bake':'RAN','grey':'RAN'} and (T/'storm/grey/5-blocking.mp4').exists() and (T/'ch34/grey/grey.mp4').exists() and (T/'storm/gate-report.md').exists(),f"storm-street: {st(r1) if r1 else 'no report'}; ch34-sample: {st(r2) if r2 else 'no report'}")
report('RUN-02','neither run is releasable and the report says why (exit code 3, not 0)',(c1,c2)==(3,3) and r1['release']['blocked'] and r2['release']['blocked'] and not r1['release']['source_authorised'],f"exit codes {c1}, {c2}; ch34-sample blocked by {sorted({p['code'] for p in r2['release']['problems']})}; storm-street by {sorted({p['code'] for p in r1['release']['problems']})}")
g=next(r for r in r2['stages'] if r['stage']=='grey'); report('RUN-03','the grey preview of movement that fails its gate is made, but only as a DRAFT that can never be released',g['draft'] and r2['files']['grey']['draft'] and any(p['code']=='DRAFT' for p in r2['release']['problems']) and next(r for r in r2['stages'] if r['stage']=='bake')['gates']['bake']['blocking']=='FAIL',f"bake blocking gate: {next(r for r in r2['stages'] if r['stage']=='bake')['gates']['bake']['blocking']}; grey registered as draft: {r2['files']['grey']['draft']}")
c3,r3=go(R/'projects/ch34-sample.json',T/'ch34b'); c4,r4=go(R/'projects/storm-street.json',T/'stormb'); V=lambda rep:{(i,g_):v for r in rep['stages'] for i,G_ in r['gates'].items() for g_,v in G_.items()}; FI=lambda o:sorted(e.get('finding','') for v in json.loads((o/'manifest.json').read_text())['verdicts'] for e in v['evidence'])
report('RUN-04','made twice from nothing, the output is the same: same movement data, same world, same verdicts, same findings',r2['files']['bake']['sha256']==r3['files']['bake']['sha256'] and r1['files']['world']['sha256']==r4['files']['world']['sha256'] and V(r2)==V(r3) and FI(T/'ch34')==FI(T/'ch34b'),f"movement data identical: {r2['files']['bake']['sha256']==r3['files']['bake']['sha256']}; world identical: {r1['files']['world']['sha256']==r4['files']['world']['sha256']}; verdicts identical: {V(r2)==V(r3)}; {len(FI(T/'ch34'))} findings identical: {FI(T/'ch34')==FI(T/'ch34b')}")
t0=time.time(); c5,r5=go(R/'projects/ch34-sample.json',T/'ch34'); dt=time.time()-t0
report('RUN-05','run again with nothing changed, no stage does any work and no version moves',st(r5)=={'code':'REGISTERED','bake':'CURRENT','grey':'CURRENT'} and {i:f['version'] for i,f in r5['files'].items()}=={i:f['version'] for i,f in r2['files'].items()} and all(r['attempts']==0 for r in r5['stages']),f"{st(r5)} in {dt:.1f} s; versions unchanged: {[f['version'] for f in r5['files'].values()]}")
# a non-diagnostic stage that needs the failing movement data
pj=json.loads((R/'projects/ch34-sample.json').read_text()); pj['stages'].append(dict(id='draw',needs=['bake'],run=['{py}','-c',"open(r'%s','w').write('drawn')"%(T/'ch34/drawn.txt')],makes=[dict(id='art',kind='data',path='drawn.txt')])); (T/'p-draw.json').write_text(json.dumps(pj)); c6,r6=go(T/'p-draw.json',T/'ch34'); dr=next(r for r in r6['stages'] if r['stage']=='draw')
report('RUN-06','a stage that is not a diagnostic and needs the failing movement data does not run',c6==1 and dr['state']=='BLOCKED' and not (T/'ch34/drawn.txt').exists() and any('FAIL bake [blocking]' in w for w in dr['why']),f"exit {c6}; draw: {dr['state']}, nothing written: {not (T/'ch34/drawn.txt').exists()}; because: {dr['why'][:2]}")
# a world with a planted fault
bad_world="import json,subprocess,sys; subprocess.run([sys.executable,r'%s',sys.argv[1]],check=True); d=json.load(open(sys.argv[1])); next(e for e in d['entities'] if e['id']=='runner').update(size=[.5,3,.4]); json.dump(d,open(sys.argv[1],'w'),indent=1)"%(R/'world/world_storm_street.py')
pj=json.loads((R/'projects/storm-street.json').read_text()); pj['stages'][1]['run']=['{py}','-c',bad_world,'{out}/world.json']; (T/'p-giant.json').write_text(json.dumps(pj)); c7,r7=go(T/'p-giant.json',T/'giant'); gr=next(r for r in r7['stages'] if r['stage']=='grey')
report('RUN-07','a world that fails its gate (a three-metre person in a normal street): nothing is made from it',c7==1 and next(r for r in r7['stages'] if r['stage']=='world')['gates']['world']['world']=='FAIL' and gr['state']=='BLOCKED' and not (T/'giant/grey').exists(),f"exit {c7}; world gate: {next(r for r in r7['stages'] if r['stage']=='world')['gates']['world']['world']}; grey: {gr['state']}; grey folder made: {(T/'giant/grey').exists()}")
# small made-up projects for interruption, change and retry
def tiny(name,b_cmd,extra=None):
    d=T/name; d.mkdir(); (d/'in.txt').write_text('one'); cp="import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])"
    S_=[dict(id='src',files=[str(d/'in.txt')],kind='data'),dict(id='a',needs=['src'],run=['{py}','-c',cp,str(d/'in.txt'),'{out}/a.txt'],makes=[dict(id='a',kind='data',path='a.txt')]),dict(id='b',needs=['a'],run=b_cmd,makes=[dict(id='b',kind='data',path='b.txt')],**(extra or {})),dict(id='c',needs=['b'],run=['{py}','-c',cp,'{out}/b.txt','{out}/c.txt'],makes=[dict(id='c',kind='data',path='c.txt')])]
    (d/'p.json').write_text(json.dumps(dict(name=name,source=dict(origin='test fixture',authorised=True),stages=S_))); return d
slow="import sys,os,time,shutil\nopen(sys.argv[3],'w').write('started')\nwhile os.path.exists(sys.argv[4]): time.sleep(.05)\nshutil.copy(sys.argv[1],sys.argv[2])"
d=tiny('halt',None); pj=json.loads((d/'p.json').read_text()); pj['stages'][2]['run']=['{py}','-c',slow,'{out}/a.txt','{out}/b.txt',str(d/'started'),str(d/'hold')]; (d/'p.json').write_text(json.dumps(pj)); (d/'hold').write_text('x')
p=subprocess.Popen(RUN+[str(d/'p.json'),'--out',str(d/'out')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True); t0=time.time()
while not (d/'started').exists() and time.time()-t0<20: time.sleep(.05)
os.killpg(p.pid,signal.SIGKILL); p.wait(); mid=set(Manifest(d/'out/manifest.json').d['artifacts']); (d/'hold').unlink(); (d/'started').unlink(); c8,r8=go(d/'p.json',d/'out')
report('RUN-08','the runner is killed in the middle of a stage; started again it keeps what was finished and redoes only what was not',mid=={'src:'+str(d/'in.txt'),'a'} and c8==3 and st(r8)=={'src':'REGISTERED','a':'CURRENT','b':'RAN','c':'RAN'} and (d/'out/c.txt').read_text()=='one',f"on record when killed: {sorted(x for x in mid if not x.startswith('src:'))}; after restart: {st(r8)}; exit {c8}")
report('RUN-09','a project file that claims release permission is not believed',not Manifest(d/'out/manifest.json').d['source']['authorised'] and c8==3 and r8['release']['blocked'] and not r8['release']['problems'],f"the fixture's project file says authorised: true; the manifest records {Manifest(d/'out/manifest.json').d['source']['authorised']}; exit {c8}, release blocked: {r8['release']['blocked']}, with no other problem on file")
(d/'in.txt').write_text('two'); c9,r9=go(d/'p.json',d/'out'); report('RUN-10','a source file changes: everything made from it is made again and gets a new version',st(r9)=={'src':'REGISTERED','a':'RAN','b':'RAN','c':'RAN'} and (d/'out/c.txt').read_text()=='two' and r9['files']['c']['version']==2,f"{st(r9)}; c is version {r9['files']['c']['version']} and reads {(d/'out/c.txt').read_text()!r}")
flaky="import sys,os,shutil\nn=int(open(sys.argv[3]).read()) if os.path.exists(sys.argv[3]) else 0\nopen(sys.argv[3],'w').write(str(n+1))\nsys.exit(1) if n<int(sys.argv[4]) else shutil.copy(sys.argv[1],sys.argv[2])"
d=tiny('flaky',None); pj=json.loads((d/'p.json').read_text()); pj['stages'][2].update(run=['{py}','-c',flaky,'{out}/a.txt','{out}/b.txt',str(d/'count'),'1'],retries=1); (d/'p.json').write_text(json.dumps(pj)); c10,r10=go(d/'p.json',d/'out'); b_=next(r for r in r10['stages'] if r['stage']=='b')
report('RUN-11','a command that fails once and then works is retried and the run completes',c10==3 and b_['state']=='RAN' and b_['attempts']==2 and st(r10)['c']=='RAN',f"b: {b_['state']} after {b_['attempts']} tries; c: {st(r10)['c']}")
d=tiny('broken',None); pj=json.loads((d/'p.json').read_text()); pj['stages'][2].update(run=['{py}','-c',flaky,'{out}/a.txt','{out}/b.txt',str(d/'count'),'99'],retries=2); (d/'p.json').write_text(json.dumps(pj)); c11,r11=go(d/'p.json',d/'out'); b_=next(r for r in r11['stages'] if r['stage']=='b')
report('RUN-12','a command that keeps failing stops after its allowed tries, and what needs it is blocked',c11==1 and b_['state']=='FAILED' and b_['attempts']==3 and st(r11)['c']=='BLOCKED' and not (d/'out/c.txt').exists() and 'b' not in Manifest(d/'out/manifest.json').d['artifacts'],f"exit {c11}; b: {b_['state']} after {b_['attempts']} tries; c: {st(r11)['c']}; nothing registered for b: {'b' not in Manifest(d/'out/manifest.json').d['artifacts']}")
d=tiny('moved',None); pj=json.loads((d/'p.json').read_text()); pj['stages'][2]['run']=['{py}','-c',"import sys,shutil; open(sys.argv[1],'a').write(' and more'); shutil.copy(sys.argv[1],sys.argv[2])",'{out}/a.txt','{out}/b.txt']; (d/'p.json').write_text(json.dumps(pj)); c12,r12=go(d/'p.json',d/'out'); b_=next(r for r in r12['stages'] if r['stage']=='b')
report('RUN-14','an input changes while the stage that reads it is running: nothing that stage made is registered',c12==1 and b_['state']=='FAILED' and 'b' not in Manifest(d/'out/manifest.json').d['artifacts'] and st(r12)['c']=='BLOCKED',f"b: {b_['state']} ({b_['why'][0][:60]}); registered: {'b' in Manifest(d/'out/manifest.json').d['artifacts']}; c: {st(r12)['c']}")
import blocking as BKG; mm=Manifest(T/'ch34/manifest.json'); mm.record('bake','blocking','PASS',[dict(rule='BLK',verdict='PASS',observed='written into the manifest by hand')],rule_version=BKG.RULES,tool='blocking@000000000000'); forged=mm.verdict('bake','blocking',BKG.RULES)['verdict']
c13,r13=go(R/'projects/ch34-sample.json',T/'ch34'); g13=next(r for r in r13['stages'] if r['stage']=='bake')['gates']['bake']['blocking']; now_=Manifest(T/'ch34/manifest.json').verdict('bake','blocking',BKG.RULES)['verdict']
report('RUN-15','a PASS written into the manifest by hand under a tool name does not stand: the gate is run again and its own result replaces it',forged=='PASS' and now_=='FAIL' and g13.startswith('FAIL (the record said PASS') and st(r13)['bake']=='CURRENT',f"on record after the forgery: {forged}; after the next run: {now_}; the report says: {g13[:90]}")
L=[json.loads(x) for x in (T/'ch34/logs/run.jsonl').read_text().splitlines()]; report('RUN-13','every run writes a structured log: time, level, service and run id on every line',all({'timestamp','level','service','runId','message'}<=set(x) for x in L) and len({x['runId'] for x in L})>=2,f"{len(L)} lines, {len({x['runId'] for x in L})} runs")
shutil.rmtree(T,ignore_errors=True); bad=[o for o in OUT if o['state']=='FAIL']
if DEST: DEST.parent.mkdir(parents=True,exist_ok=True); json.dump(dict(total=len(OUT),passed=len(OUT)-len(bad),tests=OUT),open(DEST,'w'),indent=1)
print(f"\nM1 suite: {len(OUT)-len(bad)} of {len(OUT)} passed"+(('; FAILED: '+', '.join(o['id'] for o in bad)) if bad else '')); sys.exit(1 if bad else 0)
