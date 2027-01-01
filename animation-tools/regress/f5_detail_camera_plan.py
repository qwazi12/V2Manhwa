"""Source named hand camera planning before native camera solve, no media."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from plan import planner,story,schema as X
from motion import stage as ST
# Same source form as actual acquisition controls, different subjects/side.
CASES=[
'In a kitchen, a cook waits by a cup on the counter. The cook reaches for the cup with his right hand. The cook grips the cup with his right hand. The cook releases the cup.',
'In a shop, a clerk waits beside a tool on the table. The clerk reaches for the tool with his left hand. The clerk grips the tool with his left hand. The clerk releases the tool.']
def make(t):return planner.make(story.text_source(t),seconds=6,delivery_rates=(24,48,60))
class Tests(unittest.TestCase):
    def test_exact_side_moving_detail_and_finished_action_context(self):
        for t,h in zip(CASES,'RL'):
            p=make(t);shots=p['shots'];ins=[s for s in shots if s['size']=='insert'];self.assertTrue(ins)
            self.assertTrue(all(s['move']=='tracking' for s in ins))
            self.assertTrue(all(ST.hand_insert_contract(p,s)['sides']==[h] for s in ins))
            self.assertTrue(any('moving hand action' in s['why'] for s in ins))
            last=shots[-1];self.assertFalse(last['actions']);self.assertEqual(last['size'],'medium');self.assertEqual(last['move'],'static')
            self.assertFalse(any(r['verdict']=='FAIL' for r in X.check(p)))
    def test_missing_source_side_and_other_actor_not_insert(self):
        for s in (CASES[0].replace(' with his right hand',''), 'A man waits by a boy. The man reaches for the boy with his right hand. The man grips the boy with his right hand.'):
            p=make(s);self.assertFalse(any(q['size']=='insert' and q['focus'] in {a['id'] for a in p['characters']} for q in p['shots']))
    def test_static_or_unrecognized_move_is_plan_failure(self):
        p=make(CASES[0]);q=next(s for s in p['shots'] if s['size']=='insert')
        q['move']='static';X.seal(p)
        self.assertTrue(any(r['rule']=='PLN-14' and r['verdict']=='FAIL' and 'moving hand' in r['expected'] for r in X.check(p)))
        p=make(CASES[0]);q=next(s for s in p['shots'] if s['size']=='insert');q['move']='pan';X.seal(p)
        self.assertTrue(any(r['rule']=='PLN-14' and r['verdict']=='FAIL' for r in X.check(p)))
if __name__=='__main__':unittest.main(verbosity=2)
