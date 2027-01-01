"""SUPPORT GATE for motion-3 movement (FOUNDATION.md). support.py MOTION.json
Ground is a set of finite convex surfaces with edges, fixed to objects that may move. There is no endless floor: past an edge there is nothing.
What touches is measured from the patches of the body (sole, toes, palm, ...) against the surface polygon: signed height, the share of the patch
that is over the surface, and, apart from that, the share that really touches it and can carry weight. The plan's contacts are claims. All of it
runs on every native sample. A sample that could not be judged is listed as missing, never as judged. A movement whose clock check (TMP-01) failed is not judged.

SUP-01 surfaces        planar, convex, with area, on an object with a transform
SUP-02 nothing sinks   no joint or patch goes through a surface                                                       (MOV-01)
SUP-03 claims          a claimed contact is measured in every sample of its hold
SUP-04 unclaimed       nothing rests on a surface without a claim for that patch on that surface
SUP-05 planted         a planted patch stays where it LANDED, measured on the object it stands on                     (BLK-05)
SUP-06 slides          a slide says why, and slows down or is driven by the body                                      (BLK-05)
SUP-07 held up or falling   with nothing measured under it a body falls at 9.8 m/s2; only a hold proven to carry load holds anybody (FRC-04)
SUP-08 balance         the contacts can give the forces this movement needs  (kernel: world/contact_wrench.py)
SUP-09 friction        the ground is not asked for more grip than it has                                              (AMAX)
SUP-10 stopping        no stop is shorter than v2 / 2a                                                                (BLK-01)
SUP-11 load            the stated loads of all contacts together give the force and the balance the movement needs, and each could be that large

REUSED. Segment masses and centres: world/anatomical_segment_model_v1.json through world/articulated_dynamics.py (midpoints of its ranges, an
adult-like body). Forces on contact patches: world/contact_wrench.py. support_continuity.py (24 fps, ankle and rectangle) and
translational_braking.py (needs a typed wind field, no patches) do not answer these questions and are not called.
APPROXIMATE. The centre of mass is that of the table's body, not of this character. SUP-07 to SUP-11 rest on it, so their evidence is `proxy`: they can
FAIL, but without a fault they say NEEDS REVIEW, as FOUNDATION.md asks. Their acceleration is an average over 1/12 s; the first and last one answer for the ends of the file.
NOT MEASURED: angular momentum, muscle strength, wind. SUP-08 allows a fixed moment for the first (TILT)."""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.optimize import linprog
HERE = Path(__file__).resolve().parent
for folder in (HERE.parent,HERE, HERE.parent / 'world'):
    if str(folder) not in sys.path: sys.path.insert(0, str(folder))
from world import articulated_dynamics as AD, contact_wrench as CW
import grasp, temporal as T
from convex_solid import Solid
import foot_clearance
from temporal import finding, judge, norm, dot, unit, steps, runs, number

RULES = VERSION = 'sup-14'; T.VERSIONS['SUP'] = VERSION
G = 9.81
TOUCH = .006                     # m: a sole this near counts as down (the 6 mm of the audited sample)                  [engineering choice]
RESTS = .002                     # m: nearer than this without a claim is an undeclared contact                         [engineering choice]
BRIM = .01                       # m a sole may touch beyond the claimed toes, or toes beyond the claimed sole, where the foot bends    [engineering choice]
SLACK = .04                      # s either side of a claim for a foot that is just landing or lifting                  [engineering choice]
SINK = .001                      # m: movement.py MOV-01
DRIFT = (.03, .01)               # m a planted patch may move IN ALL: BLK-05's 3 cm (there per frame); a person looks from 1 cm [review level engineering choice]
CREEP = .03 * 24                 # m/s while planted: blocking.py BLK-05, 0.03 m in a film frame. Catches contacts of a few samples
GAIN = .1                        # m/s a slide may gain by itself                                                         [engineering choice]
ON = (.2, .5)                    # share of a patch that must lie on the surface: under the first it is not stood on, under the second a person looks [engineering choice]
AMAX = 7.0                       # m/s2: blocking.py AMAX. As friction: 7.0 / 9.81 = 0.71, whatever the surface claims
FALL = 2.5                       # m/s2 a free fall may differ from 9.81; FRC-04 accepts 5 or more                      [engineering choice]
SAG = .0015                      # m the centre of mass may be off its true path: over T seconds that hides 8 SAG / T2 of acceleration. Where this is more than FALL nothing is concluded [engineering choice]
ROOM = .25                       # share a stated load may differ from what is measured                                    [engineering choice]
WEAK = .3                        # of the weight: under it the ground push is judged in m/s2, not as a ratio                [engineering choice]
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
        elif type(o.get('static')) is not bool: self.why.append('object static must be an explicit boolean')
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


def area_of(P):
    if len(P) < 3: return 0.
    (ax, ay, az), (bx, by, bz) = (P[1:-1] - P[0]).T, (P[2:] - P[0]).T; return math.hypot((ay * bz - az * by).sum(), (az * bx - ax * bz).sum(), (ax * by - ay * bx).sum()) / 2


ROUND = tuple(s + p for s in 'LR' for p in ('upperarm', 'forearm', 'thigh', 'shin')) + ('head', 'torso', 'pelvis')      # parts whose rounded bone can lie on a surface; feet and hands are judged by their patches
def rounded(M, w): return {'part ' + k: M.part(w, k) for k in ROUND if M.part(w, k)}


class Contacts:
    """what is measured: for every body patch and surface, the heights, the area on the surface, and the outline of the contact"""
    def __init__(self, M):
        self.M = M; objects = {o.get('id'): o for o in M.data.get('objects') or []}; self.surfaces = [Surface(M, s, objects) for s in M.surfaces]; self.good = [s for s in self.surfaces if not s.why]
        self.solids={};self.solid_problems={}
        groups={}
        for f in self.good:groups.setdefault(f.object,[]).append(f)
        # A prop record or an explicit grip names a required closed solid.
        # An arbitrary open plane is never silently interpreted as a volume.
        required={obj for obj,record in (M.data.get('things') or {}).items() if isinstance(record,dict) and record.get('geometry')=='closed-convex'}|{b['object'] for c,a,b in ground_claims(M) if c.get('mode')=='grip' and b['object'] in (M.data.get('things') or {})}
        for obj in set(groups)|required:
            fs=groups.get(obj,[])
            try:self.solids[obj]=Solid(fs)
            except (ValueError,ArithmeticError) as exc:
                if obj in required:self.solid_problems[obj]=str(exc)
        self.rows, self._loose = {}, {}
        for w in M.actors:
            for name, p in (M.skeleton[w].patches if w in M.skeleton else {}).items():
                for s in self.good:
                    r = self._measure(M.place(w, p, p['points']), s)
                    normal = M.turn[w][p['joint']] @ np.asarray(p['normal'],float)
                    # Surface and body patch normals are both outward, so a
                    # bearing surface must oppose, not point along, the patch.
                    r['normal_dot'] = dot(normal,s.up(M))
                    if s.object in self.solids:
                        # Closed material surface: opposite-facing far-side
                        # patches are not contact on the near face. Deep
                        # penetrations are evaluated separately by SUP-02.
                        back=np.flatnonzero(r['normal_dot']>=-1e-6)
                        for k in back:r['outline'].pop(int(k),None);r['rest'].pop(int(k),None)
                        r['on'][back]=0.;r['over'][back]=0.
                    self.rows[w,name,s.id] = r
            for name, p in rounded(M, w).items():
                for s in self.good: self.rows[w, name, s.id] = self._round(M.place(w, p, [np.array(p['axis'][0]) * (1 - t) + np.array(p['axis'][1]) * t for t in (0, .25, .5, .75, 1)]), p['radius'], s)

    def _round(self, P, radius, s):
        """a shin, a forearm, the back: it touches along the line of its lowest points"""
        q = s.into(self.M, P) - radius * s.n; h = s.height(q); on = s.inside(q) >= 0; touch = on & (np.abs(h) <= TOUCH) & np.isfinite(h)
        return dict(points=q, height=h, low=h.min(1), over=np.where(touch.any(1), on.mean(1), 0.), on=touch.mean(1), outline={int(k): q[k][touch[k]] for k in np.flatnonzero(touch.any(1))}, known=np.isfinite(h).all(1))

    def _measure(self, P, s):
        M = self.M; q = s.into(M, P); h = s.height(q); on, over = np.zeros(M.n), np.zeros(M.n); outline, rest = {}, {}; full = area_of(q[np.isfinite(q).all((1, 2))][0]) if np.isfinite(q).all((1, 2)).any() else 1.
        low = h.min(1)
        for k in np.flatnonzero((low <= TOUCH) & (low >= -.05) & np.isfinite(h).all(1)):
            c = q[k]
            for p, e in zip(s.points, s.edges): c = clip(c, -e, -e @ p) if len(c) else c
            if len(c) < 3: continue
            over[k] = area_of(c) / full
            if s.object in self.solids:
                # Contact is a finite shallow band, not the entire negative
                # halfspace of a solid face. SUP-02 still detects deeper overlap.
                c=clip(c,-s.n,-s.points[0]@s.n+SINK+2*M.q)
            c = clip(c, s.n, s.points[0] @ s.n + TOUCH)      # over the surface; then the part of it that is down
            if len(c): on[k] = area_of(c) / full; outline[int(k)] = c - np.outer(s.height(c), s.n); near = clip(c, s.n, s.points[0] @ s.n + RESTS); rest[int(k)] = near if len(near) else c
        return dict(points=q, height=h, low=low, over=over, on=on, outline=outline, rest=rest, known=np.isfinite(h).all(1))

    def down(self, w, name, sid): r = self.rows.get((w, name, sid)); m = np.zeros(self.M.n, bool); m[list(r['outline'])] = True; return m
    def loose(self, w):
        """[(first, last, patch, surface)] of contacts that no claim names, the samples they fill, and whether everything could be measured.
        A claim answers for its own patch on its own surface, and for another patch of the same part only while what touches lies inside the claimed one"""
        if w in self._loose: return self._loose[w]
        M = self.M; pad = steps(M, SLACK); live = {}; found = []; mask = np.zeros(M.n, bool); seen = M.need[w].copy()
        for c, a, b in ground_claims(M):
            if a.get('actor') == w and not grasp.times(M, c)[0]: h = c['i']['hold']; live.setdefault((a.get('patch'), str(b.get('surface'))), np.zeros(M.n, bool))[max(0, h[0] - pad):h[1] + pad + 1] = True
        for (who, patch, sid), r in self.rows.items():
            if who != w: continue
            down = self.down(w, patch, sid); told = live.get((patch, sid), np.zeros(M.n, bool)).copy(); seen &= r['known']; part = part_of(M, w, patch)
            for (other, on), m in live.items():
                p = M.patch(w, other)
                if on != sid or other == patch or not p or limb(p['part']) != limb(part): continue
                m = m & self.down(w, other, sid); same = p['part'] == part
                if same and (patch.startswith('part ') or nested(M.patch(w, patch), p) == 'inside'): told |= m
                else: told[[k for k in np.flatnonzero(m & down & ~told) if within(r.get('rest',r['outline'])[k], self.rows[w, other, sid]['points'][k], next(s for s in self.good if s.id == sid).n, .003 if same else BRIM)]] = True
            low = r['low'] <= RESTS; new = [(a, b, patch, sid) for a, b in runs(down & low & ~told)] + [(a, b, patch + ' (just above)', sid) for a, b in runs(down & ~low & ~told) if b - a > 2 * pad]; found += new
            for a, b, _, _ in new: mask[a:b + 1] = True
        self._loose[w] = found, mask, seen; return self._loose[w]
    def world(self, s, k, pts): R, p = s.at(self.M, s.R)[k], s.at(self.M, s.p)[k]; return pts @ R.T + p


