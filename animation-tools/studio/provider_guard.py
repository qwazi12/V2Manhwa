"""Pure fail-closed provider scheduling policy (no provider process/credentials).

A signed owner scope establishes budget, provider/model/executable/config,
operation, project/worker role and exact input artifact versions. Separately
signed current readiness and provider preflight evidence establish actual
external assertions about authentication, billing, overage and quota. A trusted
caller supplies independent raw pins and CURRENT registered artifact refs,
clock, code-only policy, and complete scoped attempt ledger. A signature proves
the source of an assertion, not actual provider billing: the attestor must
verify the provider's account/ledger and quota from approved sources. CLI help,
login status, a plan label or estimated credits are NOT billing proof.

This module never reads secrets, signs production decisions, opens a provider,
or reserves money/resources. ELIGIBLE_TO_RESERVE means the trusted durable
manager may atomically reserve this exact claim after rechecking all pins;
the adapter still needs its own guarded launch boundary. Ledger CAS/locking,
source permissions and actual spend enforcement remain caller responsibilities.
A test registry is accepted ONLY by evaluate_fixture, which can never return a
real eligible decision. Code-only mode denies all covered external operations.
"""
import datetime
import hashlib
import json
import re
from pathlib import PurePosixPath
try:from . import signer as SG
except ImportError:import signer as SG

VERSION='provider-guard-1'
PROVIDERS={'claude-code':'claude.ai-subscription','codex':'chatgpt-subscription','gemini-api':'approved-gemini-broker'}
OPERATIONS={'read-story','review-story','semantic-qc','generate-image','render','synthesize-sound'}
ENV={'PATH':'/usr/bin:/bin','HOME':'PRIVATE_JOB_HOME','TMPDIR':'PRIVATE_JOB_TMP','LANG':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
HEX=re.compile('[0-9a-f]{64}\\Z');ID=re.compile('[A-Za-z0-9][A-Za-z0-9_.:/@-]{0,159}\\Z')
MAX_AGE_NS=5*60*10**9
MAX_TIMEOUT_MS=600_000

class Refused(ValueError):
    def __init__(self,code,detail):self.code=code;super().__init__(detail)
def need(ok,code,detail):
    if not ok:raise Refused(code,detail)
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(o):return sha(canon(o))
def integer(v,lo=0):return type(v) is int and v>=lo
def ident(v):return isinstance(v,str) and bool(ID.fullmatch(v))
def hash_ok(v):return isinstance(v,str) and bool(HEX.fullmatch(v))
def shape(o,fields,label):
    need(type(o) is dict and set(o)==set(fields.split()),'BAD_SCHEMA',label+' exact fields required')
def parse(raw,pin,label):
    need(type(raw) is bytes and hash_ok(pin) and sha(raw)==pin,'STALE_PIN',label+' exact independently pinned bytes differ')
    def pairs(items):
        o={}
        for k,v in items:
            need(k not in o,'BAD_SCHEMA',label+' duplicate JSON field');o[k]=v
        return o
    def bad(c):raise Refused('BAD_SCHEMA',label+' nonfinite number')
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad)
    except (UnicodeError,ValueError) as e:
        if isinstance(e,Refused):raise
        raise Refused('BAD_SCHEMA',label+' malformed JSON') from e

def refs(rows,label):
    need(type(rows) is list and rows,'BAD_REFERENCE',label+' nonempty registered refs required')
    result={}
    for r in rows:
        shape(r,'id version fingerprint sha256 kind draft',label)
        need(ident(r['id']) and r['id'] not in result and integer(r['version'],1) and hash_ok(r['fingerprint']) and hash_ok(r['sha256']) and ident(r['kind']) and type(r['draft']) is bool,'BAD_REFERENCE',label+' duplicate/invalid registered reference')
        result[r['id']]=r
    return result
def same_refs(rows,current,label):
    rr=refs(rows,label)
    need(all(current.get(i)==r for i,r in rr.items()),'STALE_SOURCE',label+' absent/changed relative to current artifact registry')
    return rr

