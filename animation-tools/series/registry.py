"""SERIES REGISTRY: who and what exists in a series, what proves it, and which design asset is drawn from it. Versioned, content-addressed.

  R = Registry(root, series_id)                 <root>/<series_id>/registry.json, every version of every entry in objects/<sha256>.json
  R.register_chapter(manifest)                  what each panel hashed to; if a panel's hash changed, the evidence taken from it changes too
  R.put(entry, mode='add'|'set')                add or update an entry (mode 'add': what is already there wins, new only fills gaps)
  R.sighting(id, chapter, panels)               seen again: moves first/last seen, never touches a design
  R.add_asset(id, asset)                        link a design asset (model sheet, views) to an entry, as a draft
  R.approve(id, asset_id, by, note)             record an approval that covers exactly the asset's current files
  R.design_asset(character, state, chapter)     THE LOOKUP for the design stage and the drawing worker (see below)
  R.check(files=True)                           the gate over everything stored
  R.save()                                      writes only if something changed; the same inputs give the same bytes

ENTRY  id, kind character|costume|prop|location|effect, name (None when the source gives none), aliases, level 1 lead|2 side|3 background
       (characters; None = not decided), owner + state (a costume or state belongs to a character), status, review candidate|reviewed,
       basis (why, for inferred and designed), evidence [{chapter, panel, kind crop|record, sha256, note}], sightings {chapter: [panels]},
       first_seen, last_seen, descriptor {...} (reference text: never handed to a drawer by the lookup), assets [...], upstream {source: {...}}, version.
STATUS source-confirmed  the source shows it: at least one evidence item naming chapter, panel and the hash of what was looked at
       inferred          concluded from something else: says from what
       designed          our own invention: says why. Never presented as the source's.
ASSET  asset_id, kind, state, status draft|approved|rejected, provenance source-confirmed|inferred|designed, files [{role, path, sha256}],
       asset_sha256, derived_from [(chapter, panel, kind, sha256)], version, approval, origin.
An asset is CURRENT while every evidence item it was derived from is still in the entry (or its costume) with the same hash. Evidence that
changes or goes makes that asset STALE; assets of other entries are untouched. New evidence and new sightings do not make anything stale.

LOOKUP design_asset(character, state=None, chapter=None) -> dict(verdict, rule, expected, observed, action, entity, state, asset, asset_status, cache_key)
  action 'reuse'    a current asset exists: approved -> PASS, draft -> NEEDS REVIEW (usable as a draft, never as the approved design)
         'design'   the character or that state has no asset: new work. asset None
         'redesign' the asset is stale: the evidence under it changed. The stale asset is returned for reference only
         'none'     unknown character, or not yet seen at that chapter (nothing from a later chapter is handed to an earlier one)
  cache_key: the same for as long as entry, state, asset files and the evidence under them are the same, in whatever chapter the question
  is asked. A drawing or design cached under it never needs redoing. With no asset it identifies the design request.

Rules (ser-1)
SER-01  an entry has an id, a known kind and a known status                                               FAIL: refused, not stored
SER-02  source-confirmed has evidence with chapter, panel and a SHA-256                                   FAIL: refused, not stored
SER-03  source-confirmed on text records alone (no picture hashed)                                        NEEDS REVIEW
SER-04  inferred says from what; designed says why                                                        FAIL: refused, not stored
SER-05  a character has a level 1, 2 or 3                                                                 NEEDS REVIEW while None
SER-06  a costume or state names an owner that exists                                                     FAIL: refused, not stored
SER-07  an asset names its files with hashes; an approval covers exactly the current files                FAIL
SER-08  an asset's files are on disk with the recorded hashes                                             FAIL
SER-09  evidence points at a panel of a registered chapter, with that panel's hash        FAIL if the hash differs, NEEDS REVIEW if the chapter is not registered
SER-10  an asset is current                                                                               FAIL when stale
SER-11  nothing first seen after chapter N is given to chapter N                                          FAIL
SER-12  a draft asset is not the approved design                                                          NEEDS REVIEW"""
import copy, json
from pathlib import Path
from .core import rec, sha_obj, sha_file, is_sha, write_json, worst, canon, root as ROOT

