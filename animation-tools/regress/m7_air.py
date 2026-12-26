"""M7 AIR SUITE: one air for everything (world/air.py, rules air-3; World.field with shelter; hair in the bake from the world's own field).
  python3 regress/m7_air.py [OUT.json]
A made-up yard with one gust: hair, a sash, a branch with a leaf, dust on the ground, a set paving stone, and the same hair in the lee of a wall.
Then each fault, one at a time, put into the tracks by hand. Then the real sample scene: how far its hair's own wind is from the world's field
now, and that the switch (HAIR_AIR in the scene file) removes the gap and moves nobody's body. Exit 0 only when every test passes."""
import sys, json, copy, math, shutil, tempfile, subprocess
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'world'), str(R / 'gates'), str(R / 'grey3d')]
import engine, air, cam as CAM, planfile
V = engine.V; T_ = Path(tempfile.mkdtemp(prefix='m7-')); OUT = []
def report(i, name, ok, detail): OUT.append(dict(id=i, name=name, state='ok' if ok else 'FAIL', detail=detail)); print(('ok   ' if ok else 'FAIL ') + f'{i:9}{name}  |  {detail}', flush=True)
def v(F, rule, ent=None):
    G = [f for f in F if f['rule'] == rule and (ent is None or f['entity'] == ent)]; return air.verdict(G) if G else 'absent'
def said(F, rule, ent): return next((f['observed'] for f in F if f['rule'] == rule and f['entity'] == ent), '')
GUST = [[0, 0], [1, 0], [1.6, 8], [3.5, 8], [4.2, 0], [12, 0]]
def world(strength=GUST, shelter=True): return engine.World(dict(laws=dict(gravity=9.81, shelter=shelter), places=[dict(id='wall', kind='wall', foot=[-20, -1, -19.6, 5], h=3)], entities=[], forces=[dict(id='gust', kind='wind', dir=[1, 0, 0], strength=strength)], events=[], shots=[dict(t0=0, t1=12)], lights=[]))
def things(): return [air.entity('hair', 'hair', 'root', (2, 1.6, 0), length=.5, stiff=0., mass=.05, drag=.3), air.entity('sash', 'cloth', 'root', (3, 1.2, 1), length=.7, stiff=.02, mass=.1, drag=.8),
                     air.entity('branch', 'plant', 'stem', (6, 0, 2), height=3, hz=1.2, damp=.2, mass=5, drag=17.3, stiff=1, leaf=dict(release=6)), air.entity('dust', 'dust', 'ground', (4, 0, 3), lift=3, rate=10, mass=1e-6, drag=4e-6, stiff=0),
                     air.entity('paving', 'stone', 'rigid', (5, 0, 0)), air.entity('hair lee', 'hair', 'root', (-18, 1.6, 2), length=.5, stiff=0., mass=.05, drag=.3, peer='hair')]
