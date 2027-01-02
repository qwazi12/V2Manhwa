"""Add only preflighted reader roots. A new owner grant is still mandatory."""
from copy import deepcopy
import os
from pathlib import Path

from studio import typed_reader_commitments as C, typed_reader_resume as R

SI,PC,SG,need = C.SI,C.PC,C.SG,C.need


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


def _accepted(m,step):
    """Keep the exact previously accepted commitment pair, with no new events."""
    from studio import typed_reader_pair as P
    events = m.d.get('events',{})
    P._ledger(events,m.ledger(),m.d['source'].get('event'),allow_pending=False)
    pair = PC.strict(m.file(P.PAIR).read_bytes())
    docs = [r['commitment'] for r in pair['commitments']]
    need(P._durable(events,pair,docs,True)==pair['accepted_at']
         and step['commitment_set']==C.CR.pin(m,P.PAIR,P.PAIR)
         and step['pair_sha256']==pair['pair_sha256']==events[C.CR.protocol_slot(pair,'pair')],
         'Previously accepted reader pair changed.')


def _rows(prior,target,ids,intake,*,reveals=False):
    """Never pass a previous source to a batch that could re-version it."""
    paths,meta,hashes,physical = intake
    old = {r['id']:r for r in prior['source']['scope']['inputs']}
    extra = set(paths)-set(old)
    need(len(ids)==len(set(ids))==(4 if reveals else 2) and set(ids)<=extra and set(old)<=set(paths)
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
    return _register(project,home,ref,target,protocol,None,prior_manifest_sha256,proposal_sha256)


def register_reveals(project,home,ref,target,initial,prefix_ref,protocol,*,
                     prior_manifest_sha256,proposal_sha256):
    """Register both disclosures and both responses without accepting a reveal."""
    return _register(project,home,ref,target,protocol,(initial,prefix_ref),
                     prior_manifest_sha256,proposal_sha256)


def _register(project,home,ref,target,protocol,prefix,prior_manifest_sha256,proposal_sha256):
    """Both branches require their own signed preflight. Never accept supplied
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
    reveals = prefix is not None
    def preflight():
        if not reveals:
            return C.propose(project,home,ref,target,protocol)
        from studio import typed_reader_reveals as V
        return V.propose(project,home,ref,target,*prefix,protocol)

    # Only the disclosure verifier may open the raw responses first, after
    # replaying both signed disclosures against a durable commitment pair.
    candidate,step = preflight()
    _proposal(candidate,step,proposal_sha256)
    m = SI.Manifest(path,project=project['name'],trust=SG.PINNED)
    prior = PC.strict(path.read_bytes())
    need(R._local(path)==stamp and PC.canon(m.d)==PC.canon(prior)
         and type(prior['rev']) is int and prior['rev']>0,'Stale reader manifest.')
    trust = SG.stamp(m.trust)
    saved = Path(ref['path'])
    files = {saved:R._local(saved)}
    outputs = [R.SN.SOURCE,R.RO.KIND]
    if reveals:
        prefix_path = Path(prefix[1]['path'])
        files[prefix_path] = R._local(prefix_path)
        outputs.append(C.CR.COMMIT_SET)
        ids = _reveal_ids(candidate,home)
        for doc in protocol['reveals']:
            p = Path(doc['path'])
            files[p] = R._local(p)
            need(files[p][1]==doc['sha256'],'Signed disclosure changed.')
    else:
        ids = C.RUN.stage_artifact_ids(candidate['stages'][-2],home)
    for i in outputs:
        p = m.file(i)
        files[p] = R._local(p)
        receipt = p.parent/R.LN.RECEIPT
        files[receipt] = R._local(receipt)
    intake = SI.collect(candidate,home,current=m,typed=True)
    rows = _rows(prior,target,ids,intake,reveals=reveals)

    # Replay signatures, assignment, receipts and every proposal input between
    # snapshots. No secondary manifest is opened while holding the write lock.
    replay = preflight()
    need(PC.canon(replay)==PC.canon((candidate,step)),'Reader preflight changed.')
    def ledger():
        if reveals:_accepted(m,step)
        else:R._ledger(m)

    def unchanged():
        return (all(R._local(p)==v for p,v in files.items())
                and SG.stamp(m.trust)==trust and R._local(path)==stamp)

    def fresh():
        need(unchanged() and SI.collect(candidate,home,current=m,typed=True)==intake and unchanged(),
             'Reader inputs, evidence, trust or manifest changed. Replay preflight.')
        _scratch(path)
    fresh()
    with m._tx():
        need(PC.canon(m.d)==PC.canon(prior) and m.source_ok(),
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
    reason = ('Disclosures and responses registered. Renew owner source permission for '
              'the exact expanded inventory before disclosure acceptance.' if reveals else
              'Commitment roots registered. Renew owner source permission for '
              'the exact expanded inventory before pair acceptance.')
    return candidate,dict(step,roots_registered=True,expanded_source_authorized=False,
                          manifest_sha256=written[1],source_scope_sha256=SG.digest(scope),
                          reason=reason)
