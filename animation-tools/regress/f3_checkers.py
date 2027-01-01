"""F3 SUITE: temporal, support, grasp and timeline gates. python3 regress/f3_checkers.py [word ...]   (words: only cases with one of them in the name)
Made-up bodies and movements, built here from physics and not from any story. Three kinds of case:
  control   a sound movement: no rule may FAIL. A rule that says NEEDS REVIEW must be on the control's own list, so a doubt is never silent
  fault     one thing is broken in a control: the INTENDED rule must fail, and must not have failed in the control
  doubt     something cannot be known: the rule must ask a person, and may neither pass nor fail
  form      findings, registries and files keep the shared contract
Every case runs at 120, 240 and 480 samples a second, unless its line says otherwise. F3_PROCESSES says how many run side by side (2).
A body is moved by its centre of mass: the feet are planted first, then the centre of mass is solved from where the ground pushes
(F C - h C'' = F p), then the pelvis is put where that centre of mass needs it, then legs and arms are solved to their targets."""
import atexit, hashlib, json, math, multiprocessing, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'gates'))
import grasp, support, temporal, timeline

G, UP = 9.81, np.array([0., 1., 0.])
FOLDER = Path(tempfile.mkdtemp(prefix='f3_')); atexit.register(shutil.rmtree, FOLDER, True)      # each process has its own
RATES = (120, 240, 480)
ANKLE, SOLE = .07, .06                       # ankle height; the middle of the sole is this far in front of the ankle


# ---- a made-up skeleton in the skeleton-1 form ---------------------------------------------------------------------------------
def make_offsets():
    O = dict(spine1=(0, .10, 0), spine2=(0, .09, 0), chest=(0, .10, 0), neck=(0, .20, 0), head=(0, .09, 0), head_top=(0, .20, 0))
    for s, x in (('L', 1), ('R', -1)):
        body = dict(clavicle=(.02 * x, .17, 0), shoulder=(.16 * x, 0, 0), elbow=(0, -.28, 0), wrist=(0, -.26, 0), hand=(0, -.085, 0), hip=(.09 * x, -.02, 0), knee=(0, -.43, 0), ankle=(0, -.42, 0),
                    heel=(0, -ANKLE, -.05), ball=(0, -ANKLE, .13), toe=(0, 0, .06), thumb1=(0, -.02, .02), thumb2=(0, -.012, .036), thumb3=(0, -.030, .014), thumb4=(0, -.026, .010))
        for f, z in (('index', .03), ('middle', .01), ('ring', -.01), ('little', -.03)): body.update({f + '1': (0, -.085, z), f + '2': (0, -.045, 0), f + '3': (0, -.028, 0), f + '4': (0, -.024, 0)})
        O.update({s + k: v for k, v in body.items()})
    return {k: np.array(v, float) for k, v in O.items()}
O = make_offsets()
HAND, FINGER, WRIST = .0125, .008, .028      # half the thickness of a hand, a finger and a wrist


def flat(part, frame, centre, normal, u, v):
    c, u, v = (np.array(x, float) for x in (centre, u, v)); return dict(part=part, frame=frame, center=list(c), normal=normal, points=[list(c + a * u + b * v) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
def bone(frame, a, b, r): return dict(frame=frame, a=list(map(float, a)), b=list(map(float, b)), radius=r)


def faces(name, part, frame, a, b, r):
    """four flat patches round a limb that hangs along y"""
    side = 1. if name[0] == 'L' else -1.; n = dict(front=[0, 0, 1.], back=[0, 0, -1.], outer=[side, 0, 0.], inner=[-side, 0, 0.]); return {f'{name}_{k}': flat(part, frame, (a + b) / 2 + np.array(v) * r, v, (b - a) / 2, np.cross(v, [0, 1, 0]) * .7 * r) for k, v in n.items()}


def make_skeleton(mass):
    zero = (0, 0, 0); parts = dict(head=bone('head', zero, O['head_top'], .08), neck=bone('neck', zero, O['head'], .05), torso=bone('chest', -(O['spine2'] + O['chest']), O['neck'], .10), pelvis=bone('pelvis', zero, O['spine1'], .10)); patches = {}
    for s, x in (('L', 1), ('R', -1)):
        for name, frame, end, r in (('upperarm', 'shoulder', 'elbow', .04), ('forearm', 'elbow', 'wrist', WRIST), ('thigh', 'hip', 'knee', .07), ('shin', 'knee', 'ankle', .05)):
            parts[s + name] = bone(s + frame, zero, O[s + end], r); patches.update(faces(s + name, s + name, s + frame, O[s + end] * .15, O[s + end] * .85, r))
        patches.update(faces(s + 'wrist_ring', s + 'forearm', s + 'elbow', O[s + 'wrist'] * .7, O[s + 'wrist'] * .99, WRIST))
        parts[s + 'hand'] = bone(s + 'wrist', zero, O[s + 'hand'], HAND); patches[s + 'palm'] = flat(s + 'hand', s + 'wrist', (-x * HAND, -.047, 0), [-x, 0, 0], (0, .034, 0), (0, 0, .03))
        for f in temporal.FINGERS: parts.update({f'{s}{f}{n}': bone(f'{s}{f}{n}', zero, O[f'{s}{f}{n + 1}'], FINGER) for n in (1, 2, 3)})
        parts[s + 'foot'] = bone(s + 'ankle', O[s + 'heel'], O[s + 'ball'], .04); parts[s + 'toes'] = bone(s + 'ball', zero, O[s + 'toe'], .04)
        for name, part, frame, y, a, b in (('sole', 'foot', 'ankle', -ANKLE, -.05, .13), ('heel', 'foot', 'ankle', -ANKLE, -.05, .0), ('ball', 'foot', 'ankle', -ANKLE, .09, .13), ('toe', 'toes', 'ball', 0, 0, .06)):
            patches[s + name] = flat(s + part, s + frame, (0, y, (a + b) / 2), [0, -1, 0], (0, 0, (b - a) / 2), (.04, 0, 0))
    joints = [dict(name=j, parent=temporal.PARENT[j], offset=list(map(float, O.get(j, np.zeros(3))))) for j in temporal.JOINTS]
    return dict(format='skeleton-1', species='human', topology='human-1', basis='rh-yup-m', quaternion='wxyz', version=1, character='made up', fixture=True, height=1.7, mass_kg=mass, joints=joints, parts=parts, patches=patches)


SKELETONS = {}
def save_skeleton(name, data): text = json.dumps(data); (FOLDER / f'{name}.json').write_text(text); return dict(path=f'{name}.json', sha256=hashlib.sha256(text.encode()).hexdigest(), species='human')
for _name, _mass in (('p', 70.), ('q', 70.), ('light', 25.)): SKELETONS[_name] = save_skeleton(_name, make_skeleton(_mass))


# ---- small tools ---------------------------------------------------------------------------------------------------------------
def ease(s): s = np.clip(s, 0, 1); return s**3 * (10 - 15 * s + 6 * s * s)
def bump(s): s = np.clip(s, 0, 1); return 16 * s * s * (1 - s)**2
def unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)
def about(axis, degrees):
    t = np.radians(np.atleast_1d(np.asarray(degrees, float))); c, s, o, i = np.cos(t), np.sin(t), np.zeros(t.size), np.ones(t.size)
    return np.stack(dict(x=[i, o, o, o, c, -s, o, s, c], y=[c, o, s, o, i, o, -s, o, c], z=[c, -s, o, s, c, o, o, o, i])[axis], 1).reshape(-1, 3, 3)
def limb_frame(direction, front):
    """axes of a limb whose bone hangs along -y at rest: y against the bone, z as near to `front` as it can be"""
    y = -unit(direction); z = unit(front - y * np.sum(front * y, -1, keepdims=True)); return np.stack([np.cross(y, z), y, z], -1)
def align(a, b):
    """the smallest rotation that takes direction a to direction b"""
    a, b = unit(a), unit(b); v = np.cross(a, b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + a @ b)
def quaternion(m):
    """(n, 3, 3) -> (n, 4) [w, x, y, z]"""
    x, y, z = m[:, 0, 0], m[:, 1, 1], m[:, 2, 2]; t = 1 + np.stack([x + y + z, x - y - z, y - x - z, z - x - y], 1); k = t.argmax(1); r = t[np.arange(len(k)), k]
    a, b, c, d, e, f = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1], m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    rows = np.stack([np.stack(v, 1) for v in ((r, a, b, c), (a, r, d, e), (b, d, r, f), (c, e, f, r))]); return unit(rows[k, np.arange(len(k))])
def bend(top, target, l1, l2, front):
    """middle joint of a two-bone limb. Out of reach is an error, so a control can never stretch a bone"""
    d = target - top; L = np.linalg.norm(d, axis=1); assert (L < l1 + l2 - 1e-4).all() and (L > abs(l1 - l2)).all(), f'out of reach: {L.min():.3f} to {L.max():.3f} m of {l1 + l2:.2f}'
    u = d / L[:, None]; x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); side = unit(front - u * np.sum(front * u, 1, keepdims=True)); return top + u * x[:, None] + side * np.sqrt(l1 * l1 - x * x)[:, None]


