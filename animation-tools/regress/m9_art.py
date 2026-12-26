"""M9 EACH ACTOR IN THE DRAWINGS SUITE (finish/art_actors.py, rules art-2).
  python3 regress/m9_art.py [OUT.json]
Made-up scene: two people, a and b, drawn together on one cel (the contact pair case), twelve exposures on twos. a always acts. Each test
changes what is DRAWN of b, or what is CLAIMED of b, one thing at a time; the cels are painted by code and the observations are read off
what was painted, so a claim that does not match the paint can be told apart. Dot's eight controls of 26 Dec are tests P1 to N3.
Then the known fault of 26 Dec (the wounded man of shot W drawn hardly moving): rebuilt with made-up people, and on Dot's real measurements when
MANHWA_PRIVATE_FIXTURES names the private folder that holds them (they are not in the repository). A skip is not a pass.
Exit 0 only when every test passes."""
import os, sys, json, copy, math, shutil, tempfile, subprocess, hashlib
from pathlib import Path
import numpy as np, cv2
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'finish'), str(R / 'gates'), str(R / 'grey3d')]
import art_actors as AA, guides as GD, fixture_art as FA, planfile, timeline
OUT = []; T_ = Path(tempfile.mkdtemp(prefix='m9-'))
def report(i, name, ok, detail, scope='public'): OUT.append(dict(id=i, name=name, scope=scope, state='ok' if ok else 'FAIL', detail=detail)); print(('ok   ' if ok else 'FAIL ') + f'{i:9}{name}  |  {detail}', flush=True)
def skip(i, name, why): OUT.append(dict(id=i, name=name, scope='private', state='SKIP', detail=why)); print(f'SKIP {i:9}{name}  |  {why}', flush=True)
def v(F, rule, who=None):
    X = [f['verdict'] for f in F if f['rule'] == rule and (who is None or f['who'] == who)]; return AA.worst(X) if X else 'absent'
def said(F, rule, who=None, bad=True): return next((f['observed'] for f in F if f['rule'] == rule and (who is None or f['who'] == who) and (not bad or f['verdict'] != 'PASS')), '')[:230]

N = 24; W, H = GD.W, GD.H
def person(x, z, lean=0.0, arm=0.0, lift=0.0):
    J = dict(hip=[x, 1.0, z], neck=[x + lean, 1.5, z], head=[x + 1.4 * lean, 1.7, z], Lsh=[x - .2 + lean, 1.45, z], Rsh=[x + .2 + lean, 1.45, z], Lelbow=[x - .3 + lean, 1.2 + arm, z], Relbow=[x + .3 + lean, 1.2, z],
             Lhand=[x - .35 + lean, .95 + 2 * arm, z - .05], Rhand=[x + .35 + lean, .95, z], Lhip=[x - .1, 1.0, z], Rhip=[x + .1, 1.0, z], Lknee=[x - .1, .5 + lift, z], Rknee=[x + .1, .5, z], Lankle=[x - .1, .05 + lift, z], Rankle=[x + .1, .05, z])
    return {k: [round(c, 4) for c in p] for k, p in J.items()}
def bake(b_moves=True, truck=0.0, b_x=1.0, b_z=0.0, a_x=-1.0, a_walk=.5, n=N):
    """a walks right and raises an arm; b leans over and sinks (b_moves) or stands still; the camera may truck"""
    FR = []
    for i in range(n):
        k = i / (n - 1); J = {'a': person(a_x + a_walk * k, 0, arm=.2 * k), 'b': person(b_x, b_z, lean=(.32 * k if b_moves else 0), arm=(.15 * k if b_moves else 0))}
        FR.append(dict(t=i / 24, n=i, what='', eye=[truck * k, 1.2, -5.0], look=[truck * k, 1.1, 0], fov=50, roll=0, J=J, st={}))
    return dict(fps=24, frames=FR, h=dict(a=1.75, b=1.75), hair=dict(a=0, b=0), places=[], stones={})
M0 = dict(canvas=[W, H], shots=[dict(id='S1', timeline=[0, N - 1])])
NAMES = dict(head='head_center', hip='pelvis', Lhand='left_wrist', Rhand='right_wrist', Lankle='left_ankle', Rankle='right_ankle', Lsh='left_shoulder', Rsh='right_shoulder', Lknee='left_knee', Rknee='right_knee')
def jit(n, w, j): h = hashlib.sha256(f'{n}{w}{j}'.encode()).digest(); return (h[0] / 255 - .5) * 3.0, (h[1] / 255 - .5) * 3.0       # an observer is never exact: up to 1.5 px off, differently each time

