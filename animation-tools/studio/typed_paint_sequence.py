"""Pure comparisons for an oversized original cel job set.

The caller supplies the verified owner roster, PRI bodies, signed settlements
and live journal. These checks cannot issue, approve or reserve anything.
"""
from copy import deepcopy

from finish import production_cels as P
from motion import worker as W
from studio import cel_work_orders as C, provider_settlement_stage as PBS
from studio import typed_settled_replay as S

I,G,need = S.I,S.G,S.need
ROLE = 'art-provider-request'
LIMIT = 128


def sequence(jobs,pin,approved):
    """Ordered complete partitions of one pinned, owner-selected paint roster."""
    PBS._pin(pin,P.JOB_KIND)
    need(pin['sha256']==W.sha(W.canon(jobs)+b'\n') and
         all(pin['id']!=p['id'] for p in jobs['selected_inputs']+jobs['guard_inputs']) and
         P.same(jobs,P.recipe(P.numeric_view(jobs),jobs['selected_inputs'],jobs['guard_inputs'])),
         'Different original pinned cel job set.')
    groups = C.partition(jobs,pin['id'],pin['id'],batch_size=LIMIT)['paint_work_orders']
    paint = sorted(j['id'] for j in jobs['jobs'] if j['disposition']==C.PAINT)
    need(len(paint)>LIMIT and type(approved) is list and approved==paint
         and sorted(i for group in groups for i in group['jobs'])==paint,
         'Expected the complete owner roster for more than 128 painted jobs.')
    rows,seen,previous = [],{pin['id']},None
    for n,group in enumerate(groups,1):
        row = dict(job_set=deepcopy(pin),work_order=group['work_order'],
                   job_scope_sha256=group['job_scope_sha256'],jobs=sorted(group['jobs']),
                   position=n,count=len(groups),predecessor=previous)
        rid = 'request-'+G.digest([ROLE,row])[:40]
        previous = PBS._ids(ROLE,rid)[PBS.SETTLEMENT]
        need(0<len(row['jobs'])<=LIMIT and rid!=previous and seen.isdisjoint((rid,previous)),
             'Empty or aliased paint request or settlement.')
        seen.update((rid,previous))
        rows.append(dict(row,request_id=rid))
    return rows


def _request(row,pair,project,scope_sha256,jobs,prior):
    rid,body = pair
    need(rid==row['request_id'] and body['project']==project
         and P.same(body['job_set'],row['job_set']) and body['jobs']==row['jobs'],
         'Missing, repeated or different paint batch.')
    # Replay structure at issue. Ordinary live checks separately enforce expiry.
    I.check_shape(body,body['issued_ns'])
    scope = body['request']['scope']
    pins = [row['job_set'],*jobs['selected_inputs']]
    need(G.digest(scope)==scope_sha256 and G.refs(scope['source_refs'],'paint source')==
         {p['id']:P.AD.ref(p) for p in pins},'Different provider scope or selected sources.')
    if prior is not None:
        need(all(body[k]==prior[k] for k in ('closure_sha256','source_event','source_scope_sha256',
             'owner_art_event','owner_art_sha256','job_evidence_sha256','adapter','currency','quota_unit'))
             and S.STORE.budget_key(body['position']['ledger'])==
                 S.STORE.budget_key(prior['position']['ledger']),
             'Different original approval, budget or drawing inputs.')
    return body


def _settled(row,body,evidence,journal,current,jobs):
    from studio import art_terminal_verifier as AT
    pin,doc = evidence
    ids = PBS._ids(ROLE,row['request_id'])
    PBS._pin(pin,PBS.SETTLEMENT)
    AT.exact(doc,'format project identity authorization_sha256 attempt_id reservation_event_sha256 '
             'terminal_event_sha256 terminal_attestation charge_evidence terminal_evidence')
    need(pin['id']==ids[PBS.SETTLEMENT] and pin['sha256']==G.digest(doc)
         and doc['format']==AT.SETTLEMENT and doc['project']==body['project']
         and P.same(doc['identity'],journal['identity']),
         'Wrong settlement witness or physical project.')
    for k,kind in (('terminal_attestation',PBS.TERMINAL),('charge_evidence',PBS.CHARGE),
                   ('terminal_evidence',PBS.CONTENT)):
        need(PBS._pin(doc[k],kind)['id']==ids[kind],'Foreign settlement evidence.')
    aid = body['request']['attempt_id']
    need(aid in current['attempts'] and doc['attempt_id']==aid,'Missing settled paint attempt.')
    attempt = current['attempts'][aid]
    auth = attempt['authorization']
    P.auth_shape(auth)
    S._cut(journal,current,body,auth,attempt['guard_pins'],doc)
    ledger = current['ledgers'][attempt['key']]
    charge, = [r for r in ledger['rows'] if r['attempt_id']==aid]
    need(attempt['key']==AT.budget_key(auth) and charge['status']=='completed'
         and P.same(charge['charge_evidence'],P.AD.ref(doc['charge_evidence']))
         and (charge['charge_basis']=='provider-ledger' or charge['charged_micro']==0)
         and P.same(auth['inputs'],jobs['selected_inputs']),
         'Foreign charge or different authorized drawing inputs.')
    return pin['id'],doc['terminal_event_sha256']


def _history(current,pin,approved,done):
    # A different work key must not re-charge a job even if a new budget,
    # version, or set of neighbouring jobs has been selected.
    covered = set(approved)
    relevant = [aid for aid,a in current['attempts'].items()
                if a['authorization']['job_set']['id']==pin['id']
                or covered.intersection(a['authorization']['jobs'])]
    need(relevant==done,'Repeated, partial or foreign paint reservation.')


def _edge(row,body,previous,head):
    need(previous==row['predecessor'] and (row['position']==1 and head is None
         or row['position']>1 and G.hash_ok(head) and body['position']['store_head']==head),
         'Different predecessor settlement or intervening journal event.')


def prefix(jobs,pin,approved,requests,settlements,journal,*,project,scope_sha256):
    """Check one unissued request following the entire settled prefix.

    requests contains (request_id, verified PRI body) pairs. settlements
    contains (current settlement pin, verified settlement document) pairs.
    journal is the independently pinned live Store document, not a summary.
    Return only the deterministic next row, with no approval or issuance.
    """
    try:
        rows = sequence(jobs,pin,approved)
        need(type(requests) is list and type(settlements) is list
             and len(settlements)+1==len(requests)<=len(rows)
             and G.hash_ok(scope_sha256) and G.ident(project),
             'One pending paint request after the complete settled prefix required.')
        need(journal['identity']['project']==project,'Foreign paint journal.')
        current = S.STORE.scan(journal,journal['identity'],'live',journal['head'])
        body = previous = head = None
        done = []
        for n,pair in enumerate(requests):
            row = rows[n]
            body = _request(row,pair,project,scope_sha256,jobs,body)
            _edge(row,body,previous,head)
            if n<len(settlements):
                previous,head = _settled(row,body,settlements[n],journal,current,jobs)
                done.append(body['request']['attempt_id'])
        _history(current,pin,approved,done)
        I._position(body,current)
        return rows[len(done)]
    except (KeyError,TypeError,IndexError,AttributeError) as exc:
        raise ValueError('Malformed or incomplete paint history.') from exc
