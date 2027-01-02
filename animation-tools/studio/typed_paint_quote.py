"""Read an ordinary independent quote on the preceding paint settlement.

A quote on the original job remains the first quote forever. Later quotes
cannot replace it. No signing, new verdict, reservation or execution here.
"""
import time

from studio import provider_quote_input as Q, typed_paint_route as route
from studio import typed_paint_charges as charges

E, G, I, need = Q.E, Q.G, Q.I, Q.need


def _one(m,record):
    """No replacement, fallback to PRI or silent use of an earlier PASS."""
    from studio import art_terminal_verifier as AT
    i = record['id']
    offers = [v for v in m.d['verdicts'] if v['artifact']==i and v['gate'] in (Q.GATE,I.GATE)]
    need(len(offers)==1 and offers[0]==Q.prior(m,i)==AT.signed(m,record,Q.GATE,Q.RULES),
         'One current independent quote required on the exact registered artifact.')
    return offers[0]


def _next(original,offer,settled,slot,head,last):
    """Compare already verified terms, never qualify an unsigned packet."""
    first = Q._value(original)['packet']
    packet = Q._value(offer)['packet']
    early,late = first['preflight'],packet['preflight']
    # As for typed_retry_quote, the new schedule needs its own independent
    # observations. Unlike a retry, these jobs have never been attempted.
    Q.PA._distinct(offer,settled)
    need(offer['artifact']==settled['artifact']==slot['predecessor']
         and original['artifact']==slot['job_set']['id']
         and all(G.canon(offer[k])==G.canon(settled[k]) for k in ('version','fp','sha256'))
         and len({v['event'] for v in (original,early,settled,offer,late)})==5
         and (early['body']['id'],early['body']['version'])!=(late['body']['id'],late['body']['version'])
         and last<=late['body']['issued_ns']<=packet['issued_ns']
         and E._stamp(last)<=Q.PA._signed_time(settled)<=E._stamp(late['body']['issued_ns'])
         and E._stamp(packet['issued_ns'])<=Q.PA._signed_time(offer),
         'Different predecessor, repeated event or stale paint observations.')
    need(G.canon(packet['job_set'])==G.canon(slot['job_set'])
         and all(G.canon(first[k])==G.canon(packet[k]) for k in
                 ('job_set','budget','source_event','owner_art_event','adapter','envelope_sha256'))
         and packet['attempt']==1 and packet['jobs']==slot['jobs']
         and packet['store_head']==head and len(packet['ledger']['rows'])+1==slot['position'],
         'Changed paint roster, approval, budget or position.')


def _compare(project,jid,pins,jobs,approved,rows,requests,journal,scope_sha256):
    """Only prior charge evidence is available. There is no next guard yet."""
    ids = [r['settlement']['charge_evidence']['id'] for r in rows]
    ledger = requests[-1][1]['position']['ledger']
    counters = charges._account(project,pins,rows,ledger,ids)
    return route.before_publication(project,jid,pins,jobs,approved,rows,requests=requests,
                                    journal=journal,scope_sha256=scope_sha256,
                                    charge_ids=ids,counters=counters)


def replay(m,project,graph,jid,jobs):
    """First successor only, after native current_first() and published replay.

    No supplied prefix, substitute witness or projected settlement is used.
    """
    from studio import typed_cel_returns as R, typed_cel_settlement as C
    from studio import art_terminal_verifier as AT, policy as PL
    R.A.MA.active(R.A.MODE)
    need(type(m) is R.A.D.Manifest and m.trust==E.SG.PINNED.resolve()
         and PL.POLICY['human'].get(Q.GATE)=='reviewer'
         and PL.POLICY['human'].get(I.GATE)=='owner','Current pinned drawing authority required.')
    stamp = E.SG.stamp(m.trust)
    ids = C.current_first(m,project,graph,jid,jobs)
    records = m.d['artifacts']
    job = records[jid]
    need(R.P.same(jobs,R.RI.metadata(m,job)),'Changed drawing roster.')
    art = R.P.dispatch_scope(m,job,jobs)
    scope = art['evidence'][0]['scope']
    approved = scope['jobs']
    pins = {i:R.P.pin(a) for i,a in records.items()}
    slots = charges.S.sequence(jobs,pins[jid],approved)
    first,slot = slots[:2]
    rid = first['request_id']
    sid = ids['settlement_attestation']
    need(slot['predecessor']==sid and C._request(graph,jid)==rid,'Expected the first settled batch.')
    with C.TD.PRQ._published_check(m,project):
        published = C.TD.PRQ.verified(m,project,rid)
    original = _one(m,job)
    offer = _one(m,records[sid])
    gate = C.TR.SIGNED['settlement_attestation']
    settled = AT.signed(m,records[sid],gate,gate+'-1')
    need(settled==m.verdict(sid,gate),'Replaced paint settlement.')
    now = time.time_ns()
    envelope,decision = E._current(m,project,now)
    local = set(records)|{o['id'] for st in project['stages'] for o in st.get('makes',())}
    packet = Q._binding(offer,job,m.d['source'],envelope,decision,art,local,now)
    snapshot = I._journal(m,packet['store_head'])
    head = snapshot['head']
    journal,current = E.STORE.Store(m,'live')._load(head)
    E._journal_stamp(journal,snapshot,head,envelope,decision)
    need(snapshot==current,'Changed private journal.')
    _next(original,offer,settled,slot,head,snapshot['last'])
    body = E.automatic(m,project,jid,graph[0][rid]['inputs'],packet)
    Q._usage(body,packet['budget']['body'])
    row = {k:first[k] for k in ('work_order','request_id','job_scope_sha256')}
    for k,name in (('authorization','authorization'),('content','terminal_evidence'),
                   ('charge','charge_evidence'),('settlement','settlement_attestation')):
        row[k] = R.RI.metadata(m,records[ids[name]])
    held = _compare(project,jid,pins,jobs,approved,[row],[(rid,published),(slot['request_id'],body)],
                    journal,scope['scope_sha256'])
    need(C.current_first(m,project,graph,jid,jobs)==ids and E.STORE.live_manifest(m).d==m.d
         and E.SG.stamp(m.trust)==stamp and I._journal(m,head)==snapshot
         and R.P.same(E.automatic(m,project,jid,graph[0][rid]['inputs'],packet),body),
         'Changed paint history, quote or authority.')
    R.A.MA.active(R.A.MODE)
    return held
