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
MODEL='provider-art-model-record-1'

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

def verify_model(m,scope,by,job,adapter):
    """Model pin is a typed record rather than an opaque named blob."""
    rec=by['provider-model']
    d=G.parse(m.file(rec['id']).read_bytes(),rec['sha256'],'provider model')
    G.shape(d,'format provider model version adapter tool executable_sha256','provider model')
    need(d['format']==MODEL and all(AD.ident(d[k]) for k in ('provider','model','adapter','tool')) and d['adapter'] not in ('dry_run','not_enrolled') and
         (d['provider'],d['model'],d['version'],d['executable_sha256'])==(scope['provider'],scope['model'],scope['executable_version'],scope['executable_sha256']),
         'provider model identity differs from exact command scope')
    need(adapter is None or d['adapter']==adapter,'provider model adapter differs from expected execution adapter')
    kind,fmt,rule,_=command_contract(scope)
    j=G.parse(m.file(job['id']).read_bytes(),job['sha256'],'selected work order')
    need(j.get('format')==fmt and j.get('version')==rule,'selected art job has wrong format/version')
    if kind==PC.JOB_KIND:
        pm=j.get('painter_model')
        need(type(pm) is dict and isinstance(pm.get('id'),str),'missing selected painter model pin')
        hits=[r for r in scope['source_refs'] if r['id']==pm['id']]
        need(len(hits)==1 and pm==PC.pin(m.d['artifacts'][pm['id']]),'painter model must be selected exact job input')
        p=G.parse(m.file(pm['id']).read_bytes(),pm['sha256'],'painter model')
        G.shape(p,'format provider model version adapter','painter model');need(p['format']=='painter-model-1','wrong painter model format')
    else:
        p=j.get('model');need(type(p) is dict and p.get('tool')==d['tool'] and p.get('executable_sha256')==d['executable_sha256'],'design work order model/tool executable differs')
        if j.get('authority')=='ENVIRONMENT_CANDIDATE_WORK_ORDER_ONLY':
            it=j.get('intent')
            need(type(it) is dict and isinstance(it.get('id'),str),'missing current environment dispatch intent')
            hits=[r for r in scope['source_refs'] if r['id']==it['id']]
            need(len(hits)==1 and hits[0]['kind']=='environment-art-dispatch-intent' and it==PC.pin(m.d['artifacts'][it['id']]),'environment intent must be selected exact job input')
            doc=G.parse(m.file(it['id']).read_bytes(),it['sha256'],'environment dispatch intent')
            need(doc.get('format')=='environment-art-dispatch-intent-2' and doc.get('tools')=={r['kind']:PC.pin(m.d['artifacts'][r['id']]) for r in by.values()},'environment dispatch intent tool/executable/model/command scope differs')
    need(all(p.get(k)==d[k] for k in ('provider','model','version','adapter')),'provider model differs from selected work order')
    return rec['sha256']

def verify(m,scope,adapter=None):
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
    model_digest=verify_model(m,scope,by,jobs[0],adapter)
    actual=file_digest(scope['executable'])
    need(actual==by['provider-executable']['sha256']==scope['executable_sha256'],'actual executable bytes differ from approved pin')
    need(M.read_tree(m,ids)==tree,'execution/source artifacts changed during preflight')
    return dict(format=VERSION,scope_sha256=scoped,command_sha256=command['sha256'],executable_sha256=actual,
                model_sha256=model_digest,verified=True,may_launch=False,provider_invoked=False,limitations=['isolation/enrollment and actual billing require independent proof'])
