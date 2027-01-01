"""Scene visual declarations only. No worker, image, sound or codec execution."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import chapter_visual_requests as V, department_graph as DG, role_output as RO


class Fixture:
    """Only inert source declarations and real DG requests, no evidence grants."""
    def __init__(self):
        self.project = dict(name='visual request fixture', fps=[24, 48, 60], stages=[])
        self.requests = []
        self.scope = self.source('chapter', DG.RUN.CHAPTER_GLOBAL_SOURCE_MODE)

    def source(self, i, kind):
        self.project['stages'].append(dict(id=i, department='world', needs=[],
            run=['{py}', 'plan/schema.py'], makes=[dict(id=i, kind=kind, path=i+'.json')]))
        return i

    def scene(self, scene):
        local = dict(scene=scene, prop_count=0)
        kinds = dict(plan='plan-2', stage='stage', motion='motion', camera='camera',
            shot_plan='shot-plan', sound_plan='sound-plan', prop_proof='prop-continuity-production',
            state_join='approved-native-state-join', source_performance='source-performance-requirements',
            source_reaction='source-reaction-scope')
        for key, kind in kinds.items():
            local[key] = self.source(scene+'-'+key, kind)
        for key, kind in dict(rigs='skeleton', articulations='articulation', packs='asset-pack').items():
            local[key] = [self.source(scene+'-'+key, kind)]
        evidence = {}
        for key in ('painter_model', 'cel_sequence', 'background_observation', 'renderer_executable',
                    'renderer_runtime', 'face_hand_coverage'):
            evidence[key] = self.source(scene+'-'+key, V.EVIDENCE_ROLES[key])
        for key, kind in V.MANY_ROLES.items():
            count = 6 if key == 'preview_accepts' else 1
            evidence[key] = [self.source(scene+'-'+key+'-'+str(n), kind) for n in range(count)]
        return local, evidence

    def add(self, scene, suffix, mode, ids, guards=(), params=None):
        i = 'new-'+scene+'-'+suffix
        params = dict(params or {}, output_id=i)
        _, _, outputs = DG.declaration(mode, i, params)
        if [o['id'] for o in outputs] != [i]:
            raise ValueError('unexpected worker output identity')
        self.requests.append(dict(id=i, mode=mode, needs=[*ids, *guards], inputs=ids, params=params))
        return i

    def declare(self, local, evidence):
        return V.extend_local_requests(self.add, local['scene'], self.scope, local, evidence)

    def graph(self):
        with tempfile.TemporaryDirectory() as home:
            return DG.extend(self.project, self.requests, Path(home).resolve())


def current(scene):
    return {k: scene+'-current-'+k for k in
            ('native_obligation_intent', 'rendered', 'video_24', 'video_48', 'video_60')}


class Tests(unittest.TestCase):
    def test_job_receipt_binds_exact_declared_identity(self):
        from finish import production_cel_worker as worker
        from studio import receipt_binding as receipts
        for mode in ('jobs', 'returns'):
            i='work'
            path, _, outputs=DG.declaration(mode,i,dict(output_id=i,scoped=True))
            output,=outputs
            digest='a'*64
            row=worker.receipt_output(mode,output,output['kind'],output['path'],digest,1)
            stage=dict(id=i,run=['{py}',path,mode],makes=outputs,inputs=['parent'])
            have=dict(sha256=digest,bytes=5)
            if mode=='returns':
                self.assertEqual(row,receipts.output_of(path,mode,output,row,have))
            else:
                def accepted(r):
                    return receipts.floor(stage,dict(output=r),{output['path']:have},[],[])
                self.assertTrue(accepted(row))
                self.assertFalse(accepted(dict(row,id='foreign')))
                self.assertFalse(accepted(dict(row,sha256='b'*64)))

    def test_actual_loader_accepts_whole_input_shots_and_guarded_picture(self):
        import json
        f=Fixture()
        ids={k:f.source(k,k) for k in ('plan-2','stage','motion','camera','audio-intent','skeleton','articulation')}
        sh=f.add('local','shot','shot-plan',[ids[k] for k in ('plan-2','stage','motion','audio-intent')],params={'scoped':True})
        xs=f.add('local','exposure',V.NP.MODES[0],[ids['plan-2'],ids['motion'],sh],params={'scoped':True})
        f.add('local','picture',V.NP.MODES[1],[ids['motion'],ids['camera'],xs,ids['skeleton']],[ids['articulation']],params={'scoped':True})
        # Exclude the unused placeholder chapter source from this isolated graph.
        f.project['stages'].pop(0)
        project=f.graph()['project']
        with tempfile.TemporaryDirectory() as t:
            home=Path(t).resolve()
            p=home/'project.json'
            p.write_text(json.dumps(project))
            self.assertEqual(DG.RUN.load(p,home/'out')[0],project)
            project['stages'][-1]['guard_inputs']=[]
            p.write_text(json.dumps(project))
            self.assertRaises(DG.RUN.Invalid,DG.RUN.load,p,home/'out')

    def test_scoped_local_graph_and_guards(self):
        for names in (['lake'], ['meadow', 'lake']):
            f = Fixture()
            scenes = []
            for name in names:
                local, evidence = f.scene(name)
                d = f.declare(local, evidence)
                self.assertFalse(d['holds'], d['holds'])
                self.assertFalse(d['current_visual'] or d['can_execute'] or d['production_release'])
                scenes.append((local, evidence, d['roles']))
            graph = f.graph()
            self.assertFalse(graph['media_authorized'] or graph['release_authorized'])
            stages = {s['id']: s for s in graph['project']['stages']}
            paths = [o['path'] for s in stages.values() for o in s['makes']]
            self.assertEqual(len(paths), len(set(paths)))
            for local, evidence, roles in scenes:
                for k, i in roles.items():
                    out = stages[i]['makes'][0]
                    self.assertEqual(out['kind'], V.EVIDENCE_ROLES[k])
                    self.assertEqual(out['path'], RO.scoped(i, Path(out['path']).name))
                for k, mode in zip(('xsheet', 'picture'), V.NP.MODES):
                    i = roles[k]
                    self.assertEqual(stages[i]['run'], ['{py}', V.NP.WORKER, '--mode', mode,
                        '--inputs', '{inputs}', '--output', '{stage}', '--output-id', i])
                for k in ('picture', 'guide'):
                    self.assertEqual(stages[roles[k]]['guard_inputs'], local['articulations'])
                self.assertEqual(stages[roles['cel_jobs']]['guard_inputs'], evidence['preview_accepts'])
                self.assertEqual(stages[roles['candidate']]['guard_inputs'], [roles['backend']])
                self.assertIn(f.scope, stages[roles['render_request']]['guard_inputs'])
                self.assertEqual(stages[roles['rendered']]['guard_inputs'], [evidence['face_hand_coverage']])
                for rate in (24, 48, 60):
                    video = stages[roles['video_'+str(rate)]]
                    self.assertEqual(video['makes'][0]['fps'], rate)
                    self.assertEqual(video['inputs'], [roles['candidate'], local['motion'], local['shot_plan']])

    def test_missing_picture_guard_or_wrong_skeleton_is_rejected_by_graph(self):
        for key in ('articulations', 'rigs'):
            f = Fixture()
            local, evidence = f.scene('lake')
            f.declare(local, evidence)
            if key == 'articulations':
                q = next(q for q in f.requests if q['mode'] == V.NP.MODES[1])
                q['needs'].remove(local[key][0])
            else:
                source = next(s for s in f.project['stages'] if s['id'] == local[key][0])
                source['makes'][0]['kind'] = 'data'
            with self.assertRaises(ValueError):
                f.graph()

    def test_incomplete_scene_blocks_current_outputs(self):
        for missing in ('motion', 'articulations', 'sound_plan', 'state_join', 'prop_count',
                        'prop_present', 'preview_accepts', 'background_observation', 'renderer_runtime'):
            f = Fixture()
            local, evidence = f.scene('lake')
            evidence.update(current('lake'))
            if missing == 'prop_present':
                local['prop_count'] = 1
            elif missing == 'preview_accepts':
                evidence[missing].pop()
            elif missing in local:
                local.pop(missing)
            else:
                evidence.pop(missing)
            d = f.declare(local, evidence)
            self.assertTrue(d['holds'], missing)
            self.assertEqual(d['current_visual'], {}, missing)
            if missing == 'preview_accepts':
                self.assertNotIn('cel_jobs', d['roles'])
        for missing in ('empty_plates', 'face_hand_coverage', 'frame_observations'):
            f = Fixture()
            local, evidence = f.scene('lake')
            evidence.pop(missing)
            d = f.declare(local, evidence)
            self.assertTrue(d['holds'], missing)
            self.assertNotIn('rendered', d['roles'])

    def test_aliases_and_unsafe_registered_inputs(self):
        f = Fixture()
        local, evidence = f.scene('lake')
        for change in (dict(background_observation=local['state_join']),
                       dict(cels=['dup', 'dup']), dict(painter_model='src:../model'),
                       dict(renderer_runtime=V.EVIDENCE_ROLES['renderer_runtime']+':../tool')):
            with self.assertRaises(ValueError):
                f.declare(local, dict(evidence, **change))
        evidence['painter_model'] = 'src:models/approved.json'
        for k in ('renderer_executable', 'renderer_runtime'):
            evidence[k] = V.EVIDENCE_ROLES[k]+':approved'
        self.assertFalse(f.declare(local, evidence)['holds'])

    def test_global_canonical_order_and_every_rate(self):
        names = ['meadow', 'lake']
        f = Fixture()
        rows = []
        for name in names:
            local, evidence = f.scene(name)
            evidence.update(current(name))
            local['current_visual'] = f.declare(local, evidence)['current_visual']
            self.assertEqual(local['current_visual'], current(name))
            rows.append(local)
        f.requests.clear()
        for bad in (rows[::-1], rows[:1], [rows[0], rows[0]]):
            with self.assertRaises(ValueError):
                V.extend_global_requests(f.add, f.scope, bad, names)
        for rate in (24, 48, 60):
            bad = copy.deepcopy(rows)
            del bad[1]['current_visual']['video_'+str(rate)]
            self.assertTrue(V.extend_global_requests(f.add, f.scope, bad, names)['holds'])
        self.assertFalse(f.requests)
        g = V.extend_global_requests(f.add, f.scope, rows, names)
        self.assertTrue(g['holds'])
        self.assertFalse(g['can_execute'] or g['production_release'])
        self.assertEqual(len(f.requests), 10)
        admission = g['roles']['visual_admission']
        self.assertEqual(f.requests[0]['inputs'][0], f.scope)
        by = {q['id']: q for q in f.requests}
        for rate in (24, 48, 60):
            roles = g['roles']['rates'][str(rate)]
            videos = [r['current_visual']['video_'+str(rate)] for r in rows]
            self.assertEqual(by[roles['clip']]['inputs'], [admission, *videos])
            self.assertEqual(by[roles['master']]['inputs'], [admission, roles['clip']])
            self.assertEqual(by[roles['review']]['inputs'], [admission, roles['clip'], roles['master']])
            for i in roles.values():
                self.assertEqual(by[i]['params']['fps'], rate)


if __name__ == '__main__':
    unittest.main(verbosity=2)
