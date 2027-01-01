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
A written grant is declared only. VerifiedPermissions verifies exact owner signature/document and scope; no arbitrary callback can mark reviewed.

  as_of(catalog, N, at, *, resolver, verify, manifests)      exact reviewed, byte-verified current source inventory only; no future evidence.
                                            A fact with no span is refused. Facts that disagree come back in `conflicts` with every span.
  check_as_of(catalog, N, at, answer)       the gate over any as-of answer, derived again from the catalog by other code
  coverage(catalog, N, downstream, at)      every panel covered, deliberately omitted (reason and who decided) or MISSING
  semantics(catalog, N, plan, at)           actors, recipients, props, causes and whole events of the catalog that a plan dropped
  check(catalog, at, ...)                   the catalog itself: numbering, order, duplicate hashes, changed bytes, permissions

RULES (cat-2). Every finding is in the form of FOUNDATION.md 2.1 with the exact units judged. PASS needs measured or reviewed evidence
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

FORMAT = 'series-catalog-1'; VERSION = 'series-catalog-2'; RULES = 'cat-2'; CHECKER = 'series/catalog.py'; ASOF = 'series-as-of-1'; COVERAGE = 'series-coverage-1'
KINDS = ('page', 'panel', 'script', 'narration'); STAGES = ('reader_units', 'beats', 'shots'); LOCATOR = re.compile(r'loc:[0-9a-f]{32}\Z')
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z')
UTC = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z'); PRIVATE = re.compile(r'://|\\|(?:^|[\s"\'(<:=])(?:~?/|[A-Za-z]:[\\/]|\.{1,2}/|(?:[\w.-]+/)+[\w.-]+)|[\w.+-]+@[\w-]+\.\w')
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
    need(isinstance(id,str) and ID.fullmatch(id) and all(p['id'] != id for p in c['permissions']), f'{id!r}: a new permission id')
    need(isinstance(granted_by, str) and granted_by.strip() and is_sha(record_sha256), 'who granted it and the SHA-256 of the permission document')
    utc(granted_at); need(expires_at is None or utc(expires_at)>utc(granted_at),'expiry must follow grant')
    need(chapters == 'all' or (isinstance(chapters, list) and chapters and all(type(n) is int and n>=1 for n in chapters) and len(set(chapters))==len(chapters)), "chapters: 'all' or a list of numbers")
    need(kinds and len(kinds)==len(set(kinds)) and set(kinds) <= set(KINDS), f'kinds among {KINDS}')
    c['permissions'].append(dict(id=id, granted_by=granted_by, granted_at=granted_at, record_sha256=record_sha256, chapters=chapters, kinds=sorted(kinds),
                                 expires_at=expires_at, revoked_at=None, revoked_by=None, revoke_reason=None)); return _done(c)


def revoke(c, id, revoked_by, revoked_at, reason):
    p = next((p for p in c['permissions'] if p['id'] == id), None); need(p is not None, f'{id!r}: no such permission')
    need(isinstance(revoked_by, str) and revoked_by.strip() and isinstance(reason, str) and len(reason.strip()) >= 8, 'who revoked it and why'); need(utc(revoked_at)>=utc(p['granted_at']) and p['revoked_at'] is None,'revocation must follow grant and cannot be replaced')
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
    need(isinstance(id, str) and ID.fullmatch(id) and all(x['id'] != id for x in ch['items']), f'chapter {n}: item id {id!r} is missing or already there')
    need(supersedes is None or is_sha(supersedes), 'supersedes: the SHA-256 this id had before')
    ch['items'].append(dict(id=id, kind=kind, page=page, n=number, order=sum(1 for x in ch['items'] if x['kind'] == kind), sha256=sha256, bytes=bytes_n, ledger=ledger, supersedes=supersedes,
                            locator=locator, provenance=dict(supplied_by=supplied_by, supplied_at=supplied_at, permission=permission))); _done(c); return ch['items'][-1]


def from_manifest(c, M, supplied_by, supplied_at, permission, secret):
    """A chapter of series/intake.py. series/reader_bridge.py validates the manifest (its own hash, ids, order, counts) and gives the panel
    ledger; nothing of that is redone here. -> {locator token: private path}: the caller keeps it privately, it is not in the catalog."""
    original=c;c=copy.deepcopy(c)
    from series import reader_bridge as RB
    try: RB.manifest(M, 'catalog intake')
    except (RB.BridgeError, CatalogError, KeyError, TypeError, AttributeError) as x: raise CatalogError(f'intake manifest refused by series/reader_bridge.py: {x}')
    need(M['series_id'] == c['series_id'], 'the manifest belongs to another series'); led = RB.panel_ledger(M); private = {}; ch = M['chapter']
    def loc(path): t = locator(path, secret); private[t] = path; return t
    chapter(c, ch, M['manifest_sha256'])
    for pg in M['pages']: add_item(c, ch, 'page', supplied_by, supplied_at, loc(pg['path']), permission, sha256=pg['sha256'], page=int(pg['id'][4:]), id=pg['id'], bytes_n=pg.get('bytes'))
    for p in M['panels']:
        crop = p.get('crop') or {}; h = led[p['id']]['crop'] or led[p['id']]['record']
        add_item(c, ch, 'panel', supplied_by, supplied_at, loc(crop.get('path') if led[p['id']]['crop'] else p['record']['path']), permission, sha256=h, page=p['page'], number=p['n'], id=p['id'], bytes_n=(crop if led[p['id']]['crop'] else p['record']).get('bytes'), ledger=led[p['id']])
    for name, kind in (('script.json', 'script'), ('handover.json', 'script'), ('segments.json', 'narration')):
        a = (M.get('artifacts') or {}).get(name)
        if a: add_item(c, ch, kind, supplied_by, supplied_at, loc(a['path']), permission, sha256=a['sha256'], id=name, bytes_n=a.get('bytes'))
    original.clear();original.update(c);return private


def span(c, n, item, at=None):
    """The span of a fact: this item of this chapter, with the bytes it has NOW. at: [a, b] inside its text, or None for the whole item."""
    x = _item(c, n, item); need(x is not None, f'chapter {n} has no item {item!r}'); return dict(chapter=n, item=item, sha256=x['sha256'], at=at)


