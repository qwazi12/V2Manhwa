"""Paired unrelated fixtures exercising actual parsed story-reading contract."""
import json, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plan import readings as R, grounding_guard as G, planner, story

def ent(i,q,k='person',u=1):
    return dict(id=i,type='entity',unit=f'000_{u:03}',quote=q,what=k,name=i)
def ev(i,q,verb,actor,u=1,**kw):
    return dict(id=i,type='event',unit=f'000_{u:03}',quote=q,verb=verb,actor=actor,**kw)
def ref(i,q,ids,u=1):
    return dict(id=i,type='reference',unit=f'000_{u:03}',quote=q,means=ids)
def state(i,q,who,value,when,u=1,about='condition'):
    return dict(id=i,type='state',unit=f'000_{u:03}',quote=q,of=who,value=value,about=about,when=when)
def check(text,records):
    doc=dict(format=R.FORMAT,reader='Fixture',kind='person',recorded_as='fixture',
             made_at='2026-01-01T00:00:00Z',source_sha256=R.sha_bytes(text.encode()),records=records)
    e=R.load(json.dumps(doc).encode(),text)
    return G.evaluate(e['records'],text)

class Test(unittest.TestCase):
    def pair(self,t,good,bad,relation):
        self.assertEqual(check(t,good),[])
        self.assertIn(relation,{x['relation'] for x in check(t,bad)})
    def test_wrong_explicit_name(self):
        t='Ada and Ben wait. Ada runs.'
        a=[ent('ada','Ada'),ent('ben','Ben')]
        self.pair(t,a+[ref('r','Ada',['ada'],2),ev('e','runs','run','ada',2)],
                  a+[ref('r','Ada',['ben'],2),ev('e','runs','run','ben',2)],'reference')
    def test_spatial_predicate(self):
        t='Nia opens the box beside a table.'
        a=[ent('nia','Nia'),ent('box','the box','thing'),ent('table','a table','thing')]
        self.pair(t,a+[ev('e','opens','open','nia',target='box',places=[['beside','table']])],
                  a+[ev('e','opens','open','nia',target='box',places=[['under','table']])],'place')
    def test_no_lexical_action(self):
        t='A red cup.'
        a=[ent('cup','A red cup','thing')]
        self.pair(t,a,a+[ev('e','red','run','cup')],'event')
        self.assertIn('actor',{x['relation'] for x in check(t,a+[ev('e','red','run','cup')])})
    def test_linked_state_polarity(self):
        t='Nia opens the box beside a closed door.'
        a=[ent('nia','Nia'),ent('box','the box','thing'),ent('door','a closed door','thing'),
           ev('e','opens','open','nia',target='box')]
        self.pair(t,a+[state('s','opens','box','open','e')],
                  a+[state('s','closed','box','closed','e')],'state')
    def test_inferred_cause(self):
        t='A cook sits. A lamp falls.'
        a=[ent('cook','A cook'),ent('lamp','A lamp','thing',2),
           ev('sit','sits','sit','cook'),ev('fall','falls','fall','lamp',2)]
        self.pair(t,a,a+[dict(id='c',type='cause',unit='000_002',quote='falls',cause='sit',effect='fall')],'cause')
    def test_explicit_cause_direction(self):
        t='A lamp falls because a cook sits.'
        a=[ent('lamp','A lamp','thing'),ent('cook','a cook'),ev('fall','falls','fall','lamp'),ev('sit','sits','sit','cook')]
        c=dict(id='c',type='cause',unit='000_001',quote='because',cause='sit',effect='fall')
        self.pair(t,a+[c],a+[dict(c,cause='fall',effect='sit')],'cause')
    def test_wrong_actor_despite_mention(self):
        t='Ada waits while Ben runs.'
        a=[ent('ada','Ada'),ent('ben','Ben')]
        self.pair(t,a+[ev('e','runs','run','ben')],a+[ev('e','runs','run','ada')],'actor')
    def test_release_not_empty(self):
        t='Nia releases a cup.'
        a=[ent('nia','Nia'),ent('cup','a cup','thing'),ev('e','releases','release','nia',target='cup')]
        self.pair(t,a,a+[state('s','releases','nia','nothing','e',about='holding')],'state')
    def test_wrong_spatial_attachment(self):
        t='Nia walks beside a table and Ben sits under a tree.'
        a=[ent('nia','Nia'),ent('table','a table','thing'),ent('ben','Ben'),ent('tree','a tree','thing'),ev('b','sits','sit','ben',places=[['under','tree']])]
        self.pair(t,a+[ev('e','walks','walk','nia',places=[['beside','table']])],
                  a+[ev('e','walks','walk','nia',places=[['under','tree']])],'place')

