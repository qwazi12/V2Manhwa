"""Read-only original disclosure replay. The signed metadata check must precede
source_ok, which hashes every root. It never replaces full live verification.
"""
import os
from pathlib import Path

from studio import typed_reader_reveals as V
from gateset import Ctx
from manifest import Manifest, SOURCE_RULE

P,R,CR,SI = V.P,V.R,V.CR,V.SI
PC,SG,RUN,need = V.PC,V.SG,V.RUN,V.need
PAIR,ORDER = P.PAIR,P.RO.KIND
PRODUCTS = (CR.REVEAL_SET,CR.REGISTER_KIND,CR.COMPARISON_KIND)


def _pins(project,initial,pair_project,home,target):
    stages = project['stages']
    need(len(stages)==12 and PC.canon(dict(project,stages=stages[:4]))==PC.canon(initial)
         and PC.canon(dict(project,stages=stages[:6]))==PC.canon(pair_project),
         'Original reader jobs and accepted pair must be unchanged.')
    def files(index,role,count):
        s = stages[index]
        need(s['id']=='src-'+role and s['kind']=='data' and len(s['files'])==count
             and set(s['assets'])==set(s['files']),'Unexpected disclosure input.')
        return [dict(path=f,sha256=s['assets'][f]['sha256']) for f in s['files']]
    first,second = V.RS.PAIR
    return V._pins(dict(reveals=files(6,P.REVEALS,2),
                        responses=files(7,first,1)+files(8,second,1)),home,target)


def _progress(artifacts,roots,before):
    required = set(roots)|{R.SN.SOURCE,ORDER,PAIR}
    count = len(set(artifacts)-required)
    need(set(artifacts)==required|set(PRODUCTS[:count]) and (before or count==len(PRODUCTS)),
         'Incomplete or unexpected disclosure roster.')
    return count


def _progress_after(artifacts,roots,extra,before):
    """An added root never substitutes for a missing native disclosure."""
    reading = R.SN.READING
    need(extra in (1,2) and reading not in roots and not set(roots)&{
         ORDER,PAIR,R.SN.SOURCE,*PRODUCTS},'Invalid post-disclosure roots.')
    if extra==1:
        need(reading not in artifacts,'Premature reading before accountability.')
    elif not before:
        need(reading in artifacts,'Current registered reading required.')
    return _progress(set(artifacts)-{reading},roots,False)


def _later(artifacts,roots,project):
    """Only whole, declared groups may supplement the earned reading."""
    prior = {R.SN.SOURCE,ORDER,PAIR,*PRODUCTS,R.SN.READING}
    need(prior.isdisjoint(roots) and prior|set(roots)<=set(artifacts),
         'Missing normalized reader evidence or changed root roles.')
    found = set(artifacts)-prior-set(roots)
    declared = set()
    for stage in project['stages'][15:]:
        if 'run' not in stage:continue
        outputs = {o['id'] for o in stage['makes']}
        need(outputs and outputs.isdisjoint(declared|prior|set(roots))
             and (outputs<=found or outputs.isdisjoint(found)),
             'Partial or aliased setup registration.')
        declared.update(outputs)
    need(found<=declared,'Foreign setup registration.')
    return found


def _owner(m,project,before,extra=0,expanded=None,*,renewal=None):
    # Verify only the existing signed declaration. No source_scope, source_ok
    # or path resolution for inputs until the independent seals replay.
    src,events = m.d['source'],m.d.get('events',{})
    scope = src.get('scope')
    need(type(scope) is dict and m.trust==SG.PINNED.resolve() and not m.d['releases']
         and src.get('authorised') is True and src['rule_version']==SOURCE_RULE
         and src['origin']==project['source']['origin']
         and PC.canon(scope['identity'])==PC.canon(CR.RA.scope(m)),
         'Foreign or unsigned disclosure scope.')
    evidence = dict(origin=src['origin'],note=src.get('note'),scope=scope)
    need(m._signed(src,'owner',action='source',i=None,gate='',rule_version=SOURCE_RULE,
                   finding='',decision='authorised',evidence=evidence)=='',
         'Signed renewed source inventory required.')
    roots = scope['inputs']
    by = {r['id']:r for r in roots}
    need(len(by)==len(roots)==len({V._name(r['path']) for r in roots})
         and all(os.path.abspath(m.file(i))==r['path'] for i,r in by.items()),
         'Duplicate signed sources.')
    if expanded is not None:
        later = _later(m.d['artifacts'],by,expanded)
        count = _progress_after(set(m.d['artifacts'])-later,by,extra,False)
        if renewal is not None:
            need(renewal['source_event']==src['event'] and renewal['source_scope_sha256']==SG.digest(scope)
                 and renewal['project']==m.project and renewal['graph_sha256']==SG.digest(expanded),
                 'Private scope does not cover the current source renewal.')
        allow = before and (not later or renewal is not None)
    elif extra:
        count = _progress_after(m.d['artifacts'],by,extra,before)
        allow = before and R.SN.READING not in m.d['artifacts']
    else:
        count = _progress(m.d['artifacts'],by,before)
        allow = before and not count
    pending = P._ledger(events,dict(m.ledger()),src['event'],allow_pending=allow)
    return by,pending,count


