"""Closed future intake routes; absolutely no packet/image files in tests."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'character'),str(R)]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP,registry as REG
from assets import articulation_amodal_intake as A,articulation_observer as AO
class Tests(unittest.TestCase):
    def test_signed_modes(self):
        for mode in A.MODES:
            j='a'*64;o=A.declaration(mode,'out',j);ins=['job','layer','packet']+(['source'] if mode==A.MASK else []);s=dict(id='amodal',inputs=ins,run=['{py}',RUN.AMODAL_INTAKE_WORKER,mode],makes=[o])
            self.assertEqual(RUN.coordinator_mode(s),mode);self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.MATERIAL_MEDIA_KINDS);self.assertTrue(RUN.media_stage(s));self.assertIn(mode,RUN.CODE_GUARD_MODES);self.assertEqual(DG.declaration(mode,'amodal',{'output_id':'out','job':j})[2],[o])
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with patch.object(A,'stage') as f:
                with self.assertRaises(ValueError):RUN.coordinator_call(mode,None,{},ins,[],None,declared=o)
                with self.assertRaises(ValueError):RUN._coordinator_call(mode,None,{},ins,[],None,declared=o,approved_media=True)
                f.assert_not_called()
            for bad in ({'diagnostic':True},{'inputs':ins[:-1]},{'inputs':ins+ins[:1]},{'makes':[dict(o,path='other.json')]},{'makes':[dict(o,kind='data')]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,**bad))
    def test_packet_not_code_only(self):
        self.assertIn(A.PACKET,PL.POLICY['given']);self.assertIn(A.PACKET,RUN.MATERIAL_MEDIA_KINDS);self.assertEqual(PL.POLICY['gates'][A.PACKET][A.PACKET_REVIEW],A.PACKET_REVIEW_RULE);self.assertEqual(PL.POLICY['human'][A.PACKET_REVIEW],'reviewer')
        with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[{'id':'packet','kind':A.PACKET,'files':['never-read.json']}]})
        # Invalid registration request is refused before path read.
        with self.assertRaises(ValueError):A.register_packet_root(type('M',(),{'project':'p'})(),{'name':'other'},None,'packet','f'*64)
    def test_exact_route_gates(self):
        for k,g,v in ((A.SOURCE,'amodal-intake-source',A.SOURCE_RULE),(A.MASK,'amodal-intake-mask',A.MASK_RULE)):
            self.assertEqual(PL.POLICY['gates'][k][g],v);r=GS.routed(k,g);self.assertIn('assets/articulation_amodal_intake.py',r[1]);self.assertIn('studio/media_authority.py',r[1]);self.assertIn(('assets/articulation_amodal_intake.py','gate'),REG.reach([r[0]],r[1]))
        self.assertEqual(PL.POLICY['gates'][AO.JOB]['observer-job'],AO.JOB_RULE);self.assertEqual(PL.POLICY['gates'][AO.AMODAL_PROOF]['amodal-proof'],AO.AMODAL_RULE)
if __name__=='__main__':unittest.main()
