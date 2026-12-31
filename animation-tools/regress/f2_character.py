"""F2 CHARACTER SUITE: skeleton, model sheet, assembled character, articulation.      python3 regress/f2_character.py [words of a test name]
Exit 1 if any case fails. Needs this repository, numpy, cv2 and ssh-keygen (throwaway keys). No network, no stored pictures.

Everything is made up when the suite runs, in a temporary folder that is removed: two plain-shape mannequins (character/fixture.py). Where a
case needs an approved sheet or a review, it is signed with a key made for this run, and the fixture mark is taken off that temporary copy only.

A planted fault counts as caught only when the rule it is meant for gives no FAIL on the same scene without the fault and FAILs with it, and the
finding names the right part. The other rules that newly fail are printed, so a fault that trips the wrong rule shows."""
import atexit, copy, json, os, shutil, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'character'), str(R / 'regress')]
import articulation as AR, assembly as AS, common as CM, fixture as X, keys, parts as PT, sheet as SH, skeleton as SK
cv2.setNumThreads(1)
T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True); TRUST, PEOPLE = keys.make(T / 'people', dict(owner='owner', reviewer='reviewer', stranger=None)); OWNER, REVIEWER = PEOPLE['owner'], PEOPLE['reviewer']
ONLY = ' '.join(sys.argv[1:]); CASES = []; START = time.time()


def case(name):
    """register a test: the function returns (ok, what was seen)"""
    def keep(fn): CASES.append((name, fn)); return fn
    return keep


def fails(F): return {f['rule'] for f in F if f['verdict'] == 'FAIL'}
def says(F, rule, want='FAIL', entity=''): return next((f for f in F if f['rule'] == rule and f['verdict'] == want and entity in f['entity'] + ' ' + f['observed']), None)
def short(f): return f"{f['rule']} {f['entity'].split('|', 1)[-1]}: {f['observed'][:170]}" if f else 'no such finding'


def caught(base, F, rule, entity=''):
    f = says(F, rule, 'FAIL', entity); new = sorted(fails(F) - fails(base))
    return rule not in fails(base) and f is not None, f"{short(f)}  [newly failing: {', '.join(new) or 'none'}]"


# ------------------------------------------------------------------------------------------------ bodies and scenes
class Body:
    def __init__(self, name):
        self.path = X.write_sheet(T / name, name, OWNER); self.sheet = json.loads(self.path.read_text()); self.sheet_sha = CM.sha_file(self.path); self.file = T / f'{name}-skeleton.json'
        self.sha = SK.save(SK.build(self.sheet, self.sheet_sha), self.file); self.skel = SK.load(self.file, self.sha); self.who = self.sheet['character']


class Scene:
    """one body, one pose, one camera, painted correctly. Faults change `layers`, the evidence or what the caller says."""
    def __init__(self, body, pose, yaw, rise=0., size=X.SIZE):
        self.b = body; H = body.skel.height; self.pose = body.skel.grounded(dict(pose, root=dict(yaw=yaw))); self.P, self.M = body.skel.fk(self.pose, frames=True); self.cam = X.camera((0, H / 2, 0), H, 5 * H, rise=rise, size=size); self.C = CM.Camera(self.cam)
        self.facing = SK.root_matrix(yaw) @ np.array([0, 0, 1.]); self.now = dict(motion=CM.sha_data(self.pose), skeleton=body.sha, camera=CM.sha_data(self.cam), plan='4' * 64, sheet=body.sheet_sha, layers=[dict(id='body', version=1, sha256='5' * 64)]); self.when = dict(shot='test', frame=0, i=0, fps=[24, 1])
        self.base = self.run()
    def paint(self, **kw): return X.paint(self.b.skel, self.b.sheet, self.P, self.M, self.cam, **kw)
    def draw(self, layers, folder, nearer=(), source='observer', picture=None):
        img, shows = X.compose(layers, nearer)
        if picture: img = picture(img, shows)
        return X.evidence(folder, self.b.skel, self.b.sheet, self.b.who, self.P, self.cam, layers, img, shows, self.now, self.when, source)
    def run(self, layers=None, edit=None, now=None, joints=None, camera=None, reviews=(), folder=None, **kw):
        """layers: a function that changes the painted parts, or the parts. edit: a function that changes the evidence (ev, folder)"""
        L = self.paint() if not isinstance(layers, dict) else layers
        if callable(layers): layers(L)
        d = Path(folder or tempfile.mkdtemp(dir=T)); ev = self.draw(L, d, **kw)
        if edit: edit(ev, d)
        return AS.judge(ev, d, self.b.skel, joints or self.P, camera or self.cam, self.b.sheet, self.b.who, self.facing, dict(self.now, **(now or {})), reviews, TRUST, self.when)


TALL, SMALL = Body('tall'), Body('small')
SPREAD = dict(AR.STAND); HANG = AR.two(shoulder=dict(abd=5), elbow=dict(flex=4))
_scenes = {}
def scene(body, pose, yaw, rise=0.):
    k = body.who, json.dumps(pose), yaw, rise
    if k not in _scenes: _scenes[k] = Scene(body, pose, yaw, rise)
    return _scenes[k]
def front(body=TALL): return scene(body, SPREAD, 0, 15)
def near(body=TALL): return scene(body, HANG, 60)
def row(ev, side, name, where='observed'): return next((p for p in ev[where]['parts'] if p['id'].endswith(f'.{side}.{name}')), None)


# ------------------------------------------------------------------------------------------------ skeleton
@case('skeleton bodies')
def _():
    F = [f for b in (TALL, SMALL) for f in SK.check_build(b.skel.data)]; d = TALL.skel.data; thigh = TALL.skel.length('Lknee') / TALL.skel.height, SMALL.skel.length('Lknee') / SMALL.skel.height
    return CM.verdict(F) == 'PASS' and abs(thigh[0] - thigh[1]) > .02 and d['version'] == 1, f"two bodies, thigh {thigh[0]:.3f} and {thigh[1]:.3f} of height; {len(d['joints'])} joints, {len(d['patches'])} patches"


