"""F2 CHARACTER SUITE: skeleton, model sheet, assembled character, articulation.      python3 regress/f2_character.py [words of a test name]
Exit 1 if any case fails. Needs this repository, numpy, cv2 and ssh-keygen (throwaway keys). No network, no stored pictures.

Everything is made up when the suite runs, in a temporary folder that is removed: two plain-shape mannequins (character/fixture.py). Where a
case needs an approved sheet or a review, it is signed with a key made for this run, and the fixture mark is taken off that temporary copy only.

A planted fault counts as caught only when the rule it is meant for gives no FAIL on the same scene without the fault and FAILs with it, and the
finding names the right part. The other rules that newly fail are printed, so a fault that trips the wrong rule shows."""
import atexit, base64, copy, json, os, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'character'), str(R / 'regress')]
import articulation as AR, assembly as AS, common as CM, fixture as X, keys, notmodelled as NM, parts as PT, sheet as SH, skeleton as SK
cv2.setNumThreads(1); WORKERS = int(os.environ.get('F2_WORKERS', 2))
T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True); TRUST, PEOPLE = keys.make(T / 'people', dict(owner='owner', reviewer='reviewer', stranger=None)); OWNER, REVIEWER = PEOPLE['owner'], PEOPLE['reviewer']
ONLY = ' '.join(sys.argv[1:]); CASES = []; START = time.time()


class TestObserver:
    """FOR TESTS ONLY, and only in this file: stands where studio/observer.py stands. It trusts exactly the observations this run wrote down in `seen`:
    the whole observed block, for one picture, one moment, what it was made from and the parts owed. A receipt of the studio's own form goes to the real module. Every record gets a receipt of its own. Production code has no way to it."""
    def __init__(self): self.seen = set()
    def mark(self, *said): return CM.sha_data(said)
    def enroll(self, ev, when, bound): ev['observed']['receipt'] = f'test-{len(self.seen)}'; self.seen.add(self.mark(ev['observed'], ev['image']['sha256'], when, AS.observation_artifact(bound), owed(ev)))
    def trusted(self, record, picture_sha256, clock, artifact, units):
        if isinstance(record.get('receipt'), dict): return OB.trusted(record, picture_sha256, clock, artifact, units)
        ok = self.mark(record, picture_sha256, clock, artifact, units) in self.seen; return ok, 'enrolled for this test' if ok else 'no receipt for this observation'
def owed(ev):
    """every part of the made-up bodies, and what the evidence expects of others"""
    who = next(r['actor'] for r in ev['expected']['parts']); return sorted({f'{who}.{side}.{name}' for side, name in list(PT.BODY) + [('C', 'collar')]} | {r['id'] for r in ev['expected']['parts'] if r.get('actor') != who})
OB = AS.OBSERVER; AS.OBSERVER = OBSERVER = TestObserver()          # OB: the real studio/observer.py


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
        self.facing = SK.root_matrix(yaw) @ np.array([0, 0, 1.]); self.now = dict(motion=CM.sha_data(self.pose), skeleton=body.sha, camera=CM.sha_data(self.cam), plan='4' * 64, sheet=body.sheet_sha, layers=X.layers(body.sheet, body.who)); self.when = dict(shot='test', frame=0, i=0, fps=[24, 1])
        self.base = self.run()
    def paint(self, **kw): return X.paint(self.b.skel, self.b.sheet, self.P, self.M, self.cam, **kw)
    def draw(self, layers, folder, nearer=(), source='observer', picture=None):
        img, shows = X.compose(layers, nearer)
        if picture: img = picture(img, shows)
        return X.evidence(folder, self.b.skel, self.b.sheet, self.b.who, self.P, self.cam, layers, img, shows, self.now, self.when, source)
    def run(self, layers=None, edit=None, now=None, joints=None, camera=None, reviews=(), folder=None, when=None, trusted=None, **kw):
        """layers: a function that changes the painted parts, or the parts. edit: a function that changes the evidence (ev, folder).
        trusted: whether the test observer vouches for the result, as it does for everything drawn with source "observer"; a fault is then one it reported"""
        L = self.paint() if not isinstance(layers, dict) else layers
        if callable(layers): layers(L)
        d = Path(folder or tempfile.mkdtemp(dir=T)); ev = self.draw(L, d, **kw)
        if edit: edit(ev, d)
        if trusted if trusted is not None else kw.get('source', 'observer') == 'observer': OBSERVER.enroll(ev, when or self.when, self.now)
        return AS.judge(ev, d, self.b.skel, joints or self.P, camera or self.cam, self.b.sheet, self.b.who, self.facing, dict(self.now, **(now or {})), reviews, TRUST, when or self.when)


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
    F = [f for b in (TALL, SMALL) for f in SK.check_build(b.skel.data, b.sheet, b.sheet_sha)]; d = TALL.skel.data; thigh = TALL.skel.length('Lknee') / TALL.skel.height, SMALL.skel.length('Lknee') / SMALL.skel.height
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
    F = SK.check_build(d, TALL.sheet, TALL.sheet_sha); return caught(SK.check_build(TALL.skel.data, TALL.sheet, TALL.sheet_sha), F, 'SKL-01', 'shoulder')


