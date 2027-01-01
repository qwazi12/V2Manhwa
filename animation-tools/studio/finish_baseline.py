"""Append-only work keys. Retirements are checked against the integration history."""
import ast
import json
import re

from studio import finish_evidence as evidence
from studio.finish_evidence import need

BASE = evidence.ROOT / 'FINISH-BASELINE.json'
FORMAT = 'studio-finish-baseline-1'
PROTECTED = {'held', 'signoff', 'role'}


def parse(raw):
    data = json.loads(raw, object_pairs_hook=evidence.unique)
    need(type(data) is dict and set(data) == {'format', 'keys', 'retired'}
         and data['format'] == FORMAT and type(data['keys']) is list
         and all(isinstance(k, str) and '/' in k for k in data['keys'])
         and data['keys'] == sorted(set(data['keys']))
         and type(data['retired']) is dict and set(data['retired']) <= set(data['keys']),
         'invalid inventory baseline')
    return data


def history_floor(history):
    """Include keys from before the baseline existed. Never rely only on HEAD."""
    shallow = history.git('rev-parse', '--is-shallow-repository')
    need(shallow.returncode == 0 and shallow.stdout.strip() == b'false', 'need full Git history')
    log = history.git('log', '--first-parent', '--format=%H', 'HEAD', '--',
                      'FINISH-LIST.json', BASE.name)
    need(log.returncode == 0 and log.stdout, 'missing inventory history')
    keys, retired, seen = set(), {}, set()
    for sha in log.stdout.decode().splitlines():
        listing = history.git('ls-tree', sha, '--', BASE.name, 'FINISH-LIST.json')
        need(listing.returncode == 0, 'cannot read inventory tree')
        for entry in listing.stdout.decode().splitlines():
            blob, path = entry.split('\t')
            oid = blob.split()[-1]
            if oid in seen:
                continue
            seen.add(oid)
            result = history.git('cat-file', 'blob', oid)
            need(result.returncode == 0, 'cannot read historical inventory')
            if path.endswith('FINISH-LIST.json'):
                keys.update(json.loads(result.stdout, object_pairs_hook=evidence.unique)['items'])
                continue
            data = parse(result.stdout)
            keys.update(data['keys'])
            for key, record in data['retired'].items():
                need(retired.setdefault(key, record) == record, 'changed retirement in history ' + key)
    return keys, retired


def registered(history, sha, suite, path):
    """A registry label alone cannot retire a deleted file."""
    if not re.fullmatch(r'(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.py', path):
        return False
    if history.git('cat-file', '-e', sha + ':animation-tools/' + path).returncode:
        return False
    source = history.git('show', sha + ':animation-tools/studio/registry.py')
    if source.returncode:
        return False
    for node in ast.parse(source.stdout).body:
        if isinstance(node, ast.Assign) and any(isinstance(n, ast.Name) and n.id == 'SUITES'
                                                 for n in node.targets):
            return ast.literal_eval(node.value).get(suite) == path
    return False


def retirement(history, key, row, live, suites, writing=False):
    category, name = key.split('/', 1)
    need(type(row) is dict and isinstance(row.get('reason'), str) and row['reason'].strip(),
         'retirement needs a reason ' + key)
    sha = row.get('commit')
    if writing and 'registration' in row:
        # Registration can be the incoming side of an uncommitted merge.
        try:
            history.require_ancestor(sha)
        except ValueError:
            history.require_ancestor(sha, 'MERGE_HEAD')
    else:
        history.require_ancestor(sha)
    if 'registration' in row:
        suite = row['registration']
        need(category == 'unregistered' and set(row) == {'reason', 'commit', 'registration'}
             and isinstance(suite, str) and suites.get(suite) == name
             and registered(history, sha, suite, name)
             and (evidence.ROOT / name).is_file() and not (evidence.ROOT / name).is_symlink(),
             'missing registered suite ' + key)
        return
    fields = {'reason', 'commit'}
    if category in PROTECTED:
        fields.add('agreement')
        approval = row.get('agreement')
        need(type(approval) is dict and set(approval) == {'number', 'handoff'}
             and type(approval['number']) is int and approval['number'] > 0,
             'Claude retirement agreement required for ' + key)
        section = evidence.review_section(history, approval)
        line = 'Retire ' + key + ' at ' + sha + ' for ' + str(row.get('replacement', row.get('covers')))
        need(line in section.splitlines(), 'no exact retirement agreement for ' + key)
    if 'replacement' in row:
        need(set(row) == fields | {'replacement'} and isinstance(row['replacement'], str)
             and row['replacement'] in live and row['replacement'] != key,
             'missing named replacement for ' + key)
    else:
        need(set(row) == fields | {'test', 'result', 'covers'}, 'missing retirement test for ' + key)
        evidence.check_test(history, row)


