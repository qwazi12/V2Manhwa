"""FIXTURE, FOR TESTS ONLY. Two made-up bodies and a plain-shape mannequin painter, so the gates run on real pixels.
Nobody's design, no real character's proportions, never production art. Everything made with it is marked "fixture": true."""
import json, math, uuid
from pathlib import Path
import cv2, numpy as np
from common import Camera, look_at, sha_bytes, sha_data, sha_file
import assembly as AS, parts as PT, provenance as PV, sheet as SH, skeleton as SK

BODIES = {      # shares of standing height
    'tall': dict(height=1.80, ankle=.045, shin=.245, thigh=.245, trunk=.25, neck=.05, shoulders=.12, hips=.052, upper=.172, fore=.150, hand=.050, foot=.115, head_w=.095, bulk=1.),
    'small': dict(height=1.15, ankle=.045, shin=.200, thigh=.205, trunk=.27, neck=.035, shoulders=.115, hips=.055, upper=.150, fore=.130, hand=.050, foot=.120, head_w=.170, bulk=1.2),
}
COLOURS = dict(head=(214, 176, 148), neck=(214, 176, 148), torso=(70, 96, 150), pelvis=(82, 78, 96), upperarm=(98, 128, 180), forearm=(150, 172, 120), hand=(214, 176, 148),
               thigh=(120, 88, 110), shin=(150, 120, 80), foot=(80, 56, 44), collar=(196, 60, 60))


def offsets(b):
    """joint offsets of a body, metres, axes [left, up, forward]"""
    H = b['height']; O = {'spine1': (0, .06, 0), 'spine2': (0, .05, 0), 'chest': (0, .06, 0), 'neck': (0, b['trunk'] - .17 + .05, 0), 'head': (0, b['neck'], .004)}
    legs = b['ankle'] + b['shin'] + b['thigh'] + .01; O['head_top'] = (0, 1 - legs - sum(O[j][1] for j in O), 0)
    for s, x in (('L', 1), ('R', -1)):
        O.update({s + 'clavicle': (.012 * x, O['neck'][1] - .025, .008), s + 'shoulder': ((b['shoulders'] - .012) * x, 0, -.008), s + 'elbow': (0, -b['upper'], 0), s + 'wrist': (0, -b['fore'], 0), s + 'hand': (0, -b['hand'], 0),
                  s + 'hip': (b['hips'] * x, -.01, 0), s + 'knee': (0, -b['thigh'], 0), s + 'ankle': (0, -b['shin'], 0),
                  s + 'heel': (0, -b['ankle'], -.03), s + 'ball': (0, -b['ankle'], b['foot'] - .065), s + 'toe': (0, 0, .035)})
        for f, z, y, tilt, long in (('index', .019, .049, 9, 1.), ('middle', .0065, .051, 2, 1.1), ('ring', -.0065, .049, -5, 1.), ('little', -.019, .045, -13, .85)):
            c, t = np.cos(np.radians(tilt)), np.sin(np.radians(tilt)); O[f'{s}{f}1'] = (0, -y, z)
            for n, l in ((2, .022), (3, .014), (4, .012)): O[f'{s}{f}{n}'] = (-.0012 * x, -l * long * c, l * long * t)
        O.update({s + 'thumb1': (-.004 * x, -.012, .014), s + 'thumb2': (-.004 * x, -.012, .016), s + 'thumb3': (-.002 * x, -.011, .012), s + 'thumb4': (-.001 * x, -.010, .009)})
    return {j: [round(float(v) * H, 6) for v in o] for j, o in O.items()}


def widths(b):
    k = b['height'] * b['bulk']; W = dict(upperarm=.050, forearm=.042, thigh=.080, shin=.058, neck=.050, torso=.115, pelvis=.11, hand=.018, foot=.045)
    return {**{n: round(v * k, 5) for n, v in W.items()}, 'head': round(b['head_w'] * b['height'], 5), 'finger': round(.0092 * b['height'], 5)}