def make(name, B, drawn=None, claim=None, members=('a', 'b'), who=('a', 'b'), method='independent_observer', vis=None, hold=None, cels=True, drop=(), edit=None, observer=None):
    """paint the pair cel of every exposure from `drawn` (the movement the artist really drew; default: the guide's) and write observations
    read from `claim` (default: what was drawn). Returns (observations, cel folder or None)."""
    drawn = drawn or {}; claim = claim or {}; D = T_ / name; D.mkdir(parents=True, exist_ok=True); recs = []
    for n in range(0, N, 2):
        P = {}
        for w in members:
            d = drawn.get(w); P[w] = GD.actor2d(d['freeze']['frames'][0], w) if d and 'freeze' in d else GD.actor2d((d or B)['frames'][n], w)
        im = np.zeros((H, W, 4), np.uint8)
        for w in members:
            f = FA.figure(P[w], FA.COL.get(w, (200, 120, 40) if w == 'b' else (60, 60, 220)), W, H); m = f[..., 3] > 0; im[m] = f[m]
        p = D / f'pair-{n:04d}.png'; cv2.imwrite(str(p), im); sha = hashlib.sha256(p.read_bytes()).hexdigest(); A = []
        for w in who:
            Pc = GD.actor2d(claim[w]['frames'][n], w) if w in claim else P[w]; L = []
            for j, lid in NAMES.items():
                if (w, lid) in drop or j not in Pc: continue
                vz = vis(n, w, j) if callable(vis) else (vis or {}).get((w, lid), 'visible'); dx, dy = (0, 0) if w in claim and claim[w].get('exact') else jit(n, w, j)
                L.append(dict(id=lid, xy=[round(Pc[j][0] + dx, 2), round(Pc[j][1] + dy, 2)] if vz == 'visible' else None, visibility=vz, method=method if isinstance(method, str) else method.get(w, 'independent_observer'), uncertainty_px=2))
            a = dict(actor_id=w, landmarks=L)
            if hold and w in hold: a['hold'] = hold[w]
            A.append(a)
        r = dict(shot='S1', exposure=[n, n + 1], members=list(members), cel=dict(path=f'{name}/pair-{n:04d}.png', sha256=sha, canvas_px=[W, H]), actors=A)
        if observer: r['observer'] = observer
        recs.append(r)
    O = dict(version='test', records=recs)
    if edit: edit(O)
    return O, (T_ if cels else None)
def run(name, B, led=None, **k):
    O, c = make(name, B, **k); return AA.check(M0, B, O, c, expected=led)
LED = AA.ledger(dict(expected=[dict(shot='S1', exposure=[n, n + 1], members=['a', 'b']) for n in range(0, N, 2)]))      # the plan's own list of the made-up scene: both people on every exposure

BM = bake(); BS = bake(b_moves=False)
F = run('p1', BM)
report('ART-P1', 'control 1, "A moves" and control 3, "B responds": both people act in the guide and both are drawn acting; each is judged alone and each passes every rule', all(v(F, r, w) == 'PASS' for r in ('ART-01', 'ART-02', 'ART-03', 'ART-04', 'ART-05', 'ART-06') for w in 'ab') and v(F, 'ART-00') == 'PASS', f"a: {said(F, 'ART-04', 'a', False)[:150]}")
F = run('n1', BM, drawn={'b': {'freeze': BM}})
report('ART-N1', 'control 2, "B frozen": the cel is redrawn every exposure and a acts, but b is the same picture throughout where the guide has b lean and sink. The layer changes on every exposure; b alone fails, a alone passes', v(F, 'ART-04', 'b') == 'FAIL' and v(F, 'ART-04', 'a') == 'PASS' and v(F, 'ART-03', 'b') == 'FAIL', said(F, 'ART-04', 'b'))
Bpart = copy.deepcopy(BM)
for f in Bpart['frames']:
    k = f['n'] / (N - 1); f['J']['b'] = person(1.0, 0, lean=.32 * k * .85, arm=.15 * k * .85)
