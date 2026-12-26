"""THE OBSERVER (obs-1): what can be measured of one actor from the paint of their own cel, and nothing else.
  python3 qa/observer.py CELS.json CEL_ROOT OUT.json [--palettes PALETTES.json] [--shots Q,J]

CELS.json lists the delivered cels: {cels: [{shot, actor, exposure [first, last], file}]} (the drawing worker's cels.json has this shape; only
those four fields are read, never its measures or verdicts). One actor a cel, transparent RGBA. OUT.json is observation records in the form
finish/art_actors.py reads. The observer never opens a guide, a movement file or a job list: a point is either measured from paint or it is
'ambiguous' with the reason. The gate compares with the guide afterwards.

What is measured, and how (the method name is on every landmark):
  head_center               alpha_top_lobe_centroid     the silhouette is followed down from its top, row by row, to the neck (where it narrows and
                                                        widens again) or to the shoulders (where it suddenly widens). The centre of that lobe. Hair is
                                                        part of the lobe, so a topknot or a ponytail pulls the point: the uncertainty says so
  face_skin_centroid_proxy  skin_component_in_top_lobe  the largest region of the actor's skin colour inside the lobe (needs a palette). A proxy:
                                                        it moves with the head and is not its centre
  left_hand / right_hand    skin_region_screen_side_frontal  regions of skin colour below the head that are not the neck (needs a palette). Two apart
                                                        and a visible face: the one on the right of the screen is the actor's left. One region, a face
                                                        not seen, or regions touching: ambiguous, never guessed
  left_foot / right_foot    alpha_bottom_lobe_screen_side_frontal  the two lowest lobes of the silhouette's lower edge, each its lowest part. Same rule for
                                                        sides. Paint that runs off the canvas: ambiguous
  crotch_apex_proxy         alpha_leg_gap_apex          the top of the gap between two legs, when the gap is a quarter of the figure or more (a robe
                                                        has none). A proxy of the pelvis
  pelvis, elbows, knees, shoulders                      not measurable from paint without a pose model: pelvis is always written as ambiguous
An uncertainty is what the method cannot tell, in pixels: the lobe's own fuzziness, how far the point moves when the colour tolerance is
changed, the size of the blob. It is not an error against the guide, which the observer has not seen.

A palette is the actor's design colours, from the design sheet or measured from approved drawings: {actor: {skin: [[r, g, b], ...], tol: 14}}
(tol is a distance in Lab). Without one, everything that needs skin is ambiguous.
Each actor record also carries `measures` (box, area, lobe, region colours, counts) for the sequence checks in qa/sequence.py."""
import sys, json, hashlib, math
from pathlib import Path
import numpy as np, cv2
OBSERVER = 'qa/observer.py obs-1: paint only'
ALPHA = 128          # paint is alpha at or over this
SPECK = 0.002        # components under this share of the paint are specks: left out of the figure, and counted
NECK = 0.82          # the lobe has narrowed to this share of its widest: a neck may follow
SHOULDER = 1.35      # the row is this many times the lobe's widest: shoulders
FLAT = 0.25          # the head's sides: the width grows by under this many pixels a row
LOBE_MIN, LOBE_MAX = 0.04, 0.45       # a head lobe is between these shares of the figure's height (a figure cut by the frame may be mostly head)
TOL = 14.0           # Lab distance to a palette colour that counts as that colour, unless the palette says
FACE = 0.06          # share of the head lobe a skin region must fill to be read as a face
GAP = 0.25           # share of the figure's height a leg gap must have to be read as legs
FOOT = 0.045         # share of the figure's height taken as a foot above a lobe's lowest point
VALLEY = 0.03        # share of the figure's height the lower edge must rise between two lobes
CUT = 'the paint runs off the side of the canvas: the figure is not whole, and its parts cannot be told by their place'
LOW = 0.30           # a foot lobe ends within this share of the figure's height of the lowest paint


def lm(i, xy, vis, method, unc=None, **more):
    d = dict(id=i, xy=None if xy is None else [round(float(xy[0]), 2), round(float(xy[1]), 2)], visibility=vis, method=method)
    if unc is not None: d['uncertainty_px'] = round(float(unc), 1)
    d.update(more); return d
