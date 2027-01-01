"""Actual prepare and next-metadata proposals, no stage execution or signers."""
import contextlib
import inspect
import copy
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio')]
from assets import design_adoption as DA, scene_design_intent_worker as SI
from regress import character_setup as F
from studio import character_stage_requests as CSR, character_orders as CO
from studio import department_graph as DG, production_contract as PC, studio_app as APP


PROFILE = dict(audio_mode='wordless', sound_mode='procedural', character_mode='native-generated',
               render_mode=inspect.signature(PC.requirements).parameters['render_mode'].default, environment_mode='native-generated')


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare

    def fixture(self, story, choices=True):
        home = self.home()
        spec, jobs = F.fixture(home, story)
        f = spec['factory']
        profile = F.load(f['typed_scene_design_profile'])
        f['typed_scene_design_profile'] = F.ref(home, 'profile.json', dict(profile, production=PROFILE))
        if not choices:
            del f['typed_scene_design_choices']
        report, _ = self.prepare(home, spec)
        work = report['character_setup']['character_work']
        project = F.load(report['project'])
        self.assertEqual(project['character_order_scope'], CSR.bind(work))
        self.assertEqual(set(work['actors']), {j['subject']['source_entity'] for j in jobs})
        return home, project, work, spec['source']['ref']['sha256']

    def scope(self, project, work, source):
        bindings = {'source':['src-story']}
        if work['source_mode']=='typed-text':
            # The prepared project includes both preview poses at each rate.
            # Keep these canonical bindings even when removing design stages.
            for rate in work['rates']:
                for pose in ('drawing','physical'):
                    name = 'preview-request@'+str(rate)+':'+pose
                    sid = 'src-preview-request-'+str(len(bindings)-1)
                    stage, = [s for s in project['stages'] if s['id']==sid]
                    self.assertEqual(stage['department'],'layout')
                    doc = json.loads(Path(stage['files'][0]).read_bytes())
                    self.assertEqual((doc['rate'],doc['pose']),(rate,pose))
                    bindings[name] = [sid]
        if any(st['id']=='typed-audio-intent-check' for st in project['stages']):
            bindings.update({'audio-intent':['src-audio-intent'],
                             'typed-audio-intent-check':['typed-audio-intent-check'],
                             'department-work-profile':['src-department-profile']})
        assigned = {sid for ids in bindings.values() for sid in ids}
        return dict(format=PC.FORMAT, project=project['name'], project_sha256=PC.digest(project),
                    source_mode=work['source_mode'], source_sha256=source, rates=work['rates'],
                    cast=sorted(work['actors']), bindings=bindings,
                    auxiliary=[s['id'] for s in project['stages'] if s['id'] not in assigned], **work['profile'])

    def propose(self, home, project, work, source, *, bad=False, compose=False):
        scope = self.scope(project, work, source)
        p = F.ref(home, 'partial.json', project)
        s = F.ref(home, 'scope.json', scope)
        argv = ['next-metadata','--project',p['path'],'--project-sha256',p['sha256'],
                '--scope',s['path'],'--scope-sha256',s['sha256']]
        if compose:
            argv.extend(['--compose-ready','--limit','1'])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = APP.main(argv)
        self.assertEqual(code, 3 if bad else 0, err.getvalue())
        result = json.loads(err.getvalue() if bad else out.getvalue())
        self.assertFalse(result['execution_authorized'])
        return result

    def test_two_sources_resume_only_missing_design_work_and_local_change(self):
        snapshots = []
        for story in (F.A, F.B, [F.A[0], ('workshop','Mara')]):
            home, p, work, source = self.fixture(story)
            previous = next(s for s in p['stages'] if s['id']=='scene-design-art-jobs')
            p['stages'].remove(previous)
            report = self.propose(home,p,work,source)
            row = next(r for r in report['roles'] if r['role']=='scene-design-art-jobs')
            self.assertEqual(row['status'], 'DECLARATION_READY_NOT_APPROVED')
            self.assertTrue(row['auxiliary'])
            self.assertFalse(row['execution_authorized'])
            self.assertEqual(row['source_jobs'], {a:j['canonical_job'] for a,j in work['actors'].items()})
            snapshots.append(row)
            stage = DG.extend(p,[row['proposal']],home)['project']['stages'][-1]
            self.assertEqual(APP.RUN.coordinator_mode(stage),'design-art-jobs')
            self.assertFalse(APP.RUN.media_stage(stage))
            for field in ('inputs','needs','run','makes'):
                self.assertEqual(stage[field],previous[field])
        old, _, new = snapshots
        changed = {a for a,h in old['actor_requirements'].items() if new['actor_requirements'][a]!=h}
        self.assertEqual(changed, {'aactor2'})
        self.assertNotEqual(old['source_jobs']['aactor1'],new['source_jobs']['aactor1'])

    def test_composition_reuses_existing_stages_and_keeps_auxiliary_binding(self):
        h,p,w,src = self.fixture(F.B)
        p['stages'] = [s for s in p['stages'] if s['id'] not in (SI.MODE,'scene-design-art-jobs')]
        first = self.propose(h,p,w,src,compose=True)
        self.assertEqual([x['stage'] for x in first['added']], [SI.MODE])
        self.assertIn(SI.MODE, first['scope']['auxiliary'])
        self.assertNotIn(SI.MODE, first['scope']['bindings'])
        second = self.propose(h,first['project'],w,src,compose=True)
        self.assertEqual([x['stage'] for x in second['added']], ['scene-design-art-jobs'])
        self.assertFalse(any(r['role'] in (SI.MODE,'scene-design-art-jobs') for r in second['remaining']))
        self.assertFalse(second['media_authorized'] or second['release_authorized'])

    def test_missing_choices_and_changed_dispatch_cannot_advance(self):
        h,p,w,src = self.fixture(F.B, choices=False)
        report = self.propose(h,p,w,src)
        row = next(r for r in report['roles'] if r['role']==SI.MODE)
        self.assertEqual(row['missing'], ['src-scene-design-choices'])
        self.assertIsNone(row['proposal'])
        self.assertIn('choices', row['question'])
        h,p,w,src = self.fixture(F.B)
        stage = next(s for s in p['stages'] if s['id']=='src-scene-design-dispatch')
        path = Path(stage['files'][0])
        data = json.loads(path.read_text(encoding='utf-8'))
        data['work_jobs'] = ['scene-design:'+'0'*64]
        ref = F.ref(h,path.name,data)
        stage['assets'][str(path)]['sha256'] = ref['sha256']
        self.assertIn('dispatch differs', self.propose(h,p,w,src,bad=True)['reason'])

    def test_removed_guard_refused_even_after_fresh_project_and_scope_hashes(self):
        h,p,w,src = self.fixture(F.B)
        bad = copy.deepcopy(w)
        bad['roles']['pose-evidence@aactor1:00']['guard_direct'] = []
        p['character_order_scope'] = CSR.bind(bad)
        self.assertIn('guard', self.propose(h,p,w,src,bad=True)['reason'])
        p['character_order_scope'] = CSR.bind(w)
        # Even dropping the whole dependency and its guard list is refused.
        q = dict(id='assembly',mode='articulation-assembly-jobs',needs=['src-story'],
                 inputs=['src:source.txt'],params=dict(output_id='assembly',scoped=True))
        p = DG.extend(p,[q],h)['project']
        scope = self.scope(p,w,src)
        scope['bindings']['assembly-jobs@aactor1'] = ['assembly']
        scope['auxiliary'].remove('assembly')
        with self.assertRaisesRegex(ValueError,'exact guard'):
            CSR.enrich(p,scope,h,[])

    def test_omitted_reader_accountability_cannot_resume_a_job(self):
        h,p,w,src = self.fixture(F.B)
        p['stages'] = [s for s in p['stages'] if s['id'] != 'scene-design-art-jobs']
        reader = next(s for s in p['stages'] if s['id']=='reading-normalization')
        reader['needs'].remove('src-reader-attestations')
        reader['inputs'].remove('src:attest.json')
        self.assertIn('accountability', self.propose(h,p,w,src,bad=True)['reason'])

    def test_chapter_missing_current_source_does_not_choose_a_panel(self):
        h = self.home()
        source = F.ref(h,'chapter.json',dict(metadata_only=True))
        entity = 'synthetic:actor'
        subject = dict(source_entity='actor',canonical_entity=entity,
                       asset_actor=DA.stable_actor(entity),kind='character')
        item = dict(canonical_job='chapter-scene-design:'+PC.digest(subject), subject=subject, state=None,
                    source_panels=[], holds=['MISSING_CURRENT_PANEL_OCCURRENCE'], required_roles=['turnaround:front'],
                    candidate_request_count=1, provider_authorized=False)
        work = CO.chapter([item],PROFILE,[24,48,60])
        p = dict(name='held',fps=[24,48,60],character_order_scope=CSR.bind(work,source['sha256']),
                 stages=[dict(id='src-story',department='intake',kind='data',files=[source['path']],
                              assets={source['path']:{'sha256':source['sha256'],'is':'synthetic metadata only'}})])
        report = self.propose(h,p,work,source['sha256'])
        row = next(r for r in report['roles'] if r['role']=='design-work-orders')
        self.assertIn('character-source-context',row['missing'])
        self.assertEqual(row['subject_holds'], {'actor':item['holds']})
        self.assertIn('panel occurrence', row['question'])
        self.assertIsNone(row['proposal'])
        self.assertFalse(report['media_authorized'])



    def test_automatic_partial_scope_and_replay_at_front_door(self):
        for story in (F.A,F.B):
            home=self.home()
            spec,_=F.fixture(home,story)
            f=spec['factory']
            profile=F.load(f['typed_scene_design_profile'])
            f['typed_scene_design_profile']=F.ref(home,'profile.json',dict(profile,production=PROFILE))
            report,args=self.prepare(home,spec)
            project=report['project']
            ref=report['outputs']['production-scope.json']
            scope=F.load(ref)
            self.assertEqual(scope['project_sha256'],project['sha256'])
            self.assertEqual(scope['bindings']['source-normalized'],['source-normalization'])
            self.assertNotIn('reading-comparison',scope['bindings'])
            self.assertIn('reading-normalization',scope['auxiliary'])
            self.assertEqual(scope['cast'],sorted(report['character_setup']['character_work']['actors']))
            APP.prepared(*args)
            out,err=io.StringIO(),io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code=APP.main(['next-metadata','--project',project['path'],'--project-sha256',project['sha256'],
                               '--scope',ref['path'],'--scope-sha256',ref['sha256']])
            self.assertEqual(code,0,err.getvalue())
            result=json.loads(out.getvalue())
            self.assertFalse(result['execution_authorized'] or result['media_authorized'])
            self.assertTrue(any(r['role']=='reader-commitment-documents' and r['status']=='SOURCE_OR_REVIEW_REQUIRED'
                                for r in result['roles']))
            del scope['bindings']['reader-attestations']
            report['outputs']['production-scope.json']=F.ref(home,'altered-scope.json',APP.FACTORY.canon(scope))
            altered=F.ref(home,'altered.json',report)
            with self.assertRaisesRegex(ValueError,'prepared scope differs'):
                APP.prepared(*args[:2],altered['path'],altered['sha256'])

if __name__ == '__main__':
    unittest.main()
