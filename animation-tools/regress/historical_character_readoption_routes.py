"""Closed signed current historical work-order metadata route; no media."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP,registry as REG
from assets import historical_character_readoption as A
class Tests(unittest.TestCase):
    def test_scope_and_route(self):
        o=A.declaration('out');ins=['archive','source','design','candidate'];s=dict(id='review',inputs=ins,run=['{py}',RUN.HISTORICAL_READOPT_WORKER,A.KIND],makes=[o])
        self.assertEqual(RUN.coordinator_mode(s),A.KIND);self.assertIn(A.KIND,RUN.MEDIA_MODES);self.assertIn(A.KIND,RUN.MATERIAL_MEDIA_KINDS);self.assertTrue(RUN.media_stage(s));self.assertEqual(DG.declaration(A.KIND,'review',{'output_id':'out'})[2],[o])
        with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
        with patch.object(A,'stage') as f:
            with self.assertRaises(ValueError):RUN.coordinator_call(A.KIND,None,{},ins,[],None,declared=o)
            with self.assertRaises(ValueError):RUN._coordinator_call(A.KIND,None,{},ins,[],None,declared=o,approved_media=True)
            f.assert_not_called()
        for bad in ({'diagnostic':True},{'inputs':ins[:-1]},{'inputs':ins+ins[:1]},{'makes':[dict(o,path='other.json')]},{'makes':[dict(o,kind='data')]}):
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,**bad))
        self.assertEqual(PL.POLICY['gates'][A.KIND]['historical-readoption-jobs'],A.RULES);r=GS.routed(A.KIND,'historical-readoption-jobs');self.assertIn(('assets/historical_character_readoption.py','gate'),REG.reach([r[0]],r[1]))
if __name__=='__main__':unittest.main()
