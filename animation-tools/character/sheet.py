"""MODEL SHEET CONTRACT (character-sheet-1): everything a character must have on paper before anyone builds or draws it moving.

It stands ON TOP of what exists and repeats none of it:
  design/provenance.py   the design set (design-set-1): turnaround pictures, sources, expressions, landmark heights, approval to pictures
  gates/rigcontract.py   the model sheet numbers (model-sheet-1): the eight limb lengths the movement gate uses
This file adds what those do not hold: the full skeleton, left and right in every view, palette, costume parts and where they attach,
hands (palm and back of each), and one approval over all of it.

ONE JSON FILE next to its pictures:
  {"format": "character-sheet-1", "id", "version", "character", "fixture": true|false, "unit": "m", "height": standing height,
   "design_set": {"file", "sha256"}, "model_sheet": {"file", "sha256"},
   "offsets": {joint: [left, up, forward]},      every joint of FOUNDATION.md from its parent, rest stance, metres (character/skeleton.py)
   "widths": {part: metres},                      upperarm forearm thigh shin neck head hand(palm to back) finger foot torso pelvis(front to back), clothes included
   "views": {"front"|"side"|"back"|"threequarter": {"yaw": degrees, "landmarks": {joint: [x, y]}}},
             pixels of the design set's picture for that view; both sides' shoulder elbow wrist hip knee ankle.
             yaw: 0 faces the viewer, 90 faces screen right (turned to the own left), -90 screen left, 180 shows the back
   "palette": {"neutral": {part: [r, g, b]}, other lighting: {...}},
   "costume": [{"name", "side": "C|L|R", "anchor": joint, "joins": [part, ...]}],
   "asymmetric": [what LOOKS different between left and right],      in words; may be empty, must be stated. It excuses no length
   "uneven": [{"bone": joint, "left": metres, "right": metres, "sources": [{"panel", "sha256", "region"}]}],      may be empty, must be stated.
             every bone whose two sides differ by more than the model sheet's tol, with both lengths and where that is seen
   "symmetric_parts": [part],                     parts whose drawing really is the same on both sides; optional
   "expressions": [name],                         the ones the story needs; each must be an expression asset of the design set
   "hands": [{"id", "side", "face": "palm|back", "pose", "file", "sha256", "size", "sources"/"inferred"+"reason",
              "landmarks": {"wrist", "index1", "little1", "thumb4": [x, y]}}],
   "approval": {"action", "artifact", "version", "fingerprint", ...signature}}      made by sign() in the form of studio/signer.py: fingerprint is provenance.digest(sheet), everything but this block
A DRAFT (no approval, or a fixture) can be built and tested with. It never counts as approved, and nothing made from it can pass readiness.
An approval counts only when an enrolled owner signed it (studio/signer.py). A typed name approves nothing."""
import json
from pathlib import Path
import cv2, numpy as np
from common import Tally, finding, guarded, number, point, register, reviewed, sha_file, signature_problem, signed, stamp, unit, verdict
import provenance as PV, rigcontract as RC, parts as PT, skeleton as SK

VERSION = 'sht-5'; FORMAT = 'character-sheet-1'
VIEWS = {'front': 'turnaround-front', 'side': 'turnaround-side', 'back': 'turnaround-back', 'threequarter': 'turnaround-threequarter'}
YAW = {'front': lambda y: abs(y) <= 5, 'back': lambda y: abs(abs(y) - 180) <= 5, 'side': lambda y: abs(abs(y) - 90) <= 5, 'threequarter': lambda y: 25 <= abs(y) <= 65}
VIEW_JOINTS = tuple(s + j for s in 'LR' for j in ('shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle'))
HEAD = ('neutral', 'head-turn', 'head-tilt')        # design/CONTRACT.md: every character pack; kept as expression assets of the design set
HAND_MARKS = ('wrist',) + tuple(f'{f}{n}' for f in SK.FINGERS for n in (1, 4))          # base and tip of every finger
ARM_TOL = .05          # a drawn arm bone against the skeleton's. Engineering choice
SIDE_TOL = .15          # how far the drawn left-right spread may be from what the view's angle gives, as a share of the full spread. Engineering choice
SIZE_TOL = .15          # a width or length measured in a picture against the sheet's number, and never under 2 pixels. Engineering choice
HEIGHT_TOL = .04        # joints' own height against the stated standing height. Engineering choice: leaves room for hair and soles
KEYS = {'path_scope', 'format', 'id', 'version', 'character', 'fixture', 'unit', 'height', 'design_set', 'model_sheet', 'offsets', 'widths', 'views', 'palette', 'costume',
        'asymmetric', 'uneven', 'symmetric_parts', 'expressions', 'hands', 'approval', 'note', 'seat_contact', 'foot_envelopes', 'ball_contacts'}