def within(P, Q, n, room=.003):
    """does every point of P lie inside the convex outline Q, seen along n"""
    e = np.roll(Q, -1, 0) - Q; k = np.cross(n, e); k = k / np.maximum(1e-9, norm(k))[:, None]; k = k * np.sign(dot(Q.mean(0) - Q, k))[:, None]
    return bool(np.min([(P - q) @ v for q, v in zip(Q, k)]) >= -room)
def nested(p, q):
    """how patch p lies against patch q of the same limb: 'inside', 'apart' or 'partly'"""
    P, Q, n = np.array(p['points'], float), np.array(q['points'], float), np.array(q['normal'], float)
    if p['joint'] != q['joint'] or np.abs((P - Q[0]) @ n).max() > SINK: return 'apart'
    if within(P, Q, n): return 'inside'
    e = np.roll(Q, -1, 0) - Q; k = np.cross(n, e); k = k * np.sign(dot(Q.mean(0) - Q, k))[:, None]
    for a, v in zip(Q, k): P = clip(P, -v, -v @ a) if len(P) else P
    return 'partly' if len(P) > 2 and area_of(P) > 1e-4 else 'apart'
def limb(part): return str(part).replace('toes', 'foot') if str(part)[1:] in ('foot', 'toes') else str(part)      # the toes bend off the foot
def part_of(M, w, name): return name[5:] if name.startswith('part ') else M.patch(w, name)['part']
def ground_claims(M): return [(c, c[x], c[y]) for c in M.contacts for x, y in ('ab', 'ba') if 'actor' in (c.get(x) or {}) and 'object' in (c.get(y) or {})]


# ---- rules -------------------------------------------------------------------------------------------------------------------
def shapes(M, K):
    exp = 'a surface is planar and convex, has area, and sits on an object with a transform'
    out=[finding(M, 'SUP-01', 'FAIL' if s.why else 'PASS', s.id, exp, '; '.join(s.why) or f'{len(s.points)} edges, {s.area:.2f} m2', [s.id], [s.id], 'surface', source='surfaces') for s in K.surfaces]
    out += [finding(M,'SUP-01','FAIL',obj,'a rigid held prop has independently validated closed convex boundary',why,[],[obj],'surface') for obj,why in K.solid_problems.items()]
    return out or [finding(M, 'SUP-01', 'NEEDS REVIEW', 'all', exp, 'the movement has no surfaces: nothing can stand on anything', [], ['surfaces'], 'surface')]


def sinking(M, K):
    """a point sinks when it goes from above to below INSIDE the outline. One that comes from beyond an edge is under the surface, not in it."""
    R = []; exp = f'no joint and no patch goes more than {SINK * 1000:g} mm through a surface (MOV-01)'
    for w in M.actors:
        P = {j: p[:, None] for j, p in M.X[w].items()}; flat = {k: p for k, p in (M.skeleton[w].patches if w in M.skeleton else {}).items()}; P.update({f'patch {k}': M.place(w, p, p['points']) for k, p in flat.items()}); round_ = rounded(M, w); P.update({k: M.place(w, p, p['axis']) for k, p in round_.items()}); found = []; seen = M.need[w].copy()
        for name, p in P.items():
            seen &= np.isfinite(p).all((1, 2))
            for s in K.good:
                if s.object in K.solids:continue # checked as a finite volume below
                q = s.into(M, p); h = s.height(q) - round_.get(name, {}).get('radius', 0.); i = s.inside(q)
                for c in range(h.shape[1]):
                    for a, b in runs(h[:, c] < -SINK - 2 * M.q):
                        if i[a, c] > .002 and (a > 0 or h[a, c] > -.3): deep = float(-h[a:b + 1, c][i[a:b + 1, c] > 0].min()); found.append((deep, name, s.id, a, b))
        # Certified closed solids: measure actual entire body patches,
        # segment capsules and points against finite geometry. A point beyond
        # the opposite face is outside, not penetrating an infinite plane.
        for obj,solid in K.solids.items():
            face=solid.faces[0];margin=SINK+2*M.q
            geometry={name:(p,None) for name,p in P.items() if name not in round_}
            sk=M.skeleton.get(w)
            if sk:
                for name,part in sk.parts.items():
                    p=M.part(w,name)
                    if p and p.get('radius',0)>0:geometry['capsule '+name]=(M.place(w,p,p['axis']),float(p['radius']))
            for name,(track,radius) in geometry.items():
                q=face.into(M,track);finite=np.isfinite(q).all((1,2));seen &= finite
                r=radius or 0.;possible=finite & (q.max(1)>=solid.lo-r).all(1) & (q.min(1)<=solid.hi+r).all(1)
                hit=np.zeros(M.n,bool)
                for k in np.flatnonzero(possible):
                    if radius is not None:hit[k]=solid.capsule_hits(q[k,0],q[k,-1],radius,margin)
                    elif len(q[k])==1:hit[k]=bool(np.max(q[k,0]@solid.normals.T-solid.offsets)<-margin)
                    else:hit[k]=solid.patch_depth(q[k],margin)
                for a,b in runs(hit):found.append((margin,name,obj,a,b))
        found.sort(reverse=True)
        R.append(finding(M, 'SUP-02', 'FAIL' if found else 'PASS', w, exp, ', '.join(f'{n} at least {d * 100:.1f} cm into {s}, samples {a} to {b}' for d, n, s, a, b in found[:4]) + (f' and {len(found) - 4} more' if len(found) > 4 else '') if found else f'{len(P)} joints and patches against {len(K.good)} surfaces', seen if flat and K.good else None, M.need[w], at=(min(f[3] for f in found), max(f[4] for f in found)) if found else None))
    return R


