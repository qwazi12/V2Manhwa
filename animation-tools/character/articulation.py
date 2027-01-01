"""ARTICULATION SUITE AND READINESS: the poses and views a drawn character must pass, assembled, before anyone may animate it.

    items(skel)                     the list: every pose in every view, built from the skeleton. Each has the joints, the facing and the camera to draw it with
    readiness(skeleton_path, sheet_path, sources, ...)      -> {"ready", "verdict", "construction", "findings", "blocking"}
    sources = {item key: {"evidence": parts-2 data, "base": folder of its files, "layers": the canonical list, "observation_mapping": separately supplied runner association (if observed), see character/assembly.py IDENTITY}}

A pose or view with no assembled picture blocks. So does a draft sheet: a draft can be built and tested ("construction"), never animated ("ready").
Every picture is bound to hashes this file works out itself, from the skeleton file, the pose, the camera and this list.

ART-01 AND THE LIMITS. Most poses use movements whose limits are provisional (character/skeleton.py): no source stands behind them. Such a pose is NEEDS REVIEW. A
signed review can accept it, for exactly these poses on exactly this skeleton and sheet. A pose outside any limit fails and no review helps.

NOT COMPLETE ANATOMY. Ready means: ready for what character/notmodelled.py lists as modelled. The result carries the list of what is not.

THE POSES are generic angles of a human body, not taken from any story: they exist to bend every limb, on both sides, in the ways the actions
do. They are engineering choices. They prove that a character holds together, not that a walk or a run is well acted.
Reach and grip are not typed: the arm is solved to a point given as a share of the body's own arm length."""
import json, math
from pathlib import Path
import cv2, numpy as np
from common import Tally, guarded, look_at, point, register, reviewed, sha_data, sha_file, stamp, verdict
import assembly as AS, notmodelled as NM, sheet as SH, skeleton as SK

