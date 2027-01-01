"""Actual loader/runner code-only controls; no renderer, decode or image files."""
import sys,json,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import render
import run as R
import lineage as L
from render import native_raster_worker as W
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name).resolve();self.raw=self.p/'source.json';self.raw.write_text('{}');self.pf=self.p/'project.json';self.out=self.p/'out'
        self.rid='native-raster-'+'a'*64;self.source='src:source.json';self.stage=dict(id='raster',needs=['source'],inputs=[self.source],department='compositing',run=['{py}',R.RASTER_WORKER,'raster'],makes=[dict(id=self.rid,kind='bloodshot-raster',path='rasters/'+self.rid+'.png')]);self.spec=dict(name='raster fixture',source=dict(origin='original fixture'),stages=[dict(id='source',files=[str(self.raw)],kind='data'),self.stage])
    def load(self,p=None):self.pf.write_text(json.dumps(p or self.spec));return R.load(self.pf,self.out)[0]
    def test_exact_recipe_identifier_fits_actual_loader(self):
        p=self.load();self.assertEqual(R.coordinator_mode(p['stages'][1]),'raster');self.assertFalse(self.out.exists())
    def test_foreign_or_missing_recipe_refused(self):
        for case in ('id','path','selected','draft','argv'):
            p=copy.deepcopy(self.spec);s=p['stages'][1]
            if case=='id':s['makes'][0]['id']='arbitrary'
            elif case=='path':s['makes'][0]['path']='wrong.png'
            elif case=='selected':s.pop('inputs')
            elif case=='draft':s['diagnostic']=True
            else:s['run'].append('anything')
            with self.subTest(case=case),self.assertRaises(R.Invalid):self.load(p)
    def test_current_code_only_actual_runner_cannot_invoke_media(self):
        self.load()
        with patch.object(W,'staged_recipe',side_effect=AssertionError('actual media forbidden')) as f:
            report,code=R.run(self.pf,self.out,quiet=True);f.assert_not_called()
        row=next(r for r in report['stages'] if r['stage']=='raster');self.assertEqual(row['state'],'BLOCKED');self.assertIn('code-only',row['why'][0]);self.assertTrue(report['release']['blocked']);self.assertFalse(any(self.out.rglob('*.png')))
    def test_actual_lineage_code_closure_guard_only(self):
        self.load();_,_,_,need,_=L.required(self.pf,self.out);v=need[self.rid]
        self.assertEqual(v['inputs'],{self.source});self.assertTrue(any(x.endswith('render/native_raster_worker.py') for x in v['guards']));self.assertTrue(all(need[i]['kind']=='code' for i in v['guards']))
if __name__=='__main__':unittest.main()
