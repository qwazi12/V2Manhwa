"""M4 FINISH SUITE (track D): exposure sheets (finish/exposure.py, rules exp-2) and layer stacks with frame export (finish/layers.py, rules lay-1).
python3 regress/m4_finish.py [OUT.json]      exit 1 if any test fails. Needs only this repository: no environment settings, no network.

Every rule has a made-up shot that passes it and a negative control: the same shot with exactly one fault planted, which must FAIL that
rule (or come out NEEDS REVIEW where the rule says a person decides). A negative test first shows the untouched shot passes the rule, so a
checker that failed everything would not pass the test. All pictures are made when the suite runs, in a temporary folder that is removed
at the end: small canvases (160 by 90) with plain shapes that really differ from drawing to drawing. Nothing is drawn into the repository."""
import sys,json,math,copy,shutil,tempfile,subprocess,hashlib
from pathlib import Path
import numpy as np,cv2
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'finish')); DEST=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
import exposure as EX, layers as LY
T=Path(tempfile.mkdtemp()); OUT=[]; W,H=160,90
def report(i,name,ok,detail): OUT.append(dict(id=i,name=name,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:13}{name}  |  {detail}',flush=True)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,a,level=3): p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(cv2.imencode('.png',a,[cv2.IMWRITE_PNG_COMPRESSION,level])[1].tobytes()); return sha(p)
def blank(): return np.zeros((H,W,4),np.uint8)
# the made-up pictures. Colours are written blue, green, red, alpha, as the PNG writer wants them.
def ground():                                                    # the background: fully opaque, a floor line and a wall
    a=np.zeros((H,W,3),np.uint8); a[:]=(200,150,100); a[60:]=(90,110,120); cv2.line(a,(0,60),(W,60),(40,40,40),1); return a
def hero(k):                                                     # a body that travels and a leg that swings: every drawing differs
    a=blank(); x=12+5*k; cv2.rectangle(a,(x,28),(x+14,56),(60,60,220,255),-1); cv2.circle(a,(x+7,20),7,(170,200,240,255),-1); cv2.line(a,(x+7,56),(x+7+int(8*math.sin(k*1.3)),72),(30,30,30,255),3); return a
def cloud(k): a=blank(); cv2.ellipse(a,(20+2*k,12),(18,6),0,0,360,(255,255,255,200),-1); return a          # drifts 2 pixels a drawing
def spark(k): a=blank(); cv2.circle(a,(140-3*k,40+(k*7)%20),3+k%3,(40,220,255,160),-1); return a           # a spark that moves and pulses
def border(): a=blank(); a[:4]=a[-4:]=(0,0,0,255); a[:,:4]=a[:,-4:]=(0,0,0,255); return a                     # a foreground frame
ORIGIN=dict(design=dict(id='design-set-test',sha256=hashlib.sha256(b'made-up design set').hexdigest()),movement=dict(id='movement-test',sha256=hashlib.sha256(b'made-up movement data').hexdigest()))
RECORDS={v['id']:v['sha256'] for v in ORIGIN.values()}      # sha256 only: can show a file is the one named, never whose it is (EXP-06 leaves it for a person)
F0=48                                                            # the film frame every made-up shot starts on (its plan starts at 2.0 s)
def typed(shot,frames=24,**over):
    """parents-1 records for one made-up shot: the hero's design set and this shot's movement over its film frames. over: extra records, or changes to 'design'/'movement'"""
    d=dict(type='design',id='design-set-test',sha256=ORIGIN['design']['sha256'],actor='hero',version='1'); m=dict(type='movement',id='movement-test',sha256=ORIGIN['movement']['sha256'],shot=shot,timeline=[F0,F0+frames-1],actors=['hero'],version='test')
    d.update(over.get('design',{})); m.update(over.get('movement',{})); return dict(format='parents-1',records=[d,m]+list(over.get('more',[])))

class Shot:
    """a made-up shot in its own folder: sheet.json (exposure-1), stack.json (layers-1), drawings/ and plates/.
    Sheet layers from the bottom: bg (background, still), clouds (camera, on ones), hero (character), sparks (effects, on ones).
    Stack layers from the bottom: bg, clouds (background-overlay), hero (character), sparks (effects), frame (foreground)."""
    def __init__(s,name,motion='walk',on=2,frames=24,fx_on=1,cam_on=1,parents=True):
        s.name=name; s.dir=T/name; s.N=frames; D=[]
        def series(prefix,draw,step,origin=None):
            X=[]
            for k in range(math.ceil(frames/step)):
                i=f'{prefix}{k:02d}'; f=f'drawings/{i}.png'; d=dict(id=i,file=f,sha256=put(s.dir/f,draw(k)),size=[W,H])
                if origin: d['parents']=copy.deepcopy(origin)
                D.append(d); X.append(dict(drawing=i,first=k*step,last=min(k*step+step-1,frames-1)))
            return X
        whole=lambda m:[dict(first=0,last=frames-1,motion=m)]
        D.append(dict(id='bg',file='drawings/bg.png',sha256=put(s.dir/'drawings/bg.png',ground()),size=[W,H]))
        s.sheet=dict(format='exposure-1',shot=name,fps=24,frames=frames,timeline=[F0,F0+frames-1],drawings=D,layers=[
            dict(name='bg',kind='background',motion=whole('still'),exposures=[dict(drawing='bg',first=0,last=frames-1)]),
            dict(name='clouds',kind='camera',motion=whole('camera'),exposures=series('c',cloud,cam_on)),
            dict(name='hero',kind='character',actor='hero',motion=whole(motion),exposures=series('h',hero,on,ORIGIN if parents else None)),
            dict(name='sparks',kind='effects',motion=whole('effects'),exposures=series('s',spark,fx_on))])
        ref=lambda l:dict(sheet='sheet.json',sha256='',layer=l)
        s.stack=dict(format='layers-1',shot=name,canvas=[W,H],colour='sRGB8',fps=24,frames=frames,
            files={'plates/bg.png':put(s.dir/'plates/bg.png',ground()),'plates/frame.png':put(s.dir/'plates/frame.png',border())},layers=[
            dict(name='bg',kind='background',images=['plates/bg.png']*frames),dict(name='clouds',kind='background-overlay',exposure=ref('clouds')),
            dict(name='hero',kind='character',exposure=ref('hero')),dict(name='sparks',kind='effects',exposure=ref('sparks')),
            dict(name='frame',kind='foreground',images=['plates/frame.png']*frames)])
        s.plan=dict(id=name,t=(2.0,2.0+frames/24)); s.sheet_path=s.dir/'sheet.json'; s.stack_path=s.dir/'stack.json'; s.save()
    def save(s):
        s.sheet_path.write_text(json.dumps(s.sheet,indent=1)); h=sha(s.sheet_path)
        for l in s.stack['layers']:
            if 'exposure' in l: l['exposure']['sha256']=h
        s.stack_path.write_text(json.dumps(s.stack,indent=1))
    def layer(s,n): return next(l for l in s.sheet['layers'] if l['name']==n)
    def slayer(s,n): return next(l for l in s.stack['layers'] if l['name']==n)
    def drawing(s,i): return next(d for d in s.sheet['drawings'] if d['id']==i)
    def exp(s,plan=True,**k): k.setdefault('records',typed(s.name,s.N)); return EX.check(s.sheet_path,s.plan if plan else None,**k)      # the records are given unless a test is about their absence
    def lay(s): return LY.check(s.stack_path)
def v(F,rule):
    V=[f['verdict'] for f in F if f['rule']==rule]; return 'FAIL' if 'FAIL' in V else 'NEEDS REVIEW' if 'NEEDS REVIEW' in V else 'PASS' if V else 'NOT JUDGED'
def said(F,rule): return next((f['observed'] for f in F if f['rule']==rule and f['verdict']!='PASS'),next((f['observed'] for f in F if f['rule']==rule),'no finding'))[:210]
def neg(i,name,rule,plant,want='FAIL',side='exp',must=None,**kw):
    """the untouched shot passes the rule; with exactly this fault planted the rule gives `want`, and says `must`"""
    b=Shot(i,**kw); J=b.exp if side=='exp' else b.lay; a=v(J(),rule); plant(b); F=J(); z=v(F,rule); text=said(F,rule)
    report(i,name,a=='PASS' and z==want and (must is None or must in text),f'untouched shot: {rule} {a}; with the fault: {rule} {z}, wanted {want} | {text}')
def pair(i,name,rule,good,bad,side='exp'):
    """the same shot built two ways: one passes the rule, the other fails it"""
    g=Shot(i+'-good',**good); b=Shot(i+'-bad',**bad); G=(g.exp if side=='exp' else g.lay)(); B=(b.exp if side=='exp' else b.lay)()
    report(i,name,v(G,rule)=='PASS' and v(B,rule)=='FAIL',f'{rule} {v(G,rule)} | {said(G,rule)[:90]}  ||  {rule} {v(B,rule)} | {said(B,rule)}')
def edit(p,f): a=cv2.imread(str(p),cv2.IMREAD_UNCHANGED); f(a); put(p,a)

# ================= exposure sheets (exp-2)
g=Shot('EXP-P1'); F=g.exp(); rules=['EXP-01','EXP-02','EXP-03','EXP-04','EXP-05','EXP-06']
report('EXP-P1','a good made-up shot (a walk on twos, clouds and sparks on ones, parents named, as long as the plan says) passes every rule',EX.verdict(F)=='PASS' and [f['rule'] for f in F]==rules,f"{EX.verdict(F)}; "+', '.join(f"{f['rule']} {f['verdict']}" for f in F))
# EXP-01 well formed
def f(b): b.sheet['fps']=25; b.save()
neg('EXP-01-N1','a sheet at 25 frames a second',"EXP-01",f,must='25')
def f(b): b.layer('sparks')['kind']='smoke'; b.save()
neg('EXP-01-N2','a layer of a kind nobody defined','EXP-01',f,must='smoke')
def f(b): b.layer('hero')['motion'][0]['motion']='sprint'; b.save()
neg('EXP-01-N3','a motion class that is not one of the owner\'s','EXP-01',f,must='sprint')
def f(b): b.drawing('h01')['id']='h00'; b.save()
neg('EXP-01-N4','one drawing id used for two drawings','EXP-01',f,must='used twice')
def f(b): b.layer('sparks')['name']='hero'; b.save()
neg('EXP-01-N5','one layer name used for two layers','EXP-01',f,must='used twice')
def f(b): b.sheet_path.write_text(b.sheet_path.read_text().replace('"frames": 24','"frames": 24,\n "frames": 12',1))
neg('EXP-01-N6','the frame count written twice in the file with two values','EXP-01',f,must='written twice')
def f(b): b.layer('hero')['motion'][0]['motion']='still'; b.save()
neg('EXP-01-N7','a character layer classed still, which would dodge the cadence with no reason given','EXP-01',f,must='hold')
def f(b): b.sheet_path.write_text(b.sheet_path.read_text()[:-40])
neg('EXP-01-N8','a sheet file cut short, so it is not valid JSON','EXP-01',f,must='not valid JSON')
# EXP-02 coverage
def f(b): b.layer('hero')['exposures'][3]['last']-=1; b.save()
neg('EXP-02-N1','a one-frame gap: frame 7 of the hero layer has no drawing','EXP-02',f,must='frame 7')
def f(b): b.layer('hero')['exposures'][3]['last']+=1; b.save()
neg('EXP-02-N2','two drawings on one frame of one layer','EXP-02',f,must='more than one drawing')
def f(b): b.layer('hero')['exposures'][-1]['last']=24; b.save()
neg('EXP-02-N3','an exposure that runs one frame past the end of the shot','EXP-02',f,must='outside')
def f(b): b.plan=dict(id=b.name,t=(2.0,3.5))
neg('EXP-02-N4','the plan gives the shot 1.5 seconds (36 frames) and the sheet has 24','EXP-02',f,must='12 fewer')
def f(b): b.plan=dict(id='another-shot',t=(2.0,3.0))
neg('EXP-02-N5','the plan shot given is a different shot','EXP-02',f,must='another-shot')
b=Shot('EXP-02-R1'); F=b.exp(plan=False); report('EXP-02-R1','with no plan shot the length is compared with nothing: that is for a person, never a pass',v(F,'EXP-02')=='NEEDS REVIEW' and EX.verdict(F)=='NEEDS REVIEW',f"EXP-02 {v(F,'EXP-02')} | {said(F,'EXP-02')}")
b=Shot('EXP-02-P2'); b.sheet['timeline']=[100,123]; b.save(); b.plan=dict(id=b.name,t=(2.0,3.0),f=(100,124)); A=b.exp(); b.plan=dict(id=b.name,t=(2.0,3.0),f=(100,126)); B=b.exp()
report('EXP-02-P2','a plan that states the frame range is held to it: frames 100 to 123 pass, frames 100 to 125 fail',v(A,'EXP-02')=='PASS' and v(B,'EXP-02')=='FAIL',f"EXP-02 {v(A,'EXP-02')} | {said(A,'EXP-02')[:100]}  ||  EXP-02 {v(B,'EXP-02')} | {said(B,'EXP-02')}")
sys.path[:0]=[str(R/'grey3d'),str(R/'gates')]; import timeline as TL; from shots34 import SHOTS; PA=next(s for s in SHOTS if s['id']=='A'); PD=next(s for s in SHOTS if s['id']=='D'); G=TL.ranges(SHOTS)
b=Shot('A'); b.plan=PA; A=b.exp(); k=Shot('D',frames=26); k.plan=PD; B=k.exp(); k.plan=dict(PD,f=G['D']); k.sheet['timeline']=[G['D'][0],G['D'][1]-1]; k.save(); C=k.exp()
report('EXP-02-P3','a shot dict straight from the sample plan works: shot A (10.2 s to 11.2 s) is 24 frames. Shot D (13.08 s to 14.2 s) is 27 frames by its own times but owns 26 on the film\'s whole-frame timeline: a sheet of 26 fails against the times alone and passes when the plan shot states the timeline\'s frame range',v(A,'EXP-02')=='PASS' and v(B,'EXP-02')=='FAIL' and v(C,'EXP-02')=='PASS' and G['D'][1]-G['D'][0]==26,f"A: EXP-02 {v(A,'EXP-02')}; D by its times: EXP-02 {v(B,'EXP-02')} | {said(B,'EXP-02')}; D with f={tuple(G['D'])}: EXP-02 {v(C,'EXP-02')}")
# EXP-03 cadence
pair('EXP-03-A','a run on twos (12 a second) passes; the same run on threes (8 a second) fails','EXP-03',dict(motion='run',on=2),dict(motion='run',on=3))
pair('EXP-03-B','a walk on twos (12 a second) passes; the same walk on fours (6 a second) fails','EXP-03',dict(motion='walk',on=2),dict(motion='walk',on=4))
pair('EXP-03-C','quiet dialogue on threes (8 a second) passes; on fours (6 a second) it fails','EXP-03',dict(motion='dialogue',on=3),dict(motion='dialogue',on=4))
pair('EXP-03-D','fast action on ones (24 a second) passes; on twos it fails','EXP-03',dict(motion='action',on=1),dict(motion='action',on=2))
pair('EXP-03-E','a continuous effect that changes every frame passes; one that changes every second frame fails','EXP-03',dict(fx_on=1),dict(fx_on=2))
pair('EXP-03-F','a moving camera layer that changes every frame passes; one that changes every second frame fails','EXP-03',dict(cam_on=1),dict(cam_on=2))
b=Shot('EXP-03-P2',motion='dialogue',on=1); F=b.exp(); report('EXP-03-P2','more drawings than the class asks for is fine: quiet dialogue on ones passes',v(F,'EXP-03')=='PASS',f"EXP-03 {v(F,'EXP-03')} | {said(F,'EXP-03')[:140]}")
def f(b): b.layer('hero')['motion']=[dict(first=0,last=23,motion='hold',reason='he freezes when he hears the voice')]; b.layer('hero')['exposures']=[dict(drawing='h00',first=0,last=23)]; b.sheet['drawings']=[d for d in b.sheet['drawings'] if d['id'][0]!='h' or d['id']=='h00']; b.save()
neg('EXP-03-R1','a drawing held for the whole shot, declared as a hold with a reason: for a person to judge, not a fail and not a pass','EXP-03',f,want='NEEDS REVIEW',must='he freezes')
def f(b): b.layer('hero')['motion']=[dict(first=0,last=23,motion='hold')]; b.layer('hero')['exposures']=[dict(drawing='h00',first=0,last=23)]; b.sheet['drawings']=[d for d in b.sheet['drawings'] if d['id'][0]!='h' or d['id']=='h00']; b.save()
neg('EXP-03-N1','the same hold declared with no reason','EXP-03',f,must='no reason')
b=Shot('EXP-03-N2',motion='walk',on=4); cut=[dict(first=0,last=1,motion='walk')]+[dict(first=a,last=min(a+3,23),motion='walk') for a in range(2,24,4)]; b.layer('hero')['motion']=cut; b.save(); F=b.exp(); C=EX.cadence(b.sheet)['hero']
report('EXP-03-N2','a walk on fours with its motion spans cut so that no span holds more than two frames of any drawing: the hold is measured whole, across the cuts, and fails',v(F,'EXP-03')=='FAIL' and max(r['longest_hold'] for r in C)==2 and max(r['judged_hold'] for r in C)==4,f"longest hold inside any one span {max(r['longest_hold'] for r in C)} frames, measured whole {max(r['judged_hold'] for r in C)}; EXP-03 {v(F,'EXP-03')} | {said(F,'EXP-03')}")
def f(b): b.layer('hero')['motion']=[dict(first=0,last=11,motion='walk'),dict(first=14,last=23,motion='walk')]; b.save()
neg('EXP-03-N3','two frames of a layer carry no motion class, so their cadence cannot be judged','EXP-03',f,must='no motion class')
b=Shot('EXP-03-P3'); X=b.layer('hero')['exposures']; b.layer('hero')['exposures']=[dict(drawing='h00',first=0,last=13)]+X[7:]; b.layer('hero')['motion']=[dict(first=0,last=11,motion='hold',reason='he waits for the door'),dict(first=12,last=23,motion='walk')]; b.sheet['drawings']=[d for d in b.sheet['drawings'] if d['id'] not in ('h01','h02','h03','h04','h05','h06')]; b.save(); F=b.exp()
report('EXP-03-P3','a declared hold, then a walk on twos that starts from the held drawing: the frames inside the hold are not counted against the walk, so nothing fails and the hold alone goes to a person',v(F,'EXP-03')=='NEEDS REVIEW' and not [x for x in F if x['verdict']=='FAIL'],f"EXP-03 {v(F,'EXP-03')}; failures: {[x['rule'] for x in F if x['verdict']=='FAIL'] or 'none'} | {said(F,'EXP-03')}")
# EXP-04 genuine drawings
def copies(b,level=3,hidden=False):
    for k in range(0,12,2):
        a=cv2.imread(str(b.dir/f'drawings/h{k:02d}.png'),cv2.IMREAD_UNCHANGED)
        if hidden: a[a[...,3]==0]=(9,9,9,0)
        d=b.drawing(f'h{k+1:02d}'); d['sha256']=put(b.dir/d['file'],a,level)
    b.save()
b=Shot('EXP-04-N1'); A=b.exp(); copies(b); F=b.exp()
report('EXP-04-N1','copies of one drawing given different ids, to make a walk on fours look like a walk on twos: caught as one drawing counted twice (the cadence rule alone is fooled, which is why this rule exists)',v(A,'EXP-04')=='PASS' and v(F,'EXP-04')=='FAIL' and v(F,'EXP-03')=='PASS',f"untouched: EXP-04 {v(A,'EXP-04')}; with copies: EXP-03 {v(F,'EXP-03')}, EXP-04 {v(F,'EXP-04')} | {said(F,'EXP-04')}")
neg('EXP-04-N2','the copies are saved again with another compression, so the files differ byte for byte but decode to the same picture','EXP-04',lambda b:copies(b,level=9),must='decode to exactly the same picture')
neg('EXP-04-N3','the copies differ only in colour hidden under fully transparent pixels, which nobody can see','EXP-04',lambda b:copies(b,hidden=True),must='decode to exactly the same picture')
def f(b):
    a=cv2.imread(str(b.dir/'drawings/h00.png'),cv2.IMREAD_UNCHANGED); a[2,2]=(0,0,255,255); d=b.drawing('h01'); d['sha256']=put(b.dir/d['file'],a); b.save()
neg('EXP-04-R1','a copy with a single pixel changed: almost one picture, for a person to look at','EXP-04',f,want='NEEDS REVIEW',must='1 of 14400 pixels differ')
# EXP-05 files
def f(b): edit(b.dir/'drawings/h03.png',lambda a:a.__setitem__((40,40),(1,2,3,255)))
neg('EXP-05-N1','one pixel of a drawing changed after the sheet was written','EXP-05',f,must='not the one the sheet was written for')
neg('EXP-05-N2','a drawing file is missing','EXP-05',lambda b:(b.dir/'drawings/h03.png').unlink(),must='missing')
def f(b): p=b.dir/'drawings/h03.png'; p.write_bytes(EX.PNG+b'this is not a picture'*20); b.drawing('h03')['sha256']=sha(p); b.save()
neg('EXP-05-N3','a drawing file that does not decode (its hash is declared correctly, so only decoding can catch it)','EXP-05',f,must='does not decode')
def f(b): b.drawing('h03')['size']=[320,180]; b.save()
neg('EXP-05-N4','a drawing declared 320 by 180 that is 160 by 90','EXP-05',f,must='160 by 90')
def f(b): shutil.copy(b.dir/'drawings/h03.png',b.dir.parent/'elsewhere.png'); b.drawing('h03')['file']='../elsewhere.png'; b.save()
neg('EXP-05-N5','a drawing named by a path that leaves the folder of the sheet','EXP-05',f,must='leaves the folder')
def f(b): p=b.dir/'drawings/h03.png'; p.write_bytes(cv2.imencode('.jpg',ground())[1].tobytes()); b.drawing('h03')['sha256']=sha(p); b.save()
neg('EXP-05-N6','a lossy picture saved under a .png name','EXP-05',f,must='not a PNG')
def f(b): d=copy.deepcopy(b.drawing('h03')); d['id']='spare'; b.sheet['drawings'].append(d); b.save()
neg('EXP-05-R1','a drawing listed in the table but never exposed','EXP-05',f,want='NEEDS REVIEW',must='never exposed')
# EXP-06 origin
b=Shot('EXP-06-R1',parents=False); F=b.exp(); report('EXP-06-R1','character drawings that name no parents: a drawing with no stated origin cannot pass',v(F,'EXP-06')=='NEEDS REVIEW' and EX.verdict(F)=='NEEDS REVIEW',f"EXP-06 {v(F,'EXP-06')} | {said(F,'EXP-06')}")
def f(b): b.drawing('h03')['parents']={}; b.save()
neg('EXP-06-N1','a parents entry that is there but empty','EXP-06',f,must='empty')
def f(b): b.drawing('h03')['parents']['design']['sha256']='not-a-hash'; b.save()
neg('EXP-06-N2','a parent named with something that is not a sha256','EXP-06',f,must='no sha256')
def f(b): del b.drawing('h03')['parents']['movement']; b.save()
neg('EXP-06-N3','a drawing that names its design set but not its movement data','EXP-06',f,must='no movement id')
b=Shot('EXP-06-N4'); A=b.exp(); B=b.exp(records=typed(b.name,movement=dict(sha256='0'*64)))
report('EXP-06-N4','when typed records are given, the parents are looked up in them: the same hashes pass, movement data on record with a different sha256 fails',v(A,'EXP-06')=='PASS' and v(B,'EXP-06')=='FAIL',f"EXP-06 {v(A,'EXP-06')} | {said(A,'EXP-06')[:120]}  ||  EXP-06 {v(B,'EXP-06')} | {said(B,'EXP-06')}")
b=Shot('EXP-06-N5'); A=b.exp(records=None); B=b.exp(records={k:x for k,x in RECORDS.items() if k!='movement-test'}); C=b.exp(records={})
report('EXP-06-N5','no records given: the parents a drawing names were compared with nothing, so the rule is left for a person and the sheet does not pass (26 Dec: it passed). A parent that is not among the records given, or records that are empty, fail',v(A,'EXP-06')=='NEEDS REVIEW' and EX.verdict(A)=='NEEDS REVIEW' and v(B,'EXP-06')=='FAIL' and v(C,'EXP-06')=='FAIL',f"no records: EXP-06 {v(A,'EXP-06')}, sheet {EX.verdict(A)} | {said(A,'EXP-06')[:110]}  ||  one parent missing: {v(B,'EXP-06')} | {said(B,'EXP-06')[:90]}  ||  empty records: {v(C,'EXP-06')}")
# ---- typed records (exp-3, Dot 26 Dec 08:00): a file that is valid, approved and correctly hashed, but belongs to another actor or another shot, must fail
OTHER=dict(design=dict(type='design',id='design-set-villain',sha256=hashlib.sha256(b'the villain design set').hexdigest(),actor='villain',version='3'),movement=dict(type='movement',id='movement-other-shot',sha256=hashlib.sha256(b'movement of another shot').hexdigest(),shot='SOME-OTHER-SHOT',timeline=[F0,F0+23],actors=['hero'],version='test'))
def swap(name,kind,rid,**rk):
    b=Shot(name); r=typed(b.name,more=[OTHER['design'],OTHER['movement']],**rk); h=next(x['sha256'] for x in r['records'] if x['id']==rid)
    for d in b.sheet['drawings']:
        if 'parents' in d: d['parents'][kind]=dict(id=rid,sha256=h)
    b.save(); return b.exp(records=r)
b=Shot('EXP-06-T1'); A=b.exp(records=typed(b.name,more=[OTHER['design'],OTHER['movement']])); B=swap('EXP-06-T2','design','design-set-villain'); C=swap('EXP-06-T3','movement','movement-other-shot')
report('EXP-06-T1','typed records: the hero layer drawn from the hero design and from this shot\'s movement over its own film frames passes, with other valid records also on file. The same sheet naming ANOTHER ACTOR\'s approved design, with that design\'s correct sha256, fails; naming ANOTHER SHOT\'s movement record, with its correct sha256, fails. Each swapped file is valid on its own',v(A,'EXP-06')=='PASS' and EX.verdict(A)=='PASS' and v(B,'EXP-06')=='FAIL' and 'approved design of villain' in said(B,'EXP-06') and v(C,'EXP-06')=='FAIL' and 'made for shot SOME-OTHER-SHOT' in said(C,'EXP-06'),f"intended: EXP-06 {v(A,'EXP-06')}, sheet {EX.verdict(A)}  ||  another actor's design: {v(B,'EXP-06')} | {said(B,'EXP-06')[:150]}  ||  another shot's movement: {v(C,'EXP-06')} | {said(C,'EXP-06')[:150]}")
b=Shot('EXP-06-T4'); A=b.exp(records=typed(b.name,movement=dict(timeline=[F0,F0+11]))); B=b.exp(records=typed(b.name,movement=dict(actors=['villain']))); C=swap('EXP-06-T4c','design','movement-test'); nf=sum(f['verdict']=='FAIL' for f in A if f['rule']=='EXP-06')
report('EXP-06-T4','typed records, coverage: movement data of the right shot that covers only its first 12 film frames fails every drawing shown after them and none before; movement data that does not hold the layer\'s actor fails; a movement record named as the design set fails',v(A,'EXP-06')=='FAIL' and nf==6 and 'covers the film frames 48 to 59' in said(A,'EXP-06') and v(B,'EXP-06')=='FAIL' and 'holds villain' in said(B,'EXP-06') and v(C,'EXP-06')=='FAIL' and 'on record as movement data' in said(C,'EXP-06'),f"half covered: {nf} of 12 drawings fail | {said(A,'EXP-06')[:150]}  ||  actor not in the data: {v(B,'EXP-06')} | {said(B,'EXP-06')[:90]}  ||  wrong kind: {v(C,'EXP-06')} | {said(C,'EXP-06')[:90]}")
b=Shot('EXP-06-T5'); del b.sheet['timeline']; b.save(); A=b.exp(); b=Shot('EXP-06-T5b'); del b.layer('hero')['actor']; b.save(); B=b.exp(); b=Shot('EXP-06-T5c'); C=b.exp(records=RECORDS); b=Shot('EXP-06-T5d'); b.sheet['timeline']=[F0,F0+30]; b.save(); D_=b.exp()
report('EXP-06-T5','what cannot be bound is never a pass: a sheet that does not say which film frames it covers, a character layer that does not say which actor it draws, and records that give only a sha256 are each left for a person; a sheet whose film frames are not as long as the sheet fails',[v(x,'EXP-06') for x in (A,B,C)]==['NEEDS REVIEW']*3 and all(EX.verdict(x)=='NEEDS REVIEW' for x in (A,B,C)) and v(D_,'EXP-06')=='FAIL',f"no film frames: {v(A,'EXP-06')} | {said(A,'EXP-06')[:80]}  ||  no actor: {v(B,'EXP-06')} | {said(B,'EXP-06')[:70]}  ||  sha256 only: {v(C,'EXP-06')} | {said(C,'EXP-06')[:90]}  ||  wrong length: {v(D_,'EXP-06')}")
b=Shot('EXP-06-T6'); r=typed(b.name); del r['records'][0]['version']; A=b.exp(records=r); r=typed(b.name); r['records'].append(dict(r['records'][1])); B=b.exp(records=r); C=b.exp(records=dict(format='parents-1')); D_=b.exp(records=[1,2])
report('EXP-06-T6','records that cannot be relied on fail the rule outright: a record with no version, an id used twice, a parents-1 file with no list, something that is not records at all',all(v(x,'EXP-06')=='FAIL' for x in (A,B,C,D_)),f"no version: {said(A,'EXP-06')[:80]}  ||  id twice: {said(B,'EXP-06')[:80]}  ||  no list: {said(C,'EXP-06')[:70]}  ||  not records: {said(D_,'EXP-06')[:70]}")
b=Shot('EXP-02-T1'); A=EX.check(b.sheet_path,dict(id=b.name,f=(F0,F0+24)),typed(b.name)); B=EX.check(b.sheet_path,dict(id=b.name,f=(F0+24,F0+48)),typed(b.name))
report('EXP-02-T1','exact film frames: a sheet that covers the frames the plan gives the shot passes; the same number of frames in another place in the film fails (it is a different stretch of film)',EX.verdict(A)=='PASS' and v(B,'EXP-02')=='FAIL',f"same frames: {EX.verdict(A)}  ||  24 frames later: EXP-02 {v(B,'EXP-02')} | {said(B,'EXP-02')}")
# ---- the records are made from the locked plan and the files on record (finish/parents.py), not written to fit a sheet
import parents as PAR
PDIR=T/'PAR'; PDIR.mkdir(exist_ok=True); (PDIR/'plan.py').write_text("SHOTS=[dict(id='P1',t=(0.0,1.0)),dict(id='P2',t=(1.0,2.0)),dict(id='P3',t=(2.0,3.0))]\n")
(PDIR/'bake.json').write_text(json.dumps(dict(frames=[dict(t=n/24,J=({'hero':{}} if n<24 else {'hero':{},'villain':{}})) for n in range(60)])))      # 60 frames: P1 and P2 whole, P3 only half
MR=PAR.movement(PDIR/'plan.py',PDIR/'bake.json','bake-v7'); got=[(r['shot'],r['timeline'],r['actors'],r['version']) for r in MR]; bh=sha(PDIR/'bake.json')
def psheet(name,shot,first):
    b=Shot(name); b.sheet['shot']=shot; b.sheet['timeline']=[first,first+23]; b.plan=dict(id=shot,f=(first,first+24)); r=next(x for x in MR if x['shot']=='P2')
    for d in b.sheet['drawings']:
        if 'parents' in d: d['parents']['movement']=dict(id=r['id'],sha256=r['sha256'])
    b.save(); return b.exp(records=dict(format='parents-1',records=MR+[typed('x')['records'][0]]))
A=psheet('PAR-a','P2',24); B=psheet('PAR-b','P1',0); (PDIR/'set.json').write_text(json.dumps(dict(format='design-set-1',id='x',fixture=True))); dr,why=PAR.design(PDIR/'set.json')
try: PAR.movement(PDIR/'plan.py',PDIR/'bake.json',''); nov=False
except ValueError: nov=True
report('PAR-01','parent records made from the plan and the baked file: one per shot the data holds whole, with the plan\'s exact film frames, the actors in the data and the stated version, all carrying the sha256 of the baked file; a shot the data holds only half of gets none. A sheet of shot P2 drawn from P2\'s record passes; a sheet of shot P1 naming P2\'s record (same file, same sha256) fails. A design set that does not pass its own check gives no record, and movement with no stated version is refused',got==[('P1',[0,23],['hero'],'bake-v7'),('P2',[24,47],['hero','villain'],'bake-v7')] and all(r['sha256']==bh for r in MR) and EX.verdict(A)=='PASS' and v(B,'EXP-06')=='FAIL' and 'made for shot P2' in said(B,'EXP-06') and dr is None and bool(why) and nov,f"records: {got}  ||  P2 from P2: {EX.verdict(A)}  ||  P1 from P2: {v(B,'EXP-06')} | {said(B,'EXP-06')[:110]}  ||  design set: {str(why)[:90]}")
# the cadence report and the command line
a=EX.cadence(Shot('EXP-CAD-twos',motion='walk',on=2).sheet)['hero'][0]; c=EX.cadence(Shot('EXP-CAD-threes',motion='run',on=3).sheet)['hero'][0]
report('EXP-CAD','the cadence report gives the measured numbers: a walk on twos is 12 drawings a second with a longest hold of 2 frames, a run on threes is 8 a second with a longest hold of 3',(a['drawings'],a['per_second'],a['longest_hold'])==(12,12.0,2) and (c['drawings'],c['per_second'],c['longest_hold'])==(8,8.0,3),f"walk: {a['drawings']} drawings, {a['per_second']} a second, hold {a['longest_hold']}; run: {c['drawings']} drawings, {c['per_second']} a second, hold {c['longest_hold']}")
def cli(*a): p=subprocess.run([sys.executable,'-B',*map(str,a)],cwd=R,capture_output=True,text=True); return p.returncode,(p.stdout+p.stderr).strip().splitlines()
b=Shot('EXP-CLI'); (T/'plan_cli.py').write_text("SHOTS=[dict(id='EXP-CLI',t=(2.0,3.0)),dict(id='EXP-CLI-bad',t=(3.0,4.0))]\n"); k=Shot('EXP-CLI-bad',motion='run',on=3)
RJ=typed('EXP-CLI'); RJ['records'].append(dict(RJ['records'][1],id='movement-test-bad',shot='EXP-CLI-bad')); (T/'records_cli.json').write_text(json.dumps(RJ)); RC=('--records',T/'records_cli.json')
c0,o0=cli('finish/exposure.py',b.sheet_path,T/'plan_cli.py',*RC); c1,o1=cli('finish/exposure.py',k.sheet_path,T/'plan_cli.py',*RC); c3,o3=cli('finish/exposure.py',b.sheet_path,*RC); c2,o2=cli('finish/exposure.py'); c4,o4=cli('finish/exposure.py',b.sheet_path,T/'plan_cli.py')
report('EXP-CLI','the command prints what is not a pass and a verdict line, and its exit code is 0 only for PASS: 1 for FAIL, 3 when a person must look, 2 for wrong use',(c0,c1,c3,c2,c4)==(0,1,3,2,3) and any(l.startswith('EXP-06 NEEDS REVIEW') for l in o4) and o0[-1].startswith('verdict: PASS') and o1[-1].startswith('verdict: FAIL') and any(l.startswith('EXP-03 FAIL') for l in o1) and o3[-1].startswith('verdict: NEEDS REVIEW'),f"good shot with its plan: exit {c0}, {o0[-1][:40]}; run on threes: exit {c1}, {o1[-1][:40]}; no plan: exit {c3}, {o3[-1][:40]}; no arguments: exit {c2}")

# ---- out of the picture (exp-4, lay-2): a character who leaves the frame shows no drawing there, on purpose, and says so
def gone(b,first=18,reason='has left the frame at the left edge'):
    h=b.layer('hero'); h['exposures']=[x for x in h['exposures'] if x['first']<first]; h['exposures'][-1]['last']=first-1; h['exposures'].append(dict(drawing=None,first=first,last=b.N-1))
    h['motion']=[dict(first=0,last=first-1,motion=h['motion'][0]['motion']),dict(first=first,last=b.N-1,motion='off',**({'reason':reason} if reason else {}))]
    used={x['drawing'] for l in b.sheet['layers'] for x in l['exposures']}; b.sheet['drawings']=[d for d in b.sheet['drawings'] if d['id'] in used]; b.save(); return b
b=gone(Shot('OFF-P1')); A=b.exp(); B=b.lay(); S_=LY.Stack(b.stack_path); li=S_.names.index('hero'); on,off=S_.seen(10)[li],S_.seen(20)[li]; man=LY.export(b.stack_path,b.dir/'out'); V_=LY.verify(b.dir/'out'/'export.json')
report('OFF-P1','a character who is out of the picture for the last 6 frames of a shot (no drawing there, motion class off, with a reason) passes the sheet and the stack; the layer is in the picture on frame 10 and not on frame 20; the shot exports and verifies',EX.verdict(A)=='PASS' and EX.verdict(B)=='PASS' and on and not off and S_.lookup[li][20] is None and len(man['frame_files'])==b.N and EX.verdict(V_)=='PASS',f"sheet {EX.verdict(A)}, stack {EX.verdict(B)}; hero seen on frame 10: {on}, on frame 20: {off}; {len(man['frame_files'])} frames exported, verify {EX.verdict(V_)}")
b=gone(Shot('OFF-N1')); b.layer('hero')['motion']=[dict(first=0,last=b.N-1,motion='run')]; b.save(); A=b.exp()
b=gone(Shot('OFF-N2')); h=b.layer('hero'); h['motion'][0]['last']=11; h['motion'][1]['first']=12; b.save(); B=b.exp()
b=gone(Shot('OFF-N3'),reason=None); C=b.exp()
b=gone(Shot('OFF-N4')); g=b.layer('bg'); g['exposures']=[dict(drawing='bg',first=0,last=11),dict(drawing=None,first=12,last=b.N-1)]; g['motion']=[dict(first=0,last=11,motion='still'),dict(first=12,last=b.N-1,motion='off',reason='x')]; b.save(); D_=b.exp()
report('OFF-N1','out of the picture cannot be used to hide missing drawings: frames with no drawing that are not declared off fail; frames declared off that show a drawing fail; off with no reason fails; a background can never be off',v(A,'EXP-03')=='FAIL' and v(B,'EXP-03')=='FAIL' and v(C,'EXP-03')=='FAIL' and v(D_,'EXP-01')=='FAIL',f"no drawing, not declared: {v(A,'EXP-03')} | {said(A,'EXP-03')[:120]}  ||  declared off but drawn: {v(B,'EXP-03')}  ||  no reason: {v(C,'EXP-03')} | {said(C,'EXP-03')[:70]}  ||  background off: EXP-01 {v(D_,'EXP-01')} | {said(D_,'EXP-01')[:90]}")
# ---- placement (lay-3): the camera moves a held drawing; the drawing itself, and the count of drawings, do not change
def left(px): c=np.where((px[...,0]>200)&(px[...,1]<90)&(px[...,2]<90))[1]; return int(c.min()) if len(c) else -1      # leftmost column of the hero's red body, in a red green blue frame
b=Shot('PLACE-P1',motion='walk',on=2); base0=left(LY.composite(b.stack_path,0)); base1=left(LY.composite(b.stack_path,1)); b.slayer('hero')['place']=[None if n%2==0 else [1,7,0] for n in range(b.N)]; b.save(); F=b.lay(); A=b.exp()
p0=left(LY.composite(b.stack_path,0)); p1=left(LY.composite(b.stack_path,1)); cad=EX.cadence(b.sheet)['hero'][0]
report('PLACE-P1','a drawing held on twos and moved 7 pixels by the camera on its second frame: the stack passes, the held frame shows the same drawing 7 pixels to the right, the drawn frame is untouched, and the sheet still counts 12 drawings a second (a placement is not a drawing)',EX.verdict(F)=='PASS' and EX.verdict(A)=='PASS' and base0==base1 and p0==base0 and p1==base1+7 and cad['per_second']==12.0,f"stack {EX.verdict(F)}, sheet {EX.verdict(A)}; hero left edge frame 0: {base0} then {p0}; frame 1: {base1} then {p1}; cadence {cad['per_second']} a second")
b=Shot('PLACE-P2'); b.slayer('hero')['place']=[[1.25,-30.5,-12.25]]*b.N; b.save(); F=b.lay(); x1=LY.composite(b.stack_path,3).tobytes(); x2=LY.composite(b.stack_path,3).tobytes(); man=LY.export(b.stack_path,b.dir/'out'); V_=LY.verify(b.dir/'out'/'export.json'); b.slayer('hero')['place']=[[1.25,-30.5,-12.0]]*b.N; b.save(); W_=LY.verify(b.dir/'out'/'export.json')
report('PLACE-P2','a scaled, part-pixel placement composites the same twice and exports; changing a placement afterwards makes the export stale (the stack is no longer the one exported)',EX.verdict(F)=='PASS' and x1==x2 and EX.verdict(V_)=='PASS' and EX.verdict(W_)=='FAIL',f"stack {EX.verdict(F)}; same twice: {x1==x2}; verify {EX.verdict(V_)}; after the placement changed: {EX.verdict(W_)} | {said(W_,'EXPORT-01')[:110]}")
def badplace(name,layer,val):
    b=Shot(name); b.slayer(layer)['place']=val(b); b.save(); return b.lay()
A=badplace('PLACE-N1','hero',lambda b:[[1,0,0]]*(b.N-1)); B=badplace('PLACE-N2','hero',lambda b:[[9,0,0]]*b.N); C=badplace('PLACE-N3','bg',lambda b:[[1,5,0]]*b.N); D_=badplace('PLACE-N4','hero',lambda b:[[1,'x',0]]*b.N)
report('PLACE-N1','a placement that cannot be relied on fails the stack: one entry short, a scale of 9, a placement on the background, an entry that is not a number',all(v(x,'LAY-01')=='FAIL' for x in (A,B,C,D_)),f"short: {v(A,'LAY-01')}; scale 9: {v(B,'LAY-01')}; background: {v(C,'LAY-01')}; not a number: {v(D_,'LAY-01')} | {said(D_,'LAY-01')[:100]}")
# ================= layer stacks (lay-3)
g=Shot('LAY-P1'); F=g.lay(); rules=['LAY-01','LAY-02','LAY-03','LAY-04','LAY-05']
report('LAY-P1','a good made-up stack (background, cloud overlay, character, effects, foreground frame) passes every rule',EX.verdict(F)=='PASS' and [f['rule'] for f in F]==rules,f"{EX.verdict(F)}; "+', '.join(f"{f['rule']} {f['verdict']}" for f in F))
# LAY-01 well formed and in order
def f(b): L=b.stack['layers']; L[2],L[3]=L[3],L[2]; b.save()
neg('LAY-01-N1','layers in the wrong order: the effects layer under the character','LAY-01',f,side='lay',must='lies above')
def f(b): L=b.stack['layers']; L[0],L[1]=L[1],L[0]; b.save()
neg('LAY-01-N2','the bottom layer is not the background','LAY-01',f,side='lay',must='bottom layer must be the background')
def f(b): b.stack['fps']=12; b.save()
neg('LAY-01-N3','a stack at 12 frames a second','LAY-01',f,side='lay',must='12')
def f(b): b.slayer('frame')['kind']='matte'; b.save()
neg('LAY-01-N4','a layer of a kind nobody defined','LAY-01',f,side='lay',must='matte')
def f(b): b.slayer('frame')['images'].pop(); b.save()
neg('LAY-01-N5','a layer with a picture for 23 of the 24 frames','LAY-01',f,side='lay',must='23 images')
def f(b): b.slayer('hero')['exposure']['layer']='sparks'; b.save()
neg('LAY-01-N6','a character layer that takes its drawings from an effects layer of the sheet','LAY-01',f,side='lay',must='of kind effects')
def f(b): b.stack['colour']='linear16'; b.save()
neg('LAY-01-N7','a colour setting other than sRGB8','LAY-01',f,side='lay',must='linear16')
def f(b): b.stack['layers'].insert(1,dict(name='bg2',kind='background',images=['plates/bg.png']*24)); b.save()
neg('LAY-01-N8','two background layers','LAY-01',f,side='lay',must='one background')
# LAY-02 files
def f(b): edit(b.dir/'plates/frame.png',lambda a:a.__setitem__((40,40),(1,2,3,255)))
neg('LAY-02-N1','one pixel of a layer picture changed after the stack was written','LAY-02',f,side='lay',must='not the one the stack was written for')
def f(b): b.stack['files']['plates/frame.png']=put(b.dir/'plates/frame.png',np.zeros((45,80,4),np.uint8)); b.save()
neg('LAY-02-N2','a layer picture of 80 by 45 on a canvas of 160 by 90','LAY-02',f,side='lay',must='80 by 45')
def f(b): b.stack['files']['plates/frame.png']=put(b.dir/'plates/frame.png',ground()); b.save()
neg('LAY-02-N3','a layer above the bottom whose picture has no alpha channel','LAY-02',f,side='lay',must='no alpha channel')
def f(b): b.sheet_path.write_text(b.sheet_path.read_text()+'\n')
neg('LAY-02-N4','the exposure sheet edited after the stack was written','LAY-02',f,side='lay',must='not the one the stack was written for')
neg('LAY-02-N5','a drawing the sheet points to is missing','LAY-02',lambda b:(b.dir/'drawings/h03.png').unlink(),side='lay',must='missing')
def f(b): edit(b.dir/'drawings/h03.png',lambda a:a.__setitem__((40,40),(1,2,3,255)))
neg('LAY-02-N6','one pixel of a drawing reached through the exposure sheet changed afterwards','LAY-02',f,side='lay',must='layer hero on frames 6 to 7')
# LAY-03 no holes
def f(b): a=cv2.cvtColor(ground(),cv2.COLOR_BGR2BGRA); a[30:40,50:70,3]=0; b.stack['files']['plates/bg.png']=put(b.dir/'plates/bg.png',a); b.save()
neg('LAY-03-N1','a background with a transparent hole of 200 pixels','LAY-03',f,side='lay',must='200 of 14400 pixels')
def f(b): a=cv2.cvtColor(ground(),cv2.COLOR_BGR2BGRA); a[...,3]=254; b.stack['files']['plates/bg.png']=put(b.dir/'plates/bg.png',a); b.save()
neg('LAY-03-N2','a background that is very slightly see-through everywhere (alpha 254 of 255)','LAY-03',f,side='lay',must='14400 of 14400 pixels')
# LAY-04 compositing: a hand-computed picture, and repeatability
d=T/'LAY-04-P1'; bgc=np.zeros((H,W,3),np.uint8); bgc[:]=(200,150,100)                         # red 100, green 150, blue 200
a=blank(); a[:,:50]=(0,50,200,128); a[:,50:100]=(30,20,10,255); a[:,100:]=(255,255,255,0)     # left: red 200, green 50, blue 0 at alpha 128. middle: red 10, green 20, blue 30, opaque. right: white but fully transparent
c=blank(); c[:45]=(255,255,255,64)                                                            # top half: white at alpha 64
st=dict(format='layers-1',shot='LAY-04-P1',canvas=[W,H],colour='sRGB8',fps=24,frames=1,files={'bg.png':put(d/'bg.png',bgc),'a.png':put(d/'a.png',a),'c.png':put(d/'c.png',c)},layers=[dict(name='bg',kind='background',images=['bg.png']),dict(name='a',kind='character',images=['a.png']),dict(name='c',kind='effects',images=['c.png'])])
(d/'stack.json').write_text(json.dumps(st)); px=LY.composite(d/'stack.json',0); got=[tuple(int(x) for x in px[y,x]) for y,x in ((60,20),(60,70),(60,130),(20,20))]
# by hand, out = (top * alpha + under * (255 - alpha) + 127) // 255:   red (200*128 + 100*127 + 127) // 255 = 38427 // 255 = 150;   green (50*128 + 150*127 + 127) // 255 = 25577 // 255 = 100;   blue (0*128 + 200*127 + 127) // 255 = 25527 // 255 = 100
# then white at alpha 64 over (150,100,100):   red (255*64 + 150*191 + 127) // 255 = 45097 // 255 = 176;   green and blue (255*64 + 100*191 + 127) // 255 = 35547 // 255 = 139
want=[(150,100,100),(10,20,30),(100,150,200),(176,139,139)]
report('LAY-04-P1','compositing against values worked out by hand: a half-transparent layer (alpha 128) over the background, an opaque part, a fully transparent part, and a second layer (alpha 64) over the result',got==want and px.shape==(H,W,3) and px.dtype==np.uint8,f"red, green, blue at four places: {got}; by hand {want}; array {px.shape} {px.dtype}")
b=Shot('LAY-04-P2'); p1=LY.composite(b.stack_path,5); p2=LY.composite(b.stack_path,5); p3=LY.composite(b.stack_path,6)
try: LY.composite(b.stack_path,24); refused=False
except ValueError as x: refused='no frame 24' in str(x)
report('LAY-04-P2','the same frame composited twice is the same bytes; another frame is another picture; a frame past the end is refused',p1.tobytes()==p2.tobytes() and p1.tobytes()!=p3.tobytes() and refused,f"frame 5 twice: {'same' if p1.tobytes()==p2.tobytes() else 'DIFFERENT'}; frame 6 differs from frame 5 in {int((p1!=p3).any(axis=2).sum())} pixels; frame 24 refused: {refused}")
b=Shot('LAY-04-N1'); A=b.lay(); real=LY.over; n=[0]
def wobble(dst,src): n[0]+=1; o=real(dst,src); o[0,0,0]=n[0]%251; return o
LY.over=wobble
try: F=b.lay()
finally: LY.over=real
report('LAY-04-N1','a compositor that does not give the same pixels the second time (planted by swapping the blend for one that depends on how often it has run)',v(A,'LAY-04')=='PASS' and v(F,'LAY-04')=='FAIL' and 'different the second time' in said(F,'LAY-04'),f"real blend: LAY-04 {v(A,'LAY-04')}; planted blend: LAY-04 {v(F,'LAY-04')} | {said(F,'LAY-04')}")
neg('LAY-04-N2','frames 6 and 7 cannot be composited because their drawing is gone','LAY-04',lambda b:(b.dir/'drawings/h03.png').unlink(),side='lay',must='2 of 24 frames cannot be composited')
# LAY-05 shown
def f(b): d=b.drawing('h03'); d['sha256']=put(b.dir/d['file'],blank()); b.save()
neg('LAY-05-N1','the sheet shows a character drawing on frames 6 and 7, and that drawing is an empty picture','LAY-05',f,side='lay',must='frames 6 to 7')
def f(b): b.stack['files']['plates/frame.png']=put(b.dir/'plates/frame.png',blank()); b.save()
neg('LAY-05-R1','a layer that is fully transparent for the whole shot','LAY-05',f,side='lay',want='NEEDS REVIEW',must='layer frame (foreground) never puts a visible pixel')
def f(b): a=blank(); a[:]=(0,0,0,255); b.stack['files']['plates/frame.png']=put(b.dir/'plates/frame.png',a); b.save()
b=Shot('LAY-05-R2'); A=b.lay(); f(b); F=b.lay(); hid=sorted(x['observed'].split()[1] for x in F if x['rule']=='LAY-05' and x['verdict']=='NEEDS REVIEW')
report('LAY-05-R2','a fully opaque foreground over everything: the four layers under it never put a visible pixel in the picture, and each is reported',v(A,'LAY-05')=='PASS' and v(F,'LAY-05')=='NEEDS REVIEW' and hid==['bg','clouds','hero','sparks'],f"untouched: LAY-05 {v(A,'LAY-05')}; covered: LAY-05 {v(F,'LAY-05')}, layers reported as never seen: {hid}")

# ================= export and verify (EXPORT-01)
def exported(i): b=Shot(i); m=LY.export(b.stack_path,b.dir/'out'); return b,m,b.dir/'out'/LY.MANIFEST
def xneg(i,name,plant,must):
    b,m,mp=exported(i); a=v(LY.verify(mp),'EXPORT-01'); plant(b); F=LY.verify(mp); z=v(F,'EXPORT-01'); text=' / '.join(x['observed'] for x in F if x['verdict']!='PASS')[:230]
    report(i,name,a=='PASS' and z=='FAIL' and must in text,f'fresh export: EXPORT-01 {a}; with the fault: EXPORT-01 {z} | {text}')
b,m,mp=exported('EXPORT-P1'); F=LY.verify(mp); names=sorted(p.name for p in mp.parent.iterdir()); back=cv2.imread(str(mp.parent/'frame_00005.png'),cv2.IMREAD_UNCHANGED)[...,::-1]; same=back.tobytes()==LY.composite(b.stack_path,5).tobytes()
report('EXPORT-P1','an export holds numbered PNG frames and a manifest, the frames are the composited pictures, and it verifies',v(F,'EXPORT-01')=='PASS' and names==[LY.MANIFEST]+[f'frame_{n:05d}.png' for n in range(24)] and same and m['frames']==24 and m['canvas']==[W,H] and m['fps']==24 and len(m['frame_files'])==24 and m['stack']['sha256']==sha(b.stack_path) and len(m['inputs'])==63 and json.loads(mp.read_text())==m,
       f"EXPORT-01 {v(F,'EXPORT-01')}; {len(names)-1} frames and {LY.MANIFEST}; frame 5 read back equals the composite: {same}; manifest lists {len(m['frame_files'])} frame hashes, the stack hash and {len(m['inputs'])} input hashes (62 pictures and the sheet)")
xneg('EXPORT-N1','an exported frame edited afterwards',lambda b:edit(b.dir/'out/frame_00007.png',lambda a:a.__setitem__((10,10),(0,0,255))),'frame_00007.png: it was changed after the export')
xneg('EXPORT-N2','an exported frame deleted',lambda b:(b.dir/'out/frame_00007.png').unlink(),'missing from the folder: frame_00007.png')
xneg('EXPORT-N3','an extra frame put in the folder',lambda b:shutil.copy(b.dir/'out/frame_00007.png',b.dir/'out/frame_00024.png'),'does not list: frame_00024.png')
xneg('EXPORT-N4','an input drawing edited after the export: the frames are stale',lambda b:edit(b.dir/'drawings/h03.png',lambda a:a.__setitem__((40,40),(1,2,3,255))),'stale')
xneg('EXPORT-N5','the stack file edited after the export: the frames are stale',lambda b:b.stack_path.write_text(b.stack_path.read_text()+'\n'),'stack file stack.json was changed after the export')
xneg('EXPORT-N6','the exposure sheet edited after the export: the frames are stale',lambda b:b.sheet_path.write_text(b.sheet_path.read_text()+'\n'),'the input sheet.json was changed after the export')
def f(b): mp=b.dir/'out'/LY.MANIFEST; m=json.loads(mp.read_text()); m['frame_files'].pop(); m['frames']=23; mp.write_text(json.dumps(m))
xneg('EXPORT-N7','the manifest edited to list one frame fewer than the folder holds',f,'does not list: frame_00023.png')
b=Shot('EXPORT-N8'); a=cv2.cvtColor(ground(),cv2.COLOR_BGR2BGRA); a[30:40,50:70,3]=0; b.stack['files']['plates/bg.png']=put(b.dir/'plates/bg.png',a); b.save()
try: LY.export(b.stack_path,b.dir/'out'); why=''
except LY.StackError as x: why=str(x)
report('EXPORT-N8','a stack that fails its check (a hole in the background) is not exported: nothing is written',why.startswith('the stack fails its check') and 'LAY-03' in why and not (b.dir/'out').exists() and not [p for p in b.dir.iterdir() if p.name.startswith('.export')],f"refused: {why[:150]}; export folder made: {(b.dir/'out').exists()}")
b,m,mp=exported('EXPORT-N9'); before={p.name:sha(p) for p in mp.parent.iterdir()}
try: LY.export(b.stack_path,b.dir/'out'); why=''
except LY.StackError as x: why=str(x)
report('EXPORT-N9','exporting into a folder that already holds files is refused and the files there are left as they were','already holds files' in why and before=={p.name:sha(p) for p in mp.parent.iterdir()},f"refused: {why}; the {len(before)} files there are unchanged: {before=={p.name:sha(p) for p in mp.parent.iterdir()}}")
m2=LY.export(b.stack_path,b.dir/'out2'); report('EXPORT-P2','exporting the same stack twice gives the same frames and the same manifest, byte for byte (the manifest carries no clock time)',m2==m and (b.dir/'out2'/LY.MANIFEST).read_bytes()==mp.read_bytes() and all(sha(b.dir/'out2'/r['file'])==r['sha256'] for r in m['frame_files']),f"manifests equal: {m2==m}; all {len(m['frame_files'])} frames have the same sha256 in both folders")
b=Shot('LAY-CLI'); k=Shot('LAY-CLI-bad'); L=k.stack['layers']; L[2],L[3]=L[3],L[2]; k.save()
c0,o0=cli('finish/layers.py','check',b.stack_path); c1,o1=cli('finish/layers.py','check',k.stack_path); c4,o4=cli('finish/layers.py','export',b.stack_path,b.dir/'out'); c5,o5=cli('finish/layers.py','verify',b.dir/'out'/LY.MANIFEST); c6,o6=cli('finish/layers.py','export',k.stack_path,k.dir/'out'); (b.dir/'out/frame_00003.png').unlink(); c7,o7=cli('finish/layers.py','verify',b.dir/'out'/LY.MANIFEST); c2,o2=cli('finish/layers.py','check')
report('LAY-CLI','the command line: check, export and verify give exit 0 on a good stack; a stack in the wrong order fails check and is not exported; a verify after a frame is deleted fails; wrong use is exit 2',(c0,c1,c4,c5,c6,c7,c2)==(0,1,0,0,1,1,2) and o1[-1].startswith('verdict: FAIL') and o6[-1].startswith('not exported') and not (k.dir/'out').exists(),f"check {c0}, check with wrong order {c1}, export {c4}, verify {c5}, export with wrong order {c6} ({o6[-1][:60]}), verify after deleting a frame {c7}, no arguments {c2}")

# ================= housekeeping
media=sorted(str(p.relative_to(R)) for d in ('finish','regress') for p in (R/d).rglob('*') if p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.gif','.mp4','.mov','.pdf','.tif','.tiff'))
made=sum(1 for p in T.rglob('*.png')); shutil.rmtree(T,ignore_errors=True)
report('HYG-01','the fixtures lived only in the temporary folder: no picture or video sits in finish/ or regress/, and the temporary folder is gone',not media and not T.exists(),f"pictures made for this run: {made}, all in the temporary folder, now removed; media files in finish/ and regress/: {media or 'none'}")
bad=[o for o in OUT if o['state']=='FAIL']
if DEST: DEST.parent.mkdir(parents=True,exist_ok=True); json.dump(dict(total=len(OUT),passed=len(OUT)-len(bad),tests=OUT),open(DEST,'w'),indent=1)
print(f"\nM4 finish suite: {len(OUT)-len(bad)} of {len(OUT)} passed"+(('; FAILED: '+', '.join(o['id'] for o in bad)) if bad else '')); sys.exit(1 if bad else 0)
