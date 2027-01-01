"""Mock-only independent reader launcher regressions. No model/provider/network."""
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

R=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R/'plan'))
import reader_launch as L


MOCK=r"""
import json,sys,time
name,mode,prefix=sys.argv[1:]
q=json.load(sys.stdin)
if mode=='timeout':time.sleep(10)
if mode=='exit':sys.exit(9)
if mode=='malformed':print('not JSON');sys.exit(0)
if mode=='duplicate':print('{"format":1,"format":2}');sys.exit(0)
unit=q['units'][0]; words=unit['text'].rstrip('.').split()
verb={'sits':'sit','walks':'walk'}.get(words[-1],'stand')
entity=prefix+'entity'; event=prefix+'event'
records=[dict(id=entity,type='entity',unit=unit['id'],quote=' '.join(words[:-1]),what='person',name=words[1].lower()),
         dict(id=event,type='event',unit=unit['id'],quote=words[-1],verb=verb,actor=entity)]
if mode=='ambiguous':
 records.append(dict(id=prefix+'unknown',type='unresolved',unit=unit['id'],quote=words[-1],reason='unsupported',why='synthetic unresolved action'))
if mode=='wrong_source':q['source_sha256']='0'*64
if mode=='wrong_reader':name='wrong'
if mode=='live_claim':recorded='live'
else:recorded='fixture'
out=dict(format='story-reading-1',reader=name,kind='model',recorded_as=recorded,made_at='1970-01-01T00:00:00Z',source_sha256=q['source_sha256'],records=records)
print(json.dumps(out))
"""


