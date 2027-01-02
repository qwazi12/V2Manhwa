"""Fixed implementation data for original typed layout workers.

Declare these roots once, before setup work. These additional receipt
dependencies never supply actor, story or review evidence.
"""
import os
from pathlib import Path
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]
TABLES = MappingProxyType({
    'implementation-run': ('grey3d/run_table.json','7b4f0656f8e88e74732eb3dec08267439c77c0a4f2ae2da29de82fedd9abf0f8'),
    'implementation-actions': ('plan/actions.json','2162e3d1fc03b93cd9ab1f2d156eb290c681eebb1d255f8d890755b821624980'),
    'implementation-camera': ('plan/camera.json','ad4d6a6e1616903e592d01fd3ac4dd80e7814cd47fc005412896d46a0dff5b95'),
    'implementation-lexicon': ('plan/lexicon.json','3b3f59b52f2853d63e55220f1fa353add0bb54961f776d859c2736d5ee2a4532'),
    'segment-model': ('world/anatomical_segment_model_v1.json','2f7ae4124965ddb5714e786b7e392b8a562873c6e94ec30cb13ca0a2a4645bf1'),
})
PINS = MappingProxyType({'src:'+name:h for name,h in TABLES.values()})


def department(label):
    return 'motion' if label=='segment-model' else 'intake'


def attach(source_stage):
    for label,(name,pin) in TABLES.items():
        source_stage(label,dict(path=str(ROOT/name),sha256=pin),department=department(label))


def _file(name,pin):
    from manifest import _stable_source_sha
    path = ROOT/name
    _,digest,physical = _stable_source_sha(path)
    if digest!=pin or path.stat().st_nlink!=1:
        raise ValueError('Changed or aliased implementation table.')
    return physical


def scope(stages):
    """Only the original typed factory layout can declare this dependency."""
    if not any(s['id'].startswith(('src-typed-layout-','src-implementation-')) for s in stages):
        return set()
    from series import scene_asset_source as SAS
    from narration import reviewed_coordinator as NR
    by = {s['id']:s for s in stages}
    if (PINS.keys()!=NR.STATIC_TOOL_GUARDS or len(by)!=len(stages)
            or not any(i.startswith('src-typed-layout-') for i in by)
            or SAS.SOURCE not in by or by[SAS.SOURCE].get('run')!=['{py}',SAS.WORKER,SAS.SOURCE]):
        raise ValueError('Incomplete typed implementation scope.')
    start = list(by).index(SAS.SOURCE)
    for label,(name,pin) in TABLES.items():
        sid,path = 'src-'+label,str(ROOT/name)
        expected = dict(id=sid,department=department(label),kind='data',files=[path],
                        assets={path:{'sha256':pin,'is':'exact caller-pinned '+label}})
        if by.get(sid)!=expected or list(by).index(sid)>=start or sum(
                (ROOT/f).resolve()==ROOT/name for s in stages for f in s.get('files',()))!=1:
            raise ValueError('Missing, changed, late or duplicated implementation table.')
        _file(name,pin)
    return {s['id'] for s in stages[start:] if 'run' in s}


def snapshot(m):
    """Exact registered source versions, including physical file identities."""
    from manifest import record_fingerprint
    rows = []
    for i,pin in PINS.items():
        a = m.d['artifacts'].get(i)
        if (not a or a['id']!=i or a['kind']!='data' or a['sha256']!=pin
                or a['parents'] or a.get('guard_parents') or a['draft'] or a.get('draws') is not None
                or type(a['version']) is not int or a['version']<1 or record_fingerprint(a)!=a['fp']
                or Path(os.path.abspath(m.file(i)))!=ROOT/i[4:]):
            raise ValueError('Unregistered or changed implementation table.')
        rows.append(dict(id=i,sha256=pin,version=a['version'],fp=a['fp'],
                         filesystem=_file(i[4:],pin)))
    return rows


def reads(script,word,path,pins):
    """An unrelated script or alias cannot borrow a table dependency."""
    if not pins:
        return False
    try:
        rel = path.relative_to(ROOT).as_posix()
        worker = script.relative_to(ROOT).as_posix()
    except ValueError:
        return False
    key = 'src:'+rel
    if key not in PINS or pins.get(key)!=PINS[key]:
        return False
    if worker in ('narration/reviewed_coordinator.py','studio/implementation_tables.py'):
        return word==rel
    if worker=='regress/evidence.py':
        return word==rel==TABLES['implementation-run'][0]
    if worker=='studio/gateset.py':
        return word==rel and rel in (TABLES['implementation-actions'][0],TABLES['segment-model'][0])
    if worker in ('plan/schema.py','plan/reader_provider.py','grey3d/figure.py','grey3d/run_table.py'):
        return script.parent/word==path and word==path.name
    return False


def matches(m,rows):
    """Strict types throughout, including version and physical file fields."""
    import json
    return json.dumps(rows,sort_keys=True)==json.dumps(snapshot(m),sort_keys=True)
