"""SERIES SOURCE CATALOG AND COVERAGE: one place that says, for a series, exactly what source exists, what is authorized,
and what every later stage has and has not accounted for. Data only. No picture, page or line of a source is stored or copied here:
an item is its SHA-256, its place in reading order and an opaque locator token. The private path behind a token lives in a private
map the caller keeps outside the repository. No model, no network, no clock: every question about time is asked with `at` (UTC).

CATALOG  series-catalog-1
  {format, version, rules, series_id, revision,
   permissions [{id, granted_by, granted_at, record_sha256, chapters 'all'|[n], kinds [..], expires_at|null, revoked_at|null, revoked_by, revoke_reason}],
   chapters    [{chapter, manifest_sha256|null,
                 items [{id, kind page|panel|script|narration, page, n, order, sha256, bytes, ledger {crop, record}|null, supersedes|null,
                         locator 'loc:<32 hex>', provenance {supplied_by, supplied_at, permission|null}}]}],
   facts       [{id, kind 'fact', subject, field, value, supersedes|null, spans}
                {id, kind 'event', actor, recipient|null, props [ids], causes [event ids], spans}],
   assets      [{id, entity, state, kind, sha256, locator, spans}],
   catalog_sha256}                                   span = {chapter, item, sha256, at [a, b]|null}: the item AND the bytes it had
AUTHORIZATION is never stored and never assumed: authorization(catalog, chapter, item, at) works it out from the permission record.
An item with no permission record, an unknown, incomplete, out-of-scope, not-yet-granted, expired or revoked one is BLOCKED.
A permission that is only written down is `declared`; it is `reviewed` only when the caller's verifier (studio/signer.py) names who signed it.

  as_of(catalog, N, at, registry=None)      canon facts, events and assets established in chapters <= N on usable items, and nothing else.
                                            A fact with no span is refused. Facts that disagree come back in `conflicts` with every span.
  check_as_of(catalog, N, at, answer)       the gate over any as-of answer, derived again from the catalog by other code
  coverage(catalog, N, downstream, at)      every panel covered, deliberately omitted (reason and who decided) or MISSING
  semantics(catalog, N, plan, at)           actors, recipients, props, causes and whole events of the catalog that a plan dropped
  check(catalog, at, ...)                   the catalog itself: numbering, order, duplicate hashes, changed bytes, permissions

RULES (cat-1). Every finding is in the form of FOUNDATION.md 2.1 with the exact units judged. PASS needs measured or reviewed evidence
and the full expected set; an empty input is never a PASS; a check that raises is a FAIL.
CAT-01  the catalog is well formed and matches its own SHA-256            CAT-06  every item is authorized at `at`
CAT-02  chapters are in order, none twice (a gap is NEEDS REVIEW)        CAT-07  provenance is complete; locators are opaque; no private path
CAT-03  pages and panels are numbered without gaps, in reading order     CAT-08  every fact and asset has spans bound to an item's bytes
CAT-04  no two items have the same bytes                                 CAT-09  facts that disagree are surfaced (NEEDS REVIEW)
CAT-05  the bytes behind an id are the recorded ones
CAT-ASOF-01  an as-of answer holds exactly what is established by then   CAT-ASOF-02  it hides no conflict
CAT-COV-01  every panel is covered or deliberately omitted               CAT-COV-05  nothing is used out of reading order
CAT-COV-02  nothing downstream names a unit the catalog lacks            CAT-COV-06  no blocked panel is used
CAT-COV-03  nothing is used twice                                        CAT-COV-07  plan/coverage.py agrees on the shot stage
CAT-COV-04  an omission has a reason and names who decided
CAT-SEM-01  no event of the chapter is dropped by the plan               CAT-SEM-04  ... nor a prop
CAT-SEM-02  ... nor its actor      CAT-SEM-03  ... nor its recipient     CAT-SEM-05  ... nor a cause
CAT-SEM-06  the plan cites no fact the catalog does not have by then
Meanings are never guessed: only ids, explicit bindings and overlapping spans are compared.

WHAT IS CALLED, NOT REDONE: series/core.py (hashes, ids, verdict order), series/reader_bridge.py manifest() and panel_ledger() (an intake
manifest is validated and read there), series/registry.py design_asset() (the design lookup and its SER-11), plan/coverage.py coverage()."""
import copy, datetime, hashlib, hmac, json, re, sys
from pathlib import Path
from series.core import sha_obj, is_sha, short, long, worst

FORMAT = 'series-catalog-1'; VERSION = 'series-catalog-1'; RULES = 'cat-1'; CHECKER = 'series/catalog.py'; ASOF = 'series-as-of-1'; COVERAGE = 'series-coverage-1'
KINDS = ('page', 'panel', 'script', 'narration'); STAGES = ('reader_units', 'beats', 'shots'); LOCATOR = re.compile(r'loc:[0-9a-f]{32}\Z')
UTC = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z'); PRIVATE = re.compile(r'://|^/|^~|\\|^[A-Za-z]:|[\w.+-]+@[\w-]+\.\w')
PROVEN = ('measured', 'reviewed')


class CatalogError(ValueError): pass


def need(ok, why):
    if not ok: raise CatalogError(why)


def utc(s):
    need(isinstance(s, str) and UTC.match(s) is not None, f'{s!r}: a UTC time like 2027-01-31T14:05:00Z is required')
    try: return datetime.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ')
    except ValueError: raise CatalogError(f'{s!r}: not a real time')


def body(c): return {k: v for k, v in c.items() if k != 'catalog_sha256'}
def seal(c): c['catalog_sha256'] = sha_obj(body(c)); return c
def sealed(c): return isinstance(c, dict) and is_sha(c.get('catalog_sha256')) and sha_obj(body(c)) == c['catalog_sha256']


def locator(private, secret):
    """The opaque token that stands for a private place. Keyed, so the token cannot be worked back or guessed from a path."""
    need(isinstance(secret, bytes) and len(secret) >= 16 and isinstance(private, str) and private, 'a private locator and a secret of 16 bytes or more')
    return 'loc:' + hmac.new(secret, private.encode(), hashlib.sha256).hexdigest()[:32]


# ---------------------------------------------------------------- building the record (data only)

def new(series_id):
    need(isinstance(series_id, str) and re.fullmatch(r'[a-z0-9][a-z0-9-]*', series_id) is not None, 'a series id (lower case letters, digits, hyphens)')
    return seal(dict(format=FORMAT, version=1, rules=RULES, series_id=series_id, revision=0, permissions=[], chapters=[], facts=[], assets=[]))


def _done(c): c['revision'] += 1; return seal(c)


def permit(c, id, granted_by, granted_at, record_sha256, chapters='all', kinds=KINDS, expires_at=None):
    """A permission record: who allowed what, when, and the hash of the document that says so (the document is not kept here)."""
    need(id and all(p['id'] != id for p in c['permissions']), f'{id!r}: a new permission id')
    need(isinstance(granted_by, str) and granted_by.strip() and is_sha(record_sha256), 'who granted it and the SHA-256 of the permission document')
    utc(granted_at); expires_at is None or utc(expires_at)
    need(chapters == 'all' or (isinstance(chapters, list) and chapters and all(type(n) is int for n in chapters)), "chapters: 'all' or a list of numbers")
    need(kinds and set(kinds) <= set(KINDS), f'kinds among {KINDS}')
    c['permissions'].append(dict(id=id, granted_by=granted_by, granted_at=granted_at, record_sha256=record_sha256, chapters=chapters, kinds=sorted(kinds),
                                 expires_at=expires_at, revoked_at=None, revoked_by=None, revoke_reason=None)); return _done(c)


def revoke(c, id, revoked_by, revoked_at, reason):
    p = next((p for p in c['permissions'] if p['id'] == id), None); need(p is not None, f'{id!r}: no such permission')
    need(isinstance(revoked_by, str) and revoked_by.strip() and isinstance(reason, str) and len(reason.strip()) >= 8, 'who revoked it and why'); utc(revoked_at)
    p.update(revoked_at=revoked_at, revoked_by=revoked_by, revoke_reason=reason); return _done(c)


def _chapter(c, n): return next((ch for ch in c['chapters'] if ch['chapter'] == n), None)
def _item(c, n, i): return next((x for x in (_chapter(c, n) or {}).get('items', []) if x['id'] == i), None)


def chapter(c, n, manifest_sha256=None):
    """Chapters are kept in the order they are entered: the catalog records, check() judges."""
    need(type(n) is int and n >= 1 and _chapter(c, n) is None, f'chapter {n!r}: a new whole number from 1')
    need(manifest_sha256 is None or is_sha(manifest_sha256), 'a manifest SHA-256 or None')
    c['chapters'].append(dict(chapter=n, manifest_sha256=manifest_sha256, items=[])); return _done(c)


