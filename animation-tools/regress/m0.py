"""M0 REGRESSION SUITE: every way the audit and the reviews found that bad work could reach a release, kept as a test.
python3 regress/m0.py [OUT.json] [--require-private]      exit 1 if any test fails (with --require-private, also if a private test is skipped)

Draws nothing and renders no film. It bakes the grey movement data from the code in this checkout into a temporary folder and encodes
one 12-frame grey clip for the file check.

Every test ends in one of three states, reported separately. A skip is never counted as a pass.
  ok     the test ran and did what it should. For a negative test that means the fault WAS blocked.
  FAIL   the test ran and the studio got it wrong.
  SKIP   the test needs private media that is not in this checkout (the drawn sheets, the chapter panels). Not run, not a pass.

PUBLIC tests need nothing but this repository. Negative tests on the movement data first show the untouched baseline has no FAIL from the
rule, then plant exactly one fault in a fresh copy; a failure the baseline already has is never counted as caught. Negative tests on the
manifest each build their own small studio under the REAL release policy (studio/policy.py POLICY), prove it releasable, then break one thing.
Positive tests prove that allowed things pass: a hold, a declared cut, a let-go, someone out of view, a repair, a clean release."""
import sys,os,json,copy,tempfile,subprocess,shutil,numpy as np; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'plan')]
import timeline as TL, continuity as CN, coverage as CV, blocking as BK, check as CK; from manifest import Manifest,guard,promote,Blocked,sha; from shots34 import SHOTS
import copy as _copy
POLICY=_copy.deepcopy(CK.POLICY)
# Only the disposable metadata fixture substitutes test checks for the
# historical unbuilt gates in its actual ancestry. Shipped policy unchanged.
for _kind in ('bake','sheet','film'):
    POLICY['gates'][_kind].update({g:g+'-test' for g,v in CK.POLICY['gates'][_kind].items() if str(v).startswith('not-')})
