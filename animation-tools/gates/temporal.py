"""TEMPORAL GATE for motion-2 movement (FOUNDATION.md). temporal.py MOTION.json [SKELETON.json ...]
Every rule looks at EVERY native sample, never only at the 24, 48 or 60 export frames, and every limit is per second, so a movement
gets the same answer at any sample rate. Nothing here trusts the plan: an event is a claim that is measured first (TMP-13).

TMP-01 timeline        seconds x hz + 1 samples, sample i at i/hz, none missing, repeated or out of place
TMP-02 order           no sample goes back against both its neighbours, none is a repeat in the middle of a movement
TMP-03 evidence        every joint of the contract is there and finite in every sample; the skeleton is the one on record
TMP-04 speed           trunk 9.5, head 11, everything else 17 m/s                                  (MOV-02)
TMP-05 acceleration    of every joint, and of the trunk along the ground
TMP-06 jerk            of every joint
TMP-07 body turn       turning speed and acceleration of pelvis and chest, from the skeleton's own left and right
TMP-08 facing          the declared facing agrees with the skeleton's
TMP-09 head            no more than 80 degrees from the chest (MOV-04), and how fast it turns
TMP-10 limb joints     elbow, knee, wrist, ankle, shoulder, hip: speed, acceleration, side of the bend  (MOV-10, MOV-11)
TMP-11 left and right  never change places from one sample to the next
TMP-12 bone length     within 3 percent                                                             (MOV-08)
TMP-13 events          an impact, turn, fall or jump that the plan declares is really there

ROUNDING. Differences of rounded numbers look like acceleration. The rounding step of the file is found from the numbers themselves,
and what it can add at most is taken off each difference. Acceleration and jerk also use a fixed step in SECONDS, not in samples.
The first and last few samples have no centred difference (2 for acceleration at 240 Hz, 3 for jerk); speed still covers them."""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np

RULES = 'tmp-1'
SIDES = 'LR'
SIDED = ('clavicle', 'shoulder', 'elbow', 'wrist', 'hand', 'hip', 'knee', 'ankle', 'heel', 'ball', 'toe')
MIDDLE = ('pelvis', 'spine1', 'spine2', 'chest', 'neck', 'head', 'head_top')
FINGERS = ('thumb', 'index', 'middle', 'ring', 'little')
BODY = MIDDLE + tuple(s + j for s in SIDES for j in SIDED)
HANDS = tuple(f'{s}{f}{n}' for s in SIDES for f in FINGERS for n in range(1, 5))
TRUNK = ('pelvis', 'spine1', 'spine2', 'chest', 'Lhip', 'Rhip')
HEAD = ('neck', 'head', 'head_top')

MIN_HZ = 96                      # below this a fault can sit between samples: NEEDS REVIEW               [engineering choice]
TIME_TOL = .02                   # of one sample: room for times written with four or five decimals         [engineering choice]
SPEED = dict(trunk=9.5, head=11., other=17.)                       # m/s, movement.py LIM and OTHER
EVENT_SPEED = 1.2                                                   # movement.py: 1.2 times while thrown
FINE, FRAME = 1 / 120, 1 / 24    # seconds: the step for acceleration and jerk; one film frame at the baseline rate
# m/s2 (fail, review). Limb: a hand at the 17 m/s limit on a 0.6 m arm needs 17*17/0.6 = 480. Trunk and head: about 15 g. [engineering choice]
ACCEL = dict(trunk=(150., 75.), head=(150., 75.), other=(480., 240.))
GROUND_ACCEL = 28.               # m/s2 along the ground: blocking.py BLK-02, 4 x AMAX (7.0) per film frame
JERK_TIME = 1 / 60               # s: jerk limit = from full acceleration one way to full the other way in this time [engineering choice]
EVENT_ACCEL = 2.                 # an impact that was measured doubles the acceleration and jerk limits, no more      [engineering choice]
# degrees/s. 2160 = MOV-10's 90 degrees in one film frame. It is the most even a declared, measured turn may reach; undeclared, half of it.
TURN = dict(plain=(1080., 720.), turn=(2160., 1080.))
TURN_ACCEL = (12960., 6480.)     # degrees/s2: 1080 reached in one twelfth of a second                               [engineering choice]
FLEX = dict(elbow=2500., wrist=2500., knee=2000., ankle=2000., shoulder=2160., hip=2160.)      # movement.py FLEXMAX; ball joints: 90 a frame
FLEX_REVIEW = dict(held=800., free=1200., run=1600.)                # movement.py HELD, FREE, RUN
RUN_SPEED = 2.5                  # m/s of the pelvis: running, measured, not taken from the plan                      [engineering choice]
FLEX_ACCEL = (60000., 30000.)    # degrees/s2: 2500 degrees/s reached in one film frame                              [engineering choice]
BEND = (2160., 1080.)            # degrees/s the bend side may turn: MOV-10's 90 and 45 a frame
HEAD_ANGLE = 80.                 # movement.py MOV-04
FACING = (60., 35.)              # degrees between declared and measured facing                                      [engineering choice]
LENGTH = .03                     # movement.py MOV-08
EVENT_LONGEST = dict(impact=.25, turn=2., fall=5., jump=2.)         # s: a claim cannot cover a whole scene          [engineering choice]