@case('skeleton limits loosened')
def _():
    d = copy.deepcopy(TALL.skel.data); next(j for j in d['joints'] if j['name'] == 'Rknee')['dof']['flex']['hard_lo'] = -40; return caught(SK.check_build(TALL.skel.data, TALL.sheet, TALL.sheet_sha), SK.check_build(d, TALL.sheet, TALL.sheet_sha), 'SKL-01', 'Rknee')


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
    held = [f for f in out if f['verdict'] == 'NEEDS REVIEW']; return not fails(out) and held and all(f['rule'] == 'SKL-02' and f['evidence']['kind'] == 'proxy' and 'provisional' in f['observed'] for f in held), f'{len(out)} findings over the whole pose list of two bodies, and one stored as motion-3: no FAIL; {len(held)} movements inside a provisional limit wait for a person'


def pose_fault(name, pose, rule, entity, want='FAIL'):
    @case(name)
    def _():
        F = SK.check_pose(TALL.skel, pose); f = says(F, rule, want, entity); return f is not None and rule not in fails(SK.check_pose(TALL.skel, SPREAD)) and (want == 'FAIL' or not fails(F)), short(f)
pose_fault('pose knee backwards', dict(SPREAD, Rknee=dict(flex=-20)), 'SKL-02', 'Rknee')
pose_fault('pose finger backwards', dict(SPREAD, Lindex2=dict(flex=-40)), 'SKL-02', 'Lindex2')
pose_fault('pose unsourced movement', dict(SPREAD, Lclavicle={'raise': 15}), 'SKL-02', 'Lclavicle', 'NEEDS REVIEW')
pose_fault('pose spine bent past its sum', dict(SPREAD, **{j: dict(flex=45) for j in ('spine1', 'spine2', 'chest')}), 'SKL-02', 'spine')


@case('pose inside the chart')
def _(): F = SK.check_pose(TALL.skel, dict(Lelbow=dict(flex=60), Rknee=dict(flex=70), Rhip=dict(flex=40), neck=dict(turn=20), Lwrist=dict(flex=20))); return CM.verdict(F) == 'PASS', F[0]['observed']


@case('pose inside a provisional limit only')
def _():
    out = []
    for j, m, v in (('Lthumb1', 'flex', 14), ('Relbow', 'pron', 40), ('Lhip', 'abd', 10), ('Rball', 'flex', 30), ('Lindex2', 'flex', 20)):
        F = SK.check_pose(TALL.skel, {j: {m: v}}); f = says(F, 'SKL-02', 'NEEDS REVIEW', j); out.append(CM.verdict(F) == 'NEEDS REVIEW' and f is not None and f['evidence']['kind'] == 'proxy' and 'no source' in f['observed'] and not fails(F))
    return all(out), short(f)


@case('limits say honestly where they come from')
def _():
    rows = [(k, m, r) for k, (_, moves) in SK.MOVES.items() for m, (*_, r) in moves.items()]; kinds = {k: sum(r.kind == k for *_, r in rows) for k in ('chart', 'provisional', 'cited', 'none')}; whole = {k: 'read' for k in SK.CITATION}
    def refused(record):
        try: SK.cited(0, 1, record); return False
        except ValueError: return True
    text = ' '.join(Path(m.__file__).read_text() for m in (SK, AR)); ok = kinds['cited'] == 0 and sum(kinds.values()) == len(rows) and all('provisional' in r.source for *_, r in rows if r.kind == 'provisional') and 'AAOS' not in text
    return ok and all(refused({k: v for k, v in whole.items() if k != gone}) for gone in whole) and refused('AAOS 1965') and SK.cited(0, 1, whole).kind == 'cited' and SK.limit('Lthumb1', 'flex').hi == 15, f'{kinds}; a citation without its page, axis, coordinate, population or coupled rotation is refused; no limit was widened'


@case('tolerances carry their unit and reason')
def _(): return all(len(v) == 3 and v[1] and len(v[2]) > 30 for v in SK.TOLERANCES.values()) and {'LEN_TOL', 'FK_TOL', 'OFF_AXIS', 'SOCKET'} <= set(SK.TOLERANCES) and all('engineering' in r['tolerance_source'] for r in SK.REGISTRY if r['id'] in ('SKL-01', 'SKL-03', 'SKL-05')), ', '.join(f'{k} {v[0]} {v[1]}' for k, v in SK.TOLERANCES.items())


def build_fault(name, entity, change):
    @case(name)
    def _():
        d = change(copy.deepcopy(TALL.skel.data)); alone = SK.check_build(d); return caught(SK.check_build(TALL.skel.data, TALL.sheet, TALL.sheet_sha), SK.check_build(d, TALL.sheet, TALL.sheet_sha), 'SKL-01', entity)[0] and not fails(alone) and CM.verdict(alone) == 'NEEDS REVIEW', short(says(SK.check_build(d, TALL.sheet, TALL.sheet_sha), 'SKL-01', 'FAIL', entity)) + '; without the sheet: ' + CM.verdict(alone)
