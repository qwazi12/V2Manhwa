"""PARENT RECORDS (parents-1): what an exposure sheet's parents are compared with (finish/exposure.py, EXP-06).
They are made here from the locked shot plan and the files on record, never written to fit a sheet. A sheet can then only pass with
the approved design of the actor its layer draws and the movement of its own shot over the film frames it covers.
  movement(plan_path, bake_path, version)  one record per shot of the plan: the sha256 of the baked movement file, the shot id, the exact film
                                           frames the plan gives the shot ([first, last], both counted, from gates/timeline.ranges) and the
                                           actors the baked data holds inside those frames. A shot with no baked frame gives no record.
  design(set_path, sheets, panels_dir)     the record of one design set, or None and the reason. Only a set that is not a fixture and whose
                                           own check (design/provenance.py) passes is anyone's approved design.
  python3 finish/parents.py PLAN.py BAKE.json VERSION [SET.json ...]      prints the parents-1 file; exit 1 if a design set gave no record
VERSION is the registered version of the movement data (the runner's store version of the bake stage), stated by whoever registers it."""
import sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
for d in ('gates','design'):
    if str(HERE.parent/d) not in sys.path: sys.path.insert(0,str(HERE.parent/d))
FORMAT='parents-1'
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def movement(plan_path,bake_path,version):
    import planfile,timeline
    if not isinstance(version,str) or not version.strip(): raise ValueError('the movement data needs a stated version')
    P=planfile.load(str(plan_path)); G=timeline.ranges(P.SHOTS); h=sha(bake_path); F=json.loads(Path(bake_path).read_text())['frames']; R=[]
    for s in P.SHOTS:
        a,b=G[s['id']]; ns=[n for n in range(a,min(b,len(F)))]
        if b<=a or len(ns)!=b-a: continue                               # the baked data does not hold every frame of this shot: no record, so nothing can be drawn from it
        who=sorted({w for n in ns for w in F[n]['J']})
        if who: R.append(dict(type='movement',id=f"movement:{s['id']}:{h[:12]}",sha256=h,shot=s['id'],timeline=[a,b-1],actors=who,version=version))
    return R
def design(set_path,sheets=(),panels_dir=None):
    import provenance
    try: S=json.loads(Path(set_path).read_text())
    except Exception as x: return None,f'{Path(set_path).name} cannot be read ({type(x).__name__})'
    F=provenance.check(set_path,sheets,panels_dir); v=provenance.verdict(F)
    if v!='PASS': return None,f"design set {S.get('id')!r}: its own check is {v}, so it is not an approved design ("+'; '.join(f"{f['rule']} {f['verdict']}" for f in F if f['verdict']!='PASS')[:200]+')'
    if S.get('fixture') is not False or S.get('kind')!='character': return None,f"design set {S.get('id')!r} is {'a fixture' if S.get('fixture') is not False else 'not a character'}: it is nobody's approved design"
    return dict(type='design',id=f"design:{S['subject']}:{S['id']}:v{S['version']}",sha256=sha(set_path),actor=S['subject'],version=str(S['version'])),None
def records(plan_path,bake_path,version,sets=(),sheets=(),panels_dir=None):
    R=movement(plan_path,bake_path,version); why=[]
    for p in sets:
        r,w=design(p,sheets,panels_dir)
        if r: R.append(r)
        else: why.append(w)
    return dict(format=FORMAT,records=R),why
if __name__=='__main__':
    A=sys.argv[1:]
    if len(A)<3 or not Path(A[0]).is_file() or not Path(A[1]).is_file(): print('usage: python3 finish/parents.py PLAN.py BAKE.json VERSION [SET.json ...]'); sys.exit(2)
    O,why=records(A[0],A[1],A[2],A[3:]); print(json.dumps(O,indent=1))
    for w in why: print('NO RECORD:',w,file=sys.stderr)
    sys.exit(1 if why else 0)
