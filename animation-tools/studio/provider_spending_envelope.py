"""One owner limit on the already signed source, before any future jobs.

The project limit supplements the ordinary art, budget, preflight, readiness
and live execution checks. This module cannot sign, reserve, extend a limit,
create a journal or contact a provider. Only Store.reserve under its current
head and manifest locks may commit a reservation.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import time

from studio import provider_request_input as I, signer as SG

G,AD,STORE = I.G,I.AD,I.STORE
need = I.need
GATE = 'provider-spending-envelope'
RULES = GATE+'-1'
RULE = 'PSE-01'
OBSERVED = 'Project spending limits only. Separate job and runtime checks remain required.'
FIELDS = ('format project issued_ns expires_ns source source_event source_scope_sha256 '
          'currency max_total_micro max_job_micro allowed')
TERMS = ('format job_set jobs adapter attempt issued_ns expires_ns timeout_ms quota_units '
         'credit_units store_head ledger envelope_sha256 source_event owner_art_event budget preflight')
PACKET = 'detached-provider-quote-1'
STAMP = 'spending_envelope_sha256'


def check_shape(body,now_ns):
    """No defaults, future job IDs, provider wildcards or floating money."""
    G.shape(body,FIELDS,'spending envelope')
    need(G.integer(now_ns) and body['format']==RULES and G.ident(body['project'])
         and G.integer(body['issued_ns']) and G.integer(body['expires_ns'])
         and body['issued_ns']<=now_ns<body['expires_ns'],'missing or expired spending envelope')
    need(body['currency']=='USD' and G.integer(body['max_total_micro'],1)
         and G.integer(body['max_job_micro'],1) and body['max_job_micro']<=body['max_total_micro'],
         'positive exact project and per-job limits in micro USD required')
    pin = body['source']
    G.shape(pin,'id kind version fp sha256','original story')
    need(pin['kind']=='data' and type(pin['id']) is str and pin['id'].startswith('src:') and pin['id'][4:].strip()
         and G.integer(pin['version'],1) and G.hash_ok(pin['sha256']) and G.hash_ok(pin['fp'])
         and G.ident(body['source_event']) and G.hash_ok(body['source_scope_sha256']),
         'exact original story pin and signed source scope required')
    pairs = body['allowed']
    need(type(pairs) is list and pairs,'explicit allowed providers and models required')
    for row in pairs:
        G.shape(row,'provider model','allowed provider and model')
        need(row['provider'] in G.PROVIDERS and G.ident(row['model']),'unsupported provider or model')
    need(len({(r['provider'],r['model']) for r in pairs})==len(pairs),'duplicate provider and model')


def conditional_item(body,now_ns):
    """Unsigned project-start entry for independent_reviewer.groups."""
    check_shape(body,now_ns)
    return dict(artifact=dict(body['source']),gate=GATE,rule_version=RULES,request_sha256=G.digest(body))


def evidence(body,now_ns):
    check_shape(body,now_ns)
    return [dict(rule=RULE,verdict='PASS',observed=OBSERVED,envelope=deepcopy(body))]


def _stamp(ns):
    return G.iso(ns)[:19]+'Z'


def _source(body,source,root,decision,now_ns):
    check_shape(body,now_ns)
    need(decision['evidence']==evidence(body,now_ns) and source['authorised'] is True
         and body['project']==source['scope']['identity']['project']
         and body['source']==AD.pin(root) and root['draft'] is False
         and body['source_event']==source['event'] and source['event']!=decision['event']
         and body['source_scope_sha256']==G.digest(source['scope'])
         and (source['by'],source['key_id'])==(decision['by'],decision['key_id']),
         'wrong source, project or spending owner')
    timestamp = decision['time']
    fmt = '%Y-%m-%dT%H:%M:%SZ'
    need(datetime.strptime(timestamp,fmt).strftime(fmt)==timestamp and
         source['time']<=_stamp(body['issued_ns'])<=timestamp<=_stamp(now_ns),
         'spending envelope predates the source grant or is signed in the future')


def _current(m,project,now_ns):
    """Read only the original source verdict. No signature from a proposed job is sufficient."""
    from studio import manifest as M, art_terminal_verifier as ATV, policy as PL
    need(type(m) is M.Manifest and not m._held and m.trust==SG.PINNED.resolve()
         and m.path==m.root/'manifest.json'==m.path.resolve() and m.path.is_file()
         and m.path.stat().st_nlink==1 and m.project==project['name']==m.d['project']
         and PL.POLICY['human'].get(GATE)=='owner','ordinary pinned project and owner policy required')
    stamp = SG.stamp(m.trust)
    need(m.source_ok(),'current signed source required')
    st, = [s for s in project['stages'] if s['id']=='src-story']
    path, = st['files']
    source = m.d['source']
    ref, = [x for x in source['scope']['inputs'] if x['path']==path]
    root = m.d['artifacts'][ref['id']]
    need(st['kind']=='data' and st['department']=='intake' and Path(path).is_absolute()
         and st['assets'][path]['sha256']==root['sha256'] and AD.pin(root)==AD.pin(ref)
         and not M.dependency_refs(root),'wrong original story declaration')
    decision = ATV.signed(m,root,GATE,RULES,'owner')
    need([d for d in m.d['verdicts'] if d['gate']==GATE]==[decision],
         'missing, replaced or extended project spending envelope')
    row, = decision['evidence']
    body = row['envelope']
    _source(body,source,root,decision,now_ns)
    need(SG.stamp(m.trust)==stamp and STORE.live_manifest(m).d==m.d,'project or owner trust changed')
    return body,decision


def _quote(body,budget,flight,now_ns):
    """Require equality with the independent current maximum, not an estimate."""
    q = body['request']
    s = q['scope']
    for b,kind in ((budget,'provider-budget'),(flight,'provider-preflight')):
        G.shape(b,I.PDR.FIELDS[kind],kind)
        G.document(b,kind+'-1',body['project'],now_ns)
        G.bounded_window(b,now_ns,q['timeout_ms'])
    need(now_ns-flight['issued_ns']<=G.MAX_AGE_NS and flight['provider']==s['provider']
         and flight['scope_sha256']==G.digest(s) and flight['quota_unit']==body['quota_unit']
         and flight['availability']=='available' and flight['overage_disabled'] is True
         and G.integer(flight['max_charge_micro']) and flight['max_charge_micro']==q['quote_micro']
         and G.integer(flight['remaining_units']) and q['quota_units']<=flight['remaining_units']
         and G.integer(flight['remaining_credits']) and q['credit_units']<=flight['remaining_credits']
         and type(flight['credits_disabled']) is bool,'stale, mismatched or insufficient live quote')
    refs = G.refs(flight['evidence_refs'],'independent preflight')
    need(len(refs)==3 and {r['kind'] for r in refs.values()}==set(I.PDR.EVIDENCE[:3])
         and all(not r['draft'] for r in refs.values()),'missing independent preflight evidence')
    if s['provider']=='gemini-api':
        need(flight['auth']=='verified-approved-broker' and flight['billing']=='broker-exact-charge-cap'
             and (flight['credits_disabled'] or budget['allow_credits']),'unverified broker charge policy')
    else:
        need(flight['auth']=='verified-subscription' and flight['billing']=='subscription-no-additional-charge'
             and flight['credits_disabled'] and not budget['allow_credits'] and budget['max_credit_units']==0
             and q['quote_micro']==0,'subscription cannot incur a charge')
    need(not flight['credits_disabled'] or flight['remaining_credits']==q['credit_units']==0,
         'disabled credits cannot be used')


def _usage(snapshot,project,jobs):
    """Count every budget and scope. A batch has no trusted cost split, so
    each included job is checked against the full batch cost. Count it only
    once against the project. A change of adapter or budget never resets it.
    """
    total,per_job,seen = 0,Counter(),set()
    for key,ledger in snapshot['ledgers'].items():
        need(ledger['project']==project and STORE.budget_key(ledger)==key,'foreign budget history')
        for n,row in enumerate(ledger['rows'],1):
            aid = row['attempt_id']
            need(aid not in seen and aid in snapshot['attempts'],'missing or repeated attempt history')
            seen.add(aid)
            prior = snapshot['attempts'][aid]
            a = prior['authorization']
            reserved = row['reserved_micro']
            need(prior['key']==key and a['project']==project and not prior['uncertain']
                 and G.integer(row['ordinal'],1) and row['ordinal']==n and G.integer(reserved)
                 and a['reservation']['reserved_micro']==reserved and a['reservation']['attempt_id']==aid
                 and type(a['jobs']) is list and a['jobs'] and all(G.hash_ok(j) for j in a['jobs'])
                 and len(a['jobs'])==len(set(a['jobs'])),'invalid or uncertain reservation history')
            if STORE.pending(row):
                need(row['charged_micro'] is None and row['charge_basis']=='pending'
                     and row['charge_evidence'] is None,'invalid pending charge')
                amount = reserved
            else:
                amount = row['charged_micro']
                need(row['status'] in ('completed','failed','refused') and prior['terminal']
                     and prior['terminal']['outcome']==row['status'] and G.integer(amount)
                     and amount<=reserved and row['charge_basis'] in ('provider-ledger','observed-subscription-no-paid')
                     and (row['charge_basis']!='observed-subscription-no-paid' or amount==0)
                     and row['charge_evidence'],'unknown or unmeasured charge')
                ref = row['charge_evidence']
                G.refs([ref],'settled charge')
                need(ref['kind']=='provider-charge-attestation' and not ref['draft'],
                     'missing independent charge evidence')
            total += amount
            for job in set(a['jobs']).intersection(jobs):
                per_job[job] += amount
    need(seen==snapshot['attempts'].keys(),'incomplete project budget ledger')
    return total,per_job


def _ceiling(envelope,body,snapshot,now_ns):
    """Shared cumulative limits only. A separate position check remains mandatory."""
    check_shape(envelope,now_ns)
    I.check_shape(body,now_ns)
    q = body['request']
    s = q['scope']
    G.bounded_window(envelope,now_ns,q['timeout_ms'])
    need(all(body[k]==envelope[k] for k in ('project','currency','source_event','source_scope_sha256'))
         and envelope['issued_ns']<=body['issued_ns'] and body['expires_ns']<=envelope['expires_ns']
         and dict(provider=s['provider'],model=s['model']) in envelope['allowed'],
         'job outside owner project, source, time or provider/model scope')
    total,prior = _usage(snapshot,body['project'],body['jobs'])
    amount = q['quote_micro']
    need(total<envelope['max_total_micro'] and total+amount<=envelope['max_total_micro'],
         'project spending limit exhausted or exceeded')
    need(all(prior[j]<envelope['max_job_micro'] and prior[j]+amount<=envelope['max_job_micro']
             for j in body['jobs']),'job spending limit exhausted or exceeded')


def _limits(envelope,body,snapshot,now_ns):
    _ceiling(envelope,body,snapshot,now_ns)
    I._position(body,snapshot)


def check_job(envelope,body,budget,flight,snapshot,now_ns):
    """Pure comparison against an independently scanned Store. No authorization."""
    _limits(envelope,body,snapshot,now_ns)
    _quote(body,budget,flight,now_ns)
    I.check_guard_binding(body,snapshot['head'],G.canon(body['request']),
                          G.canon(body['position']['ledger']),budget)


def check_signed(m,project,body,snapshot):
    """Also apply the envelope to the existing signed PRI path. The live
    guard independently supplies its exact signed quote at reservation.
    """
    envelope,decision = _current(m,project,time.time_ns())
    need(decision['time']<=_stamp(body['issued_ns']),'pre-request predates the spending envelope')
    _limits(envelope,body,snapshot,time.time_ns())


def _assemble(packet,envelope,budget,flight,job,source,art,rows,closure):
    """Build exact PRI fields from current inputs. Never sign as an owner."""
    G.shape(packet,TERMS,'detached pre-request terms')
    pin = AD.pin(job)
    need(packet['format']==PACKET and packet['job_set']==pin and packet['envelope_sha256']==G.digest(envelope)
         and packet['source_event']==source['event'] and packet['owner_art_event']==art['event']
         and type(packet['jobs']) is list and type(packet['ledger']['rows']) is list
         and G.integer(packet['attempt'],1) and G.integer(packet['issued_ns']) and G.integer(packet['expires_ns'])
         and packet['issued_ns']>=max(flight['issued_ns'],budget['issued_ns'])
         and packet['expires_ns']<=min(flight['expires_ns'],budget['expires_ns']),
         'different job, approval, envelope, quote time or ledger')
    scope = budget['scope']
    key = AD.work_key(envelope['project'],pin,packet['jobs'],closure,G.digest(scope),packet['adapter'])
    q = dict(format='provider-request-1',scope=scope,attempt_id=AD.attempt_id(key,packet['attempt']),
             ordinal=len(packet['ledger']['rows'])+1,timeout_ms=packet['timeout_ms'],
             quote_micro=flight['max_charge_micro'],quota_units=packet['quota_units'],
             credit_units=packet['credit_units'])
    return deepcopy(dict(format=I.RULES,id=job['id'],version=job['version'],project=envelope['project'],
                         issued_ns=packet['issued_ns'],expires_ns=packet['expires_ns'],job_set=pin,
                         jobs=packet['jobs'],closure_sha256=closure,source_event=source['event'],
                         source_scope_sha256=G.digest(source['scope']),owner_art_event=art['event'],
                         owner_art_sha256=G.digest(art['evidence']),job_evidence_sha256=G.digest(rows),
                         adapter=packet['adapter'],attempt=packet['attempt'],currency=budget['currency'],
                         quota_unit=budget['quota_unit'],request=q,
                         position=dict(store_head=packet['store_head'],ledger=packet['ledger'])))


def _detached(m,source,budget,preflight):
    """Only the existing owner budget and independent signed preflight supply
    the price and scope. No attestation is inferred from a document label.
    The live guard later verifies the registered evidence and readiness.
    """
    from studio import art_terminal_verifier as ATV
    ledger = m.ledger()
    b = G.verify_doc(budget,'provider-budget',m.trust,'owner',ledger)
    p = G.verify_doc(preflight,'provider-preflight',m.trust,'reviewer',ledger)
    need((budget['signer'],budget['key_id'])==(source['by'],source['key_id'])
         and preflight['signer']!=source['by'] and preflight['key_id']!=source['key_id']
         and ATV.read(m.trust/'roles.json').get(preflight['signer'])=='reviewer',
         'budget owner or independent preflight signer mismatch')
    return b,p


def input_digest(body,packet):
    """Bind the complete detached documents to a request receipt on replay.

    The original signed PRI route keeps its existing receipt hash.
    """
    if packet is None:
        return G.digest(body)
    G.shape(packet,TERMS,'detached pre-request terms')
    return G.digest(dict(input=body,quote=packet))


def _replay(packet,body,envelope,docs):
    """Require identical scheduling terms, position and signed documents."""
    need(type(packet) is dict,'missing original detached quote')
    q = body['request']
    exact = dict(format=PACKET,job_set=body['job_set'],jobs=body['jobs'],adapter=body['adapter'],
                 attempt=body['attempt'],issued_ns=body['issued_ns'],expires_ns=body['expires_ns'],
                 timeout_ms=q['timeout_ms'],quota_units=q['quota_units'],credit_units=q['credit_units'],
                 store_head=body['position']['store_head'],ledger=body['position']['ledger'],
                 envelope_sha256=G.digest(envelope),source_event=body['source_event'],
                 owner_art_event=body['owner_art_event'],budget=docs['budget'],preflight=docs['preflight'])
    need(G.canon(packet)==G.canon(exact),'terms, preflight or budget differ from the detached quote')


def automatic(m,project,job_id,selected,packet):
    """Alternative to a separately signed PRI, never a fallback after a refusal.

    The caller supplies one detached, explicitly scheduled quote packet.
    It is data, not a grant. A current job, original owner art approval,
    owner budget, reviewer preflight and journal must all exist independently.
    No fresh root or downstream request/attestation is read to build it.
    """
    return _automatic(m,project,job_id,selected,packet,published_request=None)


def _automatic(m,project,job_id,selected,packet,*,published_request):
    from studio import art_terminal_verifier as ATV
    need(type(packet) is dict,'missing independent detached quote and job terms')
    packet = deepcopy(packet)
    G.shape(packet,TERMS,'detached pre-request terms')
    envelope,decision = _current(m,project,time.time_ns())
    stamp = SG.stamp(m.trust)
    records = m.d['artifacts']
    job = records[job_id]
    source = m.d['source']
    need(m.verdict(job_id,I.GATE) is None,'an existing signed input or refusal must use the original verifier')
    need(G.hash_ok(packet['store_head']) and G.integer(packet['issued_ns'])
         and job['id']==job_id and type(selected) is list and job_id in selected,
         'missing job, issue time, original inputs or durable journal head')
    art = ATV.signed(m,job,AD.AUTH_GATE,AD.AUTH_RULES,'owner')
    need(art==m.verdict(job_id,AD.AUTH_GATE) and (art['by'],art['key_id'])==(source['by'],source['key_id'])
         and decision['time']<=art['time']<=_stamp(packet['issued_ns']),'foreign or stale art approval')
    budget,flight = _detached(m,source,packet['budget'],packet['preflight'])
    I.CEL.approved(None,m,selected)
    rows,units = I._job(m,project,job,art,budget['scope'])
    closure = I.CEL.closure_digest(m,job_id)
    body = _assemble(packet,envelope,budget,flight,job,source,art,rows,closure)
    I._binding(body,job,selected,records,closure,source,art,rows,units)
    if published_request is None:
        snapshot = I._journal(m,packet['store_head'])
    else:
        from studio import typed_settled_replay as TSR
        snapshot = TSR.prefix(m,project,job_id,selected,body,published_request)
    check_job(envelope,body,budget,flight,snapshot,time.time_ns())
    need(STORE.live_manifest(m).d==m.d and SG.stamp(m.trust)==stamp,
         'manifest or trust changed during automatic pre-request')
    return body


def _journal_stamp(doc,snapshot,head,envelope,decision):
    """Pin the first approved limit in every live RESERVE event, across budgets."""
    need(doc['mode']=='live' and doc['head']==snapshot['head']==head and G.hash_ok(head)
         and doc['identity']['project']==envelope['project'],'wrong envelope journal or stale head')
    stamp = G.digest([G.digest(envelope),decision['event'],decision['by'],decision['key_id']])
    rows = [e for e in doc['events'] if e['kind']=='RESERVE']
    need(len(rows)==len(snapshot['attempts']) and
         all(e['body']['provider_decision'].get(STAMP)==stamp for e in rows),
         'missing, changed or extended spending envelope in durable history')
    return stamp


def at_reservation(m,project,doc,snapshot,head,authorization,guard,body,*,packet=None):
    """Store.reserve only, under both locks, after normal guard and PRI verification.

    The returned pin belongs in provider_decision of the SAME reservation
    append. It conveys no authority and creates no second balance or write.
    """
    envelope,decision = _current(m,project,time.time_ns())
    stamp = SG.stamp(m.trust)
    token = _journal_stamp(doc,snapshot,head,envelope,decision)
    docs = {k:G.parse(guard[k],guard['pins'][k],k) for k in ('budget','preflight')}
    budget,flight = _detached(m,m.d['source'],docs['budget'],docs['preflight'])
    q = body['request']
    a = authorization
    need(a['project']==m.project==body['project'] and a['job_set']==body['job_set']
         and sorted(a['jobs'])==body['jobs'] and a['adapter']==body['adapter']
         and a['owner_art_event']==body['owner_art_event'] and a['source_event']==body['source_event']
         and a['closure_sha256']==body['closure_sha256'] and a['scope_sha256']==G.digest(q['scope'])
         and a['provider_request_sha256']==guard['pins']['request']==G.digest(q)
         and a['budget']['sha256']==G.digest(budget) and a['budget']['preflight_sha256']==G.digest(flight)
         and a['issued_ns']>=body['issued_ns'] and a['may_launch'] is False and a['provider_invoked'] is False
         and a['reservation']['attempt_id']==q['attempt_id']
         and a['reservation']['reserved_micro']==q['quote_micro']
         and a['reservation']['deadline_ns']<=envelope['expires_ns']
         and decision['time']<=_stamp(body['issued_ns']),'different spending scope or reservation')
    if m.verdict(body['id'],I.GATE) is None:
        from studio import provider_quote_input as Q
        Q.replay(m,project,packet,body,envelope,docs)
    else:
        need(packet is None,'cannot override an original signed pre-request')
    I.check_guard_binding(body,head,guard['request'],guard['ledger'],budget)
    need(STORE.live_manifest(m).d==m.d and SG.stamp(m.trust)==stamp,'manifest or trust changed at reservation')
    check_job(envelope,body,budget,flight,snapshot,time.time_ns())
    return token


def at_begin(m,project,doc,snapshot,head,authorization):
    """Confirm that the existing reservation remains covered before BEGIN.

    The reservation has already advanced the head. Never re-run a check
    requiring the prior position and never count the same reservation twice.
    """
    envelope,decision = _current(m,project,time.time_ns())
    _journal_stamp(doc,snapshot,head,envelope,decision)
    r = authorization['reservation']
    old = snapshot['attempts'][r['attempt_id']]
    need(old['authorization']==authorization and old['begin'] is None and old['terminal'] is None
         and not old['uncertain'] and authorization['source_event']==envelope['source_event']
         and time.time_ns()<r['deadline_ns']<=envelope['expires_ns'],'uncovered, expired or reused reservation')
    total,prior = _usage(snapshot,m.project,authorization['jobs'])
    need(total<=envelope['max_total_micro'] and set(prior)==set(authorization['jobs'])
         and all(v<=envelope['max_job_micro'] for v in prior.values()),
         'project spending envelope exceeded before begin')
