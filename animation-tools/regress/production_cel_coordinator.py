"""Actual runner declaration/blocked metadata lane; no art or provider."""
import sys,json,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import render
import run as R
from finish import production_cel_worker as W
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name);self.src=self.p/'source.json';self.src.write_text('{}');self.pf=self.p/'project.json';self.out=self.p/'out'
        self.stage=dict(id='cel-jobs',department='drawing',needs=['source'],run=['{py}','finish/production_cel_worker.py','jobs'],makes=[dict(id='jobs',kind='production-cel-job-set',path=W.JOBS_FILE)],retries=0)
        self.spec=dict(name='metadata coordinator',fps=[24],source=dict(origin='original fixture'),stages=[dict(id='source',files=[str(self.src)],kind='data'),self.stage])
    def load(self,x=None):self.pf.write_text(json.dumps(x or self.spec));return R.load(self.pf,self.out)[0]
    def test_exact_fixed_metadata_worker_loads(self):
        self.assertEqual(R.coordinator_mode(self.load()['stages'][1]),'jobs');self.assertFalse(self.out.exists())
    def test_wrong_command_output_or_draft_refused(self):
        for f in ('args','wrong-path','wrong-kind','draft','cwd','mode'):
            d=copy.deepcopy(self.spec);s=d['stages'][1]
            if f=='args':s['run'].append('unapproved')
            elif f=='wrong-path':s['makes'][0]['path']='other.json'
            elif f=='wrong-kind':s['makes'][0]['kind']='data'
            elif f=='draft':s['diagnostic']=True
            elif f=='cwd':s['cwd']='finish'
            else:s['run'][2]='render'
            with self.subTest(f=f),self.assertRaises(R.Invalid):self.load(d)
    def test_actual_runner_refuses_missing_approved_inputs_and_never_publishes(self):
        self.load();report,code=R.run(self.pf,self.out,quiet=True)
        row=next(r for r in report['stages'] if r['stage']=='cel-jobs');self.assertIn(row['state'],('FAILED','BLOCKED'));self.assertFalse((self.out/W.JOBS_FILE).exists());self.assertTrue(report['release']['blocked'])
    def test_coordinator_fixed_invocation_uses_selected_guard_roles(self):
        m=object();p={'name':'data-only'};out=self.p/'staging'
        with patch.object(W,'run_jobs',return_value={'fixture_only':True}) as fake:
            self.assertEqual(R.coordinator_call('jobs',m,p,['selected'],['guard'],out),{'fixture_only':True});fake.assert_called_once_with(m,R.ROOT if hasattr(R,'ROOT') else R.R,p,['selected'],['guard'],out,code_only=False)
        with self.assertRaises(ValueError):R.coordinator_call('arbitrary',m,p,[],[],out)
if __name__=='__main__':unittest.main()
