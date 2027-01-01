"""Independent read-only verifier of actual art terminal, billing and return evidence.
No executor, credentials, charge, provider call, media creation or signature is
performed here. A current reviewer signature attests a reviewed record, not a
provider delivery by itself: exact scoped provider billing/terminal source
records, immutable store event witness, live backend enrollment and current
registered byte lineage are all required. Fixture validation is deliberately
separate and can never return production authority.
"""
import hashlib,json
from pathlib import Path
from finish import art_dispatch as AD,production_cels as PC
from studio import art_executor_runtime as RT,manager as M,provider_guard as G,signer as SG
from studio.manifest import Manifest
RULES='art-terminal-verifier-1'
SETTLEMENT='provider-art-settlement-witness-1';TERMINAL='provider-art-terminal-observation-1';BILL='provider-art-charge-source-1'
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def exact(o,f):need(type(o) is dict and set(o)==set(f.split()),'unexpected/missing independent evidence fields')
def same(a,b):return AD.canon(a)==AD.canon(b)
def pin(a):return AD.pin(a)
def full(a):return AD.ref(a)
def sha(x):return hashlib.sha256(x).hexdigest()
def _pairs(x):
    o={}
    for k,v in x:
        need(k not in o,'duplicate evidence key');o[k]=v
    return o
def read(p):
    need(p.stat().st_size<=8*1024*1024,'typed evidence too large');return json.loads(p.read_bytes(),object_pairs_hook=_pairs,parse_constant=lambda x:(_ for _ in ()).throw(Refused('nonfinite evidence')))
def live_m(m):
    q=Manifest(m.path,project=m.project,trust=m.trust);need(q.d['scope_id']==m.d['scope_id'] and q.project==m.project,'foreign physical project');return q
def refs(m,ids):return M.read_tree(m,ids)
def current(m,i,kind):
    r=refs(m,[i]);a=m.d['artifacts'][i];need(a['kind']==kind and not a.get('draft'),'wrong/draft evidence kind');return a,m.file(i),r
def resolve(m,p,kind):
    need(type(p) is dict and isinstance(p.get('id'),str),'missing exact pin');a,f,_=current(m,p['id'],kind);need(p==pin(a) or p==full(a),'stale/foreign evidence pin');return a,f
def selected(a,m):return {x['id'] for x in a['parents'] if m.d['artifacts'][x['id']]['kind']!='code'}
def role(m,a,kind):
    found=[i for i in selected(a,m) if m.d['artifacts'][i]['kind']==kind];need(len(found)==1,'one exact selected '+kind+' parent required');return found[0]
def signed(m,a,gate,rule,role='reviewer'):
    v=m.verdict(a['id'],gate,rule);need(v and v['verdict']=='PASS' and v['sha256']==a['sha256'] and v['version']==a['version'] and v['fp']==a['fp'] and not m._signed(v,role,action='verdict',i=a['id'],gate=gate,rule_version=rule,finding='',decision='PASS',evidence=v['evidence']),'missing current independent '+role+' signature for '+gate)
    # Independent runtime review means a distinct enrolled reviewer role,
    # not the owner granting their own permission and declaring execution.
    if role=='reviewer':need(read(m.trust/'roles.json').get(v['by'])=='reviewer','missing independent reviewer (owner is not independent runtime reviewer)')
    return v
def budget_key(a):
    b=a['budget'];return AD.digest(dict(project=a['project'],budget_id=b['id'],budget_version=b['version'],budget_sha256=b['sha256'],scope_sha256=a['scope_sha256']))
def common(a):return {k:a[k] for k in ('project','authorization_sha256','provider_request_sha256','adapter','executable_sha256','command_sha256','scope_sha256')}|{'attempt_id':a['reservation']['attempt_id']}
def auth_current(m,a,aid):
    from finish.art_authority_shape import check
    check(a);aa,p,_=current(m,aid,'art-execution-authorization');need(same(read(p),a) and a['project']==m.project,'wrong registered authorization');jid=a['job_set']['id'];job,_=resolve(m,a['job_set'],a['job_set']['kind']);need(jid in selected(aa,m),'authorization lacks selected production job set');need(PC.closure_digest(m,jid)==a['closure_sha256'] and a['inputs']==sorted((pin(m.d['artifacts'][r['id']]) for r in job['parents']),key=lambda p:p['id']),'job set guard/data lineage or selected input roster changed');need(m.source_ok() and m.d['source']['event']==a['source_event'],'stale/revoked owner source scope');v=signed(m,job,AD.AUTH_GATE,AD.AUTH_RULES,'owner');need(v['event']==a['owner_art_event'],'owner dispatch scope changed');return aa,job

