"""Pure metadata + mock input PCM buffer checks. No WAV creation, generation,
codec, FFmpeg or media writes. All numeric buffers are hypothetical readbacks.
"""
import copy,sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'finish'));import sound_master as SM

def fixture(spoken=False):
    N=48000;M=dict(format='motion-3',hz=240,samples_n=241,samples=[dict(i=i) for i in range(241)],contacts=[dict(id='plant',i={'acquire':60})],events=[])
    c=dict(id='step',kind='footstep',i=60,t_exact=[1,4],event='plant',cause=dict(type='contact',id='plant',i=60,phase='acquire'),source=dict(seconds_min=.1));slots=[dict(id='n1',kind='narration',i=[120,240],text='original source words')] if spoken else []
    P=dict(format='sound-plan-2',sample_rate=48000,rates=[24,48,60],seconds_exact=[1,1],motion={'sha256':'a'*64},cues=[c],unheard=[],slots=slots)
    E=np.zeros((N,2),dtype='<i2');E[12000:16800]=23;V=np.zeros_like(E)
    if spoken:V[24000:48000]=17
    Y=(E.astype(np.int32)+V.astype(np.int32)).astype('<i2');z=dict(id='step',kind='footstep',cause=c['cause'],requested_samples=[12000,16800],samples=[12000,16800],status='PROPOSED_PROCEDURAL',mix='INCLUDED_DRAFT',asset_offset_samples=0,asset_pcm_sha256=SM.sha(E[12000:16800,0].tobytes()))
    F=[dict(rule=q,verdict='PASS',observed=f'mock [{r}]') for q in ('SND-01','SND-02','SND-07','SND-09') for r in (24,48,60)]+[dict(rule='SND-03',verdict='PASS',observed='mock exact cues')]
    S=dict(format='sound-worker-report-1',status='NEEDS REVIEW',authority='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE',unresolved=[],plan_sha256=SM.sha(SM.enc(P)),motion_sha256='a'*64,samples_per_channel=N,sample_rate=48000,channels=2,rates=[24,48,60],unheard=[],soundtrack_findings=F,voice_slots=[dict(id='n1',kind='narration',samples=[24000,48000])] if spoken else [],cues=[z]);A=dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',effects=True,reason='synthetic mock metadata only')
    return M,P,S,A,E,V,Y

