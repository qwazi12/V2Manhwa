"""Exact old path-prefix parity and fast structural validation, no media."""
import random,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio')]
from studio import production_contract as P
class Tests(unittest.TestCase):
    def test_prefix_and_casefold_parity(self):
        for seed in range(32):
            g=random.Random(seed);old=set();v=P.OutputPaths()
            for _ in range(90):
                k=tuple(g.choice(('A','a','B','foo','file.json','FILE.json')).casefold() for _ in range(g.randrange(0,5)))
                conflict=any(k[:len(z)]==z or z[:len(k)]==k for z in old)
                if conflict:
                    with self.assertRaisesRegex(ValueError,'conflicting output path'):v.add(k)
                else:v.add(k);old.add(k)
    def test_many_unrelated_dynamic_outputs_and_attacks(self):
        from studio import policy
        p=dict(name='test',stages=[dict(id='cel-'+str(i),department='drawing',needs=[],run=['{py}','fixture-metadata.py'],makes=[dict(id='out-'+str(i),kind='data',path='parts/'+str(i)+'/proof.json')]) for i in range(1024)])
        r=P.project_structure(p,policy.POLICY,R,R);self.assertEqual(len(r[0]),1024)
        for path in ('PARTS/37/PROOF.JSON','parts/37','parts/37/proof.json/inside'):
            q=dict(p,stages=p['stages']+[dict(id='other',department='drawing',needs=[],run=['{py}','fixture-metadata.py'],makes=[dict(id='unique',kind='data',path=path)])])
            with self.assertRaisesRegex(ValueError,'conflicting output path'):P.project_structure(q,policy.POLICY,R,R)
if __name__=='__main__':unittest.main()
