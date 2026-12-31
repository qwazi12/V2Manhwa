"""PRIVATE INTERMEDIATES. Where layers, plates, cels, scene files, frames and proofs may live, and how anything else names them.

Intermediates are pictures and scene files: they never enter the repository, and the repository never says where they are.

  WHERE     under ONE private root the caller supplies. It must be an existing real folder, not a link, outside every git tree
            (this repository and any other), not above this repository, and deeper than a home or a volume. Nothing here knows a
            location of its own: there is no default root.
  NAMES     content-addressed: <kind>/<first two hex>/<sha256><ext>. The name of a file is the hash of its bytes; a file whose bytes
            do not give its name is refused when read. Kinds and extensions are allowlists.
  SAFETY    no absolute path, no `..`, no link at any level under the root, regular files only, new files written beside their place
            and moved in whole. A caller never hands in a path: only a kind and bytes, or a reference.
  RECORDS   a record (manifest entry, render proof, plan) names an intermediate by reference only: im:<kind>:<sha256>, with size.
            private_strings() finds anything in a record that says where something is (absolute or home paths, drive letters,
            file and web addresses, `..`, the root itself); public() refuses such a record.
  REPO      in_git_tree() and guard() refuse any intermediate path inside a git tree; repo_media() names the media files in a
            listing of a tree (the listing is data: this module runs no git).
  CLEANUP   plan_cleanup() only PLANS. It is data: a dry run, with a scope that must be stated (kinds, least age, most items, most
            bytes), pinned references never in it, proofs never in it, strangers never in it. check_plan() holds a plan to the
            inventory again. THIS MODULE DELETES NOTHING: there is no function here that removes a file, and execute() refuses.

RULES
  IM-01 the private root is outside every git tree, and no intermediate path is inside one
  IM-02 every intermediate is at its content address under the root: no traversal, no link, no stranger
  IM-03 records name intermediates by hash only: no private location in anything public
  IM-04 the bytes of an intermediate are the bytes its name says
  IM-05 cleanup is a plan: dry run, stated scope, pinned and foreign files untouched, nothing deleted

WHAT IT DOES NOT PROVE. A reference shows which bytes, not what they show. Somebody who can write under the root can add files at
correct addresses; that they were rendered from an approved request is the render proof's work (render/proof.py), and that the
picture is right is the picture gate's. Link checks are made at the time of the call: a writer racing the call is not kept out."""
import os,re,stat,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
for _d in('studio','gates'):
    if str(ROOT/_d) not in sys.path: sys.path.insert(0,str(ROOT/_d))

VERSION=RULES='im-1.0'; PLAN='intermediate-cleanup-plan-1'
KINDS=dict(layer=('.png','.exr','.tif'),plate=('.png','.exr','.tif'),cel=('.png','.exr','.tif'),frame=('.png','.exr','.tif'),scene=('.txt','.json'),proof=('.json',))
MEDIA=('.png','.jpg','.jpeg','.webp','.gif','.exr','.tif','.tiff','.bmp','.psd','.mp4','.mov','.mkv','.webm','.avi','.wav','.mp3','.aac','.flac','.ogg','.m4a')
REF=re.compile(r'im:([a-z]+):([0-9a-f]{64})'); HEX=re.compile(r'[0-9a-f]{64}')
MAX_BYTES=500_000_000; MAX_ITEMS=100_000; PLAN_ITEMS=1000; MIN_AGE=3600; NEVER=('proof',)        # hard limits of a cleanup plan; kinds no plan may hold
WHAT={'IM-01':'the private root outside every git tree, and no intermediate inside one','IM-02':'every intermediate at its content address under the root: no traversal, link or stranger',
      'IM-03':'records that name intermediates by hash only','IM-04':'bytes that are the bytes the name says','IM-05':'a cleanup that is a plan: dry run, stated scope, pinned and foreign files untouched'}
class Unsafe(ValueError):
    """refused: the location, path, record or plan is not safe. Nothing was written or removed."""

def sha(b): return hashlib.sha256(b).hexdigest()
def _no(ok,why):
    if not ok: raise Unsafe(why)

# ================================================================ the repository guard
def git_top(p):
    """the top of the git tree a path is in (a folder holding .git, as a folder or a worktree file), or None"""
    p=Path(p).resolve()
    for d in (p,*p.parents):
        if os.path.lexists(d/'.git'): return d
    return None
def in_git_tree(p): return git_top(p) is not None
def guard(p):
    """IM-01: refuse a path for an intermediate that is inside any git tree. -> the resolved path"""
    t=git_top(p); _no(t is None,'IM-01: an intermediate may not be inside a git tree'); return Path(p).resolve()
