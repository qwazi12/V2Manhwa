"""Future global PCM route metadata mapping/refusal controls only.
No audio arrays, file reads, sound generation, media or actual signatures.
"""
import copy,sys,unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_global_audio_mix as M
from regress.scene_global_audio_production import fixture,pin
class Tests(unittest.TestCase):
    def test_two_source_mappings(self):
        for n in (0,1):
            for spoken in (False,True):
                q=M.A.source_scope(*fixture(n,spoken));p=M.selected_pcm(q);self.assertEqual(len(p),2+spoken)
                self.assertTrue(M.roles(M.PCM,[M.A.KIND]+[x['kind'] for x in p]));self.assertTrue(M.roles(M.MASTER,[M.A.KIND,M.PCM]))
                self.assertEqual(M.selected_check(q,p),p)
                for f in ('missing','order','stale','duplicate'):
                    z=copy.deepcopy(p)
                    if f=='missing':z.pop()
                    elif f=='order':z.reverse()
                    elif f=='stale':z[0]['version']+=1
                    else:z.append(z[0])
                    self.assertRaises(ValueError,M.selected_check,q,z)
                N=q['global_samples'][1];d=Fraction(N,48000);pp=pin('pcm',M.PCM);ap=pin('admission',M.A.KIND)
                pcm=dict(raw_sha256=pp['sha256'],pcm_sha256='c'*64,channels=2,rate=48000,width=2,samples_per_channel=N,duration=[d.numerator,d.denominator])
                review=dict(sample_scope=[0,N],decision='ACTUAL_FULL_MIX_INDEPENDENTLY_LISTENED_AND_EXACT_SOURCE_SYNC_CONFIRMED',scenes=[dict(scene=s['scene'],global_samples=s['global_samples'],local_effects_master=s['local_effects_master'],decision='ACTUAL_SCENE_CAUSAL_SOUND_AND_AUDIO_SCOPE_CONFIRMED',observed='Inert metadata control only.') for s in q['scenes']],cuts=[dict(cut=c['cut'],global_sample=c['global_sample'],decision='ACTUAL_SOURCE_HARD_BOUNDARY_SOUND_NO_CARRY_CONFIRMED',observed='Inert metadata control only.') for c in q['cuts']],original_narrator=dict(original_narrator=q['original_narrator']['original_narrator'],decision='ORIGINAL_NARRATOR_ONCE_EXACT_AND_REVIEWED_SOURCE_MEANING_CONFIRMED',observed='Inert metadata control only.') if spoken else None,observed='Inert full review shape only, no actual listening.')
                t=dict(event='fixture',by='fixture',key_id='fixture',evidence_sha256='e'*64)
                w=M.listening_witness(q,ap,pcm,pp,t,review);self.assertEqual(w['witness']['pcm'],pp);self.assertEqual(w['witness']['source_event'],q['source_event'])
                for f in ('clock','cut','scene','narrator','pcm'):
                    a,b=copy.deepcopy((pcm,review))
                    if f=='clock':b['sample_scope'][1]+=1
                    elif f=='cut':b['cuts'][0]['global_sample']+=1
                    elif f=='scene':b['scenes'].reverse()
                    elif f=='narrator':b['original_narrator']=None if spoken else {}
                    else:a['raw_sha256']='f'*64
                    with self.subTest(f=f):self.assertRaises(ValueError,M.listening_witness,q,ap,a,pp,t,b)
    def test_no_scope(self):
        for mode in M.MODES:
            with patch.object(M.TREE,'selected_tree',side_effect=AssertionError('private source read')) as tree,patch.object(M.PC,'exact',side_effect=AssertionError('private source read')) as exact,patch.object(M.SM,'read',side_effect=AssertionError('private bytes accessed')) as raw,patch.object(M.SM,'pcm',side_effect=AssertionError('PCM decode')) as decode,patch.object(M.SW,'wav_bytes',side_effect=AssertionError('WAV write')) as write:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64,parents=[],guard_parents=[])}}),id='x',project={},root=None)
                self.assertEqual(M.gate(c)[0]['verdict'],'NEEDS REVIEW')
                self.assertRaises(ValueError,M.stage_metadata,c.m,None,{},[],[],None,M.declaration(mode,'x'),mode=mode,approved_media=True)
                self.assertRaises(ValueError,M.compose,c.m,{},M.declaration(M.PCM,'x'),{}, {}, [])
                for fn in (tree,exact,raw,decode,write):fn.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