@case('skeleton rotations go there and back')
def _():
    rng = np.random.default_rng(3); worst = 0
    for j in SK.JOINTS[1:]:
        kind = SK.kind_of(j)
        if not kind: continue
        a = {m: float(rng.uniform(-60, 60)) for m in SK.MOVES[kind][1]}; q = SK.to_quaternion(SK.turn(j, a)); back, off = SK.movements(j, SK.from_quaternion([-v for v in q])); worst = max(worst, off, *(abs(back[m] - a[m]) for m in a))
    return worst < 1e-5, f'degrees to quaternion, sign flipped, back to degrees: off by at most {worst:.1e} degrees'


@case('skeleton patches ride with their part')
def _():
    out = []
    for b in (TALL, SMALL):
        P, M = b.skel.fk(dict(root=dict(yaw=40), Rshoulder=dict(flex=70), Relbow=dict(flex=50)), frames=True); q = b.skel.patch('Rpalm', P, M); to_thumb = P['Rthumb2'] - P['Rwrist']; along = P['Rhand'] - P['Rwrist']
        out += [float(np.cross(CM.unit(to_thumb), CM.unit(along)) @ q['normal']), abs(float(CM.unit(along) @ q['normal']))]
        rest, _ = b.skel.fk(frames=True), 0; out.append(-1. if b.skel.patch('Lheel', *rest)['normal'][1] > -.999 else 1.)
    return all(v > .3 for v in out[0::3]) and all(v < 1e-3 for v in out[1::3]) and all(v > 0 for v in out[2::3]), 'right palm faces the palm side in a bent, turned arm; soles face down at rest; both bodies'


@case('skeleton one shoulder point for both sides')
def _():
    d = copy.deepcopy(TALL.skel.data)
    for j in d['joints']:
        if j['name'][1:] in ('clavicle', 'shoulder'): j['offset'][0] = 0.
    F = SK.check_build(d); return caught(SK.check_build(TALL.skel.data), F, 'SKL-01', 'shoulder')


@case('skeleton limits loosened')
def _():
    d = copy.deepcopy(TALL.skel.data); next(j for j in d['joints'] if j['name'] == 'Rknee')['dof']['flex']['hard_lo'] = -40; return caught(SK.check_build(TALL.skel.data), SK.check_build(d), 'SKL-01', 'Rknee')


@case('skeleton limits are never looser than the reference chart')
def _():
    import joint_check as JC
    r = {n: SK.limit(j, 'flex') for n, j in (('knee', 'Lknee'), ('elbow', 'Lelbow'), ('shoulder', 'Lshoulder'), ('hip', 'Lhip'))}
    ok = r['knee'].hard_hi <= JC.HARD['knee'] and r['elbow'].hard_hi <= JC.HARD['elbow'] and r['shoulder'].hard_hi <= JC.HARD['shoulder_flexion'] and r['hip'].hard_hi <= JC.HARD['hip_flexion'] and -r['knee'].hard_lo <= JC.HARD['knee_wrong_way']
    return ok, 'knee, elbow, shoulder and hip flexion at or inside joint_check HARD'


@case('poses in range')
def _():
    out = []
    for b in (TALL, SMALL):
        for i in AR.items(b.skel): out += SK.check_pose(b.skel, i['pose']) + SK.check_joints(b.skel, i['joints'], i['facing'])
        root, local = b.skel.to_local(AR.items(b.skel)[20]['pose']); out += SK.check_local(b.skel, root, local, {j: p.tolist() for j, p in b.skel.fk_local(root, local).items()})
    return CM.verdict(out) == 'PASS', f'{len(out)} findings over the whole pose list of two bodies, and one stored as motion-3'


def pose_fault(name, pose, rule, entity, want='FAIL'):
    @case(name)
    def _():
        F = SK.check_pose(TALL.skel, pose); f = says(F, rule, want, entity); return f is not None and rule not in fails(SK.check_pose(TALL.skel, SPREAD)) and (want == 'FAIL' or not fails(F)), short(f)
pose_fault('pose knee backwards', dict(SPREAD, Rknee=dict(flex=-20)), 'SKL-02', 'Rknee')
pose_fault('pose finger backwards', dict(SPREAD, Lindex2=dict(flex=-40)), 'SKL-02', 'Lindex2')
pose_fault('pose unsourced movement', dict(SPREAD, Lclavicle={'raise': 15}), 'SKL-02', 'Lclavicle', 'NEEDS REVIEW')
pose_fault('pose spine bent past its sum', dict(SPREAD, **{j: dict(flex=45) for j in ('spine1', 'spine2', 'chest')}), 'SKL-02', 'spine')


@case('local knee turned sideways')
def _():
    root, local = TALL.skel.to_local(SPREAD); base = SK.check_local(TALL.skel, root, local); return caught(base, SK.check_local(TALL.skel, root, dict(local, Rknee=SK.to_quaternion(SK._rot('y', 25)))), 'SKL-02', 'Rknee')


@case('local joints disagree with rotations')
def _():
    root, local = TALL.skel.to_local(SPREAD); J = {j: p.tolist() for j, p in TALL.skel.fk_local(root, local).items()}; base = SK.check_local(TALL.skel, root, local, J); K = dict(J, Lwrist=[J['Lwrist'][0], J['Lwrist'][1] + .004, J['Lwrist'][2]]); return caught(base, SK.check_local(TALL.skel, root, local, K), 'SKL-03', 'Lwrist')


def joints_fault(name, rule, entity, change, pose=SPREAD):
    @case(name)
    def _():
        P = TALL.skel.fk(pose); Q = {j: p.copy() for j, p in P.items()}; change(Q); at = [0, 0, 1.]; return caught(SK.check_joints(TALL.skel, P, at), SK.check_joints(TALL.skel, Q, at), rule, entity)
def _stretch(Q):
    d = (Q['Rwrist'] - Q['Relbow']) * .29
    for j in Q:
        if j == 'Rwrist' or j == 'Rhand' or j[0] == 'R' and j[1:-1] in SK.FINGERS: Q[j] = Q[j] + d
def _knee(share):
    def change(Q): h, k, a = Q['Rhip'], Q['Rknee'], Q['Rankle']; u = CM.unit(a - h); foot = h + u * ((k - h) @ u); Q['Rknee'] = foot - (k - foot) * share
    return change
