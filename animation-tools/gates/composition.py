"""SOURCE COMPOSITION GATE (cmp-1). composition.py PLAN.py BAKE.json RECORDS_DIR [REPORT.md]
A shot made from a source panel is framed the way the panel is framed, or the plan says why not and a person decides.
Measured from the baked camera and joints, frame by frame, against the panel's own record (the analyser's reading of that panel:
its `camera` sentence, and for each character a box in percent of the panel and a `facing` sentence). The plan's words are not evidence.

  CMP-00 record     a shot with a source panel has that panel's record, and the record shows the shot's subject. No record: NEEDS REVIEW.
  CMP-01 plan       the shot size the plan states is the size the record states. Different: FAIL, or NEEDS REVIEW when the plan gives
                    its reason (src_differs='...'). A record that states no size in words this can read: NEEDS REVIEW.
  CMP-02 measured   the size the record states is what the camera shows: the subject's head as a share of the picture's height, on the
                    middle half of the shot's frames, in the camera gate's own bands (grey3d/camera_gate.py SIZE, one table for both
                    gates). Outside the band: FAIL. Within EDGE of the band's edge: NEEDS REVIEW.
  CMP-03 facing     the subject faces the side of the screen the record says (left or right). Opposite: FAIL. A record that says
                    neither or both: NEEDS REVIEW. A plan may state flip='reason': NEEDS REVIEW.
  CMP-04 place      the subject sits in the same third of the frame, left to right, as in the panel. Opposite thirds: FAIL.
                    Neighbouring thirds: NEEDS REVIEW (a tall panel does not map onto a wide frame exactly).
  CMP-05 whole      where the record states a full shot, the subject is in the picture from head to foot. Cut on more than a tenth of
                    the shot's frames: FAIL.
  CMP-06 view       the subject is seen from the side the record says: frontal, three-quarter, profile or from behind, measured as the
                    turn, seen from above, between where the face points and the line from the head to the camera (a head tipped
                    up or down is still a profile or a three-quarter view). Outside the band: FAIL; within VIEW_EDGE degrees of it:
                    NEEDS REVIEW. A face pointing nearly straight up or down has no turn to measure: NEEDS REVIEW. A record that
                    names no view: no finding.
The subject is the shot's `focus` actor, found in the record through the plan's SOURCE_CAST {actor: a word of the record's name for them}.
A size the record states that the camera gate has no band of its own for is read as the nearest one (BAND_OF). Diagnostic defaults.
What this does not do: it does not look at pictures (it trusts the record's box and words), it does not judge expression or acting,
and it judges only left to right, never up and down, because panels are tall and the frame is wide."""
import sys, json, re, math, hashlib
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parent.parent / 'grey3d'), str(Path(__file__).resolve().parent)]
import cam as CAM
from camera_gate import SIZE as HEAD   # head height as a share of picture height, per shot size: the camera gate's table, not a second one
RULES = 'cmp-2'; W, H = 1280, 720
BAND_OF = {'medium close-up': 'close-up'}   # the record's word -> the camera gate's band
HEAD_OF_HEIGHT = 0.135                      # a head as a share of a figure's height: the camera gate's own figure
EDGE = 0.10          # share of a band's edge value: this near outside is for a person, further is a fail
THIRDS = (38.0, 62.0)  # percent of the width: left of the first is the left third, right of the second the right third
FACE_MIN = 0.25      # the nose must lie this share of a head radius to one side of the head's centre to count as facing that side
WORDS = [('extreme close-up', r'extreme close[- ]up'), ('medium close-up', r'medium close[- ]up'), ('close-up', r'close[- ]up'), ('medium', r'medium shot|medium(?! close)|waist[- ]up|mid[- ]shot'),
         ('full', r'full[- ]body|full shot|full figure|head to (?:toe|foot)'), ('wide', r'wide|long shot|establishing')]
