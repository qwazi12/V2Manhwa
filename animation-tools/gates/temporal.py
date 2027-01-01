"""TEMPORAL GATE for motion-3 movement (FOUNDATION.md). temporal.py MOTION.json
Every rule looks at EVERY native sample, never only at the 24, 48 or 60 export frames, and every limit is per second, so a movement
gets the same answer at any sample rate. Nothing here trusts the plan: an event is a claim that is measured first (TMP-13).

TMP-01 timeline        whole-number samples 0 to N with both ends, none missing, repeated or out of place; presence covers them all
TMP-02 order           no sample goes back against both its neighbours, none is a repeat in the middle of a movement
TMP-03 evidence        every joint and rotation is there and finite in every sample; the skeleton file is the one on record
TMP-04 speed           trunk 9.5, head 11, everything else 17 m/s                                  (MOV-02)
TMP-05 acceleration    of every joint, and of the trunk along the ground
TMP-06 jerk            of every joint, and shaking: a path that turns back at every step, of any size over a millimetre
TMP-07 body turn       turning speed and acceleration of pelvis and chest, from the skeleton's own left and right
TMP-08 agreement       joints are where root and local rotations put them; the root faces where left and right say
TMP-09 head            no more than 80 degrees from the chest (MOV-04), and how fast it turns
TMP-10 limb joints     elbow, knee, wrist, ankle, shoulder, hip: speed, acceleration, side of the bend  (MOV-10, MOV-11)
TMP-11 left and right  never change places from one sample to the next
TMP-12 bone length     within 3 percent                                                             (MOV-08)
TMP-13 events          an impact, turn, fall or jump that the plan declares is really there

ROUNDING. Differences of rounded numbers look like acceleration. The rounding step of the file is found from the numbers themselves,
and what it can add at most is taken off each difference. When that is more than the limit itself, nothing was measured: NEEDS REVIEW.
STEPS. Acceleration, jerk and turning acceleration use a fixed step in SECONDS, so they do not change with the sample rate. A fixed step is blind to
whatever repeats inside it (a shake at every sample gives exactly 0), so two measurements over ONE native sample stand beside it: the
acceleration itself, and the size in millimetres or degrees of a movement that turns back at every step (`shake`). Native jerk is not used:
at 480 samples a second and four decimals rounding alone gives 76,000 m/s3.
The first and last few samples have no centred difference of their own; they are inside the first and the last one that exists."""
import hashlib, json, math, sys
from pathlib import Path
from fractions import Fraction
import numpy as np

RULES = VERSION = 'tmp-4'
SIDES = 'LR'
SIDED = ('clavicle', 'shoulder', 'elbow', 'wrist', 'hand', 'hip', 'knee', 'ankle', 'heel', 'ball', 'toe')
MIDDLE = ('pelvis', 'spine1', 'spine2', 'chest', 'neck', 'head', 'head_top')
FINGERS = ('thumb', 'index', 'middle', 'ring', 'little')
BODY = MIDDLE + tuple(s + j for s in SIDES for j in SIDED)
HANDS = tuple(f'{s}{f}{n}' for s in SIDES for f in FINGERS for n in range(1, 5))
TRUNK = ('pelvis', 'spine1', 'spine2', 'chest', 'Lhip', 'Rhip')
HEAD = ('neck', 'head', 'head_top')
PARENT = {'pelvis': None, 'spine1': 'pelvis', 'spine2': 'spine1', 'chest': 'spine2', 'neck': 'chest', 'head': 'neck', 'head_top': 'head'}
for _s in SIDES:
    for _j, _p in dict(clavicle='chest', shoulder='clavicle', elbow='shoulder', wrist='elbow', hand='wrist', hip='pelvis', knee='hip', ankle='knee', heel='ankle', ball='ankle', toe='ball').items(): PARENT[_s + _j] = _p if _p in MIDDLE else _s + _p
    for _f in FINGERS: PARENT.update({f'{_s}{_f}{n}': f'{_s}{_f}{n - 1}' if n > 1 else _s + 'wrist' for n in range(1, 5)})
JOINTS = tuple(PARENT)
TURNING = tuple(j for j in JOINTS if j != 'pelvis' and j in PARENT.values())      # joints with something after them: these need a rotation

MIN_HZ = 96                      # below this a fault can sit between samples: NEEDS REVIEW               [engineering choice]
QUATERNION = 1e-6                # how far a rotation may be from unit length                                        (FOUNDATION.md)
AGREE = .001                     # m between a joint and where the rotations put it: rounding only, as SKL-03         [engineering choice]
SPEED = dict(trunk=9.5, head=11., other=17.)                       # m/s, movement.py LIM and OTHER
EVENT_SPEED = 1.2                                                   # movement.py: 1.2 times while thrown
FINE, FRAME = 1 / 120, 1 / 24    # seconds: the step for acceleration and jerk; one film frame at the baseline rate
# m/s2 (fail, review). Limb: a hand at the 17 m/s limit on a 0.6 m arm needs 17*17/0.6 = 480. Trunk and head: about 15 g. [engineering choice]
ACCEL = dict(trunk=(150., 75.), head=(150., 75.), other=(480., 240.))
SHAKE = (.0005, .00025)          # m a joint goes and comes back within steps of 1/120 s or less: no body shakes 60 times a second [engineering choice]
SHAKE_TURN = (1., .5)            # degrees, the same for a turning part: 1 degree is 1.7 mm at the skin of a head      [engineering choice]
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
FACING = (60., 35.)              # degrees between the root's front and the measured one                              [engineering choice]
LENGTH = .03                     # movement.py MOV-08
EVENT_LONGEST = dict(impact=.25, turn=2., fall=5., jump=2.)         # s: a claim cannot cover a whole scene          [engineering choice]


# ---- findings ------------------------------------------------------------------------------------------------------------------
def runs(mask):
    """unbroken stretches of True: [(first, last)]"""
    d = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(mask, int), [0]])))
    return [(int(a), int(b) - 1) for a, b in zip(d[::2], d[1::2])]


