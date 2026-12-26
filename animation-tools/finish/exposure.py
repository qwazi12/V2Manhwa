"""EXPOSURE SHEET CHECKER. The film is finished at 24 frames a second with a drawing cadence that changes with the kind of movement.
An exposure sheet says, for one shot, which drawing is on screen on which frame of every layer. This tool holds a sheet to the owner's
cadence table and to the files it names. Findings {rule, verdict, shot, frames, expected, observed}. Rules version: see RULES.
EXP-01 well formed       the sheet can be read, runs at 24 frames a second, uses known layer kinds and motion classes, repeats no id
EXP-02 coverage          every frame of every layer shows exactly one drawing, and the shot is as long as the plan says
EXP-03 cadence           inside every motion span no drawing is held longer than its class allows; a hold is declared with a reason
EXP-04 genuine drawings  two neighbouring exposures with different ids are different pictures, not one picture under two names
EXP-05 files             every drawing file is there, is a PNG that decodes, has the declared size and the declared sha256
EXP-06 origin            every drawing on a character layer names the design set and the movement data it was drawn from
Missing or uncertain evidence is never a PASS. The format (exposure-1), the settings and the choices made are in finish/README.md.
python3 finish/exposure.py SHEET.json [PLAN.py]      exit 0 PASS, 1 FAIL, 3 NEEDS REVIEW, 2 wrong use
python3 finish/exposure.py cadence SHEET.json        drawings a second and longest hold, layer by layer"""
import sys,json,hashlib,posixpath,importlib.util
from pathlib import Path
import numpy as np,cv2

RULES='exp-2'
FORMAT='exposure-1'
FPS=24
MAX_FRAMES=14400                # ten minutes: longer than any one shot, small enough to judge frame by frame
KINDS=('background','character','effects','camera')
# the owner's cadence table: class -> (fewest drawings a second, longest hold in frames). The hold follows from the rate: 24 / rate.
CADENCE={'dialogue':(8,3),      # quiet dialogue or subtle acting: 8 to 12 a second
         'walk':(12,2),         # walking and ordinary movement: 12
         'run':(12,2),          # running and complex interactions: 12 to 24
         'action':(24,1),       # fast action, impacts and intricate movements: 24
         'camera':(24,1),       # camera motion updates at 24
         'effects':(24,1)}      # continuous effects update at 24
RESTING=('hold','still')        # hold: a deliberate hold, declared with a reason, for a person to judge. still: nothing on this layer is moving
MOTIONS=tuple(CADENCE)+RESTING
# which classes a layer of each kind may use. A character that does not move is a hold and says why; only a layer that carries no acting may be still.
ALLOWED={'background':('still','hold'),'character':('dialogue','walk','run','action','hold'),'effects':('effects','still','hold'),'camera':('camera','still','hold')}
NEAR_LEVEL=2                    # two neighbouring drawings where no channel of any pixel differs by more than this are a near copy (NEEDS REVIEW)
NEAR_PIXELS=4                   # ... and so are two that differ in fewer pixels than this
PNG=b'\x89PNG\r\n\x1a\n'

class Malformed(ValueError): pass
class Unreadable(ValueError): pass

def rec(rule,verdict,shot,frames,expected,observed): return dict(rule=rule,verdict=verdict,shot=shot,frames=frames,expected=expected,observed=observed)
def verdict(F):
    """one verdict for a list of findings. No findings at all is not a pass."""
    return 'FAIL' if any(f['verdict']=='FAIL' for f in F) else 'NEEDS REVIEW' if (not F or any(f['verdict']!='PASS' for f in F)) else 'PASS'
def isint(x): return isinstance(x,int) and not isinstance(x,bool)
def ishash(x): return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def sha256(raw): return hashlib.sha256(raw).hexdigest()
def some(names,n=6): names=list(names); return ', '.join(map(str,names[:n]))+(f' and {len(names)-n} more' if len(names)>n else '')
def span(a,b): return f'frame {a}' if a==b else f'frames {a} to {b}'

