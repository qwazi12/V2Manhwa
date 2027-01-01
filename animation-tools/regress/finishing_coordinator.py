"""Actual finishing declarations and code-only refusal, no codecs or media."""
import sys,tempfile,json,copy,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import render,film
import run as R,lineage as L
from render import candidate_coordinator as C
from film import mux_coordinator as M
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name).resolve();self.pf=self.p/'project.json';self.out=self.p/'out'
        for n in ('selected','guard'):(self.p/(n+'.json')).write_text('{}')
    def make(self,mode):
        if mode=='design-jobs':path=R.DESIGN_JOB_WORKER;decl=dict(id='out',kind='design-job-set',path='design-jobs.json')
        elif mode=='candidate':path=R.CANDIDATE_WORKER;decl=dict(id='out',kind='bloodshot-render-candidate',path='candidate/render-candidate.json')
        elif mode=='intent':path=R.MUX_WORKER;decl=dict(id='out',kind='final-mux-intent',path='mux-intents/48/final-mux-intent.json',fps=48)
        else:path=R.MUX_WORKER;decl=dict(id='out',kind='film',path='masters/48/master.mov',fps=48)
        return dict(name='finishing fixture',source=dict(origin='original fixture'),fps=[24,48,60],stages=[dict(id=n,kind='data',files=[str(self.p/(n+'.json'))]) for n in ('selected','guard')]+[dict(id='finish',needs=['selected','guard'],inputs=['src:selected.json'],guard_inputs=['src:guard.json'],run=['{py}',path,mode],makes=[decl],department='finishing',retries=0)])
    def load(self,p):self.pf.write_text(json.dumps(p));return R.load(self.pf,self.out)[0]
    def test_exact_candidate_and_multirate_intent_master_declarations(self):
        for mode in ('design-jobs','candidate','intent','master'):
            p=self.load(self.make(mode));self.assertEqual(R.coordinator_mode(p['stages'][-1]),mode)
    def test_guard_only_omission_must_be_exact(self):
        for fault in ('missing','extra','duplicate','overlap'):
            p=self.make('master');s=p['stages'][-1]
            if fault=='missing':s.pop('guard_inputs')
            elif fault=='extra':s['guard_inputs'].append('src:foreign')
            elif fault=='duplicate':s['guard_inputs'].append('src:guard.json')
            else:s['guard_inputs']=['src:selected.json']
            with self.subTest(fault=fault),self.assertRaises(R.Invalid):self.load(p)
    def test_actual_default_run_cannot_invoke_candidate_or_master(self):
        for mode in ('candidate','master'):
            self.out=self.p/('out-'+mode);self.load(self.make(mode))
            with patch.object(C,'staged_candidate',side_effect=AssertionError('forbidden')),patch.object(M,'run_master',side_effect=AssertionError('forbidden')):
                report,code=R.run(self.pf,self.out,quiet=True)
            f=next(x for x in report['stages'] if x['stage']=='finish');self.assertEqual(f['state'],'BLOCKED');self.assertIn('code-only',f['why'][0]);self.assertTrue(report['release']['blocked']);self.assertFalse(any(self.out.rglob('*.mov')))
    def test_actual_design_mode_missing_authority_stays_blocked(self):
        p=self.load(self.make('design-jobs'))
        self.assertEqual(R.coordinator_mode(p['stages'][-1]),'design-jobs')
        _,_,_,need,_=L.required(self.pf,self.out)
        self.assertIn('src:guard.json',need['out']['guards'])
        self.assertTrue(any(i.endswith('assets/design_job_worker.py') for i in need['out']['guards']))
        report,code=R.run(self.pf,self.out,quiet=True)
        f=next(x for x in report['stages'] if x['stage']=='finish')
        self.assertIn(f['state'],('FAILED','BLOCKED','FAIL'))
        self.assertFalse(any(self.out.rglob('design-jobs.json')))
        self.assertTrue(report['release']['blocked'])
        malformed=self.make('design-jobs');malformed['stages'][-1]['makes'][0]['path']='sub/design-jobs.json'
        with self.assertRaises(R.Invalid):self.load(malformed)
    def test_actual_lineage_retains_code_and_entire_guard_stage(self):
        self.load(self.make('master'));_,_,_,need,_=L.required(self.pf,self.out);r=need['out'];self.assertEqual(r['inputs'],{'src:selected.json'});self.assertIn('src:guard.json',r['guards']);self.assertTrue(any(i.endswith('film/mux_coordinator.py') for i in r['guards']))
if __name__=='__main__':unittest.main()