def finding(M, rule, verdict, entity, expected, observed, judged=None, need=None, unit='sample', at=None, kind='measured', about='', source='joints'):
    """One record of the shared contract. For samples, judged and need are masks; for other units they are lists of ids. A PASS that lacks
    part of what was needed, or rests on anything but a measurement, becomes NEEDS REVIEW here, so no rule can forget it."""
    if unit == 'sample':
        n = M.n if M else 0; full = np.zeros(n, bool); judged = full if judged is None else np.asarray(judged, bool); need = np.ones(n, bool) if need is None else np.asarray(need, bool)
        gone = [list(r) for r in runs(need & ~judged)]; units = [list(r) for r in runs(judged & need)]; empty = not (need & judged).any()
    else:
        judged, need = list(judged or []), list(need or []); units = judged; gone = [x for x in need if x not in judged]; empty = not judged
    if verdict == 'PASS' and (gone or empty or kind not in ('measured', 'reviewed')):
        verdict = 'NEEDS REVIEW'; observed += f' | not judged: {unit} {gone[:6]}' if gone or empty else f' | evidence is {kind}'
    if at is None: at = (units[0][0], units[-1][1]) if unit == 'sample' and units else (0, max(0, (M.n if M else 1) - 1))
    art, sha = (M.artifact, M.sha) if M else ('', '')
    where = ','.join(f'{a}-{b}' for a, b in units) if unit == 'sample' else ','.join(map(str, units)) or 'none of ' + ','.join(map(str, need))
    ids = [rule, entity, f'{unit}:{about + ":" if about else ""}{where or "none"}', art, M.version if M else '', M.fingerprint if M else '', sha, VERSIONS.get(rule[:3], '?')]      # contract 2.1, item 4; the gate's version is that of its rules
    row=dict(key='|'.join(ids), rule=rule, verdict=verdict, shot='all', frames=[int(at[0]), int(at[1])], frame_base='native samples', expected=expected, observed=observed,
                entity=entity, unit=unit, units=units, missing=gone, fingerprint=ids[5], artifact_version=ids[4], evidence=dict(kind=kind, artifact=art, sha256=sha, checker=f'gates/{CHECKER.get(rule[:3], "?")}', checker_version=VERSIONS.get(rule[:3], '?'), source=source))
    if M and rule=='SUP-03' and unit=='sample' and about:
        # Preserve identity *only* for an exact native ground contact whose
        # primary claim checker supplied that contact's ID. The runner
        # rebuilds keys from unit_id and otherwise loses same-tick patches.
        # Supplemental grip/transition/pressure findings are not relabeled.
        hits=[c for c in M.data.get('contacts',[]) if c.get('id')==about and entity==f"{c.get('a',{}).get('actor')}|{c.get('b',{}).get('surface')}" and c.get('b',{}).get('object')]
        if len(hits)==1:row.update(unit_id=ids[2],native_contact_id=about)
    return row
CHECKER = dict(TMP='temporal.py', SUP='support.py', GRP='grasp.py'); VERSIONS = dict(TMP=VERSION)


def spread(M, ok, first, need):
    """which samples a centred measurement answers for: its own, and the few at the ends of a presence where no centred one exists"""
    out = np.zeros(M.n, bool); out[first:first + len(ok)] = ok; tail = M.n - first - len(ok)
    for a, b in runs(need):
        if a + first <= b and out[a + first]: out[a:a + first] = True
        if b - tail >= a and out[b - tail]: out[b - tail:b + 1] = True
    return out


def judge(M, rule, entity, tracks, expected, unit, need=None, source='joints'):
    """tracks: {label: (values, fail limit, review limit, sample number of the first value)}; a limit is a number or one per value.
    Every label over a limit is its own finding, so nothing hides behind a worse one. A value that is not a number is evidence that is missing."""
    need = M.need[entity] if need is None else need; out, good, seen, worst = [], [], need.copy(), (-1., '', 0)
    for label, (v, fail, review, first) in tracks.items():
        v = np.asarray(v, float); ok = np.isfinite(v); x = np.where(ok, v, -np.inf); has = spread(M, ok, first, need)
        verdict, limit = ('FAIL', fail) if (x > fail).any() else ('NEEDS REVIEW', review)
        over = x > limit
        if over.any():
            i = np.flatnonzero(over); k = int(np.argmax(np.where(over, x, -np.inf))); lim = np.broadcast_to(limit, v.shape)[k]
            out.append(finding(M, rule, verdict, entity, expected, f'{label}: {x[k]:.4g} {unit} at sample {k + first} ({(k + first) / M.hz:.4f} s), over {lim:.4g}; {i.size} sample(s)', has, need, at=(i[0] + first, i[-1] + first), about=label, source=source))
            continue
        good.append(label); seen &= has
        if ok.any() and x.max() > worst[0]: worst = (float(x.max()), label, int(x.argmax()) + first)
    if good: out.append(finding(M, rule, 'PASS', entity, expected, f'{len(good)} measured: largest {worst[0]:.4g} {unit} ({worst[1]}, sample {worst[2]})' if worst[1] else 'nothing could be measured', seen, need, about=f'{unit}, {good[0]} and {len(good) - 1} more', source=source))
    return out or [finding(M, rule, 'NEEDS REVIEW', entity, expected, 'nothing could be measured: the joints are not in the data', None, need)]


def guarded(M, rules):
    """A check that raises is a FAIL, never a silence."""
    out = []
    for rule, fn in rules:
        try: out += fn()
        except Exception as e: out.append(finding(M, rule, 'FAIL', 'all', 'the check runs to its end', f'the check stopped: {type(e).__name__}: {e}'))
    return out


def answered(M, findings, registry, none, stuck=()):
    """Every rule of a gate answers. none: {rule: why there is nothing of its kind here}; those give NOT APPLICABLE.
    stuck: rules that could not start because the claim they judge is broken; those give NEEDS REVIEW. Any other silence is a FAIL."""
    have = {f['rule'] for f in findings}; out = list(findings)
    for r in registry:
        if r['id'] in have: continue
        if r['id'] in stuck and r['id'] not in none: out.append(finding(M, r['id'], 'NEEDS REVIEW', 'all', r['purpose'], 'the claim it judges cannot be used', [], [], r['applies_to'])); continue
        f = finding(M, r['id'], 'NOT APPLICABLE' if r['id'] in none else 'FAIL', 'all', r['purpose'], none.get(r['id'], 'the rule gave no answer'), [], [], r['applies_to'])
        if r['id'] in none: f['reason'] = dict(type='nothing of this kind', text=none[r['id']])
        out.append(f)
    return out


def opened(data, registry, base=None):
    """(Motion, []) or, when there is nothing that can be measured, (None, a FAIL for every rule of the gate)"""
    try:
        M = data if isinstance(data, Motion) else Motion(data, base)
        why = '' if M.hz and M.n >= 8 and M.actors else f'{M.n} samples, {len(M.actors)} actors, hz {M.data.get("hz")!r}'
    except Exception as e: M, why = None, f'the file cannot be read: {type(e).__name__}: {e}'
    if not why: return M, []
    return None, [finding(None, r['id'], 'FAIL', 'all', 'a movement that can be measured', why) for r in registry]


# ---- reading -------------------------------------------------------------------------------------------------------------------
def number(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def whole(v): return isinstance(v, int) and not isinstance(v, bool)
def strict_json(raw):
    # The saved bytes are evidence: duplicate keys and nonfinite values cannot
    # redefine a sample/actor after parsing. In-memory numerical fixtures are
    # still judged by the explicit finite-coordinate rules.
    def pairs(rows):
        out = {}
        for k, v in rows:
            if k in out: raise ValueError(f'duplicate JSON key {k!r}')
            out[k] = v
        return out
    def invalid(v): raise ValueError(f'invalid nonfinite JSON number {v}')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)