def claims(M, K):
    """SUP-03, SUP-05, SUP-06 for each claimed contact with a surface"""
    R = []; ids = {s.id: s for s in K.surfaces}; exp = 'the claimed patch lies on the claimed surface in every sample of its hold'
    for c, a, b in ground_claims(M):
        w, n, e = a.get('actor'), str(c.get('id') or '?'), f"{a.get('actor')}|{b.get('surface')}"; bad, i = grasp.times(M, c); s = ids.get(str(b.get('surface'))); p = M.patch(w, a.get('patch'))
        bad = bad or (f'{w!r} is not in the movement' if w not in M.actors else '') or (f"surface {b.get('surface')!r} is not in the movement" if s is None else '') or (f"it is on object {s.object}, not {b.get('object')}" if s.object != b.get('object') else '') or (f"mode {c.get('mode')!r}" if c.get('mode') not in ('plant', 'slide', 'grip', 'touch', 'rest') else '') or ('no reason is given' if not str(c.get('reason') or '').strip() and c.get('mode') != 'slide' else '')
        if not bad and w in M.skeleton and (p.get('part') != a.get('part') if p else any(q['part'] == a.get('part') for q in M.skeleton[w].patches.values())): bad = f"{w} has no patch {a.get('patch')!r} on {a.get('part')!r}"
        if not bad and s.why: bad = f'surface {s.id} is not usable'
        twin = [d for d, x, y in ground_claims(M) if d is not c and (x.get('actor'), x.get('patch'), str(y.get('surface'))) == (w, a.get('patch'), str(b.get('surface'))) and not grasp.times(M, d)[0] and i is not None and d['i']['hold'][0] <= i[-1] and i[0] <= d['i']['hold'][1]]
        if not bad and twin: bad = f"{twin[0].get('id')} claims the same contact at the same time"
        if bad: R.append(finding(M, 'SUP-03', 'FAIL', e, exp, bad, [], [n], 'contact')); continue
        need = grasp.only(M, i); row = K.rows.get((w, a.get('patch'), s.id))
        if row is None: R += [finding(M, r, 'NEEDS REVIEW', e, exp, 'the skeleton file gives no flat patch for this contact', None, need, about=n) for r in ('SUP-03', 'SUP-06' if c['mode'] == 'slide' else 'SUP-05')]; continue
        if b.get('patch') not in (None, 'whole', s.id): R.append(finding(M, 'SUP-03', 'NEEDS REVIEW', e, exp, f"no file describes patch {b['patch']!r} of the surface: judged against the whole surface", None, need, about=n + ' patch'))
        faces = row.get('normal_dot',np.full(M.n,np.nan))
        reversed_ = i[np.isfinite(faces[i]) & (faces[i]>1e-6)] if c['mode'] in ('plant','rest','slide') or s.object in K.solids else np.array([],int)
        if reversed_.size:
            R.append(finding(M,'SUP-03','FAIL',e,'bearing patch and support surface face toward each other',
                             f'{n}: patch outward normal points along support normal at {reversed_.size} samples, first {reversed_[0]}',
                             grasp.only(M,i[np.isfinite(faces[i])]),need,at=(reversed_[0],reversed_[-1]),about=n+' opposing normal'))
        if c.get('contact_kind')=='grasp_transition':
            # Named exact close/open lifecycle, finite shallow digital or
            # palm proximity, no actual grasp/pressure/weight claim.
            parent=next((d for d in M.contacts if d.get('id')==c.get('contact_parent')),None)
            rec=(M.data.get('supported_grips') or {}).get(c.get('contact_parent'))
            ok=np.zeros(M.n,bool)
            if parent and isinstance(rec,dict) and parent.get('mode')=='grip' and c.get('mode')=='touch' and (c.get('load') or {}).get('claim') is None:
                side=rec.get('side');life=rec.get('close_i') if c.get('phase')=='close' else rec.get('open_i') if c.get('phase')=='open' else None
                if side in ('L','R') and a['patch'] in [side+'palm']+[side+f+'_pad' for f in ('thumb','index','middle','ring','little')] and parent['a']['actor']==w and parent['b']['object']==s.object and rec.get('actor')==w and rec.get('object')==s.object and T.span(life) and life[1]<M.n:
                    ok[life[0]:life[1]+1]=True
                    hold=parent['i']['hold'];ok[hold[0]:hold[1]+1]=False
                    ok &= K.down(w,a['patch'],s.id) & (row['on']>0) & (row['normal_dot']< -1e-6) & row['known']
            miss=i[~ok[i]]
            R.append(finding(M,'SUP-03','FAIL' if miss.size else 'PASS',e,'measured finite nonbearing transitional contact only during exact fitted grip close/open',f'{miss.size} samples lack justified transitional contact' if miss.size else f'{len(i)} measured shallow transition samples; no grip or force credit',need,need,at=(int(miss[0]),int(miss[-1])) if miss.size else None,about=n+' transition'))
            # Transitional contacts may slide as fingers close/open. No
            # planted-patch witness is claimed. F3 temporal and solid
            # penetration are independently evaluated throughout.
            continue
        if c.get('contact_kind')=='foot_roll_transition':
            from motion.foot_roll import validate_transition
            try:validate_transition(M,K,c);ok=True;why='measured same-foot nonbearing roll adjacency to exact planted toe pivot; no load credit'
            except (ValueError,TypeError,KeyError,IndexError,StopIteration,ArithmeticError) as exc:ok=False;why=str(exc)
            R.append(finding(M,'SUP-03','PASS' if ok else 'FAIL',e,'exact measured heel-off/toe anchored nonbearing rolling contact',why,need,need,about=n+' foot roll transition'))
            continue
        if c.get('contact_kind')=='edge_brush':
            # An independently measured small secondary material subpatch is
            # not a planted/gripping load-bearing contact. It does not make
            # a weak primary contact pass or contribute a second finger.
            # Require adjacent shared edge, same patch, exact concurrent
            # primary contact and no claimed pressure/weight.
            valid=np.zeros(M.n,bool)
            if c.get('mode')=='touch' and s.object in K.solids and (c.get('load') or {}).get('claim') is None:
                vertices={tuple(np.round(v,6)) for v in s.points}
                for parent,x,y in ground_claims(M):
                    if parent is c or parent.get('mode') not in ('grip','touch') or parent.get('contact_kind') is not None or x.get('actor')!=w or x.get('patch')!=a['patch'] or y.get('object')!=s.object or y.get('surface')==s.id:continue
                    other=ids.get(y['surface']);r2=K.rows.get((w,a['patch'],y['surface']))
                    if other is None or r2 is None or len(vertices&{tuple(np.round(v,6)) for v in other.points})<2:continue
                    err,ticks=grasp.times(M,parent)
                    if err:continue
                    live=np.zeros(M.n,bool);live[ticks]=True
                    valid |= live & (r2['on']>=ON[0]) & (r2['normal_dot']< -1e-6) & r2['known']
                valid &= K.down(w,a['patch'],s.id) & (row['on']>0) & (row['on']<ON[0]) & (row['normal_dot']< -1e-6) & row['known']
            miss=i[~valid[i]]
            R.append(finding(M,'SUP-03','FAIL' if miss.size else 'PASS',e,'nonbearing adjacent edge subpatch is actual shallow contact and backed by same patch primary contact; zero load and grip credit',f'{miss.size} samples lack measured adjunct edge contact' if miss.size else f'{len(i)} measured adjacent shallow contact samples, no bearing credit',need,need,at=(int(miss[0]),int(miss[-1])) if miss.size else None,about=n+' edge brush'))
            R+=planted(M,K,c,w,s,row,i,e,n)
            continue
        if c.get('contact_kind') is not None:
            R.append(finding(M,'SUP-03','FAIL',e,exp,'unsupported typed material contact kind',[],[n],'contact',about=n));continue
        down = K.down(w, a['patch'], s.id); off = i[~down[i] & row['known'][i]]; on, over = float(row['on'][i].min()), float(row['over'][i].min()); k = int(off[0]) if off.size else 0
        text = f'{off.size} of {i.size} samples do not touch; at sample {k} the patch is {row["low"][k] * 100:.1f} cm from the plane and {row["over"][k] * 100:.0f} percent over the surface' if off.size else f'down in all {i.size} samples, at least {over * 100:.0f} percent of the patch over the surface and {on * 100:.0f} percent of it touching'
        R.append(finding(M, 'SUP-03', 'FAIL' if off.size or min(on, over) < ON[0] else 'NEEDS REVIEW' if min(on, over) < ON[1] else 'PASS', e, exp + f'; {ON[0]:.0%} of it or more is over the surface, and as much is within {TOUCH * 1000:g} mm of it', text, need & row['known'], need, at=(off[0], off[-1]) if off.size else None, about=n))
        R += (slide if c['mode'] == 'slide' else planted)(M, K, c, w, s, row, i, e, n)
    return R