WANT = {
    'SHT-01': 'the character sheet is complete and well formed, and names its design set and model sheet by SHA-256',
    'SHT-02': 'the design set behind it passes design/provenance.py: pictures, sources, four views, scale, landmark heights, approval',
    'SHT-03': 'the full skeleton agrees with the model sheet lengths and the standing height, and left with right except for bones declared uneven, with both lengths and a source',
    'SHT-04': 'in every view the marked joints sit where the skeleton puts them, left and right the right way round for that view',
    'SHT-05': 'no drawing stands in for two views, mirrored or not',
    'SHT-06': 'every part has a colour; every costume part has an attachment joint and the parts it joins',
    'SHT-07': 'palm and back of each hand are there, from a source, with the thumb on the correct side',
    'SHT-08': 'a neutral face, a head turn, a head tilt and every expression the story needs are assets of the design set',
    'SHT-09': 'one approval covers this sheet and its design set exactly as they are now',
    'SHT-10': 'every width, and the size of head, hands, fingers and feet, is what the pictures show when they are measured',
}


def _colour(c): return point(c, 3) and all(0 <= v <= 255 for v in c)
def _text(v): return isinstance(v, str) and bool(v.strip())
def _source_ok(v): return isinstance(v, dict) and _text(v.get('panel')) and PV.hexsha(v.get('sha256')) and point(v.get('region'), 4)
def _uneven_ok(v):
    return isinstance(v, dict) and isinstance(v.get('bone'), str) and 'L' + v['bone'] in SK.JOINTS and all(number(v.get(k)) and v[k] > 0 for k in ('left', 'right')) \
        and isinstance(v.get('sources'), list) and bool(v['sources']) and all(_source_ok(x) for x in v['sources'])
def differs(S): return S['asymmetric'] + [f"{v['bone']} length" for v in S['uneven']]


def shape_problems(S):
    """why this sheet cannot be used at all; empty when it can"""
    if not isinstance(S, dict): return ['it is not a character sheet (a JSON object)']
    P = [f'field {k} is not known' for k in sorted(set(S) - KEYS)]
    if 'path_scope' in S and S['path_scope']!='registered-project-root':P.append('invalid exact sheet path scope')
    if S.get('format') != FORMAT: P.append(f'format is not {FORMAT}')
    if not PV.plain(S.get('id')): P.append('it needs a short plain id')
    if not (PV.whole(S.get('version')) and S['version'] >= 1): P.append('no version number')
    if not PV.plain(S.get('character')): P.append('it does not say which character it is')
    if not isinstance(S.get('fixture'), bool): P.append('fixture must be stated, true or false')
    if S.get('unit') != 'm': P.append('unit must be m')
    for k in ('design_set', 'model_sheet'):
        v = S.get(k)
        if not (isinstance(v, dict) and _text(v.get('file')) and not Path(v['file']).is_absolute() and '..' not in Path(v['file']).parts and PV.hexsha(v.get('sha256'))): P.append(f'{k} needs a file next to the sheet and its sha256')
    P += SK.offset_problems(S.get('offsets'), S.get('height'))
    P += SK.seat_contact_problems(S)+SK.foot_envelope_problems(S)+SK.ball_contact_problems(S)
    w = S.get('widths'); w = w if isinstance(w, dict) else {}
    miss = [n for n in SK.WIDTHS if not (number(w.get(n)) and w[n] > 0)]
    if miss: P.append(f'no width for {", ".join(miss)}')
    v = S.get('views'); v = v if isinstance(v, dict) else {}
    for n in VIEWS:
        if n not in v: P.append(f'no {n} view'); continue
        if not (isinstance(v[n], dict) and number(v[n].get('yaw'))): P.append(f'{n} view: no yaw'); continue
        if not YAW[n](v[n]['yaw']): P.append(f"{n} view: yaw {v[n]['yaw']:g} is not a {n} view")
        lm = v[n].get('landmarks'); gone = [j for j in VIEW_JOINTS if not (isinstance(lm, dict) and point(lm.get(j), 2))]
        if gone: P.append(f'{n} view: no landmark for {", ".join(gone)}')
    if set(v) - set(VIEWS): P.append(f'unknown views: {", ".join(sorted(set(v) - set(VIEWS)))}')
    if not (isinstance(S.get('palette'), dict) and isinstance(S['palette'].get('neutral'), dict)): P.append('no neutral palette')
    if not isinstance(S.get('costume'), list): P.append('costume must be a list (it may be empty)')
    if not (isinstance(S.get('asymmetric'), list) and all(_text(x) for x in S['asymmetric'])): P.append('asymmetric must be stated as a list (it may be empty)')
    u = S.get('uneven')
    if not (isinstance(u, list) and all(_uneven_ok(v) for v in u) and len({v['bone'] for v in u}) == len(u)): P.append('uneven must be stated as a list (it may be empty); each bone once, by its joint without L or R, with its left and right length in metres and the source panel regions that show it')
    if not (isinstance(S.get('symmetric_parts', []), list) and all(x in PT.SIDED for x in S.get('symmetric_parts', []))): P.append('symmetric_parts must name parts that have two sides')
    if not (isinstance(S.get('expressions'), list) and S['expressions'] and all(_text(x) for x in S['expressions'])): P.append('expressions must name at least one expression')
    if not isinstance(S.get('hands'), list): P.append('hands must be a list')
    return P


def check(path, panels_dir=None, trust=None, reviews=(), *, authored=None,asset_root=None):
    """Judge one character sheet file. -> findings. reviews: signed records (common.reviewed); they can settle only a size no picture lets us measure (SHT-10)."""
    path = Path(path); sha = sha_file(path) if path.is_file() else ''
    return reviewed(stamp(_check(path, panels_dir, trust, authored,asset_root), path.name, sha, 'character/sheet.py', VERSION, 'files on disk'), reviews, trust, never=[r for r in WANT if r != 'SHT-10'])


