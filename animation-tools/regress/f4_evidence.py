"""F4 AND F7 SUITE: picture evidence, sound, lineage and the repair loop.      python3 regress/f4_evidence.py [ONLY]
Everything is made up here and painted, played and recorded in a temporary folder; nothing is kept. No drawing, no person and no story of ours is used.
A planted fault counts as caught only when the rule it is meant for FAILS and did not fail in its control. A control passes only when nothing FAILS in it.
The painter below works out the camera with its own arithmetic and draws from its own code; it shares nothing with the gate it tests.
  f4_evidence.py --paint PLAN MOVEMENT CAMERA ART OUT_DIR [INPUTS]       (used by the runner tests: the painter as a stage of a real project)"""
import sys,json,copy,math,shutil,hashlib,subprocess,tempfile,wave
from pathlib import Path
import numpy as np, cv2
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates')]; sys.path.append(str(R/'regress'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
W,H,RATES=320,240,(24,48)

# ================================================================ a made-up scene
HZ=240; LAST=120                                                     # half a second: samples 0 to 120, 12 frames at 24 and 24 at 48
COL={'torso':[[60,60,170],[190,160,60]],'head':[[150,180,225]],'Lupper':[[60,140,60]],'Lfore':[[40,190,215]],'Lindex':[[210,110,200]],'Lshin':[[140,90,50]],'Lboot':[[30,40,60]]}
BO={k:[[c[1],c[2],c[0]] for c in v] for k,v in COL.items()}
BONES={'torso':('pelvis','chest',.30),'head':('neck','head_top',.20),'Lupper':('Lshoulder','Lelbow',.09),'Lfore':('Lelbow','Lwrist',.08),'Lindex':('Lindex1','Lindex4',.055),'Lshin':('Lknee','Lankle',.11),'Lboot':('Lheel','Ltoe',.10)}
ADA=list(BONES); BOP=['torso','head','Lshin','Lboot','Lfore']
def body(x,parts,swing=None):
    """joints of somebody facing the camera (+z), left hand towards +x. swing: angle of the forearm; None: the arm hangs far out to the left"""
    e=(x+.02,1.12,.28); u=(math.cos(swing or 0),math.sin(swing or 0)); f=lambda d:[e[0]+u[0]*d,e[1]+u[1]*d,e[2]]
    J=dict(pelvis=[x,.92,0],chest=[x,1.38,0],neck=[x,1.55,0],head_top=[x,1.75,0],Lshoulder=[x+.13,1.38,.26],Lelbow=list(e),Lwrist=f(.24),Lindex1=f(.27),Lindex4=f(.41),Lknee=[x+.05,.55,0],Lankle=[x+.05,.2,0],Lheel=[x-.06,.12,.02],Ltoe=[x+.12,.12,.02])
    if swing is None: J.update(Lelbow=[x+.42,1.25,0],Lwrist=[x+.42,1.05,0])
    return {j:J[j] for p in parts for j in BONES[p][:2]}
def camera_row(eye,fov):
    """3 x 4 matrix of a camera that looks along -z, by hand"""
    x,y,z=eye; k=W/2/math.tan(math.radians(fov)/2); return [[k,0,-W/2,W/2*z-k*x],[0,-k,-H/2,H/2*z+k*y],[0,0,-1,z]]
def eye_at(i): return ([.1*i/60,1,4],40) if i<60 else ([.35,1.05,3.4],40)
def scene():
    """-> (movement, camera, picture plan): ada crosses fast with a swinging arm; bo stands, one forearm wholly behind a post; one cut in the middle"""
    S=[dict(i=i,actors=dict(ada=dict(root=dict(p=[-.75+2.2*i/HZ,.92,0],q=[1,0,0,0]),local={},joints=body(-.75+2.2*i/HZ,ADA,2.4-5.5*i/HZ)),bo=dict(root=dict(p=[.75,.92,0],q=[1,0,0,0]),local={},joints=body(.75,BOP)))) for i in range(LAST+1)]
    M=dict(format='motion-3',hz=HZ,samples_n=LAST+1,basis='rh-yup-m',skeletons={a:dict(path=f'{a}.json',sha256=hashlib.sha256(a.encode()).hexdigest(),species='human') for a in('ada','bo')},surfaces=[],objects=[],presence={},samples=S,events=[],
      contacts=[dict(id='boot-on-shin',a=dict(actor='bo',part='Lboot',patch='top'),b=dict(actor='bo',part='Lshin',patch='end'),mode='touch',i=dict(approach=0,acquire=0,hold=[0,LAST],release=LAST),load=dict(claim=None,unit='N'),reason='it is worn')])
    C=dict(format='camera-1',samples={q:[dict(i=i,matrix=camera_row(*eye_at(i))) for i in range(a,b,5)] for q,a,b in(('S1',0,60),('S2',60,120))})
    part=lambda a,p,K:dict(id=f'{a}.{p}',name=p,layer=f'cel-{a}',side=p[0] if p[0] in'LR' else 'C',bone=list(BONES[p][:2]),width=BONES[p][2],colours=K[p])
    P=dict(format='picture-plan-2',fps=[24,[48,1]],size=[W,H],shots=[dict(id='S1',i=[0,60]),dict(id='S2',i=[60,120])],actors=dict(ada=dict(parts=[part('ada',p,COL) for p in ADA]),bo=dict(parts=[part('bo',p,BO) for p in BOP])),
      set=[dict(id='post',layer='ground',points=[[1.0,.6,.2],[1.3,.6,.2],[1.3,1.7,.2],[1.0,1.7,.2]],colours=[[120,120,120]])],light=dict(toward=[-1,1,.3]))
    return M,C,P
def write(folder,name,o): f=Path(folder)/name; f.write_text(json.dumps(o)); return sha(f)
SCENE=('scene','light','effects')                                   # these three are in the picture plan
def ref(id,sha256,version=1,fingerprint=None): return dict(id=id,version=version,fingerprint=fingerprint or 'f-'+sha256[:8],sha256=sha256)
def painter(M,P,art,out,made,layers):
    """returns paint(rate, n, tag, **change) -> a parts-2 record, with its pictures written to out. made: {motion, camera, plan, settings: reference}; layers: {actor or 'set': reference}
    ghost, over, empty: a last touch (function of a picture) to picture and empty plate, to the picture only, to the plate only. cut: (part, share of its length): a gap two pixels each way right across it"""
    made=dict(made,**{k:made['plan'] for k in SCENE}); back=layers['set']; people=sorted({r['id'] for a,r in layers.items() if a!='set'})
    out=Path(out); (out/'i').mkdir(parents=True,exist_ok=True); wrote={}; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    def save(name,a): f=f'i/{name}.png'; ok,b=cv2.imencode('.png',a,[cv2.IMWRITE_PNG_COMPRESSION,1]); (out/f).write_bytes(b.tobytes()); return dict(path=f,sha256=hashlib.sha256(b.tobytes()).hexdigest())
    def plate(s):
        if s not in wrote: k=dict(S1=0,S2=40)[s]; a=np.stack([95+k+20*np.sin(xx/37),150+25*yy/H,175-k+20*np.sin(yy/23)],-1).astype(np.uint8); wrote[s]=(a,save('plate-'+s,a))
        return wrote[s]
    gone=lambda a,i:any(x['state']=='absent' and x['i'][0]<=i<=x['i'][1] for x in M['presence'].get(a,[]))
    def paint(rate,n,tag='ok',drop=(),bare=(),depth={},pixels_depth=None,claim={},forget=(),shift={},colour={},patch=None,when=None,labels=None,flip=(),blob=None,extra=None,draw={},invent=(),ghost=None,over=None,empty=None,cut=None,cut_paint=None):
        i0=n*HZ//rate; s='S1' if i0<60 else 'S2'; eye,fov=eye_at(i0); k=W/2/math.tan(math.radians(fov)/2); px=lambda p:(W/2+k*(p[0]-eye[0])/(eye[2]-p[2]),H/2-k*(p[1]-eye[1])/(eye[2]-p[2]),eye[2]-p[2]); shown=i0 if when is None else when
        J={a:M['samples'][draw.get(a,shown)]['actors'][a]['joints'] for a in P['actors']}; JL={a:M['samples'][draw.get(a,shown if labels is None else labels)]['actors'][a]['joints'] for a in J}
        im=plate(s)[0].copy(); rows=[]
        for q in P.get('set',[]): c=np.array([px(p) for p in q['points']]); rows.append((q['id'],'set',c[:,2].mean(),(xx>=c[:,0].min())&(xx<=c[:,0].max())&(yy>=c[:,1].min())&(yy<=c[:,1].max()),q['colours'],{},c[:,:2].mean(0),40.))
        L=[(p['id'],a,p,J[a],JL[a]) for a,A in P['actors'].items() for p in A['parts']]
        if extra: a,p=extra; q=next(x for x in L if x[0]==p); L.append((p+'-again',a,q[2],{j:[v[0]-.3,v[1]-.25,v[2]] for j,v in q[3].items()},q[4]))
        for i,a,p,Q,QL in L:
            A,B=(np.array(px(Q[j])) for j in p['bone']); dx,dy=shift.get(i,(0,0)); A,B=A+[dx,dy,0],B+[dx,dy,0]; w=p['width']*k*(1/A[2]+1/B[2])/2; d=B[:2]-A[:2]; v=np.clip(((xx-A[0])*d[0]+(yy-A[1])*d[1])/max(d@d,1e-9),0,1)
            rows.append((i,a,(A[2]+B[2])/2,np.hypot(xx-A[0]-v*d[0],yy-A[1]-v*d[1])<=w/2,colour.get(i,(art or {}).get(i,p['colours'])),{j:[round(z,3) for z in px(QL[j])[:2]] for j in p['bone']},(A[:2]+B[:2])/2,np.linalg.norm(d)/2+w/2))
        def lay(D,im,skip,drop=drop):
            ids=np.full((H,W),-1)
            for r in sorted(range(len(rows)),key=lambda r:-(rows[r][2]+D.get(rows[r][0],0))):
                i,a,_,m,c,_,mid,rad=rows[r]
                if i in drop: continue
                ids[m]=r
                if im is None or i in skip: continue
                g=((mid[0]-xx)+(mid[1]-yy))/rad/1.4*(-1 if a in flip else 1); sh=1+(.16*g if a!='set' else 0*g); base=np.array(c[0],float)[None,None]*np.ones((H,W,3))
                if len(c)>1: base[(yy>mid[1])!=(patch==i)]=c[1]
                im[m]=np.clip(base*sh[...,None],0,255)[m]
            return ids
        ids=lay(depth,im,bare); true=lay({},None,(),())
        if pixels_depth is not None: im=plate(s)[0].copy(); lay(pixels_depth,im,bare)
        if blob: cv2.circle(im,blob,7,(0,0,255),-1)
        if cut:
            i,at_=cut; a,p,Q=next((a,p,Q) for j,a,p,Q,_ in L if j==i); A,B=(np.array(px(Q[j])[:2]) for j in p['bone']); d=B-A; n_=np.hypot(*d); v=((xx-A[0])*d[0]+(yy-A[1])*d[1])/n_; z=(np.abs(v-at_*n_)<=2)&(np.abs((xx-A[0])*d[1]-(yy-A[1])*d[0])/n_<=p['width']*k); im[z]=plate(s)[0][z] if cut_paint is None else cut_paint
        bg=plate(s)[0].copy(); keep=[r for r,q in enumerate(rows) if q[1]=='set']; rest=[q[0] for r,q in enumerate(rows) if r not in keep]; lay({},bg,(),rest)
        for g_ in (ghost,over): im=im if g_ is None else g_(im)
        for g_ in (ghost,empty): bg=bg if g_ is None else g_(bg)
        E=[]; O=[]
        for r,(i,a,_,m,_,lm,_,_) in enumerate(rows):
            v=ids==r; t=true==r; known=not i.endswith('-again')
            e=dict(id=i,actor=a,name=i.split('.')[-1],side=next((p['side'] for j,_,p,_,_ in L if j==i),'C'),state='out' if not m.any() else 'occluded' if not t.any() else 'partial' if (m&~t).any() or m[[0,-1]].any() or m[:,[0,-1]].any() else 'visible',occluded_by=[]); e['occluded_by']=sorted({rows[q][0] for q in np.unique(true[m]) if q>=0 and q!=r}); e.update(claim.get(i,{}))
            if known and i not in forget and not gone(a,i0): E.append(e)
            if m.any() and (i not in drop or i in claim): O.append(dict(id=i,amodal=save(f'{tag}-{rate}-{n}-{i}-whole',m.astype(np.uint8)*255),visible=save(f'{tag}-{rate}-{n}-{i}',v.astype(np.uint8)*255) if v.any() else None,layer=layers[a]['id'],landmarks=lm if v.any() or i in invent else {}))
        return dict(format='parts-2',fps=[rate,1],shot=s,frame=n,i=i0,image=dict(save(f'{tag}-{rate}-{n}',im),width=W,height=H),plate=dict(save(f'{tag}-{rate}-{n}-empty',bg),made_from=dict(copy.deepcopy(made),shot=s,frame=n,i=i0,layers=[dict(back)]),removed=list(people)),
            bound_to=dict({x:y['sha256'] for x,y in made.items()},skeleton={a:x['sha256'] for a,x in M['skeletons'].items()},layers=[dict(x) for x in {x['id']:x for x in layers.values()}.values()]),projection=dict(matrix=camera_row(eye,fov),width=W,height=H),
            expected=dict(source='plan+projection',parts=E),observed=dict(source='renderer',observer=dict(name='made-up painter',version='1'),parts=O))
    return paint
