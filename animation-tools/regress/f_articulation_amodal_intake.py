"""Metadata/numeric arrays only; no actual packet/image/observer/provider."""
import base64,copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'character')]
from assets import articulation_amodal_intake as A,articulation_observer as AO
from finish import production_cels as PC
from motion import worker as W
import observer as OB
import numpy as np
class Tests(unittest.TestCase):
    def facts(self):
        l={'id':'layer','kind':'articulation-pose-layer','version':1,'fp':'a'*64,'sha256':'b'*64,'draws':{'actor':'hero','side':'L','part':'hand','item':'c'*64}}
        pin={'id':'job'};j={'picture':{'id':'picture'},'job_set':{'id':'geometry'},'units':['hero.L.hand'],'layers':[PC.pin(l)]}
        p=dict(format=A.PACKET_FORMAT,job=pin,layer=PC.pin(l),picture=j['picture'],unit='hero.L.hand',method='independent-expected-silhouette-observation',evaluator='independent-evaluator',annotation=dict(method='manual-independent-silhouette-annotation',tool='fixture',source_description='fixture only',renderer_mask_used=False,hidden_regions='fully-resolved-independent'),receipt=dict(format='independent-amodal-acquisition-receipt-1',evaluator='independent-evaluator',key_id='fixture',event='fixture',time='fixture',sig='fixture',inputs=[j['picture'],j['job_set']],isolation_evidence_sha256='a'*64),mask_sha256=W.sha(b'not media'),mask_base64=base64.b64encode(b'not media').decode())
        return j,pin,l,p
    def test_packet(self):
        j,pin,l,p=self.facts();self.assertEqual(A.packet_scope(j,pin,l,p),('hero.L.hand',b'not media'));A.receipt_facts('test',j,pin,l,p)
        for bad in (dict(p,picture={'id':'other'}),dict(p,unit='hero.R.hand'),dict(p,mask_sha256='z'*64),dict(p,annotation=dict(p['annotation'],renderer_mask_used=True)),dict(p,annotation=dict(p['annotation'],hidden_regions='unknown'))):
            with self.assertRaises(ValueError):A.packet_scope(j,pin,l,bad)
        with self.assertRaises(ValueError):A.receipt_facts('test',j,pin,l,dict(p,receipt=dict(p['receipt'],inputs=[j['picture'],PC.pin(l)])))
        with self.assertRaises(ValueError):A.source_doc(j,pin,l,{'id':'packet'},p,{'by':p['evaluator']})
        with self.assertRaises(ValueError):A.verify_evaluator(type('M',(),{'project':'test'})(),j,pin,l,p,{'by':'reviewer'})
        d=A.source_doc(j,pin,l,{'id':'packet'},p,{'by':'reviewer'});self.assertEqual(d['mask_sha256'],p['mask_sha256']);self.assertFalse(d['production_release'])
    def test_unauthorized(self):
        with patch.object(A.CW,'selected_tree') as read:
            for mode in A.MODES:
                for yes in (False,True):
                    with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=mode,approved_media=yes)
            read.assert_not_called()
    def test_shape_gaps_and_copied_mask(self):
        e=np.ones((10,10),dtype=bool);a=e.copy()
        with self.assertRaisesRegex(AO.Hold,'pixel-identical'):AO.measure_shape(e,a)
        a[0,0]=False;self.assertAlmostEqual(AO.measure_shape(e,a)['iou'],.99)
        a[:2]=False
        with self.assertRaisesRegex(ValueError,'disagrees'):AO.measure_shape(e,a)
        with self.assertRaises(AO.Hold):AO.measure_shape(np.zeros_like(e),a)
    def test_structured_enrollment_no_text_hack(self):
        fake={'version':'v','code':'hash','command':['fixture']}
        with patch.object(OB,'ENROLLED',{'fixture':fake}),patch.object(OB,'enrollment',return_value=dict(entry=fake,origin='test',reason='real')):
            self.assertIsNone(AO.observer_identity())
        with patch.object(OB,'ENROLLED',{'fixture':fake}),patch.object(OB,'enrollment',return_value=dict(entry=fake,origin='real',reason='TEST LIST: text ignored')):
            self.assertEqual(AO.observer_identity()['name'],'fixture')
        with patch.object(OB,'ENROLLED',{'a':fake,'b':fake}),patch.object(OB,'enrollment',return_value=dict(entry=fake,origin='real',reason='real')):
            self.assertIsNone(AO.observer_identity())
if __name__=='__main__':unittest.main()
