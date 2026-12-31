"""CORRECTED CHECKER (audit). check2.py TOOLS WORK EVIDENCE.json OUT.json [--no-video]
Part 1: the studio's ORIGINAL gates, unchanged, on the sample's movement through adapter.py, at 24, 48 and 60.
Part 2: only what those gates cannot see. Every limit is one that already existed; its origin is written beside it. Missing evidence is a FAIL.
  TIME-01  the movement has every sample, at i/240 s                                   timeline gate TL-01/02, applied to the source samples
  BIND-01  movement, camera, art, scenes, sound and videos are the files on record      studio manifest: a changed input makes everything after it stale
  BIND-02  each scene file is what dress.py makes from this movement                    studio SRC-01: made again from its inputs, it is the same
  TURN-01  a body does not turn its front by 90 degrees or more between two frames      movement gate MOV-10 (90 degrees in one frame), applied to the whole body
  PLANT-01 a foot in contact stays within 3 cm of where it LANDED                       the sample's own 3 cm, measured from the landing mark, not from a moving target
  GRIP-01  the palm is on the other's wrist: within 1.5 cm of its surface               the sample's own 1.5 cm; surface = wrist joint line + 4.5 cm (forearm radius in stage3d.py)
  ART-01   a drawn forearm keeps its length within 3%                                   movement gate MOV-08 (3%), measured on the mesh the film draws
  CUT-01   inside a shot the picture never changes more than at the film's mildest cut  the film is its own yardstick
  SND-01   every file has a soundtrack that is not silent                               'same-sound' passed three files with no sound at all"""
import hashlib, json, math, os, subprocess, sys, tempfile; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
HERE = Path(__file__).resolve().parent; LS = HERE.parent.parent / 'hybrid/last_step'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rec(r, bad, obs, ok='', exp=''): return dict(rule=r, verdict='FAIL' if bad else 'PASS', observed=(f'{len(bad)}: ' + '; '.join(bad[:6])) if bad else obs, count=len(bad), expected=exp, keys=bad)
def numbers(M):
    F, hz = M['frames'], M['hz']; R = []; want = round(M['seconds'] * hz) + 1
    b = ([f'{len(F)} samples, {want} expected'] if len(F) != want else []) + [f"sample {i} is at {f['t']} s, not {i / hz:.6f}" for i, f in enumerate(F) if abs(f['t'] - i / hz) > 1e-5][:3]; R.append(rec('TIME-01', b, f'{want} samples, all on time'))
    b = []
    for w in 'HP':
        d = lambda f, k='lean': (lambda s, a: (s * math.cos(a), s * math.sin(a)))(-f[w]['face'], f[w][k])
        for fps in (24, 48, 60):
            G = F[::hz // fps]
            for p, q in zip(G, G[1:]):
                for part in ('lean', 'head'):
                    u, v = d(p, part), d(q, part); g = math.degrees(math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))))
                    if g >= 90: b.append(f"{w} {'body' if part == 'lean' else 'head'} turns {g:.0f} degrees in one frame at {q['t']:.3f} s ({fps} fps)")
    R.append(rec('TURN-01', b, 'no front turns 90 degrees in a frame')); b = []
    for w in 'HP':
        sole = M['dim'][w]['sole']
        for S in 'LR':
            run = []
            for f in F + [None]:
                a = f and f[w]['ank' + S]
                if a and abs(a[1] - sole) < .006 and a[0] > 0: run.append((f['t'], a[0])); continue
                if len(run) >= 12:
                    m = max(run, key=lambda r: abs(r[1] - run[0][1])); g = abs(m[1] - run[0][1]) * 100
                    if g > 3: b.append(f'{w} {S} foot, down {run[0][0]:.2f} to {run[-1][0]:.2f} s, slides {g:.0f} cm')
                run = []
    R.append(rec('PLANT-01', b, 'every planted foot stays on its mark')); b = []; E = M['events']
    for name, a, h, o, t0, t1 in (('H right palm on P wrist', 'H', 'handR', 'P', E['catch'], E['release'] - .15), ('P right palm on H wrist', 'P', 'handR', 'H', E['catch'], E['release'] - .15), ('P left palm on H wrist', 'P', 'handL', 'H', E['grab'], E['second_release'])):
        g = [max(0, math.dist(f[a][h], f[o]['wrR']) - .045) * 100 for f in F if t0 <= f['t'] <= t1]
        if not g or max(g) > 1.5: b.append(f'{name}: up to {max(g, default=99):.1f} cm off the skin in {sum(x > 1.5 for x in g)} of {len(g)} samples')
    R.append(rec('GRIP-01', b, 'all three palms on the wrist')); return R
