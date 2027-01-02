"""Round-trip the public one-scene setup scope using disposable unsigned JSON.

The Manager journal is deliberately absent. No worker, verdict, approval,
reservation or retake is issued.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_story_advance as public

F,PC = public.F,public.T.PC


class Tests(unittest.TestCase):
    def test_composed_scope_reaches_only_the_existing_manager_boundary(self):
        home,spec = public.fixture(self)
        entry = F.ref(home,'original-entry.json',spec)
        def command(*args):
            return public.Tests.command(self,entry,*args)

        first = command()
        setup,report = first['project'],first['report']
        scope = first['setup_scope']
        encoded = PC.canon(scope)
        self.assertEqual(first['setup_scope_sha256'],PC.sha(encoded))
        self.assertEqual(scope['project_sha256'],setup['sha256'])
        self.assertEqual(scope['source_sha256'],spec['source']['ref']['sha256'])
        self.assertNotIn('local_plans',scope)
        self.assertNotIn(str(home).encode(),encoded)
        stages = [s['id'] for s in F.load(setup)['stages']]
        bound = [sid for group in scope['bindings'].values() for sid in group]
        self.assertCountEqual(bound+scope['auxiliary'],stages)
        original = F.load(report)['outputs']['production-scope.json']
        self.assertNotEqual(F.load(original)['project_sha256'],setup['sha256'])

        target = home/'coordination'
        target.mkdir()
        args = ['--report-sha256',report['sha256'],'--project',setup['path'],
                '--project-sha256',setup['sha256'],'--out',str(target)]
        resumed = command(*args)
        for key in ('project','report','setup_scope','setup_scope_sha256'):
            self.assertEqual(resumed[key],first[key])
        frozen = F.ref(home,'composed-scope.json',encoded)
        config = F.ref(home,'unused-config.json',dict(format='test-only-no-manager'))
        self.assertEqual(frozen['sha256'],first['setup_scope_sha256'])
        def request(ref):
            params = dict(scope=ref['path'],scope_sha256=ref['sha256'],
                          config=config['path'],config_sha256=config['sha256'],
                          head='1'*64,stage=scope['bindings']['plan'][0])
            q = F.ref(home,'retake-request.json',params)
            return ['--retake-request',q['path'],'--retake-request-sha256',q['sha256']]

        valid = request(frozen)
        held = command(*args,*valid)
        self.assertIn('existing exact project Manager journal',held['reason'])
        self.assertNotIn('retake',held)
        self.assertNotIn('continuation',held)
        self.assertIn('saved report',command(*args[2:],*valid)['reason'])
        self.assertIn('pin mismatch',command(args[0],'0'*64,*args[2:],*valid)['reason'])
        self.assertIn('pin mismatch',command(*args[:5],'0'*64,*args[6:],*valid)['reason'])

        changed = deepcopy(scope)
        changed['bindings']['plan'] = changed['bindings']['source']
        rewritten = F.ref(home,'changed-scope.json',changed)
        for ref in (original,rewritten):
            with self.subTest(pin=ref['sha256']):
                rejected = command(*args,*request(ref))
                self.assertIn('Current setup scope',rejected['reason'])
                self.assertNotIn('retake',rejected)
        stale = dict(frozen,path=rewritten['path'])
        self.assertIn('pin mismatch',command(*args,*request(stale))['reason'])
        self.assertEqual(list(target.iterdir()),[])
        for ref in (entry,report,setup,original,frozen):
            self.assertEqual(PC.sha(Path(ref['path']).read_bytes()),ref['sha256'])


if __name__=='__main__':
    unittest.main()