def add_item(c, n, kind, supplied_by, supplied_at, locator, permission=None, raw=None, sha256=None, page=None, number=None, id=None, bytes_n=None, ledger=None, supersedes=None):
    """One page, panel, script or narration file. raw: its bytes, hashed here and dropped; or sha256 when it was hashed elsewhere.
    permission None is recorded as None: the item is then blocked, never assumed usable."""
    ch = _chapter(c, n); need(ch is not None, f'chapter {n}: enter the chapter first'); need(kind in KINDS, f'kind among {KINDS}')
    need((raw is None) != (sha256 is None), 'the bytes or their SHA-256, one of them')
    if raw is not None: need(isinstance(raw, bytes) and raw, 'non-empty bytes'); sha256 = hashlib.sha256(raw).hexdigest(); bytes_n = len(raw)
    need(is_sha(sha256), 'a SHA-256'); need(isinstance(locator, str) and LOCATOR.match(locator) is not None, 'an opaque locator token (catalog.locator), never a path')
    need(isinstance(supplied_by, str) and supplied_by.strip(), 'who supplied it'); utc(supplied_at)
    if kind in ('page', 'panel'): need(type(page) is int and page >= 1, 'a page number from 1')
    if kind == 'panel': need(type(number) is int and number >= 1, 'a panel number from 1')
    id = id or (f'page{page:03d}_panel_{number:03d}' if kind == 'panel' else f'page{page:03d}' if kind == 'page' else None)
    need(isinstance(id, str) and id and all(x['id'] != id for x in ch['items']), f'chapter {n}: item id {id!r} is missing or already there')
    need(supersedes is None or is_sha(supersedes), 'supersedes: the SHA-256 this id had before')
    ch['items'].append(dict(id=id, kind=kind, page=page, n=number, order=sum(1 for x in ch['items'] if x['kind'] == kind), sha256=sha256, bytes=bytes_n, ledger=ledger, supersedes=supersedes,
                            locator=locator, provenance=dict(supplied_by=supplied_by, supplied_at=supplied_at, permission=permission))); _done(c); return ch['items'][-1]


def from_manifest(c, M, supplied_by, supplied_at, permission, secret):
    """A chapter of series/intake.py. series/reader_bridge.py validates the manifest (its own hash, ids, order, counts) and gives the panel
    ledger; nothing of that is redone here. -> {locator token: private path}: the caller keeps it privately, it is not in the catalog."""
    from series import reader_bridge as RB
    try: RB.manifest(M, 'catalog intake')
    except (RB.BridgeError, KeyError, TypeError, AttributeError) as x: raise CatalogError(f'intake manifest refused by series/reader_bridge.py: {x}')
    need(M['series_id'] == c['series_id'], 'the manifest belongs to another series'); led = RB.panel_ledger(M); private = {}; ch = M['chapter']
    def loc(path): t = locator(path, secret); private[t] = path; return t
    chapter(c, ch, M['manifest_sha256'])
    for pg in M['pages']: add_item(c, ch, 'page', supplied_by, supplied_at, loc(pg['path']), permission, sha256=pg['sha256'], page=int(pg['id'][4:]), id=pg['id'], bytes_n=pg.get('bytes'))
    for p in M['panels']:
        crop = p.get('crop') or {}; h = led[p['id']]['crop'] or led[p['id']]['record']
        add_item(c, ch, 'panel', supplied_by, supplied_at, loc(crop.get('path') or f"{M['manifest_sha256']}:{p['id']}"), permission, sha256=h, page=p['page'], number=p['n'], id=p['id'], bytes_n=crop.get('bytes'), ledger=led[p['id']])
    for name, kind in (('script.json', 'script'), ('handover.json', 'script'), ('segments.json', 'narration')):
        a = (M.get('artifacts') or {}).get(name)
        if a: add_item(c, ch, kind, supplied_by, supplied_at, loc(a['path']), permission, sha256=a['sha256'], id=name, bytes_n=a.get('bytes'))
    return private


def span(c, n, item, at=None):
    """The span of a fact: this item of this chapter, with the bytes it has NOW. at: [a, b] inside its text, or None for the whole item."""
    x = _item(c, n, item); need(x is not None, f'chapter {n} has no item {item!r}'); return dict(chapter=n, item=item, sha256=x['sha256'], at=at)


def _bound(c, s):
    """'' when a span names an item of the catalog with the bytes it has, else why not."""
    if not isinstance(s, dict) or type(s.get('chapter')) is not int: return 'not a span'
    x = _item(c, s['chapter'], s.get('item'))
    if x is None: return f"chapter {s['chapter']} has no item {s.get('item')!r}"
    if x['sha256'] != s.get('sha256'): return f"{s['item']} of chapter {s['chapter']} no longer has the bytes the span was taken from"
    at = s.get('at')
    if at is not None and not (isinstance(at, list) and len(at) == 2 and all(type(v) is int for v in at) and 0 <= at[0] < at[1]): return 'at is not [a, b] with a < b'
    return ''


def _spans(c, id, spans):
    need(isinstance(spans, list) and bool(spans), f'{id}: never invent a source fact: it needs the exact source span that establishes it')
    for s in spans: need(not _bound(c, s), f'{id}: {_bound(c, s)}')
    return [dict(chapter=s['chapter'], item=s['item'], sha256=s['sha256'], at=s.get('at')) for s in spans]


def _new_id(c, id): need(isinstance(id, str) and id and all(f['id'] != id for f in c['facts'] + c['assets']), f'{id!r}: a new id')
def established(f): return min(s['chapter'] for s in f['spans'])


def add_fact(c, id, subject, field, value, spans, supersedes=None):
    """A canon fact. supersedes: the id of the fact this one replaces (the story itself changed it); without it two values are a conflict."""
    _new_id(c, id); S = _spans(c, id, spans); need(isinstance(subject, str) and subject and isinstance(field, str) and field, 'a subject id and a field')
    if supersedes is not None:
        old = next((f for f in c['facts'] if f['id'] == supersedes and f['kind'] == 'fact'), None)
        need(old is not None and (old['subject'], old['field']) == (subject, field) and established(old) <= min(s['chapter'] for s in S), f'{id}: supersedes an earlier fact about the same subject and field')
    c['facts'].append(dict(id=id, kind='fact', subject=subject, field=field, value=value, supersedes=supersedes, spans=S)); return _done(c)


def add_event(c, id, actor, spans, recipient=None, props=(), causes=()):
    """Something that happens: who does it, to whom, with what, and which earlier events cause it. Ids only; no meaning is stored."""
    _new_id(c, id); S = _spans(c, id, spans); need(isinstance(actor, str) and actor, 'an actor id'); first = min(s['chapter'] for s in S)
    for k in causes:
        e = next((f for f in c['facts'] if f['id'] == k and f['kind'] == 'event'), None)
        need(e is not None and established(e) <= first, f'{id}: cause {k!r} is not an event established by chapter {first}; a cause revealed later is its own fact')
    c['facts'].append(dict(id=id, kind='event', actor=actor, recipient=recipient, props=sorted(props), causes=list(causes), spans=S)); return _done(c)


def add_asset(c, id, entity, sha256, spans, locator, state=None, kind='model-sheet'):
    _new_id(c, id); need(is_sha(sha256) and LOCATOR.match(str(locator)) is not None and isinstance(entity, str) and entity, 'an entity id, a SHA-256 and an opaque locator')
    c['assets'].append(dict(id=id, entity=entity, state=state, kind=kind, sha256=sha256, locator=locator, spans=_spans(c, id, spans))); return _done(c)


# ---------------------------------------------------------------- authorization