# ------------------------------------------------------------------------------------------------ painting
SIZE = (720, 900)                                                               # width, height of every test picture


def camera(target=(0, .9, 0), height=1.8, distance=9., yaw=0., rise=0., size=SIZE):
    """a camera on the +z side looking back at the body, which fills about 80 percent of the picture height"""
    t = np.array(target, float); a, b = math.radians(yaw), math.radians(rise); eye = t + distance * np.array([math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)])
    return look_at(eye, t, 2 * math.degrees(math.atan(height * .62 * size[0] / size[1] / distance)), *size)


class Layer:
    """one painted part: its whole mask, its colours, its marks and how far each pixel of it is from the camera"""
    def __init__(self, mask, ink, marks, depth): self.mask, self.ink, self.marks, self.depth = mask, ink, marks, depth
    def copy(self): return Layer(self.mask.copy(), self.ink.copy(), {k: v.copy() for k, v in self.marks.items()}, self.depth.copy())
    def moved(self, dx, dy):
        T = np.float32([[1, 0, dx], [0, 1, dy]]); h, w = self.mask.shape
        return Layer(cv2.warpAffine(self.mask.astype(np.uint8), T, (w, h)) > 0, cv2.warpAffine(self.ink, T, (w, h)), {k: v + [dx, dy] for k, v in self.marks.items()}, np.full_like(self.depth, self.depth[self.mask].min() if self.mask.any() else 0))
    def warped(self, T):
        """an affine picture change, marks included"""
        T = np.float32(T); h, w = self.mask.shape
        return Layer(cv2.warpAffine(self.mask.astype(np.uint8), T, (w, h), flags=cv2.INTER_NEAREST) > 0, cv2.warpAffine(self.ink, T, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), {k: T[:, :2] @ v + T[:, 2] for k, v in self.marks.items()}, np.full_like(self.depth, self.depth[self.mask].min() if self.mask.any() else 0))


