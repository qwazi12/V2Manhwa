"""Add only preflighted reader roots. A new owner grant is still mandatory."""
from copy import deepcopy
import os
from pathlib import Path

from studio import typed_reader_commitments as C, typed_reader_resume as R

SI,PC,SG,need = C.SI,C.PC,C.SG,C.need
COMMITMENTS,REVEALS = C.ROLE,C.RS.GROUPS['reveals']
REVIEW,ATTESTATIONS = C.RS.ROOTS[-2:]
COUNTS = {COMMITMENTS:2,REVEALS:4,REVIEW:1,ATTESTATIONS:1}


def _proposal(candidate,step,pin):
    need(step['project_sha256']==pin==PC.sha(C.RS.PF.canon(candidate)),
         'Changed reader proposal.')


def _reveal_ids(candidate,home):
    """Only the native disclosure/response root stages may add phase-two data."""
    stages = candidate['stages']
    reveal,register,compare = C.CR.REVEAL_SET,C.CR.REGISTER_KIND,C.CR.COMPARISON_KIND
    roles = (C.RS.GROUPS['reveals'],*C.RS.PAIR)
    roots = stages[6:9]
    need(len(stages)==12 and [s['id'] for s in roots]==['src-'+r for r in roles]
         and [len(s['files']) for s in roots]==[2,1,1] and all(s['kind']=='data' for s in roots)
         and [s['id'] for s in stages[9:]]==[reveal,register,compare],
         'Expected two disclosures, their two responses and the native review stages.')
    ids = [i for s in roots for i in C.RUN.stage_artifact_ids(s,home)]
    need(len(ids)==len(set(ids))==4 and stages[9]['inputs']==[C.CR.COMMIT_SET,*ids]
         and all(s['inputs']==[reveal] for s in stages[10:]),
         'Changed disclosure or response selection.')
    return ids


def _accountability_ids(project,candidate,home,target,role,document):
    """Use the same extension check as the subsequent source renewal."""
    from studio import typed_reader_disclosure as D
    offset = 12 if role==REVIEW else 13
    stages = candidate['stages']
    need(role in (REVIEW,ATTESTATIONS) and len(project['stages'])==offset
         and len(stages)==(13 if role==REVIEW else 15)
         and PC.canon(dict(candidate,stages=stages[:offset]))==PC.canon(project)
         and D._extensions(candidate,home,target)[-1]==document,
         'Expected unchanged reader declarations and the exact next accountability input.')
    ids = C.RUN.stage_artifact_ids(stages[offset],home)
    if role==ATTESTATIONS:
        need(stages[-1]['inputs'].count(ids[0])==1,
             'Missing direct accountability input to native normalization.')
    return ids


def _accepted(m,step,*,disclosed=False):
    """Keep the exact previously accepted commitment pair, with no new events."""
    from studio import typed_reader_pair as P
    events = m.d.get('events',{})
    P._ledger(events,m.ledger(),m.d['source'].get('event'),allow_pending=False)
    pair = PC.strict(m.file(P.PAIR).read_bytes())
    docs = [r['commitment'] for r in pair['commitments']]
    if disclosed:
        from studio import typed_reader_disclosure as D
        rid = C.CR.REVEAL_SET
        _,receipt = D._published(m,rid,C.CR.PATHS[rid],{})
        seals = [r['reveal'] for r in receipt['reveals']]
        at = D._slots(events,pair,docs,seals,True)
        need(receipt['accepted_at']==at and receipt['commitment_set']==step['commitment_set']
             and receipt['pair_sha256']==step['pair_sha256']
             and events[C.CR.protocol_slot(pair,'reveal-pair')]==SG.digest(receipt)
             and all(d['signed']['event'] in events for d in docs),
             'Previously accepted disclosure or durable ledger changed.')
        accepted = C.CR.recover_time(events,pair,'pair')
    else:
        accepted = P._durable(events,pair,docs,True)
    need(accepted==pair['accepted_at'] and step['commitment_set']==C.CR.pin(m,P.PAIR,P.PAIR)
         and step['pair_sha256']==pair['pair_sha256']==events[C.CR.protocol_slot(pair,'pair')],
         'Previously accepted reader pair changed.')


def _rows(prior,target,ids,intake,*,role=COMMITMENTS):
    """Never pass a previous source to a batch that could re-version it."""
    paths,meta,hashes,physical = intake
    old = {r['id']:r for r in prior['source']['scope']['inputs']}
    extra = set(paths)-set(old)
    need(role in COUNTS and len(ids)==len(set(ids))==COUNTS[role]
         and set(ids)<=extra and set(old)<=set(paths) and (role!=REVIEW or extra==set(ids))
         and extra.isdisjoint(prior['artifacts'])
         and all(old[i]['sha256']==hashes[i] and old[i]['filesystem']==physical[i] for i in old),
         'Expected the exact fresh reader roots and the complete unchanged prior inventory.')
    rows = []
    for i in sorted(extra):
        p,kind,pin = paths[i]
        need(i.startswith('src:') and not p.is_relative_to(target)
             and ((i in ids and kind=='data' and pin==hashes[i] and meta.get(i)==(False,None))
                  or (i not in ids and kind=='code' and i not in meta and pin is None)),
             'Only the proposed reader files and their new runner code are permitted.')
        rows.append((i,kind,os.path.relpath(p,target)))
    return rows