def authorization(c, n, item, at, verify=None):
    """-> {state 'authorized'|'blocked', reason, permission, proof 'declared'|'reviewed'|None, reviewer}. Worked out, never read from the record."""
    t = utc(at); pid = (item.get('provenance') or {}).get('permission')
    def out(state, reason, proof=None, reviewer=None): return dict(state=state, reason=reason, permission=pid, proof=proof, reviewer=reviewer)
    if not pid: return out('blocked', 'no permission record: unusable, never assumed')
    p = next((p for p in c['permissions'] if p['id'] == pid), None)
    if p is None: return out('blocked', f'permission {pid!r} is not in the catalog')
    try: g = utc(p.get('granted_at')); x = p.get('expires_at') and utc(p['expires_at']); r = p.get('revoked_at') and utc(p['revoked_at'])
    except CatalogError: return out('blocked', f'permission {pid!r} has a malformed time')
    if not (is_sha(p.get('record_sha256')) and isinstance(p.get('granted_by'), str) and p['granted_by'].strip()): return out('blocked', f'permission {pid!r} names no grantor or no document')
    if p.get('chapters') != 'all' and n not in (p.get('chapters') or []): return out('blocked', f'permission {pid!r} does not cover chapter {n}')
    if item.get('kind') not in (p.get('kinds') or []): return out('blocked', f"permission {pid!r} does not cover a {item.get('kind')}")
    if g > t: return out('blocked', f"permission {pid!r} is granted only at {p['granted_at']}")
    if r and r <= t: return out('blocked', f"permission {pid!r} was revoked at {p['revoked_at']} by {p.get('revoked_by')}")
    if x and x <= t: return out('blocked', f"permission {pid!r} expired at {p['expires_at']}")
    who = verify(copy.deepcopy(p)) if verify else None
    return out('authorized', f"permission {pid!r} of {p['granted_by']}", 'reviewed' if who else 'declared', who or None)


def _usable(c, upto, at):
    """{(chapter, item id)} of the authorized items of chapters <= upto."""
    return {(ch['chapter'], x['id']) for ch in c['chapters'] if ch['chapter'] <= upto for x in ch['items'] if authorization(c, ch['chapter'], x, at)['state'] == 'authorized'}


# ---------------------------------------------------------------- findings (FOUNDATION.md 2.1)

def finding(c, rule, verdict, entity, unit, units, expected, observed, fn, kind='measured', source='catalog ids and hashes', **more):
    """One record in contract form. A PASS on evidence that is not measured or reviewed is lowered to NEEDS REVIEW here, in one place."""
    units = [str(u) for u in units]; h = c.get('catalog_sha256') if isinstance(c, dict) else None; sid = c.get('series_id') if isinstance(c, dict) else None
    if verdict == 'PASS' and (kind not in PROVEN or not units): verdict = 'NEEDS REVIEW'; observed = f'{observed} (evidence {kind}: not proof)' if units else 'nothing to judge: an empty input is never a pass'
    art = f'series-catalog:{sid}'; uid = f"{unit}:{hashlib.sha256(json.dumps(units).encode()).hexdigest()[:12]}"
    key = '|'.join(str(x).replace('|', '/') for x in (rule, entity, uid, art, (c.get('revision') if isinstance(c, dict) else None), h, h, RULES, VERSION))
    return dict(rule=rule, verdict=verdict, shot=None, frames=None, expected=expected, observed=observed, key=key, entity=entity, unit=unit, units=units,
                evidence=dict(kind=kind, artifact=art, sha256=h, checker=f'{CHECKER}:{fn}', checker_version=VERSION, source=source), **more)


def _judge(c, rule, entity, unit, every, bad, expected, fn, review=(), said='', **k):
    """FAIL with exactly the bad units; else NEEDS REVIEW with the open ones; else PASS with the full expected set."""
    if bad: return finding(c, rule, 'FAIL', entity, unit, bad, expected, said or ', '.join(map(str, bad)), fn, **k)
    if review: return finding(c, rule, 'NEEDS REVIEW', entity, unit, review, expected, said or ', '.join(map(str, review)), fn, **k)
    return finding(c, rule, 'PASS', entity, unit, every, expected, f'{len(list(every))} {unit}s judged, none at fault', fn, **k)


def _na(c, rule, entity, unit, expected, type_, text, fn):
    return finding(c, rule, 'NOT APPLICABLE', entity, unit, [], expected, text, fn, reason=dict(type=type_, text=text))


def verdict(F):
    """PASS only when there is something judged and all of it passes. series/core.py orders the verdicts."""
    V = [dict(verdict=f['verdict']) for f in F if f['verdict'] != 'NOT APPLICABLE']
    return worst(V) if V else 'NEEDS REVIEW'


def _gate(rule, fn):
    """A check that raises is a FAIL (never a silent pass, never a crash that reads as 'no findings')."""
    def wrap(f):
        def run(c, *a, **k):
            try: return f(c, *a, **k)
            except Exception as x:
                bad = [finding(c if isinstance(c, dict) else {}, rule, 'FAIL', 'catalog', 'check', [fn], 'the check runs to its end', f'{type(x).__name__}: {x}', fn)]
                return dict(format=COVERAGE, rows=[], findings=bad, verdict='FAIL') if fn == 'coverage' else bad
        run.__name__ = fn; run.__doc__ = f.__doc__; return run
    return wrap


# ---------------------------------------------------------------- "as of" queries

def as_of(c, n, at, registry=None):
    """What is canon up to and including chapter n: facts and events established by then on items that are authorized at `at`, with only
    the spans of chapters <= n. Something first established later is not in the answer in any form, not even as a name in a list.
    registry: a series.registry.Registry; its design_asset() is asked for every entity of the answer (its own rule SER-11 applies)."""
    need(sealed(c) and c.get('format') == FORMAT, 'the catalog does not match its own SHA-256'); need(type(n) is int and _chapter(c, n) is not None, f'chapter {n!r} is not in the catalog')
    ok = _usable(c, n, at); seen = {}; blocked = []; refused = []
    ref = lambda f: hashlib.sha256(str(f.get('id')).encode()).hexdigest()[:12]      # check() names it; an as-of answer does not: an id can give something away
    for f in c['facts']:
        S = f.get('spans')
        if not S: refused.append(dict(ref=ref(f), reason='no source span: never invent a source fact')); continue
        why = next((w for w in map(lambda s: _bound(c, s), S) if w), '')
        if why:
            if all(isinstance(s, dict) and type(s.get('chapter')) is int and s['chapter'] <= n for s in S): refused.append(dict(ref=ref(f), reason='a span is not bound to an item of the catalog and its bytes'))
            continue
        if min(s['chapter'] for s in S) > n: continue
        keep = [copy.deepcopy(s) for s in S if s['chapter'] <= n and (s['chapter'], s['item']) in ok]
        if not keep: blocked.append(dict(id=f['id'], reason='every source item it rests on is blocked')); continue
        seen[f['id']] = dict(copy.deepcopy({k: v for k, v in f.items() if k != 'spans'}), spans=keep, established=min(s['chapter'] for s in keep))
    for f in seen.values():
        if f['kind'] == 'event': f['causes'] = [k for k in f['causes'] if k in seen]
        elif f['supersedes'] not in seen: f['supersedes'] = None
    old = {f['supersedes'] for f in seen.values() if f['kind'] == 'fact' and f['supersedes']}
    groups = {}
    for f in seen.values():
        if f['kind'] == 'fact' and f['id'] not in old: groups.setdefault((f['subject'], f['field']), []).append(f)
    conflicts = [dict(subject=s, field=k, facts=sorted(G, key=lambda f: f['id'])) for (s, k), G in sorted(groups.items()) if len({sha_obj(f['value']) for f in G}) > 1]
    hid = {f['id'] for g in conflicts for f in g['facts']}
    assets = []
    for a in c['assets']:
        S = a.get('spans') or []
        if S and not any(_bound(c, s) for s in S) and all(s['chapter'] <= n for s in S) and all((s['chapter'], s['item']) in ok for s in S): assets.append(copy.deepcopy(a))
    out = dict(format=ASOF, version=VERSION, series_id=c['series_id'], chapter=n, at=at, catalog_sha256=c['catalog_sha256'],
               facts=sorted((f for i, f in seen.items() if i not in old and i not in hid), key=lambda f: f['id']), conflicts=conflicts,
               superseded=sorted((f for i, f in seen.items() if i in old), key=lambda f: f['id']), assets=sorted(assets, key=lambda a: a['id']), blocked=blocked, refused=refused, designs=[])
    if registry is not None:
        E = {f.get('subject') or f.get('actor') for f in seen.values()} | {f.get('recipient') for f in seen.values()} | {p for f in seen.values() for p in f.get('props') or []} | {a['entity'] for a in assets}
        for e in sorted(x for x in E if x and registry.get(x)):
            r = registry.design_asset(e, None, n); out['designs'].append({k: r.get(k) for k in ('rule', 'verdict', 'subject', 'observed', 'action', 'entity', 'state', 'asset_status', 'cache_key')})
    out['answer_sha256'] = sha_obj(out); return out


def design(registry, entity, n, state=None):
    """The design asset of an entity for chapter n. This IS series/registry.py design_asset(): nothing first seen after n is handed out (SER-11)."""
    return registry.design_asset(entity, state, n)


