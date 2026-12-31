"""THE LAST STEP: choreography. One continuous movement, baked at 240 samples a second.
240 is a multiple of 24, 48 and 60, so every version picks real samples of the same motion and none is repeated or invented.

Metres, x to the right, y up, the bridge deck at y = 0 for x > 0, broken off at x = 0. Everybody runs to the left.
P is the one who slips, H the companion. Limbs are two-bone reaches to feet and hands placed in the world.
"""
import math, json, sys
HZ, END = 240, 10.0
DIM = dict(H=dict(up=.28, fo=.19, palm=.07, th=.51, sh=.46, sole=.095, hipneck=.455, hipsh=.36, head=.17), P=dict(up=.29, fo=.18, palm=.07, th=.51, sh=.43, sole=.095, hipneck=.44, hipsh=.35, head=.17))
D2 = math.pi / 180
def key(t, K):
    """Smooth value through (time, value) keys: monotone cubic, flat at both ends, no overshoot of its own."""
    if t <= K[0][0]: return K[0][1]
    if t >= K[-1][0]: return K[-1][1]
    n = len(K); i = next(i for i in range(n - 1) if t <= K[i + 1][0]); d = [(K[j + 1][1] - K[j][1]) / (K[j + 1][0] - K[j][0]) for j in range(n - 1)]
    def m(j):
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0.0
        return 2 * d[j - 1] * d[j] / (d[j - 1] + d[j])
    h = K[i + 1][0] - K[i][0]; u = (t - K[i][0]) / h; a, b = K[i][1], K[i + 1][1]
    return a * (1 + 2 * u) * (1 - u) ** 2 + m(i) * h * u * (1 - u) ** 2 + b * u * u * (3 - 2 * u) + m(i + 1) * h * u * u * (u - 1)
ease = lambda u: u * u * (3 - 2 * u)
def feet(t, S):
    """S: plants (t_down, t_up, x_down, x_up, y, pitch). Between plants the foot swings in an arc and never touches the ground."""
    for k, (a, b, x0, x1, y, p) in enumerate(S):
        if t < a:
            _, a0, _, xp, yp, pp = S[k - 1]; u = (t - a0) / (a - a0); lift = min(.34, .10 + .22 * abs(x0 - xp)); s = math.sin(math.pi * u)
            return xp + (x0 - xp) * ease(u), yp + (y - yp) * ease(u) + lift * s ** 1.2 * (1.25 - .5 * u), pp + (p - pp) * u - 48 * D2 * math.sin(math.pi * min(1, u * 1.35)) * min(1, abs(x0 - xp) / 1.2), False
        if t <= b: u = (t - a) / max(b - a, 1e-6); return x0 + (x1 - x0) * (1 - (1 - u) ** 2), y, p, True
    return S[-1][3], S[-1][4], S[-1][5], True
def gait(x0, v, T, ph, t1, reach=.40):
    """Steps of a run: each foot lands ahead of the hips and stays where it lands."""
    L = {'L': [], 'R': []}; k = -2
    while True:
        t = ph + k * T / 2; 
        if t > t1: return L
        L['LR'[k % 2]].append((t, t + T * .36, x0 - v * t - reach, x0 - v * t - reach, 0, 0)); k += 1
V, T, X0H = 2.75, .66, 9.40
GP, GH = gait(6.55, V, T, .06, 2.0), gait(X0H, V, T, .21, 2.45)
#            down  up    x_down x_up  y   pitch
FEET = dict(
 P=dict(L=GP['L'][:-1] + [(2.04, 2.62, .56, -.02, 0, 6 * D2), (2.95, 3.96, .07, .07, 0, 0), (4.34, 4.35, -.62, -.62, -.30, 25 * D2), (5.2, 5.3, -.42, -.42, -.42, 10 * D2), (6.3, 7.45, -.30, -.30, -.36, -8 * D2), (8.0, 8.42, .34, .34, 0, 0), (8.70, 11, .80, .80, 0, 0)],
        R=GP['R'] + [(2.42, 2.60, .55, .42, 0, 0), (2.90, 3.30, .33, .33, 0, 0), (3.52, 8.10, .06, .06, 0, 0), (8.38, 11, .54, .54, 0, 0)]),
 H=dict(L=GH['L'] + [(2.76, 3.98, 1.36, 1.14, 0, 0), (4.40, 7.42, .36, .22, 0, 0), (7.76, 11, 1.02, 1.02, 0, 0)],
        R=GH['R'] + [(3.08, 4.22, 1.86, 1.80, 0, 0), (4.52, 7.90, 1.36, 1.26, 0, 0), (8.16, 11, 1.74, 1.74, 0, 0)]))
