"""PRODUCTION MANIFEST: the one record of what exists, what it was made from, what was checked, and what may be released.
Nothing is approved by being on disk. A file may go into a release only if it is registered, unchanged since it was checked,
built from unchanged inputs, and every gate its kind requires has a PASS for this exact version under the current rules.

IDENTITY. Every registered version has a fingerprint made from: kind, file bytes, every input's fingerprint AND version number, shot,
frame range, draft flag. An input that was changed and changed back has a new version number, so whatever was made from it is stale.
A verdict or a person's decision counts only for the version number AND fingerprint it was recorded against, and only under the rule
version the policy asks for now. So none of these can reuse an old approval: the same bytes re-registered after an input changed,
a file changed and changed back, a gate whose rules moved on, or a record edited by hand.

POLICY (passed to problems/guard/promote):  dict(gates={kind:{gate:rule_version}}, raw=[kinds that are raw inputs and need no gate])
A kind the policy does not name, or one with no gates that is not declared raw, is blocked. Fail closed.

FINDINGS. Every non-PASS line of evidence is a finding with its own id (rule/shot/frames/hash of what was observed).
A NEEDS REVIEW verdict is cleared only when each of its findings has been resolved by an enrolled person, SIGNED with their key
(studio/signer.py), with a reason and evidence. A typed name is not a signature and settles nothing.
One decision never covers another finding, another version, or a finding that appears later. A FAIL is fixed, never resolved.
Findings and decisions are read from the verdict recorded under the rule version the policy requires. A verdict recorded under any
other rule version neither clears nor hides them.

  m=Manifest('film/manifest.json')
  m.source(origin='...', authorised=False)
  m.register('bake','bake','../grey3d/bake.json')
  m.register('sheet:V_pair1','sheet','sheets/V_pair1.png',parents=['bake'],shot='V',frames=[617,648])
  m.record('sheet:V_pair1','sheet','PASS',evidence=[{'rule':..,'verdict':'PASS','observed':..}],rule_version='sheet-1')
  m.findings('bake','blocking')                           open findings of the current version
  m.resolve('bake','blocking',finding_id,by=Signer(key_path,name),reason='...',evidence='what was looked at')
  guard(m,ids,POLICY,mode,witness)                        mode 'release' stops on any problem; mode 'draft' returns them

RELEASE NEVER READS A MACHINE VERDICT FROM THE RECORD. guard(...,'release') and promote() need a witness: a function
witness(artifact, version, fingerprint, gate, rule_version) that returns the verdict the calling process found by running that check
itself on exactly that version, or None. It is asked for every machine gate of every file in the set and of everything those were
made from. No witness, or None for a gate: UNVERIFIED. A record that says something else than the check found: RECORD DIFFERS.
The runner (studio/run.py --release) is the one caller that has such a witness (studio/gateset.py fills it as it runs each check).
A tool that calls guard or promote the old way, with whatever PASS is written in the record, releases nothing.

WRITES. Every change is one transaction: take the exclusive lock, read the file as it is on disk NOW, apply the one change, write a
temporary file, flush it to disk, and swap it in. Two tools writing at once can neither lose each other's records nor leave half a file.
A tool that cannot get the lock in LOCK_WAIT seconds stops with an error; it never writes without it.

PEOPLE. policy['human']={gate: role} names the gates only a person answers (the owner's playback, a reviewer's look). Such a verdict,
every resolution, and the source's release permission count only while their signature verifies against the pinned trust registry and
the signer holds a role that may take that decision. They are verified again every time a release is judged, from the record as it
stands: a decision copied elsewhere, edited, replayed, or signed by a key that is unknown, revoked or of the wrong role does not count.

Problem codes: UNREGISTERED, MISSING FILE, CHANGED, RECORD CHANGED, STALE INPUT, CYCLE, UNKNOWN KIND, NO REQUIREMENTS, NO VERDICT,
STALE VERDICT, NO EVIDENCE, FAIL, NEEDS REVIEW, DRAFT, NOT AUTHORISED, UNSIGNED, BAD SIGNATURE, NOT BUILT, UNVERIFIED, RECORD DIFFERS."""
import json,hashlib,os,datetime,fcntl,time,contextlib,uuid,sys,stat; from pathlib import Path
# Single live authority object for historical CLI and package imports.
if __name__ in ('manifest','studio.manifest'):
    _authority_module=sys.modules[__name__]
    for _authority_alias in ('manifest','studio.manifest'):
        if _authority_alias in sys.modules and sys.modules[_authority_alias] is not _authority_module:
            raise RuntimeError('duplicate studio authority module: '+_authority_alias)
        sys.modules[_authority_alias]=_authority_module