VERSION = 'art-4'
TURN = tuple(k * 22.5 if k <= 8 else k * 22.5 - 360 for k in range(16))          # 0 faces the viewer, 90 screen right, 180 away
def two(**a): return {s + j: dict(m) for s in 'LR' for j, m in a.items()}
def spine(flex, twist=0): return {j: dict(flex=flex / 3, twist=twist / 3) for j in SK.GROUPS['spine']}
FIST = {f'{s}{f}{n}': dict(flex=v) for s in 'LR' for f in SK.FINGERS[1:] for n, v in ((1, 65), (2, 80), (3, 45))} | {f'{s}thumb{n}': m for s in 'LR' for n, m in ((1, dict(opp=40, flex=8)), (2, dict(flex=30)), (3, dict(flex=30)))}
STAND = two(shoulder=dict(abd=22, rot=10), elbow=dict(flex=6, pron=80), hip=dict(abd=8))
POSES = {
    'neutral': STAND,
    'walk contact': {**spine(3, 6), 'Lhip': dict(flex=26), 'Lknee': dict(flex=4), 'Lankle': dict(flex=4), 'Rhip': dict(flex=-16), 'Rknee': dict(flex=14), 'Rball': dict(flex=20), 'Lshoulder': dict(flex=-20, abd=6), 'Rshoulder': dict(flex=22, abd=6), 'Lelbow': dict(flex=15), 'Relbow': dict(flex=22)},
    'walk passing': {**spine(3), 'Lhip': dict(flex=4), 'Lknee': dict(flex=6), 'Rhip': dict(flex=22), 'Rknee': dict(flex=52), 'Lshoulder': dict(flex=3, abd=6), 'Rshoulder': dict(flex=-3, abd=6), 'Lelbow': dict(flex=16), 'Relbow': dict(flex=16)},
    'run drive': {**FIST, **spine(10, 9), 'Lhip': dict(flex=72), 'Lknee': dict(flex=92), 'Rhip': dict(flex=-14), 'Rknee': dict(flex=10), 'Rankle': dict(flex=-28), 'Rball': dict(flex=25), 'Lshoulder': dict(flex=-45, abd=8), 'Rshoulder': dict(flex=40, abd=8), 'Lelbow': dict(flex=85), 'Relbow': dict(flex=95)},
    'run catch': {**FIST, **spine(9), 'Lhip': dict(flex=38), 'Lknee': dict(flex=28), 'Rhip': dict(flex=5), 'Rknee': dict(flex=95), 'Rankle': dict(flex=-20), 'Lshoulder': dict(flex=-20, abd=8), 'Rshoulder': dict(flex=18, abd=8), 'Lelbow': dict(flex=88), 'Relbow': dict(flex=90)},
    'bend': {**spine(60), **two(hip=dict(flex=40), knee=dict(flex=12), shoulder=dict(flex=75)), 'neck': dict(flex=-20)},
    'crouch': {**spine(30), **two(hip=dict(flex=105, abd=12), knee=dict(flex=125), ankle=dict(flex=22), shoulder=dict(flex=60, abd=8), elbow=dict(flex=35)), 'neck': dict(flex=-15)},
    'brace': {**spine(12), 'Lhip': dict(flex=58), 'Lknee': dict(flex=62), 'Lankle': dict(flex=10), 'Rhip': dict(flex=-18), 'Rknee': dict(flex=12), 'Rankle': dict(flex=8), 'Rball': dict(flex=15), **two(shoulder=dict(flex=72, abd=8), elbow=dict(flex=38), wrist=dict(flex=-55))},
    'recover': {**spine(18), 'Lhip': dict(flex=88), 'Lknee': dict(flex=92), 'Rhip': dict(flex=-4), 'Rknee': dict(flex=88), 'Rankle': dict(flex=-30), 'Lshoulder': dict(flex=35, abd=8), 'Rshoulder': dict(flex=15, abd=10), 'Lelbow': dict(flex=40), 'Relbow': dict(flex=30)},
}
MIRROR = ('walk contact', 'walk passing', 'run drive', 'run catch')          # the other foot too: near and far limbs change places
ACTIONS = ('neutral', 'turn', 'walk', 'run', 'bend', 'crouch', 'reach', 'grip', 'brace', 'recover')          # what the brief asks for; the first word of an item's name is its action
WANT = {
    'ART-01': 'every pose of the suite can be built on this skeleton inside its limits, and every action is in the list',
    'ART-02': 'through the whole turn left stays left: the drawn spread of shoulders and hips follows the angle of the view',
    'ART-03': 'every pose and view has its own drawing: none used twice, none mirrored from another side of a body whose sides differ',
    'ART-04': 'every pose and view has an assembled picture, and it passes the assembled-character gate',
    'ART-05': 'the character sheet is approved as it is now, and the skeleton was built from exactly it',
}


def mirrored(pose): return {({'L': 'R', 'R': 'L'}[j[0]] + j[1:] if j[0] in 'LR' else j): {m: (-v if j[0] not in 'LR' and m in ('side', 'twist', 'turn') else v) for m, v in a.items()} for j, a in pose.items()}


def _solved(skel, name):
    """reach (one arm, open hand, up and forward) and grip (both hands closed on a bar in front). -> (pose, why it cannot be built)"""
    arm = skel.length('Relbow') + skel.length('Rwrist')
    if name == 'reach': pose = {**spine(6), 'Lshoulder': dict(abd=8), 'Lelbow': dict(flex=10)}; goals = {'Rwrist': (0., .25, .88)}
    else: pose = {**FIST, **spine(5)}; goals = {'Rwrist': (.12, -.15, .72), 'Lwrist': (-.12, -.15, .72)}
    for limb, (inward, up, forward) in goals.items():
        at = skel.fk(pose)[limb[0] + 'shoulder']; got = skel.reach(pose, limb, at + arm * np.array([inward, up, forward]))
        if not got['ok']: return pose, got['why']
        pose = got['pose']
    return pose, ''


