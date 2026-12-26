"""THE DRAWINGS AS A SEQUENCE (seq-1): what goes wrong between one cel and the next, checked without any landmark being trusted.
  python3 qa/sequence.py PACK_DIR OBSERVATIONS.json --cels DIR [--shots Q,J] [REPORT.md]

OBSERVATIONS.json is what qa/observer.py wrote: its `measures` (box, area, head lobe, region colours, counts) are read here, its landmarks are
not. The pack's guide is used only to say what the plan expects of each frame; nothing measured comes from it.
Every finding: rule, verdict (PASS, FAIL, NEEDS REVIEW), shot, frames, actor, expected, observed. A measure the observer could not take is
NEEDS REVIEW, never a pass.

  SEQ-01 identity colours   the mean colour of hair, skin and costume stays the actor's own from cel to cel (distance in Lab from the shot's
                            median: over DE_REVIEW a person looks, over DE_FAIL it is another design)
  SEQ-02 head size          the head lobe against the head the guide's camera gives: the ratio stays what it is for the shot
  SEQ-03 size               the figure's height and painted area against the guide's figure: no jump between neighbours the guide does not make
  SEQ-04 flicker            the head and the figure's middle, measured against the guide, do not jump one way and straight back
  SEQ-05 limbs              every head, hand and foot the guide has in the picture and uncovered has paint near it; hands and feet counted in
                            one cel are not gone in the next while the guide keeps them apart
  SEQ-06 reach              no paint further from the guide's limbs than REACH head heights (hair and cloth have that much room)
  SEQ-07 facing             the face is on the side of the head the guide faces; a face is seen when the guide faces the camera and not when
                            it faces away
  SEQ-08 held or boiling    two cels that are the same picture while the guide moves, or that differ while the guide holds
  SEQ-09 mass               the figure's middle travels as the guide's does over the shot (the camera is in both): a frozen or sliding actor
All limits are diagnostic defaults: a failure names the frames and the numbers so a person can overrule it, and none is to be loosened to pass art."""
import sys, json, math
from pathlib import Path
import numpy as np, cv2
HERE = Path(__file__).resolve().parent; R = HERE.parent
for d in ('gates', 'grey3d', 'finish'):
    if str(R / d) not in sys.path: sys.path.insert(0, str(R / d))
import art_actors as AA, guides as GD, fixture_art as FA
RULES = 'seq-1'
DE_REVIEW, DE_FAIL = 5.0, 10.0       # Lab distance of a region's mean colour from the shot's median
HEAD_REVIEW, HEAD_FAIL = 0.15, 0.30  # change of the head lobe : guide head ratio from the shot's median
SIZE_REVIEW, SIZE_FAIL = 0.08, 0.16  # change between neighbours of figure height : guide height
AREA_REVIEW, AREA_FAIL = 0.10, 0.20  # the same for the square root of the painted area
FLICK = 0.2                          # head heights: a jump and a jump back, each over this, is flicker
NEAR, FAR = 0.5, 1.0                 # head heights: a guide joint has paint within NEAR; none within FAR is a missing limb
APART = 1.2                          # head heights: the guide's hands (or feet) this far apart are two things to see
REACH = 1.5                          # head heights from the guide's limbs that paint may reach
OUT_REVIEW, OUT_FAIL = 0.005, 0.03   # share of the paint beyond REACH
SIDE = 0.2                           # share of the head lobe's width the face sits off its middle to count as turned
TURN = 0.35                          # share of the guide's facing that runs across the screen to count as turned
SAME = 0.97                          # intersection over union of two silhouettes that makes them the same picture
MOVE = 0.25                          # head heights the guide moves a joint for a held drawing to matter
GAIN_MIN, ERR = 0.45, 0.6            # as finish/art_actors.py: share of planned travel that must show, and how far off it may be
ENDS = ('head', 'Lhand', 'Rhand', 'Lankle', 'Rankle')
rec = AA.rec


def series(O):
    """{(shot, actor): [dict(a, b, path, M)]} in film order, one actor a cel"""
    S = {}
    for r in O.get('records', []):
        for a in r.get('actors', []):
            S.setdefault((r['shot'], a['actor_id']), []).append(dict(a=r['exposure'][0], b=r['exposure'][1], path=r['cel'].get('path'), M=a.get('measures') or {}))
    for k in S: S[k].sort(key=lambda x: x['a'])
    return S
