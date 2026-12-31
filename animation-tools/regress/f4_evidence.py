"""F4 AND F7 SUITE: picture evidence, sound, lineage and the repair loop.      python3 regress/f4_evidence.py [ONLY]
Everything is made up here and painted, played and recorded in a temporary folder; nothing is kept. No drawing, no person and no story of ours is used.
A planted fault counts as caught only when the rule it is meant for FAILS and did not fail in its control. A control passes only when nothing FAILS in it.
The painter below works out the camera with its own arithmetic and draws from its own code; it shares nothing with the gate it tests.
  f4_evidence.py --paint PLAN MOVEMENT ART OUT_DIR       (used by the runner tests: the painter as a stage of a real project)"""
import sys,json,copy,math,shutil,hashlib,subprocess,tempfile,wave
from pathlib import Path
import numpy as np, cv2
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates')]; sys.path.append(str(R/'regress'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
W,H,SEC,RATES=320,240,.5,(24,48)

# ================================================================ a made-up scene
COL={'torso':[[60,60,170],[190,160,60]],'head':[[150,180,225]],'Lupper':[[60,140,60]],'Lfore':[[60,190,210]],'Lindex':[[210,110,200]],'Lshin':[[140,90,50]],'Lboot':[[30,40,60]],'Rfore':[[60,190,210]]}
BO={k:[[c[1],c[2],c[0]] for c in v] for k,v in COL.items()}
BONES={'torso':('pelvis','chest',.30),'head':('neck','head_top',.20),'Lupper':('Lshoulder','Lelbow',.09),'Lfore':('Lelbow','Lwrist',.08),'Lindex':('Lhand','Lindex3',.055),'Lshin':('Lknee','Lankle',.11),'Lboot':('Lheel','Ltoe',.10),'Rfore':('Relbow','Rwrist',.08)}
def body(x,z,swing,parts):
    a=swing; e=(x+.02,1.12,z-.28); u=(math.cos(a),math.sin(a)); f=lambda d:[e[0]+u[0]*d,e[1]+u[1]*d,e[2]]
    J=dict(pelvis=[x,.92,z],chest=[x,1.38,z],neck=[x,1.55,z],head_top=[x,1.75,z],Lshoulder=[x-.13,1.38,z-.26],Lelbow=list(e),Lwrist=f(.24),Lhand=f(.27),Lindex3=f(.41),Lknee=[x-.05,.55,z],Lankle=[x-.05,.2,z],Lheel=[x-.06,.12,z-.02],Ltoe=[x+.12,.12,z-.02],Relbow=[x+.42,1.25,z],Rwrist=[x+.42,1.05,z])
    return {j:J[j] for p in parts for j in BONES[p][:2]}
ADA=[p for p in BONES if p!='Rfore']; BOP=['torso','head','Lshin','Lboot','Rfore']
def scene():
    """-> (movement, picture plan): ada crosses fast with a swinging arm; bo stands, one forearm wholly behind a post; one cut in the middle"""
    S=[dict(t=round(i/240,6),actors=dict(ada=dict(joints=body(-.75+2.2*i/240,0,2.4-5.5*i/240,ADA),facing=[0,0,-1]),bo=dict(joints=body(.75,.6,0,BOP),facing=[0,0,-1]))) for i in range(int(SEC*240)+1)]
    M=dict(format='motion-2',hz=240,seconds=SEC,units='m',skeletons={},surfaces=[],samples=S,contacts=[],events=[])
    part=lambda a,p,C:dict(id=f'{a}.{p}',name=p,side=p[0] if p[0] in'LR' else 'C',bone=list(BONES[p][:2]),width=BONES[p][2],colours=C[p])
    P=dict(format='picture-plan-1',seconds=SEC,rates=list(RATES),size=[W,H],shots=[dict(id='S1',t=[0,.25]),dict(id='S2',t=[.25,.5])],
      cameras=dict(S1=[dict(t=0,eye=[0,1,-4],look=[0,1,0],fov=40,roll=0),dict(t=.25,eye=[.1,1,-4],look=[.1,1,0],fov=40,roll=0)],S2=[dict(t=.25,eye=[.35,1.05,-3.4],look=[.35,1.05,0],fov=40,roll=0),dict(t=.5,eye=[.35,1.05,-3.4],look=[.35,1.05,0],fov=40,roll=0)]),
      actors=dict(ada=dict(parts=[part('ada',p,COL) for p in ADA]),bo=dict(parts=[part('bo',p,BO) for p in BOP])),
      set=[dict(id='post',points=[[1.0,.6,-.2],[1.22,.6,-.2],[1.22,1.7,-.2],[1.0,1.7,-.2]],colours=[[120,120,120]])],light=dict(toward=[-1,1,-.3]))
    return M,P
