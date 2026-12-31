"""ART PREPARATION. art.py ART_DIR OUT_DIR. Keys the drawings off green, grades them for dusk, packs one 1920x1080 atlas per figure."""
import cv2, numpy as np, sys, os, json
A, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True); W, H = 1920, 1080; rng = np.random.default_rng(7)
def key(n):
    i = cv2.imread(f'{A}/{n}/drawn.png').astype(np.float32); b, g, r = cv2.split(i); m = np.maximum(b, r); a = 1 - np.clip((g - m - 25) / 130, 0, 1); a = np.clip((a - .15) / .8, 0, 1)
    g2 = np.minimum(g, m + 6); soft = np.clip(a, .02, 1)[..., None]; c = cv2.merge([b, g2, r]); return np.dstack([np.clip(c, 0, 255), a * 255])
def grade(i, k=(1.0, .90, .97), warm=.0): j = i.copy(); j[..., :3] = np.clip(j[..., :3] * np.array(k, np.float32), 0, 255); return j
def clean(i):                                                # colour under transparent edges = nearest ink, so no halo when scaled
    m = (i[..., 3] < 8).astype(np.uint8); c = i[..., :3].astype(np.uint8); d = cv2.dilate(c, np.ones((5, 5))); return i
def save(n, i): cv2.imwrite(f'{O}/{n}.png', np.clip(i, 0, 255).astype(np.uint8))
BOX = dict(H=dict(torso=(120, 33, 213, 408), upper=(528, 59, 173, 368), grip=(911, 93, 113, 324), open=(1266, 92, 115, 353), skirt=(116, 498, 231, 506), thigh=(521, 539, 173, 421), shin=(878, 627, 180, 325), shoe=(1220, 768, 198, 117)),
           P=dict(torso=(146, 57, 202, 390), upper=(540, 100, 156, 352), grip=(916, 147, 102, 306), open=(1260, 145, 98, 333), skirt=(112, 535, 254, 437), thigh=(517, 568, 181, 374), shin=(858, 568, 174, 371), shoe=(1192, 835, 218, 83)))
FACE = dict(H=[(28, 57, 490, 614), (576, 57, 485, 614), (1117, 57, 486, 614), (1661, 57, 487, 614)], P=[(75, 172, 369, 440), (528, 172, 369, 440), (981, 173, 370, 439), (1434, 172, 368, 440)])
rig = {}
for w, n in (('H', 'hero'), ('P', 'pony')):
    P, Q = grade(key(n + '-parts')), grade(key(n + '-faces')); at = np.zeros((H, W, 4), np.float32); R = {}; x = y = row = 0; pad = 16
    items = [(k, P, b, 1) for k, b in BOX[w].items()] + [('far_' + k, P, BOX[w][k], .74) for k in ('upper', 'grip', 'open', 'thigh', 'shin', 'shoe')] + [(f'face{i}', Q, b, 1) for i, b in enumerate(FACE[w])] + ([('hair', Q, (1948, 22, 145, 691), 1)] if w == 'P' else [])
    q = .80 if w == 'H' else .78; items.sort(key=lambda t: -t[2][3])
    for k, src, (bx, by, bw, bh), dim in items:
        c = src[max(0, by - 2):by + bh + 2, max(0, bx - 2):bx + bw + 2].copy(); c[..., :3] *= dim if dim == 1 else np.array([dim * 1.08, dim, dim]); al = c[..., 3:] / 255; c[..., :3] *= al; c = cv2.resize(c, None, fx=q, fy=q, interpolation=cv2.INTER_AREA); al = np.maximum(c[..., 3:] / 255, 1e-3); c[..., :3] = c[..., :3] / al
        h, v = c.shape[:2]
        if x + v + pad > W: x = 0; y += row + pad; row = 0
        assert y + h <= H, (w, k, y + h); at[y:y + h, x:x + v] = c; R[k] = [x, y, v, h, max(0, bx - 2), max(0, by - 2), q]; x += v + pad; row = max(row, h)
    save(w + '-atlas', at); save(w + '-atlas-flip', at[:, ::-1]); rig[w] = R
json.dump(rig, open(f'{O}/atlas.json', 'w'))
fit = lambda i, w=W, h=H: cv2.resize(i, (w, h), interpolation=cv2.INTER_LANCZOS4)
save('front', fit(grade(key('hero-front'))))
for n in ('grip-open', 'grip-two', 'free-arm'): save(n, fit(grade(key(n))))
sky = cv2.imread(f'{A}/sky/drawn.png'); save('sky', fit(sky)); save('sky-dark', cv2.GaussianBlur(fit(sky).astype(np.float32) * np.array([.62, .5, .55]), (0, 0), 14))
# bridge: two drawings, each cut in halves so the picture keeps its full sharpness in a 1920-wide layer
for n, x0 in (('deck-edge', 0), ('deck-run', 420)):
    k = grade(key(n), (1.0, .95, .98)); k = k[(110 if x0 else 0):, x0:]; h = k.shape[1] // 2
    if not x0: k[:, -80:, 3] *= np.linspace(1, 0, 80)[None]                    # fades into the next drawing
    for j in (0, 1): c = k[:, j * h:(j + 1) * h + (6 if j == 0 else 0)]; save(f'{n}{j}', cv2.resize(c, (1920, round(1920 * c.shape[0] / c.shape[1])), interpolation=cv2.INTER_LANCZOS4)[:H]); print(n, j, c.shape, 1920 / c.shape[1])