def amb(i, method, reason): return lm(i, None, 'ambiguous', method, reason=reason)
def lab(bgr): return cv2.cvtColor(np.ascontiguousarray(bgr[..., :3]), cv2.COLOR_BGR2LAB).astype(np.float32)
def lab_of(rgb): return cv2.cvtColor(np.uint8([[list(rgb)[::-1]]]), cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)


def silhouette(im):
    """the figure: the paint, without specks. Returns (mask, specks dropped, their pixels)"""
    m = (im[..., 3] >= ALPHA).astype(np.uint8); n, L, S, _ = cv2.connectedComponentsWithStats(m, 8)
    if n < 2: return m.astype(bool), 0, 0
    tot = S[1:, 4].sum(); keep = [i for i in range(1, n) if S[i, 4] >= SPECK * tot]
    return np.isin(L, keep), n - 1 - len(keep), int(tot - sum(S[i, 4] for i in keep))


def top_runs(m):
    """the silhouette followed down from its top: [(y, x0, x1)] of the run under the run above"""
    ys = np.nonzero(m.any(1))[0]; y0, y1 = int(ys[0]), int(ys[-1]); xs = np.nonzero(m[y0])[0]; a, b = int(xs[0]), int(xs[-1]); runs = []
    for y in range(y0, y1 + 1):
        row = m[y]
        if not row[a:b + 1].any(): break
        c = (a + b) // 2 if row[(a + b) // 2] else a + int(np.argmax(row[a:b + 1])); lo = hi = c
        while lo > 0 and row[lo - 1]: lo -= 1
        while hi < m.shape[1] - 1 and row[hi + 1]: hi += 1
        runs.append((y, lo, hi)); a, b = lo, hi
    return runs


def top_lobe(m, start=0):
    """the head lobe: from the top, the first stretch where the width hardly grows (the head's sides) sets the head's width; the lobe ends
    at the neck (narrower, then wider again) or at the shoulders (suddenly wider). `start` skips rows already found to be hair or a hat.
    Returns (dict(mask, top, neck, width, height, how), None) or (None, reason)"""
    if not m.any(): return None, 'no paint'
    runs = top_runs(m); w = np.array([hi - lo + 1 for _, lo, hi in runs], float); y0 = runs[0][0]; ys = np.nonzero(m.any(1))[0]; fig = int(ys[-1]) - y0 + 1; wp = None; narrow = None; neck = how = None
    ws = np.convolve(np.pad(w, 1, mode='edge'), np.ones(3) / 3, 'valid'); flat = False
    for d in range(max(3, start), len(w)):
        k = max(2, int(0.08 * ws[d])); grow = (ws[min(len(w) - 1, d + k)] - ws[max(0, d - k)]) / (2 * k) if d + k < len(w) else 9.0
        if wp is None or flat:                                      # the head's sides: the width grows by under FLAT px a row. Its widest there is the head's width
            if grow <= FLAT and d - start >= 0.25 * ws[d] and ws[d] >= 4: wp = max(wp or 0.0, float(w[d])); flat = True; continue
            if wp is None: continue
            flat = False
        if narrow is None and w[d] >= SHOULDER * wp: how, neck = 'shoulders', d; break
        if narrow is None and w[d] <= NECK * wp: narrow = (w[d], d)
        elif narrow is not None:
            if w[d] < narrow[0]: narrow = (w[d], d)
            elif w[d] >= 1.15 * narrow[0] + 1: how, neck = 'neck', narrow[1]; break
    if neck is None: return None, 'below its top the silhouette never keeps a width and then narrows to a neck or widens to shoulders: no head lobe can be told from it'
    h = neck
    if not (LOBE_MIN * fig <= h <= LOBE_MAX * fig) or not (0.5 <= h / max(wp, 1) <= 2.6): return None, f'the top lobe ({wp:.0f} px wide, {h} px tall, in a figure {fig} px tall) is not shaped like a head'
    chin = max(d for d in range(neck) if w[d] >= 0.6 * wp) + 1      # rows of a bare neck under the head are not the head
    L = np.zeros_like(m)
    for y, lo, hi in runs[:chin]: L[y, lo:hi + 1] = True
    return dict(mask=L, top=y0, neck=y0 + neck, width=int(wp), height=int(chin), how=how, depth=neck), None


