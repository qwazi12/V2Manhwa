"""THE DRAWING WORKER (work-1): drawing jobs in, registered cels out.
  python3 finish/art_worker.py JOBS.jsonl OUT_DIR [--shots Q,S] [--actors younghoon] [--ids ID,ID] [--cache DIR] [--workers N]
                               [--tries 2] [--limit SHEETS] [--dry] [--drawer codex]

A job is one cel of one actor for one exposure, as the job contract writes it (id, shot, actor, exposure, guide {file, sha256,
pack_sha256, movement_sha256, camera, joints_px, bbox}, source [...], model_views [...], outputs {file, canvas}). The job list is read
as it is; no shot is written by hand.

The worker does not draw. It prepares the request, hands it to a drawer (Codex's image tool; a stand-in painter in the tests), and
does the bookkeeping around it:
  1 input      every file a job names is on disk with the hash the job states, and the guide is the pack's. Otherwise the job is
               REFUSED and no drawing is spent on it (WRK-00)
  2 sheets     consecutive exposures of one actor in one shot go on one pose sheet, all cells cut from the canvas by the SAME window,
               so the figure moves inside the cells as it moves in the film
  3 key first  of each actor in each shot the first sheet is drawn first. Its first accepted cel is the ANCHOR: every later sheet of that
               actor in that shot is given it as "this same character, already drawn for this shot", so that sheets drawn apart keep
               one face, one costume and one line. If the first sheet gives no accepted cel the next one is tried as the key. The
               later sheets are independent of each other and are drawn side by side (--workers)
  3 cache      the drawer's picture is kept, keyed by everything that decides it: the prompt and layout versions, the drawer, the jobs
               on the sheet with their guide, pack, movement, source and model-view hashes, and the anchor. A hit draws nothing; the
               kept picture is cut and checked again by the rules of the day, so a change to cutting or checking costs no drawing,
               and a kept picture that no longer passes is drawn again. Changing one actor's guide changes that actor's sheets only
  4 draw       the drawer returns one picture: each pose drawn in its cell on flat green
  5 cut        the sheet is split, the green is keyed out, each cell is put back on the 1280 x 720 canvas through its window
  6 check      WRK-01 a picture of the right shape came back; WRK-02 each cel has paint and is not cut by its window;
               WRK-03 the cel's silhouette is where its own guide's is (centre and size, in head heights of that actor)
               WRK-04 the cel's overall colour is the anchor's: a small difference is evened out (tone only, the drawing is not
               touched), a large one is evened by TONE and a person looks
               A sheet with a failed cel is drawn again (--tries), with the faults named
  7 out        passed and for-a-person cels go to OUT_DIR/<outputs.file>; failed ones to OUT_DIR/rejected/, never into a layer folder.
               OUT_DIR/cels.json records every job: state, hashes, key, measures, seconds. Everything is DRAFT

What this is NOT: the checks here are the generator's own bookkeeping on silhouettes. They can refuse a cel; they cannot approve
one. Whether each actor acts as planned is judged by finish/art_actors.py on independently observed landmarks, and the anatomy gate
and a person judge the drawing. All limits are diagnostic defaults."""
import sys, json, math, time, hashlib, shutil, resource, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
HERE = Path(__file__).resolve().parent; R = HERE.parent
for d in ('gates', 'grey3d', 'finish', 'gate'):
    if str(R / d) not in sys.path: sys.path.insert(0, str(R / d))
RULES = 'work-2'; PROMPT = 'prompt-1'; DRAW = 'draw-1'     # RULES: cutting and checking. PROMPT and DRAW: what the drawer is asked and how its picture is laid out; only these two are in the cache key
W, H = 1280, 720
LAYOUT = {6: (3, 2, 1536, 1024), 2: (2, 1, 1536, 1024), 1: (1, 1, 1536, 1024)}      # cels a sheet: columns, rows, sheet width, height
PAD = 0.18           # the window is the figures' box plus this share of its larger side (never under PAD_PX)
PAD_PX = 28
SMALL = 512          # px: a window this size or smaller goes six to a sheet (a cell is 512 px, so nothing is drawn smaller than it plays)
HEAD_M = 0.236       # m: a head, for stating distances in head heights
REG = 0.5            # head heights: the cel's centre within this of the guide's: registered
REG_FAIL = 1.0       # over this: not registered
SIZE = (0.72, 1.4)   # the cel's silhouette height over the guide's: inside this registered
SIZE_FAIL = (0.5, 2.0)
EDGE = 0.012         # share of the window's border that may carry paint where the guide's does not (cut by the cell)
TONE = 12.0          # 8-bit Lab units: a cel whose mean colour is this far or less from the anchor's is evened to it; further, by this much only, and a person looks
_lock = threading.Lock(); _hash = {}


