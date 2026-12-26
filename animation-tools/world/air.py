"""ONE AIR FOR EVERYTHING (air-2). Hair, cloth, branches, leaves, dust and loose things all ask the same field (world/engine.py, World.field),
and each answers as what it is: its material, how it is attached, how stiff it is, and whether something stands between it and the wind.
Nothing here decides a direction of its own, and nothing is reset when a camera cuts: a thing's state lives with the thing.

  entity(id, material, attach, at, ...)     one record: an id that never changes, material (engine.MAT), attach, where it is, and what is known of it
        attach  'root'   hangs or stands from one fixed end (hair, a sash, a branch): length, stiff 0..1 (0 limp, 1 rigid), rest direction
                'stem'   stands on a stem that bends and springs back (a tree, a pole, a banner staff): height, hz (its own sway rate), damp
                'ground' loose grains lying on the ground that the air lifts above a threshold (dust, sand, dry leaves): lift (m/s2), rate
                'free'   not attached at all (a leaf in the air): moves as a grain from the start
                'rigid'  does not move in any wind (a wall, a paving stone that is set): it must stay exactly where it is
        mass (kg), drag (kg/s, linear: force = drag x speed through the air), stiff may be None: unknown and NOT guessed; the record is then
        for a person (AIR-01) and the material's default is used. When mass and drag are both known they decide how strongly the thing answers
        the air (gain(), below) and how fast a loose one falls; a heavier thing of the same drag answers less. Gravity pulls all alike.
        leaf=dict(release=m/s2) on a 'stem': a leaf rides the tip and lets go when the air there is stronger than that
  simulate(world, entities, t0, t1, fps)    -> tracks: for every entity and frame, its points (root and tip, or grains), in world metres
  check(world, entities, tracks, t0, fps)   -> findings (rule, verdict, entity, frames, expected, observed)

  AIR-00 tracks     the tracks are whole: the time range is stated by the caller, every entity has a track and every track an entity, every
                    frame of the range is there with the points its attachment has, and every number is finite. Anything else: FAIL, and
                    nothing more is said about that entity (never a pass from a short or missing track, never a crash)
  AIR-01 record     every entity has an id, a known material and attachment; unknown mass, drag or stiffness is said, not guessed (NEEDS REVIEW);
                    a mass that is not above zero, a drag below zero or a stiffness outside 0..1 fails
  AIR-02 answers    in an air event an exposed thing that can move does move, or its record says why not
  AIR-03 direction  it moves the way the air goes there (within DIR_MAX), not a way of its own
  AIR-04 still      a rigid thing does not move at all, in any direction, on any frame; a sheltered thing moves much less than the same in the open
  AIR-05 attached   a root or stem stays on its anchor in every frame and a strand keeps its length
  AIR-06 timing     nothing moves before the air does; lighter, looser things answer sooner; when the air stops, attached things come back and dust settles
  AIR-07 calm       with no air moving, nothing moves
  AIR-08 unbroken   no thing jumps between two frames, and grains are never recreated: lifted = in the air + settled, and the count lifted never goes down
An event is a stretch in which the open field is stronger than EVENT_MIN. All limits are diagnostic defaults.
What this is not: a fluid solver. The air does not flow round things; shelter is a shadow behind a solid, and grains do not collide."""
import math, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import MAT, V
RULES = 'air-3'
ATTACH = ('root', 'stem', 'ground', 'free', 'rigid')
EVENT_MIN = 0.5      # m/s2: the open field above this is an air event
RESP_MIN = 0.02      # m: an exposed thing that can move travels at least this in an event
DIR_MAX = 60.0       # degrees between where a thing goes and where the air goes
SHELTER_SHARE = 0.5  # a sheltered thing moves at most this share of what it would in the open
ROOT_MAX = 0.001     # m: an anchored end stays this near its anchor
LEN_MAX = 0.03       # share: a strand keeps its length within this
ONSET = 0.1          # share of its largest travel at which a thing counts as having begun to answer
CALM = 0.004         # m: with no air moving, nothing travels more than this
LEAF_SLIP = 0.12     # m: a loose leaf with drag, falling in still air, may slip this far from side to side
DECAY_S = 4.0        # s after the air stops by which an attached thing is back within DECAY_SHARE of its largest travel
DECAY_SHARE = 0.35
JUMP = 12.0          # m/s between two frames: more is a jump
U_PER_A = 0.5        # s: the steady wind a grain is carried by is the field times this
SETTLE = dict(dust=0.25, leaf=0.9, cloth=1.5, hair=2.0)   # m/s a free grain of the material falls at in still air
T_REF = 0.2          # s: a thing's answer to the air is the share of the air's speed a loose thing of its mass and drag picks up in this time
POINTS = dict(root=2, rigid=1, free=1)                    # points a frame of a track has, by attachment (stem: 2, or 3 with a leaf; ground: any)