def _enrolled(m,a,backend=None):
    """Actual code uses pinned trust + shipped immutable capability only."""
    need(m.trust.resolve()==SG.PINNED.resolve(),'fixture trust cannot verify live return')
    from finish import art_execution as AE
    entry=AE.EXECUTOR_ENROLLED.get(a['adapter']);need(type(entry) is dict and set(entry)=={'identity','backend'},'no enrolled isolated live verifier')
    b=entry['identity'];v=RT.backend_scope(m,a,b,'live');need(backend is None or backend==b,'foreign terminal executor identity');return v,b

def runtime_binding(m,a,ta,terminal,runtime,*,fixture=False):
    """Compare actual durable normalized BEGIN/STARTED/TERMINAL to the
    independently signed terminal observation. No fabricated process receipt.
    """
    exact(runtime,'begin started terminal');b,x,t=(runtime[k] for k in ('begin','started','terminal'));need(type(b) is dict and type(t) is dict and b['format']==RT.BEGIN and b['authorization_sha256']==a['authorization_sha256'] and b['attempt_id']==a['reservation']['attempt_id'] and b['deadline_ns']==a['reservation']['deadline_ns'] and b['backend']==terminal['backend'] and b['lease_sha256']==terminal['lease_sha256'],'durable BEGIN scope differs from signed terminal observation')
    need(G.hash_ok(b['reservation_event_sha256']) and b['may_launch'] is False and b['provider_invoked'] is False,'invalid durable begin record')
    if x is not None:
        RT.process_scope(a,b,x,t['observed_ns']);need(AD.digest(x)==terminal['process_sha256'],'signed terminal process identity differs from actual STARTED record')
        if not fixture:RT.receipt_scope(m,x,'live','provider-process-start-attestation','executor-started','executor-started-1')
    else:need(terminal['process_sha256'] is None,'terminal claims an unrecorded process')
    need(RT.terminal_scope(a,b,x,t,t['observed_ns']),'actual process not independently reaped terminal')
    need(t['receipt_sha256']==ta['sha256'] and t['receipt']==full(ta) and all(t[k]==terminal[k] for k in ('authorization_sha256','attempt_id','lease_sha256','process_sha256','outcome','observed_ns','group_reaped','independent_reconciliation')),'signed terminal differs from actual persisted terminal witness')
    if not fixture:RT.receipt_scope(m,t,'live','provider-terminal-attestation','executor-terminal','executor-terminal-1')
    return True

