"""FRAME EVIDENCE. frames.py WORK OUT_DIR   Reads the three delivered videos and their data. Writes, for each rate, a table of every frame and labelled contact sheets.
Red border = a frame inside a range where check2 or the original gates found a fault."""
import csv, json, math, subprocess, sys, cv2, numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
W, O = Path(sys.argv[1]), Path(sys.argv[2]); M = json.load(open(W / 'movement.json')); C = json.load(open(W / 'camera.json')); F = M['frames']; E = M['events']
FACE = dict(H=[(0, 0), (2.25, 1), (4.0, 2), (8.5, 0), (9.0, 3)], P=[(0, 0), (2.0834, 1), (5.0, 2), (7.9167, 1), (8.5, 0), (9.0, 3)])
pick = lambda s, t: [i for a, i in s if t + 1e-6 >= round(a * 12) / 12][-1]
BAD = [(1.333, 1.667, 'no step under P'), (2.05, 2.62, 'feet slide'), (2.79, 2.84, 'P turns in 1 frame'), (4.2, 4.46, 'H stops too fast'), (4.6, 5.6, 'forearms +29%'), (5.90, 5.96, 'hand swap'), (7.0, 8.6, 'forearms +29%'), (8.1, 8.4, 'hair, elbow snap'), (9.3, 9.6, 'pat misses')]
def one(r):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(W / f'The Last Step - {r} fps.mp4'), '-vf', 'scale=256:144:flags=area', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout; V = np.frombuffer(raw, np.uint8).reshape(-1, 144, 256, 3); rows = []; cells = []; prev = None; g = V.astype(np.int16).mean(3)
    for n in range(len(V)):
        i = n * 240 // r; f = F[i]; c = C['cam'][i]; t = f['t']; sh = c['shot']; art = {'N': 'hero-front', 'E': 'grip-two' if t >= E['grab'] else 'grip-open + free-arm'}.get(sh, 'hero-parts, hero-faces, pony-parts, pony-faces')
        h, p = pick(FACE['H'], t), pick(FACE['P'], t); q = math.dist(c['o'], c['x']); ex = [c['x'][k] - c['o'][k] for k in (0, 1)]; ne = sh in 'NE'; d = [480 - c['o'][0], 270 - c['o'][1]]; cx = (d[0] * ex[0] + d[1] * ex[1]) / q ** 2; cy = (d[0] * ex[1] - d[1] * ex[0]) / q ** 2; why = next((w for a, b, w in BAD if a <= t <= b), '')
        rows.append(dict(frame=n, time=f'{t:.4f}', source_sample=i, samples_skipped=240 // r, shot=sh, source_art=art, H_face=h if not ne else '', P_face=p if not ne else '', face_drawing_new=int(prev != (sh, h, p, art)), picture_change=round(float(np.abs(g[n] - g[n - 1]).mean()), 2) if n else '', camera_x='' if ne else round(cx, 3), camera_y='' if ne else round(cy, 3), view_width_m='' if ne else round(960 / q, 3), roll_deg='' if ne else round(math.degrees(math.atan2(ex[1], ex[0])), 2),
             **{f'{w}_{j}_{a}': round(f[w][j][k], 4) for w in 'HP' for j in ('hip', 'handL', 'handR', 'wrR', 'ankL', 'ankR') for k, a in enumerate('xy')}, **{f'{w}_plant_{s}': int(f[w]['on' + s]) for w in 'HP' for s in 'LR'}, first_grip=round(f['grip']['hold'], 3), second_grip=round(f['grip']['second'], 3), back_to_front='P, H, P second hand' if not ne else 'one picture', finding=why)); prev = (sh, h, p, art)
        m = np.full((176, 260, 3), 255, np.uint8); m[2:146, 2:258] = V[n]
        if why: cv2.rectangle(m, (0, 0), (259, 147), (0, 0, 230), 2)
        cv2.putText(m, f'{n}  {t:.3f}s  sample {i}  {sh}', (3, 158), 0, .36, (0, 0, 0), 1, 16); cv2.putText(m, why or f'faces H{h} P{p}' * (not ne) or art, (3, 171), 0, .34, (0, 0, 200) if why else (110, 110, 110), 1, 16); cells.append(m)
    with open(O / f'data/frames-{r}fps.csv', 'w', newline='') as z: w = csv.DictWriter(z, rows[0].keys()); w.writeheader(); w.writerows(rows)
    P = 120; 
    for k in range(0, len(cells), P):
        B = cells[k:k + P]; B += [np.full_like(B[0], 255)] * (-len(B) % 10); cv2.imwrite(str(O / f'sheets/{r}fps-{k // P + 1}.jpg'), np.vstack([np.hstack(B[a:a + 10]) for a in range(0, len(B), 10)]), [1, 88])
    return r, len(V), sum(x['face_drawing_new'] for x in rows), sum(isinstance(x['picture_change'], float) and x['picture_change'] == 0 for x in rows)
with ThreadPoolExecutor(3) as P:
    for x in P.map(one, (24, 48, 60)): print('fps, frames, exposures of a new face or key drawing, unchanged pictures:', x)
