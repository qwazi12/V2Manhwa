"""Propose original reader disclosures. No acceptance, source grant or writes."""
from dataclasses import dataclass
from pathlib import Path
import unicodedata

from studio import typed_reader_pair as P
from gateset import Ctx

CR,RS,R,SI,need = P.CR,P.C.RS,P.R,P.SI,P.need
SG,PC,RUN = P.SG,P.PC,P.RUN


@dataclass(frozen=True)
class _Pin:
    path: str
    sha256: str


def _name(path):
    return unicodedata.normalize('NFD',str(path)).casefold()


def _pins(protocol,home,target):
    """Lexical checks only. No response stat, path resolution or byte read."""
    need(type(protocol) is dict and set(protocol)=={'reveals','responses'},
         'Only signed disclosure and matching response pins required.')
    paths,hashes = set(),set()
    def group(refs):
        need(type(refs) is list and len(refs)==2,'Exactly two independent reader pins required.')
        out = []
        for r in refs:
            need(type(r) is dict and set(r)=={'path','sha256'} and type(r['path']) is str
                 and type(r['sha256']) is str and PC.hash_ok(r['sha256']),
                 'Exact metadata path and SHA-256 required.')
            pin = _Pin(**r)
            path = Path(pin.path)
            need(path.is_absolute() and str(path)==pin.path and '..' not in path.parts
                 and path.is_relative_to(home) and not Path(_name(path)).is_relative_to(_name(target))
                 and path.suffix.lower()=='.json' and _name(path) not in paths
                 and pin.sha256 not in hashes,'Expected four separate local reader documents.')
            paths.add(_name(path))
            hashes.add(pin.sha256)
            out.append(pin)
        return tuple(out)
    return group(protocol['reveals']),group(protocol['responses'])


def _partition(pair,reveals,responses):
    """A response hash cannot be relabelled as a disclosure and opened early."""
    hashes = {row['commitment']['response_sha256'] for row in pair['commitments']}
    need(len(hashes)==2 and hashes=={pin.sha256 for pin in responses}
         and hashes.isdisjoint(pin.sha256 for pin in reveals),
         'Response pins must be the two prior commitments, separate from disclosure pins.')


def _subjects(commit_pin,pair,registered,now,docs,responses):
    """Check both immutable subjects and their clocks before signature replay."""
    by = {r['commitment']['job_id']:r['commitment'] for r in pair['commitments']}
    need(len(by)==len(docs)==len(responses)==2,'Both addressed disclosures required.')
    after = max(CR.moment(pair['accepted_at']),CR.moment(registered),
                *(CR.moment(c['signed']['time']) for c in by.values()))
    rows = []
    events = {c['signed']['event'] for c in by.values()}
    for doc,response in zip(docs,responses):
        need(type(doc) is dict and type(doc.get('job_id')) is str
             and doc['job_id'] in by,'Unknown disclosure subject.')
        prior = by[doc['job_id']]
        body = CR.reveal_body(commit_pin,pair,prior)
        stamp = CR.RA.signed(doc.get('signed'))
        need(PC.canon(doc)==PC.canon(dict(body,signed=stamp))
             and stamp['by']==prior['reader'] and stamp['key_id']==prior['signed']['key_id']
             and after<CR.moment(stamp['time'])<=now and stamp['event'] not in events
             and response.sha256==body['response_sha256'],
             'Changed reader, key, clock, response pin or accepted pair.')
        events.add(stamp['event'])
        rows.append(body)
    need({r['job_id'] for r in rows}==set(by),'Incomplete disclosure pair.')
    return rows,after


def _verify(m,pin,pair,docs,responses):
    now = CR.moment(CR.now())
    bodies,after = _subjects(pin,pair,m.d['artifacts'][P.PAIR]['registered'],now,docs,responses)
    seen = dict(m.ledger())
    events = {r['commitment']['signed']['event'] for r in pair['commitments']}
    for doc,body in zip(docs,bodies):
        need(doc['signed']['event'] not in seen,'Reused signed disclosure event.')
        CR.verify_doc(doc,body,m,'reveal',seen,events,now,after)
        CR.freeze_slot(seen,pair,'reveal',SG.digest(doc),body['job_id'])
    return bodies


def _read(pin,home,snapshots):
    p = home
    for part in Path(pin.path).relative_to(home).parts:
        p = p/part
        need(not p.is_symlink(),'Aliased metadata path.')
    stamp = R._local(p)
    need(stamp[1]==pin.sha256,'Reader document changed.')
    raw = SI._local(dict(path=pin.path,sha256=pin.sha256),home)
    need(R._local(p)==stamp,'Reader document replaced during read.')
    snapshots[p] = stamp
    return raw


def _response(raw,body,orders,start,committed):
    need(type(raw) is bytes and PC.sha(raw)==body['response_sha256']
         and orders['source_mode']=='typed-text','Wrong sealed original response.')
    try:
        v = CR.RD.load(raw,orders['request']['text'])
    except (ValueError,TypeError,KeyError,IndexError) as exc:
        raise ValueError('Invalid independent response for the current original story.') from exc
    need(v['recorded_as']=='live' and v['reader']==body['reader'] and v['kind']==body['reader_kind']
         and CR.moment(start)<=CR.moment(v['made_at'])<=CR.moment(committed),
         'Response identity, reader kind or creation clock differs from the commitment.')


