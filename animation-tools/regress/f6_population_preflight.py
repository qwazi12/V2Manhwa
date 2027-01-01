"""Source cardinality cannot disappear by editing unresolved or count fields."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from plan import planner as P,story,schema as X
from motion import population_preflight as POP,layout as L,stage as ST,worker as W
from regress.f5_generality import contract,direct_layout
from regress.f6_motion import numeric_skeleton
class Tests(unittest.TestCase):
    def test_exact_two_source_populations_and_independent_native_preflight(self):
        with tempfile.TemporaryDirectory() as td:
            paths={k:numeric_skeleton(Path(td),k) for k in ('small','tall')}
            for text in ('Three people wait in a museum. A guard waits.','Two workers wait in a station. A clerk waits.'):
                p=P.make(story.text_source(text));self.assertEqual(p['status'],'COMPLETE');self.assertTrue(POP.verify(p))
                actors={a['id']:(('small','tall')[i%2],-3+2*i,0.,30.*i) for i,a in enumerate(p['characters'])}
                raw,C,ss=contract(p,dict(text=text,actors=actors,props={}),paths);q=L.generate(raw,C,ss)['layout'];self.assertFalse(ST.problems(ST.from_plan(p,q)))
                for mode in ('count','action'):
                    bad=copy.deepcopy(p)
                    if mode=='count':bad['characters'][0]['count']=2
                    else:
                        a=next(a for a in bad['actions'] if a['role']=='told');bad['actions'].remove(a)
                    X.seal(bad);b=W.canon(bad)+b'\n';cc=copy.deepcopy(C);cc.update(plan_sha256=W.sha(b),plan_semantic_sha256=bad['plan_sha256'])
                    with self.assertRaisesRegex(ValueError,'SOURCE_POPULATION_HOLD'):L.generate(b,cc,ss)
                    st=ST.from_plan(bad,q);self.assertTrue(any(u['field']=='plan.source_population' for u in st['unresolved']))
    def test_stripped_unknown_groups_and_collective_voice(self):
        for text in ('A crowd waits in a museum. A guard waits.','Some workers wait in a station. A clerk waits.','Two guards shout "Stop" to a clerk in a station.'):
            q=P.make(story.text_source(text));q.update(status='COMPLETE',unresolved=[]);X.seal(q)
            with self.assertRaisesRegex(ValueError,'SOURCE_POPULATION_HOLD'):POP.verify(q)
            st=ST.from_plan(q,direct_layout(q));self.assertTrue(any(u['field']=='plan.source_population' for u in st['unresolved']))
if __name__=='__main__':unittest.main(verbosity=2)
