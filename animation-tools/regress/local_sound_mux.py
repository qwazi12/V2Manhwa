"""Local v3 mux seam; all fixtures are metadata or arrays, never encoded media."""
import copy,sys,unittest,runpy,tempfile
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'film'),str(R/'studio'),str(R)]
import mux_worker as MW,local_sound_mux as LS
from finish import local_sfx_package as LP
class Tests(unittest.TestCase):
    @staticmethod
    def fixture(spoken=False):
        f=runpy.run_path(str(R/'regress'/'mux_worker.py'))['fixture'];A=list(f());I,M,S,Q,C,V,plan,_,_,mix=A
        I.update(format=LS.FORMAT,sound_mode=LS.MODE)
        if spoken:plan['slots']=[dict(id='narrator',kind='narration',i=[10,20])]
        refs=I['roles'];source={'roles':{k:copy.deepcopy(refs[k]) for k in ('motion','shots','sound_plan')},'source_voice':dict(set={'id':'nar','version':1,'fingerprint':'a'*64,'sha256':'e'*64},audio={'id':'voice-audio','version':1,'fingerprint':'a'*64,'sha256':'f'*64}) if spoken else None}
        plan_pin=dict(id='local-plan',version=1,fingerprint='a'*64,sha256='9'*64);hashes={'effects':'e'*64,'voice':'e'*64,'mix':mix};ev=dict(samples_per_channel=4000,channels=2,sample_rate=48000,rates=[24,48,60],cue_scope=[],voice_slots=[dict(id='narrator',kind='narration',samples=[2000,4000])] if spoken else [],pcm_sha256={'effects':'f'*64,'voice':'f'*64,'mix':'d'*64})
        report=LP.report_data(dict(samples_per_channel=4000,unresolved_editorial=[],attribution_requirements=[]),plan_pin,ev,hashes,source)
        mr=dict(report=copy.deepcopy(refs['sound_report']),plan=plan_pin,mix=copy.deepcopy(refs['mix']),effects=dict(id='effects',version=1,fingerprint='a'*64,sha256='e'*64),voice=dict(id='voice',version=1,fingerprint='a'*64,sha256='e'*64))
        master=dict(format=LS.FORMATS['sound_master'],version=LP.MASTER_RULES,authority='EXACT_APPROVED_LOCAL_SOURCE_PCM_MASTER_INTERNAL_ONLY',mode=LS.MODE,roles=mr,clock=report['clock'],pcm=ev,common_mix=report['common_mix'],source_lineage=source,attribution_requirements=[],listening=dict(signer='reviewer',event='fixture',finding='fixture',key_id='fixture'),report_sha256=refs['sound_report']['sha256'])
        A[7]=report;A[8]=master;return A
    def test_local_three_rates_and_strict_mode(self):
        for spoken in (False,True):
            A=self.fixture(spoken)
            for rate,N in ((24,2),(48,4),(60,5)):
                A[0]['rate']=[rate,1];rows,ns,pcm=MW.expected_rows(*A);self.assertEqual((len(rows),ns,pcm),(N,4000,'d'*64))
        self.assertEqual(MW.mode_from_kinds(LS.KINDS),dict(format=LS.FORMAT,sound_mode=LS.MODE))
        with self.assertRaises(ValueError):MW.mode_from_kinds(dict(LS.KINDS,mix='sound-worker-pcm'))
    def test_local_faults(self):
        for change in (lambda A:A[0].pop('sound_mode'),lambda A:A[7]['source_lineage']['roles']['motion'].update(id='other'),lambda A:A[7]['unresolved_editorial'].append('unresolved'),lambda A:A[8]['common_mix'].update({'60':'a'*64}),lambda A:A[8]['listening'].clear(),lambda A:A[7].pop('attribution_requirements'),lambda A:A[8].update(attribution_requirements=[dict(text='credit',verified_delivery='claimed')]),lambda A:A[8]['roles']['mix'].update(id='foreign'),lambda A:A[7]['evidence']['voice_slots'][0].update(samples=[1999,4000])):
            A=copy.deepcopy(self.fixture(True));change(A)
            with self.assertRaises(ValueError):MW.expected_rows(*A)
    def test_independent_final_protected_narration(self):
        v=np.arange(16,dtype='<i2').reshape(8,2);x=v.copy();proof=dict(original=v,slots=[dict(id='narrator',kind='narration',samples=[2,5])]);self.assertEqual(LS.verify_protected(x,proof,8),3)
        x[3,0]+=1
        with self.assertRaises(ValueError):LS.verify_protected(x,proof,8)
        self.assertEqual(LS.verify_protected(x,dict(original=None,slots=[]),8),0)
    def test_actual_decoder_entry_with_mocked_pcm(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        import final_on_record as FIN
        original=np.arange(16,dtype='<i2').reshape(8,2);decoded=original.copy()
        proof=dict(original=original,slots=[dict(id='n',kind='narration',samples=[2,5])])
        with patch.object(FIN.subprocess,'run',return_value=SimpleNamespace(stdout=decoded.tobytes())),patch.object(FIN,'audio_ticks',return_value=8):
            self.assertEqual(FIN.audio_compare(decoded,'inert-not-media.mov',8,'pcm_s16le',local_voice_proof=proof)[0],8)
        # A forged source mix could itself equal decoded bytes, but cannot
        # satisfy independent original narrator scope after protected change.
        decoded[3,1]+=1
        with patch.object(FIN.subprocess,'run',return_value=SimpleNamespace(stdout=decoded.tobytes())),patch.object(FIN,'audio_ticks',return_value=8):
            with self.assertRaisesRegex(ValueError,'protected original narration'):FIN.audio_compare(decoded,'inert-not-media.mov',8,'pcm_s16le',local_voice_proof=proof)
    def test_local_intent_metadata_mode_exact(self):
        A=self.fixture();I,M,S,Q,C,V,P,D,B,_=A;roles=dict(motion=M,shots=S,render_request=Q,render_candidate=C,rendered=V,sound_plan=P,sound_report=D,sound_master=B,mix={'inert':'no audio'})
        with tempfile.TemporaryDirectory() as t:
            h=Path(t);snap={};ids={};kinds=dict(MW.ROLES,**LS.KINDS)
            def put(k,x):
                p=h/(k+'.json');p.write_bytes(MW.enc(x));ids[k]=k;snap[k]=dict(kind=kinds[k],path=str(p),sha256=MW.sha(p.read_bytes()),version=1,fingerprint='f'*64)
            for k,v in roles.items():
                if k not in ('sound_report','sound_master'):put(k,v)
            def pin(k):return dict(id=k,version=1,fingerprint='f'*64,sha256=snap[k]['sha256'])
            D['source_lineage']['roles']={k:pin(k) for k in ('motion','shots','sound_plan')};D['stems']['mix']['sha256']=snap['mix']['sha256'];D['common_mix']={str(r):snap['mix']['sha256'] for r in (24,48,60)};put('sound_report',D)
            B.update(source_lineage=D['source_lineage'],common_mix=D['common_mix'],report_sha256=snap['sound_report']['sha256']);B['roles']['report']=pin('sound_report');B['roles']['mix']=pin('mix');put('sound_master',B)
            J=MW.intent_from_snapshot(snap,ids,24);self.assertEqual(J['format'],LS.FORMAT);self.assertEqual(J['sound_mode'],LS.MODE)
            snap['mix']['kind']='sound-worker-pcm'
            with self.assertRaises(ValueError):MW.intent_from_snapshot(snap,ids,24)
if __name__=='__main__':unittest.main()
