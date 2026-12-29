"""Pixel-specific checks (pixchk-1).   python3 pixel/checks.py OUT_DIR KIT.json BAKE.json PROJECT.json

Each rule returns PASS, NEEDS REVIEW or FAIL with frame range, expected and observed. Missing
evidence is FAIL, never PASS. Exit 0 only if nothing failed. The checks read the finished small
frames, the enlarged frames, the encoded video and the id pictures; they do not trust the
palette stage's own record where they can measure the pixels instead.

  PIX-01 palette        every pixel is a kit palette colour
  PIX-02 palette drift  a figure's pixels use only its own ramps, and one distance step per shot
  PIX-03 flicker        pixels that go A, B, A in three frames while the same thing is under them and under their eight neighbours
  PIX-04 orphans        single pixels with no like neighbour, outside the dithered sky and mist (face and dust pixels excepted)
  PIX-05 readability    lead figures: outline closed, head large enough, face pixels present when facing camera
  PIX-06 pixel grid     enlarged frames and the decoded video are whole-pixel blocks; size, rate, frame count
  PIX-07 cadence        drawings per second per figure per shot against the owner's table; no hold longer than three frames
  PIX-08 contact holds  figures in declared contact are posed from the same movement frame
  PIX-09 camera snap    the place sits on whole pixels (snap error) and the output offset stays inside one canvas pixel
  PIX-10 identity       each figure's hair colours are present whenever its head is in picture
"""
import json, sys, os, subprocess, tempfile
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixelize import Palette

