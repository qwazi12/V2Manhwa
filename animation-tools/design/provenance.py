"""DESIGN-SET PROVENANCE: are a character's measurements and approval bound to real pictures, and do the pictures hold together?

A model sheet (gates/rigcontract.py, format model-sheet-1) is a list of numbers. This checker ties those numbers to picture files:
which files, with which SHA-256, taken from which region of which source panel; whether the four turnaround views agree with each
other WHEN MEASURED FROM THE PIXELS; whether the sheet's bone lengths follow from the landmarks marked on those views; and whether
an approval still covers exactly the files and data it was given for. It reads files only. It draws nothing and invents no number.

THE DESIGN SET, one JSON file for ONE character or prop, next to its pictures (the pictures are never stored in this repository):
  {"format": "design-set-1", "id": "hero-set", "version": 1, "subject": "hero", "kind": "character" | "prop",
   "level": 1 | 2 | 3,                 1 main, 2 side, 3 background. Recorded only: rules dsn-1 ask the same of every level
   "fixture": true | false,            true = made up, for tests and grey work. Always a draft: it can never pass as the design
   "scale": 1.70,                      a character only: metres per figure height (top of head to sole), the standing height
   "attaches": {"subject": id, "joint": name},        a prop set only: what the prop is held or worn on
   "assets": [
     {"id": "front", "role": "turnaround-front", "file": "front.png", "sha256": "...", "size": [width, height],
      "sources": [{"panel": "panel id", "sha256": "of the panel file", "region": [x, y, w, h]}],      region in panel pixels
      "inferred": true, "reason": "why",        in place of sources, or beside them for the parts the source never shows
      "landmarks": {"head_top": y, "chin": y, "shoulder": y, "hip": y, "knee": y, "sole": y,          a character's turnaround views
                    "ankle": y,                                                                   optional
                    "Lshoulder": [x, y], "Lelbow": [x, y], "Lwrist": [x, y], and the R side},      optional, front view only
      "attaches": {"subject": id, "joint": name}},                                                 a prop asset only
     ...],
   "approval": {"assets": [{"asset": id, "sha256": "..."}], "set_sha256": "...", "by": "role", "at": "time, UTC"}}      optional
Roles: turnaround-front, turnaround-side, turnaround-back, turnaround-threequarter, expression:NAME, prop:NAME.
Landmark heights are pixel rows counted from the top of the image. head_top is the highest row the figure is drawn in and sole the
lowest. A turnaround picture shows one figure alone on a plain background: every mark that is not background counts as the figure.
approval.set_sha256 is digest(set): the SHA-256 of the set's own data without the approval block (python3 design/provenance.py SET.json --digest).

MODEL SHEET DATA gains one field, "parents": [{"asset": id, "sha256": "..."}], naming the turnaround views its numbers were taken from.

RULES (dsn-1). A finding is {rule, verdict, shot, frames, expected, observed}; shot is the asset id or 'all'; frames is [0, 0].
Evidence that is missing or uncertain is never PASS.
  DSN-01  the set file is well formed                                         malformed: FAIL (the other rules are then not run)
  DSN-02  every asset file exists, is a picture, has its declared size and SHA-256        any miss: FAIL
  DSN-03  every asset cites a source panel region, or says it is inferred and why         inferred, or panel not at hand: NEEDS REVIEW
  DSN-04  the set is complete (four views and a neutral expression; a prop: a view and what it attaches to)       incomplete: FAIL
  DSN-05  the turnaround views agree with each other, measured from the pixels            disagreement: FAIL
  DSN-06  the model sheet names these views as parents and its bone lengths follow from their landmarks      otherwise: FAIL
          (metres per pixel is the set's scale over the figure height measured from the pixels; a bone no landmark gives: NEEDS REVIEW)
  DSN-07  the approval covers exactly these files and this data               void: FAIL; none: NEEDS REVIEW; fixture: NEEDS REVIEW

python3 design/provenance.py SET.json [--sheet SHEET.json ...] [--panels DIR] [--tol 0.02]
Prints one line per finding that is not PASS and a last line with the verdict. Exit 0 PASS, 1 FAIL, 3 NEEDS REVIEW, 2 wrong use."""
import sys,json,math,re,hashlib,argparse
from pathlib import Path
import numpy as np,cv2
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'gates'))
import rigcontract as RC                                        # the one place model sheet data and the trusted skeletons are defined

