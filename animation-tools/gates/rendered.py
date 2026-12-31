"""RENDERED PICTURE GATE. Judges the final composite, frame by frame, at every delivered rate, part by part.

What is compared with what (nothing is compared with itself):
  the PLAN + MOVEMENT + CAMERA say where every part must be   <->   the MASK says which pixels are that part   <->   the PIXELS of the final frame
A mask that claims a boot where the picture shows the background fails, and so does a true mask in the wrong place.

INPUTS
  rendered-1  {format, source:{kind:"renderer"|"observer", name}, rates:{"24":{frames:[parts-1 ...], video:{path,sha256}}}}      paths are relative to the file
              parts-1 is the shared contract (FOUNDATION.md). A mask is a grey PNG the size of the frame, over 127 = this part. Where masks overlap the pixel
              belongs to the part with the higher `order` (higher = nearer the viewer). One field is added: plate:{path,sha256}, the same frame with nobody in it.
  picture-plan-1  what must be seen, from the plan, never from the renderer:
              {format, movement:{sha256}, seconds, rates, size:[w,h], shots:[{id,t:[a,b]}], cameras:{shot:[{t,eye,look,fov,roll}]},
               actors:{actor:{parts:[{id,name,side,bone:[joint,joint],width,colours:[[b,g,r]]}]}},      width in metres, colours from the approved model sheet
               set:[{id,points:[[x,y,z]..],colours}],     pieces of the set that may hide somebody      effects:[{id,t:[a,b]}],
               drawings:{actor:[t..]},                    when each new drawing goes on screen; none listed = a new drawing on every frame
               holds:[{actor,t,reason}], restyles:[{actor,parts?,t,colours,reason}], redraws:[{actor,parts?,t,reason}], light:{toward:[x,y,z]}}
  motion-2    the movement (FOUNDATION.md)

RULES (RULES below is the version)
  RND-01 every output frame of every rate is there, unchanged, the right size and at the right time, and the plan covers everybody in the movement
  RND-02 the pixels under a mask are that part, not the background
  RND-03 every expected part is accounted for: seen, or behind something nearer that really covers it, or outside the frame by the camera
  RND-04 no part jumps in place or size between two frames beyond what movement and camera explain
  RND-05 no part turns into another drawing inside a shot
  RND-06 the nearer part is in front
  RND-07 a part keeps the colours of its model sheet, or of a restyle the plan declares
  RND-08 bodies are lit from the side the scene light is on
  RND-09 a part is where THIS movement puts it (a frame left from an older movement is not)
  RND-10 a repeated picture is one the plan declares
  RND-11 nothing is drawn that no mask accounts for
  RND-12 the delivered video shows these frames
Where numbers cannot decide the line is NEEDS REVIEW and names the frame and part. All limits are in TOL: engineering choices, none has been tuned on real footage."""
import sys,os,json,math,hashlib,subprocess
from fractions import Fraction
from collections import defaultdict
from pathlib import Path
import numpy as np, cv2
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
for d in ('grey3d','finish'):
    if str(ROOT/d) not in sys.path: sys.path.insert(0,str(ROOT/d))
import cam as CAM
from exposure import CADENCE

RULES='rnd-1'
DEPARTMENT='compositing'
TOL=dict(
 min_px=12,                   # pixels: a part (or what is left of it) smaller than this cannot be judged
 background=8,                # levels: a pixel this near the empty plate shows the background
 background_fail=.10, background_review=.03,        # share of a part that shows the background
 palette=40,                  # levels a channel: a pixel this near a model sheet colour is that colour (leaves room for shading)
 present_fail=.50, present_review=.70,              # drawn area as a share of the area the movement says is in view
 hidden=.90,                  # share of a part that must really be covered before it counts as hidden
 out=.10,                     # share of a part that may still be in frame when it is said to be out of it
 jump=.06, jump_min=2.0,      # unexplained move between frames, as a share of the part's size, and never under this many pixels
 size_jump=.30,               # unexplained change of area between frames
 shape_fail=.60, shape_review=.75,                  # overlap of a part's outline with itself one frame earlier, in its own frame of reference
 paint_fail=40., paint_review=22.,                  # mean level difference of its paint, likewise
 turn=20.,                    # degrees: a body that turned this far between two drawings may look different; a person decides
 order_px=20, depth=.05,      # pixels of overlap, metres of depth: below these, order cannot be judged
 chroma_fail=16., chroma_review=8., light_fail=30., light_review=15.,      # Lab colour drift from the model sheet
 light_angle=60., light_wrong=100., light_min=4.,   # degrees off the scene light; levels of lightness across a part below which it is flat
 place=.25, place_review=.15, place_min=2.0,       # distance of a drawing from its bones: share of part size, and never under this many pixels (landmarks: LANDMARK)
 same=1.0, moved=1.5,         # mean level difference of a repeated picture; pixels of movement that ought to have been seen
 unclaimed=30, unclaimed_px=20,                      # levels from the plate; pixels in one piece
 video_block=14.)             # mean level difference of the worst 8x8 block between a frame and the delivered video
LONGEST_DRAWING=max(hold for _,hold in CADENCE.values())/24        # seconds: the owner's cadence table; one drawing longer than this is a hold and is declared as one

class Bad(ValueError): pass
def finding(rule,verdict,observed,expected='',shot='all',frames=None,entity='all',evidence='measured',covered=(0,0),unit='part-frames',**more):
    """one line of evidence. PASS is refused here unless it was measured or reviewed and everything required was judged."""
    if verdict=='PASS' and (evidence not in('measured','reviewed') or covered[1]<1 or covered[0]<covered[1]):
        verdict='NEEDS REVIEW'; observed+=f' (evidence: {evidence}, judged {covered[0]} of {covered[1]}: not enough for a pass)'
    return dict(rule=rule,verdict=verdict,shot=shot,frames=list(frames) if frames is not None else None,expected=expected,observed=str(observed)[:400],entity=entity,evidence=evidence,covered=list(covered),unit=unit,**more)
# Three pieces below are adapted from dot/takeover-local-20261227 f6b214e: steady() (studio/manifest.py sha, _stamp, _local_hashable), LANDMARK
# (the landmark limits of gates/rendered_key_alignment.py) and the frame clock in Judge.video (gates/rendered_temporal_quality.py probe, here at any rate).
def steady(p):
    """the bytes of a file, refused when it changed while it was read or is a cloud placeholder with nothing in it yet"""
    p=Path(p); mark=lambda q:(q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns); before=p.stat()
    if getattr(before,'st_flags',0)&0x40000000 and before.st_size: raise Bad(f'{p.name} is not on this machine (a cloud placeholder)')
    with p.open('rb') as f: raw=f.read(); last=os.fstat(f.fileno())
    if len(raw)!=before.st_size or mark(last)!=mark(before) or mark(p.stat())!=mark(before): raise Bad(f'{p.name} changed while it was read')
    return raw