def _swap(Q):
    for j in [j for j in Q if j[0] == 'L' and j[1:] in ('shoulder', 'hip', 'clavicle')]: Q[j], Q['R' + j[1:]] = Q['R' + j[1:]], Q[j]
def _one_shoulder(Q): m = (Q['Lshoulder'] + Q['Rshoulder']) / 2; Q['Lshoulder'], Q['Rshoulder'] = m, m.copy()
def _across(Q, side, names):
    """mirror points of a hand over its long axis, inside the plane of the palm"""
    w = Q[side + 'wrist']; u = CM.unit(Q[side + 'hand'] - w); v = CM.unit(Q[side + 'index1'] - Q[side + 'little1']); v = CM.unit(v - u * (u @ v))
    for j in [j for j in Q if j[0] == side and j[1:-1] in names]: Q[j] = Q[j] - 2 * v * ((Q[j] - w) @ v)
joints_fault('joints forearm stretched', 'SKL-03', 'Relbow-Rwrist', _stretch)
joints_fault('joints knee backwards', 'SKL-04', 'R knee', _knee(1.), dict(SPREAD, Rhip=dict(flex=30), Rknee=dict(flex=50)))
joints_fault('joints knee a little backwards', 'SKL-04', 'R knee', _knee(1.), dict(SPREAD, Rhip=dict(flex=5), Rknee=dict(flex=12)))
joints_fault('joints one shoulder point', 'SKL-05', 'shoulders', _one_shoulder)
joints_fault('joints sides swapped', 'SKL-05', 'hips', _swap)
joints_fault('joints thumb reversed', 'SKL-05', 'R thumb', lambda Q: _across(Q, 'R', ('thumb',)))
joints_fault('joints wrong hand', 'SKL-05', 'R hand', lambda Q: _across(Q, 'R', SK.FINGERS))


@case('inverse kinematics reaches, and says so when it cannot')
def _():
    sk = SMALL.skel; P = sk.fk(SPREAD); arm = sk.length('Relbow') + sk.length('Rwrist'); good = sk.reach(SPREAD, 'Rwrist', P['Rshoulder'] + np.array([.1, .1, .8]) * arm); far = sk.reach(SPREAD, 'Rwrist', P['Rshoulder'] + np.array([0, 0, 1.2]) * arm); back = sk.reach(SPREAD, 'Rankle', P['Rhip'] + np.array([0, .3, -.6]) * (sk.length('Rknee') + sk.length('Rankle')))
    ok = good['ok'] and good['miss'] < .003 and CM.verdict(SK.check_pose(sk, good['pose'])) == 'PASS' and not far['ok'] and far['pose'] == SPREAD and not back['ok'] and 'range' in back['why']
    return ok, f"hit within {good['miss'] * 1000:.1f} mm; {far['why']}; {back['why'][:120]}"


# ------------------------------------------------------------------------------------------------ model sheet
SHEET_BASE = {b.who: SH.state(b.path, b.path.parent / 'panels', TRUST) for b in (TALL, SMALL)}
@case('sheet complete')
def _(): return all(st == 'approved' and CM.verdict(F) == 'PASS' for F, st in SHEET_BASE.values()), 'two bodies: four views, hands, expressions, palette, costume, signed: approved'


@case('sheet of a fixture stays a draft')
def _():
    p = X.write_sheet(T / 'draft', 'tall'); F, st = SH.state(p, p.parent / 'panels', TRUST); return st == 'draft' and not fails(F) and says(F, 'SHT-09', 'NEEDS REVIEW'), short(says(F, 'SHT-09', 'NEEDS REVIEW'))


def sheet_fault(name, rule, entity, change, sign=True, state=None, body=TALL):
    """change(sheet data, folder, design set data) -> nothing. Everything it did not mean to break is bound and signed again."""
    @case(name)
    def _():
        d = Path(tempfile.mkdtemp(dir=T)) / 's'; shutil.copytree(body.path.parent, d); p = d / 'sheet.json'; S = json.loads(p.read_text()); D = json.loads((d / 'set.json').read_text()); change(S, d, D)
        if sign:
            for a in D['assets']: a['sha256'] = CM.sha_file(d / a['file'])
            D['approval'] = dict(assets=[dict(asset=a['id'], sha256=a['sha256']) for a in D['assets']], set_sha256=X.PV.digest(D), by='test'); X.save(d / 'set.json', D); M = json.loads((d / 'model.json').read_text())
            for q in M['parents']: q['sha256'] = next((a['sha256'] for a in D['assets'] if a['id'] == q['asset']), q['sha256'])
            X.save(d / 'model.json', M); X.save(p, S); X.settle(p, OWNER)
        else: X.save(p, S)
        F, st = SH.state(p, d / 'panels', TRUST); ok, text = caught(SHEET_BASE[body.who][0], F, rule, entity); return ok and st != 'approved' and (state is None or st == state), f'{text} -> {st}'
def _shin(S, d, D):
    for j in ('Lankle', 'Rankle'): S['offsets'][j][1] *= 1.12
def _swap_view(S, d, D): lm = S['views']['back']['landmarks']; S['views']['back']['landmarks'] = {{'L': 'R', 'R': 'L'}[j[0]] + j[1:]: v for j, v in lm.items()}
def _mirror_view(S, d, D):
    img = cv2.imread(str(d / 'front.png'))[:, ::-1]; cv2.imwrite(str(d / 'back.png'), img)
