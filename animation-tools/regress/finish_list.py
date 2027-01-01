"""Data-only checks for omissions and stale evidence in the generated studio inventory."""
import json
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import finish_list as inventory, finish_evidence as evidence
from studio import integration_audit as audit


class FinishList(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual = inventory.OUTPUT.read_text(encoding='utf-8')
        cls.data = json.loads(cls.actual)
        cls.items = cls.data['items']
        cls.mods = audit._mods()

    def keys(self, prefix):
        return {name.split('/', 1)[1] for name in self.items if name.startswith(prefix + '/')}

    def test_exact_rebuild_catches_every_omission(self):
        rebuilt = inventory.build()
        self.assertFalse(set(rebuilt['items']) - set(self.items), 'missing work items')
        self.assertEqual(inventory.serialize(rebuilt), self.actual)
        for key, row in self.items.items():
            self.assertIn(row['stage'], range(8), key)
            self.assertIn(row['state'], ('open', 'built', 'verified'), key)
            self.assertTrue(row['owner'], key)

    def test_contract_profiles_and_variants(self):
        pc = self.mods['PC']
        self.assertEqual(self.data['rates'], [24, 48, 60])
        groups = self.data['profile_groups']
        self.assertTrue(any(k.endswith('/supplied-source') for k in self.data['profiles']))
        for name in self.data['profiles']:
            audio, sound, character, render, env = name.split('/')
            required = pc.requirements('chapter-package', audio, ['{actor}'], list(pc.RATES),
                                       sound, character, render, env)
            found = {key for key in self.keys('role') if any(
                name in groups[v['profiles']] for v in self.items['role/' + key]['variants'])}
            self.assertEqual(set(required), found, name)
        default, _ = audit.profiles(pc, self.mods['OPT'], ('{actor}',))
        for (source, audio, sound, character, render), roles in default:
            if source == 'chapter-package':
                self.assertIn('/'.join([audio, sound, character, render,
                                        pc.environment_profile(character, render)]), self.data['profiles'])
                self.assertFalse(set(roles) - self.keys('role'))

    def test_all_gates_and_signers(self):
        policy = self.mods['PL'].POLICY
        held = {kind + '/' + gate for kind, gates in policy['gates'].items()
                for gate, version in (gates or {}).items() if str(version).startswith('not-')}
        self.assertEqual(held, self.keys('held'))
        for key in held:
            self.assertEqual(self.items['held/' + key]['state'], 'open')
        pc = self.mods['PC']
        self.assertEqual(set(policy['human']) | pc.OWNER_FLOOR | pc.REVIEWER_FLOOR,
                         self.keys('signoff'))
        for key, role in policy['human'].items():
            self.assertEqual(role, self.items['signoff/' + key]['role'])

    def test_runner_and_local_requirements(self):
        run = self.mods['RUN']
        for key, modes in vars(run).items():
            if key.startswith('CHAPTER_') and key.endswith(('_MODE', '_MODES')):
                self.assertFalse(set([modes] if isinstance(modes, str) else modes)
                                 - self.keys('coordinator'), key)
        scene = inventory.scene
        self.assertEqual(self.keys('scene'), set(scene.role_types(scene.CH.ORIGIN)))
        self.assertFalse(set(scene.GLOBAL_WHOLE_MODES) - self.keys('coordinator'))
        self.assertEqual(set(inventory.world.FIELDS), self.keys('world-input'))
        self.assertEqual(set(inventory.chapter.FIELDS), self.keys('continuation'))

    def test_unregistered_tests_include_audit_discoveries(self):
        unlisted = audit.suites(self.mods)['unregistered_test_files']
        self.assertFalse({'regress/' + name for name in unlisted} - self.keys('unregistered'))
        self.assertFalse(set(self.mods['REG'].SUITES.values()) & self.keys('unregistered'))


    def test_no_state_without_independent_evidence(self):
        # This check is separate from the builder. Editing a default in build()
        # and committing the regenerated file cannot create a passing state.
        expected = evidence.states(self.items, evidence.read())
        for key, row in self.items.items():
            self.assertEqual(row['state'], expected.get(key, 'open'), key)

    def test_mode_without_a_worker_is_listed(self):
        with patch.object(self.mods['RUN'], 'CHAPTER_UNASSIGNED_MODE', 'unassigned', create=True):
            row = inventory.build()['items']['coordinator/unassigned']
        self.assertIsNone(row['worker'])
        self.assertEqual(row['state'], 'open')


class Evidence(unittest.TestCase):
    key = 'milestone/inventory'
    rows = {key: dict(stage=0), 'held/unfinished/check': dict(stage=6)}
    commit = '0715dfb391e4e5fa889f07d922416ed03ee17a38'
    review = dict(number=6, commit=commit, handoff='089a906157d366d27010ec957219b787b4a094ae')
    built = dict(state='built', commit=commit, files=['studio/finish_list.py'],
                 test='python3 regress/ci_source.py --only finish_list weather_rule_identity',
                 result=dict(exit=0, passed=8, total=8))

    def test_history_and_stale_inputs(self):
        history = evidence.History()
        history.require_ancestor(self.commit)
        self.assertTrue(history.current('HEAD', ['studio/integration_audit.py']))
        self.assertFalse(history.current(self.commit, ['studio/finish_list.py']))
        with self.assertRaises(ValueError):
            history.require_ancestor('0' * 40)
        proof = dict(self.built, state='verified', review=self.review)
        self.assertEqual(evidence.states(self.rows, {self.key: proof}), {self.key: 'open'})
        # A clean file comparison alone never supplies an independent verdict.
        with patch.object(history, 'current', return_value=True) as compare:
            self.assertEqual(evidence.states(self.rows, {self.key: self.built}, history)[self.key], 'built')
            self.assertEqual(evidence.states(self.rows, {self.key: proof}, history)[self.key], 'verified')
            self.assertIn('regress/finish_list.py', compare.call_args.args[1])
            self.assertIn('studio/finish_list.py', compare.call_args.args[1])

    def test_missing_or_invalid_proof(self):
        for field in self.built:
            bad = dict(self.built)
            del bad[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                evidence.states(self.rows, {self.key: bad})
        for change in [dict(files=[]), dict(files=['../outside']), dict(commit='0'*40),
                       dict(test='other command'),
                       dict(test='python3 regress/ci_source.py --only finish_list missing_suite'), dict(result=dict(exit=0, passed=2, total=3)),
                       dict(result=dict(exit=1, passed=2, total=2)), dict(state='verified')]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                evidence.states(self.rows, {self.key: dict(self.built, **change)})
        with self.assertRaises(ValueError):
            evidence.states(self.rows, {'unknown/item': self.built})

    def test_exact_verdict_and_policy_hold(self):
        for change in [dict(number=1), dict(commit='0'*40), dict(handoff=self.commit)]:
            proof = dict(self.built, state='verified', review=dict(self.review, **change))
            with self.subTest(change=change), self.assertRaises(ValueError):
                evidence.states(self.rows, {self.key: proof})
        proof = dict(self.built, state='verified', review=self.review)
        with self.assertRaisesRegex(ValueError, 'policy still holds'):
            evidence.states(self.rows, {'held/unfinished/check': proof})
        with self.assertRaisesRegex(ValueError, 'matching Claude PASS'):
            evidence.check_review(evidence.History(), self.review, 1, self.commit)


if __name__ == '__main__':
    unittest.main(verbosity=2)
