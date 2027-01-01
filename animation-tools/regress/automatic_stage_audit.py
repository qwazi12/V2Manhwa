"""Count automatic setup obligations on the two ordinary typed prepare fixtures.

Counts measure required contract roles. A separate pose is a distinct role,
a many-output role counts once, and supplied roots are outside stage totals.
The same command can serve multiple scenes. Only the unique command lists
count actual graph stages. This audit never starts a worker or grants approval.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import stage_one_coverage as S
from studio import department_stage_requests as DS, next_metadata as NM
from studio import department_graph as DG, production_contract as PC, run as RUN

CATEGORIES = ('no_planner', 'waiting_inputs', 'review_or_permission', 'declared', 'offered')
INPUTS = ('pinned_input', 'unbound_input', 'missing_input')
SUMMARY = []
READY = 'DECLARATION_READY_NOT_APPROVED'
BOUND = 'DECLARED_NOT_APPROVED'


def character_gap(rule, order, work, record):
    """Check the fixed singleton path in character_stage_requests._canonical.

    It reports missing inputs before testing whether it can form a request.
    A wait can therefore hide a role with no adapter at all. Do not count a
    successful output-shape inspection as an offer.
    """
    # A downstream pose planner can replace the fixed planner's initial
    # response. Require its actor, pose, live-input hold and authority fences.
    if 'pose' in record:
        PC.need(order['actor'] and record['actor'] == order['actor'] and record['pose'] == order['pose']
                and record['role'] == rule.id and record['missing']
                and all(record[k] is False for k in ('execution_authorized', 'media_authorized',
                                                      'provider_authorized', 'production_release')),
                'wrong pose planner scope or authority')
        return None
    mode = order['coordinator']
    if not mode or not rule.workers:
        return 'no character worker mapping'
    if rule.many or rule.rate is not None or rule.any_direct or rule.any_ancestors:
        return 'no automatic scope for character jobs or alternatives'
    if mode not in DG.SINGLE:
        return 'no fixed character adapter'
    if mode in RUN.MEDIA_MODES:
        return 'character metadata planner excludes this worker'
    actor = order['actor']
    local = work['actors'][actor]['order_sha256'] if actor else None
    sid = 'char-' + PC.digest([rule.id, local])[:32]
    try:
        worker, dept, outputs = DG.declaration(mode, sid, dict(output_id=sid, scoped=True))
    except (ValueError, KeyError, TypeError, RUN.Invalid):
        return 'character adapter cannot produce the requested scope'
    if (worker not in rule.workers or dept != rule.department
            or Counter(o['kind'] for o in outputs) != Counter(dict(rule.kinds))):
        return 'character adapter differs from contract'
    return None


def offered(project, home, rule, row, bound):
    """Require a real request, exact local parents, permissions and output shape."""
    request = row.get('proposal')
    PC.need(row['status'] == READY and type(request) is dict and not row.get('missing'),
            'offer without an exact request or with missing evidence')
    extended = DG.extend(project, [request], home)['project']
    by, out, _, ancestors, selected, guards = PC.project_structure(extended, RUN.PL.POLICY, ROOT, home)
    sid = request['id']
    st = by[sid]
    PC.need(st == extended['stages'][-1] and not RUN.media_stage(st) and not st.get('diagnostic')
            and st['department'] == rule.department and st['run'][1] in rule.workers
            and Counter(o['kind'] for o in out[sid]) == Counter(dict(rule.kinds))
            and all(o['fps'] == rule.rate for o in out[sid])
            and not any(by[s].get('diagnostic') for s in ancestors[sid]),
            'offered stage has the wrong worker, output or authority')
    mode = PC.expected_coordinator(rule.id, source_mode='typed-text', **S.PROFILE)
    PC.need(request['mode'] == (mode or DS.CLI.get(rule.id) or rule.id)
            and (not mode or RUN.coordinator_mode(st) == mode), 'foreign offered coordinator')
    PC.need(not rule.any_direct and not rule.any_ancestors, 'unproved alternative input binding')
    for keys, actual in ((rule.direct, selected[sid]), (rule.guard_direct, guards[sid])):
        # Neither audit story has a turn or a seat action.
        required = [k for k in keys if k != S.DW.TURN_AUTHORITY]
        PC.need(all(k in bound for k in required)
                and set(actual) == {o['id'] for k in required for o in out[bound[k]]},
                'offered stage has missing or substituted selected inputs or guards')
    PC.need(all(k in bound and bound[k] in ancestors[sid] for k in rule.ancestors),
            'offered stage lacks exact ancestors')
    if rule.exact_parent_kinds is not None:
        PC.need(Counter(o['kind'] for _, o in selected[sid].values()) == Counter(dict(rule.exact_parent_kinds)),
                'wrong offered parent multiplicities')
    return request


def blocked(rule, record, gap):
    """Partition unsatisfied roles without converting future gate obligations to passes."""
    status = record['status']
    PC.need(record.get('proposal') is None and status in {
        'DRAFT_ONLY', 'MEDIA_AUTHORIZATION_REQUIRED', 'SOURCE_OR_REVIEW_REQUIRED',
        'DECLARATION_HELD', 'EXACT_DECLARATION_HELD', 'EXACT_SCOPE_REQUIRED',
        'EXACT_WORK_ORDER_OR_MANUAL_SCOPE_REQUIRED', 'EXACT_ALTERNATIVE_SOURCE_ROSTER_REQUIRED',
        'CONDITIONAL', 'WAIT_DEPENDENCIES', 'WAIT_EXACT_ANCESTRY', 'WAIT_LOCAL_PLAN',
        'SIGNED_MEDIA_SCOPE_REQUIRED', 'WAIT_CURRENT_APPROVAL'},
        'unexpected command, unknown status or inactive required role')
    if status in ('DRAFT_ONLY', 'MEDIA_AUTHORIZATION_REQUIRED', 'SOURCE_OR_REVIEW_REQUIRED',
                  'SIGNED_MEDIA_SCOPE_REQUIRED', 'WAIT_CURRENT_APPROVAL'):
        return 'review_or_permission', status
    if rule.id in DS.FRAMES:
        PC.need(record.get('frame_count', 0) > 0 and record.get('first_output'),
                'missing frame scope evidence')
        return 'review_or_permission', 'independent evidence required for each frame'
    if gap:
        return 'no_planner', gap
    if status in ('DECLARATION_HELD', 'EXACT_DECLARATION_HELD', 'EXACT_SCOPE_REQUIRED',
                  'EXACT_WORK_ORDER_OR_MANUAL_SCOPE_REQUIRED', 'EXACT_ALTERNATIVE_SOURCE_ROSTER_REQUIRED'):
        return 'no_planner', status
    if status == 'CONDITIONAL':
        # The selected ordinary-prop chain makes these otherwise optional
        # stages mandatory. Conditional status alone cannot plan them.
        return 'no_planner', 'required prop role still conditional'
    PC.need(status in ('WAIT_DEPENDENCIES', 'WAIT_EXACT_ANCESTRY', 'WAIT_LOCAL_PLAN')
            and (record.get('missing') or status == 'WAIT_LOCAL_PLAN'), 'unexplained hold ' + rule.id)
    return 'waiting_inputs', status


class Tests(unittest.TestCase):
    def prepare(self, scenes, nod):
        home = S.F.Tests.home(self)
        spec, _ = S.F.fixture(home, scenes)
        if nod:
            S.add_action(home, spec)
        factory = spec['factory']
        profile = S.F.load(factory['typed_scene_design_profile'])
        factory['typed_scene_design_profile'] = S.F.ref(home, 'profile.json', dict(profile, production=S.PROFILE))
        report, args = S.F.Tests.prepare(self, home, spec)
        replay, project, current = S.APP.prepared(*args)
        self.assertEqual(replay, report)
        self.assertTrue(current['production_blocking'] and current['holds'])
        self.assertFalse(current['capability']['production_eligible'])
        outputs = report['outputs']
        raw = S.APP.ref(report['project'], home)
        scope_ref = outputs['production-scope.json']
        scope_raw = S.APP.ref(scope_ref, home)
        scope = PC.scope_data(scope_raw, scope_ref['sha256'], raw, project)
        work = report['character_setup']['character_work']
        self.assertEqual(work['profile'], S.PROFILE)
        self.assertFalse(work['can_execute'] or work['provider_authorized'] or work['art_approved'])
        self.assertEqual(scope, NM.prepared_scope(raw, work, home))
        proposed = NM.propose(raw, scope_raw, scope_ref['sha256'], home)
        self.assertFalse(proposed['execution_authorized'] or proposed['media_authorized']
                         or proposed['release_authorized'])
        chars = {r['role']: r for r in proposed['roles'] if r['role'] in work['roles']}
        self.assertEqual(len(chars), sum(r['role'] in work['roles'] for r in proposed['roles']))
        orders = S.F.load(outputs['department-orders.json'])
        setup = report['department_stage_setup']
        self.assertFalse(any(setup[k] for k in ('execution_authorized', 'provider_authorized',
                                                 'media_authorized', 'production_ready', 'production_release')))
        self.assertEqual(setup['orders_sha256'], outputs['department-orders.json']['sha256'])
        self.assertEqual(setup['project_sha256'], PC.digest(project))
        self.assertEqual(len(orders['scenes']), len(scenes))
        self.assertEqual([s['scene'] for s in setup['scenes']], [s['scene'] for s in orders['scenes']])
        # A preview request file generated by prepare can exist before
        # next_metadata binds its role. Distinguish that from a missing file.
        preview_roots = {}
        if 'preview' in setup['scenes'][0]:
            from studio import department_stage_bindings as DB
            roster = DB.preview_roster(orders['scenes'][0], orders['profile'])
            for n, (key, document) in enumerate(roster['source_requests'].items()):
                root = current['inputs']['preview-request-' + str(n)]
                ref = outputs['preview-request-' + str(n) + '.json']
                self.assertEqual((root['path'], root['sha256']), (ref['path'], ref['sha256']))
                self.assertEqual(PC.strict(S.APP.ref(ref, home)), document)
                preview_roots[key] = root['stage']
                self.assertEqual(scope['bindings'][key], [root['stage']])
                for scene in setup['scenes']:
                    self.assertEqual(scene['roles'][key]['stages'], [root['stage']])
                    self.assertEqual(scene['roles'][key]['status'], BOUND)
            for scene in setup['scenes']:
                self.assertEqual(scene['preview']['source_requests'], roster['source_requests'])
        return home, project, current, scope, work, chars, orders, setup, preview_roots

    def audit(self, story, scenes, nod=False):
        home, project, current, scope, work, chars, orders, setup, previews = self.prepare(scenes, nod)
        groups = defaultdict(dict)
        project_ids = {s['id'] for s in project['stages']}
        commands, offers, roots = {}, {}, set()
        gaps, masked = Counter(), Counter()
        seen_characters = set()
        required_count = 0
        diagnostics = []
        forced = set(PC.ordinary_prop_chain_missing({}, S.PROFILE['render_mode']))
        for scene, report in zip(orders['scenes'], setup['scenes']):
            self.assertEqual(report['source_plan_sha256'], scene['source_plan_sha256'])
            self.assertFalse({'turn', 'sit', 'rise'} & {a['verb'] for a in scene['actions']})
            roster = PC.requirements('typed-text', cast=scene['actors'], rates=project['fps'], **S.PROFILE)
            self.assertEqual(roster, DS.contract(scene, orders['profile']))
            self.assertTrue(forced <= set(roster))
            required = {k: r for k, r in roster.items() if not r.optional or k in forced}
            bound, _ = S.match_stages(project, current, home, required)
            rows = {r['role']: r for r in scene['orders']}
            self.assertEqual(set(rows), set(report['roles']))
            self.assertEqual(len(rows), len(scene['orders']))
            for name, rule in required.items():
                self.assertTrue(S.order_present(scene, rule, rows, work), name)
                character = rule.department == 'character-design'
                if character:
                    # Source actor IDs are canonical across the project, even
                    # if they occur in multiple physical scene projections.
                    if name in seen_characters:
                        continue
                    seen_characters.add(name)
                    actor = work['roles'][name]['actor']
                    group = 'actor/' + actor if actor else 'shared-character'
                    record = chars.get(name)
                else:
                    group = 'scene/' + scene['scene']
                    record = report['roles'][name]
                    self.assertEqual(record['order_sha256'], rows[name]['order_sha256'])
                required_count += 1
                self.assertNotIn(name, groups[group])
                if rule.mode in ('source', 'supplied'):
                    category = 'pinned_input' if name in bound else 'missing_input'
                    if name in bound:
                        self.assertEqual(scope['bindings'].get(name), [bound[name]])
                        roots.add(bound[name])
                    elif name in previews:
                        sid = previews[name]
                        category = 'pinned_input' if scope['bindings'].get(name) == [sid] else 'unbound_input'
                        self.assertIn(sid, project_ids)
                        roots.add(sid)
                    groups[group][name] = dict(category=category)
                    continue
                self.assertIn(rule.mode, ('production', 'diagnostic'), name)
                if rule.mode == 'diagnostic':
                    diagnostics.append([group, name])
                if name in bound:
                    self.assertEqual(rule.mode, 'production', name)
                    sid = bound[name]
                    self.assertEqual(scope['bindings'].get(name), [sid])
                    if not character:
                        self.assertEqual((record['status'], record['stages']), (BOUND, [sid]))
                    self.assertEqual(commands.setdefault(sid, name), name)
                    groups[group][name] = dict(category='declared', stage=sid)
                    continue
                self.assertIsNotNone(record, name)
                status = record['status']
                if status == READY:
                    request = offered(project, home, rule, record, bound)
                    if not character:
                        self.assertIn(request, setup['bundle']['requests'])
                    sid = request['id']
                    self.assertEqual(offers.setdefault(sid, request), request)
                    groups[group][name] = dict(category='offered', stage=sid)
                    continue
                gap = (character_gap(rule, work['roles'][name], work, record) if character
                       else report['manual_stage_types'].get(name))
                category, reason = blocked(rule, record, gap)
                if category == 'no_planner':
                    gaps[reason] += 1
                    if status.startswith('WAIT_'):
                        masked[reason] += 1
                groups[group][name] = dict(category=category, reason=reason, status=status,
                                           missing=record['missing'])
        self.assertEqual({g[6:] for g in groups if g.startswith('actor/')}, set(work['actors']))
        self.assertEqual({g[6:] for g in groups if g.startswith('scene/')}, {s['scene'] for s in orders['scenes']})
        self.assertEqual(seen_characters, {k for k, r in work['roles'].items() if not r['optional'] or k in forced})
        self.assertFalse(set(offers) & project_ids)
        if offers:
            DG.extend(project, list(offers.values()), home)
        self.assertEqual(commands.get('source-normalization'), 'source-normalized')
        self.assertNotIn('department-work-roster', commands)
        self.assertNotIn('scene-design-art-jobs', commands)
        counts = {}
        for group, records in groups.items():
            totals = Counter(r['category'] for r in records.values())
            counts[group] = {k: totals[k] for k in CATEGORIES + INPUTS}
            self.assertEqual(len(records), sum(counts[group].values()))
        self.assertEqual(required_count, sum(sum(row.values()) for row in counts.values()))
        self.assertEqual(sum(gaps.values()), sum(row['no_planner'] for row in counts.values()))
        for category, unique in [('declared', commands), ('offered', offers)]:
            references = [r['stage'] for g in groups.values() for r in g.values()
                          if r['category'] == category]
            self.assertEqual(sum(row[category] for row in counts.values()), len(references))
            self.assertEqual(set(references), set(unique))
        evidence = dict(story=story, counts=counts, roles=groups, gap_counts=gaps, gaps_behind_waits=masked,
                        required_diagnostics=diagnostics,
                        unique_commands=commands, unique_offers=sorted(offers), unique_input_stages=sorted(roots),
                        execution_authorized=False)
        print(json.dumps(evidence, sort_keys=True))
        parts = [group + '=' + '/'.join(str(counts[group][k]) for k in CATEGORIES) for group in sorted(counts)]
        if story=='one':
            SUMMARY.append('Unresolved automatic roles ' + ' '.join(sorted(
                k for g in groups.values() for k,r in g.items() if r['category']=='no_planner')))
        SUMMARY.append(f'{story} BLOCKED ' + ' '.join(parts)
                       + f' unique={len(commands)}/{len(offers)} hidden={sum(masked.values())}')

    def test_ordinary_prepare_and_replay(self):
        self.audit('two', S.F.A)
        self.audit('one', S.F.B, nod=True)

    def test_preview_request_swaps_and_stale_bytes(self):
        import copy
        home, project, _, scope, work, _, _, _, previews = self.prepare(S.F.B, False)
        self.assertEqual(len(previews), 6)
        a, b = list(previews)[:2]
        for mode in ('swap','drop'):
            changed = copy.deepcopy(scope)
            bound = changed['bindings']
            if mode == 'swap':
                bound[a], bound[b] = bound[b], bound[a]
            else:
                changed['auxiliary'].extend(bound.pop(a))
            with self.assertRaisesRegex(ValueError,'preview role binding'):
                NM.propose(PC.canon(project)+b'\n', PC.canon(changed), PC.digest(changed), home)
        root = next(st for st in project['stages'] if st['id']==previews[a])
        path = Path(root['files'][0])
        self.assertTrue(path.is_relative_to(home))
        path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaises(ValueError):
            NM.prepared_scope(PC.canon(project)+b'\n',work,home)

    def test_missing_proof_is_never_a_stage(self):
        rule = PC.requirements('typed-text', cast=['actor'], rates=[24, 48, 60], **S.PROFILE)['plan']
        for record in (dict(status=READY, proposal=None), dict(status=BOUND, proposal=None),
                       dict(status='WAIT_DEPENDENCIES', missing=[]), dict(status='invented')):
            with self.assertRaises(ValueError):
                blocked(rule, record, None)
        with self.assertRaises(ValueError):
            offered({}, ROOT, rule, dict(status=READY, proposal=None), {})
        wait = dict(status='WAIT_DEPENDENCIES', missing=['source'])
        self.assertEqual(blocked(rule, wait, None)[0], 'waiting_inputs')
        self.assertEqual(blocked(rule, wait, 'missing adapter')[0], 'no_planner')
        self.assertEqual(blocked(rule, dict(status='MEDIA_AUTHORIZATION_REQUIRED'), None)[0],
                         'review_or_permission')


if __name__ == '__main__':
    ran = unittest.main(verbosity=2, exit=False).result
    if ran.wasSuccessful():
        print('Each group lists role gaps/input waits/review or permission/declared/offered. '
              'Unique counts project commands/offers. Hidden counts gaps behind dependency waits.')
        for line in SUMMARY:
            print(line)
    sys.exit(0 if ran.wasSuccessful() else 1)