def sha(p): return hashlib.sha256(steady(p)).hexdigest()
LANDMARK=dict(pose=(3,.01),hand=(2,.006),foot=(2,.0045))         # (fewest pixels, share of picture height) a landmark may be from where the movement puts it
def landmark_limit(joint,h):
    j=joint.lstrip('LR'); k='hand' if j.startswith(('wrist','hand','thumb','index','middle','ring','little')) else 'foot' if j in('ankle','heel','ball','toe') else 'pose'
    return max(LANDMARK[k][0],LANDMARK[k][1]*h)
def spread(a,b): return np.abs(a.astype(np.int16)-b.astype(np.int16)).max(axis=-1)
def lab(c): return cv2.cvtColor((np.asarray(c,np.float32).reshape(1,-1,3)/255),cv2.COLOR_BGR2LAB)[0]
def within(r,t): return r['t'][0]-1e-6<=t<r['t'][1]-1e-6

class Plan:
    """where everything must be at a moment: worked out from plan, movement and camera only"""
    def __init__(s,plan,motion):
        s.d=plan; s.m=motion; s.w,s.h=plan['size']; s.shots=plan['shots']; s.parts={}; s.actor={}
        for a,A in plan['actors'].items():
            for p in A['parts']:
                if p['id'] in s.parts: raise Bad(f"part id {p['id']} is used twice in the plan")
                s.parts[p['id']]=p; s.actor[p['id']]=a
        for p in plan.get('set',[]): s.parts[p['id']]=p; s.actor[p['id']]='set'
        s.effects={e['id']:e for e in plan.get('effects',[])}; s.T=[q['t'] for q in motion['samples']]
    def shot(s,t):
        for q in s.shots:
            if within(q,t): return q
        raise Bad(f'no shot of the plan covers {t:.4f} s')
    def camera(s,q,t):
        C=s.d['cameras'].get(q['id']) or []
        if not C or t<C[0]['t']-1e-4 or t>C[-1]['t']+max(.05,1e-4): raise Bad(f"the camera of shot {q['id']} is not given at {t:.4f} s")
        k=max([i for i,c in enumerate(C) if c['t']<=t+1e-6],default=0); a=C[k]; b=C[min(k+1,len(C)-1)]
        u=0 if b is a else min(1,max(0,(t-a['t'])/(b['t']-a['t']))); mix=lambda n:np.array(a[n],float)*(1-u)+np.array(b[n],float)*u
        return mix('eye'),mix('look'),float(mix('fov')),float(a.get('roll',0)*(1-u)+b.get('roll',0)*u)
    def pose_time(s,actor,t):
        """the moment the drawing on screen at t was drawn for"""
        D=[d for d in s.d.get('drawings',{}).get(actor,[]) if d<=t+1e-6]; q=s.shot(t); p=max(D) if D else t
        p=max(p,q['t'][0])
        for h in s.d.get('holds',[]):
            if h['actor']==actor and within(h,t): p=max(h['t'][0],q['t'][0])
        return p
    def sample(s,actor,t):
        k=int(np.searchsorted(s.T,t+1e-7))-1
        if k<0 or abs(t-s.T[k])>1.5/s.m['hz']+1e-6: raise Bad(f'the movement has no sample at {t:.4f} s')
        a=s.m['samples'][k]['actors'].get(actor)
        if a is None: return None,None
        J=a['joints']; F=a.get('facing')
        if t-s.T[k]>1e-5 and k+1<len(s.T):
            b=s.m['samples'][k+1]['actors'].get(actor); u=(t-s.T[k])/(s.T[k+1]-s.T[k])
            if b: J={j:[x*(1-u)+y*u for x,y in zip(v,b['joints'][j])] for j,v in J.items() if j in b['joints']}
        return J,F
    def project(s,C,p):
        e,l,f,r=C; d=(l-e)/np.linalg.norm(l-e); z=float((np.array(p,float)-e)@d)
        if z<=.05: return None,z,0
        q,k=CAM.project(e,l,f,r,p,s.w,s.h); return q,z,float(k)
    def colours(s,i,t):
        for r in s.d.get('restyles',[]):
            if r['actor']==s.actor[i] and i in r.get('parts',[i]) and within(r,t): return r['colours']
        return s.parts[i].get('colours')
    def geometry(s,i,C,J):
        """-> dict(out) or dict(p,w,z,joints) for a limb, dict(poly,z) for a set piece. In pixels and metres of depth."""
        P=s.parts[i]
        if 'points' in P:
            Q=[s.project(C,p) for p in P['points']]
            if any(q[0] is None for q in Q): return dict(out=True) if all(q[0] is None for q in Q) else dict(unknown='a set piece passes through the camera')
            return dict(poly=np.array([q[0] for q in Q]),z=(min(q[1] for q in Q),max(q[1] for q in Q)))
        if J is None or any(j not in J for j in P['bone']): return dict(unknown='the movement has no position for '+', '.join(j for j in P['bone'] if J is None or j not in J))
        A,B=(s.project(C,J[j]) for j in P['bone'])
        if A[0] is None and B[0] is None: return dict(out=True)
        if A[0] is None or B[0] is None: return dict(unknown='it passes through the camera')
        return dict(p=(A[0],B[0]),w=P['width']*(A[2]+B[2])/2,z=(A[1],B[1]))

def stamp(shape,g,grow=0.):
    """the outline a part should fill, drawn on a picture of this shape (part of it may fall outside)"""
    m=np.zeros(shape,np.uint8); f=lambda q:tuple(int(round(v*16)) for v in np.clip(q,-1e5,1e5))
    if 'poly' in g:
        P=np.array([f(q) for q in g['poly']],np.int32); cv2.fillPoly(m,[P],1,cv2.LINE_8,4)
        if grow: m=cv2.dilate(m,np.ones((2*int(grow)+1,)*2,np.uint8))
    else:
        w=g['w']+2*grow; a,b=g['p']; d=b-a; n=np.linalg.norm(d); u=d/n if n>1e-6 else np.array([1.,0]); v=np.array([-u[1],u[0]])*w/2
        cv2.fillPoly(m,[np.array([f(q) for q in (a+v,b+v,b-v,a-v)],np.int32)],1,cv2.LINE_8,4); [cv2.circle(m,f(q),max(1,int(round(w*8))),1,-1,cv2.LINE_8,4) for q in g['p']]
    return m>0
def full_area(g):
    if 'poly' in g: return float(cv2.contourArea(np.float32(g['poly'])))
    return float(np.linalg.norm(g['p'][1]-g['p'][0])*g['w']+math.pi*g['w']**2/4)
