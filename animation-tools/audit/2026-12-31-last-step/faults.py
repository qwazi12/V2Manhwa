"""ONE FAULT AT A TIME. faults.py TOOLS WORK EVIDENCE.json SCRATCH OUT.json
Each case is a copy of the sample with one thing broken. The frozen check.py and check2.py both judge it. The frozen sample already fails check2, so a
fault counts as CAUGHT only when it adds a failure that the untouched copy does not have. The last cases repair one thing in the numbers instead: the rule
that failed must then pass, which shows it is not a rule that fails everything. No picture is made: existing files are copied, linked or stripped of sound."""
import copy, json, os, shutil, subprocess, sys; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
T, W, EV, X, OUT = (Path(p).resolve() for p in sys.argv[1:6]); HERE = Path(__file__).resolve().parent; LS = HERE.parent.parent / 'hybrid/last_step'; M0 = json.load(open(W / 'movement.json')); import math
sys.path[:0] = [str(HERE)]; import check2
VID = [f'The Last Step - {r} fps.mp4' for r in (24, 48, 60)]
def copyw(n):
    d = X / n
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    for f in ('camera.json', 'sound.wav', 'scene-24.txt', 'scene-48.txt', 'scene-60.txt', 'movement.json'): shutil.copy(W / f, d / f)
    for f in VID + ['parts', 'art', 'raw-24.mp4', 'raw-48.mp4', 'raw-60.mp4', 'draw.py', 'blender.log', 'checks.json', 'receipt.json']:
        if f != 'checks.json': os.symlink(W / f, d / f)
    shutil.copy(W / 'checks.json', d / 'checks.json'); return d
def mv(fn):
    def go(d): M = copy.deepcopy(M0); fn(M); json.dump(M, open(d / 'movement.json', 'w'))
    return go
at = lambda M, t: M['frames'][round(t * 240)]
def drop(M): del M['frames'][round(9.8 * 240)]
def head(M): at(M, 5.0)['H']['head'] += math.pi
def allhead(M):
    for f in M['frames']:
        if f['t'] >= 5: f['H']['head'] += math.pi
def wrist(M):
    for f in M['frames']:
        if 4.62 <= f['t'] <= 8.7: f['P']['wrR'][0] += .30
def face(M):
    for f in M['frames']:
        if f['t'] >= 6: f['H']['face'] = -1
def elbow(M):
    for f in M['frames'][1200:1212]: f['H']['elbL'][1] += .0; f['H']['kneeR'][0] += .004
def picture(d):
    for r in (24, 48, 60): p = d / f'scene-{r}.txt'; p.write_text(p.read_text().replace('/grip-two.png', '/sky.png', 1))
def silent(d):
    for v in VID: os.unlink(d / v); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(W / v), '-map', '0:v', '-c', 'copy', str(d / v)], check=True)
def slide(d):                                                   # the plan itself makes a standing foot travel 1.2 m: the code is copied, one number changed
    c = X / 'slide-code'; shutil.rmtree(c, ignore_errors=True); shutil.copytree(LS, c); p = c / 'move.py'; s = p.read_text(); assert s.count('(8.38, 11, .54, .54, 0, 0)') == 1; p.write_text(s.replace('(8.38, 11, .54, .54, 0, 0)', '(8.38, 11, .54, 1.74, 0, 0)')); subprocess.run([sys.executable, 'move.py', str(d / 'movement.json')], cwd=c, check=True); return c
def fix_plants(M):
    for w in 'HP':
        for S in 'LR':
            m = None
            for f in M['frames']:
                a = f[w]['ank' + S]
                if abs(a[1] - M['dim'][w]['sole']) < .006 and a[0] > 0: m = a[0] if m is None else m; a[0] = m
                else: m = None
def fix_turn(M):
    for f in M['frames']: f['P']['face'] = -1