def _bound(c, s):
    """'' when a span names an item of the catalog with the bytes it has, else why not."""
    if not isinstance(s, dict) or set(s)!={'chapter','item','sha256','at'} or type(s.get('chapter')) is not int: return 'not a span'
    x = _item(c, s['chapter'], s.get('item'))
    if x is None: return f"chapter {s['chapter']} has no item {s.get('item')!r}"
    if x['sha256'] != s.get('sha256'): return f"{s['item']} of chapter {s['chapter']} no longer has the bytes the span was taken from"
    at = s.get('at')
    if at is not None and not (isinstance(at, list) and len(at) == 2 and all(type(v) is int for v in at) and 0 <= at[0] < at[1] and (x.get('bytes') is None or at[1]<=x['bytes'])): return 'at is not [a, b] with a < b'
    return ''


def _spans(c, id, spans):
    need(isinstance(spans, list) and bool(spans), f'{id}: never invent a source fact: it needs the exact source span that establishes it')
    for s in spans: need(not _bound(c, s), f'{id}: {_bound(c, s)}')
    return [dict(chapter=s['chapter'], item=s['item'], sha256=s['sha256'], at=s.get('at')) for s in spans]


def _new_id(c, id): need(isinstance(id, str) and ID.fullmatch(id) and all(f['id'] != id for f in c['facts'] + c['assets']), f'{id!r}: a new id')
def established(f): return max(s['chapter'] for s in f['spans']) # all cited evidence is required; later evidence cannot leak earlier facts


def add_fact(c, id, subject, field, value, spans, supersedes=None):
    """A canon fact. supersedes: the id of the fact this one replaces (the story itself changed it); without it two values are a conflict."""
    _new_id(c, id); S = _spans(c, id, spans); need(isinstance(subject, str) and subject and isinstance(field, str) and field, 'a subject id and a field')
    if supersedes is not None:
        old = next((f for f in c['facts'] if f['id'] == supersedes and f['kind'] == 'fact'), None)
        need(old is not None and (old['subject'], old['field']) == (subject, field) and established(old) <= max(s['chapter'] for s in S), f'{id}: supersedes an earlier fact about the same subject and field')
    c['facts'].append(dict(id=id, kind='fact', subject=subject, field=field, value=value, supersedes=supersedes, spans=S)); return _done(c)


def add_event(c, id, actor, spans, recipient=None, props=(), causes=()):
    """Something that happens: who does it, to whom, with what, and which earlier events cause it. Ids only; no meaning is stored."""
    _new_id(c, id); S = _spans(c, id, spans); need(isinstance(actor, str) and actor, 'an actor id'); first = max(s['chapter'] for s in S)
    for k in causes:
        e = next((f for f in c['facts'] if f['id'] == k and f['kind'] == 'event'), None)
        need(e is not None and established(e) <= first, f'{id}: cause {k!r} is not an event established by chapter {first}; a cause revealed later is its own fact')
    c['facts'].append(dict(id=id, kind='event', actor=actor, recipient=recipient, props=sorted(props), causes=list(causes), spans=S)); return _done(c)


def add_asset(c, id, entity, sha256, spans, locator, state=None, kind='model-sheet'):
    _new_id(c, id); need(is_sha(sha256) and LOCATOR.match(str(locator)) is not None and isinstance(entity, str) and entity, 'an entity id, a SHA-256 and an opaque locator')
    c['assets'].append(dict(id=id, entity=entity, state=state, kind=kind, sha256=sha256, locator=locator, spans=_spans(c, id, spans))); return _done(c)


# ---------------------------------------------------------------- authorization

class LocalResolver:
    """Caller-owned private map; only canonical regular files under declared roots.
    No path appears in the catalog or an error. No downloading."""
    def __init__(self,private,roots,*,files=None):
        self.files=files
        need(isinstance(private,dict) and all(isinstance(k,str) and LOCATOR.fullmatch(k) for k in private),'opaque locator map required')
        self.private=copy.deepcopy(private);self.roots=tuple(Path(p).resolve() for p in roots)
        need(self.roots and all(x.is_dir() for x in self.roots),'authorized local roots required')
    def __call__(self,token):
        if token not in self.private:return None
        p=Path(self.private[token])
        try:
            q=p.resolve()
            need(p.is_absolute() and p==q and any(q.is_relative_to(x) for x in self.roots) and q.is_file() and not any(x.is_symlink() for x in (p,*p.parents)),'noncanonical or outside authorized locator path')
            a=q.stat();raw=q.read_bytes() if self.files is None else self.files.read_locator(q);b=q.stat()
            need((a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns) and len(raw)==a.st_size and len(raw)>0,'unavailable or unstable locator bytes')
            return raw
        except (OSError,ValueError):return None

def permission_facts(c,p):
    from studio import signer as SG
    scope={k:v for k,v in p.items() if k not in ('revoked_at','revoked_by','revoke_reason')}
    return SG.facts(action='authorize-series-source-use',project=c['series_id'],artifact=p['id'],sha256=p['record_sha256'],
        gate='series-source-permission',rule_version=RULES,entity=p['id'],unit='permission',units=[p['id']],decision='PASS',evidence=sha_obj(scope))

class VerifiedPermissions:
    """Only independently trusted owner signatures over exact grant and document bytes count.
    Explicit external trust registry; production integration must use pinned studio trust.
    Raw signature/doc bytes are caller-private, not returned or stored in the catalog."""
    def __init__(self,c,records,trust):
        from studio import signer as SG
        self.series=c['series_id'];self.records=copy.deepcopy(records);self.trust=Path(trust);self.ledger={}
        need(self.trust.is_dir(),'external trust registry required')
    def __call__(self,c,p):
        from studio import signer as SG
        if c['series_id']!=self.series:return None
        r=self.records.get(p['id'])
        if not isinstance(r,dict) or set(r)!={'document','signature'} or not isinstance(r['document'],bytes) or hashlib.sha256(r['document']).hexdigest()!=p['record_sha256']:return None
        a=r['signature'];F=permission_facts(c,p)
        if not isinstance(a,dict) or set(a)!=set(SG.FORM)|{'sig'} or not all(a.get(k)==v for k,v in F.items() if k not in ('signer','key_id','event','time')):return None
        if a.get('signer')!=p['granted_by']:return None
        try:
            if utc(a['time'])!=utc(p['granted_at']):return None
        except CatalogError:return None
        return None if SG.counts({k:a[k] for k in SG.FORM},a['sig'],self.trust,'owner',self.ledger) else a['signer']

