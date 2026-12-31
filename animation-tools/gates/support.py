"""SUPPORT GATE for motion-3 movement (FOUNDATION.md). support.py MOTION.json
Ground is a set of finite convex surfaces with edges, fixed to objects that may move. There is no endless floor: past an edge there is nothing.
What touches is measured from the patches of the body (sole, toes, palm, ...) against the surface polygon: signed height, and the area that
really lies on it. The plan's contacts are claims. All of it runs on every native sample.

SUP-01 surfaces        planar, convex, with area, on an object with a transform
SUP-02 nothing sinks   no joint or patch goes through a surface                                                       (MOV-01)
SUP-03 claims          a claimed contact is measured in every sample of its hold
SUP-04 unclaimed       nothing rests on a surface without a claim
SUP-05 planted         a planted patch stays where it LANDED, measured on the object it stands on                     (BLK-05)
SUP-06 slides          a slide says why, and slows down or is driven by the body                                      (BLK-05)
SUP-07 held up or falling   with nothing measured under it a body falls at 9.8 m/s2; a claimed hold that is not measured holds nobody (FRC-04)
SUP-08 balance         the contacts can give the forces this movement needs  (kernel: world/contact_wrench.py)
SUP-09 friction        the ground is not asked for more grip than it has                                              (AMAX)
SUP-10 stopping        no stop is shorter than v2 / 2a                                                                (BLK-01)
SUP-11 load            a stated load on a contact fits the weight the movement puts on it

REUSED. Segment masses and centres: world/anatomical_segment_model_v1.json through world/articulated_dynamics.py (midpoints of its ranges, an
adult-like body). Forces on contact patches: world/contact_wrench.py. support_continuity.py (24 fps, ankle and rectangle) and
translational_braking.py (needs a typed wind field, no patches) do not answer these questions and are not called.
NOT MEASURED: angular momentum, muscle strength, wind. SUP-08 allows a fixed moment for the first (TILT)."""
import json, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
for folder in (HERE, HERE.parent / 'world'):
    if str(folder) not in sys.path: sys.path.insert(0, str(folder))
import articulated_dynamics as AD, contact_wrench as CW
import grasp, temporal as T
from temporal import finding, judge, norm, dot, unit, steps, runs, number

RULES = VERSION = 'sup-1'; T.VERSIONS['SUP'] = VERSION
G = 9.81
TOUCH = .006                     # m: a sole this near counts as down (the 6 mm of the audited sample)                  [engineering choice]
RESTS = .002                     # m: nearer than this without a claim is an undeclared contact                         [engineering choice]
SLACK = .04                      # s either side of a claim for a foot that is just landing or lifting                  [engineering choice]
SINK = .001                      # m: movement.py MOV-01
DRIFT = (.03, .01)               # m a planted patch may move IN ALL: BLK-05's 3 cm (there per frame); a person looks from 1 cm [review level engineering choice]
CREEP = .03 * 24                 # m/s while planted: blocking.py BLK-05, 0.03 m in a film frame. Catches contacts of a few samples
GAIN = .1                        # m/s a slide may gain by itself                                                         [engineering choice]
ON = (.2, .5)                    # share of a patch that must lie on the surface: under the first it is not stood on, under the second a person looks [engineering choice]
AMAX = 7.0                       # m/s2: blocking.py AMAX. As friction: 7.0 / 9.81 = 0.71, whatever the surface claims
FALL = 2.5                       # m/s2 a free fall may differ from 9.81; FRC-04 accepts 5 or more                      [engineering choice]
SAG = .0015                      # m of path that cannot be told from a fall in a very short flight                     [engineering choice]
TILT = (.10, .05)                # m the pressure point may lie outside the contacts (fail, review): stands for the unmeasured angular momentum [engineering choice]
STATIC = .03                     # m, standing still for STILL s                                                        [engineering choice]
MOMENT, STILL = .1, .4           # s: how long a body can be out of balance before it shows; at 3 cm and 0.4 s the lean grows by about 3 cm [engineering choice]
WINDOW = 1 / 12                  # s: the step for the acceleration of the whole body
SEGMENTS = [('head_neck', 'neck', 'head_top'), ('trunk', 'pelvis', 'neck')] + [(kind, s + a, s + b) for s in 'LR' for kind, a, b in (('upper_arm', 'shoulder', 'elbow'), ('forearm', 'elbow', 'wrist'), ('hand', 'wrist', 'middle4'), ('thigh', 'hip', 'knee'), ('shank', 'knee', 'ankle'), ('foot', 'heel', 'toe'))]
_types = [json.loads((HERE.parent / 'world' / 'anatomical_segment_model_v1.json').read_text())['types'][k] for k, _, _ in SEGMENTS]
SHARE = AD._weights(_types); ALONG = np.array([np.mean(t['com_fraction']) for t in _types])
INERTIA = [[.001, 1.]] * 3        # per kg; the kernel asks for it but only passes it on, it changes no answer


def mass_centre(joint):
    """centre of mass from joint positions; joint(name) -> (samples, 3)"""
    return sum(w * (joint(a) + f * (joint(b) - joint(a))) for w, f, (_, a, b) in zip(SHARE, ALONG, SEGMENTS))


