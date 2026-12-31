"""D4: the semantic observer's contract and adapter (observer/semantic.py). Made-up arrays only; nothing is written but temporary files.

One line for each case; exit 1 on any failure. Three kinds of case:
  D4-OK-*   controls: a right PASS, or a right NEEDS REVIEW
  D4-F-*    planted faults, each of which has to be caught
  D4-M-*    mutation checks: the named guard of observer/semantic.py is broken in a temporary copy, and the fault case named has to notice.
            A mutation whose text is no longer found in the module fails too, so these cannot quietly stop testing anything.
No observer is enrolled. The cases that go through studio/observer.py lend themselves one with test_list(), which works only from regress/."""
import copy, hashlib, importlib.util, inspect, json, struct, subprocess, sys, tempfile, zlib
from pathlib import Path
import numpy as np, cv2

R=Path(__file__).resolve().parents[1]; MODULE=R/'observer'/'semantic.py'
sys.path.insert(0,str(R/'studio'))
import observer as OB                                    # studio/observer.py (the folder observer/ has the same name, so semantic.py is loaded by its path)
import observe as OBS
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
S0=load(MODULE,'d4_semantic')

# ---------------------------------------------------------------- made-up pictures
W,H=48,40; A_BOX=[6,6,18,20]; B_BOX=[26,8,40,30]; RED=(40,60,200); BLUE=(200,80,30); GREEN=(60,170,60)
def picture(*rects):
    img=np.full((H,W,3),255,np.uint8)
    for (x0,y0,x1,y1),c in rects: img[y0:y1,x0:x1]=c
    return img
BASE=picture((A_BOX,RED),(B_BOX,BLUE)); OTHER=picture((A_BOX,GREEN),(B_BOX,RED)); BLANK=picture()
unit=lambda i,box,question='distinct-region',state='visible':dict(id=i,question=question,place=dict(box=list(box)),state=state)
OWED=[unit('ada.L.hand',A_BOX),unit('ada.R.boot',B_BOX)]
png=lambda img:cv2.imencode('.png',img)[1].tobytes()
def sc(S,img=BASE,frame=3,i=30,fps=24,shot='s1'): return S.scope(png(img),img,shot,frame,i,fps)
def judged(S,img=BASE,owed=OWED,backend='pixel',witnessed=True,edit=None,scope=None,observed=None):
    a,m=S.see(img,backend=backend)
    if edit: edit(a,m)
    s=scope or sc(S,img); return S.bind(a,m,owed,s,observed or s,witnessed=witnessed,why='made-up test')
V=lambda F,rule='SEM-01':{f['entity']:f['verdict'] for f in F if f['rule']==rule}
one=lambda F,rule,entity=None:next(f for f in F if f['rule']==rule and (entity is None or f['entity']==entity))
passes=lambda F:[f"{f['rule']} {f['entity']}" for f in F if f['verdict']=='PASS']
def sound(F,owed=OWED):
    """what must hold of every list of findings, whatever went in"""
    assert all(f['verdict'] in ('PASS','FAIL','NEEDS REVIEW') for f in F),'a verdict outside the contract (NOT APPLICABLE is never given here)'
    assert sorted(f['entity'] for f in F if f['rule']=='SEM-01')==sorted(u['id'] for u in owed),'an owed unit has no line, or two'
    for f in F:
        if f['verdict']=='PASS': assert f['evidence']['kind']=='measured' and f['units'] and not f['missing_units'],f"{f['rule']} {f['entity']} passes without measured evidence of every unit"
        assert set(S0.SCOPE)<=set(f['scope']) and f['evidence']['sha256']==f['scope']['picture_sha256'],'a finding without its exact scope'
    return F
def refused(S,fn,kind=None):
    try: fn()
    except (kind or S.Refused): return True
    return False

# ---------------------------------------------------------------- controls
def ok_pass(S):
    F=sound(judged(S)); s=sc(S)
    assert V(F)=={'ada.L.hand':'PASS','ada.R.boot':'PASS'},V(F)
    assert one(F,'SEM-02')['verdict']=='PASS' and one(F,'SEM-03')['verdict']=='PASS' and one(F,'SEM-03')['extra_units']==[]
    assert all(S.holds_for(f,s) for f in F) and all(s['picture_sha256'] in f['key'] and s['pixels_sha256'] in f['key'] and 's1:3:30@24' in f['key'] for f in F)
    return 'two flat regions where two units are owed, witnessed: both pass on measured evidence scoped to picture, pixels, shot, frame, sample and rate'
