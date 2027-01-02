"""Propose the next two reader roots on a signed original story. Never accept a pair."""
from pathlib import Path

from studio import reader_stage_requests as RS, typed_source_inventory as SI

CR,RO,RA = RS.CR,RS.RO,RS.RA
PC,RUN,SG,need = SI.PC,SI.RUN,SI.SG,SI.need
ROLE = RS.GROUPS['commitments']


def _refs(protocol):
    need(type(protocol) is dict and set(protocol)=={'commitments'},
         'Only two pinned commitment envelopes are permitted before phase one.')
    refs = RS.protocol_refs(protocol)
    need(len({r['path'] for r in refs})==len({r['sha256'] for r in refs})==2,
         'Two separate signed commitment documents required.')
    return [dict(r) for r in refs]


def _subjects(current,orders,pairs):
    """Match sealed subjects before checking the actual reader signatures."""
    jobs = {j['id']:j for j in orders['jobs']}
    need(len(pairs)==len(jobs)==2,'Two addressed readers required.')
    rows = []
    for ref,doc in pairs:
        need(type(doc) is dict and doc.get('format')==CR.COMMIT
             and PC.hash_ok(doc.get('job_id')) and doc['job_id'] in jobs,'Expected an addressed commitment only.')
        job = jobs[doc['job_id']]
        body = CR.commit_body(current,job,doc.get('response_sha256'))
        signed = RA.signed(doc.get('signed'))
        need(signed['by']==job['reader'] and PC.canon(doc)==PC.canon(dict(body,signed=signed)),
             'Foreign or changed signed reader commitment subject.')
        rows.append((ref,doc,body))
    need({b['job_id'] for _,_,b in rows}==set(jobs)
         and len({RA.principal_identity(b['reader']) for _,_,b in rows})==2
         and len({b['response_sha256'] for _,_,b in rows})==2
         and all(len({d['signed'][k] for _,d,_ in rows})==2 for k in ('key_id','event')),
         'Missing job, repeated identity, signing event, key or response hash.')
    return sorted(rows,key=lambda r:r[2]['reader'])


def _declarations(project,home,refs):
    """Same ordering, root description and native worker as RS._derive."""
    sid = 'src-'+ROLE
    root = dict(id=sid,department='intake',kind='data',files=[r['path'] for r in refs],
                assets={r['path']:{'sha256':r['sha256'],'is':'exact caller-pinned '+ROLE} for r in refs})
    ids = RUN.stage_artifact_ids(root,home)
    q = dict(id=CR.COMMIT_SET,mode=CR.COMMIT_SET,needs=[RO.KIND,sid],
             inputs=[RO.KIND,*ids],params=dict(output_id=CR.COMMIT_SET))
    prefix = dict(project,stages=[*project['stages'],root])
    candidate = RS.DG.extend(prefix,[q],home)['project']
    need(PC.canon(dict(candidate,stages=candidate['stages'][:-2]))==PC.canon(project)
         and RUN.coordinator_mode(candidate['stages'][-1])==CR.COMMIT_SET,
         'Reader declaration changed the original prefix.')
    return candidate,ids


def propose(project,home,ref,target,protocol):
    """Return an in-memory graph and mandatory stop. No registration or writes.

    A new data root cannot be passed to CR.commitment_set against the old
    owner grant. Check the pending envelopes with CR's original verifier.
    Only the coordinator can record a pair after the expanded source grant.
    """
    from gateset import Ctx
    from studio import typed_story_advance as T, typed_reader_resume as R
    refs = _refs(protocol)
    need(home.resolve(strict=True)==home and target.resolve(strict=True)==target
         and target!=home and target.is_relative_to(home) and target.is_dir(),
         'Expected the original local reader output.')
    saved = R._saved(project,home,ref)
    stamp = R._local(target/SI.NAME)
    trust = SG.stamp(SG.PINNED)
    m = T._data_manifest(project,home,target)
    checked = R.checked(project,home,ref,target,m)
    need(checked['status']=='HELD' and checked['missing']==ROLE,
         'Current signed source, normalization and registered reader jobs required.')
    ctx = Ctx(RUN.R,project,m.file(RO.KIND),m=m,id=RO.KIND)
    current,orders = CR.current(ctx,m,RO.KIND)
    need(checked['work_order']==current['work_order']
         and checked['job_ids']==[j['id'] for j in orders['jobs']]
         and checked['request_sha256']==current['request_sha256'],
         'Changed registered reader assignment.')
    existing = {m.file(i).resolve() for i in m.d['artifacts']}
    snapshots,pairs = {},[]
    for r in refs:
        p = Path(r['path'])
        need(p.is_absolute() and str(p)==r['path'] and p.is_relative_to(home)
             and not p.is_relative_to(target) and p not in existing and p!=Path(ref['path'])
             and p.suffix.lower()=='.json','Only fresh local commitment metadata allowed.')
        snapshots[p] = R._local(p)
        need(snapshots[p][1]==r['sha256'],'Commitment file changed.')
        pairs.append((r,PC.strict(SI._local(r,home))))
    rows = _subjects(current,orders,pairs)
    seen,events = dict(m.ledger()),set()
    after = CR.moment(m.d['artifacts'][RO.KIND]['registered'])
    at = CR.moment(CR.now())
    for _,doc,body in rows:
        CR.verify_doc(doc,body,m,'commitment',seen,events,at,after)
        CR.freeze_slot(seen,current,'commitment',SG.digest(doc),body['job_id'])

    candidate,ids = _declarations(project,home,[r for r,_,_ in rows])
    T.APP.verify_data_graph(candidate)
    intake = SI.collect(candidate,home,current=m,typed=True)
    paths,_,hashes,physical = intake
    original = {v['id']:v for v in m.d['source']['scope']['inputs']}
    extra = set(paths)-set(original)
    need(set(original)<=set(paths) and all(hashes[i]==a['sha256'] and physical[i]==a['filesystem']
         for i,a in original.items()) and set(ids)<=extra and extra.isdisjoint(m.d['artifacts'])
         and all(paths[i][1]=='code' for i in extra-set(ids)),
         'Proposed reader roots conflict with the current source or include foreign inputs.')
    need(R.checked(project,home,ref,target,m)==checked
         and SI.collect(candidate,home,current=m,typed=True)==intake and SG.stamp(SG.PINNED)==trust
         and R._local(m.path)==stamp and R._local(Path(ref['path']))==saved
         and all(R._local(p)==v for p,v in snapshots.items()),
         'Reader scope changed during commitment preflight.')
    return candidate,dict(status='HELD',code='READER_COMMITMENT_SOURCE_CONSENT_REQUIRED',
        reason='Both commitment roots and any added code need registration on the same manifest. '
               'Current owner consent for that expanded scope is required before pair acceptance.',
        project_sha256=PC.sha(T.APP.FACTORY.canon(candidate)),work_order=current['work_order'],
        scope_identity_sha256=checked['scope_identity_sha256'],source_authorization_required=True,
        roots_registered=False,protocol_verified=False,pair_accepted=False,reveal_authorized=False,
        execution_authorized=False,provider_authorized=False,production_release=False,release_authorized=False)