def solid_grips(M,K):
    """A declared rigid power grip must contain a real palm and opposing
    digital contacts owned by the same hand, not a rigid transform alone.
    Finger pressure, material friction, and muscle strength must be sourced
    separately; geometry alone never establishes the ability to carry load.
    Other grip patterns (hook/pinch/tool handles) need a typed model."""
    R=[]
    for grip,a,b in ground_claims(M):
        if grip.get('mode')!='grip' or b['object'] not in K.solids:continue
        who=a['actor'];obj=b['object'];bad,i=grasp.times(M,grip)
        side=str(a.get('part',''))[:1];n=str(grip.get('id'));entity=f'{who}|{obj}'
        if bad or side not in ('L','R') or a.get('part')!=side+'hand' or a.get('patch')!=side+'palm':
            R.append(finding(M,'SUP-03','FAIL',entity,'one exact anatomical grip hand and palm',bad or 'wrong palm, side or part',[],[n],'contact',about=n+' material grip'));continue
        masks={}; normals={}
        for name in ('thumb','index','middle','ring','little'):
            patch=side+name+'_pad';contacts=[]
            for c,x,y in ground_claims(M):
                if c.get('mode')!='touch' or c.get('contact_kind') is not None or x.get('actor')!=who or x.get('patch')!=patch or y.get('object')!=obj:continue
                z=K.rows.get((who,patch,y['surface']));p=M.patch(who,patch);face=next((f for f in K.solids[obj].faces if f.id==y['surface']),None)
                err,ticks=grasp.times(M,c);load=(c.get('load') or {}).get('claim')
                if err or z is None or p is None or x.get('part')!=p['part'] or face is None or load is not None:continue
                keep=np.zeros(M.n,bool);keep[ticks]=True
                keep &= (z['on']>=ON[0]) & (z['normal_dot']< -1e-6) & z['known']
                contacts.append((keep,face.up(M)))
            masks[name]=np.any([m for m,_ in contacts] or [np.zeros(M.n,bool)],axis=0)
            normals[name]=contacts
        # Thumb and at least two other digits must have geometrically
        # opposing material normals at the same native tick. A palm-only
        # transform, same-side duplicated claims, or spare hand cannot pass.
        opposite=np.zeros(M.n,int)
        for f in ('index','middle','ring','little'):
            ok=np.zeros(M.n,bool)
            for m,nrm in normals['thumb']:
                for mf,nf in normals[f]:ok|=m&mf&(dot(nrm,nf)<-.25)
            opposite+=ok
        miss=i[~masks['thumb'][i] | (opposite[i]<2)]
        exp='closed rigid grip has a real thumb and at least two opposing other digit pads from the named hand, on exact finite material faces'
        R.append(finding(M,'SUP-03','FAIL' if miss.size else 'PASS',entity,exp,
             f'{miss.size} native samples lack measured opposing digital contacts' if miss.size else f'{len(i)} native samples with measured opposing digit contact',
             grasp.only(M,i),grasp.only(M,i),at=(int(miss[0]),int(miss[-1])) if miss.size else None,about=n+' material grip'))
        R.append(finding(M,'SUP-11','NEEDS REVIEW',entity,'grip force, friction and pressure calibrated at the actual material contact',
             'rigid grip geometry cannot establish normal pressure, friction, tissue compliance or force capacity; exact independent calibration not supplied',None,grasp.only(M,i),about=n+' prop wrench',kind='proxy'))
        R[-1].update(calibration_lane='rigid-prop-pressure',calibration_contact=n)
    return R


def supported_material_lifecycle(M,K):
    """Verify supported acquisition/release against actual native geometry.
    Object remains static on finite authored support; no grip load is inferred.
    Source records alone cannot prove closing/opening."""
    R=[];rows=M.data.get('supported_grips') or {}
    if not isinstance(rows,dict):return [finding(M,'SUP-03','FAIL','all','typed supported prop lifecycle','invalid lifecycle records')]
    expected={c['id']:(c,a,b) for c,a,b in ground_claims(M) if c.get('mode')=='grip' and b['object'] in K.solids and c['i'].get('approach') is not None}
    for n in set(expected)|set(rows):
        if n not in expected or n not in rows:
            R.append(finding(M,'SUP-03','FAIL',n,'one exact supported acquisition lifecycle per acquired rigid grip','missing or extra lifecycle record'));continue
        c,a,b=expected[n];r=rows[n];who=a['actor'];obj=b['object'];entity=f'{who}|{obj}';need=M.need.get(who,np.zeros(M.n,bool))
        def say(verdict,text):
            return finding(M,'SUP-03',verdict,entity,'native fitted stationary supported rigid grip acquisition and release',text,need,need,about=n+' lifecycle')
        try:
            side=r['side'];hold=c['i']['hold'];close=r['close_i'];open_=r['open_i'];release=c['i'].get('release')
            if r['actor']!=who or r['object']!=obj or side not in ('L','R') or a['part']!=side+'hand' or r['hold']!=[hold[0],None if hold[1]==M.n-1 else hold[1]] or r['release']!=release or not T.span(close) or close[1]!=hold[0] or close[1]>=M.n or close[0]<c['i']['approach'] or (close[1]-close[0])/M.hz<.1:
                raise ValueError('lifecycle identity/timing differs from actual native grip')
            if release is not None and (not T.span(open_) or open_[0]!=hold[1] or open_[1]>=M.n or (open_[1]-open_[0])/M.hz<.1):raise ValueError('release opening not a complete native interval')
            if release is None and open_ is not None:raise ValueError('opening without release')
            support_id=r['support']['surface'];states=[];transport=r.get('transport')
            if hold[0]>0:states.append(dict(i=[0,hold[0]-1],holder=None,hand=None,support=support_id))
            if transport:
                lift=transport['phases']['raise'][0];touch=transport['phases']['lower'][1];dest=transport['destination_surface']
                states.append(dict(i=[hold[0],lift],holder=who,hand=side,support=support_id))
                if touch>lift+1:states.append(dict(i=[lift+1,touch-1],holder=who,hand=side,support=None))
                states.append(dict(i=[touch,hold[1]],holder=who,hand=side,support=dest))
            else:states.append(dict(i=hold,holder=who,hand=side,support=support_id));dest=support_id
            if hold[1]<M.n-1:states.append(dict(i=[hold[1]+1,M.n-1],holder=None,hand=None,support=dest))
            if M.data['things'][obj].get('grip_state')!=states:raise ValueError('actual physical actor grip state differs from exact material contact lifecycle')
            events=M.data['things'][obj].get('events') or []
            required=[dict(kind='grasp_acquired',i=hold[0],actor=who,hand=side,support=support_id)]
            if release is not None:required.append(dict(kind='grasp_released',i=release,actor=who,hand=side,support=dest))
            if any(e not in events for e in required):raise ValueError('actual actor grip acquisition/release event missing')
            o=next(q for q in M.data['objects'] if q['id']==obj)
            if not transport and (o['static'] is not True or len(o['transforms'])!=1):raise ValueError('supported prop moved; dynamic lift/drop unsupported')
            support=r['support'];surf=next(x for x in K.good if x.id==support['surface'])
            f=next(x for x in K.solids[obj].faces if x.id==b['surface'])
            if len(surf.p)!=1 or np.linalg.norm(surf.up(M)[0]-[0.,1.,0.])>1e-6 or f.id!=f"{obj}_side{support['face']}":raise ValueError('supported prop surface/face differs')
            relation=support.get('source_relation')
            if relation is not None and (not isinstance(relation,dict) or relation.get('format') not in ('supported-reach-source-1','supported-lift-source-1','supported-loaded-turn-source-1') or relation.get('actor')!=who or relation.get('target')!=obj or relation.get('support',relation.get('source_support'))!=surf.object or relation.get('hand')!=side+'hand' or relation.get('grip')!=c['id'].removeprefix('grip_')):
                raise ValueError('native material identity differs from exact source relation')
            if relation is not None and relation.get('format')=='supported-loaded-turn-source-1' and (not transport or 'angular' not in transport):raise ValueError('source loaded turn requires actual angular native proof')
            if relation is not None:
                authored=(M.data.get('state') or {}).get(who) or []
                for key,verb,interval in (('reach','reach',[c['i']['approach'],c['i']['approach']]),('grip','grab',close),('release','release',open_)):
                    if interval is None:continue
                    matching=[v for v in authored if v.get('request')==relation.get(key) and v.get('action')==verb and T.span(v.get('i')) and v['i'][0]<=interval[0]<=interval[1]<=v['i'][1]]
                    if len(matching)!=1:raise ValueError('native action state does not cover exact source '+key+' interval')
            bases=[q for q in K.solids[obj].faces if np.linalg.norm(q.up(M)[0]+[0.,1.,0.])<1e-6]
            if len(bases)!=1:raise ValueError('prop has no exact downward base')
            base=bases[0];vertices=base.points@base.R[0].T+base.p[0];q=(vertices-surf.p[0])@surf.R[0]
            if np.max(np.abs(surf.height(q)))>.001+2*M.q:raise ValueError('prop base does not lie on actual support plane')
            overlap=q
            for p,e in zip(surf.points,surf.edges):overlap=clip(overlap,-e,-e@p)
            if area_of(overlap)<.5*area_of(q):raise ValueError('prop lacks finite half-base support')
            # Real local digit movement, not a declared closure value.
            sk=M.skeleton[who];names=[side+f+str(k) for f in ('index','middle','ring','little') for k in (1,2,3)]
            def curl(i):
                local=M.data['samples'][i]['actors'][who]['local']
                sys.path.insert(0,str(HERE.parent/'character'))
                import skeleton as Anatomy
                return np.array([Anatomy.movements(j,Anatomy.from_quaternion(local[j]))[0]['flex'] for j in names]).reshape(4,3).sum(1)
            if np.count_nonzero(curl(close[1])-curl(close[0])>=20)<2:raise ValueError('actual fingers did not close around material')
            palm=M.patch(who,side+'palm');P=M.place(who,palm,[np.mean(palm['points'],axis=0)])[:,0];q=f.into(M,P[:,None])[:,0];h=f.height(q)
            if h[close[0]]-h[close[1]]<.015 or abs(h[close[1]])>.006:raise ValueError('actual palm approaches neither named material face nor finite final distance')
            speed=norm(np.diff(P,axis=0))*M.hz
            approach=int(c['i']['approach']);arrive=close[1]-1
            if (close[1]-approach)/M.hz<grasp.APPROACH or speed[arrive]>grasp.ARRIVE or speed[arrive]>max(.01,float(speed[approach:close[1]].max())*.5):
                raise ValueError('actual palm did not slow for supported material acquisition')
            if open_ is not None and float(speed[open_[0]:open_[1]].max())>grasp.LEAVE:raise ValueError('actual supported release exceeds hand withdrawal speed limit')
            if open_ is not None:
                if np.count_nonzero(curl(open_[0])-curl(open_[1])>=20)<2 or h[open_[1]]-h[open_[0]]<.015:raise ValueError('actual fingers/hand do not withdraw from named material')
            if transport:
                import prop_transport_gate as PTG
                result=PTG.verify(M,K,c,r,support=sys.modules[__name__])
                R.append(say('PASS',f"coupled actual prop/holder native wrench feasible at {result['ticks']} ticks; hand max {result['max_hand_force_N']:.3f} N"))
                R.append(finding(M,'SUP-11','NEEDS REVIEW',entity,'independent real material/hand and angular momentum calibration','numeric bounded wrench witness only; calibrated source authority and full articulated angular dynamics not independently established',None,need,about=n+' transport force authority',kind='proxy'))
                R[-1].update(calibration_lane='straight-transport-angular',calibration_contact=n)
            else:R.append(say('PASS','static supported base, actual approach/close'+(' and opening/withdrawal' if open_ else '')+' measured from native joints; no force claimed'))
        except (ValueError,TypeError,KeyError,StopIteration,AttributeError) as exc:R.append(say('FAIL',str(exc)))
    return R