def painter(M,P,art,out):
    """returns paint(rate, n, tag, **change) -> a parts-1 record, with its pictures written to out"""
    out=Path(out); (out/'i').mkdir(parents=True,exist_ok=True); wrote={}; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    def save(name,a): f=f'i/{name}.png'; ok,b=cv2.imencode('.png',a,[cv2.IMWRITE_PNG_COMPRESSION,1]); (out/f).write_bytes(b.tobytes()); return dict(path=f,sha256=hashlib.sha256(b.tobytes()).hexdigest())
    empty=save('none',np.zeros((H,W),np.uint8))
    def plate(s):
        if s not in wrote: k=dict(S1=0,S2=40)[s]; a=np.stack([95+k+20*np.sin(xx/37),150+25*yy/H,175-k+20*np.sin(yy/23)],-1).astype(np.uint8); wrote[s]=(a,save('plate-'+s,a))
        return wrote[s]
    def paint(rate,n,tag='ok',drop=(),bare=(),depth={},pixels_depth=None,claim={},shift={},colour={},patch=None,when=None,labels=None,flip=(),blob=None,extra=None,draw={}):
        t=n/rate; s=next(q for q in P['shots'] if q['t'][0]<=t+1e-9<q['t'][1]); C=P['cameras'][s['id']]; u=(t-C[0]['t'])/(C[1]['t']-C[0]['t']); eye=[a+(b-a)*u for a,b in zip(C[0]['eye'],C[1]['eye'])]; k=W/2/math.tan(math.radians(C[0]['fov'])/2)
        px=lambda p:(W/2+k*(p[0]-eye[0])/(p[2]-eye[2]),H/2-k*(p[1]-eye[1])/(p[2]-eye[2]),p[2]-eye[2])
        J={a:M['samples'][int(round((draw.get(a,when if when is not None else t))*240))]['actors'][a]['joints'] for a in M['samples'][0]['actors']}; JL={a:M['samples'][int(round((draw.get(a,labels if labels is not None else when if when is not None else t))*240))]['actors'][a]['joints'] for a in J}
        im,pl=plate(s['id']); im=im.copy(); rows=[]
        for q in P.get('set',[]): c=np.array([px(p) for p in q['points']]); rows.append((q['id'],'set',c[:,2].mean(),(xx>=c[:,0].min())&(xx<=c[:,0].max())&(yy>=c[:,1].min())&(yy<=c[:,1].max()),q['colours'],{},c[:,:2].mean(0),40.))
        L=[(p['id'],a,p,J[a],JL[a]) for a,A in P['actors'].items() for p in A['parts']]
        if extra: a,p=extra; q=next(x for x in L if x[0]==p); L.append((p+'-again',a,q[2],{j:[v[0]-.3,v[1]-.25,v[2]] for j,v in q[3].items()},q[4]))
        for i,a,p,Q,QL in L:
            A,B=(np.array(px(Q[j])) for j in p['bone']); dx,dy=shift.get(i,(0,0)); A,B=A+[dx,dy,0],B+[dx,dy,0]; w=p['width']*k*(1/A[2]+1/B[2])/2; d=B[:2]-A[:2]; v=np.clip(((xx-A[0])*d[0]+(yy-A[1])*d[1])/max(d@d,1e-9),0,1)
            rows.append((i,a,(A[2]+B[2])/2,np.hypot(xx-A[0]-v*d[0],yy-A[1]-v*d[1])<=w/2,colour.get(i,(art or {}).get(i,p['colours'])),{j:[round(z,3) for z in px(QL[j])[:2]] for j in p['bone']},(A[:2]+B[:2])/2,np.linalg.norm(d)/2+w/2))
        def lay(D,im,skip):
            ids=np.full((H,W),-1)
            for r in sorted(range(len(rows)),key=lambda r:-(rows[r][2]+D.get(rows[r][0],0))):
                i,a,_,m,c,_,mid,rad=rows[r]
                if i in drop: continue
                ids[m]=r
                if i in skip: continue
                g=((mid[0]-xx)+(mid[1]-yy))/rad/1.4*(-1 if a in flip else 1); sh=1+(.16*g if a!='set' else 0*g); base=np.array(c[0],float)[None,None]*np.ones((H,W,3))
                if len(c)>1: low=(yy>mid[1])!=(patch==i); base[low]=c[1]
                im[m]=np.clip(base*sh[...,None],0,255)[m]
            return ids
        ids=lay(depth,im,bare); near=sorted(range(len(rows)),key=lambda r:-(rows[r][2]+depth.get(rows[r][0],0)))
        if pixels_depth is not None: im=plate(s['id'])[0].copy(); lay(pixels_depth,im,bare)
        if blob: cv2.circle(im,blob,7,(0,0,255),-1)
        E=[]
        for r,(i,a,_,m,_,lm,_,_) in enumerate(rows):
            v=ids==r; e=dict(id=i,actor=a,name=i.split('.')[-1],side='C',mask=save(f'{tag}-{rate}-{n}-{i}',v.astype(np.uint8)*255) if v.any() else empty,order=near.index(r),landmarks=lm,expected='visible',occluded_by=[])
            if not m.any(): e['expected']='out'
            elif not v.any() and i not in drop: e.update(expected='occluded',occluded_by=sorted({rows[q][0] for q in np.unique(ids[m]) if q>=0}))
            if i in claim: e.update(claim[i])
            E.append(e)
        return dict(format='parts-1',image=dict(save(f'{tag}-{rate}-{n}',im),width=W,height=H),plate=pl,frame=n,t=round(t,6),parts=E)
    return paint
