"""Replay both reviewed setup stories through prepare and next-metadata.

Only temporary text/JSON, never worker execution or approvals. The three
summary lines fit the CI source runner tail. Full records list each role.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT / 'studio')]
from regress import stage_one_coverage as S, typed_stage_requests as T
from regress import design_work_inputs as D
from studio import setup_shortfall as M

SUMMARY = []


class Tests(unittest.TestCase):
    def read(self, home, spec):
        report, args = S.F.Tests.prepare(self,home,spec)
        audit = M.measure(*args)
        scope = S.F.load(report['outputs']['production-scope.json'])
        closure = T.Tests.compose(self,home,S.F.load(report['project']),scope,128)
        self.assertFalse(closure['limit_reached'])
        for st in closure['project']['stages']:
            if st.get('run',[None])[-1]!='approved-source-continuity':
                continue
            for patch in (dict(inputs=st['inputs'][::-1]),dict(diagnostic=True),
                          dict(needs=st['needs'][:1]),dict(guard_inputs=[st['inputs'][0]])):
                changed=[dict(s,**patch) if s is st else s for s in closure['project']['stages']]
                with self.assertRaises(M.APP.Held):
                    M.APP.verify_data_graph(dict(closure['project'],stages=changed))
        for key in ('project_sha256','scope_sha256','added'):
            self.assertEqual(audit[key],closure[key])
        self.assertFalse(audit['execution_authorized'] or audit['production_release'])
        self.assertIsNone(audit['manual_stages_after_all_inputs'])
        claims = closure['scope']['bindings']
        commands = set()
        for role,row in audit['roles'].items():
            self.assertEqual(row['stage_ids'],claims.get(role,[]))
            if row['mode'] not in M.INPUT:
                commands.update(row['stage_ids'])
        self.assertEqual(audit['unique_bound_commands'], sorted(commands))
        self.assertNotIn('scene-design-art-jobs',commands)
        self.assertNotIn('department-work-roster',commands)
        self.assertEqual(audit['distinct']['required_roles'],len(audit['roles']))
        for group in (audit['distinct'],audit['scoped'],*audit['scenes'].values()):
            self.assertEqual(group['required_roles'],group['ordered']+group['missing_orders'])
            self.assertEqual(group['required_roles'],group['required_inputs']+group['required_stages'])
            self.assertEqual(group['required_stages'],group['declared_stages']+group['missing_stages'])
            self.assertEqual(group['required_inputs'],group['pinned_inputs']+group['missing_inputs'])
            self.assertEqual(group['missing_orders'],0)
            self.assertGreater(group['missing_stages'],0)
        return audit

    def story(self, scenes, nod=False):
        h = S.F.Tests.home(self)
        spec,_ = S.F.fixture(h,scenes)
        if nod:
            S.add_action(h,spec)
        factory = spec['factory']
        profile = S.F.load(factory['typed_scene_design_profile'])
        factory['typed_scene_design_profile'] = S.F.ref(h,'profile.json',dict(profile,production=S.PROFILE))
        data = self.read(h,spec)
        self.assertEqual(len(data['scenes']),len(scenes))
        self.assertEqual(data['roles']['source-normalized']['stage_ids'],['source-normalization'])
        self.assertEqual(data['roles']['plan']['stage_ids'],[])
        self.assertEqual(data['roles']['reading-comparison']['stage_ids'],[])
        self.assertFalse(data['roles']['reader-reveal-register']['stage_ids'])
        return data

    def test_two_stories_and_local_edit(self):
        two = self.story(S.F.A)
        one = self.story(S.F.B,nod=True)
        self.assertEqual(one['distinct'],one['scoped'])
        self.assertGreater(two['scoped']['required_roles'],two['distinct']['required_roles'])
        self.assertGreater(two['scoped']['declared_stages'],len(two['unique_bound_commands']))
        for label,data in (('two',two),('one',one)):
            print(json.dumps(dict(story=label,**data),sort_keys=True))
            d,s = data['distinct'],data['scoped']
            SUMMARY.append(f"{label} roles={d['required_roles']} missing_orders={d['missing_orders']} "
                f"missing_stages={d['missing_stages']}/{d['required_stages']} "
                f"missing_inputs={d['missing_inputs']}/{d['required_inputs']} unique_commands={len(data['unique_bound_commands'])} "
                f"scene_roles={s['required_roles']} scene_missing_stages={s['missing_stages']}/{s['required_stages']}")
        edited = self.story([S.F.A[0],('workshop','Mara')])
        delta = M.changes(two,edited)
        first,second = two['scenes']
        self.assertEqual(delta['actors'],['aactor2'])
        self.assertEqual(delta['departments'][first],[])
        self.assertTrue(delta['departments'][second])
        self.assertTrue(delta['required_departments'][second])
        self.assertEqual(two['distinct'],edited['distinct'])
        print(json.dumps(delta,sort_keys=True))
        SUMMARY.append(f"edit changed_actors={len(delta['actors'])} affected_orders={len(delta['departments'][second])} "
                       f"required_changed={len(delta['required_departments'][second])} "
                       f"other_scene={len(delta['departments'][first])} manual_after_all_inputs=unknown")

    def test_real_composed_declarations_are_counted(self):
        h = S.F.Tests.home(self)
        spec,_ = D.entry(h)
        data = self.read(h,spec)
        for role in ('plan','character-source-context','original-design-intent','design-work-orders'):
            self.assertTrue(data['roles'][role]['stage_ids'])
        self.assertTrue({r['stage'] for r in data['added']} <= set(data['unique_bound_commands']))
        self.assertTrue(data['roles']['approved-source-continuity']['stage_ids'])

    def test_absent_order_and_status_only_are_not_credited(self):
        claims = ['WAIT_CURRENT_APPROVAL','PAYMENT_REQUIRED','MEDIA_AUTHORIZATION_REQUIRED',
                  'DECLARATION_READY_NOT_APPROVED','DECLARED_NOT_APPROVED']
        rows = [(dict(mode='production',stage_ids=[],planner_status=s),False) for s in claims]
        total = M._counts(rows)
        self.assertEqual(total['declared_stages'],0)
        self.assertEqual(total['missing_orders'],len(claims))
        self.assertEqual(total['missing_stages'],len(claims))


if __name__=='__main__':
    ran = unittest.main(verbosity=2,exit=False).result
    if ran.wasSuccessful():
        for line in SUMMARY:
            print(line)
    sys.exit(0 if ran.wasSuccessful() else 1)