def moves(M, s, row, i):
    """(samples, points, 3) of a patch along the surface, not-a-number for corners that are up"""
    q = row['points'][i]; q = q - s.height(q)[..., None] * s.n; return np.where((np.abs(row['height'][i]) <= TOUCH)[..., None], q, np.nan)


def quiet_max(v): return np.where(np.isfinite(v).any(1), np.nanmax(np.where(np.isfinite(v), v, -1.), 1), np.nan)


def landed(M, K, c, w, patch, sid, start):
    """the first sample of a plant. Claims that follow each other on the same patch and surface are one plant: cutting a slow slide into short plants does not hide it."""
    pad = steps(M, SLACK); again = True
    surfaces={s.id:s for s in K.good};ref=surfaces.get(sid)
    while again:
        again = False
        for d, a, b in ground_claims(M):
            other=surfaces.get(str(b.get('surface')))
            # Multiple coplanar patches of the SAME object share local axes.
            # A contiguous transfer of the very same patch is not a new plant;
            # crossing a bookkeeping tile boundary cannot reset drift. A real
            # gap, change of object or plane is not silently merged.
            same_plane=(ref is not None and other is not None and ref.object==other.object and
                        np.linalg.norm(ref.n-other.n)<1e-6 and abs((ref.points[0]-other.points[0])@ref.n)<SINK)
            contiguous_pad=pad if str(b.get('surface'))==sid else 0
            if d is not c and d.get('mode') != 'slide' and d.get('contact_kind') not in ('grasp_transition','foot_roll_transition') and a.get('actor') == w and a.get('patch') == patch and same_plane and not grasp.times(M,d)[0]:
                h = d['i']['hold']
                if h[0] < start <= h[1] + 1 + contiguous_pad: start = h[0]; again = True
    return start


def planted(M, K, c, w, s, row, i, e, n):
    mine = grasp.only(M, i); i = np.arange(landed(M, K, c, w, c['a' if c['a'].get('actor') == w else 'b']['patch'], s.id, int(i[0])), i[-1] + 1); q = moves(M, s, row, i); first = np.array([q[np.flatnonzero(np.isfinite(q[:, k, 0]))[0], k] if np.isfinite(q[:, k, 0]).any() else [np.nan] * 3 for k in range(q.shape[1])])
    tracks = {f'{n}: drift from where it landed': (quiet_max(norm(q - first)), *DRIFT, i[0])}
    if i.size > 1: tracks[f'{n}: speed along the ground'] = (np.concatenate([[0.], quiet_max(np.maximum(0, norm(np.diff(q, axis=0)) - 2 * M.q))]) * M.hz / CREEP * DRIFT[0], DRIFT[0], DRIFT[0], i[0])
    if i.size > 1: tracks[f'{n}: speed along the ground'][0][0] = 0. if np.isfinite(q[0]).any() else np.nan
    return judge(M, 'SUP-05', e, tracks, f'a planted patch stays within {DRIFT[0] * 100:g} cm of where it landed for the whole contact, and under {CREEP:.2f} m/s (shown here on the same scale: {DRIFT[0]:g} = {CREEP:.2f} m/s)', 'm', mine)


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
    R = []; exp = f'nothing lies within {RESTS * 1000:g} mm of a surface unless a claim names that patch and that surface (with {SLACK:g} s for landing and lifting)'
    for w in M.actors:
        found, _, seen = K.loose(w); have = any(k[0] == w for k in K.rows)
        R.append(finding(M, 'SUP-04', 'FAIL' if found else 'PASS', w, exp, 'not claimed: ' + ', '.join(f'{p} on {s}, samples {a} to {b}' for a, b, p, s in found[:5]) if found else 'every contact is claimed', seen if have else None, M.need[w], at=(min(f[0] for f in found), max(f[1] for f in found)) if found else None))
    return R


class Units:
    """Who carries whom. People joined by a hold that is PROVEN to carry load are one body for a while; everyone else stands alone.
    While a hold is neither proven nor refused, nothing is known about the forces on either of them: `unsure`."""
    def __init__(self, M, K):
        self.M = M; self.K = K; self.com = {w: mass_centre(lambda j, w=w: M.joint(w, j)) for w in M.actors}; H = grasp.holds(M)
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
        """path of the common centre of mass. Joined people have known masses, or their hold would not be proven"""
        if len(g) == 1: return self.com[g[0]]
        m = np.array([self.M.skeleton[w].mass for w in g], float); return sum(x * self.com[w] for x, w in zip(m, g)) / m.sum()
    def unsure(self, g): return np.any([self.M.unproven[w] for w in g], 0)

    def under(self, g):
        """for every sample the contacts that can carry weight: [(surface, outline in the world)], and whether every patch could be measured"""
        out = [[] for _ in range(self.M.n)]; known = np.ones(self.M.n, bool)
        # A self-held, otherwise unsupported object cannot serve as the
        # holder's external ground. A separate verified prop/world support
        # model would be needed before crediting its upward surfaces.
        carried={}
        for c,a,b in ground_claims(self.M):
            if c.get('mode')=='grip' and b['object'] in self.K.solids:
                bad,i=grasp.times(self.M,c)
                if not bad:carried.setdefault(b['object'],np.zeros(self.M.n,bool))[i]=True
        for w in g:
            mine = [(k, r) for k, r in self.K.rows.items() if k[0] == w]; known &= bool(mine)
            for (_, patch, sid), r in mine:
                s = next(x for x in self.K.good if x.id == sid); up = s.up(self.M)[:, 1]; known &= r['known']
                for k, pts in r['outline'].items():
                    if up[k] > .3 and not (s.object in carried and carried[s.object][k]): out[k].append((s, pts))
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


def forces(M, K, U):
    """SUP-07, SUP-08, SUP-09 for everyone, alone or joined by proven holds"""
    R = []
    for g, a, b in U.stretches:
        e = '|'.join(g); need = np.zeros(M.n, bool); need[a:b] = True; C = U.centre(g); under, known = U.under(g); up = np.array([bool(x) for x in under]); known = known & np.isfinite(C).all(1) & ~U.unsure(g)
        note = '; what the hold carries is not proven' if (U.unsure(g) & need).any() else ''
        R += flight(M, e, C, need, up, known, note) + standing(M, e, C, need, up, known, under, hand_on_object(M, g), note)
    return R


def hand_on_object(M, g):
    """a hand that holds on to a thing can pull; the kernel's contacts can only push"""
    m = np.zeros(M.n, bool)
    for c, a, b in ground_claims(M):
        if c.get('mode') == 'grip' and a.get('actor') in g and not grasp.times(M, c)[0]: m[c['i']['hold'][0]:c['i']['hold'][1] + 1] = True
    return m


def free_fall(M, C, a, b):
    """(vertical, sideways) acceleration of the best curve through samples a to b, and how far each may be from the truth. That depends on the
    seconds between a and b, not on the number of samples"""
    if b - a < 3: return 0., 0., math.inf
    t = (np.arange(a, b + 1) - (a + b) / 2) / M.hz; f = np.polyfit(t, C[a:b + 1], 2)[0] * 2; return f[1], float(np.hypot(f[0], f[2])), 8 * (SAG + M.q) / (t[-1] - t[0])**2