def film(docs,out,name,rate):
    """the frames as a lossless video"""
    f=Path(out)/f'{name}-{rate}.mkv'; raw=b''.join(cv2.imread(str(Path(out)/d['image']['path'])).tobytes() for d in docs)
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(rate),'-i','-','-c:v','ffv1','-pix_fmt','bgr0',str(f)],input=raw,check=True); return dict(path=f.name,sha256=sha(f))
def bundle(docs,out,name): return dict(format='rendered-2',rates={str(r):dict(frames=D,video=film(D,out,name,r)) for r,D in docs.items()})
if len(sys.argv)>1 and sys.argv[1]=='--paint':                      # the painter as a stage of a project: art says which colours, and what the compositor leaves out
    plan,mov,cam,art,out=sys.argv[2:7]; P,M,A=(json.loads(Path(f).read_text()) for f in(plan,mov,art)); Path(out).mkdir(parents=True,exist_ok=True); given=json.loads(Path(sys.argv[7]).read_text())
    G=lambda f:next(ref(i,q['sha256'],q['version'],q['fingerprint']) for i,q in given.items() if i.endswith(Path(f).name)); one=G(art); paint=painter(M,P,A.get('colours'),out,dict(motion=G(mov),camera=G(cam),plan=G(plan),settings=G('ground.json')),dict(ada=one,bo=one,set=G('ground.json')))
    D={r:[paint(r,n,drop=A.get('drop',[]),flip=A.get('flip',[])) for n in range(LAST*r//HZ)] for r in RATES}; (Path(out)/'rendered.json').write_text(json.dumps(bundle(D,out,'film'))); sys.exit(0)

import rendered as RD, observer as OB, soundtrack as SN, lineage as LN, repair as RP, policy as PL, gateset as GS, run as RUN, signer as SG, keys as KEYS
from manifest import Manifest,finding_id
T=Path(tempfile.mkdtemp(prefix='f4-')); OUT=[]; ONLY=sys.argv[1] if len(sys.argv)>1 else ''
def report(i,ok,name,detail=''): OUT.append((i,bool(ok))); print(('ok   ' if ok else 'FAIL ')+f'{i:22}{name}  |  {str(detail)[:230]}',flush=True)
fails=lambda F:{(f['rule'],f['entity'],str(f.get('rate')),f['shot']) for f in F if f['verdict']=='FAIL'}
rules=lambda F,v:sorted({f['rule'] for f in F if f['verdict']==v})
def said(F,rule,v='FAIL'): return next((f"{f.get('frames') or ''} {f['observed']}" for f in F if f['rule']==rule and f['verdict']==v),'nothing')
def control(i,name,F,extra=True,detail=''): report(i,bool(F) and not fails(F) and extra,name,f"fails: {sorted(fails(F))[:3] or 'none'}; for a person: {', '.join(rules(F,'NEEDS REVIEW')) or 'nothing'}{'; '+str(detail) if detail else ''}")
def caught(i,name,F,base,rule,entity=None,frame=None):
    new={x for x in fails(F)-fails(base) if x[0]==rule and (entity is None or x[1]==entity)}; hit=[f for f in F if f['verdict']=='FAIL' and f['rule']==rule and (entity is None or f['entity']==entity)]
    where=frame is None or any(f['frames'] and f['frames'][0]<=frame<=f['frames'][1] for f in hit); others=sorted({x[0] for x in fails(F)-fails(base)}-{rule}); report(i,new and where,name,f"{rule}: {said(hit,rule)}"+(f"  (also {', '.join(others)})" if others else ''))

# ================================================================ pictures
if ONLY in('','PIC'):
    PIC=T/'pic'; PIC.mkdir(); M,CAM,P0=scene(); HM,HC=write(PIC,'movement.json',M),write(PIC,'camera.json',CAM); P0.update(motion=dict(sha256=HM),camera=dict(sha256=HC)); HP=write(PIC,'plan.json',P0)
    LAY=dict(ada=ref('cel-ada','a'*64),bo=ref('cel-bo','b'*64),set=ref('ground','c'*64)); MADE=dict(motion=ref('movement',HM),camera=ref('camera',HC),plan=ref('plan',HP),settings=ref('settings','e'*64)); paint=painter(M,P0,None,PIC,MADE,LAY); BASE={r:[paint(r,n) for n in range(LAST*r//HZ)] for r in RATES}; count=0
    record=lambda hp=HP:{x['id']:{k:x[k] for k in('version','fingerprint','sha256')} for x in [*LAY.values(),*dict(MADE,plan=ref('plan',hp)).values()]}
    def judge(change={},plan=None,motion=None,all_=None,edit=None,video=None):
        """the film with some frames painted again: change = {(rate, frame): what is different}; all_: the same for every frame; edit(d, rate): the record changed by hand"""
        global count
        count+=1; tag=f'v{count}'; D={r:[paint(r,n,tag,**all_(r,n)) if all_ else paint(r,n,tag,**change[r,n]) if (r,n) in change else d for n,d in enumerate(L)] for r,L in BASE.items()}; hp=write(PIC,f'plan-{tag}.json',plan) if plan else HP
        if plan or edit: D=copy.deepcopy(D)
        for r,L in D.items():
            for d in L:
                if plan:
                    for k in('plan',*SCENE): d['bound_to'][k]=hp; d['plate']['made_from'][k]=ref('plan',hp)
                if edit: edit(d,r)
        b=bundle(D,PIC,tag)
        if video: video(b,D,tag)
        return RD.check(b,plan or P0,motion or M,CAM,PIC,hashes=dict(motion=HM,camera=HC,plan=hp),layers=record(hp))
    OK=judge(); tip=[BASE[24][n]['observed']['parts'] for n in range(6)]; tip=[next(p for p in q if p['id']=='ada.Lindex')['landmarks']['Lindex4'] for q in tip]; step=max(math.dist(a,b) for a,b in zip(tip,tip[1:]))
    control('PIC-OK','a clean film at two rates: nothing fails, and every rule was applied',OK,{f['rule'] for f in OK}=={r['id'] for r in RD.REGISTRY} and not any(f.get('fault')=='not-applied' for f in OK),f"{sum(f['verdict']=='PASS' for f in OK)} passes")
    report('PIC-UNITS',len({f['key'] for f in OK})==len(OK) and all(f['units'] and not f['missing_units'] and f['evidence']['kind'] in('measured','reviewed') and f['evidence']['sha256'] for f in OK if f['verdict']=='PASS') and len({finding_id(f) for f in OK if f['verdict']=='NEEDS REVIEW'})==sum(f['verdict']=='NEEDS REVIEW' for f in OK) and next(f for f in OK if (f['rule'],f['entity'],f['rate'],f['verdict'])==('RND-03','ada.Lindex','48','PASS'))['units']==[[0,23]],'every line has its own key, and a pass names the exact frames it judged',next(f['key'] for f in OK if f['verdict']=='PASS'))
    report('PIC-OK-FAST',not fails(OK) and step>15,'fast legitimate action is not a jump',f'the finger tip moves up to {step:.0f} pixels between two frames at 24 a second')
    a,b=(cv2.imread(str(PIC/BASE[24][n]['image']['path'])).astype(int) for n in(5,6)); report('PIC-OK-CUT',not fails(OK),'a cut the plan declares is not a jump',f'the picture changes by {np.abs(a-b).mean():.0f} levels over the cut')
    hid=[p for p in BASE[24][0]['expected']['parts'] if p['state']=='occluded']; report('PIC-OK-HIDDEN',[p['id'] for p in hid]==['bo.Lfore'] and not fails(OK),'a forearm wholly behind a post is accounted for',f"{[(p['id'],p['occluded_by']) for p in hid]}")
    # an observer that knows the made-up colours and looks at nothing but the picture. It is lent to this test; it is not on the list of the studio, which is empty
    EYE=PIC/'eye.py'; EYE.write_text('''import sys,json,base64
import numpy as np,cv2
K='''+repr({f'{a}.{p}':C_[p] for a,C_,N in(('ada',COL,ADA),('bo',BO,BOP)) for p in N}|{'post':[[120,120,120]]})+'''
X=cv2.imread(sys.argv[1]).astype(float); D=[]
for i,C in K.items():
    q=[]
    for c in C: c=np.array(c,float); s=(X@c)/(c@c); q.append(np.abs(X-s[...,None]*c).max(-1)+1e3*((s<.82)|(s>1.18)))
    D.append(np.min(q,0))
D=np.array(D); near=D.argmin(0); ok=D.min(0)<=2.5; out=[]
for k,i in enumerate(K):
    m=((near==k)&ok).astype(np.uint8)
    n,L,S,_=cv2.connectedComponentsWithStats(m); m=np.isin(L,[j for j in range(1,n) if S[j,4]>=12]).astype(np.uint8)*255
    if m.any(): out.append(dict(id=i,visible_png=base64.b64encode(cv2.imencode('.png',m)[1].tobytes()).decode(),landmarks={}))
open(sys.argv[2],'w').write(json.dumps(dict(parts=out)))''')
    def launch(job,raw):                                            # stands in for studio/observe.py
        with tempfile.TemporaryDirectory() as d: cv2.imwrite(d+'/picture.png',cv2.imdecode(np.frombuffer(raw,np.uint8),1)); q=subprocess.Popen([sys.executable,'-I',job['script'],'picture.png','seen.json'],cwd=d,env={'PATH':'/usr/bin:/bin'}); job.update(pid=q.pid,exit=q.wait()); return json.loads((Path(d)/'seen.json').read_text())
    raw=lambda d:(PIC/d['image']['path']).read_bytes(); has=lambda i:lambda p:i in p; no=lambda i:lambda p:i not in p; ENTRY=dict(command=[str(EYE)],version='1',code=OB.code_digest(EYE))
    ENTRY['tested']=OB.try_out(ENTRY,[('finger there','control',raw(BASE[24][2]),has('ada.Lindex')),('boot there','control',raw(BASE[24][9]),has('bo.Lboot')),('finger gone','fault',raw(paint(24,2,'t1',drop=['ada.Lindex'])),no('ada.Lindex')),('boot gone','fault',raw(paint(24,9,'t2',bare=['bo.Lboot'])),no('bo.Lboot'))],launch); EYES={'made-up eye':ENTRY}
    P24=copy.deepcopy(P0); P24['fps']=[24]; h24=write(PIC,'plan-24.json',P24); UNITS=[p['id'] for A_ in P0['actors'].values() for p in A_['parts']]+['post']
    clock=lambda d:dict(fps=[24,1],frame=d['frame'],i=d['i'],shot=d['shot'])
    D_o=copy.deepcopy(BASE[24])
    with OB.test_list(EYES):
        for d in D_o:
            for k in('plan',*SCENE): d['bound_to'][k]=h24; d['plate']['made_from'][k]=ref('plan',h24)
            job=OB.begin('made-up eye'); parts=OB.parts_of(launch(job,raw(d)),PIC); d['observed']=dict(source='observer',observer=dict(name='made-up eye',version='1'),parts=parts,receipt=OB.finish(job,raw(d),cv2.imread(str(PIC/d['image']['path'])).tobytes(),clock(d),d['bound_to'],UNITS,parts,job['pid'],job['exit']))
        WATCH=RD.check(bundle({24:D_o},PIC,'watched'),P24,M,CAM,PIC,hashes=dict(motion=HM,camera=HC,plan=h24),layers=record(h24))
        control('PIC-OK-OBSERVED','with an observer the studio ran on every picture itself: every finger, the contact, and the pixels of every part that show, pass',WATCH,all(f['verdict'] in('PASS','NOT APPLICABLE') for f in WATCH if f['rule'] in('RND-14','RND-02')) and not [f for f in WATCH if f['rule']=='RND-11' and f['verdict']=='PASS'],said(WATCH,'RND-02','NEEDS REVIEW'))
        one=D_o[4]; O_=one['observed']; arg=dict(picture_sha256=one['image']['sha256'],clock=clock(one),artifact=one['bound_to'],units=UNITS); T_=lambda o=O_,**k:OB.trusted(o,**dict(arg,**k)); rc=lambda **k:dict(O_,receipt=dict(O_['receipt'],**k)); dep=dict(O_['receipt']['depends'],numpy='0.1')
        tries={'another frame':T_(D_o[5]['observed']),'another moment':T_(clock=dict(clock(one),frame=5)),'other versions':T_(artifact=dict(one['bound_to'],motion='0'*64)),'fewer parts than owed':T_(units=UNITS+['ada.Rboot']),'owed parts not said':T_(units=None),'changed dependency':T_(rc(depends=dep)),'edited parts':T_(dict(O_,parts=O_['parts'][1:])),'other pixels':T_(rc(pixels='0'*64)),'no receipt':T_({k:v for k,v in O_.items() if k!='receipt'})}
        report('OBS-FORGED',T_()[0] and not any(v[0] for v in tries.values()) and len({v[1] for v in tries.values()})==len(tries),'nine observations that do not belong to this picture, each refused for its own reason','; '.join(f'{k}: {v[1]}' for k,v in tries.items()))
        OB._runs.clear(); cold=T_(); job=OB.begin('made-up eye'); OB.finish(job,raw(one),cv2.imread(str(PIC/one['image']['path'])).tobytes(),clock(one),one['bound_to'],UNITS,OB.parts_of(launch(job,raw(one)),PIC),job['pid'],job['exit']); report('OBS-LATER',not cold[0] and T_()[0],'in a later process a record on file counts for nothing until the observer was run again with the same outcome',cold[1])
        eye=EYE.read_text(); EYE.write_text(eye+'\n#'); moved=T_(); EYE.write_text(eye); report('OBS-CHANGED',not moved[0] and T_()[0],'the code of the observer is changed after it was enrolled',moved[1])
    def entry(**k):
        with OB.test_list({'made-up eye':{**ENTRY,**k}}):
            try: OB.begin('made-up eye'); began='it was started'
            except OB.Refused as x: began='refused'
            return began,T_()
    t_=ENTRY['tested']; E_=[entry(tested=None),entry(tested=dict(t_,faults=[])),entry(tested=dict(t_,code='0'*64)),entry(tested=dict(t_,faults=[dict(t_['faults'][0],right=False),t_['faults'][1]]))]
    report('OBS-UNTESTED',all(x[0]=='refused' and not x[1][0] for x in E_),'an enrolled observer with no test record, no planted faults, the record of other code, or a fault it missed is neither started nor believed',[x[1][1] for x in E_])
    off=T_(); q=subprocess.run([sys.executable,'-c',"import sys;sys.path.insert(0,sys.argv[1]);import observer as O\ntry:\n  with O.test_list({'x':{}}): print('lent')\nexcept O.Refused: print('refused',len(O.ENROLLED))",str(R/'studio')],capture_output=True,text=True).stdout.strip()
    report('OBS-NOBODY',not off[0] and q=='refused 0','the list of the studio is empty, and a list for tests cannot be lent outside regress/',f'{off[1]}; {q}')
    rl=judge(edit=lambda d,r:d['observed'].update(source='observer')); report('PIC-RELABELLED',not any(f['verdict']=='PASS' and f['rule'] in('RND-02','RND-11','RND-14') for f in rl) and all(f['evidence']['kind']=='proxy' for f in rl if f['rule']=='RND-14'),'the labels of the renderer, called an observation: nothing passes on them',said(rl,'RND-14','NEEDS REVIEW'))
    only=[f for f in OK if f['rule']=='RND-14']; report('PIC-RENDERER-ONLY',{f['entity'] for f in only}=={'ada.Lindex','boot-on-shin'} and all(f['verdict']=='NEEDS REVIEW' and f['evidence']['kind']=='proxy' for f in only),'the labels of the renderer alone never prove a finger or a contact',said(OK,'RND-14','NEEDS REVIEW'))
    ph=copy.deepcopy(P0); ph['holds']=[dict(actor='ada',i=[15,45],reason='the plan stops on this pose')]; HOLD=judge(plan=ph,all_=lambda r,n:dict(draw=dict(ada=15)) if 15<=n*HZ//r<45 else {})
    control('PIC-OK-HOLD','a declared hold: the repeated drawing is no fault; that the movement goes on under it is for a person',HOLD,'RND-10' in rules(HOLD,'NEEDS REVIEW'))
    two=lambda r,n:dict(draw=dict(ada=n*HZ//r//20*20)); pd=copy.deepcopy(P0); pd['drawings']=dict(ada=list(range(0,LAST,20))); control('PIC-OK-TWOS','a new drawing every second frame, as the plan lists them',judge(plan=pd,all_=two)); caught('PIC-TWOS-UNDECLARED','the same, not listed',judge(all_=two),OK,'RND-10')
    new=[[40,200,200],[40,90,200]]; pr=copy.deepcopy(P0); pr['restyles']=[dict(actor='ada',parts=['ada.torso'],i=[30,LAST],colours=new,reason='the coat catches the light')]; style=lambda r,n:dict(colour={'ada.torso':new}) if n*HZ//r>=30 else {}
    control('PIC-OK-RESTYLE','a change of costume colour the plan declares',judge(plan=pr,all_=style)); caught('PIC-RESTYLE-UNDECLARED','the same change, not declared',judge(all_=style),OK,'RND-07','ada.torso')
    C=lambda i,name,rule,ent=None,frame=None,**k:caught(i,name,judge(**k),OK,rule,ent,frame)
    C('PIC-FINGER','a finger is missing for one frame','RND-03','ada.Lindex',9,change={(48,9):dict(drop=['ada.Lindex'])})
    C('PIC-FINGER-BOTH','the same, and the renderer leaves it out of the expected list too','RND-03','ada.Lindex',9,change={(48,9):dict(drop=['ada.Lindex'],forget=['ada.Lindex'])})
    C('PIC-BOOT-BG','the mask claims a boot and the picture shows the background','RND-02','ada.Lboot',4,change={(24,4):dict(bare=['ada.Lboot'])})
    def doubted(i,name,F,rule,fault,ent=None): hit=[f for f in F if f['rule']==rule and f.get('fault')==fault and (ent is None or f['entity']==ent)]; report(i,hit and not any(f.get('fault')==fault and f['rule']==rule and f['entity']==hit[0]['entity'] for f in OK) and all(f['verdict']=='NEEDS REVIEW' for f in hit) and not any(f['verdict']=='PASS' and f['rule']==rule and f['entity']==hit[0]['entity'] and f['rate']==hit[0]['rate'] for f in F),name,said(hit,rule,'NEEDS REVIEW'))
    at=lambda r,n,f:(lambda d,rate:f(d) if (rate,d['frame'])==(r,n) else None)
    # the empty plate (contract 2.2)
    from_=lambda n,**k:at(24,n,lambda d:d['plate']['made_from'].update(k)); hand=lambda im:cv2.ellipse(im.copy(),(40,60),(16,9),20,0,360,tuple(COL['Lfore'][0]),-1)
    # a person's signed review
    TR,WHO=KEYS.make(T/'reviewers',{'test-reviewer':'reviewer'}); WHO=WHO['test-reviewer']; f_=next(f for f in OK if f['rule']=='RND-14' and f['entity']=='ada.Lindex' and f['rate']=='24'); full=OB.review_of(f_); mine=lambda F:[f for f in F if f['rule']=='RND-14' and f['entity']=='ada.Lindex' and f['rate']=='24' and f['frames']==f_['frames']][0]; put=lambda F,*r:OB.attest(F,[OB.sign_review(x,WHO) for x in r],TR)
    less=dict(full,units=full['units'][:3],pictures={k:v for k,v in full['pictures'].items() if int(k)<3}); a_,b_,c_=mine(put(OK,full)),mine(put(OK,less)),mine(OB.attest(OK,[dict(full,signer='test-reviewer')],TR))
    report('REV-OK',a_['verdict']=='PASS' and a_['evidence']['kind']=='reviewed' and sum(x!=y for x,y in zip(OK,put(OK,full)))==1 and c_['verdict']=='NEEDS REVIEW','a signed review of every frame owed settles that one line; the same words with no signature settle nothing',a_['observed'])
    rate_neutral=dict(f_, unit='frame', rate=24, clock={'i':40}, source_ticks={'4':40})
    other=dict(rate_neutral, rate=48, clock={'i':20}, source_ticks={'4':20})
    signed=OB.sign_review(OB.review_of(rate_neutral),WHO)
    replay=OB.attest([rate_neutral,other],[signed],TR)
    report('REV-RATE-CLOCK',replay[0]['verdict']=='PASS' and replay[1]['verdict']=='NEEDS REVIEW','the same held image at another clock or rate requires fresh review',str([z['verdict'] for z in replay]))
    report('REV-FEWER',b_['verdict']=='NEEDS REVIEW' and OB.spread_out(b_['missing_units'])==set(full['units'][3:]),'a review of three frames of the ones owed settles nothing: the others are named',b_['observed'])
    bare_=judge({(24,4):dict(bare=['ada.Lboot'])}); bad_=next(f for f in bare_ if f['rule']=='RND-02' and f['verdict']=='FAIL'); report('REV-OVER-FAIL',put(bare_,OB.review_of(bad_))==bare_,'a signed review over a measured FAIL changes nothing',bad_['observed'])
    gone_=judge(edit=lambda d,r:d['plate'].pop('made_from')); mis=next(f for f in gone_ if f.get('fault')=='plate-unproven'); swap=dict(full,pictures=dict(full['pictures'],**{'2':'0'*64})); report('REV-MISSING',put(gone_,OB.review_of(mis))==gone_ and mine(put(OK,swap))['verdict']=='NEEDS REVIEW','a review does not stand in for evidence that is owed and missing, nor count for a picture that was not the one looked at',mis['observed'])
    GH=judge({(24,4):dict(ghost=hand)}); report('PIC-PLATE-HAND',[f['frames'] for f in GH if f.get('fault')=='paint-in-plate' and '(40, 60)' in f['observed']]==[[4,4]] and not any(f['verdict']=='PASS' and f['rule']=='RND-11' for f in GH),'an extra hand is drawn in the picture and in the empty plate alike',next((f['observed'] for f in GH if '(40, 60)' in f['observed']),'nothing')); C('PIC-PLATE-HAND-OUT','the same hand in the picture only','RND-11','film',4,change={(24,4):dict(over=hand)})
    C('PIC-PLATE-FRAME','the empty plate of the frame before','RND-11','film',4,edit=at(24,4,lambda d:d.update(plate=copy.deepcopy(BASE[24][3]['plate'])))); C('PIC-PLATE-CAMERA','the empty plate was made with another camera file','RND-11','film',4,edit=from_(4,camera=ref('camera','1'*64)))
    C('PIC-PLATE-LIGHT','the empty plate was made under another light','RND-11','film',4,edit=from_(4,light=ref('plan','2'*64))); C('PIC-PLATE-SHADOW','a shadow lies in the empty plate and not in the picture','RND-11','film',4,change={(24,4):dict(empty=lambda im:np.concatenate([im[:200],(im[200:]*.7).astype(np.uint8)]))})
    C('PIC-PLATE-POST','the post is not in the empty plate','RND-02','post',4,change={(24,4):dict(empty=lambda im:np.tile(im[:,:1],(1,W,1)))}); C('PIC-PLATE-REMOVED','the plate leaves out one layer of somebody and says so','RND-11','film',4,edit=at(24,4,lambda d:d['plate'].update(removed=['cel-ada'])))
    ND=judge(edit=lambda d,r:d['plate'].pop('made_from')); report('PIC-PLATE-UNSAID',not fails(ND) and any(f.get('fault')=='plate-unproven' for f in ND) and not any(f['verdict']=='PASS' and f['rule'] in('RND-02','RND-11') for f in ND),'an empty plate that does not say what it was made from counts for nothing',said(ND,'RND-11','NEEDS REVIEW'))
    def patch_(n,hole): y,x=np.mgrid[0:H,0:W]; m=cv2.imread(str(PIC/next(p for p in BASE[24][n]['observed']['parts'] if p['id']=='ada.torso')['visible']['path']),0)>0; c=np.argwhere(m).mean(0); z=m&(np.hypot(y-c[0],x-c[1])<hole); return z
    zh=patch_(4,5); EM=cv2.imread(str(PIC/BASE[24][4]['plate']['path']))
    def fill(im): im=im.copy(); im[zh]=EM[zh]; return im
    doubted('PIC-HOLE','a small hole in a body, filled with what is behind it: under every limit of share',judge({(24,4):dict(over=fill)}),'RND-02','ambiguous','ada.torso')
    pal=copy.deepcopy(P0); next(p for p in pal['actors']['ada']['parts'] if p['name']=='torso')['colours']=[[100,160,170],[130,160,140]]; PB=judge(plan=pal,all_=lambda r,n:dict(colour={'ada.torso':[[100,160,170],[130,160,140]]})); doubted('PIC-PLATE-PALETTE','a coat in the colour of the background',PB,'RND-02','ambiguous','ada.torso')
    C('PIC-ORDER','the near arm is drawn behind the body','RND-06','ada.torso|ada.Lupper',3,change={(24,3):dict(depth={'ada.Lupper':.6})})
    C('PIC-ORDER-PIXELS','the masks have the order right and the picture has it wrong','RND-06','ada.torso|ada.Lupper',3,change={(24,3):dict(pixels_depth={'ada.Lupper':.6})})
    C('PIC-SWAP','another drawing of the body from one frame on, same place, same colours','RND-05','ada.torso',3,change={(24,n):dict(patch='ada.torso') for n in(3,4,5)})
    C('PIC-JUMP','the head jumps 9 pixels for one frame','RND-04','ada.head',8,change={(48,8):dict(shift={'ada.head':(9,0)})})
    C('PIC-ACTOR-1RATE','somebody is missing in one frame, at one rate only','RND-03','bo.torso',15,change={(48,15):dict(drop=[f'bo.{p}' for p in BOP])})
    C('PIC-FALSE-HIDE','a boot is dropped and reported as hidden behind the body','RND-03','ada.Lboot',2,change={(24,2):dict(drop=['ada.Lboot'],claim={'ada.Lboot':dict(state='occluded',occluded_by=['ada.torso'])})})
    C('PIC-STATE','a forearm behind a post is said to be wholly visible','RND-03','bo.Lfore',4,change={(24,4):dict(claim={'bo.Lfore':dict(state='visible',occluded_by=[])})})
    C('PIC-INVENTED','landmarks are given for the forearm behind the post, which nobody can see','RND-09','bo.Lfore',4,change={(24,4):dict(invent=['bo.Lfore'])})
    na=[f for f in OK if f['verdict']=='NOT APPLICABLE']; report('PIC-HIDDEN-TYPED',{(f['rule'],f['reason']) for f in na if f['entity']=='bo.Lfore'}=={(r,'hidden') for r in('RND-02','RND-04','RND-05','RND-07','RND-09','RND-10')} and all(f['units'] and f['reason'] for f in na),'what cannot be seen is written down as not applicable, with frames and a reason',na and (na[0]['key'],na[0]['observed']))
    away=dict(M,presence=dict(bo=[dict(i=[0,LAST],state='absent',reason='has not come yet')])); C('PIC-ABSENT-DRAWN','somebody the movement says is absent is drawn','RND-03','bo.torso',4,motion=away)
    still=copy.deepcopy(P0); still['holds']=[dict(actor='bo',i=[60,LAST],reason='bo stands and waits')]; ST=judge(plan=still); control('PIC-OK-REAL-HOLD','a real hold, where the movement stands still too, passes',ST,all(f['verdict']=='PASS' for f in ST if f['rule']=='RND-10' and f['entity'].startswith('bo') and f['verdict']!='NOT APPLICABLE'))
    C('PIC-EXTRA','a second forearm is drawn','RND-03','ada.Lfore-again',7,change={(24,7):dict(extra=('ada','ada.Lfore'))})
    C('PIC-UNCLAIMED','something is drawn that no mask accounts for','RND-11','film',7,change={(24,7):dict(blob=(30,215))})
    C('PIC-IDENTITY','one is painted with the colours of the other','RND-07','ada.torso',8,change={(24,n):dict(colour={f'ada.{p}':BO[p] for p in BO}) for n in range(6,12)})
    C('PIC-DRIFT','a costume colour drifts slowly over the shot','RND-07','ada.torso',11,change={(24,n):dict(colour={'ada.torso':[[60+6*(n-5),60+6*(n-5),170-6*(n-5)],[190-6*(n-5),160,60+6*(n-5)]]}) for n in range(6,12)})
    C('PIC-LIGHT','one body is lit from the wrong side','RND-08','ada',4,change={(24,n):dict(flip=['ada']) for n in range(6)})
    C('PIC-STALE','a frame left from an older movement','RND-09','ada.Lfore',9,change={(24,9):dict(when=70)})
    C('PIC-STALE-RELABELLED','the same, with landmarks written from the new movement','RND-09','ada.Lfore',9,change={(24,9):dict(when=70,labels=90)})
    C('PIC-REPEAT','a frame repeated without being declared','RND-10','ada.torso',10,change={(24,10):dict(when=90)})
    C('PIC-CONTACT-GAP','a boot is drawn off the leg it is worn on','RND-14','boot-on-shin',4,change={(24,4):dict(shift={'bo.Lboot':(0,14)})})
    pl=copy.deepcopy(P0); pl['drawings']=dict(ada=[0,60]); C('PIC-LONG-DRAWING','one drawing for the whole shot, listed as a drawing and not as a hold','RND-10','ada',plan=pl,all_=lambda r,n:dict(draw=dict(ada=60*(n*HZ//r>=60))))
    def lose(b,D,tag): b['rates']['48']['frames']=[d for d in D[48] if d['frame']!=20]
    C('PIC-LOST-FRAME','one frame of one rate has no evidence','RND-01','film',20,video=lose)
    pc=copy.deepcopy(P0); del pc['actors']['bo']; C('PIC-NO-CAST','the picture plan leaves somebody out','RND-01','bo',plan=pc)
    C('PIC-OFF-SAMPLE','a frame is made from the sample beside its own','RND-01','film',5,edit=at(24,5,lambda d:d.update(i=d['i']+1))); po=copy.deepcopy(P0); po['fps']=[24,48,50]; C('PIC-RATE','a rate that does not divide the rate of the movement','RND-01','50 a second',plan=po)
    C('PIC-BOUND','one frame is bound to an older movement','RND-13','film',5,edit=at(24,5,lambda d:d['bound_to'].update(motion='0'*64))); C('PIC-LAYER','one frame is made from a layer version that is not on record','RND-13','film',5,edit=at(24,5,lambda d:d['bound_to']['layers'][0].update(version=2,sha256='d'*64)))
    C('PIC-LAYER-VERSION','one layer is named with another version than the record has, and the right bytes','RND-13','film',5,edit=at(24,5,lambda d:d['bound_to']['layers'][0].update(version=901)))
    row=lambda d,s,i:next(p for p in d[s]['parts'] if p['id']==i)
    C('PIC-LAYER-OTHER','a boot is said to come from the layer of the other body','RND-13','film',5,edit=at(24,5,lambda d:row(d,'observed','bo.Lboot').update(layer='cel-ada'))); C('PIC-WRONG-SIDE','a boot is listed as the right boot of the other one','RND-13','film',5,edit=at(24,5,lambda d:row(d,'expected','bo.Lboot').update(actor='ada',side='R',name='Rboot')))
    C('PIC-TRUE-FRAME','frame 1 is called true','RND-01','film',1,edit=at(24,1,lambda d:d.update(frame=True))); C('PIC-GHOST','something is said to be partly behind a thing the plan does not have','RND-03','ada.torso',4,edit=at(24,4,lambda d:row(d,'expected','ada.torso').update(state='partial',occluded_by=['nonexistent'])))
    def elsewhere(d):
        p=row(d,'observed','bo.Lfore'); m,q=(cv2.imread(str(PIC/x['path']),0) for x in(p['amodal'],row(d,'observed','post')['visible'])); y,x=np.where(q>0); n=np.zeros_like(m); n[y.max()-14:y.max()-1,x.min()+1:x.max()-1]=255; assert not (n&m).any(); cv2.imwrite(str(PIC/'elsewhere.png'),n); p['amodal']=dict(path='elsewhere.png',sha256=sha(PIC/'elsewhere.png'))
    C('PIC-HIDDEN-ELSEWHERE','the outline given for the hidden forearm is another shape, elsewhere behind the same post','RND-03','bo.Lfore',4,edit=at(24,4,elsewhere))
    C('PIC-CUT-HAND','the hand is cut off in the picture; every mask is untouched','RND-15','ada.Lfore|ada.Lindex',2,change={(24,2):dict(cut=('ada.Lfore',.83))}); C('PIC-CUT-FOOT','the foot is cut off likewise','RND-15','bo.Lshin|bo.Lboot',2,change={(24,2):dict(cut=('bo.Lshin',1.))})
    doubted('PIC-CUT-WHITE','the cut is painted white: that may be a line of the drawing, so a person looks',judge({(24,2):dict(cut=('bo.Lshin',1.),cut_paint=(255,255,255))}),'RND-15','cut','bo.Lshin|bo.Lboot')
    C('PIC-ONE-SOURCE','the renderer supplies what is expected as well as what is observed','RND-13','film',5,edit=at(24,5,lambda d:d['expected'].update(source='renderer')))
    small_=np.full((H//2,W//2),255,np.uint8); cv2.imwrite(str(PIC/'half.png'),small_); C('PIC-MASK-SIZE','a mask is half the size of the picture','RND-03','ada.torso',5,edit=at(24,5,lambda d:next(p for p in d['observed']['parts'] if p['id']=='ada.torso').update(visible=dict(path='half.png',sha256=sha(PIC/'half.png')))))
    def other(b,D,tag): b['rates']['24']['video']=film([paint(24,n,tag+'o',drop=['ada.Lindex']) if n==8 else d for n,d in enumerate(D[24])],PIC,tag+'o',24)
    C('PIC-VIDEO','the delivered video was made from another version of one frame: a finger is missing in it','RND-12','film',8,video=other)
    def squeezed(b,D,tag): f=PIC/f'{tag}-x264.mp4'; subprocess.run(['ffmpeg','-v','error','-y','-i',str(PIC/b['rates']['24']['video']['path']),'-c:v','libx264','-crf','18','-pix_fmt','yuv420p',str(f)],check=True); b['rates']['24']['video']=dict(path=f.name,sha256=sha(f))
    control('PIC-OK-CODED','a delivered video in an ordinary compressed format',judge(video=squeezed)); C('PIC-FINGER-PAINT','the mask claims a finger and the picture shows the body behind it','RND-07','ada.Lindex',3,change={(24,3):dict(bare=['ada.Lindex'])})
    def slow(b,D,tag): f=PIC/f'{tag}-slow.mkv'; subprocess.run(['ffmpeg','-v','error','-y','-r','20','-i',str(PIC/b['rates']['24']['video']['path']),'-c:v','ffv1',str(f)],check=True); b['rates']['24']['video']=dict(path=f.name,sha256=sha(f))
    C('PIC-CLOCK','the delivered video has the right frames at the wrong speed','RND-12','film',video=slow)
    def late(b,D,tag):
        for r in RATES: v=PIC/f'{tag}-{r}-late.mkv'; subprocess.run(['ffmpeg','-v','error','-y','-i',str(PIC/b['rates'][str(r)]['video']['path']),'-c','copy','-output_ts_offset','1',str(v)],check=True); b['rates'][str(r)]['video']=dict(path=v.name,sha256=sha(v))
    C('PIC-ORIGIN','the delivered video starts one second late and is right from there on','RND-12','film',video=late); ps_=dict(copy.deepcopy(P0),start=dict(seconds=1,reason='a second of black is put before it')); control('PIC-OK-ORIGIN','the same start, given in the plan with a reason',judge(plan=ps_,video=late))
    NP=judge(edit=lambda d,r:d.pop('plate')); report('PIC-NO-PLATE',not fails(NP) and not any(f['rule'] in('RND-02','RND-11') and f['verdict']=='PASS' for f in NP),'without the empty plate the pixels prove less, and that is never a pass',said(NP,'RND-02','NEEDS REVIEW'))
    none=RD.check(dict(format='rendered-2',rates={}),P0,M,CAM,PIC,hashes=dict(motion=HM,camera=HC,plan=HP),layers=record()); report('PIC-EMPTY',all(f['verdict']!='PASS' for f in RD.check({},P0,M,CAM,PIC)) and not any(f['verdict']=='PASS' and f['unit']!='plan' for f in none) and ('RND-01','film','24','S1') in fails(none),'no evidence is never a pass',said(none,'RND-01'))

# ================================================================ sound
if ONLY in('','SND'):
    r_=48000; D_=T/'snd'; D_.mkdir(); rng=np.random.default_rng(7); LEN=2.0
    def hit(f,s): n=int(.09*r_); x=np.arange(n)/r_; g=np.random.default_rng(s); return (np.sin(2*np.pi*f*x)+.5*g.standard_normal(n))*np.exp(-x*55)
    SOUND=dict(step1=hit(180,1),step2=hit(320,2),thud=hit(90,3)); CUES=[dict(id='step1',kind='footstep',t=.3,source='ada',tolerance=.03),dict(id='step2',kind='footstep',t=.8,source='ada',tolerance=.03),dict(id='thud',kind='landing',t=1.2,source='bo',tolerance=.03,event='land')]
    MOV=dict(format='motion-3',hz=HZ,samples_n=481,events=[dict(id='land',kind='fall',actor='bo',i=[264,288],reason='lands')]); SP=dict(format='sound-plan-2',seconds=LEN,sample_rate=r_,rates=[24,48,60],cues=CUES,unheard=[],silences=[dict(t=[1.45,2.0],reason='the plan lets the quiet be heard')],loudness=dict(lufs=-20,tolerance=1))
    def mix(at=None,gain=1.,quiet=1.45,length=LEN):
        x=.0045*np.random.default_rng(7).standard_normal(int(length*r_)); x[int(quiet*r_):]=0
        for i,t in (at or [(c['id'],c['t']) for c in CUES]): s=int(t*r_); x[s:s+len(SOUND[i])]+=.3*SOUND[i][:max(0,len(x)-s)]
        return x*gain
    def wav(name,x):
        f=D_/f'{name}.wav'; w=wave.open(str(f),'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(r_); w.writeframes((np.repeat(np.clip(x,-1,1)[:,None],2,1)*32767).astype('<i2').tobytes()); w.close(); return f
    ref=lambda f,**k:dict(path=f.name,sha256=sha(f),**k); G0=10**((-20-SN.lufs(wav('level',mix())))/20)
    def muxed(name,f): o=D_/f'{name}.mp4'; subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f'color=gray:s=64x36:r=24:d={LEN}','-i',str(f),'-c:v','mpeg4','-c:a','aac','-b:a','256k','-shortest',str(o)],check=True); return o
    n_=0
    def hear(one=None,every=None,plan=None,good=None):
        """three delivered files and the mix. one: the 48 file is this sound instead; every: all three are"""
        global n_
        n_+=1; g=wav(f'm{n_}',good if good is not None else mix(gain=G0)); f=[g,g,g]
        if every is not None: f=[wav(f'e{n_}',every)]*3
        if one is not None: f[1]=one if isinstance(one,Path) else wav(f'o{n_}',one)
        return SN.check(dict(format='soundtrack-1',files=[ref(x,rate=q) for q,x in zip((24,48,60),f)],mix=ref(g)),plan or SP,MOV,D_)
    SOK=hear(); control('SND-OK','three files with every cue in time and an authored silence at the end',SOK,rules(SOK,'NEEDS REVIEW')==['SND-10'])
    report('SND-NOT-LISTENED',[(f['verdict'],f['missing_units']) for f in SOK if f['rule']=='SND-10' and f['entity']=='footstep']==[('NEEDS REVIEW',['step1','step2'])],'nobody has listened yet: never a pass, and the line names the cues',said(SOK,'SND-10','NEEDS REVIEW'))
    coded=hear(one=muxed('coded',wav('src',mix(gain=G0)))); control('SND-OK-CODED','the same mix in a compressed video file',coded)
    ps=dict(SP,cues=[],unheard=[dict(event='land',reason='seen from far away')],silences=[dict(t=[0,LEN],reason='the scene is silent')]); z=np.zeros(int(LEN*r_)); SIL=hear(every=z,plan=ps,good=z); control('SND-OK-SILENT','a film the plan makes silent, with a reason',SIL)
    K=lambda i,name,rule,ent=None,**k:caught(i,name,hear(**k),SOK,rule,ent); times={c['id']:c['t'] for c in CUES}; at=lambda **k:list({**times,**k}.items())
    K('SND-SILENT','three silent files: equal to each other, and wrong','SND-09',every=z); K('SND-SILENT-GAP','three silent files, seen as silence','SND-06',every=z)
    K('SND-MISSING','one cue is missing in every file, and in the mix too','SND-04','step2',every=mix([x for x in at() if x[0]!='step2'],G0),good=mix([x for x in at() if x[0]!='step2'],G0))
    K('SND-LATE','one cue is 90 ms late','SND-04','thud',every=mix(at(thud=1.29),G0),good=mix(at(thud=1.29),G0))
    K('SND-DOUBLE','one cue is heard twice','SND-05','step1',every=mix(at()+[('step1',.5)],G0),good=mix(at()+[('step1',.5)],G0))
    vid=D_/'mute.mp4'; subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f'color=gray:s=64x36:r=24:d={LEN}','-c:v','mpeg4',str(vid)],check=True); K('SND-NO-TRACK','one delivered file has no sound track','SND-01',one=vid)
    shift_=D_/'later.mp4'; subprocess.run(['ffmpeg','-v','error','-y','-i',str(muxed('early',wav('src2',mix(gain=G0)))),'-c','copy','-output_ts_offset','0.5',str(shift_)],check=True); K('SND-ORIGIN','the sound track of one file starts half a second late','SND-01',one=shift_)
    K('SND-OTHER-MIX','one file misses a cue that the mix has','SND-09',one=mix([x for x in at() if x[0]!='step1'],G0)); K('SND-NOISE','something plays through the authored silence','SND-06',every=mix(gain=G0,quiet=LEN))
    c_=mix(gain=G0); c_[int(.31*r_):int(.31*r_)+40]=1.; K('SND-CLIP','full scale for 40 samples','SND-07',every=c_); K('SND-LOUD','the mix is 6 dB too low','SND-08',every=mix(gain=G0/2),good=mix(gain=G0/2)); K('SND-SHORT','the sound ends 0.4 s before the film','SND-02',every=mix(gain=G0,length=1.6))
    pe=copy.deepcopy(SP); pe['cues'][2].pop('event'); K('SND-EVENT','an event of the movement has no cue and no reason','SND-03','land',plan=pe)

# ================================================================ a real project through the real runner
# The lines the lead has to add to studio/run.py, made here in memory (nothing is done once they are in the file): a receipt inside the transaction, and no stage starts from a product without one.
RUN_LINES=[("rid=uuid.uuid4().hex[:12]; POL=PL.POLICY\n","rid=uuid.uuid4().hex[:12]; POL=PL.POLICY\n    import lineage                                              # here, because lineage reads this module\n"),
 (".replace('{stage}',str(stage)); made={}",".replace('{stage}',str(stage)).replace('{inputs}',str(stg/'inputs.json')); made={}"),
 ("probs=m.problems(ins,POL); diag=","probs=m.problems(ins,POL)+lineage.unproven(m,ins,P['stages']); diag="),
 ("a.get('note','').endswith('key '+key) and","a.get('note','').endswith('key '+key) and lineage.proven(m,o['id'],st) and"),
 ("row['attempts']=k+1; sd=stg/f'{sid}-{k+1}'; sd.mkdir()","row['attempts']=k+1; sd=stg/f'{sid}-{k+1}'; sd.mkdir(); began=now(); (stg/'inputs.json').write_text(json.dumps({i:dict(version=m.d['artifacts'][i]['version'],fingerprint=m.d['artifacts'][i]['fp'],sha256=m.d['artifacts'][i]['sha256']) for i in ins}))"),
 ("gen.parent.mkdir(parents=True,exist_ok=True); os.rename(sd,gen)","slip=lineage.write_receipt(m,st,key,rid,row['attempts'],ins,sd,[fmt(x,sd) for x in st['run']],began); gen.parent.mkdir(parents=True,exist_ok=True); os.rename(sd,gen)"),
 ('note=f"stage {sid}; key {key}"','note=f"stage {sid}; receipt {slip}; key {key}"')]
def propose():
    t=Path(RUN.__file__).read_text(); n=0
    if all(w in t for w in('lineage.write_receipt(','lineage.unproven(','lineage.proven(',"'{inputs}'")): return 0      # the runner has them, in its own words
    for a,b in RUN_LINES:
        if b in t: continue
        assert t.count(a)==1,f'studio/run.py has moved on: {a[:60]}'; t=t.replace(a,b); n+=1
    if n: exec(compile(t,RUN.__file__,'exec'),RUN.__dict__)
    return n
propose()
KEYSDIR,PEOPLE=KEYS.make(T/'people',{'test-reviewer':'reviewer','test-owner':'owner'}); SG.TRUST=KEYSDIR
PL.POLICY['gates'].update(rendered={'rendered':RD.RULES},soundtrack={'soundtrack':SN.RULES})        # the lines the lead adds to policy.py and gateset.py, made here in memory
GS.ROUTES.update(rendered={'rendered':(RD.gate,['gates/rendered.py','studio/observer.py'])},soundtrack={'soundtrack':(SN.gate,['gates/soundtrack.py','gates/rendered.py','studio/observer.py'])})
def small(name):
    """a small project: two named assets -> layer -> sheet -> look, three made stages in a row"""
    h=T/name; h.mkdir(); (h/'arm.json').write_text('{"shows":"an arm"}'); (h/'leg.json').write_text('{"shows":"a leg"}'); (h/'join.py').write_text("import sys\nopen(sys.argv[1],'w').write('made of '+''.join(open(p).read() for p in sys.argv[2:]))\n")
    a,l,j=(str(h/f) for f in('arm.json','leg.json','join.py'))
    Q=dict(name=name,source=dict(origin='made up'),stages=[dict(id='art',files=[a,l],kind='data',assets={a:dict(sha256=sha(a),**{'is':'an arm'}),l:dict(sha256=sha(l),**{'is':'a leg'})},department='drawing'),
      dict(id='layer',needs=['art'],run=['{py}',j,'{stage}/layer.txt',a,l],makes=[dict(id='layer',kind='data',path='layer.txt')],department='compositing'),
      dict(id='sheet',needs=['layer'],run=['{py}',j,'{stage}/sheet.txt','{out}/layer.txt'],makes=[dict(id='sheet',kind='data',path='sheet.txt')]),
      dict(id='look',needs=['sheet'],run=['{py}',j,'{stage}/look.txt','{out}/sheet.txt'],makes=[dict(id='look',kind='preview',path='look.txt')])])
    f=h/'project.json'; f.write_text(json.dumps(Q)); return f,h,Q
if ONLY in('','LIN'):
    def fresh(name):
        f,h,Q=small(name); rep,_=RUN.run(str(f),str(h/'out'),quiet=True); m=Manifest(h/'out/manifest.json'); m.record('look','review','PASS',[PL.rec('LOOK','PASS','looked at')],rule_version='review-1',by=PEOPLE['test-reviewer']); return f,h,Q,Manifest(h/'out/manifest.json')
    ck=lambda f,h:LN.check(str(f),str(h/'out'))
    f,h,Q,m=fresh('lin-ok'); LOK=ck(f,h); control('LIN-OK','a project the runner made: lineage read from the runner\'s own record',LOK,not rules(LOK,'NEEDS REVIEW') and {x['rule'] for x in LOK}=={x['id'] for x in LN.REGISTRY} and sum(x['rule']=='LIN-06' for x in LOK)==3)
    def again(i,parents=None,**k): f,h,Q,m=fresh(k['name']); a=m.d['artifacts'][i]; m.register(i,a['kind'],a['path'],parents=[p['id'] for p in a['parents'] if p['id']!=k.get('minus')]+k.get('plus',[]),note=a['note']); return ck(f,h)
    caught('LIN-MISSING-INPUT','the record lists one input fewer than the stage has',again('layer',name='lin-miss',minus='src:leg.json'),LOK,'LIN-01','layer'); caught('LIN-EXTRA-INPUT','the record lists an input the stage does not have',again('sheet',name='lin-extra',plus=['src:leg.json']),LOK,'LIN-01','sheet')
    f,h,Q,m=fresh('lin-loose'); Q['stages'][3]['run'].append('{out}/layer.txt'); f.write_text(json.dumps(Q)); RUN.run(str(f),str(h/'out'),quiet=True); caught('LIN-UNDECLARED','a stage reads a file of a stage it does not say it needs',ck(f,h),LOK,'LIN-01','look')
    f,h,Q,m=fresh('lin-change'); (h/'arm.json').write_text('{"shows":"an arm, redrawn"}'); CH=ck(f,h); caught('LIN-CHANGED','a source file changed after the build',CH,LOK,'LIN-02','src:arm.json'); down={x['entity'] for x in CH if x['rule']=='LIN-03' and x['verdict']=='FAIL'}
    report('LIN-DESCENDANTS',down=={'layer','sheet','look'} and not any(x['rule']=='LIN-03' for x in LOK if x['verdict']=='FAIL'),'one changed source makes everything after it stale, however far down',sorted(down)); caught('LIN-APPROVAL','a signed approval three stages down is void once the source changed',CH,LOK,'LIN-04','look')
    Q['stages'][0]['assets'][str(h/'arm.json')]['sha256']=sha(h/'arm.json'); f.write_text(json.dumps(Q)); RUN.run(str(f),str(h/'out'),quiet=True); control('LIN-OK-REMADE','the change is named in the plan and made again: clear, and the old approval counts for nothing',ck(f,h),not any(z[2]=='VALID' for z in LN.approvals(Manifest(h/'out/manifest.json'))))
    f,h,Q,m=fresh('lin-back'); old=(h/'arm.json').read_bytes(); (h/'arm.json').write_text('{"shows":"something else"}'); RUN.run(str(f),str(h/'out'),quiet=True); (h/'arm.json').write_bytes(old); RUN.run(str(f),str(h/'out'),quiet=True); m2=Manifest(h/'out/manifest.json'); a1,a2=m.d['artifacts']['look'],m2.d['artifacts']['look']
    report('LIN-RESTORED',a1['sha256']==a2['sha256'] and a1['fp']!=a2['fp'] and not any(z[0]=='look' for z in LN.approvals(m2)) and m2.verdict('look','review','review-1') is None,'an input is changed, used, and put back: the same bytes, and the old approval stays dead',f"the file is the same; version {a1['version']} then {a2['version']}, another fingerprint")
    f,h,Q,m=fresh('lin-swap'); shutil.copyfile(h/'leg.json',h/'arm.json'); RUN.run(str(f),str(h/'out'),quiet=True); SW=ck(f,h); caught('LIN-SWAPPED','another valid asset in its place, everything made again with fresh hashes',SW,LOK,'LIN-05','src:arm.json'); report('LIN-SWAPPED-ONLY',rules(SW,'FAIL')==['LIN-05'],'and nothing but the name in the plan gives it away',rules(SW,'FAIL'))
    f,h,Q,m=fresh('lin-hand'); (h/'out/hand.txt').write_text('typed by hand'); m.register('look','preview','hand.txt',parents=[p['id'] for p in m.d['artifacts']['look']['parents']]); BH=ck(f,h); report('LIN-BY-HAND',any(x['rule']=='LIN-06' and x['entity']=='look' and x['verdict']=='NEEDS REVIEW' and x['evidence']['kind']=='proxy' for x in BH),'a file registered by hand afterwards has only after-the-fact hashes',said(BH,'LIN-06','NEEDS REVIEW'))
    # receipts. mend(change) makes the project, unlocks the folder of one version, changes something, locks it again
    recs=lambda F,i:next((x['verdict'],x['observed']) for x in F if x['rule']=='LIN-06' and x['entity']==i)
    def opened(name,i,change,lock=True):
        f,h,Q,m=fresh(name); a=m.d['artifacts'][i]; D=h/'out'/Path(*Path(a['path']).parts[:3]); subprocess.run(['chmod','-R','u+w',str(D)]); change(D,a,h)
        if lock: subprocess.run(['chmod','-R','a-w',str(D)])
        return f,h,Q
    def put(h,edit): q=h/'out/manifest.json'; d=json.loads(q.read_text()); edit(d); q.write_text(json.dumps(d))
    def slip(D,a,h): r=json.loads((D/LN.RECEIPT).read_text()); r['inputs'][0]['sha256']='0'*64; (D/LN.RECEIPT).write_text(json.dumps(r))
    f,h,Q=opened('lin-slip','layer',slip); caught('LIN-RECEIPT-EDITED','the receipt is changed after the run',ck(f,h),LOK,'LIN-06','layer')
    f,h,Q=opened('lin-left','layer',lambda D,a,h:(D/'extra.txt').write_text('put here later')); caught('LIN-LEFTOVER','a file is added to a published version',ck(f,h),LOK,'LIN-06','layer')
    f,h,Q=opened('lin-open','layer',lambda D,a,h:None,lock=False); caught('LIN-UNLOCKED','a published version can be written to',ck(f,h),LOK,'LIN-06','layer')
    # the forgery that got through before: another file in a folder of its own, with the right key and a line in the log, and no receipt of it
    def forge(h,i,whole=False):
        o=h/'out'; m=Manifest(o/'manifest.json',project=h.name); a=m.d['artifacts'][i]; g=Path(a['path']).parts; key=g[2].split('-')[0]; rid='f'*12; D=o/'.store'/g[1]/f'{key}-{rid}-1'; D.mkdir(); (D/g[3]).write_text('never made by any run'); note=a['note']; st=next(s for s in json.loads((h/'project.json').read_text())['stages'] if s['id']==g[1])
        if whole: note=f"stage {g[1]}; receipt {LN.write_receipt(m,st,key,rid,1,[p['id'] for p in a['parents']],D,st['run'],'2000-01-01T00:00:00Z')}; key {key}"
        subprocess.run(['chmod','-R','a-w',str(D)]); m.register(i,a['kind'],str(Path(*g[:2],D.name,g[3])),parents=[p['id'] for p in a['parents']],note=note)
        with open(o/'logs/run.jsonl','a') as l: l.write(json.dumps(dict(runId=rid,stage=g[1],state='RAN'))+'\n')
    f,h,Q,m=fresh('lin-forge'); forge(h,'look'); caught('LIN-FORGED','a product no run made, with the right key and a line in the run log',ck(f,h),LOK,'LIN-06','look')
    f,h,Q,m=fresh('lin-whole'); forge(h,'look',True); WF=recs(ck(f,h),'look'); report('LIN-FORGE-WHOLE',WF[0]=='PASS','KNOWN LIMIT, kept here so that nobody forgets it: whoever can write to the output folder can forge receipt, folder, record and log together, and that passes',WF[1])
    # before drawing and rendering, not only at release: a stage does not start from a product without a good receipt
    f,h,Q,m=fresh('lin-before'); forge(h,'layer'); m=Manifest(h/'out/manifest.json',project=h.name); UP=LN.unproven(m,['sheet'],Q['stages']); (h/'mark.py').write_text("import sys\nopen(sys.argv[1],'w').write('x')\n"); keep=LN.proven
    try: LN.proven=lambda m,i,st:i=='layer' or keep(m,i,st); Q['stages'][2]['run'].append('{out}/layer.txt'); f.write_text(json.dumps(Q)); rep,_=RUN.run(str(f),str(h/'out'),quiet=True)       # the runner is told to leave the forged layer: the next stage still refuses it
    finally: LN.proven=keep
    row={s['stage']:s for s in rep['stages']}; report('LIN-BEFORE',[(x['code'],x['artifact']) for x in UP]==[('BAD RECEIPT','layer')] and row['sheet']['state']=='BLOCKED' and 'BAD RECEIPT layer' in ' '.join(row['sheet']['why']),'a stage does not start from a forged product, one or many stages back',row['sheet']['why'])
    rep,_=RUN.run(str(f),str(h/'out'),quiet=True); AG=ck(f,h); control('LIN-OK-AGAIN','and an ordinary run makes the forged product again and goes on',AG,recs(AG,'layer')[0]=='PASS')
    # an approval, or a check, of older code
    f,h,Q,m=fresh('lin-code'); e_=dict(RD.finding('LOOK','PASS','looked at',entity='look',units=['look'],unit='file',kind='reviewed',artifact=('look','','','')),shot='all'); m.record('look','review','PASS',[e_],rule_version='review-1',by=PEOPLE['test-reviewer']); was_=ck(f,h)
    put(h,lambda d:d['verdicts'][-1]['evidence'][0]['evidence'].update(checker_sha256='0'*64)); Z1=[z for z in LN.approvals(Manifest(h/'out/manifest.json')) if z[0]=='look']; new_=copy.deepcopy(e_); new_['evidence']['checker_sha256']='0'*64; m=Manifest(h/'out/manifest.json'); m.record('look','review','PASS',[new_],rule_version='review-1',by=PEOPLE['test-reviewer']); caught('LIN-CODE','an approval given on evidence of other code than the checker has now, under the same version number',ck(f,h),was_,'LIN-04','look')

if ONLY in('','FIX'):
    REG=RD.REGISTRY+SN.REGISTRY+LN.REGISTRY
    def film_project(name,art):
        h=T/name; h.mkdir(); M,K,P=scene(); P.update(motion=dict(sha256=write(h,'movement.json',M)),camera=dict(sha256=write(h,'camera.json',K))); [p.update(layer='src:art.json') for A in P['actors'].values() for p in A['parts']]; P['set'][0]['layer']='src:ground.json'; write(h,'plan.json',P); (h/'ground.json').write_text('{}'); (h/'art.json').write_text(json.dumps(art)); (h/'settings.json').write_text('{}'); p=[str(h/x) for x in('plan.json','movement.json','camera.json','art.json')]
        Q=dict(name=name,source=dict(origin='made up'),stages=[dict(id='plans',files=p[:3],kind='data',department='planning'),dict(id='art',files=p[3:],kind='data',department='drawing'),dict(id='ground',files=[str(h/'ground.json')],kind='data',department='drawing'),dict(id='other',files=[str(h/'settings.json')],kind='data',department='sound'),
          dict(id='untouched',needs=['other'],run=['{py}','-c',"import sys;open(sys.argv[1],'w').write('x')",'{stage}/x.txt'],makes=[dict(id='untouched',kind='data',path='x.txt')]),
          dict(id='picture',needs=['plans','art','ground'],run=['{py}','{root}/regress/f4_evidence.py','--paint',*p,'{stage}/film','{inputs}'],makes=[dict(id='picture',kind='rendered',path='film/rendered.json')],department='compositing')])
        f=h/'project.json'; f.write_text(json.dumps(Q)); return RP.Project(f,h/'out'),h
    wrong={'colours':{f'ada.{p}':BO[p] for p in ADA if p in BO}}
    # This old partial fixture intentionally has no story coverage, registered
    # character designs or native cel ledger. The shipped production kind must
    # now block it. Exercise picture repair mechanics in a separately scoped
    # test-only part kind, running the real pixel checker, without changing
    # the production rendered route or any release rule.
    G,h=film_project('fix-real-blocked',wrong); rep,_=RUN.run(str(G.file),str(G.out),quiet=True)
    report('FIX-PRODUCTION-COVERAGE',rep['release']['blocked'] and next(s for s in rep['stages'] if s['stage']=='picture')['state']=='BLOCKED','partial fixture cannot enter the real production picture department','COVERAGE blocks')
    part_kind='test-rendered-part'; PL.POLICY['parts'].append(part_kind); PL.POLICY['gates'][part_kind]={'rendered':RD.RULES}; GS.ROUTES[part_kind]={'rendered':(RD.gate,['gates/rendered.py','finish/exposure.py'])}
    G,h=film_project('fix-real',wrong)
    # The project scope is synthetic non-film art evidence. It remains
    # unapproved, and is never a release candidate.
    spec=json.loads(G.file.read_text()); spec['stages'][-1]['makes'][0]['kind']=part_kind
    for st in spec['stages']:
        if 'files' in st: st['assets']={n2:dict(sha256=sha(n2),**{'is':'synthetic checker fixture'}) for n2 in st['files']}
    G.file.write_text(json.dumps(spec)); G=RP.Project(G.file,h/'out')
    dry=RP.repair(RP.through_runner(G),{},G,REG,dry_run=True); o=next(x for x in dry['orders'] if x['fault']=='identity')
    report('FIX-DRY',dry['status']=='PLANNED' and all(x['status'] in('PLANNED','ESCALATED') for x in dry['orders']) and not (h/'out/logs/repair.json').exists() and json.loads((h/'art.json').read_text())==wrong,'a dry run says what would be done and touches nothing',f"{o['rule']} {o['entity']} {o['frames']}: {o['cause']} -> {o['department']}, stage {o['stage']}, undoes {o['invalidates']}, checks {o['gates']}")
    def redraw(o):
        art=h/'art.json'; art.write_text('{}')
        spec=json.loads(G.file.read_text()); next(x for x in spec['stages'] if x['id']=='art')['assets'][str(art)]['sha256']=sha(art); G.file.write_text(json.dumps(spec))
    dry_=[f for f in dry['findings'] if f['rule']=='RND-13']; report('FIX-BOUND',dry_ and all(f['verdict']=='PASS' for f in dry_),'through the runner every layer is tied to the version on record',said(dry_,'RND-13','PASS'))
    kept=Manifest(h/'out/manifest.json').d['artifacts']['untouched']; res=RP.repair(RP.through_runner(G),dict(drawing=redraw),G,REG); now=Manifest(h/'out/manifest.json').d['artifacts']
    report('FIX-OK',res['status']=='NOT READY' and not res['ready'] and res['open'] and res['orders'] and all(x['status']=='REPAIRED' for x in res['orders']) and res['orders'][0]['attempts']==1 and res['orders'][0]['stage']=='art' and now['picture']['version']==2 and now['untouched']==kept,'through the real runner: wrong art is sent to drawing, repaired, made again and checked; other stages stay as they were, and the film is NOT READY while a person has fingers to look at',f"{res['status']} {res['why']}; {len(res['orders'])} order(s); picture is version {now['picture']['version']}, untouched is version {now['untouched']['version']}")
    lin=LN.check(str(G.file),str(G.out)); report('FIX-LINEAGE',not fails(lin),'and the lineage of the repaired project is whole',f"fails: {sorted(fails(lin)) or 'none'}")
    # a person's review of one line holds for that exact file and that version of the check
    m=Manifest(h/'out/manifest.json'); line=lambda:[e for e in m.findings('picture','rendered',rule_version=RD.RULES) if e['rule']=='RND-14' and e['entity']=='ada.Lindex' and e['rate']=='48']; e=line()[0]; n0=len(line()); left=lambda:len(m.findings('picture','rendered',rule_version=RD.RULES)); before=left(); m.resolve('picture','rendered',e['finding'],by=PEOPLE['test-reviewer'],reason='the finger is there in every frame',evidence='frames 0 to 23 at 48'); settled=(left(),len(line()))==(before-1,n0-1)
    (h/'art.json').write_text('{"note":"painted once more"}'); RUN.run(str(G.file),str(G.out),quiet=True); m=Manifest(h/'out/manifest.json'); report('REVIEW-SCOPE',settled and len(line())==n0 and m.verdict('picture','rendered','rnd-next') is None,'a signed review settles one line for this file only: the next version, or a new version of the check, asks again',e['observed'])
    # the sound gate through the real runner: a silent film the plan wants silent, then the same files held to a plan with a cue
    h=T/'fix-sound'; h.mkdir(); (h/'in').mkdir(); w=wave.open(str(h/'in/a.wav'),'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(bytes(96000)); w.close(); q=dict(path='a.wav',sha256=sha(h/'in/a.wav'))
    hm=write(h,'movement.json',dict(format='motion-3',hz=HZ,samples_n=241,events=[])); plan=dict(format='sound-plan-2',motion=dict(sha256=hm),seconds=1.0,sample_rate=48000,rates=[24],cues=[],unheard=[],silences=[dict(t=[0,1.0],reason='the scene is silent')]); write(h,'plan.json',plan); write(h/'in','sound.json',dict(format='soundtrack-1',files=[dict(q,rate=24)],mix=q))
    f=h/'project.json'; f.write_text(json.dumps(dict(name='fix-sound',source=dict(origin='made up'),stages=[dict(id='plans',files=[str(h/'plan.json'),str(h/'movement.json'),str(h/'in/sound.json'),str(h/'in/a.wav')],kind='data'),dict(id='track',needs=['plans'],run=['{py}','-c',"import sys,shutil;[shutil.copy(p,sys.argv[1]) for p in sys.argv[2:]]",'{stage}',str(h/'in/sound.json'),str(h/'in/a.wav')],makes=[dict(id='track',kind='soundtrack',path='sound.json')])])))
    rep,_=RUN.run(str(f),str(h/'out'),quiet=True)
    report('SND-PRODUCTION-COVERAGE',rep['release']['blocked'] and next(s for s in rep['stages'] if s['stage']=='track')['state']=='BLOCKED','partial soundtrack must not enter the actual finishing department','story/voice coverage is absent')
    sound_kind='test-sound-part'; PL.POLICY['parts'].append(sound_kind); PL.POLICY['gates'][sound_kind]={'soundtrack':SN.RULES}; GS.ROUTES[sound_kind]={'soundtrack':(SN.gate,['gates/soundtrack.py','gates/rendered.py','studio/observer.py'])}
    spec=json.loads(f.read_text()); spec['stages'][-1]['makes'][0]['kind']=sound_kind; f.write_text(json.dumps(spec)); isolated=h/'part-out'
    def heard_():
        RUN.run(str(f),str(isolated),quiet=True); m=Manifest(isolated/'manifest.json')
        v=m.verdict('track','soundtrack',SN.RULES) if 'track' in m.d['artifacts'] else None
        return v and v['verdict'],v and v['evidence']
    good,_=heard_(); plan.update(silences=[],cues=[dict(id='bell',kind='bell',t=.5,source='tower')]); write(h,'plan.json',plan); badly,E=heard_(); report('SND-RUNNER',good=='PASS' and badly=='FAIL' and any(e['rule']=='SND-04' and e['verdict']=='FAIL' and e['entity']=='bell' for e in E),'the sound gate judges what the runner put on record, against the plan on record',f'{good}, then {badly}')
    import rigcontract
    blocked=T/'unsigned-ready'; blocked.mkdir(); sheet=blocked/'sheet.json'
    sheet.write_text(json.dumps(dict(format='model-sheet-1',id='sheet',version=1,character='probe',fixture=False,skeleton='humanoid',unit='m',rest={k:.3 for k in rigcontract.HUMANOID})))
    spec=blocked/'project.json'; spec.write_text(json.dumps(dict(name='unsigned-ready',source=dict(origin='synthetic fixture'),stages=[dict(id='given',kind='design',files=[str(sheet)],assets={str(sheet):dict(sha256=sha(sheet),**{'is':'synthetic model sheet'})})])))
    out=blocked/'out'; RUN.run(str(spec),str(out),quiet=True); m=Manifest(out/'manifest.json')
    m.record('design:sheet','design','PASS',[PL.rec('D','PASS','typed unsigned approval')],rule_version='owner-design-1')
    GG=RP.Project(spec,out); r=RP.repair(RP.through_runner(GG),{},GG,[])
    report('FIX-RELEASE-BLOCK',not r['ready'] and r['status']=='NOT READY' and any(x['rule']=='RUN-SOURCE' for x in r['open']) and not any(x['rule']=='D' and x['verdict']=='PASS' for x in r['findings']),'actual runner blocked for source and unsigned design: repair cannot claim ready',r['status'])
    # Use an actual routed synthetic checker. Caller-appended PASS lines
    # carrying a genuine run ID are not sufficient repair evidence.
    PL.POLICY['parts'].append('sheet-check'); PL.POLICY['gates']['sheet-check']={'made-up':'mu-1','test-rendered':'tr-1'}
    GS.ROUTES['sheet-check']={'made-up':(lambda c:[PL.rec('MU','PASS','read')],['gates/rendered.py'])}
    f,hs,Q=small('fix-loop'); Q['stages'][2]['makes'][0]['kind']='sheet-check'; Q['stages']=Q['stages'][:3]; f.write_text(json.dumps(Q)); GL=RP.Project(f,hs/'out'); true=RP.through_runner(GL); n_=[0]
    def world(**k):
        S=dict(bad=[4,7],worse=0,forge=lambda F:F); S.update(k)
        def route(c):
            a=c.m.d['artifacts'][c.id]; at=(c.id,a['sha256'],a['version'],a['fp'])
            def line(rule,ent,bad,fault):
                L=[RD.finding(rule,'FAIL',f'{ent} is wrong',shot='S1',frames=list(bad),entity=ent,units=range(bad[0],bad[1]+1),unit='frame',fault=fault,rate='24',artifact=at)] if bad else []
                good=set(range(9))-(set(range(bad[0],bad[1]+1)) if bad else set())
                return L+[RD.finding(rule,'PASS','right',shot='S1',entity=ent,units=good,unit='frame',rate='24',artifact=at)]
            return line('RND-05','arm',S['bad'],'swap')+line('RND-06','arm|leg',[1,1] if S['worse'] else None,'order')+line('RND-05','leg',None,'')
        GS.ROUTES['sheet-check']['test-rendered']=(route,['gates/rendered.py'])
        def j(o):
            F=true(o)
            # This fixture deliberately redrafts its own original source.
            # A changed source is not authorized by the previous grant. Renew
            # using this throwaway test owner only after runner registration,
            # then run again to independently inspect the fresh repair.
            mm=GL.record()
            if mm is not None and not mm.source_ok():
                mm.source('made up',True,PEOPLE['test-owner'],'synthetic exact-source control only')
                F=true(o)
            return S['forge'](F) if S['bad'] is None else F
        return S,j
    def redo(S,o,**k):
        n_[0]+=1; asset=hs/'arm.json'; asset.write_text(json.dumps(dict(shows='an arm',take=n_[0])))
        # This is an invented test source that is deliberately updated, with
        # its current hash declared; stale source evidence is never accepted.
        Q['stages'][0]['assets'][str(asset)]['sha256']=sha(asset); f.write_text(json.dumps(Q)); S.update(k)
    def loop(worker,name,reg=REG,**k): S,j=world(**k); return RP.repair(j,dict(drawing=lambda o:worker(S,o)),GL,reg,ledger=T/f'{name}.json'),j
    why=lambda res:res['orders'][0]['why']; gave_up=lambda res:res['orders'][0]['status']==res['status']=='ESCALATED' and not res['ready']
    res,_=loop(lambda S,o:redo(S,o,bad=None),'whole'); report('FIX-READY',res['status']=='READY' and res['ready'] and res['orders'][0]['status']=='REPAIRED' and res['orders'][0]['units']==[4,5,6,7],'repaired, checked again on every frame that had failed, nothing open: ready',f"{res['status']} {res['orders'][0]['why']}; open: {[(x['rule'],x['observed']) for x in res['open']]}")
    def forged(i,text,forge,want,worker=lambda S,o:redo(S,o,bad=None)): res,_=loop(worker,i,forge=forge); report(i,gave_up(res) and want in why(res),text,why(res))
    arm=lambda F,g:[y for x in F for y in (g(x) if x['rule']=='RND-05' and x.get('entity')=='arm' else [x])]; ev=lambda x,**k:dict(x,evidence=dict(x['evidence'],**k))
    forged('FIX-FRAME-0','the failure was at frames 4 to 7, and the pass after it is of the same actor at frame 0',lambda F:arm(F,lambda x:[dict(x,units=[[0,0]])]),'not a live routed finding')
    forged('FIX-PART','the pass after it covers three of the four frames',lambda F:arm(F,lambda x:[dict(x,units=[[0,6]])]),'not a live routed finding'); forged('FIX-OTHER-ACTOR','the pass after it is of somebody else',lambda F:arm(F,lambda x:[dict(x,entity='head')]),'no check passes it')
    forged('FIX-WRONG-CHECKER','a PASS from valid but unrelated checker code cannot repair a registered rule',lambda F:arm(F,lambda x:[ev(x,checker='studio/observer.py',checker_sha256=OB.code_digest(R/'studio/observer.py'),checker_version=OB.VERSION)]),'not the checker registered')
    forged('FIX-OLD-VERSION','the pass is of the version before',lambda F:arm(F,lambda x:[ev(x,version=x['evidence']['version']-1)]),'another version of the file'); forged('FIX-OLD-CHECK','the pass is of an earlier version of the check',lambda F:arm(F,lambda x:[ev(x,checker_version='rnd-1')]),'the check has changed'); forged('FIX-OLD-CODE','the pass is of other code under the same version number',lambda F:arm(F,lambda x:[ev(x,checker_sha256='0'*64)]),'the check has changed'); forged('FIX-PROXY','the pass is only what somebody says',lambda F:arm(F,lambda x:[ev(x,kind='proxy')]),'not measured')
    seen_=[]
    def stale_(F): return arm(F,lambda x:[dict(x,run=seen_[0])])
    first=lambda S,o:(seen_.append(o['was']['run']),redo(S,o,bad=None)); forged('FIX-OLD-RUN','the pass is from the run before the repair',stale_,'a run after the repair',first)
    forged('FIX-SAME-FILE','nothing was made again: the file that failed is still there',lambda F:F,'still the version that failed',lambda S,o:S.update(bad=None)); forged('FIX-NOT-RECHECKED','a file made from the repaired one was not checked again',lambda F:[x for x in F if x.get('gate')!='made-up'],'not checked again after the repair: sheet:made-up')
    pair=lambda S,o:redo(S,o,bad=None,worse=0); res,_=loop(pair,'pair',worse=1); a,b=res['orders']; report('FIX-TOGETHER',res['status']=='READY' and a['status']==b['status']=='REPAIRED' and a['rule']!=b['rule'],'one repair cures two failures: each is shown to be repaired',[x['key'] for x in res['orders']])
    res,_=loop(pair,'pair-hush',worse=1,forge=lambda F:[x for x in F if x['rule']!='RND-06']); report('FIX-TOGETHER-HUSH',res['status']=='ESCALATED' and [x['status'] for x in res['orders']]==['REPAIRED','ESCALATED'],'the second failure only stops being reported',res['orders'][1]['why'])
    ask=lambda F:F+[dict(RD.finding('RND-14','NEEDS REVIEW','a person has to look',entity='arm',units=[4],unit='frame',rate='24'),artifact='layer')]
    res,_=loop(lambda S,o:redo(S,o,bad=None),'open',forge=ask); report('FIX-NOT-READY',res['status']=='NOT READY' and not res['ready'] and len(res['open'])==1 and res['orders'][0]['status']=='REPAIRED','a pass, no failure, and one line for a person: the finding is repaired and the stage is not ready',res['why'])
    calls=[]; res,j=loop(lambda S,o:calls.append(o['attempts']),'stuck'); o=res['orders'][0]; report('FIX-STUCK',gave_up(res) and len(calls)==RP.NO_PROGRESS,'a repair that never improves is given up and sent to a reviewer',f"{len(calls)} tries; {o['why']}")
    res=RP.repair(j,dict(drawing=lambda o:calls.append(9)),GL,REG,ledger=T/'stuck.json'); report('FIX-STUCK-AGAIN',res['status']=='ESCALATED' and 9 not in calls,'starting the loop again does not start the count again',why(res))
    res,_=loop(lambda S,o:redo(S,o,bad=[4,S['bad'][1]-1]),'slow',bad=[4,8]); report('FIX-LIMIT',gave_up(res) and res['orders'][0]['attempts']==RP.MAX_ATTEMPTS,'a repair that improves too slowly stops at the limit',why(res))
    res,_=loop(lambda S,o:redo(S,o,bad=None,worse=1),'breaks'); report('FIX-BREAKS',gave_up(res) and any('RND-06' in b for b in res['orders'][0]['broke']),'a repair that breaks another rule is not a repair',why(res))
    reg=copy.deepcopy(REG)
    def loosen(S,o): next(r for r in reg if r['id']=='RND-05')['tolerance']['shape_fail']=0; redo(S,o,bad=None)
    res,_=loop(loosen,'loosen',reg); report('FIX-LOOSEN','limits' in why(res) and gave_up(res),'a worker that changes a limit gets nothing for it',why(res))
    forged('FIX-HUSH','a failure that only stops being reported is not repaired',lambda F:arm(F,lambda x:[]),'no check passes it')
    mk=lambda **k:RP.make_order(dict(dict(rule='RND-04',verdict='FAIL',fault='jump',entity='arm',observed='x',artifact='layer'),**k),GL,REG); a,b,c,d=mk(),mk(rule='XYZ-1'),mk(rule='SND-04',fault='late-cue'),mk(version=7)
    report('FIX-UNKNOWN',a['cause']=='unknown' and a['stage']=='layer' and b['status']==c['status']==d['status']=='ESCALATED','an unregistered cause is unknown, not guessed; no rule, no such department, or an old finding goes to a person',f"{a['cause']}; {b['why']}; {c['why']}; {d['why']}")
    report('FIX-VOIDS',set(a['invalidates'])=={'layer','sheet'},'an order lists everything it undoes',a['invalidates'])
if not ONLY:
    ran={i for i,_ in OUT}; named={n[3:] for r in RD.REGISTRY+SN.REGISTRY+LN.REGISTRY for n in r['controls']+r['faults']}; bare=[r['id'] for r in RD.REGISTRY+SN.REGISTRY+LN.REGISTRY if not r['controls'] or not (r['faults'] or r.get('no_fault_reason'))]
    report('REG',named<=ran and not bare,'every registered rule names a control and a fault that ran here',f"not run: {sorted(named-ran) or 'none'}; without one: {bare or 'none'}")
subprocess.run(['chmod','-R','u+w',str(T)]); shutil.rmtree(T,ignore_errors=True)
bad=[i for i,ok in OUT if not ok]; print(f"\nF4/F7: {len(OUT)-len(bad)} of {len(OUT)} ok"+(f"; FAILED: {', '.join(bad)}" if bad else '')); sys.exit(1 if bad or not OUT else 0)
