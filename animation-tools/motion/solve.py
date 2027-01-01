"""THE SOLVER: a stage (stage-1, or a plan-2 plan with a layout) becomes canonical movement (motion-3 at 240 Hz).

  python3 motion/solve.py STAGE.json key=SKELETON.json ... OUT.json          exit 0 written, 2 refused (OUT.json then holds the refusals, not movement)
  python3 motion/solve.py PLAN.json --layout LAYOUT.json key=SKELETON.json ... OUT.json

ORDER OF WORK, the same for every scene:
  1 actions (actions.py) write each body's plan: plants, height, facing, hands, eyes, and who holds whom
  2 feet: every plant is a fixed place on a finite surface; between plants the foot swings clear of the ground
  3 height and push of the ground: standing height less the crouch; in a flight the body is thrown and falls at g
  4 centre of mass: the ground pushes at the feet and the body answers (F (C - p) - h C'' = -e, e: what a hold adds). Balance that is lost
    is integrated forward and never corrected; balance that is given back by a hold makes a force on BOTH bodies, known when both masses are
  5 every sample: pelvis placed so that the centre of mass is where step 4 put it; legs and arms through character/skeleton.py reach();
    ankles flat on the ground; hands turned to what they hold; fingers closed round it; head to what it looks at
  6 the result is measured here before it is written: reach, joint limits, speed and acceleration at the native rate, feet, surfaces

USED FROM character/skeleton.py (public functions only): load, Skeleton.fk, Skeleton.reach, Skeleton.patch, Skeleton.length, Skeleton.offset,
Skeleton.parts, Skeleton.patches, turn, movements, limit, root_matrix, PARENT, JOINTS, sign_of.  Segment masses: world/anatomical_segment_model_v1.json.
Forces between a held body and the ground: world/contact_wrench.py (a feasibility check at the heaviest sample of each hold)."""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
from scipy.linalg import solve_banded
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:sys.path.insert(0,str(HERE.parent))
for _f in ('character', 'world', 'motion'):
    if str(HERE.parent / _f) not in sys.path: sys.path.insert(0, str(HERE.parent / _f))
import skeleton as SK          # noqa: E402
from world import contact_wrench as CW    # noqa: E402
import actions as A, stage as ST
import hand_transition as HT
import prop_grasp as PG
import prop_acquisition as PA
import prop_transport as PT          # noqa: E402
from motion import rectangular_props as RP
from actions import G, Refused, bump, ease, heading, left_of          # noqa: E402

VERSION = 'mot-1.12'
EXTEND = .985                 # share of a limb's length a target may lie from its root: past it the middle joint has no side      [engineering choice]
BALANCE = .03                 # m the push of the ground may be asked outside the soles with nobody holding: gates/support.py STATIC
RAMP = .12                    # s for weight to come onto a foot or leave it                                                     [engineering choice, as the checkers' controls]
HINGE = 200.                  # degrees the trunk leans forward for a body sitting one leg length lower: keeps the ankles inside their range  [measured on the fixture skeleton]
GAP = .001                    # m of air left between skin and what it holds                                                     [engineering choice]
LIMITS = dict(speed=17., accel=480., trunk_accel=150.)          # gates/temporal.py SPEED other, ACCEL other and trunk (fail levels): more than this is never written
UP = np.array([0., 1., 0.])
SEGMENTS = [('head_neck', 'neck', 'head_top'), ('trunk', 'pelvis', 'neck')] + [(kind, s + a, s + b) for s in 'LR' for kind, a, b in (('upper_arm', 'shoulder', 'elbow'), ('forearm', 'elbow', 'wrist'), ('hand', 'wrist', 'middle4'), ('thigh', 'hip', 'knee'), ('shank', 'knee', 'ankle'), ('foot', 'heel', 'toe'))]
_types = json.loads((HERE.parent / 'world' / 'anatomical_segment_model_v1.json').read_text())['types']


def _shares():
    """mass share and centre of each segment: the midpoints of the model's ranges, scaled to sum to one (as world/articulated_dynamics.py does)"""
    lo = np.array([_types[k]['mass_fraction'][0] for k, _, _ in SEGMENTS]); hi = np.array([_types[k]['mass_fraction'][1] for k, _, _ in SEGMENTS]); w = lo + (1 - lo.sum()) / (hi - lo).sum() * (hi - lo)
    return w, np.array([np.mean(_types[k]['com_fraction']) for k, _, _ in SEGMENTS])
SHARE, ALONG = _shares()
def mass_centre(P): return sum(w * (P[a] + f * (P[b] - P[a])) for w, f, (_, a, b) in zip(SHARE, ALONG, SEGMENTS))


def rot(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array(dict(x=[[1, 0, 0], [0, c, -s], [0, s, c]], y=[[c, 0, s], [0, 1, 0], [-s, 0, c]], z=[[c, -s, 0], [s, c, 0], [0, 0, 1]])[axis])
def quat_matrix(q): w, x, y, z = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
def quaternions(m):
    """(n, 3, 3) -> (n, 4) [w, x, y, z], w not negative"""
    x, y, z = m[:, 0, 0], m[:, 1, 1], m[:, 2, 2]; t = 1 + np.stack([x + y + z, x - y - z, y - x - z, z - x - y], 1); k = t.argmax(1); r = t[np.arange(len(k)), k]
    a, b, c, d, e, f = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1], m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    q = np.stack([np.stack(v, 1) for v in ((r, a, b, c), (a, r, d, e), (b, d, r, f), (c, e, f, r))])[k, np.arange(len(k))]; q /= np.linalg.norm(q, axis=1, keepdims=True); return q * np.where(q[:, :1] < 0, -1., 1.)
def rotvec(R):
    """rotation matrix -> axis x angle (radians)"""
    c = np.clip((np.trace(R) - 1) / 2, -1, 1); t = math.acos(c); v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return v * (.5 if t < 1e-9 else t / (2 * math.sin(t))) if t < math.pi - 1e-6 else v * 0 + t * UP
def from_rotvec(v):
    t = np.linalg.norm(v)
    if t < 1e-12: return np.eye(3)
    k = v / t; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
def unit(v): n = np.linalg.norm(v); return v / n if n > 1e-12 else v * 0


def clip_convex(poly, clipper):
    """the part of a flat polygon [(x, z)] inside a convex one (either winding)"""
    C = np.asarray(clipper, float); sign = 1 if sum(C[i - 1][0] * C[i][1] - C[i][0] * C[i - 1][1] for i in range(len(C))) > 0 else -1; out = [np.asarray(p, float) for p in poly]
    for i in range(len(C)):
        a, e = C[i - 1], C[i] - C[i - 1]; side = lambda p: sign * (e[0] * (p[1] - a[1]) - e[1] * (p[0] - a[0])); new = []
        for j in range(len(out)):
            p, q = out[j - 1], out[j]; sp, sq = side(p), side(q)
            if sp >= 0: new.append(p)
            if sp * sq < 0: new.append(p + (q - p) * sp / (sp - sq))
        out = new
        if not out: break
    return out
def area(poly): return abs(sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))) / 2 if len(poly) > 2 else 0.
def hull(P):
    P = sorted({(round(float(x), 9), round(float(y), 9)) for x, y in P})
    if len(P) < 3: return np.array(P)
    def half(P):
        h = []
        for p in P:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 1e-12: h.pop()
            h.append(p)
        return h[:-1]
    return np.array(half(P) + half(P[::-1]))
def outside(p, P):
    """metres from a flat point to a convex outline; negative inside"""
    H = hull(P)
    if len(H) < 2: return float(np.linalg.norm(p - H[0])) if len(H) else math.inf
    a, b = H, np.roll(H, -1, 0); ab = b - a; t = np.clip(((p - a) * ab).sum(1) / np.maximum(1e-12, (ab * ab).sum(1)), 0, 1); d = float(np.sqrt(((p - a - t[:, None] * ab)**2).sum(1)).min())
    return -d if len(H) > 2 and (ab[:, 0] * (p - a)[:, 1] - ab[:, 1] * (p - a)[:, 0] >= 0).all() else d
def kept(P, top, mid, end, bend):
    """True when the middle joint of a limb bends toward `bend`, as asked: reach() turns it another way when a joint is at its limit, and that would be a jump"""
    axis = unit(P[end] - P[top]); want = bend - axis * (axis @ bend); got = P[mid] - P[top]; got = got - axis * (axis @ got)
    return np.linalg.norm(got) < 2e-3 or np.linalg.norm(want) < 1e-9 or unit(want) @ unit(got) > math.cos(math.radians(4))
def quintic(x0, v0, a0, x1, v1, a1, T, t):
    """the smooth path with given place, speed and acceleration at both ends; t: times from 0 to T -> (len(t), dims)"""
    x0, v0, a0, x1, v1, a1 = (np.atleast_1d(np.asarray(v, float)) for v in (x0, v0, a0, x1, v1, a1)); M = np.array([[T**3, T**4, T**5], [3 * T**2, 4 * T**3, 5 * T**4], [6 * T, 12 * T**2, 20 * T**3]])
    c = np.linalg.solve(M, np.stack([x1 - x0 - v0 * T - a0 * T * T / 2, v1 - v0 - a0 * T, a1 - a0])); t = np.asarray(t, float)[:, None]
    return x0 + v0 * t + a0 * t * t / 2 + c[0] * t**3 + c[1] * t**4 + c[2] * t**5


# ---- the world ---------------------------------------------------------------------------------------------------------------------
class World:
    def __init__(self, stage):
        self.stage = stage; self.declared = [dict(d) for d in stage.get('declared') or []]; self.unknowns = []; self.bodies, self.things, self.grips, self.surfaces = {}, {}, [], {}
        objects = {o['id']: o for o in stage['objects']}
        for s in stage['surfaces']:
            o = objects[s['object']]; R = quat_matrix(o['q']); P = np.array(s['local'], float) @ R.T + np.array(o['p'], float); n = unit(sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)))
            if n[1] < .9999 or np.ptp(P[:,1]) >= 1e-6: raise Refused(None, f"surface {s['id']}: only up-facing horizontal finite surfaces are supported")
            edges=np.roll(P,-1,axis=0)-P
            if any(np.linalg.norm(a-b)<1e-8 for k,a in enumerate(P) for b in P[k+1:]) or any(np.cross(e,edges[(k+1)%len(P)])[1]<=1e-9 for k,e in enumerate(edges)) or any(np.cross(e,q-P[k])[1]<-1e-8 for k,e in enumerate(edges) for q in P): raise Refused(None,f"surface {s['id']}: polygon must be simple, strictly convex and correctly wound")
            f = s['friction']; self.surfaces[s['id']] = dict(id=s['id'], object=s['object'], material=s.get('material'), poly=P[:, [0, 2]], y=float(P[:, 1].mean()), level=abs(n[1]) > .9999 and np.ptp(P[:, 1]) < 1e-6, mu=float(f['value']) if ST.known(f) else None)
            if not ST.known(f): self.unknown(f"surfaces.{s['id']}.friction", 'friction is not stated: what the ground can give is not known')
        for n,S in enumerate(self.surfaces.values()):
            for Q in list(self.surfaces.values())[n+1:]:
                if abs(S['y']-Q['y'])<1e-6 and area(clip_convex(S['poly'],Q['poly']))>1e-8:
                    raise Refused(None,f"coplanar supports {S['id']} and {Q['id']} overlap; contact ownership is ambiguous")
        for t in stage['things']: self.things[t['id']] = Thing(self, t)

    def declare(self, field, value, reason):
        if not any(d['field'] == field for d in self.declared): self.declared.append(dict(field=field, value=value, reason=reason))
    def unknown(self, field, why):
        if not any(d['field'] == field for d in self.unknowns): self.unknowns.append(dict(field=field, why=why))
    def friction(self, sid): return self.surfaces[sid]['mu']

    def under(self, x, z, near_y, reach=.5):
        """the level surface under a point: the highest one within `reach` of the height asked"""
        best = None
        for s in self.surfaces.values():
            if s['level'] and abs(s['y'] - near_y) <= reach and outside(np.array([x, z]), s['poly']) <= 0 and (best is None or s['y'] > best['y']): best = s
        return best

    def footing(self, B, rq, s, p, yaw,required=None):
        """the surface a foot put down at p stands on: half its sole or more must lie on it (gates/support.py ON, the level a person looks from)"""
        R = SK.root_matrix(yaw); sole = [(p + R @ np.array(q, float))[[0, 2]] for q in B.M['sole']]; c = np.mean(sole, 0); best, share = None, 0.
        for S in self.surfaces.values():
            if required is not None and (S['id']!=required or abs(S['y']-p[1])>1e-8):continue
            if not S['level'] or abs(S['y'] - p[1]) > .5 * B.M['leg']: continue
            k = area(clip_convex(sole, S['poly'])) / area(sole)
            if k > share: best, share = S, k
        if best is None or share < (.999 if required is not None else .5): raise Refused(rq['id'], f"{B.id}: the {s} foot at ({c[0]:.2f}, {c[1]:.2f}) would stand {share:.0%} on a surface" + (f" ({best['id']})" if best else '') + ('; exact elevated contact needs the whole sole on the named top' if required is not None else '; past an edge there is nothing, and half the sole is the least'), actor=B.id, share=round(share, 3))
        return best['id']

    def where(self, t):
        if 'point' in t: return np.array(t['point'], float)
        if 'person' in t: return self.bodies[t['person']].centre() + UP
        return self.things[t['thing']].start


class Thing:
    """a rigid prism standing on its base. It is in a hand, lies still, or falls; nothing else is built (it does not tumble or bounce)."""
    def __init__(self, W, t):
        sh = t['shape']; self.id = t['id']; self.raw = t; m = sh['sides'] if sh['kind'] == 'prism' else 4
        self.rectangular=RP.rectangular(sh)
        if self.rectangular:
            try:RP.passive(W.stage,t);RP.faces(self.id,sh)
            except (ValueError,ArithmeticError) as e:raise Refused(None,str(e))
        if sh['kind'] == 'box':
            self.rc, self.h = math.hypot(sh['size'][0], sh['size'][2]) / 2, float(sh['size'][1])
        else: self.rc, self.h = float(sh['radius']), float(sh['height'])
        self.m = m; self.ap = None if self.rectangular else self.rc * math.cos(math.pi / m); self.mass = float(t['mass']['value']) if ST.known(t['mass']) else None; at = t['at']; self.holder0 = (at['held_by'], at['hand']) if 'held_by' in at else None
        self.start = np.array([at['p'][0], W.surfaces[at['surface']]['y'], at['p'][1]]) if 'surface' in at else None; self.p = None; self.R = None; self.fall = None; self.bands = {}
        if self.mass is None: W.unknown(f"things.{t['id']}.mass", 'mass is not stated')
        if self.start is not None:
            S=W.surfaces[at['surface']];base=[(self.start+np.array(q))[[0,2]] for sid,Q in self.surfaces() if sid.endswith('_base') for q in Q]
            if area(clip_convex(base,S['poly']))<(.99999999 if self.rectangular else .5)*area(base):raise Refused(None,f"thing {t['id']}: initial base lacks finite support" if not self.rectangular else f"thing {t['id']}: passive unequal rectangular box needs full finite base support; HOLD")

    def normal(self, j): a = 2 * math.pi * j / self.m; return np.array([math.cos(a), 0., math.sin(a)])
    def surfaces(self):
        if self.rectangular:return RP.faces(self.id,self.raw['shape'])
        out = []; a = lambda j: 2 * math.pi * (j + .5) / self.m; v = lambda j, y: [self.rc * math.cos(a(j)), y, self.rc * math.sin(a(j))]
        for j in range(self.m): out.append((f'{self.id}_side{j}', [v(j - 1, 0), v(j - 1, self.h), v(j, self.h), v(j, 0)]))
        return out + [(f'{self.id}_top', [v(j, self.h) for j in range(self.m)][::-1]), (f'{self.id}_base', [v(j, 0) for j in range(self.m)])]
    def band(self, grip, palm_w):
        """the height on the thing a hand takes: the lowest band no other hand has"""
        if grip['id'] not in self.bands:
            j = next(j for j in range(99) if j not in self.bands.values()); self.bands[grip['id']] = j
            if (j + 1) * (palm_w + .01) > self.h + 1e-9: raise Refused(grip['request'], f"thing {self.id} is {self.h:.3f} m tall: no room for hand number {j + 1} ({palm_w + .01:.3f} m each)", actor=grip['actor'])
        return (self.bands[grip['id']] + .5) * (palm_w + .01)


# ---- one person at solve time ------------------------------------------------------------------------------------------------------
def trunk(lean): return {j: dict(flex=lean / 10) for j in ('spine1', 'spine2', 'chest')} if lean else {}