def identified(rows, label):
    if not isinstance(rows, list): raise ValueError(f'{label} must be a list')
    seen = set()
    for r in rows:
        k = r.get('id') if isinstance(r, dict) else None
        if not isinstance(k, str) or not k.strip() or k in seen:
            raise ValueError(f'{label}: missing or duplicate id {k!r}')
        seen.add(k)
    return seen

def vector(v, n=3): return [float(x) for x in v] if isinstance(v, (list, tuple)) and len(v) == n and all(number(x) for x in v) else [math.nan] * n


def rounding(v):
    """the step the numbers were rounded to, found from the numbers: 0.0001 if every one has four decimals or fewer; 0 when not rounded"""
    v = v[np.isfinite(v)]
    for d in range(2, 9):
        if v.size and np.abs(v * 10**d - np.round(v * 10**d)).max() < 1e-5: return 10.**-d
    return 0.


def matrices(q):
    """(samples, 4) quaternions [w, x, y, z], as in the skeleton file -> (samples, 3, 3). Not-a-number unless the length is 1 within 1e-6.
    q and -q give the same matrix, so a change of sign is not a turn."""
    n = norm(q); q = np.where((np.abs(n - 1) <= QUATERNION)[:, None], q / np.maximum(n, 1e-9)[:, None], np.nan); w, x, y, z = q.T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)


class Skeleton:
    """What the gates read from a skeleton file (skeleton-1, character/skeleton.py). ALL its field names are here, nowhere else in the gates.
    A patch is a flat closed outline {part, joint, points, normal}. A part is a whole limb as a rounded bone {part, joint, axis: [a, b], radius}.
    mass_kg is not in the format yet: without it weights in kilograms are unknown."""
    def __init__(self, d):
        if (d.get('format'), d.get('basis'), d.get('quaternion'), d.get('species'), d.get('topology')) != ('skeleton-1','rh-yup-m','wxyz','human','human-1'):
            raise ValueError('it is not a supported human skeleton-1 file in rh-yup-m with wxyz rotations')
        joints = d.get('joints') or []
        names = [j.get('name') for j in joints]
        if len(set(names)) != len(names) or set(names) != set(JOINTS) or any(j.get('parent') != PARENT[j['name']] for j in joints):
            raise ValueError('skeleton does not contain the exact human joint topology')
        self.offsets = {j['name']: np.array(vector(j.get('offset'))) for j in d.get('joints') or []}; self.mass = float(d['mass_kg']) if number(d.get('mass_kg')) and d['mass_kg'] > 0 else None
        fine = lambda points: bool(points) and np.isfinite([vector(x) for x in points]).all()
        self.patches = {k: dict(part=p.get('part'), joint=p.get('frame'), points=p['points'], normal=vector(p.get('normal'))) for k, p in (d.get('patches') or {}).items() if p.get('frame') in PARENT and fine(p.get('points')) and fine([p.get('normal')])}
        self.parts = {k: dict(part=k, joint=p.get('frame'), axis=[p['a'], p['b']], radius=float(p['radius'])) for k, p in (d.get('parts') or {}).items() if p.get('frame') in PARENT and fine([p.get('a'), p.get('b')]) and number(p.get('radius')) and p['radius'] > 0}

    def finger(self, name): return (self.parts.get(name) or {}).get('radius')


