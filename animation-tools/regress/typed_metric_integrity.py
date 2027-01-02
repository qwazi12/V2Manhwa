"""Declaration-only integrity checks for source-first character measurements.

The fixture names nonexistent independent packet sources and potential outputs.
It creates no assets, reviews, registrations, receipts or worker invocations.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress.source_fixture_helpers import pin
from studio import character_pose_requests as P, typed_metric_requests as T
from studio import typed_component_requests as TC

AP, AO, PR, AMI = P.AP, P.AO, P.PR, P.AMI


def declaration_fixture(work, project, home, owners, pins, declarations, subject, *, intake_event=None):
    """Bind either the projected catalog or the legacy inert component rows."""
    who, actor = subject['source_entity'], subject['asset_actor']
    order = work['actors'][who]['order_sha256']
    suffix = '@' + who
    rules, rows = work['roles'], {}

    def record(key, i):
        rows.setdefault(key, []).append((owners[i], dict(id=i, kind=pins[i]['kind'])))
        return i

    def emit(key, member=None, **params):
        rule = rules[key]
        parents = {k: rows[k] for k in rule['direct']}
        for k in rule['any_direct']:
            if isinstance(member, list):
                parents[k] = [rows[k][n] for n in member]
            else:
                parents[k] = rows[k] if member is None else [rows[k][member]]
        guards = {k: rows[k] for k in rule['guard_direct']}
        request = P._request(rule, order, parents, guards, params)
        i = request['id']
        _, _, (out,) = T.DG.declaration(request['mode'], i, request['params'])
        declarations.append(request)
        owners[i] = i
        pins[i] = pin(i, out['kind'], T.PC.digest(i))
        return record(key, i)

    def independent_packet(key, job):
        # A given root has different stage and artifact IDs. The supplied
        # SHA is inert test metadata. Nothing exists at this path.
        sid = 'packet-' + job[:32]
        path = str(home / (sid + '.json'))
        digest = T.PC.digest(['absent-packet', job])
        st = dict(id=sid, department=rules[key]['department'], kind=AMI.PACKET,
                  files=[path], assets={path: {'sha256': digest, 'is': 'absent test input'}})
        project['stages'].append(st)
        i, = T.RUN.stage_artifact_ids(st, home)
        owners[i] = sid
        pins[i] = pin(i, AMI.PACKET, digest)
        record(key, i)

    def intake_declarations(scope, assembly, groups):
        """Inert selectors only. No packet files, evaluator, decisions or receipts."""
        from studio import typed_pose_requests as TP
        def inputs(role):
            return [pins[o['id']] for _,o in rows[role+scope]]
        observer, = inputs('pose-observer-job')
        picture, = inputs('pose-picture')
        orders, markers = [], {}
        for layer, group in zip(inputs('pose-layer'),groups,strict=True):
            digest = TP.I.scope_digest(project['name'],intake_event,observer,layer,picture)
            orders.append(dict(scope_sha256=digest,job=observer,layer=layer,
                               evaluator_inputs=[picture,pins[assembly]]))
            markers[digest] = T.PC.digest(['absent-packet',group['job']])
        requests, waiting = TP._intake_rows(orders,markers)
        T.PC.need(not waiting and len(requests)==len(groups),'partial test intake')
        for request in requests:
            sid = request['id']
            declarations.append(request)
            owners[sid] = sid
            pins[sid] = pin(sid,AMI.PACKET,request['params']['packet_sha256'])
            record('pose-amodal-packet'+scope,sid)

    def pose_declarations(assembly, component_jobs, units):
        # Front and side returns of the same part are separate calibrations
        # and belong to one layer in this inert assembly.
        record('assembly-jobs' + suffix, assembly)
        members = {}
        for n, (job, unit) in enumerate(zip(component_jobs, units, strict=True)):
            members.setdefault(unit, []).append(n)
            emit('pose-calibration' + suffix, n, job=job)
        evidence = []
        for index, slot in enumerate(T.pose_slots()):
            scope = suffix + f':{index:02d}'
            job = T.PC.digest([order, slot])
            groups = [dict(actor=actor, side=side, part=part, job=T.PC.digest([job, side, part]))
                      for side, part in members]
            emit('pose-plan' + scope, job=job)
            for indices, group in zip(members.values(), groups, strict=True):
                emit('pose-layer' + scope, indices, **group)
            emit('pose-picture' + scope, job=job)
            for n, group in enumerate(groups):
                emit('pose-renderer-mask' + scope, n, **group)
            emit('pose-observer-job' + scope, job=job)
            emit('pose-observer-acquisition' + scope, job=job)
            # Only the first unit is visible. Each requires independent amodal proof.
            emit('pose-visible-mask' + scope, job=job, unit=P._unit(groups[0]))
            emit('pose-observer-response' + scope, job=job)
            emit('pose-observer-return' + scope, job=job)
            if intake_event is not None:
                intake_declarations(scope,assembly,groups)
            for n, group in enumerate(groups):
                if intake_event is None:
                    independent_packet('pose-amodal-packet' + scope, group['job'])
                for role in ('pose-amodal-source', 'pose-amodal-mask', 'pose-amodal-proof'):
                    emit(role + scope, n, job=group['job'])
            emit('pose-observation' + scope, job=job)
            evidence.append(emit('pose-evidence' + scope, scoped=True))
        return evidence

    return record, emit, pose_declarations


def actor_fixture(work, project, home, owners, pins, declarations, declare, subject, recipe, sheet, rig):
    """Supply two distinct materialized component declarations per actor.

    The component request retains the prepared source intent and one inert
    reference view. From measurement onward the pose slots, multiplicities,
    workers, selected dependencies and guards come from the native contract.
    """
    who, actor = subject['source_entity'], subject['asset_actor']
    order = work['actors'][who]['order_sha256']
    suffix = '@' + who
    record, emit, poses = declaration_fixture(work, project, home, owners, pins, declarations, subject)
    units = [('C', 'body'), ('L', 'hand')]

    record('character-sheet' + suffix, sheet)
    record('skeleton' + suffix, rig)
    # An auxiliary component job is replayed by the provider checks on resume.
    # Keep its source identity and ordered inputs without issuing a request.
    def source_id(sid):
        i, = [i for i, owner in owners.items() if owner == sid]
        return i

    record('design-recipe' + suffix, recipe)
    record(TC.ROLE + who, source_id('src-' + TC._label(work['actors'][who])))
    record('character-source-context', TC.SAS.SOURCE)
    record('source', source_id(TC.TD.STORY))
    record('original-design-intent', TC.SI.MODE)
    role = 'turnaround:front'
    draws = dict(actor=actor, side='C', part=role, item=T.PC.digest([order, role]))
    candidate = declare('reference-raw', 'design-art-raw', [TC.TD.JOB], draws=draws)
    record('design-raw' + suffix, candidate)
    emit('design-view' + suffix, role=role, scoped=True)
    jobs = emit(TC.BATCH + who, scoped=True)
    component_jobs = [T.PC.digest([order, side, part]) for side, part in units]
    raw = []
    for n, (side, part) in enumerate(units):
        draws = dict(actor=actor, side=side, part=part, item=component_jobs[n])
        i = declare('component-raw-' + str(n), 'design-art-raw', [jobs], draws=draws)
        raw.append(record('component-raw' + suffix, i))
    batch = declare('component-batch', 'design-candidate-batch', [jobs, *raw])
    pack = declare('component-pack', 'design-candidate-pack', [jobs, batch])
    record('component-pack' + suffix, pack)
    emit('component-observation' + suffix)
    component = emit('component-recipe' + suffix, scoped=True)
    for n, job in enumerate(component_jobs):
        emit('component-materialized' + suffix, n, job=job)
    views = emit('multiview' + suffix, scoped=True)

    def pose_declarations(assembly):
        return poses(assembly, component_jobs, units)

    return component, views, pose_declarations


class Tests(unittest.TestCase):
    def test_complete_ordinary_cast_and_exact_pose_replay(self):
        # Late import keeps the shared fixture free of module-level cycles.
        from regress import typed_metric_requests as R
        home = R.F.Tests.home(self)
        graph, packet, pins = R.fixture(self, home, R.F.A)
        plan = T.continuation(graph, home, packet, pins)
        self.assertEqual(tuple(q['mode'] for q in plan['requests']), T.MODES)
        self.assertFalse(plan['can_execute'] or plan['provider_authorized'] or
                         plan['media_authorized'] or plan['production_release'])
        by, out, _, _, selected, guards = T.PC.project_structure(
            graph, T.RUN.PL.POLICY, ROOT, home)
        owner = {o['id']: sid for sid, outputs in out.items() for o in outputs}

        def find(i, kind, *, guarded=False):
            data = guards if guarded else selected
            return [j for j in data[owner[i]] if pins[j]['kind'] == kind]

        def one(i, kind):
            j, = find(i, kind)
            return j

        # Point attacks backwards to stages already in scope. This avoids
        # accidental rejections for forward or cyclic graph edges.
        old = find('actor-0-articulation', AP.EVIDENCE)
        current = find('actor-1-articulation', AP.EVIDENCE)
        self.assertEqual(len(old), len(current))
        self.assertEqual(len(current), len(T.pose_slots()))
        ev, prior, other = current[-1], current[0], old[0]
        first, second = find(ev, AP.LAYER)
        pair = find(ev, PR.RENDER_MASK, guarded=True)
        self.assertEqual(len(pair), 2)
        mask, sibling = sorted(pair, key=lambda i: one(i, AP.LAYER) != first)
        assembly, foreign = one(ev, AP.JOBS), one(other, AP.JOBS)
        picture, observation = one(ev, AP.PICTURE), one(ev, AP.OBS)
        raster = one(picture, PR.PLAN)
        observer = one(observation, AO.JOB)
        proof, other_proof = find(observation, AO.AMODAL_PROOF)
        amodal, other_amodal = find(ev, AO.AMODAL)
        source, other_source = one(proof, AO.AMODAL_SOURCE), one(other_proof, AO.AMODAL_SOURCE)
        packet_root = one(source, AMI.PACKET)
        self.assertFalse(Path(out[owner[packet_root]][0]['path']).exists())
        self.assertEqual(one(mask, AP.LAYER), first)
        self.assertEqual(one(sibling, AP.LAYER), second)
        self.assertEqual(one(proof, AP.LAYER), first)
        self.assertEqual(one(proof, AO.AMODAL), amodal)
        self.assertEqual(one(amodal, AMI.PACKET), packet_root)
        self.assertEqual(len(find(ev, AO.VISIBLE)), 1)

        def refused_cli(changed):
            def encode(env):
                return dict(pin=env['pin'], raw_utf8=env['raw'].decode('utf-8'))
            inputs = {k: encode(v) for k, v in packet.items() if k != 'adoptions'}
            inputs['adoptions'] = [encode(e) for e in packet['adoptions']]
            request = dict(format=T.SP.REQUEST_FORMAT, source_event='inert-event',
                           current_pins=pins, inputs=inputs)
            p = R.F.ref(home, 'wrong-graph.json', changed)
            q = R.F.ref(home, 'continuation.json', request)
            output = home / 'refused-next.json'
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                rc = R.F.APP.main(['continue-scene', '--project', p['path'], '--project-sha256', p['sha256'],
                                  '--request', q['path'], '--request-sha256', q['sha256'], '--output', str(output)])
            self.assertEqual(rc, 2, err.getvalue())
            self.assertIn('REFUSED', err.getvalue())
            self.assertFalse(output.exists())

        def check(name, *edits, cli=False):
            with self.subTest(fault=name):
                # Keep untouched stage objects shared. Only the small number
                # of targeted descriptors differ from the known-valid graph.
                replacements = {}
                for target, before, after, field in edits:
                    sid = owner[target]
                    st = replacements.setdefault(sid, deepcopy(by[sid]))
                    if before is not None:
                        st[field].remove(before)
                        st['needs'].remove(owner[before])
                    if after is not None:
                        st[field].append(after)
                        st['needs'].append(owner[after])
                changed = dict(graph, stages=[replacements.get(st['id'], st) for st in graph['stages']])
                T.PC.project_structure(changed, T.RUN.PL.POLICY, ROOT, home)
                with self.assertRaises(ValueError):
                    T.continuation(changed, home, packet, pins)
                if cli:
                    refused_cli(changed)

        def edge(target, before, after=None):
            return target, before, after, 'inputs'

        def guard(target, before, after=None):
            return target, before, after, 'guard_inputs'

        prev_layer = find(prior, AP.LAYER)[0]
        prev_mask = find(prior, PR.RENDER_MASK, guarded=True)[0]
        foreign_layer = find(other, AP.LAYER)[0]
        foreign_mask = find(other, PR.RENDER_MASK, guarded=True)[0]
        check('missing mask', guard(ev, mask))
        check('renderer selected as evidence', guard(ev, mask), edge(ev, None, mask))
        check('missing evidence layer', edge(ev, first))
        check('dropped layer and guard', edge(ev, first), guard(ev, mask))
        check('reused earlier mask', guard(ev, mask, prev_mask))
        check('foreign mask', guard(ev, mask, foreign_mask))
        check('two masks use one layer', edge(sibling, second, first))
        check('bijective but wrong layer identities', edge(mask, first, second), edge(sibling, second, first), cli=True)
        check('extra masked layer', edge(mask, None, second))
        check('wrong mask picture', edge(mask, picture, one(prior, AP.PICTURE)))
        check('wrong mask plan', edge(mask, raster, one(prev_layer, PR.PLAN)))
        check('earlier layer used in picture', edge(picture, first, prev_layer))
        check('other actor layer used in observer job', edge(observer, first, foreign_layer))
        check('foreign evidence layer and guard', edge(ev, first, foreign_layer), guard(ev, mask, foreign_mask))
        component = one(first, 'component-materialized')
        check('missing materialized component', edge(first, component))
        check('other actor component', edge(first, component, one(foreign_layer, 'component-materialized')))
        calibrations = find(raster, PR.CAL)
        check('missing calibrations', *(edge(raster, i) for i in calibrations))
        check('other actor calibration', edge(raster, calibrations[0], find(one(foreign_layer, PR.PLAN), PR.CAL)[0]))
        check('other pose observation', edge(ev, observation, one(prior, AP.OBS)))
        check('missing independent proof', edge(observation, proof))
        check('wrong independent layer', edge(proof, first, second))
        check('substituted amodal proof mask', edge(other_proof, other_amodal, amodal))
        check('substituted amodal source', edge(other_proof, other_source, source))
        check('reused independent packet', edge(other_source, one(other_source, AMI.PACKET), packet_root),
              edge(other_amodal, one(other_amodal, AMI.PACKET), packet_root))
        for target in (ev, first, mask, picture, raster, observer, calibrations[0]):
            kind = pins[target]['kind']
            check('missing assembly for ' + kind, edge(target, assembly))
            check('foreign assembly for ' + kind, edge(target, assembly, foreign))
            check('second assembly for ' + kind, edge(target, None, foreign))

        # Keep matching draws on each mask/layer pair. A pair can still
        # belong to the wrong actor or repeat the other unit within a pose.
        for source_layer in (foreign_layer, first):
            with self.subTest(relabel=source_layer):
                labels = out[owner[source_layer]][0]['draws']
                changed = deepcopy(graph)
                for st in changed['stages']:
                    if st['id'] in {owner[second], owner[sibling]}:
                        st['makes'][0]['draws'].update({k: labels[k] for k in ('actor', 'side', 'part')})
                T.PC.project_structure(changed, T.RUN.PL.POLICY, ROOT, home)
                with self.assertRaises(ValueError):
                    T.continuation(changed, home, packet, pins)

        for missing in (first, mask, picture, raster, observer, proof, source, packet_root, assembly):
            with self.subTest(missing_pin=pins[missing]['kind']):
                reduced = dict(pins)
                del reduced[missing]
                result = T.continuation(graph, home, packet, reduced)
                self.assertIsNone(result['project'])
                self.assertEqual(result['requests'], [])
                self.assertEqual(result['status'], 'HOLD_MISSING_EXACT_PREREQUISITES')


if __name__ == '__main__':
    unittest.main()
