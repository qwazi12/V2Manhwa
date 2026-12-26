"""M8 SOURCE COMPOSITION SUITE: a shot made from a panel is framed as the panel is (gates/composition.py, rules cmp-2).
  python3 regress/m8_composition.py [OUT.json] [--require-private]
Made-up scene: one figure, one camera, one made-up panel record with generic labels. Each fault is put in one at a time. Then the real
sample: shots H, Q and T as they were planned until 26 Dec (H and T close-ups where their panels are extreme close-ups; Q a full shot that
cut the man's feet) must fail, and as they are now must pass. Those four tests read the real panel records, which are private and not in
the repository: they run when MANHWA_PRIVATE_FIXTURES names the folder that holds composition-records-ch34.json and are SKIPPED otherwise.
A skip is not a pass. Exit 0 when no test fails (with --require-private, also not when a private test is skipped)."""
import os, sys, json, copy, math, shutil, tempfile, subprocess, types
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'gates'), str(R / 'grey3d'), str(R / 'studio'), str(R / 'world')]
import composition as C, cam as CAM, planfile
OUT = []; T_ = Path(tempfile.mkdtemp(prefix='m8-'))
SCOPE = 'public'
def report(i, name, ok, detail): OUT.append(dict(id=i, name=name, scope=SCOPE, state='ok' if ok else 'FAIL', detail=detail)); print(('ok   ' if ok else 'FAIL ') + f'{i:9}{name}  |  {detail}', flush=True)
def skip(i, name, why): OUT.append(dict(id=i, name=name, scope='private', state='SKIP', detail=why)); print(f'SKIP {i:9}{name}  |  {why}', flush=True)
def v(F, rule): G = [f for f in F if f['rule'] == rule]; return C.verdict(G) if G else 'absent'
def said(F, rule): return next((f['observed'] for f in F if f['rule'] == rule), '')
HGT = 1.8
def scene(dist=1.1, fov=30, aim=(0, 1.62, 0), side=1, face=(-1, 0, 0), n=24):
    """a figure standing at the origin facing `face`; a camera `dist` in front of the picture plane (looking along +z from the -z side when side=1)"""
    J = dict(head=[0, 1.62, 0], neck=[0, 1.48, 0], hip=[0, 0.95, 0], nose=list(face), Lankle=[-0.1, 0.08, 0], Rankle=[0.1, 0.08, 0]); e = [aim[0], aim[1], -dist * side]
    return dict(fps=24, h=dict(a=HGT), frames=[dict(t=k / 24, n=k, eye=e, look=list(aim), fov=fov, roll=0, J=dict(a=copy.deepcopy(J))) for k in range(n)])
def plan(**k): return types.SimpleNamespace(SHOTS=[dict(dict(id='S', t=(0, 1), panel='p1', size='extreme close-up', focus='a'), **k)], SOURCE_CAST=dict(a='FIGURE'))
def record(camera='Extreme close-up in left-facing side profile.', facing='Left in profile.', box=(20, 10, 80, 90), who='FIGURE (the test figure)', chars=True):
    return {'p1': dict(panel='p1', camera=camera, characters=[dict(who=who, box=list(box), facing=facing)] if chars else [])}
