"""COVERAGE: what has to be checked in this project, and whether it was.

A gate reports what it happened to look at. This module works out, from the project itself, everything that has to be looked at, and then
holds the gates' findings to that list. It never reads a finding to decide what is required.

    result = check(pack, findings, registry)            for data in hand
    problems, result = run_problems(m, project, R, POL) for studio/run.py

THE PACK (a missing part leaves its kinds unaccounted for, which blocks)
    name
    plan       a plan module's SHOTS, STATES, EVENTS, SOURCE_CAST as a dict, or the same in lower case, with any of: beats, panels, dialogue,
               narration, cast, shots, states, events, forces, contacts, relations, poses, transitions, entities
    movement   motion-3. The older bake and motion-2 are read as far as they go, and always leave the finding OLD FORMAT
    world      a world file: places, entities, forces, lights, weather
    assets, layers, exposures, sound, export
    story      the story as it was read in, not as the plan retells it: any of story-source-1, reading-1, series-chapter-manifest-1
    parts      parts-2 records, each with held_in: the file it was read from. The only source for whether something is hidden or out of the picture
    waivers    NOT APPLICABLE and the other excuses, signed: see judge_waiver
    artifacts  {role: file id}   which file on record is the plan, the movement, the pictures and so on (ROLE_KINDS). story may be a list
    files      {file id: {kind, version, fingerprint, sha256, made_from: {id: version}, stale}}  every file evidence may be measured on, as it is NOW

An entity is {id, kind}. Its time is `t` [from, to) in seconds or `i` [first, last] in samples. Kinds are registry.KINDS. Ids made here:
actor/part ("a/Lknee"), shot/aspect ("s1/lens"), one|other for a relationship ("a|b"), none:kind for a kind the project never mentions.

UNITS. A rule that judges pictures is owed on film frames, any other timed rule on samples of the movement, everything else on the entity
itself (unit "item", whose one unit is the entity's id). A finding names the exact units it judged: [0, 1, 2] is three units, [[0, 2]] is a range.
Ranges of film frames leave out their end, as an export does: [[0, 2]] is frames 0 and 1.
Missing, extra and duplicate units are reported apart. An extra unit blocks: a check that judged moments that are not owed ran on another clock.

WHICH FILE. Every obligation names the one file it has to be answered on, worked out from the rule's inputs and the kind of thing, never from the finding:
a rule about pictures on the pictures on record, a rule about movement on the movement. No such file on record is itself a gap.

THE STORY says which panels, moments and actions there are. The plan is held to that list; it does not write it.

A SIGNED REVIEW settles the exact units it names, and only where a check looked at them and left them open. It never overrides a FAIL, and it does not
stand in for a check that did not run.

VERDICT. PASS only when every obligation is MET (or excused on exactly the units nobody measured) and nothing is unexplained.

EVIDENCE holds for one version of one file: the key carries its id, version, fingerprint (which covers its parents) and sha256, so changing a file and
putting the same bytes back does not revive what was said of it. A review, and an excuse, count only while their signature verifies (sign, signed_ok)."""
import datetime, hashlib, importlib.util, json, math, re, sys, uuid
from fractions import Fraction
from pathlib import Path
R = Path(__file__).resolve().parent.parent
if str(R / 'studio') not in sys.path:
    sys.path.insert(0, str(R / 'studio'))
import registry as REG
import signer as SG
from findings import finding_key, reason_of
VERSION = 'obligations-4'

MET, FAILED, REVIEW, MISSING = 'MET', 'FAILED', 'NEEDS REVIEW', 'MISSING'
EXCUSED = 'EXCUSED'                                     # accepted waivers cover every unit, and none was measured
VERDICTS = ('PASS', 'FAIL', 'NEEDS REVIEW')
COUNTS = ('measured', 'reviewed')                       # evidence that can meet an obligation
WEAK = ('proxy', 'declared')                            # evidence that never can

SIDES = ('L', 'R')
CENTRE_JOINTS = ('pelvis', 'spine1', 'spine2', 'chest', 'neck', 'head', 'head_top')
SIDE_JOINTS = ('clavicle', 'shoulder', 'elbow', 'wrist', 'hand', 'hip', 'knee', 'ankle', 'heel', 'ball', 'toe')
FINGERS = tuple(f'{f}{n}' for f in ('thumb', 'index', 'middle', 'ring', 'little') for n in (1, 2, 3, 4))
HUMAN = {
    'joint': [*CENTRE_JOINTS, *(s + j for s in SIDES for j in SIDE_JOINTS)],
    'finger': [s + f for s in SIDES for f in FINGERS],
    'body-part': ['skull', 'neck-part', 'torso', 'hips', *(s + p for s in SIDES for p in ('upper-arm', 'forearm', 'palm', 'thigh', 'shin', 'foot'))],
    'facial-feature': ['mouth', 'nose', 'jaw', 'hair', *(s + p for s in SIDES for p in ('eye', 'brow', 'ear'))],
}
BODY_LISTS = {'joint': 'joints', 'finger': 'fingers', 'body-part': 'parts', 'facial-feature': 'face'}       # where another species lists its own, in the cast
CAMERA_KINDS = ('camera-position', 'camera-move', 'lens', 'eyeline', 'screen-direction', 'composition')
ONCE = {'beat', 'panel', 'action', 'material', 'asset', 'cut', 'transition', 'shot', 'key-pose', 'breakdown', 'export'}     # owed once, not at every moment
PICTURE = {'image', 'frame', 'layer', 'film', 'parts-2', 'picture', 'mask', 'render', 'landmarks', 'exposure sheet'}   # a rule with one of these inputs judges pictures

# The files a film is made of, in the order they are made. A role is what a file is for; kinds are what the policy may call it.
ROLE_KINDS = {'story': ('data', 'story-source', 'story-reading'), 'plan': ('plan', 'plan-2'), 'world': ('world',), 'movement': ('bake', 'motion'), 'camera': ('camera', 'data'), 'pictures': ('rendered', 'production-optical-part-observation'), 'soundtrack': ('soundtrack',), 'film': ('film', 'video')}
ORDER = {'story': 0, 'plan': 1, 'world': 1, 'movement': 2, 'camera': 2, 'pictures': 3, 'soundtrack': 3, 'asset': 3, 'film': 4}
MADE_FROM = {'plan': ('story',), 'movement': ('plan',), 'camera': ('plan',), 'pictures': ('plan', 'movement', 'camera'), 'film': ('plan', 'movement', 'pictures')}
# a rule's inputs -> the file it judges. The first that fits: the last thing made is what is judged, the rest is what it is compared with
JUDGES = (
    ('film', {'film', 'delivered file'}),
    ('soundtrack', {'soundtrack-1'}),
    ('pictures', PICTURE | {'rendered-2'}),
    ('movement', {'movement', 'bake', 'motion-3', 'posed joints', 'trajectory', 'air tracks'}),
    ('camera', {'camera', 'camera-1'}),
    ('world', {'world file', 'world field'}),
    ('plan', {'plan', 'script', 'plan-2', 'support plan', 'source pages', 'panel records'}),
)
ALWAYS = {'export': ('film', 'soundtrack', 'pictures'), 'frame': ('pictures', 'film')}      # what is delivered is judged on what is delivered; else the first of these
STORY_FORMATS = ('story-source-1', 'reading-1', 'series-chapter-manifest-1')
IN_PICTURES = ('body-part', 'finger', 'facial-feature')     # parts-2 says of each of these, on each frame, whether it can be seen

# words other files use for a kind. Anything not here and not in registry.KINDS is an unknown kind and blocks
ALIASES = {
    'object': 'prop', 'vehicle': 'prop', 'crowd': 'character', 'person': 'character', 'debris': 'particles', 'dust': 'particles', 'rain': 'weather', 'snow': 'weather',
    'building': 'environment', 'wall': 'environment', 'door': 'environment', 'platform': 'environment', 'tree': 'environment', 'place': 'environment', 'plate': 'environment',
    'floor': 'terrain', 'ground': 'terrain', 'stairs': 'terrain', 'point': 'light', 'sun': 'light', 'lamp': 'light', 'pull': 'force', 'push': 'force', 'blast': 'force', 'impact': 'force',
    'sfx': 'sound-cue', 'music': 'sound-cue', 'ambience': 'sound-cue', 'voice': 'sound-cue', 'sound': 'sound-cue', 'film': 'export', 'key': 'key-pose', 'in-between': 'inbetween',
}
# waiver type -> the kinds it can excuse, and whether it reaches only rules that judge pictures
MOVING = {'exposure', 'inbetween', 'breakdown', 'key-pose', 'character', 'camera-move', 'particles', 'effect'}
SEEN = set(REG.KINDS['people']) - {'physical-state', 'narrative-state'} | set(REG.KINDS['things']) | set(REG.KINDS['world']) | {'contact', 'layer', 'eyeline', 'inbetween', 'exposure'}
WAIVERS = {
    'not-applicable': (REG.ALL_KINDS, False),
    'hold': (MOVING, False),
    'stylization': (SEEN | {'joint', 'composition'}, False),
    'occlusion': (SEEN, True),
    'off-camera': (SEEN, True),
}
# Words that give a thing away when the plan's own text mentions it and nobody registered it: a claim that there is none is then not true
TELLS = {
    'weather': 'rain snow storm fog mist hail thunder', 'wind': 'wind breeze gust gale', 'light': 'lamp lantern candle torch sunlight moonlight spotlight', 'shadow': 'shadow silhouette',
    'particles': 'dust smoke spark ash ember debris splinter', 'weapon': 'sword knife gun rifle pistol spear bow dagger axe', 'effect': 'explosion flash shockwave glow',
    'force': 'push pull blast shove impact', 'accessory': 'necklace earring glasses bracelet ring hat', 'terrain': 'floor ground stairs slope',
}
TELLING = ('beats', 'panels', 'actions', 'shots', 'events', 'poses', 'relations', 'transitions')     # what happens and what is drawn. What people say is left out: they may speak of rain on a dry day
WILD = re.compile(r'[*?%]|^(all|any|every|everything|everyone|project|whole|film)$', re.I)

# which file of the film a problem is about: it holds up the stages that use that file or anything made later. A code that is not here holds up every stage
PROBLEM_ROLE = {
    **dict.fromkeys(['NO STORY', 'STORY NOT READ'], 'story'),
    **dict.fromkeys(['EMPTY PROJECT', 'NO SHOTS', 'UNREAD PART', 'UNKNOWN KIND', 'NO ID', 'UNKNOWN BODY', 'STORY NOT SHOWN', 'STORY CHANGED', 'NOT IN THE STORY', 'UNREGISTERED ENTITY',
                     'WAIVER REFUSED', 'UNKNOWN RULE', 'UNREADABLE FINDING', 'DUPLICATE KEY', 'FAULT WITH NO OBLIGATION', 'OPEN FINDING', 'UNRELATED FINDING', 'AMBIGUOUS OBLIGATION', 'DUPLICATE ID'], 'plan'),
    **dict.fromkeys(['NO MOVEMENT', 'UNKNOWN FORMAT', 'EMPTY MOVEMENT', 'OLD FORMAT', 'BAD TIMES', 'BAD TIME', 'MISSING SAMPLES', 'BAD PRESENCE', 'NOT IN THE MOVEMENT', 'NEVER THERE', 'BAD CONTACT',
                     'OVERLAPPING SHOTS', 'UNPLANNED TIME'], 'movement'),
    **dict.fromkeys(['BAD PICTURE RECORD', 'STALE PICTURE RECORD', 'DUPLICATE PICTURE RECORD', 'NOT A NATIVE SAMPLE', 'BAD EXPORT', 'FRAMES DO NOT FIT'], 'pictures'),
    'NOTHING MEASURED': 'film',
}

REGISTRY = [dict(id=id, family='obligations', purpose=purpose, applies_to=['studio'], inputs=['plan', 'movement', 'findings'], unit='unit', tolerance='exact',
                 tolerance_source='FOUNDATION.md, Findings', department='studio', severity='block', controls=controls.split(), faults=faults.split(), checker='studio/obligations.py:' + func)
            for id, purpose, func, controls, faults in [
    ('OBL-01', 'everything in the project is known, timed and of a known kind', 'generate', 'f1:GEN-P1 f1:GEN-P2', 'f1:GEN-N1 f1:GEN-N2 f1:GEN-N3 f1:GEN-N4 f1:GEN-N5'),
    ('OBL-02', 'every obligation is met by fresh, measured, complete evidence', 'reconcile', 'f1:COV-P1 f1:COV-P2 native_sound_coverage:test_exact_registered_procedural_native_intent_and_foreign_guard native_semantic_coverage:test_current_two_rates_and_foreign_scope native_final_coverage:test_two_rate_exact_decoded_technical_and_holds', 'f1:COV-N1 f1:COV-N2 f1:COV-N3 f1:COV-N4 f1:COV-N5 f1:COV-N6 f1:COV-N7 f1:COV-N8 native_sound_coverage:test_incomplete_or_foreign_scope_never_settles native_sound_coverage:test_independent_exact_scope_never_rewrites_signed_rows native_semantic_coverage:test_current_two_rates_and_foreign_scope native_final_coverage:test_two_rate_exact_decoded_technical_and_holds'),
    ('OBL-03', 'an excuse is typed, specific and tied to one entity, rule, range and file version', 'judge_waiver', 'f1:WVR-P1 f1:WVR-P2', 'f1:WVR-N1 f1:WVR-N2 f1:WVR-N3 f1:WVR-N4'),
]]


# ---- small helpers

def is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def is_index(x):
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def is_span(x):
    return isinstance(x, (list, tuple)) and len(x) == 2 and all(is_number(v) for v in x) and x[0] <= x[1]


def is_range(x):
    return isinstance(x, (list, tuple)) and len(x) == 2 and all(is_index(v) for v in x) and x[0] <= x[1]


def read_units(x, unit=''):
    """(set of units, units named more than once, '') from a list of units and ranges, or (empty, empty, why it cannot be read).
    A range includes both ends, except of film frames, where [a, b] leaves out b"""
    if not isinstance(x, (list, tuple)) or not x:
        return set(), set(), 'it does not name the units it judged'
    got, twice, end = set(), set(), 0 if str(unit).rstrip('s') == 'frame' else 1
    for u in x:
        if is_index(u) or (isinstance(u, str) and u):
            new = {u}
        elif is_range(u) and u[0] < u[1] + end:
            new = set(range(u[0], u[1] + end))
        else:
            return set(), set(), f'{u!r} is neither a unit nor a range'
        twice |= got & new
        got |= new
    return got, twice, ''


def packed(units, unit=''):
    """a set of units as ranges, in the form read_units reads"""
    out, end = [], 1 if str(unit).rstrip('s') == 'frame' else 0
    for n in sorted(u for u in units if is_index(u)):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return [[a, b + end] for a, b in out] + sorted(u for u in units if not is_index(u))


def problem(code, about, detail, role=None):
    """role: the file of the film it is about (ORDER); by default what PROBLEM_ROLE says of the code. '' concerns everything, always"""
    return dict(code=code, about=str(about), detail=str(detail)[:300], role=PROBLEM_ROLE.get(code, '') if role is None else role)


def rows_of(x):
    """a list of dicts from a list of dicts or plain ids, or a dict of id: facts"""
    if isinstance(x, dict):
        return [dict(v, id=k) if isinstance(v, dict) else dict(id=k, value=v) for k, v in x.items()]
    return [dict(r) if isinstance(r, dict) else dict(id=r) for r in x or []]


def listed(x):
    return [] if x is None else [x] if isinstance(x, (str, dict)) else list(x)


def specific(text):
    """a reason says something: four different words or more"""
    return len({w.lower() for w in re.findall(r"[^\W\d_]{2,}", str(text or ''))}) >= 4


def kind_of(word):
    word = str(word or '').strip().lower().replace('_', '-')
    return word if word in REG.ALL_KINDS else ALIASES.get(word, word)


# ---- the movement: its clock, and who is where

class Movement:
    """rate, first time, number of samples; for each actor the samples on which they are present, and those the data has them in"""

    def __init__(self):
        self.rate, self.start, self.n = Fraction(1), Fraction(0), 0
        self.present, self.found, self.reasons = {}, {}, {}
        self.contacts, self.events, self.surfaces, self.objects, self.species = [], [], [], [], {}

    def every(self):
        return set(range(self.n))

    def at(self, spans):
        """samples inside these [from, to) seconds, compared as fractions. A moment is the next sample; the last sample belongs to a span that reaches the end"""
        out = set()
        for a, b in spans:
            first, stop = (math.ceil((Fraction(str(t)) - self.start) * self.rate) for t in (a, b))
            stop = first + 1 if a == b else self.n if stop >= self.n - 1 else stop
            out |= set(range(max(0, first), min(stop, self.n)))
        return out


