"""Read only a separately signed design retry quote on the rejected observation.

The original shared request still has to replay at its own pre-reservation
position. A retry is a separate work identity, never an ordinary PRI or an
executable request. Even an exact match leaves the private continuation held.
"""
import time

from studio import provider_quote_input as Q, typed_cast_retake as R

E, G, AD, I, need = Q.E, Q.G, Q.AD, Q.I, Q.need
GATE = Q.GATE
RULES = 'typed-design-retry-quote-1'
RULE = 'TDRQ-01'
OBSERVED = 'Rejected actor quote only. No reservation, execution or release.'


def _one(verdicts,pin,rejection):
    """No latest-wins replacement, duplicate or second open offer on a rejection."""
    offers = []
    for v in verdicts:
        if v.get('gate')!=GATE:
            continue
        here = v['artifact']==pin['id']
        if here or v.get('rule_version')==RULES:
            row, = v['evidence']
            binding = row['input']['binding']
            if here or binding['rejection_event']==rejection['event']:
                need(here and v['rule_version']==RULES and v['verdict']=='PASS'
                     and all(G.canon(v[k])==G.canon(pin[k]) for k in ('version','fp','sha256'))
                     and binding['rejection_event']==rejection['event'],
                     'stale, foreign or refused actor retry quote')
                offers.append(v)
    need(len(offers)<=1,'duplicate actor retry quote')
    return offers[0] if offers else None


def _evidence(offer):
    """Require the exact observation-specific wrapper before checking its signature."""
    need(offer.get('sig') and G.ident(offer.get('event')) and offer['rule_version']==RULES
         and offer['gate']==GATE and offer['verdict']=='PASS','missing signed retry quote')
    row, = offer['evidence']
    G.shape(row,'rule verdict observed input','signed retry quote')
    need(row['rule']==RULE and row['verdict']=='PASS' and row['observed']==OBSERVED,
         'wrong independent retry quote evidence')
    value = row['input']
    G.shape(value,'binding quote','signed retry terms')
    return value


def _scope(project,shared,before,after,envelope,published,journal,snapshot):
    """Derive exactly one identity from the already verified cast and durable history."""
    jobs,actors = R._cast(project,shared,before,after,envelope,published)
    who,pin,v = R._failed(before,actors)
    target = before['views'][who]['jobs']
    q = published['request']
    aid = q['attempt_id']
    old = snapshot['attempts'][aid]
    key = E.STORE.budget_key(published['position']['ledger'])
    auth = old['authorization']
    settlement, = [e for e in journal['events'] if e['kind']=='SETTLE'
                   and e['body']['attempt_id']==aid]
    need(G.ident(v['event']) and published['jobs']==jobs and old['key']==key
         and G.hash_ok(snapshot['head']) and snapshot['head']==journal['head']
         and journal['mode']=='live' and journal['identity']['project']==project['name']
         and G.hash_ok(settlement['hash']) and settlement['body']['status']=='completed'
         and settlement['body']['terminal_evidence_sha256']==old['terminal']['receipt_sha256']
         and old['terminal']['outcome']=='completed' and old['request_sha256']==G.digest(q)
         and auth['provider_request_sha256']==old['request_sha256'] and auth['jobs']==jobs
         and auth['reservation']['attempt_id']==aid and auth['reservation']['reserved_micro']==q['quote_micro']
         and E._stamp(settlement['time_ns'])<=Q.PA._signed_time(v),
         'rejection must follow the original complete settled cast')
    counts = R._history(snapshot,published,set(jobs),target=target)
    ledger = snapshot['ledgers'][key]
    # No other scoped work since the original settlement is supported without
    # independent evidence of a replacement and a different rejection.
    for prior in snapshot['attempts'].values():
        need(prior['terminal'] and prior['terminal']['outcome'] in ('completed','failed','refused')
             and not prior['uncertain'],'pending, capped or timed-out attempt requires handoff')
        a = prior['authorization']
        if set(a['jobs']).intersection(jobs):
            need(prior['key']==key and a['reservation']['ordinal']<=q['ordinal'],
                 'different budget or later cast attempt already consumed this scope')
    need(G.canon(ledger['rows'][:q['ordinal']-1])==G.canon(published['position']['ledger']['rows'])
         and ledger['rows'][q['ordinal']-1]['attempt_id']==aid
         and all(not E.STORE.pending(r) for l in snapshot['ledgers'].values() for r in l['rows']),
         'unresolved or changed original position')
    work = dict(format=RULES,project=project['name'],source_entity=who,jobs=target,
                observation=pin,rejection_event=v['event'],rejection_sha256=G.digest(v),
                cast_sha256=G.digest(before),published_sha256=G.digest(published),
                original_attempt=aid,settlement_sha256=settlement['hash'],
                envelope_sha256=G.digest(envelope),journal_sha256=G.digest(journal['identity']),
                budget_key=key)
    # A change in an unrelated journal row invalidates the signed position.
    # It cannot produce a different work key for the same rejection.
    attempt = max(counts[j] for j in target)+1
    digest = G.digest(work)
    return dict(work,store_head=snapshot['head'],work_sha256=digest,attempt=attempt,
                attempt_id=AD.attempt_id(digest,attempt))


