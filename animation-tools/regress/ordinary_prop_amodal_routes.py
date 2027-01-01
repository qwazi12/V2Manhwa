"""No private media reads or rendering: native prop observer dispatch contract."""
import sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as RUN,policy as PL,gateset as GS,production_contract as PC
from studio import department_graph as DG,optical_profile as OPT
from render import ordinary_prop_amodal as PA

class Tests(unittest.TestCase):
    def test_exact_private_modes(self):
        for mode,n in [(PA.JOB,6),(PA.ACQ,2),(PA.PROOF,2),(PA.ALL,3)]:
            values=dict(output_id='test') if mode==PA.ALL else dict(output_id='test',clock=dict(rate='24',n=1,i=10,shot='S'),logical='prop.example')
            w,dept,outputs=DG.declaration(mode,'test',values)
            self.assertEqual((w,dept),(PA.WORKER,'visual-qc'))
            st=dict(run=['{py}',w,mode],makes=outputs,inputs=[f'in{i}' for i in range(n)])
            self.assertEqual(RUN.coordinator_mode(st),mode)
            self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES)
            self.assertIn(mode,RUN.MATERIAL_MEDIA_KINDS);self.assertIn(mode,OPT.NONOPTICAL)
            for key,value in [('diagnostic',True),('guard_inputs',['foreign']),('inputs',['one'])]:
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,**{key:value}))
            with self.assertRaises((ValueError,KeyError)):RUN.coordinator_mode(dict(st,makes=[dict(outputs[0],path='foreign.json')]))
            self.assertIn('prop-amodal',GS.ROUTES[mode]);self.assertEqual(PL.POLICY['gates'][mode]['prop-amodal'],PA.RULES)
    def test_scope_and_profile(self):
        r=PC.requirements('chapter-package','wordless',['guard'],[24,48,60],character_mode='native-generated',render_mode='bloodshot')
        self.assertIn('chapter-panels',r[PA.JOB].any_direct)
        self.assertIn('environment-props',r[PA.JOB].any_direct)
        self.assertEqual(dict(r[PA.PROOF].exact_parent_kinds),{PA.JOB:1,PA.ACQ:1})
        self.assertIn('ordinary-prop-amodal-proof',r[PA.ALL].direct)
        self.assertIn(PA.REVIEW,PL.POLICY['gates'][PA.ACQ]);self.assertIn(PA.CAP_REVIEW,PL.POLICY['gates'][PA.CAP])
        self.assertEqual(PL.POLICY['human'][PA.REVIEW],'reviewer');self.assertEqual(PL.POLICY['human'][PA.CAP_REVIEW],'reviewer')
        with self.assertRaises(ValueError):PA.declaration(PA.JOB,'test',dict(rate='48',n=2,i=9,shot='S'),'prop.example')
        for profile in ('optical','bloodshot'):
            rr=PC.requirements('typed-text','wordless',['guard'],[24,48,60],character_mode='native-generated',render_mode=profile)
            self.assertEqual(PA.JOB in rr,profile=='bloodshot')
            if profile=='bloodshot':self.assertNotIn('chapter-panels',rr[PA.JOB].any_direct)
if __name__=='__main__':unittest.main()
