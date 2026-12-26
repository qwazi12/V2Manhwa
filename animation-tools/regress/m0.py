"""M0 REGRESSION SUITE: the faults the audit found the studio blind to, each kept as a test with its own clean baseline.
python3 regress/m0.py          exit 1 if any test fails. Draws nothing, renders nothing (one 12-frame grey test clip is encoded for the file check).
Every negative test: (1) the untouched baseline shows no FAIL from the rule, (2) exactly one fault is planted in a copy,
(3) the named rule must FAIL on the copy. A fault that the baseline already shows is never counted as caught.
Every positive test: something that is allowed (a hold, a declared cut, a declared release, someone out of view, a repaired file) must pass."""
import sys,os,json,copy,tempfile,subprocess,shutil; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'plan')]
import timeline as TL, continuity as CN, coverage as CV; from manifest import Manifest,guard,promote,Blocked,sha; from shots34 import SHOTS
BAKE=json.loads((R/'grey3d/bake.json').read_text()); S={s['id']:s for s in SHOTS}; G=TL.ranges(SHOTS); OUT=[]; T=Path(tempfile.mkdtemp())
fails=lambda recs:{(r['rule'],r['shot']) for r in recs if r['verdict']=='FAIL'}
def bake_checks(b,shots=SHOTS): return TL.check_plan(shots,b['fps'])+TL.check_bake(b,shots)+CN.check(b['frames'],shots,b['fps'])
BASE=fails(bake_checks(BAKE))
def report(i,name,ok,detail): OUT.append(dict(id=i,name=name,passed=bool(ok),detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:8}{name}  |  {detail}',flush=True)
def neg(i,name,plant,rule,shots=None):
    """planted fault must produce a new FAIL of `rule`"""
    b=copy.deepcopy(BAKE); sh=copy.deepcopy(shots or SHOTS); plant(b,sh); new=fails(bake_checks(b,sh))-BASE; hit=sorted(x for x in new if x[0]==rule)
    report(i,name,not BASE and hit,f"baseline clean: {not BASE}; new failures: {sorted(new) or 'none'}; wanted {rule}")
def pos(i,name,plant,shots=None):
    """an allowed variation must produce no new FAIL at all"""
    b=copy.deepcopy(BAKE); sh=copy.deepcopy(shots or SHOTS); plant(b,sh); new=fails(bake_checks(b,sh))-BASE
    report(i,name,not BASE and not new,f"baseline clean: {not BASE}; new failures: {sorted(new) or 'none'}; wanted none")
def span(i): a,b=G[i]; return range(a,b)
def shift(F,w,d):
    for j,p in F['J'][w].items():
        if isinstance(p,list) and len(p)==3 and j not in('face','right','up','chestf','chestr','spine','nose'): F['J'][w][j]=[p[0]+d[0],p[1]+d[1],p[2]+d[2]]
print('--- baseline: the untouched sample under the new gates:', 'clean' if not BASE else f'ALREADY FAILS {sorted(BASE)}')
# ================= movement data: negatives
def f(b,s): del b['frames'][400:410]
neg('REG-10','ten frames missing from the movement data',f,'TL-01')
def f(b,s): b['frames'].insert(300,copy.deepcopy(b['frames'][300]))
neg('REG-10b','one frame repeated in the movement data',f,'TL-02')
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
def f(b,s): s[5]['t']=(s[5]['t'][0]+.5,s[5]['t'][1])
neg('REG-10c','the plan leaves a gap between two shots',f,'TL-03')
# ================= movement data: positives (allowed things must not be flagged)
def f(b,s):
    a=list(span('S')); 
    for n in a[8:20]: b['frames'][n]['J']=copy.deepcopy(b['frames'][a[8]]['J'])
    for n in a[20:]: pass
pos('POS-01','a held pose: everyone frozen for twelve frames, then the shot ends on that hold',lambda b,s:[b['frames'][n].__setitem__('J',copy.deepcopy(b['frames'][list(span('S'))[-12]]['J'])) for n in list(span('S'))[-12:]] and None)
def f(b,s):
    for n in span('W'): shift(b['frames'][n],'fifth',(3.0,0,0))
    next(x for x in s if x['id']=='W')['jump']='test: the cut moves to a later moment'
pos('POS-02','a cut to another place or time, declared in the plan',f)
def f(b,s):
    for n in span('W'): b['frames'][n]['J']['hero']['Rhand'][1]+=.6
    next(x for x in s if x['id']=='W')['release']=[('hero','Rhand','test: he shifts his grip to the other hand')]
pos('POS-03','a hold let go on the cut, declared in the plan',f)
def f(b,s):
    for n in span('U'): b['frames'][n]['eye']=[60,2,-40]; b['frames'][n]['look']=[80,2,-80]
pos('POS-04','everyone out of the camera\'s view for a whole shot (hidden is not missing)',f)
def f(b,s):
    for n in span('T'): b['frames'][n]['J'].pop('fifth')
    for n in list(span('U'))+list(span('V'))+list(span('W')): b['frames'][n]['J'].pop('fifth')
    next(x for x in s if x['id']=='T')['exit']=['fifth']
pos('POS-05','someone leaves on a cut, declared in the plan',f)
# ================= delivered file
clip=T/'clip.mp4'; subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=gray:s=64x36:r=24','-frames:v','12','-pix_fmt','yuv420p',str(clip)],check=True)
a=fails(TL.check_video(clip,12)); b=fails(TL.check_video(clip,13)); report('REG-10d','delivered file one frame short of the plan',not a and ('TL-04','all') in b,f'12 frames against a plan of 12: {sorted(a) or "pass"}; against a plan of 13: {sorted(b)}')
report('REG-10e','a file that cannot be read is a FAIL, not a pass',('TL-04','all') in fails(TL.check_video(T/'nothing.mp4',12)),'missing file checked')
rows=[dict(id='a',sec=1.5),dict(id='b',sec=2.0)]; bad=[dict(id='a',sec=1.3),dict(id='b',sec=2.0)]
report('REG-10f','a shot length that is not a whole number of frames',not fails(TL.check_rows(rows)) and fails(TL.check_rows(bad)),f'1.5 s and 2.0 s: pass; 1.3 s: {sorted(fails(TL.check_rows(bad)))}')
# ================= story coverage
P={'004_001','004_005','004_006','005_001','021_005'}; script={'004_001','004_005','004_006','005_001'}; rows=[dict(id='x',panel='005_001'),dict(id='y',panel='NEW')]
c0=fails(CV.coverage(P,script,rows+[dict(id='z',panel='004_001, 004_005'),dict(id='q',panel='004_006')],{'021_005':'credits page, no story content'}))
c1=fails(CV.coverage(P,script,rows,{'021_005':'credits page, no story content'})); c2=fails(CV.coverage(P,script,rows,{'021_005':'credits page, no story content','004_001':'x','004_005':'','004_006':'the same moment as 004_005, shown once'}))
c3=fails(CV.coverage(P,script,rows+[dict(id='z',panel='004_001, 004_005, 004_006, 099_001')],{'021_005':'credits page, no story content'}))
report('REG-17','three narration panels dropped from the plan',not c0 and ('COV-01','all') in c1,f'complete plan: {sorted(c0) or "pass"}; three panels dropped: {sorted(c1)}')
report('REG-17b','a panel left out with no real reason given',{('COV-03','004_001'),('COV-03','004_005')}<=c2 and ('COV-01','all') in c2,f'{sorted(c2)}')
report('REG-17c','a shot staged from a panel that does not exist',('COV-04','099_001') in c3,f'{sorted(c3)}')
# ================= manifest: what may be released
REQ={'bake':['blocking'],'sheet':['sheet'],'film':['timeline','sequence']}
def studio(sheet='PASS',film=('PASS','PASS'),auth=True):
    d=Path(tempfile.mkdtemp(dir=T)); (d/'bake.json').write_text('bake v1'); (d/'s1.png').write_text('sheet one'); (d/'s2.png').write_text('sheet two'); m=Manifest(d/'manifest.json'); m.source('test fixture',auth,by='test')
    m.register('bake','bake','bake.json'); m.record('bake','blocking','PASS',[]); 
    for k in('s1','s2'): m.register(k,'sheet',k+'.png',parents=['bake']); m.record(k,'sheet',sheet if k=='s2' else 'PASS',[dict(rule='SHEET',verdict='FAIL',shot=k,observed='test defect')] if sheet=='FAIL' and k=='s2' else [])
    (d/'film.mp4').write_text('film made of s1 s2'); m.register('film','film','film.mp4',parents=['bake','s1','s2']); m.record('film','timeline',film[0],[]); m.record('film','sequence',film[1],[]); return d,m
def codes(m,ids=('film',)):
    try: guard(m,list(ids),REQ,'release'); return set()
    except Blocked as x: return {(p['code'],p['artifact']) for p in x.problems}
def expect(i,name,got,want): report(i,name,want<=got if want else not got,f"release blocked by: {sorted(got) or 'nothing'}; wanted {sorted(want) or 'nothing'}")
d,m=studio(); expect('POS-06','everything registered, unchanged and passed: release allowed',codes(m),set())
dest=d/'release/film.mp4'; promote(m,'film',REQ,dest); report('POS-06b','a clean film is copied into the release folder and logged',dest.exists() and m.d['releases'],f'{len(m.d["releases"])} release recorded')
d,m=studio(sheet='FAIL'); expect('REG-14','a failed drawing sheet under the film',codes(m),{('FAIL','s2')})
d,m=studio(); (d/'s2.png').unlink(); expect('REG-15','a drawing missing from disk',codes(m),{('MISSING FILE','s2')})
d,m=studio(); (d/'s2.png').write_text('sheet two, touched up'); expect('REG-18','a drawing changed after it was approved',codes(m),{('CHANGED','s2')})
d,m=studio(); (d/'bake.json').write_text('bake v2'); m.register('bake','bake','bake.json'); m.record('bake','blocking','PASS',[])
expect('REG-19','the movement was changed after the drawings and the film were made',codes(m),{('STALE INPUT','s1'),('STALE INPUT','s2'),('STALE INPUT','film')})
d,m=studio(); (d/'s2.png').write_text('sheet two, redrawn'); m.register('s2','sheet','s2.png',parents=['bake']); g=codes(m); expect('REG-20','a redrawn sheet: its old approval and the film built on the old one no longer count',g,{('STALE VERDICT','s2'),('STALE INPUT','film')})
m.record('s2','sheet','PASS',[]); (d/'film.mp4').write_text('film made of s1 and new s2'); m.register('film','film','film.mp4',parents=['bake','s1','s2']); g1=codes(m); m.record('film','timeline','PASS',[]); m.record('film','sequence','PASS',[])
report('POS-07','repair: redrawn sheet re-checked, film rebuilt and re-checked: release allowed again',{('STALE VERDICT','film')}<=g1 and not codes(m),f'after rebuild, before re-check: {sorted(g1)}; after re-check: {sorted(codes(m)) or "nothing"}')
d,m=studio(); m.d['verdicts']=[v for v in m.d['verdicts'] if not (v['artifact']=='film' and v['gate']=='sequence')]; m.save(); expect('REG-21','a required check was never run',codes(m),{('NO VERDICT','film')})
d,m=studio(film=('PASS','NEEDS REVIEW')); g=codes(m); m.waive('film','sequence',by='owner (test)',reason='test: reviewed at speed, the hold is intended'); g2=codes(m)
(d/'film.mp4').write_text('film re-encoded'); m.register('film','film','film.mp4',parents=['bake','s1','s2']); g3=codes(m)
report('REG-22','unclear evidence blocks until a person resolves it, and only for that exact version',('NEEDS REVIEW','film') in g and not g2 and ('STALE VERDICT','film') in g3,f'open: {sorted(g)}; resolved: {sorted(g2) or "nothing"}; after the file changed: {sorted(g3)}')
d,m=studio(sheet='FAIL')
try: m.waive('s2','sheet',by='owner (test)',reason='test'); w=False
except ValueError: w=True
report('REG-22b','a FAIL cannot be waived',w,'waiver refused' if w else 'waiver was accepted')
try: m.record('s1','sheet','LOOKS FINE',[]); w=False
except ValueError: w=True
report('REG-22c','a verdict that is not PASS, FAIL or NEEDS REVIEW is refused',w,'refused' if w else 'accepted')
d,m=studio(auth=False); expect('REG-23','source material with no release permission on record',codes(m),{('NOT AUTHORISED','source')})
d,m=studio(sheet='FAIL'); P=guard(m,['film'],REQ,'draft'); (d/'draft.mp4').write_text('draft'); m.register('draft','film','draft.mp4',parents=['bake','s1','s2'],draft=True); m.record('draft','timeline','PASS',[]); m.record('draft','sequence','PASS',[])
report('REG-24','a draft made from blocked inputs can never be released, whatever its own checks say',P and ('DRAFT','draft') in codes(m,['draft']),f'draft allowed with {len(P)} problem(s) listed; release of it blocked by: {sorted(codes(m,["draft"]))}')
try: guard(m,['film'],REQ,None); w=False
except SystemExit as x: w='--release' in str(x)
report('REG-24b','assembly that does not say release or draft is refused',w,'refused' if w else 'ran')
# ================= the real tools call the guard
env=dict(os.environ); film=R/'film/film-silent.mp4'; h0=sha(film) if film.exists() else None
def run(cmd,cwd): p=subprocess.run([sys.executable,*cmd],cwd=cwd,capture_output=True,text=True,env=env); return p.returncode,(p.stdout+p.stderr)
if (R/'film/manifest.json').exists():
    c,o=run(['comp.py','--release'],R/'film'); report('REG-14r','film/comp.py --release on the real sample (it has failed sheets)',c!=0 and 'BLOCKED' in o and (h0 is None or sha(film)==h0),f"exit {c}; {'BLOCKED' if 'BLOCKED' in o else o.strip()[-120:]}; delivered film untouched: {h0 is None or sha(film)==h0}")
    c,o=run(['comp.py'],R/'film'); report('REG-24r','film/comp.py with neither --release nor --draft',c!=0 and '--release' in o,f'exit {c}')
else: report('REG-14r','film/comp.py --release on the real sample',False,'no film/manifest.json: run studio/check.py bake and sheets first')
if env.get('MANHWA_PROJECT'):
    c,o=run(['chapter.py','comp',str(T/'x.mp4'),'--release'],R/'film'); report('REG-15r','film/chapter.py comp --release on last night\'s unregistered sheets',c!=0 and 'BLOCKED' in o and not (T/'x.mp4').exists(),f"exit {c}; {'BLOCKED' if 'BLOCKED' in o else o.strip()[-120:]}; nothing written: {not (T/'x.mp4').exists()}")
    code="import sys,chapter as C\ns=dict(C.SH['3D']); C.CREF['ancestor']=[C.O/'nope.jpg']\ntry: C.prompt(s,1); print('REQUEST BUILT')\nexcept SystemExit as x: print(str(x)[:60])"
    c,o=run(['-c',code],R/'film'); report('REG-16','a drawing request with the character reference missing',o.strip().startswith('BLOCKED'),o.strip()[-70:])
else: print('skipped REG-15r, REG-16: MANHWA_PROJECT is not set'); OUT.append(dict(id='REG-15r/16',name='real chapter tools',passed=False,detail='not run: MANHWA_PROJECT not set'))
shutil.rmtree(T,ignore_errors=True); bad=[o for o in OUT if not o['passed']]
if len(sys.argv)>1: json.dump(OUT,open(sys.argv[1],'w'),indent=1)
print(f"\nM0 SUITE: {len(OUT)-len(bad)} of {len(OUT)} passed"+('' if not bad else ' | FAILED: '+', '.join(o['id'] for o in bad))); sys.exit(1 if bad else 0)
