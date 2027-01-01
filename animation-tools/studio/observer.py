"""OBSERVERS AND REVIEWS. Who may say what a finished picture shows?

A renderer that labels its own picture is a witness about itself. An observation counts only when the studio ran an enrolled observer on the decoded picture and nothing else.
Whatever a record says about itself ("source": "observer", a name, a version) proves nothing.

  trusted(record, picture_sha256, clock, artifact, units)   -> (True or False, why). Anything not trusted is `proxy` evidence: NEEDS REVIEW, never PASS
    record          the `observed` part of a parts-2 file: {source:"observer", observer:{name, version}, parts:[...], receipt:{...}}
    picture_sha256  of the picture FILE that is being judged, taken by the caller from the bytes it read
    clock           {shot, frame, i, fps}, from the plan and the frame number, not from the record
    artifact        what the picture was made from: the `bound_to` of the frame, held against the record of the project by the caller. Not the id of the file the observation
                    itself is written in: that file's hash cannot be known before the observation is made
    units           the ids of the parts the caller is owed in this picture. A caller that does not say is not trusted
  begin(name) -> job;  finish(job, ...) -> receipt          for the launcher (studio/observe.py): it starts the process and keeps the receipt; the format is this file's
  parts_of(answer, folder)                                  what an observer answered, as the `parts` of a record
  try_out(entry, cases, launch) -> its test record
  attest(findings, reviews, ...)                            a person's signed review, for exactly the units looked at

RECEIPT observation-2: run, observer, version, picture (hash of the file), pixels (hash of what it decodes to), clock, artifact, units (exactly those owed), code (digest), depends (every
file of these tools it runs with its hash, and the versions of Python, NumPy and OpenCV), outputs (hash of the parts), execution (process ids, command, start, end, exit code).
It is trusted when all of that is what the caller and the disk say now AND this process has run that observer on that picture with that outcome. The list of runs is kept in memory
only, so a receipt written into a file or a manifest by anybody counts for nothing by itself.
ORDER  1. the picture is made and put on record with its inputs. 2. The launcher runs the observer on it: begin(), the process, parts_of(), finish(). 3. The parts-2 record is written, with the
answer and the receipt in `observed`. 4. That record is put on record. 5. The gate judges it, in the same process. The receipt therefore names what the picture was made from, never the file it is
written in. In a LATER process the launcher runs the observer again on the same pictures before the gate: the same outcome confirms the record already on file, which is not touched; another
outcome does not, and the picture is observed anew from step 3.
THE OBSERVER gets one picture, written again from its pixels, in an empty folder:  observer.py picture.png seen.json  and writes {"parts":[{id, visible_png: base64 or null, landmarks}]}.
It is not told clock, artifact, file names, owed parts or labels.

A PROCESS OF ITS OWN IS NOT PROOF OF INDEPENDENCE. It keeps labels from being handed over; it does not show that the observer sees well, that it was not built from the same labels or
the same mistake as the renderer, or that it reads nothing else on the disk. That is for its test record and for the person who enrols it to establish.

ENROLLED IS EMPTY. No observer for real drawings exists: every finger, contact and part of a real picture goes to a person. An entry is
  name: {command: [file inside these tools], version, code: digest of what is enrolled, tested: {code, controls: [...], faults: [...]}}
and counts only with a test record of its own made with that same code: at least CASES valid controls it reads rightly and CASES planted faults it reports, every one right.
Tests lend themselves a list with test_list(). It takes no file, option or environment variable, works only while the program that was started is a file in regress/, and what it
lets through is marked TEST LIST.

A REVIEW is a person's signature under exactly what they looked at: rule, entity, units, the hash of every picture, and the file with its version and fingerprint. It settles a NEEDS REVIEW for
those units and no others. It never touches a FAIL, and it never stands in for evidence that is owed and missing (lines of kind `declared`: no plate named, no colours in the plan,
no record given): those are supplied, not signed away.

Limits: none of this holds against somebody who can change these files or run code inside the runner's process."""
import sys,ast,json,base64,hashlib,os,datetime,platform,uuid
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from types import MappingProxyType
HERE=Path(__file__).resolve().parent; R=HERE.parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
import signer as SG
VERSION='obs-2'
ENROLLED=MappingProxyType({})                                        # see above: empty, and stays so until an observer has a test record
CASES=2                                                              # fewest controls, and fewest faults, in a test record (engineering choice: a floor, not a measure of quality)
SKIP={'out','archive','audit','projects'}
_test={}; _runs=set(); _code={}
class Refused(ValueError): pass
canon=lambda o:json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True)
digest=lambda o:hashlib.sha256(canon(o).encode()).hexdigest()
now=lambda:datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')

