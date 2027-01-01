"""Independent evidence structure only. No picture decode, new media, observer or model call."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'character')]
from assets import articulation_observer as A,articulation_pipeline as AP
class Tests(unittest.TestCase):
    def job(self):
        i=dict(name='fixture-not-enrolled',version='1',code='2'*64,command=['fixture']);return dict(observer=i,status='CURRENT_ENROLLED_OBSERVER_JOB',picture={'sha256':'3'*64},clock=dict(shot='articulation',frame=0,i=0,fps=[24,1]),bound={'motion':'4'*64},units=['actor.L.hand'])
    def test_receipt_requires_current_witness(self):
        j=self.job();obs=dict(source='observer',observer={'name':j['observer']['name'],'version':'1'},receipt=dict(observer=j['observer']['name'],code=j['observer']['code'],version='1'),parts=[])
        # Actual shipped registry empty. Receipt text alone cannot pass.
        with self.assertRaises(ValueError):A.receipt_scope(j,obs)
        with patch.object(A,'observer_identity',return_value=j['observer']),patch.object(A.OB,'trusted',return_value=(False,'not witnessed')):
            with self.assertRaisesRegex(ValueError,'current-process witness'):A.receipt_scope(j,obs)
        with patch.object(A,'observer_identity',return_value=j['observer']),patch.object(A.OB,'trusted',return_value=(True,'fixture mocked witness')):
            self.assertTrue(A.receipt_scope(j,obs)) # mock shape only, not enrollment
            obs['parts']=[{'id':'actor.L.hand','amodal':{'path':'fake'}}]
            with self.assertRaisesRegex(ValueError,'invented amodal'):A.receipt_scope(j,obs)
    def test_renderer_mask_not_amodal(self):
        from assets import articulation_raster as PR
        self.assertNotEqual(A.AMODAL,PR.RENDER_MASK);self.assertNotEqual(A.VISIBLE,PR.RENDER_MASK);self.assertNotEqual(A.AMODAL,A.VISIBLE);self.assertNotEqual(A.AMODAL,AP.MASK)
    def test_exact_unique_metadata_paths(self):
        for mode in A.MODES:
            job='a'*64;d=A.declaration(mode,'out',job);self.assertEqual(A.job_from_path(mode,d['path']),job)
            with self.assertRaises(ValueError):A.job_from_path(mode,'wrong.json')
if __name__=='__main__':unittest.main()
