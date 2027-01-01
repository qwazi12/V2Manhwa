"""Source-only reaction scope. Disposable fixture readings, no media/provider."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress')]
from plan import story,planner as P,schema as X,continuity_obligations as C,reaction_source as RS
from motion import source_performance as SP
from regress.source_performance import intent
from regress.f5_source_plan_effects import entity,event,ref,rec,reading

def plan(t):return P.make(story.text_source(t))

def cue_cases():
    for place,origin,verb,response_actor,response in [('museum','guard','wave','clerk','nod'),('kitchen','cook','nod','guard','smile')]:
        verb_word=verb+'s';response_word=response+'s'
        t=f'A {origin} {verb_word} in a {place}. A {response_actor} {response_word} because the {origin} {verb_word}.'
        rows=[entity(origin,1,'A '+origin,'person',origin),entity(place,1,'a '+place,'place',place),event('initial',1,verb_word,verb,origin,places=[['in',place]]),entity(response_actor,2,'A '+response_actor,'person',response_actor),ref('r1',2,'the '+origin,origin),event('cue',2,verb_word,verb,origin),event('response',2,response_word,response,response_actor),rec('cause','cause',2,'because',cause='cue',effect='response')]
        yield t,rows,origin,response_actor

class Tests(unittest.TestCase):
    def test_sequential_told_actions_not_source_cause(self):
        for t in ('In a museum, a guard waves at a clerk. The clerk nods.','In a kitchen, a cook speaks to a guard. The guard smiles.'):
            p=plan(t);d=C.derive(p);self.assertEqual(len(d['reactions']),1);q=d['reactions'][0];self.assertEqual(q['response_authority'],'TOLD_ACTION_CAUSAL_LINK_UNRESOLVED');self.assertFalse(d['explicit_causal_reactions']);self.assertTrue(q['response']);self.assertFalse(d['production_eligible']);self.assertFalse(d['world_verified']);self.assertTrue(C.verify(p,C.canon(d)))
            source=story.text_source(t);reading0=story.OfflineReader().read(source);perf=SP.obligations(p,source,reading0,intent(None,'wordless'))
            for row in perf['events']:
                for k in row['reactions']:
                    self.assertEqual(k['response_authority'],'EXACT_SOURCE');self.assertEqual(k['causal_authority'],'TOLD_ACTION_CAUSAL_LINK_UNRESOLVED');self.assertEqual(k['physical_perception'],'UNMEASURED');self.assertTrue(any('attachment unresolved' in x for x in row['body_requirements']))
            wrong=copy.deepcopy(d);wrong['reactions'][0]['response_authority']='SOURCE_EXPLICIT_CAUSE'
            with self.assertRaises(C.Refused):C.verify(p,C.canon(wrong))
    def test_offcamera_candidate_never_perception(self):
        t='In a room, a cook waits. A guard waves at a clerk. The clerk nods. The clerk waits.';p=plan(t);d=C.derive(p);r=d['reactions'][0];self.assertEqual(r['response_authority'],'TOLD_ACTION_CAUSAL_LINK_UNRESOLVED');self.assertFalse(d['world_verified']);self.assertTrue(any(not row['in_shot_intent'] and row['present'] for row in d['actors']['cook']));self.assertFalse(d['explicit_causal_reactions'])
    def test_unrelated_target_does_not_answer_origin(self):
        for t in ('In a museum, a guard waves at a clerk. A cook waits. The clerk nods at the cook.','In a kitchen, a cook speaks to a guard. A clerk waits. The guard looks at the clerk.'):
            p=plan(t);r=p['reactions'][0];a=next(a for a in p['actions'] if a['id']==r['to']);b=next(b for b in p['actions'] if b['role']=='told' and b['actor']==r['actor']);self.assertNotEqual(b['target'],a['actor']);self.assertNotEqual(r['by'],b['id']);self.assertEqual(RS.disposition(a,b,[]),'UNRELATED');bad=copy.deepcopy(p);bad['reactions'][0].update(by=b['id'],prov=b['prov'],none_because=None);X.seal(bad);self.assertTrue(any(x['rule']=='PLN-11' and x['verdict']=='FAIL' for x in X.check(bad)))
    def test_explicit_source_cue_preserved_outside_library(self):
        for t,rows,origin,actor in cue_cases():
            r=reading(t,rows);p=P.make(story.text_source(t),reading=r);self.assertEqual(p['status'],'BLOCKED');self.assertFalse(p['reactions']);d=C.derive(p);self.assertEqual(len(d['explicit_causal_reactions']),1);q=d['explicit_causal_reactions'][0];self.assertEqual((q['origin'],q['actor'],q['authority']),(origin,actor,'EXACT_CAUSAL_SOURCE_ASSERTION'));self.assertFalse(q['physical_approved']);self.assertFalse(q['perception_approved']);self.assertTrue(q['cause_shots'] and q['effect_shots']);self.assertEqual(q['source']['quote'],'because');self.assertTrue(C.verify(p,C.canon(d)))
            causes=RS.cause_rows(p['source'],p['reader']['relations'],p['actions']);a,b=[next(v for v in p['actions'] if v['id']==q[k]) for k in ('cause_action','effect_action')];self.assertEqual(RS.disposition(a,b,causes),'SOURCE_EXPLICIT_CAUSE');self.assertEqual(RS.disposition(next(v for v in p['actions'] if v['event']=='initial'),b,causes),'UNRELATED')
            wrong=copy.deepcopy(d);wrong['explicit_causal_reactions']=[]
            with self.assertRaises(C.Refused):C.verify(p,C.canon(wrong))
            wrong=copy.deepcopy(p);next(v for v in wrong['reader']['relations'] if v['type']=='cause').update(cause='response',effect='cue');X.seal(wrong);self.assertNotEqual(RS.cause_rows(wrong['source'],wrong['reader']['relations'],wrong['actions'])[0]['authority'],'EXACT_CAUSAL_SOURCE_ASSERTION');self.assertTrue(P.validate_source_effects(wrong,r))
            bad=copy.deepcopy(p);next(v for v in bad['actions'] if v['event']=='response')['because_of']=next(v['id'] for v in bad['actions'] if v['event']=='initial');X.seal(bad);self.assertTrue(any(x['rule']=='PLN-11' and x['verdict']=='FAIL' for x in X.check(bad)));self.assertTrue(q['recipient_cue_coverage'] and q['recipient_response_coverage']);self.assertEqual(q['response_timing']['authority'],'TIMING_CANDIDATE_ONLY');perf=SP.obligations(p,p['source'],r,intent(None,'wordless'));self.assertEqual(len(perf['explicit_causal_reactions']),1);self.assertFalse(perf['explicit_causal_reactions'][0]['perception_approved'])

if __name__=='__main__':unittest.main(verbosity=2)