def film(docs,out,name,rate):
    """the frames as a lossless video"""
    f=Path(out)/f'{name}-{rate}.mkv'; raw=b''.join(cv2.imread(str(Path(out)/d['image']['path'])).tobytes() for d in docs)
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(rate),'-i','-','-c:v','ffv1','-pix_fmt','bgr0',str(f)],input=raw,check=True); return dict(path=f.name,sha256=sha(f))
def bundle(docs,out,name): return dict(format='rendered-1',source=dict(kind='renderer',name='made-up painter'),rates={str(r):dict(frames=D,video=film(D,out,name,r)) for r,D in docs.items()})
if len(sys.argv)>1 and sys.argv[1]=='--paint':                      # the painter as a stage of a project: art says which colours, and what the compositor leaves out
    plan,mov,art,out=sys.argv[2:6]; P,M,A=(json.loads(Path(f).read_text()) for f in(plan,mov,art)); Path(out).mkdir(parents=True,exist_ok=True); paint=painter(M,P,A.get('colours'),out)
    D={r:[paint(r,n,drop=A.get('drop',[]),flip=A.get('flip',[])) for n in range(int(SEC*r))] for r in RATES}; (Path(out)/'rendered.json').write_text(json.dumps(bundle(D,out,'film'))); sys.exit(0)

import rendered as RD, soundtrack as SN, lineage as LN, repair as RP, policy as PL, gateset as GS, run as RUN, signer as SG, keys as KEYS
from manifest import Manifest
T=Path(tempfile.mkdtemp(prefix='f4-')); OUT=[]; ONLY=sys.argv[1] if len(sys.argv)>1 else ''
def report(i,ok,name,detail=''): OUT.append((i,bool(ok))); print(('ok   ' if ok else 'FAIL ')+f'{i:22}{name}  |  {str(detail)[:230]}',flush=True)
fails=lambda F:{(f['rule'],f['entity'],str(f.get('rate')),f['shot']) for f in F if f['verdict']=='FAIL'}
rules=lambda F,v:sorted({f['rule'] for f in F if f['verdict']==v})
def said(F,rule,v='FAIL'): return next((f"{f['entity']} {f.get('frames') or ''} {f['observed']}" for f in F if f['rule']==rule and f['verdict']==v),'nothing')
def control(i,name,F,extra=True,detail=''): report(i,F and not fails(F) and extra,name,f"fails: {sorted(fails(F))[:3] or 'none'}; for a person: {', '.join(rules(F,'NEEDS REVIEW')) or 'nothing'}{'; '+str(detail) if detail else ''}")
def caught(i,name,F,base,rule,entity=None,frame=None):
    new={x for x in fails(F)-fails(base) if x[0]==rule and (entity is None or x[1]==entity)}; hit=[f for f in F if f['verdict']=='FAIL' and f['rule']==rule and (entity is None or f['entity']==entity)]
    where=frame is None or any(f['frames'] and f['frames'][0]<=frame<=f['frames'][1] for f in hit); others=sorted({x[0] for x in fails(F)-fails(base)}-{rule}); report(i,new and where,name,f"{rule}: {said(hit,rule)}"+(f"  (also {', '.join(others)})" if others else ''))

