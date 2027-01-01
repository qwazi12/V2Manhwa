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
    def test_visible_feature_checker_exact_both_render_profiles_and_prop_routes(self):
        from studio import gateset as G,policy as P
        from finish import face_hand_proof as FH,optical_face_hand as OFH,face_hand_coverage as FHC
        from render import ordinary_prop_actor_semantics as OPAS
        cases=(('face-hand-frame-proof','face-hand-frame-proof',FH.RULES),
               ('face-hand-coverage','face-hand-coverage',FHC.RULES),
               ('optical-face-hand-coverage','optical-face-hand-coverage',OFH.RULES),
               ('ordinary-prop-actor-frame-semantics','actor-frame-semantics',OPAS.RULES),
               ('ordinary-prop-actor-sequence-semantics','actor-sequence-semantics',OPAS.RULES))
        for kind,gate,version in cases:
            with self.subTest(kind=kind):
                self.assertEqual(P.POLICY['gates'][kind][gate],version)
                _,files=G.routed(kind,gate);self.assertIn('finish/final_feature_temporal.py',files)
                receipt=LIN.checks_of({'makes':[{'kind':kind}]})
                self.assertEqual(receipt[kind+':'+gate]['finish/final_feature_temporal.py'],OB.code_of(R/'finish/final_feature_temporal.py'))
    def test_batch_code_identity_matches_individual_and_static_is_fresh(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();(root/'library').mkdir()
            (root/'library/__init__.py').write_text('')
            (root/'library/common.py').write_text('value=2\n')
            (root/'one.py').write_text('from library import common\n')
            (root/'two.py').write_text('from library.common import value\n')
            model=root/'model.json';model.write_text('{"format":"check-1","value":1}')
            names=['one.py','two.py','model.json']
            with patch.object(OB,'R',root),patch.object(OB,'_code',{}):
                old={name:OB.dependency_fingerprint(root/name,root=root) for name in names}
                OB._code.clear()
                batch=OB.dependency_fingerprints(names,root=root);self.assertEqual(batch,old)
                model.write_text('{"format":"check-1","value":2}')
                updated=OB.dependency_fingerprints(names,root=root)
                self.assertNotEqual(updated['model.json'],old['model.json'])
                self.assertEqual(updated['one.py'],old['one.py'])
                cache=dict(OB._code)
                (root/'bad.py').symlink_to(root/'one.py')
                with self.assertRaises(OB.Refused):OB.dependency_fingerprints(['one.py','bad.py'],root=root)
                self.assertEqual(OB._code,cache)
    def test_batch_refuses_same_byte_static_identity_replacement(self):
        from studio.code_closure import FrozenClosure
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();(root/'worker.py').write_text('value=2\n')
            model=root/'model.json';model.write_text('{"format":"check-1","value":1}')
            original=FrozenClosure.walk_many
            def replaced(self,*args,**kwargs):
                result=original(self,*args,**kwargs)
                other=root/'replacement';other.write_bytes(model.read_bytes());other.replace(model)
                return result
            with patch.object(OB,'R',root),patch.object(OB,'_code',{}),patch.object(FrozenClosure,'walk_many',replaced):
                with self.assertRaisesRegex(OB.Refused,'identity changed'):
                    OB.dependency_fingerprints(['worker.py','model.json'],root=root)
                self.assertEqual(OB._code,{})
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
