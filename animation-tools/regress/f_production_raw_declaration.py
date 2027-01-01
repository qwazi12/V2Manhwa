"""Actual runner declaration validation; pure JSON, no stage/renderer/provider."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import render
import run as R
from finish import production_cels as PC
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name);self.pf=self.p/'project.json';self.out=self.p/'out';self.src=self.p/'source.json';self.src.write_text('{}')
        self.job='a'*64;self.spec=dict(name='raw declaration fixture',source=dict(origin='original synthetic data'),fps=[24,48,60],stages=[dict(id='source',kind='data',files=[str(self.src)]),dict(id='raw',run=['{py}','not-invoked.py'],needs=['source'],makes=[dict(id='raw-cel',kind='production-art-raw',path='raw.png',draws=dict(actor='person',side='L',part='hand',item=self.job),shot='shot1',frames=[8,9])])])
    def load(self,d=None):self.pf.write_text(json.dumps(d or self.spec));return R.load(self.pf,self.out)[0]
    def test_exact_production_raw_job_declaration_loads_only(self):
        x=self.load();z=x['stages'][1]['makes'][0];self.assertEqual(z['kind'],PC.RAW_KIND);self.assertEqual(z['draws']['item'],self.job);self.assertFalse(self.out.exists()) # no command or media
        # This validates declaration only -- actual raw gate remains strict.
        from policy import POLICY
        self.assertIn('raw-delivery',POLICY['gates'][PC.RAW_KIND]);self.assertNotIn(PC.RAW_KIND,POLICY['raw'])
    def test_source_dependency_cannot_be_ignored(self):
        for needs in (['nonexistent'],['source'],None,'source',{},True):
            d=copy.deepcopy(self.spec);d['stages'][0]['needs']=needs
            with self.subTest(needs=needs),self.assertRaises(R.Invalid): self.load(d)
        d=copy.deepcopy(self.spec);d['stages'][0]['needs']=[];self.assertEqual(self.load(d)['stages'][0]['needs'],[])
        self.assertFalse(self.out.exists())
    def test_missing_or_invalid_lineage_rejected_before_stage(self):
        for fault in ('missing-item','wrong-item','missing-draws','missing-shot','multi-tick','missing-frames','wrong-side'):
            with self.subTest(fault=fault):
                d=copy.deepcopy(self.spec);z=d['stages'][1]['makes'][0]
                if fault=='missing-item':z['draws'].pop('item')
                elif fault=='wrong-item':z['draws']['item']='not-job'
                elif fault=='missing-draws':z.pop('draws')
                elif fault=='missing-shot':z.pop('shot')
                elif fault=='multi-tick':z['frames']=[8,10]
                elif fault=='missing-frames':z.pop('frames')
                else:z['draws']['side']='wrong'
                with self.assertRaises(R.Invalid):self.load(d)
        self.assertFalse(self.out.exists())
if __name__=='__main__':unittest.main(verbosity=2)
