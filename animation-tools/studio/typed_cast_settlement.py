"""Read-only partition of a verified shared design return.

The caller supplies only current records after signature, source, journal,
budget, terminal and batch verification. This metadata comparison cannot
verify those authorities or grant permission to obtain any new return.
"""
from studio import art_terminal_verifier as AT, scene_pipeline_requests as SP
from studio import typed_actor_requests as TA, typed_return_requests as TR

DD, DR, PC, TD, need = TR.DD, TR.DR, TR.PC, TR.TD, TR.need


def _document(pins,i,kind,value):
    # Design workers append one newline. Provider records are canonical JSON.
    suffix = b'\n' if kind in (DD.JOB_KIND,DD.RETURN_KIND,DR.PACK_KIND) else b''
    p = SP.pin_shape(pins.get(i),kind)
    need(p['id']==i and p['sha256']==PC.sha(PC.canon(value)+suffix),
         'stale or foreign cast evidence bytes')
    return p


def _settled(project,jobs,pins,row,single):
    keys = {'ids','auth','content','terminal','charge','settled','batch'}
    need(type(row) is dict and (set(row)==keys|{'batch_id'} or (single and set(row)==keys))
         and (not single or row.get('batch_id',TR.BATCH)==TR.BATCH),
         'incomplete or foreign cast return record')
    ids = row['ids']
    auth,content,terminal,charge,settled,batch = (row[k] for k in
        ('auth','content','terminal','charge','settled','batch'))
    need(ids.keys()==DR.EVIDENCE.keys() and ids['job_set']==TD.JOB
         and len(set(ids.values()))==len(ids),'incomplete or aliased cast evidence')
    DD.delivery_shape(batch,auth,jobs)
    documents = dict(authorization=auth,terminal_evidence=content,terminal_attestation=terminal,
                     charge_evidence=charge,settlement_attestation=settled)
    evidence = {k:_document(pins,ids[k],DR.EVIDENCE[k],d) for k,d in documents.items()}
    need(all(AT.same(batch[k],v) for k,v in evidence.items())
         and AT.same(auth['job_set'],pins[TD.JOB]) and auth['project']==project['name']
         and 'work_claims' not in auth,'foreign shared cast or attempt pins')
    AT.exact(terminal,'format project authorization_sha256 provider_request_sha256 attempt_id adapter '
             'executable_sha256 command_sha256 scope_sha256 backend lease_sha256 process_sha256 '
             'outcome observed_ns group_reaped independent_reconciliation delivery_evidence')
    need(terminal['format']==AT.TERMINAL and terminal['outcome']=='completed'
         and terminal['group_reaped'] is True and type(terminal['independent_reconciliation']) is bool
         and DR.AD.whole(terminal['observed_ns']) and terminal['observed_ns']>=auth['issued_ns']
         and PC.hash_ok(terminal['process_sha256']) and PC.hash_ok(terminal['lease_sha256'])
         and all(terminal[k]==v for k,v in AT.common(auth).items())
         and AT.same(terminal['delivery_evidence'],evidence['terminal_evidence']),
         'incomplete or unrelated cast terminal observation')
    AT.exact(charge,'format project budget_key authorization_sha256 provider_request_sha256 attempt_id '
             'status charged_micro charge_basis terminal_evidence_sha256')
    need(charge['budget_key']==AT.budget_key(auth) and charge['charged_micro']==batch['charged_micro']
         and charge['terminal_evidence_sha256']==evidence['terminal_attestation']['sha256']
         and (charge['charge_basis']=='provider-ledger' or
              (charge['charge_basis']=='observed-subscription-no-paid' and charge['charged_micro']==0)),
         'cast receipt differs from terminal charge')
    expected = dict(format=AT.SETTLEMENT,project=project['name'],identity=settled['identity'],
                    authorization_sha256=auth['authorization_sha256'],attempt_id=batch['attempt_id'],
                    reservation_event_sha256=batch['reservation_event_sha256'],
                    terminal_event_sha256=batch['terminal_event_sha256'],
                    **{k:evidence[k] for k in ('terminal_attestation','terminal_evidence','charge_evidence')})
    need(settled['identity']['project']==project['name'] and AT.same(settled,expected),
         'foreign or partially settled cast attempt')
    # The ordinary live request remains whole. Multiple independently verified
    # attempts must have disjoint receipts covering that same original set.
    receipts = (TR._receipts(project,jobs,auth,content,charge) if single else
                TR.delivery_rows(jobs,auth,content,charge))
    files = [dict(item,raw=SP.pin_shape(pins.get(TR.raw_id(j)),DD.RAW_KIND))
             for j,item in receipts.items()]
    need(AT.same(files,batch['files']) and all(x['raw']['id']==TR.raw_id(x['job']) for x in files),
         'cast delivery, raw identity or receipt mismatch')
    bid = TR.BATCH if single else row['batch_id']
    return _document(pins,bid,DD.RETURN_KIND,batch),files


