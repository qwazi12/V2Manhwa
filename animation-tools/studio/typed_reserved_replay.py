"""Read a published typed cast request during independent evidence collection.

Only reconstruct the original signed input position. Never issue a decision,
advance the journal or qualify a return. Registered settlements always go
through the complete settled checker.
"""
import time

from studio import provider_request_input as I, provider_spending_envelope as E

G, STORE, need = I.G, I.STORE, I.need
PHASES = ('RESERVE', 'BEGIN', 'STARTED', 'TERMINAL', 'SETTLE')


def _decisions(row, guards, auth, body, reserved_ns):
    """The live producer still publishes only an explicitly signed empty ledger."""
    need(body['position']['ledger']['rows'] == [], 'unexpected prior charge or counter')
    _guard_pair(row,guards,auth,body,reserved_ns,dict(prior_spent_micro=0,
                active_reserved_micro=0,active_attempts=0,prior_quota_units=0,prior_credit_units=0))


def _guard_pair(row, guards, auth, body, reserved_ns, counters):
    """Compare issued and reserved decisions against independently replayed costs."""
    q, budget = body['request'], auth['budget']
    issued, reserved = row['issued_decision'], row['provider_decision']
    timeout = q['timeout_ms'] * 10**6
    need(body['issued_ns'] <= auth['issued_ns'] <= reserved_ns < auth['reservation']['deadline_ns']
         == auth['issued_ns'] + timeout <= body['expires_ns'], 'invalid reservation clock')
    G.shape(issued, 'format version guard status production_blocking may_launch may_reserve fixture '
            'provider_invoked actual_charge inputs provider project attempt_id scope_sha256 request_sha256 '
            'budget_id budget_version budget_sha256 preflight_sha256 readiness_sha256 signed_events '
            'trust_sha256 reservation counters', 'issued decision')
    need(issued['format'] == 'provider-decision-1' and G.integer(issued['version']) and issued['version'] == 1
         and issued['guard'] == G.VERSION and issued['status'] == 'ELIGIBLE_TO_RESERVE'
         and issued['production_blocking'] is True and issued['fixture'] is False
         and issued['may_reserve'] is True and issued['may_launch'] is False
         and issued['provider_invoked'] is False and issued['actual_charge'] == 'NOT_INVOKED',
         'refused, uncertain or foreign issued guard')
    need(issued['inputs'] == guards and issued['project'] == auth['project']
         and issued['provider'] == q['scope']['provider'] and issued['attempt_id'] == q['attempt_id']
         and G.canon(issued['reservation']) == G.canon(auth['reservation'])
         and issued['request_sha256'] == guards['request']
         and issued['scope_sha256'] == auth['scope_sha256']
         and issued['budget_id'] == budget['id'] and G.integer(issued['budget_version'],1)
         and issued['budget_version'] == budget['version'] and issued['budget_sha256'] == budget['sha256']
         and all(issued[k] == budget[k] for k in ('preflight_sha256','readiness_sha256',
                                                  'signed_events','trust_sha256')),
         'guard decision differs from the authorized request')
    need(G.canon(issued['counters']) == G.canon(counters),
         'unexpected prior charge or counter')
    need(G.hash_ok(reserved[E.STAMP]) and
         G.canon({k:v for k,v in reserved.items() if k != E.STAMP})
         == G.canon(dict(issued, reservation=dict(issued['reservation'], deadline_ns=reserved_ns + timeout))),
         'conflicting issued and reserved guard decisions')


def paint_history(project,jid,pins,jobs,approved,rows,*,requests,journal,scope_sha256,charge_ids,counters):
    """Compare one pending paint position against every earlier settlement.

    Metadata only. The caller must separately authenticate the signed request
    inputs, original owner scope, journal head, guard pins and live receipts.
    A matching history remains held and cannot enter the live reservation path.
    """
    return _paint_history(project,jid,pins,jobs,approved,rows,requests=requests,journal=journal,
                          scope_sha256=scope_sha256,charge_ids=charge_ids,counters=counters,published=True)