def parse_json(text):
    """JSON in which no name is written twice in one block and every number is a real number"""
    def pairs(P):
        d={}
        for k,v in P:
            if k in d: raise Malformed(f'the name "{k}" is written twice in one block')
            d[k]=v
        return d
    def const(c): raise Malformed(f'{c} is not a number')
    try: return json.loads(text,object_pairs_hook=pairs,parse_constant=const)
    except json.JSONDecodeError as x: raise Malformed(f'it is not valid JSON (line {x.lineno})')
def read_json(path):
    try: raw=Path(path).read_bytes()
    except OSError: raise Malformed('the file is missing or cannot be opened')
    try: return parse_json(raw.decode('utf-8'))
    except UnicodeDecodeError: raise Malformed('it is not text')
def inside(rel):
    """a relative path, tidied, or None when it is absolute, empty or leaves its folder"""
    if not isinstance(rel,str) or not rel.strip() or '\\' in rel or rel.startswith('/'): return None
    p=posixpath.normpath(rel)
    return None if p=='.' or p=='..' or p.startswith('../') else p
def read_picture(path):
    """-> (pixels as uint8 BGRA, whether the file has an alpha channel, sha256 of the file). Only 8 bit PNG is accepted:
    it is lossless and decodes to the same pixels everywhere. Raises Unreadable with the reason in plain words."""
    try: raw=Path(path).read_bytes()
    except OSError: raise Unreadable('the file is missing or cannot be opened')
    if raw[:8]!=PNG: raise Unreadable('the file is not a PNG picture')
    log=getattr(getattr(cv2,'utils',None),'logging',None); was=log.getLogLevel() if log else None
    if log: log.setLogLevel(log.LOG_LEVEL_SILENT)                  # a broken file becomes a finding in plain words, not the decoder's own messages
    try: a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    except cv2.error: a=None
    finally:
        if log: log.setLogLevel(was)
    if a is None: raise Unreadable('the file does not decode as a picture')
    if a.dtype!=np.uint8: raise Unreadable('the picture is not 8 bits a channel')
    if a.ndim==2: return cv2.cvtColor(a,cv2.COLOR_GRAY2BGRA),False,sha256(raw)
    if a.shape[2]==3: return cv2.cvtColor(a,cv2.COLOR_BGR2BGRA),False,sha256(raw)
    if a.shape[2]==4: return a,True,sha256(raw)
    raise Unreadable('the picture has an unknown number of channels')
def visible(a):
    """the picture as it can be seen: colour hidden under fully transparent pixels does not count"""
    v=a.copy(); v[a[...,3]==0]=0; return v

