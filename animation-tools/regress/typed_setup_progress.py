"""Compare the real unsigned planner, symbolic pose replay and one-scene joins.

Read declarations only. A worker with a missing packet in its ancestry is
reported separately. Neither projected roles nor join-local names are ever
inserted in a contract, counted as live bindings or used to authorize work.
"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio'), str(ROOT/'character'), str(ROOT/'regress')]
from regress import typed_setup_census as C, typed_path_coverage as P, typed_single_adoption as A

PC, T, L, TP = C.PC, C.T, P.L, A.poses
need = PC.need
SUMMARY = []


def snapshots(test):
    """Observe only test builders. Delegate every call, including the public CLI."""
    resume, compose, poses, declarations = (
        T.fixture, T.TP.S.Tests.compose, A._poses, A.MI.declaration_fixture)
    local, prepared, actors, batches = [], {}, [], []

    def setup(test, home, project, scope, limit):
        result = compose(test, home, project, scope, limit)
        prepared[home] = result
        return result

    def history(test):
        with patch.object(T.TP.S.Tests, 'compose', setup):
            result = resume(test)
        home, project, scope = result[:3]
        local.append((prepared[home], deepcopy(project), deepcopy(scope)))
        return result

    def actor(test, home, project, scope, roles, plan, pins):
        actors.append((deepcopy(roles), plan['component_jobs']))
        return poses(test, home, project, scope, roles, plan, pins)

    def batch(work, project, home, owners, pins, requests, subject):
        batches.append((work, requests))
        return declarations(work, project, home, owners, pins, requests, subject)

    with patch.object(T, 'fixture', history), patch.object(A, '_poses', actor), \
            patch.object(A.MI, 'declaration_fixture', batch):
        scene = L.fixture(test)
    (base, project, scope), = local
    (roles, jobs), = actors
    (work, requests), = batches
    need(work == A.TA.CSR._current(scope, project['character_order_scope']),
         'pose order does not belong to the prepared story')
    return base, project, scope, (work, roles, jobs, requests), scene


def census(home, project, scope):
    """Use both the original obligations and any added by contract replay."""
    from gateset import ROUTES
    report = PC.examine(PC.canon(project), PC.canon(scope), PC.digest(scope),
                        policy=T.R.RUN.PL.POLICY, routes=ROUTES, root=ROOT, home=home)
    need(report['project_sha256'] == scope['project_sha256'] == PC.digest(project)
         and not report['production_ready'] and report['contract'] is None
         and report['current_actor_design_scope'] is None, 'wrong unsigned snapshot')
    base = PC.requirements(**{k: scope[k] for k in (
        'cast', 'rates', 'character_mode', 'render_mode', 'environment_mode',
        'sound_mode', 'audio_mode', 'source_mode')})
    entry = T.F.load(dict(path=home/'setup-entry-report.json'))
    orders = PC.strict(C.APP.ref(entry['outputs']['department-orders.json'], home))
    scene, = orders['scenes']
    need(not orders['execution_authorized'] and scope['rates'] == [24, 48, 60],
         'expected unsigned all-rate scene')
    required = {k for k, r in base.items() if not r.optional}
    required.update(PC.ordinary_prop_chain_missing({}, scope['render_mode']))
    required.update(r['role'] for r in scene['orders'] if r['applicable']
                    and r['role'] in C.DW.TURN_ROLES | C.DW.SEAT_ROLES)
    required.update(r['id'] for r in report['canonical_roles'] if not r['optional'])
    groups, rules, faults, _ = C.inventory(report, required, project)
    return groups, rules, faults, {r['stage']:r['role'] for r in report['bound_rows']}


def check_stage(graph, rule, order, request, bound, owners, work):
    """Reconstruct the worker identity from exact producer edges and actor order."""
    by, out, _, _, selected, guards = graph
    sid = request['id']
    need(owners.get(sid) == rule['id'], 'wrong role or pose slot')
    parents, protected = TP.CRS._edges(rule, sid, work['roles'], bound, owners,
                                       out, selected, guards)
    extra = {k:v for k,v in request['params'].items() if k != 'output_id'}
    expected = TP.P._request(rule, order, parents, protected, extra)
    need(PC.canon(expected) == PC.canon(request), 'wrong order, slot or selected inputs')
    worker, department, makes = L.DG.declaration(request['mode'], sid, request['params'])
    available = {o['id'] for dep in request['needs'] for o in out[dep]}
    stage = dict(id=sid, department=department, needs=request['needs'], inputs=request['inputs'],
                 guard_inputs=sorted(available-set(request['inputs'])),
                 run=['{py}', worker, request['mode']], makes=makes, retries=0)
    need(PC.canon(stage) == PC.canon(by[sid]) and (ROOT/worker).is_file()
         and all(TP.RUN.PL.POLICY['gates'].get(o['kind']) for o in makes),
         'worker, guards, inputs, registration or outputs changed')


def pose_roles(graph, scope, rules, unreached, occupied, history):
    """Replay generated declarations. Do not substitute synthetic jobs for TP.checked."""
    work, roles, component_jobs, requests = history
    who, = scope['cast']
    order = work['actors'][who]['order_sha256']
    actor = work['actors'][who]['subject']['asset_actor']
    jobs = component_jobs[who]['jobs']
    units = list(dict.fromkeys((j['side'], j['component']['part']) for j in jobs))
    actors = {}
    for stem in ('character-sheet', 'skeleton', 'assembly-jobs',
                 'component-observation', 'component-materialized'):
        key = stem+'@'+who
        ids = roles[key]
        need(ids and set(ids) == {s for s,r in occupied.items() if r == key},
             'actor dependency was not independently declared')
        actors[key] = ids
    by, out, _, ancestors = graph[:4]
    native, index = TP._index(work, graph)
    need(set(native) == {k for k in unreached if k.startswith(('pose-', 'articulation@'))},
         'unexpected canonical pose inventory')
    auxiliary = Counter(scope['auxiliary'])
    need(not occupied.keys() & index.keys() and all(auxiliary[s] == 1 for s in index),
         'pose stage reused or outside auxiliary roster')
    need([sid for sid, stem in index.items() if stem != 'pose-amodal-packet']
         == [q['id'] for q in requests], 'missing, reordered or extra worker')
    need([q['params']['job'] for q in requests if index[q['id']] == 'pose-calibration']
         == [j['id'] for j in jobs], 'wrong component calibration order')

    slots = TP.P.NC.pose_slots()
    suites, packets = {}, {}
    for q in requests:
        params = q['params']
        if q['mode'] == A.MI.PR.PLAN_MODE:
            need(len(suites) < len(slots), 'extra pose slot')
            slot = slots[len(suites)]
            job = PC.digest([order, slot])
            need(params['job'] == job, 'different test slot or order')
            groups = {}
            suites[slot] = (dict(job=job), groups)
        elif q['mode'] == A.MI.PR.LAYER_MODE:
            unit = TP.P._unit(params)
            need(unit not in groups and params['actor'] == actor and
                 params['job'] == PC.digest([job, params['side'], params['part']]),
                 'aliased layer, job or actor')
            groups[unit] = params
        elif q['mode'] == A.MI.AMI.SOURCE:
            observer, layer, packet = q['needs']
            need(packet not in packets and packet == 'packet-'+params['job'][:32]
                 and out[layer][0]['draws']['item'] == params['job']
                 and out[packet][0]['hash'] == PC.digest(['absent-packet', params['job']])
                 and 'files' in by[packet] and not Path(out[packet][0]['path']).exists(),
                 'reused, substituted or unexpectedly present test packet')
            packets[packet] = observer
    need(tuple(suites) == slots and len(packets) == len(units)*len(slots)
         and all([(d['side'], d['part']) for d in rows.values()] == units
                 for _,rows in suites.values()), 'incomplete pose or component roster')
    bound = TP._bindings(work, graph, actors, index, {who:suites}, packets)
    owners = {sid:k for k, ids in bound.items() for sid in ids}
    need(set(bound)-actors.keys() == native.keys() and set(index) == owners.keys()-{
        sid for ids in actors.values() for sid in ids}, 'missing or foreign pose role')
    for key, r in native.items():
        contract = rules[key]
        need(not contract['optional'] and r['actor'] == who and contract['kinds'] == dict(r['kinds'])
             and all(PC.canon(contract[k]) == PC.canon(r[k]) for k in
                     ('id', 'mode', 'department', 'many', 'rate', 'direct', 'any_direct', 'guard_direct')),
             'changed canonical actor, role or input obligations')
    for q in requests:
        check_stage(graph, native[owners[q['id']]], order, q, bound, owners, work)

    missing = {owners[s] for s in packets}
    dependent = {owners[s] for s in index if ancestors[s] & packets.keys()}
    independent = native.keys() - missing - dependent
    need(missing.isdisjoint(dependent) and all(k.startswith('pose-amodal-packet@') for k in missing),
         'unclassified test packet')
    return dict(workers_without_packet_ancestry=sorted(independent),
                workers_waiting_on_absent_packets=sorted(dependent),
                absent_packet_roles=sorted(missing), other_unreached=sorted(set(unreached)-native.keys()))


def joins(home, scene, row, local, sound):
    proposals, visual = L.G.orders_for(L.graph(scene, home), row, local)
    doc = L.DG.extend(scene, proposals, home)['project']
    film, requests, ordered, bound, existing = L.F.batch(
        doc, home, L.graph(doc, home), row, local, sound, visual)
    need(not existing and list(ordered) == [24, 48, 60] and
         bound == L.F.PUB.declaration_scope(film) and not bound['production_release']
         and bound['owner_release_required'] and not sound['can_execute']
         and not sound['production_release'], 'missing rate or invalid release state')
    stages = film['stages']
    n = len(scene['stages'])
    need(stages[:n] == scene['stages'] and
         [s['id'] for s in stages[n:]] == [q['id'] for q in proposals + requests],
         'missing proposal, altered prefix or foreign successor')
    graph = L.graph(film, home)
    claims, used = P.inventory(graph, local, visual, bound)
    need(all(graph[0][sid]['run'] != ['{py}', 'studio/project_factory.py', 'fixture']
             for sid in used), 'inert producer at a named join')
    return claims


class Tests(unittest.TestCase):
    def test_unsigned_planner_and_symbolic_continuation(self):
        base, project, scope, history, scene = snapshots(self)
        h = scene[0]
        self.assertEqual(project['stages'], scene[1]['stages'][:len(project['stages'])])
        self.assertEqual(scope[T.TP.B.FIELD], [scene[2]])
        early, _, _, initial = census(h, base['project'], base['scope'])
        groups, rules, faults, occupied = census(h, project, scope)
        graph = L.graph(project, h)
        self.assertEqual(base['scope']['bindings'], scope['bindings'])
        self.assertEqual(base['project']['stages'],
                         [graph[0][s['id']] for s in base['project']['stages']])
        self.assertEqual(initial, {sid:occupied[sid] for sid in initial})
        who, = scope['cast']
        missing = groups['unreached']
        self.assertIn('design-pack@'+who, missing)
        self.assertIn('MISSING_DIRECT_INPUT', faults['design-observation@'+who])

        def replay(data=history, g=graph, used=occupied):
            return pose_roles(g, scope, rules, missing, used, data)

        detail = replay()
        self.assertCountEqual(missing, [k for keys in detail.values() for k in keys])
        work, roles, jobs, requests = history
        plans = [q for q in requests if q['mode'] == A.MI.PR.PLAN_MODE]
        self.assertEqual(len(plans), len(TP.P.NC.pose_slots()))
        def changed(q, **delta):
            return work, roles, jobs, [dict(r, **delta) if r is q else r for r in requests]
        with self.assertRaisesRegex(ValueError, 'actor dependency'):
            replay(used={s:r for s,r in occupied.items() if r != 'skeleton@'+who})
        with self.assertRaisesRegex(ValueError, 'different test slot'):
            replay(changed(plans[0], params=plans[1]['params']))
        with self.assertRaisesRegex(ValueError, 'missing, reordered'):
            replay((work, roles, jobs, requests[:-1]))
        sid = plans[0]['id']
        with self.assertRaisesRegex(ValueError, 'reused or outside'):
            replay(used={**occupied, sid:'foreign'})
        for delta in (dict(inputs=[]), dict(guard_inputs=['unselected']),
                      dict(run=['{py}', 'studio/project_factory.py', 'fixture'])):
            with self.subTest(change=delta), self.assertRaises(ValueError):
                bad = dict(graph[0], **{sid:dict(graph[0][sid], **delta)})
                replay(g=(bad, *graph[1:]))

        named = joins(*scene)
        before = {k for k, ids in named.items() if set(ids) <= graph[0].keys()}
        impact = C.blockers(groups, rules)
        def counts(rows):
            return {k:len(v) for k,v in rows.items()}
        print(json.dumps(dict(standins=P.STANDINS, unsigned_composed=early,
                              symbolic_local=groups, symbolic_pose_partition=detail,
                              separate_join_names=sorted(named), already_local=sorted(before),
                              blockers=impact[:10]), sort_keys=True))
        SUMMARY.extend([
            f'Unsigned composed {counts(early)}. Symbolic local snapshot {counts(groups)}.',
            f'Local unreached split {counts(detail)}.',
            f'Separate join slots {len(named)}, including {len(before)} already local. '
            'No new production bindings, approvals or execution.'])


if __name__ == '__main__':
    result = unittest.main(verbosity=2, exit=False).result
    if result.wasSuccessful():
        for line in SUMMARY:
            print(line)
    sys.exit(0 if result.wasSuccessful() else 1)
