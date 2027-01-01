"""Unsigned local typed setup. Only disposable non-executable text and JSON.

These controls exercise declarations and refusal through the studio front
door. They never run a worker, a source gate, a provider, or a signed job.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import character_setup as F, typed_audio_intent as T
from studio import department_graph as DG, provider_tool_inputs as PTI, provider_tool_validation as V

DESIGN = 'design-tool-provider-command'
ART = 'art-provider-command'
ENV = 'environment-tool-provider-command'
EXE = 'design-tool-provider-executable'


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = T.Tests.next_metadata

    def fixture(self, scenes, keys):
        h,spec = T.Tests.fixture(self,scenes)
        f = spec['factory']
        if keys:
            pins = {key:F.ref(h,key+'.txt',('Inert text for '+key+'.').encode()) for key in keys}
            for r in pins.values():
                self.assertFalse(Path(r['path']).stat().st_mode & 0o111)
            f[PTI.FIELD] = pins
            if EXE in pins:
                profile = F.load(f['typed_scene_design_profile'])
                profile['model']['executable_sha256'] = pins[EXE]['sha256']
                f['typed_scene_design_profile'] = F.ref(h,'profile.json',profile)
        return h,spec

    def test_two_stories_explicit_only(self):
        self.assertEqual(len(V.ROLES),10)
        for scenes,keys in ((F.A,sorted(V.ROLES)),(F.B,[ART,ENV]),(F.B,[])):
            with self.subTest(roles=keys):
                h,spec = self.fixture(scenes,keys)
                pins = spec['factory'].get(PTI.FIELD,{})
                report,args = self.prepare(h,spec)
                _,project,current = F.APP.prepared(*args)
                scope = F.load(report['outputs']['production-scope.json'])
                factory = F.load(report['outputs']['factory-spec.json'])
                self.assertEqual(factory.get(PTI.FIELD,{}),pins)
                self.assertEqual(PTI.FIELD in factory,bool(keys))
                by = {s['id']:s for s in project['stages'] if s.get('kind') in PTI.KINDS}
                self.assertEqual(set(by),{'src-'+k+'-input' for k in keys})
                bound = scope['bindings']
                self.assertFalse(set(V.ROLES) & bound.keys())
                self.assertFalse(report['department_stage_setup']['provider_authorized'])
                self.assertFalse(report['character_setup']['provider_authorized'])
                for k,(dept,kind) in V.ROLES.items():
                    role = k+'-input'
                    if k not in pins:
                        self.assertNotIn(role,bound)
                        continue
                    ref = pins[k]
                    path = Path(ref['path'])
                    sid = 'src-'+role
                    self.assertEqual(bound[role],[sid])
                    self.assertNotIn(sid,scope['auxiliary'])
                    self.assertEqual(current['inputs'][role],dict(ref,id=kind+':'+path.stem,stage=sid))
                    source = by[sid]
                    self.assertEqual((source['department'],source['kind'],source['files']),(dept,kind,[str(path)]))
                    self.assertEqual(source['assets'][str(path)]['sha256'],ref['sha256'])
                    self.assertFalse({'run','makes','draft','diagnostic','guard_inputs'} & source.keys())
                    self.assertEqual(path.read_text(),'Inert text for '+k+'.')
                    self.assertFalse(path.stat().st_mode & 0o111)
                    if dept!='character-design':
                        for scene in report['department_stage_setup']['scenes']:
                            self.assertEqual(scene['roles'][role]['status'],'DECLARED_NOT_APPROVED')
                            self.assertEqual(scene['roles'][role]['stages'],[sid])
                proposed = self.next_metadata(h,project,scope)
                self.assertFalse(proposed['media_authorized'] or proposed['release_authorized'])
                rows = {r['role']:r for r in proposed['roles']}
                offered = []
                for k in keys:
                    self.assertNotIn(k+'-input',rows)
                    proof = rows[k].get('proposal')
                    if proof is not None:
                        self.assertEqual(proof['mode'],V.MODE)
                        self.assertEqual(proof['needs'],bound[k+'-input'])
                        self.assertEqual(proof['inputs'],[current['inputs'][k+'-input']['id']])
                        self.assertEqual(proof['params']['role'],k)
                        offered.append(proof)
                    else:
                        self.assertNotIn('READY',rows[k]['status'])
                        self.assertFalse(rows[k].get('provider_authorized'))
                self.assertEqual({q['params']['role'] for q in offered},set(keys))
                if offered:
                    result = DG.extend(project,offered,h)
                    self.assertEqual(result['status'],'UNEXECUTED_PRODUCTION_DECLARATIONS')
                    stages = result['project']['stages'][len(project['stages']):]
                    self.assertEqual(len(stages),len(offered))
                    for st in stages:
                        self.assertTrue(V.validate_inputs(st,project['stages'],st['inputs'],h))

    def test_bad_pins_and_profile(self):
        for problem in ('wrong-role','empty','stale','unknown-field','alias','same-id','link','symlink',
                        'other-source','profile-alias','wrong-executable','foreign-profile'):
            with self.subTest(problem=problem):
                h,spec = self.fixture(F.B,[DESIGN,ART])
                f = spec['factory']
                pins = f[PTI.FIELD]
                if problem=='wrong-role':
                    pins[ENV+'-input'] = pins.pop(ART)
                elif problem=='empty':
                    pins.clear()
                elif problem=='stale':
                    pins[ART]['sha256'] = '0'*64
                elif problem=='unknown-field':
                    pins[ART]['approved'] = True
                elif problem=='alias':
                    pins[ART] = pins[DESIGN]
                elif problem=='same-id':
                    pins[ART] = F.ref(h,DESIGN+'.json',dict(text='different file'))
                elif problem in ('link','symlink'):
                    path = h/'alias.txt'
                    if problem=='link':
                        path.hardlink_to(pins[DESIGN]['path'])
                    else:
                        path.symlink_to(pins[DESIGN]['path'])
                    pins[ART] = dict(pins[DESIGN],path=str(path))
                elif problem=='other-source':
                    pins[ART] = spec['source']['ref']
                elif problem=='profile-alias':
                    pins[ART] = f['typed_scene_design_profile']
                elif problem=='wrong-executable':
                    pins[EXE] = F.ref(h,'other.txt',b'Inert mismatched text.')
                else:
                    profile = F.load(f['typed_scene_design_profile'])
                    profile['production']['character_mode'] = 'native-reuse'
                    f['typed_scene_design_profile'] = F.ref(h,'profile.json',profile)
                self.prepare(h,spec,expected=2)

    def test_resume_cannot_swap_hide_or_draft_root(self):
        h,spec = self.fixture(F.B,[ART,ENV])
        report,args = self.prepare(h,spec)
        _,p,_ = F.APP.prepared(*args)
        scope = F.load(report['outputs']['production-scope.json'])
        a,e = ART+'-input',ENV+'-input'
        wrong = deepcopy(scope)
        wrong['bindings'][a],wrong['bindings'][e] = scope['bindings'][e],scope['bindings'][a]
        self.next_metadata(h,p,wrong,3)
        hidden = deepcopy(scope)
        hidden['auxiliary'] += hidden['bindings'].pop(a)
        self.next_metadata(h,p,hidden,3)
        for patch in (dict(diagnostic=True),dict(draft=True),dict(department='intake'),dict(assets={})):
            altered = deepcopy(p)
            st = next(s for s in altered['stages'] if s['id']==scope['bindings'][a][0])
            st.update(patch)
            self.next_metadata(h,altered,scope,3)

    def test_replay_uses_the_original_entry(self):
        h,spec = self.fixture(F.B,[ART])
        report,args = self.prepare(h,spec)
        F.APP.prepared(*args)
        # Even a correctly pinned prepared report cannot supply tools absent
        # from the independently pinned caller's entry.
        replacement = deepcopy(spec)
        del replacement['factory'][PTI.FIELD]
        entry = F.ref(h,'other-entry.json',replacement)
        changed = F.ref(h,'other-report.json',dict(report,entry_spec_sha256=entry['sha256']))
        with self.assertRaisesRegex(ValueError,'provider tool inputs differ'):
            F.APP.prepared(entry['path'],entry['sha256'],changed['path'],changed['sha256'])
        F.ref(h,ART+'.txt',b'Changed after preparation.')
        with self.assertRaisesRegex(ValueError,'changed exact source bytes'):
            F.APP.prepared(*args)

    def test_chapter_inputs_stay_separate(self):
        spec = dict(source=dict(format='chapter-package'),chapter_scene_source_authority=True,
                    chapter_design_tools={})
        PTI.validate_spec(spec)
        with self.assertRaisesRegex(ValueError,'original typed story'):
            PTI.validate_spec(dict(spec,provider_tool_inputs={ART:{}}))


if __name__=='__main__':
    unittest.main(verbosity=2)
