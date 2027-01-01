"""Metadata-only narrator BODY scope and actual numerical source route.

Pure record fixtures deliberately contain throwaway metadata, not signed
owner/production approval. Registered approval replays actual reviewer
signatures only in the separate manifest verifier.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT)]
from plan import planner,story
from motion import narrator_disposition as ND,layout as L,stage as ST
from f5_generality import contract
from f6_motion import numeric_skeleton,S
def fixture_record(P,raw):
    events=ND.roster(P);assert len(events)==1;event=events[0]
    def pin(i,h='f'*64,**kw):return dict(id=i,version=1,fingerprint='a'*64,sha256=h,**kw)
    sp=dict(format='reviewed-narrator-source-speech-1',mode='narrator_only',authority='SOURCE_SPEECH_TREATMENT_ONLY_NO_BODY_OR_AUDIO_APPROVAL',
        inputs=dict(plan=pin('plan',ND.sha(raw)),intent=pin('intent'),narration=pin('nset'),reviewed_timing=pin('reviewed-timing')),review_sha256='b'*64,
        events=[dict(**event,reviewed_source_disposition=dict(task_id='event:'+event['event'],decision='NARRATED',word_range=[0,1],shot_id=None,observed='synthetic fixture only'),mouth_policy=ND.MOUTH,body_authority='NONE')])
    bodies=[a['id'] for a in P['actions'] if a['actor']==event['actor'] and a['role']=='told' and a['verb']=='wait']
    shot_ids=[s['id'] for s in P['shots'] if max(s['f'][0],event['frame_window'][0])<min(s['f'][1],event['frame_window'][1])]
    body=dict(format=ND.BODY_FORMAT,plan_sha256=P['plan_sha256'],source_speech_sha256=ND.sha(ND.canon(sp)),
      events=[dict(event=event['event'],action=event['action'],actor=event['actor'],frame_window=event['frame_window'],mode='BODY',body_actions=bodies,shots=shot_ids,reason='Explicit source wait body action already establishes pose; original speech recounted by narrator only',mouth_policy=ND.MOUTH,audio_policy=ND.AUDIO)])
    return dict(format=ND.FORMAT,authority=ND.AUTHORITY,plan_semantic_sha256=P['plan_sha256'],inputs=dict(**sp['inputs'],body_review=pin('body',ND.sha(ND.canon(body)),kind=ND.BODY)),
        source_speech=sp,body_review=body,body_review_sha256='c'*64,production_eligible=False)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();base=Path(cls.tmp.name).resolve();cls.paths={k:numeric_skeleton(base,k) for k in ('small','tall')}
        cls.case=dict(text='In a shop, a clerk waits and says "Hello" to a customer.',actors={'clerk':('small',-1,0,75),'customer':('tall',1,1,240)},props={})
        cls.p=planner.make(story.text_source(cls.case['text']),delivery_rates=(24,48,60))
        assert not cls.p['unresolved'],cls.p['unresolved']
        cls.raw,cls.ct,cls.ss=contract(cls.p,cls.case,cls.paths)
        cls.d=fixture_record(cls.p,cls.raw);cls.b=ND.canon(cls.d)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_source_body_plan_layout_native_preserve_source_speech(self):
        rows=ND.validate(self.p,self.b,plan_raw=self.raw);self.assertEqual(len(rows),1)
        lo=L.generate(self.raw,self.ct,self.ss,narrator_disposition=self.b)['layout'];self.assertEqual(lo['narrator_disposition_sha256'],ND.sha(self.b))
        stage=ST.from_plan(self.p,lo,narrator_disposition=self.b)
        self.assertFalse(ST.problems(stage));self.assertTrue(ND.native_stage_scope(stage))
        event=next(iter(rows));r=next(x for x in stage['requests'] if x['id']==event)
        self.assertEqual(r['verb'],'narrator_recount')
        self.assertEqual(stage['source_performance'][0]['source_speech']['words'],self.d['source_speech']['events'][0]['words'])
        self.assertEqual(stage['source_performance'][0]['body_treatment']['body_actions'],self.d['body_review']['events'][0]['body_actions'])
        self.assertTrue(any(q['verb']=='idle' and q['id'] in self.d['body_review']['events'][0]['body_actions'] for q in stage['requests']))
        m,c,why=S.solve_bundle(stage,self.paths,width=160,height=120)
        self.assertIsNotNone(m,why)
        actual=[s for s in m['state']['clerk'] if s.get('request')==event];self.assertEqual(len(actual),1)
        self.assertEqual(actual[0]['action'],'narrator_recount');self.assertIn('no actor lip or voice',actual[0]['purpose'])
        self.assertTrue(any(x['field']=='requests.'+event+'.source_narrator_recount' for x in m['declared']))
        self.assertTrue(m['solver']['diagnostic_only'])
    def test_raw_layout_or_unreviewed_speech_still_blocked(self):
        with self.assertRaises(L.ReviewRequired):L.generate(self.raw,self.ct,self.ss)
        lo=L.generate(self.raw,self.ct,self.ss,narrator_disposition=self.b)['layout']
        stage=ST.from_plan(self.p,lo)
        self.assertTrue(any('missing or stale separate exact selected narrator' in q['why'] for q in stage['unresolved']))
        self.assertFalse(any(r['verb']=='narrator_recount' for r in stage['requests']))
        with self.assertRaises(ValueError):L.generate(self.raw,self.ct,self.ss,narrator_disposition=self.b+b' not json')
    def test_no_fake_idle_wrong_actor_stale_words_and_omitted_body(self):
        mutations=[lambda d:d['body_review']['events'][0].update(body_actions=[]),
          lambda d:d['body_review']['events'][0].update(body_actions=[d['body_review']['events'][0]['action']]),
          lambda d:d['source_speech']['events'][0].update(words='invented'),
          lambda d:d['body_review']['events'][0].update(actor='customer'),
          lambda d:d['body_review']['events'][0].update(mode='CUTAWAY',body_actions=[]),
          lambda d:d['source_speech']['events'][0]['reviewed_source_disposition'].update(decision='VISUAL_CARRY_REQUIRED'),
          lambda d:d['source_speech']['events'][0]['reviewed_source_disposition'].update(word_range=[-1,1]),
          lambda d:d['source_speech']['events'][0]['source'].update(span=[-10,-1]),
          lambda d:d['body_review']['events'][0].update(mouth_policy='LIP_SYNC')]
        for change in mutations:
            d=copy.deepcopy(self.d);change(d)
            # Recompute unsigned candidate hashes so negative isn't merely a
            # stale byte hash; exact semantic/role coverage must still refuse.
            d['body_review']['source_speech_sha256']=ND.sha(ND.canon(d['source_speech']))
            with self.assertRaises(ValueError):ND.validate(self.p,ND.canon(d),plan_raw=self.raw)
    def test_source_speech_without_independent_body_treatment_is_held(self):
        p=planner.make(story.text_source('In a shop, a clerk says "Hello" to a customer.'),delivery_rates=(24,48,60))
        d=fixture_record(p,ND.canon(p));self.assertFalse(d['body_review']['events'][0]['body_actions'])
        with self.assertRaisesRegex(ValueError,'speech is not a body action'):
            ND.validate(p,ND.canon(d),plan_raw=ND.canon(p))
if __name__=='__main__':unittest.main(verbosity=2)