def _thumb(S, d, D): h = next(h for h in S['hands'] if h['id'] == 'hand-R-palm'); lm = h['landmarks']; lm['thumb4'] = [round(2 * lm['little1'][k] - lm['index1'][k]) for k in (0, 1)]
def _drop_hand(S, d, D): S['hands'] = [h for h in S['hands'] if h['id'] != 'hand-L-palm']
def _picture(S, d, D): img = cv2.imread(str(d / 'side.png')); img[300:340, 300:340] = 0; cv2.imwrite(str(d / 'side.png'), img)
def _typed(S, d, D): S['approval'] = {k: v for k, v in S['approval'].items() if k != 'sig'}
def _stranger(S, d, D): S['approval'] = SH.sign(S, REVIEWER, '2000-01-01T00:00:00Z', 'x')['approval']
sheet_fault('sheet view missing', 'SHT-01', 'no back view', lambda S, d, D: S['views'].pop('back'))
sheet_fault('sheet design set changed', 'SHT-01', 'design_set', lambda S, d, D: X.save(d / 'set.json', dict(D, note='changed')), sign=False)
sheet_fault('sheet picture changed', 'SHT-02', 'side', _picture, sign=False)
sheet_fault('sheet shin length differs', 'SHT-03', 'Lshin', _shin, body=SMALL)
sheet_fault('sheet left right swapped in rear view', 'SHT-04', 'back', _swap_view)
sheet_fault('sheet rear view is the front mirrored', 'SHT-05', 'back', _mirror_view)
sheet_fault('sheet costume without anchor', 'SHT-06', 'collar', lambda S, d, D: S['costume'][0].update(anchor='nape'))
sheet_fault('sheet colour missing', 'SHT-06', 'thigh', lambda S, d, D: S['palette']['neutral'].pop('thigh'))
sheet_fault('sheet palm missing', 'SHT-07', 'L palm', _drop_hand)
sheet_fault('sheet hand thumb reversed', 'SHT-07', 'R palm', _thumb)
sheet_fault('sheet expression missing', 'SHT-08', 'head-tilt', lambda S, d, D: D.update(assets=[a for a in D['assets'] if a['id'] != 'head-tilt']))
sheet_fault('sheet approval stale', 'SHT-09', 'changed after', lambda S, d, D: S['palette']['neutral'].update(torso=[90, 40, 40]), sign=False, state='void')
sheet_fault('sheet approval typed, not signed', 'SHT-09', 'not signed', _typed, sign=False, state='void')
sheet_fault('sheet approval signed by someone who may not', 'SHT-09', 'needs owner', _stranger, sign=False, state='void')


@case('sheet approval missing')
def _():
    d = T / 'unsigned'; shutil.copytree(TALL.path.parent, d); X.settle(d / 'sheet.json'); F, st = SH.state(d / 'sheet.json', d / 'panels', TRUST); f = says(F, 'SHT-09', 'NEEDS REVIEW'); return st == 'draft' and f is not None, f'{short(f)} -> {st}'


# ------------------------------------------------------------------------------------------------ assembled: valid pictures
def valid(name, body, pose, yaw, rise=0., open_=(), also=None):
    """no FAIL at all, and nothing left open except under the rules named in `open_`, which this view really cannot settle"""
    @case(name)
    def _():
        F = scene(body, pose, yaw, rise).base; left = {f['rule'] for f in F if f['verdict'] == 'NEEDS REVIEW'}; bad = next((f for f in F if f['verdict'] == 'FAIL'), None); extra = also(F) if also else ''
        return not fails(F) and left <= set(open_) and extra is not None, f"{CM.verdict(F)}{'; left for review: ' + ', '.join(sorted(left)) if left else ''}{'; ' + extra if extra else ''}{'; ' + short(bad) if bad else ''}"
def _short_arm(F): f = says(F, 'ASM-07', 'PASS'); return f['observed'] if f and 'R upperarm foreshortened' in f['observed'] else None
def _far_arm(F):
    gone = {f['entity'].split('|')[1] for f in F if f['rule'] == 'ASM-05' and f['verdict'] == 'NOT APPLICABLE'}; f = says(F, 'ASM-13', 'PASS'); return f"{f['observed'][:150]}; its seams are NOT APPLICABLE" if f and any(n in f['observed'] for n in ('L forearm', 'L upperarm')) and any('L forearm' in g for g in gone) else None
POINT = dict(SPREAD, Rshoulder=dict(flex=68, abd=6), Relbow=dict(flex=6, pron=20))
valid('assembled valid', TALL, SPREAD, 0, 15)
valid('assembled valid, second body', SMALL, SPREAD, 0, 15)
valid('assembled valid from behind', SMALL, SPREAD, 180, 0, ('ASM-04', 'ASM-09'))
valid('assembled valid three-quarter turn', TALL, SPREAD, 45, 0, ('ASM-04', 'ASM-09'))
valid('assembled valid crouch', SMALL, AR.POSES['crouch'], 45, 0, ('ASM-04', 'ASM-08', 'ASM-09'))
valid('assembled valid run', TALL, AR.POSES['run drive'], 90, 0, ('ASM-03', 'ASM-04', 'ASM-08', 'ASM-09'))
valid('assembled foreshortened arm', TALL, POINT, 0, 0, ('ASM-04', 'ASM-08', 'ASM-09'), _short_arm)
valid('assembled hidden far arm', TALL, HANG, 90, 0, ('ASM-03', 'ASM-04', 'ASM-09'), _far_arm)


# ------------------------------------------------------------------------------------------------ assembled: planted faults
def fault(name, rule, entity, sc=front, body=TALL, **kw):
    @case(name)
    def _(): s = sc(body); return caught(s.base, s.run(**kw), rule, entity)


def moved(side, *names, dx=0, dy=0):
    def change(L):
        for n in names: L[side, n] = L[side, n].moved(dx, dy)
    return change


def redrawn(change, *keys, sc=front, body=TALL):
    """parts drawn from altered joints; the true pose stays what it was"""
    def edit(L):
        s = sc(body); Q = {j: p.copy() for j, p in s.P.items()}; change(Q); new = s.paint(alter=Q)
        for k in keys: L[k] = new[k]
    return edit


def similar(a, b, flip):
    """the affine change that lays limb a (two marks) on limb b"""
    (p, q), (u, v) = a, b; F = np.diag([-1., 1.]) if flip else np.eye(2); d, e = F @ (q - p), v - u; c, s = d @ e / (d @ d), (d[0] * e[1] - d[1] * e[0]) / (d @ d); A = np.array([[c, -s], [s, c]]) @ F; return np.column_stack([A, u - A @ p])


def copied(names, flip, dark=1.):
    def change(L):
        for n in names:
            ends = [np.array([L[s, n].marks[s + j] for j in PT.SIDED[n].joints]) for s in 'LR']; new = L['L', n].warped(similar(ends[0], ends[1], flip)); new.ink = (new.ink * dark).astype(np.uint8); new.marks = L['R', n].marks; new.depth[:] = L['R', n].depth[L['R', n].mask].min(); L['R', n] = new
    return change