# ================================================================ pictures
if ONLY in('','PIC'):
    M,P0=scene(); mf=T/'movement.json'; mf.write_text(json.dumps(M)); P0['movement']=dict(sha256=sha(mf)); paint=painter(M,P0,None,T/'pic'); BASE={r:[paint(r,n) for n in range(int(SEC*r))] for r in RATES}; count=0
    def judge(change={},plan=None,paint_=None,all_=None,video=None):
        """the film with some frames painted again: change = {(rate, frame): what is different}"""
        global count
        count+=1; tag=f'v{count}'; p=paint_ or paint; D={r:[p(r,n,tag,**all_(r,n)) if all_ else p(r,n,tag,**change[r,n]) if (r,n) in change else d for n,d in enumerate(L)] for r,L in BASE.items()}; b=bundle(D,T/'pic',tag)
        if video: video(b,D,tag)
        return RD.check(b,plan or P0,M,T/'pic',sha(mf))
    OK=judge(); step=max(math.dist(paint(24,n,'x')['parts'][5]['landmarks']['Lindex3'],paint(24,n+1,'x')['parts'][5]['landmarks']['Lindex3']) for n in range(5))
    control('PIC-OK','a clean film at two rates: nothing fails, and every rule was applied',OK,{f['rule'] for f in OK}=={r['id'] for r in RD.REGISTRY} and not any(f.get('fault')=='not-applied' for f in OK),f"{sum(f['verdict']=='PASS' for f in OK)} passes")
    report('PIC-OK-FAST',not fails(OK) and step>25,'fast legitimate action is not a jump',f'the finger tip moves up to {step:.0f} pixels between two frames at 24 a second')
    a,b=(cv2.imread(str(T/'pic'/BASE[24][n]['image']['path'])).astype(int) for n in(5,6)); report('PIC-OK-CUT',not fails(OK),'a cut the plan declares is not a jump',f'the picture changes by {np.abs(a-b).mean():.0f} levels over the cut')
    hid=[p for p in BASE[24][0]['parts'] if p['expected']=='occluded']; report('PIC-OK-HIDDEN',any(p['id']=='bo.Rfore' for p in hid) and not fails(OK),'a forearm wholly behind a post is accounted for',f"{hid[0]['id']} behind {hid[0]['occluded_by']}")
    ph=copy.deepcopy(P0); ph['holds']=[dict(actor='ada',t=[.0625,.1875],reason='the plan stops on this pose')]; hold=lambda r,n:dict(draw=dict(ada=.0625)) if .0625<=n/r<.1875-1e-9 else {}
    HOLD=judge(plan=ph,all_=hold); control('PIC-OK-HOLD','a declared hold: the repeated drawing is no fault; that the movement goes on under it is for a person',HOLD,'RND-10' in rules(HOLD,'NEEDS REVIEW'))
    pd=copy.deepcopy(P0); pd['drawings']=dict(ada=[k/12 for k in range(6)]); control('PIC-OK-TWOS','a new drawing every second frame, as the plan lists them',judge(plan=pd,all_=lambda r,n:dict(draw=dict(ada=max([k/12 for k in range(6) if k/12<=n/r+1e-9]+[.25*(n/r>=.25-1e-9)])))))
    new=[[40,200,200],[40,90,200]]; pr=copy.deepcopy(P0); pr['restyles']=[dict(actor='ada',parts=['ada.torso'],t=[.125,.5],colours=new,reason='the coat catches the light')]; style=lambda r,n:dict(colour={'ada.torso':new}) if n/r>=.125 else {}
    RESTYLE=judge(plan=pr,all_=style); control('PIC-OK-RESTYLE','a change of costume colour the plan declares',RESTYLE); caught('PIC-RESTYLE-UNDECLARED','the same change, not declared',judge(all_=style),OK,'RND-07','ada.torso')
    C=lambda i,name,rule,ent=None,frame=None,**k:caught(i,name,judge(**k),OK,rule,ent,frame)
    C('PIC-FINGER','a finger is missing for one frame','RND-03','ada.Lindex',9,change={(48,9):dict(drop=['ada.Lindex'],claim={'ada.Lindex':dict(expected='visible')})})
    C('PIC-BOOT-BG','the mask claims a boot and the picture shows the background','RND-02','ada.Lboot',4,change={(24,4):dict(bare=['ada.Lboot'])})
    C('PIC-ORDER','the near arm is drawn behind the body','RND-06','ada.torso|ada.Lupper',3,change={(24,3):dict(depth={'ada.Lupper':.6})})
    C('PIC-ORDER-PIXELS','the masks have the order right and the picture has it wrong','RND-06','ada.torso|ada.Lupper',3,change={(24,3):dict(pixels_depth={'ada.Lupper':.6})})
    C('PIC-SWAP','another drawing of the body from one frame on, same place, same colours','RND-05','ada.torso',3,change={(24,n):dict(patch='ada.torso') for n in(3,4,5)})
    C('PIC-JUMP','the head jumps 9 pixels for one frame','RND-04','ada.head',8,change={(48,8):dict(shift={'ada.head':(9,0)})})
    who=[f'bo.{p}' for p in BOP]; C('PIC-ACTOR-1RATE','somebody is missing in one frame, at one rate only','RND-03','bo.torso',15,change={(48,15):dict(drop=who)})
    C('PIC-FALSE-HIDE','a boot is dropped and reported as hidden behind the body','RND-03','ada.Lboot',2,change={(24,2):dict(drop=['ada.Lboot'],claim={'ada.Lboot':dict(expected='occluded',occluded_by=['ada.torso'])})})
    C('PIC-EXTRA','a second forearm is drawn','RND-03','ada.Lfore-again',7,change={(24,7):dict(extra=('ada','ada.Lfore'))})
    C('PIC-UNCLAIMED','something is drawn that no mask accounts for','RND-11','film',7,change={(24,7):dict(blob=(30,200))})
    C('PIC-IDENTITY','one is painted with the colours of the other','RND-07','ada.torso',8,change={(24,n):dict(colour={f'ada.{p}':BO[p] for p in BO}) for n in range(6,12)})
    C('PIC-DRIFT','a costume colour drifts slowly over the shot','RND-07','ada.torso',11,change={(24,n):dict(colour={'ada.torso':[[60+6*(n-5),60+6*(n-5),170-6*(n-5)],[190-6*(n-5),160,60+6*(n-5)]]}) for n in range(6,12)})
    C('PIC-LIGHT','one body is lit from the wrong side','RND-08','ada',4,change={(24,n):dict(flip=['ada']) for n in range(6)})
    C('PIC-STALE','a frame left from an older movement','RND-09','ada.Lfore',9,change={(24,9):dict(when=.29)})
    C('PIC-STALE-RELABELLED','the same, with landmarks written from the new movement','RND-09','ada.Lfore',9,change={(24,9):dict(when=.29,labels=.375)})
    C('PIC-REPEAT','a frame repeated without being declared','RND-10','ada.torso',10,change={(24,10):dict(when=9/24)})
    pl=copy.deepcopy(P0); pl['drawings']=dict(ada=[0,.25]); C('PIC-LONG-DRAWING','one drawing for the whole shot, listed as a drawing and not as a hold','RND-10','ada',plan=pl,all_=lambda r,n:dict(draw=dict(ada=.25*(n/r>=.25))))
    def lose(b,D,tag): b['rates']['48']['frames']=[d for d in D[48] if d['frame']!=20]
    C('PIC-LOST-FRAME','one frame of one rate has no evidence','RND-01','film',20,video=lose)
    pc=copy.deepcopy(P0); del pc['actors']['bo']; C('PIC-NO-CAST','the picture plan leaves somebody out','RND-01','bo',plan=pc)
    def other(b,D,tag): b['rates']['24']['video']=film([paint(24,n,tag+'o',drop=['ada.Lindex']) if n==8 else d for n,d in enumerate(D[24])],T/'pic',tag+'o',24)
    C('PIC-VIDEO','the delivered video was made from another version of one frame: a finger is missing in it','RND-12','film',8,video=other)
    def slow(b,D,tag):
        f=T/'pic'/f'{tag}-slow.mkv'; subprocess.run(['ffmpeg','-v','error','-y','-r','20','-i',str(T/'pic'/b['rates']['24']['video']['path']),'-c:v','ffv1',str(f)],check=True); b['rates']['24']['video']=dict(path=f.name,sha256=sha(f))
    C('PIC-CLOCK','the delivered video has the right frames at the wrong speed','RND-12','film',video=slow)
    np_=lambda b,D,tag:[d.pop('plate') for r in b['rates'].values() for d in (r.__setitem__('frames',copy.deepcopy(r['frames'])) or r['frames'])]; NP=judge(video=np_); report('PIC-NO-PLATE',not fails(NP) and {'RND-02','RND-11'}<=set(rules(NP,'NEEDS REVIEW')) and not any(f['rule'] in('RND-02','RND-11') and f['verdict']=='PASS' and f['entity']!='set' for f in NP),'without the empty plate the pixels prove less, and that is never a pass',said(NP,'RND-02','NEEDS REVIEW'))
    report('PIC-EMPTY',all(f['verdict']!='PASS' for f in RD.check({},P0,M,T,None)) and all(f['verdict']!='PASS' or f['rule'] not in('RND-02','RND-03') for f in RD.check(dict(format='rendered-1',rates={}),P0,M,T,sha(mf))),'no evidence is never a pass')