def ok_none(S):
    a,m=S.see(BASE); F=sound(judged(S,backend='none'))
    assert a['claims']==[] and a['coverage']['examined']==[] and a['cannot_tell'] and {u['question'] for u in a['unsupported']}==set(S.QUESTIONS)
    assert set(V(F).values())=={'NEEDS REVIEW'} and not passes(F),F
    return 'backend none looks at nothing and says so: every owed unit is NEEDS REVIEW, nothing passes'
def ok_unwitnessed(S):
    F=sound(judged(S,witnessed=False))
    assert not passes(F) and all(f['evidence']['kind']=='proxy' for f in F) and set(V(F).values())=={'NEEDS REVIEW'},F
    assert dict(OB.ENROLLED)=={} and refused(OB,lambda:OB.begin('pixel')) and refused(OB,lambda:OBS.look(None,'pixel',MODULE,'.',{},{},['x']))
    return 'the same right answer without a witnessed run is proxy evidence: NEEDS REVIEW. That is production today: the list of enrolled observers is empty'
def ok_hidden(S):
    F=sound(judged(S,owed=[unit('ada.L.hand',A_BOX,state='occluded'),OWED[1]]))
    f=one(F,'SEM-01','ada.L.hand'); assert f['verdict']=='NEEDS REVIEW' and f['fault']=='not-visible' and V(F)['ada.R.boot']=='PASS',F
    return 'a unit expected to be hidden is not measured: NEEDS REVIEW for a person, while the unit beside it passes'
def ok_pixel(S):
    a,m=S.see(BASE,backend='pixel'); b,_=S.see(BASE.copy(),backend='pixel'); assert S.canon(a)==S.canon(b),'the same pixels gave two answers'
    assert [c['label'] for c in a['claims']]==['region-0','region-1'] and all(S.LABEL.match(c['label']) and c['touches']==[] and c['basis']['kind']=='pixel-measurement' for c in a['claims'])
    assert a['coverage']['examined']==[[0,0,W,H]] and a['coverage']['pixels_examined']==W*H and a['pixels']['sha256']==hashlib.sha256(BASE.tobytes()).hexdigest()
    t,_=S.see(picture(([6,6,18,20],RED),([18,6,30,20],BLUE)),backend='pixel'); assert [c['touches'] for c in t['claims']]==[['region-1'],['region-0']],'two areas that share an edge are not said to touch'
    shaded=BASE.copy(); shaded[0,0]=(250,250,250); u,_=S.see(shaded,backend='pixel'); assert u['claims']==[] and u['cannot_tell'][0]['reason']=='border-not-one-colour' and u['coverage']['background'] is None
    F=sound(S.bind(u,{},OWED,sc(S,shaded),sc(S,shaded),witnessed=True)); assert set(V(F).values())=={'NEEDS REVIEW'} and not passes(F),F
    speck=BASE.copy(); speck[10:12,10]=GREEN; F=sound(judged(S,speck)); assert V(F)['ada.L.hand']!='PASS' and V(F)['ada.R.boot']=='PASS',V(F)
    rgba=np.zeros((H,W,4),np.uint8); rgba[6:20,6:18]=(*RED,255); z,_=S.see(rgba,backend='pixel'); assert [c['region']['box'] for c in z['claims']]==[A_BOX]
    return 'the pixel backend: the same answer twice, opaque labels by position, touching told from apart, and "cannot tell" on a border of two colours; a speck in a region does not pass'
def ok_shape(S):
    sys.path.insert(0,str(R/'gates')); import rendered as RD
    theirs=RD.finding('RND-02','NEEDS REVIEW','x',entity='e',unit='u'); mine=one(judged(S,witnessed=False),'SEM-01')
    assert set(theirs)<=set(mine) and set(theirs['evidence'])<=set(mine['evidence']),sorted(set(theirs)-set(mine))+sorted(set(theirs['evidence'])-set(mine['evidence']))
    r=OB.review_of(mine); assert r['units']==['ada.L.hand'] and r['pictures']=={'ada.L.hand':mine['scope']['picture_sha256']} and r['rate']=='24' and r['clock']['frame']==3
    for fps in (24,[48,1],[24000,1001]):
        c=dict(shot='s1',frame=3,i=30,fps=fps); rec=dict(format='observation-2',picture='a'*64,pixels='b'*64,clock=OB._clock(c))
        assert S.scope_of_receipt(rec)==S.check_scope(dict(picture_sha256='a'*64,pixels_sha256='b'*64,**c)),'the scope of a receipt and the scope of the launcher are spelt differently'
    return 'a finding has every field of a gates/rendered.py finding, studio/observer.py can write the review a person would sign for it, and the rate is spelt as in an obs-2 receipt'

