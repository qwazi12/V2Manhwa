"""RENDERED PICTURE GATE. Judges the final composite, frame by frame, at every delivered rate, part by part.

What is compared with what (nothing is compared with itself):
  PLAN + MOVEMENT + CAMERA say where every part must be   <->   MASKS say which pixels are that part   <->   PIXELS of the final picture
The gate works out itself what must be seen. The `expected` block of a record is only a claim, held to that; `observed` never supplies it.

INPUTS (FOUNDATION.md, contract revision 2.1)
  rendered-2      {format, rates:{"24" or "24000/1001":{frames:[parts-2 ...], video:{path,sha256}}}}      paths are relative to the file
                  One field is added to parts-2: plate:{path,sha256}, the same frame with nobody in it. It is what tells a part from the background.
  picture-plan-2  what must be seen, from the plan, never from the renderer. Every moment is a native sample index; ranges [a,b] stop before b.
                  {format, motion:{sha256}, camera:{sha256}, fps:[24,[48,1]], size:[w,h], shots:[{id,i:[a,b]}],
                   actors:{actor:{parts:[{id,name,side,bone:[joint,joint],width,colours:[[b,g,r]]}]}},       width in metres, colours from the approved model sheet
                   set:[{id,points:[[x,y,z]..],colours}],   effects:[{id,i}],      set pieces that may hide somebody; dust, shadows and the like
                   drawings:{actor:[i..]},                  when each new drawing goes on screen; none listed = a new drawing on every frame
                   holds:[{actor,i,reason}], restyles:[{actor,parts?,i,colours,reason}], redraws:[{actor,parts?,i,reason}], light:{toward:[x,y,z]}}
  camera-1        {format, samples:{shot:[{i, matrix}]}}     the 3 x 4 matrix of parts-2 for every exported sample: (x, y, depth in metres) times depth. Right-handed.
  motion-3        the movement

RULES
  RND-01 every output frame of every rate is there, unchanged, the right size, on a native sample, and the plan covers everybody in the movement
  RND-02 the pixels under a visible mask are that part, not the background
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
  RND-13 every record is bound to this movement, skeleton, camera, plan and to layer versions on record, and says who observed and who expected
  RND-14 fingers and contacts are confirmed by somebody other than the renderer
A part of which nothing is seen gets NOT APPLICABLE lines, with a typed reason, for the rules that would have to see it; RND-03 judges whether it is really hidden, from
its projection and the masks of the nearer parts over it. PARTIAL means partly behind something nearer, or cut by the edge of the frame.
Where numbers cannot decide, the line is NEEDS REVIEW and names frame and part; a person settles it with a signed decision on that exact file and version of this
check (studio/manifest.py resolve). All limits are in TOL and LANDMARK: engineering choices; none has been tuned on real footage."""
import sys,os,re,json,math,hashlib,subprocess
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import numpy as np, cv2
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
if str(ROOT/'finish') not in sys.path: sys.path.insert(0,str(ROOT/'finish'))
from exposure import CADENCE

VERSION=RULES='rnd-2.1'
TOL=dict(
 min_px=12,                   # pixels: a part (or what is left of it) smaller than this cannot be judged
 background=8,                # levels: a pixel this near the empty plate shows the background
 background_fail=.10, background_review=.03,        # share of a part that shows the background
 palette=40,                  # levels a channel: a pixel this near a model sheet colour is that colour (leaves room for shading)
 present_fail=.50, present_review=.70,              # drawn area as a share of the area the movement says is in the frame
 hidden=.90,                  # share of a hidden part that its named occluders must cover
 hidden_claim=.70, seen_claim=.98,                  # covered share, worked out from bones, from which "occluded" may be claimed, and above which "partial" may not
 visible_claim=.25,           # share covered or outside the frame above which it is "partial", not "visible"
 out=.10,                     # share of a part that may still be in frame when it is said to be out of it
 stray=.05,                   # share of a visible mask that may lie outside the whole-part mask, or be claimed by another part too
 jump=.06, jump_min=2.0,      # unexplained move between frames, as a share of the part's size, and never under this many pixels
 size_jump=.30,               # unexplained change of area between frames
 shape_fail=.60, shape_review=.75,                  # overlap of a part's outline with itself one frame earlier, in its own frame of reference
 paint_fail=40., paint_review=22.,                  # mean level difference of its paint, likewise
 turn=20.,                    # degrees: a body that turned this far between two drawings may look different; a person decides
 order_px=20, depth=.05,      # pixels of overlap, metres of depth: below these, order cannot be judged
 chroma_fail=16., chroma_review=8., light_fail=30., light_review=15.,      # Lab colour drift from the model sheet
 light_angle=60., light_wrong=100., light_min=4.,   # degrees off the scene light; levels of lightness across a body below which it is flat
 place=.25, place_review=.15, place_min=2.0,        # distance of a drawing from its bones: share of part size, and never under this many pixels
 same=1.0, moved=1.5,         # mean level difference of a repeated picture; pixels of movement that ought to have been seen
 held=.03,                    # metres a body may move under a declared hold before a person has to look
 unclaimed=30, unclaimed_px=20,                      # levels from the plate; pixels in one piece
 video_block=14.)             # mean level difference, in brightness or colour, of the worst 8x8 block between a frame and the delivered video
LONGEST_DRAWING=Fraction(max(hold for _,hold in CADENCE.values()),24)      # seconds: the owner's cadence table; one drawing longer than this is a hold and is declared as one
FINGER=re.compile(r'[LR](thumb|index|middle|ring|little)\d')
class Bad(ValueError): pass

# ================================================================ findings (also used by gates/soundtrack.py and studio/lineage.py)
def ranges(U):
    """whole numbers as [[first,last],...]; anything else as a sorted list"""
    U=set(U)
    if not all(isinstance(u,int) for u in U): return sorted(U,key=str)
    out=[]
    for u in sorted(U):
        if out and out[-1][1]==u-1: out[-1][1]=u
        else: out.append([u,u])
    return out
def finding(rule,verdict,observed,expected='',*,entity,units=(),required=None,unit,kind='measured',source='',artifact=('','','',''),checker=('gates/rendered.py',VERSION),shot='all',frames=None,at='',**more):
    """one line of evidence. artifact: (id, sha256, version, fingerprint) of the file judged. units: exactly what was judged; required: exactly what had to be (the same when not given).
    A PASS is refused here unless it was measured or reviewed and the two sets are the same and not empty."""
    done=set(units); need=done if required is None else set(required); short=sorted(need-done,key=str); extra=sorted(done-need,key=str)
    if verdict=='PASS' and (kind not in('measured','reviewed') or not need or short or extra):
        verdict='NEEDS REVIEW'; observed=f"{observed} (not enough for a pass: evidence is {kind}, {len(short)} of {len(need)} not judged, {len(extra)} not asked for)"
    uid=at or (f'{frames[0]}-{frames[1]}' if frames else 'all')
    return dict(rule=rule,verdict=verdict,shot=shot,frames=list(frames) if frames is not None else None,expected=expected,observed=str(observed)[:400],
        key='',unit_id=uid+(f"/{more['fault']}" if more.get('fault') else ''),entity=entity,units=ranges(done),missing_units=ranges(short),unit=unit,
        evidence=dict(kind=kind,artifact=artifact[0],sha256=artifact[1],version=artifact[2] if len(artifact)>2 else '',fingerprint=artifact[3] if len(artifact)>3 else '',checker=checker[0],checker_version=checker[1],source=source),**more)

def stamp_all(F,artifact):
    """tie findings to the file they are about and write their keys (contract 2.1, item 4). Two lines about one thing get #2, #3."""
    seen=defaultdict(int)
    for f in F:
        e=f['evidence']
        if not e['artifact']: e.update(zip(('artifact','sha256','version','fingerprint'),artifact))
        f['key']='|'.join(str(x) for x in (f['rule'],f['entity'],f['unit_id'],e['artifact'],e['version'],e['fingerprint'],e['sha256'],e['checker_version']))
        if not f['observed'].startswith(f"{f['entity']}: "): f['observed']=f"{f['entity']}: {f['observed']}"       # studio/manifest.py names a finding by rule, shot, frames and this text: without the entity one signature would settle two fingers
        seen[f['key']]+=1
        if seen[f['key']]>1: f['key']+=f"#{seen[f['key']]}"
    return F

