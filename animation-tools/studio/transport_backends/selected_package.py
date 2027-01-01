"""Private selected source copy for a current durable live art attempt.

This is only a local packager. File permissions and hashes cannot establish OS
isolation from the same uid. A future independently enrolled launcher must
expose only the sealed package, never the enclosing journal, home or project.
No provider command, credential handling, enrollment or launch permission.
"""
import contextlib,contextvars,hashlib,os,stat
from pathlib import Path
from studio import signer as SG,provider_guard as G
from finish import art_dispatch as AD,art_dispatch_store as DS
FORMAT='sealed-art-selected-input-1';MANIFEST='selected-inputs.json'
MAX_FILE=512*1024*1024;MAX_TOTAL=2*1024*1024*1024;MAX_FILES=2048
_CTX=contextvars.ContextVar('current_private_art_package',default=None)
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def snapshot(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_nlink)
def safe_name(n,k):
    p=Path(k);suffix=p.suffix.lower()
    return f'input-{n:04d}'+(suffix if suffix in ('.json','.txt','.png','.jpg','.jpeg','.webp','.svg','.md','.pdf') else '.bin')
def path_for(m,i):
    # Never take a path from a ticket or a returned provider record.
    a=m.d['artifacts'][i];p=Path(a['path']);return p if p.is_absolute() else Path(m.root).resolve()/p

@contextlib.contextmanager
def open_exact(p,*,directory=False):
    """No symlink at any component, even in an ancestor. Open via dirfd;
    compare pathname identity again before returning from the context."""
    p=Path(p);need(p.is_absolute() and p==p.resolve(strict=True) and '..' not in p.parts,'noncanonical or linked path')
    flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK
    fd=os.open('/',flags|os.O_DIRECTORY)
    try:
        for j,n in enumerate(p.parts[1:]):
            child=os.open(n,flags|(os.O_DIRECTORY if j<len(p.parts)-2 or directory else 0),dir_fd=fd);os.close(fd);fd=child
        before=os.fstat(fd)
        need(stat.S_ISDIR(before.st_mode) if directory else stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=MAX_FILE and not getattr(before,'st_flags',0)&0x40000000,'unsupported, linked or unavailable source')
        yield fd,before
        after=os.fstat(fd);now=os.stat(p,follow_symlinks=False)
        need(snapshot(before)==snapshot(after)==snapshot(now) and p==p.resolve(strict=True),'source changed or path replaced')
    finally:os.close(fd)

def rows(m,t):
    refs=t['source_refs'];need(type(refs) is list and 0<len(refs)<=MAX_FILES and refs==sorted(refs,key=lambda r:r['id']) and len({r['id'] for r in refs})==len(refs) and AD.digest(refs)==t['source_roster_sha256'],'foreign selected roster')
    out=[]
    for n,r in enumerate(refs):
        a=m.d['artifacts'].get(r['id']);need(a and AD.ref(a)==r and not a.get('draft') and a['kind'] not in ('code','provider-executable','provider-config','provider-command','provider-model'),'foreign, code, draft or executable source disclosure')
        p=path_for(m,r['id']);out.append((r,p,safe_name(n,p.name)))
    return out

def receipt(t,files):
    return dict(format=FORMAT,ticket_sha256=t['ticket_sha256'],authorization_sha256=t['authorization_sha256'],attempt_id=t['attempt_id'],lease_sha256=t['lease_sha256'],scope_sha256=t['scope_sha256'],source_roster_sha256=t['source_roster_sha256'],files=files,authority='PRIVATE_SELECTED_BYTES_ONLY_NO_LAUNCH_OR_ISOLATION')

def write_all(fd,b):
    while b:
        n=os.write(fd,b);need(n>0,'short package write');b=b[n:]