# ---------------------------------------------------------------- planted faults
def f_empty(S):
    s=sc(S); a,m=S.see(BASE,backend='pixel'); hollow=copy.deepcopy(a); hollow['claims']=[]; hollow['coverage']['background']=None
    for name,ans,masks in (('nothing',None,None),('an empty dict',{},{}),('only parts',{'parts':[]},{}),('backend none',S.see(BASE)[0],{}),('no claims and no word on the background',hollow,{})):
        F=sound(S.bind(ans,masks,OWED,s,s,witnessed=True)); assert not passes(F),f'{name}: {passes(F)} passed on an empty answer'
    F=sound(judged(S,BLANK)); assert not passes(F) and set(V(F).values())=={'FAIL'},F
    return 'five empty answers, and a picture with nothing on it: no line of any rule passes'
def f_unsupported(S):
    owed=[unit('ada.L.hand',A_BOX,question='finger-count'),OWED[1]]; F=sound(judged(S,owed=owed)); f=one(F,'SEM-01','ada.L.hand')
    assert f['verdict']=='NEEDS REVIEW' and f['fault']=='unsupported' and f['missing_units']==['ada.L.hand'] and 'NOT APPLICABLE' not in json.dumps(F),f
    return 'a question the backend cannot answer (how many fingers) stays on the list as NEEDS REVIEW; it is not made not applicable and does not pass'
def f_other_picture(S):
    a,m=S.see(BASE,backend='pixel'); sa,sb=sc(S,BASE),sc(S,OTHER)
    honest=sound(S.bind(a,m,OWED,sb,sa,witnessed=True)); forged=sound(S.bind(a,m,OWED,sb,sb,witnessed=True))
    assert one(honest,'SEM-02')['verdict']=='FAIL' and one(honest,'SEM-02')['fault']=='other-picture' and not passes(honest),honest
    assert one(forged,'SEM-02')['verdict']=='FAIL' and one(forged,'SEM-02')['fault']=='other-pixels' and not passes(forged),passes(forged)
    assert not any(S.holds_for(f,sb) for f in judged(S,BASE)) and set(V(judged(S,OTHER)).values())=={'PASS'}
    return 'the answer for picture A is offered for picture B (same size, regions in the same places): refused by the scope of the run, and, when that is forged too, by the pixels the observer says it saw'
def f_other_rate(S):
    a,m=S.see(BASE,backend='pixel'); s24=sc(S,frame=3,i=30,fps=24); s48=sc(S,frame=6,i=30,fps=48); s4=sc(S,frame=4,i=40,fps=24); shot=sc(S,shot='s2')
    for name,s in (('another rate',s48),('another frame',s4),('another shot',shot)):
        F=sound(S.bind(a,m,OWED,s,s24,witnessed=True)); f=one(F,'SEM-02'); assert f['verdict']=='FAIL' and f['fault']=='other-moment' and not passes(F),f'{name}: {passes(F)}'
    F24=judged(S,scope=s24); F48=judged(S,scope=s48)
    assert all(S.holds_for(f,s24) and not S.holds_for(f,s48) and not S.holds_for(f,s4) and not S.holds_for(f,shot) for f in F24) and not {f['key'] for f in F24}&{f['key'] for f in F48}
    return 'the same picture at 48 a second, at the next frame and in another shot: the answer given for frame 3 at 24 is refused, and its findings hold for nothing else'
def f_handed_ids(S):
    for extra in ('expected','units','ids','owed','clock','shot','frame','fps','name','path','labels','geometry','boxes','backend'):
        assert refused(S,lambda:S.observe(dict(S.request(BASE),**{extra:['ada.L.hand']}),'pixel')),f'a request with {extra} was taken'
    assert refused(S,lambda:S.see(BASE,expected=['ada.L.hand']),TypeError) and refused(S,lambda:S.see(BASE,['ada.L.hand']),TypeError) and refused(S,lambda:S.observe(S.request(BASE),'pixel',['ada.L.hand']),TypeError)
    assert list(inspect.signature(S.observe).parameters)==['req','backend'] and list(inspect.signature(S.see).parameters)==['pixels','backend'] and all(list(inspect.signature(b).parameters)==['px'] for b in S.BACKENDS.values())
    class Tagged(np.ndarray): pass
    t=BASE.view(Tagged); t.expected=['ada.L.hand']; assert refused(S,lambda:S.observe(S.request(t),'pixel')) and refused(S,lambda:S.observe(S.request(BASE.astype(np.float32)),'pixel')) and refused(S,lambda:S.observe([BASE,OWED],'pixel'))
    def told(a,m):
        for c,u in zip(a['claims'],OWED): m[u['id']]=m.pop(c['label']); c['label']=u['id']
    F=sound(judged(S,edit=told)); assert one(F,'SEM-02')['verdict']=='FAIL' and not passes(F)
    owed=[unit('region-0',A_BOX),OWED[1]]; F=sound(judged(S,owed=owed),owed); assert one(F,'SEM-02')['fault']=='label-is-owed-id' and not passes(F),F
    return 'expected ids, clock, names or geometry in the request, as an argument, or on the array: refused, there is no field for them. An answer given in the owed ids is refused too'