def bytes_ok(item,resolver):
    if resolver is None:return False
    try:
        raw=resolver(item['locator'])
        return isinstance(raw,bytes) and bool(raw) and (item['bytes'] is None or len(raw)==item['bytes']) and hashlib.sha256(raw).hexdigest()==item['sha256']
    except Exception:return False

def authorization(c, n, item, at, verify=None):
    """-> {state 'authorized'|'blocked', reason, permission, proof 'declared'|'reviewed'|None, reviewer}. Worked out, never read from the record."""
    t = utc(at); pid = (item.get('provenance') or {}).get('permission')
    def out(state, reason, proof=None, reviewer=None): return dict(state=state, reason=reason, permission=pid, proof=proof, reviewer=reviewer)
    if not isinstance(item,dict) or _item(c,n,item.get('id'))!=item:return out('blocked','not an exact current catalog item')
    if not pid: return out('blocked', 'no permission record: unusable, never assumed')
    matches=[p for p in c['permissions'] if p['id']==pid];p=matches[0] if len(matches)==1 else None
    if p is None: return out('blocked', f'permission {pid!r} is not in the catalog')
    try: g = utc(p.get('granted_at')); x = p.get('expires_at') and utc(p['expires_at']); r = p.get('revoked_at') and utc(p['revoked_at'])
    except CatalogError: return out('blocked', f'permission {pid!r} has a malformed time')
    if not (is_sha(p.get('record_sha256')) and isinstance(p.get('granted_by'), str) and p['granted_by'].strip()): return out('blocked', f'permission {pid!r} names no grantor or no document')
    if p.get('chapters') != 'all' and n not in (p.get('chapters') or []): return out('blocked', f'permission {pid!r} does not cover chapter {n}')
    if item.get('kind') not in (p.get('kinds') or []): return out('blocked', f"permission {pid!r} does not cover a {item.get('kind')}")
    try:
        supplied=utc(item['provenance']['supplied_at'])
    except (CatalogError,KeyError):return out('blocked','invalid supply time')
    if supplied>t:return out('blocked','source not supplied as of requested time')
    if (x and x<=g) or (r and r<g):return out('blocked','invalid grant/revoke/expiry chronology')
    if g > t: return out('blocked', f"permission {pid!r} is granted only at {p['granted_at']}")
    if r and r <= t: return out('blocked', f"permission {pid!r} was revoked at {p['revoked_at']} by {p.get('revoked_by')}")
    if x and x <= t: return out('blocked', f"permission {pid!r} expired at {p['expires_at']}")
    who = verify(c,copy.deepcopy(p)) if isinstance(verify,VerifiedPermissions) else None
    return out('authorized', f"permission {pid!r} of {p['granted_by']}", 'reviewed' if who else 'declared', who or None)


def _usable(c,upto,at,resolver=None,verify=None):
    """Only reviewed permission AND exact available bytes, with no future supplied items."""
    out=set()
    for ch in c['chapters']:
        if ch['chapter']>upto:continue
        for x in ch['items']:
            a=authorization(c,ch['chapter'],x,at,verify)
            if a['state']=='authorized' and a['proof']=='reviewed' and bytes_ok(x,resolver):
                out.add((ch['chapter'],x['id']))
    return out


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
                bad = [finding(c if isinstance(c, dict) else {}, rule, 'FAIL', 'catalog', 'check', [fn], 'the check runs to its end', f'{type(x).__name__}: ' + ('private or unsafe value withheld' if PRIVATE.search(str(x)) else str(x)), fn)]
                return dict(format=COVERAGE, rows=[], findings=bad, verdict='FAIL') if fn == 'coverage' else bad
        run.__name__ = fn; run.__doc__ = f.__doc__; return run
    return wrap


# ---------------------------------------------------------------- "as of" queries

def _independent_inventory(c,n,manifests):
    """Whole independent chapter inventory, not only self-sealed panel list.
    Ignore later manifest bodies; they cannot participate in the reader horizon."""
    from series import reader_bridge as RB
    selected={}
    for M in manifests or ():
        need(isinstance(M,dict) and type(M.get('chapter')) is int,'malformed independent manifest pointer')
        ch=M['chapter']
        if ch>n:continue
        need(ch not in selected and M.get('series_id')==c['series_id'],'duplicate/foreign independent chapter')
        RB.manifest(M,'catalog independent chapter')
        row=_chapter(c,ch);need(row is not None and row['manifest_sha256']==M['manifest_sha256'],'independent manifest/catalog mismatch')
        wanted={p['id']:(p['sha256'],None) for p in M['pages']}
        wanted.update({p['id']:((p.get('crop') or {}).get('sha256') or p['record']['sha256'],dict(crop=(p.get('crop') or {}).get('sha256'),record=p['record']['sha256'])) for p in M['panels']})
        wanted.update({k:(v['sha256'],None) for k,v in (M.get('artifacts') or {}).items() if k in ('script.json','handover.json','segments.json')})
        got={x['id']:(x['sha256'],x['ledger']) for x in row['items']}
        need(wanted==got,'independent chapter source roster/hash differs')
        selected[ch]=M['manifest_sha256']
    return selected

def _horizon(c,n,at,resolver,verify,manifests=()):
    _shape(c);need(type(n) is int and _chapter(c,n) is not None,'chapter not in catalog');utc(at)
    selected=_independent_inventory(c,n,manifests)
    # Do not inspect bytes for any unpinned chapter.
    if not selected:return set()
    c0=dict(c,chapters=[x for x in c['chapters'] if x['chapter'] in selected])
    return _usable(c0,n,at,resolver,verify)