def _check(path, panels_dir, trust, authored=None,asset_root=None):
    base = path.parent
    try: S = json.loads(path.read_text())
    except Exception as x: return [finding('SHT-01', 'FAIL', path.name, WANT['SHT-01'], f'cannot be read ({type(x).__name__})', ['sheet'], unit='sheet')] + _not_run(path.name)
    who = S.get('character') if isinstance(S, dict) and PV.plain(S.get('character')) else path.name; P = shape_problems(S)
    if not P and S.get('path_scope') is not None:
        try:
            from assets.design_paths import scoped_base,resolve
            base=scoped_base(S,base,asset_root)
            for k in ('design_set','model_sheet'):resolve(base,S[k]['file'])
            for h in S['hands']:resolve(base,h['file'])
        except (ValueError,KeyError,TypeError) as e:P.append(str(e))
    if not P:
        for k in ('design_set', 'model_sheet'):
            f = base / S[k]['file']
            if not f.is_file(): P.append(f'{k}: {f.name} is not there')
            elif sha_file(f) != S[k]['sha256']: P.append(f'{k}: the file on disk is not the one named (SHA-256 differs)')
    if P: return [finding('SHT-01', 'FAIL', who, WANT['SHT-01'], '; '.join(P)[:500], ['sheet'], unit='sheet')] + _not_run(who)
    D = json.loads((base / S['design_set']['file']).read_text()); M = json.loads((base / S['model_sheet']['file']).read_text())
    F = [finding('SHT-01', 'PASS', who, WANT['SHT-01'], f"sheet {S['id']} version {S['version']}, every field in place" + (' (a FIXTURE, always a draft)' if S['fixture'] else ''), ['sheet'], unit='sheet')]
    if 'seat_contact' in S:
        q=finding('SHT-01','NEEDS REVIEW',who,WANT['SHT-01'],'optional seat-bearing calibration source declared; independent exact calibration witness not implemented, no production seat claim',[],['seat-contact-calibration'],'sheet')
        q['evidence']=dict(kind='declared',source='seat_contact source declaration, no actual calibration witness')
        q['missing_units']=['seat-contact-calibration'];F.append(q)
    if 'foot_envelopes' in S:
        q=finding('SHT-01','NEEDS REVIEW',who,WANT['SHT-01'],'optional material foot/toe envelope source declared; independent exact calibration witness not implemented',[],['foot-material-calibration'],'sheet')
        q['evidence']=dict(kind='declared',source='foot_envelopes source declaration, no actual calibration witness')
        q['missing_units']=['foot-material-calibration'];F.append(q)
    if 'ball_contacts' in S:
        q=finding('SHT-01','NEEDS REVIEW',who,WANT['SHT-01'],'posterior ball bearing source declared; independent exact calibration witness not implemented',[],['ball-contact-calibration'],'sheet')
        q['evidence']=dict(kind='declared',source='ball_contacts source declaration, no actual calibration witness');q['missing_units']=['ball-contact-calibration'];F.append(q)
    for rule, fn, args in (('SHT-02', _design_set, (base, D, panels_dir, authored,asset_root)), ('SHT-03', _lengths, (M, panels_dir)), ('SHT-04', _views, (base, D)), ('SHT-05', _distinct, (base, D)), ('SHT-06', _palette_costume, ()),
                           ('SHT-07', _hands, (base, panels_dir, authored)), ('SHT-08', _expressions, (D,)), ('SHT-09', _approval, (D, trust)), ('SHT-10', _sizes, (base, D))):
        F += guarded(rule, who, WANT[rule], fn, who, S, *args)
    return F


def _not_run(who): return [finding(r, 'NEEDS REVIEW', who, WANT[r], 'not checked: the sheet itself is not usable (SHT-01)', [], ['sheet'], 'sheet') for r in WANT if r != 'SHT-01']


def _design_set(who, S, base, D, panels_dir, authored=None,asset_root=None):
    s = Tally('SHT-02', who, WANT['SHT-02'], PV.RULE_IDS, 'provenance rule')
    if not isinstance(D, dict) or D.get('subject') != who: s.bad('DSN-01', 'the design set is for another subject'); return s.out
    if D.get('path_scope')!=S.get('path_scope'):s.bad('DSN-01','design set and sheet path scopes differ');return s.out
    if D.get('fixture') != S['fixture']: s.bad('DSN-01', 'the sheet and its design set disagree on being a fixture'); return s.out
    found = PV.check(base / S['design_set']['file'], [base / S['model_sheet']['file']], panels_dir, authored=authored,asset_root=asset_root)
    for rule in PV.RULE_IDS:
        of = [f for f in found if f['rule'] == rule]; v = PV.verdict(of); why = '; '.join(f"{f['shot']}: {f['observed']}" for f in of if f['verdict'] == v)[:400]
        s.ok(rule) if v == 'PASS' else (s.bad if v == 'FAIL' else s.ask)(rule, why or 'it reported nothing')
    return s.close(f'{len(found)} provenance findings, all PASS')