def _check_delta(prior,after,scope,rows,intake):
    """The prior signed record, events, decisions and all prior artifacts survive intact."""
    original = prior['artifacts']
    actual = after['artifacts']
    extra = {i for i,_,_ in rows}
    need(set(actual)==set(original)|extra and extra.isdisjoint(original)
         and PC.canon(dict(after,artifacts={i:actual[i] for i in original}))==PC.canon(prior),
         'Registration changed the prior reader manifest.')
    paths,_,hashes,physical = intake
    previous = prior['source']['scope']
    roots = {r['id']:r for r in scope['inputs']}
    need(len(roots)==len(scope['inputs']) and set(roots)==set(paths)
         and PC.canon(dict(scope,inputs=[r for r in scope['inputs'] if r['id'] not in extra]))
             ==PC.canon(previous),'Changed original source inventory or physical scope.')
    for i,kind,path in rows:
        a = actual[i]
        need(a['id']==i and a['kind']==kind and a['path']==path and a['sha256']==hashes[i]
             and type(a['version']) is int and a['version']==1 and a['draft'] is False
             and not a['parents'] and not a.get('guard_parents') and not a.get('draws')
             and PC.canon(roots[i])==PC.canon(dict(id=i,kind=kind,version=1,path=str(paths[i][0]),
                                                   fp=a['fp'],sha256=hashes[i],filesystem=physical[i])),
             'New reader source differs from the preflighted input.')


def _scratch(path):
    # Manifest._lock and _write use fixed sibling names. Neither may alias a source.
    lock = path.with_name(path.name+'.lock')
    tmp = path.with_name(f'{path.name}.{os.getpid()}.tmp')
    need(not os.path.lexists(tmp) and (not os.path.lexists(lock) or (
         lock.resolve(strict=True)==lock and lock.is_file() and lock.stat().st_nlink==1
         and lock.stat().st_size==0)), 'Unexpected manifest transaction file.')


def register(project,home,ref,target,protocol,*,prior_manifest_sha256,proposal_sha256):
    """Register only the signed commitments. Do not accept a pair."""
    return _register(project,home,ref,target,protocol,COMMITMENTS,(),
                     prior_manifest_sha256,proposal_sha256)


def register_reveals(project,home,ref,target,initial,prefix_ref,protocol,*,
                     prior_manifest_sha256,proposal_sha256):
    """Register both disclosures and both responses without accepting a reveal."""
    return _register(project,home,ref,target,protocol,REVEALS,(initial,prefix_ref),
                     prior_manifest_sha256,proposal_sha256)


def register_review(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,document,*,
                    prior_manifest_sha256,proposal_sha256):
    """Add the verified review only. Owner consent must be renewed before attestations."""
    return _register(project,home,ref,target,document,REVIEW,(initial,prefix_ref,pair_project,pair_ref),
                     prior_manifest_sha256,proposal_sha256)


def register_attestations(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,document,*,
                          prior_manifest_sha256,proposal_sha256):
    """Add verified attestations and exact new normalization code, never a reading."""
    return _register(project,home,ref,target,document,ATTESTATIONS,
                     (initial,prefix_ref,pair_project,pair_ref),prior_manifest_sha256,proposal_sha256)