# ---- the closed hand: solved once, in the hand's own plane ---------------------------------------------------------------------
def closed_hand(radius, gap=.001):
    """angles of the finger bones in the plane (along the hand, out of the palm) when they lie round a limb across the palm"""
    centre = np.array([.047, HAND + radius + gap]); ring = radius + FINGER + gap; out = {}
    for f in temporal.FINGERS:
        p = np.array([-O[f'L{f}1'][1], 0.]); way = -1 if f == 'thumb' else 1; A = []
        for n in (2, 3, 4):
            l = float(np.linalg.norm(O[f'L{f}{n}'])); v = centre - p; L = np.linalg.norm(v); a = math.atan2(v[1], v[0]) - way * math.acos(np.clip((l * l + L * L - ring * ring) / (2 * l * L), -1, 1))      # the next joint on the ring, going round
            a = a % (2 * math.pi) if way < 0 else a + 2 * math.pi * (bool(A) and a < A[-1])      # a finger closes one way only: the next bone is always further round
            A.append(a); p = p + l * np.array([math.cos(a), math.sin(a)])
        out[f] = A
    return out


def hand_turns(s, amount, thumb_way=1, fist=None):
    """turns of the finger joints in the hand's axes: {joint: (n, 3, 3)}. amount 0 is open, 1 is closed"""
    x = -1. if s == 'L' else 1.; out = {}
    for f, A in CLOSED.items():
        for n, a1 in zip((1, 2, 3), A):
            rest = unit(O[f'{s}{f}{n + 1}']); a0 = .12 * n if f != 'thumb' else a1 + .6
            if f == 'thumb' and thumb_way < 0: a1 = .5 * n
            if fist is not None and f != 'thumb': a1 = fist * n
            a = np.round(a0 + (a1 - a0) * amount, 7); values, back = np.unique(a, return_inverse=True); out[f'{s}{f}{n}'] = np.array([align(rest, np.array([x * math.sin(t), -math.cos(t), 0.])) for t in values])[back]
    return out
CLOSED = closed_hand(WRIST)
OPEN = {s: hand_turns(s, np.zeros(1)) for s in 'LR'}


# ---- building a body -----------------------------------------------------------------------------------------------------------
class Body:
    """what a body is asked to do. Arrays have one row per sample."""
    def __init__(self, n, com):
        z = np.zeros(n); self.n, self.com, self.yaw, self.pitch, self.head, self.loose = n, com, z, z, z, z; self.feet, self.foot_yaw, self.foot_pitch = {}, dict(L=z, R=z), dict(L=z, R=z)
        self.arm = {s: (z, z + 12.) for s in 'LR'}; self.wrist, self.hand, self.fingers = {}, {}, {}      # arm: degrees forward at the shoulder, bend of the elbow

    def pose(self, p):
        W, P = {}, {'pelvis': p}; yaw = about('y', self.yaw); trunk = yaw @ about('x', self.pitch); front = yaw[:, :, 2]
        def step(j, R=None): a = temporal.PARENT[j]; P[j] = P[a] + W[a] @ O[j]; W[j] = W[a] if R is None else R
        W['pelvis'] = yaw
        for j in ('spine1', 'spine2', 'chest', 'neck'): step(j, trunk)
        step('head', trunk @ about('y', self.head)); step('head_top')
        for s in 'LR':
            step(s + 'hip'); free = P[s + 'hip'] + yaw @ np.array([0, -.80, .06]); at = self.feet[s] * (1 - self.loose[:, None]) + free * self.loose[:, None] if s in self.feet else free
            knee = bend(P[s + 'hip'], at, .43, .42, front); W[s + 'hip'] = limb_frame(knee - P[s + 'hip'], front); step(s + 'knee', limb_frame(at - knee, front)); way = about('y', self.foot_yaw[s] if s in self.feet else self.yaw); step(s + 'ankle', way @ about('x', self.foot_pitch[s]))
            step(s + 'heel'); step(s + 'ball', way @ about('x', np.minimum(0, self.foot_pitch[s])))      # with the heel up the toes stay flat
            for j in ('toe', 'clavicle', 'shoulder'): step(s + j)
            if s in self.wrist: elbow = bend(P[s + 'shoulder'], self.wrist[s], .28, .26, -front - UP); W[s + 'shoulder'] = limb_frame(elbow - P[s + 'shoulder'], front + .3 * UP); step(s + 'elbow', limb_frame(self.wrist[s] - elbow, front + .3 * UP))
            else: a, b = self.arm[s]; W[s + 'shoulder'] = trunk @ about('x', -a); step(s + 'elbow', W[s + 'shoulder'] @ about('x', -b))
            step(s + 'wrist', self.hand.get(s)); step(s + 'hand'); turns = self.fingers.get(s) or OPEN[s]
            for f in temporal.FINGERS:
                for k in (1, 2, 3, 4): step(f'{s}{f}{k}', W[s + 'wrist'] @ turns[f'{s}{f}{k}'] if k < 4 else None)
        return P, W

    def solve(self):
        p = self.com - [0, .06, 0]
        for _ in range(60):
            P, W = self.pose(p); off = self.com - support.mass_centre(lambda j: P[j])
            if np.abs(off).max() < 1e-8: break
            p = p + off
        self.P, self.W = P, W; return self


class Scene:
    def __init__(self, hz, seconds, lift=.07): self.hz, self.n, self.lift = hz, round(hz * seconds) + 1, lift; self.t = np.arange(self.n) / hz; self.bodies, self.contacts, self.events, self.surfaces, self.objects = {}, [], [], [], []
    def k(self, t): return round(t * self.hz)
    def ground(self, x0=-3., x1=3., z0=-3., z1=9., id='ground', mu=.8, path=None):
        self.surfaces.append(dict(id=id, object=id, material='stone', friction=dict(value=mu, source='made up for this test'), local=[[x0, 0., z0], [x0, 0., z1], [x1, 0., z1], [x1, 0., z0]]))
        self.objects.append(dict(id=id, static=path is None, transforms=[dict(p=[round(float(v), 6) for v in p], q=[1, 0, 0, 0]) for p in (np.zeros((1, 3)) if path is None else path)])); return self
    def contact(self, actor, part, patch, to, hold, mode='plant', load=.5, unit_='BW', **i):
        self.contacts.append(dict(id=f'c{len(self.contacts)}', a=dict(actor=actor, part=part, patch=patch), b=to, mode=mode, i={**dict(approach=None, acquire=hold[0], hold=list(hold), release=hold[1]), **i}, load=dict(claim=load, unit=unit_), reason='test'))
    def stand(self, actor, s, t0, t1, on='ground', mode='plant', load=.5, toes=True):
        """a whole foot down. load is that of the foot: 80 percent on the sole and 20 on the toes, in body weights"""
        for part, patch, share in (('foot', 'sole', .8), ('toes', 'toe', .2)) if toes else (('foot', 'sole', 1.),): self.press(actor, s, part, patch, t0, t1, on, mode, load * share)
    def press(self, actor, s, part, patch, t0, t1, on='ground', mode='plant', load=.5):
        hold = [max(0, math.ceil(t0 * self.hz - 1e-6)), min(self.n - 1, math.floor(t1 * self.hz + 1e-6))]
        if hold[1] >= hold[0]: self.contact(actor, s + part, s + patch, dict(object=on, surface=on, patch=None), hold, mode, round(load, 6))

    def data(self):
        r = lambda a, d: np.round(a, d).tolist(); rows = [dict(i=k, actors={}) for k in range(self.n)]; full = lambda R: np.broadcast_to(R, (self.n, 3, 3))
        for w, (b, _) in self.bodies.items():
            J = {j: r(p, 5) for j, p in b.P.items()}; q = r(quaternion(full(b.W['pelvis'])), 9); L = {j: r(quaternion(np.swapaxes(full(b.W[temporal.PARENT[j]]), 1, 2) @ full(b.W[j])), 9) for j in temporal.TURNING}
            for k in range(self.n): rows[k]['actors'][w] = dict(root=dict(p=J['pelvis'][k], q=q[k]), local={j: v[k] for j, v in L.items()}, joints={j: v[k] for j, v in J.items()})
        return dict(format='motion-3', hz=self.hz, samples_n=self.n, basis='rh-yup-m', skeletons={w: dict(SKELETONS[k]) for w, (_, k) in self.bodies.items()}, surfaces=self.surfaces, objects=self.objects,
                    presence={w: [dict(i=[0, self.n - 1], state='present', reason='')] for w in self.bodies}, samples=rows, contacts=self.contacts, events=self.events)


def pushed(sc, p, height, force=None):
    """the centre of mass that the ground carries when it pushes at p: solves F C - h C'' = F p over the whole movement"""
    n = sc.n; F = np.full(n, G) if force is None else force; h = np.broadcast_to(np.asarray(height, float), n); k = h * sc.hz**2
    A = np.diag(F + 2 * k) - np.diag(k[1:], -1) - np.diag(k[:-1], 1); A[0] = A[-1] = 0; A[0, 0] = A[-1, -1] = 1; b = F[:, None] * p; b[0], b[-1] = p[0], p[-1]
    C = np.zeros((n, 3)); C[:, [0, 2]] = np.linalg.solve(A, b[:, [0, 2]]); C[:, 1] = h; return C


