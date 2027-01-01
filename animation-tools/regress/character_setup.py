"""Studio prepare and prepared-graph checks using disposable text and JSON.

Reader records mimic the live schema only. No signatures, trust, or approvals
are created. Only graph declarations are requested, no jobs are executed.
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import studio_app as APP, chapter_project_entry as ENTRY, reader_attestation as RA
from plan import readings as RD, story
from motion import worker as W
from series import scene_asset_source as SAS
from assets import scene_design_intent_worker as SI


A = [('greenhouse', 'Nia'), ('workshop', 'Oren')]
B = [('library', 'Ivo')]
T = '2027-01-01T06:00:00Z'


def ref(home, name, value):
    raw = value if isinstance(value, bytes) else W.canon(value)
    path = home / name
    path.write_text(raw.decode('utf-8'), encoding='utf-8', newline='')
    return dict(path=str(path), sha256=W.sha(raw))


def load(r):
    return json.loads(Path(r['path']).read_text(encoding='utf-8'))


def fixture(home, scenes):
    text = ' '.join(f'In a {place}, {actor} waits.' for place, actor in scenes)
    source = ref(home, 'source.txt', text.encode())
    reg = RD.new_register(text)
    files = []
    for prefix in 'ab':
        rows = []
        for n, (place, actor) in enumerate(scenes, 1):
            unit = f'000_{n:03d}'
            room, who = prefix+'place'+str(n), prefix+'actor'+str(n)
            rows.extend([dict(id=room, type='entity', unit=unit, quote='a '+place, what='place', name=place),
                         dict(id=who, type='entity', unit=unit, quote=actor, what='person', name=actor),
                         dict(id=prefix+'event'+str(n), type='event', unit=unit, quote='waits',
                              verb='wait', actor=who, places=[['in', room]])])
        raw = W.canon(dict(format=RD.FORMAT, reader='reader-'+prefix, kind='person', recorded_as='live',
                           made_at=T, source_sha256=source['sha256'], records=rows))
        RD.register(reg, raw, text, T)
        files.append(raw)
    pair = dict(first=ref(home, 'first.json', files[0]), second=ref(home, 'second.json', files[1]),
                register=ref(home, 'register.json', reg))
    reading = RD.compare(text, files, reg)['reading']
    jobs = SAS.design_jobs(SAS.source_scope(story.text_source(text, 'typed story'), reading, source['sha256']))
    subjects = []
    for j in jobs:
        s = j['subject']
        actor = s['kind'] == 'character'
        subjects.append(dict(plan_subject=s['source_entity'], canonical_entity=s['canonical_entity'],
                             kind=s['kind'], style='test authoring only', palette={'ink': [30, 40, 50]},
                             metric={'height_m': 1.7} if actor else {'height_m': 2., 'width_m': 2., 'depth_m': 2.},
                             state='coat' if actor else None, costume='test coat' if actor else None,
                             hair=dict(status='absent', description='shaved') if actor else None))
    choices = dict(format=SI.CHOICES, source_sha256=source['sha256'], subjects=subjects)
    profile = dict(model=dict(provider='fixture', model='fixture-model', version='1', adapter='fixture-adapter',
                              tool='fixture-tool', executable_sha256='c'*64), canvas=[128, 128])
    factory = dict(fps=[24, 48, 60], typed_scene_source_authority=True,
                   typed_scene_design_choices=ref(home, 'choices.json', choices),
                   typed_scene_design_profile=ref(home, 'profile.json', profile))
    spec = dict(format=ENTRY.FORMAT, name='setup', mode='typed-text', source=dict(ref=source),
                seconds='natural', factory=factory, reader_pair=pair,
                reading_review=ref(home, 'review.json', dict(format='reading-review-1', decision='accept',
                                                            reason='Unsigned test record only')),
                reader_attestations=ref(home, 'attest.json', dict(format=RA.FORMAT)))
    return spec, [j for j in jobs if j['subject']['kind'] == 'character']


class Tests(unittest.TestCase):
    def home(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name).resolve()

    def prepare(self, home, spec, expected=3):
        entry = ref(home, 'spec.json', spec)
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            rc = APP.main(['prepare', '--entry-spec', entry['path'], '--entry-sha256', entry['sha256']])
        self.assertEqual(rc, expected, stderr.getvalue())
        result = json.loads((stderr if rc == 2 else stdout).getvalue())
        self.assertEqual(result['status'], 'BLOCKED')
        if rc == 2:
            self.assertFalse((home / 'setup-project.json').exists())
            return result, None
        self.assertTrue(result['production_blocking'])
        path = home / 'setup-entry-report.json'
        self.assertEqual(result, json.loads(path.read_text(encoding='utf-8')))
        return result, (entry['path'], entry['sha256'], path, W.sha(path.read_bytes()))

    def test_two_stories_declare_exact_character_work(self):
        for scenes in (A, B):
            home = self.home()
            spec, jobs = fixture(home, scenes)
            report, args = self.prepare(home, spec)
            setup = report['character_setup']
            self.assertFalse(setup['questions'])
            self.assertFalse(any(setup[k] for k in ('provider_authorized', 'art_approved', 'production_release')))
            self.assertEqual(len(setup['orders']), len(scenes))
            self.assertEqual({r['source_identity']['quote'] for r in setup['orders'].values()},
                             {actor for _, actor in scenes})
            dispatch = load(report['outputs']['character-dispatch.json'])
            self.assertEqual(dispatch['work_jobs'], sorted(j['job_id'] for j in jobs))
            _, project, factory = APP.prepared(*args)
            self.assertTrue(factory['production_blocking'])
            stages = {s['id']: s for s in project['stages']}
            self.assertEqual(stages[SAS.WORK]['inputs'], [SAS.SOURCE])
            self.assertEqual(stages[SI.MODE]['inputs'], [SAS.SOURCE, SAS.WORK, 'src:source.txt', 'src:choices.json'])
            stage = stages['scene-design-art-jobs']
            self.assertEqual(stage['inputs'], [SAS.WORK, SI.MODE, 'src:source.txt', 'src:setup-character-dispatch.json'])
            self.assertEqual(stage['run'], ['{py}', APP.RUN.DESIGN_ART_WORKER, 'design-art-jobs'])
            self.assertEqual(APP.RUN.coordinator_mode(stage), 'design-art-jobs')
            self.assertFalse(stage['diagnostic'])
            self.assertTrue(any(h['stage'] == SAS.WORK for h in report['factory_holds']))

    def test_only_edited_character_requirements_change_but_authority_is_fresh(self):
        snapshots = []
        for scenes in (A, [A[0], ('workshop', 'Mara')]):
            home = self.home()
            spec, _ = fixture(home, scenes)
            snapshots.append(self.prepare(home, spec)[0]['character_setup'])
        a, b = snapshots
        self.assertEqual(a['orders']['aactor1'], b['orders']['aactor1'])
        self.assertNotEqual(a['orders']['aactor2']['order_sha256'], b['orders']['aactor2']['order_sha256'])
        self.assertNotEqual(a['bindings']['aactor1']['canonical_job'], b['bindings']['aactor1']['canonical_job'])

    def test_no_reader_evidence_no_graph(self):
        for remove in ('reader_pair', 'reading_review', 'reader_attestations'):
            home = self.home()
            spec, _ = fixture(home, B)
            del spec[remove]
            report, args = self.prepare(home, spec)
            self.assertIsNone(report['project'])
            self.assertNotIn('character-dispatch.json', report['outputs'])
            if remove == 'reader_pair':
                self.assertTrue(report['character_setup']['questions'])
                self.assertFalse(report['character_setup']['orders'])
            with self.assertRaisesRegex(ValueError, 'held before project generation'):
                APP.prepared(*args)

    def test_no_invented_profile_or_design_choices(self):
        for missing in ('typed_scene_design_choices', 'typed_scene_design_profile'):
            home = self.home()
            spec, _ = fixture(home, A)
            del spec['factory'][missing]
            report, args = self.prepare(home, spec)
            _, project, _ = APP.prepared(*args)
            stages = {s['id'] for s in project['stages']}
            self.assertNotIn('scene-design-art-jobs', stages)
            self.assertIn(SAS.WORK, stages)
            if missing == 'typed_scene_design_choices':
                self.assertNotIn(SI.MODE, stages)
                self.assertEqual(len(report['character_setup']['questions']), 2)
            else:
                self.assertIn(SI.MODE, stages)
                self.assertTrue(any('canvas' in h['reason'] for h in report['holds']))

    def test_refuse_injected_jobs_missing_subject_and_changed_profile(self):
        home = self.home()
        spec, _ = fixture(home, A)
        f = spec['factory']
        profile = load(f['typed_scene_design_profile'])
        f['typed_scene_design_profile'] = ref(home, 'profile.json', dict(profile, work_jobs=[]))
        self.assertIn('design profile', self.prepare(home, spec, 2)[0]['reason'])
        f['typed_scene_design_profile'] = ref(home, 'profile.json', profile)
        choices = load(f['typed_scene_design_choices'])
        f['typed_scene_design_choices'] = ref(home, 'choices.json', dict(choices, subjects=choices['subjects'][1:]))
        self.assertIn('missing original creative design subject', self.prepare(home, spec, 2)[0]['reason'])
        f['typed_scene_design_choices'] = ref(home, 'choices.json', choices)
        _, args = self.prepare(home, spec)
        ref(home, 'profile.json', dict(profile, canvas=[150, 150]))
        with self.assertRaisesRegex(ValueError, 'changed exact source bytes'):
            APP.prepared(*args)


if __name__ == '__main__':
    unittest.main()
