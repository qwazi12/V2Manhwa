"""REUSE: what a chapter needs, and which of it is already in the registry with a usable asset.

  needs(R, M, facts=None, declared=None) -> [need]     need = dict(ref, kind, state, panels, basis)
      from three places, none of them a new analysis: names and aliases of registered entries found in the chapter's own panel descriptions
      (read from the files the manifest lists), panel-linked facts already curated for the chapter (Dot's bible draft), and entities the
      chapter's writer declared new (the hand-written chapters' handover).
  resolve(R, chapter, needs) -> dict(rows, counts)
      outcome per need:
        reuse            a current asset exists for that entry in that state (approved or draft): no design work
        new-state        the entry and an asset exist, but not for this costume or state: only the new state is designed
        state-unknown    the entry has assets, and nothing says which state this chapter shows: a person decides; not counted as reuse
        known-no-asset   the entry is known from before (identity, research, evidence reused) but nothing has been designed yet
        stale            an asset exists but the evidence under it changed: redesign
        new              not in the registry before this chapter: all of it is new work"""
import json, re
from pathlib import Path
from .core import short

def _norm(t): return re.sub(r'[^a-z0-9 ]+', '', re.sub(r'[-\u2010-\u2015]', '', (t or '').lower()))
def _keys(e):
    """Phrases that name an entry in running text: its name, its aliases, and the given-name part of a two or three word name (6 letters or more)."""
    K = {}
    for n in [e['name']] + e['aliases']:
        n = _norm(n)
        if len(n) >= 4: K[n] = 'name or alias'
    w = _norm(e['name']).split()
    if 2 <= len(w) <= 3 and len(''.join(w[1:])) >= 6: K.setdefault(''.join(w[1:]), 'given name'); K.setdefault(' '.join(w[1:]), 'given name')
    return K
def _texts(M):
    A = M['artifacts']; f = A.get('descriptions.json') or A.get('handover.json')
    if not f: return {}
    d = json.loads(Path(f['path']).read_text(encoding='utf-8')); d = d.get('panels', []) if isinstance(d, dict) else d
    return {x['panel_id']: _norm(x.get('visual_description')) for x in d}

def needs(R, M, facts=None, declared=None, known=None):
    """known: {entity_id: dict(kind=, names=[...])} for entities the facts name that are not in the registry yet (their kind, and the
    names by which the writer's declared-new list may call them), so one new thing is counted once."""
    ch = M['chapter']; N = {}; known = known or {}
    byname = {''.join(c for c in n.lower() if c.isalnum()): i for i, k in known.items() for n in k.get('names') or [] if n}
    def add(ref, kind, state, panel, basis):
        n = N.setdefault((ref, state), dict(ref=ref, kind=kind, state=state, panels=[], basis=[]))
        if panel and panel not in n['panels']: n['panels'].append(panel)
        if basis not in n['basis']: n['basis'].append(basis)
    T = _texts(M)
    for e in R.entries():
        if e['kind'] == 'costume' or not e['name']: continue
        K = _keys(e)
        for pid, t in T.items():
            hit = next((b for k, b in K.items() if re.search(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', t)), None)
            if hit: add(e['id'], e['kind'], None, pid, f'{hit} in the panel description')
    for f in facts or []:
        if f.get('chapter') != ch: continue
        e = R.get(f['entity_id']); kind = e['kind'] if e else (known.get(f['entity_id']) or {}).get('kind')
        costume = f.get('domain') == 'visual' and f.get('field') == 'costume'
        for x in f.get('evidence') or [{}]: add(f['entity_id'], kind, f['id'] if costume else None, x.get('panel_id'), 'panel-linked fact' + (' (costume)' if costume else ''))
    for e in R.entries():
        if e['kind'] != 'costume' and e['sightings'].get(str(ch)):
            for pid in e['sightings'][str(ch)]: add(e['id'], e['kind'], None, pid, 'named in the panel analysis records')
    for d in declared or []:
        e = R.find(d.get('name') or ''); k = byname.get(''.join(c for c in (d.get('name') or '').lower() if c.isalnum()))
        add(e['id'] if e else k or d.get('name'), (e or {}).get('kind') or (known.get(k) or {}).get('kind') or {'place': 'location', 'item': 'prop', 'object': 'prop'}.get(d.get('type'), d.get('type')), None, None, "declared new by the chapter's writer")
    out = []
    for (ref, state), n in sorted(N.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        if state is None and any(k[0] == ref and k[1] for k in N) and (R.get(ref) or {}).get('kind') != 'costume':       # the same entry is also needed in a named state: fold the plain mention into it
            for k in N:
                if k[0] == ref and k[1]: N[k]['panels'] = sorted(set(N[k]['panels']) | set(n['panels'])); N[k]['basis'] = sorted(set(N[k]['basis']) | set(n['basis']))
            continue
        n['panels'] = sorted(n['panels']); out.append(n)
    return out

def resolve(R, chapter, N):
    rows = []; C = {}
    for n in N:
        e = R.get(n['ref']) or R.find(n['ref']); kind = (e or {}).get('kind') or n.get('kind') or 'unknown'
        before = e is not None and not (e['first_seen'] == chapter and not any(int(c) < chapter for c in e['sightings']))
        if e is None: o = 'new'; why = 'not in the registry'; look = None
        else:
            look = R.design_asset(e['id'], n['state'], chapter=chapter if e['first_seen'] is not None else None); has = [a for a in e['assets'] if a['status'] != 'rejected']
            if look['action'] == 'reuse': o = 'reuse'; why = look['observed']
            elif look['action'] == 'redesign': o = 'stale'; why = look['observed']
            elif has and n['state'] and look['state'] == n['state']: o = 'new-state'; why = f"assets exist for {', '.join(sorted(str(a['state']) for a in has))}; none for {n['state']}"
            elif has: o = 'state-unknown'; why = f"assets exist for {', '.join(sorted(str(a['state']) for a in has))}; the chapter does not say which state it shows"
            elif before: o = 'known-no-asset'; why = f"known ({e['status']}, first seen {e['first_seen']}); nothing designed yet"
            else: o = 'new'; why = 'first seen in this chapter; nothing designed yet'
        rows.append(dict(ref=n['ref'], entity=e and e['id'], name=e and e['name'], kind=kind, state=n['state'], outcome=o, why=why, panels=len(n['panels']), first_panel=(short(n['panels'][0]) if n['panels'] else None),
                         basis=n['basis'], cache_key=look and look['cache_key'], asset_status=look and look['asset_status']))
        C.setdefault(kind, {}); C[kind][o] = C[kind].get(o, 0) + 1
    T = {}
    for k in C.values():
        for o, v in k.items(): T[o] = T.get(o, 0) + v
    return dict(chapter=chapter, rows=rows, counts=C, total=T, needs=len(rows))