def problems(sheet):
    """EXP-01: everything wrong with the form of a sheet, in plain words. An empty list means the other rules can be judged."""
    P=[]
    if not isinstance(sheet,dict): return ['the sheet is not a block of named values']
    if sheet.get('format')!=FORMAT: P.append(f'the format is {sheet.get("format")!r}, not {FORMAT!r}')
    if not isinstance(sheet.get('shot'),str) or not sheet['shot'].strip(): P.append('the shot id is missing')
    if not isint(sheet.get('fps')) or sheet['fps']!=FPS: P.append(f'fps is {sheet.get("fps")!r}; finished film is always {FPS}')
    if not isint(sheet.get('frames')) or not 1<=sheet['frames']<=MAX_FRAMES: P.append(f'the frame count is {sheet.get("frames")!r}, not a whole number from 1 to {MAX_FRAMES}')
    D=sheet.get('drawings'); ids=set()
    if not isinstance(D,list): P.append('the drawings table is missing or is not a list'); D=[]
    for k,d in enumerate(D):
        if not isinstance(d,dict) or not isinstance(d.get('id'),str) or not d['id'].strip(): P.append(f'drawing number {k+1} in the table has no id'); continue
        i=d['id']
        if i in ids: P.append(f'the drawing id {i} is used twice')
        ids.add(i)
        if not isinstance(d.get('file'),str) or not d['file'].strip(): P.append(f'drawing {i} names no file')
        if not ishash(d.get('sha256')): P.append(f'drawing {i} has no sha256 of 64 small hex letters')
        z=d.get('size')
        if not (isinstance(z,list) and len(z)==2 and all(isint(v) and v>0 for v in z)): P.append(f'drawing {i} has no size written as [width, height] in pixels')
    L=sheet.get('layers'); names=set()
    if not isinstance(L,list) or not L: P.append('there are no layers'); L=[]
    for k,l in enumerate(L):
        if not isinstance(l,dict) or not isinstance(l.get('name'),str) or not l['name'].strip(): P.append(f'layer number {k+1} from the bottom has no name'); continue
        n=l['name']
        if n in names: P.append(f'the layer name {n} is used twice')
        names.add(n); kind=l.get('kind')
        if kind not in KINDS: P.append(f'layer {n} has the kind {kind!r}; known kinds are {", ".join(KINDS)}')
        M=l.get('motion')
        if not isinstance(M,list) or not M: P.append(f'layer {n} has no motion spans'); M=[]
        for m in M:
            if not isinstance(m,dict) or not isint(m.get('first')) or not isint(m.get('last')) or m['first']>m['last']: P.append(f'layer {n} has a motion span without whole first and last frames in order'); continue
            if m.get('motion') not in MOTIONS: P.append(f'layer {n}, {span(m["first"],m["last"])}: the motion class {m.get("motion")!r} is not one of {", ".join(MOTIONS)}')
            elif kind in KINDS and m['motion'] not in ALLOWED[kind]: P.append(f'layer {n}, {span(m["first"],m["last"])}: a {kind} layer cannot be classed {m["motion"]}; it may be {", ".join(ALLOWED[kind])}'+('. A character that is not moving is a hold, declared with a reason' if kind=='character' and m['motion']=='still' else ''))
        X=l.get('exposures')
        if not isinstance(X,list) or not X: P.append(f'layer {n} has no exposures'); X=[]
        for x in X:
            if not isinstance(x,dict) or not isint(x.get('first')) or not isint(x.get('last')) or x['first']>x['last']: P.append(f'layer {n} has an exposure without whole first and last frames in order'); continue
            if not isinstance(x.get('drawing'),str) or x['drawing'] not in ids: P.append(f'layer {n}, {span(x["first"],x["last"])}: the drawing {x.get("drawing")!r} is not in the drawings table')
    return P

def per_frame(spans,frames,value):
    """how a list of {first,last} spans lies over frames 0..frames-1 -> (how many spans hold each frame, the value of the last one that does, spans that reach outside)"""
    count=[0]*frames; what=[None]*frames; out=[]
    for k,s in enumerate(spans):
        if s['first']<0 or s['last']>=frames: out.append(s)
        for n in range(max(s['first'],0),min(s['last'],frames-1)+1): count[n]+=1; what[n]=value(k,s)
    return count,what,out
def stretches(flags):
    """[first,last] of every unbroken run of true values"""
    R=[]
    for n,f in enumerate(flags):
        if f and R and R[-1][1]==n-1: R[-1][1]=n
        elif f: R.append([n,n])
    return R
def said(R): return ', '.join(span(a,b) for a,b in R[:6])+(f' and {len(R)-6} more places' if len(R)>6 else '')
def layout(layer,frames):
    """per frame: the drawing shown (None unless exactly one is), the index of its motion span (None unless exactly one holds it)"""
    c,d,_=per_frame(layer['exposures'],frames,lambda k,s:s['drawing']); m,w,_=per_frame(layer['motion'],frames,lambda k,s:k)
    return [x if n==1 else None for n,x in zip(c,d)],[x if n==1 else None for n,x in zip(m,w)]
def moving(layer,M,n): return M[n] is not None and layer['motion'][M[n]]['motion'] not in RESTING
def holds(layer,frames):
    """every unbroken run of one drawing over frames that are in motion: [first,last,drawing]. A hold that runs across the line between
    two motion spans is one hold; frames inside a declared hold or a still span are not counted."""
    D,M=layout(layer,frames); H=[]
    for n in range(frames):
        if D[n] is None or not moving(layer,M,n): continue
        if H and H[-1][1]==n-1 and H[-1][2]==D[n]: H[-1][1]=n
        else: H.append([n,n,D[n]])
    return H

