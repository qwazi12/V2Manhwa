"""ASSEMBLED-CHARACTER GATE: is the picture that was put together really this body, whole, in this pose?

A sound skeleton proves nothing about the drawing hung on it. This gate takes the finished frame, one mask for every drawn part (parts-1),
the posed skeleton and the camera, and judges the PIXELS against the body. It starts from the parts and seams the body MUST have
(character/parts.py and the sheet's costume), never from the parts it happens to be given, and never from the union of them: a boot off its
leg leaves the union looking fine.

    judge(evidence, base, skel, joints, projection, sheet, actor, facing, bound, ...) -> findings        ASM rules, and SKL-03 to 05

EVIDENCE is parts-2 (FOUNDATION.md). Two sides that must come from two places:
  expected   which parts there are and which are hidden: from the skeleton, the sheet, the plan and the camera. derive_expected() makes the list;
             the gate derives it again and compares, so a list that leaves a part out does not help
  observed   what was found in the picture. What `source` and `observer.name` say about themselves proves nothing: see TRUST
What revision 2 leaves open, as this gate reads it:
  observed part `id` = the id of the expected part it claims to be. amodal: the whole drawn part, needed for widths, overlaps and hidden gaps
  expected part may carry "reuse_of": id and "reason" when its drawing is taken from the other side
  "lighting"   a palette name of the sheet, "neutral" when left out
  observed part may carry "shows": "palm"|"back", what an observer saw of a hand
  "figure": {"path", "sha256"}   optional silhouette of everything drawn, for a picture whose background is not one plain colour. It is a claim: checked against
             the pixels, and never used in their place
  bound_to values are SHA-256 strings, or {"sha256": ...}
Things that are not this body (props, other people, a shadow) are expected parts with another `actor`.

TRUST. An observation is evidence only when studio/observer.py says so: trusted(record, picture_sha256, clock, artifact, units) -> (bool, why).
  record = the `observed` block, whole; clock = {shot, frame, i, fps}; artifact = the `bound_to` of the evidence (ASM-01 holds it against what is current);
  units = the ids of the parts owed: every part this body has, whatever the evidence lists, and the parts of others that it expects. It must answer True and nothing
  like it. An observer sees only the picture and cannot name layers, so a trusted one may leave `layer` out.
  The raw observation is not enriched with layer labels; a separate caller observation_mapping binds it to those canonical layers and clock.
Anything else, and a missing module, is untrusted: the rules still run and still FAIL, but what would have passed is NEEDS REVIEW with evidence kind "proxy"
  (ASM-01, which this file measures itself on the files, excepted), and ASM-15 says why. So a picture without a trusted observer always needs a person.

IDENTITY. bound["layers"] is the canonical list, from the caller and never from the evidence: one row {id, version, fingerprint, sha256, actor, side, part} for
each drawn part (a layer that holds several parts has several rows). The id of a part is actor.side.part.

PIXELS. A pixel in the colour of the background is ambiguous: nobody can say it is paint. It never counts as a part, as a joint or as cover, however few they are.
A cut across a part or a joint is a FAIL on a plain background when the part's own colour is not the background's, else NEEDS REVIEW.

REVIEWS. What pixels cannot settle is NEEDS REVIEW. The CALLER may hand over signed reviews (common.reviewed, studio/signer.py): each covers one
finding, one picture and its units, and nothing beyond them. It never touches a FAIL, nor missing evidence (ASM-01; ASM-02 unless the only thing open there is
that no trusted observer looked).

HIDDEN PARTS. The proof this gate accepts (ASM-13) is exactly: where the body and camera put the part, and the mask of strictly nearer parts that show
there and cover all of it. A whole mask handed in with the claim must lie in that same place and may not be another part's. Every measurement on such a part is then NOT APPLICABLE, with the reason; it is never counted as measured.
Amodal masks can only come from the drawn layers, never from a picture: lengths of ink, widths and overlaps rest on them.

NOT JUDGED: which way the face looks, facial features (see character/notmodelled.py), the outline of torso and pelvis, hand and foot width, line quality, style."""
import json, math
from pathlib import Path
import cv2, numpy as np
from common import Camera, Tally, finding, guarded, point, register, reviewed, sha_bytes, sha_data, stamp, unit, verdict
import provenance as PV, parts as PT, skeleton as SK
try: import observer as OBSERVER          # studio/observer.py. Tests put their own in its place; nothing in production can
except ImportError: OBSERVER = None

VERSION = 'asm-5'; FORMAT = 'parts-2'
# Lengths are shares of the body's standing height as it would be drawn at that joint's depth, so they hold at any size and distance.
# ALL are engineering choices made on plain test figures. None has been tuned on real drawings: they need a reviewer.
TOL = dict(
    joint=.025,          # a marked joint from its projected joint (about 4 cm on an adult)
    finger=.012,         # a finger point relative to the wrist, against the skeleton's (about one finger's width)
    on_part=.004,        # a mark from its own drawn part, never under 2 pixels
    gap=.003,            # space between two parts that must join, never under 1 pixel
    shared=.012,         # the same joint as marked on the two parts that meet there: a part that slid, still overlapping
    seam=.5,             # the parts must touch over this share of the narrower one's width
    swallowed=.75,       # an overlap larger than this share of the smaller part is one part sunk into the other
    length=.10,          # a drawn limb's length against its projected bone (foreshortening included)
    width=.25,           # drawn width against the sheet
    depth=.04,           # parts nearer to each other in depth than this may be painted in either order
    hidden=.95,          # share of a hidden part that its occluders must cover
    finger_pixels=8.,    # from finger to finger: under this, outlines on a pixel grid miscount
    ink_seam=.35,        # the ink that runs on across a joint in the picture: at least this share of the narrower part's width
    rim=1,               # pixels: background colour this near a part's drawn ink is its edge, not a hole
    place=.8,            # how much of a hidden part's whole mask and of its projected place must be the same place
    odd=.02,             # one patch of a part in a colour that is neither the sheet's nor line work: over this share a person looks
    copied=.01,          # pixels: marks nearer than this to every projected joint were not measured
    stray=.0001,         # drawn area no part accounts for, as a share of height squared
    same_shape=.96, same_ink=.95,          # overlap of outlines and correlation of ink that make two limbs one drawing
    hue=16., light=30., colour_share=.6,   # Lab distance to the sheet's colour, and how much of the part must be within it
)
WANT = {
    'ASM-01': 'the evidence is whole, belongs to this picture, is bound to this motion, skeleton, camera and plan, and what was expected and what was observed come from different places',
    'ASM-02': 'every part of the body and costume is there exactly once, in one piece',
    'ASM-03': "every left part is on the body's left joints and every right part on its right joints",
    'ASM-04': 'left and right are two drawings, unless a declared reuse is shown to be correct for this view',
    'ASM-05': 'parts that belong together touch at their joint, across the joint, without a gap and without sinking in',
    'ASM-06': 'every marked joint is on its own drawn part and where the posed skeleton projects',
    'ASM-07': 'each limb is drawn as long as its bone looks from this camera',
    'ASM-08': 'each hand is the correct hand, thumb on the correct side, showing the face (palm or back) the pose turns to the camera',
    'ASM-09': 'each hand has five digits',
    'ASM-10': 'what is nearer the camera is painted in front',
    'ASM-11': "limbs, neck and head have the sheet's drawn width",
    'ASM-12': "every part has the sheet's colour",
    'ASM-13': 'a part said to be hidden or out of frame really is',
    'ASM-14': 'every drawn pixel belongs to a part, and every part is really in the picture, with nothing of it in the colour of the background',
    'ASM-15': 'what was found in the picture was found by a trusted observer that saw only the picture',
}


class Drawn:
    """one part: the expected row, and what was observed under its id"""
    def __init__(self, row, seen, amodal, visible):
        self.row, self.seen, self.id, self.name, self.side, self.actor = row, seen or {}, row['id'], row['name'], row['side'], row['actor']
        self.key = (self.side, self.name); self.state = row.get('state')
        self.marks = {j: np.array(p, float) for j, p in (self.seen.get('landmarks') or {}).items() if point(p, 2)}
        self.whole, self.visible = amodal is not None, visible                      # whole: the mask is the entire drawn part
        self.mask = amodal if amodal is not None else visible; self.area = int(self.mask.sum()) if self.mask is not None else 0
        self.unsure = False
        self.hidden = False                                                         # set only by ASM-13, once the claim is shown to be true
    def __str__(self): return _name(self.key)


def _name(key): return (key[0] + ' ' if key[0] in 'LR' else '') + key[1]


SHOWN = ('visible', 'partial')


class Case:
    """everything the rules read"""
    def __init__(self, evidence, base, skel, joints, projection, sheet, actor):
        self.ev, self.base, self.skel, self.sheet, self.actor = evidence, Path(base), skel, sheet, actor
        self.J = {j: np.array(joints[j], float) for j in SK.JOINTS}; self.cam = Camera(projection); seen = {j: self.cam.project(p) for j, p in self.J.items()}
        self.px = {j: s[0] for j, s in seen.items()}; self.ppm = {j: s[1] for j, s in seen.items()}
        self.costume = {(c['side'], c['name']): c for c in sheet['costume']}; self.expected = list(PT.BODY) + list(self.costume)
        self.observed = evidence.get('observed') if isinstance(evidence.get('observed'), dict) else {}; self.claims = evidence.get('expected') if isinstance(evidence.get('expected'), dict) else {}
        self.independent = False; self.img = None; self.ground = None; self.plain = False; self.bank = None; self.parts = []; self.others = []

    def scale(self, joint): return self.ppm[joint] * self.skel.height          # pixels per standing height at that joint
    def limit(self, name, joint, least=0.): return max(least, TOL[name] * self.scale(joint))
    def lines(self, key):
        """3D lines standing for a part: [(joint a, joint b)]"""
        if key in PT.BODY: return PT.BODY[key].bones
        a = self.costume[key]['anchor']; return ((a, a),)
    def width(self, key):
        """drawn width in metres from the sheet, or None where the sheet's number is not what the camera sees"""
        return self.sheet['widths'][key[1]] if key[1] in PT.WIDE else None
    def one(self, key):
        got = [p for p in self.parts if p.key == key]; return got[0] if len(got) == 1 else None
    def usable(self, key):
        """the part, when it is there once and drawn; or None"""
        p = self.one(key); return p if p is not None and p.area > 0 and p.state in SHOWN else None
    def away(self, key):
        """'occluded' or 'out' when that was shown (ASM-13), else ''"""
        p = self.one(key); return p.state if p is not None and p.hidden else ''
    def rest(self, *but): return [q for q in self.parts + self.others if q not in but]
    def bone(self, a, b): return self.px[b] - self.px[a]
    def crop(self, centre, r):
        x, y = int(round(centre[0])), int(round(centre[1])); r = int(math.ceil(r))
        return slice(max(0, y - r), max(0, min(self.cam.h, y + r + 1))), slice(max(0, x - r), max(0, min(self.cam.w, x + r + 1)))
    def tally(self, rule, need, unit_): return Tally(rule, self.actor, WANT[rule], need, unit_)
    def known(self, p): return p.key in PT.BODY or p.key in self.costume
    def names(self, keys): return [_name(k) for k in keys]


