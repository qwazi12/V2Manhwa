"""Read-only Git checks for studio work evidence. No tests or project stages run."""
import ast
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / 'FINISH-EVIDENCE.json'
REVIEWS = 'refs/remotes/origin/claude/reviews'
SHA = re.compile('[0-9a-f]{40}')
COMMAND = re.compile(r'python3 regress/ci_source\.py --only(?: [a-zA-Z0-9_-]+(?:\.py)?)+')
DEFINITIONS = {
    'role': ('production_contract', 'native_character_contract', 'optical_profile'),
    'scene': ('scene_production_roles', 'chapter_scene_production_roles'),
    'coordinator': ('run', 'department_graph', 'scene_production_roles'),
    'visual': ('chapter_visual_requests',),
    'environment': ('chapter_environment_requests',),
    'environment-input': ('chapter_environment_requests',),
    'world': ('chapter_state_requests',),
    'world-input': ('chapter_state_requests',),
    'continuation': ('chapter_pipeline_requests', 'chapter_registered_continuation'),
    'held': ('policy', 'gateset'),
    'signoff': ('policy', 'production_contract', 'manifest', 'signer'),
    'unregistered': ('registry',),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, 'duplicate work evidence key ' + key)
        result[key] = value
    return result


def read():
    data = json.loads(FILE.read_text(encoding='utf-8'), object_pairs_hook=unique)
    need(type(data) is dict and set(data) == {'format', 'items'}
         and data['format'] == 'studio-finish-evidence-1' and type(data['items']) is dict,
         'expected a studio evidence map')
    return data['items']


class History:
    def git(self, *args):
        return subprocess.run(['git', '--no-optional-locks', *args], cwd=ROOT, check=False,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def require_ancestor(self, sha, branch='HEAD'):
        need(type(sha) is str and SHA.fullmatch(sha) and
             self.git('merge-base', '--is-ancestor', sha, branch).returncode == 0,
             'exact commit missing from ' + branch + ' history')

    def review(self, sha):
        self.require_ancestor(sha, REVIEWS)
        result = self.git('show', sha + ':animation-tools/CLAUDE-HANDOFF.md')
        need(result.returncode == 0, 'missing Claude handoff at review commit')
        return result.stdout.decode('utf-8')

    def current(self, sha, paths):
        result = self.git('ls-tree', '-r', '--name-only', '-z', sha, '--', *paths)
        need(result.returncode == 0, 'cannot read tested source tree')
        previous = set(result.stdout.decode().split('\0')) - {''}
        if previous != set(paths):
            return False
        result = self.git('diff', '--no-ext-diff', '--quiet', sha, '--', *paths)
        need(result.returncode in (0, 1), 'cannot compare evidence with current files')
        return result.returncode == 0


def paths_for(key, row, proof, suites):
    category, name = key.split('/', 1)
    paths = {'studio/' + module + '.py' for module in DEFINITIONS.get(category, ())}
    paths.update('regress/' + suite.removesuffix('.py') + '.py' for suite in suites)
    if key == 'milestone/inventory':
        paths.update(('studio/finish_list.py', 'studio/finish_evidence.py', 'studio/finish_baseline.py', 'studio/integration_audit.py',
                      'studio/registry.py', 'studio/production_contract.py', 'studio/policy.py',
                      'studio/run.py', 'regress/finish_list.py'))
    if category == 'unregistered':
        paths.add(name)
    if row.get('worker'):
        paths.add(row['worker'])
    for variant in row.get('variants', []):
        paths.update(variant['workers'])
    extra = proof['files']
    need(type(extra) is list and extra and all(type(p) is str for p in extra)
         and len(set(extra)) == len(extra), 'exact supporting files required')
    paths.update(extra)
    for p in paths:
        path = PurePosixPath(p)
        need(re.fullmatch(r'[a-zA-Z0-9_./-]+', p) and path.parts and not path.is_absolute()
             and str(path) == p and all(not part.startswith('.') for part in path.parts)
             and p not in ('FINISH-LIST.json', 'FINISH-EVIDENCE.json'), 'invalid evidence path')
    return sorted(paths)


def review_section(history, review):
    text = history.review(review['handoff'])
    sections = [s for s in re.split(r'(?m)^## ', text) if s.startswith('Review %d:' % review['number'])]
    need(len(sections) == 1, 'missing or ambiguous Claude review')
    return sections[0]


def check_test(history, proof):
    sha, cmd, counts = proof['commit'], proof['test'], proof['result']
    history.require_ancestor(sha)
    need(type(cmd) is str and COMMAND.fullmatch(cmd), 'exact source suite command required')
    suites = cmd.split()[3:]
    names = {suite.removesuffix('.py') for suite in suites}
    need(len(names) == len(suites) and type(counts) is dict
         and set(counts) == {'exit', 'passed', 'total'}
         and all(type(n) is int for n in counts.values())
         and counts['exit'] == 0 and counts['passed'] == counts['total'] >= len(suites),
         'complete passing suite result required')
    note = proof['covers']
    need(isinstance(note, str) and ':' in note, 'name a test case and what it covers')
    case, why = note.split(':', 1)
    parts = case.split('.')
    need(len(parts) in (2, 3) and parts[0] in names and parts[-1].startswith('test_')
         and why.strip(), 'case must be in a cited suite')
    for name in names:
        path = 'regress/' + name + '.py'
        result = history.git('show', sha + ':animation-tools/' + path)
        need(result.returncode == 0, 'test missing at exact evidence commit')
        if name == parts[0]:
            nodes = ast.parse(result.stdout, filename=path).body
            if len(parts) == 3:
                nodes = [method for cls in nodes if isinstance(cls, ast.ClassDef)
                         and cls.name == parts[1] for method in cls.body]
            need(any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == parts[-1]
                     for n in nodes), 'test case absent from cited suite')
    return suites


