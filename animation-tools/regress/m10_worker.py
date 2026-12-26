"""M10 DRAWING WORKER SUITE (finish/art_worker.py, rules work-1).
  python3 regress/m10_worker.py [OUT.json]
No Codex and no Blender: a made-up scene, a guide pack painted by a stand-in, a job list written in the job contract's shape, and
stand-in drawers that paint the figure of each cell on green as a drawer would (or get it wrong in one stated way). Everything between
the job list and the cels is the real code. Exit 0 only when every test passes."""
import sys, json, copy, shutil, tempfile, hashlib, subprocess
from pathlib import Path
import numpy as np, cv2
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'finish'), str(R / 'gates'), str(R / 'grey3d')]
import guides as GD, art_worker as AW, fixture_art as FA, art_actors as AA
T_ = Path(tempfile.mkdtemp(prefix='m10-')); OUT = []
def report(i, name, ok, detail): OUT.append(dict(id=i, name=name, state='ok' if ok else 'FAIL', detail=detail)); print(('ok   ' if ok else 'FAIL ') + f'{i:9}{name}  |  {detail}', flush=True)
def v(F, rule, job=None):
    X = [f['verdict'] for f in F if f['rule'] == rule and (job is None or f['job'] == job)]; return AW.worst(X) if X else 'absent'
def said(F, rule, job=None): return next((f['observed'] for f in F if f['rule'] == rule and (job is None or f['job'] == job) and f['verdict'] != 'PASS'), '')[:200]

N = 24
def person(x, z, lean=0.0, arm=0.0, k=1.0):
    J = dict(hip=[x, 1.0 * k, z], neck=[x + lean, 1.5 * k, z], head=[x + 1.4 * lean, 1.7 * k, z], Lsh=[x - .2 + lean, 1.45 * k, z], Rsh=[x + .2 + lean, 1.45 * k, z], Lelbow=[x - .3 + lean, 1.2 * k + arm, z], Relbow=[x + .3 + lean, 1.2 * k, z],
             Lhand=[x - .35 + lean, .95 * k + 2 * arm, z - .05], Rhand=[x + .35 + lean, .95 * k, z], Lhip=[x - .1, 1.0 * k, z], Rhip=[x + .1, 1.0 * k, z], Lknee=[x - .1, .5 * k, z], Rknee=[x + .1, .5 * k, z], Lankle=[x - .1, .05, z], Rankle=[x + .1, .05, z])
    return {q: [round(c, 4) for c in p] for q, p in J.items()}
FR = []
for n in range(N):
    k = n / (N - 1); FR.append(dict(t=n / 24, n=n, what='', eye=[0, 1.2, -11.0], look=[0, 1.1, 0], fov=50, roll=0, J={'a': person(-1.2 + 1.0 * k, 0, arm=.2 * k), 'b': person(1.2, .4, lean=.3 * k)}, st={}))
BAKE = T_ / 'bake.json'; BAKE.write_text(json.dumps(dict(fps=24, frames=FR, h=dict(a=1.75, b=1.75), hair=dict(a=0, b=0), places=[], stones={})))
PLAN = T_ / 'plan.py'; PLAN.write_text("SHOTS=[dict(id='S1',t=(0.0,1.0),panel='new',beat='a walks, b leans',meet=[])]\n")
class Painter:                                                    # stands in for Blender: each actor as thick grey strokes over their joints
    def jobs(s, J, name):
        for j in J:
            im = np.full((GD.H, GD.W, 3), 255, np.uint8)
            for w in j['who']:
                P = GD.actor2d(j['frame'], w)
                for p, q, wd in FA.BONES:
                    if p in P and q in P: cv2.line(im, (int(P[p][0]), int(P[p][1])), (int(P[q][0]), int(P[q][1])), (110, 110, 110), wd + 8)
                if 'head' in P: cv2.circle(im, (int(P['head'][0]), int(P['head'][1])), 22, (110, 110, 110), -1)
            Path(j['out']).parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(j['out'], im, [cv2.IMWRITE_JPEG_QUALITY, 95])
    def views(s, folder, a, b, name):
        for n in range(a, b + 1): cv2.imwrite(str(Path(folder) / f'{n:04d}.jpg'), np.full((GD.H, GD.W, 3), 128, np.uint8))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pack(name, bake=BAKE): return GD.build(PLAN, bake, 'test-1', T_ / name, ['S1'], painter=Painter())