class Controls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name).resolve()
        self.mock=self.root/'mock-reader.py';self.mock.write_text(MOCK)
        self.exe=Path(sys.executable).resolve()
        self.source=b'A cook sits.'
    def tearDown(self):self.temp.cleanup()
    def conf(self,modes=('ok','ok'),attempts=1,prefixes=('alpha','beta'),mode='mock'):
        pins={str(self.exe):L.sha(self.exe.read_bytes()),str(self.mock):L.sha(self.mock.read_bytes())}
        return dict(format='reader-command-pair-1',version=1,mode=mode,readers=[
            dict(name='Reader '+str(i),argv=[str(self.exe),'-I','-B',str(self.mock),'Reader '+str(i),m,p],
                 files=pins,timeout_seconds=1 if m=='timeout' else 10,attempts=attempts)
            for i,(m,p) in enumerate(zip(modes,prefixes),1)])
    def launch(self,conf=None,source=None,job='job',**kw):
        q=L.canon(conf or self.conf());s=self.source if source is None else source
        return L.launch(s,L.sha(s),q,L.sha(q),self.root,job,**kw)
    def test_01_two_unrelated_stories_register_before_open(self):
        for i,source in enumerate((b'A cook sits.',b'A sailor walks.')):
            with self.subTest(source=source):
                status,path=self.launch(source=source,job='job'+str(i))
                self.assertEqual(status['status'],'NEEDS REVIEW',status)
                self.assertTrue(status['production_blocking'])
                reg=json.loads((path/'register.json').read_bytes())
                self.assertEqual([x['did'] for x in reg['entries']],['registered','registered','opened','opened'])
                self.assertEqual(reg['source_sha256'],L.sha(source))
                for i in (1,2):
                    b=(path/f'reading-{i}.json').read_bytes()
                    self.assertEqual(L.sha(b),reg['entries'][i-1]['file_sha256'])
                self.assertEqual(len(json.loads((path/'comparison.json').read_bytes())['disagreements']),0)
                self.assertEqual((path/'source.txt').read_bytes(),source)
                self.assertEqual(status['register_sha256'],L.sha((path/'register.json').read_bytes()))
    def test_02_exhausted_failure_publishes_only_status_not_partial_reading(self):
        status,path=self.launch(self.conf(modes=('ok','malformed'),attempts=2))
        self.assertEqual(status['status'],'BLOCKED')
        self.assertEqual(sorted(x.name for x in path.iterdir()),['status.json'])
        self.assertEqual([x['status'] for x in status['attempts']],['REGISTERABLE','BLOCKED','BLOCKED'])
        self.assertNotIn('registered_reading_sha256',status)
    def test_03_retry_timeout_exit_and_bounded_failure(self):
        status,path=self.launch(self.conf(modes=('timeout','exit'),attempts=2))
        self.assertEqual(status['status'],'BLOCKED')
        self.assertEqual(len(status['attempts']),4)
        self.assertTrue(all(x['status']=='BLOCKED' for x in status['attempts']))
        self.assertIn('reader timed out',[x['reason'] for x in status['attempts']])
        self.assertEqual([x.name for x in path.iterdir()],['status.json'])
    def test_04_live_config_without_owner_verifier_invokes_nothing(self):
        status,path=self.launch(self.conf(mode='live'))
        self.assertEqual(status['status'],'BLOCKED')
        self.assertEqual(status['attempts'],[])
        self.assertIn('no command invoked',status['reason'])
        self.assertEqual([x.name for x in path.iterdir()],['status.json'])
        status,_=self.launch(self.conf(mode='live'),job='deny',authorize_live=lambda scope:False)
        self.assertEqual(status['attempts'],[])
        calls=[]
        def fake(scope):calls.append(scope);return True
        status,_=self.launch(self.conf(mode='live'),job='fake-approval',authorize_live=fake)
        self.assertEqual(status['status'],'BLOCKED');self.assertFalse(status['attempts']);self.assertFalse(calls)
    def test_05_stale_source_config_command_pin_and_duplicate_identity(self):
        conf=self.conf();q=L.canon(conf)
        with self.assertRaises(L.LaunchError):
            L.launch(self.source,'0'*64,q,L.sha(q),self.root,'bad')
        with self.assertRaises(L.LaunchError):
            L.launch(self.source,L.sha(self.source),q,'0'*64,self.root,'bad')
        conf['readers'][1]['name']=conf['readers'][0]['name']
        with self.assertRaises(L.LaunchError):self.launch(conf)
        conf=self.conf();self.mock.write_text(MOCK+'\n# changed')
        with self.assertRaises(L.LaunchError):self.launch(conf)
        self.assertFalse((self.root/'job').exists())
    def test_06_wrong_source_identity_duplicate_key_and_live_mock_claim_fail(self):
        for n,mode in enumerate(('wrong_source','wrong_reader','duplicate','live_claim')):
            with self.subTest(mode=mode):
                s,path=self.launch(self.conf(modes=('ok',mode)),job='bad'+str(n))
                self.assertEqual(s['status'],'BLOCKED')
                self.assertEqual([x.name for x in path.iterdir()],['status.json'])
    def test_07_copy_pair_rejected_before_response_exposure(self):
        s,path=self.launch(self.conf(prefixes=('same','same')))
        self.assertEqual(s['status'],'BLOCKED',s)
        self.assertEqual([x.name for x in path.iterdir()],['status.json'])
    def test_08_unresolved_is_explicit_and_still_production_blocked(self):
        s,path=self.launch(self.conf(modes=('ambiguous','ambiguous')))
        self.assertEqual(s['status'],'BLOCKED')
        self.assertTrue(s['production_blocking'])
        self.assertGreater(s['unresolved'],0)
        self.assertTrue((path/'comparison.json').is_file())
    def test_09_atomic_no_overwrite_and_existing_lock(self):
        s,path=self.launch()
        before=(path/'status.json').read_bytes()
        with self.assertRaises(L.LaunchError):self.launch()
        self.assertEqual((path/'status.json').read_bytes(),before)
        (self.root/'.locked.lock').mkdir()
        with self.assertRaises(L.LaunchError):self.launch(job='locked')
        self.assertFalse((self.root/'locked').exists())
    def test_10_cli_refuses_live_and_returns_review_for_mock(self):
        source=self.root/'story.txt';source.write_bytes(self.source)
        config=self.root/'config.json';config.write_bytes(L.canon(self.conf()))
        cmd=[sys.executable,str(R/'plan/reader_launch.py'),'--source',str(source),'--source-sha256',L.sha(source.read_bytes()),'--config',str(config),'--config-sha256',L.sha(config.read_bytes()),'--output-root',str(self.root),'--job-id','cli']
        proc=subprocess.run(cmd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        self.assertEqual(proc.returncode,3,proc.stderr.decode())
        self.assertEqual(json.loads(proc.stdout)['status'],'NEEDS REVIEW')
        config.write_bytes(L.canon(self.conf(mode='live')))
        cmd[cmd.index('--config-sha256')+1]=L.sha(config.read_bytes());cmd[-1]='cli-live'
        proc=subprocess.run(cmd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        self.assertEqual(proc.returncode,1)
        self.assertEqual(json.loads(proc.stdout)['attempts'],[])


if __name__=='__main__':unittest.main(verbosity=2)
