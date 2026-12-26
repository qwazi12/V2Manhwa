"""M11 THE OBSERVER AND THE SEQUENCE CHECKS (qa/observer.py obs-1, qa/sequence.py seq-1, judged by finish/art_actors.py).
  python3 regress/m11_qa.py [OUT.json]
Made-up scene: one person, a, painted by code as a figure with skin, hair, cloth and shoes over a made-up rig; twelve cels on twos. a walks,
leans, tips the head over and raises the left arm. The observer is given only the cel files and a palette. Its points are then compared with the
joints the painter used (the measured error, printed), and judged by the gate against the guide.
Each negative changes what is DRAWN, one thing at a time, and must be caught by the rule named; a thing the observer cannot see must come
out as ambiguous and send the actor to a person, never pass. Exit 0 only when every test passes."""
import sys, json, copy, math, hashlib, tempfile
from pathlib import Path
import numpy as np, cv2
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'qa'), str(R / 'finish'), str(R / 'gates'), str(R / 'grey3d')]
import art_actors as AA, guides as GD, observer as OB, sequence as SQ
OUT = []; T_ = Path(tempfile.mkdtemp(prefix='m11-'))
def report(i, name, ok, detail): OUT.append(dict(id=i, name=name, scope='public', state='ok' if ok else 'FAIL', detail=detail)); print(('ok   ' if ok else 'FAIL ') + f'{i:9}{name}  |  {detail}', flush=True)
def v(F, rule, who='a'):
    X = [f['verdict'] for f in F if f['rule'] == rule and (who is None or f['who'] == who)]; return AA.worst(X) if X else 'absent'
def said(F, rule, bad=True): return next((f['observed'] for f in F if f['rule'] == rule and (not bad or f['verdict'] != 'PASS')), '')[:200]

N = 24; W, H = GD.W, GD.H
SKIN, HAIR, CLOTH, SHOE = (150, 175, 225), (25, 20, 30), (150, 70, 40), (20, 20, 20)        # BGR, made up
PAL = dict(a=dict(skin=[[225, 175, 150]], tol=14))
def person(x, lean=0.0, larm=0.0, rarm=0.0, face=(0, 0, -1), hlean=0.0):
    """facing the camera (which looks along +z): the actor's left is at +x, which is the right of the screen"""
    J = dict(hip=[x, 1.0, 0], neck=[x + lean, 1.5, 0], head=[x + 1.5 * lean + hlean, 1.72, 0], Lsh=[x + .2 + lean, 1.45, 0], Rsh=[x - .2 + lean, 1.45, 0], Lelbow=[x + .34 + lean, 1.2 + larm, 0], Relbow=[x - .34 + lean, 1.2 + rarm, 0],
             Lhand=[x + .42 + lean, .95 + 2 * larm, 0], Rhand=[x - .42 + lean, .95 + 2 * rarm, 0], Lhip=[x + .1, 1.0, 0], Rhip=[x - .1, 1.0, 0], Lknee=[x + .14, .52, 0], Rknee=[x - .14, .52, 0], Lankle=[x + .18, .06, 0], Rankle=[x - .18, .06, 0])
    J = {k: [round(c, 4) for c in p] for k, p in J.items()}; J['face'] = list(face); return J
def bake(walk=.6, lean=.1, larm=.2, rarm=0.0, face=(0, 0, -1), z=-5.0, hlean=.1):
    FR = [dict(t=i / 24, n=i, what='', eye=[0, 1.2, z], look=[0, 1.1, 0], fov=50, roll=0, J={'a': person(-.3 + walk * i / (N - 1), lean * i / (N - 1), larm * i / (N - 1), rarm * i / (N - 1), face, hlean * i / (N - 1))}, st={}) for i in range(N)]
    return dict(fps=24, frames=FR, h=dict(a=1.75), hair=dict(a=0), places=[], stones={})
M0 = dict(canvas=[W, H], shots=[dict(id='S1', timeline=[0, N - 1])])
LEDGER = AA.ledger(dict(expected=[dict(shot='S1', exposure=[n, n + 1], members=['a']) for n in range(0, N, 2)]))