def _lengths(who, S, M, panels_dir):
    q = RC.sheet_problems(M); bones = list(SK.SHEET_BONES); s = Tally('SHT-03', who, WANT['SHT-03'], bones + ['left and right', 'height'], 'length')
    if q: s.bad('model sheet', 'it is not usable: ' + '; '.join(q)[:300]); return s.out
    size = lambda j: float(np.linalg.norm(S['offsets'][j])); k = M.get('scale', 1.0) * RC.UNITS[M['unit']]; tol = M.get('tol', RC.DEF['tol'])
    for bone, joint in SK.SHEET_BONES.items():
        said = M['rest'][bone] * k
        if abs(size(joint) / said - 1) > tol: s.bad(bone, f'{size(joint):.3f} m in the skeleton, {said:.3f} m in the model sheet')
        else: s.ok(bone)
    _uneven(s, S, tol, panels_dir)
    y = _rest(S); tall = y['head_top'][1] - min(v[1] for v in y.values())
    if abs(tall / S['height'] - 1) > HEIGHT_TOL: s.bad('height', f"the joints span {tall:.3f} m, the sheet says {S['height']:.3f} m")
    else: s.ok('height')
    return s.close(f'limb lengths within {tol:.0%} of the model sheet; joints span {tall:.3f} of {S["height"]:.3f} m')


def _uneven(s, S, tol, panels_dir):
    """left against right, bone by bone: the same length and the mirrored direction, or declared with both lengths and a source"""
    size = lambda j: float(np.linalg.norm(S['offsets'][j])); said = {v['bone']: v for v in S['uneven']}
    apart = [j[1:] for j in SK.JOINTS if j[0] == 'L' and np.linalg.norm(np.array(S['offsets'][j]) * [-1, 1, 1] - S['offsets']['R' + j[1:]]) > tol * size('R' + j[1:])]
    for bone in apart:
        if bone not in said: s.bad('left and right', f'{bone}: left {size("L" + bone):.4f} m, right {size("R" + bone):.4f} m, or another direction, and it is not declared under "uneven"')
    for bone, v in said.items():
        for side, k in (('left', 'L'), ('right', 'R')):
            if abs(size(k + bone) / v[side] - 1) > SK.LEN_TOL: s.bad('left and right', f'{bone}: declared {side} {v[side]:.4f} m, the skeleton has {size(k + bone):.4f} m')
        if bone not in apart: s.bad('left and right', f'{bone} is declared uneven, but both sides are alike')
    for f in PV.sources_rule({'assets': [dict(id=b, sources=v['sources']) for b, v in said.items()]}, panels_dir) if said else []:
        if f['verdict'] != 'PASS': (s.bad if f['verdict'] == 'FAIL' else s.ask)('left and right', f"{f['shot']}: {f['rule']}: {f['observed']}")
    s.ok('left and right')


def _rest(S):
    at = {'pelvis': np.zeros(3)}
    for j in SK.JOINTS[1:]: at[j] = at[SK.PARENT[j]] + np.array(S['offsets'][j], float)
    return at


def _pictures(base, S, D):
    """view name -> the design set's picture for it, as it is on disk"""
    out = {}
    for n, role in VIEWS.items():
        a = next((a for a in D.get('assets', []) if isinstance(a, dict) and a.get('role') == role), None)
        if a: out[n] = PV.Pic(base if D.get('path_scope')=='registered-project-root' else (base / S['design_set']['file']).parent, a)
    return out


def _views(who, S, base, D):
    s = Tally('SHT-04', who, WANT['SHT-04'], VIEWS, 'view'); pics = _pictures(base, S, D); rest = _rest(S); sole = min(v[1] for v in rest.values())
    for view, spec in S['views'].items():
        p = pics.get(view); box, why = PV.measure(p.img) if p is not None and p.img is not None else (None, 'the picture cannot be read')
        if box is None: s.ask(view, f'not measured: {why}'); continue
        ppm = box['height'] / S['height']; lm = {j: np.array(spec['landmarks'][j], float) for j in VIEW_JOINTS}; wrong = []
        off = [j for j, (x, y) in lm.items() if not _near(box['mask'], x, y, PV.NEAR)]
        if off: wrong.append(f'not on the drawn figure: {", ".join(off)}')
        for a in ('shoulder', 'hip'):                                       # the spread between left and right follows the view's angle, with its sign
            seen = (lm['L' + a][0] - lm['R' + a][0]) / ppm / (rest['L' + a][0] - rest['R' + a][0]); want = np.cos(np.radians(spec['yaw']))
            if abs(seen - want) > SIDE_TOL: wrong.append(f"{a}s: L is {seen:+.2f} of the full spread to screen right, a view at yaw {spec['yaw']:g} gives {want:+.2f}" + ('. Left and right are swapped' if seen * want < 0 and abs(want) > .3 else ''))
        for j in VIEW_JOINTS:
            if j[1:] in ('elbow', 'wrist'): continue                        # an arm may hang away from the body on a sheet: its length is compared below
            row = box['bottom'] - (rest[j][1] - sole) * ppm
            if abs(lm[j][1] - row) > PV.TOL * box['height'] + 1: wrong.append(f'{j} is marked on row {lm[j][1]:.0f}; the skeleton puts it on row {row:.0f}')
        for k, a, b in [(k, a, b) for k in 'LR' for a, b in (('shoulder', 'elbow'), ('elbow', 'wrist'))] if view in ('front', 'back') else []:
            got = float(np.linalg.norm(lm[k + a] - lm[k + b])) / ppm; want = float(np.linalg.norm(S['offsets'][k + b]))
            if abs(got / want - 1) > ARM_TOL: wrong.append(f'{k}{a} to {k}{b} is drawn {got:.3f} m long, the skeleton has {want:.3f} m')
        s.bad(view, '; '.join(wrong)[:400]) if wrong else s.ok(view)
    return s.close('joints on the figure; rows, arm lengths and the left-right spread follow the skeleton')


