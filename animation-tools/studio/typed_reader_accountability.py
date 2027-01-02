"""Read-only review and accountability proposals for an accepted native disclosure."""
import datetime
from pathlib import Path

from studio import typed_reader_disclosure as D
from gateset import Ctx

V,R,CR,SI = D.V,D.R,D.CR,D.SI
PC,SG,RUN,need = D.PC,D.SG,D.RUN,D.need
RS,SN,RA,RO = V.RS,CR.SN,CR.RA,CR.RO
REVIEW,ATTEST = 'reading-review','reader-attestations'


def _pin(document,home):
    need(type(document) is dict and set(document)=={'path','sha256'}
         and type(document['path']) is str and type(document['sha256']) is str
         and PC.hash_ok(document['sha256']),'Expected a single pinned review document.')
    pin = V._Pin(**document)
    p = Path(pin.path)
    need(p.is_absolute() and str(p)==pin.path and '..' not in p.parts
         and p.is_relative_to(home) and p.suffix.lower()=='.json','Expected local review metadata.')
    return pin


def _ids(project,home,stages):
    by = {s['id']:s for s in project['stages']}
    need(len(by)==len(project['stages']) and all(s in by for s in stages),
         'Missing or repeated reader producer.')
    out = []
    for s in stages:
        ids = RUN.stage_artifact_ids(by[s],home)
        need(len(ids)==1,'Expected one direct reader product.')
        out.append(ids[0])
    need(len(set(out))==len(out),'Repeated reader selection.')
    return out


def _declarations(project,home,document):
    """One exact new source. Only the second proposal can request normalization."""
    n = len(project['stages'])
    need(n in (12,13),'Expected disclosed reader evidence or registered semantic review.')
    role = REVIEW if n==12 else ATTEST
    pin = _pin(document,home)
    root = dict(id='src-'+role,department='intake',kind='data',files=[pin.path],
                assets={pin.path:{'sha256':pin.sha256,'is':'exact caller-pinned '+role}})
    candidate = dict(project,stages=[*project['stages'],root])
    i, = _ids(candidate,home,[root['id']])
    if role==ATTEST:
        deps = ['src-story',R.NORMALIZE,*('src-'+k for k in RS.PAIR),
                'src-'+REVIEW,root['id'],RO.KIND,*CR.BIND_KINDS]
        q = dict(id=RS.READ,mode='normalize-reading',needs=deps,inputs=_ids(candidate,home,deps),
                 params=dict(output_id=SN.READING))
        candidate = RS.DG.extend(candidate,[q],home)['project']
    RS._structure(candidate,home)
    need(PC.canon(dict(candidate,stages=candidate['stages'][:n]))==PC.canon(project),
         'Reader continuation changed existing declarations.')
    return candidate,i


def _time(stamp):
    # plan.readings.review emits +00:00. RA.signed validates UTC in either form.
    return datetime.datetime.fromisoformat(RA.signed(stamp)['time'].replace('Z','+00:00'))


def _semantic(doc,owner,commitments,earliest,now):
    PC.exact(doc,'format decision reason signed','semantic reading review')
    need(doc['format']=='reading-review-1' and doc['decision']=='accept'
         and type(doc['reason']) is str and len(doc['reason'].strip())>=8,
         'Independent signed acceptance with a reason required.')
    z = RA.signed(doc['signed'])
    others = [owner,*(c['signed'] for c in commitments)]
    need(earliest<=_time(z)<=now and len(commitments)==2
         and all(z['event']!=s['event'] and z['key_id']!=s['key_id']
                 and RA.principal_identity(z['by'])!=RA.principal_identity(s['by']) for s in others),
         'Stale, future or non-independent semantic review.')


def _live(project,m):
    """Called after the independent disclosure seals have replayed. Never merge events."""
    live = D.Manifest(m.path,project=project['name'],trust=SG.PINNED)
    need(m.trust==live.trust and PC.canon(live.d)==PC.canon(m.d) and live.source_ok(),
         'Changed or unauthorized reader input scope.')
    return live