def _register(project,home,ref,target,protocol,role,prefix,prior_manifest_sha256,proposal_sha256):
    """Every branch requires its own preflight. Never accept supplied
    rows, a verifier callback, or a graph as proof of authorization.
    """
    need(PC.hash_ok(prior_manifest_sha256) and PC.hash_ok(proposal_sha256),
         'Exact prior manifest and reader proposal pins required.')
    need(home.resolve(strict=True)==home and target.resolve(strict=True)==target
         and target!=home and target.is_relative_to(home) and target.is_dir(),
         'Expected the original local reader output.')
    project,ref,protocol,prefix = deepcopy((project,ref,protocol,prefix))
    path = target/SI.NAME
    stamp = R._local(path)
    need(stamp[1]==prior_manifest_sha256,'Prior reader manifest pin changed.')
    disclosed = role in (REVIEW,ATTESTATIONS)
    if disclosed:
        need(len(project['stages'])==(12 if role==REVIEW else 13),
             'Current disclosure or registered review required for this step.')

    def preflight():
        if role==COMMITMENTS:
            return C.propose(project,home,ref,target,protocol)
        if role==REVEALS:
            from studio import typed_reader_reveals as V
            return V.propose(project,home,ref,target,*prefix,protocol)
        from studio import typed_reader_accountability as A
        return A.propose(project,home,ref,target,*prefix,protocol)

    # Only the disclosure verifier may open the raw responses first, after
    # replaying both signed disclosures against a durable commitment pair.
    candidate,step = preflight()
    _proposal(candidate,step,proposal_sha256)
    if disclosed:
        code = ('READER_REVIEW_SOURCE_CONSENT_REQUIRED' if role==REVIEW
                else 'READER_ATTESTATION_SOURCE_CONSENT_REQUIRED')
        need(step['status']=='HELD' and step['code']==code and step['roots_registered'] is False
             and step['source_authorization_required'] is True and step['semantic_approved'] is False
             and step['reading_approved'] is False,'Expected an unapproved accountability proposal.')
    m = SI.Manifest(path,project=project['name'],trust=SG.PINNED)
    prior = PC.strict(path.read_bytes())
    need(R._local(path)==stamp and PC.canon(m.d)==PC.canon(prior)
         and type(prior['rev']) is int and prior['rev']>0,'Stale reader manifest.')
    trust = SG.stamp(m.trust)
    files = {}
    def save(pin):
        p = Path(pin['path'])
        files[p] = R._local(p)
        need(files[p][1]==pin['sha256'],'Saved reader project or signed document changed.')

    save(ref)
    for pin in prefix[1::2]:save(pin)
    outputs = [R.SN.SOURCE,R.RO.KIND]
    if role!=COMMITMENTS:outputs.append(C.CR.COMMIT_SET)
    if disclosed:
        from studio import typed_reader_disclosure as D
        outputs.extend(D.PRODUCTS)
        ids = _accountability_ids(project,candidate,home,target,role,protocol)
        save(protocol)
        if role==ATTESTATIONS:
            from studio import chapter_advance as CA
            pair_ref = prefix[3]
            disclosure = dict(project,stages=project['stages'][:12])
            save(CA.store_next(pair_ref['path'],disclosure,pair_ref['sha256'],existing_only=True))
        # Pin the signed disclosures and any prior review independently of
        # the inventory scans that also hash the raw response files.
        for stage in project['stages'][6:7]+project['stages'][12:]:
            for p in stage['files']:save(dict(path=p,sha256=stage['assets'][p]['sha256']))
    elif role==REVEALS:
        ids = _reveal_ids(candidate,home)
        for doc in protocol['reveals']:save(doc)
    else:
        ids = C.RUN.stage_artifact_ids(candidate['stages'][-2],home)
    for i in outputs:
        p = m.file(i)
        files[p] = R._local(p)
        receipt = p.parent/R.LN.RECEIPT
        files[receipt] = R._local(receipt)
    intake = SI.collect(candidate,home,current=m,typed=True)
    rows = _rows(prior,target,ids,intake,role=role)
    if role==ATTESTATIONS:
        _,codes,paths,issues = SI.PD.actual_paths(candidate,home)
        need(not issues and paths==intake[0]
             and set(codes[C.RS.READ])-set(prior['artifacts'])=={i for i,k,_ in rows if k=='code'},
             'New code must be an exact dependency of reading normalization.')

    # Replay signatures, assignment, receipts and every proposal input between
    # snapshots. No secondary manifest is opened while holding the write lock.
    replay = preflight()
    need(PC.canon(replay)==PC.canon((candidate,step)),'Reader preflight changed.')
    def ledger():
        if role==COMMITMENTS:R._ledger(m)
        else:_accepted(m,step,disclosed=disclosed)

    def unchanged():
        return (all(R._local(p)==v for p,v in files.items())
                and SG.stamp(m.trust)==trust and R._local(path)==stamp)

    def fresh():
        need(unchanged() and SI.collect(candidate,home,current=m,typed=True)==intake and unchanged(),
             'Reader inputs, evidence, trust or manifest changed. Replay preflight.')
        _scratch(path)
    fresh()
    with m._tx():
        need(PC.canon(m.d)==PC.canon(prior) and unchanged()
             and SG.digest(C.RA.scope(m))==step['scope_identity_sha256'] and m.source_ok(),
             'Prior signed source is no longer current.')
        ledger()
        fresh()
        m.register_source_batch(rows)
        scope = m.source_scope()
        _check_delta(prior,m.d,scope,rows,intake)
        need(not m.source_ok(),'Renewed owner source permission must be required.')
        ledger()
        fresh()

    # If another writer has advanced, refuse the stale handoff. Never roll
    # back another writer or issue a second registration.
    written = R._local(path)
    need(PC.canon(PC.strict(path.read_bytes()))==PC.canon(m.d) and R._local(path)==written,
         'Reader manifest advanced after registration. Reload current inventory.')
    subject,action = {COMMITMENTS:('Commitment roots','pair acceptance'),
                      REVEALS:('Disclosures and responses','disclosure acceptance'),
                      REVIEW:('Semantic review','attestation intake'),
                      ATTESTATIONS:('Reader attestations','reading normalization')}[role]
    reason = f'{subject} registered. Renew owner source permission for the exact expanded inventory before {action}.'
    return candidate,dict(step,roots_registered=True,expanded_source_authorized=False,
                          manifest_sha256=written[1],source_scope_sha256=SG.digest(scope),
                          reason=reason)
