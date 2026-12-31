"""Pure native scope tests, no pixel output or observer invocation."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'film'),str(ROOT)]
from film import semantic_frame_scope as S
import runpy,json
J=runpy.run_path(str(ROOT/'regress'/'cel_join_qc.py'))
def case(which):
    job,raws,_,_=J['fixture'](which);m,c,p=map(json.loads,raws)
    # Tiny fixture's 1 native tick cannot export 24 fps, so make an exact
    # 10-tick held sample, without creating any pictures.
    m['samples_n']=11;m['samples']=[dict(m['samples'][0],i=i) for i in range(11)]
    c['samples']['s']=[dict(c['samples']['s'][0],i=i) for i in range(10)]
    p['shots'][0]['i']=[0,10]
    return p,m,c
class Tests(unittest.TestCase):
    def test_actual_native_part_owed(self):
        for k in (0,1,2):
            p,m,c=case(k);v=S.frame_scope(S.prepare(p,m,c),24,0)
            self.assertTrue(v['owed']);self.assertEqual(v['unresolved_geometry'],[])
            self.assertEqual(len({q['id'] for q in v['owed']}),len(v['owed']))
            self.assertTrue(any(q['question']=='part-identity' for q in v['owed']))
            if k==2:self.assertTrue(any(q['question']=='finger-count' for q in v['owed']))
    def test_missing_frame_refuses(self):
        p,m,c=case(0);p['expected']['24']=[]
        with self.assertRaises(ValueError):S.prepare(p,m,c)
    def test_wrong_side_refuses(self):
        p,m,c=case(0);p['expected']['24'][0]['parts'][0]['side']='R'
        with self.assertRaises(ValueError):S.frame_scope(S.prepare(p,m,c),24,0)
    def test_offscreen_not_a_visual_pass(self):
        p,m,c=case(0);p['expected']['24'][0]['parts'].pop()
        v=S.frame_scope(S.prepare(p,m,c),24,0)
        self.assertTrue(v['unresolved_geometry'])
        self.assertEqual(v['explicit_offscreen'],[])
        q=v['unresolved_geometry'][0]
        self.assertIn('omits present actor part',q['reason'])
if __name__=='__main__':unittest.main(verbosity=2)