def review_terms(quote,project,shared,before,after,envelope,published,journal,snapshot,
                 job,source,decision,now_ns):
    """Construct unsigned, observation-specific terms for an independent reviewer.

    This is never a reservation. Replay must still check the signature,
    independent identities, embedded documents and live commercial limits.
    """
    from copy import deepcopy
    binding = _scope(project,shared,before,after,envelope,published,journal,snapshot)
    p = Q._shape(quote,job,source,now_ns)
    need(quote['project']==binding['project'] and quote['envelope_event']==decision['event']
         and quote['source_scope_sha256']==published['source_scope_sha256']
         and G.canon(p['job_set'])==G.canon(published['job_set'])
         and p['adapter']==published['adapter'] and p['jobs']==binding['jobs']
         and p['attempt']==binding['attempt'] and p['source_event']==published['source_event']
         and p['owner_art_event']==published['owner_art_event']
         and p['envelope_sha256']==binding['envelope_sha256']
         and p['store_head']==snapshot['head']==binding['store_head']
         and G.canon(p['ledger'])==G.canon(snapshot['ledgers'][binding['budget_key']])
         and snapshot['last']<=p['issued_ns'],'changed job, actor, approval or position')
    value = deepcopy(dict(binding=binding,quote=quote))
    item = dict(artifact=deepcopy(binding['observation']),gate=GATE,rule_version=RULES,
                request_sha256=G.digest(value))
    return item,[dict(rule=RULE,verdict='PASS',observed=OBSERVED,input=value)]


def _check(binding,expected,published,envelope,body,budget,flight,snapshot,now_ns):
    """Pure comparison. The standard quote terms are never issued as an ordinary request."""
    need(G.canon(binding)==G.canon(expected) and binding['attempt_id'] not in snapshot['attempts']
         and body['jobs']==binding['jobs'] and body['attempt']==binding['attempt']
         and all(G.canon(body[k])==G.canon(published[k]) for k in
                 ('job_set','closure_sha256','adapter','source_event','source_scope_sha256',
                  'owner_art_event','owner_art_sha256','job_evidence_sha256')),
         'wrong rejection, attempt count, actor, approval or original work')
    pos,q = body['position'],body['request']
    need(pos['store_head']==snapshot['head']==binding['store_head']
         and snapshot['last']<=body['issued_ns'] and q['attempt_id'] not in snapshot['attempts']
         and G.canon(pos['ledger'])==G.canon(snapshot['ledgers'][binding['budget_key']])
         and G.canon(q['scope'])==G.canon(published['request']['scope']),
         'wrong retry position, terms or budget')
    E._ceiling(envelope,body,snapshot,now_ns)
    E._quote(body,budget,flight,now_ns)
    I.check_guard_binding(body,snapshot['head'],G.canon(q),G.canon(pos['ledger']),budget)
    Q._usage(body,budget)


