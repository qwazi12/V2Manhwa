"""Propose a local chapter entry from a folder of existing records.

Use descriptions.json, script.json and optional segments.json. The project
root also holds manifest.json, registry.json, scope.json, catalog.json and
locators.json. One grant uses permission.txt and sig.json, or keep each
grant in permissions/<catalog-id>/ with those same two names.

The roster is a checklist only. No images are opened. Signed documents and
sealed reader returns are pinned without interpreting them. Only the existing
prepare command can check current source permissions and build the project.
"""
import argparse
import json
from pathlib import Path

from motion import worker as W
from plan import chapter_scene_record as SC, chapter_native_record as CN
from series import catalog as CAT, reader_bridge as RB, chapter_scene_asset_source as CAS
from series.core import sha_obj
from studio import chapter_project_entry as ENTRY, reader_work_orders as RO


class Metadata:
    """Read named local metadata only. Never follow a catalog locator."""
    def __init__(self, home):
        self.home = home
        self.pins = {}

    def pin(self, name, *, parse=False):
        p = self.home / name
        RB.need(p.is_relative_to(self.home) and p == p.resolve() and not p.is_symlink()
                and p.suffix in ('.json', '.txt'), 'expected local regular metadata without symlinks')
        if not p.exists():
            return None
        digest, data = W.regular(str(p), 'chapter metadata', capture=parse)
        ref = dict(path=str(p), sha256=digest)
        RB.need(self.pins.setdefault(p, ref) == ref, 'folder metadata changed during setup')
        return RB.parse(data, p.name) if parse else ref

    def read(self, ref, label):
        # Used only by RB.scope for exact prior manifest JSON.
        p = Path(ref['path'])
        RB.need(p.is_absolute() and p.suffix == '.json' and p.is_relative_to(self.home)
                and p == p.resolve(), 'prior manifest must be local JSON')
        digest, raw = W.regular(str(p), label, capture=True)
        RB.exact(raw, ref['sha256'], label)
        pin = dict(path=str(p), sha256=digest)
        RB.need(self.pins.setdefault(p, pin) == pin, 'prior manifest changed during setup')
        return raw

    def verify(self):
        for p, ref in self.pins.items():
            RB.need(W.regular(str(p), 'chapter metadata')[0] == ref['sha256'], 'folder metadata changed')


def panel_work(files, manifest, questions):
    art = {}
    for name in ('descriptions.json', 'script.json', 'segments.json'):
        bound = manifest['artifacts'].get(name) if manifest else None
        p = Path(bound['path']) if bound else files.home / name
        RB.need(p.name == name and p.is_absolute(), 'wrong chapter metadata role')
        doc = files.pin(p, parse=True)
        if doc is None:
            if bound or name != 'segments.json':
                questions.append(dict(code='MISSING_METADATA', file=name, question='Where is this exact chapter record?'))
            continue
        RB.need(type(doc) is list, 'expected a list in '+name)
        if manifest:
            RB.need(bound and files.pins[p]['sha256'] == bound['sha256'], 'manifest differs from '+name)
        art[name] = doc
    rows = art.get('descriptions.json', [])
    if not rows:
        questions.append(dict(code='PANEL_ORDER', question='Which ordered panel descriptions belong to this chapter?'))
        return []
    if manifest:
        RB.need(len(rows) == len(manifest['panels']), 'ordered panel count differs from manifest')
    order, work = [], {}
    last = (-1, -1)
    for n, row in enumerate(rows):
        pid = row.get('panel_id')
        match = RB.PANEL.fullmatch(pid or '')
        RB.need(match is not None, 'malformed description panel ID')
        position = tuple(map(int, match.groups()))
        RB.need(position > last, 'duplicate or reordered description panel')
        last = position
        order.append(dict(id=pid))
        record = sha_obj(row)
        if manifest:
            p = manifest['panels'][n]
            RB.need(p['id'] == pid and p['record']['sha256'] == record and
                    (p['width'], p['height'], p.get('role')) == (row.get('width'), row.get('height'), row.get('role')),
                    'manifest panel order, dimensions, role or description changed')
            if not (p.get('crop') or {}).get('sha256'):
                questions.append(dict(code='MISSING_CROP', panel=pid, question='Which exact source crop belongs to this panel?'))
            if not p.get('analysis') and p.get('role') in ('art', None):
                questions.append(dict(code='MISSING_PANEL_ANALYSIS', panel=pid,
                                      question='Which source record identifies the cast, actions, setting and props?'))
        if row.get('role') != 'credits' and not any(RB.text(row.get(k)) for k in ('visual_description','ocr_text')) and not row.get('lines'):
            questions.append(dict(code='NO_PANEL_TEXT', panel=pid, question='What description or transcription grounds this panel?'))
        work[pid] = dict(panel=pid, order=n, description_sha256=record, script_rows=[])
    if 'script.json' in art:
        # Reuse the reader's ordering, duplicate, panel-reference and timing checks.
        source = manifest or dict(layout='recap-project', panels=order, artifacts={},
                                  counts=dict(script_scenes=len(art['script.json']),
                                              recap_segments=len(art.get('segments.json', []))))
        narration = RB.narration(source, art, [])
        for i, line in enumerate(narration['script']):
            for pid in line.get('panel_ids') or [line['panel']]:
                work[pid]['script_rows'].append(dict(index=i, sha256=sha_obj(line)))
        for pid in narration['panels_without_script']:
            questions.append(dict(code='NO_SCRIPT_LINK', panel=pid, question='Is this panel intentionally outside the script?'))
    return list(work.values())