def sha(p):
    p = str(p)
    with _lock:
        if p in _hash: return _hash[p]
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    with _lock: _hash[p] = h
    return h
def rec(rule, verdict, job, expected, observed): return dict(rule=rule, verdict=verdict, job=job, expected=expected, observed=observed)
def worst(vs): return 'FAIL' if 'FAIL' in vs else 'NEEDS REVIEW' if 'NEEDS REVIEW' in vs else 'PASS'


def load(path): return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
def select(J, shots=None, actors=None, ids=None): return [j for j in J if (not shots or j['shot'] in shots) and (not actors or j['actor'] in actors) and (not ids or j['id'] in ids)]


def valid(j):
    """what is wrong with a job's inputs ([] if nothing): files and hashes, never the drawing"""
    bad = []; g = j.get('guide') or {}
    def f(p, want, what):
        if not p or not Path(p).is_file(): bad.append(f'{what} is not on disk'); return
        if not want or sha(p) != want: bad.append(f'{what} is not the file the job names (sha256 differs)')
    f(g.get('file'), g.get('sha256'), 'the guide picture')
    if g.get('file') and Path(g['file']).is_file():
        pack = Path(g['file']).parents[2]
        if not (pack / 'guides.json').is_file() or sha(pack / 'guides.json') != g.get('pack_sha256'): bad.append("the guide's pack is not the pack the job names")
        elif not (pack / 'movement.json').is_file() or sha(pack / 'movement.json') != g.get('movement_sha256'): bad.append("the pack's movement file is not the movement the job names")
    for s in j.get('source') or []:
        o = s.get('original_source') or {}
        if o.get('original_crop_path'): f(o['original_crop_path'], o.get('original_crop_sha256'), f"the original crop of panel {s.get('panel')}")
        else: f(s.get('path'), s.get('sha256'), f"the source picture of panel {s.get('panel')}")
    for m in j.get('model_views') or []: f(m.get('path'), m.get('sha256'), f"the model view {m.get('role')}")
    if not j.get('model_views'): bad.append('no model view is named: there is no design to draw from')
    o = j.get('outputs') or {}
    if list(o.get('canvas') or []) != [W, H] or not o.get('file'): bad.append(f"the output is not a named file on the {W} x {H} canvas")
    ex = j.get('exposure')
    if not (isinstance(ex, list) and len(ex) == 2 and ex[0] <= ex[1]) or not all(k in g for k in ('camera', 'joints_px')): bad.append('no exposure, camera or joints')
    return bad


def mask_of(guide_file):
    """where the guide shows the figure (a grey figure on white)"""
    g = cv2.imread(str(guide_file)); return None if g is None else g.min(axis=2) < 235
