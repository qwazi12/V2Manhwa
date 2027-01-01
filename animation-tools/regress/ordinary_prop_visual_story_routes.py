"""No private media: exact visual story gate and distinct receipt wiring."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as RUN,policy as PL,gateset as GS,production_contract as PC
from studio import department_graph as DG,optical_profile as OPT
from render import ordinary_prop_visual_story_review as VS,ordinary_prop_scene_bridge as SB
class Tests(unittest.TestCase):
    def test_exact_private_mode_and_two_guard_boundary(self):
        for mode,n,g in ((VS.JOB,14,['actor']), (VS.REVIEW,2,[]),(SB.RENDERED,12,['actor','story'])):
            w,d,out=DG.declaration(mode,'s',{'output_id':'scene'})
            st=dict(run=['{py}',w,mode],makes=out,inputs=[str(i) for i in range(n)],guard_inputs=g)
            self.assertEqual(RUN.coordinator_mode(st),mode)
            for roles in (RUN.MEDIA_MODES,RUN.PRIVATE_GATE_READ_MODES,RUN.MATERIAL_MEDIA_KINDS,OPT.NONOPTICAL):self.assertIn(mode,roles)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,guard_inputs=['a','b','c']))
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
        self.assertEqual(PL.POLICY['human'][VS.HUMAN],'reviewer')
        self.assertEqual(PL.POLICY['gates'][VS.JOB][VS.HUMAN],VS.HUMAN_RULE)
        self.assertEqual(PL.POLICY['gates'][SB.RENDERED]['scene-rendered'],SB.RULES)
    def test_native_prop_branch_all_rates(self):
        for source in ('typed-text','chapter-package'):
            q=PC.requirements(source,'wordless',['one','two'],[24,48,60],character_mode='native-generated',render_mode='ordinary-prop')
            self.assertIn(VS.JOB,PC.ORDINARY_PROP_CHAIN);self.assertIn(VS.REVIEW,PC.ORDINARY_PROP_CHAIN)
            self.assertEqual(q[SB.RENDERED].guard_direct,('ordinary-prop-actor-sequence-semantics',VS.REVIEW))
            self.assertIn(VS.JOB,q[VS.REVIEW].direct)
            self.assertEqual(q[VS.JOB].guard_direct,('ordinary-prop-actor-sequence-semantics',))
            self.assertIn('plan',q[VS.JOB].direct);self.assertIn('shots',q[VS.JOB].direct)
            self.assertEqual(set(PC.ordinary_prop_chain_missing({VS.JOB:['s']})),set(PC.ORDINARY_PROP_CHAIN)-{VS.JOB,'ordinary-prop-scene-amodal-job'})
if __name__=='__main__':unittest.main()
