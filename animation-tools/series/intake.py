"""CHAPTER INTAKE: an original-project chapter folder -> one normalised, hashed chapter manifest.

  manifest(chapter_dir, crops=None, records=None) -> dict       python3 series/cli.py intake CHAPTER_DIR [--crops X] [--records DIR]
  write(manifest, root=None) -> path                            <root>/<series_id>/ch<NNN>[-variant]/manifest.json

Reads files only. No API call, no pixel is copied, no line of dialogue or narration is copied: the manifest holds paths, SHA-256s,
sizes, counts and timings. The same folder gives the same bytes every time (no clock, no random, sorted keys), so the manifest's own
SHA-256 is a version of the chapter as it stood on disk.

Two layouts of the original project are read:
  recap project   descriptions.json (+ script.json, segments.json, source_review.json, project.json, series_bible.json, pages/, crops/)
  hand-written    panels.json + handover.json (+ brief.json): text records only, no pictures on disk
crops: a folder of crop pictures, or a recovered-crops list (JSON with records[{panel_id, crop_path, sha256, dimensions, status,
raw_page_sha256}]) whose files are hashed again here; default <chapter_dir>/crops. records: a folder of panel analysis records
(NNN_NNN.json, SCHEMA.py), referenced by path and hash.

Rules (int-1). The recap's own timing is carried as a reference only: it is not an anime shot duration.
INT-01  panel ids are well formed, unique and in reading order                                         FAIL if not
INT-02  every panel has a crop picture on disk                              NEEDS REVIEW if not (text only: nothing can be drawn from it)
INT-03  a listed crop's file has the listed SHA-256, and its size is the size the description states    FAIL if not
INT-04  the script and the segments name only panels that exist                                         FAIL if not
INT-05  an analysis record names a panel that exists and states that panel's size                        FAIL if not (the record was made
        from a different cut of the page: it describes other pixels than this panel id now holds; marked agrees=False)
INT-06  every art panel has an analysis record                                            NEEDS REVIEW if not (when records are given)"""
import json, re, struct
from pathlib import Path
from .core import rec, sha_file, sha_obj, slugify, short, write_json, worst, root as ROOT

FORMAT = 'series-chapter-manifest-1'; RULES = 'int-1'
NOTE = 'recap timing is a reference only; it is not the anime shot duration'