class Motion:
    """motion-3 as arrays. X[actor][joint] is (samples, 3), turn[actor][joint] (samples, 3, 3) world rotation, not-a-number where missing."""
    def __init__(self, source, base=None):
        if isinstance(source, dict): self.data = source; self.artifact = 'in memory'; raw = json.dumps(source, sort_keys=True).encode(); self.base = Path(base or '.')
        else: self.artifact = Path(source).name; raw = Path(source).read_bytes(); self.data = strict_json(raw); self.base = Path(base or Path(source).parent)
        self.sha = hashlib.sha256(raw).hexdigest(); data = self.data; self.version = str(data.get('version') or 'none')
        parents = {'skeletons': {w: (s or {}).get('sha256') for w, s in (data.get('skeletons') or {}).items()}, 'parents': data.get('parents')}; self.fingerprint = hashlib.sha256(json.dumps([parents, self.sha], sort_keys=True).encode()).hexdigest()
        self.samples = data.get('samples') or []; self.n = len(self.samples); self.exact_hz = rate_fraction(data.get('hz')); self.hz = rate(data.get('hz'))
        self.contacts = data.get('contacts', []); self.events = data.get('events', []); self.surfaces = data.get('surfaces', [])
        object_ids = identified(data.get('objects', []), 'objects')
        identified(self.surfaces, 'surfaces'); identified(self.contacts, 'contacts'); identified(self.events, 'events')
        # Skeleton declarations are part of the actor ledger even when no sample
        # or presence row contains that actor. A hidden/off-camera actor is not erased.
        self.actors = sorted({w for s in self.samples for w in (s.get('actors') or {})} | set(data.get('presence') or {}) | set(data.get('skeletons') or {}))
        self.unsupported_contacts = []
        for c in self.contacts:
            ends = [c.get(x) for x in ('a','b')]
            for end in ends:
                if not isinstance(end, dict) or ('actor' in end)==('object' in end):
                    raise ValueError(f'contact {c["id"]} does not name exactly one actor or object per endpoint')
                if 'actor' in end and end['actor'] not in self.actors: raise ValueError(f'contact {c["id"]} names an unknown actor')
                if 'object' in end and end['object'] not in object_ids: raise ValueError(f'contact {c["id"]} names an unknown object')
            if all('object' in x for x in ends): self.unsupported_contacts.append(c['id'])
        self.X, self.turn, self.root, self.there, self.here, self.need, self.bad_turn = {}, {}, {}, {}, {}, {}, {}
        self.skeleton, self.skeleton_problem, self.allowed = {}, {}, {}
        for w in self.actors:
            rows = [(s.get('actors') or {}).get(w) for s in self.samples]; self.there[w] = np.array([r is not None for r in rows], bool); rows = [r or {} for r in rows]
            self.X[w] = {j: np.array([vector((r.get('joints') or {}).get(j)) for r in rows]) for j in sorted({j for r in rows for j in (r.get('joints') or {})})}
            self.need[w] = self._present(w); self.root[w] = np.array([vector((r.get('root') or {}).get('p')) for r in rows]); self._bind(w)
            q = {j: np.array([vector((r.get('local') or {}).get(j), 4) for r in rows]) for j in TURNING}; q['pelvis'] = np.array([vector((r.get('root') or {}).get('q'), 4) for r in rows])
            self.bad_turn[w] = {j: int((np.abs(norm(v) - 1) > QUATERNION).sum()) for j, v in q.items() if (np.abs(norm(v) - 1) > QUATERNION).any()}; T = self.turn[w] = {'pelvis': matrices(q['pelvis'])}
            for j in TURNING: T[j] = T[PARENT[j]] @ matrices(q[j])
        every = [p.ravel() for x in self.X.values() for p in x.values()]; self.q = rounding(np.concatenate(every)) if every else 0.

    def _present(self, w):
        """samples for which this actor must be in the data: everything but 'absent'. With no presence list, all of them. Whether a camera sees
        the actor is not asked: someone who is out of the picture is checked like everyone else."""
        m = np.ones(self.n, bool)
        for r in (self.data.get('presence') or {}).get(w) or []:
            if r.get('state') == 'absent' and span(r.get('i')): m[r['i'][0]:r['i'][1] + 1] = False
        return m

    def _bind(self, w):
        """a skeleton counts only as a file whose sha256 is the one this movement names"""
        ref = (self.data.get('skeletons') or {}).get(w)
        if not isinstance(ref, dict) or not ref.get('path'): self.skeleton_problem[w] = ('NEEDS REVIEW', 'the movement names no skeleton file'); return
        try:
            root = self.base.resolve(); rel = Path(ref['path'])
            if rel.is_absolute() or '..' in rel.parts: raise ValueError('unsafe skeleton path')
            path = root/rel
            if not path.resolve().is_relative_to(root): raise ValueError('skeleton outside movement root')
            q = root
            for part in rel.parts:
                q = q/part
                if q.is_symlink(): raise ValueError('symlink skeleton path')
            raw = path.read_bytes(); d = strict_json(raw)
        except (OSError, ValueError) as e: self.skeleton_problem[w] = ('FAIL', f'the skeleton file cannot be read: {type(e).__name__}'); return
        got = hashlib.sha256(raw).hexdigest()
        if got != ref.get('sha256'): self.skeleton_problem[w] = ('FAIL', f'the skeleton file is {got[:12]}, the movement names {str(ref.get("sha256"))[:12]}'); return
        # A made-up fixture can be deliberately reused across numerical test
        # actors; a real actor's skeleton identity cannot be silently substituted.
        if d.get('fixture') is not True and d.get('character') != ref.get('character', w):
            self.skeleton_problem[w] = ('FAIL', f'the skeleton character {d.get("character")!r} is not the declared actor character {ref.get("character", w)!r}'); return
        try: self.skeleton[w] = Skeleton(d)
        except (ValueError, KeyError, TypeError, AttributeError) as e: self.skeleton_problem[w] = ('FAIL', f'the skeleton file cannot be used: {e}')

    def joint(self, w, j):
        p = self.X.get(w, {}).get(j)
        return p if p is not None else np.full((self.n, 3), np.nan)

    def patch(self, w, name): return self.skeleton[w].patches.get(name) if w in self.skeleton else None
    def part(self, w, name): return self.skeleton[w].parts.get(name) if w in self.skeleton else None
    def place(self, w, patch, points):
        """points given in the axes of a patch's joint, in the world: (samples, points, 3)"""
        return self.joint(w, patch['joint'])[:, None] + np.einsum('nij,kj->nki', self.turn[w][patch['joint']], np.atleast_2d(np.array(points, float)))
    def into(self, w, patch, P): return np.einsum('nji,nj->ni', self.turn[w][patch['joint']], P - self.joint(w, patch['joint']))
    def index(self, r): return np.arange(max(0, r[0]), min(self.n - 1, r[1]) + 1)


def clocked(M, registry):
    """(findings that end a gate here, or None; is the clock in order). Movement whose clock check failed is not judged at all. Where the clock check asks a person, nothing may PASS."""
    C = timeline(M); bad = [f['observed'] for f in C if f['verdict'] == 'FAIL']; asks = [f['observed'] for f in C if f['verdict'] == 'NEEDS REVIEW']
    return ([finding(M, r['id'], 'FAIL', 'all', 'a movement whose clock check has passed (TMP-01)', 'not judged: ' + '; '.join(bad)) for r in registry] if bad else None), asks
def doubted(F, asks):
    for f in F:
        if asks and f['verdict'] == 'PASS': f.update(verdict='NEEDS REVIEW', observed=f"{f['observed']} | the clock check asks a person: {asks[0]}")
    return F


def rate_fraction(hz):
    if isinstance(hz, (list, tuple)) and len(hz) == 2 and all(whole(x) and x > 0 for x in hz): return Fraction(*hz)
    return Fraction(hz) if whole(hz) and hz > 0 else None

def rate(hz):
    q = rate_fraction(hz)
    if q is None:return None
    try: f=float(q)
    except OverflowError:return None
    return f if math.isfinite(f) and f>0 else None
def span(r): return isinstance(r, (list, tuple)) and len(r) == 2 and all(whole(x) for x in r) and 0 <= r[0] <= r[1]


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
def seen(v, noise, limit):
    """a value can only be judged when rounding alone cannot reach the limit"""
    return v if noise < np.min(limit) else np.full(np.shape(v), np.nan)


def speed(M, P): return less(norm(np.diff(P, axis=0)), math.sqrt(3) * M.q) * M.hz
def accel_noise(M, seconds=FINE): return 2 * math.sqrt(3) * M.q * (M.hz / steps(M, seconds))**2
def jerk_noise(M, seconds=FINE): return 4 * math.sqrt(3) * M.q * (M.hz / steps(M, seconds))**3
def accel(M, P, seconds=FINE):
    """second difference over a fixed time, less the most that rounding could add; the first value belongs to sample k. seconds=0: over one native sample"""
    k = steps(M, seconds)
    return less(norm(P[2 * k:] - 2 * P[k:-k] + P[:-2 * k]) * (M.hz / k)**2, accel_noise(M, seconds)), k
def jerk(M, P, seconds=FINE):
    k = steps(M, seconds)
    return less(norm(P[3 * k:] - 3 * P[2 * k:-k] + 3 * P[k:-2 * k] - P[:-3 * k]) * (M.hz / k)**3, jerk_noise(M, seconds)), k