(T_ / 'src').mkdir(); cv2.imwrite(str(T_ / 'src' / 'panel.png'), np.full((300, 200, 3), 90, np.uint8)); MV = []
for w in 'ab':
    for r in ('front', 'side'): p = T_ / 'src' / f'{w}-{r}.png'; cv2.imwrite(str(p), np.full((64, 64, 3), 40 if w == 'a' else 160, np.uint8))
def jobs(pk, M):
    """the job list of a pack, in the job contract's shape"""
    out = []; ps = sha(T_ / pk / 'guides.json'); ms = sha(T_ / pk / 'movement.json')
    for s in M['shots']:
        for r in s['frame_list']:
            if r['k'] % 2: continue
            for w in r['in_picture']:
                f = T_ / pk / r['files']['actors'][w]; P = r['joints_px'][w]; xs = [q[0] for q in P.values()]; ys = [q[1] for q in P.values()]
                out.append(dict(id=f"{s['id']}:{w}:{r['n']:04d}", shot=s['id'], actor=w, role='character', exposure=[r['n'], r['n'] + 1],
                                guide=dict(file=str(f), sha256=sha(f), pack_sha256=ps, movement_sha256=ms, camera=r['camera'], joints_px=P, bbox=[int(min(xs)) - 20, int(min(ys)) - 20, int(max(xs)) + 20, int(max(ys)) + 20]),
                                source=[dict(panel='p1', role='direct', path=str(T_ / 'src' / 'panel.png'), sha256=sha(T_ / 'src' / 'panel.png'))],
                                model_views=[dict(role=x, path=str(T_ / 'src' / f'{w}-{x}.png'), sha256=sha(T_ / 'src' / f'{w}-{x}.png')) for x in ('front', 'side')], model_status='DRAFT', contact_dependencies=[], group_contact_review=False,
                                outputs=dict(file=f"{s['id']}/{w}/{w}-{r['n']:04d}.png", canvas=[1280, 720], alpha=True, status='NOT DRAWN'), qa=[]))
    return out
M = pack('g'); JB = jobs('g', M); (T_ / 'jobs.jsonl').write_text('\n'.join(json.dumps(j) for j in JB) + '\n'); BY = {j['id']: j for j in JB}