# ---------------------------------------------------------------- the code of a checker
def files_of(path,seen=None):
    """Current exact script hashes from a single verified static traversal."""
    if str(R) not in sys.path:sys.path.append(str(R))
    from studio.code_closure import FrozenClosure
    return FrozenClosure(R,SKIP).walk(path,{} if seen is None else seen,hashes=True)
def code_digest(path):
    """sha256 over the code of a script and all it imports from these tools, as it is on disk now"""
    F=files_of(path); name=lambda p:str(p.relative_to(R)) if R in p.parents else p.name
    if not F: raise Refused(f'{Path(path).name} is not a script that can be read')
    return digest(sorted([name(p),h] for p,h in F.items()))
def code_of(path):
    """the same, taken once in this process: the code this process is running"""
    k=str(Path(path).resolve())
    if k not in _code: _code[k]=code_digest(k)
    return _code[k]

def _dependency_path(path,root):
    """Exact local, nonsymlink dependency path, with no implicit imports."""
    root=Path(root).resolve();p=Path(path)
    if not p.is_absolute():p=root/p
    try:rel=p.relative_to(root)
    except ValueError:raise Refused('checker dependency outside studio root')
    if not rel.parts or any(x in ('..','.') for x in rel.parts):raise Refused('invalid checker dependency path')
    q=root
    for part in rel.parts:
        q=q/part
        if q.is_symlink():raise Refused('symbolic checker dependency path')
    if not q.is_file() or q.resolve()!=q:raise Refused('missing or invalid checker dependency '+str(rel))
    if q.suffix not in ('.py','.json'):raise Refused('unsupported static checker dependency format '+str(rel))
    return q

def dependency_fingerprint(path,*,root=R):
    """Python code identity or fresh strictly decoded static JSON identity."""
    q=_dependency_path(path,root)
    if q.suffix=='.py':return code_of(q)
    rel=q.relative_to(Path(root).resolve())
    def pairs(rows):
        d={}
        for name,value in rows:
            if name in d:raise Refused('duplicate static JSON checker dependency field')
            d[name]=value
        return d
    def bad(c):raise Refused('nonfinite static JSON checker dependency')
    # Ensure the exact bytes read, their hash and declared schema metadata
    # agree. No observed byte count or path label substitutes for the hash.
    try:
        raw=q.read_bytes();obj=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad)
    except (OSError,UnicodeError,ValueError) as e:raise Refused('invalid static JSON checker dependency '+str(rel)) from e
    if not isinstance(obj,dict) or not isinstance(obj.get('format'),str) or not obj['format'].strip():raise Refused('static checker JSON requires explicit format')
    version=obj.get('version')
    if version is not None and (type(version) not in (str,int) or version==''):raise Refused('invalid static checker JSON version')
    return dict(kind='static-json',sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),format=obj['format'],version=version)

def dependency_fingerprints(paths,*,root=R):
    """One verified multi-entry traversal for new process code identities.

    Retain exactly the existing per-script code_of() digest and cache
    semantics. The new traversal shares only verified current source reads;
    static JSON stays uncached and must be unchanged during this transaction.
    """
    from studio.code_closure import FrozenClosure
    exact={key:_dependency_path(key,root) for key in paths}
    def identity(q):
        try:
            st=q.stat()
            return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_mode)
        except OSError as e:raise Refused('checker dependency unavailable during batch') from e
    stamps={key:identity(q) for key,q in exact.items()}
    static={key:dependency_fingerprint(q,root=root) for key,q in exact.items() if q.suffix=='.json'}
    missing=list(dict.fromkeys(str(q) for q in exact.values() if q.suffix=='.py' and str(q) not in _code))
    if missing:
        name=lambda p:str(p.relative_to(R)) if R in p.parents else p.name
        found=FrozenClosure(R,SKIP).walk_many(missing,hashes=True)
        new={path:digest(sorted([name(p),h] for p,h in files.items())) for path,files in zip(missing,found) if files}
        if set(new)!=set(missing):raise Refused('missing checker code identity in batch')
    else:new={}
    # Do not populate the process code cache after a failed dependency check.
    for key,q in exact.items():
        if _dependency_path(key,root)!=q:raise Refused('checker dependency path changed during batch')
        if key in static and dependency_fingerprint(q,root=root)!=static[key]:
            raise Refused('static checker dependency changed during batch')
        if identity(q)!=stamps[key]:
            raise Refused('checker dependency identity changed during batch')
    _code.update(new)
    return {key:static[key] if key in static else _code[str(q)] for key,q in exact.items()}

