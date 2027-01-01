"""Actual unified studio prepare and source-only run, no new media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import studio_app as A,chapter_project_entry as E,project_factory as F
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name).resolve();self.story=self.p/'story.txt';self.story.write_text('A clerk waits.');self.spec=self.p/'entry.json';self.spec.write_bytes(F.canon(dict(format=E.FORMAT,name='original-entry',mode='typed-text',source={'ref':{'path':str(self.story),'sha256':A.sha(self.story.read_bytes())}},seconds='natural',factory={'fps':[24,48,60]})));self.h=A.sha(self.spec.read_bytes());self.report=E.entry(self.spec.read_bytes(),self.h,self.p);self.rp=self.p/'original-entry-entry-report.json';self.rh=A.sha(self.rp.read_bytes())
    def test_prepare_then_actual_data_run_not_production(self):
        r,p,c=A.prepared(self.spec,self.h,self.rp,self.rh);self.assertTrue(c['production_blocking']);self.assertTrue(A.verify_data_graph(p));out=self.p/'data-out';v=A.run_data(self.spec,self.h,self.rp,self.rh,out);self.assertFalse(v['production_ready']);self.assertTrue(v['release']['blocked']);self.assertFalse(any(x.suffix in ('.mp4','.wav','.png') for x in out.rglob('*')))
        g=out/'gate-report.json';s=A.status(g,A.sha(g.read_bytes()));self.assertFalse(s['production_ready'])
    def test_changed_source_refused(self):
        self.story.write_text('A clerk runs.')
        with self.assertRaises(A.Held):A.prepared(self.spec,self.h,self.rp,self.rh)
    def test_exact_metadata_coordinator_only(self):
        def stage(mode,kind,cmd='finish/sound_coordinator.py',path=None,diagnostic=False):
            paths={'sound-master':'sound/master/sound-master.json','design-jobs':'design-jobs.json','original-source':'original-source-record.json'}
            return dict(stages=[dict(id='meta',run=['{py}',cmd,mode],diagnostic=diagnostic,inputs=['source'],makes=[dict(id='artifact',kind=kind,path=path or paths.get(mode,'out.json'))])])
        self.assertTrue(A.verify_data_graph(stage('sound-master','sound-master')))
        self.assertTrue(A.verify_data_graph(stage('design-jobs','design-job-set','assets/design_job_worker.py')))
        self.assertTrue(A.verify_data_graph(stage('original-source','original-story-source-record','series/original_source_record.py')))
        self.assertTrue(A.verify_data_graph(stage('plan','local-sfx-mix-plan','finish/local_sfx_mix.py',path='sound/local-mix-plan/local-sfx-mix-plan.json')))
        self.assertTrue(A.verify_data_graph(stage('performance-exposure','performance-exposure','finish/performance_record.py',path='performance-exposure.json',diagnostic=True)))
        self.assertTrue(A.verify_data_graph(stage('performance-work-orders','performance-native-work-orders','finish/performance_record.py',path='performance-work-orders.json',diagnostic=True)))
        self.assertTrue(A.verify_data_graph(stage('local-master','local-sfx-master','finish/local_sfx_package.py',path='sound/local-master/local-sfx-master.json')))
        for mode,kind,path in (('narration-set','narration','narration-set.json'),('reviewed-narration-timing','reviewed-narration-timing','reviewed-narration-timing.json'),('reviewed-narration-plan','plan-2','reviewed-narration-plan.json')):
            self.assertTrue(A.verify_data_graph(stage(mode,kind,'narration/reviewed_coordinator.py',path=path)))
            with self.assertRaises(A.Held):A.verify_data_graph(stage(mode,kind,'narration/reviewed_coordinator.py',path=path,diagnostic=True))
        for d in (stage('sound-stems','sound-worker-pcm'),stage('performance-exposure','performance-exposure','finish/performance_record.py',path='performance-exposure.json'),stage('local-stems','local-sfx-stem-pcm','finish/local_sfx_package.py'),stage('sound-master','sound-worker-pcm'),stage('design-art-jobs','design-art-raw','assets/design_dispatch.py'),stage('original-source','original-story-source-record','series/original_source_record.py',diagnostic=True),stage('design-jobs','design-job-set','assets/design_job_worker.py',path='wrong.json')):
            with self.assertRaises(A.Held):A.verify_data_graph(d)
    def test_current_diagnostic_source_and_mouth_metadata_requires_exact_mode(self):
        from studio import run as R
        def fixture(command,mode,kind,path,inputs):
            return {'stages':[dict(id='typed',run=['{py}',command,mode],diagnostic=True,inputs=inputs,makes=[dict(id='artifact',kind=kind,path=path)])]}
        inputs=['p','i','n','t','b']
        a=fixture(R.NARRATOR_BODY_WORKER,'build','narrator-disposition','narrator-disposition.json',inputs)
        self.assertTrue(A.verify_data_graph(a))
        b=fixture(R.PERFORMANCE_WORKER,'speech-mouth-work','speech-mouth-work','speech-mouth-work.json',['p'])
        # exact kind/path declared by the worker, not guessed by the app
        from finish import performance_record as PR
        k,path=PR.MODES['speech-mouth-work'];b['stages'][0]['makes'][0].update(kind=k,path=path)
        self.assertTrue(A.verify_data_graph(b))
        from finish import sound_procurement as SP
        d=fixture(R.SOUND_WORKER,'sound-procurement',SP.KIND,SP.PATH,['sound-plan'])
        self.assertTrue(A.verify_data_graph(d))
        for d in (a,b,d):
            d['stages'][0]['diagnostic']=False
            with self.assertRaises(A.Held):A.verify_data_graph(d)
    def composed(self,mode='design-jobs'):
        from studio import department_graph as D
        request=self.p/'requests.json';composed=self.p/'composed.json'
        req=dict(id='extra-design',mode=mode,needs=['src-story'],inputs=['src:story.txt'],params={'output_id':'extra-design'})
        if mode=='master':req['params']['fps']=24
        request.write_bytes(F.canon(dict(format=D.RULES,requests=[req])))
        raw=self.report['project'];D.write_project(raw['path'],raw['sha256'],request,A.sha(request.read_bytes()),composed)
        return request,composed
    def test_composed_actual_runner_blocks_missing_design_roles(self):
        request,composed=self.composed();args=(self.spec,self.h,self.rp,self.rh,request,A.sha(request.read_bytes()),composed,A.sha(composed.read_bytes()))
        self.assertEqual(A.composed_data(*args)[2],composed)
        out=self.p/'composed-out';v=A.run_composed_data(*args,out)
        self.assertTrue(v['release']['blocked']);self.assertFalse(v['production_ready'])
        self.assertIn('extra-design',{r['stage'] if 'stage' in r else r['id'] for r in v['stages']})
        self.assertFalse(any(x.suffix in ('.mp4','.wav','.png','.mov') for x in out.rglob('*')))
    def test_composed_rejects_self_rehashed_change_and_media_before_runner(self):
        request,composed=self.composed();p=json.loads(composed.read_bytes());p['stages'][-1]['inputs']=['foreign']
        composed.write_bytes(F.canon(p))
        with self.assertRaises((A.Held,ValueError)):A.composed_data(self.spec,self.h,self.rp,self.rh,request,A.sha(request.read_bytes()),composed,A.sha(composed.read_bytes()))
        composed.unlink();request,composed=self.composed('master')
        with self.assertRaises(A.Held):A.composed_data(self.spec,self.h,self.rp,self.rh,request,A.sha(request.read_bytes()),composed,A.sha(composed.read_bytes()))
        self.assertFalse((self.p/'composed-out').exists())
    def test_runner_rejects_stale_project_pin_before_any_stage(self):
        project=self.report['project']['path'];out=self.p/'must-not-run'
        r,code=A.RUN.run(project,out,quiet=True,expected_project_sha='0'*64)
        self.assertEqual(code,2);self.assertEqual(r['stages'],[]);self.assertFalse(out.exists())
    def test_foreign_commands_and_media_rejected(self):
        for st in (dict(id='bad',run=['{py}','render/worker.py'],diagnostic=True,makes=[]),dict(id='bad',run=['{py}','motion/worker.py'],diagnostic=True,makes=[dict(kind='film',path='fake.json')]),dict(id='bad',run=['{py}','motion/worker.py'],makes=[dict(kind='data',path='out.json')])):
            with self.assertRaises(A.Held):A.verify_data_graph({'stages':[st]})
if __name__=='__main__':unittest.main()
