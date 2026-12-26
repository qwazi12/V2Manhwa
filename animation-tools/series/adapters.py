"""ADAPTERS: map what already exists into the series registry. Nothing here researches anything, calls anything or writes outside the registry.

  recap_bible_file(series_id, pdir, projects)      find the original project's bible file the way series_bible.load_series_bible does,
                                                   WITHOUT its side effect of writing seed bibles to disk (the original project is read-only)
  from_recap_bible(bible) -> (series, entries)     series_bible.py / series_research.to_bible data model -> registry entries
  to_recap_bible(registry) -> dict                 and back: the registry as a bible the original project's readers accept
  from_dot_bible(bible, bindings) -> (entries, costumes, assets)     Dot's production-bible-v2 draft: entities, panel-linked facts, candidate assets
  from_cast(cast) -> {actor: {...}}                the three-level cast file of the chapter analyser
  from_model_sheets(view_manifest, base) -> {actor: asset}           Dot's model-sheet view manifest -> draft assets (hashes from the manifest)
  sightings(manifest, cast) -> (seen, unmatched)                who the panel analysis records say is in which panel

How the original data model is mapped (it is extended, not replaced: every upstream field is kept under descriptor/upstream and comes
back out of to_recap_bible):
  canonical_title, aliases, world_setting      -> registry series title, aliases, world
  characters[]: name, aliases                  -> entry name, aliases (kind character)
               gender, pronouns, role, visual_cues, relationships -> descriptor (reference text; the lookup never hands it to a drawer)
               origin, source_tiers            -> basis. A researched or hand-written cast entry has no panel behind it, so it enters as
                                                  INFERRED, never source-confirmed; it becomes confirmed only when panel evidence is added
  suggested_characters[], research{}           -> not entries. Counted in the series record as unresolved names / kept by hash only
bindings (private, per series): {entity_id: {kind, level, actor, name}} says what Dot's entity ids are (a prop, a place, an effect) and
which chapter-analyser actor id is the same person. Without a binding the kind is taken from the domains of the entity's facts."""
import json, re
from pathlib import Path
from .core import sha_obj, slugify, short

BIBLE_FIELDS = ('gender', 'pronouns', 'role', 'visual_cues', 'relationships')
OBSERVED = ('visual_observation', 'panel_identity', 'dialogue_observation', 'explicit_depicted_memory')      # Dot's fact kinds that state what a panel shows

def _load(p): return json.loads(Path(p).read_text(encoding='utf-8'))

def recap_bible_file(series_id, pdir=None, projects=None):
    """-> Path or None. Same order as the original loader: <pdir>/series_bible.json, then <projects>/_series_bibles/<slug>.json. Reads nothing in."""
    slug = slugify(series_id); C = []
    if pdir: C.append(Path(pdir) / 'series_bible.json')
    if projects: C.append(Path(projects) / '_series_bibles' / f'{slug}.json')
    return next((p for p in C if p.is_file()), None)

def from_recap_bible(bible, series_id=None):
    sid = slugify(series_id or bible.get('series_id') or bible.get('canonical_title')); res = bible.get('research') or {}
    series = dict(title=bible.get('canonical_title'), aliases=list(bible.get('aliases') or []), world=dict(bible.get('world_setting') or {}),
                  upstream=dict(source='series_bible.py', sha256=sha_obj(bible), watchlist_id=bible.get('watchlist_id'), unresolved_names=len(bible.get('suggested_characters') or []),
                                research=dict(at=res.get('at'), model=res.get('model'), sources=len(res.get('sources') or []), claims=len(res.get('claims') or []), story_verified=res.get('story_verified'), sha256=sha_obj(res)) if res else None))
    E = []
    for c in bible.get('characters') or []:
        name = (c.get('name') or '').strip()
        if not name: continue
        origin = c.get('origin') or 'hand-written'; tiers = c.get('source_tiers')
        E.append(dict(id=f'{sid}:{slugify(name)}', kind='character', name=name, aliases=list(c.get('aliases') or []), level=None, status='inferred',
                      basis=dict(text=f'cast entry of the original series bible ({origin}); no panel of this edition is cited for it', origin=origin, source_tiers=tiers),
                      descriptor={k: c[k] for k in BIBLE_FIELDS if c.get(k)}, upstream=dict(source='series_bible.py', sha256=sha_obj(c), origin=origin, source_tiers=tiers)))
    return series, E