# ---------------------------------------------------------------------------------------------- the expected side
def _spans(c, key):
    """the body part as rounded bars: [(point, point, width in metres)], from the sheet's widths"""
    side, name = key; W = c.sheet['widths']; J = c.J
    if key not in PT.BODY: return [(J[c.costume[key]['anchor']],) * 2 + (.5 * min(W[n] for n in PT.LIMBS),)]          # a costume part's size is not in the sheet: only a small core is certain
    if name == 'torso': return [(J['spine1'], J['chest'], W['torso']), (J['Lshoulder'], J['Rshoulder'], W['upperarm'])] + [(J['chest'], J[s + 'shoulder'], W['upperarm']) for s in 'LR']
    if name == 'pelvis': return [(J['pelvis'], J['spine1'], W['pelvis']), (J['Lhip'], J['Rhip'], W['thigh'])]
    if name == 'head':                                                      # round, but it ends at its two joints
        r = min(W['head'], float(np.linalg.norm(J['head_top'] - J['head']))); up = unit(J['head_top'] - J['head']) * r / 2; return [(J['head'] + up, J['head_top'] - up, r)]
    if name == 'hand': return [(J[side + 'wrist'], J[side + 'hand'], .8 * c.skel.knuckles(side))] + [(J[f'{side}{f}{n}'], J[f'{side}{f}{n + 1}'], W['finger']) for f in PT.FINGERS for n in (1, 2, 3)]
    return [(J[a], J[b], W[name]) for a, b in c.lines(key)]


def _depth_map(c, key, share):
    """distance of the part's near surface from the camera at every pixel, infinite where the part is not"""
    m = np.full((c.cam.h, c.cam.w), np.inf, np.float32); balls = []
    for a, b, width in _spans(c, key):
        for u in np.linspace(0, 1, 4 if width == c.sheet['widths']['finger'] else 12):
            p = a * (1 - u) + b * u; (x, y), k = c.cam.project(p)
            if k > 0 and abs(x) < 1e5 and abs(y) < 1e5: balls.append((c.cam.depth(p) - width / 2, x, y, max(1, int(round(share * width / 2 * k)))))
    for z, x, y, r in sorted(balls, reverse=True): cv2.circle(m, (int(round(x)), int(round(y))), r, float(z), -1)
    return m


def _region(c, key, share=.8):
    """where a part must be, a little inside its outline, so edges do not decide"""
    return np.isfinite(_depth_map(c, key, share))


def derive_expected(skel, joints, projection, sheet, actor):
    """the `expected.parts` of parts-2 for one body, from skeleton, sheet and camera alone: every part, and what the camera can see of it.
    `occluded` is said only where nearer parts of the same body cover all of it; an occluder the plan knows of (another person, a wall) or a wide
    coat is the plan's to add, and ASM-13 then asks for its proof. Costume parts have no known size, so they never count as hiding anything here."""
    c = Case({}, '.', skel, joints, projection, sheet, actor); maps = {k: _depth_map(c, k, 1.) for k in c.expected}; ident = lambda k: '.'.join((actor,) + k); out = []
    for k in c.expected:
        row = dict(id=ident(k), actor=actor, name=k[1], side=k[0], state='visible', occluded_by=[]); own = maps[k]; core = np.isfinite(own); hidden = np.zeros_like(core); by = []
        if not np.isfinite(maps[k]).any(): row['state'] = 'out'
        for q in PT.BODY:
            if q == k or k in c.costume and q[1] in c.costume[k]['joins']: continue
            over = core & (maps[q] < own - .01 * skel.height)
            if over.any(): hidden |= over; by.append(q)
        share = hidden.sum() / max(1, core.sum())
        if row['state'] != 'out' and share > .02: row.update(state='occluded' if share >= .99 and k in PT.BODY else 'partial', occluded_by=[ident(q) for q in by])
        out.append(row)
    return out


# ---------------------------------------------------------------------------------------------- 01: reading the evidence
CHECKS = ('format', 'time', 'picture', 'projection', 'bindings', 'layers', 'expected side', 'observed side', 'two sources', 'lighting')


def _picture(c, s, ref, what, mode):
    """a file named with its SHA-256 -> array, or None with a finding"""
    if not (isinstance(ref, dict) and isinstance(ref.get('path'), str)): s.ask(what, 'no file is named'); return None
    try: data = (c.base / ref['path']).read_bytes()
    except OSError: s.ask(what, 'the file is not there'); return None
    if sha_bytes(data) != ref.get('sha256'): s.bad(what, 'the file is not the one named (SHA-256 differs)'); return None
    img = cv2.imdecode(np.frombuffer(data, np.uint8), mode)
    if img is None: s.bad(what, 'the file is not a picture'); return None
    if img.shape[:2] != (c.cam.h, c.cam.w): s.bad(what, f'it is {img.shape[1]} by {img.shape[0]}, the camera gives {c.cam.w} by {c.cam.h}'); return None
    return img


def _sha(v): return v.get('sha256') if isinstance(v, dict) else v