def shake(M, change, noise):
    """(size at every sample, first sample) of a movement that turns back at every step: change(s) gives the steps over s samples, as vectors.
    Three bends in a row that point against each other, for every step up to 1/120 s; half of the smallest is the size. One sample out of place by d gives d / 2.
    A real change of direction bends one way, or the other way once. noise: the most that rounding can add to one bend"""
    out = None
    for s in range(1, steps(M, FINE) + 1):
        D = change(s); B = D[s:] - D[:-s]; L = norm(B); against = dot(B[s:], B[:-s]) < -.5 * L[s:] * L[:-s]
        if len(B) <= 2 * s: break
        size = np.minimum(np.minimum(L[:-2 * s], L[s:-s]), L[2 * s:]); size = np.where(np.isfinite(size), np.where(against[:-s] & against[s:], size, 0.), np.nan); full = np.zeros(len(D)); full[:] = np.nan
        full[s:s + len(size)] = less(size, noise) / 2                   # the middle of the three bends is at sample 2 s
        full = np.concatenate([np.full(s, np.nan), full])[:M.n]; full = np.concatenate([full, np.full(M.n - len(full), np.nan)]); out = full if out is None else np.fmax(out, full)
    return (np.full(M.n, np.nan) if out is None else out)[2:M.n - 2], 2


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
    """(turning speed at every sample step, turning acceleration over a fixed time, its step, shake in degrees); `width` is the distance the direction was measured across"""
    noise = math.degrees(2 * math.sqrt(3) * M.q / width); k = steps(M, 1 / 60); R = rotation(F, k) * (M.hz / k); v = less(norm(rotation(F, 1)), noise) * M.hz
    a = less(norm(R[k:] - R[:-k]), 2 * noise * M.hz / k) * (M.hz / k); w = shake(M, lambda s: rotation(F, s), 2 * noise)[0]
    return seen(v, noise * M.hz, TURN['plain'][0]), seen(a, 2 * noise * (M.hz / k)**2, TURN_ACCEL[0]), k, seen(w, noise, SHAKE_TURN[1])


def mask_of(M, w, kind, pad=0):
    """samples where a declared event of this kind was MEASURED (TMP-13), so that its higher, still bounded, limit applies"""
    m = np.zeros(M.n, bool)
    for e in M.allowed.get((w, kind), []): i = M.index(e['i']); m[max(0, i[0] - pad):i[-1] + pad + 1] = True
    return m
def part(mask, first, size): return mask[first:first + size]
def group(j): return 'trunk' if j in TRUNK else 'head' if j in HEAD else 'other'


# ---- rules -------------------------------------------------------------------------------------------------------------------
def timeline(M):
    d = M.data; bad = []; N = d.get('samples_n'); i = [s.get('i') for s in M.samples]
    if d.get('format') != 'motion-3' or d.get('basis') != 'rh-yup-m': bad.append(f"format {d.get('format')!r}, basis {d.get('basis')!r}: motion-3 in rh-yup-m is required")
    if not whole(N) or N < 2: bad.append(f'samples_n is {N!r}')
    elif M.n != N: bad.append(f'{M.n} samples, {N} expected')
    right = np.array([whole(x) and x == k for k, x in enumerate(i)], bool); off = np.flatnonzero(~right)
    if off.size: bad.append(f'{off.size} samples out of place, the first stands {off[0]}th and says it is {i[off[0]]!r}')
    want = list(range(N)) if whole(N) and 0 < N < 10**7 else [0]; have = {x for x, ok in zip(i, right) if ok}
    R = [finding(M, 'TMP-01', 'FAIL' if bad else 'PASS', 'all', 'sample k says it is k, from 0 to N with both ends', '; '.join(bad) or f'{M.n} samples at {M.hz:g} a second, all in place', right, at=(off[0], off[-1]) if off.size else None, about='clock')]
    if bad and whole(N): R[0]['missing'] = [x for x in want if x not in have][:50]
    if M.hz < MIN_HZ: R.append(finding(M, 'TMP-01', 'NEEDS REVIEW', 'all', f'{MIN_HZ} samples a second or more', f'{M.hz:g}: a fault can sit between two samples', about='rate'))
    if M.unsupported_contacts:
        R.append(finding(M,'TMP-01','NEEDS REVIEW','all','every contact has an applicable physical checker','object-object contacts not judged by actor support/grasp: '+', '.join(M.unsupported_contacts),[],M.unsupported_contacts,'contact',about='contact coverage'))
    return R + [presence(M, w) for w in M.actors]


def presence(M, w):
    exp = 'presence covers every sample once, an absence has a reason, and the body is in the data exactly when it is not absent'; rows = (M.data.get('presence') or {}).get(w); why = []; count = np.zeros(M.n, int)
    if not rows: return finding(M, 'TMP-01', 'NEEDS REVIEW', w, exp, 'the movement does not say when this actor is present', M.there[w], about='presence', kind='declared')
    for r in rows:
        if not span(r.get('i')) or r['i'][1] >= M.n or r.get('state') not in ('present', 'absent'): why.append(f'unusable row {r!r}'); continue
        count[r['i'][0]:r['i'][1] + 1] += 1
        if r['state'] == 'absent' and not str(r.get('reason') or '').strip(): why.append('absent without a reason')
    for mask, text in ((count == 0, 'samples with no state'), (count > 1, 'samples with two states'), (M.need[w] & ~M.there[w], 'samples without the body'), (~M.need[w] & M.there[w], 'samples with a body that is absent')):
        if mask.any(): why.append(f'{mask.sum()} {text}, first {np.flatnonzero(mask)[0]}')
    return finding(M, 'TMP-01', 'FAIL' if why else 'PASS', w, exp, '; '.join(why) or 'presence and data agree', count == 1, about='presence')


def order(M):
    R = []; exp = 'the whole body never steps back for one sample against the samples on both sides, and never stops for one sample inside a movement'
    for w in M.actors:
        if not M.X[w]:
            R.append(finding(M,'TMP-02','NEEDS REVIEW',w,exp,'actor has no stored joints',None,M.need[w]));continue
        P = np.concatenate([M.X[w][j] for j in sorted(M.X[w])], 1); have = np.isfinite(P).all(1); D = np.nan_to_num(np.diff(P, axis=0)); L = norm(D); floor = max(1e-7, 4 * M.q * math.sqrt(D.shape[1]))
        cos = lambda i, j: dot(D[i], D[j]) / np.maximum(1e-12, L[i] * L[j])
        a, b, c = slice(None, -2), slice(1, -1), slice(2, None); near = np.minimum(L[a], L[c])
        back = (near > floor) & (L[b] > np.maximum(floor, .3 * near)) & (cos(a, b) < -.5) & (cos(b, c) < -.5)
        stall = (near > 10 * floor) & (L[b] < .05 * near) & (cos(a, c) > .5)
        i = np.flatnonzero(back | stall) + 2
        R.append(finding(M, 'TMP-02', 'FAIL' if i.size else 'PASS', w, exp, f'{i.size} sample(s) out of order or repeated, first is sample {i[0]}' if i.size else 'every sample follows from the one before', have, M.need[w], at=(i[0], i[-1]) if i.size else None))
    return R


