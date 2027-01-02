"""Read one exact signed pre-request decision for an existing approved job.

The decision is a conditional project-start item on the job, never a new
source root. The signer supplies the complete request, including the exact
attempt and ledger position. Nothing here signs, constructs a price, creates
a ledger, authorizes execution, or reserves funds. Only verified() consults
the live record. Structural checks alone convey no authority.
"""
from copy import deepcopy
from datetime import datetime
import stat
import time

from finish import art_dispatch as AD, art_dispatch_store as STORE, production_cels as CEL
from studio import provider_guard as G, provider_executor_preflight as PE, provider_doc_record as PDR

GATE = 'provider-request-input'
VERSION = RULES = GATE+'-1'
RULE = 'PRI-01'
OBSERVED = 'Exact provider request input only. Separate budget and runtime approvals required.'
FIELDS = ('format id version project issued_ns expires_ns job_set jobs closure_sha256 '
          'source_event source_scope_sha256 owner_art_event owner_art_sha256 '
          'job_evidence_sha256 adapter attempt currency quota_unit request position')
REQUEST_FIELDS = 'format scope attempt_id ordinal timeout_ms quote_micro quota_units credit_units'
LEDGER_FIELDS = 'format project budget_id budget_version budget_sha256 scope_sha256 rows'


def need(ok,message):
    if not ok:
        raise ValueError(message)


def check_shape(body,now_ns):
    """Pure schema and internal consistency check, including all explicit zeros."""
    G.shape(body,FIELDS,'pre-request input')
    need(G.integer(now_ns) and G.ident(body['project']),'missing project or clock')
    G.document(body,RULES,body['project'],now_ns)
    job = body['job_set']
    G.shape(job,'id kind version fp sha256','job set')
    need(G.ident(job['id']) and G.integer(job['version'],1) and G.hash_ok(job['sha256'])
         and G.hash_ok(job['fp']) and (body['id'],body['version'])==(job['id'],job['version']),
         'wrong job identity')
    jobs = body['jobs']
    need(type(jobs) is list and jobs and all(G.hash_ok(j) for j in jobs) and jobs==sorted(set(jobs)),
         'exact ordered job selection required')
    need(G.ident(body['source_event']) and G.ident(body['owner_art_event'])
         and body['source_event']!=body['owner_art_event']
         and all(G.hash_ok(body[k]) for k in ('closure_sha256','source_scope_sha256',
                                              'owner_art_sha256','job_evidence_sha256')),
         'missing distinct current source, job or approval evidence')
    need(AD.ident(body['adapter']) and body['adapter'] not in ('dry_run','not_enrolled')
         and G.integer(body['attempt'],1) and body['attempt']<=AD.HARD_MAX_ATTEMPTS
         and body['currency']=='USD' and body['quota_unit'] in ('requests','images','tokens','seconds'),
         'wrong adapter, attempt, currency or quota unit')
    q = body['request']
    G.shape(q,REQUEST_FIELDS,'pre-request')
    need(q['format']=='provider-request-1' and G.ident(q['attempt_id']) and G.integer(q['ordinal'],1)
         and G.integer(q['quote_micro']) and G.integer(q['credit_units']) and G.integer(q['quota_units'],1)
         and G.integer(q['timeout_ms'],1) and q['timeout_ms']<=G.MAX_TIMEOUT_MS,
         'exact integer quote, credits, quota, timeout and position required')
    G.bounded_window(body,now_ns,q['timeout_ms'])
    s = q['scope']
    need(type(s) is dict and s.get('project')==body['project'] and s.get('operation')==AD.OPERATION
         and PE.command_contract(s)[0]==job['kind'],'foreign project, operation or job role')
    refs = G.refs(s.get('source_refs'),'pre-request source')
    tools = G.refs(s.get('execution_refs'),'pre-request execution')
    need(not refs.keys() & tools.keys() and [i for i,r in refs.items()
         if r['kind'] in ('design-art-job-set',CEL.JOB_KIND)]==[job['id']]
         and refs[job['id']]==AD.ref(job),'missing or substituted job pin')
    scope_sha = G.check_scope(s,{**refs,**tools})
    if s['provider'] in ('claude-code','codex'):
        need(q['quote_micro']==q['credit_units']==0,'subscription paid or credit risk')
    work = AD.work_key(body['project'],job,jobs,body['closure_sha256'],scope_sha,body['adapter'])
    need(q['attempt_id']==AD.attempt_id(work,body['attempt']),'wrong job or attempt identity')
    pos = body['position']
    G.shape(pos,'store_head ledger','pre-request position')
    ledger = pos['ledger']
    G.shape(ledger,LEDGER_FIELDS,'pre-request ledger')
    need(G.hash_ok(pos['store_head']) and ledger['format']=='provider-ledger-1'
         and ledger['project']==body['project'] and ledger['scope_sha256']==scope_sha
         and G.ident(ledger['budget_id']) and G.integer(ledger['budget_version'],1)
         and G.hash_ok(ledger['budget_sha256']) and type(ledger['rows']) is list
         and q['ordinal']==len(ledger['rows'])+1,'wrong ledger identity or next ordinal')