F = run('p2', BM, drawn={'b': Bpart})
report('ART-P2', 'control 3 again: b is drawn making 85% of the planned move; within the limits, passes', v(F, 'ART-04', 'b') == 'PASS' and v(F, 'ART-03', 'b') == 'PASS', said(F, 'ART-04', 'b', False))
BT = bake(truck=1.2)
F = run('n2', BT, drawn={'b': {'freeze': BT}})
report('ART-N2', 'control 4, "camera only, B frozen": the camera trucks and the guide has b act; b is one picture stuck to the canvas. The camera move does not count as b moving: fails', v(F, 'ART-04', 'b') == 'FAIL', said(F, 'ART-04', 'b'))
BTS = bake(truck=1.2, b_moves=False)
F = run('n2b', BTS, drawn={'b': {'freeze': BTS}}, hold={'b': 'unconscious, held'})
report('ART-N2b', 'the other half of it: the camera trucks and b is still in the world, so b must slide across the picture with the camera. Drawn stuck to the canvas, b moves where the guide holds them: fails even with a hold declared', v(F, 'ART-04', 'b') == 'FAIL' and 'holds it' in said(F, 'ART-04', 'b'), said(F, 'ART-04', 'b'))
F = run('p3', BS, hold={'b': 'unconscious, held up by a'}); F2 = run('p3b', BS)
report('ART-P3', 'control 5, "B justified hold": b is still by plan for the whole shot and drawn still, with the reason on the record: passes. The same with no reason given goes to a person, never passes', v(F, 'ART-04', 'b') == 'PASS' and v(F2, 'ART-04', 'b') == 'NEEDS REVIEW', f"{said(F, 'ART-04', 'b', False)[:110]} / {said(F2, 'ART-04', 'b')[:110]}")
BO = bake(b_x=-.45, b_z=.6, a_x=-.62, a_walk=0); GO = AA.Guide(BO); cov = sorted({j for n in range(0, N, 2) for j in NAMES if GO.cover(n, 'b', j) == 'covered'})
F = run('p4', BO, vis=lambda n, w, j: 'occluded' if w == 'b' and GO.cover(n, 'b', j) == 'covered' else 'visible')
report('ART-P4', 'control 6, "B occluded": b stands behind a, and the points the observer marks occluded are covered by a in the guide. Accepted: no failure, they are not asked for again, and b is judged on what can be seen', len(cov) >= 1 and v(F, 'ART-02', 'b') == 'PASS' and v(F, 'ART-05', 'b') == 'PASS' and v(F, 'ART-04', 'b') == 'PASS', f"covered in the guide: {', '.join(cov)}; {said(F, 'ART-02', 'b', False)[:90]}")
F = run('w1', BM, vis={('b', lid): 'ambiguous' for lid in NAMES.values()})
report('ART-W1', 'control 7, "B overlap ambiguous": the observer could not tell b\'s points apart. Nothing is passed on their behalf: b goes to a person on evidence, required points and motion', v(F, 'ART-02', 'b') == 'NEEDS REVIEW' and v(F, 'ART-05', 'b') == 'NEEDS REVIEW' and v(F, 'ART-04', 'b') == 'NEEDS REVIEW' and v(F, 'ART-04', 'a') == 'PASS', said(F, 'ART-05', 'b'))
Bw = copy.deepcopy(BM)
for f in Bw['frames']:
    k = f['n'] / (N - 1); f['J']['b'] = person(1.0, 0, lean=-.28 * k, arm=.15 * k)
F = run('n3', BM, drawn={'b': Bw})
report('ART-N3', 'control 8, "B wrong direction": b is drawn leaning the other way: fails, with the share of the planned motion shown as negative', v(F, 'ART-04', 'b') == 'FAIL' and '-' in said(F, 'ART-04', 'b').split('drawn')[1][:60], said(F, 'ART-04', 'b'))
# ---- claims that are not observations
F = run('n4', BM, drawn={'b': {'freeze': BM}}, claim={'b': dict(BM, exact=True)})
report('ART-N4', 'FORGED, copied guide: b is frozen in the art and the record gives the guide\'s own numbers as b\'s landmarks. Caught twice over: the points are the guide to the pixel on every exposure, and they sit on empty canvas where nothing is drawn', v(F, 'ART-06', 'b') == 'FAIL' or v(F, 'ART-02', 'b') == 'FAIL', (said(F, 'ART-06', 'b') or said(F, 'ART-02', 'b')))
F = run('n4b', BM, drawn={'b': {'freeze': BM}}, claim={'b': BM}, cels=False); F2 = run('n4c', BM, drawn={'b': {'freeze': BM}}, claim={'b': BM})
report('ART-N4b', 'FORGED with noise added, so the numbers are not the guide\'s exactly. Without the cels it cannot be caught and the record says so (NEEDS REVIEW: the cel was not read). With the cels it fails: the claimed points are not on paint, and the drawing is pixel for pixel the same where a point is said to move', v(F, 'ART-00') == 'NEEDS REVIEW' and AA.verdict(F) != 'PASS' and (v(F2, 'ART-02', 'b') == 'FAIL' or v(F2, 'ART-06', 'b') == 'FAIL'), said(F2, 'ART-06', 'b') or said(F2, 'ART-02', 'b'))
def same_file(O):
    for r in O['records'][1:]: r['cel'] = dict(O['records'][0]['cel'])
