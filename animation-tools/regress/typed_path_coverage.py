"""One unsigned replay, including its explicitly simulated continuation.

Count named roles selected by the scene and publication joins. These are
not production-contract bindings, approvals or evidence that any worker ran.
Keep the rest of the graph visible without inferring roles from worker names.
"""
from collections import defaultdict
from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio'), str(ROOT/'regress'), str(ROOT/'character')]
from regress import typed_resume_scope as T, typed_scene_record_link as L
from regress import typed_path_reviews as reviews
from studio import typed_review_handoff as H

PC, SC, FR, M = T.PC, L.R.CSCO, L.F.FR, L.F.M
SUMMARY = []
STANDINS = (
    'unsigned story, readings, design choices and external inputs',
    'test actor, component, provider and tool references, pose and layout history',
    'synthetic pins and packets, wind, continuity and state review inputs',
    'guide sample, preview inputs and inert painter model',
    'one absent part, transparent-only jobs and symbolic decoded hashes',
    'inert plates and catalog, candidate backend and visibility references',
    'empty acquisition regions and symbolic frame evidence',
    'test-only canvas, frame and PCM hashes, numeric streams, state and cue rows',
    'unsigned observation examples, no reviewer assignment or gate decision',
)


def slots(local, visual, bound):
    """Each obligation appears once. Shared masters are not counted per rate."""
    need = PC.need
    rates = list(FR.RATES)
    need(rates == [24, 48, 60] and set(bound['rates']) == set(rates)
         and set(local['clips']) == set(visual['rates']) == set(map(str, rates)),
         'missing or extra delivery rate')
    need(set(local) == {*SC.TYPED_PROP, *SC.MANY, 'scene', 'clips', 'scene_completion'}
         and set(bound['common_roles']) == set(FR.COMMON)
         and set(visual) == {'rates', 'visual_admission'}
         and visual['visual_admission'] == bound['common_roles']['visual_admission'],
         'missing or foreign scene or common role')
    for name, kind in SC.TYPED_PROP.items():
        yield 'local.' + name, kind, None, [local[name]]
    for name, kind in SC.MANY.items():
        yield 'local.' + name, kind, None, local[name]
    yield 'local.scene_completion', SC.KIND, None, [local['scene_completion']]
    for name in FR.COMMON:
        yield 'global.' + name, M.BASE[name], None, [bound['common_roles'][name]]
    final = dict(admission=M.ADMISSION, mixed_output=M.OUTPUT, decoded=M.DECODED,
                 review=L.F.F.REVIEW)
    for r in rates:
        v, f = visual['rates'][str(r)], bound['rates'][r]
        need(set(v) == set(FR.VISUAL) and set(f) == set(final), 'missing or foreign rate role')
        yield f'local.clip@{r}', L.V.VV.MODE, r, [local['clips'][str(r)]]
        for name in FR.VISUAL:
            yield f'visual.{name}@{r}', M.BASE['visual_' + name], r, [v[name]]
        for name, kind in final.items():
            yield f'final.{name}@{r}', kind, r, [f[name]]
    yield 'final.complete', L.F.F.COMPLETE, None, [bound['complete']]


def inventory(graph, local, visual, bound):
    by, out, _, _, selected, _ = graph
    owners = {o['id']: (s, o) for s, group in out.items() for o in group}
    PC.need(len(owners) == sum(map(len, out.values())), 'aliased output')
    claims, used = {}, set()
    for name, kind, rate, ids in slots(local, visual, bound):
        PC.need(name not in claims and type(ids) is list and ids, 'missing or repeated role')
        claims[name] = []
        for i in ids:
            PC.need(i in owners, 'missing declared output')
            sid, artifact = owners[i]
            PC.need(sid not in used, 'aliased role producer')
            PC.need(artifact['kind'] == kind and (rate is None or artifact.get('fps') == rate)
                    and 'run' in by[sid] and not by[sid].get('diagnostic'), 'wrong role declaration')
            used.add(sid)
            claims[name].append(sid)
    record, = claims['local.scene_completion']
    PC.need(list(selected[record]) == [local[k] for k in SC.ROLES] +
            [i for k in SC.MANY for i in local[k]], 'changed scene role roster')
    return claims, used