def conditional_item(body,now_ns):
    """Unsigned item for independent_reviewer.groups(..., conditional=...)."""
    check_shape(body,now_ns)
    return dict(artifact=dict(body['job_set']),gate=GATE,rule_version=RULES,request_sha256=G.digest(body))


def _decision(pre,now_ns):
    """Reject stale rows before touching trust, job data or the private journal."""
    need(type(pre) is dict and pre.get('gate')==GATE and pre.get('rule_version')==RULES
         and pre.get('sig') and pre.get('verdict')=='PASS' and type(pre.get('evidence')) is list
         and len(pre['evidence'])==1,'missing current signed pre-request input')
    row, = pre['evidence']
    G.shape(row,'rule verdict observed input','signed pre-request decision')
    need(row['rule']==RULE and row['verdict']=='PASS' and row['observed']==OBSERVED,
         'wrong signed pre-request decision')
    body = row['input']
    check_shape(body,now_ns)
    stamp = pre.get('time')
    fmt = '%Y-%m-%dT%H:%M:%SZ'
    need(type(stamp) is str and datetime.strptime(stamp,fmt).strftime(fmt)==stamp
         and G.iso(body['issued_ns'])[:19]+'Z'<=stamp<=G.iso(now_ns)[:19]+'Z',
         'stale or future pre-request signature')
    return body


def _binding(body,job,selected,records,closure,source,art,rows,units):
    """Compare with independent current metadata, never use a submitted reference as its own proof."""
    q = body['request']
    s = q['scope']
    direct = [job['id'],*CEL.selected(job)]
    refs = s['source_refs']+s['execution_refs']
    need(type(selected) is list and len(set(selected))==len(selected)==len(refs)
         and set(selected)=={r['id'] for r in refs} and sorted(direct)==sorted(r['id'] for r in s['source_refs'])
         and all(records[i]['draft'] is False and records[i]['id']==i for i in selected)
         and job['draft'] is False and AD.pin(job)==body['job_set'],'wrong job or selected input roster')
    scope_sha = G.check_scope(s,G.refs([AD.ref(records[i]) for i in selected],'current pre-request inputs'))
    need(body['closure_sha256']==closure and body['source_event']==source['event']
         and body['source_scope_sha256']==G.digest(source['scope']) and body['owner_art_event']==art['event']
         and body['owner_art_sha256']==G.digest(art['evidence']) and body['job_evidence_sha256']==G.digest(rows),
         'stale or swapped approval, source, ancestry or job witness')
    evidence, = art['evidence']
    approval = evidence['scope']
    need(type(approval) is dict and set(approval)==set(AD.AUTH_SCOPE)
         and G.canon(art['evidence'])==G.canon(AD.authorization_evidence(**approval)),
         'noncanonical approved job scope')
    need(set(body['jobs'])<=set(approval['jobs'])<=set(units)
         and all(approval[k]==v for k,v in (
             ('provider',s['provider']),('model',s['model']),('provider_version',s['executable_version']),
             ('adapter',body['adapter']),('scope_sha256',scope_sha),('currency',body['currency'])))
         and q['quote_micro']<=approval['max_ceiling_micro'] and body['attempt']<=approval['max_attempts'],
         'job, adapter, price or attempts outside signed art approval')


