"""Exact anonymous population and individual source action scope.
Independent disposable fixture readings; metric regions and rigs are numerical
fixtures, not approved real casting/visual/voice evidence. No media/model.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from plan import planner as P,schema as X,story,readings as RD,source_population as POP,continuity_obligations as C
from regress.f5_passive_placement import fixture
from regress.f5_generality import contract,direct_layout
from regress.f6_motion import S,numeric_skeleton,ST
from motion import layout as L,worker as W,source_performance as SP
from regress.source_performance import intent
CASES=[('Three people wait in a museum. A guard waits.','people',3),('Two workers wait in a station. A clerk waits.','worker',2)]

def compare(t,transform=lambda r:r):
    raw=[]
    for name in ('fixture-a','fixture-b'):
        d=json.loads(fixture(t,name));place=next(q['id'] for q in d['records'] if q['type']=='entity' and q['what']=='place')
        for e in d['records']:
            if e['type']=='event' and e['unit']=='000_001':e['places']=[['in',place]]
        d['records']=transform(d['records']);raw.append(W.canon(d,ascii=False))
    reg=RD.new_register(t)
    for b in raw:RD.register(reg,b,t,'2026-12-31T12:00:00Z')
    return RD.compare(t,raw,reg)

def grouped(p):return next(q for q in C.derive(p)['population'] if q['kind']=='EXACT_QUANTIFIED_MEMBERS')
class Tests(unittest.TestCase):
    def test_two_unrelated_exact_member_and_individual_action_rosters(self):
        for t,noun,n in CASES:
            src=story.text_source(t);r=story.OfflineReader().read(src);p=P.make(src,reading=r,delivery_rates=(24,48,60));self.assertEqual(p['status'],'COMPLETE',p['unresolved']);self.assertFalse([x for x in X.check(p) if x['verdict'] in ('FAIL','NEEDS REVIEW')]);d=C.derive(p);g=grouped(p);self.assertEqual(g['expected'],n);self.assertEqual(len(set(g['members'])),n);self.assertEqual(g['counts'],[1]*n);self.assertEqual({x['actor'] for x in g['member_obligations']},set(g['members']));self.assertTrue(all(not x['physical_approved'] and x['individual_voice_and_pose_not_derived'] for x in g['member_obligations']));self.assertEqual(len(d['actors']),n+1);self.assertEqual(len(d['group_actions']),1);self.assertEqual(d['group_actions'][0]['status'],'EXACT_SOURCE_GROUP_ACTION_ROSTER');self.assertEqual(set(d['group_actions'][0]['members']),set(g['members']));self.assertTrue(all(len(v)==1 for v in d['group_actions'][0]['members'].values()));self.assertTrue(C.verify(p,C.canon(d)))
            # Both synthetic readers return exact individual slots; no claim
            # of live independent interpretation or signed production approval.
            c=compare(t);self.assertFalse(c['disagreements']);self.assertFalse([z for z in c['ungrounded'] if z['relation'].startswith('population')]);q=P.make(src,reading=c['reading']);self.assertEqual(q['status'],'COMPLETE',q['unresolved']);self.assertEqual(grouped(q)['expected'],n);self.assertFalse(P.validate_source_effects(q,c['reading']))
            bad=copy.deepcopy(p);bad['characters'][0]['count']=n;X.seal(bad);self.assertTrue(any(f['rule']=='PLN-03' and f['verdict']=='FAIL' for f in X.check(bad)));self.assertTrue(P.validate_source_effects(bad,r))
            bad=copy.deepcopy(d);bad['population'][0]['members'].pop()
            with self.assertRaises(C.Refused):C.verify(p,C.canon(bad))
    def test_both_readers_omit_duplicate_or_merge_member_or_action(self):
        for t,noun,n in CASES:
            def mutate(records,how):
                entities=[r for r in records if r['type']=='entity' and r.get('what')=='person' and r.get('name')==noun];self.assertEqual(len(entities),n);last=entities[-1]['id'];ev=next(r for r in records if r['type']=='event' and r['actor']==last);eid=ev['id']
                if how=='omit-one':return [r for r in records if r['id'] not in (last,eid) and r.get('first')!=eid and r.get('second')!=eid]
                if how=='omit-action':return [r for r in records if r['id']!=eid and r.get('first')!=eid and r.get('second')!=eid]
                if how=='duplicate-member':return records+[dict(entities[0],id='extra')]
                ids={e['id'] for e in entities};eids={r['id'] for r in records if r['type']=='event' and r['actor'] in ids}
                return [r for r in records if r['id'] not in ids|eids and r.get('first') not in eids and r.get('second') not in eids]
            for how in ('omit-one','omit-action','duplicate-member','omit-all'):
                c=compare(t,lambda r:mutate(r,how));self.assertTrue(any(z['relation'].startswith('population') for z in c['ungrounded']),(how,c));self.assertTrue(any(x['kind']=='unread' for x in c['reading']['unresolved']))
    def test_unknown_population_and_collective_speech_stay_held(self):
        for t,noun in [('A crowd waits in a museum. A guard waits.','crowd'),('Some workers wait in a station. A clerk waits.','worker'),('Three crowds wait in a hall. A clerk waits.','crowd')]:
            src=story.text_source(t);p=P.make(src);self.assertEqual(p['status'],'BLOCKED');self.assertEqual(next(a['count'] for a in p['characters'] if a['id']==noun),0);self.assertTrue(any('population count' in x['why'] for x in p['unresolved']));d=C.derive(p);g=next(q for q in d['population'] if q['kind']=='UNRESOLVED_POPULATION');self.assertIsNone(g['expected']);self.assertEqual(g['counts'],[0]);self.assertEqual(g['status'],'HOLD');self.assertFalse(d['production_eligible']);self.assertTrue(ST.problems(ST.from_plan(p,direct_layout(p))))
            bad=copy.deepcopy(p);bad.update(status='COMPLETE',unresolved=[]);X.seal(bad);self.assertTrue(any(f['rule']=='PLN-03' and f['verdict']=='FAIL' for f in X.check(bad)))
        t='Two guards shout "Stop" to a clerk in a station.';p=P.make(story.text_source(t));self.assertEqual(p['status'],'BLOCKED');self.assertTrue(any('distinct voices' in q['why'] for q in p['unresolved']));self.assertEqual(len([a for a in p['actions'] if a['verb']=='shout' and a['role']=='told']),2);d=C.derive(p);self.assertFalse(d['group_actions'][0]['individual_pose_voice_approved']);self.assertTrue(ST.problems(ST.from_plan(p,direct_layout(p))));req=SP.obligations(p,p['source'],story.OfflineReader().read(p['source']),intent('narrator_only'));self.assertFalse(req['source_population_group_actions'][0]['individual_pose_voice_approved']);self.assertEqual({a['actor'] for a in req['events'] if a['verb']=='shout'},{'guard_1','guard_2'});self.assertFalse(req['audio_approved'])
    def test_two_numeric_distinct_actor_stages_and_native_motion(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths={k:numeric_skeleton(Path(tmp),k) for k in ('small','tall')}
            for text,noun,n in CASES:
                p=P.make(story.text_source(text),delivery_rates=(24,48,60));actors={a['id']:(('small','tall')[i%2],-3.+2*i,0.,30.*i) for i,a in enumerate(p['characters'])};raw,ct,ss=contract(p,dict(text=text,actors=actors,props={}),paths);lay=L.generate(raw,ct,ss)['layout'];st=ST.from_plan(p,lay);self.assertFalse(ST.problems(st));self.assertEqual({a['id'] for a in st['people']},set(actors));m,why=S.solve(st,paths);self.assertIsNotNone(m,why);self.assertTrue(m['solver']['diagnostic_only']);self.assertTrue(all(set(s['actors'])==set(actors) for s in m['samples']));
                # Distinct physical source bodies, no single group proxy.
                self.assertEqual(set(m['skeletons']),set(actors));a=m['samples'][0]['actors'];self.assertEqual(len({tuple(x['root']['p']) for x in a.values()}),n+1)
                bad=copy.deepcopy(ct);bad['actors'].pop(next(iter(actors)))
                with self.assertRaises((ValueError,L.ReviewRequired)):L.generate(raw,bad,ss)
if __name__=='__main__':unittest.main(verbosity=2)