def _near(mask, x, y, r):
    x, y = int(round(x)), int(round(y))
    return 0 <= x < mask.shape[1] and 0 <= y < mask.shape[0] and bool(mask[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].any())


# ---------------------------------------------------------------------------------------------- 10: sizes, measured in the pictures
SIZES = tuple(f'{k} {n} width' for n in PT.LIMBS for k in 'LR') + ('head width', 'head height', 'neck width', 'torso depth', 'pelvis depth') + tuple(f'{k} {n}' for n in ('foot width', 'hand thickness', 'hand length') for k in 'LR') + ('foot length',) \
    + tuple(f'{k} {face} {n}' for k in 'LR' for face in ('palm', 'back') for n in ('hand proportions', 'finger widths'))


def across(mask, at, along, want):
    """the drawn width through a point, square to `along`, in pixels. None when the point is not on the figure, or no background is met within the wanted width on
    either side: then something else touches it there and the width cannot be read."""
    along = np.array(along, float) / max(1e-9, np.linalg.norm(along)); side = np.array([-along[1], along[0]]); total = 0.; at = np.array(at, float)
    if not _near(mask, *at, 0): return None
    for way in (1, -1):
        for d in np.arange(.5, max(4., want), .5):
            if not _near(mask, *(at + side * way * d), 0): total += d - .5; break
        else: return None
    return total + 1


def _size(s, unit_, got, want, ppm):
    """got: pixels or None. want: metres, or (least, most). ppm: pixels per metre"""
    lo, hi = want if isinstance(want, tuple) else (want, want)
    if got is None: s.ask(unit_, 'cannot be measured in this picture: it touches something else there, or is not where the marks say'); return
    slack = lambda v: max(SIZE_TOL * v * ppm, 2.)
    if got < lo * ppm - slack(lo) or got > hi * ppm + slack(hi): s.bad(unit_, f'{got / ppm:.4f} m in the picture, the sheet gives {lo:.4f}' + (f' to {hi:.4f}' if hi > lo else '') + ' m')
    else: s.ok(unit_)


def _sizes(who, S, base, D):
    s = Tally('SHT-10', who, WANT['SHT-10'], SIZES, 'size'); pics = _pictures(base, S, D); boxes = {v: PV.measure(p.img)[0] for v, p in pics.items() if p.img is not None}
    if boxes.get('front'): _front_sizes(s, S, boxes['front'], next(a['landmarks'] for a in D['assets'] if a['role'] == VIEWS['front']))
    if boxes.get('side'): _side_sizes(s, S, boxes['side'])
    for h in S['hands']:
        if _hand_entry(h): _hand_sizes(s, S, h, PV.Pic(base, h))
    for u in s.need:
        if u not in s.told and u not in s.good: s.ask(u, 'no picture to measure it in')
    return s.close(f'{len(SIZES)} sizes measured in the front view, the side view and the hand pictures')


def _front_sizes(s, S, box, rows):
    W, mask, ppm, rest = S['widths'], box['mask'], box['height'] / S['height'], _rest(S); sole = min(v[1] for v in rest.values()); lm = {j: np.array(v, float) for j, v in S['views']['front']['landmarks'].items()}
    for n in PT.LIMBS:
        for k in 'LR':                                                      # nearest the middle where the limb stands free
            a, b = (lm[k + j] for j in PT.SIDED[n].joints); got = [across(mask, a + (b - a) * u, b - a, W[n] * ppm) for u in (.5, .4, .6, .7, .8)]; _size(s, f'{k} {n} width', next((g for g in got if g is not None), None), W[n], ppm)
    head = mask[int(rows['head_top']):int(rows['chin'])]; _size(s, 'head width', float(np.ptp(np.nonzero(head)[1])) + 1 if head.any() else None, W['head'], ppm)
    _size(s, 'head height', float(rows['chin'] - rows['head_top']), float(np.linalg.norm(S['offsets']['head_top'])), ppm)
    middle = (lm['Lshoulder'][0] + lm['Rshoulder'][0]) / 2; y = rest['neck'][1] * .3 + rest['head'][1] * .7; _size(s, 'neck width', across(mask, (middle, box['bottom'] - (y - sole) * ppm), (0, 1), W['neck'] * ppm), W['neck'], ppm)
    for k in 'LR':
        _size(s, f'{k} foot width', across(mask, (lm[k + 'ankle'][0], box['bottom'] - .3 * W['foot'] * ppm), (0, 1), W['foot'] * ppm), W['foot'], ppm)
        down = unit(lm[k + 'wrist'] - lm[k + 'elbow']); long = max(rest[k + 'wrist'][1] - rest[f'{k}{f}4'][1] for f in SK.FINGERS[1:]) + W['finger'] / 2
        _size(s, f'{k} hand thickness', across(mask, lm[k + 'wrist'] + down * np.linalg.norm(S['offsets'][k + 'hand']) * ppm, down, (W['hand'] + W['finger']) * ppm), (W['hand'], W['hand'] + W['finger']), ppm)          # the thumb may lie in front of the palm here
        run = next((t for t in range(int(2 * long * ppm)) if not _near(mask, *(lm[k + 'wrist'] + down * t), 2)), None); _size(s, f'{k} hand length', None if run is None else max(0., run - 2.), long, ppm)


