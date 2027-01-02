"""Read-only replay of a registered original story's first reader pair."""
from pathlib import Path

from studio import typed_reader_commitments as C, typed_reader_resume as R
from gateset import Ctx

CR,RO,SI,need = C.CR,C.RO,C.SI,C.need
PC,SG,RUN = C.PC,C.SG,C.RUN
PAIR = CR.COMMIT_SET
REVEALS = C.RS.GROUPS['reveals']


def _graph(project,home,target,initial):
    """Rebuild only the two additional declarations, never a supplied worker."""
    stages = project['stages']
    need(len(stages)==6 and PC.canon(dict(project,stages=stages[:4]))==PC.canon(initial),
         'Expected the unchanged four-stage reader prefix and one commitment pair.')
    root = stages[4]
    need(root.get('id')=='src-'+C.ROLE and root.get('kind')=='data'
         and type(root.get('files')) is list and len(root['files'])==2
         and type(root.get('assets')) is dict and set(root['files'])==set(root['assets']),
         'Only two pinned reader commitment roots may follow the reader orders.')
    refs = C._refs(dict(commitments=[dict(path=f,sha256=root['assets'][f]['sha256'])
                                     for f in root['files']]))
    for r in refs:
        p = Path(r['path'])
        need(p.is_absolute() and str(p)==r['path'] and p.is_relative_to(home)
             and not p.is_relative_to(target) and p.suffix.lower()=='.json'
             and p.resolve(strict=True)==p,'Expected a distinct local reader commitment.')
    candidate,ids = C._declarations(initial,home,refs)
    need(PC.canon(candidate)==PC.canon(project),'Changed reader pair selection or command.')
    return refs,ids


def _outputs(artifacts,roots):
    found = set(artifacts)-set(roots)
    required = {R.SN.SOURCE,RO.KIND}
    need(set(roots)<=set(artifacts) and found in (required,required|{PAIR}),
         'Missing reader ancestry or unexpected evidence beyond the commitment pair.')
    return found


def _durable(events,current,docs,accepted):
    """Even a matching reconstructed record cannot supply missing ledger entries."""
    slots = {k for k in events if k.startswith('rcr:')}
    stamps = {doc['signed']['event'] for doc in docs}
    at = CR.recover_time(events,current,'pair')
    if not accepted:
        need(not slots and stamps.isdisjoint(events),'Partial or rolled back commitment acceptance.')
        return None
    need(at is not None and stamps<=set(events) and slots=={
             CR.protocol_slot(current,'pair'),CR.time_prefix(current,'pair')+at,
             *(CR.protocol_slot(current,'commitment',doc['job_id']) for doc in docs)},
         'Missing or foreign durable pair acceptance.')
    return at


def _clock(artifacts,ids,docs,owner_time,now,accepted_at):
    # The manifest timestamps registration and owner signatures to seconds.
    # Reader and coordinator timestamps may retain fractional seconds.
    grant,checked = CR.moment(owner_time),CR.moment(now)
    start = CR.moment(artifacts[RO.KIND]['registered'])
    need(start<=grant<=checked,'Stale owner authority or future reader grant.')
    for i,doc in zip(ids,docs):
        signed = CR.moment(doc['signed']['time'])
        registered = CR.moment(artifacts[i]['registered'])
        need(start<=signed and signed.replace(microsecond=0)<=registered<=grant,
             'Commitment registration or owner consent predates current work.')
    if accepted_at is not None:
        accepted = CR.moment(accepted_at)
        published = CR.moment(artifacts[PAIR]['registered'])
        need(grant<=accepted and accepted.replace(microsecond=0)<=published<=checked,
             'Pair must follow its source grant and precede current registration.')


def _ledger(events,verified,owner_event,*,allow_pending):
    """Only source_ok's independently verified new owner event may be pending."""
    need(type(events) is dict and isinstance(owner_event,str) and C.RA.HEX.fullmatch(owner_event)
         and PC.hash_ok(verified.get(owner_event)) and all(PC.hash_ok(v) for v in events.values()),
         'Missing current verified source event.')
    if owner_event in events:
        need(verified==events,'Conflicting or missing durable reader events.')
        return False
    need(allow_pending and verified=={**events,owner_event:verified[owner_event]},
         'Only the new signed source event may be pending before the first run.')
    return True


def preflight(project,home,ref,target,initial,prefix_ref):
    """Before the first pair run the verified renewal may still be in memory."""
    return _check(project,home,ref,target,initial,prefix_ref,before=True)


def checked(project,home,ref,target,initial,prefix_ref):
    """After the runner every counted decision must already be durable."""
    return _check(project,home,ref,target,initial,prefix_ref,before=False)