def cadence(sheet):
    """for reports -> {layer name: [one entry per motion span]}. Entry: first, last, motion, frames, drawings (how many times the picture
    changes, counting the first), per_second (drawings a second), longest_hold (frames, inside the span), judged_hold (the longest hold
    touching the span, measured whole even where it runs on into the next motion span; None for a hold or a still span), reason."""
    if not isinstance(sheet,dict): sheet=read_json(sheet)
    P=problems(sheet)
    if P: raise Malformed('the sheet is malformed: '+P[0])
    out={}
    for l in sheet['layers']:
        N=sheet['frames']; D,M=layout(l,N); H=holds(l,N); rows=[]
        for m in l['motion']:
            a,b=max(m['first'],0),min(m['last'],N-1); runs=[]
            for n in range(a,b+1):
                if runs and D[n] is not None and runs[-1][2]==D[n] and runs[-1][1]==n-1: runs[-1][1]=n
                else: runs.append([n,n,D[n]])
            runs=[r for r in runs if r[2] is not None]; n=max(b-a+1,0); touch=[h for h in H if h[0]<=b and h[1]>=a]
            rows.append(dict(first=m['first'],last=m['last'],motion=m['motion'],frames=n,drawings=len(runs),per_second=round(len(runs)*FPS/n,2) if n else 0.0,
                             longest_hold=max((r[1]-r[0]+1 for r in runs),default=0),judged_hold=None if m['motion'] in RESTING else max((h[1]-h[0]+1 for h in touch),default=0),reason=m.get('reason')))
        out[l['name']]=rows
    return out

def _coverage(sheet,shot,sid):
    N=sheet['frames']; W=[0,N-1]; F=[]; exp=f'every frame from 0 to {N-1} shows exactly one drawing on every layer'
    for l in sheet['layers']:
        c,_,out=per_frame(l['exposures'],N,lambda k,s:s['drawing']); gap=stretches([x==0 for x in c]); over=stretches([x>1 for x in c])
        if gap: F.append(rec('EXP-02','FAIL',sid,[gap[0][0],gap[-1][1]],exp,f'layer {l["name"]}: no drawing on {said(gap)} ({sum(b-a+1 for a,b in gap)} frame(s) empty)'))
        if over: F.append(rec('EXP-02','FAIL',sid,[over[0][0],over[-1][1]],exp,f'layer {l["name"]}: more than one drawing on {said(over)}'))
        if out: F.append(rec('EXP-02','FAIL',sid,[min(s['first'] for s in out),max(s['last'] for s in out)],f'no exposure reaches outside the shot, frames 0 to {N-1}',f'layer {l["name"]}: {len(out)} exposure(s) reach outside, the first is drawing {out[0]["drawing"]} on {span(out[0]["first"],out[0]["last"])}'))
    if shot is None:
        F.append(rec('EXP-02','NEEDS REVIEW',sid,W,'the shot is as long as the plan says',f'the sheet has {N} frames; no plan shot was given, so the length was compared with nothing'))
    elif not isinstance(shot,dict) or shot.get('id')!=sheet['shot']:
        F.append(rec('EXP-02','FAIL',sid,W,f'the sheet and the plan shot are the same shot',f'the sheet is for shot {sheet["shot"]}, {"the plan shot given is "+str(shot["id"]) if isinstance(shot,dict) and shot.get("id") else "the plan has no shot with that id"}'))
    else:
        want=None
        try:
            if 'f' in shot: a,b=shot['f']; want=int(b)-int(a); how=f'the plan gives this shot the frames {a} to {int(b)-1}, {want} frames'
            else: t0,t1=shot['t']; want=int(round((float(t1)-float(t0))*FPS)); how=f'the plan runs the shot from {t0} s to {t1} s, {want} frames at {FPS} a second'
        except (KeyError,TypeError,ValueError): F.append(rec('EXP-02','FAIL',sid,W,'the plan shot gives its times as t=(start, end) in seconds','the plan shot has no usable times'))
        if want is not None and want!=N: F.append(rec('EXP-02','FAIL',sid,W,f'{how}',f'the sheet has {N} frames, {abs(N-want)} {"more" if N>want else "fewer"} than the plan'))
        elif want is not None and not F: F.append(rec('EXP-02','PASS',sid,W,exp+', and the shot is as long as the plan says',f'{len(sheet["layers"])} layers, {N} frames each, no gap and no overlap; {how}'))
    return F