def to_recap_bible(R):
    """The registry in the original bible's shape (series_bible.load_series_bible / format_for_* read it). Entries first found in the
    panels come out with origin 'series-registry' so the original project can tell them from its own."""
    C = []
    for e in R.entries('character'):
        if not e['name']: continue
        c = dict(name=e['name'])
        if e['aliases']: c['aliases'] = list(e['aliases'])
        for k in BIBLE_FIELDS:
            if e['descriptor'].get(k): c[k] = e['descriptor'][k]
        up = (e.get('upstream') or {}).get('series_bible.py') or {}
        c['origin'] = up.get('origin') or 'series-registry'
        if up.get('source_tiers') is not None: c['source_tiers'] = up['source_tiers']
        C.append(c)
    s = R.d['series']; return dict(series_id=R.series_id, canonical_title=s.get('title'), aliases=list(s.get('aliases') or []), world_setting=dict(s.get('world') or {}), characters=C)

def from_dot_bible(bible, bindings=None):
    """-> (entries, costumes, assets). assets: {entity_id: [{actor, variant, model_sheet_sha256, asset_key, status}]} as Dot recorded them."""
    B = bindings or {}; F = {}; names = {}
    for f in bible.get('facts') or []: F.setdefault(f['entity_id'], []).append(f)
    for a in bible.get('alias_bindings') or []: names.setdefault(a['entity_id'], []).append(a['alias'])
    def evidence(fs):
        ev = {}
        for f in fs:
            for x in f.get('evidence') or []:
                if x.get('crop_sha256'): ev[(x['chapter'], x['panel_id'], 'crop')] = dict(chapter=x['chapter'], panel=x['panel_id'], kind='crop', sha256=x['crop_sha256'], note=f['id'])
                elif x.get('record_sha256'): ev[(x['chapter'], x['panel_id'], 'record')] = dict(chapter=x['chapter'], panel=x['panel_id'], kind='record', sha256=x['record_sha256'], note=f['id'])
        return [ev[k] for k in sorted(ev)]
    def kind_of(i, fs):
        if (B.get(i) or {}).get('kind'): return B[i]['kind']
        dom = {f['domain'] for f in fs}
        if 'props' in dom: return 'prop'
        if 'environment' in dom and 'identity' not in dom or dom == {'environment'}: return 'location'
        return 'character' if dom & {'identity', 'visual', 'relationships', 'story', 'motion'} else 'effect'
    E = []; K = []
    for i, ent in sorted((bible.get('entity_registry') or {}).items()):
        fs = F.get(i, []); b = B.get(i) or {}; own = [f for f in fs if not (f['domain'] == 'visual' and f['field'] == 'costume')]; ev = evidence(own or fs)
        seen = any(f['kind'] in OBSERVED for f in fs) and bool(ev); nm = names.get(i) or []
        e = dict(id=i, kind=kind_of(i, fs), name=b.get('name') or (nm[0] if nm else None), aliases=nm[1:], level=b.get('level'), status='source-confirmed' if seen else 'inferred',
                 basis=None if seen else dict(text=f"Dot's bible draft lists it ({ent.get('status')}) without a panel observation behind it", facts=[f['id'] for f in fs]),
                 evidence=ev, descriptor=dict(facts=[dict(id=f['id'], chapter=f['chapter'], domain=f['domain'], field=f['field'], kind=f['kind'], value=f.get('value'), version=f.get('version')) for f in fs]),
                 upstream=dict(source='production-bible-v2-draft', scope=ent.get('scope'), status=ent.get('status'), review='CANDIDATE_NEEDS_REVIEW', actor=b.get('actor')),
                 unknowns=[] if (b.get('name') or nm) else ['name: the source gives none'])
        if b.get('actor') and b['actor'] not in e['aliases']: e['aliases'] = e['aliases'] + [b['actor']]
        E.append(e)
        for f in fs:
            if f['domain'] == 'visual' and f['field'] == 'costume':
                K.append(dict(id=f"{i}#{f['id']}", kind='costume', owner=i, state=f['id'], name=None, status='source-confirmed' if f['kind'] in OBSERVED and f.get('evidence') else 'inferred',
                              basis=None if f['kind'] in OBSERVED and f.get('evidence') else dict(text=f"costume fact of kind {f['kind']} in Dot's bible draft", facts=[f['id']]),
                              evidence=evidence([f]), descriptor=dict(value=f.get('value'), fact_version=f.get('version')), upstream=dict(source='production-bible-v2-draft', fact=f['id'], review=f.get('review_status'))))
    A = {}
    for a in bible.get('candidate_asset_registry') or []: A.setdefault(a['entity_id'], []).append({k: a.get(k) for k in ('actor', 'variant', 'model_sheet_sha256', 'model_digest', 'asset_key', 'status', 'source_fact_ids')})
    return E, K, A