def evidence(M):
    R = []; exp = 'every joint and every rotation, finite and of unit length, in every sample, and the skeleton file on record'
    for w in M.actors:
        need = M.need[w]; have = {j: np.isfinite(p).all(1) for j, p in M.X[w].items()}; have.update({'turn of ' + j: np.isfinite(M.turn[w][j]).all((1, 2)) for j in ('pelvis',) + TURNING})
        names = list(JOINTS) + ['turn of ' + j for j in ('pelvis',) + TURNING]; gone = [j for j in names if j not in have or not (have[j] & need).any()]; holes = [j for j in names if j not in gone and (need & ~have[j]).any()]
        bent = [f'{j} ({n})' for j, n in M.bad_turn[w].items()]
        if holes or bent: R.append(finding(M, 'TMP-03', 'FAIL', w, exp, '; '.join(([f"in some samples and not in others: {', '.join(holes[:6])}"] if holes else []) + ([f"rotations that are not of unit length: {', '.join(bent[:6])}"] if bent else [])), [j for j in names if j not in gone and j not in holes], names, 'joint', about='broken'))
        R.append(finding(M, 'TMP-03', 'NEEDS REVIEW' if gone else 'PASS', w, exp, f"{len(gone)} not in the data: {', '.join(gone[:8])}{' ...' if len(gone) > 8 else ''}" if gone else 'complete', [j for j in names if j not in gone and j not in holes], names, 'joint'))
        v, why = M.skeleton_problem.get(w, ('PASS', 'the skeleton file is the one the movement names')); R.append(finding(M, 'TMP-03', v, w, exp, why, ['skeleton'] if v == 'PASS' else [], ['skeleton'], 'file', source='skeleton file'))
    return R


def joint_motion(M):
    """TMP-04, TMP-05, TMP-06"""
    R = []; off = f'; rounding adds up to {accel_noise(M):.2g} over 1/120 s and {accel_noise(M, 0):.2g} over one sample, already taken off'
    for w in M.actors:
        hit = mask_of(M, w, 'impact', 2 * steps(M, FINE)); V, A, J, S = {}, {}, {}, {}
        for j, P in M.X[w].items():
            g = group(j); fail, look = ACCEL[g]; more = lambda first, size, times: np.where(part(hit, first, size), times, 1.)
            v = speed(M, P); lim = SPEED[g] * more(1, v.size, EVENT_SPEED); V[j] = (seen(v, math.sqrt(3) * M.q * M.hz, lim), lim, lim, 1)
            for name, t in ((j, FINE), (j + ' over one sample', 0)): a, k = accel(M, P, t); f = more(k, a.size, EVENT_ACCEL); A[name] = (seen(a, accel_noise(M, t), fail), fail * f, look * f, k)
            b, k = jerk(M, P); f = more(k, b.size, EVENT_ACCEL) * 2 / JERK_TIME; J[j] = (seen(b, jerk_noise(M), fail * 2 / JERK_TIME), fail * f, look * f, k)
            s, k = shake(M, lambda s: P[s:] - P[:-s], 2 * math.sqrt(3) * M.q); S[j + ' shakes'] = (seen(s, math.sqrt(3) * M.q, SHAKE[1]), *SHAKE, k)
        a, k = accel(M, M.joint(w, 'pelvis') * [1, 0, 1], FRAME); lim = GROUND_ACCEL * np.where(part(hit, k, a.size), EVENT_ACCEL, 1.); A['pelvis along the ground'] = (a, lim, lim, k)
        R += judge(M, 'TMP-04', w, V, 'trunk 9.5, head 11, all other joints 17 m/s; 1.2 times in a measured impact', 'm/s')
        R += judge(M, 'TMP-05', w, A, f'trunk and head {ACCEL["trunk"][0]:g}, other joints {ACCEL["other"][0]:g}, trunk along the ground {GROUND_ACCEL:g} m/s2; twice that in a measured impact{off}', 'm/s2')
        R += judge(M, 'TMP-06', w, J, 'the acceleration limit is not reversed in less than 1/60 s', 'm/s3') + judge(M, 'TMP-06', w, S, f'no joint goes back and forth by more than {SHAKE[0] * 1000:g} mm within steps of 1/120 s or less, also in an impact', 'm')
    return R


_STILL = f'nothing turns back and forth by more than {SHAKE_TURN[0]:g} degree within steps of 1/120 s or less'
def turning(M):
    R = []
    for w in M.actors:
        turn = mask_of(M, w, 'turn', 1); T, A, S = {}, {}, {}
        for name, F, width in (('pelvis', pelvis_frame(M, w), .1), ('chest', chest_frame(M, w), .2)):
            v, a, k, s = spin(M, F, width); S[name + ' shakes'] = (s, *SHAKE_TURN, 2); T[name] = (v, *(np.where(turn[1:], TURN['turn'][i], TURN['plain'][i]) for i in (0, 1)), 1)
            f = np.where(part(mask_of(M, w, 'turn', k) | mask_of(M, w, 'impact', k), k, a.size), 2., 1.); A[name + ' (acceleration)'] = (a, TURN_ACCEL[0] * f, TURN_ACCEL[1] * f, k)
        R += judge(M, 'TMP-07', w, T, 'the body turns at 1080 degrees a second at most, 2160 in a turn that is declared and measured', 'degrees/s')
        R += judge(M, 'TMP-07', w, A, f'the turn builds at {TURN_ACCEL[0]:g} degrees/s2 at most, twice that in a measured turn or impact', 'degrees/s2') + judge(M, 'TMP-07', w, S, _STILL, 'degrees')
    return R


def measured_front(M, w):
    """front of the body from its own left and right: hips and shoulders together, square to the spine"""
    J = lambda j: M.joint(w, j); return frame(J('Lhip') - J('Rhip') + J('Lshoulder') - J('Rshoulder'), J('neck') - J('pelvis'))


def agreement(M):
    """TMP-08: the joints against the rotations and the skeleton file, and the root's front against the front that left and right give"""
    R = []; exp = f'every joint within {AGREE * 1000:g} mm of where root and local rotations put it; the root faces the front that hips and shoulders give, within {FACING[0]:g} degrees'
    for w in M.actors:
        T, sk = M.turn[w], M.skeleton.get(w); tracks = {'pelvis against root': (norm(M.joint(w, 'pelvis') - M.root[w]), AGREE, AGREE, 0)}
        # Reconstruct all joints from the declared root and world rotations,
        # never from an already erroneous stored parent position. Otherwise
        # sub-millimetre errors at each edge can accumulate along a whole chain.
        FK = {'pelvis': M.root[w]}
        for j in JOINTS[1:]:
            off = sk.offsets.get(j) if sk else None
            there = FK[PARENT[j]] + T[PARENT[j]] @ off if off is not None else np.full((M.n, 3), np.nan)
            FK[j]=there
            tracks[j] = (norm(M.joint(w, j) - there), AGREE, AGREE, 0)
        R += judge(M, 'TMP-08', w, tracks, exp, 'm', source='joints, rotations and skeleton file') + judge(M, 'TMP-08', w, {'front of the root': (angle(T['pelvis'][:, :, 2], measured_front(M, w)[:, 2]), *FACING, 0)}, exp, 'degrees')
    return R


