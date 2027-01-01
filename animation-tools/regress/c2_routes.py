"""Actual fixed runner/app C2 successor graph declarations, no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'studio'));sys.path.insert(0,str(R))
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP
from assets import c2_metadata as CM

class Controls(unittest.TestCase):
    def test_exact_six_coordinator_modes(self):
        for mode in CM.MODES:
            o=CM.declaration(mode,'out');st=dict(id='mode',inputs=['exact'],run=['{py}',RUN.C2_METADATA_WORKER,mode],makes=[o])
            self.assertEqual(RUN.coordinator_mode(st),mode)
            self.assertNotIn(mode,RUN.MEDIA_MODES)
            self.assertIn(mode,RUN.CODE_GUARD_MODES)
            self.assertEqual(DG.declaration(mode,'mode',{'output_id':'out'})[2],[o])
            self.assertTrue(APP.verify_data_graph({'stages':[st]}))
            for mutation in ({'diagnostic':True},{'makes':[dict(o,path='other.json')]},{'makes':[dict(o,extra='forged')]},{'inputs':[]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,**mutation))
    def test_exact_signer_and_machine_routes(self):
        for kind in (CM.DRAFT,CM.DESIGN,CM.MODEL,CM.SHEET):
            self.assertEqual(PL.POLICY['gates'][kind]['c2-metadata'],CM.RULES)
            self.assertIsNotNone(GS.routed(kind,'c2-metadata'))
            self.assertIn('assets/c2_metadata.py',GS.routed(kind,'c2-metadata')[1])
        self.assertEqual(PL.POLICY['human'][CM.OWNER_D],'owner')
        self.assertEqual(PL.POLICY['human'][CM.OWNER_S],'owner')
        self.assertEqual(PL.POLICY['gates'][CM.DRAFT][CM.OWNER_D],CM.OWNER_D_RULE)
        self.assertEqual(PL.POLICY['gates'][CM.SHEET][CM.OWNER_S],CM.OWNER_S_RULE)
        self.assertEqual(PL.POLICY['gates'][CM.SIG]['c2-sheet-signature'],CM.SIG_RULES)
        self.assertIsNotNone(GS.routed(CM.SIG,'c2-sheet-signature'))
        self.assertIsNotNone(GS.routed(CM.FINAL,'character-sheet'))
        for k in CM.KINDS:
            if k!=CM.FINAL:self.assertNotIn(k,PL.POLICY['raw'])
if __name__=='__main__':unittest.main(verbosity=2)
