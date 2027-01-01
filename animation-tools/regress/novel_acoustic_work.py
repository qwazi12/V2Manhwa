"""Original native source + exact sound work metadata, no media or signing keys."""
import copy,sys,importlib.util,unittest
from pathlib import Path
from types import SimpleNamespace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from finish import novel_acoustic_work as N,acoustic_review as A,sound_editorial as E
from world import wind_adapter as WA
from f6_wind_adapter import pin,span
from sound_wind_clock import control
spec=importlib.util.spec_from_file_location('actual_procedural_source_controls',R/'regress/procedural_sound_source.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        module.Cases.setUpClass();cls.docs=module.Cases.docs
    @classmethod
    def tearDownClass(cls):module.Cases.tearDownClass()
    def test_two_exact_source_examples(self):
        for k in (0,1):
            m,rec,snap=self.docs[k,True];work=N.build(snap);self.assertEqual(work['samples_per_channel'],144000);self.assertEqual(work['carrier']['id'],'sound');self.assertEqual(len({x['owner_gate'] for x in work['tasks']}),len(work['tasks']));self.assertEqual(len({x['reviewer_gate'] for x in work['tasks']}),len(work['tasks']))
            sentinel=next(x for x in work['tasks'] if x['context']=='source_acoustic_language')
            self.assertEqual([x['quote'] for x in sentinel['source_spans']],['quietly'] if k==0 else ['loud','click'])
            self.assertTrue(sentinel['related_source_actions']);self.assertTrue(sentinel['planned_camera_context'])
            self.assertTrue(all(not x['protected_voice']['quiet_verified'] for x in sentinel['related_source_actions']))
            self.assertTrue(all(x['actual_sound_source_visibility'] is None for x in sentinel['planned_camera_context']))
            self.assertIsNone(sentinel['audible_emitter']);self.assertIsNone(sentinel['exact_acoustic_onset_sample']);self.assertEqual(sentinel['allowed_metadata_dispositions'],[])
            # Actual registered editorial queue; no source permission or keys,
            # and no second task IDs or invented voice/mix. This calls the
            # shipped acoustic gate independently over current native parents.
            ed=E.selected(snap);file=m.path.parent/'editorial.json';file.write_bytes(E.W.canon(ed));m.register('editorial',E.KIND,file.name,parents=list(snap),draft=True)
            c=SimpleNamespace(m=m,id='editorial',file=file);out=A.review_queue(c);rows={x['id']:x for x in out['tasks']}
            self.assertEqual(rows[sentinel['id']]['novel_acoustic_work'],sentinel)
            self.assertEqual(out['novel_acoustic_work_sha256'],N.digest(work));self.assertFalse(out['source_permission_current']);self.assertFalse(out['production_eligible'])
            findings=A.gate(c);self.assertEqual(findings[0]['verdict'],'PASS')
            ev=next(x['evidence'] for x in findings if x.get('entity')==sentinel['id'])
            self.assertEqual(ev['novel_acoustic_work_scope_sha256'],sentinel['work_scope_sha256']);self.assertTrue(ev['metadata_only']);self.assertEqual(ev['allowed_metadata_dispositions'],[])
            print(k,'exact novel source span',sentinel['source_spans'],'unknown emitter',sentinel['audible_emitter'])
    def test_stale_or_unverified_not_scheduled(self):
        for k in (0,1):
            m,_,snap=self.docs[k,True];work=N.build(snap)
            for q in work['tasks']:
                if q['context']=='source_acoustic_language':
                    for decision in ('USE_ANY_PROCEDURAL','SOURCE_IS_SILENT','REVIEW_STYLIZED_EXISTING_WIND_BED_METADATA_ONLY'):
                        with self.assertRaises(ValueError):N.proposal(work,q['id'],decision)
                    with self.assertRaises(ValueError):N.reviewed(m,list(snap),q['id'],'SOURCE_IS_SILENT','no actual signatures or authorization')
            # Explicit negative: an unsigned/inert test verdict, even with
            # exact task-shaped metadata, is not a person or approval.
            q=next(x for x in work['tasks'] if x['context']=='source_acoustic_language')
            gate=q['owner_gate'];fake=dict(rule='NAC-OWNER',verdict='PASS',observed='inert unsigned negative control only',payload=q)
            m.record('sound',gate,'PASS',[fake],N.RULES)
            with self.assertRaisesRegex(ValueError,'invalid exact signer'):N.signed(m,'sound',gate,'owner',fake)
            with self.assertRaisesRegex(ValueError,'missing exact signed'):N.signed(m,'sound',q['reviewer_gate'],'reviewer',fake)
            stale=copy.deepcopy(snap);stale['source']['version']+=1
            with self.assertRaises(ValueError):N.build(stale)
            wrong=dict(snap,source=self.docs[1-k,True][2]['source'])
            with self.assertRaises(ValueError):N.build(wrong)
    def test_exact_wind_profile_component_not_persistent_or_guessed(self):
        # Independent original source and actual rederived wind field/engine
        # cue on a numeric fixture, NOT a complete approved source stage.
        for k in (0,1):
            p,m,es,ac,_,_,_=control(k);e=next(x for x in es.values() if x['verb']=='gust');T=p['timing']['actions'][ac[e['id']]['id']];a=T['effect']*5;b=a+20;C=E.SWORLD.MotionClock.from_motion(m)
            for persistent in (False,True):
                w=dict(format='wind-1',spans=[span('before',0,a,1 if persistent else 0),span('gust',a+1,b-1,5),span('after',b,m['samples_n']-1,1 if persistent else 0)])
                raw,wp,ct=pin(m,w,metadata=dict(events=[dict(id='source-gust',kind='gust',i=[a,b],source=e['quote'],reason='authored numeric gust')],gusts=[dict(at_i=a+1,event_id='source-gust',source='explicit transition'),dict(at_i=b,event_id='source-gust',source='explicit return')]))
                wind=dict(raw=raw,pin=wp,contract=ct);sp=E.SP.build(m,{},wind,{},'a'*64);n=sp['cues'][0];q=dict(id=n['id'],cause=n['cause'],kind=n['kind'],native_i=n['i'],samples=[E.SWORLD.sample(C,i) for i in n['bed_i']],source_requirement=n['source'],voice_overlap=[],reasons=['continuous wind field is not measured audible acoustic placement'])
                wt=E.SWORLD.wind_source_links(p,m,es,ac,WA.adapt(m,raw,wp,ct),[q],[])
                ed=dict(cues=[q],wind_timing=wt,sample_rate=48000,scope=[0,C.terminal_i],samples_per_channel=E.SWORLD.sample(C,C.terminal_i));src=dict(id=e['id'],family='wind')
                candidate=N.wind_candidate(ed,sp,src)
                if persistent:self.assertIsNone(candidate)
                else:
                    self.assertEqual(candidate['samples'],q['samples']);self.assertEqual(candidate['source_event'],e['id']);self.assertFalse(candidate['acoustic_onset_verified'])
                    self.assertEqual(candidate['profile'],list(E.SW.profile(n)[0]));self.assertIsNone(candidate['emitter']['spatial_location'])
                    # A pure candidate can produce a *request* only; live
                    # review always requires full source rederive/grant.
                    task=dict(id='source:'+e['id'],work_scope_sha256=N.digest(candidate),allowed_metadata_dispositions=[candidate['treatment']],procedural=candidate)
                    draft=N.proposal({'tasks':[task]},task['id'],candidate['treatment'])
                    self.assertFalse(draft['media_authorized']);self.assertFalse(draft['production_eligible'])
                    for fault in ('overlap','shared','lexical','wrong cue','profile'):
                        d=copy.deepcopy(ed);s=copy.deepcopy(sp);x=copy.deepcopy(src)
                        if fault=='overlap':d['cues'][0]['voice_overlap']=['narrator']
                        elif fault=='shared':d['wind_timing']['source_links'].append(dict(d['wind_timing']['source_links'][0],source_event='foreign'))
                        elif fault=='lexical':x['source_acoustic_holds']=['source-acoustics:unit']
                        elif fault=='wrong cue':s['cues'][0]['i']+=1
                        else:s['cues'][0]['speed']=0
                        self.assertIsNone(N.wind_candidate(d,s,x),fault)
if __name__=='__main__':unittest.main()
