"""Read back disposable typed-story declarations through the ordinary runner loader.

Stamps here are plain, intentionally unverifiable strings. No enrollment,
signing, trust changes, worker dispatch, media, codecs, or production calls.
"""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from motion import worker as W
from plan import readings as RD
from regress import character_setup as F
from studio import project_factory as PF, reader_attestation as RA, reader_commit_reveal as CR
from studio import reader_stage_requests as RS, reader_work_orders as RO, run as RUN


def marker(who, n):
    return dict(by=who, key_id='placeholder-' + who, event=f'{n:032x}',
                time=f'2027-01-01T06:{n:02d}:00Z', sig='unverifiable-placeholder')


def pin(i, digest='d' * 64):
    return dict(id=i, version=1, fingerprint='e' * 64, sha256=digest)


def fixture(home, scenes=F.B, *, pending=False, given=None):
    spec = F.fixture(home, scenes)[0] if given is None else given
    pair = spec['reader_pair']
    names = ['reader-a', 'reader-b']
    roster = dict(format=RO.ROSTER, readers=[dict(principal=n, kind='person') for n in names])
    source = spec['source']['ref']
    q = RD.request(Path(source['path']).read_text(encoding='utf-8'))
    src = pin('src:source.txt', source['sha256'])
    scope = dict(project=spec['name'], scope_id='a' * 32, manifest='fixture-manifest',
                 root='fixture-root', root_dev=1, root_ino=2)
    order = pin(RO.KIND)
    request = W.sha(RO.RL.canon(q))
    context = dict(scope=scope, work_order=order, source=dict(src, kind='data'),
                   request_sha256=request, request_seal=q['request_sha256'], source_sha256=q['source_sha256'])
    protocol = dict(commitment_set=pin(CR.COMMIT_SET), reveal_set=pin(CR.REVEAL_SET),
                    register=pin(CR.REGISTER_KIND), comparison=pin(CR.COMPARISON_KIND), pair_sha256='b' * 64)
    docs = dict(commitments=[], reveals=[])
    rows = []
    for i, (who, label) in enumerate(zip(names, ('first', 'second')), 1):
        response = pin('src:' + label + '.json', pair[label]['sha256'])
        job = dict(id=str(i) * 64, reader=who, kind='person')
        commit = dict(CR.commit_body(context, job, response['sha256']), signed=marker(who, i))
        reveal = dict(CR.reveal_body(protocol['commitment_set'], protocol, commit), signed=marker(who, i+2))
        docs['commitments'].append(F.ref(home, 'commit-' + label + '.json', commit))
        docs['reveals'].append(F.ref(home, 'reveal-' + label + '.json', reveal))
        rows.append(dict(name=who, input=response, request_sha256=request, job_id=job['id'],
                         signed=marker(who, i+5)))
    if not pending:
        review = dict(F.load(spec['reading_review']), signed=marker('review-person', 5))
        spec['reading_review'] = F.ref(home, 'review.json', review)
        att = dict(format=RA.FORMAT, scope=scope, source=src, register=protocol['register'],
                   review=pin('src:review.json', spec['reading_review']['sha256']), protocol=protocol,
                   work_order=order, readers=rows, reviewer=dict(name='review-person',
                                                              signed=marker('review-person', 8)))
        spec['reader_attestations'] = F.ref(home, 'attest.json', att)
    fs = dict(format=PF.FORMAT, name=spec['name'], fps=[24, 48, 60], typed_scene_pipeline=True,
              typed_scene_source_authority=True, source=dict(format='typed-text', ref=source),
              reader_roster=F.ref(home, 'roster.json', roster), reader_pair=pair,
              reading_review=spec['reading_review'], reader_attestations=spec['reader_attestations'])
    return fs, docs


def factory(home, spec):
    raw = PF.canon(spec)
    return PF.create(raw, PF.sha(raw), home)['project']


def stage(p, sid):
    return next(s for s in p['stages'] if s['id'] == sid)