class Cases(unittest.TestCase):
    def test_wordless_exact_control(self):
        M,P,R,A,E,V,Y=fixture();N,S,C=SM.report_scope(M,P,R,A);d=SM.pcm_evidence(N,S,C,E,V,Y);self.assertEqual(d['samples_per_channel'],48000);self.assertEqual(d['isolated_cue_assets'],1);self.assertEqual(d['protected_samples'],0)
    def test_original_voice_exact_control(self):
        M,P,R,A,E,V,Y=fixture(True);N,S,C=SM.report_scope(M,P,R,A);d=SM.pcm_evidence(N,S,C,E,V,Y,original=V.copy());self.assertEqual(d['protected_samples'],24000);self.assertEqual(d['pcm_sha256']['voice'],SM.sha(V.tobytes()))
        B=V.copy();B[24100,0]=99;self.assertRaises(SM.Refused,SM.pcm_evidence,N,S,C,E,V,Y,B)
    def test_exact_authored_mix_requirements_metadata(self):
        from finish import mix_requirements as MIX
        for spoken in (False,True):
            M,P,R,A,*_=fixture(spoken);C=SM.MotionClock.from_motion(M)
            req=dict(format=MIX.FORMAT,clock=dict(hz=[240,1],samples_n=241,sample_rate=48000,samples_per_channel=48000),loudness=dict(lufs=-18,tolerance=1,reason='Explicit authored mix target'),silences=[dict(id='opening',native_range=[0,10],shot_ids=['s'],source_ids=['unit'],reason='Explicit authored quiet window')])
            A['mix_requirements']=req;loud,quiet=MIX.plan_fields(req,C,None,P['cues'],P['slots'])
            P.update(mix_requirements=copy.deepcopy(req),loudness=loud,silences=quiet);R['plan_sha256']=SM.sha(SM.enc(P))
            self.assertEqual(SM.report_scope(M,P,R,A)[0],48000)
            for fault in ('foreign-target','foreign-silence','missing-intent','source-clock','overlap'):
                p,r,a=copy.deepcopy((P,R,A))
                if fault=='foreign-target':p['loudness']['lufs']=-20
                elif fault=='foreign-silence':p['silences'][0]['reason']='Unbound different silence reason'
                elif fault=='missing-intent':a.pop('mix_requirements')
                elif fault=='source-clock':a['mix_requirements']['clock']['samples_n']=242
                else:
                    # Source narrator slot and/or an actual native effect is
                    # protected from an added authored silence, no playback.
                    a['mix_requirements']['silences'][0]['native_range']=[0,240]
                    p['mix_requirements']=copy.deepcopy(a['mix_requirements'])
                r['plan_sha256']=SM.sha(SM.enc(p))
                with self.subTest(spoken=spoken,fault=fault),self.assertRaises(ValueError):SM.report_scope(M,p,r,a)
    def test_unresolved_and_clock_faults(self):
        for f in [lambda M,P,R,A:R['unresolved'].append({'id':'missing'}),lambda M,P,R,A:R.update(samples_per_channel=47999),lambda M,P,R,A:R['cues'][0].update(samples=[11999,16799]),lambda M,P,R,A:R['cues'][0].update(mix='WITHHELD_PROTECTED_VOICE'),lambda M,P,R,A:M['contacts'][0]['i'].update(acquire=61),lambda M,P,R,A:R['soundtrack_findings'].pop(0),lambda M,P,R,A:R['soundtrack_findings'].append({'verdict':'FAIL'}),lambda M,P,R,A:R['cues'].append(copy.deepcopy(R['cues'][0]))]:
            M,P,R,A,*_=fixture();f(M,P,R,A);self.assertRaises(SM.Refused,SM.report_scope,M,P,R,A)
    def test_missing_phantom_and_clipping_buffers(self):
        M,P,R,A,E,V,Y=fixture();N,S,C=SM.report_scope(M,P,R,A)
        for k in ('phantom','missing','wrong_mix','clip','changed_asset'):
            e,v,y=E.copy(),V.copy(),Y.copy()
            if k=='phantom':e[0]=1;y[0]=1
            elif k=='missing':e[12000:16800]=0;y[12000:16800]=0
            elif k=='wrong_mix':y[13000]=2
            elif k=='clip':e[13000]=32767;y[13000]=32767
            else:e[13000]=22;y[13000]=22
            with self.assertRaises(SM.Refused):SM.pcm_evidence(N,S,C,e,v,y)
    def test_wordless_and_speech_overlap(self):
        M,P,R,A,E,V,Y=fixture();V[0]=1;Y[0]=1;N,S,C=SM.report_scope(M,P,R,A);self.assertRaises(SM.Refused,SM.pcm_evidence,N,S,C,E,V,Y)
        M,P,R,A,E,V,Y=fixture(True);P['slots'][0]['i']=[50,240];R['voice_slots'][0]['samples']=[10000,48000];R['plan_sha256']=SM.sha(SM.enc(P));self.assertRaises(SM.Refused,SM.report_scope,M,P,R,A)
    def test_mock_descriptor_identity(self):
        M,P,R,A,E,V,Y=fixture();ids={k:k for k in SM.BASE};refs={k:dict(id=k,version=1,fingerprint='f'*64,sha256='a'*64) for k in ids};refs['sound_plan']['sha256']='b'*64;refs['shots']['sha256']='c'*64;refs['audio_intent']['sha256']='d'*64;R.update(input_sha256={'sound_plan':'b'*64,'shots':'c'*64,'audio_intent':'d'*64},source_voice=None,soundtrack_sha256=refs['soundtrack']['sha256'],stems={k:dict(path=k+'.wav',sha256=refs[k]['sha256'],pcm_sha256=SM.sha(x.tobytes())) for k,x in [('effects',E),('voice',V),('mix',Y)]});S=dict(format='soundtrack-1',mix=dict(path='mix.wav',sha256=refs['mix']['sha256']),files=[dict(rate=r,path='mix.wav',sha256=refs['mix']['sha256']) for r in (24,48,60)]);D=dict(motion=M,shots={'format':'shots-1'},sound_plan=P,report=R,soundtrack=S,audio_intent=A);B={k:k.encode() for k in ('effects','voice','mix')};paths={k:f'/mock/source/{k}.json' for k in ids};paths.update({k:f'/mock/source/{k}.wav' for k in ('effects','voice','mix')})
        with patch.object(SM,'pcm',side_effect=lambda b,n,**kw:{b'effects':E,b'voice':V,b'mix':Y}[b]):
            d=SM.assemble(D,B,refs,paths);self.assertEqual(d['format'],SM.FORMAT);self.assertEqual(d['clock']['samples_per_channel'],48000);self.assertEqual(d['soundtrack'],S);self.assertEqual(d['authority'],'EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE')
            paths['mix']='/foreign/mix.wav';self.assertRaises(SM.Refused,SM.assemble,D,B,refs,paths)
    def test_original_word_receipt_binding(self):
        M,P,R,A,E,V,Y=fixture(True);B={'narration_'+k:('mock-'+k).encode() for k in ('text','audio','words','scope','plan')};refs={k:dict(id=k,sha256=SM.sha(b)) for k,b in B.items()};refs['narration']={'id':'archive-narrator'};Q=dict(format='narration-set-1',**{k:refs['narration_'+k]['sha256'] for k in ('text','audio','words','scope','plan')});from finish import shot_plan as SH
        aligned=dict(format='narration-aligned-timing-1',hz=[240,1],samples_n=241,duration=[1,1],shots=[dict(id='quiet',native_range=[0,120],word_range=[0,0]),dict(id='voice',native_range=[120,240],word_range=[0,3])],words=[dict(i=0,text='original',shot_id='voice',time=[[1,2],[3,5]]),dict(i=1,text='source',shot_id='voice',time=[[3,5],[4,5]]),dict(i=2,text='words',shot_id='voice',time=[[4,5],[1,1]])])
        S=dict(format='shots-1',version=SH.VERSION,shots=[dict(id='quiet',i=[0,120]),dict(id='voice',i=[120,240])],dialogue=[],narration_timing_sha256=SH.W.sha(SH.canon(aligned)))
        S['narration']=SH.aligned_slots(S['shots'],aligned,SH.MotionClock.from_motion(M))
        P['slots']=[dict(x,kind='narration') for x in S['narration']];R['voice_slots'][0]['id']='narration:voice';D={'narration':Q,'shots':S};R['source_voice']=dict(set='archive-narrator',source_audio='narration_audio',sha256=Q['audio'],aligned_sha256=SM.sha(SM.enc(aligned)))
        with patch.object(SM.AL,'align',return_value=aligned),patch.object(SM,'pcm',return_value=V):
            x,voice=SM._narration(D,B,refs,M,P,R,48000,R['voice_slots']);self.assertTrue(np.array_equal(x,V));self.assertEqual(voice,R['source_voice'])
            badD=copy.deepcopy(D);badP=copy.deepcopy(P);badD['shots']['narration'][0]['i']=[0,240];badP['slots'][0]['i']=[0,240]
            self.assertRaisesRegex(SM.Refused,'exact aligned shot partition',SM._narration,badD,B,refs,M,badP,R,48000,R['voice_slots'])
            R['source_voice']['sha256']='f'*64;self.assertRaises(SM.Refused,SM._narration,D,B,refs,M,P,R,48000,R['voice_slots'])
        bad=copy.deepcopy(aligned);bad['words'][0]['time'][0]=[0,1]
        with patch.object(SM.AL,'align',return_value=bad):self.assertRaises(SM.Refused,SM._narration,D,B,refs,M,P,R,48000,R['voice_slots'])
    def test_same_generation_snapshot(self):
        M,P,R,A,E,V,Y=fixture();Mraw=SM.enc(M);P['motion']['sha256']=SM.sha(Mraw);Praw=SM.enc(P);R['motion_sha256']=SM.sha(Mraw);R['plan_sha256']=SM.sha(Praw)
        B={'motion':Mraw,'sound_plan':Praw,'shots':SM.enc({'format':'shots-1'}),'audio_intent':SM.enc(A),'effects':b'mock-existing-effects','voice':b'mock-existing-voice','mix':b'mock-existing-mix'}
        S=dict(format='soundtrack-1',mix=dict(path='mix.wav',sha256=SM.sha(B['mix'])),files=[dict(rate=r,path='mix.wav',sha256=SM.sha(B['mix'])) for r in (24,48,60)]);B['soundtrack']=SM.enc(S);R.update(input_sha256={k:SM.sha(B[k]) for k in ('motion','sound_plan','shots','audio_intent')},source_voice=None,soundtrack_sha256=SM.sha(B['soundtrack']),stems={k:dict(path=k+'.wav',sha256=SM.sha(B[k]),pcm_sha256=SM.sha(x.tobytes())) for k,x in [('effects',E),('voice',V),('mix',Y)]});B['report']=SM.enc(R)
        I={k:k for k in SM.BASE};parents=[dict(id=k,version=1,fp='a'*64,sha256=SM.sha(B[k])) for k in ('motion','shots','sound_plan','audio_intent')];snap={k:dict(kind=SM.BASE[k],path=f'/mock/source/{k}'+('.wav' if k in ('effects','voice','mix') else '.json'),sha256=SM.sha(B[k]),version=1,fingerprint='a'*64,parents=parents if k in ('report','soundtrack','effects','voice','mix') else []) for k in I};snap['soundtrack']['path']='/mock/source/soundtrack.json';readback=lambda p,h:B[Path(p).stem]
        with patch.object(SM,'read',side_effect=readback),patch.object(SM,'pcm',side_effect=lambda b,n,**kw:{B['effects']:E,B['voice']:V,B['mix']:Y}[b]):
            D=SM.from_snapshot(snap,I);self.assertEqual(D['clock']['samples_per_channel'],48000);bad=copy.deepcopy(snap);bad['mix']['parents'][0]['version']=99;self.assertRaises(SM.Refused,SM.from_snapshot,bad,I);bad=copy.deepcopy(snap);bad['sound_plan']['version']=99;self.assertRaises(SM.Refused,SM.from_snapshot,bad,I)
            # Omitted guard metadata is distinct from selected data roles.
            guard=dict(id='omitted',version=1,fp='e'*64,sha256='f'*64);guarded=copy.deepcopy(snap)
            for k in ('report','effects','voice','mix','soundtrack'):guarded[k]['guard_parents']=[guard.copy()]
            self.assertEqual(SM.from_snapshot(guarded,I)['clock']['samples_per_channel'],48000)
            guarded['mix']['guard_parents'][0]['version']=2
            self.assertRaises(SM.Refused,SM.from_snapshot,guarded,I)
            g=copy.deepcopy(snap);g['report']['guard_parents']=[g['report']['parents'][0]]
            with self.assertRaises(ValueError):SM.from_snapshot(g,I)

    def test_listening_review_only(self):
        D=dict(clock=dict(samples_per_channel=48000),pcm=dict(pcm_sha256={'mix':'a'*64,'voice':'b'*64,'effects':'c'*64}),cue_scope=[dict(id='step')],voice_slots=[])
        with patch.object(SM,'_listening_ids',return_value=({},{})),patch.object(SM,'from_snapshot',return_value=D):
            c=type('Ctx',(),{'m':None,'id':'report'})();F=SM.listening_gate(c);self.assertEqual([x['verdict'] for x in F],['PASS','NEEDS REVIEW']);self.assertIn('[0,48000)',F[1]['observed'])
    def test_listening_unresolved_fail(self):
        with patch.object(SM,'_listening_ids',return_value=({},{})),patch.object(SM,'from_snapshot',side_effect=SM.Refused('unresolved causal cue')):
            F=SM.listening_gate(type('Ctx',(),{'m':None,'id':'report'})());self.assertEqual(F[0]['verdict'],'FAIL');self.assertIn('unresolved',F[0]['observed'])
    def _handoff(self,kind='footstep',fault=None):
        # Only metadata on disk (JSON). Current independent PCM replay is
        # injected; this control does not represent actual sound or review.
        from finish import sound_master as M
        import soundtrack as ST
        from types import SimpleNamespace
        import gateset as GS
        _,P,_,_,*_=fixture();P['cues'][0]['kind']=kind;P['seconds']=1
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p=root/'soundtrack.json';p.write_text('{}')
            plan=root/'plan.json';plan.write_bytes(M.enc(P));report=root/'sound-worker-report.json';report.write_text('{}')
            files={'desc':p,'plan':plan,'report':report}
            A={n:dict(kind=k,sha256=M.sha(files[n].read_bytes()),fp='fp-'+n,version=1,parents=[],guard_parents=[]) for n,k in [('desc','soundtrack'),('plan','sound-plan'),('report','sound-worker-report')]}
            m=SimpleNamespace(d={'artifacts':A},file=lambda n:files[n]);c=SimpleNamespace(m=m,id='desc',file=p)
            ids=dict(soundtrack='desc',sound_plan='plan',report='report')
            D=dict(roles={k:M.pin(v,A[v]) for k,v in ids.items()},clock=dict(samples_per_channel=48000),pcm=dict(pcm_sha256={'mix':'a'*64,'voice':'b'*64,'effects':'c'*64}),cue_scope=[dict(id='step',cause=P['cues'][0]['cause'],samples=[12000,16800],asset_pcm_sha256='d'*64)],voice_slots=[])
            F=[ST.finding(q,'PASS','metadata fixture',rate=r,units=['step'] if q=='SND-04' else [r]) for q in ('SND-01','SND-02','SND-04','SND-07','SND-09') for r in (24,48,60)]
            F+=[ST.finding('SND-03','PASS','metadata fixture',units=['step']),ST.finding('SND-10','NEEDS REVIEW','not listened',entity=kind,required=['step'],evidence='declared')]
            if fault=='timing':F[2]['verdict']='NEEDS REVIEW'
            if fault=='cue':D['cue_scope'][0]['id']='other'
            if fault=='onset':D['cue_scope'][0]['samples'][0]+=1
            if fault=='pcm':D['pcm']['pcm_sha256'].pop('voice')
            if fault=='scope':D['clock']['samples_per_channel']-=1
            if fault=='foreign':D['roles']['soundtrack']['sha256']='f'*64
            if fault=='no-report':A.pop('report')
            if fault=='route':route=patch.object(GS,'routed',return_value=None)
            else:route=patch.object(GS,'routed',wraps=GS.routed)
            with route,patch.object(M,'listening_scope',side_effect=M.Refused('incomplete readback') if fault=='readback' else None,return_value=(ids,D)):
                return ST.handoff_listening(c,P,F)[-1],M._f('SML-02','NEEDS REVIEW','still required',D)
    def test_registered_listening_successor(self):
        for k in ('footstep','slide'):
            f,h=self._handoff(k);self.assertEqual(f['verdict'],'NOT APPLICABLE');self.assertEqual(f['reason']['type'],'exact-independent-listening-successor');self.assertEqual(f['listening_successor']['cue_scope_sha256'],h['cue_scope_sha256']);self.assertEqual(h['verdict'],'NEEDS REVIEW')
    def test_listening_successor_refuses_incomplete(self):
        for fault in ('timing','cue','onset','pcm','scope','foreign','no-report','route','readback'):
            with self.subTest(fault=fault):self.assertEqual(self._handoff(fault=fault)[0]['verdict'],'NEEDS REVIEW')
        self.assertEqual(self._handoff('unknown')[0]['verdict'],'NEEDS REVIEW')
    def test_independent_listening_signed_identity(self):
        """Actual throwaway source and per-finding signatures; only inert
        JSON and numerical scope metadata, never listening or audio."""
        from finish import sound_master as M,local_sfx_package as L
        import gateset as GS,signer as SG,keys
        from manifest import Manifest
        for local in (False,True):
            for case in ('reviewer','owner','owner-key-alias','stale'):
                with self.subTest(local=local,case=case),tempfile.TemporaryDirectory() as t:
                    root=Path(t).resolve();proj=root/'project';proj.mkdir()
                    trust,people=keys.make(root/'test',{'source-test':'owner','review-test':'reviewer'})
                    owner=people['source-test'];review=people['review-test']
                    if case=='owner-key-alias':
                        lines=(trust/'allowed_signers').read_text().splitlines()
                        (trust/'allowed_signers').write_text('\n'.join(lines+[lines[0].replace('source-test','alias-test',1)])+'\n')
                        roles=__import__('json').loads((trust/'roles.json').read_text());roles['alias-test']='reviewer';(trust/'roles.json').write_text(__import__('json').dumps(roles))
                        review=SG.Signer(owner.key,'alias-test')
                    m=Manifest(proj/'manifest.json',project='inert listening fixture',trust=trust)
                    (proj/'source.json').write_text('{}');m.register('src','data','source.json')
                    m.source('original synthetic metadata',True,by=owner)
                    (proj/'report.json').write_text('{}')
                    kind=L.REPORT if local else 'sound-worker-report';rv=L.LISTEN_RULES if local else M.LISTEN_RULES
                    m.register('report',kind,'report.json',parents=['src'])
                    D=dict(clock=dict(samples_per_channel=48000),pcm=dict(pcm_sha256={'mix':'a'*64,'voice':'b'*64,'effects':'c'*64}),cue_scope=[dict(id='step')],voice_slots=[])
                    if local:
                        raw=[M._f('SML-01','PASS','inert scope',D),M._f('SML-02','NEEDS REVIEW','inert scope',D)]
                        for f,no in zip(raw,('LSL-01','LSL-02')):
                            f['rule']=no;f['evidence'].update(checker='finish/local_sfx_package.py',checker_version=rv,checker_sha256='')
                    else:raw=M.listening_rows(D)
                    rec=m.d['artifacts']['report'];files=GS.routed(kind,'listening')[1]
                    rows=GS.shaped(raw,dict(artifact='report',version=rec['version'],fingerprint=rec['fp'],sha256=rec['sha256']),files[0],rv,allowed_checkers=files)
                    m.record('report','listening','NEEDS REVIEW',rows,rv,tool='listening@'+GS.ident(files))
                    v=m.verdict('report','listening',rv);rows=v['evidence']
                    m.resolve('report','listening',rows[1]['finding'],owner if case=='owner' else review,'disposable metadata-only decision','synthetic scope only',rv)
                    # Generic reviewer role intentionally allows owner.
                    self.assertFalse(m.findings('report','listening',rule_version=rv))
                    if case=='stale':
                        (proj/'report.json').write_text('{"changed":true}');m.register('report',kind,'report.json',parents=['src'])
                    call=(lambda:L.independent_listening(m,'report',replayed_rows=rows)) if local else (lambda:M.independent_listening(m,'report',D))
                    if case=='reviewer':self.assertEqual(call()['signer'],'review-test')
                    else:
                        with self.assertRaises(ValueError):call()
    def test_unapproved_gate_no_pass(self):
        class M:d={'artifacts':{'master':{'kind':'other'}}}
        F=SM.gate(type('Ctx',(),{'m':M(),'id':'master'})());self.assertEqual(F[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