def _cadence(sheet,sid):
    N=sheet['frames']; F=[]; C=cadence(sheet)
    for l in sheet['layers']:
        nm=l['name']; c,_,out=per_frame(l['motion'],N,lambda k,s:k); cx,_,_=per_frame(l['exposures'],N,lambda k,s:1)
        gap=stretches([x==0 for x in c]); over=stretches([x>1 for x in c]); E='every frame of a layer is in exactly one motion span, so its cadence can be judged'
        if gap: F.append(rec('EXP-03','FAIL',sid,[gap[0][0],gap[-1][1]],E,f'layer {nm}: no motion class on {said(gap)}'))
        if over: F.append(rec('EXP-03','FAIL',sid,[over[0][0],over[-1][1]],E,f'layer {nm}: more than one motion class on {said(over)}'))
        if out: F.append(rec('EXP-03','FAIL',sid,[min(s['first'] for s in out),max(s['last'] for s in out)],f'no motion span reaches outside the shot, frames 0 to {N-1}',f'layer {nm}: {len(out)} motion span(s) reach outside, the first is {span(out[0]["first"],out[0]["last"])}'))
        if any(x!=1 for x in cx): F.append(rec('EXP-03','NEEDS REVIEW',sid,[0,N-1],'the cadence of every layer is judged',f'layer {nm}: not judged, because not every frame shows exactly one drawing (see EXP-02)')); continue
        H=holds(l,N); rows=C[nm]
        for m,row in zip(l['motion'],rows):
            a,b=m['first'],m['last']; cls=m['motion']; fr=[a,b]; seen=f'layer {nm}, {span(a,b)}, {cls}: {row["drawings"]} drawing(s) in {row["frames"]} frames, {row["per_second"]:g} a second, longest hold {row["longest_hold"]} frame(s)'
            if cls=='still': continue
            if cls=='hold':
                why=m.get('reason')
                if not isinstance(why,str) or not why.strip(): F.append(rec('EXP-03','FAIL',sid,fr,'a deliberate hold is declared with a reason',seen+'; the hold gives no reason'))
                else: F.append(rec('EXP-03','NEEDS REVIEW',sid,fr,'a deliberate hold is allowed only when a person agrees with its reason',seen+f'; reason given: {why.strip()}'))
                continue
            rate,limit=CADENCE[cls]; long=[h for h in H if h[0]<=b and h[1]>=a and h[1]-h[0]+1>limit]
            if long:
                w=max(long,key=lambda h:h[1]-h[0]); F.append(rec('EXP-03','FAIL',sid,fr,f'{cls}: at least {rate} drawings a second, so no drawing stays longer than {limit} frame(s)',
                    seen+f'; {len(long)} hold(s) are too long, the longest is drawing {w[2]} on {span(w[0],w[1])} ({w[1]-w[0]+1} frames'+(', counted across the line between two motion spans)' if w[0]<a or w[1]>b else ')')))
    if not F: F.append(rec('EXP-03','PASS',sid,[0,N-1],'no drawing is held longer than its motion class allows','; '.join(f'{nm}: '+', '.join(f'{r["motion"]}, {r["drawings"]} drawing(s)' if r['motion'] in RESTING else f'{r["motion"]} {r["per_second"]:g} a second (longest hold {r["longest_hold"]})' for r in rows) for nm,rows in C.items())[:600]))
    return F