# ---- surfaces ------------------------------------------------------------------------------------------------------------------
class Surface:
    """one convex polygon on an object. Everything is measured in the object's own axes, so a moving object is no special case.
    The outside is where the points run anticlockwise, seen from there."""
    def __init__(self, M, d, objects):
        self.id = str(d.get('id')); self.object = str(d.get('object')); self.why = []; P = np.array([T.vector(p) for p in d.get('local') or []], float).reshape(-1, 3); self.points = P; f = d.get('friction') or {}
        self.mu = float(f['value']) if number(f.get('value')) and f['value'] >= 0 and str(f.get('source') or '').strip() else None
        o = objects.get(d.get('object')); rows = (o or {}).get('transforms') or []
        if o is None: self.why.append(f"object {d.get('object')!r} is not in the movement")
        elif len(rows) != (1 if o.get('static') else M.n): self.why.append(f"{len(rows)} transforms for a {'static' if o.get('static') else 'moving'} object")
        self.p = np.array([T.vector(r.get('p')) for r in rows], float).reshape(-1, 3); self.R = T.matrices(np.array([T.vector(r.get('q'), 4) for r in rows], float).reshape(-1, 4))
        if self.p.size and not (np.isfinite(self.p).all() and np.isfinite(self.R).all()): self.why.append('a transform that is not finite or not of unit length')
        if len(P) < 3 or not np.isfinite(P).all(): self.why.append('fewer than three good points'); return
        e = np.roll(P, -1, 0) - P; area = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)) / 2; self.area = float(np.linalg.norm(area))
        if self.area < 1e-4: self.why.append('no area'); return
        self.n = area / np.linalg.norm(area); self.edges = np.cross(self.n, e); self.edges /= np.maximum(1e-12, norm(self.edges))[:, None]
        if np.abs((P - P[0]) @ self.n).max() > SINK: self.why.append('its points do not lie in one plane')
        inside = np.array([(P - p) @ k for p, k in zip(P, self.edges)]); turning = dot(np.cross(e, np.roll(e, -1, 0)), self.n)
        if inside.min() < -1e-6 or (turning < 1e-12).any(): self.why.append('it is not convex, or two edges lie in one line')

    def at(self, M, v): return v if len(v) == M.n else np.broadcast_to(v, (M.n,) + v.shape[1:])
    def into(self, M, Q): return np.einsum('nji,n...j->n...i', self.at(M, self.R), Q - self.at(M, self.p).reshape((M.n,) + (1,) * (Q.ndim - 2) + (3,)))
    def height(self, q): return (q - self.points[0]) @ self.n
    def inside(self, q): return np.min([(q - p) @ k for p, k in zip(self.points, self.edges)], 0)
    def up(self, M): return self.at(M, self.R) @ self.n


def clip(poly, n, d):
    """the part of a convex polygon where x.n <= d"""
    out = []; v = poly @ n - d
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        if v[i] <= 0: out.append(poly[i])
        if v[i] * v[j] < 0: out.append(poly[i] + (poly[j] - poly[i]) * v[i] / (v[i] - v[j]))
    return np.array(out).reshape(-1, 3)


def area_of(P): return float(np.linalg.norm(sum((np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)), np.zeros(3)))) / 2


ROUND = tuple(s + p for s in 'LR' for p in ('upperarm', 'forearm', 'thigh', 'shin')) + ('head', 'torso', 'pelvis')      # parts whose rounded bone can lie on a surface; feet and hands are judged by their patches
def rounded(M, w): return {'part ' + k: M.part(w, k) for k in ROUND if M.part(w, k)}


class Contacts:
    """what is measured: for every body patch and surface, the heights, the area on the surface, and the outline of the contact"""
    def __init__(self, M):
        self.M = M; objects = {o.get('id'): o for o in M.data.get('objects') or []}; self.surfaces = [Surface(M, s, objects) for s in M.surfaces]; self.good = [s for s in self.surfaces if not s.why]
        self.rows = {}
        for w in M.actors:
            for name, p in (M.skeleton[w].patches if w in M.skeleton else {}).items():
                for s in self.good: self.rows[w, name, s.id] = self._measure(M.place(w, p, p['points']), s)
            for name, p in rounded(M, w).items():
                for s in self.good: self.rows[w, name, s.id] = self._round(M.place(w, p, [np.array(p['axis'][0]) * (1 - t) + np.array(p['axis'][1]) * t for t in (0, .25, .5, .75, 1)]), p['radius'], s)

    def _round(self, P, radius, s):
        """a shin, a forearm, the back: it touches along the line of its lowest points"""
        q = s.into(self.M, P) - radius * s.n; h = s.height(q); on = s.inside(q) >= 0; touch = on & (np.abs(h) <= TOUCH) & np.isfinite(h)
        return dict(points=q, height=h, low=h.min(1), on=np.where(touch.any(1), on.mean(1), 0.), outline={int(k): q[k][touch[k]] for k in np.flatnonzero(touch.any(1))}, known=np.isfinite(h).all(1))

    def _measure(self, P, s):
        M = self.M; q = s.into(M, P); h = s.height(q); on = np.zeros(M.n); outline = {}; full = area_of(q[np.isfinite(q).all((1, 2))][0]) if np.isfinite(q).all((1, 2)).any() else 1.
        low = h.min(1)
        for k in np.flatnonzero((low <= TOUCH) & (low >= -.05) & np.isfinite(h).all(1)):
            c = q[k]
            for p, e in zip(s.points, s.edges): c = clip(c, -e, -e @ p) if len(c) else c
            if len(c) < 3: continue
            on[k] = area_of(c) / full; c = clip(c, s.n, s.points[0] @ s.n + TOUCH)
            if len(c): outline[int(k)] = c - np.outer(s.height(c), s.n)
        return dict(points=q, height=h, low=low, on=on, outline=outline, known=np.isfinite(h).all(1))

    def down(self, w, name, sid): r = self.rows.get((w, name, sid)); m = np.zeros(self.M.n, bool); m[list(r['outline'])] = True; return m
    def world(self, s, k, pts): R, p = s.at(self.M, s.R)[k], s.at(self.M, s.p)[k]; return pts @ R.T + p


