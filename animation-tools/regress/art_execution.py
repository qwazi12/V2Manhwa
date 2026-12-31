"""Source/capability controls only. No media generation or provider invocation."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
from finish import art_execution as E,art_dispatch as AD
from manifest import Manifest

class Tests(unittest.TestCase):
    def test_code_only_does_not_access_provider_or_manifest(self):
        with patch.object(E.AD,'standing',side_effect=AssertionError('live provider preparation forbidden')),patch.object(E.GUARD,'evaluate',side_effect=AssertionError('guard should not run')):
            q=E.prepare_live(None,'job',[],root=None,project=None,adapter='dry_run',attempt=1,guard={},now_ns=0)
        self.assertEqual(q['code'],'CODE_ONLY');self.assertFalse(q['may_launch']);self.assertFalse(q['provider_invoked'])
    def test_no_enrolled_executor_or_fake_authorization(self):
        for a in (None,{'format':AD.REQUEST,'may_dispatch':True},{'format':E.RULES,'may_launch':True,'provider_invoked':False}):
            q=E.launch(a)
            self.assertEqual(q['code'],'EXECUTOR_NOT_ENROLLED');self.assertFalse(q['provider_invoked'])
    def test_live_prepare_without_current_permission_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);(d/'job.json').write_text('{}');m=Manifest(d/'manifest.json',project='data-only')
            m.register('job','cel-job-set','job.json')
            with patch.object(E.GUARD,'evaluate',side_effect=AssertionError('no live provider without real source')):
                q=E.prepare_live(m,'job',['x'],root=d,project={},adapter='not_enrolled',attempt=1,guard={},now_ns=0,code_only=False)
            self.assertEqual(q['status'],'BLOCKED');self.assertIsNone(q['authorization'])
    def test_exact_guarded_ancestry(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);m=Manifest(d/'manifest.json',project='data-only')
            for n in ('source','guard','job'):(d/(n+'.json')).write_text('{}')
            m.register('source','data','source.json');m.register('guard','report','guard.json',parents=['source'])
            m.register('job','cel-job-set','job.json',parents=['source'],guard_parents=['guard'])
            self.assertEqual(AD.closure(m,'job'),['guard','job','source'])
            before=AD.closure_digest(m,'job')
            (d/'guard.json').write_text('{"changed":true}');m.register('guard','report','guard.json',parents=['source'])
            (d/'guard.json').write_text('{}');m.register('guard','report','guard.json',parents=['source'])
            self.assertNotEqual(before,AD.closure_digest(m,'job'))
            self.assertTrue(AD.identity(m,'job'))
if __name__=='__main__':unittest.main(verbosity=2)
