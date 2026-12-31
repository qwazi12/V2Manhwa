"""Metadata/mock callback branches only. No waveform synthesis, WAV encoding,
PCM file, codec, process, provider or output media."""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'finish'))
import sound_worker as SW

class Cases(unittest.TestCase):
    def run_mock(self,mode='report',*,bad=False,findings=(),unresolved=()):
        # Inert one-byte sentinel arrays and strings: not audio assets.
        stems={k:np.array([i],dtype=np.uint8) for i,k in enumerate(('effects','voice','mix'))}
        blob=lambda x:b'MOCK-NONMEDIA-'+bytes([int(x[0])])
        R=dict(samples_per_channel=1,motion_sha256='0'*64,cues=[],unresolved=list(unresolved))
        P={'rates':[24,48,60]};M={}
        refs={k:dict(path=k+'.wav',sha256=SW.sha(blob(x)),pcm_sha256=SW.sha(x.astype('<i2').tobytes())) for k,x in stems.items()}
        bundle=dict(format='soundtrack-1',mix={k:v for k,v in refs['mix'].items() if k!='pcm_sha256'},files=[dict(rate=r,path='mix.wav',sha256=refs['mix']['sha256']) for r in P['rates']])
        got=copy.deepcopy(R);got.update(stems=refs,soundtrack_sha256=SW.sha(SW.enc(bundle)),soundtrack_findings=[dict(rule=f['rule'],verdict=f['verdict'],entity=f.get('entity'),observed=f['observed']) for f in findings],status='FAIL' if any(f['verdict']=='FAIL' for f in findings) else 'NEEDS REVIEW')
        data={k+'.wav':blob(x) for k,x in stems.items()};data['soundtrack.json']=SW.enc(bundle);data['sound-worker-report.json']=SW.enc(got)
        if bad:data['effects.wav']=b'changed sentinel'
        c=SimpleNamespace(file=Path('/unused/effects.wav' if mode=='pcm' else '/unused/sound-worker-report.json'))
        with patch.object(SW,'_snapshot',return_value={}),patch.object(SW,'from_inputs',return_value=(stems,copy.deepcopy(R),P,M)),patch.object(SW,'wav_bytes',side_effect=blob),patch.object(SW,'steady',side_effect=lambda p:data[Path(p).name]),patch.object(SW.ST,'check',return_value=list(findings)):
            return SW.pcm_gate(c) if mode=='pcm' else SW.gate(c)
    def test_pcm_callback_match(self):self.assertEqual(self.run_mock('pcm')[0]['verdict'],'PASS')
    def test_pcm_callback_mismatch(self):self.assertEqual(self.run_mock('pcm',bad=True)[0]['verdict'],'FAIL')
    def test_report_callback_match(self):
        R=self.run_mock();self.assertEqual({x['rule']:x['verdict'] for x in R},{'SW-01':'PASS','SW-04':'NEEDS REVIEW'})
    def test_report_callback_mismatch(self):self.assertEqual(self.run_mock(bad=True)[0]['verdict'],'FAIL')
    def test_soundtrack_review_preserved(self):
        R=self.run_mock(findings=[dict(rule='SND-X',verdict='NEEDS REVIEW',observed='mock unresolved')]);self.assertEqual(next(r for r in R if r['rule']=='SW-02')['verdict'],'NEEDS REVIEW')
    def test_soundtrack_fail_preserved(self):
        R=self.run_mock(findings=[dict(rule='SND-X',verdict='FAIL',observed='mock failure')]);self.assertEqual(next(r for r in R if r['rule']=='SW-02')['verdict'],'FAIL')
    def test_unresolved_report_review(self):
        R=self.run_mock(unresolved=[dict(id='missing',reason='mock unsupported')]);self.assertEqual(next(r for r in R if r['rule']=='SW-03')['verdict'],'NEEDS REVIEW');self.assertEqual(next(r for r in R if r['rule']=='SW-04')['verdict'],'NEEDS REVIEW')
if __name__=='__main__':unittest.main()