def flight(M, e, C, need, up, known, note):
    """A stretch is a fall when it differs from one by FALL at most and is long enough to know that within FALL. It is a fault when it differs by more than
    both together. Anything between is not judged: 0.07 s is the shortest flight that can be told from slow floating, 0.04 s from standing still."""
    exp = f'with nothing measured under it a body falls at {G} m/s2, within {FALL:g}, and nothing pushes it sideways (FRC-04)'; air = need & known & ~up; bad, short, n = [], [], 0; sure = need & known & up; part = steps(M, .05); open_ = np.zeros(M.n, bool)
    for a, b in runs(air):
        n += 1; looks = {(a, b)}
        for w in (steps(M, .1), steps(M, .2)): looks |= {(k, k + w) for k in [*range(a, b - w, part), b - w]} if b - a > w else set()
        for x, y in looks:
            v, s, off = free_fall(M, C, x, y); d = max(abs(v + G), s)
            if d > FALL + off: bad.append((d, x, y, v, s))
            elif d <= FALL and off <= FALL: sure[x:y + 1] = True
            else: open_[x:y + 1] = True; short.append(((y - x) / M.hz, off))
    sure &= ~open_
    if bad:
        _, x, y, v, s = max(bad); text = f'nothing holds it from sample {min(q[1] for q in bad)} to {max(q[2] for q in bad)}: {v:+.1f} m/s2 up and {s:.1f} sideways over samples {x} to {y}'
        return [finding(M, 'SUP-07', 'FAIL', e, exp, text + note, need & known, need, at=(min(q[1] for q in bad), max(q[2] for q in bad)), kind='proxy')]
    w = steps(M, .2); long = [(a, b) for a, b in runs(air) if (b - a) / M.hz > .5 and not any(ev.get('kind') in ('fall', 'jump') and ev.get('actor') in e.split('|') and T.span(ev.get('i')) and ev['i'][0] <= a + w and ev['i'][1] >= b - w for ev in M.events)]
    text = f'in the air for {(long[0][1] - long[0][0]) / M.hz:.2f} s with no fall or jump declared' if long else f'{min(short)[0]:.3f} s in the air cannot be told from hanging still: the acceleration is only known within {min(short)[1]:.1f} m/s2' if short else f'on something in {int((up & need).sum())} samples, {n} flight(s), all free falls'
    return [finding(M, 'SUP-07', 'NEEDS REVIEW' if long or short or note else 'PASS', e, exp, text + note, sure, need, kind='proxy')]


def push_of(M, C, stand):
    """(acceleration, push of the ground in m/s2, samples of standing still for STILL s or more)"""
    acc = acceleration(M, C); v = np.gradient(C, axis=0) * M.hz; push = G + acc[:, 1]; calm = np.zeros(M.n, bool)
    for a, b in lasting(stand & (push > WEAK * G) & (norm(v) < .15) & (norm(acc) < .5), M, STILL): calm[a:b + 1] = True
    return acc, push, calm


def standing(M, e, C, need, up, known, under, held, note):
    """SUP-08 and SUP-09, over the samples with something underneath. A strong push is judged by its direction, a weak one (under WEAK of the weight) by how
    much is missing in m/s2, so that a foot that hardly touches is judged too."""
    need = need & (up | ~known); stand = need & up & known & ~held
    if not need.any(): return [finding(M, x, 'PASS', e, 'judged while something is underneath', 'never on anything', kind='proxy') for x in ('SUP-08', 'SUP-09')]
    acc, push, calm = push_of(M, C, stand); side = np.hypot(acc[:, 0], acc[:, 2]); asks = side / np.maximum(1e-6, push); works = stand & (push > WEAK * G); weak = stand & ~works; rounding = 2 * math.sqrt(3) * M.q / (steps(M, WINDOW / 2) / M.hz)**2
    mu = np.array([min([AMAX / G] + [s.mu for s, _ in x if s.mu is not None]) if x else AMAX / G for x in under]); stated = np.array([all(s.mu is not None for s, _ in x) for x in under])
    lacks = np.where(weak, np.maximum(side - mu * np.maximum(0, push), -push), 0.); slip = works & (asks > mu) | weak & (lacks > FALL); open_ = weak & ~slip & (lacks > rounding); hit = runs(slip)
    exp = f'the grip that the movement asks of the ground is no more than the surface gives, and never more than {AMAX / G:.2f} (AMAX {AMAX:g} m/s2); with less than {WEAK:.0%} of the weight on it, no more than {FALL:g} m/s2 is missing'
    k = int(np.argmax(np.where(works, asks - mu, np.where(slip, lacks, -np.inf)))); text = (f'asks for {asks[k]:.2f} of {mu[k]:.2f} at sample {k}' if works[k] else f'{lacks[k]:.1f} m/s2 that the ground cannot give at sample {k}') if (works | slip).any() else f'never more than {WEAK:.0%} of the weight on the ground'
    text += '; the surface states no friction' if (stand & ~stated).any() else ''; text += f'; {open_.sum()} samples with too little weight to tell' if open_.any() else ''
    R = [finding(M, 'SUP-09', 'FAIL' if hit else 'PASS', e, exp, text + note, stand & (stated | slip) & ~open_, need, at=(hit[0][0], hit[-1][1]) if hit else None, kind='proxy')]
    out, wrong = np.full(M.n, -1.), np.zeros(M.n, bool)
    for k in np.flatnonzero(stand & ~slip):
        P = np.concatenate([K_world(M, s, k, p) for s, p in under[k]]); level = P[:, 1].mean(); p = max(push[k], .05 * G); c = C[k] - acc[k] * (C[k, 1] - level) / p; out[k] = outside(c[[0, 2]], P[:, [0, 2]])         # where the push of the ground must act
        if weak[k]: out[k] *= p / G; wrong[k] = out[k] > TILT[0]; continue           # the same moment as this many metres at full weight
        flat = np.ptp(P[:, 1]) < .02 and all(s.up(M)[k][1] > .999 for s, _ in under[k])
        if out[k] > TILT[1] or not flat: wrong[k] = not possible(M, k, C[k], acc[k], under[k], TILT[0])
    fail = lasting(wrong, M, MOMENT); still = lasting(calm & (out > STATIC), M, STILL); look = lasting(out > TILT[1], M, MOMENT); bad = fail or still or look; brief = wrong.copy()
    for a, b in fail: brief[a:b + 1] = False
    exp = f'the ground contacts can carry this movement: the pressure point is no more than {TILT[0] * 100:g} cm outside them for {MOMENT:g} s, or {STATIC * 100:g} cm for {STILL:g} s standing still'
    k = int(np.argmax(np.where(stand, out, -np.inf))); text = f'pressure point {abs(out[k]) * 100:.1f} cm {"outside" if out[k] > 0 else "inside"} the contacts at worst, sample {k}' if stand.any() else 'nothing could be judged'; text = 'no forces at these contacts can give this movement; ' + text if fail else 'standing still over nothing; ' + text if still else text
    text += f'; out of balance for less than {MOMENT:g} s in {brief.sum()} samples' if brief.any() else ''
    return R + [finding(M, 'SUP-08', 'FAIL' if fail or still else 'NEEDS REVIEW' if look else 'PASS', e, exp, text + note, stand & ~slip & ~brief, need, at=(bad[0][0], bad[-1][1]) if bad else None, kind='proxy')]


def stopping(M, K):
    R = []; H = grasp.holds(M); exp = f'a stop from v takes v2 / 2a or more, a = {AMAX:g} m/s2 (BLK-01)'; k = steps(M, 1 / 24)
    for w in M.actors:
        C = mass_centre(lambda j: M.joint(w, j)) * [1, 0, 1]; u = np.concatenate([norm(C[k:] - C[:-k]) * M.hz / k, np.zeros(0)]); held = np.any([m for a, b, m, _ in H if w in (a, b)] or [np.zeros(M.n, bool)], 0) | M.unproven[w]; found, n = [], 0; last = 0; open_ = np.zeros(M.n, bool)
        for a, b in runs(u < .35):
            if a > last:
                p = last + int(np.argmax(u[last:a])); v, d, least = float(u[p]), float(norm(np.diff(C[p:a + k], axis=0)).sum()), float(u[p])**2 / (2 * AMAX)
                if v > .7:
                    n += 1
                    if held[p:a + 1].any(): open_[p:a + 1] = True
                    elif d < least: found.append((p, a, v, d, least))
            last = b + 1
        text = f'from {found[0][2]:.1f} m/s in {found[0][3]:.2f} m, {found[0][4]:.2f} needed' if found else f'{n} stop(s), all long enough' + ('; one while held by someone: that is not known' if open_.any() else '')
        R.append(finding(M, 'SUP-10', 'FAIL' if found else 'PASS', w, exp, text, M.need[w] & np.isfinite(C).all(1) & ~open_, M.need[w], at=(found[0][0], found[-1][1]) if found else None, kind='proxy'))
    return R


