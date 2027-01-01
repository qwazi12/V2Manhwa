"""Source-only stationary prop reach/grip/release, no media or solved claim."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from plan import approach,planner,story,schema as X
CASES=[
('In a kitchen, a cook waits by a cup on the counter. The cook reaches for the cup with his right hand. The cook grips the cup with his right hand. The cook releases the cup.','cook','cup','counter','Rhand'),
('In a shop, a clerk waits beside a box on the table. The clerk reaches for the box with his left hand. The clerk grips the box with his left hand. The clerk releases the box.','clerk','box','table','Lhand')]
def plan(s):return planner.make(story.text_source(s),delivery_rates=(24,48,60))
def reach(p):
    return next((a['id'] for a in p['actions'] if a['verb']=='reach' and a['role']=='told'),None)
class Tests(unittest.TestCase):
    def test_two_actual_semantic_source_contact_sequences(self):
        for s,w,t,sup,h in CASES:
            p=plan(s);self.assertFalse(p['unresolved']);q,why=approach.supported_reach(p,reach(p));self.assertIsNone(why)
            self.assertEqual((q['actor'],q['target'],q['support'],q['hand']),(w,t,sup,h));self.assertEqual(q['authority'],'SOURCE_RELATION_ONLY')
            self.assertIn('NEEDS_EXACT_METRIC',q['physical_status']);self.assertEqual([x['verb'] for x in p['actions']],['wait','reach','grip','release'])
            src=q['source'];u=next(x for x in p['source']['units'] if x['id']==src['unit']);self.assertEqual(u['text'][slice(*src['span'])],src['quote'])
    def test_no_source_support_or_lift_or_switch(self):
        s=CASES[0][0]
        for wrong in (s.replace(' on the counter',''),s.replace('grips the cup with his right','grips the cup with his left'),s.replace('grips the cup with his right hand','lifts the cup'),s.replace('The cook grips','The cook walks. The cook grips'),s.replace('waits by a cup','waits for a cup')):
            with self.subTest(source=wrong):
                p=plan(wrong);self.assertIsNone(approach.supported_reach(p,reach(p))[0])
                self.assertFalse(any(a['role']=='connecting' and a['verb']=='walk' for a in p['actions']))
        switched=plan(s.replace('grips the cup with his right','grips the cup with his left'))
        self.assertTrue(any(a['role']=='connecting' and a['verb']=='reach' and a['hand']=='Lhand' for a in switched['actions']))
    def test_unsupported_bare_reach_stays_hold_and_fake_provenance(self):
        p=plan('In a kitchen, a cook reaches for a cup with his right hand. The cook grips the cup with his right hand. The cook releases the cup.')
        self.assertEqual(p['status'],'BLOCKED');self.assertIsNone(approach.supported_reach(p,reach(p))[0])
        p=plan(CASES[0][0]);bad=copy.deepcopy(p);bad['actions'][0]['manner']=['by cup','on table'];X.seal(bad);self.assertIsNone(approach.supported_reach(bad,reach(bad))[0])
        bad=copy.deepcopy(p);bad['reader']['account']=[x for x in bad['reader']['account'] if x.get('entity')!='counter'];X.seal(bad);self.assertIsNone(approach.supported_reach(bad,reach(bad))[0])
        bad=copy.deepcopy(p);bad['timing']['actions']['a03']['f'][0]=0;X.seal(bad);self.assertIsNone(approach.supported_reach(bad,reach(bad))[0])
if __name__=='__main__':unittest.main(verbosity=2)
