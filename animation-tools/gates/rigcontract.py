"""RIG CONTRACT: what a character's limbs are declared to measure, so that a limb that is wrong ALL the time can be seen.
The movement gate's MOV-08 compares a limb with its own usual length, which cannot see that. MOV-09 compares it with a contract.

WHERE THE NUMBERS COME FROM. Never from here, and never typed into a plan.
  1. MODEL SHEET DATA, one file per character, given to a project as a file of kind `design`:
       {"format": "model-sheet-1", "id": "hero-sheet", "version": 1, "character": "hero",
        "skeleton": "humanoid", "unit": "m", "scale": 1.0, "tol": 0.03,
        "rest": {"Lupper": .31, "Rupper": .31, "Lfore": ..., "Lthigh": ..., "Lshin": ..., and the R side},
        "stretch": [{"bone": "Lfore", "frames": [first, last], "min": 1.0, "max": 1.25, "reason": "why this is the design"}],
        "fixture": false}
     Its gates: `sheetdata` (this file: is it complete and well formed) and `design` (the OWNER'S signature: is this the design).
     "fixture": true marks a made-up sheet for grey development and tests. It is registered as a DRAFT, so everything made from it
     is a draft and can never be released, signed or not.
  2. RIG CONTRACT SET, made from model sheets by `rigcontract.py extract OUT.json SHEET.json [SHEET.json ...]`, a file of kind `rig`:
       {"format": "rig-set-2", "characters": {character: contract}}
     Each contract carries the sheet's numbers and the sheet's id, version and the SHA-256 of the sheet file it was read from.
     Its gate `rig` (bind, below) passes only if every contract is, number for number, what a model sheet says that is on record as an
     input of this very file. So a contract cannot name a sheet it was not made from, and when the sheet changes the contract is stale.
  3. The bake takes the contract set as an input. The movement gate reads the contract from that input and from nowhere else.

SKELETON. A contract names a trusted schema from SKELETONS. It cannot define its own or leave bones out. A body that is not humanoid
is added to SKELETONS here, in reviewed code, with every bone it has.
UNIT. The contract declares its unit and so does the baked data; rest lengths are converted. A missing or unknown unit is not guessed.
COVERAGE. Every bone of the schema must be measured in every frame the character is in (per shot, from its first frame to its last).
A bone or a frame that was not measured is a FAIL: evidence that is missing is never a pass.
STRETCH. A stretch entry is the only way a limb may leave its rest length: a declared, bounded exception over named frames that the
data must have. Anything else is a FAIL.
No contract, no contract for a character, or one that cannot be used: NEEDS REVIEW, never PASS."""
import math,json,hashlib,re,sys
from pathlib import Path
FORMAT='rig-contract-2'; SET='rig-set-2'; SHEET='model-sheet-1'; RULES='rig-2'; SHEET_RULES='sheetdata-1'
HUMANOID={s+n:[s+a,s+b] for s in 'LR' for n,(a,b) in dict(upper=('sh','elbow'),fore=('elbow','hand'),thigh=('hip','knee'),shin=('knee','ankle')).items()}
SKELETONS={'humanoid':HUMANOID}                                 # trusted schemas: bone -> the two baked joints it joins
UNITS=dict(m=1.0,cm=.01,mm=.001)                                # a unit, in metres
WANT='every limb measures its declared rest length (a rig contract taken from a model sheet), in every frame the character is in, except where the contract declares a stretch'
num=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
whole=lambda v:isinstance(v,int) and not isinstance(v,bool)
tok=lambda x:isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',x) is not None
GEO=('skeleton','unit','scale','tol','rest','stretch'); DEF=dict(scale=1.0,tol=.03,stretch=[])
def geometry(c,P):
    """the part a model sheet and a contract share: which body, in what unit, how long each bone, how much play, which stretches"""
    sk=c.get('skeleton'); B=SKELETONS.get(sk) if isinstance(sk,str) else None
    if B is None: P.append(f"the skeleton must name a trusted schema ({', '.join(sorted(SKELETONS))}); it cannot define its own or leave bones out"); B={}
    if not (isinstance(c.get('unit'),str) and c['unit'] in UNITS): P.append(f"the unit must be declared, one of: {', '.join(UNITS)}")
    if not (num(c.get('scale',1)) and c.get('scale',1)>0): P.append('scale is not a positive number')
    if not (num(c.get('tol',.03)) and 0<c.get('tol',.03)<=.10): P.append('tolerance must be above 0 and at most 0.10')
    rest=c.get('rest')
    if not isinstance(rest,dict): P.append('no rest lengths'); rest={}
    for b in B:
        if not (num(rest.get(b)) and rest[b]>0): P.append(f'no rest length for {b}')
    for b in rest:
        if B and b not in B: P.append(f'a rest length for {b}, which the {sk} schema does not have')
    for e in c.get('stretch',[]) if isinstance(c.get('stretch',[]),list) else [None]:
        ok=isinstance(e,dict) and e.get('bone') in B and isinstance(e.get('frames'),list) and len(e['frames'])==2 and all(whole(x) and x>=0 for x in e['frames']) and e['frames'][0]<=e['frames'][1] and num(e.get('max')) and num(e.get('min',1)) and 0<e.get('min',1)<=1<=e['max']<=3 and isinstance(e.get('reason'),str) and e['reason'].strip()
        if not ok: P.append('a stretch entry is incomplete (a bone of the schema, first and last frame as whole numbers, bounds around 1, and the reason)')
    return P
