"""Pure exact native work-order grouping, no media/provider/source authority."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from studio import cel_work_orders as A
from finish import production_cels as PC
import runpy
data=runpy.run_path(str(R/'regress'/'production_cels.py'))['data']
class Tests(unittest.TestCase):
    def fixture(self):
        n,i,g,*_=data();base=n['jobs'][0]
        jobs=[]
        for shot,actor,disposition,state,tick in [('S','person','PAINT_CANDIDATE','visible',0),('S','person','PAINT_CANDIDATE','visible',10),('S','person','TRANSPARENT_ONLY','out',20),('T','other','PAINT_CANDIDATE','visible',30),('T','other','TRANSPARENT_ONLY','absent',40)]:
            j=dict(copy.deepcopy(base),shot=shot,actor=actor,disposition=disposition,state=state,i=tick,drawn_i=tick)
            j['uses']=[dict(rate='24',frame=tick//10,i=tick,shot=shot)];j['id']=PC.digest({k:v for k,v in j.items() if k not in ('id','uses')});jobs.append(j)
        n['jobs']=jobs;return PC.recipe(n,i,g)
    def test_exact_unique_job_batches_and_declared_blank_roles(self):
        o=self.fixture();a=A.partition(o,'jobs','job-stage',batch_size=1)
        self.assertEqual((a['total'],a['paint'],a['blank']),(5,3,2));self.assertEqual(len(a['paint_work_orders']),3)
        self.assertEqual(a,A.partition(o,'jobs','job-stage',batch_size=1));self.assertFalse(a['execution_authorized']);self.assertFalse(a['media_authorized'])
        for x in a['transparent_requests']:self.assertEqual(x['mode'],'production-cel-transparent');self.assertEqual(x['needs'],['job-stage']);self.assertEqual(x['inputs'],['jobs'])
        for b in a['paint_work_orders']:self.assertFalse(b['provider_authorized']);self.assertFalse(b['spend_authorized'])
        self.assertEqual(len(A.partition(o,'jobs','job-stage',batch_size=12)['paint_work_orders']),2)
    def test_bad_blank_and_stale_job_identity(self):
        o=self.fixture();n=PC.numeric_view(o);i=o['selected_inputs'];g=o['guard_inputs'];x=next(j for j in n['jobs'] if j['disposition']=='TRANSPARENT_ONLY');x['state']='visible';x['id']=PC.digest({k:v for k,v in x.items() if k not in ('id','uses')})
        with self.assertRaisesRegex(ValueError,'implicit blank'):A.partition(PC.recipe(n,i,g),'jobs','job-stage')
        q=self.fixture();q['jobs'][0]['i']=99
        with self.assertRaises(ValueError):A.partition(q,'jobs','job-stage')
        with self.assertRaises(ValueError):A.partition(self.fixture(),'jobs','job-stage',batch_size=0)
    def test_registered_scope_and_idempotent_declaration(self):
        from manifest import Manifest
        from studio import production_contract as C,department_graph as DG
        from motion import worker as W
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m=Manifest(h/'manifest.json','cel-work-control')
            f=h/'source.txt';f.write_text('ordinary synthetic source');sid='src:source.txt';m.register(sid,'data',f.name)
            view=PC.numeric_view(self.fixture());jobset=PC.recipe(view,[PC.pin(m.d['artifacts'][sid])],[])
            q=h/'production-cel-jobs.json';q.write_bytes(W.canon(jobset));m.register('jobs','production-cel-job-set',q.name,parents=[sid])
            p=dict(name=m.project,fps=[24,48,60],render_mode='bloodshot',stages=[dict(id='source',department='intake',files=[str(f)],kind='data',assets={str(f):{'sha256':W.sha(f.read_bytes()),'is':'fixture source'}}),dict(id='job-stage',department='drawing',needs=['source'],inputs=[sid],run=['{py}','finish/production_cel_worker.py','jobs'],makes=[dict(id='jobs',kind='production-cel-job-set',path='production-cel-jobs.json')])])
            s=dict(format=C.FORMAT,project=m.project,project_sha256=C.sha(C.canon(p)),source_mode='typed-text',source_sha256=W.sha(f.read_bytes()),audio_mode='wordless',cast=['person','other'],rates=[24,48,60],bindings={'source':['source'],'cel-jobs':['job-stage']},auxiliary=[],render_mode='bloodshot')
            sha=W.sha(q.read_bytes())
            def go(p,s):
                s['project_sha256']=C.sha(C.canon(p));raw=C.canon(s);return A.prepare(C.canon(p),raw,C.sha(raw),m,h,'jobs',sha,1)
            z=go(p,s);self.assertEqual(z['total'],5);self.assertFalse(z['media_authorized'])
            extended=DG.extend(p,z['transparent_requests'],h)['project'];z2=go(extended,s);self.assertEqual(z2['transparent_requests'],[]);self.assertEqual(len(z2['existing_transparent_stages']),2)
            q.write_bytes(q.read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError,'bytes changed'):go(p,s)
if __name__=='__main__':unittest.main()