B = scene(); F = C.check(B, plan(), record())
report('CMP-P1', 'framed as the panel is: an extreme close-up in profile, facing left, in the middle. Every rule passes', all(v(F, r) == 'PASS' for r in ('CMP-00', 'CMP-01', 'CMP-02', 'CMP-03', 'CMP-04', 'CMP-06')), '; '.join(f"{f['rule']} {f['verdict']}: {f['observed'][:70]}" for f in F))
Bh = scene(dist=1.8, aim=(-0.12, 1.5, 0)); Fh = C.check(Bh, plan(size='close-up'), record())
report('CMP-N1', 'THE SHOT H FAULT, made up: the panel is an extreme close-up; the plan called it a close-up and the camera shows the head small with empty frame. The plan fails for saying a different size than the panel, and the camera fails on what it actually shows', v(Fh, 'CMP-01') == 'FAIL' and v(Fh, 'CMP-02') == 'FAIL', f"CMP-01 {v(Fh, 'CMP-01')} | {said(Fh, 'CMP-01')} ;; CMP-02 {v(Fh, 'CMP-02')} | {said(Fh, 'CMP-02')}")
Fr = C.check(Bh, plan(size='close-up', src_differs='the line is long and needs room for the mouth'), record())
report('CMP-N1b', "a reason written in the plan does not pass a different size: it goes to a person, and what the camera shows is still measured against the panel", v(Fr, 'CMP-01') == 'NEEDS REVIEW' and v(Fr, 'CMP-02') == 'FAIL', f"CMP-01 {v(Fr, 'CMP-01')} | {said(Fr, 'CMP-01')[:120]} ;; CMP-02 {v(Fr, 'CMP-02')}")
Fw = C.check(scene(dist=0.6), plan(size='extreme close-up'), record(camera='Close-up of the figure.'))
report('CMP-N1c', 'the measure is against the panel, not against the plan: plan and camera agree on an extreme close-up but the panel is a close-up; the plan fails and the head (far over the close-up band) fails', v(Fw, 'CMP-01') == 'FAIL' and v(Fw, 'CMP-02') == 'FAIL', f"CMP-01 {v(Fw, 'CMP-01')} | {said(Fw, 'CMP-01')} ;; CMP-02 {v(Fw, 'CMP-02')} | {said(Fw, 'CMP-02')}")
Ff = C.check(scene(face=(1, 0, 0)), plan(), record()); Fo = C.check(scene(side=-1), plan(), record()); Fl = C.check(scene(face=(1, 0, 0)), plan(flip='he turns to the light in this version'), record())
report('CMP-N2', 'facing is what the picture shows: the figure turned the other way fails; the same figure seen from the far side (so it reads the other way on screen) fails; a stated reason goes to a person', v(Ff, 'CMP-03') == 'FAIL' and v(Fo, 'CMP-03') == 'FAIL' and v(Fl, 'CMP-03') == 'NEEDS REVIEW', f"turned: {said(Ff, 'CMP-03')} ;; far side: {v(Fo, 'CMP-03')} ;; with a reason: {v(Fl, 'CMP-03')}")
Ft = C.check(scene(face=(0, 0, -1)), plan(), record())
report('CMP-N2b', 'a figure facing the camera where the panel has a profile is not called left or right: it goes to a person', v(Ft, 'CMP-03') == 'NEEDS REVIEW', f"CMP-03 {v(Ft, 'CMP-03')} | {said(Ft, 'CMP-03')}")
Fp = C.check(scene(), plan(), record(box=(0, 10, 30, 90))); Fq = C.check(scene(aim=(0.11, 1.62, 0)), plan(), record(box=(70, 10, 100, 90))); Fk = C.check(scene(aim=(0.09, 1.62, 0)), plan(), record())
report('CMP-N3', 'place in the frame: the panel has the subject at the left and the frame has it in the middle (a neighbouring third): for a person. Panel right, frame left (opposite thirds): fail', v(Fp, 'CMP-04') == 'NEEDS REVIEW' and v(Fq, 'CMP-04') == 'FAIL' and v(Fk, 'CMP-04') == 'NEEDS REVIEW', f"neighbour: {said(Fp, 'CMP-04')} ;; opposite: {said(Fq, 'CMP-04')}")
Fn = C.check(B, plan(), {})
report('CMP-N4', 'no record is not a pass: a shot made from a panel whose record was not given is NEEDS REVIEW and nothing else is claimed', v(Fn, 'CMP-00') == 'NEEDS REVIEW' and len(Fn) == 1 and C.verdict(Fn) == 'NEEDS REVIEW', f"{len(Fn)} finding: CMP-00 {v(Fn, 'CMP-00')} | {said(Fn, 'CMP-00')}")
Fu = C.check(B, plan(), record(camera='Tall vertical composition with a diagonal border.', facing='Toward the viewer, head lowered.')); Fm = C.check(B, plan(), record(who='A RETAINER'))
report('CMP-N5', 'what the record does not say is not guessed: no size in words, no one side stated, or the subject not found among its characters: each is for a person', v(Fu, 'CMP-01') == 'NEEDS REVIEW' and v(Fu, 'CMP-03') == 'NEEDS REVIEW' and v(Fm, 'CMP-00') == 'NEEDS REVIEW' and v(Fm, 'CMP-02') == 'absent', f"no size: {said(Fu, 'CMP-01')[:90]} ;; no side: {v(Fu, 'CMP-03')} ;; not found: {said(Fm, 'CMP-00')[:110]}")
Fe = C.check(B, plan(panel='new'), record()); Fb = C.check(B, plan(size='wide', focus='a'), record(camera='Wide action shot across the paving.', chars=False))
report('CMP-P2', 'what it does not judge: a shot with no source panel gets no finding at all; a panel with no character in it (a beam, a blast) is judged on its stated size only', Fe == [] and v(Fb, 'CMP-01') == 'PASS' and v(Fb, 'CMP-00') == 'PASS' and v(Fb, 'CMP-02') == 'absent', f"no panel: {len(Fe)} findings ;; no character: {[(f['rule'], f['verdict']) for f in Fb]}")
words = [(C.size_of('Slightly low-angle medium close-up of the group'), 'medium close-up'), (C.size_of('Extreme close-up from below'), 'extreme close-up'), (C.size_of('Tall vertical full-body shot'), 'full'), (C.size_of('closely framed two-person medium shot'), 'medium'), (C.size_of('Tall canted group shot'), None),
         (C.side_of('Three-quarter view toward screen right, his left hand raised'), 'right'), (C.side_of('Upward and toward image left, ear visible on image right'), None), (C.side_of('Almost directly toward the viewer'), None)]
