"""Actual unrelated background/voice timing metadata, no audio or provider."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from finish import source_acoustic_coverage as A,sound_scene_coverage as SC,sound_editorial as E,procedural_sound_source as PS
from world import wind_adapter as WA
import sound_background_context as B
import source_acoustic_coverage as AC
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        B.Tests.setUpClass();cls.rows=[];cls.wind_inputs=[]
        for p,st,m,sh,ed in B.Tests.rows:
            I=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original numerical diagnostic')
            raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,m['samples_n']-1],speed=0.,direction=[1,0,0])]))
            pin=dict(id='fixture',version='1',commit='a'*40,sha256=E.W.sha(raw));contract=dict(format=WA.CONTRACT,source=pin,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
            wind=dict(raw=raw,pin=dict(source=pin,contract_sha256=WA.digest(contract)),contract=contract)
            sk={i:json.loads((Path(B.Tests.tmp.name)/r['path']).read_bytes()) for i,r in m['skeletons'].items()}
            sp=E.SP.build(m,sh,wind,sk,E.W.sha(E.W.canon(m)))
            docs=dict(plan=p,motion=m,stage=st,shots=sh,intent=I,sound=sp)
            source=p['source'];units,events,actions,_=E.SSE.event_map(source,p,None);O=E.SSE.compile_obligations(source,p,None)
            d=A.coverage(ed,docs,source,units,events,actions,O)
            cls.rows.append((ed,docs,d))
            # Actual native clock and an explicitly unrelated authored field
            # model. This is a bed work order, never source-proven wind/audio.
            wr=E.W.canon(dict(format='wind-1',spans=[dict(id='persistent',i=[0,m['samples_n']-1],speed=.5,direction=[1,0,0])]))
            wp=dict(id='fixture',version='1',commit='a'*40,sha256=E.W.sha(wr))
            wc=copy.deepcopy(contract);wc.update(source=wp,events=[dict(id='authored-bed',kind='wind',i=[0,m['samples_n']-1],source='unrelated author model field',reason='numeric only')])
            w2=dict(raw=wr,pin=dict(source=wp,contract_sha256=WA.digest(wc)),contract=wc)
            sp2=E.SP.build(m,sh,w2,sk,E.W.sha(E.W.canon(m)));ed2=E.build_ledger(source,p,None,st,m,sh,I,sp2,E.W.sha(E.W.canon(m)),w2,sk)
            wd=dict(docs,sound=sp2);coverage=A.coverage(ed2,wd,source,units,events,actions,O)
            cls.wind_inputs.append((ed2,wd,coverage))
            cls.rows[-1]=(*cls.rows[-1],coverage)
    @classmethod
    def tearDownClass(cls):B.Tests.tearDownClass()
    def test_two_actual_actor_scene_sweeps(self):
        for ed,docs,D,wind in self.rows:
            d=D['scene_sound_coverage'];N=ed['samples_per_channel'];self.assertEqual(d['scope'],[0,N]);self.assertFalse(d['actual_audio_verified']);self.assertEqual(len(d['cue_context']),len(ed['cues']))
            times=[x['samples'] for s in d['shots'] for x in s['intervals']];self.assertEqual(times[0][0],0);self.assertEqual(times[-1][1],N);self.assertTrue(all(a[1]==b[0] for a,b in zip(times,times[1:])))
            self.assertTrue(all(not q['scheduled'] and q['acoustic_force'] is None for q in d['cue_context']))
            self.assertTrue(any(f['planned_actor_role'] in ('BACKGROUND_EXTRA','OFF_CAMERA') for q in d['cue_context'] for f in q['fragments']))
            self.assertTrue(any(x['status']=='UNASSIGNED_NO_INFERRED_SILENCE' for s in d['shots'] for x in s['intervals']))
            bd=wind['scene_sound_coverage'];bed=next(q for q in bd['cue_context'] if q['span_type']=='PERSISTENT_BED')
            self.assertEqual(len(bed['fragments']),len(bd['shots']));self.assertEqual(bed['fragments'][0]['role'],'ONSET_FRAGMENT');self.assertTrue(all(f['role']=='CONTINUING_BED_NO_RESTART' for f in bed['fragments'][1:]))
            self.assertIn('HOLD_UNBOUND_SOURCE_EVENT',bed['flags']);self.assertIn('REVIEW_PERSISTENT_BED_CROSS_SHOT_NO_RESTART',bed['flags']);self.assertFalse(bed['scheduled'])
            self.assertIn('HOLD_UNBOUND_WIND_BED_FRAGMENT',bed['flags'])
            for f in bed['fragments']:
                self.assertEqual(f['wind_source_fragments'],[dict(samples=f['samples'],source_event_ids=[],status='HOLD_UNBOUND_SOURCE_WIND_FRAGMENT',no_new_cue=True)])
                self.assertEqual(f['source_units_present'],[])
            print('actual scene shots',len(d['shots']),'cues',len(d['cue_context']),'cross-shot',[(c['cue'],c['fragments']) for c in d['cue_context'] if len(c['fragments'])>1])
    def test_wind_fragment_exact_source_clock(self):
        for ed,docs,D in self.wind_inputs:
            args=(D['existing_acoustic_tasks'],D['context_obligations'],D['declared_narration_words'],D['declared_narration_gap_fragments'],[])
            for fault in ('gap','phantom-owner','voice','split'):
                e=copy.deepcopy(ed);f=e['wind_timing']['bed_coverage'][0]['fragments'][0]
                if fault=='gap':f['samples'][0]+=1
                elif fault=='phantom-owner':f['source_event_ids']=['foreign']
                elif fault=='voice':f['voice_protection']['quiet_verified']=True
                else:
                    parts=e['wind_timing']['bed_coverage'][0]['fragments'];f['samples'][1]-=1
                    parts.append(dict(copy.deepcopy(f),samples=[f['samples'][1],f['samples'][1]+1]))
                with self.subTest(fault=fault),self.assertRaises(ValueError):SC.derive(e,docs,*args)
    def test_missing_cue_cut_voice_and_tail_mutations(self):
        ed,docs,D,_=self.rows[0]
        args=(D['existing_acoustic_tasks'],D['context_obligations'],D['declared_narration_words'],D['declared_narration_gap_fragments'],[])
        for fault in ('cue','tail','cause','cut','voice','source','native_receiver'):
            e=copy.deepcopy(ed);d=copy.deepcopy(docs);q=e['cues'][0]
            if fault=='cue':e['cues'].pop()
            elif fault=='tail':q['samples'][1]+=1
            elif fault=='cause':q['cause']['id']='foreign'
            elif fault=='cut':d['shots']['shots'][0]['i'][1]-=1
            elif fault=='voice':e['voice_slots']=[dict(id='invented',samples=[0,20],kind='dialogue')]
            elif fault=='source':next(r for r in e['source_events'] if q['id'] in r['candidate_cues'])['candidate_cues'].remove(q['id'])
            else:q['material']='foreign'
            with self.subTest(fault=fault),self.assertRaises(ValueError):SC.derive(e,d,*args)
        # A re-sealed cue plan cannot attach unsupported diegetic audio to
        # the canonical narrator-only shots metadata.
        forged=copy.deepcopy(docs['shots']);forged['dialogue']=[dict(id='invented',speaker=docs['plan']['characters'][0]['id'],text='not source speech',i=[0,10])]
        with self.assertRaisesRegex(ValueError,'unsupported/foreign source speech or dialogue'):
            E.build_ledger(docs['plan']['source'],docs['plan'],None,docs['stage'],docs['motion'],forged,docs['intent'],docs['sound'],E.W.sha(E.W.canon(docs['motion'])),None,{})
        # Exact numerical procedural role, planted split across cut: no
        # reusing full generic profile as a separate impact or automatic tail.
        q=copy.deepcopy(next(q for q in ed['cues'] if q['kind']=='footstep'));r=q['source_spatial_context'];cut=r['shot_intersections'][0];a,b=cut['samples'];r['shot_intersections']=[dict(cut,samples=[a,a+1],planned_role='FOCUS'),dict(cut,samples=[a+1,b],shot='different',planned_role='FOCUS')]
        with self.assertRaisesRegex(ValueError,'cross-shot tail'):PS.require_focused_contact(q,r['source_event_ids'])
class Narration(unittest.TestCase):
    def test_actual_declared_narration_gap_and_silence_not_audio(self):
        with tempfile.TemporaryDirectory() as t:
            m,ids,snap,*_=AC.actual(Path(t).resolve()/'quiet',0,'A guard walks quietly along a stone corridor.','A guard walks quietly.')
            forbidden=m.file('archive-audio').resolve();op=Path.open
            def checked(p,*a,**k):
                if p.resolve()==forbidden:raise AssertionError('no audio read')
                return op(p,*a,**k)
            with patch.object(Path,'open',checked):D=A.work_live(m,ids)
            d=D['scene_sound_coverage'];self.assertTrue(d['source_silence_language']);self.assertFalse(d['actual_quiet_verified']);self.assertTrue(any(x['protected_voice_tasks'] for s in d['shots'] for x in s['intervals']));self.assertTrue(any(g['quiet_verified'] is False for s in d['shots'] for g in s['declared_visual_gaps']))
            self.assertTrue(any('HOLD_PROTECTED_VOICE_OVERLAP' in c['flags'] for c in d['cue_context']))
if __name__=='__main__':unittest.main()
