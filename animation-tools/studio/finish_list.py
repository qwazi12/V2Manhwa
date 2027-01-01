"""Build FINISH-LIST.json from studio definitions. Run python3 studio/finish_list.py --write."""
import argparse
import ast
import collections
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import integration_audit as audit, finish_evidence as evidence, finish_baseline as baseline
from studio import scene_production_roles as scene
from studio import chapter_visual_requests as visual
from studio import chapter_pipeline_requests as chapter
from studio import chapter_state_requests as world
from studio import chapter_environment_requests as environment
from regress.ci_source import is_helper

OUTPUT = ROOT / 'FINISH-LIST.json'
OWNERS = ('Lead', 'Setup', 'Scenes', 'Full story', 'Review', 'Lead', 'Scenes', 'Tester')
WORK = (
    ('inventory', 'Rebuild the complete work list from source'),
    ('automatic-setup', 'Derive work orders and stages from two unrelated approved plans'),
    ('scene-completion', 'Complete one and several scenes through the ordinary runner'),
    ('story-join', 'Enforce scene, cue and frame coverage at every delivery rate'),
    ('independent-review', 'Require qualified independent reviews and exact owner groups'),
    ('one-command', 'Resume, retry affected work up to three times and check release'),
    ('remaining-checks', 'Verify or agree a named replacement for each held check'),
    ('closure', 'Register or retire tests, reconcile documentation and audit the clean tree'),
)


def profiles(mods):
    """Include independent supplied-world profiles. Fail on any broken valid contract."""
    pc = mods['PC']
    for audio, sound, character, render in itertools.product(
            audit.AUDIO, audit.SOUND, audit.CHARACTER, mods['OPT'].MODES):
        if character == 'supplied' and render == 'ordinary-prop':
            continue
        envs = [pc.environment_profile(character, render)]
        if character != 'supplied' and render in ('bloodshot', 'optical'):
            envs.append('supplied-source')
        for env in envs:
            key = '/'.join((audio, sound, character, render, env))
            yield key, pc.requirements('chapter-package', audio, ['{actor}'],
                                       list(pc.RATES), sound, character, render, env)


def suite_files(root):
    """Read test source as text only. Account for executable scripts too."""
    for path in sorted(root.rglob('*.py')):
        rel = path.relative_to(root)
        if set(rel.parts) & {'.git', '__pycache__', 'out'}:
            continue
        if path.name.startswith('test_') or path.name.endswith('_test.py'):
            yield rel.as_posix()
        elif rel.parts[0] == 'regress' and rel.as_posix() != 'regress/ci_source.py':
            tree = ast.parse(path.read_bytes(), filename=rel.as_posix())
            # Definition-only tests still count when CI considers them helpers.
            if not is_helper(tree, '') or any(
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and
                node.name.startswith('test_') or isinstance(node, ast.ClassDef) and
                any(ast.unparse(base).split('.')[-1] == 'TestCase' for base in node.bases)
                for node in ast.walk(tree)
            ):
                yield rel.as_posix()


def department_stage(dept):
    if dept in ('intake', 'planning', 'character-design'):
        return 1
    if dept == 'final':
        return 3
    if dept in ('quality', 'visual-qc'):
        return 4
    return 2


def local_roles(module, function, arg):
    """Follow literal role keys at the local declaration sites without executing them."""
    tree = ast.parse(Path(module.__file__).read_bytes())
    return sorted({call.args[arg].value for call in ast.walk(tree)
                   if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                   and call.func.id == function and len(call.args) > arg
                   and isinstance(call.args[arg], ast.Constant)})