def _radius(d): d['parts']['Lforearm']['radius'] *= 1.2; return d
def _frame(d): q = d['patches']['Lpalm']; q['points'] = [[v + .002 for v in p_] for p_ in q['points']]; q['center'] = [v + .002 for v in q['center']]; return d
build_fault('skeleton of another body', 'offsets', lambda d: SK.build(dict(SMALL.sheet, character=TALL.who), TALL.sheet_sha))
build_fault('skeleton with the parts of another body', 'parts', lambda d: dict(d, parts=SMALL.skel.data['parts'], patches=SMALL.skel.data['patches']))
build_fault('skeleton radius changed', 'Lforearm', _radius)
build_fault('skeleton patch moved', 'Lpalm', _frame)
build_fault('skeleton of another sheet', 'sheet', lambda d: dict(d, sheet=dict(d['sheet'], sha256='9' * 64)))


@case('needs all modelled')
def _(): F = NM.check_needs('a', 'human', ['hand', 'finger', 'knee-bend']); return CM.verdict(F) == 'PASS', F[0]['observed']
@case('needs something not modelled')
def _():
    F = [NM.check_needs('a', 'human', ['hand', r['name']]) for r in NM.NOT_MODELLED if r['species'] == 'human']; asked = {'eye', 'jaw', 'face', 'separate-toes', 'shoulder', 'forearm-twist'}
    return all(CM.verdict(f) == 'NEEDS REVIEW' and not fails(f) for f in F) and asked <= {r['name'] for r in NM.NOT_MODELLED} and all(r['state'] in ('absent', 'approximate') and r['needed_when'] and r['what'] for r in NM.NOT_MODELLED), f'{len(F)} things: ' + short(says(NM.check_needs('a', 'human', ['jaw']), 'CHR-01', 'NEEDS REVIEW'))
@case('needs of an unknown kind or species')
def _(): V = [CM.verdict(NM.check_needs('a', *q)) for q in (('human', ['tail']), ('dog', ['head']), ('human', []), ('human', None), ('human', 'hand'))]; return V == ['NEEDS REVIEW'] * 5, 'unknown thing, unknown species, no answer, an empty list, a bare word: all open'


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
    ok = good['ok'] and good['miss'] < .003 and not fails(SK.check_pose(sk, good['pose'])) and not far['ok'] and far['pose'] == SPREAD and not back['ok'] and 'range' in back['why']
    return ok, f"hit within {good['miss'] * 1000:.1f} mm; {far['why']}; {back['why'][:120]}"


# ------------------------------------------------------------------------------------------------ model sheet
SHEET_BASE = {b.who: SH.state(b.path, b.path.parent / 'panels', TRUST) for b in (TALL, SMALL)}
@case('sheet complete')
def _(): return all(st == 'approved' and CM.verdict(F) == 'PASS' for F, st in SHEET_BASE.values()), 'two bodies: four views, hands, expressions, palette, costume, signed: approved'


@case('sheet owner event cannot be reused for another sheet')
def _():
    # A real enrolled throwaway owner may sign each exact fabrication; the
    # same event on different facts must nevertheless be refused by the ledger.
    event='test-different-sheet-event'
    D=[json.loads((b.path.parent/'set.json').read_text()) for b in (TALL,SMALL)]
    S=[SH.sign({k:v for k,v in b.sheet.items() if k!='approval'},OWNER,'2000-01-01T00:00:00Z',event) for b in (TALL,SMALL)]
    first=SH.approval_state(S[0],D[0],TRUST);again=SH.approval_state(S[0],D[0],TRUST)
    other=SH.approval_state(S[1],D[1],TRUST)
    return first[0]==again[0]=='approved' and other[0]=='void' and 'replay' in other[1], str((first,again,other))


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
def _widen(part, by): return lambda S, d, D: S['widths'].update({part: S['widths'][part] * by})
def _longer(by, *joints):
    def change(S, d, D):
        for j in joints: S['offsets'][j] = [v * by for v in S['offsets'][j]]
    return change
def _uneven(source=True, **said):
    def change(S, d, D):
        S['offsets']['Lelbow'][1] *= 1.10; M = json.loads((d / 'model.json').read_text()); M['rest']['Lupper'] *= 1.10; X.save(d / 'model.json', M)
        size = lambda j: float(np.linalg.norm(S['offsets'][j])); src = D['assets'][0]['sources'] if source is True else source
        S['uneven'] = [dict(dict(bone='elbow', left=size('Lelbow'), right=size('Relbow'), sources=src), **said)]
    return change
def _words(S, d, D): _uneven()(S, d, D); S['uneven'] = []; S['asymmetric'] = ['the left arm is longer']
sheet_fault('sheet asymmetry in words only', 'SHT-03', 'not declared', _words)
sheet_fault('sheet uneven bone with wrong lengths', 'SHT-03', 'declared left', _uneven(left=.2))
sheet_fault('sheet uneven bone without a source', 'SHT-01', 'uneven', _uneven(source=[]))
sheet_fault('sheet uneven bone from a panel that is another file', 'SHT-03', 'DSN-03', _uneven(source=[dict(panel='made-up-panel', sha256='1' * 64, region=[0, 0, 9, 9])]))
sheet_fault('sheet uneven said of an even bone', 'SHT-03', 'both sides are alike', lambda S, d, D: S.update(uneven=[dict(bone='knee', left=abs(S['offsets']['Lknee'][1]), right=abs(S['offsets']['Rknee'][1]), sources=D['assets'][0]['sources'])]))
sheet_fault('sheet forearm width wrong', 'SHT-10', 'L forearm width', _widen('forearm', 1.35))
sheet_fault('sheet head width wrong', 'SHT-10', 'head width', _widen('head', 1.3))
sheet_fault('sheet torso depth wrong', 'SHT-10', 'torso depth', _widen('torso', .75))
sheet_fault('sheet foot width wrong', 'SHT-10', 'L foot width', _widen('foot', .7))
sheet_fault('sheet foot length wrong', 'SHT-10', 'foot length', _longer(3., 'Ltoe', 'Rtoe', 'Lball', 'Rball'))
sheet_fault('sheet hand length wrong', 'SHT-10', 'L hand length', _longer(1.4, *(f'{s}{f}{n}' for s in 'LR' for f in SK.FINGERS for n in (1, 2, 3, 4))))
sheet_fault('sheet finger length wrong', 'SHT-10', 'L palm hand proportions', _longer(1.5, *(f'{s}middle{n}' for s in 'LR' for n in (2, 3, 4))))
sheet_fault('sheet finger width wrong', 'SHT-10', 'finger widths', _widen('finger', 1.5))