def _position(body,snapshot):
    """Compare to an independently scanned live Store at its exact signed head."""
    pos,q = body['position'],body['request']
    ledger = pos['ledger']
    key = STORE.budget_key(ledger)
    current = snapshot['ledgers']
    need(pos['store_head']==snapshot['head'] and snapshot['last']<=body['issued_ns']
         and q['attempt_id'] not in snapshot['attempts'],'stale journal head, time or repeated attempt')
    if key in current:
        need(G.canon(ledger)==G.canon(current[key]),'different current complete ledger')
    else:
        # A new budget can name an explicitly signed empty ledger, only
        # against an existing pinned journal. Never synthesize its first row.
        need(ledger['rows']==[] and not any(
             other['scope_sha256']==ledger['scope_sha256'] or
             (other['budget_id'],other['budget_version'])==(ledger['budget_id'],ledger['budget_version'])
             for other in current.values()),'missing or substituted durable ledger')
    work = dict(project=body['project'],job_set=body['job_set'],jobs=body['jobs'],
                closure_sha256=body['closure_sha256'],scope_sha256=ledger['scope_sha256'],adapter=body['adapter'])
    prior = set()
    work_digest = STORE.work_key(work)
    for k,live in current.items():
        for n,r in enumerate(live['rows'],1):
            aid = r['attempt_id']
            old = snapshot['attempts'][aid]
            need(old['key']==k and G.integer(r['ordinal'],1) and r['ordinal']==n
                 and r['status'] in ('completed','failed','refused') and G.integer(r['charged_micro'])
                 and old['terminal'] and not old['uncertain']
                 and old['terminal']['outcome'] in ('completed','failed','refused'),
                 'unresolved or unmeasured prior attempt requires reconciliation')
            if STORE.work_key(old['authorization'])==work_digest:
                need(r['status'] in ('failed','refused'),'work already completed')
                prior.add(aid)
    key = AD.work_key(work['project'],work['job_set'],work['jobs'],work['closure_sha256'],
                      work['scope_sha256'],work['adapter'])
    need(prior=={AD.attempt_id(key,n) for n in range(1,body['attempt'])},'missing or skipped prior attempt')


def check_guard_binding(body,head,request,ledger,budget):
    """Additional equality check at the ordinary durable boundary, never a guard replacement.

    Inputs are the verified document, independently pinned store head, exact
    request/ledger bytes and the independently verified signed budget body.
    """
    pos = body['position']
    q = body['request']
    G.shape(budget,PDR.FIELDS['provider-budget'],'provider budget')
    PDR.budget_shape(budget,q)
    need(budget['format']=='provider-budget-1' and q['ordinal']<=budget['max_attempts']
         and q['quote_micro']<=budget['max_attempt_micro'] and q['quota_units']<=budget['max_quota_units']
         and q['credit_units']<=budget['max_credit_units'] and q['timeout_ms']<=budget['max_timeout_ms'],
         'pre-request exceeds signed budget limits')
    need(head==pos['store_head'] and request==G.canon(body['request']) and ledger==G.canon(pos['ledger'])
         and G.digest(budget)==pos['ledger']['budget_sha256']
         and STORE.budget_key(STORE.base_ledger(budget,body['request']['scope']))==STORE.budget_key(pos['ledger'])
         and budget['quota_unit']==body['quota_unit'] and budget['currency']==body['currency']
         and G.canon(budget['scope'])==G.canon(body['request']['scope']),
         'changed pre-request, position, budget identity, currency or quota unit')


def _journal(m,head):
    # Store.snapshot() creates a lock file. This validation must only read
    # an existing journal. The reservation path still owns locking and CAS.
    store = STORE.Store(m,'live')
    need(store.path.resolve()==store.path and store.path.is_file() and store.path.stat().st_nlink==1
         and not stat.S_IMODE(store.folder.stat().st_mode)&0o077,'missing or unsafe current provider journal')
    return store._load(head)[1]


def _job(m,project,a,approval,scope):
    from assets import design_dispatch as DD
    from studio import run as RUN, lineage as LN, policy as PL, gateset as GS, role_output as RO
    from studio import source_routes as CSR
    i = a['id']
    if a['kind']==DD.JOB_KIND:
        gate,checker,rules = DD.GATE,CSR.design_art_gate,{'DAJ-01'}
        modes = ('design-art-jobs',RUN.CHAPTER_DESIGN_MODES[1],RUN.PERFORMANCE_REFERENCE_MODES[1])
        need(PL.POLICY['gates'][a['kind']][AD.AUTH_GATE]==AD.AUTH_RULES
             and PL.POLICY['human'][AD.AUTH_GATE]=='owner','missing owner dispatch gate')
    else:
        need(a['kind']==CEL.JOB_KIND and CEL.dispatch_policy(PL.POLICY),'unsupported paint dispatch policy')
        gate,checker,rules,modes = 'cel-jobs',CEL.jobs_gate,{'PCR-01','CELR-01','PCR-06'},('jobs',)
    o = RO.declared_output(project,i,a['kind'])
    st, = [s for s in project['stages'] if o in s.get('makes',[])]
    p = m.file(i)
    need(RUN.coordinator_mode(st) in modes and not st.get('diagnostic') and p==p.resolve()
         and p.is_relative_to(m.root/'.store'/st['id']) and p.is_file() and p.stat().st_nlink==1
         and not LN.unproven(m,[i],project['stages']) and a['note'].endswith('key '+LN.key_of(st,a)),
         'missing current job receipt')
    rv = PL.POLICY['gates'][a['kind']][gate]
    rows = GS.witness_rows(m,i,a['version'],a['fp'],gate,rv)
    need(GS.routed(a['kind'],gate)[0] is checker and rows and len(rows)==len(rules)
         and {r['rule'] for r in rows}==rules and all(r['verdict']=='PASS'
         and r['evidence']['kind']=='measured' and not r.get('missing_units') for r in rows),
         'missing current independent technical witness')
    doc = G.parse(p.read_bytes(),a['sha256'],'approved job metadata')
    jobs = doc['jobs']
    need(jobs and len({j['id'] for j in jobs})==len(jobs),'missing or repeated jobs')
    if a['kind']==CEL.JOB_KIND:
        need(CEL.dispatch_scope(m,a,doc)==approval,'wrong conditional paint approval')
        jobs = [j for j in jobs if j['disposition']=='PAINT_CANDIDATE']
    else:
        model = doc['model']
        s = approval['evidence'][0]['scope']
        need((model['provider'],model['model'],model['version'],model['adapter'],model['executable_sha256'])==
             (s['provider'],s['model'],s['provider_version'],s['adapter'],scope['executable_sha256']),
             'wrong approved design model or executable')
    return rows,[j['id'] for j in jobs]


