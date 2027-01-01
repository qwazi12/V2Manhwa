"""Exact artifact-addressed output names for reusable studio departments.

Legacy fixed names remain valid for single-instance projects. New repeated
roles use only a deterministic hash of their already unique artifact identity,
not arbitrary output paths or a new authority. The typed worker still checks
the exact source, actor, recipe and every parent at execution.
"""
import hashlib,re
from pathlib import PurePosixPath

def scoped(artifact,base):
    if not isinstance(artifact,str) or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}',artifact) is None:
        raise ValueError('invalid scoped artifact identity')
    if not isinstance(base,str) or not base or PurePosixPath(base).name!=base or base.startswith('.') or '\\' in base:
        raise ValueError('expected exact worker basename')
    return 'artifacts/'+hashlib.sha256(artifact.encode()).hexdigest()+'/'+base

def matches(declared,expected):
    if not isinstance(declared,dict) or not isinstance(expected,dict) or set(declared)!=set(expected):return False
    if any(declared[k]!=expected[k] for k in expected if k!='path'):return False
    if declared['path']==expected['path']:return True
    try:return declared['path']==scoped(expected['id'],expected['path'])
    except (TypeError,ValueError):return False

def declared_output(project,artifact,kind):
    """One exact executable output, across a source-backed ordinary project.

    Source stages have files and no makes: they are not output declarations.
    Do not silently skip malformed executable stages or duplicate identities
    (including duplicate declarations of a different kind).
    """
    if not isinstance(project,dict) or not isinstance(project.get('stages'),list) or not isinstance(artifact,str) or not artifact or not isinstance(kind,str) or not kind:
        raise ValueError('invalid exact registered output lookup')
    matches=[]
    for st in project['stages']:
        if not isinstance(st,dict):raise ValueError('malformed project stage')
        if 'files' in st:
            if 'run' in st or 'makes' in st or not isinstance(st['files'],list) or not st['files'] or not all(isinstance(f,str) and f for f in st['files']):raise ValueError('malformed source-only stage')
            continue
        if 'run' not in st or not isinstance(st['run'],list) or not st['run'] or not isinstance(st.get('makes'),list) or not st['makes']:raise ValueError('malformed executable stage declaration')
        for o in st['makes']:
            if not isinstance(o,dict) or not isinstance(o.get('id'),str) or not o['id'] or not isinstance(o.get('kind'),str) or not o['kind']:raise ValueError('malformed executable output declaration')
            if o['id']==artifact:matches.append(o)
    if len(matches)!=1 or matches[0]['kind']!=kind:raise ValueError('missing, duplicate or foreign exact output declaration: '+artifact)
    return matches[0]