CW,CH=48,32
def local(g):
    """picture <- the part's own frame of reference, 48 x 32: along the limb and across it"""
    if 'poly' in g: q=g['poly']; a,b=q.min(0),q.max(0); src=np.float32([a,[b[0],a[1]],[a[0],b[1]]])
    else:
        a,b=g['p']; d=b-a; n=np.linalg.norm(d)
        if n<.5*g['w']: return None                              # seen end on: it has no direction in the picture
        u=d/n; v=np.array([-u[1],u[0]])*g['w']*.75; a,b=a-u*g['w']*.3,b+u*g['w']*.3; src=np.float32([a-v,b-v,a+v])
    return cv2.getAffineTransform(np.float32([[0,0],[CW,0],[0,CH]]),src)
def centre(m): y,x=np.nonzero(m); return np.array([x.mean(),y.mean()]) if len(x) else None

class Seen:                                                       # what one frame showed of one part, kept for the next frame
    __slots__=('g','n','off','area','patch','own','clear','pose','face','pix','box')

class Judge:
    def __init__(s,bundle,plan,motion,base):
        s.b=bundle; s.P=Plan(plan,motion); s.base=Path(base); s.raw=[]; s.count=defaultdict(int); s.need=defaultdict(int); s.cache={}; s.where={}
    # ---- keeping score
    def tick(s,rule,rate,ent,judged=1): s.count[rule,rate,ent]+=judged; s.need[rule,rate,ent]+=1
    def say(s,rule,verdict,fault,rate,entity,shot,n,text,evidence='measured'): s.raw.append((rule,rate,entity,shot,verdict,fault,n,text,evidence))
    def picture(s,ref,what,flag):
        f=s.base/ref['path']
        if not f.is_file(): raise Bad(f'{what} is missing')
        raw=steady(f); h=hashlib.sha256(raw).hexdigest()
        if h!=ref.get('sha256'): raise Bad(f'{what} is not the file on record')
        if (h,flag) not in s.cache:
            a=cv2.imdecode(np.frombuffer(raw,np.uint8),flag)
            if a is None: raise Bad(f'{what} does not decode')
            if a.shape[:2]!=(s.P.h,s.P.w): raise Bad(f'{what} is {a.shape[1]}x{a.shape[0]}, not {s.P.w}x{s.P.h}')
            if len(s.cache)>64: s.cache.clear()
            s.cache[h,flag]=a
        return s.cache[h,flag]
    # ---- one rate
    def rate(s,r):
        P=s.P; E=s.b['rates'].get(str(r)) or {}; F=E.get('frames') or []; N=int(round(P.d['seconds']*r)); by=defaultdict(list); prev={}; pshot=None; still={}
        for f in F: by[f.get('frame')].append(f)
        odd=[n for n in by if not isinstance(n,int) or not 0<=n<N]
        if odd: s.say('RND-01','FAIL','frames',r,'film','all',0,f'evidence for frames the plan does not have: {odd[:5]}')
        for n in range(N):
            t=n/r; q=P.shot(t); docs=by.get(n,[]); im=None
            try:
                if len(docs)!=1: raise Bad('no evidence for this frame' if not docs else 'this frame is listed more than once')
                d=docs[0]
                if d.get('format')!='parts-1': raise Bad('the evidence is not in the format parts-1')
                if abs(d.get('t',-9)-t)>1e-4: raise Bad(f"it says it shows {d.get('t')} s; frame {n} at {r} a second is {t:.4f} s")
                im=s.picture(d['image'],'the picture',cv2.IMREAD_COLOR); s.where[r,n]=d['image']
            except (Bad,KeyError,TypeError) as x: s.say('RND-01','FAIL','frame',r,'film',q['id'],n,f'{x}')
            s.tick('RND-01',r,'film',im is not None)
            if q['id']!=pshot: prev={}; still={}; pshot=q['id']     # a cut the plan declares: nothing carries over
            if im is None: prev={}; continue
            prev=s.frame(r,n,t,q,d,im,prev,still)
        s.video(r,N,E.get('video'))
    def frame(s,r,n,t,q,d,im,prev,still):
        P=s.P; sh=q['id']; say=lambda rule,v,fault,ent,text,ev='measured':s.say(rule,v,fault,r,ent,sh,n,text,ev); C=P.camera(q,t); now={}
        # ---- read the evidence
        L=defaultdict(list); own=np.full((P.h,P.w),-1,np.int16); top=np.full((P.h,P.w),-10**9,np.int64); tie=np.zeros((P.h,P.w),bool); M={}; ids=[]
        for e in d.get('parts',[]): L[e.get('id')].append(e)
        for i,es in L.items():
            if i not in P.parts and i not in P.effects: say('RND-03','FAIL','extra-part',str(i),'it is drawn, and the plan has no such part')
            if len(es)>1: say('RND-03','FAIL','extra-part',str(i),f'it is drawn {len(es)} times')
            e=es[0]; ids.append(i)
            if not e.get('mask'): continue
            try: M[i]=s.picture(e['mask'],f'the mask of {i}',cv2.IMREAD_GRAYSCALE)>127
            except (Bad,KeyError,TypeError) as x: say('RND-03','FAIL','mask',str(i),str(x)); continue
            o=e.get('order')
            if not isinstance(o,(int,float)): say('RND-06','FAIL','order',str(i),'it gives no place in the layer order'); o=-10**6
            tie|=M[i]&(top==o)&(own>=0); w=M[i]&(o>=top); own[w]=len(ids)-1; top[w]=o
        ix={i:k for k,i in enumerate(ids)}
        if tie.sum()>=TOL['order_px']: say('RND-06','FAIL','order','all',f'{int(tie.sum())} pixels are claimed by two parts at the same place in the order')
        plate=None
        try: plate=s.picture(d['plate'],'the empty plate',cv2.IMREAD_COLOR) if d.get('plate') else None
        except (Bad,KeyError,TypeError) as x: say('RND-11','FAIL','plate','film',str(x))
        # ---- where everything should be
        G={}; pose={}; J={}
        for i in P.parts:
            a=P.actor[i]
            if a not in J:
                pose[a]=P.pose_time(a,t) if a!='set' else t; J[a]=P.sample(a,pose[a]) if a!='set' else (None,None)
            G[i]=P.geometry(i,C,J[a][0])
        cover={}
        for i,g in G.items(): 
            if not g.get('out') and not g.get('unknown'): cover[i]=stamp(own.shape,g)
        lit=defaultdict(list)
        for i,g in G.items():
            a=P.actor[i]; e=(L.get(i) or [None])[0]; mine=own==ix[i] if i in ix else np.zeros_like(tie); area=int(mine.sum()); claim=e.get('expected') if e else None; good=0
            # RND-03 accounted for
            if g.get('unknown'): say('RND-03','FAIL','no-place',i,g['unknown']); s.tick('RND-03',r,a); continue
            F=cover.get(i); inside=int(F.sum()) if F is not None else 0; full=0 if g.get('out') else full_area(g); view=F&((own<0)|mine) if F is not None else None; seen=int(view.sum()) if view is not None else 0
            if e is None: say('RND-03','FAIL','missing-part',i,'the evidence does not mention it')
            elif claim not in('visible','occluded','out'): say('RND-03','FAIL','claim',i,f'it is said to be {claim!r}; that is not visible, occluded or out')
            elif g.get('out') or inside<=TOL['out']*full:                       # outside the frame
                if claim=='out' or area: good=1
                else: say('RND-03','FAIL','claim',i,f'it is said to be {claim}, but the camera has it out of the frame and nothing is drawn')
            elif full<TOL['min_px']: say('RND-03','NEEDS REVIEW','too-small',i,f'it is only {full:.0f} pixels in this framing: too small to tell'); s.tick('RND-03',r,a,0); continue
            elif claim=='out': say('RND-03','FAIL','claim',i,f'it is said to be out of the frame, but the camera has {inside/full:.0%} of it in frame')
            elif claim=='occluded':
                by=[b for b in e.get('occluded_by') or [] if b in ix and b!=i]; hid=F&np.isin(own,[ix[b] for b in by]) if by else F&False; far=[b for b in by if b in G and (hid&(own==ix[b])).any() and s.nearer(G[b],g,F&(own==ix[b]))==-1]
                if hid.sum()<TOL['hidden']*inside: say('RND-03','FAIL','false-occlusion',i,f"it is said to be hidden by {', '.join(by) or 'nothing named'}, which covers {hid.sum()/inside:.0%} of it")
                elif far: say('RND-03','FAIL','false-occlusion',i,f"it is said to be hidden by {', '.join(far)}, which is behind it")
                else: good=1
            elif not area and seen>=TOL['min_px']: say('RND-03','FAIL','missing-part',i,f'nothing of it is drawn; {seen} pixels of it should be in view')
            elif not area: say('RND-03','FAIL','claim',i,'it is said to be visible and nothing of it is drawn')
            elif seen>=TOL['min_px'] and area<TOL['present_fail']*seen: say('RND-03','FAIL','missing-part',i,f'only {area/seen:.0%} of what should be in view is drawn')
            elif seen>=TOL['min_px'] and area<TOL['present_review']*seen: say('RND-03','NEEDS REVIEW','small-part',i,f'{area/seen:.0%} of what should be in view is drawn')
            else: good=1
            s.tick('RND-03',r,a)
            if area<TOL['min_px']: continue
            # RND-02 and RND-07: the pixels
            col=P.colours(i,t); core=cv2.erode(mine.astype(np.uint8),np.ones((3,3),np.uint8))>0; core=core if core.sum()>=TOL['min_px'] else mine; px=im[core]
            if plate is not None: bare=spread(px,plate[core])<=TOL['background']; how='measured'
            else:
                ring=(cv2.dilate(mine.astype(np.uint8),np.ones((9,9),np.uint8))>0)&(own<0); near=np.unique(im[ring]//8,axis=0)*8+4 if ring.any() else np.zeros((0,3)); how='proxy'
                bare=np.min([spread(px,np.broadcast_to(c,px.shape)) for c in near[:256]],axis=0)<=TOL['background'] if len(near) else np.zeros(len(px),bool)
            if not col: [say(x,'NEEDS REVIEW','no-colours',i,'the plan gives no model sheet colours for it') or s.tick(x,r,a,0) for x in ('RND-02','RND-07')]; is_=~bare
            else:
                D=np.stack([spread(px,np.broadcast_to(np.array(c,np.uint8),px.shape)) for c in col]); is_=D.min(0)<=TOL['palette']; hole=(bare&~is_).mean(); s.tick('RND-02',r,a)
                if hole>TOL['background_fail']: say('RND-02','FAIL','background-under-mask',i,f'{hole:.0%} of what the mask calls this part is background')
                elif hole>TOL['background_review']: say('RND-02','NEEDS REVIEW','background-under-mask',i,f'{hole:.0%} of what the mask calls this part looks like background')
                elif (bare&is_).mean()>.5: say('RND-02','NEEDS REVIEW','same-as-background',i,'it is the same colour as what is behind it, so the pixels cannot show that it is there')
                elif how=='proxy': say('RND-02','NEEDS REVIEW','no-plate',i,'there is no empty plate of this frame; the pixels were only compared with those round the part','proxy')
                fig=~bare|is_; X=px[fig]; s.tick('RND-07',r,a)
                if len(X)>=TOL['min_px']:
                    share=is_[fig].mean(); LX=lab(X); LC=lab(col); pick=np.argmin(((LX[:,None]-LC[None])**2).sum(-1),1); dl=dc=0.
                    for k in range(len(LC)):
                        Z=LX[pick==k]
                        if len(Z)>=max(TOL['min_px'],.2*len(LX)): m=np.median(Z,0)-LC[k]; dl=max(dl,abs(m[0])); dc=max(dc,float(np.hypot(*m[1:])))
                    other=next((P.actor[j] for j in P.parts if P.actor[j]!=a and P.parts[j].get('name')==P.parts[i].get('name') and P.parts[j].get('colours') and spread(np.median(X,0)[None],np.array(P.parts[j]['colours'])).min()<=TOL['palette']/2),None)
                    txt=f'{share:.0%} of it is in its own colours; off by {dc:.0f} in hue and {dl:.0f} in lightness'+(f'. These are the colours of {other}' if other and share<.75 else '')
                    v='FAIL' if share<.5 or dc>TOL['chroma_fail'] or dl>TOL['light_fail'] else 'NEEDS REVIEW' if share<.75 or dc>TOL['chroma_review'] or dl>TOL['light_review'] else None
                    if v: say('RND-07',v,'identity' if other and share<.5 else 'colour',i,txt)
                    y,x=np.nonzero(core); y,x=y[fig],x[fig]; c=np.sqrt(full); lit[a].append((np.stack([(x-x.mean())/c,(y-y.mean())/c],1),LX[:,0]-LX[:,0].mean()))
            # RND-09 where this movement puts it
            size=max(3.,math.sqrt(max(full,1))); want=centre(view) if seen>=TOL['min_px'] else None; got=centre(mine); s.tick('RND-09',r,a)
            off=got-want if want is not None else None
            if not g.get('out') and 'p' in g:
                lm=e.get('landmarks') or {}; B=P.parts[i]['bone']; miss=[j for j in B if j not in lm]; far=max([(float(np.linalg.norm(np.array(lm[j],float)-g['p'][k])),j) for k,j in enumerate(B) if j in lm],key=lambda q:q[0]/landmark_limit(q[1],P.h),default=(0,'pelvis'))
                if not far[0]<=landmark_limit(far[1],P.h): say('RND-09','FAIL','stale',i,f'{far[1]} is drawn {far[0]:.1f} pixels from where this movement puts it')
                elif miss: say('RND-09','NEEDS REVIEW','no-landmark',i,f"no landmark for {', '.join(miss)}")
            if off is not None:
                o=float(np.linalg.norm(off))
                if o>max(TOL['place_min'],TOL['place']*size): say('RND-09','FAIL','stale',i,f'its drawing sits {o:.1f} pixels from where this movement puts it')
                elif o>max(TOL['place_min'],TOL['place_review']*size): say('RND-09','NEEDS REVIEW','off-place',i,f'its drawing sits {o:.1f} pixels off its bones')
            # what the next frame is compared with
            z=Seen(); z.g=g; z.n=n; z.off=off; z.area=area/max(seen,1); z.pose=pose[a]; z.face=J[a][1]; A=local(g) if not g.get('out') else None; z.patch=None
            y,x=np.nonzero(mine); z.box=(y.min(),y.max()+1,x.min(),x.max()+1); z.pix=np.where(mine[...,None],im,0)[z.box[0]:z.box[1],z.box[2]:z.box[3]]
            if A is not None:
                fl=dict(dsize=(CW,CH),borderMode=cv2.BORDER_CONSTANT); I=cv2.WARP_INVERSE_MAP
                z.patch=cv2.warpAffine(im,A,flags=cv2.INTER_LINEAR|I,**fl).astype(np.float32); z.own=cv2.warpAffine(mine.astype(np.uint8),A,flags=I,**fl)>0
                z.clear=cv2.warpAffine(((own<0)|mine).astype(np.uint8),A,flags=I,**fl)>0
            now[i]=z
            if i in prev: s.pair(r,n,sh,i,a,prev[i],z,q)
        s.order(r,n,sh,G,cover,own,ix,im,t)
        s.light(r,n,sh,C,lit)
        s.repeats(r,n,t,sh,G,now,still)
        # RND-11 nothing unclaimed
        s.tick('RND-11',r,'film',plate is not None)
        if plate is None: say('RND-11','NEEDS REVIEW','no-plate','film','there is no empty plate of this frame, so something drawn and not declared cannot be told from the background')
        else:
            free=(spread(im,plate)>TOL['unclaimed'])&~(cv2.dilate((own>=0).astype(np.uint8),np.ones((3,3),np.uint8))>0); k,_,st,ce=cv2.connectedComponentsWithStats(free.astype(np.uint8))
            if k>1:
                b=1+int(np.argmax(st[1:,4]))
                if st[b,4]>=TOL['unclaimed_px']: say('RND-11','FAIL','unclaimed','film',f'{st[b,4]} pixels in one piece near ({ce[b][0]:.0f}, {ce[b][1]:.0f}) are drawn and belong to no part')
        for i,e in P.effects.items():
            if within(e,t):
                s.tick('RND-03',r,'effects')
                if i not in M or not M[i].any(): say('RND-03','FAIL','missing-part',i,'the plan has this effect now and nothing of it is drawn')
        return now
    # ---- two frames, one part
    def pair(s,r,n,sh,i,a,u,v,q):
        P=s.P; say=lambda rule,vd,fault,text:s.say(rule,vd,fault,r,i,sh,n,text); size=math.sqrt(max(full_area(v.g),1)) if not v.g.get('out') else 3.
        why=next((x['reason'] for x in P.d.get('redraws',[]) if x['actor']==a and i in x.get('parts',[i]) and x.get('reason') and within(dict(t=x['t']),n/r)),None)
        turn=math.degrees(math.acos(max(-1,min(1,float(np.dot(u.face,v.face)/(np.linalg.norm(u.face)*np.linalg.norm(v.face))))))) if u.face and v.face else 0.
        soft=f'the plan declares a new drawing here ({why})' if why else f'the body turned {turn:.0f} degrees between the two drawings' if turn>=TOL['turn'] else None
        ok=u.off is not None and v.off is not None; s.tick('RND-04',r,a,ok)
        if not ok: say('RND-04','NEEDS REVIEW','not-comparable','too little of it is in view in one of the two frames to compare them')
        else:
            jump=float(np.linalg.norm(v.off-u.off)); ratio=v.area/max(u.area,1e-6)
            if jump>max(TOL['jump_min'],TOL['jump']*size): say('RND-04','NEEDS REVIEW' if soft else 'FAIL','jump',f'it moves {jump:.1f} pixels from one frame to the next that neither the movement nor the camera explains'+(f'; {soft}' if soft else ''))
            elif max(ratio,1/max(ratio,1e-6))>1+TOL['size_jump']: say('RND-04','NEEDS REVIEW' if soft else 'FAIL','size-jump',f'its drawn size changes {ratio:.2f} times in one frame'+(f'; {soft}' if soft else ''))
        if u.patch is None or v.patch is None: say('RND-05','NEEDS REVIEW','not-comparable','it is seen end on, so its outline cannot be compared'); s.tick('RND-05',r,a,0); return
        both=u.clear&v.clear; A,B=u.own&both,v.own&both; join=(A|B).sum(); meet=(A&B).sum()
        if join<CW*CH*.1: say('RND-05','NEEDS REVIEW','not-comparable','too little of it is in view in both frames to compare the drawings'); s.tick('RND-05',r,a,0); return
        s.tick('RND-05',r,a); iou=meet/join; paint=float(np.abs(u.patch-v.patch)[A&B].mean()) if meet else 255.
        bad='FAIL' if iou<TOL['shape_fail'] or paint>TOL['paint_fail'] else 'NEEDS REVIEW' if iou<TOL['shape_review'] or paint>TOL['paint_review'] else None
        restyled=P.colours(i,n/r)!=P.colours(i,(n-1)/r)
        if bad and restyled and iou>=TOL['shape_review']: return                              # new colours on the same drawing, declared: RND-07 holds it to the new ones
        if bad: say('RND-05','NEEDS REVIEW' if soft else bad,'swap',f'it is another drawing than one frame before: outlines overlap {iou:.0%}, paint differs by {paint:.0f} levels'+(f'; {soft}' if soft else ''))
    # ---- depth
    def nearer(s,g,h,at):
        """1 if g is nearer than h where they overlap, -1 if farther, 0 if it cannot be told"""
        def z(k):
            if 'poly' in k: return k['z']
            y,x=np.nonzero(at); a,b=k['p']; d=b-a; u=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/max(d@d,1e-9),0,1); Z=k['z'][0]+(k['z'][1]-k['z'][0])*u; return float(Z.min()),float(Z.max())
        a,b=z(g),z(h); return 1 if a[1]+TOL['depth']<b[0] else -1 if b[1]+TOL['depth']<a[0] else 0
    def order(s,r,n,sh,G,cover,own,ix,im,t):
        P=s.P; I=[i for i in cover if i in ix]; box={i:cv2.boundingRect(cover[i].astype(np.uint8)) for i in I}
        for k,i in enumerate(I):
            for j in I[k+1:]:
                a,b=box[i],box[j]
                if a[0]>=b[0]+b[2] or b[0]>=a[0]+a[2] or a[1]>=b[1]+b[3] or b[1]>=a[1]+a[3]: continue
                same=P.actor[i]==P.actor[j]
                if same and set(P.parts[i].get('bone',[1]))&set(P.parts[j].get('bone',[2])): continue       # joined at a joint: they meet there at the same depth
                O=cover[i]&cover[j]&((own==ix[i])|(own==ix[j]))
                if O.sum()<TOL['order_px']: continue
                e=f'{i}|{j}'; w=s.nearer(G[i],G[j],O)
                if w==0: s.tick('RND-06',r,e,0); s.say('RND-06','NEEDS REVIEW','same-depth',r,e,sh,n,'they overlap at nearly the same depth, so which is in front cannot be worked out'); continue
                near,far=(i,j) if w==1 else (j,i); s.tick('RND-06',r,e); back=(own[O]==ix[far]).mean(); X=im[O]; cn,cf=P.colours(near,t),P.colours(far,t)
                if back>.5: s.say('RND-06','FAIL','order',r,e,sh,n,f'{far} is in front of {near} on {back:.0%} of their overlap, and {near} is nearer the camera'); continue
                if back>.25: s.say('RND-06','NEEDS REVIEW','order',r,e,sh,n,f'{far} covers {near} on {back:.0%} of their overlap, and {near} is nearer the camera')
                if cn and cf:
                    d=lambda c:np.stack([spread(X,np.broadcast_to(np.array(q,np.uint8),X.shape)) for q in c]).min(0)
                    apart=min(float(np.abs(np.array(p,float)-np.array(q,float)).max()) for p in cn for q in cf)
                    if apart<TOL['palette']/2: s.say('RND-06','NEEDS REVIEW','same-colours',r,e,sh,n,'they have the same colours, so only the masks, not the pixels, say which is in front','proxy')
                    elif (d(cf)<d(cn)).mean()>.5: s.say('RND-06','FAIL','order',r,e,sh,n,f'the masks put {near} in front, but the picture shows {far} there')
    # ---- light
    def light(s,r,n,sh,C,lit):
        L=s.P.d.get('light')
        for a,rows in lit.items():
            if a=='set': continue
            s.tick('RND-08',r,a,bool(L and L.get('toward')))
            if not (L and L.get('toward')): s.say('RND-08','NEEDS REVIEW','no-light',r,a,sh,n,'the plan declares no scene light, so the light on this body cannot be measured against anything','declared'); continue
            e,l,_,roll=C; d=(l-e)/np.linalg.norm(l-e); x=np.cross([0,1,0],d); x/=np.linalg.norm(x); y=np.cross(d,x); T=np.array(L['toward'],float); q=np.array([T@x,-T@y])/np.linalg.norm(T); w=math.radians(roll); q=np.array([q[0]*math.cos(w)-q[1]*math.sin(w),q[0]*math.sin(w)+q[1]*math.cos(w)])
            X=np.concatenate([p for p,_ in rows]); Y=np.concatenate([v for _,v in rows]); g=np.linalg.lstsq(X,Y,rcond=None)[0]; m=float(np.linalg.norm(g))
            if np.linalg.norm(q)<.2 or m<TOL['light_min']: s.say('RND-08','NEEDS REVIEW','flat',r,a,sh,n,'the light comes along the camera' if m>=TOL['light_min'] else 'the body is lit flat: no side of it is brighter'); continue
            ang=math.degrees(math.acos(max(-1,min(1,float(g@q)/(m*np.linalg.norm(q))))))
            if ang>TOL['light_angle']: s.say('RND-08','FAIL' if ang>TOL['light_wrong'] else 'NEEDS REVIEW','wrong-side',r,a,sh,n,f'its bright side is {ang:.0f} degrees off the scene light')
    # ---- repeats
    def repeats(s,r,n,t,sh,G,now,still):
        """a part shown exactly as before, for as long as it stays so, against how far the movement took it meanwhile"""
        P=s.P
        for i,v in now.items():
            a=P.actor[i]
            if a=='set' or 'p' not in v.g: continue
            u=still.get(i); s.tick('RND-10',r,a)
            if u is not None and u.box==v.box and np.abs(u.pix.astype(np.int16)-v.pix).mean()<=TOL['same']:
                gone=max(float(np.linalg.norm(x-y)) for x,y in zip(u.g['p'],v.g['p']))
                if gone>=TOL['moved']: s.say('RND-10','FAIL','repeat',r,i,sh,n,f'the same picture as frame {u.n}, while the movement takes it {gone:.1f} pixels on; no hold or longer drawing is declared')
            else: still[i]=v
    def declared(s):
        """what the plan declares is held to its own limits: a hold has a reason; one long drawing is a hold; a hold over real movement is for a person"""
        P=s.P; d=P.d
        for k in ('holds','restyles','redraws'):
            for x in d.get(k,[]):
                if not str(x.get('reason','')).strip(): s.say('RND-10' if k=='holds' else 'RND-07' if k=='restyles' else 'RND-05','FAIL','no-reason','plan',x['actor'],'all',0,f'{k[:-1]} at {x["t"][0]} to {x["t"][1]} s is declared with no reason')
        for a,D in d.get('drawings',{}).items():
            for q in P.shots:
                T=sorted({x for x in D if within(q,x)}|{q['t'][0]})+[q['t'][1]]
                for x,y in zip(T,T[1:]):
                    left=y-x-sum(max(0,min(y,h['t'][1])-max(x,h['t'][0])) for h in d.get('holds',[]) if h['actor']==a)
                    if left>LONGEST_DRAWING+1e-4: s.say('RND-10','FAIL','repeat','plan',a,q['id'],0,f'one drawing from {x:.3f} to {y:.3f} s: longer than {LONGEST_DRAWING:.3f} s is a hold and has to be declared as one, with a reason')
        for h in d.get('holds',[]):
            A,_=P.sample(h['actor'],h['t'][0]); far=0.
            for q in P.m['samples']:
                if A and within(h,q['t']) and h['actor'] in q['actors']: far=max([far]+[math.dist(A[j],p) for j,p in q['actors'][h['actor']]['joints'].items() if j in A])
            if far>.03: s.say('RND-10','NEEDS REVIEW','hold-over-movement','plan',h['actor'],P.shot(h['t'][0])['id'],0,f"held from {h['t'][0]} to {h['t'][1]} s ({h.get('reason')}) while the movement goes on: up to {far*100:.0f} cm",'declared')
        for a in sorted({x for q in P.m['samples'] for x in q['actors']}):
            s.tick('RND-01','plan',a)
            if a not in d['actors']: s.say('RND-01','FAIL','cast','plan',a,'all',0,'it is in the movement and the picture plan does not list it'); continue
            used={j for p in d['actors'][a]['parts'] for j in p.get('bone',[])}; left=sorted(set(P.m['samples'][0]['actors'].get(a,{}).get('joints',{}))-used)
            if left: s.say('RND-01','NEEDS REVIEW','cast','plan',a,'all',0,f"no drawn part is attached to {', '.join(left[:8])}"+(f' and {len(left)-8} more' if len(left)>8 else '')+': nothing says what should be seen there','declared')
        if not d.get('rates'): s.say('RND-01','FAIL','frames','plan','film','all',0,'the plan names no delivered rate')
        extra=set(s.b.get('rates',{}))-{str(r) for r in d.get('rates',[])}
        if extra: s.say('RND-01','FAIL','frames','plan','film','all',0,f'evidence for a rate the plan does not deliver: {sorted(extra)}')
    # ---- the delivered file
    def video(s,r,N,ref):
        say=lambda v,n,t:s.say('RND-12',v,'video',r,'film','all',n,t)
        if not ref: s.need['RND-12',r,'film']+=N; say('NEEDS REVIEW',0,'no delivered video is named, so these frames are not tied to what is delivered'); return
        f=s.base/ref['path']
        if not f.is_file() or sha(f)!=ref.get('sha256'): s.need['RND-12',r,'film']+=N; say('FAIL',0,'the delivered video is missing or is not the file on record'); return
        p=subprocess.run(['ffmpeg','-v','error','-i',str(f),'-map','0:v:0','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True); z=s.P.w*s.P.h*3
        q=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,time_base:frame=best_effort_timestamp','-of','json',str(f)],capture_output=True,text=True).stdout
        V=json.loads(q or '{}'); q=(V.get('streams') or [{}])[0]; q=[str(q.get('width')),str(q.get('height')),q.get('time_base','1/1')]; at=[int(x.get('best_effort_timestamp',-1))*Fraction(q[2]) for x in V.get('frames',[])]; got=len(p.stdout)//z
        if p.returncode or q[:2]!=[str(s.P.w),str(s.P.h)] or got!=N: s.need['RND-12',r,'film']+=N; say('FAIL',0,f'the delivered video decodes to {got} frames of {"x".join(q[:2])}; {N} of {s.P.w}x{s.P.h} were expected'); return
        late=next((n for n,x in enumerate(at) if abs(float(x-at[0])-n/r)>.5*float(Fraction(q[2]))+1e-6),None) if len(at)==N else 0
        if late is not None: say('FAIL',late,f'the delivered video does not show this frame at {late/r:.4f} s: its clock is not {r} a second')
        for n in range(N):
            ok=(r,n) in s.where; s.tick('RND-12',r,'film',ok)
            if not ok: continue
            v=np.frombuffer(p.stdout,np.uint8,z,n*z).reshape(s.P.h,s.P.w,3); im=s.picture(s.where[r,n],'the picture',cv2.IMREAD_COLOR); D=np.abs(v.astype(np.float32)-im).mean(2); h,w=(s.P.h+7)//8,(s.P.w+7)//8
            D=cv2.copyMakeBorder(D,0,h*8-s.P.h,0,w*8-s.P.w,cv2.BORDER_REPLICATE).reshape(h,8,w,8).mean((1,3)); y,x=np.unravel_index(D.argmax(),D.shape)
            if D[y,x]>TOL['video_block']: say('FAIL',n,f'the delivered video is not this frame near ({x*8+4}, {y*8+4}): {D[y,x]:.0f} levels apart')
    # ---- the report
    def report(s):
        out=[]; hit=set(); groups=defaultdict(list)
        for rule,rate,ent,shot,v,fault,n,text,ev in s.raw: groups[rule,str(rate),ent,shot,v,fault,ev].append((n,text))
        owner=lambda e:s.P.actor.get(e,e); expect={r['id']:r['purpose'] for r in REGISTRY}
        for (rule,rate,ent,shot,v,fault,ev),rows in groups.items():
            rows=sorted(set(rows)); runs=[]; step=1
            for n,text in rows:
                if runs and n-runs[-1][1]<=step: runs[-1][1]=n
                else: runs.append([n,n,text])
            for k in {ent,owner(ent)}: hit.add((rule,rate,k))
            key=next(((rule,x,k) for (z,x,k) in s.need if z==rule and str(x)==rate and k in(ent,owner(ent))),None); c=[s.count[key],s.need[key]] if key else [0,1]
            for a,b,text in runs: out.append(finding(rule,v,f'{text} [{rate} a second]' if rate!='plan' else text,expect[rule],shot,None if rate=='plan' else [a,b],ent,ev,c,rate=rate,fault=fault,times=None if rate=='plan' else [round(a/int(rate),4),round(b/int(rate),4)]))
        for (rule,rate,ent),need in s.need.items():
            if (rule,str(rate),ent) not in hit: out.append(finding(rule,'PASS',f'nothing wrong in {s.count[rule,rate,ent]} of {need}'+(f' [{rate} a second]' if rate!='plan' else ''),expect[rule],entity=ent,covered=(s.count[rule,rate,ent],need),unit='frames' if ent=='film' else 'part-frames',rate=str(rate)))
        for r in expect:                                            # a rule that was never applied says so
            if not any(f['rule']==r for f in out): out.append(finding(r,'NEEDS REVIEW','nothing in this film called for this rule, or it could not be applied',expect[r],evidence='declared',fault='not-applied'))
        return out

def check(bundle,plan,motion,base,movement_sha=None):
    """bundle, plan, motion: the three files as read. base: the folder the bundle's paths start from. movement_sha: sha256 of the movement file actually given."""
    want=dict(bundle='rendered-1',plan='picture-plan-1',motion='motion-2')
    for k,x in dict(bundle=bundle,plan=plan,motion=motion).items():
        if not isinstance(x,dict) or x.get('format')!=want[k]: return [finding('RND-01','FAIL',f'the {k} is not in the format {want[k]}','readable evidence, plan and movement',fault='input')]
    if not motion.get('samples') or not plan.get('actors') or not plan.get('shots') or not plan.get('seconds'): return [finding('RND-01','FAIL','the plan or the movement is empty','readable evidence, plan and movement',fault='input')]
    F=[]; src=bundle.get('source') or {}
    if src.get('kind') not in('renderer','observer'): F.append(finding('RND-01','NEEDS REVIEW','the evidence does not say whether masks and landmarks come from the renderer or from an independent observer',evidence='declared',fault='source'))
    m=(plan.get('movement') or {}).get('sha256')
    if movement_sha is None or not m: F.append(finding('RND-01','NEEDS REVIEW','the picture plan is not tied to a movement file by its hash',evidence='declared',fault='binding'))
    elif m!=movement_sha: F.append(finding('RND-01','FAIL','the picture plan was made for another movement file',fault='binding'))
    try:
        J=Judge(bundle,plan,motion,base); J.declared()
        for r in plan.get('rates',[]): J.rate(r)
        return F+J.report()
    except (Bad,KeyError,TypeError,IndexError) as x: return F+[finding('RND-01','FAIL',f'the check could not be carried out: {type(x).__name__}: {x}','readable evidence, plan and movement',fault='input')]

def parent(c,fmt):
    """the one input on record, of the file being judged, that is written in this format: (path, contents)"""
    got=[]
    for p in c.m.d['artifacts'][c.id]['parents'] if c.m is not None else []:
        f=c.m.file(p['id'])
        if f.suffix!='.json' or not f.is_file(): continue
        if sha(f)!=c.m.d['artifacts'][p['id']]['sha256']: raise Bad(f"input {p['id']} is not the file on record")
        try: d=json.loads(f.read_text())
        except (ValueError,OSError): continue
        if isinstance(d,dict) and d.get('format')==fmt: got.append((f,d))
    if len(got)!=1: raise Bad(f'{len(got)} inputs on record are in the format {fmt}; exactly one is needed')
    return got[0]
def gate(c):
    """for studio/gateset.py: judge the rendered-1 file c.file against the plan and movement ON RECORD as its inputs"""
    try: (_,plan),(mf,motion)=parent(c,'picture-plan-1'),parent(c,'motion-2')
    except Bad as x: return [finding('RND-01','FAIL',str(x),'the picture plan and the movement are inputs on record',fault='input')]
    return check(json.loads(Path(c.file).read_text()),plan,motion,Path(c.file).resolve().parent,sha(mf))

def _r(id,purpose,tol,unit,controls,faults,causes,severity='block',inputs=('rendered-1','picture-plan-1','motion-2')):
    return dict(id=id,family='picture',purpose=purpose,applies_to=['rendered'],inputs=list(inputs),unit=unit,tolerance={k:TOL[k] for k in tol},tolerance_source='engineering choice, needs review',department=DEPARTMENT,severity=severity,controls=controls,faults=faults,causes=causes,checker='gates/rendered.py')
def _c(cause,department=DEPARTMENT): return dict(cause=cause,department=department)
CONTROL=['f4:PIC-OK','f4:PIC-OK-FAST']
REGISTRY=[
 _r('RND-01','every frame of every delivered rate is there, unchanged and on time, for everybody in the movement',[],'frames',CONTROL,['f4:PIC-LOST-FRAME','f4:PIC-NO-CAST'],{'frame':_c('a frame was not written, or was changed after it was written'),'cast':_c('the picture plan leaves somebody out','planning'),'binding':_c('the picture plan was made for another movement','planning')}),
 _r('RND-02','the pixels under a mask are that part',['background','background_fail','background_review','palette'],'part-frames',CONTROL,['f4:PIC-BOOT-BG'],{'background-under-mask':_c('the part was masked but its drawing was not composited')}),
 _r('RND-03','every expected part is seen, truly hidden, or out of frame',['min_px','present_fail','present_review','hidden','out'],'part-frames',CONTROL+['f4:PIC-OK-HIDDEN'],['f4:PIC-FINGER','f4:PIC-ACTOR-1RATE','f4:PIC-FALSE-HIDE','f4:PIC-EXTRA'],{'missing-part':_c('the layer of this part was not composited on these frames'),'false-occlusion':_c('the part was dropped and reported as hidden'),'extra-part':_c('a part outside the plan was composited')}),
 _r('RND-04','no part jumps beyond what movement and camera explain',['jump','jump_min','size_jump','turn'],'part-frames',CONTROL+['f4:PIC-OK-CUT'],['f4:PIC-JUMP'],{}),
 _r('RND-05','no part turns into another drawing inside a shot',['shape_fail','shape_review','paint_fail','paint_review','turn'],'part-frames',CONTROL+['f4:PIC-OK-CUT'],['f4:PIC-SWAP'],{'swap':_c('two unrelated drawings follow each other with no drawing between them','drawing')}),
 _r('RND-06','the nearer part is in front',['order_px','depth'],'pair-frames',CONTROL,['f4:PIC-ORDER','f4:PIC-ORDER-PIXELS'],{'order':_c('the layer order does not follow depth')}),
 _r('RND-07','a part keeps the colours of its model sheet or of a declared restyle',['palette','chroma_fail','chroma_review','light_fail','light_review'],'part-frames',CONTROL+['f4:PIC-OK-RESTYLE'],['f4:PIC-IDENTITY','f4:PIC-DRIFT'],{'identity':_c('the art of another character was used','drawing')}),
 _r('RND-08','bodies are lit from the side the scene light is on',['light_angle','light_wrong','light_min'],'actor-frames',CONTROL,['f4:PIC-LIGHT'],{'wrong-side':_c('the shading was painted for another light direction','drawing')}),
 _r('RND-09','a part is where this movement puts it',['place','place_review','place_min'],'part-frames',CONTROL,['f4:PIC-STALE','f4:PIC-STALE-RELABELLED'],{'stale':_c('the frame was rendered from another version of the movement')}),
 _r('RND-10','a repeated picture is one the plan declares',['same','moved'],'part-frames',CONTROL+['f4:PIC-OK-HOLD'],['f4:PIC-REPEAT','f4:PIC-LONG-DRAWING'],{'repeat':_c('an earlier frame was written again in place of this one')}),
 _r('RND-11','nothing is drawn that no mask accounts for',['unclaimed','unclaimed_px'],'frames',CONTROL,['f4:PIC-UNCLAIMED'],{}),
 _r('RND-12','the delivered video shows these frames',['video_block'],'frames',CONTROL,['f4:PIC-VIDEO'],{'video':_c('the video was encoded from other frames','assembly')}),
]
if __name__=='__main__':
    if len(sys.argv)!=4: sys.exit('python3 gates/rendered.py RENDERED.json PICTURE-PLAN.json MOVEMENT.json')
    b,p,m=map(Path,sys.argv[1:]); E=check(json.loads(b.read_text()),json.loads(p.read_text()),json.loads(m.read_text()),b.resolve().parent,sha(m))
    for f in E: print(f"{f['verdict']:13}{f['rule']} {f['entity']} shot {f['shot']} {f['frames'] or ''} {f['observed']}")
    sys.exit(1 if any(f['verdict']=='FAIL' for f in E) else 3 if any(f['verdict']!='PASS' for f in E) else 0)
