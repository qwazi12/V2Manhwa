"""Read the exact original reader prefix. No stage, signature or ledger write."""
from pathlib import Path

from studio import typed_source_inventory as SI
from studio import lineage as LN, reader_commit_reveal as CR
from gateset import Ctx
from manifest import Manifest, _stable_source_sha

SG,PC,RUN,need = SI.SG,SI.PC,SI.RUN,SI.need
SN,RO,RA = CR.SN,CR.RO,CR.RA
NORMALIZE = 'source-normalization'
COMMITMENTS = 'reader-commitment-documents'


def _local(path):
    need(path.resolve(strict=True)==path and path.is_file() and path.stat().st_nlink==1
         and not path.stat().st_mode & 0o111,'Expected one unchanged private metadata file.')
    return _stable_source_sha(path)


def _saved(project,home,ref):
    from studio import typed_story_advance as T
    pin = PC.sha(T.APP.FACTORY.canon(project))
    path = home/('reader-project-'+pin+'.json')
    need(ref==dict(path=str(path),sha256=pin,requires_fresh_exact_scope=True)
         and ref['requires_fresh_exact_scope'] is True,'Wrong saved reader project reference.')
    snapshot = _local(path)
    need(snapshot[1]==pin and SI.reader_prefix(project,home) is True,
         'Changed reader project or original source.')
    return snapshot


def _ledger(m):
    events = m.d.get('events',{})
    need(m.d['source'].get('authorised') is True and m.d['source'].get('event') in events
         and not any(k.startswith('rcr:') for k in events) and not m.d['releases']
         and m.ledger()==events,'Current durable owner event and pre-commitment ledger required.')


def _outputs(artifacts,roots):
    found = set(artifacts)-set(roots)
    need(set(roots)<=set(artifacts) and found in (set(),{SN.SOURCE},{SN.SOURCE,RO.KIND}),
         'Missing original root, out-of-order work or unexpected reader inputs.')
    return found


def _inventory(m,paths,target):
    scope = m.d['source']['scope']
    roots = {r['id']:r for r in scope['inputs']}
    need(scope['identity']==RA.scope(m) and len(roots)==len(scope['inputs'])
         and set(roots)==set(paths),'Wrong original reader inventory or physical scope.')
    for i,(path,kind,pin) in paths.items():
        a = m.d['artifacts'][i]
        need(not a['parents'] and not a.get('guard_parents') and a['draft'] is False
             and a['kind']==kind and m.file(i).resolve(strict=True)==path
             and not path.is_relative_to(target) and path.stat().st_nlink==1
             and (pin is None or a['sha256']==pin)
             and _stable_source_sha(path)==(roots[i]['path'],a['sha256'],roots[i]['filesystem']),
             'Changed original input, code or physical identity.')


def _records(m,project,found,codes):
    files = {}
    for stage in project['stages']:
        if 'run' not in stage:continue
        output, = stage['makes']
        i,sid = output['id'],stage['id']
        if i not in found:continue
        a = m.d['artifacts'][i]
        parents = [r['id'] for r in a['parents']]
        guards = [r['id'] for r in a.get('guard_parents',())]
        need(a['id']==i and a['kind']==output['kind'] and a['draft'] is False
             and type(a['version']) is int and a['version']>0
             and parents==stage['inputs'] and sorted(guards)==sorted(codes[sid]),
             'Wrong native reader inputs or code dependencies.')
        parts = Path(a['path']).parts
        need(len(parts)==4 and parts[:2]==('.store',sid)
             and parts[2].startswith(LN.key_of(stage,a)+'-') and parts[3]==output['path'],
             'Wrong native reader product location or recipe.')
        p = m.file(i)
        files[p] = _local(p)
        receipt = p.parent/LN.RECEIPT
        files[receipt] = _local(receipt)
        CR.pin(m,i,output['kind'])
    need(not LN.unproven(m,found,project['stages']) and not m.problems(found,RUN.PL.POLICY),
         'Outstanding reader gate, stale ancestry or missing runner receipt.')
    return files


def checked(project,home,ref,target,m):
    """Caller rebuilt reader_project(..., resume=True) and loaded _data_manifest.
    Revalidate from disk. Return only a hold and pins, never request contents.
    """
    from studio import typed_story_advance as T
    path = target/SI.NAME
    need(home.resolve(strict=True)==home and target.resolve(strict=True)==target
         and target!=home and target.is_relative_to(home) and target.is_dir()
         and type(m) is Manifest and m.path==path and m.project==project['name']
         and m.trust==SG.PINNED.resolve(),'Wrong reader project, output or trust registry.')
    _ledger(m)
    saved,stamp,trust = _saved(project,home,ref),_local(path),SG.stamp(m.trust)
    sources,codes,paths,issues = SI.PD.actual_paths(project,home)
    need(not issues,'Missing native reader code.')
    found = _outputs(m.d['artifacts'],paths)
    _inventory(m,paths,target)
    live = T._data_manifest(project,home,target)
    need(PC.canon(live.d)==PC.canon(m.d),'Stale reader manifest.')
    _ledger(live)
    files = _records(live,project,found,codes)
    def context(i):
        return Ctx(PC.ROOT,project,live.file(i),m=live,id=i)
    story, = sources['src-story']
    roster, = sources['src-reader-roster']
    result = dict(status='HELD',missing=NORMALIZE,reason='Registered source normalization required.',
                  project_sha256=saved[1],source_sha256=paths[story][2],
                  scope_identity_sha256=SG.digest(RA.scope(live)),
                  source_scope_sha256=SG.digest(live.d['source']['scope']))
    if SN.SOURCE in found:
        rows = SN.source_gate(context(SN.SOURCE))
        need([(r['rule'],r['verdict']) for r in rows]==[('SN-01','PASS')],
             'Current normalized original source required.')
        result.update(missing=RO.KIND,reason='Registered reader work orders required.')
    if RO.KIND in found:
        current,orders = CR.current(context(RO.KIND),live,RO.KIND)
        need(current['source']['id']==story and orders['roster']['id']==roster
             and orders['normalized_source']['id']==SN.SOURCE,'Wrong original reader subjects.')
        result.update(missing=COMMITMENTS,reason='Two independent signed commitments required.',
                      work_order=current['work_order'],request_sha256=current['request_sha256'],
                      job_ids=[job['id'] for job in orders['jobs']])
    need(live.source_ok() and SG.stamp(live.trust)==trust and _local(path)==stamp
         and _local(Path(ref['path']))==saved and all(_local(p)==v for p,v in files.items()),
         'Reader scope changed during verification.')
    _ledger(live)
    return result