class Draw:
    """a stand-in drawer: reads the pose sheet's request, paints each job's figure in its cell on green, as asked. `fault` gets one thing wrong"""
    def __init__(s, sheets, fault=None, col=(60, 60, 220)): s.S = {x['id'].replace(':', '_'): x for x in sheets}; s.fault = fault; s.calls = 0; s.col = col; s.seen = []; s.tried = {}
    def __call__(s, work, guide_sheet, refs, prompt, size):
        s.calls += 1; S = s.S[Path(work).name]; s.seen.append((S['id'], len(refs), 'faults' in prompt)); s.tried[S['id']] = s.tried.get(S['id'], 0) + 1; assert all(Path(r).is_file() for r in refs); cols, rows, sw, sh_ = AW.LAYOUT[S['n']]; cw, ch = sw // cols, sh_ // rows; x0, y0, x1, y1 = S['window']
        if s.fault == 'nothing': raise RuntimeError('the drawer returned nothing')
        if s.fault == 'shape': sw2, sh2 = 1024, 1024
        else: sw2, sh2 = sw, sh_
        im = np.zeros((sh_, sw, 3), np.uint8); im[:] = (0, 255, 0)
        for k, j in enumerate(S['jobs']):
            if s.fault == 'empty cell' and k == 1: continue
            src = S['jobs'][0] if s.fault == 'frozen' else j; P = {q: [(p[0] - x0) * cw / (x1 - x0), (p[1] - y0) * ch / (y1 - y0)] for q, p in src['guide']['joints_px'].items()}
            if s.fault == 'shifted': P = {q: [p[0] + .42 * cw, p[1]] for q, p in P.items()}
            if s.fault == 'tiny': c = np.mean(list(P.values()), axis=0); P = {q: list(c + (np.array(p) - c) * .35) for q, p in P.items()}
            col = {'tint': (72, 66, 208), 'recolour': (200, 80, 40)}.get(s.fault, s.col) if not S['id'].endswith('0000-0011') else s.col
            if s.fault == 'key shifted' and S['id'].endswith('0000-0011'): P = {q: [p[0] + .42 * cw, p[1]] for q, p in P.items()}
            if s.fault == 'first try shifted' and s.tried[S['id']] == 1: P = {q: [p[0] + .42 * cw, p[1]] for q, p in P.items()}
            f = FA.figure(P, col, cw, ch, scale=cw / (x1 - x0)); r_, c_ = divmod(k, cols); cell = im[r_ * ch:(r_ + 1) * ch, c_ * cw:(c_ + 1) * cw]; cell[f[..., 3] > 0] = f[f[..., 3] > 0][:, :3]
        if (sw2, sh2) != (sw, sh_): im = cv2.resize(im, (sw2, sh2))
        p = Path(work) / 'drawn.png'; cv2.imwrite(str(p), im); return p
SS = AW.sheets(JB); D = Draw(SS)
def go(name, J=JB, drawer=None, **k): d = drawer or Draw(AW.sheets(J)); rep = AW.run(J, T_ / name, drawer=d, drawer_name='stand-in', **k); return rep, d
rep, D = go('o1', cache=T_ / 'cache'); C1 = json.loads((T_ / 'o1' / 'cels.json').read_text())['cels']; files = [(T_ / 'o1' / j['outputs']['file']) for j in JB]
ims = [cv2.imread(str(f), cv2.IMREAD_UNCHANGED) for f in files if f.is_file()]
report('WRK-P1', 'the whole path on the made-up scene: 24 jobs (two actors, twelve exposures each) become 4 sheets of six; each sheet is drawn once; every cel lands in its job\'s file as a 1280 x 720 picture with a clear background, and passes input, shape, paint and registration', rep['jobs'] == 24 and rep['sheets'] == 4 and D.calls == 4 and rep['states'] == {'DRAWN': 24} and len(ims) == 24 and all(i.shape == (720, 1280, 4) and i[..., 3].any() and not i[0, 0, 3] for i in ims) and rep['verdict'] == 'PASS' and all(v(rep['findings'], r) == 'PASS' for r in ('WRK-00', 'WRK-01', 'WRK-02', 'WRK-03')),
       f"{rep['sheets']} sheets, {D.calls} drawer calls, states {rep['states']}, worst registration {max(c['measures']['centre_off_heads'] for c in C1):.2f} head heights")
key = sorted(s_ for s_ in D.seen if s_[0].endswith('0000-0011')); later = sorted(s_ for s_ in D.seen if not s_[0].endswith('0000-0011')); anc = {c['sheet']: c.get('anchor') for c in C1}
report('WRK-P1b', 'key first: the first sheet of each actor is drawn with the model views and the source panel (3 pictures); the later sheet of each actor is also given a cel of that first sheet as the look to match (4 pictures), and its record names the sheet the anchor came from', [s_[1] for s_ in key] == [3, 3] and [s_[1] for s_ in later] == [4, 4] and anc == {'S1:a:0000-0011': None, 'S1:b:0000-0011': None, 'S1:a:0012-0023': 'S1_a_0000-0011', 'S1:b:0012-0023': 'S1_b_0000-0011'} and (T_ / 'o1' / 'work' / 'S1_a_0000-0011' / 'anchor.png').is_file(),
       f"first sheets got {[s_[1] for s_ in key]} pictures, later sheets {[s_[1] for s_ in later]}; anchors {sorted(x for x in anc.values() if x)}")
