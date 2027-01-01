"""Temporary text and JSON only. No grants, signatures, worker runs or media."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from assets import original_authoring as OA, original_design_intent_worker as A
from motion import worker as W
from plan import planner
from regress import character_setup as F, typed_stage_requests as T
from studio import department_graph as DG, receipt_binding as RB, run as RUN

HASH = 'a'*64


def record(i, kind, value):
    raw = value if isinstance(value, bytes) else W.canon(value)
    return dict(id=i, kind=kind, version=1, fingerprint='c'*64, sha256=W.sha(raw)), raw


def records(home):
    spec, _ = F.fixture(home, F.B)
    source = record('source', 'data', Path(spec['source']['ref']['path']).read_bytes())
    pair = spec['reader_pair']
    text = source[1].decode()
    reading = F.RD.compare(text, [Path(pair[k]['path']).read_bytes() for k in ('first','second')],
                           F.load(pair['register']), review=F.load(spec['reading_review']))['reading']
    plan = record('plan', 'plan-2', planner.make(F.story.text_source(text, 'typed story'),
                  reading=reading, delivery_rates=(24,48,60)))
    choices = record('choices', 'data', F.load(spec['factory']['typed_scene_design_choices']))
    # Only the fields consumed by pure replay. This cannot pass the live source gate.
    context = record('context', A.OS.KIND, dict(format=A.OS.FORMAT,
        authority='ORIGINAL_TYPED_TEXT_SOURCE_ONLY', source=source[0], plan=plan[0],
        permission_sha256=HASH, art_approved=False, source_artwork=False,
        production_release=False, provider_authorized=False))
    return [context, source, plan, choices]


class Tests(unittest.TestCase):
    def test_exact_unsigned_choices(self):
        rows = records(F.Tests.home(self))
        result = A.compile_choices(rows, HASH)
        self.assertEqual(result, dict(format=OA.FORMAT, source_record=rows[0][0],
            source=rows[1][0], plan=rows[2][0], subjects=json.loads(rows[3][1])['subjects']))
        for n, change in (
            (0, lambda d: d['plan'].update(version=True)),
            (0, lambda d: d['source'].update(sha256=HASH)),
            (0, lambda d: d.update(provider_authorized=True)),
            (0, lambda d: d.update(permission_sha256='b'*64)),
            (3, lambda d: d.update(source_sha256=HASH)),
            (3, lambda d: d.update(owner_approved=True)),
            (3, lambda d: d['subjects'].pop()),
            (3, lambda d: d['subjects'][0]['metric'].update(height_m=0)),
            (3, lambda d: d['subjects'][0]['palette'].update(ink=[0,0,256])),
            (3, lambda d: d['subjects'][0].update(canonical_entity='foreign')),
        ):
            bad = list(rows)
            pin, raw = rows[n]
            doc = json.loads(raw)
            change(doc)
            bad[n] = record(pin['id'], pin['kind'], doc)
            with self.assertRaises(ValueError):
                A.compile_choices(bad, HASH)
        for i, (pin, raw) in enumerate(rows):
            bad = list(rows)
            bad[i] = pin, raw + b' '
            with self.assertRaises(ValueError):
                A.compile_choices(bad, HASH)

    def test_metadata_front_and_receipt(self):
        home, p, scope = T.Tests.prepare(self, F.B)
        prepared = T.Tests.compose(self, home, p, scope, 2)
        request, = [r['proposal'] for r in prepared['remaining'] if r['role'] == A.MODE]
        self.assertEqual(request['mode'], A.MODE)
        self.assertEqual(request['inputs'], ['auto-character-source-context','src:source.txt',
                                             'auto-plan','src:choices.json'])
        for change in ('swapped','auxiliary','missing'):
            bad = deepcopy(request)
            if change == 'swapped':
                for k in ('needs','inputs'):
                    bad[k][1], bad[k][3] = bad[k][3], bad[k][1]
            elif change == 'auxiliary':
                bad['needs'][0] = bad['inputs'][0] = F.SI.MODE
            else:
                bad['inputs'].pop()
            with self.assertRaises(ValueError, msg=change):
                DG.extend(prepared['project'], [bad], home)
        doc = T.Tests.compose(self, home, prepared['project'], prepared['scope'], 1)
        sid, = doc['scope']['bindings'][A.MODE]
        st = T.R.stage(doc['project'], sid)
        self.assertEqual(st['run'], ['{py}', A.WORKER, A.MODE])
        self.assertEqual(st['inputs'], request['inputs'])
        self.assertFalse(st['guard_inputs'] or RUN.media_stage(st))
        self.assertEqual(st['makes'], [A.declaration(sid)])
        self.assertNotIn('design-work-orders', doc['scope']['bindings'])
        o, = st['makes']
        pins = [dict(id=i, kind=k, version=1, fp='b'*64, sha256=HASH)
                for i,k in zip(st['inputs'], A.KINDS)]
        files = {o['path']:dict(sha256=HASH, bytes=1)}
        w = dict(format=A.RULES, mode=A.MODE, output=dict(o,sha256=HASH), selected=deepcopy(pins),
                 guards=[], provider_authorized=False, art_approved=False, owner_approved=False,
                 production_release=False)
        self.assertTrue(RB.matches(st,w,files,pins,[]))
        self.assertFalse(RB.matches(st,dict(w,owner_approved=True),files,pins,[]))
        w['selected'][-1]['fp'] = 'd'*64
        self.assertFalse(RB.matches(st,w,files,pins,[]))


if __name__ == '__main__':
    unittest.main(verbosity=2)