def _check(project,home,ref,target,initial,prefix_ref,*,before):
    """Replay an already saved six-stage candidate on the same physical manifest."""
    from studio import typed_story_advance as T
    need(home.resolve(strict=True)==home and target.resolve(strict=True)==target
         and target.is_relative_to(home) and target!=home and target.is_dir(),
         'The original reader directory is required.')
    saved = R._saved(initial,home,prefix_ref)
    refs,ids = _graph(project,home,target,initial)
    exact = T.CA.store_next(prefix_ref['path'],project,prefix_ref['sha256'],existing_only=True)
    need(PC.canon(ref)==PC.canon(exact) and T.APP.verify_data_graph(project),
         'Expected the saved reader commitment proposal.')
    path = Path(ref['path'])
    stamp = R._local(target/SI.NAME)
    candidate,trust = R._local(path),SG.stamp(SG.PINNED)
    need(candidate[1]==ref['sha256'],'Changed commitment project.')
    m = T._data_manifest(project,home,target)
    events,src,A = m.d.get('events',{}),m.d['source'],m.d['artifacts']
    need(not m.d['releases'] and m.trust==SG.PINNED.resolve(),'Unexpected release or trust override.')
    inputs = SI.PD.actual_paths(project,home)
    sources,codes,paths,issues = inputs
    need(not issues and sources['src-'+C.ROLE]==ids,'Missing reader roots or implementation.')
    R._inventory(m,paths,target)
    found = _outputs(A,paths)
    need(not before or PAIR not in found,'Existing reader acceptance requires strict replay.')
    # _data_manifest has just replayed source_ok using the pinned trust registry.
    verified = dict(m.ledger())
    pending = _ledger(events,verified,src['event'],allow_pending=before)
    files = R._records(m,project,found,codes)
    need(not m.problems(ids,RUN.PL.POLICY),'Unverified commitment roots.')
    def context(i):
        return Ctx(RUN.R,project,m.file(i),m=m,id=i)
    rows = R.SN.source_gate(context(R.SN.SOURCE))
    need([(r['rule'],r['verdict']) for r in rows]==[('SN-01','PASS')],
         'The registered original source did not replay.')
    ctx = context(RO.KIND)
    current,orders = CR.current(ctx,m,RO.KIND)
    need([current['source']['id']]==sources['src-story']
         and [orders['roster']['id']]==sources['src-reader-roster']
         and orders['normalized_source']['id']==R.SN.SOURCE,'Wrong reader source or roster.')
    docs = [CR.root_doc(m,i,'reader commitment')[1] for i in ids]
    ordered = C._subjects(current,orders,list(zip(refs,docs)))
    need([r for r,_,_ in ordered]==refs,'Wrong canonical reader commitment order.')
    # The signed four-stage proposal already required its durable source
    # decision. A reauthorization cannot discard all previous event history.
    excluded = {src['event'],*(d['signed']['event'] for d in docs)}
    need(any(C.RA.HEX.fullmatch(k) for k in set(events)-excluded),
         'Original signed reader history is absent.')
    now = CR.now()
    at = _durable(events,current,docs,PAIR in found)
    _clock(A,ids,docs,src['time'],now,at)
    result = dict(status='HELD',missing=PAIR,reason='Durable reader commitment acceptance required.',
                  project_sha256=ref['sha256'],scope_identity_sha256=SG.digest(C.RA.scope(m)),
                  source_scope_sha256=SG.digest(src['scope']),work_order=current['work_order'],
                  owner_event_pending=pending,pair_accepted=False,reveal_authorized=False,provider_authorized=False,
                  execution_authorized=False,release_authorized=False,production_release=False)
    seen = dict(m.ledger())
    if at is None:
        # Only validate registered phase-one inputs. The transient pair and
        # scratch ledger are discarded without publishing acceptance or a time.
        CR.commitment_set(ctx,m,RO.KIND,ids,accepted_at=now,checked_at=now,ledger=seen)
    else:
        pin,doc = CR.commit_selected(context(PAIR),m,PAIR,checked_at=now,ledger=seen)
        need(seen==events and doc['accepted_at']==at and doc['work_order']==current['work_order']
             and m.file(PAIR).read_bytes()==CR.raw_document(doc),
             'Missing durable reader evidence or changed canonical commitment pair.')
        result.update(missing=REVEALS,reason='Separate signed reveals for this accepted pair required.',
                      pair_accepted=True,commitment_set=pin,pair_sha256=doc['pair_sha256'])
    need(m.source_ok() and m.ledger()==verified
         and SI.PD.actual_paths(project,home)==inputs and R._local(m.path)==stamp
         and R._local(Path(prefix_ref['path']))==saved and R._local(path)==candidate
         and all(R._local(p)==v for p,v in files.items()) and SG.stamp(SG.PINNED)==trust,
         'Missing durable owner event or reader scope changed during replay.')
    return result