def _hull(mask, balls):
    """the outline round some circles: [(x, y, radius)]"""
    ring = [(x + r * math.cos(t), y + r * math.sin(t)) for x, y, r in balls for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    cv2.fillConvexPoly(mask, cv2.convexHull(np.round(ring).astype(np.int32)), 1)


def paint(skel, sheet, P, M, projection, alter=None, colours=None):
    """-> {(side, name): Layer} of a posed body. alter: joint positions to DRAW in place of the true ones, to plant a fault in the drawing only."""
    cam = Camera(projection); W = sheet['widths']; J = dict(P, **{k: np.array(v, float) for k, v in (alter or {}).items()}); colours = colours or COLOURS; L = {}
    def ball(p, width): (x, y), k = cam.project(p); return x, y, width / 2 * k
    def lift(j, frame, r): return J[j] + M[frame] @ np.array([0, r / 2, 0])
    def add(key, *hulls, depth=(), thick=0., facing=()):
        m = np.zeros((cam.h, cam.w), np.uint8)
        for h in hulls: _hull(m, h)
        mask = m > 0; ink = np.full(mask.shape + (3,), 255, np.uint8); z = np.zeros(mask.shape, np.float32); ys, xs = np.nonzero(mask)
        if len(xs):
            box = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1); run = np.cumsum(mask[box], axis=1); light = 1.22 - .44 * run / np.maximum(run[:, -1:], 1)                  # lit from screen left
            ink[box] = np.clip(np.array(colours[key[1]], float)[None, None] * light[:, :, None], 0, 255).astype(np.uint8)
            a, b = depth[0], depth[-1]; (pa, _), (pb, _) = cam.project(J[a]), cam.project(J[b]); v = pb - pa                                                     # near surface: straight from one end to the other
            along = np.clip(((np.arange(box[1].start, box[1].stop)[None] - pa[0]) * v[0] + (np.arange(box[0].start, box[0].stop)[:, None] - pa[1]) * v[1]) / max(v @ v, 1.), 0, 1) if key[0] != 'C' else .5
            ends = (cam.depth(J[a]), cam.depth(J[b])) if key[0] != 'C' else (float(np.mean([cam.depth(J[j]) for j in depth])),) * 2; z[box] = ends[0] + (ends[1] - ends[0]) * along - thick / 2
        for a, b, wide, n in facing:                                          # marks fixed to one side of the body: that is what makes front differ from rear and left from right
            if (M[n[0]] @ np.array(n[1], float)) @ -cam.forward > (-.2 if n[1][0] * (1 if n[0][0] == 'L' else -1) > 0 else .25): (xa, k), (xb, _) = cam.project(a), cam.project(b); cv2.line(ink, tuple(np.round(xa).astype(int).tolist()), tuple(np.round(xb).astype(int).tolist()), (40, 30, 30), max(1, int(wide * k)))
        ink[~mask] = 255; L[key] = Layer(mask, ink, {j: cam.project(J[j])[0].astype(float) for j in PT.BODY[key].landmarks} if key in PT.BODY else {}, z)
    front, back = [0, 0, 1.], [0, 0, -1.]
    r = min(W['head'], .98 * skel.length('head_top')); up = SK.unit(J['head_top'] - J['head']); lo, hi = J['head'] + up * r / 2, J['head_top'] - up * r / 2; face = M['head'] @ np.array(front) * r / 2; side = M['head'] @ np.array([1., 0, 0]) * r * .2
    add(('C', 'head'), [ball(lo, r), ball(hi, r)], depth=('head', 'head_top'), thick=r, facing=[(lo + face * .9 + e * side, lo + face * .9 + e * side + up * r * .12, r * .1, ('head', front)) for e in (-1, 1)])
    add(('C', 'neck'), [ball(J['neck'], W['neck']), ball(J['head'], W['neck'])], depth=('neck', 'head'), thick=W['neck'])
    n = lambda k, a: J[a] + M['chest'] @ np.array(k) * W['torso'] / 2; m1, m2 = J['chest'] * .6 + J['neck'] * .4, J['chest']
    add(('C', 'torso'), [ball(J['Lshoulder'], W['upperarm']), ball(J['Rshoulder'], W['upperarm']), ball(J['neck'], W['neck']), ball(J['chest'], W['torso']), ball(J['spine1'], W['pelvis'] * .9)] +
        [ball(J['spine1'] * .7 + J[s + 'hip'] * .3 + (J[s + 'hip'] - J['pelvis']) * .3, W['pelvis'] * .7) for s in 'LR'], depth=('spine1', 'neck', 'Lshoulder', 'Rshoulder'), thick=W['torso'],
        facing=[(m1 + n(front, 'chest') - J['chest'], m2 + n(front, 'chest') - J['chest'], .02 * skel.height, ('chest', front))] + [(J['neck'] + (n(back, 'chest') - J['chest']) * .8, n(back, 'chest'), .006 * skel.height, ('chest', back))])
    add(('C', 'pelvis'), [ball(J['Lhip'], W['thigh']), ball(J['Rhip'], W['thigh']), ball(J['spine1'], W['pelvis']), ball(J['pelvis'], W['pelvis'])], depth=('pelvis', 'Lhip', 'Rhip'), thick=W['pelvis'])
    neck = J['neck'] + (J['head'] - J['neck']) * .15; wide = M['chest'] @ np.array([W['neck'] * .55, 0, 0]); add(('C', 'collar'), [ball(neck + wide, W['neck'] * .5), ball(neck - wide, W['neck'] * .5)], depth=('neck',), thick=W['torso'] + .02)
    def slants(A, B, R, width, frame, x):
        """a slanted seam in front, the other way behind"""
        return [(A + (B - A) * lo + R @ np.array([x * .3 * width, 0, z * .4 * width]), A + (B - A) * hi + R @ np.array([-x * .3 * width, 0, z * .4 * width]), width * .16, (frame, [0, 0, z])) for z, lo, hi in ((1., .3, .6), (-1., .7, .4))] + \
            [(A + (B - A) * .3 + R @ np.array([-x * .4, 0, -.3]) * width, A + (B - A) * .6 + R @ np.array([-x * .4, 0, .3]) * width, width * .16, (frame, [-x, 0, 0.]))]          # and one inside
    for s in 'LR':
        g = lambda k: s + k; out = [SK.sign_of(s), 0, 0.]
        for name, a, b in (('upperarm', 'shoulder', 'elbow'), ('forearm', 'elbow', 'wrist'), ('thigh', 'hip', 'knee'), ('shin', 'knee', 'ankle')):
            v = M[g(a)] @ np.array(out) * W[name] * .45; A, B = J[g(a)], J[g(b)]
            add((s, name), [ball(A, W[name]), ball(B, W[name])], depth=(g(a), g(b)), thick=W[name], facing=[(A + v + (B - A) * .1, A + v + (B - A) * .8, W[name] * .22, (g(a), out))] + slants(A, B, M[g(a)], W[name], g(a), SK.sign_of(s)))
        thin = W['finger']; fingers = [[ball(J[g(f + str(i))], thin), ball(J[g(f + str(i + 1))], thin)] for f in PT.FINGERS for i in (1, 2, 3)]; v = M[g('wrist')] @ np.array(out) * W['hand'] * .4
        add((s, 'hand'), [ball(J[g('wrist')], W['forearm'] * .8), ball(J[g('index1')], thin * 1.1), ball(J[g('little1')], thin * 1.1), ball(J[g('thumb1')], thin), ball(J[g('hand')], W['hand'])], *fingers, depth=(g('wrist'), g('middle4')), thick=W['hand'],
            facing=[(J[g('wrist')] * .7 + J[g('middle1')] * .3 + v, J[g('middle1')] + v, W['hand'] * .5, (g('wrist'), out))])
        w = W['foot']; wide = lambda j, frame, r: [ball(lift(g(j), g(frame), w * r) + M[g(frame)] @ np.array([x * (1 - r) * w / 2, 0, 0]), w * r) for x in (-1, 1)]; v = M[g('ankle')] @ np.array(out) * w * .4
        add((s, 'foot'), [ball(J[g('ankle')], W['shin'] * .9), *wide('heel', 'ankle', .7), *wide('ball', 'ankle', .7)], [*wide('ball', 'ball', .7), *wide('toe', 'ball', .5)],
            depth=(g('heel'), g('toe')), thick=w, facing=[(lift(g('heel'), g('ankle'), w * .7) + v, lift(g('ball'), g('ankle'), w * .7) + v, w * .2, (g('ankle'), out))])
    return L