F = run('n4d', BM, edit=same_file)
report('ART-N4c', 'every exposure names the same file and the landmarks move from one to the next: not observations of that file. Each actor fails, on the moving landmarks or on points that are not on that file\'s paint', all('FAIL' in (v(F, 'ART-06', w), v(F, 'ART-02', w)) for w in 'ab') and v(F, 'ART-06', 'b') == 'FAIL', f"b: {said(F, 'ART-06', 'b')[:120]} / a: {(said(F, 'ART-06', 'a') or said(F, 'ART-02', 'a'))[:110]}")
F = run('w2', BM, method={'b': 'generator sidecar'}); F2 = run('w2b', BM, observer='drawing worker')
report('ART-W2', 'b\'s landmarks come from the generator\'s own sidecar (or the whole record from the drawing worker): a proposal. It is set aside, b is not checked and nothing of b passes; a, observed independently, still passes', v(F, 'ART-02', 'b') == 'NEEDS REVIEW' and v(F, 'ART-04', 'b') == 'NEEDS REVIEW' and v(F, 'ART-04', 'a') == 'PASS' and v(F2, 'ART-04', 'a') == 'NEEDS REVIEW' and AA.verdict(F2) == 'NEEDS REVIEW', said(F, 'ART-02', 'b')[:170])
F = run('n5', BM, who=('a',))
report('ART-N5', 'MISSING ACTOR: the cel shows a and b and only a has a record. b is not taken from the layer: fails', v(F, 'ART-01', 'b') == 'FAIL' and v(F, 'ART-04', 'a') == 'PASS', said(F, 'ART-01', 'b'))
F = run('n6', BM, drawn={'b': {'freeze': BM}}, vis={('b', lid): 'occluded' for lid in NAMES.values()})
report('ART-N6', 'FALSE OCCLUSION: b is frozen and every point of b is declared occluded to get past the motion check, with nothing in front of b in the guide: fails', v(F, 'ART-02', 'b') == 'FAIL', said(F, 'ART-02', 'b'))
F = run('n6b', BM, vis={('b', 'head_center'): 'out-of-frame'})
report('ART-N6b', 'the same trick with "out of frame" for a head the guide has in the middle of the picture: fails', v(F, 'ART-02', 'b') == 'FAIL', said(F, 'ART-02', 'b'))
# ---- the record itself
def stale(O): (T_ / O['records'][3]['cel']['path']).write_bytes((T_ / O['records'][4]['cel']['path']).read_bytes())
def gone(O): (T_ / O['records'][2]['cel']['path']).unlink()
def badrange(O): O['records'][5]['exposure'] = [10, 40]
def overlap(O): O['records'][5]['exposure'] = [9, 11]
def canvas(O): O['records'][1]['cel']['canvas_px'] = [1920, 1080]
def outside(O): O['records'][1]['actors'][1]['landmarks'][0]['xy'] = [5000, -20]
def unknown(O): O['records'][1]['actors'][1]['landmarks'][0]['id'] = 'aura_center'
def nan(O): O['records'][1]['actors'][1]['landmarks'][0]['xy'] = [float('nan'), 100]
def shot(O): O['records'][0]['shot'] = 'ZZ'
def extra(O): O['records'][0]['actors'].append(dict(actor_id='c', landmarks=[]))
got = {}
for nm, fn, rule in (('stale', stale, 'ART-00'), ('gone', gone, 'ART-00'), ('badrange', badrange, 'ART-00'), ('overlap', overlap, 'ART-00'), ('canvas', canvas, 'ART-00'), ('shot', shot, 'ART-00'), ('outside', outside, 'ART-02'), ('unknown', unknown, 'ART-02'), ('nan', nan, 'ART-02'), ('extra', extra, 'ART-01')):
    try: Fx = run('n7' + nm, BM, edit=fn); got[nm] = v(Fx, rule)
    except Exception as e: got[nm] = f'CRASH {type(e).__name__}'
report('ART-N7', 'BROKEN RECORDS, one at a time: a cel changed since it was measured (stale hash), a cel not on disk, frames outside the shot, two exposures of a layer overlapping, the wrong canvas, a shot not in the pack, a point outside the picture, an unknown point, a not-a-number, a record for someone not in the cel. Each fails its rule; none crashes', all(x == 'FAIL' for x in got.values()), ', '.join(f'{k} {x}' for k, x in got.items()))
E = AA.check(M0, BM, dict(records=[])); E2 = AA.check(M0, BM, {})
report('ART-N8', 'no observations at all: the check fails outright, it does not pass an empty list', AA.verdict(E) == 'FAIL' and AA.verdict(E2) == 'FAIL', E[0]['observed'])
Boff = copy.deepcopy(BM)
for f in Boff['frames']:
    for j in f['J']['b']: f['J']['b'][j] = [f['J']['b'][j][0] + .45, f['J']['b'][j][1], f['J']['b'][j][2]]