def _files(sheet,base,sid):
    """EXP-05 -> (findings, what was found per drawing id: dict(sha, digest of the visible pixels) or None when the file could not be used)"""
    N=sheet['frames']; F=[]; found={}; used={}
    for l in sheet['layers']:
        for x in l['exposures']: u=used.setdefault(x['drawing'],[x['first'],x['last']]); u[0]=min(u[0],x['first']); u[1]=max(u[1],x['last'])
    E='every drawing file is there, is a PNG that decodes, has the declared size and the declared sha256'
    for d in sheet['drawings']:
        i=d['id']; fr=used.get(i,[0,N-1]); found[i]=None; p=inside(d['file'])
        if p is None: F.append(rec('EXP-05','FAIL',sid,fr,'a drawing file is named by a path inside the folder of the sheet',f'drawing {i}: the path {d["file"]} is absolute or leaves the folder')); continue
        try: a,_,got=read_picture(Path(base)/p)
        except Unreadable as x: F.append(rec('EXP-05','FAIL',sid,fr,E,f'drawing {i}, {p}: {x}')); continue
        bad=[]
        if got!=d['sha256']: bad.append(f'its sha256 starts {got[:12]}, the sheet says {d["sha256"][:12]}: the file is not the one the sheet was written for')
        if [a.shape[1],a.shape[0]]!=d['size']: bad.append(f'it is {a.shape[1]} by {a.shape[0]} pixels, the sheet says {d["size"][0]} by {d["size"][1]}')
        if bad: F.append(rec('EXP-05','FAIL',sid,fr,E,f'drawing {i}, {p}: '+'; '.join(bad))); continue
        found[i]=dict(sha=got,digest=sha256(visible(a).tobytes()+str(a.shape).encode()),path=p)
    idle=[d['id'] for d in sheet['drawings'] if d['id'] not in used]
    if idle: F.append(rec('EXP-05','NEEDS REVIEW',sid,[0,N-1],'every drawing in the table is shown on some frame',f'{len(idle)} drawing(s) are listed but never exposed: {some(idle)}'))
    if not F: F.append(rec('EXP-05','PASS',sid,[0,N-1],E,f'{len(sheet["drawings"])} drawing files read and decoded; every size and sha256 as declared; all are exposed'))
    return F,found

def _genuine(sheet,base,found,sid):
    N=sheet['frames']; F=[]; T={d['id']:d for d in sheet['drawings']}; pairs=0; keep={}
    def pix(i):
        if i not in keep:
            if len(keep)>=2: keep.pop(next(iter(keep)))
            keep[i]=visible(read_picture(Path(base)/found[i]['path'])[0])
        return keep[i]
    E='two neighbouring exposures with different ids are different pictures'
    for l in sheet['layers']:
        X=sorted(l['exposures'],key=lambda x:(x['first'],x['last'])); done=set()
        for x,y in zip(X,X[1:]):
            a,b=x['drawing'],y['drawing']
            if a==b or frozenset((a,b)) in done: continue
            done.add(frozenset((a,b))); pairs+=1; fr=[x['first'],y['last']]; who=f'layer {l["name"]}, drawings {a} and {b} next to each other from frame {x["first"]}'; why=None
            if inside(T[a]['file']) is not None and inside(T[a]['file'])==inside(T[b]['file']): why='both ids name the same file'
            elif T[a]['sha256']==T[b]['sha256']: why='the two files are the same, byte for byte (one sha256): one file under two names'
            elif found[a] is None or found[b] is None: F.append(rec('EXP-04','NEEDS REVIEW',sid,fr,E,who+': could not be compared, because a file could not be used (see EXP-05)')); continue
            elif found[a]['digest']==found[b]['digest']: why='the two files decode to exactly the same picture'
            if why: F.append(rec('EXP-04','FAIL',sid,fr,E+': one drawing counted twice is not two drawings',who+': '+why)); continue
            try: p,q=pix(a),pix(b)
            except Unreadable: F.append(rec('EXP-04','NEEDS REVIEW',sid,fr,E,who+': could not be compared, because a file changed while it was being read')); continue
            if p.shape!=q.shape: continue
            diff=np.abs(p.astype(np.int16)-q.astype(np.int16)).max(axis=2); n=int((diff>0).sum()); top=int(diff.max())
            if top<=NEAR_LEVEL or n<NEAR_PIXELS: F.append(rec('EXP-04','NEEDS REVIEW',sid,fr,E+f'; a pair that differs in fewer than {NEAR_PIXELS} pixels, or by no more than {NEAR_LEVEL} of 255 anywhere, is looked at by a person',who+f': {n} of {p.shape[0]*p.shape[1]} pixels differ, by at most {top} of 255: almost one picture'))
    if not F: F.append(rec('EXP-04','PASS',sid,[0,N-1],E,f'{pairs} pair(s) of neighbouring drawings compared by file and by decoded picture; every pair differs'))
    return F