def _charge_bundle(m,a,proof,*,fixture=False,runtime=None):
    """Pure exact signed evidence validation (not production authority)."""
    ca,cp=resolve(m,proof['charge_evidence'],'provider-charge-attestation');charge=read(cp);aid=role(m,ca,'art-execution-authorization');aa,job=auth_current(m,a,aid);tid=role(m,ca,'provider-terminal-attestation');bid=role(m,ca,'provider-charge-source');need(selected(ca,m)=={aid,tid,bid},'charge must directly bind authorization, terminal and independent billing source');signed(m,ca,'provider-art-charge','provider-art-charge-1')
    ta,tp,_=current(m,tid,'provider-terminal-attestation');terminal=read(tp);signed(m,ta,'executor-terminal','executor-terminal-1');need(ta['sha256']==proof['terminal_evidence_sha256'],'terminal observation bytes differ from charge/settlement')
    exact(charge,'format project budget_key authorization_sha256 provider_request_sha256 attempt_id status charged_micro charge_basis terminal_evidence_sha256')
    need(charge==dict(format='provider-art-charge-1',project=a['project'],budget_key=budget_key(a),authorization_sha256=a['authorization_sha256'],provider_request_sha256=a['provider_request_sha256'],attempt_id=a['reservation']['attempt_id'],status=proof['status'],charged_micro=proof['charged_micro'],charge_basis=proof['charge_basis'],terminal_evidence_sha256=ta['sha256']),'charge content does not match exact authorized attempt')
    need(proof['attempt_id']==charge['attempt_id'] and AD.whole(charge['charged_micro']) and charge['charged_micro']<=a['reservation']['reserved_micro'] and charge['charge_basis'] in ('provider-ledger','observed-subscription-no-paid'),'wrong/unknown/over-cap actual charge')
    exact(terminal,'format project authorization_sha256 provider_request_sha256 attempt_id adapter executable_sha256 command_sha256 scope_sha256 backend lease_sha256 process_sha256 outcome observed_ns group_reaped independent_reconciliation delivery_evidence')
    need(terminal['format']==TERMINAL and all(terminal[k]==v for k,v in common(a).items()) and terminal['group_reaped'] is True and type(terminal['independent_reconciliation']) is bool and AD.whole(terminal['observed_ns']) and terminal['observed_ns']>=a['issued_ns'] and G.hash_ok(terminal['lease_sha256']) and (terminal['process_sha256'] is None or G.hash_ok(terminal['process_sha256'])),'terminal independent observation does not belong to attempted execution')
    need(terminal['outcome'] in ('completed','failed','refused','cap','timeout') and (terminal['outcome'] if terminal['outcome'] in ('completed','failed','refused') else 'failed')==charge['status'] and (terminal['outcome'] not in ('cap','timeout') or terminal['independent_reconciliation'] is True),'unknown/uncertain terminal or status mismatch')
    if terminal['outcome']=='completed':
        need(G.hash_ok(terminal['process_sha256']),'completed attempt has no independent process');da,dp=resolve(m,terminal['delivery_evidence'],'provider-terminal-delivery-evidence');delivery=read(dp);signed(m,da,'executor-delivery-content','executor-delivery-content-1');need(selected(ta,m)=={aid,da['id']} and selected(da,m)=={aid,job['id']},'terminal content is not exact selected authorization/job set lineage')
        exact(delivery,'format project authorization_sha256 provider_request_sha256 attempt_id status adapter executable_sha256 command_sha256 files');need(delivery['format']==PC.RECEIPT_EVIDENCE and delivery['status']=='completed' and all(delivery[k]==common(a)[k] for k in ('project','authorization_sha256','provider_request_sha256','attempt_id','adapter','executable_sha256','command_sha256')),'foreign terminal payload');rows=delivery['files'];need(type(rows) is list and [r.get('job') for r in rows]==sorted(a['jobs']) and all(set(r)=={'job','canvas','sha256','bytes'} and G.hash_ok(r['sha256']) and AD.whole(r['bytes'],1) and r['bytes']<=32*1024*1024 and type(r['canvas']) is list and len(r['canvas'])==2 and all(AD.whole(v,1) for v in r['canvas']) for r in rows),'incomplete actual returned job/byte roster')
        if job['kind']=='design-art-job-set':
            from assets import design_dispatch as DD
            JD=read(m.file(job['id']));need(JD.get('format')==DD.FORMAT,'wrong design job set payload');by={j['id']:j for j in JD['jobs']}
            need(all(x['job'] in by and x['canvas']==by[x['job']]['canvas'] for x in rows),'design return wrong candidate canvas or role')
    else:
        need(terminal['delivery_evidence'] is None and selected(ta,m)=={aid},'failed terminal has foreign delivered content');da=delivery=None
    ba,bp,_=current(m,bid,'provider-charge-source');bill=read(bp);signed(m,ba,'provider-charge-source','provider-charge-source-1');rid=role(m,ba,'provider-billing-record');qid=role(m,ba,'provider-request');ra,rp,_=current(m,rid,'provider-billing-record');qa,qp,_=current(m,qid,'provider-request');q=read(qp);need(selected(ba,m)=={aid,rid,qid} and aid in selected(ra,m),'billing source lacks attempt lineage and raw evidence')
    exact(q,'format scope attempt_id ordinal timeout_ms quote_micro quota_units credit_units');need(q['format']=='provider-request-1' and qa['sha256']==a['provider_request_sha256'] and G.digest(q['scope'])==a['scope_sha256'] and q['attempt_id']==a['reservation']['attempt_id'] and q['quote_micro']==a['reservation']['reserved_micro'] and q['scope']['operation']=='generate-image' and q['scope']['project']==a['project'],'billing request not exact original provider operation')
    exact(bill,'format project authorization_sha256 provider_request_sha256 attempt_id scope_sha256 budget_key raw_billing provider charge_basis charged_micro provider_receipt_id observed_ns');need(bill['format']==BILL and all(bill[k]==common(a)[k] for k in ('project','authorization_sha256','provider_request_sha256','attempt_id','scope_sha256')) and bill['budget_key']==budget_key(a) and bill['raw_billing']==pin(ra) and bill['charge_basis']==charge['charge_basis'] and bill['charged_micro']==charge['charged_micro'] and AD.ident(bill['provider_receipt_id']) and bill['provider']==q['scope']['provider'] and bill['provider'] in G.PROVIDERS and AD.whole(bill['observed_ns']) and bill['observed_ns']>=terminal['observed_ns'],'foreign/unknown independently reviewed provider billing evidence')
    need(bill['charge_basis']!='observed-subscription-no-paid' or bill['provider'] in ('codex','claude-code') and bill['charged_micro']==0,'no-paid basis inconsistent with provider/charge')
    # Actual enrollment and review of provider-origin evidence are separate
    # from signatures. The backend verifier is a shipped independent supported
    # evidence capability; false/unknown/unenrolled never PASS.
    if not fixture or runtime is not None:runtime_binding(m,a,ta,terminal,runtime,fixture=fixture)
    if not fixture:
        v,b=_enrolled(m,a,terminal['backend']);need(callable(getattr(v,'verify_terminal_charge_source',None)) and v.verify_terminal_charge_source(m,a,terminal,charge,bill,pin(ra)) is True,'independent actual provider billing/terminal evidence verifier absent or refused')
    return dict(authorization=pin(aa),job_set=pin(job),terminal=pin(ta),charge=pin(ca),source=pin(ba),raw_billing=pin(ra),delivery=pin(da) if da else None,terminal_payload=terminal,delivery_payload=delivery,charge_payload=charge)

