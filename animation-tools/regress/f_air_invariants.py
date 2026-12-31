"""Data-only independent actual AIR invariants, no media."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from world import air_invariants as V,motion3_air as A
from f6_air import fixture
class Tests(unittest.TestCase):
    def test_actual_air_invariants(self):
        M,S=fixture(120,2,wind=True,moving=True);T=A.simulate(M,S);F=V.check_invariants(M,S,T);self.assertEqual({x['entity'] for x in F},{e['id'] for e in S['entities']})
    def test_radial_and_rigid_faults(self):
        M,S=fixture(120,2,wind=True,moving=True);T=A.simulate(M,S)
        t=copy.deepcopy(T);r=next(x for x in t['tracks'] if x['mode']=='tether')['samples'][5];rad=A.unit(A.sub(r['points_m'][1],r['points_m'][0]),'radial');r['velocities_mps'][1]=A.add(r['velocities_mps'][1],A.mul(rad,.2))
        with self.assertRaisesRegex(ValueError,'radial velocity'):V.check_invariants(M,S,t)
        t=copy.deepcopy(T);r=next(x for x in t['tracks'] if x['mode']=='rigid')['samples'][5];r['points_m'][0][0]+=.1
        with self.assertRaisesRegex(ValueError,'rigid object moved'):V.check_invariants(M,S,t)
    def test_relift_force_fault(self):
        M,S=fixture(120,2,wind=False,moving=False);T=A.simulate(M,S)
        t=copy.deepcopy(T);r=next(x for x in t['tracks'] if x['mode']=='free' and any(y['state']=='settled' for y in x['samples']));rows=r['samples']
        k=next(i for i in range(1,len(rows)) if rows[i-1]['state']=='settled');rows[k]['state']='airborne'
        with self.assertRaisesRegex(ValueError,'relift without admissible'):V.check_invariants(M,S,t)
if __name__=='__main__':unittest.main(verbosity=2)
