"""Current production art authorization guard. Does not invoke a provider.

The dry-run request is never a live authorization. This boundary rederives
current work orders, all selected/guarded ancestry, owner and source scope,
and independently pinned provider budget, availability and billing before a
durable live reservation may even be considered. It cannot create art.
"""
import json,sys
from types import MappingProxyType
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
from finish import art_dispatch as AD,production_cels as PC,art_authority_shape as AS
from studio import provider_guard as GUARD
from manifest import Manifest,dependency_refs
RULES='art-execution-authorization-1'
OPERATION='generate-image'
# An eligible budget is not a live provider or a transport. No enrolled
# executor is asserted until a separate approved and isolated adapter exists.
EXECUTOR_ENROLLED=MappingProxyType({})

def blocked(code,detail):
    return dict(format='art-execution-result-1',status='BLOCKED',code=code,detail=str(detail)[:300],authorization=None,
                may_launch=False,provider_invoked=False)
def check(ok,code,detail):
    if not ok:raise AD.Refused(code,detail)
def prepare_live(m,job_set_id,job_ids,*,root,project,adapter,attempt,guard,now_ns,code_only=True):
    """A future approved reservation can consume this exact authorization.
    There is no caller-supplied production witness or eligibility flag.
    """
    if code_only is not False:return blocked('CODE_ONLY','owner has not authorized live drawing or a provider call')
    try:
        from gateset import witness
        from assets import design_dispatch as DD
        from policy import POLICY
        m=Manifest(m.path,project=m.project,trust=m.trust);A=m.d['artifacts'];q=AD._loose(guard.get('request'))
        check(isinstance(q,dict) and isinstance(q.get('scope'),dict),'BAD_PROVIDER','exact signed provider request missing')
        a=A.get(job_set_id);check(a and a['kind'] in AS.JOB_KINDS and a.get('draft') is False,'DRAFT','live authorization requires a typed nondiagnostic art work order')
        is_design=a['kind']==DD.JOB_KIND;WOR=DD if is_design else PC
        s=q['scope'];check(s.get('operation')==OPERATION and s.get('project')==m.project and
            s.get('role')==(DD.ROLE if is_design else AD.ROLE) and s.get('stage')==(DD.STAGE if is_design else AD.STAGE),'BAD_SCOPE','provider scope is not the exact current work-order drawing role')
        check(adapter not in ('dry_run','not_enrolled') and AD.ident(adapter),'BAD_ADAPTER','dry-run or unenrolled plan cannot authorize a live reservation')
        want=dict(provider=s['provider'],model=s['model'],version=s['executable_version'],adapter=adapter,
            scope_sha256=GUARD.digest(s),ceiling_micro=q['quote_micro'],attempt=attempt,executable_sha256=s['executable_sha256'])
        reasons,F=WOR.standing(m,job_set_id,root,project,job_ids,want)
        check(not reasons,'ART_SCOPE','; '.join(x['code']+': '+x['detail'] for x in reasons))
        claim=None
        if is_design:
            from world import environment_art_partition as EPART
            claim=EPART.claim_current(m,job_set_id,job_ids,F['jobs'])
        check(not a.get('draft'),'DRAFT','diagnostic work order cannot become production authorization')
        check(m.source_ok(),'SOURCE_NOT_PERMITTED','current exact source permission required')
        # All independent ancestors, including guard-only dependencies, must
        # have their full applicable current verdicts, not just be intact.
        deps=[p['id'] for p in dependency_refs(a)]
        problems=m.problems(deps,POLICY)+m.unwitnessed(deps,POLICY,witness(m))
        check(not problems,'UPSTREAM_BLOCKED','; '.join(p['code']+': '+p['detail'] for p in problems))
        # The work-order technical approval itself must run in this process.
        # Owner art-dispatch approval is a separate exact scope checked by AD.
        job_gate=DD.GATE if is_design else 'cel-jobs';job_rule='DAJ-01' if is_design else 'CELR-01'
        rv=POLICY['gates'].get(a['kind'],{}).get(job_gate)
        from gateset import witness_rows
        live=witness_rows(m,job_set_id,a['version'],a['fp'],job_gate,rv) if rv else None
        check(bool(live) and not any(f['verdict']=='FAIL' for f in live) and
              any(f['rule']==job_rule and f['verdict']=='PASS' and f.get('evidence',{}).get('kind')=='measured' for f in live),
              'WORK_ORDER_UNCHECKED','exact current independently derived technical job-set witness required')
        # No silent bypass of future/unknown job-set gates. Only the explicit
        # owner authorization and technical work-order checks may govern this
        # pre-art stage; artistic return checks belong to downstream artifacts.
        if is_design:
            check(POLICY['gates'][a['kind']].get(AD.AUTH_GATE)==AD.AUTH_RULES and POLICY['human'].get(AD.AUTH_GATE)=='owner','ART_GATE_MISSING','exact design owner authorization policy is not connected')
        else:
            check(PC.dispatch_policy(POLICY) and F['jobs'] and all(j['disposition']=='PAINT_CANDIDATE' for j in F['jobs']) and any(f['rule']=='PCR-06' and f['verdict']=='PASS' and f.get('evidence',{}).get('kind')=='measured' for f in live),'ART_GATE_MISSING','exact current conditional paint-owner dispatch proof required; no transparent-only provider action')
            owner=PC.dispatch_scope(m,a,PC.CEL.read(m.file(job_set_id)))
            check(owner is not None and owner['event']==F['auth']['event'],'ART_SCOPE','current signed paint owner dispatch decision changed')
        check(not m.problems([job_set_id],POLICY),'WORK_ORDER_BLOCKED','job set still has unresolved or diagnostic-only gates')
        direct=sorted([F['job_set']['id']]+[p['id'] for p in F['inputs']])
        check(sorted(r['id'] for r in s['source_refs'])==direct,'PROVIDER_SCOPE','provider may see only exact approved selected job/source scope')
        key=AD.work_key(m.project,F['job_set'],job_ids,F['closure_sha256'],want['scope_sha256'],adapter)
        check(q['attempt_id']==AD.attempt_id(key,attempt),'REPLAY','provider request belongs to another work or attempt')
        docs=[AD._loose(guard.get(k)) for k in ('budget','preflight','readiness','ledger')]
        ids=AD._refs_named(q,*docs)|set(F['records'])
        current=[AD.ref(A[i]) for i in sorted(ids) if i in A and not AD.identity(m,i)]
        dec=GUARD.evaluate(*[guard[k] for k in ('request','budget','preflight','readiness','ledger')],guard['pins'],current,
                           now_ns=now_ns,code_only=False)
        check(dec.get('status')=='ELIGIBLE_TO_RESERVE' and dec.get('may_reserve') is True and dec.get('fixture') is False and
              dec.get('provider_invoked') is False,'PROVIDER_GUARD',str(dec.get('detail',dec.get('status'))))
        check(dec['request_sha256']==guard['pins']['request'] and dec['scope_sha256']==GUARD.digest(s) and
              dec['reservation']['reserved_micro']==q['quote_micro'],'BUDGET','provider decision was for another exact attempt')
        # Independent byte readback of the exact signed executable and fixed
        # declarative command, not a CLI-help/login assertion. This is also
        # rerun by the durable store before reservation and BEGIN.
        from studio.provider_executor_preflight import verify as executor_preflight
        EP=executor_preflight(m,s,adapter=adapter)
        check(EP['verified'] is True and EP['scope_sha256']==dec['scope_sha256'] and EP['may_launch'] is False,
              'EXECUTOR_PREFLIGHT','actual executable/command readback did not match the signed scope')
        auth=dict(format=RULES,version=RULES,project=m.project,issued_ns=now_ns,job_set=F['job_set'],jobs=sorted(job_ids),inputs=F['inputs'],
              closure_sha256=F['closure_sha256'],provider_request_sha256=guard['pins']['request'],scope_sha256=dec['scope_sha256'],
              budget={'id':dec['budget_id'],'version':dec['budget_version'],'sha256':dec['budget_sha256'],
                      'preflight_sha256':dec['preflight_sha256'],'readiness_sha256':dec['readiness_sha256'],
                      'signed_events':dec['signed_events'],'trust_sha256':dec['trust_sha256']},
              reservation=dec['reservation'],owner_art_event=F['auth']['event'],source_event=F['source']['event'],
              executable_sha256=s['executable_sha256'],command_sha256=s['command_sha256'],adapter=adapter,
              may_launch=False,provider_invoked=False)
        if claim is not None:auth['work_claims']=claim
        auth['authorization_sha256']=AD.digest(auth)
        # Re-read at the boundary. Actual store performs CAS and repeats the
        # exact guard under lock; an authorization alone never starts work.
        current_manifest=Manifest(m.path,project=m.project,trust=m.trust)
        check(current_manifest.source_ok() and PC.closure_digest(current_manifest,job_set_id)==F['closure_sha256'],
              'STALE_INPUT','source or work order changed during preparation')
        return dict(format='art-execution-result-1',status='ELIGIBLE_TO_RESERVE',code=None,detail='exact current authority; durable reservation still required',
                    authorization=auth,may_launch=False,provider_invoked=False)
    except AD.Refused as e:return blocked(e.code,e)
    except (ValueError,KeyError,TypeError,AttributeError,OSError,SystemExit) as e:return blocked('INVALID',e)