moved = [np.array(C1[k]['measures']['cel_box'][:2]) for k in range(len(C1)) if C1[k]['actor'] == 'a']; win = {c['sheet']: tuple(c['window']) for c in C1}
report('WRK-P2', 'one window for the whole sheet, so the figure moves across the cells as it moves in the film: the cels of the walking actor are in different places on the canvas, the same places as the guide, and every cel of a sheet shares its window', len({tuple(m) for m in moved}) >= 10 and len(win) == 4 and all(c['measures']['box_iou'] > .6 for c in C1), f"a's cel box starts at x {moved[0][0]} and ends at x {moved[-1][0]}; lowest overlap with the guide {min(c['measures']['box_iou'] for c in C1):.0%}")
rep2, D2 = go('o2', cache=T_ / 'cache'); C2 = json.loads((T_ / 'o2' / 'cels.json').read_text())['cels']
report('WRK-P3', 'the cache: the same jobs again draw nothing, every cel comes from the cache byte for byte, and is checked again all the same', D2.calls == 0 and rep2['states'] == {'CACHED': 24} and rep2['cache_hits'] == 24 and sorted(c['sha256'] for c in C1) == sorted(c['sha256'] for c in C2) and v(rep2['findings'], 'WRK-03') == 'PASS', f"{D2.calls} drawer calls, {rep2['cache_hits']} cache hits, {rep2['seconds']['wall']} s against {rep['seconds']['wall']} s")
old = AW.REG, AW.RULES; AW.RULES = 'work-test'; AW.REG = 0.45; rep2b, D2b = go('o2b', cache=T_ / 'cache'); AW.REG, AW.RULES = old
report('WRK-P3b', 'a change to the cutting and checking rules costs no drawing: with another rules version and a tighter registration limit the kept pictures are cut and checked again, and nothing is sent to the drawer', D2b.calls == 0 and rep2b['states'] == {'CACHED': 24} and rep2b['rules'] == 'work-test', f"{D2b.calls} drawer calls under rules {rep2b['rules']}, states {rep2b['states']}")
# one actor's guide changes: only that actor's sheets are drawn again
FR2 = copy.deepcopy(FR)
for f in FR2: f['J']['b'] = person(1.2, .4, lean=.3 * f['n'] / (N - 1) + .08)
B2 = T_ / 'bake2.json'; B2.write_text(json.dumps(dict(fps=24, frames=FR2, h=dict(a=1.75, b=1.75), hair=dict(a=0, b=0), places=[], stones={}))); M2 = pack('g2', B2); JB2 = jobs('g2', M2)
same_a = all(x['guide']['sha256'] == y['guide']['sha256'] for x, y in zip(JB, JB2) if x['actor'] == 'a')
JB2k = [dict(j, guide=dict(j['guide'], pack_sha256=BY[j['id']]['guide']['pack_sha256'], movement_sha256=BY[j['id']]['guide']['movement_sha256'], file=BY[j['id']]['guide']['file'])) if j['actor'] == 'a' else j for j in JB2]      # a's jobs still name the first pack, as an unchanged actor's would
rep3, D3 = go('o3', J=JB2k, cache=T_ / 'cache')
report('WRK-P4', 'a change to one actor invalidates that actor only: b\'s guide moves, a\'s does not. a\'s 12 cels come from the cache (its anchor is the same cel, byte for byte), b\'s 12 are drawn again on 2 sheets', same_a and D3.calls == 2 and rep3['states'] == {'CACHED': 12, 'DRAWN': 12} and all(s_[0].startswith('S1:b') for s_ in D3.seen), f"{D3.calls} drawer calls ({', '.join(s_[0] for s_ in D3.seen)}), states {rep3['states']}")
# ---- inputs that are not what the job says
def with_(i, fn): J = copy.deepcopy(JB); fn(next(j for j in J if j['id'] == i)); return J
def stale_guide(j): j['guide']['sha256'] = '0' * 64
def other_pack(j): j['guide']['pack_sha256'] = '1' * 64
def no_model(j): j['model_views'] = []
def lost_source(j): j['source'][0]['path'] = str(T_ / 'src' / 'gone.png')
def wrong_canvas(j): j['outputs']['canvas'] = [1920, 1080]
got = {}
for nm, fn in (('stale guide hash', stale_guide), ('another pack', other_pack), ('no model view', no_model), ('source not on disk', lost_source), ('wrong canvas', wrong_canvas)):
    r_, d_ = go('n1' + nm.replace(' ', ''), J=with_('S1:a:0004', fn)); n_ref = sum(1 for c in json.loads((T_ / ('n1' + nm.replace(' ', '')) / 'cels.json').read_text())['cels'] if c['state'] == 'REFUSED')
    got[nm] = (v(r_['findings'], 'WRK-00', 'S1:a:0004'), d_.calls, n_ref, r_['states'].get('NOT DRAWN', 0), any((T_ / ('n1' + nm.replace(' ', '')) / 'S1' / 'a' / f'a-{n:04d}.png').is_file() for n in range(0, 12, 2)))
