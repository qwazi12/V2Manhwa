"""Numerical articulation contracts only. No approved record, file output or worker."""
import copy
import inspect
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio'), str(ROOT/'character'), str(ROOT/'regress')]
from regress import f_articulation_pipeline as numeric
from studio import character_orders as CO, character_pose_requests as P
from studio import character_stage_requests as CSR, native_character_contract as NC
from studio import department_graph as DG, production_contract as PC, run as RUN


class PoseDeclarations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Only the existing numeric input builder and real canonical assembly
        # job compiler. No other test or execution/approval fixture is invoked.
        numeric.Tests.setUpClass()
        cls.jobs = P.AP.jobs(*numeric.Tests.args)
        cls.actor = cls.jobs['actor']
        cls.source = PC.digest('chapter-source')
        cls.profile = dict(audio_mode='wordless', sound_mode='procedural', character_mode='native-generated',
                           render_mode=inspect.signature(PC.requirements).parameters['render_mode'].default,
                           environment_mode='native-generated')
        subject = dict(kind='character', source_entity='person', canonical_entity='synthetic:person',
                       asset_actor=cls.actor)
        design = dict(subject=subject, canonical_job='chapter-scene-design:'+PC.digest(subject),
                      required_roles=['turnaround:front'], candidate_request_count=1, state=None,
                      source_panels=[], holds=[], provider_authorized=False)
        cls.work = CO.chapter([design],cls.profile,[24,48,60])

    def test_all_jobs_match_exact_contract_without_authority(self):
        suite = P._suite(self.jobs,self.actor)
        self.assertEqual(tuple(suite),NC.pose_slots())
        self.assertEqual(len(suite),45)
        for index,(pose,(q,groups)) in enumerate(suite.items()):
            role = self.work['roles']['pose-evidence@person:'+format(index,'02d')]
            self.assertEqual(role['pose'],pose)
            self.assertFalse(self.jobs['provider_authorized'] or self.jobs['articulation_ready'])
            self.assertEqual(len(groups),len(q['layers']))
            self.assertEqual(set(groups),{P._unit(g) for g in q['layers']})

    def test_numeric_jobs_feed_distinct_dg_paths_for_every_slot(self):
        paths = set()
        order = self.work['actors']['person']['order_sha256']
        for n,q in enumerate(self.jobs['items']):
            suffix = '@person:'+format(n,'02d')
            for stem in ('pose-plan','pose-layer','pose-picture','pose-renderer-mask',
                         'pose-observer-job','pose-observer-acquisition','pose-observer-response',
                         'pose-observer-return','pose-amodal-source','pose-amodal-mask',
                         'pose-amodal-proof','pose-observation'):
                rule = self.work['roles'][stem+suffix]
                group = q['layers'][0]
                if stem in ('pose-layer','pose-renderer-mask'):
                    params = {k:group[k] for k in ('job','actor','side','part')}
                elif stem.startswith('pose-amodal-'):
                    params = dict(job=group['job'])
                else:
                    params = dict(job=q['job'])
                # Each member is an inert input name. No approval or live
                # record is substituted for the actor's actual dependency.
                parents = {}
                for k in rule['direct']+rule['any_direct']:
                    kind, = dict(self.work['roles'][k]['kinds'])
                    parents[k] = [(k,dict(id=k,kind=kind))]
                r = P._request(rule,order,parents,{},params)
                _, _, (output,) = DG.declaration(r['mode'],r['id'],r['params'])
                self.assertIn(params['job'],output['path'])
                self.assertNotIn(output['path'],paths)
                paths.add(output['path'])

    def test_missing_reordered_foreign_and_changed_group(self):
        rows = self.jobs['items']
        for changed in (rows[:-1], [rows[1],rows[0],*rows[2:]], [rows[0],*rows[:-1]]):
            with self.assertRaises(ValueError):
                P._suite(dict(self.jobs,items=changed),self.actor)
        with self.assertRaises(ValueError):
            P._suite(self.jobs,'different')
        q = copy.deepcopy(rows[0])
        q['layers'][0] = rows[1]['layers'][0]
        # A changed outer digest cannot replace the original posture binding.
        q['job'] = P.AP.digest({k:v for k,v in q.items() if k!='job'})
        with self.assertRaises(ValueError):
            P._suite(dict(self.jobs,items=[q,*rows[1:]]),self.actor)
        with self.assertRaises(ValueError):
            P._projection(self.jobs,numeric.Tests.args[1],rows[0],{})

    def test_all_slots_held_without_approved_records(self):
        project = dict(name='metadata', fps=self.work['rates'], stages=[
            dict(id='source',department='intake',kind='data',files=['source.txt'])],
            character_order_scope=CSR.bind(self.work,self.source))
        scope = dict(source_mode=self.work['source_mode'], source_sha256=self.source, rates=self.work['rates'],
                     cast=['person'], bindings={'source':['source']}, **self.profile)
        rows = [dict(role=k) for k in self.work['roles'] if k.startswith('pose-') or k=='articulation@person']
        report = P.enrich(project,scope,ROOT,rows)
        self.assertEqual(len(rows),len(report))
        self.assertTrue(all(r['proposal'] is None and not r.get('proposals') and not r['execution_authorized']
                            and not r['media_authorized'] for r in report))
        self.assertEqual(sum(r['status']=='SOURCE_OR_REVIEW_REQUIRED' for r in report),45)
        self.assertTrue(all('assembly-jobs@person' in r['missing'] for r in report
                            if r['status']=='WAIT_DEPENDENCIES'))
        bad = copy.deepcopy(self.work)
        bad['roles']['pose-evidence@person:00']['guard_direct'] = []
        with self.assertRaises(ValueError):
            P.enrich(dict(project, character_order_scope=CSR.bind(bad,self.source)),scope,ROOT,rows)

    def test_visibility_is_the_observed_subset_only(self):
        q = self.jobs['items'][0]
        units = [P._unit(g) for g in q['layers']]
        observer = dict(job=q['job'], units=units, picture={'id':'picture'})
        pin = {'id':'observer'}
        ref = dict(path=P.ACQ.mask_path(q['job'],units[0]))
        parts = [dict(id=u,amodal=None,visible=ref if i==0 else None) for i,u in enumerate(units)]
        acquired = P.ACQ.record(observer,pin,dict(parts=parts),{units[0]:dict(ref=ref)})
        self.assertEqual(P._visible(observer,pin,acquired),units[:1])
        for bad in (dict(acquired,job={'id':'foreign'}),dict(acquired,visible={}),
                    dict(acquired,observed=dict(parts=parts+[parts[0]])),
                    dict(acquired,observed=dict(parts=[dict(parts[0],id='other')]))):
            with self.assertRaises(ValueError):
                P._visible(observer,pin,bad)

    def test_exact_guard_and_scoped_real_graph_declaration(self):
        rule = self.work['roles']['pose-evidence@person:00']
        order = self.work['actors']['person']['order_sha256']
        stages = []
        def inputs(key):
            kind, = dict(self.work['roles'][key]['kinds'])
            rows = []
            count = len(self.jobs['items'][0]['layers']) if key.startswith(
                ('pose-layer@','pose-amodal-mask@','pose-renderer-mask@')) else 1
            for _ in range(count):
                sid = 'in-'+str(len(stages))
                row = dict(id=sid,kind=kind,path=sid+'.json')
                stages.append(dict(id=sid,department='character-design',run=['{py}','plan/schema.py'],
                                   needs=[],makes=[row]))
                rows.append((sid,row))
            return rows
        parents = {k:inputs(k) for k in rule['direct']}
        guards = {k:inputs(k) for k in rule['guard_direct']}
        r = P._request(rule,order,parents,guards,dict(scoped=True))
        project = dict(name='declarations',fps=self.work['rates'],stages=stages)
        actual = DG.extend(project,[r],ROOT)['project']['stages'][-1]
        self.assertEqual(RUN.coordinator_mode(actual),P.AP.EVIDENCE)
        self.assertEqual(set(actual['guard_inputs']),{o['id'] for rows in guards.values() for _,o in rows})
        self.assertFalse(set(actual['inputs']) & set(actual['guard_inputs']))
        self.assertEqual(actual['makes'][0]['kind'],P.AP.EVIDENCE)
        guard, = guards
        for bad in ({}, {guard:next(iter(parents.values()))}, {guard:guards[guard][:-1]}):
            with self.assertRaises(ValueError):
                P._request(rule,order,parents,bad,dict(scoped=True))


if __name__ == '__main__':
    unittest.main()