def _published(m,i,name,saved):
    a = m.d['artifacts'][i]
    p = Path(a['path'])
    need(a['id']==i and len(p.parts)==4 and p.parts[:2]==('.store',i)
         and '..' not in p.parts and p.name==name,'Wrong published reader metadata.')
    path = m.root/p
    saved[path] = R._local(path)
    pin = CR.pin(m,i,i)
    raw = path.read_bytes()
    need(PC.sha(raw)==pin['sha256']==saved[path][1],'Changed registered reader metadata.')
    return pin,PC.strict(raw)


def _accepted(m,roots,saved,now):
    events = m.d['events']
    order,orders = _published(m,ORDER,P.RO.PATH,saved)
    pin,pair = _published(m,PAIR,CR.PATHS[PAIR],saved)
    current = dict(scope=CR.RA.scope(m),work_order=order,source=orders['source'],
                   request_sha256=orders['request_sha256'],
                   request_seal=orders['request']['request_sha256'],
                   source_sha256=orders['request']['source_sha256'])
    rows = pair['commitments']
    docs = [r['commitment'] for r in rows]
    ordered = P.C._subjects(current,orders,[(None,d) for d in docs])
    at = CR.recover_time(events,current,'pair')
    need(at and at==pair['accepted_at'] and CR.moment(at)<=now
         and CR.moment(at).replace(microsecond=0)<=CR.moment(m.d['artifacts'][PAIR]['registered'])<=now
         and orders['scope']==current['scope'] and orders['provider_authorized'] is False
         and all(j['provider_authorized'] is False for j in orders['jobs'])
         and all(PC.canon(pair[k])==PC.canon(v) for k,v in current.items()),
         'Missing durable reader scope or pair time.')
    seen,used = dict(events),set()
    start = CR.moment(m.d['artifacts'][ORDER]['registered'])
    for _,doc,body in ordered:
        CR.verify_doc(doc,body,m,'commitment',seen,used,CR.moment(at),start)
        CR.freeze_slot(seen,current,'commitment',SG.digest(doc),body['job_id'])
    for row in rows:
        d = row['document']
        r = roots[d['id']]
        registered = CR.moment(m.d['artifacts'][d['id']]['registered'])
        need(CR.moment(row['commitment']['signed']['time']).replace(microsecond=0)<=registered<=CR.moment(at)
             and r['kind']=='data' and d==dict(id=r['id'],version=r['version'],
             sha256=r['sha256'],fingerprint=r['fp']),'Foreign commitment pin.')
    digest = SG.digest({k:v for k,v in pair.items() if k!='pair_sha256'})
    CR.freeze_slot(seen,current,'pair',digest)
    need(seen==events and pair['pair_sha256']==digest,'Commitment pair or event history changed.')
    return pin,pair,[d for _,d,_ in ordered]


def _slots(events,pair,commits,docs,accepted):
    slots = {CR.protocol_slot(pair,'pair'),CR.time_prefix(pair,'pair')+pair['accepted_at'],
             *(CR.protocol_slot(pair,'commitment',c['job_id']) for c in commits)}
    at = CR.recover_time(events,pair,'reveal-pair')
    stamps = {d['signed']['event'] for d in docs}
    if accepted:
        need(at and stamps<=set(events),'Missing durable reveal acceptance.')
        slots.update({CR.protocol_slot(pair,'reveal-pair'),CR.time_prefix(pair,'reveal-pair')+at,
                      *(CR.protocol_slot(pair,'reveal',d['job_id']) for d in docs)})
    else:
        need(at is None and stamps.isdisjoint(events),'Rolled back disclosure acceptance.')
    need(slots=={k for k in events if k.startswith('rcr:')},'Incomplete or foreign protocol ledger.')
    return at


