"""Independent audit of the typed prepare entry, not a Stage 1 sign-off.

Count one obligation per (scene, canonical role). Shared files and workers
are also reported once per project. A many-role is one obligation, not an
estimate of how many artifacts production will owe. No stage is executed.
The last three log lines fit the source runner's JSON tail. The full log
includes every role, the request IDs, and the actual generated command IDs.
"""
from collections import Counter, defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import character_setup as F
from studio import department_graph as DG, department_work_roster as DW
from studio import native_character_contract as NC
from studio import production_contract as PC, studio_app as APP

PROFILE = dict(audio_mode='wordless', sound_mode='procedural', character_mode='native-generated',
               render_mode='ordinary-prop', environment_mode='native-generated')
# Only these exact fixture inputs have PC equivalents. An arbitrary data
# file, placeholder review, or group dispatch cannot fill a different role.
INPUTS = {'original-design-choices': 'scene-design-choices', 'source': 'story', 'reader-first': 'reader-first', 'reader-second': 'reader-second',
          'reader-review': 'reading-review', 'reader-attestations': 'reader-attestations'}
SUMMARY = []


def add_action(home, spec):
    """Different single-location action. Re-pin both unsigned fixture readings."""
    text = 'In a library, Ivo waits. Ivo nods.'
    spec['source']['ref'] = source = F.ref(home, 'source.txt', text.encode())
    register = F.RD.new_register(text)
    pair = spec['reader_pair']
    for key, prefix in [('first', 'a'), ('second', 'b')]:
        doc = F.load(pair[key])
        doc['source_sha256'] = source['sha256']
        who = prefix + 'actor1'
        doc['records'].extend([
            dict(id=prefix+'again', type='reference', unit='000_002', quote='Ivo', means=[who], among=[who]),
            dict(id=prefix+'nod', type='event', unit='000_002', quote='nods', actor=who, verb='nod', places=[])])
        raw = F.W.canon(doc)
        F.RD.register(register, raw, text, F.T)
        pair[key] = F.ref(home, key+'.json', raw)
    pair['register'] = F.ref(home, 'register.json', register)
    factory = spec['factory']
    choices = F.load(factory['typed_scene_design_choices'])
    choices['source_sha256'] = source['sha256']
    for subject in choices['subjects']:
        subject['canonical_entity'] = F.SAS.OA.entity(source['sha256'], subject['plan_subject'])
    factory['typed_scene_design_choices'] = F.ref(home, 'choices.json', choices)


def match_stages(project, current, home, required):
    """Conservative structural matches against the actual runner-selected parents.

    No explicit production scope is supplied by these fixtures. Never guess
    actor, pose or frame bindings from an output kind or a stage name.
    """
    by, out, _, ancestors, selected, guards = PC.project_structure(project, APP.RUN.PL.POLICY, ROOT, home)
    bound, candidates = {}, defaultdict(list)
    for role, label in INPUTS.items():
        ref = current['inputs'][label]
        sid = ref['stage']
        output, = out[sid]
        q = required[role]
        PC.need(q.mode in ('source', 'supplied') and q.department == by[sid]['department']
                and dict(q.kinds) == {output['kind']: 1} and output['source']
                and (output['id'], output['path'], output['hash']) == (ref['id'], ref['path'], ref['sha256'])
                and PC.sha(Path(output['path']).read_bytes()) == ref['sha256'], 'foreign pinned input')
        bound[role] = sid
    for sid, st in by.items():
        if 'run' not in st:
            continue
        kinds = Counter(o['kind'] for o in out[sid])
        mode = APP.RUN.coordinator_mode(st)
        parents = {s for s, _ in selected[sid].values()}
        guarded = {s for s, _ in guards[sid].values()}
        counts = Counter(o['kind'] for _, o in selected[sid].values())
        matches = []
        for role, q in required.items():
            if q.mode not in ('production', 'diagnostic') or kinds != dict(q.kinds):
                continue
            candidates[role].append(sid)
            if (q.department != st['department'] or q.many or '@' in role
                    or bool(st.get('diagnostic')) != (q.mode == 'diagnostic')
                    or st['run'][1] not in q.workers or not mode
                    or mode != PC.expected_coordinator(role, source_mode='typed-text', **PROFILE)
                    or any(o['fps'] != q.rate for o in out[sid])
                    or (q.exact_parent_kinds is not None and counts != dict(q.exact_parent_kinds))):
                continue
            if q.mode == 'production' and any(by[k].get('diagnostic') for k in ancestors[sid]):
                continue
            if (parents != {bound.get(k) for k in q.direct + q.any_direct}
                    or guarded != {bound.get(k) for k in q.guard_direct if k != DW.TURN_AUTHORITY}
                    or any(bound.get(k) not in ancestors[sid] for k in q.ancestors + q.any_ancestors)):
                continue
            matches.append(role)
        if matches:
            PC.need(len(matches) == 1 and matches[0] not in bound, 'ambiguous stage binding')
            bound[matches[0]] = sid
    return bound, candidates


