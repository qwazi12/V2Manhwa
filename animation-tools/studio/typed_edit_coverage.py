"""One signed typed scene's editorial scope for obligations.generate.

Read shot transitions as debt. Only the two registered plan timing checks
are run here. Film continuity, panels, drawing and camera evidence stay owed.
"""
from fractions import Fraction

from gates import timeline as TL
from grey3d.motion3_clock import MotionClock
from motion import worker as W
from plan import schema as X, story_scene_assembly as SA

CHECKER = 'gates/timeline.py'
CHECKS = {'TL-03': 'check_plan', 'TL-05': 'check_rows'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def roster(plan):
    """Every authored opening or cut, in its exact source and export window."""
    need(plan['format'] == X.FORMAT and plan['status'] == 'COMPLETE'
         and not plan['unresolved'] and plan['source']['kind'] == 'text'
         and len(plan['places']) == 1 and 'transitions' not in plan,
         'one unambiguous complete typed scene required')
    need(plan['plan_sha256'] == X.sha({k: v for k, v in plan.items() if k != 'plan_sha256'}),
         'changed typed scene plan')
    t = plan['timing']
    frames = t['frames']
    need(type(frames) is int and frames > 0 and t['samples_n'] == frames + 1
         and t['hz'] == plan['fps'] == [24, 1] and plan['seconds'] == frames / 24,
         'wrong typed authoring clock')
    clock = MotionClock(Fraction(240), frames * 10 + 1)
    result = []
    cursor = 0
    previous = None
    for n, s in enumerate(plan['shots']):
        i = s['id']
        a, b = s['f']
        need(i == f'{n + 1:02d}' and type(a) is type(b) is type(s['start_i']) is int
             and cursor == s['start_i'] == a < b and not {'t','i','sec','sec_authored'} & s.keys(),
             'missing, reordered or ambiguous typed shot')
        need(s.get('transition') == ('cut' if n else 'opening image'),
             'missing or unsupported typed shot transition')
        window = SA.bound(a, b, clock, SA.RATES)
        tick = window['native_range'][0]
        result.append(dict(id='transition/' + i, shot=i, previous=previous,
                           transition=s['transition'], i=[tick, tick], window=window))
        previous, cursor = i, b
    need(cursor == frames, 'incomplete typed shot coverage')
    return result


def _measure(shots, rate):
    """Keep raw checker results. Reject every missing, uncertain or extra row."""
    total = shots[-1]['f'][1]
    durations = [dict(id=s['id'], sec=float(s['t'][1] - s['t'][0])) for s in shots]
    checks = {}
    for rule, rows in (('TL-03', TL.check_plan(shots, rate)),
                       ('TL-05', TL.check_rows(durations, rate))):
        need(len(rows) == 1 and rows[0]['rule'] == rule and rows[0]['shot'] == 'all'
             and rows[0]['verdict'] == 'PASS' and rows[0]['frames'] == [0, total],
             f'{rule} missing or unsuccessful at {rate} fps')
        checks[rule] = rows[0]
    return checks


def measure(transitions):
    """Judge joins on the whole plan AND each shot in isolation at every rate."""
    out = {}
    for rate in SA.RATES:
        shots = [dict(id=r['shot'], f=r['window']['exports'][str(rate)],
                      t=[Fraction(*q) for q in r['window']['time']]) for r in transitions]
        row = dict(roster=_measure(shots, rate), shots={})
        for s in shots:
            a, b = s['f']
            row['shots'][s['id']] = _measure([dict(s, f=[0, b-a])], rate)
        out[str(rate)] = row
    return out


def _findings(transitions, pin, registry, raw, audit):
    """Bind exact item results to their current plan, never a film or review."""
    from findings import shaped
    checks = measure(transitions)
    audit['measurements'] = checks
    digest = X.sha(audit)
    out = []
    for rule, fn in CHECKS.items():
        name = 'timeline/' + rule
        registered = registry.by_id[name]
        need(registered['checker'] == CHECKER + ':' + fn
             and registered['version'] == TL.RULES and registered['inputs'] == ['plan']
             and registered['applies_to'] == ['shot'], 'registered timing scope changed')
        for r in transitions:
            i = r['shot']
            # Never overwrite or hide a pre-existing result, even a failed one.
            if any(f.get('entity') == i and f.get('rule') in (rule, name) for f in raw):
                continue
            results = [checks[str(rate)]['shots'][i][rule] for rate in SA.RATES]
            out.append(dict(rule=name, entity=i, shot=i, frames=r['window']['plan_frames'],
                            unit='item', units=[i], verdict=results[0]['verdict'],
                            expected=[x['expected'] for x in results],
                            observed=[x['observed'] for x in results],
                            evidence=dict(kind='measured', source='current typed plan frames, complete roster and single shot at every delivery rate',
                                          audit_sha256=digest, rates=list(SA.RATES))))
    return shaped(out, pin, CHECKER, TL.RULES)


def _proof(m, project, pack, policy, projection, raw, inputs, scene, i):
    import gateset as GS
    from studio import media_authority as MA, scene_production_roles as SRS
    from series import original_source_record as OR
    a = m.d['artifacts'][i]
    need(m.project == project['name'] and m.d['source']['origin'] == OR.ORIGIN
         and m.source_ok() and scene['source_event'] == m.d['source']['event'],
         'current original source grant missing')
    need(inputs and any(i == j or i in m._upstream(j) for j in inputs),
         'ordinary plan outside selected inputs')
    lane, = scene['lanes']
    need(scene['roles']['plan'] == i == lane['plan_id'] and i in scene['file_ids']
         and scene['canonical_scenes'] == [scene['scene']] == [lane['scene']]
         and lane['source_event'] == scene['source_event'], 'foreign scene plan')
    D = SRS.NRS.declarations(project)
    OP = SRS.OP
    stage, output = SRS.scoped_declaration(D, i, OP.MODE, OP.WORKER, OP.KIND, OP.declaration(i))
    need(SRS.mode(stage) == OP.MODE and SRS.semantic(m, i) == {lane['runtime']['id']}
         and not SRS.semantic(m, i, True), 'foreign ordinary plan producer')
    pin = SRS.NRS.declared_current(m, pack['files'], i, D[i])
    need(pin == lane['roles']['plan'] == lane['plan'] and a['draft'] is False,
         'stale ordinary plan')
    gates = policy['gates'][OP.KIND]
    bound = dict(artifact=i, version=a['version'], fingerprint=a['fp'], sha256=a['sha256'])
    need(gates == GS.CK.POLICY['gates'][OP.KIND] and set(gates) == {'plan'}
         and GS.routed(OP.KIND, 'plan')[0] is GS.CSR.plan_gate
         and projection['owned'][i] == dict(id=i, kind=OP.KIND, mode=OP.MODE,
             gate_versions=gates, version=a['version'], fingerprint=a['fp'], sha256=a['sha256']),
         'wrong current policy or plan authority')
    with MA.stage_scope(m, project, OP.MODE, output):
        data = m.file(i).read_bytes()
        need(data == W.canon(pack['plan']) and W.sha(data) == a['sha256'] == lane['plan_raw_sha256']
             and lane['plan_sha256'] == pack['plan']['plan_sha256'], 'foreign plan bytes')
    wit = GS.witness(m)
    args = (i, a['version'], a['fp'], 'plan', gates['plan'])
    need(not m.problems([i], policy) and not m.unwitnessed([i], policy, wit)
         and wit(*args) == 'PASS', 'current plan witness missing')
    witnesses = GS.witness_rows(m, *args)
    keys = []
    for rule in ('TSOP-01', 'PLN-13', 'PLN-14'):
        f, = [q for q in raw if q.get('rule') == rule and q.get('evidence', {}).get('artifact') == i]
        need(f['gate'] == 'plan' and f['verdict'] == 'PASS' and not f.get('not_run')
             and f['entity'] == (i if rule == 'TSOP-01' else 'plan')
             and f['evidence']['kind'] == 'measured' and f in projection['policy_rows']
             and {k:v for k,v in f.items() if k not in ('gate','not_run')} in witnesses,
             'missing exact current ' + rule)
        keys.append(f['key'])
    return bound, keys


def current(m, project, pack, policy, projection, raw, registry, inputs):
    """Isolated view for obligation generation only. Never edit a sealed plan."""
    from studio import scene_production_roles as SRS
    scene = pack.get('native_role_selection') or {}
    i = (pack.get('artifacts') or {}).get('plan')
    if (not i or scene.get('format') != SRS.RULES or scene.get('scope') != 'local-construction'
            or scene.get('origin') != 'typed-original' or len(scene.get('canonical_scenes', [])) != 1):
        return pack, [], {}
    try:
        pin, keys = _proof(m, project, pack, policy, projection, raw, inputs, scene, i)
        plan = pack['plan']
        transitions = roster(plan)
        exports = {k: span[1] for k, span in transitions[-1]['window']['exports'].items()}
        frames = plan['timing']['frames']
        need(scene['clock'] == dict(plan_fps=24, native_hz=240, plan_frames=frames,
                                    native_samples=frames * 10 + 1, exports=exports),
             'scene clock differs from shot windows')
        audit = dict(plan=pin, scene=scene['scene'], source_event=scene['source_event'],
                     witness_keys=keys, transitions=transitions, production_release=False)
        rows = _findings(transitions, pin, registry, raw, audit)
        need(m.source_ok(), 'source or plan changed during timing replay')
        return dict(pack, plan=dict(plan, transitions=transitions)), rows, audit
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError) as exc:
        # Keep the original ledger including the missing-transition blocker.
        return pack, [], dict(hold=str(exc)[:240], production_release=False)