def _subjects(roots,reveals,responses,commits):
    paths = {r['path']:r for r in roots.values()}
    need([p.sha256 for p in responses]==[c['response_sha256'] for c in commits]
         and all(p.path in paths and paths[p.path]['kind']=='data' and paths[p.path]['sha256']==p.sha256
                 for p in (*reveals,*responses)),
         'Foreign, reordered or substituted signed disclosure roots.')
    return [paths[p.path]['id'] for p in (*reveals,*responses)]


def _seals(m,roots,home,reveals,responses,saved,count,extra=0):
    now = CR.moment(CR.now())
    pin,pair,commits = _accepted(m,roots,saved,now)
    V._partition(pair,reveals,responses)
    ids = _subjects(roots,reveals,responses,commits)
    events,src,A = m.d['events'],m.d['source'],m.d['artifacts']
    docs = []
    for i,p in zip(ids,reveals):
        # Refuse physical substitution before opening a disclosure envelope.
        path = Path(p.path)
        st = path.lstat()
        need(path.resolve(strict=True)==path and roots[i]['filesystem']==dict(
             device=st.st_dev,inode=st.st_ino,size=st.st_size,mtime_ns=st.st_mtime_ns,
             ctime_ns=st.st_ctime_ns),'Changed disclosure envelope.')
        docs.append(PC.strict(V._read(p,home,saved)))
    bodies,after = V._subjects(pin,pair,A[PAIR]['registered'],now,docs,responses)
    at = _slots(events,pair,commits,docs,count>0)
    when = CR.moment(at) if at else now
    grant = CR.moment(src['time'])
    # A later owner renewal covers additional roots. It cannot be used as
    # the original cutoff for registering the already disclosed inputs.
    cutoff = grant
    if extra:
        need(count==len(PRODUCTS) and at and when.replace(microsecond=0)<=
             CR.moment(A[CR.COMPARISON_KIND]['registered'])<=grant<=now,
             'New permission must follow the completed original disclosure.')
        cutoff = when
    need(after.replace(microsecond=0)<=cutoff<=when<=now
         and all(CR.moment(A[i]['registered'])<=cutoff for i in ids),
         'Wrong disclosure renewal clock.')
    used = {c['signed']['event'] for c in commits}
    seen = dict(m.ledger())
    for i,body,doc in zip(ids,bodies,docs):
        CR.verify_doc(doc,body,m,'reveal',seen,used,when,after)
        CR.freeze_slot(seen,pair,'reveal',SG.digest(doc),body['job_id'])
        need(CR.moment(doc['signed']['time']).replace(microsecond=0)<=
             CR.moment(A[i]['registered'])<=cutoff,'Disclosure registration or grant is stale.')
    # _owner permits at most the independently verified renewal in memory.
    # Replaying disclosures must add nothing at all to that exact ledger.
    need(not count or seen==m.ledger(),'Missing durable signed disclosure event.')
    if count:
        _,receipt = _published(m,CR.REVEAL_SET,CR.PATHS[CR.REVEAL_SET],saved)
        need(events[CR.protocol_slot(pair,'reveal-pair')]==SG.digest(receipt)
             and receipt['accepted_at']==at and receipt['commitment_set']==pin
             and receipt['pair_sha256']==pair['pair_sha256']
             and [r['reveal'] for r in receipt['reveals']]==sorted(docs,key=lambda d:d['job_id']),
             'Changed registered disclosure or durable pair receipt.')
    previous = set(events)-used-{src['event']}
    need(sum(bool(CR.RA.HEX.fullmatch(k)) for k in previous)>=2+extra,
         'Original and commitment renewal history required.')
    return ids,pin,pair,at,docs