# ---- findings ------------------------------------------------------------------------------------------------------------------
def finding(rule, verdict, entity, samples, expected, observed, covered, unit='samples', evidence='measured', hz=None):
    """One record of the shared contract. `frames` are native sample numbers. A PASS without full, real evidence is turned into NEEDS REVIEW here."""
    short = covered[0] < covered[1] or covered[1] < 1
    if verdict == 'PASS' and (short or evidence not in ('measured', 'reviewed')):
        verdict = 'NEEDS REVIEW'; observed += f' | only {covered[0]} of {covered[1]} {unit} judged' if short else f' | evidence is {evidence}'
    a, b = int(samples[0]), int(samples[1])
    r = dict(rule=rule, verdict=verdict, shot='all', frames=[a, b], frame_base='native samples', expected=expected, observed=observed,
             entity=entity, evidence=evidence, covered=[int(covered[0]), int(covered[1])], unit=unit)
    if hz: r['t'] = [round(a / hz, 5), round(b / hz, 5)]
    return r


def judge(M, rule, entity, tracks, expected, unit):
    """tracks: {label: (values, fail limit, review limit, sample number of the first value)}; a limit is a number or one per value.
    Every label over a limit is its own finding, so nothing hides behind a worse one. A value that is not a number is evidence that is missing."""
    out, good, judged, need, worst = [], [], 0, 0, (-1., '', 0)
    for label, (v, fail, review, first) in tracks.items():
        v = np.asarray(v, float); ok = np.isfinite(v); need += v.size; judged += int(ok.sum()); x = np.where(ok, v, -np.inf)
        verdict, limit = ('FAIL', fail) if (x > fail).any() else ('NEEDS REVIEW', review)
        over = x > limit
        if over.any():
            at_ = np.flatnonzero(over); k = int(np.argmax(np.where(over, x, -np.inf))); lim = np.broadcast_to(limit, v.shape)[k]
            out.append(finding(rule, verdict, entity, (at_[0] + first, at_[-1] + first), expected,
                               f'{label}: {x[k]:.4g} {unit} at sample {k + first} ({(k + first) / M.hz:.4f} s), over {lim:.4g}; {at_.size} sample(s)', (ok.sum(), v.size), hz=M.hz))
            continue
        good.append(label)
        if ok.any() and x.max() > worst[0]: worst = (float(x.max()), label, int(x.argmax()) + first)
    if good:
        said = f'{len(good)} measured: largest {worst[0]:.4g} {unit} ({worst[1]}, sample {worst[2]})' if worst[1] else 'nothing could be measured'
        out.append(finding(rule, 'PASS', entity, (0, M.n - 1), expected, said, (judged, need), hz=M.hz))
    return out or [finding(rule, 'NEEDS REVIEW', entity, (0, M.n - 1), expected, 'nothing could be measured: the joints are not in the data', (0, 1), hz=M.hz)]


def guarded(M, rules):
    """A check that raises is a FAIL, never a silence."""
    out = []
    for rule, fn in rules:
        try: out += fn()
        except Exception as e: out.append(finding(rule, 'FAIL', 'all', (0, max(0, M.n - 1)), 'the check runs to its end', f'the check stopped: {type(e).__name__}: {e}', (0, 1), hz=M.hz))
    return out


def opened(data, skeletons, registry):
    """(Motion, []) or, when there is nothing that can be measured, (None, a FAIL for every rule of the gate)"""
    try:
        M = data if isinstance(data, Motion) else Motion(data, skeletons)
        why = '' if M.hz and M.n >= 8 and M.actors else f'{M.n} samples, {len(M.actors)} actors, hz {data.get("hz") if isinstance(data, dict) else M.hz!r}'
    except Exception as e: M, why = None, f'the file cannot be read: {type(e).__name__}: {e}'
    if not why: return M, []
    return None, [finding(r['id'], 'FAIL', 'all', (0, 0), 'a movement that can be measured', why, (0, 1)) for r in registry]