def rate_of(x):
    if is_index(x) and x > 0:
        return Fraction(x)
    if isinstance(x, (list, tuple)) and len(x) == 2 and all(is_index(v) and v > 0 for v in x):
        return Fraction(*x)
    return None


def read_movement(mv, bad):
    M = Movement()
    if not mv:
        bad.append(problem('NO MOVEMENT', 'movement', 'the project has no movement data, so nothing in it can be timed'))
        return M
    new = mv.get('format') == 'motion-3'
    old = mv.get('format') == 'motion-2' or ('frames' in mv and 'fps' in mv)
    if not new and not old:
        bad.append(problem('UNKNOWN FORMAT', 'movement', f"it is not motion-3 (format {mv.get('format')!r})"))
        return M
    rows = mv.get('samples') if 'samples' in mv else mv.get('frames')
    rate = rate_of(mv.get('hz', mv.get('fps')))
    if not rows or rate is None or not all(isinstance(s, dict) for s in rows):
        bad.append(problem('EMPTY MOVEMENT', 'movement', 'it needs samples and a whole-number rate'))
        return M
    M.rate, M.n = rate, len(rows)
    for i, s in enumerate(rows):
        for who in s.get('actors') or s.get('J') or {}:
            M.found.setdefault(str(who), set()).add(i)
    M.contacts, M.events = rows_of(mv.get('contacts')), rows_of(mv.get('events'))
    if new:
        numbers = [s.get('i') for s in rows]
        if any(not is_index(v) or v != k for k, v in enumerate(numbers)):
            at = next(k for k, v in enumerate(numbers) if not is_index(v) or v != k)
            bad.append(problem('MISSING SAMPLES', 'movement', f'samples count 0, 1, 2 and so on; the one in place {at} says {numbers[at]!r}'))
            M.n = max([M.n] + [v + 1 for v in numbers if is_index(v)])                   # what is missing is still owed
        if not is_index(mv.get('samples_n')) or mv.get('samples_n') != len(rows):
            bad.append(problem('MISSING SAMPLES', 'movement', f"samples_n says {mv.get('samples_n')!r}, the file has {len(rows)}"))
            M.n = max(M.n, mv['samples_n']) if is_index(mv.get('samples_n')) else M.n
        M.surfaces, M.objects = rows_of(mv.get('surfaces')), rows_of(mv.get('objects'))
        M.species = {str(w): (s or {}).get('species') for w, s in (mv.get('skeletons') or {}).items()}
        read_presence(M, mv.get('presence') or {}, bad)
    else:
        bad.append(problem('OLD FORMAT', 'movement', 'this is not motion-3: it does not say who is present and who is absent, so everybody is owed all the time'))
        times = [s.get('t') for s in rows]
        if not all(is_number(t) for t in times):
            bad.append(problem('BAD TIMES', 'movement', 'every sample needs a time'))
        else:
            M.start = Fraction(str(times[0]))
            gaps = [round(a, 4) for a, b in zip(times, times[1:]) if abs((b - a) * float(rate) - 1) > .5]
            if gaps:
                bad.append(problem('MISSING SAMPLES', 'movement', f'samples are not {rate} a second after {gaps[:6]} s'))
    return M


def read_presence(M, presence, bad):
    """every actor is present or absent on every sample, exactly once, and the data agrees. Seen or not seen is another matter, and is never stated here"""
    for who in sorted(set(presence) | set(M.found) | set(M.species)):
        taken = set()
        state = {'present': set(), 'absent': set()}
        for row in listed(presence.get(who)):
            if not isinstance(row, dict) or not is_range(row.get('i')) or row.get('state') not in state:
                bad.append(problem('BAD PRESENCE', who, f'a row is {{i: [first, last], state: present or absent, reason}}, not {row!r}'))
                continue
            here = set(range(row['i'][0], row['i'][1] + 1))
            if here & taken or here - M.every():
                bad.append(problem('BAD PRESENCE', who, f"samples {row['i']} are given twice or are not in the movement"))
            if row['state'] != 'present' and not specific(row.get('reason')):
                bad.append(problem('BAD PRESENCE', who, f"{row['state']} on samples {row['i']} gives no specific reason"))
                row = dict(row, state='present')                 # an unexplained absence is not accepted: they are owed as if they were there
            taken |= here
            state[row['state']] |= here & M.every()
            M.reasons.setdefault(who, []).append(f"{row['state']} {row['i']}: {row.get('reason')}")
        left = M.every() - taken
        if left:
            bad.append(problem('BAD PRESENCE', who, f'nothing says whether they are there on samples {packed(left)[:6]}'))
        ghost = state['absent'] & M.found.get(who, set())
        if ghost:
            bad.append(problem('BAD PRESENCE', who, f'called absent on samples {packed(ghost)[:6]}, and the movement has them there'))
        M.present[who] = M.every() - (state['absent'] - ghost)


# ---- entities

class Entities:
    def __init__(self, M, bad):
        self.d, self.M, self.bad = {}, M, bad

    def add(self, id, kind, on=None, source='plan', why='', **facts):
        """on: the samples it is there (None: all of them)"""
        kind = kind_of(kind)
        if not isinstance(id, str) or not id.strip():
            self.bad.append(problem('NO ID', source, f'something of kind {kind!r} has no id'))
        elif kind not in REG.ALL_KINDS:
            self.bad.append(problem('UNKNOWN KIND', id, f'{kind!r} is not a kind the studio can check (registry.KINDS)'))
        elif id.startswith('none:') and source != 'studio':
            self.bad.append(problem('NO ID', id, 'ids that start with none: stand for what a project does not have'))
        elif (id, kind) in self.d:
            self.d[id, kind]['on'] |= self.M.every() if on is None else set(on)
        else:
            self.d[id, kind] = dict(id=id, kind=kind, on=self.M.every() if on is None else set(on), source=source, why=why or f'the {source} names it', **facts)

    def when(self, row, fallback=None):
        """the samples a row states, by `i` in samples or `t` in seconds; `fallback` when it states neither"""
        i, t = row.get('i'), row.get('t', row.get('time', row.get('interval')))
        if isinstance(i, dict):                             # a contact: from the approach to the release
            flat = [v for x in i.values() for v in (x if isinstance(x, (list, tuple)) else [x]) if is_index(v)]
            i = [min(flat), max(flat)] if flat else 'no samples'
        if i is not None:
            rows = [i] if is_range(i) else i
            if isinstance(rows, (list, tuple)) and rows and all(is_range(r) for r in rows):
                return {n for a, b in rows for n in range(a, b + 1)}
        elif t is None:
            return fallback
        else:
            spans = [[t, t]] if is_number(t) else [t] if is_span(t) else t
            if isinstance(spans, (list, tuple)) and spans and all(is_span(s) for s in spans):
                return self.M.at(spans)
        self.bad.append(problem('BAD TIME', row.get('id'), f"its time is neither [from, to] seconds nor [first, last] samples: {row.get('t', row.get('i'))!r}"))
        return self.M.every()                               # not known when: owed all the time


KNOWN_PLAN = {'beats', 'panels', 'actions', 'excluded', 'dialogue', 'narration', 'cast', 'shots', 'states', 'events', 'forces', 'contacts', 'relations', 'poses', 'transitions', 'entities',
              'source_cast', 'anchors', 'name', 'title', 'about', 'format', 'fps', 'seconds', 'version', 'notes'}
KNOWN_PACK = {'native_role_selection', 'name', 'story', 'plan', 'movement', 'world', 'assets', 'layers', 'exposures', 'sound', 'export', 'parts', 'waivers', 'artifacts', 'files'}


def native_plan_view(raw,movement):
    """Canonical plan-2 projection for legacy whole-film obligation names.
    The original exact typed plan remains in the manifest and is independently
    checked by its own source/planning gates. Unknown top-level keys are kept
    as unread instead of silently dropping source content. No gate verdicts
    or asset approval are manufactured by this projection."""
    from plan import schema as X
    if raw.get('format')!='plan-2':return raw
    view={k:v for k,v in raw.items() if k in KNOWN_PLAN or k not in X.TOP}
    cast=[dict(id=x['id'],role=x.get('level','')) for x in raw.get('characters',[])];ids={x['id'] for x in cast};view['cast']=cast
    ents=[dict(id=x['id'],kind='prop') for x in raw.get('props',[])]
    for x in raw.get('places',[]):
        ents.append(dict(id=x['id'],kind='environment'))
        ents.extend(dict(id=y['id'],kind='terrain') for y in x.get('surfaces',[]))
    view['entities']=ents
    fps=rate_of(raw.get('fps'));m=movement or {};hz=rate_of(m.get('hz'));native=hz/fps if fps and hz else None
    shots=[]
    for q in raw.get('shots',[]):
        x=dict(q);x['focus']=q['focus'] if q.get('focus') in ids else None;x['extra']=[a for a in q.get('extra',[]) if a in ids]
        if native and native.denominator==1 and is_range(q.get('f')):x['i']=[q['f'][0]*int(native),q['f'][1]*int(native)-1]
        shots.append(x)
    view['shots']=shots
    if raw.get('unresolved'):view['unresolved']=raw['unresolved'] # still unread/held
    return view

def generate(pack, registry=None):
    """OBL-01: the obligations of a project. Returns {name, entities, obligations, problems, files, seen, waivers}"""
    registry = registry or REG.Registry()
    bad = []
    pack = pack if isinstance(pack, dict) else {}
    plan = native_plan_view({str(k).lower(): v for k, v in (pack.get('plan') or {}).items()},pack.get('movement'))
    for part, known in ((pack, KNOWN_PACK), (plan, KNOWN_PLAN)):
        for k in sorted(set(part) - known):
            if part[k]:
                bad.append(problem('UNREAD PART', k, 'the project has a part this module does not read, so nothing in it would be checked'))
    if not any(pack.get(k) for k in KNOWN_PACK - {'native_role_selection', 'name', 'story', 'parts', 'waivers', 'artifacts', 'files'}):
        bad.append(problem('EMPTY PROJECT', pack.get('name') or 'project', 'there is nothing in it. Nothing to check is not a pass'))
        return dict(name=pack.get('name'), entities=[], obligations=[], problems=bad, files={}, artifacts={}, seen={}, waivers=listed(pack.get('waivers')))
    files, artifacts = pack.get('files') or {}, check_files(pack, bad)
    M = read_movement(pack.get('movement'), bad)
    E = Entities(M, bad)
    shots = plan['shots'] = rows_of(plan.get('shots'))
    add_camera(E, shots)
    add_story(E, plan, shots)
    add_told(E, listed(pack.get('story')), plan)
    people = add_people(E, plan, pack)
    add_things(E, plan, pack)
    add_relations(E, plan, pack, people)
    frames = add_edit(E, plan, pack)
    check_names(E, plan, people)
    for kind in sorted(REG.ALL_KINDS - {k for _, k in E.d}):
        E.add('none:' + kind, kind, said=mentions(plan, pack.get('world') or {}, kind), source='studio', why=f'nothing in the project mentions any {kind}: either it is missing, or a not-applicable waiver on none:{kind} says why there is none')
    obligations = [o for e in E.d.values() for o in owed(e, registry, frames, artifacts, files)]
    seen = read_visibility(pack.get('parts'), artifacts, files, E, bad)
    return dict(name=pack.get('name'), entities=list(E.d.values()), obligations=obligations, problems=bad, files=files, artifacts=artifacts, seen=seen, waivers=listed(pack.get('waivers')))


def check_files(pack, bad):
    """{role: file id} of the files that are on record, of the right kind, unchanged, and made from one another. The rest is a problem"""
    files, good = pack.get('files') or {}, {}
    given = pack.get('artifacts') or {}
    for role in sorted(set(given) - set(ROLE_KINDS)):
        bad.append(problem('WRONG KIND', role, 'no file of a film has this role'))
    for role, kinds in ROLE_KINDS.items():
        for id in listed(given.get(role)):
            now = files.get(id)
            if not now:
                bad.append(problem('NOT ON RECORD', role, f'{id} is not a file on record', role))
            elif now.get('kind') not in kinds:
                bad.append(problem('WRONG KIND', role, f"{id} is on record as {now.get('kind')!r}; the {role} is of kind {' or '.join(kinds)}", role))
            elif now.get('stale'):
                bad.append(problem('NOT CURRENT', role, f"{id}: {now['stale']}", role))
            else:
                good.setdefault(role, []).append(id)
        if pack.get(role) and not given.get(role):
            bad.append(problem('NOT ON RECORD', role, f'the {role} was read from a file nobody registered, so it has no version', role))
    for role, sources in MADE_FROM.items():
        for id in good.get(role, []):
            for source in [q for r in sources for q in good.get(r, [])]:
                if (files[id].get('made_from') or {}).get(source) != files[source]['version']:
                    bad.append(problem('NOT MADE FROM', role, f"{id} is not made from {source} version {files[source]['version']}", role))
    return {role: ids if role == 'story' else ids[0] for role, ids in good.items()}


def mentions(plan, world, kind):
    """a sentence of the plan or the world file that mentions something of this kind, or None"""
    if kind not in TELLS:
        return None
    word = re.compile(r'\b(' + '|'.join(TELLS[kind].split()) + r')(s|es|y|ing|ed)?\b', re.I)

    def look(x):
        for v in x.values() if isinstance(x, dict) else x if isinstance(x, (list, tuple)) else []:
            yield from [v] if isinstance(v, str) else look(v)
    return next((t for t in look([[plan.get(k) for k in TELLING], world]) if word.search(t)), None)


def check_names(E, plan, people):
    """what the shots and the contacts say must fit who is there and what is registered"""
    known = {i for i, _ in E.d} | {str(s.get('object')) for s in E.M.surfaces}
    for s in plan['shots']:
        for who in {w for k in ('focus', 'meet', 'actors') for w in listed(s.get(k)) if w in people} if E.M.n else ():
            if not people[who] & (E.when(s) or set()):
                E.bad.append(problem('BAD PRESENCE', who, f"shot {s.get('id')} shows them, and the movement calls them absent for all of it"))
    for c in E.M.contacts + rows_of(plan.get('contacts')):
        for side in (c.get('a'), c.get('b')):
            if isinstance(side, dict) and side.get('object') and str(side['object']) not in known:
                E.bad.append(problem('UNREGISTERED ENTITY', side['object'], f"contact {c.get('id')} touches it, and the project does not register it"))
            who = side.get('actor') if isinstance(side, dict) else None
            if who in people and E.M.n and (E.when(c) or set()) - people[who]:
                E.bad.append(problem('BAD PRESENCE', who, f"contact {c.get('id')} has them touching something while they are called absent"))


def add_story(E, plan, shots):
    for part, kind in (('beats', 'beat'), ('panels', 'panel'), ('dialogue', 'dialogue'), ('narration', 'narration')):
        for r in rows_of(plan.get(part)):
            E.add(r.get('id'), kind, E.when(r))
    for s in shots:
        for p in listed(s.get('panels')) + listed(s.get('panel')):
            E.add(p.get('id') if isinstance(p, dict) else str(p), 'panel', why=f"shot {s.get('id')} is made from it")