def replay(m,project,shared,before,after,envelope,decision,published,journal,snapshot,result):
    """Only inside after_actor_check, between full original replay and the final reread."""
    from studio import art_terminal_verifier as AT, typed_cast_retake_inputs as RI, policy as PL
    from studio import chapter_advance as CA
    now = time.time_ns()
    need(G.canon(result)==G.canon(RI._proposal(project,shared,before,after,envelope,published,snapshot,now)),
         'expected current held actor proposal')
    who,pin,rejection = R._failed(before,R.TA.requirements(shared))
    offer = _one(m.d['verdicts'],pin,rejection)
    if offer is None:
        return result
    value = _evidence(offer)
    i = pin['id']
    records = m.d['artifacts']
    source = m.d['source']
    job = records[R.TD.JOB]
    need(E._current(m,project,now)==(envelope,decision) and PL.POLICY['human'][GATE]=='reviewer'
         and RI._pending(m,i) and m.verdict(i,R.GATE)==rejection and m.source_ok()
         and offer==AT.signed(m,records[i],GATE,RULES) and result['status']=='HELD'
         and result['retake']['jobs']==before['views'][who]['jobs'],
         'unsigned, stale or foreign retry or observation')
    R.TA._independent(m,records[R.TR.PACK],offer)
    Q.PA._distinct(offer,rejection)
    original = Q.prior(m,R.TD.JOB)
    need(original==AT.signed(m,job,Q.GATE,Q.RULES),'missing original signed cast quote')
    first = Q._value(original)['packet']
    art = AT.signed(m,job,AD.AUTH_GATE,AD.AUTH_RULES,'owner')
    local = set(records)|{o['id'] for st in project['stages'] for o in st.get('makes',())}
    packet = Q._bind_terms(offer,value['quote'],job,source,envelope,decision,art,local,now)
    flight = packet['preflight']
    need(G.canon(first['budget'])==G.canon(packet['budget'])
         and (flight['body']['id'],flight['body']['version'])!=
             (first['preflight']['body']['id'],first['preflight']['body']['version'])
         and Q.PA._signed_time(rejection)<=E._stamp(flight['body']['issued_ns'])
         and len({d['event'] for d in (offer,rejection,original,flight,first['preflight'])})==5,
         'new budget, reused event or stale retry preflight')
    E._journal_stamp(journal,snapshot,snapshot['head'],envelope,decision)
    item,rows = review_terms(value['quote'],project,shared,before,after,envelope,published,
                             journal,snapshot,job,source,decision,now)
    need(G.canon(rows)==G.canon(offer['evidence']) and item['request_sha256']==G.digest(value),
         'signed quote differs from the current scoped review request')
    expected = rows[0]['input']['binding']
    budget,preflight = E._detached(m,source,packet['budget'],flight)
    scope = published['request']['scope']
    selected = [r['id'] for r in scope['source_refs']+scope['execution_refs']]
    I.CEL.approved(None,m,selected)
    rows,units = I._job(m,project,job,art,scope)
    closure = I.CEL.closure_digest(m,R.TD.JOB)
    body = E._assemble(packet,envelope,budget,preflight,job,source,art,rows,closure)
    I._binding(body,job,selected,records,closure,source,art,rows,units)
    _check(value['binding'],expected,published,envelope,body,budget,preflight,snapshot,time.time_ns())
    held = CA.held('Scoped actor retry quote checked. Separate durable retry authority required.')
    return dict(result,holds=held['holds'],
                retake=dict(result['retake'],retry_quote_sha256=G.digest(offer),
                            retry_work_sha256=expected['work_sha256'],resume_eligible=False))