FORMAT = 'series-registry-1'; RULES = 'ser-1'
KINDS = ('character', 'costume', 'prop', 'location', 'effect'); STATUS = ('source-confirmed', 'inferred', 'designed'); ASSET_STATUS = ('draft', 'approved', 'rejected')
_VOL = ('version', 'sha256', 'history')

def _ekey(e): return (int(e['chapter']), e['panel'], e.get('kind') or 'crop')
def _etuple(e): return [int(e['chapter']), e['panel'], e.get('kind') or 'crop', e['sha256']]
def _blank(i, kind): return dict(id=i, kind=kind, name=None, aliases=[], level=None, owner=None, state=None, status=None, review='candidate', basis=None, evidence=[], sightings={}, first_seen=None, last_seen=None, descriptor={}, assets=[], upstream=None, fixture=False, unknowns=[], version=0, sha256=None, history=[])
def _ok_basis(b): return bool(b) and len(str(b.get('text') if isinstance(b, dict) else b).strip()) >= 8
def asset_sha(files): return sha_obj(sorted([f.get('role') or '', f['sha256']] for f in files))

def validate(e, have=()):
    """Gate records for one entry as it would be stored. have: ids already in the registry (for owners)."""
    R = []; i = e.get('id') or '(no id)'
    ok = bool(e.get('id')) and e.get('kind') in KINDS and e.get('status') in STATUS
    R.append(rec('SER-01', 'PASS' if ok else 'FAIL', i, f'an id, kind in {KINDS}, status in {STATUS}', f"id {e.get('id')!r}, kind {e.get('kind')!r}, status {e.get('status')!r}"))
    ev = e.get('evidence') or []; good = [x for x in ev if isinstance(x.get('chapter'), int) and x.get('panel') and is_sha(x.get('sha256'))]
    if len(good) != len(ev): R.append(rec('SER-02', 'FAIL', i, 'every evidence item names chapter, panel and a SHA-256', f'{len(ev) - len(good)} of {len(ev)} items lack one of them'))
    if e.get('status') == 'source-confirmed':
        R.append(rec('SER-02', 'PASS' if good else 'FAIL', i, 'source-confirmed carries source evidence (chapter, panel, SHA-256)', f'{len(good)} evidence items' if good else 'no source evidence: it cannot be called confirmed'))
        if good and not any((x.get('kind') or 'crop') == 'crop' for x in good): R.append(rec('SER-03', 'NEEDS REVIEW', i, 'a hashed picture among the evidence', 'text records only: nobody has looked at the drawing'))
    if e.get('status') in ('inferred', 'designed'):
        R.append(rec('SER-04', 'PASS' if _ok_basis(e.get('basis')) else 'FAIL', i, f"{e.get('status')} states its basis (from what, or why)", 'stated' if _ok_basis(e.get('basis')) else 'no basis given'))
    if e.get('kind') == 'character': R.append(rec('SER-05', 'PASS' if e.get('level') in (1, 2, 3) else 'NEEDS REVIEW', i, 'level 1 lead, 2 side or 3 background', f"level {e.get('level')!r}"))
    if e.get('kind') == 'costume':
        ok = bool(e.get('owner')) and e['owner'] in have and bool(e.get('state'))
        R.append(rec('SER-06', 'PASS' if ok else 'FAIL', i, 'an owner that is in the registry, and a state name', f"owner {e.get('owner')!r}, state {e.get('state')!r}"))
    for a in e.get('assets') or []:
        fl = a.get('files') or []; ok = bool(fl) and all(is_sha(f.get('sha256')) and f.get('path') for f in fl) and a.get('status') in ASSET_STATUS
        ap = a.get('approval')
        if a.get('status') == 'approved': ok = ok and bool(ap) and ap.get('covers') == a.get('asset_sha256') and bool(ap.get('by')) and not e.get('fixture')
        R.append(rec('SER-07', 'PASS' if ok else 'FAIL', f"{i} / {a.get('asset_id')}", 'files with hashes; an approval names who and covers exactly the current files; a fixture is never approved',
                     f"{len(fl)} files, status {a.get('status')!r}" + (f", approval covers {str((ap or {}).get('covers'))[:12]} files are {str(a.get('asset_sha256'))[:12]}" if a.get('status') == 'approved' else '')))
    return R

