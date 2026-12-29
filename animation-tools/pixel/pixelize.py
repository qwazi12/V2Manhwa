"""Palette stage of the pixel pipeline (pix-1): turns the Blender passes into pixel-art frames.

    python3 pixel/pixelize.py PASS_DIR KIT.json BAKE.json OUT_DIR [--scale 5]

For each frame: shade bands with hysteresis (no band flicker on a threshold), kit ramps, rim
light, selective outlines, face pixels, sky, cloud, mist, wind dust and footfall dust; every
colour comes from the kit's palette and the frame is refused if one does not. Writes
  small/NNNN.png   the canvas at its own size (what the checks read)
  big/NNNN.png     nearest-neighbour enlargement, moved by the camera's sub-pixel remainder
  frames.json      per-frame record: colours used, per-actor pixel counts, events
No blur, no smoothing, no resampling other than whole-pixel enlargement.
"""
import json, sys, os, math
import numpy as np, cv2

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
THR = (.30, .45, .62); HYS = .02
PRIORITY = {0: -1, 2: 0, 1: 1, 7: 2, 8: 2, 11: 3, 12: 3, 3: 4, 4: 4, 5: 5, 6: 5, 9: 6, 10: 6}   # part -> how far in front it usually is
ENT_PLACE, ENT_PROP, ENT_CLOTH = 9, 10, 11

def hexrgb(h): h = h.lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
def mix(a, b, t): return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))

class Palette:
    """Every colour the output may contain, built once from the kit."""
    def __init__(self, kit):
        self.kit = kit; self.col = []; self.idx = {}; R = kit['ramps']; haze = hexrgb(kit['haze'])
        self.outline = self.add(hexrgb(kit['outline']))
        self.ramp = {n: [self.add(hexrgb(c)) for c in v] for n, v in R.items()}
        self.far = {n: [self.add(mix(hexrgb(c), haze, .32)) for c in v] for n, v in R.items()}     # distance step for far figures
        s = kit['sky']; self.sky = [self.add(hexrgb(c)) for c in s['bands']]; self.cloud = [self.add(hexrgb(c)) for c in s['cloud']]
        self.mist = self.add(hexrgb(s['mist'])); self.dust = [self.add(hexrgb(c)) for c in s['dust']]
        self.eye = {k: self.add(hexrgb(v)) for k, v in kit['eye'].items()}
        self.rgb = np.array(self.col, np.uint8)
    def add(self, c):
        if c not in self.idx: self.idx[c] = len(self.col); self.col.append(c)
        return self.idx[c]

def noise_tex(w, h, seed, cell):
    r = np.random.RandomState(seed); g = r.rand(h // cell + 2, w // cell + 2).astype(np.float32)
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)

def neigh(a, dy, dx, fill):
    o = np.full_like(a, fill); H, W = a.shape
    ys = slice(max(dy, 0), H + min(dy, 0)); xs = slice(max(dx, 0), W + min(dx, 0)); yd = slice(max(-dy, 0), H + min(-dy, 0)); xd = slice(max(-dx, 0), W + min(-dx, 0))
    o[yd, xd] = a[ys, xs]; return o

