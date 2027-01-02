"""Non-authorizing serial paint accounting over already supplied metadata.

The caller must authenticate the original job approval, signed requests and
settlements, replay the journal and supply the exact corresponding position.
No receipt here is a fresh quote, permission or an independent charge check.
"""
from finish import art_dispatch_store as STORE
from studio import typed_cel_settlement as C, typed_paint_sequence as S

G,PBS,need = S.G,C.PBS,S.need


def _parents(sequence):
    ids = [PBS._ids(S.ROLE,q['request_id'])[PBS.CHARGE] for q in sequence]
    need(len(set(ids))==len(ids) and not set(ids).intersection(q['request_id'] for q in sequence),
         'Aliased serial paint charge identity.')
    return ids


def roster(jobs,pin,approved):
    """Ordered expected IDs only. Each request needs all preceding charge IDs.

    Keep the projection linear even when many shots have just one job each.
    No row here attests that the corresponding charge has actually been paid.
    """
    rows = S.sequence(jobs,pin,approved)
    return [dict(request_id=q['request_id'],charge_id=i)
            for q,i in zip(rows,_parents(rows),strict=True)]


def _account(project,pins,rows,ledger,ids):
    """Compare each complete row with its pinned receipt before accumulating.

    The clock comes from the caller's independently scanned position. A
    reservation can start later than issuance but must precede its deadline.
    """
    G.shape(ledger,S.I.LEDGER_FIELDS,'serial drawing ledger')
    need(ledger['format']=='provider-ledger-1' and ledger['project']==project['name']
         and G.ident(ledger['budget_id']) and G.integer(ledger['budget_version'],1)
         and G.hash_ok(ledger['budget_sha256']) and G.hash_ok(ledger['scope_sha256'])
         and type(ledger['rows']) is list and len(ledger['rows'])==len(rows),
         'Different drawing budget or incomplete historical ledger.')
    key = STORE.budget_key(ledger)
    refs = {i:C.P.AD.ref(C._current_pin(pins,i,PBS.CHARGE)) for i in ids}
    G.same_refs([r['charge_evidence'] for r in ledger['rows']],refs,'paint charge')
    spent = quota = credits = 0
    previous = -1
    for n,(receipt,entry,i) in enumerate(zip(rows,ledger['rows'],ids,strict=True),1):
        auth,charge = receipt['authorization'],receipt['charge']
        reservation = auth['reservation']
        start = entry['started_ns']
        need(charge['budget_key']==key==C.AT.budget_key(auth) and reservation['ordinal']==n
             and G.integer(start) and previous<=auth['issued_ns']<=start<reservation['deadline_ns'],
             'Changed budget, skipped paint reservation or invalid start time.')
        expected = dict(reservation,started_ns=start,status='completed',charge_evidence=refs[i],
                        charge_basis=charge['charge_basis'],charged_micro=charge['charged_micro'])
        need(G.canon(entry)==G.canon(expected),'Paint ledger differs from the settled reservation.')
        # provider_guard.evaluate uses actual charges and the full consumed
        # quota/credits. Pending, refused or failed work cannot be a prefix.
        spent += entry['charged_micro']
        quota += entry['quota_units']
        credits += entry['credit_units']
        previous = start
    return dict(prior_spent_micro=spent,active_reserved_micro=0,active_attempts=0,
                prior_quota_units=quota,prior_credit_units=credits)


def checked(project,jid,pins,jobs,approved,rows,*,request_id,ledger,charge_ids,counters):
    """Require exactly the nonempty settled prefix preceding one declared request.

    charge_ids is the ordered direct charge selection after the request and
    budget. rows uses the existing typed_cel_settlement.history receipt schema.
    The first request still uses the ordinary empty-ledger checks.
    """
    return _compare(project,jid,pins,jobs,approved,rows,request_id=request_id,ledger=ledger,
                    charge_ids=charge_ids,counters=counters,unpublished=None)


def _compare(project,jid,pins,jobs,approved,rows,*,request_id,ledger,charge_ids,counters,unpublished):
    """Compare earlier receipts, keeping a future request distinct from a registered one."""
    try:
        sequence = C._pinned_sequence(jid,pins,jobs,approved)
        count = sum(C.applies(project,o) for st in project['stages'] for o in st.get('makes',()))
        need(type(rows) is list and 0<len(rows)<len(sequence)
             and sequence[len(rows)]['request_id']==request_id,
             'Every prior batch must precede this exact serial drawing request.')
        if unpublished is None:
            need(len(rows)<count<=len(sequence),'Missing registered paint request.')
            target_sha = C._current_pin(pins,request_id,C.TD.PRQ.KIND)['sha256']
        else:
            # No placeholders for the pending request or later work. Its
            # digest is only a comparison against already published requests.
            future = {i for q in sequence[len(rows):]
                      for i in PBS._ids(S.ROLE,q['request_id']).values()}
            target_sha = G.digest(unpublished)
            need(type(unpublished) is dict and count==len(rows) and future.isdisjoint(pins)
                 and all(p['id'] not in future and
                         (p['kind']!=C.TD.PRQ.KIND or p['sha256']!=target_sha) for p in pins.values())
                 and all(st['id'] not in future and all(
                     o['id'] not in future and o.get('request_id') not in future
                     for o in st.get('makes',())) for st in project['stages']),
                 'Only settled predecessors may already be declared or pinned.')
        stages = C._series(project,jid,jobs,sequence[:count])
        prior = sequence[:len(rows)]
        ids = _parents(sequence)[:len(rows)]
        need(type(charge_ids) is list and charge_ids==ids
             and all(target_sha!=pins[q['request_id']]['sha256'] for q in prior),
             'Reused request or wrong ordered charge parents.')
        delivered = C._receipt_rows(project,jid,pins,jobs,prior,stages[:len(rows)],rows)
        need(delivered=={j for q in prior for j in q['jobs']},'Incomplete prior paint deliveries.')
        expected = _account(project,pins,rows,ledger,ids)
        need(G.canon(counters)==G.canon(expected),'Guard counters differ from prior paint charges.')
        return dict(status='HELD',request_id=request_id,charge_ids=ids,counters=expected,
                    ledger_sha256=G.digest(ledger),execution_authorized=False,provider_authorized=False,
                    media_authorized=False,spend_authorized=False,art_approved=False,release_authorized=False)
    except (KeyError,IndexError,TypeError,AttributeError) as exc:
        raise ValueError('Missing or malformed serial paint charge evidence.') from exc
