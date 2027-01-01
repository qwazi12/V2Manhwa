"""Signed historical source and candidate route metadata only."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP,registry as REG
from assets import historical_character_archive as A
class Tests(unittest.TestCase):
    def test_signed_routes(self):
        for mode in A.MODES:
            item='a'*64;o=A.declaration(mode,'out',item);ins=['current','intent','old_manifest','old_project'] if mode==A.ARCHIVE else ['archive'];s=dict(id='history',inputs=ins,run=['{py}',RUN.HISTORICAL_CHAR_WORKER,mode],makes=[o])
            self.assertEqual(RUN.coordinator_mode(s),mode);self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.MATERIAL_MEDIA_KINDS);self.assertTrue(RUN.media_stage(s));self.assertIn(mode,RUN.CODE_GUARD_MODES)
            self.assertEqual(DG.declaration(mode,'history',dict(output_id='out') if mode==A.ARCHIVE else dict(output_id='out',item=item))[2],[o])
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with patch.object(A,'stage') as f:
                with self.assertRaises(ValueError):RUN.coordinator_call(mode,None,{},ins,[],None,declared=o)
                with self.assertRaises(ValueError):RUN._coordinator_call(mode,None,{},ins,[],None,declared=o,approved_media=True)
                f.assert_not_called()
            for bad in ({'diagnostic':True},{'inputs':ins[:-1]},{'inputs':ins+ins[:1]},{'makes':[dict(o,path='other.json')]},{'makes':[dict(o,kind='data')]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,**bad))
    def test_gates(self):
        for k,g,v in ((A.ARCHIVE,'historical-archive',A.RULES),(A.CANDIDATE,'historical-candidate',A.CANDIDATE_RULE)):
            self.assertEqual(PL.POLICY['gates'][k][g],v);r=GS.routed(k,g);self.assertIn('assets/historical_character_archive.py',r[1]);self.assertIn('studio/media_authority.py',r[1]);self.assertIn(('assets/historical_character_archive.py','gate'),REG.reach([r[0]],r[1]))
if __name__=='__main__':unittest.main()