def problems(c):
    """why this contract cannot be used; empty when it can"""
    if not isinstance(c,dict): return ['it is not a contract']
    P=[]
    if c.get('format')!=FORMAT: P.append(f'format is not {FORMAT}')
    if not (whole(c.get('version')) and c['version']>=1): P.append('no version number')
    if not (isinstance(c.get('model_sheet'),str) and c['model_sheet'].strip()): P.append('it names no model sheet, so its numbers have no source')
    return geometry(c,P)
def sheet_problems(s):
    """why this model sheet data cannot be used; empty when it can"""
    if not isinstance(s,dict): return ['it is not model sheet data']
    P=[]
    if s.get('format')!=SHEET: P.append(f'format is not {SHEET}')
    if not tok(s.get('id')): P.append('it needs a short plain id')
    if not (whole(s.get('version')) and s['version']>=1): P.append('no version number')
    if not tok(s.get('character')): P.append('it does not say which character it is')
    if 'fixture' in s and not isinstance(s['fixture'],bool): P.append('fixture is true or false')
    return geometry(s,P)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def extract(paths):
    """model sheet files -> a rig contract set. Every number is copied; none is made here."""
    C={}
    for p in paths:
        try: s=json.loads(Path(p).read_text())
        except Exception as x: raise SystemExit(f'{Path(p).name}: cannot be read as model sheet data ({type(x).__name__})')
        P=sheet_problems(s)
        if P: raise SystemExit(f"{Path(p).name}: not usable model sheet data: {'; '.join(P)}")
        if s['character'] in C: raise SystemExit(f"{Path(p).name}: a second sheet for {s['character']}; one character, one sheet")
        C[s['character']]=dict(format=FORMAT,version=s['version'],model_sheet=s['id'],sheet_version=s['version'],sheet_sha256=sha(p),fixture=bool(s.get('fixture')),**{k:s.get(k,DEF.get(k)) for k in GEO})
    if not C: raise SystemExit('no model sheet was given')
    return dict(format=SET,characters=C)