# mist: soft lavender banks, tileable
def noise(w, h, s): a = rng.normal(size=(h, w)).astype(np.float32); a = np.hstack([a, a, a]); a = cv2.GaussianBlur(a, (0, 0), sigmaX=s * 2.6, sigmaY=s)[:, w:2 * w]; return (a - a.min()) / (a.max() - a.min())
m = noise(W, H, 34) * .65 + noise(W, H, 13) * .35; yy = np.linspace(0, 1, H)[:, None]; al = np.clip((m - .42) * 3, 0, 1) * np.clip((yy - .15) * 2.2, 0, 1) * np.clip((1 - yy) * 5, 0, 1); save('mist', np.dstack([np.full((H, W), 232), np.full((H, W), 196), np.full((H, W), 205), al * 190]))
# light: warm glow low in the sky and dark corners
xx = np.linspace(-1, 1, W)[None]; g = np.exp(-((xx / .7) ** 2 + ((yy - .48) / .28) ** 2)); save('glow', np.dstack([np.full((H, W), 90), np.full((H, W), 140), np.full((H, W), 255), g * 58])); d = np.clip(np.hypot(xx, (yy - .5) * 1.7) - .72, 0, 1); save('vignette', np.dstack([np.full((H, W), 48), np.full((H, W), 18), np.full((H, W), 26), d * 210]))
# effects atlas, 8 x 4 cells of 240: leaves 0-5, dust 8-9, splash 10-12, shadow 16, streak 17
S4 = 4; fx = np.zeros((H * 1, W, 4), np.float32)
def cell(i, draw): c = np.zeros((960, 960, 4), np.uint8); draw(c); c = c.astype(np.float32); c[..., :3] *= c[..., 3:] / 255; c = cv2.resize(c, (240, 240), interpolation=cv2.INTER_AREA); c[..., :3] /= np.maximum(c[..., 3:] / 255, 1e-3); fx[i // 8 * 240:i // 8 * 240 + 240, i % 8 * 240:i % 8 * 240 + 240] = c
def poly(c, p, col, line=14, ink=(28, 18, 30, 255)): p = np.array(p, np.int32); cv2.fillPoly(c, [p], (*col, 255), cv2.LINE_AA); line and cv2.polylines(c, [p], True, ink, line, cv2.LINE_AA)
for i, col in enumerate([(40, 96, 214), (38, 134, 226), (46, 62, 182), (60, 150, 214), (52, 84, 196), (60, 112, 150)]):
    def leaf(c, i=i, col=col):
        u = np.linspace(0, np.pi, 40); b = (-60, 40, 90, -30, 60, -90)[i]; fat = (1, .8, 1.15, .9, 1.05, .75)[i]; mid = lambda v: 480 + b * np.sin(v)          # a curled, pointed leaf with veins
        p = [(mid(v) + fat * 200 * np.sin(v) ** 1.3 * (1 + .3 * np.cos(v)), 470 - 390 * np.cos(v)) for v in u] + [(mid(v) - fat * 175 * np.sin(v) ** 1.3 * (1 + .3 * np.cos(v)), 470 - 390 * np.cos(v)) for v in u[::-1]]; poly(c, p, col)
        cv2.polylines(c, [np.array([(mid(v), 470 - 390 * np.cos(v)) for v in u] + [(500, 940)], np.int32)], False, (28, 18, 60, 255), 13, cv2.LINE_AA)
        for v in (1.0, 1.5, 2.0):
            for q in (-1, 1): cv2.line(c, (int(mid(v)), int(470 - 390 * np.cos(v))), (int(mid(v) + q * 120 * fat), int(380 - 390 * np.cos(v))), (28, 18, 60, 255), 7, cv2.LINE_AA)
    cell(i, leaf)
def puff(c, s): r = np.random.default_rng(s); [cv2.circle(c, (int(480 + 190 * np.cos(a)), int(520 + 130 * np.sin(a))), int(150 + 70 * r.random()), (196, 182, 200, 205), -1, cv2.LINE_AA) for a in np.linspace(0, 6.28, 8)[:-1]]; cv2.circle(c, (480, 520), 200, (214, 202, 218, 205), -1, cv2.LINE_AA)
cell(8, lambda c: puff(c, 1)); cell(9, lambda c: puff(c, 2))
def drop(c, a): u = np.linspace(0, 2 * np.pi, 60); poly(c, [(480 + a * np.sin(v) * (np.sin(v / 2) ** 1.4), 480 - 400 * np.cos(v)) for v in u], (245, 214, 205), 16, (120, 70, 80, 255))
cell(10, lambda c: drop(c, 170)); cell(11, lambda c: drop(c, 230)); cell(12, lambda c: drop(c, 120))
gy, gx = np.mgrid[-1:1:240j, -1:1:240j]; sh = np.clip(1 - np.hypot(gx, gy), 0, 1) ** .8; fx[480:720, 0:240] = np.dstack([np.full((240, 240), 40), np.full((240, 240), 16), np.full((240, 240), 24), sh * 170])
st = np.clip(1 - np.abs(gy) * 9, 0, 1) * np.clip(1 - gx ** 2, 0, 1); fx[480:720, 240:480] = np.dstack([np.full((240, 240), 250), np.full((240, 240), 225), np.full((240, 240), 235), st * 120]); save('fx', fx)
