"""RENDERED PICTURE GATE. Judges the final composite, frame by frame, at every delivered rate, part by part.

What is compared with what (nothing is compared with itself):
  PLAN + MOVEMENT + CAMERA say where every part must be   <->   MASKS say which pixels are that part   <->   PIXELS of the final picture
The gate works out itself what must be seen. The `expected` block of a record is only a claim, held to that; `observed` never supplies it.

INPUTS (FOUNDATION.md, contract revisions 2.1 and 2.2)
  rendered-2      {format, rates:{"24" or "24000/1001":{frames:[parts-2 ...], video:{path,sha256}}}}      paths are relative to the file
                  plate (2.2): {path, sha256, made_from:{motion,camera,scene,light,effects,settings: {id,version,fingerprint,sha256}, shot,frame,i, layers:[...]}, removed:[layer ids]}: the same
                  frame with nobody in it. It counts only when it is made from the very versions this frame is bound to and leaves out exactly the layers with somebody on them.
                  A wrong parent FAILS; a missing one makes the plate count for nothing (NEEDS REVIEW). It comes from the renderer, so by itself it never passes RND-11.
                  bound_to names scene, light, effects and settings too
  picture-plan-2  what must be seen, from the plan, never from the renderer. Every moment is a native sample index; ranges [a,b] stop before b.
                  {format, motion:{sha256}, camera:{sha256}, fps:[24,[48,1]], size:[w,h], shots:[{id,i:[a,b]}],
                   actors:{actor:{parts:[{id,name,side,layer,bone:[joint,joint],width,colours:[[b,g,r]]}]}},       width in metres, colours from the approved model sheet
                   set:[{id,layer,points:[[x,y,z]..],colours}],   effects:[{id,i}],      set pieces that may hide somebody; dust, shadows and the like
                   layer: id on record of the layer the part is drawn on; without it nothing ties the part to a layer (NEEDS REVIEW)
                   start:{seconds,reason}: where the film begins in the delivered video, when that is not at 0
                   drawings:{actor:[i..]},                  when each new drawing goes on screen; none listed = a new drawing on every frame
                   holds:[{actor,i,reason}], restyles:[{actor,parts?,i,colours,reason}], redraws:[{actor,parts?,i,reason}], light:{toward:[x,y,z]}}
  camera-1        {format, samples:{shot:[{i, matrix}]}}     the 3 x 4 matrix of parts-2 for every exported sample: (x, y, depth in metres) times depth. Right-handed.
  motion-3        the movement

RULES
  RND-01 every output frame of every rate is there, unchanged, the right size, on a native sample, and the plan covers everybody in the movement
  RND-02 the pixels under a visible mask are that part, not the background; a pixel that could be either proves nothing
  RND-03 every expected part is accounted for: seen, or behind something nearer that really covers the place where the projection puts it, or outside the frame by the camera
  RND-04 no part jumps in place or size between two frames beyond what movement and camera explain
  RND-05 no part turns into another drawing inside a shot
  RND-06 the nearer part is in front
  RND-07 a part keeps the colours of its model sheet, or of a restyle the plan declares
  RND-08 bodies are lit from the side the scene light is on
  RND-09 a part is where THIS movement puts it (a frame left from an older movement is not)
  RND-10 a repeated picture is one the plan declares
  RND-11 nothing is drawn that no mask accounts for
  RND-12 the delivered video shows these frames, each at its own time counted from the start of the film
  RND-13 every record is bound to this movement, skeleton, camera, plan and to layer versions on record, and says who observed and who expected
  RND-14 fingers and contacts are confirmed by an observer studio/observer.py trusts (nobody is enrolled), or by a person; one that is hidden goes to a person
  RND-15 parts that are joined are joined in the picture itself: ink runs from one to the other at wrist, ankle and the rest
A part of which nothing is seen gets NOT APPLICABLE lines, with a typed reason, for the rules that would have to see it; RND-03 judges whether it is really hidden, from
its projection and the masks of the nearer parts over it. PARTIAL means partly behind something nearer, or cut by the edge of the frame.
Where numbers cannot decide, the line is NEEDS REVIEW and names frame and part; a person settles it with a signed review of those very pictures (studio/observer.py
attest) or a signed decision on that exact file and version of this check (studio/manifest.py resolve). Neither touches a FAIL. All limits are in TOL and LANDMARK: engineering choices; none has been tuned on real footage."""
import sys,os,re,json,math,hashlib,subprocess
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import numpy as np, cv2
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
for _d in('finish','studio'):
    if str(ROOT/_d) not in sys.path: sys.path.insert(0,str(ROOT/_d))
from exposure import CADENCE
import observer as OB
if Path(OB.__file__).resolve()!=ROOT/'studio'/'observer.py': raise ImportError('another module called observer was loaded first (qa/observer.py has the same name): trust in observers cannot be judged')

VERSION=RULES='rnd-2.9'
TOL=dict(
 min_px=12,                   # pixels: a part (or what is left of it) smaller than this cannot be judged
 background=8,                # levels: a pixel this near the empty plate shows the background
 background_fail=.10,         # share of a part that shows the background, from which it FAILS. There is no share below which it is fine: any such pixel is for a person
 palette=40,                  # levels a channel: a pixel this near a model sheet colour is that colour (leaves room for shading)
 present_fail=.50, present_review=.70,              # drawn area as a share of the area the movement says is in the frame
 hidden=.90,                  # share of the place of a hidden part that its named, nearer occluders must cover
 hidden_place=.60, hidden_place_review=.75,         # overlap of the outline given for a hidden part with the place the projection gives it
 joined=.9,                   # two bones of one body whose distance is under this share of their half widths together are joined, and drawn so
 hidden_claim=.70, seen_claim=.98,                  # covered share, worked out from bones, from which "occluded" may be claimed, and above which "partial" may not
 visible_claim=.25,           # share covered or outside the frame above which it is "partial", not "visible"
 out=.10,                     # hidden-mask unclaimed pixel allowance only; never establishes out-of-frame visibility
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
PLATE_FROM=('motion','camera','scene','light','effects','settings')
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
        evidence=dict(kind=kind,artifact=artifact[0],sha256=artifact[1],version=artifact[2] if len(artifact)>2 else '',fingerprint=artifact[3] if len(artifact)>3 else '',checker=checker[0],checker_version=checker[1],checker_sha256=OB.code_of(ROOT/checker[0]),source=source),**more)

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
whole=lambda x:type(x) is int                                    # True is not frame 1
def space(raw):
    """size and colour space of a PNG file, from its own header: (header, colour chunks). None for another format."""
    if raw[:8]!=b'\x89PNG\r\n\x1a\n': return None
    out=[]; k=8
    while k+8<=len(raw):
        n=int.from_bytes(raw[k:k+4],'big'); c=raw[k+4:k+8]
        if c in(b'IHDR',b'sRGB',b'gAMA',b'cHRM',b'iCCP',b'cICP'): out.append((c,raw[k+8:k+8+n]))
        if c==b'IDAT': break
        k+=12+n
    return tuple(out)
def apart(p,q,a,b):
    """distance in metres between two bones, p to q and a to b"""
    p,q,a,b=(np.array(v,float) for v in(p,q,a,b)); near=lambda x,u,v:float(np.linalg.norm(x-u-np.clip((x-u)@(v-u)/max((v-u)@(v-u),1e-12),0,1)*(v-u)))
    return min(near(p,a,b),near(q,a,b),near(a,p,q),near(b,p,q))
def inside(r,i): return r['i'][0]<=i<r['i'][1]