def limb(part): return str(part).replace('toes', 'foot') if str(part)[1:] in ('foot', 'toes') else str(part)[0] + 'hand' if str(part)[1:-1] in T.FINGERS else str(part)      # toes go with the foot, fingers with the hand
def part_of(M, w, name): return name[5:] if name.startswith('part ') else M.patch(w, name)['part']
def ground_claims(M): return [(c, c[x], c[y]) for c in M.contacts for x, y in ('ab', 'ba') if 'actor' in (c.get(x) or {}) and 'object' in (c.get(y) or {})]


# ---- rules -------------------------------------------------------------------------------------------------------------------
def shapes(M, K):
    exp = 'a surface is planar and convex, has area, and sits on an object with a transform'
    return [finding(M, 'SUP-01', 'FAIL' if s.why else 'PASS', s.id, exp, '; '.join(s.why) or f'{len(s.points)} edges, {s.area:.2f} m2', [s.id], [s.id], 'surface', source='surfaces') for s in K.surfaces] or [finding(M, 'SUP-01', 'NEEDS REVIEW', 'all', exp, 'the movement has no surfaces: nothing can stand on anything', [], ['surfaces'], 'surface')]


def sinking(M, K):
    """a point sinks when it goes from above to below INSIDE the outline. One that comes from beyond an edge is under the surface, not in it."""
    R = []; exp = f'no joint and no patch goes more than {SINK * 1000:g} mm through a surface (MOV-01)'
    for w in M.actors:
        P = {j: p[:, None] for j, p in M.X[w].items()}; flat = {k: p for k, p in (M.skeleton[w].patches if w in M.skeleton else {}).items()}; P.update({f'patch {k}': M.place(w, p, p['points']) for k, p in flat.items()}); round_ = rounded(M, w); P.update({k: M.place(w, p, p['axis']) for k, p in round_.items()}); found = []; seen = M.need[w].copy()
        for name, p in P.items():
            seen &= np.isfinite(p).all((1, 2))
            for s in K.good:
                q = s.into(M, p); h = s.height(q) - round_.get(name, {}).get('radius', 0.); i = s.inside(q)
                for c in range(h.shape[1]):
                    for a, b in runs(h[:, c] < -SINK - 2 * M.q):
                        if i[a, c] > .002 and (a > 0 or h[a, c] > -.3): deep = float(-h[a:b + 1, c][i[a:b + 1, c] > 0].min()); found.append((deep, name, s.id, a, b))
        found.sort(reverse=True)
        R.append(finding(M, 'SUP-02', 'FAIL' if found else 'PASS', w, exp, ', '.join(f'{n} {d * 100:.1f} cm into {s}, samples {a} to {b}' for d, n, s, a, b in found[:4]) + (f' and {len(found) - 4} more' if len(found) > 4 else '') if found else f'{len(P)} joints and patches against {len(K.good)} surfaces', seen if flat and K.good else None, M.need[w], at=(min(f[3] for f in found), max(f[4] for f in found)) if found else None))
    return R


def claims(M, K):
    """SUP-03, SUP-05, SUP-06, SUP-11 for each claimed contact with a surface"""
    R = []; ids = {s.id: s for s in K.surfaces}; exp = 'the claimed patch lies on the claimed surface in every sample of its hold'
    for c, a, b in ground_claims(M):
        w, n, e = a.get('actor'), str(c.get('id') or '?'), f"{a.get('actor')}|{b.get('surface')}"; bad, i = grasp.times(M, c); s = ids.get(str(b.get('surface'))); p = M.patch(w, a.get('patch'))
        bad = bad or (f'{w!r} is not in the movement' if w not in M.actors else '') or (f"surface {b.get('surface')!r} is not in the movement" if s is None else '') or (f"it is on object {s.object}, not {b.get('object')}" if s.object != b.get('object') else '') or (f"mode {c.get('mode')!r}" if c.get('mode') not in ('plant', 'slide', 'grip', 'touch', 'rest') else '') or ('no reason is given' if not str(c.get('reason') or '').strip() and c.get('mode') != 'slide' else '')
        if not bad and w in M.skeleton and (p.get('part') != a.get('part') if p else any(q['part'] == a.get('part') for q in M.skeleton[w].patches.values())): bad = f"{w} has no patch {a.get('patch')!r} on {a.get('part')!r}"
        if not bad and s.why: bad = f'surface {s.id} is not usable'
        if bad: R.append(finding(M, 'SUP-03', 'FAIL', e, exp, bad, [], [n], 'contact')); continue
        need = grasp.only(M, i); row = K.rows.get((w, a.get('patch'), s.id))
        if row is None: R += [finding(M, r, 'NEEDS REVIEW', e, exp, 'the skeleton file gives no flat patch for this contact', None, need, about=n) for r in ('SUP-03', 'SUP-06' if c['mode'] == 'slide' else 'SUP-05')]; continue
        if b.get('patch') not in (None, 'whole', s.id): R.append(finding(M, 'SUP-03', 'NEEDS REVIEW', e, exp, f"no file describes patch {b['patch']!r} of the surface: judged against the whole surface", None, need, about=n + ' patch'))
        down = K.down(w, a['patch'], s.id); off = i[~down[i] & row['known'][i]]; on = float(row['on'][i].min()); k = int(off[0]) if off.size else 0
        text = f'{off.size} of {i.size} samples do not touch; at sample {k} the patch is {row["low"][k] * 100:.1f} cm from the plane and {row["on"][k] * 100:.0f} percent over the surface' if off.size else f'down in all {i.size} samples, at least {on * 100:.0f} percent of the patch over the surface'
        R.append(finding(M, 'SUP-03', 'FAIL' if off.size or on < ON[0] else 'NEEDS REVIEW' if on < ON[1] else 'PASS', e, exp + f'; {ON[0]:.0%} of it or more', text, need & row['known'], need, at=(off[0], off[-1]) if off.size else None, about=n))
        R += (slide if c['mode'] == 'slide' else planted)(M, K, c, w, s, row, i, e, n) + (stated_load(M, K, c, w, a['patch'], s, i, e, n) if c['mode'] in ('plant', 'slide') else [])
    return R


