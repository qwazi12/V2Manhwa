"""Read an independent, detached quote on the original approved job.

The quote scheduler, source owner and preflight reviewer have separate
identities. The scheduler binds explicit terms and the two existing signed
documents. Only the studio constructs the request. Detached account evidence
does not approve any local artifact. The live guard still requires a fresh
preflight backed by the published request's three reviewed observations.
"""
from copy import deepcopy
import time

from studio import provider_spending_envelope as E, provider_attestation as PA

G, I, AD, need = E.G, E.I, E.AD, E.need
GATE = 'provider-quote-input'
RULES = GATE+'-1'
RULE = 'PQI-01'
FIELDS = 'format project source_scope_sha256 envelope_event packet'
OBSERVED = 'Detached job quote only. Live observations and reservation remain required.'


def prior(m,job_id):
    """Choose exactly one current decision before inspecting its outcome.

    A refusal or malformed signed PRI never silently falls back to a quote.
    Both paths separately verify the signature and replay all current inputs.
    """
    rows = [v for v in (m.verdict(job_id,I.GATE),m.verdict(job_id,GATE)) if v is not None]
    need(len(rows)==1,'one current signed pre-request or independent job quote required')
    need(type(rows[0]) is dict and rows[0].get('gate') in (I.GATE,GATE)
         and rows[0].get('verdict')=='PASS','current quote or signed input refused')
    return rows[0]


def _identity(doc):
    return dict(by=doc['signer'],key_id=doc['key_id'],event=doc['event'])


def _shape(value,job,source,now_ns):
    G.shape(value,FIELDS,'independent job quote')
    p = value['packet']
    G.shape(p,E.TERMS,'explicit scheduling terms')
    need(value['format']==RULES and G.ident(value['envelope_event'])
         and source['authorised'] is True and value['project']==source['scope']['identity']['project']
         and value['source_scope_sha256']==G.digest(source['scope'])
         and p['format']==E.PACKET and source['event']==p['source_event']
         and job['draft'] is False and G.canon(p['job_set'])==G.canon(AD.pin(job))
         and G.hash_ok(p['envelope_sha256']) and G.hash_ok(p['store_head'])
         and G.ident(p['owner_art_event']) and AD.ident(p['adapter'])
         and p['adapter'] not in ('dry_run','not_enrolled'),
         'wrong project, source, job, envelope or adapter')
    need(type(p['jobs']) is list and p['jobs'] and all(G.hash_ok(j) for j in p['jobs'])
         and p['jobs']==sorted(set(p['jobs'])) and G.integer(p['attempt'],1)
         and p['attempt']<=AD.HARD_MAX_ATTEMPTS and G.integer(p['timeout_ms'],1)
         and p['timeout_ms']<=G.MAX_TIMEOUT_MS and G.integer(p['credit_units'])
         and G.integer(p['quota_units'],1) and G.integer(now_ns)
         and G.integer(p['issued_ns']) and G.integer(p['expires_ns'])
         and p['issued_ns']<=now_ns<p['expires_ns'],'missing, invalid or stale schedule')
    G.bounded_window(p,now_ns,p['timeout_ms'])
    G.shape(p['ledger'],I.LEDGER_FIELDS,'complete scheduled ledger')
    for name in ('budget','preflight'):
        d = p[name]
        kind = 'provider-'+name
        G.shape(d,'body signer key_id event signature',kind)
        need(G.ident(d['event']) and G.ident(d['signer']) and type(d['key_id']) is str
             and d['key_id'] and type(d['signature']) is str and d['signature'],
             'missing signed provider document')
        body = d['body']
        G.shape(body,I.PDR.FIELDS[kind],kind)
        G.document(body,kind+'-1',value['project'],now_ns)
        need(body['issued_ns']<=p['issued_ns'] and body['expires_ns']>=p['expires_ns'],
             'job terms fall outside the signed documents')
    b,f = p['budget']['body'],p['preflight']['body']
    scope = b['scope']
    need(now_ns-f['issued_ns']<=G.MAX_AGE_NS and b['project']==scope['project']
         and f['scope_sha256']==G.digest(scope)
         and f['provider']==scope['provider'] and AD.ref(job) in scope['source_refs']
         and type(p['ledger']['rows']) is list and
         G.canon(dict(p['ledger'],rows=[]))==G.canon(E.STORE.base_ledger(b,scope)),
         'wrong scope, job or budget ledger')
    refs = G.refs(f['evidence_refs'],'detached account observations')
    need(len(refs)==3 and {r['kind'] for r in refs.values()}==set(PA.KINDS)
         and all(not r['draft'] for r in refs.values()),'three original account observations required')
    return p