def known(e):
    """mass and drag are both stated and usable"""
    m, c = e.get('mass'), e.get('drag'); return isinstance(m, (int, float)) and isinstance(c, (int, float)) and math.isfinite(m) and math.isfinite(c) and m > 0 and c >= 0


def gain(e):
    """how strongly the thing answers the field (0 not at all, 1 like dust). With linear drag a loose thing closes on the air's speed as
    1 - exp(-t drag/mass); its answer is that share after T_REF. Unknown mass or drag: the material's default (and AIR-01 says so)."""
    return 1 - math.exp(-T_REF * e['drag'] / e['mass']) if known(e) else MAT[e['material']]['catch']


def lag(e):
    """seconds a loose thing takes to close most of the gap to the air's speed: mass/drag when known, else from the material"""
    return max(e['mass'] / e['drag'], 1e-4) if known(e) and e['drag'] > 0 else .15 / max(MAT[e['material']]['catch'], .05)


def entity(id, material, attach, at, **k):
    return dict(dict(id=id, material=material, attach=attach, at=[float(x) for x in at], mass=None, drag=None, stiff=None, reason=None), **k)


class Strand:
    """a chain hanging or standing from a fixed end; every node feels the field where that node is"""
    def __init__(s, e, W):
        s.e, s.W = e, W; s.m = MAT[e['material']]; s.n = int(e.get('nodes', 6)); s.L = float(e['length']) / s.n
        s.stiff = float(e['stiff'] if e.get('stiff') is not None else 0.0); s.rest = V(*e.get('rest', (0, -1, 0))); s.rest /= np.linalg.norm(s.rest)
        a = V(*e['at']); s.P = np.array([a + s.rest * s.L * i for i in range(s.n + 1)]); s.O = s.P.copy()
    def step(s, t, dt):
        a = V(*s.e['at']); v = (s.P - s.O) * .96; s.O = s.P.copy()
        f = np.array([s.W.field(p, t) for p in s.P]) * gain(s.e); f[:, 1] -= s.W.g * (1 - s.stiff)
        s.P = s.P + v + f * dt * dt; s.P[0] = a
        if s.stiff > 0:                                # once a step: each node is drawn back toward lying straight on from the node before it
            for i in range(s.n): s.P[i + 1] += (s.P[i] + s.rest * s.L - s.P[i + 1]) * s.stiff
        for _ in range(8):
            for i in range(s.n):
                d = s.P[i + 1] - s.P[i]; q = np.linalg.norm(d); s.P[i + 1] -= d / max(q, 1e-9) * (q - s.L)
        return [s.P[0].copy(), s.P[-1].copy()]


class Stem:
    """a stem that bends and springs back: the tip is a damped spring driven by the air at the tip; a leaf may ride it and let go"""
    def __init__(s, e, W):
        s.e, s.W = e, W; s.m = MAT[e['material']]; s.h = float(e['height']); s.k = (2 * math.pi * float(e.get('hz', 1.0))) ** 2; s.c = 2 * float(e.get('damp', .25)) * math.sqrt(s.k)
        s.x = np.zeros(3); s.v = np.zeros(3); s.leaf = None; s.on = bool(e.get('leaf')); s.rng = np.random.default_rng(abs(hash(e['id'])) % 2**32 if False else sum(map(ord, e['id'])))
    def tip(s): return V(*s.e['at']) + V(0, s.h, 0) + s.x
    def step(s, t, dt):
        a = s.W.field(s.tip(), t) * gain(s.e); a[1] = 0; s.v = s.v + (a - s.k * s.x - s.c * s.v) * dt; s.x = s.x + s.v * dt
        o = [V(*s.e['at']), s.tip()]
        if s.e.get('leaf'):
            if s.on and np.linalg.norm(s.W.field(s.tip(), t)) > float(s.e['leaf']['release']): s.on = False; s.leaf = Grain(s.tip(), s.v.copy(), 'leaf', float(s.rng.uniform(0, 6.28)))
            o.append(s.tip() if s.on else s.leaf.step(s.W, t, dt))
        return o