def copy_rows(folder,t,rr,*,directory_fd=None):
    """Internal descriptor-based copying; no provider permission returned.
    This primitive can be tested with ordinary small metadata files."""
    total=0;result=[]
    need(folder.is_dir() and not folder.is_symlink() and stat.S_IMODE(folder.stat().st_mode)==0o700 and not any(folder.iterdir()),'private empty staging directory required')
    df=os.dup(directory_fd) if directory_fd is not None else os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        ds=os.fstat(df);ps=os.stat(folder,follow_symlinks=False)
        need((ds.st_dev,ds.st_ino)==(ps.st_dev,ps.st_ino) and ds.st_uid==os.getuid() and not os.listdir(df),'private staging descriptor replaced')
        for ref,p,name in rr:
            with open_exact(p) as (source,st):
                size=st.st_size;total+=size;need(total<=MAX_TOTAL,'selected package byte cap exceeded')
                dest=os.open(name,os.O_WRONLY|os.O_NOFOLLOW|os.O_EXCL|os.O_CREAT|os.O_CLOEXEC,0o600,dir_fd=df)
                try:
                    h=hashlib.sha256();seen=0
                    while True:
                        b=os.read(source,1024*1024)
                        if not b:break
                        seen+=len(b);need(seen<=size,'source expanded');h.update(b);write_all(dest,b)
                    need(seen==size and h.hexdigest()==ref['sha256'],'selected source bytes differ')
                    os.fchmod(dest,0o400);os.fsync(dest)
                finally:os.close(dest)
            result.append(dict(ref=ref,file=name,bytes=size,sha256=ref['sha256']))
        doc=receipt(t,result);raw=AD.canon(doc);fd=os.open(MANIFEST,os.O_WRONLY|os.O_NOFOLLOW|os.O_EXCL|os.O_CREAT|os.O_CLOEXEC,0o600,dir_fd=df)
        try:write_all(fd,raw);os.fchmod(fd,0o400);os.fsync(fd)
        finally:os.close(fd)
        os.fsync(df)
    finally:os.close(df)
    return doc

def authorize(m,store,head,ticket,guard,root,project):
    # Must be called inside the dispatch's locks and original durable BEGIN.
    # Independently derive scope rather than accept a backend-supplied roster.
    from studio import art_transport as T
    need(store.mode=='live' and m.trust.resolve()==SG.PINNED.resolve() and store.ident==DS.identity(m) and ticket.get('fixture') is False and ticket.get('actual_binary_verified') is True,'actual current pinned live transport only')
    _,state=store._load(head);a,l,r=store._runtime_row(state,ticket['attempt_id']);begin=a['begin']
    need(begin is not None and a['started'] is None and not a['uncertain'] and state['head']==head and begin['lease_sha256']==ticket['lease_sha256'],'current exact unconsumed durable BEGIN required')
    scope,tree,pf=T.guard_current(m,a,l,r,guard,store.clock(),mode='live',root=root,project=project)
    expected=T.make_ticket(a,begin['backend'],r,begin,head,scope,pf,'live')
    need(expected==ticket,'foreign or changed exact selected ticket')
    T.enrollment(m,a['authorization'],'live')
    return rows(m,ticket)

def package_path(store,ticket):
    need(G.hash_ok(ticket['ticket_sha256']),'invalid package identity')
    folder=store.folder/'selected-inputs'
    return folder/ticket['ticket_sha256']

@contextlib.contextmanager
def live_package(m,store,head,ticket,guard,root,project):
    rr=authorize(m,store,head,ticket,guard,root,project)
    target=package_path(store,ticket);parent=target.parent
    need(store.folder.resolve()==store.folder and stat.S_IMODE(store.folder.stat().st_mode)==0o700,'unsafe private journal directory')
    parent.mkdir(mode=0o700,exist_ok=True)
    need(parent.resolve()==parent and stat.S_IMODE(parent.stat().st_mode)==0o700,'unsafe private package parent')
    # Exclusive create: no overwrite race with rename. A failed/incomplete
    # directory stays quarantined under its single-use ticket ID; no retry
    # or reuse, and no consumer receives its path before full verification.
    parent_fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        ps=os.fstat(parent_fd);need(ps.st_uid==os.getuid(),'foreign package parent owner')
        os.mkdir(target.name,mode=0o700,dir_fd=parent_fd)
        ts=os.stat(target.name,dir_fd=parent_fd,follow_symlinks=False)
        need(stat.S_ISDIR(ts.st_mode) and target.resolve()==target,'unsafe newly created package')
        fd=os.open(target.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent_fd)
        try:
            st=os.fstat(fd);need((st.st_dev,st.st_ino)==(ts.st_dev,ts.st_ino),'new package directory replaced')
            copy_rows(target,ticket,rr,directory_fd=fd)
            need(authorize(DS.live_manifest(m),store,head,ticket,guard,root,project)==rr,'selected authorization changed while copying')
            os.fchmod(fd,0o500);os.fsync(fd)
        finally:os.close(fd)
        os.fsync(parent_fd)
        need((ps.st_dev,ps.st_ino)==(parent.stat().st_dev,parent.stat().st_ino) and target.resolve()==target,'package root replaced')
        from studio.transport_backends import selected_verifier as V
        proof=V.verify(m,store,head,ticket,guard,root,project,target)
        token=_CTX.set((target,ticket['ticket_sha256'],proof))
        try:yield proof
        finally:_CTX.reset(token)
    finally:os.close(parent_fd)

def current_package(ticket):
    v=_CTX.get();need(v is not None and v[1]==ticket['ticket_sha256'],'no current privately sealed selected-input package')
    return v[0],v[2]