def f_extra(S):
    third=picture((A_BOX,RED),(B_BOX,BLUE),([4,28,14,36],GREEN)); a,_=S.see(third,backend='pixel'); F=sound(judged(S,third)); f=one(F,'SEM-03')
    extra=[c['label'] for c in a['claims'] if c['region']['box']==[4,28,14,36]]
    assert len(a['claims'])==3 and f['verdict']=='NEEDS REVIEW' and f['fault']=='extra-claim' and f['extra_units']==extra and f['units']==sorted(c['label'] for c in a['claims']) and '[4, 28, 14, 36]' in f['observed'],f
    assert set(V(F).values())=={'PASS'}
    return 'a third region that no unit is owed for is named with its place in extra_units and sent to a person; it is not dropped, and it does not hide in the two that pass'
def f_low_confidence(S):
    for c in (.5,.89,0,0.0):
        F=sound(judged(S,edit=lambda a,m:a['claims'][0].update(confidence=c))); f=one(F,'SEM-01','ada.L.hand'); assert f['verdict']=='NEEDS REVIEW' and f['fault']=='low-confidence' and V(F)['ada.R.boot']=='PASS',(c,f)
    assert V(judged(S,edit=lambda a,m:a['claims'][0].update(confidence=.9)))['ada.L.hand']=='PASS'
    blank=judged(S,BLANK,edit=lambda a,m:a['coverage']['background'].update(confidence=.5)); assert set(V(blank).values())=={'NEEDS REVIEW'},'an unsure statement that nothing is there was taken as proof'
    return 'a claim under the confidence limit decides nothing: NEEDS REVIEW, not PASS; an unsure "nothing is there" does not FAIL either'
def f_mask_outside(S):
    def no_masks(a,m):
        for c in a['claims']: c['region']['mask']=None
        m.clear()
    def low(a,m): no_masks(a,m); a['claims'][1]['region']['box']=[26,8,40,H+5]
    def wide(a,m): no_masks(a,m); a['claims'][1]['region']['box']=[26,8,W+900,30]
    def negative(a,m): no_masks(a,m); a['claims'][1]['region']['box']=[-3,8,40,30]
    def remask(a,m,z): m['region-0']=cv2.imencode('.png',z)[1].tobytes(); a['claims'][0]['region']['mask']['sha256']=hashlib.sha256(m['region-0']).hexdigest()
    def big(a,m): remask(a,m,np.full((H*2,W*2),255,np.uint8))
    def moved(a,m): z=np.zeros((H,W),np.uint8); z[20:34,30:42]=255; remask(a,m,z)
    def swapped(a,m): m['region-0'],m['region-1']=m['region-1'],m['region-0']
    def missing(a,m): del m['region-0']
    assert set(V(judged(S,edit=no_masks)).values())=={'PASS'},'a box alone, inside the picture, is a region reference the schema allows'
    for e in (low,wide,negative,big,moved,swapped,missing):
        F=sound(judged(S,edit=e)); f=one(F,'SEM-02'); assert f['verdict']=='FAIL' and f['fault']=='invalid-answer' and not passes(F),f'{e.__name__}: {passes(F)}'
    return 'a box below, beside or left of the picture, a mask of another size, a mask that is elsewhere than its box, masks swapped or missing: the whole answer is refused and nothing passes'
