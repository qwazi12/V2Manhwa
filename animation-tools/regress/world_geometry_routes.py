"""Check closed, draft-only reusable world geometry role coordinator."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as RUN,policy as PL,gateset as GS,production_contract as PC
from studio import department_graph as DG
from world import geometry_roles as WG
class Tests(unittest.TestCase):
    def test_exact_diagnostic_scope(self):
        w,d,out=DG.declaration(WG.KIND,'stage',{'output_id':'generic'})
        self.assertEqual((w,d),(WG.WORKER,'world'))
        st=dict(run=['{py}',w,WG.KIND],makes=out,inputs=list(WG.ROLES),diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),WG.KIND)
        self.assertEqual(GS.ROUTES[WG.KIND]['geometry-role'][0],WG.gate)
        self.assertEqual(PL.POLICY['gates'][WG.KIND]['geometry-role'],WG.RULES)
        self.assertIn(WG.KIND,RUN.CODE_GUARD_MODES);self.assertNotIn(WG.KIND,RUN.MEDIA_MODES)
        for change in (dict(diagnostic=False),dict(inputs=['one']),dict(guard_inputs=['foreign']),dict(makes=[dict(out[0],path='foreign')])):
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,**change))
    def test_general_diagnostic_not_release(self):
        for source in ('typed-text','chapter-package'):
            q=PC.requirements(source,'wordless',['a','b'],[24,48,60],character_mode='native-generated')
            self.assertEqual(q[WG.KIND].mode,'diagnostic');self.assertTrue(q[WG.KIND].optional)
            self.assertEqual(q[WG.KIND].direct,('stage','motion','background-layout','world-geometry-author'))
            self.assertEqual(q['world-geometry-author'].mode,'source')
            self.assertNotIn(WG.KIND,q['layout'].direct)
if __name__=='__main__':unittest.main()
