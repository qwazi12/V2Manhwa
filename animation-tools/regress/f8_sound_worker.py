"""Original synthetic event/PCM controls; no source voice/music or actual film."""
import copy,json,sys,tempfile,unittest,subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'finish'))
import sound_worker as SW
import f5_narration as FN
from manifest import Manifest
import policy as PL,gateset as GS

def fixture(calm=True,events=True,spoken=False):
    N=481; hz=240; M=dict(format='motion-3',hz=hz,samples_n=N,basis='rh-yup-m',skeletons={'actor':dict(sha256='f'*64)},samples=[dict(i=i,actors={'actor':dict(joints={'Lfoot':[i/hz,0,0]})}) for i in range(N)],presence={},surfaces=[dict(id='floor',material='stone')],objects=[],contacts=[],events=[])
    if events:
        M['contacts']=[dict(id='plant',a=dict(actor='actor',part='Lfoot',patch='Lsole'),b=dict(object='floor',surface='floor'),mode='plant',i=dict(approach=230,acquire=240,release=260)),dict(id='hold',a=dict(actor='actor',part='Lfoot'),b=dict(object='floor',surface='floor'),mode='grip',i=dict(approach=350,acquire=360,release=390))]
        M['events']=[dict(id='impact',kind='impact',actor='actor',i=[300,302])]
    S=dict(format='shots-1',shots=[dict(id='s1',i=[0,480])],narration=[dict(id='n1',text='A boy',i=[0,200]),dict(id='n2',text='runs home',i=[200,480])] if spoken else [],dialogue=[])
    W=dict(format='wind-1',spans=[dict(id='all',i=[0,480],speed=0.0 if calm else 4.0,direction=[1,0,0])]); raw=SW.enc(W);src=dict(id='synthetic',version='1',commit='a'*40,sha256=SW.sha(raw));C=dict(format=SW.SP.WA.CONTRACT,source=src,motion_sha256=SW.SP.WA.digest(M),units='m/s',basis='rh-yup-m',hz=hz,samples_n=N,span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[]);pin=dict(format='wind-adapter-pin-1',pin=dict(source=src,contract_sha256=SW.SP.WA.digest(C)));wind=dict(raw=raw,pin=pin['pin'],contract=C)
    P=SW.SP.build(M,S,wind,{},SW.sha(SW.enc(M)));A=dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',effects=True,reason='original synthetic test');return M,S,W,C,pin,wind,P,A

def snapshot(base,spoken=False,calm=True,events=True):
    M,S,W,C,pin,wind,P,A=fixture(calm,events,spoken); m=Manifest(base/'manifest.json',project='synthetic');D={}
    if spoken:
        from finish import shot_plan as SH
        parts=list(FN.fixture());audio=SW.wav_bytes(np.zeros((96000,2),np.int16));parts[1]=audio;data,hashes=FN.pack(*parts)
        al=SW.AL.align(*data,hashes,M['hz']);S['version']=SH.VERSION
        S['shots']=[dict(id=r['id'],i=r['native_range']) for r in al['shots']]
        S['narration']=SH.aligned_slots(S['shots'],al,SH.MotionClock.from_motion(M));S['narration_timing_sha256']=SH.W.sha(SH.canon(al))
        P=SW.SP.build(M,S,wind,{},SW.sha(SW.enc(M)))
    def put(i,k,value,parents=(),ext='.json'):
        b=value if isinstance(value,bytes) else SW.enc(value);p=base/(i+ext);p.write_bytes(b);a=m.register(i,k,p.name,parents=parents);D[i]=dict(path=str(p),sha256=a['sha256'],version=a['version'],fingerprint=a['fp'],kind=k,parents=a['parents']);return b
    for i,k,v in [('motion','motion',M),('shots','shot-plan',S),('wind','data',W),('contract','data',C),('pin','data',pin),('intent','audio-intent',A)]:put(i,k,v)
    put('soundplan','sound-plan',P,['motion','shots','wind','contract','pin'])
    if spoken:
        for k,b in zip(('text','audio','words','scope','plan'),data):put(k,'narration-source-audio' if k=='audio' else 'data',b,ext='.wav' if k=='audio' else '.txt' if k=='text' else '.json')
        put('narration','narration',dict(format='narration-set-1',**hashes),['text','audio','words','scope','plan'])
    return m,D