def iso(ns):
    t=datetime.datetime.fromtimestamp(ns//10**9,datetime.timezone.utc)
    return t.strftime('%Y-%m-%dT%H:%M:%S')+f'.{ns%10**9:09d}Z'
def signing_facts(kind,body,principal,key_id,event):
    """Exact studio-decision facts for an externally authorized signer.
    No signing operation occurs here. The body digest commits every field."""
    need(kind in ('provider-budget','provider-preflight','provider-readiness'),'BAD_SIGNATURE','unsupported signed document kind')
    need(ident(principal) and isinstance(key_id,str) and key_id.startswith('SHA256:') and ident(event),'BAD_SIGNATURE','signature principal/key/event missing')
    h=digest(body)
    return SG.facts(kind,project=body['project'],artifact=body['id'],version=body['version'],fingerprint=h,sha256=h,gate='provider-guard',rule=kind,
                    rule_version=VERSION,checker_version=VERSION,entity=body['id'],unit='document',units=[body['id']],finding=h,
                    decision='approve' if kind=='provider-budget' else 'attest',evidence=h,signer=principal,key_id=key_id,event=event,time=iso(body['issued_ns']))
def verify_doc(envelope,kind,trust,need_role,ledger):
    shape(envelope,'body signer key_id event signature',kind+' envelope')
    body=envelope['body'];need(type(body) is dict,'BAD_SCHEMA',kind+' body missing')
    F=signing_facts(kind,body,envelope['signer'],envelope['key_id'],envelope['event'])
    why=SG.counts(F,envelope['signature'],trust,need_role,ledger)
    need(not why,'BAD_SIGNATURE',kind+' lacks eligible exact signature: '+str(why))
    return body
def document(body,fmt,project,now):
    need(body.get('format')==fmt and ident(body.get('id')) and integer(body.get('version'),1) and body.get('project')==project,'BAD_SCHEMA','signed document type/project/version mismatch')
    need(integer(body.get('issued_ns')) and integer(body.get('expires_ns')) and body['issued_ns']<=now<body['expires_ns'],'EXPIRED','signed document expired or not yet valid')
def bounded_window(body,now,timeout):
    need(now+timeout*10**6<=body['expires_ns'],'EXPIRED','attempt may outlive signed authorization')
def check_scope(s,current):
    shape(s,'project stage role provider operation model executable executable_sha256 executable_version config_sha256 command_sha256 auth_channel source_refs execution_refs environment','execution scope')
    need(all(ident(s[k]) for k in ('project','stage','role','model')) and s['provider'] in PROVIDERS and s['operation'] in OPERATIONS,'UNSUPPORTED_PROVIDER','unknown provider/model/role/operation')
    need(s['auth_channel']==PROVIDERS[s['provider']],'AUTH_UNVERIFIED','unsupported auth channel; no key fallback')
    p=s['executable'];need(isinstance(p,str) and p.startswith('/') and '\\' not in p and PurePosixPath(p).as_posix()==p and all(x not in ('..','.') for x in PurePosixPath(p).parts),'UNSUPPORTED_PROVIDER','noncanonical executable path')
    need(all(hash_ok(s[k]) for k in ('executable_sha256','config_sha256','command_sha256')) and isinstance(s['executable_version'],str) and s['executable_version'].strip() and len(s['executable_version'])<=160,'BAD_SCOPE','exact tool/config/model/command identity required')
    # Explicit provider family boundary. The signed owner scope pins exact
    # resolved path/hash/version; the executor independently rechecks disk.
    if s['provider']=='claude-code':need('/.local/share/claude/versions/' in p and not p.endswith('/'),'UNSUPPORTED_PROVIDER','Claude executable outside approved installation family')
    elif s['provider']=='codex':need(p=='/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex' or p.endswith('/.local/bin/codex'),'UNSUPPORTED_PROVIDER','Codex executable outside approved installation family')
    elif s['provider']=='gemini-api':need(p.endswith('/approved-gemini-broker'),'UNSUPPORTED_PROVIDER','Gemini only through explicitly approved broker, never API key environment')
    need(s['environment']==ENV,'SECRET_ENV','only isolated fixed environment recipe allowed; no API keys, custom auth/config env or user home')
    rr=same_refs(s['source_refs'],current,'scope source')
    need(any(r['kind'] in ('source','story','chapter','plan','plan-2','data') for r in rr.values()),'BAD_REFERENCE','actual source artifact required')
    need(all(not r['draft'] for r in rr.values()),'SOURCE_NOT_APPROVED','draft source provenance cannot authorize live provider disclosure')
    er=same_refs(s['execution_refs'],current,'scope execution')
    by={r['kind']:r for r in er.values()}
    need(len(by)==len(er) and set(by)=={'provider-executable','provider-config','provider-command','provider-model'} and all(not r['draft'] for r in er.values()),'BAD_REFERENCE','approved executable/config/command/model artifact inventory required')
    need(by['provider-executable']['sha256']==s['executable_sha256'] and by['provider-config']['sha256']==s['config_sha256'] and by['provider-command']['sha256']==s['command_sha256'],'STALE_SOURCE','tool/config/command hash differs from current registered execution refs')
    return digest(s)

def evaluate(request_bytes,budget_bytes,preflight_bytes,readiness_bytes,ledger_bytes,pins,current_refs,*,now_ns,code_only=True):
    """Real decision uses repository pinned trust only. No caller trust override."""
    return _evaluate(request_bytes,budget_bytes,preflight_bytes,readiness_bytes,ledger_bytes,pins,current_refs,now_ns,code_only,SG.PINNED,False)
def evaluate_fixture(request_bytes,budget_bytes,preflight_bytes,readiness_bytes,ledger_bytes,pins,current_refs,*,now_ns,test_trust,code_only=True):
    """External throwaway fixture keys; never a real scheduling eligibility."""
    return _evaluate(request_bytes,budget_bytes,preflight_bytes,readiness_bytes,ledger_bytes,pins,current_refs,now_ns,code_only,test_trust,True)

def _evaluate(request_bytes,budget_bytes,preflight_bytes,readiness_bytes,ledger_bytes,pins,current_refs,now,code_only,trust,fixture):
    result=dict(format='provider-decision-1',version=1,guard=VERSION,status='BLOCKED',production_blocking=True,may_launch=False,
                may_reserve=False,fixture=fixture,provider_invoked=False,actual_charge='NOT_INVOKED')
    try:
        need(type(code_only) is bool and integer(now),'BAD_CLOCK','trusted code-only flag and integer wall clock required')
        need(type(pins) is dict and set(pins)=={'request','budget','preflight','readiness','ledger'},'STALE_PIN','exact independent document pin universe required')
        q,b0,p0,r0,l=[parse(raw,pins[k],k) for k,raw in zip(('request','budget','preflight','readiness','ledger'),(request_bytes,budget_bytes,preflight_bytes,readiness_bytes,ledger_bytes))]
        result['inputs']=dict(pins)
        shape(q,'format scope attempt_id ordinal timeout_ms quote_micro quota_units credit_units','request')
        need(q['format']=='provider-request-1' and ident(q['attempt_id']) and integer(q['ordinal'],1) and integer(q['timeout_ms'],1) and q['timeout_ms']<=MAX_TIMEOUT_MS and integer(q['quote_micro']) and integer(q['quota_units'],1) and integer(q['credit_units']),'BAD_SCHEMA','malformed attempt/quote/timeout; unknown is not zero')
        s=q['scope'];current=refs(current_refs,'registered current snapshot');scope_hash=check_scope(s,current);project=s['project']
        result.update(provider=s['provider'],project=project,attempt_id=q['attempt_id'],scope_sha256=scope_hash,request_sha256=pins['request'])
        need(not code_only,'CODE_ONLY','code-only policy disallows provider, image, sound and render invocation')
        trust_stamp=SG.stamp(trust);sig_ledger={}
        b=verify_doc(b0,'provider-budget',trust,'owner',sig_ledger)
        p=verify_doc(p0,'provider-preflight',trust,'reviewer',sig_ledger)
        r=verify_doc(r0,'provider-readiness',trust,'reviewer',sig_ledger)
        shape(b,'format id version project issued_ns expires_ns scope currency max_total_micro max_attempt_micro max_attempts max_parallel max_timeout_ms quota_unit max_quota_units allow_credits max_credit_units','budget')
        shape(p,'format id version project issued_ns expires_ns scope_sha256 provider auth billing overage_disabled credits_disabled quota_unit remaining_units remaining_credits max_charge_micro availability evidence_refs','preflight')
        shape(r,'format id version project issued_ns expires_ns scope_sha256 status evidence_refs','readiness')
        for body,fmt in [(b,'provider-budget-1'),(p,'provider-preflight-1'),(r,'provider-readiness-1')]:
            document(body,fmt,project,now);bounded_window(body,now,q['timeout_ms'])
        need(b['scope']==s and p['scope_sha256']==r['scope_sha256']==scope_hash and p['provider']==s['provider'],'SCOPE_CHANGED','exact signed tool/model/config/role/source scope differs')
        need(b['currency']=='USD' and all(integer(b[k]) for k in ('max_total_micro','max_attempt_micro','max_credit_units')) and all(integer(b[k],1) for k in ('max_attempts','max_parallel','max_timeout_ms','max_quota_units')) and b['max_attempt_micro']<=b['max_total_micro'] and b['max_parallel']<=b['max_attempts'] and b['max_timeout_ms']<=MAX_TIMEOUT_MS and type(b['allow_credits']) is bool and (b['allow_credits'] or b['max_credit_units']==0),'BAD_BUDGET','invalid owner exact integer monetary/quota/credit caps')
        need(b['quota_unit'] in ('requests','tokens','seconds','images') and p['quota_unit']==b['quota_unit'],'QUOTA_UNKNOWN','missing or mismatched quota unit')
        need(r['status']=='ready','STUDIO_NOT_READY','independent studio readiness not confirmed')
        rr=same_refs(r['evidence_refs'],current,'studio readiness evidence')
        need(any(x['kind']=='studio-readiness' and not x['draft'] for x in rr.values()),'STUDIO_NOT_READY','current approved readiness artifact required')
        pr=same_refs(p['evidence_refs'],current,'provider preflight evidence')
        need({x['kind'] for x in pr.values() if not x['draft']}>={'provider-auth-attestation','provider-billing-attestation','provider-quota-attestation'},'BILLING_UNKNOWN','independently verified current auth/billing/quota evidence missing')
        need(now-p['issued_ns']<=MAX_AGE_NS,'STALE_PREFLIGHT','provider availability/billing attestation needs a fresh check')
        if p['availability'] in ('cap','rate_limit','unavailable'):
            raise Refused('CAP_HANDOFF' if p['availability']!='unavailable' else 'PROVIDER_UNAVAILABLE','provider unavailable/capped; no retry/fallback without fresh scoped decision')
        need(p['availability']=='available','QUOTA_UNKNOWN','provider availability unknown')
        need(p['auth']=='verified-subscription' if s['provider']!='gemini-api' else p['auth']=='verified-approved-broker','AUTH_UNVERIFIED','provider authentication mode unknown/not approved')
        need(p['overage_disabled'] is True,'BILLING_UNKNOWN','paid overage or fallback cannot be excluded')
        need(integer(p['remaining_units']) and integer(p['remaining_credits']) and integer(p['max_charge_micro']),'BILLING_UNKNOWN','unknown quota, credits or charge is not zero')
        if s['provider'] in ('claude-code','codex'):
            need(p['billing']=='subscription-no-additional-charge' and p['credits_disabled'] is True and p['remaining_credits']==0 and not b['allow_credits'] and b['max_credit_units']==0 and p['max_charge_micro']==q['quote_micro']==q['credit_units']==0,'PAID_OR_CREDIT_RISK','subscription only: no usage-credit or API/overage charge')
        else:
            need(p['billing']=='broker-exact-charge-cap','BILLING_UNKNOWN','Gemini requires an approved broker with known enforced maximum charge')
            need(p['credits_disabled'] is True or (p['credits_disabled'] is False and b['allow_credits']),'PAID_OR_CREDIT_RISK','credit use not explicitly permitted')
            need(p['max_charge_micro']<=q['quote_micro'],'BUDGET_CAP','provider maximum exceeds reserved quote')
        need(p['credits_disabled'] is False or p['remaining_credits']==q['credit_units']==0,'CREDIT_CAP','disabled credits cannot be reserved')
        need(q['credit_units']==0 or b['allow_credits'] and q['credit_units']<=p['remaining_credits'],'CREDIT_CAP','no authorized credits available')
        need(q['timeout_ms']<=b['max_timeout_ms'] and q['quote_micro']<=b['max_attempt_micro'],'BUDGET_CAP','attempt exceeds signed timeout or charge cap')
        need(q['quota_units']<=p['remaining_units'],'QUOTA_CAP','provider quota insufficient')
        # The durable manager supplies its independently pinned complete ledger
        # for THIS budget version. No duplicate reservation, unknown charge or
        # automatic retry after a cap/timeout. Full ledger pins are caller CAS.
        shape(l,'format project budget_id budget_version budget_sha256 scope_sha256 rows','ledger')
        need(l['format']=='provider-ledger-1' and l['project']==project and l['budget_id']==b['id'] and l['budget_version']==b['version'] and l['budget_sha256']==digest(b) and l['scope_sha256']==scope_hash,'STALE_LEDGER','ledger belongs to different signed budget/scope')
        rows=l['rows'];need(type(rows) is list,'BAD_LEDGER','attempt list missing')
        seen=set();active=0;reserved=spent=quota=credits=active_quota=active_credits=0;previous=-1
        for n,x in enumerate(rows,1):
            shape(x,'attempt_id ordinal status started_ns deadline_ns reserved_micro charged_micro charge_basis charge_evidence quota_units credit_units','ledger attempt')
            need(ident(x['attempt_id']) and x['attempt_id'] not in seen and x['ordinal']==n and type(x['ordinal']) is int,'REPLAY','duplicate attempt or invalid ordinal')
            seen.add(x['attempt_id']);need(integer(x['started_ns']) and integer(x['deadline_ns']) and previous<=x['started_ns']<=now and x['started_ns']<x['deadline_ns']<=b['expires_ns'],'BAD_LEDGER','attempt time rollback/invalid deadline')
            previous=x['started_ns'];need(integer(x['reserved_micro']) and x['reserved_micro']<=b['max_attempt_micro'] and integer(x['quota_units'],1) and integer(x['credit_units']),'BAD_LEDGER','invalid reservation values')
            quota+=x['quota_units'];credits+=x['credit_units']
            if x['status'] in ('reserved','running'):
                need(x['charged_micro'] is None and x['charge_basis']=='pending' and x['charge_evidence'] is None,'BAD_LEDGER','active attempt charge not yet measured')
                need(now<x['deadline_ns'],'LEASE_EXPIRED','expired attempt needs recovery; no new reservation')
                active+=1;reserved+=x['reserved_micro'];active_quota+=x['quota_units'];active_credits+=x['credit_units']
            elif x['status'] in ('completed','failed','refused','cap','timeout'):
                if x['status'] in ('cap','timeout'):raise Refused('CAP_HANDOFF' if x['status']=='cap' else 'TIMEOUT_HANDOFF','previous cap/timeout requires explicit recovery/new scoped approval, no retry; charge must be settled independently')
                need(integer(x['charged_micro']) and x['charge_basis'] in ('provider-ledger','observed-subscription-no-paid') and x['charged_micro']<=x['reserved_micro'],'BILLING_UNKNOWN','unknown/unverified actual charge or over-reservation')
                if x['charge_basis']=='observed-subscription-no-paid':
                    need(s['provider']!='gemini-api' and x['charged_micro']==0,'BAD_LEDGER','no-paid evidence inconsistent with provider')
                ev=same_refs([x['charge_evidence']],current,'actual charge evidence')
                need(all(z['kind']=='provider-charge-attestation' and not z['draft'] for z in ev.values()),'BILLING_UNKNOWN','actual measured charge lacks current approved evidence')
                spent+=x['charged_micro']
            else:raise Refused('BILLING_UNKNOWN','unknown attempt state or charge')
        need(q['attempt_id'] not in seen and q['ordinal']==len(rows)+1<=b['max_attempts'],'REPLAY','attempt reused or attempt budget exhausted')
        need(active<b['max_parallel'],'QUOTA_CAP','concurrent provider lease cap reached')
        need(active_quota+q['quota_units']<=p['remaining_units'],'QUOTA_CAP','active reservations exceed provider remaining quota')
        need(active_credits+q['credit_units']<=p['remaining_credits'],'CREDIT_CAP','active reservations exceed remaining credits')
        need(spent+reserved+q['quote_micro']<=b['max_total_micro'],'BUDGET_CAP','total charge/reservation cap exceeded')
        need(quota+q['quota_units']<=b['max_quota_units'],'QUOTA_CAP','signed usage cap exceeded')
        need(credits+q['credit_units']<=b['max_credit_units'],'CREDIT_CAP','signed credit cap exceeded')
        need(SG.stamp(trust)==trust_stamp,'BAD_SIGNATURE','trust enrollment/revocation changed during decision')
        result.update(status='FIXTURE_ELIGIBLE' if fixture else 'ELIGIBLE_TO_RESERVE',may_reserve=not fixture,
                      budget_id=b['id'],budget_version=b['version'],budget_sha256=digest(b),preflight_sha256=digest(p),readiness_sha256=digest(r),
                      signed_events=[b0['event'],p0['event'],r0['event']],trust_sha256=trust_stamp,reservation=dict(attempt_id=q['attempt_id'],ordinal=q['ordinal'],reserved_micro=q['quote_micro'],
                      quota_units=q['quota_units'],credit_units=q['credit_units'],deadline_ns=now+q['timeout_ms']*10**6),
                      counters=dict(prior_spent_micro=spent,active_reserved_micro=reserved,active_attempts=active,prior_quota_units=quota,prior_credit_units=credits))
    except Refused as e:result.update(code=e.code,detail=str(e),handoff=e.code in ('CAP_HANDOFF','TIMEOUT_HANDOFF','LEASE_EXPIRED','PROVIDER_UNAVAILABLE','QUOTA_CAP','CREDIT_CAP'))
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,OSError) as e:result.update(code='INVALID_EVIDENCE',detail=type(e).__name__,handoff=False)
    return result
