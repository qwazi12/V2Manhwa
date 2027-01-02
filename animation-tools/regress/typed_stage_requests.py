"""Exercise the typed prepare and metadata fronts with temporary text/JSON.

The reader fixture uses unverifiable marker strings. These are declarations
only. No signatures, enrollments, workers, media or live calls are made.
"""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import character_setup as F, reader_stage_requests as R
from studio import next_metadata as NM, production_contract as PC, run as RUN
from studio import reader_commit_reveal as CR, typed_stage_requests as TS


class Tests(unittest.TestCase):
    def prepare(self, scenes, *, pending=False, audio='wordless'):
        home = F.Tests.home(self)
        spec, _ = F.fixture(home, scenes)
        evidence, protocol = R.fixture(home, scenes, pending=pending)
        for key in ('reader_roster', 'reader_pair', 'reader_attestations', 'reading_review'):
            spec[key] = evidence[key]
        spec['reader_protocol'] = protocol
        factory = spec['factory']
        profile = F.load(factory['typed_scene_design_profile'])
        production = dict(audio_mode=audio, sound_mode='procedural', character_mode='native-generated',
                          render_mode='ordinary-prop', environment_mode='native-generated')
        factory['typed_scene_design_profile'] = F.ref(home, 'profile.json', dict(profile, production=production))
        report, args = F.Tests.prepare(self, home, spec)
        _, project, current = F.APP.prepared(*args)
        self.assertTrue(current['production_blocking'])
        return home, project, F.load(report['outputs']['production-scope.json'])

    def compose(self, home, project, scope, limit):
        # Prepare pins the factory's trailing newline. Metadata successors
        # use the production contract's compact bytes.
        raw = PC.canon(project)
        if scope['project_sha256'] != PC.sha(raw):
            raw = R.PF.canon(project)
        p = F.ref(home, 'input-project.json', raw)
        self.assertEqual(p['sha256'], scope['project_sha256'])
        s = F.ref(home, 'input-scope.json', scope)
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = F.APP.main(['next-metadata', '--project', p['path'], '--project-sha256', p['sha256'],
                               '--scope', s['path'], '--scope-sha256', s['sha256'],
                               '--compose-ready', '--limit', str(limit)])
        self.assertEqual(code, 0, stderr.getvalue())
        doc = json.loads(stdout.getvalue())
        self.assertFalse(doc['execution_authorized'] or doc['media_authorized'] or doc['release_authorized'])
        self.assertEqual(doc['scope_sha256'], PC.digest(doc['scope']))
        self.assertEqual(doc['project_sha256'], PC.digest(doc['project']))
        ref = F.ref(home, 'successor.json', doc['project'])
        loaded, _, _ = RUN.load(ref['path'], home / 'out', ref['sha256'])
        F.APP.verify_data_graph(loaded)
        self.assertEqual(doc['project'], loaded)
        return doc

    def propose(self, home, project, scope, **kw):
        scope = dict(scope, project_sha256=PC.digest(project))
        report = NM.propose(PC.canon(project), PC.canon(scope), PC.digest(scope), home, **kw)
        self.assertFalse(report['execution_authorized'])
        return {r['role']:r for r in report['roles']}

    def test_ordinary_plan_then_character_source(self):
        home, project, scope = self.prepare(F.B)
        first = self.compose(home, project, scope, 1)
        self.assertEqual([a['mode'] for a in first['added']], ['compile-plan'])
        plan = R.stage(first['project'], 'auto-plan')
        reading = R.stage(project, 'reading-normalization')
        self.assertEqual(set(plan['inputs']), {*reading['inputs'], 'story-reading'})
        self.assertIn(CR.REGISTER_KIND, plan['inputs'])
        self.assertNotIn('src:register.json', plan['inputs'])
        offer = next(r for r in first['remaining'] if r['role'] == TS.CONTEXT)
        self.assertEqual(offer['status'], TS.READY)
        self.assertFalse(offer['execution_authorized'] or offer['provider_authorized'])
        second = self.compose(home, first['project'], first['scope'], 1)
        self.assertEqual([a['mode'] for a in second['added']], ['original-source'])
        binding = second['scope']['bindings']
        sid, = binding[TS.CONTEXT]
        stage = R.stage(second['project'], sid)
        self.assertEqual(stage['inputs'], ['src:source.txt', 'story-source', 'story-reading', 'auto-plan'])
        self.assertFalse(stage['guard_inputs'] or RUN.media_stage(stage))
        self.assertEqual(stage['run'], ['{py}', RUN.ORIGINAL_SOURCE_WORKER, 'original-source'])
        self.assertNotIn('original-design-intent', binding)
        self.assertNotIn('design-work-orders', binding)
        rows = self.propose(home, second['project'], second['scope'])
        self.assertNotIn(TS.CONTEXT, rows)
        intent = rows['original-design-intent']
        self.assertEqual(intent['status'], TS.READY)
        self.assertEqual(intent['proposal']['mode'],'original-design-intent')
        self.assertFalse(intent['execution_authorized'])
        self.assertEqual(binding['original-design-choices'],['src-scene-design-choices'])
        self.assertEqual(intent['proposal']['needs'],[sid,'src-story','auto-plan','src-scene-design-choices'])
        self.assertIn('original-design-intent', rows['design-work-orders']['missing'])
        bad = deepcopy(second['project'])
        wrong = R.stage(bad,sid)
        wrong['inputs'].remove('story-reading')
        wrong['guard_inputs'].append('story-reading')
        with self.assertRaises(ValueError):
            self.propose(home, bad, second['scope'])
        supplied = deepcopy(second['scope'])
        supplied['auxiliary'].remove(F.SI.MODE)
        supplied['bindings']['original-design-intent'] = [F.SI.MODE]
        with self.assertRaises(ValueError):
            self.propose(home, second['project'], supplied)

    def test_source_metric_work_only_on_the_exact_current_plan(self):
        home,p,s=self.prepare(F.B)
        graph=self.compose(home,p,s,128)
        role=RUN.METRIC_SOURCE_MODES[0]
        sid,=graph['scope']['bindings'][role]
        doc=graph['project']
        st=R.stage(doc,sid)
        self.assertEqual(st['inputs'],['auto-plan','story-source','auto-character-source-context'])
        self.assertEqual(st['run'],['{py}',RUN.METRIC_SOURCE_WORKER,role])
        self.assertFalse(st.get('diagnostic') or st.get('guard_inputs') or RUN.media_stage(st))
        self.assertNotIn(RUN.METRIC_SOURCE_MODES[1],graph['scope']['bindings'])
        self.assertEqual(self.compose(home,doc,graph['scope'],128)['added'],[])
        for fault in ('swap','guard','stale','draft','remove','alias'):
            bad=deepcopy(doc)
            t=R.stage(bad,sid)
            if fault=='swap':t['inputs'].reverse()
            if fault=='guard':t['guard_inputs']=[t['inputs'].pop()]
            if fault=='stale':t['needs'].reverse()
            if fault=='draft':R.stage(bad,'auto-plan')['diagnostic']=True
            if fault=='remove':t['inputs'].pop()
            if fault=='alias':t['makes'][0]['path']='unscoped.json'
            with self.assertRaises(F.APP.Held):
                F.APP.verify_data_graph(bad)
            with self.assertRaises((ValueError,RUN.Invalid)):
                self.propose(home,bad,graph['scope'])

    def test_performance_selects_current_plan_source_comparison_and_intent(self):
        home,p,s=self.prepare(F.B)
        from unittest.mock import patch
        role=RUN.SOURCE_PERFORMANCE_MODES[0]
        with patch.object(TS,'verify_performance',wraps=TS.verify_performance) as checked:
            graph=self.compose(home,p,s,128)
        self.assertTrue(any(call.args[1]['run'][-1]==role for call in checked.call_args_list))
        sid,=graph['scope']['bindings'][role]
        doc=graph['project']
        st=R.stage(doc,sid)
        intent,=RUN.stage_artifact_ids(R.stage(doc,'src-audio-intent'),home)
        self.assertEqual(st['inputs'],['auto-plan','story-source','story-reading',intent])
        self.assertEqual(st['run'],['{py}',RUN.SOURCE_PERFORMANCE_WORKER,role])
        self.assertFalse(st.get('diagnostic') or st.get('guard_inputs') or RUN.media_stage(st))
        self.assertNotIn(RUN.SOURCE_PERFORMANCE_MODES[1],graph['scope']['bindings'])
        for fault in ('swap','guard','remove','alias','draft','source'):
            bad=deepcopy(doc)
            t=R.stage(bad,sid)
            if fault=='swap':t['inputs'][1:3]=t['inputs'][2:0:-1]
            if fault=='guard':t['guard_inputs']=[t['inputs'].pop()]
            if fault=='remove':t['needs'].pop()
            if fault=='alias':t['makes'][0]['path']='wrong.json'
            if fault=='draft':t['diagnostic']=True
            if fault=='source':t['inputs'][-1]='audio-intent:changed'
            with self.assertRaises(F.APP.Held):
                F.APP.verify_data_graph(bad)
            with self.assertRaises((ValueError,RUN.Invalid)):
                self.propose(home,bad,graph['scope'])

    def test_multiple_locations_and_incomplete_review_do_not_compile(self):
        for scenes, pending in ((F.A, False), (F.B, True)):
            h, p, s = self.prepare(scenes, pending=pending)
            rows = self.propose(h,p,s)
            self.assertEqual(rows['plan']['status'], 'WAIT_DEPENDENCIES' if pending else 'WAIT_LOCAL_PLAN')
            if not pending:
                performance = rows[RUN.SOURCE_PERFORMANCE_MODES[0]]
                self.assertEqual(performance['status'],'WAIT_DEPENDENCIES')
                self.assertIsNone(performance['proposal'])
                self.assertIn('plan',performance['missing'])
                self.assertEqual(performance['detail'],'Current local performance inputs required.')
            for role in ('plan', TS.CONTEXT):
                self.assertIsNone(rows[role]['proposal'])
                if pending:
                    self.assertIn(TS.READING, rows[role]['missing'])

    def test_unreviewed_narration_cannot_replace_final_plan(self):
        h, p, s = self.prepare(F.B, audio='spoken')
        first = self.compose(h,p,s,1)
        self.assertEqual([a['role'] for a in first['added']], ['original-plan'])
        row = next(r for r in first['remaining'] if r['role'] == TS.CONTEXT)
        self.assertIn('plan', row['missing'])
        self.assertIsNone(row['proposal'])

    def test_resealed_swaps_guards_and_stale_inputs_are_refused(self):
        h, p, s = self.prepare(F.B)
        first = self.compose(h,p,s,1)
        p, s = first['project'], first['scope']
        replaced = deepcopy(s)
        roles = replaced['bindings']
        roles['reader-first'], roles['reader-second'] = roles['reader-second'], roles['reader-first']
        with self.assertRaises(ValueError):
            self.propose(h,p,replaced)
        for change in ('guard', 'draft', 'auxiliary'):
            doc, scope = deepcopy(p), deepcopy(s)
            st = R.stage(doc, 'auto-plan')
            if change == 'guard':
                st['inputs'].remove(CR.REGISTER_KIND)
                st['guard_inputs'].append(CR.REGISTER_KIND)
            elif change == 'draft':
                st['diagnostic'] = True
            else:
                scope['auxiliary'].extend(scope['bindings'].pop('plan'))
            with self.assertRaises(ValueError, msg=change):
                self.propose(h, doc, scope)
        with self.assertRaises(ValueError):
            self.propose(h,p,s,manifest={'approvals':'untrusted'})
        F.ref(h, 'reveal-first.json', dict(replaced=True))
        with self.assertRaises(ValueError):
            self.propose(h,p,s)


if __name__ == '__main__':
    unittest.main(verbosity=2)
