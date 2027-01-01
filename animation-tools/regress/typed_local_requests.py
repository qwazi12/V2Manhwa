"""Static typed-story declarations only. No keys, signatures or gate overrides.

The only files are temporary text and JSON plus the existing read-only
segment-model data used by typed_metadata_fixture. The reader protocol
documents and actor outputs are empty inputs or declarations, never signed
evidence. RUN.load reads the graph only. No production worker is executed.
"""
import contextlib
import copy
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import stage_one_coverage as S, typed_metadata_fixture as T
from regress.source_fixture_helpers import pin
from studio import typed_local_requests as L

F, RUN, DG, CR, W = S.F, L.RUN, L.DG, L.CR, L.W


def fixture(home, scenes):
    spec, _ = F.fixture(home, scenes)
    if scenes == F.B:
        S.add_action(home, spec)
    text = Path(spec['source']['ref']['path']).read_text(encoding='utf8')
    pair = spec['reader_pair']
    reading = F.RD.compare(text, [Path(pair[k]['path']).read_bytes() for k in ('first','second')],
                           F.load(pair['register']), review=F.load(spec['reading_review']))['reading']
    source = F.story.text_source(text, 'typed story')
    # Change only the reusable fixture's story, leaving its actual assembly,
    # intrinsic scope, metric planner and local records untouched.
    with patch.object(T, 'source', return_value=(text, source, reading)):
        project, packet, current = T.base(home, 0)
    project['source'] = dict(origin=L.SAS.OS.ORIGIN)
    stages = project['stages']
    read = next(s for s in stages if s['id'] == 'story-reading')
    before, after = stages[:stages.index(read)], stages[stages.index(read)+1:]
    owners = {o['id']:st['id'] for st in before
              for o in L.PC.source_outputs(st, home, RUN.PL.POLICY, ROOT)}

    def root(label, ref=None):
        ref = ref or F.ref(home, label+'.json', {})
        path = ref['path']
        st = dict(id=label, department='intake', kind='data', files=[path],
                  assets={path:{'sha256':ref['sha256'], 'is':'unsigned graph input'}})
        before.append(st)
        i, = RUN.stage_artifact_ids(st, home)
        current[i] = pin(i, 'data', ref['sha256'])
        owners[i] = label
        return i

    raw, norm = read['inputs'][:2]
    first, second = [root(k, pair[k]) for k in ('first','second')]
    roster = root('reader-roster')
    review, attest = root('review', spec['reading_review']), root('attest',spec['reader_attestations'])
    commits = [root('commit-'+str(i)) for i in range(2)]
    reveals = [root('reveal-'+str(i)) for i in range(2)]
    requests = []

    def add(mode, ids, result=None):
        i = result or mode
        requests.append(dict(id=i, mode=mode, inputs=ids, needs=[owners[k] for k in ids],
                             params=dict(output_id=i)))
        owners[i] = i
        current.setdefault(i, pin(i, mode))
        return i

    order = add(L.RO.KIND, [raw, norm, roster])
    committed = add(CR.COMMIT_SET, [order, *commits])
    revealed = add(CR.REVEAL_SET, [committed, *reveals, first, second])
    register = add(CR.REGISTER_KIND, [revealed])
    compared = add(CR.COMPARISON_KIND, [revealed])
    add('normalize-reading', [raw,norm,first,second,review,attest,order,revealed,register,compared], 'story-reading')
    project = DG.extend(dict(project, stages=before), requests, home)['project']

    # Replace inert actor placeholders with the five actual producer
    # declarations. No actor files exist and no pose approvals are supplied.
    _, intrinsic = L.SP.document(packet['intrinsic'], L.SP.I.KIND, current)
    by = {s['id']:s for s in after}
    for row in intrinsic['actors']:
        sheet, rig, pack = (row[k]['id'] for k in ('sheet','rig','pack'))
        for role, mode, deps in (
            ('sheet','c2-sheet-approved',[intrinsic['source_work']['id']]),
            ('rig','canonical-skeleton',[sheet]),
            ('pack','canonical-asset-pack',[sheet,rig]),
            ('adoption','candidate-design-adoption',[sheet,rig,pack]),
            ('articulation','articulation-adopt',[sheet,rig])):
            i = row[role]['id']
            worker, dept, outputs = DG.declaration(mode, i, dict(output_id=i, scoped=True))
            by[i].update(run=['{py}',worker,mode], department=dept, inputs=deps, needs=deps, makes=outputs)
    project['stages'].extend(after)
    return project, packet, current