report('CMP-W1', "reading the record's words: the longer size name wins over the shorter one inside it, a hand's own left or right is not a side of the picture, and a sentence that names both sides or neither gives none", all(a == b for a, b in words), '; '.join(f'{a!r}' for a, _ in words))
FULL = record(camera='Tall vertical full-body shot, approximately frontal.', facing='Toward the viewer.'); toward = (0, 0, -1)
Fa = C.check(scene(dist=8, aim=(0, 0.9, 0), face=toward), plan(size='full'), FULL); Fc = C.check(scene(dist=8, aim=(0, 1.5, 0), face=toward), plan(size='full'), FULL)
Fx = C.check(scene(dist=1.1, aim=(0, 1.62, 0)), plan(), record())
report('CMP-N6', "a full shot shows the whole figure: aimed at his middle, head to foot is in the picture and it passes; aimed at his head, the same shot at the same size cuts his feet and fails. A close-up, which cuts the body by design, gets no such finding", v(Fa, 'CMP-05') == 'PASS' and v(Fa, 'CMP-02') == 'PASS' and v(Fc, 'CMP-05') == 'FAIL' and v(Fc, 'CMP-02') == 'PASS' and v(Fx, 'CMP-05') == 'absent', f"whole: {said(Fa, 'CMP-05')} ;; cut: {said(Fc, 'CMP-05')} ;; close-up: CMP-05 {v(Fx, 'CMP-05')}")
# ---- a subject that is not there, or has no feet to be seen (found by Dot, 26 Dec 15:31)
Bf = scene(dist=8, aim=(0, 0.9, 0), face=toward); Bg = copy.deepcopy(Bf); Ba = copy.deepcopy(Bf); Bn = copy.deepcopy(Bf)
for f in Bg['frames'][:14]: del f['J']['a']
for f in Ba['frames']: del f['J']['a']['Lankle'], f['J']['a']['Rankle']
for f in Bn['frames'][5:9]: del f['J']['a']['nose']
Fg = C.check(Bg, plan(size='full'), FULL); Fz = C.check(Ba, plan(size='full'), FULL); Fd = C.check(Bg, plan(size='full', absent=dict(over=(0, 13 / 24), why='he has not stepped out of the haze yet')), FULL)
try: Fn = C.check(Bn, plan(size='full'), FULL); crash = ''
except Exception as ex: Fn = []; crash = type(ex).__name__
report('CMP-N8', 'a subject who is not there cannot pass: taken out of the movement file for 14 of 24 frames, the shot fails CMP-07 at those frames and the full shot fails CMP-05 (it used to count only the frames he was on, and pass). Without ankles on every frame both fail. Without the way the face points on four frames it fails and does not crash. On the whole scene CMP-07 passes', v(Fa, 'CMP-07') == 'PASS' and v(Fg, 'CMP-07') == 'FAIL' and v(Fg, 'CMP-05') == 'FAIL' and v(Fz, 'CMP-07') == 'FAIL' and v(Fz, 'CMP-05') == 'FAIL' and not crash and v(Fn, 'CMP-07') == 'FAIL',
       f"gone: {said(Fg, 'CMP-07')} ;; CMP-05 {said(Fg, 'CMP-05')[:80]} ;; no ankles: {said(Fz, 'CMP-07')[:110]} ;; no nose: {crash or said(Fn, 'CMP-07')[:90]}")