def paint_proposal(project,jid,pins,jobs,approved,rows,*,requests,journal,scope_sha256,charge_ids,counters):
    """Data-only comparison before the next request exists in the project.

    The pending body is the last entry in requests. The caller must authenticate
    that input and all historical evidence independently, as for paint_history.
    """
    return _paint_history(project,jid,pins,jobs,approved,rows,requests=requests,journal=journal,
                          scope_sha256=scope_sha256,charge_ids=charge_ids,counters=counters,published=False)


def _paint_history(project,jid,pins,jobs,approved,rows,*,requests,journal,scope_sha256,charge_ids,
                   counters,published):
    from finish import art_execution as AE
    from studio import typed_paint_charges as T
    try:
        need(type(rows) is list and rows and type(requests) is list and len(requests)==len(rows)+1,
             'One pending request and every previous paint receipt required.')
        rid,pending_body = requests[-1]
        ledger = pending_body['position']['ledger']
        if published:
            held = T.checked(project,jid,pins,jobs,approved,rows,request_id=rid,
                             ledger=ledger,charge_ids=charge_ids,counters=counters)
        else:
            need(type(pending_body['request']) is dict,'A complete proposed request is required.')
            held = T._compare(project,jid,pins,jobs,approved,rows,request_id=rid,
                              ledger=ledger,charge_ids=charge_ids,counters=counters,
                              unpublished=pending_body['request'])
        stages = [s for s in project['stages'] if any(T.C.applies(project,o) for o in s.get('makes',()))]
        need(len(stages)==(len(requests) if published else len(rows)),'Unexpected future paint request.')
        settlements = []
        # _series requires identical ordered tool inputs on all predecessors.
        # The proposed body must select that very same current tool roster.
        tools = T.C.TD.PRQ.TOOLS
        ids = stages[0]['inputs'][-len(tools):]
        expected = [I.AD.ref(T.C._current_pin(pins,t,k)) for t,k in zip(ids,tools,strict=True)]
        for n,(i,body) in enumerate(requests):
            q = body['request']
            if n<len(stages):
                need(i==stages[n]['id'] and pins[i]['sha256']==G.digest(q),'Different paint request pin.')
            need(G.refs(q['scope']['execution_refs'],'paint tools')=={r['id']:r for r in expected}
                 and G.canon(body['position']['ledger'])==G.canon(dict(ledger,rows=ledger['rows'][:n])),
                 'Different tools or historical ledger position.')
            if n<len(rows):
                s = T.PBS._ids(T.S.ROLE,i)[T.PBS.SETTLEMENT]
                settlements.append((pins[s],rows[n]['settlement']))
        target = T.S.prefix(jobs,pins[jid],approved,requests,settlements,journal,
                            project=project['name'],scope_sha256=scope_sha256)
        need(target['request_id']==rid,'Different next drawing request.')
        # Earlier unrelated completed work may precede the first quote.
        # Each paint attempt itself must occupy one contiguous complete cut.
        events = journal['events'][-len(PHASES)*len(rows):]
        for n,(receipt,(_,body)) in enumerate(zip(rows,requests[:-1],strict=True)):
            cut = events[n*len(PHASES):(n+1)*len(PHASES)]
            event = cut[0]
            record = event['body']
            auth = receipt['authorization']
            guards = record['guard_pins']
            scope = body['request']['scope']
            need(tuple(e['kind'] for e in cut)==PHASES
                 and event['hash']==receipt['settlement']['reservation_event_sha256']
                 and cut[-1]['hash']==receipt['settlement']['terminal_event_sha256']
                 and all(e['body']['attempt_id']==auth['reservation']['attempt_id'] for e in cut[1:])
                 and G.canon(record['authorization'])==G.canon(auth)
                 and set(guards)==set(AE.GUARD_KINDS) and all(G.hash_ok(h) for h in guards.values())
                 and all(auth[k]==scope[k] for k in ('executable_sha256','command_sha256')),
                 'Different journal reservation, drawing authority or guards.')
            if n==0:
                _decisions(record,guards,auth,body,event['time_ns'])
            else:
                prior = T._account(project,pins,rows[:n],body['position']['ledger'],charge_ids[:n])
                _guard_pair(record,guards,auth,body,event['time_ns'],prior)
        return held
    except (KeyError,IndexError,TypeError,AttributeError) as exc:
        raise ValueError('Incomplete serial paint reservation history.') from exc