# steady() (from studio/manifest.py sha, _stamp and _local_hashable), LANDMARK (the limits of gates/rendered_key_alignment.py) and the frame clock in
# Judge.video (gates/rendered_temporal_quality.py probe, here at any rate) are adapted from dot/takeover-local-20261227 f6b214e.
def steady(p):
    """the bytes of a file, refused when it changed while it was read or is a cloud placeholder with nothing in it yet"""
    p=Path(p); mark=lambda q:(q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns); before=p.stat()
    if getattr(before,'st_flags',0)&0x40000000 and before.st_size: raise Bad(f'{p.name} is not on this machine (a cloud placeholder)')
    with p.open('rb') as f: raw=f.read(); last=os.fstat(f.fileno())
    if len(raw)!=before.st_size or mark(last)!=mark(before) or mark(p.stat())!=mark(before): raise Bad(f'{p.name} changed while it was read')
    return raw
def sha(p): return hashlib.sha256(steady(p)).hexdigest()
def on_record(m,i,p): a=m.d['artifacts'][i]; return i,sha(p),a['version'],a['fp']
def digest(o): return hashlib.sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()
LANDMARK=dict(pose=(3,.01),hand=(2,.006),foot=(2,.0045))         # (fewest pixels, share of picture height) a landmark may be from where the movement puts it
def landmark_limit(joint,h):
    j=joint[1:] if joint[0] in 'LR' else joint; k='hand' if FINGER.match(joint) or j in('wrist','hand') else 'foot' if j in('ankle','heel','ball','toe') else 'pose'
    return max(LANDMARK[k][0],LANDMARK[k][1]*h)

# ================================================================ what must be seen
def rate_of(hz):
    """a rate as an exact fraction: 24, [24000, 1001] or '24000/1001'. str() of it is the name of the rate."""
    return Fraction(*hz) if isinstance(hz,list) else Fraction(hz)
def camera_matrix(eye,look,fov,w,h,roll=0.):
    """a camera-1 matrix from a place, a point it looks at and a width of view in degrees. Right-handed: right = forward x up."""
    e=np.array(eye,float); d=np.array(look,float)-e; d/=np.linalg.norm(d); x=np.cross(d,[0,1,0]); x/=np.linalg.norm(x); y=np.cross(d,x); a=math.radians(roll); k=w/2/math.tan(math.radians(fov)/2)
    x,y=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a); M=np.stack([k*x+w/2*d,k*y+h/2*d,d]); return np.column_stack([M,-M@e])
def inside(r,i): return r['i'][0]<=i<r['i'][1]

class Plan:
    """where everything must be at a native sample: worked out from plan, movement and camera only"""
    def __init__(s,plan,motion,camera):
        s.d=plan; s.m=motion; s.w,s.h=plan['size']; s.shots=plan['shots']; s.parts={}; s.actor={}; s.hz=rate_of(motion['hz']); s.S=motion['samples']; s.last=len(s.S)-1
        for a,A in plan['actors'].items():
            for p in A['parts']:
                if p['id'] in s.parts: raise Bad(f"part id {p['id']} is used twice in the plan")
                s.parts[p['id']]=p; s.actor[p['id']]=a
        for p in plan.get('set',[]): s.parts[p['id']]=p; s.actor[p['id']]='set'
        s.effects={e['id']:e for e in plan.get('effects',[])}
        if [q['i'] for q in s.S]!=list(range(len(s.S))) or motion.get('samples_n')!=len(s.S): raise Bad('the samples of the movement are not numbered 0 to samples_n - 1 without a gap')
        s.cam={(q,c['i']):np.array(c['matrix'],float) for q,C in camera['samples'].items() for c in C}
        for M in s.cam.values():
            if M.shape!=(3,4) or not np.isfinite(M).all() or abs(np.linalg.norm(M[2,:3])-1)>1e-3: raise Bad('a camera matrix is not 3 x 4 with depth in metres')
            if np.linalg.det(M[:,:3])<=0: raise Bad('the camera is mirrored (left-handed): it would swap every left and right')
    def shot(s,i):
        q=[q for q in s.shots if inside(q,i)]
        if len(q)!=1: raise Bad(f'{len(q)} shots of the plan cover sample {i}')
        return q[0]
    def camera(s,q,i):
        if (q['id'],i) not in s.cam: raise Bad(f"the camera of shot {q['id']} is not given at sample {i}")
        return s.cam[q['id'],i]
    def drawn_for(s,actor,i):
        """the sample the drawing on screen at i was drawn for"""
        first=s.shot(i)['i'][0]; D=[d for d in s.d.get('drawings',{}).get(actor,[]) if d<=i]; p=max(D+[first]) if D else i
        for h in s.d.get('holds',[]):
            if h['actor']==actor and inside(h,i): p=max(h['i'][0],first)
        return p
    def absent(s,actor,i): return any(p['state']=='absent' and p['i'][0]<=i<=p['i'][1] for p in s.m.get('presence',{}).get(actor,[]))
    def colours(s,part,i):
        for r in s.d.get('restyles',[]):
            if r['actor']==s.actor[part] and part in r.get('parts',[part]) and inside(r,i): return r['colours']
        return s.parts[part].get('colours')
    def geometry(s,part,M,J):
        """a limb: dict(p=both ends, w=width, z=both depths); a set piece: dict(poly, z); or dict(out) or dict(unknown=why). Pixels, and metres of depth."""
        def see(p): q=M@np.append(np.array(p,float),1); return (q[:2]/q[2],q[2]) if q[2]>.05 else (None,q[2])
        P=s.parts[part]; f=float(np.sqrt(np.linalg.norm(np.cross(M[0,:3],M[2,:3]))*np.linalg.norm(np.cross(M[1,:3],M[2,:3]))))        # pixels a metre at one metre
        if 'points' in P:
            Q=[see(p) for p in P['points']]; behind=[q[0] is None for q in Q]
            if any(behind): return dict(out=True) if all(behind) else dict(unknown='a set piece passes through the camera')
            return dict(poly=np.array([q[0] for q in Q]),z=(min(q[1] for q in Q),max(q[1] for q in Q)))
        lost=[j for j in P['bone'] if J is None or j not in J]
        if lost: return dict(unknown='the movement has no position for '+', '.join(lost))
        (a,za),(b,zb)=(see(J[j]) for j in P['bone'])
        if a is None or b is None: return dict(out=True) if a is None and b is None else dict(unknown='it passes through the camera')
        return dict(p=(a,b),w=P['width']*f*(1/za+1/zb)/2,z=(za,zb))
def stamp(shape,g):
    """the outline a part should fill, drawn on the frame"""
    m=np.zeros(shape,np.uint8); f=lambda q:tuple(int(round(v*16)) for v in np.clip(q,-1e5,1e5))
    if 'poly' in g: cv2.fillPoly(m,[np.array([f(q) for q in g['poly']],np.int32)],1,cv2.LINE_8,4); return m>0
    a,b=g['p']; d=b-a; n=np.linalg.norm(d); u=d/n if n>1e-6 else np.array([1.,0]); v=np.array([-u[1],u[0]])*g['w']/2
    cv2.fillPoly(m,[np.array([f(q) for q in (a+v,b+v,b-v,a-v)],np.int32)],1,cv2.LINE_8,4)
    for q in g['p']: cv2.circle(m,f(q),max(1,int(round(g['w']*8))),1,-1,cv2.LINE_8,4)
    return m>0
def full_area(g):
    if 'poly' in g: return float(cv2.contourArea(np.float32(g['poly'])))
    return float(np.linalg.norm(g['p'][1]-g['p'][0])*g['w']+math.pi*g['w']**2/4)
def nearer(g,h,at):
    """1 if g is nearer than h on these pixels, -1 if farther, 0 if it cannot be told"""
    def z(k):
        if 'poly' in k: return k['z']
        y,x=yx(at); a,b=k['p']; d=b-a; u=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/max(d@d,1e-9),0,1); Z=k['z'][0]+(k['z'][1]-k['z'][0])*u; return float(Z.min()),float(Z.max())
    a,b=z(g),z(h); return 1 if a[1]+TOL['depth']<b[0] else -1 if b[1]+TOL['depth']<a[0] else 0
CW,CH=48,32
def local(g):
    """picture <- the part's own frame of reference, 48 x 32: along the limb and across it. None when it is seen end on."""
    if 'poly' in g: a,b=g['poly'].min(0),g['poly'].max(0); src=np.float32([a,[b[0],a[1]],[a[0],b[1]]])
    else:
        a,b=g['p']; d=b-a; n=np.linalg.norm(d)
        if n<.5*g['w']: return None
        u=d/n; v=np.array([-u[1],u[0]])*g['w']*.75; a,b=a-u*g['w']*.3,b+u*g['w']*.3; src=np.float32([a-v,b-v,a+v])
    return cv2.getAffineTransform(np.float32([[0,0],[CW,0],[0,CH]]),src)