class Grain:
    """one loose light thing in the air: carried toward the wind's speed, falling at its own rate, fluttering if it is a leaf; it stops where it lands"""
    def __init__(s, p, v, material, phase=0.0, of=None):
        s.p, s.v, s.mat, s.ph, s.down = np.array(p, float), np.array(v, float), material, phase, False
        s.nodrag = bool(of and known(of) and of['drag'] == 0)      # stated to have no drag: the air has no hold on it, it only falls
        s.tau = lag(of) if of else .15 / max(MAT[material]['catch'], .05); s.ws = 9.81 * s.tau if of and known(of) and of['drag'] > 0 else SETTLE.get(material, 1.0)   # with linear drag a thing falls at g x mass/drag
    def step(s, W, t, dt):
        if s.down: return s.p.copy()
        if s.nodrag:
            g = V(0, -float(W.law.get('gravity', 9.81)), 0); s.p = s.p + s.v * dt + .5 * g * dt * dt; s.v = s.v + g * dt      # exact free fall
            if s.p[1] <= W.floor(s.p) + .002: s.p[1] = W.floor(s.p) + .002; s.v[:] = 0; s.down = True
            return s.p.copy()
        u = W.field(s.p, t) * U_PER_A; tau, ws = s.tau, s.ws
        if s.mat == 'leaf': u = u + V(math.sin(t * 5 + s.ph), 0, math.cos(t * 4.1 + s.ph)) * .25 * min(1., s.p[1])       # a falling leaf slips from side to side
        s.v = (u - V(0, ws, 0)) + (s.v - (u - V(0, ws, 0))) * math.exp(-dt / tau); s.p = s.p + s.v * dt      # exact for linear drag, steady for any lag
        if s.p[1] <= W.floor(s.p) + .002: s.p[1] = W.floor(s.p) + .002; s.v[:] = 0; s.down = True
        return s.p.copy()


class Bed:
    """loose grains on the ground: lifted when the air along the ground is stronger than `lift`, more of them the stronger it is; each then lives on as a grain"""
    def __init__(s, e, W):
        s.e, s.W = e, W; s.G = []; s.lifted = 0; s.acc = 0.0; s.rng = np.random.default_rng(sum(map(ord, e['id'])))
    def step(s, t, dt):
        a = s.W.field(V(*s.e['at']) + V(0, .05, 0), t); h = math.hypot(a[0], a[2]); thr = float(s.e.get('lift', 2.0))
        if h > thr:
            s.acc += (h - thr) * float(s.e.get('rate', 6.0)) * dt
            while s.acc >= 1:
                s.acc -= 1; j = s.rng.uniform(-1, 1, 3) * V(.25, 0, .25); s.G.append(Grain(V(*s.e['at']) + j + V(0, .03, 0), V(a[0], 0, a[2]) * .05 + V(0, .5 + .3 * s.rng.random(), 0), s.e['material'], of=s.e)); s.lifted += 1
        return [g.step(s.W, t, dt) for g in s.G]


