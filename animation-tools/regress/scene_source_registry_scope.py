"""Exact structural registry scope only, not private source acceptance,
artwork, calibration, producer output or a regression receipt."""
import ast,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import registry as REG,active_gate_audit as AUD
import gateset as GS
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.reg=REG.Registry()
    def test_exact_current_rule_gate_scope(self):
        r=self.reg;gates={p.split('/',1)[1] for p in REG.SCENE_SOURCE_EMITTERS}
        for pair,(file,ids) in REG.SCENE_SOURCE_EMITTERS.items():
            kind,gate=pair.split('/',1);fn,files=GS.ROUTES[kind][gate]
            self.assertEqual(AUD.LOCALIZED[pair],(file,ids));self.assertIn(file,files)
            for i in ids:
                row=r.by_id[i];self.assertEqual(REG.checker_file(row),file)
                self.assertEqual(r.qualify(i,gate),i)
                self.assertTrue(all(r.qualify(i,f)!=i for f in gates-{gate}),i)
        # Original reproduced cross-mode escapes (sharing a checker file).
        for rule,wrong in [('TSRT-01','runtime-plan'),('TSRT-01','runtime-stage'),('TSLR-01','local-metric-return'),('TSAS-01','source-design-work'),('TSPI-01','intrinsic-source-binding'),('SNR-01','scene-narration-review-requirements')]:
            self.assertIsNone(r.qualify(rule,wrong))
    def test_all_named_target_tests_are_real_definitions_and_missing_private_controls_stay_held(self):
        r=self.reg;index=AUD.AuditTestIndex()
        for file,ids in REG.SCENE_SOURCE_EMITTERS.values():
            for i in ids:
                row=r.by_id[i];named=0
                for field in ('controls','faults'):
                    refs=row.get(field) or []
                    if not refs:
                        self.assertEqual(field,'controls',i);self.assertTrue(row.get('no_control_reason'),i)
                        continue
                    for ref in refs:
                        self.assertEqual(index.one(ref),'',ref);suite,name=ref.split(':',1);path=ROOT/REG.SUITES[suite]
                        if name.startswith('test_'):
                            functions={x.name for x in ast.walk(ast.parse(path.read_text())) if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}
                            self.assertIn(name,functions,ref)
                        named+=1
                self.assertGreater(named,0,i)
        self.assertFalse(index.changed())
if __name__=='__main__':unittest.main(verbosity=2)