def _native(m,project,ids,pin,pair,at,docs,count):
    def context(i):
        return Ctx(RUN.R,project,m.file(i),m=m,id=i)
    rows = R.SN.source_gate(context(R.SN.SOURCE))
    need([(r['rule'],r['verdict']) for r in rows]==[('SN-01','PASS')],
         'The registered original source did not replay.')
    now = CR.now()
    seen = dict(m.ledger())
    ctx = context(PAIR)
    current,actual = CR.commit_selected(ctx,m,PAIR,checked_at=now,ledger=seen)
    need(current==pin and PC.canon(actual)==PC.canon(pair) and seen==m.ledger()
         and m.file(PAIR).read_bytes()==CR.raw_document(actual),
         'Current accepted commitment set differs.')
    if not count:
        # Current registration and signatures only, no invented acceptance.
        _,_,rows = CR.verify_reveals(ctx,m,PAIR,ids[:2],accepted_at=now,checked_at=now,ledger=seen)
        need([r['reveal'] for r in rows]==sorted(docs,key=lambda d:d['job_id']),
             'Different registered disclosures.')
        return
    products = CR.revealed_pair(ctx,m,PAIR,ids[:2],ids[2:],accepted_at=at,
                                checked_at=now,ledger=seen)
    need(seen==m.ledger() and products[0]['pair_sha256']==pair['pair_sha256']
         and sorted(docs,key=lambda d:d['job_id'])==[r['reveal'] for r in products[0]['reveals']],
         'Durable disclosure ledger or response pair differs.')
    previous = CR.moment(at).replace(microsecond=0)
    for i,doc in zip(PRODUCTS[:count],products):
        registered = CR.moment(m.d['artifacts'][i]['registered'])
        need(previous<=registered<=CR.moment(now) and m.file(i).read_bytes()==CR.raw_document(doc),
             'Changed native disclosure receipt, register or comparison.')
        previous = registered


def _extensions(project,home,target):
    """Lexical only. No path resolution or candidate commands before seals."""
    stages = project['stages']
    need(len(stages) in (13,15),'Only a review or the complete accountability request is allowed.')
    docs = []
    for stage,role in zip(stages[12:],('reading-review','reader-attestations')):
        files = stage.get('files')
        need(type(files) is list and len(files)==1 and type(files[0]) is str,
             'One independently pinned review or accountability root required.')
        f = files[0]
        path = Path(f)
        pin = stage.get('assets',{}).get(f,{}).get('sha256')
        need(path.is_absolute() and str(path)==f and path.suffix.lower()=='.json'
             and '..' not in path.parts and path.is_relative_to(home)
             and not Path(V._name(path)).is_relative_to(V._name(target)) and PC.hash_ok(pin)
             and stage==dict(id='src-'+role,department='intake',kind='data',files=[f],
                             assets={f:{'sha256':pin,'is':'exact caller-pinned '+role}})
             and not any(V._name(f)==V._name(d['path']) or pin==d['sha256'] for d in docs),
             'Foreign review or accountability root.')
        docs.append(dict(path=f,sha256=pin))
    if len(docs)==2:
        st = stages[-1]
        expected = ['src-story','source-normalization',*('src-'+k for k in V.RS.PAIR),
                    'src-reading-review','src-reader-attestations',ORDER,*CR.BIND_KINDS]
        need(st.get('id')==V.RS.READ and st.get('needs')==expected
             and not st.get('guard_inputs') and not st.get('diagnostic')
             and st.get('run')==['{py}',RUN.NORMALIZATION_WORKER,'normalize-reading'],
             'Wrong normalization worker, direct dependencies or guards.')
    return docs


def _extension_paths(original,paths,codes,added,extensions):
    # Only the exact closure computed for normalize-reading may enlarge the
    # code roster. A reused worker normally introduces no additional files.
    expected = dict(original)
    need(len(added)==len(set(added))==len(extensions) and not set(added)&set(original),
         'Aliased review or accountability root.')
    for i,d in zip(added,extensions):
        expected[i] = Path(d['path']),'data',d['sha256']
    if len(extensions)==2:
        for i in codes[V.RS.READ]:
            p,kind,pin = paths[i]
            need(kind=='code' and pin is None and p.suffix=='.py' and p.is_relative_to(RUN.R)
                 and i=='src:'+str(p.relative_to(RUN.R)) and i not in added,
                 'Foreign or substituted normalization implementation.')
            if i not in expected:
                expected[i] = paths[i]
    need(paths==expected,'Changed or extra reader source or code root.')


