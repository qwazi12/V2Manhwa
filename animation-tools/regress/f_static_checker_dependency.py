"""Static checker JSON dependency is exact, typed and live, never a script."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import observer as OB,lineage as LIN
class Tests(unittest.TestCase):
    def test_actual_motion_checker_static_model_registered_without_script_parse(self):
        out=LIN.checks_of({'makes':[{'kind':'motion'}]})
        q=out['motion:bound']['world/anatomical_segment_model_v1.json']
        self.assertEqual(q['kind'],'static-json');self.assertEqual(q['format'],'provisional-axisymmetric-body-model-1')
        self.assertEqual(q['sha256'],__import__('hashlib').sha256((R/'world/anatomical_segment_model_v1.json').read_bytes()).hexdigest())
        self.assertEqual(out['motion:bound']['motion/solve.py'],OB.code_of(R/'motion/solve.py'))
    def test_same_size_static_data_edit_changes_actual_checks_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();q=root/'model.json';q.write_text('{"format":"fixture-1","version":1,"x":1}')
            with patch.object(LIN,'R',root),patch.object(LIN.GS,'routed',return_value=(lambda:None,['model.json'])):
                st={'makes':[{'kind':'motion'}]};first=LIN.checks_of(st);q.write_text('{"format":"fixture-1","version":1,"x":2}');second=LIN.checks_of(st)
                a=first['motion:bound']['model.json'];b=second['motion:bound']['model.json'];self.assertEqual(a['bytes'],b['bytes']);self.assertNotEqual(a['sha256'],b['sha256']);self.assertNotEqual(first,second)
    def test_missing_foreign_unknown_and_malformed_static_dependency_refused(self):
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as outside:
            root=Path(d).resolve();ext=Path(outside).resolve()/'x.json';ext.write_text('{"format":"x"}')
            bad=root/'x.txt';bad.write_text('{}');link=root/'link.json';link.symlink_to(ext)
            for x in (root/'missing.json',bad,ext,root/'..'/'x.json',link):
                with self.assertRaises(OB.Refused):OB.dependency_fingerprint(x,root=root)
            q=root/'model.json'
            for raw in ('{"format":"x","format":"y"}','{"format":"x","value":NaN}','[]','{"x":1}'):
                q.write_text(raw)
                with self.assertRaises(OB.Refused):OB.dependency_fingerprint(q,root=root)
if __name__=='__main__':unittest.main()