PLAN_WORDS = {'insert': 'extreme close-up', 'extreme wide': 'wide'}
VIEW = {'frontal': (0, 35), 'three-quarter': (25, 65), 'profile': (60, 115), 'from behind': (110, 180)}   # degrees of turn, seen from above, between where the face points and the line from the head to the camera
VIEW_WORDS = [('three-quarter', r'three[- ]quarter'), ('profile', r'profile'), ('from behind', r'from behind|back view|seen from the back|back to (?:the )?(?:viewer|camera)'), ('frontal', r'frontal|straight[- ]on|head[- ]on|toward the viewer|facing the viewer|directly toward')]
VIEW_EDGE = 10.0
CUT_MAX = 0.10       # share of a full shot's frames on which the head or a foot may be outside the picture


def rec(rule, verdict, shot, frames, expected, observed): return dict(rule=rule, verdict=verdict, shot=shot, frames=list(frames), expected=expected, observed=observed)
def verdict(F): return 'FAIL' if any(f['verdict'] == 'FAIL' for f in F) else 'NEEDS REVIEW' if any(f['verdict'] == 'NEEDS REVIEW' for f in F) else 'PASS'


def size_of(text):
    """the first shot size a sentence states, or None"""
    t = (text or '').lower(); best = None
    for name, pat in WORDS:
        m = re.search(pat, t)
        if m and (best is None or m.start() < best[0]): best = (m.start(), name)
    return best[1] if best else None


def side_of(text):
    """'left', 'right' or None: which side of the picture a facing sentence says, when it says exactly one"""
    t = (text or '').lower(); t = re.sub(r"(his|her|their|the man's|the woman's) (own )?(left|right)", '', t)
    l, r = bool(re.search(r'\bleft\b', t)), bool(re.search(r'\bright\b', t))
    return 'left' if l and not r else 'right' if r and not l else None


def view_of(*texts):
    """the first view a record names (its camera sentence, then the character's facing), or None"""
    for t in texts:
        t = (t or '').lower(); best = None
        for name, pat in VIEW_WORDS:
            m = re.search(pat, t)
            if m and (best is None or m.start() < best[0]): best = (m.start(), name)
        if best: return best[1]
    return None


def frames_of(B, shots, s):
    T0 = shots[0]['t'][0]; c = lambda t: int(math.ceil((t - T0) * B['fps'] - 1e-6)); return c(s['t'][0]), c(s['t'][1]) - 1


def measure(B, a, b, who):
    """per frame the subject is baked on: (frame, head as a share of picture height, head x in percent of width, body x, nose side in head radii,
    degrees between the face and the line to the camera, head top and both feet inside the picture)"""
    out = []; h = B['h'][who]
    for n in range(a, b + 1):
        f = B['frames'][n]; J = f['J'].get(who)
        if not J or any(x not in J for x in ('head', 'hip', 'nose')): continue      # coverage() reports these frames; they are never dropped in silence
        e, l = np.array(f['eye'], float), np.array(f['look'], float); P = lambda p: CAM.project(e, l, f['fov'], f.get('roll', 0) or 0, np.array(p, float), W, H)
        hp, k = P(J['head'])
        if k <= 0: continue
        r = max(1e-6, 0.065 * h * k); np_, _ = P(np.array(J['head'], float) + np.array(J['nose'], float) * 0.065 * h); bp, _ = P((np.array(J['head']) + np.array(J['hip'])) / 2)   # J['nose'] is the way the face points, a direction: the nose is one head radius along it
        to = (e - np.array(J['head'], float))[[0, 2]]; nz = np.array(J['nose'], float); flat = nz[[0, 2]]
        ang = math.degrees(math.acos(max(-1, min(1, float(flat @ to) / (np.linalg.norm(flat) * np.linalg.norm(to)))))) if np.linalg.norm(flat) > 0.3 * np.linalg.norm(nz) and np.linalg.norm(to) > 1e-6 else None
        top, _ = P(np.array(J['head'], float) + np.array([0, 0.09 * h, 0])); feet = [P(J[x])[0] for x in ('Lankle', 'Rankle') if x in J]; whole = len(feet) == 2 and top[1] >= 0 and all(0 <= q[0] <= W and q[1] <= H for q in feet) and 0 <= hp[0] <= W
        out.append((n, k * HEAD_OF_HEIGHT * h / H, 100 * hp[0] / W, 100 * bp[0] / W, (np_[0] - hp[0]) / r, ang, whole))
    return out