def _cut(doc, current, body, auth, guards, *, cel=False, plate=False):
    """Exact unbroken suffix starting at the quoted head. No later work allowed."""
    from finish import art_authority_shape as AS, art_execution as AE
    need(type(cel) is bool and type(plate) is bool and not (cel and plate),
         'exactly one reservation profile required')
    AS.check(auth, expected_kind=I.CEL.JOB_KIND if cel else 'design-art-job-set')
    q, pos = body['request'], body['position']
    aid = q['attempt_id']
    need(doc['mode'] == 'live' and doc['identity']['project'] == body['project']
         and G.canon(STORE.scan(doc, doc['identity'], 'live', current['head'])) == G.canon(current)
         and aid in current['attempts'], 'stale or missing current live journal')
    attempt = current['attempts'][aid]
    n, = [i for i,e in enumerate(doc['events']) if e['hash'] == attempt['reserve_event']]
    tail = doc['events'][n:]
    phase = tuple(e['kind'] for e in tail)
    need(phase == PHASES[:len(phase)] and all(e['body']['attempt_id'] == aid for e in tail[1:])
         and not attempt['uncertain'] and (not attempt['terminal'] or attempt['terminal']['outcome'] == 'completed'),
         'conflicting or uncertain attempt history')
    event = tail[0]
    row, r = event['body'], auth['reservation']
    need(event['prev'] == pos['store_head'] and G.canon(row['authorization']) == G.canon(auth)
         and set(guards) == set(AE.GUARD_KINDS) and all(G.hash_ok(v) for v in guards.values())
         and row['guard_pins'] == guards and ('work_claims' in auth)==plate
         and guards['request'] == G.digest(q) == auth['provider_request_sha256']
         and guards['ledger'] == G.digest(pos['ledger'])
         and auth['scope_sha256'] == G.digest(q['scope'])
         and all(auth[k] == q['scope'][k] for k in ('executable_sha256','command_sha256'))
         and all(G.canon(auth[k]) == G.canon(body[k]) for k in
                 ('job_set','jobs','project','adapter','closure_sha256','owner_art_event','source_event'))
         and all(r[k] == q[k] for k in ('attempt_id','ordinal','quota_units','credit_units'))
         and r['reserved_micro'] == q['quote_micro'], 'foreign issued authorization or guard inputs')
    reserved = dict(r, started_ns=event['time_ns'], status='reserved', charged_micro=None,
                    charge_basis='pending', charge_evidence=None)
    need(G.canon(row['provider_ledger']) == G.canon(dict(pos['ledger'], rows=[reserved])),
         'foreign predecessor ledger or changed reservation')
    _decisions(row, guards, auth, body, event['time_ns'])
    before = dict(doc, events=doc['events'][:n], head=pos['store_head'])
    prior = STORE.scan(before, doc['identity'], 'live', pos['store_head'])
    I._position(body, prior)
    return prior, phase[-1]


def _issued(m, records, read, guard_ids, body, auth, role):
    """Verify current signed guard issuances without asking descendants to rerun."""
    from studio import art_terminal_verifier as AT, provider_attestation as PA
    from studio import provider_preflight_stage as PF, provider_quote_input as Q
    from studio import provider_readiness_stage as RD, typed_design_requests as TD
    rid = guard_ids['request']

    def signed(i, gate):
        proof = AT.signed(m, records[i], gate, gate+'-1')
        need(proof == m.verdict(i,gate), 'superseded guard issuance or review')
        return proof

    observation = signed(rid, PA.ISSUE)
    flight = read(guard_ids['preflight'])
    issue = signed(rid, PF.ISSUE)
    need(issue['evidence'][0]['preflight'] == flight, 'changed independent preflight')
    Q._match(Q.packet_for(m,body)['preflight'], flight, Q.prior(m,body['id']), observation, time.time_ns())
    ids = I.CEL.selected(records[guard_ids['preflight']])
    need(ids[0] == rid and tuple(records[i]['kind'] for i in ids[1:]) == PA.KINDS
         and G.refs(flight['body']['evidence_refs'],'preflight') == {i:AT.full(records[i]) for i in ids[1:]},
         'wrong preflight observations')
    for i in ids[1:]:
        PA._distinct(signed(i,records[i]['kind']+'-review'), observation)
        need(read(i)['issuance_sha256'] == G.digest(observation), 'changed observation issuer')
    prior = rid
    for kind in RD.KINDS:
        i = RD._id(role, rid, kind)
        proof = signed(prior, RD.ISSUE)
        doc = read(i)
        if kind == RD.READY:
            need(i == guard_ids['readiness'] and doc == proof['evidence'][0]['input']['payload']
                 and doc['body']['evidence_refs'] == [AT.full(records[prior])],
                 'foreign readiness evidence')
        else:
            PA._distinct(signed(i,RD.REVIEW[kind]), proof)
            if kind == RD.EXECUTOR:
                need(G.canon(doc) == G.canon(proof['evidence'][0]['input']['payload']),
                     'changed executor observation')
            else:
                need(doc['issuance_sha256'] == G.digest(proof), 'changed readiness issuer')
        prior = i
    for name in ('budget','preflight','readiness'):
        signed_body = read(guard_ids[name])['body']
        G.document(signed_body, 'provider-'+name+'-1', m.project, auth['issued_ns'])
        G.bounded_window(signed_body, auth['issued_ns'], body['request']['timeout_ms'])