RULES='dsn-3'; FORMAT='design-set-1'
TOL=.02                                                         # how far views may disagree, as a part of figure height. A setting of the checker; a set cannot loosen it
TOL_MAX=.05                                                     # the most a caller may ask for
BG_TOL=16                                                       # a pixel is figure when any channel is further than this (of 255) from the background colour
NEAR=2                                                          # an arm point must have drawn figure within this many pixels
MIN_ROWS=16                                                     # a figure fewer rows tall than this is not measured
TURN=('turnaround-front','turnaround-side','turnaround-back','turnaround-threequarter')
HEIGHTS=('head_top','chin','shoulder','hip','knee','sole')      # required on a character's turnaround views, in this order down the body
ARM=tuple(s+n for s in 'LR' for n in ('shoulder','elbow','wrist'))      # optional [x, y] points, front view only
JOINTS=sorted({j for B in RC.SKELETONS.values() for ends in B.values() for j in ends}|{'hip','neck','head'})     # joints the rig bakes: what a prop may attach to
RULE_IDS=('DSN-01','DSN-02','DSN-03','DSN-04','DSN-05','DSN-06','DSN-07')
WANT={'DSN-01':'a design set file that is complete and well formed (format design-set-1)',
      'DSN-02':'every asset file is there, is a picture, has its declared size and its declared SHA-256',
      'DSN-03':'every asset cites exact source panel region, or independently verified original authored intent and exact candidate role bytes; inferred remains review',
      'DSN-04':'a character has front, side, back and three-quarter views and a neutral expression; a prop has a view and says what it attaches to',
      'DSN-05':'the turnaround views have one canvas size, one figure height and one ground line, measured from the pixels, and the declared landmarks agree with the pixels and with each other',
      'DSN-06':'the model sheet names turnaround views of this set as its parents, by SHA-256, and every bone length follows from their landmarks and their measured figure height at the set\'s scale',
      'DSN-07':'an approval that covers exactly these asset files and this set data; a made-up (fixture) set is never the design'}

num=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
whole=lambda v:isinstance(v,int) and not isinstance(v,bool)
plain=lambda x:isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',x) is not None
hexsha=lambda x:isinstance(x,str) and re.fullmatch(r'[0-9a-f]{64}',x) is not None
text=lambda x:isinstance(x,str) and bool(x.strip())
sha=lambda data:hashlib.sha256(data).hexdigest()
pct=lambda x:f'{100*x:.1f} percent'
def rec(rule,verdict,shot,observed): return dict(rule=rule,verdict=verdict,shot=shot,frames=[0,0],expected=WANT[rule],observed=observed)
def verdict(F):
    """one verdict for a list of findings. No finding at all is not a pass."""
    return 'FAIL' if any(f['verdict']=='FAIL' for f in F) else 'PASS' if F and all(f['verdict']=='PASS' for f in F) else 'NEEDS REVIEW'