def follow(sc, plants, height, force=None):
    """feet and centre of mass from a list of plants (side, from, to, x, z, yaw), x and z of the ankle. Weight moves between two feet over .12 s."""
    t, n = sc.t, sc.n; end = t[-1]; paths, yaws, weight, push = {}, {}, np.zeros(n), np.zeros((n, 3)); spot = lambda q: np.array([q[3], ANKLE, q[4]])
    for s in 'LR':
        mine = [q for q in plants if q[0] == s]; P, Y = np.tile(spot(mine[0]), (n, 1)), np.full(n, float(mine[0][5]))
        for a, b in zip(mine, mine[1:]): m = t > a[2]; q = (t[m] - a[2]) / (b[1] - a[2]); e = ease(q); P[m] = spot(a) + (spot(b) - spot(a)) * e[:, None] + UP * sc.lift * bump(q)[:, None]; Y[m] = a[5] + (b[5] - a[5]) * e
        paths[s], yaws[s] = P, Y
        for q in mine: w = (1. if q[1] <= 0 else ease((t - q[1]) / .12)) * (1. if q[2] >= end else ease((q[2] - t) / .12)) + 0 * t; y = math.radians(q[5]); push += w[:, None] * (spot(q) * [1, 0, 1] + SOLE * np.array([math.sin(y), 0, math.cos(y)])); weight += w
    p = push / np.maximum(weight, 1e-9)[:, None]; b = Body(n, pushed(sc, p, height, force)); b.feet, b.foot_yaw = paths, yaws; return b


# ---- controls ------------------------------------------------------------------------------------------------------------------
STAND = .93                                  # height of the centre of mass when standing with soft knees


def standing(sc, w='p', z=0., yaw=0., height=STAND, on='ground', toes=True):
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); b = follow(sc, [(s, 0, 99, x * c, z - x * s_, yaw) for s, x in (('L', .1), ('R', -.1))], height); b.yaw = np.full(sc.n, float(yaw)); sc.bodies[w] = (b, w)
    for s in 'LR': sc.stand(w, s, 0, 99, on, toes=toes)
    return b


def still(hz, seconds=1.):
    sc = Scene(hz, seconds).ground(); b = standing(sc); b.pitch = .4 * np.sin(2 * np.pi * sc.t); b.solve(); return sc


def cycle(count, period, both, places, x):
    """alternating plants; foot k carries from k to k + 1 periods, with `both` seconds on two feet"""
    return [('LR'[k % 2], k * period - both / 2 if k > 1 else -1., (k + 1) * period + both / 2 if k < count - 2 else 99., x * (1 if k % 2 == 0 else -1), places[k] - SOLE, 0.) for k in range(count)]


def stepping(sc, P, height, load=1., last=1.):
    b = follow(sc, P, height); b.solve(); sc.bodies['p'] = (b, 'p')
    for q in P: sc.stand('p', q[0], q[1], q[2], load=last if q is P[-1] else load)
    return sc
def walk(hz): return stepping(Scene(hz, 2.3).ground(), cycle(5, .5, .15, [0, .45, .9, 1.35, 1.8], .06), .84, last=.5)      # it ends on both feet
def stop(hz): return stepping(Scene(hz, 2.6).ground(), cycle(5, .4, .12, [0., .48, .9, 1.1, 1.1], .06), .82)      # from a walk of 1.2 m/s to standing


def run(hz, gravity=G):
    """stance .2 s, flight .1333 s, 2.8 m/s; starts and ends in the middle of a stance. The ground pushes with a sin2 pulse"""
    T, S = 1 / 3, .2; sc = Scene(hz, 4 * T, lift=.2).ground(); t = sc.t; push = lambda t: (lambda s: np.where((s > 0) & (s < 1), 2 * gravity * T / S * np.sin(np.pi * np.clip(s, 0, 1))**2, 0.))((t - np.round(t / T) * T) / S + .5)
    fine = np.arange(round(4 * T * 4800) + 1) / 4800; total = lambda a: np.concatenate([[0], np.cumsum((a[1:] + a[:-1]) / 9600)]); y = .80 + np.interp(t, fine, total(total(push(fine) - gravity)))
    P = [('LR'[k % 2], k * T - S / 2, k * T + S / 2, .03 * (1 if k % 2 == 0 else -1), k * 2.8 * T - SOLE, 0.) for k in range(-1, 6)]; b = follow(sc, P, y, push(t))
    for i, s in enumerate('LR'): b.arm[s] = (20 * np.cos(np.pi * t / T) * (-1)**(i + 1), np.full(sc.n, 80.))
    b.pitch = np.full(sc.n, 5.); b.solve(); sc.bodies['p'] = (b, 'p')
    for q in P: sc.stand('p', q[0], q[1], q[2], load=3. if 0 < q[1] < 3.5 * T - S else 2.)
    return sc


def turn(hz):
    """half a turn in .9 s, on three steps"""
    sc = Scene(hz, 1.4).ground()
    def at(s, y): c, k = math.cos(math.radians(y)), math.sin(math.radians(y)); x = .05 if s == 'L' else -.05; return x * c - SOLE * k, -x * k - SOLE * c, y
    P = [('R', 0, .15, *at('R', 0)), ('L', 0, .45, *at('L', 0)), ('R', .40, .80, *at('R', 90)), ('L', .75, 99, *at('L', 180)), ('R', 1.10, 99, *at('R', 180))]
    b = follow(sc, P, STAND); b.yaw = 180 * ease((sc.t - .2) / .9); b.solve(); sc.bodies['p'] = (b, 'p'); sc.events.append(dict(id='t', kind='turn', actor='p', i=[sc.k(.2), sc.k(1.1)], reason='looks back'))
    for q in P: sc.stand('p', q[0], q[1], q[2], load=1.)
    return sc


def slide(hz, slow=2.5, v0=1.2, stand=True):
    """both feet slide, one ahead of the other, and friction stops the body: the brace keeps the push of the ground between the feet"""
    T = v0 / slow; sc = Scene(hz, T + .5).ground(); go = np.minimum(sc.t, T); z = v0 * go - slow * go * go / 2; b = Body(sc.n, np.stack([0 * z, 0 * z + .86, z], 1))
    for s, x, ahead in (('L', .06, .32), ('R', -.06, -.16)): b.feet[s] = np.stack([0 * z + x, 0 * z + ANKLE, z + ahead - SOLE], 1)
    b.solve(); sc.bodies['p'] = (b, 'p')
    for s in 'LR': sc.stand('p', s, 0, T, mode='slide'); sc.stand('p', s, T + 1 / hz, 99)
    return sc


def edge(hz):
    """standing with the toes past the edge of the ground"""
    sc = Scene(hz, 1.).ground(z1=.08); standing(sc, toes=False).solve(); return sc


def fall(hz):
    """tips over an edge: the feet hold until the push of the ground is gone, then nothing holds the body"""
    t0, soft = .45, .08; sc = Scene(hz, 1.05).ground(z1=.14); m = 40; dt = 1 / (hz * m); c, v = np.array([0., .90, .02]), np.array([0., 0., .30]); C = []
    for i in range(sc.n * m):
        if i % m == 0: C.append(c.copy())
        F = G * (1 - ease((i * dt - t0) / soft)); v = v + np.array([0, F - G, c[2] * F / .90]) * dt; c = c + v * dt
    b = Body(sc.n, np.array(C)); q = (sc.t - t0 - soft * .8) / .45; b.loose = ease(q)
    for s, x in (('L', .06), ('R', -.06)): b.feet[s] = np.stack([0 * q + x, ANKLE + .16 * bump(q), 0 * q - SOLE + .30 * ease(q * 2)], 1); sc.stand('p', s, 0, t0 + soft * .8)
    b.solve(); sc.bodies['p'] = (b, 'p'); sc.events.append(dict(id='f', kind='fall', actor='p', i=[sc.k(t0), sc.n - 1], reason='steps too far')); return sc


def tap(hz, speed=0.):
    """on the left foot; the right foot touches the ground for two samples, at rest or moving"""
    sc = Scene(hz, 1.).ground(); b = follow(sc, [('L', 0, 99, .0, -SOLE, 0.), ('R', 0, 99, -.16, -SOLE, 0.)], STAND); b.com = b.com * [0, 1, 1]; k = sc.k(.5); far = np.arange(sc.n) - k; gap = np.maximum(np.maximum(-far, far - 1), 0) / hz
    b.feet['R'] += np.stack([0 * gap, .05 * ease(gap / .15), .12 * np.sin(np.pi * far / hz * speed / .12 / np.pi)], 1); b.solve(); sc.bodies['p'] = (b, 'p'); sc.stand('p', 'L', 0, 99, load=1.); sc.stand('p', 'R', k / hz, (k + 1) / hz, load=0.); return sc


def cart(hz, left_behind=False):
    """standing on a thing that moves .3 m"""
    sc = Scene(hz, 1.6); go = .3 * ease((sc.t - .3) / 1.); path = np.outer(go, [0, 0, 1.]); sc.ground(-.5, .5, -.6, .6, id='cart', path=path); b = standing(sc, on='cart'); b.com = pushed(sc, path, STAND)
    if not left_behind: b.feet = {s: f + path for s, f in b.feet.items()}
    else: b.com = b.com * [1, 1, 0]
    b.solve(); return sc