# ---- stated loads --------------------------------------------------------------------------------------------------------------
class Share:
    """Can the stated loads of all contacts of a body (or of joined bodies) give, in every sample, the force and the moment its movement needs? One block of
    unknowns for each sample: a push at every corner of every contact. All blocks are solved in one sparse linear programme."""
    def __init__(self, mass): self.mass = mass; self.blocks = []
    def add(self, k, C, acc, push, contacts, tilt):
        """contacts: [(claim, outline in the world, most it may carry)]; tilt: metres allowed for the moment that is not measured"""
        P = np.concatenate([p for _, p, _ in contacts]); self.blocks.append((k, P, np.repeat(np.arange(len(contacts)), [len(p) for _, p, _ in contacts]), contacts, max(0., push) * self.mass, -self.mass * acc[[0, 2]] * (C[1] - P[:, 1].mean()), C[[0, 2]], tilt))

    def solve(self, blocks, level, wanted=None):
        """wanted None: (missing newtons, missing moment / tilt) of each block. Otherwise the most that the contacts in `wanted` can carry together, block by block"""
        rows, cols, vals, right, ub_r, ub_c, ub_v, ub, cost, start = [], [], [], [], [], [], [], [], [], []; n = 0; unit_ = self.mass * G
        for b, (k, P, own, contacts, N, turn, C, tilt) in enumerate(blocks):
            m = len(P); start.append(n); arm = P[:, [0, 2]] - C; three = 3 * b                 # after the pushes: missing force, the moment used (x+, x-, z+, z-), missing moment
            for row, value in ((three, np.ones(m)), (three + 1, arm[:, 0]), (three + 2, arm[:, 1])): rows += [row] * m; cols += range(n, n + m); vals += value.tolist()
            rows += [three, three + 1, three + 1, three + 2, three + 2]; cols += range(n + m, n + m + 5); vals += [1., 1., -1., 1., -1.]; right += [N, turn[0], turn[1]]
            for j, (_, _, most) in enumerate(contacts): i = np.flatnonzero(own == j); ub_r += [len(ub)] * len(i); ub_c += (n + i).tolist(); ub_v += [1.] * len(i); ub.append(most)
            ub_r += [len(ub)] * 5; ub_c += range(n + m + 1, n + m + 6); ub_v += [1., 1., 1., 1., -1.]; ub.append(unit_ * tilt[level])
            if wanted is None: cost += [0.] * m + [1.] + [0.] * 4 + [10.]
            else: cost += [-1. if contacts[j][0] in wanted else 0. for j in own] + [1e3] + [0.] * 4 + [1e4]
            n += m + 6
        A = sparse.csr_matrix((vals, (rows, cols)), shape=(3 * len(blocks), n)); B = sparse.csr_matrix((ub_v, (ub_r, ub_c)), shape=(len(ub), n)); x = linprog(cost, A_ub=B, b_ub=ub, A_eq=A, b_eq=right, bounds=(0, None), method='highs')
        if x.status: raise ValueError(f'loads: {x.message}')
        out = [(x.x[s + len(b[1])], x.x[s + len(b[1]) + 5], x.x[s:s + len(b[1])][[b[3][j][0] in (wanted or ()) for j in b[2]]].sum()) for s, b in zip(start, blocks)]
        return np.array([(f / unit_ > 1e-6, t / unit_ > 1e-6) for f, t, _ in out], bool).any(1) if wanted is None else np.array([v for _, _, v in out])


def loads(M, K, U):
    """SUP-11. A stated load is the most a contact carries in its hold. Together the loads must be able to carry the body in EVERY sample, in balance; and each of
    them, and all that begin and end together, must be reachable in at least one. How a load that changes is shared over time cannot be said by one number."""
    exp = f'the loads of all contacts together carry the body in every sample, with the pressure point where the movement needs it, and each is one that its contact can reach ({ROOM:.0%} room)'; L = {}; ids = {s.id: s for s in K.good}
    for c, a, b in ground_claims(M):
        w, sid = a.get('actor'), str(b.get('surface')); row = K.rows.get((w, a.get('patch'), sid)); bad, i = grasp.times(M, c); load = c.get('load') if isinstance(c.get('load'), dict) else {}; v, u = load.get('claim'), load.get('unit')
        if bad or c.get('mode') not in ('plant', 'slide', 'grip', 'touch', 'rest'): continue
        wrong = '' if v is None else f'a load of {v!r}' if not number(v) or v < 0 else f'a load in {u!r}: N or BW is needed' if u not in ('N', 'BW') else ''
        L[len(L)] = dict(c=c, w=w, sid=sid, patch=a.get('patch'), row=row, i=i, name=str(c.get('id') or '?'), entity=f"{w}|{b.get('surface')}", value=v, unit=u, wrong=wrong, why='the load is not stated' if v is None else 'the skeleton file gives no flat patch for this contact' if row is None else '', little=[], thin=[], share=0., doubt=0., least=0., most=0.)
    for g, a, b in U.stretches:
        mine = {x: p for x, p in L.items() if p['w'] in g and p['i'][0] < b and p['i'][-1] >= a}
        if mine: weigh(M, K, U, g, a, b, mine, ids)
    R = []
    for x, p in L.items():
        if p['c'].get('mode') not in ('plant', 'slide'): continue
        n = p['name']; say = lambda v, text, done: R.append(finding(M, 'SUP-11', v, p['entity'], exp, f"{p['value']} {p['unit']} stated; {text}", [n] if done else [], [n], 'contact', at=(p['i'][0], p['i'][-1]), kind='proxy')); short = (p['i'][-1] - p['i'][0]) / M.hz < WINDOW
        span_ = f"between {p['least']:.4g} and {p['most']:.4g} N measured on the body meanwhile"
        if p['wrong']: say('FAIL', p['wrong'], True)
        elif p['little']: say('FAIL', f"at sample {p['little'][0]} the stated loads of all contacts cannot carry the body in balance ({len(p['little'])} samples); {span_}", True)
        elif p['why']:
            say('NEEDS REVIEW', p['why'], False)
            # Only actual primary sole ground load with an exact stated
            # value can later be independently remeasured by calibrated
            # distributed-contact/angular proof. Never mark generic unknown,
            # sliding, reviewed geometry or failed load rows for substitution.
            if p['c']['mode']=='plant' and p['patch'] in ('Lsole','Rsole') and number(p['value']) and p['value']>0:
                R[-1].update(calibration_lane='sole-ground-load',calibration_contact=n)
        elif p['share'] < 1 - 1e-6 and p['doubt'] < 1 - 1e-6: say('NEEDS REVIEW' if short else 'FAIL', f"the contact, or it and the ones that begin and end with it, can reach {p['doubt'] / (1 + ROOM):.0%} of that at most; {span_}" if not short else f'more than was measured, but the contact is too short to measure its force', not short)
        elif p['thin'] or p['share'] < 1 - 1e-6: say('NEEDS REVIEW', f'the pressure point must lie more than {TILT[1] * 100:g} cm outside for this', True)
        else: say('PASS', span_, True)
    return R + hold_loads(M, U)


def weigh(M, K, U, g, a, b, mine, ids):
    """fills in what each contact of these people can and must carry between samples a and b"""
    C = U.centre(g); mass = [M.skeleton[w].mass if w in M.skeleton else None for w in g]; known = None not in mass; total = sum(mass) if known else 1.; under, seen = U.under(g); stand = seen & np.array([bool(x) for x in under]); acc, push, calm = push_of(M, C, stand); grips = hand_on_object(M, g) | U.unsure(g); loose = np.any([K.loose(w)[1] for w in g], 0); S = Share(total)
    for x, p in mine.items():
        own = M.skeleton[p['w']].mass if p['w'] in M.skeleton else None; p['N'] = None if p['why'] or p['wrong'] else p['value'] * G * (own or 1.) if p['unit'] == 'BW' else p['value'] if known else None
        if p['N'] is None and not p['why'] and not p['wrong']: p['why'] = 'the load is in N and the mass of the body is not known'
    inner, partly = {x: [] for x in mine}, {x: [] for x in mine}                   # claims of one foot on one surface whose patches overlap
    for x, p in mine.items():
        for y, q in mine.items():
            P, Q = M.patch(p['w'], p['patch']), M.patch(q['w'], q['patch'])
            if (q['w'], q['sid']) != (p['w'], p['sid']) or q['patch'] == p['patch'] or not P or not Q: continue
            how = nested(P, Q)
            if how == 'inside': inner[x].append(y)
            elif how == 'partly' and nested(Q, P) != 'inside': partly[x].append(y)
    for k in range(a, b):
        here = [x for x, p in mine.items() if p['i'][0] <= k <= p['i'][-1]]
        if not here: continue
        why = 'the forces on the body are not known here' if not stand[k] or grips[k] or not np.isfinite(C[k]).all() else 'something touches the ground that no claim names' if loose[k] else ''
        why = why or next((mine[x]['why'] or mine[x]['wrong'] for x in here if mine[x]['N'] is None), '') or ('the surface slopes: its load is not judged' if any(ids[mine[x]['sid']].up(M)[k][1] < .95 for x in here) else '') or ('two claimed patches overlap in part' if any(y in here for x in here for y in partly[x]) else '')
        if why:
            for x in here: mine[x]['why'] = mine[x]['why'] or f'{why} (sample {k})'
            continue
        need = total * max(0., push[k]); full = []
        for x in here:
            p = mine[x]; p['least'], p['most'] = min(p['least'] or need, need), max(p['most'], need); whole = [y for y in inner[x] if y in here]
            if whole:                                                             # a heel beside its own sole: the same push, stated twice
                p['beside'] = True; p['share'] = p['doubt'] = max(p['share'], 1. if p['N'] <= (1 + ROOM) * mine[whole[0]]['N'] else 0.)
            elif k in p['row']['outline']: full.append((x, K_world(M, ids[p['sid']], k, p['row']['outline'][k]), p['N'] / (1 - ROOM)))
        if full: S.add(k, C[k], acc[k], push[k], full, (STATIC, STATIC) if calm[k] else TILT)
        elif need > 0:
            for x in here: mine[x]['little'].append(k)
    if not S.blocks: return
    fail, look = S.solve(S.blocks, 0), S.solve(S.blocks, 1)
    for B, f, l in zip(S.blocks, fail, look):
        for x, _, _ in B[3]: mine[x]['little'] += [B[0]] * bool(f); mine[x]['thin'] += [B[0]] * bool(l and not f)
    for x, p in mine.items():
        if p.get('beside') or p['N'] is None: continue
        ask = [[x]]; same = [y for y, q in mine.items() if not q.get('beside') and q['N'] is not None and q['w'] in g and max(abs(q['i'][0] - p['i'][0]), abs(q['i'][-1] - p['i'][-1])) <= SLACK * M.hz]; ask += [same] if len(same) > 1 else []; got = []
        for level, bad in ((1, look), (0, fail)):
            if got and got[0] >= 1: continue                                      # reached inside the strict tilt already
            B = [q for q, f in zip(S.blocks, bad) if not f and any(z[0] == x for z in q[3])]
            got.append(min((float(S.solve(B, level, set(s)).max()) * (1 + ROOM) / max(1e-9, sum(mine[y]['N'] for y in s)) if sum(mine[y]['N'] for y in s) > 0 else 1.) for s in ask) if B else 0.)
        p['share'] = max(p['share'], got[0]); p['doubt'] = max(p['doubt'], *got)


