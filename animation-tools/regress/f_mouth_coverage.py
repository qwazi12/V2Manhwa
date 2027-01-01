"""All delivery coverage and actual route metadata only. No images/audio/keys."""
import unittest,sys,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from finish import mouth_coverage as C,mouth_frame_proof as P,production_cels as PC
from studio import run as RUN,department_graph as DG,studio_app as APP,production_contract as PR,media_authority as MA
from render import observed_render as OR
from assets import historical_character_archive as HA
import policy,gateset

class Tests(unittest.TestCase):
    def fixture(self):
        m={'format':'motion-3','hz':[240,1],'samples_n':241,'samples':[{'i':i} for i in range(241)]}
        p={'samples':[0,48000],'viseme':'AA'};e={'actor':'a','event':'e','shot':'s','phones':[p]}
        speech={'treatment':{'mode':'diegetic_dialogue','events':[{'event':'e'}]},'events':[e],'tracks':{'e':[]}}
        candidate={'rates':{str(r):[dict(n=n,i=n*(240//r),shot='s',image_sha256=f'{r*1000+n:064x}') for n in range(r)] for r in (24,48,60)}}
        proofs=[dict(pin={'id':f'p{r}-{n}'},scope=dict(actor='a',event='e',fps=[r,1],frame=n,shot='s',i=z['i'],samples=[n*(48000//r),(n+1)*(48000//r)],phone=p,frame_image={'sha256':z['image_sha256']})) for r in (24,48,60) for n,z in enumerate(candidate['rates'][str(r)])]
        return speech,m,candidate,proofs
    def test_all_rates(self):
        s,m,c,p=self.fixture();r=C.coverage(s,m,c,p,rates=[24,48,60]);self.assertEqual((r['required'],r['covered']),(132,132))
    def test_missing_foreign_and_wrong_frame(self):
        s,m,c,p=self.fixture()
        with self.assertRaises(PC.Hold):C.coverage(s,m,c,p[:-1],rates=[24,48,60])
        for key,val in [('actor','foreign'),('frame',999),('shot','foreign'),('i',1),('samples',[0,2001]),('frame_image',{'sha256':'b'*64})]:
            q=copy.deepcopy(p);q[0]['scope'][key]=val
            with self.assertRaises(ValueError):C.coverage(s,m,c,q,rates=[24,48,60])
        with self.assertRaises(ValueError):C.coverage(s,m,c,p+[p[0]],rates=[24,48,60])
        q=copy.deepcopy(c);q['rates']['48'].pop()
        with self.assertRaises(ValueError):C.coverage(s,m,q,p,rates=[24,48,60])
        s['events'][0]['phones']=[dict(samples=[0,100],viseme='AA'),dict(samples=[100,48000],viseme='B')]
        with self.assertRaises(PC.Hold):C.coverage(s,m,c,p,rates=[24,48,60])
    def test_narrator_no_lip_sync(self):
        s,m,c,p=self.fixture();s['treatment']['mode']='narrator_only';s['tracks']={}
        self.assertEqual(C.coverage(s,m,c,[],rates=[24,48,60])['required'],0)
        with self.assertRaises(ValueError):C.coverage(s,m,c,p,rates=[24,48,60])
    def test_routes_and_privacy(self):
        for k,params,n in ((P.KIND,dict(output_id='mouth',fps=24,shot='s',i=0),9),(C.KIND,dict(output_id='cover'),6)):
            cmd,dept,out=DG.declaration(k,'stage',params)
            st=dict(id='stage',run=['{py}',cmd,k],makes=out,inputs=[str(i) for i in range(n)],department=dept)
            self.assertEqual(RUN.coordinator_mode(st),k);self.assertTrue(RUN.media_stage(st));self.assertIn(k,RUN.PRIVATE_GATE_READ_MODES)
            self.assertIn(k,policy.POLICY['internal']);self.assertIn(k,gateset.ROUTES)
            with self.assertRaises(ValueError):RUN.coordinator_mode({**st,'diagnostic':True})
            with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
        self.assertEqual(policy.POLICY['human'][P.REVIEW],'reviewer')
        # Raw reviewer is conditional; do not demand it on every nonspeech frame.
        self.assertNotIn(P.REVIEW,policy.POLICY['gates']['native-render-frame-observation'])
        c=SimpleNamespace(m=object(),project={},id='coverage')
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(HA,'require_read_scope') as old:
            with self.assertRaises(PC.Hold):C.authorized(c)
            old.assert_not_called()
    def test_native_spoken_profile_guard(self):
        for mode,src in [('native-generated','typed-text'),('native-reuse','chapter-package')]:
            q=PR.requirements(src,'spoken',['actor'],[24,48,60],character_mode=mode)
            self.assertEqual(q['observed-render'].guard_direct,('mouth-coverage','face-hand-coverage'));self.assertTrue(q['mouth-frame-proof'].optional);self.assertFalse(q['mouth-coverage'].optional)
            self.assertIn('native-frame-observation',q['mouth-frame-proof'].any_direct)
            self.assertNotIn('speech-performance-draft',q['mouth-coverage'].direct)
        for mode,audio in [('supplied','spoken'),('native-generated','wordless')]:
            self.assertNotIn('mouth-coverage',PR.requirements('typed-text',audio,['actor'],[24,48,60],character_mode=mode))
    def test_actual_native_render_guard(self):
        A={'candidate':{'kind':'bloodshot-render-candidate'},'n':{'kind':'narration'},'p':{'kind':'c2-unsigned-package'},'g':{'kind':C.KIND}}
        rec={i:(None,a) for i,a in A.items()}
        m=SimpleNamespace(d={'artifacts':A},_upstream=lambda i:{'n','p'})
        with self.assertRaises(PC.Hold):OR.mouth_guard(m,rec,'candidate',[])
        self.assertEqual(OR.mouth_guard(m,rec,'candidate',['g']),['g'])
        with self.assertRaises(ValueError):OR.mouth_guard(m,rec,'candidate',['g','g'])
        m._upstream=lambda i:{'n'}
        self.assertEqual(OR.mouth_guard(m,rec,'candidate',[]),[])
if __name__=='__main__':unittest.main()