@_gate('CAT-ASOF-01', 'check_as_of')
def check_as_of(c, n, at, answer):
    """The gate over an as-of answer, whoever made it. What may be in it is derived here from the catalog, by code that shares nothing with as_of()."""
    need(sealed(c), 'the catalog does not match its own SHA-256'); fn = 'check_as_of'; ent = f'chapter:{n}'; F = []
    items = {(ch['chapter'], x['id']): x for ch in c['chapters'] for x in ch['items']}; live = _usable(c, n, at); raw = {f['id']: f for f in c['facts']}; rawa = {a['id']: a for a in c['assets']}
    def by_then(s): return type(s.get('chapter')) is int and s['chapter'] <= n and (s['chapter'], s.get('item')) in live and items[(s['chapter'], s['item'])]['sha256'] == s.get('sha256')
    may = {i: [s for s in f.get('spans') or [] if by_then(s)] for i, f in raw.items() if not any(_bound(c, s) for s in f.get('spans') or [])}; may = {i: S for i, S in may.items() if S}
    gone = {f['supersedes'] for i, f in raw.items() if i in may and f['kind'] == 'fact' and f.get('supersedes') in may}
    got = [(part, f) for part in ('facts', 'superseded') for f in answer.get(part) or []] + [('conflicts', f) for g in answer.get('conflicts') or [] for f in g.get('facts') or []]
    ids = [f.get('id') for _, f in got]; bad = []
    if answer.get('catalog_sha256') != c['catalog_sha256'] or answer.get('chapter') != n: bad.append('answer:made from another catalog or chapter')
    bad += [f'duplicate:{i}' for i in sorted({i for i in ids if ids.count(i) > 1}, key=str)]
    for part, f in got:
        i = f.get('id')
        if i not in may: bad.append(f"extra:{i}:{'not in the catalog' if i not in raw else 'not established on a usable source by chapter ' + str(n)}"); continue
        S = f.get('spans') or []
        if not S or any(s not in may[i] for s in S): bad.append(f'span:{i}:a span that is not a usable source span of chapters <= {n}')
        same = {k: v for k, v in f.items() if k not in ('spans', 'established', 'causes', 'supersedes')} == {k: v for k, v in raw[i].items() if k not in ('spans', 'causes', 'supersedes')}
        if not same: bad.append(f'changed:{i}:its content is not what the catalog holds')
        if any(k not in may for k in f.get('causes') or []) or (f.get('supersedes') and f['supersedes'] not in may): bad.append(f'link:{i}:names a fact that is not established by chapter {n}')
        if (part == 'superseded') != (i in gone): bad.append(f'state:{i}:listed as {part} against the catalog')
    bad += [f'missing:{i}' for i in sorted(set(may) - set(ids))]
    for a in answer.get('assets') or []:
        r = rawa.get(a.get('id')); S = (r or {}).get('spans') or []
        if r is None or a != r or not S or not all(by_then(s) for s in S): bad.append(f"extra-asset:{a.get('id')}:not an asset made only from usable sources of chapters <= {n}")
    F.append(_judge(c, 'CAT-ASOF-01', ent, 'fact', sorted(may), bad, f'exactly the facts and assets established on usable sources by chapter {n}; none later, none without a span', fn) if may or bad
             else _na(c, 'CAT-ASOF-01', ent, 'fact', 'facts established by then', 'no-facts', f'the catalog has no usable fact by chapter {n} and the answer gives none', fn))
    want = {}
    for i in may:
        f = raw[i]
        if f['kind'] == 'fact' and i not in gone: want.setdefault((f['subject'], f['field']), []).append(i)
    want = {k: sorted(v) for k, v in want.items() if len({sha_obj(raw[i]['value']) for i in v}) > 1}
    shown = {(g.get('subject'), g.get('field')): sorted(f.get('id') for f in g.get('facts') or []) for g in answer.get('conflicts') or []}; settled = {f.get('id') for f in answer.get('facts') or []}
    hidden = [f'{s}.{k}:{"+".join(v)}' for (s, k), v in sorted(want.items()) if shown.get((s, k)) != v or settled & set(v)] + [f'{s}.{k}:not a conflict' for (s, k) in sorted(set(shown) - set(want), key=str)]
    F.append(_judge(c, 'CAT-ASOF-02', ent, 'conflict', [f'{s}.{k}' for s, k in sorted(want)], hidden, 'every disagreement is shown with all its facts and spans; none is settled silently', fn) if want or hidden
             else _na(c, 'CAT-ASOF-02', ent, 'conflict', 'conflicts shown', 'no-conflict', f'no two usable facts disagree by chapter {n}', fn))
    return F


# ---------------------------------------------------------------- coverage of a chapter by the stages after it

def downstream(reader_unit_map=None, plan=None, seed=None, omitted=(), deciders=None, units_are_panels=False):
    """The neutral record coverage() reads, from what the existing stages write:
      reader_unit_map   chapter_context['reader_unit_map'] of series/reader_bridge.py: [{unit, panel, ...}]
      plan              a plan-2 of plan/planner.py: beats (through its actions), shots, excluded
      seed              a shot-seed-1 of series/shotseed.py: shots with source and carried panels, excluded
    plan-2 does not record WHO excluded a unit: deciders {unit: who} supplies it, else the omission is a finding.
    -> {reader_units [{id, panel}], beats [{id, units|panels}], shots [{id, beats|units|panels}], omitted [{kind, id, reason, by}]}"""
    D = dict(omitted=[dict(o) for o in omitted])
    if reader_unit_map is not None: D['reader_units'] = [dict(id=u['unit'], panel=u['panel']) for u in reader_unit_map]
    if plan is not None:
        key = 'panels' if units_are_panels else 'units'; fix = (lambda u: long(u) or u) if units_are_panels else (lambda u: u); D['beats'] = []
        for b in plan['beats']:
            U = []
            for a in plan['actions']:
                if a.get('beat') == b['id'] and fix(a['unit']) not in U: U.append(fix(a['unit']))
            D['beats'].append({'id': b['id'], key: U})
        D['shots'] = [dict(id=s['id'], beats=list(s['beats'])) for s in plan['shots']]
        D['omitted'] += [dict(kind='panel' if units_are_panels else 'unit', id=fix(x['unit']), reason=x.get('reason'), by=(deciders or {}).get(x['unit'])) for x in plan.get('excluded') or []]
    elif seed is not None:
        D['shots'] = [dict(id=s['id'], panels=[long(p) or p for p in s['source_panels']] + [long(k['panel']) or k['panel'] for k in s.get('carried') or []]) for s in seed['shots']]
        D['omitted'] += [dict(kind='panel', id=long(x['panel']) or x['panel'], reason=x.get('reason'), by=(deciders or {}).get(x['panel'], 'tool:series/shotseed.py')) for x in seed.get('excluded') or []]
    return D