def moves(M, s, row, i):
    """(samples, points, 3) of a patch along the surface, not-a-number for corners that are up"""
    q = row['points'][i]; q = q - s.height(q)[..., None] * s.n; return np.where((np.abs(row['height'][i]) <= TOUCH)[..., None], q, np.nan)


def quiet_max(v): return np.where(np.isfinite(v).any(1), np.nanmax(np.where(np.isfinite(v), v, -1.), 1), 0.)


def landed(M, c, w, patch, sid, start):
    """the first sample of a plant. Claims that follow each other on the same patch and surface are one plant: cutting a slow slide into short plants does not hide it."""
    pad = steps(M, SLACK); again = True
    while again:
        again = False
        for d, a, b in ground_claims(M):
            if d is not c and d.get('mode') != 'slide' and a.get('actor') == w and a.get('patch') == patch and str(b.get('surface')) == sid and not grasp.times(M, d)[0]:
                h = d['i']['hold']
                if h[0] < start <= h[1] + 1 + pad: start = h[0]; again = True
    return start


def planted(M, K, c, w, s, row, i, e, n):
    i = np.arange(landed(M, c, w, c['a' if c['a'].get('actor') == w else 'b']['patch'], s.id, int(i[0])), i[-1] + 1); q = moves(M, s, row, i); first = np.array([q[np.flatnonzero(np.isfinite(q[:, k, 0]))[0], k] if np.isfinite(q[:, k, 0]).any() else [np.nan] * 3 for k in range(q.shape[1])]); need = grasp.only(M, i) & K.down(w, c['a' if c['a'].get('actor') == w else 'b']['patch'], s.id)
    tracks = {f'{n}: drift from where it landed': (quiet_max(norm(q - first)), *DRIFT, i[0])}
    if i.size > 1: tracks[f'{n}: speed along the ground'] = (np.concatenate([[0.], quiet_max(np.maximum(0, norm(np.diff(q, axis=0)) - 2 * M.q))]) * M.hz / CREEP * DRIFT[0], DRIFT[0], DRIFT[0], i[0])
    R = judge(M, 'SUP-05', e, tracks, f'a planted patch stays within {DRIFT[0] * 100:g} cm of where it landed for the whole contact, and under {CREEP:.2f} m/s (shown here on the same scale: {DRIFT[0]:g} = {CREEP:.2f} m/s)', 'm', need)
    return R


def slide(M, K, c, w, s, row, i, e, n):
    """PASS is not given: as in BLK-05, an authored skid that is sound still goes to a person"""
    exp = 'a slide starts fast and slows no harder than friction allows, or follows the body: within 60 degrees and no faster than 1.25 times it (BLK-05)'; q = np.nanmean(moves(M, s, row, i), 1); k = steps(M, 1 / 24); need = grasp.only(M, i); why = [] if str(c.get('reason') or '').strip() else ['no reason is given']
    if i.size <= 2 * k: return [finding(M, 'SUP-06', 'FAIL', e, exp, 'too short to be a slide: it is a contact that is not planted', need, need, about=n)]
    v = (q[k:] - q[:-k]) * M.hz / k; u = norm(v); far = float(norm(q - q[0]).max()); body = s.into(M, mass_centre(lambda j: M.joint(w, j)))[i]; body -= s.height(body)[:, None] * s.n; b = (body[k:] - body[:-k]) * M.hz / k
    grows = (u[k:] - u[:-k]) * M.hz / k; mu = min(AMAX / G, s.mu) if s.mu is not None else AMAX / G
    if far <= DRIFT[0]: why.append(f'it moves {far * 100:.1f} cm: that is a plant')
    driven = (T.angle(v, b) <= 60) & (u <= 1.25 * norm(b) + .24)
    alone = (u - np.minimum.accumulate(u) > GAIN) & ~driven
    if alone.any(): why.append(f'it gains {(u - np.minimum.accumulate(u))[alone].max():.2f} m/s with nothing driving it')
    if (grows < -4 * AMAX).any(): why.append(f'it stops dead: {-grows.min():.0f} m/s2')
    text = f'slides {far * 100:.0f} cm, {u[0]:.2f} m/s at first and {u[-1]:.2f} at the end, friction {mu:.2f}' + ('' if s.mu is not None else ' (assumed: the surface states none)')
    return [finding(M, 'SUP-06', 'FAIL' if why else 'NEEDS REVIEW', e, exp, '; '.join(why + [text]) + ('' if why else '; a person looks at every authored slide'), need, need, about=n)]