def bind(rig,sheets):
    """is every contract of this set, number for number, what a model sheet on record as its input says? sheets: [(artifact id, path)].
    Returns (problems, lines saying what each contract is bound to)."""
    P=[]; ok=[]; C=chars(rig)
    if not isinstance(rig,dict) or rig.get('format')!=SET or not C: return [f'it is not a rig contract set ({SET}) with at least one character'],ok
    S={}
    for i,p in sheets:
        try: S[sha(p)]=(i,json.loads(Path(p).read_text()))
        except Exception: P.append(f'{i}: the model sheet on record cannot be read')
    for w,c in sorted(C.items()):
        q=problems(c)
        if q: P.append(f"{w}: the contract cannot be used: {'; '.join(q)}"); continue
        hit=S.get(c.get('sheet_sha256'))
        if not hit: P.append(f"{w}: its model sheet ({c['model_sheet']}, version {c.get('sheet_version')}) is not among the files this contract set was made from. A name is not enough: the sheet file itself must be on record as an input"); continue
        i,s=hit; d=[k for k in GEO if c.get(k,DEF.get(k))!=s.get(k,DEF.get(k))]
        if sheet_problems(s): P.append(f'{w}: {i} is not usable model sheet data'); continue
        if s['id']!=c['model_sheet'] or s['version']!=c.get('sheet_version') or s['version']!=c['version']: P.append(f"{w}: the contract says sheet {c['model_sheet']} version {c.get('sheet_version')}; the file on record is {s['id']} version {s['version']}")
        if s['character']!=w: P.append(f"{w}: the sheet on record is for {s['character']}")
        if bool(s.get('fixture'))!=bool(c.get('fixture')): P.append(f'{w}: the contract and its sheet disagree on whether this is a fixture')
        if d: P.append(f"{w}: {', '.join(d)} is not what the model sheet says")
        ok.append(f"{w}: from {i} ({s['id']} version {s['version']}, {c['sheet_sha256'][:12]})"+(' FIXTURE' if s.get('fixture') else ''))
    return P,ok
chars=lambda rig:rig.get('characters') if isinstance(rig,dict) and isinstance(rig.get('characters'),dict) else None
def usable(rig):
    """characters whose contract can be used: for them the contract judges limb length, not the limb's own average"""
    C=chars(rig) or {}; return {w for w,c in C.items() if not problems(c)}
def bones(rig,w): return SKELETONS[chars(rig)[w]['skeleton']]
def spans(frames,sid):
    """the frames a character must be measured in: per shot, every frame from its first to its last appearance"""
    by={}
    for n in frames: by.setdefault(sid(n),[]).append(n)
    return {s:[n for n in range(min(v),max(v)+1) if sid(n)==s] for s,v in by.items()}
def runs(v):
    v=sorted(v); out=[]
    for n in v:
        if out and n==out[-1][1]+1: out[-1][1]=n
        else: out.append([n,n])
    return ', '.join(f'{a}' if a==b else f'{a} to {b}' for a,b in out[:6])+(' ...' if len(out)>6 else '')