for A in FEET.values():
    for n in 'LR':
        S = sorted(A[n]); keep = [S[0]]
        for s in S[1:]:
            if s[0] > keep[-1][1] + .08: keep.append(s)
        A[n] = keep
FALL = [(2.9, 2), (3.3, 7), (3.7, 14), (4.0, 21), (4.3, 30), (4.62, 38), (4.88, 43.5), (5.12, 40.5), (5.45, 42), (6.9, 41), (7.2, 43.5), (7.55, 35), (7.95, 16), (8.35, -5), (8.75, -2), (9.2, 0)]
CATCH, GRAB, LETGO2, LETGO = 4.62, 5.92, 8.30, 8.85
def wind(t): return key(t, [(0, .8), (.55, 1.2), (.85, 9), (1.25, 11), (1.9, 7.5), (3.2, 6), (5, 6.5), (7, 5.5), (8.2, 3), (9.2, 1), (10, .7)])
def tremble(t, s): return key(t, [(4.9, 0), (5.3, 1), (7.0, 1), (7.4, 0)]) * (math.sin(t * 21 + s) + .6 * math.sin(t * 33.7 + 2 * s)) * .004
def two(a, b, l1, l2, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1e-6; D = min(max(d, abs(l1 - l2) + 1e-4), (l1 + l2) * .9995); ux, uy = dx / d, dy / d; x = (D * D + l1 * l1 - l2 * l2) / (2 * D); y = math.sqrt(max(0, l1 * l1 - x * x)) * bend
    return (a[0] + ux * x - uy * y, a[1] + uy * x + ux * y), (a[0] + ux * D, a[1] + uy * D), d - D
def body(w, t):
    """hips, torso lean (degrees, + leans left), head turn, facing (1 = left)."""
    ph = 2 * math.pi * (t - (.06 if w == 'P' else .21)) / (T / 2)
    if w == 'P':
        run = key(t, [(1.95, 1), (2.15, 0)]); x = key(t, [(2.0, 0), (2.04, 0)]) + 6.55 - V * min(t, 2.04)
        bob = .035 * math.cos(ph - .9) * run
        slip = [6.55 - V * t if t < 2.04 else .94 - key(t, [(2.0, -.11), (2.04, 0), (2.3, .40), (2.6, .62), (3.0, .72), (3.4, .78)]), key(t, [(0, .99), (2.05, .98), (2.32, .72), (2.5, .69), (2.95, .90), (3.4, .97)]) + bob]
        leanslip = key(t, [(0, 11), (2.02, 11), (2.22, -20), (2.5, -26), (2.85, 0), (3.4, 6)])
        if t < 2.8: return slip, leanslip, 0, 1
        th = key(t, FALL) * D2; f = feet(t, FEET['P']['R']) if t > 3.52 else (.10, 0, 0, True); L = key(t, [(2.75, .86), (3.4, .95), (4.3, .965), (4.7, .90), (4.95, .95), (6.9, .93), (7.6, .90), (8.0, .96), (8.4, .90), (8.9, .965)])
        px = key(t, [(2.75, .22), (3.4, .13), (3.9, .06), (7.98, .06), (8.35, .52), (8.7, .69), (9.3, .67)]); hip = [px - L * math.sin(th) + tremble(t, 1), .095 + L * math.cos(th) + tremble(t, 2)]
        q = key(t, [(2.8, 0), (3.35, 1)]); hip = [slip[0] + (hip[0] - slip[0]) * q, slip[1] + (hip[1] - slip[1]) * q]
        return hip, leanslip * (1 - q) + q * (th / D2) + q * key(t, [(3.0, -6), (3.6, 4), (4.2, 8), (4.62, -6), (4.9, -22), (6.9, -20), (7.3, -26), (7.9, -20), (8.4, -14), (8.9, 3), (9.5, 0)]), key(t, [(3, 0), (4.5, -10), (6, -6), (8.8, 5), (9.4, 0)]), -1
    bob = .035 * math.cos(ph - .9) * key(t, [(2.55, 1), (2.8, 0)])
    x = X0H - V * t if t < 2.7 else key(t, [(2.6, X0H - V * 2.6), (2.7, X0H - V * 2.7), (2.86, 1.62), (3.05, 1.46), (3.3, 1.42), (3.7, 1.46), (4.02, 1.40), (4.35, .98), (4.62, .78), (4.9, .70), (5.2, .76), (6.9, .77), (7.2, .72), (7.6, 1.08), (8.0, 1.44), (8.4, 1.46), (9.0, 1.40)])
    y = key(t, [(0, .99), (2.65, .97), (3.0, .82), (3.6, .84), (4.02, .80), (4.4, .72), (4.62, .68), (4.9, .62), (5.3, .66), (6.9, .65), (7.2, .60), (7.8, .80), (8.2, .90), (8.8, .98)])
    lean = key(t, [(0, 12), (2.6, 11), (2.95, -15), (3.3, -6), (3.7, 10), (4.0, 16), (4.4, 46), (4.62, 54), (4.9, 57), (5.3, 46), (6.9, 44), (7.2, 50), (7.7, 6), (8.1, -14), (8.6, -3), (9.2, 3)])
    return [x + tremble(t, 4), y + bob + tremble(t, 5)], lean, key(t, [(0, 0), (4.2, 0), (4.7, -26), (6.9, -22), (7.8, 0), (8.6, 6), (9.4, 2)]), 1
def swing(w, t, side):
    """Free hand, relative to the shoulder, in the body's own forward direction."""
    p = 2 * math.pi * (t - (.06 if w == 'P' else .21)) / T + (0 if side == 'R' else math.pi); return .06 + .27 * math.sin(p - .5), -.27 + .07 * math.sin(p + .6)
def frame(t, fixed=None):
    out = {}
    B = {w: body(w, t) for w in 'HP'}
    def upper(w):
        hip, lean, hd, f = B[w]; a = lean * D2; d = DIM[w]; u = (-math.sin(a), math.cos(a)); h = a + hd * D2 * (1 if f == 1 else -1); br = .006 * math.sin(t * 2 * math.pi * (1.15 if t > 8 else .6)) * key(t, [(7.5, .4), (8.6, 2.2), (10, 1.2)])
        return dict(hip=hip, neck=(hip[0] + u[0] * (d['hipneck'] + br), hip[1] + u[1] * (d['hipneck'] + br)), sh=(hip[0] + u[0] * (d['hipsh'] + br), hip[1] + u[1] * (d['hipsh'] + br)), lean=a, head=h, face=f)
    # hips never further from a planted foot than the leg is long
    for w in 'HP':
        d = DIM[w]; R = (d['th'] + d['sh']) * .992
        for _ in range(0 if fixed else 4):
            for n in 'LR':
                x, y, p, on = feet(t, FEET[w][n])
                if on:
                    dx, dy = B[w][0][0] - x, B[w][0][1] - (y + d['sole']); q = math.hypot(dx, dy)
                    if q > R and y > -.2: B[w][0][0] = x + dx * R / q; B[w][0][1] = y + d['sole'] + dy * R / q
    U = {w: upper(w) for w in 'HP'}; hold = key(t, [(4.40, 0), (CATCH, 1), (LETGO - .15, 1), (LETGO + .35, 0)])
    pull = key(t, [(4.25, 0), (4.66, 1), (LETGO - .2, 1), (LETGO, 0)])
    if fixed: 
        for w in 'HP': B[w][0][:] = fixed[w]
        U = {w: upper(w) for w in 'HP'}
    elif pull > 0:                                            # arms taut between them: both give way, the rescuer most
        for _ in range(12):
            a, b = U['H']['sh'], U['P']['sh']; q = math.dist(a, b); far = max(0, q - .97) * pull
            for k in (0, 1): B['H'][0][k] -= far * .7 * (a[k] - b[k]) / q * (1 if k == 0 else .3); B['P'][0][k] += far * .3 * (a[k] - b[k]) / q
            U = {w: upper(w) for w in 'HP'}
    a, b = U['H']['sh'], U['P']['sh']; q = math.dist(a, b); s = .53 if q > .9 else .5; sag = min(.0, -math.sqrt(max(0, .5 ** 2 - (q / 2) ** 2)) * .35); grip = (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s + sag)
    for w in 'HP':
        d, u = DIM[w], U[w]; f = u['face']; J = dict(hip=tuple(u['hip']), neck=u['neck'], sh=u['sh'], lean=u['lean'], head=u['head'], face=f); miss = 0
        for n in 'LR':
            x, y, p, on = feet(t, FEET[w][n]); k, an, m = two(u['hip'], (x, y + d['sole']), d['th'], d['sh'], -f); miss = max(miss, m if on else 0); J['knee' + n], J['ank' + n], J['pitch' + n], J['on' + n] = k, an, p, on
            sx, sy = swing(w, t, n); g = (u['sh'][0] - f * sx, u['sh'][1] + sy)
            still = key(t, [(1.9, 0), (2.2, 1)]) if w == 'P' else key(t, [(2.6, 0), (2.95, 1)]); rest = (u['sh'][0] - f * (.05 if n == 'R' else .10), u['sh'][1] - .43)
            if w == 'P':
                c = 9 * t + (0 if n == 'R' else 2.4); flail = (u['sh'][0] + .36 * math.cos(c), u['sh'][1] + .12 + .30 * math.sin(c)); fl = key(t, [(2.0, 0), (2.2, 1), (4.1, 1), (4.45, .0)]) ; r2 = (u['sh'][0] + .36, u['sh'][1] + .16) if t < 5.2 else (u['sh'][0] + .02, u['sh'][1] - .42)
                late = key(t, [(8.4, 0), (8.9, 1)]); r2 = (r2[0] + (rest[0] - r2[0]) * late, r2[1] + (rest[1] - r2[1]) * late) if t > 5.2 else r2; r2 = (key(t, [(5.0, u['sh'][0] + .30), (5.5, u['sh'][0] + .02)]), key(t, [(5.0, u['sh'][1] + .16), (5.5, u['sh'][1] - .42)])) if 4.3 < t < 5.6 and n == 'L' else r2
                still_pos = (flail[0] * fl + r2[0] * (1 - fl), flail[1] * fl + r2[1] * (1 - fl))
            else:
                o = key(t, [(3.0, 1), (3.5, .35), (4.05, .25), (4.5, 1), (7.2, 1), (8.2, .3), (9, 0)]); back = (u['sh'][0] + .34 * o, u['sh'][1] - .43 + .33 * o); ready = key(t, [(3.2, 0), (3.6, .55), (4.1, .3), (4.5, 1), (8.75, 1), (9.0, 0)]); pat = key(t, [(8.95, 0), (9.45, 1)])
                still_pos = back if n == 'L' else (rest[0] + (grip[0] - rest[0]) * ready, rest[1] + (grip[1] - rest[1]) * ready)
                if n == 'R' and pat > 0: q2 = (U['P']['sh'][0] + .05, U['P']['sh'][1] + .03 - .02 * math.sin(max(0, t - 9.45) * 11) * math.exp(-max(0, t - 9.45) * 5)); still_pos = tuple(a + (b - a) * pat for a, b in zip(still_pos, q2))
            g = (g[0] + (still_pos[0] - g[0]) * still, g[1] + (still_pos[1] - g[1]) * still)
            if n == 'R': gx = (grip[0], grip[1]); g = (g[0] + (gx[0] - g[0]) * hold, g[1] + (gx[1] - g[1]) * hold)
            J['_g' + n] = g
        out[w] = J; J['miss'] = miss
    def arm(w, n, g):                                          # hand point -> elbow and wrist; elbows hang down
        d, J = DIM[w], out[w]; e, h, m = two(J['sh'], g, d['up'], d['fo'] + d['palm'], J['face']); r = d['fo'] / (d['fo'] + d['palm']); J['elb' + n], J['hand' + n] = e, h; J['wr' + n] = (e[0] + (h[0] - e[0]) * r, e[1] + (h[1] - e[1]) * r); return m
    mh = arm('H', 'R', out['H'].pop('_gR')); mp = arm('P', 'R', out['P'].pop('_gR')); arm('H', 'L', out['H'].pop('_gL'))
    g2 = out['P'].pop('_gL'); k = key(t, [(5.45, 0), (GRAB, 1), (LETGO2, 1), (8.75, 0)]); w = out['H']['wrR']; e = out['H']['elbR']; h = out['H']['handR']; fa = (h[0] + (w[0] - h[0]) * .4, h[1] + (w[1] - h[1]) * .4); mf = arm('P', 'L', (g2[0] + (fa[0] - g2[0]) * k, g2[1] + (fa[1] - g2[1]) * k))
    out['grip'] = dict(at=grip, hold=hold, gap=round(math.dist(out['H']['handR'], out['P']['handR']), 4), second=k, gap2=round(math.dist(out['P']['handL'], fa), 4)); out['wind'] = wind(t); out['t'] = round(t, 6); return out
def bake():
    n = int(HZ * END) + 1; A = [frame(i / HZ) for i in range(n)]; R = 14; W = [math.exp(-.5 * (k / 6) ** 2) for k in range(-R, R + 1)]; F = []
    for i in range(n):
        fx = {}
        for w in 'HP':
            c = [0, 0]; tot = 0
            for k, g in zip(range(-R, R + 1), W):
                q = A[i + k][w]['hip'] if 0 <= i + k < n else [A[i][w]['hip'][z] + (0 if w else 0) for z in (0, 1)]
                if not 0 <= i + k < n: continue
                m = i - k
                if not 0 <= m < n: continue
                c[0] += g * q[0]; c[1] += g * q[1]; tot += g
            fx[w] = [c[0] / tot, c[1] / tot]
        F.append(frame(i / HZ, fx))
    return dict(hz=HZ, seconds=END, dim=DIM, feet=FEET, events=dict(catch=CATCH, grab=GRAB, second_release=LETGO2, release=LETGO), frames=F)
if __name__ == '__main__': json.dump(bake(), open(sys.argv[1], 'w'))
