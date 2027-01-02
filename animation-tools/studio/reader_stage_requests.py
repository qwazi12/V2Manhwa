"""Prepare native reader stages from pinned original typed-story evidence.

Only declarations are built here. Envelope consistency cannot establish trust,
source permission, a live manifest fingerprint, durable pair acceptance, or
a valid signature. The existing reader and normalization workers own those
checks. In particular, no raw response is decoded as part of this helper.
"""
from copy import deepcopy
from pathlib import Path

from motion import worker as W
from plan import readings as RD
from studio import department_graph as DG, production_contract as PC, project_factory as PF
from studio import reader_attestation as RA, reader_commit_reveal as CR, reader_work_orders as RO
from studio import run as RUN

GROUPS = {'commitments': 'reader-commitment-documents', 'reveals': 'reader-reveal-documents'}
READ = 'reading-normalization'
PAIR = ('reader-first', 'reader-second')
ROOTS = ('story', 'reader-roster', *PAIR, 'reader-register', 'reading-review', 'reader-attestations')
RESERVED = {*CR.MODES, *('src-' + r for r in GROUPS.values())}
need = PF.need


def _pin(p, expected, digest=None):
    need(type(p) is dict and set(p) == {'id', 'version', 'fingerprint', 'sha256'}
         and p['id'] == expected and type(p['version']) is int and p['version'] > 0
         and W.ishex(p['fingerprint']) and W.ishex(p['sha256'])
         and (digest is None or p['sha256'] == digest), 'wrong reader subject pin ' + expected)
    return p