def conditional_item(value,job,source,now_ns):
    """Unsigned conditional review entry on the job. Grants no permission."""
    _shape(value,job,source,now_ns)
    return dict(artifact=AD.pin(job),gate=GATE,rule_version=RULES,request_sha256=G.digest(value))


def evidence(value,job,source,now_ns):
    _shape(value,job,source,now_ns)
    return [dict(rule=RULE,verdict='PASS',observed=OBSERVED,input=deepcopy(value))]


def _value(v):
    need(v['gate']==GATE and v['rule_version']==RULES and v['verdict']=='PASS'
         and type(v['evidence']) is list and len(v['evidence'])==1,
         'missing or refused independent job quote')
    row, = v['evidence']
    G.shape(row,'rule verdict observed input','independent job quote verdict')
    need(row['rule']==RULE and row['verdict']=='PASS' and row['observed']==OBSERVED,
         'wrong independent job quote verdict')
    return row['input']


def _binding(v,job,source,envelope,grant,art,local_ids,now_ns):
    value = _value(v)
    return _bind_terms(v,value,job,source,envelope,grant,art,local_ids,now_ns)


def _bind_terms(v,value,job,source,envelope,grant,art,local_ids,now_ns):
    """Check terms inside an independently verified signed evidence schema."""
    p = _shape(value,job,source,now_ns)
    budget,flight = p['budget'],p['preflight']
    need(grant['event']==value['envelope_event'] and G.digest(envelope)==p['envelope_sha256']
         and art['event']==p['owner_art_event'] and all(
             (d['by'],d['key_id'])==(source['by'],source['key_id'])
             for d in (grant,art,_identity(budget))),
         'changed envelope, art grant or budget owner')
    PA._distinct(v,source)
    PA._distinct(_identity(flight),source)
    PA._distinct(v,_identity(flight))
    events = [d['event'] for d in (source,grant,art,budget,flight,v)]
    need(all(G.ident(e) for e in events) and len(set(events))==len(events),
         'reused signed event in detached quote')
    need(PA._signed_time(source)<=PA._signed_time(grant)<=PA._signed_time(art)
         <=E._stamp(flight['body']['issued_ns'])<=E._stamp(p['issued_ns'])
         <=PA._signed_time(v)<=E._stamp(now_ns)
         and envelope['issued_ns']<=min(d['body']['issued_ns'] for d in (budget,flight)),
         'quote predates owner scope, signed before issue or signed in the future')
    # A detached preflight attests the issuer's prior, external observations.
    # Its references cannot be any local record or proposed stage output.
    need(not {r['id'] for r in flight['body']['evidence_refs']}.intersection(local_ids),
         'the quote may not depend on the request or its downstream evidence')
    return p


def _usage(body,budget):
    """Refuse exhausted cumulative limits early, before writing the request.

    E.automatic has compared the whole ledger against a durable scan and
    rejected unresolved rows. The real guard must check it again under lock.
    """
    q = body['request']
    rows = body['position']['ledger']['rows']
    for field,limit in (('quota_units','max_quota_units'),('credit_units','max_credit_units'),
                        ('charged_micro','max_total_micro')):
        proposed = q['quote_micro'] if field=='charged_micro' else q[field]
        need(all(G.integer(r[field],int(field=='quota_units')) for r in rows)
             and sum(r[field] for r in rows)+proposed<=budget[limit],
             'insufficient signed cumulative budget, quota or credits')


def _verified(m,project,job_id,selected,*,published_request=None):
    from studio import art_terminal_verifier as ATV, policy as PL, manifest as M
    need(type(m) is M.Manifest and m.trust==E.SG.PINNED.resolve() and not m._held
         and PL.POLICY['human'].get(GATE)=='reviewer'
         and PL.POLICY['human'].get(I.GATE)=='owner','ordinary pinned quote policy required')
    stamp = E.SG.stamp(m.trust)
    job = m.d['artifacts'][job_id]
    v = prior(m,job_id)
    need(v['gate']==GATE and v==ATV.signed(m,job,GATE,RULES,'reviewer'),
         'current independent job quote signature required')
    envelope,grant = E._current(m,project,time.time_ns())
    art = ATV.signed(m,job,AD.AUTH_GATE,AD.AUTH_RULES,'owner')
    local = set(m.d['artifacts'])|{o['id'] for st in project['stages'] for o in st.get('makes',())}
    packet = _binding(v,job,m.d['source'],envelope,grant,art,local,time.time_ns())
    # The sole constructor verifies both detached signatures, job lineage,
    # selected sources, current owner approvals, the price and live position.
    if published_request is None:
        body = E.automatic(m,project,job_id,selected,packet)
    else:
        body = E._automatic(m,project,job_id,selected,packet,published_request=published_request)
    _usage(body,packet['budget']['body'])
    need(E.STORE.live_manifest(m).d==m.d and E.SG.stamp(m.trust)==stamp,
         'manifest or trust changed during quote replay')
    return body