def coverage(B, a, b, who, need):
    """frames of the shot on which the subject cannot be measured, and why: [(frame, reason)]"""
    out = []
    for n in range(a, b + 1):
        f = B['frames'][n]; J = f['J'].get(who)
        if not J: out.append((n, 'not in the movement file')); continue
        lack = [x for x in need if x not in J]
        if lack: out.append((n, 'without ' + ', '.join(lack))); continue
        _, k = CAM.project(np.array(f['eye'], float), np.array(f['look'], float), f['fov'], f.get('roll', 0) or 0, np.array(J['head'], float), W, H)
        if k <= 0: out.append((n, 'behind the camera'))
    return out


def check(B, P, records):
    """records: {panel id: record dict}. Shots without a source panel are not judged here."""
    F = []; shots = P.SHOTS; cast = getattr(P, 'SOURCE_CAST', {})
    for s in shots:
        panels = [x.strip() for x in str(s.get('panel', 'new')).split(',') if x.strip() and x.strip() != 'new']
        if not panels: continue
        a, b = frames_of(B, shots, s); sid = s['id']; who = s.get('focus'); R = records.get(panels[0])
        E0 = "the shot's source panel has a record, and the record shows the shot's subject"
        if R is None: F.append(rec('CMP-00', 'NEEDS REVIEW', sid, [a, b], E0, f"no record was given for panel {panels[0]}: the framing of this shot is not checked against its source")); continue
        word = cast.get(who); ch = next((c for c in R.get('characters', []) if word and word.lower() in c.get('who', '').lower()), None)
        src = size_of(R.get('camera')); plan = PLAN_WORDS.get(s.get('size'), s.get('size')); why = s.get('src_differs')
        E1 = 'the shot size the plan states is the size the panel record states'
        if src is None: F.append(rec('CMP-01', 'NEEDS REVIEW', sid, [a, b], E1, f"the record of {panels[0]} states no shot size in words this can read (\"{(R.get('camera') or '')[:90]}\"); the plan says {s.get('size')}"))
        elif plan != src: F.append(rec('CMP-01', 'NEEDS REVIEW' if why else 'FAIL', sid, [a, b], E1, f"the plan says {s.get('size')}; the record of {panels[0]} says {src}" + (f". The plan's reason: {why}" if why else '. The plan gives no reason')))
        else: F.append(rec('CMP-01', 'PASS', sid, [a, b], E1, f"both say {src}"))
        if ch is None:
            F.append(rec('CMP-00', 'PASS' if not R.get('characters') else 'NEEDS REVIEW', sid, [a, b], E0, f"the record of {panels[0]} shows no character" if not R.get('characters') else f"the record of {panels[0]} shows {len(R['characters'])} character(s), none found as {who} (SOURCE_CAST word: {word!r}); size, facing and place of the subject are not checked")); continue
        F.append(rec('CMP-00', 'PASS', sid, [a, b], E0, f"{who} is \"{ch['who'][:40]}\" in the record of {panels[0]}" + (f" (record sha256 {R['_sha256'][:12]})" if R.get('_sha256') else '')))
        full = BAND_OF.get(src or plan, src or plan) == 'full'; miss = coverage(B, a, b, who, ('head', 'hip', 'nose') + (('Lankle', 'Rankle') if full else ())); dec = s.get('absent') or {}
        told = {n for n in range(a, b + 1) if dec.get('over') and dec.get('why') and dec['over'][0] - 1e-6 <= B['frames'][n]['t'] <= dec['over'][1] + 1e-6}; und = [(n, w) for n, w in miss if n not in told]
        E7 = "the subject is in the movement file, in front of the camera, with the joints the measures need, on every frame of the shot; or the plan says over which times it is absent and why (absent=dict(over=(t0, t1), why='...'))"
        kinds = lambda L: '; '.join(f"{sum(1 for _, w in L if w == k)} frame(s) {k}" for k in dict.fromkeys(w for _, w in L))
        if und: F.append(rec('CMP-07', 'FAIL', sid, [und[0][0], und[-1][0]], E7, f"{who} cannot be measured on {len(und)} of {b - a + 1} frame(s), from frame {und[0][0]}: {kinds(und)}. The plan declares no absence there"))
        elif miss: F.append(rec('CMP-07', 'NEEDS REVIEW', sid, [miss[0][0], miss[-1][0]], E7, f"{who} cannot be measured on {len(miss)} of {b - a + 1} frame(s) ({kinds(miss)}), as the plan declares: {dec['why']}"))
        else: F.append(rec('CMP-07', 'PASS', sid, [a, b], E7, f"{who} is measured on all {b - a + 1} frame(s)"))
        M = measure(B, a, b, who)
        if not M: F.append(rec('CMP-02', 'FAIL', sid, [a, b], 'the subject is in front of the camera', f"{who} is not in front of the camera on any frame of the shot")); continue
        q = len(M) // 4; mid = M[q:len(M) - q] or M; head = float(np.median([m[1] for m in mid])); want = src or plan; band = BAND_OF.get(want, want)
        E2 = f"the camera shows the size the record states ({want}): the subject's head is {HEAD[band][0] * 100:.0f}% to {min(HEAD[band][1], 9) * 100:.0f}% of the picture's height" if band in HEAD else 'a stated size the camera gate has a band for'
        if band in HEAD:
            lo, hi = HEAD[band]; fits = [k for k, (x, y) in HEAD.items() if x <= head <= y and k != 'over-shoulder']
            if lo <= head <= hi: v_ = 'PASS'
            elif lo * (1 - EDGE) <= head <= hi * (1 + EDGE): v_ = 'NEEDS REVIEW'
            else: v_ = 'FAIL'
            F.append(rec('CMP-02', v_, sid, [mid[0][0], mid[-1][0]], E2, f"{who}'s head is {head * 100:.0f}% of the picture's height" + (f": that is {' or '.join(fits)}" if fits else '')))
        else: F.append(rec('CMP-02', 'NEEDS REVIEW', sid, [mid[0][0], mid[-1][0]], E2, f"the record says {want}, a size with no band; {who}'s head is {head * 100:.0f}% of the picture's height"))
        fs = side_of(ch.get('facing')); nose = float(np.median([m[4] for m in mid])); got_side = 'left' if nose < -FACE_MIN else 'right' if nose > FACE_MIN else 'neither side (toward or away from the camera)'
        E3 = 'the subject faces the side of the screen the record says'
        if fs is None: F.append(rec('CMP-03', 'NEEDS REVIEW', sid, [mid[0][0], mid[-1][0]], E3, f"the record does not say one side (\"{(ch.get('facing') or '')[:80]}\"); in the frame {who} faces {got_side}"))
        elif got_side == fs: F.append(rec('CMP-03', 'PASS', sid, [mid[0][0], mid[-1][0]], E3, f"{fs} in both"))
        elif got_side.startswith('neither') or s.get('flip'): F.append(rec('CMP-03', 'NEEDS REVIEW', sid, [mid[0][0], mid[-1][0]], E3, f"the record says {fs}; in the frame {who} faces {got_side}" + (f". The plan's reason: {s['flip']}" if s.get('flip') else '')))
        else: F.append(rec('CMP-03', 'FAIL', sid, [mid[0][0], mid[-1][0]], E3, f"the record says {fs}; in the frame {who} faces {got_side}"))
        if band == 'full':
            cut = sorted({m[0] for m in M if not m[6]} | {n for n, _ in und}); F.append(rec('CMP-05', 'FAIL' if len(cut) > CUT_MAX * (b - a + 1) else 'PASS', sid, [a, b], f'a full shot shows the subject from head to foot (cut, or not there to be seen, on at most {CUT_MAX:.0%} of the frames)', f"{who} is cut by the edge of the picture or cannot be seen whole on {len(cut)} of {b - a + 1} frame(s)" + (f', from frame {cut[0]}' if cut else '')))
        vw = view_of(R.get('camera'), ch.get('facing'))
        if vw:
            angs = [m[5] for m in mid if m[5] is not None]; lo, hi = VIEW[vw]; E6 = f'the subject is seen as the record says ({vw}): seen from above, the face is turned {lo} to {hi} degrees away from the camera'
            if len(angs) < len(mid) / 2: F.append(rec('CMP-06', 'NEEDS REVIEW', sid, [mid[0][0], mid[-1][0]], E6, f"{who}'s face points nearly straight up or down on most frames: there is no turn to measure"))
            else:
                ang = float(np.median(angs)); got_v = ' or '.join(k for k, (x, y) in VIEW.items() if x <= ang <= y)
                F.append(rec('CMP-06', 'PASS' if lo <= ang <= hi else 'NEEDS REVIEW' if lo - VIEW_EDGE <= ang <= hi + VIEW_EDGE else 'FAIL', sid, [mid[0][0], mid[-1][0]], E6, f"{who}'s face is turned {ang:.0f} degrees away from the camera: that is {got_v}"))
        box = ch.get('box'); E4 = 'the subject sits in the same third of the frame, left to right, as in the panel'
        if not (isinstance(box, list) and len(box) == 4): F.append(rec('CMP-04', 'NEEDS REVIEW', sid, [a, b], E4, 'the record gives no box for the subject')); continue
        third = lambda x: 0 if x < THIRDS[0] else 2 if x > THIRDS[1] else 1; name = ('left', 'middle', 'right')
        sx = (box[0] + box[2]) / 2; close = band in ('extreme close-up', 'close-up'); gx = float(np.median([m[2] if close else m[3] for m in mid])); d = abs(third(sx) - third(gx))
        F.append(rec('CMP-04', 'PASS' if d == 0 else 'NEEDS REVIEW' if d == 1 else 'FAIL', sid, [mid[0][0], mid[-1][0]], E4, f"panel: centre of the subject's box at {sx:.0f}% of the width ({name[third(sx)]} third); frame: {who}'s {'head' if close else 'body'} at {gx:.0f}% ({name[third(gx)]} third)"))
    return F


