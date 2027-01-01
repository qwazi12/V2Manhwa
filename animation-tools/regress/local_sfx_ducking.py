"""Pure metadata and inert numeric-array controls. No audio files/codec/keys."""
import copy,sys,unittest,tempfile
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import local_sfx_ducking as D,sound_assets as A,sound_editorial as E,local_sfx_mix as L
from manifest import Manifest

def pin(i,c):return dict(id=i,version=1,fp=c*64,sha256=c*64)
def vp(i,c):return dict(id=i,version=1,fingerprint=c*64,sha256=c*64)
def fixture(k=0):
    N=12000;slots=[dict(id='narration:original',kind='narration',samples=[3000,6600],speaker=None,status='SUPPLIED_SOURCE_VOICE_REQUIRED')]
    a,b=(3600,4600) if not k else (1000,8400)
    kind='footstep' if not k else 'slide';mat='stone' if not k else 'wood'
    cause=dict(type='contact',id='guard-sole' if not k else 'clerk-shoe',i=a//200,phase='acquire')
    c=dict(id=kind+':'+cause['id'],kind=kind,actor='guard' if not k else 'clerk',material=mat,cause=cause,native_i=a//200,samples=[a,b],voice_overlap=[slots[0]['id']],reasons=[D.VOICE_REASON],status='HOLD')
    source=dict(id='e01',actor=c['actor'],family='footsteps',native_window=[0,60],candidate_cues=[c['id']],status='HOLD')
    ed=dict(format=E.FORMAT,version=E.RULES,authority='SOURCE_AND_NATIVE_EDITORIAL_WORK_ORDERS_ONLY',samples_per_channel=N,scope=[0,60],sample_rate=48000,rates=[24,48,60],cues=[c],voice_slots=slots,source_events=[source],unlinked_native_cues=[],object_events=[],environment=[dict(field='place_acoustics',id='room')],parents={'shots':dict(pin('shots','a'),kind='shot-plan')})
    asset=dict(id='asset',blob=pin('asset-source','b'),rights=pin('rights','c'),material=mat,issues=[],measured_pcm=dict(samples_per_channel=b-a+100,channels=1 if not k else 2),onset_sample=100,duration_samples=b-a+100,rights_record=dict(format='local-sfx-rights-1',asset_sha256='b'*64,attribution=None,proof=pin('proof','d')))
    asset['class']=kind;asset['attribution_requirement']=A.attribution_record(asset);assets={'asset':asset};bindings=A.bind(ed,assets,[dict(cue=c['id'],asset='asset',asset_offset_samples=100)])
    arc={x:vp(x,h) for x,h in zip(('text','audio','words','scope','plan'),'ef123')}
    voice_scope=dict(shot_plan=vp('shots','a'),narration_set=vp('set','4'),narration_audio=arc['audio'],archive_sources=arc,timing_sha256='5'*64,slots_sha256=D.sha(slots),samples_per_channel=N)
    policy=dict(format='fixed-protected-duck-q15-1',outside_q15=16384,protected_q15=1024 if not k else 2048,guard_samples=960,ramp_samples=960,min_voice_to_fx_energy_ratio=16,zero_voice_fx_peak=512,max_mix_peak=30000)
    voice=np.zeros((N,2),dtype='<i2');voice[3000:6600]=[6000,7000] if not k else [8000,9000]
    z=np.full((asset['duration_samples'],asset['measured_pcm']['channels']),1600 if not k else 12000,dtype='<i2')
    return ed,assets,bindings,voice_scope,policy,{'asset-source':z},voice

class Cases(unittest.TestCase):
    def test_two_exact_optional_controls(self):
        for k in (0,1):
            ed,assets,bindings,v,p,s,V=fixture(k);P=D.source_candidate(ed,assets,bindings,v,p)
            self.assertFalse(P['production_eligible']);self.assertFalse(P['media_authorized']);self.assertEqual(P['cues'][0]['asset_samples'][0],100)
            # Existing strict local candidate MUST remain blocked: no change
            # to source binding or generic overlap permission.
            default=dict(format=A.FORMAT,authority='LOCAL_BYTES_AND_EDITORIAL_CANDIDATES_ONLY',sample_rate=48000,samples_per_channel=len(V),rates=[24,48,60],catalog=list(assets.values()),bindings=bindings,attribution_requirements=[],unresolved=[])
            with self.assertRaisesRegex(ValueError,'speech overlap|unresolved source'):L.plan_data(default,ed)
            r=D.numerical_candidate(P,s,V);proof=D.verify_arrays(P,s,V,r)
            self.assertTrue(np.array_equal(r['voice'],V));self.assertEqual(proof['original_voice_pcm_sha256'],D.SM.pcm_hash(V))
            self.assertTrue(np.array_equal(r['mix'].astype(np.int32),r['voice'].astype(np.int32)+r['effects_ducked'].astype(np.int32)))
            g,mask=D.envelope(P,0,len(V));self.assertTrue(np.all(g[3000:6600]==p['protected_q15']));self.assertTrue(np.all(g[2040:7560]==p['protected_q15']))
            self.assertGreater(g[1080],g[2000]);self.assertLess(g[7600],g[9000])
            a,b=P['cues'][0]['film_samples'];self.assertTrue(np.all(r['effects_raw'][a:b]==s['asset-source'][100:100+b-a]));self.assertFalse(np.any(r['effects_raw'][:a]));self.assertFalse(np.any(r['effects_raw'][b:]))
            self.assertLessEqual(proof['max_abs_pcm16']['mix'],p['max_mix_peak']);self.assertGreater(proof['protected_blocks'],0)
            self.assertEqual(proof['protected_samples'],3600);self.assertFalse(proof['production_eligible'])
            print(k,P['cues'][0]['kind'],'protected',proof['protected_samples'],'peak',proof['max_abs_pcm16'],'ratio',proof['worst_nonzero_voice_to_effect_energy_ratio'])
    def test_faults_no_masking_or_late_cue(self):
        ed,assets,bindings,v,p,s,V=fixture(1);P=D.source_candidate(ed,assets,bindings,v,p)
        for fault in ('other hold','late','shift','voice map','foreign voice','source actor','unknown air','wrong material','wrong onset','credit','unsafe gain'):
            E0,A0,B0,V0,p0=copy.deepcopy((ed,assets,bindings,v,p))
            if fault=='other hold':E0['cues'][0]['reasons'].append('unmeasured material')
            elif fault=='late':E0['cues'][0]['samples'][1]=12001
            elif fault=='shift':E0['cues'][0]['samples'][0]+=200
            elif fault=='voice map':E0['cues'][0]['voice_overlap']=[]
            elif fault=='foreign voice':V0['shot_plan']['sha256']='9'*64
            elif fault=='source actor':E0['source_events'][0]['actor']='foreign'
            elif fault=='unknown air':E0['environment'].append(dict(field='wind_state',id='weather'))
            elif fault=='wrong material':A0['asset']['material']='steel'
            elif fault=='wrong onset':B0[0]['asset_samples'][0]=0
            elif fault=='credit':
                A0['asset']['rights_record']['attribution']='Required credit';A0['asset']['attribution_requirement']=A.attribution_record(A0['asset']);B0[0]['attribution_requirement']=A0['asset']['attribution_requirement']
            else:p0['protected_q15']=32768
            with self.subTest(fault=fault),self.assertRaises(ValueError):D.source_candidate(E0,A0,B0,V0,p0)
        r=D.numerical_candidate(P,s,V)
        for kind in ('voice','mix','effects_raw','effects_ducked'):
            bad={k:z.copy() for k,z in r.items()};bad[kind][4000,0]+=1
            with self.assertRaises(ValueError):D.verify_arrays(P,s,V,bad)
        for fault in ('clip source','voice loss outside','mix headroom','speech masking','digital zero channel'):
            a={k:z.copy() for k,z in s.items()};vv=V.copy()
            if fault=='clip source':a['asset-source'][100]=32767
            elif fault=='voice loss outside':vv[0]=20
            elif fault=='mix headroom':vv[3000:6600]=29999
            elif fault=='speech masking':vv[3000:6600]=100
            else:vv[3000:6600,1]=0
            with self.subTest(fault=fault),self.assertRaises(ValueError):D.numerical_candidate(P,a,vv)
        # Even a resealed numeric intent cannot move a cue off its native onset.
        bad=copy.deepcopy(P);bad['cues'][0]['film_samples'][0]+=200;bad['cues'][0]['film_samples'][1]+=200
        with self.assertRaisesRegex(ValueError,'native cue onset'):D.verify_arrays(bad,s,V,r)
    def test_no_unsigned_or_missing_decision_as_authority(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();m=Manifest(root/'manifest.json','inert metadata negative')
            path=root/'sound.json';path.write_text('{}');m.register('sound','sound-plan',path.name)
            out=root/D.PATH;out.write_text('{}');m.register('intent',D.KIND,out.name,parents=['sound'],draft=True)
            with self.assertRaisesRegex(ValueError,'missing separate owner/reviewer'):
                D.from_live(m,['sound'])
            self.assertEqual(D.gate(SimpleNamespace(m=m,id='intent',file=out))[0]['verdict'],'FAIL')
            fake=dict(rule='DUCK-OWNER',verdict='PASS',observed='unsigned inert negative only',payload={})
            m.record('sound',D.OWNER,'PASS',[fake],D.RULES)
            with self.assertRaisesRegex(ValueError,'invalid exact intent signer'):
                D.signed(m,'sound',D.OWNER,'owner',fake)
            self.assertEqual(D.gate(SimpleNamespace(m=m,id='intent',file=out))[0]['verdict'],'FAIL')
            self.assertFalse(D.stage(None,None,None,[],[],None,None,code_only=True)['media_authorized'])
            with self.assertRaises(ValueError):D.stage(None,None,None,[],[],out,None,code_only=True)
            with self.assertRaisesRegex(ValueError,'must remain diagnostic'):
                decl=dict(id='intent',kind=D.KIND,path=D.PATH)
                D.stage(None,None,{'stages':[dict(run=['{py}',D.COMMAND,D.MODE],diagnostic=False,makes=[decl])]},[],[],out,decl,code_only=False)
    def test_desk_builds_unsigned_request_no_manual_json(self):
        ed,assets,bindings,v,p,s,V=fixture(1);a=assets['asset']
        # Documentary fields are inert metadata, not a source licence.
        a.update(supplied_by='original fixture',original_locator='local fixture',acquired_on='2026-12-31')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();m=Manifest(root/'manifest.json','inert desk test')
            i=root/'inventory.json';i.write_text('{}');m.register('inventory','data',i.name)
            with patch.object(D,'desk_inventory',return_value=(m,['native'],ed,assets)),patch.object(A,'verify_source_reviews',side_effect=ValueError('missing actual approved source')):
                options=D.desk_options(m,[],'inventory');self.assertEqual(options['choices'][0]['options'][0]['status'],'HOLD_SOURCE_RIGHTS_OR_INDEPENDENT_LISTENING')
            ed['environment'].append(dict(field='wind_state',id='unknown'))
            with patch.object(D,'desk_inventory',return_value=(m,['native'],ed,assets)),patch.object(A,'verify_source_reviews',side_effect=AssertionError('unsupported cue must not inspect source rights')):
                options=D.desk_options(m,[],'inventory');self.assertTrue(options['source_obligations_held']);self.assertEqual(options['choices'][0]['options'],[])
            ed['environment'].pop()
            # Verify exact request construction only; the live signer/readback
            # function is intentionally mocked, never treated as actual approval.
            fake=dict(payload=dict(carrier=vp('sound','a')))
            with patch.object(D,'desk_inventory',return_value=(m,['native'],ed,assets)),patch.object(D,'unsigned_intent',return_value=fake) as call:
                got=D.prepare_choices(m,[],'inventory',[dict(cue=ed['cues'][0]['id'],asset='asset')],p)
                self.assertEqual(got['request']['assignments'][0]['asset_offset_samples'],a['onset_sample'])
                self.assertEqual(set(got['source_ids']),{'native','asset-source','rights','proof'});self.assertFalse(got['media_authorized'])
                self.assertEqual(call.call_args.args[2],got['request'])
                with self.assertRaises(ValueError):D.prepare_choices(m,[],'inventory',[],p)
    def test_ordinary_route_diagnostic_only_authorized_readback(self):
        import run
        from studio import media_authority as MA
        import production_contract as PC
        from studio import policy,gateset
        dec=dict(id='duck',kind=D.KIND,path=D.PATH)
        st=dict(id='optional-duck',run=['{py}',D.COMMAND,D.MODE],inputs=['sound'],diagnostic=True,makes=[dec])
        self.assertEqual(run.coordinator_mode(st),D.MODE)
        self.assertTrue(run.media_stage(st));self.assertIn(D.MODE,run.PRIVATE_GATE_READ_MODES)
        self.assertEqual(MA.roster({'stages':[st]},['optional-duck'],run.coordinator_mode,run.MEDIA_MODES)[0]['mode'],D.MODE)
        for change in (dict(diagnostic=False),dict(guard_inputs=['other']),dict(makes=[dict(dec,path='not-duck.json')])):
            with self.assertRaises(ValueError):run.coordinator_mode(dict(st,**change))
        with self.assertRaisesRegex(ValueError,'code-only'):
            run.coordinator_call(D.MODE,None,{'stages':[st]},[],[],None,declared=dec)
        with self.assertRaisesRegex(ValueError,'independently signed'):
            run.coordinator_call(D.MODE,None,{'stages':[st]},[],[],None,declared=dec,approved_media=True)
        self.assertIn('duck-intent',policy.POLICY['gates'][D.KIND]);self.assertIn('duck-intent',gateset.ROUTES[D.KIND])
if __name__=='__main__':unittest.main()
