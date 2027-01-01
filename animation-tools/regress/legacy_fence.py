"""Actual runner load and direct historical entrypoint refusal; no media."""
import sys,json,tempfile,unittest,subprocess,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import render
import run as R
from studio import legacy_fence as F
class Tests(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name);self.pf=self.p/'project.json';self.out=self.p/'out';self.raw=self.p/'source.txt';self.raw.write_text('fixture')
    def spec(self,cmd='motion/worker.py',diag=False):return dict(name='generic fixture',source=dict(origin='original fixture'),stages=[dict(id='source',files=[str(self.raw)],kind='data'),dict(id='work',needs=['source'],diagnostic=diag,run=['{py}',cmd],makes=[dict(id='result',kind='data',path='result.json')])])
    def load(self,p):self.pf.write_text(json.dumps(p));return R.load(self.pf,self.out)[0]
    def test_actual_generic_loads_and_legacy_command_only_diagnostic(self):
        self.load(self.spec());self.load(self.spec('grey3d/scene34.py',True))
        for cmd in sorted(F.LEGACY):
            with self.subTest(cmd=cmd),self.assertRaises(R.Invalid):self.load(self.spec(cmd))
        self.assertFalse(self.out.exists())
    def test_legacy_plan_and_source_ancestor_refused(self):
        p=self.spec();p['plan']='grey3d/shots34.py'
        with self.assertRaises(R.Invalid):self.load(p)
        p=self.spec();p['stages'][0]['files']=[str(ROOT/'plan/chapter34.py')]
        with self.assertRaises(R.Invalid):self.load(p)
    def test_historical_world_and_art_inputs_cannot_feed_ordinary_successor(self):
        # Two historical source/worker paths independently rejected, even when
        # the direct producer is diagnostic. A normal chapter number in an
        # authorized external source filename is not itself a legacy script.
        for path in ('world/ch34-courtyard.json','film/jobs.py'):
            p=self.spec();p['stages'][0]['files']=[str(ROOT/path)]
            with self.subTest(path=path),self.assertRaises(R.Invalid):self.load(p)
        for path in ('world/world_ch34.py','finish/fixture_art.py'):
            p=self.spec(path,True)
            p['stages'].append(dict(id='normal',needs=['work'],run=['{py}','motion/worker.py'],makes=[dict(id='normal-result',kind='data',path='normal.json')]))
            with self.subTest(path=path),self.assertRaises(R.Invalid):self.load(p)
        for chapter in ('34','882'):
            source=self.p/('chapter-'+chapter+'.txt');source.write_text('An original story fixture.')
            p=self.spec();p['stages'][0]['files']=[str(source)];self.load(p)
        self.assertFalse(self.out.exists())
    def test_explicit_historical_module_invocation_refused_without_import(self):
        cases=[(['-m','world.world_ch34'],'.'),(['-mmotion.worker'],'.'),(['-I','-m','jobs'],'film'),(['-mfilm.jobs'],'.')]
        for args,cwd in cases:
            p=self.spec();p['stages'][1].update(run=['{py}',*args],cwd=cwd)
            if args==['-mmotion.worker']:self.load(p)
            else:
                with self.subTest(args=args),self.assertRaises(R.Invalid):self.load(p)
        self.assertFalse(self.out.exists())
    def test_coverage_cli_uses_only_explicit_unrelated_source_records(self):
        for i in ('807_010','011_028'):
            q=dict(panels=[i],script_panels=[i],rows=[dict(id='shot-1',panel=i,sec=1,what='walk')],excluded={},carried={})
            f=self.p/'coverage.json';f.write_text(json.dumps(q))
            cmd=[sys.executable,str(ROOT/'plan/coverage.py'),str(f)]
            r=subprocess.run(cmd,capture_output=True,text=True,check=True)
            self.assertTrue(all(x['verdict']=='PASS' for x in json.loads(r.stdout)))
            q['rows']=[];f.write_text(json.dumps(q));r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,1);self.assertTrue(any(x['rule']=='COV-01' and x['verdict']=='FAIL' for x in json.loads(r.stdout)))
    def test_direct_old_checker_without_flag_does_not_touch_sample(self):
        r=subprocess.run([sys.executable,str(ROOT/'studio/check.py'),'status'],capture_output=True,text=True)
        self.assertEqual(r.returncode,2);self.assertIn('LEGACY ONLY',r.stderr)
if __name__=='__main__':unittest.main()