def f_numbers(S):
    n=0
    for bad in (float('nan'),float('inf'),float('-inf'),True,False,'1.0',None,1.5,-.1,[1.0],np.float64(1.0)):
        F=sound(judged(S,edit=lambda a,m:a['claims'][0].update(confidence=bad))); assert one(F,'SEM-02')['verdict']=='FAIL' and not passes(F),f'confidence {bad!r}: {passes(F)}'; n+=1
    def box(v): return lambda a,m:a['claims'][0]['region'].update(box=v)
    for e in (box([6.0,6,18,20]),box([True,6,18,20]),box(['6',6,18,20]),box([6,6,18]),box((6,6,18,20)),lambda a,m:a['claims'][0]['region'].update(area=True),lambda a,m:a['claims'][0]['region'].update(area=float('nan')),
              lambda a,m:a['coverage']['background'].update(confidence=float('nan')),lambda a,m:a['coverage'].update(pixels_examined=True),lambda a,m:a['pixels'].update(width=float(W))):
        F=sound(judged(S,edit=e)); assert one(F,'SEM-02')['verdict']=='FAIL' and not passes(F),passes(F); n+=1
    s=sc(S); assert all(refused(S,lambda:S.check_scope(dict(s,**k),True)) for k in (dict(frame=True),dict(frame=3.0),dict(i=float('nan')),dict(fps=24.0),dict(fps='24.0'),dict(fps=[24,0]),dict(fps=float('inf')),dict(width=True)))
    return f'{n} answers with NaN, an infinity, a bool, text, a list or a numpy scalar where a number belongs: each refused whole; a scope with such a frame, sample or rate is refused too'
def f_duplicate(S):
    def twice(a,m): a['claims'].append(copy.deepcopy(a['claims'][0]))
    def twice_bare(a,m):
        for c in a['claims']: c['region']['mask']=None
        m.clear(); a['claims'][1]['label']=a['claims'][0]['label']
    def twice_unsupported(a,m): a['unsupported'].append(dict(a['unsupported'][0]))
    for e in (twice,twice_bare,twice_unsupported):
        F=sound(judged(S,edit=e)); assert one(F,'SEM-02')['verdict']=='FAIL' and not passes(F),f'{e.__name__}: {passes(F)}'
    assert refused(S,lambda:judged(S,owed=OWED+[OWED[0]])) and refused(S,lambda:judged(S,owed=[])) and refused(S,lambda:judged(S,owed=None))
    return 'one label on two claims (with masks, and as bare boxes), one question declared unsupported twice: refused. Owed units listed twice, or not at all, are refused before anything is judged'
def f_contradicted(S):
    F=sound(judged(S,BLANK)); assert all(f['verdict']=='FAIL' and f['fault']=='nothing-drawn' for f in F if f['rule']=='SEM-01'),F
    small=picture(([6,6,11,12],RED),(B_BOX,BLUE)); F=sound(judged(S,small)); f=one(F,'SEM-01','ada.L.hand'); assert f['verdict']=='FAIL' and f['fault']=='misplaced' and V(F)['ada.R.boot']=='PASS',f
    near=picture(([6,6,18,17],RED),(B_BOX,BLUE)); f=one(sound(judged(S,near)),'SEM-01','ada.L.hand'); assert f['verdict']=='NEEDS REVIEW' and f['fault']=='extent',f
    return 'nothing drawn where a unit is owed, or paint of quite another extent: FAIL. An extent that is only somewhat off is NEEDS REVIEW'
def f_ambiguous(S):
    halves=picture(([6,6,12,20],RED),([12,6,18,20],GREEN),(B_BOX,BLUE)); F=sound(judged(S,halves)); f=one(F,'SEM-01','ada.L.hand')
    assert f['verdict']=='NEEDS REVIEW' and f['fault']=='ambiguous' and V(F)['ada.R.boot']=='PASS' and len(one(F,'SEM-03')['extra_units'])==2,F
    two=[unit('ada.L.hand',A_BOX),unit('bo.L.hand',A_BOX),OWED[1]]; F=sound(judged(S,owed=two),two)
    assert all(one(F,'SEM-01',i)['verdict']=='NEEDS REVIEW' and one(F,'SEM-01',i)['fault']=='shared-claim' for i in ('ada.L.hand','bo.L.hand')),F
    return 'two regions on the place of one unit, and one region on the place of two units: which is which cannot be told, so NEEDS REVIEW'
def f_not_examined(S):
    only_a=picture((A_BOX,RED)); area=(A_BOX[2]-A_BOX[0])*(A_BOX[3]-A_BOX[1])
    def half(a,m): a['coverage'].update(examined=[[0,0,24,H]],pixels_examined=24*H); a['coverage']['background']['pixels']=24*H-area
    F=sound(judged(S,only_a,edit=half)); f=one(F,'SEM-01','ada.R.boot'); assert f['verdict']=='NEEDS REVIEW' and f['fault']=='not-examined' and V(F)['ada.L.hand']=='PASS',F
    assert one(judged(S,only_a),'SEM-01','ada.R.boot')['verdict']=='FAIL'
    def beyond(a,m): a['coverage'].update(examined=[[0,0,24,H]],pixels_examined=24*H); a['coverage']['background']['pixels']=1
    F=sound(judged(S,edit=beyond)); assert one(F,'SEM-02')['verdict']=='FAIL' and not passes(F)
    return 'an observer that examined only the left half: the unit on the right is NEEDS REVIEW, not FAIL and not PASS; a claim outside what was examined voids the answer'
