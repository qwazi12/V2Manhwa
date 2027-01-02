"""Rebuild an original story entry from its completed, signed reader prefix.

The register copy is for diagnostic comparison only. The native register,
independent accountability and renewed owner inventory remain mandatory.
"""
from copy import deepcopy
import os
from pathlib import Path
import tempfile

from studio import typed_reader_disclosure as D

PC,SG,CR,R,SI,need = D.PC,D.SG,D.CR,D.R,D.SI,D.need
RS = D.V.RS
PF = RS.PF


def _pin(home,label,digest):
    return dict(path=str(home/(label+digest+'.json')),sha256=digest)


def expected(project,home,original,register_sha256):
    """Pure projection, never proof. Caller must verify the exact prefix and register."""
    from studio import chapter_project_entry as E
    home = Path(home)
    E.exact(original,'format name mode source reader_roster seconds factory','original reader entry')
    E.exact(original['source'],'ref','original source')
    f = original['factory']
    need(home.is_absolute() and '..' not in home.parts and PC.hash_ok(register_sha256)
         and original['format']==E.FORMAT and original['mode']=='typed-text'
         and original['name']==project['name'] and original['seconds']=='natural'
         and f.get('typed_scene_source_authority') is True and f.get('typed_scene_pipeline',True) is True
         and PC.canon(project['fps'])==PC.canon(f['fps'])==PC.canon([24,48,60])
         and project['render_mode']=='ordinary-prop','Different original story or reader settings.')
    stages = project['stages']
    names = ['src-story',R.NORMALIZE,'src-reader-roster',D.ORDER,
             'src-'+RS.GROUPS['commitments'],D.PAIR,'src-'+RS.GROUPS['reveals'],
             *('src-'+role for role in RS.PAIR),*CR.BIND_KINDS,
             'src-reading-review','src-reader-attestations',RS.READ]
    need([s['id'] for s in stages]==names,'Exact completed reader prefix required.')
    prefix = _pin(home,'project.next-',PC.sha(PF.canon(project)))
    register = _pin(home,'reader-register-copy-',register_sha256)
    used = {D.V._name(pin['path']) for pin in (prefix,register)}

    def group(index,count=1):
        stage = stages[index]
        files = stage['files']
        need(stage['kind']=='data' and type(files) is list and len(files)==count
             and set(files)==set(stage['assets']),'Missing or unexpected reader root.')
        refs = []
        for path in files:
            p = Path(path)
            h = stage['assets'][path]['sha256']
            name = D.V._name(p)
            need(str(p)==path and p.is_relative_to(home) and '..' not in p.parts and PC.hash_ok(h)
                 and name not in used,'Aliased, foreign or unpinned reader document.')
            used.add(name)
            refs.append(dict(path=path,sha256=h))
        return refs

    need(group(0)==[original['source']['ref']] and group(2)==[original['reader_roster']],
         'Original source or reader roster changed.')
    protocol = dict(commitments=group(4,2),reveals=group(6,2))
    RS.protocol_refs(protocol)
    pair = dict(first=group(7)[0],second=group(8)[0],register=register)
    return dict(deepcopy(original),reader_prefix=prefix,reader_protocol=protocol,reader_pair=pair,
                reading_review=group(12)[0],reader_attestations=group(13)[0])


def _ready(checked,ref):
    need(checked['status']=='HELD' and checked['missing']=='compile-plan'
         and checked['project_sha256']==ref['sha256'] and checked['owner_event_pending'] is False
         and checked['pair_accepted'] is True and checked['reveal_accepted'] is True
         and checked['protocol_verified'] is True,
         'The signed original pair and durable normalized reading must replay first.')


