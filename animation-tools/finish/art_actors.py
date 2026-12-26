"""EACH ACTOR IN THE DRAWINGS THEMSELVES (art-2).
  python3 finish/art_actors.py PACK_DIR OBSERVATIONS.json [--cels DIR] [--holds HOLDS.json] [--expected LEDGER [--shots W,V]] [REPORT.md]

The exposure and assembly gates judge a layer as a whole, so in a drawing of two people one may act while the other is a still picture, and
the layer passes. This gate judges every actor alone, on what was SEEN in the delivered drawing, against that actor's own guide.

It reads observations, never the drawing worker's word. An observation record (the landmark contract of 26 Dec) is one cel exposure:
  shot, exposure [first, last film frame], members [actor ids the cel shows] (or layer 'a+b')
  cel {path, sha256, canvas_px}
  actors [{actor_id, landmarks [{id, xy, visibility, method, uncertainty_px}], hold: 'reason' (optional)}]
A landmark id is an anatomical point (LM) or a named proxy of one (PROXY). visibility is visible, occluded, out-of-frame or ambiguous.
method says how it was observed; a method that names the guide, the generator or the worker is a proposal, not an observation.

  ART-00 record        the record names a shot and frames of the pack, a canvas of the pack's size and a cel hash; exposures of one layer do not
                       overlap; with --cels the file is there and has that hash (stale or missing: FAIL). Without --cels: NEEDS REVIEW
  ART-01 everybody     every member of the cel has a record of their own; nobody is inferred from the layer. Missing: FAIL
  ART-02 evidence      each landmark is a known point, inside the picture, on paint (with --cels); a point declared occluded has another
                       actor in front of it in the guide, one declared out of frame is outside the guide's frame. A false occlusion: FAIL.
                       A proposal by the guide, the generator or the worker is set aside and the actor goes to a person
  ART-03 registration  an observed point is where the guide puts that joint, within REG of a head height (plus its stated uncertainty)
  ART-04 motion        between the actor's first observed exposure and every later one, the point moves as the guide moves it, with what the
                       camera alone would do taken out: planned motion over MOVE_MIN must show (GAIN_MIN of it, within ERR), and a point
                       may not move where the guide holds it. An actor still by plan for the whole shot passes only with a declared hold
  ART-05 required      head, pelvis, wrists and ankles that the guide shows in the picture and uncovered are observed; any missing: NEEDS REVIEW
  ART-06 not a copy    landmarks that are the guide's own numbers, or that move between two exposures of the same file, are not observations: FAIL
  ART-07 ledger        --expected is the plan's own list of who is drawn on which frames (the art job list, or an expected-exposure file made from
                       it). Every actor and exposure on it has an observation, and nothing is observed that is not on it: an actor left out of
                       a record, or records left out, FAIL by name and frames. The list is never taken from the observations. Without one:
                       NEEDS REVIEW, since nothing then shows what is missing
An uncertainty is a number of pixels from 0 up (anything else: FAIL). Above UNC of a head height the point is too uncertain to count as seen:
it is set aside, proves nothing and widens nothing.
A pass that rests only on a proxy is NEEDS REVIEW; a failure shown by a proxy is still a failure. All limits are diagnostic defaults."""
import sys, json, re, math, hashlib
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; R = HERE.parent
for d in ('gates', 'grey3d', 'finish'):
    if str(R / d) not in sys.path: sys.path.insert(0, str(R / d))
import cam as CAM, guides as GD, fixture_art as FA
RULES = 'art-2'
UNC = 0.25           # head heights: a landmark with a stated uncertainty over this (never under UNC_PX) is not counted as seen
UNC_PX = 4
LM = dict(head_center='head', neck='neck', pelvis='hip', left_shoulder='Lsh', right_shoulder='Rsh', left_elbow='Lelbow', right_elbow='Relbow', left_wrist='Lhand', right_wrist='Rhand',
          left_hand='Lhand', right_hand='Rhand', left_knee='Lknee', right_knee='Rknee', left_ankle='Lankle', right_ankle='Rankle', left_foot='Lankle', right_foot='Rankle')