def verify_terminal_charge(m,authorization,proof,*,runtime=None):
    """Shipped live-only callable from Store.settle()/settlement_record()."""
    try:
        m=live_m(m);trust=SG.stamp(m.trust);_enrolled(m,authorization);r=_charge_bundle(m,authorization,proof,runtime=runtime);again=live_m(m);need(SG.stamp(again.trust)==trust and m.d['rev']==again.d['rev'] and refs(again,[r['charge']['id']])==refs(m,[r['charge']['id']]),'evidence changed during independent verification');return True
    except (Exception,SystemExit):return False

def _settlement(m,a,d,settled,bundle):
    sa,sp=resolve(m,d['settlement_attestation'],'provider-settlement-attestation');s=read(sp);signed(m,sa,'executor-settlement','executor-settlement-1');exact(s,'format project identity authorization_sha256 attempt_id reservation_event_sha256 terminal_event_sha256 terminal_attestation charge_evidence terminal_evidence')
    from finish.art_dispatch_store import identity
    need(s==dict(format=SETTLEMENT,project=a['project'],identity=identity(m),authorization_sha256=a['authorization_sha256'],attempt_id=a['reservation']['attempt_id'],reservation_event_sha256=d['reservation_event_sha256'],terminal_event_sha256=d['terminal_event_sha256'],terminal_attestation=bundle['terminal'],charge_evidence=bundle['charge'],terminal_evidence=bundle['delivery']),'independent signed settlement event/content pins differ')
    need(selected(sa,m)=={bundle['authorization']['id'],bundle['terminal']['id'],bundle['charge']['id'],bundle['delivery']['id']},'settlement witness selected ancestry differs')
    need(settled['identity']==s['identity'] and settled['mode']=='live' and settled['event_sha256']==s['terminal_event_sha256'] and settled['authorization']==a and settled['proof']['status']=='completed' and settled['proof']['terminal_evidence_sha256']==bundle['terminal']['sha256'],'actual durable settlement differs from signed witness')
    return s

def _actual_settlement(m,a,d):
    from finish.art_dispatch_store import Store
    st=Store(m,'live');snap=st.snapshot();head=snap['head'];rec=st.reservation_record(head,d['attempt_id']);settled=st.settlement_record(head,d['attempt_id']);need(rec['event_sha256']==d['reservation_event_sha256'] and rec['authorization']==a and rec['attempt']['status']=='completed','current durable reservation differs');a0=snap['attempts'][d['attempt_id']];runtime={k:a0[k] for k in ('begin','started','terminal')};return settled,runtime

