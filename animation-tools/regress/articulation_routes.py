"""Actual closed metadata routing and explicit future media holds. No media."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP,registry as REG
from manifest import Manifest
import bodies as B
from assets import articulation_pipeline as AP
class Tests(unittest.TestCase):
    def test_exact_metadata_modes(self):
        for mode in AP.MODES:
            o=AP.declaration(mode,'out');st=dict(id='pose',inputs=['exact'],run=['{py}',RUN.ARTICULATION_WORKER,mode],makes=[o]);self.assertEqual(RUN.coordinator_mode(st),mode);self.assertNotIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.CODE_GUARD_MODES);self.assertEqual(DG.declaration(mode,'pose',{'output_id':'out'})[2],[o]);self.assertTrue(APP.verify_data_graph({'stages':[st]}))
            with patch.object(AP,'stage',return_value={'code_only':False}) as f:
                self.assertEqual(RUN.coordinator_call(mode,None,{},['exact'],[],None,declared=o),{'code_only':False});self.assertEqual(f.call_args.kwargs['mode'],mode)
            for x in ({'diagnostic':True},{'makes':[dict(o,path='fake.json')]},{'makes':[dict(o,extra='fake')]},{'inputs':[]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,**x))
    def test_future_media_and_observer_types_stay_held(self):
        for k in (AP.MASK,AP.OBS):
            self.assertEqual(PL.POLICY['gates'][k],{'production':'not-built'});self.assertIsNone(GS.routed(k,'production'))
            if k in AP.MEDIA:self.assertIn(k,RUN.MATERIAL_MEDIA_KINDS)
        for k,g in ((AP.LAYER,'pose-layer'),(AP.PICTURE,'pose-picture')):self.assertIn(g,PL.POLICY['gates'][k]);self.assertIsNotNone(GS.routed(k,g))
        self.assertEqual(PL.POLICY['gates'][AP.JOBS]['assembly-jobs'],AP.JOBS_RULES);self.assertEqual(PL.POLICY['gates'][AP.EVIDENCE]['pose-evidence'],AP.EV_RULES)
        for k,g in ((AP.JOBS,'assembly-jobs'),(AP.EVIDENCE,'pose-evidence'),('articulation','articulation')):
            self.assertIn('assets/articulation_pipeline.py',GS.routed(k,g)[1]);self.assertIn('studio/observer.py',GS.routed(k,g)[1]);self.assertIn('studio/observe.py',GS.routed(k,g)[1])
    def test_preconstruction_is_not_animation_permission(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'rig.json').write_text('{}');m=Manifest(p/'manifest.json',project='articulation-route');m.register('rig','skeleton','rig.json')
            for k in (AP.JOBS,AP.EVIDENCE):
                self.assertEqual(B.not_ready(m,['rig'],[k],lambda *x:None,trusted_construction=k),[]);self.assertTrue(B.not_ready(m,['rig'],[k],lambda *x:None));self.assertTrue(B.not_ready(m,['rig'],['motion'],lambda *x:None,trusted_construction=k))
    def test_bnd_new_format_branches_only_exact(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'rig.json').write_text('{}');(p/'sheet.json').write_text('{}');(p/'art.json').write_text('{"format":"articulation-2"}');m=Manifest(p/'manifest.json',project='articulation-route');m.register('rig','skeleton','rig.json');m.register('sheet','character-sheet','sheet.json');m.register('art','articulation','art.json',parents=['rig','sheet']);c=GS.Ctx(p,{},m.file('art'),m=m,id='art')
            with patch.object(AP,'readiness_gate',return_value=[{'rule':'AFA-01','verdict':'FAIL'}]) as f:self.assertEqual(B.articulation(c),[{'rule':'AFA-01','verdict':'FAIL'}]);f.assert_called_once_with(c)
    def test_registry_actual_lazy_reach(self):
        for kind,gate,fn in ((AP.JOBS,'assembly-jobs','jobs_gate'),(AP.EVIDENCE,'pose-evidence','pose_gate'),('articulation','articulation','readiness_gate')):
            r=GS.routed(kind,gate);self.assertIn(('assets/articulation_pipeline.py',fn),REG.reach([r[0]],r[1]))
if __name__=='__main__':unittest.main()