def _swap_arms(L):
    for n in ('upperarm', 'forearm', 'hand'):
        l, r = L['L', n], L['R', n]; L['L', n], L['R', n] = r, l
        for k, o in (('L', 'R'), ('R', 'L')): L[k, n].marks = {k + j[1:]: v for j, v in L[k, n].marks.items()}


def _half_neck(L):
    m = L['C', 'neck'].mask; y = int(L['C', 'neck'].marks['head'][1]); h = L['C', 'head'].mask; ys, xs = np.nonzero(m[y - 12:y + 14]); cut = int(xs.min() + .7 * np.ptp(xs)); m[y - 30:y + 12, :cut] = False; h[y - 6:, :cut] = False


def _finger(add):
    def change(L):
        l = L['R', 'hand']; q = l.marks; w = q['Rwrist']; pitch = np.linalg.norm(q['Rindex1'] - q['Rlittle1']) / 3; m = l.mask.astype(np.uint8); at = lambda p: tuple(int(round(v)) for v in p)
        if add: away = CM.unit(q['Rlittle1'] - q['Rindex1']); a = q['Rlittle1'] * .8 + w * .2; cv2.line(m, at(a), at(a + (away * 1.0 + CM.unit(q['Rlittle4'] - w) * .55) * 3.4 * pitch), 1, int(.75 * pitch))
        else: a, b = q['Rlittle1'], q['Rlittle4']; u = CM.unit(b - a); cv2.line(m, at(a + u * .5 * pitch), at(b + u * pitch), 0, int(1.15 * pitch))
        new = (m > 0) & ~l.mask; l.mask = m > 0; l.ink[new] = X.COLOURS['hand']; l.depth[new] = l.depth[L['R', 'hand'].mask].min() if new.any() else 0
    return change


def _thin(L):
    l = L['L', 'thigh']; a, b = l.marks['Lhip'], l.marks['Lknee']; m = np.zeros(l.mask.shape, np.uint8); cv2.line(m, tuple(np.round(a).astype(int).tolist()), tuple(np.round(b).astype(int).tolist()), 1, int(.55 * TALL.sheet['widths']['thigh'] * front().C.project(front().P['Lhip'])[1])); l.mask &= m > 0


def _long_ink(L): l = L['R', 'forearm']; a, b = l.marks['Relbow'], l.marks['Rwrist']; new = l.warped(similar((a, b), (a, a + (b - a) * 1.29), False)); new.marks = l.marks; L['R', 'forearm'] = new


def _marks_off(L): l = L['L', 'thigh']; l.marks = {j: v + [45, 0] for j, v in l.marks.items()}
def _drop(L): del L['R', 'hand']
def _palette(L): L.update(front().paint(colours=dict(X.COLOURS, torso=X.COLOURS['thigh'], thigh=X.COLOURS['shin'], shin=X.COLOURS['torso'])))


fault('asm boot detached', 'ASM-05', 'L foot-L shin', layers=moved('L', 'foot', dy=48))
fault('asm boot slipped, still overlapping', 'ASM-05', 'L foot-L shin', layers=moved('L', 'foot', dy=14))
fault('asm boot detached, second body', 'ASM-05', 'R foot-R shin', body=SMALL, layers=moved('R', 'foot', dy=56))
fault('asm wrist gap', 'ASM-05', 'R hand-R forearm', layers=moved('R', 'hand', dx=-32, dy=32))
fault('asm neck seam open', 'ASM-05', 'head-neck', layers=moved('C', 'head', dy=-24))
fault('asm neck seam half open', 'ASM-05', 'head-neck', layers=_half_neck)
fault('asm collar loose', 'ASM-05', 'collar', layers=moved('C', 'collar', dx=50, dy=-10))
fault('asm hand missing', 'ASM-02', 'R hand', layers=_drop)
fault('asm arms swapped', 'ASM-03', 'forearm', layers=_swap_arms)
fault('asm far limb copied', 'ASM-04', 'forearm', layers=copied(('upperarm', 'forearm'), False))
fault('asm far limb copied, turned and darkened', 'ASM-04', 'shin', layers=copied(('thigh', 'shin'), True, .72))
fault('asm knee drawn backwards', 'ASM-06', 'Rknee', sc=lambda b: scene(b, dict(HANG, Rhip=dict(flex=30), Rknee=dict(flex=55)), 90), layers=redrawn(_knee(1.), ('R', 'thigh'), ('R', 'shin'), sc=lambda b: scene(b, dict(HANG, Rhip=dict(flex=30), Rknee=dict(flex=55)), 90)))
fault('asm marks off the drawing', 'ASM-06', 'L thigh', layers=_marks_off)
fault('asm forearm stretched', 'ASM-07', 'R forearm', layers=redrawn(_stretch, ('R', 'forearm'), ('R', 'hand')))
fault('asm forearm ink stretched, marks right', 'ASM-07', 'R forearm', layers=_long_ink)
fault('asm thumb reversed', 'ASM-08', 'R hand', layers=redrawn(lambda Q: _across(Q, 'R', ('thumb',)), ('R', 'hand')))
fault('asm wrong hand', 'ASM-08', 'R hand', layers=redrawn(lambda Q: _across(Q, 'R', SK.FINGERS), ('R', 'hand')))
fault('asm sixth finger', 'ASM-09', '6 digits', layers=_finger(True))
fault('asm four fingers', 'ASM-09', '4 digits', layers=_finger(False))
fault('asm order wrong', 'ASM-10', 'R forearm', sc=near, nearer=(('C', 'torso'), ('C', 'pelvis')))
fault('asm thigh too thin', 'ASM-11', 'L thigh', layers=_thin)
fault('asm palette of another character', 'ASM-12', 'torso', layers=_palette)


def _paint_wrong(img, shows):
    """the labels keep the right order; the paint does not"""
    L = near().paint(); m = L['R', 'forearm'].mask & (L['C', 'torso'].mask | L['C', 'pelvis'].mask)
    for k in ('torso', 'pelvis'): q = m & L['C', k].mask; img[q] = L['C', k].ink[q]
    return img
fault('asm order wrong in the paint only', 'ASM-10', 'R forearm', sc=near, picture=_paint_wrong)


def _third_arm(img, shows):
    l = front().paint()['R', 'forearm'].moved(60, 150); img[l.mask] = l.ink[l.mask]; return img