class Integration(unittest.TestCase):
    def test_exact_fronted_single_event_locative(self):
        for t,person in [('In a station, a clerk waits.','a clerk'),('A clerk waits in a station.','A clerk')]:
            a=[ent('station','a station','place'),ent('clerk',person)]
            good=a+[ev('e','waits','wait','clerk',places=[['in','station']])]
            self.assertEqual(check(t,good),[]);self.assertIn('place',{x['relation'] for x in check(t,a+[ev('e','waits','wait','clerk',places=[['at','station']])])})
            c=self.compare(t,good,self.another(good));self.assertFalse(c['ungrounded']);self.assertFalse(c['reading']['unresolved'])
            p=planner.make(story.text_source(t,'typed story'),reading=c['reading']);self.assertEqual(p['places'][0]['prov']['kind'],'source');self.assertEqual(p['places'][0]['name'],'station')
        t='A hall. A guard. In a station, a clerk waits.';a=[ent('hall','A hall','place'),ent('guard','A guard',u=2),ent('station','a station','place',3),ent('clerk','a clerk',u=3)]
        self.assertEqual(check(t,a+[ev('e','waits','wait','clerk',3,places=[['in','station']])]),[]);self.assertIn('place',{x['relation'] for x in check(t,a+[ev('e','waits','wait','clerk',3,places=[['in','hall']])])})
        self.assertIn('actor',{x['relation'] for x in check(t,a+[ev('e','waits','wait','guard',3,places=[['in','station']])])})
        t='In a station, a clerk waits while a guard walks.';a=[ent('station','a station','place'),ent('clerk','a clerk'),ent('guard','a guard'),ev('wait','waits','wait','clerk',places=[['in','station']]),ev('walk','walks','walk','guard')]
        self.assertIn('place',{x['relation'] for x in check(t,a)})
        c=self.compare(t,a,self.another(a));self.assertTrue(c['reading']['unresolved'])
    def compare(self,t,aa,bb):
        files=[json.dumps(dict(format=R.FORMAT,reader=name,kind='person',recorded_as='fixture',
             made_at='2026-01-01T00:00:00Z',source_sha256=R.sha_bytes(t.encode()),records=rs)).encode()
             for name,rs in [('A',aa),('B',bb)]]
        reg=R.new_register(t)
        for f in files:R.register(reg,f,t,'2026-01-01T01:00:00Z')
        return R.compare(t,files,reg)
    def another(self,rows):
        # Independent fixture IDs on event records only. Exact declared
        # source roles are unchanged, so comparison cannot fail just on IDs.
        return [dict(r,id='alt'+r['id']) if r['type']=='event' else r for r in rows]
    def test_conjoined_lexical_action_cannot_hide_inside_manner(self):
        t='A cook sits and laughs.'
        good=[ent('cook','A cook'),ev('sit','sits','sit','cook'),ev('laugh','laughs','laugh','cook')]
        c=self.compare(t,good,self.another(good))
        self.assertEqual(c['ungrounded'],[]);self.assertFalse(c['reading']['unresolved'])
        self.assertEqual([x['verb'] for x in c['reading']['events']],['sit','laugh'])
        # Both readers agree on the same mistake; quote coverage is broad
        # and every word is nominally accounted as a manner. The independent
        # grounding check must still find the missing action.
        bad=[ent('cook','A cook'),ev('sit','sits and laughs','sit','cook',how=['laughs'])]
        c=self.compare(t,bad,self.another(bad))
        self.assertEqual(c['disagreements'],[])
        self.assertTrue(any(x['relation']=='event' and x['words']=='laughs' for x in c['ungrounded']))
        self.assertTrue(any(x['words']=='laughs' for x in c['reading']['unresolved']))
        self.assertEqual(planner.make(story.text_source(t,'typed story'),reading=c['reading'])['status'],'BLOCKED')
    def test_conjoined_named_subject_requires_own_predicate(self):
        t='Ada sits and Ben runs.'
        good=[ent('ada','Ada'),ent('ben','Ben'),ev('sit','sits','sit','ada'),ev('run','runs','run','ben')]
        self.assertEqual(check(t,good),[])
        bad=[ent('ada','Ada'),ent('ben','Ben'),ev('sit','sits and Ben runs','sit','ada',how=['runs'])]
        c=self.compare(t,bad,self.another(bad))
        self.assertTrue(any(x['relation']=='event' and x['words']=='runs' for x in c['ungrounded']))
    def test_direct_object_cannot_be_replaced_by_spatial_modifier(self):
        t='Nia opens a box beside a door.'
        nouns=[ent('nia','Nia'),ent('box','a box','thing'),ent('door','a door','thing')]
        good=nouns+[ev('e','opens','open','nia',target='box',places=[['beside','door']])]
        c=self.compare(t,good,self.another(good))
        self.assertEqual(c['ungrounded'],[]);self.assertFalse(c['reading']['unresolved'])
        self.assertEqual(c['reading']['events'][0]['target'],'box')
        for wrong in ('door',None):
            bad=nouns+[ev('e','opens','open','nia',target=wrong,places=[['beside','door']])]
            c=self.compare(t,bad,self.another(bad))
            self.assertEqual(c['disagreements'],[])
            self.assertTrue(any(x['relation']=='target' for x in c['ungrounded']))
            self.assertTrue(c['reading']['unresolved'])
            self.assertFalse(c['reading']['events']) # wrong/omitted source target not exported
            with self.assertRaises(planner.PlanError):planner.make(story.text_source(t,'typed story'),reading=c['reading'])
    def test_conjunction_objects_not_automatically_extra_actions(self):
        t='A cook holds a cup and a bowl.'
        rows=[ent('cook','A cook'),ent('cup','a cup','thing'),ent('bowl','a bowl','thing'),ev('e','holds','hold','cook',target='cup')]
        # A coordinate noun is not an additional verb, but its object role
        # still cannot disappear. Explicit second source record is accepted.
        faults=check(t,rows);self.assertFalse(any(x['relation']=='event' for x in faults))
        self.assertTrue(any(x['relation']=='target' and 'bowl' in x['why'] for x in faults))
        full=rows+[ev('e2','holds','hold','cook',target='bowl')]
        self.assertEqual(check(t,full),[])
        c=self.compare(t,rows,self.another(rows))
        self.assertTrue(c['reading']['unresolved'])
        c=self.compare(t,full,self.another(full))
        self.assertEqual(c['ungrounded'],[])
        self.assertEqual({x['target'] for x in c['reading']['events']},{'cup','bowl'})
    def test_same_wrong_reference_both_readers_block(self):
        t='Ada and Ben wait. Ada runs.'
        a=[ent('ada','Ada'),ent('ben','Ben'),ref('r','Ada',['ben'],2),ev('e','runs','run','ben',2)]
        b=[dict(r,id='alt'+r['id']) if r['id']=='e' else r for r in a]
        c=self.compare(t,a,b)
        self.assertTrue(any(x['relation']=='reference' for x in c['ungrounded']))
        self.assertTrue(c['reading']['unresolved'])
    def test_candidate_only_explicit_noun_distinct(self):
        t='Ada and Ben wait. Ada runs.'
        a=[ent('ada','Ada'),ent('ben','Ben'),ref('r','Ada',['ada'],2),ev('e','runs','run','ada',2)]
        b=[dict(r,among=['ada','ben']) if r['id']=='r' else r for r in a]
        c=self.compare(t,a,b)
        self.assertEqual(c['disagreements'],[])
        self.assertEqual(c['candidate_differences'][0]['evidence']['values'],{'A':['ada'],'B':['ada','ben']})
        self.assertEqual([x['actor'] for x in c['reading']['events']],['ada'])
    def test_linked_inflection_in_actual_grounding(self):
        t='Nia closes a box.'
        records=[ent('nia','Nia'),ent('box','a box','thing'),ev('e','closes','close','nia',target='box'),
                 state('s','closes','box','closed','e')]
        self.assertEqual(check(t,records),[])
        b=[dict(r,id='other') if r['id']=='s' else r for r in records]
        self.assertEqual(self.compare(t,records,b)['ungrounded'],[])
        wrong=[dict(r,of='nia') if r['id']=='s' else r for r in records]
        self.assertIn('state',{x['relation'] for x in self.compare(t,records,wrong)['ungrounded']})
    def test_unresolved_pronoun_candidates_remain_blocking(self):
        t='Ada and Ben wait. She runs.'
        a=[dict(ent('ada','Ada'),pronoun='she'),ent('ben','Ben'),ref('r','She',['ada'],2),ev('e','runs','run','ada',2)]
        b=[dict(r,among=['ada','ben']) if r['id']=='r' else r for r in a]
        c=self.compare(t,a,b)
        self.assertEqual(c['candidate_differences'],[])
        self.assertEqual(c['disagreements'][0]['relation'],'reference candidates')
        self.assertTrue(c['reading']['unresolved'])
    def test_physical_role_mismatch_preserves_identity_but_blocks(self):
        t='Nia walks beside a wall.'
        a=[ent('nia','Nia'),ent('wall','a wall','thing'),ev('e','walks','walk','nia',places=[['beside','wall']])]
        b=[dict(r,what='surface') if r['id']=='wall' else r for r in a]
        c=self.compare(t,a,b)
        self.assertEqual(len(c['disagreements']),1)
        d=c['disagreements'][0]
        self.assertEqual(d['evidence']['field'],'what')
        self.assertEqual(d['evidence']['values'],{'A':'thing','B':'surface'})
        self.assertTrue(c['reading']['unresolved'])
        self.assertEqual(c['reading']['events'],[])
if __name__=='__main__':unittest.main()