class Tests(unittest.TestCase):
    def test_one_scene_unsigned_join_roles(self):
        # Observe the existing replay once. No replacement of validators,
        # technical witnesses or any production-side function.
        boundaries = []
        original = T.fixture
        def capture(test):
            result = original(test)
            home, project, scope = result[:3]
            docs = L.G.TP._documents(project, home, L.graph(project, home), scope)
            boundaries.append((home, [PC.digest(s) for s in project['stages']], docs))
            return result
        with patch.object(T, 'fixture', capture):
            h, scene, row, local, sound = L.fixture(self)
        (home, prefix, documents), = boundaries
        self.assertEqual(home, h)
        self.assertEqual(prefix, [PC.digest(s) for s in scene['stages'][:len(prefix)]])
        self.assertFalse(sound['production_release'] or sound['can_execute'])
        proposals, visual = L.G.orders_for(L.graph(scene, h), row, local)
        doc = L.DG.extend(scene, proposals, h)['project']
        film, requests, ordered, bound, existing = L.F.batch(
            doc, h, L.graph(doc, h), row, local, sound, visual)
        self.assertEqual((len(proposals), len(requests), existing), (10, 13, []))
        self.assertEqual(list(ordered), [24, 48, 60])
        self.assertEqual(bound, L.F.PUB.declaration_scope(film))
        self.assertFalse(bound['production_release'])
        self.assertTrue(bound['owner_release_required'])
        graph = L.graph(film, h)
        by, out = graph[:2]
        claims, used = inventory(graph, local, visual, bound)
        self.assertEqual(len(claims), len(SC.TYPED_PROP) + len(SC.MANY) + 1 +
                         len(FR.COMMON) + 8 * len(FR.RATES) + 1)
        ids = [s['id'] for s in film['stages']]
        self.assertEqual(ids[len(scene['stages']):], [q['id'] for q in proposals + requests])
        pending = []
        packets = reviews.questions(self, graph, documents, row, local, sound, visual, ordered, bound)
        units = {}
        for rate in FR.RATES:
            for label in ('visual', 'final'):
                sid, = claims[f'{label}.review@{rate}']
                q, = [q for q in proposals + requests if q['id'] == sid]
                partial = dict(film, stages=film['stages'][:ids.index(sid)+1])
                hold = H.stage(None, partial, h, q)
                self.assertEqual((hold['stage'], hold['rate']), (sid, rate))
                self.assertFalse(hold['approved'] or hold['release'] or hold['provider_authorized'])
                units[sid] = reviews.check(self, h, partial, q, packets[sid])
                pending.append(sid)
        self.assertEqual(len(set(pending)), 6)
        self.assertEqual(set(units), set(packets))
        self.assertTrue(all(units.values()))

        # Preserve every other stage, including inert inputs and declarations
        # upstream of the joins. A repeated worker is not a new role.
        supplied, inert, blanks, other = [], [], [], defaultdict(list)
        for sid in ids:
            st = by[sid]
            if sid in used:
                continue
            if 'files' in st:
                supplied.append(sid)
            elif st['run'] == ['{py}', 'studio/project_factory.py', 'fixture']:
                inert.append(sid)
            elif any(o['kind'] == L.B.P.CEL_KIND for o in out[sid]):
                self.assertEqual(L.R.RUN.coordinator_mode(st), L.B.R.CD.TRANSPARENT)
                blanks.append(sid)
            else:
                other[st['department'] + '/' + ','.join(o['kind'] for o in out[sid])].append(sid)
        plates = [i for i in inert if i.startswith('inert-plate-')]
        self.assertTrue(plates)
        self.assertCountEqual(inert, [*plates, 'inert-catalog'])
        self.assertEqual(len(blanks), len(plates))
        self.assertCountEqual(ids, [*used, *supplied, *inert, *blanks,
                                    *(s for group in other.values() for s in group)])
        with self.assertRaisesRegex(ValueError, 'missing or foreign scene'):
            inventory(graph, {k:v for k,v in local.items() if k != 'camera'}, visual, bound)
        with self.assertRaisesRegex(ValueError, 'aliased role producer'):
            inventory(graph, dict(local, camera=local['motion']), visual, bound)
        with self.assertRaisesRegex(ValueError, 'missing or foreign rate'):
            bad = dict(bound['rates'][48])
            del bad['decoded']
            inventory(graph, local, visual, dict(bound, rates={**bound['rates'], 48:bad}))
        with self.assertRaisesRegex(ValueError, 'aliased role producer'):
            bad = dict(bound['rates'][48], review=bound['rates'][24]['review'])
            inventory(graph, local, visual, dict(bound, rates={**bound['rates'], 48:bad}))

        prior = set(ids[:len(prefix)])
        old = sum(set(stages) <= prior for stages in claims.values())
        print(json.dumps(dict(unsigned=True, standins=STANDINS, supplied=supplied,
            inert=inert, transparent=blanks, other_declarations=other, named_join_roles=claims,
            local_plan_prefix=ids[:len(prefix)], pending_reviews=pending,
            test_only_review_units=units), sort_keys=True))
        SUMMARY.append(f'Unsigned join roles only: {len(claims)} total, {old} already present, '
                       f'{len(claims)-old} added or extended in simulated continuation, 6 review holds')
        SUMMARY.append(f'Test-only inputs: {len(supplied)} supplied stages, {len(plates)} inert plates, '
                       f'1 inert catalog, {len(blanks)} transparent jobs, simulated pins and empty regions')
        SUMMARY.append(f'{sum(units.values())} test-only visual and playback questions at six unsigned '
                       'review stops. The public command refused each unapproved request.')
        SUMMARY.append('Declarations at 24, 48 and 60 fps only. No production credit, execution, approval or release.')


if __name__ == '__main__':
    result = unittest.main(verbosity=2, exit=False).result
    if result.wasSuccessful():
        for line in SUMMARY:
            print(line)
    sys.exit(0 if result.wasSuccessful() else 1)