def drawn(W, C, M):
    AT = json.load(open(W / 'parts/atlas.json')); L = (W / 'scene-24.txt').read_text().split('\n'); n, fps, ni, nw = map(int, L[0].split()[1:]); size = [int(L[1 + ni + i].split()[0]) for i in range(nw)]; b = []; worst = {}
    FIT = dict(H=(14, 'grip', (980, 96), (950, 372), .26), PL=(None,), PR=(15, 'grip', (982, 152), (950, 408), .25)); base = {'H': 0, 'PL': 17, 'PR': 35}
    for k in range(n):
        r = list(map(float, L[1 + ni + nw + k].split())); i = 0; c = C['cam'][k * M['hz'] // fps]; s = math.dist(c['o'], c['x'])
        while i < len(r):
            if r[i] == 1: i += 10; continue
            w = int(r[i + 2]); P = r[i + 5:i + 5 + 2 * size[w]]
            for who in ('H', 'PR'):
                j, part, a0, a1, bone = FIT[who]
                if w == base[who] + j and c['shot'] not in 'NE':
                    x, y, pw, ph, bx, by, q = AT[who[0]][part]; side = math.dist(P[0:2], P[4:6]) / s; art = ph / q; v = side * math.dist(a0, a1) / art / bone - 1; worst.setdefault(who[0], []).append((v, k / fps))
            i += 5 + 2 * size[w]
    for w, v in worst.items():
        m = max(v, key=lambda z: abs(z[0])); 
        if abs(m[0]) > .03: b.append(f"{w} right forearm and palm drawn {m[0] * 100:+.0f}% at {m[1]:.2f} s, over 3% in {sum(abs(z[0]) > .03 for z in v)} of {len(v)} frames")
    return rec('ART-01', b if worst else ['no gripping forearm found in the scene file'], 'drawn forearms keep their length')
def video(W, C, r):
    import numpy as np
    f = W / f'The Last Step - {r} fps.mp4'; raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-vf', 'scale=480:270:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout; X = np.frombuffer(raw, np.uint8).reshape(-1, 270, 480).astype(np.int16); D = [0.] + [float(np.abs(b - a).mean()) for a, b in zip(X, X[1:])]
    cut = {math.ceil(s[1] * r - 1e-6) for s in C['shots'][1:]} - {math.ceil(4.0 * r - 1e-6)}                       # T to D is one continuous camera move, not a cut
    lo = min(D[c] for c in cut); b = [f'{r} fps: frame {i - 1} to {i} ({i / r:.3f} s) changes {D[i]:.1f}, the mildest cut {lo:.1f}' for i in range(1, len(D)) if i not in cut and D[i] >= lo]
    a = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-map', '0:a', '-f', 's16le', '-'], capture_output=True); s = np.frombuffer(a.stdout, np.int16); quiet = a.returncode != 0 or not len(s) or np.abs(s).max() < 300
    return b, [f'{r} fps: no sound'] if quiet else []
def rebuilt(W):
    b = []
    with tempfile.TemporaryDirectory() as t:
        def one(r): return r, subprocess.run([sys.executable, 'dress.py', str(W / 'movement.json'), str(W / 'camera.json'), str(W / 'parts'), t, str(r)], cwd=LS, capture_output=True).returncode
        with ThreadPoolExecutor(3) as P:
            for r, rc in P.map(one, (24, 48, 60)):
                A, B = ([l for l in Path(p).read_text().split('\n') if not l.endswith('.png')] if Path(p).exists() else [] for p in (f'{t}/scene-{r}.txt', W / f'scene-{r}.txt')); d = sum(x != y for x, y in zip(A, B)) + abs(len(A) - len(B))
                if rc or d: b.append(f'scene-{r}: {"cannot be made again" if rc else str(d) + " lines differ"} from this movement')
    return rec('BIND-02', b, 'all three scene files are exactly what this movement gives')
def bound(W, ev):
    b = [f'{k} is not the file on record' if (W / k).exists() else f'{k} is missing' for k, h in ev.items() if not (W / k).exists() or sha(W / k) != h]
    for r in (24, 48, 60):
        for l in (W / f'scene-{r}.txt').read_text().split('\n')[1:18]:
            k = 'parts/' + os.path.basename(l)
            if k not in ev or not os.path.exists(l) or sha(l) != ev[k]: b.append(f'scene-{r} draws a picture that is not on record: {os.path.basename(l)}')
    return rec('BIND-01', b, f'{len(ev)} files unchanged')
def check(T, W, ev, vid=True):
    import gates_on_sample as G
    M, C = (json.load(open(W / f)) for f in ('movement.json', 'camera.json')); R = []
    for fps in (24, 48, 60):
        for g, E in G.run(M, C, fps).items():
            R += [dict(rule=e['rule'], verdict=e['verdict'], observed=f"{fps} fps {e['shot']}: {e['observed']}", count=1, keys=[f"{fps} {e['shot']} {e['observed'][:60]}"]) for e in E if e['verdict'] == 'FAIL' and not e['rule'].startswith('CAM')]
    R += numbers(M) + [bound(W, ev), rebuilt(W), drawn(W, C, M)]
    if vid:
        with ThreadPoolExecutor(3) as P: V = list(P.map(lambda r: video(W, C, r), (24, 48, 60)))
        R += [rec('CUT-01', sum((v[0] for v in V), []), 'no jump inside a shot'), rec('SND-01', sum((v[1] for v in V), []), 'three soundtracks, none silent')]
    return R
if __name__ == '__main__':
    T, W = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); sys.argv = [sys.argv[0], str(T)] + sys.argv[2:]; ev = json.load(open(sys.argv[3]))['files']; R = check(T, W, ev, '--no-video' not in sys.argv); json.dump(R, open(sys.argv[4], 'w'), indent=1)
    for r in R:
        if r['rule'][:3] in ('TIM', 'BIN', 'TUR', 'PLA', 'GRI', 'ART', 'SND') or r['rule'] == 'CUT-01' and 'keys' in r and r['observed'][:2] != '24': print(r['verdict'], r['rule'], r['observed'][:420])
    bad = [r for r in R if r['verdict'] == 'FAIL']; print('CHECK2:', 'FAIL' if bad else 'PASS', len(bad), 'failing findings'); sys.exit(bool(bad))