W = world(); E = things(); T = air.simulate(W, E, 0, 10); F = air.check(W, E, T, 0, t1=10)
movers = ('hair', 'sash', 'branch', 'dust'); on = {e['id']: air.onset(W, e, T, 0) for e in E if e['id'] in ('hair', 'sash', 'branch')}
report('AIR-P1', 'one gust, four kinds of thing in the open: each moves, each the way the air goes, none before the air does, each comes back or settles when it stops', all(v(F, r, m) == 'PASS' for r in ('AIR-02', 'AIR-03', 'AIR-06') for m in movers), '; '.join(f"{m}: {said(F, 'AIR-02', m).split('; ')[1]}, {said(F, 'AIR-03', m)}" for m in movers))
report('AIR-P2', 'each answers as what it is, not all at once: the branch, the sash and the hair begin at different moments, and the leaf lets go of the branch only when the air is strong enough', len(set(on.values())) == 3 and all(x is not None and x > 0 for x in on.values()) and T['branch']['loose'][24] == 0 and T['branch']['loose'][-1] == 1 and T['branch']['points'][-1][2][1] < .01, 'begin after the air does by: ' + ', '.join(f'{k} {x:.2f} s' for k, x in sorted(on.items(), key=lambda q: q[1])) + f"; the leaf is on the branch at 1.0 s, loose by the end and on the ground {T['branch']['points'][-1][2][0] - 6:.1f} m downwind")
report('AIR-P3', 'what is fixed stays fixed: the hair and sash stay on their anchors in every frame and never stretch, the set paving stone does not move at all', all(v(F, 'AIR-05', m) == 'PASS' for m in ('hair', 'sash', 'branch', 'hair lee')) and v(F, 'AIR-04', 'paving') == 'PASS', f"hair: {said(F, 'AIR-05', 'hair')}; paving: {said(F, 'AIR-04', 'paving')}")
report('AIR-P4', 'shelter is real: the same hair 1.6 m behind a wall, in the same gust, moves a fraction of what it does in the open', v(F, 'AIR-04', 'hair lee') == 'PASS', said(F, 'AIR-04', 'hair lee'))
W0 = world([[0, 0], [12, 0]]); T0 = air.simulate(W0, E, 0, 10); F0 = air.check(W0, E, T0, 0, t1=10)
report('AIR-P5', 'no wind, no motion: with the air still for ten seconds nothing travels, no grain is lifted, the leaf stays on the branch, and nothing is failed for not answering', air.verdict(F0) == 'PASS' and all(v(F0, 'AIR-07', e['id']) == 'PASS' for e in E if e['attach'] != 'rigid') and v(F0, 'AIR-04', 'paving') == 'PASS' and v(F0, 'AIR-02') == 'absent' and T0['dust']['lifted'][-1] == 0 and T0['branch']['loose'][-1] == 0, f"verdict {air.verdict(F0)}; hair: {said(F0, 'AIR-07', 'hair')}; dust: {said(F0, 'AIR-07', 'dust')}")
def faulty(fn): t = copy.deepcopy(T); fn(t); return air.check(W, E, t, 0, t1=10)
def freeze(t): t['hair']['points'] = [copy.deepcopy(t['hair']['points'][0]) for _ in t['hair']['points']]
Ff = faulty(freeze); Er = [dict(e, reason='tied down under a hood') if e['id'] == 'hair' else e for e in E]; tf = copy.deepcopy(T); freeze(tf); Fr = air.check(W, Er, tf, 0, t1=10)
report('AIR-N1', 'a thing in the wind that does not move fails; with a stated physical reason it goes to a person, it never passes by itself', v(Ff, 'AIR-02', 'hair') == 'FAIL' and v(Fr, 'AIR-02', 'hair') == 'NEEDS REVIEW', f"no reason: {v(Ff, 'AIR-02', 'hair')} | {said(Ff, 'AIR-02', 'hair')}; with a reason: {v(Fr, 'AIR-02', 'hair')}")
def against(t):
    for P in t['sash']['points']: P[1][0] = 2 * P[0][0] - P[1][0]
Fa = faulty(against)
report('AIR-N2', 'nothing picks a direction of its own: a sash that streams against the wind fails', v(Fa, 'AIR-03', 'sash') == 'FAIL', f"AIR-03 {v(Fa, 'AIR-03', 'sash')} | {said(Fa, 'AIR-03', 'sash')}")
def sway_in_calm(t):
    for k, P in enumerate(t['hair']['points'][:24]): P[1][0] += .03 * math.sin(k * .8)
Fc = faulty(sway_in_calm)
report('AIR-N3', 'motion added just to have motion fails: hair that sways 3 cm while the air is still', v(Fc, 'AIR-07', 'hair') == 'FAIL', f"AIR-07 {v(Fc, 'AIR-07', 'hair')} | {said(Fc, 'AIR-07', 'hair')}")
def early(t): t['branch']['points'] = t['branch']['points'][14:] + [copy.deepcopy(t['branch']['points'][-1]) for _ in range(14)]
Fe = faulty(early)
report('AIR-N4', 'effect does not come before cause: a branch that starts to bend 0.6 s before the gust reaches it fails', v(Fe, 'AIR-06', 'branch') == 'FAIL' or v(Fe, 'AIR-07', 'branch') == 'FAIL', f"AIR-06 {v(Fe, 'AIR-06', 'branch')}, AIR-07 {v(Fe, 'AIR-07', 'branch')} | {said(Fe, 'AIR-06', 'branch') or said(Fe, 'AIR-07', 'branch')}")
def stuck(t):
    for k in range(60, len(t['hair']['points'])): t['hair']['points'][k] = copy.deepcopy(t['hair']['points'][60])
