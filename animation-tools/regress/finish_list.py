"""Data-only checks for omissions and stale evidence in the generated studio inventory."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import finish_list as inventory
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


if __name__ == '__main__':
    unittest.main(verbosity=2)