def take(a, b, s, side, amount, away, along=.86, gap=0., off=0., toward=(-.18, 1.35, .1), turned=-1., **shape):
    """put hand `s` of body a round the forearm `side` of body b. away: metres still to go along the palm; off: metres slipped along the bone"""
    e, w = b.P[side + 'elbow'], b.P[side + 'wrist']; axis = unit(w - e); r = np.array(toward) - (e + w) / 2; r = unit(r - axis * np.sum(r * axis, 1, keepdims=True)); normal = np.cross(axis, r) * turned; X = normal * (1. if s == 'R' else -1.); H = np.stack([X, r, np.cross(X, r)], -1)      # the palm looks along the normal, the fingers point away from body a
    a.wrist[s] = e + axis * (.26 * along + off + 0 * amount)[:, None] - normal * (HAND + WRIST + .001 + gap + away)[:, None] + r * .047; a.hand[s] = H; a.fingers[s] = hand_turns(s, amount, **shape)


def pull(hz, load=True, let_go=True, opens=True, slip=0., stays=0., **hand):
    """p takes q by the forearm, both feel the weight, p lets go"""
    sc = Scene(hz, 2.1).ground(); t = sc.t; t0, t1 = .6, 1.5; a, b = standing(sc, 'p'), standing(sc, 'q', z=.72, yaw=180.); pulls = ease((t - t0) / .45) * (1 - ease((t - t1 - .05) / .45)) * load
    b.arm['L'] = (np.full(sc.n, 40.), np.full(sc.n, 125.)); b.pitch = 9 * pulls; b.com = b.com + np.outer(pulls, [0, 0, -.045]); b.solve(); a.com = a.com + np.outer(pulls, [0, -.035, -.03]); a.pitch = -3 * pulls
    near, gone = ease((t - .1) / (t0 - .1)), ease((t - t1 - stays - .04) / .35) * let_go; amount = (ease((t - t0 + .2) / .2) if opens else 1.) * (1 - ease((t - t1 - stays) / .2) * let_go)
    take(a, b, 'R', 'L', amount, .16 * (1 - near) + .16 * gone, off=slip * ease((t - t0 - .1) / .6), **hand); a.solve(); k = [sc.k(t0), sc.k(t1) if let_go else sc.n - 1]
    sc.contact('p', 'Rhand', 'Rpalm', dict(actor='q', part='Lforearm', patch='Lwrist_ring_outer'), k, 'grip', 80., 'N', approach=sc.k(.1), acquire=k[0], release=min(sc.n - 1, k[1] + 1)); return sc


def hang(hz, gap=0.):
    """the light one hangs from the hand of the other, past the edge of the ground"""
    sc = Scene(hz, .8).ground(z1=.17); a = standing(sc, 'p', height=.84); b = Body(sc.n, np.tile([-.02, -.08, .37], (sc.n, 1))); b.yaw = b.yaw + 180.; b.arm['L'] = (np.full(sc.n, 180.), np.zeros(sc.n)); sc.bodies['light'] = (b, 'light'); b.solve()
    a.com = a.com + [0, 0, -.09]; a.pitch = a.pitch + 30.; take(a, b, 'R', 'L', np.ones(sc.n), np.zeros(sc.n), gap=gap, toward=(-.18, 1.2, .0)); a.solve()
    sc.contact('p', 'Rhand', 'Rpalm', dict(actor='light', part='Lforearm', patch='Lwrist_ring_outer'), [0, sc.n - 1], 'grip', 245., 'N', acquire=None, release=None); return sc


def touching(hz, gap=0.):
    """an open hand laid on a forearm"""
    sc = pull(hz, load=False, gap=gap, fist=.12, thumb_way=-1); h = [sc.k(.5), sc.k(1.6)]; sc.contacts[-1].update(mode='touch', load=dict(claim=0, unit='N')); sc.contacts[-1]['i'].update(acquire=h[0], hold=h, release=h[1] + 1); return sc      # it lies there from .5 s on


def tilt(b, s, pitch, edge):
    """the foot turned about its own cross axis over an edge of its underside, `edge` metres in front of the ankle; degrees, + is toes down"""
    a = np.radians(pitch); z = 0 * a; y0, z0 = -ANKLE, edge; b.foot_pitch[s] = pitch; b.feet[s] = b.feet[s] + np.stack([z, y0 - (y0 * np.cos(a) - z0 * np.sin(a)), z0 - (y0 * np.sin(a) + z0 * np.cos(a))], 1)
def one_foot(hz, seconds=1.):
    """on the left foot; the right one is free to touch with a part of its sole and carries nothing"""
    sc = Scene(hz, seconds).ground(); b = follow(sc, [('L', 0, 99, .0, -SOLE, 0.), ('R', 0, 99, -.16, -SOLE, 0.)], STAND); b.com = b.com * [0, 1, 1]; sc.bodies['p'] = (b, 'p'); sc.stand('p', 'L', 0, 99, load=1.); return sc, b


def heel_only(hz): sc, b = one_foot(hz); tilt(b, 'R', np.full(sc.n, -12.), -.05); b.solve(); sc.press('p', 'R', 'foot', 'heel', 0, 99, load=0.); return sc
def toe_only(hz): sc, b = one_foot(hz); tilt(b, 'R', np.full(sc.n, 25.), .13); b.solve(); sc.press('p', 'R', 'toes', 'toe', 0, 99, load=0.); return sc
def rolling(hz):
    """heel, whole foot, ball, toes"""
    sc, b = one_foot(hz); t = sc.t; base = b.feet['R'].copy(); down, up = -12 * (1 - ease((t - .2) / .2)), 30 * ease((t - .6) / .2); tilt(b, 'R', down, -.05); first = b.feet['R']; b.feet['R'] = base; tilt(b, 'R', up, .13)
    b.feet['R'] = np.where((t < .5)[:, None], first, b.feet['R']); b.foot_pitch['R'] = down + up; b.solve()
    sc.press('p', 'R', 'foot', 'heel', 0, .34, load=0.); sc.press('p', 'R', 'foot', 'sole', .34, .63, load=0.); sc.press('p', 'R', 'foot', 'ball', .64, .70, load=0.); sc.press('p', 'R', 'toes', 'toe', .37, 99, load=0.); return sc


def quick_arm(hz):
    """a fast throw of one arm: the hand reaches about 7 m/s"""
    sc = Scene(hz, 1.).ground(); b = standing(sc); go = ease((sc.t - .35) / .30); b.arm['R'] = (-20 + 110 * go, 100 - 80 * go); b.solve(); return sc


def fine(name):
    """a control with its joints rounded to a tenth of a millimetre"""
    def make(hz):
        sc = CONTROLS[name][0](hz); data = sc.data()
        for row in data['samples']:
            for a in row['actors'].values(): a['joints'] = {j: [round(x, 4) for x in p] for j, p in a['joints'].items()}; a['root']['p'] = a['joints']['pelvis']
        sc.data = lambda: data; return sc
    return make


# name: (builder, rates, {rule that asks for a person here: why})
PLAIN = {n: (f, RATES, {}) for n, f in dict([('still', still), ('walk', walk), ('run', run), ('turn', turn), ('stop', stop), ('foot partly over an edge', edge), ('fall over an edge', fall), ('short contact', tap), ('standing on a moving cart', cart), ('touch', touching),
                                             ('on the heel only', heel_only), ('on the toes only', toe_only), ('rolling foot', rolling), ('quick arm', quick_arm), ('run, rounded', fine('run')), ('quick arm, rounded', fine('quick arm'))]).items()}
_HANG = 'the load arrives before the file, so the hold is not proven to carry anybody'
CONTROLS = {**PLAIN, 'braced slide': (slide, RATES, {'SUP-06': 'an authored slide always goes to a person, as in BLK-05'}), 'grip and pull': (pull, RATES, {'SUP-11': 'both stand, so how much the hold carries cannot be measured'}),
            'hanging from a hold': (hang, RATES, {'GRP-05': 'taking hold is before the file', 'GRP-07': _HANG, 'SUP-07': _HANG, 'SUP-08': _HANG, 'SUP-09': _HANG, 'SUP-11': _HANG})}
MODEL = {f'SUP-{k:02}': 'the centre of mass comes from a table of body segments, not from this body' for k in (7, 8, 9, 10, 11)}
MODEL['SUP-12']='legacy fixtures have no independently calibrated full material foot envelopes; non-overlapping measured patch proxy only' # remains NEEDS REVIEW
GATES = dict(TMP=temporal, SUP=support, GRP=grasp)
BUILT, JUDGED = {}, {}
HZ, ODD = 240, 121                          # of the case that is running. The odd sample is on no 24, 48 or 60 frame
def at_rate(hz):
    global HZ, ODD
    HZ, ODD = hz, {120: 61, 240: 121, 480: 243}[hz]
def built(name, hz=None):
    hz = hz or HZ
    if (name, hz) not in BUILT: BUILT[name, hz] = CONTROLS[name][0](hz).data()
    return BUILT[name, hz]
def judged(name, gate, hz=None):
    hz = hz or HZ
    if (name, hz, gate) not in JUDGED: JUDGED[name, hz, gate] = GATES[gate].check(built(name, hz), FOLDER)
    return JUDGED[name, hz, gate]