def items(skel, size=(720, 900)):
    """size: width and height of the pictures. [{key, action, view, yaw, pose, joints, facing, camera, problem}]"""
    out = []; named = {n: (p, '') for n, p in POSES.items() if n != 'neutral'}
    for n in MIRROR: named[n + ' other side'] = (mirrored(POSES[n]), '')
    for n in ('reach', 'grip'): named[n] = _solved(skel, n)
    todo = [('neutral' if yaw == 0 else 'turn', yaw, STAND, '') for yaw in TURN] + [(n, yaw, p, why) for n, (p, why) in named.items() for yaw in (90, 45) + ((0,) if n == 'reach' else ())]
    for name, yaw, pose, why in todo:
        posed = skel.grounded(dict(pose, root=dict(yaw=yaw))); P = skel.fk(posed); mid = np.array([0, skel.height / 2, 0]); width, height = size
        fov = 2 * math.degrees(math.atan(.62 * width / height / 5))         # five body heights away, the standing body about 80 percent of the picture
        out.append(dict(key=f'{name}@{yaw:g}', action=name.split()[0], view=f'yaw {yaw:g}', yaw=yaw, pose=posed, joints=P, facing=SK.root_matrix(yaw) @ np.array([0, 0, 1.]), camera=look_at(mid + [0, 0, 5 * skel.height], mid, fov, width, height), problem=why))
    return out


def binding(item, skeleton_sha, sheet_sha, layers=None):
    """what a picture of this item must be bound to"""
    return dict(motion=sha_data(item['pose']), skeleton=skeleton_sha, camera=sha_data(item['camera']), plan=sha_data([VERSION, item['key']]), sheet=sheet_sha, layers=layers)
def when(item): return dict(shot='articulation', frame=0, i=0, fps=[24, 1])


# ------------------------------------------------------------------------------------------------ the rules
def _poses(who, skel, suite):
    s = Tally('ART-01', who, WANT['ART-01'], [i['key'] for i in suite] + [f'action {a}' for a in ACTIONS], 'pose')
    for i in suite:
        F = SK.check_pose(skel, i['pose']) + SK.check_joints(skel, i['joints'], i['facing']); worst = verdict(F); why = i['problem'] or '; '.join(f"{f['entity']}: {f['observed']}" for f in F if f['verdict'] == worst)[:300]
        if i['problem'] or worst == 'FAIL': s.bad(i['key'], why)
        elif worst != 'PASS': s.ask(i['key'], why)
        else: s.ok(i['key'])
    for a in ACTIONS: s.ok(f'action {a}') if any(i['action'] == a for i in suite) else s.bad(f'action {a}', 'not in the list')
    return s.close(f'{len(suite)} poses and views, all inside the chart')


def _marks(source, side, joint):
    """where the picture's observer marked a joint, or None"""
    parts = (source.get('evidence') or {}).get('observed', {}).get('parts', []); name = {'shoulder': 'upperarm', 'hip': 'thigh'}[joint]
    p = next((p for p in parts if str(p.get('id', '')).endswith(f'.{side}.{name}')), None); at = (p or {}).get('landmarks', {}).get(side + joint)
    return np.array(at, float) if point(at, 2) else None


def _turn(who, skel, suite, sources, judged):
    turn = [i for i in suite if i['action'] in ('neutral', 'turn')]; s = Tally('ART-02', who, WANT['ART-02'], [f"{i['key']} {a}s" for i in turn for a in ('shoulder', 'hip')], 'view of the turn')
    for i in turn:
        for a in ('shoulder', 'hip'):
            e = f"{i['key']} {a}s"; L, R = (_marks(sources.get(i['key']) or {}, k, a) for k in 'LR')
            if L is None or R is None:
                hidden = any(f['verdict'] == 'NOT APPLICABLE' and f['rule'] == 'ASM-06' and any(u.endswith(k + a) for u in f['units'] for k in 'LR') for f in judged.get(i['key'], []))
                s.skip(e, 'occluded') if hidden else s.ask(e, 'the picture gives no left or no right mark')
                continue
            full = abs(np.linalg.norm(i['joints']['L' + a] - i['joints']['R' + a])) * AS.Camera(i['camera']).project((i['joints']['L' + a] + i['joints']['R' + a]) / 2)[1]
            seen, want = (L[0] - R[0]) / full, math.cos(math.radians(i['yaw']))
            if abs(seen - want) > SH.SIDE_TOL: s.bad(e, f'L is {seen:+.2f} of the full spread to screen right; this view gives {want:+.2f}' + ('. Left and right are exchanged' if seen * want < 0 and abs(want) > .3 else ''))
            else: s.ok(e)
    return s.close(f'{len(turn)} views, one body turning')


