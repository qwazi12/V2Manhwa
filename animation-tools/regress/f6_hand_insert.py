"""Actual source stationary grasp camera detail on native hand geometry. No media."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT)]
import f6_supported_acquisition as A
import f6_motion as F
import motion_camera as G
class Tests(unittest.TestCase):
    def test_source_hand_detail_native_camera(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                with self.subTest(story=k):
                    s,rig,p,l,w=A.source(k,Path(d))
                    inserts=[q for q in s['shots'] if q['size']=='insert']
                    self.assertTrue(inserts)
                    self.assertTrue(all(q.get('insert',{}).get('sides')==[w['hand'][0]] for q in inserts),inserts)
                    m,why=F.S.solve(s,{s['people'][0]['skeleton']:rig});self.assertIsNotNone(m,why)
                    c=F.C.solve_camera(s,m,width=160,height=120,rig_bytes={w['actor']:Path(rig).read_bytes()})
                    rows=G.check(c,s,m,p,base=Path(d))
                    failures=[(x['rule'],x['observed']) for x in rows if x['verdict']=='FAIL']
                    self.assertFalse(failures,failures)
                    self.assertTrue(any(x['rule']=='MCAM-04' and x['verdict']=='PASS' for x in rows))
if __name__=='__main__':unittest.main()
