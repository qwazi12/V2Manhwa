"""Actual unrelated native sources and declared metadata only, no audio reads.
The inert original-audio ref is NOT a valid/approved recording.
"""
import copy,json,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from finish import source_acoustic_coverage as S,sound_editorial as E,procedural_sound_source as PS
from f6_motion import fixture,numeric_skeleton,S as Solver,ST
from plan import story
from world import wind_adapter as WA
from manifest import Manifest

def actual(root,k,text,spoken):
    root.mkdir();p,l,st=fixture(k,text);name=('tall','small')[k];path=numeric_skeleton(root,name);motion,why=Solver.solve(st,{name:path});assert motion is not None,why
    C=E.SP.XS.Motion(motion).clock;m=Manifest(root/'manifest.json',project='original declared metadata only')
    def put(i,k,d,parents=(),raw=None,ext='.json'):
        f=root/(i+ext);f.write_bytes(raw if raw is not None else E.W.canon(d));return m.register(i,k,f.name,parents=parents)
    put('source','story-source',p['source']);put('reading','story-reading',story.OfflineReader().read(p['source']),['source']);put('plan','plan-2',p,['source','reading']);put('stage','stage',st,['plan']);put('skeleton','skeleton',None,raw=Path(path).read_bytes());ms=put('motion','motion',motion,['stage','skeleton'])['sha256']
    intent=dict(format='audio-intent-1',narration='spoken',effects=True,reason='original inert timing metadata');put('intent','audio-intent',intent)
    # The test supplies narrator TEXT and declared word timing, not real PCM.
    b=dict(text=spoken.encode(),audio=b'INERT TEST METADATA NOT AN AUDIO FILE')
    words=[]
    for i,(a,z,w) in enumerate(S.AL.lexical(spoken)):
        t=Fraction(1,4)+i*Fraction(1,3);words.append(dict(i=i,chars=[a,z],text=w,time=S.AL.span(t,t+Fraction(1,6))))
    b['words']=E.W.canon(dict(format='narration-words-1',version=1,text_sha256=E.W.sha(b['text']),audio_sha256=E.W.sha(b['audio']),audio_duration=S.AL.rat(C.duration),words=words))
    units=[u['id'] for u in p['source']['units']];b['scope']=E.W.canon(dict(format='narration-source-scope-1',version=1,source_ids=units))
    hs={k:E.W.sha(v) for k,v in b.items()};hashes={k:hs[k] for k in ('text','audio','words','scope')}
    W=S.AL._words(S.AL._json(b['words'],'test words'),spoken,hashes,C.duration)
    gaps=[dict(id=i,time=S.AL.span(a,z),kind='ambient' if j==0 else 'hold',intent='Maintain visible source continuity',source_ids=units) for j,(i,a,z) in enumerate(S.AL._gaps(W,C.duration))]
    assert len(p['shots'])==1
    b['plan']=E.W.canon(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':v for k,v in hashes.items()},beats=[dict(id='beat-source',source_ids=units,word_range=[0,len(words)],shots=[dict(id=p['shots'][0]['id'],source_ids=units,word_range=[0,len(words)],fixed_silence=None)])],silences=gaps))
    hashes['plan']=E.W.sha(b['plan']);meta={k:b[k] for k in ('text','words','scope','plan')}
    declared=S.declared_alignment(meta,hashes,C)
    # Existing canonical alignment implementation reference on inert data
    # with its audio-duration function mocked; no audio decode/read at all.
    with patch.object(S.AL,'wav_duration',return_value=C.duration):
        ref=S.AL.align(*(b[k] for k in ('text','audio','words','scope','plan')),hashes,C.hz)
    assert ref==declared['aligned'],(ref,declared['aligned'])
    for i in b:put('archive-'+i,'narration-source-audio' if i=='audio' else 'data',None,raw=b[i],ext='.txt' if i in ('text','audio') else '.json')
    put('nset','narration',dict(format='narration-set-1',**hashes),['archive-'+k for k in b])
    shots=E.SH.derive(p,st,motion,intent,aligned=ref)
    # Declared metadata fixture only; no SH.compile_entries audio read or
    # independent signed narration witness is performed.
    q=m.d['artifacts']['nset'];shots['registered']=dict(roles={},narration=dict(id='nset',version=q['version'],fingerprint=q['fp'],sha256=q['sha256'],inputs={k:'archive-'+k for k in b}))
    put('shots','shot-plan',shots,['plan','stage','motion','intent','nset',*['archive-'+k for k in b]])
    raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,motion['samples_n']-1],speed=0.,direction=[1,0,0])]))
    w=put('wind-source','wind-source',None,['motion'],raw=raw);src=dict(id='wind-source',version=str(w['version']),commit='a'*40,sha256=w['sha256'])
    contract=dict(format=WA.CONTRACT,source=src,motion_sha256=WA.digest(motion),units='m/s',basis='rh-yup-m',hz=motion['hz'],samples_n=motion['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
    wp=dict(source=src,contract_sha256=WA.digest(contract));wind=dict(raw=raw,pin=wp,contract=contract)
    put('wind-contract','wind-contract',contract,['motion','wind-source']);put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=wp),['wind-source','wind-contract']);put('wind-field','wind-field',E.SP.wind_field(motion,wind),['wind-source','wind-contract','wind-pin','motion'])
    sk={p['characters'][0]['id']:json.loads(Path(path).read_bytes())};sound=E.SP.build(motion,shots,wind,sk,ms);put('sound','sound-plan',sound,['motion','shots','wind-source','wind-contract','wind-pin','wind-field','skeleton'])
    ids=[i for i in m.d['artifacts'] if i not in {'archive-'+k for k in b}|{'nset'}]
    refs={i:dict(id=i,kind=m.d['artifacts'][i]['kind'],version=m.d['artifacts'][i]['version'],fp=m.d['artifacts'][i]['fp'],sha256=m.d['artifacts'][i]['sha256']) for i in ids};snap=S.RE.native_snapshot(m,refs)
    return m,ids,snap,meta,hashes,C

