"""M1 REGRESSION SUITE: the production system itself. Grows with each M1 step; regress/m0.py stays the suite for the approval mechanism.
python3 regress/m1.py [OUT.json]      exit 1 if any test fails. Needs only this repository: it bakes the grey movement data into a temporary folder.

Step 1b: manifest writes under failure (a stale copy, a writer that dies, two writers and a file downstream).
Step 3: the one runner. Both projects go through the same command; outputs are reproducible; a second run does no work; an interrupted run
picks up where it stopped; a failed gate or a failed command blocks what depends on it; a diagnostic stage still runs but only as a DRAFT.

Step 3b (Dot's review of the runner): every attempt writes into its own staging folder and only complete output sets are published,
under the lock, after the inputs are compared again by fingerprint and version; scripts are inputs; a diagnostic stage always makes a
DRAFT; the project file is validated and is no authority; a checker that stops the process is a FAIL on record; all evidence is kept.

Step 4: signed decisions. A person's decision counts only with a signature that verifies against the trust registry, made by someone
whose role may take it. Keys here are throwaway test keys made when the suite runs (regress/keys.py); the pinned registry enrols nobody.

Step 2b (Dot's corrections): the neck and limb lengths are MEASURED from the baked joints, the rig's own report is not taken as proof; a
camera exception written in the plan is a finding for a person, not a pass; the line of action is the scene's own anchor; a promotion is
re-checked against the bytes actually copied; gates are run every time, so a verdict written into the manifest by hand does not stand.

Step 2: the movement and camera gates read the BAKED data, never the scene. Each negative test first shows the untouched baked data has no
failure of that rule IN THAT SHOT, then plants one fault in a copy of the baked data only. The scene code is not touched, so a gate that still read the
scene would miss every one of them."""
import sys,os,json,copy,hashlib,tempfile,subprocess,shutil,numpy as np; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'plan')]; DEST=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None; os.chdir(R/'grey3d')
import movement as MV, timeline as TL, camera_gate as CG; from shots34 import SHOTS,ANCHORS
T=Path(tempfile.mkdtemp()); OUT=[]; p=subprocess.run([sys.executable,'bake.py','scene34.py',str(T/'bake.json')],cwd=R/'grey3d',capture_output=True,text=True)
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
short=sorted({k[1] for k in MB if k[0]=='MOV-08'}); report('MOV-R1','measured from the joints, the sample has no limb that changes length any more (before the M2 limb repair it had, in shots D to O, and the rig never reported it: regress/m2.py LIMB-04 keeps that old fault as its negative control, MOV-N9 plants one here)',not short and not any(k[0]=='MOV-03' for k in MB),f"limbs change length in shots {short or 'none'}; the rig's own reach report (MOV-03) fails in: {sorted(k[1] for k in MB if k[0]=='MOV-03') or 'none'}")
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
# a stand-in for a checker in tests whose subject is another rule: "the fixture's check, run again, finds what the fixture recorded".
# The boundary itself (no checks of one's own: nothing released; checks that disagree with the record: nothing released) is REL-04 to REL-06.
AGREE=lambda m:(lambda i,version,fp,g,rv:(m.verdict(i,g,rv) or {}).get('verdict'))
PREFIX=b'\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00qt  '+b'inert test metadata'
def mini():
    d=Path(tempfile.mkdtemp(dir=T)); m=Manifest(d/'manifest.json'); (d/'p').write_text('A'); m.register('p','panel','p'); (d/'f.mov').write_bytes(PREFIX); m.register('film','film','f.mov',parents=['p']); m.record('film','look','PASS',EV,rule_version='t-1'); return d,m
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
import signer as SG, keys
TRUST,PPL=keys.make(T/'people',dict(owner='owner',rev='reviewer',stranger=None,gone='reviewer')); SG.TRUST=TRUST; OW,RVW=PPL['owner'],PPL['rev']
# These are deliberately non-playable header-only metadata fixtures. Their
# fake witnesses stand in only for release-transaction testing, not codec QA.
PROMOTE_POLICY=copy.deepcopy(POL); PROMOTE_POLICY['gates']['film'].update({'timeline':'fixture-time','final-decoded':'fixture-decoded','sequence':'fixture-sequence','shot':'fixture-shot','playback':'owner-1'}); PROMOTE_POLICY['human']={'playback':'owner'}
def approved_mini():
    d,m=mini()
    for g,rv in PROMOTE_POLICY['gates']['film'].items():
        if g!='look':m.record('film',g,'PASS',EV,rule_version=rv,by=OW if g=='playback' else None)
    m.source('test fixture',True,by=OW)
    return d,m
d,m=approved_mini(); MF.promote(m,'film',PROMOTE_POLICY,d/'release/film.mov',AGREE(m)); n=Manifest(d/'manifest.json')
report('TX-04','control: a permitted inert test payload is copied read-only and recorded (not codec evidence)',(d/'release/film.mov').read_bytes()==PREFIX and not os.access(d/'release/film.mov',os.W_OK) and len(n.d['releases'])==1 and len(list((d/'release').iterdir()))==1,f"fixture copied: {(d/'release/film.mov').exists()}, releases on record: {len(n.d['releases'])}")
d,m=approved_mini(); real=SH.copyfile
def swap(a,b,*k,**kw): Path(a).write_text('swapped after the check'); return real(a,b,*k,**kw)
SH.copyfile=swap
try: r_=refuses(lambda:MF.promote(m,'film',PROMOTE_POLICY,d/'release/film.mov',AGREE(m)))
finally: SH.copyfile=real
report('TX-05','the file is swapped between the check and the copy: nothing reaches the fixture release folder',r_ and not list((d/'release').iterdir()) and not Manifest(d/'manifest.json').d['releases'],f"refused: {r_}; files in the release folder: {len(list((d/'release').iterdir()))}; releases on record: {len(Manifest(d/'manifest.json').d['releases'])}")
d,m=approved_mini(); stale=Manifest(d/'manifest.json'); Manifest(d/'manifest.json').record('film','look','FAIL',[dict(rule='T',verdict='FAIL',observed='fixture: failed after the first tool read the manifest')],rule_version='t-1'); r_=refuses(lambda:MF.promote(stale,'film',PROMOTE_POLICY,d/'release/film.mov',AGREE(stale)))
report('TX-06','a tool holding an older copy of the manifest, in which the fixture still passed, cannot promote it',r_ and not (d/'release/film.mov').exists(),f"refused: {r_}; copied: {(d/'release/film.mov').exists()}")
# ================= step 4: signed decisions
POLH=dict(raw=['panel'],human={'playback':'owner','review':'reviewer'},gates={'film':{'look':'t-1','playback':'own-1','review':'rev-1'}}); RVF=[dict(rule='T',verdict='NEEDS REVIEW',shot='A',frames=[1,2],observed='fixture: is this a hold or a freeze?')]
def sfix(project='fixture'):
    d=Path(tempfile.mkdtemp(dir=T)); m=Manifest(d/'manifest.json',project=project); (d/'p').write_text('A'); m.register('p','panel','p'); (d/'f').write_text('film'); m.register('film','film','f',parents=['p']); return d,m
def machine(m,look='PASS',rv='t-1'): m.record('film','look',look,EV if look=='PASS' else RVF,rule_version=rv,tool='look@fixture')
def people(m,play=None,review=None): m.record('film','playback','PASS',EV,rule_version='own-1',by=play or OW); m.record('film','review','PASS',EV,rule_version='rev-1',by=review or RVW)
def held(m,pol=POLH):
    try: mm_=Manifest(m.path,trust=m.trust); MF.guard(mm_,['film'],pol,'release',AGREE(mm_)); return set()
    except Blocked as x: return {(q['code'],q.get('gate') or q['artifact']) for q in x.problems}