def verify_terminal_delivery(m,a,d,settled,*,raw_kind=PC.RAW_KIND):
    """PC2 delivery verifier. Witness exact historical event, not mutable head."""
    try:
        from assets import design_dispatch as DD
        need((a['job_set']['kind'],raw_kind) in ((PC.JOB_KIND,PC.RAW_KIND),(DD.JOB_KIND,DD.RAW_KIND)),'cross-kind return refused')
        m=live_m(m);_enrolled(m,a);actual,runtime=_actual_settlement(m,a,d);need(actual==settled,'caller settlement differs from actual journal');b=_charge_bundle(m,a,actual['proof'],runtime=runtime);_settlement(m,a,d,actual,b)
        need(d['authorization']==b['authorization'] and d['terminal_attestation']==b['terminal'] and d['charge_evidence']==b['charge'] and d['terminal_evidence']==b['delivery'],'delivery pin substitution');need(b['delivery_payload'] is not None and d['charged_micro']==actual['proof']['charged_micro'],'completed delivery/charge absent');rows=[]
        for x in d['files']:
            ra,p=resolve(m,x['raw'],raw_kind);required={b['authorization']['id'],b['terminal']['id'],b['charge']['id'],b['delivery']['id'],d['settlement_attestation']['id'],b['job_set']['id']}
            if raw_kind==DD.RAW_KIND:
                from assets import design_returns as DR
                original=role(m,ra,DR.SOURCE_KIND);required.add(original);orig,op,_=current(m,original,DR.SOURCE_KIND)
                need(orig['sha256']==ra['sha256'] and op.stat().st_size==p.stat().st_size and selected(ra,m)==required,'design raw not exact original return')
            else:need(required<=selected(ra,m),'raw lacks exact settlement/input parents')
            need(p.stat().st_size==x['bytes'] and ra['sha256']==x['sha256'],'actual raw byte identity/count differs');rows.append({k:x[k] for k in ('job','canvas','sha256','bytes')})
        need(sorted(rows,key=lambda x:x['job'])==b['delivery_payload']['files'],'actual delivery roster mismatch');return True
    except (Exception,SystemExit):return False

def verify_raw_delivery(c,j,a,t,h,measure):
    """PC2 direct raw scope verifier; raw alpha/anatomy still separate."""
    try:
        need(a['job_set']['kind']==PC.JOB_KIND,'design return cannot be production cel')
        m=live_m(c.m);_enrolled(m,a);ra,p,_=current(m,c.id,PC.RAW_KIND);sid=role(m,ra,'provider-settlement-attestation');sp=read(m.file(sid));d=dict(attempt_id=a['reservation']['attempt_id'],reservation_event_sha256=sp['reservation_event_sha256'],terminal_event_sha256=sp['terminal_event_sha256'],settlement_attestation=pin(m.d['artifacts'][sid]));actual,runtime=_actual_settlement(m,a,d);b=_charge_bundle(m,a,actual['proof'],runtime=runtime);_settlement(m,a,d,actual,b)
        need(selected(ra,m)=={sid,b['job_set']['id'],b['authorization']['id'],b['terminal']['id'],b['charge']['id'],b['delivery']['id']} and t==b['delivery_payload'] and h==b['charge_payload'],'raw independent terminal/settlement evidence mismatch');want=dict(job=j['id'],canvas=j['canvas'],sha256=ra['sha256'],bytes=p.stat().st_size);need(want in t['files'] and j['id'] in a['jobs'],'raw returned bytes out of scope');need(isinstance(measure,dict),'missing independent decoded raw measurement');return True
    except (Exception,SystemExit):return False

def fixture_validate(m,a,proof,*,runtime=None):
    """TEST ONLY: verify real disposable signatures and exact current bytes;
    result never boolean live authority, never provider invocation."""
    need(m.trust.resolve()!=SG.PINNED.resolve(),'fixture must use disposable trust');b=_charge_bundle(live_m(m),a,proof,fixture=True,runtime=runtime);return dict(status='FIXTURE_ONLY_VALIDATED',may_launch=False,production_eligible=False,proof=b)