def validate(project,jobs,pins,attempts,*,pack=None):
    """Return source entity to sorted original job IDs only after whole-cast coverage."""
    need(type(attempts) is list and attempts,'missing settled cast attempts')
    expected = [j['id'] for j in jobs['jobs']]
    single = len(attempts)==1
    _document(pins,TD.JOB,DD.JOB_KIND,jobs)
    for p in [jobs['work_order'],jobs['intent'],*jobs['references']]:
        SP.exact_pin(pins,p)
    if not single:
        TD.subject(project,jobs,expected)
    records,events,requests,batches = set(),set(),set(),{}
    covered,raw_ids,hashes = {},set(),set()
    for row in attempts:
        bp,files = _settled(project,jobs,pins,row,single)
        b = row['batch']
        refs = {v for k,v in row['ids'].items() if k!='job_set'} | {bp['id']}
        current = {b['reservation_event_sha256'],b['terminal_event_sha256']}
        request = row['auth']['provider_request_sha256']
        need(not (records & refs or events & current) and b['attempt_id'] not in batches
             and request not in requests
             and AT.same(row['settled']['identity'],attempts[0]['settled']['identity']),
             'reused or foreign cast attempt, evidence or event')
        records.update(refs)
        events.update(current)
        requests.add(request)
        batches[b['attempt_id']] = bp
        for x in files:
            j,r = x['job'],x['raw']
            need(j not in covered and r['id'] not in raw_ids and r['sha256'] not in hashes,
                 'reused cast job or returned raw')
            covered[j] = bp,x
            raw_ids.add(r['id'])
            hashes.add(r['sha256'])
    need(sorted(covered)==expected,'incomplete or extra cast delivery')
    need((TR.PACK in pins)==(pack is not None),'missing or unregistered shared pack')
    if pack is not None:
        _document(pins,TR.PACK,DR.PACK_KIND,pack)
        rows = {p['id']:[] for p in batches.values()}
        need([item['job'] for item in pack['items']]==expected,'wrong shared pack roster')
        for item in pack['items']:
            bp,x = covered[item['job']]
            need(AT.same(item['batch'],bp) and AT.same(item['raw'],x['raw'])
                 and AT.same(item['measurement']['bytes'],x['bytes']),
                 'candidate measurement, raw or batch differs from its receipt')
            rows[bp['id']].append((DR.job_for(jobs,item['job']),x['raw'],item['measurement']))
        if not single:
            rebuilt = DR.complete_document(pins[TD.JOB],jobs,[(p,rows[p['id']]) for p in batches.values()])
            need(AT.same(pack,rebuilt),'wrong combined return pack')
    if single and pack is not None:
        actors = TA._complete(jobs,pack,pins)
    else:
        actors = TA.requirements(jobs)
        if pack is not None:
            for actor in actors:
                views = TA.DA.candidates(pack,jobs,actor['canonical_entity'],actor['state'])
                need({k:j['id'] for k,(j,_) in views.items()}==actor['jobs'],'wrong cast view coverage')
    slices = {a['source_entity']:sorted(a['jobs'].values()) for a in actors}
    need(set(slices)==set(TD._cast(project)) and sorted(j for ids in slices.values() for j in ids)==expected,
         'cast assignments do not partition the settled jobs')
    return slices
