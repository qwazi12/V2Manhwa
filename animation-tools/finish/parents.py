"""PARENT RECORDS (parents-1): what an exposure sheet's parents are compared with (finish/exposure.py, EXP-06).
They are made here from the locked shot plan and the files on record, never written to fit a sheet. A sheet can then only pass with
the approved design of the actor its layer draws and the movement of its own shot over the film frames it covers.
  movement(plan_path, bake_path, version)  one record per shot of the plan: the sha256 of the baked movement file, the shot id, the exact film
                                           frames the plan gives the shot ([first, last], both counted, from gates/timeline.ranges) and the
                                           actors the baked data holds inside those frames, and frames_sha256: the sha256 of those frames alone
                                           (frames_sha), which stays the same when only other shots change. A shot with no baked frame gives no record.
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
def frames_sha(B,a,b):
    """the sha256 of one stretch of the baked movement alone: film frames a to b (both counted) as baked, with the heights, the frame rate and the set (places, stones) they are read with. Two movement files that differ only in other shots give the same value for this one."""
    return hashlib.sha256(json.dumps(dict(fps=B.get('fps'),unit=B.get('unit'),h=B.get('h'),hair=B.get('hair'),places=B.get('places'),stones=B.get('stones'),frames=B['frames'][a:b+1]),sort_keys=True,separators=(',',':')).encode()).hexdigest()
def _h(o): return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def actor_sha(B,a,b,actor,part='all'):
    """the sha256 of what ONE actor's drawings of a shot stand on: that actor's joints on film frames a to b, the camera of those frames, the actor's
    height and hair. It stays the same when only other actors, the set or other shots change, so those drawings need not be made again.
    part='body' leaves the hair out (the hair is driven by everything the head did before, so it can differ a little when only an earlier shot changed)."""
    J=lambda F:F['J'].get(actor) if part=='all' or F['J'].get(actor) is None else {k:v for k,v in F['J'][actor].items() if k!='hair'}
    return _h(dict(fps=B.get('fps'),unit=B.get('unit'),h=(B.get('h') or {}).get(actor),hair=(B.get('hair') or {}).get(actor),frames=[dict(t=F.get('t'),eye=F.get('eye'),look=F.get('look'),fov=F.get('fov'),roll=F.get('roll'),J=J(F)) for F in B['frames'][a:b+1]]))
def props_sha(B,a,b):
    """the sha256 of what a shot's world-prop drawings stand on: every loose thing's size, its place on film frames a to b, and the camera of those frames"""
    return _h(dict(stones=B.get('stones'),frames=[dict(eye=F.get('eye'),look=F.get('look'),fov=F.get('fov'),roll=F.get('roll'),st=F.get('st')) for F in B['frames'][a:b+1]]))
def movement(plan_path,bake_path,version):
    import planfile,timeline
    if not isinstance(version,str) or not version.strip(): raise ValueError('the movement data needs a stated version')
    P=planfile.load(str(plan_path)); G=timeline.ranges(P.SHOTS); h=sha(bake_path); B=json.loads(Path(bake_path).read_text()); F=B['frames']; R=[]
    for s in P.SHOTS:
        a,b=G[s['id']]; ns=[n for n in range(a,min(b,len(F)))]
        if b<=a or len(ns)!=b-a: continue                               # the baked data does not hold every frame of this shot: no record, so nothing can be drawn from it
        who=sorted({w for n in ns for w in F[n]['J']})
        if who: R.append(dict(type='movement',id=f"movement:{s['id']}:{h[:12]}",sha256=h,shot=s['id'],timeline=[a,b-1],actors=who,version=version,frames_sha256=frames_sha(B,a,b-1),actor_frames_sha256={w:actor_sha(B,a,b-1,w) for w in who}))
    return R
def design(set_path,sheets=(),panels_dir=None):
    import provenance
    try: S=json.loads(Path(set_path).read_text())
    except Exception as x: return None,f'{Path(set_path).name} cannot be read ({type(x).__name__})'
    F=provenance.check(set_path,sheets,panels_dir); v=provenance.verdict(F)
    if v!='PASS': return None,f"design set {S.get('id')!r}: its own check is {v}, so it is not an approved design ("+'; '.join(f"{f['rule']} {f['verdict']}" for f in F if f['verdict']!='PASS')[:200]+')'
    if S.get('fixture') is not False or S.get('kind')!='character': return None,f"design set {S.get('id')!r} is {'a fixture' if S.get('fixture') is not False else 'not a character'}: it is nobody's approved design"
    return dict(type='design',id=f"design:{S['subject']}:{S['id']}:v{S['version']}",sha256=sha(set_path),actor=S['subject'],version=str(S['version'])),None
def draft_design(view_manifest,actor,out_path):
    """a DRAFT design record for one actor from a candidate view manifest ({actor: {views:[{role,file,sha256}], neutral_expression:{file,sha256}, raw_sheet, raw_sheet_sha256, status}}),
    for private draft work before anyone has approved a design. Every picture the manifest names is read and must have the sha256 it states;
    the files are only read. Writes OUT_PATH (design-draft-1: the actor, the status as the manifest gives it, every file with its sha256, the
    sha256 of the manifest) and returns the record, marked draft. A draft record lets EXP-06 check the binding and keeps its verdict at NEEDS REVIEW."""
    vm=Path(view_manifest); M=json.loads(vm.read_text())
    if actor not in M: raise ValueError(f'the view manifest holds no actor {actor}')
    A=M[actor]; base=vm.parent; files=[]
    for role,f,h in [(v['role'],v['file'],v['sha256']) for v in A.get('views',[])]+([('neutral-expression',A['neutral_expression']['file'],A['neutral_expression']['sha256'])] if A.get('neutral_expression') else [])+([('sheet',A['raw_sheet'],A['raw_sheet_sha256'])] if A.get('raw_sheet') else []):
        p=base/f
        if not p.is_file(): raise ValueError(f'{actor}: the design picture {f} is missing')
        if sha(p)!=h: raise ValueError(f'{actor}: the design picture {f} is not the one the manifest names (its sha256 starts {sha(p)[:12]}, the manifest says {h[:12]})')
        files.append(dict(role=role,file=f,sha256=h))
    if not any(x['role'] in ('front','side','back','threequarter') for x in files): raise ValueError(f'{actor}: the manifest names no turnaround view')
    D=dict(format='design-draft-1',actor=actor,status=str(A.get('status','CANDIDATE')),approved=False,manifest=dict(file=vm.name,sha256=sha(vm)),files=files,note='a candidate nobody has approved; joint measurements are not part of it')
    out=Path(out_path); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(D,indent=1,sort_keys=True)+'\n'); h=sha(out)
    return dict(type='design',id=f'design-draft:{actor}:{h[:12]}',sha256=h,actor=actor,version='draft-'+h[:8],draft=True,status=D['status'])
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