@case('sheet uneven bone declared with lengths and source')
def _():
    d = Path(tempfile.mkdtemp(dir=T)) / 's'; shutil.copytree(TALL.path.parent, d); p = d / 'sheet.json'; S = json.loads(p.read_text()); D = json.loads((d / 'set.json').read_text()); _uneven()(S, d, D); X.save(p, S); X.settle(p, OWNER)
    F, st = SH.state(p, d / 'panels', TRUST); f = [f for f in F if f['rule'] == 'SHT-03']; return CM.verdict(f) == 'PASS' and 'SHT-04' in fails(F), f"SHT-03 {CM.verdict(f)}; the untouched pictures still show even arms, so SHT-04 fails: {short(says(F, 'SHT-04'))}"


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


@case('sheet size nobody can measure needs a signed review')
def _():
    d = Path(tempfile.mkdtemp(dir=T)) / 's'; shutil.copytree(TALL.path.parent, d); p = d / 'sheet.json'; D = json.loads((d / 'set.json').read_text()); img = cv2.imread(str(d / 'front.png')); lm = json.loads(p.read_text())['views']['front']['landmarks']
    a, b = (np.array(lm[k], int) for k in ('Lknee', 'Rankle')); img[a[1]:b[1], b[0]:a[0]] = (90, 90, 90); cv2.imwrite(str(d / 'front.png'), img)          # a cloth hangs between the shins
    for q in D['assets']: q['sha256'] = CM.sha_file(d / q['file'])
    D['approval'] = dict(assets=[dict(asset=q['id'], sha256=q['sha256']) for q in D['assets']], set_sha256=X.PV.digest(D), by='test'); X.save(d / 'set.json', D); M = json.loads((d / 'model.json').read_text())
    for q in M['parents']: q['sha256'] = next(a_['sha256'] for a_ in D['assets'] if a_['id'] == q['asset'])
    X.save(d / 'model.json', M); X.settle(p, OWNER); F, st = SH.state(p, d / 'panels', TRUST); open_ = [f for f in F if f['verdict'] == 'NEEDS REVIEW']; R_ = [CM.signed(CM.review_facts(f), REVIEWER, '2000-01-01T00:00:00Z', f'size-{n}') for n, f in enumerate(open_)]
    return not fails(F) and st == 'draft' and {f['rule'] for f in open_} == {'SHT-10'} and SH.state(p, d / 'panels', TRUST, R_)[1] == 'approved', f'{short(open_[0]) if open_ else [short(f) for f in F if f["verdict"] == "FAIL"]} -> {st}; reviewed and signed: approved'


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
valid('assembled valid crouch', SMALL, AR.POSES['crouch'], 45, 0, ('ASM-04', 'ASM-08', 'ASM-09', 'ASM-10'))          # thigh and trunk slant past each other: which is in front changes along the crossing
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
def cut(side, name, joint, rows, wide=60, off=0, colour=255):
    """a strip in the colour of the paper through the finished picture; skeleton, masks and marks stay as they were"""
    def picture(img, shows): x, y = (int(round(v)) for v in front().C.project(front().P[side + joint])[0]); y += off; at = img[y - rows // 2:y + rows // 2 + 1, x - wide:x + wide]; at[(at != 255).any(axis=2)] = colour; return img
    return picture
def _figure(ev, d): m = np.any([cv2.imread(str(d / q['visible']['path']), 0) > 127 for q in ev['observed']['parts']], axis=0); ev['figure'] = X.png(d / 'figure.png', m.astype(np.uint8) * 255)          # the outline as it was before the cut
fault('asm ink cut at the wrist', 'ASM-05', 'R hand-R forearm', picture=cut('R', 'hand', 'wrist', 3))
fault('asm ink cut one row at the wrist', 'ASM-05', 'R hand-R forearm', picture=cut('R', 'hand', 'wrist', 1))
fault('asm ink cut at the ankle', 'ASM-05', 'L foot-L shin', picture=cut('L', 'foot', 'ankle', 3))
fault('asm ink cut at the ankle, seven rows', 'ASM-05', 'L foot-L shin', picture=cut('L', 'foot', 'ankle', 7))
fault('asm ink cut at the wrist, old silhouette', 'ASM-05', 'R hand-R forearm', picture=cut('R', 'hand', 'wrist', 7), edit=_figure)
fault('asm old silhouette', 'ASM-01', 'silhouette is not of this picture', picture=cut('R', 'hand', 'wrist', 7), edit=_figure)
fault('asm ink cut through the shin', 'ASM-02', 'L shin', picture=cut('L', 'shin', 'knee', 3, off=70))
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
def _exchange_ids(ev, d):
    for side in ('expected', 'observed'): a, b = (row(ev, k, 'hand', side) for k in 'LR'); a['id'], b['id'] = b['id'], a['id']
def _exchange_layers(ev, d): a, b = (row(ev, k, 'foot') for k in 'LR'); a['layer'], b['layer'] = b['layer'], a['layer']
def _version(v):
    def edit(ev, d): ev['bound_to']['layers'][3]['version'] = v
    return edit
def _hidden_with(mask):
    def edit(ev, d):
        e = row(ev, 'R', 'hand', 'expected'); head = row(ev, 'C', 'head'); e.update(state='occluded', occluded_by=[head['id']]); ref = head['visible']
        if mask == 'other': m = cv2.imread(str(d / ref['path']), 0); m = np.roll(m, 3, 1); m[~(cv2.imread(str(d / ref['path']), 0) > 127)] = 0; ref = X.png(d / 'claimed.png', m)          # nearly the head's, in a file of its own
        ev['observed']['parts'].append(dict(id=e['id'], layer=e['id'], visible=None, amodal=ref, landmarks={}))
    return edit
fault('asm hand ids exchanged', 'ASM-01', 'actor.side.part', edit=_exchange_ids)
fault('asm layers exchanged', 'ASM-01', 'the canonical one is', edit=_exchange_layers)
fault('asm layer version changed', 'ASM-01', 'canonical ones', edit=_version(9001))
fault('asm layer version true', 'ASM-01', 'canonical ones', edit=_version(True))
fault('asm layer fingerprint of another making', 'ASM-01', 'canonical ones', edit=lambda ev, d: [l.update(fingerprint='7' * 64) for l in ev['bound_to']['layers']])
fault('asm mask of another part', 'ASM-01', 'has the mask of', layers=_drop, edit=_hidden_with('same'))
fault('asm hidden claim with the mask of the head', 'ASM-13', 'R hand', layers=_drop, edit=_hidden_with('same'))
fault('asm hidden claim with a mask elsewhere', 'ASM-13', 'not where the body', layers=_drop, edit=_hidden_with('other'))


@case('asm true in place of a number')
def _():
    s = front(); out = []
    for k, v in (('frame', True), ('i', True), ('frame', 1.0), ('fps', [24, True]), ('fps', 24.0)):
        w = dict(s.when, frame=1, i=1, fps=[24, 1] if k != 'fps' or v == 24.0 else [24, 1]); good = s.run(when=w, edit=lambda ev, d: ev.update(w)); F = s.run(when=w, edit=lambda ev, d: ev.update(dict(w, **{k: v}))); out.append(caught(good, F, 'ASM-01', k)[0] and CM.verdict(good) == 'PASS')
        G = s.run(when=dict(w, **{k: v}), edit=lambda ev, d: ev.update(dict(w, **{k: v}))); out.append('ASM-01' in fails(G))          # both sides wrong together
    return all(out), f'{sum(out)} of {len(out)}: true, 1.0 and 24.0 are refused as frame, sample or rate, on one side or on both; {short(says(F, "ASM-01"))}'


@case('asm hidden behind something not nearer')
def _():
    s = near()
    def edit(ev, d): e = row(ev, 'R', 'forearm', 'expected'); e.update(state='occluded', occluded_by=[f'{TALL.who}.C.torso', f'{TALL.who}.C.pelvis', f'{TALL.who}.R.thigh', f'{TALL.who}.L.thigh'])
    def drop(L): del L['R', 'forearm']
    return caught(s.base, s.run(layers=drop, edit=edit), 'ASM-13', 'not nearer')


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
    F = front().run(source='renderer'); a, b = (says(F, r, 'NEEDS REVIEW', 'trusted') for r in ('ASM-08', 'ASM-09')); return a is not None and b is not None and not fails(F), f'{short(a)} / {short(b)}'


def untrusted(name, **kw):
    @case(name)
    def _():
        F = front().run(**kw); asm = [f for f in F if f['rule'].startswith('ASM') and f['rule'] != 'ASM-01']; f = says(F, 'ASM-15', 'NEEDS REVIEW'); return f is not None and CM.verdict(F) == 'NEEDS REVIEW' and not fails(F) and not any(f['verdict'] == 'PASS' for f in asm), f'{len(asm)} findings, not one PASS: {short(f)}'
untrusted('asm renderer relabelled as observer', source='renderer', edit=lambda ev, d: ev['observed'].update(source='observer'))
def _nudged(ev, d): _copied_marks(ev, d); next(iter(ev['observed']['parts'][0]['landmarks'].values()))[0] += .5
untrusted('asm copied marks moved half a pixel', edit=_nudged, trusted=False)
untrusted('asm observer named but not trusted', trusted=False)


_real, _lock = {}, threading.Lock()
def real():
    """the same scene through the real studio/observer.py: an observer lent with test_list, run in a process of its own on the picture alone. This one does
    not see: it looks the picture up in a table made for this test. So it proves the way a run is recorded and checked, and nothing about seeing."""
    with _lock:
        if _real: return _real
        d = T / 'real'; s = front(); gone = lambda L: L.pop(('L', 'hand')); shots = {}
        for name, sc, change in (('tall', s, None), ('small', front(SMALL), None), ('tall, no hand', s, gone), ('small, no hand', front(SMALL), gone)):
            L = sc.paint(); change and change(L); shots[name] = sc.draw(L, d / name.replace(', ', '-').replace(' ', '-'))
        folder = lambda n: d / n.replace(', ', '-').replace(' ', '-'); raw = lambda n: (folder(n) / shots[n]['image']['path']).read_bytes(); again = lambda b: cv2.imencode('.png', cv2.imdecode(np.frombuffer(b, np.uint8), 1))[1].tobytes()
        table = {CM.sha_bytes(again(raw(n))): [dict(id=p['id'], landmarks=p['landmarks'], visible_png=base64.b64encode((folder(n) / p['visible']['path']).read_bytes()).decode()) for p in e['observed']['parts']] for n, e in shots.items()}
        eye = d / 'eye.py'; eye.write_text('import sys, json, hashlib\nT = json.loads(' + repr(json.dumps(table)) + ')\njson.dump(dict(parts=T[hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest()]), open(sys.argv[2], "w"))\n')
        def launch(job, picture):
            with tempfile.TemporaryDirectory(dir=T) as w:
                (Path(w) / 'picture.png').write_bytes(again(picture)); q = subprocess.Popen([sys.executable, '-I', job['script'], 'picture.png', 'seen.json'], cwd=w); job.update(pid=q.pid, exit=q.wait()); return json.loads((Path(w) / 'seen.json').read_text())
        hand = lambda there: lambda parts: any(i.endswith('.L.hand') for i in parts) == there
        entry = dict(command=[str(eye)], version='1', code=OB.code_digest(eye)); entry['tested'] = OB.try_out(entry, [(n, 'fault' if 'no hand' in n else 'control', raw(n), hand('no hand' not in n)) for n in shots], launch)
        def judged(units=None, edit=None, mapedit=None, omit=False):
            ev = copy.deepcopy(shots['tall']); job = OB.begin('made-up reader'); parts = OB.parts_of(launch(job, raw('tall')), folder('tall')); pixels = cv2.imdecode(np.frombuffer(raw('tall'), np.uint8), 1).tobytes()
            ev['observed'] = dict(source='observer', observer=dict(name='made-up reader', version='1'), parts=parts, receipt=OB.finish(job, raw('tall'), pixels, s.when, AS.observation_artifact(s.now), units or owed(ev), parts, job['pid'], job['exit']))
            mapping=AS.observation_mapping(ev,s.now,s.when,owed(ev))
            if mapedit: mapedit(mapping)
            if omit: mapping=None
            if edit: edit(ev, folder('tall'))
            return AS.judge(ev, folder('tall'), s.b.skel, s.P, s.cam, s.b.sheet, s.b.who, s.facing, s.now, (), TRUST, s.when, observation_mapping=mapping)
        ids = owed(shots['tall'])
        def renderer(ev, d): ev['observed']['parts'] = copy.deepcopy(shots['tall']['observed']['parts']); _nudged(ev, d)          # the renderer's own labels under the observer's receipt
        with OB.test_list({'made-up reader': entry}):
            _real.update(good=judged(), fewer=judged(ids[1:]), more=judged(ids + ['somebody.L.hand']), other=judged(sorted(set(ids[1:]) | {'somebody.L.hand'})), nudged=judged(edit=_nudged), renderer=judged(edit=renderer),
                         bound=judged(edit=lambda ev, d: ev['bound_to'].update(plan='8' * 64)), bare=judged(edit=lambda ev, d: ev['observed'].pop('receipt')),
                         missing_map=judged(omit=True), stale_map=judged(mapedit=lambda m:m.update(observed='8'*64)),
                         foreign_map=judged(mapedit=lambda m:m['parts'][ids[0]].update(id='foreign')),
                         wrong_clock_map=judged(mapedit=lambda m:m['clock'].update(frame=1)))
        _real['after'] = OB.enrolled('made-up reader')[0]; return _real
def refused_(F, why): f = says(F, 'ASM-15', 'NEEDS REVIEW'); return f is not None and why in f['observed'] and CM.verdict(F) != 'PASS' and not any(f['verdict'] == 'PASS' for f in F if f['rule'].startswith('ASM') and f['rule'] != 'ASM-01')


@case('asm run of a lent observer is trusted')
def _():
    r_ = real(); F = r_['good']; own = sorted({f['rule'] for f in F if f['verdict'] == 'PASS' and f['rule'].startswith('ASM')}); left = sorted({f['rule'] for f in F if f['verdict'] == 'NEEDS REVIEW'})
    return OB.__file__.endswith('studio/observer.py') and says(F, 'ASM-15', 'PASS') is not None and 'TEST LIST' in says(F, 'ASM-15', 'PASS')['observed'] and not fails(F) and {'ASM-01', 'ASM-02', 'ASM-05', 'ASM-06', 'ASM-09'} <= set(own) and r_['after'] is None, f'passes {own}; left for review {left}; no FAIL; off the list again afterwards'


@case('asm receipt for other parts')
def _(): r_ = real(); return all(refused_(r_[k], 'other parts than the ones owed') for k in ('fewer', 'more', 'other')), short(says(r_['fewer'], 'ASM-15', 'NEEDS REVIEW'))


@case('asm copied marks under a real receipt')
def _(): r_ = real(); return all(refused_(r_[k], 'not the ones its observer gave') for k in ('nudged', 'renderer')) and refused_(r_['bare'], 'no receipt') and 'ASM-01' in fails(r_['bound']), short(says(r_['nudged'], 'ASM-15', 'NEEDS REVIEW'))


@case('asm raw observer requires exact separate runner map')
def _():
    r=real(); a=r['missing_map']; faults=[r[k] for k in ('stale_map','foreign_map','wrong_clock_map')]
    return refused_(a,'separately bound runner observation map') and all('ASM-01' in fails(f) and refused_(f,'separately bound runner observation map') for f in faults), 'missing map held open; stale/foreign/wrong-clock maps fail ASM-01'

@case('asm optional layer actor metadata cannot contradict canonical')
def _():
    s=front(); return caught(s.base,s.run(edit=lambda e,d:e['bound_to']['layers'][0].update(actor='other',side='R',part='hand')),'ASM-01','canonical ones')

@case('asm optional sheet metadata cannot contradict canonical')
def _():
    s=front(); return caught(s.base,s.run(edit=lambda e,d:e['bound_to'].update(sheet='8'*64)),'ASM-01','sheet')

@case('asm no observer module')
def _():
    out = []
    class Says:
        def __init__(self, answer): self.answer = answer
        def trusted(self, *a):
            if self.answer == 'raise': raise RuntimeError('no receipt store')
            return self.answer
    for module in (None, Says((1, 'one')), Says(('yes', '')), Says((False, 'no')), Says('raise'), Says(None)): out.append(AS._trust(type('C', (), dict(ev=dict(image=dict(path='a', sha256='b')), observed={}, claims={}, actor=TALL.who, expected=[('L', 'hand')], bound=front().now, skel=TALL.skel, sheet=TALL.sheet))(), {}, module))
    return not any(ok for ok, _ in out), '; '.join(w for _, w in out)[:300]


# paint in the colour of the paper
def _spot(side, name, half=6):
    def picture(img, shows): ys, xs = np.nonzero(shows[side, name]); y, x = int(np.median(ys)), int(np.median(xs)); img[y - half:y + half + 1, x - half:x + half + 1] = 255; return img
    return picture
def _white(side, name, value=255):
    def picture(img, shows): img[shows[side, name]] = value; return img
    return picture
def open_(name, rule, entity, sc=front, **kw):
    """must be NEEDS REVIEW under this rule, which had nothing open before"""
    @case(name)
    def _(): s = sc(TALL); F = s.run(**kw); f = says(F, rule, 'NEEDS REVIEW', entity); return f is not None and says(s.base, rule, 'NEEDS REVIEW', entity) is None and CM.verdict(F) != 'PASS', short(f) + f'; verdict {CM.verdict(F)}'
open_('asm strip of a strange colour at the wrist', 'ASM-05', 'colour of neither', picture=cut('R', 'hand', 'wrist', 1, colour=(60, 170, 220)))
open_('asm hole in the colour of the background', 'ASM-14', 'L.thigh', picture=_spot('L', 'thigh'))
open_('asm small hole in the colour of the background', 'ASM-14', 'L.thigh', picture=_spot('L', 'thigh', 1))
open_('asm hole with a silhouette that hides it', 'ASM-14', 'L.thigh', picture=_spot('L', 'thigh'), edit=_figure)
fault('asm sleeve in the colour of the background', 'ASM-14', 'L.forearm', picture=_white('L', 'forearm', 246))
open_('asm odd patch in a part', 'ASM-12', 'torso', picture=lambda img, shows: _tint(img, shows['C', 'torso']))
def _tint(img, m): ys, xs = np.nonzero(m); y, x = int(np.median(ys)), int(np.median(xs)); img[y - 14:y + 15, x - 20:x + 21] = (60, 170, 70); return img


@case('asm hole cut out of the mask too')
def _():
    s = front(); L = s.paint(); l = L['L', 'thigh']; ys, xs = np.nonzero(l.mask); y, x = int(np.median(ys)), int(np.median(xs)); l.mask[y - 5:y + 6, x - 5:x + 6] = False; f = says(s.run(layers=L), 'ASM-14', 'NEEDS REVIEW', 'thigh'); return f is not None, short(f)


@case('asm body in the colours of the paper')
def _():
    """the sheet itself makes the sleeve nearly white: nothing may be read off it, and nothing may fail for it"""
    b = copy.copy(TALL); b.sheet = copy.deepcopy(TALL.sheet); b.sheet['palette']['neutral']['forearm'] = [250, 250, 250]; s = front(); ev_dir = Path(tempfile.mkdtemp(dir=T)); ev = s.draw(s.paint(), ev_dir, picture=lambda img, shows: _white('R', 'forearm', 250)(_white('L', 'forearm', 250)(img, shows), shows)); OBSERVER.enroll(ev, s.when, s.now)
    F = AS.judge(ev, ev_dir, b.skel, s.P, s.cam, b.sheet, b.who, s.facing, s.now, (), TRUST, s.when); seam = [says(F, 'ASM-05', 'NEEDS REVIEW', n) for n in ('L forearm-L upperarm', 'L hand-L forearm')]; return all(seam) and not says(F, 'ASM-05') and not says(F, 'ASM-05', 'PASS', 'forearm') and CM.verdict(F) != 'PASS', '; '.join(short(q) for q in seam)


@case('asm picture on a mixed background')
def _():
    def sky(img, shows):
        m = np.any(list(shows.values()), axis=0); h, w = m.shape; t = np.linspace(0, 1, h)[:, None]; back = np.stack([np.broadcast_to(30 + 20 * t, (h, w)), np.broadcast_to(150 + 90 * t, (h, w)), np.broadcast_to(120 + 60 * t, (h, w))], 2).astype(np.uint8); return np.where(m[:, :, None], img, back)
    def with_cut(img, shows): x, y = (int(round(v)) for v in front().C.project(front().P['Rwrist'])[0]); out = sky(img, shows); out[y - 2:y + 3, x - 60:x + 60] = out[y - 2:y + 3, :1]; return out
    good, bare, bad = front().run(picture=sky, edit=_figure), front().run(picture=sky), front().run(picture=with_cut, edit=_figure); f = says(bad, 'ASM-05', 'NEEDS REVIEW', 'R hand-R forearm')
    return CM.verdict(good) == 'PASS' and CM.verdict(bare) == 'NEEDS REVIEW' and f is not None, f'with its silhouette {CM.verdict(good)}; without one {CM.verdict(bare)}; cut at the wrist: {short(f)}'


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
    def edit(ev, d): ev['observed']['parts'].append(dict(id=TALL.who + '.L.forearm', amodal=None, visible=None, layer=TALL.who + '.L.forearm', landmarks=dict(Lelbow=[360, 400], Lwrist=[360, 480])))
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
        self.b = b; self.items = AR.items(b.skel, self.size); self.dir = T / 'suite'; self.layers = X.layers(b.sheet, b.who)
        with ThreadPoolExecutor(WORKERS) as pool: self.sources = dict(pool.map(lambda i: (i['key'], self.make(i)), self.items)); self.judged = dict(pool.map(lambda i: (i['key'], self.judge(self.sources, i['key'])), self.items))
        raw = [f for F in self.judged.values() for f in F if f['verdict'] == 'NEEDS REVIEW']; self.open = len(raw)
        self.unreviewed = self.end(); wanted = [f for f in raw if f['missing']] + [f for f in self.unreviewed['findings'] if f['rule'] == 'ART-01' and f['verdict'] == 'NEEDS REVIEW']
        with ThreadPoolExecutor(WORKERS) as pool: self.reviews = list(pool.map(lambda nf: CM.signed(CM.review_facts(nf[1]), REVIEWER, '2000-01-01T00:00:00Z', f'suite-{nf[0]}'), enumerate(wanted)))
        self.done = self.end(reviews=self.reviews)
    def make(self, i, layers=None, item=None):
        P, M = self.b.skel.fk(i['pose'], frames=True); L = X.paint(self.b.skel, self.b.sheet, P, M, i['camera']); d = Path(tempfile.mkdtemp(dir=T))
        if layers: layers(L)
        img, shows = X.compose(L); ev = X.evidence(d, self.b.skel, self.b.sheet, self.b.who, P, i['camera'], L, img, shows, AR.binding(item or i, self.b.sha, self.b.sheet_sha, self.layers), AR.when(i)); OBSERVER.enroll(ev, AR.when(i), AR.binding(item or i, self.b.sha, self.b.sheet_sha, self.layers)); return dict(evidence=ev, base=d, layers=self.layers)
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


@case('suite poses inside provisional limits need a review')
def _():
    s = suite(); R_ = [r for r in s.reviews if r['rule'] != 'ART-01']; r = s.end(reviews=R_); f = says(r['findings'], 'ART-01', 'NEEDS REVIEW', 'provisional'); moved_ = [dict(i, pose=dict(i['pose'], Lelbow=dict(flex=7))) if i['key'] == 'neutral@0' else i for i in s.items]; other = s.end(reviews=s.reviews, items=moved_)
    return not r['ready'] and f is not None and s.done['ready'] and says(other['findings'], 'ART-01', 'NEEDS REVIEW') is not None and len(s.done['not_modelled']) == len(NM.NOT_MODELLED), f'{short(f)}; a review given for one pose list is not taken for another'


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
    names = {n for n, _ in CASES}; bad = []; rows = [r for m in (SK, SH, AS, AR, NM) for r in m.REGISTRY]; fields = {'id', 'family', 'purpose', 'applies_to', 'inputs', 'unit', 'tolerance', 'tolerance_source', 'department', 'severity', 'controls', 'faults'}
    for m in (SK, SH, AS, AR, NM): bad += [f'{m.__name__}: {x}' for x in set(m.WANT) ^ {r['id'] for r in m.REGISTRY}] + ([] if m.VERSION else [m.__name__])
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
    with ThreadPoolExecutor(WORKERS) as pool:
        for name, ok, text in pool.map(run, todo): bad += not ok; print(('ok   ' if ok else 'FAIL ') + f'{name}  |  {text[:420]}', flush=True)
    print(f"{len(todo) - bad} of {len(todo)} cases ok in {time.time() - START:.0f} s"); sys.exit(1 if bad or not todo else 0)