def _check(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,*,before,extensions=(),
           expansion=None,authority=None):
    from studio import typed_story_advance as T
    need(home.resolve(strict=True)==home and target.resolve(strict=True)==target
         and target.is_relative_to(home) and home!=target and target.is_dir(),
         'Expected the same private reader output.')
    disclosure = dict(project,stages=project['stages'][:12]) if extensions else project
    reveals,responses = _pins(disclosure,initial,pair_project,home,target)
    path = target/SI.NAME
    saved,trust = {path:R._local(path)},SG.stamp(SG.PINNED)
    m = Manifest(path,project=project['name'],trust=SG.PINNED)
    expanded = expansion[0] if expansion else None
    renewal = None
    if authority is not None:
        from studio import media_authority as MA
        doc,tools = authority
        renewal = MA.ordinary_scene_graph_before_read(expanded,V.RS.PF.canon(expanded),doc,tools,
                                                       RUN.coordinator_mode,RUN.MEDIA_MODES)
        need(renewal is not None and doc['event']!=renewal['source_event']
             and (before or doc['event'] in m.d.get('events',{})),
             'A private successor requires its own current authorization and durable event.')
    roots,pending,count = _owner(m,project,before,len(extensions),expanded,renewal=renewal)
    ids,pin,pair,at,docs = _seals(m,roots,home,reveals,responses,saved,count,len(extensions))
    def fresh():
        need(SG.stamp(SG.PINNED)==trust and all(R._local(p)==v for p,v in saved.items()),
             'Disclosure metadata or trust changed.')
    fresh()

    # Both signatures were verified before even resolving response paths.
    # Replay the exact prefix, declarations, native owner check and gates.
    saved[Path(prefix_ref['path'])] = R._saved(initial,home,prefix_ref)
    _,commit_ids = P._graph(pair_project,home,target,initial)
    ordered = sorted(pair['commitments'],key=lambda row:row['commitment']['reader'])
    need(commit_ids==[r['document']['id'] for r in ordered],'Different prior commitment order.')
    candidate,expected = V._declarations(pair_project,home,reveals,responses)
    need(ids==expected and PC.canon(candidate)==PC.canon(disclosure),'Different native disclosure graph.')
    chain,added = [pair_project,disclosure],[]
    if extensions:
        from studio import typed_reader_accountability as A
        for document in extensions:
            candidate,i = A._declarations(candidate,home,document)
            chain.append(candidate)
            added.append(i)
    need(PC.canon(candidate)==PC.canon(project) and T.APP.verify_data_graph(project),
         'Different native disclosure extension.')
    start = prefix_ref
    for graph in chain:
        end = T.CA.store_next(start['path'],graph,start['sha256'],existing_only=True)
        if graph is pair_project:
            need(PC.canon(end)==PC.canon(pair_ref),'Different saved commitment project.')
        saved[Path(end['path'])] = R._local(Path(end['path']))
        need(saved[Path(end['path'])][1]==end['sha256'],'Changed saved disclosure project.')
        start = end
    need(PC.canon(start)==PC.canon(ref),'Different saved disclosure project.')
    full,full_ref = project,ref
    if expansion:
        from studio import typed_reader_expansion as E
        def rebuild():
            if authority is None:
                return E.rebuild(project,home,ref,target,**expansion[2])
            from studio import typed_reader_private as private
            return private.rebuild(project,home,ref,target,project=expanded,ref=expansion[1],
                                   authority=authority,**expansion[2])
        full,full_ref,intake,tool_holds = rebuild()
        need(PC.canon(full)==PC.canon(expanded) and PC.canon(full_ref)==PC.canon(expansion[1]),
             'Different original factory, full setup or saved continuation.')
        saved[Path(full_ref['path'])] = R._local(Path(full_ref['path']))
        need(saved[Path(full_ref['path'])][1]==full_ref['sha256'],'Changed full setup.')
    live = T._data_manifest(full,home,target)
    need(PC.canon(live.d)==PC.canon(m.d) and live.ledger()==m.ledger(),
         'Changed or unsigned disclosure scope.')
    inputs = SI.PD.actual_paths(full,home)
    _,codes,paths,issues = inputs
    need(not issues and not live.problems([*ids,*added],RUN.PL.POLICY),'Unverified reader inputs.')
    if extensions:
        _,_,original,faults = SI.PD.actual_paths(disclosure,home)
        need(not faults,'Incomplete original implementation.')
        subset = paths
        if expansion:
            _,prior_code,subset,issues = SI.PD.actual_paths(project,home)
            need(not issues and all(codes[k]==v for k,v in prior_code.items())
                 and all(paths.get(k)==v for k,v in subset.items())
                 and intake[0]==paths and SI.collect(full,home,current=live,typed=True)==intake,
                 'Changed reader implementation or full inventory.')
        _extension_paths(original,subset,codes,added,extensions)
    R._inventory(live,paths,target)
    found = set(live.d['artifacts'])-set(paths)
    if expansion:
        later = _later(live.d['artifacts'],paths,full)
        _later_records(live,full,home,full_ref,later,saved)
        found -= later
    saved.update(R._records(live,project,found,codes))
    _native(live,project,ids,pin,pair,at,docs,count)
    if extensions:
        next_hold,decisions = _review(live,project,disclosure,home,added,ids[2:],expanded)
        # A newly persisted reading event cannot replace an older consent.
        excluded = {live.d['source']['event'],*decisions,*(d['signed']['event'] for d in docs),
                    *(r['commitment']['signed']['event'] for r in pair['commitments'])}
        previous = set(live.d['events'])-excluded
        need(sum(bool(CR.RA.HEX.fullmatch(k)) for k in previous)>=2+len(extensions)+bool(expansion),
             'Earlier reader grant history is incomplete.')
    if expansion:
        again = rebuild()
        need(PC.canon(again[0])==PC.canon(full) and PC.canon(again[1])==PC.canon(full_ref)
             and again[2]==intake and PC.canon(again[3])==PC.canon(tool_holds),
             'Changed completed entry, report, setup, inventory or tool status.')
    need(live.source_ok() and live.ledger()==m.ledger()
         and SI.PD.actual_paths(full,home)==inputs,'Reader ancestry changed.')
    fresh()
    complete = count==len(PRODUCTS)
    missing = next_hold if extensions else ('reading-review' if complete else PRODUCTS[count])
    result = dict(status='HELD',missing=missing,reason='Current '+missing+' required.',
                project_sha256=full_ref['sha256'],owner_event_pending=pending,
                scope_identity_sha256=SG.digest(CR.RA.scope(live)),
                source_scope_sha256=SG.digest(live.d['source']['scope']),
                commitment_set=pin,pair_sha256=pair['pair_sha256'],work_order=pair['work_order'],
                pair_accepted=True,reveal_accepted=count>0,protocol_verified=complete,
                semantic_approved=False,provider_authorized=False,execution_authorized=False,
                release_authorized=False,production_release=False)
    if expansion:
        result.update(missing='current-setup-replay',reason='Current setup runner checks required.',
                      normalized_reading=CR.pin(live,R.SN.READING,R.SN.READING),tool_holds=tool_holds)
        fresh()
    return result


