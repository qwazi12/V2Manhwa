"""Inert integer arrays/metadata only: no waveform file, playback or signatures."""
import copy,sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from finish import sound_waveform_qc as W,sound_assets as A,local_sfx_package as P
import runpy
class Tests(unittest.TestCase):
    def fixture(self,k):
        ref=lambda i:dict(id=i,version=1,fp='1'*64,sha256='2'*64)
        z=np.asarray([[0],[0],[3],[-2],[0],[0]] if not k else [[9,-1],[0,0],[0,4],[-3,5],[0,0],[1,-1]],dtype='<i2')
        asset=dict(id='inert',blob=ref('pcm'),rights=ref('rights'),rights_record=dict(format='local-sfx-rights-1',asset_sha256='2'*64,proof=ref('proof'),attribution=None),**{'class':'footstep'},material='stone',onset_sample=1,duration_samples=len(z),measured_pcm=dict(rate=48000,encoding='PCM16LE_RIFF_WAVE',channels=z.shape[1],samples_per_channel=len(z)),issues=[])
        asset['attribution_requirement']=A.attribution_record(asset)
        cue=dict(id='c',kind='footstep',status='CANDIDATE_EXACT_CAUSE',cause=dict(type='contact',id='sole',i=1),samples=[200,204],material='stone',reasons=[],voice_overlap=[])
        ed=dict(format='sound-editorial-1',authority='SOURCE_AND_NATIVE_EDITORIAL_WORK_ORDERS_ONLY',sample_rate=48000,rates=[24,48,60],samples_per_channel=400,cues=[cue],voice_slots=[])
        binding=dict(cue='c',asset=asset['id'],asset_source=asset['blob'],rights_source=asset['rights'],film_samples=[200,204],asset_samples=[1,5],cause=cue['cause'],status='CANDIDATE_LOCAL_BINDING',reasons=[])
        return ed,asset,binding,z
    def test_two_exact_pcm_declarations(self):
        for k in (0,1):
            e,a,b,z=self.fixture(k);r=W.witness(a,a['blob'],W.sha(z),z);q=W.cue_work(e,a,b,r,z)
            self.assertEqual(q['first_nonzero_film_sample'],201);self.assertEqual(q['last_nonzero_film_sample'],202)
            self.assertEqual(q['selected_pcm']['leading_zero_frames'],1);self.assertEqual(q['selected_pcm']['trailing_zero_frames'],1)
            self.assertIn('REVIEW_DECLARED_ONSET_PRECEDES_FIRST_DIGITAL_ACTIVITY',q['issues']);self.assertIsNone(q['actual_acoustic_onset']);self.assertIsNone(q['approved_gain']);self.assertFalse(q['production_eligible'])
            self.assertEqual(q['status'],'NEEDS REVIEW')
    def test_mutated_identity_scope_pcm_and_clipping(self):
        e,a,b,z=self.fixture(0);r=W.witness(a,a['blob'],W.sha(z),z)
        for fault in ('source','rights','late_event','shifted_asset','gain','pcm','narrator','unresolved'):
            E0,A0,B0,Z=copy.deepcopy((e,a,b,z))
            if fault=='source':B0['asset_source']['version']=2
            elif fault=='rights':B0['rights_source']['sha256']='a'*64
            elif fault=='late_event':B0['film_samples']=[201,205]
            elif fault=='shifted_asset':B0['asset_samples']=[0,4]
            elif fault=='gain':B0['gain']=[2,1]  # unapproved field must not become numeric authority
            elif fault=='pcm':Z[2,0]+=1
            elif fault=='narrator':E0['voice_slots']=[dict(samples=[203,205])]
            else:E0['cues'][0]['status']='HOLD'
            with self.subTest(fault=fault),self.assertRaises(ValueError):W.cue_work(E0,A0,B0,r,Z)
        for n,expected in ((0,'FAIL_SELECTED_SLICE_DIGITALLY_ZERO'),(-32768,'FAIL_SELECTED_SLICE_FULLSCALE_CLIPPING')):
            Z=np.full_like(z,n);r=W.witness(a,a['blob'],W.sha(Z),Z);q=W.cue_work(e,a,b,r,Z);self.assertIn(expected,q['issues']);self.assertEqual(q['status'],'FAIL')
    def test_existing_independent_package_work_scope(self):
        q,s,v,out=runpy.run_path(str(R/"regress"/"local_sfx_package.py"))["Tests"]().fixture()
        s['original'][1]=0;out['effects'][2]=0;out['mix'][2]=0
        r=P.verify_arrays(q,s,v,out)
        c=r['cue_scope'][0];self.assertEqual(c['digital_activity']['first_nonzero_film_sample'],3)
        self.assertIn('REVIEW_DECLARED_ONSET_PRECEDES_FIRST_DIGITAL_ACTIVITY',c['digital_activity']['issues'])
        self.assertEqual(r['source_transfer_waveforms'][0]['transfer_pcm']['pcm_sha256'],W.sha(s['original']))
if __name__=='__main__':unittest.main()