# ---- reading -------------------------------------------------------------------------------------------------------------------
def number(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def vector(v): return [float(x) for x in v] if isinstance(v, (list, tuple)) and len(v) == 3 and all(number(x) for x in v) else [math.nan] * 3


def rounding(v):
    """the step the numbers were rounded to, found from the numbers: 0.0001 if every one has four decimals or fewer; 0 when not rounded"""
    v = v[np.isfinite(v)]
    for d in range(2, 9):
        if v.size and np.abs(v * 10**d - np.round(v * 10**d)).max() < 1e-5: return 10.**-d
    return 0.


class Motion:
    """motion-2 as arrays. X[actor][joint] is (samples, 3), not-a-number where the joint is missing."""
    def __init__(self, data, skeletons=None):
        self.data = data; self.samples = data.get('samples') or []; self.n = len(self.samples)
        self.hz = float(data['hz']) if number(data.get('hz')) and data['hz'] > 0 else None
        self.contacts = data.get('contacts') or []; self.events = data.get('events') or []; self.surfaces = data.get('surfaces') or []
        self.actors = sorted({w for s in self.samples for w in (s.get('actors') or {})})
        self.X, self.facing, self.head_facing, self.present = {}, {}, {}, {}
        for w in self.actors:
            rows = [(s.get('actors') or {}).get(w) for s in self.samples]; self.present[w] = np.array([r is not None for r in rows]); rows = [r or {} for r in rows]
            names = sorted({j for r in rows for j in (r.get('joints') or {})})
            self.X[w] = {j: np.array([vector((r.get('joints') or {}).get(j)) for r in rows]) for j in names}
            self.facing[w] = np.array([vector(r.get('facing')) for r in rows]); self.head_facing[w] = np.array([vector(r.get('head_facing')) for r in rows])
        every = [p.ravel() for x in self.X.values() for p in x.values()]
        self.q = rounding(np.concatenate(every)) if every else 0.
        self.skeleton, self.skeleton_problem, self.allowed = {}, {}, {}
        for w in self.actors: self._bind(w, (skeletons or {}).get(w))

    def _bind(self, w, source):
        """a skeleton counts only as a file whose sha256 is the one this movement names"""
        want = (self.data.get('skeletons') or {}).get(w)
        if source is None: self.skeleton_problem[w] = ('NEEDS REVIEW', 'no skeleton file was given'); return
        if isinstance(source, dict): self.skeleton_problem[w] = ('NEEDS REVIEW', 'the skeleton was given without its file, so it cannot be tied to the movement'); return
        try: raw = Path(source).read_bytes(); skeleton = json.loads(raw)
        except (OSError, ValueError) as e: self.skeleton_problem[w] = ('FAIL', f'the skeleton file cannot be read: {type(e).__name__}'); return
        got = hashlib.sha256(raw).hexdigest()
        if got != want: self.skeleton_problem[w] = ('FAIL', f'the skeleton file is {got[:12]}, the movement names {str(want)[:12]}'); return
        self.skeleton[w] = skeleton

    def joint(self, w, j):
        p = self.X.get(w, {}).get(j)
        return p if p is not None else np.full((self.n, 3), np.nan)

    def size(self, w, table, part):
        """a positive number from the skeleton file, side first ('Rwrist'), then without side ('wrist'). None when it is not stated: never a default."""
        T = self.skeleton.get(w, {}).get(table) or {}; v = T.get(part, T.get(part[1:]) if part[:1] in SIDES else None)
        return float(v) if number(v) and v > 0 else None

    def index(self, t):
        """native samples inside a time interval, ends included"""
        lo, hi = math.ceil(t[0] * self.hz - TIME_TOL), math.floor(t[1] * self.hz + TIME_TOL)
        return np.arange(max(0, lo), min(self.n - 1, hi) + 1)


def interval(t): return isinstance(t, (list, tuple)) and len(t) == 2 and all(number(x) for x in t) and t[0] <= t[1]
def runs(mask):
    """unbroken stretches of True: [(first, last)]"""
    d = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(mask, int), [0]])))
    return [(int(a), int(b) - 1) for a, b in zip(d[::2], d[1::2])]


# ---- numbers -------------------------------------------------------------------------------------------------------------------
def norm(v): return np.sqrt((v * v).sum(-1))
def dot(u, v): return (u * v).sum(-1)
def unit(v):
    n = norm(v)[..., None]
    return np.divide(v, n, out=np.full_like(v, np.nan), where=n > 1e-9)
def across(v, axis): return v - axis * dot(v, axis)[..., None]
def angle(u, v): return np.degrees(np.arctan2(norm(np.cross(u, v)), dot(u, v)))            # exact for tiny angles, unlike arccos
def steps(M, seconds): return max(1, round(M.hz * seconds))
def less(v, noise): return np.where(np.isfinite(v), np.maximum(0., v - noise), np.nan)


def speed(M, P): return less(norm(np.diff(P, axis=0)), math.sqrt(3) * M.q) * M.hz
def accel(M, P, seconds=FINE):
    """second difference over a fixed time, less the most that rounding could add; the first value belongs to sample k"""
    k = steps(M, seconds)
    return less(norm(P[2 * k:] - 2 * P[k:-k] + P[:-2 * k]), 2 * math.sqrt(3) * M.q) * (M.hz / k)**2, k
def jerk(M, P, seconds=FINE):
    k = steps(M, seconds)
    return less(norm(P[3 * k:] - 3 * P[2 * k:-k] + 3 * P[k:-2 * k] - P[:-3 * k]), 4 * math.sqrt(3) * M.q) * (M.hz / k)**3, k


def frame(left, up):
    """body axes (left, up, front) as (samples, 3, 3). Y is up in the world and a person who faces +z has their left at +x, so front = left x up."""
    u = unit(up); l = unit(across(left, u))
    return np.stack([l, u, np.cross(l, u)], 1)
def pelvis_frame(M, w): return frame(M.joint(w, 'Lhip') - M.joint(w, 'Rhip'), M.joint(w, 'spine2') - M.joint(w, 'pelvis'))
def chest_frame(M, w): return frame(M.joint(w, 'Lshoulder') - M.joint(w, 'Rshoulder'), M.joint(w, 'neck') - M.joint(w, 'spine2'))
def local(F, v): return np.einsum('nij,nj->ni', F, v)


def rotation(F, k):
    """rotation vector in degrees from sample i to i + k, in world axes"""
    D = np.einsum('nji,njk->nik', F[k:], F[:-k])
    v = np.stack([D[:, 2, 1] - D[:, 1, 2], D[:, 0, 2] - D[:, 2, 0], D[:, 1, 0] - D[:, 0, 1]], 1) / 2
    s, c = norm(v), (np.trace(D, axis1=1, axis2=2) - 1) / 2
    axis = np.divide(v, s[:, None], out=np.zeros_like(v), where=s[:, None] > 1e-12)
    axis[(s <= 1e-9) & (c < 0)] = [0., 1., 0.]                          # exactly half a turn: the axis is open, the size is not
    return axis * np.degrees(np.arctan2(s, c))[:, None] + 0 * v


