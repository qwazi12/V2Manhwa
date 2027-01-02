"""Read an issued typed cast request at its original signed position.

Only published metadata replay uses this path. No reservation, execution,
staging or source permission is issued here. The live journal remains current.
"""
from pathlib import Path
import time

from studio import provider_request_input as I, provider_spending_envelope as E

G, STORE, need = I.G, I.STORE, I.need


def _cut(doc,current,body,auth,guards,settled):
    """Project the unique predecessor of the witnessed RESERVE in a scanned Store."""
    q,pos = body['request'],body['position']
    aid = q['attempt_id']
    need(doc['mode']=='live' and doc['head']==current['head'] and aid in current['attempts'],
         'missing live reservation for this attempt')
    attempt = current['attempts'][aid]
    n, = [n for n,e in enumerate(doc['events']) if e['kind']=='RESERVE'
          and e['hash']==settled['reservation_event_sha256']]
    reserve = doc['events'][n]
    row = reserve['body']
    ledger = row['provider_ledger']
    proof, = [e for e in doc['events'][n+1:] if e['kind']=='SETTLE' and e['body']['attempt_id']==aid]
    need(reserve['prev']==pos['store_head'] and reserve['hash']==attempt['reserve_event']
         and proof['hash']==settled['terminal_event_sha256']
         and settled['attempt_id']==auth['reservation']['attempt_id']==aid
         and settled['authorization_sha256']==auth['authorization_sha256']
         and G.canon(attempt['authorization'])==G.canon(auth)==G.canon(row['authorization'])
         and attempt['begin'] and attempt['started'] and attempt['terminal'] and not attempt['uncertain']
         and attempt['terminal']['outcome']==proof['body']['status']=='completed'
         and proof['body']['terminal_evidence_sha256']==attempt['terminal']['receipt_sha256']
         and proof['body']['terminal_evidence_sha256']==settled['terminal_attestation']['sha256'],
         'stale or incomplete durable execution and settlement')
    need(attempt['guard_pins']==guards==row['guard_pins']
         and all(row[k]['inputs']==guards and row[k]['request_sha256']==guards['request']
                 and row[k]['scope_sha256']==auth['scope_sha256'] for k in ('issued_decision','provider_decision'))
         and G.digest(q)==auth['provider_request_sha256']==attempt['request_sha256']==guards['request']
         and G.digest(pos['ledger'])==guards['ledger']
         and G.canon(dict(ledger,rows=ledger['rows'][:-1]))==G.canon(pos['ledger'])
         and ledger['rows'][-1]['attempt_id']==aid
         and all(auth[k]==body[k] for k in ('job_set','jobs','project','adapter','closure_sha256',
                                            'owner_art_event','source_event'))
         and auth['scope_sha256']==G.digest(q['scope'])
         and all(auth['reservation'][k]==q[k] for k in ('ordinal','quota_units','credit_units'))
         and auth['reservation']['reserved_micro']==q['quote_micro']
         and body['issued_ns']<=auth['issued_ns']<=reserve['time_ns']<body['expires_ns'],
         'wrong original request, position, guard bytes or work scope')
    before = dict(doc,events=doc['events'][:n],head=pos['store_head'])
    prior = STORE.scan(before,doc['identity'],'live',pos['store_head'])
    I._position(body,prior)
    return prior


def _scope(project,request_id,*,actor):
    if actor:
        from studio import typed_cel_settlement as TCS
        if TCS.is_request(project,request_id):
            return TCS.scope(project,request_id,settled=True)
        from studio import typed_plate_settlement as TPS
        if TPS.is_request(project,request_id):
            return TPS.scope(project,request_id,settled=True)
        from studio import typed_component_lineage as TCL
        return TCL.scope(project,request_id)
    from studio import typed_return_requests as TR
    home = TR.TD._home({s['id']:s for s in project['stages']})
    graph = TR._graph(project,home)
    ids,owners,rid = TR._selection(project,graph)
    TR._start_guard(graph,ids,owners)
    need(rid==request_id,'foreign shared request')
    return graph,ids,owners


