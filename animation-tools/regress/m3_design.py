"""M3 DESIGN SUITE (track C): the design-set provenance checker, design/provenance.py, rules dsn-1.
python3 regress/m3_design.py [OUT.json]      exit 1 if any test fails. Needs only this repository, numpy and cv2: no settings, no network.

Every rule has a test in which a good made-up set passes it, and negative controls in which one exact fault is planted in a copy of
that set and the rule must then FAIL (or say NEEDS REVIEW where the rule says so). Each negative control also states which other
rules moved, so a fault that trips the wrong rule shows.

THE FIXTURES ARE MADE UP. Two mannequins of plain shapes (mannequin-a, mannequin-b) are drawn with cv2 when the suite runs, into a
temporary folder that is removed at the end. They are marked "fixture": true. They are nobody's design and no real character's
proportions. No picture is stored in the repository. In the approval tests and one command-line test the fixture mark is taken off
a copy, in the temporary folder only, to show that the mark alone is what keeps a made-up set from passing."""
import sys,json,copy,math,shutil,tempfile,subprocess,hashlib,numpy as np,cv2; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'design'),str(R/'gates')]; DEST=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
import provenance as PV, rigcontract as RC
T=Path(tempfile.mkdtemp()); OUT=[]; N=[0]
def report(i,name,ok,detail): detail=detail if len(detail)<=420 else detail[:417]+'...'; OUT.append(dict(id=i,name=name,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:9}{name}  |  {detail}',flush=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest(); load=lambda p:json.loads(Path(p).read_text()); save=lambda p,o:Path(p).write_text(json.dumps(o,indent=1)+'\n')
def png(p,img): ok,b=cv2.imencode('.png',img); assert ok; Path(p).write_bytes(b.tobytes())
INK=(60,60,60); MARK=(130,130,130)

# ---- two made-up mannequins. Fractions are of figure height, from the top of the head
SPEC_A=dict(canvas=(360,800),top=60,sole=740,half=60,head=70,chin=.13,shoulder=.18,hip=.50,knee=.74,ankle=.95,elbow=.36,wrist=.50,scale=1.70)      # long legs
SPEC_B=dict(canvas=(360,800),top=140,sole=740,half=70,head=110,chin=.20,shoulder=.27,hip=.58,knee=.80,ankle=.96,elbow=.44,wrist=.60,scale=1.20)    # big head, short legs
def rows(spec,grow=1.0):
    h=int(round((spec['sole']-spec['top'])*grow)); top=spec['sole']-h; L={k:int(round(top+spec[k]*h)) for k in('chin','shoulder','hip','knee','ankle','elbow','wrist')}; L.update(head_top=top,sole=spec['sole']); return L
def figure(view,spec,grow=1.0,arms=True):
    """one mannequin view of plain shapes on white -> (picture, landmarks). grow makes the figure taller from the same ground line"""
    W,H=spec['canvas']; img=np.full((H,W,3),255,np.uint8); L=rows(spec,grow); cx=W//2; half={'front':spec['half'],'back':spec['half'],'side':spec['half']//2,'threequarter':int(spec['half']*.8)}[view]; hw=spec['head']//2
    cv2.ellipse(img,(cx,(L['head_top']+L['chin'])//2),(hw,(L['chin']-L['head_top'])//2),0,0,360,INK,-1); cv2.line(img,(cx-3,L['head_top']),(cx+3,L['head_top']),INK,1)
    cv2.rectangle(img,(cx-hw//3,L['chin']-3),(cx+hw//3,L['shoulder']),INK,-1); cv2.rectangle(img,(cx-half,L['shoulder']),(cx+half,L['hip']),INK,-1); lw=max(10,half//2-4)
    for s in ((0,) if view=='side' else (-1,1)):
        xc=cx+s*(half//2); cv2.rectangle(img,(xc-lw//2,L['hip']),(xc+lw//2,L['ankle']),INK,-1); cv2.rectangle(img,(xc-lw//2-4,L['ankle']),(xc+lw//2+(24 if view=='side' else 4),L['sole']),INK,-1); cv2.line(img,(xc-lw//2,L['knee']),(xc+lw//2,L['knee']),MARK,2)
    if view=='back': cv2.rectangle(img,(cx-10,L['shoulder']+20),(cx+10,L['hip']-20),MARK,-1)
    if view=='threequarter': cv2.line(img,(cx+half//3,L['shoulder']+10),(cx+half//3,L['hip']-10),MARK,3)
    lm={k:L[k] for k in('head_top','chin','shoulder','hip','knee','ankle','sole')}
    if view!='side':
        for s,sd in ((1,'L'),(-1,'R')):
            P=[(cx+s*half,L['shoulder']+4),(cx+s*(half+26),L['elbow']),(cx+s*(half+40),L['wrist'])]; cv2.line(img,P[0],P[1],INK,12); cv2.line(img,P[1],P[2],INK,12)
            if view=='front' and arms: lm.update({sd+'shoulder':list(P[0]),sd+'elbow':list(P[1]),sd+'wrist':list(P[2])})
    return img,lm
def face(mood):
    img=np.full((240,240,3),255,np.uint8); cv2.circle(img,(120,120),90,INK,6); t=14 if mood=='angry' else 0
    for s in (-1,1): cv2.circle(img,(120+s*34,105),8,INK,-1); cv2.line(img,(120+s*50,80-t),(120+s*18,80+t),INK,4)
    cv2.line(img,(90,165),(150,165),INK,4); return img
def staff(): img=np.full((420,120,3),255,np.uint8); cv2.rectangle(img,(54,20),(66,400),MARK,-1); cv2.rectangle(img,(48,20),(72,40),INK,-1); return img
def panel(seed): img=np.full((840,600,3),255,np.uint8); r=np.random.default_rng(seed); [cv2.rectangle(img,(int(x),int(y)),(int(x)+60,int(y)+90),tuple(int(c) for c in r.integers(40,200,3)),-1) for x,y in zip(r.integers(0,540,12),r.integers(0,750,12))]; return img
VIEWS=('front','side','back','threequarter')
def lengths(lm,scale):
    """the test's own arithmetic for what a sheet should say, in metres"""
    k=scale/(lm['sole']-lm['head_top']); d=lambda a,b:math.dist(lm[a],lm[b])*k; rest={}
    for s in 'LR': rest.update({s+'thigh':round((lm['knee']-lm['hip'])*k,4),s+'shin':round((lm['ankle']-lm['knee'])*k,4),s+'upper':round(d(s+'shoulder',s+'elbow'),4),s+'fore':round(d(s+'elbow',s+'wrist'),4)})
    return rest
class Fx:
    """a folder holding one design set, its pictures, its model sheet and its panels"""
    def __init__(s,d,subject=None): s.dir=Path(d); s.set=s.dir/'set.json'; s.sheet=s.dir/'sheet.json'; s.panels=s.dir/'panels'; s.subject=subject
    def file(s,i): return s.dir/next(a['file'] for a in load(s.set)['assets'] if a['id']==i)
def approve(S): S['approval']=dict(assets=[dict(asset=a['id'],sha256=a['sha256']) for a in S['assets']],set_sha256=PV.digest(S),by='owner (made up for the test)'); return S
def settle(c,S,sheet=True):
    """after a planted change that is NOT the fault under test: declare the files as they now are, bind the sheet to them, approve again"""
    for a in S['assets']:
        f=c.dir/a['file']
        if f.is_file(): a['sha256']=sha(f); im=cv2.imread(str(f),cv2.IMREAD_UNCHANGED); a['size']=[int(im.shape[1]),int(im.shape[0])] if im is not None else a['size']
    if sheet and c.sheet.exists(): sh=load(c.sheet); by={a['id']:a['sha256'] for a in S['assets']}; [p.update(sha256=by[p['asset']]) for p in sh.get('parents',[]) if p.get('asset') in by]; save(c.sheet,sh)
    save(c.set,approve(S)); return S
def build(tag,subject,spec):
    c=Fx(T/tag,subject); c.panels.mkdir(parents=True); PN={}
    for n in (1,2): png(c.panels/f'fixture-panel-0{n}.png',panel(n)); PN[n]=sha(c.panels/f'fixture-panel-0{n}.png')
    src=lambda n,r:[dict(panel=f'fixture-panel-0{n}',sha256=PN[n],region=r)]; A=[]; LM={}
    for k,v in enumerate(VIEWS):
        img,lm=figure(v,spec); png(c.dir/f'{subject}-{v}.png',img); LM[v]=lm
        A.append(dict(id=v,role='turnaround-'+v,file=f'{subject}-{v}.png',sha256='',size=[0,0],sources=src(1+k%2,[40+10*k,60,300,700]),landmarks=lm))
    for mood in ('neutral','angry'): png(c.dir/f'{subject}-{mood}.png',face(mood)); A.append(dict(id=mood,role='expression:'+mood,file=f'{subject}-{mood}.png',sha256='',size=[0,0],sources=src(2,[100,100,200,200])))
    png(c.dir/f'{subject}-staff.png',staff()); A.append(dict(id='staff',role='prop:staff',file=f'{subject}-staff.png',sha256='',size=[0,0],sources=src(1,[400,300,120,420]),attaches=dict(subject=subject,joint='Rhand')))
    S=dict(format='design-set-1',id=subject+'-set',version=1,subject=subject,kind='character',level=1,fixture=True,scale=spec['scale'],note='MADE UP for the test suite: a mannequin of plain shapes, nobody\'s design',assets=A)
    save(c.sheet,dict(format='model-sheet-1',id=subject+'-sheet',version=1,character=subject,skeleton='humanoid',unit='m',scale=1.0,tol=.03,rest=lengths(LM['front'],spec['scale']),stretch=[],fixture=True,parents=[dict(asset='front',sha256=''),dict(asset='side',sha256='')]))
    settle(c,S); return c
def clone(c): N[0]+=1; d=T/f'case-{N[0]:03d}'; shutil.copytree(c.dir,d); return Fx(d,c.subject)
def run(c,sheet=True,panels=True,**kw): return PV.check(c.set,[c.sheet] if sheet else [],c.panels if panels else None,**kw)
rv=lambda F,rule:PV.verdict([f for f in F if f['rule']==rule])
allv=lambda F:{r:rv(F,r) for r in PV.RULE_IDS}
def first(F,rule,v=None): return next((f"{f['shot']}: {f['observed']}" for f in F if f['rule']==rule and (f['verdict']==v if v else f['verdict']!='PASS')),'no such finding')
cut=lambda t,n=240:t if len(t)<=n else t[:n-3]+'...'
A=build('mannequin-a','mannequin-a',SPEC_A); B=build('mannequin-b','mannequin-b',SPEC_B)
FA=run(A); BASE=allv(FA); print('--- baseline, the good made-up set mannequin-a with its sheet and its panels:',', '.join(f'{r} {v}' for r,v in BASE.items()))
def pos(i,name,rule): report(i,name,BASE[rule]=='PASS',f"{rule}: {BASE[rule]}. {first(FA,rule,'PASS')}")
def neg(i,name,rule,want,plant,base=A,sheet=True,panels=True,only=None,says=None):
    """plant one fault in a copy of the good set; the rule must give `want`. only: the exact set of rules allowed to move; says: words the finding must carry"""
    c=clone(base); S=load(c.set); plant(c,S); F=run(c,sheet,panels); V=allv(F); moved=sorted(r for r in V if V[r]!=BASE[r]); txt=first(F,rule,want)
    ok=BASE[rule]=='PASS' and V[rule]==want and (only is None or moved==sorted(only)) and (says is None or says in txt)
    report(i,name,ok,f"good set {rule} {BASE[rule]}; with the fault {V[rule]} (wanted {want}); rules that moved: {', '.join(moved) or 'none'}; {cut(txt)}")
asset=lambda S,i:next(a for a in S['assets'] if a['id']==i)
def write(c,S): save(c.set,S)

# ================= general
report('GEN-01','the rule version is a module constant',PV.RULES=='dsn-1',f"RULES={PV.RULES!r}")
shape=all(set(f)=={'rule','verdict','shot','frames','expected','observed'} and f['verdict'] in('PASS','FAIL','NEEDS REVIEW') and f['frames']==[0,0] and f['rule'] in PV.RULE_IDS and f['expected'] and f['observed'] for f in FA)
report('GEN-02','every finding has rule, verdict, shot, frames [0,0], expected and observed, and every rule reports',shape and {f['rule'] for f in FA}==set(PV.RULE_IDS),f"{len(FA)} findings over {len({f['rule'] for f in FA})} rules")
report('GEN-03','no findings at all is not a pass',PV.verdict([])=='NEEDS REVIEW' and PV.verdict([dict(verdict='PASS')])=='PASS' and PV.verdict([dict(verdict='PASS'),dict(verdict='FAIL'),dict(verdict='NEEDS REVIEW')])=='FAIL',f"empty: {PV.verdict([])}")
try: PV.check(A.set,tol=.2); loose='accepted'
except ValueError as x: loose=f'refused ({x})'
report('GEN-04','a caller cannot loosen the tolerance past the limit',loose.startswith('refused'),f"tol 0.2: {loose}")

def damage(n,seed=7):
    """random damage to the set and the sheet: a field removed or given a value of the wrong kind. Returns (runs, crashes, passes, findings of the wrong shape)"""
    import random; rnd=random.Random(seed); junk=[None,True,False,0,-1,1.5,float('nan'),'',' ','x','../x',[],{},[1],[[1,2]],{'a':1},'turnaround-front','0'*64,10**9,[0,0,0,0],'a'*100]; c=clone(A); S0=load(c.set); H0=load(c.sheet); crash=passed=odd=0
    def walk(o,pre=()): return [pre]*bool(pre)+[q for k,v in (o.items() if isinstance(o,dict) else enumerate(o) if isinstance(o,list) else ()) for q in walk(v,pre+(k,))]
    for _ in range(n):
        S=copy.deepcopy(S0); H=copy.deepcopy(H0); o=rnd.choice([S,S,H]); path=rnd.choice(walk(o))
        for k in path[:-1]: o=o[k]
        if rnd.random()<.25: o.pop(path[-1])
        else: o[path[-1]]=rnd.choice(junk)
        c.set.write_text(json.dumps(S)); c.sheet.write_text(json.dumps(H))
        try: F=PV.check(c.set,[c.sheet],c.panels if rnd.random()<.7 else None)
        except Exception: crash+=1; continue
        passed+=PV.verdict(F)=='PASS'; odd+=not({f['rule'] for f in F}==set(PV.RULE_IDS) and all(set(f)=={'rule','verdict','shot','frames','expected','observed'} for f in F))
    return n,crash,passed,odd
dm=damage(400); report('GEN-05','400 random damages to the set and the sheet (a field removed, or given a value of the wrong kind): the checker never stops with an error, every rule still reports, and nothing passes',dm[1:]==(0,0,0),f"{dm[0]} runs; stopped with an error: {dm[1]}; whole set PASS: {dm[2]}; findings of the wrong shape: {dm[3]}")

# ================= DSN-01 the set file is well formed
pos('D01-P','the good made-up set is well formed','DSN-01')
def f(c,S): S.pop('version'); write(c,S)
neg('D01-N1','a required field is missing (no version)','DSN-01','FAIL',f,says='version')
def f(c,S): asset(S,'side')['role']='turnaround-left'; write(c,S)
neg('D01-N2','a role that is not known','DSN-01','FAIL',f,says='not known')
def f(c,S): asset(S,'angry')['id']='neutral'; write(c,S)
neg('D01-N3','two assets with the same id','DSN-01','FAIL',f,says='2 times')
def f(c,S): c.set.write_text('{"format": "design-set-1", ')
neg('D01-N4','a set file that is not JSON','DSN-01','FAIL',f)
def f(c,S): asset(S,'front')['file']='../'+asset(S,'front')['file']; write(c,S)
neg('D01-N5','an asset file path that leaves the folder of the set','DSN-01','FAIL',f,says='outside')
def f(c,S): l=asset(S,'front')['landmarks']; l['hip'],l['knee']=l['knee'],l['hip']; write(c,S)
neg('D01-N6','landmarks out of order down the body (knee above hip)','DSN-01','FAIL',f,says='in order')
def f(c,S): a=asset(S,'back'); a.pop('sources'); a['infered']=True; a['reason']='the source never shows the back'; write(c,S)
neg('D01-N7','a misspelt field (infered) is refused, not ignored','DSN-01','FAIL',f,says='infered')
def f(c,S): S.pop('fixture'); write(c,S)
neg('D01-N8','a set that does not say whether it is a fixture','DSN-01','FAIL',f,says='fixture')
def f(c,S): S.pop('scale'); write(c,S)
neg('D01-N9','a character with no scale (metres per figure height)','DSN-01','FAIL',f,says='scale')
F_=run((lambda c:(c.set.write_text('[]'),c)[1])(clone(A))); report('D01-N10','when the set file is malformed no other rule is passed on its contents',rv(F_,'DSN-01')=='FAIL' and all(rv(F_,r)=='NEEDS REVIEW' for r in PV.RULE_IDS[1:]),', '.join(f'{r} {v}' for r,v in allv(F_).items()))

# ================= DSN-02 the files are the declared files
pos('D02-P','every asset file of the good set is there, is a picture, and has its declared size and SHA-256','DSN-02')
def f(c,S): p=c.file('threequarter'); im=cv2.imread(str(p),cv2.IMREAD_UNCHANGED); im[5,5,0]=254; png(p,im)
neg('D02-N1','ONE CHANGED PIXEL in a picture (value 255 to 254, a view no sheet is made from)','DSN-02','FAIL',f,only=['DSN-02','DSN-07'],says='not the file that was declared')
def f(c,S): c.file('angry').unlink()
neg('D02-N2','an asset file is missing','DSN-02','FAIL',f,says='not there')
def f(c,S): p=c.file('angry'); p.write_bytes(b'this is not a picture'); asset(S,'angry')['sha256']=sha(p); write(c,approve(S))
neg('D02-N3','a file that is not a picture, with its SHA-256 declared correctly','DSN-02','FAIL',f,only=['DSN-02'],says='cannot be read as a picture')
def f(c,S): asset(S,'neutral')['size']=[241,240]; write(c,approve(S))
neg('D02-N4','the declared size is one pixel wider than the picture','DSN-02','FAIL',f,only=['DSN-02'],says='240 by 240')

# ================= DSN-03 where each picture comes from
pos('D03-P','every asset cites a panel region; the panel files are at hand with the cited SHA-256 and hold the regions','DSN-03')
F_=run(A,panels=False); report('D03-N1','with no panels folder the citations are not checked: NEEDS REVIEW, never PASS',rv(F_,'DSN-03')=='NEEDS REVIEW' and sum(f['rule']=='DSN-03' and f['verdict']=='PASS' for f in F_)==0,f"DSN-03 {rv(F_,'DSN-03')}; {first(F_,'DSN-03')}")
def f(c,S): a=asset(S,'back'); a.pop('sources'); a['inferred']=True; a['reason']='the source never shows the back; drawn to match the front'; write(c,approve(S))
neg('D03-N2','a view marked inferred, with its reason: for a person, never PASS','DSN-03','NEEDS REVIEW',f,only=['DSN-03'],says='inferred')
def f(c,S): asset(S,'back').pop('sources'); write(c,approve(S))
neg('D03-N3','an asset with no source and no inferred mark','DSN-03','FAIL',f,only=['DSN-03'],says='cites no source')
def f(c,S): p=c.panels/'fixture-panel-01.png'; im=cv2.imread(str(p)); im[0,0,0]^=1; png(p,im)
neg('D03-N4','the panel file was changed after it was cited (one pixel)','DSN-03','FAIL',f,only=['DSN-03'],says='not the one cited')
def f(c,S): asset(S,'front')['sources'][0]['region']=[400,60,300,700]; write(c,approve(S))
neg('D03-N5','a cited region that reaches past the edge of the panel (to 700 on a panel 600 wide)','DSN-03','FAIL',f,only=['DSN-03'],says='only 600 by 840')
def f(c,S): (c.panels/'fixture-panel-02.png').unlink()
neg('D03-N6','a cited panel that is not in the panels folder: not checked, NEEDS REVIEW','DSN-03','NEEDS REVIEW',f,only=['DSN-03'],says='not checked')
def f(c,S): a=asset(S,'back'); a.pop('sources'); a['inferred']=True; a['reason']='  '; write(c,approve(S))
neg('D03-N7','inferred with no reason given','DSN-03','FAIL',f,only=['DSN-03'],says='no reason')
def f(c,S): asset(S,'back')['sources'][0]['sha256']='a'*64; write(c,approve(S))
neg('D03-N10','one panel id cited with two different SHA-256 values','DSN-03','FAIL',f,only=['DSN-03'],says='2 different SHA-256 values')
F_=PV.check(A.set,[A.sheet],A.dir/'no-such-folder'); report('D03-N9','a panels folder that is not there: not checked, NEEDS REVIEW',rv(F_,'DSN-03')=='NEEDS REVIEW' and 'is not a folder' in first(F_,'DSN-03'),f"DSN-03 {rv(F_,'DSN-03')}; {cut(first(F_,'DSN-03'))}")
def f(c,S): asset(S,'side')['inferred']=True; asset(S,'side')['reason']='the boots are newly designed; the rest is from the panel'; write(c,approve(S))
neg('D03-N8','a view that is partly sourced and partly newly designed stays a finding for a person','DSN-03','NEEDS REVIEW',f,only=['DSN-03'],says='in part')

# ================= DSN-04 the set is complete
pos('D04-P','the good set has four views, a neutral expression, and its prop says what it attaches to','DSN-04')
def drop(i):
    def f(c,S): S['assets']=[a for a in S['assets'] if a['id']!=i]; write(c,approve(S))
    return f
neg('D04-N1','the back view is missing','DSN-04','FAIL',drop('back'),only=['DSN-04'],says='no back view')
neg('D04-N2','there is no neutral expression (only an angry one)','DSN-04','FAIL',drop('neutral'),only=['DSN-04'],says='no neutral expression')
def f(c,S): asset(S,'staff').pop('attaches'); write(c,approve(S))
neg('D04-N3','a prop asset that does not say what it attaches to','DSN-04','FAIL',f,only=['DSN-04'],says='does not say what it attaches to')
def f(c,S): asset(S,'staff')['attaches']['subject']='someone-else'; write(c,approve(S))
neg('D04-N4','a character\'s prop that attaches to a different subject','DSN-04','FAIL',f,only=['DSN-04'],says='someone-else')
def f(c,S): a=asset(S,'threequarter'); a['role']='turnaround-front'; a['id']='front2'; write(c,approve(S))
neg('D04-N5','two assets claim the front view (and none the three-quarter view)','DSN-04','FAIL',f,says='2 assets claim the front view')
def propset(mut=None):
    c=clone(A); S=load(c.set); st=asset(S,'staff'); st.pop('attaches'); P=dict(format='design-set-1',id='fixture-staff-set',version=1,subject='fixture-staff',kind='prop',level=1,fixture=True,attaches=dict(subject='mannequin-a',joint='Rhand'),note='MADE UP for the test suite',assets=[st])
    if mut: mut(P)
    save(c.set,approve(P)); return PV.check(c.set,[],c.panels)
F_=propset(); report('D04-P2','a made-up prop set with one view that says what it attaches to is complete',rv(F_,'DSN-04')=='PASS' and rv(F_,'DSN-01')=='PASS',f"DSN-04 {rv(F_,'DSN-04')}: {first(F_,'DSN-04','PASS')}")
F2=propset(lambda P:P.pop('attaches')); report('D04-N6','the same prop set without what it attaches to',rv(F_,'DSN-04')=='PASS' and rv(F2,'DSN-04')=='FAIL',f"with: {rv(F_,'DSN-04')}; without: {rv(F2,'DSN-04')}; {first(F2,'DSN-04')}")
F2=propset(lambda P:P['assets'][0].update(role='expression:neutral')); report('D04-N7','a prop set with no view of the prop',rv(F2,'DSN-04')=='FAIL',f"{rv(F2,'DSN-04')}; {first(F2,'DSN-04')}")
F2=propset(lambda P:P['attaches'].update(joint='tail')); report('D04-N8','a prop attached to a joint the rig does not have is refused',rv(F2,'DSN-01')=='FAIL',f"DSN-01 {rv(F2,'DSN-01')}; {first(F2,'DSN-01')}")
report('D04-N9','a single-view prop is never passed on consistency or size: nothing was measured against anything',rv(F_,'DSN-05')=='NEEDS REVIEW' and rv(F_,'DSN-06')=='NEEDS REVIEW',f"DSN-05 {rv(F_,'DSN-05')}, DSN-06 {rv(F_,'DSN-06')}")

# ================= DSN-05 the views agree, measured from the pixels
pos('D05-P','the four views of the good set agree when measured from the pixels','DSN-05')
def redraw(view,grow,keep_landmarks=False,spec=SPEC_A):
    def f(c,S):
        img,lm=figure(view,spec,grow); png(c.file(view),img)
        if not keep_landmarks: asset(S,view)['landmarks']=lm
        settle(c,S)
    return f
neg('D05-N1','THE SIDE VIEW DRAWN 6 PERCENT TALLER, its own landmarks moved with it, hashes, sheet and approval all redone','DSN-05','FAIL',redraw('side',1.06),only=['DSN-05'],says='6.0 percent taller')
c=clone(A); S=load(c.set); redraw('side',1.01)(c,S); F_=run(c); report('D05-P2','the same view drawn 1 percent taller is inside the 2 percent limit',rv(F_,'DSN-05')=='PASS',f"DSN-05 {rv(F_,'DSN-05')}: {first(F_,'DSN-05','PASS')}")
c=clone(A); S=load(c.set); redraw('side',1.06)(c,S); F_=PV.check(c.set,[c.sheet],c.panels,tol=.05); report('D05-N1b','the same 6 percent fails at the loosest tolerance a caller may ask for (5 percent)',rv(F_,'DSN-05')=='FAIL',f"DSN-05 at tol 0.05: {rv(F_,'DSN-05')}")
def f(c,S):
    for v in VIEWS: img,_=figure(v,SPEC_A,.94); png(c.file(v),img)
    settle(c,S)
neg('D05-N2','all four views redrawn 6 percent shorter while the declared landmarks stay: the declared numbers agree with each other, the pixels do not agree with them (and the sheet no longer follows from the pixels)','DSN-05','FAIL',f,only=['DSN-05','DSN-06'],says='head_top is declared')
def f(c,S): p=c.file('back'); im=cv2.imread(str(p)); png(p,cv2.copyMakeBorder(im,0,0,0,40,cv2.BORDER_CONSTANT,value=(255,255,255))); settle(c,S)
neg('D05-N3','one view on a canvas 40 pixels wider','DSN-05','FAIL',f,only=['DSN-05'],says='400 by 800')
def f(c,S): asset(S,'back')['landmarks']['knee']+=34; settle(c,S)
neg('D05-N4','the knee declared 5 percent of figure height lower in one view only (the sheet names front and side, so only this rule can see it)','DSN-05','FAIL',f,only=['DSN-05'],says='knee is declared')
def f(c,S): p=c.file('side'); im=cv2.imread(str(p)); M_=np.float32([[1,0,0],[0,1,-30]]); png(p,cv2.warpAffine(im,M_,(im.shape[1],im.shape[0]),borderValue=(255,255,255))); l=asset(S,'side')['landmarks']; [l.update({k:l[k]-30}) for k in list(l)]; settle(c,S)
neg('D05-N5','one view standing 30 pixels above the shared ground line (same height, landmarks moved with it)','DSN-05','FAIL',f,only=['DSN-05'],says='ground line')
def f(c,S): p=c.file('side'); im=cv2.imread(str(p)); im[0:40,0:40]=(0,0,200); png(p,im); settle(c,S)
neg('D05-N6','a picture whose corners are not one colour: the background is not known, so the view is not measured (nor can the sheet take a length from it)','DSN-05','NEEDS REVIEW',f,only=['DSN-05','DSN-06'],says='background is not known')
def f(c,S): asset(S,'front')['landmarks']['Lwrist'][0]+=40; settle(c,S)
neg('D05-N7','an arm point 40 pixels off the drawn arm (the sheet, made from the true point, then no longer follows either)','DSN-05','FAIL',f,only=['DSN-05','DSN-06'],says='not on the drawn figure')
def f(c,S): p=c.file('back'); im=cv2.imread(str(p)); cv2.line(im,(20,780),(120,780),INK,2); png(p,im); settle(c,S)
neg('D05-N8','a stray mark under the feet counts as figure: the view no longer measures like the others','DSN-05','FAIL',f,only=['DSN-05'],says='pixels tall')

# ================= DSN-06 the sheet's numbers come from these pictures
pos('D06-P','the good set\'s own sheet names its views as parents and its eight bone lengths follow from the landmarks','DSN-06')
def sheet(mut):
    def f(c,S): sh=load(c.sheet); mut(sh); save(c.sheet,sh)
    return f
neg('D06-N1','A SHEET WHOSE THIGH IS 10 PERCENT LONGER than the landmarks give','DSN-06','FAIL',sheet(lambda sh:sh['rest'].update(Lthigh=round(sh['rest']['Lthigh']*1.10,4))),only=['DSN-06'],says='1.10 times')
c=clone(A); sheet(lambda sh:sh['rest'].update(Lthigh=round(sh['rest']['Lthigh']*1.02,4)))(c,None); F_=run(c); report('D06-P2','a thigh 2 percent longer is inside the sheet\'s own 3 percent',rv(F_,'DSN-06')=='PASS',f"DSN-06 {rv(F_,'DSN-06')}")
neg('D06-N2','A SHEET WITH NO PARENTS: numbers with no picture behind them','DSN-06','FAIL',sheet(lambda sh:sh.pop('parents')),only=['DSN-06'],says='no "parents"')
neg('D06-N3','a parent whose SHA-256 is not the picture on disk','DSN-06','FAIL',sheet(lambda sh:sh['parents'][0].update(sha256='0'*64)),only=['DSN-06'],says='the picture on disk is')
neg('D06-N4','a parent that is an expression, not a turnaround view','DSN-06','FAIL',sheet(lambda sh:sh['parents'].append(dict(asset='neutral',sha256=sha(A.file('neutral'))))),only=['DSN-06'],says='turnaround views')
neg('D06-N5','a parent that is not an asset of this set','DSN-06','FAIL',sheet(lambda sh:sh['parents'].append(dict(asset='top',sha256='1'*64))),only=['DSN-06'],says='not an asset of this design set')
def f(c,S): l=asset(S,'front')['landmarks']; [l.pop(k) for k in PV.ARM]; settle(c,S)
neg('D06-N6','no arm points on the front view: the arms cannot be checked, which is NEEDS REVIEW and not a pass','DSN-06','NEEDS REVIEW',f,only=['DSN-06'],says='Lfore, Lupper, Rfore, Rupper could not be checked')
F_=run(A,sheet=False); report('D06-N7','no model sheet given: nothing is shown to come from the pictures',rv(F_,'DSN-06')=='NEEDS REVIEW',f"DSN-06 {rv(F_,'DSN-06')}; {first(F_,'DSN-06')}")
neg('D06-N8','a forearm 10 percent shorter than the arm points give','DSN-06','FAIL',sheet(lambda sh:sh['rest'].update(Rfore=round(sh['rest']['Rfore']*.90,4))),only=['DSN-06'],says='Rfore')
neg('D06-N9','a sheet that is not marked a fixture bound to made-up pictures','DSN-06','FAIL',sheet(lambda sh:sh.update(fixture=False)),only=['DSN-06'],says='disagree')
neg('D06-N10','a sheet missing a bone (the existing sheet rules, gates/rigcontract.py)','DSN-06','FAIL',sheet(lambda sh:sh['rest'].pop('Rshin')),only=['DSN-06'],says='no rest length for Rshin')
def f(c,S): img,_=figure('front',SPEC_A,.94); png(c.file('front'),img); settle(c,S)
neg('D06-N13','the front view redrawn 6 percent shorter with its landmarks left as declared: the lengths are taken against the figure height measured from the pixels, so the sheet no longer follows','DSN-06','FAIL',f,only=['DSN-05','DSN-06'],says='measured from the pixels of view front')
c=clone(A); shutil.copy(c.sheet,c.dir/'sheet-copy.json'); F_=PV.check(c.set,[c.sheet,c.dir/'sheet-copy.json'],c.panels); report('D06-N14','two model sheets given for one character',rv(F_,'DSN-06')=='FAIL' and 'one character, one sheet' in first(F_,'DSN-06','FAIL'),f"DSN-06 {rv(F_,'DSN-06')}; {first(F_,'DSN-06','FAIL')}")
F_=PV.check(A.set,A.sheet,A.panels); report('D06-P4','one sheet may be given as a single path',allv(F_)==BASE,f"DSN-06 {rv(F_,'DSN-06')}")
def f(c,S): S['scale']=1.87; settle(c,S)
neg('D06-N11','the set\'s scale raised from 1.70 to 1.87 m: every bone of the sheet is then 9 percent short of the pictures','DSN-06','FAIL',f,only=['DSN-06'],says='0.91 times')
def f(c,S): sh=load(c.sheet); sh['unit']='cm'; sh['rest']={b:round(v*100,2) for b,v in sh['rest'].items()}; save(c.sheet,sh)
c=clone(A); f(c,None); F_=run(c); report('D06-P3','the same sheet written in centimetres still follows (units are converted)',rv(F_,'DSN-06')=='PASS',f"DSN-06 {rv(F_,'DSN-06')}")
c=clone(A); sh=load(c.sheet); sh['unit']='cm'; save(c.sheet,sh); F_=run(c); report('D06-N12','the unit changed to centimetres with the numbers left as they were',rv(F_,'DSN-06')=='FAIL',f"DSN-06 {rv(F_,'DSN-06')}; {first(F_,'DSN-06','FAIL')}")
sp=RC.sheet_problems(load(A.sheet)); ex=RC.extract([A.sheet]); report('D06-C1','the existing rig contract tool still reads a sheet that carries parents, and copies its numbers unchanged',sp==[] and ex['characters']['mannequin-a']['rest']==load(A.sheet)['rest'],f"sheet problems: {sp or 'none'}; contract made for: {', '.join(ex['characters'])}")
# two made-up characters of different proportions
FB=run(B); own=rv(FA,'DSN-06'),rv(FB,'DSN-06'); report('X-01','TWO MADE-UP CHARACTERS of different proportions each pass with their own sheet',own==('PASS','PASS') and allv(FB)==BASE,f"mannequin-a {own[0]}, mannequin-b {own[1]}; a thigh {load(A.sheet)['rest']['Lthigh']} m against {load(B.sheet)['rest']['Lthigh']} m")
xa=PV.check(A.set,[B.sheet],A.panels); xb=PV.check(B.set,[A.sheet],B.panels); report('X-02','each fails with the other\'s sheet as it stands (it is for another character)',rv(xa,'DSN-06')=='FAIL' and rv(xb,'DSN-06')=='FAIL',f"a with b's sheet: {rv(xa,'DSN-06')} ({first(xa,'DSN-06')[:90]}); b with a's: {rv(xb,'DSN-06')}")
def borrowed(mine,other):
    """the other character's NUMBERS under my name, bound to my pictures by correct hashes: only the lengths can give it away"""
    c=clone(mine); sh=load(other.sheet); my=load(mine.sheet); sh.update(id=my['id'],character=my['character'],parents=my['parents']); save(c.sheet,sh); F=run(c); par=[f for f in F if f['rule']=='DSN-06' and 'parent(s)' in f['observed']]
    return rv(F,'DSN-06'),bool(par) and par[0]['verdict']=='PASS',len({f['observed'].split(': ')[1].split(' is declared')[0] for f in F if f['rule']=='DSN-06' and f['verdict']=='FAIL' and 'does not follow from the picture' in f['observed']}),allv(F)
ya=borrowed(A,B); yb=borrowed(B,A); report('X-03','each fails with the other\'s numbers even when the sheet is renamed and bound to the right pictures: the lengths do not follow',ya[0]=='FAIL' and yb[0]=='FAIL' and ya[1] and yb[1] and ya[2]==8 and yb[2]==8 and all(v[3][r]==BASE[r] for v in(ya,yb) for r in PV.RULE_IDS if r!='DSN-06'),f"a with b's numbers: {ya[0]}, parents bound: {ya[1]}, bones that do not follow: {ya[2]} of 8; b with a's numbers: {yb[0]}, parents bound: {yb[1]}, bones that do not follow: {yb[2]} of 8")

# ================= DSN-07 the approval covers what is there
bind=[f for f in FA if f['rule']=='DSN-07']; report('D07-P1','the good made-up set: its approval covers every file and the set data, yet as a fixture it is held at NEEDS REVIEW',BASE['DSN-07']=='NEEDS REVIEW' and sorted(f['verdict'] for f in bind)==['NEEDS REVIEW','PASS'] and 'fixture' in first(FA,'DSN-07'),f"DSN-07 {BASE['DSN-07']}; lines: {', '.join(f['verdict'] for f in bind)}; {first(FA,'DSN-07')[:110]}")
def unmarked(c):
    """temporary folder only: the fixture mark taken off a copy, set and sheet, to show the mark alone is what holds a made-up set back"""
    S=load(c.set); S['fixture']=False; sh=load(c.sheet); sh['fixture']=False; save(c.sheet,sh); save(c.set,approve(S)); return c
U=unmarked(clone(A)); FU=run(U); report('D07-P2','the same files with the fixture mark taken off (in the temporary folder only): the approval rule passes, and so does the whole set',rv(FU,'DSN-07')=='PASS' and PV.verdict(FU)=='PASS' and PV.verdict(FA)=='NEEDS REVIEW',f"marked a fixture: DSN-07 {BASE['DSN-07']}, whole set {PV.verdict(FA)}; mark off: DSN-07 {rv(FU,'DSN-07')}, whole set {PV.verdict(FU)}")
def edited(c):
    S=load(c.set); p=c.file('threequarter'); im=cv2.imread(str(p)); cv2.line(im,(150,300),(210,300),MARK,3); png(p,im); asset(S,'threequarter')['sha256']=sha(p); old=S['approval']; S['approval']=dict(old,set_sha256=PV.digest(S)); save(c.set,S); return run(c)
F_=edited(clone(A)); report('D07-N1','AN ASSET EDITED AFTER APPROVAL (redrawn, its new SHA-256 declared in the set, the approval left as given): the approval is void',rv(F_,'DSN-07')=='FAIL' and rv(F_,'DSN-02')=='PASS' and 'not the file that was approved' in first(F_,'DSN-07','FAIL'),f"DSN-02 {rv(F_,'DSN-02')}, DSN-07 {rv(F_,'DSN-07')}; {first(F_,'DSN-07','FAIL')}")
F_=edited(unmarked(clone(A))); report('D07-N1b','the same edit with the fixture mark off: PASS before the edit, FAIL after',rv(FU,'DSN-07')=='PASS' and rv(F_,'DSN-07')=='FAIL',f"before {rv(FU,'DSN-07')}, after {rv(F_,'DSN-07')}")
c=unmarked(clone(A)); S=load(c.set); S.pop('approval'); save(c.set,S); F_=run(c); report('D07-N2','no approval block: NEEDS REVIEW',rv(F_,'DSN-07')=='NEEDS REVIEW',f"DSN-07 {rv(F_,'DSN-07')}; {first(F_,'DSN-07')}")
c=unmarked(clone(A)); S=load(c.set); png(c.dir/'extra.png',face('angry')[:, ::-1].copy()); S['assets'].append(dict(id='sad',role='expression:sad',file='extra.png',sha256=sha(c.dir/'extra.png'),size=[240,240],sources=asset(S,'angry')['sources'])); S['approval']['set_sha256']=PV.digest(S); save(c.set,S); F_=run(c)
report('D07-N3','an asset added after approval is not covered by it',rv(F_,'DSN-07')=='FAIL' and 'added afterwards' in first(F_,'DSN-07','FAIL'),f"DSN-07 {rv(F_,'DSN-07')}; {first(F_,'DSN-07','FAIL')}")
c=unmarked(clone(A)); S=load(c.set); asset(S,'threequarter')['landmarks']['hip']+=3; save(c.set,S); F_=run(c); report('D07-N4','a landmark moved 3 pixels after approval, no file touched: the set data is not what was approved',rv(F_,'DSN-07')=='FAIL' and rv(F_,'DSN-05')=='PASS' and 'not what was approved' in first(F_,'DSN-07','FAIL'),f"DSN-05 {rv(F_,'DSN-05')}, DSN-07 {rv(F_,'DSN-07')}; {first(F_,'DSN-07','FAIL')}")
c=unmarked(clone(A)); S=load(c.set); S['assets']=[a for a in S['assets'] if a['id']!='angry']; S['approval']['set_sha256']=PV.digest(S); save(c.set,S); F_=run(c); report('D07-N5','an asset taken out after approval',rv(F_,'DSN-07')=='FAIL' and 'no longer in the set' in first(F_,'DSN-07','FAIL'),f"DSN-07 {rv(F_,'DSN-07')}; {first(F_,'DSN-07','FAIL')}")
non=sorted({f['rule'] for f in FA if f['verdict']!='PASS'}); report('D07-N6','a made-up set can never pass as the design: with everything else passing, the whole set is NEEDS REVIEW and the fixture mark is the only reason',PV.verdict(FA)=='NEEDS REVIEW' and non==['DSN-07'],f"whole set {PV.verdict(FA)}; rules not passed: {', '.join(non)}")

# ================= the command line, run with an empty environment
def cli(*a): p=subprocess.run([sys.executable,str(R/'design'/'provenance.py'),*map(str,a)],capture_output=True,text=True,env={},cwd=str(T)); return p.returncode,(p.stdout+p.stderr).strip().splitlines()
code,out=cli(A.set,'--sheet',A.sheet,'--panels',A.panels); report('CLI-01','the good made-up set: one line for the one finding that is not PASS, a verdict line, exit 3 (NEEDS REVIEW)',code==3 and len(out)==2 and out[0].startswith('NEEDS REVIEW') and 'dsn-1' in out[-1] and 'NEEDS REVIEW' in out[-1],f"exit {code}; {len(out)} lines; last: {out[-1] if out else ''}")
c=clone(A); sheet(lambda sh:sh['rest'].update(Lthigh=round(sh['rest']['Lthigh']*1.10,4)))(c,None); code,out=cli(c.set,'--sheet',c.sheet,'--panels',c.panels); report('CLI-02','a failing set exits 1 and prints the failing finding',code==1 and any(l.startswith('FAIL') and 'DSN-06' in l for l in out) and ': FAIL:' in out[-1],f"exit {code}; last: {out[-1] if out else ''}")
code,out=cli(U.set,'--sheet',U.sheet,'--panels',U.panels); report('CLI-03','a set with nothing against it exits 0 and prints only the verdict line',code==0 and len(out)==1 and ': PASS:' in out[0],f"exit {code}; {out[0] if out else ''}")
code,out=cli(A.set,'--digest'); report('CLI-04','--digest prints what approval.set_sha256 must be',code==0 and out==[load(A.set)['approval']['set_sha256']],f"exit {code}; matches the approval in the set: {out==[load(A.set)['approval']['set_sha256']]}")
leak=[l for l in cli(A.set,'--sheet',A.sheet)[1]+[f['observed'] for f in FA] if str(T) in l]; report('CLI-05','no message carries a folder path of the machine it ran on',not leak,f"{len(leak)} message(s) with the temporary folder's path")

# ================= nothing is left behind
shutil.rmtree(T,ignore_errors=True); kept=[p.name for d in('design','regress') for p in (R/d).rglob('*') if p.suffix.lower() in('.png','.jpg','.jpeg','.webp','.mp4','.pdf')]
report('HYG-01','the fixture pictures existed only in the temporary folder, which is gone; no picture sits in design/ or regress/',not T.exists() and not kept,f"temporary folder removed: {not T.exists()}; pictures in design/ or regress/: {kept or 'none'}")
bad=[o for o in OUT if o['state']=='FAIL']
if DEST: DEST.parent.mkdir(parents=True,exist_ok=True); json.dump(dict(total=len(OUT),passed=len(OUT)-len(bad),tests=OUT),open(DEST,'w'),indent=1)
print(f"\nM3 design suite: {len(OUT)-len(bad)} of {len(OUT)} passed"+(('; FAILED: '+', '.join(o['id'] for o in bad)) if bad else '')); sys.exit(1 if bad else 0)