Fs = faulty(stuck)
report('AIR-N5', 'when the air stops, a thing does not stay blown: hair left streaming four seconds after the gust fails', v(Fs, 'AIR-06', 'hair') == 'FAIL', f"AIR-06 {v(Fs, 'AIR-06', 'hair')} | {said(Fs, 'AIR-06', 'hair')}")
def torn(t): t['hair']['points'][50][0][0] += .05
Ft = faulty(torn)
report('AIR-N6', 'roots stay rooted: hair whose root leaves the head by 5 cm on one frame fails', v(Ft, 'AIR-05', 'hair') == 'FAIL', f"AIR-05 {v(Ft, 'AIR-05', 'hair')} | {said(Ft, 'AIR-05', 'hair')}")
def pushed(t):
    for P in t['paving']['points'][40:]: P[0][0] += .01
def open_air(t): t['hair lee']['points'] = [[[p[0] - 20, p[1], p[2] + 2] for p in P] for P in t['hair']['points']]
Fp = faulty(pushed); Fo = faulty(open_air)
report('AIR-N7', 'the rigid and the sheltered are held to it too: a set stone that shifts 1 cm fails, and hair behind the wall that streams as if in the open fails', v(Fp, 'AIR-04', 'paving') == 'FAIL' and v(Fo, 'AIR-04', 'hair lee') == 'FAIL', f"stone: {said(Fp, 'AIR-04', 'paving')}; hair in the lee: {said(Fo, 'AIR-04', 'hair lee')[-70:]}")
def reset_at_cut(t):
    k = 70; t['dust']['points'][k:] = [P[-3:] for P in t['dust']['points'][k:]]; t['dust']['lifted'][k:] = [3] * len(t['dust']['lifted'][k:])
