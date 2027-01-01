"""Actual runner / manifest / lineage DAG integration, data-only fixture.
No live backend/model/media or release. Serial control runs tiny text Python.
"""
import json,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'studio'))
import run as R, dag_runner_adapter as A, lineage as L
from manifest import Manifest
class Clock:
    def __init__(self):self.t=0.
    def __call__(self):return self.t
    def sleep(self,s):self.t+=s
class Backend:
    def __init__(self,clock,mode='normal',two=2):self.clock=clock;self.mode=mode;self.two=two;self.live={};self.calls=[];self.cancelled=[]
    def start(self,l):
        self.calls.append(l)
        if self.mode=='uncertain':raise RuntimeError('unproven launch state')
        self.live[l.attempt_id]=l
        return l.attempt_id
    def poll(self,h):
        if self.mode=='timeout':return None
        l=self.live.pop(h)
        if l.stage_id=='split':
            (l.output/'one.json').write_text('{"value":1}')
            (l.output/'two.json').write_text('{"value":'+str(self.two)+'}')
        else:
            assert not (l.view/'two.json').exists(),'unselected sibling leaked into private view'
            assert set(json.loads(l.input_file.read_text()))=={'one'},'direct input snapshot not exact'
            (l.output/'joined.json').write_text((l.view/'one.json').read_text())
        return A.Exit(0,True)
    def cancel(self,h):self.live.pop(h);self.cancelled.append(h);return A.Exit(-1,True)
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)
        self.project=self.d/'project.json';self.out=self.d/'dag'
        self.p=dict(name='fixture',source=dict(origin='fixture'),stages=[
            dict(id='split',diagnostic=True,retries=0,timeout=5,run=['{py}','-c',
                'import pathlib,sys; p=pathlib.Path(sys.argv[1]); (p/"one.json").write_text(\'{"value":1}\'); (p/"two.json").write_text(\'{"value":2}\')','{stage}'],
                makes=[dict(id='one',path='one.json',kind='data'),dict(id='two',path='two.json',kind='data')]),
            dict(id='join',diagnostic=True,retries=0,timeout=5,needs=['split'],inputs=['one'],run=['{py}','-c',
                'import pathlib,sys; pathlib.Path(sys.argv[2]).write_text(pathlib.Path(sys.argv[1]).read_text())','{out}/one.json','{stage}/joined.json'],
                makes=[dict(id='joined',path='joined.json',kind='data')])])
        self.write()
    def write(self):self.project.write_text(json.dumps(self.p))
    def dag(self,mode='normal',budget=60,two=2):
        c=Clock();b=Backend(c,mode,two);r,code=R.run(self.project,self.out,quiet=True,dag=R.DagFixture(b,c,c.sleep,budget));return r,code,b
    def test_equivalence_selected_manifest_and_cache(self):
        serial=self.d/'serial';a,c=R.run(self.project,serial,quiet=True)
        self.assertEqual([x['state'] for x in a['stages']],['RAN','RAN'],a)
        r,c,b=self.dag()
        self.assertEqual([x['state'] for x in r['stages']],['RAN','RAN'],r)
        self.assertTrue(r['release']['blocked']);self.assertEqual(len(b.calls),2)
        ms=Manifest(serial/'manifest.json','fixture');md=Manifest(self.out/'manifest.json','fixture')
        for i in ('one','two','joined'):
            self.assertEqual(ms.file(i).read_bytes(),md.file(i).read_bytes())
            self.assertEqual(ms.d['artifacts'][i]['fp'],md.d['artifacts'][i]['fp'])
            self.assertTrue(md.d['artifacts'][i]['draft'])
        self.assertEqual([x['id'] for x in md.d['artifacts']['joined']['parents']],['one'])
        self.assertEqual([x['id'] for x in md.d['artifacts']['joined']['guard_parents']],['two'])
        self.assertEqual(ms.d['artifacts']['joined']['guard_parents'],md.d['artifacts']['joined']['guard_parents'])
        self.assertEqual(md._upstream('joined'),{'one'});self.assertEqual(md._all_upstream('joined'),{'one','two'})
        receipt=json.loads((md.file('joined').parent/L.RECEIPT).read_text())
        self.assertEqual([x['id'] for x in receipt['guards']],['two'])
        self.assertFalse(any(x['verdict']=='FAIL' for x in L.check(self.project,self.out)))
        rr,cc,bb=self.dag()
        self.assertEqual([x['state'] for x in rr['stages']],['CURRENT','CURRENT'],rr)
        self.assertEqual(bb.calls,[])
    def test_guard_mutate_revert_versions_in_serial_and_dag(self):
        import obligations as O
        original=self.p['stages'][0]['run'][2]
        for mode,out in (('serial',self.d/'serial'),('diag',self.out)):
            old=None
            for value in (2,3,2):
                self.p['stages'][0]['run'][2]=original.replace('{"value":2}','{"value":'+str(value)+'}');self.write()
                if mode=='serial':r,c=R.run(self.project,out,quiet=True)
                else:r,c,_=self.dag(two=value)
                self.assertEqual(r['stages'][1]['state'],'RAN',r)
                m=Manifest(out/'manifest.json','fixture');rec=m.d['artifacts']['joined'];g=m.d['artifacts']['two']
                self.assertEqual(rec['guard_parents'][0]['version'],g['version'])
                self.assertEqual(m.file('joined').read_text(),'{"value":1}')
                if old:
                    self.assertGreater(rec['version'],old['version']);self.assertNotEqual(rec['fp'],old['fp'])
                self.assertFalse(O.files_now(m)['joined']['stale'])
                self.assertNotIn('two',O.files_now(m)['joined']['made_from'])
                old=rec
            self.assertEqual(old['version'],3)
            self.assertEqual(m.d['artifacts']['two']['version'],3)
    def test_runner_playback_predicate_exact_signature_result(self):
        # Signature API returns empty reason when valid; test no media decode
        # or actual release. Prefix only data fixture, not playable movie.
        from types import SimpleNamespace
        p=self.d/'prefix.mov';p.write_bytes(b'\x00\x00\x00\x10ftypqt  \x00\x00\x00\x00')
        fake=SimpleNamespace(d={'artifacts':{'final':{'kind':'film','draft':False}}},
                             file=lambda i:p,verdict=lambda *a:dict(verdict='PASS',evidence=[]),
                             _signed=lambda *a,**k:'')
        self.assertIsNone(R.release_registered(fake,'final',R.PL.POLICY,self.d/'destination.mov'))
        fake._signed=lambda *a,**k:'unsigned'
        self.assertIsNotNone(R.release_registered(fake,'final',R.PL.POLICY,self.d/'destination.mov'))
    def test_guard_receipt_stale_and_forgery(self):
        r,c,b=self.dag();m=Manifest(self.out/'manifest.json','fixture')
        original=m.d['artifacts']['two'];tmp=self.d/'alternate.json';tmp.write_text('{"value":9}')
        m.register('two','data',os.path.relpath(tmp,self.out),parents=[],draft=True)
        m.register('two','data',original['path'],parents=[],draft=True)
        import obligations as O
        self.assertTrue(O.files_now(m)['joined']['stale'])
        self.assertIn('joined',L.moved(m))
        self.assertEqual(m._upstream('joined'),{'one'})
        self.assertIn('two',m._all_upstream('joined'))
        receipt=m.file('joined').parent/L.RECEIPT;d=json.loads(receipt.read_text())
        self.assertEqual([q['id'] for q in d['guards']],['two'])
        old_hash=R.sha(receipt);d.pop('guards');receipt.chmod(0o644)
        receipt.write_text(json.dumps(d));receipt.chmod(0o444)
        m.d['artifacts']['joined']['note']=m.d['artifacts']['joined']['note'].replace(old_hash,R.sha(receipt))
        verdict,why=L.broken(m,'joined',self.p['stages'][1])
        self.assertEqual(verdict,'broken');self.assertIn('different guard inputs',why)
    def test_legacy_all_siblings_and_unrelated_selection(self):
        self.p['stages'][1].pop('inputs');self.write()
        _,_,_,need,_=L.required(self.project,self.out)
        self.assertEqual(need['joined']['inputs'],{'one','two'})
        self.p['stages'][1]['inputs']=['unrelated'];self.write()
        r,c=R.run(self.project,self.out,quiet=True)
        self.assertEqual(c,2);self.assertFalse(self.out.exists())
    def test_selected_production_refused_before_execution(self):
        self.p['stages'][1]['diagnostic']=False;self.write()
        r,c=R.run(self.project,self.out,quiet=True)
        self.assertEqual(c,2);self.assertFalse(self.out.exists())
        self.assertTrue(any('diagnostic only' in x for x in r['invalid']))
    def test_omitted_command_read_blocked(self):
        self.p['stages'][1]['inputs']=['two'];self.write()
        r,c=R.run(self.project,self.out,quiet=True)
        self.assertEqual(r['stages'][1]['state'],'BLOCKED')
        self.assertFalse((self.out/'joined.json').exists())
    def test_two_independent_workers_share_exact_data_without_cross_view(self):
        # Actual ordinary runner/manifest publication and concurrent scheduler
        # bookkeeping with a simulated no-process data backend, not live DAG.
        class Parallel(Backend):
            def __init__(self,clock):super().__init__(clock);self.peak=0
            def start(self,l):
                h=super().start(l);self.peak=max(self.peak,len(self.live));return h
            def poll(self,h):
                l=self.live.pop(h)
                if l.stage_id in ('a','b'):
                    assert not any(l.view.iterdir()),'independent stage saw another branch'
                    (l.output/(l.stage_id+'.json')).write_text(json.dumps({'value':1 if l.stage_id=='a' else 2}))
                    if l.stage_id=='a':(l.output/'hidden.json').write_text(json.dumps({'value':9}))
                else:
                    assert set(json.loads(l.input_file.read_text()))=={'a','b'}
                    assert (l.view/'a.json').is_file() and (l.view/'b.json').is_file() and not (l.view/'hidden.json').exists()
                    (l.output/'joined.json').write_text((l.view/'a.json').read_text())
                return A.Exit(0,True)
        def st(id,value):
            return dict(id=id,diagnostic=True,retries=0,timeout=5,run=['{py}','-c',
                'import pathlib,sys; pathlib.Path(sys.argv[1]).write_text(sys.argv[2])','{stage}/'+id+'.json',json.dumps({'value':value})],makes=[dict(id=id,kind='data',path=id+'.json')])
        self.p['stages']=[st('a',1),st('b',2),dict(id='join',diagnostic=True,retries=0,timeout=5,needs=['a','b'],inputs=['a','b'],run=['{py}','-c','import pathlib,sys; pathlib.Path(sys.argv[2]).write_text(pathlib.Path(sys.argv[1]).read_text())','{out}/a.json','{stage}/joined.json'],makes=[dict(id='joined',path='joined.json',kind='data')])]
        self.p['stages'][0]['makes'].append(dict(id='hidden',kind='data',path='hidden.json'))
        self.write();c=Clock();b=Parallel(c)
        rep,code=R.run(self.project,self.out,quiet=True,dag=R.DagFixture(b,c,c.sleep,60,workers=2))
        self.assertEqual([r['state'] for r in rep['stages']],['RAN','RAN','RAN'],rep);self.assertEqual(b.peak,2)
        m=Manifest(self.out/'manifest.json','fixture');self.assertEqual(m.file('joined').read_text(),json.dumps({'value':1}))
        self.assertEqual([r['id'] for r in m.d['artifacts']['joined']['parents']],['a','b']);self.assertEqual([r['id'] for r in m.d['artifacts']['joined']['guard_parents']],['hidden'])
        self.assertTrue(rep['release']['blocked']);self.assertTrue(all(m.d['artifacts'][i]['draft'] for i in ('a','b','hidden','joined')))
        self.assertFalse(any(x['verdict']=='FAIL' for x in L.check(self.project,self.out)))
        c=Clock();b=Parallel(c);r,_=R.run(self.project,self.d/'too-many',quiet=True,dag=R.DagFixture(b,c,c.sleep,60,workers=7))
        self.assertTrue(r['release']['blocked']);self.assertFalse(b.calls)
    def test_real_dag_unavailable_and_fixture_release_refused_before_dispatch(self):
        r,c=R.run(self.project,self.out,quiet=True,dag=True)
        self.assertEqual(c,3);self.assertFalse(self.out.exists())
        clock=Clock();b=Backend(clock);r,c=R.run(self.project,self.out,quiet=True,release=('joined',self.d/'done.mp4'),dag=R.DagFixture(b,clock,clock.sleep))
        self.assertEqual(c,3);self.assertFalse(b.calls);self.assertFalse(self.out.exists())
    def test_uncertain_launch_retains_staging_and_blocks_next_run(self):
        r,c,b=self.dag('uncertain')
        self.assertTrue(r['release']['blocked']);self.assertTrue(any(x['code']=='DAG UNCERTAIN' for x in r['release']['problems']))
        markers=list((self.out/'.staging').glob('*/dag-unreconciled'));self.assertEqual(len(markers),1)
        r2,c2=R.run(self.project,self.out,quiet=True)
        self.assertEqual(c2,3);self.assertTrue(markers[0].exists())
    def test_timeout_no_late_publication(self):
        r,c,b=self.dag('timeout',budget=.1)
        self.assertTrue(b.cancelled);self.assertFalse(b.live)
        self.assertNotIn('one',r['files']);self.assertNotIn('joined',r['files'])
        self.assertFalse(any((self.out/'.staging').glob('*/dag-unreconciled')))
if __name__=='__main__':unittest.main()
