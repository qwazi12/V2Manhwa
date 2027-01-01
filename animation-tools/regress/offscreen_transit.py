"""Exact source same-world leave/return elapsed bounds; no actual unseen path."""
import copy,sys,tempfile,unittest,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from regress.actor_condition_continuity import CASES,source_fixture
from regress.actor_source_presence import context
from world import actor_state as A,state_gate as G

def endpoints(AP,w):
    l=next(c['lifecycle'] for c in AP['cast'] if c['id']==w);assert [r['present'] for r in l]==[True,False,True]
    return l[0]['i'][1],l[2]['i'][0]

def shifted(M,AP,w,fraction):
    # Shift all returning poses together, so no in-presence position/joint
    # jump is introduced. Source exact actor identity/clock/state unchanged.
    a,b=endpoints(AP,w);x=M['samples'][a]['actors'][w]['root']['p'];y=M['samples'][b]['actors'][w]['root']['p'];dist=A.MAX_ROOT_SPEED*(b-a)/M['hz']*fraction
    d=A.sub(A.add(x,(dist,0.,0.)),y)
    for row in M['samples'][b:]:
        body=row['actors'][w];body['root']['p']=list(A.add(body['root']['p'],d));body['joints']={j:list(A.add(v,d)) for j,v in body['joints'].items()}
    # Independently authored attention point follows re-entry location; not
    # an unrelated attention or body-relative discontinuity test.
    state=next(q for q in next(c['states'] for c in AP['cast'] if c['id']==w) if q['i'][0]==b);state['attention']['point_m']=list(A.add(state['attention']['point_m'],d))
    return a,b

def result(M,AP):return A.check(M,AP,A.compile_state(M,AP))
def gaps(F,w):return [f for f in F if f['rule']=='ACT-04' and f['entity']==w and 'same-world return' in f['observed']]
class Tests(unittest.TestCase):
    def test_native_exact_source_absence_lower_bound(self):
        for case in CASES:
            P,M,AP,w=source_fixture(case,'healthy','healthy')
            self.assertFalse([f for f in result(M,AP) if f['verdict']=='FAIL'])
            for fraction in (.99,1.01,20.):
                m,ap=copy.deepcopy(M),copy.deepcopy(AP);a,b=shifted(m,ap,w,fraction);F=result(m,ap);rows=gaps(F,w)
                if fraction<1:
                    self.assertFalse(rows);self.assertFalse([f for f in F if f['verdict']=='FAIL'],F);self.assertTrue(any(f['rule']=='ACT-04' and f['verdict']=='NEEDS REVIEW' and f['entity']==w for f in F))
                else:
                    self.assertEqual(len(rows),1,F);self.assertEqual(rows[0]['i'],[a,b]);self.assertEqual(rows[0]['verdict'],'FAIL')
                    self.assertFalse(any(f['rule']=='ACT-04' and f['verdict']=='FAIL' and 'root crosses world' in f['observed'] for f in F),F)
            print('exact source absence',w,'native gap',endpoints(AP,w),flush=True)
    def test_live_registered_source_return_scope(self):
        for case in CASES:
            with tempfile.TemporaryDirectory() as td:
                c,w=context(Path(td).resolve(),case);m=c.m;self.assertFalse(any(f['verdict']=='FAIL' for f in G.actors(c)))
                M=G.read(m.file('motion'));AP=G.read(m.file('ap'));a,b=shifted(M,AP,w,20.);T=A.compile_state(M,AP)
                for i,kind,d,parents in [('motion','motion',M,['stage']),('ap','actor-state-plan',AP,['story','stage','ledger']),('tracks','actor-state-tracks',T,['story','stage','motion','ap'])]:
                    f=m.file(i);f.write_text(G.canonical(d));m.register(i,kind,f.name,parents=parents,draft=i=='tracks')
                # Rebuilt mutually matching producer records cannot hide a
                # same-world route requiring excessive unseen transit speed.
                from gateset import Ctx
                fresh=Ctx(R,{},m.file('tracks'),m=m,id='tracks');findings=G.actors(fresh)
                self.assertTrue(any(f['rule']=='ACT-04' and f['verdict']=='FAIL' and f['entity']==w and 'same-world return' in f['observed'] and f['missing_units']==[[a,b+1]] for f in findings),findings)
if __name__=='__main__':unittest.main(verbosity=2)