def _exact(a, b):
    """the same value of the same kind: True is not 1, and 1.0 is not 1"""
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def _clock(k, v):
    """one part of the clock in its one form, or None when it is not of the right kind. fps: [n, d], a whole n means [n, 1]"""
    whole = lambda x: type(x) is int
    if k == 'shot': return v if isinstance(v, str) and v else None
    if k != 'fps': return v if whole(v) and v >= 0 else None
    v = [v, 1] if whole(v) else v
    if not (isinstance(v, (list, tuple)) and len(v) == 2 and all(whole(x) and x > 0 for x in v)): return None
    d = math.gcd(*v); return [v[0] // d, v[1] // d]


def _read(c, bound, when):
    s = c.tally('ASM-01', CHECKS, 'check of the evidence'); ev = c.ev
    if ev.get('format') != FORMAT: s.bad('format', f'it is not {FORMAT}'); return s.out
    s.ok('format'); c.img = _picture(c, s, ev.get('image'), 'picture', cv2.IMREAD_UNCHANGED)
    if c.img is not None and c.img.dtype != np.uint8: s.bad('picture', 'only 8 bit pictures are measured'); c.img = None
    s.ok('picture')
    for k in ('shot', 'frame', 'i', 'fps'):
        if ev.get(k) is None or when.get(k) is None: s.ask('time', f'{k}: not stated by the evidence or by the caller')
        elif _clock(k, ev[k]) is None or _clock(k, when[k]) is None: s.bad('time', f'{k}: {ev[k]!r} and {when[k]!r}: not both of the right kind (shot a name, frame and i whole numbers, fps whole or two whole numbers)')
        elif _clock(k, ev[k]) != _clock(k, when[k]): s.bad('time', f'{k}: the evidence is for {ev[k]}, this frame is {when[k]}')
    s.ok('time'); _projection(c, s); _bindings(ev, s, bound)
    if ev.get('lighting', 'neutral') not in c.sheet['palette']: s.bad('lighting', f"the sheet has no palette for {ev.get('lighting')!r}")
    s.ok('lighting'); rows = _expected_side(c, s); seen = _observed_side(c, s, rows); _canonical(c, s, rows, seen, bound.get('layers'))
    for r in rows:
        o = seen.get(r['id']); masks = {}
        for k in ('amodal', 'visible'):
            ref=(o or {}).get(k)
            if k=='visible' and getattr(c,'visible_mapping',None) is not None:
                ref=c.visible_mapping.get(r['id'])
            if k=='amodal' and getattr(c,'amodal_mapping',None) is not None:
                # Separate independently reviewed layer-alpha source; raw observer
                # bytes/receipt are never enriched or rewritten.
                if ref is not None:s.bad('observed side','raw observed record cannot assert separately supplied amodal mask')
                ref=c.amodal_mapping.get(r['id'])
            if ref is None: masks[k] = None; continue
            m = _picture(c, s, ref, f"{r['id']} {k}", cv2.IMREAD_GRAYSCALE); masks[k] = m > 127 if m is not None else None
        (c.parts if r['actor'] == c.actor else c.others).append(Drawn(r, o, masks['amodal'], masks['visible']))
    _reused_masks(c, s); _two_sources(c, s); _find_ground(c, s)
    return s.close(f'picture and {len(seen)} observed parts read, every SHA-256 correct')


def _projection(c, s):
    try: said = Camera(c.ev['projection'])
    except (KeyError, TypeError, ValueError): s.ask('projection', 'the evidence names no usable projection'); return
    if said.mirrored or c.cam.mirrored: s.bad('projection', 'it mirrors the world: left and right would be exchanged in the picture')
    elif (said.w, said.h) != (c.cam.w, c.cam.h) or not np.allclose(said.M, c.cam.M, rtol=1e-4, atol=1e-4): s.bad('projection', 'it is not the camera of this frame')
    else: s.ok('projection')


def _bindings(ev, s, bound):
    said = ev.get('bound_to') if isinstance(ev.get('bound_to'), dict) else {}
    for k in ('motion', 'skeleton', 'camera', 'plan'):
        if not bound.get(k): s.ask('bindings', f'{k}: the caller gave nothing to compare it with')
        elif not _sha(said.get(k)): s.ask('bindings', f'{k}: the evidence does not say which one it was made from')
        elif _sha(said[k]) != bound[k]: s.bad('bindings', f'{k}: stale. Made from {str(_sha(said[k]))[:12]}..., now {bound[k][:12]}...')
    if 'sheet' in said and not _exact(said['sheet'], bound.get('sheet')): s.bad('bindings', 'sheet: explicit evidence sheet disagrees with the current canonical sheet')
    layers = said.get('layers')
    if not (isinstance(layers, list) and layers and all(isinstance(l, dict) and l.get('id') and _sha(l) for l in layers)): s.ask('bindings', 'layers: the drawn layers it was made from are not named by SHA-256')
    s.ok('bindings')


ROW = ('id', 'version', 'fingerprint', 'sha256', 'actor', 'side', 'part')


def _layer_id(l): return '.'.join((l['actor'], l['side'], l['part']))


def observation_artifact(bound):
    """Canonical runner-owned frame parents. Never derive these from observed or expected claims."""
    if not isinstance(bound, dict) or not all(PV.hexsha(bound.get(k)) for k in ('motion','skeleton','camera','plan','sheet')):
        raise ValueError('canonical frame parent hashes are incomplete')
    layers = bound.get('layers')
    if not isinstance(layers, list) or not layers: raise ValueError('canonical layers are absent')
    if any(not isinstance(l, dict) or not all(isinstance(l.get(k), str) and l[k] for k in ROW if k != 'version') or type(l.get('version')) is not int or l['version'] < 1 or l['side'] not in ('L','R','C') or not PV.hexsha(l['sha256']) or not PV.hexsha(l['fingerprint']) for l in layers):
        raise ValueError('invalid canonical layer identity/version/sha/fingerprint')
    if len({_layer_id(l) for l in layers}) != len(layers): raise ValueError('duplicate canonical part')
    # One layer may hold multiple parts, but its registered identity must be one immutable version.
    by = {}
    for l in layers:
        ident = (l['version'],l['fingerprint'],l['sha256'])
        if l['id'] in by and by[l['id']] != ident: raise ValueError('one layer id refers to multiple versions')
        by[l['id']] = ident
    return dict({k: bound[k] for k in ('motion','skeleton','camera','plan','sheet')},
                layers=sorted([{k:l[k] for k in ROW} for l in layers], key=lambda l:(l['actor'],l['side'],l['part'],l['id'])))


def observation_units(skel, sheet, actor, bound):
    """The owed part IDs come from the sheet and canonical layer roster, never evidence."""
    layers = observation_artifact(bound)['layers']
    own = {f'{actor}.{side}.{name}' for side,name in list(PT.BODY)+[(c['side'],c['name']) for c in sheet['costume']]}
    actual = {_layer_id(l) for l in layers if l['actor']==actor}
    if own != actual: raise ValueError('canonical layer roster does not exactly cover the actor sheet')
    return sorted(own | {_layer_id(l) for l in layers if l['actor']!=actor})


def observation_mapping(evidence,bound,when,units):
    """Construct a separate runner-owned association for exact immutable observer output.
    This is not an observer attestation; the caller must still verify registered parents and the real observer run.
    """
    artifact = observation_artifact(bound)
    if not isinstance(evidence,dict) or not isinstance(evidence.get('observed'),dict): raise ValueError('no observed block')
    image=evidence.get('image') or {}; observed=evidence['observed']
    clock={k:_clock(k,when.get(k)) for k in ('shot','frame','i','fps')}
    if None in clock.values() or not PV.hexsha(image.get('sha256')): raise ValueError('picture/clock is incomplete')
    indexed={_layer_id(l):l for l in artifact['layers']}
    if not isinstance(units,list) or len(set(units)) != len(units) or set(units)!=set(indexed): raise ValueError('mapping units differ from canonical part roster')
    return dict(format='observation-layer-map-1',picture=image['sha256'],clock=clock,
                artifact=sha_data(artifact),observed=sha_data(observed),
                units=sorted(units),parts={k:indexed[k] for k in sorted(indexed)})


def _canonical(c, s, rows, seen, layers):
    """Bind all declared layers, actual observer associations and optional identity metadata."""
    if not (isinstance(layers, list) and layers): s.ask('layers','the caller gave no canonical list of layers to compare with'); return
    try: canonical=observation_artifact(c.bound)['layers']
    except ValueError as x: s.bad('layers',str(x)); return
    by = {_layer_id(l):l for l in canonical}
    if set(by) != {r['id'] for r in rows}: s.bad('layers','expected part roster differs from canonical layer roster')
    # Legacy parts-2 evidence declares id/version/sha only. Any supplied optional identity must agree.
    said = (c.ev.get('bound_to') or {}).get('layers')
    if not isinstance(said, list): s.ask('layers','the evidence does not name its layers'); return
    if any(not isinstance(l,dict) or not all(k in l for k in ('id','version','sha256')) for l in said): s.bad('layers','malformed declared layer'); return
    # A single registered layer can contain multiple canonical part records.
    base = lambda l: (l['id'],json.dumps(l['version']),l['sha256'])
    if {base(l) for l in said} != {base(l) for l in canonical} or len(said)!=len({base(l) for l in said}):
        s.bad('layers','declared layers are not the canonical ones (id/version/sha or repeated layer)')
    for l in said:
        candidates=[x for x in canonical if base(x)==base(l)]
        if not any(all(k not in l or _exact(l[k],x[k]) for k in ('fingerprint','actor','side','part')) for x in candidates):
            s.bad('layers',f"{l['id']}: optional fingerprint or part identity contradicts the canonical ones")
    for r in rows:
        o=seen.get(r['id']); l=by.get(r['id'])
        if l is None: s.bad('layers',f"{r['id']}: no canonical layer"); continue
        if (r['actor'],r['side'],r['name']) != (l['actor'],l['side'],l['part']): s.bad('layers',f"{r['id']}: expected role disagrees with canonical identity")
        if o is None: continue
        if 'layer' in o and not _exact(o['layer'],l['id']): s.bad('layers',f"{r['id']}: observed on layer {o['layer']!r}, the canonical one is {l['id']!r}")
        elif 'layer' not in o and not c.map_ok:
            if isinstance(c.observed.get('receipt'),dict): s.ask('layers',f"{r['id']}: raw observation needs exact separate runner association")
            else: s.bad('layers',f"{r['id']}: no layer identity")
        for k,want in (('actor',r['actor']),('side',r['side']),('name',r['name']),('part',r['name'])):
            if k in o and not _exact(o[k],want): s.bad('layers',f"{r['id']}: observed identity {k} contradicts expected")
    if c.map_bad: s.bad('layers','separate observation mapping disagrees with exact picture, clock, artifact, roster or raw observer output')
    s.ok('layers')


def _reused_masks(c, s):
    """one mask is one part: the same outline, in the same or another file, cannot stand for two"""
    owner = {}
    for p in c.rest():
        for m in (p.mask, p.visible):
            if m is None or not m.any(): continue
            other = owner.setdefault(sha_bytes(np.packbits(m).tobytes()), p)
            if other is not p: s.bad('observed side', f'{p.id} has the mask of {other.id}'); break


def _find_ground(c, s):
    """which pixels have the colour of the background. A plain background is read from the corners; a silhouette that was handed in is then only checked. Without a
    plain one the silhouette says where the outside is, and every colour found out there counts as background."""
    if c.img is None: return
    ref = c.ev.get('figure'); figure = _picture(c, s, ref, 'figure', cv2.IMREAD_GRAYSCALE) if ref else None; figure = figure > 127 if figure is not None else None
    if c.img.ndim == 3 and c.img.shape[2] == 4 and (c.img[:, :, 3] < 128).any(): c.ground, c.plain = c.img[:, :, 3] < 128, True
    else:
        box, why = PV.measure(c.img)
        if box: c.ground, c.plain = ~box['mask'], True; c.bank = np.median([c.img[y, x] for y in (0, -1) for x in (0, -1)], axis=0)
        elif figure is not None and (~figure).any(): c.ground = _like_outside(c, figure) | ~figure
        else: s.ask('picture', f'no usable silhouette was given and the background is not one plain colour ({why}), so paint and background cannot be told apart')
    if figure is not None and c.plain:
        wrong = _solid(figure & c.ground); more = _solid(~figure & ~c.ground)
        if wrong.any() or more.any(): s.bad('figure', f'the silhouette is not of this picture: {int(wrong.sum())} pixels it calls drawn have the colour of the background, {int(more.sum())} drawn pixels it leaves out')


def _solid(m):
    """what is left of a mask without its thin edges and single specks"""
    return cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0


def _like_outside(c, figure):
    """pixels in a colour that is also found outside the figure (colours in steps of 16, neighbours included; a colour on under 0.1 percent of the outside is left out)"""
    img = c.img[:, :, :3] if c.img.ndim == 3 else np.repeat(c.img[:, :, None], 3, 2); q = (img >> 4).astype(int); count = np.zeros((16, 16, 16)); np.add.at(count, tuple(q[~figure].T), 1)
    known = (count > .001 * (~figure).sum()).astype(np.uint8); wide = np.zeros((18, 18, 18), bool); at = np.argwhere(known)
    for d in np.ndindex(3, 3, 3): wide[tuple((at + d).T)] = True
    c.bank = wide[1:17, 1:17, 1:17]; return c.bank[tuple(q.transpose(2, 0, 1))]


def _pale(c, key):
    """could honest paint of this part look like the background? Then a gap in it may be paint"""
    colour = (c.sheet['palette'].get(c.ev.get('lighting', 'neutral')) or {}).get(key[1])
    if c.bank is None: return not c.plain                                   # transparent pixels are no paint at all
    if not c.plain or colour is None: return True                           # a mixed background: line work and shadow may match it, so nothing is certain
    back = np.array(c.bank, float)[:3] if c.img.ndim == 3 else np.repeat(float(np.ravel(c.bank)[0]), 3); return bool(np.abs(back - np.array(colour[::-1])).max() <= 2 * PV.BG_TOL or back.max() < 60)


def _ink(c, p):
    """what shows of a part and is certainly paint"""
    return p.visible & ~c.ground if p.visible is not None and c.ground is not None else None


def _doubt(c, p):
    """pixels said to show the part that have the colour of the background, its very edge left out"""
    ink = _ink(c, p); return _solid(p.visible & ~ink & ~(cv2.dilate(_solid(ink).astype(np.uint8), np.ones((2 * TOL['rim'] + 1,) * 2, np.uint8)) > 0)) | _solid(p.visible & ~ink & (cv2.erode(p.visible.astype(np.uint8), np.ones((2 * TOL['rim'] + 1,) * 2, np.uint8)) > 0))


def _row_ok(r): return isinstance(r, dict) and all(isinstance(r.get(k), str) and r[k] for k in ('id', 'actor', 'name', 'side')) and r['side'] in ('L', 'R', 'C')


def _expected_side(c, s):
    """the rows to judge. The list the body itself gives rules: a claim that leaves a part out or invents one fails, and the part is still judged."""
    rows = [r for r in c.claims.get('parts') or [] if _row_ok(r)]; mine = {r['id']: r for r in derive_expected(c.skel, c.J, dict(matrix=c.cam.M.tolist(), width=c.cam.w, height=c.cam.h), c.sheet, c.actor)}
    if not rows: s.ask('expected side', 'the evidence has no expected parts'); return list(mine.values())
    if len(rows) != len(c.claims['parts']): s.bad('expected side', 'a part has no id, actor, name or side')
    ids = [r['id'] for r in rows]; own = [r for r in rows if r['actor'] == c.actor]; keys = [(r['side'], r['name']) for r in own]
    twice = sorted({i for i in ids if ids.count(i) > 1} | {_name(k) for k in keys if keys.count(k) > 1}); gone = [_name(k) for k in c.expected if k not in keys]; new = [_name(k) for k in keys if k not in c.expected]
    if twice: s.bad('expected side', f'listed twice: {", ".join(twice)}')
    if gone: s.bad('expected side', f'the body has these parts and the list leaves them out: {", ".join(gone)}')
    if new: s.bad('expected side', f'the body has no such parts: {", ".join(new)}')
    named = [_name(k) for r, k in zip(own, keys) if k in c.expected and r['id'] != f'{c.actor}.{k[0]}.{k[1]}']
    if named: s.bad('expected side', f'the id of a part is actor.side.part; it is another one for {", ".join(named)}')
    if any(r.get('state') not in SHOWN + ('occluded', 'out') for r in rows): s.bad('expected side', 'a state is not visible, partial, occluded or out')
    s.ok('expected side'); by = {(r['side'], r['name']): r for r in own}
    return [by.get(k) or next(r for r in mine.values() if (r['side'], r['name']) == k) for k in c.expected] + [r for r in rows if r['actor'] != c.actor]


def _observed_side(c, s, rows):
    o = c.observed; parts = [p for p in o.get('parts') or [] if isinstance(p, dict) and isinstance(p.get('id'), str)]
    if o.get('source') not in ('renderer', 'observer'): s.ask('observed side', 'it does not say whether a renderer or an observer made it')
    if not (isinstance(o.get('observer'), dict) and o['observer'].get('name') and o['observer'].get('version')): s.ask('observed side', 'it does not name what made it, with its version')
    if not parts: s.ask('observed side', 'nothing was observed')
    s.ok('observed side'); c.twice = [p['id'] for p in parts]; c.strange = [p for p in parts if p['id'] not in {r['id'] for r in rows}]
    return {p['id']: p for p in parts}


def _two_sources(c, s):
    """expected and observed may not be one thing under two names"""
    a, o = c.claims, c.observed; name = (o.get('observer') or {}).get('name') if isinstance(o.get('observer'), dict) else None
    if a.get('source') != 'plan+projection': s.bad('two sources', f"the expected side comes from {a.get('source')!r}, not from the plan and the projection") if a.get('source') in (o.get('source'), name, 'renderer', 'observer') else s.ask('two sources', 'the expected side does not say it comes from the plan and the projection')
    if o.get('source') == 'plan+projection' or name == 'plan+projection': s.bad('two sources', 'the observed side says it comes from the plan, so nothing was observed')
    files = {_sha(p.get('mask') or p.get('amodal') or p.get('visible')) for p in a.get('parts') or [] if isinstance(p, dict)} - {None}
    if files & {_sha(p.get(k)) for p in o.get('parts') or [] if isinstance(p, dict) for k in ('amodal', 'visible')}: s.bad('two sources', 'one file fills both sides')
    off = [float(np.linalg.norm(p.marks[j] - c.px[j])) for p in c.parts for j in p.marks if j in c.px]
    if len(off) >= 8 and max(off) < TOL['copied']: s.bad('two sources', f'all {len(off)} observed marks equal the projected joints to {TOL["copied"]} of a pixel: they were copied from the expectation, not found in the picture')
    s.ok('two sources')


# ---------------------------------------------------------------------------------------------- 13: hidden and out of frame (first: the others rely on it)
def _hidden(c):
    claims = [p for p in c.parts if p.state in ('occluded', 'out')]; s = c.tally('ASM-13', claims or ['no claims'], 'claim')
    for p in claims: (_out_of_frame if p.state == 'out' else _covered)(c, s, p)
    for p in c.parts:                                                       # expected to show a little, and nothing of it was seen: hidden after all, if the same proof holds; else ASM-02 calls it missing
        if p.state in SHOWN and not p.marks and _showing(p) <= (1 - TOL['hidden']) * _region(c, p.key).sum():
            share, _, unproven, _, open_ = _cover(c, p, _region(c, p.key), [q for q in c.parts if q is not p and q.key in PT.BODY])
            if share >= TOL['hidden'] and not unproven:
                s.need.append(str(p))
                if open_: p.unsure = True; s.ask(p, f'nothing of it was seen, and {open_} pixels of where it must be are not covered')
                else: p.state, p.hidden = 'occluded', True; s.ok(p, f'{p} covered in full')
    if not claims: s.ok('no claims')
    return s.close(f'{len(claims)} claim(s) hold')


def _showing(p): return int(p.visible.sum()) if p.visible is not None else 0


def _cover(c, p, region, by):
    """what really covers a region -> (share covered, parts not nearer than it, parts whose depth is unknown, parts that do not show, pixels left open)"""
    cover = np.zeros_like(region); behind, unproven, unseen = [], [], []
    for q in by:
        if q.visible is None or not q.visible.any(): unseen.append(q); continue
        over = (_ink(c, q) if c.ground is not None else q.visible) & region                                           # what SHOWS there must be the occluder: a whole mask would let one hidden part vouch for another
        if not over.any(): continue
        if q.actor != c.actor or q.key in c.costume: unproven.append(q)
        else:
            at = np.argwhere(over)[::max(1, int(over.sum()) // 25)][:, ::-1].astype(float)
            if np.median([_depth_at(c, p.key, x) - _depth_at(c, q.key, x) for x in at]) <= 0: behind.append(q); continue
        cover |= over
    return float((cover & region).sum() / max(1, region.sum())), behind, unproven, unseen, int(_solid(region & ~cover).sum())


def _out_of_frame(c, s, p):
    if _region(c, p.key, 1.).any(): s.bad(p, 'said to be out of frame, but the camera sees where it is')
    else: p.hidden = True; s.ok(p, f'{p} is out of frame')


def _covered(c, s, p):
    region = _region(c, p.key); byid = {q.id: q for q in c.rest()}; by = [byid.get(i) for i in p.row.get('occluded_by') or []]
    if not region.any(): s.bad(p, 'said to be hidden, but it is not in the frame at all'); return
    if not by or None in by or p in by: s.bad(p, 'said to be hidden, but it does not name the parts that hide it'); return
    if p.marks: s.bad(p, 'said to be hidden, yet points were marked on it: nobody can see them, so they were not observed'); return
    if _showing(p) > (1 - TOL['hidden']) * region.sum(): s.bad(p, f'said to be hidden, but {_showing(p)} pixels of it show'); return
    if p.area and p.whole:                                                  # its whole mask is a claim too: it has to lie where the body puts the part
        r = int(c.limit('joint', c.lines(p.key)[0][0], 2.)); near = cv2.dilate(_region(c, p.key, 1.).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)) > 0; inside, filled = (p.mask & near).sum() / p.area, (p.mask & region).sum() / region.sum()
        if inside < TOL['place'] or filled < TOL['place']: s.bad(p, f'its whole mask is not where the body and camera put it: {inside:.0%} of the mask lies there, and it fills {filled:.0%} of the place'); return
        region = region | p.mask
    share, behind, unproven, unseen, open_ = _cover(c, p, region, by)
    if share < TOL['hidden']:
        why = [f'{q} is not nearer the camera' for q in behind] + [f'{q} does not show' for q in unseen]
        s.bad(p, f'said to be hidden, but the parts named cover only {share:.0%} of where it must be' + (f' ({", ".join(why)})' if why else ''))
    elif unproven: s.ask(p, f'{", ".join(str(q) for q in unproven)} covers it, but nothing here shows it is nearer the camera')
    elif open_: p.unsure = True; s.ask(p, f'{open_} pixels of where it must be are not covered by paint of the parts named')
    else: p.hidden = True; s.ok(p, f'{p} covered in full')


# ---------------------------------------------------------------------------------------------- 02
def _present(c):
    s = c.tally('ASM-02', c.names(c.expected), 'part')
    for p in c.parts:
        h = c.scale(c.lines(p.key)[0][0]); n = c.twice.count(p.id)
        if n > 1: s.bad(p, f'observed {n} times')
        elif p.state not in SHOWN:
            if p.hidden: s.ok(p)
            else: s.ask(p, 'said to be hidden or out of frame, and that was not shown (ASM-13)')
        elif p.unsure and (p.visible is None or not p.visible.any()): s.ask(p, 'not seen, and not shown to be hidden (ASM-13)')
        elif not p.seen: s.bad(p, 'missing: it should be visible and was not observed')
        elif p.visible is None: s.ask(p, 'there is no mask of what shows of it')
        elif p.area < max(4, 2e-5 * h * h) or p.visible.sum() < 4: s.bad(p, f'missing: it should be visible, but {int(p.visible.sum())} pixels of it show')
        elif p.whole and _pieces(p.mask) > 1: s.bad(p, f'drawn in {_pieces(p.mask)} separate pieces')
        elif c.ground is None: s.ask(p, 'paint and background cannot be told apart, so it is not known to be in one piece')
        elif _pieces(_ink(c, p)) > _pieces(p.visible): (s.ask if _pale(c, p.key) else s.bad)(p, f'in the picture its ink is cut into {_pieces(_ink(c, p))} pieces by the colour of the background; its mask shows {_pieces(p.visible)}')
        else: s.ok(p)
    for q in c.strange: s.bad(q['id'], 'extra: something was observed that this body and this plan do not have')
    return s.close(f'all {len(c.expected)} parts, each once')


def _pieces(mask):
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=4)
    return int((stats[1:, 4] > .05 * mask.sum()).sum())


# ---------------------------------------------------------------------------------------------- 03
def _other(j): return ('R' if j[0] == 'L' else 'L') + j[1:]


def _ownership(c, order_ok):
    keys = [(s, n) for n in PT.SIDED for s in 'LR']; s = c.tally('ASM-03', c.names(keys), 'part')
    for key in keys:
        if c.away(key): s.skip(_name(key), c.away(key)); continue
        p = c.usable(key); marks = [m for m in PT.BODY[key].landmarks if p is not None and m in p.marks]
        if not marks: s.ask(_name(key), 'not judged: no drawn part with marks'); continue
        own = np.mean([np.linalg.norm(p.marks[m] - c.px[m]) for m in marks]); other = np.mean([np.linalg.norm(p.marks[m] - c.px[_other(m)]) for m in marks])
        apart = np.mean([np.linalg.norm(c.px[m] - c.px[_other(m)]) for m in marks]); deep = abs(np.mean([c.cam.depth(c.J[m]) - c.cam.depth(c.J[_other(m)]) for m in marks]))
        if apart > 2 * c.limit('joint', marks[0]):
            if other < own: s.bad(p, f"it is on the other side's joints: {own:.0f} pixels from its own, {other:.0f} from the opposite ones")
            else: s.ok(p)
        elif deep > TOL['depth'] * c.skel.height and order_ok: s.ok(p, f'{p}: both sides fall in one place here, told apart by what is in front')
        else: s.ask(p, 'left and right fall in one place from this camera, and neither position nor what is in front tells them apart')
    return s.close(f'{len(keys)} left and right parts on their own joints')


# ---------------------------------------------------------------------------------------------- 04
AXIS = {'hand': ('wrist', 'middle4'), 'foot': ('heel', 'toe')}


def _straighten(c, p, flip):
    """a part turned upright and brought to one size -> grey ink, outline, what shows"""
    a, b = (p.marks.get(p.side + j) for j in AXIS.get(p.name, PT.SIDED[p.name].joints))
    axis = b - a if a is not None and b is not None and np.linalg.norm(b - a) > 8 else np.array([0., 1.])
    ys, xs = np.nonzero(p.mask); centre = np.array([xs.mean(), ys.mean()]); down = axis / np.linalg.norm(axis); across = np.array([down[1], -down[0]])
    k = 90. / max(1., np.ptp((np.stack([xs, ys], 1) - centre) @ down)); A = np.stack([across * (-1 if flip else 1), down]) * k
    T = np.column_stack([A, np.array([40., 60.]) - A @ centre]); warp = lambda m, how: cv2.warpAffine(m, T, (80, 120), flags=how)
    grey = cv2.cvtColor(c.img[:, :, :3], cv2.COLOR_BGR2GRAY) if c.img.ndim == 3 else c.img
    shown = cv2.erode(warp(p.visible.astype(np.uint8), cv2.INTER_NEAREST), np.ones((5, 5), np.uint8)) > 0
    return warp(grey, cv2.INTER_LINEAR).astype(float), warp(p.mask.astype(np.uint8), cv2.INTER_NEAREST) > 0, shown


def _same(c, a, b):
    """is b the drawing a: plain or mirrored, turned, moved, resized, lightened or darkened? -> (how or '', what was measured, judged?)"""
    ga, oa, sa = _straighten(c, a, False); found = ('', 'too little of both shows to compare them', False)
    for how, flip in (('the same drawing', False), ('the mirrored drawing', True)):
        gb, ob, sb = _straighten(c, b, flip); shape = (oa & ob).sum() / max(1, (oa | ob).sum()); both = sa & sb
        if both.sum() < max(80, .35 * min(sa.sum(), sb.sum()), .15 * oa.sum()): continue          # a sliver of each proves nothing
        if not found[2]: found = ('', '', True)
        x, y = ga[both], gb[both]; flat = x.std() < 2 and y.std() < 2
        ink = float(np.corrcoef(x, y)[0, 1]) if min(x.std(), y.std()) >= 1 else 0.
        if (shape >= TOL['same_shape'] or not (a.whole and b.whole)) and ink >= TOL['same_ink']: return how, f'outlines {shape:.0%} alike, ink {ink:.2f} correlated', True
        if flat and shape >= .985: found = ('flat', f'outlines {shape:.0%} alike and no ink inside to compare', True)
    return found


def _reuse(c):
    s = c.tally('ASM-04', PT.SIDED, 'pair')
    for name in PT.SIDED:
        L, R = c.usable(('L', name)), c.usable(('R', name))
        if L is None or R is None or c.img is None or L.visible is None or R.visible is None:
            gone = c.away(('L', name)) or c.away(('R', name))
            if gone: s.skip(name, gone)
            else: s.ask(name, 'not judged: one side is not drawn')
            continue
        how, seen, judged = _same(c, L, R)
        if not judged: s.ask(name, seen)
        elif how == 'flat': s.ask(name, f'{seen}: they may be one drawing')
        elif not how: s.ok(name)
        else: _declared(c, s, name, L, R, how, seen)
    return s.close(f'{len(PT.SIDED)} pairs are separate drawings')


def _declared(c, s, name, L, R, how, seen):
    said = any(p.row.get('reuse_of') == q.id and str(p.row.get('reason') or '').strip() for p, q in ((L, R), (R, L)))
    view = np.stack([c.cam.across, -c.cam.down])
    look = {k: [view @ unit(c.J[k + b] - c.J[k + a]) for a, b in PT.SIDED[name].bones] for k in 'LR'}
    flip = np.array([-1, 1]) if 'mirrored' in how else np.array([1, 1]); off = max(float(np.linalg.norm(l * flip - r)) for l, r in zip(look['L'], look['R']))
    if not said: s.bad(name, f'left and right are {how} ({seen}) and nothing declares it')
    elif 'mirrored' not in how and name not in c.sheet.get('symmetric_parts', []): s.bad(name, 'declared as reused, but an unmirrored left limb is not a right limb, and the sheet does not call this part symmetric')
    elif off > .09: s.bad(name, f'declared as reused, but the two limbs do not look alike from this camera (about {math.degrees(off):.0f} degrees apart, limit 5)')
    else: s.ok(name, f'{name}: declared reuse, correct for this view')


# ---------------------------------------------------------------------------------------------- 05
def _joins(c):
    S = PT.seams(c.sheet['costume']); name = lambda ka, kb: f'{_name(ka)}-{_name(kb)}'; s = c.tally('ASM-05', [name(a, b) for a, b, _ in S], 'seam')
    for ka, kb, joint in S:
        e = name(ka, kb)
        if c.away(ka) or c.away(kb): s.skip(e, c.away(ka) or c.away(kb)); continue
        a, b = c.usable(ka), c.usable(kb)
        if a is None or b is None: s.ask(e, 'not judged: one of the two is not drawn'); continue
        box = c.crop(c.px[joint], .09 * c.scale(joint)); A, B = a.mask[box], b.mask[box]; limit = c.limit('gap', joint, 1.)
        if A.size == 0: s.ask(e, 'the joint is outside the picture'); continue
        covered = not (a.whole and b.whole) and _covered_joint(c, a, b, joint); cover_note = 'a nearer part covers the joint, and the masks show only what is visible'
        if not A.any() or not B.any():
            if covered: s.ask(e, cover_note)
            else: s.bad(e, f'{a if not A.any() else b} is nowhere near the {joint} joint')
            continue
        away = cv2.distanceTransform((~A).astype(np.uint8), cv2.DIST_L2, 5); gap = max(0., float(away[B].min()) - 1)
        ys, xs = np.nonzero(B & (away <= limit + 1.5)); touch = _across(c, kb if ka[1] == 'foot' else ka, xs, ys)
        narrow = min([c.sheet['widths'][k[1]] for k in (ka, kb) if k in PT.BODY]) * c.ppm[joint]
        if ka in c.costume: narrow = min(narrow, float(max(cv2.minAreaRect(np.argwhere(a.mask).astype(np.float32))[1])) + 1)          # the sheet gives no width for a costume part: its own drawn length bounds it
        sunk = int((a.mask & b.mask).sum()) / min(a.area, b.area)
        if gap > limit and not covered: s.bad(e, f'a gap of {gap:.1f} pixels at the {joint} (limit {limit:.1f}; {gap / c.scale(joint):.1%} of the body height)')
        elif touch < TOL['seam'] * narrow and not covered: s.bad(e, f'they touch over only {touch:.0f} pixels at the {joint}; the narrower one is {narrow:.0f} wide')
        elif gap > limit or touch < TOL['seam'] * narrow: s.ask(e, cover_note)
        elif a.whole and b.whole and sunk > TOL['swallowed'] and _in_line(c, ka, kb): s.bad(e, f'{sunk:.0%} of the smaller part is inside the other')
        elif joint in a.marks and joint in b.marks and (apart := float(np.linalg.norm(a.marks[joint] - b.marks[joint]))) > c.limit('shared', joint, 3.): s.bad(e, f'they overlap, but each has the {joint} joint in its own place, {apart:.0f} pixels apart (limit {c.limit("shared", joint, 3.):.0f})')
        else:
            sound, why = _ink_joint(c, a, b, joint, narrow)
            if sound: s.ok(e)
            else: (s.ask if sound is None or _pale(c, ka) or _pale(c, kb) else s.bad)(e, why)
    return s.close(f'{len(S)} joints closed, in the masks and in the ink')


def _ink_joint(c, a, b, joint, narrow):
    """does the PAINT of one part run on into the other at their joint? The masks only say it should. -> (True, False or None for not known, why)
    Looked at close to the joint, in the decoded picture. Parts that are nearer than both, a part joined to both, and costume worn over them, may lie across it."""
    if c.ground is None: return None, 'paint and background cannot be told apart at this joint'
    if a.visible is None or b.visible is None: return None, 'there is no mask of what shows at this joint'
    box = c.crop(c.px[joint], max(.05 * c.scale(joint), .9 * narrow)); own = [(_ink(c, p) if q else p.visible)[box] for p in (a, b) for q in (1, 0)]; A, a_said, B, b_said = own; over = np.zeros_like(A); here = np.array(c.px[joint], float); joined = {frozenset(x[:2]) for x in PT.seams(c.sheet['costume'])}
    for q in c.rest(a, b):
        if q.visible is None or not q.visible[box].any(): continue
        worn = q.key in c.costume and (a.key[1] in c.costume[q.key]['joins'] or b.key[1] in c.costume[q.key]['joins'])
        if worn or all(frozenset((q.key, k.key)) in joined for k in (a, b)) and q.actor == c.actor or q.actor == c.actor and q.key not in c.costume and c.known(a) and c.known(b) and _depth_at(c, q.key, here) < min(_depth_at(c, k.key, here) for k in (a, b)): over |= _ink(c, q)[box]
        elif q.actor != c.actor and (q.visible[box] & (a.mask | b.mask)[box]).any(): return None, f'{q.id} lies across the joint'
    if not a_said.any() or not b_said.any(): return (True, '') if over.any() else (None, 'one of the two does not show at this joint')
    if not A.any() or not B.any(): return False, f'at the {joint} nothing of {a if not A.any() else b} is painted, only the colour of the background'
    if not _runs_on(A, B, over, narrow): return False, f'in the picture the paint of {a} and {b} does not run on across the {joint}: the colour of the background lies between them, or only a narrow bridge'
    if c.img.ndim == 3 and not _runs_on(*(_theirs(c, m, box, names) for m, names in ((A, [a.name]), (B, [b.name]), (over, None))), narrow): return None, f'something that has the colour of neither {a} nor {b}, and is not line work, lies across the {joint}'
    return True, ''


def _runs_on(A, B, over, narrow):
    """are the main bodies of A and B one piece, over a bridge wide enough?"""
    if not A.any() or not B.any(): return False
    thick = min(2 * float(cv2.distanceTransform(np.pad(k, 1).astype(np.uint8), cv2.DIST_L2, 5).max()) for k in (A, B)); d = max(1, int(min(TOL['ink_seam'] * narrow, .7 * thick)))          # a part of which little shows cannot make a wide bridge
    whole = (A | B | over).astype(np.uint8); thin = cv2.erode(whole, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)), borderValue=1)
    if not (thin & A).any() or not (thin & B).any(): thin = whole           # a sliver: any contact will do
    _, ids = cv2.connectedComponents(thin, connectivity=4); return bool(np.bincount(ids[(thin > 0) & A]).argmax() == np.bincount(ids[(thin > 0) & B]).argmax())