fault('asm extra arm painted only', 'ASM-14', 'belong to no part', picture=_third_arm)


# faults in the evidence
def _hide(state, by):
    def edit(ev, d):
        e = row(ev, 'R', 'hand', 'expected'); e.update(state=state, occluded_by=[f'{TALL.who}.C.{b}' for b in by]); ev['observed']['parts'].remove(row(ev, 'R', 'hand'))
    return edit
def _extra(ev, d): p = copy.deepcopy(row(ev, 'R', 'forearm')); p['id'] = TALL.who + '.R.forearm2'; ev['observed']['parts'].append(p)
def _extra_declared(ev, d): _extra(ev, d); e = copy.deepcopy(row(ev, 'R', 'forearm', 'expected')); e.update(id=TALL.who + '.R.forearm2'); ev['expected']['parts'].append(e)
def _unlisted(ev, d): ev['expected']['parts'].remove(row(ev, 'R', 'hand', 'expected')); ev['observed']['parts'].remove(row(ev, 'R', 'hand'))
def _twice(ev, d): ev['observed']['parts'].append(copy.deepcopy(row(ev, 'L', 'shin')))
def _changed_mask(ev, d): p = d / row(ev, 'L', 'shin')['visible']['path']; m = cv2.imread(str(p), 0); m[:50, :50] = 255; cv2.imwrite(str(p), m)
def _copied_marks(ev, d):
    for p in ev['observed']['parts']: p['landmarks'] = {j: front().C.project(front().P[j])[0].tolist() for j in p['landmarks']}
def _one_source(ev, d): ev['expected']['parts'][0]['mask'] = row(ev, 'C', 'head')['amodal']
def _same_name(ev, d): ev['expected']['source'] = 'observer'
def _nothing(ev, d): q = row(ev, 'L', 'shin'); m = np.zeros(X.SIZE[::-1], np.uint8); m[20:120, 20:60] = 255; ref = X.png(d / 'nothing.png', m); q.update(visible=ref, amodal=ref)
def _reuse(ev, d): row(ev, 'R', 'forearm', 'expected').update(reuse_of=TALL.who + '.L.forearm', reason='same sleeve'); row(ev, 'R', 'upperarm', 'expected').update(reuse_of=TALL.who + '.L.upperarm', reason='same sleeve')
def _mirror(ev, d): M = np.array(ev['projection']['matrix']); M[0] = X.SIZE[0] * M[2] - M[0]; ev['projection'] = dict(ev['projection'], matrix=M.tolist())
fault('asm hand not observed', 'ASM-02', 'R hand', edit=lambda ev, d: ev['observed']['parts'].remove(row(ev, 'R', 'hand')))
fault('asm part observed twice', 'ASM-02', 'L shin', edit=_twice)
fault('asm extra arm observed', 'ASM-02', 'forearm2', edit=_extra)
fault('asm extra arm declared and observed', 'ASM-01', 'expected side', edit=_extra_declared)
fault('asm expected list leaves a part out', 'ASM-01', 'R hand', edit=_unlisted)
fault('asm part left out of both lists is still missing', 'ASM-02', 'R hand', edit=_unlisted)
fault('asm mask file changed', 'ASM-01', 'shin', edit=_changed_mask)
fault('asm marks copied from the projection', 'ASM-01', 'copied', edit=_copied_marks)
fault('asm one source on both sides', 'ASM-01', 'one file fills both', edit=_one_source)
fault('asm observer also says what to expect', 'ASM-01', 'two sources', edit=_same_name)
fault('asm mirrored camera', 'ASM-01', 'mirrors the world', edit=_mirror)
fault('asm stale skeleton', 'ASM-01', 'skeleton: stale', now=dict(skeleton='9' * 64))
fault('asm stale motion', 'ASM-01', 'motion: stale', now=dict(motion='9' * 64))
fault('asm stale sheet', 'ASM-01', 'another version of the character sheet', now=dict(sheet='9' * 64))
fault('asm picture of another frame', 'ASM-01', 'frame', edit=lambda ev, d: ev.update(frame=7))
fault('asm false out of frame claim', 'ASM-13', 'R hand', edit=_hide('out', []))
fault('asm mask of nothing', 'ASM-14', 'L.shin', edit=_nothing)
fault('asm reuse declared but wrong', 'ASM-04', 'forearm', layers=copied(('upperarm', 'forearm'), False), edit=_reuse)


@case('asm false hidden claim')
def _():
    s = front()
    def edit(ev, d): row(ev, 'R', 'hand', 'expected').update(state='occluded', occluded_by=[TALL.who + '.C.pelvis'])
    F = s.run(layers=_drop, edit=edit); ok, text = caught(s.base, F, 'ASM-13', 'R hand'); return ok and CM.verdict([f for f in F if f['rule'] == 'ASM-02']) != 'PASS', text


# what must be NEEDS REVIEW, neither passed nor failed
@case('asm evidence missing')
def _():
    s = front(); F = AS.judge(None, T, s.b.skel, s.P, s.cam, s.b.sheet, s.b.who, s.facing, s.now); G = s.run(edit=lambda ev, d: ev.pop('bound_to')); g = says(G, 'ASM-01', 'NEEDS REVIEW', 'bindings')
    asm = [f for f in F if f['rule'].startswith('ASM')]; return len(asm) == len(AS.WANT) and all(f['verdict'] == 'NEEDS REVIEW' for f in asm) and g is not None and CM.verdict(G) == 'NEEDS REVIEW', f'no picture: all {len(asm)} rules open; no bindings: {short(g)}'


@case('asm renderer labels only')
def _():
    F = front().run(source='renderer'); a, b = (says(F, r, 'NEEDS REVIEW', 'renderer') for r in ('ASM-08', 'ASM-09')); return a is not None and b is not None and not fails(F), f'{short(a)} / {short(b)}'