PROXY = {'face_skin_centroid_proxy': 'head', 'crotch_apex_proxy': 'hip'}      # a point that moves with a joint without being it: good for motion, not for where the joint sits
REQUIRED = ('head', 'hip', 'Lhand', 'Rhand', 'Lankle', 'Rankle')
VIS = ('visible', 'occluded', 'out-of-frame', 'ambiguous')
PROPOSAL = re.compile(r'guide|generat|self|worker|copied|declared|propos', re.I)
HEAD = 0.135         # a head as a share of a figure's height
REG = 0.5            # head heights: an observed point within this of its guide joint is registered; over REG_FAIL it is not
REG_FAIL = 1.0
MOVE_MIN = 0.25      # head heights: planned motion over this must show in the drawing (never under MOVE_PX pixels)
MOVE_PX = 6.0
GAIN_MIN = 0.45      # share of the planned motion, along its direction, that the drawing must show
ERR = 0.6            # share of the planned motion the drawn motion may differ from it by
COPY = 0.25          # pixels: landmarks this near the guide's own numbers on every exposure were copied, not observed
COVER = 0.55         # head heights of the actor in front: a point this near one of their limbs is covered; within AMBIG times it, uncertain
AMBIG = 1.6
PAINT = 5            # pixels: a visible landmark has paint within this of it