F = run('n9', BM, drawn={'b': Boff})
report('ART-N9', 'REGISTRATION: b acts exactly as planned but is drawn 45 cm to the side of the guide for the whole shot. Motion passes; where b is does not', v(F, 'ART-03', 'b') == 'FAIL' and v(F, 'ART-04', 'b') == 'PASS', said(F, 'ART-03', 'b'))
F = run('w3', BM, drop={('b', 'left_wrist'), ('b', 'right_ankle')})
report('ART-W3', 'REQUIRED POINTS: b\'s left wrist and right ankle are in the picture and uncovered in the guide, and were not observed: for a person, named', v(F, 'ART-05', 'b') == 'NEEDS REVIEW' and 'Lhand' in said(F, 'ART-05', 'b') and 'Rankle' in said(F, 'ART-05', 'b'), said(F, 'ART-05', 'b'))
def proxy(O):
    for r in O['records']:
        b = r['actors'][1]; h = next(l for l in b['landmarks'] if l['id'] == 'head_center'); b['landmarks'] = [dict(h, id='face_skin_centroid_proxy', xy=[h['xy'][0] + 3, h['xy'][1] + 22])]
F = run('w4', BM, edit=proxy); F2 = run('w4b', BM, drawn={'b': {'freeze': BM}}, edit=proxy)
report('ART-W4', 'PROXY ONLY: all that was measured of b is the centre of the face\'s skin, not an anatomical point. Moving as planned it is NEEDS REVIEW, never a pass; frozen it is still a failure', v(F, 'ART-04', 'b') == 'NEEDS REVIEW' and v(F, 'ART-03', 'b') == 'NEEDS REVIEW' and v(F2, 'ART-04', 'b') == 'FAIL', said(F2, 'ART-04', 'b'))
Blate = copy.deepcopy(BM)
for f in Blate['frames']:
    if 8 <= f['n'] <= 15: f['J']['b'] = BM['frames'][8]['J']['b']
    elif f['n'] > 15: f['J']['b'] = BM['frames'][f['n'] - 5]['J']['b']
F = run('n10', BM, drawn={'b': Blate})
report('ART-N10', 'A FREEZE IN THE MIDDLE: b acts, stops for four exposures while the guide carries on, then acts again a little behind. Judged against the first exposure alone it could pass; judged against the nearest earlier exposure too, it fails', v(F, 'ART-04', 'b') == 'FAIL', said(F, 'ART-04', 'b'))
# ---- command line
O, c = make('cli', BM, drawn={'b': {'freeze': BM}}); pk = T_ / 'pack'; pk.mkdir(); (pk / 'movement.json').write_text(json.dumps(BM)); (pk / 'guides.json').write_text(json.dumps(dict(M0, movement=dict(sha256=hashlib.sha256((pk / 'movement.json').read_bytes()).hexdigest()))))
(T_ / 'obs.json').write_text(json.dumps(O)); r1 = subprocess.run([sys.executable, str(R / 'finish' / 'art_actors.py'), str(pk), str(T_ / 'obs.json'), '--cels', str(T_), str(T_ / 'rep.md')], capture_output=True, text=True)
O2, _ = make('cli2', BM); (T_ / 'obs2.json').write_text(json.dumps(O2)); r2 = subprocess.run([sys.executable, str(R / 'finish' / 'art_actors.py'), str(pk), str(T_ / 'obs2.json'), '--cels', str(T_)], capture_output=True, text=True)
(pk / 'movement.json').write_text(json.dumps(BS)); r3 = subprocess.run([sys.executable, str(R / 'finish' / 'art_actors.py'), str(pk), str(T_ / 'obs2.json')], capture_output=True, text=True)
report('ART-CLI', 'the command: exit 1 and a written report on the frozen b, exit 0 on the good pair, exit 1 when the movement file in the pack is not the one the pack was made of', r1.returncode == 1 and (T_ / 'rep.md').is_file() and 'b ART-04: FAIL' in r1.stdout and r2.returncode == 0 and r3.returncode == 1 and 'ART-00 FAIL' in r3.stdout, f"{r1.returncode}, {r2.returncode}, {r3.returncode}")
# ---- the plan's ledger and the uncertainty bound (Dot's three live bypasses of 26 Dec 15:47, on this suite's own fixture)
F = run('p5', BM, led=LED); F0 = run('p5b', BM)
jobs_ = [dict(id=f'S1:{w}:{n:04d}', shot='S1', actor=w, exposure=[n, n + 1]) for n in range(0, N, 2) for w in 'ab']; dot_ = dict(shots=[dict(shot='S1', pair_layer_expected_exposures=[dict(shot='S1', exposure=[n, n + 1], expected_members=['a', 'b']) for n in range(0, N, 2)])])
report('ART-P5', 'THE LEDGER: with the plan\'s own list of who is drawn on which frames, the good pair passes every rule and the whole check is PASS. Without a list the same records are NEEDS REVIEW, since nothing shows what may be missing. The list reads the same from the art job list, an expected-exposure file and a plain list',
       AA.verdict(F) == 'PASS' and v(F, 'ART-07', 'a') == 'PASS' and v(F, 'ART-07', 'b') == 'PASS' and AA.verdict(F0) == 'NEEDS REVIEW' and v(F0, 'ART-07') == 'NEEDS REVIEW' and AA.ledger(jobs_) == LED == AA.ledger(dot_) and len(LED) == 24, f"with the ledger: {AA.verdict(F)}; without: {AA.verdict(F0)} ({said(F0, 'ART-07')[:90]})")