class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name).resolve()
        cls.docs=[actual(root/'guard',0,'A guard walks quietly along a stone corridor.','A guard walks quietly.'),actual(root/'clerk',1,'A clerk waits by a wooden counter. The clerk looks at a clock with a rustle outside.','A rustle outside.')]
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_two_source_narration_metadata_windows(self):
        for k,(m,ids,snap,*_) in enumerate(self.docs):
            audio=m.file('archive-audio').resolve();orig=Path.open
            def noaudio(p,*a,**kw):
                if p.resolve()==audio:raise AssertionError('audio bytes must not be read')
                return orig(p,*a,**kw)
            with patch.object(Path,'open',noaudio),patch.object(S.AL,'wav_duration',side_effect=AssertionError('audio decode not allowed')),patch.object(S.SR,'verify',side_effect=AssertionError('actual audio/signature review not allowed')):
                out=S.work_live(m,ids)
            ed=E.selected(snap);self.assertEqual(out['samples_per_channel'],144000);self.assertEqual(len(out['source_units']),len(ed['source_events']));self.assertFalse(out['audio_bytes_read']);self.assertFalse(out['actual_silence_verified']);self.assertFalse(out['production_eligible'])
            self.assertFalse(out['stored_meaning_metadata_present'])
            scopes=[w['samples'] for w in out['declared_narration_words']]+[g['samples'] for g in out['declared_narration_gap_fragments']]
            cursor=0
            for a,b in sorted(scopes):self.assertEqual(a,cursor);cursor=b
            self.assertEqual(cursor,144000)
            self.assertTrue(all(not g['quiet_verified'] and not g['audio_placement_authorized'] and g['full_slot_protection']['voice_intersections'] for g in out['declared_narration_gap_fragments']))
            self.assertTrue(any(g['visual_intent']=='ambient' for g in out['declared_narration_gap_fragments']))
            hits=[x['anchor']['quote'] for u in out['source_units'] for x in u['source_language']]
            self.assertIn('quietly' if k==0 else 'rustle',hits)
            if k==1:self.assertIn('outside',hits)
            self.assertTrue(all(t['actual_acoustic_onset_sample'] is None and t['actual_emitter'] is None and not t['actual_sound_scheduled'] for t in out['existing_acoustic_tasks']))
            self.assertTrue(any(e.get('source_acoustic_holds') for e in ed['source_events']))
            # Existing release-facing causal gate must refuse the newly
            # recognized source language; actual source owns no invented cue.
            with self.assertRaisesRegex(ValueError,'unresolved source acoustic/environment'):
                PS.preflight(snap)
            print(k,'source acoustic evidence',hits,'declared words',len(out['declared_narration_words']),'visual gaps',len(out['declared_narration_gap_fragments']))
    def test_actual_controlled_prop_material_context_not_sound(self):
        from f6_prop_transport import source as prop_source
        from f6_motion import S as Native
        from plan import approach
        # Existing old standing transport fixture retains legacy opening
        # phase boundaries. Rebuild only its synthetic layout release phases
        # from the current exact source effect (same current f6_prop_carry
        # control), not source timing, solver, or calibration semantics.
        original=ST.from_plan
        def exact_release(p,l):
            reach=next((a['id'] for a in p['actions'] if a['verb']=='reach'),None)
            if reach is None:return original(p,l)
            q,_=approach.supported_lift(p,reach)
            if not q:return original(p,l)
            t=p['timing']['actions'][q['release']];a,b=[x*10 for x in t['f']];e=t['effect']*10;z=e-1+(b-e+1)//2
            layout=copy.deepcopy(l);layout['requests'][q['release']]=dict(motion_phases=dict(hold_before_open=[a,e-1],open=[e-1,z],withdraw=[z,b]))
            return original(p,layout)
        with tempfile.TemporaryDirectory() as t:
            with patch.object(ST,'from_plan',side_effect=exact_release):
                st,rig,p,_,_=prop_source(0,Path(t).resolve())
            M,why=Native.solve(st,{st['people'][0]['skeleton']:rig});self.assertIsNotNone(M,why)
            I=dict(format='audio-intent-1',narration='wordless',effects=True,reason='actual original numeric source diagnostic')
            shots=E.SH.derive(p,st,M,I);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,M['samples_n']-1],speed=0.,direction=[1,0,0])]))
            src=dict(id='wind-source',version='1',commit='a'*40,sha256=E.W.sha(raw));contract=dict(format=WA.CONTRACT,source=src,motion_sha256=WA.digest(M),units='m/s',basis='rh-yup-m',hz=M['hz'],samples_n=M['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
            wind=dict(raw=raw,pin=dict(source=src,contract_sha256=WA.digest(contract)),contract=contract);sk={next(iter(M['skeletons'])):json.loads(Path(rig).read_bytes())};ms=E.W.sha(E.W.canon(M));sound=E.SP.build(M,shots,wind,sk,ms)
            ed=E.build_ledger(p['source'],p,None,st,M,shots,I,sound,ms,wind,sk)
            units,events,actions,_=E.SSE.event_map(p['source'],p,None);O=E.SSE.compile_obligations(p['source'],p,None)
            d=S.coverage(ed,dict(plan=p,stage=st,motion=M,shots=shots,sound=sound,intent=I),p['source'],units,events,actions,O)
            self.assertEqual(len(d['context_obligations']),len(O['obligations']))
            self.assertTrue(any(x['field']=='prop_owner' and x['existing_environment_task'] is None and x['native_entity'] is not None for x in d['context_obligations']))
            objects=[q for q in d['existing_acoustic_tasks'] if q['id'].startswith('object:')]
            self.assertEqual(len(objects),len(ed['object_events']));self.assertTrue(objects)
            self.assertTrue(all(q['native_object_event_sample'] is not None and q['actual_acoustic_onset_sample'] is None and q['source_units'] for q in objects))
            self.assertFalse(d['actual_silence_verified']);self.assertFalse(d['production_eligible'])
            print('actual controlled prop context',len(d['context_obligations']),'native object events',len(objects),'acoustic events not inferred')
    def test_source_only_offscreen_sound_never_dropped(self):
        text='A clerk waits by a wooden counter. The clerk looks at a clock with a rustle outside. Offscreen, a bell rings.'
        with tempfile.TemporaryDirectory() as t:
            p,l,st=fixture(1,text);path=numeric_skeleton(Path(t).resolve(),'small');M,why=Solver.solve(st,{'small':path});self.assertIsNotNone(M,why)
            I=dict(format='audio-intent-1',narration='wordless',effects=True,reason='source-only partial native diagnostic');shots=E.SH.derive(p,st,M,I)
            raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,M['samples_n']-1],speed=0.,direction=[1,0,0])]))
            src=dict(id='wind-source',version='1',commit='a'*40,sha256=E.W.sha(raw));contract=dict(format=WA.CONTRACT,source=src,motion_sha256=WA.digest(M),units='m/s',basis='rh-yup-m',hz=M['hz'],samples_n=M['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
            wind=dict(raw=raw,pin=dict(source=src,contract_sha256=WA.digest(contract)),contract=contract);sk={next(iter(M['skeletons'])):json.loads(Path(path).read_bytes())};ms=E.W.sha(E.W.canon(M));sound=E.SP.build(M,shots,wind,sk,ms)
            ed=E.build_ledger(p['source'],p,None,st,M,shots,I,sound,ms,wind,sk);units,events,actions,_=E.SSE.event_map(p['source'],p,None);O=E.SSE.compile_obligations(p['source'],p,None)
            q=S.coverage(ed,dict(plan=p,stage=st,motion=M,shots=shots,sound=sound,intent=I),p['source'],units,events,actions,O)
            uid=p['source']['units'][-1]['id'];u=next(x for x in q['source_units'] if x['unit']==uid)
            self.assertEqual(u['source_events'],[]);self.assertTrue(u['source_only_or_unplaced']);self.assertIsNone(u['actual_audible_source'])
            self.assertEqual([x['anchor']['quote'] for x in u['source_language']],['Offscreen','rings'])
            task=next(x for x in q['existing_acoustic_tasks'] if x['id']=='environment:source-acoustics:'+uid)
            self.assertEqual(task['source_units'],[uid]);self.assertEqual(task['source_shot_scopes'],[]);self.assertIsNone(task['actual_acoustic_onset_sample']);self.assertFalse(task['actual_sound_scheduled'])
            self.assertFalse(q['production_eligible'])
    def test_reported_meaning_windows_not_event_onsets(self):
        _,_,snap,meta,hashes,C=self.docs[0];_,docs,_,units,events,_,_=S.native_docs(snap)
        al=S.declared_alignment(meta,hashes,C)['aligned'];P=docs['plan']
        tasks=[dict(id='unit:'+i,kind='unit',unit=i,source=u) for i,u in units.items()]+[dict(id='event:'+i,kind='event',unit=e['unit'],source=e) for i,e in events.items()]
        tasks += [dict(id='relation:'+str(i),kind='relation',unit=r['unit'],source=r) for i,r in enumerate(P['reader'].get('relations',[]))]
        tasks += [dict(id='effect:'+str(i),kind='effect',unit=e.get('relation',e.get('source'))['unit'],source=e) for i,e in enumerate(P['reader'].get('source_effects',[]))]
        w=al['words'];g=al['silence_obligations'];text=meta['text'].decode()
        scope=dict(words=[dict(word=x,samples=S.span(x['time'])) for x in w],gaps=[dict(gap=x,samples=S.span(x['time'])) for x in g],source_tasks=tasks)
        review=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='inert metadata claim') for x in scope['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='inert metadata claim') for x in scope['gaps']],claims=[dict(word_range=[0,len(w)],text=text[w[0]['chars'][0]:w[-1]['chars'][1]],decision='SUPPORTED_ASSERTION',task_ids=[t['id'] for t in tasks],observed='inert metadata claim')],source_dispositions=[dict(task_id=t['id'],decision='NARRATED',word_range=[0,len(w)],shot_id=None,observed='inert metadata claim') for t in tasks])
        witness=dict(scope=scope,review=review);q=S.stored_meaning(witness,al,units,events,P,text)
        self.assertTrue(all(x['status']=='REPORTED_NARRATED_MEANING_UNVERIFIED_AUDIO' and x['acoustic_onset_sample'] is None for x in q.values()))
        for fault in ('claim','word','coverage','event'):
            bad=copy.deepcopy(witness)
            if fault=='claim':bad['review']['claims'][0]['text']='invented unsupported text'
            elif fault=='word':bad['scope']['words'][0]['samples'][0]+=1
            elif fault=='coverage':bad['review']['source_dispositions'].pop()
            else:bad['review']['claims'][0]['task_ids'].append('event:foreign')
            with self.assertRaises(ValueError):S.stored_meaning(bad,al,units,events,P,text)
    def test_stale_or_invented_source_timing_rejected(self):
        for m,ids,snap,meta,hashes,C in self.docs:
            bad=copy.deepcopy(snap);bad['source']['version']+=1
            with self.assertRaises(ValueError):S.native_docs(bad)
            b=copy.deepcopy(meta);q=json.loads(b['words']);q['words'][0]['time'][0]=[9,1];b['words']=E.W.canon(q)
            with self.assertRaises(ValueError):S.declared_alignment(b,hashes,C)
            # Resealing own metadata cannot put a word outside native film.
            h=dict(hashes,words=E.W.sha(b['words']));plan=json.loads(b['plan']);plan['words_sha256']=h['words'];b['plan']=E.W.canon(plan);h['plan']=E.W.sha(b['plan'])
            with self.assertRaises(ValueError):S.declared_alignment(b,h,C)
            path=m.file('archive-scope');old=path.read_bytes();path.write_text('{}')
            try:
                with self.assertRaises(ValueError):S.work_live(m,ids)
            finally:path.write_bytes(old)
        self.assertFalse(E.ACOUSTIC_CLAIM.search('A clock stands nearby.'))
        for word in ('rustles','creaked','dripping','murmurs','chirping','footsteps','rumbles'):
            self.assertEqual(E.ACOUSTIC_CLAIM.search(word).group(),word)
if __name__=='__main__':unittest.main()