# ================================================================ sound
if ONLY in('','SND'):
    r_=48000; D_=T/'snd'; D_.mkdir(); rng=np.random.default_rng(7); LEN=2.0
    def hit(f,s): n=int(.09*r_); x=np.arange(n)/r_; g=np.random.default_rng(s); return (np.sin(2*np.pi*f*x)+.5*g.standard_normal(n))*np.exp(-x*55)
    SOUND=dict(step1=hit(180,1),step2=hit(320,2),thud=hit(90,3)); CUES=[dict(id='step1',kind='footstep',t=.3,source='ada',tolerance=.03),dict(id='step2',kind='footstep',t=.8,source='ada',tolerance=.03),dict(id='thud',kind='landing',t=1.2,source='bo',tolerance=.03,event='land')]
    MOV=dict(format='motion-2',events=[dict(id='land',kind='fall',actor='bo',t=[1.1,1.2],reason='lands')]); SP=dict(format='sound-plan-1',seconds=LEN,sample_rate=r_,rates=[24,48,60],cues=CUES,unheard=[],silences=[dict(t=[1.45,2.0],reason='the plan lets the quiet be heard')],loudness=dict(lufs=-20,tolerance=1))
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
    coded=hear(one=muxed('coded',wav('src',mix(gain=G0)))); control('SND-OK-CODED','the same mix in a compressed video file',coded)
    ps=dict(SP,cues=[],unheard=[dict(event='land',reason='seen from far away')],silences=[dict(t=[0,LEN],reason='the scene is silent')]); z=np.zeros(int(LEN*r_)); SIL=hear(every=z,plan=ps,good=z); control('SND-OK-SILENT','a film the plan makes silent, with a reason',SIL)
    K=lambda i,name,rule,ent=None,**k:caught(i,name,hear(**k),SOK,rule,ent); times={c['id']:c['t'] for c in CUES}; at=lambda **k:list({**times,**k}.items())
    K('SND-SILENT','three silent files: equal to each other, and wrong','SND-09',every=z); K('SND-SILENT-GAP','three silent files, seen as silence','SND-06',every=z)
    K('SND-MISSING','one cue is missing in every file, and in the mix too','SND-04','step2',every=mix([x for x in at() if x[0]!='step2'],G0),good=mix([x for x in at() if x[0]!='step2'],G0))
    K('SND-LATE','one cue is 90 ms late','SND-04','thud',every=mix(at(thud=1.29),G0),good=mix(at(thud=1.29),G0))
    K('SND-DOUBLE','one cue is heard twice','SND-05','step1',every=mix(at()+[('step1',.5)],G0),good=mix(at()+[('step1',.5)],G0))
    vid=D_/'mute.mp4'; subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f'color=gray:s=64x36:r=24:d={LEN}','-c:v','mpeg4',str(vid)],check=True); K('SND-NO-TRACK','one delivered file has no sound track','SND-01',one=vid)
    K('SND-OTHER-MIX','one file misses a cue that the mix has','SND-09',one=mix([x for x in at() if x[0]!='step1'],G0)); K('SND-NOISE','something plays through the authored silence','SND-06',every=mix(gain=G0,quiet=LEN))
    c_=mix(gain=G0); c_[int(.31*r_):int(.31*r_)+40]=1.; K('SND-CLIP','full scale for 40 samples','SND-07',every=c_); K('SND-LOUD','the mix is 6 dB too low','SND-08',every=mix(gain=G0/2),good=mix(gain=G0/2)); K('SND-SHORT','the sound ends 0.4 s before the film','SND-02',every=mix(gain=G0,length=1.6))
    pe=copy.deepcopy(SP); pe['cues'][2].pop('event'); K('SND-EVENT','an event of the movement has no cue and no reason','SND-03','land',plan=pe)

