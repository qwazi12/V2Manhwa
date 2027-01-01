"""Exact guarded request shape tests; no media or actual source/approval."""
import sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from render import request_production as A
import run
class Tests(unittest.TestCase):
    def test_guard_only_roles(self):
        roles={k:(None,dict(kind=v,draft=False)) for k,v in [('m','motion'),('c','camera'),('x','xsheet'),('p','picture-plan'),('d','asset-pack'),('w','prop-continuity-production')]}
        pick=['m','c','x','p','d'];self.assertEqual(A.roles(roles,pick,['w'])[1],'w')
        for chosen,guard in [(pick,[]),(pick+['w'],[]),(pick+['w'],['w'])]:
            with self.assertRaises(ValueError):A.roles(roles,chosen,guard)
        roles['w'][1]['draft']=True
        with self.assertRaises(ValueError):A.roles(roles,pick,['w'])
    def test_exact_coordinator_no_render(self):
        s=dict(id='request',department='render',run=['{py}',A.WORKER,A.MODE],inputs=['m','c','x','p','d'],guard_inputs=['w'],makes=[dict(id='rq',kind=A.KIND,path=A.PATH)])
        self.assertEqual(run.coordinator_mode(s),A.MODE);self.assertFalse(run.media_stage(s))
        s.pop('guard_inputs')
        with self.assertRaises(ValueError):run.coordinator_mode(s)
if __name__=='__main__':unittest.main(verbosity=2)