def _theirs(c, mask, box, names):
    """the pixels of a mask in the sheet's colour for these parts (any part when None), or line work"""
    colours = c.sheet['palette'].get(c.ev.get('lighting', 'neutral')) or {}; out = np.zeros_like(mask); seen = _lab(c.img[box][:, :, :3][mask]) if mask.any() else np.zeros((0, 3)); ok = seen[:, 0] <= 22
    for n in names or list(colours):
        if n in colours: d = seen - _lab(np.array(colours[n][::-1])[None])[0]; ok = ok | (np.hypot(d[:, 1], d[:, 2]) <= TOL['hue']) & (np.abs(d[:, 0]) <= TOL['light'])
    out[mask] = ok; return out


def _across(c, key, xs, ys):
    """how wide a contact is, square to the limb; its depth along the limb does not count. Seen end on, or a costume part: its longest way"""
    if not len(xs): return 0.
    a, b = c.lines(key)[0]; v = c.bone(a, b)
    if a == b or np.linalg.norm(v) < .6 * np.linalg.norm(c.J[a] - c.J[b]) * (c.ppm[a] + c.ppm[b]) / 2: return float(np.hypot(np.ptp(xs), np.ptp(ys))) + 1
    v = unit(v); return float(np.ptp(xs * -v[1] + ys * v[0])) + 1


