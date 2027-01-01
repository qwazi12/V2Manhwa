"""No actual process, codec, observer, or media. Closed signed routes only."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'character'),str(R)]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP,registry as REG
from assets import articulation_acquisition as A,articulation_observer as AO
from manifest import Manifest
import bodies as B
class Tests(unittest.TestCase):
    def test_closed_signed_modes(self):
        for mode in A.MODES:
            j='a'*64;u='actor.L.hand';params=dict(output_id='out',job=j)
            if mode==AO.VISIBLE:params['unit']=u
            o=A.declaration(mode,'out',j,u);s=dict(id='pose',inputs=['job','picture'],run=['{py}',RUN.POSE_ACQUISITION_WORKER,mode],makes=[o])
            self.assertEqual(RUN.coordinator_mode(s),mode);self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.MATERIAL_MEDIA_KINDS);self.assertTrue(RUN.media_stage(s));self.assertIn(mode,RUN.CODE_GUARD_MODES)
            self.assertEqual(DG.declaration(mode,'pose',params)[2],[o])
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with patch.object(A,'stage') as f:
                with self.assertRaises(ValueError):RUN.coordinator_call(mode,None,{},[],[],None,declared=o)
                with self.assertRaises(ValueError):RUN._coordinator_call(mode,None,{},[],[],None,declared=o,approved_media=True)
                f.assert_not_called()
            for bad in ({'diagnostic':True},{'inputs':['job','job']},{'inputs':['job']},{'makes':[dict(o,path='other.json')]},{'makes':[dict(o,kind='data')]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,**bad))
    def test_exact_gate_routes(self):
        for k,g,v in ((A.ACQUIRE,'acquisition',A.FORMAT),(AO.VISIBLE,'visible-acquisition',A.MASK_RULE),(AO.RETURN_SOURCE,'response-acquisition',A.RESPONSE_RULE)):
            self.assertEqual(PL.POLICY['gates'][k][g],v);r=GS.routed(k,g);self.assertIn('assets/articulation_acquisition.py',r[1]);self.assertIn('studio/media_authority.py',r[1]);self.assertIn(('assets/articulation_acquisition.py','gate'),REG.reach([r[0]],r[1]))
        self.assertEqual(PL.POLICY['gates'][AO.AMODAL]['amodal-intake-mask'],'articulation-amodal-intake-mask-1');self.assertEqual(PL.POLICY['gates'][AO.AMODAL_SOURCE]['amodal-intake-source'],'articulation-amodal-intake-source-2')
    def test_construction_scope_only(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'rig.json').write_text('{}');m=Manifest(p/'manifest.json',project='acq-route');m.register('rig','skeleton','rig.json')
            for mode in A.MODES:
                self.assertEqual(B.not_ready(m,['rig'],[mode],lambda *x:None,trusted_construction=mode),[])
                self.assertTrue(B.not_ready(m,['rig'],['motion'],lambda *x:None,trusted_construction=mode))
if __name__=='__main__':unittest.main()