def is_media(name): return str(name).lower().endswith(MEDIA)
def repo_media(names):
    """the media files in a listing of a git tree (e.g. the lines of `git ls-files`, handed in as data): each one is a fault"""
    return sorted(str(n) for n in names if is_media(n))

# ================================================================ references and records
def ref(kind,sha256):
    _no(kind in KINDS,f'IM-02: {kind!r} is not a kind of intermediate'); _no(isinstance(sha256,str) and HEX.fullmatch(sha256) is not None,'IM-02: a reference needs a sha256 in lower-case hex'); return f'im:{kind}:{sha256}'
def parse(r):
    """(kind, sha256) of a reference, or Unsafe. A reference is the whole string: nothing before or after."""
    m=REF.fullmatch(r) if isinstance(r,str) else None; _no(m is not None and m[1] in KINDS,'IM-02: not a reference to an intermediate'); return m[1],m[2]
def reference(kind,sha256,size):
    """what a public record holds about an intermediate: which bytes and how many. Never where."""
    _no(type(size) is int and 0<size<=MAX_BYTES,'IM-03: a reference needs the true size in bytes'); return dict(ref=ref(kind,sha256),sha256=sha256,bytes=size)
_LOCATES=[(re.compile(r'(^|[\s"\'=(,;:\[])(?:~(?:[A-Za-z0-9_.-]+)?/|/)[^\s/]'),'an absolute or home path'),(re.compile(r'(^|[\s"\'=(,;\[])[A-Za-z]:[\\/]'),'a drive path'),(re.compile(r'\\\\'),'a network or escaped path'),
          (re.compile(r'[A-Za-z][A-Za-z0-9+.-]*://'),'an address'),(re.compile(r'(^|[\\/:])\.\.([\\/]|$)'),'a path that climbs with ..'),(re.compile(r'[\x00\r\n]'),'a control character')]
def private_strings(o,roots=(),_at='record'):
    """[(where, why)] for every string in a record, keys included, that says where something is. roots: private folders that may not be named even in part."""
    out=[]
    if isinstance(o,dict):
        for k,v in o.items(): out+=private_strings(k,roots,f'{_at} key')+private_strings(v,roots,f'{_at}.{k}' if isinstance(k,str) and len(k)<40 else f'{_at}.?')
    elif isinstance(o,(list,tuple)):
        for n,v in enumerate(o): out+=private_strings(v,roots,f'{_at}[{n}]')
    elif isinstance(o,str):
        for pat,why in _LOCATES:
            if pat.search(o): out.append((_at,why)); break
        else:
            for r in roots:
                if str(r) and (str(r) in o or Path(str(r)).name in o.split('/')): out.append((_at,'the private root')); break
    return out
def public(o,roots=()):
    """IM-03: the record itself when nothing in it locates anything; else Unsafe with every place"""
    bad=private_strings(o,roots); _no(not bad,'IM-03: the record says where something is: '+'; '.join(f'{a} holds {b}' for a,b in bad[:8])); return o