def spin(M, F, width):
    """turning speed at every sample step, and turning acceleration over a fixed time; `width` is the distance the direction was measured across"""
    noise = math.degrees(2 * math.sqrt(3) * M.q / width); k = steps(M, 1 / 60); R = rotation(F, k) * (M.hz / k)
    return less(norm(rotation(F, 1)), noise) * M.hz, less(norm(R[k:] - R[:-k]), 2 * noise * M.hz / k) * (M.hz / k), k


def mask_of(M, w, kind, pad=0):
    """samples where a declared event of this kind was MEASURED (TMP-13), so that its higher, still bounded, limit applies"""
    m = np.zeros(M.n, bool)
    for e in M.allowed.get((w, kind), []): i = M.index(e['t']); m[max(0, i[0] - pad):i[-1] + pad + 1] = True
    return m
def part(mask, first, size): return mask[first:first + size]
def group(j): return 'trunk' if j in TRUNK else 'head' if j in HEAD else 'other'


# ---- rules -------------------------------------------------------------------------------------------------------------------
def timeline(M):
    d = M.data; bad = []; sec = d.get('seconds'); want = None
    if d.get('format') != 'motion-2' or d.get('units') != 'm': bad.append(f"format {d.get('format')!r}, units {d.get('units')!r}: motion-2 in metres is required")
    if not number(sec) or sec <= 0 or abs(sec * M.hz - round(sec * M.hz)) > 1e-4: bad.append(f'seconds is {sec!r}, not a whole number of samples')
    else: want = round(sec * M.hz) + 1
    if want is not None and M.n != want: bad.append(f'{M.n} samples, {want} expected')
    t = np.array([s['t'] if number(s.get('t')) else math.nan for s in M.samples], float)
    off = np.flatnonzero(~(np.abs(t - np.arange(M.n) / M.hz) <= TIME_TOL / M.hz))
    if off.size: bad.append(f'{off.size} samples not at their time, first is sample {off[0]} at {t[off[0]]} s instead of {off[0] / M.hz:.6f}')
    for w in M.actors:
        if len(runs(M.present[w])) > 1: bad.append(f'{w} is missing from some samples in the middle')
    R = [finding('TMP-01', 'FAIL' if bad else 'PASS', 'all', (off[0], off[-1]) if off.size else (0, M.n - 1), 'seconds x hz + 1 samples, sample i at i / hz',
                 '; '.join(bad) or f'{M.n} samples at {M.hz:g} a second, all on time', (min(M.n, want or 0), want or 1), hz=M.hz)]
    if M.hz < MIN_HZ: R.append(finding('TMP-01', 'NEEDS REVIEW', 'all', (0, M.n - 1), f'{MIN_HZ} samples a second or more', f'{M.hz:g}: a fault can sit between two samples', (0, 1), hz=M.hz))
    for w in M.actors:
        if not M.present[w].all(): R.append(finding('TMP-01', 'NEEDS REVIEW', w, (0, M.n - 1), 'everyone is there from the first sample to the last', f'{w} comes or goes inside the movement', (M.present[w].sum(), M.n), hz=M.hz))
    return R


def order(M):
    R = []; exp = 'the whole body never steps back for one sample against the samples on both sides, and never stops for one sample inside a movement'
    for w in M.actors:
        P = np.concatenate([M.X[w][j] for j in sorted(M.X[w])], 1); have = int(np.isfinite(P).all(1).sum()); D = np.nan_to_num(np.diff(P, axis=0)); L = norm(D); floor = max(1e-7, 4 * M.q * math.sqrt(D.shape[1]))
        cos = lambda i, j: dot(D[i], D[j]) / np.maximum(1e-12, L[i] * L[j])
        a, b, c = slice(None, -2), slice(1, -1), slice(2, None); near = np.minimum(L[a], L[c])
        back = (near > floor) & (L[b] > np.maximum(floor, .3 * near)) & (cos(a, b) < -.5) & (cos(b, c) < -.5)
        stall = (near > 10 * floor) & (L[b] < .05 * near) & (cos(a, c) > .5)
        i = np.flatnonzero(back | stall) + 2
        R.append(finding('TMP-02', 'FAIL' if i.size else 'PASS', w, (i[0], i[-1]) if i.size else (0, M.n - 1), exp, f'{i.size} sample(s) out of order or repeated, first is sample {i[0]}' if i.size else 'every sample follows from the one before', (have, M.n), hz=M.hz))
    return R