def main():
    A = sys.argv[1:]; scale = int(A[A.index('--scale') + 1]) if '--scale' in A else 5
    PD, KITP, BAKE, OUT = A[0], A[1], A[2], A[3]
    kit = json.load(open(KITP)); meta = json.load(open(PD + '/meta.json')); bake = json.load(open(BAKE)); P = Palette(kit)
    W, H, MG = meta['width'], meta['height'], meta['margin']; RW, RH = W + 2 * MG, H + 2 * MG
    os.makedirs(OUT + '/small', exist_ok=True); os.makedirs(OUT + '/big', exist_ok=True)
    ent = json.load(open(PD + '/job.json'))['entities']; name_of = {v: k for k, v in ent.items()}
    mid = kit['material_ids']; ACT_MAT = {v: k for k, v in mid.items() if k in ('skin', 'hair', 'robe', 'collar', 'sash', 'band', 'wrap', 'legs', 'shin', 'blood')}
    ENV_MAT = {v: k for k, v in mid.items() if k in ('pave1', 'pave2', 'pave3', 'wall', 'cap', 'roof', 'wood', 'stone', 'banner', 'far')}
    cloudtex = noise_tex(2048, 256, 11, 24); misttex = noise_tex(2048, 256, 5, 40); yy, xx = np.mgrid[0:RH, 0:RW]; bay = BAYER[yy % 4, xx % 4]
    rs = np.random.RandomState(3); MOTES = rs.rand(90, 4)             # wind dust: x, height, z, phase (world-anchored box around the action)
    prev = None; rec = []; puffs = []; contact_state = {}; KEYS = []; BANDS = []; MF = meta['frames']
    for fi, fr in enumerate(MF):        # pass 1: shade bands for every frame
        f = fr['f']; idp = cv2.imread('%s/id/%04d.png' % (PD, f))[..., ::-1]; e, m, p = [np.rint(idp[..., k] / 17.0).astype(np.int32) for k in range(3)]
        L = cv2.imread('%s/light/%04d.png' % (PD, f), 0).astype(np.float32) / 255; SH = cv2.imread('%s/shadow/%04d.png' % (PD, f), 0) < 13
        actor = (e >= 1) & (e <= 8); key = e * 10000 + m * 100 + p; band = np.digitize(L, THR).astype(np.int32)
        if prev is not None and prev['shot'] == fr['shot']:      # hysteresis against the previous frame where the same thing is under the pixel
            near = np.min(np.abs(L[..., None] - np.array(THR)[None, None]), axis=2) < HYS
            keep = near & (prev['key'] == key) & (np.abs(prev['band'] - band) == 1); band = np.where(keep, prev['band'], band)
        prev = dict(key=key, band=band.copy(), shot=fr['shot'])
        KEYS.append(key); BANDS.append(np.where(SH & ~actor, np.maximum(band - 1, 0), band).astype(np.int8))
    for fi, fr in enumerate(MF):
        f = fr['f']; key = KEYS[fi]; e, m, p = key // 10000, (key // 100) % 100, key % 100; actor = (e >= 1) & (e <= 8); band = BANDS[fi].astype(np.int32)
        if 0 < fi < len(MF) - 1 and MF[fi - 1]['shot'] == fr['shot'] == MF[fi + 1]['shot']:      # three-frame median: a band may not go A, B, A on an unchanged surface
            st = (KEYS[fi - 1] == key) & (KEYS[fi + 1] == key); med = np.median(np.stack([BANDS[fi - 1], BANDS[fi], BANDS[fi + 1]]), axis=0).astype(np.int32); band = np.where(st, med, band)
        # single stray pixels inside one surface take the band around them
        for _ in range(1):
            same = [(neigh(key, dy, dx, -1) == key) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))]; nb = [neigh(band, dy, dx, -1) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            agree = sum(((nb[i] == band) & same[i]).astype(np.int32) for i in range(4)); nsame = sum(s_.astype(np.int32) for s_ in same)
            lonely = (agree == 0) & (nsame >= 3); band = np.where(lonely, np.where(same[0], nb[0], nb[1]), band); band = np.clip(band, 0, 3)
        # ---- rim light on figures: the light is behind and to the upper left
        up_left_open = actor & (~neigh(actor, 1, 0, False) | ~neigh(actor, 0, 1, False)) & (neigh(e, 1, 0, 0) != e) | (actor & (neigh(e, 0, 1, 0) != e) & ~neigh(actor, 0, 1, False))
        band = np.where(up_left_open, 3, band)
        # ---- colours
        out = np.zeros((RH, RW), np.int32)
        # sky: bands with a fixed screen dither, cloud drifting in whole pixels
        t = fr['t']; tq = (f // 4) * 4 / meta['fps']; yaw = math.atan2(fr['cam']['fwd'][1], fr['cam']['fwd'][0]); panr = yaw * fr['focal_px'] * .6
        if fi and MF[fi - 1]['shot'] == fr['shot'] and abs(panr - pan_prev) < .8: pan = pan_prev      # hold: the far layers may not step back and forth on a rounding edge
        else: pan = int(round(panr))
        pan_prev = pan
        g = (yy / RH) * 1.55 * (len(P.sky) - 1) + (bay - .5) * .9; sk = np.clip(np.floor(g + .5), 0, len(P.sky) - 1).astype(np.int32); sky = np.array(P.sky)[sk]
        cx = ((xx + pan + int(tq * 6)) // 3) % 2048; cv = cloudtex[(yy + 20) % 256, cx] - (yy / RH) * .55
        sky = np.where(cv > .60, P.cloud[0], sky); sky = np.where(cv > .72, P.cloud[1], sky); sky = np.where(cv > .86, P.cloud[2], sky)
        out[:] = sky
        dist = {a: fr['actors'][a]['dist'] for a in fr['actors']}
        for ev in np.unique(e):
            if ev == 0: continue
            me_ = e == ev
            for mv in np.unique(m[me_]):
                mk = me_ & (m == mv)
                if 1 <= ev <= 8:
                    a = name_of[ev]; rn = kit['actors'][a].get(ACT_MAT[mv], ACT_MAT[mv]) if ACT_MAT[mv] != 'blood' else 'blood'
                    if rn in ('legs',): rn = 'dark_wrap'
                    ramp = (P.far if dist.get(a, 0) > 10.5 else P.ramp)[rn]
                else: ramp = P.ramp[ENV_MAT[mv]]
                out[mk] = np.array(ramp)[band[mk]]
        # mist low on the far ground and the wall foot, dithered, drifting in whole pixels
        env_far = (e == ENT_PLACE) & (m >= 4); hz = fr['cam']['anchor_px'][1] + MG
        mv_ = misttex[(yy * 2) % 256, (xx + pan + int(tq * 9)) % 2048]; dens = np.clip(1 - np.abs(yy - (hz - 4)) / 20.0, 0, 1) * (.1 + mv_ * 1.0); lvl = np.floor(dens * 4) / 4      # density in steps, so the dither pattern holds still while the mist drifts
        out = np.where((env_far | ((e == ENT_PLACE) & (m == mid['far']))) & (lvl > bay + .25), P.mist, out)
        # ---- outlines
        OL = P.outline
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ne, npart, nkey = neigh(e, dy, dx, 0), neigh(p, dy, dx, 0), neigh(key, dy, dx, 0); nact = (ne >= 1) & (ne <= 8)
            out = np.where(~actor & nact, OL, out)                                     # outside line round every figure
            for ev in np.unique(e[actor]) if actor.any() else []:
                a = name_of[ev]; other = actor & (e == ev) & nact & (ne != ev)
                for ov in np.unique(ne[other]) if other.any() else []:
                    if dist.get(a, 0) >= dist.get(name_of[ov], 0): out = np.where(other & (ne == ov), OL, out)   # the farther figure carries the line
            inner = actor & (ne == e) & (npart != p); pr = np.vectorize(PRIORITY.get)(p, 0); npr = np.vectorize(PRIORITY.get)(npart, 0)
            darker = inner & (pr < npr)
            if darker.any():
                for ev in np.unique(e[darker]):
                    a = name_of[ev]
                    for mv in np.unique(m[darker & (e == ev)]):
                        rn = kit['actors'][a].get(ACT_MAT[mv], ACT_MAT[mv]) if ACT_MAT[mv] != 'blood' else 'blood'
                        rn = 'dark_wrap' if rn == 'legs' else rn; sel = darker & (e == ev) & (m == mv); out[sel] = (P.far if dist.get(a, 0) > 10.5 else P.ramp)[rn][0]
            prop = (e == ENT_PROP); out = np.where(~prop & ~actor & (ne == ENT_PROP), P.ramp['stone'][0], out)
            out = np.where((e == 0) & (ne == ENT_PLACE), P.ramp['roof'][0], out)        # roofs and walls keep a dark edge against the sky
        # ---- cluster clean-up: a figure or prop pixel with no like neighbour takes the colour beside it
        pad = np.pad(out, 1, constant_values=-1); alone = np.ones(out.shape, bool)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx: alone &= pad[1 + dy:1 + dy + RH, 1 + dx:1 + dx + RW] != out
        fix = alone & ((actor) | (e == ENT_PROP)) & (out != OL)
        for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            ok_ = fix & (neigh(e, dy, dx, -1) == e) & (neigh(out, dy, dx, OL) != OL); out = np.where(ok_, neigh(out, dy, dx, 0), out); fix &= ~ok_
        # ---- faces: pixels placed from the head's own projected points, only on that head's skin
        faces = {}
        def dot(x, y, ev, c, skin_only=True):
            if 0 <= x < RW and 0 <= y < RH and e[y, x] == ev and (m[y, x] == mid['skin'] or not skin_only): out[y, x] = c; return 1
            return 0
        for a, av in fr['actors'].items():
            k = kit['actors'][a]; hp = av['headpx']; ev = ent[a]; n_ = 0     # hp: head radius in pixels
            if av['facing'] < .05 or hp < 2.2: faces[a] = 0; continue
            eyes = [('L', av['eyeL'], av['browL']), ('R', av['eyeR'], av['browR'])]; cxh = av['head'][0]
            if av['facing'] < .5: eyes = [min(eyes, key=lambda q: q[1][2])]
            iris = P.eye[k.get('eye', 'default')] if k.get('eye') else P.eye['default']; dark = P.eye['default']; RS = P.far if av['dist'] > 10.5 else P.ramp; skin0 = RS[k['skin']][0]; hair0 = RS[k['hair']][0]
            for side, q, bq in eyes:
                x, y = int(round(q[0] + MG)), int(round(q[1] + MG)); out_dir = 1 if q[0] >= cxh else -1
                if hp >= 6:      # close: lash line, iris with a white beside it, brow
                    n_ += dot(x, y - 1, ev, dark) + dot(x + out_dir, y - 1, ev, dark) + dot(x, y, ev, iris) + dot(x + out_dir, y, ev, P.eye['white'])
                    by = int(round(bq[1] + MG)) - 2; n_ += dot(x, by, ev, hair0) + dot(x + out_dir, by, ev, hair0)
                else: n_ += dot(x, y, ev, dark)
            x, y = int(round(av['mouth'][0] + MG)), int(round(av['mouth'][1] + MG))
            if k.get('mouth_blood'): n_ += dot(x, y, ev, P.ramp['blood'][2]) + dot(x, y + 1, ev, P.ramp['blood'][1], False)
            elif hp >= 6 and av['facing'] >= .5: n_ += dot(x, y, ev, skin0) + dot(x + 1, y, ev, skin0)
            elif hp >= 4: n_ += dot(x, y, ev, skin0)
            faces[a] = n_
        # ---- wind dust (world-anchored) and footfall dust
        cam = fr['cam']; eye = np.array(cam['eye']); R_, U_, F_ = np.array(cam['right']), np.array(cam['up']), np.array(cam['fwd'])
        def proj(pw):
            d = np.asarray(pw) - eye; z = d @ F_
            return (W / 2 + fr['focal_px'] * (d @ R_) / z - fr['sub'][0] + MG, H / 2 - fr['focal_px'] * (d @ U_) / z - fr['sub'][1] + MG, z)
        look = np.array(cam['look']); hero_d = min(dist.values()) if dist else 5
        for (mx, mh, mz, ph) in MOTES:
            wx = look[0] - 9 + ((mx * 18 + t * (1.1 + ph * .8)) % 18); wy = look[1] - 6 + mz * 12; wz = .15 + mh * 2.6 + .12 * math.sin(t * 2 + ph * 9)
            x, y, z = proj((wx, wy, wz))
            if z < .5: continue
            x, y = int(round(x)), int(round(y))
            if 0 <= x < RW and 0 <= y < RH and (z < hero_d or not actor[y, x]) and e[y, x] != 0: out[y, x] = P.dust[1 if ph > .6 and z < 9 else 0]
        srcf = fr['actors'].get('hero', {}).get('pose_from', f)
        for a in fr['actors']:
            pf = fr['actors'][a]['pose_from']; J = bake['frames'][pf]['J'].get(a); Jp = bake['frames'][max(pf - 1, 0)]['J'].get(a)
            if not J or not Jp: continue
            for n_ in 'LR':
                y1, y0 = J[n_ + 'ankle'][1], Jp[n_ + 'ankle'][1]; sp = math.dist(J['hip'], Jp['hip']) * bake['fps']; k_ = (a, n_)
                down = y1 < .11 and y0 >= .11 and sp > 1.5
                if down and contact_state.get(k_) != pf: contact_state[k_] = pf; puffs.append(dict(at=[J[n_ + 'ankle'][0], J[n_ + 'ankle'][2], .04], born=f, a=a))
        events = []
        for pf_ in puffs:
            age = f - pf_['born']
            if not 0 <= age < 10: continue
            step = age // 2; x, y, z = proj(pf_['at'])       # dust on twos
            if z < .5: continue
            sc = fr['focal_px'] / z; events.append(('puff', pf_['a'], pf_['born']))
            for q in range(7):
                an = q * .9 + pf_['born']; rad = (.10 + .07 * step) * sc * (1 + .3 * math.sin(q * 2.1)); px_ = int(round(x + math.cos(an) * rad * 1.5)); py_ = int(round(y - abs(math.sin(an)) * rad * .7 - step * .5))
                if 0 <= px_ < RW and 0 <= py_ < RH and not actor[py_, px_] and step < 4 + (q % 2): out[py_, px_] = P.dust[1 if step < 2 else 0]
        # ---- write
        rgb = P.rgb[out]; small = rgb[MG:MG + H, MG:MG + W]
        cv2.imwrite('%s/small/%04d.png' % (OUT, f), small[..., ::-1])
        big = np.repeat(np.repeat(rgb, scale, axis=0), scale, axis=1); ox = MG * scale - int(round(fr['sub'][0] * scale)); oy = MG * scale - int(round(fr['sub'][1] * scale))
        cv2.imwrite('%s/big/%04d.png' % (OUT, f), big[oy:oy + H * scale, ox:ox + W * scale][..., ::-1])
        used = np.unique(out[MG:MG + H, MG:MG + W]); cnt = {name_of[int(ev)]: int((e[MG:MG + H, MG:MG + W] == ev).sum()) for ev in np.unique(e) if 1 <= ev <= 8}
        rec.append(dict(f=f, shot=fr['shot'], t=t, colours=len(used), actor_px=cnt, faces=faces, events=len(events), sub=fr['sub'], offset=[ox - MG * scale, oy - MG * scale],
                        pose_from={a: fr['actors'][a]['pose_from'] for a in fr['actors']}))
    json.dump(dict(palette=[list(c) for c in P.col], palette_size=len(P.col), scale=scale, width=W, height=H, frames=rec), open(OUT + '/frames.json', 'w'))
    print('PIXELIZE done', len(rec), 'frames, palette', len(P.col))

if __name__ == '__main__': main()