def _register(project,home,target,checked,saved):
    from studio import typed_story_advance as T
    from gateset import Ctx
    m = T._data_manifest(project,home,target)
    need(SG.digest(m.d['source']['scope'])==checked['source_scope_sha256']
         and SG.digest(CR.RA.scope(m))==checked['scope_identity_sha256']
         and m.ledger()==m.d['events'],'Different reader manifest, source consent or journal.')
    CR.pin(m,R.SN.READING,R.SN.READING)
    readers = [D.RUN.stage_artifact_ids(s,home)[0] for s in project['stages'][7:9]]
    c = Ctx(D.RUN.R,project,m.file(R.SN.READING),m=m,id=R.SN.READING)
    proof = CR.binding(c,m,D.ORDER,*CR.BIND_KINDS,readers)
    reg,doc = D._published(m,CR.REGISTER_KIND,CR.PATHS[CR.REGISTER_KIND],saved)
    receipt,body = D._published(m,CR.REVEAL_SET,CR.PATHS[CR.REVEAL_SET],saved)
    raw = m.file(CR.REGISTER_KIND).read_bytes()
    need(reg==proof['register'] and receipt==proof['reveal_set']
         and body['register_sha256']==reg['sha256']==PC.sha(raw) and raw==CR.raw_document(doc)
         and proof['commitment_set']==checked['commitment_set']
         and proof['pair_sha256']==checked['pair_sha256'] and body['work_order']==checked['work_order']
         and m.source_ok() and m.ledger()==m.d['events'],'Stale or foreign native reader register.')
    return raw


def _present(home,pin):
    p = Path(pin['path'])
    need(p.parent==home and not p.is_symlink(),'Unsafe reader metadata destination.')
    if not p.exists():
        return False
    need(R._local(p)[1]==pin['sha256'],'Different bytes at saved reader metadata path.')
    return True


def _write(home,pin,raw):
    """Publish an exact private file exclusively, or verify its existing bytes."""
    need(PC.sha(raw)==pin['sha256'],'Reader output pin changed.')
    if not _present(home,pin):
        with tempfile.NamedTemporaryFile(dir=home,prefix='.reader-entry-') as tmp:
            tmp.write(raw)
            tmp.flush()
            os.fsync(tmp.fileno())
            try:
                os.link(tmp.name,pin['path'],follow_symlinks=False)
            except FileExistsError:
                pass
    need(_present(home,pin),'Reader metadata did not persist.')


def _save(home,completed,raw):
    copy = completed['reader_pair']['register']
    need(home.resolve(strict=True)==home and copy==_pin(home,'reader-register-copy-',PC.sha(raw)),
         'Wrong diagnostic register copy.')
    data = PF.canon(completed)
    entry = _pin(home,'reader-entry-',PC.sha(data))
    _present(home,entry)
    _write(home,copy,raw)
    _write(home,entry,data)
    need(_present(home,copy),'Diagnostic register copy changed.')
    return entry


def prepare(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,*,
            entry_spec,entry_sha256,report_sha256):
    """Prepare a separate pinned entry only after the native reading is durable."""
    from studio import chapter_project_entry as E
    args = project,home,ref,target,initial,prefix_ref,pair_project,pair_ref
    need(len(project['stages'])==15 and PC.hash_ok(entry_sha256) and PC.hash_ok(report_sha256)
         and Path(entry_spec).absolute().parent==home,'Expected the original entry and its reader prefix.')
    checked = D.checked_prefix(*args)
    _ready(checked,ref)
    path = Path(entry_spec).absolute()
    report = dict(path=str(home/(initial['name']+'-entry-report.json')),sha256=report_sha256)
    trust = SG.stamp(SG.PINNED)
    saved = {p:R._local(p) for p in (target/SI.NAME,path,Path(report['path']),Path(ref['path']))}
    original = E.parse(SI._local(dict(path=str(path),sha256=entry_sha256),home),'original entry')
    start = entry_spec,entry_sha256,report,home
    def source():
        graph,pin = SI.reader_project(*start,resume=True)
        need(PC.canon(graph)==PC.canon(initial) and PC.canon(pin)==PC.canon(prefix_ref),
             'The original entry no longer matches the signed reader setup.')
    source()
    raw = _register(project,home,target,checked,saved)
    completed = expected(project,home,original,PC.sha(raw))
    need(completed['reader_prefix']==dict(path=ref['path'],sha256=ref['sha256']),
         'A different continuation was selected.')
    def fresh():
        need(SG.stamp(SG.PINNED)==trust and all(R._local(p)==v for p,v in saved.items()),
             'Original reader files, manifest or trust changed during handoff.')
    fresh()
    need(D.checked_prefix(*args)==checked,'Signed reader evidence changed during handoff.')
    source()
    fresh()
    entry = _save(home,completed,raw)
    fresh()
    return entry