def paint(P, hp, drop=(), facing='camera', hair=HAIR, head=1.0, topknot=False, blob=None, head_off=(0, 0), grow=1.0):
    """a made-up figure over joints P (pixels); hp is a head height in pixels"""
    if grow != 1.0: c = np.array(P['hip'][:2]); P = {k: list(c + (np.array(p[:2]) - c) * grow) for k, p in P.items()}; hp *= grow
    a = np.zeros((H, W, 4), np.uint8); pt = lambda j: (int(round(P[j][0])), int(round(P[j][1]))); t = lambda k: max(2, int(round(k * hp)))
    cv2.fillPoly(a, [np.array([pt('Lsh'), pt('Rsh'), pt('Rhip'), pt('Lhip')])], (*CLOTH, 255))
    for p, q, k in (('Lsh', 'Rsh', .4), ('Lhip', 'Rhip', .4), ('Lhip', 'Lknee', .42), ('Lknee', 'Lankle', .38), ('Rhip', 'Rknee', .42), ('Rknee', 'Rankle', .38), ('Lsh', 'Lelbow', .34), ('Lelbow', 'Lhand', .3), ('Rsh', 'Relbow', .34), ('Relbow', 'Rhand', .3)):
        if p[0] + 'arm' in drop and ('sh' in p or 'elbow' in p) and ('elbow' in q or 'hand' in q): continue
        cv2.line(a, pt(p), pt(q), (*CLOTH, 255), t(k))
    for s in 'LR':
        cv2.ellipse(a, (pt(s + 'ankle')[0], pt(s + 'ankle')[1] + t(.12)), (t(.3), t(.16)), 0, 0, 360, (*SHOE, 255), -1)
        if s + 'arm' not in drop: cv2.circle(a, pt(s + 'hand'), t(.2), (*SKIN, 255), -1)
    hc = (pt('head')[0] + int(head_off[0] * hp), pt('head')[1] + int(head_off[1] * hp)); r = t(.5 * head)
    cv2.line(a, pt('neck'), hc, (*SKIN, 255), t(.26)); cv2.circle(a, hc, r, (*(hair if facing == 'away' else SKIN), 255), -1)
    hm = np.zeros((H, W), np.uint8); cv2.circle(hm, hc, r, 255, -1); yy, xx = np.mgrid[0:H, 0:W]
    cap = yy < hc[1] - .15 * r
    if facing == 'right': cap |= xx < hc[0] + .35 * r
    if facing == 'left': cap |= xx > hc[0] - .35 * r
    if facing != 'away': a[(hm > 0) & cap] = (*hair, 255)
    if topknot: cv2.circle(a, (hc[0], hc[1] - r - t(.16)), t(.2), (*hair, 255), -1)
    if blob: cv2.circle(a, (int(blob[0]), int(blob[1])), t(.5), (*CLOTH, 255), -1)
    a[a[..., 3] < 255] = 0; return a

def make(name, B, drawn=None, freeze=False, opts=None, per=None, palettes=PAL, same=()):
    """paint a's cel for every exposure from `drawn` (default: the guide B) and observe them. per: {cel index: painter options} for one-cel
    faults. same: cel indexes that repeat the cel before. Returns (observations, cel folder, truth {frame: joints px}, guide B)"""
    D = T_ / name; D.mkdir(parents=True, exist_ok=True); G = AA.Guide(B, (W, H)); C = []; truth = {}; prev = None
    for i, n in enumerate(range(0, N, 2)):
        src = (drawn or B)['frames'][0 if freeze else n]; P = GD.actor2d(src, 'a'); o = dict(opts or {}); o.update((per or {}).get(i, {}))
        im = prev if i in same and prev is not None else paint({k: p[:2] for k, p in P.items()}, G.head_px(n, 'a'), **o); prev = im
        cv2.imwrite(str(D / f'a-{n:04d}.png'), im); C.append(dict(shot='S1', actor='a', exposure=[n, n + 1], file=f'{name}/a-{n:04d}.png')); truth[n] = P
    return OB.run(C, T_, palettes), T_, truth, B
def judge(O, cels, B): return AA.check(M0, B, O, cels=cels, expected=LEDGER), SQ.check(M0, B, O, cels=cels)
def errors(O, truth, B):
    """each measured point against the joint the painter used, in head heights: {landmark id: [errors]}"""
    G = AA.Guide(B, (W, H)); E = {}
    for r in O['records']:
        n = r['exposure'][0]; hp = G.head_px(n, 'a')
        for l in r['actors'][0]['landmarks']:
            j = AA.LM.get(l['id']) or AA.PROXY.get(l['id'])
            if l['visibility'] == 'visible' and j in truth[n]: E.setdefault(l['id'], []).append((math.dist(l['xy'], truth[n][j][:2]) / hp, math.dist(l['xy'], truth[n][j][:2]), l.get('uncertainty_px', 0)))
    return E

