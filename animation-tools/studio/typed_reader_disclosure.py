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


def _owner(m,project,before):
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
    count = _progress(m.d['artifacts'],by,before)
    pending = P._ledger(events,dict(m.ledger()),src['event'],allow_pending=before and not count)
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


def _seals(m,roots,home,reveals,responses,saved,count):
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
    need(after.replace(microsecond=0)<=grant<=when<=now
         and all(CR.moment(A[i]['registered'])<=grant for i in ids),
         'Wrong disclosure renewal clock.')
    used = {c['signed']['event'] for c in commits}
    seen = dict(m.ledger())
    for i,body,doc in zip(ids,bodies,docs):
        CR.verify_doc(doc,body,m,'reveal',seen,used,when,after)
        CR.freeze_slot(seen,pair,'reveal',SG.digest(doc),body['job_id'])
        need(CR.moment(doc['signed']['time']).replace(microsecond=0)<=
             CR.moment(A[i]['registered'])<=grant,'Disclosure registration or grant is stale.')
    need(not count or seen==events,'Missing durable signed disclosure event.')
    if count:
        _,receipt = _published(m,CR.REVEAL_SET,CR.PATHS[CR.REVEAL_SET],saved)
        need(events[CR.protocol_slot(pair,'reveal-pair')]==SG.digest(receipt)
             and receipt['accepted_at']==at and receipt['commitment_set']==pin
             and receipt['pair_sha256']==pair['pair_sha256']
             and [r['reveal'] for r in receipt['reveals']]==sorted(docs,key=lambda d:d['job_id']),
             'Changed registered disclosure or durable pair receipt.')
    previous = set(events)-used-{src['event']}
    need(sum(bool(CR.RA.HEX.fullmatch(k)) for k in previous)>=2,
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
    need(seen==m.d['events'] and products[0]['pair_sha256']==pair['pair_sha256']
         and sorted(docs,key=lambda d:d['job_id'])==[r['reveal'] for r in products[0]['reveals']],
         'Durable disclosure ledger or response pair differs.')
    previous = CR.moment(at).replace(microsecond=0)
    for i,doc in zip(PRODUCTS[:count],products):
        registered = CR.moment(m.d['artifacts'][i]['registered'])
        need(previous<=registered<=CR.moment(now) and m.file(i).read_bytes()==CR.raw_document(doc),
             'Changed native disclosure receipt, register or comparison.')
        previous = registered


def _check(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,*,before):
    from studio import typed_story_advance as T
    need(home.resolve(strict=True)==home and target.resolve(strict=True)==target
         and target.is_relative_to(home) and home!=target and target.is_dir(),
         'Expected the same private reader output.')
    reveals,responses = _pins(project,initial,pair_project,home,target)
    path = target/SI.NAME
    saved,trust = {path:R._local(path)},SG.stamp(SG.PINNED)
    m = Manifest(path,project=project['name'],trust=SG.PINNED)
    roots,pending,count = _owner(m,project,before)
    ids,pin,pair,at,docs = _seals(m,roots,home,reveals,responses,saved,count)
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
    need(ids==expected and PC.canon(candidate)==PC.canon(project)
         and T.APP.verify_data_graph(project),'Different native disclosure graph.')
    for start,end,graph in ((prefix_ref,pair_ref,pair_project),(pair_ref,ref,project)):
        exact = T.CA.store_next(start['path'],graph,start['sha256'],existing_only=True)
        need(PC.canon(end)==PC.canon(exact),'Different saved disclosure project.')
        saved[Path(end['path'])] = R._local(Path(end['path']))
        need(saved[Path(end['path'])][1]==end['sha256'],'Changed saved disclosure project.')
    live = T._data_manifest(project,home,target)
    need(PC.canon(live.d)==PC.canon(m.d) and live.ledger()==m.ledger(),
         'Changed or unsigned disclosure scope.')
    inputs = SI.PD.actual_paths(project,home)
    _,codes,paths,issues = inputs
    need(not issues and not live.problems(ids,RUN.PL.POLICY),'Unverified reader inputs.')
    R._inventory(live,paths,target)
    found = set(live.d['artifacts'])-set(paths)
    saved.update(R._records(live,project,found,codes))
    _native(live,project,ids,pin,pair,at,docs,count)
    need(live.source_ok() and live.ledger()==m.ledger()
         and SI.PD.actual_paths(project,home)==inputs,'Reader ancestry changed.')
    fresh()
    complete = count==len(PRODUCTS)
    missing = 'reading-review' if complete else PRODUCTS[count]
    return dict(status='HELD',missing=missing,reason='Current '+missing+' required.',
                project_sha256=ref['sha256'],owner_event_pending=pending,
                scope_identity_sha256=SG.digest(CR.RA.scope(live)),
                source_scope_sha256=SG.digest(live.d['source']['scope']),
                commitment_set=pin,pair_sha256=pair['pair_sha256'],work_order=pair['work_order'],
                pair_accepted=True,reveal_accepted=count>0,protocol_verified=complete,
                semantic_approved=False,provider_authorized=False,execution_authorized=False,
                release_authorized=False,production_release=False)


def preflight(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref):
    return _check(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,before=True)


def checked(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref):
    return _check(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,before=False)
