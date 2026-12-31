"""DRESSING. dress.py movement.json camera.json PARTS OUT FPS [FPS ...]
Fits the drawings onto the movement, simulates cloth, hair and leaves once at 240 a second, then samples each frame rate
from that one result and writes a Bloodshot scene file per rate. Nothing here is interpolated between video frames."""
import json, sys, math, numpy as np
from move import key
mv, cm, PARTS, OUT = sys.argv[1:5]; RATES = [int(x) for x in sys.argv[5:]]; M = json.load(open(mv)); C = json.load(open(cm)); F, HZ = M['frames'], M['hz']; N = len(F); AT = json.load(open(PARTS + '/atlas.json')); E = M['events']; rng = np.random.default_rng(3)
V = lambda *a: np.array(a, float)
# ---- where the joints sit in the drawings: start and end point of each part, in the original drawing's pixels
FIT = dict(H=dict(torso=((276, 74), (222, 432)), upper=((612, 112), (606, 395)), grip=((980, 96), (950, 372)), open=((1338, 96), (1313, 368)), thigh=((612, 575), (606, 930)), shin=((965, 672), (970, 948)), shoe=((1368, 800), 95 / .095 * .80), face=((322, 600), .00054), skirt=(498, 1003, .80, (178, 284), (116, 347))),
           P=dict(torso=((300, 96), (245, 440)), upper=((616, 150), (614, 425)), grip=((982, 152), (950, 408)), open=((1322, 150), (1299, 398)), thigh=((610, 590), (604, 915)), shin=((945, 604), (955, 938)), shoe=((1366, 836), 95 / .095 * .82), face=((305, 575), .00066), skirt=(536, 968, .70, (180, 308), (112, 366))))
FACES = dict(H=[(28, 57), (576, 57), (1117, 57), (1661, 57)], P=[(75, 172), (528, 172), (981, 173), (1434, 172)])
FACE_T = dict(H=[(0, 0), (2.25, 1), (4.0, 2), (8.5, 0), (9.0, 3)], P=[(0, 0), (2.0834, 1), (5.0, 2), (7.9167, 1), (8.5, 0), (9.0, 3)])   # expression drawings: change times are on the 12-a-second grid
def pick(sched, t): return [i for a, i in sched if t + 1e-6 >= round(a * 12) / 12][-1]
class Part:
    def __init__(s, w, name, src=None): s.x, s.y, s.w, s.h, s.bx, s.by, s.q = AT[w][name]
    def uv(s, p): p = np.asarray(p, float); return np.stack([(s.x + (p[..., 0] - s.bx) * s.q) / 2, (s.y + (p[..., 1] - s.by) * s.q) / 2], -1)     # in canvas points
    def corners(s): return V((s.bx, s.by), (s.bx + s.w / s.q, s.by), (s.bx, s.by + s.h / s.q), (s.bx + s.w / s.q, s.by + s.h / s.q))
QUAD = [(0, 1, 2), (1, 3, 2)]
def grid(nx, ny): return [t for j in range(ny) for i in range(nx) for a in [j * (nx + 1) + i] for t in ((a, a + 1, a + nx + 1), (a + 1, a + nx + 2, a + nx + 1))]
def place(art, a0, a1, p0, p1, f, scale=None):
    """Drawing points -> world metres, so that a0 lands on p0 and a1 on (or towards) p1. f = -1 mirrors the drawing."""
    m = V(f, -1) if True else 0; a, b = (np.asarray(a1, float) - a0) * m, np.asarray(p1, float) - p0; za, zb = complex(*a), complex(*b); z = zb / za
    if scale: z = z / abs(z) * scale
    d = (np.asarray(art, float) - a0) * m; c = (d[..., 0] + 1j * d[..., 1]) * z; return np.stack([c.real + p0[0], c.imag + p0[1]], -1)
