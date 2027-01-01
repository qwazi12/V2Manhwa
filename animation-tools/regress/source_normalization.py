"""Actual ordinary source/dual-reader factory normalization; no media."""
import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import source_normalization as SN
from motion import worker as W
from manifest import Manifest
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def test_actual_normalized_factory(self):
        import f_chapter_project_entry as F
        F.Tests.setUpClass();self.addCleanup(F.Tests.tearDownClass)
        f=F.Tests();f.setUp();self.addCleanup(f.doCleanups)
        spec=f.typed('normalize','clerk','kitchen','sits');out=f.go(spec)
        project=json.loads(Path(out['project']['path']).read_text());stages=project['stages'];cut=next(i for i,x in enumerate(stages) if x['id']=='plan');project['stages']=stages[:cut+1]
        from f6_motion_worker import runner,row
        p=f.d/'normalized-project.json';p.write_bytes(W.canon(project));_,r,m=runner(p,f.d/'out')
        self.assertIn(row(r,'source-normalization')['state'],('RAN','CURRENT'),(row(r,'source-normalization'),(f.d/'out'/'logs'/'source-normalization.log').read_text()[-4500:] if (f.d/'out'/'logs'/'source-normalization.log').is_file() else 'no worker log'));self.assertEqual(row(r,'source-normalization')['gates']['story-source']['normalize-source'],'PASS')
        self.assertEqual(row(r,'reading-normalization')['gates']['story-reading']['normalize-reading'],'NEEDS REVIEW') # synthetic reader pair, no false live review
        self.assertIn(row(r,'plan')['state'],('RAN','CURRENT'))
        self.assertTrue(r['release']['blocked'])
        # Plan must actually consume normalized independent data as selected
        # parents, not a detached report or producer-only assertion.
        a=m['artifacts']['plan'];self.assertTrue({'story-source','story-reading'}<={p['id'] for p in a['parents']})
        findings=[x for v in m['verdicts'] if v['artifact']=='plan' for x in v['evidence']]
        self.assertTrue(any(x['rule']=='NAT-PLAN' and x['verdict']=='PASS' and 'source matches' in x['observed'] for x in findings),findings)
    def test_stale_or_guard_only_source(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t);m=Manifest(h/'manifest.json','fixture');p=h/'raw.txt';p.write_text('A guard waits.');m.register('raw','data',p.name)
            from plan import story
            d=story.text_source(p.read_text(),'typed story');q=h/'norm.json';q.write_bytes(W.canon(d));m.register('norm','story-source',q.name,guard_parents=['raw'],draft=True)
            self.assertEqual(GS.run_gates(m,'norm',PL.POLICY,GS.Ctx(ROOT,{},q,m=m,id='norm'))['normalize-source'],'FAIL')
            m.register('norm','story-source',q.name,parents=['raw'],draft=True);p.write_text('A guard runs.')
            self.assertEqual(GS.run_gates(m,'norm',PL.POLICY,GS.Ctx(ROOT,{},q,m=m,id='norm'))['normalize-source'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