def yx(m):
    """rows and columns of the pixels of a mask (np.nonzero, several times faster on a mostly empty one)"""
    q=cv2.findNonZero(m.astype(np.uint8)); q=q if q is None else q.reshape(-1,2); return (q[:,1],q[:,0]) if q is not None else (np.zeros(0,int),)*2
def centre(m): y,x=yx(m); return np.array([x.mean(),y.mean()])
def spread(a,b): return np.abs(a.astype(np.int16)-b.astype(np.int16)).max(axis=-1)
def off_palette(X,colours): return np.stack([spread(X,np.broadcast_to(np.array(c,np.uint8),X.shape)) for c in colours]).min(0)
def lab(c): return cv2.cvtColor((np.asarray(c,np.float32).reshape(1,-1,3)/255),cv2.COLOR_BGR2LAB)[0]
def fat(m,n=3): return cv2.dilate(m.astype(np.uint8),np.ones((n,n),np.uint8))>0

NONE=dict(absent='the movement says that this actor is not in the scene',out='by plan and camera it is outside the frame',hidden='nothing of it is seen: projection and occluder are judged by RND-03',sliver='too few of its pixels are seen to judge',unknown='its place could not be worked out: RND-03 fails')
NONE['not-drawn']='nothing of it is drawn where it should be seen: RND-03 fails'
def block_difference(a,b):
    """mean level difference of every 8 x 8 block: the largest of brightness and the two colour channels. Colour is compared at half size, because ordinary
    video formats keep no more than that; a whole missing finger still shows in both."""
    h,w=a.shape[:2]; H,W=-h%16,-w%16; out=[]; A,B=(cv2.cvtColor(cv2.copyMakeBorder(q,0,H,0,W,cv2.BORDER_REPLICATE),cv2.COLOR_BGR2YCrCb).astype(np.float32) for q in(a,b)); H,W=h+H,w+W
    for k in range(3):
        p,q=A[...,k],B[...,k]
        if k: p,q=(v.reshape(H//2,2,W//2,2).mean((1,3)) for v in(p,q))
        n=4 if k else 8; out.append(np.abs(p-q).reshape(H//8,n,W//8,n).mean((1,3)))
    return np.max(out,0)
class Part:                                                       # one part in one frame: what was expected, what was observed
    def __init__(s,**k): s.__dict__.update(k)
class Frame:
    def __init__(s,**k): s.__dict__.update(k)

class Judge:
    def __init__(s,bundle,plan,motion,camera,base,bound,layers,artifact):
        s.b=bundle; s.P=Plan(plan,motion,camera); s.base=Path(base); s.bound=bound; s.layers=layers; s.artifact=artifact; s.raw=[]; s.done=defaultdict(set); s.need=defaultdict(set); s.cache={}; s.images={}; s.none=defaultdict(list)
    # ---- keeping score
    def tick(s,rule,rate,ent,n,judged=True):
        s.need[rule,rate,ent].add(n)
        if judged: s.done[rule,rate,ent].add(n)
    def say(s,rule,verdict,fault,rate,entity,shot,n,text,kind='measured'): s.raw.append((rule,rate,entity,shot,verdict,fault,n,text,kind))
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
        P=s.P; E=s.b['rates'].get(str(r)) or {}; per=P.hz/rate_of(r); by=defaultdict(list); prev={}; still={}; pshot=None
        if per.denominator!=1: s.say('RND-01','FAIL','clock','plan',f'{r} a second','all',0,f'frames at {r} a second do not fall on samples at {P.hz} a second: this rate cannot be exported from this movement'); return
        N=int(Fraction(P.last)/per)
        for d in E.get('frames') or []: by[d.get('frame')].append(d)
        odd=[n for n in by if not isinstance(n,int) or not 0<=n<N]
        if odd: s.say('RND-01','FAIL','frames',r,'film','all',0,f'evidence for frames the plan does not have: {odd[:5]}')
        for n in range(N):
            i=n*int(per); q=P.shot(i); D=by.get(n,[]); im=None
            try:
                if len(D)!=1: raise Bad('no evidence for this frame' if not D else 'this frame is listed more than once')
                if D[0].get('format')!='parts-2': raise Bad('the evidence is not in the format parts-2')
                if D[0].get('i')!=i: raise Bad(f"it says it shows sample {D[0].get('i')}; frame {n} at {r} a second is sample {i}")
                if rate_of(D[0].get('fps') or 0)!=rate_of(r) or D[0].get('shot')!=q['id']: raise Bad(f"it says it is of shot {D[0].get('shot')} at {D[0].get('fps')} a second; it is of shot {q['id']} at {r}")
                z=D[0]['image']; im=s.picture(z,'the picture',cv2.IMREAD_COLOR); s.images[r,n]=z
                if (z.get('width'),z.get('height'))!=(P.w,P.h): raise Bad(f"the picture is listed as {z.get('width')}x{z.get('height')}, not {P.w}x{P.h}")
            except (Bad,KeyError,TypeError) as x: s.say('RND-01','FAIL','frame',r,'film',q['id'],n,str(x))
            s.tick('RND-01',r,'film',n,im is not None)
            if q['id']!=pshot: prev,still,pshot={},{},q['id']       # a cut the plan declares: nothing carries over
            prev=s.frame(Frame(r=r,n=n,i=i,q=q,shot=q['id'],d=D[0],im=im),prev,still) if im is not None else {}
        s.video(r,N,E.get('video'))
    def frame(s,f,prev,still):
        """judge one frame. Returns what the next one is compared with."""
        P=s.P; f.say=lambda rule,v,fault,ent,text,kind='measured':s.say(rule,v,fault,f.r,ent,f.shot,f.n,text,kind); f.tick=lambda rule,ent,judged=True:s.tick(rule,f.r,ent,f.n,judged); f.M=P.camera(f.q,f.i)
        s.bindings(f); s.masks(f); s.expect(f); now={}; f.lit=defaultdict(list)
        for i,g in f.G.items():
            p=s.present(f,i,g)
            if p is None: s.skip(f,i,'unknown'); continue
            if not p.area and (f.obs.get(i) or {}).get('landmarks') and not g.get('out'): f.tick('RND-09',i); f.say('RND-09','FAIL','invented-landmark',i,'landmarks are given for a part of which nothing is seen: they cannot have been observed')
            if p.area<TOL['min_px']: s.skip(f,i,'out' if p.gone else 'sliver' if p.area else 'hidden' if f.behind.get(i,0)>=TOL['hidden_claim'] else 'not-drawn'); continue
            s.pixels(f,p); s.placed(f,p); s.remember(f,p); now[i]=p
            if i in prev: s.pair(f,prev[i],p)
        s.order(f); s.light(f); s.repeats(f,now,still); s.unclaimed(f); s.confirmed(f)
        return now
    def skip(s,f,i,why):
        """the rules that need to see a part have nothing to look at: said, with a typed reason (absent, out, hidden, sliver, not-drawn, unknown), never left out"""
        for rule in ('RND-02','RND-04','RND-05','RND-07','RND-09','RND-10') if why!='absent' else ('RND-02','RND-03','RND-04','RND-05','RND-07','RND-09','RND-10'): s.none[rule,f.r,i,f.shot,why].append(f.n)
    # ---- RND-13
    def bindings(s,f):
        d=f.d; B=d.get('bound_to') or {}; e,o=d.get('expected') or {},d.get('observed') or {}; bad=[]; f.tick('RND-13','film')
        for k,want in s.bound.items():
            have=B.get(k)
            if k=='skeleton' and isinstance(have,str) and len(set(want.values()))==1: have={a:have for a in want}
            if want is not None and have!=want: bad.append(f'it is bound to another {k}')
        L=B.get('layers') or []
        if not L: bad.append('it names no layer it was made from')
        if s.layers is None: f.say('RND-13','NEEDS REVIEW','layers','film','no list of layers on record was given to hold its layers against','declared')
        else: bad+=[f"its layer {l.get('id')} version {l.get('version')} is not on record" for l in L if l.get('sha256') not in s.layers]
        ids={l.get('id') for l in L}; bad+=[f"{p.get('id')} comes from the layer {p.get('layer')}, which is not among its layers" for p in o.get('parts',[]) if (p.get('visible') or p.get('amodal')) and p.get('layer') not in ids][:3]
        if bad: f.say('RND-13','FAIL','binding','film','; '.join(bad[:5]))
        if e.get('source')!='plan+projection': f.say('RND-13','FAIL','same-source','film',f"what is expected comes from {e.get('source')!r}; it must come from plan and projection, never from what was observed")
        w=o.get('observer') or {}
        if o.get('source') not in('renderer','observer') or not w.get('name') or not w.get('version'): f.say('RND-13','FAIL','observer','film','it does not say who observed: renderer or observer, with a name and version')
        z=(d.get('projection') or {}).get('matrix')
        if z is None or np.shape(z)!=(3,4) or np.abs(np.array(z,float)-f.M).max()>1e-3*max(1,np.abs(f.M).max()): f.say('RND-13','FAIL','projection','film','its projection is not the one of the camera on record')
    # ---- reading the evidence
    def masks(s,f):
        """f.vis, f.whole: masks by part; f.own: which part each pixel shows (-1 none); f.ix: part -> its number in f.own"""
        P=s.P; O=defaultdict(list); f.vis={}; f.whole={}; f.own=np.full((P.h,P.w),-1,np.int16); f.ix={}; taken=np.zeros((P.h,P.w),bool)
        for o in (f.d.get('observed') or {}).get('parts',[]): O[o.get('id')].append(o)
        for i,rows in O.items():
            if i not in P.parts and i not in P.effects: f.say('RND-03','FAIL','extra-part',str(i),'it is observed, and the plan has no such part')
            if len(rows)>1: f.say('RND-03','FAIL','extra-part',str(i),f'it is observed {len(rows)} times')
            for k,store in (('visible',f.vis),('amodal',f.whole)):
                try:
                    if rows[0].get(k): store[i]=s.picture(rows[0][k],f'the {k} mask of {i}',cv2.IMREAD_GRAYSCALE)>127
                except (Bad,KeyError,TypeError) as x: f.say('RND-03','FAIL','mask',str(i),str(x))
        for k,(i,m) in enumerate(f.vis.items()):
            twice=int((m&taken).sum())
            if twice>max(TOL['min_px'],TOL['stray']*m.sum()): f.say('RND-06','FAIL','claimed-twice',str(i),f'{twice} of its visible pixels are claimed by another part too: only one can be seen')
            f.own[m&~taken]=k; taken|=m; f.ix[i]=k
        f.obs={i:rows[0] for i,rows in O.items()}
        try: f.plate=s.picture(f.d['plate'],'the empty plate',cv2.IMREAD_COLOR) if f.d.get('plate') else None
        except (Bad,KeyError,TypeError) as x: f.plate=None; f.say('RND-11','FAIL','plate','film',str(x))
    def expect(s,f):
        """f.G: where every part is; f.F: the outline it should fill; f.behind: share of it that nearer parts cover, all from plan, movement and camera"""
        P=s.P; f.G={}; f.F={}; f.behind={}; f.drawn={}; J={}
        for i in P.parts:
            a=P.actor[i]
            if a!='set' and P.absent(a,f.i):                         # the movement says this actor is not in the scene
                s.skip(f,i,'absent')
                if f.obs.get(i) and (i in f.vis or i in f.whole): f.tick('RND-03',i); f.say('RND-03','FAIL','extra-part',i,'it is drawn while the movement says that its actor is absent')
                continue
            if a!='set' and a not in J: f.drawn[a]=P.drawn_for(a,f.i); J[a]=((P.S[f.drawn[a]]['actors'].get(a) or {}).get('joints'))
            f.G[i]=P.geometry(i,f.M,J.get(a))
            if not f.G[i].get('out') and not f.G[i].get('unknown'): f.F[i]=stamp(f.own.shape,f.G[i])
        box={i:cv2.boundingRect(m.astype(np.uint8)) for i,m in f.F.items()}; f.meet=[]
        I=list(f.F); hid={i:np.zeros_like(f.F[i]) for i in I}
        for k,i in enumerate(I):
            for j in I[k+1:]:
                a,b=box[i],box[j]
                if a[0]>=b[0]+b[2] or b[0]>=a[0]+a[2] or a[1]>=b[1]+b[3] or b[1]>=a[1]+a[3]: continue
                O=f.F[i]&f.F[j]
                if not O.any(): continue
                f.meet.append((i,j)); w=nearer(f.G[i],f.G[j],O)
                if w==1: hid[j]|=O
                if w==-1: hid[i]|=O
        for i in I: f.behind[i]=hid[i].sum()/max(1,f.F[i].sum())
        f.claim={}
        for e in (f.d.get('expected') or {}).get('parts',[]):
            if e.get('id') in f.claim or e.get('id') not in P.parts: f.say('RND-03','FAIL','extra-claim',str(e.get('id')),'the expected list has it twice' if e.get('id') in f.claim else 'the expected list has it and the plan does not')
            f.claim[e.get('id')]=e
    # ---- RND-03
    def present(s,f,i,g):
        """is this part accounted for? Returns the part, or None when it cannot be placed"""
        f.tick('RND-03',i); say=lambda v,fault,text:f.say('RND-03',v,fault,i,text)
        if g.get('unknown'): say('FAIL','no-place',g['unknown']); return None
        none=np.zeros_like(f.own,bool); V=f.own==f.ix[i] if i in f.ix else none; A=f.whole.get(i); F=f.F.get(i); full=0. if g.get('out') else full_area(g); inside_=int(F.sum()) if F is not None else 0
        p=Part(i=i,a=s.P.actor[i],g=g,V=V,A=A,F=F,full=full,area=int(V.sum()),gone=False); e=f.claim.get(i); state=e.get('state') if e else None; gone=g.get('out') or inside_<=TOL['out']*full
        if e is None: say('FAIL','claim','it is in the plan and not in the expected list of this frame')
        elif state not in('visible','partial','occluded','out'): say('FAIL','claim',f'it is expected to be {state!r}; that is not visible, partial, occluded or out')
        elif state=='out' and not gone: say('FAIL','claim',f'it is expected out of the frame, but the camera has {inside_/full:.0%} of it in frame')
        elif state!='out' and (g.get('out') or not inside_): say('FAIL','claim',f'it is expected to be {state}, but the camera has it out of the frame')
        elif state=='occluded' and f.behind[i]<TOL['hidden_claim']: say('FAIL','false-occlusion',f'it is expected to be hidden, but by plan and camera only {f.behind[i]:.0%} of it is behind anything')
        elif state=='visible' and max(f.behind[i],1-inside_/full)>TOL['visible_claim']: say('FAIL','claim',f'it is expected to be wholly visible, but by plan and camera {f.behind[i]:.0%} of it is behind something and {max(0,1-inside_/full):.0%} is out of the frame')
        elif state=='partial' and inside_>=.97*full and not any(i in e_ for e_ in f.meet): say('FAIL','claim','it is expected to be partly hidden, but by plan and camera nothing covers it and all of it is in the frame')
        elif state=='partial' and f.behind[i]>TOL['seen_claim']: say('FAIL','claim','it is expected to be seen, but by plan and camera something nearer covers all of it')
        p.gone=gone
        if gone: return p
        if full<TOL['min_px']: say('NEEDS REVIEW','too-small',f'it is only {full:.0f} pixels in this framing: too small to tell'); return p
        if A is None and not p.area: say('FAIL','missing-part',f'nothing of it is drawn; {inside_} pixels of it should be in the frame'); return p
        if A is None: say('NEEDS REVIEW','no-amodal','its whole outline is not given, so what is hidden of it is not known'); A=p.A=V|(F&(f.own>=0))
        whole=int(A.sum()); stray=int((V&~A).sum()); hidden=A&~V; bare=int((hidden&(f.own<0)).sum())
        if stray>max(TOL['min_px'],TOL['stray']*p.area): say('FAIL','mask',f'{stray} of its visible pixels are outside its own whole outline')
        if whole<TOL['present_fail']*inside_: say('FAIL','missing-part',f'only {whole/inside_:.0%} of what should be in the frame is drawn')
        elif whole<TOL['present_review']*inside_: say('NEEDS REVIEW','small-part',f'{whole/inside_:.0%} of what should be in the frame is drawn')
        if bare>max(TOL['min_px'],TOL['out']*whole): say('FAIL','missing-part',f'{bare} pixels of it are neither seen nor covered by anything')
        elif not p.area:
            by=[b for b in (e or {}).get('occluded_by') or [] if b in f.ix and b!=i]; over=hidden&np.isin(f.own,[f.ix[b] for b in by]); far=[b for b in by if b in f.G and (hidden&(f.own==f.ix[b])).any() and nearer(f.G[b],g,hidden&(f.own==f.ix[b]))==-1]
            bare_=int((F&(f.own<0)).sum())
            if bare_>max(TOL['min_px'],(1-TOL['hidden'])*inside_): say('FAIL','false-occlusion',f'it is said to be hidden, and {bare_} of the {inside_} pixels where the movement puts it show the background')
            elif over.sum()<TOL['hidden']*whole: say('FAIL','false-occlusion',f"it is said to be hidden by {', '.join(by) or 'nothing named'}, which covers {over.sum()/max(1,whole):.0%} of it")
            elif far: say('FAIL','false-occlusion',f"it is said to be hidden by {', '.join(far)}, which is behind it")
        return p
    # ---- RND-02, RND-07
    def pixels(s,f,p):
        i=p.i; col=s.P.colours(i,f.i); core=cv2.erode(p.V.astype(np.uint8),np.ones((3,3),np.uint8))>0; y,x=yx(core if core.sum()>=TOL['min_px'] else p.V); px=f.im[y,x]
        if f.plate is not None: bare=spread(px,f.plate[y,x])<=TOL['background']
        else: near=np.unique(f.im[fat(p.V,9)&(f.own<0)]//8,axis=0)[:256]*8+4; bare=off_palette(px,near)<=TOL['background'] if len(near) else np.zeros(len(px),bool)      # a stand-in: the pixels round the part
        if not col:
            for x in('RND-02','RND-07'): f.tick(x,i,False); f.say(x,'NEEDS REVIEW','no-colours',i,'the plan gives no model sheet colours for it')
            return
        own=off_palette(px,col)<=TOL['palette']; hole=(bare&~own).mean(); f.tick('RND-02',i,f.plate is not None)
        if hole>TOL['background_fail']: f.say('RND-02','FAIL','background-under-mask',i,f'{hole:.0%} of what the mask calls this part is background')
        elif hole>TOL['background_review']: f.say('RND-02','NEEDS REVIEW','background-under-mask',i,f'{hole:.0%} of what the mask calls this part looks like background')
        elif (bare&own).mean()>.5: f.say('RND-02','NEEDS REVIEW','same-as-background',i,'it is the same colour as what is behind it, so the pixels cannot show that it is there')
        elif f.plate is None: f.say('RND-02','NEEDS REVIEW','no-plate',i,'there is no empty plate of this frame; the pixels were only compared with those round the part','proxy')
        painted=~bare|own; X=px[painted]; f.tick('RND-07',i,len(X)>=TOL['min_px'])
        if len(X)<TOL['min_px']: f.say('RND-07','NEEDS REVIEW','no-paint',i,'too little of it is painted to judge its colours'); return
        share=own[painted].mean(); L=lab(X); C=lab(col); pick=np.argmin(((L[:,None]-C[None])**2).sum(-1),1); hue=light=0.
        for k in range(len(C)):
            Z=L[pick==k]
            if len(Z)>=max(TOL['min_px'],.2*len(L)): m=np.median(Z,0)-C[k]; light=max(light,abs(m[0])); hue=max(hue,float(np.hypot(*m[1:])))
        v='FAIL' if share<.5 or hue>TOL['chroma_fail'] or light>TOL['light_fail'] else 'NEEDS REVIEW' if share<.75 or hue>TOL['chroma_review'] or light>TOL['light_review'] else None
        if v:
            twin=[q for q in s.P.parts if s.P.actor[q]!=p.a and s.P.parts[q].get('name')==s.P.parts[i].get('name') and s.P.parts[q].get('colours')]; mid=np.median(X,0)[None]; other=next((s.P.actor[q] for q in twin if off_palette(mid,s.P.parts[q]['colours'])[0]<=TOL['palette']/2),None)
            f.say('RND-07',v,'identity' if other and share<.5 else 'colour',i,f'{share:.0%} of it is in its own colours; off by {hue:.0f} in hue and {light:.0f} in lightness'+(f'. These are the colours of {other}' if other and share<.75 else ''))
        y,x=y[painted],x[painted]; c=np.sqrt(p.full); f.lit[p.a].append((np.stack([(x-x.mean())/c,(y-y.mean())/c],1),L[:,0]-L[:,0].mean()))
    # ---- RND-09
    def placed(s,f,p):
        i=p.i; p.size=max(3.,math.sqrt(max(p.full,1))); p.off=None; ok=p.A is not None and p.F is not None and p.A.any() and p.F.sum()>=TOL['min_px']; f.tick('RND-09',i,bool(ok))
        if ok: p.off=centre(p.A)-centre(p.F); p.share=p.A.sum()/p.F.sum()
        else: f.say('RND-09','NEEDS REVIEW','edge',i,'too little of it is in the frame to say where it is')
        if 'p' in p.g:
            lm=f.obs[i].get('landmarks') or {}; B=s.P.parts[i]['bone']; D=[(float(np.linalg.norm(np.array(lm[j],float)-p.g['p'][k])),j) for k,j in enumerate(B) if j in lm]
            over=[(d,j) for d,j in D if not d<=landmark_limit(j,s.P.h)]
            if over: f.say('RND-09','FAIL','stale',i,f'{over[0][1]} is drawn {over[0][0]:.1f} pixels from where this movement puts it')
            elif len(D)<len(B): f.say('RND-09','NEEDS REVIEW','no-landmark',i,'a landmark at one of its ends is not given')
        if ok:
            o=float(np.linalg.norm(p.off))
            if o>max(TOL['place_min'],TOL['place']*p.size): f.say('RND-09','FAIL','stale',i,f'its drawing sits {o:.1f} pixels from where this movement puts it')
            elif o>max(TOL['place_min'],TOL['place_review']*p.size): f.say('RND-09','NEEDS REVIEW','off-place',i,f'its drawing sits {o:.1f} pixels off its bones')
    def remember(s,f,p):
        """what the next frame is compared with: the part cut out, and the part in its own frame of reference"""
        y,x=yx(p.V); p.n=f.n; p.i_=f.i; p.box=a,b,c,d=(y.min(),y.max()+1,x.min(),x.max()+1); p.pix=np.where(p.V[a:b,c:d,None],f.im[a:b,c:d],0); p.q=None
        if p.a!='set': p.q=((s.P.S[f.drawn[p.a]]['actors'].get(p.a) or {}).get('root') or {}).get('q')
        T=local(p.g) if not p.g.get('out') else None; p.patch=None
        if T is None: return
        cut=lambda m,flag:cv2.warpAffine(m,T,(CW,CH),flags=flag|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_CONSTANT)
        p.patch=cut(f.im,cv2.INTER_LINEAR).astype(np.float32); p.cell=cut(p.V.astype(np.uint8),cv2.INTER_NEAREST)>0; p.clear=cut(((f.own<0)|p.V).astype(np.uint8),cv2.INTER_NEAREST)>0
    # ---- RND-04, RND-05
    def pair(s,f,u,v):
        P=s.P; i=v.i; why=next((x['reason'] for x in P.d.get('redraws',[]) if x['actor']==v.a and i in x.get('parts',[i]) and x.get('reason') and inside(x,f.i)),None)
        turn=math.degrees(2*math.acos(min(1.,abs(float(np.dot(u.q,v.q)))))) if u.q and v.q else 0.
        soft=f'; the plan declares a new drawing here ({why})' if why else f'; the body turned {turn:.0f} degrees between the two drawings' if turn>=TOL['turn'] else ''; bad='NEEDS REVIEW' if soft else 'FAIL'
        ok=u.off is not None and v.off is not None; f.tick('RND-04',i,ok)
        if not ok: f.say('RND-04','NEEDS REVIEW','not-comparable',i,'too little of it is in the frame in one of the two to compare them')
        else:
            jump=float(np.linalg.norm(v.off-u.off)); ratio=v.share/u.share
            if jump>max(TOL['jump_min'],TOL['jump']*v.size): f.say('RND-04',bad,'jump',i,f'it moves {jump:.1f} pixels from one frame to the next that neither the movement nor the camera explains{soft}')
            elif max(ratio,1/ratio)>1+TOL['size_jump']: f.say('RND-04',bad,'size-jump',i,f'its drawn size changes {ratio:.2f} times in one frame{soft}')
        if u.patch is None or v.patch is None: f.tick('RND-05',i,False); f.say('RND-05','NEEDS REVIEW','not-comparable',i,'it is seen end on, so its outline cannot be compared'); return
        both=u.clear&v.clear; A,B=u.cell&both,v.cell&both; join,meet=(A|B).sum(),(A&B).sum(); enough=join>=CW*CH*.1; f.tick('RND-05',i,bool(enough))
        if not enough: f.say('RND-05','NEEDS REVIEW','not-comparable',i,'too little of it is in view in both frames to compare the drawings'); return
        iou=meet/join; paint=float(np.abs(u.patch-v.patch)[A&B].mean()) if meet else 255.
        if iou>=TOL['shape_review'] and P.colours(i,f.i)!=P.colours(i,u.i_): return            # new colours on the same drawing, declared: RND-07 holds it to the new ones
        if iou<TOL['shape_fail'] or paint>TOL['paint_fail']: grade=bad
        elif iou<TOL['shape_review'] or paint>TOL['paint_review']: grade='NEEDS REVIEW'
        else: return
        f.say('RND-05',grade,'swap',i,f'it is another drawing than one frame before: outlines overlap {iou:.0%}, paint differs by {paint:.0f} levels{soft}')
    # ---- RND-06
    def order(s,f):
        P=s.P
        for i,j in f.meet:
            if i not in f.ix or j not in f.ix or i not in f.whole or j not in f.whole: continue
            if P.actor[i]==P.actor[j] and set(P.parts[i].get('bone',[1]))&set(P.parts[j].get('bone',[2])): continue       # joined at a joint: they meet there at the same depth
            O=f.whole[i]&f.whole[j]&((f.own==f.ix[i])|(f.own==f.ix[j])); e=f'{i}|{j}'
            if O.sum()<TOL['order_px']: continue
            w=nearer(f.G[i],f.G[j],O); f.tick('RND-06',e,w!=0)
            if w==0: f.say('RND-06','NEEDS REVIEW','same-depth',e,'they overlap at nearly the same depth, so which is in front cannot be worked out'); continue
            near,far=(i,j) if w==1 else (j,i); back=(f.own[O]==f.ix[far]).mean(); X=f.im[O]; cn,cf=P.colours(near,f.i),P.colours(far,f.i)
            if back>.5: f.say('RND-06','FAIL','order',e,f'{far} is in front of {near} on {back:.0%} of their overlap, and {near} is nearer the camera'); continue
            if back>.25: f.say('RND-06','NEEDS REVIEW','order',e,f'{far} covers {near} on {back:.0%} of their overlap, and {near} is nearer the camera')
            if not cn or not cf: continue
            apart=min(float(np.abs(np.array(p,float)-np.array(q,float)).max()) for p in cn for q in cf)
            if apart<TOL['palette']/2: f.say('RND-06','NEEDS REVIEW','same-colours',e,'they have the same colours, so only the masks, not the pixels, say which is in front','proxy')
            elif (off_palette(X,cf)<off_palette(X,cn)).mean()>.5: f.say('RND-06','FAIL','order',e,f'the masks put {near} in front, but the picture shows {far} there')
    # ---- RND-08
    def light(s,f):
        T=(s.P.d.get('light') or {}).get('toward')
        for a,rows in f.lit.items():
            if a=='set': continue
            f.tick('RND-08',a,bool(T))
            if not T: f.say('RND-08','NEEDS REVIEW','no-light',a,'the plan declares no scene light, so the light on this body cannot be measured against anything','declared'); continue
            z=f.M[2,:3]; q=np.array([(f.M[k,:3]-(f.M[k,:3]@z)*z)@np.array(T,float) for k in(0,1)]); q/=np.linalg.norm(f.M[0,:3]-(f.M[0,:3]@z)*z)*np.linalg.norm(T)      # the light as it lies in the picture
            X=np.concatenate([p for p,_ in rows]); Y=np.concatenate([v for _,v in rows]); g=np.linalg.lstsq(X,Y,rcond=None)[0]; m=float(np.linalg.norm(g))
            if np.linalg.norm(q)<.2: f.say('RND-08','NEEDS REVIEW','flat',a,'the light comes along the camera, so no side should be brighter'); continue
            if m<TOL['light_min']: f.say('RND-08','NEEDS REVIEW','flat',a,'the body is lit flat: no side of it is brighter'); continue
            ang=math.degrees(math.acos(max(-1,min(1,float(g@q)/(m*np.linalg.norm(q))))))
            if ang>TOL['light_angle']: f.say('RND-08','FAIL' if ang>TOL['light_wrong'] else 'NEEDS REVIEW','wrong-side',a,f'its bright side is {ang:.0f} degrees off the scene light')
    # ---- RND-10
    def repeats(s,f,now,still):
        """a part shown exactly as before, for as long as it stays so, against how far the movement took it meanwhile"""
        for i,v in now.items():
            if v.a=='set' or 'p' not in v.g: continue
            u=still.get(i); f.tick('RND-10',i)
            if u is None or u.box!=v.box or np.abs(u.pix.astype(np.int16)-v.pix).mean()>TOL['same']: still[i]=v; continue
            gone=max(float(np.linalg.norm(x-y)) for x,y in zip(u.g['p'],v.g['p']))
            if gone>=TOL['moved']: f.say('RND-10','FAIL','repeat',i,f'the same picture as frame {u.n}, while the movement takes it {gone:.1f} pixels on; no hold or longer drawing is declared')
    # ---- RND-11, and effects of RND-03
    def unclaimed(s,f):
        f.tick('RND-11','film',f.plate is not None)
        if f.plate is None: f.say('RND-11','NEEDS REVIEW','no-plate','film','there is no empty plate of this frame, so something drawn and not declared cannot be told from the background')
        else:
            k,_,st,ce=cv2.connectedComponentsWithStats(((spread(f.im,f.plate)>TOL['unclaimed'])&~fat(f.own>=0)).astype(np.uint8)); b=1+int(np.argmax(st[1:,4])) if k>1 else 0
            if b and st[b,4]>=TOL['unclaimed_px']: f.say('RND-11','FAIL','unclaimed','film',f'{st[b,4]} pixels in one piece near ({ce[b][0]:.0f}, {ce[b][1]:.0f}) are drawn and belong to no part')
        for i,e in s.P.effects.items():
            if inside(e,f.i):
                f.tick('RND-03',i)
                if i not in f.vis or not f.vis[i].any(): f.say('RND-03','FAIL','missing-part',i,'the plan has this effect now and nothing of it is drawn')
    # ---- RND-14
    def confirmed(s,f):
        P=s.P; seen=(f.d.get('observed') or {}).get('source')=='observer'
        def verdict(ent,text):
            f.tick('RND-14',ent,seen)
            if not seen: f.say('RND-14','NEEDS REVIEW','renderer-only',ent,f'{text} only by the labels of the renderer: an independent observer or a reviewer has to look','proxy')
        for i in f.F:
            if any(FINGER.match(j) for j in P.parts[i].get('bone',[])) and i in f.vis: verdict(i,'this finger is confirmed')
        for c in P.m.get('contacts',[]):
            a,b=c['i']['hold']
            if not a<=f.i<=b: continue
            def side(z): return [i for i in P.parts if P.actor[i]==z.get('actor') and (P.parts[i]['name']==z.get('part') or z.get('part') in P.parts[i].get('bone',[]))]
            A,B=([i for i in side(c[k]) if i in f.whole] for k in 'ab')
            if not A or not B: f.tick('RND-14',c['id'],False); f.say('RND-14','NEEDS REVIEW','contact-unseen',c['id'],'one side of this contact is not a drawn part, so the picture does not show whether they touch','declared'); continue
            m,n=(np.logical_or.reduce([f.whole[i] for i in z]) for z in(A,B)); gap=float(cv2.distanceTransform((~n).astype(np.uint8),cv2.DIST_L2,5)[m].min()) if m.any() and n.any() else math.inf; lim=max(LANDMARK['hand'][0],LANDMARK['hand'][1]*P.h)
            if gap>lim: f.tick('RND-14',c['id']); f.say('RND-14','FAIL','contact-gap',c['id'],f'the movement has them touching ({c["mode"]}) and they are drawn {gap:.1f} pixels apart')
            else: verdict(c['id'],'this contact is confirmed')
    # ---- what the plan declares, held to its own limits
    def declared(s):
        P=s.P; d=P.d; say=lambda rule,v,fault,ent,shot,text,kind='measured':s.say(rule,v,fault,'plan',ent,shot,0,text,kind)
        for k,rule in (('holds','RND-10'),('restyles','RND-07'),('redraws','RND-05')):
            for x in d.get(k,[]):
                if not str(x.get('reason','')).strip(): say(rule,'FAIL','no-reason',x['actor'],'all',f'{k[:-1]} at samples {x["i"]} is declared with no reason')
        for a,D in d.get('drawings',{}).items():
            for q in P.shots:
                T=sorted({x for x in D if inside(q,x)}|{q['i'][0]})+[min(q['i'][1],P.last)]
                for x,y in zip(T,T[1:]):
                    left=Fraction(y-x-sum(max(0,min(y,h['i'][1])-max(x,h['i'][0])) for h in d.get('holds',[]) if h['actor']==a))/P.hz
                    if left>LONGEST_DRAWING: say('RND-10','FAIL','repeat',a,q['id'],f'one drawing from sample {x} to {y}, {float(left):.3f} s: longer than {float(LONGEST_DRAWING):.3f} s is a hold and has to be declared as one, with a reason')
        for h in d.get('holds',[]):
            J=[(P.S[i]['actors'].get(h['actor']) or {}).get('joints') or {} for i in range(h['i'][0],min(h['i'][1],P.last+1))]; far=max([math.dist(J[0][j],q[j]) for q in J for j in q if j in J[0]],default=0.)
            if far>TOL['held']: say('RND-10','NEEDS REVIEW','hold-over-movement',h['actor'],P.shot(h['i'][0])['id'],f"held over samples {h['i']} ({h.get('reason')}) while the movement goes on: up to {far*100:.0f} cm",'declared')
        for a in sorted({x for q in P.S for x in q['actors']}):
            s.tick('RND-01','plan',a,0)
            if a not in d['actors']: say('RND-01','FAIL','cast',a,'all','it is in the movement and the picture plan does not list it'); continue
            J=next(q['actors'][a]['joints'] for q in P.S if a in q['actors']); left=sorted(set(J)-{j for p in d['actors'][a]['parts'] for j in p.get('bone',[])})
            if left: say('RND-01','NEEDS REVIEW','cast',a,'all',f"no drawn part is attached to {', '.join(left[:8])}"+(f' and {len(left)-8} more' if len(left)>8 else '')+': nothing says what should be seen there','declared')
        if not d.get('fps'): say('RND-01','FAIL','frames','film','all','the plan names no delivered rate')
        extra=set(s.b.get('rates',{}))-{str(rate_of(r)) for r in d.get('fps',[])}
        if extra: say('RND-01','FAIL','frames','film','all',f'evidence for a rate the plan does not deliver: {sorted(extra)}')
        if [x for q in P.shots for x in q['i']]!=sorted(x for q in P.shots for x in q['i']) or P.shots[0]['i'][0]!=0 or P.shots[-1]['i'][1]<P.last or any(a['i'][1]!=b['i'][0] for a,b in zip(P.shots,P.shots[1:])): say('RND-01','FAIL','frames','film','all','the shots of the plan do not follow each other over the whole movement')
    # ---- RND-12
    def video(s,r,N,ref):
        s.need['RND-12',r,'film']|=set(range(N)); say=lambda v,n,t:s.say('RND-12',v,'video',r,'film','all',n,t)
        if not ref: say('NEEDS REVIEW',0,'no delivered video is named, so these frames are not tied to what is delivered'); return
        f=s.base/ref['path']; z=s.P.w*s.P.h*3
        if not f.is_file() or sha(f)!=ref.get('sha256'): say('FAIL',0,'the delivered video is missing or is not the file on record'); return
        p=subprocess.run(['ffmpeg','-v','error','-i',str(f),'-map','0:v:0','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True)
        q=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,time_base:frame=best_effort_timestamp','-of','json',str(f)],capture_output=True,text=True).stdout or '{}'); V=(q.get('streams') or [{}])[0]; got=len(p.stdout)//z
        if p.returncode or (V.get('width'),V.get('height'))!=(s.P.w,s.P.h) or got!=N: say('FAIL',0,f"the delivered video decodes to {got} frames of {V.get('width')}x{V.get('height')}; {N} of {s.P.w}x{s.P.h} were expected"); return
        base=Fraction(V['time_base']); at=[int(x.get('best_effort_timestamp',-1))*base for x in q.get('frames',[])]
        late=next((n for n,x in enumerate(at) if abs(x-at[0]-Fraction(n)/rate_of(r))>base/2),None) if len(at)==N else 0
        if late is not None: say('FAIL',late,f'the delivered video does not show this frame {float(late/rate_of(r)):.4f} s after the first: its clock is not {r} a second')
        for n in range(N):
            if (r,n) not in s.images: continue
            s.done['RND-12',r,'film'].add(n); D=block_difference(np.frombuffer(p.stdout,np.uint8,z,n*z).reshape(s.P.h,s.P.w,3),s.picture(s.images[r,n],'the picture',cv2.IMREAD_COLOR)); y,x=np.unravel_index(D.argmax(),D.shape)
            if D[y,x]>TOL['video_block']: say('FAIL',n,f'the delivered video is not this frame near ({x*8+4}, {y*8+4}): {D[y,x]:.0f} levels apart')
    # ---- the report
    def report(s):
        out=[]; hit=set(); groups=defaultdict(dict); what={r['id']:r['purpose'] for r in REGISTRY}
        for rule,rate,ent,shot,v,fault,n,text,kind in s.raw: groups[rule,rate,ent,shot,v,fault,kind].setdefault(n,text); hit.add((rule,rate,ent))
        common=dict(artifact=s.artifact,source='final picture, masks, plan, movement and camera')
        for (rule,rate,ent,shot,v,fault,kind),rows in groups.items():
            plan=rate=='plan'
            for a,b in ranges(rows): out.append(finding(rule,v,rows[a]+('' if plan else f' [{rate} a second]'),what[rule],entity=ent,units=() if plan else range(a,b+1),unit='plan' if plan else f'frames at {rate}',kind=kind,shot=shot,frames=None if plan else [a,b],at='plan' if plan else f'{rate}:{a}-{b}',rate=str(rate),fault=fault,**common))
        for (rule,rate,ent),need in s.need.items():
            if (rule,rate,ent) not in hit and need: done=s.done[rule,rate,ent]; out.append(finding(rule,'PASS',f'nothing wrong in {len(done)} of {len(need)} frames [{rate} a second]' if rate!='plan' else 'the plan covers it',what[rule],entity=ent,units=done,required=need,unit=f'frames at {rate}' if rate!='plan' else 'plan',at=f'{rate}:all',rate=str(rate),**common))
        for (rule,rate,ent,shot,why),N in s.none.items():
            for a,b in ranges(N): out.append(dict(finding(rule,'PASS','',what[rule],entity=ent,units=range(a,b+1),unit=f'frames at {rate}',kind='declared' if why=='absent' else 'measured',shot=shot,frames=[a,b],at=f'{rate}:{a}-{b}/{why}',rate=str(rate),reason=why,**common),verdict='NOT APPLICABLE',observed=NONE[why]))
        for r in what:                                              # a rule that was never applied says so
            if not any(x['rule']==r for x in out): out.append(finding(r,'NEEDS REVIEW','nothing in this film called for this rule, or it could not be applied',what[r],entity='film',unit='film',kind='declared',fault='not-applied',**common))
        return out

def check(bundle,plan,motion,camera,base,*,hashes=None,layers=None,artifact=None):
    """The four files as read; base: the folder the bundle's paths start from. hashes: sha256 of the plan, motion and camera files really given.
    layers: the sha256 of every layer on record that this picture may be made from. artifact: (id, sha256) of the file judged."""
    artifact=artifact or ('rendered',digest(bundle)); bad=lambda t:finding('RND-01','FAIL',t,'readable evidence, plan, movement and camera',entity='film',unit='film',artifact=artifact,fault='input')
    for k,x,want in (('evidence',bundle,'rendered-2'),('plan',plan,'picture-plan-2'),('movement',motion,'motion-3'),('camera',camera,'camera-1')):
        if not isinstance(x,dict) or x.get('format')!=want: return [bad(f'the {k} is not in the format {want}')]
    if not motion.get('samples') or not plan.get('actors') or not plan.get('shots'): return [bad('the plan or the movement is empty')]
    F=[]; h=hashes or {}
    for k in('motion','camera'):
        want=(plan.get(k) or {}).get('sha256')
        if not want or not h.get(k): F.append(finding('RND-13','NEEDS REVIEW',f'the picture plan is not tied to a {k} file by its hash',entity='film',unit='plan',kind='declared',artifact=artifact,at=f'plan:{k}',fault='unbound'))
        elif want!=h[k]: F.append(finding('RND-13','FAIL',f'the picture plan was made for another {k} file',entity='film',unit='plan',artifact=artifact,at=f'plan:{k}',fault='plan-binding'))
    bound=dict(motion=h.get('motion'),camera=h.get('camera'),plan=h.get('plan'),skeleton={a:x['sha256'] for a,x in motion.get('skeletons',{}).items()})
    try:
        J=Judge(bundle,plan,motion,camera,base,bound,layers,artifact); J.declared()
        for r in plan.get('fps',[]): J.rate(str(rate_of(r)))
        return stamp_all(F+J.report(),artifact)
    except (Bad,KeyError,TypeError,IndexError,AttributeError,OSError) as x: return F+[bad(f'the check could not be carried out: {type(x).__name__}: {x}')]

# ================================================================ the runner's side
def parent(c,fmt):
    """the one input on record, of the file being judged, that is written in this format: (path, contents). Its bytes must be the ones on record."""
    got=[]
    for p in c.m.d['artifacts'][c.id]['parents'] if c.m is not None else []:
        f=c.m.file(p['id'])
        if f.suffix!='.json' or not f.is_file(): continue
        if sha(f)!=c.m.d['artifacts'][p['id']]['sha256']: raise Bad(f"input {p['id']} is not the file on record")
        try: d=json.loads(f.read_text())
        except ValueError: continue
        if isinstance(d,dict) and d.get('format')==fmt: got.append((f,d))
    if len(got)!=1: raise Bad(f'{len(got)} inputs on record are in the format {fmt}; exactly one is needed')
    return got[0]
def gate(c):
    """for studio/gateset.py: judge the rendered-2 file c.file against the plan, movement, camera and layers ON RECORD as its inputs"""
    me=on_record(c.m,c.id,c.file)
    try: P,M,C=(parent(c,x) for x in('picture-plan-2','motion-3','camera-1'))
    except Bad as x: return [finding('RND-13','FAIL',str(x),'plan, movement and camera are inputs on record',entity='film',unit='film',artifact=me,fault='input')]
    A=c.m.d['artifacts']; layers={A[i]['sha256'] for i in c.m._upstream(c.id) if i in A}
    return fold(check(json.loads(Path(c.file).read_text()),P[1],M[1],C[1],Path(c.file).resolve().parent,hashes=dict(plan=sha(P[0]),motion=sha(M[0]),camera=sha(C[0])),layers=layers,artifact=me))
def fold(F):
    """studio/manifest.py knows no verdict NOT APPLICABLE yet: until it does, those records travel on the RND-03 line of the same part (the first line if it has none), in full"""
    keep=[f for f in F if f['verdict']!='NOT APPLICABLE']
    for x in F:
        if x['verdict']=='NOT APPLICABLE': to=next((f for f in keep if f['rule']=='RND-03' and f['entity']==x['entity'] and f.get('rate')==x['rate']),keep[0]); to.setdefault('not_applicable',[]).append({k:x[k] for k in('rule','entity','units','unit','shot','reason','key')})
    return keep

def _r(id,purpose,tol,unit,controls,faults,causes): return dict(id=id,family='picture',purpose=purpose,applies_to=APPLIES.get(id,['body-part','frame']),inputs=['rendered-2','picture-plan-2','motion-3','camera-1'],unit=unit,tolerance={k:TOL[k] for k in tol} or 'exact',tolerance_source='engineering choice, needs review',department='compositing',severity='block',controls=['f4:'+x for x in controls],faults=['f4:'+x for x in faults],causes=causes,checker='gates/rendered.py')
def _c(cause,department='compositing'): return dict(cause=cause,department=department)
APPLIES={'RND-01':['frame','character'],'RND-03':['body-part','finger','effect'],'RND-07':['costume','body-part'],'RND-08':['light','character'],'RND-10':['exposure','frame'],'RND-11':['frame'],'RND-12':['export'],'RND-13':['layer','frame'],'RND-14':['finger','contact']}
_ok=['PIC-OK','PIC-OK-FAST']
REGISTRY=[
 _r('RND-01','every frame of every delivered rate is there, unchanged and on a native sample, for everybody in the movement',[],'frames',_ok,['PIC-LOST-FRAME','PIC-NO-CAST','PIC-OFF-SAMPLE'],{'frame':_c('a frame was not written, or was changed after it was written'),'cast':_c('the picture plan leaves somebody out','planning'),'clock':_c('the rate does not divide the rate of the movement','planning')}),
 _r('RND-02','the pixels under a visible mask are that part',['background','background_fail','background_review','palette'],'part-frames',_ok,['PIC-BOOT-BG'],{'background-under-mask':_c('the part was masked but its drawing was not composited')}),
 _r('RND-03','every expected part is seen, truly hidden, or out of frame',['min_px','present_fail','present_review','hidden','hidden_claim','seen_claim','out','stray'],'part-frames',_ok+['PIC-OK-HIDDEN'],['PIC-FINGER','PIC-FINGER-BOTH','PIC-ACTOR-1RATE','PIC-FALSE-HIDE','PIC-EXTRA','PIC-ABSENT-DRAWN','PIC-STATE'],{'missing-part':_c('the layer of this part was not composited on these frames'),'false-occlusion':_c('the part was dropped and reported as hidden'),'extra-part':_c('a part outside the plan was composited')}),
 _r('RND-04','no part jumps beyond what movement and camera explain',['jump','jump_min','size_jump','turn'],'part-frames',_ok+['PIC-OK-CUT'],['PIC-JUMP'],{}),
 _r('RND-05','no part turns into another drawing inside a shot',['shape_fail','shape_review','paint_fail','paint_review','turn'],'part-frames',_ok+['PIC-OK-CUT'],['PIC-SWAP'],{'swap':_c('two unrelated drawings follow each other with no drawing between them','drawing')}),
 _r('RND-06','the nearer part is in front',['order_px','depth'],'pair-frames',_ok,['PIC-ORDER','PIC-ORDER-PIXELS'],{'order':_c('the layer order does not follow depth')}),
 _r('RND-07','a part keeps the colours of its model sheet or of a declared restyle',['palette','chroma_fail','chroma_review','light_fail','light_review'],'part-frames',_ok+['PIC-OK-RESTYLE'],['PIC-IDENTITY','PIC-DRIFT'],{'identity':_c('the art of another character was used','drawing')}),
 _r('RND-08','bodies are lit from the side the scene light is on',['light_angle','light_wrong','light_min'],'actor-frames',_ok,['PIC-LIGHT'],{'wrong-side':_c('the shading was painted for another light direction','drawing')}),
 _r('RND-09','a part is where this movement puts it',['place','place_review','place_min'],'part-frames',_ok,['PIC-STALE','PIC-STALE-RELABELLED','PIC-INVENTED'],{'stale':_c('the frame was rendered from another version of the movement')}),
 _r('RND-10','a repeated picture is one the plan declares',['same','moved','held'],'part-frames',_ok+['PIC-OK-HOLD','PIC-OK-TWOS'],['PIC-REPEAT','PIC-LONG-DRAWING'],{'repeat':_c('an earlier frame was written again in place of this one')}),
 _r('RND-11','nothing is drawn that no mask accounts for',['unclaimed','unclaimed_px'],'frames',_ok,['PIC-UNCLAIMED'],{}),
 _r('RND-12','the delivered video shows these frames',['video_block'],'frames',_ok,['PIC-VIDEO','PIC-CLOCK'],{'video':_c('the video was encoded from other frames','assembly')}),
 _r('RND-13','every record is bound to this movement, skeleton, camera, plan and layers, and observed is apart from expected',[],'frames',_ok,['PIC-BOUND','PIC-LAYER','PIC-ONE-SOURCE'],{'binding':_c('the frame was made from other versions than the ones on record'),'same-source':_c('the renderer wrote what was expected of it'),'plan-binding':_c('the picture plan was made for other inputs','planning')}),
 _r('RND-14','fingers and contacts are confirmed by somebody other than the renderer',[],'part-frames and contact-frames',['PIC-OK-OBSERVED'],['PIC-RENDERER-ONLY','PIC-CONTACT-GAP'],{'contact-gap':_c('the drawings do not touch where the movement does','drawing')}),
]
for _i,_f in {'RND-03':['extra-part','extra-claim'],'RND-06':['claimed-twice']}.items(): next(r for r in REGISTRY if r['id']==_i)['vanish']=_f      # cured by being gone (studio/repair.py)