def _records(m,project,graph,roots,*,actor):
    if actor:
        from studio import typed_component_lineage as TCL
        return TCL.records(m,project,graph,roots)
    from studio import typed_return_requests as TR, typed_layout_discovery as D
    from studio import art_terminal_verifier as AT
    by,_,_,anc,_,_ = graph
    records = m.d['artifacts']
    sids = set(roots).union(*(anc[s] for s in roots))
    need(not any(TR.RUN.media_stage(by[s]) for s in sids if 'run' in by[s]),
         'private ancestry cannot be read here')
    pins, products, index = D._records_for(graph,sids,roots,records,m.d['source'])
    refs = AT.refs(m,roots)
    for i in products:
        stage = by[index[i][0]]
        p = m.file(i)
        need(p == p.resolve() and p.is_file() and p.stat().st_nlink == 1
             and Path(records[i]['path']).parts[2].startswith(D.LN.key_of(stage,records[i])+'-')
             and D.LN.proven(m,i,stage), 'changed published metadata ancestry')
    return pins,refs


def _receipts(project,rid,selected,pins,jobs,auth,content,charge,*,actor,manifest=None):
    if actor:
        from studio import typed_cel_settlement as TCS
        if TCS.is_request(project,rid):
            from studio import typed_paint_sequence as paint
            if manifest is not None and sum(j['disposition']==paint.C.PAINT for j in jobs['jobs'])>paint.LIMIT:
                # Only a historical journal comparison, never a return roster.
                return TCS._published_first(manifest,project,rid,selected,pins,jobs,auth,content,charge)
            return TCS.receipts(project,rid,selected,pins,jobs,auth,content,charge)
        from studio import typed_plate_settlement as TPS
        if TPS.is_request(project,rid):
            return TPS.receipts(project,rid,selected,pins,jobs,auth,content,charge)
        from studio import typed_component_lineage as TCL
        return TCL.receipts(project,rid,selected,pins,jobs,auth,content,charge)
    from studio import typed_return_requests as TR
    return TR._receipts(project,jobs,auth,content,charge)


def prefix(m,project,job_id,selected,body,request_id):
    """Inside signed input verification, before the downstream gates replay."""
    from finish import art_execution as AE
    from studio import typed_return_requests as TR, art_terminal_verifier as AT
    TD = TR.TD
    from studio import typed_cel_settlement as TCS
    from studio import typed_plate_settlement as TPS
    actor = job_id!=TD.JOB
    plate = actor and TPS.is_request(project,request_id)
    need(job_id==body['id'] and request_id in m.d['artifacts']
         and (not actor or TD.SAS.SOURCE in selected or TCS.is_request(project,request_id) or plate),
         'published original design, drawing or environment request required')
    current = I._journal(m,None)
    if body['position']['store_head']==current['head']:
        return current
    from studio import typed_reserved_replay as RR
    pending = RR.pending(m,project,job_id,selected,body,request_id,current)
    if pending is not None:
        return pending

    stamp = E.SG.stamp(m.trust)
    graph,ids,owners = _scope(project,request_id,actor=actor)
    by,_,_,anc,_,_ = graph
    records = m.d['artifacts']
    need(ids['job_set']==job_id and I.CEL.selected(records[request_id])==selected==by[request_id]['inputs'],
         'foreign or changed published request')
    role = by[request_id]['makes'][0]['role']
    pins,refs = _records(m,project,graph,list(ids.values()),actor=actor)

    def read(i):
        p = m.file(i)
        need(p.suffix=='.json','expected registered metadata')
        return G.parse(p.read_bytes(),pins[i]['sha256'],'settled request metadata')

    inputs = by[owners[ids['authorization']]]['inputs']
    need(inputs[:2]==[job_id,request_id] and len(inputs)==1+len(AE.GUARD_KINDS),
         'wrong selected authorization parents')
    guard_ids = dict(zip(AE.GUARD_KINDS,inputs[1:]))
    guards = {k:pins[i]['sha256'] for k,i in guard_ids.items()}
    need(all(pins[i]['kind']==AE.GUARD_KINDS[k] for k,i in guard_ids.items()),
         'different approved guard kinds')
    auth = read(ids['authorization'])
    AT.auth_current(m,auth,ids['authorization'])
    need(auth['job_set']==pins[job_id],'different authorized job set')
    for name,gate in TR.SIGNED.items():
        need(AT.signed(m,records[ids[name]],gate,gate+'-1')==m.verdict(ids[name],gate),
             'superseded shared design evidence')
    charge,settled,terminal = (read(ids[k]) for k in ('charge_evidence','settlement_attestation','terminal_attestation'))
    entry = AE.EXECUTOR_ENROLLED.get(auth['adapter'])
    need(type(entry) is dict and set(entry)=={'identity','backend'} and entry['identity']==terminal['backend']
         and entry['identity']['fixture'] is False and getattr(entry['backend'],'fixture',True) is False,
         'unavailable or different isolated executor')
    _receipts(project,request_id,selected,pins,read(job_id),auth,read(ids['terminal_evidence']),charge,actor=actor,manifest=m)
    head = TR._journal(m,auth,settled,charge,terminal,pins,ids)
    need(head==current['head'],'journal changed during reconciliation')
    doc,_ = STORE.Store(m,'live')._load(head)
    prior = _cut(doc,current,body,auth,guards,settled)
    if plate:
        TPS.claims(m,project,graph,request_id,pins,auth,prior)
    reservation, = [e for e in doc['events'] if e['hash']==settled['reservation_event_sha256']]
    RR._decisions(reservation['body'],guards,auth,body,reservation['time_ns'])
    RR._issued(m,records,read,guard_ids,body,auth,role)

    _guards(m,project,body,job_id,doc,current,head,prior,guards,guard_ids,auth,read,records,stamp)
    need(AT.refs(m,list(ids.values()))==refs and STORE.live_manifest(m).d==m.d and m.source_ok()
         and E.SG.stamp(m.trust)==stamp and I._journal(m,head)==current,
         'journal, source, evidence or trust changed during historical replay')
    return prior


