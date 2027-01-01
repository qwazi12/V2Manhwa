"""Independent read-only executable/command verification for the art adapter.

No subprocess, auth inspection, provider call, or launch permission. A valid
receipt is an additional capability check, never a billing or isolation proof.
The command record is declarative: a future enrolled fixed transport implements
it; arbitrary shell/argv, environment overrides and provider URLs are absent.
"""
import hashlib, os, stat
from pathlib import Path
from studio import provider_guard as G, manager as M
from finish import art_dispatch as AD, production_cels as PC

VERSION='provider-art-command-preflight-1'
COMMAND='provider-art-command-1'

def need(ok, detail):
    if not ok: raise ValueError(detail)

def file_digest(path):
    """Check exact regular executable bytes, fail on path/identity races."""
    p=Path(path)
    need(p.is_absolute() and p.resolve(strict=True)==p, 'executable path must be canonical and not a symlink')
    with os.fdopen(os.open(p, os.O_RDONLY | getattr(os,'O_NOFOLLOW',0)), 'rb') as f:
        before=os.fstat(f.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_mode & 0o111, 'not a regular executable')
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
        after=os.fstat(f.fileno()); visible=p.stat()
        identity=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_mode)
        need(identity(before)==identity(after)==identity(visible) and p.resolve(strict=True)==p, 'executable changed during readback')
        return h.hexdigest()

def command_contract(scope):
    """No caller-selected schema: exact painter role/stage fixes the contract."""
    from assets import design_dispatch as DD
    role=scope.get('role'),scope.get('stage')
    if role==(AD.ROLE,AD.STAGE):
        return PC.JOB_KIND,PC.JOB_FORMAT,PC.RULES,PC.RAW_KIND
    if role==(DD.ROLE,DD.STAGE):
        return DD.JOB_KIND,DD.FORMAT,DD.RULES,DD.RAW_KIND
    raise ValueError('unsupported exact art role/stage')

def expected_command(scope):
    kind,fmt,rule,raw=command_contract(scope)
    return dict(format=COMMAND,provider=scope['provider'],operation='generate-image',model=scope['model'],
                executable=scope['executable'],executable_sha256=scope['executable_sha256'],
                executable_version=scope['executable_version'],config_sha256=scope['config_sha256'],
                auth_channel=scope['auth_channel'],environment=G.ENV,
                input_contract=kind,input_format=fmt,input_rule=rule,output_contract=raw,
                transport='enrolled-fixed-art-transport',shell=False)

def verify(m,scope):
    """Read current declared artifacts and independently hash actual binary.
    Must be called again at an enrolled launch boundary. No caller callbacks.
    """
    ids=[r['id'] for r in scope['execution_refs']+scope['source_refs']]
    tree=M.read_tree(m,ids)
    current={i:AD.ref(m.d['artifacts'][i]) for i in tree}
    need(scope['operation']=='generate-image', 'not the art role')
    scoped=G.check_scope(scope,current)
    kind,_,_,_=command_contract(scope)
    from assets import design_dispatch as DD
    jobs=[r for r in scope['source_refs'] if r['kind'] in (PC.JOB_KIND,DD.JOB_KIND)]
    need(len(jobs)==1 and jobs[0]['kind']==kind,'exact one selected role-appropriate art job set required')
    by={r['kind']:r for r in scope['execution_refs']}
    command=by['provider-command']; raw=m.file(command['id']).read_bytes()
    need(G.parse(raw,command['sha256'],'provider command')==expected_command(scope),'command not the exact fixed declarative art transport contract')
    actual=file_digest(scope['executable'])
    need(actual==by['provider-executable']['sha256']==scope['executable_sha256'],'actual executable bytes differ from approved pin')
    need(M.read_tree(m,ids)==tree,'execution/source artifacts changed during preflight')
    return dict(format=VERSION,scope_sha256=scoped,command_sha256=command['sha256'],executable_sha256=actual,
                verified=True,may_launch=False,provider_invoked=False,limitations=['isolation/enrollment and actual billing require independent proof'])