def sig(i,name,ok,detail): report(i,name,ok,detail)
d,m=sfix(); m.source('fixture',True,by=OW); machine(m,'NEEDS REVIEW'); people(m); b0=held(m); fid=m.findings('film','look')[0]['finding']; m.resolve('film','look',fid,by=RVW,reason='watched at speed: an intended hold',evidence='grey preview, frames 1 to 2'); b1=held(m)
sig('SIG-01','control: the owner signs release permission and playback, a reviewer signs the look and resolves the finding: release is clear',b0=={('NEEDS REVIEW','look')} and not b1,f"before the reviewer's decision: {sorted(b0)}; after: {sorted(b1) or 'clear'}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m); m.record('film','playback','PASS',EV,rule_version='own-1',tool='some-tool'); m.record('film','review','PASS',EV,rule_version='rev-1',by=RVW); b=held(m); typed=refuses(lambda:m.record('film','playback','PASS',EV,rule_version='own-1',by='owner')) and refuses(lambda:m.source('fixture',True,by='owner'))
sig('SIG-02','unsigned: a tool records the owner\'s playback as PASS, and a caller types the name "owner": neither counts',('UNSIGNED','playback') in b and typed,f"tool-recorded playback: {sorted(b)}; typed name refused when recording and when granting release: {typed}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m); people(m,play=RVW); b=held(m); r1=refuses(lambda:m.source('fixture',True,by=RVW))
sig('SIG-03','wrong role: a reviewer signs the owner\'s playback and tries to grant release permission',('BAD SIGNATURE','playback') in b and r1,f"reviewer-signed playback: {sorted(b)}; reviewer granting release permission refused: {r1}")
d,m=sfix(); other,OUTS=keys.make(T/'outsider',dict(mallory='owner')); m2=Manifest(d/'manifest.json',trust=other); m2.source('fixture',True,by=OUTS['mallory']); machine(m2); people(m2,play=OUTS['mallory'],review=OUTS['mallory']); own_view=held(m2); b=held(m); r1=refuses(lambda:m.record('film','playback','PASS',EV,rule_version='own-1',by=OUTS['mallory']))
sig('SIG-04','unknown key: decisions signed under a registry somebody made for themselves count for nothing under the real one',not own_view and {('NOT AUTHORISED','source'),('BAD SIGNATURE','playback'),('BAD SIGNATURE','review')}<=b and r1,f"under their own registry: {sorted(own_view) or 'clear'}; under the real registry: {sorted(b)}; signing directly refused: {r1}")
d,m=sfix(); r1=refuses(lambda:m.record('film','review','PASS',EV,rule_version='rev-1',by=PPL['stranger'])); r2=refuses(lambda:m.source('fixture',True,by=PPL['stranger']))
sig('SIG-05','an enrolled key with no role: the signature is good and still nothing is granted (signature and role are checked separately)',r1 and r2,f"review refused: {r1}; release permission refused: {r2}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m,'NEEDS REVIEW'); people(m); fid=m.findings('film','look')[0]['finding']; m.resolve('film','look',fid,by=PPL['gone'],reason='r',evidence='e'); b0=held(m); (TRUST/'revoked').write_text(' '.join(Path(str(PPL['gone'].key)+'.pub').read_text().split()[:2])+'\n'); b1=held(m); r1=refuses(lambda:m.resolve('film','look',fid,by=PPL['gone'],reason='r',evidence='e')); (TRUST/'revoked').write_text('')
sig('SIG-06','revoked key: a decision that counted stops counting once its key is revoked, and the key can sign nothing new',not b0 and ('NEEDS REVIEW','look') in b1 and r1,f"before revocation: {sorted(b0) or 'clear'}; after: {sorted(b1)}; new decision refused: {r1}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m,'NEEDS REVIEW'); people(m); fid=m.findings('film','look')[0]['finding']; m.resolve('film','look',fid,by=RVW,reason='r',evidence='e'); b0=held(m); (d/'f').write_text('film, recut'); m.register('film','film','f',parents=['p']); machine(m,'NEEDS REVIEW'); people(m); a=m.d['artifacts']['film']; m.d['resolutions'][-1].update(version=a['version'],fp=a['fp']); m.save(); b1=held(m)
sig('SIG-07','replay against a new version: an old decision rewritten to point at the re-cut film does not verify',not b0 and a['version']==2 and ('NEEDS REVIEW','look') in b1,f"version 1 with its decision: {sorted(b0) or 'clear'}; version {a['version']} with the same decision re-pointed by hand: {sorted(b1)}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m,'NEEDS REVIEW'); people(m); fid=m.findings('film','look')[0]['finding']; m.resolve('film','look',fid,by=RVW,reason='r',evidence='e'); machine(m,'NEEDS REVIEW',rv='t-2'); m.d['resolutions'][-1].update(rule_version='t-2'); m.save(); P2=copy.deepcopy(POLH); P2['gates']['film']['look']='t-2'; b1=held(m,P2)
sig('SIG-08','replay against new rules: a decision taken under the old rules, re-labelled for the new ones, does not verify',('NEEDS REVIEW','look') in b1,f"under the new rules: {sorted(b1)}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m,'NEEDS REVIEW'); people(m); fid=m.findings('film','look')[0]['finding']; m.resolve('film','look',fid,by=RVW,reason='r',evidence='e'); m.d['resolutions'][-1]['evidence']='something else was looked at'; m.save(); b1=held(m)
d2,m2=sfix(); m2.source('fixture',True,by=OW); machine(m2); people(m2); [v['evidence'][0].update(observed='rewritten after signing') for v in m2.d['verdicts'] if v['gate']=='playback']; m2.save(); b2=held(m2)
sig('SIG-09','changed evidence: a decision or a signed verdict whose evidence was edited after signing does not verify',('NEEDS REVIEW','look') in b1 and ('BAD SIGNATURE','playback') in b2,f"edited decision: {sorted(b1)}; edited playback verdict: {sorted(b2)}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m,'NEEDS REVIEW'); people(m); fid=m.findings('film','look')[0]['finding']; m.resolve('film','look',fid,by=RVW,reason='r',evidence='e'); m.d['verdicts'].append(copy.deepcopy(next(v for v in m.d['verdicts'] if v['gate']=='playback'))); m.save(); b1=held(m)
sig('SIG-10','the same signed event on record twice is a replay and does not count',('BAD SIGNATURE','playback') in b1,f"{sorted(b1)}")
d,m=sfix('project A'); m.source('fixture',True,by=OW); machine(m); people(m); b0=held(m); d2,m2=sfix('project B'); m2.d['source']=copy.deepcopy(m.d['source']); m2.d['verdicts']=copy.deepcopy(m.d['verdicts']); m2.save(); same=m2.d['artifacts']['film']['fp']==m.d['artifacts']['film']['fp']; b1=held(m2)
sig('SIG-11','copied to another project: the same file with the same signed records under another project name does not verify',not b0 and same and {('NOT AUTHORISED','source'),('BAD SIGNATURE','playback'),('BAD SIGNATURE','review')}<=b1,f"project A: {sorted(b0) or 'clear'}; identical file fingerprint in project B: {same}; project B: {sorted(b1)}")
d,m=sfix(); (d/'trust').mkdir(); [SH.copy(TRUST/n,d/'trust'/n) for n in('allowed_signers','roles.json','revoked')]; r1=refuses(lambda:Manifest(d/'manifest.json',trust=d/'trust')); lines=[l for l in (SG.PINNED/'allowed_signers').read_text().splitlines() if l.strip() and not l.startswith('#')]; pinned=Manifest(d/'manifest.json',trust=SG.PINNED); r2=refuses(lambda:pinned.source('fixture',True,by=OW)) and refuses(lambda:pinned.record('film','playback','PASS',EV,rule_version='own-1',by=OW))
sig('SIG-12','self-enrolment: a registry inside the project folder is refused, and the pinned registry enrols nobody, so a test key is no authority there',r1 and not lines and json.loads((SG.PINNED/'roles.json').read_text())=={} and r2,f"project-folder registry refused: {r1}; keys in the pinned registry: {len(lines)}; roles in it: {json.loads((SG.PINNED/'roles.json').read_text())}; test owner key refused under it: {r2}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m); people(m); b0=held(m); real=SG.BIN; SG.BIN='/nonexistent/ssh-keygen'; SG._seen.clear()
try: b1=held(m); r1=refuses(lambda:m.record('film','playback','PASS',EV,rule_version='own-1',by=OW))
finally: SG.BIN=real; SG._seen.clear()
sig('SIG-13','the signature tool is missing: nothing verifies, so nothing is released and nothing can be signed (fails closed)',not b0 and {('NOT AUTHORISED','source'),('BAD SIGNATURE','playback')}<=b1 and r1,f"with the tool: {sorted(b0) or 'clear'}; without it: {sorted(b1)}; signing refused: {r1}")
d,m=sfix(); m.source('fixture',True,by=OW); machine(m); people(m); v=next(x for x in m.d['verdicts'] if x['gate']=='playback'); F=m._facts(action='verdict',i='film',gate='playback',rule_version='own-1',finding='',decision='PASS',evidence=v['evidence'],who=v['by'],key=v['key_id'],event=v['event'],time=v['time']); q=subprocess.run([SG.BIN,'-Y','sign','-f',str(OW.key),'-n','git'],input=SG.canon(F),capture_output=True); good=refuses(lambda:(_ for _ in ()).throw(ValueError()) if SG.verify(F,v['sig'],TRUST,'owner')=='owner' else None); v['sig']=q.stdout.decode(); m.save(); b1=held(m)
sig('SIG-14','signed for something else: the same facts signed by the owner\'s key under another namespace do not verify here',good and q.returncode==0 and ('BAD SIGNATURE','playback') in b1,f"the proper signature verifies: {good}; the other-namespace signature: {sorted(b1)}")
# ================= step 3: the one runner
RUN=[sys.executable,str(R/'studio/run.py')]
def go(pj,out): p=subprocess.run(RUN+[str(pj),'--out',str(out)],capture_output=True,text=True); rep=json.loads((Path(out)/'gate-report.json').read_text()) if (Path(out)/'gate-report.json').exists() else None; return p.returncode,rep
st=lambda rep:{r['stage']:r['state'] for r in rep['stages']}
c1,r1=go(R/'projects/storm-street.json',T/'storm'); c2,r2=go(R/'projects/ch34-sample.json',T/'ch34')
report('RUN-01','two unrelated projects through the same command: each ends in a grey film and a gate report',r1 and r2 and st(r1)=={'code':'REGISTERED','world':'RAN','grey':'RAN'} and st(r2)=={'code':'REGISTERED','bake':'RAN','grey':'RAN'} and (T/'storm/grey/5-blocking.mp4').exists() and (T/'ch34/grey/grey.mp4').exists() and (T/'storm/gate-report.md').exists(),f"storm-street: {st(r1) if r1 else 'no report'}; ch34-sample: {st(r2) if r2 else 'no report'}")
report('RUN-02','neither run is releasable and the report says why (exit code 3, not 0)',(c1,c2)==(3,3) and r1['release']['blocked'] and r2['release']['blocked'] and not r1['release']['source_authorised'],f"exit codes {c1}, {c2}; ch34-sample blocked by {sorted({p['code'] for p in r2['release']['problems']})}; storm-street by {sorted({p['code'] for p in r1['release']['problems']})}")
# movement that FAILS its gate: the sample's own baked data with a 3 m jump planted in one frame (the sample itself no longer fails; it is left for a person's review)
JUMP="import json,sys\nB=json.load(open(sys.argv[1]))\nfor f in B['frames'][400:]:\n for j in f['J'].values():\n  for v in j.values():\n   if isinstance(v,list) and len(v)==3: v[0]+=3\njson.dump(B,open(sys.argv[2],'w'))"
pf=json.loads((R/'projects/ch34-sample.json').read_text()); bk=next(s_ for s_ in pf['stages'] if s_['id']=='bake'); bk.pop('cwd',None); bk['run']=['{py}','-c',JUMP,str((T/'ch34/bake.json').resolve()),'{stage}/bake.json']
pf['stages'].append(dict(id='draw',needs=['bake'],run=['{py}','-c',"open(r'%s','w').write('drawn')"%(T/'drawn-f.txt')],makes=[dict(id='art',kind='data',path='drawn.txt')])); (T/'p-jump.json').write_text(json.dumps(pf)); cF,rF=go(T/'p-jump.json',T/'ch34f')
bF=next(r for r in rF['stages'] if r['stage']=='bake')['gates']['bake']['blocking']; gF=next(r for r in rF['stages'] if r['stage']=='grey'); dF=next(r for r in rF['stages'] if r['stage']=='draw'); b2=next(r for r in r2['stages'] if r['stage']=='bake')['gates']['bake']['blocking']
report('RUN-03','the grey preview of movement that fails its gate is made, but only as a DRAFT that can never be released; so is the preview of movement still waiting for a person',bF=='FAIL' and gF['state']=='RAN' and gF['draft'] and rF['files']['grey']['draft'] and any(p['code']=='DRAFT' for p in rF['release']['problems']) and b2!='PASS' and r2['files']['grey']['draft'] and any(p['code']=='DRAFT' for p in r2['release']['problems']),f"planted jump: bake blocking gate {bF}, grey {gF['state']}, registered as draft: {rF['files']['grey']['draft']}; the sample: bake blocking gate {b2}, grey registered as draft: {r2['files']['grey']['draft']}")
c3,r3=go(R/'projects/ch34-sample.json',T/'ch34b'); c4,r4=go(R/'projects/storm-street.json',T/'stormb'); V=lambda rep:{(i,g_):v for r in rep['stages'] for i,G_ in r['gates'].items() for g_,v in G_.items()}; FI=lambda o:sorted(e.get('finding','') for v in json.loads((o/'manifest.json').read_text())['verdicts'] for e in v['evidence'])
report('RUN-04','made twice from nothing, the output is the same: same movement data, same world, same verdicts, same findings',r2['files']['bake']['sha256']==r3['files']['bake']['sha256'] and r1['files']['world']['sha256']==r4['files']['world']['sha256'] and V(r2)==V(r3) and FI(T/'ch34')==FI(T/'ch34b'),f"movement data identical: {r2['files']['bake']['sha256']==r3['files']['bake']['sha256']}; world identical: {r1['files']['world']['sha256']==r4['files']['world']['sha256']}; verdicts identical: {V(r2)==V(r3)}; {len(FI(T/'ch34'))} findings identical: {FI(T/'ch34')==FI(T/'ch34b')}")
t0=time.time(); c5,r5=go(R/'projects/ch34-sample.json',T/'ch34'); dt=time.time()-t0
report('RUN-05','run again with nothing changed, no stage does any work and no version moves',st(r5)=={'code':'REGISTERED','bake':'CURRENT','grey':'CURRENT'} and {i:f['version'] for i,f in r5['files'].items()}=={i:f['version'] for i,f in r2['files'].items()} and all(r['attempts']==0 for r in r5['stages']),f"{st(r5)} in {dt:.1f} s; versions unchanged: {[f['version'] for f in r5['files'].values()]}")
# a non-diagnostic stage that needs the failing movement data
pj=json.loads((R/'projects/ch34-sample.json').read_text()); pj['stages'].append(dict(id='draw',needs=['bake'],run=['{py}','-c',"open(r'%s','w').write('drawn')"%(T/'ch34/drawn.txt')],makes=[dict(id='art',kind='data',path='drawn.txt')])); (T/'p-draw.json').write_text(json.dumps(pj)); c6,r6=go(T/'p-draw.json',T/'ch34'); dr=next(r for r in r6['stages'] if r['stage']=='draw')
report('RUN-06','a stage that is not a diagnostic and needs movement data that failed its gate does not run; nor does one that needs movement data no person has reviewed yet',cF==1 and dF['state']=='BLOCKED' and not (T/'drawn-f.txt').exists() and any('FAIL bake [blocking]' in w for w in dF['why']) and c6==1 and dr['state']=='BLOCKED' and not (T/'ch34/drawn.txt').exists() and any('bake [blocking]' in w for w in dr['why']),f"planted jump: exit {cF}; draw: {dF['state']}, nothing written: {not (T/'drawn-f.txt').exists()}; because: {dF['why'][:1]}. The sample: exit {c6}; draw: {dr['state']}, nothing written: {not (T/'ch34/drawn.txt').exists()}; because: {dr['why'][:2]}")
# a world with a planted fault
bad_world="import json,subprocess,sys; subprocess.run([sys.executable,r'%s',sys.argv[1]],check=True); d=json.load(open(sys.argv[1])); next(e for e in d['entities'] if e['id']=='runner').update(size=[.5,3,.4]); json.dump(d,open(sys.argv[1],'w'),indent=1)"%(R/'world/world_storm_street.py')
pj=json.loads((R/'projects/storm-street.json').read_text()); pj['stages'][1]['run']=['{py}','-c',bad_world,'{stage}/world.json']; (T/'p-giant.json').write_text(json.dumps(pj)); c7,r7=go(T/'p-giant.json',T/'giant'); gr=next(r for r in r7['stages'] if r['stage']=='grey')
report('RUN-07','a world that fails its gate (a three-metre person in a normal street): nothing is published from it, not even the diagnostic preview, which refuses such a world itself',c7==1 and next(r for r in r7['stages'] if r['stage']=='world')['gates']['world']['world']=='FAIL' and gr['state'] in('BLOCKED','FAILED') and not (T/'giant/grey').exists() and 'grey' not in r7['files'],f"exit {c7}; world gate: {next(r for r in r7['stages'] if r['stage']=='world')['gates']['world']['world']}; grey: {gr['state']}; grey folder made: {(T/'giant/grey').exists()}")
# small made-up projects for interruption, change and retry
def fsha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def named(d,name='in.txt',stage=0):
    """the plan names its asset by hash (LIN-05): called when the fixture is made, and again whenever the test replaces the source file with the next one the plan wants"""
    pj=json.loads((d/'p.json').read_text()); pj['stages'][stage]['assets']={str(d/name):dict(sha256=fsha(d/name),**{'is':'the made-up source of this fixture'})}; (d/'p.json').write_text(json.dumps(pj)); return d
def tiny(name,b_cmd,extra=None):
    d=T/name; d.mkdir(); (d/'in.txt').write_text('one'); cp="import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])"
    S_=[dict(id='src',files=[str(d/'in.txt')],kind='data'),dict(id='a',needs=['src'],run=['{py}','-c',cp,str(d/'in.txt'),'{stage}/a.txt'],makes=[dict(id='a',kind='data',path='a.txt')]),dict(id='b',needs=['a'],run=b_cmd,makes=[dict(id='b',kind='data',path='b.txt')],**(extra or {})),dict(id='c',needs=['b'],run=['{py}','-c',cp,'{out}/b.txt','{stage}/c.txt'],makes=[dict(id='c',kind='data',path='c.txt')])]
    (d/'p.json').write_text(json.dumps(dict(name=name,source=dict(origin='test fixture',authorised=True),stages=S_))); return named(d)
# started, hold and count are the test's own signals, not inputs of the product: the command gets their folder
slow="import sys,os,time,shutil\nopen(sys.argv[3]+'/started','w').write('started')\nwhile os.path.exists(sys.argv[3]+'/hold'): time.sleep(.05)\nshutil.copy(sys.argv[1],sys.argv[2])"
d=tiny('halt',None); pj=json.loads((d/'p.json').read_text()); pj['stages'][2]['run']=['{py}','-c',slow,'{out}/a.txt','{stage}/b.txt',str(d)]; (d/'p.json').write_text(json.dumps(pj)); (d/'hold').write_text('x')
p=subprocess.Popen(RUN+[str(d/'p.json'),'--out',str(d/'out')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True); t0=time.time()
while not (d/'started').exists() and time.time()-t0<20: time.sleep(.05)
os.killpg(p.pid,signal.SIGKILL); p.wait(); mid=set(Manifest(d/'out/manifest.json').d['artifacts']); (d/'hold').unlink(); (d/'started').unlink(); c8,r8=go(d/'p.json',d/'out')
report('RUN-08','the runner is killed in the middle of a stage; started again it keeps what was finished and redoes only what was not',mid=={'src:in.txt','a'} and c8==3 and st(r8)=={'src':'REGISTERED','a':'CURRENT','b':'RAN','c':'RAN'} and (d/'out/c.txt').read_text()=='one' and not (d/'out/b.txt.tmp').exists() and not (d/'out/.staging').exists(),f"on record when killed: {sorted(x for x in mid if not x.startswith('src:'))}; after restart: {st(r8)}; exit {c8}")
report('RUN-09','a project file that claims release permission is not believed',not Manifest(d/'out/manifest.json').d['source']['authorised'] and c8==3 and r8['release']['blocked'] and {(p['code'],p['artifact']) for p in r8['release']['problems']}=={('NOT AUTHORISED','source')},f"the fixture's project file says authorised: true; the manifest records {Manifest(d/'out/manifest.json').d['source']['authorised']}; exit {c8}, release blocked: {r8['release']['blocked']}, with no other problem on file")
(d/'in.txt').write_text('two'); named(d); c9,r9=go(d/'p.json',d/'out'); report('RUN-10','a source file changes: everything made from it is made again and gets a new version',st(r9)=={'src':'REGISTERED','a':'RAN','b':'RAN','c':'RAN'} and (d/'out/c.txt').read_text()=='two' and r9['files']['c']['version']==2,f"{st(r9)}; c is version {r9['files']['c']['version']} and reads {(d/'out/c.txt').read_text()!r}")
flaky="import sys,os,shutil\nc=sys.argv[3]+'/count'\nn=int(open(c).read()) if os.path.exists(c) else 0\nopen(c,'w').write(str(n+1))\nsys.exit(1) if n<int(sys.argv[4]) else shutil.copy(sys.argv[1],sys.argv[2])"
d=tiny('flaky',None); pj=json.loads((d/'p.json').read_text()); pj['stages'][2].update(run=['{py}','-c',flaky,'{out}/a.txt','{stage}/b.txt',str(d),'1'],retries=1); (d/'p.json').write_text(json.dumps(pj)); c10,r10=go(d/'p.json',d/'out'); b_=next(r for r in r10['stages'] if r['stage']=='b')
report('RUN-11','a command that fails once and then works is retried and the run completes',c10==3 and b_['state']=='RAN' and b_['attempts']==2 and st(r10)['c']=='RAN',f"b: {b_['state']} after {b_['attempts']} tries; c: {st(r10)['c']}")
d=tiny('broken',None); pj=json.loads((d/'p.json').read_text()); pj['stages'][2].update(run=['{py}','-c',flaky,'{out}/a.txt','{stage}/b.txt',str(d),'99'],retries=2); (d/'p.json').write_text(json.dumps(pj)); c11,r11=go(d/'p.json',d/'out'); b_=next(r for r in r11['stages'] if r['stage']=='b')
report('RUN-12','a command that keeps failing stops after its allowed tries, and what needs it is blocked',c11==1 and b_['state']=='FAILED' and b_['attempts']==3 and st(r11)['c']=='BLOCKED' and not (d/'out/c.txt').exists() and 'b' not in Manifest(d/'out/manifest.json').d['artifacts'],f"exit {c11}; b: {b_['state']} after {b_['attempts']} tries; c: {st(r11)['c']}; nothing registered for b: {'b' not in Manifest(d/'out/manifest.json').d['artifacts']}")
d=tiny('moved',None); pj=json.loads((d/'p.json').read_text()); pj['stages'][2]['run']=['{py}','-c',"import sys,shutil; open(sys.argv[1],'a').write(' and more'); shutil.copy(sys.argv[1],sys.argv[2])",'{out}/a.txt','{stage}/b.txt']; (d/'p.json').write_text(json.dumps(pj)); c12,r12=go(d/'p.json',d/'out'); b_=next(r for r in r12['stages'] if r['stage']=='b')
report('RUN-14','an input changes while the stage that reads it is running: nothing that stage made is registered',c12==1 and b_['state']=='FAILED' and 'b' not in Manifest(d/'out/manifest.json').d['artifacts'] and st(r12)['c']=='BLOCKED',f"b: {b_['state']} ({b_['why'][0][:60]}); registered: {'b' in Manifest(d/'out/manifest.json').d['artifacts']}; c: {st(r12)['c']}")
import blocking as BKG; mm=Manifest(T/'ch34/manifest.json'); mm.record('bake','blocking','PASS',[dict(rule='BLK',verdict='PASS',observed='written into the manifest by hand')],rule_version=BKG.RULES,tool='blocking@000000000000'); forged=mm.verdict('bake','blocking',BKG.RULES)['verdict']
c13,r13=go(R/'projects/ch34-sample.json',T/'ch34'); g13=next(r for r in r13['stages'] if r['stage']=='bake')['gates']['bake']['blocking']; now_=Manifest(T/'ch34/manifest.json').verdict('bake','blocking',BKG.RULES)['verdict']
report('RUN-15','a PASS written into the manifest by hand under a tool name does not stand: the gate is run again and its own result replaces it',forged=='PASS' and now_ in('FAIL','NEEDS REVIEW') and g13.startswith(now_+' (the record said PASS') and st(r13)['bake']=='CURRENT',f"on record after the forgery: {forged}; after the next run: {now_}; the report says: {g13[:90]}")
# ---- step 3b: the stage as a transaction
def proj(d,f): pj=json.loads((d/'p.json').read_text()); f(pj); (d/'p.json').write_text(json.dumps(pj)); return d
maybe="import sys,os,shutil\nif os.path.exists(sys.argv[3]): shutil.copy(sys.argv[1],sys.argv[2])"
d=proj(tiny('quiet',None),lambda pj:pj['stages'][2].update(run=['{py}','-c',maybe,'{out}/a.txt','{stage}/b.txt',str(T/'quiet/write')],retries=0)); (d/'write').write_text('x'); c_,r_=go(d/'p.json',d/'out'); v1=r_['files']['b']; (d/'write').unlink(); (d/'in.txt').write_text('two'); named(d); c2_,r2_=go(d/'p.json',d/'out'); b_=next(r for r in r2_['stages'] if r['stage']=='b'); A_=Manifest(d/'out/manifest.json').d['artifacts']
report('RUN-16','the command exits 0 without writing its output while a file from an earlier run is still there: the old file is not taken for new',st(r_)['b']=='RAN' and b_['state']=='FAILED' and 'did not write' in b_['why'][0] and (d/'out/b.txt').read_text()=='one' and A_['b']['version']==1 and A_['b']['sha256']==v1['sha256'] and st(r2_)['c']=='BLOCKED' and c2_==1,f"b: {b_['state']} ({b_['why'][0][:70]}); the earlier file is untouched: {(d/'out/b.txt').read_text()=='one'}, still version {A_['b']['version']}; c: {st(r2_)['c']}")
one="import sys; open(sys.argv[1],'w').write('first of two')"
d=proj(tiny('half',None),lambda pj:pj['stages'][2].update(run=['{py}','-c',one,'{stage}/b1.txt'],makes=[dict(id='b1',kind='data',path='b1.txt'),dict(id='b2',kind='data',path='b2.txt')],retries=0) or pj['stages'].pop()); c_,r_=go(d/'p.json',d/'out'); b_=next(r for r in r_['stages'] if r['stage']=='b'); A_=Manifest(d/'out/manifest.json').d['artifacts']
report('RUN-17','a stage that should make two files and makes one: neither is published or registered',b_['state']=='FAILED' and not (d/'out/b1.txt').exists() and 'b1' not in A_ and 'b2' not in A_,f"b: {b_['state']} ({b_['why'][0][:70]}); b1 published: {(d/'out/b1.txt').exists()}; on record: {sorted(k for k in A_ if k.startswith('b'))}")
d=proj(tiny('pair',None),lambda pj:pj['stages'][2].update(run=['{py}','-c',"import sys,shutil,time; time.sleep(.4); shutil.copy(sys.argv[1],sys.argv[2])",'{out}/a.txt','{stage}/b.txt'])); pr=[subprocess.Popen(RUN+[str(d/'p.json'),'--out',str(d/'out')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) for _ in range(2)]; rc=[q.wait() for q in pr]; A_=Manifest(d/'out/manifest.json').d['artifacts']
report('RUN-18','two runners on the same project at the same moment: one copy of each file on record, nothing half-written, nothing left in staging',rc==[3,3] and {k:A_[k]['version'] for k in 'abc'}=={'a':1,'b':1,'c':1} and (d/'out/c.txt').read_text()=='one' and not (d/'out/.staging').exists(),f"exit codes {rc}; versions {({k:A_[k]['version'] for k in 'abc'})}; staging left: {(d/'out/.staging').exists()}")
aba="import sys,os; sys.path.insert(0,sys.argv[1]); from manifest import Manifest; from pathlib import Path; o=Path(sys.argv[2]); m=Manifest(o/'manifest.json'); a=m.d['artifacts']['a']; ps=[p['id'] for p in a['parents']]; t=m.file('a').read_text()\nfor n,x in(('x1','other'),('x2',t)):\n    g=o/'.store/a'/n; g.mkdir(); (g/'a.txt').write_text(x); m.register('a','data',os.path.relpath(g/'a.txt',o),parents=ps,note=a['note'])\nPath(sys.argv[3]).write_text(t)"
d=proj(tiny('aba',None),lambda pj:pj['stages'][2].update(run=['{py}','-c',aba,str(R/'studio'),'{out}','{stage}/b.txt'],retries=0)); c_,r_=go(d/'p.json',d/'out'); b_=next(r for r in r_['stages'] if r['stage']=='b'); A_=Manifest(d/'out/manifest.json').d['artifacts']
report('RUN-19','an input is changed and changed back while the stage runs (same bytes, new version): the stage read a stale snapshot and publishes nothing',b_['state']=='FAILED' and A_['a']['version']==3 and (d/'out/a.txt').read_text()=='one' and 'b' not in A_ and not (d/'out/b.txt').exists(),f"input a is version {A_['a']['version']} with its first bytes; b: {b_['state']} ({b_['why'][0][:60]}); b published: {(d/'out/b.txt').exists()}")
d=proj(tiny('lineage',None),lambda pj:pj['stages'][2].update(run=['{py}','-c',"import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])",'{out}/a.txt','{stage}/b.txt'])); (d/'tool.py').write_text("import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])\n"); proj(d,lambda pj:pj['stages'][3].update(run=['{py}',str(d/'tool.py'),'{out}/b.txt','{stage}/c.txt'])); c_,r_=go(d/'p.json',d/'out'); c2_,r2_=go(d/'p.json',d/'out'); (d/'tool.py').write_text("import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])  # the tool was edited\n"); c3_,r3_=go(d/'p.json',d/'out')
report('RUN-20','the script a stage runs is one of its inputs: edit the script and what it made is made again, never reused',st(r_)['c']=='RAN' and st(r2_)['c']=='CURRENT' and st(r3_)['c']=='RAN' and r3_['files']['c']['version']==2 and st(r3_)['b']=='CURRENT',f"first run: {st(r_)['c']}; unchanged: {st(r2_)['c']}; after the script was edited: {st(r3_)['c']}, version {r3_['files']['c']['version']}; the stage before it: {st(r3_)['b']}")
d=tiny('deps',None); (d/'helper_x.py').write_text("WORD='one'\n"); (d/'tool.py').write_text("import sys,shutil; import helper_x; shutil.copy(sys.argv[1],sys.argv[2])\n"); proj(d,lambda pj:(pj['stages'][2].update(run=['{py}','-c',"import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])",'{out}/a.txt','{stage}/b.txt']),pj['stages'][3].update(run=['{py}',str(d/'tool.py'),'{out}/b.txt','{stage}/c.txt']))); c_,r_=go(d/'p.json',d/'out'); (d/'helper_x.py').write_text("WORD='two'\n"); c2_,r2_=go(d/'p.json',d/'out'); A_=Manifest(d/'out/manifest.json').d['artifacts']
report('RUN-23','a script imported by the script a stage runs is an input too: edit the imported one and what was made is made again',st(r_)['c']=='RAN' and st(r2_)['c']=='RAN' and r2_['files']['c']['version']==2 and st(r2_)['b']=='CURRENT' and 'src:helper_x.py' in A_ and any(p_['id']=='src:helper_x.py' for p_ in A_['c']['parents']),f"imported script on record as an input of c: {any(p_['id']=='src:helper_x.py' for p_ in A_['c']['parents'])}; after editing it: c {st(r2_)['c']}, version {r2_['files']['c']['version']}; b {st(r2_)['b']}")
import re
import run as RUNNER
def relproj(name,world_cmd):
    d=T/name; d.mkdir(); pj=dict(name=name,source=dict(origin='test fixture'),stages=[dict(id='code',files=['world/world_storm_street.py','world/engine.py','world/qa.py','world/storm-street.json'],assets={'world/storm-street.json':dict(sha256=fsha(R/'world/storm-street.json'),**{'is':'the storm street as data'})}),dict(id='world',needs=['code'],cwd='world',run=world_cmd,makes=[dict(id='world',kind='world',path='world.json')])]); (d/'p.json').write_text(json.dumps(pj)); return d
d=relproj('rel-ok',['{py}','world_storm_street.py','{stage}/world.json'])
r_,c_=RUNNER.run(d/'p.json',d/'out',quiet=True,release=('world',d/'released/world.json'))
assert not (d/'out/manifest.json').exists() # reject non-film before stages run
RUNNER.run(d/'p.json',d/'out',quiet=True); m=Manifest(d/'out/manifest.json',project='rel-ok')
m.source('test fixture',True,by=OW)
r2_,c2_=RUNNER.run(d/'p.json',d/'out',quiet=True,release=('world',d/'released/world.json'))
report('REL-01','runner denies non-final world metadata both before and after genuine fixture source permission',c_==c2_==3 and r_['released'] is None and r2_['released'] is None and not r_['stages'] and not r2_['stages'] and not (d/'released/world.json').exists(),f"first exit {c_}, after signed source {c2_}; copied: {(d/'released/world.json').exists()}")
d=relproj('rel-forged',['{py}','-c',bad_world,'{stage}/world.json']); RUNNER.run(d/'p.json',d/'out',quiet=True); m=Manifest(d/'out/manifest.json',project='rel-forged'); m.source('test fixture',True,by=OW); tid=m.verdict('world','world')['tool']; m.record('world','world','PASS',EV,rule_version=gateset.CK.POLICY['gates']['world']['world'],tool=tid); onrec=Manifest(d/'out/manifest.json',project='rel-forged').verdict('world','world')['verdict']
# Actual ordinary runner rechecks the forged PASS, then non-film release
# refuses before work, independently of the observed world failure.
RUNNER.run(d/'p.json',d/'out',quiet=True); after=Manifest(d/'out/manifest.json',project='rel-forged').verdict('world','world')['verdict']
r2_,c2_=RUNNER.run(d/'p.json',d/'out',quiet=True,release=('world',d/'released/world.json'))
report('REL-02','ordinary runner rechecks forged machine evidence; world release is independently forbidden',onrec=='PASS' and after=='FAIL' and c2_==3 and not r2_['stages'] and r2_['released'] is None and not (d/'released/world.json').exists(),f"record before: {onrec}; fresh ordinary check: {after}; release exit {c2_}")
d,m=sfix(); m.source('fixture',True,by=OW); (d/'pl.png').write_text('plate'); m.register('pl','plate','pl.png'); m.record('pl','plate','PASS',EV,rule_version='not-built',tool='plate@anything'); b_={(q['code'],q.get('gate')) for q in m.problems(['pl'],gateset.CK.POLICY)}; r_=refuses(lambda:MF.promote(m,'pl',gateset.CK.POLICY,d/'released/pl.png',AGREE(m)))
report('REL-03','a gate that is not built yet cannot be satisfied by writing a PASS for it',any(c=='NOT BUILT' for c,_ in b_) and r_ and not (d/'released/pl.png').exists(),f"problems: {sorted(b_)}; release refused: {r_}")
K12=CG.Baked(dict(BAKE,fps=12),SHOTS); report('CAM-N9','the camera gate measures at the frame rate of the data it is given, not a built-in one',K12.fps==12 and CG.Baked(BAKE,SHOTS).fps==BAKE['fps'] and 'FPS=sc.fps' in (R/'grey3d/camera_gate.py').read_text(),f"data marked 12 fps is measured at {K12.fps}; the sample at {CG.Baked(BAKE,SHOTS).fps}")
GEN=[*sorted((R/'gates').glob('*.py')),*[R/'studio'/f for f in('run.py','gateset.py','policy.py','manifest.py','signer.py')],*[R/'grey3d'/f for f in('bake.py','camera_gate.py','joint_check.py','figure.py','cam.py')],R/'world/engine.py',R/'world/qa.py']; hits=[f"{f.relative_to(R)}: {w}" for f in GEN for w in re.findall(r'shots34|scene34|chapter ?34|ch34|ponytail|topknot|younghoon|courtyard',f.read_text())]
noplan=[subprocess.run([sys.executable,str(R/g)],capture_output=True,text=True) for g in('gates/blocking.py','gates/continuity.py','gates/interaction_check.py','gates/timeline.py','gates/movement.py','grey3d/bake.py','grey3d/camera_gate.py')]
report('GEN-01','no general tool names the sample chapter or carries a plan of its own: each must be told which plan and which data',not hits and all(q.returncode!=0 and 'usage' in (q.stdout+q.stderr) for q in noplan),f"{len(GEN)} general tools searched, chapter names found: {hits or 'none'}; run with no plan, each refuses with its usage line: {all(q.returncode!=0 and 'usage' in (q.stdout+q.stderr) for q in noplan)}")
w1=next(r for r in r1['stages'] if r['stage']=='world')['gates']['world']['world']; g1=next(r for r in r1['stages'] if r['stage']=='grey')
report('RUN-21','a diagnostic stage makes a DRAFT even when its inputs pass: a preview is never the film',w1=='PASS' and g1['draft'] and r1['files']['grey']['draft'] and any(p['code']=='DRAFT' and p['artifact']=='grey' for p in r1['release']['problems']),f"storm street world gate: {w1}; grey preview registered as draft: {r1['files']['grey']['draft']}")
import uuid
def invalid(f,out=None):
    d=proj(tiny('bad-'+uuid.uuid4().hex[:8],None),lambda pj:pj['stages'][2].update(run=['{py}','-c','pass','{stage}/b.txt'])); proj(d,f); p=subprocess.run(RUN+[str(d/'p.json'),'--out',str(out or d/'out')],capture_output=True,text=True); return p.returncode==2 and not (d/'out/manifest.json').exists() and 'INVALID' in p.stdout
V_={'the same stage id twice':lambda pj:pj['stages'][2].update(id='a'),'a need that is not declared earlier (or loops back)':lambda pj:pj['stages'][1].update(needs=['c']),'an absolute output path':lambda pj:pj['stages'][1]['makes'][0].update(path=str(T/'elsewhere.txt')),'an output path that climbs out':lambda pj:pj['stages'][1]['makes'][0].update(path='../a.txt'),'a kind the policy does not know':lambda pj:pj['stages'][1]['makes'][0].update(kind='approved-film'),'a command that is not this Python':lambda pj:pj['stages'][1].update(run=['/bin/sh','-c','true']),'a source file outside the tools and the project':lambda pj:pj['stages'][0].update(files=['/etc/hosts'])}
res={k:invalid(f) for k,f in V_.items()}; d=proj(tiny('badout',None),lambda pj:pj['stages'][2].update(run=['{py}','-c','pass','{stage}/b.txt'])); p=subprocess.run(RUN+[str(d/'p.json'),'--out',str(R/'gates/out-here')],capture_output=True,text=True); res['an output folder inside the tools\' code']=p.returncode==2 and not (R/'gates/out-here').exists()
report('RUN-22','a project file that is not valid is refused before anything runs or is written',all(res.values()),'; '.join(f"{k}: {'refused' if v else 'ACCEPTED'}" for k,v in res.items()))
d,m=sfix(); (d/'w.json').write_text('{}'); m.register('w','world','w.json'); keep_=gateset.ROUTES['world']['world']; gateset.ROUTES['world']['world']=(lambda c:sys.exit('the checker gave up'),keep_[1])
try: o_=gateset.run_gates(m,'w',gateset.CK.POLICY,gateset.Ctx(R,{},d/'w.json'))
finally: gateset.ROUTES['world']['world']=keep_
v_=Manifest(d/'manifest.json').verdict('w','world')
report('GATE-01','a checker that stops the process instead of returning a verdict is a FAIL on record, not a silent exit',o_.get('world')=='FAIL' and v_ and v_['verdict']=='FAIL' and 'SystemExit' in v_['evidence'][0]['observed'],f"gate result: {o_.get('world')}; on record: {v_['verdict'] if v_ else None}: {v_['evidence'][0]['observed'][:70] if v_ else ''}")
full=MV.check(BAKE,SHOTS); onrec=Manifest(T/'ch34b/manifest.json').verdict('bake','movement',MV.RULES)['evidence']
report('GATE-02','all of a gate\'s evidence is kept on record, the passing lines too',len(onrec)==len(full) and any(e['verdict']=='PASS' for e in onrec) and len(onrec)>3,f"the movement gate returned {len(full)} lines; {len(onrec)} are on record, {sum(e['verdict']=='PASS' for e in onrec)} of them passes")
# ---- the rig contract (MOV-09): one fixture character, the sample's hero through one clean shot, measured against a made-up fixture contract
# ================= M1 correction (Dot, 26 Dec): publishing as one switch, clashing output paths, and the release boundary
def twin(name):
    d=T/name; d.mkdir(); (d/'in.txt').write_text('one'); two="import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2]); shutil.copy(sys.argv[1],sys.argv[3])"; cp="import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])"
    S_=[dict(id='src',files=[str(d/'in.txt')],kind='data'),dict(id='ab',needs=['src'],retries=0,run=['{py}','-c',two,str(d/'in.txt'),'{stage}/a.txt','{stage}/b.txt'],makes=[dict(id='a',kind='data',path='a.txt'),dict(id='b',kind='data',path='b.txt')]),dict(id='c',needs=['ab'],run=['{py}','-c',cp,'{out}/b.txt','{stage}/c.txt'],makes=[dict(id='c',kind='data',path='c.txt')])]
    (d/'p.json').write_text(json.dumps(dict(name=name,source=dict(origin='test fixture'),stages=S_))); return d
def state(d):
    A=Manifest(d/'out/manifest.json').d['artifacts']; rd=lambda p:p.read_text() if p.exists() else None; ab=[k for k in('a','b') if k in A]
    return dict(ver={k:A[k]['version'] for k in ab},rec={k:rd(d/'out'/A[k]['path']) for k in ab},view={k:rd(d/'out'/(k+'.txt')) for k in('a','b','c')},gens=len(list((d/'out/.store/ab').glob('*'))),same=len({Path(A[k]['path']).parts[2] for k in ab})==1,staging=(d/'out/.staging').exists(),tmp=[f.name for f in (d/'out').glob('*.tmp')])
FAULT=r'''
import sys,os; sys.path.insert(0,sys.argv[1]); import run as RUNNER
mode,pj,out=sys.argv[2:5]; r_rename,r_replace,r_symlink=os.rename,os.replace,os.symlink; S=dict(pub=False,done=False)
def rename(a,b,*k,**kw):
    if os.sep+'.store'+os.sep in str(b):
        if mode=='fail-publish' and not S['done']: S['done']=True; raise OSError(5,'injected: the disk refused the publish')
        if mode=='die-after-publish': r_rename(a,b,*k,**kw); os._exit(9)
        S['pub']=True
    return r_rename(a,b,*k,**kw)
def replace(a,b,*k,**kw):
    if S['pub'] and str(b).endswith('manifest.json') and mode=='fail-record' and not S['done']: S['done']=True; raise OSError(5,'injected: the record could not be written')
    return r_replace(a,b,*k,**kw)
def symlink(a,b,*k,**kw):
    if S['pub'] and mode=='die-after-record': os._exit(9)
    return r_symlink(a,b,*k,**kw)
os.rename,os.replace,os.symlink=rename,replace,symlink
rep,code=RUNNER.run(pj,out,quiet=True); sys.exit(code)
'''
def fault(mode):
    d=twin('txp-'+mode); go(d/'p.json',d/'out'); s0=state(d); (d/'in.txt').write_text('two'); p=subprocess.run([sys.executable,'-c',FAULT,str(R/'studio'),mode,str(d/'p.json'),str(d/'out')],capture_output=True,text=True)
    s1=state(d); rep=json.loads((d/'out/gate-report.json').read_text()); c2,r2=go(d/'p.json',d/'out'); return p.returncode,rep,s0,s1,c2,r2,state(d)
OLD=dict(ver={'a':1,'b':1},rec={'a':'one','b':'one'}); NEW=dict(ver={'a':2,'b':2},rec={'a':'two','b':'two'}); has=lambda s,w:all(s[k]==v for k,v in w.items()); healed=lambda c2,r2,s2:c2==3 and st(r2)['c']=='RAN' and has(s2,NEW) and s2['view']=={'a':'two','b':'two','c':'two'} and s2['gens']==1 and s2['same'] and not s2['staging'] and not s2['tmp']
d=twin('txp-control'); c_,r_=go(d/'p.json',d/'out'); s0=state(d); (d/'in.txt').write_text('two'); c2_,r2_=go(d/'p.json',d/'out'); s2=state(d); pa=d/'out'/Manifest(d/'out/manifest.json').d['artifacts']['a']['path']
report('TXP-01','control: a stage that makes two files publishes both as one version; a change makes both again as the next version, and the old version is cleared away',has(s0,OLD) and s0['view']['c']=='one' and s0['same'] and healed(c2_,r2_,s2) and (d/'out/a.txt').is_symlink() and not os.access(pa,os.W_OK) and not os.access(pa.parent,os.W_OK),f"first run: versions {s0['ver']}, read {s0['rec']}; after the change: versions {s2['ver']}, read {s2['view']}; versions kept on disk: {s2['gens']}; the published file and its folder are read-only: {not os.access(pa,os.W_OK) and not os.access(pa.parent,os.W_OK)}")
rc,rep,s0,s1,c2,r2,s2=fault('fail-publish'); ab=next(r for r in rep['stages'] if r['stage']=='ab')
report('TXP-02','the publish itself fails (an error when the new version is moved into place): both earlier files are untouched, still version 1, the failure is a row in the report, and the next run publishes cleanly',rc==1 and has(s1,OLD) and s1['view']=={'a':'one','b':'one','c':'one'} and s1['gens']==1 and s1['same'] and ab['state']=='FAILED' and 'could not publish' in ab['why'][0] and st(rep)['c']=='BLOCKED' and healed(c2,r2,s2),f"exit {rc}; on record {s1['ver']}, read {s1['view']}; ab: {ab['state']} ({ab['why'][0][:80]}); c: {st(rep)['c']}; next run: {s2['ver']}, read {s2['view']}")
rc,rep,s0,s1,c2,r2,s2=fault('fail-record'); ab=next(r for r in rep['stages'] if r['stage']=='ab')
report('TXP-03','the new version is in place but the record cannot be written (Dot\'s case: the failure falls after the first step of the publish): the record still names the earlier version of BOTH files, both are intact, the unrecorded version is removed, and the next run publishes cleanly',rc==1 and has(s1,OLD) and s1['view']=={'a':'one','b':'one','c':'one'} and s1['gens']==1 and s1['same'] and not s1['tmp'] and ab['state']=='FAILED' and st(rep)['c']=='BLOCKED' and healed(c2,r2,s2),f"exit {rc}; on record {s1['ver']}, read {s1['view']}; versions on disk: {s1['gens']}; half-written record files left: {len(s1['tmp'])}; ab: {ab['state']}; next run: {s2['ver']}, read {s2['view']}")
rc,rep,s0,s1,c2,r2,s2=fault('die-after-publish')
report('TXP-04','the runner is killed after the new version is in place and before it is recorded: the record is whole and names the earlier version of both files, both intact; the next run clears the orphan and publishes cleanly',rc==9 and has(s1,OLD) and s1['view']=={'a':'one','b':'one','c':'one'} and s1['gens']==2 and s1['same'] and healed(c2,r2,s2),f"killed (exit {rc}); on record {s1['ver']}, read {s1['view']}; versions on disk {s1['gens']} (one of them unrecorded); next run: {s2['ver']}, read {s2['view']}, versions on disk {s2['gens']}")
rc,rep,s0,s1,c2,r2,s2=fault('die-after-record')
report('TXP-05','the runner is killed after the record is switched and before the links in the output folder are moved: the record names the new version of BOTH files (never one old, one new); the next run points the output folder at it and makes what depends on it again',rc==9 and has(s1,NEW) and s1['same'] and st(r2)['ab']=='CURRENT' and healed(c2,r2,s2),f"killed (exit {rc}); on record {s1['ver']}, the record's files read {s1['rec']}, the output folder still showed {s1['view']}; next run: ab {st(r2)['ab']}, c {st(r2)['c']}, output folder reads {s2['view']}")
B2=lambda *paths:(lambda pj:pj['stages'][2].update(makes=[dict(id='b%d'%k,kind='data',path=p) for k,p in enumerate(paths)]))
CL={'two outputs, one file (Dot\'s case)':B2('out.txt','out.txt'),'the same file written two ways':B2('sub/b.txt','sub//b.txt'),'the same file through a dot':B2('sub/b.txt','sub/./b.txt'),'names that differ only in capitals':B2('b.txt','B.txt'),'names that differ only in how an accent is stored':B2('caf\u00e9.txt','cafe\u0301.txt'),'an output inside another output':B2('b.txt','b.txt/inner.txt'),'another stage\'s file':B2('a.txt'),'the manifest\'s own name':B2('manifest.json'),'the runner\'s log folder':B2('logs/b.txt')}
res={k:invalid(f) for k,f in CL.items()}; d=proj(tiny('twofiles',None),lambda pj:pj['stages'][2].update(run=['{py}','-c',"import sys,os; [(os.makedirs(os.path.dirname(p),exist_ok=True),open(p,'w').write('x')) for p in sys.argv[1:]]",'{stage}/sub/b.txt','{stage}/sub/b2.txt'],makes=[dict(id='b',kind='data',path='sub/b.txt'),dict(id='b2',kind='data',path='sub/b2.txt')]) or pj['stages'].pop()); c_,r_=go(d/'p.json',d/'out')
report('TXP-06','two outputs that are, or could be, the same file are refused before anything runs; two different files in one folder are accepted',all(res.values()) and c_==3 and st(r_)['b']=='RAN','; '.join(f"{k}: {'refused' if v else 'ACCEPTED'}" for k,v in res.items())+f"; control, two files in one folder: {st(r_)['b']}")
over="import sys\ntry: open(sys.argv[1],'w').write('overwritten'); w='written'\nexcept OSError as x: w='refused'\nopen(sys.argv[2],'w').write(w)"
d=proj(tiny('seal',None),lambda pj:pj['stages'][2].update(run=['{py}','-c',over,'{out}/a.txt','{stage}/b.txt'])); c_,r_=go(d/'p.json',d/'out'); m_=Manifest(d/'out/manifest.json'); w1=(d/'out/b.txt').read_text(); a1=(d/'out/a.txt').read_text(); p1=[q['code'] for q in m_.problems(['a'],dict(raw=['data','code'],gates={}))]
swap="import sys,os; os.unlink(sys.argv[1]); open(sys.argv[1],'w').write('swapped'); open(sys.argv[2],'w').write('done')"
d2=proj(tiny('swap',None),lambda pj:pj['stages'][2].update(run=['{py}','-c',swap,'{out}/a.txt','{stage}/b.txt'])); c2_,r2_=go(d2/'p.json',d2/'out'); m2=Manifest(d2/'out/manifest.json')
report('TXP-07','a later command cannot write over a published file; and one that swaps its own file into the output folder changes neither the record nor the version, the link is put back, and what was made after it read the real file',w1=='refused' and a1=='one' and not p1 and (d2/'out/a.txt').is_symlink() and (d2/'out/a.txt').read_text()=='one' and m2.file('a').read_text()=='one' and (d2/'out/c.txt').read_text()=='done' and m2.d['artifacts']['a']['version']==1,f"writing over a.txt: {w1}, it still reads '{a1}', problems of a: {p1 or 'none'}; after a swap: the output folder's a.txt is a link again ({(d2/'out/a.txt').is_symlink()}) and reads '{(d2/'out/a.txt').read_text()}', version {m2.d['artifacts']['a']['version']}")
# ---- the release boundary: no caller is believed about a machine verdict on record
POLW=gateset.CK.POLICY; RVW_=POLW['gates']['world']['world']
def lowlevel(m,i,dest,w=None):
    try: MF.promote(m,i,POLW,dest,w) if w else MF.promote(m,i,POLW,dest); return set()
    except Blocked as x: return {(q['code'],q['artifact']) for q in x.problems}
def guard_codes(m,i,w=None):
    try: MF.guard(m,[i],POLW,'release',w);return set()
    except Blocked as x:return {q['code'] for q in x.problems}
d=relproj('rel-old',['{py}','world_storm_street.py','{stage}/world.json']); RUNNER.run(d/'p.json',d/'out',quiet=True); m=Manifest(d/'out/manifest.json',project='rel-old'); m.source('test fixture',True,by=OW); onrec=m.verdict('world','world')['verdict']
old=lowlevel(m,'world',d/'released/a.json');g_old=guard_codes(m,'world');g_new=guard_codes(m,'world',gateset.witness(m));new=lowlevel(m,'world',d/'released/b.json',gateset.witness(m))
report('REL-04','record-only machine checks remain unverified; live checks clear input use but can never promote world metadata',onrec=='PASS' and old==new=={('NOT DELIVERY','world')} and g_old=={'UNVERIFIED'} and not g_new and not (d/'released').exists(),f"record guard {sorted(g_old)}, live guard {sorted(g_new)}, low-level refusal {sorted(new)}")
d=relproj('rel-differs',['{py}','-c',bad_world,'{stage}/world.json']); RUNNER.run(d/'p.json',d/'out',quiet=True); m=Manifest(d/'out/manifest.json',project='rel-differs'); m.source('test fixture',True,by=OW); actual=m.verdict('world','world'); tid=actual['tool']
# Current process measured FAIL before the falsified record. Preserve that
# exact captured witness for the lower-level disagreement control; the live
# witness service separately refuses the overwritten record entirely.
actual_a=m.d['artifacts']['world']; actual_scope=('world',actual_a['version'],actual_a['fp'],'world',RVW_); actual_w=gateset.witness(m)(*actual_scope); assert actual_w=='FAIL'
m.record('world','world','PASS',EV,rule_version=RVW_,tool=tid); onrec=m.verdict('world','world')['verdict']
a_=guard_codes(m,'world');b_=guard_codes(m,'world',lambda *scope:actual_w if scope==actual_scope else None);live_=guard_codes(m,'world',gateset.witness(m));prom=lowlevel(m,'world',d/'released/b.json',gateset.witness(m))
report('REL-05','a forged world PASS is unverified without witness and differs from the actual check with it; no world promotion',onrec=='PASS' and a_=={'UNVERIFIED'} and b_=={'RECORD DIFFERS'} and live_=={'UNVERIFIED'} and prom=={('NOT DELIVERY','world')} and not (d/'released').exists(),f"record guard {sorted(a_)}, captured actual witness {sorted(b_)}, live record check {sorted(live_)}, promotion {sorted(prom)}")
d=relproj('rel-stray',['{py}','world_storm_street.py','{stage}/world.json']); RUNNER.run(d/'p.json',d/'out',quiet=True); m=Manifest(d/'out/manifest.json',project='rel-stray'); m.source('test fixture',True,by=OW); (d/'out/stray.json').write_text((d/'out/world.json').read_text()); m.register('stray','world','stray.json'); m.record('stray','world','PASS',EV,rule_version=RVW_,tool=m.verdict('world','world')['tool'])
assert not m.source_ok() # a new root is outside prior source scope
# Renew only this disposable fixture's exact input set, then test witness
# failure separately from owner permission and final-kind rejection.
m.source('test fixture',True,by=OW)
rline,cline=RUNNER.run(d/'p.json',d/'out',quiet=True)
r_,c_=RUNNER.run(d/'p.json',d/'out',quiet=True,release=('stray',d/'released/stray.json'));m=Manifest(d/'out/manifest.json',project='rel-stray')
s_=guard_codes(m,'stray',gateset.witness(m));sp_=lowlevel(m,'stray',d/'released/s2.json',gateset.witness(m))
g2=Path(tempfile.mkdtemp(dir=d))/'world.json'; g2.write_text((d/'out/world.json').read_text()+'\n'); m.register('world','world',os.path.relpath(g2,d/'out'),parents=[p['id'] for p in m.d['artifacts']['world']['parents']]); m.record('world','world','PASS',EV,rule_version=RVW_,tool=m.verdict('stray','world')['tool']); v_=guard_codes(m,'world',gateset.witness(m)); vp_=lowlevel(m,'world',d/'released/w2.json',gateset.witness(m))
report('REL-06','undeclared stray and changed-version record-only artifacts fail live proof, and cannot be final delivery',cline==1 and any(q['code']=='LINEAGE FAIL' and q['artifact']=='stray' for q in rline['release']['problems']) and c_==3 and r_['released'] is None and not r_['stages'] and 'UNVERIFIED' in s_ and 'UNVERIFIED' in v_ and sp_=={('NOT DELIVERY','stray')} and vp_=={('NOT DELIVERY','world')} and not (d/'released').exists(),f"lineage exit {cline}, release exit {c_}, stray guard {sorted(s_)}, changed guard {sorted(v_)}")
import rigcontract as RC
SS=next(q for q in SHOTS if q['id']=='S'); FXB=dict(BAKE,frames=[dict(f_,J={'hero':copy.deepcopy(f_['J']['hero'])},diag={'hero':copy.deepcopy(f_['diag']['hero'])}) for f_ in (BAKE['frames'][n] for n in span('S'))],h={'hero':BAKE['h']['hero']})
blen=lambda j,b:float(np.linalg.norm(np.array(j[RC.HUMANOID[b][0]])-np.array(j[RC.HUMANOID[b][1]])))
REST={b:round(float(np.median([blen(f_['J']['hero'],b) for f_ in FXB['frames']])),4) for b in RC.HUMANOID}
def contract(**k): return dict(characters={'hero':dict(dict(format=RC.FORMAT,version=1,model_sheet='fixture-sheet-1',skeleton='humanoid',unit='m',scale=1.0,rest=dict(REST),tol=.03),**k)})
def resize(b,bone,k,frames=None):                              # make one bone k times as long, moving everything below it along, so no other bone changes
    p_,q_=RC.HUMANOID[bone]; below={'elbow':['hand'],'knee':['ankle']}.get(q_[1:],[])
    for n,f_ in enumerate(b['frames']):
        if frames and not frames[0]<=n<=frames[1]: continue
        j=f_['J']['hero']; a_,c_=np.array(j[p_]),np.array(j[q_]); d_=(c_-a_)*(k-1); j[q_]=list(map(float,c_+d_))
        for x in below: j[q_[0]+x]=list(map(float,np.array(j[q_[0]+x])+d_))
def rig9(b,rig): R_=MV.check(b,[SS],rig=rig); return {r['verdict'] for r in R_ if r['rule']=='MOV-09'},{r['verdict'] for r in R_ if r['rule']=='MOV-08'},[r['observed'] for r in R_ if r['rule']=='MOV-09']
v9,v8,o9=rig9(FXB,contract()); report('RIG-P1','control: the fixture character measured against its own fixture contract passes',v9=={'PASS'},f"MOV-09: {sorted(v9)}; {o9[0][:110]}")
b=copy.deepcopy(FXB); resize(b,'Lthigh',.85); n9,n8,_=rig9(b,None); v9,v8,o9=rig9(b,contract())
report('RIG-N1','a thigh is 15% short in EVERY frame: its own average cannot see it, the contract can',n8=={'PASS'} and n9=={'NEEDS REVIEW'} and 'FAIL' in v9 and any('Lthigh' in o for o in o9),f"without a contract: limb-length check {sorted(n8)}, MOV-09 {sorted(n9)}; with the contract: MOV-09 {sorted(v9)}; {next((o for o in o9 if 'Lthigh' in o),'')[:120]}")
b=copy.deepcopy(FXB); resize(b,'Rupper',.90); asym=contract(rest=dict(REST,Rupper=round(REST['Rupper']*.90,4))); v9,_,o9=rig9(b,asym); w9,_,p9=rig9(FXB,asym)
report('RIG-P2','a character designed with one arm shorter: data that matches the declared left and right lengths passes; a symmetric body against that contract fails',v9=={'PASS'} and 'FAIL' in w9 and any('Rupper' in o for o in p9),f"asymmetric body, asymmetric contract: {sorted(v9)}; symmetric body, asymmetric contract: {sorted(w9)}; {next((o for o in p9 if 'Rupper' in o),'')[:100]}")
st_=dict(bone='Lfore',frames=[3,6],min=1.0,max=1.25,reason='fixture: a declared reach-stretch'); b=copy.deepcopy(FXB); resize(b,'Lfore',1.20,(3,6)); v9,v8,o9=rig9(b,contract(stretch=[st_])); u9,_,_=rig9(b,contract()); b2=copy.deepcopy(FXB); resize(b2,'Lfore',1.20,(5,8)); x9,_,_=rig9(b2,contract(stretch=[st_])); b3=copy.deepcopy(FXB); resize(b3,'Lfore',1.45,(3,6)); y9,_,_=rig9(b3,contract(stretch=[st_]))
report('RIG-P3','a declared style exception: a forearm stretched 1.2 times in the frames the contract names passes; undeclared, outside those frames, or beyond its bound, it fails',v9=={'PASS'} and 'declared stretch used' in o9[0] and 'FAIL' in u9 and 'FAIL' in x9 and 'FAIL' in y9,f"declared, inside frames and bound: {sorted(v9)}; same body, no stretch declared: {sorted(u9)}; stretched outside the declared frames: {sorted(x9)}; 1.45 times against a bound of 1.25: {sorted(y9)}")
b=copy.deepcopy(FXB)
_j=FXB['frames'][0]['J']['hero']; _ax=max(([0,0,1.],[0,1.,0],[1.,0,0],[0,0,-1.]),key=lambda d:abs(np.linalg.norm(np.array(_j['Lelbow'])+np.array(d)*np.linalg.norm(np.array(_j['Lhand'])-np.array(_j['Lelbow']))-np.array(_j['Lsh']))-np.linalg.norm(np.array(_j['Lhand'])-np.array(_j['Lsh']))))      # swing it to whichever axis changes the reach most: the fixture is the hero as the scene has him in shot S, and his arm there is the scene's business
for f_ in b['frames']: j=f_['J']['hero']; e_,h_=np.array(j['Lelbow']),np.array(j['Lhand']); j['Lhand']=list(map(float,e_+np.array(_ax)*np.linalg.norm(h_-e_)))
v9,_,o9=rig9(b,contract()); reach=lambda B_:float(np.linalg.norm(np.array(B_['frames'][0]['J']['hero']['Lsh'])-np.array(B_['frames'][0]['J']['hero']['Lhand'])))
report('RIG-P4','a bent limb keeps its length: the forearm swung to a different angle at the elbow passes (shoulder-to-hand distance changes, bone lengths do not)',v9=={'PASS'} and abs(reach(b)-reach(FXB))>.02,f"MOV-09: {sorted(v9)}; shoulder to hand was {reach(FXB):.2f} m, is {reach(b):.2f} m")
c_=contract(); c_['characters']['hero']['model_sheet']=''; a9,_,ao=rig9(FXB,c_); b9,_,bo=rig9(FXB,dict(characters={})); c2=contract(); del c2['characters']['hero']['rest']['Lshin']; c9,_,co=rig9(FXB,c2); c3=contract(tol=.5); d9,_,_=rig9(FXB,c3)
report('RIG-R1','proportions are never invented: a contract that names no model sheet, a character with no contract, a missing rest length, or a tolerance loosened to 50% is NEEDS REVIEW, not PASS',a9=={'NEEDS REVIEW'} and b9=={'NEEDS REVIEW'} and c9=={'NEEDS REVIEW'} and d9=={'NEEDS REVIEW'},f"no model sheet: {sorted(a9)}; no contract for the character: {sorted(b9)}; rest length missing: {sorted(c9)}; tolerance 0.5: {sorted(d9)}")
b=copy.deepcopy(FXB); resize(b,'Lthigh',.85,(5,8)); v9,v8,o9=rig9(b,contract()); half=copy.deepcopy(contract()); half['characters']['hero']['scale']=.5; h9,_,_=rig9(FXB,half)
report('RIG-N2','with a contract in force a limb that changes length for four frames is still caught, and a body twice the size its contract declares fails',('FAIL' in v9) and ('FAIL' in h9),f"thigh 15% short for four frames: MOV-09 {sorted(v9)}; full-size body against a half-scale contract: {sorted(h9)}")
# ---- Dot's review of rigcontract.py at 4b1affc: coverage, trusted skeleton, units, frame bounds. Evidence that is missing blocks.
NF=len(FXB['frames']); LENF={('hero',b_):[(n,blen(f_['J']['hero'],b_)) for n,f_ in enumerate(FXB['frames'])] for b_ in RC.HUMANOID}; PR_={'hero':list(range(NF))}
cmpv=lambda L_,rig=None,**k:{r['verdict'] for r in RC.compare(L_,rig or contract(),PR_,lambda n:'S',MV.rec,NF,**dict(dict(unit='m'),**k))}
one={k:v for k,v in LENF.items() if k[1]=='Lupper'}; nob={k:v for k,v in LENF.items() if k[1]!='Lshin'}; c2=contract(); del c2['characters']['hero']['rest']['Lshin']; r9,_,_=rig9(FXB,c2)
report('RIG-N3','an omitted bone is never a pass: only one of the eight bones measured (the case that could pass before), one bone never measured, or a contract that leaves a bone out',cmpv(LENF)=={'PASS'} and cmpv(one)=={'FAIL'} and cmpv(nob)=={'FAIL'} and r9=={'NEEDS REVIEW'},f"control, all eight measured: {sorted(cmpv(LENF))}; only Lupper measured: {sorted(cmpv(one))}; Lshin never measured: {sorted(cmpv(nob))}; contract with no rest length for Lshin: {sorted(r9)}")
b=copy.deepcopy(FXB)
for n in (4,5,6): del b['frames'][n]['J']['hero']
a9,_,ao=rig9(b,contract()); b2=copy.deepcopy(FXB)
for n in (4,5,6): b2['frames'][n]['J']['hero']['Lknee']=[float('nan'),0.,0.]
n9,_,no=rig9(b2,contract()); m00={r['verdict'] for r in MV.check(b2,[SS],rig=contract()) if r['rule']=='MOV-00'}
report('RIG-N4','measurements missing on frames in the middle of a shot: the character absent from the data for three frames, or a joint that is not a number there, is a FAIL that names those frames',a9=={'FAIL'} and any('4 to 6' in o for o in ao) and n9=={'FAIL'} and any('4 to 6' in o for o in no) and m00=={'FAIL'},f"absent in frames 4 to 6: MOV-09 {sorted(a9)}: {ao[0][:120]}; a joint not a number in 4 to 6: MOV-09 {sorted(n9)}, MOV-00 {sorted(m00)}")
u1,_,_=rig9(FXB,contract(unit='cm')); u2,_,_=rig9(FXB,contract(unit='cm',rest={k:v*100 for k,v in REST.items()})); u3,_,_=rig9(FXB,contract(unit='furlong')); c4=contract(); del c4['characters']['hero']['unit']; u4,_,_=rig9(FXB,c4); nb={k:v for k,v in FXB.items() if k!='unit'}; u5,_,_=rig9(nb,contract())
report('RIG-N5','wrong units: metre lengths declared as centimetres fail; an unknown unit, no unit, or baked data that does not say its unit is a finding, never a pass; the same lengths honestly given in centimetres pass',FXB.get('unit')=='m' and u1=={'FAIL'} and u2=={'PASS'} and u3==u4==u5=={'NEEDS REVIEW'},f"the baked data says its unit: {FXB.get('unit')}; metres declared as cm: {sorted(u1)}; honestly in cm: {sorted(u2)}; unit 'furlong': {sorted(u3)}; no unit in the contract: {sorted(u4)}; no unit in the data: {sorted(u5)}")
nothigh={k:v for k,v in RC.HUMANOID.items() if k!='Lthigh'}; c5=contract(skeleton=nothigh); del c5['characters']['hero']['rest']['Lthigh']; k1,_,ko=rig9(FXB,c5); k2,_,_=rig9(FXB,contract(skeleton=dict(RC.HUMANOID))); k3,_,_=rig9(FXB,contract(skeleton='octopus')); bs=copy.deepcopy(FXB); resize(bs,'Lthigh',.6); k4,_,_=rig9(bs,c5)
report('RIG-N6','a contract cannot bring its own skeleton: one with a thigh deleted, one that spells out the standard bones itself, or one naming a schema that does not exist is a finding; a thigh 40% short under the thigh-less contract is not passed',k1==k2==k3==k4=={'NEEDS REVIEW'},f"thigh deleted: {sorted(k1)} ({ko[0][:90]}); the standard bones spelled out: {sorted(k2)}; schema 'octopus': {sorted(k3)}; short thigh under the thigh-less contract: {sorted(k4)}")
far=dict(bone='Lfore',frames=[3,NF+50],min=1.0,max=1.25,reason='fixture'); f1,_,fo=rig9(FXB,contract(stretch=[far])); f2,_,_=rig9(FXB,contract(stretch=[dict(far,frames=[3.0,6.0])])); f3,_,_=rig9(FXB,contract(stretch=[dict(far,frames=[True,6])])); f4,_,_=rig9(FXB,contract(stretch=[dict(far,frames=[-2,6])]))
report('RIG-N7','exact frame bounds: a stretch that names frames the data does not have, or gives its frames as anything but whole numbers from 0 up, is a finding, never a pass',f1==f2==f3==f4=={'NEEDS REVIEW'},f"frames past the end of the data ({NF} frames): {sorted(f1)}; frames as decimals: {sorted(f2)}; a true/false as a frame: {sorted(f3)}; a negative frame: {sorted(f4)}")
# ---- the contract-approval wiring: model sheet (owner-signed) -> contract set (bound to that sheet file) -> what is made from it. Made-up values only.
SHEETD=dict(format=RC.SHEET,id='dummy-sheet',version=1,character='dummy',skeleton='humanoid',unit='m',scale=1.0,tol=.03,rest={b_:.3 for b_ in RC.HUMANOID})
def rigproj(name,fixture=False,diag=False,rig_cmd=None):
    d=T/name; d.mkdir(); (d/'dummy-sheet.json').write_text(json.dumps(dict(SHEETD,**({'fixture':True} if fixture else {})),indent=1)); cp="import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])"; x=dict(diagnostic=True) if diag else {}; sh=str(d/'dummy-sheet.json')
    S_=[dict(id='sheets',kind='design',files=[sh]),dict(id='rig',needs=['sheets'],cwd='gates',run=rig_cmd(sh) if rig_cmd else ['{py}','rigcontract.py','extract','{stage}/rig.json',sh],makes=[dict(id='rig',kind='rig',path='rig.json')],**x),dict(id='use',needs=['rig'],run=['{py}','-c',cp,'{out}/rig.json','{stage}/used.json'],makes=[dict(id='used',kind='data',path='used.json')],**x)]
    (d/'p.json').write_text(json.dumps(dict(name=name,source=dict(origin='test fixture'),stages=S_))); return named(d,'dummy-sheet.json')
sign=lambda d,name:Manifest(d/'out/manifest.json',project=name).record('design:dummy-sheet','design','PASS',[dict(rule='DESIGN',verdict='PASS',observed='fixture: the test owner approves this made-up sheet')],rule_version=POLW['gates']['design']['design'],by=OW)
def wired(name,**k): d=rigproj(name,**k); RUNNER.run(d/'p.json',d/'out',quiet=True); sign(d,name); r,c=RUNNER.run(d/'p.json',d/'out',quiet=True); return d,r,c
row=lambda r,s:next(x for x in r['stages'] if x['stage']==s)
d=rigproj('rigw'); r1,c1=RUNNER.run(d/'p.json',d/'out',quiet=True); s1=st(r1); g1=row(r1,'sheets')['gates']['design:dummy-sheet']; why1=row(r1,'rig')['why']; sign(d,'rigw'); r2,c2=RUNNER.run(d/'p.json',d/'out',quiet=True); s2=st(r2); m=Manifest(d/'out/manifest.json',project='rigw'); rg=m.verdict('rig','rig'); A_=m.d['artifacts']; cs=json.loads(m.file('rig').read_text())['characters']['dummy']
report('RIGW-01','control: a model sheet is given and its data checked; until the owner signs it nothing is made from it; signed, the contract is extracted, bound to that very sheet file, and what needs it runs',s1=={'sheets':'REGISTERED','rig':'BLOCKED','use':'BLOCKED'} and g1['sheetdata']=='PASS' and any('design:dummy-sheet [design]' in w for w in why1) and s2=={'sheets':'REGISTERED','rig':'RAN','use':'RAN'} and rg['verdict']=='PASS' and 'design:dummy-sheet' in [p['id'] for p in A_['rig']['parents']] and cs['sheet_sha256']==A_['design:dummy-sheet']['sha256'] and not A_['used']['draft'] and not m.problems(['used'],POLW),f"unsigned: {s1}, sheet data {g1['sheetdata']}, because {why1[:2]}; signed by the test owner: {s2}; contract gate: {rg['verdict']} ({rg['evidence'][0]['observed'][:80]}); problems of what was made from it: {len(m.problems(['used'],POLW))}")
sh=json.loads((d/'dummy-sheet.json').read_text()); sh['rest']['Lthigh']=.31; (d/'dummy-sheet.json').write_text(json.dumps(sh,indent=1)); named(d,'dummy-sheet.json'); stale={q['code'] for q in Manifest(d/'out/manifest.json',project='rigw').problems(['used'],POLW)}
r3,c3=RUNNER.run(d/'p.json',d/'out',quiet=True); s3=st(r3); m=Manifest(d/'out/manifest.json',project='rigw'); v3=m.d['artifacts']['design:dummy-sheet']['version']; p3={(q['code'],q['artifact']) for q in m.problems(['used'],POLW)}
report('RIGW-02','the sheet changes after it was signed (one number): the signature does not cover the new version, the contract and what was made from it are stale, and nothing is made from the new sheet until the owner signs it',('CHANGED' in stale) and v3==2 and s3['rig']=='BLOCKED' and s3['use']=='BLOCKED' and ('STALE INPUT','rig') in p3 and any(a=='design:dummy-sheet' and c in('NO VERDICT','STALE VERDICT') for c,a in p3),f"before any run the record shows: {sorted(stale)}; after a run the sheet is version {v3}, stages {s3}; problems: {sorted(p3)}")
tamper="import sys,json; sys.path.insert(0,'.'); import rigcontract as RC; r=RC.extract([sys.argv[2]]); c=r['characters']['dummy']; exec(sys.argv[3]); json.dump(r,open(sys.argv[1],'w'))"
T_={'names the sheet but carries no proof it was read from it':"c['sheet_sha256']='0'*64",'made from the sheet, then one number changed':"c['rest']['Lthigh']=.5",'claims a later version of the sheet':"c['sheet_version']=2; c['version']=2",'made for another character':"r['characters']['other']=r['characters'].pop('dummy')"}; res={}
for k_,(nm,code) in enumerate(T_.items()):
    d_,r_,c_=wired(f'rigw-t{k_}',rig_cmd=lambda sh,code=code:['{py}','-c',tamper,'{stage}/rig.json',sh,code]); v_=Manifest(d_/'out/manifest.json',project=f'rigw-t{k_}').verdict('rig','rig'); res[nm]=(st(r_)['rig']=='RAN' and v_['verdict']=='FAIL' and st(r_)['use']=='BLOCKED',v_['evidence'][0]['observed'][:70])
report('RIGW-03','a contract that only names a sheet is not bound to it: without the sheet file\'s own hash, with a number changed, with another version claimed, or for another character, the contract gate fails and nothing is made from it',all(v[0] for v in res.values()),'; '.join(f"{k}: {'FAIL, dependants blocked' if v[0] else 'ACCEPTED'} ({v[1]})" for k,v in res.items()))
d=rigproj('rigw-fx',fixture=True); r1,c1=RUNNER.run(d/'p.json',d/'out',quiet=True); w1=row(r1,'rig')['why']; d2,r2,c2=wired('rigw-fxd',fixture=True,diag=True); m=Manifest(d2/'out/manifest.json',project='rigw-fxd'); A_=m.d['artifacts']; m.source('test fixture',True,by=OW); r3,c3=RUNNER.run(d2/'p.json',d2/'out',quiet=True,release=('rig',d2/'released/rig.json')); pf={(q['code'],q['artifact']) for q in Manifest(d2/'out/manifest.json',project='rigw-fxd').problems(['rig'],POLW)}
report('RIGW-04','a fixture sheet for grey development: it is on record as a draft; an ordinary stage will not use it; diagnostic stages do, and everything they make is a draft; even signed by the (test) owner, with the source permitted, nothing made from it is released',st(r1)['rig']=='BLOCKED' and any(w.startswith('DRAFT design:dummy-sheet') for w in w1) and st(r2)=={'sheets':'REGISTERED','rig':'CURRENT','use':'CURRENT'} and A_['design:dummy-sheet']['draft'] and A_['rig']['draft'] and A_['used']['draft'] and row(r2,'sheets')['gates']['design:dummy-sheet']['sheetdata']=='PASS' and c3==3 and r3['released'] is None and not (d2/'released').exists() and ('DRAFT','design:dummy-sheet') in pf and ('DRAFT','rig') in pf,f"ordinary stage: {st(r1)['rig']} ({w1[:1]}); diagnostic stages: {st(r2)}, drafts: sheet {A_['design:dummy-sheet']['draft']}, contract {A_['rig']['draft']}, made from it {A_['used']['draft']}; release asked with the sheet signed and the source permitted: exit {c3}, released: {r3['released']}")
class FixM(Fix):
    def __init__(s,b,plan,m=None,id=None,file=None): Fix.__init__(s,b,plan); s.m=m; s.id=id; s.file=file
mo=lambda E:({e['verdict'] for e in E if e['rule']=='MOV-09'},[e['observed'] for e in E if e['rule']=='MOV-09'])
pv,po=mo(gateset.g_movement(FixM(FXB,types.SimpleNamespace(SHOTS=[SS],RIG=contract()))))
d=Path(tempfile.mkdtemp(dir=T)); m=Manifest(d/'manifest.json'); (d/'hero-sheet.json').write_text(json.dumps(dict(SHEETD,id='fixture-sheet-1',character='hero',rest=dict(REST),fixture=True))); m.register('design:hero-sheet','design','hero-sheet.json',draft=True); (d/'rig.json').write_text(json.dumps(RC.extract([d/'hero-sheet.json']))); m.register('rig','rig','rig.json',parents=['design:hero-sheet'],draft=True); (d/'bake.json').write_text(json.dumps(FXB)); m.register('bake','bake','bake.json',parents=['rig'],draft=True)
rv_,ro=mo(gateset.g_movement(FixM(FXB,types.SimpleNamespace(SHOTS=[SS]),m,'bake'))); bs=copy.deepcopy(FXB); resize(bs,'Lthigh',.85); sv_,so=mo(gateset.g_movement(FixM(bs,types.SimpleNamespace(SHOTS=[SS]),m,'bake'))); gr=gateset.g_rig(FixM(None,None,m,'rig',d/'rig.json'))
report('RIGW-05','the movement gate takes the contract only from the rig contract file on record as an input of the bake: a contract written into the plan is a finding; with the file on record the limbs are measured against it',pv=={'NEEDS REVIEW'} and 'does not count' in po[0] and rv_=={'PASS'} and sv_=={'FAIL'} and gateset.CK.agg(gr)=='PASS',f"contract in the plan only: {sorted(pv)} ({po[0][:70]}); contract file on record: fixture body {sorted(rv_)}, short thigh {sorted(sv_)}; that file's own gate: {gateset.CK.agg(gr)}")
r9_=[r for r in full if r['rule']=='MOV-09']; report('MOV-R2','with no rig contract declaring rest lengths, the movement gate says so as a finding instead of passing on its own median',len(r9_)==1 and r9_[0]['verdict']=='NEEDS REVIEW',f"{[(r['rule'],r['verdict']) for r in r9_]}")
L=[json.loads(x) for x in (T/'ch34/logs/run.jsonl').read_text().splitlines()]; report('RUN-13','every run writes a structured log: time, level, service and run id on every line',all({'timestamp','level','service','runId','message'}<=set(x) for x in L) and len({x['runId'] for x in L})>=2,f"{len(L)} lines, {len({x['runId'] for x in L})} runs")
shutil.rmtree(T,ignore_errors=True); bad=[o for o in OUT if o['state']=='FAIL']
if DEST: DEST.parent.mkdir(parents=True,exist_ok=True); json.dump(dict(total=len(OUT),passed=len(OUT)-len(bad),tests=OUT),open(DEST,'w'),indent=1)
print(f"\nM1 suite: {len(OUT)-len(bad)} of {len(OUT)} passed"+(('; FAILED: '+', '.join(o['id'] for o in bad)) if bad else '')); sys.exit(1 if bad else 0)
