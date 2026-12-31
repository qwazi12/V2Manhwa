"""Paired unrelated fixtures exercising actual parsed story-reading contract."""
import json, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plan import readings as R, grounding_guard as G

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
        a=[ent('nia','Nia'),ent('table','a table','thing'),ent('ben','Ben'),ent('tree','a tree','thing')]
        self.pair(t,a+[ev('e','walks','walk','nia',places=[['beside','table']])],
                  a+[ev('e','walks','walk','nia',places=[['under','tree']])],'place')

class Integration(unittest.TestCase):
    def compare(self,t,aa,bb):
        files=[json.dumps(dict(format=R.FORMAT,reader=name,kind='person',recorded_as='fixture',
             made_at='2026-01-01T00:00:00Z',source_sha256=R.sha_bytes(t.encode()),records=rs)).encode()
             for name,rs in [('A',aa),('B',bb)]]
        reg=R.new_register(t)
        for f in files:R.register(reg,f,t,'2026-01-01T01:00:00Z')
        return R.compare(t,files,reg)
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