def add_told(E, stories, plan):
    """what the registered story says there is: its panels or sentences, and every action read out of them. Each is owed, and the plan must show each"""
    sources, readings, chapters = ([s for s in stories if isinstance(s, dict) and s.get('format') == f] for f in STORY_FORMATS)
    if not sources and not chapters:
        E.bad.append(problem('NO STORY', 'story', 'no story is on record (story-source-1 or series-chapter-manifest-1), so nobody but the plan says what has to be shown'))
        return
    told, left_out, numbers = {}, {}, set()
    def told_once(unit, kind):
        if not isinstance(unit, str) or not unit.strip():
            E.bad.append(problem('NO ID', 'story', 'a source unit has no stable id'))
            return
        if unit in told:
            E.bad.append(problem('DUPLICATE ID', unit, 'source inventory names the same unit more than once'))
        else:
            told[unit] = kind
    for s in chapters:
        for panel in rows_of(s.get('panels')):
            told_once(panel.get('short') or panel.get('id'), 'panel')
    for s in sources:
        units = rows_of(s.get('units'))
        if not units or s.get('sha256') != hashlib.sha256(json.dumps(s.get('units'), sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest():
            E.bad.append(problem('STORY NOT READ', 'story', 'the story has no units, or they are not the ones its own hash was made from'))
        numbers.add(s.get('sha256'))
        for u in units:
            told_once(u.get('id'), 'beat' if u.get('kind') == 'sentence' else 'panel')
        left_out.update({str(x.get('unit')): x.get('reason') for x in rows_of(s.get('excluded'))})
        told.update({u: 'panel' for u in left_out if u not in told})
    left_out.update({str(x.get('panel') or x.get('unit')): x.get('reason') for x in rows_of(plan.get('excluded'))})
    acts = rows_of(plan.get('actions'))
    panels = {i for i, k in E.d if k == 'panel'}
    cited = {i for i, k in E.d if k == 'beat'} | {str(u) for r in rows_of(plan.get('beats')) + acts for k in ('unit', 'units', 'panels') for u in listed(r.get(k))}
    for unit, kind in told.items():
        away = unit in left_out and specific(left_out[unit])
        if unit not in (panels if kind == 'panel' else cited) and not away:
            E.bad.append(problem('STORY NOT SHOWN', unit, f'this {kind} is in the story and the plan neither shows it nor says specifically why it is left out'))
        E.add(unit, kind, source='story', why='the story has it' + (f', and it is left out: {left_out[unit]}' if away else ''), assumed=away)
    for id in sorted(panels - set(told)):
        E.bad.append(problem('NOT IN THE STORY', id, 'the plan has a panel the story does not have'))
    if not any(r.get('source_sha256') in numbers and rows_of(r.get('events')) for r in readings):
        E.bad.append(problem('STORY NOT READ', 'story', 'no list of what happens (reading-1, made from this story) is on record, so actions the plan drops would not be missed'))
    by_event = {}
    for a in acts:
        event = a.get('event') or a.get('id')
        if not isinstance(event, str) or not event.strip():
            E.bad.append(problem('NO ID', 'action', 'an action has no stable event or action id'))
            continue
        if event in by_event:
            E.bad.append(problem('DUPLICATE ID', event, 'more than one plan action claims the same source event'))
        else:
            by_event[event] = a
    for r in readings:
        if r.get('source_sha256') not in numbers:
            E.bad.append(problem('STORY NOT READ', 'story', 'a reading on record was made from another version of the story'))
        unread = [x for x in rows_of(r.get('unresolved')) if x.get('kind') != 'ambiguous']
        silent = set(told) - set(left_out) - {str(v) for v in units_in({k: v for k, v in r.items() if k != 'account'})}
        if unread or silent:
            E.bad.append(problem('STORY NOT READ', 'story', f"{len(unread)} piece(s) of the story were not understood; nothing at all was read out of {', '.join(sorted(silent)[:6]) or 'none'}"))
        for ev in rows_of(r.get('events')):
            id, act = str(ev.get('id')), by_event.get(str(ev.get('id')))
            E.add(id, 'action', source='story', why=f"the story says so in {ev.get('unit')}: {ev.get('actor')} {ev.get('verb')}")
            if act is None:
                E.bad.append(problem('STORY NOT SHOWN', id, f"{ev.get('actor')} {ev.get('verb')} ({ev.get('unit')}) happens in the story, and no action of the plan answers it"))
            elif any(act.get(k) != ev.get(k) for k in ('actor', 'verb', 'target') if ev.get(k) is not None):
                E.bad.append(problem('STORY CHANGED', id, f"the story has {[ev.get(k) for k in ('actor', 'verb', 'target')]}, the plan has {[act.get(k) for k in ('actor', 'verb', 'target')]}"))
    for a in acts:
        E.add(str(a.get('event') or a.get('id')), 'action', source='plan')


def units_in(x):
    """every unit a reading refers to, wherever it does"""
    for k, v in x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ():
        if k == 'unit' and not isinstance(v, (dict, list)):
            yield v
        else:
            yield from units_in(v)


def add_people(E, plan, pack):
    """everybody the plan, the states, the world or the movement names. Returns {actor: samples they are there}"""
    M, cast = E.M, {}
    for r in rows_of(plan.get('cast')):
        who = r.get('id')
        if not isinstance(who, str) or not who.strip():
            E.bad.append(problem('NO ID', 'cast', 'a cast row has no stable character id'))
            continue
        if who in cast:
            E.bad.append(problem('DUPLICATE ID', who, 'the cast declares the same character twice'))
            continue
        cast[who] = dict(r, why='the cast lists them' + (f" ({r['role']})" if r.get('role') else ''))
    for who in plan.get('states') or {}:
        cast.setdefault(str(who), dict(why='the plan gives them a state'))
    for who in plan.get('source_cast') or {}:
        cast.setdefault(str(who), dict(why='the plan ties them to someone in the source'))
    for s in rows_of(plan.get('shots')):
        for who in [w for k in ('focus', 'extra', 'meet', 'actors', 'cast', 'background', 'offscreen') for w in listed(s.get(k)) if isinstance(w, str)]:
            cast.setdefault(who, dict(why=f"shot {s.get('id')} names them"))
    for r in rows_of((pack.get('world') or {}).get('entities')):
        if kind_of(r.get('kind')) == 'character':
            cast.setdefault(str(r.get('id')), dict(why='the world file has them'))
    for who in sorted(set(M.found) | set(M.present)):
        cast.setdefault(who, dict(why='they are in the movement data'))
    people = {}
    for who, facts in cast.items():
        on = M.present.get(who, M.every())
        if M.n and M.present and who not in M.present:
            E.bad.append(problem('BAD PRESENCE', who, f"{facts['why']}, and the movement does not say when they are there"))
        gone = on - M.found.get(who, set())
        if gone:
            E.bad.append(problem('NOT IN THE MOVEMENT', who, f"{facts['why']}, but the movement does not have them on samples {packed(gone)[:6]}"))
        if M.n and not on:
            E.bad.append(problem('NEVER THERE', who, f"{facts['why']}, and the movement calls them absent the whole time"))
        people[who] = on
        why = '; '.join([facts['why'], *M.reasons.get(who, [])])
        E.add(who, 'character', on, why=why)
        species = facts.get('species') or M.species.get(who) or 'human'
        if species != 'human' and not (facts.get('joints') and facts.get('parts')):
            E.bad.append(problem('UNKNOWN BODY', who, f'species {species!r}: a body that is not human lists its own joints and parts in the cast'))
        for kind, key in BODY_LISTS.items():
            for n in HUMAN[kind] if species == 'human' else facts.get(key) or []:
                E.add(f'{who}/{n}', kind, on, why=f'part of {who}', of=who)
        for kind in ('physical-state', 'narrative-state'):
            E.add(f'{who}/{kind}', kind, on, why=f'{who} exists, seen or not: what they do and suffer, and what they know and want, holds at every moment', of=who)
        E.add(f'{who}/costume', 'costume', on, why=f'{who} wears something, or it is said why not', of=who, assumed=not facts.get('costume'))
        for key, kind in (('costume', 'costume'), ('accessories', 'accessory'), ('props', 'prop'), ('weapons', 'weapon'), ('materials', 'material'), ('attachments', 'attachment')):
            for item in listed(facts.get(key)):
                row = item if isinstance(item, dict) else dict(id=str(item))
                E.add(f"{who}/{row.get('id')}", kind, E.when(row, on), why=f'{who} has it', of=who)
    return people


def add_things(E, plan, pack):
    for r in rows_of(plan.get('entities')):
        E.add(r.get('id'), r.get('kind'), E.when(r))
    for r in E.M.surfaces:
        E.add(r.get('id'), 'terrain', source='movement')
        if r.get('material'):
            E.add(f"{r.get('id')}/{r['material']}", 'material', source='movement')
    # Native physical static is a transform classification, not a source
    # narrative entity kind. A fixed/at-rest clock is still its same prop.
    native_props={r['id'] for r in rows_of(plan.get('entities')) if r.get('kind')=='prop'} if plan.get('format')=='plan-2' and (pack.get('movement') or {}).get('format')=='motion-3' else set()
    native_things=set((pack.get('movement') or {}).get('things',{})) if native_props else set()
    for r in E.M.objects:
        E.add(r.get('id'), 'prop' if r.get('id') in native_props & native_things else 'environment' if r.get('static') else 'prop', source='movement')
    world = pack.get('world') or {}
    for part, default in (('places', 'environment'), ('entities', None), ('lights', 'light')):
        for r in rows_of(world.get(part)):
            name, kind = str(r.get('id') or r.get('name') or ''), kind_of(r.get('kind') or default)
            if kind != 'character':
                E.add(name, kind, E.when(r), source='world')
            if r.get('material'):
                E.add(f"{name}/{r['material']}", 'material', source='world')
            if r.get('held_by'):
                E.add(f"{name}|{r['held_by']}", 'attachment', source='world')
    for name, value in (world.get('weather') or {}).items():
        if value:
            E.add(f'weather/{name}', 'weather', source='world')
    if world.get('places') and world.get('lights'):
        E.add('scene/shadows', 'shadow', source='world', why='there are lights and places, so there are shadows')
    for r in rows_of(pack.get('assets')):
        E.add(r.get('id'), 'asset', source='assets')
        if r.get('kind') and r['kind'] != 'asset':
            E.add(r.get('id'), r['kind'], E.when(r), source='assets')


def side_of(x):
    """(actor or None, name) of one side of a contact: {actor, part}, {object, surface}, {surface} or a word"""
    if isinstance(x, dict):
        owner, part = x.get('actor') or x.get('object'), x.get('part') or x.get('surface')
        return x.get('actor'), f'{owner}/{part}' if owner and part else owner or part
    return None, str(x) if x else None


def add_relations(E, plan, pack, people):
    M = E.M
    for c in M.contacts + rows_of(plan.get('contacts')):
        a, one = side_of(c.get('a') or dict(actor=c.get('actor'), part=c.get('part')))
        b, other = side_of(c.get('b') or c.get('target'))
        if not one or not other:
            E.bad.append(problem('BAD CONTACT', c.get('id'), 'a contact names both sides'))
            continue
        E.add(f'{one}|{other}', 'contact', E.when(c), why=f"contact {c.get('id')}")
        for who in (a, b):
            if who and who not in people:
                E.bad.append(problem('UNREGISTERED ENTITY', who, f"contact {c.get('id')} names somebody the project does not have"))
    for s in rows_of(plan.get('shots')):
        pairs = [w for w in listed(s.get('meet')) if isinstance(w, str) and w in people]
        for a, b in zip(pairs[::2], pairs[1::2]):
            E.add(f'{a}|{b}', 'contact', E.when(s), why=f"shot {s.get('id')} has them meet")
        for r in listed(s.get('forces')):
            if isinstance(r, dict):
                E.add(r.get('id') or r.get('name'), 'force', E.when(r, E.when(s)), why=f"shot {s.get('id')} has it")
    names = sorted(people)
    for n, a in enumerate(names):
        E.add(f'{a}|support', 'support', people[a], why='a body is held up by something at every moment, or it falls')
        for b in names[n + 1:]:
            if people[a] & people[b] or not M.n:
                E.add(f'{a}|{b}', 'collision', people[a] & people[b], why='both are in the scene at the same time')
    world = pack.get('world') or {}
    for part, source in ((plan.get('forces'), 'plan'), (world.get('forces'), 'world')):
        for r in rows_of(part):
            E.add(r.get('id') or r.get('name'), 'wind' if r.get('kind') == 'wind' else 'force', E.when(r), source=source)
    happenings = rows_of(plan.get('events')) + rows_of(world.get('events'))
    for n, ev in enumerate(happenings + M.events):
        name = str(ev.get('id') or ev.get('cause') or f"{ev.get('kind', 'event')}-{n + 1}")
        when = E.when(ev, M.every())
        for who in names if n < len(happenings) else [str(ev.get('actor'))]:
            if who not in people:
                E.bad.append(problem('UNREGISTERED ENTITY', who, f'event {name} names somebody the project does not have'))
            elif when & people[who] or not M.n:
                E.add(f'{who}|{name}', 'reaction', when & people[who], why=f'{who} is there when it happens, so they answer it or it is said why not', assumed=n < len(happenings))
    for r in rows_of(plan.get('relations')):
        E.add(r.get('id') or f"{r.get('a')}|{r.get('b')}", r.get('kind'), E.when(r))


def add_camera(E, shots):
    M, bad, before = E.M, E.bad, None
    if not shots:
        bad.append(problem('NO SHOTS', 'plan', 'the plan has no shots'))
    covered = set()
    for n, s in enumerate(shots):
        if is_index(s.get('start_i')) and s.get('i') is None and M.n:         # a shot that says where it starts lasts until the next one does
            after = shots[n + 1].get('start_i') if n + 1 < len(shots) else M.n
            s['i'] = [s['start_i'], after - 1] if is_index(after) and after > s['start_i'] else 'no end'
        id, on = str(s.get('id')), E.when(s)
        if on is None:
            bad.append(problem('BAD TIME', id, 'a shot needs a time'))
            on = M.every()
        covered |= on
        E.add(id, 'shot', on)
        for kind in CAMERA_KINDS:
            E.add(f'{id}/{kind}', kind, on, why=f'shot {id} has a camera')
        if before:
            E.add(f'{before[0]}|{id}', 'cut', on, why='two shots meet here')
            if M.n and on & before[1] - {M.n - 1}:
                bad.append(problem('OVERLAPPING SHOTS', f'{before[0]}|{id}', f'both are on screen on samples {packed(on & before[1])[:3]}'))
        before = (id, on)
    if shots and M.every() - covered - {M.n - 1}:
        bad.append(problem('UNPLANNED TIME', 'film', f'no shot covers samples {packed(M.every() - covered)[:6]}'))


def add_edit(E, plan, pack):
    """poses, drawings, layers, sound, export. Returns {film frame: the sample it shows}"""
    M, bad = E.M, E.bad
    for r in rows_of(plan.get('poses')):
        E.add(r.get('id'), r.get('kind'), E.when(r))
    for r in rows_of(plan.get('transitions')):
        E.add(r.get('id'), 'transition', E.when(r))
    for part, kind in (('exposures', 'exposure'), ('layers', 'layer'), ('sound', 'sound-cue')):
        for r in rows_of(pack.get(part)):
            E.add(r.get('id'), kind, E.when(r), source=part)
    out = pack.get('export') or {}
    if not out:
        return {}
    fps, count = rate_of(out.get('fps')), out.get('frames')
    if fps is None or not is_index(count) or count < 1:
        bad.append(problem('BAD EXPORT', 'export', 'an export states its frames and a whole number of frames a second'))
        return {}
    E.add(str(out.get('id') or 'export'), 'export', source='export')
    E.add('film/frames', 'frame', source='export', why='every frame of the film is owed')
    if not M.n:
        return {n: None for n in range(count)}
    step = M.rate / fps                                     # samples from one frame to the next
    if step.denominator != 1:
        bad.append(problem('NOT A NATIVE SAMPLE', 'export', f'a frame at {fps} a second does not fall on a sample at {M.rate} a second, so this file cannot be exported'))
    last = M.n - 1 if (pack.get('movement') or {}).get('format') == 'motion-3' else M.n     # motion-3 has a sample at the very end; the older bake stops one short of it
    want = Fraction(last) / step
    if count != want:
        bad.append(problem('FRAMES DO NOT FIT', 'export', f'{count} frames at {fps} a second; the movement is {float(want):g} frames long'))
    return {n: min(math.floor(n * step), M.n - 1) for n in range(count)}


# ---- obligations

def judges_pictures(rule):
    return bool({str(x).lower() for x in listed(rule.get('inputs'))} & PICTURE)


def role_of(kind, rule, unit):
    """which file of the film this has to be answered on: from what the rule reads and what it is about"""
    if kind == 'asset':
        return 'asset'
    words = {str(x).lower() for x in listed((rule or {}).get('inputs'))}
    told = kind in REG.KINDS['story'] or kind in ('shot', 'transition')
    role = next((r for r, names in JUDGES if words & names), 'plan' if told else 'soundtrack' if kind == 'sound-cue' else 'movement')
    if kind in ALWAYS and role not in ALWAYS[kind]:
        role = ALWAYS[kind][0]
    if unit == 'frame' and role not in ('pictures', 'film'):
        role = 'pictures'
    return 'movement' if unit == 'sample' and role == 'plan' else role      # a plan has no samples


def owed(entity, registry, frames, artifacts, files):
    """one obligation for every rule that applies to this kind of thing; one with no rule when none does"""
    out, nothing = [], entity['id'].startswith('none:')
    for rule in [None] if nothing else registry.for_kind(entity['kind']) or [None]:
        optical=files.get(artifacts.get('pictures'),{}).get('kind')=='production-optical-part-observation'
        picture = entity['kind'] == 'frame' or bool(rule and (judges_pictures(rule) or (optical and (rule['id'].startswith('RND-') or rule['id']=='BND-06'))))
        name = rule['id'] if rule else None
        gaps = list(registry.gaps.get(name, [])) if rule else ['NOT MENTIONED: ' + entity['why']] if nothing else [f"NO CHECKER: no rule in the registry applies to {entity['kind']}"]
        if entity['kind'] in ONCE:
            unit, units = 'item', {entity['id']}
        elif picture:
            unit = 'frame'
            units = {n for n, i in frames.items() if i is None or i in entity['on']}
        else:
            unit, units = 'sample', set(entity['on'])
        if not units:
            gaps.append(f"NO TIME: it has no {unit} to be judged on")
        role = role_of(entity['kind'], rule, unit)
        file = (entity['id'] if entity['id'] in files else None) if role == 'asset' else artifacts.get(role)
        if not file and not nothing:
            gaps.append(f"NO FILE: {'it is not a file' if role == 'asset' else 'no ' + role + ' is'} on record for it to be judged on")
        out.append(dict(id=f"{name or 'NO-RULE'} @ {entity['kind']}:{entity['id']}", rule=name, entity=entity['id'], kind=entity['kind'], unit=unit, units=units, required=len(units),
                        applies='nothing can judge this yet' if rule is None else f"{name} applies to every {entity['kind']}",
                        reason=entity['why'], picture=picture, gaps=gaps, role=role, artifact=file, stamp=registry.stamp(name)))
    return out


# ---- what the pictures say can be seen

UNKNOWN = ('not recorded', frozenset())
STATES = ('visible', 'partial', 'occluded', 'out')


def is_file(said, file):
    """whether what a record says it was made with is this file as it is now: a SHA-256, or {sha256, and any of version, fingerprint}"""
    said = said if isinstance(said, dict) else dict(sha256=said)
    return bool(said.get('sha256')) and all(str(said[k]) == str(file[k]) for k in ('sha256', 'version', 'fingerprint') if said.get(k) is not None)


def part_name(q):
    """actor/Lindex3 from a part with a side and a name, however the side is written"""
    name, side = str(q.get('name')), str(q.get('side') or '')
    return f"{q.get('actor')}/{'' if side in SIDES and re.match(side + '[a-z]', name) else side}{name}"


def read_visibility(records, artifacts, files, E, bad):
    """{(name, film frame): (state, occluders)} from the `expected` side of parts-2: worked out from plan and camera, not typed in as an excuse.
    A record counts only if it is held in the pictures on record, and was made with this movement, plan and camera and no others.
    Anything said twice of one part on one frame is not known"""
    seen, twice = {}, set()
    held = artifacts.get('pictures')
    for r in rows_of(records):
        frame, bound = r.get('frame'), r.get('bound_to')
        expected = r.get('expected')
        fmt='optical-parts-1' if held and files.get(held,{}).get('kind')=='production-optical-part-observation' else 'parts-2'
        if r.get('format') != fmt or not is_index(frame) or not isinstance(bound, dict) or not isinstance(expected, dict) or expected.get('source') != 'plan+projection':
            bad.append(problem('BAD PICTURE RECORD', frame, 'it is not a parts-2 record with a frame, what it is bound to, and expected parts from plan+projection'))
            continue
        if not held or r.get('held_in') != held:
            bad.append(problem('BAD PICTURE RECORD', frame, f"it comes from {r.get('held_in')!r}, not from the pictures on record ({held})"))
            continue
        plan_word='story_plan' if fmt=='optical-parts-1' else 'plan'
        wrong = [role for role, word in (('movement', 'motion'), ('camera', 'camera'), ('plan', plan_word)) if role not in artifacts or not is_file(bound.get(word), files[artifacts[role]])
                 or (files[held].get('made_from') or {}).get(artifacts[role]) != files[artifacts[role]]['version']]
        if wrong:
            bad.append(problem('STALE PICTURE RECORD', frame, f"it was not worked out from the {' and '.join(wrong)} on record as they are now"))
            continue
        observed = r.get('observed') if isinstance(r.get('observed'), dict) else {}
        spotted = {str(q.get('id')) for q in rows_of(observed.get('parts')) if q.get('visible')}       # what an observer did see is not hidden and not outside, whatever was expected
        whole = {}
        for q in rows_of(expected.get('parts')):
            row = ('visible', set()) if str(q.get('id')) in spotted else (q.get('state'), set(listed(q.get('occluded_by')))) if q.get('state') in STATES else UNKNOWN
            for name in {str(q.get('id')), part_name(q)}:
                twice |= {(name, frame)} & set(seen)
                seen[name, frame] = row
            whole.setdefault(str(q.get('actor')), {})[part_name(q)] = row
        for who, rows in whole.items():                 # a whole person is out, or hidden, only when every part of them is said to be
            twice |= {(who, frame)} & set(seen)
            states = {a for a, _ in rows.values()}
            every = {i for (i, k), e in E.d.items() if k == 'body-part' and e.get('of') == who}
            seen[who, frame] = UNKNOWN if not every or every - set(rows) else (states.pop() if len(states) == 1 else 'partial', set.intersection(*[set(b) for _, b in rows.values()]))
    for key in twice:
        seen[key] = UNKNOWN
    if twice:
        names, on = {n for n, _ in twice}, {f for _, f in twice}
        bad.append(problem('DUPLICATE PICTURE RECORD', min(names), f"{len(names)} part(s) are described more than once on frames {packed(on, 'frame')[:6]}: which description is true is not known"))
    return seen


# ---- signatures

SCOPE = ('rule', 'entity', 'unit', 'units')             # what a decision is limited to, spelled out in what is signed
SIGNED = (*SCOPE, 'key', 'verdict', 'shot', 'frames', 'expected', 'observed', 'evidence',                        # everything in a review that is acted on or read
          'id', 'type', 'reason', 'occluded_by', 'artifact', 'version', 'fingerprint', 'sha256', 'bound_to', 'rule_version', 'checker_version', 'checker_digest')      # and in an excuse. Fields the runner adds later are not part of it


def signed_facts(record, action, project, stamp):
    """what a person signs: every field of SIGNED (as a digest) and, in clear, the file, version, rule, entity and units it is limited to"""
    body = {k: record[k] for k in SIGNED if k in record}
    e = record.get('evidence') if isinstance(record.get('evidence'), dict) else record
    return SG.facts('coverage-' + action, project=project or '', rule_version=record.get('rule_version') or '', checker_version=record.get('checker_version') or e.get('checker_version') or '', artifact=e.get('artifact'), version=e.get('version'), fingerprint=e.get('fingerprint'), sha256=e.get('sha256'), evidence=SG.digest(body),
                    **{k: record.get(k) for k in SCOPE}, signer=stamp.get('by'), key_id=stamp.get('key_id'), event=stamp.get('event'), time=stamp.get('time'))


def sign(record, action, project, signer):
    """the record with a person's signature. action: 'review' for a finding, 'excuse' for a waiver. signer: signer.Signer"""
    stamp = dict(by=signer.principal, key_id=signer.id, event=uuid.uuid4().hex, time=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
    return dict(record, signed=dict(stamp, sig=signer.sign(SG.canon(signed_facts(record, action, project, stamp)))))


def signed_ok(record, action, project, trust, ledger=None):
    """'' if an enrolled reviewer (or the owner) signed exactly this record, else why it does not count"""
    stamp = record.get('signed')
    if not isinstance(stamp, dict) or not stamp.get('sig'):
        return 'it is not signed: a typed name is not a decision'
    why = SG.counts(signed_facts(record, action, project, stamp), stamp['sig'], trust or SG.TRUST, 'reviewer', ledger)
    return f'its signature does not count: {why}' if why else ''


# ---- waivers

def rests_upon(plan, hits):
    """what an excuse for these obligations is decided on: the plan, movement and camera as they are now, the pictures too when it is about pictures,
    and the rule with its checker. When any of it changes, the decision is gone"""
    roles = ['plan', 'movement', 'camera'] + ['pictures'] * any(o['picture'] for o in hits)
    held = {r: plan['artifacts'][r] for r in roles if r in plan['artifacts']}
    return dict(hits[0]['stamp'], bound_to={r: dict(id=i, **{k: plan['files'][i][k] for k in ('version', 'fingerprint', 'sha256')}) for r, i in held.items()})


def filled(w, plan):
    """a waiver with everything it must be bound to filled in from the project as it is now, ready for a person to read and sign"""
    hits = [o for o in plan['obligations'] if o['entity'] == w.get('entity') and (o['rule'] or 'NO-RULE') == w.get('rule')]
    now = plan['files'].get(w.get('artifact')) or {}
    return dict({k: now.get(k) for k in ('version', 'fingerprint', 'sha256')}, **(rests_upon(plan, hits) if hits else {})) | w


def judge_waiver(w, plan, trust=None, ledger=None):
    """OBL-03. {id, type, entity, rule, unit, units, reason, artifact, version, fingerprint, sha256, bound_to, rule_version, checker_version, checker_digest, signed}: (obligations it excuses, units, '') or ([], set(), why it is refused).
    It names one entity, one rule, and exact units of one version of one file. It never excuses a failure.
    That something is hidden or out of the picture is read from the parts-2 records of those very frames, never from the waiver"""
    no = lambda why: ([], set(), why)
    if not isinstance(w, dict):
        return no('a waiver is a record, not a word')
    kind, entity, rule = w.get('type'), w.get('entity'), w.get('rule')
    if not isinstance(kind, str) or kind not in WAIVERS:
        return no(f"type is one of {', '.join(WAIVERS)}, not {kind!r}")
    for label, value in (('entity', entity), ('rule', rule)):
        if not isinstance(value, str) or not value.strip():
            return no(f'it names no single {label}')
        if WILD.search(value.strip()):
            return no(f'{label} {value!r} is a blanket: name one')
    known = {e['id'] for e in plan['entities']}
    if entity not in known:
        return no(f'{entity!r} is not an entity of this project')
    units, twice, why = read_units(w.get('units'), w.get('unit'))
    if why:
        return no('it gives no exact range: ' + why)
    if not specific(w.get('reason')):
        return no('the reason does not say anything specific (four different words or more)')
    now = plan['files'].get(w.get('artifact')) if isinstance(w.get('artifact'), str) else None
    if not now or any(w.get(k) != now[k] for k in ('version', 'fingerprint', 'sha256')):
        return no('it was not decided on a file of this project as it is now (artifact, version, fingerprint, sha256)')
    hits = [o for o in plan['obligations'] if o['entity'] == entity and (o['rule'] or 'NO-RULE') == rule]
    if not hits:
        return no(f'{rule} is not owed on {entity}')
    need, said = rests_upon(plan, hits), w.get('bound_to') if isinstance(w.get('bound_to'), dict) else {}
    moved = [r for r in sorted(set(need['bound_to']) | set(said)) if said.get(r) != need['bound_to'].get(r)]
    if moved:
        return no(f"it was not decided on the {' and '.join(moved)} of this project as it is now (bound_to)")
    if any(w.get(k) != need[k] for k in ('rule_version', 'checker_version', 'checker_digest')):
        return no(f'{rule} or its checker is not the one it was decided under')
    if kind == 'not-applicable':                        # a claim about the project, so the project is asked
        about = [e for e in plan['entities'] if e['id'] == entity and e['kind'] in {o['kind'] for o in hits}]
        there = next((e for e in about if not entity.startswith('none:') and not e.get('assumed')), None)
        if there:
            return no(f"it is not true: the project has {entity} ({there['why']}), so {rule} applies to it")
        said = next((e['said'] for e in about if e.get('said')), None)
        if said:
            return no(f"it is not true: the plan says {said[:80]!r}. Register what that mentions")
    kinds, picture_only = WAIVERS[kind]
    wrong = next((o for o in hits if o['kind'] not in kinds or (picture_only and not o['picture'])), None)
    if wrong:
        return no(f"{kind} cannot excuse {rule} on a {wrong['kind']}" + (': what the camera does not see still moves, so only rules that judge pictures can be excused' if picture_only else ''))
    if any(o['rule'] is None for o in hits) and not entity.startswith('none:'):
        return no('there is no checker for it. That is work to do, not something to excuse')
    if any(o['unit'] != w.get('unit') for o in hits):
        return no(f"it counts {w.get('unit')!r}, {rule} is owed on {entity} by the {hits[0]['unit']}")
    if kind == 'occlusion' and (w.get('occluded_by') == entity or w.get('occluded_by') not in known):
        return no('an occlusion names what is in front (occluded_by), and it must be something else in this project')
    if kind in ('occlusion', 'off-camera'):
        if not {'plan', 'movement', 'camera', 'pictures'} <= set(need['bound_to']):
            return no('whether something can be seen is not known: the plan, movement, camera and pictures are not all on record')
        need = 'occluded' if kind == 'occlusion' else 'out'
        states = {u: plan['seen'].get((entity, u), UNKNOWN) for u in units}
        shown = {u for u, (state, front) in states.items() if state != need or (need == 'occluded' and w['occluded_by'] not in front)}
        if shown:
            return no(f"the picture records do not say it is {need}{' behind ' + str(w['occluded_by']) if need == 'occluded' else ''} on frames {packed(shown, 'frame')[:3]}")
    outside = units - set.union(*[o['units'] for o in hits])
    if outside:
        return no(f'its range runs outside what is owed ({packed(outside, w.get('unit'))[:3]})')
    why = signed_ok(w, 'excuse', plan['name'], trust, ledger)
    return no(why) if why else (hits, units, '')


def apply_waivers(plan, trust=None, ledger=None):
    """({obligation id: excused units}, accepted, refused)"""
    excused, accepted, refused = {}, [], []
    for n, w in enumerate(plan['waivers']):
        name = (w.get('id') if isinstance(w, dict) else None) or f'waiver {n + 1}'
        hits, units, why = judge_waiver(w, plan, trust, ledger)
        if why:
            refused.append(problem('WAIVER REFUSED', name, why))
            continue
        accepted.append(dict(w, id=name))
        for o in hits:
            excused.setdefault(o['id'], set()).update(units & o['units'])
    # nobody may be excused from everything they owe, one rule at a time
    for e in [e['id'] for e in plan['entities'] if e['kind'] == 'character' and not e['id'].startswith('none:')]:
        mine = [o for o in plan['obligations'] if o['entity'] == e and o['kind'] == 'character' and o['units']]
        if mine and all(o['units'] <= excused.get(o['id'], set()) for o in mine):
            refused.append(problem('WAIVER REFUSED', e, 'its waivers together excuse it from every check: that is a blanket waiver in pieces'))
            for o in mine:
                excused.pop(o['id'], None)
    return excused, accepted, refused


# ---- findings against obligations

def swapped(entity):
    """a|b and b|a are the same pair"""
    a, bar, b = str(entity).partition('|')
    return f'{b}|{a}' if bar else str(entity)


def same_module(said, registered):
    """a checker may name itself by path or by module, with or without the function"""
    tidy = lambda x: re.sub(r'\.py$', '', str(x or '').partition(':')[0]).replace('/', '.').strip('.')
    a, b = tidy(said), tidy(registered)
    return bool(a) and (a == b or b.endswith('.' + a))


def read_key(f):
    """({artifact, version, fingerprint, sha256, rule_version, checker_version}, '') from a key that agrees with its finding, or ({}, why not)"""
    key, e = f.get('key'), f['evidence']
    if not isinstance(key, str) or not key:
        return {}, 'it has no key'
    parts = [p.strip() for p in key.split('|')]
    head = [p.strip() for p in f"{f.get('rule')}|{f.get('entity')}".split('|')]
    if len(parts) != len(head) + 7 or parts[:len(head)] != head or not all(parts):
        return {}, f'its key {key[:80]!r} is not rule | entity | unit id | artifact | version | fingerprint | sha256 | rule version | checker version of what it says'
    k = dict(zip(('artifact', 'version', 'fingerprint', 'sha256', 'rule_version', 'checker_version'), parts[-6:]))
    wrong = next((n for n in ('artifact', 'version', 'fingerprint', 'sha256', 'checker_version') if (e.get(n) is not None or n in ('artifact', 'sha256')) and str(e.get(n)) != k[n]), None)
    return (k, '') if not wrong else ({}, f'its key and its evidence give another {wrong}')


def not_current(f, o, rule, files):
    """'' if the finding was made on the file as it is now, by the registered checker as it is now"""
    e, k = f['evidence'], f['is']
    a = e.get('artifact')
    if not isinstance(a, str) or not a or not e.get('sha256'):
        return 'it does not say which file, and which version of it, was judged'
    if a not in files:
        return f'{a} is not a file of this project'
    changed = [n for n in ('sha256', 'version', 'fingerprint') if k and k[n] != str(files[a][n])]
    if changed:
        return f"STALE: {a} has changed since it was judged ({', '.join(changed)})"
    if o['artifact'] and a != o['artifact']:
        return f"it was judged on {a}, not on {o['artifact']}"
    if not rule.get('version'):
        return 'the checker states no version, so this cannot be shown to be current'
    if k and k['rule_version'] != rule['version']:
        return f"STALE: judged under rule version {k['rule_version']!r}, it is now {rule['version']!r}"
    if e.get('kind') == 'reviewed':                     # a person answers here, not the checker
        return ''
    if not same_module(e.get('checker'), rule.get('checker')):
        return f"it comes from {e.get('checker')!r}, and {rule['id']} is answered by {rule.get('checker')}"
    if e.get('checker_version') != rule['version']:
        return f"STALE: made by checker version {e.get('checker_version')!r}, it is now {rule['version']!r}"
    if e.get('checker_digest') is not None and e.get('checker_digest') != o['stamp'].get('checker_digest'):
        return 'STALE: checker code/dependency digest differs from the registered checker'
    # Upgraded runner evidence names the exact code closure actually invoked.
    # Stand-in fixture evidence may be supplied directly, not as a routed run.
    if e.get('checker_sha256') is not None or (f.get('gate') and 'not_run' in f and not f.get('legacy') and (R / 'studio/observer.py').is_file()):
        try:
            import observer
            current = observer.code_of(R / REG.checker_file(rule))
        except (ImportError, OSError, ValueError, AttributeError, TypeError):
            return 'checker code/dependency digest cannot be independently recovered'
        if not e.get('checker_sha256') or e['checker_sha256'] != current:
            return 'STALE: runner checker code/dependency digest missing or different'
    return ''


def reconcile(plan, findings, registry=None, trust=None, ledger=None, *, native_sound=None, native_motion=None, native_semantic=None, native_final=None, native_chapter=None):
    """OBL-02: hold findings to the obligations of generate(). Every obligation comes back with a state, its units and the reasons"""
    registry = registry or REG.Registry()
    answers,consumed,cue_ids=native_sound or ({},{},set());motion_answers,motion_consumed=native_motion or ({},{});used_consumed=set()
    semantic_answers,semantic_consumed=native_semantic or ({},{})
    final_answers,final_consumed=native_final or ({},{})
    chapter_answers,chapter_consumed=native_chapter or ({},{})
    consumed={**(consumed if isinstance(consumed,dict) else {}),**motion_consumed,**semantic_consumed,**final_consumed,**chapter_consumed}
    final_gates={key:a['gate'] for a in final_answers.values() for key in a['original_keys']}
    chapter_gates={key:a['gate'] for a in chapter_answers.values() for key in a['original_keys']}
    excused, accepted, refused = apply_waivers(plan, trust, ledger)
    problems = [problem('REGISTRY FAULT', f['entity'], f"{f['code']}: {f['observed']}") for f in registry.faults] + list(plan['problems']) + refused
    ids = {e['id'] for e in plan['entities']}
    owes = {}
    for o in plan['obligations']:
        owes.setdefault((o['rule'], o['entity']), []).append(o)
    ambiguous = {k for k, os in owes.items() if len(os) != 1 and k[0] is not None}
    for rule, entity in sorted(ambiguous):
        problems.append(problem('AMBIGUOUS OBLIGATION', entity, f'{rule} would judge more than one entity kind under the same identity'))
    def match(rule, who):
        exact = (rule, who)
        if exact in owes and exact not in ambiguous:
            return exact
        # Collision is a symmetric set of two actors. Contact, support,
        # reaction, attachment and cuts are directed/owned, not interchangeable.
        reverse = (rule, swapped(who))
        if reverse in owes and reverse not in ambiguous and owes[reverse][0]['kind'] == 'collision':
            return reverse
    given, faults, waiting, keys = {}, [], 0, {}
    for f in listed(findings):
        if not isinstance(f, dict) or str(f.get('verdict')) not in (*VERDICTS, 'NOT APPLICABLE') or not isinstance(f.get('rule'), str) or not isinstance(f.get('entity') or '', str):
            problems.append(problem('UNREADABLE FINDING', str(f)[:60], 'it is not a record with one rule, one entity, and a verdict of PASS, FAIL or NEEDS REVIEW'))
            continue
        original=consumed.get(f['key']) if isinstance(consumed,dict) and isinstance(f.get('key'),str) else None
        if original is not None and f.get('gate')==(chapter_gates[f['key']] if f['key'] in chapter_gates else final_gates[f['key']] if f['key'] in final_gates else 'actor-art' if f['rule'].startswith('ACT-ART') else {'SEM-SEQ':'sequence','SEM-SHOT':'shot'}.get(f['rule']) if f['rule'] in ('SEM-SEQ','SEM-SHOT') else {'SML':'listening','TMP':'temporal','SUP':'support','GRP':'grasp','ACT':'actors','WREC':'actors'}.get(f['rule'].split('-')[0],'soundtrack')) and not f.get('not_run') and f['verdict']!='FAIL' and (f['key'] not in chapter_gates or f['verdict']=='PASS') and {k:v for k,v in f.items() if k not in ('gate','not_run')}==original and f['key'] not in used_consumed:
            used_consumed.add(f['key']);continue
        said, who, label = f['verdict'], f.get('entity'), f"{f.get('rule')} on {f.get('entity')}"
        rule = registry.qualify(f.get('rule'), f.get('gate'))
        if rule is None:
            problems.append(problem('UNKNOWN RULE', label, 'it is not in the registry, or two rules share that name and the gate is not given'))
        elif not who:                                   # findings from before the contract do not say whom they judged: a fault still counts, a pass proves nothing
            label = f"{rule} {f.get('shot') or ''}: {str(f.get('observed'))[:120]}"
        elif who not in ids and swapped(who) not in ids:
            problems.append(problem('UNREGISTERED ENTITY', who, f'{rule} judged something the project does not have'))
        elif match(rule, who):
            f = dict(f, evidence=f['evidence'] if isinstance(f.get('evidence'), dict) else {})
            f['is'], wrong = read_key(f)
            if not wrong and f.get('key') and str(f['key']) in keys:
                problems.append(problem('DUPLICATE KEY', f['key'][:80], 'the same finding is given twice, so what it covers cannot be trusted'))
                wrong = 'its key is used twice'
                keys[str(f['key'])]['wrong'] = wrong
            if not wrong and f['evidence'].get('kind') == 'reviewed':
                wrong = signed_ok(f, 'review', plan['name'], trust, ledger)
            elif not wrong:
                wrong = str(f.get('not_run') or '')         # findings_from_run: the gate did not run in this process, so this is only what a record says
            f['wrong'] = wrong
            keys.setdefault(str(f.get('key')), f)
            given.setdefault(match(rule, who), []).append(f)
            continue
        elif who and rule and said in ('PASS', 'NOT APPLICABLE'):
            # Studio-record rules and report-only diagnostics do not claim an
            # entity obligation; other named evidence must belong to this project.
            registered = registry.by_id[rule]
            if REG.STUDIO not in REG.kinds_of(registered) and registered.get('severity') != 'report' and not f.get('legacy'):
                problems.append(problem('UNRELATED FINDING', label, 'the named rule does not owe a judgement on this entity/direction'))
        faults += [label] if said == 'FAIL' else []
        waiting += said == 'NEEDS REVIEW'
    if faults:
        problems.append(problem('FAULT WITH NO OBLIGATION', faults[0], f'{len(faults)} failing finding(s) that name no obligation of this project; they still fail it'))
    if waiting:
        problems.append(problem('OPEN FINDING', 'findings', f'{waiting} finding(s) are waiting for a person and name no obligation'))
    rows=[]
    for o in plan['obligations']:
        key=(o['rule'],o['entity']);ordinary=given.get(key,[])
        if o.get('native_chapter_scope'):
            a=chapter_answers.get(key)
            if a and not ordinary and set(a['original_keys'])<=used_consumed:
                met=not o['gaps'] and bool(o['units'])
                rows.append(dict(o,state=MET if met else REVIEW,judged=len(o['units']) if met else 0,reviewed=0,excused=0,missing=[] if met else packed(o['units']),extra=[],duplicate=[],why=list(o['gaps']) or [a['why']],original_keys=a['original_keys']));continue
            rows.append(dict(o,state=FAILED if any(f['verdict']=='FAIL' for f in ordinary) else REVIEW if ordinary else MISSING,judged=0,reviewed=0,excused=0,missing=packed(o['units']),extra=[],duplicate=[],why=list(o['gaps']) or ['exact current independently replayed source coverage absent']));continue
        if o.get('native_final_scope'):
            a=final_answers.get(key)
            if a and not ordinary and set(a['original_keys'])<=used_consumed:
                met=not o['gaps'] and bool(o['units'])
                rows.append(dict(o,state=MET if met else REVIEW,judged=len(o['units']) if met else 0,reviewed=0,excused=0,missing=[] if met else packed(o['units']),extra=[],duplicate=[],why=list(o['gaps']) or ['exact current measured native delivery scope'],original_keys=a['original_keys']));continue
            rows.append(dict(o,state=FAILED if any(f['verdict']=='FAIL' for f in ordinary) else REVIEW if ordinary else MISSING,judged=0,reviewed=0,excused=0,missing=packed(o['units']),extra=[],duplicate=[],why=list(o['gaps']) or ['exact current native technical scope absent']));continue
        if o.get('native_semantic_scope'):
            a=semantic_answers.get(key)
            if a and not ordinary and set(a['original_keys'])<=used_consumed:
                met=a['reviewed'] and a['state']==MET and not o['gaps']
                rows.append(dict(o,state=MET if met else REVIEW,judged=int(met),reviewed=int(met),excused=0,missing=[] if met else packed(o['units']),extra=[],duplicate=[],why=list(o['gaps']) or [a['why']],original_keys=a['original_keys']));continue
            rows.append(dict(o,state=FAILED if any(f['verdict']=='FAIL' for f in ordinary) else REVIEW if ordinary else MISSING,judged=0,reviewed=0,excused=0,missing=packed(o['units']),extra=[],duplicate=[],why=list(o['gaps']) or ['exact current independently signed final semantic scope absent']));continue
        if o.get('native_actor_scope'):
            a=motion_answers.get(key)
            if a and not ordinary and set(a['original_keys'])<=used_consumed:
                rows.append(dict(o,state=REVIEW if o['gaps'] else MET,judged=len(o['units']),reviewed=len(o['units']) if a.get('reviewed') else 0,excused=0,missing=[],extra=[],duplicate=[],why=list(o['gaps']) or ['exact independently signed pre-art actor scope'] if a.get('reviewed') else list(o['gaps']) or ['exact independent native half-open actor-state measurement'],original_keys=a['original_keys']));continue
            # Do not reinterpret half-open ACT ranges as inclusive legacy
            # sample intervals. Genuine current review/fault remains owed.
            why=list(o['gaps'])+[str(f.get('verdict'))+': '+str(f.get('observed'))[:150] for f in ordinary]
            rows.append(dict(o,state=FAILED if any(f['verdict']=='FAIL' for f in ordinary) else REVIEW if ordinary else MISSING,judged=0,reviewed=0,excused=0,missing=packed(o['units']),extra=[],duplicate=[],why=why or ['exact native actor-state sub-scope not independently measured']));continue
        if o.get('native_motion_scope'):
            a=motion_answers.get(key)
            if a and not ordinary and set(a['original_keys'])<=used_consumed:
                rows.append(dict(o,state=REVIEW if o['gaps'] else MET,judged=len(o['units']),reviewed=0,excused=0,missing=[],extra=[],duplicate=[],why=list(o['gaps']) or ['exact current native independent physical checker scope'],original_keys=a['original_keys']));continue
            q=settle(o,ordinary,set(),registry.by_id.get(o['rule']),plan['files'],plan['seen'])
            if q['state']==MET:q=dict(q,state=REVIEW,why=q['why']+['native aggregate evidence lacks an exact named scoped measurement'])
            rows.append(q);continue
        if o['entity'] in cue_ids and ((o['kind']=='sound-cue' and o['rule'] in _NATIVE_CUE_RULES) or (o['kind']=='export' and o['rule'] in _NATIVE_EXPORT_RULES)):
            # Native scope is one independently judged cue, preserving its
            # original expected movement timing separately. A generic waiver
            # cannot stand in for the actual native sound evidence.
            o=dict(o,native_source_samples=packed(o['units'],o['unit']),unit='item',units={o['entity']},required=1)
            a=answers.get(key)
            if a and not ordinary and not o['gaps'] and set(a['original_keys'])<=used_consumed:
                measured=a['state']==MET;rows.append(dict(o,state=a['state'],judged=int(measured),reviewed=int(measured and o['rule']=='SND-10'),excused=0,missing=[] if measured else [o['entity']],extra=[],duplicate=[],why=[a['why']],original_keys=a['original_keys'],**({k:a[k] for k in ('delivery_rate','checked_rates') if k in a})));continue
            rows.append(settle(o,ordinary,set(),registry.by_id.get(o['rule']),plan['files'],plan['seen']));continue
        rows.append(settle(o,ordinary,excused.get(o['id'],set()),registry.by_id.get(o['rule']),plan['files'],plan['seen']))
    counts = {s: sum(1 for r in rows if r['state'] == s) for s in (MET, FAILED, REVIEW, MISSING, EXCUSED)}
    if rows and not counts[MET]:
        problems.append(problem('NOTHING MEASURED', plan['name'] or 'project', 'not one obligation was met by a measurement'))
    clear = bool(rows) and not problems and counts[MET] + counts[EXCUSED] == len(rows)
    verdict = 'FAIL' if counts[FAILED] or faults else 'PASS' if clear else 'NEEDS REVIEW'
    return dict(project=plan['name'], verdict=verdict, counts=counts, total=len(rows), problems=problems, waivers=accepted, obligations=rows, **(dict(native_chapter_consumed_keys=sorted(set(chapter_consumed)&used_consumed)) if chapter_consumed else {}))


def settle(o, findings, excused, rule, files, seen):
    """the state of one obligation, with the units judged, missing, extra and given twice.
    got: a check measured these and they are right. open: a check looked and could not tell. attested: a person signed for these"""
    got, open_, attested, extra, twice, why = set(), set(), set(), set(), set(), list(o['gaps'])
    failed = waiting = invalid = False
    looked = 0
    for f in findings:
        stale = not_current(f, o, rule, files)
        if f['verdict'] == 'FAIL':
            failed = True                               # a fault is never argued away, not by age and not by a signature: judge it again and it clears itself
            why.append(f"FAIL{' (' + stale + ')' if stale else ''}: {str(f.get('observed'))[:160]}")
            continue
        if stale or f['wrong']:
            invalid = True
            why.append(stale or f['wrong'])
            continue
        looked += 1
        kind, unit_ok = f['evidence'].get('kind'), str(f.get('unit') or '') in (o['unit'], o['unit'] + 's')
        units, again, unreadable = read_units(f.get('units'), o['unit'])
        if f['verdict'] == 'NOT APPLICABLE':
            invalid = True
            why.append(f"the gate says it does not apply ({(reason_of(f) or {}).get('type') or 'no reason'}), and the project has it: that takes a signed waiver")
        elif f['verdict'] == 'NEEDS REVIEW':
            if kind not in ('measured', 'proxy') or not unit_ok or unreadable or units - o['units']:
                waiting = True                          # it does not say exactly what is open, so no signature can close it
            if unit_ok:
                twice |= again | (open_ & units)
                extra |= units - o['units']
                open_ |= units & o['units']
            why.append(f"a person has to decide: {str(f.get('observed'))[:160]}")
        elif not isinstance(kind, str) or kind not in COUNTS:
            invalid = True
            why.append(f'evidence is {kind}: a stand-in or a claim cannot meet it' if kind in WEAK else f'evidence {kind!r} is not a kind of evidence')
        elif not str(f['evidence'].get('source') or '').strip():
            invalid = True
            why.append('it does not say where what it expected came from')
        elif not unit_ok:
            invalid = True
            why.append(f"it counts {f.get('unit') or 'nothing'}, this is owed by the {o['unit']}")
        elif unreadable:
            invalid = True
            why.append(unreadable)
        else:
            mine = attested if kind == 'reviewed' else got
            twice |= again | (mine & units)
            extra |= units - o['units']
            mine |= units & o['units']
    twice |= got & (open_ | attested)                    # two answers for one unit
    settled, unasked = attested & open_, attested - open_ - got
    waiting |= bool(open_ - settled)
    got |= settled
    missing = o['units'] - got - excused
    blind, hidden = set(), set()
    if o['picture'] and o['kind'] in IN_PICTURES and o['unit'] == 'frame':
        states = {u: seen.get((o['entity'], u), UNKNOWN)[0] for u in got}
        blind = {u for u, state in states.items() if state not in STATES}
        hidden = {u for u, state in states.items() if state in ('occluded', 'out')}
    for units, text in ((unasked, 'signed for, and no check looked at them and left them open, so the signature settles nothing there'), (open_ - settled, 'still open'), (twice, 'judged more than once, so which finding is true is not known'),
                        (extra, 'extra, not owed'), (blind, 'whether it can be seen is not known'), (hidden, 'called measured while it cannot be seen')):
        if units:
            why.append(f"{text}: {o['unit']}s {packed(units, o['unit'])[:6]}")
    if missing and (got or excused or extra or attested):
        why.append(f"missing {o['unit']}s: {packed(missing, o['unit'])[:6]}")
    if missing and not findings and not o['gaps']:
        why.append('nothing judged it')
    if failed:
        state = FAILED
    elif missing or not o['units']:
        state = REVIEW if looked else MISSING
    elif invalid or waiting or extra or twice or blind or hidden or unasked:
        state = REVIEW
    elif not got:
        state = EXCUSED
    else:
        state = REVIEW if o['gaps'] else MET
    return dict(o, state=state, judged=len(got), reviewed=len(settled), excused=len(excused), missing=packed(missing, o['unit']), extra=packed(extra, o['unit']), duplicate=packed(twice, o['unit']), why=list(dict.fromkeys(why)))


def check(pack, findings, registry=None, trust=None, ledger=None):
    """what a project still owes. The obligations are worked out again here, so nobody can hand in a shorter list"""
    registry = registry or REG.Registry()
    return reconcile(generate(pack, registry), findings, registry, trust, ledger)


# ---- the runner's own record

PLAN_NAMES = ('SHOTS', 'STATES', 'EVENTS', 'SOURCE_CAST', 'BEATS', 'PANELS', 'ACTIONS', 'EXCLUDED', 'DIALOGUE', 'NARRATION', 'CAST', 'FORCES', 'CONTACTS', 'RELATIONS', 'POSES', 'TRANSITIONS', 'ENTITIES')
PART_OF = {k: role for role, kinds in ROLE_KINDS.items() for k in kinds if k != 'data'}      # artifact kind -> what the file is in the film
FORMAT_OF = {**dict.fromkeys(STORY_FORMATS, 'story'), 'camera-1': 'camera'}      # plain data that says in the file what it is
EXTRA = ('assets', 'layers', 'exposures', 'sound', 'export', 'waivers')


def read_plan(path):
    """a plan file as a dict: JSON, or the capitals of a Python module"""
    path = Path(path)
    if path.suffix == '.json':
        return json.loads(path.read_text())
    spec = importlib.util.spec_from_file_location('plan_of_' + re.sub(r'\W', '_', str(path)), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {k: getattr(module, k) for k in PLAN_NAMES if hasattr(module, k)}


def files_now(m):
    """{id: {kind, version, fingerprint, sha256, made_from, stale}} of every file on the record, with the bytes read from disk and the fingerprint worked out again
    from the parents as they are now: a parent that moved on makes everything below it another file"""
    from manifest import fingerprint, sha, dependency_refs
    now, A = {}, m.d['artifacts']

    def look(i, path=()):
        if i in now or i not in A or i in path or not m.file(i).is_file():
            return now.get(i)
        a, parents, guards = A[i], [], []
        for p in dependency_refs(a):
            up=look(p['id'],path+(i,))
            ref=dict(id=p['id'],fp=up['fingerprint'] if up else 'gone',version=up['version'] if up else 'gone',sha256=up['sha256'] if up else 'gone')
            (parents if p in a['parents'] else guards).append(ref)
        h=sha(m.file(i))
        print_=fingerprint(a['kind'],h,parents,a.get('shot'),a.get('frames'),a.get('draft'),a.get('draws'),guards)
        made_from = {}
        for p in a['parents']:
            made_from.update((now.get(p['id']) or {}).get('made_from') or {})
        made_from.update({p['id']: p['version'] for p in a['parents']})
        stale = 'its bytes are not the ones registered' if h != a['sha256'] else 'it, or something it was made from, has changed since it was registered' if print_ != a['fp'] else ''
        now[i] = dict(kind=a['kind'], version=a['version'], sha256=h, fingerprint=print_, made_from=made_from, stale=stale)
        return now[i]
    for i in A:
        look(i)
    return now


def one_role(m, i):
    """what this file is in the film, or None. A file of plain data says so by its format"""
    kind, path = m.d['artifacts'][i]['kind'], m.file(i)
    if kind != 'data':
        return PART_OF.get(kind)
    try:
        held = json.loads(path.read_text()) if path.suffix == '.json' else None
    except ValueError:
        return None
    said = held.get('format') if isinstance(held, dict) else None
    return FORMAT_OF.get(said) if isinstance(said, str) else None


def pack_from_run(m, project, root, *, direct_inputs=None, direct_guards=None, construction=None, role_witness=None, stage_id=None):
    """the evidence pack of a run: m is the runner's Manifest, project the project file as a dict, root the tools folder. Everything in it comes from
    files on record, of the right kind, as they are now; what the project names and the record does not hold is a problem (`found`), and is not read.
    project['coverage'] is a JSON file, registered like any other, with the parts no artifact holds: EXTRA"""
    from manifest import sha
    files = files_now(m)
    from studio import native_role_selection as NRS,scene_production_roles as SRS
    scene=SRS.select(m,project,files,inputs=direct_inputs,guards=direct_guards,construction=construction,witness=role_witness,stage_id=stage_id)
    selection=scene if scene['applicable'] else NRS.select(m,project,files,inputs=direct_inputs,guards=direct_guards,construction=construction,witness=role_witness)
    local=scene.get('scope') in ('local-construction','pre-local-construction')
    if local:files={i:v for i,v in files.items() if i in set(scene['file_ids'])}
    pack = dict(name=project.get('name'), artifacts={}, files=files, assets=[], parts=[], story=[], found=[])
    miss = lambda about, detail: pack['found'].append(problem('NOT ON RECORD', about, detail, 'plan'))
    roles = {};source_meta={'recurring-source-state-work':'recurring-source-state-work-1','chapter-panel-state-work':'chapter-panel-state-work-1','source-population-work-order':'source-population-work-order-1','chapter-source-record':'chapter-source-record-1','series-research':'series-research-1','series-research-continuity':'series-research-continuity-1','reader-work-orders':'reader-work-orders-1','chapter-source-integrity':'chapter-source-integrity-1','reader-commitment-set':'reader-commit-reveal-1','reader-reveal-set':'reader-commit-reveal-1','reader-reveal-register':'reading-register-1','reader-reveal-comparison':'readings-compared-1','native-obligation-intent':'native-obligation-intent-1','audio-intent':'audio-intent-1','source-performance-requirements':'source-performance-requirements-2','source-performance-treatment':'source-performance-treatment-2'}
    for i in files:
        roles.setdefault(one_role(m, i), []).append(i)
        # The exact typed normalization outputs are story evidence, not a
        # rendered/design asset. Their own source/reading gates are mandatory.
        # Never apply this exemption to arbitrary derived metadata or visuals.
        if not i.startswith('src:') and files[i]['kind'] not in ('story-source','story-reading','plan-2',*source_meta):
            pack['assets'].append(dict(id=i))
        if files[i]['kind'] in source_meta:
            d=json.loads(m.file(i).read_text())
            if not isinstance(d,dict) or d.get('format')!=source_meta[files[i]['kind']] or files[i]['kind'] in ('reader-commitment-set','reader-reveal-set') and d.get('kind')!=files[i]['kind']:pack['found'].append(problem('WRONG KIND',i,'typed source/research/reader protocol has wrong canonical metadata format or kind','story'))
    roles.pop(None, None)

    if selection['applicable']:
        # Native declarations replace ambiguity only by exact current
        # independent evidence. Never permit legacy first/only-file fallback.
        pack['native_role_selection']=selection
        # All legacy singleton roles are selected by the exact local scope.
        # A whole-source or invalid local graph cannot fall back to a first
        # plan, movement, export or sound/picture from another scene.
        for role in (tuple(r for r in ROLE_KINDS if r!='story') if scene['applicable'] else ('plan','film','soundtrack')):
            roles.pop(role,None)
            if role in selection['roles']:roles[role]=[selection['roles'][role]]
        pack['found']+=selection['problems']
        if scene.get('scope')=='local-construction':roles['story']=[scene['local_story_authority']['source']['id'],scene['local_story_authority']['reading']['id']]
        if direct_inputs is None and construction is None:
            # Aggregate/final reconciliation owes all declared rates, even
            # when the chosen legacy projection is already current.
            for r in selection['pending_roles']:
                role='plan' if r in ('plan','final-plan') else 'film'
                pack['found'].append(problem('NOT ON RECORD',r,'exact declared native output still pending independent current evidence',role))
    held = pack['artifacts']
    for role, found in roles.items():
        if len(found) > 1 and role != 'story':
            pack['found'].append(problem('MORE THAN ONE', role, f"which of {', '.join(found[:6])} is the {role} of the film is not known", role))
        else:
            held[role] = found if role == 'story' else found[0]
    read = lambda i: json.loads(m.file(i).read_text())
    typed_story={'story-source':'story-source-1','story-reading':'reading-1'}
    for i in held.get('story', []):
        d=read(i);kind=files[i]['kind']
        if kind in typed_story and (not isinstance(d,dict) or d.get('format')!=typed_story[kind]):
            pack['found'].append(problem('WRONG KIND',i,'typed normalized story/reading has wrong canonical data format','story'))
        else:pack['story'].append(d)
    # Actual original global source/reader artifacts remain the story
    # ancestry. Only this independently verified local construction uses
    # its exact immutable projected source units and reader ledger.
    if scene.get('scope')=='local-construction':pack['story']=scene['local_story']
    pack.update({role: read(held[role]) for role in ('movement', 'world') if role in held})
    if 'pictures' in held:
        i=held['pictures'];kind=files[i]['kind']
        if selection['applicable'] and selection['projection_rate'] is None:
            # No export clock has been independently witnessed yet.
            pack['parts']=[]
        elif kind=='production-optical-part-observation':
            # Current independent optical scope witness, exact immutable
            # version, not the flattened execution/admission's labels.
            import gateset,policy
            a=m.d['artifacts'][i];rv=policy.POLICY['gates'][kind].get('optical-part-scope')
            rows=gateset.witness_rows(m,i,a['version'],a['fp'],'optical-part-scope',rv)
            rndver=policy.POLICY['gates'][kind].get('optical-rnd');rnd=gateset.witness_rows(m,i,a['version'],a['fp'],'optical-rnd',rndver)
            if a.get('draft') or files[i]['stale'] or not rows or not all(x['verdict']=='PASS' for x in rows) or not rnd or any(x['verdict'] not in ('PASS','NOT APPLICABLE') for x in rnd):
                pack['found'].append(problem('BAD PICTURE RECORD',i,'actual current independent optical part scope not witnessed','pictures'))
            else:
                d=read(i);pack['parts']=[dict(r,held_in=i) for r in optical_picture_records(d,project,selection['projection_rate'])]
        else:pack['parts']=[dict(r,held_in=i) for r in picture_records(read(i),selection['projection_rate'])]
    if 'plan' in held:
        pack['plan'] = read_plan(m.file(held['plan']))
        if files[held['plan']]['kind']=='plan-2' and (not isinstance(pack['plan'],dict) or pack['plan'].get('format')!='plan-2'):
            pack['found'].append(problem('WRONG KIND',held['plan'],'typed plan-2 has wrong canonical plan format','plan'))
        named = (Path(root) / project['plan']).resolve() if project.get('plan') else None
        if named and (not named.is_file() or sha(named) != files[held['plan']]['sha256']):
            miss('plan', 'the plan file the project names, which gates read, does not hold the same bytes as the plan on record')
    elif 'plan' not in roles and not selection['applicable']:
        miss('plan', "no plan is on record: a file of kind 'plan', not one read on the side")
    # Native expected scope is created from exact independently current
    # department records. No hand-written coverage file can overwrite it.
    typed=[i for i,x in files.items() if x['kind']=='native-obligation-intent']
    if selection['applicable']:
        if project.get('coverage'):miss('coverage','native expected obligation intent cannot be combined with manual coverage')
        i=selection['source_roles'].get('native-obligation-intent')
        if i and selection['projection_rate'] is not None:
            d=read(i);cov=d.get('coverage',{})
            if set(cov)!=set(('exposures','layers','sound','export')):miss('coverage','native obligation intent wrong declared scope')
            else:pack.update(cov)
    elif typed:
        if project.get('coverage'):miss('coverage','native expected obligation intent cannot be combined with manual coverage')
        if len(typed)!=1:miss('coverage','ambiguous current native obligation intent')
        else:
            from studio import gateset,policy
            i=typed[0];a=m.d['artifacts'][i];rv=policy.POLICY['gates'][a['kind']].get('native-obligations')
            rows=gateset.witness_rows(m,i,a['version'],a['fp'],'native-obligations',rv)
            if a.get('draft') or files[i]['stale'] or not rows or any(x['verdict']!='PASS' for x in rows):miss('coverage','native obligation intent is not independently witnessed/current; no expected fields adopted')
            else:
                d=read(i);cov=d.get('coverage',{})
                if d.get('authority')!='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT' or set(cov)!=set(('exposures','layers','sound','export')):miss('coverage','native obligation intent wrong declared scope')
                else:pack.update(cov)
    if project.get('coverage') and not typed and not selection['applicable']:
        path = (Path(root) / project['coverage']).resolve()
        ids = [i for i in files if m.file(i).resolve() == path and files[i]['kind'] in ('coverage', 'data') and not files[i]['stale']]
        if not ids:
            miss('coverage', 'the coverage file the project names is not on record as it is now (kind coverage or data), so nothing in it is read')
        for k, v in read(ids[0]).items() if ids else ():
            if k == 'assets':
                pack['assets'] += rows_of(v)
            else:
                pack[k if k in EXTRA else 'coverage file: ' + k] = v
    return pack


def picture_records(held,projection_rate=None):
    """the parts-2 records in a file of pictures: a list of them, or rendered-2 at the lowest rate it holds"""
    if isinstance(held, dict) and isinstance(held.get('rates'), dict) and held['rates']:
        held = (held['rates'].get(str(projection_rate) if projection_rate is not None else min(held['rates'], key=lambda k: Fraction(str(k)))) or {}).get('frames')
    return [r for r in (held if isinstance(held, list) else [held]) if isinstance(r, dict) and r.get('format') == 'parts-2']


def optical_picture_records(d,project,projection_rate=None):
    """Use exact project delivery rate for OBL frame numbering. Never
    splice different native rates or treat an admission as parts evidence."""
    if not isinstance(d,dict) or d.get('format')!='production-optical-part-observation-1' or d.get('authority')!='INDEPENDENT_ACTUAL_OPTICAL_PART_OBSERVATION_ONLY':return []
    rate=project.get('fps',24);rates=rate if isinstance(rate,list) else [rate];r=str(projection_rate if projection_rate is not None else min(rates))
    rows=d.get('rates',{}).get(r,{}).get('frames',[])
    if not isinstance(rows,list) or any(x.get('format')!='optical-parts-1' or x.get('rate')!=r or x.get('frame')!=n or x.get('fps')!=[int(r),1] for n,x in enumerate(rows)):raise ValueError('foreign optical coverage frame/rate')
    return rows

def optical_coverage_findings(pack,findings):
    """Map only exact current optical RND measured scope to OBL's single
    export clock. Preserve all other rule obligations, failures and unknowns;
    no reviewed signature is rewritten, no pair/actor claim expanded.
    """
    i=pack.get('artifacts',{}).get('pictures');file=pack.get('files',{}).get(i,{})
    if file.get('kind')!='production-optical-part-observation' or file.get('stale'):return findings
    exp=pack.get('export') or {};fps=rate_of(exp.get('fps'));count=exp.get('frames')
    if fps is None or fps.denominator!=1 or not is_index(count) or count<1:return findings
    rate=str(int(fps));parts=pack.get('parts',[]);alias={}
    for r in parts:
        if r.get('format')!='optical-parts-1' or r.get('rate')!=rate:continue
        for p in r.get('expected',{}).get('parts',[]):
            ident=p.get('id');canonical=part_name(p);alias.setdefault(ident,set()).add(canonical)
    rows=[]
    for f in findings:
        e=f.get('evidence') or {};rule=f.get('rule','')
        if e.get('artifact')!=i or f.get('gate')!='optical-rnd' or not rule.startswith('RND-') or f.get('not_run') or e.get('kind')!='measured':
            rows.append(f);continue
        # RND gate still requires all rates. A non-export-rate PASS is not
        # evidence on this export clock; its FAIL/REVIEW must remain visible.
        if f.get('rate')!=rate:
            if f.get('verdict')!='PASS':rows.append(f)
            continue
        if f.get('unit')!=f'frames at {rate}' or read_key(f)[1]:
            rows.append(f);continue
        units,again,bad=read_units(f.get('units'),f'frames at {rate}')
        if bad or again or not units or any(type(x) is not int or not 0<=x<count for x in units):
            rows.append(f);continue
        who=f.get('entity');dest=who;unit='frame';out=sorted(units)
        if who=='film' and rule in ('RND-01','RND-10','RND-11','RND-13'):
            dest='film/frames'
        elif who=='film' and rule=='RND-12':
            # Actual independent full decoded visual clip, never infer one
            # item-level export PASS from an incomplete frame subset.
            if f.get('verdict')!='PASS' or units!=set(range(count)):
                rows.append(f);continue
            dest=str(exp.get('id') or 'export');unit='item';out=[dest]
        elif who in alias and len(alias[who])==1:
            dest=next(iter(alias[who]))
        elif '|' in str(who): # pair/contacts aren't a per-part proof
            rows.append(f);continue
        # Original evidence checker and exact artifact/version untouched.
        old=str(f['key']);head=f'{rule}|{who}|'
        if not old.startswith(head):rows.append(f);continue
        g=dict(f,entity=dest,unit=unit,units=out,key=f'{rule}|{dest}|'+old[len(head):],optical_original_key=old,optical_export_rate=rate)
        rows.append(g)
    return rows

# Each native cue is one exact causal/timing/PCM/listening judgment, not
# a claim that a waveform was independently measured at movement ticks.
_NATIVE_CUE_RULES={'SND-03','SND-04','SND-05','SND-06','SND-10'}
_LISTEN_PINS=('sample_scope','sample_rate','channels','pcm_sha256','cue_scope_sha256','voice_slots_sha256','source_roles_sha256')

def native_sound_answers(sound,motion,cues,rows,listen_rows,report_pin,listen_version,resolved):
    """Pure projection of *already independently witnessed* raw rows, with
    their original keys. Do not rewrite evidence or reviewer signatures.
    Group-level PCM readings are only projected if their complete exact
    native source/all-rate scope is measured. A delegated hearing row is
    never a waiver; the independent SML02 successor must actually resolve.
    """
    from gates import soundtrack as ST
    out={};consumed={};ids={q['id'] for q in cues}
    if not ids or len(ids)!=len(cues):return out,consumed
    keys=[f.get('key') for f in rows+listen_rows];
    if None in keys or len(set(keys))!=len(keys):return out,consumed
    by_kind={k:{q['id'] for q in cues if q['kind']==k} for k in {q['kind'] for q in cues}}
    rates={str(rate_of(x)) for x in sound['rates']};N=Fraction(*sound['seconds_exact'])*48000
    if not rates or N.denominator!=1 or N<=0:return out,consumed
    N=int(N);readings=N//240
    def valid(f,v,unit):return f['verdict']==v and f.get('unit')==unit and not f.get('missing_units') and not f.get('missing') and f.get('key') and f.get('evidence',{}).get('kind')=='measured'
    def exact_units(f,expected):
        got,twice,bad=read_units(f['units'],f['unit']);return not twice and not bad and got==expected
    def measured(rule,unit,expected,per_rate=True):
        here=[f for f in rows if f['rule']==rule];want=rates if per_rate else {'plan'}
        if len(here)!=len(want) or {f.get('rate') for f in here}!=want:return None
        return here if all(valid(f,'PASS',unit) and exact_units(f,expected) for f in here) else None
    def record(rule,who,fs,state=MET,why='exact measured native source/audio scope'):
        out[rule,who]=dict(state=state,why=why,original_keys=[f['key'] for f in fs]);consumed.update({f['key']:f for f in fs})
    groups={
        'SND-03':measured('SND-03','events and the plan',{'plan',*(str(e['id']) for e in motion.get('events',[]) if e.get('kind') in ST.LOUD)},False),
        'SND-04':measured('SND-04','cues',ids),
        'SND-05':measured('SND-05','5 ms readings',set(range(readings))),
        'SND-06':measured('SND-06','5 ms readings',set(range(readings)))}
    for rule,fs in groups.items():
        if fs:
            for who in ids:record(rule,who,fs)
    # The handoff gate independently rederived the exact registered sibling
    # source, PCM and cue/voice scope before emitting these current raw rows.
    # This projection checks that exact scope again against fresh SML01/02
    # witness and actual signature resolution; no additional decode here.
    hand=[f for f in rows if f['rule']=='SND-10'];ls=[f for f in listen_rows if f['rule'] in ('SML-01','SML-02')]
    if len(hand)!=len(by_kind) or {(f['entity']) for f in hand}!=set(by_kind) or len(ls)!=2 or {f['rule'] for f in ls}!={'SML-01','SML-02'}:return out,consumed
    l1,l2=sorted(ls,key=lambda f:f['rule']);scope={k:l2.get(k) for k in _LISTEN_PINS}
    unit='stereo samples per channel (inclusive range)'
    if not valid(l1,'PASS',unit) or l2['verdict']!='NEEDS REVIEW' or l2.get('evidence',{}).get('kind')!='proxy' or l2.get('unit')!=unit or l2.get('missing_units') or not l2.get('key') or l2.get('missing'):return out,consumed
    if any(f.get('units')!=[[0,N-1]] or any(f.get(k)!=v for k,v in scope.items()) for f in ls):return out,consumed
    if scope['sample_scope']!=[0,N] or scope['sample_rate']!=48000 or scope['channels']!=2 or not isinstance(scope['pcm_sha256'],dict) or set(scope['pcm_sha256'])!={'effects','voice','mix'} or any(not isinstance(x,str) or not re.fullmatch('[0-9a-f]{64}',x) for x in [*scope['pcm_sha256'].values(),*(scope[k] for k in ('cue_scope_sha256','voice_slots_sha256','source_roles_sha256'))]):return out,consumed
    want=dict(report=report_pin,gate='listening',rule='SML-02',rule_version=listen_version,**scope)
    if any(f['verdict']!='NOT APPLICABLE' or (f.get('reason') or {}).get('type')!='exact-independent-listening-successor' or f.get('listening_successor')!=want or f.get('unit')!='cue IDs delegated, not heard' or not exact_units(f,by_kind[f['entity']]) or f.get('missing_units') for f in hand):return out,consumed
    ready=all(groups.values()) and resolved and not any(f['verdict']=='FAIL' for f in rows+listen_rows)
    for f in hand:
        for who in by_kind[f['entity']]:record('SND-10',who,[f,*ls],MET if ready else REVIEW,'independent signed exact SML-02 full PCM/cue scope' if ready else 'delegated hearing still owed: exact timing/PCM checks and independent signed SML-02 required')
    return out,consumed


_NATIVE_EXPORT_RULES={'SND-01','SND-02','SND-07','SND-08','SND-09'}

def native_export_voice_answers(sound,motion,rows,listen_rows,source,export,requested,resolved):
    """Already witnessed actual measured report/stem/source metadata only.
    Export claims are the exact requested delivery item, but every canonical
    sound-plan rate is checked. Original narration slots use independently
    verified PCM+source, not procedural cue onset or invented actor speech.
    """
    import hashlib
    from finish import sound_master as SM
    from gates import soundtrack as ST
    out={};used={};rates={str(rate_of(r)) for r in sound['rates']};requested=set(map(str,requested))
    if not requested or not requested<=rates or str(export['fps']) not in requested or not export.get('id') or not source:return out,used
    N=Fraction(*sound['seconds_exact'])*48000
    if N.denominator!=1 or N<=0:return out,used
    N=int(N);ids=[f.get('key') for f in rows+listen_rows]
    if None in ids or len(ids)!=len(set(ids)):return out,used
    ls=[f for f in listen_rows if f['rule'] in ('SML-01','SML-02')]
    if len(ls)!=2 or {f['rule'] for f in ls}!={'SML-01','SML-02'}:return out,used
    l1,l2=sorted(ls,key=lambda f:f['rule']);unit='stereo samples per channel (inclusive range)';scope={k:l2.get(k) for k in _LISTEN_PINS}
    def exact(f,v,unit,units,kind='measured'):
        got,twice,bad=read_units(f.get('units'),unit)
        return f['verdict']==v and f.get('unit')==unit and f['evidence'].get('kind')==kind and not f.get('missing_units') and not f.get('missing') and not twice and not bad and got==units
    # Do not expand full PCM sample ranges into millions of Python ints.
    if any(f.get('unit')!=unit or f.get('units')!=[[0,N-1]] or f.get('missing_units') or f.get('missing') or any(f.get(k)!=v for k,v in scope.items()) for f in ls):return out,used
    if l1['verdict']!='PASS' or l1['evidence'].get('kind')!='measured' or l2['verdict']!='NEEDS REVIEW' or l2['evidence'].get('kind')!='proxy' or scope['sample_scope']!=[0,N] or scope['sample_rate']!=48000 or scope['channels']!=2 or scope['pcm_sha256']!=source.get('pcm_sha256'):return out,used
    if not isinstance(scope['pcm_sha256'],dict) or set(scope['pcm_sha256'])!={'effects','voice','mix'} or any(not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) for h in scope['pcm_sha256'].values()):return out,used
    if source.get('rates')!=rates:return out,used
    def by_rate(rule,check):
        q=[f for f in rows if f['rule']==rule];return q if len(q)==len(rates) and {f.get('rate') for f in q}==rates and all(check(f) for f in q) else None
    def files(f):return exact(f,'PASS','files',{f['rate']})
    def levels(f):return exact(f,'PASS','5 ms readings',set(range(N//240)))
    # Same exact registered single mix across all rates was independently
    # verified by SML01. The raw decoded SND09 must also cover full blocks
    # (or explicitly the silent file), never an arbitrary prefix.
    def mix(f):return files(f) or exact(f,'PASS','first samples of the pieces',set(range(0,N,4800)))
    groups={q:by_rate(q,files) for q in ('SND-01','SND-02','SND-08')};groups['SND-07']=by_rate('SND-07',levels);groups['SND-09']=by_rate('SND-09',mix)
    def record(rule,who,fs,state=MET,why='exact current all-rate source/PCM checked'):
        out[rule,who]=dict(state=state,why=why,original_keys=[f['key'] for f in fs],**({'delivery_rate':export['fps'],'checked_rates':sorted(rates,key=int)} if rule in _NATIVE_EXPORT_RULES else {}));used.update({f['key']:f for f in fs})
    for rule,fs in groups.items():
        if fs:record(rule,export['id'],[l1,*fs])
    slots=source.get('voice_slots');wanted=sound.get('slots',[])
    if not wanted:return out,used
    if not isinstance(slots,list) or not source.get('original_voice_receipt') or len(wanted)!=len(slots):return out,used
    hz=rate_of(motion.get('hz'));declared=[];end=0
    if hz is None:return out,used
    for s in wanted:
        if s.get('kind')!='narration' or not isinstance(s.get('i'),list) or len(s['i'])!=2:return out,used
        a,b=(Fraction(i,hz)*48000 for i in s['i'])
        if a.denominator!=1 or b.denominator!=1 or not end<=a<b<=N:return out,used
        declared.append(dict(id=s['id'],kind='narration',samples=[int(a),int(b)]));end=b
    if len({s['id'] for s in declared})!=len(declared) or slots!=declared or scope['voice_slots_sha256']!=SM.sha(SM.enc(declared)):return out,used
    plan=[f for f in rows if f['rule']=='SND-03'];events={'plan',*(str(e['id']) for e in motion.get('events',[]) if e.get('kind') in ST.LOUD)}
    if len(plan)!=1 or not exact(plan[0],'PASS','events and the plan',events):plan=[]
    duplicates=by_rate('SND-05',levels);silence=by_rate('SND-06',levels)
    for s in declared:
        who=s['id']
        if plan:record('SND-03',who,[l1,*plan],why='exact original source speech slot and causal plan independently measured')
        if duplicates:record('SND-05',who,[l1,*duplicates])
        if silence:record('SND-06',who,[l1,*silence])
        # Independent exact voice readback and subjective listening are
        # distinct from effects onset SND04. No claimed heard/voice fidelity
        # until the actual exact SML02 finding resolves.
        ready=resolved and all(groups.values()) and bool(plan and duplicates and silence) and not any(f['verdict']=='FAIL' for f in rows+listen_rows)
        for rule in ('SND-04','SND-10'):
            record(rule,who,[l1,l2],MET if ready else REVIEW,'exact original narrator source PCM and independent signed SML-02' if ready else 'original voice scope measured; independent exact listening and all rate technical checks still owed')
    return out,used


def native_sound_receipt(m,F,sid,tid,rid,sound,ls):
    """Metadata-only proof of current source and three-stem descriptor used
    by a fresh independently verified listening gate. No additional media
    read/decode. Exact typed original narrator archive required when spoken.
    """
    from finish import narrator_inputs as NI
    A=m.d['artifacts'];a=A[rid];R=json.loads(m.file(rid).read_text());D=json.loads(m.file(tid).read_text());base=Path(m.file(tid)).resolve().parent
    need=lambda ok,msg:None if ok else (_ for _ in ()).throw(ValueError(msg))
    need(R['format']=='sound-worker-report-1' and D['format']=='soundtrack-1' and R['soundtrack_sha256']==A[tid]['sha256'] and R['unresolved']==[] and R['input_sha256'].get(sid)==A[sid]['sha256'],'wrong current report descriptor')
    rates={str(rate_of(r)) for r in sound['rates']};need({str(rate_of(r)) for r in R['rates']}==rates,'wrong current report rates')
    st=R['stems'];need(set(st)=={'effects','voice','mix'},'wrong stem roster');pcm={};refs={}
    for k,b in st.items():
        p=base/(k+'.wav');hit=[j for j,v in A.items() if v['kind']=='sound-worker-pcm' and not v.get('draft') and j in F and not F[j]['stale'] and v['sha256']==b['sha256'] and Path(m.file(j)).resolve()==p and v['parents']==a['parents'] and v.get('guard_parents',[])==a.get('guard_parents',[])]
        need(len(hit)==1 and b['path']==k+'.wav','missing/foreign current sibling stem');pcm[k]=b['pcm_sha256'];refs[k]=hit[0]
    want=dict(path='mix.wav',sha256=st['mix']['sha256']);need(D['mix']==want and len(D['files'])==len(rates) and {str(rate_of(x['rate'])) for x in D['files']}==rates and all({k:v for k,v in x.items() if k!='rate'}==want for x in D['files']),'wrong exact same mix all rates')
    voice=R.get('source_voice');slots=R['voice_slots'];receipt=False
    if sound.get('slots'):
        # SML01 independently verifies the original audio/word/slot replay.
        # Recheck exact current source refs here without reading audio bytes.
        sel={x['id'] for x in a['parents']};ns=[j for j in sel if A[j]['kind']=='narration' and not A[j].get('draft') and j in F and not F[j]['stale']];need(len(ns)==1 and isinstance(voice,dict),'no exact original narration receipt');ni=ns[0];Q=json.loads(m.file(ni).read_text());roots=NI.select(Q,A[ni]['parents'],A,sel,need=need)
        need(all(j in F and not F[j]['stale'] for j in roots.values()) and voice.get('set')==ni and voice.get('source_audio')==roots['audio'] and voice.get('sha256')==A[roots['audio']]['sha256'] and isinstance(voice.get('aligned_sha256'),str) and re.fullmatch('[0-9a-f]{64}',voice['aligned_sha256']),'foreign/missing original voice receipt');receipt=True
    elif slots or voice is not None:raise ValueError('unexpected voice receipt in wordless source')
    return dict(pcm_sha256=pcm,rates=rates,voice_slots=slots,original_voice_receipt=receipt)


def native_listening_resolved(m,rid,v,f):
    """Generic historical reviews permit owner-as-reviewer. Native
    independent listening does not: verify the exact current finding and
    enrolled reviewer role, distinct from its source owner, without
    altering the legacy Manifest resolution semantics.
    """
    if not m.source_ok() or not m._resolved(rid,v,f):return False
    source=m.d['source'];a=m.d['artifacts'][rid]
    for r in m.d['resolutions']:
        if not (r.get('artifact')==rid and r.get('gate')==v['gate'] and r.get('version')==a['version'] and r.get('fp')==a['fp'] and r.get('rule_version')==v['rule_version'] and r.get('finding')==f['finding']):continue
        if not r.get('by') or not r.get('key_id') or not source.get('by') or not source.get('key_id') or r['by']==source['by'] or r['key_id']==source['key_id']:continue
        args=dict(action='resolve',i=rid,gate=r['gate'],rule_version=r['rule_version'],finding=r['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence')))
        if m._signed(r,'reviewer',**args):continue
        facts=m._facts(who=r['by'],key=r['key_id'],event=r['event'],time=r['time'],**args)
        try:
            if SG.verify(facts,r['sig'],m.trust,'reviewer')=='reviewer':return True
        except (ValueError,OSError,TypeError):continue
    return False


def native_sound_projection(m,pack,policy):
    """Only the real runner invokes this adapter, from freshly witnessed
    non-draft native obligation intent and exact selected sound source. A
    manually supplied coverage file never enables it. Current GS evidence
    is read, not audio decoded, and the review is verified by Manifest.
    """
    import gateset as GS
    from manifest import gates_for,Manifest
    from finish import sound_master as SM
    from studio import native_obligation_intent as NOI
    from gates import soundtrack as ST
    A=m.d['artifacts'];F=pack['files'];held=pack['artifacts'];typed=[i for i,a in A.items() if a['kind']==NOI.KIND]
    def current(i,k):return i in A and A[i]['kind']==k and not A[i].get('draft') and i in F and not F[i]['stale']
    def witness(i,gate,rv):
        a=A[i];return GS.witness_rows(m,i,a['version'],a['fp'],gate,rv)
    try:
        if len(typed)!=1 or not m.source_ok() or not current(typed[0],NOI.KIND):return {},set(),set()
        i=typed[0];q=witness(i,'native-obligations',NOI.RULES)
        if gates_for(policy,NOI.KIND)[0].get('native-obligations')!=NOI.RULES or not q or any(f['verdict']!='PASS' for f in q) or not any(f.get('rule')=='NOI-01' for f in q):return {},set(),set()
        d=json.loads(m.file(i).read_text());scope=d['coverage']['sound'];s=d['roles']['sound'];sid=s['id'];mid=d['roles']['motion']['id']
        if d.get('authority')!='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT' or pack.get('sound')!=scope or not current(sid,'sound-plan') or not current(mid,'motion') or mid!=held.get('movement') or sid not in {p['id'] for p in A[i]['parents']} or mid not in {p['id'] for p in A[i]['parents']}:return {},set(),set()
        if any(pin!={k:A[j][k] for k in ('id','kind','version','fp','sha256')} for j,pin in ((sid,s),(mid,d['roles']['motion']))):return {},set(),set()
        sound=json.loads(m.file(sid).read_text());cues=sound['cues'];ids={x['id'] for x in [*cues,*sound.get('slots',[])]};all_ids={x['id'] for x in scope}
        if not set(d['rates'])<={str(rate_of(x)) for x in sound['rates']}:return {},set(),set()
        if sound.get('format')!='sound-plan-2' or ids!=all_ids or len(all_ids)!=len(scope) or len(ids)!=len(cues)+len(sound.get('slots',[])):return {},set(),set()
        # Keep exact source cue inventory even if measurement has not been
        # produced yet; no silent generic/legacy obligation deletion.
        export=d['coverage'].get('export');export_ok=isinstance(export,dict) and export==pack.get('export') and str(export.get('fps')) in d['rates']
        if export_ok:
            if export['id'] in ids:return {},set(),set()
            ids.add(export['id'])
        tid=held.get('soundtrack');fallback=({},set(),ids)
        if not current(tid,'soundtrack') or not {sid,mid}<={p['id'] for p in A[tid]['parents']} or gates_for(policy,'soundtrack')[0].get('soundtrack')!=ST.RULES:return fallback
        rows=witness(tid,'soundtrack',ST.RULES)
        if not rows:return fallback
        ls=[];pin=None;resolved=False;rid=None
        siblings=[j for j in A if current(j,'sound-worker-report') and A[j]['parents']==A[tid]['parents'] and A[j].get('guard_parents',[])==A[tid].get('guard_parents',[]) and Path(m.file(j)).resolve()==Path(m.file(tid)).resolve().parent/'sound-worker-report.json']
        if len(siblings)==1 and gates_for(policy,'sound-worker-report')[0].get('listening')==SM.LISTEN_RULES:
            rid=siblings[0];pin=SM.pin(rid,A[rid]);ls=witness(rid,'listening',SM.LISTEN_RULES) or [];v=m.verdict(rid,'listening',SM.LISTEN_RULES)
            relevant=[f for f in ls if f['rule']=='SML-02'];resolved=bool(len(relevant)==1 and v and native_listening_resolved(m,rid,v,relevant[0]))
        out,used=native_sound_answers(sound,pack['movement'],cues,rows,ls,pin,SM.LISTEN_RULES,resolved)
        if export_ok and rid and ls:
            try:receipt=native_sound_receipt(m,F,sid,tid,rid,sound,ls)
            except (ValueError,KeyError,TypeError,OSError):receipt=None
            if receipt:
                extra,consumed=native_export_voice_answers(sound,pack['movement'],rows,ls,receipt,export,d['rates'],resolved)
                out.update(extra);used.update(consumed)
        fresh=Manifest(m.path,project=m.project,trust=m.trust)
        if fresh.d!=m.d or not fresh.source_ok():return fallback
        return out,used,ids
    except (Exception,SystemExit):return {},set(),set()


def findings_from_run(m, policy, witness=None):
    """every line of evidence of the verdicts that stand now, with the gate that said it. A pass counts only if that gate ran in this very process on this
    very version and found the same (gateset.witness), or, for a gate a person answers, if the signature holds. A fault counts whoever wrote it down"""
    if witness is None:
        import gateset
        witness = gateset.witness(m)
    out, human = [], policy.get('human', {})
    for i, a in m.d['artifacts'].items():
        for gate, version in (policy['gates'].get(a['kind']) or {}).items():
            v = m.verdict(i, gate, version)
            if not v:
                continue
            if gate in human:
                why = m._signed(v, human[gate], action='verdict', i=i, gate=gate, rule_version=v['rule_version'], finding='', decision=v['verdict'], evidence=v['evidence'])
            else:
                why = '' if witness(i, a['version'], a['fp'], gate, version) == v['verdict'] else 'this process did not run that check'
            out += [dict(line, gate=gate, not_run=f'{gate} on {i} is only on record: {why}' if why else '') for line in v['evidence']]
    return out


_REGISTRY = []


def native_source_only_construction(construction,inputs,ks):
    return inputs is not None and construction in ('source-performance-requirements','source-performance-treatment') and {'story-source','story-reading','plan-2','audio-intent'}<=set(ks) and not set(ks)&{'motion','bake','rendered','film','video','soundtrack'}

def typed_current_source_artifact_finding(problem,pack):
    """Legacy reconciliation treats current typed source artifact gate rows
    as nonexistent scene entities. For source-only compilation these rows are
    independently witnessed by upstream runner gates; do not reinterpret
    them as legacy person/panel coverage. Real source errors/failed findings
    and full-film checks are never exempted."""
    files=pack.get('files',{});kinds={'story-source','story-reading','plan-2','audio-intent','source-performance-requirements'}
    if problem.get('code')=='UNREGISTERED ENTITY':return files.get(problem.get('about'),{}).get('kind') in kinds
    if problem.get('code')=='UNKNOWN RULE':
        # Exact canonical plan-compilation rule occurs on the registered
        # plan-2 artifact. It is not the legacy semantic coverage rule.
        who=problem.get('about','');return who.startswith('APC-01 on ') and files.get(who[len('APC-01 on '):],{}).get('kind')=='plan-2'
    return False

def bootstrap_reading_obligation(problem,pack,construction,inputs):
    """The exact trusted reading worker must be allowed to produce the
    reading it is about to independently verify. All bad/foreign existing
    readings and wrong source hashes remain owed. Full-film reconciliation
    never uses this pre-output exemption and retains the original finding."""
    if construction!='normalize-reading' or inputs is None:return False
    if problem.get('code')!='STORY NOT READ' or problem.get('about')!='story' or problem.get('detail')!='no list of what happens (reading-1, made from this story) is on record, so actions the plan drops would not be missed':return False
    return not any(isinstance(d,dict) and d.get('format')=='reading-1' for d in pack.get('story',[]))

def pre_retime_missing_timing(o,pre):
    """Only legacy original-plan metadata timing work not yet measured.
    Never suppress REVIEW, FAIL, no-checker/unknown-rule/entity problems,
    non-timing source obligations or any downstream evaluated artifact."""
    return bool(pre and o.get('state')==MISSING and o.get('role')=='plan' and o.get('artifact')==pre.get('original_plan') and o.get('kind')=='shot' and o.get('unit')=='item' and o.get('rule') in {'TL-03','TL-05','COV-07','timeline/TL-03','timeline/TL-05','coverage/COV-07'} and not o.get('gaps'))

def run_problems(m, project, root, policy, inputs=None, registry=None, witness=None, construction=None, direct_inputs=None, direct_guards=None, stage_id=None):
    """for studio/run.py: (what is still owed, in the form Manifest.problems uses, and the whole result).
    With `inputs` (what a stage is about to use): what is owed on those files, on every file they were made from however far back, and on whatever should have
    been made before them. What can only be judged on something made later is left for later: the film as a whole cannot be complete while it is being made.
    Without `inputs`, everything. One line for each rule and state. Anything that stops the check is itself a problem"""
    row = lambda code, about, detail, gate='coverage': dict(code=('COVERAGE ' + code).strip(), artifact=str(about), gate=gate, detail=str(detail)[:300])
    try:
        if registry is None:
            _REGISTRY[:] = _REGISTRY or [REG.Registry()]
            registry = _REGISTRY[0]
        pack = pack_from_run(m, project, root, direct_inputs=direct_inputs, direct_guards=direct_guards, construction=construction,stage_id=stage_id)
        from studio import native_asset_coverage as N,scene_production_roles as SRS
        scene=pack.get('native_role_selection',{})
        scene=scene if scene.get('format')==SRS.RULES else {}
        raw_global=findings_from_run(m,policy,witness)
        raw_findings,out_of_lane=SRS.split_findings(m,scene,raw_global)
        projection = N.project(m,project,root,policy,pack,raw_findings,registry,inputs=inputs,construction=construction,witness=witness,direct_inputs=direct_inputs,direct_guards=direct_guards)
        pack = projection['pack']
        from studio import chapter_scene_source_metadata as CSM
        chapter_scene_meta=CSM.witnesses(m,root,project,policy,registry,raw_findings,pack['files'],inputs=inputs)
        pack,chapter_scene_findings,chapter_scene_meta=CSM.project(pack,projection['findings'],chapter_scene_meta)
        from studio import typed_edit_coverage as TEC
        edit_pack,edit_rows,edit_audit=TEC.current(m,project,pack,policy,projection,raw_findings,registry,inputs)
        plan = generate({k: v for k, v in edit_pack.items() if k != 'found'}, registry)
        plan['problems'] += pack['found']
        from studio import native_motion_coverage as NM
        plan,ma,mc,mn=NM.current(m,project,pack,plan,registry,policy,projection['findings'])
        from studio import native_actor_coverage as NAC
        plan,aa,ac=NAC.current(m,project,pack,plan,registry,policy,projection['findings']);ma.update(aa);mc.update(ac)
        from studio import native_semantic_coverage as NSC
        plan,sa,sc=NSC.current(m,project,root,pack,plan,registry,policy,projection['findings'])
        from studio import native_final_coverage as NFC
        plan,fa,fc=NFC.current(m,project,root,pack,plan,registry,policy,projection['findings'])
        from studio import native_chapter_final_coverage as NCF
        plan,ca,cc=NCF.current(m,project,root,pack,plan,registry,policy,raw_findings,projection,inputs)
        # An exact independently replayed source wrapper was preserved by the
        # policy filter. Make that same raw row visible to reconciliation once,
        # never a forged per-panel witness; all raw policy rows stay in audit.
        reconcile_rows=list(chapter_scene_findings)+edit_rows
        for f in projection['policy_rows']:
            if f.get('key') in cc and f not in reconcile_rows:
                reconcile_rows.append(f)
        from studio import population_work_record as PW
        population_meta=PW.metadata_witnesses(m,root,project,policy,registry,raw_findings)
        from studio import panel_state_work_record as PS
        panel_state_meta=PS.metadata_witnesses(m,root,project,policy,registry,raw_findings)
        from studio import recurring_state_work_record as RS
        recurring_state_meta=RS.metadata_witnesses(m,root,project,policy,registry,raw_findings)
        reconcile_rows=[f for f in reconcile_rows if not any(f==x['raw'] for x in population_meta+panel_state_meta+recurring_state_meta)]
        result = reconcile(plan, optical_coverage_findings(pack,reconcile_rows), registry, m.trust, m.ledger(), native_sound=native_sound_projection(m,pack,policy),native_motion=(ma,mc),native_semantic=(sa,sc),native_final=(fa,fc),native_chapter=(ca,cc))
        if edit_audit:result['typed_edit_coverage']=edit_audit
        result['chapter_scene_source_metadata_identity']=chapter_scene_meta
        result['recurring_source_state_work_metadata_identity']=recurring_state_meta
        result['chapter_panel_state_work_metadata_identity']=panel_state_meta
        result['source_population_work_metadata_identity']=population_meta # raw evidence retained, no source obligations replaced
        result['native_physical_absent_scopes']=mn
        if scene:
            result['native_scene_out_of_lane_findings']=out_of_lane
            result['native_scene_unbound_findings']=[f for f in raw_findings if SRS.current_finding_artifact(m,f) is None]
            result['native_scene_global_composition_verified']=False # local coverage cannot prove whole-source delivery

        if 'native_final_nonobligations' in plan:result['native_final_nonobligations']=plan['native_final_nonobligations']
        if 'native_chapter_source_projection' in plan:result['native_chapter_source_projection']=plan['native_chapter_source_projection']
        if 'native_role_selection' in pack:result['native_role_selection']=pack['native_role_selection']
        result['native_policy_evidence'] = projection['policy_rows']
        result['native_policy_blockers'] = projection['policy_blockers']
        result['native_chapter_scope'] = projection.get('chapter_scope')
        result['native_future_policy_rows'] = projection.get('future_policy_rows',[])
        far = set(inputs or ()).union(*[m._all_upstream(i) for i in inputs or ()])
        reached = {one_role(m, i) for i in far if i in m.d['artifacts']} - {None}
    except (Exception, SystemExit) as x:
        return [row('', 'project', f'what is owed could not be worked out ({type(x).__name__}: {x})')], None
    last = max([ORDER[r] for r in reached], default=-1)
    due = lambda role: inputs is None or not role or role in reached or ORDER[role] < last
    # Only current exact approved source-only performance stage. It uses
    # the real typed source, normalized reader, plan and audio-intent gates
    # in the runner before its own independent replay. Legacy whole-film
    # per-panel/time/export registry obligations cannot be satisfied by this
    # source-only artifact. Keep them in result (including all failures),
    # and never defer on full-film, motion, picture or release work.
    ks={m.d['artifacts'][i]['kind'] for i in far if i in m.d['artifacts']}
    pre=pack.get('native_role_selection',{}).get('pre_retime')
    source_only=native_source_only_construction(construction,inputs,ks)
    pre=pre if pre and inputs is not None and pre['mode']==construction and not ks&{'motion','bake','rendered','film','video','soundtrack'} else None
    chapter_deferred=[d for o in result['obligations'] if (d:=NCF.defer_source_registry(o,result,projection,registry,raw_findings,construction=construction,inputs=inputs,far=far,kinds=ks))]
    result['native_chapter_local_registry_holds']=chapter_deferred
    chapter_deferred_ids={d['id'] for d in chapter_deferred}
    owing = [o for o in result['obligations'] if o['id'] not in chapter_deferred_ids and o['state'] not in (MET, EXCUSED) and (due(o['role']) or o['artifact'] in far) and not N.defer(o,projection) and not (source_only and o['state']!=FAILED and o.get('role') in ('story','plan','asset')) and not pre_retime_missing_timing(o,pre)]
    from studio import native_chapter_coverage as NC,native_chapter_scene_source_scope as CLS
    local=CLS.scope(m,project,root,pack,result['problems'],construction,inputs,direct_inputs,direct_guards,far)
    result['native_chapter_scene_source_alias']=local
    out = [row(p['code'], p['about'], p['detail']) for p in result['problems'] if due(p['role']) and not (local and local.get('authority')=='CURRENT_SOURCE_LOCAL_CHAPTER_ALIAS_ONLY_NOT_FILM_COVERAGE' and local.get('raw_problem')==p) and not NC.defer_problem(p,projection) and not N.defer_future_problem(p,projection) and not bootstrap_reading_obligation(p,pack,construction,inputs) and not (source_only and typed_current_source_artifact_finding(p,pack))]
    out += [row(p['code'],p.get('artifact','project'),p.get('detail',''),p.get('gate','coverage')) for p in projection['policy_blockers']]
    if scene and scene.get('scope') is None:
        out.extend(row('SCENE SCOPE HOLD',p['about'],p['detail']) for p in scene.get('problems',[]))
    elif scene.get('scope')=='whole-source':
        # Never certify the whole source by a local singleton plan/film.
        out.append(row('WHOLE SOURCE HOLD','whole-source-delivery','exact all-scene independent final composition and every requested rate remain mandatory'))

    groups = {}
    for o in owing:
        groups.setdefault((o['state'], o['rule'] or 'no rule for ' + o['kind'], o['artifact'] or 'project'), []).append(o)
    out += [row(state, where, f"{len(os)} owed: {', '.join(o['entity'] for o in os[:6])}{' and more' if len(os) > 6 else ''}. {'; '.join(os[0]['why'])}", rule) for (state, rule, where), os in groups.items()]
    if scene.get('scope')=='whole-source-construction' and inputs is not None:
        from studio import scene_global_frontier as GF
        frontier=GF.reconcile(m,project,root,policy,scene,registry,witness,raw_global,pack['files'])
        result['native_scene_global_frontier_reconciliation']=frontier
        singleton=GF.singleton_rows(m,scene,frontier,pack['files'],result['problems'])
        result['native_scene_false_singleton_diagnostics']=singleton
        for f in singleton:
            p=f['raw'];q=row(p['code'],p['about'],p['detail'])
            if q in out:out.remove(q)
        out+=frontier['problems']
    if result['verdict'] != 'PASS' and not out and inputs is None:
        out.append(row('', 'project', f"verdict {result['verdict']}"))
    return out, result


def printable(result):
    """a result with its sets as ranges, for JSON"""
    return dict(result, obligations=[dict(o, units=packed(o['units'], o['unit'])) for o in result['obligations']])