def head(M):
    R = []; exp = 'the head is no more than 80 degrees from the chest, round the spine or tilted, and turns no faster than a body may'
    for w in M.actors:
        C = chest_frame(M, w); up = C[:, 1]; H = M.turn[w]['head'] if 'head' in M.turn[w] else np.full((M.n, 3, 3), np.nan); front = H[:, :, 2]; tall = M.joint(w, 'head_top') - M.joint(w, 'neck')
        T = {'tilt from the spine': (angle(unit(tall), up), HEAD_ANGLE, HEAD_ANGLE, 0), 'turn from the chest': (angle(unit(across(front, up)), C[:, 2]), HEAD_ANGLE, HEAD_ANGLE, 0)}
        v, a, k, s = spin(M, np.swapaxes(H, 1, 2), .2); turn = mask_of(M, w, 'turn', 1)[1:]
        R += judge(M, 'TMP-09', w, T, exp, 'degrees', source='joints and head rotation') + judge(M, 'TMP-09', w, {'turning speed': (v, *(np.where(turn, TURN['turn'][i], TURN['plain'][i]) for i in (0, 1)), 1)}, exp, 'degrees/s', source='head rotation')
        R += judge(M, 'TMP-09', w, {'turning acceleration': (a, 2 * TURN_ACCEL[0], 2 * TURN_ACCEL[1], k)}, exp, 'degrees/s2', source='head rotation') + judge(M, 'TMP-09', w, {'head shakes': (s, *SHAKE_TURN, 2)}, _STILL, 'degrees', source='head rotation')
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
        speeds, builds, bends, jumps, shakes = {}, {}, {}, {}, {}; k = steps(M, 1 / 60); body = dict(elbow=chest_frame(M, w), knee=pelvis_frame(M, w))
        free = np.where(speed(M, M.joint(w, 'pelvis') * [1, 0, 1]) > RUN_SPEED, FLEX_REVIEW['run'], FLEX_REVIEW['free'])
        for s in SIDES:
            for name, chain in LIMB.items():
                a, b, c = (M.joint(w, s + j) for j in chain); f = angle(b - a, c - b); short = np.minimum(norm(b - a), norm(c - b)); noise = math.degrees(4 * math.sqrt(3) * M.q / max(.02, short[np.isfinite(short)].min(initial=1.)))
                still = speed(M, c) < .015 * 24                          # the end of the limb held still, as MOV-11
                speeds[s + name] = (less(np.abs(np.diff(f)), noise) * M.hz, FLEX[name], np.where(still, FLEX_REVIEW['held'], free), 1)
                builds[s + name] = (less(np.abs(f[2 * k:] - 2 * f[k:-k] + f[:-2 * k]), 4 * noise) * (M.hz / k)**2, *FLEX_ACCEL, k)
                small = [max(.02, v[np.isfinite(v)].min(initial=1.)) for v in (norm(b - a), norm(c - b))]; each = math.degrees(math.sqrt(3) * M.q * (1 / small[0] + 1 / small[1]))      # what rounding does to one angle
                shakes[s + name + ' shakes'] = (seen(shake(M, lambda d: (f[d:] - f[:-d])[:, None], 4 * each)[0], 2 * each, SHAKE_TURN[1]), *SHAKE_TURN, 2)
                if name in body:
                    tw = bend_turn(body[name], a, b, c); bends[s + name + ' bend side'] = (less(np.abs(tw), 4 * noise) * M.hz, *BEND, 1); jumps[s + name + ' bend side'] = (bend_jumps(M, tw, a, c), 1., 1., 0)
            for name, F, a, b in (('shoulder', body['elbow'], 'shoulder', 'elbow'), ('hip', body['knee'], 'hip', 'knee')):
                d = local(F, unit(M.joint(w, s + b) - M.joint(w, s + a))); speeds[s + name] = (less(angle(d[:-1], d[1:]), math.degrees(40 * M.q)) * M.hz, FLEX[name], free, 1)
        R += judge(M, 'TMP-10', w, speeds, exp, 'degrees/s') + judge(M, 'TMP-10', w, bends, exp, 'degrees/s')
        R += judge(M, 'TMP-10', w, builds, f'joint angles build speed at {FLEX_ACCEL[0]:g} degrees/s2 at most', 'degrees/s2') + judge(M, 'TMP-10', w, shakes, _STILL, 'degrees')
        R += judge(M, 'TMP-10', w, jumps, 'the bend does not jump to a new side within 1/24 s, or swing round while the limb is held still', 'degrees in 1/24 s')
    return R


def sides(M):
    R = []; exp = 'the left and the right joint never change places between two samples'
    for w in M.actors:
        bad, judged = [], []
        for j in SIDED:
            L, Q = M.joint(w, 'L' + j), M.joint(w, 'R' + j); stay = norm(np.diff(L, axis=0)) + norm(np.diff(Q, axis=0)); swap = norm(L[1:] - Q[:-1]) + norm(Q[1:] - L[:-1])
            judged += [j] if (np.isfinite(L) & np.isfinite(Q)).all(1)[M.need[w]].all() else []; bad += [(int(i) + 1, j) for i in np.flatnonzero((stay > .04) & (swap < stay / 2))]
        R.append(finding(M, 'TMP-11', 'FAIL' if bad else 'PASS', w, exp, 'change places: ' + ', '.join(f'{j} at sample {i}' for i, j in sorted(bad)[:6]) if bad else 'every pair keeps its sides', judged, SIDED, 'pair', at=(min(bad)[0], max(bad)[0]) if bad else None))
    return R


BONES = [('pelvis', 'spine1'), ('spine1', 'spine2'), ('spine2', 'chest'), ('chest', 'neck'), ('neck', 'head'), ('head', 'head_top')]
BONES += [(s + a, s + b) for s in SIDES for a, b in (('clavicle', 'shoulder'), ('shoulder', 'elbow'), ('elbow', 'wrist'), ('wrist', 'hand'), ('hip', 'knee'), ('knee', 'ankle'), ('ankle', 'heel'), ('ankle', 'ball'), ('heel', 'ball'), ('ball', 'toe'))]
BONES += [('pelvis', s + 'hip') for s in SIDES] + [(s + 'wrist', f'{s}{f}1') for s in SIDES for f in FINGERS] + [(f'{s}{f}{n}', f'{s}{f}{n + 1}') for s in SIDES for f in FINGERS for n in (1, 2, 3)]