class Registry:
    def __init__(self, root=None, series_id=None):
        if not series_id: raise SystemExit('a registry belongs to one series: give its id')
        self.dir = Path(root or ROOT()) / series_id; self.path = self.dir / 'registry.json'
        if self.path.exists():
            d = json.loads(self.path.read_text(encoding='utf-8'))
            if d.get('format') != FORMAT: raise SystemExit(f'{self.path}: not a {FORMAT} file')
            body = {k: v for k, v in d.items() if k not in ('registry_sha256', 'revision')}
            if sha_obj(body) != d.get('registry_sha256'): raise SystemExit(f'{self.path}: content does not match its own SHA-256 (edited by hand or cut short); restore it from objects/ or rebuild')
            self.d = d
        else: self.d = dict(format=FORMAT, rules=RULES, series_id=series_id, series=dict(title=None, aliases=[], world={}, upstream=None), chapters={}, entries={}, revision=0, registry_sha256=None)
        self._objects = {}
    series_id = property(lambda s: s.d['series_id'])
    # ---- reading
    def get(self, i): return self.d['entries'].get(i)
    def entries(self, kind=None): return [e for _, e in sorted(self.d['entries'].items()) if kind in (None, e['kind'])]
    def find(self, ref, kind=None):
        """An entry by id, or by name or alias (letters and digits compared, case ignored). None if nothing or more than one matches."""
        if ref in self.d['entries'] and kind in (None, self.d['entries'][ref]['kind']): return self.d['entries'][ref]
        k = ''.join(c for c in str(ref).lower() if c.isalnum())
        if not k: return None
        hit = [e for e in self.entries(kind) if k in {''.join(c for c in str(n).lower() if c.isalnum()) for n in [e['name'], e['id'].split(':')[-1]] + e['aliases'] if n}]
        return hit[0] if len(hit) == 1 else None
    def costumes(self, owner): return [e for e in self.entries('costume') if e['owner'] == owner]
    # ---- writing
    def _store(self, e):
        body = {k: v for k, v in e.items() if k not in _VOL}; h = sha_obj(body)
        if h == e.get('sha256'): return False
        e['version'] = (e.get('version') or 0) + 1; e['sha256'] = h; e.setdefault('history', []).append(dict(version=e['version'], sha256=h))
        self.d['entries'][e['id']] = e; self._objects[h] = copy.deepcopy(e); return True
    def put(self, entry, mode='add'):
        """-> (gate records, changed). An entry that fails a rule is refused: nothing is stored."""
        i = entry.get('id'); old = self.get(i) if i else None; e = copy.deepcopy(old) if old else _blank(i, entry.get('kind'))
        for k, v in entry.items():
            if k in ('id', 'evidence', 'aliases', 'assets', 'sightings', 'descriptor', 'unknowns', 'upstream') + _VOL: continue
            if k not in e: raise SystemExit(f'{i}: unknown field {k!r}')
            if mode == 'set' or e.get(k) in (None, [], {}, False): e[k] = copy.deepcopy(v)
        for a in entry.get('aliases') or []:
            if a and a != e['name'] and a not in e['aliases']: e['aliases'].append(a)
        up = entry.get('upstream')
        if up: e['upstream'] = dict(e['upstream'] or {}); e['upstream'][up.get('source') or 'unknown'] = {k: v for k, v in up.items() if k != 'source'}
        for u in entry.get('unknowns') or []:
            if u not in e['unknowns']: e['unknowns'].append(u)
        for k, v in (entry.get('descriptor') or {}).items():
            if mode == 'set' or k not in e['descriptor']: e['descriptor'][k] = copy.deepcopy(v)
        slots = {_ekey(x): n for n, x in enumerate(e['evidence']) if isinstance(x.get('chapter'), int) and x.get('panel')}
        for x in entry.get('evidence') or []:
            x = dict(chapter=x.get('chapter'), panel=x.get('panel'), kind=x.get('kind') or 'crop', sha256=x.get('sha256'), note=x.get('note'))
            ok = isinstance(x['chapter'], int) and x['panel']
            if ok and _ekey(x) in slots: e['evidence'][slots[_ekey(x)]] = x
            else: e['evidence'].append(x)
        e['evidence'].sort(key=lambda x: (x.get('chapter') if isinstance(x.get('chapter'), int) else -1, str(x.get('panel')), str(x.get('kind'))))
        G = validate(e, set(self.d['entries']) | ({i} if i else set()))
        if worst(G) == 'FAIL': return G, False
        self._span(e)
        for ch, ps in (entry.get('sightings') or {}).items(): self._see(e, int(ch), ps)
        return G, self._store(e)
    def _span(self, e):
        ch = [x['chapter'] for x in e['evidence']] + [int(c) for c in e['sightings']]
        if ch: e['first_seen'] = min(ch); e['last_seen'] = max(ch)
    def _see(self, e, chapter, panels):
        L = e['sightings'].setdefault(str(chapter), [])
        for p in panels or []:
            if p not in L: L.append(p)
        L.sort(); self._span(e)
    def sighting(self, i, chapter, panels=()):
        e = copy.deepcopy(self.get(i))
        if e is None: raise SystemExit(f'{i}: not in the registry')
        self._see(e, chapter, panels); return self._store(e)
    def derived(self, i, state=None):
        """The evidence a design of (entry, state) rests on now: the entry's own and that costume's."""
        e = self.get(i); ev = list(e['evidence'])
        c = self._costume(i, state) if state else None
        if c: ev += c['evidence']
        return sorted(_etuple(x) for x in ev)
    def states_in(self, owner, chapter):
        """The costume/state names of an entry that have evidence in that chapter."""
        return sorted(c['state'] for c in self.costumes(owner) if any(x['chapter'] == chapter for x in c['evidence']))
    def _costume(self, owner, state):
        hit = [c for c in self.costumes(owner) if state in (c['state'], c['id'])]; return hit[0] if hit else None
    def add_asset(self, i, asset):
        """-> (gate records, changed). The asset is bound to the evidence the entry (and its costume state) has at this moment, unless derived_from is given."""
        e = copy.deepcopy(self.get(i))
        if e is None: return [rec('SER-01', 'FAIL', i, 'an entry that is in the registry', 'no such entry')], False
        a = dict(asset_id=asset.get('asset_id'), kind=asset.get('kind') or 'model-sheet', state=asset.get('state'), status=asset.get('status') or 'draft', provenance=asset.get('provenance') or 'designed',
                 files=sorted([dict(role=f.get('role'), path=str(f.get('path')), sha256=f.get('sha256')) for f in asset.get('files') or []], key=lambda f: (str(f['role']), f['path'])), origin=asset.get('origin'), approval=asset.get('approval'), version=1, history=[])
        if not all(is_sha(f['sha256']) for f in a['files']) or not a['files'] or not a['asset_id']:
            return [rec('SER-07', 'FAIL', f"{i} / {a['asset_id']}", 'an asset id and files with hashes', f"{len(a['files'])} files, {sum(1 for f in a['files'] if not is_sha(f['sha256']))} without a hash")], False
        a['asset_sha256'] = asset_sha(a['files']); a['derived_from'] = sorted(list(x) for x in asset['derived_from']) if asset.get('derived_from') is not None else self.derived(i, a['state'])
        if a['status'] == 'approved' and not a['approval']: a['status'] = 'draft'      # an approval is recorded by approve(), not claimed
        old = next((x for x in e['assets'] if x['asset_id'] == a['asset_id'] and x['state'] == a['state']), None)
        if old:
            same = old['asset_sha256'] == a['asset_sha256']
            if same and old['derived_from'] == a['derived_from'] and old['provenance'] == a['provenance'] and old['origin'] == a['origin']: return validate(e, set(self.d['entries'])), False
            a['version'] = old['version'] + (0 if same else 1); a['history'] = old['history'] + ([] if same else [dict(version=old['version'], asset_sha256=old['asset_sha256'], status=old['status'])])
            if same: a['status'] = old['status']; a['approval'] = old['approval']
            e['assets'][e['assets'].index(old)] = a
        else: e['assets'].append(a)
        e['assets'].sort(key=lambda x: (str(x['state']), x['asset_id']))
        G = validate(e, set(self.d['entries']))
        if worst([g for g in G if g['rule'] == 'SER-07']) == 'FAIL': return G, False
        return G, self._store(e)
    def approve(self, i, asset_id, by, note, state=None):
        """Records an approval for the asset's current files. Whether `by` may approve is the studio's signing rule, not decided here."""
        e = copy.deepcopy(self.get(i)); a = next((x for x in (e or {}).get('assets', []) if x['asset_id'] == asset_id and x['state'] == state), None)
        if a is None: return [rec('SER-07', 'FAIL', f'{i} / {asset_id}', 'an asset that is in the registry', 'no such asset')], False
        if e.get('fixture') or not by or self._stale(e, a): return [rec('SER-07', 'FAIL', f'{i} / {asset_id}', 'a named approver, a real (not fixture) entry, a current asset', f"by {by!r}, fixture {e.get('fixture')}, stale {bool(self._stale(e, a))}")], False
        a['status'] = 'approved'; a['approval'] = dict(by=by, note=note, covers=a['asset_sha256'], evidence=sha_obj(a['derived_from'])); return validate(e, set(self.d['entries'])), self._store(e)
    def register_chapter(self, M):
        """Record what each panel of a chapter manifest hashed to. Evidence taken from a panel whose hash has changed is moved to the new hash,
        which makes the assets derived from it stale. -> ids of the entries whose evidence changed."""
        ch = str(M['chapter']); P = {p['id']: dict(crop=(p.get('crop') or {}).get('sha256'), record=p['record']['sha256']) for p in M['panels']}
        self.d['chapters'][ch] = dict(manifest_sha256=M['manifest_sha256'], layout=M.get('layout'), source_dir=M.get('source_dir'), panels=P); hit = []
        for e in self.entries():
            e2 = copy.deepcopy(e); n = 0
            for x in e2['evidence']:
                now = (P.get(x['panel']) or {}).get(x['kind']) if x['chapter'] == M['chapter'] else None
                if now and now != x['sha256']: x['sha256'] = now; n += 1
            if n and self._store(e2): hit.append(e['id'])
        return hit
    # ---- the lookup
    def _stale(self, e, a):
        have = {tuple(x[:3]): x[3] for x in self.derived(e['id'], a['state'])}
        gone = [x for x in a['derived_from'] if have.get(tuple(x[:3])) != x[3]]
        return [f"chapter {x[0]} {x[1]} ({x[2]}): {'no longer evidence' if tuple(x[:3]) not in have else 'the source hashed ' + x[3][:12] + ' when this was made and hashes ' + have[tuple(x[:3])][:12] + ' now'}" for x in gone]
    def cache_key(self, i, state=None, asset=None):
        if asset: return sha_obj([RULES, self.series_id, i, state, asset['asset_id'], asset['asset_sha256'], asset['derived_from']])
        return sha_obj([RULES, self.series_id, i, state, 'request', self.derived(i, state) if self.get(i) else None])
    def design_asset(self, character, state=None, chapter=None, asset_id=None):
        """The current approved-or-draft design asset for an entry (character, prop, location, effect) in a costume or state. See the module text."""
        exp = 'a current design asset, approved or draft'
        def out(verdict, rule, obs, action, e=None, a=None, **k):
            return dict(rec(rule, verdict, f"{character} / {state or 'base'}", exp, obs), action=action, entity=e and e['id'], state=state, level=e and e.get('level'), entity_status=e and e['status'], review=e and e['review'],
                        asset=copy.deepcopy(a), asset_status=a and a['status'], cache_key=(self.cache_key(e['id'], state, a) if e else None), **k)
        e = self.find(character)
        if e is None or e['kind'] == 'costume': return out('FAIL', 'SER-01', 'no such entry in the registry (or the name fits more than one)', 'none')
        if chapter is not None and (e['first_seen'] is None or e['first_seen'] > chapter):
            return out('FAIL', 'SER-11', f"first seen in chapter {e['first_seen']}: nothing of it is given to chapter {chapter}", 'none', None)
        basis = None
        if state is None and chapter is not None and not any(a['state'] is None for a in e['assets']):
            S = self.states_in(e['id'], chapter)
            if len(S) == 1: state = S[0]; basis = f'the only costume or state of it evidenced in chapter {chapter}'
        if basis: out0 = out; out = lambda *a, **k: out0(*a, state_basis=basis, **k)
        other = sorted({str(x['state']) for x in e['assets'] if x['state'] != state})
        if state and not self._costume(e['id'], state): return out('FAIL', 'SER-06', f"{e['id']} has no costume or state {state!r} in the registry" + (f'; assets exist for: {", ".join(other)}' if other else ''), 'design', e, other_states=other)
        C = [a for a in e['assets'] if a['state'] == state and a['status'] != 'rejected' and asset_id in (None, a['asset_id'])]
        if not C: return out('FAIL', 'SER-10', 'no design asset for it' + (f'; assets exist for: {", ".join(other)}' if other else ''), 'design', e, other_states=other)
        C.sort(key=lambda a: (a['status'] == 'approved', a['version'], a['asset_id'])); a = C[-1]; st = self._stale(e, a)
        if st: return out('FAIL', 'SER-10', 'stale: ' + '; '.join(st[:3]), 'redesign', e, a, stale=st)
        if a['status'] == 'approved': return out('PASS', 'SER-10', f"approved by {a['approval']['by']}, version {a['version']}", 'reuse', e, a)
        return out('NEEDS REVIEW', 'SER-12', f"draft version {a['version']} ({a['provenance']}): usable as a draft, not the approved design", 'reuse', e, a)
    # ---- the gate over everything
    def check(self, files=True):
        R = []; have = set(self.d['entries'])
        for e in self.entries():
            R += validate(e, have)
            for x in e['evidence']:
                ch = self.d['chapters'].get(str(x['chapter']))
                if ch is None: R.append(rec('SER-09', 'NEEDS REVIEW', e['id'], 'evidence from a registered chapter', f"chapter {x['chapter']} is not registered: {x['panel']} cannot be checked")); continue
                now = (ch['panels'].get(x['panel']) or {}).get(x['kind'])
                if now != x['sha256']: R.append(rec('SER-09', 'FAIL', e['id'], f"{x['panel']} ({x['kind']}) of chapter {x['chapter']} hashes {x['sha256'][:12]}", 'no such panel in that chapter' if x['panel'] not in ch['panels'] else f'the chapter has {str(now)[:12]}'))
            for a in e['assets']:
                st = self._stale(e, a)
                if st and a['status'] != 'rejected': R.append(rec('SER-10', 'FAIL', f"{e['id']} / {a['asset_id']}", 'current: the evidence it was derived from is unchanged', '; '.join(st[:3])))
                if a['status'] == 'draft': R.append(rec('SER-12', 'NEEDS REVIEW', f"{e['id']} / {a['asset_id']}", 'an approved design', f"draft ({a['provenance']})"))
                if files:
                    bad = [f"{f['role']}: {'missing' if not Path(f['path']).is_file() else 'changed on disk'}" for f in a['files'] if not Path(f['path']).is_file() or sha_file(f['path']) != f['sha256']]
                    R.append(rec('SER-08', 'FAIL' if bad else 'PASS', f"{e['id']} / {a['asset_id']}", f"{len(a['files'])} files on disk with the recorded hashes", '; '.join(bad[:4]) or 'all present and unchanged'))
        return R
    def counts(self):
        C = {}
        for e in self.entries():
            c = C.setdefault(e['kind'], dict(total=0, **{s: 0 for s in STATUS}, with_asset=0)); c['total'] += 1; c[e['status']] += 1; c['with_asset'] += bool(e['assets'])
        return C
    def save(self):
        """-> True if anything was written. Old versions of entries stay in objects/ under their hashes."""
        d = self.d; body = {k: v for k, v in d.items() if k not in ('registry_sha256', 'revision')}; h = sha_obj(body)
        for k, o in sorted(self._objects.items()): write_json(self.dir / 'objects' / f'{k}.json', o)
        self._objects = {}
        if h == d.get('registry_sha256') and self.path.exists(): return False
        d['revision'] = (d.get('revision') or 0) + 1; d['registry_sha256'] = h; write_json(self.path, d); return True
    def version_of(self, i, version):
        """An older version of an entry, from objects/."""
        e = self.get(i); h = next((x['sha256'] for x in (e or {}).get('history', []) if x['version'] == version), None)
        p = self.dir / 'objects' / f'{h}.json'; return json.loads(p.read_text(encoding='utf-8')) if h and p.exists() else None