Fx = faulty(reset_at_cut); cont = max(float(np.linalg.norm(np.array(b) - np.array(a))) * 24 for A, B in zip(T['dust']['points'], T['dust']['points'][1:]) for a, b in zip(A, B))
report('AIR-N8', 'a cut is a camera matter, not a world matter: the simulation takes no camera at all, the dust of the gust is followed grain by grain to the ground, and a track in which the dust is started again (as at a cut) fails', 'cam' not in air.simulate.__code__.co_varnames and v(F, 'AIR-08', 'dust') == 'PASS' and v(Fx, 'AIR-08', 'dust') == 'FAIL', f"{T['dust']['lifted'][-1]} grains lifted, fastest grain {cont:.1f} m/s between frames; restarted track: {said(Fx, 'AIR-08', 'dust')}")
Eu = [dict(e, mass=None, stiff=None) if e['id'] == 'sash' else e for e in E] + [air.entity('banner', 'silk', 'root', (0, 2, 0), length=1)]; Fu = air.check(W, Eu, dict(T, banner=T['sash']), 0, t1=10); Fd = air.check(W, E + [air.entity('hair', 'hair', 'root', (9, 1, 9), length=.3)], T, 0, t1=10)
report('AIR-N9', 'what is not known is said, not guessed: a sash of unknown mass and stiffness is for a person; an unknown material fails; two things with one id fail', v(Fu, 'AIR-01', 'sash') == 'NEEDS REVIEW' and v(Fu, 'AIR-01', 'banner') == 'FAIL' and v(Fd, 'AIR-01', 'hair') == 'FAIL', f"sash: {said(Fu, 'AIR-01', 'sash')}; banner: {said(Fu, 'AIR-01', 'banner')}; twin id: {v(Fd, 'AIR-01', 'hair')}")
# ---- Dot's three cases of 26 Dec 14:46 (air-2)
def sash(i, mass, drag, at=(3, 1.2, 1)): return air.entity(i, 'cloth', 'root', at, length=.7, stiff=.02, mass=mass, drag=drag)
Em = [sash('light', .1, 1.), sash('heavy', 10., .01), sash('same area, 1 kg', 1., 1.), sash('same area, 4 kg', 4., 1.), sash('twin ratio', .2, 2.)]; Tm = air.simulate(W, Em, 0, 10); Fm = air.check(W, Em, Tm, 0, t1=10)
far = {e['id']: max(float(np.linalg.norm((np.array(P[1]) - np.array(Tm[e['id']]['points'][0][1]))[[0, 2]])) for P in Tm[e['id']]['points']) for e in Em}
report('AIR-N10', "KNOWN FAULT, found by Dot on 26 Dec: mass and drag were written in the record and ignored, so a 0.1 kg sash and a 10 kg one of a hundredth the drag moved as one. Now the light one streams and the heavy one barely stirs (and is failed for not answering unless its record says why); of two with the same drag the lighter goes further; two with the same drag for their mass move alike", far['light'] > 20 * far['heavy'] and far['same area, 1 kg'] > 1.5 * far['same area, 4 kg'] and abs(far['light'] - far['twin ratio']) < 1e-9 and v(Fm, 'AIR-02', 'light') == 'PASS' and v(Fm, 'AIR-02', 'heavy') == 'FAIL', '; '.join(f"{k}: {x * 100:.1f} cm" for k, x in far.items()) + f"; heavy: AIR-02 {v(Fm, 'AIR-02', 'heavy')}; {said(Fm, 'AIR-01', 'light')}")
Eb = [dict(E[0], id='no mass', mass=0), dict(E[0], id='minus drag', drag=-1), dict(E[0], id='nan mass', mass=float('nan')), dict(E[0], id='stiff 3', stiff=3)]; Fb = air.check(W, Eb, {e['id']: T['hair'] for e in Eb}, 0, t1=10)
report('AIR-N11', 'numbers in a record are checked before they are used: a mass of zero, a drag below zero, a mass that is not a number and a stiffness of 3 each fail the record, and nothing more is claimed about that thing', all(v(Fb, 'AIR-01', e['id']) == 'FAIL' for e in Eb) and not any(f['rule'] not in ('AIR-01',) for f in Fb), '; '.join(f"{e['id']}: {said(Fb, 'AIR-01', e['id'])}" for e in Eb))
def lifted(t):
    for P in t['paving']['points'][40:]: P[0][1] += .05
Fl = faulty(lifted); F0l = air.check(W0, E, (lambda t: (lifted(t), t)[1])(copy.deepcopy(T0)), 0, t1=10)
report('AIR-N12', 'KNOWN FAULT, found by Dot on 26 Dec: a set paving stone raised 5 cm from frame 40 passed, because only sideways travel was measured. Now a rigid thing is held in every direction on every frame, in a gust and in still air alike', v(Fl, 'AIR-04', 'paving') == 'FAIL' and v(F0l, 'AIR-04', 'paving') == 'FAIL' and v(F0, 'AIR-04', 'paving') == 'PASS', f"in the gust: {said(Fl, 'AIR-04', 'paving')}; in still air: {said(F0l, 'AIR-04', 'paving')}; untouched: {said(F0, 'AIR-04', 'paving')}")
def cut(t, who, keep): t[who] = dict(t[who], points=t[who]['points'][:keep], lifted=t[who]['lifted'][:keep], loose=t[who]['loose'][:keep])
def one_frame(t): cut(t, 'sash', 1)
def second_short(t): cut(t, 'hair', 100)
def gone(t): del t['sash']
def extra(t): t['banner'] = copy.deepcopy(t['sash'])
def nan(t): t['hair']['points'][30][1][0] = float('nan')
def shape(t): t['hair']['points'][30] = t['hair']['points'][30][:1]
cases = dict(one_frame=('sash', one_frame), second_short=('hair', second_short), gone=('sash', gone), extra=('banner', extra), nan=('hair', nan), shape=('hair', shape)); got = {}
for k, (who, fn) in cases.items():
    try: Fx_ = faulty(fn); got[k] = (v(Fx_, 'AIR-00', who), [f['rule'] for f in Fx_ if f['entity'] == who and f['rule'] not in ('AIR-00', 'AIR-01')], said(Fx_, 'AIR-00', who))
    except Exception as x: got[k] = ('CRASH ' + type(x).__name__, [], str(x)[:60])
