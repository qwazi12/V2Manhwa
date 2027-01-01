"""Exact owner authorization for a bounded media execution request.

A command line flag is intent to run, not permission. Owner signature binds
exact current project bytes, current signed source scope, output-root identity,
specific fixed media stages and tool pins. No key enrollment or signature
creation is provided by this module.
"""
import contextvars,datetime,json,re,hashlib
from contextlib import contextmanager
from pathlib import Path
from studio import signer as SG
RULES='media-run-owner-1'
_CTX=contextvars.ContextVar('studio_media_run_scope',default=None)
_ACTIVE=contextvars.ContextVar('studio_verified_media_stage',default=None)
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def timevalue(s):
    need(isinstance(s,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',s),'exact UTC authorization date required')
    return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
def roster(project,stage_ids,mode_fn,media_modes):
    stages={s['id']:s for s in project['stages'] if 'run' in s}
    need(isinstance(stage_ids,list) and stage_ids and len(stage_ids)==len(set(stage_ids)) and all(isinstance(i,str) and i in stages for i in stage_ids),'exact current media stage roster required')
    out=[]
    for i in sorted(stage_ids):
        s=stages[i];mode=mode_fn(s)
        need(mode in media_modes and (s.get('diagnostic') is True if mode in ('depth-rank-raster','environment-rank-raster','environment-rank-ledger','native-optical-recipe','native-optical-style-proof','native-optical-receiver-proof','native-optical-raster','native-optical-pixel-review','optical-successor-provider','optical-candidate','semantic-review-job-set','performance-exposure','performance-work-orders','speech-performance','speech-mouth-work','local-sfx-duck-intent') else not s.get('diagnostic')),'only exact trusted media stage; rank and performance diagnostics must remain private draft')
        out.append(dict(id=i,mode=mode,declaration_sha256=SG.digest(s)))
    return out
def payload(m,project,project_raw,ids,tools,issued,expiry,mode_fn,media_modes):
    """Unsigned template; cannot launch or sign."""
    need(m.source_ok(),'current exact signed source scope required')
    i,e=timevalue(issued),timevalue(expiry);need(datetime.timedelta(0)<e-i<=datetime.timedelta(hours=24),'media authorization must be bounded to 24h or less')
    return dict(format=RULES,project=m.project,project_sha256=sha(project_raw),graph_sha256=SG.digest(project),source_scope_sha256=SG.digest(m.source_scope()),source_event=m.d['source']['event'],stages=roster(project,ids,mode_fn,media_modes),tools_sha256=SG.digest(tools) if tools is not None else None,issued_at=issued,expires_at=expiry)
def facts(p,d):
    return SG.facts(action='authorize-media-run',project=p['project'],artifact='media-run',sha256=p['project_sha256'],gate='media-run',rule_version=RULES,decision='authorized',evidence=p,signer=d['by'],key_id=d['key_id'],event=d['event'],time=d['time'])
def verify(m,project,project_raw,doc,tools,mode_fn,media_modes,*,now=None):
    need(type(doc) is dict and set(doc)=={'payload','by','key_id','event','time','sig'},'explicit separate signed media authorization required')
    p=doc['payload'];need(type(p) is dict and set(p)=={'format','project','project_sha256','graph_sha256','source_scope_sha256','source_event','stages','tools_sha256','issued_at','expires_at'},'invalid exact media authorization payload')
    need(isinstance(p['stages'],list) and all(type(x) is dict and set(x)=={'id','mode','declaration_sha256'} for x in p['stages']),'invalid signed stage scope')
    now=datetime.datetime.now(datetime.timezone.utc) if now is None else now
    need(timevalue(p['issued_at'])<=now<timevalue(p['expires_at']) and p['issued_at']==doc['time'],'media authorization expired or not currently valid')
    want=payload(m,project,project_raw,[x['id'] for x in p['stages']],tools,p['issued_at'],p['expires_at'],mode_fn,media_modes)
    need(p==want,'media authorization does not match exact current source, project, tools or stage scope')
    need(SG.counts(facts(p,doc),doc['sig'],m.trust,'owner',m.ledger())=='','owner media authorization signature/replay refused')
    m.keep_events()
    return p
@contextmanager
def scope(doc,project_raw,tools,mode_fn,media_modes,project_path=None):
    token=_CTX.set((doc,project_raw,tools,mode_fn,media_modes,project_path))
    try:yield
    finally:_CTX.reset(token)
def require(m,project,mode,declared):
    ctx=_CTX.get();need(ctx is not None,'no independently signed media execution scope')
    doc,raw,tools,mode_fn,media_modes,project_path=ctx
    if project_path is not None:need(Path(project_path).read_bytes()==raw,'current project bytes changed after media authorization')
    p=verify(m,project,raw,doc,tools,mode_fn,media_modes)
    wants=declared if isinstance(declared,list) else [declared]
    hits=[s for s in project['stages'] if s.get('makes')==wants and mode_fn(s)==mode]
    need(len(hits)==1 and any(x['id']==hits[0]['id'] and x['mode']==mode and x['declaration_sha256']==SG.digest(hits[0]) for x in p['stages']),'requested media stage is outside exact owner authorization')
    return p

@contextmanager
def stage_scope(m,project,mode,declared):
    need(_CTX.get() is not None,'no independently signed media execution scope')
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'actual media stage requires pinned enrolled production trust, never a caller fixture registry')
    require(m,project,mode,declared)
    token=_ACTIVE.set((mode,Path(m.path),m.project,project,declared))
    try:yield
    finally:_ACTIVE.reset(token)
def active(*modes):
    """Lower-level actual media code requires a currently verified stage token."""
    cur=_ACTIVE.get()
    need(cur is not None and cur[0] in modes,'actual media operation requires exact independently authorized current stage')
    from manifest import Manifest
    mode,path,project_name,project,declared=cur
    live=Manifest(path,project=project_name,trust=SG.PINNED)
    require(live,project,mode,declared)
    return mode

def isolated_child_scope(mode):
    """Export only the already verified signed scope to a private, read-only
    isolated child. The child independently verifies the same owner signature
    against pinned enrollment. No new authority, credentials or signing.
    """
    active(mode)
    import base64
    doc,raw,tools,mode_fn,media_modes,project_path=_CTX.get()
    current=_ACTIVE.get();_,path,project_name,project,declared=current
    from manifest import Manifest
    live=Manifest(path,project=project_name,trust=SG.PINNED);p=require(live,project,mode,declared)
    wants=declared if isinstance(declared,list) else [declared]
    st=[s for s in project['stages'] if s.get('makes')==wants and mode_fn(s)==mode]
    need(len(st)==1,'wrong isolated child stage scope')
    return dict(document=doc,project_raw_base64=base64.b64encode(raw).decode('ascii'),stage_id=st[0]['id'],stage_sha256=SG.digest(st[0]),tools=tools,source_scope_sha256=p['source_scope_sha256'],source_scope=live.source_scope())