T=Path(tempfile.mkdtemp()); OUT=[]; ARGS=[a for a in sys.argv[1:] if not a.startswith('--')]
p=subprocess.run([sys.executable,'bake.py','scene34.py',str(T/'bake.json')],cwd=R/'grey3d',capture_output=True,text=True)
if not (T/'bake.json').exists(): sys.exit('could not bake the movement data from this checkout:\n'+p.stdout+p.stderr)
BAKE=json.loads((T/'bake.json').read_text()); S={s['id']:s for s in SHOTS}; G=TL.ranges(SHOTS)
fails=lambda recs:{(r['rule'],r['shot']) for r in recs if r['verdict']=='FAIL'}
worst=lambda recs,rule:(lambda v:'FAIL' if 'FAIL' in v else 'NEEDS REVIEW' if 'NEEDS REVIEW' in v else 'PASS' if v else 'none')({r['verdict'] for r in recs if r['rule']==rule})
def bake_checks(b,shots=SHOTS): return TL.check_plan(shots,b['fps'])+TL.check_bake(b,shots)+CN.check(b['frames'],shots,b['fps'])
BASE=fails(bake_checks(BAKE))
def report(i,name,ok,detail,scope='public'): OUT.append(dict(id=i,name=name,scope=scope,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:9}{name}  |  {detail}',flush=True)
def skip(i,name,why): OUT.append(dict(id=i,name=name,scope='private',state='SKIP',detail=why)); print(f'SKIP {i:9}{name}  |  {why}',flush=True)
def neg(i,name,plant,rule,shots=None):
    b=copy.deepcopy(BAKE); sh=copy.deepcopy(shots or SHOTS); plant(b,sh); new=fails(bake_checks(b,sh))-BASE; hit=sorted(x for x in new if x[0]==rule)
    report(i,name,not BASE and hit,f"baseline clean: {not BASE}; new failures: {sorted(new) or 'none'}; wanted {rule}")
def pos(i,name,plant,shots=None):
    b=copy.deepcopy(BAKE); sh=copy.deepcopy(shots or SHOTS); plant(b,sh); new=fails(bake_checks(b,sh))-BASE
    report(i,name,not BASE and not new,f"baseline clean: {not BASE}; new failures: {sorted(new) or 'none'}; wanted none")
def span(i): a,b=G[i]; return range(a,b)
def shot(s,i): return next(x for x in s if x['id']==i)
def shift(F,w,d):
    for j,q in F['J'][w].items():
        if isinstance(q,list) and len(q)==3 and j not in('face','right','up','chestf','chestr','spine','nose'): F['J'][w][j]=[q[0]+d[0],q[1]+d[1],q[2]+d[2]]
def refuses(fn,exc=(ValueError,Blocked,SystemExit)):
    try: fn(); return False
    except exc: return True
print('--- baseline: the untouched sample under the timeline and continuity gates:', 'clean' if not BASE else f'ALREADY FAILS {sorted(BASE)}')
# ================= 1. movement data: frames, people, cuts, holds
def f(b,s): del b['frames'][400:410]
neg('REG-10','ten frames missing from the movement data',f,'TL-01')
def f(b,s): b['frames'].insert(300,copy.deepcopy(b['frames'][300]))
neg('REG-10b','one frame repeated in the movement data',f,'TL-02')
def f(b,s): s[5]['t']=(s[5]['t'][0]+.5,s[5]['t'][1])
neg('REG-10c','the plan leaves a gap between two shots',f,'TL-03')
def f(b,s):
    for n in span('W'): shift(b['frames'][n],'hero',(2.0,0,0))
neg('REG-11','a person is 2 m somewhere else after a cut',f,'CUT-01')
def f(b,s):
    for n in span('W'): b['frames'][n]['J']['hero']['Rhand'][1]+=.6
neg('REG-12','the hand that caught him is off him in the next shot',f,'CUT-03')
def f(b,s):
    for n in list(span('F'))[20:]: b['frames'][n]['J']['hero']['Lhand'][1]+=.5
neg('REG-12b','a hold lets go in the middle of a shot with no release in the plan',f,'CON-01')
def f(b,s):
    for n in span('U'): b['frames'][n]['J'].pop('younghoon')
neg('REG-13','a person the shot names is missing from the movement data',f,'PRES-01')
def f(b,s):
    for n in list(span('S'))[10:20]: b['frames'][n]['J'].pop('spiky')
neg('REG-13b','a background person blinks out and back inside a shot',f,'PRES-01')
def f(b,s):
    for n in span('T'): b['frames'][n]['J'].pop('fifth')
neg('REG-13c','someone is gone after a cut with no exit in the plan',f,'CUT-02')
def f(b,s): shot(s,'O')['enter']=['younghoon']
neg('REG-13d','someone appears in the camera\'s view and the plan gives only a name, no visible cause',f,'PRES-02')
b0=CN.check(BAKE['frames'],SHOTS); report('REG-13e','an entrance in view with an authored cause is NEEDS REVIEW for a person, never an automatic pass',worst([r for r in b0 if r['shot']=='O'],'PRES-02')=='NEEDS REVIEW',f"shot O: {worst([r for r in b0 if r['shot']=='O'],'PRES-02')}")
report('POS-09','someone removed while outside the camera\'s view needs no cause',worst([r for r in b0 if r['shot']=='L'],'PRES-02')=='PASS',f"shot L, the storm's stand-in: {worst([r for r in b0 if r['shot']=='L'],'PRES-02')}")
rel=[r for r in b0 if r['rule']=='CON-02']; 
def f(b,s):
    r=rel[0]; n0=r['frames'][1]; w,h=shot(s,r['shot'])['release'][0][:2]
    for n in range(n0,G[r['shot']][1]): b['frames'][n]['J'][w][h][1]+=1.0
if rel: neg('REG-12c','a declared release where the hand jumps a metre away in one frame',f,'CON-02')
else: report('REG-12c','a declared release where the hand jumps away',False,'the sample has no declared release to test on')
# ---- allowed things must not be flagged
pos('POS-01','a held pose: everyone frozen for the last twelve frames of a shot',lambda b,s:[b['frames'][n].__setitem__('J',copy.deepcopy(b['frames'][list(span('S'))[-12]]['J'])) for n in list(span('S'))[-12:]] and None)
def f(b,s):
    for n in span('W'): shift(b['frames'][n],'fifth',(3.0,0,0))
    shot(s,'W')['jump']='test: the cut moves to a later moment'
pos('POS-02','a cut to another place or time, declared in the plan',f)
def f(b,s):
    for n in span('W'): b['frames'][n]['J']['hero']['Rhand'][1]+=.3
    shot(s,'W')['release']=[('hero','Rhand','test: he shifts his grip to the other hand')]
pos('POS-03','a hold let go on the cut, declared, the hand still close',f)
def f(b,s):
    for n in span('U'): b['frames'][n]['eye']=[60,2,-40]; b['frames'][n]['look']=[80,2,-80]
pos('POS-04','everyone out of the camera\'s view for a whole shot (hidden is not missing)',f)
def f(b,s):
    for n in list(span('T'))+list(span('U'))+list(span('V'))+list(span('W')): b['frames'][n]['J'].pop('fifth')
    shot(s,'T')['exit']=['fifth']
pos('POS-05','someone leaves on a cut, declared in the plan',f)
# ================= 2. physics: outside forces and skids must be authored, and the movement must agree with them
def body(xs,ys=None,foot=None,fps=24):
    """one body 'a' walking along x. xs: hip x per frame. foot(n)->(L ankle, R ankle) or None for feet that are neither planted nor in the air"""
    F=[]
    for n,x in enumerate(xs):
        y=ys[n] if ys else .9; L,Rk=foot(n,x) if foot else ([x+.1,.10+(y-.9),.1],[x-.1,.10+(y-.9),-.1])
        F.append(dict(t=n/fps,J=dict(a=dict(hip=[x,y,0],neck=[x,y+.5,0],head=[x,y+.7,0],Lankle=L,Rankle=Rk,Lhand=[x,y,.3],Rhand=[x,y,-.3]))))
    return F
def bk(F,**plan): return BK.check(F,dict(id='X',t=(0,len(F)/24),**plan))[0]
def path(speeds): 
    x=0; X=[]
    for v in speeds: X.append(x); x+=v/24
    return X
steady=body(path([2.0]*24)); kick=body(path([2.0]*10+[6.0]*14))
report('PHY-00','baseline: a body walking at a steady 2 m/s passes every physics rule',not fails(bk(steady)),f"{sorted(fails(bk(steady))) or 'no failures'}")
report('PHY-01','a body gains 4 m/s in one frame and the plan authors no force',worst(bk(kick),'BLK-02')=='FAIL',worst(bk(kick),'BLK-02'))
report('PHY-02','the old one-word force note exempts nothing',worst(bk(kick,force='a blast'),'BLK-02')=='FAIL',worst(bk(kick,force='a blast'),'BLK-02'))
imp=lambda **k:[dict(dict(name='blow',on=['a'],t=(9/24,11/24),dir=(1,0,0),impulse=4.5),**k)]
report('PHY-03','the same gain inside an authored blow, along it and within its size: a finding for a person, not a pass and not a fail',worst(bk(kick,forces=imp()),'BLK-02')=='NEEDS REVIEW',worst(bk(kick,forces=imp()),'BLK-02'))
report('PHY-04','the authored blow points the other way',worst(bk(kick,forces=imp(dir=(-1,0,0))),'BLK-02')=='FAIL',worst(bk(kick,forces=imp(dir=(-1,0,0))),'BLK-02'))
report('PHY-05','the authored blow is too small for the gain',worst(bk(kick,forces=imp(impulse=1.0)),'BLK-02')=='FAIL',worst(bk(kick,forces=imp(impulse=1.0)),'BLK-02'))
report('PHY-06','the authored blow names somebody else',worst(bk(kick,forces=imp(on=['b'])),'BLK-02')=='FAIL',worst(bk(kick,forces=imp(on=['b'])),'BLK-02'))
report('PHY-07','the authored blow is at another time',worst(bk(kick,forces=imp(t=(.7,.8))),'BLK-02')=='FAIL',worst(bk(kick,forces=imp(t=(.7,.8))),'BLK-02'))
slide=body(path([1.5]*24),foot=lambda n,x:([x+.1,.07,.1],[x-.1,.10,-.1])); side=body(path([1.5]*24),foot=lambda n,x:([.1,.07,.1+n*.06],[x-.1,.10,-.1]))
sl=lambda **k:[dict(dict(who='a',foot='L',t=(0,1),max=1.6,reason='test skid'),**k)]
report('PHY-08','a planted foot slides and the plan authors no skid',worst(bk(slide),'BLK-05')=='FAIL',worst(bk(slide),'BLK-05'))
report('PHY-09','the same slide as an authored skid, the way the body is going: a finding for a person',worst(bk(slide,slip=sl()),'BLK-05')=='NEEDS REVIEW',worst(bk(slide,slip=sl()),'BLK-05'))
report('PHY-10','an authored skid that slides sideways to the way the body is going',worst(bk(side,slip=sl()),'BLK-05')=='FAIL',worst(bk(side,slip=sl()),'BLK-05'))
report('PHY-11','an authored skid that runs further than authored',worst(bk(slide,slip=sl(max=.2)),'BLK-05')=='FAIL',worst(bk(slide,slip=sl(max=.2)),'BLK-05'))
report('PHY-12','a skid authored for the other foot',worst(bk(slide,slip=sl(foot='R')),'BLK-05')=='FAIL',worst(bk(slide,slip=sl(foot='R')),'BLK-05'))
fl=body(path([1.0]*24),ys=[1.6]*24); arc=body(path([1.0]*24),ys=[1.2+3.0*(n/24)-4.9*(n/24)**2 for n in range(24)])
report('PHY-13','a body hangs in the air for a second without falling',worst(bk(fl),'FRC-04')=='FAIL',worst(bk(fl),'FRC-04'))
report('PHY-14','a body in the air that falls like one passes',worst(bk(arc),'FRC-04')=='PASS',worst(bk(arc),'FRC-04'))
report('PHY-15','hovering claimed with no source panel',worst(bk(fl,hover={'a':'it floats'}),'FRC-04')=='FAIL',worst(bk(fl,hover={'a':'it floats'}),'FRC-04'))
report('PHY-16','hovering the source shows, with the panel cited, passes',worst(bk(fl,hover={'a':'hangs in the air in the source (panel 004_002)'}),'FRC-04')=='PASS',worst(bk(fl,hover={'a':'hangs in the air in the source (panel 004_002)'}),'FRC-04'))
# ================= 3. delivered file and plan timing
clip=T/'clip.mp4'; subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=gray:s=64x36:r=24','-frames:v','12','-pix_fmt','yuv420p',str(clip)],check=True)
a=fails(TL.check_video(clip,12)); b=fails(TL.check_video(clip,13)); report('REG-10d','delivered file one frame short of the plan',not a and ('TL-04','all') in b,f'12 frames against a plan of 12: {sorted(a) or "pass"}; against a plan of 13: {sorted(b)}')
report('REG-10e','a file that cannot be read is a FAIL, not a pass',('TL-04','all') in fails(TL.check_video(T/'nothing.mp4',12)),'missing file checked')
rows=[dict(id='a',sec=1.5),dict(id='b',sec=2.0)]; bad=[dict(id='a',sec=1.3),dict(id='b',sec=2.0)]
report('REG-10f','a shot length that is not a whole number of frames',not fails(TL.check_rows(rows)) and fails(TL.check_rows(bad)),f'1.5 s and 2.0 s: pass; 1.3 s: {sorted(fails(TL.check_rows(bad)))}')
A=[1.6]*10; good=[dict(id=str(k),sec=n/24,sec_authored=s) for k,(n,s) in enumerate(zip(TL.allocate(A),A))]; each=[dict(id=str(k),sec=round(s*24)/24,sec_authored=s) for k,s in enumerate(A)]
report('REG-10g','every shot rounded on its own: whole frames, but the film drifts four frames short',not fails(TL.check_rows(good)) and ('TL-06','all') in fails(TL.check_rows(each)),f"cumulative rounding: {sum(r['sec'] for r in good)*24:.0f} frames, {sorted(fails(TL.check_rows(good))) or 'pass'}; rounded one by one: {sum(r['sec'] for r in each)*24:.0f} frames, {sorted(fails(TL.check_rows(each)))}")
# ================= 4. story coverage
P={'004_001','004_005','004_006','005_001','021_005'}; script={'004_001','004_005','004_006','005_001'}; rows=[dict(id='x',panel='005_001',sec=2.0,what='A thing happens'),dict(id='y',panel='NEW',sec=2.0,what='Another')]; X={'021_005':'credits page, no story content'}
c0=fails(CV.coverage(P,script,rows+[dict(id='z',panel='004_001, 004_005',sec=2,what=''),dict(id='q',panel='004_006',sec=2,what='')],X)); c1=fails(CV.coverage(P,script,rows,X))
c2=fails(CV.coverage(P,script,rows,dict(X,**{'004_001':'x','004_005':'','004_006':'the same moment as 004_005, shown once'}))); c3=fails(CV.coverage(P,script,rows+[dict(id='z',panel='004_001, 004_005, 004_006, 099_001',sec=2,what='')],X))
report('REG-17','three narration panels dropped from the plan',not c0 and ('COV-01','all') in c1,f'complete plan: {sorted(c0) or "pass"}; three panels dropped: {sorted(c1)}')
report('REG-17b','a panel left out with no real reason given',{('COV-03','004_001'),('COV-03','004_005')}<=c2 and ('COV-01','all') in c2,f'{sorted(c2)}')
report('REG-17c','a shot staged from a panel that does not exist',('COV-04','099_001') in c3,f'{sorted(c3)}')
P2={'001_001','001_002','001_003','001_004'}; r2=[dict(id='a',panel='001_001',sec=2.0,what='He says "Wait."'),dict(id='b',panel='001_003',sec=2.0,what='He runs'),dict(id='c',panel='001_004',sec=2.0,what='He stops')]
ok_c={'001_002':dict(shot='a',as_='dialogue',line='Not yet.',why='the balloon continues the line in 001_001')}
k0=CV.coverage(P2,P2,r2,{},ok_c); k1=CV.coverage(P2,P2,r2,{},{'001_002':dict(shot='zz',as_='vibe',line='',why='')}); k2=CV.coverage(P2,P2,r2,{},{'001_002':dict(ok_c['001_002'],shot='c')}); k3=CV.coverage(P2,P2,r2,{},{'001_002':dict(ok_c['001_002'],line='word '*30)})
report('POS-10','a text-only panel carried by the shot before it, with its line and the reason, is accounted for',not fails(k0) and worst(k0,'COV-01')=='PASS' and worst(k0,'COV-07')=='none',f"{sorted(fails(k0)) or 'pass'}")
report('REG-17d','a carried panel that names no real shot, kind, line or reason',('COV-05','001_002') in fails(k1) and ('COV-01','all') in fails(k1),f'{sorted(fails(k1))}')
report('REG-17e','a carried panel moved out of story order',('COV-06','001_002') in fails(k2),f'{sorted(fails(k2))}')
report('REG-17f','a shot too short for the words it carries is flagged for a person, not passed',worst(k3,'COV-07')=='NEEDS REVIEW',worst(k3,'COV-07'))
# ================= 5. the manifest under the real release policy
import signer as SG, keys; TRUST,PEOPLE=keys.make(T/'people',dict(owner='owner')); SG.TRUST=TRUST; OWNER=PEOPLE['owner']      # a throwaway key in a throwaway registry; the pinned registry enrols nobody
EV=lambda rule,obs='fixture: checked and found in order':[dict(rule=rule,verdict='PASS',observed=obs)]
RV=lambda m,i,g:POLICY['gates'][m.d['artifacts'][i]['kind']][g]
def passes(m,i):
    for g,rv in POLICY['gates'][m.d['artifacts'][i]['kind']].items(): m.record(i,g,'PASS',EV(g.upper()),rule_version=rv,by=OWNER if g in POLICY.get('human',{}) else None)
def find(v,shot='A',fr=(3,9),obs='test: is this a hold or a freeze?'): return dict(rule='TEST',verdict=v,shot=shot,frames=list(fr),observed=obs)
def studio(sheet='PASS',auth=True):
    d=Path(tempfile.mkdtemp(dir=T)); (d/'bake.json').write_text('bake v1'); (d/'s1.png').write_text('sheet one'); (d/'s2.png').write_text('sheet two'); m=Manifest(d/'manifest.json')
    m.register('bake','bake','bake.json'); m.source('test fixture',auth,by=OWNER if auth else 'test'); passes(m,'bake')
    for k in('s1','s2'):
        m.register(k,'sheet',k+'.png',parents=['bake'],shot='A',frames=[0,12])
        if k=='s2' and sheet!='PASS': m.record(k,'sheet',sheet,[find(sheet,obs='test defect')],rule_version=RV(m,k,'sheet'))
        else: passes(m,k)
    (d/'film.mp4').write_bytes(b'\x00\x00\x00\x14ftypmp42\x00\x00\x00\x00mp42'+b'inert fixture only'); m.register('film','film','film.mp4',parents=['bake','s1','s2'],frames=[0,24]); passes(m,'film'); return d,m
# a stand-in for a checker in tests whose subject is another rule: "the fixture's check, run again, finds what the fixture recorded".
# That a release is refused without checks of the caller's own, or when they disagree with the record, is tested in regress/m1.py (REL-04 to REL-06).
AGREE=lambda m:(lambda i,version,fp,g,rv:(m.verdict(i,g,rv) or {}).get('verdict'))
def codes(m,ids=('film',),policy=None):
    try: guard(m,list(ids),policy or POLICY,'release',AGREE(m)); return set()
    except Blocked as x: return {(q['code'],q['artifact']) for q in x.problems}
def expect(i,name,got,want): report(i,name,want<=got if want else not got,f"release blocked by: {sorted(got) or 'nothing'}; wanted {sorted(want) or 'nothing'}")
def rebuild(d,m,text): (d/'film.mp4').write_text(text); m.register('film','film','film.mp4',parents=['bake','s1','s2'],frames=[0,24])
d,m=studio(); expect('POS-06','a clean made-up studio under the real policy, with explicit test stand-ins for unbuilt historical ancestry gates: metadata control allowed',codes(m),set())
dest=d/'release/film.mp4'; promote(m,'film',POLICY,dest,AGREE(m)); report('POS-06b','the inert header-only test payload is copied into the fixture release folder and logged; not a movie proof',dest.exists() and len(m.d['releases'])==1,f'{len(m.d["releases"])} release recorded')
d,m=studio(); expect('POS-06c','the same historical fixture under the shipped policy: unbuilt sheet migration gates block it',codes(m,policy=CK.POLICY),{('NOT BUILT','s1'),('NOT BUILT','s2')})
d,m=studio(sheet='FAIL'); expect('REG-14','a failed drawing sheet under the film',codes(m),{('FAIL','s2')})
d,m=studio(); (d/'s2.png').unlink(); expect('REG-15','a drawing missing from disk',codes(m),{('MISSING FILE','s2')})
d,m=studio(); (d/'s2.png').write_text('sheet two, touched up'); expect('REG-18','a drawing changed after it was approved',codes(m),{('CHANGED','s2')})
d,m=studio(); (d/'bake.json').write_text('bake v2'); m.register('bake','bake','bake.json'); passes(m,'bake')
expect('REG-19','the movement was changed after the drawings and the film were made',codes(m),{('STALE INPUT','s1'),('STALE INPUT','s2'),('STALE INPUT','film')})
for k in('s1','s2'): m.register(k,'sheet',k+'.png',parents=['bake'],shot='A',frames=[0,12])
g=codes(m); report('REG-25','the same drawing bytes registered again after the movement changed: the old approval is NOT reused',{('STALE VERDICT','s1'),('STALE VERDICT','s2')}<=g and m.d['artifacts']['s1']['version']==2,f"s1 is now version {m.d['artifacts']['s1']['version']} with identical bytes; blocked by {sorted(g)}")
d,m=studio(); (d/'s2.png').write_text('sheet two, redrawn'); m.register('s2','sheet','s2.png',parents=['bake'],shot='A',frames=[0,12]); g=codes(m); expect('REG-20','a redrawn sheet: its old approval and the film built on the old one no longer count',g,{('STALE VERDICT','s2'),('STALE INPUT','film')})
passes(m,'s2'); rebuild(d,m,'film made of s1 and new s2'); g1=codes(m); passes(m,'film')
report('POS-07','repair: redrawn sheet re-checked, film rebuilt and re-checked: release allowed again',{('STALE VERDICT','film')}<=g1 and not codes(m),f'after rebuild, before re-check: {sorted(g1)}; after re-check: {sorted(codes(m)) or "nothing"}')
d,m=studio(); (d/'s2.png').write_text('B'); m.register('s2','sheet','s2.png',parents=['bake'],shot='A',frames=[0,12]); (d/'s2.png').write_text('sheet two'); a=m.register('s2','sheet','s2.png',parents=['bake'],shot='A',frames=[0,12]); g=codes(m)
report('REG-26','a drawing changed and changed back to its approved bytes: the first approval is NOT reused',('STALE VERDICT','s2') in g and a['version']==3,f"s2 is version {a['version']} with its original bytes; blocked by {sorted(g)}")
d,m=studio(); P2=copy.deepcopy(POLICY); P2['gates']['sheet']['sheet']='sheet-99'; g=codes(m,policy=P2); expect('REG-27','the sheet gate\'s rules moved on after the sheets were approved',g,{('STALE VERDICT','s1'),('STALE VERDICT','s2')})
d,m=studio(); m.d['verdicts']=[v for v in m.d['verdicts'] if not (v['artifact']=='film' and v['gate']=='playback')]; m.save(); expect('REG-21','a required check was never run (the owner has not watched the film)',codes(m),{('NO VERDICT','film')})
# ---- findings and decisions
def review(m,F,i='film',g='sequence'): m.record(i,g,'NEEDS REVIEW',F,rule_version=RV(m,i,g)); return [e['finding'] for e in m.findings(i,g,rule_version=RV(m,i,g))]
d,m=studio(); ids=review(m,[find('NEEDS REVIEW')]); g=codes(m); m.resolve('film','sequence',ids[0],by=OWNER,reason='test: reviewed at speed, the hold is intended',evidence='test: watched the grey preview twice'); g2=codes(m); rebuild(d,m,'film re-encoded'); g3=codes(m)
report('REG-22','unclear evidence blocks until a person resolves that finding, and only for that exact version',('NEEDS REVIEW','film') in g and not g2 and ('STALE VERDICT','film') in g3,f'open: {sorted(g)}; resolved: {sorted(g2) or "nothing"}; after the file changed: {sorted(g3)}')
d,m=studio(); F5=[find('NEEDS REVIEW',shot=s_,obs=f'test flag in shot {s_}') for s_ in 'DLMUV']; ids=review(m,F5); m.resolve('film','sequence',ids[0],by=OWNER,reason='test',evidence='test'); left=m.findings('film','sequence')
report('REG-29','five review flags, one decision: the other four still block',len(ids)==5 and len(left)==4 and ('NEEDS REVIEW','film') in codes(m),f'{len(ids)} findings, 1 resolved, {len(left)} still open; release blocked: {("NEEDS REVIEW","film") in codes(m)}')
for x in ids[1:]: m.resolve('film','sequence',x,by=OWNER,reason='test',evidence='test')
c_all=codes(m); review(m,F5+[find('NEEDS REVIEW',shot='N',obs='test: a new flag on the same file')]); left=m.findings('film','sequence')
report('REG-28','the same file checked again shows a new flag: earlier decisions do not cover it',not c_all and len(left)==1 and left[0]['shot']=='N' and ('NEEDS REVIEW','film') in codes(m),f'all five resolved: release {"clear" if not c_all else "blocked"}; after the re-check: {len(left)} open ({left[0]["shot"] if left else "-"})')
d,m=studio(sheet='FAIL'); fid=m.findings('s2','sheet')[0]['finding']
report('REG-22b','a FAIL cannot be resolved by a decision',refuses(lambda:m.resolve('s2','sheet',fid,by=OWNER,reason='test',evidence='test')),'refused')
d,m=studio(); ids=review(m,[find('NEEDS REVIEW')])
report('REG-34','a decision must name who, why and the evidence looked at, and a finding that exists',all(refuses(lambda k=k:m.resolve('film','sequence',**dict(dict(finding=ids[0],by=OWNER,reason='r',evidence='e'),**k))) for k in(dict(by=''),dict(reason=' '),dict(evidence=''),dict(finding='TEST/Z/0-1/00000000'))),'four incomplete decisions refused')
# ---- a verdict under other rules neither clears nor hides the findings the policy requires (reproduced by the independent review on 45dbf21)
d,m=studio(); rv=RV(m,'film','sequence'); ids=review(m,[find('NEEDS REVIEW')]); m.record('film','sequence','PASS',EV('SEQ','judged under different rules'),rule_version='some-other-rules'); g=codes(m)
report('REG-38','an unresolved review under the required rules, then a PASS recorded under different rules: still blocked',('NEEDS REVIEW','film') in g and len(m.findings('film','sequence',rule_version=rv))==1,f'release blocked by: {sorted(g) or "nothing"}')
m.resolve('film','sequence',ids[0],by=OWNER,reason='test',evidence='test',rule_version=rv); report('POS-11','control: the same finding resolved under the required rules clears it, with the other verdict still on file',not codes(m),f'release blocked by: {sorted(codes(m)) or "nothing"}')
d,m=studio(); rv=RV(m,'film','sequence'); F=[find('NEEDS REVIEW')]; ids=review(m,F); m.record('film','sequence','NEEDS REVIEW',F,rule_version='some-other-rules'); m.resolve('film','sequence',ids[0],by=OWNER,reason='test',evidence='test',rule_version='some-other-rules'); g=codes(m)
report('REG-38b','the same finding decided under different rules does not settle it under the required rules',('NEEDS REVIEW','film') in g,f'release blocked by: {sorted(g) or "nothing"}')
d,m=studio(); m.d['verdicts']=[v for v in m.d['verdicts'] if not (v['artifact']=='film' and v['gate']=='sequence')]; m.save(); m.record('film','sequence','PASS',EV('SEQ'),rule_version='some-other-rules'); g=codes(m)
report('REG-38c','a PASS only under rules the policy does not require is not an approval',('STALE VERDICT','film') in g,f'release blocked by: {sorted(g) or "nothing"}')
report('REG-39','a NEEDS REVIEW that names no finding, and a FAIL that names no failing line, are refused',refuses(lambda:m.record('film','shot','NEEDS REVIEW',EV('X'),rule_version=RV(m,'film','shot'))) and refuses(lambda:m.record('film','shot','NEEDS REVIEW',[],rule_version=RV(m,'film','shot'))) and refuses(lambda:m.record('film','shot','FAIL',EV('X'),rule_version=RV(m,'film','shot'))),'three refused')
d,m=studio(); [v.update(verdict='NEEDS REVIEW') for v in m.d['verdicts'] if v['artifact']=='film' and v['gate']=='shot']; m.save(); expect('REG-39b','a manifest edited by hand to show a review with nothing to decide',codes(m),{('NEEDS REVIEW','film')})
# ---- an input changed and changed back (reproduced by the independent review on 45dbf21)
def chain():
    d,m=studio(); (d/'p.png').write_text('panel A'); m.register('p','panel','p.png'); (d/'s3.png').write_text('sheet three'); m.register('s3','sheet','s3.png',parents=['p'],shot='B',frames=[12,24]); passes(m,'s3')
    (d/'f2.mp4').write_text('film two'); m.register('f2','film','f2.mp4',parents=['s3'],frames=[12,24]); passes(m,'f2'); (d/'f3.mp4').write_text('film three'); m.register('f3','film','f3.mp4',parents=['p'],frames=[0,12]); passes(m,'f3'); m.source('test fixture',True,by=OWNER); return d,m
def roll(d,m):
    (d/'p.png').write_text('panel B'); m.register('p','panel','p.png'); (d/'p.png').write_text('panel A'); return m.register('p','panel','p.png')
d,m=chain(); c0=codes(m,['f3']); c1=codes(m,['f2']); a=roll(d,m); g=codes(m,['f3'])
report('REG-37','a raw input changed and changed back, the film made from it not rebuilt: its approval does not survive',not c0 and a['version']==3 and ('STALE INPUT','f3') in g,f"before: {sorted(c0) or 'clean'}; input is now version {a['version']} with its first bytes; release blocked by: {sorted(g) or 'nothing'}")
g=codes(m,['f2']); report('REG-37b','the same rollback two steps up: the film is blocked through the sheet between them',not c1 and ('STALE INPUT','s3') in g,f"before: {sorted(c1) or 'clean'}; release blocked by: {sorted(g) or 'nothing'}")
b=m.register('s3','sheet','s3.png',parents=['p'],shot='B',frames=[12,24]); g=codes(m,['f2'])
report('REG-37c','the sheet re-registered with identical bytes after the rollback is a new version: its approval and the film\'s do not carry over',b['version']==2 and {('STALE VERDICT','s3'),('STALE INPUT','f2')}<=g,f"sheet is version {b['version']}; release blocked by: {sorted(g)}")
passes(m,'s3'); m.register('f2','film','f2.mp4',parents=['s3'],frames=[12,24]); g1=codes(m,['f2']); passes(m,'f2'); m.register('f3','film','f3.mp4',parents=['p'],frames=[0,12]); passes(m,'f3'); assert not m.source_ok(); m.source('test fixture',True,by=OWNER)
report('POS-12','control: after the rollback, re-checking the sheet and rebuilding and re-checking both films clears them',('STALE VERDICT','f2') in g1 and not codes(m,['f2','f3']),f"before re-check: {sorted(g1)}; after: {sorted(codes(m,['f2','f3'])) or 'nothing'}")
report('REG-22c','a verdict that is not PASS, FAIL or NEEDS REVIEW is refused',refuses(lambda:m.record('s1','sheet','LOOKS FINE',EV('X'),rule_version='sheet-1')),'refused')
report('REG-33','a PASS with no evidence, a PASS over a failing line, a review over a failing line, and a verdict with no rule version are all refused',all(refuses(f_) for f_ in(lambda:m.record('s1','sheet','PASS',[],rule_version='sheet-1'),lambda:m.record('s1','sheet','PASS',[find('FAIL')],rule_version='sheet-1'),lambda:m.record('s1','sheet','NEEDS REVIEW',[find('FAIL')],rule_version='sheet-1'),lambda:m.record('s1','sheet','PASS',EV('X')),lambda:m.record('s1','sheet','PASS',[dict(rule='X',verdict='PASS',observed=' ')],rule_version='sheet-1'))),'five refused')
d,m=studio(); [v.__setitem__('evidence',[]) for v in m.d['verdicts'] if v['artifact']=='s1']; m.save(); expect('REG-33b','a manifest edited by hand to show a PASS with no evidence',codes(m),{('NO EVIDENCE','s1')})
# ---- kinds, records, loops
d,m=studio(); (d/'x.bin').write_text('x'); m.register('x','mystery','x.bin'); m.register('film','film','film.mp4',parents=['bake','s1','s2','x'],frames=[0,24]); passes(m,'film'); expect('REG-30','a file of a kind the policy does not know, under the film',codes(m),{('UNKNOWN KIND','x')})
P3=copy.deepcopy(POLICY); P3['gates']['mystery']={}; expect('REG-30b','a kind listed with no gates and not declared a raw input',codes(m,policy=P3),{('NO REQUIREMENTS','x')})
P4=copy.deepcopy(POLICY); P4['gates']['mystery']={'look':''}; expect('REG-30c','a required gate with no rule version',codes(m,policy=P4),{('NO REQUIREMENTS','x')})
d,m=studio(); (d/'p.png').write_text('panel'); m.register('p','panel','p.png'); m.register('film','film','film.mp4',parents=['bake','s1','s2','p'],frames=[0,24]); passes(m,'film'); assert not m.source_ok(); m.source('test fixture',True,by=OWNER); expect('POS-08','a declared raw input (a source panel) under the film needs no gate',codes(m),set())
report('REG-36','no release policy given: nothing can be judged releasable',refuses(lambda:guard(m,['film'],None,'release')) and refuses(lambda:guard(m,['film'],{},'release')),'refused')
d,m=studio(); (d/'pl.png').write_text('background'); m.register('pl','plate','pl.png'); m.register('film','film','film.mp4',parents=['bake','s1','s2','pl'],frames=[0,24]); passes(m,'film'); expect('REG-35','a background plate under the film: no plate check has been built, so it blocks',codes(m),{('NOT BUILT','pl')})
d,m=studio(); m.d['verdicts']=[v for v in m.d['verdicts'] if not (v['artifact']=='film' and v['gate'] in('sequence','shot'))]; m.save(); g=codes(m); report('REG-35b','a film whose movement and shot reviews were never recorded',('NO VERDICT','film') in g,f'{sorted(g)}')
d,m=studio(); report('REG-31','a registered sheet cannot be re-registered as another kind of file',refuses(lambda:m.register('s1','panel','s1.png')) and m.d['artifacts']['s1']['kind']=='sheet','refused; still a sheet')
a=m.register('s1','sheet','s1.png',parents=['bake'],shot='B',frames=[0,12]); g=codes(m); b_=m.register('s2','sheet','s2.png',parents=['bake'],shot='A',frames=[0,18]); g_=codes(m)
report('REG-31b','the same drawing re-registered for another shot or frame range: its approval does not follow',a['version']==2 and ('STALE VERDICT','s1') in g and b_['version']==2 and ('STALE VERDICT','s2') in g_,f"shot changed: {sorted(x for x in g if x[1]=='s1')}; frames changed: {sorted(x for x in g_ if x[1]=='s2')}")
d,m=studio(); m.d['artifacts']['s1']['frames']=[0,48]; m.save(); g=codes(m); m.d['artifacts']['s2']['kind']='panel'; m.save(); g_=codes(m); expect('REG-31c','a manifest entry edited by hand (frame range, then kind)',g|g_,{('RECORD CHANGED','s1'),('RECORD CHANGED','s2')})
d,m=studio(); report('REG-32','an input loop is refused when registering',refuses(lambda:m.register('bake','bake','bake.json',parents=['film'])) and refuses(lambda:m.register('s1','sheet','s1.png',parents=['s1'])),'both refused')
m.d['artifacts']['bake']['parents']=[dict(id='film',sha256=sha(d/'film.mp4'),fp=m.d['artifacts']['film']['fp'],version=1)]; m.save(); g=codes(m); report('REG-32b','an input loop written into the manifest by hand is found, and the check still ends',any(c=='CYCLE' for c,_ in g),f'{sorted(g)}')
# ---- many tools writing at once
WORK='''import sys,time; sys.path.insert(0,sys.argv[1]); import manifest as M; from pathlib import Path
d=Path(sys.argv[2]); k=sys.argv[3]
if sys.argv[4]=='unlocked':                                   # control: the old way, a private copy written back whole with no lock and no re-read
    import contextlib
    @contextlib.contextmanager
    def tx(s): yield; s._write()
    M.Manifest._tx=tx
m=M.Manifest(d/"manifest.json")
while not (d/"go").exists(): time.sleep(.001)
(d/f"w{k}.txt").write_text(k); m.register("w"+k,"panel",f"w{k}.txt")
for n in range(5): m.record("w"+k,"look","PASS",[dict(rule="T",verdict="PASS",observed=f"{k}-{n}")],rule_version="t-1")
'''
def crowd(mode,n=8):
    d=Path(tempfile.mkdtemp(dir=T)); Manifest(d/'manifest.json').source('test fixture',False); P=[subprocess.Popen([sys.executable,'-c',WORK,str(R/'studio'),str(d),str(k),mode],stderr=subprocess.PIPE) for k in range(n)]
    import time; time.sleep(.6); (d/'go').write_text('go'); err=[p.communicate()[1] for p in P]
    try: m=Manifest(d/'manifest.json'); return len(m.d['artifacts']),len(m.d['verdicts']),m.d.get('rev',0),[p.returncode for p in P].count(0)
    except Exception as x: return 0,0,0,f'manifest unreadable: {type(x).__name__}'
a=crowd('locked'); b=crowd('unlocked')
report('REG-40','eight tools write to one manifest at the same moment: no record is lost and the file stays whole',a[:2]==(8,40) and a[2]==49 and a[3]==8,f'with the lock: {a[0]} of 8 files, {a[1]} of 40 verdicts, {a[2]} writes counted (49 expected), {a[3]} of 8 tools finished')
report('REG-40b','control: the same eight tools without the lock and re-read do lose records, so the test can tell the difference',b[:2]!=(8,40),f'without: {b[0]} of 8 files, {b[1]} of 40 verdicts')
d,m=studio(); m2=Manifest(d/'manifest.json'); ids=review(m,[find('NEEDS REVIEW')]); g=codes(m2); m2.register('s1','sheet','s1.png',parents=['bake'],shot='A',frames=[0,12]); m3=Manifest(d/'manifest.json')
report('REG-40c','a second tool that opened the manifest earlier does not overwrite what the first has since recorded',len(m3.findings('film','sequence',rule_version=RV(m3,'film','sequence')))==1,f"the review recorded by the first tool is still there after the second tool wrote: {len(m3.findings('film','sequence',rule_version=RV(m3,'film','sequence')))==1}")
def boom():
    with m._tx(): m.d['artifacts'].clear(); raise RuntimeError('tool crashed half way')
n0=len(m3.d['artifacts']); r_=refuses(boom,exc=(RuntimeError,)); report('REG-40d','a change that fails half way writes nothing',r_ and len(Manifest(d/'manifest.json').d['artifacts'])==n0 and len(m.d['artifacts'])==n0,f'{len(Manifest(d/"manifest.json").d["artifacts"])} of {n0} files still on record')
import fcntl as _f; lk=open(d/'manifest.json.lock','w'); _f.flock(lk,_f.LOCK_EX); import manifest as _M; w0=_M.LOCK_WAIT; _M.LOCK_WAIT=.3
report('REG-40e','a tool that cannot get the lock stops with an error and writes nothing',refuses(lambda:Manifest(d/'manifest.json').source('changed while locked',False)) and Manifest(d/'manifest.json').d['source']['origin']=='test fixture','refused after waiting; the source record is unchanged'); _M.LOCK_WAIT=w0; lk.close()
# ---- permission, drafts
d,m=studio(auth=False); expect('REG-23','source material with no release permission on record',codes(m),{('NOT AUTHORISED','source')})
d,m=studio(sheet='FAIL'); P=guard(m,['film'],POLICY,'draft'); (d/'draft.mp4').write_text('draft'); m.register('draft','film','draft.mp4',parents=['bake','s1','s2'],draft=True); passes(m,'draft')
report('REG-24','a draft made from blocked inputs can never be released, whatever its own checks say',P and ('DRAFT','draft') in codes(m,['draft']),f'draft allowed with {len(P)} problem(s) listed; release of it blocked by: {sorted(codes(m,["draft"]))}')
report('REG-24b','assembly that does not say release or draft is refused',refuses(lambda:guard(m,['film'],POLICY,None)),'refused')
# ================= 6. PRIVATE: the real tools and the real sample (need the drawn sheets and the chapter panels, which are not in the repository)
env=dict(os.environ); film=R/'film/film-silent.mp4'
def run(cmd,cwd): q=subprocess.run([sys.executable,*cmd],cwd=cwd,capture_output=True,text=True,env=env); return q.returncode,(q.stdout+q.stderr)
if (R/'film/sheets').is_dir() and (R/'film/manifest.json').exists():
    h0=sha(film) if film.exists() else None
    c,o=run(['check.py','--legacy-chapter34','status'],R/'studio'); report('REAL-01','the real sample is blocked from release',c==0 and 'RELEASE: BLOCKED' in o,'RELEASE: BLOCKED' if 'RELEASE: BLOCKED' in o else o.strip()[-160:],'private')
    c,o=run(['comp.py','--release'],R/'film'); report('REAL-02','film/comp.py --release on the real sample writes nothing',c!=0 and 'BLOCKED' in o and (h0 is None or sha(film)==h0),f"exit {c}; {'BLOCKED' if 'BLOCKED' in o else o.strip()[-120:]}; delivered film untouched: {h0 is None or sha(film)==h0}",'private')
    c,o=run(['comp.py'],R/'film'); report('REAL-03','film/comp.py with neither --release nor --draft is refused',c!=0 and '--release' in o,f'exit {c}','private')
else:
    for i,n in(('REAL-01','the real sample is blocked from release'),('REAL-02','film/comp.py --release on the real sample'),('REAL-03','film/comp.py with no mode')): skip(i,n,'the drawn sheets and their manifest are not in this checkout')
if env.get('MANHWA_PROJECT') and (R/'film/ch/sheets').is_dir():
    c,o=run(['chapter.py','comp',str(T/'x.mp4'),'--release'],R/'film'); report('REAL-04','film/chapter.py comp --release on last night\'s unregistered sheets writes nothing',c!=0 and 'BLOCKED' in o and not (T/'x.mp4').exists(),f"exit {c}; {'BLOCKED' if 'BLOCKED' in o else o.strip()[-160:]}; nothing written: {not (T/'x.mp4').exists()}",'private')
    code="import sys,chapter as C\ns=dict(C.SH['3D']); C.CREF['ancestor']=[C.O/'nope.jpg']\ntry: C.prompt(s,1); print('REQUEST BUILT')\nexcept SystemExit as x: print(str(x)[:60])"
    c,o=run(['-c',code],R/'film'); report('REAL-05','a drawing request with the character reference missing is refused',o.strip().startswith('BLOCKED'),o.strip()[-70:],'private')
else:
    for i,n in(('REAL-04','film/chapter.py comp --release'),('REAL-05','a drawing request with the character reference missing')): skip(i,n,'the chapter panels (MANHWA_PROJECT) or the chapter sheets are not in this checkout')
shutil.rmtree(T,ignore_errors=True)
pub=[o for o in OUT if o['scope']=='public']; prv=[o for o in OUT if o['scope']=='private']; bad=[o for o in OUT if o['state']=='FAIL']; sk=[o for o in OUT if o['state']=='SKIP']
if ARGS: json.dump(dict(public=dict(total=len(pub),passed=sum(o['state']=='ok' for o in pub)),private=dict(total=len(prv),passed=sum(o['state']=='ok' for o in prv),skipped=len(sk)),tests=OUT),open(ARGS[0],'w'),indent=1)
print(f"\nPUBLIC  (needs only this repository): {sum(o['state']=='ok' for o in pub)} of {len(pub)} passed")
print(f"PRIVATE (needs the drawn sheets and chapter panels): {sum(o['state']=='ok' for o in prv)} passed, {sum(o['state']=='FAIL' for o in prv)} failed, {len(sk)} skipped"+(' - a skip is not a pass' if sk else ''))
if bad: print('FAILED: '+', '.join(o['id'] for o in bad))
sys.exit(1 if bad or (sk and '--require-private' in sys.argv) else 0)
