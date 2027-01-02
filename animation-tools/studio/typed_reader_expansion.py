"""Append only factory inputs to a verified original reading. No execution."""
from copy import deepcopy
import os
from pathlib import Path

from studio import typed_reader_disclosure as D, typed_reader_registration as G

SI,PC,SG,R,need = D.SI,D.PC,D.SG,D.R,D.need


def _extension(project,ref,full):
    """The factory may add setup metadata, never replace a reader stage."""
    marker = dict(path=ref['path'],sha256=ref['sha256'])
    need(ref.get('requires_fresh_exact_scope') is True and PC.hash_ok(marker['sha256'])
         and len(project['stages'])==15 and len(full['stages'])>15
         and PC.canon(full['stages'][:15])==PC.canon(project['stages'])
         and full.get('reader_prefix')==marker and full['name']==project['name']
         and full['source']['origin']==project['source']['origin']
         and full['render_mode']==project['render_mode']=='ordinary-prop'
         and PC.canon(full['fps'])==PC.canon(project['fps'])==PC.canon([24,48,60]),
         'Full setup must retain the exact registered original reading.')


def _save(files,pin,home,target):
    path = Path(pin['path'])
    need(path.is_absolute() and path.is_relative_to(home) and not path.is_relative_to(target)
         and PC.hash_ok(pin['sha256']),'Expected saved local project metadata.')
    stamp = R._local(path)
    need(stamp[1]==pin['sha256'] and files.setdefault(path,stamp)==stamp,
         'Saved project metadata changed.')


def _rebuild(project,home,ref,target,entry_spec,entry_sha256,report_sha256):
    from studio import typed_story_advance as T
    entry = Path(entry_spec).absolute()
    need(entry.parent==home and PC.hash_ok(entry_sha256) and PC.hash_ok(report_sha256),
         'A completed entry and independently pinned saved report are required.')
    files = {}
    _save(files,ref,home,target)
    _save(files,dict(path=str(entry),sha256=entry_sha256),home,target)
    spec = PC.strict(entry.read_bytes())
    need(PC.sha(T.APP.FACTORY.canon(project))==ref['sha256']
         and spec.get('reader_prefix')==dict(path=ref['path'],sha256=ref['sha256'])
         and spec.get('name')==project['name'],'Entry selects a different reader prefix.')
    folder,report,row,base = T._entry(entry,entry_sha256,report_sha256,reviewed=True)
    need(folder==home and report['sha256']==report_sha256 and base is not None
         and {'department-orders.json','production-scope.json'}<=row['outputs'].keys(),
         'Completed factory project with department orders and production scope required.')
    _save(files,report,home,target)
    for pin in row['outputs'].values():_save(files,pin,home,target)
    orders = PC.strict(T.APP.ref(row['outputs']['department-orders.json'],home))
    need(type(orders['scenes']) is list and len(orders['scenes'])==1,
         'Reader expansion currently requires one original scene.')
    _extension(project,ref,base)
    full,full_ref,_,_,local = T._setup(home,row,base,resume=True)
    _extension(project,ref,full)
    need(local is None and PC.canon(dict(full,stages=full['stages'][:len(base['stages'])]))==PC.canon(base),
         'Setup must be an append-only continuation of the current factory project.')
    _save(files,full_ref,home,target)
    path,stamp,holds = SI._check_graph(full,home,full_ref,target)
    inventory = SI.collect(full,home,typed=True)
    need(files[path]==stamp and all(R._local(p)==s for p,s in files.items()),
         'Entry, report or saved setup changed during factory replay.')
    _metadata(inventory)
    return full,full_ref,inventory,holds,files


def rebuild(project,home,ref,target,*,entry_spec,entry_sha256,report_sha256):
    """Factory replay for the live disclosure checker after both seals.
    Never grants permission. Registration rechecks the entire reading first.
    """
    return _rebuild(project,home,ref,target,entry_spec,entry_sha256,report_sha256)[:4]


def _metadata(intake):
    paths,meta,hashes,physical = intake
    need(set(paths)==set(hashes)==set(physical) and set(meta)<=set(paths)
         and len({(f['device'],f['inode']) for f in physical.values()})==len(paths),
         'Missing, repeated or physically aliased factory input.')
    for i,(p,kind,pin) in paths.items():
        if i not in meta:
            need(i.startswith('src:') and kind=='code' and pin is None,
                 'Expected only runner code outside explicit factory sources.')
            continue
        draft,draws = meta[i]
        need(draft is False and draws is None and pin==hashes[i]
             and (kind=='data' if i.startswith('src:') else
                  kind in SI.RUN.PL.POLICY['given'] and i==kind+':'+p.stem),
             'A missing pin, draft, drawing or wrong factory role cannot enter live setup.')


def _rows(prior,target,intake):
    """Only additional exact roots. Native given kinds retain their own IDs."""
    _metadata(intake)
    paths,_,hashes,physical = intake
    old = {r['id']:r for r in prior['source']['scope']['inputs']}
    extra = set(paths)-set(old)
    need(len(old)==len(prior['source']['scope']['inputs']) and set(old)<set(paths)
         and extra.isdisjoint(prior['artifacts'])
         and all((r['path'],r['kind'],r['sha256'],r['filesystem'])==
                 (str(paths[i][0]),paths[i][1],hashes[i],physical[i]) for i,r in old.items())
         and all(not paths[i][0].is_relative_to(target) for i in extra),
         'Changed reading inventory, output collision or no new setup inputs.')
    return [(i,paths[i][1],os.path.relpath(paths[i][0],target)) for i in sorted(extra)]