def unclaimed(M, K):
    R = []; exp = f'nothing lies within {RESTS * 1000:g} mm of a surface outside its claims (with {SLACK:g} s for landing and lifting)'; pad = steps(M, SLACK)
    for w in M.actors:
        found = []; seen = M.need[w].copy(); have = [k for k in K.rows if k[0] == w]
        for _, patch, sid in have:
            r = K.rows[w, patch, sid]; told = np.zeros(M.n, bool); seen &= r['known']; part = limb(part_of(M, w, patch))
            for c, a, b in ground_claims(M):
                if a.get('actor') == w and limb(a.get('part')) == part and not grasp.times(M, c)[0]:
                    i = c['i']; x, y = i.get('acquire'), i.get('release'); told[max(0, (i['hold'][0] if x is None else x) - pad):(i['hold'][1] if y is None else y) + pad + 1] = True
            found += [(a, b, patch, sid) for a, b in runs(K.down(w, patch, sid) & (r['low'] <= RESTS) & ~told)] + [(a, b, patch + ' (just above)', sid) for a, b in runs(K.down(w, patch, sid) & (r['low'] > RESTS) & ~told) if b - a > 2 * pad]
        R.append(finding(M, 'SUP-04', 'FAIL' if found else 'PASS', w, exp, 'not claimed: ' + ', '.join(f'{p} on {s}, samples {a} to {b}' for a, b, p, s in found[:5]) if found else 'every contact is claimed', seen if have else None, M.need[w], at=(min(f[0] for f in found), max(f[1] for f in found)) if found else None))
    return R


class Units:
    """Who carries whom. People joined by a hold that was MEASURED are one body for a while; everyone else stands alone."""
    def __init__(self, M, K):
        self.M = M; self.K = K; self.com = {w: mass_centre(lambda j, w=w: M.joint(w, j)) for w in M.actors}; H = grasp.holds(M); self.blind = {w for a, b, _, known in H if not known for w in (a, b)}
        self.pairs = [(a, b, m) for a, b, m, _ in H]; cuts = {0, M.n} | {x for _, _, m in self.pairs for a, b in runs(m) for x in (a, b + 1)} | {x for w in M.actors for a, b in runs(M.need[w]) for x in (a, b + 1)}; cuts = sorted(cuts); self.stretches = []
        for a, b in zip(cuts, cuts[1:]):
            groups = [{w} for w in M.actors if M.need[w][a]]
            for x, y, m in self.pairs:
                if m[a]:
                    g = [q for q in groups if x in q or y in q]; groups = [q for q in groups if q not in g] + ([set().union(*g)] if g else [])
            self.stretches += [(tuple(sorted(g)), a, b) for g in groups]
        joined = {}                                                             # the same people over neighbouring stretches are one stretch
        for g, a, b in self.stretches:
            L = joined.setdefault(g, [])
            if L and L[-1][1] == a: L[-1][1] = b
            else: L.append([a, b])
        self.stretches = [(g, a, b) for g, L in joined.items() for a, b in L]

    def centre(self, g):
        """(path of the common centre of mass, are the masses real)"""
        if len(g) == 1: return self.com[g[0]], True
        m = [self.M.skeleton[w].mass if w in self.M.skeleton else None for w in g]; real = None not in m; m = np.array(m if real else [1.] * len(g), float); return sum(x * self.com[w] for x, w in zip(m, g)) / m.sum(), real

    def under(self, g):
        """for every sample the contacts that can carry weight: [(surface, outline in the world)], and whether every patch could be measured"""
        out = [[] for _ in range(self.M.n)]; known = np.ones(self.M.n, bool)
        for w in g:
            mine = [(k, r) for k, r in self.K.rows.items() if k[0] == w]; known &= bool(mine)
            for (_, patch, sid), r in mine:
                s = next(x for x in self.K.good if x.id == sid); up = s.up(self.M)[:, 1]; known &= r['known']
                for k, pts in r['outline'].items():
                    if up[k] > .3: out[k].append((s, pts))
        return out, known


def hull(P):
    """convex outline of flat points, anticlockwise"""
    P = sorted({(round(float(x), 7), round(float(y), 7)) for x, y in P})
    if len(P) < 3: return np.array(P)
    def half(P):
        h = []
        for p in P:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 1e-10: h.pop()
            h.append(p)
        return h[:-1]
    return np.array(half(P) + half(P[::-1]))


def outside(p, P):
    """metres from a point to a convex outline; negative inside"""
    H = hull(P); a, b = H, np.roll(H, -1, 0); ab = b - a; t = np.clip(((p - a) * ab).sum(1) / np.maximum(1e-12, (ab * ab).sum(1)), 0, 1); d = float(np.sqrt(((p - a - t[:, None] * ab)**2).sum(1)).min())
    return -d if len(H) > 2 and (ab[:, 0] * (p - a)[:, 1] - ab[:, 1] * (p - a)[:, 0] >= 0).all() else d


def simple(poly, n):
    """outline of a contact in the form the kernel takes: eight corners at most, none in line, none twice"""
    B = CW.basis(n); o = poly[0]; H = hull((poly - o) @ B[:, :2])
    while len(H) > 8: a = H - np.roll(H, 1, 0); b = np.roll(H, -1, 0) - H; H = np.delete(H, np.argmin(np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])), 0)
    return o + H @ B[:, :2].T