def drop_b(O):
    for r in O['records']: r['members'] = ['a']; r['actors'] = [x for x in r['actors'] if x['actor_id'] == 'a']
F = run('n11', BM, led=LED, drawn={'b': {'freeze': BM}}, edit=drop_b); F0 = run('n11b', BM, drawn={'b': {'freeze': BM}}, edit=drop_b)
report('ART-N11', 'BYPASS (a), Dot: b is drawn frozen, and b is taken out of every record\'s members and actors; the paired picture still shows b. The records alone said nothing of b and passed. With the plan\'s ledger b fails by name on all 12 exposures while a still passes on its own; without a ledger the check is not a PASS',
       v(F, 'ART-07', 'b') == 'FAIL' and '12 of the 12' in said(F, 'ART-07', 'b') and v(F, 'ART-07', 'a') == 'PASS' and v(F, 'ART-04', 'a') == 'PASS' and AA.verdict(F) == 'FAIL' and AA.verdict(F0) == 'NEEDS REVIEW', f"{said(F, 'ART-07', 'b')[:150]} ;; without a ledger: {AA.verdict(F0)}")
def keep_ends(O): O['records'] = [r for r in O['records'] if r['exposure'][0] in (0, 22)]
F = run('n12', BM, led=LED, edit=keep_ends); F0 = run('n12b', BM, edit=keep_ends)
report('ART-N12', 'BYPASS (b), Dot: a valid set of 12 records with 10 thrown away, leaving only frames 0 to 1 and 22 to 23. Twenty frames were then unseen and nothing said so. With the ledger each actor fails, the 10 missing exposures named; without one the check is not a PASS',
       all(v(F, 'ART-07', w) == 'FAIL' and '10 of the 12' in said(F, 'ART-07', w) and '2 to 3' in said(F, 'ART-07', w) for w in 'ab') and AA.verdict(F0) != 'PASS', f"{said(F, 'ART-07', 'a')[:170]} ;; without a ledger: {AA.verdict(F0)}")
def wide(u):
    def f(O):
        for r in O['records']:
            for l in r['actors'][1]['landmarks']: l['uncertainty_px'] = u
    return f
F = run('n13', BM, led=LED, drawn={'b': {'freeze': BM}}, claim={'b': BM}, edit=wide(500)); lim = max(AA.UNC_PX, AA.UNC * AA.Guide(BM).head_px(0, 'b'))
Fu = {str(u): run(f'n13{k}', BM, led=LED, edit=wide(u)) for k, u in enumerate((-1, float('nan'), float('inf'), 'wide', True))}; Fk = run('n13k', BM, led=LED, edit=wide(round(lim, 1)))
report('ART-N13', 'BYPASS (c), Dot: b is drawn frozen, its landmarks are the guide\'s with noise, and every one states an uncertainty of 500 px. That widened the paint search to the whole picture and every tolerance with it, and b passed motion and the copy check. An uncertainty over a quarter of a head height is now too uncertain to count as seen: the points are set aside, b is not passed on anything, and the check is not a PASS. An uncertainty that is negative, not a number, infinite, a word or a truth value fails the record. One at the limit still counts',
       v(F, 'ART-02', 'b') == 'NEEDS REVIEW' and v(F, 'ART-04', 'b') != 'PASS' and v(F, 'ART-06', 'b') != 'PASS' and v(F, 'ART-05', 'b') == 'NEEDS REVIEW' and AA.verdict(F) != 'PASS' and all(v(x, 'ART-02', 'b') == 'FAIL' for x in Fu.values()) and v(Fk, 'ART-02', 'b') == 'PASS' and v(Fk, 'ART-04', 'b') == 'PASS',
       f"500 px (limit {lim:.1f} px): ART-02 {v(F, 'ART-02', 'b')}, ART-04 {v(F, 'ART-04', 'b')}, ART-06 {v(F, 'ART-06', 'b')}, overall {AA.verdict(F)} ;; {said(F, 'ART-02', 'b')[:110]} ;; invalid: {', '.join(f'{k} {v(x, chr(65) + chr(82) + chr(84) + chr(45) + chr(48) + chr(50), chr(98))}' for k, x in Fu.items())}")
