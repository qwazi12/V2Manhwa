"""Metadata-only actual worker entry replay with inert archive bytes + mocked
alignment/voice readback and mixer. Never writes or creates valid media."""
import copy,sys,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT/'finish'),str(ROOT)]
from finish import shot_plan as SH,sound_worker as SW
from manifest import Manifest
from f8_sound_worker import fixture

def setup(home,fault=None):
    M,S,W,C,wp,wind,P,A=fixture(calm=True,events=False,spoken=True)
    al=dict(format='narration-aligned-timing-1',hz=[240,1],samples_n=481,duration=[2,1],shots=[dict(id='a',native_range=[0,240],word_range=[0,1]),dict(id='b',native_range=[240,480],word_range=[1,2])],
        words=[dict(i=0,text='first',shot_id='a',time=[[1,4],[1,2]]),dict(i=1,text='second',shot_id='b',time=[[5,4],[3,2]])])
    S=dict(format=SH.FORMAT,version=SH.VERSION,shots=[dict(id='a',i=[0,240]),dict(id='b',i=[240,480])],dialogue=[],narration_timing_sha256=SH.W.sha(SH.canon(al)))
    S['narration']=SH.aligned_slots(S['shots'],al,SH.MotionClock.from_motion(M))
    if fault=='narrow':S['narration'][0]['i']=[60,240]
    elif fault=='merge':S['narration']=[dict(id='narration:a',i=[0,480],text='first second')]
    elif fault=='stale':S['narration_timing_sha256']='f'*64
    elif fault=='other-cut':S['shots'][0]['i'][1]=250;S['shots'][1]['i'][0]=250
    elif fault=='duration':al['duration']=[199,100];S['narration_timing_sha256']=SH.W.sha(SH.canon(al))
    elif fault=='crossword':al['words'][0]['time'][1]=[5,4];S['narration_timing_sha256']=SH.W.sha(SH.canon(al))
    P=SW.SP.build(M,S,wind,{},SW.sha(SW.enc(M)))
    m=Manifest(home/'manifest.json',project='metadata-only-narration-cut');D={}
    def put(i,k,d,parents=(),suffix='.json'):
        b=d if isinstance(d,bytes) else SW.enc(d);f=home/(i+suffix);f.write_bytes(b);r=m.register(i,k,f.name,parents=parents)
        D[i]=dict(path=str(f),kind=k,version=r['version'],fingerprint=r['fp'],sha256=r['sha256'],parents=r['parents'],draft=False)
        return r['sha256']
    for i,k,d in [('motion','motion',M),('shots','shot-plan',S),('wind','data',W),('contract','data',C),('pin','data',wp),('intent','audio-intent',A)]:put(i,k,d)
    put('plan','sound-plan',P,['motion','shots','wind','contract','pin'])
    keys=('text','audio','words','scope','plan')
    # Not actual PCM and never parsed as audio: exact bytes exist only to
    # exercise registered role identity before the mocked read path.
    hashes={}
    for k in keys:
        i='archive-'+k;hashes[k]=put(i,'narration-source-audio' if k=='audio' else 'data',('inert-'+k).encode(),suffix='.txt' if k!='audio' else '.bin')
    put('narration','narration',dict(format='narration-set-1',**hashes),['archive-'+k for k in keys])
    return D,al

class Tests(unittest.TestCase):
    def test_worker_exact_aligned_cut_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            D,al=setup(Path(tmp).resolve());voice=object()
            with patch.object(SW.AL,'align',return_value=al),patch.object(SW,'wav_read',return_value=voice) as r,patch.object(SW,'compute',return_value=({},{})) as compute:
                out=SW.from_inputs(D)
                self.assertEqual(out[1]['source_voice']['aligned_sha256'],SW.sha(SW.enc(al)))
                r.assert_called_once();compute.assert_called_once();self.assertIs(compute.call_args.args[-1],voice)
    def test_worker_refuses_shifted_or_cross_cut_before_audio(self):
        for fault in ('narrow','merge','stale','other-cut','duration','crossword','raw-shot-role'):
            with tempfile.TemporaryDirectory() as tmp:
                D,al=setup(Path(tmp).resolve(),fault)
                if fault=='raw-shot-role':D['shots']['kind']='data'
                with patch.object(SW.AL,'align',return_value=al),patch.object(SW,'wav_read',side_effect=AssertionError('must refuse before PCM read')) as r,patch.object(SW,'compute',side_effect=AssertionError('no synthesis')) as comp:
                    with self.subTest(fault=fault),self.assertRaises(ValueError):SW.from_inputs(D)
                    r.assert_not_called();comp.assert_not_called()
if __name__=='__main__':unittest.main()
