"""Exact source-only passive placement and later independent actor activity.
Fixture interpretations are not live independent readers; no real approvals,
provider, motion, artwork or media generated."""
import copy,json,re,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from plan import story,planner,readings as RD,schema as X,passive_placement as PS,continuity_obligations as C
from motion import layout as L,stage as ST,worker as W
from regress.f5_generality import contract,direct_layout
from regress.f6_motion import numeric_skeleton
CASES=[
('In a museum, a clock is on a shelf. A guard waits. A clerk looks at the clock. The guard nods at the clerk. The clerk smiles. The guard looks at the clerk.','clock','shelf','guard','clerk'),
('In a kitchen, a cup is on a counter. A cook waits. A guard looks at the cup. The cook nods at the guard. The guard smiles. The cook looks at the guard.','cup','counter','cook','guard')]
def fixture(s,name):
    """Add explicitly authored nominal reference/locative actor target
    records to an offline grammar fixture; no model or actual review."""
    raw=json.loads(RD.offline(s));S=story.text_source(s);ids={q['name']:q['id'] for q in raw['records'] if q['type']=='entity'}
    raw.update(kind='model',reader=name,recorded_as='fixture')
    for u in S['units']:
        for m in re.finditer(r'\bthe ([a-z]+)\b',u['text'],re.I):
            ident=ids.get(m[1].lower())
            if ident:raw['records'].append(dict(id='ref'+str(len(raw['records'])),type='reference',unit=u['id'],quote=m[0],means=[ident],among=[ident]))
        for e in raw['records']:
            if e['type']=='event' and e['unit']==u['id'] and ' at ' in u['text'] and e.get('target'):e['places']=[['at',e['target']]]
    if name=='fixture-b':
        # Distinct fixture-local identifiers, not a live independent reading.
        # Do not claim test readers actually saw source in separate sessions.
        ids={q['id'] for q in raw['records']}
        rename=lambda i:'b'+i if isinstance(i,str) and i in ids else i
        for q in raw['records']:
            for k in ('id','actor','target','of','when','cause','effect','first','second','giver','receiver','owner'):
                if k in q:q[k]=rename(q[k])
            for k in ('means','among','moves'):
                if k in q:q[k]=[rename(i) for i in q[k]]
            if 'places' in q:q['places']=[[w,rename(i)] for w,i in q['places']]
    return W.canon(raw,ascii=False)