short = {e for e in LED if not (e[1] == 'a' and e[2] == 4)}; F = run('n14', BM, led=short); bad_led = []
for x in ({}, [], dict(expected=[dict(shot='S1', exposure=[3, 1], members=['a'])]), dict(expected=[dict(shot='S1', exposure=[0, 1], members=[])]), 'a list'):
    try: AA.ledger(x); bad_led.append('read')
    except ValueError: bad_led.append('refused')
Fs = AA.check(M0, BM, make('n14s', BM)[0], T_, expected=LED, scope={'ZZ'})
report('ART-N14', 'the ledger cuts both ways and is itself checked: an actor observed on an exposure the plan does not have them drawn on fails; a ledger that is empty, has a backward exposure, names nobody or is not a list is refused, not read as "nothing expected"; a scope the ledger has nothing for fails',
       v(F, 'ART-07', 'a') == 'FAIL' and 'the plan does not have' in said(F, 'ART-07', 'a') and v(F, 'ART-07', 'b') == 'PASS' and bad_led == ['refused'] * 5 and v(Fs, 'ART-07') == 'FAIL', f"{said(F, 'ART-07', 'a')[:120]} ;; five bad ledgers: {', '.join(bad_led)}")
(T_ / 'led.json').write_text(json.dumps(dict(expected=[dict(shot='S1', exposure=[n, n + 1], members=['a', 'b']) for n in range(0, N, 2)]))); (T_ / 'led.jsonl').write_text('\n'.join(json.dumps(j) for j in jobs_) + '\n'); (T_ / 'ledbad.json').write_text('{}')
(pk / 'movement.json').write_text(json.dumps(BM)); (pk / 'guides.json').write_text(json.dumps(dict(M0, movement=dict(sha256=hashlib.sha256((pk / 'movement.json').read_bytes()).hexdigest())))); O, c = make('cli3', BM); (T_ / 'obs3.json').write_text(json.dumps(O)); O4, _ = make('cli4', BM, edit=drop_b); (T_ / 'obs4.json').write_text(json.dumps(O4))
cl = lambda *a: subprocess.run([sys.executable, str(R / 'finish' / 'art_actors.py'), str(pk), *map(str, a)], capture_output=True, text=True)
q1 = cl(T_ / 'obs3.json', '--cels', T_, '--expected', T_ / 'led.json'); q2 = cl(T_ / 'obs3.json', '--cels', T_, '--expected', T_ / 'led.jsonl', '--shots', 'S1'); q3 = cl(T_ / 'obs4.json', '--cels', T_, '--expected', T_ / 'led.jsonl'); q4 = cl(T_ / 'obs3.json', '--cels', T_, '--expected', T_ / 'ledbad.json'); q5 = cl(T_ / 'obs3.json', '--cels', T_)
report('ART-CLI2', 'the command with a ledger: a good pair with the plan\'s list (as one file or as the job list, one job a line) is PASS and exit 0; the same records with b left out exit 1 on ART-07; an unreadable ledger exits 1; with no ledger the report says NEEDS REVIEW',
       q1.returncode == 0 and ': PASS' in q1.stdout.split('\n')[0] and q2.returncode == 0 and ': PASS' in q2.stdout.split('\n')[0] and q3.returncode == 1 and 'ART-07' in q3.stdout and q4.returncode == 1 and 'ART-07 FAIL' in q4.stdout and ': NEEDS REVIEW' in q5.stdout.split('\n')[0], f"{q1.returncode}, {q2.returncode}, {q3.returncode}, {q4.returncode}; no ledger: {q5.stdout.split(chr(10))[0][-14:]}")
# ---- the known fault in a made-up scene (public), and on the real measurements (private: they are not in the repository)
Bslow = copy.deepcopy(BM)
for n_, f_ in enumerate(Bslow['frames']):
    for q_ in f_['J']['b']: f_['J']['b'][q_] = [BM['frames'][0]['J']['b'][q_][k] + .23 * (BM['frames'][n_]['J']['b'][q_][k] - BM['frames'][0]['J']['b'][q_][k]) for k in range(3)]
def proxy_and_nothing(O):
    proxy(O)
    for r in O['records']: r['actors'][0]['landmarks'] = []
