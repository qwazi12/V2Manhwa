"""SEMANTIC OBSERVER: the contract and the adapter. This is NOT a vision model and recognises nothing.

Purpose: a process of its own is shown the decoded pixels of ONE picture and answers what it can see, with how sure it is and exactly which pixels it
looked at. Today the only backends are `none` (cannot tell) and `pixel` (plain measurement, no meaning). A real approved local model, or a person, can
later be put behind the same interface without changing the answer, the binder or the findings.

Two sides, kept apart:
  OBSERVER SIDE   observe(request(pixels), backend) -> (answer, masks).   It gets the pixels and nothing else: no expected ids, geometry, clock, shot,
                  frame, rate, file name or renderer label. Any other field is refused, not ignored. The backend is chosen by whoever starts the
                  process (the command line), never by the request.
  LAUNCHER SIDE   bind(answer, masks, owed, scope, observed, witnessed=...) -> findings.   A pure function. `owed` is derived by the launcher from plan
                  and camera, never from the answer. The observer's labels are opaque; a label is tied to an owed unit only by where it lies.

FROZEN ANSWER SCHEMA  semantic-answer-1  (every key is required; an unknown key, a missing key or a wrong type is refused)

  {format: "semantic-answer-1",
   observer: {backend: "none"|"pixel"|"model"|"human", version: text},
   pixels:   {sha256, width, height, channels: 3|4},     what the observer itself was shown: the hash of the decoded array, C order. It is not told any
                                                         other identity of the picture, so it can state no other.
   claims: [{label:      opaque observer-side name, lower-case word, hyphen, number ("region-0"). Unique. It never is, and is never read as, a part id.
             region:     {box: [x0, y0, x1, y1]   whole pixels, x1 and y1 not included, inside the picture,
                          area: whole number of pixels, at least 1 and no more than the box holds,
                          mask: {sha256} | null}   the hash of a one-channel PNG of the picture's size (0 or 255) that travels beside the answer;
                                                   null means the box is the only reference
             confidence: a real number from 0 to 1. Not a bool, not text, not NaN, not infinite.
             basis:      {kind: "pixel-measurement"|"model"|"human", method: text, question: one of QUESTIONS}    what the claim rests on and the one
                         question it answers
             touches:    [labels of other claims whose pixels share an edge with this one], given from both sides}],
   cannot_tell: [{about: "picture" | a claim's label | [x0, y0, x1, y1], reason: short code, detail: text}]     looked at and could not decide
   unsupported: [{question: one of QUESTIONS, reason: text}]                                                      this backend can never answer it
   coverage: {examined: [[x0, y0, x1, y1], ...]   exactly which pixels were looked at (empty = none),
              pixels_examined, pixels_total,
              background: {basis, confidence, pixels} | null   the statement that every examined pixel outside all claims and outside `unassigned`
                                                               shows nothing; null = no such statement is made
              unassigned: [[x0, y0, x1, y1], ...], unassigned_pixels}}      examined pixels that are paint but in no claim (too small to call)

  QUESTIONS  distinct-region   one connected area of paint apart from its surroundings lies here. Nothing about what it is.
             part-identity, side, finger-count, contact, landmark   questions with meaning. No backend here answers them.

FINDINGS (FOUNDATION.md 2.1). Evidence is scoped to picture sha256, decoded-pixel sha256, shot, frame, sample i and rate, all of them in `scope` and in
the key, so a finding cannot stand for another picture, frame or rate (holds_for).
  SEM-01  one line for each owed unit. PASS only when a witnessed, measured, confident claim covers its place and is its alone. Unanswered, uncertain,
          low-confidence, unsupported, hidden, ambiguous or not-examined is NEEDS REVIEW: never NOT APPLICABLE, never PASS. Evidence against it
          (nothing drawn there, or paint of another extent) is FAIL.
  SEM-02  the answer is well formed and is about exactly these pixels at exactly this shot, frame, sample and rate. Otherwise FAIL and nothing passes.
  SEM-03  every claim the observer made is accounted for; one that no owed unit explains is listed in `extra_units`, never dropped.
  SEM-04  the observer is handed pixels only (refused by structure, on the observer side).
  SEM-05  a backend that is not enrolled does not answer.
`witnessed` is studio/observer.py's verdict, trusted(...)[0], on the run that gave the answer. Without it every line is `proxy` evidence and NEEDS
REVIEW at best. Nobody is enrolled there, so in production nothing here can pass: every picture still goes to a person.

THROUGH obs-2 UNCHANGED (studio/observer.py, studio/observe.py). Started as  semantic.py [--backend NAME] picture.png seen.json  in a folder that holds
only picture.png, this file writes {"parts": [...]}: one part for each claim (id = the opaque label, visible_png = its mask) and one last part with the
id "semantic-answer-1" that has no mask and carries the whole answer in `landmarks.answer`. obs-2 keeps only id, mask and landmarks of a part and
hashes those into the receipt, so that is the one way the confidence, basis, cannot_tell, unsupported and coverage can come through it witnessed.
from_obs2() takes it apart again. It is a transport fitted to obs-2 as it is, not a use of landmarks that gates/rendered.py understands.

Limits: `pixel` splits flat colour only; shaded or anti-aliased art gives too many regions and it says it cannot tell. Its confidence 1.0 is the
confidence of a count of pixels, not of meaning. No number in TOL has been tuned on real footage."""
import base64, hashlib, json, math, os, re, stat, struct, sys, tempfile
from fractions import Fraction
from pathlib import Path
import numpy as np, cv2