# ================================================================ a real project through the real runner
KEYSDIR,PEOPLE=KEYS.make(T/'people',{'test-reviewer':'reviewer'}); SG.TRUST=KEYSDIR
PL.POLICY['gates'].update(rendered={'rendered':RD.RULES},soundtrack={'soundtrack':SN.RULES})        # the lines the lead adds to policy.py and gateset.py, made here in memory
GS.ROUTES.update(rendered={'rendered':(RD.gate,['gates/rendered.py'])},soundtrack={'soundtrack':(SN.gate,['gates/soundtrack.py'])})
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
    f,h,Q,m=fresh('lin-swap'); shutil.copyfile(h/'leg.json',h/'arm.json'); RUN.run(str(f),str(h/'out'),quiet=True); SW=ck(f,h); caught('LIN-SWAPPED','another valid asset in its place, everything made again with fresh hashes',SW,LOK,'LIN-05','src:arm.json'); report('LIN-SWAPPED-ONLY',rules(SW,'FAIL')==['LIN-05'],'and nothing but the name in the plan gives it away',rules(SW,'FAIL'))
    f,h,Q,m=fresh('lin-hand'); (h/'out/hand.txt').write_text('typed by hand'); m.register('look','preview','hand.txt',parents=[p['id'] for p in m.d['artifacts']['look']['parents']]); BH=ck(f,h); report('LIN-BY-HAND',any(x['rule']=='LIN-06' and x['entity']=='look' and x['verdict']=='NEEDS REVIEW' and x['evidence']=='proxy' for x in BH),'a file registered by hand afterwards has only after-the-fact hashes',said(BH,'LIN-06','NEEDS REVIEW'))