J = {w: {k: np.array([f[w][k] for f in F], float) for k in ('hip', 'neck', 'sh', 'kneeL', 'kneeR', 'ankL', 'ankR', 'elbL', 'elbR', 'handL', 'handR', 'wrR', 'wrL', 'lean', 'head', 'pitchL', 'pitchR', 'face')} for w in 'HP'}
wind = np.array([f['wind'] for f in F]); T = np.arange(N) / HZ; gust = wind * (1 + .28 * np.sin(T * 9.1) + .18 * np.sin(T * 14.7 + 1)); DT = 1 / HZ
up = lambda a: np.stack([-np.sin(a), np.cos(a)], -1)
def chain(root, L, n, drag, stiff, rest, seed, start):
    """A hanging strip of n links pulled by gravity and wind. Returns node positions for every moment."""
    P = np.zeros((N, n + 1, 2)); seg = L / n; p = np.stack([root[0] + V(*start) * seg * k for k in range(n + 1)]); q = p.copy(); ph = np.arange(n + 1) * .75
    for i in range(-HZ, N):
        k = max(i, 0); v = (p - q) / DT; w = np.stack([gust[k] * (.9 + .22 * np.sin(T[k] * 17 - ph * 2 + seed)), gust[k] * (.10 + .30 * np.sin(T[k] * 12.5 - ph * 1.7 + seed))], -1)
        if i < 0: w[:, 0] += 2.75
        a = V(0, -9.8) + drag * (w - v); new = p + v * DT * .999 + a * DT * DT; q = p; p = new; p[0] = root[k]
        p[1:] += (p[0] + rest[k][None] * (np.arange(1, n + 1)[:, None] * seg) - p[1:]) * (stiff * np.linspace(1, .25, n) ** 3)[:, None]
        for j in range(2, n + 1): p[j] += (2 * p[j - 1] - p[j - 2] - p[j]) * .10                    # resists sharp kinks
        for _ in range(12):
            for j in range(n):
                d = p[j + 1] - p[j]; r = math.hypot(*d) or 1e-9; c = d * (1 - seg / r)
                if j == 0: p[1] -= c
                else: p[j] += c * .5; p[j + 1] -= c * .5
        if i >= 0: P[i] = p
    return P
def skirt(w):
    y0, y1, L, top, hem = FIT[w]['skirt']; n = 8; j = J[w]; f = j['face']; tor = -up(j['lean']); down = V(0, -1)
    leg = lambda S, s: np.where(s < .51, 1, 0) * (j['hip'] + (j['knee' + S] - j['hip']) * min(1, s / .51)) + np.where(s < .51, 0, 1) * (j['knee' + S] + (j['ank' + S] - j['knee' + S]) * max(0, (s - .51) / .46))
    a, b = leg('L', L * .8), leg('R', L * .8); mid = (a + b) / 2 - j['hip']; mid /= np.maximum(np.hypot(*mid.T), .25)[:, None]; rest = tor * .35 + down * .55 + mid * .7; rest /= np.hypot(*rest.T)[:, None]
    P = chain(j['hip'], L, n, 2.4, .009, rest, 1.3 if w == 'H' else 4, (.2, -1)); m = np.zeros((N, (n + 1) * 5, 2)); ax = rest * .6 + (P[:, -1] - P[:, 0]) / L * .4; ax /= np.hypot(*ax.T)[:, None]; nf = np.stack([-ax[:, 1] * -1, ax[:, 0] * -1], -1); nf *= (np.sign(nf[:, 0]) * -f)[:, None]
    dn = np.stack([-nf[:, 1], nf[:, 0]], -1); dn *= np.sign(np.sum(dn * ax, 1))[:, None]; art = []
    for k in range(1, n + 1): st = np.sum((P[:, k] - P[:, k - 1]) * dn, 1); P[:, k:] += (dn * np.clip(.35 * L / n - st, 0, None)[:, None])[:, None]   # each row stays below the one above
    for k in range(n + 1):
        u = k / n; s = L * u; m_px = L / (y1 - y0); xl, xr = top[0] - 12 + (hem[0] - top[0]) * min(1, u * 1.15), top[1] + 12 + (hem[1] - top[1]) * min(1, u * 1.15); c0 = (top[0] + top[1]) / 2; wf, wb = (c0 - xl) * m_px, (xr - c0) * m_px
        c = P[:, k]; la, lb = (np.sum((leg(S, min(s, .80)) - c) * nf, 1) for S in 'LR'); sm = lambda *v: np.log(sum(np.exp(np.minimum(x, 1.2) * 26) for x in v)) / 26
        cov = min(1, u * 2.2); fr = sm(np.full(N, wf), cov * (la + .085), cov * (lb + .085)); bk = sm(np.full(N, wb), cov * (-la + .085), cov * (-lb + .085)); fr = np.minimum(fr, wf + .42 * u); bk = np.minimum(bk, wb + .42 * u)
        for i, (o, x) in enumerate(((fr, xl), (fr * .5, (xl + c0) / 2), (fr * 0, c0), (-bk * .5, (xr + c0) / 2), (-bk, xr))): m[:, k * 5 + i] = c + nf * np.asarray(o)[:, None]; art.append((x, y0 + (y1 + 9 - y0) * u))
    k = np.exp(-.5 * (np.arange(-27, 28) / 9) ** 2); k /= k.sum(); r = m - j['hip'][:, None]                # heavy cloth: no snap shorter than about 40 ms
    m = j['hip'][:, None] + np.apply_along_axis(lambda v: np.convolve(np.pad(v, 27, 'edge'), k, 'valid'), 0, r); return m, np.array(art), grid(4, n)