def _load(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def _ev(p): p = Path(p); return dict(path=str(p), sha256=sha_file(p), bytes=p.stat().st_size)
def _png_size(p):
    try:
        with open(p, 'rb') as f: h = f.read(24)
        if h[:8] == b'\x89PNG\r\n\x1a\n': return list(struct.unpack('>II', h[16:24]))
    except OSError: pass
    return None
def _words(t): return len(re.findall(r"[^\W_]+(?:'[^\W_]+)?", t or ''))
def _chapter(x):
    m = re.match(r'\s*(\d+)', str(x if x is not None else '')); return int(m[1]) if m else None
def _edition(url):
    m = re.match(r'https?://([^/]+)/(?:[^/]+/)*?([^/]+)/chapter/', url or ''); return f'{m[1]}/{m[2]}' if m else None

def _crops(source, panels):
    """-> {panel_id: crop dict}. source: None, a folder, or a recovered-crops JSON file."""
    out = {}
    if source is None: return out
    source = Path(source)
    if source.is_dir():
        for i, p in panels.items():
            f = source / (p.get('_file') or f'{i}.png')
            if f.is_file(): out[i] = dict(_ev(f), size=_png_size(f), provenance='crop folder', listed_sha256=None, raw_page_sha256=None)
        return out
    L = _load(source)
    for r in L.get('records', []):
        f = Path(r.get('crop_path') or '')
        if f.is_file(): c = dict(_ev(f), size=_png_size(f) or r.get('dimensions'))
        else: c = dict(path=str(f), sha256=None, bytes=None, size=r.get('dimensions'))
        out[r['panel_id']] = dict(c, provenance=r.get('status') or 'listed', listed_sha256=r.get('sha256'), listed_size=r.get('dimensions'), raw_page_sha256=r.get('raw_page_sha256'), raw_bbox_xyxy=r.get('bbox_raw_xyxy'))
    return out

def manifest(chapter_dir, crops=None, records=None):
    D = Path(chapter_dir).resolve(); G = []; A = {}; unknowns = []
    def art(name):
        if (D / name).is_file(): A[name] = _ev(D / name); return _load(D / name)
        return None
    desc = art('descriptions.json'); hand = None
    if desc is not None: layout = 'recap-project'
    else:
        hand = art('handover.json'); sizes = art('panels.json')
        if hand is None: raise SystemExit(f'{D}: neither descriptions.json nor handover.json: not a chapter folder of the original project')
        layout = 'hand-written'; wh = {x['panel_id']: x for x in (sizes or [])}
        desc = [dict(panel_id=x['panel_id'], width=(wh.get(x['panel_id']) or {}).get('w'), height=(wh.get(x['panel_id']) or {}).get('h'), role=None,
                     _text=bool((x.get('visual_description') or '').strip()), _rec=x) for x in hand.get('panels', [])]
    proj = art('project.json') or {}; brief = art('brief.json') or {}; script = art('script.json'); segs = art('segments.json'); review = art('source_review.json') or {}
    art('series_bible.json'); art('framing_cache.json')
    title = proj.get('series') or (brief.get('series') or {}).get('title'); url = proj.get('url') or brief.get('url')
    m = re.match(r'https?://[^/]+/(?:[^/]+/)*?([^/]+)/chapter/', url or '')
    series_id = slugify(m[1]) if m else slugify(title)
    chapter = _chapter(proj.get('chapter') if proj else (brief.get('series') or {}).get('chapter'))
    if chapter is None: chapter = _chapter(re.sub(r'.*_', '', D.name)); unknowns.append('chapter number taken from the folder name')
    if chapter is None: unknowns.append('chapter number')
    if not title: unknowns.append('series title')

    P = {}; order = []; bad = []; last = (0, 0)
    for k, x in enumerate(desc):
        i = x.get('panel_id'); mm = re.fullmatch(r'page(\d+)_panel_(\d+)', i or '')
        if not mm or i in P: bad.append(f'{i}: malformed or repeated'); continue
        key = (int(mm[1]), int(mm[2]))
        if key <= last: bad.append(f'{i}: out of reading order after page{last[0]:03d}_panel_{last[1]:03d}')
        last = key; raw = x.get('_rec', x); lines = raw.get('lines') or []
        kinds = {}
        for l in lines: kinds[l.get('type') or 'unknown'] = kinds.get(l.get('type') or 'unknown', 0) + 1
        P[i] = dict(id=i, short=short(i), page=key[0], n=key[1], order=len(order), role=x.get('role'), width=x.get('width'), height=x.get('height'),
                    record=dict(sha256=sha_obj(raw), index=k, analysis_ok=raw.get('ok'), has_description=bool((raw.get('visual_description') or '').strip()), has_text=bool((raw.get('ocr_text') or '').strip()), lines=len(lines), line_kinds=kinds),
                    crop=None, analysis=None, transfer_to=(review.get('transfers') or {}).get(i),
                    narration=dict(scenes=[], segments=[], beats=0, words=0), _file=x.get('file'))
        order.append(i)
    G.append(rec('INT-01', 'FAIL' if bad else 'PASS', 'panels', 'ids pageNNN_panel_NNN, unique, in reading order', '; '.join(bad[:6]) or f'{len(order)} panels in order'))

    C = _crops(crops if crops is not None else (D / 'crops' if (D / 'crops').is_dir() else None), P); miss = []; wrong = []
    for i in order:
        c = C.get(i); p = P[i]
        if not c or not c.get('sha256'): miss.append(i); p['crop'] = c and dict(c, status='listed, file missing'); continue
        st = 'present'
        if c.get('listed_sha256') and c['listed_sha256'] != c['sha256']: st = 'hash differs from the list'; wrong.append(f"{i}: listed {c['listed_sha256'][:12]} on disk {c['sha256'][:12]}")
        if c.get('size') and p['width'] and [p['width'], p['height']] != list(c['size']): st = 'size differs from the description'; wrong.append(f"{i}: description {p['width']}x{p['height']} crop {c['size'][0]}x{c['size'][1]}")
        p['crop'] = dict(c, status=st)
    extra = sorted(set(C) - set(P))
    if extra: wrong.append('crops for panels the chapter does not have: ' + ', '.join(extra[:6]))
    G.append(rec('INT-02', 'NEEDS REVIEW' if miss else 'PASS', 'crops', 'a crop picture on disk for every panel', f'{len(miss)} of {len(order)} panels have no picture on disk: text only' if miss else f'{len(order)} of {len(order)}'))
    G.append(rec('INT-03', 'FAIL' if wrong else 'PASS', 'crops', 'listed hash and described size agree with the file', '; '.join(wrong[:6]) or 'all agree'))

    unk = []
    for k, s in enumerate(script or (hand or {}).get('lines') or []):
        ids = s.get('panel_ids') or ([s['panel']] if s.get('panel') else [])
        for i in ids:
            if i not in P: unk.append(f'script {k}: {i}'); continue
            n = P[i]['narration']; sid = s.get('scene_id', s.get('scene', k))
            if sid not in n['scenes']: n['scenes'].append(sid)
            n['words'] += _words(s.get('text')) if len(ids) == 1 else 0
    for s in segs or []:
        i = s.get('panel_id')
        if i not in P: unk.append(f"segment {s.get('seg_index')}: {i}"); continue
        n = P[i]['narration']; n['segments'].append(dict(id=s.get('seg_index'), start=s.get('start'), end=s.get('end'))); n['beats'] += len(s.get('beats') or [])
    G.append(rec('INT-04', 'FAIL' if unk else 'PASS', 'narration', 'script and segments name only panels of this chapter', '; '.join(unk[:6]) or 'all resolve'))

    if records is not None:
        RD = Path(records); rb = []; got = set()
        for f in sorted(RD.glob('*.json')):
            mm = re.fullmatch(r'(\d{3})_(\d{3})', f.stem)
            if not mm: continue
            i = f'page{mm[1]}_panel_{mm[2]}'
            if i not in P: rb.append(f'{f.name}: no such panel'); continue
            r = _load(f); sz = r.get('size_px'); got.add(i)
            agrees = not (sz and P[i]['width'] and list(sz) != [P[i]['width'], P[i]['height']])
            if not agrees: rb.append(f"{f.name}: record states {sz}, panel is {P[i]['width']}x{P[i]['height']}")
            P[i]['analysis'] = dict(_ev(f), characters=len(r.get('characters') or []), elements=len(r.get('elements') or []), agrees=agrees)
        G.append(rec('INT-05', 'FAIL' if rb else 'PASS', 'analysis records', 'each record names a panel of this chapter and its size', (f'{len(rb)} do not: ' + '; '.join(rb[:6])) if rb else f'{len(got)} records agree'))
        lack = [i for i in order if P[i]['role'] in ('art', None) and i not in got]
        G.append(rec('INT-06', 'NEEDS REVIEW' if lack else 'PASS', 'analysis records', 'an analysis record for every art panel', (f'{len(lack)} art panels without one: ' + ', '.join(short(i) for i in lack[:8])) if lack else 'all art panels analysed'))

    pages = []
    if (D / 'pages').is_dir():
        for f in sorted((D / 'pages').iterdir()):
            if f.is_file() and f.stem.isdecimal(): pages.append(dict(id=f'page{int(f.stem):03d}', **_ev(f)))
    panels = []
    for i in order: p = P[i]; p.pop('_file'); panels.append(p)
    roles = {}
    for p in panels: roles[p['role'] or 'unknown'] = roles.get(p['role'] or 'unknown', 0) + 1
    M = dict(format=FORMAT, rules=RULES, series_id=series_id, series_title=title, chapter=chapter, variant=proj.get('variant'), edition=_edition(url), layout=layout, source_dir=str(D),
             crops_source=str(Path(crops).resolve()) if crops is not None else (str(D / 'crops') if (D / 'crops').is_dir() else None), records_source=str(Path(records).resolve()) if records is not None else None,
             counts=dict(pages=len(pages), panels=len(panels), roles=roles, crops_on_disk=len(panels) - len(miss), analysis_records=sum(1 for p in panels if p['analysis']), script_scenes=len(script or (hand or {}).get('lines') or []), recap_segments=len(segs or [])),
             recap=dict(duration=proj.get('duration'), n_segments=proj.get('n_segments'), note=NOTE), pages=pages, panels=panels, artifacts=A, unknowns=unknowns, gates=G, verdict=worst(G))
    M['manifest_sha256'] = sha_obj(M); return M

def folder(M, root=None):
    v = f"-{slugify(M['variant'])}" if M.get('variant') else ''; ch = f"ch{M['chapter']:03d}" if M.get('chapter') is not None else 'ch-unknown'
    return Path(root or ROOT()) / M['series_id'] / (ch + v)
def write(M, root=None):
    p = folder(M, root) / 'manifest.json'; write_json(p, M); return p
def load(path):
    M = _load(path); body = {k: v for k, v in M.items() if k != 'manifest_sha256'}
    if sha_obj(body) != M.get('manifest_sha256'): raise SystemExit(f'{path}: the manifest does not match its own SHA-256 (edited by hand or cut short)')
    return M