def _origin(sheet,sid,records):
    N=sheet['frames']; F=[]; T={d['id']:d for d in sheet['drawings']}; count=0
    E='every drawing on a character layer names its parents: the design set and the movement data it was drawn from, each with an id and a sha256'
    for l in sheet['layers']:
        if l['kind']!='character': continue
        absent=[]; fr={}
        for x in l['exposures']: u=fr.setdefault(x['drawing'],[x['first'],x['last']]); u[0]=min(u[0],x['first']); u[1]=max(u[1],x['last'])
        for i in fr:
            count+=1; d=T[i]
            if 'parents' not in d: absent.append(i); continue
            p=d['parents']; bad=[]
            if not isinstance(p,dict) or not p: bad.append('the parents entry is empty')
            else:
                for k in ('design','movement'):
                    q=p.get(k)
                    if not isinstance(q,dict) or not isinstance(q.get('id'),str) or not q['id'].strip(): bad.append(f'no {k} id')
                    elif not ishash(q.get('sha256')): bad.append(f'the {k} parent {q["id"]} has no sha256 of 64 small hex letters')
                    elif records is not None and q['id'] not in records: bad.append(f'the {k} parent {q["id"]} is not among the records given')
                    elif records is not None and records[q['id']]!=q['sha256']: bad.append(f'the {k} parent {q["id"]} is on record with a different sha256 ({str(records[q["id"]])[:12]}, the drawing says {q["sha256"][:12]})')
            if bad: F.append(rec('EXP-06','FAIL',sid,fr[i],E,f'layer {l["name"]}, drawing {i}: '+'; '.join(bad)))
        if absent: F.append(rec('EXP-06','NEEDS REVIEW',sid,[min(fr[i][0] for i in absent),max(fr[i][1] for i in absent)],E+'. A drawing with no stated origin cannot pass',f'layer {l["name"]}: {len(absent)} of {len(fr)} drawing(s) name no parents: {some(absent)}'))
    if not F and count and records is None: F.append(rec('EXP-06','NEEDS REVIEW',sid,[0,N-1],E+'. Named parents that were compared with no record are not verified',f'{count} character drawing(s) name a design set and movement data, but no record of those was given to compare them with: nothing was verified'))      # 26 Dec (Dot): this was a PASS on names nobody had checked
    if not F: F.append(rec('EXP-06','PASS',sid,[0,N-1],E,(f'{count} character drawing(s), each names a design set and movement data with a sha256' if count else 'the sheet has no character layer, so there is nothing to name')+('; each was found among the records given, with the same sha256' if records is not None and count else '; the names are well formed, the parent files themselves were not given to compare' if count else '')))
    return F