def check_review(history, review, stage, commit):
    need(type(review) is dict and set(review) == {'number', 'commit', 'handoff'}
         and type(review['number']) is int and review['number'] > 0
         and review['commit'] == commit, 'exact independent review required')
    section = review_section(history, review)
    verdict = rf'(?im)^\**Verdict:\s*\**PASS for Stage {stage} at (?:exactly )?`?{commit}`?(?:\.|\s|\*|$)'
    need(re.search(verdict, section), 'no matching Claude PASS')


def states(rows, evidence, history=None):
    history = history or History()
    result = {}
    # Identical case records can cover many explicit per-rate or per-pose
    # roles. Reuse their Git reads only within this one inventory snapshot.
    checked, comparisons = {}, {}
    for key, proof in evidence.items():
        need(key in rows, 'unknown item ' + key)
        row = rows[key]
        need(type(proof) is dict and proof.get('state') in ('built', 'verified'), 'missing work evidence')
        verified = proof['state'] == 'verified'
        fields = {'state', 'commit', 'test', 'result', 'files', 'covers'}
        need(set(proof) == (fields | {'review'} if verified else fields), 'incomplete or extra evidence')
        sha = proof['commit']
        claim = json.dumps([sha, proof['test'], proof['result'], proof['covers']],sort_keys=True)
        if claim not in checked:
            checked[claim] = check_test(history, proof)
        suites = checked[claim]
        if verified:
            need(not key.startswith('held/'), 'policy still holds this check')
            check_review(history, proof['review'], row['stage'], sha)
        tests = {'regress/' + suite.removesuffix('.py') + '.py' for suite in suites}
        need(key != 'milestone/inventory' or 'regress/finish_list.py' in tests,
             'inventory evidence must include the inventory suite')
        paths = paths_for(key, row, proof, suites)
        # Worker and contract paths are resolved independently for every item.
        snapshot = sha, tuple(paths)
        if snapshot not in comparisons:
            comparisons[snapshot] = history.current(sha, paths)
        result[key] = proof['state'] if comparisons[snapshot] else 'open'
    return result