def colour_mask(LAB, m, refs, tol):
    out = np.zeros(m.shape, bool)
    for r in refs: out |= np.linalg.norm(LAB - lab_of(r), axis=2) <= tol
    out &= m; return cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
def comps(mask, least):
    n, L, S, C = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    return [dict(area=int(S[i, 4]), c=(float(C[i][0]), float(C[i][1])), box=[int(S[i, 0]), int(S[i, 1]), int(S[i, 0] + S[i, 2]), int(S[i, 1] + S[i, 3])], mask=L == i) for i in range(1, n) if S[i, 4] >= least]


def lower_lobes(m):
    """lobes of the silhouette's lower edge: [(x0, x1, lowest y)] left to right, and the lower edge per column"""
    cols = np.nonzero(m.any(0))[0]; ys = np.nonzero(m.any(1))[0]; fig = ys[-1] - ys[0] + 1; H = m.shape[0]
    edge = np.full(m.shape[1], -1); edge[cols] = H - 1 - np.argmax(m[::-1, cols], axis=0)
    low = edge >= ys[-1] - LOW * fig; out = []; x = int(cols[0])
    while x <= cols[-1]:
        if not low[x]: x += 1; continue
        x1 = x
        while x1 + 1 <= cols[-1] and low[x1 + 1]: x1 += 1
        out.append([x, x1]); x = x1 + 1
    lobes = []
    for x0, x1 in out:                                                # split a run at a valley: the edge rises by VALLEY of the figure between two lows
        seg = edge[x0:x1 + 1].astype(float); k = max(1, int(0.004 * fig)); seg = np.convolve(np.pad(seg, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid'); cut = [0]
        peak_l = np.maximum.accumulate(seg); peak_r = np.maximum.accumulate(seg[::-1])[::-1]; deep = np.minimum(peak_l, peak_r) - seg >= VALLEY * fig
        i = 0
        while i < len(seg):
            if deep[i]:
                j = i
                while j + 1 < len(seg) and deep[j + 1]: j += 1
                cut.append(i + int(np.argmin(seg[i:j + 1]))); i = j + 1
            else: i += 1
        cut.append(len(seg))
        for a, b in zip(cut, cut[1:]):
            if b - a >= 2: lobes.append((x0 + a, x0 + b - 1, int(edge[x0 + a:x0 + b].max())))
    return lobes, edge, int(fig)


def observe(im, palette=None):
    """one actor's cel (BGRA) -> (landmarks, measures). The palette is {skin: [[r, g, b], ...], tol} or None."""
    H, W = im.shape[:2]; m, specks, speck_px = silhouette(im); L = []; M = dict(paint_px=int(m.sum()), specks=specks, speck_px=speck_px)
    if not m.any():
        return [amb(i, 'alpha_silhouette', 'the cel has no paint') for i in ('head_center', 'pelvis', 'left_hand', 'right_hand', 'left_foot', 'right_foot')], M
    ys, xs = np.nonzero(m); x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max()); fig = y1 - y0 + 1
    M.update(box=[x0, y0, x1 + 1, y1 + 1], centroid=[round(float(xs.mean()), 1), round(float(ys.mean()), 1)], height_px=fig, width_px=x1 - x0 + 1,
             off_edge=[e for e, t in (('left', x0 <= 1), ('top', y0 <= 1), ('right', x1 >= W - 2), ('bottom', y1 >= H - 2)) if t])
    side_cut = bool({'left', 'right'} & set(M['off_edge']))        # part of the figure is outside the canvas: what is seen may be any part of it
    LAB = lab(im); M['mean_lab'] = [round(float(v), 1) for v in LAB[m].mean(0)]
    # ---- the head
    lobe, why = top_lobe(m)
    if 'top' in M['off_edge']: lobe, why = None, 'the paint runs off the top of the canvas: the top of the figure is not its head for certain'
    if lobe is None: L.append(amb('head_center', 'alpha_top_lobe_centroid', why)); M['lobe'] = None
    else:
        ly, lx = np.nonzero(lobe['mask']); c = (lx.mean(), ly.mean()); u = max(3.0, (0.12 if lobe['how'] == 'neck' else 0.18) * lobe['height'])
        L.append(lm('head_center', c, 'visible', 'alpha_top_lobe_centroid', u, scope=f"centre of the silhouette's top lobe down to the {lobe['how']}; hair is part of it"))
        M['lobe'] = dict(centre=[round(float(c[0]), 1), round(float(c[1]), 1)], top=lobe['top'], neck=lobe['neck'], width=lobe['width'], height=lobe['height'], ended_at=lobe['how'], area=int(lobe['mask'].sum()))
    # ---- skin: the face, the hands
    skin = None; face = None
    if palette and palette.get('skin'):
        tol = float(palette.get('tol', TOL)); skin = colour_mask(LAB, m, palette['skin'], tol); M['skin_px'] = int(skin.sum()); least = max(10, int(0.0006 * m.sum()))
        if lobe is not None and not (skin & lobe['mask']).any() and skin[lobe['neck']:lobe['neck'] + int(1.5 * lobe['height'])].any():
            again, _ = top_lobe(m, lobe['depth'])                    # the first lobe has no skin and there is skin just under it: a topknot or a hat. The head is the next lobe
            if again is not None and (skin & again['mask']).any():
                lobe = again; ly, lx = np.nonzero(lobe['mask']); c = (lx.mean(), ly.mean()); L[-1] = lm('head_center', c, 'visible', 'alpha_top_lobe_centroid', max(3.0, 0.22 * lobe['height']), scope="centre of the silhouette's top lobe, taken past a first lobe with no skin in it (hair or a hat), which is part of it")
                M['lobe'] = dict(centre=[round(float(c[0]), 1), round(float(c[1]), 1)], top=lobe['top'], neck=lobe['neck'], width=lobe['width'], height=lobe['height'], ended_at=lobe['how'] + ', past a lobe without skin', area=int(lobe['mask'].sum()))
        if lobe is not None:
            near = cv2.dilate(lobe['mask'].astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool); F = [c for c in comps(skin & near, max(least, int(FACE * lobe['mask'].sum()))) ]      # a sliver of neck under the hair is not a face
            if F:
                face = max(F, key=lambda c: c['area']); var = []
                for k in (0.8, 1.2):
                    G = comps(colour_mask(LAB, m, palette['skin'], tol * k) & near, 1)
                    if G: g = max(G, key=lambda c: c['area']); var.append(math.dist(g['c'], face['c']))
                sens = max(var) if var else 0.0
                L.append(lm('face_skin_centroid_proxy', face['c'], 'visible', 'skin_component_in_top_lobe', max(3.0, sens + 2), area_px=face['area'], tolerance_sensitivity_px=round(sens, 2), scope='largest skin region in the top lobe; not the centre of the head'))
                M['face'] = dict(centre=[round(face['c'][0], 1), round(face['c'][1], 1)], area=face['area'], share_of_lobe=round(face['area'] / max(1, M['lobe']['area']), 3))
            else: L.append(amb('face_skin_centroid_proxy', 'skin_component_in_top_lobe', 'no skin colour in the top lobe: the face is turned away, covered, or not in the palette'))
        else: L.append(amb('face_skin_centroid_proxy', 'skin_component_in_top_lobe', 'no head lobe to look for a face in'))
        # hands: skin below the head that is not the neck
        C = comps(skin & ~(lobe['mask'] if lobe is not None else np.zeros_like(m)), least); hands = []
        for c in C:
            if lobe is not None:
                if c['box'][3] <= lobe['neck']: continue                                                                  # beside or over the head: an ear, a raised hand is not told apart here
                if c['box'][1] <= lobe['neck'] + 0.45 * lobe['height'] and M['lobe']['centre'][0] - 0.6 * lobe['width'] <= c['c'][0] <= M['lobe']['centre'][0] + 0.6 * lobe['width']: continue      # the neck and chest under the chin
            hands.append(c)
        # regions that touch or nearly touch are one cluster (two clasped hands, fingers apart)
        G = []
        for c in sorted(hands, key=lambda c: -c['area']):
            for g in G:
                if any(math.dist(c['c'], d['c']) <= 1.3 * (math.sqrt(c['area']) + math.sqrt(d['area'])) for d in g): g.append(c); break
            else: G.append([c])
        cl = []
        for g in G:
            a = sum(c['area'] for c in g); cl.append(dict(area=a, c=(sum(c['c'][0] * c['area'] for c in g) / a, sum(c['c'][1] * c['area'] for c in g) / a), parts=len(g)))
        big = max((c['area'] for c in cl), default=0); cl = [c for c in cl if c['area'] >= 0.2 * big]; cl.sort(key=lambda c: c['c'][0])
        M['hand_regions'] = [dict(centre=[round(c['c'][0], 1), round(c['c'][1], 1)], area=c['area'], parts=c['parts']) for c in cl]
        hm = 'skin_region_screen_side_frontal'
        if len(cl) == 2 and face is not None and not side_cut:
            for c, i in ((cl[1], 'left_hand'), (cl[0], 'right_hand')): L.append(lm(i, c['c'], 'visible', hm, max(4.0, 0.4 * math.sqrt(c['area'])), area_px=c['area'], scope='centre of a skin region below the head; the side is from the screen side with the face to the camera'))
        else:
            why = (CUT if side_cut and cl else 'no skin colour below the head: the hands are covered, out of the picture, or not in the palette' if not cl else 'one skin region below the head: which hand it is, or whether it is both together, cannot be told' if len(cl) == 1
                   else f'{len(cl)} skin regions below the head: hands cannot be told from other skin' if len(cl) > 2 else 'two skin regions, and no face is seen: which side of the actor is which cannot be told')
            L += [amb(i, hm, why) for i in ('left_hand', 'right_hand')]
    else:
        L.append(amb('face_skin_centroid_proxy', 'skin_component_in_top_lobe', 'no palette for this actor: skin cannot be told from cloth'))
        L += [amb(i, 'skin_region_screen_side_frontal', 'no palette for this actor: skin cannot be told from cloth') for i in ('left_hand', 'right_hand')]
    if side_cut and lobe is not None and face is None:              # a piece of a figure has a top too: without a face in it, it is not a head
        L[:] = [l for l in L if l['id'] != 'head_center']; L.insert(0, amb('head_center', 'alpha_top_lobe_centroid', CUT + '; no face was found in its top lobe')); M['lobe'] = None; lobe = None
    # ---- feet and the leg gap
    fm = 'alpha_bottom_lobe_screen_side_frontal'; lobes, edge, _ = lower_lobes(m); lobes = [l for l in lobes if l[1] - l[0] + 1 >= max(3, 0.012 * fig)]; feet = []
    for a, b, low in lobes:
        band = np.zeros_like(m); band[max(0, int(low - FOOT * fig)):low + 1, a:b + 1] = True; fy, fx = np.nonzero(m & band)
        if len(fx): feet.append(dict(c=(float(fx.mean()), float(fy.mean())), low=low, x=[a, b], cut=low >= H - 2))
    M['foot_lobes'] = [dict(centre=[round(f['c'][0], 1), round(f['c'][1], 1)], lowest=f['low'], columns=f['x'], off_canvas=f['cut']) for f in feet]
    if len(feet) == 2 and not any(f['cut'] for f in feet) and face is not None and not side_cut:
        for f, i in ((feet[1], 'left_foot'), (feet[0], 'right_foot')): L.append(lm(i, f['c'], 'visible', fm, max(4.0, FOOT * fig * 0.6), scope='lowest part of a lobe of the lower edge; nearer the sole than the ankle; the side is from the screen side with the face to the camera'))
    else:
        why = ('the paint runs off the bottom of the canvas' if any(f['cut'] for f in feet) else CUT if side_cut else 'two lower lobes, and no face is seen (or no palette): which side of the actor is which cannot be told' if len(feet) == 2
               else f'{len(feet)} lobe(s) on the lower edge: two feet cannot be told')
        L += [amb(i, fm, why) for i in ('left_foot', 'right_foot')]
    apex = None
    if len(feet) == 2:
        a, b = feet[0]['x'][1] + 1, feet[1]['x'][0] - 1
        if b >= a:
            seg = edge[a:b + 1]; seg = np.where(seg < 0, y0 - 1, seg); k = int(np.argmin(seg)); top = int(seg[k]); gap = min(feet[0]['low'], feet[1]['low']) - top
            if top >= y0 and gap >= GAP * fig: apex = (a + k, top); L.append(lm('crotch_apex_proxy', apex, 'visible', 'alpha_leg_gap_apex', max(4.0, 0.03 * fig), gap_px=int(gap), scope='top of the gap between the legs; below the pelvis, not on it'))
    M['leg_gap'] = None if apex is None else [int(apex[0]), int(apex[1])]
    L.append(amb('pelvis', 'not_measurable_from_paint', 'the pelvis is under cloth: no method here places it' + ('' if apex is None else '; the top of the leg gap is given as a proxy')))
    # ---- region colours for the sequence checks (never used to place a point)
    reg = {}
    if lobe is not None:
        hair = lobe['mask'] & ~(skin if skin is not None else np.zeros_like(m)); body = m & ~lobe['mask'] & ~(skin if skin is not None else np.zeros_like(m)); body[:lobe['neck']] = False
        for k, r in (('hair', hair), ('costume', body), ('skin', skin if skin is not None else None)):
            if r is not None and r.sum() >= 30: v = LAB[r]; reg[k] = dict(lab=[round(float(x), 1) for x in v.mean(0)], px=int(r.sum()), dark_share=round(float((v[:, 0] < 40).mean()), 3))
    M['regions'] = reg
    return L, M


def run(cels, root, palettes=None, shots=None):
    """cels: [{shot, actor, exposure, file}]; root: the folder the files are under. Returns the observation document."""
    R = []; root = Path(root)
    for c in sorted(cels, key=lambda c: (c['shot'], c['actor'], c['exposure'][0])):
        if shots and c['shot'] not in shots: continue
        p = root / c['file']; im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED) if p.is_file() else None
        if im is None or im.ndim != 3 or im.shape[2] != 4: R.append(dict(shot=c['shot'], exposure=list(c['exposure']), members=[c['actor']], cel=dict(path=c['file'], sha256='', canvas_px=[0, 0]), actors=[], unreadable=True)); continue
        L, M = observe(im, (palettes or {}).get(c['actor']))
        R.append(dict(shot=c['shot'], exposure=list(c['exposure']), members=[c['actor']], cel=dict(path=c['file'], sha256=hashlib.sha256(p.read_bytes()).hexdigest(), canvas_px=[im.shape[1], im.shape[0]]),
                      coordinate_space=dict(origin='top_left', unit='pixel'), actors=[dict(actor_id=c['actor'], landmarks=L, measures=M)]))
    return dict(version='obs-1', observer=OBSERVER, scope='measured from the paint of each cel; no guide, movement file or job list was opened', palettes=sorted(palettes or {}), records=R)


if __name__ == '__main__':
    A = sys.argv[1:]; pal = shots = None
    if '--palettes' in A: i = A.index('--palettes'); pal = json.loads(Path(A[i + 1]).read_text()); del A[i:i + 2]
    if '--shots' in A: i = A.index('--shots'); shots = set(A[i + 1].split(',')); del A[i:i + 2]
    if len(A) != 3: sys.exit(__doc__)
    D = json.loads(Path(A[0]).read_text()); O = run(D['cels'] if isinstance(D, dict) else D, A[1], pal, shots); Path(A[2]).write_text(json.dumps(O, indent=1) + '\n')
    n = sum(1 for r in O['records'] for a in r['actors'] for l in a['landmarks'] if l['visibility'] == 'visible'); k = sum(1 for r in O['records'] for a in r['actors'] for l in a['landmarks'] if l['visibility'] == 'ambiguous')
    print(f"{len(O['records'])} cel(s) observed: {n} point(s) measured, {k} ambiguous")