def possible(M, k, com, acc, under, tilt):
    """can the contacts give this body the forces its movement needs, for one kilogram of it, with `tilt` metres of allowance for angular momentum"""
    ref = dict(status='PROVISIONAL', refs=[dict(path=M.artifact, sha256=M.sha)]); box = [[-G * tilt, G * tilt]] * 3
    S = [dict(mode='FIXED', observed_vertices_m=v, anchor_vertices_m=v, normal_world=n.tolist(), mu=min(AMAX / G, AMAX / G if s.mu is None else s.mu), normal_load_N=[0., 1000.], feature=f'c{j}', phase_id='p', geometry_evidence=ref, load_evidence=ref)
         for j, (s, n, v) in enumerate((s, s.up(M)[k], simple(K_world(M, s, k, p), s.up(M)[k]).tolist()) for s, p in under)]
    out = CW.evaluate_frame(dict(frame=int(k), actual_com_world_m=com, com_accel_world_mps2=acc, gravity_world_mps2=[0, -G, 0], external_accel_world_mps2=[0, 0, 0], angular_momentum_rate_world_Nm=box, external_torque_world_Nm=[[0, 0]] * 3, supports=S,
                                 com_evidence=ref, external_force_evidence=ref, angular_momentum_evidence=ref, external_torque_evidence=ref), dict(mass_kg=[1., 1.], principal_inertia_kg_m2=INERTIA, mass_evidence=ref, inertia_evidence=ref), max_lp_calls=1)
    if 'existential_witness' not in out: raise ValueError('contact_wrench: ' + str(out.get('reason')))
    return bool(out['existential_witness']['feasible'])