def _safe_fact_set(c,n,live):
    seen={};blocked=[];refused=[]
    ref=lambda x:hashlib.sha256(str(x.get('id')).encode()).hexdigest()[:12]
    for f in c['facts']:
        S=f.get('spans') or []
        if not S:refused.append(dict(ref=ref(f),reason='no source span'));continue
        # A later cited span may supply the very value being asserted. No
        # independent per-span sufficiency contract exists, so withhold all.
        if any(type(x.get('chapter')) is not int or x['chapter']>n for x in S):continue
        if any(_bound(c,x) for x in S):refused.append(dict(ref=ref(f),reason='stale source span'));continue
        if not all((x['chapter'],x['item']) in live for x in S):
            blocked.append(dict(ref=ref(f),reason='source permission or available bytes unresolved'));continue
        seen[f['id']]=dict(copy.deepcopy(f),established=established(f))
    # Never silently erase a cause or supersession hidden by horizon/permission.
    while True:
        bad=[i for i,f in seen.items() if any(k not in seen for k in list(f.get('causes') or [])+([f['supersedes']] if f.get('supersedes') else []))]
        if not bad:break
        for i in bad:blocked.append(dict(ref=ref(seen.pop(i)),reason='dependency not usable at horizon'))
    return seen,blocked,refused

def as_of(c,n,at,registry=None,*,resolver=None,verify=None,manifests=()):
    """Return only independently permission-reviewed, exact-byte current source.
    No hidden future value, omitted cause, or unauthorized source is disclosed.
    Registry design outputs are withheld: separate registry scope/asset proof needed."""
    live=_horizon(c,n,at,resolver,verify,manifests);seen,blocked,refused=_safe_fact_set(c,n,live)
    old={f['supersedes'] for f in seen.values() if f.get('supersedes')}
    groups={}
    for f in seen.values():
        if f['kind']=='fact' and f['id'] not in old:groups.setdefault((f['subject'],f['field']),[]).append(f)
    conflicts=[dict(subject=s,field=k,facts=sorted(rows,key=lambda f:f['id'])) for (s,k),rows in sorted(groups.items()) if len({sha_obj(f['value']) for f in rows})>1]
    hidden={f['id'] for x in conflicts for f in x['facts']}
    assets=[]
    for a in c['assets']:
        S=a['spans']
        if not all(x['chapter']<=n for x in S):continue
        if all((x['chapter'],x['item']) in live and not _bound(c,x) for x in S) and bytes_ok(dict(a,bytes=None),resolver):assets.append(copy.deepcopy(a))
        else:blocked.append(dict(ref=hashlib.sha256(a['id'].encode()).hexdigest()[:12],reason='asset/source permission or exact asset bytes unresolved'))
    out=dict(format=ASOF,version=VERSION,series_id=c['series_id'],chapter=n,at=at,catalog_sha256=c['catalog_sha256'],
        facts=sorted((f for i,f in seen.items() if i not in old|hidden),key=lambda f:f['id']),conflicts=conflicts,
        superseded=sorted((f for i,f in seen.items() if i in old),key=lambda f:f['id']),assets=sorted(assets,key=lambda a:a['id']),
        blocked=blocked,refused=refused,designs=[])
    out['answer_sha256']=sha_obj(out);return out


def design(registry, entity, n, state=None):
    """The design asset of an entity for chapter n. This IS series/registry.py design_asset(): nothing first seen after n is handed out (SER-11)."""
    return registry.design_asset(entity, state, n)


@_gate('CAT-ASOF-01','check_as_of')
def check_as_of(c,n,at,answer,*,resolver=None,verify=None,manifests=()):
    """Independent full field/membership/closure check, including missing assets."""
    live=_horizon(c,n,at,resolver,verify,manifests);fn='check_as_of';ent=f'chapter:{n}'
    allowed={'format','version','series_id','chapter','at','catalog_sha256','facts','conflicts','superseded','assets','blocked','refused','designs','answer_sha256'}
    need(isinstance(answer,dict) and set(answer)==allowed,'answer has missing/unknown fields')
    need(all(answer[k]==v for k,v in dict(format=ASOF,version=VERSION,series_id=c['series_id'],chapter=n,at=at,catalog_sha256=c['catalog_sha256']).items()),'answer header/source/time mismatch')
    need(answer['answer_sha256']==sha_obj({k:v for k,v in answer.items() if k!='answer_sha256'}),'answer seal differs')
    need(not answer['designs'],'registry design requires separate as-of asset proof')
    for field in ('facts','conflicts','superseded','assets','blocked','refused','designs'):need(isinstance(answer[field],list),'answer list required')
    def good(f):
        return bool(f['spans']) and all(s['chapter']<=n and not _bound(c,s) and (s['chapter'],s['item']) in live for s in f['spans'])
    eligible={f['id']:f for f in c['facts'] if good(f)}
    # Independent fixed point using all linked fact IDs, not the emitted answer.
    while any(set(f.get('causes',[])+([f['supersedes']] if f.get('supersedes') else []))-set(eligible) for f in eligible.values()):
        eligible={i:f for i,f in eligible.items() if not set(f.get('causes',[])+([f['supersedes']] if f.get('supersedes') else []))-set(eligible)}
    old={f['supersedes'] for f in eligible.values() if f.get('supersedes')}
    grouped={}
    for i,f in eligible.items():
        if i not in old and f['kind']=='fact':grouped.setdefault((f['subject'],f['field']),[]).append(i)
    clash={k:sorted(ids) for k,ids in grouped.items() if len({sha_obj(eligible[i]['value']) for i in ids})>1}
    hidden={i for ids in clash.values() for i in ids}
    exp=lambda i:dict(eligible[i],established=max(s['chapter'] for s in eligible[i]['spans']))
    expected={'facts':[exp(i) for i in sorted(set(eligible)-old-hidden)],'superseded':[exp(i) for i in sorted(old)],
        'conflicts':[dict(subject=s,field=k,facts=[exp(i) for i in ids]) for (s,k),ids in sorted(clash.items())],
        'assets':sorted([a for a in c['assets'] if good(a) and bytes_ok(dict(a,bytes=None),resolver)],key=lambda a:a['id'])}
    bad=[field+': missing, extra, altered or misordered' for field in ('facts','superseded','assets') if answer[field]!=expected[field]]
    # Withheld references/reasons are exact too; never allow names, future or
    # private data in the supposedly blocked/refused channel.
    _,blocked,refused=_safe_fact_set(c,n,live)
    for a in c['assets']:
        if all(s['chapter']<=n for s in a['spans']) and a not in expected['assets']:
            blocked.append(dict(ref=hashlib.sha256(a['id'].encode()).hexdigest()[:12],reason='asset/source permission or exact asset bytes unresolved'))
    if answer['blocked']!=blocked or answer['refused']!=refused:bad.append('withheld inventory differs')
    units=sorted(eligible)+[a['id'] for a in expected['assets']]
    F=[_judge(c,'CAT-ASOF-01',ent,'fact',units,bad,'exact header/source/time, facts/assets/dependencies/withheld inventory',fn,review=['source or asset evidence withheld/independent inventory incomplete'] if blocked or refused or set(_independent_inventory(c,n,manifests))!={ch['chapter'] for ch in c['chapters'] if ch['chapter']<=n} else [])]
    hidden_bad=[] if answer['conflicts']==expected['conflicts'] else ['conflicts differ']
    F.append(_judge(c,'CAT-ASOF-02',ent,'conflict',[f'{s}.{k}' for s,k in sorted(clash)],hidden_bad,'exact conflict inventory, none silently settled',fn) if clash or hidden_bad else _na(c,'CAT-ASOF-02',ent,'conflict','conflicts shown','no-conflict','no usable conflicting facts',fn))
    return F