def rec(rule, verdict, shot, frames, who, expected, observed): return dict(rule=rule, verdict=verdict, shot=shot, frames=list(frames), who=who, expected=expected, observed=observed)
def verdict(F): return 'FAIL' if any(f['verdict'] == 'FAIL' for f in F) else 'NEEDS REVIEW' if any(f['verdict'] == 'NEEDS REVIEW' for f in F) else 'PASS'
def num(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
def worst(vs): return 'FAIL' if 'FAIL' in vs else 'NEEDS REVIEW' if 'NEEDS REVIEW' in vs else 'PASS'


class Guide:
    """what the guide says, from the movement file the pack was made of: joints in pixels, who is in front, what the camera alone would do"""
    def __init__(s, B, canvas=(GD.W, GD.H)): s.FR = B['frames']; s.h = B.get('h', {}); s.W, s.H = canvas; s._c = {}
    def px(s, n, w):
        if (n, w) not in s._c: s._c[(n, w)] = GD.actor2d(s.FR[n], w) if w in s.FR[n]['J'] else {}
        return s._c[(n, w)]
    def head_px(s, n, w):
        F = s.FR[n]; J = F['J'].get(w)
        if not J: return 40.0
        _, k = CAM.project(np.array(F['eye'], float), np.array(F['look'], float), F['fov'], F.get('roll', 0), np.array(J['head'], float), s.W, s.H)
        return max(4.0, float(k) * HEAD * float(s.h.get(w, 1.75)))
    def still(s, n0, n1, w, j):
        """where the joint would be at n1 had the actor not moved since n0: the world point of n0 through the camera of n1"""
        xy, _ = GD.proj(s.FR[n1], s.FR[n0]['J'][w][j]); return xy
    def inside(s, p, pad=0): return p is not None and -pad <= p[0] <= s.W + pad and -pad <= p[1] <= s.H + pad
    def cover(s, n, w, j):
        """'covered', 'near' or 'clear': is another actor, nearer the camera, in front of this joint?"""
        P = s.px(n, w).get(j)
        if P is None: return 'clear'
        out = 'clear'
        for o in s.FR[n]['J']:
            Q = s.px(n, o)
            if o == w or 'hip' not in Q or Q['hip'][2] >= P[2]: continue
            r = COVER * s.head_px(n, o)
            for a, b, _ in FA.BONES:
                if a in Q and b in Q:
                    A, Bq, p = np.array(Q[a][:2]), np.array(Q[b][:2]), np.array(P[:2]); t = np.clip((p - A) @ (Bq - A) / max(float((Bq - A) @ (Bq - A)), 1e-9), 0, 1); d = float(np.linalg.norm(p - (A + t * (Bq - A))))
                    if d <= r: return 'covered'
                    if d <= AMBIG * r: out = 'near'
        return out


def picture(path):
    """the cel and a mask of where it has paint (alpha, or anything not white); (None, None) if it cannot be read"""
    try:
        import cv2
        im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    except Exception: return None, None
    if im is None: return None, None
    if im.ndim == 3 and im.shape[2] == 4: return im, im[:, :, 3] > 8
    g = im if im.ndim == 2 else im[:, :, :3].min(axis=2); return im, g < 247


def ledger(X):
    """the plan's list of expected cels as {(shot, actor, first, last)}. Read from the art job list (a list of jobs with shot, actor, exposure), an
    expected-exposure file (shots[].pair_layer_expected_exposures[] with expected_members) or {expected: [{shot, exposure, members}]}"""
    E = set(); rows = []
    if isinstance(X, list): rows = [dict(shot=j.get('shot'), exposure=j.get('exposure'), members=[j.get('actor')]) for j in X if isinstance(j, dict)]
    elif isinstance(X, dict) and isinstance(X.get('expected'), list): rows = X['expected']
    elif isinstance(X, dict) and isinstance(X.get('shots'), list): rows = [dict(shot=e.get('shot', s.get('shot')), exposure=e.get('exposure'), members=e.get('expected_members')) for s in X['shots'] if isinstance(s, dict) for e in s.get('pair_layer_expected_exposures') or [] if isinstance(e, dict)]
    else: raise ValueError('the ledger is not a job list, an expected-exposure file or {expected: [...]}')
    for r in rows:
        ex = r.get('exposure') if isinstance(r, dict) else None
        if not (isinstance(r, dict) and isinstance(r.get('shot'), str) and isinstance(ex, list) and len(ex) == 2 and all(isinstance(x, int) and not isinstance(x, bool) for x in ex) and ex[0] <= ex[1] and isinstance(r.get('members'), list) and r['members'] and all(isinstance(w, str) and w for w in r['members'])): raise ValueError(f'the ledger has a row that is not a shot, an exposure and members: {str(r)[:120]}')
        E |= {(r['shot'], w, ex[0], ex[1]) for w in r['members']}
    if not E: raise ValueError('the ledger is empty')
    return E


def check(M, B, O, cels=None, holds=None, expected=None, scope=None):
    """M: the pack's manifest (guides.json). B: its movement file. O: observations. cels: folder the cel paths are under. holds: [(shot, actor)] declared by the plan.
    expected: the plan's ledger (see ledger()), never taken from O. scope: the shots of the ledger that are being judged (default: all of it)"""
    F = []; shots = {s['id']: s['timeline'] for s in M.get('shots', [])}; W, H = M.get('canvas', [GD.W, GD.H]); G = Guide(B, (W, H)); holds = {tuple(x) for x in (holds or [])}
    E0 = "the record names a shot and frames of the pack, the pack's canvas and a cel hash; exposures of a layer do not overlap; the cel file is there with that hash"
    R_ = O.get('records') if isinstance(O, dict) else None
    if not isinstance(R_, list) or not R_: return [rec('ART-00', 'FAIL', None, [0, 0], None, E0, 'there are no observation records')]
    good = []; layers = {}
    for i, r in enumerate(R_):
        sid = r.get('shot') if isinstance(r, dict) else None; bad = []; soft = []
        if sid not in shots: F.append(rec('ART-00', 'FAIL', sid, [0, 0], None, E0, f'record {i}: shot {sid!r} is not in the pack')); continue
        a0, b0 = shots[sid]; ex = r.get('exposure')
        if not (isinstance(ex, list) and len(ex) == 2 and all(isinstance(x, int) and not isinstance(x, bool) for x in ex) and ex[0] <= ex[1]): F.append(rec('ART-00', 'FAIL', sid, [a0, b0], None, E0, f'record {i}: exposure {ex!r} is not a first and last film frame')); continue
        if ex[0] < a0 or ex[1] > b0: bad.append(f'frames {ex[0]} to {ex[1]} are not all in shot {sid} ({a0} to {b0})')
        cel = r.get('cel') if isinstance(r.get('cel'), dict) else {}
        if list(cel.get('canvas_px') or []) != [W, H]: bad.append(f"canvas {cel.get('canvas_px')!r}, the pack's is {[W, H]}")
        if not re.fullmatch(r'[0-9a-f]{64}', str(cel.get('sha256', ''))): bad.append('no sha256 of the cel')
        mem = r.get('members') or [x for x in str(r.get('layer') or '').split('+') if x]
        if not mem: mem = [a.get('actor_id') for a in r.get('actors', []) if isinstance(a, dict) and a.get('actor_id')]; soft.append('the record does not say who the cel shows (members); the actors it lists are taken')
        r = dict(r, _i=i, _members=list(mem), _layer='+'.join(sorted(mem)), _paint=None, _im=None)
        if cels is None: soft.append('the cel was not read (no folder given): its hash and its paint are not checked')
        elif not bad:
            p = Path(cels) / str(cel.get('path', ''))
            if not p.is_file(): bad.append(f"the cel is not on disk ({cel.get('path')})")
            elif hashlib.sha256(p.read_bytes()).hexdigest() != cel['sha256']: bad.append('the cel on disk is not the file the record was made from (sha256 differs): stale')
            else:
                r['_im'], r['_paint'] = picture(p)
                if r['_paint'] is None or r['_paint'].shape[:2] != (H, W): bad.append('the cel cannot be read as a picture of the canvas size')
        F.append(rec('ART-00', 'FAIL' if bad else 'NEEDS REVIEW' if soft else 'PASS', sid, ex, None, E0, '; '.join(bad + soft) or f"cel {cel['sha256'][:12]}, frames {ex[0]} to {ex[1]}"))
        if not bad: good.append(r); layers.setdefault((sid, r['_layer']), []).append(r)
    for (sid, lay), L in layers.items():
        L.sort(key=lambda r: r['exposure'][0])
        for x, y in zip(L, L[1:]):
            if y['exposure'][0] <= x['exposure'][1]: F.append(rec('ART-00', 'FAIL', sid, [y['exposure'][0], x['exposure'][1]], None, E0, f"layer {lay}: the exposures {x['exposure']} and {y['exposure']} overlap"))
    # ---- per record and actor: who is there, and what counts as seen
    seen = {}                                        # (shot, layer, actor) -> [dict(a, b, sha, pts {joint: (xy, proxy, unc)}, hold)]
    E1 = 'every member of the cel has a record of their own with what was seen of them; nobody is inferred from the layer'
    E2 = 'each landmark is a known point, inside the picture and on paint; a point declared occluded has another actor in front of it in the guide; a proposal is not an observation'
    E5 = 'the head, pelvis, wrists and ankles the guide shows in the picture and uncovered are observed'
    for r in good:
        sid = r['shot']; a, b = r['exposure']; A = {x.get('actor_id'): x for x in r.get('actors', []) if isinstance(x, dict)}
        for extra in [k for k in A if k not in r['_members']]: F.append(rec('ART-01', 'FAIL', sid, [a, b], extra, E1, f"a record for {extra}, who is not a member of this cel ({', '.join(r['_members'])})"))
        for w in r['_members']:
            if w not in A: F.append(rec('ART-01', 'FAIL', sid, [a, b], w, E1, f'{w} is a member of this cel and has no record: nothing was seen of them')); continue
            if not any(w in G.FR[n]['J'] and GD.inside(G.px(n, w)) for n in range(a, b + 1)): F.append(rec('ART-01', 'NEEDS REVIEW', sid, [a, b], w, E1, f'{w} has a record but the guide does not have them in the picture on frames {a} to {b}')); continue
            F.append(rec('ART-01', 'PASS', sid, [a, b], w, E1, f'{w} has a record of their own'))
            hard = []; soft = []; pts = {}; settled = set(); by = bool(PROPOSAL.search(' '.join(str(x.get('observer') or '') for x in (O, r, A[w]))))
            for l in A[w].get('landmarks') or []:
                lid = l.get('id'); j = LM.get(lid) or PROXY.get(lid); vis = l.get('visibility')
                if j is None: hard.append(f'{lid!r} is not a known point'); continue
                if vis not in VIS: hard.append(f'{lid}: visibility {vis!r} is not one of {", ".join(VIS)}'); continue
                if PROPOSAL.search(str(l.get('method') or 'declared')) or by: soft.append(f"{lid}: {'the observer is ' + str(A[w].get('observer') or r.get('observer') or O.get('observer')) if by else l.get('method') or 'no method stated'}: a proposal, not an observation; set aside"); continue
                g = G.px(a, w).get(j)
                if vis == 'ambiguous': soft.append(f'{lid}: the observer could not tell'); continue
                if vis == 'occluded':
                    c = G.cover(a, w, j)
                    if c == 'covered': settled.add(j)
                    elif c == 'near': soft.append(f'{lid}: declared occluded; in the guide another actor is close to it but not clearly over it')
                    else: hard.append(f'{lid}: declared occluded, and nothing is in front of it in the guide at frame {a}')
                    continue
                if vis == 'out-of-frame':
                    if g is not None and all(G.inside(G.px(n, w).get(j), -8) for n in range(a, b + 1)): hard.append(f'{lid}: declared out of frame, and the guide has it inside the picture at ({g[0]:.0f}, {g[1]:.0f})')
                    else: settled.add(j)
                    continue
                xy = l.get('xy')
                if not (isinstance(xy, (list, tuple)) and len(xy) == 2 and all(num(x) for x in xy)): hard.append(f'{lid}: visible, with no position'); continue
                if not (0 <= xy[0] < W and 0 <= xy[1] < H): hard.append(f'{lid}: ({xy[0]:.0f}, {xy[1]:.0f}) is outside the picture'); continue
                u = l.get('uncertainty_px'); u = 0 if u is None else u; lim = max(UNC_PX, UNC * G.head_px(a, w))
                if not (num(u) and u >= 0): hard.append(f'{lid}: uncertainty {u!r} is not a number of pixels from 0 up'); continue
                if u > lim: soft.append(f'{lid}: a stated uncertainty of {u:.0f} px is over {lim:.0f} px ({UNC} of a head height): too uncertain to count as seen'); continue
                if r['_paint'] is not None:
                    x0, y0 = int(round(xy[0])), int(round(xy[1])); rad = PAINT + int(l.get('uncertainty_px') or 0)
                    if not r['_paint'][max(0, y0 - rad):y0 + rad + 1, max(0, x0 - rad):x0 + rad + 1].any(): hard.append(f'{lid}: ({xy[0]:.0f}, {xy[1]:.0f}) is on empty canvas: nothing is drawn there'); continue
                if j not in pts or (pts[j][1] and lid in LM): pts[j] = ((float(xy[0]), float(xy[1])), lid in PROXY, float(l.get('uncertainty_px') or 0), lid)
            F.append(rec('ART-02', 'FAIL' if hard else 'NEEDS REVIEW' if soft else 'PASS', sid, [a, b], w, E2, '; '.join(hard + soft) or f"{len(pts)} point(s) seen" + (f", {len(settled)} accounted for as covered or out of frame" if settled else '')))
            need = [j for j in REQUIRED if G.inside(G.px(a, w).get(j)) and j not in settled and (j not in pts or pts[j][1]) and G.cover(a, w, j) != 'covered']
            F.append(rec('ART-05', 'NEEDS REVIEW' if need or not pts else 'PASS', sid, [a, b], w, E5, ('nothing was observed of this actor: they are not checked. ' if not pts else '') + (f"in the picture and uncovered in the guide, not observed: {', '.join(need)}" if need else '') or 'all observed'))
            if not hard: seen.setdefault((sid, r['_layer'], w), []).append(dict(a=a, b=b, sha=r['cel']['sha256'], pts=pts, hold=A[w].get('hold'), im=r['_im']))
    # ---- per actor over the shot: copies, registration, motion
    for (sid, lay, w), X in seen.items():
        X.sort(key=lambda x: x['a']); a0, b0 = X[0]['a'], X[-1]['b']; has = [x for x in X if x['pts']]
        E6 = "landmarks are observations of the drawing: not the guide's own numbers, and not moving between two exposures of the same file"
        if has:
            D = [float(np.linalg.norm(np.array(xy) - np.array(G.px(x['a'], w)[j][:2]))) for x in has for j, (xy, px_, _, _) in x['pts'].items() if j in G.px(x['a'], w) and not px_]; bad6 = []
            if len(has) >= 3 and D and max(D) <= COPY: bad6.append(f"all {len(D)} points on {len(has)} exposures are within {max(D):.2f} px of the guide's own numbers: copied, not observed")
            for x, y in zip(has, has[1:]):
                mv = [float(np.linalg.norm(np.array(y['pts'][j][0]) - np.array(x['pts'][j][0]))) - x['pts'][j][2] - y['pts'][j][2] for j in x['pts'] if j in y['pts']]
                if x['sha'] == y['sha'] and mv and max(mv) > 1.0: bad6.append(f"frames {x['a']} and {y['a']} are the same file and the landmarks move {max(mv):.1f} px more than their stated uncertainty between them"); break
                if x['im'] is None or y['im'] is None or x['im'].shape != y['im'].shape: continue
                rad = int(max(12, 0.6 * G.head_px(x['a'], w))); same = []
                for j in x['pts']:
                    if j not in y['pts']: continue
                    (px_, py_), (qx, qy) = x['pts'][j][0], y['pts'][j][0]; d = math.hypot(qx - px_, qy - py_)
                    if d <= max(3.0, x['pts'][j][2] + y['pts'][j][2] + 2): continue
                    x0, x1 = int(min(px_, qx)) - rad, int(max(px_, qx)) + rad; y0, y1 = int(min(py_, qy)) - rad, int(max(py_, qy)) + rad; x0, y0 = max(0, x0), max(0, y0)
                    if np.array_equal(x['im'][y0:y1, x0:x1], y['im'][y0:y1, x0:x1]): same.append((d, x['pts'][j][3]))
                if same: d, lid = max(same); bad6.append(f"frames {x['a']} to {y['a']}: {lid} is said to move {d:.1f} px, and the drawing is pixel for pixel the same around it on both: not an observation"); break
            F.append(rec('ART-06', 'FAIL' if bad6 else 'PASS', sid, [a0, b0], w, E6, '; '.join(bad6) or 'observed points differ from the guide by small, varying amounts, and move only where the file changes'))
            if bad6: continue
        E3 = f'an observed point is within {REG} head heights of where the guide puts that joint (over {REG_FAIL}: not registered)'
        for x in has:
            hp = G.head_px(x['a'], w); rr = []
            for j, (xy, proxy, unc, lid) in x['pts'].items():
                if proxy: continue
                ds = [float(np.linalg.norm(np.array(xy) - np.array(G.px(n, w)[j][:2]))) for n in range(x['a'], x['b'] + 1) if j in G.px(n, w)]
                if ds: rr.append((max(0.0, min(ds) - unc) / hp, lid, min(ds)))
            if not rr: F.append(rec('ART-03', 'NEEDS REVIEW', sid, [x['a'], x['b']], w, E3, 'only a proxy was observed: where the joint sits is not judged')); continue
            k, lid, d = max(rr); F.append(rec('ART-03', 'PASS' if k <= REG else 'NEEDS REVIEW' if k <= REG_FAIL else 'FAIL', sid, [x['a'], x['b']], w, E3, f"furthest: {lid}, {d:.1f} px from its joint ({k:.2f} head heights; a head is {hp:.0f} px here)"))
        E4 = f'the point moves as the guide moves the joint, the camera taken out: planned motion over {MOVE_MIN} head heights shows (at least {GAIN_MIN:.0%} of it, within {ERR:.0%}); it does not move where the guide holds it'
        if len(has) < 2: F.append(rec('ART-04', 'NEEDS REVIEW', sid, [a0, b0], w, E4, f'{len(has)} exposure(s) with anything observed: motion cannot be judged')); continue
        bad4 = []; most = 0.0; pairs = 0; only_proxy = True; best = None
        for j in sorted({j for x in has for j in x['pts']}):
            S = [x for x in has if j in x['pts'] and j in G.px(x['a'], w)]
            if len(S) < 2: continue
            def plan(ref, x):
                st = G.still(ref['a'], x['a'], w, j)
                if st is None: return None
                return np.array(G.px(x['a'], w)[j][:2]) - np.array(st), np.array(st) - np.array(G.px(ref['a'], w)[j][:2])
            todo = []
            for i in range(1, len(S)):
                x = S[i]; thr = max(MOVE_PX, MOVE_MIN * G.head_px(x['a'], w)); todo.append((S[0], x))
                for k in range(i - 1, 0, -1):
                    pc = plan(S[k], x)
                    if pc is not None and float(np.linalg.norm(pc[0])) >= thr: todo.append((S[k], x)); break
            for ref, x in todo:
                pc = plan(ref, x)
                if pc is None: continue
                p, cam = pc; dr = np.array(x['pts'][j][0]) - (np.array(ref['pts'][j][0]) + cam)
                L = float(np.linalg.norm(p)); thr = max(MOVE_PX, MOVE_MIN * G.head_px(x['a'], w)); pairs += 1; most = max(most, L / thr); only_proxy = only_proxy and x['pts'][j][1]
                lid = x['pts'][j][3]; say = f"{lid}, frames {ref['a']} to {x['a']}: planned ({p[0]:+.1f}, {p[1]:+.1f}) px, drawn ({dr[0]:+.1f}, {dr[1]:+.1f}) px" + (f", camera alone ({cam[0]:+.1f}, {cam[1]:+.1f})" if np.linalg.norm(cam) >= 1 else '')
                if L >= thr:
                    gain = float(dr @ p / (p @ p)); err = float(np.linalg.norm(dr - p))
                    if gain < GAIN_MIN or err > ERR * L: bad4.append((err / L, say + f": {gain:.0%} of the planned motion along its direction, {err:.1f} px off it", x['a']))
                    elif best is None or L > best[0]: best = (L, say + f": {gain:.0%} of it")
                elif float(np.linalg.norm(dr - p)) > thr: bad4.append((float(np.linalg.norm(dr - p)) / thr, say + ': it moves where the guide holds it', x['a']))
        if not pairs: F.append(rec('ART-04', 'NEEDS REVIEW', sid, [a0, b0], w, E4, 'no point was observed on two exposures: motion cannot be judged')); continue
        if bad4:
            bad4.sort(reverse=True); F.append(rec('ART-04', 'FAIL', sid, [a0, b0], w, E4, f"{len(bad4)} of {pairs} comparison(s) fail, from frame {min(b_[2] for b_ in bad4)}. Worst: {bad4[0][1]}" + (' (by a proxy)' if only_proxy else ''))); continue
        if most < 1:
            why = next((x['hold'] for x in X if x.get('hold')), None) or ('declared by the plan' if (sid, w) in holds else None)
            F.append(rec('ART-04', 'PASS' if why and not only_proxy else 'NEEDS REVIEW', sid, [a0, b0], w, E4, f"still by plan for the whole shot, and drawn still ({pairs} comparison(s))" + (f"; hold: {why}" if why else '; no hold is declared for them') + ('; by a proxy only' if only_proxy else ''))); continue
        F.append(rec('ART-04', 'NEEDS REVIEW' if only_proxy else 'PASS', sid, [a0, b0], w, E4, f"{pairs} comparison(s) agree with the guide. Largest planned move: {best[1] if best else 'under the limit'}" + ('. By a proxy only: a person confirms' if only_proxy else '')))
    # ---- the plan's ledger: who is drawn on which frames, stated by the plan and never by the observations
    E7 = "every actor and exposure on the plan's ledger of cels has an observation, and nothing is observed that is not on it"
    if expected is None: F.append(rec('ART-07', 'NEEDS REVIEW', None, [0, 0], None, E7, "no ledger of expected cels was given: who should be in the drawings, and on which frames, is not checked. An actor or an exposure left out of the records is not noticed"))
    else:
        want = {e for e in expected if scope is None or e[0] in scope}; have = set()
        for r in good:
            a, b = r['exposure']; have |= {(r['shot'], x.get('actor_id'), a, b) for x in r.get('actors', []) if isinstance(x, dict) and x.get('actor_id') in r['_members']}
        if scope is not None: have = {h for h in have if h[0] in scope}
        if not want: F.append(rec('ART-07', 'FAIL', None, [0, 0], None, E7, f"the ledger has nothing for {', '.join(sorted(scope or []))}: nothing can be checked against it"))
        for sid, w in sorted({e[:2] for e in want | have}):
            mine = sorted(e[2:] for e in want if e[:2] == (sid, w)); seen_ = {e[2:] for e in have if e[:2] == (sid, w)}; miss = [e for e in mine if e not in seen_]; extra = sorted(seen_ - set(mine)); span = [min(e[0] for e in mine + extra), max(e[1] for e in mine + extra)]
            def runs(X): return ', '.join(f'{x[0]} to {x[1]}' for x in X[:6]) + (f' and {len(X) - 6} more' if len(X) > 6 else '')
            if miss or extra: F.append(rec('ART-07', 'FAIL', sid, span, w, E7, '; '.join(([f"{len(miss)} of the {len(mine)} exposure(s) the plan has {w} drawn on have no observation of them: frames {runs(miss)}"] if miss else []) + ([f"observed on {len(extra)} exposure(s) the plan does not have: frames {runs(extra)}"] if extra else []))))
            else: F.append(rec('ART-07', 'PASS', sid, span, w, E7, f"all {len(mine)} exposure(s) the plan has {w} drawn on are observed, and no other"))
    return F


def table(F):
    out = ['| Shot | Actor | Rule | Verdict | Frames | Observed |', '|---|---|---|---|---|---|']
    for f in sorted(F, key=lambda f: (str(f['shot']), str(f['who']), f['rule'], f['frames'][0])): out.append(f"| {f['shot']} | {f['who'] or ''} | {f['rule']} | {f['verdict']} | {f['frames'][0]} to {f['frames'][1]} | {f['observed']} |")
    return '\n'.join(out)


def summary(F):
    """one line per actor and rule: the worst verdict and how many findings of each kind"""
    K = {}
    for f in F: K.setdefault((str(f['shot']), str(f['who'] or '(record)'), f['rule']), []).append(f['verdict'])
    return [f"{s} {w} {r}: {worst(v)} ({', '.join(f'{v.count(k)} {k}' for k in ('FAIL', 'NEEDS REVIEW', 'PASS') if v.count(k))})" for (s, w, r), v in sorted(K.items())]


if __name__ == '__main__':
    A = sys.argv[1:]; cels = holds = None
    if '--cels' in A: i = A.index('--cels'); cels = A[i + 1]; del A[i:i + 2]
    if '--holds' in A: i = A.index('--holds'); holds = json.loads(Path(A[i + 1]).read_text()); del A[i:i + 2]
    expected = scope = None
    if '--shots' in A: i = A.index('--shots'); scope = set(A[i + 1].split(',')); del A[i:i + 2]
    if '--expected' in A:
        i = A.index('--expected'); t = Path(A[i + 1]).read_text(); del A[i:i + 2]
        try: expected = ledger(json.loads(t) if t.lstrip()[:1] in '[{' and '\n{' not in t.strip() else [json.loads(l) for l in t.splitlines() if l.strip()])
        except ValueError as e: print(f'ART-07 FAIL: {e}'); sys.exit(1)
    if len(A) < 2: sys.exit(__doc__)
    pack = Path(A[0]); M = json.loads((pack / 'guides.json').read_text()); mv = pack / 'movement.json'
    if hashlib.sha256(mv.read_bytes()).hexdigest() != M['movement']['sha256']: print('ART-00 FAIL: movement.json in the pack is not the movement the pack says it was made of'); sys.exit(1)
    F = check(M, json.loads(mv.read_text()), json.loads(Path(A[1]).read_text()), cels, holds, expected, scope); v = verdict(F)
    text = f"# Each actor in the drawings ({RULES}): {v}\n{sum(f['verdict'] == 'FAIL' for f in F)} fail, {sum(f['verdict'] == 'NEEDS REVIEW' for f in F)} for a person, {sum(f['verdict'] == 'PASS' for f in F)} pass\n\n" + '\n'.join(summary(F)) + '\n\n' + table(F) + '\n'
    if len(A) > 2: Path(A[2]).write_text(text)
    print(text if len(A) < 3 else '\n'.join(text.split('\n')[:2] + summary(F))); sys.exit(1 if v == 'FAIL' else 0)
