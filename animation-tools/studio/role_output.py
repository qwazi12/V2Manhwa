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