CHAIN = PT.LIMBS + ('hand', 'foot', 'neck', 'head')


def _in_line(c, ka, kb):
    """two parts of one chain that run on from each other in this view. Only then is one lying inside the other a fault: a folded or foreshortened limb rightly overlaps."""
    if ka not in PT.BODY or kb not in PT.BODY or ka[1] not in CHAIN or kb[1] not in CHAIN: return False
    run = []
    for a, b in (c.lines(ka)[0], c.lines(kb)[0]):
        v = c.bone(a, b)
        if np.linalg.norm(v) < .6 * np.linalg.norm(c.J[a] - c.J[b]) * (c.ppm[a] + c.ppm[b]) / 2: return False
        run.append(unit(v))
    return float(run[0] @ run[1]) > 0


def _covered_joint(c, a, b, joint):
    x, y = (int(round(v)) for v in c.px[joint]); r = max(2, int(c.limit('gap', joint) * 2)); box = c.crop((x, y), r)
    return any(q.visible is not None and q.visible[box].any() for q in c.rest(a, b))


# ---------------------------------------------------------------------------------------------- 06
def _landmarks(c):
    s = c.tally('ASM-06', [f'{_name(k)}|{j}' for k, b in PT.BODY.items() for j in b.landmarks], 'mark')
    for key, body in PT.BODY.items():
        if c.away(key): [s.skip(f'{_name(key)}|{j}', c.away(key)) for j in body.landmarks]; continue
        p = c.usable(key)
        if p is None: [s.ask(f'{_name(key)}|{j}', 'not judged: not drawn') for j in body.landmarks]; continue
        away = cv2.distanceTransform((~p.mask).astype(np.uint8), cv2.DIST_L2, 5)
        for j in body.landmarks: _mark(c, s, p, j, away)
    return s.close(f'{len(s.need)} marks on their parts and at their joints')


