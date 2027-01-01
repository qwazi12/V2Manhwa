"""Source-only spoken quote ambiguity, independently compared original text.
No actual speech, waveform, model, keys, native animation or approval."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from f5_source_plan_effects import reading,event,entity,rec
from plan import story,story_scene_assembly as SA
from narration import source_dialogue_work as N
from regress.scene_local_timing import fixture

def concurrent(k,repeat=False,interrupt=False):
    a,b,c,d,p,q=('Nia','Sol','Ivo','Uma','shop','hall') if k==0 else ('Rui','Tess','Mara','Oren','library','workshop')
    u,v='Hello',('Hello' if repeat else 'Goodbye')
    text=f'{a} says "{u}" to {b} in a {p} while {c} says "{v}" to {d} in a {q}.'
    rows=[entity('p1',1,'a '+p,'place',p),entity('a1',1,a,'person',a),entity('b1',1,b,'person',b),event('s1',1,'says','speak','a1',nth=1,places=[['in','p1'],['to','b1']],target='b1',says=u),
          entity('p2',1,'a '+q,'place',q),entity('a2',1,c,'person',c),entity('b2',1,d,'person',d),event('s2',1,'says','speak','a2',nth=2,places=[['in','p2'],['to','b2']],target='b2',says=v),
          rec('ord','order',1,'while',first='s1',second='s2',relation='during')]
    if interrupt:
        text=text[:-1]+'; the words overlap.'
        rows.append(rec('unread','unresolved',1,'the words overlap',reason='unsupported',why='exact speaker/word interruption relation unspecified'))
    return story.text_source(text,'typed story'),reading(text,rows)
class Tests(unittest.TestCase):
    def test_actual_cross_location_and_duplicate_quote_fault(self):
        for k in (0,1):
            src,r=concurrent(k);self.assertFalse(r['unresolved']);v=N.derive(src,r);rows=v['speech_events'];self.assertEqual(len(rows),2)
            self.assertEqual([x['source_speaker'] for x in rows],['a1','a2']);self.assertEqual([x['source_addressee'] for x in rows],['b1','b2'])
            self.assertEqual([x['exact_quote']['text'] for x in rows],['Hello','Goodbye'])
            rel=v['source_timing_relations'][0];self.assertTrue(rel['source_simultaneous_event_claim']);self.assertTrue(rel['distinct_source_locations']);self.assertIsNone(rel['exact_acoustic_overlap']);self.assertIsNone(rel['exact_interrupt_sample'])
            self.assertIn('CROSS_LOCATION_CONCURRENT_SPEECH_REQUIRES_EXPLICIT_EDITORIAL_AND_DIEGETIC_CONTEXT',rel['holds'])
            with self.assertRaisesRegex(ValueError,'conflicting independent location cues'):SA.compile(src,r)
            self.assertTrue(all(x['editorial'] is None for x in rows))
            same,rr=concurrent(k,repeat=True);self.assertFalse(rr['unresolved'])
            words=[a for a in rr['account'] if a['how']=='words'];self.assertEqual(len(words),4)
            o=N.derive(same,rr);self.assertEqual(len(o['source_quote_inventory']),2)
            self.assertTrue(all(x['source_event_claims']==['s1','s2'] and x['unique_exact_speech_owner'] is None for x in o['source_quote_inventory']))
            self.assertTrue(all(x['exact_quote'] is None and 'SOURCE_QUOTE_OWNERSHIP_AMBIGUOUS_OR_WORDS_DIFFER' in x['holds'] for x in o['speech_events']))
            src2,r2=concurrent(k,interrupt=True);v2=N.derive(src2,r2)
            self.assertEqual(v2['untyped_interruptions_or_overlap'][0]['source']['quote'],'overlap')
            self.assertIsNone(v2['untyped_interruptions_or_overlap'][0]['source_event']);self.assertIsNone(v2['untyped_interruptions_or_overlap'][0]['exact_acoustic_overlap'])
            self.assertFalse(v2['production_eligible'])
            scope=N.review_scope(v2);self.assertFalse(scope['source_timing_relation_identity_complete']);self.assertFalse(scope['actual_diegetic_overlap_verified']);self.assertTrue(scope['untyped_interruption_or_overlap_spans'])
            print(k,[x['span'] for x in o['source_quote_inventory']],rel['source_anchor'])
    def test_exact_current_editorial_work_and_faults(self):
        for k in (0,1):
            src,r,a,j,join,*_=fixture(k);v=N.derive(src,r,assembly=a,roster=j,join=join)
            self.assertEqual([x['editorial']['scene'] for x in v['speech_events']],[x['id'] for x in a['scenes']])
            self.assertTrue(all(x['actual_word_sample_range'] is None and x['actual_phones'] is None and x['actual_listener_hearing'] is None and x['narrator_identity_transfer_allowed'] is False for x in v['speech_events']))
            self.assertFalse(v['actual_mouth_authorized'])
            for f in ('quote','actor','scene','partial','source'):
                s=copy.deepcopy(src);rr=copy.deepcopy(r);aa=copy.deepcopy(a);jj=copy.deepcopy(j);z=copy.deepcopy(join)
                if f=='quote':next(x for x in rr['account'] if x['how']=='words')['span'][0]+=1
                elif f=='actor':rr['events'][0]['actor']='foreign'
                elif f=='scene':z['cuts'][0]['native_tick']+=1
                elif f=='partial':jj=None
                else:s['units'][0]['text']='foreign'
                with self.subTest(source=k,fault=f),self.assertRaises(ValueError):N.derive(s,rr,assembly=aa,roster=jj,join=z)
if __name__=='__main__':unittest.main(verbosity=2)