def verified(m,project,job_id,selected):
    """Called by the ordinary PRI verifier only for a current quote decision."""
    try:
        return _verified(m,project,job_id,selected)
    except (AttributeError,KeyError,IndexError,OSError,TypeError,ArithmeticError,SystemExit) as exc:
        raise ValueError('missing or invalid independent job quote evidence') from exc


def packet_for(m,body):
    """Get the receipt input after PRI verification on this same snapshot."""
    v = prior(m,body['id'])
    if v['gate']==I.GATE:
        return None
    return deepcopy(_value(v)['packet'])


def input_digest(m,body):
    """Preserve signed PRI receipts. Pin the scheduler event for automatic ones."""
    packet = packet_for(m,body)
    digest = E.input_digest(body,packet)
    if packet is None:
        return digest
    return G.digest(dict(input_sha256=digest,quote_verdict=prior(m,body['id'])))


def _match(early,late,quote,observation,now_ns):
    """Only the signed observation identities, references and windows may change."""
    first,last = early['body'],late['body']
    for f in (first,last):
        G.shape(f,I.PDR.FIELDS['provider-preflight'],'signed preflight')
        G.document(f,'provider-preflight-1',first['project'],now_ns)
        need(now_ns-f['issued_ns']<=G.MAX_AGE_NS,'stale detached or live preflight')
    varying = {'id','version','issued_ns','expires_ns','evidence_refs'}
    need(all(G.canon(first[k])==G.canon(last[k]) for k in first if k not in varying),
         'live account, quote, charge cap, availability or usage differs from the original')
    observed_ns = observation['evidence'][0]['input']['issued_ns']
    need((first['id'],first['version'])!=(last['id'],last['version'])
         and early['event']!=late['event'] and G.integer(observed_ns)
         and first['issued_ns']<=observed_ns<=last['issued_ns']
         and PA._signed_time(quote)<=PA._signed_time(observation)<=E._stamp(last['issued_ns']),
         'distinct, current preflight after the request observations required')
    PA._distinct(_identity(late),quote)
    PA._distinct(_identity(late),observation)
    PA._distinct(_identity(early),observation)
    PA._distinct(observation,quote)
    before = G.refs(first['evidence_refs'],'detached preflight')
    after = G.refs(last['evidence_refs'],'live preflight')
    need(not before.keys() & after.keys() and all(
         len(rows)==3 and {r['kind'] for r in rows.values()}==set(PA.KINDS)
         and all(not r['draft'] for r in rows.values()) for rows in (before,after)),
         'distinct live request-bound observations required')


def replay(m,project,packet,body,envelope,docs):
    """Live reservation only, after full provider guard + PA.check_preflight.

    Revalidate the original packet independently of the later observations.
    Both preflights must still cover the attempt. Never use a late preflight
    to create a request, refresh an expired quote or increase its cap.
    """
    from studio import art_terminal_verifier as ATV
    scope = body['request']['scope']
    selected = [r['id'] for r in scope['source_refs']+scope['execution_refs']]
    need(G.canon(body)==G.canon(verified(m,project,body['id'],selected))
         and G.canon(packet)==G.canon(packet_for(m,body)),'changed original quote or request input')
    E._replay(packet,body,envelope,dict(budget=docs['budget'],preflight=packet['preflight']))
    raw = docs['preflight']
    budget,live = E._detached(m,m.d['source'],docs['budget'],raw)
    PA._distinct(_identity(raw),m.d['source'])
    E._quote(body,budget,live,time.time_ns())
    request, = [a for a in m.d['artifacts'].values() if a['kind']=='provider-request'
                and a['sha256']==G.digest(body['request'])]
    observed = ATV.signed(m,request,PA.ISSUE,PA.ISSUE_RULES,'reviewer')
    need(observed==m.verdict(request['id'],PA.ISSUE),'provider observation was superseded')
    _match(packet['preflight'],raw,prior(m,body['id']),observed,time.time_ns())