report('CMP-W3', "an absence the plan declares, with the times and the reason, is not a failure and not a pass: it goes to a person with the reason; the frames outside the declared times must still be whole", v(Fd, 'CMP-07') == 'NEEDS REVIEW' and v(Fd, 'CMP-05') == 'PASS' and v(C.check(Bg, plan(size='full', absent=dict(over=(0, 5 / 24), why='late')), FULL), 'CMP-07') == 'FAIL', said(Fd, 'CMP-07'))
TQ = record(camera='Extreme close-up in three-quarter view, the face angled toward screen left.'); r2 = 2 ** -0.5
views = [C.check(scene(face=fc), plan(), TQ) for fc in ((-r2, 0, -r2), (-1, 0, 0), (-0.94, 0, -0.34), (-0.5, 0.7, -0.5), (0, 1, 0))]
report('CMP-N7', "the view is the panel's: where the record says three-quarter, a face turned 45 degrees from the camera passes, a full profile fails, one just past the band is for a person; a head tipped far back but turned the same 45 degrees is still three-quarter, and a face pointing straight up has no turn to measure and is for a person", [v(f, 'CMP-06') for f in views] == ['PASS', 'FAIL', 'NEEDS REVIEW', 'PASS', 'NEEDS REVIEW'], ' ;; '.join(f"{v(f, 'CMP-06')}: {said(f, 'CMP-06')[:70]}" for f in views))
vw = [(C.view_of('Extreme close-up from below, looking up at the jaw, throat and face in three-quarter view.'), 'three-quarter'), (C.view_of('Extreme close-up in left-facing side profile'), 'profile'), (C.view_of('Tall vertical full-body shot, approximately frontal'), 'frontal'),
      (C.view_of('Tall canted group shot.', 'Generally toward the viewer, head lowered'), 'frontal'), (C.view_of('Low shot from behind the group'), 'from behind'), (C.view_of('Wide action shot across the paving.', 'Left.'), None)]
report('CMP-W2', "reading the view from the record's words: the camera sentence first, then the character's own facing; a record that names no view gives none, so nothing is judged", all(a == b for a, b in vw), '; '.join(f'{a!r}' for a, _ in vw))
import policy as PO, gateset as GS
report('RUN-C1', 'it is a gate of the pipeline: the release policy requires it of every movement file and the runner has a check wired to it', PO.POLICY['gates']['bake'].get('composition') == C.RULES and GS.routed('bake', 'composition') is not None, f"policy: composition {PO.POLICY['gates']['bake'].get('composition')}; routed: {GS.routed('bake', 'composition') is not None}")
# ---- the real sample (private: the panel records are not in the repository; the same faults are tested above on a made-up scene and record)
PF = os.environ.get('MANHWA_PRIVATE_FIXTURES'); fr = Path(PF) / 'composition-records-ch34.json' if PF else None
if fr is None or not fr.is_file():
    for i_, n_ in (('CMP-R1', 'the known fault of shot H (a close-up where the panel is an extreme close-up) fails as it was and passes as it is'), ('CMP-R2', 'the known fault of shot Q (the feet cut in a full shot) fails as it was and passes as it is'), ('CMP-R3', 'the known fault of shot T (a close-up drifting off the head) fails as it was and passes as it is'), ('CMP-R4', "Dot's two edits of shot Q (the man gone from 30 frames; no ankles) fail")):
        skip(i_, n_, 'the panel records of the real chapter are private and not in this checkout (set MANHWA_PRIVATE_FIXTURES to their folder)')