def _verified(m,project,job_id,selected,*,published_request=None):
    """Re-read a current pinned job decision for use inside the ordinary runner.

    Return only the signed pre-request metadata. Recheck at consumption and
    compare the exact future ledger, budget and request via check_guard_binding.
    """
    from studio import art_terminal_verifier as ATV, manifest as M, signer as SG, policy as PL
    need(PL.POLICY['human'].get(GATE)=='owner','required owner pre-request gate missing')
    need(type(m) is M.Manifest and m.trust==SG.PINNED.resolve() and not m._held
         and m.path==m.root/'manifest.json'==m.path.resolve() and m.path.is_file()
         and m.path.stat().st_nlink==1 and m.project==project['name']==m.d['project'],
         'ordinary pinned project required')
    live = M.Manifest(m.path,m.project,trust=SG.PINNED)
    need(live.d==m.d and job_id in live.d['artifacts'],'changed or missing job record')
    records = live.d['artifacts']
    a = records[job_id]
    from studio import provider_quote_input as Q
    pre = Q.prior(live,job_id)
    if pre['gate']==Q.GATE:
        if published_request is not None:
            return Q._verified(live,project,job_id,selected,published_request=published_request)
        return Q.verified(live,project,job_id,selected)
    body = _decision(pre,time.time_ns())
    need(body['project']==live.project and body['id']==job_id and a['id']==job_id
         and AD.pin(a)==body['job_set'] and type(selected) is list and job_id in selected,
         'pre-request decision is for another job or project')
    stamp = SG.stamp(live.trust)
    need(ATV.signed(live,a,GATE,RULES,'owner')==pre,'pre-request signature mismatch')
    art = ATV.signed(live,a,AD.AUTH_GATE,AD.AUTH_RULES,'owner')
    source = live.d['source']
    need(art==live.verdict(job_id,AD.AUTH_GATE) and source['authorised'] is True
         and len({v['event'] for v in (source,art,pre)})==3
         and source['time']<=art['time']<=pre['time']
         and all((v['by'],v['key_id'])==(source['by'],source['key_id']) for v in (art,pre)),
         'wrong, superseded or repeated source-owner approval')
    CEL.approved(None,live,selected)
    rows,units = _job(live,project,a,art,body['request']['scope'])
    _binding(body,a,selected,records,CEL.closure_digest(live,job_id),source,art,rows,units)
    head = body['position']['store_head']
    from studio import provider_spending_envelope as E
    snapshot = _journal(live,head)
    _position(body,snapshot)
    E.check_signed(live,project,body,snapshot)
    need(SG.stamp(live.trust)==stamp and M.Manifest(m.path,m.project,trust=SG.PINNED).d==live.d,
         'manifest or trust changed during verification')
    check_shape(body,time.time_ns())
    return deepcopy(body)


def verified(m,project,job_id,selected):
    """Only this boundary returns the input after checking live signed evidence."""
    try:
        return _verified(m,project,job_id,selected)
    except (AttributeError,KeyError,IndexError,OSError,TypeError,ArithmeticError,SystemExit) as e:
        raise ValueError('missing or invalid current pre-request evidence') from e


def verify_guard(m,project,job_id,selected,head,request,ledger,budget):
    """Re-read the decision when binding the separately verified budget and ledger."""
    body = verified(m,project,job_id,selected)
    check_guard_binding(body,head,request,ledger,budget)
    now = time.time_ns()
    G.document(budget,'provider-budget-1',body['project'],now)
    G.bounded_window(budget,now,body['request']['timeout_ms'])
    return body