def _snapshots(m,project,home,prefix_ref,pair_ref,files):
    from studio import chapter_advance as CA
    # Freeze every prior project, evidence product and runner receipt after
    # disclosure verification. The final prefix and factory are already saved.
    for pin in (prefix_ref,pair_ref):_save(files,pin,home,m.root)
    start = pair_ref
    for n in (12,13):
        graph = dict(project,stages=project['stages'][:n])
        start = CA.store_next(start['path'],graph,start['sha256'],existing_only=True)
        _save(files,start,home,m.root)
    for stage in project['stages']:
        if 'files' in stage:
            for f in stage['files']:
                _save(files,dict(path=f,sha256=stage['assets'][f]['sha256']),home,m.root)
        else:
            out, = stage['makes']
            p = m.file(out['id'])
            for path in (p,p.parent/R.LN.RECEIPT):files[path] = R._local(path)


def register(project,home,ref,target,initial,prefix_ref,pair_project,pair_ref,*,
             entry_spec,entry_sha256,report_sha256,prior_manifest_sha256,proposal_sha256):
    """Rebuild from the completed entry only after current signed reader replay."""
    need(all(PC.hash_ok(h) for h in (entry_sha256,report_sha256,prior_manifest_sha256,proposal_sha256))
         and len(project['stages'])==15,'Pinned normalized reading, completed entry and proposal required.')
    project,ref,initial,prefix_ref,pair_project,pair_ref = deepcopy(
        (project,ref,initial,prefix_ref,pair_project,pair_ref))
    args = project,home,ref,target,initial,prefix_ref,pair_project,pair_ref
    checked = D.checked_prefix(*args)
    need(checked['status']=='HELD' and checked['missing']=='compile-plan'
         and checked['pair_accepted'] is checked['reveal_accepted'] is checked['protocol_verified'] is True
         and checked['owner_event_pending'] is False and checked['project_sha256']==ref['sha256'],
         'Current registered reading and durable signed source required.')
    path = target/SI.NAME
    stamp = R._local(path)
    need(stamp[1]==prior_manifest_sha256,'Changed prior manifest. Replay the reading.')
    trust = SG.stamp(SG.PINNED)
    m = SI.Manifest(path,project=project['name'],trust=SG.PINNED)
    prior = PC.strict(path.read_bytes())
    need(R._local(path)==stamp and PC.canon(m.d)==PC.canon(prior)
         and SG.digest(m.d['source']['scope'])==checked['source_scope_sha256']
         and SG.digest(G.C.RA.scope(m))==checked['scope_identity_sha256']
         and type(prior['rev']) is int and prior['rev']>0,'Stale reading inventory.')

    build = project,home,ref,target,entry_spec,entry_sha256,report_sha256
    full,saved,intake,holds,pins = _rebuild(*build)
    G._proposal(full,dict(project_sha256=saved['sha256']),proposal_sha256)
    rows = _rows(prior,target,intake)
    files = dict(pins)
    _snapshots(m,project,home,prefix_ref,pair_ref,files)

    # All checks that open other manifest instances run before the transaction.
    need(D.checked_prefix(*args)==checked and _rebuild(*build)==(full,saved,intake,holds,pins),
         'Verified reading, setup or factory inventory changed.')

    def unchanged():
        return (R._local(path)==stamp and SG.stamp(m.trust)==trust
                and all(R._local(p)==s for p,s in files.items()))

    def fresh():
        need(unchanged() and SI.collect(full,home,current=m,typed=True)==intake and unchanged(),
             'Factory inventory, receipt, signed source or project changed.')
        G._scratch(path)
    fresh()
    with m._tx():
        need(PC.canon(m.d)==PC.canon(prior) and unchanged() and m.source_ok(),
             'The exact prior reading is no longer authorized.')
        G._accepted(m,checked,disclosed=True)
        fresh()
        m.register_source_batch([row for row in rows if row[0].startswith('src:')])
        for i,kind,p in rows:
            if not i.startswith('src:'):m.register(i,kind,p)
        scope = m.source_scope()
        G._check_delta(prior,m.d,scope,rows,intake)
        need(not m.source_ok(),'Expanded factory inventory requires fresh owner permission.')
        G._accepted(m,checked,disclosed=True)
        fresh()

    written = R._local(path)
    need(PC.canon(PC.strict(path.read_bytes()))==PC.canon(m.d) and R._local(path)==written,
         'Manifest advanced after expansion. Reload the current source inventory.')
    return full,dict(status='HELD',code='FACTORY_SOURCE_CONSENT_REQUIRED',
        reason='Renew owner source permission for the full setup before any production work.',
        project_sha256=proposal_sha256,manifest_sha256=written[1],source_scope_sha256=SG.digest(scope),
        scope_identity_sha256=checked['scope_identity_sha256'],roots_registered=True,tool_holds=holds,
        source_authorization_required=True,expanded_source_authorized=False,execution_authorized=False,
        provider_authorized=False,media_authorized=False,release_authorized=False,production_release=False)