def hold_loads(M, U):
    """how much a hold between two people carries: known only when one of them has nothing else to hold on to"""
    R = []; exp = f'the stated load of a hold is the force that keeps up the one who hangs from it ({ROOM:.0%} room)'
    for c in grasp.people(M):
        if c.get('mode') != 'grip' or grasp.unusable(M, c): continue
        N, wrong, open_ = grasp.stated(M, c); n = grasp.name_of(c); _, i = grasp.times(M, c); g = grasp.measure(M, c); say = lambda v, text, done: R.append(finding(M, 'SUP-11', v, grasp.label(c), exp, text, [n] if done else [], [n], 'hold', at=(i[0], i[-1]), kind='proxy'))
        if wrong or open_ or N == 0: say('NEEDS REVIEW', wrong or open_ or 'it is said to carry nothing: see GRP-07', False); continue
        if g is None or not g['held'][i].all(): say('NEEDS REVIEW', 'the hold itself is not measured in every sample', False); continue
        free = [w for w in (c['a']['actor'], c['b']['actor']) if not any(U.under((w,))[0][k] for k in i) and not hand_on_object(M, (w,))[i].any() and sum(w in (d['a']['actor'], d['b']['actor']) for d in grasp.people(M) if d.get('mode') == 'grip') == 1]
        if not free: say('NEEDS REVIEW', f'{N:.0f} N stated; both have other support, so how much the hold carries cannot be measured', False); continue
        F = float((M.skeleton[free[0]].mass * norm(acceleration(M, U.com[free[0]]) + [0, G, 0]))[i].max())
        say('PASS' if (1 - ROOM) * F <= N <= (1 + ROOM) * F else 'FAIL', f'{N:.0f} N stated, {F:.0f} N keep {free[0]} up', True)
    return R


def check(data, base=None):
    """data: the path of a motion-3 file, or its contents with `base`. Returns findings."""
    M, bad = T.opened(data, REGISTRY, base)
    if bad: return bad
    stop, asks = T.clocked(M, REGISTRY)
    if stop: return stop
    try: K = Contacts(M); U = Units(M, K)
    except Exception as x: return [finding(M, r['id'], 'FAIL', 'all', 'surfaces and patches that can be measured', f'{type(x).__name__}: {x}') for r in REGISTRY]
    C = [c for c, _, _ in ground_claims(M)]; none = {} if C else {'SUP-03': 'no contact with a surface is claimed'}
    if not [c for c in C if c.get('mode') != 'slide']: none['SUP-05'] = 'nothing is claimed to stay in place on a surface'
    if not [c for c in C if c.get('mode') == 'slide']: none['SUP-06'] = 'no slide is claimed'
    if not [c for c in C if c.get('mode') in ('plant', 'slide')] and not [c for c in grasp.people(M) if c.get('mode') == 'grip']: none['SUP-11'] = 'no plant, slide or hold is claimed'
    R = T.guarded(M, [('SUP-01', lambda: shapes(M, K)), ('SUP-02', lambda: sinking(M, K)), ('SUP-03', lambda: claims(M, K)+solid_grips(M,K)+supported_material_lifecycle(M,K)), ('SUP-04', lambda: unclaimed(M, K)), ('SUP-07', lambda: forces(M, K, U)), ('SUP-10', lambda: stopping(M, K)), ('SUP-11', lambda: loads(M, K, U)), ('SUP-12', lambda: foot_clearance.measure(M,K,hull))])
    return T.doubted(T.answered(M, R, REGISTRY, none, ('SUP-05', 'SUP-06', 'SUP-11') if any(f['rule'] == 'SUP-03' and f['verdict'] == 'FAIL' for f in R) else ()), asks)


def _e(*a): return T.entry(*a, family='support', inputs=('motion-3', 'skeleton'))
_S = ['still', 'walk', 'run', 'turn', 'stop', 'foot partly over an edge']
REGISTRY = [
    _e('SUP-01', 'surfaces are real polygons', 'surface', 'surfaces', {'planar_m': SINK}, 'MOV-01; FOUNDATION.md', _S, ['surface not planar', 'surface not convex', 'f3:a sample number twice: no verdict on a broken clock']),
    _e('SUP-02', 'nothing goes through a surface', 'actor', 'samples', SINK, 'movement.py MOV-01', _S + ['fall over an edge'], ['foot 3 cm in the ground', 'knee inside a block']),
    _e('SUP-03', 'claimed contacts are measured', 'surface contact', 'samples', {'touch_m': TOUCH, 'share': ON}, 'engineering choice', _S + ['on the heel only', 'on the toes only', 'rolling foot','f6_aligned_stair_roll:test_aligned_two_native_source_stairs','f6_stair_descent:test_actual_two_independent_source_descents'], ['plant claimed past the edge', 'plant claimed in the air', 'sole claimed, one edge of it down', 'a contact claimed twice','f6_aligned_stair_roll:test_aligned_two_native_source_stairs']),
    _e('SUP-04', 'no contact without a claim', 'actor', 'samples', {'rests_m': RESTS, 'slack_s': SLACK}, 'engineering choice', _S + ['rolling foot'], ['contact not claimed', 'hovering just above the ground', 'claim on one surface, feet on two', 'half of each foot on a surface that is not claimed', 'heels claimed, whole soles down']),
    _e('SUP-05', 'a planted patch stays where it landed', 'plant, grip, touch, rest', 'samples', {'drift_m': DRIFT, 'speed': CREEP}, 'blocking.py BLK-05', _S + ['short contact', 'standing on a moving cart'], ['slow 10 cm slide of a plant', 'slow slide cut into short plants', 'sliding in a contact of two samples', 'left behind by a moving cart']),
    _e('SUP-06', 'a slide is physical', 'slide', 'samples', {'direction': 60, 'times_body': 1.25}, 'blocking.py BLK-05', ['braced slide'], ['slide without a reason', 'slide that speeds up by itself']),
    _e('SUP-07', 'held up, or falling freely', 'actor or joined actors', 'samples', {'fall': FALL, 'sag_m': SAG}, 'FRC-04, tightened; engineering choice', _S + ['fall over an edge', 'hanging from a hold'], ['floating', 'floating for a tenth of a second', 'low gravity', 'hanging from a hold that is 3 cm off']),
    _e('SUP-08', 'balance', 'actor or joined actors', 'samples', {'tilt_m': TILT, 'static_m': STATIC, 'moment_s': MOMENT, 'still_s': STILL}, 'contact_wrench.py; sizes engineering choice; BLK-06 is looser', _S, ['standing far outside the feet']),
    _e('SUP-09', 'friction', 'actor or joined actors', 'samples', {'friction': AMAX / G, 'weak': WEAK, 'missing': FALL}, 'blocking.py AMAX; weak push engineering choice', _S, ['stop on ice', 'thrown sideways with no weight on the ground']),
    _e('SUP-10', 'stopping distance', 'actor', 'samples', {'a': AMAX}, 'blocking.py BLK-01', _S, ['instant stop']),
    _e('SUP-11', 'stated loads carry the body together', 'plant, slide or hold', 'contacts', {'room': ROOM, 'tilt_m': TILT, 'static_m': STATIC}, 'engineering choice', _S+['prop_calibration:test_finite_distributed_pressure_and_friction','prop_calibration:test_actual_two_source_work_orders'], ['prop_calibration:test_opposed_hand_and_shared_capacity','prop_calibration:test_source_observation_and_signature_scopes','prop_calibration:test_signed_author_separation','load of half the real one', 'loads that are all 0', 'loads that are all one body weight', 'loads twice the weight in all', 'all the load on the toes', 'all the load on one foot of two', 'a hold said to carry three times the one who hangs']),
    _e('SUP-12', 'same-actor left/right material foot support footprints do not overlap', 'actor', 'samples', {'clearance_m':'actual calibrated material capsules and exact common-surface contact outlines; native quantization only'}, 'exact pinned material geometry; no generic same-foot/different-surface exemption', ['f6_foot_clearance:test_calibrated_separate_feet_and_distinct_surfaces','f6_foot_clearance:test_legacy_unmeasured_material_review'], ['f6_foot_clearance:test_actual_same_surface_bilateral_overlap_refused','f6_foot_clearance:test_corrupt_or_unknown_calibration_not_false_pass']),
]

if __name__ == '__main__': T.main(check)