report('WRK-N1', 'INPUTS, one at a time on one job: a guide hash that is not the file, a pack that is not the guide\'s, no model view, a source picture not on disk, the wrong canvas. The job is refused before anything is drawn; its sheet is not drawn (the five other jobs on it are NOT DRAWN, not failed); the other three sheets are drawn, the actor\'s second sheet standing in as the key; no cel of the refused sheet exists', all(g == ('FAIL', 3, 1, 5, False) for g in got.values()), ', '.join(f'{k}: {g[0]}, {g[1]} calls' for k, g in got.items()))
# ---- pictures that are not what was asked
def bad(nm, fault, tries=1): r_, d_ = go('n2' + nm, drawer=Draw(SS, fault), tries=tries); return r_, d_, json.loads((T_ / ('n2' + nm) / 'cels.json').read_text())['cels']
r_, d_, c_ = bad('nothing', 'nothing')
report('WRK-N2', 'the drawer returns nothing: every job is FAILED, no cel exists, the run fails', r_['states'] == {'FAILED': 24} and r_['verdict'] == 'FAIL' and not (T_ / 'n2nothing' / 'S1').exists(), said(r_['findings'], 'WRK-01'))
r_, d_, c_ = bad('shape', 'shape')
report('WRK-N3', 'the drawer returns a square picture where the sheet is 3 to 2: refused, not stretched to fit', r_['states'] == {'FAILED': 24} and v(r_['findings'], 'WRK-01') == 'FAIL', said(r_['findings'], 'WRK-01'))
r_, d_, c_ = bad('empty', 'empty cell'); emp = [c for c in c_ if c['state'] == 'REJECTED']
report('WRK-N4', 'one cell of each sheet is left empty: that cel is rejected and goes to rejected/, never into the layer folder; the other five of the sheet are kept; an incomplete sheet is not cached', len(emp) == 4 and all(c['file'].startswith('rejected/') for c in emp) and r_['states'] == {'DRAWN': 20, 'REJECTED': 4} and not (T_ / 'n2empty' / 'S1' / 'a' / 'a-0002.png').exists() and r_['verdict'] == 'FAIL', said(r_['findings'], 'WRK-02'))
r_, d_, c_ = bad('shifted', 'shifted')
report('WRK-N5', 'every figure is drawn 42% of a cell to the side of its mannequin: not registered, all rejected', r_['states'] == {'REJECTED': 24} and v(r_['findings'], 'WRK-03') == 'FAIL', said(r_['findings'], 'WRK-03'))
r_, d_, c_ = bad('tiny', 'tiny')
report('WRK-N6', 'every figure is drawn at a third of the size: rejected on size', r_['states'] == {'REJECTED': 24} and v(r_['findings'], 'WRK-03') == 'FAIL', said(r_['findings'], 'WRK-03'))
r_, d_, c_ = bad('frozen', 'frozen'); a_rej = sum(1 for c in c_ if c['actor'] == 'a' and c['state'] == 'REJECTED'); b_rej = sum(1 for c in c_ if c['actor'] == 'b' and c['state'] == 'REJECTED')
report('WRK-N7', 'the same pose in every cell (the first one): the walking actor\'s later cels are away from their guides and are rejected. The leaning actor moves less than the silhouette limits can see, and is NOT caught here: that is what the per-actor gate on observed landmarks is for', a_rej >= 4 and b_rej == 0, f"a: {a_rej} of 12 rejected; b: {b_rej} of 12 rejected (expected: none, see finish/art_actors.py)")
r_, d_, c_ = bad('retry', 'first try shifted', tries=2)
report('WRK-P5', 'a second try: the first sheet comes back shifted, the worker asks again naming the faults, the second is right and is the one kept', r_['states'] == {'DRAWN': 24} and d_.calls == 8 and all(c['attempt'] == 2 for c in c_) and any(s_[2] for s_ in d_.seen) and r_['verdict'] == 'PASS', f"{d_.calls} calls for 4 sheets, kept attempt {c_[0]['attempt']}")
r_, d_, c_ = bad('keyshift', 'key shifted'); refs_later = sorted(x[1] for x in d_.seen if not x[0].endswith('0000-0011'))
report('WRK-N8', 'the key sheet of each actor comes back shifted and is rejected: no rejected cel is ever used as the look to match. The next sheet is drawn as the key, without an anchor, and is kept', r_['states'] == {'DRAWN': 12, 'REJECTED': 12} and refs_later == [3, 3] and all(c.get('anchor') is None for c in c_) and not list((T_ / 'n2keyshift').glob('work/*0000-0011/anchor.png')) and len(list((T_ / 'n2keyshift').glob('work/*0012-0023/anchor.png'))) == 2 and r_['verdict'] == 'FAIL',
       f"states {r_['states']}; the later sheets got {refs_later} reference pictures (3 = no anchor)")