@case('asm signed review settles exactly one finding')
def _():
    s = front(); d = T / 'review'; F = s.run(source='renderer', folder=d); open_ = [f for f in F if f['verdict'] == 'NEEDS REVIEW']; sign = lambda who, f, n: CM.signed(CM.review_facts(f), who, '2000-01-01T00:00:00Z', f'review-{n}'); good = [sign(REVIEWER, f, n) for n, f in enumerate(open_)]
    again = lambda R: s.run(source='renderer', folder=d, reviews=R); left = lambda G: sum(f['verdict'] == 'NEEDS REVIEW' for f in G); G = again(good); wrong = [sign(PEOPLE['stranger'], f, n) for n, f in enumerate(open_)]; typed = [{k: v for k, v in r.items() if k != 'sig'} for r in good]; edited = [dict(r, entity=open_[-1]['entity']) for r in good[:1]]
    counts = [left(again(r)) for r in (good[:1], wrong, typed, edited)]; elsewhere = left(reviewed_other(good))
    return CM.verdict(G) == 'PASS' and counts == [len(open_) - 1] + [len(open_)] * 3 and elsewhere > 0, f'{len(open_)} open; all signed: {CM.verdict(G)}; one signed, unenrolled signer, typed name, edited record leave {counts}; on another picture they settle nothing'
def reviewed_other(good): return near().run(source='renderer', reviews=good)


@case('asm a review cannot lift a FAIL')
def _():
    s = front(); d = T / 'lift'; F = s.run(layers=moved('L', 'foot', dy=48), folder=d); f = says(F, 'ASM-05', 'FAIL'); r = CM.signed(dict(CM.review_facts(f), units=f['units']), REVIEWER, '2000-01-01T00:00:00Z', 'lift'); G = s.run(layers=moved('L', 'foot', dy=48), folder=d, reviews=[r]); return says(G, 'ASM-05', 'FAIL', 'L foot') is not None, 'the signed record changed nothing'


@case('asm hidden part with marks on it')
def _():
    s = scene(TALL, HANG, 90)
    def edit(ev, d): ev['observed']['parts'].append(dict(id=TALL.who + '.L.forearm', amodal=None, visible=None, layer='x', landmarks=dict(Lelbow=[360, 400], Lwrist=[360, 480])))
    def clean(ev, d): ev['observed']['parts'] = [p for p in ev['observed']['parts'] if not p['id'].endswith('.L.forearm')]; edit(ev, d)
    return caught(s.base, s.run(edit=clean), 'ASM-13', 'L forearm')


@case('asm union of the parts misses the detached boot')
def _():
    """the known hole of a check that looks at everything together: it asks whether the figure has holes in it, and a boot off its leg makes none"""
    def holes(L): m = np.any([l.mask for l in L.values()], axis=0).astype(np.uint8); bg = 1 - np.pad(m, 1); n, lab = cv2.connectedComponents(bg, connectivity=4); return n - 2
    s = front(); L = s.paint(); before = holes(L); moved('L', 'foot', dy=48)(L); after = holes(L); f = says(s.run(layers=L), 'ASM-05', 'FAIL', 'L foot'); return after == before and f is not None, f'holes in the union: {before} before, {after} after, so that check sees nothing; {short(f)}'


@case('asm sound skeleton, bad assembly')
def _():
    F = front().run(layers=moved('L', 'foot', dy=48)); body = [f for f in F if f['rule'].startswith('SKL')]; return CM.verdict(body) == 'PASS' and CM.verdict(F) == 'FAIL', f'{len(body)} skeleton findings all PASS, the assembled character FAILs on {", ".join(sorted(fails(F)))}'


@case('asm findings carry units, key and evidence')
def _():
    F = front().base; keys_ = [f['key'] for f in F]; need = {'artifact', 'sha256', 'checker', 'checker_version', 'source', 'fingerprint', 'kind'}; return len(set(keys_)) == len(keys_) and all(need <= set(f['evidence']) and f['units'] and not f['missing'] for f in F), f'{len(F)} findings, keys unique, e.g. {keys_[-1][:110]}...'


# ------------------------------------------------------------------------------------------------ articulation
class Suite:
    """every pose and view of one body, painted once"""
    size = (480, 600)
    def __init__(self, b):
        self.b = b; self.items = AR.items(b.skel, self.size); self.dir = T / 'suite'; self.layers = [dict(id='body', version=1, sha256='5' * 64)]
        with ThreadPoolExecutor(os.cpu_count() or 4) as pool: self.sources = dict(pool.map(lambda i: (i['key'], self.make(i)), self.items)); self.judged = dict(pool.map(lambda i: (i['key'], self.judge(self.sources, i['key'])), self.items))
        raw = [f for F in self.judged.values() for f in F if f['verdict'] == 'NEEDS REVIEW']; self.open = len(raw)
        self.unreviewed = self.end(); wanted = [f for f in raw if f['missing']]
        with ThreadPoolExecutor(os.cpu_count() or 4) as pool: self.reviews = list(pool.map(lambda nf: CM.signed(CM.review_facts(nf[1]), REVIEWER, '2000-01-01T00:00:00Z', f'suite-{nf[0]}'), enumerate(wanted)))
        self.done = self.end(reviews=self.reviews)
    def make(self, i, layers=None, item=None):
        P, M = self.b.skel.fk(i['pose'], frames=True); L = X.paint(self.b.skel, self.b.sheet, P, M, i['camera']); d = Path(tempfile.mkdtemp(dir=T))
        if layers: layers(L)
        img, shows = X.compose(L); return dict(evidence=X.evidence(d, self.b.skel, self.b.sheet, self.b.who, P, i['camera'], L, img, shows, AR.binding(item or i, self.b.sha, self.b.sheet_sha, self.layers), AR.when(i)), base=d, layers=self.layers)
    def item(self, key): return next(i for i in self.items if i['key'] == key)
    def judge(self, sources, key): return AR.judge_items(self.items, self.b.skel, self.b.sha, self.b.sheet, self.b.sheet_sha, sources, [key]).get(key, [])
    def end(self, changed=None, drop=(), reviews=(), state='approved', items=None, sheet_sha=None):
        """the verdict with some pictures changed. Only those are judged again."""
        S = {k: v for k, v in dict(self.sources, **(changed or {})).items() if k not in drop}; J = {k: v for k, v in self.judged.items() if k not in drop}
        for k in changed or {}: J[k] = self.judge(S, k)
        return AR.conclude(items or self.items, self.b.skel, self.b.sha, self.b.sheet, sheet_sha or self.b.sheet_sha, S, J, SHEET_BASE[self.b.who][0], state, reviews, TRUST)
    def fault(self, rule, entity, **kw):
        r = self.end(reviews=self.reviews, **kw); ok, text = caught(self.done['findings'], r['findings'], rule, entity); return ok and self.done['ready'] and not r['ready'], text