def _guards(m,project,body,job_id,doc,current,head,prior,guards,guard_ids,auth,read,records,stamp):
    from studio import art_terminal_verifier as AT, provider_quote_input as Q
    from studio import typed_design_requests as TD
    # Both ordinary position outputs require the current signed quote packet.
    # The live preflight is a separate, later observation than the quoted one.
    envelope,decision = E._current(m,project,time.time_ns())
    E._journal_stamp(doc,current,head,envelope,decision)
    total,spent = E._usage(current,m.project,body['jobs'])
    need(total<=envelope['max_total_micro'] and all(spent[j]<=envelope['max_job_micro'] for j in body['jobs']),
         'current project or job spending exceeds the original envelope')
    packet = Q.packet_for(m,body)
    need(packet is not None and AT.signed(m,records[job_id],Q.GATE,Q.RULES)==Q.prior(m,job_id),
         'signed quote behind both published positions required')
    budget = read(guard_ids['budget'])
    E._replay(packet,body,envelope,dict(budget=budget,preflight=packet['preflight']))
    for key,kind in (('budget',TD.PP.BUDGET),('ledger',TD.PP.LEDGER)):
        need(G.sha(TD.PP.payload(kind,packet,body,time.time_ns()))==guards[key],
             'position bytes differ from the signed packet')
    flight,ready = read(guard_ids['preflight']),read(guard_ids['readiness'])
    b,f = E._detached(m,m.d['source'],budget,flight)
    r = G.verify_doc(ready,'provider-readiness',m.trust,'reviewer',m.ledger())
    now = time.time_ns()
    E.check_job(envelope,body,b,f,prior,now)
    G.document(r,'provider-readiness-1',m.project,now)
    G.bounded_window(r,now,body['request']['timeout_ms'])
    need(current['last']<=now and r['status']=='ready' and r['scope_sha256']==auth['scope_sha256']
         and auth['budget']==dict(id=b['id'],version=b['version'],sha256=G.digest(b),
             preflight_sha256=G.digest(f),readiness_sha256=G.digest(r),trust_sha256=stamp,
             signed_events=[d['event'] for d in (budget,flight,ready)]),
         'different approved guard terms or signer enrollment')


def check_current(m,project,request_id,head,*,actor=False):
    """Only at the return boundary, after all current witnesses can exist."""
    from studio import typed_return_requests as TR
    _,ids,_ = _scope(project,request_id,actor=actor)
    I.CEL.approved(None,m,[request_id,*ids.values()])
    body = TR.TD.PRQ.verified(m,project,request_id)
    current = I._journal(m,head)
    need(body['position']['store_head']!=head and body['request']['attempt_id'] in current['attempts'],
         'the published request was never settled')