def fr(X): return ', '.join(str(x) for x in X[:8]) + (f' and {len(X) - 8} more' if len(X) > 8 else '')
def vfrom(bad, soft): return 'FAIL' if bad else 'NEEDS REVIEW' if soft else 'PASS'


def guide_box(G, n, w):
    """the guide's figure in the canvas: top and bottom of its joints (clipped), their middle"""
    P = G.px(n, w); xy = np.array([p[:2] for p in P.values()], float)
    if not len(xy): return None
    y0, y1 = np.clip(xy[:, 1].min(), 0, G.H), np.clip(xy[:, 1].max(), 0, G.H); return dict(h=float(y1 - y0), c=xy.mean(0))


def facing(G, n, w):
    """how the guide faces at frame n: 'left', 'right', 'camera', 'away', or None if the movement has no face direction"""
    F = G.FR[n]; J = F['J'].get(w, {})
    if 'face' not in J or 'head' not in J: return None
    h = np.array(J['head'], float); f = np.array(J['face'], float); f = f / max(np.linalg.norm(f), 1e-9); a, _ = GD.proj(F, list(h)); b, _ = GD.proj(F, list(h + 0.3 * f))
    if not a or not b: return None
    one = G.head_px(n, w) / (AA.HEAD * float(G.h.get(w, 1.75))); across = (b[0] - a[0]) / (0.3 * one)
    if abs(across) >= TURN: return 'right' if across > 0 else 'left'
    return 'camera' if float(f @ (np.array(F['eye'], float) - h)) > 0 else 'away'