class Tests(unittest.TestCase):
    def declared(self, home, project, packet, current):
        def encode(e):
            return None if e is None else dict(pin=e['pin'], raw_utf8=e['raw'].decode())
        records = [dict(scene=r['scene'], record=encode(r['record'])) for r in packet['metric_returns']]
        inputs = {k:encode(packet[k]) for k in ('metric_work','intrinsic','audio_intent','narrator_timing')}
        inputs.update(segment_model=packet['segment_model'], metric_returns=records)
        work = W.exact_json(packet['metric_work']['raw'], 'metric work')
        req = dict(format=L.SP.REQUEST_FORMAT, source_event=work['source_event'],
                   inputs=inputs, current_pins=current)
        p = F.ref(home, 'input-project.json', project)
        r = F.ref(home, 'request.json', req)
        path = home/'declarations.json'
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = F.APP.main(['continue-scene', '--project', p['path'], '--project-sha256', p['sha256'],
                               '--request', r['path'], '--request-sha256', r['sha256'], '--output', str(path)])
        self.assertEqual(code, 0, stderr.getvalue())
        result = W.exact_json(stdout.getvalue().encode(), 'continuation report')
        self.assertIs(result['media_authorized'], False)
        self.assertIs(result['release_authorized'], False)
        return RUN.load(path, None, expected_project_sha=result['project_sha256'])[0]

    def test_exact_ordinary_roles_one_and_two_scenes(self):
        for story in (F.A, F.B):
            home = F.Tests.home(self)
            project, packet, current = fixture(home, story)
            before = copy.deepcopy(project)
            result = L.continuation(project, home, packet, current)
            self.assertEqual(project, before)
            for key in ('can_execute','production_release','actual_source_grant_verified','media_authorized'):
                self.assertIs(result[key], False)
            self.assertEqual(len(result['ordinary_scenes']), len(story))
            self.assertEqual(sum(q['mode'] in L.MODES for q in result['requests']), 6*len(story))
            loaded = self.declared(home, project, packet, current)
            self.assertEqual(loaded, result['project'])
            stages = {s['id']:s for s in loaded['stages']}
            for local, b in zip(result['ordinary_scenes'], result['scene_bindings']):
                self.assertEqual(local['scene'], b['scene'])
                actors = b['actors']
                self.assertEqual(local['actors'], [x['actor'] for x in actors])
                p, layout, stage, actor, motion, camera = [local[k] for k in
                    ('plan','layout','stage','actor_binding','motion','camera')]
                self.assertEqual(stages[p]['inputs'], [b['plan']])
                self.assertEqual(stages[layout]['inputs'], [p,b['metric_return']])
                self.assertEqual(stages[stage]['inputs'], [p,layout,b['stage']])
                self.assertEqual(stages[actor]['inputs'][:4], [p,layout,stage,packet['intrinsic']['pin']['id']])
                self.assertEqual(stages[motion]['inputs'][:4], [p,layout,stage,actor])
                self.assertEqual(stages[camera]['inputs'], [p,stage,motion,actor,*[x['rig'] for x in actors]])
                self.assertEqual(stages[camera]['guard_inputs'], sorted(x['articulation'] for x in actors))
                for sid, mode in zip((p,layout,stage,actor,motion,camera), L.MODES):
                    self.assertEqual(RUN.coordinator_mode(stages[sid]), mode)
                    self.assertFalse(stages[sid].get('diagnostic'))
                self.assertTrue(stages[b['motion']]['diagnostic'])
            again = L.continuation(loaded, home, packet, current)
            self.assertEqual(again['requests'], [])
            self.assertEqual(again['project'], loaded)

    def test_original_raw_register_does_not_supply_native_protocol(self):
        home = F.Tests.home(self)
        project, packet, current = T.base(home, 0)
        project['source'] = dict(origin=L.SAS.OS.ORIGIN)
        held = L.continuation(project, home, packet, current)
        self.assertIn('commitment', held['holds'][0])
        self.assertEqual(held['requests'], [])
        self.assertIsNone(held['project'])

    def test_missing_foreign_or_edited_inputs_never_supply_a_local_plan(self):
        home = F.Tests.home(self)
        base = fixture(home, F.A)
        for fault in ('missing','source','reader','pair','guard','plan','swap','rig','package','global'):
            with self.subTest(fault=fault):
                project, packet, pins = copy.deepcopy(base)
                stages = {s['id']:s for s in project['stages']}
                _, intr = L.SP.document(packet['intrinsic'], L.SP.I.KIND, pins)
                one, two = intr['actors']
                if fault == 'missing':
                    pins.pop(CR.COMPARISON_KIND)
                    held = L.continuation(project, home, packet, pins)
                    self.assertEqual(held['requests'], [])
                    self.assertIsNone(held['project'])
                    continue
                if fault == 'source':
                    project['source']['origin'] = 'foreign'
                if fault == 'reader':
                    stages['story-reading']['diagnostic'] = True
                if fault == 'pair':
                    ids = stages[CR.REVEAL_SET]['inputs']
                    ids[-2:] = reversed(ids[-2:])
                if fault == 'guard':
                    st = stages['story-reading']
                    st['guard_inputs'] = [st['inputs'].pop()]
                if fault == 'plan':
                    env = packet['metric_returns'][0]['record']
                    value = W.exact_json(env['raw'], 'local plan')
                    value['proof']['source_plan']['timing']['frames'] += 1
                    env['raw'] = W.canon(value)
                    env['pin']['sha256'] = W.sha(env['raw'])
                    pins[env['pin']['id']] = env['pin']
                if fault == 'swap':
                    packet['metric_returns'].reverse()
                if fault == 'rig':
                    pins[one['rig']['id']]['version'] += 1
                if fault == 'package':
                    st = stages[one['rig']['id']]
                    st['needs'] = st['inputs'] = [two['sheet']['id']]
                if fault == 'global':
                    read = stages['story-reading']
                    q = dict(id='global', mode='compile-plan', inputs=[*read['inputs'],'story-reading'],
                             needs=[*read['needs'],'story-reading'], params=dict(output_id='global'))
                    project = DG.extend(project, [q], home)['project']
                with self.assertRaises(ValueError):
                    L.continuation(project, home, packet, pins)


if __name__ == '__main__':
    unittest.main(verbosity=2)
