"""Exact real native controls: no toe buffers/transition scan without heel roll.
No media: both are independently F3-checked numeric finite stair fixtures.
"""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'motion'),str(R/'studio')]
from regress.f6_elevated_sequence import fixture as flat
from regress.f6_aligned_stair_roll import fixture as rolled
from motion import solve as S,stage as ST,foot_roll as FR

class Tests(unittest.TestCase):
    def test_actual_ordinary_flat_and_roll_memory(self):
        original=S.Solver.feet
        with tempfile.TemporaryDirectory() as d:
            for has_roll,maker in ((False,flat),(True,rolled)):
                h=Path(d)/str(has_roll);h.mkdir();p,L,rig,_=maker(h,0);stage=ST.from_plan(p,L);seen=[]
                def feet(s,P):
                    original(s,P)
                    sizes={k:(0 if v is None else v.nbytes) for k,v in P.roll_toes.items()}
                    expected={k:(s.n*4*3*8 if any(st.get('heel_roll') for st in P.B.stances[k]) else 0) for k in 'LR'}
                    self.assertEqual(sizes,expected);seen.append(sizes)
                with patch.object(S.Solver,'feet',feet),patch.object(FR,'attach_transitions',wraps=FR.attach_transitions) as scans:
                    m,why=S.solve(stage,{stage['people'][0]['skeleton']:rig})
                    self.assertIsNotNone(m,why);self.assertTrue(seen);self.assertEqual(scans.call_count,int(has_roll));self.assertEqual(m['solver']['independent_native_checks']['failed'],0)
                    self.assertEqual(bool(m.get('heel_roll_transitions')),has_roll)
                    print('heel_roll',has_roll,'buffers',seen,'auxiliary scans',scans.call_count,flush=True)
                self.assertEqual(any(any(q.values()) for q in seen),has_roll)
if __name__=='__main__':unittest.main(verbosity=2)