def simulate(W, ents, t0, t1, fps=24, sub=4):
    """-> {id: dict(points=[per frame: list of points], lifted=[per frame] for a bed, loose=[per frame: leaf let go] for a stem with a leaf)}"""
    S = {}
    for e in ents:
        a = e['attach']
        S[e['id']] = Strand(e, W) if a == 'root' else Stem(e, W) if a == 'stem' else Bed(e, W) if a == 'ground' else Grain(e['at'], (0, 0, 0), e['material'], of=e) if a == 'free' else None
    T = {e['id']: dict(points=[], lifted=[], loose=[]) for e in ents}; dt = 1 / fps / sub
    for n in range(int(round((t1 - t0) * fps)) + 1):
        for e in ents:
            o = S[e['id']]; pts = None
            for k in range(sub):
                t = t0 + (n - 1) / fps + (k + 1) * dt
                if n == 0 and k < sub - 1: continue
                if n == 0: t = t0; pts = [V(*e['at'])] if o is None else ([o.P[0].copy(), o.P[-1].copy()] if isinstance(o, Strand) else [V(*e['at']), o.tip()] + ([o.tip()] if e.get('leaf') else []) if isinstance(o, Stem) else [] if isinstance(o, Bed) else [o.p.copy()]); break
                pts = [V(*e['at'])] if o is None else o.step(t, dt) if not isinstance(o, Grain) else [o.step(W, t, dt)]
            T[e['id']]['points'].append([[float(x) for x in p] for p in pts])
            if isinstance(o, Bed): T[e['id']]['lifted'].append(o.lifted); T[e['id']]['loose'].append(sum(1 for g in o.G if not g.down))
            if isinstance(o, Stem) and e.get('leaf'): T[e['id']]['loose'].append(0 if o.on else 1)
    return T


def events(W, at, t0, n, fps):
    """stretches of frames in which the open field at `at` is an air event"""
    on = [float(np.linalg.norm(_open(W, at, t0 + k / fps))) > EVENT_MIN for k in range(n)]; E = []; a = None
    for k, x in enumerate(on + [False]):
        if x and a is None: a = k
        if not x and a is not None: E.append((a, k - 1)); a = None
    return E


def _open(W, p, t):
    """the field at p with nothing sheltering it"""
    law = W.law.get('shelter'); W.law['shelter'] = False
    try: return W.field(np.array(p, float), t)
    finally:
        if law is None: W.law.pop('shelter', None)
        else: W.law['shelter'] = law


def rec(rule, verdict, ent, frames, expected, observed): return dict(rule=rule, verdict=verdict, entity=ent, frames=list(frames), expected=expected, observed=observed)
def verdict(F): return 'FAIL' if any(f['verdict'] == 'FAIL' for f in F) else 'NEEDS REVIEW' if any(f['verdict'] == 'NEEDS REVIEW' for f in F) else 'PASS'


def whole(e, tr, n):
    """what is wrong with one entity's track for a range of n frames ('' if nothing)"""
    if not isinstance(tr, dict) or not isinstance(tr.get('points'), list): return 'the track has no list of points'
    if len(tr['points']) != n: return f"the track has {len(tr['points'])} frame(s), the range has {n}"
    a = e['attach']; want = POINTS.get(a)
    for k, P in enumerate(tr['points']):
        if not isinstance(P, list): return f'frame {k} is not a list of points'
        if want is not None and len(P) != want or a == 'stem' and len(P) != (3 if e.get('leaf') else 2): return f"frame {k} has {len(P)} point(s); a thing attached as {a} has {want if want is not None else (3 if e.get('leaf') else 2)}"
        for p in P:
            if not (isinstance(p, (list, tuple)) and len(p) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in p)): return f'frame {k} has a point that is not three finite numbers'
    if a == 'ground':
        for key in ('lifted', 'loose'):
            if not isinstance(tr.get(key), list) or len(tr[key]) != n or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in tr[key]): return f"the count of grains {key} is not one finite number for each of the {n} frames"
    if a == 'stem' and e.get('leaf') and (not isinstance(tr.get('loose'), list) or len(tr['loose']) != n): return f'whether the leaf has let go is not stated for each of the {n} frames'
    return ''