def evidence(M):
    R = []; exp = 'every joint of the contract, finite, in every sample, and the skeleton file on record'
    for w in M.actors:
        here = M.present[w]; have = {j: np.isfinite(p).all(1) for j, p in M.X[w].items()}
        gone = [j for j in BODY + HANDS if j not in have or not have[j].any()]
        holes = {j: int((here & ~h).sum()) for j, h in have.items() if h.any() and (here & ~h).any()}
        if holes: R.append(finding('TMP-03', 'FAIL', w, (0, M.n - 1), exp, 'joints that are there in some samples and not in others: ' + ', '.join(f'{j} ({n})' for j, n in list(holes.items())[:6]), (0, len(holes)), 'joints', hz=M.hz))
        lack = [f"{len(gone)} joints: {', '.join(gone[:8])}{' ...' if len(gone) > 8 else ''}"] if gone else []; blind = 0
        for name, v, note in (('facing', M.facing[w], ''), ('head_facing', M.head_facing[w], ' (the turn of the head cannot be measured from neck, head and head_top)')):
            if (here & ~(norm(v) > .5)).any(): lack.append(name + note); blind += 1
        total = len(BODY + HANDS) + 2
        R.append(finding('TMP-03', 'NEEDS REVIEW' if lack else 'PASS', w, (0, M.n - 1), exp, 'not in the data: ' + '; '.join(lack) if lack else 'complete', (total - len(gone) - blind, total), 'joints', hz=M.hz))
        v, why = M.skeleton_problem.get(w, ('PASS', 'the skeleton file is the one the movement names'))
        R.append(finding('TMP-03', v, w, (0, M.n - 1), exp, why, (int(v == 'PASS'), 1), 'skeleton file', hz=M.hz))
    return R


def joint_motion(M):
    """TMP-04, TMP-05, TMP-06"""
    R = []
    for w in M.actors:
        hit = mask_of(M, w, 'impact', 2 * steps(M, FINE)); V, A, J = {}, {}, {}
        for j, P in M.X[w].items():
            g = group(j); fail, look = ACCEL[g]; more = lambda first, size, times: np.where(part(hit, first, size), times, 1.)
            v = speed(M, P); lim = SPEED[g] * more(1, v.size, EVENT_SPEED); V[j] = (v, lim, lim, 1)
            a, k = accel(M, P); f = more(k, a.size, EVENT_ACCEL); A[j] = (a, fail * f, look * f, k)
            b, k = jerk(M, P); f = more(k, b.size, EVENT_ACCEL) * 2 / JERK_TIME; J[j] = (b, fail * f, look * f, k)
        a, k = accel(M, M.joint(w, 'pelvis') * [1, 0, 1], FRAME); lim = GROUND_ACCEL * np.where(part(hit, k, a.size), EVENT_ACCEL, 1.); A['pelvis along the ground'] = (a, lim, lim, k)
        R += judge(M, 'TMP-04', w, V, 'trunk 9.5, head 11, all other joints 17 m/s; 1.2 times in a measured impact', 'm/s')
        R += judge(M, 'TMP-05', w, A, f'trunk and head {ACCEL["trunk"][0]:g}, other joints {ACCEL["other"][0]:g}, trunk along the ground {GROUND_ACCEL:g} m/s2; twice that in a measured impact', 'm/s2')
        R += judge(M, 'TMP-06', w, J, 'the acceleration limit is not reversed in less than 1/60 s', 'm/s3')
    return R


def turning(M):
    R = []
    for w in M.actors:
        turn = mask_of(M, w, 'turn', 1); T, A = {}, {}
        for name, F, width in (('pelvis', pelvis_frame(M, w), .1), ('chest', chest_frame(M, w), .2)):
            v, a, k = spin(M, F, width); T[name] = (v, *(np.where(turn[1:], TURN['turn'][i], TURN['plain'][i]) for i in (0, 1)), 1)
            f = np.where(part(mask_of(M, w, 'turn', k) | mask_of(M, w, 'impact', k), k, a.size), 2., 1.); A[name + ' (acceleration)'] = (a, TURN_ACCEL[0] * f, TURN_ACCEL[1] * f, k)
        R += judge(M, 'TMP-07', w, T, 'the body turns at 1080 degrees a second at most, 2160 in a turn that is declared and measured', 'degrees/s')
        R += judge(M, 'TMP-07', w, A, f'the turn builds at {TURN_ACCEL[0]:g} degrees/s2 at most, twice that in a measured turn or impact', 'degrees/s2')
    return R


def measured_front(M, w):
    """front of the body from its own left and right: hips and shoulders together, square to the spine"""
    J = lambda j: M.joint(w, j); return frame(J('Lhip') - J('Rhip') + J('Lshoulder') - J('Rshoulder'), J('neck') - J('pelvis'))


def facing(M):
    R = []
    for w in M.actors:
        F = measured_front(M, w); told = unit(across(M.facing[w], F[:, 1]))
        R += judge(M, 'TMP-08', w, {'declared facing against the skeleton': (angle(told, F[:, 2]), *FACING, 0)}, f'within {FACING[0]:g} degrees: the front follows from which side is left', 'degrees')
    return R


def head(M):
    R = []; exp = 'the head is no more than 80 degrees from the chest, round the spine or tilted, and turns no faster than a body may'
    for w in M.actors:
        C = chest_frame(M, w); up = C[:, 1]; h = M.head_facing[w]; tall = M.joint(w, 'head_top') - M.joint(w, 'neck')
        T = {'tilt from the spine': (angle(unit(tall), up), HEAD_ANGLE, HEAD_ANGLE, 0), 'turn from the chest': (angle(unit(across(h, up)), C[:, 2]), HEAD_ANGLE, HEAD_ANGLE, 0)}
        R += judge(M, 'TMP-09', w, T, exp + '' if np.isfinite(h).any() else exp + ' (no head_facing in the data: a head turned the wrong way cannot be seen)', 'degrees')
        v, a, k = spin(M, frame(np.cross(tall, h), tall), .2); turn = mask_of(M, w, 'turn', 1)[1:]
        R += judge(M, 'TMP-09', w, {'turning speed': (v, *(np.where(turn, TURN['turn'][i], TURN['plain'][i]) for i in (0, 1)), 1)}, exp, 'degrees/s')
        R += judge(M, 'TMP-09', w, {'turning acceleration': (a, 2 * TURN_ACCEL[0], 2 * TURN_ACCEL[1], k)}, exp, 'degrees/s2')
    return R


