"""Read-only Git checks for studio work evidence. No tests or project stages run."""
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
        paths.update(('studio/finish_list.py', 'studio/finish_evidence.py', 'studio/integration_audit.py',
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


def check_review(history, review, stage, commit):
    need(type(review) is dict and set(review) == {'number', 'commit', 'handoff'}
         and type(review['number']) is int and review['number'] > 0
         and review['commit'] == commit, 'exact independent review required')
    text = history.review(review['handoff'])
    sections = [s for s in re.split(r'(?m)^## ', text) if s.startswith('Review %d:' % review['number'])]
    verdict = rf'(?im)^\**Verdict:\s*\**PASS for Stage {stage} at (?:exactly )?`?{commit}`?(?:\.|\s|\*|$)'
    need(len(sections) == 1 and re.search(verdict, sections[0]), 'no matching Claude PASS')


def states(rows, evidence, history=None):
    history = history or History()
    result = {}
    for key, proof in evidence.items():
        need(key in rows, 'unknown item ' + key)
        row = rows[key]
        need(type(proof) is dict and proof.get('state') in ('built', 'verified'), 'missing work evidence')
        verified = proof['state'] == 'verified'
        fields = {'state', 'commit', 'test', 'result', 'files'}
        need(set(proof) == (fields | {'review'} if verified else fields), 'incomplete or extra evidence')
        sha, cmd, counts = proof['commit'], proof['test'], proof['result']
        history.require_ancestor(sha)
        need(type(cmd) is str and COMMAND.fullmatch(cmd), 'exact source suite command required')
        suites = cmd.split()[3:]
        need(len(set(suites)) == len(suites) and type(counts) is dict
             and set(counts) == {'exit', 'passed', 'total'}
             and all(type(n) is int for n in counts.values())
             and counts['exit'] == 0 and counts['passed'] == counts['total'] >= len(suites),
             'complete passing suite result required')
        if verified:
            need(not key.startswith('held/'), 'policy still holds this check')
            check_review(history, proof['review'], row['stage'], sha)
        tests = {'regress/' + suite.removesuffix('.py') + '.py' for suite in suites}
        need(key != 'milestone/inventory' or 'regress/finish_list.py' in tests,
             'inventory evidence must include the inventory suite')
        for test in tests:
            need(history.git('cat-file', '-e', sha + ':animation-tools/' + test).returncode == 0,
                 'test missing at exact evidence commit')
        paths = paths_for(key, row, proof, suites)
        result[key] = proof['state'] if history.current(sha, paths) else 'open'
    return result