class Cases(unittest.TestCase):
    def calc(self,calm=True,events=True,spoken=False,voice=None):
        M,S,W,C,pin,wind,P,A=fixture(calm,events,spoken);return SW.compute(P,M,S,SW.sha(SW.enc(M)),wind,{},A,voice)
    def test_effect_onset_and_no_grip(self):
        X,R=self.calc();self.assertTrue(np.all(X['effects'][:48000]==0));self.assertTrue(np.any(X['effects'][48000:52800]));self.assertTrue(np.all(X['effects'][72000:]==0));self.assertEqual(next(c for c in R['cues'] if c['kind']=='grip')['status'],'UNRESOLVED');self.assertEqual(R['rates'],[24,48,60]);self.assertEqual(len(X['mix']),96000)
    def test_deterministic(self):
        A,R=self.calc();B,Q=self.calc();self.assertEqual(SW.enc(R),SW.enc(Q));self.assertEqual(SW.wav_bytes(A['mix']),SW.wav_bytes(B['mix']))
    def test_true_calm_silent(self):
        A,R=self.calc(events=False);self.assertFalse(np.any(A['mix']));self.assertFalse(R['cues'])
    def test_wind_one_continuous_bed(self):
        A,R=self.calc(calm=False,events=False);self.assertEqual(len(R['cues']),1);self.assertEqual(R['cues'][0]['samples'],[0,96000]);self.assertTrue(np.any(A['effects']))
    def test_voice_protected(self):
        V=np.zeros((96000,2),np.int16);V[40000:60000]=1234;A,R=self.calc(spoken=True,voice=V);self.assertTrue(np.array_equal(A['mix'],V));self.assertTrue(np.any(A['effects']));self.assertTrue(any(c.get('mix')=='WITHHELD_PROTECTED_VOICE' for c in R['cues']))
    def test_missing_voice(self):
        A,R=self.calc(spoken=True);self.assertFalse(np.any(A['voice']));self.assertTrue(any(x['id']=='voice' for x in R['unresolved']))
    def test_forged_cue(self):
        M,S,W,C,pin,wind,P,A=fixture();P['cues'][0]['i']-=1;self.assertRaises(SW.Refused,SW.compute,P,M,S,SW.sha(SW.enc(M)),wind,{},A)
    def test_stale_plan(self):
        M,S,W,C,pin,wind,P,A=fixture();self.assertRaises(SW.Refused,SW.compute,P,M,S,'0'*64,wind,{},A)
    def test_no_implicit_calm(self):
        M,S,W,C,pin,wind,P,A=fixture();P=SW.SP.build(M,S,None,{},SW.sha(SW.enc(M)));self.assertRaises(SW.Refused,SW.compute,P,M,S,SW.sha(SW.enc(M)),None,{},A)
    def test_standalone_build_retired(self):
        # Former standalone integration test produced WAVs directly. That
        # entry path is retired; verify immediate refusal before reading the
        # alleged snapshot or creating any output, even for old CLI shape.
        import runpy
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);never=p/'missing-snapshot.json';out=p/'never'
            with patch.object(sys,'argv',[str(SW.HERE/'sound_worker.py'),'build',str(never),str(out)]),self.assertRaisesRegex(SystemExit,'Standalone sound build is retired'):
                runpy.run_path(str(SW.HERE/'sound_worker.py'),run_name='__main__')
            self.assertFalse(never.exists());self.assertFalse(out.exists())
    def test_real_runner_code_closure_input(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d).resolve();m,D=snapshot(base);p=base/'worker.py';p.write_text('# synthetic closure input, not executed');a=m.register('code','code','worker.py');D['code']=dict(path=str(p),sha256=a['sha256'],version=a['version'],fingerprint=a['fp'],kind='code',parents=[]);self.assertEqual(SW.from_inputs(D)[1]['samples_per_channel'],96000)
    def test_exact_narration_registered(self):
        with tempfile.TemporaryDirectory() as d:
            m,D=snapshot(Path(d).resolve(),spoken=True);S,R,P,M=SW.from_inputs(D);self.assertTrue(R['source_voice']['sha256']);self.assertFalse(np.any(S['voice']));self.assertTrue(any(c.get('mix')=='WITHHELD_PROTECTED_VOICE' for c in R['cues']));D['audio']['sha256']='f'*64;self.assertRaises(SW.Refused,SW.from_inputs,D)
if __name__=='__main__':unittest.main(verbosity=2)