HIDE = np.nan
def figure(w, near2=False):
    """All parts of one person in painter's order: (uv, triangles, world position per moment)."""
    j, fit, f = J[w], FIT[w], J[w]['face']; out = []
    def limb(name, part, p0, p1, show=None):
        g = Part(w, name); c = g.corners(); a0, a1 = map(np.array, fit[part]); z = np.stack([place(c, a0, a1, p0[i], p1[i], f[i]) for i in range(N)])
        if show is not None: z[~show] = HIDE
        out.append((g.uv(c), QUAD, z))
    grip = V(*[g['grip']['at'] for g in F]); hold = T >= E['catch'] - .02; off = T >= E['release'] - .1; held = hold & ~off; o = J['P' if w == 'H' else 'H']; reach = j['handR'].copy(); d = o['wrR'] - j['handR']; d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]; amt = np.array([key(t, [(E['catch'] - .1, 0), (E['catch'] + .05, .095), (E['release'] - .25, .095), (E['release'], 0)]) for t in T]); reach += d * amt[:, None]
    second = (T >= E['grab'] - .02) & (T < E['second_release'] + .1) if w == 'P' else np.zeros(N, bool)
    if near2:                                                # the caught one's free hand, clamped over the rescuer's forearm
        limb('grip', 'grip', j['elbL'], j['handL'], second); return out
    def foot(S, pre):
        g = Part(w, pre + 'shoe'); c = g.corners(); a0, s = fit['shoe']; a = j['ank' + S]; p = j['pitch' + S]; t = np.stack([-np.cos(p) * f, -np.sin(p)], -1); out.append((g.uv(c), QUAD, np.stack([place(c, np.array(a0), np.array(a0) + V(-100, 0), a[i], a[i] + t[i], f[i], 1 / s / 1.0) for i in range(N)])))
    limb('far_open', 'open', j['elbL'], j['handL'], ~second); limb('far_upper', 'upper', j['sh'], j['elbL'])
    for S, pre in (('L', 'far_'), ('R', '')): limb(pre + 'shin', 'shin', j['knee' + S], j['ank' + S]); foot(S, pre); limb(pre + 'thigh', 'thigh', j['hip'], j['knee' + S])
    m, art, tri = skirt(w); g = Part(w, 'skirt'); uv = g.uv(art); out.append((uv, tri, m))
    a0, sc = fit['face']; a0 = np.array(a0, float); u = up(j['head'])
    if w == 'P':
        root = np.stack([place(V(405, 205), a0, a0 + V(-30, -500), j['neck'][i], j['neck'][i] + u[i], f[i], sc) for i in range(N)]); side = np.stack([u[:, 1] * f, -u[:, 0] * f], -1); rest = side * .8 + u * .25 - V(0, .35); rest /= np.hypot(*rest.T)[:, None]; n = 12
        P = chain(root, .66, n, 1.9, .0025, rest, 0, (.7, -.7)); tn = np.gradient(P, axis=1); tn /= np.maximum(np.hypot(tn[..., 0], tn[..., 1]), 1e-6)[..., None]; nn = np.stack([-tn[..., 1], tn[..., 0]], -1); art, z = [], []
        for k in range(n + 1):
            y = 40 + (710 - 40) * k / n; hw = .062 * (1 if k > 1 else .75)
            for q in (-1, 0, 1): art.append((2020 + q * 74, y)); z.append(P[:, k] + nn[:, k] * (hw * q * -f)[:, None] * -1)
        g = Part(w, 'hair'); out.append((g.uv(np.array(art)), grid(2, n), np.stack(z, 1)))
    faces = np.array([pick(FACE_T[w], t) for t in T])
    for i in range(4):
        g = Part(w, f'face{i}'); c = g.corners(); dx = V(*FACES[w][i]) - V(*FACES[w][0]); z = np.stack([place(c - dx, a0, a0 + V(-30, -500), j['neck'][k], j['neck'][k] + u[k], f[k], sc) for k in range(N)]); z[faces != i] = HIDE; out.append((g.uv(c), QUAD, z))
    limb('torso', 'torso', j['neck'], j['hip'])
    limb('grip', 'grip', j['elbR'], reach, held); limb('open', 'open', j['elbR'], reach, ~held); limb('upper', 'upper', j['sh'], j['elbR']); return out