@_gate('CAT-COV-01', 'coverage')
def coverage(c, n, D, at):
    """-> {format, rows [{unit, status covered|omitted|MISSING|BLOCKED, stage, detail, authorization}], findings, verdict}.
    The expected set is the chapter's panels as the catalog holds them; nothing the later stages say can shrink it."""
    need(sealed(c), 'the catalog does not match its own SHA-256'); ch = _chapter(c, n); need(ch is not None, f'chapter {n} is not in the catalog'); fn = 'coverage'; ent = f'chapter:{n}'
    P = [x for x in ch['items'] if x['kind'] == 'panel']; ids = [x['id'] for x in P]; pos = {i: k for k, i in enumerate(ids)}; stages = [s for s in STAGES if isinstance(D.get(s), list)]
    if not P or not stages:
        F = [finding(c, 'CAT-COV-01', 'FAIL', ent, 'panel', ids or ['(none)'], 'panels in the catalog and at least one later stage to account for them', 'no panels' if not P else 'no reader units, beats or shots were given: nothing is covered', fn)]
        return dict(format=COVERAGE, chapter=n, rows=[dict(unit=i, status='MISSING', stage=None, detail=[], authorization=None) for i in ids], findings=F, verdict='FAIL')
    auth = {x['id']: authorization(c, n, x, at) for x in P}; RU, B, S = (D.get(s) if s in stages else None for s in STAGES); extra = []; dup = []
    for s in stages:
        got = [r.get('id') for r in D[s]]; dup += [f'{s}:{i}' for i in sorted({i for i in got if got.count(i) > 1}, key=str)]
    def claims(rows, key, kind, known, stage):
        """{upstream id: [record ids that claim it]} in order; unknown upstream ids and repeats inside one record are noted."""
        M = {}
        for r in rows:
            L = r.get(key) or []
            dup.extend(f'{stage}:{r.get("id")}:{kind}:{i}' for i in sorted({i for i in L if L.count(i) > 1}, key=str))
            for i in dict.fromkeys(L):
                if i not in known: extra.append(f'{stage}:{r.get("id")}:{kind}:{i}')
                else: M.setdefault(i, []).append(r.get('id'))
        return M
    carry = {}                                               # (stage, kind of upstream) -> {upstream id: [carriers]}
    if RU is not None:
        m = {}
        for u in RU:
            if u.get('panel') not in pos: extra.append(f"reader_units:{u.get('id')}:panel:{u.get('panel')}")
            else: m.setdefault(u['panel'], []).append(u.get('id'))
        carry[('reader_units', 'panel')] = m
    units = {u.get('id') for u in RU or []}
    if B is not None: carry[('beats', 'unit')] = claims(B, 'units', 'unit', units, 'beats'); carry[('beats', 'panel')] = claims(B, 'panels', 'panel', pos, 'beats')
    beats = {b.get('id') for b in B or []}
    if S is not None:
        carry[('shots', 'beat')] = claims(S, 'beats', 'beat', beats, 'shots'); carry[('shots', 'unit')] = claims(S, 'units', 'unit', units, 'shots'); carry[('shots', 'panel')] = claims(S, 'panels', 'panel', pos, 'shots')
    exclusive = [('beats', 'unit')] + ([('shots', 'unit')] if B is None else []) + ([('shots', 'panel')] if B is None and RU is None else []) + ([('beats', 'panel')] if RU is None else [])
    soft = [f'shots:beat:{i}:shown by {"+".join(map(str, v))}' for i, v in sorted(carry.get(('shots', 'beat'), {}).items(), key=str) if len(v) > 1]
    for k in exclusive: dup += [f'{k[0]}:{k[1]}:{i}:claimed by {"+".join(map(str, v))}' for i, v in sorted(carry.get(k, {}).items(), key=str) if len(v) > 1]
    kinds = dict(panel=set(pos), unit=units, beat=beats); om = {}; bad_om = []
    for o in D.get('omitted') or []:
        k = (o.get('kind'), o.get('id')); why = []
        if k[0] not in kinds or k[1] not in kinds[k[0]]: why.append('names nothing that exists')
        if not isinstance(o.get('reason'), str) or len(o['reason'].strip()) < 8: why.append('no reason recorded')
        if not isinstance(o.get('by'), str) or not o['by'].strip(): why.append('nobody is recorded as having decided it')
        if k in om: why.append('listed twice')
        if why: bad_om.append(f'{k[0]}:{k[1]}:' + ', '.join(why))
        else: om[k] = o
    upstream = dict(reader_units='panel', beats='unit' if RU is not None else 'panel', shots='beat' if B is not None else 'unit' if RU is not None else 'panel'); down = dict(reader_units='unit', beats='beat', shots='shot')
    rows = []; used = set(); final = {}
    for p in ids:
        level = [('panel', p)]; status = 'covered'; at_stage = None; detail = []; left = []
        for s in stages:
            nxt = []; lost = []
            for kind, i in level:
                got = carry.get((s, kind), {}).get(i) if kind == upstream[s] else None
                if got:
                    nxt += [(down[s], g) for g in got]
                    if (kind, i) in om: bad_om.append(f'{kind}:{i}:left out on purpose and used by {s} all the same')
                elif (kind, i) in om: left.append(f'{kind}:{i}')
                else: lost.append(f'{kind}:{i}')
            if s == stages[0] and nxt: used.add(p)
            if lost: status, at_stage, detail = 'MISSING', s, lost; break
            if not nxt: status, at_stage, detail = 'omitted', s, left; break
            level = list(dict.fromkeys(nxt))
        else: detail = [f'{k}:{i}' for k, i in level] + left; final[p] = [i for _, i in level]
        if auth[p]['state'] != 'authorized' and p not in used and status != 'omitted': status, at_stage, detail = 'BLOCKED', None, [auth[p]['reason']]
        rows.append(dict(unit=p, status=status, stage=at_stage, detail=detail, authorization=auth[p]['state']))
    miss = [r for r in rows if r['status'] == 'MISSING']; F = []; bad_om = list(dict.fromkeys(bad_om))
    F.append(_judge(c, 'CAT-COV-01', ent, 'panel', ids, [r['unit'] for r in miss], 'every panel of the chapter is covered at every stage, or left out on purpose with a reason and a decider', fn,
                    said='; '.join(f"{r['unit']} lost at {r['stage']} ({', '.join(r['detail'])})" for r in miss), stages=stages))
    F.append(_judge(c, 'CAT-COV-02', ent, 'reference', [f'{s}:{r.get("id")}' for s in stages for r in D[s]], extra, 'every unit a later stage names is in the catalog or in the stage before it', fn))
    F.append(_judge(c, 'CAT-COV-03', ent, 'reference', [f'{s}:{r.get("id")}' for s in stages for r in D[s]], dup, 'nothing is listed or claimed twice (a beat in two shots is looked at by a person)', fn, review=soft))
    allo = [f"{o.get('kind')}:{o.get('id')}" for o in D.get('omitted') or []]
    F.append(_judge(c, 'CAT-COV-04', ent, 'omission', allo, bad_om, 'an omission names something that exists, gives a reason of 8 characters or more and says who decided', fn) if allo
             else _na(c, 'CAT-COV-04', ent, 'omission', 'omissions with a reason and a decider', 'no-omissions', 'nothing was left out on purpose', fn))
    okre = {(o.get('stage'), o.get('id')) for o in D.get('reordered') or [] if isinstance(o.get('reason'), str) and len(o['reason'].strip()) >= 8 and isinstance(o.get('by'), str) and o['by'].strip()}
    back = []; told = []; place = {}
    def run(stage, seq):
        high = None; prev = None
        for i, k in seq:
            if k is None: continue
            if high is not None and k < high: (told if (stage, i) in okre else back).append(f'{stage}:{i}:before {prev}')
            else: high, prev = k, i
    if RU is not None:
        run('reader_units', [(u.get('id'), pos.get(u.get('panel'))) for u in RU])
        for k, u in enumerate(RU): place.setdefault(('unit', u.get('id')), k)
    for i, k in pos.items(): place[('panel', i)] = k
    if B is not None:
        key = lambda b: min((place[(kd, i)] for kd, f in (('unit', 'units'), ('panel', 'panels')) for i in b.get(f) or [] if (kd, i) in place), default=None)
        run('beats', [(b.get('id'), key(b)) for b in B])
        for k, b in enumerate(B): place.setdefault(('beat', b.get('id')), k)
    if S is not None:
        key = lambda s: min((place[(kd, i)] for kd, f in (('beat', 'beats'), ('unit', 'units'), ('panel', 'panels')) for i in s.get(f) or [] if (kd, i) in place), default=None)
        run('shots', [(s.get('id'), key(s)) for s in S])
    F.append(_judge(c, 'CAT-COV-05', ent, 'reference', [f'{s}:{r.get("id")}' for s in stages for r in D[s]], back, 'each stage uses the source in reading order, or records who reordered it and why', fn, review=told))
    blocked_used = [f"{p}:{auth[p]['reason']}" for p in ids if p in used and auth[p]['state'] != 'authorized']; idle = [f"{r['unit']}:{r['detail'][0]}" for r in rows if r['status'] == 'BLOCKED']
    F.append(_judge(c, 'CAT-COV-06', ent, 'panel', ids, blocked_used, 'no panel is used without a permission that holds at ' + at, fn, review=idle,
                    said=('used while blocked: ' + '; '.join(blocked_used)) if blocked_used else ('blocked and unused, so the chapter cannot be fully covered: ' + '; '.join(idle)) if idle else ''))
    if S is not None: F.append(_agree(c, ent, ids, rows, final, om, fn))
    return dict(format=COVERAGE, chapter=n, catalog_sha256=c['catalog_sha256'], at=at, stages=stages, rows=rows, findings=F, verdict=verdict(F),
                counts={k: sum(1 for r in rows if r['status'] == k) for k in ('covered', 'omitted', 'MISSING', 'BLOCKED')})