# ---------------------------------------------------------------- who is enrolled
def _testing(): f=getattr(sys.modules.get('__main__'),'__file__',None); return bool(f) and Path(f).resolve().parent==R/'regress'
@contextmanager
def test_list(entries):
    """lend a list of observers to a test: {name: entry}"""
    if not _testing(): raise Refused('a test list of observers can be used only by a program in regress/')
    _test.update(entries)
    try: yield
    finally: _test.clear()
def script_of(entry): return (R/entry['command'][0]).resolve()       # an absolute path stays as it is
def depends_on(script):
    """everything the answer of an observer hangs on that can be named: its files with their hashes, and the versions of the libraries"""
    import cv2,numpy
    return dict(files={(str(p.relative_to(R)) if R in p.parents else p.name):h for p,h in files_of(script).items()},python=platform.python_version(),numpy=numpy.__version__,cv2=cv2.__version__)
def untested(entry):
    """why the test record of an entry does not count, or ''"""
    t=entry.get('tested')
    if not isinstance(t,dict): return 'it has no test record'
    if t.get('code')!=entry.get('code'): return 'its test record is of other code'
    for k in('controls','faults'):
        rows=t.get(k); ids=[r.get('id') for r in rows if isinstance(r,dict)] if isinstance(rows,list) else []
        if len(set(ids))<CASES: return f'its test record has {len(set(ids))} {k}; {CASES} is the least'
        wrong=[r['id'] for r in rows if r.get('right') is not True or not r.get('picture') or not r.get('answer')]
        if wrong: return f"in its test record it is wrong on {', '.join(map(str,wrong[:4]))}"
    return ''
def enrollment(name):
    """Structured source: real, test, unavailable. No caller text can turn fixture into enrollment."""
    e=ENROLLED.get(name); lent=e is None and name in _test and _testing(); e=_test[name] if lent else e
    if e is None: return dict(entry=None,origin='unavailable',reason='its observer is not enrolled')
    why=untested(e); s=script_of(e)
    if not why and not lent and R not in s.parents: why='it is not a file of these tools'
    if not why and (not s.is_file() or code_digest(s)!=e['code']): why='its code is not the code that was enrolled'
    return dict(entry=None,origin='unavailable',reason=f'its observer may not be used: {why}') if why else dict(entry=e,origin='test' if lent else 'real',reason=name)
def enrolled(name):
    """Legacy tuple compatibility; authority code uses enrollment()."""
    x=enrollment(name);return x['entry'],('TEST LIST: ' if x['origin']=='test' else '')+x['reason']

# ---------------------------------------------------------------- a run
def _clock(c): return dict(shot=c.get('shot'),frame=c.get('frame'),i=c.get('i'),fps=str(Fraction(*c['fps']) if isinstance(c.get('fps'),(list,tuple)) else Fraction(c['fps'])))
def _job(name,e): s=script_of(e); return dict(name=name,version=str(e['version']),script=str(s),command=list(e['command'][1:]),code=code_digest(s),depends=depends_on(s),start=now())
def begin(name):
    """before the process is started. Raises Refused for an observer that is not enrolled, or has no test record"""
    e,why=enrolled(name)
    if e is None: raise Refused(f'{name}: {why}')
    return _job(name,e)