solo = air.check(W, [E[1]], {'sash': dict(T['sash'], points=T['sash']['points'][:1])}, 0, t1=10); norange = air.check(W, E, T, 0)
report('AIR-N13', "KNOWN FAULT, found by Dot on 26 Dec: a sash track cut to its first frame passed (the number of frames was read off the track itself), a missing track and a short second track crashed. Now the caller states the range, and a short, missing, extra, misshapen or not-a-number track is a FAIL for that thing with nothing else claimed about it; no range given is a FAIL of the whole check", all(g[0] == 'FAIL' and not g[1] for g in got.values()) and v(solo, 'AIR-00', 'sash') == 'FAIL' and len(solo) == 2 and air.verdict(norange) == 'FAIL' and len(norange) == 1 and all(v(F, 'AIR-00', e['id']) == 'PASS' for e in E), '; '.join(f"{k}: {g[0]} ({g[2][:58]})" for k, g in got.items()) + f"; the one sash alone, one frame: {v(solo, 'AIR-00', 'sash')}; no range: {norange[0]['observed'][:60]}")
# ---- Dot's case of 26 Dec 15:31 (air-3): a loose leaf whose record says it has no drag
def wind(strength): return engine.World(dict(laws=dict(gravity=9.81, shelter=False), places=[], entities=[], forces=[dict(id='w', kind='wind', dir=[1, 0, 0], strength=strength)], events=[], shots=[dict(t0=0, t1=12)], lights=[]))
Wc = wind([[0, 8], [12, 8]]); Wq = wind([[0, 0], [12, 0]]); nd = air.entity('leaf, no drag', 'leaf', 'free', (0, 20, 0), mass=.1, drag=0., stiff=0.); dr = air.entity('leaf, drag', 'leaf', 'free', (0, 20, 0), mass=.001, drag=.004, stiff=0.)
Tn = air.simulate(Wc, [nd], 0, 2); Fn_ = air.check(Wc, [nd], Tn, 0, t1=2); xn = Tn[nd['id']]['points'][-1][0][0]; yn = Tn[nd['id']]['points'][-1][0][1]
Td = air.simulate(Wc, [dr], 0, 2); xd = Td[dr['id']]['points'][-1][0][0]; Fforged = air.check(Wc, [nd], {nd['id']: Td[dr['id']]}, 0, t1=2); Fd_ = air.check(Wc, [dr], Td, 0, t1=2)
report('AIR-N14', "KNOWN FAULT, found by Dot on 26 Dec: a loose leaf of 0.1 kg with drag 0, let go at 20 m in a steady wind, was carried 7.5 m downwind in 2 s and passed, though its own record gives the air no hold on it. Now it falls straight (free fall, 19.6 m in 2 s) and passes for not being carried; the track of a leaf that IS carried, handed in under the no-drag record, fails; a leaf with drag is carried and passes", abs(xn) < 1e-6 and abs((20 - yn) - 19.62) < .05 and v(Fn_, 'AIR-02', nd['id']) == 'PASS' and air.verdict(Fn_) != 'FAIL' and v(Fforged, 'AIR-02', nd['id']) == 'FAIL' and xd > 1 and v(Fd_, 'AIR-02', dr['id']) == 'PASS' and v(Fd_, 'AIR-03', dr['id']) == 'PASS',
       f"no drag: x {xn:.3f} m, fell {20 - yn:.2f} m, {said(Fn_, 'AIR-02', nd['id'])[:80]} ;; carried track under that record: {said(Fforged, 'AIR-02', nd['id'])[:110]} ;; with drag: x {xd:.2f} m")
