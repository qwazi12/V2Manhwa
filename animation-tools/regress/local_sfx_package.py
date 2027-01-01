"""Pure exact numeric arrays / metadata; no WAV or codec output."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from finish import local_sfx_package as P,local_sfx_mix as L
import runpy
class Tests(unittest.TestCase):
    def fixture(self):
        d,e,v,z=runpy.run_path(str(R/'regress'/'local_sfx_mix.py'))['Tests']().fixture();plan=L.plan_data(d,e);src={'original':z}
        actual=dict(effects=np.array([[0,0],[0,0],[2,2],[3,3],[4,4],[0,0],[0,0],[0,0]],dtype='<i2'),voice=v.copy(),mix=np.array([[0,0],[0,0],[2,2],[3,3],[4,4],[11,12],[11,12],[11,12]],dtype='<i2'))
        return plan,src,v,actual
    def test_exact_numeric(self):
        q,s,v,a=self.fixture()
        with patch.object(L,'numerical_mix',side_effect=AssertionError('independent checker cannot call producer')):
            E=P.verify_arrays(q,s,v,a)
        self.assertEqual(E['protected_samples'],3);self.assertEqual(E['cue_scope'][0]['asset_samples'],[1,4]);self.assertEqual(E['peak'],12)
        cue=E['cue_scope'][0];self.assertEqual(cue['source_slice_peak_abs_pcm16'],4)
        self.assertEqual(cue['entry_step_from_zero_pcm16'],[2,2]);self.assertEqual(cue['exit_step_to_zero_pcm16'],[-4,-4])
        self.assertIn('NO_AUDIBLE_CLICK_OR_LISTENING_CLAIM',cue['boundary_authority'])
        refs={k:'a'*64 for k in a};r=P.report_data(q,dict(id='plan',sha256='b'*64),E,refs,dict(roles={},source_voice=None));self.assertEqual(r['mode'],'LOCAL_AUTHORIZED_SOURCE_ONLY');self.assertEqual(r['common_mix'],{'24':'a'*64,'48':'a'*64,'60':'a'*64});self.assertFalse(r['production_eligible'])
        for k in a:self.assertEqual(P.verify_arrays(q,s,v,{k:a[k]},partial=True)['pcm_sha256'][k],E['pcm_sha256'][k])
    def test_wrong_numeric(self):
        for fault in ('phantom','changed_asset','overlap','duplicate','wrong_offset','clipping','voice','missing'):
            q,s,v,a=self.fixture()
            if fault=='phantom':a['effects'][0]=[1,1];a['mix'][0]=[1,1]
            if fault=='changed_asset':s['original'][2,0]=100
            if fault=='overlap':q['slots'][0]['samples']=[4,8]
            if fault=='duplicate':q['cues']*=2
            if fault=='wrong_offset':q['cues'][0]['asset_samples']=[0,3]
            if fault=='clipping':s['original'][:]=32767
            if fault=='voice':a['voice'][6]=[1,2];a['mix'][6]=[1,2]
            if fault=='missing':del a['voice']
            with self.subTest(fault=fault),self.assertRaises(ValueError):P.verify_arrays(q,s,v,a)
    def test_stereo_overlap_exact(self):
        q,s,v,a=self.fixture();z=np.array([[3,7],[4,8],[5,9],[6,10],[7,11]],dtype='<i2');s['other']=z
        c=copy.deepcopy(q['cues'][0]);c['id']='two';c['cause']['id']='another';c['asset']=dict(c['asset'],id='other');c['film_samples']=[1,4];q['cues'].append(c)
        a['effects'][1:4]+=z[1:4];a['mix'][1:4]+=z[1:4]
        self.assertEqual(len(P.verify_arrays(q,s,v,a)['cue_scope']),2)
        # Preserve identical mix arithmetic but misassign one source slice.
        a['effects'][2]+=1;a['mix'][2]+=1
        with self.assertRaises(ValueError):P.verify_arrays(q,s,v,a)
    def test_cancelled_clipped_source_and_silent_cue(self):
        # Hypothetical readback buffers only. Two individually saturated
        # sources cancel exactly, so aggregate peak falsely looked safe.
        q,s,v,a=self.fixture();c=copy.deepcopy(q['cues'][0]);c['id']='second';c['cause']['id']='other-contact';c['asset']=dict(c['asset'],id='second-source',sha256='e'*64)
        q['cues'].append(c);s['original'][:]=32767;s['second-source']=np.full((5,1),-32767,dtype='<i2')
        a['effects'][:]=0;a['mix']=v.copy()
        with self.assertRaisesRegex(ValueError,'source slice clips'):L.numerical_mix(q,s,v)
        with self.assertRaisesRegex(ValueError,'source slice clips'):P.verify_arrays(q,s,v,a)
        q,s,v,a=self.fixture();s['original'][:]=0;a['effects'][:]=0;a['mix']=v.copy()
        with self.assertRaisesRegex(ValueError,'silent assigned effect'):L.numerical_mix(q,s,v)
        with self.assertRaisesRegex(ValueError,'silent assigned effect'):P.verify_arrays(q,s,v,a)
    def test_conflicting_reused_asset_identity(self):
        q,s,v,a=self.fixture();c=copy.deepcopy(q['cues'][0]);c['id']='second';c['cause']['id']='other-contact';c['film_samples']=[1,4]
        q['cues'].append(c);a['effects'][1:4]+=np.repeat(s['original'][1:4],2,axis=1);a['mix'][1:4]+=np.repeat(s['original'][1:4],2,axis=1)
        self.assertEqual(len(P.verify_arrays(q,s,v,a)['cue_scope']),2)
        self.assertTrue(np.array_equal(L.numerical_mix(q,s,v)['mix'],a['mix']))
        for key,value in [('version',2),('fp','0'*64),('sha256','f'*64),('version',True)]:
            bad=copy.deepcopy(q);bad['cues'][1]['asset'][key]=value
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'same source ID'):L.numerical_mix(bad,s,v)
            with self.assertRaisesRegex(ValueError,'same source ID'):P.verify_arrays(bad,s,v,a)
    def test_no_media_boundary(self):
        with patch.object(P,'prepare') as pre,patch.object(P.SW,'wav_bytes') as writer:
            with self.assertRaisesRegex(ValueError,'build-only'):P.run_stems(None,None,None,[],approved_media=False)
            with self.assertRaisesRegex(ValueError,'independently authorized current stage'):P.run_stems(None,None,None,[],approved_media=True)
            with self.assertRaisesRegex(ValueError,'independently authorized current stage'):L.execute_authorized(None,None,None,approved_media=True)
            self.assertFalse(P.run_master(None,None,None,[])['release']);pre.assert_not_called();writer.assert_not_called()
if __name__=='__main__':unittest.main()
