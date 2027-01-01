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
    def test_exact_registered_successor_handoff(self):
        from finish import sound_master as SM,sound_worker as W
        import gateset as GS
        # Two metadata scopes: a measured step, and no intrinsic cue with
        # exact original narrator timing; neither represents audible output.
        for spoken in (False,True):
            N=48000;R=dict(samples_per_channel=N,unresolved=[],voice_slots=[dict(id='voice',kind='narration',samples=[0,N])] if spoken else [],cues=[] if spoken else [dict(id='step',cause={'id':'contact'},samples=[100,200],asset_pcm_sha256='d'*64)],stems={k:dict(pcm_sha256=x*64) for k,x in [('effects','a'),('voice','b'),('mix','c')]})
            a=dict(version=1,fp='f'*64,sha256='e'*64);m=SimpleNamespace(d={'artifacts':{'report':a}},file=lambda i:Path('/unused/soundtrack.json'));c=SimpleNamespace(m=m,id='report')
            D=dict(roles={'report':SM.pin('report',a)},clock=dict(samples_per_channel=N),pcm=dict(pcm_sha256={k:x['pcm_sha256'] for k,x in R['stems'].items()}),cue_scope=R['cues'],voice_slots=R['voice_slots'])
            F=[] if spoken else [dict(rule='SND-10',verdict='NEEDS REVIEW',observed='independent hearing needed')]
            delegated=[] if spoken else [dict(rule='SND-10',verdict='NOT APPLICABLE',listening_successor={'report':D['roles']['report']})]
            # Use actual route and exact report metadata. Only hypothetical
            # source/PCM replay and soundtrack delegated result are mocked.
            with patch.object(SM,'listening_scope',return_value=({'report':'report','soundtrack':'desc'},D)),patch.object(W.ST,'handoff_listening',return_value=delegated):
                q=W.worker_findings(c,R,{},F);self.assertEqual([x['verdict'] for x in q],['PASS','PASS']);self.assertEqual(q[-1]['listening_successor']['rule'],'SML-02');self.assertEqual(SM.listening_rows(D)[1]['verdict'],'NEEDS REVIEW')
                for fault in ('pcm','clock','cue','unresolved','failure','route'):
                    r=copy.deepcopy(R);d=copy.deepcopy(D);f=copy.deepcopy(F)
                    if fault=='pcm':d['pcm']['pcm_sha256']['mix']='x'*64
                    if fault=='clock':d['clock']['samples_per_channel']-=1
                    if fault=='cue':d['cue_scope']=[dict(id='foreign')]
                    if fault=='unresolved':r['unresolved']=[dict(id='miss',reason='missing')]
                    if fault=='failure':f.append(dict(rule='SND-04',verdict='FAIL',observed='missing cue'))
                    with patch.object(SM,'listening_scope',return_value=({'report':'report','soundtrack':'desc'},d)),patch.object(GS,'routed',return_value=None) if fault=='route' else patch.object(GS,'routed',wraps=GS.routed):
                        out=W.worker_findings(c,r,{},f);self.assertEqual(out[-1]['verdict'],'NEEDS REVIEW')
                        if fault=='failure':self.assertTrue(any(x['verdict']=='FAIL' for x in out))
                other=W.worker_findings(c,R,{},F+[dict(rule='SND-05',verdict='NEEDS REVIEW',observed='unknown onset')]);self.assertTrue(any(x['rule']=='SW-02' and x['verdict']=='NEEDS REVIEW' for x in other))
    def test_exact_protected_voice_onset_separation(self):
        # Numerical mock decoded data, not actual audio or synthesis.
        import soundtrack as ST
        M=dict(format='motion-3',hz=240,samples_n=241,samples=[dict(i=i) for i in range(241)])
        for with_effect in (False,True):
            N=48000;V=np.zeros((N,2),dtype='<i2');E=np.zeros_like(V)
            if with_effect:V[:24000]=500;V[6000:8400]=12000;E[30000:34000]=12000
            else:V[6000:8400]=12000
            P=dict(seconds=1,slots=[dict(kind='narration',i=[0,120 if with_effect else 240])],cues=[dict(id='step',kind='footstep',t=.625,min_db=-45)] if with_effect else [],silences=[])
            Y=(V.astype(np.int32)+E.astype(np.int32)).astype('<i2');x=Y.astype(np.float32)/32768;stems=dict(effects=E,voice=V,mix=Y)
            fx,mask=ST.protected_split(P,M,stems,x,48000);f=ST.heard(P,x,48000,'24',protected=mask,effects=fx)
            self.assertFalse(any(q['rule']=='SND-05' and q['verdict']!='PASS' for q in f))
            self.assertTrue(any(q['rule']=='SND-04' and q['verdict']=='PASS' for q in f),f)
            self.assertTrue(any(q['rule']=='SND-06' and q['verdict']=='PASS' for q in f),f)
            plain=ST.heard(P,x,48000,'24');self.assertTrue(any(q['rule']=='SND-05' and q['verdict']!='PASS' for q in plain))
            bad=copy.deepcopy(stems);bad['effects'][6000]+=1
            with self.assertRaises(ST.Bad):ST.protected_split(P,M,bad,x,48000)
            bad=copy.deepcopy(stems);bad['effects'][6000]=1;bad['voice'][6000]-=1
            with self.assertRaises(ST.Bad):ST.protected_split(P,M,bad,x,48000)
            if with_effect:
                no=V.copy();holes=dict(effects=np.zeros_like(E),voice=V,mix=no);y=no.astype(np.float32)/32768
                fx,mask=ST.protected_split(P,M,holes,y,48000);f=ST.heard(P,y,48000,'24',protected=mask,effects=fx);self.assertTrue(any(q['rule']=='SND-04' and q['verdict']=='FAIL' for q in f))
    def test_exact_native_mix_all_rates_short_and_long(self):
        import soundtrack as ST
        from fractions import Fraction
        # Legal exact common-rate clocks, independently supplied numerical
        # mock decoded arrays only. No WAV, codec, output or synthesis.
        for hz,ticks in ((240,20),(480,480)):
            M=dict(format='motion-3',hz=hz,samples_n=ticks+1,samples=[dict(i=i) for i in range(ticks+1)],events=[])
            T=Fraction(ticks,hz);N=int(T*48000)
            P=dict(format='sound-plan-2',sample_rate=48000,rates=[24,48,60],seconds_exact=[T.numerator,T.denominator],seconds=float(T),motion={'sha256':'a'*64},cues=[],slots=[],silences=[],loudness={'lufs':-18,'tolerance':1})
            ref=dict(path='mix.wav',sha256='a'*64);B=dict(format='soundtrack-1',mix=ref,files=[dict(rate=r,**ref) for r in (24,48,60)])
            x=np.full((N,2),.125,dtype=np.float32)
            self.assertEqual(ST.exact_native_mix_roster(B,P,M),N)
            if ticks==20:self.assertEqual(ST.same_mix(x,x,48000,'24')['verdict'],'FAIL')
            with patch.object(Path,'is_file',return_value=True),patch.object(ST,'sha',return_value=ref['sha256']),patch.object(ST,'decode',return_value=(x,48000)),patch.object(ST,'lufs',return_value=-18.0):
                F=ST.check(B,P,M,Path('/inert'),P['motion']['sha256'],native_exact=True)
            q=[f for f in F if f['rule']=='SND-09'];self.assertEqual([(f['rate'],f['verdict'],f['units']) for f in q],[(str(r),'PASS',[str(r)]) for r in (24,48,60)])
            for r in (24,48,60):
                for fault,y,rate in [('changed',x.copy(),48000),('truncated',x[:-1],48000),('mono',x[:,:1],48000),('rate',x,44100)]:
                    if fault=='changed':y[-1,1]=.25
                    with self.subTest(hz=hz,rate=r,fault=fault):self.assertEqual(ST.exact_native_mix(x,y,48000,rate,str(r),N)['verdict'],'FAIL')
            for fault in ('path','hash','missing','duplicate','foreign-rate','clock'):
                b=copy.deepcopy(B);p=copy.deepcopy(P)
                if fault=='path':b['files'][1]['path']='other.wav'
                if fault=='hash':b['files'][1]['sha256']='b'*64
                if fault=='missing':b['files'].pop()
                if fault=='duplicate':b['files'][1]=b['files'][0]
                if fault=='foreign-rate':b['files'][1]['rate']=30
                if fault=='clock':p['seconds_exact']=[1,3]
                with self.subTest(fault=fault),self.assertRaises(ST.Bad):ST.exact_native_mix_roster(b,p,M)
    def test_exact_native_mix_requested_rate_subsets_and_order(self):
        import soundtrack as ST
        # Native horizon legal for each respective requested delivery rate;
        # 1/24 sec is not on the 60fps grid and must remain legal for 24-only.
        for rates,ticks in [([24],10),([48,60],20),([60,48],20),([60],4)]:
            from fractions import Fraction
            T=Fraction(ticks,240);N=int(T*48000);M=dict(format='motion-3',hz=240,samples_n=ticks+1,samples=[dict(i=i) for i in range(ticks+1)],events=[])
            P=dict(format='sound-plan-2',sample_rate=48000,rates=rates,seconds_exact=[T.numerator,T.denominator],seconds=float(T),motion={'sha256':'a'*64},cues=[],slots=[],silences=[],loudness={'lufs':-18,'tolerance':1})
            ref=dict(path='mix.wav',sha256='a'*64);B=dict(format='soundtrack-1',mix=ref,files=[dict(rate=r,**ref) for r in rates]);x=np.full((N,2),.125,dtype=np.float32)
            self.assertEqual(ST.exact_native_mix_roster(B,P,M),N)
            with patch.object(Path,'is_file',return_value=True),patch.object(ST,'sha',return_value=ref['sha256']),patch.object(ST,'decode',return_value=(x,48000)),patch.object(ST,'lufs',return_value=-18.0):
                F=ST.check(B,P,M,Path('/inert'),P['motion']['sha256'],native_exact=True)
            self.assertEqual([(f['rate'],f['verdict']) for f in F if f['rule']=='SND-09'],[(str(r),'PASS') for r in rates])
            for q in ([],[24,24],[24,30],[True],[24.0]):
                with self.assertRaises(ST.Bad):ST.exact_native_mix_roster(B,dict(P,rates=q),M)
            bad=copy.deepcopy(B);bad['files'].pop()
            with self.assertRaises(ST.Bad):ST.exact_native_mix_roster(bad,P,M)
            if len(rates)>1:
                bad=copy.deepcopy(B);bad['files'].reverse()
                with self.assertRaises(ST.Bad):ST.exact_native_mix_roster(bad,P,M)
if __name__=='__main__':unittest.main()
