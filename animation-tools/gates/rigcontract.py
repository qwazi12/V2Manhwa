"""RIG CONTRACT: what a character's limbs are declared to measure, so that a limb that is wrong ALL the time can be seen.
The movement gate's MOV-08 compares a limb with its own usual length, which cannot see that. MOV-09 compares it with this contract.
A plan gives it as RIG = {"characters": {ID: contract}}. One contract:
  {"format": "rig-contract-1", "version": 1,            # raise the version whenever a number changes
   "model_sheet": "ID of the model sheet these numbers were taken from",   # required. Numbers are never invented here.
   "unit": "m", "scale": 1.0,                           # rest lengths are multiplied by scale (a child, a giant)
   "skeleton": {"Lupper": ["Lsh","Lelbow"], ...},       # bone -> the two baked joints it joins (default: the humanoid below)
   "rest": {"Lupper": .31, "Rupper": .31, "Lfore": ..., "Lthigh": ..., "Lshin": ..., and the R side},   # left and right are separate
   "tol": 0.03,                                         # how far a measured bone may be from rest (at most 0.10)
   "stretch": [{"bone": "Lfore", "frames": [first, last], "min": 1.0, "max": 1.25, "reason": "why this is the design"}]}
A stretch entry is the only way a limb may leave its rest length: a declared, bounded, dated exception. Anything else is a FAIL.
No contract, no contract for a character, or a contract that cannot be read or names no model sheet: NEEDS REVIEW, never PASS.
This check does not decide whether the model sheet is approved; that is the sheet's own gate and a person's decision."""
import math
FORMAT='rig-contract-1'; HUMANOID={s+n:[s+a,s+b] for s in 'LR' for n,(a,b) in dict(upper=('sh','elbow'),fore=('elbow','hand'),thigh=('hip','knee'),shin=('knee','ankle')).items()}
WANT='every limb measures its declared rest length (a versioned rig contract taken from a model sheet), except where the contract declares a stretch'
num=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def problems(c):
    """why this contract cannot be used; empty when it can"""
    if not isinstance(c,dict): return ['it is not a contract']
    P=[]
    if c.get('format')!=FORMAT: P.append(f'format is not {FORMAT}')
    if not (isinstance(c.get('version'),int) and not isinstance(c.get('version'),bool) and c['version']>=1): P.append('no version number')
    if not (isinstance(c.get('model_sheet'),str) and c['model_sheet'].strip()): P.append('it names no model sheet, so its numbers have no source')
    if not (num(c.get('scale',1)) and c.get('scale',1)>0): P.append('scale is not a positive number')
    if not (num(c.get('tol',.03)) and 0<c.get('tol',.03)<=.10): P.append('tolerance must be above 0 and at most 0.10')
    sk=c.get('skeleton',HUMANOID); rest=c.get('rest')
    if not (isinstance(sk,dict) and sk and all(isinstance(v,list) and len(v)==2 and all(isinstance(x,str) for x in v) for v in sk.values())): P.append('the skeleton does not say which two joints each bone joins'); sk={}
    if not isinstance(rest,dict): P.append('no rest lengths'); rest={}
    for b in sk:
        if not (num(rest.get(b)) and rest[b]>0): P.append(f'no rest length for {b}')
    for e in c.get('stretch',[]) if isinstance(c.get('stretch',[]),list) else [None]:
        ok=isinstance(e,dict) and e.get('bone') in sk and isinstance(e.get('frames'),list) and len(e['frames'])==2 and all(isinstance(x,int) for x in e['frames']) and e['frames'][0]<=e['frames'][1] and num(e.get('max')) and num(e.get('min',1)) and 0<e.get('min',1)<=1<=e['max']<=3 and isinstance(e.get('reason'),str) and e['reason'].strip()
        if not ok: P.append('a stretch entry is incomplete (bone, first and last frame, bounds around 1, and the reason)')
    return P
chars=lambda rig:rig.get('characters') if isinstance(rig,dict) and isinstance(rig.get('characters'),dict) else None
def usable(rig):
    """characters whose contract can be used: for them the contract judges limb length, not the limb's own average"""
    C=chars(rig) or {}; return {w for w,c in C.items() if not problems(c)}
def bones(rig,w): return chars(rig)[w].get('skeleton',HUMANOID)
def compare(LEN,rig,who,sid,rec,N):
    """LEN {(character, bone): [(frame, measured length)]} from the baked joints -> MOV-09 records"""
    span=[0,max(0,N-1)]
    if rig is None: return [rec('MOV-09','NEEDS REVIEW','all',span,WANT,'no rig contract was given: limbs were compared only with each figure\'s own usual length, which cannot show a limb that is wrong all the time')]
    C=chars(rig)
    if C is None: return [rec('MOV-09','NEEDS REVIEW','all',span,WANT,'the rig contract cannot be read (it needs "characters")')]
    R=[]
    for w in sorted(who):
        c=C.get(w)
        if c is None: R.append(rec('MOV-09','NEEDS REVIEW','all',span,WANT,f'{w}: no contract for this character; proportions are not invented, so its limbs were compared only with their own usual length')); continue
        p=problems(c)
        if p: R.append(rec('MOV-09','NEEDS REVIEW','all',span,WANT,f"{w}: the contract cannot be used: {'; '.join(p)}")); continue
        tol=c.get('tol',.03); bad={}; used={}; seen=0
        for b in c.get('skeleton',HUMANOID):
            rest=c['rest'][b]*c.get('scale',1)
            for n,d in LEN.get((w,b),[]):
                r=d/rest; seen+=1
                if abs(r-1)<=tol: continue
                e=next((e for e in c.get('stretch',[]) if e['bone']==b and e['frames'][0]<=n<=e['frames'][1] and e.get('min',1)-tol<=r<=e['max']+tol),None)
                if e: used.setdefault(b,[]).append(n)
                else: bad.setdefault((sid(n),b),[]).append((n,r))
        src=f"contract version {c['version']}, model sheet {c['model_sheet']}"
        if not seen: R.append(rec('MOV-09','NEEDS REVIEW','all',span,WANT,f'{w}: none of the contract\'s bones could be measured in the baked joints ({src})')); continue
        for (shot,b),v in sorted(bad.items()):
            worst=max(v,key=lambda q:abs(q[1]-1)); R.append(rec('MOV-09','FAIL',shot,[v[0][0],v[-1][0]],WANT,f"{w}: {b} is not its declared length in {len(v)} frame(s), worst {worst[1]:.2f} times its rest length at frame {worst[0]} ({src})"))
        if not bad: R.append(rec('MOV-09','PASS','all',span,WANT,f"{w}: every limb within {tol:.0%} of its declared rest length in {seen} measurements ({src})"+(''.join(f'; declared stretch used on {b} in {len(v)} frame(s)' for b,v in sorted(used.items())))+'. Whether that model sheet is approved is not decided here'))
    return R