def build():
    mods = audit._mods()
    pc, policy = mods['PC'], mods['PL'].POLICY
    rows = {}

    def add(category, key, stage, **details):
        name = category + '/' + key
        if name in rows:
            raise ValueError('duplicate inventory item ' + name)
        rows[name] = dict(owner=OWNERS[stage], stage=stage, state='open', **details)

    for stage, (key, goal) in enumerate(WORK):
        add('milestone', key, stage, goal=goal)
    variants = collections.defaultdict(lambda: collections.defaultdict(list))
    names = []
    for profile, roles in profiles(mods):
        names.append(profile)
        for key, role in roles.items():
            spec = (role.department, role.mode, role.optional, role.rate, role.kinds, role.workers)
            variants[key][spec].append(profile)
    # Intern repeated sets of profile names for readable changes in version control.
    groups = sorted({tuple(group) for options in variants.values() for group in options.values()})
    refs = {group: 'p%02d' % index for index, group in enumerate(groups)}
    for key, options in variants.items():
        items = []
        for (dept, mode, optional, rate, kinds, workers), selected in options.items():
            items.append(dict(department=dept, mode=mode, optional=optional, rate=rate,
                              kinds=dict(kinds), workers=list(workers), profiles=refs[tuple(selected)]))
        add('role', key, min(department_stage(item['department']) for item in items), variants=items)

    # Per-scene and whole-story selectors impose extra roles outside the contract.
    for key, (kind, gate, worker, mode) in scene.role_types(scene.CH.ORIGIN).items():
        add('scene', key, 2, kind=kind, gate=gate, worker=worker, mode=mode)
    for key, kind in (visual.EVIDENCE_ROLES | visual.MANY_ROLES).items():
        add('visual', key, 2, kind=kind, many=key in visual.MANY_ROLES)
    for key in chapter.FIELDS:
        add('continuation', key, 1)
    for key in world.FIELDS:
        add('world-input', key, 2, kinds=sorted(world.LISTS.get(key, ())))
    for key in local_roles(world, 'a', 0):
        add('world', key, 2)
    for key, kind in environment.EVIDENCE_ROLES.items():
        add('environment-input', key, 2, kind=kind)
    for key in local_roles(environment, 'add', 1):
        add('environment', key, 2)
    global_modes = scene.GLOBAL_SOURCE_MODES | scene.GLOBAL_WHOLE_MODES
    modes = global_modes | scene.CHAPTER_LOCAL_AUDIO_MODES
    run = mods['RUN']
    workers = {value for key, value in vars(run).items()
               if key.startswith('CHAPTER_') and key.endswith('_WORKER')}
    for worker, args in audit.runner_workers(run).items():
        for arg in args:
            mode = audit.effective_mode(run, worker, arg)
            if worker in workers or 'chapter-' in mode or mode in modes:
                if modes.setdefault(mode, worker) != worker:
                    raise ValueError('conflicting worker for ' + mode)
    # An unconnected constant is still an obligation, even without a worker.
    for label, value in vars(run).items():
        if label.startswith('CHAPTER_') and label.endswith(('_MODE', '_MODES')):
            for mode in ([value] if isinstance(value, str) else value):
                modes.setdefault(mode, None)
    for key, worker in modes.items():
        stage = 3 if key in global_modes else 1 if worker and worker.startswith(('series/', 'assets/', 'plan/')) else 2
        add('coordinator', key, stage, worker=worker)

    uses = collections.defaultdict(list)
    for kind, gates in policy['gates'].items():
        for gate, version in (gates or {}).items():
            uses[gate].append(kind)
            if str(version).startswith('not-'):
                add('held', kind + '/' + gate, 6, version=version)
    for gate in set(policy['human']) | pc.OWNER_FLOOR | pc.REVIEWER_FLOOR:
        floor = 'owner' if gate in pc.OWNER_FLOOR else 'reviewer' if gate in pc.REVIEWER_FLOOR else None
        add('signoff', gate, 4, role=policy['human'].get(gate), required_role=floor,
            kinds=sorted(uses[gate]))
    registered = {Path(p).as_posix() for p in mods['REG'].SUITES.values() if isinstance(p, str)}
    for path in set(suite_files(ROOT)) - registered:
        add('unregistered', path, 7)
    for key, state in evidence.states(rows, evidence.read()).items():
        rows[key]['state'] = state
    return dict(format='studio-finish-list-1', rates=list(pc.RATES), profiles=sorted(names),
                profile_groups={ref: list(group) for group, ref in refs.items()},
                items=dict(sorted(rows.items())))


def serialize(data):
    return json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='replace the generated FINISH-LIST.json')
    parser.add_argument('--reductions-since', help='full prior stage commit to compare before handoff')
    args = parser.parse_args()
    data = build()
    record = baseline.check(data["items"], audit._mods()["REG"].SUITES, args.write)
    if args.reductions_since:
        print(serialize(baseline.since(args.reductions_since,data)),end='')
        if not args.write:
            return
    if args.write:
        baseline.BASE.write_text(serialize(record), encoding="utf-8")
        OUTPUT.write_text(serialize(data), encoding='utf-8')
        print(dict(collections.Counter(key.split('/')[0] for key in data['items'])))
    else:
        print(serialize(data), end='')


if __name__ == '__main__':
    main()