def preflight(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref):
    return _check(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,before=True)


def checked(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref):
    return _check(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,before=False)


def checked_prefix(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,*,before=False):
    """Replay the complete disclosure under renewed consent for the review
    or accountability request. Before the runner an owner event may be pending.
    Afterwards the owner event and any reading output must be durable.
    """
    need(type(before) is bool,'Expected an explicit preflight or completed replay.')
    extensions = _extensions(project,home,target)
    return _check(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,
                  before=before,extensions=extensions)


def _review(m,project,disclosure,home,added,readers,expanded=None):
    from studio import typed_reader_accountability as A
    records = m.d['artifacts']
    approved = CR.moment(m.d['source']['time'])
    def registered(i):
        return CR.moment(records[i]['registered'])
    def document(i):
        CR.RA.pin(m,i)
        return PC.strict(m.file(i).read_bytes())
    review = document(added[0])
    protocol,source,pair = A.verify_review(disclosure,home,m,review)
    need(pair==readers and registered(CR.COMPARISON_KIND)<=registered(added[0])<=approved
         and A._time(review['signed']).replace(microsecond=0)<=registered(added[0]),
         'Review or source renewal does not follow its registered comparison.')
    if len(added)==1:
        return 'reader-attestations',{review['signed']['event']}

    bundle = document(added[1])
    stage = project['stages'][-1]
    selected = [source,R.SN.SOURCE,*readers,*added,ORDER,*CR.BIND_KINDS]
    need(stage['inputs']==selected and RUN.coordinator_mode(stage)=='normalize-reading'
         and registered(added[0])<=registered(added[1])<=approved
         and PC.canon(bundle['protocol'])==PC.canon(protocol),
         'Wrong normalization parents, registration order or protocol pins.')
    stamps = [r['signed'] for r in bundle['readers']]+[bundle['reviewer']['signed']]
    events = {s['event'] for s in [review['signed'],*stamps]}
    need(len(stamps)==3 and len(events)==4 and all(
         A._time(s).replace(microsecond=0)<=registered(added[1]) for s in stamps),
         'Missing, repeated or future accountability stamp.')
    # Independently verify both reader and reviewer signatures before any
    # request can reach normalization. The proposal verifier does not write.
    A.verify_accountability(dict(project,stages=project['stages'][:13]),home,m,bundle)
    sid = R.SN.READING
    if sid not in records:
        return V.RS.READ,events
    ledger = dict(m.ledger())
    c = Ctx(RUN.R,expanded or project,m.file(sid),m=m,id=sid)
    rows = R.SN.reading_gate(c)
    clock = (registered(added[1])<=registered(sid)<=approved if expanded
             else approved<=registered(sid)<=CR.moment(CR.now()))
    need([(r['rule'],r['verdict']) for r in rows]==[('SN-02','PASS'),('SN-03','PASS')]
         and clock and events<=set(m.d['events']) and m.ledger()==ledger,
         'Missing durable normalized reading or current checks.')
    return 'compile-plan',events


