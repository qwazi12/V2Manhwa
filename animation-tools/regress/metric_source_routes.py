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
    def test_native_preflight_cannot_omit_procurement(self):
        from motion import layout_approved as AA
        p=dict(name='generic-metric',fps=[24,48,60],stages=[dict(id='layout',department='layout',run=['{py}',AA.WORKER,AA.LAYOUT],needs=[],inputs=[],makes=[AA.declaration(AA.LAYOUT,'l')])])
        b=PC.canon(p);scope=dict(format=PC.FORMAT,project=p['name'],project_sha256=PC.sha(b),source_mode='typed-text',source_sha256='a'*64,audio_mode='wordless',cast=['first'],rates=[24,48,60],bindings={'layout':['layout']},auxiliary=[],character_mode='native-generated')
        r=PC.canon(scope);d=PC.examine(b,r,PC.sha(r),policy=PL.POLICY,routes=GS.ROUTES)
        self.assertFalse(d['shape_complete']);self.assertFalse(d['production_ready'])
        self.assertTrue(any(x['code']=='MISSING_ROLE' and x['role']==MR.CANDIDATE for x in d['structural_faults']))
if __name__=='__main__':unittest.main()
