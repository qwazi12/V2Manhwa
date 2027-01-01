"""ARTICULATED SKELETON and the skeleton FILE that motion, contacts and pictures bind to by SHA-256.

THE FILE, format `skeleton-1` (one JSON file per character; build() makes it from the character sheet, save() writes it):
  {"format": "skeleton-1", "version": 1, "species": "human", "topology": "human-1", "basis": "rh-yup-m", "character", "fixture": true|false,
   "height": standing height in metres, "sheet": {"id", "version", "sha256"},           where every proportion came from
   "quaternion": "wxyz",                                                                 the order of every quaternion: [w, x, y, z]
   "joints": [{"name", "parent": name|null, "offset": [x, y, z],                         from the parent, in the parent's axes
               "order": "xzy", "dof": {movement: {"axis": "x|y|z", "sign": 1|-1,
                                      "lo", "hi", "hard_lo", "hard_hi", "kind": "chart|provisional|cited|none", "source"}}}],
   "parts": {part: {"frame": joint, "a": [x,y,z], "b": [x,y,z], "radius"}},             each body part as a rounded bone, in its frame
   "patches": {patch: {"part", "frame": joint, "center": [x,y,z], "normal": unit [x,y,z] outward, "points": [[x,y,z], ...]}}}
                    a closed outline: convex, planar, round `center`, owned by one part. A round limb has four flat patches, a joint end a disc.
  BASIS. Right-handed, y up, metres. Rest stance: arms hanging, palms to the thighs, thumbs forward, facing +z. Every joint's own axes at rest
  are the body's: x to the character's LEFT, y up, z forward (left = up x facing). All rest rotations are identity.
  FRAME of a part or patch = the origin and axes of the named joint after it has turned. World point = P[frame] + M[frame] @ point.
  LOCAL ROTATION of a joint: about its own point, applied to everything beyond it, as the product of its axes in `order`
  ("xzy": Rx @ Rz @ Ry), each by sign x angle. An axis with no movement listed cannot turn.
  FORWARD KINEMATICS: M[joint] = M[parent] @ R(local[joint]);  P[joint] = P[parent] + M[parent] @ offset;  root {p, q} is the pelvis.
  PATCH NAMES, each with side L or R in front: palm, back_of_hand, thumb_pad index_pad middle_pad ring_pad little_pad, heel, ball, toe, sole,
  shoulder, elbow, hip, knee, and four faces _front _back _outer _inner of each of wrist_ring, forearm, upperarm, thigh, shin.
  Without a side: chest, upper_back, belly, seat, head_front, head_back. Optional seat_bottom only from explicitly calibrated source sheet contact.  All faces are named as they lie at rest.

MOVEMENTS in degrees, 0 = rest:
  spine1 spine2 chest: flex (+ forward), side (+ to own right), twist (+ to own right)      neck head: flex, side, turn
  clavicle: raise, forward     shoulder hip: flex (+ forward), abd (+ outward), rot (+ inward)     elbow: flex, pron (+ thumb inward)
  knee: flex      wrist: flex (+ to the palm), dev (+ to the thumb)      ankle: flex (+ toes up), inv (+ sole inward)      ball: flex (+ toes up)
  finger 1 (MCP): flex, spread (+ to the thumb side)   2, 3 (PIP, DIP): flex     thumb1 (CMC): flex (+ across), opp (+ off the palm)   thumb2, 3 (MCP, IP): flex

PROPORTIONS AND RADII come from the character sheet (`offsets`, `widths`). No length is written here; where on a part a patch lies is.
LIMITS. Four kinds, always named in the finding. None of them is a hard maximum of the human body.
  chart        an ARTISTIC limit of this project: grey3d/joint_check.py (the owner's reference chart, with its HARD limit) or gate/species.json. Used
               unchanged. Inside: PASS. Between the chart and HARD: NEEDS REVIEW. Past HARD: FAIL.
  provisional  a provisional ENGINEERING limit: a number somebody wrote down from general knowledge so that gross mistakes are caught. No page was read
               for it. Inside: NEEDS REVIEW, evidence kind "proxy". Outside: FAIL. Within half a degree of rest nothing is being claimed, so that passes.
               A signed review can accept a pose. It does not turn the number into evidence.
  cited        PHYSICAL evidence. Allowed only with a whole record (CITATION): the page that was read, the axis it was measured about, the coordinate system,
               the population, and the rotation coupled to it. NOTHING HERE IS CITED TODAY. Published studies give a spread by age and sex, not a maximum,
               so even a cited range says what was measured in some people and no more.
  none         no number at hand: any use of that movement is NEEDS REVIEW, and none is invented.
THUMB BASE. A review of this file quoted one study of that joint: flexion 21.7 +/- 6.8, extension 19.5 +/- 5.7, abduction 51.1 +/- 5.5 degrees, about axes that
are not the ones here. It was not read for this file, does not support the +15 cap of thumb1 flex, and changed no number.
The limits in a file must equal the ones here: a file cannot loosen them. Another species needs its own topology, in reviewed code."""
import json, math
from collections import namedtuple
from pathlib import Path
import numpy as np
from common import SPECIES, Tally, angle, finding, guarded, number, point, register, sha_file, stamp, unit
import joint_check as JC, figure as FIG

VERSION = 'skl-3'; FORMAT = 'skeleton-1'; TOPOLOGY = 'human-1'
FINGERS = ('thumb', 'index', 'middle', 'ring', 'little')
PARENT = {'pelvis': None, 'spine1': 'pelvis', 'spine2': 'spine1', 'chest': 'spine2', 'neck': 'chest', 'head': 'neck', 'head_top': 'head'}
for _s in 'LR':
    PARENT.update({_s + 'clavicle': 'chest', _s + 'hip': 'pelvis'})
    PARENT.update({_s + a: _s + b for a, b in (('shoulder', 'clavicle'), ('elbow', 'shoulder'), ('wrist', 'elbow'), ('hand', 'wrist'),
                                               ('knee', 'hip'), ('ankle', 'knee'), ('heel', 'ankle'), ('ball', 'ankle'), ('toe', 'ball'))})
    for _f in FINGERS: PARENT.update({f'{_s}{_f}{n}': f'{_s}{_f}{n-1}' if n > 1 else _s + 'wrist' for n in (1, 2, 3, 4)})
JOINTS = tuple(PARENT)
SHEET_BONES = {s + n: s + j for s in 'LR' for n, j in (('upper', 'elbow'), ('fore', 'wrist'), ('thigh', 'knee'), ('shin', 'ankle'))}     # model-sheet-1 bone -> the joint at its end
def sign_of(side): return 1 if side == 'L' else -1          # +x is the character's left

# ------------------------------------------------------------------------------------------------ movements and their limits
Range = namedtuple('Range', 'lo hi hard_lo hard_hi kind source')
_H = SPECIES['human']; _M = _H['margin']; _C, _X = JC.CHART, JC.HARD
def _chart(lo, hi, hard_lo, hard_hi, source='grey3d/joint_check.py'): return Range(lo, hi, hard_lo, hard_hi, 'chart', source)
def _species(lo, hi): return Range(lo, hi, round(lo * _M, 6), round(hi * _M, 6), 'chart', 'gate/species.json (human, margin 1.08)')
def _provisional(lo, hi): return Range(lo, hi, lo, hi, 'provisional', 'provisional engineering limit, no source read')
CITATION = ('page', 'axis', 'coordinate', 'population', 'coupled_rotation')
def cited(lo, hi, record):
    """a limit from a page somebody read. record: what CITATION lists, each in words"""
    gone = [k for k in CITATION if not (isinstance(record, dict) and isinstance(record.get(k), str) and record[k].strip())]
    if gone: raise ValueError(f'not a citation, it does not record: {", ".join(gone)}')
    return Range(lo, hi, lo, hi, 'cited', '; '.join(f'{k}: {record[k]}' for k in CITATION))
