"""Source prop ownership/side and native handoff refusal, no media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f6_motion import numeric_skeleton,S,ST
from plan import planner as P,story,schema as X,readings
LEFT='In a kitchen, a cook holds a cup in his left hand.'
RIGHT='In a kitchen, a cook holds a cup in his right hand.'
BOTH='In a shop, a clerk holds a box with both hands.'
CARRY='In a kitchen, a cook carries a cup.'
OFFER='In a shop, a clerk holds a cup in his right hand. The clerk offers the cup to a guard.'
GIVE=OFFER.replace('offers','gives')
REFUSE=OFFER+' The guard refuses the cup.'
TAKE=OFFER+' The guard takes the cup.'
def plan(t):return P.make(story.text_source(t),delivery_rates=(24,48,60))
def layout(p):
    sid=p['places'][0]['surfaces'][0]['id']
    return dict(people={q['id']:dict(skeleton='tall',at=[2*i,0],surface=sid,facing=0) for i,q in enumerate(p['characters'])},surfaces={sid:dict(object='floor',friction=dict(value=.8,source='synthetic'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='floor',static=True,p=[0,0,0],q=[1,0,0,0])],things={q['id']:dict(shape=dict(kind='box',size=[.10,.10,.10]),mass=dict(value=.2,source='synthetic metric fixture'),at=dict(surface=sid,p=[1,2+i])) for i,q in enumerate(p['props'])},requests={})
def owner(p,prop='cup'):return p['beats'][-1]['state']['things'][prop]['held_by']
class Tests(unittest.TestCase):
    def test_exact_left_right_and_both(self):
        for t,name,prop,side in ((LEFT,'cook','cup','L'),(RIGHT,'cook','cup','R'),(BOTH,'clerk','box','both')):
            p=plan(t);h=p['opening']['people'][name]['hands'];o=p['reader']['initial_ownership'][0]
            self.assertEqual(sum(v==prop for v in h.values()),2 if side=='both' else 1)
            self.assertTrue(o['hand_source']['quote']);self.assertEqual(o['physical_status'],'HOLD' if side=='both' else 'SOURCE_SIDE_ONLY')
            st=ST.from_plan(p,layout(p))
            if side=='both':self.assertTrue(any('holding hands/owners' in x['why'] for x in st['unresolved']))
            else:
                self.assertEqual(st['things'][0]['at'],dict(held_by=name,hand=side));self.assertFalse(ST.problems(st))
                self.assertEqual([(x['verb'],x['part']) for x in st['requests']],[('hold_prop',side)])
    def test_unknown_one_semantic_slot_but_no_native_hand(self):
        p=plan(CARRY);o=p['reader']['initial_ownership'][0]
        self.assertEqual(sum(v=='cup' for v in p['opening']['people']['cook']['hands'].values()),1)
        self.assertEqual(o['physical_status'],'HOLD');self.assertEqual(o['hand_authority'],'INFERRED_SLOT_ONLY')
        st=ST.from_plan(p,layout(p))
        self.assertTrue(any('semantic slot only' in x['why'] for x in st['unresolved']))
        self.assertTrue(any('loaded travel' in x['why'] for x in st['unresolved']))
    def test_offer_vs_give_vs_refusal_vs_take(self):
        a,b,c,d=map(plan,(OFFER,GIVE,REFUSE,TAKE))
        self.assertEqual([owner(x) for x in (a,b,c,d)],['clerk','guard','clerk','guard'])
        self.assertEqual([e['verb'] for e in a['reader']['events']],['hold','offer'])
        self.assertEqual([e['verb'] for e in c['reader']['events']],['hold','offer','refuse'])
        self.assertEqual(b['status'],'BLOCKED');self.assertEqual(c['status'],'BLOCKED')
        self.assertTrue(any('completed source handoff' in x['why'] for x in b['unresolved']))
        st=ST.from_plan(b,layout(b));self.assertTrue(any('native offer alone' in x['why'] for x in st['unresolved']))
        st=ST.from_plan(c,layout(c));self.assertTrue(any('refuse' in x['why'] for x in st['unresolved']))
        st=ST.from_plan(d,layout(d));self.assertTrue(any('handoff overlap' in x['why'] for x in st['unresolved']))
    def test_forged_side_or_layout_override(self):
        p=plan(RIGHT);q=copy.deepcopy(p);q['reader']['initial_ownership'][0]['hand_source']['quote']='in his left hand';X.seal(q)
        self.assertFalse(ST.initial_source_side(q,'cup','cook','R'))
        self.assertTrue(ST.problems(ST.from_plan(q,layout(q))))
        l=layout(p);l['requests'][p['actions'][0]['id']]=dict(part='L')
        self.assertTrue(any('changes source-bound action hand' in x['why'] for x in ST.from_plan(p,l)['unresolved']))
        records=readings.load(readings.offline(RIGHT),RIGHT)['records'];e=next(r for r in records if r['type']=='event');e['hand']='left'
        self.assertTrue(any(x['relation']=='hand' for x in readings.ground(records,RIGHT)))
    def test_actual_native_hold_diagnostic_still_physical_blocked(self):
        p=plan(RIGHT);st=ST.from_plan(p,layout(p));self.assertFalse(ST.problems(st))
        with tempfile.TemporaryDirectory() as d:
            path=numeric_skeleton(Path(d),'tall');m,cam,why=S.solve_bundle(st,{'tall':path},width=160,height=120)
            self.assertIsNone(m,'If a future physical fix succeeds, reverify exact grip and ownership before updating this control')
            self.assertIsNone(cam);self.assertTrue(any('continuous enough' in x['why'] for x in why),why)
if __name__=='__main__':unittest.main(verbosity=2)