def _drawings(who, suite, sources, sheet):
    s = Tally('ART-03', who, WANT['ART-03'], [i['key'] for i in suite], 'picture'); by = {}; small = {}
    for i in suite:
        v = sources.get(i['key'])
        if not v or not v.get('evidence'): s.ask(i['key'], 'no picture'); continue
        image = v['evidence'].get('image') or {}; path = Path(v['base']) / str(image.get('path'))
        if not path.is_file(): s.ask(i['key'], 'the picture is not there'); continue
        sha = sha_file(path)
        if sha in by: s.bad(i['key'], f'the same picture stands in for {by[sha]}')
        by.setdefault(sha, i['key']); img = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if i['action'] in ('neutral', 'turn'): small[i['key']] = cv2.resize(img, None, fx=.3, fy=.3, interpolation=cv2.INTER_AREA) if img is not None else None
    keys = [k for k, img in small.items() if img is not None]
    for n, a in enumerate(keys):
        for b in keys[n + 1:]:
            how = SH.same_drawing(small[a], small[b])
            if how == 'the same' or how and SH.differs(sheet): s.bad(b, f'it is {how} of {a}' + (f", but the sides differ: {', '.join(SH.differs(sheet))}" if how != 'the same' else ''))
            elif how: s.ask(b, f'it is {how} of {a}; the sheet says both sides are alike, so a person must say whether that is right')
    for i in suite: s.ok(i['key'])
    return s.close(f'{len(by)} different pictures')


def _assembled(who, suite, judged):
    s = Tally('ART-04', who, WANT['ART-04'], [i['key'] for i in suite], 'pose and view')
    for i in suite:
        F = judged.get(i['key'])
        if not F: s.ask(i['key'], 'no assembled picture of this pose and view'); continue
        v = verdict(F); why = '; '.join(dict.fromkeys(f"{f['rule']} {f['entity'].split('|', 1)[-1]}: {f['observed']}" for f in F if f['verdict'] == v))[:300]
        if v == 'PASS': s.ok(i['key'])
        else: (s.bad if v == 'FAIL' else s.ask)(i['key'], why)
    return s.close(f'{len(suite)} assembled pictures pass')


def _approved(who, skel, sheet_sha, sheet_state):
    s = Tally('ART-05', who, WANT['ART-05'], ['sheet', 'skeleton'], 'approval')
    if sheet_state == 'approved': s.ok('sheet')
    else: (s.ask if sheet_state == 'draft' else s.bad)('sheet', f'the character sheet is {sheet_state}')
    if skel.data['sheet']['sha256'] != sheet_sha: s.bad('skeleton', 'stale: it was built from another version of the sheet')
    else: s.ok('skeleton')
    return s.close('approved, and the skeleton belongs to it')


# ------------------------------------------------------------------------------------------------ readiness
def judge_items(suite, skel, skeleton_sha, sheet, sheet_sha, sources, only=None):
    """the assembled-character gate on every item that has a picture -> {key: findings}"""
    out = {}
    for i in suite:
        v = sources.get(i['key'])
        if not v or not v.get('evidence') or only is not None and i['key'] not in only: continue
        b = binding(i, skeleton_sha, sheet_sha, v.get('layers'))
        out[i['key']] = AS.judge(v['evidence'], v['base'], skel, i['joints'], i['camera'], sheet, sheet['character'], i['facing'], b, when=when(i), observation_mapping=v.get('observation_mapping'))
    return out


def _bare(F): return [dict(f, evidence=dict(kind=f['evidence']['kind'])) for f in F]