def from_cast(cast):
    """cast-*.json of the chapter analyser: [{id, level, name, match:[words]}] -> {id: {level, name, match}}."""
    return {c['id']: dict(level=c.get('level'), name=c.get('name'), match=[m.lower() for m in c.get('match') or [] if m.strip()]) for c in (cast if isinstance(cast, list) else _load(cast))}

def from_model_sheets(view_manifest, base=None, origin=None):
    """Dot's view-manifest: {actor: {raw_sheet, raw_sheet_sha256, views:[{role, file, sha256}], ...}} -> {actor: asset dict for Registry.add_asset}.
    Hashes are the manifest's; Registry.check() compares them with the files. Generated turnarounds are reconstructions: provenance 'inferred'."""
    p = Path(view_manifest); V = _load(p); base = Path(base or p.parent); out = {}
    for actor, m in sorted(V.items()):
        if not isinstance(m, dict) or not m.get('views'): continue
        files = [dict(role=v['role'], path=str(base / v['file']), sha256=v['sha256']) for v in m['views']]
        if m.get('raw_sheet') and m.get('raw_sheet_sha256'): files.append(dict(role='sheet', path=str(base / m['raw_sheet']), sha256=m['raw_sheet_sha256']))
        for k in ('expression', 'neutral_expression'):
            x = m.get(k)
            if isinstance(x, dict) and x.get('file') and x.get('sha256'): files.append(dict(role=k, path=str(base / x['file']), sha256=x['sha256']))
        out[actor] = dict(asset_id='model-sheet', kind='model-sheet', status='draft', provenance='inferred', files=files, origin=origin or dict(by='Dot', source=str(p), note='candidate turnaround, not approved'))
    return out

def match_actor(who, cast):
    """The cast id a record's 'who' text names, by the cast file's match words (the longest word wins), else None. The catch-all (empty match) is not a match."""
    w = (who or '').lower(); best = None
    for i, c in cast.items():
        for m in c['match']:
            if m in w and (best is None or len(m) > best[0]): best = (len(m), i)
    return best and best[1]

def sightings(M, cast):
    """-> ({actor: [panel ids]}, [(panel, who)] not matched to anyone in the cast). Reads the panel analysis records the manifest lists."""
    seen = {}; un = []
    for p in M['panels']:
        if not p.get('analysis'): continue
        r = _load(p['analysis']['path'])
        for c in r.get('characters') or []:
            a = match_actor(c.get('who'), cast)
            if a: seen.setdefault(a, []); seen[a].append(p['id']) if p['id'] not in seen[a] else None
            else: un.append((p['short'], c.get('who')))
    return seen, un

def record_evidence(M, cast, confidence=('certain',)):
    """-> {actor: [evidence]}: the panels whose analysis record names that cast member with the stated confidence, as crop evidence
    (the hash of the panel picture the record was made from). A panel with no picture on disk gives nothing."""
    out = {}
    for p in M['panels']:
        if not p.get('analysis') or not (p.get('crop') or {}).get('sha256'): continue
        for c in _load(p['analysis']['path']).get('characters') or []:
            a = match_actor(c.get('who'), cast)
            if a and c.get('confidence') in confidence and not any(x['panel'] == p['id'] for x in out.get(a, [])):
                out.setdefault(a, []).append(dict(chapter=M['chapter'], panel=p['id'], kind='crop', sha256=p['crop']['sha256'], note='named in the panel analysis record'))
    return out

def panels_for_region(M, page_sha256, xywh):
    """The panels of a manifest whose crop was cut from that page (by the page's hash) and overlaps the region x, y, w, h in page pixels.
    Needs a recovered-crops list at intake (it carries each crop's page hash and place on the page). -> [panel dict]"""
    x, y, w, h = xywh; out = []
    for p in M['panels']:
        c = p.get('crop') or {}; b = c.get('raw_bbox_xyxy')
        if c.get('raw_page_sha256') != page_sha256 or not b or len(b) != 4: continue
        if min(b[2], x + w) > max(b[0], x) and min(b[3], y + h) > max(b[1], y): out.append(p)
    return out