if ONLY in('','FIX'):
    REG=RD.REGISTRY+SN.REGISTRY+LN.REGISTRY
    def film_project(name,art):
        h=T/name; h.mkdir(); M,P=scene(); (h/'movement.json').write_text(json.dumps(M)); P['movement']=dict(sha256=sha(h/'movement.json')); (h/'plan.json').write_text(json.dumps(P)); (h/'art.json').write_text(json.dumps(art)); (h/'settings.json').write_text('{}'); p=[str(h/x) for x in('plan.json','movement.json','art.json')]
        Q=dict(name=name,source=dict(origin='made up'),stages=[dict(id='plans',files=p[:2],kind='data',department='planning'),dict(id='art',files=p[2:],kind='data',department='drawing'),dict(id='other',files=[str(h/'settings.json')],kind='data',department='sound'),
          dict(id='untouched',needs=['other'],run=['{py}','-c',"import sys;open(sys.argv[1],'w').write('x')",'{stage}/x.txt'],makes=[dict(id='untouched',kind='data',path='x.txt')]),
          dict(id='picture',needs=['plans','art'],run=['{py}','{root}/regress/f4_evidence.py','--paint',*p,'{stage}/film'],makes=[dict(id='picture',kind='rendered',path='film/rendered.json')],department='compositing')])
        f=h/'project.json'; f.write_text(json.dumps(Q)); return RP.Project(f,h/'out'),h
    wrong={'colours':{f'ada.{p}':BO[p] for p in ADA if p in BO}}; G,h=film_project('fix-real',wrong); dry=RP.repair(RP.through_runner(G),{},G,REG,dry_run=True); o=next(x for x in dry['orders'] if x['fault']=='identity')
    report('FIX-DRY',dry['status']=='PLANNED' and all(x['status'] in('PLANNED','ESCALATED') for x in dry['orders']) and not (h/'out/logs/repair.json').exists() and json.loads((h/'art.json').read_text())==wrong,'a dry run says what would be done and touches nothing',f"{o['rule']} {o['entity']} {o['frames']}: {o['cause']} -> {o['department']}, stage {o['stage']}, undoes {o['invalidates']}, checks {o['gates']}")
    def redraw(o): (h/'art.json').write_text('{}')
    kept=Manifest(h/'out/manifest.json').d['artifacts']['untouched']; res=RP.repair(RP.through_runner(G),dict(drawing=redraw),G,REG); now=Manifest(h/'out/manifest.json').d['artifacts']
    report('FIX-OK',res['status']=='REPAIRED' and res['orders'] and res['orders'][0]['attempts']==1 and res['orders'][0]['stage']=='art' and now['picture']['version']==2 and now['untouched']==kept,'through the real runner: wrong art is sent to drawing, repaired, made again and checked; the other stages stay as they were',f"{res['status']} {res['why']}; {len(res['orders'])} order(s); picture is version {now['picture']['version']}, untouched is version {now['untouched']['version']}")
    lin=LN.check(str(G.file),str(G.out)); report('FIX-LINEAGE',not fails(lin),'and the lineage of the repaired project is whole',f"fails: {sorted(fails(lin)) or 'none'}")
    # the loop itself, with a made-up judge
    f,hs,_=small('fix-loop'); GL=RP.Project(f,hs/'out'); RUN.run(str(f),str(hs/'out'),quiet=True)
    def world(**k):
        S=dict(bad=5,worse=0); S.update(k)
        def j(o):
            F=[dict(RD.finding('RND-05','FAIL' if S['bad'] else 'PASS','x',shot='S1',frames=[1,S['bad']] if S['bad'] else None,entity='arm',covered=(9,9),fault='swap',rate='24'),artifact='layer'),dict(RD.finding('RND-06','FAIL' if S['worse'] else 'PASS','y',shot='S1',entity='arm|leg',covered=(9,9),fault='order',rate='24'),artifact='layer')]
            return [x for x in F if not (S.get('mute') and x['rule']=='RND-05')]
        return S,j
    def loop(worker,name,reg=REG,**k): S,j=world(**k); return RP.repair(j,dict(drawing=lambda o:worker(S,o)),GL,reg,ledger=T/f'{name}.json'),j
    calls=[]; res,j=loop(lambda S,o:calls.append(o['attempts']),'stuck'); o=res['orders'][0]; report('FIX-STUCK',res['status']=='ESCALATED' and o['status']=='ESCALATED' and len(calls)==RP.NO_PROGRESS,'a repair that never improves is given up and sent to a reviewer',f"{len(calls)} tries; {o['why']}")
    res=RP.repair(j,dict(drawing=lambda o:calls.append(9)),GL,REG,ledger=T/'stuck.json'); report('FIX-STUCK-AGAIN',res['status']=='ESCALATED' and 9 not in calls,'starting the loop again does not start the count again',res['orders'][0]['why'])
    def slowly(S,o): S['bad']-=1
    res,_=loop(slowly,'slow',bad=9); report('FIX-LIMIT',res['orders'][0]['status']=='ESCALATED' and res['orders'][0]['attempts']==RP.MAX_ATTEMPTS,'a repair that improves too slowly stops at the limit',res['orders'][0]['why'])
    def breaks(S,o): S.update(bad=0,worse=1)
    res,_=loop(breaks,'breaks'); report('FIX-BREAKS',res['status']=='ESCALATED' and res['orders'][0]['status']=='ESCALATED' and any('RND-06' in b for b in res['orders'][0]['broke']),'a repair that breaks another rule is not a repair',res['orders'][0]['why'])
    reg=copy.deepcopy(REG)
    def loosen(S,o): next(r for r in reg if r['id']=='RND-05')['tolerance']['shape_fail']=0; S['bad']=0
    res,_=loop(loosen,'loosen',reg); report('FIX-LOOSEN','limits' in res['orders'][0]['why'] and res['orders'][0]['status']=='ESCALATED','a worker that changes a limit gets nothing for it',res['orders'][0]['why'])
    def hush(S,o): S.update(bad=0,mute=True)
    res,_=loop(hush,'hush'); report('FIX-HUSH',res['orders'][0]['status']=='ESCALATED','a failure that only stops being reported is not repaired',res['orders'][0]['why'])
    mk=lambda **k:RP.make_order(dict(dict(rule='RND-04',verdict='FAIL',fault='jump',entity='arm',observed='x',artifact='layer'),**k),GL,REG); a,b,c,d=mk(),mk(rule='XYZ-1'),mk(rule='SND-04',fault='late-cue'),mk(version=7)
    report('FIX-UNKNOWN',a['cause']=='unknown' and a['stage']=='layer' and b['status']==c['status']==d['status']=='ESCALATED','an unregistered cause is unknown, not guessed; no rule, no such department, or an old finding goes to a person',f"{a['cause']}; {b['why']}; {c['why']}; {d['why']}")
    report('FIX-VOIDS',set(a['invalidates'])=={'layer','sheet','look'},'an order lists everything it undoes',a['invalidates'])
if not ONLY:
    ran={i for i,_ in OUT}; named={n[3:] for r in RD.REGISTRY+SN.REGISTRY+LN.REGISTRY for n in r['controls']+r['faults']}; bare=[r['id'] for r in RD.REGISTRY+SN.REGISTRY+LN.REGISTRY if not r['controls'] or not (r['faults'] or r.get('no_fault_reason'))]
    report('REG',named<=ran and not bare,'every registered rule names a control and a fault that ran here',f"not run: {sorted(named-ran) or 'none'}; without one: {bare or 'none'}")
subprocess.run(['chmod','-R','u+w',str(T)]); shutil.rmtree(T,ignore_errors=True)
bad=[i for i,ok in OUT if not ok]; print(f"\nF4/F7: {len(OUT)-len(bad)} of {len(OUT)} ok"+(f"; FAILED: {', '.join(bad)}" if bad else '')); sys.exit(1 if bad or not OUT else 0)
