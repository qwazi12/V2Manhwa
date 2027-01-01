"""Data-only boundary controls for exact derived design return, no media or provider."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as R,lineage as L
from assets import design_returns as DR
class Tests(unittest.TestCase):
    def stage(self,mode):
        j='a'*64
        if mode in R.DESIGN_MEDIA:
            o=dict(id='candidate',kind=mode,path=('design-return-' if mode=='design-art-return-bytes' else 'design-raw-')+j+'.png',draws=dict(actor='actor:source',side='L',part='hand:L:open',item=j))
        elif mode=='design-candidate-batch':o=dict(id='batch',kind='design-art-candidate-set',path='design-candidate-batch.json')
        elif mode=='design-candidate-pack':o=dict(id='pack',kind='design-art-candidate-pack',path='design-candidate-pack.json')
        else:o=dict(id='adopt',kind=mode,path=mode+'.json')
        return dict(id='return',run=['{py}',R.DESIGN_ADOPTION_WORKER if mode in R.DESIGN_ADOPTION else R.DESIGN_RETURN_WORKER,mode],inputs=['one'],makes=[o])
    def test_fixed_modes_and_no_extra_scope(self):
        for mode in R.DESIGN_MEDIA+R.DESIGN_METADATA+R.DESIGN_ADOPTION:
            s=self.stage(mode);self.assertEqual(R.coordinator_mode(s),mode)
            for alteration in ('kind','path','extra','implicit'):
                p=copy.deepcopy(s)
                if alteration=='kind':p['makes'][0]['kind']='film'
                if alteration=='path':p['makes'][0]['path']='unknown.png'
                if alteration=='extra':p['makes'][0]['frames']=[1,2]
                if alteration=='implicit':p['inputs']=[]
                with self.assertRaises(ValueError):R.coordinator_mode(p)
    def test_default_no_media(self):
        for mode in R.DESIGN_MEDIA:
            with patch.object(DR,'stage_original') as orig,patch.object(DR,'stage_raw') as raw,self.assertRaisesRegex(ValueError,'code-only'):
                R.coordinator_call(mode,None,{},[],[],None,declared=self.stage(mode)['makes'][0])
            orig.assert_not_called();raw.assert_not_called()
    def test_derived_bytes_receipt_cannot_relabel(self):
        for mode in R.DESIGN_MEDIA:
            s=self.stage(mode);o=s['makes'][0];h='b'*64;files={o['path']:dict(sha256=h,bytes=12)}
            roles=list(DR.EVIDENCE.values())+([DR.SOURCE_KIND] if mode==DR.DD.RAW_KIND else []);I=[dict(id='in'+str(i),kind=k,version=1,fp='c'*64,sha256='d'*64) for i,k in enumerate(roles)];s['inputs']=[p['id'] for p in I]
            w=dict(selected=I,guards=[],format=DR.SOURCE_RULES if mode=='design-art-return-bytes' else DR.RULES,mode=mode,output=dict(o,sha256=h),measurement=dict(sha256=h,bytes=12,decoded_pixel_sha256='a'*64,canvas=[64,64],channels=4,visible_pixels=16),provider_authorized=False,art_approved=False,production_release=False)
            self.assertTrue(L.design_return_matches(s,w,files,I,[]))
            w['art_approved']=True;self.assertFalse(L.design_return_matches(s,w,files,I,[]))
if __name__=='__main__':unittest.main()
