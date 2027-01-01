"""A collision anywhere blocks even the first chapter-source stage."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'studio'), str(ROOT)]
from studio import run, registry
from world import source_weather_work as weather


class RuleIdentity(unittest.TestCase):
    def test_gate_registration_preserves_live_witness_lookup(self):
        import gateset
        manifest = SimpleNamespace(path=ROOT / "absent-manifest.json")
        self.assertIsNone(gateset.witness_rows(manifest, "missing", 1, "fp", "gate", "v"))
        self.assertIsNone(gateset.witness(manifest)("missing", 1, "fp", "gate", "v"))

    def test_unique_global_rules_and_separate_scopes(self):
        rows, bad = registry.collect()
        self.assertFalse(bad)
        ids = [r['id'] for r in rows]
        self.assertEqual(len(set(ids)), len(ids))
        for module, expected in (
            ('gates/swept_world_support.py', {'SWW-01', 'SWW-02'}),
            (weather.WORKER, {'SCWW-01', 'SCWW-02'}),
        ):
            found = [r for r in rows if r.get('module') == module]
            self.assertEqual({r['id'] for r in found}, expected)
            self.assertTrue(all(r['severity'] == 'blocking' for r in found))
        route = weather.KIND + '/' + weather.KIND
        self.assertEqual(registry.SCENE_SOURCE_EMITTERS[route],
                         (weather.WORKER, ('SCWW-01', 'SCWW-02')))

    def test_unapproved_weather_stays_held_and_wrong_kind_fails(self):
        art = dict(kind=weather.KIND, draft=True, version=1, sha256='a'*64, fp='b'*64)
        ctx = SimpleNamespace(id='item', m=SimpleNamespace(d={'artifacts': {'item': art}}))
        with patch.object(weather.MA, 'active', side_effect=weather.MA.Refused('no scope')):
            hold, = weather.gate(ctx)
            self.assertEqual((hold['rule'], hold['verdict']), ('SCWW-02', 'NEEDS REVIEW'))
            art['kind'] = 'motion'
            fail, = weather.gate(ctx)
            self.assertEqual((fail['rule'], fail['verdict']), ('SCWW-01', 'FAIL'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
