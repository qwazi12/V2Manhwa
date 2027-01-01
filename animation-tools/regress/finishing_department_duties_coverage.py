"""Coverage tests for finish/department_duties.py: evidence for one rate or
one shot must not clear a duty for the others. Data only, nothing written.

Two unrelated invented stories, planned by the real planner, each with two
shots. Records and verdict rows exist only in memory.

    python3 regress/finishing_department_duties_coverage.py
"""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for _p in (str(ROOT/'regress'),str(ROOT/'gates'),str(ROOT/'studio'),str(ROOT)):
    if _p not in sys.path:sys.path.insert(0,_p)
from finish import department_duties as DD,department_chain as DC
import finishing_department_duties as F

KITCHEN=dict(F.KITCHEN,rates=[24,48])                       # two rates
MOUNTAIN=F.MOUNTAIN                                         # three rates
terminals,rated,offers,deliver=F.terminals,F.rated,F.offers,F.deliver

class Coverage:
    @classmethod
    def setUpClass(c):
        c.P=F.plan(c.TEXT);c.shots=[s['id'] for s in c.P['shots']];assert len(c.shots)==2 and c.P['status']=='COMPLETE'
        c.R0=F.Records(c.TAG,c.PROFILE);c.duties=[d for d in DD.ALWAYS if c.R0.D['gates'][d]];c.rates=sorted(c.PROFILE['rates'])
    def run_(s,**k):
        skip=k.pop('skip',());R=copy.deepcopy(s.R0);ev=[e for d in s.duties for e in offers(R,d,**k)];deliver(R,skip);return R,R.report(s.P,ev)
    def test_every_rate_whole_film_is_on_record(s):
        R,r=s.run_()
        for d in s.duties:
            x=F.state(r,d);s.assertEqual(x['state'],DD.ON_RECORD,x['held_because']);c=x['coverage']
            s.assertEqual((c['rates_covered'],c['rates_uncovered'],c['shots_covered'],c['shots_uncovered']),(s.rates,[],s.shots,[]))
        s.assertEqual(r['delivery'],'HELD');s.assertIs(r['production_ready'],False)
    def test_one_rate_does_not_clear_the_others(s):
        R,r=s.run_(rates={s.rates[0]});hit=0
        for d in s.duties:
            x=F.state(r,d)
            if not rated(R,d):continue
            hit+=1;s.assertEqual(x['state'],DD.HELD);s.assertEqual(x['coverage']['rates_covered'],s.rates[:1]);s.assertEqual(x['coverage']['rates_uncovered'],s.rates[1:])
            s.assertTrue(all(any(w.startswith('PARTIAL COVERAGE') and f'rate {q}' in w for w in x['held_because']) for q in s.rates[1:]),x['held_because'])
            s.assertTrue(all(not y['refused'] for y in x['evidence']))              # the rows themselves are good; they are just not enough
        s.assertTrue(hit)
        R,r=s.run_(rates={s.rates[0]},skip=set(s.rates[1:]))                      # and nothing delivered at the other rates at all
        for d in s.duties:
            if rated(R,d):s.assertEqual(F.state(r,d)['state'],DD.HELD);s.assertTrue(any('no delivered record' in w for w in F.state(r,d)['held_because']))
    def test_missing_delivered_record_is_held(s):
        R,r=s.run_(skip={s.rates[-1]})
        for d in s.duties:
            x=F.state(r,d)
            if any(p in terminals(R) and R.Q[p].rate==s.rates[-1] for p in R.producer.values()):continue      # the gate sits on that record itself
            s.assertEqual(x['state'],DD.HELD);s.assertIn(s.rates[-1],x['coverage']['rates_uncovered'])
            s.assertTrue(any('no delivered record' in w for w in x['held_because']),x['held_because'])
    def test_every_shot_is_on_record_and_one_shot_is_not(s):
        R,r=s.run_(shots=s.shots)
        for d in s.duties:s.assertEqual(F.state(r,d)['state'],DD.ON_RECORD,F.state(r,d)['held_because']);s.assertEqual(F.state(r,d)['coverage']['shots_uncovered'],[])
        R,r=s.run_(shots=s.shots+s.shots[:1])                                       # overlap is fine
        for d in s.duties:s.assertEqual(F.state(r,d)['state'],DD.ON_RECORD)
        R,r=s.run_(shots=s.shots[:1])
        for d in s.duties:
            x=F.state(r,d);s.assertEqual(x['state'],DD.HELD);s.assertEqual((x['coverage']['shots_covered'],x['coverage']['shots_uncovered']),(s.shots[:1],s.shots[1:]))
            s.assertTrue(any(w.startswith('PARTIAL COVERAGE') and s.shots[1] in w for w in x['held_because']));s.assertTrue(all(not y['refused'] for y in x['evidence']))
    def test_unknown_shot_and_frame_scope_are_held(s):
        R,r=s.run_(shots=s.shots[:1]+['no-such-shot'])
        for d in s.duties:
            x=F.state(r,d);s.assertEqual(x['state'],DD.HELD);s.assertTrue(any(w.startswith('UNKNOWN SHOT') for y in x['evidence'] for w in y['refused']))
        R,r=s.run_(shots=s.shots,frames=[0,1])
        for d in s.duties:
            x=F.state(r,d);s.assertEqual(x['state'],DD.HELD);s.assertTrue(all(any(w.startswith('FRAME SCOPE') for w in y['refused']) for y in x['evidence']))
        q=copy.deepcopy(s.P);q['shots'][1]['id']=q['shots'][0]['id'];F.X.seal(q)     # the plan's own shot list is not usable
        R=copy.deepcopy(s.R0);ev=[e for d in s.duties for e in offers(R,d)];deliver(R);r=R.report(q,ev)
        for d in s.duties:s.assertEqual(F.state(r,d)['state'],DD.HELD);s.assertTrue(any('cannot be read' in w for w in F.state(r,d)['held_because']))
class Kitchen(Coverage,unittest.TestCase):TAG='kitchen';PROFILE=KITCHEN;TEXT='A cook sits. The cook stands. The cook leaves.'
class Mountain(Coverage,unittest.TestCase):TAG='mountain';PROFILE=MOUNTAIN;TEXT='A climber walks. The climber stops. The climber kneels.'

class ConditionalShots(unittest.TestCase):
    def test_occlusion_narrows_to_the_shots_that_owe_it_only_when_it_can(s):
        P=F.plan('A cook sits. The cook stands. The cook leaves.');first=P['shots'][0]
        q=copy.deepcopy(P);q['characters'].append(dict(q['characters'][0],id='second'));q['presence']['second']=[dict(f=list(first['f']),state='present',reason='x'),dict(f=[first['f'][1],q['shots'][-1]['f'][1]],state='absent',reason='y')];F.X.seal(q)
        s.assertEqual((F.owed(q,'occlusion')['owed'],F.owed(q,'occlusion')['shots']),(DD.OWED,[first['id']]))
        q['opening']['world']['surfaces']['counter_top']='place';F.X.seal(q);s.assertIsNone(F.owed(q,'occlusion')['shots'])   # a set surface: every shot
        for d in DD.ALWAYS+('lighting-change','effects-weather'):s.assertIsNone(F.owed(q,d)['shots'])
if __name__=='__main__':unittest.main(verbosity=1)
