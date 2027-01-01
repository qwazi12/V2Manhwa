"""All future historical observation/recipe signed read routes, no real media."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP,registry as REG
from assets import historical_character_observation as A
class Tests(unittest.TestCase):
    def test_scope_routes(self):
        counts={A.GEOM:8,A.IND:4,A.C2_MODE:4,A.C3_MODE:5,A.C2_RECIPE_MODE:1,A.C3_RECIPE_MODE:1}
        for mode in A.MODES:
            j='a'*64;o=A.declaration(mode,'out',j);ins=[f'x{i}' for i in range(counts[mode])];s=dict(id='review',inputs=ins,run=['{py}',RUN.HISTORICAL_OBSERVATION_WORKER,mode],makes=[o])
            self.assertEqual(RUN.coordinator_mode(s),mode);self.assertIn(mode,RUN.MEDIA_MODES);self.assertTrue(RUN.media_stage(s));self.assertIn(mode,RUN.CODE_GUARD_MODES)
            params=dict(output_id='out');params.update(job=j) if mode==A.IND else None
            self.assertEqual(DG.declaration(mode,'review',params)[2],[o])
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with patch.object(A,'stage') as f:
                with self.assertRaises(ValueError):RUN.coordinator_call(mode,None,{},ins,[],None,declared=o)
                with self.assertRaises(ValueError):RUN._coordinator_call(mode,None,{},ins,[],None,declared=o,approved_media=True)
                f.assert_not_called()
            for bad in ({'diagnostic':True},{'inputs':ins[:-1]},{'inputs':ins+ins[:1]},{'makes':[dict(o,path='other.json')]},{'makes':[dict(o,kind='data')]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,**bad))
    def test_gates_and_existing_review(self):
        for k,g,v in ((A.GEOM,'historical-component-geometry',A.GEOM_RULE),(A.IND,'historical-observation-data',A.IND_RULE)):
            self.assertEqual(PL.POLICY['gates'][k][g],v);r=GS.routed(k,g);self.assertIn(('assets/historical_character_observation.py','gate'),REG.reach([r[0]],r[1]))
        for k,g,h in ((A.DA.OBS_KIND,'design-observation-data','design-observation-review'),(A.CC.OBS_KIND,'component-observation-data','component-observation-review')):
            self.assertIn(h,PL.POLICY['gates'][k]);self.assertIn('assets/historical_character_observation.py',GS.routed(k,g)[1])
        self.assertNotIn(A.GEOM,PL.POLICY['gates'].get('design-art-job-set',{}));self.assertEqual(PL.POLICY['gates'][A.HCA.ARCHIVE]['historical-archive'],A.HCA.RULES)
if __name__=='__main__':unittest.main()