class Person:
    def __init__(self, W, p, path, n, hz):
        self.path = Path(path); self.sha = hashlib.sha256(self.path.read_bytes()).hexdigest(); self.sk = sk = SK.load(self.path); self.id = p['id']; self.source_living=p.get('source_living'); self.n = n; self.W = W
        O = sk.offset; L = sk.length; s = 'L'; sole = sk.patches['Lsole']; leg = L('Lknee') + L('Lankle'); arm = L('Lelbow') + L('Lwrist')
        self.mass = float(sk.data['mass_kg']) if ST.number(sk.data.get('mass_kg')) and sk.data['mass_kg'] > 0 else None
        if self.mass is None: W.unknown(f'people.{self.id}.mass', 'the skeleton file states no mass_kg: forces on and from this body are not known')
        M = self.M = dict(leg=leg, arm=arm, hip_half=abs(float(O['Lhip'][0])), ankle_h=-float(sole['center'][1]), sole_fwd=float(sole['center'][2]), sole=[q for q in sole['points']], elbow_rest=12., t_swing=.9 * math.sqrt(leg / G),
                          standoff=.6 * L('Lhand'), crouch=.15 * leg, palm_w=float(np.ptp([q[2] for q in sk.patches['Lpalm']['points']])), mass=self.mass)
        M['pelvis_h'] = M['ankle_h'] + EXTEND * leg - float(O['Lhip'][1]); rest = {'root': dict(pos=[0, M['pelvis_h'], 0]), 'Lelbow': dict(flex=12.), 'Relbow': dict(flex=12.)}
        for s in 'LR': rest = sk.reach(rest, s + 'ankle', [float(O[s + 'hip'][0]), M['ankle_h'], 0.], bend=[0, 0, 1.])['pose']
        M['com_h'] = float(mass_centre(sk.fk(rest))[1]); M['com_fwd'] = float(mass_centre(sk.fk(rest))[2]); rows = []
        for lean in (0., 15., 30., 45., 60.):          # where the pelvis sits against the centre of mass as the body leans and sinks: measured on this skeleton, used to plan the height
            pel = np.array([0., M['pelvis_h'] - lean / HINGE * leg, 0.])
            for _ in range(60):
                pose = dict(trunk(lean), root=dict(pos=pel.tolist(), yaw=0., pitch=.7 * lean))
                for s in 'LR': pose = sk.reach(pose, s + 'ankle', [float(O[s + 'hip'][0]), M['ankle_h'], -M['sole_fwd']], bend=[0, 0, 1.])['pose']
                c = mass_centre(sk.fk(pose)); e = np.array([-c[0], 0., -c[2]])
                if np.abs(e).max() < 1e-6: break
                pel = pel + e
            rows.append((lean, pel[2], pel[1] - c[1]))
        self.cal = np.array(rows).T
        self.B = A.Body(W, self.id, M, hz, n, p['at'], p['facing'], p['surface'], W.surfaces[p['surface']]['y'], p.get('posture', 'standing')); self.shape = {}; self.fail = None;self.B.skeleton_sha256=self.sha;self.B.material_foot_envelopes=all('material_envelope_evidence' in sk.parts[s+n] for s in 'LR' for n in ('foot','toes'))
        for side in 'LR':
            st=self.B.stances[side][0]; sid=W.footing(self.B,dict(id=None),side,st['p'],st['yaw'])
            if sid!=st['surface']: raise Refused(None,f'{self.id}: initial foot {side} is not supported by the named surface',actor=self.id)
        self.J = np.zeros((n, len(SK.JOINTS), 3)); self.F = np.zeros((n, len(SK.JOINTS), 3, 3)); self.offp = None; self.head = np.zeros((n, 2)); self.reach_use = dict(L=0., R=0., leg=0.)

    def closed(self, s, palm_to_axis, ring):
        """finger movements that lay the fingers of hand s round something whose middle line runs across the palm: solved once, inside the joint limits,
        from the skeleton alone. -> ({joint: {movement: degrees}}, worst distance of a finger joint from the ring in metres)"""
        key = (s, round(palm_to_axis, 5), round(ring, 5))
        if key in self.shape: return self.shape[key]
        sk = self.sk; palm = sk.patches[s + 'palm']; a0 = np.array(palm['center']) + np.array(palm['normal']) * palm_to_axis; out, worst = {}, 0.
        for f in SK.FINGERS:
            names = [(f'{s}{f}1', 'opp'), (f'{s}{f}1', 'flex'), (f'{s}{f}2', 'flex'), (f'{s}{f}3', 'flex')] if f == 'thumb' else [(f'{s}{f}{n}', 'flex') for n in (1, 2, 3)]
            lim = [SK.limit(j, m) for j, m in names]; lo = np.array([max(r.lo, 0.) if m == 'flex' and f != 'thumb' else r.lo for r, (j, m) in zip(lim, names)], float); hi = np.array([r.hi for r in lim], float); r_f = sk.parts[f'{s}{f}2']['radius']
            def pose(x):
                p = {}
                for (j, m), v in zip(names, x): p.setdefault(j, {})[m] = float(v)
                return p
            def miss(x):
                P = sk.fk(pose(x)); w = P[s + 'wrist']; d = [np.linalg.norm(((P[f'{s}{f}{n}'] - w) - a0)[:2]) - (ring + r_f) for n in (2, 3, 4)]; return np.array(d + [1e-4 * (v - a) for v, a in zip(x, lo)])
            x0 = np.clip(np.array([35., 0., 25., 30.] if f == 'thumb' else [50., 60., 40.]), lo + 1e-6, hi - 1e-6)
            if f=='thumb':
                # A radial distance-only fit lets the thumb curl on the SAME
                # side as the fingers. Fit one actual opposing contact, with
                # no deeply penetrating joints, while preserving all limits.
                radial=-np.array(palm['normal']); tangent=np.cross([0.,0.,1.],radial); desired=1 if s=='L' else -1
                def thumb_goal(x,j):
                    P=sk.fk(pose(x));w=P[s+'wrist'];Q=np.array([P[s+'thumb'+str(k)]-w-a0 for k in (2,3,4)])
                    gap=np.linalg.norm(Q[:,:2],axis=1)-ring-r_f
                    ang=desired*np.degrees(np.arctan2(Q@tangent,Q@radial))
                    return np.r_[gap[j], np.minimum(0.,gap+.004)*3, max(0.,30-ang[j])*.003, np.where(ang<0,np.maximum(0.,.016-gap)*np.minimum(1.,-ang/10),0.), 1e-5*(x-x0)]
                trials=[]
                for j in range(3):
                    for initial in (x0,np.array([0.,-15.,0.,-15.]),np.array([60.,-15.,0.,-15.])):
                        trial=least_squares(lambda x:thumb_goal(x,j),np.clip(initial,lo+1e-6,hi-1e-6),bounds=(lo,hi),xtol=1e-10,ftol=1e-10)
                        trials.append((float(np.linalg.norm(trial.fun)),trial.x))
                x=min(trials,key=lambda q:q[0])[1]
            else:
                x=least_squares(miss,x0,bounds=(lo,hi),xtol=1e-12,ftol=1e-12).x
            out.update(pose(np.round(x,6))); worst=max(worst,float(np.abs(miss(x)[:3]).max()))
        self.shape[key] = (out, worst); return self.shape[key]