def conclude(suite, skel, skeleton_sha, sheet, sheet_sha, sources, judged, sheet_findings, sheet_state, reviews=(), trust=None):
    who = sheet['character']; judged = {k: reviewed(F, reviews, trust, never=('ASM-01', 'ASM-02')) for k, F in judged.items()}; F = []
    for rule, fn, args in (('ART-01', _poses, (skel, suite)), ('ART-02', _turn, (skel, suite, sources, judged)), ('ART-03', _drawings, (suite, sources, sheet)), ('ART-04', _assembled, (suite, judged)), ('ART-05', _approved, (skel, sheet_sha, sheet_state))):
        F += guarded(rule, who, WANT[rule], fn, who, *args)
    F = stamp(F, 'articulation suite', sha_data([(k, (v.get('evidence') or {}).get('image', {}).get('sha256')) for k, v in sorted(sources.items())]), 'character/articulation.py', VERSION, 'assembled pictures', parents=[skeleton_sha, sheet_sha])
    poses = stamp([f for f in _bare(F) if f['rule'] == 'ART-01'], 'pose list', sha_data([(i['key'], i['pose']) for i in suite]), 'character/articulation.py', VERSION, 'posed skeleton', parents=[skeleton_sha, sheet_sha])          # bound to the poses, not to the pictures
    F = reviewed(poses, reviews, trust) + [f for f in F if f['rule'] != 'ART-01']; F = SK.stamp_build(skel.data, skeleton_sha, sheet, sheet_sha) + F; every = F + list(sheet_findings); v = verdict(every)
    built = verdict([f for f in every if f['rule'] not in ('ART-05', 'SHT-09') and not (f['rule'] == 'SHT-02' and f['units'] + f['missing'] == ['DSN-07'])])          # everything but the approvals
    return dict(ready=v == 'PASS', verdict=v, construction=built, findings=every, items=judged, not_modelled=NM.NOT_MODELLED, blocking=[f for f in every if f['verdict'] in ('FAIL', 'NEEDS REVIEW')])


def readiness(skeleton_path, sheet_path, sources, panels_dir=None, reviews=(), trust=None, size=(720, 900), *, authored=None,asset_root=None):
    """May this character be animated? Only when every rule passes: the sheet's, the skeleton's, every pose and view assembled, and the approval."""
    skeleton_sha, sheet_sha = sha_file(skeleton_path), sha_file(sheet_path); skel = SK.load(skeleton_path); F, state = SH.state(sheet_path, panels_dir, trust, reviews, authored=authored,asset_root=asset_root); sheet = json.loads(Path(sheet_path).read_text())
    if any(f['rule'] == 'SHT-01' and f['verdict'] != 'PASS' for f in F): return dict(ready=False, verdict=verdict(F), construction=verdict(F), findings=F, items={}, not_modelled=NM.NOT_MODELLED, blocking=[f for f in F if f['verdict'] != 'PASS'])
    suite = items(skel, size); judged = judge_items(suite, skel, skeleton_sha, sheet, sheet_sha, sources)
    return conclude(suite, skel, skeleton_sha, sheet, sheet_sha, sources, judged, F, state, reviews, trust)


_T = 'f2_character:'
def _r(id, unit_, tol, src, faults): return register(id, WANT[id], 'every character before it is animated', ['skeleton-1', 'character-sheet-1', 'parts-2 for every item'], unit_, tol, src, [_T + 'suite complete'], [_T + f for f in faults])
REGISTRY = [
    _r('ART-01', 'pose', 'the limits of character/skeleton.py', 'chart: joint_check.py and species.json; the rest are provisional engineering limits, inside them NEEDS REVIEW', ['suite knee past its range', 'suite poses inside provisional limits need a review']),
    _r('ART-02', 'view of the turn', SH.SIDE_TOL, 'engineering choice', ['suite rear view labelled as front']),
    _r('ART-03', 'picture', f'under {SH.SAME_SHARE} of the figure differs by over {SH.DIFFERS} of 255', 'engineering choice', ['suite one picture for two poses', 'suite profile mirrored for the other side']),
    _r('ART-04', 'pose and view', 'none', 'exact', ['suite one view missing', 'suite sound skeleton, boot detached']),
    _r('ART-05', 'approval', 'none', 'exact', ['suite sheet only a draft', 'suite sheet changed after building']),
]