def K_world(M, s, k, pts): return pts @ s.at(M, s.R)[k].T + s.at(M, s.p)[k]
def acceleration(M, P):
    """of the whole body over a fixed step; at the ends of the file the nearest measured value is used"""
    k = min(steps(M, WINDOW / 2), max(1, (M.n - 1) // 2)); a = (P[2 * k:] - 2 * P[k:-k] + P[:-2 * k]) * (M.hz / k)**2; return np.pad(a, ((k, k), (0, 0)), mode='edge')


def lasting(mask, M, seconds): return [(a, b) for a, b in runs(mask) if (b - a) / M.hz >= seconds]


def forces(M, K):
    """SUP-07, SUP-08, SUP-09 for everyone, alone or joined by measured holds"""
    U = Units(M, K); R = []
    for g, a, b in U.stretches:
        e = '|'.join(g); need = np.zeros(M.n, bool); need[a:b] = True; C, real = U.centre(g); under, known = U.under(g); up = np.array([bool(x) for x in under]); blind = sorted(set(g) & U.blind); known = known & np.isfinite(C).all(1)
        R += flight(M, e, C, need, up, known, blind)
        stand = need & up & known; R += standing(M, e, C, need, stand, known | ~up, under, real, held=hand_on_object(M, g))
    return R


def hand_on_object(M, g):
    """a hand that holds on to a thing can pull; the kernel's contacts can only push"""
    m = np.zeros(M.n, bool)
    for c, a, b in ground_claims(M):
        if c.get('mode') == 'grip' and a.get('actor') in g and not grasp.times(M, c)[0]: m[c['i']['hold'][0]:c['i']['hold'][1] + 1] = True
    return m


def free_fall(M, C, a, b):
    """(vertical, sideways) acceleration of the best curve through samples a to b, and how much of a difference such a short stretch can show"""
    t = (np.arange(a, b + 1) - (a + b) / 2) / M.hz; f = np.polyfit(t, C[a:b + 1], 2)[0] * 2; return f[1], float(np.hypot(f[0], f[2])), FALL + 8 * (SAG + M.q) / (t[-1] - t[0])**2


def flight(M, e, C, need, up, known, blind):
    exp = f'with nothing measured under it a body falls at {G} m/s2, within {FALL:g}, and nothing pushes it sideways (FRC-04)'; air = need & known & ~up; bad, n = [], 0; w = steps(M, .2)
    for a, b in runs(air):
        if b - a < 3: continue
        n += 1
        for x, y in {(a, b)} | {(k, k + w) for k in range(a, b - w + 1, max(1, w // 4))}:
            v, s, room = free_fall(M, C, x, y)
            if abs(v + G) > room or s > room: bad.append((max(abs(v + G), s), x, y, v, s))
    if bad:
        _, x, y, v, s = max(bad); text = f'nothing holds it from sample {min(q[1] for q in bad)} to {max(q[2] for q in bad)}: {v:+.1f} m/s2 up and {s:.1f} sideways over samples {x} to {y}' + (f"; a hold is claimed for {', '.join(blind)} but could not be measured" if blind else '')
        return [finding(M, 'SUP-07', 'NEEDS REVIEW' if blind else 'FAIL', e, exp, text, need & known, need, at=(min(q[1] for q in bad), max(q[2] for q in bad)))]
    long = [(a, b) for a, b in runs(air) if (b - a) / M.hz > .5 and not any(ev.get('kind') in ('fall', 'jump') and ev.get('actor') in e.split('|') and T.span(ev.get('i')) and ev['i'][0] <= a + w and ev['i'][1] >= b - w for ev in M.events)]
    return [finding(M, 'SUP-07', 'NEEDS REVIEW' if long else 'PASS', e, exp, f'in the air for {(long[0][1] - long[0][0]) / M.hz:.2f} s with no fall or jump declared' if long else f'on something in {int((up & need).sum())} samples, {n} flight(s), all free falls', need & known, need)]


def standing(M, e, C, need, stand, known, under, real, held):
    """SUP-08 and SUP-09"""
    acc = acceleration(M, C); v = np.gradient(C, axis=0) * M.hz; push = G + acc[:, 1]; asks = np.hypot(acc[:, 0], acc[:, 2]) / np.maximum(1e-6, push); works = stand & (push > .3 * G); kind = 'measured' if real else 'proxy'
    mu = np.array([min([AMAX / G] + [s.mu for s, _ in x if s.mu is not None]) if x else AMAX / G for x in under]); stated = np.array([all(s.mu is not None for s, _ in x) for x in under]); R = []
    slip = works & ~held & (asks > mu); long = lasting(slip, M, 0); exp = f'the grip that the movement asks of the ground is no more than the surface gives, and never more than {AMAX / G:.2f} (AMAX {AMAX:g} m/s2)'
    k = int(np.argmax(np.where(works, asks - mu, -np.inf))); text = f'asks for {asks[k]:.2f} of {mu[k]:.2f} at sample {k}' if works.any() else 'never pushes on the ground'
    none = works & ~stated; R.append(finding(M, 'SUP-09', 'FAIL' if long else 'NEEDS REVIEW' if none.any() else 'PASS', e, exp, text + ('' if long or not none.any() else '; the surface states no friction'), need & known & ~held & (stated | ~works), need, at=(long[0][0], long[-1][1]) if long else None, kind=kind))
    out = np.full(M.n, -1.); wrong = np.zeros(M.n, bool)
    for k in np.flatnonzero(works & ~held & ~slip):
        P = np.concatenate([K_world(M, s, k, p) for s, p in under[k]]); level = P[:, 1].mean(); c = C[k] - acc[k] * (C[k, 1] - level) / push[k]; out[k] = outside(c[[0, 2]], P[:, [0, 2]])         # where the push of the ground must act
        flat = np.ptp(P[:, 1]) < .02 and all(s.up(M)[k][1] > .999 for s, _ in under[k])
        if out[k] > TILT[1] or not flat: wrong[k] = not possible(M, k, C[k], acc[k], under[k], TILT[0])
    calm = works & (norm(v) < .15) & (norm(acc) < .5); fail = lasting(wrong, M, MOMENT); still = lasting(calm & (out > STATIC), M, STILL); look = lasting(out > TILT[1], M, MOMENT); bad = fail or still or look
    exp = f'the ground contacts can carry this movement: the pressure point is no more than {TILT[0] * 100:g} cm outside them for {MOMENT:g} s, or {STATIC * 100:g} cm for {STILL:g} s standing still'
    k = int(np.argmax(np.where(works, out, -np.inf))); text = f'pressure point {abs(out[k]) * 100:.1f} cm {"outside" if out[k] > 0 else "inside"} the contacts at worst, sample {k}' if works.any() else 'never stands' ; text = 'no forces at these contacts can give this movement; ' + text if fail else 'standing still over nothing; ' + text if still else text
    R.append(finding(M, 'SUP-08', 'FAIL' if fail or still else 'NEEDS REVIEW' if look else 'PASS', e, exp, text, need & known & ~held, need, at=(bad[0][0], bad[-1][1]) if bad else None, kind=kind))
    return R


def stopping(M, K):
    R = []; H = grasp.holds(M); exp = f'a stop from v takes v2 / 2a or more, a = {AMAX:g} m/s2 (BLK-01)'; k = steps(M, 1 / 24)
    for w in M.actors:
        C = mass_centre(lambda j: M.joint(w, j)) * [1, 0, 1]; u = np.concatenate([norm(C[k:] - C[:-k]) * M.hz / k, np.zeros(0)]); held = np.any([m for a, b, m, _ in H if w in (a, b)] or [np.zeros(M.n, bool)], 0); found, n, skipped = [], 0, 0; last = 0
        for a, b in runs(u < .35):
            if a > last:
                p = last + int(np.argmax(u[last:a])); v, d, least = float(u[p]), float(norm(np.diff(C[p:a + k], axis=0)).sum()), float(u[p])**2 / (2 * AMAX)
                if v > .7:
                    n += 1
                    if held[p:a + 1].any(): skipped += 1
                    elif d < least: found.append((p, a, v, d, least))
            last = b + 1
        text = f'from {found[0][2]:.1f} m/s in {found[0][3]:.2f} m, {found[0][4]:.2f} needed' if found else f'{n} stop(s), all long enough' + (f'; {skipped} while held by someone, judged by SUP-09' if skipped else '')
        R.append(finding(M, 'SUP-10', 'FAIL' if found else 'PASS', w, exp, text, M.need[w] & np.isfinite(C).all(1), M.need[w], at=(found[0][0], found[-1][1]) if found else None))
    return R


def stated_load(M, K, c, w, patch, s, i, e, n):
    """SUP-11. How two feet share the weight cannot be measured, so the claim is held between what this contact must carry (when nothing else is down) and the whole weight."""
    exp = 'a stated load is at least what the contact carries when it is alone, and no more than the whole weight (25 percent room)'; L = c.get('load') or {}; claim, unit_ = L.get('claim'), L.get('unit'); say = lambda v, text, done: [finding(M, 'SUP-11', v, e, exp, text, [n] if done else [], [n], 'contact', at=(i[0], i[-1]))]
    m = M.skeleton[w].mass if unit_ == 'N' else 1 / G if unit_ == 'BW' else None
    if not number(claim) or m is None: return say('NEEDS REVIEW', 'the load is not stated, or not in N or BW with a known body mass', False)
    total = np.maximum(0, G + acceleration(M, mass_centre(lambda j: M.joint(w, j)))[:, 1]) * m; others = np.any([K.down(*k) for k in K.rows if k[0] == w and k[1] != patch and limb(part_of(M, w, k[1])) != limb(part_of(M, w, patch))] or [np.zeros(M.n, bool)], 0); alone = i[~others[i]]; edge = steps(M, WINDOW / 2); cut = i[0] < edge or i[-1] >= M.n - edge      # no acceleration can be measured this near the ends of the file
    if not np.isfinite(total[i]).all(): return say('NEEDS REVIEW', 'the weight cannot be measured', False)
    least, most = float(total[alone].max()) if alone.size else 0., float(total[i].max()); good = .75 * least <= claim <= 1.25 * most
    if not good and cut and claim > most: return say('NEEDS REVIEW', f'{claim:g} {unit_} stated, {most:.4g} measured, but the contact runs past the end of the file', False)
    return say('PASS' if good else 'FAIL', f'{claim:g} {unit_} stated; between {least:.4g} and {most:.4g} measured', True)      # [25 percent: engineering choice]


def check(data, base=None):
    """data: the path of a motion-3 file, or its contents with `base`. Returns findings."""
    M, bad = T.opened(data, REGISTRY, base)
    if bad: return bad
    try: K = Contacts(M)
    except Exception as x: return [finding(M, r['id'], 'FAIL', 'all', 'surfaces and patches that can be measured', f'{type(x).__name__}: {x}') for r in REGISTRY]
    C = [c for c, _, _ in ground_claims(M)]; none = {} if C else {'SUP-03': 'no contact with a surface is claimed'}
    if not [c for c in C if c.get('mode') != 'slide']: none['SUP-05'] = 'nothing is claimed to stay in place on a surface'
    if not [c for c in C if c.get('mode') == 'slide']: none['SUP-06'] = 'no slide is claimed'
    if not [c for c in C if c.get('mode') in ('plant', 'slide')]: none['SUP-11'] = 'no plant or slide is claimed'
    R = T.guarded(M, [('SUP-01', lambda: shapes(M, K)), ('SUP-02', lambda: sinking(M, K)), ('SUP-03', lambda: claims(M, K)), ('SUP-04', lambda: unclaimed(M, K)), ('SUP-07', lambda: forces(M, K)), ('SUP-10', lambda: stopping(M, K))])
    return T.answered(M, R, REGISTRY, none, ('SUP-05', 'SUP-06', 'SUP-11') if any(f['rule'] == 'SUP-03' and f['verdict'] == 'FAIL' for f in R) else ())


def _e(*a): return T.entry(*a, family='support', inputs=('motion-3', 'skeleton'))
_S = ['still', 'walk', 'run', 'turn', 'stop', 'foot partly over an edge']
REGISTRY = [
    _e('SUP-01', 'surfaces are real polygons', 'surface', 'surfaces', {'planar_m': SINK}, 'MOV-01; FOUNDATION.md', _S, ['surface not planar', 'surface not convex']),
    _e('SUP-02', 'nothing goes through a surface', 'actor', 'samples', SINK, 'movement.py MOV-01', _S + ['fall over an edge'], ['foot 3 cm in the ground', 'knee inside a block']),
    _e('SUP-03', 'claimed contacts are measured', 'surface contact', 'samples', {'touch_m': TOUCH, 'share': ON}, 'engineering choice', _S, ['plant claimed past the edge', 'plant claimed in the air']),
    _e('SUP-04', 'no contact without a claim', 'actor', 'samples', {'rests_m': RESTS, 'slack_s': SLACK}, 'engineering choice', _S, ['contact not claimed', 'hovering just above the ground']),
    _e('SUP-05', 'a planted patch stays where it landed', 'plant, grip, touch, rest', 'samples', {'drift_m': DRIFT, 'speed': CREEP}, 'blocking.py BLK-05', _S + ['short contact', 'standing on a moving cart'], ['slow 10 cm slide of a plant', 'slow slide cut into short plants', 'sliding in a contact of two samples', 'left behind by a moving cart']),
    _e('SUP-06', 'a slide is physical', 'slide', 'samples', {'direction': 60, 'times_body': 1.25}, 'blocking.py BLK-05', ['braced slide'], ['slide without a reason', 'slide that speeds up by itself']),
    _e('SUP-07', 'held up, or falling freely', 'actor or joined actors', 'samples', {'fall': FALL, 'sag_m': SAG}, 'FRC-04, tightened; engineering choice', _S + ['fall over an edge', 'hanging from a hold'], ['floating', 'low gravity', 'hanging from a hold that is 3 cm off']),
    _e('SUP-08', 'balance', 'actor or joined actors', 'samples', {'tilt_m': TILT, 'static_m': STATIC, 'moment_s': MOMENT, 'still_s': STILL}, 'contact_wrench.py; sizes engineering choice; BLK-06 is looser', _S, ['standing far outside the feet']),
    _e('SUP-09', 'friction', 'actor or joined actors', 'samples', {'friction': AMAX / G}, 'blocking.py AMAX', _S, ['stop on ice']),
    _e('SUP-10', 'stopping distance', 'actor', 'samples', {'a': AMAX}, 'blocking.py BLK-01', _S, ['instant stop']),
    _e('SUP-11', 'stated load fits', 'plant or slide', 'contacts', .25, 'engineering choice', ['still', 'walk'], ['load of half the real one']),
]

if __name__ == '__main__': T.main(check)