class Solver:
    def __init__(self, stage, skeletons):
        bad = ST.problems(stage, A.VERBS)
        if bad: raise Refused(None, 'the stage cannot be solved: ' + '; '.join(bad[:6]) + (f' and {len(bad) - 6} more' if len(bad) > 6 else ''), problems=bad)
        self.angular_contract=None
        if 'native_loaded_turn' in stage:
            from motion import native_loaded_turn as NLT
            try:self.angular_contract=NLT.rederive(stage['native_loaded_turn'],skeletons,stage=stage)
            except (ValueError,TypeError,KeyError,ArithmeticError) as e:raise Refused(None,'exact source loaded turn author refused: '+str(e))
        self.stage = stage; self.clock = ST.clock(stage); self.n = n = self.clock.samples_n; self.hz = hz = float(self.clock.hz); self.W = W = World(stage); self.refused = []; self.people = {}
        for p in stage['people']:
            if p['skeleton'] not in skeletons: raise Refused(None, f"{p['id']}: skeleton {p['skeleton']!r} was not given to the solver", actor=p['id'])
            try: self.people[p['id']] = Person(W, p, skeletons[p['skeleton']], n, hz)
            except (OSError, ValueError, KeyError) as x: raise Refused(None, f"{p['id']}: the skeleton file cannot be used: {x}", actor=p['id'])
            W.bodies[p['id']] = self.people[p['id']].B
        self.t = np.arange(n) / hz

    # ---- 1 actions
    def plan(self):
        W = self.W; R = sorted(self.stage['requests'], key=lambda r: (r['i'][0], r['id'])); done = set()
        for t in W.things.values():
            if t.holder0:
                B = W.bodies[t.holder0[0]]; s = t.holder0[1]; g = dict(a=0, b=0, c=None, d=None, target=dict(thing=t.id), away0=0., away=np.zeros(self.n), request=None, side=s, grip=None, choice=None, moves=[dict(a=0, b=0, pose='carry', to=None, request=None)], rel=True)
                grip = dict(id=f'grip_start_{t.id}', actor=B.id, side=s, target=dict(thing=t.id), thing=t.id, person=None, approach=None, hold=[0, None], release=None, request=None, goal=g, load=None); g['grip'] = grip; B.arm[s]['goals'].append(g); B.grips.append(grip); W.grips.append(grip); B.close[s][:] = 1.
                W.declare(f'things.{t.id}.held_how', 'carry', 'the stage does not say how the thing is held at the start; the carrying place in front of the body is used')
        for r in R:
            if r['id'] in done: continue
            B = W.bodies[r['actor']]; r = dict(r, params=r.get('params') or {})
            try:
                if 'grounded_target_turn' in r['params'] and self.people[r['actor']].sha!=r['params']['grounded_target_turn'].get('rig_sha256'):
                    raise Refused(r['id'],'stale/foreign exact target turn rig',actor=B.id)
                if r.get('phases'): A.phases(r)
                if 'locomotion_chain' in r['params']:
                    from motion import locomotion_chain as LC
                    try:rows=LC.author(B,W,self.stage,r['params'][LC.PARAM]);done.update(q['id'] for q in rows)
                    except (ValueError,TypeError,KeyError,StopIteration,ArithmeticError) as exc:raise Refused(r['id'],'actual continuous gait refused: '+str(exc),actor=B.id)
                elif r['verb'] in ('walk', 'run'):
                    stop = next((q for q in R if q['verb'] == 'stop' and q['actor'] == r['actor'] and abs(q['i'][0] - r['i'][1]) <= 1), None); A.walk(B, W, r, stop)
                    if stop:
                        if stop.get('phases'): A.phases(stop)
                        done.add(stop['id'])
                elif r['verb']=='idle':
                    # Idle intent is recorded here. The breathing/weight
                    # profile is solved once over the whole safe span, rather
                    # than restarting a weak sway at every request/cut.
                    B.state(r,'waits',r.get('target') and 'target')
                else: A.VERBS[r['verb']](B, W, r)
            except Refused as x: self.refused.append(x.record)
        for P in self.people.values():
            self.fill(P.B)
            try:self.relaxed_motion(P,R)
            except Refused as x:self.refused.append(x.record)

    def fill(self, B):
        """nobody is ever without a purpose: time no request covers is waiting, with breath; and whoever has free eyes looks at what happens near them"""
        busy = np.zeros(self.n, bool); looking = np.zeros(self.n, bool)
        for s in B.states: busy[s['i'][0]:s['i'][1] + 1] = True
        for g in B.gaze: looking[g['a']:g['d'] + 1] = True
        edges = np.flatnonzero(np.diff(np.concatenate([[0], (~busy).astype(int), [0]])))
        for a, b in zip(edges[::2], edges[1::2] - 1):
            B.states.append(dict(i=[int(a), int(b)], action='idle', request=None, purpose='waits', attention=None)); self.W.declare(f'people.{B.id}.unplanned_interval.{int(a)}-{int(b)}','idle','no authored action covers these samples; diagnostic hold only, actor-state review required')
            # Unplanned time is not independent evidence of consciousness.
        B.states.sort(key=lambda s: (s['i'][0], s['i'][1]))

    def relaxed_motion(self,P,requests):
        """Small standing weight/breathing proxy, before dynamics and IK.
        Authored idle/look permits diagnostic motion; compatible gaps may
        continue that same pose but do not establish its source truth.
        No pose/joint-length modification, no active load or ground switch."""
        B=P.B;hz=self.hz;n=self.n;W=self.W
        from motion import moving_respiration as MR
        calibrated=MR.model(self.stage,P.id)
        if calibrated is not None:
            MR.rig(calibrated,P.path.read_bytes())
            if any(P.id in (g.get('actor'),g.get('person')) for g in W.grips) or np.any(abs(B.lean)>1e-8) or np.any(abs(B.crouch)>1e-8) or B.flights or B.loose_from is not None:
                raise Refused(None,'calibrated walking respiration conflicts with another posture/contact channel',actor=P.id)
            # Apply the independently source-authored bounded geometric
            # motion before the existing articulated COM/dynamics/IK solve.
            # It is not a source-inferred default or measured human tissue.
            P.moving_respiration_track=MR.lean_track(self.stage,calibrated)
            return
        blocked=np.zeros(n,bool);authored=np.zeros(n,bool);freeze=np.zeros(n,bool)
        for r in requests:
            if r['actor']!=P.id:continue
            a,b=r['i'];v=r['verb'];params=r.get('params') or {}
            phys=params.get('physiology')
            if phys is not None:
                if v not in ('idle','look') or not isinstance(phys,dict) or set(phys)!={'mode','source','reason'} or phys['mode']!='freeze' or any(not isinstance(phys[k],str) or not phys[k].strip() for k in ('source','reason')):
                    raise Refused(r['id'],'unsupported physiology directive: explicit freeze requires exact source and reason on idle/look',actor=P.id)
                freeze[a:b+1]=True;W.unknown(f"people.{P.id}.physiology.{a}-{b}",'explicit authored freeze; consciousness/condition and physical support need independent state proof')
            if v in ('idle','look'):authored[a:b+1]=True
            elif v=='narrator_recount':
                # Approved source-speech state has no kinematic action.
                # It neither invents an idle request nor overrides actual
                # body/contact constraints. Source-living safe gaps retain
                # their independent diagnostic respiration proxy.
                pass
            else:blocked[a:b+1]=True
        # Any incoming or outgoing grip/approach can put a moving target or
        # attached load in this body. Do not perturb that unsolved interaction.
        for g in W.grips:
            if P.id not in (g.get('actor'),g.get('person')):continue
            a=g.get('approach');lo=a if type(a) is int else g['hold'][0]
            if isinstance(a,(list,tuple)):lo=a[0]
            hi=g['hold'][1] if g['hold'][1] is not None else n-1
            blocked[max(0,lo-round(.5*hz)):min(n,hi+round(.5*hz)+1)]=True
        for side in 'LR':
            grounded=np.zeros(n,bool)
            for st in B.stances[side]:
                if st['mode']=='plant' and st.get('path') is None:grounded[st['a']:st['b']+1]=True
            blocked |= ~grounded
            for g in B.arm[side]['goals']:blocked[g['a']:min(n,(g['d'] if g['d'] is not None else n-1)+1)]=True
        for a,b in B.flights:blocked[a:b+1]=True
        if B.loose_from is not None:blocked[B.loose_from:]=True
        for sp in B.spans:blocked[sp['a']:sp['b']+1]=True
        # A stance transition or existing crouch/lean change is not a resting
        # interval, even if no source action currently labels it.
        for track in (B.crouch,B.lean,B.yaw):
            shifts=np.flatnonzero(abs(np.diff(track))>1e-8)
            blocked[shifts]=True;blocked[shifts+1]=True
        blocked |= freeze
        # Exact source-derived continuity eligibility is separate from the
        # actual physics and independent performance/condition approval. Raw
        # legacy fixtures lacking this source contract retain their prior rule.
        living=np.zeros(n,bool)
        if P.source_living is not None:
            for row in P.source_living['spans']:
                lo,hi=row['i'];living[lo:hi+1]=True
            blocked |= ~living
            authored |= living
        spans=np.flatnonzero(np.diff(np.r_[0,(~blocked).astype(int),0]))
        # Relative to actual torso length, not a frame threshold. Standing
        # relaxation is only a few millimetres of vertical COM excursion.
        torso=sum(P.sk.length(j) for j in ('spine1','spine2','chest'))
        if not np.isfinite(torso) or torso<=0:
            W.unknown(f'people.{P.id}.breathing','missing usable torso dimensions');return
        tag=hashlib.sha256((P.id+':'+P.sha).encode()).digest()
        phase=2*math.pi*int.from_bytes(tag[:2],'big')/65536
        period=3.0+.55*tag[2]/255
        amplitude=min(.012,.05*torso,P.M['leg']*(.016+.002*tag[3]/255))
        used=[]
        for a,b in zip(spans[::2],spans[1::2]-1):
            if not np.any(authored[a:b+1]) or (b-a)/hz<.7:continue
            k=np.arange(a,b+1);t=k/hz
            # Quintic onset/offset, exact zero position/velocity/acceleration
            # at interior excluded boundaries. Global native seconds, no cut resets.
            r=min(.75,(b-a)/(2*hz))
            # Scene boundaries are not starts/stops of respiration; only
            # actual interior excluded intervals need eased activation.
            env=(1. if a==0 else ease((k-a)/(r*hz)))*(1. if b==n-1 else ease((b-k)/(r*hz)))
            cycle=.5+.5*np.sin(2*math.pi*t/period+phase)
            B.crouch[k]+=amplitude*env*cycle
            used.append([int(a),int(b)])
        if used:
            W.declare(f'people.{P.id}.idle_weight_breathing',dict(spans=used,torso_m=float(torso),crouch_amplitude_m=float(amplitude),period_s=period,phase_rad=phase),
                      'source-plan living continuity or authored idle/look within unobstructed stationary interval: diagnostic rig-scaled relaxed knee/torso and COM proxy; no measured respiratory tissue, consciousness or acting approval')
            if P.source_living is not None:
                W.declare(f'people.{P.id}.living_continuity_basis',P.source_living,
                          'exact source-plan/ledger continuity proof mapped to diagnostic motion; independent actor condition, attention, physical and visual review still owed')
        elif np.any(authored):
            W.unknown(f'people.{P.id}.idle_weight_breathing','no unencumbered stationary authored interval long enough; breathing/condition remains review')

    # ---- 2 feet
    def feet(self, P):
        B = P.B; n, hz = self.n, self.hz; M = P.M; P.ankle, P.fyaw, P.w, P.sup = {}, {}, {}, {}; P.fpitch={};P.rollmask={};P.roll_exact={};P.roll_toes={}; r0=max(2,round((.4*math.sqrt(M['leg']/G) if B.flights else RAMP)*hz))
        for s in 'LR':
            pos = np.zeros((n, 3)); yaw = np.zeros(n); w = np.zeros(n); pitch=np.zeros(n);rolling=np.zeros(n,bool);roll_exact=np.zeros(n,bool);toe_pts=None;roll_weight=None; S = B.stances[s]
            for i, st in enumerate(S):
                k = np.arange(st['a'], st['b'] + 1); pos[k] = st['p'] if st.get('path') is None else st['path'][:len(k)]; yaw[k] = st['yaw']; r = max(1, min(r0, (st['b'] - st['a']) // 2))
                w[k] = (ease((k - st['a']) / r) if st['a'] > 0 and not (i and S[i - 1]['b'] + 1 == st['a']) else 1.) * (ease((st['b'] - k) / r) if st['b'] < n - 1 and not (i + 1 < len(S) and S[i + 1]['a'] == st['b'] + 1) else 1.)
                if st.get('heel_roll'):
                    from motion.foot_roll import pivot_transform
                    if toe_pts is None:
                        toe_pts=np.zeros((n,4,3));roll_weight=np.zeros(n)
                    h=st['heel_roll'];a0,b0=h['start_i'],h['end_i']
                    if not(st['a']<=a0<b0==st['b'] and P.sk.patches[s+'ball'].get('bearing_calibration_evidence') and all(P.sk.parts[s+v].get('material_envelope_evidence') for v in ('foot','toes'))):raise Refused(None,'heel-off requires exact posterior ball and rolling material calibration',actor=B.id)
                    rr=np.arange(a0,b0+1);u=ease((rr-a0)/(h.get('raise_end_i',b0)-a0));flat=st['p']+UP*M['ankle_h'];R0=SK.root_matrix(st['yaw'])
                    toe=np.asarray(P.sk.patches[s+'toe']['points'])
                    for z,t in zip(rr,u):
                        theta=float(h['pitch_deg']*t);q,R,ball=pivot_transform(P.sk,s,st['yaw'],flat,theta)
                        pos[z]=q-UP*M['ankle_h'];pitch[z]=theta;toe_pts[z]=ball+toe@R0.T
                    rolling[rr[1:]]=True;roll_exact[rr]=True;roll_weight[rr]=u
                    if h.get('bearing_exact'):roll_weight[rr[1:]]=1.
                if i + 1 < len(S) and S[i + 1]['a'] > st['b'] + 1:
                    nx = S[i + 1]; k = np.arange(st['b'] + 1, nx['a']); q = (k - st['b']) / (nx['a'] - st['b']); p0 = pos[st['b']]; p1 = nx['p'] if nx.get('path') is None else nx['path'][0]; e = ease(q)[:, None]
                    lift = (.12 if nx.get('run_swing') else .07) * M['leg'] + .5 * abs(p1[1] - p0[1])
                    if nx.get('path') is not None:
                        dt=1/hz;T=(nx['a']-st['b'])*dt;v1=(nx['path'][1]-nx['path'][0])*hz
                        acc=(nx['path'][2]-2*nx['path'][1]+nx['path'][0])*hz**2 if len(nx['path'])>2 else np.zeros(3)
                        pos[k]=quintic(p0,np.zeros(3),np.zeros(3),p1,v1,acc,T,q*T)
                    else: pos[k]=p0+(p1-p0)*e
                    profile=16*q*q*(1-q)**2
                    if nx.get('grounded_turn_swing') is not None:
                        # Explicit independently authored bounded diagnostic
                        # turn swing; C2 at both material contact boundaries.
                        clear=nx['grounded_turn_swing']
                        if type(clear) not in (int,float) or not math.isfinite(clear) or not .005<=clear<=.1*M['leg']:raise Refused(None,'unproved grounded turn material swing clearance',actor=B.id)
                        lift=clear;profile=A.bump(q)
                    if nx.get('run_swing'):
                        # Ease acceleration off both contact boundaries without
                        # discarding the high-clearance mid-flight trajectory.
                        eps=.035; profile*=q*(1-q)/((q+eps)*(1-q+eps))*((.5+eps)/.5)**2
                    pos[k] += UP*lift*profile[:,None]
                    if nx.get('jump_swing'):
                        # Vertical, same-place foot path; bounded smooth knee
                        # flexion. Actual COM ballistic and support are judged
                        # independently after physical FK.
                        T=(nx['a']-st['b'])/hz;peak=G*T*T/8+.025*M['leg'];pos[k]=p0+UP*peak*profile[:,None]
                    if nx.get('elevated_swing'):
                        # Lift clear before traversing the independently
                        # calibrated solid edge; then lower at the target.
                        # Separable C2 quintics prevent teleport or abrupt
                        # lift/landing acceleration at the phase boundaries.
                        a=.24;b=.76;u=ease((q-a)/(b-a));h=max(p0[1],p1[1])+.08*M['leg']
                        pos[k]=p0+(p1-p0)*u[:,None]
                        pos[k,1]=p0[1]+(h-p0[1])*ease(q/a)+(p1[1]-h)*ease((q-b)/(1-b))
                    if st.get('heel_roll'):pitch[k]=st['heel_roll']['pitch_deg']*(1-ease(q))
                    yaw[k] = st['yaw'] + A.wrap(nx['yaw'] - st['yaw']) * e[:, 0]          # no hovering

                elif i + 1 == len(S) and st['b'] < n - 1: pos[st['b'] + 1:] = pos[st['b']]; yaw[st['b'] + 1:] = st['yaw']
            P.ankle[s] = pos + UP * M['ankle_h']; P.fyaw[s] = yaw; P.w[s] = w; P.sup[s] = pos + np.stack([np.sin(np.radians(yaw)), 0 * yaw, np.cos(np.radians(yaw))], 1) * M['sole_fwd']
            P.fpitch[s]=pitch;P.rollmask[s]=rolling;P.roll_exact[s]=roll_exact;P.roll_toes[s]=toe_pts
            if toe_pts is not None:
                P.sup[s][rolling]=P.sup[s][rolling]*(1-roll_weight[rolling,None])+toe_pts[rolling].mean(axis=1)*roll_weight[rolling,None]
        W = P.w['L'] + P.w['R']; P.cop = (P.w['L'][:, None] * P.sup['L'] + P.w['R'][:, None] * P.sup['R']) / np.maximum(W, 1e-9)[:, None]
        air = W < 1e-9; allowed = np.zeros(n, bool)
        for a, b in B.flights: allowed[a:b + 1] = True
        if B.loose_from is not None: allowed[B.loose_from:] = True
        for k in np.flatnonzero(air): P.cop[k] = P.cop[k - 1]
        if (air & ~allowed).any(): k = int(np.flatnonzero(air & ~allowed)[0]); raise Refused(self.request_at(B, k), f'{B.id}: both feet are off the ground at sample {k} and no flight or fall is asked', actor=B.id, sample=k)
        P.air = air

    # ---- 3 height
    def height(self, P):
        B = P.B; n, hz = self.n, self.hz; M = P.M; base_y=P.cop[:,1].copy()
        for tr in B.elevated_steps:
            a,b=tr['a'],tr['b'];k=np.arange(a,b+1);lo,hi=(tr['lift'],tr['land']) if tr.get('sequence') else (a,b)
            # Descent stays high through clearance, then transfers its height
            # into the lower stance during verified landing and load transfer.
            # Never reuse an ascending rise backwards before lower contact.
            if tr.get('descent'):lo=tr['lift']+(tr['land']-tr['lift'])//2;hi=b
            base_y[k]=(tr['old_y']+tr.get('other_y',tr['old_y']))*.5+(tr['new_y']-tr['old_y'])*.5*ease((k-lo)/(hi-lo))
        Y = base_y + M['com_h'] - B.crouch; S = round(.67 * math.sqrt(M['leg'] / G) * hz); dt = 1 / hz; F = sorted(B.flights); ends = []; baseline=Y.copy()
        for i, (a, b) in enumerate(F):
            T = (b - a) * dt; v0 = (Y[b] - Y[a] + G * T * T / 2) / T; t = np.arange(b - a + 1) * dt; ya = Y[a]; ends.append((a, b, v0, v0 - G * T, ya, Y[b])); Y[a:b + 1] = ya + v0 * t - G * t * t / 2
        def bridge(start,end,v0,v1,y0,y1,push0,push1):
            """Integrate a continuous, nonnegative ground reaction to meet exact
            adjacent ballistic height/velocity boundaries. Coefficients are
            solved from impulse and displacement, never clipped after solving."""
            T=(end-start)*dt
            if T<=0:raise Refused(self.request_at(B,start),'no ground interval between ballistic contacts',actor=B.id,sample=start)
            # Endpoint boundary force uses narrow, nonnegative polynomials.
            # Two nonnegative interior beta-pulse bases provide independently
            # tunable impulse and moment (centre .2 and .8).
            poly=np.polynomial.Polynomial
            unit=poly([0.,1.]);comp=poly([1.,-1.])
            base=push0*comp**7+push1*unit**7
            pulse=[unit*comp**7,unit**7*comp]
            integ=lambda p:float(p.integ()(1.))
            moment=lambda p:integ(p*comp)
            dv=(v1-v0)/T+G-integ(base)
            dy=(y1-y0-v0*T)/T**2+G/2-moment(base)
            weights=np.linalg.solve([[integ(p) for p in pulse],[moment(p) for p in pulse]],[dv,dy])
            if np.min(weights)<-1e-8:
                raise Refused(self.request_at(B,start),'adjacent flight boundaries require tensile ground reaction; the gait interval is infeasible',actor=B.id,sample=start)
            force=base+sum((w*p for w,p in zip(weights,pulse)),poly([0.]))
            roots=force.deriv().roots()
            critical=[0.,1.]+[float(x.real) for x in roots if abs(x.imag)<1e-10 and 0<x.real<1]
            if max(force(np.array(critical)))>3.5*G:
                raise Refused(self.request_at(B,start),'flight transition asks more than 3.5 body weights of peak reaction',actor=B.id,sample=start)
            c=(force-poly([G])).coef
            u=np.arange(end-start+1,dtype=float)/(end-start)
            double=np.r_[0.,0.,[q/((i+1)*(i+2)) for i,q in enumerate(c)]]
            Y[start:end+1]=y0+v0*T*u+T*T*np.polynomial.polynomial.polyval(u,double)
        def base_boundary(k):
            if 0<k<n-1:
                v=(baseline[k+1]-baseline[k-1])/(2*dt)
                push=G+(baseline[k+1]-2*baseline[k]+baseline[k-1])/(dt*dt)
            else:v=0.;push=G
            if push<0 or not math.isfinite(push):raise Refused(self.request_at(B,k),'baseline height requires tensile ground force',actor=B.id,sample=k)
            return v,push
        for i,(a,b,v0,v1,ya,yb) in enumerate(ends):
            prev=ends[i-1] if i else None
            S0=getattr(B,'jump_transition',{}).get((a,b),S)
            wa=prev[1] if prev and a-prev[1]<=2*S else max(0,a-S0)
            bv,bp=(prev[3],0.) if prev and wa==prev[1] else base_boundary(wa)
            bridge(wa,a,bv,v0,float(Y[wa]),ya,bp,0.)
            if i+1==len(ends) or ends[i+1][0]-b>2*S:
                wb=min(n-1,b+S0)
                bv,bp=base_boundary(wb)
                bridge(b,wb,v1,bv,yb,float(Y[wb]),0.,bp)
        acc = np.zeros(n); acc[1:-1] = (Y[2:] - 2 * Y[1:-1] + Y[:-2]) * hz * hz; push = G + acc
        for a, b in F: push[a:b + 1] = 0.
        if F and push.max()>3.5*G+1e-3:raise Refused(self.request_at(B,int(push.argmax())),'native ground reaction exceeds bounded 3.5 body weights',actor=B.id,sample=int(push.argmax()))
        if push.min() < -.5: k = int(push.argmin()); raise Refused(self.request_at(B, k), f'{B.id}: at sample {k} the ground would have to pull the body down ({push[k]:.1f} m/s2): the height changes too fast', actor=B.id, sample=k)
        push = np.maximum(push, 0.) * B.push; drop = np.cumsum(np.cumsum((B.push - 1) * np.maximum(G + acc, 0.)) * dt) * dt          # with less push than weight the body falls
        P.Y = Y + drop; P.push = push; P.hgt = np.maximum(.2, P.Y - P.cop[:, 1])

    # ---- 4 centre of mass
    def com(self, P):
        B = P.B; n, hz = self.n, self.hz; dt = 1 / hz; C = np.zeros((n, 2))
        def terms(): return P.cop[:, [0, 2]], P.push, P.hgt, B.ext[:, [0, 2]] + P.pulled
        p, F, h, e = terms()
        def still(k): return p[k] - e[k] / max(F[k], 1e-6)
        def bvp(a, b, ca, cb):
            if b <= a: C[a] = ca; return
            m = b - a + 1; k = h[a:b + 1] * hz * hz; ab = np.zeros((3, m)); ab[1] = F[a:b + 1] + 2 * k; ab[0, 1:] = -k[:-1]; ab[2, :-1] = -k[1:]; rhs = F[a:b + 1, None] * p[a:b + 1] - e[a:b + 1]
            ab[1, 0] = ab[1, -1] = 1; ab[0, 1] = ab[2, -2] = 0; rhs[0], rhs[-1] = ca, cb; C[a:b + 1] = solve_banded((1, 1), ab, rhs)
        def state(k): return C[k].copy(), (C[k] - C[k - 1]) * hz if k else np.zeros(2), (C[k] - 2 * C[k - 1] + C[k - 2]) * hz * hz if k > 1 else np.zeros(2)
        def ode(a, b):
            c, v, _ = state(a); m = 8
            for k in range(a, b):
                for j in range(m):
                    u = j / m; acc = ((F[k] + (F[k + 1] - F[k]) * u) * (c - p[k] - (p[k + 1] - p[k]) * u) + e[k] + (e[k + 1] - e[k]) * u) / (h[k] + (h[k + 1] - h[k]) * u); v = v + acc * dt / m; c = c + v * dt / m
                C[k + 1] = c
        def path(a, b, c1, v1):
            c0, v0, a0 = state(a); t = np.arange(b - a + 1) * dt; C[a:b + 1] = quintic(c0, v0, a0, c1, v1, 0 * c0, t[-1], t)
        def catch(a, cap):
            """the two steps that catch a body going over: the first lands where, with the second beside it, the body comes to rest over them (found by trying: the end is linear in the place)"""
            nonlocal p, F, h, e
            M = P.M; b = cap['b']; yaw = cap['yaw']; rq = dict(id=cap['request'], verb='recover'); off = {s: left_of(yaw) * M['hip_half'] * (1 if s == 'L' else -1) - heading(yaw) * M['sole_fwd'] for s in 'LR'}
            c0, v0, _ = state(a); tau = math.sqrt(h[a] / max(F[a], 1e-6)); x = c0 + v0 * tau
            if 'first' not in cap:
                go = x - still(a); side = float(go @ left_of(yaw)[[0, 2]]); fwd = heading(yaw)[[0, 2]] * np.sign(go @ heading(yaw)[[0, 2]] or 1.)
                cap['first'] = ('L' if side > 0 else 'R') if abs(side) > .02 else min('LR', key=lambda s: float(B.ground(s)[[0, 2]] @ fwd)); f = cap['first']; o = 'LR'[f == 'L']; y = B.ground(f)[1]
                cap['st'] = {f: B.step(rq, f, a + 2, cap['mid'], np.array([x[0], y, x[1]]) + off[f], yaw), o: B.step(rq, o, cap['mid'] + 2, b - 2, np.array([x[0], y, x[1]]) + off[o], yaw)}
            def miss(x):
                nonlocal p, F, h, e
                for s, st in cap['st'].items(): st['p'] = np.array([x[0], st['p'][1], x[1]]) + off[s]
                self.feet(P); self.height(P); p, F, h, e = terms(); ode(a, b); c, v, _ = state(b); return c + v * math.sqrt(h[b] / max(F[b], 1e-6)) - still(b)
            for _ in range(2):
                r0 = miss(x); J = np.stack([(miss(x + d) - r0) / .05 for d in (np.array([.05, 0.]), np.array([0., .05]))], 1); x = x - np.linalg.solve(J, r0)
            miss(x)
            for s, st in cap['st'].items(): st['surface'] = self.W.footing(B, rq, s, st['p'], yaw)
        spans = sorted(B.spans, key=lambda s: s['a']); cur = 0; C[0] = still(0); P.held = np.zeros(n, bool)
        for i, sp in enumerate(spans):
            a = max(sp['a'], cur); nxt = spans[i + 1]['a'] if i + 1 < len(spans) else n - 1
            if sp['kind'] == 'capture': continue
            if a > cur: bvp(cur, a, C[cur], still(a))
            if sp['kind'] == 'lost':
                cap = spans[i + 1] if i + 1 < len(spans) and spans[i + 1]['kind'] == 'capture' else None
                if cap is not None: ode(a, cap['a']); catch(cap['a'], cap); cur = cap['b']; continue
                if nxt == n - 1 and B.loose_from is None: raise Refused(sp['request'], f'{B.id}: balance is lost at sample {a} and nobody gives it back (no recover, support or pull follows); a fall to the ground is not built', actor=B.id, sample=a)
                ode(a, nxt); cur = nxt
            elif sp['kind'] == 'lean':
                way = sp['way'][[0, 2]]; soles = self.soles(P, sp['b']); far = max((q - p[sp['b']]) @ way for q in soles) + .02; path(a, sp['b'], p[sp['b']] + way * far, way * sp['speed']); cur = sp['b']
            elif sp['kind'] == 'caught':
                c0, v0, _ = state(a); T = (sp['b'] - a) * dt; path(a, sp['b'], c0 + v0 * T / 2, 0 * v0); C[sp['b']:nxt + 1] = C[sp['b']]; P.held[a:nxt + 1] = True; cur = nxt
            elif sp['kind'] == 'regain': path(a, sp['b'], still(sp['b']), np.zeros(2)); P.held[a:sp['b'] + 1] = True; cur = sp['b']
        if cur < n - 1:
            if B.loose_from is not None and cur < B.loose_from: bvp(cur, B.loose_from, C[cur], still(B.loose_from)); cur = B.loose_from
            if B.loose_from is not None: ode(cur, n - 1)
            else: bvp(cur, n - 1, C[cur], still(n - 1))
        if hasattr(B,'locomotion_chain'):
            from motion import locomotion_chain as LC
            try:C=LC.terminal_candidate(self,P,C,F,h,e,hull)
            except (ValueError,TypeError,KeyError,ArithmeticError) as exc:raise Refused(None,'actual source terminal COM candidate refused: '+str(exc),actor=B.id)
        acc = np.zeros((n, 2)); acc[1:-1] = (C[2:] - 2 * C[1:-1] + C[:-2]) * hz * hz; P.C = np.stack([C[:, 0], P.Y, C[:, 1]], 1)
        P.lack = F[:, None] * p - (F[:, None] * C - h[:, None] * acc) - e          # what the feet cannot give: m2/s2, times mass over the height of a hold = the force of that hold
        P.lack[[0, -1]] = 0; P.lack[P.air | (F < .05 * G)] = 0

    def lower(self, P):
        """how much lower the body must sit so that both legs reach their feet without straightening out: from the feet and the path of the body alone"""
        M = P.M; n = self.n; need = np.zeros(n); yaw = np.radians(P.B.yaw); far = .98 * M['leg']; lean = P.B.lean + HINGE * P.B.crouch / M['leg']
        top = P.Y + np.interp(lean, P.cal[0], P.cal[2]) + P.sk.offset['Lhip'][1]; mid = P.C[:, [0, 2]] + np.interp(lean, P.cal[0], P.cal[1])[:, None] * np.stack([np.sin(yaw), np.cos(yaw)], 1)
        for s, g in (('L', 1), ('R', -1)):
            hip = mid + g * M['hip_half'] * np.stack([np.cos(yaw), -np.sin(yaw)], 1); d = np.linalg.norm(P.ankle[s][:, [0, 2]] - hip, axis=1)
            if P.B.loose_from is not None: d[P.B.loose_from:] = 0
            if (d > far).any(): k = int(d.argmax()); raise Refused(self.request_at(P.B, k), f'{P.id}: at sample {k} the {s} foot is {d[k]:.2f} m from under the hip; the leg is {M["leg"]:.2f} m', actor=P.id, sample=k)
            need = np.maximum(need, top - (P.ankle[s][:, 1] + np.sqrt(np.maximum(0, far**2 - d**2))))
        if P.B.loose_from is not None: need[P.B.loose_from:] = 0
        if need.max() < 1e-4: return None
        w=max(3,round((.67*math.sqrt(M['leg']/G) if P.B.flights else .2)*self.hz)); pad = np.pad(need, w, mode='edge'); peak = np.array([pad[k:k + 2 * w + 1].max() for k in range(n)]); ker = 16 * np.linspace(0, 1, 2 * w + 3)[1:-1]**2 * (1 - np.linspace(0, 1, 2 * w + 3)[1:-1])**2
        return np.convolve(np.pad(peak, w, mode='edge'), ker / ker.sum(), mode='valid')

    def settle(self, P):
        self.com(P)
        for _ in range(3):
            more = self.lower(P)
            if more is None: break
            P.B.crouch = P.B.crouch + more; self.height(P); self.com(P)
        self.balance(P)

    def soles(self, P, k):
        out = []
        for s in 'LR':
            if P.w[s][k] > 0:
                if P.rollmask[s][k]:out+=list(P.roll_toes[s][k][:,[0,2]])
                else:R = SK.root_matrix(P.fyaw[s][k]);out += [(P.ankle[s][k] + R @ np.array(q, float))[[0, 2]] for q in P.M['sole']]
        return np.array(out)

    def balance(self, P):
        """a body that nobody holds can only ask of the ground what its soles can give"""
        B = P.B; holds = np.zeros(self.n, bool)
        for g in B.holds_me:
            if g.get('carries'): holds[g['hold'][0]:(g['hold'][1] if g['hold'][1] is not None else self.n - 1) + 1] = True
        free = np.zeros(self.n, bool)
        for sp in B.spans:
            if sp['kind'] in ('lean', 'lost'): free[sp['a']:sp['b'] + 1] = True          # going over, on purpose or not: nothing is being kept
        need = np.linalg.norm(P.lack, axis=1) / np.maximum(P.push, 1e-6); worst = (0., 0)
        for k in np.flatnonzero((need > 1e-4) & ~holds & ~free):
            d = outside(P.cop[k, [0, 2]] - P.lack[k] / P.push[k], self.soles(P, k))
            if d > worst[0]: worst = (d, int(k))
        if worst[0] > BALANCE: raise Refused(self.request_at(B, worst[1]), f'{B.id}: at sample {worst[1]} the ground would have to push {worst[0] * 100:.1f} cm outside the soles and nobody holds the body ({BALANCE * 100:g} cm is the most): it cannot keep or find its balance this way', actor=B.id, sample=worst[1], asked=worst[0], limit=BALANCE)
        if (P.held & ~holds).any(): k = int(np.flatnonzero(P.held & ~holds)[0]); raise Refused(self.request_at(B, k), f'{B.id}: is held up at sample {k} by no grip that is closed', actor=B.id, sample=k)
        P.holds = holds

    def request_at(self, B, k):
        r = [s for s in B.states if s['i'][0] <= k <= s['i'][1] and s['request']]; return r[-1]['request'] if r else None

    # ---- 5 every sample
    def frames(self, P, k):
        return {j: P.J[k, i] for i, j in enumerate(SK.JOINTS)}, {j: P.F[k, i] for i, j in enumerate(SK.JOINTS)}

    def finger_clearance(self,P,s,radius,alpha,padding,away):
        # Solve the union of forbidden radial intervals for actual phalanx
        # endpoints and midpoints in the desired hand frame. Before/after the
        # permitted transition the padding is positive: no incidental touch.
        key=(s,radius,alpha,padding)
        cache=getattr(P,'clearance_cache',None)
        if cache is None:P.clearance_cache=cache={}
        intervals=cache.get(key)
        if intervals is None:
            sk=P.sk;palm=sk.patches[s+'palm'];normal=np.array(palm['normal']);radial=-normal
            pose=HT.blend(s,P.hand[s],alpha)
            J=sk.fk(pose);w=J[s+'wrist'];a0=np.array(palm['center'])+normal*(radius+GAP);intervals=[]
            for f in SK.FINGERS:
                pts=np.array([J[s+f+str(k)]-w-a0 for k in (1,2,3,4)])
                for k,(first,last) in enumerate(zip(pts,pts[1:]),1):
                    rr=sk.parts[s+f+str(k)]['radius'];clear=radius+rr+padding
                    for q in (last,(first+last)/2):
                        t=float(q@radial);perp=float(np.linalg.norm(q[:2]-t*radial[:2]))
                        if perp>=clear:continue
                        delta=math.sqrt(max(0.,clear**2-perp**2));lo,hi=-t-delta,-t+delta
                        if hi>0:intervals.append((lo,hi))
            intervals.sort();cache[key]=intervals
        for lo,hi in intervals:
            if lo<away<hi:away=hi+1e-7
        return away

    def goal_point(self,P,g,pose,Pj):
        q=np.array(g['target']['point'],float)
        if g.get('point_space')=='shoulder':return Pj[g['side']+'shoulder']+SK.root_matrix(pose['root']['yaw'])@q
        return q

    def hand_target(self, P, g, k, pose, Pj, Mj):
        """(wrist place, hand axes) that goal g asks at sample k, or a reason why not"""
        sk = P.sk; s = g['side']; sg = SK.sign_of(s); palm = sk.patches[s + 'palm']; c_p = np.array(palm['center']); n_p = np.array(palm['normal']); t = g['target']; away = float(g['away'][k]); W = self.W
        if g.get('grip') and g['grip'].get('supported_contact'):
            grip=g['grip'];T=W.things[grip['thing']];Rf,d=grip['fix']
            # The source-bound prop stays on the support. The wrist follows
            # the exact fitted transform, not a palm-center proxy.
            tr=grip.get('transport_trace') or {};objR=tr['R'][k] if 'R' in tr else np.eye(3)
            Mh=objR@Rf.T;alpha=float(P.B.close[s][k]);off=PA.distance(grip['clearance'],alpha)
            location=tr['pos'][k] if 'pos' in tr else T.start
            return location-Mh@d+objR@T.normal(grip['supported_contact']['face'])*off,Mh
        if g.get('rel'):
            Ry = SK.root_matrix(pose['root']['yaw']); sh = Pj[s + 'shoulder']; M = P.M
            def place(mv):
                if mv['pose'] == 'frozen': return mv['p'], mv['R']
                if mv['pose'] == 'carry': return np.array([0, -sk.length(s + 'elbow'), .9 * sk.length(s + 'wrist')]), rot('x', -90.)
                d = unit((W.bodies[mv['to']].centre() - P.B.centre()) * [1, 0, 1]); far = .78 * M['arm']; R0 = SK.root_matrix(pose['root']['yaw'] if 'yaw0' not in mv else mv['yaw0']).T @ SK.root_matrix(A.bearing(d))
                return R0 @ np.array([0, -.3 * M['arm'], far]) , R0 @ rot('x', -90.)
            mv = g['moves']; p, R = place(mv[0])
            for m in mv[1:]:
                if k < m['a']: break
                u = float(ease((k - m['a']) / max(1, m['b'] - m['a']))); p1, R1 = place(m); p = p + (p1 - p) * u; R = R @ from_rotvec(rotvec(R.T @ R1) * u)
            Mh = Ry @ R; return sh + Ry @ p - Mh @ (n_p * away), Mh
        if 'point' in t:
            q=self.goal_point(P,g,pose,Pj);u=unit(q-Pj[s+'shoulder']); return q - u * abs(c_p[1]), None
        if 'person' in t:
            O = self.people[t['person']]; Po, Mo = self.frames(O, k); pt = O.sk.patch(t['patch'], Po, Mo); part = O.sk.parts[t['part']]; axis = Mo[part['frame']] @ unit(np.array(part['b']) - np.array(part['a'])); r = pt['normal']; zs = [unit(axis - r * (axis @ r)), -unit(axis - r * (axis @ r))]
            # Closing and opening fingers must clear the material surface
            # along their entire path. A shape-dependent envelope is built
            # from actual joint segments, not a timed wrist coincidence.
            if g.get('grip') and s in P.hand:
                alpha=float(P.B.close[s][k]);a,b=g['grip']['hold'];outside=max(a-k,k-b if b is not None else 0,0)/self.hz
                # Conservative skin-clearance margin before/after contact;
                # approach/separation becomes allowed only over the bounded
                # final transition, not via a false earlier hold declaration.
                padding=-.009+.012*float(ease((outside-.035)/.055))
                away=self.finger_clearance(P,s,part['radius'],alpha,padding,away)
            spot = pt['center'] + r * (GAP + away)
        else:
            T = W.things[t['thing']]; grip = g['grip'] or next(x for x in W.grips if x['goal'] is g) if g['grip'] else None
            if g['choice'] is None: g['choice'] = dict(face=int(np.argmax([(T.R @ T.normal(j)) @ unit((Pj[s + 'shoulder'] - T.p) * [1, 0, 1]) for j in range(T.m)])))
            nf = T.R @ T.normal(g['choice']['face']); level = T.band(g['grip'] or dict(id='reach_' + str(g['request']), request=g['request'], actor=P.id), P.M['palm_w']); zs = [T.R @ UP]; r = nf; spot = T.p + nf * (T.ap + GAP + away) + T.R @ UP * level
        opts = []
        for z in zs:
            x = sg * r; y = np.cross(z, x); Mh = np.stack([x, y, z], 1); opts.append((spot - Mh @ c_p, Mh))          # the palm looks at what it holds: its normal is -sign x own x axis
        if len(opts) == 1 or (g['choice'] or {}).get('z') is not None: return opts[(g['choice'] or {}).get('z') or 0]
        candidates=[self.arm_ik(P,s,pose,*o) for o in opts]
        feasible=[(float(cost),j) for j,(sol,cost) in enumerate(candidates) if sol is not None]
        if not feasible:
            raise Refused(g['request'] if 'request' in g else None,f"{P.id}: neither anatomically legal palm orientation can reach the named patch; "+'; '.join(str(cost) for sol,cost in candidates),actor=P.id,sample=k)
        g['choice']=dict(z=min(feasible)[1])
        return opts[g['choice']['z']]

    def arm_ik(self, P, s, pose, wrist, Mh,transient=False):
        """-> ({joint: movements} or None, cost or the reason). The elbow keeps its side: reach() is given the same body-fixed bend every time."""
        sk = P.sk; base = dict(pose); base[s + 'elbow'] = dict(flex=0.); base.pop(s + 'wrist', None); Pj, Mb = sk.fk(base, frames=True); bend = Mb['chest'] @ np.array([.5 * SK.sign_of(s), -.6, -.7]); far = float(np.linalg.norm(wrist - Pj[s + 'shoulder'])); most = (.999 if transient else EXTEND) * P.M['arm']
        if far > most: return None, f"the {s} wrist is asked {far:.3f} m from the shoulder; the arm reaches {most:.3f} m (bones do not stretch)"
        r = sk.reach(base, s + 'wrist', wrist, bend=bend)          # the elbow points out, down and back from the chest, always: its side does not change
        if not r['ok']: return None, r['why']
        if not kept(sk.fk(r['pose']), s + 'shoulder', s + 'elbow', s + 'wrist', bend): return None, 'the elbow cannot stay on its side there: a shoulder is at its limit'
        out = {s + 'shoulder': dict(r['pose'][s + 'shoulder']), s + 'elbow': dict(r['pose'][s + 'elbow']), s + 'wrist': {}}; P.reach_use[s] = max(P.reach_use[s], far / P.M['arm'])
        if Mh is not None:
            _, Mj = sk.fk(r['pose'], frames=True); R = Mj[s + 'elbow'].T @ Mh; a = math.degrees(math.atan2(-R[2, 0], R[0, 0])); pron, _ = SK.movements(s + 'elbow', rot('y', a)); out[s + 'elbow']['pron'] = pron['pron']; ang, off = SK.movements(s + 'wrist', rot('y', a).T @ R); out[s + 'wrist'] = ang
            for j, m, v in ((s + 'elbow', 'pron', pron['pron']), (s + 'wrist', 'flex', ang['flex']), (s + 'wrist', 'dev', ang['dev'])):
                L = SK.limit(j, m)
                if not L.lo-1e-6<=v<=L.hi+1e-6:
                    if transient:out[j][m]=float(np.clip(v,L.lo,L.hi))
                    else:return None,f'{j} {m} would be {v:.0f} degrees to turn the palm to it; possible {L.lo:g} to {L.hi:g}'
        return out, sum(abs(v) for a in out.values() for v in a.values())

    def supported_approach(self,P,g,k,pose,w,wrist,Mh):
        """Clear the exact finite support on real hand FK. Retain the
        ordinary direct arm interpolation when physically clear; otherwise
        choose a bounded C2 raised wrist path before touching material.
        The actual full native F3 still checks every resulting joint."""
        grip=g['grip'];s=g['side'];sk=P.sk;phase='withdraw' if grip['hold'][1] is not None and k>grip['hold'][1] else 'approach'
        sid=grip.get('transport_record',{}).get('destination_surface',grip['supported_contact']['surface']) if phase=='withdraw' else grip['supported_contact']['surface']
        surface=self.W.surfaces[sid]
        direct,why=self.arm_ik(P,s,pose,wrist,Mh)
        if direct is None:return None,why,0.
        def blend(sol,weight):
            q=dict(pose)
            for j,ang in sol.items():
                a=pose.get(j,{});q[j]={m:a.get(m,0.)+weight*(ang.get(m,0.)-a.get(m,0.)) for m in set(a)|set(ang)}
            return q
        names=[s+'wrist',s+'hand']+[s+f+str(n) for f in SK.FINGERS for n in (1,2,3,4)]
        outward=self.W.things[grip['thing']].normal(grip['supported_contact']['face']);outward=grip['transport_trace']['R'][k]@outward if 'R' in grip.get('transport_trace',{}) else outward
        def waypoint(h,d):
            return self.arm_ik(P,s,pose,wrist+UP*h+outward*d,Mh)
        def joint_path(u,mid):
            if u<=.5:return mid,float(ease(2*u))
            v=float(ease(2*u-1));out={}
            for j in set(mid)|set(direct):
                x,y=mid.get(j,{}),direct.get(j,{})
                out[j]={m:x.get(m,0.)+(y.get(m,0.)-x.get(m,0.))*v for m in set(x)|set(y)}
            return out,1.
        # The ordinary goal weight is already a quintic time easing.
        # Applying another ease to each half of a clearance waypoint
        # compressed release into a very short effective acceleration
        # window. Supported approach and withdrawal each need a single
        # C2 path in actual elapsed native time, preserving source ticks.
        span=(g['d']-g['c']) if phase=='withdraw' and g['c'] is not None else g['b']-g['a']
        begin=g['c'] if phase=='withdraw' else g['a']
        def smooth_waypoint(u,mid):
            e=float(ease(u));b=float(bump(u));out={}
            for j in set(mid)|set(direct):
                z=pose.get(j,{});x=mid.get(j,{});y=direct.get(j,{})
                out[j]={m:z.get(m,0.)+e*(y.get(m,0.)-z.get(m,0.))+b*(x.get(m,0.)-.5*(z.get(m,0.)+y.get(m,0.))) for m in set(z)|set(x)|set(y)}
            return out,1.
        def bounded_path(path):
            # Independently inspect a candidate at *every* declared native
            # phase tick, with stationary boundary extension. This is
            # a local FK feasibility bound, not the full moving body proof.
            # The actual native solve and F3 still evaluate all samples.
            if not isinstance(span,int) or span<2 or not isinstance(begin,int):return False
            points=[]
            for index,u in enumerate(np.linspace(0.,1.,span+1)):
                sol,weight=path(float(u));q=blend(sol,weight)
                for j in sol:
                    for m,v in q[j].items():
                        L=SK.limit(j,m)
                        if not L.hard_lo-1e-6<=v<=L.hard_hi+1e-6:return False
                J=sk.fk(q)
                tick=begin+(span-index if phase=='withdraw' else index)
                delta=P.C[tick]-mass_centre(J)
                # Account for the actual target COM rather than trusting
                # a stationary root from the first sample. Check both
                # local and translated points with a planning clearance;
                # the native IK/F3 still verify the exact solved pose.
                for shift in (np.zeros(3),delta):
                    if any((J[j]+shift)[1]<surface['y']+.004 and outside((J[j]+shift)[[0,2]],surface['poly'])<.004 for j in names):return False
                points.append([J[j] for j in [s+'shoulder',s+'elbow',*names]])
            trace=np.asarray(points);trace=np.concatenate((trace[:1],trace,trace[-1:]),axis=0)
            return bool(np.linalg.norm(np.diff(trace,axis=0),axis=2).max()*self.hz<=LIMITS['speed'] and np.linalg.norm(np.diff(trace,n=2,axis=0),axis=2).max()*self.hz**2<=LIMITS['accel'])
        modes=g.setdefault('supported_approach_modes',{})
        if phase not in modes:
            if bounded_path(lambda u:(direct,float(ease(u)))):modes[phase]=dict(kind='direct')
            else:
                extent=sk.length(s+'hand')+sum(sk.length(s+'middle'+str(n)) for n in (2,3,4))
                for h in (.25*extent,.4*extent,.55*extent,.7*extent,extent):
                    for d in (0.,.15*extent,.3*extent,.6*extent):
                        mid,_=waypoint(h,d)
                        if mid is not None and bounded_path(lambda u:smooth_waypoint(u,mid)):
                            modes[phase]=dict(kind='continuous_waypoint',height_m=h,away_m=d);break
                    if phase in modes:break
                if phase not in modes:
                    for h in (.25*extent,.4*extent,.55*extent,.7*extent,extent):
                        for d in (0.,.15*extent,.3*extent,.6*extent):
                            mid,_=waypoint(h,d)
                            if mid is not None and bounded_path(lambda u:joint_path(u,mid)):
                                modes[phase]=dict(kind='native_time_waypoint',height_m=h,away_m=d);break
                        if phase in modes:break
                if phase not in modes:return None,'no smooth supported '+phase+' fits exact native source window, contact clearance and joint acceleration limits',0.
        mode=modes[phase]
        if mode['kind']=='direct':return direct,'',w
        mid,why=waypoint(mode['height_m'],mode['away_m'])
        if mid is None:return None,why,0.
        if mode['kind'] not in ('continuous_waypoint','native_time_waypoint'):return None,'unknown supported hand path mode',0.
        u=float(np.clip(((g['d']-k) if phase=='withdraw' else (k-g['a']))/span,0.,1.))
        out,weight=(smooth_waypoint if mode['kind']=='continuous_waypoint' else joint_path)(u,mid)
        return out,'',weight

    def pose(self, P, k, p):
        B, sk, M = P.B, P.sk, P.M; yaw = float(B.yaw[k]); lean = float(B.lean[k]) + HINGE * float(B.crouch[k]) / M['leg']; pose = dict(trunk(lean), root=dict(pos=[float(v) for v in p], yaw=yaw, pitch=.7 * lean))          # sitting lower, the hips go back and the trunk forward
        # Separate calibrated respiration from actual gait/crouch lean.
        # This small explicit torso flex runs inside every FK/COM/IK pose,
        # not a post-render body offset or a source-inferred default.
        if hasattr(P,'moving_respiration_track'):
            for j in ('spine1','spine2','chest'):
                pose[j]=dict(flex=lean/10+float(P.moving_respiration_track[k])/3)
        for s in 'LR':
            pose[s + 'shoulder'] = dict(flex=float(B.arm[s]['flex'][k])); pose[s + 'elbow'] = dict(flex=float(B.arm[s]['elbow'][k])); c = float(B.close[s][k])
            if c > 1e-9: pose.update(HT.blend(s,P.hand[s],c))
        for point in B.hand_points:
            a,b=point['i']
            if a<=k<=b:
                from motion import hand_point as HP
                pose.update(HP.pose_at(point['metric'],point['phases'],k,M['elbow_rest']))
        for wave in B.hand_waves:
            a,b=wave['i']
            if a<=k<=b:
                from motion import hand_wave as HW
                pose.update(HW.pose_at(wave['metric'],wave['phases'],k,M['elbow_rest']))
        loose = float(ease((k - B.loose_from) / (.45 * self.hz))) if B.loose_from is not None and k > B.loose_from else 0.
        for s in 'LR':
            at = P.ankle[s][k]
            if loose: hip = sk.fk(pose)[s + 'hip']; at = at * (1 - loose) + (hip + SK.root_matrix(yaw) @ np.array([0, -.93 * M['leg'], .08 * M['leg']])) * loose
            hip = np.array(p) + SK.root_matrix(yaw) @ sk.offset[s + 'hip']; far = float(np.linalg.norm(at - hip)); P.reach_use['leg'] = max(P.reach_use['leg'], far / M['leg'])
            r = sk.reach(pose, s + 'ankle', at, bend=heading(P.fyaw[s][k]))
            if not r['ok']: return None, f"{s} leg: {r['why']}"
            if not loose and not kept(sk.fk(r['pose']), s + 'hip', s + 'knee', s + 'ankle', heading(P.fyaw[s][k])): return None, f'{s} leg: the knee cannot keep pointing where the foot points (the foot is turned {A.wrap(P.fyaw[s][k] - yaw):.0f} degrees from the body; a hip is at its limit)'
            pose = r['pose']
            if P.roll_exact[s][k]:
                from motion.vertical_pose import fixed_leg
                try:pose=fixed_leg(sk,pose,s,at,SK.root_matrix(P.fyaw[s][k],P.fpitch[s][k]))
                except ValueError as exc:return None,'rolling toe anchor IK refused: '+str(exc)
                if not kept(sk.fk(pose),s+'hip',s+'knee',s+'ankle',heading(P.fyaw[s][k])):return None,'rolling toe knee orientation differs from foot'
        Pj, Mj = sk.fk(pose, frames=True)
        for s in 'LR':
            ang, off = SK.movements(s + 'ankle', Mj[s + 'knee'].T @ SK.root_matrix(P.fyaw[s][k],P.fpitch[s][k])); stance=B.stance(s,k)
            if stance is None and not loose:
                last=max((st['b'] for st in B.stances[s] if st['b']<k),default=0); nxt=min((st['a'] for st in B.stances[s] if st['a']>k),default=self.n-1)
                u=(k-last)/max(1,nxt-last); band=3.*float(ease(min(u,1-u)/.12) if B.flights else bump(u))
                def upper(v,L):
                    if band<1e-8:return min(v,L)
                    if v<=L-band:return v
                    if v>=L+band:return L
                    t=(v-L+band)/(2*band);return L-band+band*((2*t-2*t**3+t**4) if B.flights else (2*t-t*t))
                # A swing ankle may flex; choose closest flat pose inside its
                # actual rotational limits (smoothly saturating at the limit).
                # Foot position and bone lengths do not change. Landing stays flat.
                ang={m:-upper(-upper(v,SK.limit(s+'ankle',m).hard_hi),-SK.limit(s+'ankle',m).hard_lo) for m,v in ang.items()}; off=0.
            pose[s + 'ankle'] = ang
            if P.fpitch[s][k]:pose[s+'ball']=dict(flex=float(P.fpitch[s][k]))
            for m, v in ang.items():
                L = SK.limit(s + 'ankle', m)
                if not L.hard_lo - 1e-6 <= v <= L.hard_hi + 1e-6 and not loose: return None, f'{s} ankle {m} would be {v:.0f} degrees to keep the sole flat; possible {L.lo:g} to {L.hi:g}'
            if off > 2. and not loose: return None, f'{s} foot cannot point where it is planted: {off:.0f} degrees about an axis the ankle does not have'
        for s in 'LR':
            for g in B.arm[s]['goals']:
                if k < g['a'] or g['d'] is not None and k > g['d']: continue
                # An explicitly pre-existing hold is already in its solved
                # closed arm/wrist pose at the inclusive initial tick; it
                # has no acquisition ramp. Ordinary reach still starts open.
                grip=g.get('grip')
                preexisting=(g['a']==g['b']==0 and grip is not None and grip['approach'] is None and grip['hold'][0]==0 and g.get('rel'))
                w = float((1. if preexisting else ease((k - g['a']) / max(1, g['b'] - g['a']))) * (1 - (ease((k - g['c']) / max(1, g['d'] - g['c'])) if g['c'] is not None else 0)))
                if w <= 0: continue
                if g.get('frozen') is not None and not g.get('rel'): wrist, Mh = g['frozen']
                else: wrist, Mh = self.hand_target(P, g, k, pose, Pj, Mj)
                # A person grip approach/withdrawal is a wrist-space
                # clearance path, not interpolation of two unrelated joint
                # poses (which can cut through the held actor).
                person='person' in g['target']
                path_weight=w
                if person and w<1.-1e-8 and Mh is not None:
                    free_w=Pj[s+'wrist'];free_R=Mj[s+'wrist'];pc=np.array(sk.patches[s+'palm']['center'])
                    O=self.people[g['target']['person']];Po,Mo=self.frames(O,k);part=O.sk.parts[g['target']['part']];Rf=Mo[part['frame']]
                    base=Po[part['frame']]+Rf@np.array(part['a']);axis=unit(Rf@(np.array(part['b'])-np.array(part['a'])))
                    p0=free_w+free_R@pc;p1=wrist+Mh@pc;d0=p0-base;d1=p1-base
                    z0,z1=float(d0@axis),float(d1@axis);v0=d0-z0*axis;v1=d1-z1*axis
                    rad0,rad1=np.linalg.norm(v0),np.linalg.norm(v1)
                    if min(rad0,rad1)<1e-9:
                        return None,'grip approach has an ambiguous material-axis route'
                    u0,u1=unit(v0),unit(v1);theta=math.atan2(float(axis@np.cross(u0,u1)),float(u0@u1))
                    if abs(abs(theta)-math.pi)<1e-6:
                        return None,'grip route crosses the limb axis with ambiguous side'
                    route=from_rotvec(axis*theta*w)@u0
                    radius=(1-w)*rad0+w*rad1+.04*M['arm']*float(bump(w))
                    palm=base+axis*((1-w)*z0+w*z1)+route*radius
                    # Keep the palm outside the material cylinder during
                    # approach, then align fingers to its named patch.
                    wanted=free_R@from_rotvec(rotvec(free_R.T@Mh)*w)
                    wrist=palm-wanted@pc
                    sol,why=self.arm_ik(P,s,pose,wrist,wanted,transient=True)

                    path_weight=float(ease(w/.15))
                elif grip and (grip.get('transport',{}).get('route') or grip.get('transport',{}).get('angular_legs')) and w<1.-1e-8:
                    sol,why,path_weight=self.supported_approach(P,g,k,pose,w,wrist,Mh)
                else:sol,why=self.arm_ik(P,s,pose,wrist,Mh)
                if 'point' in g['target'] and sol is not None and not g.get('rel'):          # the middle of the palm, not the wrist, goes to a point
                    q = dict(pose); q.update(sol); Pq, Mq = sk.fk(q, frames=True); palm = sk.patch(s + 'palm', Pq, Mq)['center']; sol, why = self.arm_ik(P, s, pose, wrist+self.goal_point(P,g,pose,Pj)-palm, Mh)
                if sol is None: return None, f"{s} hand ({g['request']}): {why}"
                for j, ang in sol.items():
                    free = pose.get(j, {}); pose[j] = {m: free.get(m, 0.) + path_weight * (ang.get(m, 0.) - free.get(m, 0.)) for m in set(free) | set(ang)}
        Pj, Mj = sk.fk(pose, frames=True); turn_, flex = self.gaze(P, k, Pj, Mj)
        if turn_ is None: return None, flex
        if abs(turn_) > 1e-9 or abs(flex) > 1e-9: pose['neck'] = dict(turn=turn_ / 2, flex=flex / 2); pose['head'] = dict(turn=turn_ / 2, flex=flex / 2); Pj, Mj = sk.fk(pose, frames=True)
        P.head[k] = turn_, flex
        return (pose, Pj, Mj), ''

    def gaze(self, P, k, Pj, Mj):
        """(turn, flex) of neck and head together, in degrees, toward whatever the eyes are on, each look eased in and out"""
        out = np.zeros(2);active=[]
        for g in P.B.gaze:
            if not g['a'] <= k <= g['d']: continue
            w = float(ease((k - g['a']) / max(1, g['b'] - g['a'])) * (1 - ease((k - g['c']) / max(1, g['d'] - g['c'])))); t = g['target']
            if 'person' in t: O = self.people[t['person']]; q = O.J[max(0, k - 1), SK.JOINTS.index('head')] if k else O.B.centre() + UP * (O.M['pelvis_h'] + .5)
            elif 'thing' in t: T = self.W.things[t['thing']]; q = (T.p if T.p is not None else T.start) + UP * T.h / 2
            elif 'point' in t: q = np.array(t['point'], float)
            else: continue
            v = Mj['chest'].T @ (q - Pj['head']); turn_ = -math.degrees(math.atan2(v[0], v[2])); flex = math.degrees(math.atan2(-v[1], math.hypot(v[0], v[2]))); Lt, Lf = SK.limit('neck', 'turn'), SK.limit('neck', 'flex')
            if not (Lt.lo <= turn_ <= Lt.hi and Lf.lo <= flex <= Lf.hi):
                if g.get('soft'): continue          # a glance nobody asked for is simply not made
                return None, f"look ({g['request']}): the target is {turn_:.0f} degrees round and {flex:.0f} down from the chest; the neck turns {Lt.lo:g} to {Lt.hi:g} and bends {Lf.lo:g} to {Lf.hi:g}: the body must turn first"
            if w>1e-9:
                key=('person',t['person']) if 'person' in t else ('thing',t['thing']) if 'thing' in t else ('point',tuple(t['point']))
                active.append((key,w,np.array([turn_,flex])))
        # Same-target looks may overlap; use the strongest envelope, not an
        # additive double turn. Conflicting simultaneous target directions HOLD.
        if active:
            if any(x[0]!=active[0][0] for x in active):return None,'simultaneous distinct gaze targets need an authored transition'
            t,w,v=max(active,key=lambda x:x[1]);out=w*v
        try:out[1]+=A.PERF.pitch_at(P.B.head_gestures,k)
        except ValueError as exc:return None,str(exc)
        Lt,Lf=SK.limit('neck','turn'),SK.limit('neck','flex')
        if not (Lt.lo<=out[0]<=Lt.hi and Lf.lo<=out[1]<=Lf.hi):return None,'combined gaze and nod exceeds conservative neck articulation limits'
        return float(out[0]), float(out[1])

    def thing_at(self, T, k):
        """where a thing is at sample k: in the hand that took it first and still holds it, else still, else falling"""
        W = self.W; act = [g for g in W.grips if g['thing'] == T.id and g['hold'][0] <= k and (g['hold'][1] is None or k <= g['hold'][1])]; owner = min(act, key=lambda g: g['hold'][0]) if act else None
        # A source-authorized stationary grip never attaches its object's
        # motion to the wrist or drops it after release.
        if any(g['thing']==T.id and g.get('supported_contact') for g in W.grips):
            g=next(g for g in W.grips if g['thing']==T.id and g.get('supported_contact'))
            T.p=g['transport_trace']['pos'][k].copy() if 'transport_trace' in g else T.start.copy();T.R=g['transport_trace']['R'][k].copy() if 'R' in g.get('transport_trace',{}) else np.eye(3);T.fall=None;T.owner=owner['actor'] if owner else None
            T.path[k]=T.p;T.rots[k]=T.R;return
        if owner is not None:
            P = self.people[owner['actor']]; s = owner['side']; fix = owner.get('fix')
            if fix is None:
                if T.p is None or k == 0:          # the hold the stage starts with: side 0 of the thing on the palm, upright in the hand
                    sg = SK.sign_of(s); nf = T.normal(0); At = np.stack([nf, UP, np.cross(nf, UP)], 1); Bh = np.array([[sg, 0, 0], [0, 0, 1.], [0, -sg, 0]]).T; Rf = Bh @ At.T; c_p = np.array(P.sk.patches[s + 'palm']['center'])
                    owner['goal']['choice'] = dict(face=0); fix = (Rf, c_p - Rf @ (nf * (T.ap + GAP) + UP * T.band(owner, P.M['palm_w'])))
                else: w = SK.JOINTS.index(s + 'wrist'); Mw, pw = P.F[k - 1, w], P.J[k - 1, w]; fix = (Mw.T @ T.R, Mw.T @ (T.p - pw))          # taken over as it is held
                owner['fix'] = fix
            w = SK.JOINTS.index(s + 'wrist'); T.R = P.F[k, w] @ fix[0]; T.p = P.J[k, w] + P.F[k, w] @ fix[1]; T.fall = None; T.owner = owner['actor']
        elif T.p is None: T.p = T.start.copy(); T.R = np.eye(3); T.owner = None
        elif T.owner is not None or T.fall is not None:
            if T.fall is None: raise Refused(None,f'{T.id}: release into unsupported rigid-body drop; swept object geometry, impact response and landing contact are not solved',sample=k)
            f = T.fall
            if f['landed'] is None:
                t = (k - f['k']) / self.hz; p = f['p'] + f['v'] * t - UP * G * t * t / 2; S = self.W.under(p[0], p[2], p[1], reach=1e9)
                if S is not None and p[1] <= S['y'] and f['p'][1] >= S['y']: p[1] = S['y']; f['landed'] = p; T.events.append(dict(kind='lands', i=k, on=S['id'], speed=round(float(abs(f['v'][1] - G * t)), 3)))
                T.p = p
            else: T.p = f['landed']
        T.path[k] = T.p; T.rots[k] = T.R

    def order(self, k):
        """who must be solved before whom at this sample: a hand that goes to a body or to a thing in someone's hand waits for them"""
        need = {i: set() for i in self.people}
        for i, P in self.people.items():
            for s in 'LR':
                for g in P.B.arm[s]['goals']:
                    if g.get('rel') or g.get('frozen') is not None or k < g['a'] or g['d'] is not None and k > g['d']: continue
                    t = g['target']
                    if 'person' in t: need[i].add(t['person'])
                    elif 'thing' in t:
                        o = [x for x in self.W.grips if x['thing'] == t['thing'] and x['hold'][0] <= k and (x['hold'][1] is None or k <= x['hold'][1]) and x['actor'] != i]
                        if o: need[i].add(min(o, key=lambda x: x['hold'][0])['actor'])
        out = []
        while len(out) < len(need):
            ready = sorted(i for i in need if i not in out and need[i] <= set(out))
            if not ready: raise Refused(None, f'at sample {k} the hands wait for each other in a circle: {sorted(need)}', sample=k)
            out += ready
        return out

    def hands_over(self, k):
        """bookkeeping at sample k: whoever now holds a thing alone keeps their hand where it is, in their own body's axes, and the thing goes with it"""
        for g in self.W.grips:
            goal = g['goal']; P = self.people[g['actor']]; s = g['side']
            if g['thing'] and not g.get('supported_contact') and not goal.get('rel') and k > g['hold'][0]:
                T = self.W.things[g['thing']]; act = [x for x in self.W.grips if x['thing'] == T.id and x['hold'][0] <= k and (x['hold'][1] is None or k <= x['hold'][1])]
                alone = act and min(act, key=lambda x: x['hold'][0]) is g; done = g['hold'][1] is not None and k > g['hold'][1]
                if alone or done:
                    w = SK.JOINTS.index(s + 'wrist'); sh = SK.JOINTS.index(s + 'shoulder'); Ry = SK.root_matrix(float(P.B.yaw[k - 1])); n_p = np.array(P.sk.patches[s + 'palm']['normal'])
                    Mh = P.F[k - 1, w]; goal['rel'] = True; goal['moves'] = [dict(a=0, b=0, pose='frozen', p=Ry.T @ (P.J[k - 1, w] + Mh @ (n_p * float(goal['away'][k - 1])) - P.J[k - 1, sh]), R=Ry.T @ Mh)] + [m for m in goal.get('moves', []) if m['a'] >= k - 1]
        for g in self.W.grips:          # a carry or an offer asked while the hand was still on its way starts from where the hand then is
            if g['goal'].get('rel'):
                for m in g['goal']['moves']:
                    if m['pose'] == 'offer' and 'yaw0' not in m and k >= m['a']: m['yaw0'] = float(self.people[g['actor']].B.yaw[m['a']])

    def run(self):
        self.plan()
        if self.refused: return None
        W = self.W; n = self.n; P_ = self.people
        try:
            for P in P_.values(): self.feet(P); self.height(P); P.pulled = np.zeros((n, 2)); P.hand = {}
            order = self.hold_order()
            for i in order:
                P = P_[i]; self.settle(P)
                for g in P.B.holds_me:          # what my balance lacks, the one who holds me gives; the same force pulls on them
                    if not g.get('carries'): continue
                    H = P_[g['actor']]; a, b = g['hold'][0], g['hold'][1] if g['hold'][1] is not None else n - 1; g['lack'] = P.lack.copy()
                    if P.mass is not None and H.mass is not None: H.pulled[a:b + 1] -= P.lack[a:b + 1] * P.mass / H.mass
                    else: W.unknown(f"contacts.{g['id']}.load", f'a mass is not known ({i if P.mass is None else H.id}): the force of this hold, and what it does to {H.id}, is left out')
            for P in P_.values():
                for s in 'LR':
                    g = next((g for g in P.B.grips if g['side'] == s), None); P.hand[s] = {}
                    for g in [g for g in P.B.grips if g['side'] == s]:
                        if g['thing']:
                            T = W.things[g['thing']]; sh, miss = P.closed(s, T.ap + GAP, T.rc + 2 * GAP)
                            if g['approach'] is None and g['hold'][0]==0:
                                sg=SK.sign_of(s);nf=T.normal(0);At=np.stack([nf,UP,np.cross(nf,UP)],1)
                                Bh=np.array([[sg,0,0],[0,0,1.],[0,-sg,0]]).T;Rf=Bh@At.T
                                cp=np.asarray(P.sk.patches[s+'palm']['center'])
                                p0=cp-Rf@(nf*(T.ap+GAP)+UP*T.band(g,P.M['palm_w']))
                                try:
                                    sh,g['fix'],g['material_fit']=PG.fit_initial(P.sk,s,T.surfaces(),Rf,p0,sh,f'{T.id}_side0')
                                except ValueError as exc:raise Refused(g['request'],str(exc),actor=P.id,sample=0)
                                g['goal']['choice']=dict(face=0)
                                # Actual finite face center gaps, not the old
                                # circular seed residual, for fitted props.
                                miss=max((abs(v) for v in g['material_fit'].get('center_gap_m',{}).values()),default=miss)
                            elif g.get('supported_contact'):
                                mc=g['supported_contact'];face=mc['face'];nf=T.normal(face);sg=SK.sign_of(s)
                                At=np.stack([nf,UP,np.cross(nf,UP)],1);Bh=np.array([[sg,0,0],[0,0,1.],[0,-sg,0]]).T;Rf=Bh@At.T
                                cp=np.asarray(P.sk.patches[s+'palm']['center'])
                                # A supported prop can be grasped above its
                                # base; use central finite grip band, not the
                                # lowest carrying band near the support plane.
                                low=T.band(g,P.M['palm_w']);errors=[];seed=sh
                                # Search finite axial grip bands, requiring
                                # all closing/opening material hand geometry
                                # above base (a conservative support clearance).
                                for f in (1.,.75,.5,.25,0.):
                                    level=low+(T.h/2-low)*f
                                    p0=cp-Rf@(nf*(T.ap+GAP)+UP*level)
                                    try:
                                        trial,fix,meta=PG.fit_initial(P.sk,s,T.surfaces(),Rf,p0,seed,f'{T.id}_side{face}')
                                        S=W.surfaces[mc['surface']];poly=S['poly']-T.start[[0,2]]
                                        support_poly=np.column_stack([poly[:,0],np.zeros(len(poly)),poly[:,1]])
                                        curve=PA.clearance_curve(P.sk,s,T.surfaces(),*fix,trial,support_polygon=support_poly)
                                        sh,g['fix'],g['material_fit'],g['clearance']=trial,fix,meta,curve
                                        break
                                    except ValueError as exc:errors.append(str(exc))
                                else:raise Refused(g['request'],'no feasible supported material grip band: '+'; '.join(errors),actor=P.id,sample=g['approach'])
                                g['goal']['choice']=dict(face=face)
                                miss=max(abs(v) for v in g['material_fit']['center_gap_m'].values())
                                W.unknown(f"contacts.{g['id']}.material_wrench",'supported prop grip/release geometry only; no calibrated pressure, friction, external or normal loads')
                            else:
                                raise Refused(g['request'],'rigid prop acquisition requires explicit finite support, fitted approach and release; unsupported lift/transfer',actor=P.id)
                        else: R = P_[g['person']].sk.parts[g['target']['part']]['radius']; sh, miss = P.closed(s, R + GAP, R + GAP)
                        if P.hand[s] and P.hand[s] != sh: raise Refused(g['request'], f'{P.id}: the {s} hand is asked to close round two different sizes in one movement; one hand shape per hand is built', actor=P.id)
                        P.hand[s] = sh; g['fit'] = miss
            # Physical pickup/place force transfer. Apply calibrated object
            # load to actual holder COM before articulated per-tick IK; the
            # independent support gate later recomputes force feasibility.
            for g in W.grips:
                if not g.get('transport'):continue
                P=self.people[g['actor']];T=W.things[g['thing']];spec=g['transport']
                if 'place' not in spec or g['hold'][1] is None:raise Refused(g['request'],'bounded lift/place requires complete placement and release',actor=P.id)
                dst=W.surfaces[spec['destination_surface']];end=[spec['destination_xz'][0],dst['y'],spec['destination_xz'][1]]
                try:
                    cal=PT.calibration(spec['calibration'],T.mass,P.mass,P.sha,PT.geom_sha(T.surfaces()))
                    ph={**spec['lift'],**spec['place']}
                    if 'carry' in spec:ph['carry']=spec['carry']
                    angular=spec.get('angular_legs')
                    if angular:
                        from world import loaded_turn_transport as LT,rigid_angular as RA,body_parcels as BP
                        c=self.angular_contract
                        if c is None or c['author']['source_witness']['actor']!=P.id or c['author']['source_witness']['target']!=T.id:raise ValueError('angular source/prop contract missing')
                        path=c['author']['path'];legs=path['sublegs'];origin=path['source_binding']['native_origin_i']
                        if len(angular)!=len(legs) or any({k:v for k,v in x.items() if k not in ('absolute_i','ground_surface')}!=y or x['absolute_i']!=[origin+j for j in y['i']] for x,y in zip(angular,legs)):raise ValueError('actual ordered gait sublegs differ from source author')
                        if np.max(np.abs(np.asarray(cal['object_com_m'])-c['calibration']['com_local_m']))>1e-9:raise ValueError('linear/angular COM calibration differs')
                        BP.validate(c['body_calibration'],P.sk,P.sha,P.id)
                        ph['carry']=[origin,origin+path['samples_n']-1]
                        trace=LT.trajectory(self.clock,T.start.tolist(),end,spec['height_m'],ph,T.mass,path,c['calibration'],c['geometry'])
                    else:trace=PT.trajectory(self.clock,T.start.tolist(),end,spec['height_m'],ph,T.mass,route=spec.get('route'))
                    if ph['take_load'][0]<g['hold'][0] or ph['unload'][1]>g['hold'][1]:raise ValueError('load transfer extends outside actual grip')
                    base=np.asarray(next(q for f,q in T.surfaces() if f.endswith('_base')));base=(base@trace['R'][-1].T if 'R' in trace else base)[:,[0,2]]+np.asarray(end)[[0,2]]
                    if area(clip_convex(base,dst['poly']))<.5*area(base):raise ValueError('destination lacks finite half-base support')
                    g['transport_trace']=trace;g['transport_record']=dict(format=LT.FORMAT if angular else PT.FORMAT,phases=ph,source_surface=T.raw['at']['surface'],destination_surface=spec['destination_surface'],source_m=T.start.tolist(),destination_m=end,lift_height_m=spec['height_m'],calibration=cal,lift_request=spec['lift_request'],place_request=spec['place_request'],**({'route':spec['route'],'carry_request':spec['carry_request']} if 'route' in spec else {}))
                    if angular:g['transport_record']['angular']=dict(path=path,calibration=c['calibration'],geometry=c['geometry'],body_calibration=c['body_calibration'],sublegs=angular,author_sha256=RA.digest(c['author']))
                    # Quasi-static weight countershift and actual horizontal
                    # acceleration reaction, preserving actual planted soles.
                    C=P.C.copy();object_com=trace['com'] if 'com' in trace else trace['pos']+np.asarray(cal['object_com_m']);F=trace['hand']
                    P.C[:,[0,2]]=C[:,[0,2]]-F[:,1,None]/(P.mass*G)*(object_com[:,[0,2]]-C[:,[0,2]])+F[:,[0,2]]*(object_com[:,1,None]-P.cop[:,1,None])/(P.mass*G)
                    W.unknown(f"contacts.{g['id']}.load_calibration",'numeric calibrated force capacity witness only; independent real calibration/whole-body angular model still required')
                except (ValueError,KeyError,TypeError) as exc:raise Refused(g['request'],f'prop transport refused: {exc}',actor=P.id)
            for T in W.things.values(): T.path = np.zeros((n, 3)); T.rots = np.zeros((n, 3, 3)); T.events = []; T.owner = None
            for k in range(n):
                self.hands_over(k)
                for i in self.order(k):
                    P = P_[i]; M = P.M
                    if P.offp is None: l0 = P.B.lean[0] + HINGE * P.B.crouch[0] / M['leg']; P.offp = heading(P.B.yaw[0]) * float(np.interp(l0, P.cal[0], P.cal[1])) + UP * float(np.interp(l0, P.cal[0], P.cal[2]))
                    p = P.C[k] + P.offp
                    for it in range(40):
                        got, why = self.pose(P, k, p)
                        if got is None: raise Refused(self.request_at(P.B, k), f'{P.id}: at sample {k} ({k / self.hz:.3f} s) {why}', actor=P.id, sample=k)
                        actual_centre=mass_centre(got[1])
                        # Private diagnostic candidate attaches validated
                        # independent body parcel geometry; no ordinary
                        # source-stage flag or inferred body model.
                        if getattr(P,'grounded_turn_numeric_parcels',None) is not None:
                            rows=P.grounded_turn_numeric_parcels;J,frames=got[1],got[2]
                            actual_centre=sum(np.einsum('ki,k->i',J[frame][None,:]+points@frames[frame].T,masses) for frame,points,masses in rows)/P.mass
                        err = P.C[k] - actual_centre
                        if np.abs(err).max() < 2e-7: break
                        p = p + err
                    else: raise Refused(self.request_at(P.B, k), f'{P.id}: at sample {k} the body cannot be put where its centre of mass must be', actor=P.id, sample=k)
                    P.offp = p - P.C[k]; pose, Pj, Mj = got
                    P.J[k] = [Pj[j] for j in SK.JOINTS]; P.F[k] = [Mj[j] for j in SK.JOINTS]
                    for T in W.things.values():
                        if T.p is None or any(g['thing'] == T.id and g['actor'] == i for g in W.grips) or k == 0: self.thing_at(T, k)
                for T in W.things.values(): self.thing_at(T, k)
            self.measures = self.verify()
            for T in W.things.values():
                if T.rectangular:
                    try:RP.clear_actors(T,self.people,SK.JOINTS)
                    except (ValueError,ArithmeticError) as e:raise Refused(None,str(e))
        except Refused as x:
            self.refused.append(x.record); return None
        return self.motion()

    def hold_order(self):
        need = {i: {g['actor'] for g in P.B.holds_me if g.get('carries')} for i, P in self.people.items()}; out = []          # the held body is solved first: its lack is the holder's load
        need = {i: {j for j in need if i in need[j]} for i in need}
        while len(out) < len(need):
            ready = sorted(i for i in need if i not in out and need[i] <= set(out))
            if not ready: raise Refused(None, 'two bodies each hold the other up: that is not built')
            out += ready
        return out

    # ---- 6 what was made, measured
    def verify(self):
        out = {}; hz = self.hz
        for i, P in self.people.items():
            J = P.J; v = np.linalg.norm(np.diff(J, axis=0), axis=2) * hz; k2 = 1; a = np.linalg.norm(J[2 * k2:] - 2 * J[k2:-k2] + J[:-2 * k2], axis=2) * (hz / k2)**2; trunk = [SK.JOINTS.index(j) for j in ('pelvis', 'spine1', 'spine2', 'chest', 'Lhip', 'Rhip', 'neck', 'head', 'head_top')]
            m = dict(speed=float(v.max()), accel=float(a.max()), trunk_accel=float(a[:, trunk].max())); bad = [f'{q} {m[q]:.4g} over {LIMITS[q]:g}' for q in LIMITS if m[q] > LIMITS[q]]
            if bad:
                kk, jj = np.unravel_index(int(a.argmax()), a.shape); raise Refused(self.request_at(P.B, int(kk) + k2), f'{i}: the movement is not continuous enough to be written: ' + '; '.join(bad) + f' (worst at sample {kk + k2}, {SK.JOINTS[jj]})', actor=i, sample=int(kk) + k2)
            drift = 0.; sole = np.array(P.sk.patches['Lsole']['center'])
            for s in 'LR':
                a_ = SK.JOINTS.index(s + 'ankle')
                for st in P.B.stances[s]:
                    if st['mode'] == 'plant' and st['b'] > st['a']: q = J[st['a']:st['b'] + 1, a_] + np.einsum('nij,j->ni', P.F[st['a']:st['b'] + 1, a_], np.array(P.sk.patches[s + 'sole']['center'])); drift = max(drift, float(np.linalg.norm(q - q[0], axis=1).max()))
            if drift > .03: raise Refused(None,f'{i}: planted patch drift {drift:.3f} m exceeds 3 cm',actor=i)
            deep = 0.; deepest=None
            for S in self.W.surfaces.values():
                if not S['level']: continue
                low = S['y'] - J[:, :, 1]
                for k, j in zip(*np.nonzero(low > .001)):
                    if outside(J[k, j, [0, 2]], S['poly']) < -.002 and low[k, j] < .3 and low[k,j]>deep:
                        deep=float(low[k,j]);deepest=(int(k),SK.JOINTS[int(j)],S['id'])
            if deep > .001: raise Refused(None, f'{i}: {deepest[1]} goes {deep * 1000:.1f} mm into {deepest[2]} at sample {deepest[0]}: landing on the ground, or moving through it, is not built', actor=i,sample=deepest[0],joint=deepest[1],surface=deepest[2])
            hs = np.abs(np.diff(P.head[:, 0])).max() * hz if self.n > 1 else 0.
            hp = np.abs(np.diff(P.head[:,1])).max()*hz if self.n>1 else 0.
            if hp>A.TURN_RATE:raise Refused(None,f'{i}: head pitch rate {hp:.0f} degrees/s exceeds {A.TURN_RATE:g}',actor=i)
            if hs > A.TURN_RATE: raise Refused(None, f'{i}: the head would turn at {hs:.0f} degrees a second; {A.TURN_RATE:g} is the most: give the look more time', actor=i)
            com_out = max([outside(P.C[k, [0, 2]], self.soles(P, k)) for k in range(0, self.n, 8) if not P.air[k] and P.push[k] > .5 * G and not P.holds[k]] or [0.])
            paths=[dict(side=s,request=g['request'],approach_window=[g['a'],g['b']],withdraw_window=[g['c'],g['d']] if g['c'] is not None else None,modes=g['supported_approach_modes']) for s in 'LR' for g in P.B.arm[s]['goals'] if 'supported_approach_modes' in g]
            out[i] = dict(m, supported_hand_paths=paths, foot_drift_mm=drift * 1000, deepest_mm=deep * 1000, head_turn_deg_s=float(hs),head_pitch_deg_s=float(hp), reach_share=dict(P.reach_use), com_outside_soles_m=float(com_out), travel=P.B.travel)
        return out

    def loads(self):
        """Diagnostic horizontal load at the actual material patch, with
        equal/opposite vectors and individual finite support wrench witnesses.
        Sliding-foot kinetics and angular momentum calibration remain REVIEW."""
        out={}
        for g in self.W.grips:
            if not g.get('carries') or g.get('lack') is None:continue
            H,O=self.people[g['actor']],self.people[g['person']];a,b=g['hold'][0],g['hold'][1] if g['hold'][1] is not None else self.n-1
            if H.mass is None or O.mass is None:raise Refused(g['request'],'loaded grip requires both body masses',actor=H.id)
            active=[x for x in self.W.grips if x is not g and x.get('carries') and ({x['actor'],x['person']}&{H.id,O.id}) and x['hold'][0]<=b and (x['hold'][1] is None or x['hold'][1]>=a)]
            if active:raise Refused(g['request'],'overlapping multi-person load sharing requires a coupled solver; cannot duplicate load',actor=H.id)
            if np.max(np.abs(H.cop[a:b+1,1]-O.cop[a:b+1,1]))>.001:
                raise Refused(g['request'],'horizontal load transfer at unequal support heights is not solved',actor=H.id)
            patch=g['target']['patch'];p=O.sk.patches[patch];idx=SK.JOINTS.index(p['frame'])
            contact=O.J[a:b+1,idx]+np.einsum('nij,j->ni',O.F[a:b+1,idx],np.array(p['center']))
            height=contact[:,1]-O.cop[a:b+1,1]
            if np.min(height)<.2:raise Refused(g['request'],'horizontal bracing contact is too close to support plane for this model',actor=H.id)
            f=O.mass*g['lack'][a:b+1]/height[:,None]
            size=np.linalg.norm(f,axis=1);peak=int(size.argmax())
            if not np.isfinite(size).all() or size[peak]<1.:
                raise Refused(g['request'],'claimed loaded hold has no measured nonzero support force',actor=H.id,sample=a+peak)
            if size[peak]>1.25*(G+A.AMAX)*max(H.mass,O.mass):
                raise Refused(g['request'],'estimated hold asks more than bounded biomechanical force',actor=H.id,sample=a+peak)
            trace=[];checked=0;unresolved=[]
            for j,k in enumerate(range(a,b+1)):
                vec=np.array([f[j,0],0.,f[j,1]])
                # Sliding material needs its own calibrated kinetic force
                # law, not the static friction cone. Do not relabel it fixed.
                sliding=any((st:=P.B.stance(s,k)) is not None and st['mode']=='slide' for P in (H,O) for s in 'LR')
                entry=dict(i=k,point_m=contact[j].tolist(),on_held_N=vec.tolist(),on_holder_N=(-vec).tolist(),force_sum_N=[0.,0.,0.])
                if sliding:
                    entry['wrench']='NEEDS REVIEW: sliding material support; kinetic model not calibrated'
                    unresolved.append(k)
                else:
                    result=[self.individual_wrench(P,k,ext,contact[j]) for P,ext in ((O,vec),(H,-vec))]
                    if not all(x is True for x in result):
                        raise Refused(g['request'],'individual actual finite support cannot balance the proposed load',actor=H.id,sample=k,holder=result[1],held=result[0])
                    entry['wrench']='PROVISIONAL_FEASIBLE';checked+=1
                trace.append(entry)
            if not checked or trace[peak]['wrench']!='PROVISIONAL_FEASIBLE':
                raise Refused(g['request'],'peak loaded grip has no fixed-support wrench witness',actor=H.id,sample=a+peak)
            z=trace[peak]
            out[g['id']]=dict(newtons=float(size[peak]),sample=a+peak,on_held=z['on_held_N'],on_holder=z['on_holder_N'],sum=z['force_sum_N'],height_m=float(height[peak]),feasible=True,trace=trace,
                               fixed_support_ticks=checked,unresolved_slide_ticks=unresolved,diagnostic_only=True,limitation='horizontal force estimate; provisional angular momentum allowance and no calibrated hand strength, kinetic friction review')
        return out

    def individual_wrench(self,P,k,force,point):
        """Actual fixed FK sole polygons clipped to the finite named ground;
        existential force/moment witness with provisional angular-momentum box."""
        ref=dict(status='PROVISIONAL',refs=[dict(path='stage',sha256=self.stage_sha)])
        m=P.mass;C=P.C[k];S=[]
        acc=(P.C[min(k+1,self.n-1)]-2*C+P.C[max(k-1,0)])*self.hz**2
        for s in 'LR':
            st=P.B.stance(s,k)
            if st is None or st['mode']!='plant':continue
            q=P.sk.patches[s+'sole'];j=SK.JOINTS.index(q['frame']);v=np.array(q['points'])@P.F[k,j].T+P.J[k,j];surf=self.W.surfaces[st['surface']]
            if np.max(np.abs(v[:,1]-surf['y']))>.001:return False
            xy=hull(clip_convex(v[:,[0,2]],surf['poly']))
            if len(xy)<3 or area(xy)<.5*area(v[:,[0,2]]) or len(xy)>8:return False
            verts=np.column_stack((xy[:,0],np.full(len(xy),surf['y']),xy[:,1])).tolist();mu=surf['mu']
            if mu is None:return False
            S.append(dict(mode='FIXED',observed_vertices_m=verts,anchor_vertices_m=verts,normal_world=[0.,1.,0.],mu=min(A.AMAX/G,mu),normal_load_N=[0.,3.5*m*G],feature=f'{P.id}{s}',phase_id=str(st['a']),geometry_evidence=ref,load_evidence=ref))
        moment=np.cross(point-C,force);box=[[-G*m*.05,G*m*.05]]*3
        try:
            r=CW.evaluate_frame(dict(frame=int(k),actual_com_world_m=C.tolist(),com_accel_world_mps2=acc.tolist(),gravity_world_mps2=[0,-G,0],external_accel_world_mps2=(force/m).tolist(),angular_momentum_rate_world_Nm=box,external_torque_world_Nm=[[float(x),float(x)] for x in moment],supports=S,
                                     com_evidence=ref,external_force_evidence=ref,angular_momentum_evidence=ref,external_torque_evidence=ref),dict(mass_kg=[m,m],principal_inertia_kg_m2=[[.001*m,m]]*3,mass_evidence=ref,inertia_evidence=ref),max_lp_calls=1)
            return bool(r['existential_witness']['feasible']) if 'existential_witness' in r else None
        except (ValueError,ArithmeticError,KeyError,TypeError):return None

    def touching_windows(self, P, patch, surface, a, b):
        # Auxiliary heel/ball/toe witnesses are derived from the actual solved
        # patch corners, not inferred from a planted sole or a duplicated load.
        p=P.sk.patches[patch]; j=SK.JOINTS.index(p['frame']); points=np.array(p['points'],float)
        Q=np.einsum('nij,kj->nki',P.F[a:b+1,j],points)+P.J[a:b+1,j,None,:]
        S=self.W.surfaces[surface]; ok=[]
        for q in Q:
            flat=q[:,[0,2]]; full=area(flat)
            # Only flat, essentially down patches with at least half their
            # actual footprint on the finite support qualify in this solver.
            ok.append(bool(full>1e-10 and np.min(q[:,1]-S['y'])>=-.001 and np.max(np.abs(q[:,1]-S['y']))<=.006 and area(clip_convex(flat,S['poly']))>=.5*full))
        cuts=np.flatnonzero(np.diff(np.r_[False,ok,False])).tolist()
        return [(a+i,a+j-1) for i,j in zip(cuts[::2],cuts[1::2])]

    def motion(self):
        W, n = self.W, self.n; r = lambda a, d: np.round(a, d).tolist(); rows = [dict(i=k, actors={}) for k in range(n)]; par = [SK.JOINTS.index(SK.PARENT[j]) for j in SK.JOINTS[1:]]; loads = self.loads()
        for i, P in self.people.items():
            J = r(P.J, 6); q0 = r(quaternions(P.F[:, 0]), 9); L = r(quaternions(np.einsum('njab,njac->njbc', P.F[:, par], P.F[:, 1:]).reshape(-1, 3, 3)).reshape(n, -1, 4), 9)
            for k in range(n): rows[k]['actors'][i] = dict(root=dict(p=J[k][0], q=q0[k]), local=dict(zip(SK.JOINTS[1:], L[k])), joints=dict(zip(SK.JOINTS, J[k])))
        surfaces = [dict(s) for s in self.stage['surfaces']]; objects = [dict(id=o['id'], static=True, transforms=[dict(p=o['p'], q=o['q'])]) for o in self.stage['objects']]; contacts = []; events = []
        for T in W.things.values():
            still = bool(np.abs(T.path - T.path[0]).max() < 1e-9 and np.abs(T.rots - T.rots[0]).max() < 1e-9); q = r(quaternions(T.rots), 9); p = r(T.path, 6)
            objects.append(dict(id=T.id, static=still, transforms=[dict(p=p[k], q=q[k]) for k in range(1 if still else n)])); surfaces += [dict(id=sid, object=T.id, material=T.raw.get('material', 'not stated'), friction=dict(value=None, source=''), local=np.round(pts, 6).tolist()) for sid, pts in T.surfaces()]
        last = lambda b: None if b >= n - 1 else b
        for i, P in self.people.items():
            for s in 'LR':
                for st in P.B.stances[s]:
                    if st['b'] <= st['a']: continue
                    k = np.arange(st['a'], st['b'] + 1); bw = float((P.w[s][k] / np.maximum(P.w['L'][k] + P.w['R'][k], 1e-9) * P.push[k] / G).max()); S = W.surfaces[st['surface']]; why = f"{st['reason']}: {s} foot on {st['surface']}"
                    for part, patch in ((s+'foot',s+'sole'),(s+'foot',s+'heel'),(s+'foot',s+'ball'),(s+'toes',s+'toe')):
                        windows=self.touching_windows(P,patch,S['id'],st['a'],st['b'])
                        if st.get('heel_roll'):
                            split=st['heel_roll']['start_i'];measured=np.zeros(n,bool);primary=np.zeros(n,bool)
                            for x,y in windows:measured[x:y+1]=True
                            if patch.endswith('sole'):primary[st['a']:split+1]=True
                            if patch.endswith('toe'):primary[split+1:st['b']+1]=True
                            if not np.all(measured[primary]):raise Refused(None,f'{i}: actual roll primary patch {patch} lacks finite bearing',actor=i)
                            groups=[]
                            for flag,main in ((measured&primary,True),(measured&~primary,False)):
                                cuts=np.flatnonzero(np.diff(np.r_[False,flag,False])).tolist();groups.extend((a,b-1,main) for a,b in zip(cuts[::2],cuts[1::2]))
                        else:
                            primary=patch.endswith('sole')
                            if primary and windows!=[(st['a'],st['b'])]:raise Refused(None,f'{i}: claimed sole {patch} does not touch named finite support for its whole stance',actor=i)
                            groups=[(a,b,primary) for a,b in windows]
                        for a,b,primary in groups:
                            mode=st['mode'] if primary or st['mode']=='slide' else 'touch'
                            load=dict(claim=None if st.get('heel_roll') else round(bw,3) if primary else None,unit='BW')
                            contacts.append(dict(id=f'{i}_{patch}_{a}',a=dict(actor=i,part=part,patch=patch),b=dict(object=S['object'],surface=S['id'],patch=None),mode=mode,i=dict(approach=None,acquire=a,hold=[a,b],release=last(b)),load=load,reason=why+('' if primary else '; independently measured auxiliary patch, no duplicate load')))
            for e in P.B.events:
                if e['kind'] == 'fall': events.append(dict(id=f"{i}_fall_{e['i'][0]}", kind='fall', actor=i, i=e['i'], reason=f"request {e['request']}: nothing holds the body"))
        for g in W.grips:
            a = g['hold'][0]; b = g['hold'][1] if g['hold'][1] is not None else n - 1; s = g['side']; P = self.people[g['actor']]; base = dict(id=g['id'], a=dict(actor=g['actor'], part=s + 'hand', patch=s + 'palm'), mode='grip', i=dict(approach=g['approach'], acquire=a if g['approach'] is not None else None, hold=[a, b], release=g['release']))
            if g['thing']:
                T = W.things[g['thing']]; others = [x for x in W.grips if x['thing'] == T.id and x is not g and x['hold'][0] <= b and (x['hold'][1] is None or x['hold'][1] >= a)]
                claim = None; contacts.append(dict(base, b=dict(object=T.id, surface=f"{T.id}_side{g['goal']['choice']['face']}", patch=None), load=dict(claim=claim, unit='N'), reason=f"holds {T.id}: fitted geometry only, grip pressure and capacity not calibrated"))
            else:
                L = loads.get(g['id']); claim = (round(L['newtons'], 2) if L['newtons'] is not None else None) if L else 0
                contacts.append(dict(base, b=dict(actor=g['person'], part=g['target']['part'], patch=g['target']['patch']), load=dict(claim=claim, unit='N'), reason=f"holds {g['person']} by the {g['target']['part']}" + (': carries nothing; no support or pull was asked' if L is None else '')))
        from motion import elevated_step as ES
        for req in self.stage['requests']:
            if req['verb']=='elevated_step':surfaces.extend(ES.prism(self.stage,req['params']['elevated_step']))
        if self.stage.get('passive_supports'):
            from motion import passive_support as PP
            surfaces.extend(PP.extra_faces(self.stage))
        M = dict(format='motion-3', version=1, hz=self.stage['hz'], samples_n=n, basis='rh-yup-m', skeletons={i: dict(path=P.path.name, sha256=P.sha, species='human') for i, P in self.people.items()}, surfaces=surfaces, objects=objects,
                 presence={i: [dict(i=[0, n - 1], state='present', reason='on the stage the whole time, seen or not')] for i in self.people}, samples=rows, contacts=contacts, events=events)
        M['parents'] = dict(stage=self.stage_sha); M['state'] = {i: P.B.states for i, P in self.people.items()}; M['declared'] = W.declared; M['unknown'] = W.unknowns
        M['passed'] = {k: self.stage[k] for k in ('wind', 'tracks') if self.stage.get(k) is not None}          # other tools' records, carried unchanged: nothing here reads them
        M['things'] = {T.id: dict(events=T.events, mass_kg=T.mass, geometry='closed-convex') for T in W.things.values()}
        M['supported_grips']={g['id']:dict(actor=g['actor'],side=g['side'],object=g['thing'],support=g['supported_contact'],hold=list(g['hold']),close_i=g['close_i'],open_i=g.get('open_i'),release=g['release'],curve=g['clearance'],pressure='unmeasured',**({'transport':g['transport_record']} if 'transport_record' in g else {})) for g in W.grips if g.get('supported_contact')}
        for g in W.grips:
            if not g.get('supported_contact'):continue
            a,b=g['hold'];b=n-1 if b is None else b;surf=g['supported_contact']['surface']
            states=[]
            if 'transport_record' in g:
                tr=g['transport_record'];z=tr['phases']['raise'][0];touch=tr['phases']['lower'][1];dest=tr['destination_surface']
                if a>0:states.append(dict(i=[0,a-1],holder=None,hand=None,support=surf))
                states.append(dict(i=[a,z],holder=g['actor'],hand=g['side'],support=surf))
                if touch>z+1:states.append(dict(i=[z+1,touch-1],holder=g['actor'],hand=g['side'],support=None))
                states.append(dict(i=[touch,b],holder=g['actor'],hand=g['side'],support=dest))
                if b<n-1:states.append(dict(i=[b+1,n-1],holder=None,hand=None,support=dest))
            else:
                if a>0:states.append(dict(i=[0,a-1],holder=None,hand=None,support=surf))
                states.append(dict(i=[a,b],holder=g['actor'],hand=g['side'],support=surf))
                if b<n-1:states.append(dict(i=[b+1,n-1],holder=None,hand=None,support=surf))
            M['things'][g['thing']]['grip_state']=states
            if 'transport_trace' in g:
                tr=g['transport_trace'];rec=g['transport_record'];ph=rec['phases'];M['things'][g['thing']]['events'] += [
                    dict(kind='prop_load_taken',i=ph['take_load'][1],actor=g['actor'],hand=g['side'],support=rec['source_surface']),
                    dict(kind='prop_lifted',i=ph['raise'][0]+1,actor=g['actor'],hand=g['side'],support=None),
                    dict(kind='prop_placed',i=ph['lower'][1],actor=g['actor'],hand=g['side'],support=rec['destination_surface']),
                    dict(kind='prop_load_released',i=ph['unload'][1],actor=g['actor'],hand=g['side'],support=rec['destination_surface'])]
                if 'route' in rec or 'angular' in rec:
                    M['things'][g['thing']]['events'] += [dict(kind='prop_carry_started',i=ph['carry'][0],actor=g['actor'],hand=g['side'],support=None),dict(kind='prop_carry_ended',i=ph['carry'][1],actor=g['actor'],hand=g['side'],support=None)]
                M['things'][g['thing']]['transport_load_track']=[
                    dict(i=i,hand_on_prop_N=tr['hand'][i].tolist(),prop_on_hand_N=(-tr['hand'][i]).tolist(),support_normal_N=float(tr['base'][i]),prop_accel_mps2=tr['acc'][i].tolist(),**(dict(hand_torque_Nm=tr['torque'][i].tolist(),reaction_torque_Nm=(-tr['torque'][i]).tolist()) if 'torque' in tr else {}))
                    for i in range(n)]
            # Physical contact ownership only, not a source change in legal
            # ownership or a claimed load transfer.
            M['things'][g['thing']]['events'] += [dict(kind='grasp_acquired',i=a,actor=g['actor'],hand=g['side'],support=surf)]
            if b<n-1:M['things'][g['thing']]['events'].append(dict(kind='grasp_released',i=b+1,actor=g['actor'],hand=g['side'],support=g.get('transport_record',{}).get('destination_surface',surf)))
            if g['goal'].get('supported_approach_modes'):
                M['supported_grips'][g['id']]['approach_path_diagnostic']=g['goal']['supported_approach_modes']
        # The producer must explicitly name each independently measurable
        # digital contact, never infer it from the palm claim or duplicate
        # the object's weight. Unknown/deep/tiny/away-facing contacts remain
        # unclaimed and are caught by independent native SUP gates.
        if any(g['thing'] for g in W.grips):
            sys.path.insert(0,str(HERE.parent/'gates'))
            import temporal as Tcheck, support as Sup
            import tempfile
            with tempfile.TemporaryDirectory(prefix='motion-prop-contact-') as tmp:
                root=Path(tmp)
                for P in self.people.values():
                    dest=root/P.path.name;raw=P.path.read_bytes()
                    if dest.exists() and dest.read_bytes()!=raw:raise Refused(None,'skeleton basename collision at prop contact validation')
                    dest.write_bytes(raw)
                obs=Tcheck.Motion(M,root);K=Sup.Contacts(obs)
                for g in W.grips:
                    if not g['thing'] or g['thing'] not in K.solids:continue
                    who,s,obj=g['actor'],g['side'],g['thing'];first=g['hold'][0];end=n-1 if g['hold'][1] is None else g['hold'][1]
                    for f in SK.FINGERS:
                        name=s+f+'_pad';part=obs.patch(who,name)['part']
                        for face in K.solids[obj].faces:
                            z=K.rows[who,name,face.id]
                            mask=z['known'] & (z['on']>=Sup.ON[0]) & (z['normal_dot']< -1e-6)
                            mask[:first]=False;mask[end+1:]=False
                            for a,b in Tcheck.runs(mask):
                                contacts.append(dict(id=f"{g['id']}_{name}_{face.id}_{a}",a=dict(actor=who,part=part,patch=name),b=dict(object=obj,surface=face.id,patch=None),mode='touch',i=dict(approach=None,acquire=int(a),hold=[int(a),int(b)],release=None if b==n-1 else int(b)),load=dict(claim=None,unit='N'),reason='actual independently measurable finger pad on finite prop face; no duplicated load'))
                    if g.get('supported_contact'):
                        for phase,interval in (('close',g['close_i']),('open',g.get('open_i'))):
                            if interval is None:continue
                            for name in [s+'palm']+[s+f+'_pad' for f in SK.FINGERS]:
                                part=obs.patch(who,name)['part']
                                for face in K.solids[obj].faces:
                                    z=K.rows[who,name,face.id];mask=z['known'] & (z['on']>0) & (z['normal_dot']< -1e-6)
                                    mask[:interval[0]]=False;mask[interval[1]+1:]=False;mask[first:end+1]=False
                                    for a,b in Tcheck.runs(mask):
                                        contacts.append(dict(id=f"{g['id']}_{phase}_{name}_{face.id}_{a}",a=dict(actor=who,part=part,patch=name),b=dict(object=obj,surface=face.id,patch=None),mode='touch',contact_kind='grasp_transition',contact_parent=g['id'],phase=phase,i=dict(approach=None,acquire=int(a),hold=[int(a),int(b)],release=None if b==n-1 else int(b)),load=dict(claim=None,unit='N'),reason='actual finite shallow material proximity during fitted finger transition; no grip or load credit'))
                    # Adjacent finite-face edge brushes are different from
                    # full-pad bearing contacts. Emit only when an exact
                    # concurrent same-patch primary contact already exists.
                    faces={f.id:f for f in K.solids[obj].faces}
                    for primary in list(contacts):
                        x,y=primary['a'],primary['b']
                        if primary.get('contact_kind') is not None or x.get('actor')!=who or y.get('object')!=obj or x.get('patch') not in [s+'palm']+[s+f+'_pad' for f in SK.FINGERS]:continue
                        name=x['patch'];part=x['part'];orig=faces[y['surface']]
                        verts={tuple(np.round(v,6)) for v in orig.points}
                        r0=K.rows[who,name,orig.id];a0,b0=primary['i']['hold']
                        for face in faces.values():
                            if face.id==orig.id or len(verts&{tuple(np.round(v,6)) for v in face.points})<2:continue
                            z=K.rows[who,name,face.id]
                            mask=z['known'] & (z['on']>0) & (z['on']<Sup.ON[0]) & (z['normal_dot']< -1e-6) & (r0['on']>=Sup.ON[0])
                            mask[:a0]=False;mask[b0+1:]=False
                            for a,b in Tcheck.runs(mask):
                                # A repeated edge found from two adjacent
                                # primaries is one physical contact.
                                if any(c['a']==x and c['b'].get('surface')==face.id and c['i']['hold'][0]<=b and c['i']['hold'][1]>=a for c in contacts):continue
                                contacts.append(dict(id=f"{g['id']}_{name}_{face.id}_edge_{a}",a=dict(x),b=dict(object=obj,surface=face.id,patch=None),mode='touch',contact_kind='edge_brush',i=dict(approach=None,acquire=int(a),hold=[int(a),int(b)],release=None if b==n-1 else int(b)),load=dict(claim=None,unit='N'),reason='actual shallow adjacent edge subpatch only; supports no load and earns no grip credit'))
        M['solver'] = dict(version=VERSION, diagnostic_only=True, passthrough_unvalidated=True, measures=self.measures, loads=loads, hand_fit_m={g['id']: round(g.get('fit', 0.), 5) for g in W.grips},
                           shots=self.stage.get('shots') or [], material_grasp_fit={g['id']:g['material_fit'] for g in W.grips if 'material_fit' in g})
        if self.stage.get('passive_supports'):
            from motion import passive_support as PP
            for pid,q in PP.stage_record(self.stage).items():
                t=q['claim']['target'];M['things'][t]['grip_state']=[dict(i=[0,n-1],holder=None,hand=None,support=q['top']['id'])]
        return M


def text(data): return json.dumps(data, sort_keys=True, separators=(',', ':')) + '\n'
def stage_sha(stage): return hashlib.sha256(json.dumps(stage, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def solve(stage, skeletons):
    """-> (motion-3 data or None, refusals). The same stage and skeleton files always give the same bytes."""
    if 'supported_posture' in stage or any(p.get('posture')=='sitting' for p in stage.get('people',[])):
        try:
            from motion import posture_stage as PS
            from motion import supported_posture as SP
            errs=ST.problems(stage)
            if errs:raise ValueError('; '.join(errs))
            spec=PS.validate(stage);p=stage['people'][0]
            M,report=SP.solve(spec,skeletons[p['skeleton']])
            M['parents']['stage']=stage_sha(stage)
            M['declared']=list(stage.get('declared') or [])
            M['unknown']=[dict(field='chair_volume_and_human_angular_dynamics',why='finite bearing/floor only; source chair volume and independently calibrated forces/visual proof remain owed')]
            M['passed']={k:stage[k] for k in ('wind','tracks') if stage.get(k) is not None}
            M['things']={stage['things'][0]['id']:dict(events=[],mass_kg=stage['things'][0]['mass']['value'])}
            def label(r):
                if r['verb']=='idle':
                    if spec['mode']=='stand_sit_stand':return 'seated' if spec['phases']['seat_touch_i']<=r['i'][0]<spec['phases']['rise_start_i'] else 'standing'
                    return 'standing' if spec['mode']=='stand_to_sit' else 'seated'
                return 'stand-to-sit' if r['verb']=='sit_down' else 'sit-to-stand'
            M['state']={p['id']:[dict(request=r['id'],i=r['i'],state=label(r)) for r in stage['requests']]}
            M['solver'].update(shots=stage['shots'],independent_native_checks=dict(failed=0,review=report['strict_f3_reviews'],diagnostic_only=True),supported_posture_report=report)
            return M,[]
        except (ValueError,TypeError,KeyError,StopIteration,ArithmeticError) as e:return None,[dict(request=None,why='source supported posture refused: '+str(e)[:1200])]
    try: S = Solver(stage, skeletons)
    except Refused as x: return None, [x.record]
    except (TypeError,ValueError,KeyError,ArithmeticError,IndexError) as x: return None,[dict(request=None,why=f'stage/rig validation failed: {type(x).__name__}: {x}')]
    try:
        S.stage_sha = stage_sha(stage); M = S.run()
        if M is not None:
            # A canonical source actor ID and the actual adopted rig's
            # character ID need not be textually equal. Serialize the exact
            # character identity from the pinned rig before the internal
            # F3 check, never infer a rig from a source name. Approved
            # callers independently verify layout/rig character binding.
            for actor,P in S.people.items():
                if P.sk.data.get('fixture') is False:M['skeletons'][actor]['character']=P.sk.character
            json.dumps(M,allow_nan=False)
            from motion import moving_respiration as MR
            moving=any(MR.PARAM in (q.get('params') or {}) for q in stage['requests'])
            if moving:
                for a,P in S.people.items():
                    if MR.requests_for(stage,a):M['skeletons'][a]['character']=P.sk.character
                M['solver']['moving_respiration_witness']=MR.measure(stage,M,{a:P.path.read_bytes() for a,P in S.people.items()})
            hard={'run','slip','fall','support','pull','grab','release','crouch','elevated_step','grounded_jump','wave','bow','point'}
            if moving or stage.get('passive_supports') or any(r['verb'] in hard or r['verb']=='hold_prop' or 'grounded_target_turn' in (r.get('params') or {}) for r in stage['requests']) or any(t.holder0 for t in S.W.things.values()):
                import tempfile
                gate_dir=str(HERE.parent/'gates')
                if gate_dir not in sys.path:sys.path.insert(0,gate_dir)
                import temporal,support,grasp
                with tempfile.TemporaryDirectory(prefix='motion-native-validation-') as tmp:
                    root=Path(tmp)
                    for P in S.people.values():
                        dest=root/P.path.name;raw=P.path.read_bytes()
                        if dest.exists() and dest.read_bytes()!=raw:raise Refused(None,'skeleton basename collision at native physical validation')
                        dest.write_bytes(raw)
                    # The auxiliary contact pass has no output without an
                    # actual typed raised-heel request. Do not traverse all
                    # request/contact geometry for unrelated hard actions.
                    if any('locomotion_chain' in (r.get('params') or {}) or r.get("verb")=="elevated_step" and ((r.get("params") or {}).get("elevated_step") or {}).get("format") in ("elevated-step-3","elevated-step-4") for r in stage["requests"]):
                        from motion import foot_roll as FR
                        FR.attach_transitions(M,stage,root)
                    findings=[]
                    for checker in (temporal,support,grasp):
                        findings.extend(checker.check(M,base=root))
                    failed=[dict(rule=f['rule'],observed=f.get('observed'),entity=f.get('entity'),at=f.get('at')) for f in findings if f['verdict']=='FAIL']
                    if failed:
                        return None,[dict(request=None,why='independent native physical gates refused the solved action',findings=failed)]
                    if any(r['verb']=='run' for r in stage['requests']):
                        # A planned flight is not proof. Reconstruct the actual
                        # quantized FK and all contact geometries using F3.
                        # Require an independently measured uninterrupted air
                        # interval for every planned airborne phase.
                        obs=temporal.Motion(M,root);K=support.Contacts(obs);U=support.Units(obs,K)
                        witnesses={}
                        for who,P in S.people.items():
                            if not P.B.flights:continue
                            under,known=U.under((who,));air=known & ~np.array([bool(q) for q in under]);C=U.centre((who,));actual=[]
                            for a,b in P.B.flights:
                                spans=[(x+a,y+a) for x,y in support.runs(air[a:b+1])]
                                x,y=max(spans,key=lambda q:q[1]-q[0],default=(a,a))
                                if (y-x)/obs.hz<.04:raise Refused(None,'planned run flight has no sustained measured airborne interval',actor=who,sample=a)
                                vy,side,uncertainty=support.free_fall(obs,C,x,y)
                                # Exact numerical motion witness only: calibrated
                                # source/body uncertainties still require review.
                                if abs(vy+G)>.5 or side>.5:
                                    raise Refused(None,'measured airborne run does not follow ballistic COM',actor=who,sample=x)
                                actual.append(dict(planned=[a,b],measured=[x,y],vertical_mps2=float(vy),side_mps2=float(side),gate_uncertainty_mps2=float(uncertainty)))
                            witnesses[who]=actual
                        M['solver']['airborne_run_witness']=witnesses
                        if any('locomotion_chain' in (q.get('params') or {}) for q in stage['requests']):
                            from motion import locomotion_chain as LC
                            try:M['solver']['locomotion_chain_witness']=LC.measure(M,stage,root)
                            except ValueError as e:raise Refused(None,'actual continuous gait witness refused: '+str(e))
                            raise Refused(None,'continuous gait candidate remains HOLD: independent exact per-tick calibrated toe/sole force and terminal COM solve receipt not yet implemented',witness=M['solver']['locomotion_chain_witness'])
                    if any(r['verb']=='grounded_jump' for r in stage['requests']):
                        from motion import grounded_jump as GJ
                        try:M['solver']['grounded_jump_witness']=GJ.measure(M,stage,root)
                        except ValueError as e:raise Refused(None,'actual stationary jump refused: '+str(e))
                    if any(r['verb']=='elevated_step' for r in stage['requests']):
                        from motion import elevated_step as ES
                        try:M['solver']['elevated_step_witness']=ES.force(M,stage,root)
                        except ValueError as e:raise Refused(None,'actual elevated step support refused: '+str(e))
                    if any(r['verb']=='crouch' for r in stage['requests']):
                        from motion import grounded_crouch as GC
                        try:M['solver']['grounded_crouch_witness']=GC.measure(M,stage,S.people,S.W)
                        except ValueError as e:raise Refused(None,'actual grounded posture refused: '+str(e))
                    if any('grounded_target_turn' in (r.get('params') or {}) for r in stage['requests']):
                        from motion import grounded_turn as GT
                        try:M['solver']['grounded_target_turn_witness']=GT.measure(M,stage,root,findings)
                        except (ValueError,KeyError,TypeError,StopIteration) as e:raise Refused(None,'actual grounded source turn refused: '+str(e))
                    if stage.get('passive_supports'):
                        from motion import passive_support as PP
                        try:M['solver']['passive_support_witness']=PP.measure(stage,M,root)
                        except (ValueError,KeyError,TypeError,ArithmeticError,StopIteration) as e:raise Refused(None,'actual passive support refused: '+str(e))
                    if any(r['verb']=='point' for r in stage['requests']):
                        from motion import hand_point as HP
                        try:M['solver']['hand_point_witness']=HP.measure(M,stage,root)
                        except (ValueError,KeyError,TypeError,ArithmeticError,StopIteration) as e:raise Refused(None,'actual source point refused: '+str(e))
                    if any(r['verb']=='bow' for r in stage['requests']):
                        from motion import standing_bow as SB
                        try:M['solver']['standing_bow_witness']=SB.measure(M,stage,root)
                        except (ValueError,KeyError,TypeError,ArithmeticError,StopIteration) as e:raise Refused(None,'actual standing bow refused: '+str(e))
                    if any(r['verb']=='wave' for r in stage['requests']):
                        from motion import hand_wave as HW
                        try:M['solver']['hand_wave_witness']=HW.measure(M,stage,root)
                        except (ValueError,KeyError,TypeError,ArithmeticError,StopIteration) as e:raise Refused(None,'actual stationary wave refused: '+str(e))
                    M['solver']['independent_native_checks']=dict(failed=0,review=sum(f['verdict']=='NEEDS REVIEW' for f in findings),diagnostic_only=True)
        if M is not None and stage.get('native_loaded_turn',{}).get('contract',{}).get('format')=='native-loaded-turn-intent-2':
            from motion import native_turn_source_lifecycle as LC
            d=stage['native_loaded_turn'];report=LC.compare(d['plan'],d['layout'],d['contract']['author']['source_witness'],M)
            if report['status']!='MATCH':raise Refused(None,'actual native turn source effect mismatch: '+str(report['conflicts'])[:600])
            M['solver']['source_effect_alignment']=report
        return M, S.refused
    except Refused as x: return None,[x.record]
    except (TypeError,ValueError,KeyError,ArithmeticError,IndexError) as x: return None,[dict(request=None,why=f'solver refused malformed/unsupported state: {type(x).__name__}: {x}')]


def solve_bundle(stage,skeletons,**camera_settings):
    """-> (motion-3,camera-1,refusals); neither artifact on a refusal."""
    M,refused=solve(stage,skeletons)
    if M is None:return None,None,refused
    try:
        from camera import solve_camera
        if 'rig_bytes' not in camera_settings:camera_settings['rig_bytes']={p['id']:Path(skeletons[p['skeleton']]).read_bytes() for p in stage['people']}
        return M,solve_camera(stage,M,**camera_settings),refused
    except Refused as e:return None,None,[e.record]
    except (ValueError,TypeError,KeyError,ArithmeticError,IndexError) as e:return None,None,[dict(request=None,why=f'camera refused: {type(e).__name__}: {e}')]


def main(argv):
    layout=None; camera_out=None
    try:
        if '--layout' in argv: k=argv.index('--layout'); layout=ST.load(argv[k+1]); argv=argv[:k]+argv[k+2:]
        if '--camera-out' in argv: k=argv.index('--camera-out'); camera_out=argv[k+1]; argv=argv[:k]+argv[k+2:]
        if len(argv)<3 or not all('=' in a for a in argv[1:-1]): print(__doc__); return 2
        data=ST.load(argv[0]); stage=ST.from_plan(data,layout) if data.get('format')=='plan-2' else data
        skeletons=dict(a.split('=',1) for a in argv[1:-1]); C=None
        if camera_out:M,C,refused=solve_bundle(stage,skeletons)
        else:M,refused=solve(stage,skeletons)
    except (TypeError,ValueError,KeyError,ArithmeticError,IndexError,OSError) as e:
        M=None;stage=None;refused=[dict(request=None,why=f'input refused: {type(e).__name__}: {e}')]
    if M is None:
        if argv:Path(argv[-1]).write_text(text(dict(format='motion-refused-1',refused=refused,stage=stage_sha(stage) if isinstance(stage,dict) else None)))
        for r in refused:print('REFUSED',r.get('request'),'|',r['why'])
        return 2
    Path(argv[-1]).write_text(text(M))
    if camera_out:Path(camera_out).write_text(text(C))
    print(f"written {argv[-1]}: {M['samples_n']} samples, {len(M['contacts'])} contacts, {len(M['declared'])} declared, {len(M['unknown'])} unknown");return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