def check(M, B, O, cels=None, scope=None):
    F = []; W, H = M.get('canvas', [GD.W, GD.H]); G = AA.Guide(B, (W, H)); S = series(O)
    def mask(x):
        if cels is None or not x['path']: return None
        im = cv2.imread(str(Path(cels) / x['path']), cv2.IMREAD_UNCHANGED)
        return None if im is None or im.ndim != 3 or im.shape[2] != 4 or im.shape[:2] != (H, W) else im[..., 3] >= 128
    for (sid, w), X in sorted(S.items()):
        if scope and sid not in scope: continue
        X = [x for x in X if w in G.FR[x['a']]['J']]; span = [X[0]['a'], X[-1]['b']] if X else [0, 0]
        if len(X) < 2: F.append(rec('SEQ-00', 'NEEDS REVIEW', sid, span, w, 'a sequence is two cels or more', f'{len(X)} cel(s) of {w} in the guide: nothing to compare')); continue
        hp = {x['a']: G.head_px(x['a'], w) for x in X}; MK = {x['a']: mask(x) for x in X}
        def cut(x):                                                 # the figure is not whole in the picture: by the drawing, or by the guide
            P = G.px(x['a'], w); return bool({'left', 'right'} & set(x['M'].get('off_edge') or [])) or any(not (0 <= p[0] < W) for p in P.values())
        gone = [x['a'] for x in X if not any(0 <= p[0] < W and 0 <= p[1] < H for p in G.px(x['a'], w).values())]
        if gone: F.append(rec('SEQ-00', 'NEEDS REVIEW', sid, span, w, "a cel is drawn where the guide has the actor in the picture", f"frame(s) {fr(gone)}: there is a cel of {w} and no joint of theirs is inside the guide's picture; those cels are left out of the checks below")); X = [x for x in X if x['a'] not in gone]
        if len(X) < 2: continue
        # ---- SEQ-01 identity colours
        E = f"the mean colour of hair, skin and costume is within {DE_REVIEW} (Lab) of the shot's median; over {DE_FAIL} is another design"; bad = []; soft = []; said = []
        for k in ('hair', 'skin', 'costume'):
            V = [(x['a'], np.array(x['M']['regions'][k]['lab'], float) * [100 / 255, 1, 1]) for x in X if x['M'].get('regions', {}).get(k)]
            miss = [x['a'] for x in X if not x['M'].get('regions', {}).get(k)]
            if miss: soft.append(f"{k} not measured on frame(s) {fr(miss)}")
            if len(V) < 2: continue
            med = np.median([v for _, v in V], axis=0); D = [(float(np.linalg.norm(v - med)), n) for n, v in V]; d, n = max(D)
            if d > DE_FAIL: bad.append(f"{k}: frame(s) {fr([n_ for d_, n_ in D if d_ > DE_FAIL])} are up to {d:.1f} from the median colour (worst {n})")
            elif d > DE_REVIEW: soft.append(f"{k}: frame(s) {fr([n_ for d_, n_ in D if d_ > DE_REVIEW])} are up to {d:.1f} from the median colour (worst {n})")
            else: said.append(f'{k} within {d:.1f}')
        F.append(rec('SEQ-01', vfrom(bad, soft), sid, span, w, E, '; '.join(bad + soft) or '; '.join(said)))
        # ---- SEQ-02 head size
        E = f"the head lobe against the guide's head keeps its ratio over the shot (a change over {HEAD_REVIEW:.0%}: a person looks; over {HEAD_FAIL:.0%}: FAIL)"
        V = [(x['a'], math.sqrt(x['M']['lobe']['area']) / hp[x['a']]) for x in X if x['M'].get('lobe')]      # the root of the lobe's area: a neck that shows more or less changes it little; miss = [x['a'] for x in X if not x['M'].get('lobe')]
        if len(V) < 2: F.append(rec('SEQ-02', 'NEEDS REVIEW', sid, span, w, E, f'a head lobe was found on {len(V)} of {len(X)} cel(s): the head size is not checked'))
        else:
            med = float(np.median([v for _, v in V])); D = [(abs(v / med - 1), n, v) for n, v in V]; d, n, v = max(D)
            bad = [f"frame(s) {fr([n_ for d_, n_, _ in D if d_ > HEAD_FAIL])}: the head is up to {d:.0%} off the shot's own ratio ({v:.2f} against {med:.2f} of the guide's head, worst {n})"] if d > HEAD_FAIL else []
            soft = ([f"frame(s) {fr([n_ for d_, n_, _ in D if d_ > HEAD_REVIEW])}: the head is up to {d:.0%} off the shot's own ratio ({v:.2f} against {med:.2f}, worst {n})"] if HEAD_REVIEW < d <= HEAD_FAIL else []) + ([f'no head lobe on frame(s) {fr(miss)}'] if miss else [])
            F.append(rec('SEQ-02', vfrom(bad, soft), sid, span, w, E, '; '.join(bad + soft) or f"the head is {med:.2f} of the guide's head, within {d:.0%} on all {len(V)} cels"))
        # ---- SEQ-03 size jumps
        E = f"between neighbours, figure height : guide height changes under {SIZE_REVIEW:.0%} (over {SIZE_FAIL:.0%}: FAIL) and painted area under {AREA_REVIEW:.0%} (over {AREA_FAIL:.0%}: FAIL)"; bad = []; soft = []; top = (0, '')
        Q = []
        for x in X:
            g = guide_box(G, x['a'], w)
            Q.append(None if not g or g['h'] < 8 or not x['M'].get('height_px') or cut(x) else (x['M']['height_px'] / g['h'], math.sqrt(x['M']['paint_px']) / g['h']))
        for x, y, p, q in zip(X, X[1:], Q, Q[1:]):
            if p is None or q is None: soft.append(f"frames {x['a']} to {y['a']}: not measured (cut by the side of the frame, or no paint)"); continue
            dh, da = abs(q[0] / p[0] - 1), abs(q[1] / p[1] - 1); say = f"frames {x['a']} to {y['a']}: height {dh:.0%}, area {da:.0%}"
            if dh > SIZE_FAIL or da > AREA_FAIL: bad.append(say)
            elif dh > SIZE_REVIEW or da > AREA_REVIEW: soft.append(say)
            top = max(top, (max(dh, da), say))
        F.append(rec('SEQ-03', vfrom(bad, soft), sid, span, w, E, '; '.join((bad + soft)[:6]) + (f' and {len(bad + soft) - 6} more' if len(bad + soft) > 6 else '') or f'largest change: {top[1]}'))
        # ---- SEQ-04 flicker
        E = f"measured against the guide, the head and the figure's middle do not jump over {FLICK} head heights one way and straight back"; ev = []; miss = 0
        for name, get in (('head', lambda x: x['M']['lobe']['centre'] if x['M'].get('lobe') else None), ('middle', lambda x: x['M'].get('centroid'))):
            Z = []
            for x in X:
                o = get(x); g = G.px(x['a'], w).get('head') if name == 'head' else guide_box(G, x['a'], w)
                g = None if g is None else (g[:2] if name == 'head' else g['c']); Z.append(None if o is None or g is None or (name == 'middle' and (cut(x) or x['M'].get('off_edge'))) else (np.array(o, float) - np.array(g, float)) / hp[x['a']])
            miss += sum(z is None for z in Z)
            for i in range(1, len(Z) - 1):
                if Z[i - 1] is None or Z[i] is None or Z[i + 1] is None: continue
                d0, d1 = Z[i] - Z[i - 1], Z[i + 1] - Z[i]; n0, n1 = float(np.linalg.norm(d0)), float(np.linalg.norm(d1))
                if n0 >= FLICK and n1 >= FLICK and float(d0 @ d1) < -0.5 * n0 * n1: ev.append(f"{name} at frame {X[i]['a']}: {n0:.2f} head heights off and {n1:.2f} back")
        F.append(rec('SEQ-04', 'FAIL' if len(ev) >= 2 else 'NEEDS REVIEW' if ev or miss else 'PASS', sid, span, w, E, '; '.join(ev[:5]) + (f' and {len(ev) - 5} more' if len(ev) > 5 else '') + (f'{"; " if ev else ""}{miss} measure(s) missing' if miss else '') or 'no jump and return'))
        # ---- SEQ-05 limbs
        E = f"each head, hand and foot the guide has in the picture and uncovered has paint within {NEAR} head heights (none within {FAR}: missing); hands and feet counted on one cel are not gone on the next while the guide keeps them {APART} head heights apart"; bad = []; soft = []
        for x in X:
            mk = MK[x['a']]; P = G.px(x['a'], w)
            if mk is None: soft.append(f"frame {x['a']}: the cel was not read"); continue
            dist = cv2.distanceTransform((~mk).astype(np.uint8), cv2.DIST_L2, 3)
            for j in ENDS:
                p = P.get(j)
                if p is None or not (0 <= p[0] < W and 0 <= p[1] < H) or G.cover(x['a'], w, j) != 'clear': continue
                d = float(dist[int(p[1]), int(p[0])]) / hp[x['a']]
                if d > FAR: bad.append(f"frame {x['a']}: nothing is drawn within {d:.1f} head heights of the guide's {j}")
                elif d > NEAR: soft.append(f"frame {x['a']}: the nearest paint to the guide's {j} is {d:.1f} head heights away")
        def apart(n, a, b):
            P = G.px(n, w); return a in P and b in P and all(0 <= P[j][0] < W and 0 <= P[j][1] < H - 0.3 * hp[n] for j in (a, b)) and math.dist(P[a][:2], P[b][:2]) >= APART * hp[n]
        for key, a, b, what in (('hand_regions', 'Lhand', 'Rhand', 'hand'), ('foot_lobes', 'Lankle', 'Rankle', 'foot')):
            if any(key not in x['M'] for x in X): soft.append(f'{what}s were not counted (no palette, or no paint)'); continue
            for x, y in zip(X, X[1:]):
                cx, cy = len(x['M'][key]), len(y['M'][key])
                if apart(x['a'], a, b) and apart(y['a'], a, b) and min(cx, cy) < 2 <= max(cx, cy): bad.append(f"{cx} {what} region(s) on frame {x['a']} and {cy} on frame {y['a']}, and the guide has two {what}s apart on both")
            lone = [x['a'] for x in X if apart(x['a'], a, b) and len(x['M'][key]) < 2]
            if lone and not any(what in s for s in bad): soft.append(f"under two {what} regions on frame(s) {fr(lone)} where the guide has two apart: covered by the drawing's own cloth, or not drawn")
        F.append(rec('SEQ-05', vfrom(bad, soft), sid, span, w, E, '; '.join((bad + soft)[:6]) + (f' and {len(bad + soft) - 6} more' if len(bad + soft) > 6 else '') or "paint at every end of the guide's figure; hands and feet keep their count"))
        # ---- SEQ-06 reach
        E = f"no more than {OUT_REVIEW:.1%} of the paint is over {REACH} head heights from the guide's limbs (over {OUT_FAIL:.0%}: FAIL)"; bad = []; soft = []; top = (0.0, 'none')
        for x in X:
            mk = MK[x['a']]; P = G.px(x['a'], w)
            if mk is None or not mk.any(): soft.append(f"frame {x['a']}: the cel was not read"); continue
            sk = np.full((H, W), 255, np.uint8)
            for a, b, _ in FA.BONES:
                if a in P and b in P: cv2.line(sk, (int(P[a][0]), int(P[a][1])), (int(P[b][0]), int(P[b][1])), 0, 1)
            if 'head' in P: cv2.circle(sk, (int(P['head'][0]), int(P['head'][1])), max(1, int(0.5 * hp[x['a']])), 0, -1)
            dist = cv2.distanceTransform(sk, cv2.DIST_L2, 3) / hp[x['a']]; out = mk & (dist > REACH); share = float(out.sum()) / float(mk.sum())
            if share > 0:
                yy, xx = np.nonzero(out); i = int(np.argmax(dist[yy, xx])); say = f"frame {x['a']}: {share:.1%} of the paint, as far as {dist[yy[i], xx[i]]:.1f} head heights out at ({xx[i]}, {yy[i]})"; top = max(top, (share, say))
                if share > OUT_FAIL: bad.append(say)
                elif share > OUT_REVIEW: soft.append(say)
        F.append(rec('SEQ-06', vfrom(bad, soft), sid, span, w, E, '; '.join((bad + soft)[:5]) + (f' and {len(bad + soft) - 5} more' if len(bad + soft) > 5 else '') or f'most: {top[1]}'))
        # ---- SEQ-07 facing
        E = f"the face is on the side of the head the guide faces (off the middle by {SIDE:.0%} of the head's width counts as turned); seen when the guide faces the camera, not seen when it faces away"; bad = []; soft = []; ok = 0
        for x in X:
            g = facing(G, x['a'], w); Mx = x['M']
            if g is None: soft.append(f"frame {x['a']}: the guide has no facing"); continue
            if not Mx.get('lobe') or 'skin_px' not in Mx: soft.append(f"frame {x['a']}: no head lobe or no palette, the face was not looked for"); continue
            if 'face' not in Mx: o = 'away'
            else: off = (Mx['face']['centre'][0] - Mx['lobe']['centre'][0]) / max(1, Mx['lobe']['width']); o = 'right' if off >= SIDE else 'left' if off <= -SIDE else 'camera'
            if o == g: ok += 1
            elif {o, g} == {'left', 'right'}: bad.append(f"frame {x['a']}: the guide faces screen {g}, the face is drawn to the {o} of the head")
            elif g == 'away': bad.append(f"frame {x['a']}: the guide faces away from the camera, and a face is drawn ({Mx['face']['share_of_lobe']:.0%} of the head)")
            elif o == 'away': (bad if Mx.get('hand_regions') else soft).append(f"frame {x['a']}: the guide faces {g}, and no face is seen in the head" + ('' if Mx.get('hand_regions') else ' (no skin anywhere: the palette may be wrong)'))
            else: soft.append(f"frame {x['a']}: the guide faces {g}, the face reads as {o}")
        F.append(rec('SEQ-07', vfrom(bad, soft), sid, span, w, E, '; '.join((bad + soft)[:5]) + (f' and {len(bad + soft) - 5} more' if len(bad + soft) > 5 else '') or f'the face agrees with the guide on all {ok} cels'))
        # ---- SEQ-08 held or boiling
        E = f"two neighbours are not the same picture (silhouettes {SAME:.0%} alike) while the guide moves a joint over {MOVE} head heights; they do not differ while the guide holds"; bad = []; soft = []; n8 = 0
        for x, y in zip(X, X[1:]):
            a, b = MK[x['a']], MK[y['a']]
            if a is None or b is None: soft.append(f"frames {x['a']} to {y['a']}: not read"); continue
            iou = float((a & b).sum()) / max(1.0, float((a | b).sum())); P, Qy = G.px(x['a'], w), G.px(y['a'], w); mv = max((math.dist(P[j][:2], Qy[j][:2]) for j in P if j in Qy), default=0.0) / hp[y['a']]; n8 += 1
            if iou >= SAME and mv >= MOVE: bad.append(f"frames {x['a']} and {y['a']} are the same picture ({iou:.1%} alike) and the guide moves {mv:.2f} head heights between them")
            elif iou < 0.9 and mv < 0.05: soft.append(f"frames {x['a']} and {y['a']} differ ({iou:.0%} alike) and the guide holds")
        F.append(rec('SEQ-08', vfrom(bad, soft), sid, span, w, E, '; '.join((bad + soft)[:6]) + (f' and {len(bad + soft) - 6} more' if len(bad + soft) > 6 else '') or f'{n8} pair(s): each drawing moves when the guide moves'))
        # ---- SEQ-09 mass
        E = f"from the first cel to each later one, the middle of the paint travels as the middle of the guide's figure: at least {GAIN_MIN:.0%} of a planned travel over {MOVE * 2} head heights, within {ERR:.0%} of it; and not over that when the guide holds"; bad = []; n9 = 0; big = 0.0
        x0 = X[0]; g0 = guide_box(G, x0['a'], w); c0 = x0['M'].get('centroid')
        for x in X[1:]:
            g = guide_box(G, x['a'], w); c = x['M'].get('centroid')
            if g0 is None or g is None or c0 is None or c is None or x0['M'].get('off_edge') or x['M'].get('off_edge'): continue
            p = g['c'] - g0['c']; d = np.array(c, float) - np.array(c0, float); L = float(np.linalg.norm(p)); thr = 2 * MOVE * hp[x['a']]; n9 += 1; big = max(big, L / thr)
            if L >= thr:
                gain = float(d @ p / (p @ p)); err = float(np.linalg.norm(d - p))
                if gain < GAIN_MIN or err > ERR * L: bad.append((err / L, f"frames {x0['a']} to {x['a']}: planned ({p[0]:+.0f}, {p[1]:+.0f}) px, drawn ({d[0]:+.0f}, {d[1]:+.0f}) px: {gain:.0%} of it"))
            elif float(np.linalg.norm(d - p)) > thr: bad.append((float(np.linalg.norm(d - p)) / thr, f"frames {x0['a']} to {x['a']}: the guide's figure stays within ({p[0]:+.0f}, {p[1]:+.0f}) px and the paint goes ({d[0]:+.0f}, {d[1]:+.0f}) px"))
        if not n9: F.append(rec('SEQ-09', 'NEEDS REVIEW', sid, span, w, E, 'the figure runs off the canvas, or was not measured: its travel is not checked'))
        elif bad: bad.sort(reverse=True); F.append(rec('SEQ-09', 'FAIL', sid, span, w, E, f"{len(bad)} of {n9} comparison(s) fail. Worst: {bad[0][1]}"))
        else: F.append(rec('SEQ-09', 'PASS', sid, span, w, E, f"{n9} comparison(s) agree" + ('' if big >= 1 else '; the guide never travels far enough to prove more than that the figure does not wander')))
    if not F: F.append(rec('SEQ-00', 'FAIL', None, [0, 0], None, 'there are observations to check', 'no cel of the shots asked for is in the observations'))
    return F


if __name__ == '__main__':
    A = sys.argv[1:]; cels = scope = None
    if '--cels' in A: i = A.index('--cels'); cels = A[i + 1]; del A[i:i + 2]
    if '--shots' in A: i = A.index('--shots'); scope = set(A[i + 1].split(',')); del A[i:i + 2]
    if len(A) < 2: sys.exit(__doc__)
    pack = Path(A[0]); M = json.loads((pack / 'guides.json').read_text()); F = check(M, json.loads((pack / 'movement.json').read_text()), json.loads(Path(A[1]).read_text()), cels, scope); v = AA.verdict(F)
    text = f"# The drawings as a sequence ({RULES}): {v}\n{sum(f['verdict'] == 'FAIL' for f in F)} fail, {sum(f['verdict'] == 'NEEDS REVIEW' for f in F)} for a person, {sum(f['verdict'] == 'PASS' for f in F)} pass\n\n" + AA.table(F) + '\n'
    if len(A) > 2: Path(A[2]).write_text(text)
    print(text if len(A) < 3 else '\n'.join(text.split('\n')[:2] + AA.summary(F))); sys.exit(1 if v == 'FAIL' else 0)
