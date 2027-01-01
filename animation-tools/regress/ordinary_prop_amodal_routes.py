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
        for mode,n in [(PA.JOB,6),(PA.ACQ,2),(PA.PROOF,2),(PA.ALL,4)]:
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
    def test_prop_chain_cannot_disappear_by_omission(self):
        self.assertEqual(PC.ordinary_prop_chain_missing({}),[])
        full={k:[k] for k in PC.ORDINARY_PROP_CHAIN}
        self.assertEqual(PC.ordinary_prop_chain_missing(full),[])
        for k in full:
            fewer={a:v for a,v in full.items() if a!=k}
            self.assertEqual(PC.ordinary_prop_chain_missing(fewer),[] if k=='ordinary-prop-scene-amodal-job' else [k])
        for kind in ('ordinary-prop-render-candidate','ordinary-prop-render-readback'):
            missing=PC.ordinary_prop_chain_missing({kind:[kind]})
            self.assertIn('ordinary-prop-amodal-complete',missing);self.assertIn('native-prop-contact-force-proof',missing)
    def test_ordinary_project_preflight_rejects_candidate_without_proof(self):
        from render import ordinary_prop_proof as PP,ordinary_prop_runtime as RT
        p=dict(name='qc6-negative',fps=[24,48,60],render_mode='ordinary-prop',stages=[dict(id='prop',department='render',run=['{py}',RT.WORKER,RT.MODE],needs=[],inputs=[],makes=[PP.declaration(RT.MODE,'prop-out')])]);b=PC.canon(p)
        scope=dict(format=PC.FORMAT,project=p['name'],project_sha256=PC.sha(b),source_mode='chapter-package',source_sha256='a'*64,audio_mode='wordless',cast=['guard'],rates=[24,48,60],bindings={'ordinary-prop-render-candidate':['prop']},auxiliary=[],character_mode='native-generated',render_mode='ordinary-prop');raw=PC.canon(scope)
        d=PC.examine(b,raw,PC.sha(raw),policy=PL.POLICY,routes=GS.ROUTES)
        self.assertFalse(d['shape_complete']);self.assertFalse(d['production_ready'])
        self.assertEqual({x['role'] for x in d['structural_faults'] if x['code']=='MISSING_REQUIRED_PROP_EVIDENCE'},set(PC.ORDINARY_PROP_CHAIN)-{'ordinary-prop-render-candidate','ordinary-prop-scene-amodal-job'})
    def test_scope_and_profile(self):
        r=PC.requirements('chapter-package','wordless',['guard'],[24,48,60],character_mode='native-generated',render_mode='ordinary-prop')
        self.assertIn('chapter-panels',r[PA.JOB].any_direct)
        self.assertIn('environment-props',r[PA.JOB].any_direct)
        self.assertEqual(dict(r[PA.PROOF].exact_parent_kinds),{PA.JOB:1,PA.ACQ:1})
        self.assertIn('ordinary-prop-amodal-proof',r[PA.ALL].direct);self.assertIn('native-prop-contact-force-proof',r[PA.ALL].direct)
        self.assertIn(PA.REVIEW,PL.POLICY['gates'][PA.ACQ]);self.assertIn(PA.CAP_REVIEW,PL.POLICY['gates'][PA.CAP])
        self.assertEqual(PL.POLICY['human'][PA.REVIEW],'reviewer');self.assertEqual(PL.POLICY['human'][PA.CAP_REVIEW],'reviewer')
        with self.assertRaises(ValueError):PA.declaration(PA.JOB,'test',dict(rate='48',n=2,i=9,shot='S'),'prop.example')
        for profile in ('optical','bloodshot','ordinary-prop'):
            rr=PC.requirements('typed-text','wordless',['guard'],[24,48,60],character_mode='native-generated',render_mode=profile)
            self.assertEqual(PA.JOB in rr,profile=='ordinary-prop')
            if profile=='ordinary-prop':self.assertNotIn('chapter-panels',rr[PA.JOB].any_direct)
if __name__=='__main__':unittest.main()