B0 = bake()
# ---- the observer on a good figure: what it finds, how far off, and that the gate takes it
O, cels, truth, _ = make('good', B0); FA_, FS = judge(O, cels, B0); E = errors(O, truth, B0)
stat = {k: (len(x), float(np.mean([e[0] for e in x])), float(np.max([e[0] for e in x])), float(np.max([e[1] for e in x]))) for k, x in E.items()}
print('measured error on made-up figures (12 cels; head heights mean / max; px max): ' + '; '.join(f'{k} n={s[0]} {s[1]:.2f} / {s[2]:.2f}; {s[3]:.1f} px' for k, s in sorted(stat.items())))
ERRMAX = dict(head_center=.25, face_skin_centroid_proxy=.35, left_hand=.15, right_hand=.15, left_foot=.35, right_foot=.35, crotch_apex_proxy=.6)
report('OBS-P1', 'a good figure: on every cel the observer finds the head, the face, both hands, both feet and the leg gap; the pelvis is ambiguous, not guessed', all(k in stat and stat[k][0] == 12 for k in ERRMAX) and all(any(l['id'] == 'pelvis' and l['visibility'] == 'ambiguous' for l in r['actors'][0]['landmarks']) for r in O['records']), ', '.join(f'{k} {s[0]}/12' for k, s in sorted(stat.items())))
report('OBS-P2', 'the measured points are near the joints the painter used: within the limit for each kind (head .25, hands .15, feet .35 head heights; proxies wider)', all(k in stat and stat[k][2] <= m for k, m in ERRMAX.items()), '; '.join(f'{k} max {stat[k][2]:.2f}' for k in ERRMAX if k in stat))
report('OBS-P3', "a stated uncertainty covers the error of the points that claim to be the joint (head and hands); a foot's is beside the ankle by design, and says so", all(e[1] <= e[2] + 1 for k in ('head_center', 'left_hand', 'right_hand') for e in E.get(k, [])) and all('sole' in l.get('scope', '') for r in O['records'] for l in r['actors'][0]['landmarks'] if l['id'].endswith('foot') and l['visibility'] == 'visible'), 'head, hands: error within uncertainty on all cels')
report('OBS-P4', 'the gate takes the observations of a good figure: registered and moving as the guide (ART-03, ART-04 PASS), nothing fails, the ledger is met; the unmeasured pelvis keeps the actor with a person (ART-05)', v(FA_, 'ART-03') == 'PASS' and v(FA_, 'ART-04') == 'PASS' and v(FA_, 'ART-07') == 'PASS' and v(FA_, 'ART-06') == 'PASS' and AA.verdict(FA_) == 'NEEDS REVIEW' and v(FA_, 'ART-05') == 'NEEDS REVIEW', f"ART-03 {v(FA_, 'ART-03')}, ART-04 {v(FA_, 'ART-04')}, ART-05 {v(FA_, 'ART-05')}, overall {AA.verdict(FA_)}")
report('OBS-P5', 'no method the observer names is a proposal (ART-02 sets nothing aside as one), and the observer module never imports the guide code', not any('proposal' in f['observed'] for f in FA_ if f['rule'] == 'ART-02') and not any(k in (R / 'qa' / 'observer.py').read_text() for k in ('import guides', 'import art_actors', 'movement.json', 'joints_px')), 'methods: ' + ', '.join(sorted({l['method'] for r in O['records'] for l in r['actors'][0]['landmarks']})))
report('SEQ-P1', 'the sequence checks pass a good figure on every rule', all(v(FS, f'SEQ-0{i}') == 'PASS' for i in range(1, 10)), ', '.join(f"{f['rule']} {f['verdict']}" for f in FS))
# ---- negatives for the observer and the gate
O, cels, _, _ = make('frozen', B0, freeze=True); FA_, FS = judge(O, cels, B0)
report('OBS-N1', 'FROZEN ACTOR: the same pose on every cel while the guide walks: the gate fails the motion on observed points, and the sequence checks fail it without any landmark (held picture, mass)', v(FA_, 'ART-04') == 'FAIL' and v(FS, 'SEQ-08') == 'FAIL' and v(FS, 'SEQ-09') == 'FAIL', said(FA_, 'ART-04'))
O, cels, _, _ = make('mirror', B0, drawn=bake(larm=0.0, rarm=.2)); FA_, FS = judge(O, cels, B0)
report('OBS-N2', 'MIRRORED LIMB: the guide raises the left arm and the right is drawn raised: the hands, sided from the picture alone, fail the gate', v(FA_, 'ART-04') == 'FAIL' and ('left_hand' in said(FA_, 'ART-04') or 'right_hand' in said(FA_, 'ART-04')), said(FA_, 'ART-04'))
O, cels, _, _ = make('noarm', B0, opts=dict(drop=('Larm',))); FA_, FS = judge(O, cels, B0)
amb = all(l['visibility'] == 'ambiguous' for r in O['records'] for l in r['actors'][0]['landmarks'] if l['id'].endswith('_hand'))
report('OBS-N3', 'MISSING ARM on every cel: the observer does not guess which hand the one skin region is (both ambiguous), the gate lists the hands as unobserved, and the sequence check fails: nothing is drawn at the guide\'s hand', amb and v(FA_, 'ART-05') == 'NEEDS REVIEW' and 'Lhand' in said(FA_, 'ART-05') and v(FS, 'SEQ-05') == 'FAIL', said(FS, 'SEQ-05'))
Bh = bake(hlean=.16); O, cels, _, _ = make('headside', Bh, drawn=bake(hlean=-.16)); FA_, FS = judge(O, cels, Bh)
report('OBS-N4', 'HEAD ON THE WRONG SIDE: the guide tips the head over one shoulder and it is drawn over the other: the head is not where the guide has it (ART-03), on the observed head centre', v(FA_, 'ART-03') == 'FAIL' and 'head_center' in said(FA_, 'ART-03'), said(FA_, 'ART-03'))
O, cels, _, _ = make('nopal', B0, palettes=None); FA_, FS = judge(O, cels, B0)
ids = {l['id'] for r in O['records'] for l in r['actors'][0]['landmarks'] if l['visibility'] == 'visible'}
report('OBS-N5', 'NO PALETTE: nothing that needs skin is measured (face, hands) and, with no face seen, feet are not sided: only the head lobe and the leg gap remain, and the actor is not passed', ids == {'head_center', 'crotch_apex_proxy'} and AA.verdict(FA_) == 'NEEDS REVIEW', 'measured: ' + ', '.join(sorted(ids)))
Bb = bake(face=(0, 0, 1)); O, cels, _, _ = make('back', Bb, opts=dict(facing='away')); FA_, FS = judge(O, cels, Bb)
ids = {l['id'] for r in O['records'] for l in r['actors'][0]['landmarks'] if l['visibility'] == 'visible'}
report('OBS-N6', 'BACK VIEW: no face is seen, so left and right are not assigned to hands or feet (ambiguous, not guessed); the sequence check agrees with a guide that faces away', not any(i.startswith(('left', 'right', 'face')) for i in ids) and 'FAIL' not in (v(FA_, 'ART-03'), v(FA_, 'ART-04')) and v(FS, 'SEQ-07') == 'PASS', 'measured: ' + ', '.join(sorted(ids)))
Bl = bake(z=-2.6); O, cels, _, _ = make('cut', Bl); FA_, FS = judge(O, cels, Bl)
ft = [l for r in O['records'] for l in r['actors'][0]['landmarks'] if l['id'].endswith('foot')]
report('OBS-N7', 'CUT BY THE FRAME: the legs run off the bottom of the canvas: the feet are ambiguous, never placed on the edge', all(l['visibility'] == 'ambiguous' for l in ft) and v(FA_, 'ART-03') != 'FAIL', ft[0].get('reason', ''))
O, cels, truth, _ = make('topknot', B0, opts=dict(topknot=True)); E = errors(O, truth, B0); FA_, FS = judge(O, cels, B0)
report('OBS-N8', 'TOPKNOT: a lobe of hair above the head is not taken for the head: the lobe with the face in it is, within .35 head heights, with a wider uncertainty', len(E.get('head_center', [])) == 12 and max(e[0] for e in E['head_center']) <= .35 and v(FA_, 'ART-03') == 'PASS', f"head_center max {max(e[0] for e in E.get('head_center', [(9,)])):.2f} head heights")
im = np.zeros((H, W, 4), np.uint8); L_, M_ = OB.observe(im, PAL['a'])
report('OBS-N9', 'EMPTY CEL: every point is ambiguous', all(l['visibility'] == 'ambiguous' for l in L_) and len(L_) >= 6, f'{len(L_)} landmarks, all ambiguous')
O, cels, _, _ = make('good2', B0); O2 = copy.deepcopy(O)
for r in O2['records']:
    for l in r['actors'][0]['landmarks']: l['method'] = 'read from the guide'