def _agree(c, ent, ids, rows, final, om, fn):
    """CAT-COV-07: plan/coverage.py (COV-01, COV-02) is run on the shot stage as this module resolved it; both must name the same unaccounted panels."""
    sh = {i: short(i) for i in ids}
    if not all(sh.values()): return _na(c, 'CAT-COV-07', ent, 'panel', 'plan/coverage.py agrees', 'ids-not-in-its-form', 'plan/coverage.py reads only ids like page001_panel_002', fn)
    R = Path(__file__).resolve().parent.parent
    if str(R) not in sys.path: sys.path.insert(0, str(R))
    from plan import coverage as PCOV
    per = {}
    for p, shots in final.items():
        for s in shots: per.setdefault(s, []).append(sh[p])
    excluded = {sh[r['unit']]: (om.get(('panel', r['unit'])) or {}).get('reason') or 'every unit of it was left out on purpose' for r in rows if r['status'] == 'omitted'}
    theirs = PCOV.coverage(set(sh.values()), [], [dict(id=s, panel=','.join(v)) for s, v in per.items()], excluded)
    said = {x for r in theirs if r['rule'] in ('COV-01', 'COV-02') and r['verdict'] == 'FAIL' for x in re.findall(r'\d{3}_\d{3}', r['observed'])}
    mine = {sh[r['unit']] for r in rows if r['status'] in ('MISSING', 'BLOCKED')}
    return _judge(c, 'CAT-COV-07', ent, 'panel', ids, sorted(said ^ mine), 'plan/coverage.py and this check name the same unaccounted panels', fn, source=f'plan/coverage.py {PCOV.RULES} against this catalog')


# ---------------------------------------------------------------- what a plan dropped of the catalog's events

def plan_events(plan, reader_unit_map, bindings=None, omitted=()):
    """A plan-2 in the neutral form semantics() reads. A plan action taken from the source carries its unit and span; the reader unit map
    turns those into (panel, offsets in the reader's text). bindings {plan id: catalog entity id}. Designed actions have no span and match nothing."""
    U = {u['unit']: u for u in reader_unit_map}; props = {p['id'] for p in plan.get('props') or []}; E = []
    for a in plan['actions']:
        pv = a.get('prov') or {}; u = U.get(a.get('unit')); S = []
        if pv.get('kind') == 'source' and u and isinstance(pv.get('span'), list): S = [dict(item=u['panel'], at=[u['at'][0] + pv['span'][0], u['at'][0] + pv['span'][1]])]
        E.append(dict(id=a['id'], facts=[], spans=S, actor=a.get('actor'), recipient=a.get('recipient'), props=[a['target']] if a.get('target') in props else [], causes=[a['because_of']] if a.get('because_of') else []))
    return dict(events=E, bindings=dict(bindings or {}), omitted=[dict(o) for o in omitted])


@_gate('CAT-SEM-01', 'semantics')
def semantics(c, n, plan, at):
    """Events of chapter n in the catalog against a plan {events [{id, facts [fact ids], spans [{item, at}], actor, recipient, props, causes}],
    bindings {plan id: catalog id}, omitted [{fact, role None|'actor'|'recipient'|'prop:ID'|'cause:ID', reason, by}]}.
    A plan event answers a catalog event when it cites its id or when a span of each lies on the same item and overlaps. Nothing else is compared."""
    need(sealed(c), 'the catalog does not match its own SHA-256'); need(_chapter(c, n) is not None, f'chapter {n} is not in the catalog'); fn = 'semantics'; ent = f'chapter:{n}'
    A = as_of(c, n, at); known = {f['id']: f for part in ('facts', 'superseded') for f in A[part]} | {f['id']: f for g in A['conflicts'] for f in g['facts']}
    here = {i: [s for s in f['spans'] if s['chapter'] == n] for i, f in known.items() if f['kind'] == 'event'}; here = {i: S for i, S in sorted(here.items()) if S}
    bind = plan.get('bindings') or {}; b = lambda x: bind.get(x, x); PE = plan.get('events') or []
    om = {(o.get('fact'), o.get('role')) for o in plan.get('omitted') or [] if isinstance(o.get('reason'), str) and len(o['reason'].strip()) >= 8 and isinstance(o.get('by'), str) and o['by'].strip()}
    def overlap(S, T): return any(s['item'] == t.get('item') and s['at'] and t.get('at') and s['at'][0] < t['at'][1] and t['at'][0] < s['at'][1] for s in S for t in T)
    match = {i: [e for e in PE if i in (e.get('facts') or []) or overlap(S, e.get('spans') or [])] for i, S in here.items()}
    lost = {r: [] for r in ('event', 'actor', 'recipient', 'prop', 'cause')}; excused = []
    def drop(role, i, what=None):
        tag = None if role == 'event' else role if what is None or role in ('actor', 'recipient') else f'{role}:{what}'
        (excused if (i, tag) in om or (i, None) in om else lost[role]).append(f'{i}:{what}' if what else i)
    for i, M in match.items():
        f = known[i]
        if not M: drop('event', i); continue
        if f['actor'] not in {b(e.get('actor')) for e in M}: drop('actor', i, f['actor'])
        if f['recipient'] and f['recipient'] not in {b(e.get('recipient')) for e in M}: drop('recipient', i, f['recipient'])
        for p in f['props']:
            if p not in {b(x) for e in M for x in e.get('props') or []}: drop('prop', i, p)
        for k in f['causes']:
            if k in here and not {e.get('id') for e in match[k]} & {x for e in M for x in e.get('causes') or []}: drop('cause', i, k)
    every = list(here); F = []
    if not every: return [finding(c, 'CAT-SEM-01', 'NEEDS REVIEW', ent, 'event', [], 'events of the chapter to compare', f'the catalog holds no usable event of chapter {n}: nothing was compared, which is not a pass', fn)]
    for rule, role, exp in (('CAT-SEM-01', 'event', 'every event of the chapter is answered by a plan event (cited id or overlapping span) or left out on record'), ('CAT-SEM-02', 'actor', 'the plan keeps the actor of every event'),
                            ('CAT-SEM-03', 'recipient', 'the plan keeps the recipient of every event that has one'), ('CAT-SEM-04', 'prop', 'the plan keeps every prop of every event'), ('CAT-SEM-05', 'cause', 'the plan keeps every causal link between events of the chapter')):
        F.append(_judge(c, rule, ent, 'event', every, lost[role], exp, fn, said=f'dropped {role}: ' + ', '.join(lost[role]) if lost[role] else '', excused=sorted(excused)))
    held = [x.get('id') or x.get('ref') for x in A['blocked'] + A['refused']]
    if held: F.append(finding(c, 'CAT-SEM-01', 'NEEDS REVIEW', ent, 'held fact', held, 'every fact of the catalog can be used', 'blocked or refused facts were left out of the comparison: it is not complete', fn))
    cited = sorted({f'{e.get("id")}:{i}' for e in PE for i in e.get('facts') or [] if i not in known})
    F.append(_judge(c, 'CAT-SEM-06', ent, 'plan event', [str(e.get('id')) for e in PE], cited, f'the plan cites only facts the catalog has by chapter {n}', fn) if PE
             else finding(c, 'CAT-SEM-06', 'FAIL', ent, 'plan event', ['(none)'], 'a plan with events', 'the plan has no events', fn))
    return F


# ---------------------------------------------------------------- completeness of the catalog itself

def _shape(c):
    need(isinstance(c, dict) and c.get('format') == FORMAT and c.get('rules') == RULES and isinstance(c.get('series_id'), str), f'a {FORMAT} record')
    for k in ('permissions', 'chapters', 'facts', 'assets'): need(isinstance(c.get(k), list) and all(isinstance(x, dict) for x in c[k]), f'{k}: a list of records')
    for ch in c['chapters']:
        need(type(ch.get('chapter')) is int and isinstance(ch.get('items'), list), 'a chapter has a number and items')
        for x in ch['items']: need(isinstance(x, dict) and isinstance(x.get('id'), str) and x.get('kind') in KINDS and is_sha(x.get('sha256')) and isinstance(x.get('provenance'), dict), f"chapter {ch['chapter']}: an item has an id, a kind, a SHA-256 and provenance")
    for f in c['facts']: need(isinstance(f.get('id'), str) and f.get('kind') in ('fact', 'event'), 'a fact has an id and a kind')
    need(sealed(c), 'the catalog does not match its own SHA-256 (edited by hand or cut short)')