def mean_of(folder, c): im = cv2.imread(str(Path(folder) / c['file']), cv2.IMREAD_UNCHANGED); return im[im[..., 3] > 0][:, :3].mean(0)
r_, d_, c_ = bad('tint', 'tint'); k0 = mean_of(T_ / 'n2tint', next(c for c in c_ if c['sheet'].endswith('a:0000-0011'))); gap = max(float(np.abs(mean_of(T_ / 'n2tint', c) - k0).max()) for c in c_ if c['actor'] == 'a' and c['sheet'].endswith('0012-0023')); offs = sorted({c['measures']['colour_off'] for c in c_ if c['sheet'].endswith('0012-0023')})
r2, d2, c2 = bad('recolour', 'recolour')
report('WRK-P10', 'COLOUR between sheets drawn apart: the later sheets come back a little off the key sheet\'s colour; each cel is evened to the anchor (tone only) and the difference it had is on record. A later sheet in another colour altogether is evened by the limit only and goes to a person: the worker does not repaint a drawing', r_['states'] == {'DRAWN': 24} and v(r_['findings'], 'WRK-04') == 'PASS' and gap < 6 and offs[0] > 3 and v(r2['findings'], 'WRK-04') == 'NEEDS REVIEW' and r2['states'] == {'DRAWN': 24},
       f"a little off: {offs[0]} to {offs[-1]} Lab units before, largest channel difference from the key cel after {gap:.1f} of 255; another colour: {said(r2['findings'], 'WRK-04')}")