def _evidence(project, roots, raw, docs):
    """Order the two phases by actual addressed reader, never by caller order."""
    roster = RO.roster(W.exact_json(raw['reader-roster'], 'reader roster'))
    text, _ = PF.source_text(raw['story'], 'typed-text')
    q = RD.request(text)
    request_hash = W.sha(RO.RL.canon(q))
    first = docs['commitments'][0][1]
    scope = first.get('scope')
    need(type(scope) is dict and set(scope) == {'project', 'scope_id', 'manifest', 'root',
                                                'root_dev', 'root_ino'}
         and scope['project'] == project['name'] and isinstance(scope['scope_id'], str)
         and RA.HEX.fullmatch(scope['scope_id']) and type(scope['root_dev']) is int
         and type(scope['root_ino']) is int and all(isinstance(scope[k], str) and scope[k]
                                                   for k in ('manifest', 'root')),
         'foreign reader project or malformed manifest scope')
    source = first.get('source')
    need(type(source) is dict and source.get('kind') == 'data', 'original source data required')
    src = _pin({k: v for k, v in source.items() if k != 'kind'},
               roots['story']['id'], roots['story']['hash'])
    order = _pin(first.get('work_order'), RO.KIND)
    context = dict(scope=scope, work_order=order, source=source, request_sha256=request_hash,
                   request_seal=q['request_sha256'], source_sha256=q['source_sha256'])
    events = set()

    def stamp(z, who, key=None):
        z = RA.signed(z)
        need(z['by'] == who and (key is None or z['key_id'] == key) and z['event'] not in events,
             'wrong reader, different signing key or repeated event')
        events.add(z['event'])
        return z

    readers = [r['principal'] for r in roster]
    for rows in docs.values():
        need(all(isinstance(doc.get('reader'), str) for _, doc in rows)
             and {doc['reader'] for _, doc in rows} == set(readers), 'wrong addressed reader pair')
        rows.sort(key=lambda row: row[1]['reader'])
    commits = {}
    for reader, (_, doc) in zip(roster, docs['commitments']):
        name = reader['principal']
        need(W.ishex(doc.get('job_id')), 'missing addressed reader job')
        body = CR.commit_body(context, dict(reader=name, kind=reader['kind'], id=doc['job_id']),
                              doc.get('response_sha256'))
        z = stamp(doc.get('signed'), name)
        need(W.canon(doc) == W.canon(dict(body, signed=z)), 'foreign reader commitment subject')
        commits[name] = doc
    keys = {d['signed']['key_id'] for d in commits.values()}
    need(len(keys) == len({d['job_id'] for d in commits.values()}) == 2
         and len({roots[k]['hash'] for k in PAIR}) == 2
         and {d['response_sha256'] for d in commits.values()} == {roots[k]['hash'] for k in PAIR},
         'duplicate reader job, key or changed raw response')
    after = max(CR.moment(d['signed']['time']) for d in commits.values())
    if 'reveals' not in docs:
        return False

    reveal = docs['reveals'][0][1]
    committed = _pin(reveal.get('commitment_set'), CR.COMMIT_SET)
    pair = reveal.get('pair_sha256')
    need(W.ishex(pair), 'missing accepted commitment pair seal')
    for _, doc in docs['reveals']:
        c = commits[doc['reader']]
        body = CR.reveal_body(committed, dict(pair_sha256=pair), c)
        z = stamp(doc.get('signed'), c['reader'], c['signed']['key_id'])
        need(CR.moment(z['time']) > after and W.canon(doc) == W.canon(dict(body, signed=z)),
             'premature reveal or changed commitment subject')

    review = W.exact_json(raw['reading-review'], 'reading review')
    a = W.exact_json(raw['reader-attestations'], 'reader attestations')
    need(type(review) is dict and review.get('format') == 'reading-review-1'
         and type(a) is dict and a.get('format') == RA.FORMAT, 'wrong reader review or accountability format')
    if a == dict(format=RA.FORMAT):
        # Original planning placeholder. No normalization binding before the
        # separately signed semantic review and accountability set exist.
        return False
    need(set(review) == {'format', 'decision', 'reason', 'signed'}, 'unexpected semantic review fields')
    semantic = RA.signed(review.get('signed'))
    who = semantic['by']
    stamp(semantic, who)
    need(review.get('decision') == 'accept' and isinstance(review.get('reason'), str)
         and len(review['reason'].strip()) >= 8 and semantic['key_id'] not in keys
         and RA.principal_identity(who) not in {RA.principal_identity(n) for n in readers},
         'missing separate semantic reviewer or acceptance subject')
    protocol = a.get('protocol')
    need(type(protocol) is dict and set(protocol) == {'commitment_set', 'pair_sha256', 'reveal_set',
                                                     'register', 'comparison'}
         and protocol['pair_sha256'] == pair and W.canon(protocol['commitment_set']) == W.canon(committed),
         'accountability refers to a different commitment pair')
    for key, kind in zip(('reveal_set', 'register', 'comparison'), CR.BIND_KINDS):
        _pin(protocol[key], kind)
    review_pin = _pin(a.get('review'), roots['reading-review']['id'], roots['reading-review']['hash'])
    rows = a.get('readers')
    need(type(rows) is list and len(rows) == 2 and all(type(r) is dict for r in rows),
         'two exact reader accountability rows required')
    expected = []
    for row, original in zip(rows, sorted((roots[k] for k in PAIR), key=lambda r: r['id'])):
        p = _pin(row.get('input'), original['id'], original['hash'])
        c = next(d for d in commits.values() if d['response_sha256'] == p['sha256'])
        z = stamp(row.get('signed'), c['reader'])
        expected.append(dict(name=c['reader'], input=p, job_id=c['job_id'], request_sha256=request_hash,
                             signed=z))
    reviewer = a.get('reviewer')
    need(type(reviewer) is dict, 'missing independent reviewer attestation')
    z = stamp(reviewer.get('signed'), who, semantic['key_id'])
    need(len({z['key_id'], *(r['signed']['key_id'] for r in expected)}) == 3,
         'reader accountability key reused')
    wanted = dict(format=RA.FORMAT, scope=scope, source=src, register=protocol['register'],
                  review=review_pin, protocol=protocol, work_order=order, readers=expected,
                  reviewer=dict(name=who, signed=z))
    need(W.canon(a) == W.canon(wanted), 'foreign reader accountability or stale input')
    return True


def _structure(project, home):
    return PC.project_structure(project, RUN.PL.POLICY, DG.ROOT, home)


def _footprint(by):
    return {i for i, st in by.items() if i in RESERVED
            or RUN.READER_PROTOCOL_WORKER in st.get('run', [])
            or any(o['kind'] in CR.MODES for o in st.get('makes', []))}


def protocol_refs(protocol):
    """Closed input shape shared by the entry file tracker and the factory."""
    need(type(protocol) is dict and set(protocol) in ({'commitments'}, set(GROUPS))
         and all(type(v) is list and len(v) == 2 for v in protocol.values()),
         'expected two pinned commitment documents and optionally two pinned reveals')
    refs = [ref for phase in GROUPS for ref in protocol.get(phase, [])]
    need(all(type(r) is dict and set(r) == {'path', 'sha256'} and isinstance(r['path'], str)
             and W.ishex(r['sha256']) for r in refs), 'only path and SHA-256 pins for reader documents')
    return refs