def pending(m, project, job_id, selected, body, request_id, current):
    """Return just the prior snapshot, or None to require full settled replay."""
    from finish import art_execution as AE
    from studio import art_terminal_verifier as AT, art_executor_runtime as RT
    from studio import provider_settlement_stage as PBS, provider_terminal_stage as PT
    from studio import provider_readiness_stage as RD
    from studio import typed_return_requests as TR, typed_settled_replay as TSR
    TD = TR.TD
    context = TD.PRQ._READBACK.get()
    need(context and context[0] == m.path and context[1] is project
         and job_id == body['id'] and current['head'] != body['position']['store_head'],
         'only an existing shared cast request in published replay')
    records = m.d['artifacts']
    actor = job_id != TD.JOB
    role = TD.ROLE
    from studio import typed_cel_settlement as TCS
    from studio import typed_plate_settlement as TPS
    plate = actor and TPS.is_request(project,request_id)
    cel = actor and TCS.is_request(project,request_id)
    if actor:
        from studio import typed_component_lineage as TCL
        graph,pair,_ = (TCS if cel else TPS if plate else TCL).scope(project,request_id,settled=False)
        role = graph[0][request_id]['makes'][0]['role']
        need(pair['job_set']==job_id and graph[0][request_id]['inputs']==selected,
             'foreign actor job or parents')
    ids = PBS._ids(role, request_id)
    if ids[PBS.SETTLEMENT] in records:
        return None  # no fallback from the completed evidence path
    need(not any(a.get('kind') == PBS.SETTLEMENT and ids[PBS.AUTH] in I.CEL.selected(a)
                 for a in records.values()), 'foreign settlement for the same authorization')
    stamp = E.SG.stamp(m.trust)
    home = TD._home({s['id']:s for s in project['stages']})
    if not actor:
        graph = TR._graph(project,home)
    by,_,_,anc,_,_ = graph
    aid = ids[PBS.AUTH]
    st = by[aid]
    need(AE.validate_inputs(st,by,st['inputs'],home)
         and st['inputs'][:2] == [job_id,request_id]
         and (pair['authorization']==aid if actor else TD.verify_declaration(project,by[st['needs'][1]]))
         and I.CEL.selected(records[request_id]) == selected,
         'wrong shared cast producer or current authorization')
    guard_ids = dict(zip(AE.GUARD_KINDS, st['inputs'][1:]))
    guards = {k:records[i]['sha256'] for k,i in guard_ids.items()}
    need(all(records[i]['kind'] == AE.GUARD_KINDS[k] for k,i in guard_ids.items()),
         'wrong guard role')
    doc, snapshot = STORE.Store(m,'live')._load(current['head'])
    need(snapshot == current, 'reservation changed during readback')
    attempt = current['attempts'][body['request']['attempt_id']]
    auth = attempt['authorization']
    prior, phase = _cut(doc,current,body,auth,guards,cel=cel,plate=plate)
    if phase in ('RESERVE','BEGIN'):
        need(time.time_ns() < auth['reservation']['deadline_ns'],
             'expired pending reservation requires independent reconciliation')
    def declared(worker,stage):
        if actor:
            return (stage['makes'][0]['request_role']==role and
                    worker.validate_inputs(stage,by,stage['inputs'],home))
        return worker.verify_declaration(project,stage)
    ex = RD._id(role,request_id,RD.EXECUTOR)
    start = RT.proposal(st,by[ex])['id']
    roots = [aid]
    # Use only already-durable steps. A registered observation can legitimately
    # precede its journal event. Its own gate must still witness that event.
    if attempt['started']:
        need(declared(RT,by[start]), 'foreign start producer')
        roots.append(start)
    if attempt['terminal']:
        need(declared(PT,by[ids[PBS.TERMINAL]]), 'foreign terminal producer')
        roots.extend([ids[PBS.CONTENT],ids[PBS.TERMINAL]])
    if phase == 'SETTLE':
        need(declared(PBS,by[ids[PBS.CHARGE]]), 'foreign charge producer')
        roots.append(ids[PBS.CHARGE])
    pins,refs = TSR._records(m,project,graph,roots,actor=actor)

    def read(i):
        p = m.file(i)
        need(p.suffix == '.json', 'only registered metadata may be read')
        return G.parse(p.read_bytes(),pins[i]['sha256'],'reserved request metadata')

    need(G.canon(auth) == G.canon(read(aid)), 'authorization differs from durable record')
    AT.auth_current(m,auth,aid)
    if plate:
        TPS.claims(m,project,graph,request_id,pins,auth,prior)
    entry = AE.EXECUTOR_ENROLLED.get(auth['adapter'])
    need(auth['job_set'] == pins[job_id] and type(entry) is dict and set(entry) == {'identity','backend'}
         and entry['identity']['fixture'] is False and getattr(entry['backend'],'fixture',True) is False
         and entry['identity']['attestation'] == AT.full(records[ex])
         and (not attempt['begin'] or entry['identity'] == attempt['begin']['backend']),
         'wrong job or isolated executor')
    TSR._guards(m,project,body,job_id,doc,current,current['head'],prior,guards,guard_ids,auth,read,records,stamp)
    _issued(m,records,read,guard_ids,body,auth,role)
    for i,gate in ((start,RT.REVIEW),(ids[PBS.CONTENT],PT.REVIEW[PBS.CONTENT]),
                   (ids[PBS.TERMINAL],PT.REVIEW[PBS.TERMINAL]),(ids[PBS.CHARGE],PBS.REVIEW[PBS.CHARGE])):
        if i in roots:
            need(AT.signed(m,records[i],gate,gate+'-1') == m.verdict(i,gate),
                 'superseded independent process evidence')
    if attempt['started']:
        need(attempt['started']['receipt'] == AT.full(records[start])
             and attempt['started']['receipt_sha256'] == pins[start]['sha256'],
             'different durable process receipt')
    if attempt['terminal']:
        terminal = read(ids[PBS.TERMINAL])
        need(terminal['delivery_evidence'] == pins[ids[PBS.CONTENT]], 'changed delivery evidence')
        AT.runtime_binding(m,auth,records[ids[PBS.TERMINAL]],terminal,
                           {k:attempt[k] for k in ('begin','started','terminal')})
    if phase == 'SETTLE':
        charge = read(ids[PBS.CHARGE])
        proof = PBS._proof(charge,pins[ids[PBS.CHARGE]])
        need(charge['budget_key'] == AT.budget_key(auth)
             and all(charge[k] == auth[k] for k in ('project','provider_request_sha256','authorization_sha256'))
             and G.canon({k:v for k,v in doc['events'][-1]['body'].items() if k != 'provider_ledger'})
                 == G.canon(dict(proof,budget_key=AT.budget_key(auth))),
             'different durable charge')
        TSR._receipts(project,request_id,selected,pins,read(job_id),auth,read(ids[PBS.CONTENT]),charge,actor=actor,manifest=m)
    need(AT.refs(m,roots) == refs and STORE.live_manifest(m).d == m.d and m.source_ok()
         and E.SG.stamp(m.trust) == stamp and I._journal(m,current['head']) == current,
         'changed source, authority, journal or evidence')
    return prior