def box_of(m):
    ys, xs = np.nonzero(m); return None if not len(xs) else (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
def head_px(j):
    """a head height of this actor in pixels at the depth the guide has them"""
    c = j['guide']['camera']; z = (j['guide']['joints_px'].get('head') or [0, 0, 5])[2]; return max(6.0, (W / 2) / math.tan(math.radians(c['fov']) / 2) / max(z, .2) * HEAD_M)


def sheets(J):
    """jobs -> sheets [{id, shot, actor, jobs, n, window}]: runs of consecutive exposures of one actor in one shot, one window per sheet"""
    out = []; G = {}
    for j in J: G.setdefault((j['shot'], j['actor']), []).append(j)
    for (sid, who), L in G.items():
        L.sort(key=lambda j: j['exposure'][0]); B = []
        for j in L:
            m = mask_of(j['guide']['file']); b = box_of(m) if m is not None else None; B.append(b or tuple(j['guide'].get('bbox') or (0, 0, W, H)))
        side = max(max(b[2] - b[0], b[3] - b[1]) for b in B); wide = max(b[2] - b[0] for b in B); tall = max(b[3] - b[1] for b in B)
        n = 6 if side * (1 + 2 * PAD) <= SMALL else 2 if wide <= 0.75 * tall else 1      # small: six square cells; tall: two upright cells; otherwise one wide cell
        runs = []; cur = []
        for j, b in zip(L, B):
            if cur and (j['exposure'][0] != cur[-1][0]['exposure'][1] + 1 or len(cur) == n): runs.append(cur); cur = []
            cur.append((j, b))
        if cur: runs.append(cur)
        for r in runs:
            cols, rows, sw, sh_ = LAYOUT[n]; asp = (sw / cols) / (sh_ / rows)
            x0, y0, x1, y1 = min(b[0] for _, b in r), min(b[1] for _, b in r), max(b[2] for _, b in r), max(b[3] for _, b in r); pad = max(PAD_PX, PAD * max(x1 - x0, y1 - y0)); x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
            w_, h_ = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if w_ / h_ < asp: w_ = h_ * asp
            else: h_ = w_ / asp
            win = [round(cx - w_ / 2), round(cy - h_ / 2), round(cx - w_ / 2) + round(w_), round(cy - h_ / 2) + round(h_)]
            out.append(dict(id=f"{sid}:{who}:{r[0][0]['exposure'][0]:04d}-{r[-1][0]['exposure'][1]:04d}", shot=sid, actor=who, jobs=[j for j, _ in r], n=n, window=win))
    return out


def key_of(S, drawer, anchor=None):
    """everything that decides what is drawn on this sheet"""
    def jk(j): return dict(id=j['id'], exposure=j['exposure'], guide=j['guide'].get('sha256'), pack=j['guide'].get('pack_sha256'), movement=j['guide'].get('movement_sha256'),
                           source=sorted((s.get('original_source') or {}).get('original_crop_sha256') or s.get('sha256') or '' for s in j.get('source') or []), models=sorted(m.get('sha256') or '' for m in j.get('model_views') or []), out=j['outputs']['file'])
    return hashlib.sha256(json.dumps(dict(draw=DRAW, prompt=PROMPT, drawer=drawer, anchor=anchor, n=S['n'], window=S['window'], jobs=[jk(j) for j in S['jobs']]), sort_keys=True).encode()).hexdigest()


def crop(im, win, fill):
    """the window cut from a canvas picture, padded with `fill` where the window leaves the canvas"""
    x0, y0, x1, y1 = win; out = np.full((y1 - y0, x1 - x0) + im.shape[2:], fill, im.dtype); a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x1, im.shape[1]), min(y1, im.shape[0])
    if a1 > a0 and b1 > b0: out[b0 - y0:b1 - y0, a0 - x0:a1 - x0] = im[b0:b1, a0:a1]
    return out
def guide_sheet(S):
    cols, rows, sw, sh_ = LAYOUT[S['n']]; cw, ch = sw // cols, sh_ // rows; im = np.full((sh_, sw, 3), 255, np.uint8)
    for k, j in enumerate(S['jobs']):
        c = cv2.resize(crop(cv2.imread(j['guide']['file']), S['window'], 255), (cw, ch), interpolation=cv2.INTER_CUBIC); r_, c_ = divmod(k, cols); im[r_ * ch:(r_ + 1) * ch, c_ * cw:(c_ + 1) * cw] = c
    for c_ in range(1, cols): im[:, c_ * cw - 1:c_ * cw + 1] = (200, 200, 255)
    for r_ in range(1, rows): im[r_ * ch - 1:r_ * ch + 1, :] = (200, 200, 255)
    return im
def keyed(cell):
    """a drawn cell on flat green -> RGBA with the green clear, hard-edged, green spill taken off the edge"""
    hsv = cv2.cvtColor(cell, cv2.COLOR_BGR2HSV); bg = (hsv[..., 0] >= 35) & (hsv[..., 0] <= 85) & (hsv[..., 1] >= 90) & (hsv[..., 2] >= 90)
    fg = (~bg).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8); keep = np.zeros_like(fg)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= max(24, 0.0006 * fg.size): keep[lab == i] = 1
    out = np.dstack([cell, keep * 255]).astype(np.uint8); edge = (cv2.dilate(1 - keep, np.ones((3, 3), np.uint8)) > 0) & (keep > 0)
    g = out[..., 1]; lim = np.maximum(out[..., 0], out[..., 2]); g[edge] = np.minimum(g[edge], lim[edge]); out[keep == 0] = 0; return out