def verify_review(project,home,m,doc):
    """Rebuild the reviewed comparison using the sealed response pair and current source."""
    live = _live(project,m)
    events = dict(live.ledger())
    source,*readers = _ids(project,home,['src-story',*('src-'+k for k in RS.PAIR)])
    c = Ctx(RUN.R,project,live.file(CR.COMPARISON_KIND),m=live,id=CR.COMPARISON_KIND)
    protocol = CR.binding(c,live,RO.KIND,*CR.BIND_KINDS,readers)
    commits = PC.strict(live.file(CR.COMMIT_SET).read_bytes())['commitments']
    earliest = CR.moment(live.d['artifacts'][CR.COMPARISON_KIND]['registered'])
    _semantic(doc,live.d['source'],[r['commitment'] for r in commits],earliest,CR.moment(CR.now()))
    text = live.file(source).read_bytes().decode('utf8')
    reg = PC.strict(live.file(CR.REGISTER_KIND).read_bytes())
    result = CR.RD.compare(text,[live.file(i).read_bytes() for i in readers],reg,review=doc)
    original = dict(result,reading=dict(result['reading'],review=None))
    need(not result['disagreements'] and not result['ungrounded'] and not result['reading']['unresolved']
         and CR.raw_document(original)==live.file(CR.COMPARISON_KIND).read_bytes(),
         'Unresolved or changed independent comparison.')
    src = SN.derive_source(SN._rows(live,[source]),source)
    SN._review(live,src,result['reading'],dict(live.ledger()))
    need(live.source_ok() and live.ledger()==events,'Changed native reader event history.')
    return protocol,source,readers


def _accountability_shape(doc,recipe,review,comparison_at,registered,now):
    """Strict byte-equivalent subjects before the native checks of all three signatures."""
    need(type(doc) is dict and type(doc.get('readers')) is list and len(doc['readers'])==2
         and all(type(r) is dict for r in doc['readers']) and type(doc.get('reviewer')) is dict,
         'Exact reader pair and reviewer required.')
    sem = RA.signed(review['signed'])
    rows = sorted(recipe['readers'],key=lambda r:r['input']['id'])
    expected = []
    for row,actual in zip(rows,doc['readers']):
        z = RA.signed(actual.get('signed'))
        need(z['by']==row['name'] and comparison_at<=_time(z)<=now,
             'Wrong accountable reader or signature clock.')
        subject = {k:row[k] for k in ('name','input','job_id','request_sha256')}
        expected.append(dict(**subject,signed=z))
    z = RA.signed(doc['reviewer'].get('signed'))
    stamps = [r['signed'] for r in expected]+[z]
    need(len({s['event'] for s in [sem,*stamps]})==4 and len({s['key_id'] for s in stamps})==3
         and z['by']==sem['by'] and z['key_id']==sem['key_id']
         and max(registered,_time(sem),*(_time(r['signed']) for r in expected))<=_time(z)<=now,
         'Reused, foreign or premature reviewer countersignature.')
    wanted = dict(format=RA.FORMAT,**recipe['context'],readers=expected,
                  reviewer=dict(name=sem['by'],signed=z))
    need(PC.canon(doc)==PC.canon(wanted),'Foreign, stale or reordered accountability subjects.')


def verify_accountability(project,home,m,doc):
    """Recheck the independently registered semantic review before accountability."""
    live = _live(project,m)
    ledger = dict(live.ledger())
    review_id, = _ids(project,home,['src-'+REVIEW])
    _,review = CR.root_doc(live,review_id,'registered semantic review')
    protocol,source,readers = verify_review(project,home,live,review)
    artifacts = live.d['artifacts']
    comparison_at = CR.moment(artifacts[CR.COMPARISON_KIND]['registered'])
    registered = CR.moment(artifacts[review_id]['registered'])
    now = CR.moment(CR.now())
    need(_time(review['signed']).replace(microsecond=0)<=registered<=CR.moment(live.d['source']['time'])<=now,
         'Review was not registered before the renewed source grant.')
    c = Ctx(RUN.R,project,live.file(RO.KIND),m=live,id=RO.KIND)
    recipe = RO.unsigned_accountability(c,live,RO.KIND,readers,CR.REGISTER_KIND,review_id,protocol=protocol)
    _accountability_shape(doc,recipe,review,comparison_at,registered,now)
    need(RA.verify(live,doc,source,CR.REGISTER_KIND,readers,review_id,
                   ledger=dict(ledger),work_order=RO.KIND,protocol=protocol,ctx=c)
         and live.source_ok() and live.ledger()==ledger,'Changed reader event history.')
    return protocol,source,readers