# ================================================================ the store
class Store:
    """one private root. Nothing is kept of the root in anything this returns but `tag`, the hash of its path."""
    def __init__(s,root,repo=None):
        _no(isinstance(root,(str,os.PathLike)) and str(root)!='' and os.path.isabs(root),'IM-01: the private root must be given, as an absolute path'); p=Path(root)
        _no('..' not in p.parts,'IM-02: the private root may not climb with ..'); _no(not p.is_symlink(),'IM-02: the private root may not be a link'); _no(p.is_dir(),'IM-01: the private root must be an existing folder')
        real=p.resolve(); repo=git_top(repo or ROOT)
        _no(git_top(real) is None,'IM-01: the private root is inside a git tree: intermediates never enter a repository')
        _no(repo is None or (repo!=real and real not in repo.parents),'IM-01: the private root holds this repository')
        _no(len(real.parts)>=3 and real!=Path.home().resolve(),'IM-01: the private root must be a folder of its own, not a home or a volume')
        s.root=real; s.tag=sha(str(real).encode())[:16]
    def _place(s,kind,h,ext):
        _no(kind in KINDS and ext in KINDS[kind] and isinstance(h,str) and HEX.fullmatch(h) is not None,'IM-02: no such place'); return s.root/kind/h[:2]/(h+ext)
    def _walk(s,p,make=False):
        """every level from the root to p's folder is a real folder, never a link; p itself is nothing, or a regular file"""
        rel=p.relative_to(s.root); at=s.root
        for part in rel.parts[:-1]:
            _no(part not in('..','.',''),'IM-02: traversal'); at=at/part
            if make and not os.path.lexists(at): os.mkdir(at,0o700)
            if not os.path.lexists(at): return False
            st=os.lstat(at); _no(stat.S_ISDIR(st.st_mode),'IM-02: a link or a file stands where a folder of the store must be')
        if not os.path.lexists(p): return False
        st=os.lstat(p); _no(stat.S_ISREG(st.st_mode) and st.st_nlink==1,'IM-02: an intermediate must be one regular file, not a link'); _no(s.root in p.resolve().parents,'IM-02: the path leaves the private root'); return True
    def put(s,kind,data,ext):
        """keep these bytes; -> their reference. Bytes already there under that name must be the same bytes."""
        _no(isinstance(data,(bytes,bytearray)) and 0<len(data)<=MAX_BYTES,'IM-02: bytes within the size limit are needed'); data=bytes(data); h=sha(data); p=s._place(kind,h,ext)
        if s._walk(p,make=True):
            _no(sha(p.read_bytes())==h,'IM-04: other bytes are already kept under this name'); return ref(kind,h)
        tmp=p.with_name(f'.{h}.{os.getpid()}.part'); fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
        with os.fdopen(fd,'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())      # a write that fails leaves its .part file: inventory() lists it as a stranger, and this module removes nothing
        os.replace(tmp,p); return ref(kind,h)
    def raw(s,r):
        """the bytes kept under a reference exactly as they are (None: nothing is kept). Path safety is checked; the hash is NOT: see get()."""
        kind,h=parse(r)
        for ext in KINDS[kind]:
            p=s._place(kind,h,ext)
            if s._walk(p):
                with open(p,'rb',buffering=0) as f:
                    _no(stat.S_ISREG(os.fstat(f.fileno()).st_mode),'IM-02: not a regular file'); return f.read(MAX_BYTES+1)
        return None
    def get(s,r):
        """IM-04: the bytes of a reference, refused when they are missing or are not the bytes the name says"""
        b=s.raw(r); _no(b is not None,'IM-04: nothing is kept under this reference'); _no(sha(b)==parse(r)[1],'IM-04: the bytes kept are not the bytes the name says'); return b
    def reader(s,kind='frame'):
        """for render/proof.py verify(read=...): sha256 -> the bytes kept, unjudged, or None"""
        return lambda h: s.raw(ref(kind,h))
    def inventory(s,verify=False):
        """(items, strangers). items: [{ref, kind, sha256, bytes, modified (UTC seconds, from the file), sound}] ; strangers: [{name, why}] of
        everything under the root that is not an intermediate at its address. verify reads and hashes every file (IM-04)."""
        items=[]; odd=[]; n=0
        for d,dirs,files in os.walk(s.root,followlinks=False):
            rel=Path(d).relative_to(s.root)
            for x in list(dirs):
                if os.path.islink(Path(d)/x): odd.append(dict(name=(rel/x).as_posix(),why='a link')); dirs[:]=[name for name in dirs if name!=x]
            for x in sorted(files):
                n+=1; _no(n<=MAX_ITEMS,'IM-02: the store holds more than an inventory may list'); p=Path(d)/x; st=os.lstat(p); name=(rel/x).as_posix(); parts=(rel/x).parts; stem,ext=os.path.splitext(x)
                if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1: odd.append(dict(name=name,why='a link or not a regular file')); continue
                if not (len(parts)==3 and parts[0] in KINDS and HEX.fullmatch(stem) and parts[1]==stem[:2] and ext in KINDS[parts[0]]): odd.append(dict(name=name,why='not at a content address')); continue
                sound=None if not verify else sha(p.read_bytes())==stem
                items.append(dict(ref=ref(parts[0],stem),kind=parts[0],sha256=stem,bytes=st.st_size,modified=int(st.st_mtime),sound=sound))
        return sorted(items,key=lambda i:i['ref']),sorted(odd,key=lambda o:o['name'])

# ================================================================ cleanup: a plan, never an act
def _digest(o): return sha(json.dumps(o,sort_keys=True,separators=(',',':')).encode())
def plan_cleanup(items,strangers=(),*,keep,now,kinds,older_than_s,max_items,max_bytes,dry_run=True,store=''):
    """-> intermediate-cleanup-plan-1. DATA ONLY: nothing is removed by this, and nothing here can remove it.
    items, strangers: Store.inventory(). keep: every reference a manifest or proof on record still names (it must be given; pinned files are never planned).
    now: the caller's clock, UTC seconds (never made up here). kinds, older_than_s, max_items, max_bytes: the scope, each stated."""
    _no(dry_run is True,'IM-05: only a dry run can be planned: this module deletes nothing')
    _no(keep is not None and not isinstance(keep,(str,bytes)),'IM-05: the references still in use must be given, even if there are none'); keep={parse(k) and k for k in keep}
    _no(isinstance(kinds,(list,tuple,set,frozenset)) and len(kinds)>0 and set(kinds)<=set(KINDS),'IM-05: the kinds in scope must be named, each a kind of intermediate'); kinds=sorted(set(kinds))
    _no(not set(kinds)&set(NEVER),'IM-05: proofs are records and are in no cleanup')
    _no(type(now) is int and now>0,'IM-05: the time of planning must be given, in UTC seconds'); _no(type(older_than_s) is int and older_than_s>=MIN_AGE,f'IM-05: the least age must be stated, {MIN_AGE} seconds or more')
    _no(type(max_items) is int and 0<max_items<=PLAN_ITEMS,f'IM-05: the most items must be stated, 1 to {PLAN_ITEMS}'); _no(type(max_bytes) is int and max_bytes>0,'IM-05: the most bytes must be stated')
    acts=[]; kept=[]; total=0
    for i in sorted(items,key=lambda i:(i['modified'],i['ref'])):
        k,h=parse(i['ref']); age=now-i['modified']
        why=('pinned: a record still names it' if i['ref'] in keep else 'out of scope: kind' if k not in kinds else 'the file is dated after the plan' if age<0 else 'out of scope: too new' if age<older_than_s
             else 'damaged: kept for a person to look at' if i.get('sound') is False else 'over the limit of this plan' if len(acts)>=max_items or total+i['bytes']>max_bytes else None)
        if why: kept.append(dict(ref=i['ref'],reason=why)); continue
        acts.append(dict(op='delete',ref=i['ref'],bytes=i['bytes'],age_s=age,reason=f'{k} not named by any record, {age} s old')); total+=i['bytes']
    plan=dict(format=PLAN,version=VERSION,dry_run=True,executes=False,store=str(store),made_at=now,scope=dict(kinds=kinds,older_than_s=older_than_s,max_items=max_items,max_bytes=max_bytes),pinned=sorted(keep),
              actions=acts,kept=kept,untouched=[dict(name=o['name'],reason='not an intermediate at its address: '+o['why']) for o in strangers],totals=dict(items=len(acts),bytes=total,kept=len(kept)),
              reversible=False,undo='none: a deleted intermediate is made again only by rendering the approved request again',confirm=dict(required=True,by='owner',of='this exact plan, by its id'))
    plan['id']=_digest(plan); return plan
def check_plan(plan,items,keep):
    """IM-05: reasons why a plan may not be carried out by anybody (none: it is a sound dry run for this inventory). The inventory and the pins are read again, not taken from the plan."""
    R=[]
    try:
        if not isinstance(plan,dict) or plan.get('format')!=PLAN: return ['the plan is not an intermediate-cleanup-plan-1']
        if plan.get('dry_run') is not True or plan.get('executes') is not False: R.append('the plan is not a dry run')
        if plan.get('id')!=_digest({k:v for k,v in plan.items() if k!='id'}): R.append('the plan was changed after it was made')
        sc=plan['scope']; now=plan['made_at']; have={i['ref']:i for i in items}; keep=set(keep); acts=plan['actions']; refs=[a.get('ref') for a in acts]
        if not (isinstance(sc.get('kinds'),list) and sc['kinds'] and set(sc['kinds'])<=set(KINDS)-set(NEVER) and type(sc.get('older_than_s')) is int and sc['older_than_s']>=MIN_AGE and type(sc.get('max_items')) is int and 0<sc['max_items']<=PLAN_ITEMS and type(sc.get('max_bytes')) is int and sc['max_bytes']>0): return R+['the scope of the plan is not stated within the limits']
        if len(refs)!=len(set(refs)): R.append('an intermediate is in the plan twice')
        if len(acts)>sc['max_items'] or sum(a.get('bytes',0) for a in acts)>sc['max_bytes']: R.append('the plan holds more than its own limits')
        for a in acts:
            r=a.get('ref'); i=have.get(r)
            if a.get('op')!='delete' or set(a)-{'op','ref','bytes','age_s','reason'}: R.append(f'{r}: an act the plan may not hold'); continue
            if i is None: R.append(f'{r}: not an intermediate in the store (a plan names references, never paths)'); continue
            if r in keep: R.append(f'{r}: a record still names it')
            if i['kind'] not in sc['kinds']: R.append(f"{r}: kind {i['kind']} is not in the scope")
            if now-i['modified']<sc['older_than_s']: R.append(f'{r}: newer than the scope allows')
            if a.get('bytes')!=i['bytes']: R.append(f'{r}: the size in the plan is not the size of the file')
        bad=private_strings({k:v for k,v in plan.items() if k!='untouched'})
        if bad: R.append('the plan says where something is: '+bad[0][1])
    except (KeyError,TypeError,ValueError,AttributeError) as x: R.append(f'the plan cannot be read: {type(x).__name__}: {x}')
    return R
def execute(plan,*a,**k):
    """not built, on purpose. Carrying out a plan needs the owner's confirmation of that plan's id and belongs to another task."""
    raise Unsafe('IM-05: this module deletes nothing; a cleanup plan is data for the owner to read')

# ================================================================ findings (contract 2.1)
def audit(store,records=(),keep=(),plan=None,listing=()):
    """findings on a store as it stands. records: the public records that name its intermediates; listing: the file names of the repository, as data."""
    from rendered import finding as _finding,stamp_all
    art=('intermediates:'+store.tag,'','','')
    def f(rule,v,o,units,required=None,unit='references',at=''): return _finding(rule,v,o,WHAT[rule],entity='intermediates',units=units,required=required,unit=unit,source='the private store as read now, against the records that name it',checker=('render/intermediate.py',VERSION),artifact=art,at=at or rule,fault='' if v=='PASS' else rule.lower())
    F=[]; items,odd=store.inventory(verify=True); have={i['ref'] for i in items}
    m=repo_media(listing); F.append(f('IM-01','FAIL',f'{len(m)} media files are in the repository listing: {m[:3]}',m,unit='files') if m else f('IM-01','PASS',f'the private root is outside every git tree; {len(list(listing))} repository names hold no media',['root'],unit='root'))
    F.append(f('IM-02','FAIL',f"{len(odd)} things under the root are not intermediates at their address: {[o['name']+' ('+o['why']+')' for o in odd[:3]]}",[o['name'] for o in odd],unit='files') if odd else f('IM-02','PASS',f'{len(items)} intermediates, each at its content address',sorted(have) or ['root']))
    bad=[x for r in records for x in private_strings(r,(store.root,))]
    F.append(f('IM-03','FAIL',f'{len(bad)} places in the records say where something is: {bad[:3]}',[b[0] for b in bad],unit='fields') if bad else f('IM-03','PASS',f'{len(list(records))} records name intermediates by hash only',[f'record {n}' for n in range(len(list(records)))] or ['none'],unit='records'))
    wrong=sorted(i['ref'] for i in items if not i['sound']); lost=sorted(set(keep)-have)
    F.append(f('IM-04','FAIL',f'{len(wrong)} files are not the bytes their name says and {len(lost)} named by a record are missing: {(wrong+lost)[:3]}',wrong+lost) if wrong or lost else f('IM-04','PASS',f'{len(items)} files hashed: each is the bytes its name says; all {len(set(keep))} named by a record are there',sorted(have),required=sorted(have|set(keep))))
    if plan is not None:
        R=check_plan(plan,items,keep); F.append(f('IM-05','FAIL','; '.join(R)[:300],['plan'],unit='plan') if R else f('IM-05','PASS',f"a dry run of {plan['totals']['items']} items within its stated scope; nothing was deleted",['plan'],unit='plan'))
    return stamp_all(F,art)

def _r(id,controls,faults): return dict(id=id,family='intermediates',purpose=WHAT[id],applies_to=['studio'],inputs=['private store','public records','cleanup plan'],unit='references',tolerance='exact',tolerance_source='exact comparison; limits MAX_BYTES, PLAN_ITEMS, MIN_AGE in render/intermediate.py are engineering choices',department='render',severity='blocking',
                                controls=['e5_render_proof:'+x for x in controls],faults=['e5_render_proof:'+x for x in faults],checker='render/intermediate.py')
REGISTRY=[_r('IM-01',['test_im_control_store'],['test_im_root_in_repo','test_im_root_holds_repo','test_im_media_in_repo']),
          _r('IM-02',['test_im_control_store'],['test_im_traversal','test_im_link_in_store','test_im_root_is_link','test_im_stranger']),
          _r('IM-03',['test_im_control_records'],['test_im_absolute_path_in_record','test_im_root_named_in_record']),
          _r('IM-04',['test_im_control_store'],['test_im_bytes_swapped','test_im_pinned_missing']),
          _r('IM-05',['test_im_control_plan'],['test_im_plan_not_dry','test_im_plan_no_scope','test_im_plan_pinned','test_im_plan_edited','test_im_never_deletes'])]