def lengths(M):
    R = []
    for w in M.actors:
        T = {}
        for a, b in BONES:
            d = norm(M.joint(w, a) - M.joint(w, b)); off = M.skeleton[w].offsets if w in M.skeleton else {}; rest = off.get(b) if PARENT.get(b) == a else None; usual = float(np.linalg.norm(rest)) if rest is not None else float(np.nanmedian(d)) if np.isfinite(d).any() else math.nan
            T[f'{a} to {b}'] = (less(np.abs(d - usual), math.sqrt(3) * M.q) / usual if usual > 1e-6 else np.full(M.n, np.nan), LENGTH, LENGTH, 0)
        R += judge(M, 'TMP-12', w, T, "every bone within 3 percent of the skeleton's length, or of its own usual length when there is no usable skeleton", 'of its length')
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
        kind, w, r = e.get('kind'), e.get('actor'), e.get('i'); name = str(e.get('id') or f'event {n}'); ok = span(r) and r[1] < M.n and r[1] > r[0]
        if kind not in EVENT_LONGEST or w not in M.actors or not ok: R.append(finding(M, 'TMP-13', 'FAIL', f'{w}|{name}', exp, f'unusable event: kind {kind!r}, actor {w!r}, i {r!r}', [], [name], 'event')); continue
        i = M.index(r); seen, why = event_shown(M, w, kind, i); long = (r[1] - r[0]) / M.hz
        if not str(e.get('reason') or '').strip(): why.append('no reason is given')
        if long > EVENT_LONGEST[kind]: why.append(f'{long:.2f} s is longer than a {kind} may be ({EVENT_LONGEST[kind]:g} s)')
        if not why: M.allowed.setdefault((w, kind), []).append(e)
        R.append(finding(M, 'TMP-13', 'FAIL' if why else 'PASS', f'{w}|{name}', exp, '; '.join(why + [f'{kind}: {seen}']), [name], [name], 'event', at=r))
    return R


def check(data, base=None):
    """data: the path of a motion-3 file (or its contents, with `base`, the folder the skeleton paths start from). Returns findings."""
    M, bad = opened(data, REGISTRY, base)
    if bad: return bad
    none = {} if M.events else {'TMP-13': 'no events are declared, so no limit is raised'}
    return answered(M, guarded(M, [('TMP-13', lambda: events(M)), ('TMP-01', lambda: timeline(M)), ('TMP-02', lambda: order(M)), ('TMP-03', lambda: evidence(M)), ('TMP-04', lambda: joint_motion(M)), ('TMP-07', lambda: turning(M)),
                       ('TMP-08', lambda: agreement(M)), ('TMP-09', lambda: head(M)), ('TMP-10', lambda: limbs(M)), ('TMP-11', lambda: sides(M)), ('TMP-12', lambda: lengths(M))]), REGISTRY, none)


def entry(id, purpose, applies_to, unit, tolerance, source, controls, faults, family='movement', department='animation', inputs=('motion-3',)):
    return dict(id=id, family=family, purpose=purpose, applies_to=applies_to, inputs=list(inputs), unit=unit, tolerance=tolerance, tolerance_source=source, department=department, severity='blocking', controls=controls, faults=faults)


_ALL = ['still', 'walk', 'run', 'turn', 'stop']
REGISTRY = [
    entry('TMP-01', 'the movement has every sample at its time', 'movement', 'samples', {'min_hz': MIN_HZ}, 'FOUNDATION.md space and time; TL-01, TL-02; min_hz engineering choice', _ALL, ['missing sample', 'samples shuffled', 'body missing while present', 'true in place of sample 1']),
    entry('TMP-02', 'samples are in order', 'actor', 'samples', 'none', 'engineering choice', _ALL, ['two poses swapped', 'pose repeated']),
    entry('TMP-03', 'joints and skeleton are there', 'actor', 'joints', {'quaternion': QUATERNION}, 'FOUNDATION.md', _ALL, ['joint missing for one sample', 'rotation not of unit length', 'skeleton file changed'], inputs=('motion-3', 'skeleton')),
    entry('TMP-04', 'joint speed', 'actor', 'samples', SPEED, 'movement.py MOV-02', _ALL, ['hand jumps for one sample']),
    entry('TMP-05', 'joint acceleration', 'actor', 'samples', {**ACCEL, 'ground': GROUND_ACCEL}, 'blocking.py BLK-02 along the ground; others engineering choice derived from MOV-02', _ALL, ['hand jerks 5 cm']),
    entry('TMP-06', 'joint jerk', 'actor', 'samples', {'reversal_s': JERK_TIME, 'shake_m': SHAKE}, 'engineering choice', _ALL + ['quick arm', 'quick arm, rounded', 'run, rounded'], ['pelvis pops 1 cm for one sample', 'hand shakes 1 mm at every sample', 'whole body shakes 1 mm at every sample', 'hand shakes 1 mm, 60 times a second', 'hand jitters 1.5 mm for one sample']),
    entry('TMP-07', 'body turning', 'actor', 'samples', {**TURN, 'accel': TURN_ACCEL, 'shake_deg': SHAKE_TURN}, 'MOV-10 90 degrees a frame at 24; halved when undeclared; acceleration engineering choice', _ALL, ['body turns 180 in one sample', 'declared turn does not excuse a flip', 'body shakes 2 degrees at every sample']),
    entry('TMP-08', 'joints, rotations and front agree', 'actor', 'samples', {'joint_m': AGREE, 'front_deg': FACING}, 'FOUNDATION.md; size engineering choice', _ALL, ['joint moved off its rotation', 'root turned round'], inputs=('motion-3', 'skeleton')),
    entry('TMP-09', 'head against chest', 'actor', 'samples', HEAD_ANGLE, 'movement.py MOV-04; speed as TMP-07', _ALL, ['head flipped for one sample', 'head shakes 2 degrees at every sample']),
    entry('TMP-10', 'limb joint speed and bend side', 'actor', 'samples', {**FLEX, 'accel': FLEX_ACCEL, 'bend': BEND}, 'movement.py MOV-10, MOV-11; acceleration engineering choice', _ALL, ['elbow snaps', 'knee bends to the other side', 'elbow shakes 2 degrees at every sample']),
    entry('TMP-11', 'left and right keep their sides', 'actor', 'pairs', 'none', 'engineering choice', _ALL, ['legs swap for good in one sample']),
    entry('TMP-12', 'bone length', 'actor', 'samples', LENGTH, 'movement.py MOV-08', _ALL, ['forearm 5 percent long']),
    entry('TMP-13', 'declared events are real', 'event', 'events', EVENT_LONGEST, 'FRC-04; others engineering choice', ['turn', 'fall over an edge'], ['impact declared, nothing hits', 'turn declared, no turn']),
]


def main(check):
    """GATE.py MOTION.json"""
    R = check(sys.argv[1])
    for r in R: print(r['verdict'], r['rule'], r['entity'], r['frames'], '|', r['observed'])
    bad = any(r['verdict'] == 'FAIL' for r in R); print('FAIL' if bad else 'NEEDS REVIEW' if not R or any(r['verdict'] != 'PASS' for r in R) else 'PASS'); sys.exit(1 if bad else 0)


if __name__ == '__main__': main(check)