def finish(job,picture,pixels,clock,artifact,units,parts,pid,exit):
    """after it ended. picture: the bytes of the file; pixels: the bytes it decodes to; parts: what will stand in the record (parts_of). -> the receipt"""
    if exit!=0: raise Refused(f'the observer stopped with an error ({exit})')
    if code_digest(job['script'])!=job['code']: raise Refused('the observer was changed while it ran')
    r=dict(format='observation-2',run=uuid.uuid4().hex,observer=job['name'],version=job['version'],picture=hashlib.sha256(picture).hexdigest(),pixels=hashlib.sha256(pixels).hexdigest(),clock=_clock(clock),artifact=digest(artifact),
        units=sorted(set(units)),code=job['code'],depends=job['depends'],outputs=digest(parts),execution=dict(runner=os.getpid(),observer=pid,command=[Path(job['script']).name]+job['command'],start=job['start'],end=now(),exit=exit))
    _runs.add(_outcome(r)); return r
def _outcome(r): return digest({k:v for k,v in r.items() if k not in('run','execution')})      # what two runs of one observer on one picture have to have in common
def registered_mask_ref(folder,ref,raw):
    """Bind observer-produced bytes to an already registered exact root-relative
    path. Caller supplies only independently verified selected mask refs. No
    post-hoc rewriting of prior receipts, no path read outside project root.
    """
    if not isinstance(ref,dict) or set(ref)!={'path','sha256'} or not isinstance(ref['path'],str):raise Refused('invalid independently registered mask ref')
    root=Path(folder).resolve();rel=Path(ref['path']);p=root/rel
    if rel.is_absolute() or '..' in rel.parts or ref['path']!=rel.as_posix() or p.resolve()!=p or not p.is_relative_to(root) or any(q.is_symlink() for q in (p,*p.parents)):raise Refused('registered mask path escapes exact current root')
    h=hashlib.sha256(raw).hexdigest()
    if ref['sha256']!=h or not p.is_file() or p.read_bytes()!=raw:raise Refused('observer output disagrees with independently registered mask bytes')
    return dict(ref)

def parts_of(answer,folder,*,registered_masks=None):
    """Legacy writes masks into folder/seen. Root-record mode verifies exact
    existing mask refs and emits those canonical paths in a NEW receipt; the
    independent observer never receives the IDs, paths or mask data from caller.
    """
    out=[]; used=set()
    if registered_masks is None:(Path(folder)/'seen').mkdir(parents=True,exist_ok=True)
    elif not isinstance(registered_masks,dict):raise Refused('exact registered observer mask mapping required')
    for o in answer['parts']:
        ref=None;ident=str(o['id'])
        if o.get('visible_png'):
            raw=base64.b64decode(o['visible_png']); h=hashlib.sha256(raw).hexdigest()
            if registered_masks is None:
                f=f'seen/{h[:20]}.png'; (Path(folder)/f).write_bytes(raw); ref=dict(path=f,sha256=h)
            else:
                if ident not in registered_masks or ident in used:raise Refused('observer mask part absent or duplicated in independent registered mapping')
                ref=registered_mask_ref(folder,registered_masks[ident],raw);used.add(ident)
        out.append(dict(id=ident,amodal=None,visible=ref,landmarks=o.get('landmarks') or {}))
    if registered_masks is not None and used!=set(registered_masks):raise Refused('independently registered mask roster differs from actual observer output')
    return out
def trusted(record,picture_sha256,clock,artifact,units=None):
    """-> (bool, why). See the top of this file."""
    if not isinstance(record,dict) or record.get('source')!='observer': return False,'it was labelled by the renderer, not seen by an observer'
    r=record.get('receipt')
    if not isinstance(r,dict) or r.get('format')!='observation-2': return False,'it calls itself an observer and has no receipt of a run'
    try:
        if units is None: return False,'the caller did not say which parts it is owed'
        if r.get('picture')!=picture_sha256: return False,'its observer looked at another picture'
        if canon(r.get('clock'))!=canon(_clock(clock)): return False,'its observer looked at another moment'
        if r.get('artifact')!=digest(artifact): return False,'its observer looked at a picture made from other versions'
        if r.get('units')!=sorted(set(units)): return False,'its observer was run for other parts than the ones owed here'
        e,who=enrolled(r.get('observer'))
        if e is None: return False,who
        if r.get('code')!=e['code'] or r.get('depends')!=depends_on(script_of(e)): return False,'its observer, or something it depends on, has changed since'
        if r.get('outputs')!=digest(record.get('parts')): return False,'the parts are not the ones its observer gave'
        if _outcome(r) not in _runs: return False,'this process has not run that observer on that picture with that outcome: it has to be run again'
    except (TypeError,ValueError,KeyError,ZeroDivisionError) as x: return False,f'the record cannot be read ({type(x).__name__}: {x})'
    return True,who