def bend_turn(F, root, mid, end):
    """degrees the bend side turned about the limb between samples, in the body's own axes, with the swing of the limb taken out (as MOV-10).
    Zero where the limb is bent under 15 degrees: a straight limb has no bend side."""
    a = local(F, unit(end - root)); p = unit(across(local(F, mid - root), a)); flex = angle(mid - root, end - mid)
    a0, a1, p0, p1 = a[:-1], a[1:], p[:-1], p[1:]; v = np.cross(a0, a1); c = dot(a0, a1)[:, None]
    p0 = p0 + np.cross(v, p0) + np.cross(v, np.cross(v, p0)) / np.maximum(1e-9, 1 + c)        # carry the old bend side along with the limb
    return np.where(np.minimum(flex[:-1], flex[1:]) < 15, 0., np.degrees(np.arctan2(dot(np.cross(p0, p1), a1), dot(p0, p1))))


def bend_jumps(M, turned, root, end):
    """MOV-10's two pattern rules on a sliding film frame of time: 45 degrees or more with quiet before and after; 30 or more with the limb held still"""
    k = steps(M, FRAME); c = np.concatenate([[0.], np.cumsum(turned)]); W = np.abs(c[k:] - c[:-k]); quiet = np.pad(W, k)
    moved = lambda P: norm(P[k:] - P[:-k])
    jump = (W >= 45) & (quiet[:-2 * k] < W / 4) & (quiet[2 * k:] < W / 4); held = (W >= 30) & (moved(end) < .015) & (moved(root) < .03)
    return np.where(jump | held | ~np.isfinite(W), W, 0.)


LIMB = dict(elbow=('shoulder', 'elbow', 'wrist'), knee=('hip', 'knee', 'ankle'), wrist=('elbow', 'wrist', 'hand'), ankle=('knee', 'ankle', 'ball'))


def limbs(M):
    R = []; exp = 'elbow and wrist 2500, knee and ankle 2000, shoulder and hip 2160 degrees a second at most (MOV-11, MOV-10); the bend keeps its side'
    for w in M.actors:
        speeds, builds, bends, jumps = {}, {}, {}, {}; k = steps(M, 1 / 60); body = dict(elbow=chest_frame(M, w), knee=pelvis_frame(M, w))
        free = np.where(speed(M, M.joint(w, 'pelvis') * [1, 0, 1]) > RUN_SPEED, FLEX_REVIEW['run'], FLEX_REVIEW['free'])
        for s in SIDES:
            for name, chain in LIMB.items():
                a, b, c = (M.joint(w, s + j) for j in chain); f = angle(b - a, c - b); short = np.minimum(norm(b - a), norm(c - b)); noise = math.degrees(4 * math.sqrt(3) * M.q / max(.02, short[np.isfinite(short)].min(initial=1.)))
                still = speed(M, c) < .015 * 24                          # the end of the limb held still, as MOV-11
                speeds[s + name] = (less(np.abs(np.diff(f)), noise) * M.hz, FLEX[name], np.where(still, FLEX_REVIEW['held'], free), 1)
                builds[s + name] = (less(np.abs(f[2 * k:] - 2 * f[k:-k] + f[:-2 * k]), 4 * noise) * (M.hz / k)**2, *FLEX_ACCEL, k)
                if name in body:
                    tw = bend_turn(body[name], a, b, c); bends[s + name + ' bend side'] = (less(np.abs(tw), 4 * noise) * M.hz, *BEND, 1); jumps[s + name + ' bend side'] = (bend_jumps(M, tw, a, c), 1., 1., 0)
            for name, F, a, b in (('shoulder', body['elbow'], 'shoulder', 'elbow'), ('hip', body['knee'], 'hip', 'knee')):
                d = local(F, unit(M.joint(w, s + b) - M.joint(w, s + a))); speeds[s + name] = (less(angle(d[:-1], d[1:]), math.degrees(40 * M.q)) * M.hz, FLEX[name], free, 1)
        R += judge(M, 'TMP-10', w, speeds, exp, 'degrees/s') + judge(M, 'TMP-10', w, bends, exp, 'degrees/s')
        R += judge(M, 'TMP-10', w, builds, f'joint angles build speed at {FLEX_ACCEL[0]:g} degrees/s2 at most', 'degrees/s2')
        R += judge(M, 'TMP-10', w, jumps, 'the bend does not jump to a new side within 1/24 s, or swing round while the limb is held still', 'degrees in 1/24 s')
    return R