def _side_sizes(s, S, box):
    W, mask, ppm, rest = S['widths'], box['mask'], box['height'] / S['height'], _rest(S); sole = min(v[1] for v in rest.values()); lm = S['views']['side']['landmarks']; row = lambda y: box['bottom'] - (y - sole) * ppm
    x = (lm['Lshoulder'][0] + lm['Rshoulder'][0]) / 2; _size(s, 'torso depth', across(mask, (x, row(rest['chest'][1])), (0, 1), W['torso'] * ppm), W['torso'], ppm)
    x = (lm['Lhip'][0] + lm['Rhip'][0]) / 2; _size(s, 'pelvis depth', across(mask, (x, row((rest['pelvis'][1] + rest['spine1'][1]) / 2)), (0, 1), W['pelvis'] * ppm), W['pelvis'], ppm)
    low = np.nonzero(mask[int(box['bottom'] - .5 * W['foot'] * ppm):])[1]; long = [abs(rest[k + 'toe'][2] - rest[k + 'heel'][2]) for k in 'LR']
    _size(s, 'foot length', float(np.ptp(low)) + 1 if len(low) else None, (min(long), max(long) + W['foot']), ppm)          # heel and toe joints lie inside the shoe: its ends may stand out by up to its own breadth


def _hand_sizes(s, S, h, pic):
    """a hand picture carries no scale of its own: the palm sets it, and everything else must follow. Its true size is judged in the front view (hand length)."""
    rest = _rest(S); k = h['side']; name = f"{k} {h['face']}"; m = {j: np.array(h['landmarks'][j], float) for j in HAND_MARKS}; box = PV.measure(pic.img)[0] if pic.img is not None else None
    if box is None: return
    pairs = [('wrist', f + '1') for f in SK.FINGERS[1:]] + [('index1', 'little1')] + [(f + '1', f + '4') for f in SK.FINGERS]; true = [float(np.linalg.norm(rest[k + a] - rest[k + b])) for a, b in pairs]; drawn = [float(np.linalg.norm(m[a] - m[b])) for a, b in pairs]
    ppm = float(np.median([d / t for d, t in zip(drawn[:5], true)])); off = [f'{a} to {b} is {d / t / ppm:.2f} times what the skeleton gives' for (a, b), d, t in zip(pairs, drawn, true) if abs(d - t * ppm) > max(SIZE_TOL * t * ppm, 2.)]
    s.bad(name + ' hand proportions', '; '.join(off)) if off else s.ok(name + ' hand proportions')
    want = S['widths']['finger']; e = name + ' finger widths'; blind, wrong = [], []
    for f in SK.FINGERS:
        a, b = m[f + '1'], m[f + '4']; got = across(box['mask'], a + (b - a) * .75, b - a, want * ppm)
        if got is None: blind.append(f)
        elif abs(got - want * ppm) > max(SIZE_TOL * want * ppm, 2.): wrong.append(f'{f} {got / ppm:.4f} m')
    if wrong: s.bad(e, f"{', '.join(wrong)} wide at the palm's scale; the sheet gives {want:.4f} m")
    elif blind: s.ask(e, f'cannot be measured, it touches something else: {", ".join(blind)}')
    else: s.ok(e)


DIFFERS, SAME_SHARE = 20, .03       # a pixel differs past 20 of 255; one drawing when under 3 percent of the figure differs. Engineering choices


def same_drawing(a, b):
    """'the same', 'the mirror' or '' for two pictures: figure cut out, sizes matched, compared pixel by pixel"""
    cuts = []
    for img in (a, b):
        box, why = PV.measure(img)
        if box is None: return ''
        at = slice(box['top'], box['bottom'] + 1), slice(box['left'], box['right'] + 1); cut = img[at]
        cuts.append(((cut if cut.ndim == 3 else cut[:, :, None]).astype(np.float32), box['mask'][at].astype(np.uint8)))
    (a, ma), (b, mb) = cuts
    if a.shape[2] != b.shape[2] or abs(a.shape[0] / b.shape[0] - 1) > .03 or abs(a.shape[1] / b.shape[1] - 1) > .03: return ''
    size = (a.shape[1], a.shape[0]); b = cv2.resize(b, size).reshape(a.shape); mb = cv2.resize(mb, size, interpolation=cv2.INTER_NEAREST)
    for how, other, mask in (('the same', b, mb), ('the mirror', b[:, ::-1], mb[:, ::-1])):
        figure = (ma | mask) > 0
        if (np.abs(a - other).max(axis=2)[figure] > DIFFERS).mean() < SAME_SHARE: return how
    return ''