def compose(layers, nearer=()):
    """the nearest part shows at every pixel, on white -> (picture RGB, {key: what shows}). nearer: keys painted over everything, to plant a wrong order"""
    keys = list(layers); z = np.stack([np.where(layers[k].mask, layers[k].depth - (100 if k in nearer else 0), np.inf) for k in keys]); owner = np.where(np.isfinite(z).any(0), z.argmin(0), -1); img = np.full(owner.shape + (3,), 255, np.uint8)
    for i, k in enumerate(keys): m = owner == i; img[m] = layers[k].ink[m]
    return img, {k: owner == i for i, k in enumerate(keys)}


def png(path, img):
    ok, data = cv2.imencode('.png', img[:, :, ::-1] if img.ndim == 3 else img, [cv2.IMWRITE_PNG_COMPRESSION, 1]); Path(path).write_bytes(data.tobytes()); return dict(path=Path(path).name, sha256=sha_bytes(data.tobytes()))


def layers(sheet, actor):
    """the canonical list of the painted layers: one for each part of the body and costume"""
    keys = list(PT.BODY) + [(c['side'], c['name']) for c in sheet['costume']]; ident = lambda k: '.'.join((actor,) + k)
    return [dict(id=ident(k), version=1, fingerprint=sha_data(['made from nothing', ident(k)]), sha256=sha_data(['paint', ident(k)]), actor=actor, side=k[0], part=k[1]) for k in keys]


