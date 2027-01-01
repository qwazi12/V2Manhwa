"""Closed independent observer metadata routes and legacy amodal contract, no pixels/model."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'character'),str(R)]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP,registry as REG
from manifest import Manifest
from assets import articulation_observer as AO,articulation_pipeline as AP,articulation_raster as PR
from character import assembly as AS
import bodies as B
class Tests(unittest.TestCase):
    def test_exact_four_metadata_modes_no_launch(self):
        for mode in AO.MODES:
            j='a'*64;o=AO.declaration(mode,'out',j);s=dict(id='pose',inputs=['exact'],run=['{py}',RUN.POSE_OBSERVER_WORKER,mode],makes=[o]);self.assertEqual(RUN.coordinator_mode(s),mode);self.assertIn(mode,RUN.CODE_GUARD_MODES);self.assertNotIn(mode,RUN.MEDIA_MODES);self.assertTrue(APP.verify_data_graph({'stages':[s]}));self.assertEqual(DG.declaration(mode,'pose',{'output_id':'out','job':j})[2],[o])
            with patch.object(AO,'stage',return_value={'metadata_only':True}) as f:self.assertEqual(RUN.coordinator_call(mode,None,{},['exact'],[],None,declared=o),{'metadata_only':True});f.assert_called_once()
            for bad in ({'diagnostic':True},{'inputs':[]},{'makes':[dict(o,path='foreign.json')]},{'makes':[dict(o,extra='fake')]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,**bad))
    def test_actual_gate_closure_and_acquisition_holds(self):
        for k,g,v in ((AO.JOB,'observer-job',AO.JOB_RULE),(AO.RETURN,'observer-return',AO.RETURN_RULE),(AO.AMODAL_PROOF,'amodal-proof',AO.AMODAL_RULE),(AP.OBS,'pose-observation',AO.OBS_RULE)):
            self.assertEqual(PL.POLICY['gates'][k][g],v);r=GS.routed(k,g);self.assertIn('assets/articulation_observer.py',r[1]);self.assertIn('studio/observer.py',r[1]);self.assertIn('character/assembly.py',r[1]);self.assertIn(('assets/articulation_observer.py','gate'),REG.reach([r[0]],r[1]))
        self.assertEqual(PL.POLICY['gates'][AP.EVIDENCE]['pose-evidence'],AP.EV_RULES);self.assertEqual(AP.EV_RULES,'articulation-pose-evidence-2');self.assertEqual(AS.VERSION,'asm-5')
        for k in (AO.RETURN_SOURCE,AO.VISIBLE,AO.AMODAL,AO.AMODAL_SOURCE,AP.MASK):
            self.assertEqual(PL.POLICY['gates'][k]['production'],'not-built');self.assertIsNone(GS.routed(k,'production'))
        self.assertEqual(PL.POLICY['human'][AO.AMODAL_REVIEW],'reviewer');self.assertEqual(PL.POLICY['gates'][AO.AMODAL_SOURCE][AO.AMODAL_REVIEW],AO.AMODAL_REVIEW_RULE);self.assertNotEqual(AO.AMODAL,PR.RENDER_MASK)
        self.assertIn(AO.VISIBLE,RUN.MATERIAL_MEDIA_KINDS);self.assertIn(AO.AMODAL,RUN.MATERIAL_MEDIA_KINDS)
    def test_legacy_raw_receipt_and_separate_amodal_map(self):
        e={'observed':{'source':'observer','parts':[{'id':'actor.L.hand','amodal':None,'visible':{'path':'old.png','sha256':'a'*64}}]}};old=copy.deepcopy(e);self.assertIsNone(AS.independent_amodal_map(e,None,{'actor.L.hand'}));self.assertEqual(e,old)
        m={'actor.L.hand':{'path':'exact-mask.png','sha256':'b'*64}};e['amodal_witnesses']=m;old_raw=copy.deepcopy(e['observed']);self.assertEqual(AS.independent_amodal_map(e,m,set(m)),m);self.assertEqual(e['observed'],old_raw)
        for bad in (None,{}, {'actor.R.hand':m['actor.L.hand']}, {'actor.L.hand':dict(m['actor.L.hand'],sha256='c'*64)}):
            with self.assertRaises(ValueError):AS.independent_amodal_map(e,bad,set(m))
    def test_preconstruction_does_not_authorize_motion(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'rig.json').write_text('{}');m=Manifest(p/'manifest.json',project='observer-route');m.register('rig','skeleton','rig.json')
            for mode in AO.MODES:
                self.assertEqual(B.not_ready(m,['rig'],[mode],lambda *x:None,trusted_construction=mode),[]);self.assertTrue(B.not_ready(m,['rig'],['motion'],lambda *x:None,trusted_construction=mode))
if __name__=='__main__':unittest.main()