def _distinct(who, S, base, D):
    pics = {k: p for k, p in _pictures(base, S, D).items() if p.img is not None}; names = list(VIEWS); s = Tally('SHT-05', who, WANT['SHT-05'], [f'{a}+{b}' for i, a in enumerate(names) for b in names[i + 1:]], 'pair of views')
    for pair in s.need:
        a, b = pair.split('+')
        if a not in pics or b not in pics: s.ask(pair, 'a picture cannot be read'); continue
        how = same_drawing(pics[a].img, pics[b].img)
        s.bad(pair, f'the {b} view is {how} of the {a} view') if how else s.ok(pair)
    return s.close('all views are different drawings')


def _palette_costume(who, S):
    names = list(PT.CENTRE) + list(PT.SIDED); costume = [c.get('name') if isinstance(c, dict) else None for c in S['costume']]
    s = Tally('SHT-06', who, WANT['SHT-06'], names + [str(c) for c in costume] + [f'palette {k}' for k in S['palette']], 'part')
    for n in names: s.ok(n)
    for c, n in zip(S['costume'], costume):
        wrong = []
        if not PV.plain(n) or n in names or costume.count(n) > 1 and c.get('side') == 'C': s.bad(str(n), 'a costume part needs its own plain name'); continue
        if c.get('side') not in ('C', 'L', 'R'): wrong.append('no side (C, L or R)')
        if c.get('anchor') not in SK.JOINTS: wrong.append(f"its attachment joint {c.get('anchor')!r} is not a joint of the body")
        if not (isinstance(c.get('joins'), list) and c['joins'] and all(j in PT.CENTRE or j in PT.SIDED for j in c['joins'])): wrong.append('it does not say which body parts it joins')
        elif c.get('side') == 'C' and any(j in PT.SIDED for j in c['joins']): wrong.append('a centre part cannot join a left or right part without saying which side')
        s.bad(n, '; '.join(wrong)) if wrong else s.ok(n)
    for light, colours in S['palette'].items():
        gone = [str(n) for n in dict.fromkeys(names + costume) if not (isinstance(colours, dict) and _colour(colours.get(n)))]
        s.bad(f'palette {light}', f'no colour for {", ".join(gone)}') if gone else s.ok(f'palette {light}')
    return s.close(f"every part coloured in {len(S['palette'])} lighting(s); {len(S['costume'])} costume parts attached")


def hand_turn(side, wrist, index1, little1):
    """'palm' or 'back': which face of a hand a drawing shows, from the order of three points. Pixels, y down."""
    a, b = np.array(index1, float) - wrist, np.array(little1, float) - wrist; z = a[0] * b[1] - a[1] * b[0]
    return 'palm' if (z > 0) == (side == 'L') else 'back'


def _hand_entry(h):
    return isinstance(h, dict) and PV.plain(h.get('id')) and h.get('side') in ('L', 'R') and h.get('face') in ('palm', 'back') and _text(h.get('file')) and '..' not in Path(h['file']).parts and not Path(h['file']).is_absolute() \
        and PV.hexsha(h.get('sha256')) and isinstance(h.get('landmarks'), dict) and all(point(h['landmarks'].get(k), 2) for k in HAND_MARKS)


def _hands(who, S, base, panels_dir, authored=None):
    need = [f'{k} {face}' for k in 'LR' for face in ('palm', 'back')]; s = Tally('SHT-07', who, WANT['SHT-07'], need, 'hand picture'); rows = []; pics = {}; fine = set()
    for h in S['hands']:
        if not _hand_entry(h): s.bad('hands', f"entry {h.get('id') if isinstance(h, dict) else '?'} is incomplete (id, side, face, file, sha256, landmarks {', '.join(HAND_MARKS)})"); continue
        rows.append(h); p = pics[h['id']] = PV.Pic(base, h); w, i, l, t = (np.array(h['landmarks'][k], float) for k in ('wrist', 'index1', 'little1', 'thumb4')); wrong = []; box = PV.measure(p.img)[0] if p.img is not None else None
        if hand_turn(h['side'], w, i, l) != h['face']: wrong.append(f"it is named the {h['face']} of the {h['side']} hand, but its fingers run the other way: the other face, or the other hand")
        if np.linalg.norm(t - i) >= np.linalg.norm(t - l): wrong.append('the thumb is drawn on the little finger side')
        off = [k for k in HAND_MARKS if box is not None and not _near(box['mask'], *h['landmarks'][k], 3)]
        if off: wrong.append(f'not on the drawn hand: {", ".join(off)}')
        unit_ = f"{h['side']} {h['face']}"
        if wrong: s.bad(unit_, f"{h['id']}: " + '; '.join(wrong))
        elif box is None: s.ask(unit_, f"{h['id']}: the drawn hand could not be measured")
        else: fine.add(unit_)
    for f in PV.files_rule({'assets': [dict(r, size=r.get('size')) for r in rows]}, pics) + PV.sources_rule({'assets': rows}, panels_dir, authored):      # the design set's own file and source rules, on the hand pictures
        h = next((r for r in rows if r['id'] == f['shot']), None)
        if f['verdict'] != 'PASS': (s.bad if f['verdict'] == 'FAIL' else s.ask)(f"{h['side']} {h['face']}" if h else 'hands', f"{f['rule']}: {f['observed']}")
    shas = [p.sha for p in pics.values() if p.sha]
    if len(set(shas)) < len(shas): s.bad('hands', 'one picture stands in for two hands')
    for n in need:
        if n in fine: s.ok(n)
        elif n not in s.told: s.bad(n, 'no picture of it')
    return s.close(f'{len(rows)} hand pictures, palm and back of each hand')