def load_records(folder):
    R = {}
    for p in sorted(Path(folder).glob('*.json')) if folder and Path(folder).is_dir() else []:
        try: d = json.loads(p.read_text())
        except Exception: continue
        if isinstance(d, dict) and d.get('panel'): d['_sha256'] = hashlib.sha256(p.read_bytes()).hexdigest(); R[d['panel']] = d
    return R


def table(F):
    L = ['| Shot | Rule | Verdict | Frames | Observed |', '|---|---|---|---|---|']
    return '\n'.join(L + [f"| {f['shot']} | {f['rule']} | {f['verdict']} | {f['frames'][0]} to {f['frames'][1]} | {f['observed']} |" for f in F])


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit('usage: python3 composition.py PLAN.py BAKE.json RECORDS_DIR [REPORT.md]')
    import planfile
    P = planfile.load(sys.argv[1]); B = json.loads(Path(sys.argv[2]).read_text()); F = check(B, P, load_records(sys.argv[3])); v = verdict(F) if F else 'NEEDS REVIEW'
    out = f"# Source composition ({RULES}): {v}\n\n{sum(f['verdict'] == 'FAIL' for f in F)} fail, {sum(f['verdict'] == 'NEEDS REVIEW' for f in F)} for a person, {sum(f['verdict'] == 'PASS' for f in F)} pass\n\n" + table(F) + '\n'
    if len(sys.argv) > 4: Path(sys.argv[4]).write_text(out)
    print(out); sys.exit(1 if v == 'FAIL' else 0)