def failing(F): return {f['rule'] for f in F if f['verdict'] == 'FAIL'}
def settled(f):
    """nothing is wrong and nothing is open, but for the one doubt every body has: its centre of mass is a model"""
    return f['verdict'] in ('PASS', 'NOT APPLICABLE') or f['verdict'] == 'NEEDS REVIEW' and f['rule'] in MODEL and f['evidence']['kind'] == 'proxy' and not f['missing'] and f['observed'].endswith('| evidence is proxy')




# ---- faults --------------------------------------------------------------------------------------------------------------------
def data_of(name, change, hz=None):
    """a control with its numbers changed"""
    d = json.loads(json.dumps(built(name, hz))); change(d); return d
def body_of(name, change, hz=None):
    """a control whose body is asked for something else and solved again, so joints and rotations still agree"""
    sc = CONTROLS[name][0](hz or HZ); change(sc, sc.bodies['p'][0]); sc.bodies['p'][0].solve(); return sc.data()
def at(k, value, base):
    """an array that is `value` more at one sample"""
    out = np.array(base, float).copy() + 0; out[k] += value; return out
def from_(k, value, base): out = np.array(base, float).copy(); out[k:] += value; return out
def each(d, first, last, change, w='p'):
    for s in d['samples'][first:last + 1]: change(s['actors'][w])
def shift(joints, by):
    def f(a):
        for j in joints: a['joints'][j] = [round(x + y, 6) for x, y in zip(a['joints'][j], by)]
    return f
def beyond(j): return [x for x in temporal.JOINTS if x == j or temporal.PARENT[x] and x != 'pelvis' and x in _below(j)]
def _below(j): out = {j}; [out.add(x) for x in temporal.JOINTS if temporal.PARENT[x] in out]; return out
def swap_legs(a):
    for j in ('hip', 'knee', 'ankle', 'heel', 'ball', 'toe'): J = a['joints']; J['L' + j], J['R' + j] = J['R' + j], J['L' + j]
def other_side(a):
    J = {k: np.array(v) for k, v in a['joints'].items()}; h, k, f = J['Lhip'], J['Lknee'], J['Lankle']; u = unit(f - h); a['joints']['Lknee'] = (2 * (h + u * ((k - h) @ u)) - k).tolist()
def set_(path, value):
    def f(d):
        for p in path[:-1]: d = d[p]
        d[path[-1]] = value
    return f
def drop(path):
    def f(d):
        for p in path[:-1]: d = d[p]
        del d[path[-1]]
    return f
def scale_q(a): a['local']['Lelbow'] = [1.01 * x for x in a['local']['Lelbow']]
def yaw_jump(sc, b): b.yaw = from_(ODD, 180., b.yaw)
def snap(sc, b): a, e = b.arm['L']; b.arm['L'] = (a, from_(ODD, 60., e))
def turn_head(sc, b): b.head = at(ODD, 180., b.head)
def lift(sc, b): sc.contacts.clear(); b.com = b.com + [0, .3, 0]; b.feet = {s: f + [0, .3, 0] for s, f in b.feet.items()}
def creep(sc, b): b.feet['R'] = b.feet['R'] + np.outer(.10 * sc.t / sc.t[-1], [0, 0, 1])
def push_foot(sc, b):
    b.feet['R'] = b.feet['R'] + np.outer(.15 * sc.t**2, [0, 0, 1])
    for c in sc.contacts:
        if c['a']['part'][0] == 'R': c['mode'] = 'slide'
def sink(sc, b): b.feet['R'] = b.feet['R'] + np.outer(-.03 * bump((sc.t - .3) / .4), [0, 1, 0])
def lean(sc, b): b.com = b.com + [0, -.05, .22]
def halt(sc, b): t0 = .5; v = 1.5 * np.where(sc.t < t0, 1., 1 - ease((sc.t - t0) / .04)); b.com = b.com + np.outer(np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 / sc.hz)]), [0, 0, 1]); b.loose = b.loose + 1.
def all_contacts(key, value):
    def f(d):
        for c in d['contacts']: c[key] = value
    return f