def f_witness(S):
    for w in ('yes',1,'True',None,[True],(True,'TEST LIST'),np.bool_(True)):
        F=sound(judged(S,witnessed=w)); assert not passes(F) and all(f['evidence']['kind']=='proxy' for f in F),f'witnessed={w!r}: {passes(F)}'
    return 'anything but the plain True of studio/observer.py trusted() as the word that the run was witnessed: proxy evidence, nothing passes'
def f_not_enrolled(S):
    assert refused(S,lambda:S.see(BASE,backend='model'),S.NotEnrolled) and refused(S,lambda:S.see(BASE,backend='human'),S.NotEnrolled)
    try: S.see(BASE,backend='model')
    except S.NotEnrolled as x: assert 'not enrolled' in str(x) and 'not authorized' in str(x)
    assert refused(S,lambda:S.see(BASE,backend='some-model')) and refused(S,lambda:S.see(BASE,backend=None)) and refused(S,lambda:S.see(BASE,backend=['pixel']))
    return 'the slot for a model and the slot for a person refuse plainly (not enrolled, not authorized); an unknown backend is refused'

# ---------------------------------------------------------------- through studio/observer.py and studio/observe.py as they are
def text_png(img):
    """the same picture with a text chunk slipped in before its end"""
    raw=png(img); body=b'units\x00ada.L.hand'; chunk=struct.pack('>I',len(body))+b'tEXt'+body+struct.pack('>I',zlib.crc32(b'tEXt'+body)&0xffffffff)
    return raw[:-12]+chunk+raw[-12:]