class Tests(unittest.TestCase):
    def home(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        return Path(temp.name).resolve()

    def test_front_door_replays_only_complete_accountability(self):
        from studio import next_metadata as NM
        for pending in (True,False):
            home=self.home()
            spec,_=F.fixture(home,F.B)
            fs,protocol=fixture(home,pending=pending)
            for key in ('reader_roster','reader_pair','reader_attestations','reading_review'):
                spec[key]=fs[key]
            spec['reader_protocol']=protocol
            f=spec['factory']
            profile=F.load(f['typed_scene_design_profile'])
            production=dict(audio_mode='wordless',sound_mode='procedural',character_mode='native-generated',
                            render_mode='ordinary-prop',environment_mode='native-generated')
            f['typed_scene_design_profile']=F.ref(home,'choices-profile.json',dict(profile,production=production))
            report,args=F.Tests.prepare(self,home,spec)
            _,project,current=F.APP.prepared(*args)
            scope=F.load(report['outputs']['production-scope.json'])
            expected=RS.prepared_bindings(project,home)
            self.assertTrue(expected)
            self.assertEqual(expected,{k:scope['bindings'][k] for k in expected})
            self.assertEqual('reading-comparison' in scope['bindings'],not pending)
            self.assertTrue(all(k in current['inputs'] for k in ('reader-commitment-documents-0',
                                                              'reader-reveal-documents-1')))
            raw=PF.canon(scope)
            proposal=NM.propose(PF.canon(project),raw,W.sha(raw),home)
            self.assertFalse(proposal['execution_authorized'])
            rows={r['role']:r for r in proposal['roles']}
            if pending:self.assertIsNone(rows['reading-comparison']['proposal'])
            else:self.assertNotIn('reading-comparison',rows)
            F.ref(home,'reveal-first.json',dict(substituted=True))
            with self.assertRaises(ValueError):F.APP.prepared(*args)

    def test_exact_declarations(self):
        for scenes in (F.A, F.B):
            with self.subTest(scenes=scenes):
                home = self.home()
                spec, docs = fixture(home, scenes)
                original = factory(home, spec)
                frozen = deepcopy(original)
                result = RS.attach(original, home, docs)
                self.assertEqual(frozen, original)
                self.assertFalse(result['protocol_verified'])
                self.assertFalse(result['production_release'])
                self.assertFalse(result['provider_authorized'])
                self.assertIsNone(result['missing'])
                self.assertTrue(result['hold'])
                self.assertEqual(len(result['inputs']), 4)
                graph = result['project']
                ref = F.ref(home, 'graph.json', graph)
                loaded, _, _ = RUN.load(ref['path'], home / 'out', ref['sha256'])
                self.assertEqual(loaded, graph)
                F.APP.verify_data_graph(loaded)
                self.assertEqual(result['bindings'], RS.prepared_bindings(loaded, home))
                self.assertEqual(set(result['bindings']),
                                 {*RS.GROUPS.values(), *CR.MODES, 'reading-comparison'})
                for mode in CR.MODES:
                    row = stage(graph, mode)
                    self.assertEqual(RUN.coordinator_mode(row), mode)
                    self.assertFalse(row.get('guard_inputs'))
                    self.assertFalse(row.get('diagnostic'))
                self.assertEqual(stage(graph, CR.COMMIT_SET)['inputs'],
                                 [RO.KIND, 'src:commit-first.json', 'src:commit-second.json'])
                self.assertEqual(stage(graph, CR.REVEAL_SET)['inputs'],
                                 [CR.COMMIT_SET, 'src:reveal-first.json', 'src:reveal-second.json',
                                  'src:first.json', 'src:second.json'])
                for mode in (CR.REGISTER_KIND, CR.COMPARISON_KIND):
                    self.assertEqual(stage(graph, mode)['inputs'], [CR.REVEAL_SET])
                self.assertEqual(stage(graph, RS.READ)['inputs'],
                                 ['src:source.txt', 'story-source', 'src:first.json', 'src:second.json',
                                  'src:review.json', 'src:attest.json', RO.KIND, *CR.BIND_KINDS])
                self.assertNotIn('src-reader-register', stage(graph, RS.READ)['needs'])
                docs['commitments'].reverse()
                docs['reveals'].reverse()
                self.assertEqual(RS.attach(original, home, docs), result)

    def test_absent_evidence_never_binds_the_preview_register(self):
        home = self.home()
        spec, docs = fixture(home, pending=True)
        original = factory(home, spec)
        for partial, count in ((None, 0), (dict(commitments=docs['commitments']), 2), (docs, 6)):
            result = RS.attach(original, home, partial)
            self.assertEqual(len(result['bindings']), count)
            self.assertNotIn('reading-comparison', result['bindings'])
            self.assertTrue(result['missing'])
            self.assertFalse(result['protocol_verified'])
            self.assertEqual(result['bindings'], RS.prepared_bindings(result['project'], home))
            self.assertEqual(stage(result['project'], RS.READ), stage(original, RS.READ))

    def test_untrusted_documents_and_extra_identifiers(self):
        home = self.home()
        spec, docs = fixture(home)
        p = factory(home, spec)
        for bad in (dict(docs, id='caller'), dict(reveals=docs['reveals']),
                    dict(docs, commitments=[dict(r, id='caller') for r in docs['commitments']]),
                    dict(docs, commitments=docs['commitments'][:1] * 2),
                    dict(docs, commitments=docs['reveals'])):
            with self.assertRaises(ValueError):
                RS.attach(p, home, bad)
        for phase, field, value in [('commitments', 'signed', None), ('reveals', 'signed', None),
                                    ('commitments', 'response_sha256', '0'*64),
                                    ('commitments', 'request_sha256', '0'*64),
                                    ('reveals', 'pair_sha256', '0'*64),
                                    ('reveals', 'commitment_sha256', '0'*64),
                                    ('reveals', 'signed', marker('reader-a', 2)),
                                    ('reveals', 'reader', 'reader-b')]:
            with self.subTest(phase=phase, field=field):
                bad = deepcopy(docs)
                doc = F.load(bad[phase][0])
                if value is None:
                    del doc[field]
                else:
                    doc[field] = value
                bad[phase][0] = F.ref(home, 'bad.json', doc)
                with self.assertRaises(ValueError):
                    RS.attach(p, home, bad)
        with self.assertRaises(ValueError):
            RS.attach(dict(p, name='another-project'), home, docs)
        with self.assertRaises(ValueError):
            RS.attach(dict(p, source=dict(origin='unrelated')), home, docs)

    def test_foreign_or_unsigned_accountability(self):
        home = self.home()
        spec, docs = fixture(home)
        for target in ('job', 'register', 'accountability', 'review', 'reviewer'):
            with self.subTest(target=target):
                different = deepcopy(spec)
                att = F.load(spec['reader_attestations'])
                if target == 'job':
                    att['readers'][0]['job_id'] = 'a'*64
                elif target == 'register':
                    att['protocol']['register']['id'] = 'src:register.json'
                elif target == 'accountability':
                    del att['readers'][0]['signed']
                elif target == 'reviewer':
                    att['reviewer']['signed'] = marker('reader-a', 8)
                else:
                    review = F.load(spec['reading_review'])
                    del review['signed']
                    different['reading_review'] = F.ref(home, 'bad-review.json', review)
                different['reader_attestations'] = F.ref(home, 'bad-attest.json', att)
                p = factory(home, different)
                with self.assertRaises(ValueError):
                    RS.attach(p, home, docs)

    def test_replay_checks_actual_selection_and_stale_bytes(self):
        home = self.home()
        spec, docs = fixture(home)
        p = RS.attach(factory(home, spec), home, docs)['project']
        for case in ('wrong-worker', 'raw-register', 'reverse', 'draft', 'guard', 'extra'):
            with self.subTest(case=case):
                bad = deepcopy(p)
                row = stage(bad, RS.READ)
                if case == 'wrong-worker':
                    stage(bad, CR.COMMIT_SET)['run'][1] = RUN.NORMALIZATION_WORKER
                elif case == 'raw-register':
                    row['inputs'][-2] = 'src:register.json'
                    row['needs'][-2] = 'src-reader-register'
                elif case == 'reverse':
                    ins = stage(bad, CR.REVEAL_SET)['inputs']
                    ins[1:3] = reversed(ins[1:3])
                elif case == 'draft':
                    stage(bad, RO.KIND)['diagnostic'] = True
                elif case == 'guard':
                    row['needs'].append('src-reader-register')
                    row['guard_inputs'] = ['src:register.json']
                else:
                    stage(bad, CR.REGISTER_KIND)['retries'] = 2
                with self.assertRaises(ValueError):
                    RS.prepared_bindings(bad, home)
        for ref in [spec['reader_pair']['first'], spec['reading_review'], spec['reader_roster'],
                    docs['commitments'][1], docs['reveals'][0]]:
            path = Path(ref['path'])
            old = path.read_text(encoding='utf-8')
            path.write_text(old + ' ', encoding='utf-8')
            with self.assertRaises(ValueError):
                RS.prepared_bindings(p, home)
            path.write_text(old, encoding='utf-8')


if __name__ == '__main__':
    unittest.main()