def _mark(c, s, p, j, away):
    e = f'{p}|{j}'; wrist = p.side + 'wrist'
    if j not in p.marks: s.ask(e, 'no mark for this joint'); return
    at = p.marks[j]
    if p.name == 'hand' and j != wrist and wrist in p.marks: off = float(np.linalg.norm((at - p.marks[wrist]) - c.bone(wrist, j))); limit = c.limit('finger', j, 2.); what = 'from where the drawn wrist puts it'
    else: off = float(np.linalg.norm(at - c.px[j])); limit = c.limit('joint', j, 2.); what = 'from the projected joint'
    if off > limit: s.bad(e, f'{off:.0f} pixels {what} (limit {limit:.0f}; {off / c.scale(j):.1%} of the body height)'); return
    x, y = int(round(at[0])), int(round(at[1]))
    if 0 <= x < c.cam.w and 0 <= y < c.cam.h and away[y, x] > c.limit('on_part', j, 2.):
        if not p.whole and any(q.visible is not None and q.visible[y, x] for q in c.rest(p)): s.ask(e, 'another part covers the mark')
        else: s.bad(e, f'the mark is {away[y, x]:.0f} pixels off its own drawn part')
    else: s.ok(e)


# ---------------------------------------------------------------------------------------------- 07 and 11
def _lengths(c):
    keys = [(s, n) for n in PT.LIMBS for s in 'LR']; s = c.tally('ASM-07', c.names(keys), 'limb')
    for key in keys:
        if c.away(key): s.skip(_name(key), c.away(key)); continue
        p = c.usable(key); a, b = PT.BODY[key].joints
        if p is None or a not in p.marks or b not in p.marks: s.ask(_name(key), 'not judged: not drawn, or an end is not marked'); continue
        ppm = (c.ppm[a] + c.ppm[b]) / 2; L = float(np.linalg.norm(c.bone(a, b))); true = float(np.linalg.norm(c.J[a] - c.J[b])) * ppm; wide = c.width(key) * ppm
        drawn = float(np.linalg.norm(p.marks[b] - p.marks[a])); slack = max(TOL['length'] * L, .15 * wide, 2.)          # a limb pointing at the camera is short: its width sets the slack there
        if abs(drawn - L) > slack: s.bad(p, f'drawn {drawn:.0f} pixels between its ends, the bone shows {L:.0f} from this camera ({drawn / max(L, 1):.2f} times; {L / true:.0%} of its full length is visible)'); continue
        if p.whole:                                                         # the ink itself, whatever the marks say
            down = unit(c.bone(a, b)) if L > 1 else np.array([0., 1.]); ys, xs = np.nonzero(p.mask); t = (np.stack([xs, ys], 1) - c.px[a]) @ down
            past = max((-float(t.min()), a), (float(t.max()) - L, b)); cap = .65 * wide + TOL['length'] * L + 2         # a round end of half its width, a little spare, and the length tolerance
            line = np.round([c.px[a] + c.bone(a, b) * u for u in np.linspace(.05, .95, 19)]).astype(int); line = np.clip(line, 0, [c.cam.w - 1, c.cam.h - 1])
            on = float(p.mask[line[:, 1], line[:, 0]].mean())
            if past[0] > cap: s.bad(p, f'its ink runs {past[0]:.0f} pixels past the {past[1]} (limit {cap:.0f})'); continue
            if on < .85: s.bad(p, f'only {on:.0%} of the bone line has the limb drawn on it'); continue
        s.ok(p, f'{p} foreshortened to {L / true:.0%}' if L < .7 * true else '')
    return s.close(f'{len(keys)} limbs as long as their bones look')


def _widths(c):
    keys = [k for k in PT.BODY if k[1] in PT.WIDE]; s = c.tally('ASM-11', c.names(keys), 'part')
    for key in keys:
        if c.away(key): s.skip(_name(key), c.away(key)); continue
        p = c.usable(key)
        if p is None: s.ask(_name(key), 'not judged: not drawn'); continue
        if not p.whole: s.ask(p, 'visible-only masks do not show the whole width'); continue
        a, b = PT.BODY[key].joints; want = c.width(key) * (c.ppm[a] + c.ppm[b]) / 2; bone = c.bone(a, b)
        if np.linalg.norm(bone) > .5 * want:                                # across the middle of the bone
            d = unit(bone); ys, xs = np.nonzero(p.mask); q = np.stack([xs, ys], 1) - (c.px[a] + c.px[b]) / 2; band = np.abs(q @ d) <= 1.5
            got = float(np.ptp(q[band] @ np.array([-d[1], d[0]]))) + 1 if band.any() else 0.
        else: got = float(min(cv2.minAreaRect(np.argwhere(p.mask).astype(np.float32))[1])) + 1          # seen end on
        if abs(got / want - 1) > TOL['width'] and abs(got - want) > 2: s.bad(p, f'drawn {got:.0f} pixels wide, the sheet gives {want:.0f} here ({got / want:.2f} times)')
        else: s.ok(p)
    return s.close(f'{len(keys)} widths follow the sheet')


# ---------------------------------------------------------------------------------------------- 08 and 09
def _area(points, side, a, b): w = points[side + 'wrist']; u, v = points[side + a] - w, points[side + b] - w; return float(u[0] * v[1] - u[1] * v[0]) / 2
def _face(side, area): return 'palm' if (area > 0) == (side == 'L') else 'back'
def _row(c, side): return float(np.linalg.norm(c.J[side + 'index1'] - c.J[side + 'little1'])) * c.ppm[side + 'wrist']          # knuckle row, pixels, unforeshortened


def _hands(c):
    s = c.tally('ASM-08', ['L hand', 'R hand'], 'hand')
    for side in 'LR':
        key = (side, 'hand')
        if c.away(key): s.skip(_name(key), c.away(key)); continue
        p = c.usable(key)
        if p is None or not all(side + n in p.marks for n in ('wrist', 'index1', 'little1', 'thumb4')): s.ask(_name(key), 'not judged: not drawn, or wrist, index1, little1 and thumb4 are not marked'); continue
        floor = max(4., .12 * _row(c, side) ** 2); seen = []; wrong = ''
        for tip, what in (('index1', 'the knuckle row runs'), ('thumb4', 'the thumb is')):          # two triangles from the wrist: knuckle row, and thumb against little finger
            want, got = _area(c.px, side, tip, 'little1'), _area(p.marks, side, tip, 'little1')
            if abs(want) < floor: continue
            seen.append(_face(side, want))
            if want * got <= 0: wrong = f"{what} the wrong way round: the pose shows the {_face(side, want)}, the drawing the {_face(side, got)} of a {'left' if side == 'L' else 'right'} hand, or the other hand"; break
        if wrong: s.bad(p, wrong)
        elif not seen: s.ask(p, 'seen edge on: neither palm nor back shows, so the order of thumb and fingers cannot be read')
        elif p.seen.get('shows') in ('palm', 'back') and p.seen['shows'] != seen[0]: s.bad(p, f"the observer saw the {p.seen['shows']}; the pose turns the {seen[0]} to the camera")
        elif not c.independent: s.ask(p, f'it shows its {seen[0]} as it should, but not by a trusted observer: one, or a review, is needed')
        else: s.ok(p, f'{p} shows its {seen[0]}')
    return s.close('both hands the right way round')


def digits(mask, pitch, width=1.7):
    """how many digits stand out from the palm. Everything narrower than `width` finger spacings is taken off the hand, and the pieces counted."""
    if not mask.any(): return 0
    ys, xs = np.nonzero(mask); hand = np.pad(mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(3 * pitch)).astype(np.uint8); d = int(round(width * pitch)) | 1
    palm = cv2.morphologyEx(hand, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)))
    rest = (hand > 0) & (cv2.dilate(palm, np.ones((3, 3), np.uint8)) == 0); _, _, st, _ = cv2.connectedComponentsWithStats(rest.astype(np.uint8), connectivity=4)
    return sum(1 for z in st[1:] if z[4] >= .8 * pitch * pitch and math.hypot(z[2], z[3]) >= 1.4 * pitch)


def _model_hand(c, side, thickness):
    """the pose's own hand from the skeleton, at a given finger thickness: if even this does not show five digits, a drawing cannot be asked to"""
    m = np.zeros((c.cam.h, c.cam.w), np.uint8); k = c.ppm[side + 'wrist']; thick = max(1, int(round(thickness * c.sheet['widths']['finger'] * k))); at = lambda j: tuple(int(round(v)) for v in c.px[side + j])
    cv2.fillConvexPoly(m, cv2.convexHull(np.array([at(j) for j in ('wrist', 'index1', 'little1', 'thumb1', 'thumb2')], np.int32)), 1)
    cv2.line(m, at('wrist'), at('hand'), 1, max(1, int(c.sheet['widths']['forearm'] * .8 * k)))
    for f in PT.FINGERS:
        for i in (1, 2, 3): cv2.line(m, at(f'{f}{i}'), at(f'{f}{i + 1}'), 1, thick)
    return m > 0


def _fingers_show(c, p):
    """is everything past the middle of the palm in sight? A sleeve or a cuff may cover the wrist"""
    if p.visible is None: return False
    far = _past(c, p.side, p.mask, .6); return bool(far.any()) and not _solid(far & ~p.visible).any()


def _past(c, side, mask, share):
    """the pixels of a hand further from the wrist than this share of the palm: scraps of wrist round a cuff are not digits"""
    a = c.px[side + 'wrist']; v = c.bone(side + 'wrist', side + 'hand'); ys, xs = np.nonzero(mask); far = (np.stack([xs, ys], 1) - a) @ v > share * (v @ v); out = np.zeros_like(mask); out[ys[far], xs[far]] = True; return out


def _fingers(c):
    s = c.tally('ASM-09', ['L hand', 'R hand'], 'hand')
    for side in 'LR':
        key = (side, 'hand')
        if c.away(key): s.skip(_name(key), c.away(key)); continue
        p = c.usable(key); pitch = _row(c, side) / 3
        if p is None: s.ask(_name(key), 'not judged: not drawn'); continue
        if pitch < TOL['finger_pixels']: s.ask(p, f'too small to count: {pitch:.1f} pixels from finger to finger'); continue
        shown = _past(c, side, p.visible if p.visible is not None else p.mask, .15); got, again = (digits(shown, pitch, w) for w in (1.6, 1.8)); open_ = _fingers_show(c, p)
        if not open_ or any(digits(_model_hand(c, side, t), pitch, w) != 5 for t in (1., 1.3) for w in (1.6, 1.8)): s.ask(p, f'the fingers are closed, bent, seen edge on or partly covered in this pose, so they cannot be counted from the outline ({got} stand out)')
        elif got != again: s.ask(p, f'the outline gives {got} or {again} digits, depending on how it is measured')
        elif got > 5: s.bad(p, f'{got} digits stand out from the palm')
        elif got != 5: s.bad(p, f'{got} digits stand out from the palm; the pose spreads all five to the camera')
        elif not c.independent: s.ask(p, 'five digits, but in a mask of no trusted observer: one, or a review, is needed')
        else: s.ok(p)
    return s.close('five digits on each hand')