def permission_pins(files, catalog, n, locators, at, questions):
    ids = set()
    for ch in catalog['chapters']:
        if ch['chapter'] > n:
            continue
        for item in ch['items']:
            decision = CAT.authorization(catalog, ch['chapter'], item, at)
            if decision['state'] != 'authorized':
                questions.append(dict(code='SOURCE_PERMISSION', chapter=ch['chapter'], item=item['id'],
                                      question='Which current signed grant covers this item?', reason=decision['reason']))
                continue
            ids.add(decision['permission'])
            if item['locator'] not in locators:
                questions.append(dict(code='MISSING_LOCATOR', chapter=ch['chapter'], item=item['id'],
                                      question='Which local catalog locator identifies the authorized bytes?'))
    grants = {}
    for key in sorted(ids):
        folder = Path('permissions') / key
        if len(ids) == 1 and not (files.home / folder).exists():
            folder = Path('.')
        document = files.pin(folder / 'permission.txt')
        signature = files.pin(folder / 'sig.json')
        if not document or not signature:
            questions.append(dict(code='SIGNED_PERMISSION', permission=key,
                                  question='Where are the exact permission.txt and owner signature sig.json for this grant?'))
            continue
        permission = next(r for r in catalog['permissions'] if r['id'] == key)
        RB.need(document['sha256'] == permission['record_sha256'], 'permission document does not match the catalog')
        grants[key] = dict(document=document, signature=signature)
    return grants


