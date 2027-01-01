"""Independent exact source/package readback, not OS sandbox attestation.

Separate implementation from the packager: reopen registered sources and
sealed children through descriptor walks, independently derive exact roster
and canonical receipt. No trust of producer-provided hash/manifest. No launch.
"""
import hashlib,json,os,stat
from pathlib import Path
from finish import art_dispatch as AD
from studio import provider_guard as G
from studio.transport_backends import selected_package as P
def need(ok,msg):
    if not ok:raise P.Refused(msg)
def stamp(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_nlink)
def fd_for(p,*,directory=False):
    p=Path(p);need(p.is_absolute() and p.resolve(strict=True)==p,'independent noncanonical source path')
    flags=os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK;fd=os.open('/',flags|os.O_DIRECTORY)
    try:
        for j,n in enumerate(p.parts[1:]):
            child=os.open(n,flags|(os.O_DIRECTORY if j<len(p.parts)-2 or directory else 0),dir_fd=fd);os.close(fd);fd=child
        return fd
    except BaseException:os.close(fd);raise
def hash_fd(fd,cap,*,mode=None,read=False):
    before=os.fstat(fd);need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<=before.st_size<=cap and not getattr(before,'st_flags',0)&0x40000000,'independent unsafe/truncated source')
    if mode is not None:need(stat.S_IMODE(before.st_mode)==mode and before.st_uid==os.getuid(),'independent package permissions changed')
    h=hashlib.sha256();n=0;data=[]
    while True:
        b=os.read(fd,1024*1024)
        if not b:break
        n+=len(b);need(n<=before.st_size,'independent source expanded');h.update(b)
        if read:data.append(b)
    need(n==before.st_size and stamp(before)==stamp(os.fstat(fd)),'independent file changed during full read')
    return h.hexdigest(),n,stamp(before),b''.join(data) if read else None
def strict(raw):
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,'duplicate package JSON key');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(P.Refused('nonfinite package metadata')))

def verify_files(m,t,folder):
    """Internal full file verifier, tested only on synthetic text fixtures."""
    folder=Path(folder);need(folder.is_absolute() and folder.resolve(strict=True)==folder,'independent package directory path')
    df=fd_for(folder,directory=True)
    try:
        st=os.fstat(df);need(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o500,'independent sealed directory permissions')
        refs=t['source_refs'];need(type(refs) is list and 0<len(refs)<=P.MAX_FILES and refs==sorted(refs,key=lambda r:r['id']) and len(set(r['id'] for r in refs))==len(refs) and AD.digest(refs)==t['source_roster_sha256'],'independent source roster mismatch')
        expected=[];total=0
        for j,r in enumerate(refs):
            a=m.d['artifacts'].get(r['id']);need(a and AD.ref(a)==r and not a.get('draft') and a['kind'] not in ('code','provider-executable','provider-config','provider-command','provider-model'),'independent selected source identity differs')
            path=Path(a['path']);src=path if path.is_absolute() else Path(m.root).resolve()/path
            suffix=src.suffix.lower();name=f'input-{j:04d}'+(suffix if suffix in ('.json','.txt','.png','.jpg','.jpeg','.webp','.svg','.md','.pdf') else '.bin')
            f=fd_for(src)
            try:
                sha,n,ss,_=hash_fd(f,P.MAX_FILE);need(stamp(os.stat(src,follow_symlinks=False))==ss and src.resolve(strict=True)==src and sha==r['sha256'],'independent current source mismatch')
            finally:os.close(f)
            total+=n;need(total<=P.MAX_TOTAL,'independent selected byte cap')
            f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=df)
            try:
                hs,ns,ds,_=hash_fd(f,P.MAX_FILE,mode=0o400);need(hs==sha and n==ns and stamp(os.stat(name,dir_fd=df,follow_symlinks=False))==ds,'independent sealed copy differs')
            finally:os.close(f)
            expected.append(dict(ref=r,file=name,bytes=n,sha256=sha))
        # Compare independently assembled exact metadata; no hidden paths or
        # arbitrary guard data may be appended to an otherwise valid package.
        doc=dict(format=P.FORMAT,ticket_sha256=t['ticket_sha256'],authorization_sha256=t['authorization_sha256'],attempt_id=t['attempt_id'],lease_sha256=t['lease_sha256'],scope_sha256=t['scope_sha256'],source_roster_sha256=t['source_roster_sha256'],files=expected,authority='PRIVATE_SELECTED_BYTES_ONLY_NO_LAUNCH_OR_ISOLATION')
        f=os.open(P.MANIFEST,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=df)
        try:
            sha,_,ms,raw=hash_fd(f,4*1024*1024,mode=0o400,read=True);need(raw==AD.canon(doc) and strict(raw)==doc and stamp(os.stat(P.MANIFEST,dir_fd=df,follow_symlinks=False))==ms,'independent sealed receipt differs')
        finally:os.close(f)
        need(set(os.listdir(df))=={P.MANIFEST,*[r['file'] for r in expected]} and stamp(os.fstat(df))==stamp(st)==stamp(os.stat(folder,follow_symlinks=False)) and folder.resolve(strict=True)==folder,'extra/missing/replaced sealed package files')
        return dict(format='private-selected-input-verification-1',ticket_sha256=t['ticket_sha256'],sealed_inputs_sha256=sha,files=len(expected),bytes=total,independent_bytes_verified=True,os_isolation_verified=False,may_launch=False,provider_invoked=False)
    finally:os.close(df)

def verify(m,store,head,ticket,guard,root,project,folder):
    # Current signed authorization and durable BEGIN are required before any
    # package/source byte read, even from an independent verifier.
    P.authorize(m,store,head,ticket,guard,root,project)
    need(folder==P.package_path(store,ticket),'foreign private selected-input directory')
    return verify_files(m,ticket,folder)