def reconcile(data, live, suites, floor, history, writing=False):
    old, retired = floor
    keys, records = set(data['keys']), dict(data['retired'])
    need(not (old - keys), 'removed baseline keys ' + str(sorted(old - keys)))
    for key, record in retired.items():
        need(records.get(key) == record, 'removed or changed retirement ' + key)
    if writing:
        keys.update(live)
        for key in sorted(keys - live - set(records)):
            if not key.startswith('unregistered/'):
                continue
            path = key.split('/', 1)[1]
            for suite, candidate in suites.items():
                if path != candidate:
                    continue
                for ref in ('HEAD', 'MERGE_HEAD'):
                    rev = history.git('rev-parse', '--verify', ref)
                    if rev.returncode:
                        continue
                    sha = rev.stdout.decode().strip()
                    if registered(history, sha, suite, path):
                        records[key] = dict(reason='Suite registered', commit=sha, registration=suite)
                        break
                if key in records:
                    break
    need(live <= keys, 'new keys missing from baseline ' + str(sorted(live - keys)))
    need(set(records) == keys - live, 'unexplained inventory removal or restored retirement '
         + str(sorted(set(records) ^ (keys - live))))
    for key, record in records.items():
        retirement(history, key, record, live, suites, writing)
    return dict(format=FORMAT, keys=sorted(keys), retired=records)


def check(items, suites, writing=False):
    history = evidence.History()
    floor = history_floor(history)
    return reconcile(parse(BASE.read_bytes()), set(items), suites, floor, history, writing)


def reductions(previous, current):
    """List lost responsibilities even when a role or signoff key survives."""
    def coverage(doc, key):
        variants = {}
        for variant in doc['items'].get(key, {}).get('variants', []):
            for name in doc['profile_groups'][variant['profiles']]:
                need(name not in variants, 'ambiguous profile '+name+' for '+key)
                variants[name] = variant
        return variants

    changes = []
    for key, old in previous['items'].items():
        now = current['items'].get(key, {})
        if key.startswith('role/'):
            before, after = coverage(previous,key), coverage(current,key)
            for profile, row in before.items():
                if profile not in after:
                    changes.append(dict(item=key,profile=profile,removed='profile'))
                    continue
                nxt = after[profile]
                lost = sorted(set(row['workers']) - set(nxt['workers']))
                kinds = {k:n-nxt['kinds'].get(k,0) for k,n in row['kinds'].items()
                         if n > nxt['kinds'].get(k,0)}
                if lost or kinds or (not row['optional'] and nxt['optional']):
                    changes.append(dict(item=key,profile=profile,workers=lost,kinds=kinds,
                                        made_optional=not row['optional'] and nxt['optional']))
        elif key.startswith('signoff/'):
            removed = sorted(set(old['kinds'])-set(now.get('kinds',[])))
            changed = {field:[old[field],now.get(field)] for field in ('role','required_role')
                       if old[field]!=now.get(field)}
            if removed or changed:
                changes.append(dict(item=key,removed_kinds=removed,signers=changed))
    return changes


def since(commit, current):
    history = evidence.History()
    history.require_ancestor(commit)
    result = history.git('show',commit+':animation-tools/FINISH-LIST.json')
    need(result.returncode==0,'missing inventory for stage comparison')
    return reductions(json.loads(result.stdout,object_pairs_hook=evidence.unique),current)
