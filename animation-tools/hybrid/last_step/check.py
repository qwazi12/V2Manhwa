"""CHECKS. check.py WORK FPS...  Compares measured values with limits. Missing evidence is a failure. Exits non-zero on any FAIL."""
import json, math, subprocess, sys, hashlib
from move import DIM, feet, FEET
W = sys.argv[1]; R = [int(x) for x in sys.argv[2:]]; M = json.load(open(W + '/movement.json')); F, HZ, E = M['frames'], M['hz'], M['events']; out = []
def add(i, ok, say): out.append(dict(id=i, verdict='PASS' if ok else 'FAIL', evidence=say)); print(i, out[-1]['verdict'], say)
g = [f['grip']['gap'] * 100 for f in F if E['catch'] <= f['t'] <= E['release'] - .15]; add('grip-wrist', len(g) > 500 and max(g) < 1.5, f'{len(g)} moments, widest gap {max(g):.2f} cm, limit 1.5')
g = [f['grip']['gap2'] * 100 for f in F if E['grab'] <= f['t'] <= E['second_release']]; add('grip-free-hand', len(g) > 300 and max(g) < 1.5, f'{len(g)} moments, widest gap {max(g):.2f} cm, limit 1.5')
bad, n, low = (0, ''), 0, 9
for f in F:
    for w in 'HP':
        for S in 'LR':
            x, y, p, on = feet(f['t'], FEET[w][S]); a = f[w]['ank' + S]
            if a[0] > .15: low = min(low, a[1] - DIM[w]['sole'])
            if on and y > -.05: n += 1; bad = max(bad, (math.hypot(a[0] - x, a[1] - y - DIM[w]['sole']) * 100, f"{w}{S} at {f['t']:.2f}s"))
add('feet-planted', n > 1000 and bad[0] < 3, f'{n} planted moments, worst drift from the plant {bad[0]:.2f} cm ({bad[1]}), limit 3; the two intended skids are part of the plan'); add('floor', low > -.03, f'deepest sole below the deck {max(0, -low) * 100:.1f} cm, limit 3')
worst = 0
for f in F:
    for w in 'HP':
        d, J = DIM[w], f[w]
        for S in 'LR':
            for a, b, L in (('hip', 'knee' + S, d['th']), ('knee' + S, 'ank' + S, d['sh']), ('sh', 'elb' + S, d['up']), ('elb' + S, 'hand' + S, d['fo'] + d['palm'])): worst = max(worst, abs(math.dist(J[a], J[b]) - L) * 100)
add('limb-lengths', worst < .5, f'largest change in any arm or leg bone {worst:.3f} cm, limit 0.5')
cut = lambda t: any(abs(t - c) < .02 for c in (2.0, 2.62, 3.08, 3.5, 4.0, 5.6, 7.0, 8.6)); v = max((math.dist(a[w][j], b[w][j]) * HZ, f"{w} {j} {b['t']:.2f}s") for a, b in zip(F, F[1:]) for w in 'HP' for j in ('hip', 'handL', 'handR', 'ankL', 'ankR')); add('no-teleport', v[0] < 18, f'fastest hand, foot or hip {v[0]:.1f} m/s ({v[1]}), limit 18')
S = {r: open(f'{W}/scene-{r}.txt').read().split('\n')[-r * 10:] for r in R}; same = all(S[a][k * a // 12] == S[b][k * b // 12] for a in R for b in R for k in range(120)); add('same-scene', same and len(R) > 1, f'orders for all 120 moments the versions share are identical: {same}')
aud = set()
for r in R:
    f = f'{W}/The Last Step - {r} fps.mp4'; p = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries', 'stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration', '-of', 'json', f], capture_output=True, text=True).stdout)['streams']; v = next(s for s in p if s['codec_type'] == 'video')
    h = [l.split(',')[-1].strip() for l in subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-map', '0:v', '-f', 'framemd5', '-'], capture_output=True, text=True).stdout.split('\n') if l and l[0] != '#']; dup = sum(a == b for a, b in zip(h, h[1:])); od = sum(a == b for a, b in zip(S[r], S[r][1:]))
    add(f'video-{r}', (v['width'], v['height'], v['r_frame_rate'], int(v['nb_read_frames']), dup, od) == (1920, 1080, f'{r}/1', r * 10, 0, 0) and len(h) == r * 10, f"{v['width']}x{v['height']}, {v['r_frame_rate']}, {v['nb_read_frames']} frames decoded, {dup} repeated pictures, {od} repeated orders")
    aud.add(hashlib.sha256(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-map', '0:a', '-f', 's16le', '-'], capture_output=True).stdout).hexdigest())
add('same-sound', len(aud) == 1, f'{len(aud)} distinct soundtrack(s) across {len(R)} files'); json.dump(out, open(W + '/checks.json', 'w'), indent=1); sys.exit(any(o['verdict'] == 'FAIL' for o in out))
