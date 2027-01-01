"""Disposable typed-story inputs for the setup measurement. Not a suite.

Exercise the real reader proofs on the prepared graph. The signatures belong
only to the isolated test manifest. Copying inputs for a new prepare checks
declarations, never transfers trust or authorizes a new project.
"""
from copy import deepcopy
from pathlib import Path
import tempfile

from regress import character_setup as F, keys
from gateset import Ctx
from manifest import Manifest
from motion import worker as W
from plan import planner, readings as RD
from studio import reader_attestation as RA, reader_commit_reveal as RC
from studio import reader_stage_requests as RS, reader_work_orders as RO, source_normalization as SN


def signed_inputs(test, home, spec, project):
    """Return new file refs, preserving the original spec, files and prepared outputs."""
    home = Path(home).resolve()
    test.assertEqual((spec['mode'], spec['name']), ('typed-text', project['name']))
    test.assertEqual(RS.prepared_bindings(project, home)['reading-comparison'], [RS.READ])
    by, out, _, _, selected, guards = RS._structure(project, home)
    roots = {o['path']: o for role in (*RS.ROOTS, *RS.GROUPS.values()) for o in out['src-' + role]}
    scratch = tempfile.TemporaryDirectory()
    test.addCleanup(scratch.cleanup)
    base = Path(scratch.name).resolve()
    root = base / 'project'
    root.mkdir()
    trust, people = keys.make(base / 'disposable', {
        'owner': 'owner', 'reader-a': 'reader', 'reader-b': 'reader', 'reviewer': 'reviewer'})
    m = Manifest(root / 'manifest.json', project=project['name'], trust=trust)
    c = Ctx(F.ROOT, project, m.path, m=m, id=None)
    result = deepcopy(spec)

    def original(ref):
        p = Path(ref['path'])
        test.assertEqual(p.resolve().parent, home)
        test.assertFalse(p.is_symlink())
        entry = roots[str(p)]
        test.assertEqual((entry['kind'], entry['hash']), ('data', ref['sha256']))
        raw = p.read_bytes()
        test.assertEqual(W.sha(raw), ref['sha256'])
        return entry['id'], raw

    def data(ref, raw=None):
        ident, before = original(ref)
        name = Path(ref['path']).name
        test.assertFalse((root / name).exists())
        ref.update(F.ref(root, name, before if raw is None else raw))
        m.register(ident, 'data', name)
        return ident

    def authorize():
        m.source('Disposable reader fixture roots only', True, by=people['owner'])
        test.assertTrue(m.source_ok())

    def inputs(sid):
        test.assertIs(by[sid].get('diagnostic',False), False)
        test.assertFalse(guards[sid])
        test.assertEqual(list(selected[sid]), by[sid]['inputs'])
        return by[sid]['inputs']

    def record(sid, value, gate, count=1):
        o, = by[sid]['makes']
        test.assertEqual(Path(o['path']).name, o['path'])
        with (root / o['path']).open('xb') as f:
            f.write(RC.raw_document(value))
        m.register(o['id'], o['kind'], o['path'], parents=inputs(sid))
        rows = gate(Ctx(F.ROOT, project, m.file(o['id']), m=m, id=o['id']))
        test.assertEqual([r['verdict'] for r in rows], ['PASS'] * count, rows)
        m.keep_events()
        return o['id']

    def accept(mode):
        ids = inputs(mode)
        at = RC.stage_acceptance_time(c, m, mode, ids)
        value = RC.derive_selected(c, m, mode, ids, accepted_at=at,
                                   checked_at=RC.now(), ledger=dict(m.ledger()))
        test.assertEqual(record(mode, value, RC.gate), mode)
        return value

    source = data(result['source']['ref'])
    data(result['reader_roster'])
    authorize()
    raw_id, src = SN._source_proof(c, m, SN._rows(m, inputs('source-normalization')), diagnostic=False)
    test.assertEqual(raw_id, source)
    record('source-normalization', src, SN.source_gate)
    work = RO.derive(c, m, SN._rows(m, inputs(RO.KIND)), diagnostic=False)
    order = record(RO.KIND, work, RO.gate)
    pair = result['reader_pair']
    docs = result['reader_protocol']
    responses = []
    commitments = []
    test.assertEqual([len(work['jobs']), len(docs['commitments']), len(docs['reveals'])], [2, 2, 2])
    for label, job in zip(('first', 'second'), work['jobs']):
        _, raw = original(pair[label])
        response = W.exact_json(raw, 'fixture reading')
        test.assertEqual(response['reader'], job['reader'])
        # Keep every story record unchanged. Only replace the fixture clock.
        raw = W.canon(dict(response, made_at=RC.now()))
        responses.append((pair[label], raw))
        body = RC.signing_commitment(c, m, order, job['id'], W.sha(raw))
        commitments.append(RC.sign_for_test_or_explicit_reader(body, people[job['reader']], 'commitment'))
    for ref, doc in zip(docs['commitments'], commitments):
        data(ref, RC.raw_document(doc))
    authorize()
    accept(RC.COMMIT_SET)

    reveals = []
    for job in work['jobs']:
        body = RC.signing_reveal(c, m, RC.COMMIT_SET, job['id'])
        reveals.append(RC.sign_for_test_or_explicit_reader(body, people[job['reader']], 'reveal'))
    for ref, doc in zip(docs['reveals'], reveals):
        data(ref, RC.raw_document(doc))
    readers = [data(ref, raw) for ref, raw in responses]
    authorize()
    accept(RC.REVEAL_SET)
    register = accept(RC.REGISTER_KIND)
    comparison = accept(RC.COMPARISON_KIND)
    test.assertFalse(comparison['disagreements'] or comparison['ungrounded'] or comparison['reading']['unresolved'])
    # Entry's separate planning register has the same bytes. It is never
    # selected instead of the typed output by normalization or accountability.
    data(pair['register'], RC.raw_document(register))
    plan = planner.make(src, reading=comparison['reading'], delivery_rates=(24, 48, 60))
    review = RD.review(plan, people['reviewer'], 'Disposable setup measurement of this exact comparison')
    review_id = data(result['reading_review'], RC.raw_document(review))
    authorize()
    binding = RC.binding(c, m, order, *RC.BIND_KINDS, readers)
    kwargs = dict(work_order=order, protocol=binding, ctx=c)
    args = (source, RC.REGISTER_KIND, readers, review_id)
    att = RA.create(m, *args, [people[j['reader']] for j in work['jobs']], people['reviewer'], **kwargs)
    data(result['reader_attestations'], RC.raw_document(att))
    authorize()
    test.assertTrue(RA.verify(m, att, *args, ledger=dict(m.ledger()), **kwargs))
    checked, reading = SN._reading_proof(c, m, SN._rows(m, inputs(RS.READ)), diagnostic=False)
    test.assertEqual(checked, src)
    test.assertFalse(reading['unresolved'])
    record(RS.READ, reading, SN.reading_gate, count=2)
    return result