def _strings(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from _strings(v, f'{path}.{k}' if path else str(k))
    elif isinstance(o, list):
        for k, v in enumerate(o): yield from _strings(v, f'{path}[{k}]')
    elif isinstance(o, str): yield path, o


@_gate('CAT-01', 'check')
def check(c, at, resolver=None, previous=None, manifests=(), registry=None, verify=None):
    """The gate over the catalog. resolver(locator token) -> the item's bytes now, or None (the caller owns the private map);
    previous: the catalog as it was sealed before; manifests: intake manifests; registry: a Registry or its record; verify(permission) -> the
    name of who signed that exact permission record, or None (studio/signer.py). Without resolver and verify nothing here can PASS."""
    fn = 'check'; ent = f"series:{c.get('series_id') if isinstance(c, dict) else None}"
    try: _shape(c)
    except CatalogError as x: return [finding(c if isinstance(c, dict) else {}, 'CAT-01', 'FAIL', ent, 'catalog', ['catalog'], f'a sealed {FORMAT} record', str(x), fn)]
    F = [finding(c, 'CAT-01', 'PASS', ent, 'catalog', ['catalog'], f'a sealed {FORMAT} record', 'well formed; matches its own SHA-256', fn)]; utc(at)
    nums = [ch['chapter'] for ch in c['chapters']]; all_items = [(ch['chapter'], x) for ch in c['chapters'] for x in ch['items']]; name = lambda n, x: f"ch{n}/{x['id']}"
    bad = [f'chapter:{b}:after {a}' for a, b in zip(nums, nums[1:]) if b <= a]; gap = [f'chapter:{k}:not supplied' for k in range(1, max(nums, default=0)) if k not in nums]
    F.append(_judge(c, 'CAT-02', ent, 'chapter', [f'chapter:{k}' for k in nums], bad, 'chapters in rising order, none twice, none skipped', fn, review=gap))
    bad = []
    for ch in c['chapters']:
        n = ch['chapter']; I = ch['items']; P = [x for x in I if x['kind'] == 'panel']; pages = sorted({x['page'] for x in I if x['kind'] in ('page', 'panel') and type(x.get('page')) is int})
        bad += [f'ch{n}/{i}:id twice' for i in sorted({x['id'] for x in I if sum(y['id'] == x['id'] for y in I) > 1})]
        bad += [f'ch{n}/page{k:03d}:missing' for k in range(1, max(pages, default=0) + 1) if k not in pages]
        for pg in pages:
            N = [x['n'] for x in P if x['page'] == pg and type(x.get('n')) is int]
            bad += [f'ch{n}/page{pg:03d}_panel_{k:03d}:missing' for k in range(1, max(N, default=0) + 1) if k not in N]
        for kind in KINDS:
            K = [x for x in I if x['kind'] == kind]; bad += [f"{name(n, x)}:order {x.get('order')} at place {k}" for k, x in enumerate(K) if x.get('order') != k]
        keys = [(x.get('page') or 0, x.get('n') or 0) for x in P]; bad += [f'{name(n, x)}:out of reading order' for k, x in enumerate(P) if k and keys[k] <= max(keys[:k])]
    F.append(_judge(c, 'CAT-03', ent, 'item', [name(n, x) for n, x in all_items], bad, 'pages from 1 and panels from 1 on each page without gaps, listed in reading order, each id once', fn))
    by = {}
    for n, x in all_items: by.setdefault(x['sha256'], []).append(name(n, x))
    bad = [f"{'='.join(v)}:{h[:12]}" for h, v in sorted(by.items()) if len(v) > 1]
    F.append(_judge(c, 'CAT-04', ent, 'item', [name(n, x) for n, x in all_items], bad, 'no two items hold the same bytes', fn))
    bad = []; unread = []
    if previous is not None:
        need(sealed(previous) and previous.get('series_id') == c['series_id'], 'previous: a sealed catalog of the same series'); was = {(ch['chapter'], x['id']): x['sha256'] for ch in previous['chapters'] for x in ch['items']}
        bad += [f"{name(n, x)}:was {was[(n, x['id'])][:12]}, is {x['sha256'][:12]}, same id and no supersedes on record" for n, x in all_items if (n, x['id']) in was and was[(n, x['id'])] != x['sha256'] and x.get('supersedes') != was[(n, x['id'])]]
        bad += [f'ch{n}/{i}:was in the catalog and is gone' for (n, i) in sorted(set(was) - {(n, x['id']) for n, x in all_items})]
    led = {}
    if registry is not None:
        R = getattr(registry, 'd', registry)
        for k, row in (R.get('chapters') or {}).items(): led[int(k)] = ('the series registry', row.get('manifest_sha256'), row.get('panels') or {})
    if manifests:
        from series import reader_bridge as RB
        for M in manifests:
            try: RB.manifest(M, 'catalog check'); led[M['chapter']] = ('the intake manifest', M['manifest_sha256'], RB.panel_ledger(M))
            except (RB.BridgeError, KeyError, TypeError, AttributeError) as x: bad.append(f"manifest:{M.get('chapter') if isinstance(M, dict) else '?'}:refused by series/reader_bridge.py: {x}")
    for n, (who, msha, L) in sorted(led.items()):
        ch = _chapter(c, n)
        if ch is None: bad.append(f'chapter:{n}:{who} has it and the catalog does not'); continue
        if ch.get('manifest_sha256') != msha: bad.append(f'chapter:{n}:manifest differs from {who}')
        mine = {x['id']: x.get('ledger') for x in ch['items'] if x['kind'] == 'panel'}
        bad += [f'ch{n}/{i}:bytes differ from {who}' for i in sorted(set(mine) & set(L)) if mine[i] != L[i]] + [f'ch{n}/{i}:only in {"the catalog" if i in mine else who}' for i in sorted(set(mine) ^ set(L))]
    if resolver is not None:
        for n, x in all_items:
            raw = resolver(x['locator'])
            if raw is None: unread.append(f'{name(n, x)}:cannot be read')
            elif hashlib.sha256(raw).hexdigest() != x['sha256']: bad.append(f"{name(n, x)}:the bytes there hash {hashlib.sha256(raw).hexdigest()[:12]}, the catalog says {x['sha256'][:12]}")
    F.append(_judge(c, 'CAT-05', ent, 'item', [name(n, x) for n, x in all_items], bad, 'the bytes behind every id are the recorded ones', fn, review=unread, kind='measured' if resolver is not None else 'declared',
                    source='bytes read again through the private locator' if resolver is not None else 'recorded hashes only: no byte was read again'))
    A = [(n, x, authorization(c, n, x, at, verify)) for n, x in all_items]; bad = [f"{name(n, x)}:{a['reason']}" for n, x, a in A if a['state'] != 'authorized']; soft = [f"{name(n, x)}:{a['reason']}, not signed" for n, x, a in A if a['state'] == 'authorized' and a['proof'] != 'reviewed']
    who = sorted({a['reviewer'] for _, _, a in A if a['reviewer']})
    F.append(_judge(c, 'CAT-06', ent, 'item', [name(n, x) for n, x in all_items], bad, f'every item has a permission that holds at {at}, signed by a reviewer', fn, review=soft, kind='reviewed' if who and not soft else 'declared',
                    source='permission records' + (f"; signed, verified for: {', '.join(who)}" if who else ''), reviewer=who))
    bad = []
    for n, x in all_items:
        pv = x['provenance']
        try: late = utc(pv.get('supplied_at')) > utc(at)
        except CatalogError: late = True
        if not (isinstance(pv.get('supplied_by'), str) and pv['supplied_by'].strip()) or late: bad.append(f'{name(n, x)}:supplier or a time of supply not after {at} is missing')
        if not LOCATOR.match(str(x.get('locator'))): bad.append(f'{name(n, x)}:locator is not an opaque token')
    bad += [f'{p}:reads like a private path, address or link' for p, s in _strings(body(c)) if PRIVATE.search(s) and not UTC.match(s) and not LOCATOR.match(s)]
    F.append(_judge(c, 'CAT-07', ent, 'item', [name(n, x) for n, x in all_items], bad, 'who supplied each item and when; opaque locators; no path, address or link anywhere in the record', fn))
    bad = []; ids = {f['id']: f for f in c['facts']}
    for f in c['facts'] + c['assets']:
        S = f.get('spans')
        if not S: bad.append(f"{f['id']}:no source span (never invent a source fact)"); continue
        bad += [f"{f['id']}:{w}" for w in map(lambda s: _bound(c, s), S) if w]
        if any(_bound(c, s) for s in S): continue
        first = min(s['chapter'] for s in S)
        for k in ([f['supersedes']] if f.get('supersedes') else []) + list(f.get('causes') or []):
            o = ids.get(k)
            if o is None or not o.get('spans') or any(_bound(c, s) for s in o['spans']) or established(o) > first: bad.append(f"{f['id']}:{k}:names a fact that is missing or established later")
    every = [f['id'] for f in c['facts'] + c['assets']]
    F.append(_judge(c, 'CAT-08', ent, 'fact', every, bad, 'every fact and asset has spans, each bound to an item and the bytes it has', fn) if every else _na(c, 'CAT-08', ent, 'fact', 'facts with spans', 'no-facts', 'the catalog holds no fact or asset yet', fn))
    good = [f for f in c['facts'] if f['kind'] == 'fact' and f.get('spans') and not any(_bound(c, s) for s in f['spans'])]; gone = {f['supersedes'] for f in good if f.get('supersedes')}; G = {}
    for f in good:
        if f['id'] not in gone: G.setdefault((f['subject'], f['field']), []).append(f)
    clash = [dict(subject=s, field=k, facts=[dict(id=f['id'], value=f['value'], spans=f['spans']) for f in v]) for (s, k), v in sorted(G.items()) if len({sha_obj(f['value']) for f in v}) > 1]
    F.append(_judge(c, 'CAT-09', ent, 'fact', [f['id'] for f in good], [], 'facts about one subject and field agree, or one supersedes the other on record', fn, review=[f"{g['subject']}.{g['field']}:{'+'.join(f['id'] for f in g['facts'])}" for g in clash], conflicts=clash)
             if good else _na(c, 'CAT-09', ent, 'fact', 'facts that agree', 'no-facts', 'the catalog holds no canon fact yet', fn))
    return F


def _r(id, purpose, applies_to, unit, fn, controls, faults, inputs=(FORMAT,), severity='blocking'):
    t = lambda L: ['a1_series_catalog:' + x for x in L]
    return dict(id=id, family='series-catalog', purpose=purpose, applies_to=applies_to, inputs=list(inputs), unit=unit, tolerance='exact', tolerance_source='ids, SHA-256s and UTC times compared exactly; nothing is estimated',
                department='series', severity=severity, controls=t(controls), faults=t(faults), checker=f'{CHECKER}:{fn}')


_C = ['test_01_control_catalog_passes_only_with_bytes_and_signed_permission']
REGISTRY = [
    _r('CAT-01', 'the catalog is well formed and matches its own SHA-256', ['catalog'], 'catalog', 'check', _C, ['test_03_edited_catalog_and_raising_check_fail']),
    _r('CAT-02', 'chapters are in order', ['chapter'], 'chapter', 'check', _C, ['test_06_chapter_out_of_order_and_gap']),
    _r('CAT-03', 'pages and panels are numbered without gaps, in reading order', ['page', 'panel'], 'item', 'check', _C, ['test_04_gaps_in_page_and_panel_numbering', 'test_05_reordered_and_duplicate_items_in_catalog']),
    _r('CAT-04', 'no two items hold the same bytes', ['page', 'panel'], 'item', 'check', _C, ['test_05_reordered_and_duplicate_items_in_catalog']),
    _r('CAT-05', 'the bytes behind an id are the recorded ones', ['page', 'panel', 'script', 'narration'], 'item', 'check', _C, ['test_07_swapped_bytes_behind_an_unchanged_id', 'test_21_intake_manifest_and_registry_agree_or_block']),
    _r('CAT-06', 'every item is authorized now', ['page', 'panel', 'script', 'narration'], 'item', 'check', _C, ['test_08_no_permission_expired_and_revoked_block', 'test_02_declared_permission_or_unread_bytes_never_pass']),
    _r('CAT-07', 'provenance is complete and nothing private is in the record', ['catalog'], 'item', 'check', _C, ['test_09_private_locator_never_enters_the_catalog']),
    _r('CAT-08', 'every fact and asset has spans bound to bytes', ['fact', 'asset'], 'fact', 'check', _C, ['test_11_fact_without_span_is_refused']),
    _r('CAT-09', 'facts that disagree are surfaced', ['fact'], 'fact', 'check', _C, ['test_12_conflicting_facts_are_surfaced_never_resolved'], severity='review'),
    _r('CAT-ASOF-01', 'an as-of answer holds exactly what is established by then', ['fact', 'asset'], 'fact', 'check_as_of', ['test_10_as_of_gives_only_what_is_established_by_then'], ['test_10_as_of_gives_only_what_is_established_by_then', 'test_11_fact_without_span_is_refused']),
    _r('CAT-ASOF-02', 'an as-of answer hides no conflict', ['fact'], 'conflict', 'check_as_of', ['test_12_conflicting_facts_are_surfaced_never_resolved'], ['test_12_conflicting_facts_are_surfaced_never_resolved']),
    _r('CAT-COV-01', 'every panel is covered or deliberately omitted', ['panel'], 'panel', 'coverage', ['test_13_coverage_control_with_a_recorded_omission'], ['test_14_dropped_panel_unit_or_beat_is_missing']),
    _r('CAT-COV-02', 'nothing downstream names a unit the catalog lacks', ['panel', 'reader unit', 'beat', 'shot'], 'reference', 'coverage', ['test_13_coverage_control_with_a_recorded_omission'], ['test_16_unknown_duplicate_and_reordered_use']),
    _r('CAT-COV-03', 'nothing is used twice', ['panel', 'reader unit', 'beat', 'shot'], 'reference', 'coverage', ['test_13_coverage_control_with_a_recorded_omission'], ['test_16_unknown_duplicate_and_reordered_use']),
    _r('CAT-COV-04', 'an omission has a reason and a decider', ['panel', 'reader unit', 'beat'], 'omission', 'coverage', ['test_13_coverage_control_with_a_recorded_omission'], ['test_15_omission_needs_reason_and_decider']),
    _r('CAT-COV-05', 'the source is used in reading order', ['reader unit', 'beat', 'shot'], 'reference', 'coverage', ['test_13_coverage_control_with_a_recorded_omission'], ['test_16_unknown_duplicate_and_reordered_use']),
    _r('CAT-COV-06', 'no blocked panel is used', ['panel'], 'panel', 'coverage', ['test_13_coverage_control_with_a_recorded_omission'], ['test_17_unauthorized_panel_used_or_left_idle']),
    _r('CAT-COV-07', 'plan/coverage.py agrees on the shot stage', ['panel', 'shot'], 'panel', '_agree', ['test_13_coverage_control_with_a_recorded_omission'], ['test_14_dropped_panel_unit_or_beat_is_missing'], inputs=(FORMAT, 'cov-2')),
    _r('CAT-SEM-01', 'no event of the chapter is dropped by the plan', ['event'], 'event', 'semantics', ['test_18_semantics_control'], ['test_19_dropped_actor_recipient_prop_cause_event']),
    _r('CAT-SEM-02', 'the plan keeps every actor', ['event', 'character'], 'event', 'semantics', ['test_18_semantics_control'], ['test_19_dropped_actor_recipient_prop_cause_event']),
    _r('CAT-SEM-03', 'the plan keeps every recipient', ['event', 'character'], 'event', 'semantics', ['test_18_semantics_control'], ['test_19_dropped_actor_recipient_prop_cause_event', 'test_22_real_planner_plan_through_the_adapters']),
    _r('CAT-SEM-04', 'the plan keeps every prop', ['event', 'prop'], 'event', 'semantics', ['test_18_semantics_control'], ['test_19_dropped_actor_recipient_prop_cause_event']),
    _r('CAT-SEM-05', 'the plan keeps every causal link', ['event'], 'event', 'semantics', ['test_18_semantics_control'], ['test_19_dropped_actor_recipient_prop_cause_event']),
    _r('CAT-SEM-06', 'the plan cites no fact the catalog lacks by then', ['event'], 'plan event', 'semantics', ['test_18_semantics_control'], ['test_20_plan_cites_a_future_fact']),
]


def main(argv=None):
    """python3 -m series.catalog check CATALOG.json --at 2027-01-31T14:05:00Z      exit 0 PASS, 3 NEEDS REVIEW, 1 FAIL
    Without the private locator map and a signer this can only say FAIL or NEEDS REVIEW: it reads no source byte."""
    import argparse
    ap = argparse.ArgumentParser(description=main.__doc__); ap.add_argument('cmd', choices=['check']); ap.add_argument('catalog'); ap.add_argument('--at', required=True); a = ap.parse_args(argv)
    try: c = json.loads(Path(a.catalog).read_text(encoding='utf-8'))
    except (OSError, ValueError) as x: print('FAIL CAT-01', x); return 1
    F = check(c, a.at)
    for f in F: print(f"{f['verdict']:15}{f['rule']:13}{f['entity']}  |  {f['observed']}")
    v = verdict(F); print('VERDICT', v); return {'PASS': 0, 'NEEDS REVIEW': 3, 'FAIL': 1}[v]


if __name__ == '__main__': sys.exit(main())