_suite = []
def suite():
    if not _suite: _suite.append(Suite(TALL))
    return _suite[0]


@case('suite complete')
def _():
    s = suite(); return not fails(s.unreviewed['findings']) and not s.unreviewed['ready'] and s.done['ready'], f"{len(s.items)} poses and views: no FAIL; {s.open} findings the pictures cannot settle hold it back ({s.unreviewed['verdict']}); with each reviewed and signed: ready {s.done['ready']}" + ''.join('; ' + short(f) for f in s.done['blocking'][:3])


@case('suite one view missing')
def _():
    s = suite(); r = s.end(drop=('turn@180',), reviews=s.reviews); f = says(r['findings'], 'ART-04', 'NEEDS REVIEW', 'turn@180'); return not r['ready'] and f is not None and s.done['ready'], short(f)
@case('suite no pictures at all')
def _(): s = suite(); r = s.end(drop=tuple(s.sources)); return not r['ready'] and r['verdict'] != 'PASS', f"{r['verdict']}, {len(r['blocking'])} blocking findings"
@case('suite sound skeleton, boot detached')
def _(): s = suite(); return s.fault('ART-04', 'bend@90', changed={'bend@90': s.make(s.item('bend@90'), moved('R', 'foot', dy=40))})
@case('suite rear view labelled as front')
def _(): s = suite(); return s.fault('ART-02', 'neutral@0', changed={'neutral@0': s.make(s.item('turn@180'), item=s.item('neutral@0'))})
@case('suite one picture for two poses')
def _(): s = suite(); return s.fault('ART-03', 'walk passing@45', changed={'walk passing@45': s.sources['walk contact@45']})
@case('suite profile mirrored for the other side')
def _():
    s = suite(); v = copy.deepcopy(s.sources['turn@-90']); d = Path(tempfile.mkdtemp(dir=T)); shutil.copytree(v['base'], d, dirs_exist_ok=True); src = s.sources['turn@90']; img = cv2.imread(str(src['base'] / src['evidence']['image']['path']))[:, ::-1]; v['evidence']['image'].update(X.png(d / 'picture.png', img[:, :, ::-1])); v['base'] = d
    return s.fault('ART-03', 'turn@-90', changed={'turn@-90': v})
@case('suite knee past its range')
def _():
    s = suite(); I = [dict(i, pose=dict(i['pose'], Lknee=dict(flex=170))) if i['key'] == 'crouch@90' else i for i in s.items]; return s.fault('ART-01', 'crouch@90', items=I)
@case('suite sheet changed after building')
def _(): return suite().fault('ART-05', 'stale', sheet_sha='9' * 64)
@case('suite sheet only a draft')
def _():
    s = suite(); r = s.end(reviews=s.reviews, state='draft'); f = says(r['findings'], 'ART-05', 'NEEDS REVIEW', 'draft'); return not r['ready'] and r['construction'] == 'PASS' and f is not None, f"construction {r['construction']}, ready {r['ready']}: {short(f)}"
@case('readiness from files')
def _():
    r = AR.readiness(TALL.file, TALL.path, {'neutral@0': suite().sources['neutral@0']}, TALL.path.parent / 'panels', trust=TRUST, size=Suite.size); return not r['ready'] and list(r['items']) == ['neutral@0'] and not fails(r['findings']) and sum(len(f['missing']) for f in r['findings'] if f['rule'] == 'ART-04') == len(suite().items) - 1 + (CM.verdict(r['items']['neutral@0']) != 'PASS'), f"one picture given: {r['verdict']}, every other pose and view reported as missing"


# ------------------------------------------------------------------------------------------------ the registries
@case('every rule names a control and a fault that exist')
def _():
    names = {n for n, _ in CASES}; bad = []; rows = [r for m in (SK, SH, AS, AR) for r in m.REGISTRY]; fields = {'id', 'family', 'purpose', 'applies_to', 'inputs', 'unit', 'tolerance', 'tolerance_source', 'department', 'severity', 'controls', 'faults'}
    for m in (SK, SH, AS, AR): bad += [f'{m.__name__}: {x}' for x in set(m.WANT) ^ {r['id'] for r in m.REGISTRY}] + ([] if m.VERSION else [m.__name__])
    for r in rows: bad += [f"{r['id']}: {n}" for k in ('controls', 'faults') for n in (r[k] or ['none']) if n.split(':', 1)[-1] not in names] + ([] if set(r) == fields else [r['id']])
    return not bad, f'{len(rows)} rules' + (f'; wrong: {bad}' if bad else ', each with both')


@case('sources hold no names, homes or story')
def _():
    bad = [f'{p.name}: {w}' for p in [*(R / 'character').glob('*.py'), Path(__file__)] for w in ('/Us' + 'ers/', '/ho' + 'me/', 'last ' + 'step', 'drive.goo' + 'gle') if w in p.read_text().lower() or w in p.read_text()]; pics = [p.name for p in (R / 'character').rglob('*') if p.suffix.lower() in ('.png', '.jpg', '.webp')]
    return not bad and not pics, 'none' if not bad else str(bad)


def run(entry):
    name, fn = entry
    try: ok, text = fn(); return name, bool(ok), str(text)
    except Exception as x:
        import traceback; return name, False, f'the case broke: {type(x).__name__}: {x} at ' + ' < '.join(f'{f.name}:{f.lineno}' for f in traceback.extract_tb(x.__traceback__)[::-1][:3])


if __name__ == '__main__':
    todo = [c for c in CASES if ONLY in c[0]]; bad = 0
    for b in (TALL, SMALL): front(b)
    near(); scene(TALL, HANG, 90)
    if any(n.startswith(('suite', 'readiness')) for n, _ in todo): suite()
    with ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        for name, ok, text in pool.map(run, todo): bad += not ok; print(('ok   ' if ok else 'FAIL ') + f'{name}  |  {text[:420]}', flush=True)
    print(f"{len(todo) - bad} of {len(todo)} cases ok in {time.time() - START:.0f} s"); sys.exit(1 if bad or not todo else 0)
