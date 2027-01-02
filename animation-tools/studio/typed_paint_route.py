"""Held scheduling metadata for one original, oversized drawing job set.

Only pending() reads live records, and only for an unissued first request.
A later position requires the full historical comparison. Neither path
declares a stage, supplies a price, creates a journal or issues a request.
"""
from studio import typed_paint_sequence as S, typed_reserved_replay as RR

need = S.need


def _proposal(slot,body):
    return dict(status='HELD',proposed_batch=slot,request_sha256=S.G.digest(body['request']),
                ledger_sha256=S.G.digest(body['position']['ledger']),issuable=False,
                provider_authorized=False,execution_authorized=False,spend_authorized=False,
                media_authorized=False,art_approved=False,release_authorized=False,
                production_release=False)


def _successor(held,jobs,pins,jid,approved,rows,requests):
    slot = S.sequence(jobs,pins[jid],approved)[len(rows)]
    need(held['status']=='HELD' and held['request_id']==slot['request_id']
         and slot['predecessor']==S.PBS._ids(S.ROLE,rows[-1]['request_id'])[S.PBS.SETTLEMENT],
         'A complete predecessor and exact next paint position are required.')
    return _proposal(slot,requests[-1][1])


def proposed(project,jid,pins,jobs,approved,rows,*,requests,journal,scope_sha256,charge_ids,counters):
    """Compare a registered pending request with the complete settled prefix."""
    held = RR.paint_history(project,jid,pins,jobs,approved,rows,requests=requests,
                            journal=journal,scope_sha256=scope_sha256,charge_ids=charge_ids,
                            counters=counters)
    return _successor(held,jobs,pins,jid,approved,rows,requests)


def before_publication(project,jid,pins,jobs,approved,rows,*,requests,journal,scope_sha256,
                       charge_ids,counters):
    """Compare the next signed input before a request has been published.

    Metadata only, never a runtime history argument. The project and pins
    must cover all settled predecessors and contain no future request.
    """
    held = RR.paint_proposal(project,jid,pins,jobs,approved,rows,requests=requests,
                             journal=journal,scope_sha256=scope_sha256,charge_ids=charge_ids,
                             counters=counters)
    return _successor(held,jobs,pins,jid,approved,rows,requests)


def _first(project,records,jobs,pin,approved,body,journal,scope_sha256):
    """Structural comparison after verifying the signed pre-request input."""
    from studio import provider_request_stage as PRQ
    jid = pin['id']
    slots = S.sequence(jobs,pin,approved)
    ids = {i for q in slots for i in S.PBS._ids(S.ROLE,q['request_id']).values()}
    need(ids.isdisjoint(records) and S.P.same(S.P.pin(records[jid]),pin)
         and not any(a['kind']==PRQ.KIND and jid in S.P.selected(a) for a in records.values())
         and not any(o.get('role')==S.ROLE or o.get('request_role')==S.ROLE
                     or o['kind']==PRQ.KIND and jid in st.get('inputs',())
                     for st in project['stages'] for o in st.get('makes',()))
         and body['position']['ledger']['rows']==[],
         'The first paint proposal requires an unissued job and an empty signed ledger.')
    # prefix scans every journal attempt, including other budgets. An empty
    # ledger alone cannot establish that a job has never been charged.
    slot = S.prefix(jobs,pin,approved,[(slots[0]['request_id'],body)],[],journal,
                    project=project['name'],scope_sha256=scope_sha256)
    return _proposal(slot,body)


def pending(m,project,selected,jobs,pin,owner):
    """Read the existing ordinary pre-request and its exact private journal."""
    from studio import typed_cel_provider as T
    T.A.MA.active(T.A.MODE)
    need(type(m) is T.A.D.Manifest and m.trust==T.A.MA.SG.PINNED.resolve()
         and selected[0]==pin['id'],'Current private drawing inputs required.')
    jid = pin['id']
    record = T.R.RI.current(m,jid,S.P.JOB_KIND)
    need(S.P.same(jobs,T.R.RI.metadata(m,record)) and S.P.same(owner,S.P.dispatch_scope(m,record,jobs)),
         'Changed original paint orders or dispatch scope.')
    scope = owner['evidence'][0]['scope']
    body = RR.I.verified(m,project,jid,selected)
    # The dispatch grant pins the provider request scope. Source approval
    # and owner evidence have separate digests checked by I.verified.
    need(scope['scope_sha256']==S.G.digest(body['request']['scope']),'Changed provider scope.')
    head = body['position']['store_head']
    snapshot = RR.I._journal(m,head)
    journal,current = RR.STORE.Store(m,'live')._load(head)
    need(snapshot==current,'Changed paint journal.')
    held = _first(project,m.d['artifacts'],jobs,pin,scope['jobs'],body,journal,scope['scope_sha256'])
    need(S.P.same(RR.I.verified(m,project,jid,selected),body)
         and RR.I._journal(m,head)==snapshot,'Changed paint decision or journal.')
    return held