VERSION='semantic-observer-1'
ANSWER='semantic-answer-1'; REQUEST='semantic-request-1'; CARRIER='semantic-answer-1'
QUESTIONS=('distinct-region','part-identity','side','finger-count','contact','landmark')
BASIS=('pixel-measurement','model','human')
ACCEPT={'distinct-region':('pixel-measurement',)}        # question -> the kinds of basis that count as a measurement of it. Engineering choice.
STATES=('visible','partial','occluded','out')
TOL=dict(
 confidence=.9,          # below this a claim, or the statement about the background, decides nothing
 iou_pass=.8,            # overlap (intersection over union of boxes) of a claim with the place of a unit from which it covers the unit
 iou_review=.5,          # below this the paint found there has another extent than the unit: evidence against it
 min_area=4,             # pixels: a smaller speck of paint is in no claim (`unassigned`)
 max_regions=64, max_colours=64,                         # more than this is not flat-colour art: cannot tell
 max_pixels=1920*1080, max_bytes=64*1024*1024)
LABEL=re.compile(r'[a-z]{1,16}-[0-9]{1,6}\Z'); HEX=re.compile(r'[a-f0-9]{64}\Z'); RATE=re.compile(r'[1-9][0-9]{0,9}(/[1-9][0-9]{0,9})?\Z')
SCOPE=('picture_sha256','pixels_sha256','shot','frame','i','fps')
_SELF=Path(__file__).resolve(); _SELF_SHA=hashlib.sha256(_SELF.read_bytes()).hexdigest()
class Refused(ValueError): pass
class NotEnrolled(Refused): pass
sha=lambda raw:hashlib.sha256(raw).hexdigest()
canon=lambda o:(json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()

# ================================================================ strict values
def _keys(d,keys,what,optional=()):
    if type(d) is not dict or set(d)-set(keys)-set(optional) or set(keys)-set(d): raise Refused(f'{what}: fields are {sorted(d) if type(d) is dict else type(d).__name__}, not {sorted(keys)}')
    return d
def _num(x,what,lo=0.,hi=1.):
    """a real number in range: a bool, text, NaN or an infinity is none"""
    if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi: raise Refused(f'{what} is {x!r}: not a number from {lo} to {hi}')
    return float(x)
def _int(x,what,lo,hi):
    if type(x) is not int or not lo<=x<=hi: raise Refused(f'{what} is {x!r}: not a whole number from {lo} to {hi}')
    return x
def _text(x,what,most=400):
    if type(x) is not str or not x or len(x)>most: raise Refused(f'{what} is not a short text')
    return x
def _box(b,w,h,what):
    if type(b) is not list or len(b)!=4: raise Refused(f'{what} is not a box [x0, y0, x1, y1]')
    x0,y0,x1,y1=(_int(v,what,0,max(w,h)) for v in b)
    if not (0<=x0<x1<=w and 0<=y0<y1<=h): raise Refused(f'{what} {b} is empty or lies outside the picture ({w} x {h})')
    return x0,y0,x1,y1
def _basis(b,what):
    _keys(b,('kind','method','question'),what); _text(b['method'],what+' method')
    if b['kind'] not in BASIS or b['question'] not in QUESTIONS: raise Refused(f'{what}: unknown kind of basis or question')
    return b
area_of=lambda b:(b[2]-b[0])*(b[3]-b[1])
def _meet(a,b): return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def iou(a,b): m=_meet(a,b); return m/(area_of(a)+area_of(b)-m)
def _within(b,boxes): return any(e[0]<=b[0] and e[1]<=b[1] and b[2]<=e[2] and b[3]<=e[3] for e in boxes)
def _mask(raw,w,h,what):
    """the PNG of a mask -> bool array of the picture's size"""
    if type(raw) is not bytes or len(raw)>TOL['max_bytes']: raise Refused(f'{what}: the mask is not bytes')
    m=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    if m is None or m.dtype!=np.uint8 or m.ndim!=2: raise Refused(f'{what}: the mask is not a one-channel 8-bit picture')
    if m.shape!=(h,w): raise Refused(f'{what}: the mask is {m.shape[1]} x {m.shape[0]}, the picture {w} x {h}: it lies outside the picture')
    if np.setdiff1d(np.unique(m),[0,255]).size: raise Refused(f'{what}: the mask holds values other than 0 and 255')
    return m>0

def validate_answer(answer,masks=None):
    """the frozen schema, held strictly -> (width, height, {label: bool mask}). masks: {label: PNG bytes}; None checks the form only."""
    A=_keys(answer,('format','observer','pixels','claims','cannot_tell','unsupported','coverage'),'answer')
    if A['format']!=ANSWER: raise Refused('answer: unknown format')
    o=_keys(A['observer'],('backend','version'),'observer'); _text(o['version'],'observer version',64)
    if o['backend'] not in BACKENDS: raise Refused('observer: unknown backend')
    p=_keys(A['pixels'],('sha256','width','height','channels'),'pixels'); w=_int(p['width'],'width',1,65535); h=_int(p['height'],'height',1,65535)
    if type(p['sha256']) is not str or not HEX.match(p['sha256']) or p['channels'] not in (3,4) or type(p['channels']) is not int or w*h>TOL['max_pixels']: raise Refused('pixels: no hash of the decoded pixels, or a size out of bounds')
    C=_keys(A['coverage'],('examined','pixels_examined','pixels_total','background','unassigned','unassigned_pixels'),'coverage')
    if type(C['examined']) is not list or type(C['unassigned']) is not list: raise Refused('coverage: examined and unassigned are lists of boxes')
    seen=[_box(b,w,h,'coverage examined') for b in C['examined']]; loose=[_box(b,w,h,'coverage unassigned') for b in C['unassigned']]
    if _int(C['pixels_total'],'pixels_total',1,w*h)!=w*h or _int(C['pixels_examined'],'pixels_examined',0,w*h)>sum(map(area_of,seen)) or bool(seen)!=bool(C['pixels_examined']): raise Refused('coverage: the counts do not agree with the picture and the boxes examined')
    _int(C['unassigned_pixels'],'unassigned_pixels',0,C['pixels_examined'])
    if any(not _within(b,seen) for b in loose): raise Refused('coverage: unassigned paint outside what was examined')
    if C['background'] is not None:
        g=_keys(C['background'],('basis','confidence','pixels'),'background'); _basis(g['basis'],'background basis'); _num(g['confidence'],'background confidence'); _int(g['pixels'],'background pixels',0,C['pixels_examined'])
    if type(A['claims']) is not list or len(A['claims'])>TOL['max_regions']: raise Refused('claims: not a list, or too many')
    labels=[c.get('label') if type(c) is dict else None for c in A['claims']]
    if len(set(map(str,labels)))!=len(labels): raise Refused('claims: a label is used twice')
    if masks is not None and (type(masks) is not dict or set(masks)-set(labels)): raise Refused('masks: one is given for a label no claim has')
    M={}; taken=np.zeros((h,w),bool) if masks is not None else None
    for c in A['claims']:
        _keys(c,('label','region','confidence','basis','touches'),'claim'); l=c['label']
        if type(l) is not str or not LABEL.match(l): raise Refused(f'claim: {l!r} is not an opaque label')
        r=_keys(c['region'],('box','area','mask'),f'{l} region'); b=_box(r['box'],w,h,f'{l} box'); _int(r['area'],f'{l} area',1,area_of(b))
        _num(c['confidence'],f'{l} confidence'); _basis(c['basis'],f'{l} basis')
        if not _within(b,seen): raise Refused(f'{l}: it lies outside what the coverage says was examined')
        if type(c['touches']) is not list or len(set(map(str,c['touches'])))!=len(c['touches']) or l in c['touches'] or set(map(str,c['touches']))-set(labels): raise Refused(f'{l}: touches is not a list of other claims')
        if r['mask'] is not None:
            _keys(r['mask'],('sha256',),f'{l} mask')
            if type(r['mask']['sha256']) is not str or not HEX.match(r['mask']['sha256']): raise Refused(f'{l}: the mask has no hash')
            if masks is None: continue
            if l not in masks or sha(masks[l])!=r['mask']['sha256']: raise Refused(f'{l}: its mask is missing or is not the one it names')
            m=_mask(masks[l],w,h,l); ys,xs=np.nonzero(m)
            if not len(xs) or [int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1]!=list(b) or len(xs)!=r['area']: raise Refused(f'{l}: its mask does not fill exactly the box and area it states')
            if (taken&m).any(): raise Refused(f'{l}: pixels of its mask are claimed by another claim too')
            taken|=m; M[l]=m
        elif masks is not None and l in masks: raise Refused(f'{l}: a mask is given and the claim names none')
    for c in A['claims']:
        if any(c['label'] not in d['touches'] for d in A['claims'] if d['label'] in c['touches']): raise Refused(f"{c['label']}: touches is not given from both sides")
    if type(A['cannot_tell']) is not list or type(A['unsupported']) is not list: raise Refused('cannot_tell and unsupported are lists')
    for t in A['cannot_tell']:
        _keys(t,('about','reason','detail'),'cannot_tell'); _text(t['reason'],'cannot_tell reason',64); _text(t['detail'],'cannot_tell detail')
        if type(t['about']) is list: _box(t['about'],w,h,'cannot_tell about')
        elif t['about']!='picture' and t['about'] not in labels: raise Refused('cannot_tell: about is neither the picture, a claim nor a box')
    for u in A['unsupported']: _keys(u,('question','reason'),'unsupported'); _text(u['reason'],'unsupported reason')
    Q=[u['question'] for u in A['unsupported']]
    if len(set(map(str,Q)))!=len(Q) or set(map(str,Q))-set(QUESTIONS): raise Refused('unsupported: an unknown question, or one named twice')
    if {c['basis']['question'] for c in A['claims']}&set(Q): raise Refused('a question is both answered by a claim and declared unsupported')
    return w,h,M

# ================================================================ observer side
def request(pixels):
    """all an observer is ever given"""
    return {'format':REQUEST,'pixels':pixels}
def only_pixels(req):
    """SEM-04: the request holds the decoded pixels and nothing else. Expected ids, geometry, clock, names and labels have no field to travel in,
    and an array that could carry attributes of its own is refused too."""
    if type(req) is not dict or set(req)!={'format','pixels'}: raise Refused(f"an observer is given pixels only; it was handed {sorted(map(str,req)) if type(req) is dict else type(req).__name__}")
    px=req['pixels']
    if req['format']!=REQUEST or type(px) is not np.ndarray or px.dtype!=np.uint8 or px.dtype.names or px.ndim!=3 or px.shape[2] not in (3,4): raise Refused('pixels are not a plain decoded 8-bit array of 3 or 4 channels')
    if min(px.shape[:2])<1 or px.shape[0]*px.shape[1]>TOL['max_pixels'] or max(px.shape[:2])>65535: raise Refused('picture is empty or exceeds the safety bound')
    return np.ascontiguousarray(px)

_PIXEL_BASIS=dict(kind='pixel-measurement',method='4-connected areas of one exact colour apart from the single colour of the picture border (or from alpha 0)',question='distinct-region')
def _blank(w,h,examined,reason,detail,unsupported):
    return dict(claims=[],cannot_tell=[dict(about='picture',reason=reason,detail=detail)],unsupported=[dict(question=q,reason=unsupported) for q in QUESTIONS],
        coverage=dict(examined=[[0,0,w,h]] if examined else [],pixels_examined=w*h if examined else 0,pixels_total=w*h,background=None,unassigned=[],unassigned_pixels=0)),{}
def _none(px):
    """backend `none`: looks at nothing and can tell nothing"""
    h,w=px.shape[:2]; return _blank(w,h,False,'no-backend','no observer is behind this interface','no backend is enrolled')
def _pixel(px):
    """backend `pixel`: what can be counted without knowing what anything is. Labels follow position only."""
    h,w,ch=px.shape; no='pixel measurement has no meaning: it cannot say what a region is'
    if ch==4: paint=px[:,:,3]>0
    else:
        edge=np.concatenate([px[0],px[-1],px[:,0],px[:,-1]])
        if (edge!=edge[0]).any(): return _blank(w,h,True,'border-not-one-colour','the border of the picture is not one exact colour, so background cannot be told from paint',no)
        paint=(px[:,:,:3]!=edge[0]).any(axis=2)
    code=(px[:,:,0].astype(np.int32)<<16)|(px[:,:,1].astype(np.int32)<<8)|px[:,:,2]; colours=np.unique(code[paint])
    if len(colours)>TOL['max_colours']: return _blank(w,h,True,'too-many-colours',f'{len(colours)} exact colours: not flat-colour art',no)
    R=[]; loose=np.zeros((h,w),bool)
    for c in colours:
        n,lab,stats,_=cv2.connectedComponentsWithStats(((code==c)&paint).astype(np.uint8),4)
        for k in range(1,n):
            x,y,bw,bh,a=map(int,stats[k]); m=lab==k
            if a<TOL['min_area']: loose|=m
            else: R.append((y,x,y+bh,x+bw,a,int(c),m))
    if len(R)>TOL['max_regions']: return _blank(w,h,True,'too-many-regions',f'{len(R)} regions: not flat-colour art',no)
    R.sort(key=lambda r:r[:6]); L=np.full((h,w),-1,np.int32); masks={}; claims=[]
    for k,r in enumerate(R): L[r[6]]=k
    near=set()
    for a,b in ((L[:,:-1],L[:,1:]),(L[:-1],L[1:])):
        both=(a>=0)&(b>=0)&(a!=b); near|={(int(i),int(j)) for i,j in zip(a[both],b[both])}
    near|={(j,i) for i,j in near}
    for k,(y0,x0,y1,x1,a,_,m) in enumerate(R):
        l=f'region-{k}'; masks[l]=cv2.imencode('.png',m.astype(np.uint8)*255)[1].tobytes()
        claims.append(dict(label=l,region=dict(box=[x0,y0,x1,y1],area=a,mask=dict(sha256=sha(masks[l]))),confidence=1.0,basis=dict(_PIXEL_BASIS),touches=[f'region-{j}' for j in sorted(j for i,j in near if i==k)]))
    n,_,stats,_=cv2.connectedComponentsWithStats(loose.astype(np.uint8),8)
    return dict(claims=claims,cannot_tell=[],unsupported=[dict(question=q,reason=no) for q in QUESTIONS if q!='distinct-region'],
        coverage=dict(examined=[[0,0,w,h]],pixels_examined=w*h,pixels_total=w*h,background=dict(basis=dict(_PIXEL_BASIS),confidence=1.0,pixels=int((~paint).sum())),
            unassigned=[[int(s[0]),int(s[1]),int(s[0]+s[2]),int(s[1]+s[3])] for s in stats[1:n]],unassigned_pixels=int(loose.sum()))),masks
def _stub(name):
    def refuse(px):
        """SEM-05: the place of a future approved local model or of a person. Nothing is enrolled, so it answers nobody."""
        raise NotEnrolled(f'backend {name!r} is not enrolled and not authorized: no model is approved and no reviewer is signed in. Nothing was looked at')
    return refuse
BACKENDS={'none':_none,'pixel':_pixel,'model':_stub('model'),'human':_stub('human')}

def observe(req,backend='none'):
    """one picture -> (answer, {label: mask PNG}). `req` is request(pixels) and nothing more; `backend` is the launcher's choice of who looks."""
    px=only_pixels(req)
    if type(backend) is not str or backend not in BACKENDS: raise Refused(f'unknown backend {backend!r}')
    body,masks=BACKENDS[backend](px)
    answer=dict(format=ANSWER,observer=dict(backend=backend,version=VERSION),pixels=dict(sha256=sha(px.tobytes(order='C')),width=int(px.shape[1]),height=int(px.shape[0]),channels=int(px.shape[2])),**body)
    validate_answer(answer,masks); return answer,masks
def see(pixels,/,*,backend='none'):
    """observe(request(pixels)). There is no other parameter to hand anything over in."""
    return observe(request(pixels),backend)

# ================================================================ through obs-2 as it is
def to_obs2(answer,masks):
    """what the worker writes as seen.json: see the top of this file"""
    b64=lambda l:base64.b64encode(masks[l]).decode() if l in masks else None
    return {'parts':[dict(id=c['label'],visible_png=b64(c['label']),landmarks={}) for c in answer['claims']]+[dict(id=CARRIER,visible_png=None,landmarks={'answer':answer})]}
def from_obs2(parts,folder):
    """the `parts` of an obs-2 record (after studio/observer.py parts_of) -> (answer, masks). Mask files are read from `folder` and held to their hashes."""
    if type(parts) is not list or not all(type(p) is dict for p in parts): raise Refused('parts is not a list of parts')
    carried=[p for p in parts if p.get('id')==CARRIER]
    if len(carried)!=1 or carried[0].get('visible') or carried[0].get('amodal') or set(carried[0].get('landmarks') or {})!={'answer'}: raise Refused('the record does not carry exactly one semantic answer')
    answer=carried[0]['landmarks']['answer']; masks={}; root=Path(folder).resolve()
    for p in parts:
        if p is carried[0]: continue
        if p.get('landmarks') or p.get('amodal') or p.get('layer') is not None: raise Refused(f"{p.get('id')}: it states more than a region")
        v=p.get('visible')
        if v is None: continue
        rel=Path(str(v.get('path')))
        if rel.is_absolute() or '..' in rel.parts or not (root/rel).resolve().is_relative_to(root): raise Refused('a mask is named outside the folder of the record')
        raw=(root/rel).read_bytes()
        if sha(raw)!=v.get('sha256'): raise Refused(f"{p.get('id')}: its mask file is not the one the record names")
        masks[p.get('id')]=raw
    w,h,_=validate_answer(answer,masks)
    if [p.get('id') for p in parts if p is not carried[0]]!=[c['label'] for c in answer['claims']]: raise Refused('the parts of the record are not the claims of the answer it carries')
    return answer,masks

def _bare_png(raw):
    """a PNG that holds a picture and nothing else: a text or other side chunk could carry a label, so it is refused"""
    if type(raw) is not bytes or not raw.startswith(b'\x89PNG\r\n\x1a\n'): raise Refused('picture.png is not a PNG')
    off=8; last=b''
    while off+12<=len(raw):
        n=struct.unpack_from('>I',raw,off)[0]; last=raw[off+4:off+8]
        if last not in (b'IHDR',b'PLTE',b'IDAT',b'IEND'): raise Refused(f'picture.png carries a chunk {last!r} that is not pixels')
        off+=n+12
        if last==b'IEND': break
    if last!=b'IEND' or off!=len(raw): raise Refused('picture.png is cut short or has something after its end')
def work(argv):
    """the obs-2 protocol: [--backend NAME] picture.png seen.json, in a folder that holds picture.png and nothing else"""
    backend='none'; argv=list(argv)
    if argv[:1]==['--backend'] and len(argv)>=2: backend=argv[1]; argv=argv[2:]
    if argv!=['picture.png','seen.json']: raise Refused('usage: semantic.py [--backend NAME] picture.png seen.json (exactly these names: nothing else is taken)')
    root=Path.cwd().resolve(); src=root/'picture.png'
    if set(os.listdir(root))!={'picture.png'}: raise Refused('the folder must hold picture.png and nothing else: no guide, list, label or earlier answer')
    fd=os.open(src,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>TOL['max_bytes']: raise Refused('picture.png is not one plain bounded file')
        raw=f.read()
    _bare_png(raw); w,h=struct.unpack_from('>II',raw,16)
    if w*h>TOL['max_pixels']: raise Refused('picture exceeds the safety bound')
    px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    if px is None or px.ndim!=3 or px.shape[:2]!=(h,w): raise Refused('picture.png does not decode to a colour picture')
    answer,masks=observe(request(px),backend)
    if set(os.listdir(root))!={'picture.png'} or sha(_SELF.read_bytes())!=_SELF_SHA: raise Refused('the folder or this program changed while it looked')
    fd,tmp=tempfile.mkstemp(prefix='.seen-',dir=root)
    try:
        with os.fdopen(fd,'wb') as f: f.write(canon(to_obs2(answer,masks))); f.flush(); os.fsync(f.fileno())
        os.link(tmp,root/'seen.json')
    finally: os.unlink(tmp)
def main(argv=None):
    try: work(sys.argv[1:] if argv is None else argv); return 0             # 0 = it ran. It is not a verdict on the picture
    except (Refused,ValueError,OSError,cv2.error) as x: print(f'semantic observer refused: {x}',file=sys.stderr); return 2

# ================================================================ launcher side: scope, findings, binder
def _rate(x):
    """24, [24000, 1001] or '24000/1001' -> the text studio/observer.py writes in a receipt"""
    if type(x) is str and RATE.match(x): return str(Fraction(x))
    if type(x) is int and x>0: return str(Fraction(x))
    if type(x) in (list,tuple) and len(x)==2 and all(type(v) is int and v>0 for v in x): return str(Fraction(*x))
    raise Refused(f'the rate {x!r} is not an exact positive fraction')
def check_scope(s,size=False):
    """exactly what an observation is about -> the same, in one spelling"""
    _keys(s,SCOPE+(('width','height') if size else ()),'scope',() if size else ('width','height'))
    if not all(type(s[k]) is str and HEX.match(s[k]) for k in SCOPE[:2]): raise Refused('scope: the picture and its decoded pixels are named by sha256')
    out=dict(picture_sha256=s['picture_sha256'],pixels_sha256=s['pixels_sha256'],shot=_text(s['shot'],'scope shot',128),frame=_int(s['frame'],'scope frame',0,2**62),i=_int(s['i'],'scope i',0,2**62),fps=_rate(s['fps']))
    if 'width' in s: out.update(width=_int(s['width'],'scope width',1,65535),height=_int(s['height'],'scope height',1,65535))
    return out
def scope(picture,pixels,shot,frame,i,fps):
    """by the launcher, from the bytes of the picture file and the array it decoded them to itself"""
    if type(picture) is not bytes or type(pixels) is not np.ndarray or pixels.ndim!=3: raise Refused('scope is made from the bytes of the file and its decoded pixels')
    return check_scope(dict(picture_sha256=sha(picture),pixels_sha256=sha(np.ascontiguousarray(pixels).tobytes(order='C')),shot=shot,frame=frame,i=i,fps=fps,width=int(pixels.shape[1]),height=int(pixels.shape[0])),True)
def scope_of_receipt(r):
    """the scope an obs-2 receipt (observation-2) was made under. Whether the receipt is believed is studio/observer.py trusted(), not this."""
    if type(r) is not dict or r.get('format')!='observation-2' or type(r.get('clock')) is not dict: raise Refused('no obs-2 receipt')
    c=r['clock']; return check_scope(dict(picture_sha256=r.get('picture'),pixels_sha256=r.get('pixels'),shot=c.get('shot'),frame=c.get('frame'),i=c.get('i'),fps=c.get('fps')))
def unit_id(s): return f"{s['shot']}:{s['frame']}:{s['i']}@{s['fps']}"

def finding(rule,verdict,observed,expected,*,entity,units,required=None,unit,kind,scope,artifact=('','',''),fault='',source='',**more):
    """one line of evidence in the shape of gates/rendered.py finding(), scoped to one picture at one moment and rate. A PASS is refused here unless the
    evidence is measured or reviewed and the units judged are exactly, and not emptily, the units required."""
    done=set(units); need=done if required is None else set(required); short=sorted(need-done); extra=sorted(done-need)
    if verdict=='PASS' and (kind not in ('measured','reviewed') or not need or short or extra):
        verdict='NEEDS REVIEW'; observed=f'{observed} (not enough for a pass: evidence is {kind}, {len(short)} of {len(need)} not judged, {len(extra)} not asked for)'
    if verdict not in ('PASS','FAIL','NEEDS REVIEW'): raise Refused(f'{verdict!r} is not a verdict of this check')
    uid=unit_id(scope)+(f'/{fault}' if fault else ''); S={k:scope[k] for k in SCOPE}
    return dict(rule=rule,verdict=verdict,shot=scope['shot'],frames=[scope['frame'],scope['frame']],expected=expected,observed=f'{entity}: {observed}'[:400],unit_id=uid,entity=entity,
        key='|'.join(map(str,(rule,entity,uid,artifact[0],artifact[1],artifact[2],scope['picture_sha256'],scope['pixels_sha256'],VERSION))),
        units=sorted(done),missing_units=short,unit=unit,rate=scope['fps'],clock=dict(shot=scope['shot'],frame=scope['frame'],i=scope['i'],fps=scope['fps']),scope=S,fault=fault,
        pictures={u:scope['picture_sha256'] for u in sorted(need)},
        evidence=dict(kind=kind,artifact=artifact[0],sha256=scope['picture_sha256'],pixels_sha256=scope['pixels_sha256'],version=artifact[1],fingerprint=artifact[2],
            checker='observer/semantic.py',checker_version=VERSION,checker_sha256=_SELF_SHA,source=source),**more)
def holds_for(f,s):
    """is this finding about exactly this picture, these pixels, this shot, frame, sample and rate? Anything else, and it is evidence of nothing here."""
    try: S=check_scope(s); return type(f) is dict and f.get('scope')=={k:S[k] for k in SCOPE} and f['evidence']['sha256']==S['picture_sha256'] and f['evidence']['pixels_sha256']==S['pixels_sha256'] and f['unit_id'].split('/')[0]==unit_id(S)
    except (Refused,KeyError,TypeError,AttributeError): return False

def check_owed(owed,S):
    """the units the launcher is owed, derived by it from plan and camera: [{id, question, place:{box}, state}]"""
    if type(owed) is not list or not owed: raise Refused('the caller did not say which units it is owed: nothing can be judged, and nothing passes')
    for u in owed:
        _keys(u,('id','question','place','state'),'owed unit'); _text(u['id'],'owed id',128); _keys(u['place'],('box',),'owed place'); _box(u['place']['box'],S['width'],S['height'],f"place of {u['id']}")
        if u['question'] not in QUESTIONS or u['state'] not in STATES: raise Refused(f"{u['id']}: unknown question or state")
    if len({u['id'] for u in owed})!=len(owed): raise Refused('an owed unit is listed twice')
    return owed

def _judge_answer(answer,masks,owed,S,observed):
    """SEM-02 -> (fault, why), ('', '') when the answer is well formed and is about exactly this picture at exactly this moment and rate"""
    try: w,h,_=validate_answer(answer,masks if masks is not None else {})
    except (Refused,TypeError,ValueError,KeyError,AttributeError,cv2.error) as x: return 'invalid-answer',f'the answer is refused ({x})'
    try: O=check_scope(observed)
    except (Refused,TypeError,KeyError) as x: return 'no-observation-scope',f'nothing says which picture and moment the answer was given for ({x})'
    other=[k for k in SCOPE if O[k]!=S[k]]
    if other: return ('other-picture' if set(other)&set(SCOPE[:2]) else 'other-moment'),f"the answer was given for another {', '.join(other)}: it is evidence of nothing here"
    if answer['pixels']['sha256']!=S['pixels_sha256']: return 'other-pixels','the observer says it was shown other pixels than the ones judged here'
    if (w,h)!=(S['width'],S['height']): return 'other-size',f"the observer was shown {w} x {h}; the picture is {S['width']} x {S['height']}"
    told=sorted({c['label'] for c in answer['claims']}&{u['id'] for u in owed})
    if told: return 'label-is-owed-id',f"the observer answered in the launcher's own ids ({', '.join(told[:4])}): it was told them, or its labels are not opaque"
    return '',''

def _candidates(u,answer,tol):
    """claims that answer the unit's question and lie on its place, best first: [(overlap, label)]"""
    b=u['place']['box']; return sorted(((iou(c['region']['box'],b),c['label']) for c in answer['claims'] if c['basis']['question']==u['question'] and _meet(c['region']['box'],b)),key=lambda t:(-t[0],t[1]))

def _judge_unit(u,answer,shared,accept,tol):
    """SEM-01 -> (verdict, fault, text, label of the claim it rests on or None). PASS only on a measured, confident claim that covers the place and
    belongs to this unit alone. No answer, doubt or no support is NEEDS REVIEW, and evidence against the unit is FAIL."""
    q=u['question']; b=u['place']['box']; C=answer['coverage']; by={c['label']:c for c in answer['claims']}; R='NEEDS REVIEW'
    if u['state']!='visible': return R,'not-visible',f"it is expected to be {u['state']}: what cannot be seen is not measured; a person has to look",None
    no=next((x['reason'] for x in answer['unsupported'] if x['question']==q),None)
    if no is not None: return 'NEEDS REVIEW','unsupported',f'the observer cannot answer {q} at all ({no}): a person has to look',None
    if q not in accept: return R,'unsupported',f'no kind of evidence is accepted for {q} yet: a person has to look',None
    doubt=[t for t in answer['cannot_tell'] if t['about']=='picture' or (type(t['about']) is list and _meet(t['about'],b))]
    if doubt: return R,'cannot-tell',f"the observer could not tell ({doubt[0]['reason']}: {doubt[0]['detail']})",None
    if not _within(b,C['examined']): return R,'not-examined','its place lies outside the pixels the observer examined',None
    if any(_meet(x,b) for x in C['unassigned']): return R,'unassigned-paint','there is paint on its place that the observer put in no claim',None
    cand=_candidates(u,answer,tol); g=C['background']
    if not cand:
        if g is not None and g['basis']['kind'] in accept[q] and g['confidence']>=tol['confidence']: return 'FAIL','nothing-drawn','the observer examined its place and found nothing drawn there',None
        return 'NEEDS REVIEW','unanswered','the observer makes no claim on its place and no statement that it is empty',None
    if len([1 for v,_ in cand if v>=tol['iou_review']])>1: return R,'ambiguous',f"{len(cand)} claims lie on its place ({', '.join(l for _,l in cand[:4])}): which is the unit cannot be told",None
    v,l=cand[0]; c=by[l]
    if any(t['about']==l for t in answer['cannot_tell']): return R,'cannot-tell',f'the observer is not sure of {l}',l
    if c['basis']['kind'] not in accept[q]: return R,'basis',f"{l} rests on {c['basis']['kind']}, which is not accepted as a measurement of {q}",l
    if c['confidence']<tol['confidence']: return R,'low-confidence',f"{l} has confidence {c['confidence']:.2f}, under {tol['confidence']}",l
    if l in shared: return R,'shared-claim',f'{l} lies on the place of more than one owed unit: one region cannot be evidence of two',l
    if v>=tol['iou_pass']: return 'PASS','',f"{l} covers its place (overlap {v:.2f}, confidence {c['confidence']:.2f}, {c['basis']['kind']})",l
    if v>=tol['iou_review']: return R,'extent',f"{l} lies on its place with overlap {v:.2f}, under {tol['iou_pass']}",l
    return 'FAIL','misplaced',f'what is drawn on its place ({l}) has another extent (overlap {v:.2f}): the unit is not where it is expected',l

def _judge_extra(answer,used):
    """SEM-03 -> (verdict, fault, text, extra labels). A claim that no owed unit explains is named, with where it is, and never dropped."""
    labels=[c['label'] for c in answer['claims']]; extra=[l for l in labels if l not in used]
    if not labels: return 'NEEDS REVIEW','no-claims','the observer made no claim, so there was nothing to account for',[]
    if extra: return 'NEEDS REVIEW','extra-claim','not owed: '+'; '.join(f"{c['label']} at {c['region']['box']}" for c in answer['claims'] if c['label'] in extra)[:300],extra
    return 'PASS','',f'all {len(labels)} claims lie on owed units',[]

def bind(answer,masks,owed,scope,observed,*,witnessed=False,why='',artifact=('','',''),accept=None,tol=None):
    """the observer's answer and the independently derived owed units -> findings. A pure function: it reads no file and keeps nothing.
      answer, masks   what the observer gave (observe(), or from_obs2() of a record)
      owed            [{id, question, place:{box:[x0,y0,x1,y1]}, state}] from plan and camera, by the launcher
      scope           scope(...) of the picture being judged, by the launcher
      observed        the scope the answer was given under, from the launcher's own record of the run (scope_of_receipt)
      witnessed       True only when studio/observer.py trusted() believed that run; anything else makes all evidence `proxy`"""
    S=check_scope(scope,True); owed=check_owed(owed,S); accept=ACCEPT if accept is None else accept; tol=TOL if tol is None else tol
    kind='measured' if witnessed is True else 'proxy'; src=('witnessed: ' if witnessed is True else 'not witnessed: ')+str(why or 'the caller gave no reason')
    line=lambda *a,**k:finding(*a,scope=S,artifact=artifact,source=src,**k); ids=[u['id'] for u in owed]
    fault,text=_judge_answer(answer,masks,owed,S,observed)
    if fault:
        F=[line('SEM-02','FAIL',text,'an answer about exactly this picture, moment and rate',entity='answer',units=['answer'],unit='answer',kind=kind,fault=fault)]
        F+=[line('SEM-01','NEEDS REVIEW','there is no answer that may be used for this picture: a person has to look',f"{u['question']} at {u['place']['box']}",entity=u['id'],units=[],required=[u['id']],unit='owed unit',kind='declared',fault='no-usable-answer') for u in owed]
        return F+[line('SEM-03','NEEDS REVIEW','the claims of an answer that may not be used were not accounted for','every claim lies on an owed unit',entity='claims',units=[],required=['claims'],unit='claim',kind='declared',fault='no-usable-answer',extra_units=[])]
    some=bool(answer['claims'])                                       # an answer that claims nothing passes nothing, not even this line
    F=[line('SEM-02','PASS' if some else 'NEEDS REVIEW',f"well formed, {len(answer['claims'])} claims, about these pixels at {unit_id(S)}",'an answer about exactly this picture, moment and rate',entity='answer',units=['answer'] if some else [],required=['answer'],unit='answer',kind=kind,fault='' if some else 'no-claims')]
    best={u['id']:_candidates(u,answer,tol)[:1] for u in owed}; first=[c[0][1] for c in best.values() if c and c[0][0]>=tol['iou_review']]; shared={l for l in first if first.count(l)>1}; used=set()
    for u in owed:
        v,flt,t,l=_judge_unit(u,answer,shared,accept,tol)
        if l is not None and v!='FAIL': used.add(l)
        F.append(line('SEM-01',v,t,f"{u['question']} at {u['place']['box']}",entity=u['id'],units=[u['id']] if v!='NEEDS REVIEW' else [],required=[u['id']],unit='owed unit',kind=kind,fault=flt,claim=l))
    v,flt,t,extra=_judge_extra(answer,used); labels=[c['label'] for c in answer['claims']]
    F.append(line('SEM-03',v,t,'every claim lies on an owed unit',entity='claims',units=labels,required=labels or ['claims'],unit='claim',kind=kind,fault=flt,extra_units=extra))
    if sorted(f['entity'] for f in F if f['rule']=='SEM-01')!=sorted(ids): raise Refused('an owed unit was left without a line')
    return F
def bind_record(record,folder,owed,scope,*,witnessed=False,why='',artifact=('','','')):
    """the same for the `observed` part of a parts-2 record that came through obs-2: its parts are taken apart and its receipt says what it was run on"""
    S=check_scope(scope,True)
    try: answer,masks=from_obs2(record.get('parts'),folder); seen=scope_of_receipt(record.get('receipt'))
    except (Refused,OSError,AttributeError,TypeError,KeyError,ValueError) as x: return bind(None,None,owed,S,None,witnessed=False,why=f'the record cannot be read ({x})',artifact=artifact)
    return bind(answer,masks,owed,S,seen,witnessed=witnessed,why=why,artifact=artifact)

def _rule(id,purpose,applies_to,unit,tol,checker,controls,faults):
    return dict(id=id,family='picture',purpose=purpose,applies_to=applies_to,inputs=['semantic-answer-1','owed units from plan and camera','scope of the picture'],unit=unit,
        tolerance={k:TOL[k] for k in tol} or 'exact',tolerance_source='engineering choice; not calibrated on real footage',department='compositing',severity='block',
        controls=['d4:'+c for c in controls],faults=['d4:'+f for f in faults],checker='observer/semantic.py:'+checker)
REGISTRY=[
 _rule('SEM-01','an owed unit passes only on witnessed measured evidence that covers its place; doubt is NEEDS REVIEW and evidence against it FAIL',['body-part','finger','frame'],'owed units of a frame',['confidence','iou_pass','iou_review'],'_judge_unit',
    ['D4-OK-PASS','D4-OK-NONE','D4-OK-UNWITNESSED','D4-OK-HIDDEN','D4-OK-OBS2'],['D4-F-EMPTY','D4-F-UNSUPPORTED','D4-F-LOW-CONFIDENCE','D4-F-CONTRADICTED','D4-F-AMBIGUOUS','D4-F-NOT-EXAMINED','D4-F-WITNESS']),
 _rule('SEM-02','an answer is well formed and is about exactly this picture, these pixels, this shot, frame, sample and rate',['frame'],'answers',[],'_judge_answer',
    ['D4-OK-PASS','D4-OK-OBS2'],['D4-F-OTHER-PICTURE','D4-F-OTHER-RATE','D4-F-MASK-OUTSIDE','D4-F-NUMBERS','D4-F-DUPLICATE','D4-F-EDITED-RECORD']),
 _rule('SEM-03','every claim of the observer is accounted for; one that is not owed is recorded as extra',['body-part','frame'],'claims of a frame',['iou_review'],'_judge_extra',['D4-OK-PASS'],['D4-F-EXTRA']),
 _rule('SEM-04','an observer is handed decoded pixels and nothing else',['studio'],'requests',[],'only_pixels',['D4-OK-PIXEL'],['D4-F-HANDED-IDS']),
 _rule('SEM-05','a backend that is not enrolled does not answer',['studio'],'backends',[],'_stub',['D4-OK-NONE'],['D4-F-NOT-ENROLLED']),
]
if __name__=='__main__': raise SystemExit(main())
