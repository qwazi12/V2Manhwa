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
    def __init__(self,clock,mode='normal'):self.clock=clock;self.mode=mode;self.live={};self.calls=[];self.cancelled=[]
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
            (l.output/'two.json').write_text('{"value":2}')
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
    def dag(self,mode='normal',budget=60):
        c=Clock();b=Backend(c,mode);r,code=R.run(self.project,self.out,quiet=True,dag=R.DagFixture(b,c,c.sleep,budget));return r,code,b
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
        self.assertFalse(any(x['verdict']=='FAIL' for x in L.check(self.project,self.out)))
        rr,cc,bb=self.dag()
        self.assertEqual([x['state'] for x in rr['stages']],['CURRENT','CURRENT'],rr)
        self.assertEqual(bb.calls,[])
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