def evidence(folder, skel, sheet, actor, joints, projection, layers, img, shows, bound, when, source='observer'):
    """parts-2 data and its files. Marks are whole pixels, as someone reading a picture would give them. Expected: from the body and the camera alone."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); ident = lambda k: '.'.join((actor,) + k); seen = []
    for k, l in layers.items():
        if not shows[k].any(): continue
        seen.append(dict(id=ident(k), amodal=png(folder / f'{k[0]}-{k[1]}-whole.png', l.mask.astype(np.uint8) * 255), visible=png(folder / f'{k[0]}-{k[1]}-shows.png', shows[k].astype(np.uint8) * 255), layer=ident(k), landmarks={j: [int(round(v)) for v in p] for j, p in l.marks.items()} if shows[k].sum() > .03 * l.mask.sum() else {}))          # nobody can place a joint on a sliver
    return dict(format='parts-2', **when, image=dict(png(folder / 'picture.png', img), width=img.shape[1], height=img.shape[0]), projection=projection,
                bound_to=dict({k: bound[k] for k in ('motion', 'skeleton', 'camera', 'plan')}, layers=[{n: l[n] for n in ('id', 'version', 'sha256')} for l in bound['layers']]),
                expected=dict(source='plan+projection', parts=AS.derive_expected(skel, joints, projection, sheet, actor)), observed=dict(source=source, observer=dict(name='fixture-reader', version='1'), parts=seen))


# ------------------------------------------------------------------------------------------------ a character sheet with its pictures
VIEW_YAW = dict(front=0, side=90, back=180, threequarter=45)
MOODS = ('neutral', 'head-turn', 'head-tilt', 'angry')


def _face(mood):
    img = np.full((160, 160, 3), 255, np.uint8); cv2.circle(img, (80, 80), 60, (90, 80, 80), 5); t = MOODS.index(mood) * 5
    for e in (-1, 1): cv2.circle(img, (80 + e * 22 + t, 70), 6, (40, 40, 40), -1)
    cv2.line(img, (60, 110 - t), (100, 110 + t), (40, 40, 40), 4); return img


def write_sheet(folder, name, owner=None, asymmetric=('the stripe on the outer side',)):
    """a whole made-up character sheet: design set, model sheet, hands, panels. -> path of the sheet. owner: a throwaway test key; takes the fixture mark off and signs, in this folder only"""
    d = Path(folder); (d / 'panels').mkdir(parents=True); b = BODIES[name]; O, W = offsets(b), widths(b); who = f'mannequin-{name}'
    rng = np.random.default_rng(len(name)); png(d / 'panels' / 'made-up-panel.png', rng.integers(0, 255, (900, 720, 3), np.uint8)); panel = sha_file(d / 'panels' / 'made-up-panel.png'); src = [dict(panel='made-up-panel', sha256=panel, region=[10, 10, 600, 700])]
    S = dict(format='character-sheet-1', id=who + '-sheet', version=1, character=who, fixture=owner is None, unit='m', height=b['height'], offsets=O, widths=W, views={}, palette=dict(neutral={k: list(v) for k, v in COLOURS.items()}),
             costume=[dict(name='collar', side='C', anchor='neck', joins=['neck', 'torso'])], asymmetric=list(asymmetric), uneven=[], expressions=['angry'], hands=[])
    skel = SK.Skeleton(SK.build(S, '0' * 64)); assets = []; H = b['height']
    def asset(id, role, file, img, **more): assets.append(dict(id=id, role=role, file=file, sha256=png(d / file, img)['sha256'], size=[img.shape[1], img.shape[0]], sources=src, **more))
    for view, yaw in VIEW_YAW.items():
        pose = skel.grounded({'root': dict(yaw=yaw), 'Lshoulder': dict(abd=20), 'Rshoulder': dict(abd=20)}); P, M = skel.fk(pose, frames=True); cam = camera((0, H / 2, 0), H, 60.); L = paint(skel, S, P, M, cam); img, _ = compose(L); C = Camera(cam)
        px = {j: C.project(p)[0] for j, p in P.items()}; box, why = PV.measure(img[:, :, ::-1]); row = lambda j: int(round(px[j][1])); at = lambda j: [int(round(v)) for v in px[j]]
        lm = dict(head_top=int(box['top']), chin=row('head'), shoulder=row('Lshoulder'), hip=row('Lhip'), knee=row('Lknee'), ankle=row('Lankle'), sole=int(box['bottom']))
        if view == 'front': lm.update({s + j: at(s + j) for s in 'LR' for j in ('shoulder', 'elbow', 'wrist')})
        asset(view, 'turnaround-' + view, f'{view}.png', img, landmarks=lm); S['views'][view] = dict(yaw=yaw, landmarks={s + j: at(s + j) for s in 'LR' for j in ('shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle')})
    for mood in MOODS: asset(mood, 'expression:' + mood, f'face-{mood}.png', _face(mood))
    for s in 'LR':
        P, M = skel.fk(frames=True)
        for face, x in (('back', 1), ('palm', -1)):
            w = P[s + 'middle1']; cam = look_at(w + np.array([x * SK.sign_of(s) * 2., 0, 0]), w, 8. * H / 1.8, 300, 300); L = paint(skel, S, P, M, cam)[s, 'hand']; img, _ = compose({(s, 'hand'): L}); C = Camera(cam); f = f'hand-{s}-{face}.png'
            S['hands'].append(dict(id=f'hand-{s}-{face}', side=s, face=face, pose='open', file=f, sha256=png(d / f, img)['sha256'], size=[300, 300], sources=src, landmarks={k: [int(round(v)) for v in C.project(P[s + k])[0]] for k in SH.HAND_MARKS}))
    D = dict(format='design-set-1', id=who + '-set', version=1, subject=who, kind='character', level=1, fixture=owner is None, scale=H, note='MADE UP for tests: plain shapes', assets=assets)
    D['approval'] = dict(assets=[dict(asset=a['id'], sha256=a['sha256']) for a in assets], set_sha256=PV.digest(D), by='test')
    size = lambda j: round(float(np.linalg.norm(O[j])), 5); model = dict(format='model-sheet-1', id=who + '-model', version=1, character=who, skeleton='humanoid', unit='m', scale=1.0, tol=.03, rest={k: size(j) for k, j in SK.SHEET_BONES.items()}, stretch=[], fixture=owner is None,
                                                                         parents=[dict(asset=v, sha256=next(a['sha256'] for a in assets if a['id'] == v)) for v in ('front', 'side')])
    save(d / 'set.json', D); save(d / 'model.json', model); path = d / 'sheet.json'; save(path, S); settle(path, owner); return path


def save(path, data): Path(path).write_text(json.dumps(data, indent=1) + '\n')


def settle(path, owner=None):
    """bind a sheet to its two files as they are now, and sign it again when asked"""
    path = Path(path); S = json.loads(path.read_text()); S.pop('approval', None)
    for k, f in (('design_set', 'set.json'), ('model_sheet', 'model.json')): S[k] = dict(file=f, sha256=sha_file(path.parent / f))
    if owner: S = SH.sign(S, owner, '2000-01-01T00:00:00Z', 'test-approval-'+uuid.uuid4().hex)
    save(path, S)