def _restore_prefix(built, home, roots, raw, complete):
    """Reconstruct the same ordered declarations as staged reader intake.

    The reference supplies no declarations or authority. The existing factory
    must have independently derived every stage, including normalization.
    """
    from series import original_source_record as OS
    ref = built['reader_prefix']
    need(complete and type(ref) is dict and set(ref) == {'path','sha256'}
         and W.ishex(ref['sha256']) and ref['path'] == str(home / ('project.next-'+ref['sha256']+'.json'))
         and built.get('render_mode') == 'ordinary-prop' and built['fps'] == [24,48,60],
         'Complete same-project reader prefix required.')
    att = W.exact_json(raw['reader-attestations'], 'reader attestations')
    need(att['protocol']['register']['sha256'] == roots['reader-register']['hash'],
         'Reader register copy differs from the attested native register.')
    ids = ['src-story', 'source-normalization', 'src-reader-roster', RO.KIND,
           'src-'+GROUPS['commitments'], CR.COMMIT_SET, 'src-'+GROUPS['reveals'],
           *('src-'+k for k in PAIR), *CR.BIND_KINDS,
           'src-reading-review', 'src-reader-attestations', READ]
    stages = built['stages']
    by = {s['id']:s for s in stages}
    need(len(by) == len(stages) and len(set(ids)) == 15 and set(ids) <= by.keys(),
         'Missing or repeated reader declarations.')
    prefix = dict(name=built['name'], fps=built['fps'], render_mode=built['render_mode'],
                  source=dict(origin=OS.ORIGIN, note='Original reader preparation only. No rights granted.'),
                  stages=[by[i] for i in ids])
    path = Path(ref['path'])
    need(PF.ref_bytes(ref, home, 'reader prefix') == PF.canon(prefix)
         and path.stat().st_nlink == 1 and not path.stat().st_mode & 0o111,
         'Different saved reader prefix.')
    built['stages'] = prefix['stages'] + [s for s in stages if s['id'] not in ids]