# ---------------------------------------------------------------- coverage of a chapter by the stages after it

def downstream(reader_unit_map=None, plan=None, seed=None, omitted=(), deciders=None, units_are_panels=False,chapter_request=None):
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
        carries={};credited={}
        if chapter_request is not None:
            from plan import chapter_intent as CI
            ctx=CI.verify_plan_context(plan,chapter_request)
            need(reader_unit_map==ctx['reader_unit_map'] and not units_are_panels,'chapter carry requires exact canonical reader unit map')
            A={a['event']:a for a in plan['actions'] if a['role']=='told'}
            for q in plan['reader'].get('relations',[]):
                if q['type']=='chapter-credit':credited[q['unit']]='tool:canonical-chapter-credit'
                if q['type']!='chapter-context':continue
                a=A[q['event']]
                need(any(b['id']==a['beat'] and q['unit'] in b['units'] for b in plan['beats']) and any(a['id'] in s['actions'] and q['unit'] in s['units'] for s in plan['shots']),'exact chapter context not carried by real event beat and shot')
                carries.setdefault(a['beat'],[]).append(q['unit'])
        for b in plan['beats']:
            U = []
            for a in plan['actions']:
                if a.get('beat') == b['id'] and fix(a['unit']) not in U: U.append(fix(a['unit']))
            for u in carries.get(b['id'],[]):
                if fix(u) not in U:U.append(fix(u))
            D['beats'].append({'id': b['id'], key: U})
        D['shots'] = [dict(id=s['id'], beats=list(s['beats'])) for s in plan['shots']]
        D['omitted'] += [dict(kind='panel' if units_are_panels else 'unit', id=fix(x['unit']), reason=x.get('reason'), by=(deciders or {}).get(x['unit']) or credited.get(x['unit'])) for x in plan.get('excluded') or []]
    elif seed is not None:
        D['shots'] = [dict(id=s['id'], panels=[long(p) or p for p in s['source_panels']] + [long(k['panel']) or k['panel'] for k in s.get('carried') or []]) for s in seed['shots']]
        D['omitted'] += [dict(kind='panel', id=long(x['panel']) or x['panel'], reason=x.get('reason'), by=(deciders or {}).get(x['panel'], 'tool:series/shotseed.py')) for x in seed.get('excluded') or []]
    return D


