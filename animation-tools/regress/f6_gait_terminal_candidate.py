"""Held actual source gait + exact terminal COM candidate integration.
The current calibrated fixed footfall schedule is genuinely infeasible.
No source retime, no threshold relaxation, no accepted native or force proof.
"""
import sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'motion'),str(R/'regress')]
from regress.f6_gait_chain import fixture,C,S,ST
class Tests(unittest.TestCase):
    def test_two_exact_source_fixed_footfall_terminal_candidates_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d)/str(k);h.mkdir();p,L,r,c=fixture(h,k);c.update(format=C.FORMAT2,terminal_limits=dict(speed_mps=2.,accel_mps2=6.,jerk_mps3=45.,support_margin_m=.002));st=ST.from_plan(p,L);self.assertFalse(ST.problems(st));self.assertEqual(c['stop_effect_i'],1120);m,why=S.solve(st,{st['people'][0]['skeleton']:r});print('actual source terminal v2 HOLD',k,why,flush=True);self.assertIsNone(m);self.assertTrue(any('actual source terminal COM candidate refused' in q['why'] and 'Infeasible' in q['why'] for q in why),why)
if __name__=='__main__':unittest.main(verbosity=2)
