"""Static whole-source chapter and typed publication tests. No worker execution."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import (chapter_final_requests as FR, chapter_pipeline_requests as CP,
                    scene_global_publication as PUB, department_graph as DG,
                    policy as PL, production_contract as PC, run as RUN)
from film import scene_global_mux as M, scene_global_final_review as F


def fixture(n, chapter=True):
    """Inert local placeholders. Global producers have real worker declarations."""
    stages = []
    def source(i):
        stages.append(dict(id=i, department='planning', run=['{py}', 'plan/schema.py'],
                           makes=[dict(id=i, kind='data', path=i + '.json')]))
        return i
    def put(i, mode, ids, fps=None):
        params = dict(output_id=i)
        if fps is not None:
            params['fps'] = fps
        worker, department, makes = DG.declaration(mode, i, params)
        stages.append(dict(id=i, department=department, run=['{py}', worker, mode],
                           makes=makes, needs=list(ids), inputs=list(ids)))
        return i
    seeds = [source('data-' + str(i)) for i in range(9 * n)]
    scope = put('scope', FR.CG.MODE, seeds[:2*n+1]) if chapter else source('scope')
    state = put('state', M.CHAPTER_STATE if chapter else M.STATE, [scope, *seeds[:n]])
    visual = put('visual', M.V_ADMISSION, [scope, *seeds])
    audio = put('audio', M.A.MODE, [scope, *seeds[:2*n+1]])
    pcm = put('pcm', M.AM.PCM, [audio, *seeds[:n]])
    sound = put('sound', M.AM.MASTER, [audio, pcm])
    roles = dict(source_scope=scope, state_admission=state, visual_admission=visual,
                 audio_admission=audio, audio_pcm=pcm, audio_master=sound, rates={})
    for rate in FR.RATES:
        k = str(rate)
        clip = put('clip-' + k, M.V_CLIP, [visual, *seeds[:n]], rate)
        master = put('master-' + k, M.V_MASTER, [visual, clip], rate)
        review = put('review-' + k, M.V_REVIEW, [visual, clip, master], rate)
        roles['rates'][k] = dict(clip=clip, master=master, review=review)
    return dict(name='whole-source', fps=list(FR.RATES), stages=stages), roles


def plan(project, roles, home):
    by, out, _, _, selected, guards = PC.project_structure(project, PL.POLICY, ROOT, home)
    owners = {o['id']: (sid, o) for sid, outputs in out.items() for o in outputs}
    reuse = CP._reuse_lookup(project, home, ROOT, selected, guards)
    requests = []
    def add(scope, suffix, mode, ids, params=None):
        sid = scope + '-' + suffix
        params = dict(params or {}, output_id=sid)
        worker, _, outputs = DG.declaration(mode, sid, params)
        deps = [owners[i][0] for i in ids]
        q = dict(id=sid, mode=mode, inputs=ids, needs=deps, params=params)
        existing = reuse(q, worker, outputs[0], [])
        if existing is not None:
            return existing['makes'][0]['id']
        requests.append(q)
        owners[sid] = (sid, outputs[0])
        return sid
    result = FR.extend_global_requests(add, roles, by, owners, requests)
    return result, requests


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()

    def test_actual_graph_all_rates_resume_and_publication_hold(self):
        for n in (1, 2):
            project, roles = fixture(n)
            result, jobs = plan(project, roles, self.home)
            self.assertFalse(result['can_execute'] or result['production_release'])
            self.assertTrue(result['holds'] and result['owner_release_required'])
            self.assertEqual([q['mode'] for q in jobs], [*M.MODES, F.REVIEW]*3 + [F.COMPLETE])
            complete = result['roles']['final_complete']
            rows = result['roles']['final_rates']
            self.assertEqual(jobs[-1]['inputs'], [rows[str(r)]['review'] for r in FR.RATES])
            for index, rate in enumerate((24, 48, 60)):
                row = roles['rates'][str(rate)]
                base = [roles['visual_admission'], row['master'], row['clip'], row['review'],
                        roles['state_admission'], roles['audio_admission'], roles['audio_master'], roles['audio_pcm']]
                a, o, d, r = jobs[index*4:index*4+4]
                self.assertTrue(all(x['params']['fps'] == rate for x in (a, o, d, r)))
                self.assertEqual(a['inputs'], base)
                self.assertEqual(o['inputs'], [*base, a['id']])
                self.assertEqual(d['inputs'], [*base, a['id'], o['id']])
                self.assertEqual(r['inputs'], [a['id'], o['id'], d['id']])
            prefix = DG.extend(project, jobs[:6], self.home)['project']
            resumed, remaining = plan(prefix, roles, self.home)
            self.assertEqual((resumed, remaining), (result, jobs[6:]))
            graph = DG.extend(prefix, remaining, self.home)
            self.assertFalse(graph['media_authorized'] or graph['release_authorized'])
            p = graph['project']
            self.assertEqual(plan(p, roles, self.home), (result, []))
            scope = PUB.declaration_scope(p)
            self.assertEqual(scope['complete'], complete)
            self.assertEqual(scope['common_roles'], {k: roles[k] for k in FR.COMMON})
            self.assertEqual(scope['rates'], {int(k): row for k, row in rows.items()})
            self.assertTrue(scope['owner_release_required'])
            self.assertFalse(scope['production_release'])
            self.assertIn('separate current owner', PUB.decision(p))
            self.assertIn('separate current owner', RUN.release_target(p, (complete, 'unpublished'), PL.POLICY)['detail'])
            self.assertEqual(list(self.home.iterdir()), [])

    def test_fill_pending_validated_roles_and_incomplete_hold(self):
        p, roles = fixture(2)
        by, out, *_ = PC.project_structure(p, PL.POLICY, ROOT, self.home)
        owners = {o['id']: (sid, o) for sid, rows in out.items() for o in rows}
        expected, _ = FR.inputs(roles, by, owners, [])
        # The continuation accumulates pending role declarations before DG.extend.
        pending = []
        for i in (roles['audio_master'], roles['rates']['60']['review']):
            st = by.pop(i)
            o = st['makes'][0]
            params = dict(output_id=i)
            if 'fps' in o:
                params['fps'] = o['fps']
            pending.append(dict(id=i, mode=o['kind'], needs=st['needs'], inputs=st['inputs'], params=params))
        self.assertEqual(FR.inputs(roles, by, owners, pending), (expected, []))
        pending[1]['params']['fps'] = 24
        with self.assertRaises(ValueError):
            FR.inputs(roles, by, owners, pending)
        for key in ('source_scope', *FR.COMMON, 'rates'):
            partial = copy.deepcopy(roles)
            del partial[key]
            held, jobs = plan(p, partial, self.home)
            self.assertTrue(held['holds'])
            self.assertFalse(jobs or held['roles'])
        for rate in FR.RATES:
            for key in FR.VISUAL:
                partial = copy.deepcopy(roles)
                del partial['rates'][str(rate)][key]
                held, jobs = plan(p, partial, self.home)
                self.assertFalse(jobs or held['roles'])
                self.assertIn(str(rate), held['holds'][0])

    def test_producer_rate_source_and_selected_parents_are_exact(self):
        p, roles = fixture(2)
        _, jobs = plan(p, roles, self.home)
        for cause in ('scope', 'wrong-rate', 'other-clip', 'other-sound', 'draft', 'wrong-state'):
            bad = copy.deepcopy(p)
            by = {st['id']: st for st in bad['stages']}
            if cause == 'scope':
                by['audio']['inputs'][0] = 'data-15'
            elif cause == 'wrong-rate':
                by['master-48']['makes'] = DG.declaration(M.V_MASTER, 'master-48',
                                                         dict(output_id='master-48', fps=24))[2]
            elif cause == 'other-clip':
                by['review-48']['inputs'][1] = 'clip-60'
            elif cause == 'other-sound':
                by['sound']['inputs'][1] = 'data-0'
            elif cause == 'draft':
                by['state']['diagnostic'] = True
            else:
                by['state'] = next(st for st in fixture(2, False)[0]['stages'] if st['id'] == 'state')
                bad['stages'] = list(by.values())
            for st in by.values():
                if 'inputs' in st:
                    st['needs'] = list(st['inputs'])
            with self.subTest(cause=cause), self.assertRaises(ValueError):
                plan(bad, roles, self.home)
            complete = DG.extend(p, jobs, self.home)['project']
            complete['stages'][:len(bad['stages'])] = bad['stages']
            with self.subTest(cause=cause), self.assertRaises(ValueError):
                PUB.declaration_scope(complete)

    def test_typed_route_stays_separate_and_incomplete_graph_never_publishes(self):
        chapter, roles = fixture(1)
        _, jobs = plan(chapter, roles, self.home)
        typed, typed_roles = fixture(1, False)
        with self.assertRaises(ValueError):
            plan(typed, typed_roles, self.home)
        # The deliberately incomplete typed skeleton has no original metric
        # ancestry. The full graph must reject it even before playback.
        with self.assertRaisesRegex(ValueError, 'exact original current metric'):
            DG.extend(typed, jobs, self.home)
        from regress.scene_global_mux_graph import build
        original = build(self.home, 1, single=True)
        reviews = []
        for r in FR.RATES:
            ids = [f'mux-{suffix}-{r}' for suffix in ('admission','output','decoded')]
            sid = 'playback-'+str(r)
            reviews.append(dict(id=sid, mode=F.REVIEW, needs=ids, inputs=ids,
                                params=dict(output_id=sid, fps=r)))
        ids = [q['id'] for q in reviews]
        reviews.append(dict(id='playback-complete', mode=F.COMPLETE, needs=ids, inputs=ids,
                            params=dict(output_id='playback-complete')))
        for base, requests in ((original, reviews), (chapter, jobs)):
            p = DG.extend(base, requests, self.home)['project']
            self.assertEqual(set(PUB.declaration_scope(p)['rates']), {24, 48, 60})
            self.assertIn('separate current owner', PUB.decision(p))
            p['stages'].pop()
            self.assertIn('COMPLETE', PUB.decision(p))
        for kind in (M.CHAPTER_STATE, FR.CG.KIND):
            project = dict(stages=[dict(makes=[dict(kind=kind)])])
            self.assertTrue(PUB.graph_required(project))
            m = SimpleNamespace(d=dict(artifacts={'scope': dict(kind=kind)}))
            self.assertIn('generic promotion forbidden', PUB.manifest_decision(m, 'unused'))

    def test_actual_publication_requires_private_scope_before_metadata(self):
        from studio import media_authority as MA
        with self.assertRaises(MA.Refused):
            PUB.current_scope(None, None, None, PL.POLICY)


if __name__ == '__main__':
    unittest.main(verbosity=2)
