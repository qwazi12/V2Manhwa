"""Ordinary graph declarations only. No workers, media reads, writes or signatures."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import chapter_state_requests as state
from studio import (chapter_sound_requests as S, chapter_global_source_scope as CG,
                    department_graph as DG, production_contract as PC, policy as PL, run as RUN)


class Fixture:
    """Inert upstream declarations. All downstream requests go through real DG."""
    def __init__(self, home, n, spoken=False):
        self.home, self.spoken = home, spoken
        project, self.requests, self.holds, lanes, role, _ = state.fixture(n, props=False)
        self.project = project
        self.scenes = list(lanes)
        # Replace the state fixture's plan stubs with ordinary chapter plans.
        plan_ids = {z['plan'] for z, *_ in lanes.values()}
        stages = project['stages'] = [x for x in project['stages'] if x['id'] not in plan_ids]
        def given(label, kind):
            st = dict(id=label, department='intake', kind=kind, files=[str(home / (label + '.json'))])
            stages.append(st)
            return RUN.stage_artifact_ids(st, home)[0]
        def seed(i, mode, ids):
            worker, dept, outputs = DG.declaration(mode, i, dict(output_id=i))
            owners = {j: st['id'] for st in stages for j in RUN.stage_artifact_ids(st, home)}
            stages.append(dict(id=i, department=dept, needs=[owners[j] for j in ids], inputs=ids,
                               run=['{py}', worker, mode], makes=outputs))
            return i
        self.intent = given('intent', 'audio-intent')
        work = seed('work', S.N.C.WORK, ['normalized'])
        self.voice = self.narrator = None
        if spoken:
            self.voice = given('original', S.N.AUDIO)
            meta = given('metadata', S.N.R.SOURCE)
            req = seed('timing', S.N.REQUEST, [work, self.intent, meta])
            self.narrator = seed('reviewed', S.N.NARRATOR, [req, self.voice])
        timing = [self.narrator] if spoken else []
        metric = seed('metric', CG.M.MODE, [work, 'normalized', 'reading', *timing])
        for scene, (z, *_) in lanes.items():
            z['runtime_plan'] = seed(scene + '-runtime', CG.RT.PLAN, [metric])
        self.index(project)
        self.rows = []
        for scene, (z, rigs, arts, evidence, terminal) in lanes.items():
            z['plan'] = self.add(scene, 'plan', CG.OP.PLAN, [z['runtime_plan']])
            z.update(rigs=rigs, articulations=arts)
            row = state.Q.continue_state(self.add, z, scene, 'normalized', 'reading', rigs, arts,
                                         evidence, terminal, lambda *v: self.holds.append(v), role, prop_count=0)
            self.rows.append(row)
        scope_ids = [i for z in self.rows for i in (z['runtime_plan'], z['plan'])]
        self.scope = self.add('global', 'scope', CG.MODE, [metric, *scope_ids])
        for z in self.rows:
            scene = z['scene']
            z['audio_intent'] = self.add(scene, 'audio-intent', S.LA.CHAPTER_KIND,
                                         [self.scope, z['plan'], self.intent, *timing])
            z['shot_plan'] = self.add(scene, 'shots', 'shot-plan',
                                      [z['plan'], z['stage'], z['motion'], z['audio_intent']], params=dict(scoped=True))

    def index(self, project):
        self.by, self.out, _, _, self.selected, self.guards = PC.project_structure(project, PL.POLICY, ROOT, self.home)
        self.owners = {o['id']: (sid, o) for sid, outputs in self.out.items() for o in outputs}

    def add(self, scope, suffix, mode, ids, guards=(), params=None):
        sid = scope + '-' + suffix
        deps = list(dict.fromkeys(self.owners[i][0] for i in [*ids, *guards]))
        if {o['id'] for dep in deps for o in self.out[dep]} != set(ids) | set(guards):
            raise ValueError('missing exact sibling declaration')
        if mode == 'sound-stems':
            return S.register_stems(sid, ids, guards, params, deps, self.project, self.home, ROOT,
                                    self.requests, self.owners, self.out, self.selected, self.guards)
        params = dict(params or {}, output_id=sid)
        _, _, outputs = DG.declaration(mode, sid, params)
        self.out[sid] = outputs
        self.owners[sid] = (sid, outputs[0])
        self.requests.append(dict(id=sid, mode=mode, needs=deps, inputs=ids, params=params))
        return sid

    def local(self, z):
        return S.extend_local_requests(self.add, z['scene'], 'normalized', 'reading', z)

    def whole(self):
        return S.extend_global_requests(self.add, self.scope, self.intent, self.rows,
                                        expected_scenes=self.scenes, spoken=self.spoken,
                                        narrator=self.narrator, narration_audio=self.voice)

    def graph(self):
        for z in self.rows:
            local = self.local(z)
            self.holds.extend(local['holds'])
            z.update(local['roles'])
        whole = self.whole()
        self.holds.extend(whole['holds'])
        self.global_roles = whole['roles']
        graph = DG.extend(self.project, self.requests, self.home)
        self.project = graph['project']
        self.index(self.project)
        return graph


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()

    def test_scoped_world_stems_and_global_roles(self):
        for n, spoken in ((1, False), (2, True)):
            f = Fixture(self.home, n, spoken)
            graph = f.graph()
            self.assertFalse(f.holds)
            self.assertFalse(graph['media_authorized'] or graph['release_authorized'])
            self.assertFalse(list(self.home.iterdir()))
            self.assertEqual(set(f.global_roles), {'audio_admission', 'audio_pcm', 'audio_master'})
            aid, pcm, master = (f.global_roles[k] for k in ('audio_admission', 'audio_pcm', 'audio_master'))
            self.assertEqual(list(f.selected[master]), [aid, pcm])
            self.assertEqual(RUN.coordinator_mode(f.by[master]), S.MIX.MASTER)
            self.assertEqual(RUN.coordinator_mode(f.by[pcm]), S.MIX.PCM)
            self.assertTrue(S.pcm_guard_shape(f.by[pcm]))
            self.assertTrue(S.pcm_siblings(f.by.values(), list(f.selected[pcm]), f.guards[pcm]))
            self.assertEqual(list(f.selected[pcm]), [aid, *(z['sound_stems'][S.EFFECTS] for z in f.rows),
                                                     *([f.voice] if spoken else [])])
            self.assertEqual(len(f.guards[pcm]), n * (len(S.SC.STEMS) - 1))
            if spoken:
                self.assertIn(f.narrator, f.selected[aid])
                self.assertNotIn(f.voice, f.selected[aid])
            for z in f.rows:
                plan, package, local = z['sound_plan'], z['sound_stems'], z['effects_master']
                sid = f.owners[package[S.EFFECTS]][0]
                self.assertEqual(RUN.articulation_guard_worker(f.by[plan]), 'sound-plan')
                self.assertEqual(RUN.coordinator_mode(f.by[sid]), 'sound-stems')
                self.assertEqual(f.by[sid]['makes'], S.SC.stem_declarations(package, scoped=True))
                self.assertEqual(set(f.guards[plan]), set(z['articulations']))
                self.assertEqual(set(f.guards[sid]), set(z['articulations']))
                self.assertEqual(set(f.selected[plan]), {*(z[k] for k in S.PLAN), *z['rigs']})
                self.assertEqual(set(f.selected[sid]), {*f.selected[plan], plan, 'normalized', 'reading',
                    z['plan'], z['stage'], z['runtime_plan'], z['audio_intent']})
                self.assertEqual(set(f.selected[local]), {*package.values(), plan, z['motion'],
                                                          z['shot_plan'], z['audio_intent']})
                self.assertTrue({z['audio_intent'], local} <= set(f.selected[aid]))
                self.assertFalse({f.narrator, f.voice, f.intent} & set(f.selected[sid]))
                # A second pass reuses the exact complete generation under its original IDs.
                before = len(f.requests)
                self.assertEqual(f.add(z['scene'], 'sound-stems', 'sound-stems', list(f.selected[sid]),
                                       list(f.guards[sid]), dict(scoped=True)), package)
                self.assertEqual(len(f.requests), before)
                self.assertEqual(f.by[plan]['run'], S.sound_plan_command(f.by[plan], f.out))

    def test_no_invented_calm_or_missing_local_evidence(self):
        f = Fixture(self.home, 1)
        z = f.rows[0]
        n = len(f.requests)
        for key in (*S.PLAN, 'runtime_plan', 'plan', 'stage', 'audio_intent', 'rigs', 'articulations'):
            broken = dict(z)
            del broken[key]
            r = f.local(broken)
            self.assertTrue(r['holds'], key)
            self.assertFalse(r['roles'] or r['can_execute'] or r['production_release'])
        with self.assertRaises(ValueError):
            f.local(dict(z, wind_source=z['wind_pin']))
        with self.assertRaises(ValueError):
            f.local(dict(z, rigs=z['articulations']))
        self.assertTrue(f.whole()['holds'])
        self.assertEqual(len(f.requests), n)

    def test_no_partial_repeated_reordered_or_unapproved_voice(self):
        f = Fixture(self.home, 2, spoken=True)
        for z in f.rows:
            z.update(f.local(z)['roles'])
        before = len(f.requests)
        good = f.rows
        for f.rows in (good[:-1], good[::-1], [good[0], good[0]]):
            self.assertTrue(f.whole()['holds'])
        f.rows = good
        voice = f.voice
        f.voice = None
        self.assertTrue(f.whole()['holds'])
        f.voice = voice
        f.spoken = False
        with self.assertRaises(ValueError):
            f.whole()
        f.spoken = True
        f.rows[0]['sound_stems'] = f.rows[1]['sound_stems']
        with self.assertRaises(ValueError):
            f.whole()
        self.assertEqual(len(f.requests), before)

    def test_wrong_stem_guard_scope_and_foreign_plan_refused(self):
        f = Fixture(self.home, 2)
        f.graph()
        pcm = f.global_roles['audio_pcm']
        ids, guards = list(f.selected[pcm]), list(f.guards[pcm])
        wrong = [ids[0], *ids[1:][::-1]]
        other = next(i for i in guards if f.owners[i][1]['kind'] == 'sound-worker-pcm')
        for bad, extra in ((wrong, guards), (ids, guards[:-1]), (ids, [*guards, 'foreign']),
                           ([ids[0], other, ids[2]], [ids[1], *(i for i in guards if i != other)])):
            with self.assertRaises(ValueError):
                S.pcm_siblings(f.by.values(), bad, extra)
        z = f.rows[0]
        st = copy.deepcopy(f.by[z['sound_plan']])
        st['inputs'][0], st['inputs'][1] = st['inputs'][1], st['inputs'][0]
        with self.assertRaises(ValueError):
            S.sound_plan_command(st, f.out)
        sid = f.owners[z['sound_stems'][S.EFFECTS]][0]
        f.by[sid]['makes'][0]['path'] = 'foreign.json'
        with self.assertRaises(ValueError):
            f.add(z['scene'], 'sound-stems', 'sound-stems', list(f.selected[sid]),
                  list(f.guards[sid]), dict(scoped=True))

    def test_receipt_rejects_split_generation_or_foreign_parents(self):
        from studio import scene_runtime_receipts as RR
        f = Fixture(self.home, 2)
        f.graph()
        pcm = f.global_roles['audio_pcm']
        st = f.by[pcm]
        code = ['src:' + S.MIX.WORKER, 'src:studio/scene_runtime_receipts.py']
        def record(i, kind):
            return dict(id=i, kind=kind, version=1, fp='a'*64, sha256='b'*64, draft=False)
        records = {i: record(i, 'code') for i in code}
        for i in st['inputs'] + st['guard_inputs']:
            sid, o = f.owners[i]
            records[i] = dict(record(i, o['kind']), path='.store/' + sid + '/generation/' + o['path'],
                              parents=[dict(id=j) for j in f.selected[sid]],
                              guard_parents=[dict(id=j) for j in f.guards[sid]])
        selected = [RR.pin(records[i]) for i in sorted(st['inputs'])]
        guards = [RR.pin(records[i]) for i in sorted(code + st['guard_inputs'])]
        self.assertTrue(S.pcm_receipt_siblings(selected, guards, records))
        self.assertEqual(RR.inputs_ok(S.MIX.PCM, selected, guards, records, st=st).PCM, S.MIX.PCM)
        i = st['guard_inputs'][0]
        for change in (dict(path=records[i]['path'].replace('/generation/', '/other/')),
                       dict(parents=[]), dict(guard_parents=[]), dict(kind='data')):
            bad = dict(records)
            bad[i] = dict(bad[i], **change)
            with self.assertRaises(ValueError):
                S.pcm_receipt_siblings(selected, guards, bad)
            with self.assertRaises(ValueError):
                RR.inputs_ok(S.MIX.PCM, selected, guards, bad, st=st)


if __name__ == '__main__':
    unittest.main(verbosity=2)