def join(parts, flip=False):
    uv, tri, z, n = [], [], [], 0
    for a, t, p in parts: uv.append(a); tri += [(x + n, y + n, q + n) for x, y, q in t]; z.append(p); n += len(a)
    uv = np.concatenate(uv); 
    if flip: uv = uv * V(-1, 1) + V(960, 0); tri = [(a, c, b) for a, b, c in tri]
    return uv, np.array(tri), np.concatenate(z, 1)
FH, FP, FP2 = figure('H'), figure('P'), figure('P', True); BODY = {}
for n, parts, flip in (('H', FH, False), ('PL', FP, False), ('PR', FP, True), ('P2', FP2, True)): BODY[n] = [f'{n}{i}' for i in range(len(parts))]; BODY.update({f'{n}{i}': join([q], flip) for i, q in enumerate(parts)})   # one layer per part, so overlaps blend
# ---- leaves, water, dust, contact shadows: small quads from the effects drawing
cell = lambda i: V((i % 8 * 120 + 1, i // 8 * 120 + 1), (i % 8 * 120 + 119, i // 8 * 120 + 1), (i % 8 * 120 + 1, i // 8 * 120 + 119), (i % 8 * 120 + 119, i // 8 * 120 + 119))
def quad(c, w, h, a): x, y = np.cos(a), np.sin(a); d = V((-1, 1), (1, 1), (-1, -1), (1, -1)); X, Y = d[:, 0][None] * np.reshape(w, (-1, 1)), d[:, 1][None] * np.reshape(h, (-1, 1)); x, y = np.reshape(x, (-1, 1)), np.reshape(y, (-1, 1)); return np.stack([X * x - Y * y, X * y + Y * x], -1) + c[:, None]
focus = np.where(T < 2, 7.7 - 2.75 * T, 7.7 - 5.5 + 0 * T); focus = np.where(T >= 2, .8, focus)
def leaf(front):
    x, y, sp, spin, big = rng.uniform(-4.5, 4.5) + 7.7, rng.uniform(.1, 3.2), rng.uniform(.55, .95), rng.uniform(2, 6), rng.uniform(.045, .075) * (1.7 if front else 1); a = rng.uniform(0, 6); th = rng.uniform(0, 1); ph = rng.uniform(0, 6); P = np.zeros((N, 2)); A = np.zeros(N); Sq = np.zeros(N); vx = 0
    for i in range(N):
        g = gust[i]; land = y <= .03 and 0 < x < 16 and not front; vx += ((g * sp if not land or g > 5 else 0) - vx) * DT * 5; y += ((-.75 + .28 * g * math.sin(T[i] * 3.1 + ph) * .6 + (.35 if g > 5 else 0)) * DT) if not (land and g < 5) else 0; x += vx * DT
        if 0 < x < 16 and not front: y = max(y, .025)
        if y < -1.6: y += 4.6
        if y > 3.6: y -= 4.4
        w = focus[i]
        if x > w + 4.6: x -= 9.2; y = .2 + (y * 7.3 + ph) % 2.8
        if x < w - 4.6: x += 9.2
        a += (spin * min(1, abs(vx) / 3)) * DT; P[i] = x, y; A[i] = a; Sq[i] = .28 + .72 * abs(math.cos(a * 1.7 + ph)) if vx > .3 else .5
    den = np.array([key(t, [(.55, .10), (.95, 1), (7, .85), (9.5, .7)]) for t in T]); z = quad(P, big * Sq, np.full(N, big), A); z[den < th] = HIDE; return cell(int(rng.integers(0, 6))), QUAD, z
def puffs(t0, life, x, y, n, vx, vy, size, cells, grav, splash=False):
    R = []
    for _ in range(n):
        u, v, s, c, l = rng.uniform(*vx), rng.uniform(*vy), size * rng.uniform(.6, 1.2), int(rng.choice(cells)), life * rng.uniform(.7, 1.1); st = t0 + rng.uniform(0, .12); d = np.clip(T - st, 0, None); px = x + rng.uniform(-.1, .1) + u * (1 - np.exp(-d * 3)) / 3 if not splash else x + rng.uniform(-.05, .05) + u * d; py = y + v * d - grav * d * d / 2; q = d / l; r = s * (np.minimum(1, .35 + q * 3) * np.sqrt(np.clip(1 - q, 0, 1))) if not splash else s * np.clip(1.15 - q, 0, 1); an = np.arctan2(v - grav * d, u) + math.pi / 2 if splash else rng.uniform(0, 6) + d
        z = quad(np.stack([px, py], -1), r * (.45 if splash else 1), r, an); z[(T < st) | (q >= .98)] = HIDE; R.append((cell(c), QUAD, z))
    return R
def shadow(w, S):
    a = J[w]['ank' + S]; h = np.clip(a[:, 1] - .095, 0, 1); k = np.clip(1 - h * 1.6, .25, 1); z = quad(np.stack([a[:, 0] - .05 * J[w]['face'], np.full(N, -.035)], -1), .24 * k, .05 * k, np.zeros(N)); z[(a[:, 0] < .08) | (a[:, 1] < 0)] = HIDE; return cell(16), QUAD, z
def streak():
    y, st, sp, ln = rng.uniform(.2, 2.6), rng.uniform(.75, 2.0), rng.uniform(7, 11), rng.uniform(.5, 1.1); d = T - st; x = 7.7 - 2.75 * T - 3.4 + sp * d; z = quad(np.stack([x, y + .05 * np.sin(d * 8)], -1), np.full(N, ln), np.full(N, .10), .05 * np.sin(d * 6)); z[(d < 0) | (d > .7) | (T > 2)] = HIDE; return cell(17), QUAD, z
SHADE, BACK = join([shadow(w, S) for w in 'PH' for S in 'LR']), join([leaf(False) for _ in range(52)])
foot = lambda w, S, t: J[w]['ank' + S][int(t * HZ)][0]
DUST, FRONT = join(puffs(2.06, .55, .45, .03, 26, (-3.2, 1.2), (.8, 3.4), .05, [10, 11, 12], 9.8, True) + puffs(2.2, .5, .2, .03, 14, (-2.6, .6), (.5, 2.2), .04, [10, 12], 9.8, True) + puffs(2.78, .7, 1.25, .05, 9, (-2.6, -.3), (.1, .7), .13, [8, 9], .3) + puffs(3.1, .5, 1.75, .04, 5, (-1.5, .3), (.1, .5), .09, [8, 9], .3) + puffs(4.42, .55, .32, .04, 7, (-1.6, .8), (.1, .6), .10, [8, 9], .3) + puffs(4.68, .6, 1.3, .04, 5, (-1, .8), (.1, .4), .08, [8, 9], .3) + puffs(8.02, .5, .3, .04, 5, (-1, .8), (.1, .5), .08, [8, 9], .3) + [streak() for _ in range(14)]), join([leaf(True) for _ in range(9)])
# ---- key drawings, bent as whole sheets
def sheet(nx, ny): g = np.array([(x / nx * 960, y / ny * 540) for y in range(ny + 1) for x in range(nx + 1)], float); return g, np.array(grid(nx, ny))
GN, TN = sheet(24, 14); GE, TE = sheet(20, 10); bell = lambda x, a, b: np.clip(1 - ((x - a) / b) ** 2, 0, 1)
def front_art(t):
    u = (t - 3.08) / .42; e = 1 - (1 - min(1, u * 1.5)) ** 3; g = float(np.interp(t, T, gust)); x, y = GN[:, 0], GN[:, 1]; hair = bell(x, 445, 190) * np.clip((150 - y) / 150, 0, 1); tail = np.clip((x - 740) / 220, 0, 1) * bell(y, 330, 190); arm = np.clip((330 - x) / 330, 0, 1) ** 1.3 * np.clip((y - 200) / 120, 0, 1)
    dx = hair * g * 1.5 * (1 + .5 * math.sin(t * 21)) + tail * 5 * np.sin(t * 24 - x / 45) - arm * 34 * e * (1 - np.clip(-(x - 60) / 60, 0, 1) * 0) + arm * 20; dy = hair * 3.5 * np.sin(t * 26 - x / 40) + tail * 9 * np.sin(t * 22 - x / 38) - arm * 12 * e
    z = 1.05 + .10 * e; return np.stack([(x + dx - 430) * z + 445 - 14 * u, (y + dy - 200) * z + 214 + 3 * math.sin(t * 60) * math.exp(-u * 5)], -1)
def grip_art(t, extra=0):
    d = t - E['grab']; k = math.exp(-d * 11) * math.sin(d * 75) * 9 if d > 0 else 0; q = 5 + (4 if d > 0 else 0); tr = (q * .30 * math.sin(t * 47) + q * .22 * math.sin(t * 71 + 1), q * .32 * math.sin(t * 53 + 2)); x, y = GE[:, 0], GE[:, 1]; pull = 10 * math.sin(max(0, t - 5.6) * 1.5); st = (x - 400) / 560
    z = 1.10 + .035 * (t - 5.6) + (.045 * math.exp(-d * 7) if d > 0 else 0); w = np.clip(np.abs(x - 430) / 430, 0, 1); return np.stack([(x - 440 + st * pull) * z + 470 + tr[0] * (1 - w), (y - 262) * z + 268 + k + tr[1] * (1 - w) + w * 2.5 * np.sin(t * 9 + x / 60)], -1)
def free_art(t):
    u = min(1, max(0, (t - 5.60) / (E['grab'] - 5.60))); e = u * u * (3 - 2 * u); ox, oy = -520 * (1 - e) - 34 * e, -330 * (1 - e) - 178 * e - 46 * math.sin(math.pi * e); z = 1.10 + .035 * (t - 5.6); return np.stack([(GE[:, 0] + ox - 440) * z + 470, (GE[:, 1] + oy - 262) * z + 268 + 26 * (1 - e)], -1)
# ---- scene file
IMG = ['sky', 'sky-dark', 'mist', 'glow', 'vignette', 'deck-edge0', 'deck-edge1', 'deck-run0', 'deck-run1', 'H-atlas', 'P-atlas', 'P-atlas-flip', 'fx', 'front', 'grip-open', 'grip-two', 'free-arm']; SL = {n: i + 1 for i, n in enumerate(IMG)}
WARP = {k: v[:2] for k, v in BODY.items() if isinstance(v, tuple)} | dict(SHADE=SHADE[:2], DUST=DUST[:2], BACK=(BACK[0], BACK[1]), FRONT=(FRONT[0], FRONT[1]), N=(GN, TN), E=(GE, TE)); WI = {n: i for i, n in enumerate(WARP)}; fixed = [0]
def fix(name, p):
    """Hidden parts go to a tiny spot off screen; any triangle that would fold is eased back, never drawn inside out."""
    uv, tri = WARP[name]; bad = np.isnan(p[:, 0]); p = p.copy(); p[bad] = V(-3000, -3000) + uv[bad] * .02
    for _ in range(60):
        p = np.round(p, 2)
        a, b, c = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]; ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); w = np.where(ar <= .03)[0]
        if not len(w): return p
        fixed[0] += 1; A, B, D = uv[tri[w, 0]], uv[tri[w, 1]], uv[tri[w, 2]]
        for q, (ua, ub, uc) in zip(w, zip(A, B, D)):
            i = tri[q]; P0 = p[i]; U = np.stack([ua, ub, uc]); u0, m0 = U.mean(0), P0.mean(0); z = np.sum((P0 - m0) @ V(1, 1j) * np.conj((U - u0) @ V(1, 1j))) if False else None
            X, Y = (U - u0)[:, 0] + 1j * (U - u0)[:, 1], (P0 - m0)[:, 0] + 1j * (P0 - m0)[:, 1]; k = np.sum(Y * np.conj(X)) / np.sum(abs(X) ** 2); k = k if abs(k) > .05 else .05 * (k / abs(k) if abs(k) > 1e-9 else 1); g = X * k; p[i] = P0 * .5 + .5 * np.stack([g.real + m0[0], g.imag + m0[1]], -1)
    raise SystemExit(f'fold not repaired: {name}')