def sides(M):
    R = []; exp = 'the left and the right joint never change places between two samples'
    for w in M.actors:
        bad, judged = [], 0
        for j in SIDED:
            L, Q = M.joint(w, 'L' + j), M.joint(w, 'R' + j); stay = norm(np.diff(L, axis=0)) + norm(np.diff(Q, axis=0)); swap = norm(L[1:] - Q[:-1]) + norm(Q[1:] - L[:-1])
            judged += bool(np.isfinite(stay).all()); bad += [(int(i) + 1, j) for i in np.flatnonzero((stay > .04) & (swap < stay / 2))]
        R.append(finding('TMP-11', 'FAIL' if bad else 'PASS', w, (min(bad)[0], max(bad)[0]) if bad else (0, M.n - 1), exp, 'change places: ' + ', '.join(f'{j} at sample {i}' for i, j in sorted(bad)[:6]) if bad else 'every pair keeps its sides', (judged, len(SIDED)), 'pairs', hz=M.hz))
    return R


BONES = [('pelvis', 'spine1'), ('spine1', 'spine2'), ('spine2', 'chest'), ('chest', 'neck'), ('neck', 'head'), ('head', 'head_top')]
BONES += [(s + a, s + b) for s in SIDES for a, b in (('clavicle', 'shoulder'), ('shoulder', 'elbow'), ('elbow', 'wrist'), ('wrist', 'hand'), ('hip', 'knee'), ('knee', 'ankle'), ('ankle', 'heel'), ('ankle', 'ball'), ('heel', 'ball'), ('ball', 'toe'))]
BONES += [('pelvis', s + 'hip') for s in SIDES] + [(s + 'wrist', f'{s}{f}1') for s in SIDES for f in FINGERS] + [(f'{s}{f}{n}', f'{s}{f}{n + 1}') for s in SIDES for f in FINGERS for n in (1, 2, 3)]


def lengths(M):
    R = []
    for w in M.actors:
        T = {}
        for a, b in BONES:
            d = norm(M.joint(w, a) - M.joint(w, b)); usual = M.size(w, 'rest_m', f'{a}-{b}') or (float(np.nanmedian(d)) if np.isfinite(d).any() else math.nan)
            T[f'{a} to {b}'] = (less(np.abs(d - usual), math.sqrt(3) * M.q) / usual if usual > 1e-6 else np.full(M.n, np.nan), LENGTH, LENGTH, 0)
        R += judge(M, 'TMP-12', w, T, "every bone within 3 percent of the skeleton's length (rest_m), or of its own usual length when the skeleton gives none", 'of its length')
    return R


def event_shown(M, w, kind, i):
    """(what was measured, what is missing) for one declared event over the samples i"""
    if kind == 'turn':
        f = measured_front(M, w)[:, 2] * [1, 0, 1]; g = float(angle(f[i[0]], f[i[-1]]))
        return f'turns {g:.0f} degrees', [] if g >= 30 else ['the body turns less than 30 degrees in it']                                # [engineering choice]
    if kind == 'impact':
        def peak(J): return max(float(np.nanmax(a[max(0, i[0] - k):max(1, i[-1] - k + 1)], initial=0.)) for a, k in (accel(M, M.joint(w, j)) for j in J))
        trunk, limb = peak(('pelvis', 'chest', 'head')), peak([s + j for s in SIDES for j in ('hand', 'elbow', 'knee', 'ankle')])
        return f'trunk {trunk:.0f}, limbs {limb:.0f} m/s2', [] if trunk >= 20 or limb >= 100 else ['no blow: 20 m/s2 in the trunk or 100 in a limb is needed']  # [engineering choice]
    y = M.joint(w, 'pelvis')[:, 1]; k = steps(M, FRAME); a = (y[2 * k:] - 2 * y[k:-k] + y[:-2 * k]) * (M.hz / k)**2
    low = float(np.nanmin(a[max(0, i[0] - k):max(1, i[-1] - k + 1)], initial=9.)); rise, drop = float(y[i].max() - y[i[0]]), float(y[i[0]] - y[i].min()); why = []
    if not low <= -5: why.append('it never falls freely (FRC-04: 5 m/s2 or more)')
    if kind == 'fall' and not drop >= .15: why.append('the pelvis drops less than 0.15 m')                                               # [engineering choice]
    if kind == 'jump' and not rise >= .05: why.append('the pelvis rises less than 0.05 m')                                               # [engineering choice]
    return f'lowest vertical acceleration {low:.1f} m/s2, rises {rise:.2f} m, drops {drop:.2f} m', why


def events(M):
    """TMP-13. Only what is measured here may raise a limit elsewhere, so this runs first."""
    R = []; M.allowed = {}; exp = 'a declared event has an actor, a reason and a fitting length, and the movement shows it'
    for n, e in enumerate(M.events):
        kind, w, t = e.get('kind'), e.get('actor'), e.get('t'); name = f'{w}: {kind} event {n}'
        i = M.index(t) if interval(t) else np.arange(0)
        if kind not in EVENT_LONGEST or w not in M.actors or i.size < 2: R.append(finding('TMP-13', 'FAIL', name, (0, 0), exp, f'unusable event: kind {kind!r}, actor {w!r}, t {t!r}', (0, 1), 'events', hz=M.hz)); continue
        seen, why = event_shown(M, w, kind, i)
        if not str(e.get('reason') or '').strip(): why.append('no reason is given')
        if t[1] - t[0] > EVENT_LONGEST[kind]: why.append(f'{t[1] - t[0]:.2f} s is longer than a {kind} may be ({EVENT_LONGEST[kind]:g} s)')
        if not why: M.allowed.setdefault((w, kind), []).append(e)
        R.append(finding('TMP-13', 'FAIL' if why else 'PASS', name, (i[0], i[-1]), exp, '; '.join(why + [seen]), (1, 1), 'events', hz=M.hz))
    return R or [finding('TMP-13', 'PASS', 'all', (0, M.n - 1), exp, 'no events are declared, so no limit is raised', (1, 1), 'event lists', hz=M.hz)]