def try_out(entry,cases,launch):
    """run an observer that is not enrolled yet on made-up cases -> its test record. cases: [(id, 'control' or 'fault', bytes of a picture, right)], right(parts)
    says whether it read the picture rightly (for a fault: whether it shows the fault). launch(job, bytes) -> the answer. Nothing it returns here can be trusted: no receipt is made."""
    job=_job('trial',entry); out=dict(code=job['code'],controls=[],faults=[])
    for i,kind,raw,right in cases: A=launch(job,raw); out[dict(control='controls',fault='faults')[kind]].append(dict(id=i,picture=hashlib.sha256(raw).hexdigest(),answer=digest(A),right=bool(right({p['id']:p for p in A['parts']}))))
    return out

# ---------------------------------------------------------------- a person's signed review
def spread_out(U):
    """[[0, 3], 'x'] -> {0, 1, 2, 3, 'x'}"""
    out=set()
    for u in U or []: out|=set(range(u[0],u[1]+1)) if isinstance(u,(list,tuple)) else {u}
    return out
def review_of(f,project=''):
    """what a person signs to settle the finding f. Leave out the units that were not looked at, and their pictures."""
    e=f['evidence']; U=sorted(spread_out(f['units'])|spread_out(f['missing_units']),key=str)
    # A displayed frame number is not a time. Bind the rate and optional native
    # clock evidence as well as the exact artifact and checker. Old signatures
    # without this scope must be made again, never silently upgraded.
    return dict(action='review',review_format='review-2',project=project,rule=f['rule'],entity=f['entity'],shot=f['shot'],rate=f.get('rate'),clock=f.get('clock'),source_ticks=f.get('source_ticks'),fault=f.get('fault',''),unit=f['unit'],units=U,pictures={str(u):f['pictures'][str(u)] for u in U if str(u) in f.get('pictures',{})},decision='accepted',
        **{k:e.get(k) for k in('artifact','version','fingerprint','sha256','checker','checker_version','checker_sha256')})
def sign_review(facts,person): facts=dict(facts,ns=SG.NS,signer=person.principal,key_id=person.id,at=now(),event=uuid.uuid4().hex); return dict(facts,sig=person.sign(SG.canon(facts)))
def attest(findings,reviews,trust=None,project=''):
    """the findings, with every NEEDS REVIEW that signed reviews cover in full turned into a PASS of kind `reviewed`. One that is covered in part stays, and says what is left."""
    good=[]
    for r in reviews or []:
        if not isinstance(r,dict) or not r.get('sig') or r.get('decision')!='accepted' or r.get('action')!='review': continue
        try: SG.verify({k:v for k,v in r.items() if k!='sig'},r['sig'],Path(trust or SG.TRUST),'reviewer'); good.append(r)
        except (SG.Refused,TypeError,ValueError): pass
    out=[]
    for f in findings:
        if f['verdict']!='NEEDS REVIEW' or f['evidence']['kind']=='declared': out.append(f); continue
        want=review_of(f,project); owed=set(want['units']); done=set(); by=[]
        for r in good:
            if any(r.get(k)!=v for k,v in want.items() if k not in('units','pictures')): continue
            seen={u for u in r.get('units') or [] if type(u) in(int,str) and u in owed and want['pictures'].get(str(u)) and (r.get('pictures') or {}).get(str(u))==want['pictures'][str(u)]}
            if seen: done|=seen; by.append(r)
        if not done: out.append(f); continue
        left=owed-done; e=dict(f['evidence'],reviewer=sorted({r['signer'] for r in by}),reviews=sorted(r['event'] for r in by))
        if left: out.append(dict(f,units=sorted(done,key=str),missing_units=sorted(left,key=str),observed=f"{f['observed']} [reviewed on {len(done)} of {len(owed)}; still to be looked at: {', '.join(map(str,sorted(left,key=str)[:8]))}]",evidence=e))
        else: out.append(dict(f,verdict='PASS',units=sorted(done,key=str),missing_units=[],observed=f"{f['observed']} [looked at and accepted by {', '.join(e['reviewer'])}]",evidence=dict(e,kind='reviewed')))
    return out