sys.path.insert(0,str(Path(__file__).resolve().parent)); import signer as SG
from findings import reason_of
LOCK_WAIT=30
SOURCE_RULE='source-permission-2'; DELIVERY_KINDS=frozenset({'film'}); DELIVERY_GATES=frozenset({'timeline','final-decoded','sequence','shot','continuity','audiovisual-review','playback'})
SCHEMA=2; VERDICTS=('PASS','FAIL','NEEDS REVIEW','NOT APPLICABLE')
class Blocked(SystemExit):
    def __init__(s,problems):
        s.problems=problems; super().__init__('BLOCKED, nothing was written:\n'+'\n'.join(f"  {p['code']:16}{p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '')+f"  {p['detail']}" for p in problems))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def fingerprint(kind,sha256,parents,shot,frames,draft,draws=None,guard_parents=None):
    facts=[kind,sha256,sorted((p['id'],p['fp'],p['version']) for p in parents),shot,frames,bool(draft)]
    # Preserve existing hashes for artifacts without a drawn identity; otherwise
    # side/actor/part are part of the signed immutable artifact fingerprint.
    if draws is not None: facts.append({'draws':draws})
    # Separate guards are required dependencies but not selected data roles.
    # Empty/absent guard list preserves the exact historical fingerprint.
    if guard_parents:
        facts.append({'guard_parents':sorted((p['id'],p['fp'],p['version'],p['sha256']) for p in guard_parents)})
    return hashlib.sha256(json.dumps(facts,sort_keys=True).encode()).hexdigest()
def dependency_refs(a):
    """Exact direct selected and guard refs for security traversal only.
    Role-specific readers continue to use a['parents'] exclusively.
    Malformed, repeated or doubly classified references never count.
    """
    selected=a['parents'];guards=a.get('guard_parents',[])
    if type(selected) is not list or type(guards) is not list:raise ValueError('invalid selected/guard dependency lists')
    seen=set()
    for r in selected+guards:
        if not isinstance(r,dict) or set(r)!={'id','version','fp','sha256'}:raise ValueError('invalid immutable dependency reference')
        i=r['id']
        if not isinstance(i,str) or not i or i in seen or type(r['version']) is not int or r['version']<=0:raise ValueError('duplicate/invalid selected or guard dependency identity')
        seen.add(i)
        for k in ('fp','sha256'):
            if not isinstance(r[k],str) or len(r[k])!=64 or any(x not in '0123456789abcdef' for x in r[k]):raise ValueError('invalid immutable dependency hash')
    return selected+guards

def record_fingerprint(a):
    dependency_refs(a)
    return fingerprint(a['kind'],a['sha256'],a['parents'],a.get('shot'),a.get('frames'),a.get('draft'),a.get('draws'),a.get('guard_parents'))

def finding_id(e):
    fr=e.get('frames'); fr='-'.join(map(str,fr)) if isinstance(fr,(list,tuple)) else 'all'
    # Typed findings carry complete scope (rate/sample, exact units, required
    # evidence, tool digest). A signature on one finding must not settle another.
    if e.get('key') and not e.get('legacy'):
        body={k:v for k,v in e.items() if k!='finding'}
        h=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()[:24]
        return f"{e.get('rule','?')}/{e.get('shot','all')}/{fr}/{h}"
    of=str(e.get('observed','')); who={k:e[k] for k in('entity','unit','units') if e.get(k) not in(None,'',[],())} if not e.get('legacy') else {}      # a line from a gate that does not say what it judged keeps the id it always had
    if who and (e.get('evidence') or {}).get('checker_sha256'): who['checker_sha256']=e['evidence']['checker_sha256']      # a decision is about what this very code said
    if who: of+='\n'+json.dumps(who,sort_keys=True,default=str)      # two entities with the same words are two findings: one decision never settles both
    return f"{e.get('rule','?')}/{e.get('shot','all')}/{fr}/"+hashlib.sha1(of.encode()).hexdigest()[:8]
def gates_for(policy,kind):
    """(gates, problem). A kind must be named by the policy; no gates is allowed only for a declared raw input."""
    G=policy.get('gates',{})
    if kind in policy.get('raw',[]): return {},None
    if kind not in G: return {},('UNKNOWN KIND',f"the policy has no requirements for kind '{kind}', so nothing of this kind can be released")
    if not G[kind]: return {},('NO REQUIREMENTS',f"kind '{kind}' requires no gate and is not declared a raw input")
    if not isinstance(G[kind],dict) or not all(G[kind].values()): return {},('NO REQUIREMENTS',f"kind '{kind}': every required gate must name its rule version")
    return G[kind],None
def delivery_kind(kind,policy):
    """The only final delivery type in this studio is a fully gated film.
    An extension, raw exemption, or custom unreviewed intermediate is never
    release authority. The runner additionally checks actual media and path.
    """
    if not isinstance(policy,dict) or kind not in DELIVERY_KINDS:return False
    if kind in policy.get('raw',[]) or kind in policy.get('internal',[]):return False
    gates,bad=gates_for(policy,kind)
    return (not bad and DELIVERY_GATES<=set(gates) and all(isinstance(r,str) and r and not r.startswith('not-') for r in gates.values())
            and gates.get('playback')=='owner-playback-2' and policy.get('human',{}).get('playback')=='owner')

def delivery_container(src,dest):
    """Secondary container/suffix sanity check, never a codec/playback proof.
    The requested canonical film route must still independently decode media.
    """
    p=Path(src);q=Path(dest)
    if p.suffix.lower() not in ('.mov','.mp4') or p.suffix.lower()!=q.suffix.lower():return False
    try:
        with p.open('rb') as f:header=f.read(4096);size=os.fstat(f.fileno()).st_size
        if len(header)<16 or header[4:8]!=b'ftyp':return False
        n=int.from_bytes(header[:4],'big')
        if not (16<=n<=min(len(header),size,4096) and n%4==0):return False
        known={b'qt  ',b'isom',b'iso2',b'iso4',b'iso5',b'iso6',b'mp41',b'mp42',b'avc1',b'M4V ',b'MSNV',b'dash'}
        return bool({header[8:12],*(header[k:k+4] for k in range(16,n,4))}&known)
    except OSError:return False

def _stable_source_sha(path):
    """Read an exact regular registered source; don't follow replaced links.
    The inode/size/times must hold through the byte read and named path lookup.
    """
    p=Path(os.path.abspath(path))
    if p.resolve()!=p:raise ValueError('symbolic source path')
    fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    def version(a):return (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno())
        if not stat.S_ISREG(a.st_mode):raise ValueError('source is not a regular file')
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        if version(a)!=version(os.fstat(f.fileno())):raise ValueError('source changed during verification')
    if version(a)!=version(os.stat(p,follow_symlinks=False)) or p.resolve()!=p:raise ValueError('source replaced during verification')
    return str(p),h.hexdigest(),dict(device=a.st_dev,inode=a.st_ino,size=a.st_size,mtime_ns=a.st_mtime_ns,ctime_ns=a.st_ctime_ns)

def reviewable(e):
    """A generic signed decision may judge uncertainty, not supply absent units.
    Legacy untyped human review retains its old path; typed picture/sound review
    with missing units belongs to exact artifact/clock-bound observer review.
    """
    if e.get('verdict')!='NEEDS REVIEW':return False
    ev=e.get('evidence') if isinstance(e.get('evidence'),dict) else None
    if e.get('legacy') or ev is None:return True
    if ev.get('kind') not in ('measured','proxy','reviewed'):return False
    if e.get('missing') or e.get('missing_units') or not e.get('units'):return False
    return True

class Manifest:
    def __init__(s,path,project='',trust=None):
        s.path=Path(path); s.root=s.path.parent; s.project=project; s._held=False; s._events={}; s.confirms=None; s.trust=Path(trust or SG.TRUST).resolve(); r=s.root.resolve()
        if s.trust!=SG.PINNED.resolve() and (s.trust==r or r in s.trust.parents): raise SystemExit('the trust registry may not live inside a project folder: a project cannot enrol its own signers')
        s._load()
    # ---- signed decisions
    def _facts(s,action,i,gate,rule_version,finding,decision,evidence,who,key,event,time):
        a=s.d['artifacts'].get(i,{}) if i else {}
        return SG.facts(action,project=s.d.get('project',''),artifact=i or '',shot=a.get('shot'),version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256',''),gate=gate or '',rule_version=rule_version or '',finding=finding or '',decision=decision,evidence=SG.digest(evidence),signer=who,key_id=key,event=event,time=time)
    def _sign(s,by,need,**k):
        if not isinstance(by,SG.Signer): raise ValueError('a decision is signed with the key of an enrolled person; a typed name is not a signature')
        ev=uuid.uuid4().hex; t=now(); F=s._facts(who=by.principal,key=by.id,event=ev,time=t,**k); sig=by.sign(SG.canon(F)); SG.verify(F,sig,s.trust,need)
        return dict(by=by.principal,key_id=by.id,event=ev,time=t,sig=sig)
    def _signed(s,r,need,**k):
        """'' if this stored record is a valid signed decision judged NOW against the trust registry, else why it is not"""
        if not r.get('sig'): return 'unsigned'
        if [x.get('event') for x in s.d['resolutions']+s.d['verdicts']+[s.d['source']]].count(r.get('event'))!=1: return 'the same signed event is on record more than once (a replay)'
        return SG.counts(s._facts(who=r.get('by'),key=r.get('key_id'),event=r.get('event'),time=r.get('time'),**k),r['sig'],s.trust,need,s.ledger())
    def ledger(s):
        """{event id: digest of the decision it was used for} of this project: the one on disk, and what this object has accepted since.
        Reviews and excuses that live in other files (coverage waivers, a character's reviews) are held to it too: see keep_events"""
        stored=s.d.get('events',{})
        if not isinstance(stored,dict) or any(e in s._events and s._events[e]!=h for e,h in stored.items()):raise ValueError('signed event replay ledger conflicts with an already accepted decision')
        s._events.update(stored);return s._events
    def keep_events(s):
        """Durably persist accepted signed events before exposing a witness.
        Same exact event/facts are idempotent; a changed event or stale live
        manifest cannot be silently overwritten by a later verifier process.
        """
        if not s._events:return
        if s._held:s.ledger();return  # outer transaction writes atomically
        with s._lock():
            disk=json.loads(s.path.read_text()) if s.path.exists() else None
            if not isinstance(disk,dict) or (disk.get('rev'),disk.get('scope_id'),disk.get('project'))!=(s.d.get('rev'),s.d.get('scope_id'),s.d.get('project')):raise ValueError('manifest changed before signed event replay ledger was durably committed; recheck current scope')
            if disk.get('events',{})!=s.d.get('events',{}):raise ValueError('signed event replay ledger changed outside the current manifest revision')
            s._held=True
            try:
                s._load();before=dict(s.d.get('events',{}));merged=s.ledger()
                if merged!=before:s._write()
            finally:s._held=False
    def source_scope(s):
        """An owner approves this exact immutable source roster in this local
        project, not a human-readable label. Register all inputs first. Roots
        include code (conservatively invalidates permission on changed code),
        explicitly named source inputs and panels even if they have parents.
        Derived descendants do not enlarge the source permission automatically.
        """
        d=s.d; nonce=d.get('scope_id')
        if not isinstance(nonce,str) or len(nonce)!=32 or any(c not in '0123456789abcdef' for c in nonce):raise ValueError('project has no current source permission identity')
        if s.project and s.project!=d.get('project'):raise ValueError('manifest project identity differs from requested project')
        root=s.root.resolve();rs=root.stat()
        if not stat.S_ISDIR(rs.st_mode):raise ValueError('invalid manifest root')
        # Include the physical root and canonical manifest location. A copied
        # JSON document (including its nonce) at a different root cannot count.
        identity=dict(scope_id=nonce,project=d.get('project',''),manifest=str(s.path.resolve()),root=str(root),root_dev=rs.st_dev,root_ino=rs.st_ino)
        A=d['artifacts']; roots=sorted(i for i,a in A.items() if not a['parents'] or i.startswith('src:') or a['kind']=='panel')
        if not roots or not any(A[i]['kind']!='code' for i in roots):raise ValueError('register exact non-code source inputs before signing permission')
        checked={}
        def exact(i,active=()):
            if i in active:raise ValueError('source ancestry cycle')
            if i in checked:return checked[i]
            a=A[i]
            if a.get('id')!=i or type(a.get('version')) is not int or a['version']<1:raise ValueError('invalid source artifact identity')
            if record_fingerprint(a)!=a['fp']:raise ValueError('source fingerprint changed')
            path,h,filesystem=_stable_source_sha(root/a['path'])
            if h!=a['sha256']:raise ValueError('source content changed')
            # Each explicit source's current ancestry is exact; changing a
            # parent or substituting a file with the same filename never counts.
            seen=set()
            for r in dependency_refs(a):
                j=r['id']
                if j in seen:raise ValueError('duplicate source parent')
                seen.add(j);b=exact(j,active+(i,))
                if (r['version'],r['fp'],r['sha256'])!=(b['version'],b['fp'],b['sha256']):raise ValueError('source parent changed')
            out=dict(id=i,kind=a['kind'],path=path,version=a['version'],fp=a['fp'],sha256=h,filesystem=filesystem)
            checked[i]=out;return out
        for i in roots:exact(i)
        return dict(format=SOURCE_RULE,identity=identity,inputs=[checked[i] for i in sorted(checked)])
    def source_ok(s):
        """Current owner-signed specific source scope, with no legacy migration.
        A stale in-memory manifest cannot authorize a changed/revoked source.
        """
        try:
            z=s.d['source']
            if z.get('authorised') is not True or z.get('rule_version')!=SOURCE_RULE or not isinstance(z.get('scope'),dict):return False
            # Guard/promote use the lock; callers outside a transaction must
            # also reject an out-of-date manifest snapshot.
            if not s._held:
                disk=json.loads(s.path.read_text())
                if (disk.get('rev'),disk.get('source'),disk.get('scope_id'),disk.get('project'))!=(s.d.get('rev'),z,s.d.get('scope_id'),s.d.get('project')):return False
                if disk.get('artifacts')!=s.d.get('artifacts'):return False
            exact=s.source_scope()
            if z['scope']!=exact:return False
            return s._signed(z,'owner',action='source',i=None,gate='',rule_version=SOURCE_RULE,finding='',decision='authorised',evidence=dict(origin=z.get('origin'),note=z.get('note'),scope=exact))==''
        except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError):return False
    def _load(s):
        s.d=json.loads(s.path.read_text()) if s.path.exists() else dict(schema=SCHEMA,rev=0,project=s.project,scope_id=uuid.uuid4().hex,source=dict(origin='',authorised=False,by='',date='',note='not recorded'),artifacts={},verdicts=[],resolutions=[],releases=[])
        if s.d.get('schema')!=SCHEMA: raise SystemExit(f"{s.path} is manifest schema {s.d.get('schema')}; this tool writes schema {SCHEMA}. Old approvals are not carried over: move the old file aside and register again.")
    def _write(s):
        if s._events:s.d['events']=dict(s.ledger())
        s.d['rev']=s.d.get('rev',0)+1; t=s.path.with_name(f'{s.path.name}.{os.getpid()}.tmp')
        try:
            with open(t,'w') as f: f.write(json.dumps(s.d,indent=1,ensure_ascii=False)); f.flush(); os.fsync(f.fileno())
            os.replace(t,s.path)
        except BaseException:
            s.d['rev']-=1
            if t.exists(): t.unlink()
            raise
    @contextlib.contextmanager
    def _lock(s):
        s.root.mkdir(parents=True,exist_ok=True); f=open(s.path.with_name(s.path.name+'.lock'),'w'); t0=time.time()
        try:
            while True:
                try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); break
                except OSError:
                    if time.time()-t0>LOCK_WAIT: raise SystemExit(f'{s.path}: another tool has held the manifest lock for {LOCK_WAIT} s. Nothing was written. Find what is holding it before running this again.')
                    time.sleep(.02)
            yield
        finally: f.close()
    @contextlib.contextmanager
    def _tx(s):
        """one change: lock, read what is on disk now, change it, write it whole. A change that raises writes nothing."""
        if s._held: yield; return
        with s._lock():
            s._held=True; s._load()
            try: yield; s._write()
            except BaseException: s._load(); raise
            finally: s._held=False
    def save(s):
        """write this copy as it stands, under the lock. For repair by hand and for tests that tamper; tools use the methods below.
        Compare-and-swap: refused if the file on disk has moved on since this copy was read, so a stale copy can never overwrite newer records."""
        with s._lock():
            disk=json.loads(s.path.read_text()).get('rev',0) if s.path.exists() else s.d.get('rev',0)
            if disk!=s.d.get('rev',0): raise SystemExit(f'{s.path}: this copy was read at revision {s.d.get("rev",0)} and the file is now at revision {disk}. Nothing was written. Read it again and repeat the change.')
            s._write()
    def file(s,i): return s.root/s.d['artifacts'][i]['path']
    def source(s,origin,authorised,by='',note=''):
        """Permission is signed only after exact source inputs are registered.
        A legacy manifest may get a new nonce and fresh owner decision; the old
        signature is never carried forward or rewritten.
        """
        if type(authorised) is not bool:raise ValueError('source permission must be literal boolean')
        with s._tx():
            if authorised:
                if not isinstance(origin,str) or not origin.strip() or not isinstance(note,str):raise ValueError('source origin and note required')
                if 'scope_id' not in s.d:s.d['scope_id']=uuid.uuid4().hex
                scope=s.source_scope()
                sg=s._sign(by,'owner',action='source',i=None,gate='',rule_version=SOURCE_RULE,finding='',decision='authorised',evidence=dict(origin=origin,note=note,scope=scope))
                s.d['source']=dict(origin=origin,authorised=True,date=now(),note=note,rule_version=SOURCE_RULE,scope=scope,**sg)
            else:s.d['source']=dict(origin=origin,authorised=False,date=now(),note=note,by=str(getattr(by,'principal',by) or ''))
    def _upstream(s,i,seen=None):
        """Selected DATA ancestry, kept distinct from guard-only dependencies."""
        seen=set() if seen is None else seen
        for p in s.d['artifacts'].get(i,{}).get('parents',[]):
            if p['id'] not in seen: seen.add(p['id']); s._upstream(p['id'],seen)
        return seen
    def _all_upstream(s,i,seen=None):
        """Full selected + guard ancestry for freshness/cycle/release checks."""
        seen=set() if seen is None else seen
        a=s.d['artifacts'].get(i)
        for p in dependency_refs(a) if a is not None else ():
            if p['id'] not in seen:seen.add(p['id']);s._all_upstream(p['id'],seen)
        return seen
    def register(s,i,kind,path,parents=(),shot=None,frames=None,draft=False,note='',draws=None,guard_parents=()):
        """Selected data parents and separately immutable guard-only parents.
        IDs are resolved from current actual registered inputs under the lock.
        """
        with s._tx(): return s._register(i,kind,path,parents,shot,frames,draft,note,draws,guard_parents)
    def register_source_batch(s,records):
        """Register explicit root source/code files in one manifest transaction.
        No approval is created or retained when any source identity changes.
        A failed batch writes nothing; unchanged batches do not rewrite the
        ledger. Every file is hashed on every call, not trusted by mtime."""
        rows={}
        for i,kind,path in records:
            if not isinstance(i,str) or not i.startswith('src:') or kind not in ('code','data','panel','report') or not isinstance(path,str):
                raise ValueError('batch requires exact root source identities')
            if i in rows and rows[i]!=(kind,path):raise ValueError('conflicting source identity in batch')
            rows[i]=(kind,path)
        if not rows:return []
        def locked():
            A=s.d['artifacts'];changed=False
            for i,(kind,path) in rows.items():
                old=A.get(i)
                if old:
                    if old['kind']!=kind or old['path']!=path or dependency_refs(old) or old.get('draft') or old.get('draws'):
                        raise ValueError('existing source root has different exact identity or lineage: '+i)
                if not old or sha(s.root/path)!=old['sha256']:
                    s._register(i,kind,path,(),None,None,False,'')
                    changed=True
            return changed
        if s._held:locked()
        else:
            with s._lock():
                s._held=True
                try:
                    s._load()
                    if locked():s._write()
                except BaseException:
                    s._load()
                    raise
                finally:s._held=False
        return list(rows)
    def _register(s,i,kind,path,parents,shot,frames,draft,note,draws=None,guard_parents=()):
        A=s.d['artifacts']; f=s.root/path; old=A.get(i)
        if not f.exists(): raise Blocked([dict(code='MISSING FILE',artifact=i,detail=f'{path} does not exist, so it cannot be registered')])
        if old and old['kind']!=kind: raise Blocked([dict(code='RECORD CHANGED',artifact=i,detail=f"{i} is registered as kind '{old['kind']}' and cannot become '{kind}'; a different kind of file needs its own id")])
        if isinstance(parents,(str,bytes,dict)) or not isinstance(guard_parents,(list,tuple)):
            raise ValueError('selected/guard parent IDs must be explicit collections')
        parents=list(parents);guard_parents=list(guard_parents);ids=parents+guard_parents
        if any(not isinstance(p,str) or not p for p in ids) or len(ids)!=len(set(ids)):
            raise ValueError('duplicate or invalid selected/guard parent IDs')
        if old:
            # Dropping an already owed guard entirely is never an implicit
            # legacy re-register. If the planned dependency graph truly
            # changes, a distinct artifact ID / migration is required. A
            # guard can become a selected direct role only on a new version.
            previously_owed={r['id'] for r in old.get('guard_parents',[])}
            if not previously_owed<=set(ids):
                raise Blocked([dict(code='STALE INPUT',artifact=i,detail='existing guard dependency omitted; use an explicit new artifact identity for changed dependency scope')])
        def ref(p,guard=False):
            if p==i or i in s._all_upstream(p): raise Blocked([dict(code='CYCLE',artifact=i,detail=f'{p} depends on {i} (or is {i}); selected or guard input cycle')])
            if p not in A:raise Blocked([dict(code='UNREGISTERED',artifact=p,detail=f'input of {i} is not in the manifest')])
            if not s.file(p).exists():raise Blocked([dict(code='MISSING FILE',artifact=p,detail=f'input of {i} is missing')])
            h=sha(s.file(p));a=A[p]
            if guard and (h!=a['sha256'] or record_fingerprint(a)!=a['fp']):
                raise Blocked([dict(code='STALE INPUT',artifact=p,detail=f'guard input of {i} is not the exact current registered file')])
            return dict(id=p,sha256=h,fp=a['fp'],version=a['version'])
        par=[ref(p) for p in parents];guards=[ref(p,True) for p in guard_parents]
        frames=list(frames) if frames is not None else None; h=sha(f); fp=fingerprint(kind,h,par,shot,frames,draft,draws,guards); same=bool(old) and old['fp']==fp and old.get('draws')==draws
        A[i]=dict(id=i,kind=kind,path=str(path),sha256=h,fp=fp,version=(old['version'] if same else (old['version']+1 if old else 1)),parents=par,shot=shot,frames=frames,draft=bool(draft),note=note,registered=(old['registered'] if same else now()),**(dict(draws=draws) if draws else {}),**(dict(guard_parents=guards) if guards else {}))
        return A[i]
    def record(s,i,gate,verdict,evidence=(),rule_version='',tool='',by=None):
        """by=Signer(...) for a gate a person answers: the verdict is signed. A checking tool passes no signer."""
        with s._tx(): s._record(i,gate,verdict,evidence,rule_version,tool,by)
    def _record(s,i,gate,verdict,evidence,rule_version,tool,by=None):
        if verdict not in VERDICTS: raise ValueError(f'verdict must be one of {VERDICTS}, got {verdict!r}: missing or unclear evidence is NEEDS REVIEW, never PASS')
        if not rule_version: raise ValueError('a verdict names the rule version it was judged under')
        E=[dict(e) for e in evidence]
        for e in E:
            if e.get('verdict') not in VERDICTS or not e.get('rule') or not str(e.get('observed','')).strip(): raise ValueError('every line of evidence names its rule, its own verdict and what was observed')
            if e['verdict']=='NOT APPLICABLE' and not reason_of(e): raise ValueError('NOT APPLICABLE names a typed reason: {type, text}')
            if e['verdict'] in('FAIL','NEEDS REVIEW'): e['finding']=finding_id(e)
        if verdict=='PASS' and (not any(e['verdict']=='PASS' for e in E) or any(e['verdict'] in('FAIL','NEEDS REVIEW') for e in E)): raise ValueError('a PASS needs evidence that is itself a PASS, and nothing beside it but NOT APPLICABLE')
        if verdict=='NOT APPLICABLE' and (not E or any(e['verdict']!='NOT APPLICABLE' for e in E)): raise ValueError('NOT APPLICABLE as a whole needs nothing but lines that say so, each with a typed reason')
        if verdict!='FAIL' and any(e['verdict']=='FAIL' for e in E): raise ValueError('evidence that contains a FAIL makes the verdict FAIL')
        if verdict=='NEEDS REVIEW' and not any(e['verdict']=='NEEDS REVIEW' for e in E): raise ValueError('a NEEDS REVIEW names at least one finding for a person to decide; with none there is nothing that could ever clear it')
        if verdict=='FAIL' and not any(e['verdict']=='FAIL' for e in E): raise ValueError('a FAIL names at least one failing line of evidence')
        if i not in s.d['artifacts']: raise Blocked([dict(code='UNREGISTERED',artifact=i,gate=gate,detail='a verdict needs a registered file to belong to')])
        a=s.d['artifacts'][i]
        if not s.file(i).exists() or sha(s.file(i))!=a['sha256']: raise Blocked([dict(code='CHANGED',artifact=i,gate=gate,detail='the file is not the registered version; register it again before recording a verdict')])
        sg=s._sign(by,'reviewer',action='verdict',i=i,gate=gate,rule_version=rule_version,finding='',decision=verdict,evidence=E) if by is not None else dict(time=now())
        s.d['verdicts'].append(dict(artifact=i,sha256=a['sha256'],fp=a['fp'],version=a['version'],gate=gate,verdict=verdict,rule_version=rule_version,tool=tool,evidence=E,**sg))
    def verdict(s,i,gate,rule_version=None):
        """latest verdict of this gate for the registered version (same version number and fingerprint), or None"""
        a=s.d['artifacts'][i]; v=[x for x in s.d['verdicts'] if x['artifact']==i and x['gate']==gate and x['version']==a['version'] and x.get('fp')==a['fp'] and (rule_version is None or x['rule_version']==rule_version)]
        return v[-1] if v else None
    def _resolved(s,i,v,e):
        if not reviewable(e):return False
        a=s.d['artifacts'][i]; return any(r['artifact']==i and r['gate']==v['gate'] and r['version']==a['version'] and r['fp']==a['fp'] and r['rule_version']==v['rule_version'] and r['finding']==e['finding']
            and s._signed(r,'reviewer',action='resolve',i=i,gate=r['gate'],rule_version=r['rule_version'],finding=r['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence')))=='' for r in s.d['resolutions'])
    def findings(s,i,gate,open_only=True,rule_version=None):
        """findings of the current version's latest verdict for this gate under this rule version (any rule version if none is given)"""
        v=s.verdict(i,gate,rule_version); return [e for e in (v['evidence'] if v else []) if e['verdict'] not in('PASS','NOT APPLICABLE') and not (open_only and e['verdict']=='NEEDS REVIEW' and s._resolved(i,v,e))]
    def resolve(s,i,gate,finding,by,reason,evidence,rule_version=None):
        """an enrolled person settles ONE finding of the current version, signed with their key. Needs who, why and what was looked at."""
        with s._tx(): s._resolve(i,gate,finding,by,reason,evidence,rule_version)
    def _resolve(s,i,gate,finding,by,reason,evidence,rule_version):
        if not (by and str(reason).strip() and str(evidence).strip()): raise ValueError('a decision names who decided, why, and the evidence that was looked at')
        v=s.verdict(i,gate,rule_version) if i in s.d['artifacts'] else None; e=next((x for x in (v['evidence'] if v else []) if x.get('finding')==finding),None)
        if e is None: raise ValueError(f'{finding} is not a finding of the current version of {i} [{gate}]')
        if e['verdict']!='NEEDS REVIEW': raise ValueError(f'{finding} is a FAIL. A FAIL is fixed and checked again, never resolved by a decision.')
        if not reviewable(e): raise ValueError(f'{finding} lacks required evidence or units. Supply and re-check them; a generic signed review cannot fill missing evidence.')
        a=s.d['artifacts'][i]; sg=s._sign(by,'reviewer',action='resolve',i=i,gate=gate,rule_version=v['rule_version'],finding=finding,decision='resolved',evidence=dict(reason=reason,evidence=evidence))
        s.d['resolutions'].append(dict(artifact=i,version=a['version'],fp=a['fp'],gate=gate,rule_version=v['rule_version'],finding=finding,reason=reason,evidence=evidence,**sg))
    def own(s,i,policy):
        """problems of this one artifact"""
        P=[]; add=lambda code,detail,gate=None: P.append(dict(code=code,artifact=i,gate=gate,detail=detail)); a=s.d['artifacts'].get(i)
        if not a: add('UNREGISTERED','not in the manifest'); return P
        if not s.file(i).exists(): add('MISSING FILE',f"{a['path']} is gone"); return P
        if sha(s.file(i))!=a['sha256']: add('CHANGED',f"{a['path']} was changed after version {a['version']} was registered; its checks no longer count"); return P
        try:deps=dependency_refs(a);exact_fp=record_fingerprint(a)
        except (ValueError,TypeError,KeyError,AttributeError):add('RECORD CHANGED','selected/guard dependency references malformed');return P
        if exact_fp!=a.get('fp'): add('RECORD CHANGED','the manifest entry was edited after it was registered (kind, selected/guard inputs, shot, frames or draft flag); register it again'); return P
        if a.get('draft'): add('DRAFT','made in draft mode from blocked inputs; make it again from approved inputs')
        for p in deps:
            q=s.d['artifacts'].get(p['id'])
            if not q or not s.file(p['id']).exists(): add('STALE INPUT',f"input {p['id']} is missing")
            elif sha(s.file(p['id']))!=p['sha256'] or q.get('sha256')!=p['sha256'] or q['fp']!=p['fp'] or q['version']!=p.get('version'): add('STALE INPUT',f"input {p['id']} changed after this was made (it is now version {q['version']}, this was made from version {p['version']}); make it again and check it again")
        gates,bad=gates_for(policy,a['kind'])
        if bad: add(*bad)
        for g,rv in gates.items():
            if str(rv).startswith('not-'): add('NOT BUILT',f'no check answers this gate yet ({rv}); nothing of this kind can be released until one is built, whatever is on record',g); continue
            v=s.verdict(i,g,rv)
            if v is None:
                old=[x for x in s.d['verdicts'] if x['artifact']==i and x['gate']==g]; cur=s.verdict(i,g)
                if cur: add('STALE VERDICT',f"checked under rules {cur['rule_version']}; the rules are now {rv}",g)
                elif old: add('STALE VERDICT',f"last checked as version {old[-1]['version']} ({old[-1]['verdict']}); this is version {a['version']}",g)
                else: add('NO VERDICT','never checked',g)
            elif g in policy.get('human',{}) and (why:=s._signed(v,policy['human'][g],action='verdict',i=i,gate=g,rule_version=v['rule_version'],finding='',decision=v['verdict'],evidence=v['evidence'])):
                add('UNSIGNED' if why=='unsigned' else 'BAD SIGNATURE',f"only a person ({policy['human'][g]}) answers this gate, with a signature: {why}",g)
            elif a['kind']=='film' and g=='playback' and rv=='owner-playback-2' and v['verdict']=='PASS':
                # Exact human playback scope is a read-only prerequisite,
                # distinct from generic signed metadata and fresh machine replay.
                from film import owner_playback as OP
                why=OP.validate_record(s,i,policy)
                if why:add('OWNER PLAYBACK SCOPE',why,g)
            elif v['verdict']=='FAIL': add('FAIL','; '.join(f"{e.get('rule','')} {e.get('shot','')} {e.get('observed','')}".strip() for e in v['evidence'] if e.get('verdict')=='FAIL')[:300] or 'failed',g)
            elif v['verdict']=='PASS' and not v['evidence']: add('NO EVIDENCE','recorded as PASS with no evidence',g)
            elif v['verdict']=='NOT APPLICABLE' and not (callable(s.confirms) and s.confirms(i,g)): add('NOT APPLICABLE','; '.join(dict.fromkeys(f"{e.get('rule')}: {(reason_of(e) or {}).get('type','no reason')}" for e in v['evidence']))[:240]+'. That is a claim, not a pass: it stands only when what the film owes has been worked out and nothing owes these rules',g)
            elif v['verdict']=='NEEDS REVIEW':
                o=s.findings(i,g,rule_version=rv)                    # the findings of THIS verdict, under the rules the policy requires
                if not any(e.get('verdict')=='NEEDS REVIEW' for e in v['evidence']): add('NEEDS REVIEW','the check named no finding to decide; run it again',g)
                for e in o: add('NEEDS REVIEW',f"{e['finding']}  {e.get('observed','')}"[:240],g)
        return P
    def unwitnessed(s,ids,policy,witness):
        """release only: the machine gates, of these files and of everything they were made from, whose verdict the calling process
        did not find for itself on exactly this version, or found different from what the record says"""
        P=[]; H=policy.get('human',{}); todo=set()
        for i in ids:
            try:todo|={i}|s._all_upstream(i)
            except (ValueError,TypeError,KeyError,AttributeError):P.append(dict(code='RECORD CHANGED',artifact=i,gate=None,detail='malformed selected/guard dependencies prevent full witness traversal'))
        for i in sorted(todo):
            a=s.d['artifacts'].get(i)
            if not a: continue
            for g,rv in gates_for(policy,a['kind'])[0].items():
                if g in H or str(rv).startswith('not-'): continue
                w=witness(i,a['version'],a['fp'],g,rv) if callable(witness) else None; v=s.verdict(i,g,rv)
                if w not in VERDICTS: P.append(dict(code='UNVERIFIED',artifact=i,gate=g,detail='the process asking for this release did not run this check itself on this version. A verdict on record is never taken on trust for a release; release through the runner (studio/run.py --release)'))
                elif not v or v['verdict']!=w: P.append(dict(code='RECORD DIFFERS',artifact=i,gate=g,detail=f"the check found {w}; the record says {v['verdict'] if v else 'nothing'}. Nothing is released while they differ"))
        return P
    def problems(s,ids,policy,_seen=None,_path=()):
        """problems of these artifacts and of everything they were made from"""
        seen=set() if _seen is None else _seen; P=[]
        for i in ids:
            if i in _path: P.append(dict(code='CYCLE',artifact=i,gate=None,detail='inputs loop back to this file: '+' -> '.join(_path+(i,)))); continue
            if i in seen: continue
            seen.add(i); a=s.d['artifacts'].get(i); P+=s.own(i,policy)
            if a:
                try:deps=dependency_refs(a)
                except (ValueError,TypeError,KeyError,AttributeError):continue # own() already fails malformed refs
                P+=s.problems([p['id'] for p in deps],policy,seen,_path+(i,))
        return P