def not_claimed(*parts): return lambda d: d.update(contacts=[c for c in d['contacts'] if c['a']['part'] not in parts])
def longer(d): [c['i'].update(hold=[c['i']['hold'][0], d['samples_n'] - 1], release=None) for c in d['contacts']]
def longer_tap(d): [c['i'].update(hold=[c['i']['hold'][0] - HZ // 8, c['i']['hold'][1] + HZ // 8], acquire=None, release=None) for c in d['contacts'] if c['a']['part'][0] == 'R']
def bad_plane(d): d['surfaces'][0]['local'][0][1] = .2
def dent(d): L = d['surfaces'][0]['local']; L.insert(1, [L[0][0] + 1., 0., (L[0][2] + L[1][2]) / 2])
def own_arm(hz):
    """p holds p's own left forearm; the claim says it is q's"""
    sc = pull(hz); a = sc.bodies['p'][0]; a.arm['L'] = (np.full(sc.n, 30.), np.full(sc.n, 75.)); away = a.wrist.pop('R'); hand, fingers = a.hand.pop('R'), a.fingers.pop('R'); a.solve()
    for _ in range(4): take(a, a, 'R', 'L', np.ones(sc.n), np.zeros(sc.n), along=.7); a.solve()
    return sc.data()
def back_hand(sc, b): b.fingers['R'] = {k.replace('L', 'R'): v for k, v in hand_turns('L', np.ones(sc.n)).items()}
def turn_palm(sc, b): b.hand['R'] = b.hand['R'] * [-1., 1., -1.]
def cut_up(d):
    """the claims of the sliding foot as plants of a tenth of a second, one after the other"""
    old = d['contacts']; d['contacts'] = [c for c in old if c['a']['part'][0] == 'L']
    for c in old:
        if c['a']['part'][0] == 'R':
            for a in range(0, d['samples_n'], HZ // 10): h = [a, min(a + HZ // 10 - 1, d['samples_n'] - 1)]; d['contacts'].append(dict(c, id=f"{c['id']}.{a}", i=dict(approach=None, acquire=h[0], hold=h, release=h[1])))
def sliced(): d = body_of('still', creep); cut_up(d); return d
def block(d):
    x, y, z = d['samples'][0]['actors']['p']['joints']['Lknee']; d['surfaces'].append(dict(d['surfaces'][0], id='block', local=[[x - .05, y - .03, z - .05], [x - .05, y - .03, z + .3], [x + .05, y - .03, z + .3], [x + .05, y - .03, z - .05]]))
def hover(sc, b): sc.contacts.clear(); b.com = b.com + [0, .004, 0]; b.feet = {s: f + [0, .004, 0] for s, f in b.feet.items()}
def same_point(hz): return pull(hz, gap=-(HAND + WRIST + .001), along=.95).data()
def unseen(d): d['visibility'] = {'p': [dict(i=[0, d['samples_n'] - 1], state='out')]}
def snap_unseen(): d = body_of('still', snap); unseen(d); return d
def event(kind): return lambda d: d['events'].append(dict(id='e', kind=kind, actor='p', i=[HZ // 4, HZ // 4 + HZ // 6], reason='claimed'))
def exchange(d): a, b = d['samples'][ODD], d['samples'][ODD + 1]; a['actors'], b['actors'] = b['actors'], a['actors']
def repeat(d): d['samples'][ODD]['actors'] = d['samples'][ODD - 1]['actors']
def renumber(d): a, b = d['samples'][ODD], d['samples'][ODD + 7]; a['i'], b['i'] = b['i'], a['i']
def mend(d, name, change): s = make_skeleton(70.); change(s); d['skeletons'][name] = save_skeleton('other', s)

def shake(joints, size, every=None):
    """joints go `size` metres up and back again, one native sample each way, or every 1/`every` of a second"""
    def f(d):
        for k, row in enumerate(d['samples']): shift(joints, [0, (size if (k * every // HZ if every else k) % 2 else 0.), 0])(row['actors']['p'])
    return f
def wobble(what):
    """2 degrees one way and back, one native sample each"""
    def f(sc, b):
        w = 2. * (np.arange(sc.n) % 2)
        if what == 'elbow': a, e = b.arm['L']; b.arm['L'] = (a, e + w)
        else: setattr(b, what, getattr(b, what) + w)
    return f
def second(d): L = json.loads(json.dumps(d['surfaces'][0])); L['id'] = 'mat'; d['surfaces'].append(L)
def halves(d):
    """the ground is cut in two under the feet; only the back half is named by the claims"""
    second(d); a, b = (s['local'] for s in d['surfaces']); [p.__setitem__(2, .0) for p in a if p[2] > 0]; [p.__setitem__(2, .0) for p in b if p[2] < 0]
def loads(L, R=None):
    """(sole, toes) in body weights for the left foot and the right one"""
    def f(d):
        for c in d['contacts']: c['load'] = dict(claim=(L if c['a']['part'][0] == 'L' or R is None else R)['toe' in c['a']['patch']], unit='BW')
    return f
def tilted(hz): sc, b = one_foot(hz); tilt(b, 'R', np.full(sc.n, -math.degrees(math.asin(.12 / .18))), -.05); b.solve(); sc.press('p', 'R', 'foot', 'sole', 0, 99, load=0.); return sc
def weightless(hz):
    """the feet still touch, the body drops at 8 m/s2 and is thrown sideways at 6: the ground carries almost nothing and cannot do that"""
    sc = Scene(hz, .34).ground(); b = standing(sc); g, h = np.maximum(0, sc.t - .1), np.maximum(0, sc.t - .2); b.com = b.com + np.stack([0 * g, -4 * g * g, 3 * h * h], 1); b.solve(); return sc
def hanging_still(seconds):
    def f(): sc = still(HZ, seconds); lift(sc, sc.bodies['p'][0]); sc.bodies['p'][0].solve(); return sc.data()
    return f
def heels(d): d['contacts'] = [dict(c, a=dict(c['a'], patch=c['a']['patch'].replace('sole', 'heel'))) for c in d['contacts']]
def cut_off(d):
    """the file ends just after the hand is let go"""
    n = d['contacts'][-1]['i']['release'] + 3; d['samples'] = d['samples'][:n]; d['samples_n'] = n
    for rows in d['presence'].values(): rows[0]['i'][1] = n - 1
    for c in d['contacts']: c['i'].update(hold=[c['i']['hold'][0], min(n - 1, c['i']['hold'][1])], release=min(n - 1, c['i']['release']))
def coarse(d):
    for row in d['samples']:
        for a in row['actors'].values(): a['joints'] = {j: [round(x, 2) for x in p] for j, p in a['joints'].items()}
def riding():
    """two people who only stand, and hold, while the ground under both of them moves away and down"""
    sc = pull(HZ, load=False); d = sc.data(); path = np.outer(ease((sc.t - .6) / .45), [.075, -.03, 0])
    for row, off in zip(d['samples'], path):
        for a in row['actors'].values(): shift(list(a['joints']), off)(a); a['root']['p'] = a['joints']['pelvis']
    d['objects'][0].update(static=False, transforms=[dict(p=[round(x, 6) for x in off.tolist()], q=[1, 0, 0, 0]) for off in path]); return d
def fist(release=None):
    """the hand leaves as a closed fist; release: the second that is declared for letting go"""
    sc = pull(HZ); b = sc.bodies['p'][0]; k = sc.k(1.5)
    for v in b.fingers['R'].values(): v[k:] = v[k]
    b.solve(); d = sc.data()
    if release: d['contacts'][-1]['i']['release'] = sc.k(release)
    return d
def claim(**new): return lambda d: d['contacts'][-1].update(new)
def moment(key, t): return lambda d: d['contacts'][-1]['i'].update({key: round(t * HZ)})
def twice(k): return lambda d: d['contacts'].append(dict(json.loads(json.dumps(d['contacts'][k])), id='again'))
def number_again(d): d['samples'][ODD]['i'] = ODD + 1
WALK, PULL = 'walk', 'grip and pull'
FAULTS = [   # rule, name, the control it is compared with, how to make it
    ('TMP-01', 'missing sample', WALK, lambda: data_of(WALK, drop(['samples', ODD]))), ('TMP-01', 'samples shuffled', WALK, lambda: data_of(WALK, renumber)),
    ('TMP-01', 'body missing while present', WALK, lambda: data_of(WALK, drop(['samples', ODD, 'actors', 'p']))), ('TMP-01', 'off camera used as a reason to skip', WALK, lambda: data_of(WALK, set_(['presence', 'p', 0, 'state'], 'off-camera'))),
    ('TMP-02', 'two poses swapped', WALK, lambda: data_of(WALK, exchange)), ('TMP-02', 'pose repeated', WALK, lambda: data_of(WALK, repeat)),
    ('TMP-03', 'joint missing for one sample', WALK, lambda: data_of(WALK, drop(['samples', ODD, 'actors', 'p', 'joints', 'Lhand']))), ('TMP-03', 'joint is not a number', WALK, lambda: data_of(WALK, set_(['samples', ODD, 'actors', 'p', 'joints', 'Lhand'], [0., math.nan, 0.]))),
    ('TMP-03', 'rotation not of unit length', WALK, lambda: data_of(WALK, lambda d: each(d, ODD, ODD, scale_q))), ('TMP-03', 'skeleton file changed', WALK, lambda: data_of(WALK, set_(['skeletons', 'p', 'sha256'], '0' * 64))),
    ('TMP-04', 'hand jumps for one sample', 'still', lambda: data_of('still', lambda d: each(d, ODD, ODD, shift(beyond('Lwrist'), [.3, 0, 0])))), ('TMP-05', 'hand jerks 5 cm', 'still', lambda: data_of('still', lambda d: each(d, ODD, ODD, shift(beyond('Lwrist'), [.05, 0, 0])))),
    ('TMP-06', 'pelvis pops 1 cm for one sample', 'still', lambda: data_of('still', lambda d: each(d, ODD, ODD, shift(['pelvis'], [0, .01, 0])))),
    ('TMP-06', 'hand shakes 1 mm at every sample', 'still', lambda: data_of('still', shake(['Lhand'], .001))), ('TMP-06', 'whole body shakes 1 mm at every sample', 'still', lambda: data_of('still', shake(temporal.JOINTS, .001))), ('TMP-06', 'hand shakes 1 mm, 60 times a second', 'still', lambda: data_of('still', shake(['Lhand'], .001, 120))),
    ('TMP-06', 'hand jitters 1.5 mm for one sample', 'still', lambda: data_of('still', lambda d: each(d, ODD, ODD, shift(['Lhand'], [0, .0015, 0])))), ('TMP-07', 'body shakes 2 degrees at every sample', 'still', lambda: body_of('still', wobble('yaw'))), ('TMP-09', 'head shakes 2 degrees at every sample', 'still', lambda: body_of('still', wobble('head'))), ('TMP-10', 'elbow shakes 2 degrees at every sample', 'still', lambda: body_of('still', wobble('elbow'))),
    ('TMP-01', 'true in place of sample 1', WALK, lambda: data_of(WALK, set_(['samples', 1, 'i'], True))),
    ('SUP-01', 'a sample number twice: no verdict on a broken clock', 'still', lambda: data_of('still', number_again)), ('GRP-01', 'a sample number twice: no verdict on a broken clock', PULL, lambda: data_of(PULL, number_again)),
    ('SUP-03', 'sole claimed, one edge of it down', 'on the heel only', lambda: tilted(HZ).data()), ('SUP-03', 'a contact claimed twice', 'still', lambda: data_of('still', twice(0))), ('SUP-04', 'claim on one surface, feet on two', 'still', lambda: data_of('still', second)), ('SUP-04', 'half of each foot on a surface that is not claimed', 'still', lambda: data_of('still', halves)), ('SUP-04', 'heels claimed, whole soles down', 'still', lambda: data_of('still', heels)),
    ('SUP-07', 'floating for a tenth of a second', 'still', hanging_still(.1)), ('SUP-09', 'thrown sideways with no weight on the ground', 'still', lambda: weightless(HZ).data()),
    ('SUP-11', 'loads that are all 0', 'still', lambda: data_of('still', loads((0, 0)))), ('SUP-11', 'loads that are all one body weight', 'still', lambda: data_of('still', loads((1, 1)))), ('SUP-11', 'loads twice the weight in all', 'still', lambda: data_of('still', loads((.8, .2)))),
    ('SUP-11', 'all the load on the toes', 'still', lambda: data_of('still', loads((0, .5)))), ('SUP-11', 'all the load on one foot of two', 'still', lambda: data_of('still', loads((.8, .2), (0, 0)))), ('SUP-11', 'a hold said to carry three times the one who hangs', 'hanging from a hold', lambda: data_of('hanging from a hold', claim(load=dict(claim=735., unit='N')))),
    ('GRP-01', 'one hand in two holds at once', PULL, lambda: data_of(PULL, twice(-1))), ('GRP-01', 'true in place of a sample number', PULL, lambda: data_of(PULL, lambda d: d['contacts'][-1]['i'].update(approach=True))),
    ('GRP-05', 'taking hold declared half a second early', PULL, lambda: data_of(PULL, moment('acquire', .1))), ('GRP-07', 'both ride on ground that moves', PULL, riding), ('GRP-07', 'a million newtons', PULL, lambda: data_of(PULL, claim(load=dict(claim=1e6, unit='N')))), ('GRP-07', 'load in an unknown unit', PULL, lambda: data_of(PULL, claim(load=dict(claim=80., unit='bananas')))), ('GRP-07', 'load below nothing', PULL, lambda: data_of(PULL, claim(load=dict(claim=-1., unit='N')))),
    ('GRP-08', 'leaves as a closed fist', PULL, fist), ('GRP-08', 'leaves as a closed fist, release declared late', PULL, lambda: fist(1.75)), ('GRP-08', 'release declared long after the hand is gone', PULL, lambda: data_of(PULL, moment('release', 2.1))), ('GRP-10', 'closed fist through the arm, release declared late', PULL, lambda: fist(1.75)),
    ('GRP-10', 'the claim names another arm than the one held', PULL, lambda: data_of(PULL, lambda d: d['contacts'][-1]['b'].update(part='Rforearm', patch='Rwrist_ring_outer'))),
    ('TMP-07', 'body turns 180 in one sample', 'still', lambda: body_of('still', yaw_jump)), ('TMP-07', 'declared turn does not excuse a flip', 'turn', lambda: body_of('turn', yaw_jump)),
    ('TMP-08', 'joint moved off its rotation', 'still', lambda: data_of('still', lambda d: each(d, 0, 999, shift(['Lelbow'], [0, 0, .005])))), ('TMP-08', 'root turned round', 'still', lambda: data_of('still', lambda d: each(d, 0, 999, lambda a: a['root'].update(q=[0., 0., 1., 0.])))),
    ('TMP-09', 'head flipped for one sample', 'still', lambda: body_of('still', turn_head)), ('TMP-10', 'elbow snaps', 'still', lambda: body_of('still', snap)), ('TMP-10', 'elbow snaps while out of the picture', 'still', snap_unseen),
    ('TMP-10', 'knee bends to the other side', WALK, lambda: data_of(WALK, lambda d: each(d, ODD, 999, other_side))), ('TMP-11', 'legs swap for good in one sample', WALK, lambda: data_of(WALK, lambda d: each(d, ODD, 999, swap_legs))),
    ('TMP-12', 'forearm 5 percent long', 'still', lambda: data_of('still', lambda d: each(d, 0, 999, shift(beyond('Lwrist'), [0, -.013, 0])))), ('TMP-13', 'impact declared, nothing hits', WALK, lambda: data_of(WALK, event('impact'))), ('TMP-13', 'turn declared, no turn', WALK, lambda: data_of(WALK, event('turn'))),
    ('SUP-01', 'surface not planar', 'still', lambda: data_of('still', bad_plane)), ('SUP-01', 'surface not convex', 'still', lambda: data_of('still', dent)), ('SUP-02', 'foot 3 cm in the ground', 'still', lambda: body_of('still', sink)),
    ('SUP-02', 'knee inside a block', 'still', lambda: data_of('still', block)), ('SUP-04', 'hovering just above the ground', 'still', lambda: body_of('still', hover)), ('SUP-05', 'slow slide cut into short plants', 'still', sliced),
    ('SUP-03', 'plant claimed past the edge', 'foot partly over an edge', lambda: data_of('foot partly over an edge', lambda d: [p.__setitem__(2, -.5) for p in d['surfaces'][0]['local'] if p[2] > 0])), ('SUP-03', 'plant claimed while falling past the edge', 'fall over an edge', lambda: data_of('fall over an edge', longer)),
    ('SUP-03', 'plant claimed in the air', 'short contact', lambda: data_of('short contact', longer_tap)), ('SUP-04', 'contact not claimed', 'still', lambda: data_of('still', not_claimed('Rfoot', 'Rtoes'))),
    ('SUP-05', 'slow 10 cm slide of a plant', 'still', lambda: body_of('still', creep)), ('SUP-05', 'sliding in a contact of two samples', 'short contact', lambda: tap(HZ, 1.5).data()), ('SUP-05', 'left behind by a moving cart', 'standing on a moving cart', lambda: cart(HZ, True).data()),
    ('SUP-05', 'slide not declared', 'braced slide', lambda: data_of('braced slide', all_contacts('mode', 'plant'))), ('SUP-06', 'slide without a reason', 'braced slide', lambda: data_of('braced slide', all_contacts('reason', ''))), ('SUP-06', 'slide that speeds up by itself', 'braced slide', lambda: body_of('still', push_foot)),
    ('SUP-07', 'floating', 'still', lambda: body_of('still', lift)), ('SUP-07', 'low gravity', 'run', lambda: run(HZ, 4.).data()), ('SUP-07', 'hanging from a hold that is 3 cm off', 'hanging from a hold', lambda: hang(HZ, .03).data()), ('SUP-08', 'standing far outside the feet', 'still', lambda: body_of('still', lean)),
    ('SUP-09', 'stop on ice', 'stop', lambda: data_of('stop', set_(['surfaces', 0, 'friction', 'value'], .05))), ('SUP-10', 'instant stop', 'stop', lambda: body_of('still', halt)), ('SUP-11', 'load of half the real one', WALK, lambda: data_of(WALK, loads((.4, .1)))),
    ('GRP-01', "grip on own arm labelled as the other person's", PULL, lambda: own_arm(HZ)), ('GRP-01', 'hand shaped for the other side', PULL, lambda: body_of(PULL, back_hand)), ('GRP-01', 'grip on another face than the one named', PULL, lambda: data_of(PULL, lambda d: d['contacts'][-1]['b'].update(patch='Lwrist_ring_inner'))), ('GRP-02', 'grip 3 cm off', PULL, lambda: pull(HZ, gap=.03).data()), ('GRP-02', 'grip 3 cm inside', PULL, lambda: pull(HZ, gap=-.03).data()),
    ('GRP-02', 'two hands at one point', PULL, lambda: same_point(HZ)), ('GRP-03', 'palm turned away', PULL, lambda: body_of(PULL, turn_palm)), ('GRP-04', 'fist beside the wrist', PULL, lambda: pull(HZ, fist=1.5).data()), ('GRP-04', 'thumb on the wrong side', PULL, lambda: pull(HZ, thumb_way=-1).data()),
    ('GRP-05', 'hand never opens before the hold', PULL, lambda: pull(HZ, opens=False).data()), ('GRP-06', 'hand slides along the arm', PULL, lambda: pull(HZ, slip=-.06).data()), ('GRP-07', 'hold takes no load', PULL, lambda: pull(HZ, load=False).data()), ('GRP-08', 'still holding after the release', PULL, lambda: pull(HZ, stays=.3).data()),
    ('GRP-09', 'touch 4 cm off', 'touch', lambda: touching(HZ, .04).data()), ('GRP-10', 'grip not claimed', PULL, lambda: data_of(PULL, lambda d: d['contacts'].pop())),
]
DOUBTS = [   # something is not known: the rule must ask, not pass and not fail
    ('SUP-07', 'in the air for 0.04 s, at rest', hanging_still(.04), (480,)), ('SUP-07', 'in the air for 0.033 s, at rest', hanging_still(.033), (240, 480)), ('SUP-07', 'in the air for 0.015 s, at rest', hanging_still(.015), (480,)), ('TMP-05', 'numbers rounded to a centimetre', lambda: data_of('still', coarse)), ('GRP-08', 'the file ends as the hand lets go', lambda: data_of(PULL, cut_off)),
    ('GRP-07', 'hold without any load entry', lambda: data_of(PULL, lambda d: d['contacts'][-1].pop('load'))), ('GRP-06', 'too few samples a second', lambda: pull(48).data(), (240,)), ('SUP-05', 'too few samples a second', lambda: still(48).data(), (240,)), ('SUP-07', 'hanging from a hold whose load is not stated', lambda: data_of('hanging from a hold', claim(load=None))),
    ('TMP-01', 'too few samples a second', lambda: still(60).data(), (240,)), ('TMP-03', 'no skeleton file', lambda: data_of('still', drop(['skeletons', 'p']))), ('SUP-03', 'no patches on the feet', lambda: data_of('still', drop(['skeletons', 'p']))), ('SUP-09', 'friction not stated', lambda: data_of('still', set_(['surfaces', 0, 'friction', 'value'], None))),
    ('SUP-11', 'load not stated', lambda: data_of('still', all_contacts('load', dict(claim=None, unit='N')))), ('SUP-08', 'body mass unknown while two are joined', lambda: data_of(PULL, lambda d: mend(d, 'q', lambda s: s.pop('mass_kg')))),
    ('GRP-02', 'no radius for the held arm', lambda: data_of(PULL, lambda d: mend(d, 'q', lambda s: s['parts']['Lforearm'].pop('radius')))), ('GRP-02', 'no radius for the fingers', lambda: data_of(PULL, lambda d: mend(d, 'p', lambda s: s['parts']['Rindex2'].pop('radius')))),
    ('GRP-07', 'load of the hold not stated', lambda: data_of(PULL, lambda d: d['contacts'][-1].update(load=dict(claim=None, unit='N')))), ('GRP-09', 'grip called a touch', lambda: data_of(PULL, lambda d: d['contacts'][-1].update(mode='touch'))),
]


# ---- running -------------------------------------------------------------------------------------------------------------------
class Report:
    def __init__(self, words): self.words, self.good, self.all, self.bad = words, 0, 0, []
    def wants(self, name): return not self.words or any(w in name for w in self.words)
    def say(self, kind, name, ok, text=''): self.all += 1; self.good += bool(ok); self.bad += [] if ok else [name]; print(f"{'ok  ' if ok else 'BAD '} {kind:8} {name:52} {text[:230]}")


def run_control(name, hz):
    asks = CONTROLS[name][2]; F = [f for g in GATES for f in judged(name, g, hz)]; wrong = [f for f in F if not settled(f) and (f['verdict'] == 'FAIL' or f['rule'] not in asks)]; silent = set(asks) - {f['rule'] for f in F if f['verdict'] == 'NEEDS REVIEW'}
    return 'control', f'{name} at {hz}', not wrong and not silent, '; '.join(f"{f['rule']} {f['verdict']}: {f['observed']}" for f in wrong) or f"{len(F)} findings" + (f'; asks a person: {", ".join(sorted(asks))}' if asks else '') + (f'; NO LONGER ASKS: {silent}' if silent else '')
def run_fault(k, hz):
    rule, name, control, make = FAULTS[k][:4]; at_rate(hz); gate = rule[:3]; F = GATES[gate].check(make(), FOLDER); before = rule in failing(judged(control, gate)); hit = [f for f in F if f['rule'] == rule and f['verdict'] == 'FAIL']
    return 'fault', f'{rule} {name} at {hz}', bool(hit) and not before, hit[0]['observed'] if hit else f'NOT CAUGHT; fails instead: {sorted(failing(F))}'
def run_doubt(k, hz):
    rule, name, make = DOUBTS[k][:3]; at_rate(hz); F = [f for f in GATES[rule[:3]].check(make(), FOLDER) if f['rule'] == rule]
    return 'doubt', f'{rule} {name} at {hz}', any(f['verdict'] == 'NEEDS REVIEW' and not settled(f) for f in F) and not failing(F), '; '.join(f"{f['verdict']}: {f['observed']}" for f in F if not settled(f)) or f"NOT ASKED: {[f['verdict'] for f in F]}"
def job(x):
    kind, k, hz = x
    try: return dict(control=run_control, fault=run_fault, doubt=run_doubt)[kind](k, hz)
    except Exception as e: return kind, f'{k} at {hz}', False, f'{type(e).__name__}: {e}'


def movements(report):
    jobs = [('control', n, hz) for n, (_, rates, _) in CONTROLS.items() for hz in rates if report.wants(n)] + [(kind, k, hz) for kind, L, m in (('fault', FAULTS, 4), ('doubt', DOUBTS, 3)) for k, x in enumerate(L) for hz in (x[m] if len(x) > m else RATES) if report.wants(x[1])]
    jobs.sort(key=lambda j: -j[2])                          # the long ones first
    if not jobs: return
    with multiprocessing.get_context('spawn').Pool(min(len(jobs), int(os.environ.get('F3_PROCESSES', 2)))) as pool: out = pool.map(job, jobs, chunksize=1)
    for x in sorted(out, key=lambda x: (x[0] != 'control', x[0], x[1])): report.say(*x)


def times(report):
    R = lambda T, fps: {f['rule'] for f in timeline.check_times(T, len(T), fps) + timeline.check_clock(T, fps) if f['verdict'] == 'FAIL'}; even = lambda fps, n=600: [k / fps for k in range(n)]
    for fps in (24, 48, 60): report.say('control', f'even video times at {fps}', not R(even(fps), fps))
    report.say('fault', 'TL-04 true in place of the number of frames', 'TL-04' in {f['rule'] for f in timeline.check_times([0.], True, 24) if f['verdict'] == 'FAIL'}); report.say('fault', 'TL-04 a time that is not a number', R([k / 24 if k != 9 else math.nan for k in range(24)], 24) >= {'TL-04', 'TL-07'})
    for fps in (48, 60): T = even(fps); T[100] += .001; report.say('fault', f'TL-04 uneven video times at {fps}', 'TL-04' in R(T, fps), 'one frame 1 ms late: 1.5 ms was allowed at every rate before')
    report.say('fault', 'TL-07 59.94 delivered as 60', R([k * 1001 / 60000 for k in range(600)], 60) == {'TL-07'}, 'every step is within the limit, the sum is not')
    report.say('control', 'export at 24, 48 and 60 from 240 hz', [len(timeline.export_samples(2401, [240, 1], [f, 1]) or []) for f in (24, 48, 60)] == [240, 480, 600]); report.say('fault', 'TL-08 48 from 120 hz', timeline.check_export(1201, 120, 48)[0]['verdict'] == 'FAIL')
    if not (shutil.which('ffmpeg') and shutil.which('ffprobe')): report.say('fault', 'TL-04 encoded files', False, 'ffmpeg is not here: the encoded-file cases did not run'); return
    for fps in (24, 48, 60):
        for late in (0, .002):
            out = FOLDER / f'v{fps}{late}.mp4'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=s=32x32:r={fps}', '-frames:v', '24', '-vf', f"settb=1/48000,setpts='N*{48000 // fps}+gt(N,11)*{round(late * 48000)}'", '-fps_mode', 'passthrough', '-enc_time_base', '1/48000', '-video_track_timescale', '48000', str(out)], check=True)
            F = {f['rule'] for f in timeline.check_delivered(out, 24, fps) if f['verdict'] == 'FAIL'}; report.say('fault' if late else 'control', f"{'TL-04 ' if late else ''}{'late frame' if late else 'even'} in an encoded file at {fps}", 'TL-04' in F if late else not F, f'{sorted(F)}')


def form(report):
    flip = lambda a: a.update(root=dict(a['root'], q=[-x for x in a['root']['q']]), local={j: [-x for x in q] for j, q in a['local'].items()})
    F = [f for g in GATES.values() for f in g.check(data_of('turn', lambda d: each(d, ODD, ODD, flip)), FOLDER)]; report.say('control', 'rotations change sign for one sample', not failing(F), 'q and -q are one rotation')
    d = data_of('still', lambda d: d.update(hz=[240, 1])); report.say('control', 'hz as a fraction', not failing(temporal.check(d, FOLDER)))
    F = [f for n in CONTROLS for g in GATES for f in judged(n, g)]; need = ('key', 'rule', 'verdict', 'shot', 'frames', 'expected', 'observed', 'entity', 'unit', 'units', 'evidence'); same = [k for n in CONTROLS for ks in [[f['key'] for g in GATES for f in judged(n, g)]] for k in ks if ks.count(k) > 1]
    report.say('form', 'every finding has its fields', all(k in f for f in F for k in need) and all(f['evidence'].get(k) not in (None, '') for f in F for k in ('kind', 'artifact', 'sha256', 'checker', 'checker_version', 'source')))
    report.say('form', 'keys are not repeated', not same, '; '.join(sorted(set(same))[:2])); report.say('form', 'a PASS names what it judged and lacks nothing', all(f['units'] and not f['missing'] and f['evidence']['kind'] in ('measured', 'reviewed') for f in F if f['verdict'] == 'PASS'))
    report.say('form', 'nothing that rests on the model of the centre of mass is called measured', all(f['evidence']['kind'] != 'measured' for f in F if f['rule'] in MODEL and f['verdict'] != 'NOT APPLICABLE'))
    carried = {n: sum(int(m.sum()) for _, _, m, _ in grasp.holds(temporal.Motion(d, FOLDER))) for n, d in (('sound', built(PULL)), ('no response', pull(HZ, load=False).data()), ('no load stated', data_of(PULL, lambda d: d['contacts'][-1].pop('load'))), ('slips', pull(HZ, slip=-.06).data()), ('riding', riding()), ('million', data_of(PULL, claim(load=dict(claim=1e6, unit='N')))))}
    report.say('form', 'only a hold that is proven to carry load holds anybody up', [n for n, k in carried.items() if k] == ['sound'], str(carried))
    report.say('form', 'NOT APPLICABLE says why', all((f.get('reason') or {}).get('type') for f in F if f['verdict'] == 'NOT APPLICABLE')); report.say('form', 'every rule answers in every movement', all({r['id'] for r in GATES[g].REGISTRY} == {f['rule'] for f in judged(n, g)} for n in CONTROLS for g in GATES))
    for bad, what in (({}, 'nothing'), (dict(format='motion-3', hz=240, samples_n=0, samples=[]), 'no samples'), ('missing.json', 'no file')): report.say('form', f'{what} is never a pass', all({f['verdict'] for f in g.check(bad, FOLDER)} == {'FAIL'} for g in GATES.values()))
    # SUP-12 owns independent full-FK calibrated-material fixtures in its separately
    # executed registered suite. Legacy point-patch fixtures cannot stand in for
    # these controls; validate exact test names, never credit their execution here.
    import ast
    external={'SUP-12': 'f6_foot_clearance'}
    def exact_external(rule, name):
        suite=external.get(rule)
        if suite is None or not name.startswith(suite+':test_'):return False
        source=Path(__file__).resolve().with_name(suite+'.py')
        return any(isinstance(node,ast.FunctionDef) and node.name==name.split(':',1)[1] for node in ast.walk(ast.parse(source.read_text())))
    mine = {(x[0], x[1]) for x in FAULTS + DOUBTS}; lost = [f"{r['id']}: {n}" for g in GATES.values() for r in g.REGISTRY for n in r['faults'] if (r['id'], n) not in mine and not exact_external(r['id'],n)] + [f"{r['id']}: control {n}" for g in GATES.values() for r in g.REGISTRY for n in r['controls'] if n not in CONTROLS and not exact_external(r['id'],n)]
    bare = [r['id'] for g in GATES.values() for r in g.REGISTRY if not r['faults'] or not r['controls'] or not(any(x[0] == r['id'] for x in FAULTS) or any(exact_external(r['id'],n) for n in r['faults']))]; report.say('form', 'every rule has a control and a fault here or in its exact registered suite', not lost and not bare, '; '.join(lost + bare))


if __name__ == '__main__':
    report = Report(sys.argv[1:]); start = time.time()
    try:
        movements(report)
        if not report.words: times(report); form(report)
    finally: shutil.rmtree(FOLDER, ignore_errors=True)
    print(f'F3 suite: {report.good} of {report.all} as they should be, {time.time() - start:.0f} s' + (f"; wrong: {', '.join(report.bad)}" if report.bad else '')); sys.exit(1 if report.bad or not report.all else 0)