# ---- sheet shapes
def scene(dist, n=8):
    F_ = [dict(t=i / 24, n=i, what='', eye=[0, 1.0, -dist], look=[0, 1.0, 0], fov=50, roll=0, J={'a': person(.02 * i, 0, arm=.02 * i)}, st={}) for i in range(n)]
    b = T_ / f'bk{dist}.json'; b.write_text(json.dumps(dict(fps=24, frames=F_, h=dict(a=1.75), hair=dict(a=0), places=[], stones={}))); pl = T_ / f'pl{dist}.py'; pl.write_text("SHOTS=[dict(id='S1',t=(0.0,8/24),panel='new',beat='x',meet=[])]\n")
    Mx = GD.build(pl, b, 'test-1', T_ / f'gk{dist}', ['S1'], painter=Painter()); return jobs(f'gk{dist}', Mx)
shapes = {d: AW.sheets(scene(d)) for d in (9, 3.2, 1.2)}
report('WRK-P6', 'the sheet fits the figure: a small figure goes six to a sheet (a cell is never smaller than the figure plays), a tall one two upright cells, a figure that fills the frame one wide cell; the window keeps the cell\'s shape', [s_[0]['n'] for s_ in shapes.values()] == [6, 2, 1] and all(abs((s_[0]['window'][2] - s_[0]['window'][0]) / (s_[0]['window'][3] - s_[0]['window'][1]) - (AW.LAYOUT[s_[0]['n']][2] / AW.LAYOUT[s_[0]['n']][0]) / (AW.LAYOUT[s_[0]['n']][3] / AW.LAYOUT[s_[0]['n']][1])) < .02 for s_ in shapes.values()),
       '; '.join(f"camera at {d} m: {len(s_)} sheet(s) of {s_[0]['n']}, window {s_[0]['window'][2] - s_[0]['window'][0]} x {s_[0]['window'][3] - s_[0]['window'][1]}" for d, s_ in shapes.items()))
k1 = AW.key_of(SS[0], 'stand-in'); S_b = copy.deepcopy(SS[0]); S_b['jobs'][2]['guide']['sha256'] = 'f' * 64; S_c = copy.deepcopy(SS[0]); S_c['jobs'][0]['model_views'][0]['sha256'] = 'e' * 64; S_d = copy.deepcopy(SS[0]); S_d['jobs'][0]['source'][0]['sha256'] = 'd' * 64
report('WRK-P7', 'the cache key is everything that decides the drawing: the same sheet gives the same key; a different guide, model view, source picture, drawer or anchor each give another', k1 == AW.key_of(copy.deepcopy(SS[0]), 'stand-in') and len({k1, AW.key_of(S_b, 'stand-in'), AW.key_of(S_c, 'stand-in'), AW.key_of(S_d, 'stand-in'), AW.key_of(SS[0], 'codex'), AW.key_of(SS[0], 'stand-in', 'a' * 64)}) == 6, f"key {k1[:12]}; five changes (the fifth: another anchor), five other keys")
g = np.zeros((100, 100, 3), np.uint8); g[:] = (20, 240, 30); cv2.circle(g, (50, 50), 20, (40, 40, 200), -1); g[5:7, 5:7] = (0, 0, 0); kk = AW.keyed(g)
report('WRK-P8', 'keying: a near-green background that is not exactly (0, 255, 0) is cleared, the figure is kept whole, a two-pixel speck is dropped, and the edge of the figure carries no green', kk[..., 3][50, 50] == 255 and kk[..., 3][10, 10] == 0 and kk[..., 3][5, 5] == 0 and abs(int((kk[..., 3] > 0).sum()) - 1257) < 60 and int(kk[kk[..., 3] > 0][:, 1].max()) <= 60, f"{int((kk[..., 3] > 0).sum())} px kept of a disc of about 1257")
# ---- the worker's cels through the per-actor gate, with observations read off the paint by this test (not by the worker)
def observe(folder, cels, B):
    recs = []
    for c in cels:
        if c['state'] not in ('DRAWN', 'CACHED'): continue
        j = BY[c['job']]; im = cv2.imread(str(Path(folder) / c['file']), cv2.IMREAD_UNCHANGED); a = im[..., 3] > 0; ys, xs = np.nonzero(a); top = ys.min(); hx = xs[ys <= top + 30].mean()
        recs.append(dict(shot=j['shot'], exposure=j['exposure'], members=[j['actor']], cel=dict(path=c['file'], sha256=c['sha256'], canvas_px=[1280, 720]), actors=[dict(actor_id=j['actor'], landmarks=[dict(id='head_center', xy=[float(hx), float(top + 15)], visibility='visible', method='independent_observer', uncertainty_px=6)])]))
    return dict(records=recs)