def check(W, ents, T, t0, fps=24, t1=None):
    """t1 is the end of the range the tracks must cover: stated by the caller, never read off the tracks"""
    F = []; ids = [e.get('id') for e in ents]; E0 = 'the tracks are whole: a stated time range, a track for every entity and an entity for every track, every frame there with the points its attachment has, every number finite'
    if not isinstance(T, dict): return [rec('AIR-00', 'FAIL', None, [0, 0], E0, 'the tracks are not a table of entity to track')]
    if t1 is None or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in (t0, t1, fps)) or t1 < t0 or fps <= 0:
        return [rec('AIR-00', 'FAIL', None, [0, 0], E0, 'no usable time range was given (t0, t1, frames a second): how many frames there should be cannot be read off the tracks themselves')]
    n = int(round((t1 - t0) * fps)) + 1
    for k in sorted(set(map(str, T)) - set(map(str, ids))): F.append(rec('AIR-00', 'FAIL', k, [0, n - 1], E0, 'a track for something that is not among the entities'))
    E1 = 'every entity has an id of its own, a known material and attachment; what is not known of it is said, not guessed'
    for e in ents:
        bad = []
        if not e.get('id') or ids.count(e.get('id')) > 1: bad.append('no id of its own')
        if e.get('material') not in MAT: bad.append(f"material {e.get('material')!r} is not known")
        if e.get('attach') not in ATTACH: bad.append(f"attachment {e.get('attach')!r} is not one of {', '.join(ATTACH)}")
        if bad: F.append(rec('AIR-01', 'FAIL', e.get('id'), [0, n - 1], E1, '; '.join(bad))); continue
        num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        if e.get('mass') is not None and not (num(e['mass']) and e['mass'] > 0): bad.append(f"mass {e['mass']!r} is not a mass above zero")
        if e.get('drag') is not None and not (num(e['drag']) and e['drag'] >= 0): bad.append(f"drag {e['drag']!r} is not a number of zero or more")
        if e.get('stiff') is not None and not (num(e['stiff']) and 0 <= e['stiff'] <= 1): bad.append(f"stiffness {e['stiff']!r} is not between 0 and 1")
        if bad: F.append(rec('AIR-01', 'FAIL', e.get('id'), [0, n - 1], E1, '; '.join(bad))); continue
        unk = [k for k in ('mass', 'drag', 'stiff') if e.get(k) is None and e['attach'] != 'rigid']
        F.append(rec('AIR-01', 'NEEDS REVIEW' if unk else 'PASS', e['id'], [0, n - 1], E1, f"{e['material']}, {e['attach']}" + (f"; not known and not guessed: {', '.join(unk)} (the material's default is used)" if unk else f"; mass {e['mass']} kg, drag {e['drag']} kg/s: answers the air at {gain(e):.2f} of what dust does" if known(e) and e['attach'] != 'rigid' else '')))
    ok = []; sound = {f['entity'] for f in F if f['rule'] == 'AIR-01' and f['verdict'] != 'FAIL'}
    for e in [e for e in ents if e.get('id') in sound and ids.count(e['id']) == 1]:
        w = 'no track for this entity' if e['id'] not in T else whole(e, T[e['id']], n)
        F.append(rec('AIR-00', 'FAIL' if w else 'PASS', e['id'], [0, n - 1], E0, w or f'{n} frames, every point three finite numbers'))
        if not w: ok.append(e)
    def pt(e, k):                                   # the point of a thing that shows its answer: the free end, the tip, the grain, or the middle of its grains in the air
        P = T[e['id']]['points'][k]
        if e['attach'] == 'ground': return np.mean(P, axis=0) if P else None
        return np.array(P[-1 if e['attach'] != 'stem' else 1], float)
    for e in ok:
        tr = T[e['id']]; a = e['attach']; at = np.array(e['at'], float); probe = at + (V(0, e.get('height', 0), 0) if a == 'stem' else V(0, .05, 0) if a == 'ground' else np.zeros(3))
        EV = events(W, probe, t0, n, fps); calm_to = EV[0][0] if EV else n
        # AIR-05 attached, AIR-08 unbroken
        if a in ('root', 'stem'):
            off = max(float(np.linalg.norm(np.array(P[0]) - at)) for P in tr['points']); L = [float(np.linalg.norm(np.array(P[1]) - np.array(P[0]))) for P in tr['points']] if a == 'root' else []
            st = e.get('length'); lo = bool(L) and (max(L) > st * (1 + LEN_MAX))
            F.append(rec('AIR-05', 'FAIL' if off > ROOT_MAX or lo else 'PASS', e['id'], [0, n - 1], f'the fixed end stays within {ROOT_MAX * 1000:.0f} mm of its anchor in every frame; a strand is never longer than its length', f"fixed end at most {off * 1000:.2f} mm from its anchor" + (f"; end to end at most {max(L):.3f} m of {st:.3f} m" if L else '')))
        jumps = []
        for k in range(1, n):
            A, B = tr['points'][k - 1], tr['points'][k]
            for i in range(min(len(A), len(B))):
                d = float(np.linalg.norm(np.array(B[i]) - np.array(A[i]))) * fps
                if d > JUMP + (float(W.law.get('gravity', 9.81)) * k / fps if a == 'free' else 0): jumps.append((k, round(d, 1)))      # a loose thing may also be as fast as its fall has made it
        bad8 = []
        if jumps: bad8.append(f"jumps on {len(jumps)} frame(s), first frame {jumps[0][0]} at {jumps[0][1]} m/s")
        if a == 'ground':
            if any(y < x for x, y in zip(tr['lifted'], tr['lifted'][1:])): bad8.append('the count of grains lifted goes down: grains were recreated')
            if any(len(P) != l for P, l in zip(tr['points'], tr['lifted'])): bad8.append('grains in the air and settled do not add up to the grains lifted')
        F.append(rec('AIR-08', 'FAIL' if bad8 else 'PASS', e['id'], [0, n - 1], f'no jump over {JUMP} m/s between two frames; grains are never recreated', '; '.join(bad8) or ('continuous through every frame' + (f"; {tr['lifted'][-1]} grain(s) lifted in all, each followed from then on" if a == 'ground' else ''))))
        # how far it travels: from where it was when the air began
        def travel(k0, k1):
            p0 = pt(e, k0) if a != 'ground' else at; v0 = np.zeros(3)
            if a == 'free' and k0 >= 1:                        # a loose thing keeps the sideways speed it came in with: what the air did is the travel beyond that
                v0 = (pt(e, k0) - pt(e, k0 - 1)) * fps; v0[1] = 0
            D = [(k, pt(e, k)) for k in range(k0, k1 + 1)]; D = [(k, float(np.linalg.norm((p - p0 - v0 * (k - k0) / fps)[[0, 2]])), p - p0 - v0 * (k - k0) / fps) for k, p in D if p is not None]
            return D
        if a == 'rigid':                              # in every direction, on every frame, air or no air
            off3 = [float(np.linalg.norm(np.array(P[0], float) - at)) for P in tr['points']]; k3 = int(np.argmax(off3))
            F.append(rec('AIR-04', 'PASS' if max(off3) <= 1e-9 else 'FAIL', e['id'], [0, n - 1], 'a rigid thing does not move at all, in any direction, on any frame', f"at most {max(off3) * 1000:.2f} mm from where it is set" + (f" (frame {k3}: {', '.join(f'{c} {d * 1000:+.1f} mm' for c, d in zip('xyz', np.array(tr['points'][k3][0], float) - at) if abs(d) > 1e-9)})" if max(off3) > 1e-9 else ''))); continue
        # AIR-07 calm
        if calm_to > 1 and a == 'free':                 # a loose thing in still air may fall, no faster than free fall; it may not rise or wander
            g_ = float(W.law.get('gravity', 9.81)); p0 = pt(e, 0); P_ = [pt(e, k) - p0 for k in range(calm_to)]; slip = max(float(np.linalg.norm(d[[0, 2]])) for d in P_); rise = max(float(d[1]) for d in P_); fast = max(-float(d[1]) - .5 * g_ * (k / fps) ** 2 for k, d in enumerate(P_))
            lim = LEAF_SLIP if e['material'] == 'leaf' and not (known(e) and e['drag'] == 0) else CALM; bad7 = []
            if slip > lim: bad7.append(f"drifts {slip * 1000:.1f} mm sideways (limit {lim * 1000:.0f} mm)")
            if rise > CALM: bad7.append(f"rises {rise * 1000:.1f} mm")
            if fast > CALM: bad7.append(f"falls {fast * 1000:.1f} mm further than free fall")
            F.append(rec('AIR-07', 'FAIL' if bad7 else 'PASS', e['id'], [0, calm_to - 1], f'with no air moving a loose thing only falls: no faster than free fall, never upward, and not sideways by more than {lim * 1000:.0f} mm', '; '.join(bad7) or f"falls {max(-float(d[1]) for d in P_):.3f} m in the {calm_to / fps:.2f} s before any air moves (free fall would be {.5 * g_ * ((calm_to - 1) / fps) ** 2:.3f} m), {slip * 1000:.1f} mm sideways"))
        elif calm_to > 1:
            D = travel(0, calm_to - 1); far = max((float(np.linalg.norm(vv)) for _, _, vv in D), default=0.0) if a != 'ground' else float(tr['lifted'][calm_to - 1])
            F.append(rec('AIR-07', 'FAIL' if far > (CALM if a != 'ground' else 0) else 'PASS', e['id'], [0, calm_to - 1], f'with no air moving nothing travels more than {CALM * 1000:.0f} mm and no grain is lifted', (f"travels {far * 1000:.1f} mm" if a != 'ground' else f"{int(far)} grain(s) lifted") + f" in the {calm_to / fps:.2f} s before any air moves"))
        for (ea, eb) in EV:
            end = min(n - 1, eb + int(DECAY_S * fps)); D = travel(max(0, ea - 1), eb); peak = max((d for _, d, _ in D), default=0.0)
            fo = np.mean([_open(W, probe, t0 + k / fps) for k in range(ea, eb + 1)], axis=0); fh = np.array([fo[0], 0, fo[2]]); here = np.mean([np.linalg.norm(W.field(probe, t0 + k / fps)) for k in range(ea, eb + 1)]); opn = float(np.mean([np.linalg.norm(_open(W, probe, t0 + k / fps)) for k in range(ea, eb + 1)]))
            shel = here < .6 * opn
            if a == 'ground': peak = float(tr['lifted'][eb] - tr['lifted'][max(0, ea - 1)]); moved = peak > 0; unit = f"{int(peak)} grain(s) lifted"
            else: moved = peak >= RESP_MIN; unit = f"travels {peak * 100:.1f} cm"
            if shel:
                peer = next((x for x in ok if x['id'] == e.get('peer')), None); pk = None
                if peer is not None:
                    Dp = [float(np.linalg.norm((np.array(T[peer['id']]['points'][k][-1 if peer['attach'] != 'stem' else 1]) - np.array(T[peer['id']]['points'][max(0, ea - 1)][-1 if peer['attach'] != 'stem' else 1]))[[0, 2]])) for k in range(ea, eb + 1)]; pk = max(Dp)
                good = (peak <= SHELTER_SHARE * pk) if pk else not moved
                F.append(rec('AIR-04', 'PASS' if good else 'FAIL', e['id'], [ea, eb], f'a sheltered thing moves at most {SHELTER_SHARE:.0%} of the same thing in the open', f"sheltered (the air here is {here:.1f} of {opn:.1f} m/s2 in the open); {unit}" + (f"; the same thing in the open ({peer['id']}) travels {pk * 100:.1f} cm" if pk else ''))); continue
            E2 = f'in an air event an exposed thing that can move does move (at least {RESP_MIN * 100:.0f} cm, or a grain lifted), or its record says why not'
            if a != 'ground' and known(e) and e['drag'] == 0:      # the record says the air has no hold on it: it must not be carried
                F.append(rec('AIR-02', 'FAIL' if moved else 'PASS', e['id'], [ea, eb], 'a thing whose record says it has no drag is not carried by the air: beyond the sideways speed it came in with it travels under ' + f'{RESP_MIN * 100:.0f} cm', f"air of {opn:.1f} m/s2 for {(eb - ea + 1) / fps:.2f} s; drag 0; {unit} sideways with the air" + (': the air cannot have done that' if moved else ''))); continue
            if not moved:
                F.append(rec('AIR-02', 'NEEDS REVIEW' if e.get('reason') else 'FAIL', e['id'], [ea, eb], E2, f"air of {opn:.1f} m/s2 for {(eb - ea + 1) / fps:.2f} s; {unit}" + (f". Reason given: {e['reason']}" if e.get('reason') else '. No reason is given'))); continue
            F.append(rec('AIR-02', 'PASS', e['id'], [ea, eb], E2, f"air of {opn:.1f} m/s2 for {(eb - ea + 1) / fps:.2f} s; {unit}"))
            # AIR-03 direction: where it is at its furthest, against where the air goes
            if a == 'ground':
                P = [np.mean(T[e['id']]['points'][k], axis=0) - at for k in range(ea, eb + 1) if T[e['id']]['points'][k]]; dv = np.mean(P, axis=0) if P else np.zeros(3)
            else: dv = max(D, key=lambda x: x[1])[2]
            dh = np.array([dv[0], 0, dv[2]]); ang = math.degrees(math.acos(max(-1, min(1, float(dh @ fh) / max(np.linalg.norm(dh) * np.linalg.norm(fh), 1e-9)))))
            F.append(rec('AIR-03', 'PASS' if ang <= DIR_MAX else 'FAIL', e['id'], [ea, eb], f'it goes the way the air goes there, within {DIR_MAX:.0f} degrees', f"goes {ang:.0f} degrees off the air"))
            # AIR-06 timing
            on = next((k for k, d, _ in D if d >= ONSET * peak), None) if a != 'ground' else next((k for k in range(ea, eb + 1) if tr['lifted'][k] > tr['lifted'][max(0, ea - 1)]), None)
            bad6 = []
            if on is not None and on < ea: bad6.append(f'it starts at frame {on}, before the air does (frame {ea})')
            back = None
            if a in ('root', 'stem') and eb + 1 < n:
                p0 = pt(e, max(0, ea - 1)); late = [float(np.linalg.norm((pt(e, k) - p0)[[0, 2]])) for k in range(end, min(n, end + 1))]; back = late[0] if late else None
                if end - eb < int(DECAY_S * fps): back = None
                if back is not None and back > DECAY_SHARE * peak: bad6.append(f'{DECAY_S:.0f} s after the air stops it is still {back * 100:.1f} cm from where it began ({back / peak:.0%} of its furthest)')
            if a == 'ground' and eb + 1 < n and end - eb >= int(DECAY_S * fps) and tr['loose'][end] > 0.1 * max(1, max(tr['loose'][ea:eb + 1])): bad6.append(f"{DECAY_S:.0f} s after the air stops {tr['loose'][end]} grain(s) are still in the air")
            F.append(rec('AIR-06', 'FAIL' if bad6 else 'PASS', e['id'], [ea, end], 'nothing moves before the air does; when the air stops an attached thing comes back and dust settles', '; '.join(bad6) or (f"begins {(on - ea) / fps:.2f} s after the air does" if on is not None else 'begins with the air') + (f"; back to {back * 100:.1f} cm {DECAY_S:.0f} s after it stops" if back is not None else '') + (f"; {tr['loose'][end]} grain(s) still in the air {DECAY_S:.0f} s after" if a == 'ground' and end - eb >= int(DECAY_S * fps) else '')))
    return F


def onset(W, e, T, t0, fps=24):
    """seconds after the first air event begins at which the thing has begun to answer (None if it does not)"""
    n = len(T[e['id']]['points']); at = np.array(e['at'], float); probe = at + (V(0, e.get('height', 0), 0) if e['attach'] == 'stem' else np.zeros(3)); EV = events(W, probe, t0, n, fps)
    if not EV: return None
    ea, eb = EV[0]; i = -1 if e['attach'] != 'stem' else 1; p0 = np.array(T[e['id']]['points'][max(0, ea - 1)][i]); D = [float(np.linalg.norm((np.array(T[e['id']]['points'][k][i]) - p0)[[0, 2]])) for k in range(ea, eb + 1)]; pk = max(D)
    return next((k / fps for k, d in enumerate(D) if d >= ONSET * pk), None) if pk >= RESP_MIN else None