def propose(home, name, at):
    CAT.utc(at)
    home = home.resolve(strict=True)
    RB.need(home.is_dir() and ENTRY.ID.fullmatch(name), 'local folder and safe entry name required')
    RB.need(not home.is_relative_to(ENTRY.ROOT.parent), 'keep private chapter metadata outside the repository')
    files = Metadata(home)
    questions = []
    metadata = {}
    for role, filename in [('manifest','manifest.json'), ('registry','registry.json'), ('scope','scope.json'),
                           ('catalog','catalog.json'), ('locator_map','locators.json')]:
        if files.pin(filename) is None:
            questions.append(dict(code='MISSING_SOURCE_RECORD', file=filename, question='Where is the exact '+role+' for this chapter?'))
        else:
            metadata[role] = files.pin(filename, parse=True)
            RB.need(type(metadata[role]) is dict, 'invalid '+role+' metadata')
    manifest = metadata.get('manifest')
    if manifest is not None:
        RB.manifest(manifest, 'current')
        RB.need(manifest.get('layout') == 'recap-project', 'chapter folder needs panel descriptions and script')
    work = panel_work(files, manifest, questions)
    grants = {}
    if len(metadata) == 5:
        c, loc, scope = metadata['catalog'], metadata['locator_map'], metadata['scope']
        RB.scope(scope, manifest, metadata['registry'], files)
        CAT._shape(c)
        n = manifest['chapter']
        previous = [RB.parse(files.read(r, 'prior manifest'), 'prior manifest') for r in scope['prior_manifests']]
        chapters = CAT._independent_inventory(c, n, [manifest, *previous])
        RB.need(set(chapters) == {r['chapter'] for r in c['chapters'] if r['chapter'] <= n},
                'catalog and pinned chapter inventory differ')
        CAT.LocalResolver(loc, [home])  # Check opaque map shape only. Never resolve media.
        grants = permission_pins(files, c, n, loc, at, questions)
    else:
        questions.append(dict(code='SIGNED_PERMISSION', question='Which catalog grants and owner signatures cover all current and prior items?'))
    source_ready = bool(work and grants and all(q['code'] == 'NO_SCRIPT_LINK' for q in questions))
    spec = dict(format=ENTRY.FORMAT, name=name, mode='chapter', seconds='natural', factory=dict(fps=[24,48,60]))
    roster = files.pin('reader-roster.json')
    if roster:
        RO.roster(files.pin('reader-roster.json', parse=True))
        spec['reader_roster'] = roster
    pair = {k:files.pin(k+'.json') for k in ('first','second','register')}
    if all(pair.values()):
        spec['reader_pair'] = pair
        spec['factory']['chapter_scene_pipeline'] = True
    else:
        questions.append(dict(code='READER_PAIR', files=[k+'.json' for k,v in pair.items() if not v],
                              question='Where are both sealed independent returns and their blind register?'))
        if not roster:
            questions.append(dict(code='READER_ROSTER', question='Which two independent readers are named in reader-roster.json?'))
    for role, filename, prompt in [
            ('reading_review','review.json','Who independently signed this exact comparison?'),
            ('reader_attestations','attest.json','Where are both enrolled reader attestations and the separate reviewer signature?')]:
        pin = files.pin(filename)
        if not pin:
            questions.append(dict(code=role.upper(), file=filename, question=prompt))
        elif 'reader_pair' in spec and (role == 'reading_review' or 'reading_review' in spec):
            spec[role] = pin
    if 'reader_attestations' in spec:
        spec['factory']['chapter_scene_source_authority'] = True
        for field, filename in [('department_profile','department-profile.json'), ('audio_intent','audio-intent.json')]:
            ref = files.pin(filename)
            if ref:
                spec['factory'][field] = ref
    report = dict(format='chapter-folder-1', status='BLOCKED', production_blocking=True,
                  source_verified=False, provider_authorized=False, can_execute=False, questions=questions,
                  work_orders=dict(authority='METADATA_CHECKLIST_ONLY', readers=['first','second'], panels=work,
                                   check_each_panel=['characters','places','props','actions','order','dialogue','unresolved facts'],
                                   reading=RO.KIND, planning=[SC.SOURCE, SC.KIND, CN.SCHEDULE, CAS.SOURCE, CAS.WORK]),
                  entry_spec=None, prepare_args=None)
    files.verify()
    if not source_ready:
        return report
    spec['source'] = dict(at=at, permission_records=grants, catalog=files.pins[home/'catalog.json'],
                          manifest=files.pins[home/'manifest.json'], registry=files.pins[home/'registry.json'],
                          scope=files.pins[home/'scope.json'], locator_map=files.pins[home/'locators.json'])
    path = home / (name+'-entry.json')
    raw = RB.canon(spec)
    # Never replace a previous entry or follow an output symlink.
    with path.open('x', encoding='utf-8', newline='') as f:
        f.write(raw.decode('utf-8'))
    report.update(status='ENTRY_PIN_REVIEW_REQUIRED', entry_spec=ENTRY.stable_ref(path, raw),
                  prepare_args=['prepare','--entry-spec',str(path),'--entry-sha256',RB.sha(raw)])
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--at', required=True)
    args = parser.parse_args(argv)
    try:
        report = propose(args.folder, args.name, args.at)
    except (OSError, ValueError, AttributeError, KeyError, TypeError, IndexError) as error:
        reason = 'metadata inaccessible or entry output already exists' if isinstance(error, OSError) else str(error)[:300]
        print(json.dumps(dict(status='BLOCKED', production_blocking=True, can_execute=False, reason=reason)))
        return 2
    print(json.dumps(report, indent=2))
    return 3