def fix_grip(M):
    for f in M['frames']:
        if 4.6 <= f['t'] <= 8.9: a, b = f['H']['wrR'], f['P']['wrR']; f['H']['handR'], f['P']['handR'] = [b[0], b[1] + .04], [a[0], a[1] + .04]
CASES = [('one sample deleted at 9.8 s', mv(drop), 'TIME-01'), ('head turned 180 degrees for one sample at 5.0 s', mv(head), 'MOV-04'), ('head turned 180 degrees from 5.0 s to the end', mv(allhead), 'MOV-04'), ('gripped wrist moved 30 cm away from the hand', mv(wrist), 'GRIP-01'),
         ('rescuer faces the wrong way in one instant at 6 s', mv(face), 'TURN-01'), ('standing foot slides 1.2 m because the plan says so', slide, 'PLANT-01'), ('videos older than the movement (12 samples changed)', mv(elbow), 'BIND-02'), ('grip picture replaced by the sky in every scene file', picture, 'BIND-01'), ('all three videos have no sound', silent, 'SND-01')]
FIXES = [('planted feet held where they landed', fix_plants, 'PLANT-01'), ('no instant turn', fix_turn, 'TURN-01'), ('palms put on the wrists', fix_grip, 'GRIP-01')]
def key(R): return {(r['rule'], k) for r in R if r['verdict'] == 'FAIL' for k in r['keys']}
def old(d, code=LS): p = subprocess.run([sys.executable, 'check.py', str(d), '24', '48', '60'], cwd=code, capture_output=True, text=True); return p.returncode, p.stdout.count(' PASS '), [l.split()[0] for l in p.stdout.splitlines() if ' FAIL ' in l]
def one(c):
    i, (name, fn, want) = c; d = copyw(f'case-{i}'); code = fn(d); rc, n, f = old(d, code or LS); p = X / f'case-{i}.json'; subprocess.run([sys.executable, str(HERE / 'check2.py'), str(T), str(d), str(EV), str(p)] + ([] if want == 'SND-01' else ['--no-video']), capture_output=True, text=True); new = key(json.load(open(p))) - BASE; rules = sorted({r for r, _ in new})
    return dict(fault=name, frozen_checker=dict(exit=rc, passed=n, failed=f), corrected=dict(caught=want in rules, expected_rule=want, new_failures=rules, example=next((k for r, k in sorted(new) if r == want), ''))) 
if __name__ == '__main__':
    X.mkdir(parents=True, exist_ok=True); d = copyw('case-base'); rc, n, f = old(d); p = X / 'base.json'; subprocess.run([sys.executable, str(HERE / 'check2.py'), str(T), str(d), str(EV), str(p)], capture_output=True); BASE = key(json.load(open(p)))
    with ThreadPoolExecutor(3) as P: R = list(P.map(one, enumerate(CASES)))
    F = []
    for name, fn, want in FIXES: M = copy.deepcopy(M0); before = next(r for r in check2.numbers(M) if r['rule'] == want); fn(M); r = next(r for r in check2.numbers(M) if r['rule'] == want); F.append(dict(repair=name, rule=want, before=before['verdict'], after=r['verdict'], observed=r['observed'][:160]))
    json.dump(dict(untouched=dict(frozen_checker=dict(exit=rc, passed=n, failed=f), corrected_failures=len(BASE)), faults=R, repairs=F), open(OUT, 'w'), indent=1); print('untouched: frozen checker exit', rc, n, 'pass', f, '| corrected failures', len(BASE))
    for r in R: print('CAUGHT' if r['corrected']['caught'] else 'MISSED', '|', r['fault'], '| frozen checker:', 'exit', r['frozen_checker']['exit'], r['frozen_checker']['passed'], 'PASS', r['frozen_checker']['failed'], '|', r['corrected']['new_failures'], '|', r['corrected']['example'][:110])
    for r in F: print(r)
    sys.exit(not all(r['corrected']['caught'] for r in R) or any(r['after'] != 'PASS' for r in F))