_NONE = Range(None, None, None, None, 'none', 'no source')
# kind of joint -> (order of its axes, {movement: (axis, sign, mirrored between sides?, limit)})
MOVES = {
    'spine': ('yxz', dict(twist=('y', -1, False, _species(-_H['spine_twist'], _H['spine_twist'])), flex=('x', 1, False, _species(-_H['spine_bend_back'], _H['spine_bend_forward'])), side=('z', 1, False, _provisional(-35, 35)))),
    'neck': ('yxz', dict(turn=('y', -1, False, _species(-_H['neck_turn'], _H['neck_turn'])), flex=('x', 1, False, _species(-_H['neck_up'], _H['neck_down'])), side=('z', 1, False, _provisional(-45, 45)))),
    'clavicle': ('zyx', {'raise': ('z', 1, True, _NONE), 'forward': ('y', -1, True, _NONE)}),
    'shoulder': ('xzy', dict(flex=('x', -1, False, _chart(-_C['shoulder_extension'], _C['shoulder_flexion'], -_X['shoulder_extension'], _X['shoulder_flexion'])), abd=('z', 1, True, _provisional(-45, 180)), rot=('y', -1, True, _provisional(-90, 70)))),
    'elbow': ('xzy', dict(flex=('x', -1, False, _chart(0, _C['elbow'], 0, _X['elbow'])), pron=('y', -1, True, _provisional(-80, 80)))),
    'wrist': ('zxy', dict(flex=('z', -1, True, _species(-_H['wrist_bend'][1], -_H['wrist_bend'][0])), dev=('x', -1, False, _provisional(-30, 20)))),
    # joint_check measures the thigh against the spine line and says 45 (forward) and 30 (back) of its hip figures belong to the spine
    'hip': ('xzy', dict(flex=('x', -1, False, _chart(-(_C['hip_extension'] - 30), _C['hip_flexion'] - 45, -(_X['hip_extension'] - 30), _X['hip_flexion'] - 45, 'grey3d/joint_check.py less its spine share')), abd=('z', 1, True, _provisional(-30, 45)), rot=('y', -1, True, _provisional(-45, 45)))),
    'knee': ('xzy', dict(flex=('x', 1, False, _chart(-_C['knee_wrong_way'], _C['knee'], -_X['knee_wrong_way'], _X['knee'])))),
    'ankle': ('xzy', dict(flex=('x', -1, False, _species(*_H['ankle_bend'])), inv=('z', -1, True, _provisional(-15, 35)))),
    'ball': ('xzy', dict(flex=('x', -1, False, _provisional(-45, 70)))),
    'finger1': ('zxy', dict(flex=('z', -1, True, _provisional(-45, 90)), spread=('x', -1, False, _NONE))),
    'finger2': ('zxy', dict(flex=('z', -1, True, _provisional(0, 100)))), 'finger3': ('zxy', dict(flex=('z', -1, True, _provisional(0, 90)))),
    'thumb1': ('zxy', dict(opp=('z', -1, True, _provisional(0, 70)), flex=('x', 1, False, _provisional(-20, 15)))),
    'thumb2': ('xzy', dict(flex=('x', 1, False, _provisional(0, 50)))), 'thumb3': ('xzy', dict(flex=('x', 1, False, _provisional(-20, 80)))),
}
GROUPS = {'spine': ('spine1', 'spine2', 'chest'), 'neck': ('neck', 'head')}         # a limit the sources give for the whole column: judged on the sum


def kind_of(joint):
    """the MOVES entry of a joint, or None when the joint does not turn"""
    for group, members in GROUPS.items():
        if joint in members: return group
    name = joint[1:]
    if name[:-1] in FINGERS: return None if name[-1] == '4' else ('thumb' if name.startswith('thumb') else 'finger') + name[-1]
    return name if name in MOVES else None


# ------------------------------------------------------------------------------------------------ rotations
def _rot(axis, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])
def root_matrix(yaw=0, pitch=0, roll=0):
    """yaw: from facing +z, + to the character's own left. pitch: + forward. roll: + to the own right"""
    return _rot('y', yaw) @ _rot('x', pitch) @ _rot('z', roll)
def to_quaternion(R):
    """[w, x, y, z], w not negative"""
    R = np.asarray(R, float); K = np.array([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0],
                                            [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0], [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], np.trace(R)]]) / 3
    x, y, z, w = np.linalg.eigh(K)[1][:, -1]; q = np.array([w, x, y, z]); return (q if w >= 0 else -q).tolist()
