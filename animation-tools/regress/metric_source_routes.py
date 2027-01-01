"""Closed studio routes for source metric procurement, not production media."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as RUN,policy as PL,gateset as GS,production_contract as PC
from studio import department_graph as DG
from motion import layout_requirements_record as MR
class Tests(unittest.TestCase):
    def test_closed_request_candidate(self):
        for mode,n in ((MR.REQUEST,3),(MR.CANDIDATE,10)):
            w,d,out=DG.declaration(mode,'s',{'output_id':'actual'})
            self.assertEqual((w,d),(MR.WORKER,'layout'))
            st=dict(run=['{py}',w,mode],makes=out,inputs=[str(i) for i in range(n)],guard_inputs=['art'] if mode==MR.CANDIDATE else [])
            self.assertEqual(RUN.coordinator_mode(st),mode)
            self.assertNotIn(mode,RUN.MEDIA_MODES)
            self.assertIn(mode,RUN.CODE_GUARD_MODES)
            self.assertEqual(PL.POLICY['gates'][mode]['metric-source'],MR.RULES)
            self.assertEqual(GS.ROUTES[mode]['metric-source'][0],MR.gate)
            red=dict(st,makes=[dict(out[0],path='foreign')])
            with self.assertRaises(ValueError):RUN.coordinator_mode(red)
            if mode==MR.CANDIDATE:self.assertEqual(RUN.articulation_guard_worker(st),mode)
            else:
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,guard_inputs=['foreign']))
    def test_native_layout_guard_is_required_not_selected(self):
        for source in ('typed-text','chapter-package'):
            for audio in ('spoken','wordless'):
                for mode in (('native-generated','native-reuse') if source=='chapter-package' else ('native-generated',)):
                    q=PC.requirements(source,audio,['first','second'],[24,48,60],character_mode=mode)
                    self.assertFalse(q[MR.REQUEST].optional);self.assertFalse(q[MR.CANDIDATE].optional)
                    self.assertIn(MR.REQUEST,q[MR.CANDIDATE].direct)
                    self.assertIn(MR.CANDIDATE,q['layout'].guard_direct)
                    self.assertNotIn(MR.CANDIDATE,q['layout'].direct)
                    self.assertNotIn(MR.CANDIDATE,q['adaptive-geometry-review'].direct)
                    self.assertNotIn(MR.CANDIDATE,q['approved-adaptive-constraints'].direct)
        self.assertNotIn(MR.CANDIDATE,PC.requirements('typed-text','wordless',['first'],[24,48,60]))
if __name__=='__main__':unittest.main()