Mg = M; Bk = json.loads(BAKE.read_text()); LEDG = AA.ledger(JB)
Fg = AA.check(Mg, Bk, observe(T_ / 'o1', C1, Bk), T_ / 'o1', expected=LEDG); rz, dz, cz = bad('frozen2', 'frozen'); Fz = AA.check(Mg, Bk, observe(T_ / 'n2frozen2', cz, Bk), T_ / 'n2frozen2', expected=LEDG)
report('WRK-P9', 'handing over to the per-actor gate: the job list is the ledger the gate uses of who is drawn on which frames (every job observed, nothing else). On the good run both actors pass motion from heads read off the paint; on the frozen run the leaning actor, whom the worker\'s silhouette check let through, fails there. The two checks are meant to be used together', AA.worst([f['verdict'] for f in Fg if f['rule'] == 'ART-04']) == 'PASS' and AA.worst([f['verdict'] for f in Fg if f['rule'] == 'ART-07']) == 'PASS' and next(f['verdict'] for f in Fz if f['rule'] == 'ART-04' and f['who'] == 'b') == 'FAIL',
       f"good run ART-04: {AA.worst([f['verdict'] for f in Fg if f['rule'] == 'ART-04'])}; frozen run, b: {next(f['observed'] for f in Fz if f['rule'] == 'ART-04' and f['who'] == 'b')[:150]}")
# ---- command line and report
r1 = subprocess.run([sys.executable, str(R / 'finish' / 'art_worker.py'), str(T_ / 'jobs.jsonl'), str(T_ / 'cli'), '--shots', 'S1', '--actors', 'a', '--dry'], capture_output=True, text=True)
r2 = subprocess.run([sys.executable, str(R / 'finish' / 'art_worker.py'), str(T_ / 'jobs.jsonl'), str(T_ / 'cli2'), '--shots', 'ZZ'], capture_output=True, text=True)
W_ = json.loads((T_ / 'o1' / 'worker-report.json').read_text())
report('WRK-CLI', 'the command: a dry run prepares the pose sheets and the request and draws nothing (exit 0); a selection that matches no job exits with an error; the report states times per stage, drawer calls, cache hits, peak memory and cels per hour, and calls everything a draft', r1.returncode == 0 and (T_ / 'cli' / 'work' / 'S1_a_0000-0011' / 'guide-sheet.png').is_file() and (T_ / 'cli' / 'work' / 'S1_a_0000-0011' / 'request.txt').is_file() and not (T_ / 'cli' / 'S1').exists() and r2.returncode != 0 and all(k in W_ for k in ('seconds', 'drawer_calls', 'cache_hits', 'peak_memory_mb', 'throughput')) and 'DRAFT' in W_['status'],
       f"dry exit {r1.returncode}, no match exit {r2.returncode}; report: {W_['seconds']}, {W_['peak_memory_mb']} MB, {W_['throughput']['cels_per_hour']} cels an hour with the stand-in")
bad_ = [o for o in OUT if o['state'] != 'ok']; print(f"\nM10 DRAWING WORKER: {len(OUT) - len(bad_)} of {len(OUT)} tests pass" + ('' if not bad_ else '  FAILED: ' + ', '.join(o['id'] for o in bad_)))
if len(sys.argv) > 1: Path(sys.argv[1]).parent.mkdir(parents=True, exist_ok=True); Path(sys.argv[1]).write_text(json.dumps(dict(suite='M10 drawing worker', rules=AW.RULES, passed=len(OUT) - len(bad_), of=len(OUT), tests=OUT), indent=1))
shutil.rmtree(T_, ignore_errors=True); sys.exit(1 if bad_ else 0)