F = run('r1s', BM, led=LED, drawn={'b': Bslow}, edit=proxy_and_nothing)
report('ART-R1s', 'THE KNOWN FAULT OF 26 DEC, rebuilt with made-up people: in a pair drawing a acts and b makes about a quarter of the planned movement; all that was measured of b is a face proxy, and nothing was measured of a. The layer changes on every exposure, so the layer gates pass it. Here b fails alone on motion, and a, unmeasured, goes to a person',
       v(F, 'ART-04', 'b') == 'FAIL' and v(F, 'ART-04', 'a') == 'NEEDS REVIEW' and v(F, 'ART-05', 'a') == 'NEEDS REVIEW' and v(F, 'ART-07', 'a') == 'PASS', said(F, 'ART-04', 'b')[:200])
PF = os.environ.get('MANHWA_PRIVATE_FIXTURES'); fx = Path(PF) / 'w-pair-observations-v2.json' if PF else None; N_R1 = 'KNOWN FAULT, found by Dot on 26 Dec, on the real measurements: in the pair drawings of shot W the hero acts and the wounded man hardly does. From frame 648 to 660 the plan lifts his head about 59 px and it was drawn rising about 14. On the 30 measured exposures, with the expected exposures made from the job list as the ledger, this gate fails him alone on motion; the hero, of whom nothing was measured, is sent to a person, not passed; both are on all 30 exposures of the ledger'
if fx is None or not fx.is_file() or not (Path(PF) / 'w-pair-expected-exposures.json').is_file(): skip('ART-R1', N_R1, 'the measurements of the real drawings are private and not in this checkout (set MANHWA_PRIVATE_FIXTURES to their folder)')
else:
    subprocess.run([sys.executable, 'bake.py', 'scene34.py', str(T_ / 'bake.json')], cwd=R / 'grey3d', capture_output=True); BR = json.loads((T_ / 'bake.json').read_text()); PR = planfile.load(str(R / 'grey3d' / 'shots34.py')); a, b = timeline.ranges(PR.SHOTS)['W']
    OR_ = json.loads(fx.read_text()); F = AA.check(dict(canvas=[W, H], shots=[dict(id='W', timeline=[a, b - 1])]), BR, OR_, expected=AA.ledger(json.loads((Path(PF) / 'w-pair-expected-exposures.json').read_text())), scope={'W'}); G = AA.Guide(BR); O_ = {r['exposure'][0]: r for r in OR_['records']}
    yh = lambda r: next(x for x in r['actors'] if x['actor_id'] == 'younghoon')['landmarks'][0]['xy']
    st = G.still(648, 660, 'younghoon', 'head'); plan = np.array(G.px(660, 'younghoon')['head'][:2]) - np.array(st); cam_ = np.array(st) - np.array(G.px(648, 'younghoon')['head'][:2]); drawn = np.array(yh(O_[660])) - np.array(yh(O_[648])) - cam_
    report('ART-R1', N_R1, v(F, 'ART-04', 'younghoon') == 'FAIL' and v(F, 'ART-04', 'hero') == 'NEEDS REVIEW' and v(F, 'ART-05', 'hero') == 'NEEDS REVIEW' and v(F, 'ART-07', 'younghoon') == 'PASS' and v(F, 'ART-07', 'hero') == 'PASS' and abs(plan[1]) > 45 and abs(drawn[1]) < 20,
           f"648 to 660: planned ({plan[0]:+.1f}, {plan[1]:+.1f}) px, drawn ({drawn[0]:+.1f}, {drawn[1]:+.1f}) px. {said(F, 'ART-04', 'younghoon')[:200]}", scope='private')
pub = [o for o in OUT if o['scope'] == 'public']; prv = [o for o in OUT if o['scope'] == 'private']; bad = [o for o in OUT if o['state'] == 'FAIL']; sk = [o for o in OUT if o['state'] == 'SKIP']
print(f"\nM9 EACH ACTOR IN THE DRAWINGS: {sum(o['state'] == 'ok' for o in pub)} of {len(pub)} public tests pass; private (the real measurements): {sum(o['state'] == 'ok' for o in prv)} passed, {len(sk)} skipped" + (' - a skip is not a pass' if sk else '') + ('' if not bad else '  FAILED: ' + ', '.join(o['id'] for o in bad)))
if len(sys.argv) > 1: Path(sys.argv[1]).parent.mkdir(parents=True, exist_ok=True); Path(sys.argv[1]).write_text(json.dumps(dict(suite='M9 each actor in the drawings', rules=AA.RULES, public=dict(total=len(pub), passed=sum(o['state'] == 'ok' for o in pub)), private=dict(total=len(prv), passed=sum(o['state'] == 'ok' for o in prv), skipped=len(sk)), tests=OUT), indent=1))
shutil.rmtree(T_, ignore_errors=True); sys.exit(1 if bad or ('--require-private' in sys.argv and sk) else 0)