def check(sheet_path,shot=None,records=None):
    """Judge one exposure sheet -> findings. shot: the plan's shot dict (id, t=(start,end) in seconds; a stated frame range f=(first,end)
    is used in place of the times when the plan carries one). Without it the length of the shot is compared with nothing and EXP-02 is
    NEEDS REVIEW. records: {parent id: sha256} of the design sets and movement data on record; a parent a drawing names must be among
    them with the same sha256 (not among them, or a different sha256: FAIL). With no records given the named parents are unverified and
    EXP-06 is NEEDS REVIEW, never PASS."""
    base=Path(sheet_path).parent; sid=shot.get('id','?') if isinstance(shot,dict) else '?'
    try: sheet=read_json(sheet_path)
    except Malformed as x: return [rec('EXP-01','FAIL',sid,[0,0],'an exposure sheet that can be read',f'the sheet cannot be read: {x}')]
    P=problems(sheet)
    if isinstance(sheet,dict) and isinstance(sheet.get('shot'),str): sid=sheet['shot']
    N=sheet['frames'] if isinstance(sheet,dict) and isint(sheet.get('frames')) and 0<sheet['frames']<=MAX_FRAMES else 1
    E=f'a well formed sheet: format {FORMAT}, {FPS} frames a second, known layer kinds and motion classes, no id used twice'
    if P: return [rec('EXP-01','FAIL',sid,[0,N-1],E,p) for p in P]
    F=[rec('EXP-01','PASS',sid,[0,N-1],E,f'{len(sheet["layers"])} layers, {len(sheet["drawings"])} drawings, {N} frames at {FPS} a second')]
    F+=_coverage(sheet,shot,sid)+_cadence(sheet,sid); G,found=_files(sheet,base,sid)
    return F+_genuine(sheet,base,found,sid)+G+_origin(sheet,sid,records)

def show(F,rules=RULES):
    """print what is not a pass and one verdict line -> exit code"""
    for f in F:
        if f['verdict']!='PASS': print(f['rule'],f['verdict'],f['shot'],f['frames'],'|',f['observed'],'| expected:',f['expected'])
    v=verdict(F); print(f'verdict: {v} ({sum(f["verdict"]=="FAIL" for f in F)} fail, {sum(f["verdict"]=="NEEDS REVIEW" for f in F)} for a person, {sum(f["verdict"]=="PASS" for f in F)} pass; rules {rules})')
    return {'PASS':0,'FAIL':1}.get(v,3)
def plan_shot(plan_path,shot_id):
    """the shot dict with this id from a plan file (a Python file with SHOTS), or a dict without times when the plan has no such shot"""
    p=Path(plan_path).resolve(); sp=importlib.util.spec_from_file_location('plan_'+hashlib.sha1(str(p).encode()).hexdigest()[:8],p); m=importlib.util.module_from_spec(sp); sys.path.insert(0,str(p.parent)); sp.loader.exec_module(m)
    return next((s for s in m.SHOTS if s.get('id')==shot_id),{'id':None})
if __name__=='__main__':
    A=sys.argv[1:]; use='usage: python3 finish/exposure.py SHEET.json [PLAN.py] [--records RECORDS.json]   |   python3 finish/exposure.py cadence SHEET.json'; REC=None
    if '--records' in A:      # {parent id: sha256} of the design sets and movement data on record
        i=A.index('--records')
        try: REC=read_json(A[i+1]); assert isinstance(REC,dict) and all(isinstance(k,str) and isinstance(v,str) for k,v in REC.items())
        except Exception: print(use); print('--records needs a JSON file of {parent id: sha256}'); sys.exit(2)
        A=A[:i]+A[i+2:]
    if len(A)==2 and A[0]=='cadence':
        try: C=cadence(A[1])
        except Malformed as x: print(f'cannot report the cadence: {x}'); sys.exit(1)
        for nm,rows in C.items():
            for r in rows: print(f'{nm:16}{span(r["first"],r["last"]):18}{r["motion"]:10}{r["drawings"]:4} drawings  {r["per_second"]:5g} a second  longest hold {r["longest_hold"]}'+(f'  reason: {r["reason"]}' if r['reason'] else ''))
        sys.exit(0)
    if len(A) not in (1,2) or not Path(A[0]).is_file() or (len(A)==2 and not Path(A[1]).is_file()): print(use); sys.exit(2)
    shot=None
    if len(A)==2:
        try: sid=read_json(A[0]).get('shot')
        except (Malformed,AttributeError): sid=None
        shot=plan_shot(A[1],sid)
    sys.exit(show(check(A[0],shot,REC)))