F2 = AA.check(M0, B0, O2, cels=cels, expected=LEDGER)
report('OBS-N10', "A SIDECAR CANNOT CERTIFY ITSELF: the same points with a method that names the guide are set aside by the gate and prove nothing", v(F2, 'ART-02') == 'NEEDS REVIEW' and v(F2, 'ART-04') == 'NEEDS REVIEW' and v(F2, 'ART-03') == 'absent', said(F2, 'ART-02')[:120])
# ---- negatives for the sequence checks: one cel changed
def seq(name, rule, what, per=None, same=(), B=B0, drawn=None, opts=None, want='FAIL'):
    O, cels, _, _ = make(name, B, drawn=drawn, per=per, same=same, opts=opts); FS = SQ.check(M0, B, O, cels=cels); report(name.upper(), what, v(FS, rule) == want, f"{rule} {v(FS, rule)}: {said(FS, rule)}")
seq('seq-n1', 'SEQ-01', 'IDENTITY: the hair is another colour on one cel', per={5: dict(hair=(40, 60, 150))})
seq('seq-n2', 'SEQ-02', 'HEAD SIZE: the head is 1.45 times its size on one cel', per={6: dict(head=1.45)})
seq('seq-n3', 'SEQ-03', 'SIZE JUMP: the whole figure is a quarter larger on one cel, and the guide is not', per={4: dict(grow=1.25)})
seq('seq-n4', 'SEQ-04', 'FLICKER: the head sits a third of a head to one side on a cel, to the other on the next, and back', per={4: dict(head_off=(.35, 0)), 5: dict(head_off=(-.35, 0)), 6: dict(head_off=(.35, 0))})
seq('seq-n5', 'SEQ-05', 'LIMB GONE: the left arm is there on every cel but one', per={6: dict(drop=('Larm',))})
seq('seq-n6', 'SEQ-06', "REACH: a patch of paint three head heights from the guide's figure on one cel", per={3: dict(blob=(1100, 150))})
Br = bake(face=(-1, 0, -.2)); side = SQ.facing(AA.Guide(Br, (W, H)), 0, 'a')
seq('seq-p7', 'SEQ-07', f'FACING, good: the guide faces screen {side} and the face is drawn on that side', B=Br, opts=dict(facing=side), want='PASS')
seq('seq-n7', 'SEQ-07', f'FACING: the guide faces screen {side} and the face is drawn on the other side of the head', B=Br, opts=dict(facing='left' if side == 'right' else 'right'))
seq('seq-n7b', 'SEQ-07', 'FACING: the guide faces the camera and the head is drawn from behind, with hands in skin on the same cel', opts=dict(facing='away'))
seq('seq-n8', 'SEQ-08', 'HELD: one cel is the cel before it again while the guide walks on', same=(5,))
seq('seq-n9', 'SEQ-09', 'SLIDING: the figure is drawn walking half as far again the other way', drawn=bake(walk=-.9))
O, cels, _, _ = make('seq-n0', B0, palettes=None); FS = SQ.check(M0, B0, O, cels=None)
report('SEQ-N0', 'NOT MEASURED IS NOT PASSED: with no palette and no cels read, colours, limbs, reach, facing and held pictures go to a person', all(v(FS, r) == 'NEEDS REVIEW' for r in ('SEQ-01', 'SEQ-05', 'SEQ-06', 'SEQ-07', 'SEQ-08')), ', '.join(f"{f['rule']} {f['verdict']}" for f in FS))

n = sum(o['state'] == 'ok' for o in OUT); print(f'\nM11 THE OBSERVER AND THE SEQUENCE CHECKS: {n} of {len(OUT)} public tests pass')
if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(dict(suite='m11_qa', rules=dict(observer='obs-1', sequence=SQ.RULES, gate=AA.RULES), error_head_heights={k: dict(n=s[0], mean=round(s[1], 3), max=round(s[2], 3), max_px=round(s[3], 1)) for k, s in stat.items()}, tests=OUT), indent=1) + '\n')
sys.exit(0 if n == len(OUT) else 1)