def worker(folder,*argv): return subprocess.run([sys.executable,'-I',str(MODULE),*argv],cwd=folder,capture_output=True,text=True)
def obs2(S,out):
    """the real flow: begin, a process of its own on the rewritten picture, parts_of, finish, trusted; then the binder"""
    def launch(job,raw):
        with tempfile.TemporaryDirectory() as d:
            cv2.imwrite(d+'/picture.png',cv2.imdecode(np.frombuffer(raw,np.uint8),1)); q=subprocess.run([sys.executable,'-I',job['script'],*job['command'],'picture.png','seen.json'],cwd=d)
            return json.loads((Path(d)/'seen.json').read_text())
    count=lambda n:lambda parts:len([i for i in parts if i!=S.CARRIER])==n and S.CARRIER in parts
    entry=dict(command=['observer/semantic.py','--backend','pixel'],version=S.VERSION,code=OB.code_digest(MODULE))
    entry['tested']=OB.try_out(entry,[('two regions','control',png(BASE),count(2)),('three regions','control',png(picture((A_BOX,RED),(B_BOX,BLUE),([4,28,14,36],GREEN))),count(3)),
                                      ('one region gone','fault',png(picture((B_BOX,BLUE))),count(1)),('nothing drawn','fault',png(BLANK),count(0))],launch)
    name='pixel regions (made-up enrolment)'; clock=dict(shot='s1',frame=3,i=30,fps=[24,1]); bound=dict(motion='1'*64,camera='2'*64,plan='3'*64); units=[u['id'] for u in OWED]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); (d/'a.png').write_bytes(png(BASE)); (d/'b.png').write_bytes(png(OTHER)); raw=(d/'a.png').read_bytes(); s=S.scope(raw,cv2.imdecode(np.frombuffer(raw,np.uint8),1),'s1',3,30,[24,1]); h=hashlib.sha256(raw).hexdigest()
        with OB.test_list({name:entry}):
            rec=OBS.look(None,name,d/'a.png',d,clock,bound,units,record_receipt=False); ok,why=OB.trusted(rec,h,clock,bound,units)
            F=sound(S.bind_record(rec,d,OWED,s,witnessed=ok,why=why))
            assert ok is True and why.startswith('TEST LIST') and set(V(F).values())=={'PASS'} and one(F,'SEM-02')['verdict']=='PASS' and S.scope_of_receipt(rec['receipt'])=={k:s[k] for k in S.SCOPE},(ok,why,F)
            assert [p['id'] for p in rec['parts']]==['region-0','region-1',S.CARRIER] and rec['receipt']['pixels']==s['pixels_sha256']
            out['D4-OK-OBS2']='run by studio/observe.py look() as an observer lent for this test: the receipt is believed, the whole answer comes back out of the record, and both units pass'
            edited=copy.deepcopy(rec); edited['parts'][-1]['landmarks']['answer']['claims'][0]['confidence']=.99; ok2,why2=OB.trusted(edited,h,clock,bound,units)
            F2=sound(S.bind_record(edited,d,OWED,s,witnessed=ok2,why=why2)); assert ok2 is False and 'not the ones its observer gave' in why2 and not passes(F2),(ok2,why2)
            cut=copy.deepcopy(rec); cut['parts']=cut['parts'][:-1]; F3=sound(S.bind_record(cut,d,OWED,s,witnessed=True,why='forged'))
            rb=(d/'b.png').read_bytes(); sb=S.scope(rb,cv2.imdecode(np.frombuffer(rb,np.uint8),1),'s1',3,30,[24,1]); F4=sound(S.bind_record(rec,d,OWED,sb,witnessed=True,why='forged'))
            ok5,_=OB.trusted(rec,h,dict(clock,frame=6,fps=[48,1]),bound,units)
            assert one(F3,'SEM-02')['verdict']=='FAIL' and not passes(F3) and one(F4,'SEM-02')['fault']=='other-picture' and not passes(F4) and ok5 is False
            out['D4-F-EDITED-RECORD']='a confidence changed in the record after the run is not what the receipt hashed; a record without its answer, or held against another picture or rate, passes nothing'
        ok6,why6=OB.trusted(rec,h,clock,bound,units); assert ok6 is False and 'not enrolled' in why6 and not passes(S.bind_record(rec,d,OWED,s,witnessed=ok6,why=why6))
        def folder(files):
            t=Path(tempfile.mkdtemp(dir=d))
            for k,v in files.items(): (t/k).write_bytes(v)
            return t
        good=folder({'picture.png':png(BASE)}); q=worker(good,'--backend','pixel','picture.png','seen.json'); assert q.returncode==0 and (good/'seen.json').is_file(),q.stderr
        go=('--backend','pixel','picture.png','seen.json')
        tries={'a list of owed parts beside the picture':(folder({'picture.png':png(BASE),'owed.json':b'["ada.L.hand"]'}),go),
               'a third argument':(folder({'picture.png':png(BASE)}),go+('ada.L.hand',)),
               'another file name':(folder({'ada-left-hand.png':png(BASE)}),('--backend','pixel','ada-left-hand.png','seen.json')),
               'a text chunk in the picture':(folder({'picture.png':text_png(BASE)}),go),
               'the model slot':(folder({'picture.png':png(BASE)}),('--backend','model','picture.png','seen.json')),
               'the person slot':(folder({'picture.png':png(BASE)}),('--backend','human','picture.png','seen.json'))}
        for k,(t,argv) in tries.items(): q=worker(t,*argv); assert q.returncode==2 and not (t/'seen.json').exists() and 'refused' in q.stderr,f'{k}: exit {q.returncode} {q.stderr}'
        assert cv2.imdecode(np.frombuffer(text_png(BASE),np.uint8),1) is not None
        out['D4-F-WORKER']='the process itself: a list of owed parts in its folder, a third argument, a telling file name, a text chunk inside the picture, the model slot, the person slot: each exit 2 and no answer'

# ---------------------------------------------------------------- mutation checks
MUTATIONS=[
 ('D4-M-EMPTY','an unanswered unit is passed',[("return 'NEEDS REVIEW','unanswered',","return 'PASS','unanswered',")],f_empty),
 ('D4-M-UNSUPPORTED','unsupported is made not applicable',[("return 'NEEDS REVIEW','unsupported',f'the observer cannot answer","return 'NOT APPLICABLE','unsupported',f'the observer cannot answer")],f_unsupported),
 ('D4-M-OTHER-PICTURE','the pixels the observer saw are not held against the pixels judged',[("if answer['pixels']['sha256']!=S['pixels_sha256']:","if False:")],f_other_picture),
 ('D4-M-OTHER-RATE','the scope of the run is not held against the scope judged',[("if other: return (","if False: return (")],f_other_rate),
 ('D4-M-HANDED-IDS','a request may hold more than pixels',[("or set(req)!={'format','pixels'}:","or not {'format','pixels'}<=set(req):")],f_handed_ids),
 ('D4-M-EXTRA','claims that are not owed are dropped',[("extra=[l for l in labels if l not in used]","extra=[]")],f_extra),
 ('D4-M-LOW-CONFIDENCE','the confidence limit is not applied',[("if c['confidence']<tol['confidence']:","if False:")],f_low_confidence),
 ('D4-M-MASK-OUTSIDE','a box may lie outside the picture (both guards off: the box itself, and the claim against the coverage)',[("if not (0<=x0<x1<=w and 0<=y0<y1<=h):","if not (0<=x0<x1 and 0<=y0<y1):"),("if not _within(b,seen): raise","if False: raise")],f_mask_outside),
 ('D4-M-NUMBERS','a bool or numpy scalar counts as a number',[("if type(x) not in (int,float) or","if not isinstance(x,(int,float)) or")],f_numbers),
 ('D4-M-DUPLICATE','a label may be used twice',[("if len(set(map(str,labels)))!=len(labels):","if False:")],f_duplicate),
 ('D4-M-WITNESS','any truthy word counts as witnessed',[("kind='measured' if witnessed is True else 'proxy'","kind='measured' if witnessed else 'proxy'")],f_witness),
 ('D4-M-CONTRADICTED','nothing drawn where a unit is owed is let through as doubt',[("return 'FAIL','nothing-drawn',","return 'NEEDS REVIEW','nothing-drawn',")],f_contradicted),
]
def mutate(name,edits,case,folder):
    text=MODULE.read_text()
    for old,new in edits:
        if text.count(old)!=1: return False,f'the text to break is found {text.count(old)} times in observer/semantic.py: this check tests nothing'
        text=text.replace(old,new)
    p=Path(folder)/(name.lower().replace('-','_')+'.py'); p.write_text(text); M=load(p,name.lower().replace('-','_'))
    try: case(M)
    except Exception as x: return True,f'{case.__name__} noticed ({type(x).__name__}: {str(x)[:90]})'
    return False,f'{case.__name__} still passes with the guard broken'