def _later_records(m,project,home,ref,later,saved):
    """Never grant setup credit from the prefix. Check already registered
    outputs against the actual runner sources, selected roles and receipts.
    The ordinary runner still owns all stage gates and review holds.
    """
    if not later:return
    loaded,base,target,expected,loose = R.LN.required(ref['path'],m.root)
    need(base==home and target==m.root and PC.canon(loaded)==PC.canon(project),
         'Different setup project or output.')
    active = {expected[i]['stage'] for i in later}
    need(not any(s in active for s,_,_ in loose),'Unresolved setup stage input.')
    for i in later:
        e,a = expected[i],m.d['artifacts'][i]
        st = e['st']
        out, = [o for o in st['makes'] if o['id']==i]
        parts = Path(a['path']).parts
        need(a['id']==i and a['kind']==e['kind'] and type(a['version']) is int
             and a['version']>0 and type(a['draft']) is bool and e['file'] is None
             and {r['id'] for r in a['parents']}==e['inputs']
             and {r['id'] for r in a.get('guard_parents',())}==e['guards']
             and len(parts)>=4 and parts[:2]==('.store',st['id'])
             and parts[2].startswith(R.LN.key_of(st,a)+'-')
             and parts[3:]==Path(out['path']).parts,
             'Different setup publication, code or input roles.')
        path = m.file(i)
        receipt = m.root.joinpath(*parts[:3],R.LN.RECEIPT)
        saved[path] = R._local(path)
        saved[receipt] = R._local(receipt)
    SI.PD.MG.read_tree(m,later)
    need(not R.LN.unproven(m,later,project['stages']),'Stale or missing setup receipt.')


def _marker(project,initial,home):
    """Pure reconstruction from the already loaded original four stages."""
    need(len(project['stages'])>15 and project['name']==initial['name'],
         'Expected the complete setup for the original reader project.')
    reviewed = dict(initial,stages=project['stages'][:15])
    digest = PC.sha(V.RS.PF.canon(reviewed))
    marker = dict(path=str(home/('project.next-'+digest+'.json')),sha256=digest)
    need(project.get('reader_prefix')==marker,
         'The expanded graph does not preserve the exact saved reading.')
    return reviewed,dict(marker,requires_fresh_exact_scope=True)


def checked_expanded(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,*,
                     entry_spec,entry_sha256,report_sha256,before=False,authority=None):
    """Reconstruct the one-scene setup only after disclosure verification.

    The entry and report belong to the completed story. Neither they nor the
    additional assets may be opened before the original reader seals replay.
    """
    need(type(before) is bool and PC.hash_ok(entry_sha256) and PC.hash_ok(report_sha256),
         'Pinned completed entry and report required.')
    reviewed,record = _marker(project,initial,home)
    docs = _extensions(reviewed,home,target)
    entry = dict(entry_spec=entry_spec,entry_sha256=entry_sha256,report_sha256=report_sha256)
    return _check(reviewed,home,record,target,initial,prefix_ref,pair_project,pair_ref,
                  before=before,extensions=docs,expansion=(project,ref,entry),authority=authority)