def _derive(project, home, protocol, *, replay):
    from series import original_source_record as OS
    home = Path(home).resolve()
    by, out, _, _, selected, guards = _structure(project, home)
    need(project.get('source', {}).get('origin') == OS.ORIGIN, 'original typed story required')
    protocol_refs(protocol)
    roots, raw, used = {}, {}, set()

    def read(ref, label, capture=True):
        need(type(ref) is dict and isinstance(ref.get('path'), str), 'expected pinned reader file')
        value = PF.ref_bytes(ref, home, label, capture=capture)
        info = Path(ref['path']).stat()
        identity = (info.st_dev, info.st_ino)
        need(identity not in used, 'reused reader document')
        used.add(identity)
        return value

    for label in ROOTS:
        sid = 'src-' + label
        need(sid in by and len(out[sid]) == 1, 'missing original reader input ' + label)
        root = roots[label] = out[sid][0]
        path = root['path']
        need(root.get('source') and root['kind'] == 'data' and by[sid] == dict(
            id=sid, department='intake', kind='data', files=[path],
            assets={path: {'sha256': root['hash'], 'is': 'exact caller-pinned ' + label}}),
            'wrong original reader source stage ' + label)
        raw[label] = read(dict(path=path, sha256=root['hash']), label,
                          capture=label not in (*PAIR, 'reader-register'))

    def check(sid, mode, output, parents):
        worker, department, makes = DG.declaration(mode, sid, dict(output_id=output))
        need(sid in by and by[sid] == dict(id=sid, department=department,
             needs=[p for p, _ in parents], diagnostic=False, run=['{py}', worker, mode],
             makes=makes, inputs=[i for _, i in parents]) and by[sid]['diagnostic'] is False
             and not guards[sid] and list(selected[sid]) == by[sid]['inputs']
             and RUN.coordinator_mode(by[sid]) == mode, 'wrong original reader stage ' + sid)

    def root_edge(label):
        return 'src-' + label, roots[label]['id']

    normalized = [root_edge('story'), ('source-normalization', 'story-source')]
    order = (RO.KIND, RO.KIND)
    check('source-normalization', 'normalize-source', 'story-source', normalized[:1])
    check(RO.KIND, RO.KIND, RO.KIND, [*normalized, root_edge('reader-roster')])
    before = [*normalized, *(root_edge(k) for k in PAIR)]
    after = [root_edge('reading-review'), root_edge('reader-attestations'), order]
    need(READ in by, 'missing factory reading stage')
    docs = {}
    for phase, refs in protocol.items():
        docs[phase] = []
        for ref in refs:
            value = W.exact_json(read(ref, phase), phase)
            need(type(value) is dict, 'invalid reader document')
            docs[phase].append((ref, value))
    complete = _evidence(project, roots, raw, docs)
    if not replay or not complete:
        check(READ, 'normalize-reading', 'story-reading', [*before, root_edge('reader-register'), *after])

    bindings, sources, requests, inputs = {}, [], [], {}

    def documents(phase):
        role = GROUPS[phase]
        sid = 'src-' + role
        refs = [r for r, _ in docs[phase]]
        st = dict(id=sid, department='intake', kind='data', files=[r['path'] for r in refs],
                  assets={r['path']: {'sha256': r['sha256'], 'is': 'exact caller-pinned ' + role}
                          for r in refs})
        bindings[role] = [sid]
        sources.append(st)
        ids = RUN.stage_artifact_ids(st, home)
        for n, (ref, i) in enumerate(zip(refs, ids)):
            inputs[role + '-' + str(n)] = dict(ref, id=i, stage=sid)
        return [(sid, i) for i in ids]

    def request(mode, edges, sid=None, output=None):
        sid = sid or mode
        requests.append(dict(id=sid, mode=mode, needs=list(dict.fromkeys(p for p, _ in edges)),
                             inputs=[i for _, i in edges], params=dict(output_id=output or mode)))
        bindings['reading-comparison' if sid == READ else mode] = [sid]

    request(CR.COMMIT_SET, [order, *documents('commitments')])
    if 'reveals' in docs:
        request(CR.REVEAL_SET, [(CR.COMMIT_SET, CR.COMMIT_SET), *documents('reveals'),
                                *(root_edge(k) for k in PAIR)])
        for mode in (CR.REGISTER_KIND, CR.COMPARISON_KIND):
            request(mode, [(CR.REVEAL_SET, CR.REVEAL_SET)])
        if complete:
            request('normalize-reading', [*before, *after, *((k, k) for k in CR.BIND_KINDS)],
                    READ, 'story-reading')

    footprint = _footprint(by)
    expected = {s[0] for s in bindings.values()} - {READ}
    need(footprint == (expected if replay else set()), 'extra, missing or duplicated reader protocol stage')
    stages = [st for st in project['stages'] if st['id'] not in footprint]
    cut = stages.index(by[READ])
    prefix = dict(project, stages=stages[:cut] + sources)
    built = DG.extend(prefix, requests, home)['project']
    built['stages'].extend(deepcopy(stages[cut + int(complete):]))
    if 'reader_prefix' in built:
        _restore_prefix(built, home, roots, raw, complete)
    _structure(built, home)
    if replay:
        need(W.canon(project) == W.canon(built), 'wrong selected reader documents, producers or order')
    return built, bindings, inputs


def attach(project, home, protocol=None):
    """Insert only fully supplied phases. Report missing inputs and retain live gates."""
    if protocol is None:
        need(not _footprint(_structure(project, Path(home).resolve())[0]), 'reader protocol already present')
        built, bindings, inputs = deepcopy(project), {}, {}
    else:
        built, bindings, inputs = _derive(project, home, protocol, replay=False)
    pending = next((k for k in (*GROUPS.values(), 'reading-comparison') if k not in bindings), None)
    return dict(project=built, bindings=bindings, inputs=inputs, missing=pending,
                protocol_verified=False, production_release=False, provider_authorized=False,
                hold='Current source authorization, registered work orders, durable reader protocol '
                     'acceptance and independent signatures still require live verification.')


def prepared_bindings(project, home):
    """Replay exact native declarations before assigning any prepared scope roles."""
    home = Path(home).resolve()
    by, out, *_ = _structure(project, home)
    if not _footprint(by):
        need('reader_prefix' not in project, 'Missing native reader protocol.')
        return {}
    protocol = {}
    for phase, role in GROUPS.items():
        sid = 'src-' + role
        if sid in by:
            need(len(out[sid]) == 2 and all(o.get('source') and o['kind'] == 'data' for o in out[sid]),
                 'invalid reader protocol document stage')
            protocol[phase] = [dict(path=o['path'], sha256=o['hash']) for o in out[sid]]
    return _derive(project, home, protocol, replay=True)[1]