def order_present(scene, q, orders, work):
    """A populated, replayed work description is distinct from a request."""
    prefix = scene['scene'] + ':'
    contract = PC.strict(PC.canon(asdict(q)))
    if q.department == 'character-design':
        row = work['roles'].get(q.id)
        if not row or prefix + q.id not in scene['character_roles']:
            return False
        actor = row['actor']
        if actor != NC.actor_of(q.id):
            return False
        if actor is not None and (actor not in scene['actors'] or actor not in work['actors']):
            return False
        return all(k in row and row[k] == v for k, v in contract.items())
    row = orders.get(q.id)
    if not row or not row['applicable'] or row['id'] != prefix + q.id or not PC.hash_ok(row['order_sha256']):
        return False
    if not row['source_fields'] or any(row[k] != contract[k] for k in
            ('department', 'kinds', 'rate', 'mode', 'many', 'optional', 'exact_parent_kinds')):
        return False
    deps = dict(inputs=q.direct, ancestors=q.ancestors, any_direct=q.any_direct,
                any_ancestors=q.any_ancestors, guards=[k for k in q.guard_direct if k != DW.TURN_AUTHORITY])
    return row['dependencies'] == {k: [prefix + i for i in ids] for k, ids in deps.items()}


class Tests(unittest.TestCase):
    def prepare(self, scenes, *, nod=False):
        home = F.Tests.home(self)
        spec, _ = F.fixture(home, scenes)
        if nod:
            add_action(home, spec)
        factory = spec['factory']
        profile = F.load(factory['typed_scene_design_profile'])
        factory['typed_scene_design_profile'] = F.ref(home, 'profile.json', dict(profile, production=PROFILE))
        # Record the real proposals, including a dry validation followed by
        # extension. Count identical requests only once, after graph replay.
        with patch.object(DG, 'extend', wraps=DG.extend) as trace:
            report, args = F.Tests.prepare(self, home, spec)
        _, project, current = APP.prepared(*args)
        self.assertTrue(report['production_blocking'] and current['production_blocking'])
        self.assertFalse(current['capability']['production_eligible'])
        self.assertEqual(current['stage_ids'], [s['id'] for s in project['stages']])
        by = {s['id']: s for s in project['stages']}
        requests = {}
        for call in trace.call_args_list:
            for request in call.args[1]:
                sid = request['id']
                self.assertEqual(requests.setdefault(sid, request), request)
                st = by[sid]
                worker, department, makes = DG.declaration(request['mode'], sid, request['params'])
                self.assertEqual((st['department'], st['run'][1], st['makes']), (department, worker, makes))
                self.assertEqual((st['needs'], st['inputs']), (request['needs'], request['inputs']))
        self.assertIn('department-work-roster', requests)
        self.assertTrue(by['department-work-roster']['diagnostic'])
        setup = report['character_setup']
        work = setup['character_work']
        self.assertFalse(work['can_execute'] or work['art_approved'] or work['provider_authorized'])
        dispatch = F.load(report['outputs']['character-dispatch.json'])
        self.assertEqual(dispatch['work_jobs'], sorted(b['canonical_job'] for b in setup['bindings'].values()))
        self.assertFalse(setup['questions'])
        orders = F.load(report['outputs']['department-orders.json'])
        self.assertFalse(orders['execution_authorized'] or orders['production_release'])
        self.assertEqual(len(orders['scenes']), len(scenes))
        self.assertEqual(orders['profile']['rates'], [24, 48, 60])
        self.assertEqual(work['profile'], PROFILE)
        return home, project, current, requests, setup, orders

    def audit(self, label, bundle):
        home, project, current, requests, setup, orders = bundle
        work = setup['character_work']
        counts = Counter()
        trace = defaultdict(list)
        claimed = set()
        for scene in orders['scenes']:
            rows = {r['role']: r for r in scene['orders']}
            self.assertEqual(len(rows), len(scene['orders']))
            roster = PC.requirements('typed-text', cast=scene['actors'], rates=project['fps'], **PROFILE)
            # The prop-aware profile requires the complete chain even where
            # a role would otherwise be optional. Neither story turns or sits.
            extra = set(PC.ordinary_prop_chain_missing({}, PROFILE['render_mode']))
            self.assertTrue(extra <= set(roster))
            self.assertFalse({'turn', 'sit', 'rise'} & {x['verb'] for x in scene['actions']})
            required = {k: q for k, q in roster.items() if not q.optional or k in extra}
            bound, candidates = match_stages(project, current, home, required)
            claimed.update(bound.values())
            # A shared candidate dispatch and the legacy reader register
            # cannot substitute for the canonical role's missing parents.
            if 'design-work-orders' not in bound:
                self.assertNotIn('scene-design-art-jobs', bound.values())
            if 'reader-reveal-set' not in bound:
                self.assertNotIn('reading-comparison', bound)
            for k, q in roster.items():
                item = scene['scene'] + ':' + k
                if k not in required:
                    reason = 'inactive' if k in DW.TURN_ROLES | DW.SEAT_ROLES else 'optional'
                    counts[reason] += 1
                    trace[reason].append(item)
                    continue
                counts['required'] += 1
                complete = order_present(scene, q, rows, work)
                counts['orders' if complete else 'missing_orders'] += 1
                if not complete:
                    trace['missing_orders'].append(item)
                if q.mode in ('source', 'supplied'):
                    status = 'pinned' if k in bound else 'missing_input'
                elif k in bound:
                    status = 'declared'
                else:
                    status = 'incompatible' if candidates.get(k) else 'absent'
                counts[status] += 1
                trace[q.department + '/' + status].append(item)
                if status == 'incompatible':
                    trace['rejected_candidates'].append([item, candidates[k]])
        stages = {st['id']: st for st in project['stages'] if 'run' in st}
        production = {sid for sid, st in stages.items() if not st.get('diagnostic')}
        missing = counts['absent'] + counts['incompatible']
        inputs = counts['pinned'] + counts['missing_input']
        self.assertEqual(inputs + counts['declared'] + missing, counts['required'])
        self.assertEqual(counts['orders'] + counts['missing_orders'], counts['required'])
        self.assertNotIn('department-work-roster', claimed)
        self.assertIn('source-normalization', claimed)
        self.assertTrue(current['holds'])
        self.assertEqual(len(setup['orders']), len(work['actors']))
        for actor, job in work['actors'].items():
            self.assertEqual(job['order_sha256'], setup['orders'][actor]['order_sha256'])
            self.assertEqual(job['canonical_job'], setup['bindings'][actor]['canonical_job'])
        audit = dict(story=label, scoped_counts=dict(counts), roles=trace, requests=sorted(requests),
                     scoped_counts_by_department={k: len(v) for k, v in trace.items() if '/' in k},
                     required_stage_requests=sorted(claimed & set(requests)),
                     unique_pinned_inputs=sorted(claimed - set(stages)),
                     unique_bound_commands=sorted(claimed & set(stages)), unique_commands=sorted(stages),
                     diagnostic_commands=sorted(set(stages) - production),
                     uncredited_commands=sorted(set(stages) - claimed),
                     profile_field=project.get('render_mode'), requested_profile=PROFILE['render_mode'],
                     hold_ids=[h['stage'] for h in current['holds']],
                     production_eligible=current['capability']['production_eligible'])
        print(json.dumps(audit, sort_keys=True))
        SUMMARY.append(f"{label} BLOCKED roles={counts['required']} orders={counts['orders']} missing_orders="
                       f"{counts['missing_orders']} inputs={counts['pinned']}/{inputs} "
                       f"stages={counts['declared']}/{counts['declared']+missing} missing_stages={missing} "
                       f"incompatible={counts['incompatible']} unique_bound={len(claimed & set(stages))}/{len(stages)} "
                       f"diagnostic={len(stages)-len(production)}")
        self.assertFalse(trace.get('missing_orders'), trace.get('missing_orders'))
        plan = roster['plan']
        self.assertFalse(order_present(scene, plan, {'plan': {'applicable': False}}, work))
        self.assertFalse(order_present(scene, plan, dict(rows, plan=dict(rows['plan'], dependencies={})), work))

    def test_prepare_coverage_and_locality(self):
        first = self.prepare(F.A)
        second = self.prepare(F.B, nod=True)
        self.audit('two-scenes', first)
        self.audit('one-scene', second)
        edited = self.prepare([F.A[0], ('workshop', 'Mara')])
        setup, orders = first[-2:]
        after, changed = edited[-2:]
        self.assertEqual(setup['orders'].keys(), after['orders'].keys())
        self.assertEqual({k for k in setup['orders'] if setup['orders'][k] != after['orders'][k]}, {'aactor2'})
        self.assertNotEqual(setup['bindings']['aactor1']['canonical_job'],
                            after['bindings']['aactor1']['canonical_job'])
        self.assertEqual(setup['character_work']['roles'], after['character_work']['roles'])
        def hashes(group):
            return {row['id']: row['order_sha256'] for scene in group['scenes'] for row in scene['orders']}
        a, b = hashes(orders), hashes(changed)
        self.assertEqual(a.keys(), b.keys())
        differences = {i for i in a if a[i] != b[i]}
        self.assertTrue(differences)
        self.assertTrue(differences <= {r['id'] for r in orders['scenes'][1]['orders']})
        self.assertEqual(first[3], edited[3])
        SUMMARY.append(f"edit changed_characters=1 changed_department_orders={len(differences)} "
                       f"other_scene_changes=0 DG_requests={len(first[3])}/{len(second[3])} "
                       "roster_diagnostic=true execution_authorized=false")


if __name__ == '__main__':
    result = unittest.main(verbosity=2, exit=False).result
    if result.wasSuccessful():
        for line in SUMMARY:
            print(line)
    sys.exit(0 if result.wasSuccessful() else 1)