def launch(authorization,*,m=None,head=None,attempt_id=None,guard=None,root=None,project=None,code_only=True):
    """Invoke only the shipped enrolled fixed supervisor on an already durable
    exact reservation; default code-only never calls any provider. The registry
    is intentionally empty until the owner approves a real isolated executor.
    """
    adapter=authorization.get('adapter') if isinstance(authorization,dict) else None
    if adapter not in EXECUTOR_ENROLLED:return blocked('EXECUTOR_NOT_ENROLLED','no approved isolated live art executor is enrolled; no provider call occurred')
    if code_only is not False:return blocked('CODE_ONLY','owner has not authorized live drawing or a provider call')
    if m is None or not GUARD.hash_ok(head) or not AD.ident(attempt_id) or type(guard) is not dict or root is None or type(project) is not dict:
        return blocked('RESERVATION_REQUIRED','exact persisted manifest, head, attempt, guard and project required')
    from studio.art_transport import dispatch
    return dispatch(m,head,attempt_id,authorization,guard,root=root,project=project,code_only=False)

# Independent actual signed/durable runtime evidence, not an executor. Calls
# remain fail-closed until a real isolated backend is explicitly enrolled.
def verify_terminal_charge(m,authorization,proof,*,runtime=None):
    from studio.art_terminal_verifier import verify_terminal_charge as verify
    return verify(m,authorization,proof,runtime=runtime)