CASES=[('D4-OK-PASS',ok_pass),('D4-OK-NONE',ok_none),('D4-OK-UNWITNESSED',ok_unwitnessed),('D4-OK-HIDDEN',ok_hidden),('D4-OK-PIXEL',ok_pixel),('D4-OK-SHAPE',ok_shape),
       ('D4-F-EMPTY',f_empty),('D4-F-UNSUPPORTED',f_unsupported),('D4-F-OTHER-PICTURE',f_other_picture),('D4-F-OTHER-RATE',f_other_rate),('D4-F-HANDED-IDS',f_handed_ids),('D4-F-EXTRA',f_extra),
       ('D4-F-LOW-CONFIDENCE',f_low_confidence),('D4-F-MASK-OUTSIDE',f_mask_outside),('D4-F-NUMBERS',f_numbers),('D4-F-DUPLICATE',f_duplicate),('D4-F-CONTRADICTED',f_contradicted),
       ('D4-F-AMBIGUOUS',f_ambiguous),('D4-F-NOT-EXAMINED',f_not_examined),('D4-F-WITNESS',f_witness),('D4-F-NOT-ENROLLED',f_not_enrolled)]
REAL=('D4-OK-OBS2','D4-F-EDITED-RECORD','D4-F-WORKER')
def registry(S):
    """every rule names controls and faults that are cases of this file, and a function of the module that names the rule"""
    ids={i for i,_ in CASES}|set(REAL); fields=('id','family','purpose','applies_to','inputs','unit','tolerance','tolerance_source','department','severity','controls','faults')
    assert isinstance(S.VERSION,str) and S.VERSION and [r['id'] for r in S.REGISTRY]==['SEM-01','SEM-02','SEM-03','SEM-04','SEM-05']
    for r in S.REGISTRY:
        assert all(r.get(k) not in (None,'',[]) for k in fields),r['id']; assert r['controls'] and r['faults'] and all(x.startswith('d4:') and x[3:] in ids for x in r['controls']+r['faults']),r['id']
        fn=r['checker'].split(':')[1]; assert r['id'] in inspect.getsource(getattr(S,fn)),f"{fn} does not name {r['id']}"
    return f'{len(S.REGISTRY)} rules, each with controls and faults that are cases here and a function that names it'

def main():
    bad=0; n=0
    def say(i,ok,text):
        nonlocal bad,n; n+=1; bad+=not ok; print(f"{'ok  ' if ok else 'FAIL'} {i}  {text}")
    for i,case in CASES+[('D4-OK-REGISTRY',registry)]:
        try: say(i,True,case(S0))
        except Exception as x: say(i,False,f'{type(x).__name__}: {str(x)[:300]}')
    out={}; err='not reached'
    try: obs2(S0,out)
    except Exception as x: err=f'{type(x).__name__}: {str(x)[:300]}'
    for i in REAL: say(i,bool(out.get(i)),out.get(i) or err)
    with tempfile.TemporaryDirectory() as d:
        for name,what,edits,case in MUTATIONS: ok,text=mutate(name,edits,case,d); say(name,ok,f'{what}: {text}')
    print(f'{n-bad} of {n} cases passed'); return 1 if bad else 0
if __name__=='__main__': raise SystemExit(main())
