"""One-scene static inventory at the unsigned local-plan boundary.

Count contract declarations, never approvals or successful worker runs.
Structural refusal here is not evidence of a particular planner attempt.
The earlier unsigned metadata census remains a separate measurement.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio'), str(ROOT/'character'), str(ROOT/'regress')]
from regress import typed_resume_scope as T
from studio import department_work_roster as DW, studio_app as APP

PC = T.PC
SUMMARY = []


def inventory(report, required, project):
    """One producer cannot account for two roles. Count many-stage roles once."""
    rules = {r['id']: r for r in report['canonical_roles']}
    PC.need(len(rules) == len(report['canonical_roles']) and required <= rules.keys(),
            'duplicate or missing contract role')
    stages = {s['id']: s for s in project['stages']}
    owners = {}
    offered = defaultdict(list)
    for row in report['bound_rows']:
        key, sid = row['role'], row['stage']
        PC.need(key in rules and sid in stages and sid not in owners, 'foreign or reused stage')
        PC.need(row['rate'] == rules[key]['rate'] and
                row['department'] == rules[key]['department'],
                'different department or rate')
        wrong = row['department'] != stages[sid]['department']
        PC.need(wrong == any(f['role']==key and f['stage']==sid and f['code']=='WRONG_DEPARTMENT'
                             for f in report['structural_faults']),
                'unreported or inconsistent wrong department')
        owners[sid] = key
        offered[key].append(sid)
        PC.need(rules[key]['many'] or len(offered[key]) == 1, 'duplicate singleton')
    missing = {r['role'] for r in report['structural_faults'] if r['code'] == 'MISSING_ROLE'}
    mandatory = {k for k, r in rules.items() if not r['optional']}
    PC.need(mandatory <= required and mandatory - offered.keys() == missing,
            'unexplained missing role or contradictory declaration')

    def reasons(rows):
        result = defaultdict(set)
        for r in rows:
            for key in (r['role'], owners.get(r['stage'])):
                if key in required:
                    result[key].add(r['code'])
        return result

    faults = reasons(report['structural_faults'])
    holds = reasons(report['holds'])
    groups = {state: [] for state in ('declared', 'held', 'refused', 'unreached')}
    for key in sorted(required):
        state = ('unreached' if key not in offered else 'refused' if key in faults
                 else 'held' if key in holds else 'declared')
        groups[state].append(key)
    return groups, rules, faults, holds


def blockers(groups, rules):
    """Rank open roles by open descendants on mandatory edges only."""
    pending = set(groups['unreached'] + groups['refused'] + groups['held'])
    edges = {key: set(r['direct'] + r['ancestors'] + r['guard_direct']) & pending
             for key, r in rules.items() if key in pending}
    reach = PC.closure(pending, edges)
    impact = Counter(k for parents in reach.values() for k in parents)
    return sorted(impact.items(), key=lambda item: (-item[1], item[0]))


class Tests(unittest.TestCase):
    def test_unsigned_scene_declaration_inventory(self):
        from gateset import ROUTES
        home, project, scope, _, _ = T.fixture(self)
        scene, = scope[T.TP.B.FIELD]
        self.assertEqual(scope['rates'], [24, 48, 60])
        self.assertEqual(PC.rates_of(project), scope['rates'])
        self.assertEqual(scope['render_mode'], 'ordinary-prop')
        self.assertEqual(scope['source_mode'], 'typed-text')
        report = PC.examine(PC.canon(project), PC.canon(scope), PC.digest(scope),
                            policy=T.R.RUN.PL.POLICY, routes=ROUTES, root=ROOT, home=home)
        self.assertEqual(report['project_sha256'], scope['project_sha256'])
        self.assertIsNone(report['current_actor_design_scope'])
        self.assertIsNone(report['current_blank_cel_scope'])
        self.assertFalse(report['production_ready'])
        self.assertIsNone(report['contract'])

        # Preserve every original obligation, including conditionally mandatory
        # work as in setup_shortfall, plus the replayed shared contract roles.
        base = PC.requirements(**{k: scope[k] for k in (
            'cast', 'rates', 'character_mode', 'render_mode', 'environment_mode',
            'sound_mode', 'audio_mode', 'source_mode')})
        entry = T.F.load(dict(path=home/'setup-entry-report.json'))
        orders = PC.strict(APP.ref(entry['outputs']['department-orders.json'], home))
        order, = orders['scenes']
        self.assertEqual(order['scene'], scene['scene'])
        self.assertFalse(orders['execution_authorized'])
        original = {k for k, r in base.items() if not r.optional}
        original.update(PC.ordinary_prop_chain_missing({}, scope['render_mode']))
        original.update(r['role'] for r in order['orders'] if r['applicable'] and
                        r['role'] in DW.TURN_ROLES | DW.SEAT_ROLES)
        added = {r['id'] for r in report['canonical_roles'] if not r['optional']} - base.keys()
        required = original | added
        groups, rules, faults, holds = inventory(report, required, project)
        self.assertCountEqual([k for names in groups.values() for k in names], sorted(required))
        self.assertTrue(added)
        self.assertFalse(any(r['code']=='WRONG_DEPARTMENT' for r in report['structural_faults']))
        self.assertEqual(next(s['department'] for s in project['stages'] if s['id']=='src-department-profile'),
                         'planning')
        self.assertIn('source', groups['declared'] + groups['held'])
        who, = scope['cast']
        self.assertIn('design-pack@'+who, groups['unreached'])
        self.assertIn('MISSING_DIRECT_INPUT', faults['design-observation@'+who])
        self.assertIn('design-observation@'+who, groups['refused'])
        by_rate = {}
        for rate in (None, 24, 48, 60):
            counts = {state: sum(rules[k]['rate'] == rate for k in keys)
                      for state, keys in groups.items()}
            self.assertGreater(sum(counts.values()), 0)
            by_rate[str(rate) if rate else 'shared'] = counts
        self.assertEqual(sum(sum(row.values()) for row in by_rate.values()), len(required))

        rows = report['bound_rows']
        with self.assertRaisesRegex(ValueError, 'different department or rate'):
            altered = [dict(rows[0], rate=0), *rows[1:]]
            inventory(dict(report, bound_rows=altered), required, project)
        with self.assertRaisesRegex(ValueError, 'reused stage'):
            inventory(dict(report, bound_rows=rows + [rows[0]]), required, project)
        with self.assertRaisesRegex(ValueError, 'unexplained missing'):
            inventory(dict(report, bound_rows=[r for r in rows if r['role'] != 'source']),
                      required, project)

        correct = next(r for r in rows if not any(f['role']==r['role'] and f['code']=='WRONG_DEPARTMENT'
                                                    for f in report['structural_faults']))
        altered = dict(project,stages=[dict(s,department='forged') if s['id']==correct['stage']
                                        else s for s in project['stages']])
        with self.assertRaisesRegex(ValueError, 'unreported or inconsistent'):
            inventory(report,required,altered)
        impact = blockers(groups, rules)
        self.assertTrue(impact)
        print(json.dumps(dict(groups=groups, by_rate=by_rate, projected_extra=sorted(added), impact=impact,
                              faults={k: sorted(v) for k, v in faults.items()},
                              holds={k: sorted(v) for k, v in holds.items()}), sort_keys=True))
        SUMMARY.append(f'One scene at 24, 48 and 60 fps, unsigned static roles only: base={len(original)} '
                       f'extra={len(added)} total={len(required)} ' +
                       ' '.join(f'{k}={len(v)}' for k, v in groups.items()))
        SUMMARY.append('Refused roles '+', '.join(groups['refused']))
        print('Open descendants: ' + ', '.join(f'{k}={n}' for k, n in impact[:3]))
        codes = Counter(r['code'] for r in report['structural_faults'])
        SUMMARY.append('All structural faults: ' + ', '.join(f'{k}={n}' for k, n in codes.most_common(4)))


if __name__ == '__main__':
    result = unittest.main(verbosity=2, exit=False).result
    if result.wasSuccessful():
        for line in SUMMARY:
            print(line)
    sys.exit(0 if result.wasSuccessful() else 1)