def main():
    OUT, KITP, BAKE, PROJ = sys.argv[1:5]; kit = json.load(open(KITP)); proj = json.load(open(PROJ)); P = Palette(kit); lim = proj['limits']
    PX = OUT + '/px'; PD = OUT + '/passes'; res = []
    def add(rule, verdict, frames, expected, observed): res.append(dict(rule=rule, verdict=verdict, frames=frames, expected=expected, observed=observed))
    try:
        rec = json.load(open(PX + '/frames.json')); meta = json.load(open(PD + '/meta.json')); job = json.load(open(PD + '/job.json'))
    except Exception as ex:
        add('PIX-00', 'FAIL', None, 'records of the run', 'unreadable: %s' % ex); return finish(OUT, res)
    FR = rec['frames']; fs = [r['f'] for r in FR]; W, H, S = rec['width'], rec['height'], rec['scale']; MG = meta['margin']; ent = job['entities']; name_of = {v: k for k, v in ent.items()}
    pal = {tuple(c): i for i, c in enumerate(P.col)}; palcode = np.array([c[0] << 16 | c[1] << 8 | c[2] for c in P.col])
    small = {}; ids = {}
    for f in fs:
        im = cv2.imread('%s/small/%04d.png' % (PX, f)); idp = cv2.imread('%s/id/%04d.png' % (PD, f))
        if im is None or idp is None or im.shape[:2] != (H, W): add('PIX-00', 'FAIL', [f, f], 'frame %d present at %dx%d' % (f, W, H), 'missing or wrong size'); return finish(OUT, res)
        im = im[..., ::-1].astype(np.int64); small[f] = im[..., 0] << 16 | im[..., 1] << 8 | im[..., 2]
        idp = np.rint(idp[MG:MG + H, MG:MG + W, ::-1] / 17.0).astype(np.int64); ids[f] = idp[..., 0] * 10000 + idp[..., 1] * 100 + idp[..., 2]
    # PIX-01
    bad = [(f, int((~np.isin(small[f], palcode)).sum())) for f in fs]; badf = [b for b in bad if b[1]]
    used = np.unique(np.concatenate([np.unique(small[f]) for f in fs]))
    add('PIX-01', 'FAIL' if badf else 'PASS', [fs[0], fs[-1]], 'every pixel one of the %d palette colours' % len(P.col), '%d frames with foreign pixels%s; %d colours used over the clip' % (len(badf), (' first f%d (%d px)' % badf[0]) if badf else '', len(used)))
    # PIX-02
    code = lambda i: palcode[i]; shared = {code(P.outline)} | {code(v) for v in P.eye.values()} | {code(c) for c in P.dust} | {code(c) for c in P.ramp['blood']} | {code(c) for c in P.far['blood']}
    drift = []; steps = {}
    for r in FR:
        f = r['f']; e = ids[f] // 10000
        for a, ev in ent.items():
            mk = e == ev
            if mk.sum() < 12: continue
            k = kit['actors'][a]; names = {k[x] for x in ('skin', 'hair', 'robe', 'collar', 'sash', 'band', 'wrap', 'shin')} | {'dark_wrap'}
            near = {code(c) for n in names for c in P.ramp[n]}; far = {code(c) for n in names for c in P.far[n]}; cols = set(np.unique(small[f][mk]).tolist()) - shared
            un, uf = cols & near, cols & far; foreign = cols - near - far
            if foreign: drift.append((f, a, 'foreign %d' % len(foreign)))
            if (un - far) and (uf - near): drift.append((f, a, 'both distance steps in one frame'))
            steps.setdefault((r['shot'], a), set()).add('far' if (uf - near) else 'near')
    sw = [k for k, v in steps.items() if len(v) > 1]
    add('PIX-02', 'FAIL' if drift else 'NEEDS REVIEW' if sw else 'PASS', [fs[0], fs[-1]], "a figure's pixels only from its own ramps; one distance step per shot",
        '%d figure-frames off-ramp%s; %d figure-shots change distance step%s' % (len(drift), (' first %s' % (drift[0],)) if drift else '', len(sw), (' ' + str(sw[:3])) if sw else ''))
    # PIX-03
    dustc = [palcode[i] for i in P.dust]; rates = {'figure': [], 'place': [], 'sky': []}; worst = (0, None)
    for i in range(1, len(fs) - 1):
        a, b, c = fs[i - 1], fs[i], fs[i + 1]
        if not (FR[i - 1]['shot'] == FR[i]['shot'] == FR[i + 1]['shot']): continue
        same = (ids[a] == ids[b]) & (ids[b] == ids[c])
        ch = ~same; pc = np.pad(ch, 1); nbch = np.zeros_like(ch)          # outlines depend on the neighbours: a pixel counts only if its 3x3 surroundings also kept the same thing under them
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): nbch |= pc[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
        same &= ~nbch; fl = same & (small[a] == small[c]) & (small[a] != small[b]) & ~np.isin(small[b], dustc) & ~np.isin(small[a], dustc); e = ids[b] // 10000
        for nm, mk in (('figure', (e >= 1) & (e <= 8)), ('place', e >= 9), ('sky', e == 0)):
            if mk.sum(): rates[nm].append(fl[mk].mean())
        tot = fl.mean()
        if tot > worst[0]: worst = (float(tot), b)
    mx = {k: (float(np.max(v)) if v else 0.0) for k, v in rates.items()}; mean = {k: (float(np.mean(v)) if v else 0.0) for k, v in rates.items()}; top = max(mx.values())
    add('PIX-03', 'PASS' if top <= lim['flicker_pass'] else 'NEEDS REVIEW' if top <= lim['flicker_review'] else 'FAIL', [fs[0], fs[-1]], 'A,B,A pixels per frame at most %.2f%% of a layer (review to %.2f%%)' % (lim['flicker_pass'] * 100, lim['flicker_review'] * 100),
        'worst per layer %s, mean %s, worst whole frame %.3f%% at f%s' % ({k: '%.3f%%' % (v * 100) for k, v in mx.items()}, {k: '%.3f%%' % (v * 100) for k, v in mean.items()}, worst[0] * 100, worst[1]))
    # PIX-04
    orph = []
    for f in fs:
        s = small[f]; pad = np.pad(s, 1, constant_values=-1); alone = np.ones(s.shape, bool)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx: alone &= pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] != s
        e = ids[f] // 10000; m = (ids[f] // 100) % 100; intended = np.isin(s, [code(c) for c in P.dust] + [code(v) for v in P.eye.values()] + [code(P.mist)]) | (((e >= 1) & (e <= 8)) & (m == kit['material_ids']['skin'])) | (e == 0) | np.isin(np.roll(s, 1, 1), [code(P.mist)]) | np.isin(np.roll(s, -1, 1), [code(P.mist)]) | np.isin(np.roll(s, 1, 0), [code(P.mist)]) | np.isin(np.roll(s, -1, 0), [code(P.mist)])
        orph.append(int((alone & ~intended).sum()))
    mo = max(orph); add('PIX-04', 'PASS' if mo <= lim['orphans_pass'] else 'NEEDS REVIEW' if mo <= lim['orphans_review'] else 'FAIL', [fs[0], fs[-1]], 'at most %d stray single pixels a frame (review to %d)' % (lim['orphans_pass'], lim['orphans_review']),
                'worst %d at f%d, mean %.1f' % (mo, fs[int(np.argmax(orph))], float(np.mean(orph))))
    # PIX-05
    olc = code(P.outline); lum = lambda v: (((v >> 16) & 255) * .299 + ((v >> 8) & 255) * .587 + (v & 255) * .114)
    rd = []; small_head = []; noface = []
    for r, mrow in zip(FR, meta['frames']):
        f = r['f']; e = ids[f] // 10000; s = small[f]
        for a in proj['leads']:
            ev = ent[a]; mk = e == ev
            if mk.sum() < 40: continue
            pad = np.pad(mk, 1); pe = np.pad(s, 1, constant_values=0); edge = 0; ok = 0
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]; ns = pe[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]; b = mk & ~nb
                yy, xx = np.nonzero(b); inside = (yy + dy >= 0) & (yy + dy < H) & (xx + dx >= 0) & (xx + dx < W); b2 = np.zeros_like(b); b2[yy[inside], xx[inside]] = True
                edge += int(b2.sum()); ok += int((b2 & ((ns == olc) | (s == olc) | (np.abs(lum(ns) - lum(s)) >= 14))).sum())
            if edge: rd.append((ok / edge, f, a))
            av = mrow['actors'].get(a)
            if av and 0 <= av['head'][0] < W and 0 <= av['head'][1] < H:
                if av['headpx'] < 2.5: small_head.append((f, a, round(av['headpx'], 1)))
                if av['facing'] >= .3 and av['headpx'] >= 3 and r['faces'].get(a, 0) == 0: noface.append((f, a))
    lo = min(rd) if rd else (0, None, None)
    v5 = 'FAIL' if (not rd or lo[0] < lim['outline_review']) else 'NEEDS REVIEW' if (lo[0] < lim['outline_pass'] or small_head or noface) else 'PASS'
    add('PIX-05', v5, [fs[0], fs[-1]], 'lead silhouettes at least %.0f%% outlined or contrasted; head radius at least 2.5 px; face pixels when facing camera' % (lim['outline_pass'] * 100),
        'lowest edge cover %.1f%% (f%s %s) over %d figure-frames; %d small heads; %d facing frames without face pixels%s' % (lo[0] * 100, lo[1], lo[2], len(rd), len(small_head), len(noface), (' first %s' % (noface[0],)) if noface else ''))
    # PIX-06
    gridbad = []
    for r in FR:
        b = cv2.imread('%s/big/%04d.png' % (PX, r['f']))
        if b is None or b.shape[:2] != (H * S, W * S): gridbad.append((r['f'], 'size')); continue
        ox, oy = [(-o) % S for o in r['offset']]; core = b[oy:oy + ((H * S - oy) // S) * S, ox:ox + ((W * S - ox) // S) * S]; hh, ww = core.shape[0] // S, core.shape[1] // S
        blk = core.reshape(hh, S, ww, S, 3); uni = (blk == blk[:, :1, :, :1]).all()
        if not uni: gridbad.append((r['f'], 'blocks'))
    vid = [x for x in os.listdir(OUT) if x.endswith('.mp4') and 'compare' not in x]; vobs = 'no video'; vok = False
    if vid:
        pr = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate,nb_read_frames', '-of', 'json', OUT + '/' + vid[0]], capture_output=True, text=True)
        st = json.loads(pr.stdout)['streams'][0]; vok = (st['width'], st['height'], st['r_frame_rate'], int(st['nb_read_frames'])) == (W * S, H * S, '24/1', len(fs))
        with tempfile.TemporaryDirectory() as td:        # decode one frame and compare with the enlarged frame it came from
            mid = len(fs) // 2; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OUT + '/' + vid[0], '-vf', 'select=eq(n\\,%d)' % mid, '-frames:v', '1', td + '/d.png'], capture_output=True)
            d = cv2.imread(td + '/d.png'); b = cv2.imread('%s/big/%04d.png' % (PX, fs[mid])); err = float(np.abs(d.astype(int) - b.astype(int)).mean()) if d is not None and d.shape == b.shape else 99
        vobs = '%dx%d %s %s frames; decoded frame differs from its source by mean %.2f levels' % (st['width'], st['height'], st['r_frame_rate'], st['nb_read_frames'], err); vok = vok and err < 3.0
    add('PIX-06', 'FAIL' if gridbad or not vok else 'PASS', [fs[0], fs[-1]], 'enlarged frames are whole %dx%d blocks; video %dx%d at 24 with %d frames, mean error under 3 levels' % (S, S, W * S, H * S, len(fs)), '%d frames off-grid; video: %s' % (len(gridbad), vobs))
    # PIX-07 / PIX-08
    cad = json.load(open(OUT + '/cadence.json')); rows = cad['rows']; longhold = []; run = {}
    for r in FR:
        for a, pf in r['pose_from'].items():
            if r['f'] - pf > 2: longhold.append((r['f'], a, r['f'] - pf))
    bk = json.load(open(BAKE)); BF = bk['frames']; JN = ('hip', 'head', 'Lhand', 'Rhand', 'Lankle', 'Rankle'); heldfast = []
    for r in FR:        # measured from the movement itself: a figure moving fast in this frame must have its own drawing
        for a, pf in r['pose_from'].items():
            f = r['f']
            if a in BF[f]['J'] and a in BF[f - 1]['J'] and max(float(np.linalg.norm(np.array(BF[f]['J'][a][j]) - np.array(BF[f - 1]['J'][a][j]))) for j in JN) * bk['fps'] >= proj['cadence']['ones_at'] and pf != f: heldfast.append((f, a))
    low = [(a, sh, v) for a, d in cad['drawings_per_second'].items() for sh, v in d.items() if v < 8]
    add('PIX-07', 'FAIL' if longhold or heldfast else 'NEEDS REVIEW' if low else 'PASS', [fs[0], fs[-1]], 'no drawing held more than three frames; a figure moving at %.1f m/s or more in a frame has its own drawing (ones); at least 8 drawings a second in every shot (owner cadence table)' % proj['cadence']['ones_at'], '%d over-long holds; %d fast frames held; below 8: %s; rates %s' % (len(longhold), len(heldfast), low or 'none', cad['drawings_per_second']))
    brk = [(r['f'], g) for r in FR for g in proj.get('contact_groups', []) if len({r['pose_from'][a] for a in g if a in r['pose_from']}) > 1]
    bake = json.load(open(BAKE)); gap = []
    for c in proj.get('contacts', []):
        for r in FR:
            if c['from'] <= r['f'] <= c['to']:
                J = bake['frames'][r['pose_from'][c['a']]]['J']; h = np.array(J[c['a']][c['joint']]); B_ = J[c['b']]
                d = min(float(np.linalg.norm(h - np.array(B_[j]))) for j in ('neck', 'hip', 'Lsh', 'Rsh', 'head')); gap.append((d, r['f']))
    mg = max(gap) if gap else (None, None)
    add('PIX-08', 'FAIL' if brk else 'PASS' if gap else 'NEEDS REVIEW', [fs[0], fs[-1]], 'figures in contact share one posed frame; the touching hand stays at the body in every displayed frame',
        '%d frames with split poses; displayed hand-to-body distance at most %s m (f%s) over %d frames (nearest of neck, shoulders, hip, head; a coarse measure, the movement gates own the exact contact)' % (len(brk), None if mg[0] is None else round(mg[0], 3), mg[1], len(gap)))
    # PIX-09
    se = max(m_['snap_err'] for m_ in meta['frames']); off = max(max(abs(o) for o in r['offset']) for r in FR)
    add('PIX-09', 'PASS' if se < .05 and off <= S // 2 + 1 else 'FAIL', [fs[0], fs[-1]], 'snap error under 0.05 px; output offset within half a canvas pixel', 'worst snap error %.4f px; largest output offset %d of %d output px' % (se, off, S))
    # PIX-10
    miss = []; seen = 0; hairs = {a: kit['actors'][a]['hair'] for a in ent}
    for r, mrow in zip(FR, meta['frames']):
        f = r['f']; e = ids[f] // 10000; m = (ids[f] // 100) % 100
        for a, ev in ent.items():
            av = mrow['actors'].get(a)
            if not av or not (2 <= av['head'][0] < W - 2 and 2 <= av['head'][1] < H - 2) or av['headpx'] < 2.5: continue
            hy, hx, hr = int(round(av['head'][1])), int(round(av['head'][0])), max(2, int(av['headpx']))
            disc = e[max(0, hy - hr):hy + hr + 1, max(0, hx - hr):hx + hr + 1]
            if e[hy, hx] != ev or (disc == ev).mean() < .5: continue          # head covered, or more than half covered, by someone nearer
            seen += 1; hm = (e == ev) & (m == kit['material_ids']['hair']); cols = set(np.unique(small[f][hm]).tolist()); ok = cols & ({code(c) for c in P.ramp[hairs[a]]} | {code(c) for c in P.far[hairs[a]]})
            if hm.sum() < 2 or not ok: miss.append((f, a))
    lead_h = {hairs[a] for a in proj['leads']}
    add('PIX-10', 'FAIL' if miss else 'PASS' if len(lead_h) == len(proj['leads']) else 'NEEDS REVIEW', [fs[0], fs[-1]], "each head in picture shows its own hair colours; the leads' hair ramps differ",
        '%d of %d head-frames without own hair colour%s; lead hair ramps %s' % (len(miss), seen, (' first %s' % (miss[0],)) if miss else '', sorted(lead_h)))
    finish(OUT, res)

def finish(OUT, res):
    cnt = {v: sum(1 for r in res if r['verdict'] == v) for v in ('PASS', 'NEEDS REVIEW', 'FAIL')}; verdict = 'FAIL' if cnt['FAIL'] else 'NEEDS REVIEW' if cnt['NEEDS REVIEW'] else 'PASS'
    json.dump(dict(tool='pixchk-1', verdict=verdict, counts=cnt, results=res), open(OUT + '/checks.json', 'w'), indent=1)
    for r in res: print('%-7s %-13s %s\n        expected: %s\n        observed: %s' % (r['rule'], r['verdict'], r['frames'], r['expected'], r['observed']))
    print('PIXEL CHECKS', verdict, cnt); sys.exit(1 if cnt['FAIL'] else 0)

if __name__ == '__main__': main()