def placed(rgba, win):
    """a keyed cell put back on the canvas through its window"""
    x0, y0, x1, y1 = win; c = cv2.resize(rgba, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if rgba.shape[1] > x1 - x0 else cv2.INTER_CUBIC); c[c[..., 3] < 128] = 0; c[c[..., 3] >= 128, 3] = 255
    out = np.zeros((H, W, 4), np.uint8); a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if a1 > a0 and b1 > b0: out[b0:b1, a0:a1] = c[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
    return out


def tone(cel, ref):
    """the cel with its overall colour evened to the reference's (mean and spread of the painted pixels, in Lab), and how far apart they were.
    Sheets drawn apart come back a little lighter or darker; played one after another that flickers. The drawing is not changed, only its tone"""
    a = cel[..., 3] > 0; b = ref[..., 3] > 0
    if a.sum() < 50 or b.sum() < 50: return cel, 0.0
    A = cv2.cvtColor(np.ascontiguousarray(cel[..., :3]), cv2.COLOR_BGR2LAB).astype(np.float32); B = cv2.cvtColor(np.ascontiguousarray(ref[..., :3]), cv2.COLOR_BGR2LAB).astype(np.float32)
    ma, sa = A[a].mean(0), A[a].std(0) + 1e-3; mb, sb = B[b].mean(0), B[b].std(0) + 1e-3; d = float(np.linalg.norm(mb - ma))
    if d < 0.05: return cel, d
    step = (mb - ma) * min(1.0, TONE / d); k = np.clip(sb / sa, 0.85, 1.18) if d <= TONE else 1.0; out = cel.copy(); L = np.clip((A - ma) * k + ma + step, 0, 255).astype(np.uint8)
    out[..., :3] = cv2.cvtColor(L, cv2.COLOR_LAB2BGR); out[~a] = 0; return out, d


def measure(cel, j, win):
    """WRK-02 and WRK-03 for one cel against its own guide"""
    F = []; jid = j['id']; a = cel[..., 3] > 0; g = mask_of(j['guide']['file']); hp = head_px(j); gb = box_of(g) if g is not None else None; cb = box_of(a)
    E2 = 'the cel has paint, and the figure is not cut off by the edge of its cell where the guide is not'
    if cb is None: return [rec('WRK-02', 'FAIL', jid, E2, 'the cel is empty: nothing was drawn in this cell')], {}
    x0, y0, x1, y1 = [max(0, win[0]), max(0, win[1]), min(W, win[2]), min(H, win[3])]; inner = np.zeros((H, W), bool); inner[y0 + 2:y1 - 2, x0 + 2:x1 - 2] = True; ring = np.zeros((H, W), bool); ring[y0:y1, x0:x1] = True; ring &= ~inner
    on_canvas_edge = np.zeros((H, W), bool); on_canvas_edge[:3] = on_canvas_edge[-3:] = True; on_canvas_edge[:, :3] = True; on_canvas_edge[:, -3:] = True
    cut = int((a & ring & ~on_canvas_edge).sum()); gcut = int((g & ring & ~on_canvas_edge).sum()) if g is not None else 0; per = max(1, int((ring & ~on_canvas_edge).sum()))
    F.append(rec('WRK-02', 'NEEDS REVIEW' if cut / per > EDGE and gcut / per <= EDGE else 'PASS', jid, E2, f"{int(a.sum())} px of paint; {cut} px of it on the cell's border" + (' (the guide has none there: the figure may be cut)' if cut / per > EDGE and gcut / per <= EDGE else '')))
    E3 = f'the silhouette is where the guide\'s is: centre within {REG} head heights, height {SIZE[0]} to {SIZE[1]} of the guide\'s'
    if gb is None: F.append(rec('WRK-03', 'NEEDS REVIEW', jid, E3, 'the guide shows no figure to compare with')); return F, {}
    cc = np.array([(cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2]); gc = np.array([(gb[0] + gb[2]) / 2, (gb[1] + gb[3]) / 2]); off = float(np.linalg.norm(cc - gc)) / hp; ratio = (cb[3] - cb[1]) / max(1, gb[3] - gb[1]); wr = (cb[2] - cb[0]) / max(1, gb[2] - gb[0])
    inter = max(0, min(cb[2], gb[2]) - max(cb[0], gb[0])) * max(0, min(cb[3], gb[3]) - max(cb[1], gb[1])); iou = inter / max(1, (cb[2] - cb[0]) * (cb[3] - cb[1]) + (gb[2] - gb[0]) * (gb[3] - gb[1]) - inter)
    v = 'PASS' if off <= REG and SIZE[0] <= ratio <= SIZE[1] else 'FAIL' if off > REG_FAIL or not SIZE_FAIL[0] <= ratio <= SIZE_FAIL[1] else 'NEEDS REVIEW'
    M = dict(centre_off_px=[round(float(cc[0] - gc[0]), 1), round(float(cc[1] - gc[1]), 1)], centre_off_heads=round(off, 2), height_ratio=round(ratio, 2), width_ratio=round(wr, 2), box_iou=round(iou, 2), head_px=round(hp, 1), cel_box=list(cb), guide_box=list(gb))
    F.append(rec('WRK-03', v, jid, E3, f"centre {off:.2f} head heights from the guide's ({cc[0] - gc[0]:+.0f}, {cc[1] - gc[1]:+.0f} px; a head is {hp:.0f} px), height {ratio:.2f} of the guide's, boxes overlap {iou:.0%}")); return F, M


def request(S, faults=None, anchor=None):
    j = S['jobs'][0]; cols, rows, sw, sh_ = LAYOUT[S['n']]; n = len(S['jobs']); views = ', '.join(m['role'] for m in j['model_views'][:3])
    src = [s for s in j.get('source') or [] if 'direct' in s.get('role', '')] or [s for s in j.get('source') or [] if 'anchor' in s.get('role', '')] or list(j.get('source') or [])
    refs = [m['path'] for m in j['model_views'][:3]] + [((s.get('original_source') or {}).get('original_crop_path') or s['path']) for s in src[:1]]
    t = f'''Use your built-in image generation tool to make ONE picture, {sw} x {sh_} pixels, and save it as drawn.png in this folder. Do not install or browse.
Image 1 is a pose sheet: {n} moment{'s' if n > 1 else ''} of one continuous movement of ONE character, {cols} across and {rows} down, in reading order{', the remaining cells empty' if n < cols * rows else ''}. Each cell shows a grey jointed mannequin: that is exactly where the character is, how big, at what angle and in what pose in that cell.
Images 2 to {1 + min(3, len(j['model_views']))} are the character's model sheet views ({views}): this is who to draw, with this face, hair, build and clothes.{f" Image {2 + min(3, len(j['model_views']))} is the original comic panel this shot comes from: draw in its line and its shading, and take the lighting and the state of the character from it." if src else ''}
Draw the character once in every used cell, replacing the mannequin: the same position in the cell, the same size, the same pose, the same direction of the head, limb for limb. The drawings will be played one after another as animation, so the character must be the same person, the same size and in the same clothes in every cell, and only the pose changes.
- Thin sharp ink line and hard-edged cel shading as in the comic panel. No soft airbrush, no blur, no glow.
- Every hand has four fingers and a thumb on the correct side. Every limb joins its own shoulder or hip and is as long as its pair.
- Where the mannequin leaves the cell, the character leaves the cell there too; otherwise keep all of the character inside the cell.
- Flat pure green (0, 255, 0) everywhere behind the character, in every cell, edge to edge. No ground, shadow on the ground, dust, effects, border, cell lines, text or numbers.'''
    if anchor: refs.append(str(anchor)); t += f'\nImage {1 + len(refs)} is this same character already drawn for an earlier moment of this same shot. Match it exactly: the same face, hair, clothes, colours, weight of line and amount of detail. Only the pose is different.'
    if faults: t += '\nYour last sheet had these faults; correct them:\n' + '\n'.join(f'- {x}' for x in faults[:8])
    return t, refs


def codex(work, guide_sheet_file, refs, prompt, size):
    """the real drawer: one Codex call with the image tool; returns the picture's path or raises"""
    from common import ask
    out = Path(work) / 'drawn.png'; out.unlink(missing_ok=True); ask(work, 'draw', None, prompt, [guide_sheet_file] + list(refs), draw=True)
    if not out.is_file(): raise RuntimeError('no picture came back')
    return out


def do_sheet(S, out, drawer, drawer_name, cache, tries, dry, anchor=None):
    """one sheet through input, cache, draw, cut, check. Returns (rows for cels.json, findings, timings)"""
    t0 = time.perf_counter(); T = dict(validate=0.0, sheet=0.0, draw=0.0, cut=0.0); F = []; rows = []; out = Path(out)
    bad = {j['id']: valid(j) for j in S['jobs']}; T['validate'] = time.perf_counter() - t0
    E0 = 'every file the job names is on disk with the hash the job states, and the guide is the pack\'s'
    if any(bad.values()):
        for j in S['jobs']:
            why = '; '.join(bad[j['id']]) or 'another job on the same sheet was refused, so the sheet was not drawn'
            F.append(rec('WRK-00', 'FAIL' if bad[j['id']] else 'NEEDS REVIEW', j['id'], E0, why)); rows.append(dict(job=j['id'], sheet=S['id'], state='REFUSED' if bad[j['id']] else 'NOT DRAWN', why=why))
        return rows, F, T, 0
    for j in S['jobs']: F.append(rec('WRK-00', 'PASS', j['id'], E0, f"guide {j['guide']['sha256'][:12]} of pack {j['guide']['pack_sha256'][:12]}"))
    key = key_of(S, drawer_name, sha(anchor) if anchor else None); work = out / 'work' / S['id'].replace(':', '_'); work.mkdir(parents=True, exist_ok=True); cdir = Path(cache) / key[:2] / key if cache else None
    cols, rows_, sw, sh_ = LAYOUT[S['n']]; cw, ch = sw // cols, sh_ // rows_; ref = keyed(cv2.imread(str(anchor))) if anchor else None
    def deliver(cels, meta, state, attempt, secs):
        for j in S['jobs']:
            c = cels[j['id']]; m = meta[j['id']]; v = worst([f['verdict'] for f in m['findings']]); dst = out / (j['outputs']['file'] if v != 'FAIL' else 'rejected/' + j['outputs']['file']); dst.parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(dst), c, [cv2.IMWRITE_PNG_COMPRESSION, 3])
            rows.append(dict(job=j['id'], sheet=S['id'], shot=j['shot'], actor=j['actor'], exposure=j['exposure'], state=state if v != 'FAIL' else 'REJECTED', verdict=v, file=str(dst.relative_to(out)), sha256=hashlib.sha256(dst.read_bytes()).hexdigest(), key=key, guide=j['guide']['sha256'], window=S['window'], attempt=attempt, drawer=drawer_name, anchor=Path(anchor).parent.name if anchor else None, seconds=round(secs / len(S['jobs']), 2), measures=m['measures'], status='DRAFT: not approved, not observed'))
    def process(im):
        """the drawn sheet -> its cels: cut, keyed, placed on the canvas, colour evened to the anchor, measured. Returns (failed cels, cels, meta, faults)"""
        im = cv2.resize(im, (sw, sh_), interpolation=cv2.INTER_AREA if im.shape[1] > sw else cv2.INTER_CUBIC); cels = {}; meta = {}; faults = []; r0 = ref
        for k, j in enumerate(S['jobs']):
            r_, c_ = divmod(k, cols); cel = placed(keyed(im[r_ * ch:(r_ + 1) * ch, c_ * cw:(c_ + 1) * cw]), S['window']); f_, m_ = measure(cel, j, S['window'])
            if cel[..., 3].any():
                if r0 is None: r0 = cel                      # a key sheet evens its later cels to its first
                cel, d = tone(cel, r0); m_['colour_off'] = round(d, 1)
                f_.append(rec('WRK-04', 'PASS' if d <= TONE else 'NEEDS REVIEW', j['id'], f"the cel's overall colour is the anchor's (a difference up to {TONE} is evened out)", f"{d:.1f} from the anchor's colour" + (', evened out' if 0 < d <= TONE else f', over the limit: evened by {TONE} only' if d > TONE else '')))
            cels[j['id']] = cel; meta[j['id']] = dict(findings=f_, measures=m_); faults += [f"cell {k + 1}: {x['observed']}" for x in f_ if x['verdict'] == 'FAIL']
        return sum(1 for m in meta.values() if worst([f['verdict'] for f in m['findings']]) == 'FAIL'), cels, meta, faults
    E1 = f'the drawer returns one picture of the sheet\'s shape ({sw} x {sh_}, within 3%)'
    if cdir is not None and (cdir / 'sheet.json').is_file() and (cdir / 'drawn.png').is_file():
        mc = json.loads((cdir / 'sheet.json').read_text()); im = cv2.imread(str(cdir / 'drawn.png')) if hashlib.sha256((cdir / 'drawn.png').read_bytes()).hexdigest() == mc.get('picture') else None
        if im is not None:
            t3 = time.perf_counter(); nfail, cels, meta, _ = process(im); T['cut'] += time.perf_counter() - t3
            if nfail == 0:                                 # a kept picture that no longer passes is drawn again
                F.append(rec('WRK-01', 'PASS', S['id'], E1, f"the picture kept from an earlier run ({mc.get('picture', '')[:12]}), cut and checked again"))
                for m in meta.values(): F.extend(m['findings'])
                deliver(cels, meta, 'CACHED', mc.get('attempt', 1), 0.0); return rows, F, T, 0
    t1 = time.perf_counter(); gs = guide_sheet(S); cv2.imwrite(str(work / 'guide-sheet.png'), gs); T['sheet'] = time.perf_counter() - t1
    if dry:
        for j in S['jobs']: rows.append(dict(job=j['id'], sheet=S['id'], state='NOT DRAWN', why='dry run: the request was prepared, nothing was drawn'))
        (work / 'request.txt').write_text(request(S, None, anchor)[0]); return rows, F, T, 0
    faults = None; best = None; calls = 0
    for attempt in range(1, tries + 1):
        prompt, refs = request(S, faults, anchor); (work / f'request-{attempt}.txt').write_text(prompt); t2 = time.perf_counter(); err = None; calls += 1
        try: p = drawer(work, work / 'guide-sheet.png', refs, prompt, (sw, sh_)); im = cv2.imread(str(p))
        except Exception as e: im = None; err = f'{type(e).__name__}: {e}'
        T['draw'] += time.perf_counter() - t2; t3 = time.perf_counter()
        if im is None: f1 = [rec('WRK-01', 'FAIL', S['id'], E1, f"attempt {attempt}: no picture ({err or 'unreadable'})")]; faults = ['no picture was saved as drawn.png']; cand = None
        elif abs(im.shape[1] / im.shape[0] - sw / sh_) > 0.03 * sw / sh_: f1 = [rec('WRK-01', 'FAIL', S['id'], E1, f"attempt {attempt}: the picture is {im.shape[1]} x {im.shape[0]}, not the sheet's shape")]; faults = [f'the picture must be exactly {sw} x {sh_} pixels']; cand = None
        else:
            shutil.copyfile(p, work / f'drawn-{attempt}.png'); f1 = [rec('WRK-01', 'PASS', S['id'], E1, f"attempt {attempt}: {im.shape[1]} x {im.shape[0]}")]; nfail, cels, meta, faults = process(im); cand = (nfail, attempt, cels, meta)
        T['cut'] += time.perf_counter() - t3
        if cand is not None and (best is None or cand[0] < best[0]): best = cand + (f1,)
        if cand is not None and cand[0] == 0: break
        if cand is None: F.extend(f1)
    if best is None:
        for j in S['jobs']: rows.append(dict(job=j['id'], sheet=S['id'], state='FAILED', why=f'no usable picture in {tries} attempt(s)'))
        return rows, F, T, calls
    nfail, attempt, cels, meta, f1 = best; F.extend(f1)
    for m in meta.values(): F.extend(m['findings'])
    deliver(cels, meta, 'DRAWN', attempt, T['draw'] + T['cut'])
    if cdir is not None and nfail == 0:
        cdir.mkdir(parents=True, exist_ok=True); shutil.copyfile(work / f'drawn-{attempt}.png', cdir / 'drawn.png')
        (cdir / 'sheet.json').write_text(json.dumps(dict(key=key, sheet=S['id'], draw=DRAW, prompt=PROMPT, drawer=drawer_name, attempt=attempt, picture=hashlib.sha256((cdir / 'drawn.png').read_bytes()).hexdigest()), indent=1))
    return rows, F, T, calls


def run(jobs, out, drawer=None, drawer_name='codex', cache=None, workers=1, tries=2, limit=None, dry=False):
    """all the sheets of the selected jobs. Returns the report (also written to OUT/worker-report.json and cels.json)"""
    out = Path(out); out.mkdir(parents=True, exist_ok=True); drawer = drawer or codex; t0 = time.perf_counter(); SS = sheets(jobs); left = SS[limit:] if limit else []; SS = SS[:limit] if limit else SS; _hash.clear()
    G = {}
    for S in SS: G.setdefault((S['shot'], S['actor']), []).append(S)
    def lead(L):
        """the sheets of one actor in one shot, in order, until one gives an accepted cel: that cel is the anchor of the rest"""
        done = []
        for i, S in enumerate(L):
            r = do_sheet(S, out, drawer, drawer_name, cache, tries, dry); done.append(r); ok = next((c for c in r[0] if c['state'] in ('DRAWN', 'CACHED')), None)
            if ok:
                cel = cv2.imread(str(out / ok['file']), cv2.IMREAD_UNCHANGED); c = crop(cel, S['window'], 0); g = np.zeros(c.shape[:2] + (3,), np.uint8); g[:] = (0, 255, 0); g[c[..., 3] > 0] = c[c[..., 3] > 0][:, :3]
                cols, rows_, sw, sh_ = LAYOUT[S['n']]; a = out / 'work' / S['id'].replace(':', '_') / 'anchor.png'; cv2.imwrite(str(a), cv2.resize(g, (sw // cols, sh_ // rows_), interpolation=cv2.INTER_CUBIC)); return done, [(X, a) for X in L[i + 1:]]
            if dry: return done + [do_sheet(X, out, drawer, drawer_name, cache, tries, dry) for X in L[i + 1:]], []
        return done, []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        first = list(ex.map(lead, G.values())); res = [r for d, _ in first for r in d]; res += list(ex.map(lambda p: do_sheet(p[0], out, drawer, drawer_name, cache, tries, dry, p[1]), [p for _, rest in first for p in rest]))
    rows = [r for a, _, _, _ in res for r in a]; F = [f for _, b, _, _ in res for f in b]; T = {k: round(sum(t[k] for _, _, t, _ in res), 2) for k in ('validate', 'sheet', 'draw', 'cut')}; wall = time.perf_counter() - t0; calls = sum(c for _, _, _, c in res)
    for S in left: rows += [dict(job=j['id'], sheet=S['id'], state='NOT DRAWN', why='outside the limit of this run') for j in S['jobs']]
    st = {}
    for r in rows: st[r['state']] = st.get(r['state'], 0) + 1
    made = st.get('DRAWN', 0) + st.get('CACHED', 0); frames = sum(r['exposure'][1] - r['exposure'][0] + 1 for r in rows if r['state'] in ('DRAWN', 'CACHED'))
    scale = 1 if sys.platform == 'darwin' else 1024; mem = (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss + resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss) * scale
    rep = dict(format='worker-1', rules=RULES, prompt=PROMPT, drawer=drawer_name, status='DRAFT: nothing here is approved; the checks are the worker\'s own bookkeeping', jobs=len(jobs), sheets=len(SS), drawer_calls=calls, states=st,
               verdict=worst([f['verdict'] for f in F]) if F else 'NEEDS REVIEW', seconds=dict(T, wall=round(wall, 2)), cache_hits=st.get('CACHED', 0), peak_memory_mb=round(mem / 1e6, 1), workers=workers,
               throughput=dict(cels_per_hour=round(made / wall * 3600, 1) if wall > 0 else None, film_seconds_of_one_actor_per_hour=round(frames / 24 / wall * 3600, 1) if wall > 0 else None, note='one actor layer only; a finished second of film needs every actor, the background and assembly'), findings=F)
    (out / 'worker-report.json').write_text(json.dumps(rep, indent=1)); old = json.loads((out / 'cels.json').read_text())['cels'] if (out / 'cels.json').is_file() else []
    ids = {r['job'] for r in rows}; (out / 'cels.json').write_text(json.dumps(dict(format='cels-1', status=rep['status'], cels=[r for r in old if r['job'] not in ids] + rows), indent=1))
    L = [f"# Drawing worker ({RULES}, {PROMPT}, drawer {drawer_name}): {rep['verdict']}", '', f"{len(jobs)} job(s) on {len(SS)} sheet(s); {', '.join(f'{v} {k}' for k, v in sorted(st.items()))}; {calls} drawer call(s); {wall:.0f} s in all (drawing {T['draw']:.0f} s); peak memory {rep['peak_memory_mb']:.0f} MB", '', '| Job | Rule | Verdict | Observed |', '|---|---|---|---|']
    L += [f"| {f['job']} | {f['rule']} | {f['verdict']} | {f['observed']} |" for f in F if f['verdict'] != 'PASS'] or ['| | | | nothing but passes |']; (out / 'worker-report.md').write_text('\n'.join(L) + '\n'); return rep


if __name__ == '__main__':
    A = sys.argv[1:]; opt = {}
    for k in ('--shots', '--actors', '--ids', '--cache', '--workers', '--tries', '--limit', '--drawer'):
        if k in A: i = A.index(k); opt[k] = A[i + 1]; del A[i:i + 2]
    dry = '--dry' in A; A = [a for a in A if a != '--dry']
    if len(A) != 2: sys.exit(__doc__)
    if opt.get('--drawer', 'codex') != 'codex': sys.exit('the only drawer of the command line is codex (the tests bring their own)')
    J = select(load(A[0]), *[set(opt[k].split(',')) if k in opt else None for k in ('--shots', '--actors', '--ids')])
    if not J: sys.exit('no job matches')
    rep = run(J, A[1], cache=opt.get('--cache'), workers=int(opt.get('--workers', 1)), tries=int(opt.get('--tries', 2)), limit=int(opt['--limit']) if '--limit' in opt else None, dry=dry)
    print((Path(A[1]) / 'worker-report.md').read_text()); sys.exit(1 if rep['verdict'] == 'FAIL' else 0)
