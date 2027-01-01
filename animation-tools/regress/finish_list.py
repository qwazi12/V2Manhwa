"""Data-only checks for omissions and stale evidence in the generated studio inventory."""
import json
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import finish_list as inventory, finish_evidence as evidence, finish_baseline as baseline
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
                 covers='finish_list.FinishList.test_exact_rebuild_catches_every_omission: compares generated work items and states with source',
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



    def test_requires_a_named_case_at_the_tested_commit(self):
        for note in ('finish_list.FinishList.test_missing: absent',
                     'finish_list.Wrong.test_contract_profiles_and_variants: wrong class',
                     'not_cited.Test.test_absent: wrong suite',
                     'finish_list.FinishList.test_contract_profiles_and_variants: '):
            with self.subTest(note=note), self.assertRaises(ValueError):
                evidence.states(self.rows, {self.key: dict(self.built, covers=note)})


class Baseline(unittest.TestCase):
    def test_handoff_reports_reductions_after_regrouping(self):
        old_variant=dict(workers=['first','second'],kinds={'data':2},profiles='a',optional=False)
        old_sign=dict(role='reviewer',required_role='reviewer',kinds=['first','second'])
        old=dict(items={'role/item':dict(variants=[old_variant]),'signoff/item':old_sign},
                 profile_groups={'a':['one','two']})
        new=dict(items={'role/item':dict(variants=[dict(old_variant,profiles='b')]),'signoff/item':old_sign},
                 profile_groups={'b':['two','one']})
        self.assertEqual(baseline.reductions(old,new),[])
        new['profile_groups']['b']=['one']
        new['items']['role/item']['variants'][0].update(workers=['second'],kinds={'data':1},optional=True)
        new['items']['signoff/item']=dict(old_sign,role='owner',kinds=['second'])
        self.assertEqual(baseline.reductions(old,new),[
            dict(item='role/item',profile='one',workers=['first'],kinds={'data':1},made_optional=True),
            dict(item='role/item',profile='two',removed='profile'),
            dict(item='signoff/item',removed_kinds=['first'],signers={'role':['reviewer','owner']})])
        self.assertEqual(baseline.reductions(old,old),[])

    def test_evidence_group_preserves_each_workers_identity(self):
        h=evidence.History()
        rows={'role/a':dict(worker='studio/integration_audit.py'),
              'role/b':dict(worker='studio/registry.py')}
        same={k:Evidence.built for k in rows}
        with patch.object(h,'current',side_effect=lambda sha,paths:'studio/registry.py' not in paths):
            self.assertEqual(evidence.states(rows,same,h),{'role/a':'built','role/b':'open'})
        bad=dict(Evidence.built,result=dict(exit=0,passed=1,total=2))
        with self.assertRaises(ValueError):
            evidence.states(rows,{'role/a':Evidence.built,'role/b':bad},h)

    def test_all_committed_keys_and_records_survive(self):
        items = json.loads(inventory.OUTPUT.read_bytes())['items']
        suites = audit._mods()['REG'].SUITES
        expected = baseline.check(items, suites)
        self.assertEqual(inventory.serialize(expected), baseline.BASE.read_text())
        self.assertEqual(expected, baseline.check(items, suites, True))
        for key in ('held/typed-scene-global-audio-assembly/actual-mix', 'signoff/cel-picture-review'):
            if key in items:
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'unexplained inventory removal'):
                    baseline.check(set(items) - {key}, suites, True)

    def test_refusal_and_retirement_for_every_kind(self):
        live = {'milestone/replacement'}
        history = evidence.History()
        for category in set(key.split('/', 1)[0] for key in json.loads(inventory.OUTPUT.read_bytes())['items']):
            key = category + '/prior'
            old = live | {key}
            data = dict(format=baseline.FORMAT, keys=sorted(old), retired={})
            with self.subTest(category=category):
                with self.assertRaisesRegex(ValueError, 'unexplained inventory removal'):
                    baseline.reconcile(data, live, {}, (old, {}), history, True)
                with self.assertRaisesRegex(ValueError, 'removed baseline keys'):
                    baseline.reconcile(dict(data, keys=sorted(live)), live, {}, (old, {}), history, True)
                record = dict(reason='Covered by successor', replacement='milestone/replacement',
                              commit=Evidence.commit)
                data['retired'][key] = record
                if category in {'held', 'signoff', 'role'}:
                    with self.assertRaisesRegex(ValueError, 'agreement required'):
                        baseline.reconcile(data, live, {}, (old, {}), history)
                    record['agreement'] = dict(number=6, handoff=Evidence.review['handoff'])
                    with self.assertRaisesRegex(ValueError, 'no exact retirement agreement'):
                        baseline.reconcile(data, live, {}, (old, {}), history)
                line = '## Review 6: fixture\nRetire %s at %s for milestone/replacement\n' % (key, Evidence.commit)
                with patch.object(history, 'review', return_value=line):
                    self.assertEqual(data, baseline.reconcile(data, live, {}, (old, {}), history, True))
                with self.assertRaisesRegex(ValueError, 'removed or changed retirement'):
                    baseline.reconcile(dict(data, retired={}), live, {}, (old, {key: record}), history, True)

    def test_additions_and_test_proof(self):
        old = {'world/earlier'}
        live = {'world/added'}
        record = {k: Evidence.built[k] for k in ('commit', 'test', 'result', 'covers')}
        record['reason'] = 'Tested directly'
        data = dict(format=baseline.FORMAT, keys=sorted(old), retired={'world/earlier': record})
        history = evidence.History()
        with self.assertRaisesRegex(ValueError, 'new keys missing'):
            baseline.reconcile(data, live, {}, (old, {}), history)
        result = baseline.reconcile(data, live, {}, (old, {}), history, True)
        self.assertEqual(sorted(live | old), result['keys'])
        record['covers'] = 'finish_list.FinishList.test_nonexistent: unknown'
        with self.assertRaisesRegex(ValueError, 'test case absent'):
            baseline.reconcile(data, live, {}, (old, {}), history, True)

    def test_auto_registration_requires_the_file_and_the_registry(self):
        path = 'regress/chapter_state_requests.py'
        key = 'unregistered/' + path
        data = dict(format=baseline.FORMAT, keys=[key], retired={})
        history = evidence.History()
        suites = {'chapter_state_requests': path}
        call = lambda s: baseline.reconcile(data, set(), s, ({key}, {}), history, True)
        self.assertEqual(call(suites)['retired'][key]['registration'], 'chapter_state_requests')
        with self.assertRaises(ValueError):
            call({})
        with patch.object(Path, 'is_file', return_value=False), self.assertRaises(ValueError):
            call(suites)


if __name__ == '__main__':
    unittest.main(verbosity=2)