def check(data, skeletons=None):
    """data: a motion-2 dict. skeletons: {actor: path of the skeleton file}. Returns findings."""
    M, bad = opened(data, skeletons, REGISTRY)
    if bad: return bad
    return guarded(M, [('TMP-13', lambda: events(M)), ('TMP-01', lambda: timeline(M)), ('TMP-02', lambda: order(M)), ('TMP-03', lambda: evidence(M)), ('TMP-04', lambda: joint_motion(M)), ('TMP-07', lambda: turning(M)),
                       ('TMP-08', lambda: facing(M)), ('TMP-09', lambda: head(M)), ('TMP-10', lambda: limbs(M)), ('TMP-11', lambda: sides(M)), ('TMP-12', lambda: lengths(M))])


def entry(id, purpose, applies_to, unit, tolerance, source, controls, faults, family='movement', department='animation', inputs=('motion-2',)):
    return dict(id=id, family=family, purpose=purpose, applies_to=applies_to, inputs=list(inputs), unit=unit, tolerance=tolerance, tolerance_source=source, department=department, severity='blocking', controls=controls, faults=faults)


_ALL = ['still', 'walk', 'run', 'turn', 'stop']
REGISTRY = [
    entry('TMP-01', 'the movement has every sample at its time', 'movement', 'samples', {'time_of_a_sample': TIME_TOL, 'min_hz': MIN_HZ}, 'TL-01, TL-02; engineering choice', _ALL, ['missing sample', 'times shuffled']),
    entry('TMP-02', 'samples are in order', 'actor', 'samples', 'none', 'engineering choice', _ALL, ['two poses swapped', 'pose repeated']),
    entry('TMP-03', 'joints and skeleton are there', 'actor', 'joints', 'none', 'FOUNDATION.md joint names', _ALL, ['joint missing for one sample', 'skeleton file changed'], inputs=('motion-2', 'skeleton')),
    entry('TMP-04', 'joint speed', 'actor', 'samples', SPEED, 'movement.py MOV-02', _ALL, ['hand jumps for one sample']),
    entry('TMP-05', 'joint acceleration', 'actor', 'samples', {**ACCEL, 'ground': GROUND_ACCEL}, 'blocking.py BLK-02 along the ground; others engineering choice derived from MOV-02', _ALL, ['hand jerks 5 cm']),
    entry('TMP-06', 'joint jerk', 'actor', 'samples', {'reversal_s': JERK_TIME}, 'engineering choice', _ALL, ['pelvis pops 1 cm for one sample']),
    entry('TMP-07', 'body turning', 'actor', 'samples', {**TURN, 'accel': TURN_ACCEL}, 'MOV-10 90 degrees a frame at 24; halved when undeclared; acceleration engineering choice', _ALL, ['body turns 180 in one sample', 'declared turn does not excuse a flip']),
    entry('TMP-08', 'declared facing is the real one', 'actor', 'samples', FACING, 'engineering choice', _ALL, ['declared facing reversed']),
    entry('TMP-09', 'head against chest', 'actor', 'samples', HEAD_ANGLE, 'movement.py MOV-04; speed as TMP-07', _ALL, ['head flipped for one sample']),
    entry('TMP-10', 'limb joint speed and bend side', 'actor', 'samples', {**FLEX, 'accel': FLEX_ACCEL, 'bend': BEND}, 'movement.py MOV-10, MOV-11; acceleration engineering choice', _ALL, ['elbow snaps', 'knee bends to the other side']),
    entry('TMP-11', 'left and right keep their sides', 'actor', 'pairs', 'none', 'engineering choice', _ALL, ['legs swap for good in one sample']),
    entry('TMP-12', 'bone length', 'actor', 'samples', LENGTH, 'movement.py MOV-08', _ALL, ['forearm 5 percent long']),
    entry('TMP-13', 'declared events are real', 'event', 'events', EVENT_LONGEST, 'FRC-04; others engineering choice', ['turn', 'fall over an edge'], ['impact declared, nothing hits', 'turn declared, no turn']),
]


def main(check):
    """GATE.py MOTION.json [SKELETON.json ...]: skeleton files are matched to actors by their hash"""
    d = json.loads(Path(sys.argv[1]).read_text()); by_hash = {hashlib.sha256(Path(p).read_bytes()).hexdigest(): p for p in sys.argv[2:]}
    R = check(d, {w: by_hash[h] for w, h in (d.get('skeletons') or {}).items() if h in by_hash})
    for r in R: print(r['verdict'], r['rule'], r['entity'], r['frames'], '|', r['observed'])
    bad = any(r['verdict'] == 'FAIL' for r in R); print('FAIL' if bad else 'NEEDS REVIEW' if any(r['verdict'] != 'PASS' for r in R) else 'PASS'); sys.exit(1 if bad else 0)


if __name__ == '__main__': main(check)