class Tests(unittest.TestCase):
    def test_two_unrelated_source_contexts_and_sequence(self):
        for s,obj,support,a,b in CASES:
            S=story.text_source(s);p=planner.make(S,delivery_rates=(24,48,60))
            self.assertEqual(p['status'],'COMPLETE');self.assertFalse([x for x in X.check(p) if x['verdict'] in ('FAIL','NEEDS REVIEW')])
            self.assertEqual(p['opening']['things'][obj]['at'],support);self.assertIsNone(p['opening']['things'][obj]['held_by'])
            self.assertNotIn('000_001',[x['unit'] for x in p['actions'] if x['role']=='told'])
            self.assertIn('000_001',p['shots'][0]['units']);self.assertIn('000_001',p['beats'][0]['units']);self.assertEqual(sum('000_001' in x['units'] for x in p['shots']),1)
            self.assertEqual([x['actor'] for x in p['actions'] if x['role']=='told'],[a,b,a,b,a])
            d=C.derive(p);self.assertFalse(d['world_verified']);self.assertFalse(d['production_eligible'])
            self.assertTrue(all(x['state']['at']==support and not x['holders'] for x in d['props'][obj]))
            self.assertTrue(d['props'][obj][0]['relevant_in_shot']);self.assertTrue(d['props'][support][0]['relevant_in_shot'])
            self.assertTrue(all(r['present'] for rows in d['actors'].values() for r in rows))
            self.assertFalse(p['reactions'],'distinct sequential actions do not establish causal reaction by proximity')
            # Fixture independent-reading envelopes: exact quoted source
            # scope is compared, not a live production comprehension proof.
            raw=[fixture(s,'fixture-a'),fixture(s,'fixture-b')];reg=RD.new_register(s)
            for v in raw:RD.register(reg,v,s,'2026-12-31T12:00:00Z')
            comp=RD.compare(s,raw,reg);self.assertFalse(comp['disagreements'],comp['disagreements']);self.assertFalse(comp['ungrounded'],comp['ungrounded']);r=comp['reading']
            q=planner.make(S,reading=r,delivery_rates=(24,48,60));self.assertEqual(q['status'],'COMPLETE',q['unresolved']);self.assertEqual(q['opening']['things'][obj]['at'],support)
            self.assertFalse(planner.validate_source_effects(q,r));self.assertTrue(any(x['rule']=='PLN-18' and x['verdict']=='NEEDS REVIEW' for x in X.check(q)))
            for which in ('floor','shot','word'):
                bad=copy.deepcopy(q)
                if which=='floor':bad['opening']['things'][obj]['at']=S['units'][0]['id']
                elif which=='shot':bad['shots'][0]['units'].remove('000_001')
                else:next(x for x in bad['reader']['account'] if x['how']=='placement')['of']='foreign'
                X.seal(bad)
                self.assertTrue(any(f['verdict']=='FAIL' and f['rule'] in ('PLN-02','PLN-21') for f in X.check(bad)),which)
            stage=ST.from_plan(q,direct_layout(q));self.assertTrue(any('PASSIVE_SOURCE_SUPPORT_GEOMETRY_HOLD' in x['why'] for x in stage['unresolved']))
            stripped=copy.deepcopy(q);stripped['reader']['relations']=[];X.seal(stripped)
            stage=ST.from_plan(stripped,direct_layout(stripped));self.assertTrue(any('relation missing; no floor fallback' in x['why'] for x in stage['unresolved']))
            with tempfile.TemporaryDirectory() as tmp:
                paths={k:numeric_skeleton(Path(tmp),k) for k in ('tall','small')}
                case=dict(text=s,actors={a:('tall',-1,0,0),b:('small',1,1,180)},props={obj:(1,3,[.2,.2,.2]),support:(-3,3,[.5,.8,.5])})
                pb,c,ss=contract(q,case,paths)
                with self.assertRaisesRegex(L.ReviewRequired,'PASSIVE_SOURCE_SUPPORT_GEOMETRY_HOLD'):L.generate(pb,c,ss)
    def test_ambiguity_negative_temporal_or_wrong_support_hold(self):
        for first in ('In a museum, the clock is on the shelf.','In a museum, a clock is not on a shelf.','In a museum, a clock may be on a shelf.','In a museum, a clock is under a shelf.','In a museum, a clock is on a cup.','In a museum, a clock is on a shelf and a cup.','In a museum, a guard waits. A clock is on a shelf.'):
            p=planner.make(story.text_source(first+' A clerk smiles.'),delivery_rates=(24,48,60));self.assertEqual(p['status'],'BLOCKED',first);self.assertFalse(any(x.get('at')=='shelf' for x in p['opening']['things'].values()),first)
        s=CASES[0][0];e=RD.load(fixture(s,'fixture'),s);r=next(x for x in e['records'] if x['type']=='state')
        for fields in (dict(of='shelf'),dict(value='on clock'),dict(when='e01'),dict(span=[0,len(story.text_source(s)['units'][0]['text'])-1])):
            bad=copy.deepcopy(e['records']);next(x for x in bad if x['id']==r['id']).update(fields)
            self.assertTrue(any(x['relation']=='state' for x in RD.ground(bad,s)),fields)
        S=story.text_source(s);reader=story.OfflineReader().read(S);reader['relations'].append(copy.deepcopy(reader['relations'][0]))
        p=planner.make(S,reading=reader,delivery_rates=(24,48,60));self.assertEqual(p['status'],'BLOCKED');self.assertNotEqual(p['opening']['things']['clock']['at'],'shelf')
if __name__=='__main__':unittest.main(verbosity=2)