def _expressions(who, S, D):
    have = {a['role'].split(':', 1)[1] for a in D.get('assets', []) if isinstance(a, dict) and str(a.get('role', '')).startswith('expression:')}
    s = Tally('SHT-08', who, WANT['SHT-08'], dict.fromkeys(list(HEAD) + S['expressions']), 'expression')
    for x in s.need: s.ok(x) if x in have else s.bad(x, 'no picture of it in the design set')
    return s.close(', '.join(s.need))


def approval_facts(S):
    """what an approval is limited to: this sheet, this version, everything in it (fingerprint) and the two files behind it"""
    return dict(action='approve-character-sheet', artifact=S['id'], version=S['version'], fingerprint=PV.digest(S), unit='sheet', units=['sheet'], decision='approved', evidence=dict(design_set=S['design_set']['sha256'], model_sheet=S['model_sheet']['sha256']))
def sign(S, owner, at, event): return dict(S, approval=signed(approval_facts(S), owner, at, event))


def approval_state(S, D=None, trust=None):
    """'approved', 'draft' or 'void', and why. D: the design set data; without it an approval cannot be confirmed."""
    a = S.get('approval')
    if S.get('fixture') is not False: return 'draft', 'a fixture is always a draft'
    if a is None: return 'draft', 'the sheet carries no approval'
    if not isinstance(a, dict) or a.get('action') != 'approve-character-sheet': return 'void', 'the approval is not one for a character sheet'
    stale = [k for k, v in approval_facts(S).items() if a.get(k) != v]
    if stale: return 'void', f'something changed after it was approved: {", ".join(stale)}'
    why = signature_problem(a, 'owner', trust)
    if why: return 'void', why
    if D is None or not D.get('approval'): return 'draft', 'the design set itself carries no approval'
    return 'approved', f"signed by an enrolled owner for sheet version {S['version']} and its design set"


def _approval(who, S, D, trust):
    state, why = approval_state(S, D, trust); s = Tally('SHT-09', who, WANT['SHT-09'], ['approval'], 'approval')
    if state == 'approved': s.ok('approval')
    else: (s.bad if state == 'void' else s.ask)('approval', f'{state}: {why}')
    return s.close(f'{state}: {why}')


def state(path, panels_dir=None, trust=None, reviews=(), *, authored=None,asset_root=None):
    """(findings, 'approved' | 'draft' | 'void' | 'broken'). Only 'approved' lets a character be animated: every rule PASS and the approval whole."""
    F = check(path, panels_dir, trust, reviews, authored=authored,asset_root=asset_root); v = verdict(F)
    if any(f['rule'] == 'SHT-09' and f['verdict'] == 'FAIL' for f in F): return F, 'void'
    return F, {'PASS': 'approved', 'FAIL': 'broken'}.get(v, 'draft')


_T = 'f2_character:'; _V = [_T + 'sheet complete']
def _r(id, unit_, tol, src, faults, inputs=('character-sheet-1',)): return register(id, WANT[id], 'every character', list(inputs), unit_, tol, src, _V, [_T + f for f in faults])
REGISTRY = [
    _r('SHT-01', 'sheet', 'none', 'exact', ['sheet view missing', 'sheet design set changed']),
    _r('SHT-02', 'provenance finding', 'provenance.TOL', 'design/provenance.py unchanged', ['sheet picture changed'], ('design-set-1', 'model-sheet-1')),
    _r('SHT-03', 'bone', f"the model sheet's own tol; height {HEIGHT_TOL}", 'rigcontract.py; height: engineering choice', ['sheet shin length differs', 'sheet asymmetry in words only', 'sheet uneven bone with wrong lengths', 'sheet uneven bone without a source'], ('character-sheet-1', 'model-sheet-1')),
    _r('SHT-04', 'view', f'rows {PV.TOL} of height, left-right spread {SIDE_TOL}, arm length {ARM_TOL}', 'provenance.TOL; others engineering choices', ['sheet left right swapped in rear view']),
    _r('SHT-05', 'pair of views', f'under {SAME_SHARE} of the figure differs by over {DIFFERS} of 255', 'engineering choice', ['sheet rear view is the front mirrored']),
    _r('SHT-06', 'part', 'none', 'exact', ['sheet costume without anchor', 'sheet colour missing']),
    _r('SHT-07', 'hand picture', 'none', 'exact', ['sheet palm missing', 'sheet hand thumb reversed']),
    _r('SHT-08', 'expression', 'none', 'exact', ['sheet expression missing']),
    _r('SHT-09', 'approval', 'none', 'exact', ['sheet approval missing', 'sheet approval stale']),
    _r('SHT-10', 'size', f'{SIZE_TOL}, at least 2 pixels', 'engineering choice on plain test figures, needs review on real drawings', ['sheet ' + f for f in ('forearm width wrong', 'head width wrong', 'torso depth wrong', 'foot width wrong', 'foot length wrong', 'hand length wrong', 'finger length wrong', 'finger width wrong')]),
]