def from_quaternion(q):
    if not point(q, 4) or abs(np.linalg.norm(q) - 1) > 1e-6: raise ValueError('a quaternion must be four finite numbers of unit length [w, x, y, z]')
    w, x, y, z = unit(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def _signs(joint):
    order, moves = MOVES[kind_of(joint)]; s = sign_of(joint[0])
    return order, {name: (axis, sign * (s if sided else 1)) for name, (axis, sign, sided, _) in moves.items()}


def turn(joint, angles):
    """the rotation matrix a joint adds, from its movements in degrees"""
    if kind_of(joint) is None: raise ValueError(f'{joint} does not turn')
    order, moves = _signs(joint); extra = set(angles) - set(moves)
    if extra: raise ValueError(f'{joint} has no movement called {", ".join(sorted(extra))}')
    about = {axis: sign * float(angles.get(name, 0)) for name, (axis, sign) in moves.items()}; R = np.eye(3)
    for axis in order: R = R @ _rot(axis, about.get(axis, 0))
    return R


def movements(joint, R):
    """the reverse: -> ({movement: degrees}, degrees turned about axes this joint does not have)"""
    if kind_of(joint) is None: return {}, angle_of(R)
    order, moves = _signs(joint); i, j, k = ('xyz'.index(a) for a in order); e = 1 if (i, j, k) in ((0, 1, 2), (1, 2, 0), (2, 0, 1)) else -1
    about = {order[1]: math.degrees(math.asin(float(np.clip(e * R[i, k], -1, 1)))), order[0]: math.degrees(math.atan2(-e * R[j, k], R[k, k])), order[2]: math.degrees(math.atan2(-e * R[i, j], R[i, i]))}
    out = {name: sign * about.pop(axis) for name, (axis, sign) in moves.items()}
    return out, max([abs(v) for v in about.values()] or [0.])
def angle_of(R): return math.degrees(math.acos(float(np.clip((np.trace(R) - 1) / 2, -1, 1))))


class Skeleton:
    def __init__(self, data):
        wrong = problems(data)
        if wrong: raise ValueError('not a usable skeleton: ' + '; '.join(wrong[:4]))
        self.data = data; self.character = data['character']; self.height = float(data['height'])
        self.offset = {j['name']: np.array(j['offset'], float) for j in data['joints']}; self.patches = data['patches']; self.parts = data['parts']

    def knuckles(self, side): return float(np.linalg.norm(self.offset[side + 'index1'] - self.offset[side + 'little1']))
    def length(self, joint): return float(np.linalg.norm(self.offset[joint]))

    def fk_local(self, root, local, frames=False):
        """motion-3 form: root {p, q}, local {joint: [w, x, y, z]} -> joint positions (and frames). A joint not named is at rest."""
        strange = [j for j in local if j not in PARENT or j == 'pelvis']
        if strange: raise ValueError(f'no such joint to turn: {", ".join(sorted(strange)[:5])}')
        return self._fk(root['p'], from_quaternion(root['q']), {j: from_quaternion(q) for j, q in local.items()}, frames)

    def fk(self, pose=None, frames=False):
        """the same from movements in degrees: {'root': {pos, yaw, pitch, roll}, joint: {movement: degrees}}"""
        pose = pose or {}; r = pose.get('root', {})
        return self._fk(r.get('pos', [0, 0, 0]), root_matrix(r.get('yaw', 0), r.get('pitch', 0), r.get('roll', 0)), {j: turn(j, a) for j, a in pose.items() if j != 'root'}, frames)

    def _fk(self, p, R, local, frames):
        P, M = {'pelvis': np.array(p, float)}, {'pelvis': R}
        for j in JOINTS[1:]:
            up = PARENT[j]; P[j] = P[up] + M[up] @ self.offset[j]; M[j] = M[up] @ local[j] if j in local else M[up]
        return (P, M) if frames else P

    def to_local(self, pose):
        """a pose in degrees -> (root {p, q}, local {joint: quaternion}) as motion-3 stores it"""
        r = pose.get('root', {})
        return dict(p=[float(v) for v in r.get('pos', [0, 0, 0])], q=to_quaternion(root_matrix(r.get('yaw', 0), r.get('pitch', 0), r.get('roll', 0)))), {j: to_quaternion(turn(j, a)) for j, a in pose.items() if j != 'root'}

    def patch(self, name, P, M):
        """a surface patch in the world, for a posed body: positions and directions turned, sizes kept"""
        q = self.patches[name]; p, R = P[q['frame']], M[q['frame']]; out = dict(q)
        out.update(center=p + R @ np.array(q['center']), normal=R @ np.array(q['normal']), points=[p + R @ np.array(v) for v in q['points']]); return out

    def grounded(self, pose, floor=0.0):
        """the same pose with its lowest joint point on the given height"""
        r = dict(pose.get('root', {})); pos = list(r.get('pos', [0, 0, 0])); pos[1] += floor - min(p[1] for p in self.fk(pose).values()); r['pos'] = pos
        return dict(pose, root=r)

    # -------------------------------------------------------------------------------------------- inverse kinematics
    def reach(self, pose, limb, target, bend=None, tol=.002):
        """Put a wrist or an ankle ('Lwrist', 'Rankle', ...) on a world point. Bones never stretch and limits are never passed.
        -> dict(ok, why, pose, miss): miss in metres. When ok is False the pose is the one given, unchanged."""
        side, end = limb[0], limb[1:]; top, mid = {'wrist': ('shoulder', 'elbow'), 'ankle': ('hip', 'knee')}[end]; leg = end == 'ankle'
        P, M = self.fk(pose, frames=True); base = M[PARENT[side + top]]; a = P[side + top]; target = np.asarray(target, float); l1, l2 = self.length(side + mid), self.length(limb)
        if bend is None: bend = M['pelvis' if leg else 'chest'] @ np.array([.15 * sign_of(side), .15, 1.] if leg else [.5 * sign_of(side), -.6, -.7])
        middle, hand, miss, *_ = FIG.ik(a, target, l1, l2, np.asarray(bend, float))          # the studio's one two-bone solver: it never stretches a bone
        if miss > tol: return dict(ok=False, pose=pose, miss=miss, why=f'{limb}: the target is {np.linalg.norm(target - a):.3f} m from the {top}; the limb reaches {abs(l1 - l2):.3f} to {l1 + l2:.3f} m')
        axis = unit(hand - a); arm = middle - a; nearest = ''
        for swivel in sorted(range(-180, 180, 5), key=abs):                                   # the bend side nearest the one asked for that the joints allow
            t = math.radians(swivel); bent = arm * math.cos(t) + np.cross(axis, arm) * math.sin(t) + axis * (axis @ arm) * (1 - math.cos(t))
            new = dict(pose); new[side + top], new[side + mid] = _limb(side + top, base, bent, hand - a - bent, leg)
            if 'pron' in pose.get(side + 'elbow', {}) and not leg: new[side + 'elbow']['pron'] = pose[side + 'elbow']['pron']
            wrong = [w for j in (side + top, side + mid) for w in _over(j, new[j])]
            if not wrong: got = float(np.linalg.norm(self.fk(new)[limb] - target)); wrong = [] if got <= 1.5 * tol else [f'the solve missed by {got:.4f} m']
            if not wrong: return dict(ok=True, pose=new, miss=got, why='')
            nearest = nearest or wrong[0]
        return dict(ok=False, pose=pose, miss=0., why=f'{limb}: the point is within reach, but no bend of the limb keeps every joint in range (nearest: {nearest})')


def _limb(top, base, upper, lower, leg):
    """movements of a ball joint and the hinge below it, from the two bone directions"""
    s = sign_of(top[0]); d = base.T @ unit(upper); flex, abd = math.degrees(math.atan2(d[2], -d[1])), math.degrees(math.asin(float(np.clip(s * d[0], -1, 1))))
    v = turn(top, dict(flex=flex, abd=abd)).T @ base.T @ unit(lower); bend = math.degrees(math.acos(float(np.clip(-v[1], -1, 1)))); way = -1 if leg else 1
    return dict(flex=flex, abd=abd, rot=-s * math.degrees(math.atan2(way * v[0], way * v[2])) if bend > .5 else 0.), dict(flex=bend)


def limit(joint, movement): return MOVES[joint if joint in GROUPS else kind_of(joint)][1][movement][3]


def _over(joint, angles):
    """what is outside its hard limit, in words"""
    out = []
    for name, v in angles.items():
        r = limit(joint, name)
        if r.kind != 'none' and not r.hard_lo - 1e-6 <= v <= r.hard_hi + 1e-6: out.append(f'{joint} {name} {v:.0f} degrees, possible {r.lo:g} to {r.hi:g}')
    return out


# ------------------------------------------------------------------------------------------------ building the file from the sheet
WIDTHS = ('upperarm', 'forearm', 'thigh', 'shin', 'neck', 'head', 'torso', 'pelvis', 'hand', 'finger', 'foot')         # torso, pelvis: front to back. hand: palm to back. foot: ankle joint to outside of the sole is in the offsets; this is its breadth


def seat_contact_problems(sheet):
    """Optional measured downward bearing geometry. Omitted means unsupported,
    not a guessed buttock patch. The rear-facing seat patch remains exactly
    as before; source calibration truth is separately owed by the sheet."""
    if 'seat_contact' not in sheet:return []
    q=sheet['seat_contact'];ws=sheet.get('widths');w=ws.get('pelvis') if isinstance(ws,dict) else None
    if not isinstance(q,dict) or set(q)!={'center_m','half_width_m','half_depth_m','evidence'}:return ['seat_contact needs exact measured local center, width/depth and source evidence']
    if not point(q['center_m'],3) or not number(q['half_width_m']) or not number(q['half_depth_m']) or min(q['half_width_m'],q['half_depth_m'])<=0 or not number(w) or w<=0:return ['seat_contact has invalid measured dimensions']
    x,y,z=q['center_m'];h=q['half_width_m'];d=q['half_depth_m']
    # Bearing plane may not intersect the already defined rounded pelvis.
    # Relative size only rejects foreign or impossible geometry; it is never
    # used to invent contact dimensions.
    if y>-.5*w+1e-6 or y< -w or abs(x)+h>2*w or abs(z)+d>2*w:return ['seat_contact contradicts calibrated pelvis geometry or is outside its local bounds']
    e=q['evidence']
    if not isinstance(e,dict) or set(e)!={'kind','source','sha256'} or e['kind'] not in ('synthetic','calibration') or not isinstance(e['source'],str) or not e['source'].strip() or not isinstance(e['sha256'],str) or len(e['sha256'])!=64 or any(c not in '0123456789abcdef' for c in e['sha256']):return ['seat_contact needs exact explicit calibration source identity and SHA256']
    if e['kind']=='synthetic' and sheet.get('fixture') is not True:return ['synthetic seat geometry allowed only for explicit fixture']
    return []

def foot_envelope_problems(sheet):
    """Optional calibrated collision envelope for rigid solid foot contact.

    Exact local capsule axes/radius, not a guessed shift of old proxy bones.
    Flat bearing patch and independent envelope both remain measured.
    """
    if 'foot_envelopes' not in sheet:return []
    Q=sheet['foot_envelopes'];W=sheet.get('widths') or {};O=sheet.get('offsets') or {}
    names={s+n for s in 'LR' for n in ('foot','toes')}
    if type(Q) is not dict or set(Q)!=names or not number(W.get('foot')) or W['foot']<=0:return ['foot_envelopes must cover each exact foot and toes']
    for name,v in Q.items():
        if type(v) is not dict or set(v)!={'a_m','b_m','radius_m','evidence'} or not point(v['a_m'],3) or not point(v['b_m'],3) or not number(v['radius_m']) or v['radius_m']<=0:return ['invalid calibrated material envelope '+name]
        a,b=np.asarray(v['a_m']),np.asarray(v['b_m']);r=v['radius_m'];s=name[0];toe=name.endswith('toes')
        if not point(O.get(s+'heel'),3) or not point(O.get(s+'ball'),3) or not point(O.get(s+'toe'),3):return ['material envelope missing exact skeletal offset']
        plane=0. if toe else min(O[s+'heel'][1],O[s+'ball'][1]);z0=0. if toe else O[s+'heel'][2];z1=O[s+'toe'][2] if toe else O[s+'ball'][2]
        if abs(2*r-W['foot'])>2e-6 or abs(min(a[1],b[1])-r-plane)>2e-6 or max(abs(a[0]),abs(b[0]))>2e-6 or min(a[2],b[2])<min(z0,z1)-r or max(a[2],b[2])>max(z0,z1)+r or np.linalg.norm(a-b)<1e-6:return ['calibrated material envelope contradicts width, sole plane or exact joint bounds '+name]
        e=v['evidence']
        if type(e) is not dict or set(e)!={'kind','source','sha256'} or e['kind'] not in ('synthetic','calibration') or not isinstance(e['source'],str) or not e['source'].strip() or not isinstance(e['sha256'],str) or len(e['sha256'])!=64 or any(c not in '0123456789abcdef' for c in e['sha256']):return ['foot envelope needs explicit calibration evidence '+name]
        if e['kind']=='synthetic' and sheet.get('fixture') is not True:return ['synthetic foot envelope allowed only for explicit fixture']
    return []

def ball_contact_problems(sheet):
    """Optional source-calibrated posterior ball bearing (heel-roll hinge).
    The legacy rectangular ball patch extends in front of its pivot. This
    explicit replacement never invents a smaller patch from the skeleton.
    """
    if 'ball_contacts' not in sheet:return []
    Q=sheet['ball_contacts'];W=sheet.get('widths') or {};O=sheet.get('offsets') or {}
    if type(Q) is not dict or set(Q)!={'L','R'} or not number(W.get('foot')) or W['foot']<=0:return ['ball_contacts exact bilateral measured geometry required']
    for side,q in Q.items():
        if type(q) is not dict or set(q)!={'center_m','half_width_m','half_length_m','evidence'} or not point(q['center_m'],3) or not number(q['half_width_m']) or not number(q['half_length_m']) or min(q['half_width_m'],q['half_length_m'])<=0:return ['invalid posterior ball bearing '+side]
        if not point(O.get(side+'heel'),3) or not point(O.get(side+'ball'),3):return ['posterior bearing lacks exact hinge/heel offset']
        h,b=O[side+'heel'],O[side+'ball'];x,y,z=q['center_m'];w,l=q['half_width_m'],q['half_length_m']
        if abs(y-min(h[1],b[1]))>2e-6 or abs(x)+w>W['foot']/2+2e-6 or z+l>b[2]+2e-6 or z-l<h[2]-2e-6 or z<b[2]-.4*(b[2]-h[2]):return ['posterior bearing crosses hinge, sole plane or measured foot bounds '+side]
        e=q['evidence']
        if type(e) is not dict or set(e)!={'kind','source','sha256'} or e['kind'] not in ('synthetic','calibration') or not isinstance(e['source'],str) or not e['source'].strip() or not isinstance(e['sha256'],str) or len(e['sha256'])!=64 or any(c not in '0123456789abcdef' for c in e['sha256']):return ['posterior ball bearing exact source calibration required '+side]
        if e['kind']=='synthetic' and sheet.get('fixture') is not True:return ['synthetic posterior ball bearing only for fixture']
    return []


def build(sheet, sheet_sha256, version=1):
    """character sheet data (character/sheet.py) -> skeleton-1 data. Lengths and radii are copied; none is made here."""
    bad=seat_contact_problems(sheet)+foot_envelope_problems(sheet)+ball_contact_problems(sheet)
    if bad:raise ValueError('; '.join(bad))
    joints = []
    for j in JOINTS:
        kind = kind_of(j); order, moves = _signs(j) if kind else ('', {})
        joints.append(dict(name=j, parent=PARENT[j], offset=[0., 0., 0.] if j == 'pelvis' else [float(v) for v in sheet['offsets'][j]], order=order,
                           dof={m: dict(axis=axis, sign=sign, **limit(j, m)._asdict()) for m, (axis, sign) in moves.items()}))
    parts, patches = _surfaces(sheet)
    return dict(format=FORMAT, version=version, species='human', topology=TOPOLOGY, basis='rh-yup-m', quaternion='wxyz', character=sheet['character'], fixture=bool(sheet.get('fixture')), height=float(sheet['height']),
                sheet=dict(id=sheet['id'], version=sheet['version'], sha256=sheet_sha256), joints=joints, parts=parts, patches=patches)


def _surfaces(sheet):
    """parts as rounded bones, and named patches on them, in the axes of the joint that carries them. Which share of a part a patch covers is an
    engineering choice; every size is a share of the sheet's own offsets and widths."""
    o = {j: np.array(sheet['offsets'][j], float) for j in JOINTS[1:]}; w = {k: float(v) for k, v in sheet['widths'].items()}; zero = np.zeros(3); parts, patches = {}, {}
    ls = lambda v: [round(float(x), 6) for x in v]
    def part(name, frame, a, b, width): parts[name] = dict(frame=frame, a=ls(a), b=ls(b), radius=round(width / 2, 6))
    def flat(name, part_, frame, center, normal, u, half_u, half_v):
        n = unit(normal); u = unit(np.array(u, float) - n * (np.array(u, float) @ n)); v = np.cross(n, u)
        patches[name] = dict(part=part_, frame=frame, center=ls(center), normal=ls(n), points=[ls(center + u * a * half_u + v * b * half_v) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    def faces(name, part_, frame, a, b, width):
        along = unit(b - a)
        for face, n in (('front', [0, 0, 1.]), ('back', [0, 0, -1.]), ('outer', [sign_of(name[0]), 0, 0.]), ('inner', [-sign_of(name[0]), 0, 0.])):
            n = unit(np.array(n) - along * (np.array(n) @ along)); flat(f'{name}_{face}', part_, frame, (a + b) / 2 + n * width / 2, n, along, np.linalg.norm(b - a) / 2, .35 * width)
    def disc(name, part_, frame, center, normal, width):
        n = unit(normal); u = unit(np.cross(n, [0, 1, 0])); v = np.cross(n, u); c = center + n * width / 2
        patches[name] = dict(part=part_, frame=frame, center=ls(c), normal=ls(n), points=[ls(c + .35 * width * (u * math.cos(t) + v * math.sin(t))) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)])
    front, up = np.array([0, 0, 1.]), np.array([0, 1., 0])
    part('head', 'head', zero, o['head_top'], w['head']); part('neck', 'neck', zero, o['head'], w['neck'])
    part('torso', 'chest', -(o['spine2'] + o['chest']), o['neck'], w['torso']); part('pelvis', 'pelvis', zero, o['spine1'], w['pelvis'])
    across = abs(o['Lclavicle'][0] + o['Lshoulder'][0]); seat = abs(o['Lhip'][0]); trunk = np.linalg.norm(o['neck'])
    flat('chest', 'torso', 'chest', o['neck'] * .3 + front * w['torso'] / 2, front, up, .5 * trunk, .7 * across); flat('upper_back', 'torso', 'chest', o['neck'] * .3 - front * w['torso'] / 2, -front, up, .6 * trunk, .7 * across)
    flat('belly', 'torso', 'chest', -o['chest'] * .5 + front * w['torso'] / 2, front, up, .5 * np.linalg.norm(o['chest']), .6 * across); flat('seat', 'pelvis', 'pelvis', -front * w['pelvis'] / 2, -front, up, .4 * w['pelvis'], 1.2 * seat)
    if 'seat_contact' in sheet:
        q=sheet['seat_contact'];flat('seat_bottom','pelvis','pelvis',np.array(q['center_m']),-up,[1.,0.,0.],q['half_width_m'],q['half_depth_m'])
        patches['seat_bottom']['evidence']=dict(q['evidence'])
    for name, n in (('head_front', front), ('head_back', -front)): disc(name, 'head', 'head', o['head_top'] * .5, n, w['head'])
    for s in 'LR':
        out = np.array([sign_of(s), 0, 0.]); P = lambda n: s + n
        for name, frame, end in (('upperarm', 'shoulder', 'elbow'), ('forearm', 'elbow', 'wrist'), ('thigh', 'hip', 'knee'), ('shin', 'knee', 'ankle')):
            part(P(name), P(frame), zero, o[P(end)], w[name]); faces(P(name), P(name), P(frame), o[P(end)] * .15, o[P(end)] * .85, w[name])
        faces(P('wrist_ring'), P('forearm'), P('elbow'), o[P('wrist')] * .88, o[P('wrist')] * .99, w['forearm'])
        disc(P('shoulder'), P('upperarm'), P('shoulder'), zero, out, w['upperarm']); disc(P('elbow'), P('forearm'), P('elbow'), zero, -front, w['forearm'])
        disc(P('hip'), P('thigh'), P('hip'), zero, out, w['thigh']); disc(P('knee'), P('shin'), P('knee'), zero, front, w['shin'])
        hand, row = o[P('hand')], o[P('index1')] - o[P('little1')]; part(P('hand'), P('wrist'), zero, hand, w['hand'])
        for name, n in (('palm', -out), ('back_of_hand', out)): flat(P(name), P('hand'), P('wrist'), hand * .55 + n * w['hand'] / 2, n, hand, .4 * np.linalg.norm(hand), .5 * np.linalg.norm(row))
        for f in FINGERS:
            for n in (1, 2, 3): part(P(f'{f}{n}'), P(f'{f}{n}'), zero, o[P(f'{f}{n+1}')], w['finger'])
            tip = o[P(f + '4')]; _, moves = _signs(P(f + '3')); axis, sign = moves['flex']; closes = unit(np.cross(sign * np.eye(3)['xyz'.index(axis)], tip))          # the side the last joint closes toward is the pad
            flat(P(f + '_pad'), P(f + '3'), P(f + '3'), tip * .55 + closes * w['finger'] / 2, closes, tip, .4 * np.linalg.norm(tip), .4 * w['finger'])
        heel, ball, toe = o[P('heel')], o[P('ball')], o[P('toe')]; part(P('foot'), P('ankle'), heel, ball, w['foot']); part(P('toes'), P('ball'), zero, toe, w['foot'])
        if 'foot_envelopes' in sheet:
            for n in ('foot','toes'):
                m=sheet['foot_envelopes'][P(n)];parts[P(n)].update(a=ls(m['a_m']),b=ls(m['b_m']),radius=round(m['radius_m'],6),material_envelope_evidence=dict(m['evidence']))
        floor = lambda v: np.array([v[0], min(heel[1], ball[1]), v[2]]); long = ball - heel; size = np.linalg.norm(long)          # heel and ball joints mark the underside of the sole
        flat(P('heel'), P('foot'), P('ankle'), floor(heel + long * .1), -up, front, .15 * size, .35 * w['foot']); flat(P('ball'), P('foot'), P('ankle'), floor(ball), -up, front, .15 * size, .5 * w['foot'])
        if 'ball_contacts' in sheet:
            m=sheet['ball_contacts'][s];flat(P('ball'),P('foot'),P('ankle'),np.array(m['center_m']),-up,front,m['half_length_m'],m['half_width_m']);patches[P('ball')]['bearing_calibration_evidence']=dict(m['evidence'])
        flat(P('sole'), P('foot'), P('ankle'), floor(heel + long * .5), -up, front, .5 * size, .4 * w['foot']); flat(P('toe'), P('toes'), P('ball'), toe * .6, -up, toe, .4 * np.linalg.norm(toe), .45 * w['foot'])
    return parts, patches


def save(data, path):
    """write a skeleton file; -> its SHA-256, what motion and pictures bind to"""
    Path(path).write_text(json.dumps(data, indent=1, sort_keys=True) + '\n'); return sha_file(path)
def load(path, sha256=None):
    if sha256 and sha_file(path) != sha256: raise ValueError('the skeleton file is not the one named (SHA-256 differs)')
    return Skeleton(json.loads(Path(path).read_text()))


def offset_problems(offsets, height):
    if not isinstance(offsets, dict): return ['no joint offsets']
    if not (number(height) and height > 0): return ['no standing height']
    bad = [j for j in JOINTS[1:] if not point(offsets.get(j), 3)]
    if bad: return [f'no offset for {", ".join(bad[:6])}' + (f' and {len(bad)-6} more' if len(bad) > 6 else '')]
    P = [f'unknown joint {j}' for j in sorted(set(offsets) - set(JOINTS[1:]))[:6]]
    P += [f'{j} has no length: it sits on its parent' for j in JOINTS[1:] if np.linalg.norm(offsets[j]) < 1e-4 * height]
    for s, side in (('L', 'left'), ('R', 'right')):
        for chain in (('clavicle', 'shoulder'), ('hip',)):
            across = sum(offsets[s + j][0] for j in chain)
            if across * sign_of(s) <= 0: P.append(f"the {s} {chain[-1]} is not on the character's own {side} (x is {across:+.3f} m, + is left)")
        if offsets[s + 'thumb1'][2] <= offsets[s + 'little1'][2]: P.append(f'{s} thumb is on the little finger side in the rest stance')
    return P


def problems(data):
    """why this skeleton file cannot be used; empty when it can"""
    if not isinstance(data, dict) or data.get('format') != FORMAT: return [f'it is not {FORMAT} data']
    for k, v in (('species', 'human'), ('topology', TOPOLOGY), ('basis', 'rh-yup-m'), ('quaternion', 'wxyz')):
        if data.get(k) != v: return [f'{k} is {data.get(k)!r}; only {v} is known here']
    if not (isinstance(data.get('version'), int) and data['version'] >= 1): return ['it carries no version']
    if not (isinstance(data.get('character'), str) and data['character']): return ['it names no character']
    if not isinstance(data.get('fixture'), bool): return ['fixture must be stated']
    s = data.get('sheet')
    if not (isinstance(s, dict) and s.get('id') and s.get('sha256')): return ['it does not say which character sheet its proportions came from']
    J = data.get('joints')
    if not (isinstance(J, list) and all(isinstance(j, dict) for j in J) and [j.get('name') for j in J] == list(JOINTS)): return [f'the joints are not those of {TOPOLOGY}, in its order']
    P = offset_problems({j['name']: j.get('offset') for j in J[1:]}, data.get('height'))
    for j in J:
        kind = kind_of(j['name']); order, moves = _signs(j['name']) if kind else ('', {})
        if j.get('parent') != PARENT[j['name']]: P.append(f"{j['name']} hangs from {j.get('parent')}, not {PARENT[j['name']]}")
        if j.get('order') != order or j.get('dof') != {m: dict(axis=a, sign=g, **limit(j['name'], m)._asdict()) for m, (a, g) in moves.items()}: P.append(f"{j['name']}: its axes or limits are not the trusted ones")
    if not (isinstance(data.get('patches'), dict) and isinstance(data.get('parts'), dict)): return P + ['no parts or no patches']
    want = PATCHES - set(data['patches'])
    if want: P.append(f'no patch {", ".join(sorted(want)[:6])}')
    for n, q in data['patches'].items():
        if q.get('part') not in data['parts'] or q.get('frame') != data['parts'][q['part']]['frame'] or not _outline_ok(q): P.append(f'patch {n} is not a flat closed outline with a normal, moved by the part that owns it')
    if 'seat_bottom' in data['patches']:
        q=data['patches']['seat_bottom'];pel=data['parts'].get('pelvis',{})
        if q.get('part')!='pelvis' or q.get('frame')!='pelvis' or q.get('normal')!=[0.,-1.,0.] or not _outline_ok(q) or not number(pel.get('radius')):
            P.append('seat_bottom is not a calibrated downward pelvis bearing patch')
        else:
            pts=np.asarray(q['points'],float);d=np.ptp(pts,axis=0)/2
            P+=seat_contact_problems(dict(fixture=data['fixture'],widths={'pelvis':2*pel['radius']},seat_contact=dict(center_m=q['center'],half_width_m=float(d[0]),half_depth_m=float(d[2]),evidence=q.get('evidence'))))
    env={}
    for s in 'LR':
        for n in ('foot','toes'):
            name=s+n;part=data['parts'].get(name,{})
            if 'material_envelope_evidence' in part:env[name]=dict(a_m=part.get('a'),b_m=part.get('b'),radius_m=part.get('radius'),evidence=part['material_envelope_evidence'])
    if env:
        widths={'foot':2*env.get('Lfoot',{}).get('radius_m',0.)} if number(env.get('Lfoot',{}).get('radius_m')) else {}
        P+=foot_envelope_problems(dict(fixture=data['fixture'],widths=widths,offsets={j['name']:j['offset'] for j in J[1:]},foot_envelopes=env))
    balls={}
    for side in 'LR':
        q=data['patches'].get(side+'ball',{})
        if 'bearing_calibration_evidence' in q:
            if q.get('frame')!=side+'ankle' or q.get('part')!=side+'foot' or q.get('normal')!=[0.,-1.,0.] or not _outline_ok(q):
                P.append('invalid calibrated posterior ball material patch '+side);continue
            pts=np.asarray(q['points']);d=np.ptp(pts,axis=0)/2
            balls[side]=dict(center_m=q['center'],half_width_m=float(d[0]),half_length_m=float(d[2]),evidence=q['bearing_calibration_evidence'])
    if balls:
        part=data['parts'].get('Lfoot',{});widths={'foot':2*part['radius']} if number(part.get('radius')) else {}
        P+=ball_contact_problems(dict(fixture=data['fixture'],widths=widths,offsets={j['name']:j['offset'] for j in J[1:]},ball_contacts=balls))
    return P


_FACED = ('wrist_ring', 'forearm', 'upperarm', 'thigh', 'shin')
PATCHES = {s + n for s in 'LR' for n in ('palm', 'back_of_hand', 'shoulder', 'elbow', 'hip', 'knee', 'heel', 'ball', 'toe', 'sole') + tuple(f + '_pad' for f in FINGERS) + tuple(f'{l}_{f}' for l in _FACED for f in ('front', 'back', 'outer', 'inner'))} | {'chest', 'upper_back', 'belly', 'seat', 'head_front', 'head_back'}


def _outline_ok(q):
    """at least three points, in one plane with the centre, wound round a unit normal, convex"""
    if not (point(q.get('center'), 3) and point(q.get('normal'), 3) and isinstance(q.get('points'), list) and len(q['points']) >= 3 and all(point(v, 3) for v in q['points'])): return False
    n = np.array(q['normal'], float); P = np.array(q['points'], float) - np.array(q['center'], float); size = np.abs(P).max(); edges = np.roll(P, -1, 0) - P
    turns = np.cross(edges, np.roll(edges, -1, 0)) @ n
    return abs(np.linalg.norm(n) - 1) < 1e-3 and size > 0 and bool((np.abs(P @ n) < 1e-3 * size + 2e-6).all()) and bool((turns > 0).all() or (turns < 0).all())


# ------------------------------------------------------------------------------------------------ the gate
# All of these are ENGINEERING tolerances: chosen here, for the reason given, and taken from no study. (value, unit, reason)
TOLERANCES = {
    'LEN_TOL': (.005, 'share of the bone', 'a posed bone against its own rest length. These are numbers and not a drawing, so only rounding of stored positions is allowed for'),
    'FK_TOL': (.001, 'metre', 'a stored joint against the one its rotations give. Contract 2.1 sets 1 mm; it too is an engineering figure, for rounding'),
    'OFF_AXIS': (1., 'degree', 'turning about an axis the joint does not have. The right amount is none; one degree absorbs rounded quaternions'),
    'SOCKET': (.5, 'share of the rest distance', 'left and right sockets closer than half their rest distance are taken for one shared point. Shrugging and leaning keep them well above it; not measured on people'),
    'REST': (.5, 'degree', 'a movement this near to rest is no movement. Rounding'),
}
LEN_TOL, FK_TOL, OFF_AXIS, SOCKET, REST = (v[0] for v in TOLERANCES.values())
WANT = {
    'SKL-01': 'the skeleton has every joint, patch and trusted limit, with separate left and right sockets on their own sides, and every length, part, radius, frame and patch is the one its own character sheet gives',
    'SKL-02': 'every joint movement of the pose is inside its limits, about axes the joint has',
    'SKL-03': 'every bone of the posed body has its rest length, and the stored joints are where the stored rotations put them',
    'SKL-04': 'measured from the joint positions: elbows, knees and hips inside the reference chart, no knee bent backwards',
    'SKL-05': 'measured from the joint positions: left and right shoulders, hips and hands are on their own sides, sockets apart, thumbs on the index side',
}


FROM_SHEET = ('sheet', 'character', 'height', 'offsets', 'parts', 'patches')


def _alike(a, b):
    """the same data, numbers to a micrometre"""
    if number(a) and number(b): return abs(a - b) <= 1e-6
    if isinstance(a, dict) and isinstance(b, dict): return set(a) == set(b) and all(_alike(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)): return len(a) == len(b) and all(map(_alike, a, b))
    return type(a) == type(b) and a == b


def check_build(data, sheet=None, sheet_sha256=None):
    """SKL-01. sheet: the character sheet's data as it is now, and its SHA-256. The skeleton is built again from it and compared: a body that is
    sound in itself but belongs to another sheet fails. Without the sheet that half is NEEDS REVIEW."""
    wrong = problems(data); who = str(data.get('character', '?')) if isinstance(data, dict) else '?'; s = Tally('SKL-01', who, WANT['SKL-01'], JOINTS + FROM_SHEET, 'joint or field')
    if wrong: s.bad('joints', '; '.join(wrong)[:400]); return s.out
    for j in JOINTS: s.ok(j)
    if sheet is None or not sheet_sha256: [s.ask(k, 'the character sheet was not given, so this was not compared with it') for k in FROM_SHEET]; return s.close(f'{len(JOINTS)} joints sound in themselves')
    want = build(sheet, sheet_sha256, data['version']); offsets_ = lambda d: {j['name']: j['offset'] for j in d['joints']}
    for k in FROM_SHEET:
        a, b = (offsets_(data), offsets_(want)) if k == 'offsets' else (data[k], want[k])
        if _alike(a, b): s.ok(k); continue
        which = sorted(n for n in set(a) | set(b) if not _alike(a.get(n), b.get(n))) if isinstance(a, dict) else []
        s.bad(k, f'not what sheet {sheet["id"]} gives' + (f': {", ".join(which[:6])}' + (f' and {len(which) - 6} more' if len(which) > 6 else '') if which else f': {a} here, {b} there'))
    return s.close(f"{len(JOINTS)} joints, {len(data['parts'])} parts and {len(data['patches'])} patches as sheet {data['sheet']['id']} gives them")


def stamp_build(data, sha, sheet=None, sheet_sha256=None, **at):
    return stamp(check_build(data, sheet, sheet_sha256), 'skeleton file', sha, 'character/skeleton.py', VERSION, 'skeleton file', artifact_version=data.get('version', 0), parents=[data.get('sheet', {}).get('sha256'), sheet_sha256], **at)


def check_pose(skel, pose):
    """SKL-02 on movements in degrees. The columns (spine, neck) are judged on their sum: that is what the chart gives.
    A movement inside a provisional limit is NEEDS REVIEW with evidence kind "proxy", never PASS; outside it is FAIL."""
    total = {}
    for j, a in pose.items():
        if j == 'root': continue
        for name, v in a.items(): key = (next((g for g, m in GROUPS.items() if j in m), j), name); total[key] = total.get(key, 0) + v
    s = Tally('SKL-02', skel.character, WANT['SKL-02'], [f'{j} {m}' for j, m in total] or ['rest stance'], 'joint movement')
    for (j, name), v in sorted(total.items()):
        r = limit(j, name); e = f'{j} {name}'; text = f'{v:.1f} degrees'
        if not number(v): s.bad(e, 'not a number')
        elif r.kind == 'none':
            if abs(v) > REST: s.ask(e, f'{text}: no source gives a limit for this movement')
            else: s.ok(e)
        elif name == 'flex' and j[1:] == 'shoulder' and v < r.lo and abs(total.get((j, 'abd'), 0)) > 60: s.ask(e, f'{text}: the arm lies near the side axis, where forward and back cannot be told apart')
        elif not r.hard_lo - 1e-6 <= v <= r.hard_hi + 1e-6: s.bad(e, f'{text}, possible {r.lo:g} to {r.hi:g} ({r.kind}: {r.source})')
        elif not r.lo - 1e-6 <= v <= r.hi + 1e-6: s.ask(e, f'{text} is a stretch: past {r.lo:g} to {r.hi:g} but under the hard limit ({r.source})')
        elif r.kind == 'provisional' and abs(v) > REST: s.ask(e, f'{text}: inside {r.lo:g} to {r.hi:g}, but that is a provisional engineering limit with no source behind it', 'proxy')
        else: s.ok(e)
    if not total: s.ok('rest stance')
    return s.close(f'{len(total)} movements inside the chart or at rest; joints not named are at rest')


def check_local(skel, root, local, joints=None):
    """SKL-02 and the stored-joints half of SKL-03 on a motion-3 sample: rotations about real axes, inside limits, and joints that agree with them"""
    who = skel.character
    try: P = skel.fk_local(root, local)
    except (ValueError, KeyError, TypeError) as x: return [finding(r, 'FAIL', who, WANT[r], f'the rotations cannot be used: {x}', ['rotations'], unit='joint') for r in ('SKL-02', 'SKL-03')]
    pose, out = {}, []
    for j, q in local.items():
        a, off = movements(j, from_quaternion(q))
        if off > OFF_AXIS: out.append(finding('SKL-02', 'FAIL', f'{who}|{j}', WANT['SKL-02'], f'turned {off:.0f} degrees about an axis this joint does not have', [j], unit='joint movement'))
        if a: pose[j] = a
    out += check_pose(skel, pose)
    if joints is None: return out
    s = Tally('SKL-03', who, WANT['SKL-03'], JOINTS, 'joint')
    for j in JOINTS:
        if not point(joints.get(j), 3): s.bad(j, 'no stored position')
        elif np.linalg.norm(P[j] - np.array(joints[j], float)) > FK_TOL: s.bad(j, f'stored {np.linalg.norm(P[j] - np.array(joints[j], float)):.3f} m from where the rotations put it')
        else: s.ok(j)
    return out + s.close('stored joints agree with the rotations')


def facing_of(root): return from_quaternion(root['q']) @ np.array([0, 0, 1.])


def _old_names(J, facing):
    """the joint names grey3d/joint_check.py reads"""
    o = {'hip': J['pelvis'], 'neck': J['neck'], 'chestf': facing}
    for s in 'LR': o.update({s + a: J[s + b] for a, b in (('hip', 'hip'), ('knee', 'knee'), ('ankle', 'ankle'), ('sh', 'shoulder'), ('elbow', 'elbow'), ('hand', 'wrist'))})
    return {k: [float(x) for x in v] for k, v in o.items()}


def knee_sign(J, s):
    """signed knee bend from positions: + folds back. The foot says which way the shin faces, so a wrong knee is caught at any bend, not only past 25 degrees."""
    shin = unit(J[s + 'ankle'] - J[s + 'knee']); foot = J[s + 'ball'] - J[s + 'heel']; front = foot - shin * (foot @ shin)
    if np.linalg.norm(front) < .25 * np.linalg.norm(foot): return None
    thigh = unit(J[s + 'knee'] - J[s + 'hip']); return angle(thigh, shin) * (1 if thigh @ unit(front) > 0 else -1)


def check_joints(skel, joints, facing):
    """SKL-03, 04, 05 on joint positions alone. facing: the way the pelvis faces, a world direction (facing_of(root))."""
    who = skel.character; miss = [j for j in JOINTS if not point(joints.get(j), 3)]
    if miss: return [finding(r, 'FAIL', who, WANT[r], f'no position for {", ".join(miss[:6])}' + (f' and {len(miss)-6} more' if len(miss) > 6 else ''), miss, unit='joint') for r in ('SKL-03', 'SKL-04', 'SKL-05')]
    J = {j: np.array(joints[j], float) for j in JOINTS}
    return guarded('SKL-03', who, WANT['SKL-03'], _lengths, skel, J) + guarded('SKL-04', who, WANT['SKL-04'], _bends, skel, J, facing) + guarded('SKL-05', who, WANT['SKL-05'], _sides, skel, J, facing)


def _lengths(skel, J):
    s = Tally('SKL-03', skel.character, WANT['SKL-03'], [f'{PARENT[j]}-{j}' for j in JOINTS[1:]], 'bone')
    for j in JOINTS[1:]:
        r = float(np.linalg.norm(J[j] - J[PARENT[j]])) / skel.length(j); e = f'{PARENT[j]}-{j}'
        if abs(r - 1) > LEN_TOL: s.bad(e, f'{r:.3f} times its rest length')
        else: s.ok(e)
    return s.close(f'all {len(JOINTS) - 1} bones within {LEN_TOL:.1%}')


def _facing(J, facing):
    """(spine line, facing squared to it), or None when facing is missing or lies along it"""
    if not point(facing, 3): return None
    up = unit(J['neck'] - J['pelvis']); q = unit(facing); q = q - up * (q @ up)
    return (up, unit(q)) if np.linalg.norm(q) > .3 else None


BENDS = [f'{s} {n}' for s in 'LR' for n in ('knee', 'hip', 'elbow', 'knee side')]


def _bends(skel, J, facing):
    s = Tally('SKL-04', skel.character, WANT['SKL-04'], BENDS, 'joint measure')
    if _facing(J, facing) is None: return [finding('SKL-04', 'NEEDS REVIEW', skel.character, WANT['SKL-04'], 'the facing direction is missing or runs along the spine, so forward is not known', [], BENDS, 'joint measure')]
    seen = JC.measure(_old_names(J, facing))
    for side in 'LR':
        for n in ('knee', 'hip', 'elbow'):
            kind, a = seen[f'{side} {n}']; e = f'{side} {n}'
            if a > JC.HARD[kind]: s.bad(e, f'{kind} {a:.0f} degrees, hard limit {JC.HARD[kind]}')
            elif a > JC.CHART[kind] + 1e-6: s.ask(e, f'{kind} {a:.0f} degrees, a stretch past the chart {JC.CHART[kind]}')
            else: s.ok(e)
        k = knee_sign(J, side); e = f'{side} knee side'
        if f'{side} knee way' in seen: s.bad(e, f"bent {seen[f'{side} knee way'][1]:.0f} degrees the wrong way (joint_check)")
        elif k is None: s.ask(e, 'the foot runs along the shin, so the knee side cannot be told')
        elif k < -JC.HARD['knee_wrong_way'] - .5: s.bad(e, f'bent {-k:.0f} degrees backwards')
        else: s.ok(e)
    return s.close(f'{len(BENDS)} joint measures inside the chart')


def hand_side(J, s):
    """which hand this is, from positions alone: 'L', 'R', or '' when it cannot be told. Fingers and thumb lie to the palm side of the knuckle plane."""
    w = J[s + 'wrist']; n = unit(np.cross(J[s + 'index1'] - w, J[s + 'little1'] - w)); span = np.linalg.norm(J[s + 'index1'] - J[s + 'little1'])
    lean = sum(float((J[f'{s}{f}4'] - J[f'{s}{f}1']) @ n) for f in FINGERS) + float((J[s + 'thumb1'] - w) @ n)
    return '' if abs(lean) < .1 * span else ('R' if lean > 0 else 'L')


def _sides(skel, J, facing):
    s = Tally('SKL-05', skel.character, WANT['SKL-05'], ['shoulders', 'hips', 'L thumb', 'R thumb', 'L hand', 'R hand'], 'pair'); frame = _facing(J, facing)
    if frame is None: return [finding('SKL-05', 'NEEDS REVIEW', skel.character, WANT['SKL-05'], 'the facing direction is missing or runs along the spine, so left and right are not known', [], s.need, 'pair')]
    left = np.cross(*frame)
    for a, chain in (('shoulder', ('clavicle', 'shoulder')), ('hip', ('hip',))):
        d = J['L' + a] - J['R' + a]; rest = sum(abs(skel.offset[k + j][0]) for k in 'LR' for j in chain)
        if np.linalg.norm(d) < SOCKET * rest: s.bad(a + 's', f'the two sockets are {np.linalg.norm(d):.3f} m apart; at rest {rest:.3f} m. One shared point is not two joints')
        elif d @ left <= 0: s.bad(a + 's', f'left and right are swapped for the way the body faces ({-(d @ left):.3f} m the wrong way)')
        else: s.ok(a + 's')
    for k in 'LR':
        t = J[k + 'thumb2']; side = hand_side(J, k)
        if np.linalg.norm(t - J[k + 'little1']) <= np.linalg.norm(t - J[k + 'index1']): s.bad(k + ' thumb', 'the thumb is on the little finger side')
        else: s.ok(k + ' thumb')
        if not side: s.ask(k + ' hand', 'the hand is flat, so left and right hand cannot be told apart from its points')
        elif side != k: s.bad(k + ' hand', f"it is built as a {'left' if side == 'L' else 'right'} hand")
        else: s.ok(k + ' hand')
    return s.close('shoulders, hips, thumbs and hands on their own sides')


_T = 'f2_character:'; _OK = [_T + 'poses in range']
def _r(id, inputs, unit_, tol, src, controls, faults): return register(id, WANT[id], 'every character' if id == 'SKL-01' else 'every character in every sample', inputs, unit_, tol, src, controls, [_T + f for f in faults])
REGISTRY = [
    _r('SKL-01', ['skeleton-1'], 'joint or field', 1e-6, 'engineering: rounding of stored numbers', [_T + 'skeleton bodies'], ['skeleton of another body', 'skeleton radius changed', 'skeleton one shoulder point for both sides', 'skeleton limits loosened']),
    _r('SKL-02', ['skeleton-1', 'motion-3'], 'joint movement', dict(limits='per joint, MOVES', off_axis_degrees=OFF_AXIS, rest_degrees=REST), 'chart: joint_check.py and species.json unchanged, artistic. provisional: engineering limits with no source read, inside them NEEDS REVIEW. clavicle and finger spread: no number. off axis and rest: engineering, rounding', [_T + 'pose inside the chart'], ['pose inside a provisional limit only', 'pose knee backwards', 'pose finger backwards', 'pose unsourced movement', 'local knee turned sideways']),
    _r('SKL-03', ['skeleton-1', 'motion-3'], 'bone', dict(length=LEN_TOL, metres=FK_TOL), 'engineering: rounding of stored numbers only (TOLERANCES)', _OK, ['joints forearm stretched', 'local joints disagree with rotations']),
    _r('SKL-04', ['motion-3'], 'joint measure', 'joint_check.py CHART and HARD', 'grey3d/joint_check.py unchanged', _OK, ['joints knee backwards', 'joints knee a little backwards']),
    _r('SKL-05', ['skeleton-1', 'motion-3'], 'pair', dict(socket_share=SOCKET), 'engineering (TOLERANCES)', _OK, ['joints one shoulder point', 'joints sides swapped', 'joints thumb reversed', 'joints wrong hand']),
]