def frame(i):
    t = i / HZ; c = C['cam'][min(i, N - 1)]; shot = next(s[0] for s in C['shots'] if s[1] <= t + 1e-9 < s[2] or s[2] == 10 and t >= s[1]); o, X = V(*c['o']), V(*c['x']); ex = X - o; ey = V(ex[1], -ex[0]); scr = lambda p: o + p[..., :1] * ex + p[..., 1:] * ey; rot = math.degrees(math.atan2(ex[1], ex[0])); s = math.hypot(*ex); cmd = []
    img = lambda n, w, h, tx, ty, sc, r=0, op=1, bl=0: cmd.extend([1, SL[n], w, h, tx, ty, sc, r, op, bl]); warp = lambda n, im, p, bl=0: cmd.extend([2, SL[im], WI[n], 1, bl, *fix(n, p).ravel()])
    if shot in 'NE':
        cc = (.9, 1.0, 230) if shot == 'N' else (.5, 1.2, 260); scr = lambda p: np.stack([480 + (p[..., 0] - cc[0]) * cc[2], 270 - (p[..., 1] - cc[1]) * cc[2]], -1)
        img('sky' if shot == 'N' else 'sky-dark', 960, 540, -120 - 60 * (t - (3 if shot == 'N' else 5.6)), -120, 1.42, 0, 1, 7 if shot == 'N' else 0); img('mist', 960, 540, -170 - 12 * t, -60, 1.45, 0, .7, 6); warp('BACK', 'fx', scr(BACK[2][i]), 2)
        if shot == 'N': warp('N', 'front', front_art(t))
        elif t < E['grab']: warp('E', 'grip-open', grip_art(t)); warp('E', 'free-arm', free_art(t))
        else: warp('E', 'grip-two', grip_art(t))
        warp('FRONT', 'fx', scr(FRONT[2][i]), 3)
    else:
        fo, fx = V(*c['far']), V(*c['farx']); e = (fx - fo) / 10; q = math.hypot(*e); n = V(e[1], -e[0]); far = lambda x, y: fo + x * e + (y - 8) * n; blur = max(0, (s - 210) / 60); p = far(3.8 - 24.5, 1.5 + .42 * 27.6); img('sky', 960, 540, *p, 49 * q / 960, rot, 1, min(4, blur)); p = far(3.8 - 27, 4); img('mist', 960, 540, p[0] - 9 * t, p[1], 1.55, rot, .85, 3); img('glow', 960, 540, *(far(3.8 - 24.5, 1.5 + .42 * 27.6)), 49 * q / 960, rot)
        def deck(name, px, wide, mpp, x0, row): k = scr(V(x0 + px * mpp, row * mpp)); img(name, 960, 540, *k, wide * mpp * s / 960, rot, 1, min(1.2, blur * .3))
        a, b = .0046, .0051; x7 = (2172 - 640) * a - .375
        if shot == 'A': deck('deck-run0', 0, 882, b, x7, 314); deck('deck-run1', 876, 876, b, x7, 314)
        deck('deck-edge0', 0, 1092, a, -640 * a, 355); deck('deck-edge1', 1086, 1086, a, -640 * a, 355)
        warp('SHADE', 'fx', scr(SHADE[2][i])); warp('BACK', 'fx', scr(BACK[2][i])); left = F[i]['P']['face'] == 1
        for body, im in ((('PL', 'P-atlas') if left else ('PR', 'P-atlas-flip')), ('H', 'H-atlas'), ('P2', 'P-atlas-flip')):
            for k in BODY[body]:
                p = BODY[k][2][i]
                if not np.isnan(p[0, 0]): warp(k, im, scr(p))
        warp('DUST', 'fx', scr(DUST[2][i])); warp('FRONT', 'fx', scr(FRONT[2][i]))
    img('vignette', 960, 540, 0, 0, 1); return cmd
fmt = lambda v: str(int(v)) if float(v).is_integer() else f'{v:.3f}'.rstrip('0').rstrip('.')
for fps in RATES:
    n = fps * 10; L = [f'hybrid2 {n} {fps} {len(IMG)} {len(WARP)}'] + [f'{PARTS}/{k}.png' for k in IMG]
    for uv, tri in WARP.values(): L.append(' '.join([str(len(uv)), str(len(tri))] + [f'{v:.3f}' for v in uv.ravel()] + [str(v) for v in tri.ravel()]))
    L += [' '.join(map(fmt, frame(k * HZ // fps))) for k in range(n)]; open(f'{OUT}/scene-{fps}.txt', 'w').write('\n'.join(L)); print(fps, 'frames', n, 'MB', round(sum(map(len, L)) / 1e6, 1), 'fold repairs so far', fixed[0])