else:
    SCOPE = 'private'; REC = json.loads(fr.read_text())
    subprocess.run([sys.executable, 'bake.py', 'scene34.py', str(T_ / 'bake.json')], cwd=R / 'grey3d', capture_output=True); BR = json.loads((T_ / 'bake.json').read_text()); PR = planfile.load(str(R / 'grey3d' / 'shots34.py'))
    def then_and_now(sid, old, size):
        """the findings for one shot of the real sample with the camera and the size word its plan had before (old), and as it is"""
        only = lambda S_: [s_ if s_['id'] == sid else dict(s_, panel='new') for s_ in S_]; now = [f for f in C.check(BR, types.SimpleNamespace(SHOTS=only(PR.SHOTS), SOURCE_CAST=PR.SOURCE_CAST), REC) if f['shot'] == sid]
        BO = copy.deepcopy(BR); sh = next(s_ for s_ in PR.SHOTS if s_['id'] == sid); a, b = C.frames_of(BR, PR.SHOTS, sh)
        for n in range(a, b + 1):
            f = BO['frames'][n]; e, l, fv, r = CAM.path(old, f['t'], lambda i, t: np.array(f['diag'][i]['root'], float)); f['eye'], f['look'], f['fov'], f['roll'] = [float(x) for x in e], [float(x) for x in l], float(fv), float(r)
        was = [f for f in C.check(BO, types.SimpleNamespace(SHOTS=only([dict(s_, size=size) if s_['id'] == sid else s_ for s_ in PR.SHOTS]), SOURCE_CAST=PR.SOURCE_CAST), REC) if f['shot'] == sid]
        return was, now
    ALL = ('CMP-00', 'CMP-01', 'CMP-02', 'CMP-04')
    FO, FN = then_and_now('H', dict(cam=((-.72, .95, -1.5), (-.5, .84, 0), 46, 0), to=((-.62, .9, -1.12), (-.42, .86, 0), 46, 0), over=(18.1, 20.2), on='hero'), 'close-up')
    report('CMP-R1', 'KNOWN FAULT, found by Dot on 26 Dec: shot H was planned as a close-up with the profile right of centre and an empty wall, where panel 006_001 is an extreme close-up. With the camera and the word the plan had then, it fails on both; as the shot is now, every rule passes', v(FO, 'CMP-01') == 'FAIL' and v(FO, 'CMP-02') == 'FAIL' and all(v(FN, r) == 'PASS' for r in ALL + ('CMP-03', 'CMP-06')), f"then: CMP-01 {v(FO, 'CMP-01')}, CMP-02 {v(FO, 'CMP-02')} | {said(FO, 'CMP-02')} ;; now: {said(FN, 'CMP-02')}; {said(FN, 'CMP-03')}; {said(FN, 'CMP-06')}; {said(FN, 'CMP-04')[:90]}")
    FO, FN = then_and_now('Q', dict(cam=((-24.6, 1.5, 1.4), (-19.7, .95, 4.0), 36, 0)), 'full')
    report('CMP-R2', "KNOWN FAULT, found by this gate on 26 Dec: shot Q is the panel's full-body shot of the man staggering out of the haze, and as he came toward the camera his feet left the bottom of the picture for the last quarter of the shot. With the camera it had then it fails; as it is now he is whole on every frame", v(FO, 'CMP-05') == 'FAIL' and v(FN, 'CMP-05') == 'PASS' and v(FN, 'CMP-02') == 'PASS' and v(FN, 'CMP-06') == 'PASS', f"then: {said(FO, 'CMP-05')} ;; now: {said(FN, 'CMP-05')}; {said(FN, 'CMP-02')}; {said(FN, 'CMP-06')}")
    FO, FN = then_and_now('T', dict(cam=((-21.75, 1.12, 2.05), (-21.4, 1.38, 3.25), 42, 0), to=((-21.75, 1.12, 2.05), (-21.4, 1.5, 3.25), 42, 0), over=(34.3, 34.8)), 'close-up')
    report('CMP-R3', "KNOWN FAULT, found by this gate on 26 Dec: shot T (he coughs blood, panel 007_001, an extreme close-up from below) was planned as a close-up, with the head at four tenths of the picture and drifting to the right edge as it snapped back. Then it fails on the word and on the size; now both pass, the view is the panel's three-quarter and the head stays in the panel's third", v(FO, 'CMP-01') == 'FAIL' and v(FO, 'CMP-02') == 'FAIL' and all(v(FN, r) == 'PASS' for r in ALL + ('CMP-06',)), f"then: CMP-01 {v(FO, 'CMP-01')}, CMP-02 {v(FO, 'CMP-02')} | {said(FO, 'CMP-02')}, CMP-04 {v(FO, 'CMP-04')} ;; now: {said(FN, 'CMP-02')}; {said(FN, 'CMP-06')}; {said(FN, 'CMP-04')[:90]}")
    def without(sid, fn):
        Bx = copy.deepcopy(BR); fn(Bx); only = [s_ if s_['id'] == sid else dict(s_, panel='new') for s_ in PR.SHOTS]; return [f for f in C.check(Bx, types.SimpleNamespace(SHOTS=only, SOURCE_CAST=PR.SOURCE_CAST), REC) if f['shot'] == sid]
    def gone(Bx):
        for n in range(471, 501): del Bx['frames'][n]['J']['younghoon']
    def footless(Bx):
        for n in range(471, 514): del Bx['frames'][n]['J']['younghoon']['Lankle'], Bx['frames'][n]['J']['younghoon']['Rankle']
    Fg = without('Q', gone); Fz = without('Q', footless); FQ = without('Q', lambda Bx: None)
    report('CMP-R4', "KNOWN FAULT, found by Dot on 26 Dec: in shot Q of the real sample, with the man taken out of frames 471 to 500, or with both his ankles taken off all 43 frames, CMP-05 reported 0 frames cut and passed. Both now fail, on CMP-07 with the frames named and on CMP-05; the shot as it is passes both", v(Fg, 'CMP-07') == 'FAIL' and v(Fg, 'CMP-05') == 'FAIL' and v(Fz, 'CMP-07') == 'FAIL' and v(Fz, 'CMP-05') == 'FAIL' and v(FQ, 'CMP-07') == 'PASS' and v(FQ, 'CMP-05') == 'PASS',
           f"gone 471 to 500: {said(Fg, 'CMP-07')[:150]} ;; no ankles: {said(Fz, 'CMP-05')[:110]} ;; as it is: {said(FQ, 'CMP-07')}")
pub = [o for o in OUT if o['scope'] == 'public']; prv = [o for o in OUT if o['scope'] == 'private']; bad = [o['id'] for o in OUT if o['state'] == 'FAIL']; sk = [o for o in OUT if o['state'] == 'SKIP']; ok = sum(o['state'] == 'ok' for o in pub)
print(f"M8 composition suite: {ok} of {len(pub)} public tests pass; private (the real panel records): {sum(o['state'] == 'ok' for o in prv)} passed, {len(sk)} skipped" + (' - a skip is not a pass' if sk else '') + ('' if not bad else '  FAILED: ' + ', '.join(bad)))
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
if ARGS: Path(ARGS[0]).parent.mkdir(parents=True, exist_ok=True); Path(ARGS[0]).write_text(json.dumps(dict(suite='m8-composition', rules=dict(composition=C.RULES), public=dict(total=len(pub), passed=ok), private=dict(total=len(prv), passed=sum(o['state'] == 'ok' for o in prv), skipped=len(sk)), tests=OUT), indent=1))
shutil.rmtree(T_, ignore_errors=True); sys.exit(1 if bad or ('--require-private' in sys.argv and sk) else 0)
