"""Unsigned text/JSON controls for the character contract at studio_app.

Only prepare and frozen proposal verification are exercised. The run-data
tamper checks put a hard tripwire before any stage execution.
"""
import contextlib
import inspect
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio')]
from regress import character_setup as F
from assets import design_adoption as DA
from studio import studio_app as APP, production_contract as PC
from studio import native_character_contract as NC, character_orders as CO


GENERATED = dict(audio_mode='wordless', sound_mode='procedural', character_mode='native-generated',
                 render_mode=inspect.signature(PC.requirements).parameters['render_mode'].default, environment_mode='native-generated')


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare

    def fixture(self, scenes, production):
        home = self.home()
        spec, jobs = F.fixture(home, scenes)
        f = spec['factory']
        profile = F.load(f['typed_scene_design_profile'])
        profile['production'] = production
        f['typed_scene_design_profile'] = F.ref(home, 'profile.json', profile)
        return home, spec, jobs

    def test_two_stories_exact_native_profile_and_source_jobs(self):
        for scenes, speech in [(F.A,'wordless'), (F.B,'spoken')]:
            profile = dict(GENERATED, audio_mode=speech)
            home, spec, jobs = self.fixture(scenes, profile)
            result, args = self.prepare(home, spec)
            work = result['character_setup']['character_work']
            self.assertEqual(work['status'], 'WORK_ORDERS_ONLY')
            self.assertFalse(work['can_execute'] or work['production_ready'] or work['provider_authorized'])
            cast = sorted(j['subject']['source_entity'] for j in jobs)
            roles = PC.requirements(source_mode='typed-text', cast=cast, rates=spec['factory']['fps'], **profile)
            self.assertEqual(set(work['roles']), {i for i,r in roles.items() if r.department=='character-design'})
            self.assertEqual(work['rates'], [24,48,60])
            self.assertEqual({v['canonical_job'] for v in work['actors'].values()}, {j['job_id'] for j in jobs})
            self.assertIn('original-design-intent', work['roles'])
            self.assertIn('reader-reveal-register', work['prerequisites'])
            self.assertIn('c2-sheet-owner', work['checks']['c2-sheet-unsigned'])
            for actor in cast:
                art = work['roles']['articulation@'+actor]
                self.assertEqual(dict(art['exact_parent_kinds'])['articulation-pose-evidence'], len(NC.pose_slots()))
                component = work['roles']['component-art-jobs@'+actor]
                self.assertEqual('mouth-source-requirements' in component['direct'], speech=='spoken')
                self.assertEqual('mouth-source-requirements' in work['prerequisites'], speech=='spoken')
                for n, pose in enumerate(NC.pose_slots()):
                    suffix = '@'+actor+f':{n:02d}'
                    row = work['roles']['pose-evidence'+suffix]
                    self.assertEqual((row['actor'], row['pose']), (actor,pose))
                    self.assertIn('pose-visible-mask'+suffix, row['direct'])
                    self.assertEqual(row['guard_direct'], ['pose-renderer-mask'+suffix])
                    self.assertIn('pose-amodal-packet'+suffix,
                                  work['roles']['pose-amodal-source'+suffix]['any_direct'])
            self.assertEqual(APP.prepared(*args)[0]['character_setup']['character_work'], work)

    def test_edit_one_actor_regenerates_only_affected_requirements(self):
        snapshots = []
        for scenes in (F.A, [F.A[0], ('workshop','Mara')]):
            home, spec, _ = self.fixture(scenes, GENERATED)
            report, _ = self.prepare(home, spec)
            snapshots.append(report['character_setup']['character_work'])
        before, after = snapshots
        changed = {a for a,v in before['actors'].items() if v['order_sha256'] != after['actors'][a]['order_sha256']}
        self.assertEqual(changed, {'aactor2'})
        self.assertEqual(before['roles'], after['roles'])
        self.assertNotEqual(before['actors']['aactor1']['canonical_job'], after['actors']['aactor1']['canonical_job'])

    def test_unknown_modes_held_and_supplied_sheet_does_not_request_art(self):
        home = self.home()
        spec, _ = F.fixture(home, F.B)
        work = self.prepare(home, spec)[0]['character_setup']['character_work']
        self.assertEqual(work['status'], 'HELD')
        self.assertFalse(work['roles'])
        for key in CO.PROFILE_FIELDS:
            profile = dict(GENERATED)
            del profile[key]
            home, spec, _ = self.fixture(F.B, profile)
            self.assertIn('explicit production profile', self.prepare(home, spec, 2)[0]['reason'])
        home, spec, _ = self.fixture(F.B, dict(GENERATED, character_mode='native-reuse'))
        self.assertIn('native-reuse', self.prepare(home, spec, 2)[0]['reason'])
        profile = dict(GENERATED, character_mode='supplied', environment_mode='legacy-supplied')
        home, spec, _ = self.fixture(F.B, profile)
        report, _ = self.prepare(home, spec)
        roles = report['character_setup']['character_work']['roles']
        self.assertEqual(roles['character-sheet@aactor1']['mode'], 'supplied')
        self.assertNotIn('design-art-jobs@aactor1', roles)
        self.assertNotIn('character-dispatch.json', report['outputs'])

    def test_missing_role_or_guard_even_with_rewritten_report_and_setup_pins(self):
        home, spec, _ = self.fixture(F.B, GENERATED)
        report, args = self.prepare(home, spec)
        for change in ('missing','guard'):
            altered = json.loads(json.dumps(report))
            setup = altered['character_setup']
            roles = setup['character_work']['roles']
            if change == 'missing':
                del roles['c2-sheet-signature@aactor1']
            else:
                roles['pose-evidence@aactor1:00']['guard_direct'] = []
            altered['outputs']['character-setup.json'] = F.ref(home, 'changed-setup.json', APP.FACTORY.canon(setup))
            tampered = F.ref(home, 'changed-report.json', altered)
            argv = ['run-data', '--entry-spec', args[0], '--entry-sha256', args[1],
                    '--report', tampered['path'], '--report-sha256', tampered['sha256'], '--out', str(home/'out')]
            err = io.StringIO()
            with patch.object(APP.RUN, 'run', side_effect=AssertionError('unexpected stage execution')) as run:
                with contextlib.redirect_stderr(err):
                    self.assertEqual(APP.main(argv), 2)
                run.assert_not_called()
            self.assertIn('missing or changed character work orders', json.loads(err.getvalue())['reason'])
            self.assertFalse((home/'out').exists())

    def test_chapter_historical_roles_require_current_readoption_and_no_provider(self):
        entity = 'fixture:actor'
        subject = dict(source_entity='entity1', canonical_entity=entity,
                       asset_actor=DA.stable_actor(entity), kind='character')
        job = dict(canonical_job='chapter-scene-design:'+PC.digest(subject), subject=subject,
                   state=None, source_panels=[], holds=['UNKNOWN_CURRENT_CANONICAL_STATE','MISSING_CURRENT_PANEL_OCCURRENCE'],
                   required_roles=['turnaround:front'], candidate_request_count=1, provider_authorized=False)
        profile = dict(GENERATED, character_mode='native-reuse')
        work = CO.chapter([job], profile, [24,48,60])
        self.assertFalse(work['can_execute'])
        self.assertEqual(work['actors']['entity1']['holds'], job['holds'])
        self.assertIn('historical-readoption-jobs@entity1', work['roles'])
        self.assertIn('character-reuse-proof@entity1', work['roles'])
        self.assertNotIn('design-provider-request@entity1', work['roles'])
        self.assertIn('series-research-continuity', work['prerequisites'])
        self.assertNotIn('original-design-intent', work['roles'])
        with self.assertRaises(ValueError):
            CO.chapter([job,job], profile, [24,48,60])
        with self.assertRaises(ValueError):
            CO.chapter([dict(job,required_roles=[])], profile, [24,48,60])


if __name__ == '__main__':
    unittest.main()
