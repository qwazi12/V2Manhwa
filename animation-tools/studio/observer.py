"""OBSERVERS. Who may say what a finished picture shows?

A renderer that labels its own picture is a witness about itself. An observation counts only when the studio ran the observer, in a process of its own, on the
decoded picture and nothing else. Whatever a record says about itself ("source": "observer", a name, a version) proves nothing.

  observe(observer, picture, clock, artifact, out)          runs an ENROLLED observer and returns the record
  trusted(record, picture_sha256, clock, artifact)          -> (True or False, why). Anything not trusted is `proxy` evidence: NEEDS REVIEW, never PASS

    record          the `observed` part of a parts-2 file: {source:"observer", observer:{name, version}, parts:[...], receipt:{...}}
    picture_sha256  of the picture FILE that is being judged, taken by the caller from the bytes it read
    clock           {fps:[n, d], frame, i, shot}, from the plan and the frame number, not from the record
    artifact        what the picture was made from, as the caller knows it from the record of the project: any JSON value, compared whole (id, version, fingerprint, hashes)

trusted() holds only when all of this is so: the receipt names this picture, this clock and this artifact; the code that ran (the file and everything of these tools it
imports) has a digest in ENROLLED; the parts are the ones it gave; and THIS process ran it. The list of runs is kept in memory only, so a receipt written into a file by
anybody counts for nothing: in another process the observer is run again.
The observer gets the size and the raw pixels on standard input. It is not told clock, artifact, names of files, expected parts or labels, and starts in an empty folder with an
empty environment and without the paths of these tools. It writes {"parts":[{id, visible_png: base64 or null, landmarks}]}.

ENROLLED IS EMPTY. No observer for real drawings exists: every finger, contact and part of a real picture goes to a person. Enrolling one is a reviewed change of this file.
Tests lend themselves a list with test_list(). It takes no file, option or environment variable, works only while the program that was started is a file in regress/, and
what it lets through is marked TEST LIST.
Limits: this does not hold against somebody who can change these files or run code inside the runner's process. The observer's process is not walled off from the disk: that it reads nothing but
its input is for the reviewer who enrols it to establish. The installed libraries (numpy, OpenCV) are not part of the digest."""
import sys,ast,json,base64,hashlib,subprocess,tempfile,uuid
from contextlib import contextmanager
from pathlib import Path
from types import MappingProxyType
R=Path(__file__).resolve().parent.parent
ENROLLED=MappingProxyType({})                                        # {digest of the observer's code: name}
SKIP={'out','archive','audit','projects'}
_test={}; _runs={}; _code={}
class Refused(ValueError): pass
canon=lambda o:json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True)
digest=lambda o:hashlib.sha256(canon(o).encode()).hexdigest()

# ---------------------------------------------------------------- the code of a checker
def files_of(path,seen=None):
    """a script and every script of these tools it imports, all the way down (the rule of studio/run.py closure, which this module cannot import: run.py imports the gates)"""
    seen={} if seen is None else seen; p=Path(path).resolve()
    if p in seen or p.suffix!='.py' or not p.is_file(): return seen
    raw=p.read_bytes(); seen[p]=hashlib.sha256(raw).hexdigest(); T=ast.parse(raw)
    names={a.name.split('.')[0] for n in ast.walk(T) if isinstance(n,ast.Import) for a in n.names}|{n.module.split('.')[0] for n in ast.walk(T) if isinstance(n,ast.ImportFrom) and n.module}
    for d in [p.parent]+sorted(x for x in R.iterdir() if x.is_dir() and x.name not in SKIP and not x.name.startswith('.')):
        for n in sorted(names): files_of(d/f'{n}.py',seen)
    return seen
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

# ---------------------------------------------------------------- who is enrolled
def _testing(): f=getattr(sys.modules.get('__main__'),'__file__',None); return bool(f) and Path(f).resolve().parent==R/'regress'
@contextmanager
def test_list(digests):
    """lend a list of observers to a test: {digest: name}"""
    if not _testing(): raise Refused('a test list of observers can be used only by a program in regress/')
    _test.update(digests)
    try: yield
    finally: _test.clear()
def enrolled(code):
    """-> the name it is enrolled under, or None"""
    return ENROLLED.get(code) or (f'TEST LIST: {_test[code]}' if code in _test and _testing() else None)

# ---------------------------------------------------------------- a run
def observe(observer,picture,clock,artifact,out,timeout=120):
    """run an enrolled observer on the bytes of one picture file. Its masks are written to the folder `out`, with paths relative to it."""
    import cv2,numpy as np
    code=code_digest(observer); who=enrolled(code)
    if not who: raise Refused(f'{Path(observer).name} is not enrolled as an observer')
    im=cv2.imdecode(np.frombuffer(picture,np.uint8),cv2.IMREAD_COLOR)
    if im is None: raise Refused('the picture does not decode')
    with tempfile.TemporaryDirectory() as d: p=subprocess.run([sys.executable,'-I',str(Path(observer).resolve())],input=f'{im.shape[1]} {im.shape[0]}\n'.encode()+im.tobytes(),capture_output=True,cwd=d,env={'PATH':'/usr/bin:/bin'},timeout=timeout)
    if p.returncode: raise Refused(f'the observer stopped with an error ({p.returncode})')
    if code_digest(observer)!=code: raise Refused('the observer was changed while it ran')
    run=uuid.uuid4().hex; h=hashlib.sha256(picture).hexdigest(); parts=[]; (Path(out)/'seen').mkdir(parents=True,exist_ok=True)
    for k,o in enumerate(json.loads(p.stdout)['parts']):
        ref=None
        if o.get('visible_png'): raw=base64.b64decode(o['visible_png']); f=f'seen/{run[:12]}-{k}.png'; (Path(out)/f).write_bytes(raw); ref=dict(path=f,sha256=hashlib.sha256(raw).hexdigest())
        parts.append(dict(id=str(o['id']),amodal=None,visible=ref,landmarks=o.get('landmarks') or {}))
    rec=dict(source='observer',observer=dict(name=who,version=code[:12]),parts=parts,receipt=dict(format='observation-1',run=run,picture=h,clock=clock,artifact=digest(artifact),code=code))
    _runs[run]=digest(rec); return rec
def trusted(record,picture_sha256,clock,artifact):
    """-> (bool, why). See the top of this file."""
    if not isinstance(record,dict) or record.get('source')!='observer': return False,'it was labelled by the renderer, not seen by an observer'
    r=record.get('receipt')
    if not isinstance(r,dict) or r.get('format')!='observation-1': return False,'it calls itself an observer and has no receipt of a run'
    try:
        if r.get('picture')!=picture_sha256: return False,'its observer looked at another picture'
        if canon(r.get('clock'))!=canon(clock): return False,'its observer looked at another moment'
        if r.get('artifact')!=digest(artifact): return False,'its observer looked at a picture made from other versions'
        who=enrolled(r.get('code'))
        if not who: return False,'its observer is not enrolled'
        if _runs.get(r.get('run'))!=digest(record): return False,'this process did not run that observer, or the record was changed since: the observer has to be run again'
    except TypeError as x: return False,f'the record cannot be read ({x})'
    return True,who
