"""Actual registered work-order metadata boundaries, no media or provider."""
import os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import design_job_worker as DW,design_jobs as D
from studio import project_factory as PF
from plan import planner,story
from manifest import Manifest

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name).resolve()
        self.m=Manifest(self.d/'manifest.json',project='design')
        self.project={'name':'design','stages':[]}
        self.out=self.d/'.staging'/('run-'+str(os.getpid()))/'design-1';self.out.mkdir(parents=True)
    def give(self,i,k,d,*,draft=False):
        p=self.d/(i+'.json');p.write_bytes(PF.canon(d));self.m.register(i,k,p.name,draft=draft);return p
    def test_code_only_no_file(self):
        d=DW.run_jobs(None,None,None,[],code_only=True)
        self.assertFalse(d['provider_authorized'])
        with self.assertRaises(ValueError):DW.run_jobs(self.m,ROOT,self.project,[],output=self.out,code_only=True)
        self.assertFalse(list(self.out.iterdir()))
    def selected(self):
        refs=dict(plan='plan',source='package',source_record='csr',readers=['a','b','register'],candidates=[],intent='intent')
        self.give('plan','plan-2',{})
        self.give('package','data',{})
        self.give('csr','chapter-source-record',{})
        for i in ['a','b','register','intent']:self.give(i,'data',{})
        self.give('selection','data',dict(format=D.SELECTION,source_mode='chapter-package',roles=refs))
        ids=['selection','plan','package','csr','a','b','register','intent']
        rec={i:(self.m.file(i),self.m.d['artifacts'][i]) for i in ids}
        return ids,rec
    def test_role_exact_select_and_guard_substitution(self):
        ids,rec=self.selected();i,r=DW.select(self.m,ids,[],rec);self.assertEqual(i,'selection')
        with self.assertRaises(ValueError):DW.select(self.m,[x for x in ids if x!='csr'],['csr'],rec)
        with self.assertRaises(ValueError):DW.select(self.m,ids+['csr'],[],rec)
        p=self.give('extra','data',{});rec['extra']=(p,self.m.d['artifacts']['extra'])
        with self.assertRaises(ValueError):DW.select(self.m,ids+['extra'],[],rec)
    def test_actual_unapproved_metadata_refuses_staging(self):
        ids,rec=self.selected()
        with self.assertRaises(ValueError):DW.run_jobs(self.m,ROOT,self.project,ids,[],self.out,declared={'id':'jobs','kind':D.KIND,'path':DW.FILE},code_only=False)
        self.assertFalse(list(self.out.iterdir()))
        with self.assertRaises(ValueError):DW.run_jobs(self.m,ROOT,self.project,ids,[],self.out,declared={'id':'jobs','kind':'film','path':DW.FILE},code_only=False)
        self.assertFalse(list(self.out.iterdir()))
    def test_diagnostic_cannot_be_registered_as_nondraft(self):
        txt='A cook waits in a kitchen.';p=self.d/'source.txt';p.write_text(txt);self.m.register('source','data',p.name)
        self.give('real-plan','plan-2',planner.make(story.text_source(txt,'typed story'),delivery_rates=(24,48,60)))
        d=D.build(self.m,'real-plan','source',source_mode='typed-text')
        p=self.give('jobs-input','data',d)
        self.m.register('non-draft',D.KIND,p.name,parents=['real-plan','source'])
        self.assertEqual(D.gate(SimpleNamespace(m=self.m,id='non-draft',file=p))[0]['verdict'],'FAIL')
    def test_guard_bytes_pin_and_stale(self):
        txt='A cook waits in a kitchen.';p=self.d/'source.txt';p.write_text(txt);self.m.register('source','data',p.name)
        self.give('real-plan','plan-2',planner.make(story.text_source(txt,'typed story'),delivery_rates=(24,48,60)))
        g=self.give('guard','data',{'rule':'fixture'})
        d=D.build(self.m,'real-plan','source',source_mode='typed-text',guard_ids=['guard'])
        self.assertEqual([x['id'] for x in d['guard_inputs']],['guard'])
        p=self.d/'jobs.json';p.write_bytes(PF.canon(d));self.m.register('jobs',D.KIND,p.name,parents=['real-plan','source'],guard_parents=['guard'],draft=True)
        c=SimpleNamespace(m=self.m,id='jobs',file=p);self.assertEqual(D.gate(c)[0]['verdict'],'PASS')
        g.write_text('changed');self.assertEqual(D.gate(c)[0]['verdict'],'FAIL')

if __name__=='__main__':unittest.main()