def digest(S):
    """the SHA-256 of a set's own data without its approval block: what an approval of the set's numbers is bound to"""
    return sha(json.dumps({k:v for k,v in S.items() if k!='approval'},sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
def role_kind(r):
    """'turnaround', 'expression', 'prop' or None for a role that is not known"""
    if r in TURN: return 'turnaround'
    if isinstance(r,str) and ':' in r:
        k,n=r.split(':',1)
        if k in('expression','prop') and plain(n): return k
    return None

# ---------------------------------------------------------------- DSN-01: the shape of the file
def attach_problems(a):
    if not isinstance(a,dict) or set(a)!={'subject','joint'}: return 'attaches needs exactly a subject and a joint'
    if not plain(a['subject']): return 'attaches.subject is not a short plain id'
    if a['joint'] not in JOINTS: return f"attaches.joint is not a joint the rig has ({', '.join(JOINTS)})"
def landmark_problems(L,size,front):
    if not isinstance(L,dict): return ['landmarks is not a list of named heights']
    P=[f'landmark {k} is not known' for k in L if k not in HEIGHTS+('ankle',)+ARM]
    miss=[k for k in HEIGHTS if not num(L.get(k))]
    if miss: return P+[f"landmarks lack a height for: {', '.join(miss)}"]
    order=[L[k] for k in HEIGHTS[:5]]+([L['ankle']] if 'ankle' in L else [])+[L['sole']]
    if 'ankle' in L and not num(L['ankle']): P.append('landmark ankle is not a number')
    elif not all(a<b for a,b in zip(order,order[1:])): P.append('landmark heights are not in order down the body (head_top, chin, shoulder, hip, knee, ankle if stated, sole)')
    if size and not (0<=L['head_top'] and L['sole']<=size[1]-1): P.append(f"landmarks lie outside the picture (rows 0 to {size[1]-1})")
    for s in 'LR':
        pts=[s+n for n in ('shoulder','elbow','wrist')]; have=[k for k in pts if k in L]
        if not have: continue
        if not front: P.append('arm points belong on the front view only'); continue
        if len(have)<3: P.append(f"arm points on the {s} side need shoulder, elbow and wrist together"); continue
        for k in pts:
            v=L[k]
            if not (isinstance(v,list) and len(v)==2 and all(num(c) for c in v)): P.append(f'{k} is not an [x, y] point')
            elif size and not (0<=v[0]<=size[0]-1 and 0<=v[1]<=size[1]-1): P.append(f'{k} lies outside the picture')
    return P
def problems(S,base):
    """why this set file cannot be used: [(asset id or 'all', why)]. Empty when it can."""
    if not isinstance(S,dict): return [('all','it is not a design set (a JSON object)')]
    P=[]; add=lambda why,shot='all':P.append((shot,why))
    TOP=('format','id','version','subject','kind','level','fixture','scale','attaches','assets','approval','note','path_scope')
    for k in S:
        if k not in TOP: add(f'field {k} is not known (a misspelt field would be ignored without this)')
    if 'path_scope' in S and S['path_scope']!='registered-project-root': add('invalid exact design path scope')
    if S.get('format')!=FORMAT: add(f'format is not {FORMAT}')
    if not plain(S.get('id')): add('it needs a short plain id')
    if not (whole(S.get('version')) and S['version']>=1): add('no version number (a whole number from 1)')
    if not plain(S.get('subject')): add('it does not say which character or prop it is (subject, a short plain id)')
    kind=S.get('kind')
    if kind not in('character','prop'): add('kind is character or prop')
    if S.get('level') not in(1,2,3) or isinstance(S.get('level'),bool): add('level is 1 (main), 2 (side) or 3 (background)')
    if not isinstance(S.get('fixture'),bool): add('fixture must be stated, true or false')
    if kind=='character':
        if not (num(S.get('scale')) and S['scale']>0): add('a character needs scale: metres per figure height, a positive number')
        if 'attaches' in S: add('only a prop set says what it attaches to at the top; a character\'s prop says it on its own asset')
    if kind=='prop':
        if 'scale' in S: add('scale is a character\'s standing height; a prop set has none')
        if 'attaches' in S and attach_problems(S['attaches']): add(attach_problems(S['attaches']))
    if 'note' in S and not isinstance(S['note'],str): add('note is text')
    A=S.get('assets')
    if not (isinstance(A,list) and A): return P+[('all','it lists no assets')]
    ids=[a.get('id') for a in A if isinstance(a,dict)]; seen_files={}
    for d in sorted({i for i in ids if plain(i) and ids.count(i)>1}): add(f'asset id {d} is used {ids.count(d)} times; every asset needs its own',d)
    KEYS=('id','role','file','sha256','size','sources','inferred','reason','landmarks','attaches','note','authored')
    for n,a in enumerate(A):
        if not isinstance(a,dict): add(f'asset number {n+1} is not an asset'); continue
        i=a.get('id') if plain(a.get('id')) else 'all'; put=lambda why:add(f"asset {a.get('id') if plain(a.get('id')) else 'number '+str(n+1)}: {why}",i)
        if i=='all': put('it needs a short plain id')
        for k in a:
            if k not in KEYS: put(f'field {k} is not known')
        rk=role_kind(a.get('role'))
        if rk is None: put(f"role {a.get('role')!r} is not known ({', '.join(TURN)}, expression:NAME, prop:NAME)")
        f=a.get('file'); size=a.get('size')
        if not (text(f) and '\\' not in f and not Path(f).is_absolute()): put('file must be a path relative to the set file')
        else:
            try: real=(base/f).resolve(); inside=real.is_relative_to(base.resolve())
            except Exception: inside=False
            if not inside: put('file points outside the folder of the set file')
            elif real in seen_files: put(f"file {Path(f).name} is already asset {seen_files[real]}; one picture, one asset")
            else: seen_files[real]=a.get('id')
        if not hexsha(a.get('sha256')): put('sha256 must be 64 lower-case hex characters')
        if not (isinstance(size,list) and len(size)==2 and all(whole(v) and v>0 for v in size)): put('size must be [width, height] in whole pixels'); size=None
        if 'sources' in a:
            if not isinstance(a['sources'],list): put('sources is not a list')
            else:
                for s in a['sources']:
                    r=s.get('region') if isinstance(s,dict) else None
                    if not (isinstance(s,dict) and set(s)=={'panel','sha256','region'} and plain(s['panel']) and hexsha(s['sha256']) and isinstance(r,list) and len(r)==4 and all(whole(v) for v in r) and r[0]>=0 and r[1]>=0 and r[2]>0 and r[3]>0):
                        put('a source needs exactly: panel (a short plain id), sha256 of the panel file, and region [x, y, w, h] in whole panel pixels')
        if 'authored' in a:
            from assets.original_provenance import shape
            if not shape(a['authored']) or a.get('sources') or a.get('inferred') is not False: put('invalid or mixed authored provenance')
        if 'inferred' in a and not isinstance(a['inferred'],bool): put('inferred is true or false')
        if 'reason' in a and not isinstance(a['reason'],str): put('reason is text')
        if 'note' in a and not isinstance(a['note'],str): put('note is text')
        if rk=='turnaround' and kind=='character':
            if 'landmarks' not in a: put('a turnaround view needs landmarks (head_top, chin, shoulder, hip, knee, sole)')
            else: [put(q) for q in landmark_problems(a['landmarks'],size,a.get('role')=='turnaround-front')]
        elif 'landmarks' in a: put('landmarks are body heights on a character\'s turnaround view; this asset cannot carry them')
        if 'attaches' in a:
            if rk!='prop': put('only a prop asset says what it attaches to')
            elif attach_problems(a['attaches']): put(attach_problems(a['attaches']))
    if 'approval' in S:
        ap=S['approval']; rows=ap.get('assets') if isinstance(ap,dict) else None
        if not isinstance(ap,dict) or any(k not in('assets','set_sha256','by','at','note') for k in ap): add('approval may carry only: assets, set_sha256, by, at, note')
        elif not (isinstance(rows,list) and rows and all(isinstance(r,dict) and set(r)=={'asset','sha256'} and plain(r['asset']) and hexsha(r['sha256']) for r in rows)): add('approval.assets must list what was approved: {asset id, sha256} for each')
        elif len({r['asset'] for r in rows})!=len(rows): add('approval.assets names an asset twice')
        elif not hexsha(ap.get('set_sha256')): add('approval needs set_sha256: the digest of the set data that was approved (see --digest)')
        elif any(k in ap and not isinstance(ap[k],str) for k in('by','at','note')): add('approval by, at and note are text')
    return P

# ---------------------------------------------------------------- reading and measuring pictures
def decode(data):
    """bytes -> the picture as an array, or None when it is not a picture"""
    try: img=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_UNCHANGED)
    except Exception: img=None
    return img if img is not None and img.ndim in(2,3) and img.size else None
def measure(img,bg_tol=BG_TOL):
    """where the figure is, from the pixels alone: (box, None) or (None, why it could not be measured).
    The background is the colour of the four corners; a pixel is figure when any channel differs from it by more than bg_tol."""
    if img.dtype==np.uint16: img=(img>>8).astype(np.uint8)
    if img.dtype!=np.uint8: return None,f'its pixels are stored as {img.dtype}, a kind this checker does not measure (8 or 16 bit whole numbers only)'
    a=(img if img.ndim==3 else img[:,:,None]).astype(np.int16)
    h,w=a.shape[:2]; C=np.array([a[0,0],a[0,w-1],a[h-1,0],a[h-1,w-1]]); spread=int((C.max(0)-C.min(0)).max())
    if spread>bg_tol: return None,f'the four corners differ in colour by {spread} of 255, so the background is not known'
    mask=(np.abs(a-np.median(C,axis=0))>bg_tol).any(axis=2)
    if not mask.any(): return None,'nothing in the picture differs from the background'
    rows=np.where(mask.any(axis=1))[0]; cols=np.where(mask.any(axis=0))[0]
    if rows[-1]-rows[0]<MIN_ROWS: return None,f'what differs from the background is only {int(rows[-1]-rows[0])+1} row(s) tall, too little to be a figure (at least {MIN_ROWS+1})'
    return dict(top=int(rows[0]),bottom=int(rows[-1]),left=int(cols[0]),right=int(cols[-1]),height=int(rows[-1]-rows[0]),w=w,h=h,mask=mask),None
class Pic:
    """one asset file as it is on disk now"""
    def __init__(s,base,a):
        s.a=a; s.id=a['id']; s.name=Path(a['file']).name; s.data=None; s.img=None; s.sha=None; s.size=None
        try: s.data=(base/a['file']).read_bytes()
        except Exception: return
        s.sha=sha(s.data); s.img=decode(s.data)
        if s.img is not None: s.size=[int(s.img.shape[1]),int(s.img.shape[0])]

# ---------------------------------------------------------------- DSN-02
def files_rule(S,pics):
    F=[]
    for a in S['assets']:
        p=pics[a['id']]
        if p.data is None: F.append(rec('DSN-02','FAIL',p.id,f'{p.name} is not there or cannot be read')); continue
        if p.sha!=a['sha256']: F.append(rec('DSN-02','FAIL',p.id,f"{p.name} is not the file that was declared: its SHA-256 is {p.sha[:12]}..., the set says {a['sha256'][:12]}..."))
        if p.img is None: F.append(rec('DSN-02','FAIL',p.id,f'{p.name} ({len(p.data)} bytes) cannot be read as a picture'))
        elif p.size!=a['size']: F.append(rec('DSN-02','FAIL',p.id,f"{p.name} is {p.size[0]} by {p.size[1]} pixels, the set says {a['size'][0]} by {a['size'][1]}"))
    return F or [rec('DSN-02','PASS','all',f"all {len(S['assets'])} asset files are there, are pictures, and have their declared size and SHA-256")]

# ---------------------------------------------------------------- DSN-03
def sources_rule(S,panels_dir,authored=None):
    F=[]; index=None; there=True
    if isinstance(panels_dir,dict):
        # Current root-scoped gate supplies exact independently registered crop paths.
        index={i:[Path(p)] for i,p in panels_dir.items()}
    elif panels_dir is not None:
        index={}; there=Path(panels_dir).is_dir()
        if there:
            for f in sorted(Path(panels_dir).rglob('*')):
                if f.is_file(): index.setdefault(f.stem,[]).append(f)
    cited={}
    for a in S['assets']:
        for s in a.get('sources') or []: cited.setdefault(s['panel'],set()).add(s['sha256'])
    for pid,hs in sorted(cited.items()):
        if len(hs)>1: F.append(rec('DSN-03','FAIL','all',f'panel {pid} is cited with {len(hs)} different SHA-256 values; one panel id is one file'))
    for a in S['assets']:
        i=a['id']; src=a.get('sources') or []; inf=a.get('inferred') is True
        if 'authored' in a:
            from assets.original_provenance import check_asset
            v,why=check_asset(a,authored);F.append(rec('DSN-03',v,i,why));continue
        if not src and not inf: F.append(rec('DSN-03','FAIL',i,'it cites no source panel and does not say it is inferred, so nothing says where it comes from')); continue
        if inf and not text(a.get('reason')): F.append(rec('DSN-03','FAIL',i,'it says it is inferred but gives no reason'))
        elif inf: F.append(rec('DSN-03','NEEDS REVIEW',i,f"inferred, not confirmed by the source{' (in part: it also cites '+str(len(src))+' panel region(s))' if src else ''}. Reason given: {a['reason'].strip()[:160]}"))
        for s in src:
            r=s['region']; where=f"panel {s['panel']}, region {r[0]},{r[1]} {r[2]} by {r[3]}"
            if index is None: F.append(rec('DSN-03','NEEDS REVIEW',i,f'{where}: no panels folder was given, so the citation was not checked against the panel file')); continue
            C=index.get(s['panel'],[])
            if not there: F.append(rec('DSN-03','NEEDS REVIEW',i,f'{where}: the panels folder that was given is not a folder, so the citation was not checked')); continue
            if not C: F.append(rec('DSN-03','NEEDS REVIEW',i,f'{where}: no file named {s["panel"]} is in the panels folder, so the citation was not checked')); continue
            hit=None
            for f in C:
                try: data=f.read_bytes()
                except Exception: continue
                if sha(data)==s['sha256']: hit=data; break
            if hit is None: F.append(rec('DSN-03','FAIL',i,f"{where}: the panel file in the panels folder is not the one cited (none of {len(C)} file(s) of that name has SHA-256 {s['sha256'][:12]}...)")); continue
            img=decode(hit)
            if img is None: F.append(rec('DSN-03','FAIL',i,f'{where}: the panel file cannot be read as a picture')); continue
            W,H=int(img.shape[1]),int(img.shape[0])
            if r[0]+r[2]>W or r[1]+r[3]>H: F.append(rec('DSN-03','FAIL',i,f'{where}: the region reaches to {r[0]+r[2]},{r[1]+r[3]} but the panel is only {W} by {H} pixels'))
            else: F.append(rec('DSN-03','PASS',i,f'{where}: the panel file has the cited SHA-256 and the region lies inside its {W} by {H} pixels. Whether the drawing resembles that region is not judged here'))
    return F

# ---------------------------------------------------------------- DSN-04
def complete_rule(S):
    F=[]; A=S['assets']; fail=lambda why,shot='all':F.append(rec('DSN-04','FAIL',shot,why))
    roles=[a['role'] for a in A]
    for a in A:
        if role_kind(a['role'])!='prop': continue
        at=a.get('attaches') or (S.get('attaches') if S['kind']=='prop' else None)
        if not at: fail(f"prop asset {a['id']} does not say what it attaches to (a subject and a joint)",a['id'])
        elif S['kind']=='character' and at['subject']!=S['subject']: fail(f"prop asset {a['id']} attaches to {at['subject']}, but this set is {S['subject']}",a['id'])
    for r in TURN:
        if roles.count(r)>1: fail(f"{roles.count(r)} assets claim the {r[11:]} view; it is not known which one is the design")
    if S['kind']=='character':
        miss=[r[11:] for r in TURN if r not in roles]
        if miss: fail(f"no {', '.join(miss)} view (a view the source never shows is still drawn, and marked inferred)")
        if 'expression:neutral' not in roles: fail('no neutral expression')
        if not F: F.append(rec('DSN-04','PASS','all',f"front, side, back and three-quarter views and a neutral expression are all there ({len(A)} assets; {sum(role_kind(r)=='expression' for r in roles)} expression(s), {sum(role_kind(r)=='prop' for r in roles)} prop(s) with their attachment)"))
    else:
        views=[a for a in A if role_kind(a['role']) in('turnaround','prop')]
        if not views: fail('a prop needs at least one view of it (a turnaround view or a prop asset)')
        if not S.get('attaches') and not any(a.get('attaches') for a in A): fail('the prop does not say what it attaches to (a subject and a joint)')
        if not F: at=S.get('attaches') or next(a['attaches'] for a in A if a.get('attaches')); F.append(rec('DSN-04','PASS','all',f"{len(views)} view(s) of the prop; it attaches to {at['subject']} at {at['joint']}"))
    return F

# ---------------------------------------------------------------- DSN-05
def views_rule(S,boxes,tol):
    F=[]; fail=lambda why,shot:F.append(rec('DSN-05','FAIL',shot,why)); T=[a for a in S['assets'] if a['role'] in TURN]; M={}; unsure=0
    for a in T:
        m,why=boxes[a['id']]
        if m is None: F.append(rec('DSN-05','NEEDS REVIEW',a['id'],f'the figure could not be measured: {why}')); unsure+=1; continue
        M[a['id']]=m
        if m['top']==0 or m['bottom']==m['h']-1: F.append(rec('DSN-05','NEEDS REVIEW',a['id'],f"the figure touches the {'top' if m['top']==0 else 'bottom'} edge of the picture, so it may be cut off and its true height is not known")); unsure+=1
    if len(M)<2:
        return F+[rec('DSN-05','NEEDS REVIEW','all',f"{len(M)} turnaround view(s) could be measured; agreement between views needs at least two, so nothing was compared")]
    ids=list(M); med=lambda v:float(np.median(v)); n0=len(F)
    sizes=[(M[i]['w'],M[i]['h']) for i in ids]; usual=max(sorted(set(sizes)),key=sizes.count)
    for i,sz in zip(ids,sizes):
        if sz!=usual: fail(f"the canvas is {sz[0]} by {sz[1]} pixels; the other views are {usual[0]} by {usual[1]}",i)
    H=med([M[i]['height'] for i in ids]); G=med([M[i]['bottom'] for i in ids])
    for i in ids:
        m=M[i]; d=m['height']/H-1
        if abs(d)>tol: fail(f"the figure is {m['height']} pixels tall, measured from the pixels; across the views it is {H:.0f} ({pct(abs(d))} {'taller' if d>0 else 'shorter'}, limit {pct(tol)})",i)
        if abs(m['bottom']-G)>tol*H: fail(f"the figure stands on row {m['bottom']}; across the views the ground line is row {G:.0f} ({pct(abs(m['bottom']-G)/H)} of figure height apart, limit {pct(tol)})",i)
    if S['kind']=='character':
        L={a['id']:a['landmarks'] for a in T if a['id'] in M}; frac={}
        for i in ids:
            m=M[i]; l=L[i]; lim=max(1.,tol*m['height'])
            for k,row in (('head_top',m['top']),('sole',m['bottom'])):
                if abs(l[k]-row)>lim: fail(f"{k} is declared at row {l[k]:g}, but the figure's {'highest' if k=='head_top' else 'lowest'} drawn row is {row} ({abs(l[k]-row):.0f} pixels apart, {pct(abs(l[k]-row)/m['height'])} of its {m['height']} pixel height; limit {pct(tol)})",i)
            span=l['sole']-l['head_top']
            for k in ('chin','shoulder','hip','knee','ankle'):
                if k in l: frac.setdefault(k,{})[i]=(l[k]-l['head_top'])/span
            for sd in 'LR':
                if sd+'shoulder' not in l: continue
                for k in (sd+'shoulder',sd+'elbow',sd+'wrist'):
                    x,y=int(round(l[k][0])),int(round(l[k][1])); near=m['mask'][max(0,y-NEAR):y+NEAR+1,max(0,x-NEAR):x+NEAR+1]
                    if not near.any(): fail(f"arm point {k} at {l[k][0]:g},{l[k][1]:g} is not on the drawn figure (no figure pixel within {NEAR} pixels)",i)
                dy=abs(l[sd+'shoulder'][1]-l['shoulder'])
                if dy>lim: fail(f"arm point {sd}shoulder is at row {l[sd+'shoulder'][1]:g} but the shoulder landmark is row {l['shoulder']:g} ({pct(dy/m['height'])} of figure height apart, limit {pct(tol)})",i)
        for k,v in frac.items():
            if len(v)<2: continue
            c=med(list(v.values()))
            for i,x in v.items():
                if abs(x-c)>tol: fail(f"{k} is declared at {x:.3f} of figure height; across the views it is {c:.3f} ({pct(abs(x-c))} of figure height apart, limit {pct(tol)})",i)
    if len(F)==n0 and not unsure:
        F.append(rec('DSN-05','PASS','all',f"{len(ids)} views measured from the pixels: canvas {usual[0]} by {usual[1]}; figure height {', '.join(i+' '+str(M[i]['height']) for i in ids)} pixels; ground line on row {', '.join(str(M[i]['bottom']) for i in ids)}"+('; declared head_top and sole match the pixels and every landmark sits at the same part of figure height in every view' if S['kind']=='character' else '')+f" (limit {pct(tol)})"))
    return F

# ---------------------------------------------------------------- DSN-06
def sheets_rule(S,pics,boxes,sheets):
    if S['kind']=='prop':
        return [rec('DSN-06','NEEDS REVIEW','all','a prop has no model sheet data in rules '+RULES+', so its size is not checked against the character it belongs to. A person compares it at the character scale')]
    if not sheets:
        return [rec('DSN-06','NEEDS REVIEW','all','no model sheet data was given, so no measurement is shown to come from these pictures')]
    F=[]; byid={a['id']:a for a in S['assets']}
    if len(sheets)>1: F.append(rec('DSN-06','FAIL','all',f'{len(sheets)} model sheets were given for one design set; one character, one sheet, or it is not known which numbers are the design'))
    for path in sheets:
        name=Path(path).name; out=lambda v,why,shot='all':F.append(rec('DSN-06',v,shot,f'model sheet {name}: {why}'))
        try: sh=json.loads(Path(path).read_text())
        except Exception as x: out('FAIL',f'cannot be read as model sheet data ({type(x).__name__})'); continue
        P=RC.sheet_problems(sh)
        if P: out('FAIL','not usable model sheet data: '+'; '.join(P)[:300]); continue
        if sh['character']!=S['subject']: out('FAIL',f"it is for {sh['character']}, but this design set is {S['subject']}; its numbers are not bound to these pictures"); continue
        if bool(sh.get('fixture'))!=S['fixture']: out('FAIL','the sheet and the design set disagree on whether this is a fixture (made up). Real numbers cannot come from made-up pictures, nor the other way round'); continue
        par=sh.get('parents')
        if not (isinstance(par,list) and par and all(isinstance(p,dict) and set(p)=={'asset','sha256'} and isinstance(p['asset'],str) and isinstance(p['sha256'],str) for p in par)):
            out('FAIL','it carries no "parents" (a list of {asset, sha256} naming the turnaround views its numbers were taken from), so its numbers have no picture behind them'); continue
        good=[]; n0=len(F)
        for p in par:
            a=byid.get(p['asset'])
            if a is None: out('FAIL',f"parent {p['asset']} is not an asset of this design set")
            elif a['role'] not in TURN: out('FAIL',f"parent {p['asset']} has the role {a['role']}; measurements come from turnaround views",a['id'])
            elif pics[a['id']].sha is None: out('FAIL',f"parent {p['asset']}: the picture file is not there, so the sheet is bound to nothing",a['id'])
            elif pics[a['id']].sha!=p['sha256']: out('FAIL',f"parent {p['asset']}: the sheet was made from a file with SHA-256 {p['sha256'][:12]}..., the picture on disk is {pics[a['id']].sha[:12]}...",a['id'])
            elif a['id'] in good: out('FAIL',f"parent {p['asset']} is named twice",a['id'])
            else: good.append(a['id'])
        if len(F)==n0: out('PASS',f"its {len(good)} parent(s) ({', '.join(good)}) are turnaround views of this set and the files on disk have the SHA-256 the sheet names")
        if not good: continue
        tol=sh.get('tol',RC.DEF['tol']); k=sh.get('scale',RC.DEF['scale'])*RC.UNITS[sh['unit']]; bones=RC.SKELETONS[sh['skeleton']]; said={b:sh['rest'][b]*k for b in bones}; done=set(); bad=0; lines=[]; blind=0
        def compare(b,got,how,shot):
            nonlocal bad
            r=said[b]/got; done.add(b)
            if abs(r-1)>tol: bad+=1; out('FAIL',f"{b} is declared {said[b]:.3f} m; the pictures give {got:.3f} m ({how}): {r:.2f} times, outside the sheet's own {pct(tol)}. The number does not follow from the picture",shot)
        for i in good:
            m,why=boxes[i]
            if m is None: blind+=1; out('NEEDS REVIEW',f'parent {i} could not be measured ({why}), so no length was taken from it',i); continue
            l=byid[i]['landmarks']; span=m['height']; mpp=S['scale']/span; end='ankle' if 'ankle' in l else 'sole'; basis=f"of the figure's {span} pixels, measured from the pixels of view {i}, at {S['scale']:g} m per figure height"
            for sd in 'LR':
                if sd+'thigh' in bones: compare(sd+'thigh',(l['knee']-l['hip'])*mpp,f"hip to knee, {l['knee']-l['hip']:g} {basis}",i)
                if sd+'shin' in bones: compare(sd+'shin',(l[end]-l['knee'])*mpp,f"knee to {end}, {l[end]-l['knee']:g} {basis}",i)
            lines.append(f"{i}: thigh {(l['knee']-l['hip'])*mpp:.3f} m, shin {(l[end]-l['knee'])*mpp:.3f} m (knee to {end})")
            for sd in 'LR':
                if sd+'shoulder' not in l: continue
                d=lambda a,b:math.dist(l[a],l[b])
                if sd+'upper' in bones: compare(sd+'upper',d(sd+'shoulder',sd+'elbow')*mpp,f"shoulder point to elbow point, {d(sd+'shoulder',sd+'elbow'):.1f} pixels in view {i}",i)
                if sd+'fore' in bones: compare(sd+'fore',d(sd+'elbow',sd+'wrist')*mpp,f"elbow point to wrist point, {d(sd+'elbow',sd+'wrist'):.1f} pixels in view {i}",i)
        if not bad and done: out('PASS',f"{', '.join(sorted(done))} follow from the landmarks and the measured figure height within the sheet's own {pct(tol)} ({'; '.join(lines)})")
        left=sorted(b for b in bones if b not in done)
        if left:
            arms_elsewhere=any('Lshoulder' in a.get('landmarks',{}) or 'Rshoulder' in a.get('landmarks',{}) for a in S['assets'] if a['id'] not in good)
            why='no parent view could be measured' if blind==len(good) else 'the view that carries the arm points is not named by the sheet as a parent' if arms_elsewhere else 'the parent views that could be measured carry no landmarks for them (arm points on the front view: shoulder, elbow, wrist)'
            out('NEEDS REVIEW',f"{', '.join(left)} could not be checked: {why}. Not checked is not a pass")
    return F

# ---------------------------------------------------------------- DSN-07
def approval_rule(S,pics):
    F=[]; ap=S.get('approval')
    if S['fixture']: F.append(rec('DSN-07','NEEDS REVIEW','all','this set is a fixture: made up for tests and grey work. It is a draft and can never pass as the design, approved or not'))
    if ap is None: return F+[rec('DSN-07','NEEDS REVIEW','all','the set carries no approval, so nothing says these pictures are the design')]
    n0=len(F); ok={r['asset']:r['sha256'] for r in ap['assets']}; ids=[a['id'] for a in S['assets']]
    for i in ids:
        p=pics[i]
        if i not in ok: F.append(rec('DSN-07','FAIL',i,f'asset {i} is not among the {len(ok)} the approval covered (added afterwards); the approval is void'))
        elif p.sha is None: F.append(rec('DSN-07','FAIL',i,f'asset {i}: the approved file is not there; the approval is void'))
        elif p.sha!=ok[i]: F.append(rec('DSN-07','FAIL',i,f"asset {i} is not the file that was approved: approved SHA-256 {ok[i][:12]}..., on disk {p.sha[:12]}... The approval is void"))
    for i in sorted(set(ok)-set(ids)): F.append(rec('DSN-07','FAIL','all',f'the approval covered asset {i}, which is no longer in the set; the approval is void'))
    d=digest(S)
    if ap['set_sha256']!=d: F.append(rec('DSN-07','FAIL','all',f"the set's own data (landmarks, scale, sources, roles) is not what was approved: approved digest {ap['set_sha256'][:12]}..., now {d[:12]}... The approval is void"))
    if len(F)==n0: F.append(rec('DSN-07','PASS','all',f"the approval covers all {len(ids)} asset files by SHA-256 and the set data as it is now (digest {d[:12]}...). Whether the owner really gave it is the owner's signature in the studio, not this line"))
    return F

# ---------------------------------------------------------------- the check
def check(set_path,sheets=(),panels_dir=None,tol=TOL,bg_tol=BG_TOL,*,authored=None,asset_root=None):
    """Judge one design set file. sheets: model sheet files (model-sheet-1) for this subject. panels_dir: a folder holding the source
    panel files, named by panel id (searched with its sub-folders). Returns a list of findings, PASS lines included."""
    if not (num(tol) and 0<tol<=TOL_MAX): raise ValueError(f'tol must be above 0 and at most {TOL_MAX}')
    if not (num(bg_tol) and 0<=bg_tol<255): raise ValueError('bg_tol must be from 0 to under 255')
    set_path=Path(set_path); base=set_path.parent; sheets=[sheets] if isinstance(sheets,(str,Path)) else list(sheets)
    try: S=json.loads(set_path.read_text())
    except Exception as x: S=None; P=[('all',f'{set_path.name} cannot be read as a design set ({type(x).__name__})')]
    else:
        try:
            if S.get('path_scope') is not None:
                from assets.design_paths import scoped_base,resolve
                base=scoped_base(S,base,asset_root)
                for a in S['assets']:resolve(base,a['file'])
            P=problems(S,base)
        except (ValueError,KeyError,TypeError) as e:P=[('all',str(e))]
    if P:
        return [rec('DSN-01','FAIL',shot,why[:300]) for shot,why in P]+[rec(r,'NEEDS REVIEW','all','not checked: the set file is not well formed (DSN-01), so nothing in it can be relied on') for r in RULE_IDS[1:]]
    F=[rec('DSN-01','PASS','all',f"design set {S['id']} version {S['version']} for {S['kind']} {S['subject']} (level {S['level']}): {len(S['assets'])} assets, every field in place"+('. A FIXTURE: made up, a draft' if S['fixture'] else ''))]
    pics={a['id']:Pic(base,a) for a in S['assets']}
    boxes={i:(measure(p.img,bg_tol) if p.img is not None else (None,'the file could not be read as a picture (see DSN-02)')) for i,p in pics.items() if p.a['role'] in TURN}      # each turnaround view measured once, from its pixels
    return F+files_rule(S,pics)+sources_rule(S,panels_dir,authored)+complete_rule(S)+views_rule(S,boxes,tol)+sheets_rule(S,pics,boxes,sheets)+approval_rule(S,pics)

def main(argv=None):
    ap=argparse.ArgumentParser(prog='design/provenance.py',description='Check a design set (design-set-1) under rules '+RULES+'. Exit 0 PASS, 1 FAIL, 3 NEEDS REVIEW.')
    ap.add_argument('set',metavar='SET.json'); ap.add_argument('--sheet',action='append',nargs='+',default=[],metavar='SHEET.json',help='model sheet data (model-sheet-1) for this subject')
    ap.add_argument('--panels',metavar='DIR',help='folder holding the source panel files, named by panel id'); ap.add_argument('--tol',type=float,default=TOL,help=f'how far views may disagree, as a part of figure height (default {TOL}, at most {TOL_MAX})')
    ap.add_argument('--digest',action='store_true',help='print the digest of the set data (what approval.set_sha256 must be) and stop')
    a=ap.parse_args(argv)
    if a.digest:
        try: print(digest(json.loads(Path(a.set).read_text()))); return 0
        except Exception as x: print(f'{Path(a.set).name} cannot be read ({type(x).__name__})',file=sys.stderr); return 2
    try: F=check(a.set,[s for g in a.sheet for s in g],a.panels,tol=a.tol)
    except ValueError as x: print(x,file=sys.stderr); return 2
    for f in F:
        if f['verdict']!='PASS': print(f"{f['verdict']:13}{f['rule']}  {f['shot']}  |  {f['observed']}  |  wanted: {f['expected']}")
    v=verdict(F); n=lambda w:sum(f['verdict']==w for f in F)
    print(f"design set {Path(a.set).name} ({RULES}): {v}: {n('FAIL')} FAIL, {n('NEEDS REVIEW')} NEEDS REVIEW, {n('PASS')} PASS")
    return dict(PASS=0,FAIL=1)[v] if v in('PASS','FAIL') else 3
if __name__=='__main__': sys.exit(main())