def proven_camera_outside(M,a,b,width,W,H):
    """Conservative continuous projected capsule bound, not a rounded share.
    Bound every point in the finite segment swept by its metric radius via
    independent numerator/depth intervals. If even this superset intersects
    the canvas/near plane, a transparent cel cannot be inferred.
    """
    M=np.asarray(M,float);A=np.asarray(a,float);B=np.asarray(b,float);r=float(width)/2
    if M.shape!=(3,4) or A.shape!=(3,) or B.shape!=(3,) or not np.isfinite(M).all() or not np.isfinite([*A,*B,r]).all() or r<=0:return None
    q=np.stack([M@np.r_[A,1.],M@np.r_[B,1.]]);delta=r*np.linalg.norm(M[:,:3],axis=1)
    lo=q.min(0)-delta;hi=q.max(0)+delta
    if hi[2]<.05:return dict(method='finite-capsule-behind-near-plane-1',depth_m=[float(lo[2]),float(hi[2])],near_m=.05)
    if lo[2]<=.05:return None
    box=[]
    for n in (0,1):
        v=[float(x/z) for x in (lo[n],hi[n]) for z in (lo[2],hi[2])];box.append([min(v),max(v)])
    if box[0][1]<0 or box[0][0]>W or box[1][1]<0 or box[1][0]>H:
        return dict(method='finite-capsule-projection-bound-1',depth_m=[float(lo[2]),float(hi[2])],bounds_px=box,canvas=[W,H])
    return None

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
        if not all(whole(q['i']) for q in s.S) or [q['i'] for q in s.S]!=list(range(len(s.S))) or motion.get('samples_n')!=len(s.S): raise Bad('the samples of the movement are not numbered 0 to samples_n - 1 without a gap')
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
            Q=[see(p) for p in P['points']]; behind=[q[0] is None for q in Q];depth=[q[1] for q in Q]
            if any(behind): return dict(out=True,out_geometry={'method':'finite-polygon-behind-near-plane','depth_m':[min(depth),max(depth)]}) if max(depth)<.05 else dict(unknown='a set piece passes through the camera near plane')
            poly=np.array([q[0] for q in Q]);lo=poly.min(0);hi=poly.max(0)
            if hi[0]<0 or lo[0]>s.w or hi[1]<0 or lo[1]>s.h:return dict(out=True,out_geometry={'method':'finite-polygon-projection-bound','bounds_px':[lo.tolist(),hi.tolist()]})
            return dict(poly=poly,z=(min(depth),max(depth)))
        lost=[j for j in P['bone'] if J is None or j not in J]
        if lost: return dict(unknown='the movement has no position for '+', '.join(lost))
        ends=[J[j] for j in P['bone']]
        outside=proven_camera_outside(M,*ends,P['width'],s.w,s.h)
        if outside is not None:return dict(out=True,out_geometry=outside)
        (a,za),(b,zb)=(see(j) for j in ends)
        if a is None or b is None or min(za,zb)-P['width']*np.linalg.norm(M[2,:3])/2<=.05:
            return dict(unknown='finite body-part volume intersects the camera near plane; projection and visibility unresolved')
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
    def __init__(s,bundle,plan,motion,camera,base,bound,layers,artifact,native_layers=None,native_assets=None,optical=False):
        s.b=bundle; s.P=Plan(plan,motion,camera); s.base=Path(base); s.bound=bound; s.layers=layers; s.artifact=artifact; s.native_layers=native_layers; s.native_assets=native_assets; s.optical=optical; s.raw=[]; s.done=defaultdict(set); s.need=defaultdict(set); s.cache={}; s.images={}; s.paint={}; s.none=defaultdict(list)
    # ---- keeping score
    def tick(s,rule,rate,ent,n,judged=True):
        s.need[rule,rate,ent].add(n)
        if judged: s.done[rule,rate,ent].add(n)
    def say(s,rule,verdict,fault,rate,entity,shot,n,text,kind='measured'): s.raw.append((rule,rate,entity,shot,verdict,fault,n,text,kind))
    def path(s,ref,what):
        if s.native_layers is None:return s.base/ref['path'] # legacy
        f=(s.native_assets or {}).get('paths',{}).get((ref.get('path'),ref.get('sha256')))
        if f is None:raise Bad(f'{what} is not an exact independently scoped registered native asset')
        return f
    def colours(s,f,i):
        """Production actor palettes are current C3 source-workorder and
        authored lighting scoped, not the unvalidated picture-plan palette.
        Legacy diagnostic plan palette behavior stays separate.
        """
        if s.native_layers is not None and s.P.actor.get(i)!='set':
            scope=s.native_layers.get((f.r,f.n),{})
            if 'actor_palette' in scope:
                a=scope['actor_palette'].get(i);return a.get('colours') if a and not a.get('unknown') else None
        return s.P.colours(i,f.i)
    def picture(s,ref,what,flag):
        f=s.path(ref,what)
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
        P=s.P; E=s.b['rates'].get(str(r)) or {}; per=P.hz/rate_of(r); by=defaultdict(list); prev={}; still={}; topology={}; pshot=None
        if per.denominator!=1: s.say('RND-01','FAIL','clock','plan',f'{r} a second','all',0,f'frames at {r} a second do not fall on samples at {P.hz} a second: this rate cannot be exported from this movement'); return
        N=int(Fraction(P.last)/per)
        for d in E.get('frames') or []: by[d.get('frame') if whole(d.get('frame')) else repr(d.get('frame'))].append(d)
        odd=[n for n in by if not whole(n) or not 0<=n<N]
        if odd: s.say('RND-01','FAIL','frames',r,'film','all',0,f'evidence for frames the plan does not have: {odd[:5]}')
        for n in range(N):
            i=n*int(per); q=P.shot(i); D=by.get(n,[]); im=None
            try:
                if len(D)!=1: raise Bad('no evidence for this frame' if not D else 'this frame is listed more than once')
                want='optical-parts-1' if s.optical else 'parts-2'
                if D[0].get('format')!=want: raise Bad('the evidence is not in the format '+want)
                if not whole(D[0].get('i')) or D[0]['i']!=i: raise Bad(f"it says it shows sample {D[0].get('i')}; frame {n} at {r} a second is sample {i}")
                if any(type(x) is bool for x in np.ravel(np.array(D[0].get('fps'),object))) or rate_of(D[0].get('fps') or 0)!=rate_of(r) or D[0].get('shot')!=q['id']: raise Bad(f"it says it is of shot {D[0].get('shot')} at {D[0].get('fps')} a second; it is of shot {q['id']} at {r}")
                z=D[0]['image']; im=s.picture(z,'the picture',cv2.IMREAD_COLOR); s.images[r,n]=z
                if (z.get('width'),z.get('height'))!=(P.w,P.h): raise Bad(f"the picture is listed as {z.get('width')}x{z.get('height')}, not {P.w}x{P.h}")
            except (Bad,KeyError,TypeError) as x: s.say('RND-01','FAIL','frame',r,'film',q['id'],n,str(x))
            s.tick('RND-01',r,'film',n,im is not None)
            cut=prev if q['id']!=pshot else {}
            if q['id']!=pshot: prev,still,topology,pshot={},{},{},q['id']
            if im is not None:
                f=Frame(r=r,n=n,i=i,q=q,shot=q['id'],d=D[0],im=im)
                prev=s.frame(f,prev,still,topology)
                if cut:s.cut_continuity(f,cut,prev)
            else:prev={}
            if im is None:topology.clear()
        s.video(r,N,E.get('video'))
    def frame(s,f,prev,still,topology=None):
        """judge one frame. Returns what the next one is compared with."""
        P=s.P; f.say=lambda rule,v,fault,ent,text,kind='measured':s.say(rule,v,fault,f.r,ent,f.shot,f.n,text,kind); f.tick=lambda rule,ent,judged=True:s.tick(rule,f.r,ent,f.n,judged); f.M=P.camera(f.q,f.i)
        f.ordinary=(s.native_assets or {}).get('nonactors',{}).get((f.r,f.n),{}) if s.native_layers is not None and not s.optical else {}
        o=f.d.get('observed') or {}; f.seen,f.why=OB.trusted(o,f.d['image']['sha256'],dict(fps=[rate_of(f.r).numerator,rate_of(f.r).denominator],frame=f.n,i=f.i,shot=f.shot),f.d.get('bound_to'),s.owed(f))
        s.bindings(f); s.masks(f); s.expect(f); now={}; f.lit=defaultdict(list)
        for i,g in f.G.items():
            if i in f.ordinary:continue # exact independently measured nonactor path below
            p=s.present(f,i,g)
            if p is None: s.skip(f,i,'unknown'); continue
            if p.gone: s.skip(f,i,'out'); continue # explicit zero-claim check already ran; no projected geometry downstream
            if not p.area and (f.obs.get(i) or {}).get('landmarks') and not g.get('out'): f.tick('RND-09',i); f.say('RND-09','FAIL','invented-landmark',i,'landmarks are given for a part of which nothing is seen: they cannot have been observed')
            if p.area<TOL['min_px']: s.skip(f,i,'out' if p.gone else 'sliver' if p.area else 'hidden' if f.behind.get(i,0)>=TOL['hidden_claim'] else 'not-drawn'); continue
            s.pixels(f,p); s.placed(f,p); s.remember(f,p); now[i]=p
            if i in prev: s.pair(f,prev[i],p)
        s.ordinary_nonactors(f); s.order(f); s.joined(f,now); s.light(f); s.repeats(f,now,still); s.unclaimed(f); s.confirmed(f)
        if s.native_layers is not None:
            from gates import body_topology as BT
            try:BT.frame(s,f,topology if topology is not None else {})
            except (ValueError,KeyError,TypeError,IndexError) as e:
                f.tick(BT.RULE,'film',False);f.say(BT.RULE,'FAIL','topology-binding','film',str(e))
                if topology is not None:topology.clear()
        return now
    def owed(s,f):
        """the parts that are due in this frame by plan and movement, whatever the record lists"""
        parts=[i for i in s.P.parts if s.P.actor[i]=='set' or not s.P.absent(s.P.actor[i],f.i)]
        if s.native_layers is not None and not s.optical:
            return list(dict.fromkeys([*parts,*s.native_layers[(f.r,f.n)].get('nonactors',{})]))
        return parts+([i for i,x in s.P.effects.items() if inside(x,f.i)] if s.optical else [])
    def skip(s,f,i,why):
        """the rules that need to see a part have nothing to look at: said, with a typed reason (absent, out, hidden, sliver, not-drawn, unknown), never left out"""
        for rule in ('RND-02','RND-04','RND-05','RND-07','RND-09','RND-10') if why!='absent' else ('RND-02','RND-03','RND-04','RND-05','RND-07','RND-09','RND-10'): s.none[rule,f.r,i,f.shot,why].append(f.n)
    # ---- RND-13
    def layer_id(s,f,logical):
        if s.native_layers is None:return logical
        scope=s.native_layers.get((f.r,f.n)) or {}
        return ((scope.get('nonactors') or {}).get(logical) or (scope.get('logical') or {}).get(logical) or {}).get('raster',{}).get('id')
    def bindings(s,f):
        d=f.d; B=d.get('bound_to') or {}; e,o=d.get('expected') or {},d.get('observed') or {}; bad=[]; f.tick('RND-13','film')
        for k,want in s.bound.items():
            have=B.get(k)
            if k=='skeleton' and isinstance(have,str) and len(set(want.values()))==1: have={a:have for a in want}
            if want is not None and have!=want: bad.append(f'it is bound to another {k}')
        L=B.get('layers') or []; ask=[]
        if not L: bad.append('it names no layer it was made from')
        if s.layers is None: ask.append('no list of layers on record was given to hold its layers against')
        else:
            for l in L: x,y=s.on_file(l); bad+=x; ask+=y
        if s.native_layers is not None:
            native=s.native_layers.get((f.r,f.n))
            if native is None:ask.append('no exact independently reconstructed native raster roster')
            else:
                from render.native_layer_provenance import binding
                try:binding(native,d)
                except (ValueError,TypeError,KeyError) as x:bad.append(str(x))
        ids=[l.get('id') for l in L]; bad+=[f'the layer {i} is listed twice' for i in {i for i in ids if ids.count(i)>1}]
        for p in o.get('parts',[]):                                 # which layer a part is drawn on is said by the plan, never by the observation
            i=p.get('id'); want=s.layer_id(f,(s.P.parts.get(i) or {}).get('layer',i if s.native_layers is not None else None)); have=p.get('layer')
            if i not in s.P.parts or not(p.get('visible') or p.get('amodal')): continue
            if want is None: ask.append('the plan does not say which layer its parts are drawn on')
            elif want not in ids: bad.append(f'{i} is drawn on the layer {want}, which is not among its layers')
            if have is not None and want is not None and have!=want: bad.append(f'{i} is said to come from the layer {have}; the plan draws it on {want}')
        for c in e.get('parts',[]):                                 # who, which side and which part: the plan's answer, held against the record's
            i=c.get('id'); q=s.P.parts.get(i)
            if q is None: continue
            for k,want in (('actor',s.P.actor[i]),('side',q.get('side','C')),('name',q.get('name',i))):
                if c.get(k) is None: ask.append(f'its expected list does not give the {k} of every part')
                elif c[k]!=want: bad.append(f'{i} is listed with {k} {c[k]!r}; in the plan it is {want!r}')
        if ask: f.say('RND-13','NEEDS REVIEW','unbound','film','; '.join(dict.fromkeys(ask)),'declared')
        if bad: f.say('RND-13','FAIL','binding','film','; '.join(bad[:5]))
        if e.get('source')!='plan+projection': f.say('RND-13','FAIL','same-source','film',f"what is expected comes from {e.get('source')!r}; it must come from plan and projection, never from what was observed")
        w=o.get('observer') or {}
        if o.get('source') not in('renderer','observer') or not w.get('name') or not w.get('version'): f.say('RND-13','FAIL','observer','film','it does not say who observed: renderer or observer, with a name and version')
        z=(d.get('projection') or {}).get('matrix')
        if z is None or np.shape(z)!=(3,4) or np.abs(np.array(z,float)-f.M).max()>1e-3*max(1,np.abs(f.M).max()): f.say('RND-13','FAIL','projection','film','its projection is not the one of the camera on record')
    def on_file(s,l):
        """a reference {id, version, fingerprint, sha256} held against the record: (what is wrong, what is missing)"""
        i=l.get('id'); h=l.get('sha256')
        if not isinstance(s.layers,dict): return ([] if h in s.layers else [f"its layer {i} version {l.get('version')} is not on record"]),['only hashes of the layers on record were given, so ids and versions cannot be held against it']
        q=s.layers.get(i)
        if q is None: return [f'{i} is not on record as something this picture is made from'],[]
        wrong=[k for k in('version','fingerprint','sha256') if l.get(k) is not None and (l[k]!=q[k] or type(l[k]) is bool)]; none=[k for k in('version','fingerprint','sha256') if l.get(k) is None]
        return ([f"{i} is on record with another {' and '.join(wrong)}"] if wrong else []),([f"{i} is named without its {' and '.join(none)}"] if none else [])
    # ---- the empty plate (contract 2.2)
    def empty(s,f):
        """f.plate, the picture with nobody in it, when it is really that of this frame; f.no_plate: why not"""
        f.plate=None; z=f.d.get('plate'); f.no_plate='there is no empty plate of this frame'
        if not z: return
        bad=[]; ask=[]; m=z.get('made_from'); B=f.d.get('bound_to') or {}
        try: im=s.picture(z,'the empty plate',cv2.IMREAD_COLOR)
        except (Bad,KeyError,TypeError) as x: f.say('RND-11','FAIL','plate','film',str(x)); f.no_plate='the empty plate cannot be used'; return
        a,b=(space(steady(s.path(r,'native plate/picture'))) for r in(z,f.d['image']))
        if a is None or b is None: ask.append('its colour space cannot be read')
        elif a!=b: bad.append('it has another size, depth or colour space than the picture')
        if s.native_layers is not None:
            # Native typed plate provenance is independently replayed by
            # NA.live against exact candidate, ledger, approved source
            # background/catalog and camera/tick. Do not invent legacy
            # scene/light/effects/settings records absent from native request.
            native=(s.native_assets or {}).get('plates',{}).get((f.r,f.n))
            if native is None:ask.append('current independent typed native empty-plate replay missing')
            elif type(native) not in (tuple,list) or len(native)!=2 or native[1]!=z:bad.append('native empty plate differs from independently registered source descriptor')
            if bad:f.say('RND-11','FAIL','plate','film','; '.join(bad));f.no_plate='native empty plate source differs';return
            if ask:f.say('RND-11','NEEDS REVIEW','plate-unproven','film','; '.join(ask),'declared');f.no_plate='native independent empty plate unknown';return
            # The same palette false-match check below remains necessary;
            # exact signed source does not prove no actor-colored paint.
            f.plate=im; s.check_plate_paint(f,z,im);return
        if not isinstance(m,dict): ask.append('it does not say what it was made from'); m={}
        else:
            for k,want in (('shot',f.shot),('frame',f.n),('i',f.i)):
                if m.get(k) is None: ask.append(f'it does not say its {k}')
                elif m[k]!=want or type(m[k]) is not type(want): bad.append(f'it is the plate of {k} {m[k]}; this is {want}')
            for k in PLATE_FROM:
                r=m.get(k); mine=s.bound.get(k) or B.get(k)
                if not isinstance(r,dict): ask.append(f'it does not name its {k}'); continue
                if mine is None: ask.append(f'the frame does not say which {k} it was made with')
                elif r.get('sha256')!=mine: bad.append(f'it was made with another {k} than the frame')
                if s.layers is None: ask.append('no record was given to hold it against')
                else: x,y=s.on_file(r); bad+=x; ask+=y
        P=s.P; drawn={s.layer_id(f,q.get('layer',i if s.native_layers is not None else None)) for i,q in P.parts.items() if P.actor[i]!='set'}; rest={s.layer_id(f,q.get('layer',i if s.native_layers is not None else None)) for i,q in P.parts.items() if P.actor[i]=='set'}; L={l.get('id'):l for l in B.get('layers') or []}
        if s.native_layers is not None:
            scope=s.native_layers.get((f.r,f.n))
            if scope is None:ask.append('empty plate has no independent native layer roster')
            else:
                drawn|={x['raster']['id'] for x in scope['logical'].values() if x['kind']=='shadow' and x.get('actor')}
        if None in drawn|rest: ask.append('the plan does not say which layer every part is drawn on')
        if drawn&rest-{None}: bad.append('somebody and the background are on one layer, so it cannot be left out')
        out,kept=z.get('removed'),m.get('layers')
        if not isinstance(out,list): ask.append('it does not say which layers were left out')
        elif None not in drawn and (set(out)!=drawn or len(out)!=len(set(out))): bad.append(f'it leaves out {sorted(map(str,out))}; the layers with somebody on them are {sorted(drawn)}')
        if not isinstance(kept,list): ask.append('it does not name its background layers')
        else:
            if None not in drawn and {l.get('id') for l in kept}!=set(L)-drawn: bad.append('its background layers are not those of the frame')
            for l in kept:
                x,y=s.on_file(l) if s.layers is not None else ([],[]); bad+=x; ask+=y; q=L.get(l.get('id'))
                if q and any(l.get(k)!=q.get(k) for k in('version','fingerprint','sha256') if q.get(k) is not None): bad.append(f"its layer {l.get('id')} is another version than the frame's")
        if bad: f.say('RND-11','FAIL','plate','film','the empty plate is not the one of this frame: '+'; '.join(dict.fromkeys(bad))); f.no_plate='the empty plate is not the one of this frame'; return
        if ask: f.say('RND-11','NEEDS REVIEW','plate-unproven','film','the empty plate counts for nothing: '+'; '.join(dict.fromkeys(ask)),'declared'); f.no_plate='the empty plate is not shown to be the one of this frame'; return
        f.plate=im; s.check_plate_paint(f,z,im)
    def check_plate_paint(s,f,z,im):
        P=s.P
        h=z['sha256']
        if h not in s.paint:                                        # somebody left in the plate would hide himself: his colours in it are looked for
            K={i:s.colours(f,i) for i,q in P.parts.items() if P.actor[i]!='set' and s.colours(f,i)}; C=[c for v in K.values() for c in v]; s.paint[h]=None
            if C:
                k,_,st,ce=cv2.connectedComponentsWithStats((off_palette(im,C)<=TOL['palette']/2).astype(np.uint8)); b=1+int(np.argmax(st[1:,4])) if k>1 else 0
                if b and st[b,4]>=TOL['unclaimed_px']: s.paint[h]=f'{st[b,4]} pixels in one piece near ({ce[b][0]:.0f}, {ce[b][1]:.0f}) of the empty plate have the colours of somebody: part of them may have been left in it'
        if s.paint[h]: f.say('RND-11','NEEDS REVIEW','paint-in-plate','film',s.paint[h],'proxy')
    # ---- reading the evidence
    def masks(s,f):
        """f.vis, f.whole: masks by part; f.own: which part each pixel shows (-1 none); f.ix: part -> its number in f.own"""
        P=s.P; O=defaultdict(list); f.vis={}; f.whole={}; f.own=np.full((P.h,P.w),-1,np.int16); f.ix={}; taken=np.zeros((P.h,P.w),bool)
        for o in (f.d.get('observed') or {}).get('parts',[]): O[o.get('id')].append(o)
        for i,rows in O.items():
            if i not in P.parts and i not in P.effects and i not in f.ordinary: f.say('RND-03','FAIL','extra-part',str(i),'it is observed, and the plan has no such part')
            if len(rows)>1: f.say('RND-03','FAIL','extra-part',str(i),f'it is observed {len(rows)} times')
            for k,store in (('visible',f.vis),('amodal',f.whole)):
                try:
                    if rows[0].get(k): store[i]=s.picture(rows[0][k],f'the {k} mask of {i}',cv2.IMREAD_GRAYSCALE)>127
                except (Bad,KeyError,TypeError) as x: f.say('RND-03','FAIL','mask',str(i),str(x))
        # Independent visible masks are categorical (not amodal or
        # antialias weights): one decoded pixel cannot belong to two parts,
        # including two actors' tiny hands. The size/noise threshold used
        # for geometric depth order cannot permit duplicate ownership.
        names=[]
        for k,(i,m) in enumerate(f.vis.items()):
            shared=m&taken
            if shared.any():
                labels,counts=np.unique(f.own[shared],return_counts=True)
                for prior,n in zip(labels,counts):
                    other=names[int(prior)];pair='|'.join(sorted((str(i),str(other))))
                    f.tick('RND-06',pair);f.say('RND-06','FAIL','claimed-twice',pair,f'{int(n)} of the same visible pixels claimed by {i} and {other}; exact binary visible ownership is exclusive')
            f.own[m&~taken]=k; taken|=m; f.ix[i]=k;names.append(i)
        f.obs={i:rows[0] for i,rows in O.items()}
        s.empty(f)
    def expect(s,f):
        """f.G: where every part is; f.F: the outline it should fill; f.behind: share of it that nearer parts cover, all from plan, movement and camera"""
        P=s.P; f.G={}; f.F={}; f.behind={}; f.drawn={}; J={}
        for i in P.parts:
            a=P.actor[i]
            if a!='set' and P.absent(a,f.i):                         # the movement says this actor is not in the scene
                s.skip(f,i,'absent')
                if ((i in f.vis and f.vis[i].any()) or (i in f.whole and f.whole[i].any()) or (f.obs.get(i) or {}).get('landmarks')):
                    f.tick('RND-03',i); f.say('RND-03','FAIL','extra-part',i,'visible/amodal paint or observed landmarks claimed while the movement says that its actor is absent')
                continue
            if a!='set' and a not in J:
                if s.native_layers is not None:
                    d=s.native_layers.get((f.r,f.n),{}).get('drawn',{}).get(a)
                    if not whole(d) or not 0<=d<=f.i:raise Bad('native held exposure for present actor is missing or invalid')
                    f.drawn[a]=d
                else:f.drawn[a]=P.drawn_for(a,f.i)
                J[a]=((P.S[f.drawn[a]]['actors'].get(a) or {}).get('joints'))
            f.G[i]=P.geometry(i,f.M,J.get(a))
            if not f.G[i].get('out') and not f.G[i].get('unknown'): f.F[i]=stamp(f.own.shape,f.G[i])
        if f.ordinary:
            from render.native_nonactor_observation import bits
            for i,z in f.ordinary.items():
                e=z['expected'];source=e['source']
                if e['state']=='out':continue
                if source['kind'] in ('set','prop') and i in f.G:
                    # Independently derived full finite ray support, not actual
                    # renderer labels. Actor depth comparison still uses the
                    # physical finite source polygon.
                    f.F[i]=bits(e['amodal'],P.w*P.h).reshape(P.h,P.w)
                elif source['kind']=='dust':
                    # The ordinary auxiliary proof already establishes full
                    # conservative foreground separation for this finite sphere.
                    f.G[i]=dict(poly=np.zeros((3,2)),z=e['depth_m'])
                    f.F[i]=bits(e['amodal'],P.w*P.h).reshape(P.h,P.w)
            # Shadow lies on the independent receiver under the actors,
            # so it never supplies an actor occlusion silhouette.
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
            if e.get('id') in f.claim or (e.get('id') not in P.parts and e.get('id') not in f.ordinary): f.say('RND-03','FAIL','extra-claim',str(e.get('id')),'the expected list has it twice' if e.get('id') in f.claim else 'the expected list has it and the plan does not')
            f.claim[e.get('id')]=e
    # ---- RND-03
    def present(s,f,i,g):
        """is this part accounted for? Returns the part, or None when it cannot be placed"""
        f.tick('RND-03',i); say=lambda v,fault,text,kind='measured':f.say('RND-03',v,fault,i,text,kind)
        if g.get('unknown'): say('FAIL','no-place',g['unknown']); return None
        none=np.zeros_like(f.own,bool); V=f.own==f.ix[i] if i in f.ix else none; A=f.whole.get(i); F=f.F.get(i); full=0. if g.get('out') else full_area(g); inside_=int(F.sum()) if F is not None else 0
        p=Part(i=i,a=s.P.actor[i],g=g,V=V,A=A,F=F,full=full,area=int(V.sum()),gone=False); e=f.claim.get(i); state=e.get('state') if e else None; gone=g.get('out') is True and bool(g.get('out_geometry'))
        if e is None: say('FAIL','claim','it is in the plan and not in the expected list of this frame')
        elif state not in('visible','partial','occluded','out'): say('FAIL','claim',f'it is expected to be {state!r}; that is not visible, partial, occluded or out')
        elif state=='out' and not gone:
            say('FAIL' if inside_ else 'NEEDS REVIEW','claim',f'it is expected out of the frame, but exact continuous exclusion is not proved ({inside_} projected pixels)')
        elif state!='out' and gone:say('FAIL','claim',f'it is expected to be {state}, but the finite volume is proved outside camera')
        elif not gone and not inside_:
            say('NEEDS REVIEW','subpixel-footprint','finite projected body-part coverage cannot be independently resolved; zero sampled pixels is not out-of-frame')

        elif state=='occluded' and f.behind[i]<TOL['hidden_claim']: say('FAIL','false-occlusion',f'it is expected to be hidden, but by plan and camera only {f.behind[i]:.0%} of it is behind anything')
        elif state=='visible' and max(f.behind[i],1-inside_/full)>TOL['visible_claim']: say('FAIL','claim',f'it is expected to be wholly visible, but by plan and camera {f.behind[i]:.0%} of it is behind something and {max(0,1-inside_/full):.0%} is out of the frame')
        elif state=='partial' and inside_>=.97*full and not any(i in e_ for e_ in f.meet): say('FAIL','claim','it is expected to be partly hidden, but by plan and camera nothing covers it and all of it is in the frame')
        elif state=='partial' and f.behind[i]>TOL['seen_claim']: say('FAIL','claim','it is expected to be seen, but by plan and camera something nearer covers all of it')
        p.gone=gone; named=[b for b in (e or {}).get('occluded_by') or [] if b!=i]; ghost=[b for b in named if b not in s.P.parts and b not in f.ordinary]
        if ghost: say('FAIL','claim',f"it is said to be behind {', '.join(map(str,ghost))}, which the plan does not have")
        if gone:
            raw=f.vis.get(i);visible=int(raw.sum()) if raw is not None else p.area
            whole=int(A.sum()) if A is not None else 0;marks=(f.obs.get(i) or {}).get('landmarks')
            if visible or whole or marks:say('FAIL','out-of-frame-ghost',f'finite source part is proved outside camera but has {visible} claimed visible, {whole} whole-mask pixels or invented observed landmarks')
            return p
        if not inside_ or full<=0:
            # An uncertain subpixel intersection cannot certify either an
            # out-of-view item or artwork identity from an arbitrary mask.
            return None
        # Missing paint must be checked even for a one-pixel visible sliver.
        if not p.area and state in ('visible','partial'):
            say('FAIL','missing-part',f'nothing of it is visibly drawn; {inside_} projected pixels of it are in frame and the plan expects it seen');return p
        if A is None and not p.area and state!='occluded': say('FAIL','missing-part',f'nothing of it is drawn; {inside_} pixels of it should be in the frame'); return p
        if min(full,inside_)<TOL['min_px']: say('NEEDS REVIEW','too-small',f'only {inside_} projected pixels in this framing; visible anatomy/identity too small to tell'); return p
        if A is None: say('NEEDS REVIEW','no-amodal','its whole outline is not given, so what is hidden of it is not known','proxy'); A=p.A=V|(F&(f.own>=0))
        whole=int(A.sum()); stray=int((V&~A).sum()); hidden=A&~V; bare=int((hidden&(f.own<0)).sum())
        if stray>max(TOL['min_px'],TOL['stray']*p.area): say('FAIL','mask',f'{stray} of its visible pixels are outside its own whole outline')
        if whole<TOL['present_fail']*inside_: say('FAIL','missing-part',f'only {whole/inside_:.0%} of what should be in the frame is drawn')
        elif whole<TOL['present_review']*inside_: say('NEEDS REVIEW','small-part',f'{whole/inside_:.0%} of what should be in the frame is drawn')
        if bare>max(TOL['min_px'],TOL['out']*whole): say('FAIL','missing-part',f'{bare} pixels of it are neither seen nor covered by anything')
        elif p.area<TOL['min_px']:                                  # hidden: the place is where the projection puts it, never where the record's own outline is
            by=[b for b in named if b in f.ix and b in f.F]; z={b:nearer(f.G[b],g,F&f.F[b]) if (F&f.F[b]).any() else None for b in by}; far=[b for b in by if z[b]==-1]
            cover=lambda w:int((F&np.isin(f.own,[f.ix[b] for b in by if z[b] in w])).sum())/max(1,inside_); near,maybe=cover((1,)),cover((1,0)); same=int((A&F).sum())/max(1,int((A|F).sum())); open_=int((F&(f.own<0)).sum())
            if open_>max(TOL['min_px'],(1-TOL['hidden'])*inside_): say('FAIL','false-occlusion',f'it is said to be hidden, and {open_} of the {inside_} pixels where the movement puts it show the background')
            elif far: say('FAIL','false-occlusion',f"it is said to be hidden by {', '.join(far)}, which is behind it")
            elif maybe<TOL['hidden']: say('FAIL','false-occlusion',f"it is said to be hidden by {', '.join(named) or 'nothing named'}, which covers {maybe:.0%} of the place where the movement puts it")
            elif same<TOL['hidden_place']: say('FAIL','hidden-elsewhere',f'the outline given for it is not where the movement puts it: they overlap {same:.0%}')
            elif near<TOL['hidden'] or same<TOL['hidden_place_review']: say('NEEDS REVIEW','hidden-unsure',f'nearer things cover {near:.0%} of its place for certain, and the outline given for it overlaps that place {same:.0%}')
        elif int((hidden&(f.own>=0)&~np.isin(f.own,[f.ix[b] for b in named if b in f.ix])).sum())>max(TOL['min_px'],TOL['stray']*whole): say('NEEDS REVIEW','cover-unnamed','something covers part of it that its expected list does not name')
        return p
    # ---- RND-02, RND-07
    def pixels(s,f,p):
        i=p.i; col=s.colours(f,i); core=cv2.erode(p.V.astype(np.uint8),np.ones((3,3),np.uint8))>0; y,x=yx(core if core.sum()>=TOL['min_px'] else p.V); px=f.im[y,x]
        def stands(X,y,x):                                          # pixels that look like the empty plate
            if f.plate is not None: return spread(X,f.plate[y,x])<=TOL['background']
            near=np.unique(f.im[fat(p.V,9)&(f.own<0)]//8,axis=0)[:256]*8+4; return off_palette(X,near)<=TOL['background'] if len(near) else np.zeros(len(X),bool)      # a stand-in: the pixels round the part
        bare=stands(px,y,x)
        if not col:
            for x in('RND-02','RND-07'): f.tick(x,i,False); f.say(x,'NEEDS REVIEW','no-colours',i,'no exact approved material palette for current source lighting; no guessed colour correction','declared')
            return
        own=off_palette(px,col)<=TOL['palette']; f.tick('RND-02',i); v,u=yx(p.V); Z=f.im[v,u]; B,O=stands(Z,v,u),off_palette(Z,col)<=TOL['palette']; n=len(Z); say=lambda v,fault,text,kind='measured':f.say('RND-02',v,fault,i,text,kind)
        if p.a=='set':                                              # a set piece belongs to the empty plate: there it has to look the same
            other=int((~B).sum()); hole=0.
            if f.plate is not None and other>TOL['background_fail']*n: say('FAIL','not-the-plate',f'{other} of its {n} pixels are not what the empty plate shows there')
            elif f.plate is not None and other: say('NEEDS REVIEW','ambiguous',f'{other} of its {n} pixels are not what the empty plate shows there')
        else:
            hole=float((bare&~own).mean()); seen=int((O&~B).sum()); like=int((O&B).sum()); gone=int((B&~O).sum()); rest=n-seen-like-gone
            if hole>TOL['background_fail']: say('FAIL','background-under-mask',f'{hole:.0%} of what the mask calls this part is background')
            elif seen<n: say('NEEDS REVIEW','ambiguous',f'only {seen} of its {n} pixels are told apart as this part: {like} have its colour and that of the background, {gone} look like background, {rest} are neither')
        if f.plate is None: say('NEEDS REVIEW','no-plate',f'{f.no_plate}; the pixels were only compared with those round the part','proxy')
        elif not f.seen: say('NEEDS REVIEW','renderer-only',f'its mask and the empty plate both come from the renderer ({f.why}): its pixels agree with them, and that is no independent evidence','proxy')
        painted=~bare|own; X=px[painted]; f.tick('RND-07',i,len(X)>=TOL['min_px'])
        if len(X)<TOL['min_px']: f.say('RND-07','NEEDS REVIEW','no-paint',i,'too little of it is painted to judge its colours'); return
        share=own[painted].mean(); L=lab(X); C=lab(col); pick=np.argmin(((L[:,None]-C[None])**2).sum(-1),1); hue=light=0.
        for k in range(len(C)):
            Z=L[pick==k]
            if len(Z)>=max(TOL['min_px'],.2*len(L)): m=np.median(Z,0)-C[k]; light=max(light,abs(m[0])); hue=max(hue,float(np.hypot(*m[1:])))
        v='FAIL' if share<.5 or hue>TOL['chroma_fail'] or light>TOL['light_fail'] else 'NEEDS REVIEW' if share<.75 or hue>TOL['chroma_review'] or light>TOL['light_review'] else None
        if v:
            twin=[q for q in s.P.parts if s.P.actor[q]!=p.a and s.P.parts[q].get('name')==s.P.parts[i].get('name') and s.colours(f,q)]; mid=np.median(X,0)[None]; other=next((s.P.actor[q] for q in twin if off_palette(mid,s.colours(f,q))[0]<=TOL['palette']/2),None)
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
        y,x=yx(p.V); p.n=f.n; p.i_=f.i; p.shot=f.shot; p.camera=f.M; p.drawn_i=f.drawn.get(p.a); p.source_colours=s.colours(f,p.i); p.box=a,b,c,d=(y.min(),y.max()+1,x.min(),x.max()+1); p.pix=np.where(p.V[a:b,c:d,None],f.im[a:b,c:d],0); p.q=None
        if p.a!='set': p.q=((s.P.S[f.drawn[p.a]]['actors'].get(p.a) or {}).get('root') or {}).get('q')
        T=local(p.g) if not p.g.get('out') else None; p.patch=None
        if T is None: return
        cut=lambda m,flag:cv2.warpAffine(m,T,(CW,CH),flags=flag|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_CONSTANT)
        p.patch=cut(f.im,cv2.INTER_LINEAR).astype(np.float32); p.cell=cut(p.V.astype(np.uint8),cv2.INTER_NEAREST)>0; p.clear=cut(((f.own<0)|p.V).astype(np.uint8),cv2.INTER_NEAREST)>0
    def cut_continuity(s,f,before,after):
        """A cut is not a license for a same-view, same-pose body substitution.

        Only compare adjacent actual observed body parts when the source
        geometric view is exactly equivalent. Other camera angles have no
        comparable local pixel basis and keep their own per-frame/semantic
        review; do not infer state transport across separate scene projects.
        Source restyles/redraws and changed source performance are legitimate
        reasons to review, not automatic visual approval.
        """
        for i,v in after.items():
            u=before.get(i)
            if u is None or v.a=='set' or u.n+1!=v.n or 'p' not in u.g or 'p' not in v.g:continue
            if any(s.P.absent(v.a,k) for k in range(u.i_,v.i_+1)):continue
            if not np.allclose(u.camera,v.camera,rtol=0,atol=1e-8):continue
            # Same projected joints/width/depth and body facing; a genuine
            # source pose/view change must not be mistaken for a swap.
            if not all(np.allclose(u.g[k],v.g[k],rtol=0,atol=1e-8) for k in ('p','w','z')):continue
            if (u.q is None)!=(v.q is None) or (u.q is not None and abs(float(np.dot(u.q,v.q)))<1-1e-8):continue
            # A joint elsewhere on the actor (e.g. finger roll) can change
            # its visible silhouette even when this capsule is unchanged.
            A=(s.P.S[u.drawn_i]['actors'].get(v.a) or {}).get('joints') if whole(u.drawn_i) else None
            B=(s.P.S[v.drawn_i]['actors'].get(v.a) or {}).get('joints') if whole(v.drawn_i) else None
            if not A or not B or set(A)!=set(B) or any(not np.allclose(A[k],B[k],rtol=0,atol=1e-8) for k in A):continue
            old=s.P.shot(u.i_);new=s.P.shot(v.i_)
            if any(old.get(k)!=new.get(k) for k in ('scene','scene_id','location')):continue
            # Exact declared source changes retain their current individual
            # render checks. In native performance scope a changed state is
            # not comparable as an unchanged face/hand drawing.
            if s.native_layers is not None:
                def state(p):
                    layer=s.P.parts[i].get('layer',i)
                    row=s.native_layers.get((f.r,p.n),{}).get('logical',{}).get(layer,{})
                    return (row.get('source_performance') or {}).get('source_state')
                if state(u)!=state(v):continue
            s.pair(f,u,v)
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
        if iou>=TOL['shape_review'] and getattr(v,'source_colours',P.colours(i,f.i))!=getattr(u,'source_colours',P.colours(i,u.i_)): return            # new colours on the same drawing, declared: RND-07 holds it to the new ones
        if iou<TOL['shape_fail'] or paint>TOL['paint_fail']: grade=bad
        elif iou<TOL['shape_review'] or paint>TOL['paint_review']: grade='NEEDS REVIEW'
        else: return
        f.say('RND-05',grade,'swap',i,f'it is another drawing than one frame before: outlines overlap {iou:.0%}, paint differs by {paint:.0f} levels{soft}')
    # ---- RND-06
    def order(s,f):
        P=s.P
        for i,j in f.meet:
            if i in f.ordinary or j in f.ordinary:continue # exact source ray/visible masks measured separately
            if i not in f.ix or j not in f.ix or i not in f.whole or j not in f.whole: continue
            if P.actor[i]==P.actor[j] and set(P.parts[i].get('bone',[1]))&set(P.parts[j].get('bone',[2])): continue       # joined at a joint: they meet there at the same depth
            O=f.whole[i]&f.whole[j]&((f.own==f.ix[i])|(f.own==f.ix[j])); e=f'{i}|{j}'
            if O.sum()<TOL['order_px']: continue
            w=nearer(f.G[i],f.G[j],O); f.tick('RND-06',e,w!=0)
            if w==0: f.say('RND-06','NEEDS REVIEW','same-depth',e,'they overlap at nearly the same depth, so which is in front cannot be worked out'); continue
            near,far=(i,j) if w==1 else (j,i); back=(f.own[O]==f.ix[far]).mean(); X=f.im[O]; cn,cf=s.colours(f,near),s.colours(f,far)
            if back>.5: f.say('RND-06','FAIL','order',e,f'{far} is in front of {near} on {back:.0%} of their overlap, and {near} is nearer the camera'); continue
            if back>.25: f.say('RND-06','NEEDS REVIEW','order',e,f'{far} covers {near} on {back:.0%} of their overlap, and {near} is nearer the camera')
            if not cn or not cf: continue
            apart=min(float(np.abs(np.array(p,float)-np.array(q,float)).max()) for p in cn for q in cf)
            if apart<TOL['palette']/2: f.say('RND-06','NEEDS REVIEW','same-colours',e,'they have the same colours, so only the masks, not the pixels, say which is in front','proxy')
            elif (off_palette(X,cf)<off_palette(X,cn)).mean()>.5: f.say('RND-06','FAIL','order',e,f'the masks put {near} in front, but the picture shows {far} there')
    # ---- RND-15
    def joined(s,f,now):
        """two parts of one body that are joined there have to be joined by paint in the decoded picture. Masks only say where to look."""
        P=s.P; I=[i for i in now if 'p' in now[i].g and now[i].a!='set']
        for k,i in enumerate(I):
            for j in I[k+1:]:
                if P.actor[i]!=P.actor[j]: continue
                J=P.S[f.drawn[P.actor[i]]]['actors'][P.actor[i]]['joints']; a,b=P.parts[i],P.parts[j]
                if apart(*(J[x] for x in a['bone']),*(J[x] for x in b['bone']))>TOL['joined']*(a['width']+b['width'])/2: continue
                U,V=now[i].V,now[j].V; e=f'{i}|{j}'; c=s.colours(f,i),s.colours(f,j); f.tick('RND-15',e,all(c))
                if not all(c): f.say('RND-15','NEEDS REVIEW','no-colours',e,'the plan gives no colours for both','declared'); continue
                y,x=np.nonzero((U|V).any(1))[0],np.nonzero((U|V).any(0))[0]; w=np.s_[max(0,y[0]-1):y[-1]+2,max(0,x[0]-1):x[-1]+2]; U,V=U[w],V[w]; X=f.im[w]; M=U|V
                paint=M&((U&(off_palette(X,c[0])<=TOL['palette']))|(V&(off_palette(X,c[1])<=TOL['palette']))); bare=spread(X,f.plate[w])<=TOL['background'] if f.plate is not None else np.zeros(M.shape,bool)
                def one(Z):                                          # are the largest piece of i and the largest piece of j the same piece?
                    _,N=cv2.connectedComponents(Z.astype(np.uint8),connectivity=4); q=[np.bincount(N[m&Z],minlength=1) if (m&Z).any() else np.zeros(1) for m in(U,V)]; return q[0].argmax()==q[1].argmax() and q[0].max()>0 and q[1].max()>0
                if one(paint&~bare): continue
                if one(M):
                    cut=M&(bare|~paint); shown=bool(bare[cut].mean()>.5) if cut.any() else False
                    f.say('RND-15','FAIL' if shown else 'NEEDS REVIEW','cut',e,'they are joined, their masks meet, and in the picture they do not: '+('the background shows between them' if shown else 'paint that is neither of them runs right across'))
                elif one(M|((f.own[w]>=0)&~M)): f.say('RND-15','NEEDS REVIEW','covered',e,'something in front covers the place where they are joined')
                else: f.say('RND-15','FAIL','apart',e,'they are joined, and are drawn apart')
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
    def ordinary_nonactors(s,f):
        """Native independent source-derived shape and actual visible color.
        These are current NA.live measurements, not producer self-labels."""
        if s.native_layers is None or s.optical:return
        source=s.native_layers[(f.r,f.n)].get('nonactors',{})
        if set(source)!=set(f.ordinary):
            f.say('RND-03','NEEDS REVIEW','nonactor-source','film','missing independently replayed current native nonactor scope','declared');return
        for i,z in f.ordinary.items():
            e=z['expected'];state=e['state']
            f.tick('RND-03',i,z['verdict']=='PASS' and f.seen)
            if not f.seen:
                f.say('RND-03','NEEDS REVIEW','observer','film','nonactor mask is not independently witnessed','declared');continue
            if z['verdict']!='PASS' or source[i]!=z['source'] or f.claim.get(i,{}).get('state')!=state or f.claim.get(i,{}).get('occluded_by')!=e['occluded_by']:
                f.say('RND-03','FAIL','nonactor-binding',i,'nonactor state/source differs from current independent source projection');continue
            v=f.vis.get(i);a=f.whole.get(i)
            if (int(v.sum()) if v is not None else 0)!=z['visible_pixels'] or (int(a.sum()) if a is not None else 0)!=z['amodal_pixels']:
                f.say('RND-03','FAIL','nonactor-mask',i,'independent visible/amodal pixel roster differs');continue
            if state=='out':continue
            f.tick('RND-09',i)
            if z['visible_pixels']:
                f.tick('RND-02',i,z['measured_colour']);f.tick('RND-07',i,z['measured_colour'])
                if not z['measured_colour']:f.say('RND-07','NEEDS REVIEW','nonactor-colour',i,'no independent exact source-material color measurement','declared')
            for front in e['occluded_by']:
                f.tick('RND-06',i+'|'+front)
    # ---- RND-11, and effects of RND-03
    def unclaimed(s,f):
        f.tick('RND-11','film',f.plate is not None)
        if f.plate is None: f.say('RND-11','NEEDS REVIEW','no-plate','film',f'{f.no_plate}, so something drawn and not declared cannot be told from the background')
        else:
            k,_,st,ce=cv2.connectedComponentsWithStats(((spread(f.im,f.plate)>TOL['unclaimed'])&~fat(f.own>=0)).astype(np.uint8)); b=1+int(np.argmax(st[1:,4])) if k>1 else 0
            if b and st[b,4]>=TOL['unclaimed_px']: f.say('RND-11','FAIL','unclaimed','film',f'{st[b,4]} pixels in one piece near ({ce[b][0]:.0f}, {ce[b][1]:.0f}) are drawn and belong to no part')
            f.say('RND-11','NEEDS REVIEW','renderer-only','film','the empty plate comes from the renderer: what is wrong in the plate and in the picture alike does not show here','proxy')
        for i,e in s.P.effects.items():
            if inside(e,f.i):
                f.tick('RND-03',i)
                if i not in f.vis or not f.vis[i].any(): f.say('RND-03','FAIL','missing-part',i,'the plan has this effect now and nothing of it is drawn')
    # ---- RND-14
    def confirmed(s,f):
        P=s.P; seen=f.seen
        def verdict(ent,text):
            f.tick('RND-14',ent,seen)
            if not seen: f.say('RND-14','NEEDS REVIEW','renderer-only',ent,f'{text} only by evidence that does not count ({f.why}): a trusted observer or a reviewer has to look','proxy')
        for i in f.F:
            if i in f.ordinary:continue
            if any(FINGER.match(j) for j in P.parts[i].get('bone',[])) and i in f.vis: verdict(i,'this finger is confirmed')
        for c in P.m.get('contacts',[]):
            a,b=c['i']['hold']
            if not a<=f.i<=b: continue
            def side(z): return [i for i in P.parts if P.actor[i]==z.get('actor') and (P.parts[i]['name']==z.get('part') or z.get('part') in P.parts[i].get('bone',[]))]
            lim=max(LANDMARK['hand'][0],LANDMARK['hand'][1]*P.h)
            def gap(K):
                m,n=(np.logical_or.reduce([K[i] for i in side(c[k]) if i in K] or [np.zeros(f.own.shape,bool)]) for k in 'ab')
                return float(cv2.distanceTransform((~n).astype(np.uint8),cv2.DIST_L2,5)[m].min()) if m.any() and n.any() else None
            if not side(c['a']) or not side(c['b']): f.tick('RND-14',c['id'],False); f.say('RND-14','NEEDS REVIEW','contact-unseen',c['id'],'one side of this contact is not a drawn part, so the picture does not show whether they touch','declared'); continue
            whole_,shown=gap(f.whole),gap(f.vis)
            if whole_ is not None and whole_>lim: f.tick('RND-14',c['id']); f.say('RND-14','FAIL','contact-gap',c['id'],f'the movement has them touching ({c["mode"]}) and they are drawn {whole_:.1f} pixels apart')
            elif shown is None or shown>lim: f.tick('RND-14',c['id'],False); f.say('RND-14','NEEDS REVIEW','contact-hidden',c['id'],'the place where they touch is not seen in this frame','proxy')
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
            if far>TOL['held']: say('RND-10','NEEDS REVIEW','hold-over-movement',h['actor'],P.shot(h['i'][0])['id'],f"held over samples {h['i']} ({h.get('reason')}) while the movement goes on: up to {far*100:.0f} cm",'proxy')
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
        s.need['RND-12',r,'film']|=set(range(N)); say=lambda v,n,t,kind='measured':s.say('RND-12',v,'video',r,'film','all',n,t,kind)
        if not ref: say('NEEDS REVIEW',0,'no delivered video is named, so these frames are not tied to what is delivered',kind='declared'); return
        f=s.path(ref,'the delivered video'); z=s.P.w*s.P.h*3
        if not f.is_file() or sha(f)!=ref.get('sha256'): say('FAIL',0,'the delivered video is missing or is not the file on record'); return
        if s.native_layers is not None:
            # Native clips were independently decoded exactly by the typed
            # visual-video gate. The current scope resolver rechecks that
            # witness and exact candidate ancestry, never a record assertion.
            if (str(r),ref['path'],ref['sha256']) not in (s.native_assets or {}).get('verified_videos',set()):
                say('NEEDS REVIEW',0,'current independent lossless visual clip witness missing','declared');return
            for n in range(N):
                if (r,n) in s.images:s.done['RND-12',r,'film'].add(n)
            return
        p=subprocess.run(['ffmpeg','-v','error','-i',str(f),'-map','0:v:0','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True)
        q=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,time_base:frame=best_effort_timestamp','-of','json',str(f)],capture_output=True,text=True).stdout or '{}'); V=(q.get('streams') or [{}])[0]; got=len(p.stdout)//z
        if p.returncode or (V.get('width'),V.get('height'))!=(s.P.w,s.P.h) or got!=N: say('FAIL',0,f"the delivered video decodes to {got} frames of {V.get('width')}x{V.get('height')}; {N} of {s.P.w}x{s.P.h} were expected"); return
        base=Fraction(V['time_base']); at=[int(x.get('best_effort_timestamp',-1))*base for x in q.get('frames',[])]
        z0=s.P.d.get('start') or {}; first=rate_of(z0.get('seconds') or 0)
        if first and not str(z0.get('reason','')).strip(): say('FAIL',0,f'the plan starts the film at {float(first)} s and gives no reason')
        late=next((n for n,x in enumerate(at) if abs(x-first-Fraction(n)/rate_of(r))>base/2),None) if len(at)==N else 0
        if late is not None: say('FAIL',late,f'the delivered video shows this frame at {float(at[late]) if late<len(at) else -1:.4f} s; at {r} a second it belongs at {float(first+late/rate_of(r)):.4f} s'+(f', counted from {float(first)} s' if first else ''))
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
            for a,b in ranges(rows): out.append(finding(rule,v,rows[a]+('' if plan else f' [{rate} a second]'),what[rule],entity=ent,units=() if plan else range(a,b+1),unit='plan' if plan else f'frames at {rate}',kind=kind,shot=shot,frames=None if plan else [a,b],at='plan' if plan else f'{rate}:{a}-{b}',rate=str(rate),fault=fault,pictures={} if plan else {str(n):s.images[rate,n]['sha256'] for n in range(a,b+1) if (rate,n) in s.images},**common))
        for (rule,rate,ent),need in s.need.items():
            if (rule,rate,ent) not in hit and need: done=s.done[rule,rate,ent]; out.append(finding(rule,'PASS',f'nothing wrong in {len(done)} of {len(need)} frames [{rate} a second]' if rate!='plan' else 'the plan covers it',what[rule],entity=ent,units=done,required=need,unit=f'frames at {rate}' if rate!='plan' else 'plan',at=f'{rate}:all',rate=str(rate),**common))
        for (rule,rate,ent,shot,why),N in s.none.items():
            for a,b in ranges(N): out.append(dict(finding(rule,'PASS','',what[rule],entity=ent,units=range(a,b+1),unit=f'frames at {rate}',kind='declared' if why=='absent' else 'measured',shot=shot,frames=[a,b],at=f'{rate}:{a}-{b}/{why}',rate=str(rate),reason=why,**common),verdict='NOT APPLICABLE',observed=NONE[why]))
        for r in what:                                              # a rule that was never applied says so
            if r=='RND-16' and s.native_layers is None:continue # legacy diagnostic route has no current independent native topology source
            if not any(x['rule']==r for x in out): out.append(finding(r,'NEEDS REVIEW','nothing in this film called for this rule, or it could not be applied',what[r],entity='film',unit='film',kind='declared',fault='not-applied',**common))
        return out

def check(bundle,plan,motion,camera,base,*,hashes=None,layers=None,artifact=None,reviews=(),trust=None,project='',native_layers=None,native_assets=None,optical=False):
    """The four files as read; base: the folder the bundle's paths start from. hashes: sha256 of the plan, motion and camera files really given.
    layers: what is on record as an input of this picture, {id: {version, fingerprint, sha256}}. A plain set of hashes is accepted and settles less. artifact: (id, sha256) of the file judged.
    reviews: signed reviews (studio/observer.py review_of, sign_review); each settles only the units and pictures it names, and never a FAIL."""
    artifact=artifact or ('rendered',digest(bundle)); bad=lambda t:finding('RND-01','FAIL',t,'readable evidence, plan, movement and camera',entity='film',unit='film',artifact=artifact,fault='input')
    if optical and (native_layers is None or native_assets is None):return [bad('optical evidence requires exact independently verified native scope and registered assets')]
    for k,x,want in (('evidence',bundle,'production-optical-part-observation-1' if optical else 'rendered-2'),('plan',plan,'picture-plan-2'),('movement',motion,'motion-3'),('camera',camera,'camera-1')):
        if not isinstance(x,dict) or x.get('format')!=want: return [bad(f'the {k} is not in the format {want}')]
    if ('expected' in plan or 'xsheet' in plan) and (native_layers is None or native_assets is None):return [finding('RND-13','NEEDS REVIEW','native picture plan requires the actual studio-verified per-frame raster provenance; direct legacy layer claims do not establish it',entity='film',unit='film',kind='declared',artifact=artifact,fault='unbound')]
    if not motion.get('samples') or not plan.get('actors') or not plan.get('shots'): return [bad('the plan or the movement is empty')]
    F=[]; h=hashes or {}
    for k in('motion','camera'):
        want=(plan.get(k) or {}).get('sha256')
        if not want or not h.get(k): F.append(finding('RND-13','NEEDS REVIEW',f'the picture plan is not tied to a {k} file by its hash',entity='film',unit='plan',kind='declared',artifact=artifact,at=f'plan:{k}',fault='unbound'))
        elif want!=h[k]: F.append(finding('RND-13','FAIL',f'the picture plan was made for another {k} file',entity='film',unit='plan',artifact=artifact,at=f'plan:{k}',fault='plan-binding'))
    bound=dict(motion=h.get('motion'),camera=h.get('camera'),plan=h.get('plan'),skeleton={a:x['sha256'] for a,x in motion.get('skeletons',{}).items()})
    try:
        J=Judge(bundle,plan,motion,camera,base,bound,layers,artifact,native_layers,native_assets,optical=optical); J.declared()
        for r in plan.get('fps',[]): J.rate(str(rate_of(r)))
        return OB.attest(stamp_all(F+J.report(),artifact),reviews,trust,project)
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
    A=c.m.d['artifacts']; layers={i:dict(version=A[i]['version'],fingerprint=A[i]['fp'],sha256=A[i]['sha256']) for i in c.m._upstream(c.id) if i in A}
    return fold(check(json.loads(Path(c.file).read_text()),P[1],M[1],C[1],Path(c.file).resolve().parent,hashes=dict(plan=sha(P[0]),motion=sha(M[0]),camera=sha(C[0])),layers=layers,artifact=me,reviews=reviews_of(c),trust=c.m.trust,project=c.m.project))
def reviews_of(c):
    """signed reviews of this file, kept beside the manifest in reviews/ID.json as a list. The file is no authority: each counts by its signature and by what it names"""
    f=c.m.root/'reviews'/f'{c.id}.json'; R_=json.loads(f.read_text()) if f.is_file() else []; return R_ if isinstance(R_,list) else []
def fold(F):
    """studio/manifest.py knows no verdict NOT APPLICABLE yet: until it does, those records travel on the RND-03 line of the same part (the first line if it has none), in full"""
    keep=[f for f in F if f['verdict']!='NOT APPLICABLE']
    for x in F:
        if x['verdict']=='NOT APPLICABLE': to=next((f for f in keep if f['rule']=='RND-03' and f['entity']==x['entity'] and f.get('rate')==x['rate']),keep[0]); to.setdefault('not_applicable',[]).append({k:x[k] for k in('rule','entity','units','unit','shot','reason','key')})
    return keep

def _r(id,purpose,tol,unit,controls,faults,causes): return dict(id=id,family='picture',purpose=purpose,applies_to=APPLIES.get(id,['body-part','frame']),inputs=['rendered-2','picture-plan-2','motion-3','camera-1'],unit=unit,tolerance={k:TOL[k] for k in tol} or 'exact',tolerance_source='engineering choice, needs review',department='compositing',severity='block',controls=['f4:'+x for x in controls],faults=['f4:'+x for x in faults],causes=causes,checker='gates/rendered.py')
def _c(cause,department='compositing'): return dict(cause=cause,department=department)
APPLIES={'RND-01':['frame','character'],'RND-03':['body-part','finger','effect'],'RND-07':['costume','body-part'],'RND-08':['light','character'],'RND-10':['exposure','frame'],'RND-11':['frame'],'RND-12':['export'],'RND-13':['layer','frame'],'RND-14':['finger','contact'],'RND-15':['body-part']}
_ok=['PIC-OK','PIC-OK-FAST']
REGISTRY=[
 _r('RND-01','every frame of every delivered rate is there, unchanged and on a native sample, for everybody in the movement',[],'frames',_ok,['PIC-LOST-FRAME','PIC-NO-CAST','PIC-OFF-SAMPLE','PIC-TRUE-FRAME'],{'frame':_c('a frame was not written, or was changed after it was written'),'cast':_c('the picture plan leaves somebody out','planning'),'clock':_c('the rate does not divide the rate of the movement','planning')}),
 _r('RND-02','the pixels under a visible mask are that part',['background','background_fail','palette'],'part-frames',_ok+['PIC-OK-OBSERVED'],['PIC-BOOT-BG','PIC-HOLE'],{'background-under-mask':_c('the part was masked but its drawing was not composited')}),
 _r('RND-03','every expected part is seen, truly hidden, or out of frame',['min_px','present_fail','present_review','hidden','hidden_place','hidden_place_review','hidden_claim','seen_claim','out','stray'],'part-frames',_ok+['PIC-OK-HIDDEN'],['PIC-FINGER','PIC-FINGER-BOTH','PIC-ACTOR-1RATE','PIC-FALSE-HIDE','PIC-EXTRA','PIC-ABSENT-DRAWN','PIC-STATE','PIC-HIDDEN-ELSEWHERE','PIC-GHOST'],{'hidden-elsewhere':_c('the outline given for a hidden part is not its own'),'missing-part':_c('the layer of this part was not composited on these frames'),'false-occlusion':_c('the part was dropped and reported as hidden'),'extra-part':_c('a part outside the plan was composited'),'out-of-frame-ghost':_c('a continuously excluded part still claims actual visible/amodal pixels or landmarks','drawing')}),
 _r('RND-04','no part jumps beyond what movement and camera explain',['jump','jump_min','size_jump','turn'],'part-frames',_ok+['PIC-OK-CUT'],['PIC-JUMP'],{}),
 _r('RND-05','no part turns into another drawing inside a shot or an exactly comparable continuous cut',['shape_fail','shape_review','paint_fail','paint_review','turn'],'part-frames',_ok+['PIC-OK-CUT'],['PIC-SWAP'],{'swap':_c('two unrelated drawings follow each other with no drawing between them','drawing')}),
 _r('RND-06','the nearer part is in front',['order_px','depth'],'pair-frames',_ok,['PIC-ORDER','PIC-ORDER-PIXELS'],{'order':_c('the layer order does not follow depth'),'claimed-twice':_c('two part identities claim the same independently observed visible pixels; categorical ownership is exclusive','compositing')}),
 _r('RND-07','a part keeps the colours of its model sheet or of a declared restyle',['palette','chroma_fail','chroma_review','light_fail','light_review'],'part-frames',_ok+['PIC-OK-RESTYLE'],['PIC-IDENTITY','PIC-DRIFT'],{'identity':_c('the art of another character was used','drawing')}),
 _r('RND-08','bodies are lit from the side the scene light is on',['light_angle','light_wrong','light_min'],'actor-frames',_ok,['PIC-LIGHT'],{'wrong-side':_c('the shading was painted for another light direction','drawing')}),
 _r('RND-09','a part is where this movement puts it',['place','place_review','place_min'],'part-frames',_ok,['PIC-STALE','PIC-STALE-RELABELLED','PIC-INVENTED'],{'stale':_c('the frame was rendered from another version of the movement')}),
 _r('RND-10','a repeated picture is one the plan declares',['same','moved','held'],'part-frames',_ok+['PIC-OK-HOLD','PIC-OK-TWOS'],['PIC-REPEAT','PIC-LONG-DRAWING'],{'repeat':_c('an earlier frame was written again in place of this one')}),
 _r('RND-11','nothing is drawn that no mask accounts for',['unclaimed','unclaimed_px'],'frames',_ok,['PIC-UNCLAIMED','PIC-PLATE-FRAME','PIC-PLATE-CAMERA','PIC-PLATE-LIGHT','PIC-PLATE-REMOVED','PIC-PLATE-SHADOW','PIC-PLATE-POST'],{'plate':_c('the empty plate was made from other inputs than the frame')}),
 _r('RND-12','the delivered video shows these frames',['video_block'],'frames',_ok,['PIC-VIDEO','PIC-CLOCK','PIC-ORIGIN'],{'video':_c('the video was encoded from other frames','assembly')}),
 _r('RND-13','every record is bound to this movement, skeleton, camera, plan and layers, and observed is apart from expected',[],'frames',_ok,['PIC-BOUND','PIC-LAYER','PIC-LAYER-VERSION','PIC-LAYER-OTHER','PIC-WRONG-SIDE','PIC-ONE-SOURCE'],{'binding':_c('the frame was made from other versions than the ones on record'),'same-source':_c('the renderer wrote what was expected of it'),'plan-binding':_c('the picture plan was made for other inputs','planning')}),
 _r('RND-14','fingers and contacts are confirmed by somebody other than the renderer',[],'part-frames and contact-frames',['PIC-OK-OBSERVED'],['PIC-RENDERER-ONLY','PIC-RELABELLED','PIC-CONTACT-GAP'],{'contact-gap':_c('the drawings do not touch where the movement does','drawing')}),
 _r('RND-15','parts of a body that are joined are joined by paint in the picture',['joined','palette','background'],'pair-frames',_ok,['PIC-CUT-HAND','PIC-CUT-FOOT'],{'cut':_c('the drawing is broken at a joint, or something was painted over it','drawing'),'apart':_c('two parts were placed without meeting at their joint')}),
]
REGISTRY.append(dict(id='RND-16',family='picture',purpose='actual local canonical shoulder/elbow/wrist/hip/knee/ankle, neck/torso/foot and grip seam paint support with consecutive independent residual continuity',applies_to=['body-part','frame','character'],inputs=['rendered-2','production-optical-part-observation-1','picture-plan-2','motion-3','camera-1','skeleton-1'],unit='pair-frames',tolerance='actual connected paint within max(1.5px,35% local socket radius), substantial independently observed visible component and no unresolved major fragments; actual connected amodal seam under observed occlusion; 2px minimum or 25% radius adjacent residual, 3px minimum or 50% accumulated residual engineering limits',tolerance_source='approved canonical source joints and actual independently observed final picture; engineering threshold requires actual art validation',department='compositing',severity='block',checker='gates/rendered.py',controls=[],no_control_reason='actual independent native/optical frame and local art observer not yet enrolled/acquired',faults=['f_body_topology:test_local_gap_and_wrong_site','f_body_topology:test_occlusion_and_temporal_residual','f_body_topology:test_exact_canonical_side_and_sequence','f_body_topology:test_no_current_independent_observer','f_body_topology:test_registered_skeleton_scope','f_body_topology:test_actual_unrelated_rig_symmetric_false_join_and_isolated_fragment','f_body_topology:test_hidden_actual_amodal_contact_not_dilated_cross_gap'],causes={'local-attachment':_c('actual adjacent paint or independent landmark/target patch differs from canonical socket','drawing'),'local-evidence':_c('local independent actual evidence unresolved'),'socket-residual-drift':_c('seam residual accumulates beyond source motion','drawing'),'socket-residual-jump':_c('seam moves discontinuously beyond source motion','drawing')}))
for _i,_test,_tol in (('RND-03','f_rendered_visible_ownership:test_proven_out_no_ghost_and_no_landmark_on_unseen_part_two_rigs',{'out_of_frame':'continuous finite geometric exclusion + zero visible/amodal/landmark claims; any positive in-frame sliver is owed'}),
                         ('RND-06','f_rendered_visible_ownership:test_distinct_actor_tiny_duplicate_visible_ownership',{'duplicate_visible_pixels':0})):
    _entry=next(r for r in REGISTRY if r['id']==_i);_entry['faults'].append(_test);_entry['tolerance'].update(_tol)
next(r for r in REGISTRY if r['id']=='RND-03')['faults'].extend(['f_rendered_visible_ownership:test_visible_sliver_not_gone_and_cannot_vanish_two_rigs','f_rendered_visible_ownership:test_zero_sample_without_finite_exclusion_held'])
for _i,_f in {'RND-03':['extra-part','extra-claim','out-of-frame-ghost'],'RND-06':['claimed-twice']}.items(): next(r for r in REGISTRY if r['id']==_i)['vanish']=_f      # cured by being gone (studio/repair.py)

for _i,_test in [('RND-03','f_rendered_cut_continuity:test_absent_actor_no_observed_parts_or_landmarks'),('RND-05','f_rendered_cut_continuity:test_same_view_cut_genuine_and_swapped')]:
    next(r for r in REGISTRY if r['id']==_i)['faults'].append(_test)

next(r for r in REGISTRY if r['id']=='RND-07')['faults'].append('f_actor_material_palette:test_actual_material_light_scope_two_contexts')