# ---------------------------------------------------------------------------------------------- 10
def _depth_at(c, key, q):
    """depth of a part where it passes nearest a pixel"""
    best = None
    for a, b in c.lines(key):
        v = c.bone(a, b); u = float(np.clip((q - c.px[a]) @ v / max(v @ v, 1e-9), 0, 1)); d = float(np.linalg.norm(c.px[a] + v * u - q))
        if best is None or d < best[0]: best = (d, c.cam.depth(c.J[a] * (1 - u) + c.J[b] * u))
    return best[1]


def _order(c):
    P = [p for k in c.expected for p in [c.usable(k)] if p is not None and p.visible is not None]; joined = {frozenset((a, b)) for a, b, _ in PT.seams(c.sheet['costume'])}; cross = []
    if len(P) < 2: return [finding('ASM-10', 'NEEDS REVIEW', c.actor, WANT['ASM-10'], 'fewer than two parts are drawn', [], ['crossing pairs'], 'crossing pair')]
    for i, a in enumerate(P):
        for b in P[i + 1:]:
            if frozenset((a.key, b.key)) in joined: continue
            both = a.mask & b.mask if a.whole and b.whole else _region(c, a.key) & _region(c, b.key) & (a.mask | b.mask)          # what shows never overlaps: look where both should be
            n = int(both.sum())
            if n < 25: continue
            q = np.argwhere(both)[::max(1, n // 25)][:, ::-1].astype(float); dz = float(np.median([_depth_at(c, a.key, x) - _depth_at(c, b.key, x) for x in q]))
            if abs(dz) >= TOL['depth'] * c.skel.height: cross.append(((b, a) if dz > 0 else (a, b)) + (both, abs(dz)))
    s = c.tally('ASM-10', [f'{f}>{b}' for f, b, _, _ in cross] or ['no crossing'], 'crossing pair')
    for front, back, both, dz in cross:
        e = f'{front}>{back}'; label, paint, doubt = _shows_behind(c, front, back, both)
        if label is None: s.skip(e, 'occluded'); continue
        if label > .5: s.bad(e, f'{front} is {dz:.2f} m nearer the camera, but {back} shows on {label:.0%} of the crossing')
        elif paint > .5: s.bad(e, f'the masks say {front} is in front, but {paint:.0%} of the crossing is painted in the colour of {back}')
        elif max(label, paint) > .1: s.ask(e, f'{front} is nearer, yet {back} shows on {max(label, paint):.0%} of the crossing')
        elif doubt and not c.independent: s.ask(e, f'{doubt}, and the masks were not made by a trusted observer')
        else: s.ok(e)
    if not cross: s.ok('no crossing')
    return s.close(f'{len(cross)} pairs cross at clearly different depths')


def _shows_behind(c, front, back, both):
    """-> (share of a crossing where the part that should be behind shows by the masks, the same by the paint, why the paint cannot tell or '').
    The first is None when other parts cover the whole crossing."""
    other = np.zeros_like(both)
    for r in c.rest(front, back):
        if r.visible is not None: other |= r.visible
    top = both & ~other
    if not _solid(top).any(): return None, 0., ''
    label = float(back.visible[top].mean()); top = top & front.visible; colours = c.sheet['palette'].get(c.ev.get('lighting', 'neutral'), {})
    if c.img is None or c.img.ndim != 3 or front.name not in colours or back.name not in colours: return label, 0., 'there is no colour to compare'
    f, k = (_lab(np.array(colours[p.name][::-1])[None])[0, 1:] for p in (front, back))
    if np.linalg.norm(f - k) < 12: return label, 0., 'both parts have one hue'
    if top.sum() < 12: return label, 0., f'only {int(top.sum())} pixels of the nearer one show'
    seen = _lab(c.img[:, :, :3][top]); seen = seen[seen[:, 0] > 22][:, 1:]          # black line work has no hue and belongs to nobody
    if len(seen) < 12: return label, 0., f'only {len(seen)} coloured pixels of it show'
    df, dk = np.linalg.norm(seen - f, axis=1), np.linalg.norm(seen - k, axis=1); is_front, is_back = (df < TOL['hue']) & (df < dk - 3), (dk < TOL['hue']) & (dk < df - 3); told = is_front | is_back
    return label, float(is_back.sum() / max(1, told.sum())) if told.mean() > .3 else 0., '' if told.mean() > .9 else f'only {told.mean():.0%} of the paint there has the colour of either'


def _lab(bgr):
    """8 bit colours, blue first -> Lab. Lines and shadow change the first number; the other two are the hue"""
    return cv2.cvtColor(np.asarray(bgr, np.float32).reshape(-1, 1, 3) / 255, cv2.COLOR_BGR2LAB)[:, 0]


# ---------------------------------------------------------------------------------------------- 12 and 14


def _palette(c):
    s = c.tally('ASM-12', c.names(c.expected), 'part'); colours = c.sheet['palette'].get(c.ev.get('lighting', 'neutral'))
    for key in c.expected:
        if c.away(key): s.skip(_name(key), c.away(key)); continue
        p = c.usable(key)
        if p is None or p.visible is None or c.img is None or c.img.ndim != 3 or colours is None: s.ask(_name(key), 'not judged: not drawn, or no colour to compare'); continue
        seen = c.img[:, :, :3][p.visible]
        if len(seen) < 12: s.ask(p, f'only {len(seen)} pixels of it show'); continue
        d = _lab(seen) - _lab(np.array(colours[key[1]][::-1])[None])[0]; ok = float(((np.hypot(d[:, 1], d[:, 2]) <= TOL['hue']) & (np.abs(d[:, 0]) <= TOL['light'])).mean())
        if ok < TOL['colour_share']: s.bad(p, f"only {ok:.0%} of it has the sheet's colour {[int(v) for v in colours[key[1]]]}; it is mostly {[int(v) for v in np.median(seen, axis=0)[::-1]]}")
        else:
            odd = np.zeros_like(p.visible); lab = _lab(seen); odd[p.visible] = (np.hypot(d[:, 1], d[:, 2]) > TOL['hue']) & (lab[:, 0] > 22); _, _, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(odd.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), connectivity=8)
            most = int(max(st[1:, 4], default=0))
            if most > max(12, TOL['odd'] * len(seen)): s.ask(p, f"a patch of {most} pixels ({most / len(seen):.0%} of it) has neither the sheet's hue nor that of line work: what it is, is not known")
            else: s.ok(p)
    return s.close(f"{len(c.expected)} parts in the sheet's colours")


def _holes(c, p):
    """pixels shut in by the part's own outline where nothing but background colour is"""
    m = np.pad(p.mask, 1).astype(np.uint8); _, ids, st, _ = cv2.connectedComponentsWithStats(1 - m, connectivity=4); hole = ((ids > 1) if m[0, 0] == 0 else ids > 0)[1:-1, 1:-1] & c.ground & (m[1:-1, 1:-1] == 0)
    for q in c.rest(p):
        if q.visible is not None: hole &= ~q.visible
    return int(_solid(hole).sum())


def _strays(c):
    s = c.tally('ASM-14', ['nothing unaccounted for', 'masks match the picture'], 'check of the picture')
    if c.img is None: [s.ask(n, 'no picture to look at') for n in s.need]; return s.out
    drawn = ~c.ground if c.ground is not None else None
    if drawn is None: [s.ask(n, 'what is drawn cannot be told from the background') for n in s.need if n not in s.told]; return s.out
    known = np.zeros(drawn.shape, np.int16)
    for p in c.rest():
        if p.visible is None: continue
        known += p.visible; n = max(1, int(p.visible.sum())); empty = 1 - (p.visible & drawn).sum() / n; spill = (p.visible & ~p.mask).sum() / n
        if empty > .05: (s.ask if _pale(c, p.key) else s.bad)(p.id, f'{empty:.0%} of what is said to show of it is empty background in the picture')
        elif (doubt := int(_doubt(c, p).sum())): s.ask(p.id, f'{doubt} pixels of what is said to show of it have the colour of the background: paint or a hole, the picture cannot say')
        if p.whole and (gap := _holes(c, p)): s.ask(p.id, f'its own mask has a hole of {gap} pixels in it where the background shows')
        if spill > .02: s.bad(p.id, f'{spill:.0%} of what shows of it lies outside its own whole mask')
        if p.whole and p.state in SHOWN:
            lost = p.mask & drawn & ~p.visible
            for q in c.rest(p):
                if q.visible is not None: lost &= ~q.visible
            if lost.sum() > .05 * p.area: s.bad(p.id, f'{lost.sum() / p.area:.0%} of it neither shows nor is covered by anything')
    if (known > 1).sum() > .002 * drawn.sum(): s.bad('masks match the picture', f'{int((known > 1).sum())} pixels are said to show two parts at once')
    left = cv2.morphologyEx((drawn & (known == 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); _, _, st, mid = cv2.connectedComponentsWithStats(left, connectivity=8)
    big = [(z[4], at) for z, at in zip(st[1:], mid[1:]) if z[4] > max(12, TOL['stray'] * c.scale('pelvis') ** 2)]
    if big: s.bad('nothing unaccounted for', '; '.join(f'{n} drawn pixels at {at[0]:.0f},{at[1]:.0f} belong to no part' for n, at in big[:6]))
    for n in s.need: s.ok(n)
    return s.close(f'{int(drawn.sum())} drawn pixels, all accounted for')


# ---------------------------------------------------------------------------------------------- the gate
RULES = (('ASM-02', _present), ('ASM-04', _reuse), ('ASM-05', _joins), ('ASM-06', _landmarks), ('ASM-07', _lengths), ('ASM-08', _hands),
         ('ASM-09', _fingers), ('ASM-11', _widths), ('ASM-12', _palette), ('ASM-14', _strays))


def _owed(c): return observation_units(c.skel,c.sheet,c.actor,c.bound)


def _trust(c, clock, module=None):
    """Only current canonical parents and the exact raw output can be trusted."""
    if module is None: return False,'studio/observer.py is not there, so no observer is trusted'
    try:
        ok,why=module.trusted(c.observed,(c.ev.get('image') or {}).get('sha256'),clock,observation_artifact(c.bound),_owed(c))
    except Exception as x: return False,f'the observer check broke: {type(x).__name__}: {str(x)[:120]}'
    if ok is True and isinstance(c.observed.get('receipt'),dict) and not c.map_ok:
        return False,'the exact separately bound runner observation map is absent or stale'
    return ok is True,str(why)


def _observer(c, why): s = c.tally('ASM-15', ['observer'], 'observer'); s.ok('observer', why) if c.independent else s.ask('observer', f"not a trusted observation ({why}). What `source` says of itself proves nothing", 'proxy'); return s.close('a trusted observer read the picture')


def _held(F):
    """without a trusted observer a pass is only what somebody says: the same finding, open"""
    return [f if f['verdict'] != 'PASS' else finding(f['rule'], 'NEEDS REVIEW', f['entity'], f['expected'], f"{f['observed']} [by an untrusted observation]", [], f['units'], f['unit'], 'proxy') for f in F]


def visible_store_map(evidence,provided):
    """Match the caller's lineage-checked files to the unmodified observer receipt."""
    parts = evidence['observed']['parts']
    if type(parts) is not list or type(provided) is not dict:
        raise ValueError('invalid visible roster')
    seen, paths, matched = set(), set(), {}
    for part in parts:
        unit = part['id']
        if type(unit) is not str or not unit or unit in seen:
            raise ValueError('invalid or duplicate observed unit')
        seen.add(unit)
        ref = part.get('visible')
        if ref is None:
            continue
        pin = provided.get(unit)
        if any(type(p) is not dict or set(p)!={'path','sha256'} or type(p['path']) is not str
               for p in (ref,pin)):
            raise ValueError('missing or malformed visible mapping')
        path = Path(pin['path'])
        digest = ref['sha256']
        if (path.as_posix()!=pin['path'] or len(path.parts)!=4 or path.parts[0]!='.store'
                or '..' in path.parts or '\\' in pin['path'] or path.name!=ref['path']
                or path in paths or type(digest) is not str or len(digest)!=64
                or any(c not in '0123456789abcdef' for c in digest) or digest!=pin['sha256']):
            raise ValueError('stale or aliased visible mapping')
        paths.add(path)
        matched[unit] = dict(pin)
    if set(matched)!=set(provided):
        raise ValueError('extra visible mapping')
    return matched


def independent_amodal_map(evidence,provided,owed):
    """Separate caller-verified amodal refs; raw observed receipt untouched."""
    if 'amodal_witnesses' not in evidence:
        if provided is not None:raise ValueError('unexpected separately supplied amodal map on legacy evidence')
        return None
    if not owed or not isinstance(provided,dict) or not _exact(provided,evidence['amodal_witnesses']) or set(provided)!=set(owed):raise ValueError('separate independent amodal witness mapping missing, foreign or stale')
    return provided

def judge(evidence, base, skel, joints, projection, sheet, actor, facing=None, bound=None, reviews=(), trust=None, when=None, observation_mapping=None, amodal_mapping=None, visible_mapping=None):
    """evidence: parts-2 data. base: folder its paths start from. joints: the posed skeleton in the world. projection: this frame's camera.
    sheet: character-sheet-1 data. facing: the way the pelvis faces. bound: {motion, skeleton, camera, plan, sheet: sha256, layers: the canonical
    list, see IDENTITY} as they are NOW.
    when: {shot, frame, i, fps} of this frame. observation_mapping: separate runner-owned association of exact raw observation to canonical layers. reviews: signed records; trust: the key registry, the studio's own when left out.
    -> findings, SKL-01 and SKL-03 to 05 first"""
    bound = bound or {}; ev = evidence if isinstance(evidence, dict) else {}; image = ev.get('image') if isinstance(ev.get('image'), dict) else {}; not_judged = ''; when = when or {}; at = dict(shot=when.get('shot', 'all'), frame=when.get('frame', 0))
    body = stamp(SK.check_joints(skel, joints, facing), 'posed skeleton', bound.get('motion', ''), 'character/skeleton.py', SK.VERSION, 'motion', **at, parents=[bound.get('skeleton')]) + SK.stamp_build(skel.data, bound.get('skeleton', ''), sheet, bound.get('sheet'), **at)
    if not ev: not_judged = 'no assembled picture was given'
    elif any(not point(joints.get(j), 3) for j in SK.JOINTS): not_judged = 'not judged: the posed skeleton is incomplete'
    if not_judged: out = [finding(r, 'NEEDS REVIEW', actor, WANT[r], not_judged, [], ['picture'], 'picture') for r in WANT]
    else:
        c = Case(ev, base, skel, joints, projection, sheet, actor); run = lambda rule, fn, *a: guarded(rule, actor, WANT[rule], fn, c, *a); c.twice, c.strange = [], []
        c.bound=bound; c.map_ok=False; c.map_bad=False; c.amodal_mapping=None
        c.visible_mapping = None
        if visible_mapping is not None:
            try:
                c.visible_mapping = visible_store_map(ev,visible_mapping)
            except (KeyError,AttributeError,TypeError,ValueError):
                c.visible_mapping = {}
                c.visible_scope_bad = True
        if 'amodal_witnesses' in ev or amodal_mapping is not None:
            try:c.amodal_mapping=independent_amodal_map(ev,amodal_mapping,set(_owed(c)))
            except (ValueError,KeyError,TypeError):c.amodal_scope_bad=True
        if observation_mapping is not None:
            try: c.map_ok=_exact(observation_mapping,globals()['observation_mapping'](ev,bound,when,_owed(c)))
            except (ValueError,TypeError,KeyError): c.map_ok=False
            c.map_bad=not c.map_ok
        c.independent, why = _trust(c, {k: when.get(k) for k in ('shot', 'frame', 'i', 'fps')}, OBSERVER); F = {'ASM-01': run('ASM-01', _read, bound, when)}
        if getattr(c,'visible_scope_bad',False):
            F['ASM-01'].append(finding('ASM-01','FAIL',f'{actor}|visible',WANT['ASM-01'],'observed visible mapping missing, foreign or stale',[],['visible-map'],'check of evidence'))
        if getattr(c,'amodal_scope_bad',False):
            F['ASM-01'].append(finding('ASM-01','FAIL',f'{actor}|amodal',WANT['ASM-01'],'separate independent amodal witness mapping missing, foreign or stale',[],['amodal-map'],'check of evidence'))
        if skel.data['sheet']['sha256'] != bound.get('sheet'): F['ASM-01'].append(finding('ASM-01', 'FAIL' if bound.get('sheet') else 'NEEDS REVIEW', f'{actor}|sheet', WANT['ASM-01'], 'stale: the skeleton was built from another version of the character sheet' if bound.get('sheet') else 'the caller did not say which character sheet is current', [], ['sheet'], 'check of the evidence'))
        F['ASM-13'] = run('ASM-13', _hidden); F['ASM-10'] = run('ASM-10', _order)
        F.update({rule: run(rule, fn) for rule, fn in RULES}); F['ASM-03'] = run('ASM-03', _ownership, verdict(F['ASM-10']) == 'PASS')
        F['ASM-15'] = run('ASM-15', _observer, why); out = [f for r in sorted(F) for f in (F[r] if c.independent or r in ('ASM-01', 'ASM-15') else _held(F[r]))]
    observed = ev.get('observed') if isinstance(ev.get('observed'), dict) else {}; who = observed.get('observer') if isinstance(observed.get('observer'), dict) else {}
    out = stamp(out, str(image.get('path', '')), str(image.get('sha256', '')), 'character/assembly.py', VERSION, f"{observed.get('source', 'none')}:{who.get('name', '')}", **at,
                parents=[bound.get(k) for k in ('motion', 'skeleton', 'camera', 'plan', 'sheet')] + [sha_data(l) for l in bound.get('layers') or []] + [sha_data(ev),sha_data(observation_mapping)] + ([sha_data(amodal_mapping)] if amodal_mapping is not None else []) + ([sha_data(visible_mapping)] if visible_mapping is not None else []))
    return body + reviewed(out, reviews, trust, never=('ASM-01', 'ASM-02'))


_T = 'f2_character:'
def _r(id, unit_, tol, faults, controls=(), src='engineering choice on plain test figures, needs review on real drawings'):
    return register(id, WANT[id], 'every character in every drawn frame', ['parts-2', 'skeleton-1', 'posed joints', 'camera', 'character-sheet-1'], unit_, tol, src,
                    [_T + c for c in ('assembled valid',) + tuple(controls)], [_T + f for f in faults])
REGISTRY = [
    _r('ASM-01', 'check of the evidence', dict(copied=TOL['copied']), ['asm stale skeleton', 'asm stale sheet', 'asm mask file changed', 'asm evidence missing', 'asm one source on both sides', 'asm marks copied from the projection', 'asm mirrored camera', 'asm expected list leaves a part out', 'asm hand ids exchanged', 'asm layer version changed', 'asm true in place of a number', 'asm mask of another part', 'asm old silhouette', 'asm optional layer actor metadata cannot contradict canonical', 'asm optional sheet metadata cannot contradict canonical', 'asm raw observer requires exact separate runner map'], src='exact; copied: engineering choice'),
    _r('ASM-02', 'part', 'pieces over 5 percent of the part', ['asm hand missing', 'asm hand not observed', 'asm extra arm observed', 'asm ink cut through the shin']),
    _r('ASM-03', 'part', '2 x joint', ['asm arms swapped']),
    _r('ASM-04', 'pair', dict(shape=TOL['same_shape'], ink=TOL['same_ink']), ['asm far limb copied', 'asm far limb copied, turned and darkened', 'asm reuse declared but wrong']),
    _r('ASM-05', 'seam', dict(gap=TOL['gap'], shared=TOL['shared'], seam=TOL['seam'], swallowed=TOL['swallowed'], ink_seam=TOL['ink_seam']), ['asm ink cut at the wrist', 'asm ink cut at the ankle', 'asm boot detached', 'asm boot slipped, still overlapping', 'asm wrist gap', 'asm neck seam open', 'asm neck seam half open', 'asm collar loose']),
    _r('ASM-06', 'mark', dict(joint=TOL['joint'], finger=TOL['finger'], on_part=TOL['on_part']), ['asm knee drawn backwards', 'asm marks off the drawing']),
    _r('ASM-07', 'limb', TOL['length'], ['asm forearm stretched', 'asm forearm ink stretched, marks right'], ['assembled foreshortened arm']),
    _r('ASM-08', 'hand', 'triangle at least 0.12 of the knuckle row squared', ['asm thumb reversed', 'asm wrong hand', 'asm renderer labels only']),
    _r('ASM-09', 'hand', dict(pixels_per_finger=TOL['finger_pixels'], opening='1.6 and 1.8 finger spacings'), ['asm sixth finger', 'asm four fingers', 'asm renderer labels only']),
    _r('ASM-10', 'crossing pair', TOL['depth'], ['asm order wrong', 'asm order wrong in the paint only'], ['assembled hidden far arm']),
    _r('ASM-11', 'part', TOL['width'], ['asm thigh too thin']),
    _r('ASM-12', 'part', dict(hue=TOL['hue'], light=TOL['light'], share=TOL['colour_share'], odd=TOL['odd']), ['asm palette of another character', 'asm odd patch in a part']),
    _r('ASM-13', 'claim', dict(least=TOL['hidden'], whole=1., place=TOL['place']), ['asm hidden claim with the mask of the head', 'asm hidden claim with a mask elsewhere', 'asm hidden behind something not nearer', 'asm false hidden claim', 'asm false out of frame claim'], ['assembled hidden far arm']),
    _r('ASM-14', 'check of the picture', TOL['stray'], ['asm extra arm painted only', 'asm mask of nothing', 'asm hole in the colour of the background', 'asm sleeve in the colour of the background']),
    _r('ASM-15', 'observer', 'none', ['asm renderer relabelled as observer', 'asm copied marks moved half a pixel', 'asm no observer module', 'asm receipt for other parts', 'asm copied marks under a real receipt', 'asm raw observer requires exact separate runner map'], src='exact: studio/observer.py decides'),
]
