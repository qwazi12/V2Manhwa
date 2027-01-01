"""Shared exact authorization shape. Cel delivery still requires cel-only kind."""
from finish import art_dispatch as AD
AUTH_FORMAT='art-execution-authorization-1'
JOB_KINDS=frozenset(('production-cel-job-set','design-art-job-set'))
def need(ok,msg):
    if not ok:raise ValueError(msg)
def keys(d,fields,label):need(type(d) is dict and set(d)==set(fields.split()),label+' fields invalid')
def hx(v):return type(v) is str and bool(AD.HEX.fullmatch(v))
def check(x,*,expected_kind=None):
    fields='format version project issued_ns job_set jobs inputs closure_sha256 provider_request_sha256 scope_sha256 budget reservation owner_art_event source_event executable_sha256 command_sha256 adapter may_launch provider_invoked authorization_sha256'
    keys(x,fields+(' work_claims' if type(x) is dict and 'work_claims' in x else ''),'live authorization')
    need(x['format']==AUTH_FORMAT and x['version']==AUTH_FORMAT and x['may_launch'] is False and x['provider_invoked'] is False,'not an exact pre-execution authorization')
    need(x['authorization_sha256']==AD.digest({k:v for k,v in x.items() if k!='authorization_sha256'}),'authorization seal differs')
    need(isinstance(x['job_set'],dict) and set(x['job_set'])=={'id','kind','version','fp','sha256'} and x['job_set']['kind'] in JOB_KINDS and (expected_kind is None or x['job_set']['kind']==expected_kind) and AD.ident(x['job_set']['id']) and AD.whole(x['job_set']['version'],1) and hx(x['job_set']['fp']) and hx(x['job_set']['sha256']),'authorization is not for production job kind')
    need(isinstance(x['inputs'],list) and x['inputs'] and len({v['id'] for v in x['inputs']})==len(x['inputs']) and all(isinstance(v,dict) and set(v)=={'id','kind','version','fp','sha256'} and hx(v['fp']) and hx(v['sha256']) and AD.whole(v['version'],1) for v in x['inputs']),'invalid authorization input pins')
    need(all(isinstance(x[k],str) and x[k] for k in ('project','owner_art_event','source_event')),'missing exact authority event identity')
    for k in ('closure_sha256','provider_request_sha256','scope_sha256','executable_sha256','command_sha256'):need(hx(x[k]),'invalid authorization digest '+k)
    need(isinstance(x['jobs'],list) and x['jobs']==sorted(set(x['jobs'])) and x['jobs'] and all(hx(v) for v in x['jobs']),'invalid authorization job scope')
    if 'work_claims' in x:
        from world import environment_art_partition as EPART
        need(x['job_set']['kind']=='design-art-job-set','environment claims valid only for design work kind')
        EPART.shape(x['work_claims'],x['jobs'])
        need(x['work_claims']['work_order'] in x['inputs'],'environment claim work order must be exact selected authorization input')
    need(AD.ident(x['adapter']) and x['adapter'] not in ('dry_run','not_enrolled'),'diagnostic adapter authorization')
    keys(x['reservation'],'attempt_id ordinal reserved_micro quota_units credit_units deadline_ns','authorization reservation')
    r=x['reservation'];need(AD.ident(r['attempt_id']) and AD.whole(r['ordinal'],1) and AD.whole(r['reserved_micro']) and AD.whole(r['quota_units'],1) and AD.whole(r['credit_units']) and AD.whole(r['deadline_ns'],1),'authorization reservation invalid')
    need(AD.whole(x['issued_ns'],1) and x['issued_ns']<=r['deadline_ns'],'authorization issued after original deadline or invalid')
    keys(x['budget'],'id version sha256 preflight_sha256 readiness_sha256 signed_events trust_sha256','authorization budget')
    need(all(hx(x['budget'][k]) for k in ('sha256','preflight_sha256','readiness_sha256','trust_sha256')),'invalid budget proof hashes')