def guard(m,ids,policy,mode,witness=None):
    """mode 'release': raise Blocked on any problem, including a source with no release permission and any machine gate the caller
    did not witness for itself (see RELEASE at the top). mode 'draft': return the problems of the record."""
    if mode not in('release','draft'): raise SystemExit("say what this is for: --release (approved inputs only) or --draft (diagnosis; marked DRAFT, never releasable)")
    if not isinstance(policy,dict) or 'gates' not in policy: raise SystemExit('the release policy is missing: nothing can be judged releasable without it')
    P=m.problems(ids,policy)
    if mode=='release':
        if not m.source_ok(): P.insert(0,dict(code='NOT AUTHORISED',artifact='source',gate=None,detail='no current exact source permission signed by the owner; legacy or changed source scopes require fresh approval: '+(m.d['source'].get('note') or '')))
        P+=m.unwitnessed(ids,policy,witness)
        if not P:
            # Source-specific force evidence belongs to the selected release
            # graph, not to some unrelated artifact elsewhere in the project.
            selected=list(dict.fromkeys([*ids,*sorted(set().union(*(m._upstream(i) for i in ids)))])) if ids else []
            scope=list(dict.fromkeys([*ids,*sorted(set().union(*(m._all_upstream(i) for i in ids)))])) if ids else []
            if any(m.d['artifacts'].get(i,{}).get('kind')=='motion' for i in selected):
                from motion import grounded_turn_force_authority as GTRF
                P+=GTRF.production_hold(m,selected,['film'],qualification_scope=scope)
        if P: raise Blocked(P)
    return P