hi = air.entity('leaf, no drag', 'leaf', 'free', (0, 5, 0), mass=.1, drag=0., stiff=0.); Tq = air.simulate(Wq, [hi], 0, .6); Fq = air.check(Wq, [hi], Tq, 0, t1=.6); fell = 5 - Tq[hi['id']]['points'][-1][0][1]
hd = air.entity('leaf, drag', 'leaf', 'free', (0, 5, 0), mass=.001, drag=.004, stiff=0.); Tqd = air.simulate(Wq, [hd], 0, 2); Fqd = air.check(Wq, [hd], Tqd, 0, t1=2)
def up(t):
    for k, P in enumerate(t[hi['id']]['points']): P[0][1] = 5 + .02 * k
def side(t):
    for k, P in enumerate(t[hi['id']]['points']): P[0][0] += .01 * k
def plunge(t):
    for k, P in enumerate(t[hi['id']]['points']): P[0][1] = 5 - 12 * (k / 24) ** 2
bad_ = {}
for nm, fn in (('rises', up), ('wanders', side), ('falls faster than free fall', plunge)):
    t = copy.deepcopy(Tq); fn(t); bad_[nm] = v(air.check(Wq, [hi], t, 0, t1=.6), 'AIR-07', hi['id'])
report('AIR-P6', 'gravity is not "moving in still air": the same no-drag leaf let go in calm falls as free fall and passes (it used to be failed for moving); a leaf with drag falls slower, slipping a little from side to side, and passes. A loose thing that rises, wanders sideways or drops faster than free fall in still air fails', v(Fq, 'AIR-07', hi['id']) == 'PASS' and air.verdict(Fq) == 'PASS' and v(Fqd, 'AIR-07', hd['id']) == 'PASS' and all(x == 'FAIL' for x in bad_.values()),
       f"fell {fell:.3f} m in 0.6 s: {said(Fq, 'AIR-07', hi['id'])[:90]} ;; with drag: {said(Fqd, 'AIR-07', hd['id'])[:80]} ;; " + ', '.join(f'{k} {x}' for k, x in bad_.items()))
# ---- a truck past two fixed things at two depths
near, far = (0., 1., 4.), (0., 1., 12.); px = lambda e, p: CAM.project(np.array(e, float), np.array(e, float) + np.array([0, 0, 1.]), 50, 0, np.array(p, float), 1280, 720)[0]
fn, ff = float(px((1, 1.5, 0), near)[0] - px((0, 1.5, 0), near)[0]), float(px((1, 1.5, 0), far)[0] - px((0, 1.5, 0), far)[0])
report('CAM-P1', 'a camera that trucks 1 m past two fixed things, one 4 m off and one 12 m off, moves them across the picture by different amounts, three to one; neither has moved in the world. (That a painted background keeps this, and one flat sliding picture is refused, is tested on the assembler: BKD-P1 and BKD-N1 in the M5 suite.)', abs(fn / ff - 3) < .05 and abs(fn) > 100, f"near thing {fn:.1f} px, far thing {ff:.1f} px, ratio {fn / ff:.2f}")
# ---- the real sample: the hair's own wind against the world's field
SC = planfile.load(str(R / 'grey3d' / 'scene34.py')); WR = engine.World(str((R / 'grey3d' / SC.WORLD).resolve())); src = (R / 'grey3d' / 'scene34.py').read_text()
def gap(t, p, gain=None):
    f = WR.field(np.array(p, float), t); h = SC.wind(t, 0, 'hero', np.array(p, float)) if gain is None else WR.field(np.array(p, float), t, gain)
    a, b = np.array([f[0], f[2]]), np.array([h[0], h[2]]); return math.degrees(math.acos(max(-1, min(1, float(a @ b) / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-9)))))