def verify_terminal_delivery(m,authorization,delivery,settled):
    from studio.art_terminal_verifier import verify_terminal_delivery as verify
    return verify(m,authorization,delivery,settled)

def verify_raw_delivery(c,job,authorization,terminal,charge,measurement):
    from studio.art_terminal_verifier import verify_raw_delivery as verify
    return verify(c,job,authorization,terminal,charge,measurement)

LIVE_RULE='art-live-authority-1'
GUARD_KINDS={'request':'provider-request','budget':'provider-budget','preflight':'provider-preflight','readiness':'provider-readiness','ledger':'provider-ledger'}

def authorization_gate(c):
    """Independent on-record work-order authorization, not provider activity.
    A valid signed budget alone cannot accept a live auth: exact guard docs,
    actual immutable executable/command and enrolled isolation must all stand.
    Unenrolled/unknown execution is a hard FAIL, not a waivable review.
    """
    a=c.m.d['artifacts'].get(c.id,{})
    def result(v,why):
        return [dict(rule='AEA-01',verdict=v,entity=c.id,unit='authorization',shot='all',frames=None,
            units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:350],
            expected='exact rederived current signed work and isolated enrolled provider authority; no dispatch',
            evidence=dict(kind='measured',source='current selected authorization and independent signed source, guard, executable and isolation',checker='finish/art_execution.py',checker_version=LIVE_RULE,artifact=c.id,sha256=a.get('sha256'),version=a.get('version'),fingerprint=a.get('fp')))]
    try:
        from assets import pack_gate as PG
        from studio import art_executor_runtime as RT
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PG._closure(m,c.id,PG._declared(c));p,a=rec[c.id]
        check(a['kind']=='art-execution-authorization' and a.get('draft') is False and p==Path(c.file).resolve(),'AUTH_SCOPE','not an exact production authorization')
        x=GUARD.parse(p.read_bytes(),a['sha256'],'authorization');AS.check(x)
        check(x['project']==m.project,'AUTH_SCOPE','foreign project')
        parents=[rec[r['id']][1] for r in a['parents'] if rec[r['id']][1]['kind']!='code'];by={z['kind']:z for z in parents}
        check(len(parents)==len(by) and set(by)==set(GUARD_KINDS.values())|{x['job_set']['kind']},'GUARD_SCOPE','exact selected job and five provider guard document roles required')
        check(PC.pin(by[x['job_set']['kind']])==x['job_set'],'AUTH_SCOPE','wrong selected production work order')
        raw={k:rec[by[v]['id']][0].read_bytes() for k,v in GUARD_KINDS.items()};pins={k:by[v]['sha256'] for k,v in GUARD_KINDS.items()}
        check(all(AD.digest(GUARD.parse(raw[k],pins[k],k)) for k in raw),'GUARD_SCOPE','guard document not exact')
        check(pins['request']==x['provider_request_sha256'],'GUARD_SCOPE','original request differs')
        # The shipped boundary rechecks current source, owner, technical
        # work-order and guard docs at their original reserved decision time.
        n=int(x['reservation']['attempt_id'].rsplit('-',1)[-1]);guard=dict(raw,pins=pins)
        prepared=prepare_live(m,x['job_set']['id'],x['jobs'],root=c.root,project=c.project,adapter=x['adapter'],attempt=n,guard=guard,now_ns=x['issued_ns'],code_only=False)
        check(prepared.get('status')=='ELIGIBLE_TO_RESERVE' and prepared.get('authorization')==x,'AUTH_REDERIVE','current exact live work order did not rederive: '+str(prepared.get('code')))
        entry=EXECUTOR_ENROLLED.get(x['adapter']);check(type(entry) is dict and set(entry)=={'identity','backend'},'EXECUTOR_NOT_ENROLLED','no actual independently enrolled isolated live executor')
        RT.backend_scope(m,x,entry['identity'],'live')
        check(PG._closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,PG._declared(c))==rec,'STALE_INPUT','authority dependency changed during check')
        return result('PASS','current exact authorized job and independently enrolled isolated executor; still requires durable reservation/BEGIN')
    except (Exception,SystemExit) as e:return result('FAIL',e)
