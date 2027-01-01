"""Actual native-data only tests; no sound worker compute, codec or media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_motion import fixture,numeric_skeleton,S
from finish import sound_editorial as E
from manifest import Manifest
from types import SimpleNamespace
import gateset as GS
from world import wind_adapter as WA
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.h=Path(cls.tmp.name);cls.fixtures=[]
        for k in (0,1):
            P,L,st=fixture(k);name='tall' if k==0 else 'small';path=numeric_skeleton(cls.h,name);M,why=S.solve(st,{name:path});assert M is not None,why
            sk={P['characters'][0]['id']:json.loads(Path(path).read_bytes())};A=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original diagnostic')
            shots=E.SH.derive(P,st,M,A);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,M['samples_n']-1],speed=0.,direction=[1,0,0])]))
            source=dict(id='wind-source',version='1',commit='a'*40,sha256=E.W.sha(raw));contract=dict(format=WA.CONTRACT,source=source,motion_sha256=WA.digest(M),units='m/s',basis='rh-yup-m',hz=M['hz'],samples_n=M['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
            wind=dict(raw=raw,pin=dict(source=source,contract_sha256=WA.digest(contract)),contract=contract)
            ms=E.W.sha(E.W.canon(M));sp=E.SP.build(M,shots,wind,sk,ms)
            cls.fixtures.append(dict(source=P['source'],plan=P,reading=None,stage=st,motion=M,shots=shots,intent=A,sound=sp,motion_sha=ms,wind=wind,skeletons=sk))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_native(self):
        for k,F in enumerate(self.fixtures):
            D=E.build_ledger(**F)
            self.assertEqual(D['samples_per_channel'],144000);self.assertEqual(D['status'],'NEEDS REVIEW');self.assertFalse(D['production_eligible'])
            self.assertEqual(len(D['source_events']),len(F['plan']['reader']['events']))
            self.assertEqual(len(D['cues']),len(F['sound']['cues']))
            print('fixture',k,'source',[(r['verb'],r['candidate_cues']) for r in D['source_events']],'cue',[(r['kind'],r['status'],r['possible_duplicate_contacts']) for r in D['cues']])
            if k==0:self.assertTrue(any(q['kind']=='footstep' for q in D['cues']))
            else:self.assertTrue(all(q['family']=='no_intrinsic_sound' for q in D['source_events']))
    def test_tamper(self):
        for field in ('source','sound','shots'):
            F=copy.deepcopy(self.fixtures[0])
            if field=='source':F[field]['units'][0]['text']+='changed'
            elif field=='sound':F[field]['cues'].pop()
            else:F[field]['shots'][0]['i'][0]+=1
            with self.assertRaises(ValueError):E.build_ledger(**F)
    def test_deterministic_placeholder_title_only(self):
        for F0 in self.fixtures:
            F=copy.deepcopy(F0);self.assertEqual(F['plan']['source']['title'],'untitled')
            F['source']=copy.deepcopy(F['source']);F['source']['title']='typed story'
            D=E.build_ledger(**F);B=D['source_binding'];self.assertTrue(B['placeholder_title_equivalent']);self.assertEqual(B['registered_title'],'typed story');self.assertEqual(B['plan_title'],'untitled');self.assertNotEqual(B['registered_source_sha256'],B['plan_source_sha256'])
            for variant in ('arbitrary title','semantic change','gap change'):
                Q=copy.deepcopy(F)
                if variant=='arbitrary title':Q['source']['title']='unknown different series'
                elif variant=='semantic change':Q['source']['units'][0]['text']+='changed'
                else:Q['source']['gaps'].append('changed')
                with self.assertRaises(ValueError):E.build_ledger(**Q)
    def test_voice_overlap_and_no_audio(self):
        F=copy.deepcopy(self.fixtures[0]);F['intent']['narration']='spoken';F['shots']['parents']['intent']=E.W.sha(E.W.canon(F['intent']));F['shots']['narration']=[dict(id='source-slot',text='original source narration',i=[0,720])]
        F['sound']=E.SP.build(F['motion'],F['shots'],F['wind'],F['skeletons'],F['motion_sha'])
        with patch.object(E.SW,'compute',side_effect=AssertionError('no compute')),patch.object(E.SW,'noise',side_effect=AssertionError('no noise')):
            D=E.build_ledger(**F)
        self.assertEqual(D['voice_status'],'HOLD_EXACT_SOURCE_VOICE_REQUIRED');self.assertTrue(all('source-slot' in q['voice_overlap'] for q in D['cues']))
        self.assertTrue(all(q['status']=='HOLD' for q in D['cues']))
    def test_actual_unbound_wind_bed_and_voice(self):
        F=copy.deepcopy(self.fixtures[0]);M=F['motion'];N=M['samples_n']-1
        raw=E.W.canon(dict(format='wind-1',spans=[dict(id='persistent',i=[0,N],speed=2.,direction=[1,0,0])]))
        source=dict(id='wind-source',version='1',commit='a'*40,sha256=E.W.sha(raw))
        contract=dict(format=WA.CONTRACT,source=source,motion_sha256=WA.digest(M),units='m/s',basis='rh-yup-m',hz=M['hz'],samples_n=M['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[dict(id='ambient',kind='wind',i=[0,N],source='unrelated model field',reason='author candidate')],gusts=[],ramps=[])
        F['wind']=dict(raw=raw,pin=dict(source=source,contract_sha256=WA.digest(contract)),contract=contract)
        F['intent']['narration']='spoken';F['shots']['parents']['intent']=E.W.sha(E.W.canon(F['intent']));F['shots']['narration']=[dict(id='narrator',text='original supplied slot',i=[0,N])]
        F['sound']=E.SP.build(M,F['shots'],F['wind'],F['skeletons'],F['motion_sha'])
        D=E.build_ledger(**F);c=next(x for x in D['cues'] if x['kind']=='wind')
        self.assertEqual(c['status'],'HOLD');self.assertEqual(c['voice_overlap'],['narrator'])
        self.assertEqual(D['wind_timing']['unbound_bed_cues'],[c['id']]);self.assertFalse(D['wind_timing']['quiet_verified'])
    def test_duplicate_voice_identity_disjoint_clock(self):
        F=copy.deepcopy(self.fixtures[0]);F['intent']['narration']='spoken';F['shots']['parents']['intent']=E.W.sha(E.W.canon(F['intent']))
        F['shots']['narration']=[dict(id='same-slot',text='first supplied text',i=[0,100]),dict(id='same-slot',text='second supplied text',i=[100,200])]
        F['sound']=E.SP.build(F['motion'],F['shots'],F['wind'],F['skeletons'],F['motion_sha'])
        with self.assertRaisesRegex(ValueError,'duplicate protected voice'):E.build_ledger(**F)
    def test_source_authored_mix_targets_two_native_scopes(self):
        from finish import mix_requirements as MIX
        from gates import soundtrack as ST
        for k,F0 in enumerate(self.fixtures):
            F=copy.deepcopy(F0);C=E.SP.XS.Motion(F['motion']).clock;shot=F['plan']['shots'][0]
            scope=dict(id='author-quiet',native_range=[0,60] if k==0 else [0,C.terminal_i],shot_ids=[shot['id']],source_ids=shot['units'],reason='Explicit original editorial quiet request, not measured silence')
            req=dict(format=MIX.FORMAT,clock=dict(hz=[C.hz.numerator,C.hz.denominator],samples_n=C.samples_n,sample_rate=48000,samples_per_channel=MIX.at(C.duration)),
                loudness=dict(lufs=-18,tolerance=1,reason='Explicit original author target') if k==0 else None,silences=[scope])
            F['intent']['mix_requirements']=req
            F['shots']=E.SH.derive(F['plan'],F['stage'],F['motion'],F['intent'])
            self.assertEqual(F['shots']['mix_requirements'],req)
            F['sound']=E.SP.build(F['motion'],F['shots'],F['wind'],F['skeletons'],F['motion_sha'])
            P=F['sound'];self.assertEqual(P['loudness'],req['loudness']);self.assertEqual(P['mix_requirements'],req)
            self.assertEqual(P['silences'][0]['samples'],[0,MIX.at(C.time(scope['native_range'][1]))])
            self.assertFalse(any(x['verdict']=='FAIL' for x in E.SP.check(P,F['motion'],F['shots'],F['wind'],F['skeletons'],F['motion_sha'])))
            self.assertEqual(MIX.whole_authored_silence(P),k==1)
            if k==0:
                self.assertEqual(ST.measured_loudness_decision(P,-18.5)[0],'PASS')
                self.assertEqual(ST.measured_loudness_decision(P,-20)[0],'FAIL')
                self.assertEqual(ST.measured_loudness_decision(dict(P,loudness=None),-18.5)[0],'NEEDS REVIEW')
                forged=copy.deepcopy(P);forged['loudness']['lufs']=-20
                self.assertTrue(any(x['verdict']=='FAIL' for x in E.SP.check(forged,F['motion'],F['shots'],F['wind'],F['skeletons'],F['motion_sha'])))
            D=E.build_ledger(**F);self.assertFalse(D['production_eligible']);self.assertEqual(D['status'],'NEEDS REVIEW')
            # Current actual registered intent, shot, and sound-plan gates
            # rederive the same data-only source requirements (no owner
            # production approval, sound synthesis or waveform read).
            from gates import voice
            with tempfile.TemporaryDirectory() as d:
                h=Path(d).resolve();m=Manifest(h/'manifest.json','original mix requirements')
                def put(i,kind,obj,parents=(),raw=None):
                    p=h/(i+'.json');p.write_bytes(E.W.canon(obj) if raw is None else raw);m.register(i,kind,p.name,parents=parents,draft=True);return p
                put('source','data',F['source']);put('plan','plan-2',F['plan'],['source'])
                sk=self.h/('tall.json' if k==0 else 'small.json');put('rig','skeleton',None,raw=sk.read_bytes())
                put('stage','stage',F['stage'],['plan']);put('motion','motion',F['motion'],['stage','rig'])
                intent_p=put('intent','audio-intent',F['intent'])
                self.assertEqual(voice.intent(GS.Ctx(R,{},intent_p,m=m,id='intent'))[0]['verdict'],'PASS')
                shots_p=put('shots','shot-plan',F['shots'],['plan','stage','motion','intent'])
                # Actual worker output includes registered direct role pins.
                ctx=GS.Ctx(R,{},shots_p,m=m,id='shots');entries=E.SH.registered(ctx);ids,n=E.SH.picks(entries)
                actual,_=E.SH.compile_entries(entries,ids,n);shots_p=put('shots','shot-plan',actual,['plan','stage','motion','intent'])
                self.assertEqual(E.SH.gate(GS.Ctx(R,{},shots_p,m=m,id='shots'))[0]['verdict'],'PASS')
                w=F['wind'];put('wind-source','wind-source',None,['motion'],raw=w['raw']);put('wind-contract','wind-contract',w['contract'],['motion','wind-source'])
                put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=w['pin']),['wind-source','wind-contract'])
                put('wind-field','wind-field',E.SP.wind_field(F['motion'],w),['motion','wind-source','wind-contract','wind-pin'])
                sound=E.SP.build(F['motion'],actual,w,F['skeletons'],F['motion_sha'])
                sp=put('sound','sound-plan',sound,['motion','shots','rig','wind-source','wind-contract','wind-pin','wind-field'])
                self.assertFalse(any(x['verdict']=='FAIL' for x in E.SP.gate(GS.Ctx(R,{},sp,m=m,id='sound'))))
                corrupt=copy.deepcopy(F['intent']);corrupt['mix_requirements']['clock']['samples_n']+=1
                ip=put('intent','audio-intent',corrupt)
                self.assertEqual(voice.intent(GS.Ctx(R,{},ip,m=m,id='intent'))[0]['verdict'],'FAIL')

            q=copy.deepcopy(F);q['intent']['mix_requirements']['silences'][0]['reason']='Foreign authored quiet reason'
            q['shots']['parents']['intent']=E.W.sha(E.W.canon(q['intent']))
            with self.assertRaisesRegex(ValueError,'audio intent'):E.build_ledger(**q)
            for bad in ('clock','source','overlap','loudness','contradiction'):
                r=copy.deepcopy(req)
                if bad=='clock':r['clock']['samples_n']+=1
                elif bad=='source':r['silences'][0]['source_ids']=['foreign']
                elif bad=='overlap':r['silences'].append(dict(scope,id='duplicate-overlap'))
                elif bad=='loudness':r['loudness']=dict(lufs=-18,tolerance=99,reason='Unbounded loudness escape')
                else:
                    if k==0:r['silences'][0]['native_range']=[0,C.terminal_i]
                    else:r['loudness']=dict(lufs=-18,tolerance=1,reason='Contradiction with full silence')
                with self.assertRaises(ValueError):
                    A=dict(F['intent'],mix_requirements=r);S=E.SH.derive(F['plan'],F['stage'],F['motion'],A)
                    E.SP.build(F['motion'],S,F['wind'],F['skeletons'],F['motion_sha'])
            # A protected full-shot narration slot is not an inter-word
            # silence, even when the declared exact clock contains a pause.
            with self.assertRaisesRegex(ValueError,'protected source narration'):
                MIX.plan_fields(req,C,F['shots']['shots'],[],[dict(id='narrator',kind='narration',i=[0,C.terminal_i])])
            self.assertFalse(MIX.whole_authored_silence(dict(P,slots=[{'i':[0,C.terminal_i],'kind':'narration'}])))
    def test_two_actual_registered_no_wind_diagnostic(self):
        from finish import source_acoustic_coverage as AC,reviewed_sound as RS
        for k,F in enumerate(self.fixtures):
            with self.subTest(source=k),tempfile.TemporaryDirectory() as d:
                h=Path(d).resolve();m=Manifest(h/'manifest.json','original unbound wind diagnostic');ids=[]
                def put(i,kind,o,parents=(),raw=None):
                    p=h/(i+'.json');p.write_bytes(E.W.canon(o) if raw is None else raw)
                    m.register(i,kind,p.name,parents=parents,draft=True);ids.append(i)
                put('source','data',F['source']);put('plan','plan-2',F['plan'],['source'])
                sk=self.h/('tall.json' if k==0 else 'small.json')
                put('rig','skeleton',None,raw=sk.read_bytes());put('stage','stage',F['stage'],['plan'])
                put('motion','motion',F['motion'],['stage','rig']);put('intent','audio-intent',F['intent'])
                put('shots','shot-plan',F['shots'],['plan','stage','motion','intent'])
                sound=E.SP.build(F['motion'],F['shots'],None,F['skeletons'],F['motion_sha'])
                put('sound','sound-plan',sound,['motion','shots','rig'])
                ctx=GS.Ctx(R,{},h/'sound.json',m=m,id='sound')
                checks=E.SP.gate(ctx)
                self.assertFalse(any(r['verdict']=='FAIL' for r in checks),checks)
                self.assertTrue(any(r['rule']=='SP-03' and r['verdict']=='NEEDS REVIEW' and 'not evidence of calm' in r['observed'] for r in checks))
                def snapshot():
                    return {i:dict(path=str(m.file(i)),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=bool(a.get('draft'))) for i,a in m.d['artifacts'].items() if i in ids}
                entries=snapshot();D=E.selected(entries)
                self.assertEqual(set(D['parents']),set(ids));self.assertEqual(D['status'],'NEEDS REVIEW');self.assertFalse(D['production_eligible'])
                self.assertEqual(len(D['source_events']),len(F['plan']['reader']['events']))
                self.assertEqual(len(D['cues']),len(sound['cues']));self.assertFalse(any(q['kind']=='wind' for q in D['cues']))
                self.assertFalse(D['wind_timing']['quiet_verified']);self.assertEqual(D['voice_slots'],[])
                hold=next(q for q in D['environment'] if q['field']=='wind_field_unbound')
                self.assertEqual(hold['status'],'HOLD');self.assertFalse(hold['quiet_verified'])
                self.assertFalse(hold['cues'])
                tasks=RS.obligations(D,{},[dict(cue=c['id'],asset=None,status='HOLD_NO_EXACT_LOCAL_BINDING',reasons=['no actual asset']) for c in D['cues']])
                task=next(q for q in tasks if q['id']=='environment:'+hold['id'])
                self.assertEqual(task['allowed'],[])
                ed,docs,source,units,events,actions,obligations=AC.native_docs(entries);self.assertEqual(ed,D);self.assertIsNone(docs['wind_field'])
                coverage=AC.coverage(ed,docs,source,units,events,actions,obligations)
                self.assertIn(task['id'],{q['id'] for q in coverage['existing_acoustic_tasks']});self.assertFalse(coverage['actual_silence_verified']);self.assertFalse(coverage['audio_bytes_read'])
                self.assertEqual(E.build(entries,diagnostic=True)[E.FILENAME],E.W.canon(D)+b'\n')
                root=h/E.FILENAME;root.write_bytes(E.W.canon(D));m.register('editorial',E.KIND,root.name,parents=ids,draft=True)
                self.assertEqual([q['verdict'] for q in E.gate(GS.Ctx(R,{},root,m=m,id='editorial'))],['PASS','NEEDS REVIEW'])
                # Partial explicit fields and malformed declarations can't
                # silently fall back to the no-wind path.
                put('wind-source','wind-source',None,['motion'],raw=F['wind']['raw'])
                with self.assertRaisesRegex(ValueError,'partial selected native wind'):E.selected(snapshot())
                (h/'wind-source.json').write_bytes(b'{"format":"foreign"}');m.register('wind-source','wind-source','wind-source.json',parents=['motion'],draft=True)
                with self.assertRaisesRegex(ValueError,'malformed or foreign selected wind'):E.selected(snapshot())
    def test_registered_metadata_replay_and_guard_only_refusal(self):
        F=self.fixtures[0]
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve();m=Manifest(h/'manifest.json','original sound fixture');ids=[]
            def put(i,k,o,parents=(),raw=None,guards=()):
                p=h/(i+'.json');p.write_bytes(E.W.canon(o) if raw is None else raw);m.register(i,k,p.name,parents=parents,guard_parents=guards);ids.append(i)
            put('source','data',F['source']);put('plan','plan-2',F['plan'],['source'])
            owner=F['plan']['characters'][0]['id'];sk=self.h/'tall.json'
            put('rig','skeleton',None,raw=sk.read_bytes());put('stage','stage',F['stage'],['plan']);put('motion','motion',F['motion'],['stage','rig']);put('intent','audio-intent',F['intent'])
            put('shots','shot-plan',F['shots'],['plan','stage','motion','intent'])
            wind=F['wind'];put('wind-source','wind-source',None,['motion'],raw=wind['raw']);put('wind-contract','wind-contract',wind['contract'],['motion','wind-source']);put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=wind['pin']),['wind-source','wind-contract']);put('wind-field','wind-field',E.SP.wind_field(F['motion'],wind),['wind-source','wind-contract','wind-pin','motion'])
            put('sound','sound-plan',F['sound'],['motion','shots','rig','wind-source','wind-contract','wind-pin','wind-field'])
            E0={i:dict(path=str(m.file(i)),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=bool(a.get('draft'))) for i,a in m.d['artifacts'].items()}
            D=E.selected(E0);out=h/E.FILENAME;out.write_bytes(E.W.canon(D));m.register('editorial',E.KIND,out.name,parents=ids,draft=True)
            c=GS.Ctx(R,{},out,m=m,id='editorial');self.assertEqual([f['verdict'] for f in E.gate(c)],['PASS','NEEDS REVIEW'])
            q=copy.deepcopy(D);q['cues'].pop();out.write_bytes(E.W.canon(q));m.register('editorial',E.KIND,out.name,parents=ids,draft=True);self.assertEqual(E.gate(c)[0]['verdict'],'FAIL')
            # Omitted raw source is never filled from the guard closure.
            m.register('editorial',E.KIND,out.name,parents=[i for i in ids if i!='source'],guard_parents=['source'],draft=True);self.assertEqual(E.gate(c)[0]['verdict'],'FAIL')
    def test_acoustic_scope_gate(self):
        from finish import acoustic_review as ACR,reviewed_sound as RS
        from manifest import reviewable
        import policy as PL
        from keys import make
        for k,F in enumerate(self.fixtures):
            with tempfile.TemporaryDirectory() as d:
                h=Path(d).resolve();outdir=h/'out';outdir.mkdir();trust,keys=make(h/'keys',{'owner':'owner'})
                m=Manifest(outdir/'manifest.json','original acoustic fixture',trust=trust);ids=[]
                def put(i,kind,o,parents=(),raw=None):
                    p=outdir/(i+'.json');p.write_bytes(E.W.canon(o) if raw is None else raw);m.register(i,kind,p.name,parents=parents);ids.append(i)
                put('source','data',F['source']);put('plan','plan-2',F['plan'],['source'])
                sk=self.h/('tall.json' if k==0 else 'small.json')
                put('rig','skeleton',None,raw=sk.read_bytes());put('stage','stage',F['stage'],['plan']);put('motion','motion',F['motion'],['stage','rig']);put('intent','audio-intent',F['intent'])
                put('shots','shot-plan',F['shots'],['plan','stage','motion','intent']);wind=F['wind']
                put('wind-source','wind-source',None,['motion'],raw=wind['raw']);put('wind-contract','wind-contract',wind['contract'],['motion','wind-source']);put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=wind['pin']),['wind-source','wind-contract']);put('wind-field','wind-field',E.SP.wind_field(F['motion'],wind),['wind-source','wind-contract','wind-pin','motion'])
                put('sound','sound-plan',F['sound'],['motion','shots','rig','wind-source','wind-contract','wind-pin','wind-field'])
                entries={i:dict(path=str(m.file(i)),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=bool(a.get('draft'))) for i,a in m.d['artifacts'].items()}
                ledger=E.selected(entries);p=outdir/E.FILENAME;p.write_bytes(E.W.canon(ledger));m.register('editorial',E.KIND,p.name,parents=ids,draft=True)
                c=GS.Ctx(R,{},p,m=m,id='editorial');Q=ACR.review_queue(c)
                self.assertFalse(Q['source_permission_current']);self.assertFalse(Q['production_eligible']);self.assertEqual(len(Q['tasks']),sum(len(ledger[z]) for z in ('cues','source_events','unheard','environment','object_events','voice_slots')))
                self.assertTrue(any(t['id'].startswith('environment:') for t in Q['tasks']))
                verdict=GS.run_gates(m,'editorial',PL.POLICY,c);self.assertEqual(verdict['acoustic-review'],'NEEDS REVIEW')
                gate=m.verdict('editorial','acoustic-review',ACR.RULES);held=[x for x in gate['evidence'] if x['verdict']=='NEEDS REVIEW'];self.assertTrue(held);self.assertTrue(all(not reviewable(x) for x in held))
                m.source('exact original disposable source fixture metadata',True,keys['owner']);Q=ACR.review_queue(c);self.assertTrue(Q['source_permission_current']);self.assertFalse(Q['production_eligible']);self.assertTrue(any(t['state']=='AWAITING_INDEPENDENT_SOURCE_DISPOSITION' for t in Q['tasks']))
                fake=outdir/'forged-binding.json';fake.write_bytes(E.W.canon({'full_editorial':ledger,'status':'approved'}));m.register('binding',RS.KIND,fake.name,parents=ids)
                with self.assertRaises(ValueError):ACR.review_queue(c,'binding')
                # A changed current source version/parent cannot be hidden by
                # the same stored editorial and review payload.
                q=outdir/'source.json';q.write_bytes(q.read_bytes()+b' ');m.register('source','data',q.name)
                self.assertEqual(ACR.gate(c)[0]['verdict'],'FAIL')
    def test_possible_same_stance_duplicate_no_auto_deletion(self):
        F=copy.deepcopy(self.fixtures[0]);q=next(c for c in F['motion']['contacts'] if c['id']==F['sound']['cues'][0]['cause']['id'])
        c=copy.deepcopy(q);c['id']='planted-auxiliary';c['a']['patch']=c['a']['part'][0]+'heel';F['motion']['contacts'].append(c)
        F['motion_sha']=E.W.sha(E.W.canon(F['motion']));F['wind']['contract']['motion_sha256']=WA.digest(F['motion']);F['wind']['pin']['contract_sha256']=WA.digest(F['wind']['contract']);F['shots']['parents']['motion']=F['motion_sha']
        F['sound']=E.SP.build(F['motion'],F['shots'],F['wind'],F['skeletons'],F['motion_sha'])
        D=E.build_ledger(**F);dup=next(q for q in D['cues'] if q['cause']['id']=='planted-auxiliary');self.assertEqual(dup['status'],'HOLD');self.assertEqual(dup['possible_duplicate_contacts'],[q['id']])
        self.assertEqual(len(D['cues']),len(F['sound']['cues']))
    def test_unknown_source_event_no_guess(self):
        # No false material/acoustic attribution is allowed for a source-only
        # mechanism (native implementation is explicitly absent).
        F=copy.deepcopy(self.fixtures[1]);D=E.build_ledger(**F);self.assertEqual(D['voice_slots'],[]);self.assertTrue(any(q['field']=='place_acoustics' for q in D['environment']));self.assertFalse(any(q['kind']=='wind' for q in D['cues']))
if __name__=='__main__':unittest.main()
