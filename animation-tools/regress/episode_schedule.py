"""Two unrelated actual validated Desk graphs, no media/process/spend."""
import sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from regress.production_desk import Case,S
from studio import episode_schedule as ES

class Tests(unittest.TestCase):
    def test_two_actual_parallel_waves_and_head_invalidation(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                x=Case(Path(t),k);a,b,c=x.names;x.snapshot()
                r=x.d.episode_schedule();self.assertEqual({v['stage'] for v in r['dispatch_wave']},{a,c})
                self.assertEqual(r['resources']['projected_wave_used']['workers'],2)
                self.assertIsNone(r['declared_estimate']['actual_eta_ns']);self.assertTrue(all(v['delivery_status']=='UNPROVEN' for v in r['targets']))
                first=r['dispatch_wave'][0];h=x.d.claim_scheduled(first['id'],head=r['head'])
                with self.assertRaises(ValueError):x.d.claim_scheduled(r['dispatch_wave'][1]['id'],head=r['head'])
                s=x.d.episode_schedule();self.assertEqual(len(s['dispatch_wave']),1);self.assertNotEqual(s['dispatch_wave'][0]['stage'],h['stage'])
                h2=x.d.claim_scheduled(s['dispatch_wave'][0]['id'],head=s['head']);self.assertNotEqual(h2['worker'],h['worker']);self.assertEqual(x.d.episode_schedule()['dispatch_wave'],[])
                self.assertFalse(r['production_ready'])
    def test_paid_or_time_held_and_bounded_quotes(self):
        for kw in ({'credits':1},{'mode':'PRODUCTION'},{'time_est':11*S}):
            with tempfile.TemporaryDirectory() as t:
                x=Case(Path(t),**kw);x.snapshot();r=x.d.episode_schedule()
                self.assertNotIn(x.names[0],{v['stage'] for v in r['dispatch_wave']});self.assertTrue(any(v['stage']==x.names[0] for v in r['held_or_unmeasured']))
                self.assertEqual(r['budget']['authorized_wave_credits'],0);self.assertEqual(r['budget']['authorized_wave_micro'],0)
                self.assertFalse(r['production_ready'])
if __name__=='__main__':unittest.main(verbosity=2)
