"""The real typed front door, pure JSON validation and rejection controls.
No registered grants, signatures, real jobs, audio or provider execution.
"""
import contextlib
import io
import json
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import character_setup as F
from studio import production_contract as PC, project_factory as PF, typed_audio_intent as A


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare

    def fixture(self,scenes,mode='wordless'):
        h = self.home()
        spec,_ = F.fixture(h,scenes)
        f = spec['factory']
        d = F.load(f['typed_scene_design_profile'])
        d['production'] = dict(audio_mode=mode,sound_mode='procedural',character_mode='native-generated',
                               render_mode='ordinary-prop',environment_mode='native-generated')
        f['typed_scene_design_profile'] = F.ref(h,'profile.json',d)
        return h,spec

    def next_metadata(self,h,p,s,status=0):
        pr = F.ref(h,'partial.json',PC.canon(p))
        scope = F.ref(h,'partial-scope.json',PC.canon(dict(s,project_sha256=pr['sha256'])))
        out,err = io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            rc = F.APP.main(['next-metadata','--project',pr['path'],'--project-sha256',pr['sha256'],
                             '--scope',scope['path'],'--scope-sha256',scope['sha256']])
        self.assertEqual(rc,status,err.getvalue())
        result = json.loads((err if rc else out).getvalue())
        self.assertFalse(result['execution_authorized'])
        return result

    def graph(self,h,spec):
        report,args = self.prepare(h,spec)
        _,p,current = F.APP.prepared(*args)
        self.assertNotIn('audio_intent',current['unapplied_inputs'])
        scope = F.load(report['outputs']['production-scope.json'])
        self.assertEqual(scope['bindings'][A.INTENT],[A.ROOTS[0]])
        self.assertEqual(scope['bindings'][A.KIND],[A.KIND])
        st = A.exact_stage(p,h)
        self.assertFalse(st['diagnostic'] or F.APP.RUN.media_stage(st))
        self.assertEqual(st['run'][1:3],[A.WORKER,'adopt'])
        self.assertEqual(st['needs'],list(A.ROOTS))
        roots = {s['id']:s['department'] for s in p['stages'] if s['id'] in A.ROOTS}
        self.assertEqual([roots[i] for i in A.ROOTS],['sound','planning','intake'])
        for sid in A.ROOTS:
            wrong = deepcopy(p)
            next(s for s in wrong['stages'] if s['id']==sid)['department'] = (
                'planning' if roots[sid]=='intake' else 'intake')
            with self.assertRaisesRegex(ValueError,'wrong original typed audio source'):
                A.exact_stage(wrong,h)
        self.assertEqual({s['id'] for s in p['stages'] if s.get('kind')==A.INTENT},{A.ROOTS[0]})
        self.assertFalse(any(o['kind']==A.INTENT for s in p['stages'] for o in s.get('makes',())))
        roles = self.next_metadata(h,p,scope)['roles']
        self.assertFalse({A.INTENT,A.KIND}.intersection(x['role'] for x in roles))
        return report,p,scope

    def test_two_stories(self):
        for scenes,mode in ((F.A,'wordless'),(F.B,'spoken')):
            h,spec = self.fixture(scenes,mode)
            report,p,scope = self.graph(h,spec)
            ref = report['outputs'][A.LABEL]
            self.assertEqual(F.load(ref),A._default(mode))
            self.assertEqual(set(F.load(ref)),{'format','reason','effects','narration'})
            self.assertIs(F.load(ref)['effects'],True)
            self.assertEqual(F.load(report['outputs']['factory-spec.json'])['audio_intent'],ref)
            self.assertEqual(scope['audio_mode'],mode)
            req = PC.requirements('typed-text',mode,scope['cast'],scope['rates'],
                                  'procedural','native-generated','ordinary-prop')
            self.assertEqual(req[A.INTENT].mode,'source')
            self.assertEqual(req[A.KIND].mode,'production')
            self.assertEqual(req[A.KIND].workers,(A.WORKER,))
            self.assertEqual(set(req[A.KIND].direct),{A.INTENT,'department-work-profile','source'})
            self.assertFalse(req[A.KIND].optional)
            self.assertEqual('narration' in req,mode=='spoken')
            self.assertFalse(any(s.get('kind')=='narration' for s in p['stages']))

    def test_explicit_original(self):
        h,spec = self.fixture(F.A,'spoken')
        raw = dict(format='audio-intent-1',narration='spoken',effects=True,reason='Explicit narration.',
                   source_speech='narrator_only')
        ref = F.ref(h,'given.json',raw)
        spec['factory']['audio_intent'] = ref
        report,p,_ = self.graph(h,spec)
        self.assertNotIn(A.LABEL,report['outputs'])
        self.assertEqual(F.load(report['outputs']['factory-spec.json'])['audio_intent'],ref)
        roots = A._roots(p,h)
        self.assertEqual(roots[0],('audio-intent:given',ref['path'],ref['sha256']))
        self.assertEqual(F.load(ref),raw)

    def test_wrong_original(self):
        for patch in (dict(narration='spoken'),dict(effects=False),dict(reason=' '),
                      dict(source_speech='narrator_only'),dict(fixture=True)):
            with self.subTest(patch=patch):
                h,spec = self.fixture(F.B)
                spec['factory']['audio_intent'] = F.ref(h,'given.json',dict(A._default('wordless'),**patch))
                self.prepare(h,spec,expected=2)
        h,spec = self.fixture(F.B)
        report,p,scope = self.graph(h,spec)
        original = report['outputs'][A.LABEL]
        F.ref(h,Path(original['path']).name,A._default('spoken'))
        self.next_metadata(h,p,scope,3)

    def test_removed_check(self):
        h,spec = self.fixture(F.B)
        _,p,scope = self.graph(h,spec)
        bad = deepcopy(scope)
        bad['auxiliary'] += bad['bindings'].pop(A.KIND)
        self.next_metadata(h,p,bad,3)
        missing = dict(p,stages=[s for s in p['stages'] if s['id']!=A.KIND])
        bad['auxiliary'].remove(A.KIND)
        self.next_metadata(h,missing,bad,3)
        other = deepcopy(p)
        next(s for s in other['stages'] if s['id']==A.KIND)['run'][-1] += 'x'
        self.next_metadata(h,other,scope,3)
        duplicate = deepcopy(p)
        original = next(s for s in p['stages'] if s['id']==A.ROOTS[0])
        duplicate['stages'].append(dict(original,id='another'))
        with self.assertRaises(ValueError):A.exact_stage(duplicate)
        aid = A._roots(p,h)[0][0]
        empty = SimpleNamespace(d={'artifacts':{aid:dict(kind=A.INTENT)}})
        with self.assertRaisesRegex(ValueError,'current factory audio check'):
            A.before_use(empty,missing,dict(id='consumer'),[aid],{})
        with self.assertRaisesRegex(ValueError,'current factory audio check'):
            A.before_use(empty,p,dict(id='consumer',diagnostic=True),[aid],{})

    def test_wrong_factory_inputs(self):
        h,spec = self.fixture(F.B)
        _,p,_ = self.graph(h,spec)
        roots = A._roots(p,h)
        records = {i:dict(kind=k,sha256=sha,draft=False,parents=[])
                   for (i,_,sha),k in zip(roots,(A.INTENT,'data','data'))}
        data = {i:Path(path).read_bytes() for i,path,_ in roots}
        def get(i,digest):
            self.assertEqual(PC.sha(data[i]),digest)
            return data[i]
        ai,pi,si = [i for i,_,_ in roots]
        bound = [(i,sha) for i,_,sha in roots[1:]]
        body = PC.strict(A.adopt(records,ai,data[ai],bound,get))
        self.assertEqual(body,dict(format=A.RULES,audio_mode='wordless',intent_sha256=PC.sha(data[ai]),
                                   profile_sha256=PC.sha(data[pi]),story_sha256=PC.sha(data[si]),
                                   provider_authorized=False,production_release=False))
        with self.assertRaises(ValueError):A.adopt(records,ai,data[ai],bound[:-1],get)
        with self.assertRaises(ValueError):A._check(data[ai],data[pi],b'A different story.')
        for change in (dict(parents=[dict(id=pi)]),dict(guard_parents=[dict(id=si)]),dict(draft=True)):
            with self.subTest(change=change),self.assertRaises(ValueError):
                altered = dict(records)
                altered[ai] = dict(records[ai],**change)
                A.adopt(altered,ai,data[ai],bound,get)

    def test_no_implicit_choice_or_chapter_override(self):
        h = self.home()
        spec,_ = F.fixture(h,F.B)
        report,args = self.prepare(h,spec)
        _,p,_ = F.APP.prepared(*args)
        self.assertNotIn(A.LABEL,report['outputs'])
        self.assertFalse(set(s['id'] for s in p['stages']) & {A.KIND,A.ROOTS[0]})
        chapter = dict(source=dict(format='chapter-package'),chapter_scene_source_authority=True)
        A.prepare(chapter,h,self.fail)
        self.assertNotIn('audio_intent',chapter)


if __name__=='__main__':
    unittest.main(verbosity=2)