@_gate('CAT-COV-01', 'coverage')
def coverage(c, n, D, at, *, resolver=None, verify=None, manifests=()):
    """-> {format, rows [{unit, status covered|omitted|MISSING|BLOCKED, stage, detail, authorization}], findings, verdict}.
    The expected set is the chapter's panels as the catalog holds them; nothing the later stages say can shrink it."""
    _shape(c); ch = _chapter(c, n); need(ch is not None, f'chapter {n} is not in the catalog'); fn = 'coverage'; ent = f'chapter:{n}'
    P = [x for x in ch['items'] if x['kind'] == 'panel']; ids = [x['id'] for x in P]; pos = {i: k for k, i in enumerate(ids)}; stages = [s for s in STAGES if isinstance(D.get(s), list)]
    if not P or not stages:
        F = [finding(c, 'CAT-COV-01', 'FAIL', ent, 'panel', ids or ['(none)'], 'panels in the catalog and at least one later stage to account for them', 'no panels' if not P else 'no reader units, beats or shots were given: nothing is covered', fn)]
        return dict(format=COVERAGE, chapter=n, rows=[dict(unit=i, status='MISSING', stage=None, detail=[], authorization=None) for i in ids], findings=F, verdict='FAIL')
    need(not any(PRIVATE.search(x) for _,x in _strings(D)),'private downstream value withheld')
    live=_horizon(c,n,at,resolver,verify,manifests)
    auth={x['id']:authorization(c,n,x,at,verify) for x in P}
    for x in P:
        if (n,x['id']) not in live and auth[x['id']]['state']=='authorized':
            auth[x['id']].update(state='blocked',reason='reviewed permission and exact available bytes required')
    RU, B, S = (D.get(s) if s in stages else None for s in STAGES); extra = []; dup = []
    for s in stages:
        need(all(isinstance(r,dict) and isinstance(r.get('id'),str) and ID.fullmatch(r['id']) for r in D[s]),'invalid downstream row ids')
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
    if B is not None:
        need(all(not b.get('panels') for b in B) if RU is not None else all(not b.get('units') for b in B),'ambiguous downstream beat reference path')
    if B is not None: carry[('beats', 'unit')] = claims(B, 'units', 'unit', units, 'beats'); carry[('beats', 'panel')] = claims(B, 'panels', 'panel', pos, 'beats')
    beats = {b.get('id') for b in B or []}
    if S is not None:
        need(all(not q.get('panels') and not q.get('units') for q in S) if B is not None else all(not q.get('beats') and not q.get('panels') for q in S) if RU is not None else all(not q.get('beats') and not q.get('units') for q in S),'ambiguous downstream shot reference path')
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
    F.append(_judge(c, 'CAT-COV-04', ent, 'omission', allo, bad_om, 'an omission names something that exists, gives a reason of 8 characters or more and says who decided', fn,review=allo if not bad_om else []) if allo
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
        run('beats',[(b['id']+':'+str(j),place.get((kd,j))) for b in B for kd,f in (('unit','units'),('panel','panels')) for j in b.get(f) or []])
        for k, b in enumerate(B): place.setdefault(('beat', b.get('id')), k)
    if S is not None:
        key = lambda s: min((place[(kd, i)] for kd, f in (('beat', 'beats'), ('unit', 'units'), ('panel', 'panels')) for i in s.get(f) or [] if (kd, i) in place), default=None)
        run('shots',[(s['id']+':'+str(j),place.get((kd,j))) for s in S for kd,f in (('beat','beats'),('unit','units'),('panel','panels')) for j in s.get(f) or []])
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

def plan_events(plan,reader_unit_map,bindings=None,omitted=()):
    """A reader-text offset is not a raw panel coordinate. Require explicit
    current source span mapping (chapter,item,sha256,at) for each unit; an old
    bridge map with only concatenated-text offsets is not sufficient."""
    U={u['unit']:u for u in reader_unit_map}
    need(len(U)==len(reader_unit_map),'duplicate reader unit map')
    props={p['id'] for p in plan.get('props') or []};E=[]
    for a in plan['actions']:
        pv=a.get('prov') or {};u=U.get(a.get('unit'));S=[]
        if pv.get('kind')=='source' and u and isinstance(pv.get('span'),list):
            x=u.get('catalog_span')
            if isinstance(x,dict) and set(x)=={'chapter','item','sha256','at'} and isinstance(x['at'],list) and len(x['at'])==2:
                lo,hi=pv['span'];base=x['at'][0]
                need(type(lo) is int and type(hi) is int and 0<=lo<hi and base+hi<=x['at'][1],'reader source span outside exact catalog mapping')
                S=[dict(chapter=x['chapter'],item=x['item'],sha256=x['sha256'],at=[base+lo,base+hi])]
        E.append(dict(id=a['id'],facts=[],spans=S,actor=a.get('actor'),recipient=a.get('recipient'),props=[a['target']] if a.get('target') in props else [],causes=[a['because_of']] if a.get('because_of') else []))
    return dict(events=E,bindings=dict(bindings or {}),omitted=[dict(o) for o in omitted])

@_gate('CAT-SEM-01','semantics')
def semantics(c,n,plan,at,*,resolver=None,verify=None,manifests=()):
    """Exact source span + entity links. One event must carry all roles; no
    assembling different actor/recipient/prop claims into a fictitious event."""
    _shape(c);need(_chapter(c,n) is not None,'unknown chapter');fn='semantics';ent=f'chapter:{n}'
    need(not any(PRIVATE.search(x) for _,x in _strings(plan)),'private semantic input withheld')
    A=as_of(c,n,at,resolver=resolver,verify=verify,manifests=manifests)
    known={f['id']:f for part in ('facts','superseded') for f in A[part]}|{f['id']:f for g in A['conflicts'] for f in g['facts']}
    here={i:[s for s in f['spans'] if s['chapter']==n] for i,f in known.items() if f['kind']=='event' and any(s['chapter']==n for s in f['spans'])}
    PE=plan.get('events') or [];bind=plan.get('bindings') or {}
    need(isinstance(PE,list) and all(isinstance(x,dict) and isinstance(x.get('id'),str) for x in PE) and len({x['id'] for x in PE})==len(PE),'invalid duplicate plan events')
    need(isinstance(bind,dict) and len(set(bind.values()))==len(bind),'ambiguous entity binding')
    b=lambda x:bind.get(x,x);live=_horizon(c,n,at,resolver,verify,manifests)
    bad=[]
    for e in PE:
        for s in e.get('spans') or []:
            if _bound(c,s) or s['chapter']!=n or (n,s['item']) not in live:bad.append(e['id']+':foreign/stale/unauthorized source span')
        for i in e.get('facts') or []:
            if i not in known:bad.append(e['id']+':future/unknown fact')
        for i in e.get('causes') or []:
            if i not in {x['id'] for x in PE} or i==e['id']:bad.append(e['id']+':invalid plan cause')
    def overlap(S,T):
        return any(s['chapter']==t.get('chapter') and s['item']==t.get('item') and s['sha256']==t.get('sha256') and s['at'] and t.get('at') and s['at'][0]<t['at'][1] and t['at'][0]<s['at'][1] for s in S for t in T)
    match={i:[e for e in PE if overlap(S,e.get('spans') or [])] for i,S in here.items()}
    # Cited IDs alone never prove an event happened.
    for e in PE:
        for i in e.get('facts') or []:
            if i in here and e not in match[i]:bad.append(e['id']+':cited event lacks exact source overlap')
    lost={k:[] for k in ('event','actor','recipient','prop','cause')};excused=[]
    om={}
    for o in plan.get('omitted') or []:
        key=(o.get('fact'),o.get('role'));need(key not in om and key[0] in here and isinstance(o.get('reason'),str) and len(o['reason'].strip())>=8 and isinstance(o.get('by'),str) and o['by'].strip(),'invalid event omission')
        om[key]=o
    def drop(role,i,what=None):
        tag=None if role=='event' else role if role in ('actor','recipient') else role+':'+str(what)
        (excused if (i,tag) in om or (i,None) in om else lost[role]).append(i+(':'+str(what) if what else ''))
    for i,matched in match.items():
        f=known[i]
        if not matched:drop('event',i);continue
        owned=[e for e in matched if b(e.get('actor'))==f['actor']]
        if not owned:drop('actor',i,f['actor']);continue
        recipient=[e for e in owned if b(e.get('recipient'))==f['recipient']]
        if not recipient:drop('recipient',i,f['recipient']);continue
        full=[e for e in recipient if {b(x) for x in e.get('props') or []}==set(f['props'])]
        if not full:
            for p in f['props'] or ['unexpected-prop']:drop('prop',i,p)
            continue
        for cause in f['causes']:
            # A previous-chapter cause is not fabricated as a current shot:
            # its actual current event reference must be independently supported.
            if cause not in here or not any(set(e.get('causes') or [])&{x['id'] for x in match[cause]} for e in full):
                drop('cause',i,cause)
    F=[]
    every=sorted(here)
    for rule,role in [('CAT-SEM-01','event'),('CAT-SEM-02','actor'),('CAT-SEM-03','recipient'),('CAT-SEM-04','prop'),('CAT-SEM-05','cause')]:
        F.append(_judge(c,rule,ent,'event',every,lost[role],'source event/role preserved in one matched event',fn,review=excused))
    if A['blocked'] or A['refused']:F.append(finding(c,'CAT-SEM-01','NEEDS REVIEW',ent,'held fact',['withheld'],'all current source evidence usable','source permission/bytes or dependency withheld',fn))
    F.append(_judge(c,'CAT-SEM-06',ent,'event',[e['id'] for e in PE],bad,'every cited fact and exact source span is current and authorized',fn))
    return F


# ---------------------------------------------------------------- completeness of the catalog itself

def _shape(c):
    need(isinstance(c,dict) and set(c)=={'format','version','rules','series_id','revision','permissions','chapters','facts','assets','catalog_sha256'} and c.get('format')==FORMAT and c.get('rules')==RULES and c.get('version')==1 and isinstance(c.get('series_id'),str) and re.fullmatch(r'[a-z0-9][a-z0-9-]*',c['series_id']) and type(c.get('revision')) is int and c['revision']>=0,'invalid catalog fields/identity')
    for k in ('permissions','chapters','facts','assets'):need(isinstance(c[k],list) and all(isinstance(x,dict) for x in c[k]),'invalid catalog collections')
    def ident(v):return isinstance(v,str) and ID.fullmatch(v) is not None
    permissions=c['permissions'];need(len({x.get('id') for x in permissions})==len(permissions),'duplicate permission id')
    for p in permissions:
        need(set(p)=={'id','granted_by','granted_at','record_sha256','chapters','kinds','expires_at','revoked_at','revoked_by','revoke_reason'} and ident(p['id']) and ident(p['granted_by']) and is_sha(p['record_sha256']),'malformed permission')
        g=utc(p['granted_at']);need(p['expires_at'] is None or utc(p['expires_at'])>g,'invalid expiry')
        need(p['revoked_at'] is None and p['revoked_by'] is None and p['revoke_reason'] is None or p['revoked_at'] is not None and utc(p['revoked_at'])>=g and ident(p['revoked_by']) and isinstance(p['revoke_reason'],str) and len(p['revoke_reason'].strip())>=8,'invalid revocation')
        need(p['chapters']=='all' or isinstance(p['chapters'],list) and p['chapters'] and len(set(p['chapters']))==len(p['chapters']) and all(type(n) is int and n>=1 for n in p['chapters']),'invalid permission chapter scope')
        need(isinstance(p['kinds'],list) and p['kinds'] and len(set(p['kinds']))==len(p['kinds']) and set(p['kinds'])<=set(KINDS),'invalid permission kinds')
    for ch in c['chapters']:
        need(set(ch)=={'chapter','manifest_sha256','items'} and type(ch['chapter']) is int and 1<=ch['chapter']<=100000 and (ch['manifest_sha256'] is None or is_sha(ch['manifest_sha256'])) and isinstance(ch['items'],list),'invalid chapter')
        need(len({x.get('id') for x in ch['items']})==len(ch['items']),'duplicate item identity')
        for x in ch['items']:
            need(set(x)=={'id','kind','page','n','order','sha256','bytes','ledger','supersedes','locator','provenance'} and ident(x['id']) and x['kind'] in KINDS and is_sha(x['sha256']) and isinstance(x['provenance'],dict),'invalid item fields')
            need(type(x['order']) is int and x['order']>=0 and (x['bytes'] is None or type(x['bytes']) is int and x['bytes']>0),'invalid byte count/order')
            need(x['supersedes'] is None or is_sha(x['supersedes']),'invalid superseded hash')
            need(isinstance(x['locator'],str) and LOCATOR.fullmatch(x['locator']),'nonopaque locator')
            pv=x['provenance'];need(set(pv)=={'supplied_by','supplied_at','permission'} and ident(pv['supplied_by']) and (pv['permission'] is None or ident(pv['permission'])),'invalid source provenance');utc(pv['supplied_at'])
            if x['kind']=='page':need(type(x['page']) is int and 1<=x['page']<=100000 and x['n'] is None and x['id']==f"page{x['page']:03d}",'invalid page identity')
            elif x['kind']=='panel':
                need(type(x['page']) is int and 1<=x['page']<=100000 and type(x['n']) is int and 1<=x['n']<=100000 and x['id']==f"page{x['page']:03d}_panel_{x['n']:03d}",'invalid panel identity')
                if x['ledger'] is not None:need(set(x['ledger'])=={'crop','record'} and is_sha(x['ledger']['record']) and (x['ledger']['crop'] is None or is_sha(x['ledger']['crop'])) and x['sha256']==(x['ledger']['crop'] or x['ledger']['record']),'panel ledger/hash mismatch')
            else:need(x['page'] is None and x['n'] is None,'nonpage item has page coordinate')
    need(len({x['chapter'] for x in c['chapters']})==len(c['chapters']),'duplicate chapter')
    need(len({x.get('id') for x in c['facts']+c['assets']})==len(c['facts']+c['assets']),'duplicate fact or asset identity')
    for f in c['facts']+c['assets']:
        need(ident(f.get('id')) and isinstance(f.get('spans'),list) and f['spans'] and all(isinstance(x,dict) and set(x)=={'chapter','item','sha256','at'} for x in f['spans']),'invalid fact/asset span')
        if f in c['assets']:
            need(set(f)=={'id','entity','state','kind','sha256','locator','spans'} and ident(f['entity']) and is_sha(f['sha256']) and isinstance(f['locator'],str) and LOCATOR.fullmatch(f['locator']) and ident(f['kind']),'invalid asset record')
        elif f['kind']=='fact':
            need(set(f)=={'id','kind','subject','field','value','supersedes','spans'} and ident(f['subject']) and ident(f['field']) and (f['supersedes'] is None or ident(f['supersedes'])),'invalid fact record')
        else:
            need(f['kind']=='event' and set(f)=={'id','kind','actor','recipient','props','causes','spans'} and ident(f['actor']) and (f['recipient'] is None or ident(f['recipient'])) and all(isinstance(f[k],list) and len(set(f[k]))==len(f[k]) and all(ident(v) for v in f[k]) for k in ('props','causes')),'invalid event')
    facts={x['id']:x for x in c['facts']}
    for i,f in facts.items():
        need(all(not _bound(c,x) for x in f['spans']),'stale fact source span')
        links=list(f.get('causes') or [])+([f['supersedes']] if f.get('supersedes') else [])
        for j in links:
            need(j!=i and j in facts and established(facts[j])<=established(f),'missing, self or future fact dependency')
            if f['kind']=='event':need(facts[j]['kind']=='event','cause is not event')
            else:need(facts[j]['kind']=='fact' and (facts[j]['subject'],facts[j]['field'])==(f['subject'],f['field']),'supersession subject/field mismatch')
    for a in c['assets']:need(all(not _bound(c,x) for x in a['spans']),'stale asset source span')
    active=set();done=set()
    def visit(i):
        need(i not in active,'fact dependency cycle')
        if i in done:return
        active.add(i);f=facts[i]
        for j in list(f.get('causes') or [])+([f['supersedes']] if f.get('supersedes') else []):visit(j)
        active.remove(i);done.add(i)
    for i in facts:visit(i)
    need(sealed(c),'catalog seal differs')
    need(not any(PRIVATE.search(v) and not UTC.fullmatch(v) and not LOCATOR.fullmatch(v) for _,v in _strings(body(c))),'private path/address/link withheld')


def _strings(o, path=''):
    if isinstance(o, dict):
        for i,(k,v) in enumerate(o.items()):
            yield f'{path}.key[{i}]',str(k)
            yield from _strings(v,f'{path}.value[{i}]')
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
        n = ch['chapter']; I = ch['items']; P = [x for x in I if x['kind'] == 'panel']; pages = sorted({x['page'] for x in I if x['kind'] in ('page', 'panel') and type(x.get('page')) is int}); actual_pages={x['page'] for x in I if x['kind']=='page'}
        bad += [f'ch{n}/{i}:id twice' for i in sorted({x['id'] for x in I if sum(y['id'] == x['id'] for y in I) > 1})]
        bad += [f'ch{n}/page{k:03d}:missing' for k in range(1, max(pages, default=0) + 1) if k not in pages]
        for pg in pages:
            if pg not in actual_pages:bad.append(f'ch{n}/page{pg:03d}:page item absent')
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
        need(R.get('series_id')==c['series_id'],'foreign series registry')
        for k, row in (R.get('chapters') or {}).items(): led[int(k)] = ('the series registry', row.get('manifest_sha256'), row.get('panels') or {})
    if manifests:
        from series import reader_bridge as RB
        for M in manifests:
            try:
                RB.manifest(M, 'catalog check');need(M['series_id']==c['series_id'],'foreign manifest series');
                need(M['chapter'] not in led or led[M['chapter']][1:]==(M['manifest_sha256'],RB.panel_ledger(M)),'manifest and registry disagree');led[M['chapter']] = ('the intake manifest', M['manifest_sha256'], RB.panel_ledger(M))
            except (RB.BridgeError, CatalogError, KeyError, TypeError, AttributeError) as x: bad.append(f"manifest:{M.get('chapter') if isinstance(M, dict) else '?'}:refused by series/reader_bridge.py: {x}")
    for M in manifests:
        if not isinstance(M,dict) or M.get('series_id')!=c['series_id']:continue
        ch=_chapter(c,M['chapter'])
        if ch is None:continue
        expected={pg['id']:pg['sha256'] for pg in M.get('pages',[])}
        expected.update({k:v['sha256'] for k,v in (M.get('artifacts') or {}).items() if k in ('script.json','handover.json','segments.json')})
        actual={x['id']:x['sha256'] for x in ch['items'] if x['kind']!='panel'}
        if expected!=actual:bad.append(f'chapter:{M["chapter"]}:page/script/narration roster or hashes differ')
    for n, (who, msha, L) in sorted(led.items()):
        ch = _chapter(c, n)
        if ch is None: bad.append(f'chapter:{n}:{who} has it and the catalog does not'); continue
        if ch.get('manifest_sha256') != msha: bad.append(f'chapter:{n}:manifest differs from {who}')
        mine = {x['id']: x.get('ledger') for x in ch['items'] if x['kind'] == 'panel'}
        bad += [f'ch{n}/{i}:bytes differ from {who}' for i in sorted(set(mine) & set(L)) if mine[i] != L[i]] + [f'ch{n}/{i}:only in {"the catalog" if i in mine else who}' for i in sorted(set(mine) ^ set(L))]
    # Independent source inventory is required to prove completeness, even
    # if a self-authored catalog and bytes are internally consistent.
    if not manifests:unread.append('independent complete intake manifests absent')
    if not led:unread.append('independent chapter inventory absent')
    else:
        unread.extend(f'chapter:{n}:independent chapter inventory absent' for n in nums if n not in led)
    for n,x in all_items:
        a=authorization(c,n,x,at,verify)
        if a['state']!='authorized' or a['proof']!='reviewed':
            unread.append(name(n,x)+':not authorized for byte verification');continue
        if resolver is None:unread.append(name(n,x)+':resolver absent');continue
        raw=resolver(x['locator'])
        if raw is None:unread.append(name(n,x)+':cannot be read')
        elif not isinstance(raw,bytes) or not raw or x['bytes'] is not None and len(raw)!=x['bytes'] or hashlib.sha256(raw).hexdigest()!=x['sha256']:bad.append(name(n,x)+':actual bytes or count differ')
    usable=_usable(c,max(nums,default=0),at,resolver,verify)
    for a in c['assets']:
        if not all((x['chapter'],x['item']) in usable and not _bound(c,x) for x in a['spans']):
            unread.append('asset:'+a['id']+':source evidence unresolved')
        else:
            raw=resolver(a['locator']) if resolver is not None else None
            if raw is None:unread.append('asset:'+a['id']+':asset bytes unavailable')
            elif not isinstance(raw,bytes) or not raw or hashlib.sha256(raw).hexdigest()!=a['sha256']:bad.append('asset:'+a['id']+':actual bytes differ')
    F.append(_judge(c,'CAT-05',ent,'item',[name(n,x) for n,x in all_items]+['asset:'+a['id'] for a in c['assets']],bad,'exact available authorized item and asset bytes plus independent chapter coverage',fn,review=unread,kind='measured' if resolver else 'declared'))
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
        first = max(s['chapter'] for s in S)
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
    valid={'panel','narration','beat','shot','character','prop','asset','action'}; applies_to=[x for x in applies_to if x in valid] or ['studio']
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