P619 = (-23.6906, 1.5421, 2.1597); now = getattr(SC, 'HAIR_AIR', None); g_now = [gap(t, P619, now and now.get('gain')) for t in (22.9083, 25.2833, 35.9917)]
g_own = [gap(t, P619) for t in (22.9083, 25.2833, 35.9917)]; GAIN = {'vortex pull': 2.7, 'blast': 2.5, 'night breeze': .7}; g_on = [gap(t, P619, GAIN) for t in (22.9083, 25.2833, 35.9917)]
report('AIR-R1', 'KNOWN FAULT, measured by Dot on 26 Dec: in the sample scene the hair was pushed by a wind of its own while the stones answered the world field, almost opposite at film frame 619. With the hair asking the world field (HAIR_AIR), the two are one direction at the three moments measured', max(g_on) < 1 and g_own[2] > 150 and (max(g_now) < 1 if now is not None else g_now[2] > 150), f"the hair's old wind against the world field: {', '.join(f'{x:.1f}' for x in g_own)} degrees; the scene file as it is {'uses the world field' if now else 'still uses its own wind (the switch is off until the hair guides can be reissued)'}: {', '.join(f'{x:.1f}' for x in g_now)} degrees apart at 22.91, 25.28 and 35.99 s; with the switch on: {', '.join(f'{x:.1f}' for x in g_on)}")
if now is None:
    a_ = "HAIR_LIFT=dict(ponytail=.05)"; (R / 'grey3d' / '_m7_on.py').write_text(src.replace(a_, f"HAIR_AIR=dict(gain={GAIN!r})\n" + a_)); names = ('scene34.py', '_m7_on.py')
else:
    i_ = src.index('HAIR_AIR='); j_ = src.index('\n', i_); (R / 'grey3d' / '_m7_on.py').write_text(src[:i_] + src[j_ + 1:]); names = ('_m7_on.py', 'scene34.py')
try:
    for nm, o in zip(names, ('own.json', 'field.json')): subprocess.run([sys.executable, 'bake.py', nm, str(T_ / o)], cwd=R / 'grey3d', capture_output=True)
finally: (R / 'grey3d' / '_m7_on.py').unlink()
A, B = json.loads((T_ / 'own.json').read_text()), json.loads((T_ / 'field.json').read_text()); body = 0.; hair = {}
for fa, fb in zip(A['frames'], B['frames']):
    for w in fa['J']:
        body = max(body, max(float(np.linalg.norm(np.array(fa['J'][w][k]) - np.array(fb['J'][w][k]))) for k in fa['J'][w] if k != 'hair'))
        if fa['J'][w].get('hair') and 648 <= A['frames'].index(fa) <= 707:
            c = lambda p: CAM.project(np.array(fb['eye'], float), np.array(fb['look'], float), fb['fov'], fb.get('roll', 0) or 0, np.array(p, float), 1280, 720)[0]
            hair[w] = max(hair.get(w, 0.), max(float(np.linalg.norm(c(x) - c(y))) for x, y in zip(fa['J'][w]['hair'], fb['J'][w]['hair'])))
stones = A['frames'][700]['st'] == B['frames'][700]['st'] and A['frames'][300]['st'] == B['frames'][300]['st']
report('AIR-R2', 'the switch moves hair and nothing else: between the scene baked with its own wind and with the world field, no body joint of anyone differs on any of the 708 frames and no stone differs; the hair does, and by how much in shot W is measured so the drawings that show it can be judged', body == 0 and stones and max(hair.values()) > 1, f"largest body difference {body:.4f} m; stones the same: {stones}; hair guide in shot W moves by up to " + ', '.join(f'{w} {x:.0f} px' for w, x in sorted(hair.items(), key=lambda q: -q[1]) if x >= 1))
ok = sum(o['state'] == 'ok' for o in OUT); bad = [o['id'] for o in OUT if o['state'] != 'ok']; print(f"M7 air suite: {ok} of {len(OUT)} passed" + (f"; FAILED: {', '.join(bad)}" if bad else ''))
if len(sys.argv) > 1: Path(sys.argv[1]).parent.mkdir(parents=True, exist_ok=True); Path(sys.argv[1]).write_text(json.dumps(dict(suite='m7-air', rules=dict(air=air.RULES), passed=ok, of=len(OUT), tests=OUT), indent=1))
shutil.rmtree(T_, ignore_errors=True); sys.exit(0 if not bad else 1)
