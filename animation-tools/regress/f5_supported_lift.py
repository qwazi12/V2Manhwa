"""Source-only supported pickup/lift/place/unload/release; no physical claims."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R)]
from plan import planner,story,approach,schema as X
CASES=[
('In a kitchen, a cook waits by a cup on the counter. The cook reaches for the cup with his right hand. The cook grips the cup with his right hand. The cook lifts the cup with his right hand. The cook puts the cup down on the counter. The cook releases the cup.','cook','cup','counter','counter','Rhand'),
('In a shop, a clerk waits beside a box on the table. The clerk reaches for the box with his left hand. The clerk grips the box with his left hand. The clerk lifts the box with his left hand. The clerk puts down the box on the counter. The clerk releases the box.','clerk','box','table','counter','Lhand')]
def plan(s):return planner.make(story.text_source(s),delivery_rates=(24,48,60))
def witness(p):return approach.supported_lift(p,next((r['id'] for r in p['actions'] if r['verb']=='reach' and r['role']=='told'),None))
class Tests(unittest.TestCase):
    def test_two_exact_source_sequences_and_support_ownership(self):
        for s,actor,prop,src,dst,hand in CASES:
            p=plan(s);self.assertFalse(p['unresolved']);w,why=witness(p);self.assertIsNone(why)
            self.assertEqual((w['actor'],w['target'],w['source_support'],w['destination_support'],w['hand']),(actor,prop,src,dst,hand))
            self.assertIsNone(w['carry']);self.assertIn('NEEDS_EXACT_METRIC',w['physical_status'])
            self.assertEqual([a['verb'] for a in p['actions']],['wait','reach','grip','lift','put_down','release'])
            V=X.View(p)
            expected={'reach':(src,None),'grip':(src,actor),'lift':(actor,actor),'put_down':(dst,actor),'release':(dst,None)}
            for verb,(at,held) in expected.items():
                row=V.after[w[verb]]['things'][prop];self.assertEqual((row['at'],row['held_by']),(at,held))
                if held:self.assertEqual(V.after[w[verb]]['people'][actor]['hands'][hand],prop)
            for key in ('source','destination_source'):
                srcrow=w[key];unit=next(u for u in p['source']['units'] if u['id']==srcrow['unit']);self.assertEqual(unit['text'][slice(*srcrow['span'])],srcrow['quote'])
            self.assertFalse(any(r['verdict']=='FAIL' for r in X.check(p)))
    def test_explicit_carry_semantic_but_not_stationary_primitive(self):
        t=CASES[0][0].replace('The cook puts','The cook carries the cup. The cook puts').replace('down on the counter','down on the table')
        p=plan(t);w,why=witness(p);self.assertIsNone(why);self.assertEqual(w['physical_status'],'NEEDS_COUPLED_CARRY_ROUTE_LOAD_AND_NATIVE_CONTACT_PROOF')
        self.assertIsNotNone(w['carry'])
        tim=p['timing']['actions'];seq=[w[k] for k in ('reach','grip','lift','carry','put_down','release')]
        self.assertTrue(all(tim[a]['f'][1]<=tim[b]['f'][0] for a,b in zip(seq,seq[1:])))
        self.assertFalse(any(a['role']!='told' and a['verb'] in ('walk','lift') for a in p['actions']))
    def test_no_destination_or_source_hand_or_unknown_support(self):
        s=CASES[0][0]
        for t in (s.replace('waits by a cup on the counter','waits by a cup'),s.replace('lifts the cup with his right','lifts the cup with his left'),s.replace('puts the cup down on the counter','puts the cup down'),s.replace('The cook lifts the cup with his right hand. ','The cook drops the cup. '),s.replace('The cook releases the cup.','The cook releases the cup with his left hand.')):
            with self.subTest(text=t):
                p=plan(t);self.assertIsNone(witness(p)[0])
                self.assertFalse(any(a['role']=='connecting' and a['verb']=='lift' and a['target']=='cup' and any(b['verb']=='put_down' for b in p['actions'][:p['actions'].index(a)]) for a in p['actions']))
    def test_forged_destination_and_timing(self):
        p=plan(CASES[0][0])
        q=copy.deepcopy(p);q['reader']['account']=[r for r in q['reader']['account'] if not (r.get('entity')=='counter' and r.get('event')=='e05')];X.seal(q);self.assertIsNone(witness(q)[0])
        q=copy.deepcopy(p);q['timing']['actions']['a05']['f'][0]=0;X.seal(q);self.assertIsNone(witness(q)[0])
        q=copy.deepcopy(p);q['opening']['things']['cup']['at']='kitchen_ground';X.seal(q);self.assertIsNone(witness(q)[0])
if __name__=='__main__':unittest.main(verbosity=2)
