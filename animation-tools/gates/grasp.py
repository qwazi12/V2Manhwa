"""GRASP GATE for motion-3 movement (FOUNDATION.md). grasp.py MOTION.json
A hold between two bodies is judged by surfaces: the palm patch and the fingers of one against the limb of the OTHER, a rounded bone with its
own radius, at the place the claim names (the patch). Patches and radii come only from the skeleton files named by the movement. Where one is not stated the answer is NEEDS REVIEW;
there is no default. Distances are signed: air fails and so does going in. Every native sample of the hold is judged.

GRP-01 whose hand, whose arm   the claim names a real hand and another person; the hand has the shape of that side; it is on that part and patch, not on another
GRP-02 palm on the skin        gap up to 1.5 cm, no deeper than 1 cm
GRP-03 palm faces what it holds
GRP-04 fingers go round        three fingers or more on the skin and 90 degrees round, the thumb on the skin on the other side
GRP-05 taking hold             the hand comes nearer, slows down, and the fingers close, without going through the limb   (INT-01)
GRP-06 no slipping             measured in the axes of the held part, so it works when that part moves and turns
GRP-07 load                    both bodies answer to the hold, against whatever ground moves under them; the stated load is possible   (INT-03)
GRP-08 letting go              the fingers open and the hand comes clear without going through the limb, or the hold lasts to the end   (CON-02)
GRP-09 touch and rest          surfaces meet; a rest does not move; neither is a grip under another name
GRP-10 nothing undeclared      no hand lies on another body without a claim
WHEN a hand takes hold and lets go is measured. A declared approach, acquire or release that does not fit is a fault, and it never excuses anything.
MEETING IS NOT CARRYING. `holds()` gives the support gate only holds that are measured, do not slip, and are proven to carry load (GRP-07). A
load that is missing, unknown or wrong holds nobody up. How MUCH a hold carries is judged by SUP-11, where the forces are.
A movement whose clock check (TMP-01) failed is not judged at all."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import temporal as T
from temporal import finding, judge, norm, dot, unit, across, angle, steps, runs, whole, number

RULES = VERSION = 'grp-3'; T.VERSIONS['GRP'] = VERSION
GAP = .015                       # m: the 1.5 cm already used for a palm on a wrist (audit GRIP-01); INT-02 allows 10 cm to the joint
DEEP = .010                      # m a palm or finger may press in: soft skin, and straight finger bones on a round arm    [engineering choice]
PLACE = .04                      # m the palm may lie beside the patch that is named                                      [engineering choice]
FACE = 45.                       # degrees between the palm's direction and the limb                                      [engineering choice]
ROUND, THUMB, SPREAD, ENOUGH = 90., 25., 150., 3      # degrees round the limb: each finger, the thumb, both together; fingers needed [engineering choice]
SLIP = (.03, .015)               # m against the held part: 3 cm as a planted foot (BLK-05); a person looks from 1.5 cm    [engineering choice]
ARRIVE = 2.0                     # m/s at the touch, and at most half the top speed: interaction_check.py INT-01
APPROACH = 3 / 24                # s the reach is on screen: INT-01, 3 film frames
CLOSE = 20.                      # degrees the fingers close while taking hold                                            [engineering choice]
MOVES, DIPS, LOAD_TIME = .04, .012, .6                # m, m, s: interaction_check.py INT-03
PULLED = .02                     # m the held body leaves the path it was already on                                      [engineering choice]
EDGE = .10                       # s a measured hold may begin before the claimed one, or last after it, while the fingers close and open  [engineering choice]
NEAR = .04                       # s a declared acquire or release may lie outside the measured contact                   [engineering choice]
CLEARS = .5                      # s from the end of the hold until the hand is clear of the limb                          [engineering choice]
STAYS = .1                       # s it must then stay clear                                                              [engineering choice]
PLAUSIBLE = 1.25 * (9.81 + 7.0)  # N for each kg of the heavier body: its weight and the hardest push the ground gives (blocking.py AMAX), 25 percent room [engineering choice]
LEAVE = .15 * 24                 # m/s: continuity.py CON-02, 0.15 m in a film frame
FINGERS = ('index', 'middle', 'ring', 'little')
BODY_PARTS = tuple(s + p for s in 'LR' for p in ('upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot')) + ('torso', 'head', 'neck', 'pelvis')      # GRP-10 looks at these
NEXT = [{s + a, s + b} for s in 'LR' for a, b in (('upperarm', 'forearm'), ('forearm', 'hand'), ('thigh', 'shin'), ('shin', 'foot'))] + [{'torso', 'neck'}, {'neck', 'head'}, {'torso', 'pelvis'}] + [{s + a, b} for s in 'LR' for a, b in (('upperarm', 'torso'), ('thigh', 'pelvis'))]


# ---- claims --------------------------------------------------------------------------------------------------------------------
def people(M): return [c for c in M.contacts if 'actor' in (c.get('a') or {}) and 'actor' in (c.get('b') or {})]
def label(c): return f"{c['a'].get('actor')}|{c['b'].get('actor')}"
def name_of(c): return str(c.get('id') or '?')


def times(M, c):
    """(what is wrong with the indexes of a claim, hold as an array of samples)"""
    i = c.get('i') or {}; h = i.get('hold')
    if not T.span(h) or h[1] >= M.n: return f'hold {h!r} is not a stretch of samples in this movement', None
    order = [x for x in (i.get('approach'), i.get('acquire'), h[0], h[1], i.get('release')) if x is not None]
    if not all(whole(x) and 0 <= x < M.n for x in order) or order != sorted(order): return f'approach, acquire, hold and release are not in order: {i!r}', None
    return '', M.index(h)


def unusable(M, c):
    a, b = c['a'], c['b']; w, o = a.get('actor'), b.get('actor'); bad, _ = times(M, c)
    if bad: return bad
    if w not in M.actors or o not in M.actors: return f'{w!r} or {o!r} is not in the movement'
    if w == o: return 'a person cannot be the other person in their own hold'
    if c.get('mode') not in ('grip', 'touch', 'rest'): return f"mode {c.get('mode')!r} between two people has no rule here"
    if c['mode'] == 'grip' and a.get('part') not in ('Lhand', 'Rhand'): return f"only a left or a right hand can grip, not {a.get('part')!r}"
    if not str(c.get('reason') or '').strip(): return 'no reason is given'
    for who, s in ((w, a), (o, b)):
        p = M.patch(who, s.get('patch'))
        if p is None and any(q['part'] == s.get('part') for q in (M.skeleton[who].patches if who in M.skeleton else {}).values()): return f"{who} has no patch {s.get('patch')!r}"
        if p is not None and p.get('part') != s.get('part'): return f"patch {s.get('patch')!r} is on {p.get('part')}, not on {s.get('part')}"
    h = c['i']['hold']
    for d in people(M):
        if d is not c and 'grip' in (c['mode'], d.get('mode')) and (d['a'].get('actor'), d['a'].get('part')) == (w, a.get('part')) and not times(M, d)[0] and d['i']['hold'][0] <= h[1] and h[0] <= d['i']['hold'][1]: return f'{name_of(d)} claims the same hand at the same time'
    return ''


# ---- surfaces ------------------------------------------------------------------------------------------------------------------
def capsule(M, w, part):
    """(start, end, radius) of a part in the world, or None when the skeleton file does not give it"""
    if not part: return None
    p = M.place(w, part, part['axis']); return p[:, 0], p[:, 1], part['radius']


def beside(M, w, patch, P, radius):
    """metres from a point to the patch it should lie on: along the patch when it is past the outline, or the whole way when it is on the back of the limb"""
    Q = np.array(patch['points'], float); n = np.array(patch['normal'], float); q = M.into(w, patch, P); k = np.cross(n, np.roll(Q, -1, 0) - Q); k /= np.maximum(1e-9, norm(k))[:, None]; k = k * np.sign(dot(Q.mean(0) - Q, k))[:, None]
    past = np.maximum(0, -np.min([(q - a) @ b for a, b in zip(Q, k)], 0)); return np.where((q - Q[0]) @ n < -radius / 2, norm(q - Q.mean(0)), past)      # half a radius under the patch is 60 degrees round the limb


def nearest(P, cap):
    """nearest point on the middle line of a capsule"""
    a, b, _ = cap; ab = b - a; t = np.clip(dot(P - a, ab) / np.maximum(1e-12, dot(ab, ab)), 0, 1); return a + t[..., None] * ab


def flat(M, w, patch):
    """(middle, outward direction) of a flat patch in the world"""
    if not patch: return None
    P = np.array(patch['points'], float); return M.place(w, patch, P.mean(0))[:, 0], unit(np.einsum('nij,j->ni', M.turn[w][patch['joint']], np.array(patch['normal'], float)))


def palm_axes(M, w, s):
    """(along the hand, toward the index finger, out of the palm) from the finger roots alone. Left or right decides where the palm looks:
    a hand built for the wrong side has its palm at the back here."""
    along = unit(M.joint(w, s + 'middle1') - M.joint(w, s + 'wrist')); a = unit(across(M.joint(w, s + 'index1') - M.joint(w, s + 'little1'), along))
    return along, a, np.cross(a, along) if s == 'R' else np.cross(along, a)


def finger(M, w, s, f): return np.stack([M.joint(w, f'{s}{f}{n}') for n in (1, 2, 3, 4)], 1)
def curl(M, w, s):
    """degrees the four fingers are closed, on average"""
    along = palm_axes(M, w, s)[0]; C = []
    for f in FINGERS: d = np.diff(finger(M, w, s, f), axis=1); C.append(angle(along, d[:, 0]) + angle(d[:, 0], d[:, 1]) + angle(d[:, 1], d[:, 2]))
    return np.mean(C, 0)


def grip(M, w, s, palm, cap):
    """every number of one hand on one round patch, for every sample. Gaps are signed, skin to skin: over 0 is air, under 0 is inside."""
    rad = {f: [M.skeleton[w].finger(f'{s}{f}{n}') for n in (1, 2, 3)] if w in M.skeleton else [None] for f in ('thumb',) + FINGERS}; hand = flat(M, w, palm)
    if hand is None or cap is None or any(None in r for r in rad.values()): return None
    P, out_ = hand; start, end, R = cap; on = nearest(P, cap); r = unit(P - on); k = unit(end - start); side = np.cross(k, r)
    def round_(Q):          # degrees round the limb from the palm, followed joint by joint so that it can pass half a turn
        v = Q - on[:, None]; t = np.degrees(np.arctan2(dot(v, side[:, None]), dot(v, r[:, None]))); return t[:, :1] + np.concatenate([np.zeros((len(t), 1)), np.cumsum((np.diff(t, axis=1) + 180) % 360 - 180, axis=1)], 1)
    def gap(X, r): return norm(X - nearest(X, (start[:, None], end[:, None], R))) - R - np.array(r)
    g = dict(palm=norm(P - on) - R, faces=angle(out_, -r), point=P); touch, far, deep, known = {}, {}, [], np.isfinite(g['palm']) & np.isfinite(g['faces'])
    for f in ('thumb',) + FINGERS:
        Q = finger(M, w, s, f); d = gap(Q[:, 1:], rad[f]); on_skin = (d <= GAP) & (d >= -DEEP); t = np.where(on_skin, round_(Q)[:, 1:], 0.)
        touch[f] = on_skin.sum(1); far[f] = np.take_along_axis(t, np.abs(t).argmax(1)[:, None], 1)[:, 0]; known &= np.isfinite(Q).all((1, 2)); deep.append(gap(np.concatenate([Q[:, 1:], (Q[:, 1:] + Q[:, :-1]) / 2], 1), rad[f] * 2).min(1))
    way = np.sign(np.median([far[f] for f in FINGERS], 0)); g['deep'] = np.min(deep, 0); g['known'] = known
    g['fingers'] = sum(((touch[f] >= 2) & (far[f] * way >= ROUND)).astype(int) for f in FINGERS); g['thumb'] = np.where(touch['thumb'] >= 1, -far['thumb'] * way, 0.)
    g['spread'] = np.max([far[f] * way for f in FINGERS], 0) + np.maximum(0, g['thumb']); g['wraps'] = (g['fingers'] >= ENOUGH) & (g['thumb'] >= THUMB) & (g['spread'] >= SPREAD)
    g['held'] = known & (g['palm'] <= GAP) & (g['palm'] >= -DEEP) & (g['deep'] >= -DEEP) & (g['faces'] <= FACE) & g['wraps']
    return g


def measure(M, c):
    a, b = c['a'], c['b']; cap = capsule(M, b['actor'], M.part(b['actor'], b['part'])) if M.patch(b['actor'], b['patch']) else None
    return grip(M, a['actor'], a['part'][0], M.patch(a['actor'], a['patch']), cap)


def carrying(M, c):
    """'yes', 'no' or 'unknown': is this hold proven to carry load? Only 'yes' lets the support gate count two people as one"""
    if (c.get('load') or {}).get('claim') == 0 or unusable(M, c): return 'no'
    g, (_, i) = measure(M, c), times(M, c)
    if g is None or not g['known'][i].all(): return 'unknown'
    F = identity(M, c, g, i) + surface(M, c, g, i) + load(M, c, g, i); wrong = {f['verdict'] for f in F if f['rule'] != 'GRP-06' or f['verdict'] == 'FAIL'}
    return 'no' if 'FAIL' in wrong else 'unknown' if 'NEEDS REVIEW' in wrong else 'yes'


def holds(M):
    """[(gripper, held, samples in which the hold is measured AND proven to carry load, is that settled)] for every claimed grip"""
    if hasattr(M, 'held_by'): return M.held_by
    out = []; M.unproven = {x: np.zeros(M.n, bool) for x in M.actors}      # samples in which it is not known what a person carries or is carried by
    for c in people(M):
        if c.get('mode') != 'grip' or unusable(M, c) or (c.get('load') or {}).get('claim') == 0: continue
        can = carrying(M, c); m = np.zeros(M.n, bool); _, i = times(M, c)
        if can == 'yes': m[i] = measure(M, c)['held'][i]
        if can == 'unknown':
            for x in 'ab': M.unproven[c[x]['actor']][i] = True
        out.append((c['a']['actor'], c['b']['actor'], m, can != 'unknown'))
    M.held_by = out; return out


# ---- rules -------------------------------------------------------------------------------------------------------------------
def only(M, i): m = np.zeros(M.n, bool); m[i] = True; return m


def identity(M, c, g, i):
    exp = 'the hand is the one named, shaped for its side, and lies on the named part of the other person'; w, s = c['a']['actor'], c['a']['part'][0]; why = []
    along, toward, out = palm_axes(M, w, s); bend = np.mean([dot(M.joint(w, f'{s}{f}4') - M.joint(w, f'{s}{f}1'), out) for f in FINGERS], 0)[i]; thumb = dot(M.joint(w, s + 'thumb1') - M.joint(w, s + 'wrist'), toward)[i]
    drawn = angle(flat(M, w, M.patch(w, c['a']['patch']))[1], out)[i]
    if (bend < -.005).any(): why.append(f"in {(bend < -.005).sum()} samples the fingers close to the back of a {'left' if s == 'L' else 'right'} hand")
    if (thumb < 0).any(): why.append('the thumb grows on the side of the little finger')
    if (drawn > FACE).any(): why.append(f'the palm patch looks {drawn.max():.0f} degrees away from the palm the finger roots give')
    off = g['palm'][i] > GAP; o = c['b']; away = beside(M, o['actor'], M.patch(o['actor'], o['patch']), g['point'], M.part(o['actor'], o['part'])['radius'])[i]; can = g['known'][i] & np.isfinite(bend) & np.isfinite(thumb) & np.isfinite(drawn) & np.isfinite(away)
    if (away > PLACE).any() and not off.all(): why.append(f"the palm lies {away.max() * 100:.0f} cm from the patch that is named, {o['patch']}")
    for who in M.actors if off.any() else []:
        for name, p in (M.skeleton[who].parts if who in M.skeleton else {}).items():
            cap = capsule(M, who, p)
            if name not in BODY_PARTS or (who, name) == (c['b']['actor'], c['b']['part']) or who == w and name[0] == s: continue
            other = grip(M, w, s, M.patch(w, c['a']['patch']), cap)
            if (off & other['held'][i]).any(): why.append(f'the hand holds {who} {name} instead')
    return [finding(M, 'GRP-01', 'FAIL' if why else 'PASS', label(c), exp, '; '.join(why) or f"a {'left' if s == 'L' else 'right'} hand, on the part that is named", only(M, i[can]), only(M, i), about=name_of(c))]


def surface(M, c, g, i):
    e, need, n = label(c), only(M, i), name_of(c); cut = lambda v, extra=0: v[i]; R = []
    t = {f'{n}: palm off the skin': (cut(g['palm']), GAP, GAP, i[0]), f'{n}: palm inside the limb': (-cut(g['palm']), DEEP, DEEP, i[0]), f'{n}: finger inside the limb': (-cut(g['deep']), DEEP, DEEP, i[0])}
    R += judge(M, 'GRP-02', e, t, f'skin to skin: at most {GAP * 100:g} cm of air, at most {DEEP * 100:g} cm deep', 'm', need) + judge(M, 'GRP-03', e, {f'{n}: palm turned away': (cut(g['faces']), FACE, FACE, i[0])}, f'the palm faces the limb within {FACE:g} degrees', 'degrees', need)
    bad = i[~g['wraps'][i] & g['known'][i]]; k = bad[0] if bad.size else i[-1]
    R.append(finding(M, 'GRP-04', 'FAIL' if bad.size else 'PASS', e, f'{ENOUGH} fingers or more touch and go {ROUND:g} degrees round, the thumb touches {THUMB:g} degrees or more round the other way, {SPREAD:g} together',
                     f"{g['fingers'][k]} fingers on the skin and round it, thumb {g['thumb'][k]:.0f} degrees on the other side, {g['spread'][k]:.0f} degrees in all, at sample {k}" + (f'; {bad.size} of {i.size} samples do not hold' if bad.size else ''), only(M, i[g['known'][i]]), need, at=(k, bad[-1]) if bad.size else None, about=n))
    o = c['b']; q = M.into(o['actor'], M.patch(o['actor'], o['patch']), g['point'])[i]
    return R + judge(M, 'GRP-06', e, {f'{n}: hand slips': (norm(q - q[0]), *SLIP, i[0])}, 'the palm stays where it took hold, in the axes of the held part', 'm', need)


def relative_speed(M, c):
    """how fast the hand moves against the part it holds, at every step"""
    o = c['b']; return T.speed(M, M.into(o['actor'], M.patch(o['actor'], o['patch']), M.joint(c['a']['actor'], c['a']['part'][0] + 'hand')))


def contact_span(g, k):
    """first and last sample of the unbroken contact round sample k: the palm within the gap of a touch, or a finger in the skin"""
    near = [r for r in runs((g['palm'] <= GAP) | (g['deep'] <= 0)) if r[0] <= k <= r[1]]; return near[0] if near else (k, k)
def held_span(g, k): r = [r for r in runs(g['held']) if r[0] <= k <= r[1]]; return r[0] if r else (k, k)


def taking(M, c, g, i):
    exp = f'the hand is seen coming for {APPROACH:.3f} s, slows to half its top speed and under {ARRIVE:g} m/s from the first touch on, the fingers close, nothing goes deeper than {DEEP * 100:g} cm, and the hold is claimed from where it begins'; n = name_of(c); n0 = i[0]; say = lambda v, text, done: [finding(M, 'GRP-05', v, label(c), exp, text, [n] if done else [], [n], 'contact', at=(max(0, n0 - 1), n0))]
    start = c['i'].get('approach'); touch = contact_span(g, n0)[0]; began = held_span(g, n0)[0]; said = c['i'].get('acquire'); why = []
    if start is None or start < 0 or n0 == 0 or touch == 0: return say('NEEDS REVIEW', 'the hold is there from the start of the file: taking hold is not in it', False)
    if said is not None and said < touch - NEAR * M.hz: why.append(f'acquire says {said}, the first touch is at {touch}')
    if began < n0 - EDGE * M.hz: why.append(f'it already holds at sample {began}, {(n0 - began) / M.hz:.2f} s before the claim')
    if (n0 - start) / M.hz < APPROACH - 1e-9: return say('FAIL', '; '.join(why + [f'the reach lasts {(n0 - start) / M.hz:.3f} s']), True)
    v = relative_speed(M, c); C = curl(M, c['a']['actor'], c['a']['part'][0]); way = slice(min(start, touch), n0 + 1)
    if not (np.isfinite(v[way]).all() and np.isfinite(C[way]).all() and g['known'][way].all()): return say('NEEDS REVIEW', 'the hand is not in the data for the whole reach', False)
    top, now, hit = float(v[start:n0].max()), float(v[n0 - 1]), float(v[max(0, touch - 1):n0].max(initial=0.)); nearer = float(g['palm'][start] - g['palm'][n0]); closed = float(C[n0] - C[start:n0].min()); deep = -float(np.minimum(g['deep'], g['palm'])[way].min())
    if not nearer >= .01: why.append('the hand does not come nearer before the touch')
    if not (now <= ARRIVE and now <= .5 * top and hit <= ARRIVE): why.append('it does not slow down')
    if not closed >= CLOSE: why.append('the fingers do not close')
    if deep > DEEP: why.append(f'a finger goes {deep * 100:.1f} cm through the limb on the way')
    return say('FAIL' if why else 'PASS', '; '.join(why + [f'comes {nearer * 100:.1f} cm nearer, top speed {top:.2f} and {hit:.2f} m/s after the first touch at sample {touch}, fingers close {closed:.0f} degrees']), True)


def grounds(M):
    """functions that take a path into the axes of the world and of every object that moves: a ride on moving ground is no answer to a hold"""
    out = [lambda P: P]
    for o in M.data.get('objects') or []:
        rows = o.get('transforms') or []
        if o.get('static') or len(rows) != M.n: continue
        p, R = np.array([T.vector(x.get('p')) for x in rows]), T.matrices(np.array([T.vector(x.get('q'), 4) for x in rows]))
        if np.isfinite(p).all() and np.isfinite(R).all(): out.append(lambda P, p=p, R=R: np.einsum('nji,nj->ni', R, P - p))
    return out


def stated(M, c):
    """(newtons, what is wrong with it, what is not known) of the load a claim states"""
    L = c.get('load') if isinstance(c.get('load'), dict) else {}; claim, u = L.get('claim'), L.get('unit'); mass = [M.skeleton[c[k]['actor']].mass if c[k]['actor'] in M.skeleton else None for k in 'ab']
    if claim is None: return None, '', 'how much it carries is not stated'
    if not number(claim) or claim < 0: return None, f'a load of {claim!r}', ''
    if u not in ('N', 'BW'): return None, f'a load in {u!r}: N or BW is needed', ''
    if None in mass: return None, '', 'the mass of a body is not known, so the load cannot be weighed'
    N = claim * (mass[0] * 9.81 if u == 'BW' else 1.); most = PLAUSIBLE * max(mass)
    return N, f'{N:.0f} N is more than these bodies can give ({most:.0f})' if N > most else '', ''


def load(M, c, g, i):
    exp = f'after the touch one body moves into the hold ({MOVES:g} m, and {PULLED:g} m off the path it was on) and the other gives under the weight ({DIPS:g} m) within {LOAD_TIME:g} s, both measured against the ground that carries them, and the stated load is one these bodies can give'; a, b = c['a']['actor'], c['b']['actor']; n0 = i[0]; n = name_of(c); pre = steps(M, 1 / 24)
    w = np.arange(n0, min(M.n, n0 + steps(M, LOAD_TIME) + 1)); say = lambda v, text, done: [finding(M, 'GRP-07', v, label(c), exp, text, [n] if done else [], [n], 'contact', at=(w[0], w[-1]))]
    N, wrong, open_ = stated(M, c)
    if wrong: return say('FAIL', wrong, True)
    if n0 < 5 * pre: return say('NEEDS REVIEW', 'the hold was made before this file starts: the load arriving is not in it' + (f'; {open_}' if open_ else ''), False)
    frames = grounds(M)
    def moved(x): p = [f(M.joint(x, 'neck')) for f in frames]; v = [(q[n0] - q[n0 - pre]) / pre for q in p]; return min(float(norm(q[w] - q[n0]).max()) for q in p), min(float(norm(q[w] - q[n0] - u * (w - n0)[:, None]).max()) for q, u in zip(p, v))
    def dip(x): return min(float(y[n0 - 4 * pre:n0 + 1].max() - y[w].min()) for y in (f(M.joint(x, 'pelvis'))[:, 1] for f in frames))
    seen = {x: (*moved(x), dip(x)) for x in (b, a)}
    if not np.isfinite(list(seen.values())).all(): return say('NEEDS REVIEW', 'neck or pelvis is not in the data', False)
    ok = lambda held, helper: seen[held][0] >= MOVES and seen[held][1] >= PULLED and seen[helper][2] >= DIPS; both = ok(b, a) or ok(a, b)
    said = '; '.join(f'{x} moves {m:.3f} m ({p:.3f} off its path) and dips {d:.3f} m' for x, (m, p, d) in seen.items()) + (f' (least of {len(frames)} grounds)' if len(frames) > 1 else '')
    if N == 0: return say('NEEDS REVIEW' if both else 'PASS', said + ('; the plan says it carries nothing, but both bodies answer' if both else '; it carries nothing, and nobody is held up by it'), not both)
    if not both: return say('FAIL' if (w[-1] - n0) / M.hz >= LOAD_TIME / 2 else 'NEEDS REVIEW', said, (w[-1] - n0) / M.hz >= LOAD_TIME / 2)
    return say('NEEDS REVIEW', f'{said}; {open_}', False) if open_ else say('PASS', f'{said}; how much it carries is judged by SUP-11', True)


def letting_go(M, c, g, i):
    exp = f'after the hold the fingers open {CLOSE:g} degrees or more, the hand is clear within {CLEARS:g} s and leaves at {LEAVE:g} m/s or less, never deeper than {DEEP * 100:g} cm, and the release is claimed where it happens; or the hold lasts to the end'; n = name_of(c); n1 = i[-1]; off = c['i'].get('release'); say = lambda v, text, done, at: [finding(M, 'GRP-08', v, label(c), exp, text, [n] if done else [], [n], 'contact', at=at)]
    if n1 == M.n - 1: return say('PASS', 'held to the last sample', True, (n1, n1))
    why = []; free = (g['palm'] > GAP) & (g['deep'] > 0); stay = steps(M, STAYS); out = next((k for k in range(n1, M.n - stay) if free[k:k + stay + 1].all()), None); end = min(M.n - 1, (out if out is not None else n1 + steps(M, CLEARS)) + stay); w = np.arange(n1, end + 1); C = curl(M, c['a']['actor'], c['a']['part'][0]); v = relative_speed(M, c)[n1:end]
    if not (g['known'][w].all() and np.isfinite(C[w]).all() and np.isfinite(v).all()): return say('NEEDS REVIEW', 'the hand is not in the data while it leaves', False, (n1, end))
    last = held_span(g, n1)[1]; gone = contact_span(g, n1)[1]; deep = -float(np.minimum(g['deep'], g['palm'])[w].min()); opened = float(C[n1] - C[w].min()); late = (end - n1) / M.hz >= CLEARS
    if off is None: why.append('the hold ends before the movement does and no release is given')
    elif not n1 <= off <= max(n1 + 1, gone + NEAR * M.hz): why.append(f'release says {off}, the last touch is at {gone}')
    if last > n1 + EDGE * M.hz: why.append(f'the hand still holds at sample {last}, {(last - n1) / M.hz:.2f} s after the claim')
    if deep > DEEP: why.append(f'a finger goes {deep * 100:.1f} cm through the limb on the way out')
    if v.max(initial=0.) > LEAVE: why.append('the hand jumps away')
    if (out is None or (out - n1) / M.hz > CLEARS) and late: why.append(f'it is not clear after {CLEARS:g} s')
    if opened < CLOSE and (out is not None or late): why.append(f'the fingers do not open ({opened:.0f} degrees)')
    text = f'fingers open {opened:.0f} degrees, up to {v.max(initial=0.):.2f} m/s, {max(0., deep) * 100:.1f} cm deep at most, ' + (f'clear from sample {out}' if out is not None else 'not clear when the file ends')
    return say('FAIL' if why else 'PASS' if out is not None else 'NEEDS REVIEW', '; '.join(why + [text]), bool(why) or out is not None, (n1, end))


def light(M, c, i):
    """GRP-09: the middle of one patch against the limb and the patch of the other. A large flat patch is only judged at its middle."""
    exp = f'the two surfaces meet (at most {GAP * 100:g} cm of air, {DEEP * 100:g} cm deep) for the whole claim; a rest stays within 3 cm; a grip is called a grip'; n, need = name_of(c), only(M, i)
    (wa, pa), (wb, pb) = ((c[k]['actor'], M.patch(c[k]['actor'], c[k]['patch'])) for k in 'ab'); A, B, cb = flat(M, wa, pa), flat(M, wb, pb), capsule(M, wb, M.part(wb, c['b'].get('part')))
    if not (A and B and cb): return [finding(M, 'GRP-09', 'NEEDS REVIEW', label(c), exp, 'the skeleton files do not give both surfaces', None, need, about=n)]
    P = A[0]; gap = norm(P - nearest(P, cb)) - cb[2]; t = {f'{n}: off the skin': (gap[i], GAP, GAP, i[0]), f'{n}: inside the body': (-gap[i], DEEP, DEEP, i[0]), f'{n}: beside the patch that is named': (beside(M, wb, pb, P, cb[2])[i], PLACE, PLACE, i[0])}
    if c['mode'] == 'rest': q = M.into(wb, pb, P)[i]; t[f'{n}: moves while it rests'] = (norm(q - q[0]), *SLIP, i[0])
    R = judge(M, 'GRP-09', label(c), t, exp, 'm', need); g = measure(M, c) if c['a'].get('part') in ('Lhand', 'Rhand') and cb else None
    if g and g['held'][i].any(): R.append(finding(M, 'GRP-09', 'NEEDS REVIEW', label(c), exp, f"called a {c['mode']}, but it measures as a full grip in {g['held'][i].sum()} samples", need, need, about=n + ' mode'))
    return R


def contacts(M):
    R = []
    for c in people(M):
        n, bad = name_of(c), unusable(M, c)
        if bad: R.append(finding(M, 'GRP-01', 'FAIL', label(c), 'a claim names two people, a patch on each, a mode, a reason and its samples', bad, [], [n], 'contact')); continue
        _, i = times(M, c)
        if c['mode'] != 'grip': R += light(M, c, i); continue
        g = measure(M, c)
        if g is None or not g['known'][i].any():
            why = 'the skeleton files do not give the palm patch, the patch and limb it holds, or the finger radii' if g is None else 'the finger or palm joints are not in the data'
            R += [finding(M, f'GRP-0{k}', 'NEEDS REVIEW', label(c), 'palm and fingers against the limb', why, None, only(M, i), about=n) for k in range(1, 9)]; continue
        R += identity(M, c, g, i) + surface(M, c, g, i) + taking(M, c, g, i) + load(M, c, g, i) + letting_go(M, c, g, i)
    return R


def undeclared(M):
    """GRP-10: both hands of everyone against the whole body of everyone else. A claim answers only for the part it names, and only round its own hold
    (what happens there is judged by GRP-02, 05 and 08). Parts that join the named one may be brushed, no deeper than skin gives."""
    R = []; exp = f'a hand lies on another body only where a contact is claimed, on the part that is claimed, and up to {EDGE:g} s before and after'; pad = round(EDGE * M.hz)
    for a in M.actors:
        for b in M.actors:
            if a == b: continue
            found, judged, want = [], [], [f'{s}hand on {p}' for s in 'LR' for p in BODY_PARTS]; both = M.need[a] & M.need[b]
            for s in 'LR':
                palm = M.patch(a, s + 'palm'); told = {}
                for c in people(M):
                    if times(M, c)[0]: continue
                    for x, y in ('ab', 'ba'):
                        if (c[x].get('actor'), c[x].get('part'), c[y].get('actor')) == (a, s + 'hand', b): h = c['i']['hold']; told.setdefault(c[y].get('part'), np.zeros(M.n, bool))[max(0, h[0] - pad):h[1] + pad + 1] = True
                for p in BODY_PARTS:
                    cap = capsule(M, b, M.part(b, p)); g = grip(M, a, s, palm, cap) if cap and palm else None
                    if g is None or not (g['known'] | ~both).all(): continue
                    judged.append(f'{s}hand on {p}'); least = np.minimum(g['palm'], g['deep']); hit = least <= 0
                    for q, m in told.items(): hit &= ~(m if q == p else m & (least >= -DEEP) if {p, q} in NEXT else np.zeros(M.n, bool))
                    found += [(x, y, f'{s}hand on {p}') for x, y in runs(hit)]
            R.append(finding(M, 'GRP-10', 'FAIL' if found else 'PASS', f'{a}|{b}', exp, 'not claimed: ' + ', '.join(f'{t}, samples {x} to {y}' for x, y, t in found[:5]) if found else 'nothing undeclared', judged, want, 'hand and part', at=(min(f[0] for f in found), max(f[1] for f in found)) if found else None))
    return R


def check(data, base=None):
    """data: the path of a motion-3 file, or its contents with `base`. A rule with nothing to judge says NOT APPLICABLE and why."""
    M, bad = T.opened(data, REGISTRY, base)
    if bad: return bad
    stop, asks = T.clocked(M, REGISTRY)
    if stop: return stop
    C = people(M); full = [c for c in C if c.get('mode') == 'grip']; none = {} if full else {f'GRP-0{k}': 'no grip between two people is claimed' for k in range(1, 9)}
    if not [c for c in C if c not in full]: none['GRP-09'] = 'no touch or rest between two people is claimed'
    if len(M.actors) < 2: none['GRP-10'] = 'one actor only'
    R = T.guarded(M, [('GRP-01', lambda: contacts(M)), ('GRP-10', lambda: undeclared(M))])
    return T.doubted(T.answered(M, R, REGISTRY, none, [r['id'] for r in REGISTRY] if any(f['rule'] == 'GRP-01' and f['verdict'] == 'FAIL' for f in R) else []), asks)


def _e(*a): return T.entry(*a, family='contact', inputs=('motion-3', 'skeleton'))
_C = ['grip and pull']
REGISTRY = [
    _e('GRP-01', 'the named hand is on the named person', 'grip', 'samples', {'gap_m': GAP, 'place_m': PLACE}, 'engineering choice', _C, ["grip on own arm labelled as the other person's", 'hand shaped for the other side', 'grip on another face than the one named', 'one hand in two holds at once', 'true in place of a sample number', 'f3:a sample number twice: no verdict on a broken clock']),
    _e('GRP-02', 'palm and fingers on the skin, signed', 'grip', 'samples', {'gap_m': GAP, 'deep_m': DEEP}, 'audit GRIP-01 for the gap; depth engineering choice', _C, ['grip 3 cm off', 'grip 3 cm inside', 'two hands at one point']),
    _e('GRP-03', 'palm faces the limb', 'grip', 'samples', FACE, 'engineering choice', _C, ['palm turned away']),
    _e('GRP-04', 'fingers and thumb go round', 'grip', 'samples', {'finger': ROUND, 'thumb': THUMB, 'spread': SPREAD, 'fingers': ENOUGH}, 'engineering choice', _C, ['fist beside the wrist', 'thumb on the wrong side']),
    _e('GRP-05', 'taking hold is seen', 'grip', 'contacts', {'speed': ARRIVE, 'approach_s': APPROACH, 'close_deg': CLOSE, 'edge_s': EDGE, 'near_s': NEAR}, 'INT-01; closing and times engineering choice', _C, ['hand never opens before the hold', 'taking hold declared half a second early']),
    _e('GRP-06', 'the hand does not slip on the held part', 'grip', 'samples', SLIP, 'BLK-05; review level engineering choice', _C, ['hand slides along the arm']),
    _e('GRP-07', 'both bodies answer to the load', 'grip', 'contacts', {'moves': MOVES, 'dips': DIPS, 'pulled': PULLED, 'N_per_kg': PLAUSIBLE}, 'INT-03; off the path and largest load engineering choice', _C, ['hold takes no load', 'both ride on ground that moves', 'a million newtons', 'load in an unknown unit', 'load below nothing']),
    _e('GRP-08', 'letting go is seen', 'grip', 'contacts', {'speed': LEAVE, 'clears_s': CLEARS, 'stays_s': STAYS, 'open_deg': CLOSE, 'deep_m': DEEP}, 'CON-02; the rest engineering choice', _C, ['still holding after the release', 'leaves as a closed fist', 'leaves as a closed fist, release declared late', 'release declared long after the hand is gone']),
    _e('GRP-09', 'touch and rest are what they say', 'touch or rest', 'samples', {'gap_m': GAP, 'deep_m': DEEP}, 'as GRP-02', ['touch'], ['touch 4 cm off', 'grip called a touch']),
    _e('GRP-10', 'no undeclared hand on another body', 'pair of actors', 'hand and part', {'edge_s': EDGE}, 'engineering choice', _C, ['grip not claimed', 'closed fist through the arm, release declared late', 'the claim names another arm than the one held']),
]

if __name__ == '__main__': T.main(check)
