"""In-memory scene declaration tests. No workers, project files or approvals."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import chapter_scene_completion as SC, chapter_visual_requests as V
from studio import chapter_global_source_scope as CG


class Scene:
    """Names and selected/guard edges only. No registered artifacts."""
    def __init__(self, name):
        self.owners, self.selected, self.guards = {}, {}, {}

        def output(key, kind, **metadata):
            i = name + '-' + key
            self.owners[i] = (i, dict(id=i, kind=kind, **metadata))
            self.selected[i], self.guards[i] = {}, {}
            return i

        z = self.local = dict(scene=name)
        z.update({key: output(key, kind) for key, kind in SC.ROLES.items()})
        for key in ('rigs', 'articulations'):
            z[key] = [output(key + str(n), SC.MANY[key]) for n in range(2)]
        z['preview_accepts'] = []
        self.chapter = output('chapter', CG.KIND)
        self.bind(self.chapter, z['plan'], z['runtime_plan'])
        self.bind(z['plan'], z['runtime_plan'])
        self.bind(z['layout'], z['plan'])
        self.bind(z['stage'], z['plan'], z['layout'])
        self.bind(z['actor_binding'], z['plan'], z['layout'], z['stage'], *z['rigs'], *z['articulations'])
        self.bind(z['motion'], z['plan'], z['layout'], z['stage'], z['actor_binding'], *z['rigs'], *z['articulations'])
        self.bind(z['camera'], z['plan'], z['stage'], z['motion'], z['actor_binding'], *z['rigs'])
        self.bind(z['state_join'], z['plan'], z['stage'], z['motion'], z['camera'], *z['rigs'])
        self.bind(z['audio_intent'], self.chapter, z['plan'])
        self.bind(z['shot_plan'], z['plan'], z['stage'], z['motion'], z['audio_intent'])
        self.bind(z['sound_plan'], z['motion'], z['shot_plan'], *z['rigs'])
        self.bind(z['effects_master'], z['motion'], z['shot_plan'], z['sound_plan'], z['audio_intent'])
        self.bind(z['xsheet'], z['plan'], z['motion'], z['shot_plan'])
        self.bind(z['picture'], z['motion'], z['camera'], z['xsheet'], *z['rigs'])
        self.bind(z['guide'], z['stage'], z['motion'], z['camera'], z['xsheet'], z['picture'], *z['rigs'])
        for key in ('camera', 'picture', 'guide', 'sound_plan'):
            self.bind(z[key], *z['articulations'], guarded=True)
        self.bind(z['native_obligation_intent'], z['plan'], z['motion'], z['xsheet'], z['picture'], z['sound_plan'])
        self.bind(z['background_layout'], z['motion'], z['camera'], z['picture'])
        self.bind(z['light'], z['background_layout'])
        self.bind(z['background_observation'], z['background_layout'], z['motion'], z['camera'], z['picture'])
        self.bind(z['cel_jobs'], z['motion'], z['camera'], z['xsheet'], z['picture'], z['shot_plan'])
        self.bind(z['cel_returns'], z['cel_jobs'])
        for rate in (24, 48, 60):
            for pose in ('physical', 'drawing'):
                key = pose + str(rate)
                plan = output('technical-' + key, V.PVT.KIND, fps=rate)
                accept = output('accept-' + key, V.PVT.ACCEPT, fps=rate)
                self.bind(plan, z['guide'])
                self.bind(accept, plan)
                self.bind(z['cel_jobs'], accept, guarded=True)
                z['preview_accepts'].append(accept)
        self.bind(z['render_request'], z['motion'], z['camera'], z['xsheet'], z['picture'])
        self.bind(z['render_request'], self.chapter, z['state_join'], z['native_obligation_intent'],
                  z['cel_returns'], z['background_observation'], guarded=True)
        self.candidate = output('candidate', V.EVIDENCE_ROLES['candidate'])
        self.bind(self.candidate, z['render_request'])
        self.clips = [output('delivery-' + str(rate), 'video', fps=rate) for rate in (24, 48, 60)]
        for clip in self.clips:
            self.bind(clip, self.candidate, z['motion'], z['shot_plan'])
        self.bind(z['rendered'], self.candidate, z['motion'], z['camera'], z['picture'], *self.clips)

    def bind(self, child, *parents, guarded=False):
        edges = self.guards if guarded else self.selected
        edges[child].update({p: self.owners[p] for p in parents})

    def validate(self):
        return SC.check_links(self.local, self.owners, self.selected.__getitem__, self.guards.__getitem__)

    def extend(self, local):
        calls = []

        def add(scene, suffix, mode, ids):
            calls.append((scene, suffix, mode, ids))
            return scene + '-' + suffix

        result = SC.extend_local_requests(add, local, self.owners, self.selected, self.guards)
        return result, calls


class ChapterSceneRecord(unittest.TestCase):
    def test_record_from_exact_selected_graph(self):
        for scene in ('east', 'north'):
            f = Scene(scene)
            self.assertEqual(f.validate(), f.clips)
            # Use the existing observed scene to recover the exact returns,
            # layout, lighting design and signed-review dependencies.
            omitted = {'background_layout', 'light', 'background_observation',
                       'cel_returns', 'cel_jobs', 'preview_accepts'}
            r, calls = f.extend({k: v for k, v in f.local.items() if k not in omitted})
            self.assertFalse(r['holds'] or r['production_release'] or r['can_execute'])
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][:3], (scene, 'scene-completion', SC.MODE))
            ids = calls[0][3]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertTrue(SC.roles(f.owners[i][1]['kind'] for i in ids))
            for key in omitted:
                v = f.local[key]
                self.assertTrue(set(v if isinstance(v, list) else [v]) <= set(ids))
            record = r['roles']['scene_completion']
            st = dict(inputs=ids, run=['{py}', SC.WORKER, SC.MODE], makes=[SC.declaration(record)])
            self.assertEqual(SC.validate_stage(st), SC.MODE)
            for change in [dict(inputs=ids + ids[:1]), dict(diagnostic=True), dict(guard_inputs=ids[:1]),
                           dict(makes=[dict(st['makes'][0], path='other.json')]), dict(run=st['run'] + ['extra'])]:
                with self.assertRaises(ValueError):
                    SC.validate_stage(dict(st, **change))

    def test_missing_wrong_and_guard_only(self):
        f, other = Scene('east'), Scene('north')
        f.owners.update(other.owners)
        f.selected.update(other.selected)
        f.guards.update(other.guards)
        for side, opposite in ((f.selected, f.guards), (f.guards, f.selected)):
            for child, edges in side.items():
                if child in other.owners:
                    continue
                for i in list(edges):
                    with self.subTest(child=child, parent=i):
                        row = edges.pop(i)
                        with self.assertRaises(ValueError):
                            f.validate()
                        wrong = i.replace('east-', 'north-', 1)
                        edges[wrong] = f.owners[wrong]
                        with self.assertRaises(ValueError):
                            f.validate()
                        del edges[wrong]
                        opposite[child][i] = row
                        with self.assertRaises(ValueError):
                            f.validate()
                        del opposite[child][i]
                        edges[i] = row
        self.assertCountEqual(f.validate(), f.clips)

    def test_missing_roles_and_ambiguous_light_hold(self):
        for key in ('motion', 'camera', 'rigs', 'articulations', 'picture', 'guide',
                    'state_join', 'effects_master', 'rendered'):
            f = Scene('west')
            del f.local[key]
            result, calls = f.extend(f.local)
            self.assertFalse(calls or result['roles'])
            self.assertIn(key, result['holds'][0])
        f = Scene('west')
        del f.local['light']
        del f.selected['west-light']
        result, calls = f.extend(f.local)
        self.assertFalse(calls or result['roles'])
        self.assertIn('light', result['holds'][0])
        f.owners['extra'] = ('extra', dict(id='extra', kind=SC.ROLES['light']))
        for name in ('extra', 'west-light'):
            f.selected[name] = {}
            f.bind(name, f.local['background_layout'])
        with self.assertRaises(ValueError):
            f.extend(f.local)

    def test_all_rates_distinct_reviews_and_pairings(self):
        f = Scene('south')
        f.owners[f.clips[-1]][1]['fps'] = 48
        with self.assertRaises(ValueError):
            f.validate()
        f = Scene('south')
        a, b = f.local['preview_accepts'][:2]
        f.selected[b] = f.selected[a]
        with self.assertRaises(ValueError):
            f.validate()
        f = Scene('south')
        f.local['articulations'].pop()
        with self.assertRaises(ValueError):
            f.extend(f.local)
        f = Scene('south')
        f.local['preview_accepts'].pop()
        with self.assertRaises(ValueError):
            f.extend(f.local)

    def test_runner_and_private_routing(self):
        from studio import department_graph as DG, run as RUN, scene_runtime_receipts as receipts
        from studio import policy, media_authority as MA
        import gateset
        f=Scene('local')
        _,calls=f.extend(f.local)
        i='local-record'
        worker,dept,makes=DG.declaration(SC.MODE,i,dict(output_id=i))
        self.assertEqual((worker,dept,makes),(SC.WORKER,'planning',[SC.declaration(i)]))
        st=dict(inputs=calls[0][3],run=['{py}',worker,SC.MODE],makes=makes)
        self.assertEqual(RUN.coordinator_mode(st),SC.MODE)
        self.assertTrue(RUN.media_stage(st))
        self.assertIn(SC.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(MA.ORDINARY_SCENE_PRIVATE[SC.MODE],(SC.WORKER,SC.KIND))
        self.assertTrue(receipts.owns(SC.MODE))
        self.assertEqual(policy.POLICY['gates'][SC.KIND],{'chapter-scene-completion':SC.RULES})
        gate,files=gateset.routed(SC.KIND,'chapter-scene-completion')
        self.assertIs(gate,SC.gate)
        self.assertIn(SC.WORKER,files)
        with self.assertRaises(ValueError):
            DG.declaration(SC.MODE,i,dict(output_id=i,approved=True))
        with self.assertRaises(MA.Refused):
            MA.chapter_scene_graph_before_read(dict(stages=[dict(st,id=i)]),b'',None,None,None,None)

    def test_reviewed_delivery_matches_all_scene_roles_and_rates(self):
        for rate in SC.RATES:
            records,scenes=[],[]
            for j in range(2):
                common=dict(scene=str(j),source_units=[j],source_panels=[j],source_events=[j],
                            global_native_range=[240*j,240*(j+1)],global_samples=[48000*j,48000*(j+1)])
                roles={k:k+str(j) for k in SC.ROLES}
                frames=[rate*j,rate*(j+1)]
                records.append(dict(**common,format=SC.RULES,source_event='event',chapter_scope='source',
                                    production_release=False,roles=roles,canonical_location=str(j),
                                    exports={str(rate):frames}))
                scenes.append(dict(**common,ordinary_plan=roles['plan'],native_motion=roles['motion'],
                                   visual=roles['rendered'],state_join=roles['state_join'],location=str(j),
                                   local_effects_master=roles['effects_master'],destination_frames=frames))
            admission=dict(scenes=scenes,source_event='event',source_work='source',rate=[rate,1])
            SC.check_delivery(records,admission)
            SC.check_delivery(records[:1],dict(admission,scenes=scenes[:1]))
            for bad in (records[:1],records[::-1],[records[0]]*2):
                with self.assertRaises(ValueError):SC.check_delivery(bad,admission)
            for key in ('ordinary_plan','native_motion','visual','local_effects_master','state_join',
                        'source_panels','global_samples','destination_frames'):
                wrong=[dict(scenes[0],**{key:scenes[1][key]}),scenes[1]]
                with self.assertRaises(ValueError):SC.check_delivery(records,dict(admission,scenes=wrong))

    def test_typed_story_record_keeps_the_original_runtime(self):
        f = Scene('single')
        z = f.local
        for k,v in SC.TYPED.items():
            f.owners[z[k]][1]['kind'] = v
        f.owners['original'] = ('source',dict(id='original',kind='audio-intent'))
        del f.guards[z['render_request']][f.chapter]
        f.selected[z['audio_intent']].clear()
        f.bind(z['audio_intent'],z['runtime_plan'],'original')
        self.assertEqual(f.validate(),f.clips)
        r,calls = f.extend(z)
        self.assertFalse(r['holds'] or r['production_release'] or r['can_execute'])
        self.assertEqual(len(calls),1)
        self.assertTrue(SC.roles(f.owners[i][1]['kind'] for i in calls[0][3]))
        for k in ('actor_binding','runtime_plan','audio_intent'):
            f.owners[z[k]][1]['kind'] = SC.ROLES[k]
            with self.assertRaises(ValueError):
                f.extend(z)
            f.owners[z[k]][1]['kind'] = SC.TYPED[k]
        f.bind(z['render_request'],f.chapter,guarded=True)
        with self.assertRaises(ValueError):
            f.validate()
        del f.guards[z['render_request']][f.chapter]
        del f.selected[z['audio_intent']][z['runtime_plan']]
        f.bind(z['audio_intent'],z['plan'])
        with self.assertRaises(ValueError):
            f.validate()

    def test_typed_story_requires_the_same_record_at_each_rate(self):
        identity = dict(source_work=dict(kind='typed-scene-local-metric-work-orders',id='work'),
                        source='source',reading='reading',assembly_sha256='a'*64,source_event='event')
        common = dict(scene='single',source_units=['u'],source_events=['e'],location='place',
                      global_native_range=[0,240],global_samples=[0,48000])
        roles = {k:k for k in SC.TYPED}
        record = dict(**common,**identity,format=SC.RULES,origin='typed-original',
                      authority='CURRENT_REVIEWED_TYPED_SCENE_ONLY',roles=roles,production_release=False,
                      canonical_location='canonical',exports={str(f):[0,f] for f in SC.RATES})
        for rate in SC.RATES:
            scene = dict(**common,ordinary_plan='plan',native_motion='motion',visual='rendered',
                         state_join='state_join',local_effects_master='effects_master',destination_frames=[0,rate])
            admission = dict(**identity,state_admission=dict(kind='approved-scene-global-state-admission'),
                             rate=[rate,1],scenes=[scene])
            SC.check_delivery([record],admission)
            for key in (*identity,'source_units','source_events','location','global_native_range',
                        'global_samples','authority','origin','production_release','source_panels','chapter_scope'):
                with self.assertRaises(ValueError):
                    SC.check_delivery([dict(record,**{key:'foreign'})],admission)
            for key in ('plan','motion','rendered','state_join','effects_master'):
                with self.assertRaises(ValueError):
                    SC.check_delivery([dict(record,roles=dict(roles,**{key:'foreign'}))],admission)
            for bad in ([],[record,record],[dict(record,exports={str(rate):[1,rate+1]})]):
                with self.assertRaises(ValueError):
                    SC.check_delivery(bad,admission)

    def test_no_private_read(self):
        with self.assertRaisesRegex(ValueError, 'signed private'):
            SC.stage_metadata(None, None, None, [], [], None, None)
        with self.assertRaises(ValueError):
            SC.declaration('../unscoped')


if __name__ == '__main__':
    unittest.main()