def promote(m,i,policy,dest,witness=None):
    """copy an artifact into the release folder. Only possible when it and everything under it is clean.
    This is the low-level step. The way to release is the runner (studio/run.py --release), which runs every gate again first and
    hands this step what it found (witness). Without that, or where the record says something else, nothing is released: a machine
    verdict is never taken from the record. Nor can any caller talk this step past the owner's signatures, verified here.
    Judged, copied and judged again under the lock, against the manifest as it is on disk at that moment (never this object's older copy).
    The copy is made beside the destination and its bytes are compared with the registered hash before it is moved into place, read-only:
    a file changed between the check and the copy cannot reach the release folder."""
    import shutil
    with m._tx():
        a=m.d['artifacts'].get(i)
        if a is None:raise Blocked([dict(code='UNREGISTERED',artifact=i,gate=None,detail='release target is not registered')])
        from studio import scene_global_publication as GP
        if why:=GP.manifest_decision(m,i):raise Blocked([dict(code='NOT DELIVERY',artifact=i,gate=None,detail=why)])
        if not delivery_kind(a['kind'],policy):raise Blocked([dict(code='NOT DELIVERY',artifact=i,gate=None,detail='only the explicit final film kind with complete final gates and owner playback can be promoted')])
        if not delivery_container(m.file(i),dest):raise Blocked([dict(code='NOT DELIVERY',artifact=i,gate=None,detail='final registered source and destination need matching MOV/MP4 suffix and plausible container header; actual final-decoded gate remains mandatory')])
        guard(m,[i],policy,'release',witness)
        dest=Path(dest); dest.parent.mkdir(parents=True,exist_ok=True); tmp=dest.with_name(f'{dest.name}.{os.getpid()}.staged')
        try:
            shutil.copyfile(m.file(i),tmp)
            if sha(tmp)!=a['sha256']: raise Blocked([dict(code='CHANGED',artifact=i,gate=None,detail='the file changed between the check and the copy; nothing was released')])
            guard(m,[i],policy,'release',witness)               # and everything it was made from is still what was judged
            os.chmod(tmp,0o444); os.replace(tmp,dest)
        finally:
            if tmp.exists(): tmp.unlink()
        m.d['releases'].append(dict(artifact=i,sha256=a['sha256'],fp=a['fp'],version=a['version'],to=str(dest),time=now()))
    return dest
if __name__=='__main__':
    import sys; m=Manifest(sys.argv[1]); A=m.d['artifacts']; print(f"{len(A)} artifacts, {len(m.d['verdicts'])} verdicts, {len(m.d['resolutions'])} decisions, source authorised: {m.d['source'].get('authorised')}")
    for i,a in A.items(): print(f"  v{a['version']:<3}{a['kind']:8}{i:28}"+' '.join(f"{v['gate']}={v['verdict']}" for g in sorted({x['gate'] for x in m.d['verdicts'] if x['artifact']==i}) for v in [m.verdict(i,g)] if v))
