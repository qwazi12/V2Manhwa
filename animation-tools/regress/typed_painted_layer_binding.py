"""Replay only inert painted-layer metadata, without a manifest or media.

These checks target the consumer's comparison. They do not provide live
witnesses, signatures or authority to accept a drawing.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio'), str(ROOT/'regress')]
from regress import typed_painted_layers as F

T, P = F.T, F.P


def data(group='quantified'):
    # Like gateset.witness_rows, restore independent JSON records, avoiding
    # shared mutable scope objects in the in-memory example.
    return json.loads(json.dumps(F.fixture(group)))


def with_bounds(group, bbox):
    job, cel, rows, decision = data(group)
    visual = [r for r in rows if r['rule'] == 'CELV-02']
    measure = dict(visual[0]['visual_scope']['decoded'], bbox=bbox)
    # Recompute *every* unit and answer. An old scope hash must not be the
    # reason an impossible measured bounding box gets rejected.
    for row, item in zip(visual, P.CVR.unit_scope(job, cel, measure), strict=True):
        row.update(visual_scope=item['exact'], visual_scope_sha256=item['scope_sha256'],
                   review_scope_sha256=item['scope_sha256'])
    decision['evidence'] = F.observations(rows)
    return job, cel, rows, decision


class Tests(unittest.TestCase):
    def test_inert_review_scope_survives_json_round_trip(self):
        for group, bbox in (('quantified', [2, 2, 10, 10]), ('unresolved', [0, 0, 4, 3]),
                            ('occluded', None)):
            with self.subTest(group=group):
                self.assertEqual(T._reviewed_digest(*with_bounds(group, bbox)),
                                 P.digest('inert decoded identity'))

    def test_wrong_finding_identity_or_native_clock(self):
        for rule in ('CELV-01', 'CELV-02', 'CELV-04', 'CELV-07'):
            for field, value in (('unit', 'other-unit'), ('checker', 'other.py'),
                                 ('checker_version', 'old'), ('version', True),
                                 ('frames', [False, True])):
                job, cel, rows, decision = data()
                row = next(r for r in rows if r['rule'] == rule)
                target = row if field in ('unit', 'frames') else row['evidence']
                target[field] = value
                with self.subTest(rule=rule, field=field), self.assertRaises(ValueError):
                    T._reviewed_digest(job, cel, rows, decision)

    def test_recomputed_answers_cannot_change_decoded_bounds(self):
        # The example has 12 visible pixels on a 16 by 16 canvas, or none
        # in the occluded case. Width and height are exclusive at the end.
        for group, box in (('quantified', None), ('occluded', [0, 0, 1, 1]),
                           ('quantified', [0, 0, 3, 3]), ('quantified', [0, 0, 17, 16]),
                           ('quantified', [-1, 0, 5, 4]), ('quantified', [0, 0, 4.0, 3])):
            inputs = with_bounds(group, box)
            with self.subTest(group=group, box=box), self.assertRaises(ValueError):
                T._reviewed_digest(*inputs)


if __name__ == '__main__':
    unittest.main(verbosity=2)