def _declarations(project,home,reveals,responses):
    """Native signed disclosure, register and comparison only. No reading approval."""
    need(len(reveals)==len(responses)==2,'Both disclosure and response pairs required.')
    roots = []
    def source(role,pins):
        stage = dict(id='src-'+role,department='intake',kind='data',files=[p.path for p in pins],
                     assets={p.path:{'sha256':p.sha256,'is':'exact caller-pinned '+role} for p in pins})
        roots.append(stage)
        return RUN.stage_artifact_ids(stage,home)
    ids = source(P.REVEALS,reveals)
    for role,pin in zip(RS.PAIR,responses):
        ids.extend(source(role,[pin]))
    need(len(set(ids))==len(ids)==4,'Four distinct stage sources required.')
    request = dict(id=CR.REVEAL_SET,mode=CR.REVEAL_SET,needs=[P.PAIR,*[s['id'] for s in roots]],
                   inputs=[P.PAIR,*ids],params=dict(output_id=CR.REVEAL_SET))
    requests = [request]+[dict(id=k,mode=k,needs=[CR.REVEAL_SET],inputs=[CR.REVEAL_SET],
                                params=dict(output_id=k)) for k in (CR.REGISTER_KIND,CR.COMPARISON_KIND)]
    candidate = RS.DG.extend(dict(project,stages=[*project['stages'],*roots]),requests,home)['project']
    need(PC.canon(dict(candidate,stages=candidate['stages'][:-6]))==PC.canon(project),
         'Disclosure declarations changed the accepted prefix.')
    return candidate,ids


def propose(project,home,ref,target,initial,prefix_ref,protocol):
    """Each response pin accompanies its disclosure. Return a graph and a hold."""
    from studio import typed_story_advance as T
    reveals,responses = _pins(protocol,home,target)
    args = project,home,ref,target,initial,prefix_ref
    checked = P.checked(*args)
    need(checked['status']=='HELD' and checked['pair_accepted'] is True
         and checked['missing']==P.REVEALS,'Durable commitment pair required first.')
    saved = {p:R._local(p) for p in (target/SI.NAME,Path(ref['path']),Path(prefix_ref['path']))}
    trust = SG.stamp(SG.PINNED)
    m = T._data_manifest(project,home,target)
    protected = {_name(p) for p in saved}|{_name(r['path']) for r in m.d['source']['scope']['inputs']}
    need(all(_name(p.path) not in protected for p in (*reveals,*responses)),
         'A reader disclosure cannot reuse a prior source or project.')
    ctx = Ctx(RUN.R,project,m.file(P.PAIR),m=m,id=P.PAIR)
    ledger = dict(m.ledger())
    pin,pair = CR.commit_selected(ctx,m,P.PAIR,checked_at=CR.now(),ledger=ledger)
    current,orders = CR.current(ctx,m,P.RO.KIND)
    need(ledger==m.d['events'] and pin==checked['commitment_set']
         and pair['pair_sha256']==checked['pair_sha256']
         and current['work_order']==pair['work_order']==checked['work_order']
         and current['scope']==pair['scope'],'Stale reader commitment scope.')
    def fresh():
        need(P.checked(*args)==checked and SG.stamp(SG.PINNED)==trust and m.source_ok()
             and m.ledger()==m.d['events'] and all(R._local(p)==v for p,v in saved.items()),
             'Changed signed reader inputs, registry or manifest.')
    _partition(pair,reveals,responses)
    docs = [PC.strict(_read(r,home,saved)) for r in reveals]
    bodies = _verify(m,pin,pair,docs,responses)
    fresh()
    # Until both current signatures and the durable pair have replayed,
    # the response pins above have been treated as strings only.
    raw = [_read(r,home,saved) for r in responses]
    commits = {r['commitment']['job_id']:r['commitment'] for r in pair['commitments']}
    for data,body in zip(raw,bodies):
        _response(data,body,orders,m.d['artifacts'][P.RO.KIND]['registered'],
                  commits[body['job_id']]['signed']['time'])
    sequence = sorted(range(2),key=lambda n:bodies[n]['reader'])
    candidate,ids = _declarations(project,home,[reveals[n] for n in sequence],
                                 [responses[n] for n in sequence])
    T.APP.verify_data_graph(candidate)
    inventory = SI.collect(candidate,home,current=m,typed=True)
    paths,meta,hashes,physical = inventory
    original = {v['id']:v for v in m.d['source']['scope']['inputs']}
    extra = set(paths)-set(original)
    need(set(original)<=set(paths) and set(ids)<=extra and extra.isdisjoint(m.d['artifacts'])
         and all(paths[i][1]=='data' and meta[i]==(False,None) for i in ids)
         and all(paths[i][1]=='code' for i in extra-set(ids))
         and all(hashes[i]==a['sha256'] and physical[i]==a['filesystem'] for i,a in original.items()),
         'Expected exactly the disclosure and response roots plus any added implementation code.')
    need(SI.collect(candidate,home,current=m,typed=True)==inventory,'Changed reader inventory.')
    fresh()
    return candidate,dict(status='HELD',code='READER_REVEAL_SOURCE_CONSENT_REQUIRED',
        reason='Both disclosures and both responses need registration on the same manifest '
               'and renewed owner consent before native disclosure acceptance.',
        project_sha256=PC.sha(T.APP.FACTORY.canon(candidate)),work_order=current['work_order'],
        scope_identity_sha256=checked['scope_identity_sha256'],commitment_set=pin,
        pair_sha256=pair['pair_sha256'],roots_registered=False,source_authorization_required=True,
        reveal_accepted=False,protocol_verified=False,semantic_approved=False,execution_authorized=False,
        provider_authorized=False,production_release=False,release_authorized=False)