def compare(LEN,rig,present,sid,rec,N,unit=None,why_none=''):
    """LEN {(character, bone): [(frame, measured length)]} from the baked joints; present {character: [frames it is in]} -> MOV-09 records"""
    span=[0,max(0,N-1)]
    if rig is None: return [rec('MOV-09','NEEDS REVIEW','all',span,WANT,why_none or 'no rig contract was given: limbs were compared only with each figure\'s own usual length, which cannot show a limb that is wrong all the time')]
    C=chars(rig)
    if C is None: return [rec('MOV-09','NEEDS REVIEW','all',span,WANT,'the rig contract cannot be read (it needs "characters")')]
    R=[]
    for w in sorted(present):
        c=C.get(w)
        if c is None: R.append(rec('MOV-09','NEEDS REVIEW','all',span,WANT,f'{w}: no contract for this character; proportions are not invented, so its limbs were compared only with their own usual length')); continue
        p=problems(c)
        if p: R.append(rec('MOV-09','NEEDS REVIEW','all',span,WANT,f"{w}: the contract cannot be used: {'; '.join(p)}")); continue
        src=f"contract version {c['version']}, model sheet {c['model_sheet']}"
        if unit not in UNITS: R.append(rec('MOV-09','NEEDS REVIEW','all',span,WANT,f"{w}: the baked data does not say what unit it is in (one of: {', '.join(UNITS)}), so nothing can be compared with a contract in {c['unit']} ({src})")); continue
        out=[e for e in c.get('stretch',[]) if e['frames'][1]>N-1]
        if out: R.append(rec('MOV-09','NEEDS REVIEW','all',span,WANT,f"{w}: a declared stretch names frames the data does not have ({', '.join(str(e['frames']) for e in out)}; the data ends at frame {N-1}). The contract and the data do not belong together as they stand ({src})"))
        B=SKELETONS[c['skeleton']]; k=UNITS[c['unit']]/UNITS[unit]; tol=c.get('tol',.03); bad={}; used={}; gone={}; E=spans(present[w],sid); want_n=sum(len(v) for v in E.values())*len(B); got=0
        for b in B:
            rest=c['rest'][b]*c.get('scale',1)*k; M={n:d for n,d in LEN.get((w,b),[]) if num(d) and d>0}
            for s,fr in E.items():
                for n in fr:
                    if n not in M: gone.setdefault((s,b),[]).append(n); continue
                    r=M[n]/rest; got+=1
                    if abs(r-1)<=tol: continue
                    e=next((e for e in c.get('stretch',[]) if e['bone']==b and e['frames'][0]<=n<=e['frames'][1] and e.get('min',1)-tol<=r<=e['max']+tol),None)
                    if e: used.setdefault(b,[]).append(n)
                    else: bad.setdefault((s,b),[]).append((n,r))
        for s in sorted({s for s,_ in gone},key=str):
            bs=sorted(b for (s2,b) in gone if s2==s); fr=sorted({n for (s2,b),v in gone.items() if s2==s for n in v}); every=len(bs)==len(B)
            R.append(rec('MOV-09','FAIL',s,[fr[0],fr[-1]],WANT,f"{w}: {'no bone could be measured' if every else ', '.join(bs)+' could not be measured'} in frame(s) {runs(fr)}, inside the frames the character is in ({'it is absent from the data there, or a joint' if every else 'a joint'} is missing or not a finite number). What was not measured is not a pass ({src})"))
        for (shot,b),v in sorted(bad.items(),key=lambda q:(str(q[0][0]),q[0][1])):
            worst=max(v,key=lambda q:abs(q[1]-1)); R.append(rec('MOV-09','FAIL',shot,[v[0][0],v[-1][0]],WANT,f"{w}: {b} is not its declared length in {len(v)} frame(s), worst {worst[1]:.2f} times its rest length at frame {worst[0]} ({src})"))
        if not bad and not gone and not out and got==want_n and got>0: R.append(rec('MOV-09','PASS','all',span,WANT,f"{w}: all {len(B)} bones of the {c['skeleton']} schema within {tol:.0%} of their declared rest length in every one of the {want_n//len(B)} frames it is in ({got} measurements; {src})"+(''.join(f'; declared stretch used on {b} in {len(v)} frame(s)' for b,v in sorted(used.items())))+'. Whether that model sheet is the approved design is the sheet\'s own gate and the owner\'s signature, not this line'))
        elif not bad and not gone and not out: R.append(rec('MOV-09','NEEDS REVIEW','all',span,WANT,f'{w}: nothing of this character could be measured ({src})'))
    return R or [rec('MOV-09','NEEDS REVIEW','all',span,WANT,'no character is in the data, so no limb was compared with a contract')]
if __name__=='__main__':
    a=sys.argv[1:]
    if len(a)<3 or a[0]!='extract': sys.exit('usage: gates/rigcontract.py extract OUT.json SHEET.json [SHEET.json ...]')
    Path(a[1]).parent.mkdir(parents=True,exist_ok=True); Path(a[1]).write_text(json.dumps(extract(a[2:]),indent=1,sort_keys=True)+'\n'); print(f'{len(a)-2} model sheet(s) -> {a[1]}')