def propose(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,document):
    """Append only the next supplied root. No registration or event writes."""
    from studio import typed_story_advance as T
    n = len(project['stages'])
    need(n in (12,13),'Current disclosed pair or approved review prefix required.')
    pin = _pin(document,home)
    need(not Path(V._name(pin.path)).is_relative_to(V._name(target)),
         'Independent metadata must be outside the reader output.')
    checker = D.checked if n==12 else D.checked_prefix
    args = project,home,ref,target,initial,prefix_ref,pair_project,pair_ref
    checked = checker(*args)
    need(checked['status']=='HELD' and checked['missing']==(REVIEW if n==12 else ATTEST)
         and checked['pair_accepted'] is True and checked['reveal_accepted'] is True
         and checked['protocol_verified'] is True and checked['owner_event_pending'] is False,
         'Durable signed disclosure and exact approved source inventory required.')
    saved = {p:R._local(p) for p in (target/SI.NAME,Path(ref['path']),
                                     Path(prefix_ref['path']),Path(pair_ref['path']))}
    trust = SG.stamp(SG.PINNED)
    m = T._data_manifest(project,home,target)
    need(m.ledger()==m.d['events'] and SG.digest(m.d['source']['scope'])==checked['source_scope_sha256']
         and SG.digest(RA.scope(m))==checked['scope_identity_sha256'],'Different signed reader inventory.')
    original = {v['id']:v for v in m.d['source']['scope']['inputs']}
    protected = {V._name(p) for p in saved}|{V._name(a['path']) for a in original.values()}
    need(V._name(pin.path) not in protected,'A new reader document must have its own path.')
    doc = PC.strict(V._read(pin,home,saved))
    verify = verify_review if n==12 else verify_accountability
    protocol,_,_ = verify(project,home,m,doc)
    stamps = [doc] if n==12 else [*doc['readers'],doc['reviewer']]
    need(all(r['signed']['event'] not in m.ledger() for r in stamps),
         'A proposed reader decision has already been recorded.')
    need(protocol['commitment_set']==checked['commitment_set']
         and protocol['pair_sha256']==checked['pair_sha256'],'Different accepted commitment pair.')
    candidate,i = _declarations(project,home,vars(pin))
    T.APP.verify_data_graph(candidate)
    inventory = SI.collect(candidate,home,current=m,typed=True)
    paths,meta,hashes,physical = inventory
    extra = set(paths)-set(original)
    need(set(original)<=set(paths) and i in extra and extra.isdisjoint(m.d['artifacts'])
         and (n==13 or extra=={i})
         and paths[i][1]=='data' and hashes[i]==pin.sha256 and meta[i]==(False,None)
         and all(paths[j][1]=='code' for j in extra-{i})
         and all(hashes[j]==a['sha256'] and physical[j]==a['filesystem'] for j,a in original.items()),
         'Expected one new signed root plus any added implementation code.')
    need(checker(*args)==checked and SI.collect(candidate,home,current=m,typed=True)==inventory
         and m.source_ok() and m.ledger()==m.d['events'] and SG.stamp(SG.PINNED)==trust
         and all(R._local(p)==v for p,v in saved.items()),'Changed reader sources, project or trust.')
    code = 'READER_REVIEW_SOURCE_CONSENT_REQUIRED' if n==12 else 'READER_ATTESTATION_SOURCE_CONSENT_REQUIRED'
    return candidate,dict(status='HELD',code=code,
        reason='Register the new signed input on the same manifest and renew source consent.',
        project_sha256=PC.sha(T.APP.FACTORY.canon(candidate)),work_order=checked['work_order'],
        scope_identity_sha256=checked['scope_identity_sha256'],commitment_set=checked['commitment_set'],
        pair_sha256=checked['pair_sha256'],roots_registered=False,source_authorization_required=True,
        semantic_approved=False,reading_approved=False,execution_authorized=False,
        provider_authorized=False,production_release=False,release_authorized=False)