def design_delivery_context(m,a,ids):
    """Current shared independently observed terminal/settlement context.
    No new provider invocation. Only enrolled shipped backend may read its
    own previously returned private bytes under exact terminal hash."""
    from assets import design_dispatch as DD,design_returns as DR
    need(a['job_set']['kind']==DD.JOB_KIND and set(ids)==set(DR.EVIDENCE),'wrong distinct design job/evidence scope')
    m=live_m(m);v,_=_enrolled(m,a)
    need(ids['job_set']==a['job_set']['id'],'wrong candidate job set')
    ss,sp,_=current(m,ids['settlement_attestation'],'provider-settlement-attestation');sw=read(sp)
    d=dict(attempt_id=a['reservation']['attempt_id'],reservation_event_sha256=sw['reservation_event_sha256'],terminal_event_sha256=sw['terminal_event_sha256'],settlement_attestation=pin(ss))
    actual,runtime=_actual_settlement(m,a,d);b=_charge_bundle(m,a,actual['proof'],runtime=runtime);_settlement(m,a,d,actual,b)
    need(ids['authorization']==b['authorization']['id'] and ids['terminal_attestation']==b['terminal']['id'] and ids['terminal_evidence']==b['delivery']['id'] and ids['charge_evidence']==b['charge']['id'],'wrong actual current transport evidence roster')
    return m,v,b

def read_design_return_source(m,a,ids,want):
    """Exact existing byte readback via enrolled common backend, never a
    provider generation request or arbitrary local path. No backend enrolled
    today: this necessarily refuses."""
    m,v,b=design_delivery_context(m,a,ids)
    need(want in b['delivery_payload']['files'] and want['job'] in a['jobs'],'wrong design return role')
    fn=getattr(v,'read_returned_design_candidate',None);need(callable(fn),'enrolled backend does not support independently observed design byte readback')
    raw=fn(m,a,b['terminal_payload'],b['delivery_payload'],want)
    need(type(raw) is bytes and len(raw)==want['bytes'] and sha(raw)==want['sha256'],'returned design bytes not exact terminal evidence')
    return raw

def verify_design_return_source(m,a,ids,original,want):
    """Same durable independent verifier for one derived original design return
    before separately authenticated copy enters registered candidate art."""
    try:
        from assets import design_returns as DR
        m,v,b=design_delivery_context(m,a,ids)
        ra,p=resolve(m,original,DR.SOURCE_KIND)
        need(selected(ra,m)==set(ids.values()) and want in b['delivery_payload']['files'] and want['job'] in a['jobs'] and ra['sha256']==want['sha256'] and p.stat().st_size==want['bytes'],'wrong derived original returned design file')
        return True
    except (Exception,SystemExit):return False


def cel_delivery_context(m,a,ids):
    """Current durable terminal charge/settlement for production native cels.
    No design job may enter this typed lane and no caller receipt suffices."""
    from finish import production_cel_delivery as CD
    need(a['job_set']['kind']==PC.JOB_KIND and set(ids)==set(CD.EVIDENCE),'wrong distinct production cel job/evidence scope')
    m=live_m(m);v,_=_enrolled(m,a)
    need(ids['job_set']==a['job_set']['id'],'foreign production cel job set')
    ss,sp,_=current(m,ids['settlement_attestation'],'provider-settlement-attestation');sw=read(sp)
    d=dict(attempt_id=a['reservation']['attempt_id'],reservation_event_sha256=sw['reservation_event_sha256'],terminal_event_sha256=sw['terminal_event_sha256'],settlement_attestation=pin(ss))
    actual,runtime=_actual_settlement(m,a,d);b=_charge_bundle(m,a,actual['proof'],runtime=runtime);_settlement(m,a,d,actual,b)
    need(ids['authorization']==b['authorization']['id'] and ids['terminal_attestation']==b['terminal']['id'] and ids['terminal_evidence']==b['delivery']['id'] and ids['charge_evidence']==b['charge']['id'],'wrong actual current cel transport evidence roster')
    return m,v,b,actual

def read_cel_return_source(m,a,ids,want):
    """Read previously returned exact private PNG bytes, never generate.
    Independently enrolled backend readback is mandatory and absent today."""
    from studio import media_authority as MA
    MA.active('production-cel-raw')
    m,v,b,_=cel_delivery_context(m,a,ids)
    need(want in b['delivery_payload']['files'] and want['job'] in a['jobs'],'wrong native returned job role')
    fn=getattr(v,'read_returned_production_cel',None);need(callable(fn),'enrolled backend has no current native cel return readback')
    raw=fn(m,a,b['terminal_payload'],b['delivery_payload'],want)
    need(type(raw) is bytes and len(raw)==want['bytes'] and sha(raw)==want['sha256'],'actual native returned bytes differ from terminal evidence')
    return raw
