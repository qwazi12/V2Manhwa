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
    parts      parts-2 records: the only source for whether something is hidden or out of the picture
    waivers    NOT APPLICABLE and the other excuses, signed: see judge_waiver
    artifacts  {part: file id}   the files the parts above were read from
    files      {file id: {version, fingerprint, sha256}}  every file evidence may be measured on, as it is NOW

An entity is {id, kind}. Its time is `t` [from, to) in seconds or `i` [first, last] in samples. Kinds are registry.KINDS. Ids made here:
actor/part ("a/Lknee"), shot/aspect ("s1/lens"), one|other for a relationship ("a|b"), none:kind for a kind the project never mentions.

UNITS. A rule that judges pictures is owed on film frames, any other timed rule on samples of the movement, everything else on the entity
itself (unit "item", whose one unit is the entity's id). A finding names the exact units it judged: [0, 1, 2] is three units, [[0, 2]] is a range.
Ranges of film frames leave out their end, as an export does: [[0, 2]] is frames 0 and 1.
Missing, extra and duplicate units are reported apart. An extra unit blocks: a check that judged moments that are not owed ran on another clock.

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
VERSION = 'obligations-2'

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
ONCE = {'beat', 'panel', 'material', 'asset', 'cut', 'transition', 'shot', 'key-pose', 'breakdown', 'export'}     # owed once, not at every moment
PICTURE = {'image', 'frame', 'layer', 'film', 'parts-2', 'picture', 'mask', 'render', 'landmarks', 'exposure sheet'}   # a rule with one of these inputs judges pictures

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
TELLING = ('beats', 'panels', 'shots', 'events', 'poses', 'relations', 'transitions')     # what happens and what is drawn. What people say is left out: they may speak of rain on a dry day
WILD = re.compile(r'[*?%]|^(all|any|every|everything|everyone|project|whole|film)$', re.I)

REGISTRY = [dict(id=id, family='obligations', purpose=purpose, applies_to=['studio'], inputs=['plan', 'movement', 'findings'], unit='unit', tolerance='exact',
                 tolerance_source='FOUNDATION.md, Findings', department='studio', severity='block', controls=controls.split(), faults=faults.split(), checker='studio/obligations.py:' + func)
            for id, purpose, func, controls, faults in [
    ('OBL-01', 'everything in the project is known, timed and of a known kind', 'generate', 'f1:GEN-P1 f1:GEN-P2', 'f1:GEN-N1 f1:GEN-N2 f1:GEN-N3 f1:GEN-N4 f1:GEN-N5'),
    ('OBL-02', 'every obligation is met by fresh, measured, complete evidence', 'reconcile', 'f1:COV-P1 f1:COV-P2', 'f1:COV-N1 f1:COV-N2 f1:COV-N3 f1:COV-N4 f1:COV-N5 f1:COV-N6 f1:COV-N7 f1:COV-N8'),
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


def problem(code, about, detail):
    return dict(code=code, about=str(about), detail=str(detail)[:300])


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
        if numbers != list(range(M.n)):
            at = next(k for k, v in enumerate(numbers) if v != k)
            bad.append(problem('MISSING SAMPLES', 'movement', f'samples count 0, 1, 2 and so on; the one in place {at} says {numbers[at]!r}'))
            M.n = max([M.n] + [v + 1 for v in numbers if is_index(v)])                   # what is missing is still owed
        if mv.get('samples_n') != len(rows):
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


KNOWN_PLAN = {'beats', 'panels', 'dialogue', 'narration', 'cast', 'shots', 'states', 'events', 'forces', 'contacts', 'relations', 'poses', 'transitions', 'entities',
              'source_cast', 'anchors', 'name', 'title', 'about', 'format', 'fps', 'seconds', 'version', 'notes'}
KNOWN_PACK = {'name', 'plan', 'movement', 'world', 'assets', 'layers', 'exposures', 'sound', 'export', 'parts', 'waivers', 'artifacts', 'files'}


def generate(pack, registry=None):
    """OBL-01: the obligations of a project. Returns {name, entities, obligations, problems, files, seen, waivers}"""
    registry = registry or REG.Registry()
    bad = []
    pack = pack if isinstance(pack, dict) else {}
    plan = {str(k).lower(): v for k, v in (pack.get('plan') or {}).items()}
    for part, known in ((pack, KNOWN_PACK), (plan, KNOWN_PLAN)):
        for k in sorted(set(part) - known):
            if part[k]:
                bad.append(problem('UNREAD PART', k, 'the project has a part this module does not read, so nothing in it would be checked'))
    if not any(pack.get(k) for k in KNOWN_PACK - {'name', 'parts', 'waivers', 'artifacts', 'files'}):
        bad.append(problem('EMPTY PROJECT', pack.get('name') or 'project', 'there is nothing in it. Nothing to check is not a pass'))
        return dict(name=pack.get('name'), entities=[], obligations=[], problems=bad, files={}, seen={}, waivers=listed(pack.get('waivers')))
    M = read_movement(pack.get('movement'), bad)
    E = Entities(M, bad)
    shots = plan['shots'] = rows_of(plan.get('shots'))
    add_camera(E, shots)
    add_story(E, plan, shots)
    people = add_people(E, plan, pack)
    add_things(E, plan, pack)
    add_relations(E, plan, pack, people)
    frames = add_edit(E, plan, pack)
    check_names(E, plan, people)
    for kind in sorted(REG.ALL_KINDS - {k for _, k in E.d}):
        E.add('none:' + kind, kind, said=mentions(plan, pack.get('world') or {}, kind), source='studio', why=f'nothing in the project mentions any {kind}: either it is missing, or a not-applicable waiver on none:{kind} says why there is none')
    files = pack.get('files') or {}
    movement = (pack.get('artifacts') or {}).get('movement')
    obligations = [o for e in E.d.values() for o in owed(e, registry, frames, movement)]
    return dict(name=pack.get('name'), entities=list(E.d.values()), obligations=obligations, problems=bad, files=files, seen=read_visibility(pack.get('parts'), files.get(movement), bad), waivers=listed(pack.get('waivers')))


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


def add_people(E, plan, pack):
    """everybody the plan, the states, the world or the movement names. Returns {actor: samples they are there}"""
    M, cast = E.M, {}
    for r in rows_of(plan.get('cast')):
        cast.setdefault(str(r.get('id')), {}).update(r, why='the cast lists them' + (f" ({r['role']})" if r.get('role') else ''))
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
    for r in E.M.objects:
        E.add(r.get('id'), 'environment' if r.get('static') else 'prop', source='movement')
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


def owed(entity, registry, frames, movement):
    """one obligation for every rule that applies to this kind of thing; one with no rule when none does"""
    out, nothing = [], entity['id'].startswith('none:')
    for rule in [None] if nothing else registry.for_kind(entity['kind']) or [None]:
        picture = entity['kind'] == 'frame' or bool(rule and judges_pictures(rule))
        name = rule['id'] if rule else None
        gaps = list(registry.gaps.get(name, [])) if rule else ['NOT MENTIONED: ' + entity['why']] if nothing else [f"NO CHECKER: no rule in the registry applies to {entity['kind']}"]
        reason = entity['why']
        if entity['kind'] in ONCE:
            unit, units = 'item', {entity['id']}
        elif picture:
            unit = 'frame'
            units = {n for n, i in frames.items() if i is None or i in entity['on']}
        else:
            unit, units = 'sample', set(entity['on'])
        if not units:
            gaps.append(f"NO TIME: it has no {unit} to be judged on")
        out.append(dict(id=f"{name or 'NO-RULE'} @ {entity['kind']}:{entity['id']}", rule=name, entity=entity['id'], kind=entity['kind'], unit=unit, units=units, required=len(units),
                        applies='nothing can judge this yet' if rule is None else f"{name} applies to every {entity['kind']}",
                        reason=reason, picture=picture, gaps=gaps, artifact=movement if unit == 'sample' else None))     # a rule about the movement is answered on this movement and no other
    return out


# ---- what the pictures say can be seen

def read_visibility(records, movement, bad):
    """{(name, film frame): (state, occluders)} from the `expected` side of parts-2: worked out from plan and camera, not typed in as an excuse"""
    seen = {}
    for r in rows_of(records):
        frame, bound = r.get('frame'), r.get('bound_to')
        expected = r.get('expected')
        if r.get('format') != 'parts-2' or not is_index(frame) or not isinstance(bound, dict) or not isinstance(expected, dict) or expected.get('source') != 'plan+projection':
            bad.append(problem('BAD PICTURE RECORD', frame, 'it is not a parts-2 record with a frame, what it is bound to, and expected parts from plan+projection'))
            continue
        said = bound.get('motion')
        said = said.get('sha256') if isinstance(said, dict) else said
        if not movement or said != movement['sha256']:
            bad.append(problem('STALE PICTURE RECORD', frame, 'it was worked out from another version of the movement'))
            continue
        observed = r.get('observed') if isinstance(r.get('observed'), dict) else {}
        spotted = {str(q.get('id')) for q in rows_of(observed.get('parts')) if q.get('visible')}       # what an observer did see is not hidden and not outside, whatever was expected
        whole = {}
        for q in rows_of(expected.get('parts')):
            row = ('visible', set()) if str(q.get('id')) in spotted else (q.get('state'), set(listed(q.get('occluded_by'))))
            for name in {str(q.get('id')), f"{q.get('actor')}/{q.get('name')}", f"{q.get('actor')}/{q.get('side') or ''}{q.get('name')}"}:
                seen[name, frame] = row
            whole.setdefault(q.get('actor'), []).append(row)
        for who, rows in whole.items():                 # a whole person is out, or hidden, only when every part of them is
            states = {a for a, _ in rows}
            seen[str(who), frame] = (states.pop() if len(states) == 1 else 'partial', set.intersection(*[b for _, b in rows]))
    return seen


# ---- signatures

SCOPE = ('rule', 'entity', 'unit', 'units')             # what a decision is limited to, spelled out in what is signed
SIGNED = (*SCOPE, 'key', 'verdict', 'shot', 'frames', 'expected', 'observed', 'evidence',                        # everything in a review that is acted on or read
          'id', 'type', 'reason', 'occluded_by', 'artifact', 'version', 'fingerprint', 'sha256')                 # and in an excuse. Fields the runner adds later are not part of it


def signed_facts(record, action, project, stamp):
    """what a person signs: every field of SIGNED (as a digest) and, in clear, the file, version, rule, entity and units it is limited to"""
    body = {k: record[k] for k in SIGNED if k in record}
    e = record.get('evidence') if isinstance(record.get('evidence'), dict) else record
    return dict(ns=SG.NS, action='coverage-' + action, project=project or '', artifact=e.get('artifact'), sha256=e.get('sha256'), record=SG.digest(body), **{k: record.get(k) for k in SCOPE},
                signer=stamp.get('by'), key_id=stamp.get('key_id'), event=stamp.get('event'), time=stamp.get('time'))


def sign(record, action, project, signer):
    """the record with a person's signature. action: 'review' for a finding, 'excuse' for a waiver. signer: signer.Signer"""
    stamp = dict(by=signer.principal, key_id=signer.id, event=uuid.uuid4().hex, time=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
    return dict(record, signed=dict(stamp, sig=signer.sign(SG.canon(signed_facts(record, action, project, stamp)))))


def signed_ok(record, action, project, trust):
    """'' if an enrolled reviewer (or the owner) signed exactly this record, else why it does not count"""
    stamp = record.get('signed')
    if not isinstance(stamp, dict) or not stamp.get('sig'):
        return 'it is not signed: a typed name is not a decision'
    try:
        SG.verify(signed_facts(record, action, project, stamp), stamp['sig'], trust or SG.TRUST, 'reviewer')
        return ''
    except (SG.Refused, TypeError, ValueError) as x:
        return f'its signature does not count: {x}'


# ---- waivers

def judge_waiver(w, plan, trust=None):
    """OBL-03. {id, type, entity, rule, unit, units, reason, artifact, version, fingerprint, sha256, signed}: (obligations it excuses, units, '') or ([], set(), why it is refused).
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
        need = 'occluded' if kind == 'occlusion' else 'out'
        states = {u: plan['seen'].get((entity, u), ('not recorded', set())) for u in units}
        shown = {u for u, (state, front) in states.items() if state != need or (need == 'occluded' and w['occluded_by'] not in front)}
        if shown:
            return no(f"the picture records do not say it is {need}{' behind ' + str(w['occluded_by']) if need == 'occluded' else ''} on frames {packed(shown, 'frame')[:3]}")
    outside = units - set.union(*[o['units'] for o in hits])
    if outside:
        return no(f'its range runs outside what is owed ({packed(outside, w.get('unit'))[:3]})')
    why = signed_ok(w, 'excuse', plan['name'], trust)
    return no(why) if why else (hits, units, '')


def apply_waivers(plan, trust=None):
    """({obligation id: excused units}, accepted, refused)"""
    excused, accepted, refused = {}, [], []
    for n, w in enumerate(plan['waivers']):
        name = (w.get('id') if isinstance(w, dict) else None) or f'waiver {n + 1}'
        hits, units, why = judge_waiver(w, plan, trust)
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


def finding_key(rule, entity, unit_id, artifact, version, fingerprint, sha256, rule_version, checker_version):
    """the key of FOUNDATION.md 2.1, item 4. unit_id is any short name that tells this finding from the others of that rule and entity"""
    return '|'.join(str(x) for x in (rule, entity, unit_id, artifact, version, fingerprint, sha256, rule_version, checker_version))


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
    return ''


def reconcile(plan, findings, registry=None, trust=None):
    """OBL-02: hold findings to the obligations of generate(). Every obligation comes back with a state, its units and the reasons"""
    registry = registry or REG.Registry()
    excused, accepted, refused = apply_waivers(plan, trust)
    problems = list(plan['problems']) + refused
    ids = {e['id'] for e in plan['entities']}
    owes = {(o['rule'], o['entity']) for o in plan['obligations']}
    given, faults, waiting, keys = {}, [], 0, {}
    for f in listed(findings):
        if not isinstance(f, dict) or str(f.get('verdict')) not in VERDICTS or not isinstance(f.get('rule'), str) or not isinstance(f.get('entity') or '', str):
            problems.append(problem('UNREADABLE FINDING', str(f)[:60], 'it is not a record with one rule, one entity, and a verdict of PASS, FAIL or NEEDS REVIEW'))
            continue
        said, who, label = f['verdict'], f.get('entity'), f"{f.get('rule')} on {f.get('entity')}"
        rule = registry.qualify(f.get('rule'), f.get('gate'))
        if rule is None:
            problems.append(problem('UNKNOWN RULE', label, 'it is not in the registry, or two rules share that name and the gate is not given'))
        elif not who:                                   # findings from before the contract do not say whom they judged: a fault still counts, a pass proves nothing
            label = f"{rule} {f.get('shot') or ''}: {str(f.get('observed'))[:120]}"
        elif who not in ids and swapped(who) not in ids:
            problems.append(problem('UNREGISTERED ENTITY', who, f'{rule} judged something the project does not have'))
        elif (rule, who) in owes or (rule, swapped(who)) in owes:
            f = dict(f, evidence=f['evidence'] if isinstance(f.get('evidence'), dict) else {})
            f['is'], wrong = read_key(f)
            if not wrong and f.get('key') and str(f['key']) in keys:
                problems.append(problem('DUPLICATE KEY', f['key'][:80], 'the same finding is given twice, so what it covers cannot be trusted'))
                wrong = 'its key is used twice'
                keys[str(f['key'])]['wrong'] = wrong
            if not wrong and f['evidence'].get('kind') == 'reviewed':
                wrong = signed_ok(f, 'review', plan['name'], trust)
            f['wrong'] = wrong
            keys.setdefault(str(f.get('key')), f)
            given.setdefault((rule, who if (rule, who) in owes else swapped(who)), []).append(f)
            continue
        faults += [label] if said == 'FAIL' else []
        waiting += said == 'NEEDS REVIEW'
    if faults:
        problems.append(problem('FAULT WITH NO OBLIGATION', faults[0], f'{len(faults)} failing finding(s) that name no obligation of this project; they still fail it'))
    if waiting:
        problems.append(problem('OPEN FINDING', 'findings', f'{waiting} finding(s) are waiting for a person and name no obligation'))
    rows = [settle(o, given.get((o['rule'], o['entity']), []), excused.get(o['id'], set()), registry.by_id.get(o['rule']), plan['files']) for o in plan['obligations']]
    counts = {s: sum(1 for r in rows if r['state'] == s) for s in (MET, FAILED, REVIEW, MISSING, EXCUSED)}
    if rows and not counts[MET]:
        problems.append(problem('NOTHING MEASURED', plan['name'] or 'project', 'not one obligation was met by a measurement'))
    clear = bool(rows) and not problems and counts[MET] + counts[EXCUSED] == len(rows)
    verdict = 'FAIL' if counts[FAILED] or faults else 'PASS' if clear else 'NEEDS REVIEW'
    return dict(project=plan['name'], verdict=verdict, counts=counts, total=len(rows), problems=problems, waivers=accepted, obligations=rows)


def settle(o, findings, excused, rule, files):
    """the state of one obligation, with the units judged, missing, extra and given twice"""
    got, extra, twice, why = set(), set(), set(), list(o['gaps'])
    failed = waiting = False
    looked = 0
    for f in findings:
        stale = not_current(f, o, rule, files)
        if f['verdict'] == 'FAIL':
            failed = True                               # a fault is never argued away, not even by age: judge it again and it clears itself
            why.append(f"FAIL{' (' + stale + ')' if stale else ''}: {str(f.get('observed'))[:160]}")
            continue
        if stale or f['wrong']:
            why.append(stale or f['wrong'])
            continue
        looked += 1
        if f['verdict'] == 'NEEDS REVIEW':
            waiting = True
            why.append(f"a person has to decide: {str(f.get('observed'))[:160]}")
            continue
        kind = f['evidence'].get('kind')
        if not isinstance(kind, str) or kind not in COUNTS:
            why.append(f'evidence is {kind}: a stand-in or a claim cannot meet it' if kind in WEAK else f'evidence {kind!r} is not a kind of evidence')
        elif not str(f['evidence'].get('source') or '').strip():
            why.append('it does not say where what it expected came from')
        elif str(f.get('unit') or '') not in (o['unit'], o['unit'] + 's'):
            why.append(f"it counts {f.get('unit') or 'nothing'}, this is owed by the {o['unit']}")
        else:
            units, again, unreadable = read_units(f.get('units'), o['unit'])
            if unreadable:
                why.append(unreadable)
            twice |= again | (got & units)
            extra |= units - o['units']
            got |= units & o['units']
    missing = o['units'] - got - excused
    if extra:
        why.append(f"extra {o['unit']}s, not owed: {packed(extra, o['unit'])[:6]}")
    if missing and (got or excused or extra):
        why.append(f"missing {o['unit']}s: {packed(missing, o['unit'])[:6]}")
    if missing and not findings and not o['gaps']:
        why.append('nothing judged it')
    if failed:
        state = FAILED
    elif missing or not o['units']:
        state = REVIEW if looked else MISSING
    elif waiting or extra:
        state = REVIEW
    elif not got:
        state = EXCUSED
    else:
        state = REVIEW if o['gaps'] else MET
    return dict(o, state=state, judged=len(got), excused=len(excused), missing=packed(missing, o['unit']), extra=packed(extra, o['unit']), duplicate=packed(twice, o['unit']), why=list(dict.fromkeys(why)))


def check(pack, findings, registry=None, trust=None):
    """what a project still owes. The obligations are worked out again here, so nobody can hand in a shorter list"""
    registry = registry or REG.Registry()
    return reconcile(generate(pack, registry), findings, registry, trust)


# ---- the runner's own record

PLAN_NAMES = ('SHOTS', 'STATES', 'EVENTS', 'SOURCE_CAST', 'BEATS', 'PANELS', 'DIALOGUE', 'NARRATION', 'CAST', 'FORCES', 'CONTACTS', 'RELATIONS', 'POSES', 'TRANSITIONS', 'ENTITIES')
PART_OF = {'bake': 'movement', 'world': 'world'}        # artifact kind -> the part of the pack that file is
OF_THE_MOVEMENT = {'NO MOVEMENT', 'UNKNOWN FORMAT', 'EMPTY MOVEMENT', 'OLD FORMAT', 'BAD TIMES', 'MISSING SAMPLES', 'BAD PRESENCE', 'NOT IN THE MOVEMENT', 'NEVER THERE',
                   'BAD CONTACT', 'UNREGISTERED ENTITY', 'UNREAD PART', 'UNKNOWN BODY', 'DUPLICATE KEY', 'FAULT WITH NO OBLIGATION', 'OPEN FINDING', 'WAIVER REFUSED', 'STALE PICTURE RECORD', 'BAD PICTURE RECORD'}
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
    """{id: {version, fingerprint, sha256}} of every file on the record, with the bytes read from disk and the fingerprint worked out again
    from the parents as they are now: a parent that moved on makes everything below it another file"""
    from manifest import fingerprint, sha
    now, A = {}, m.d['artifacts']

    def look(i, path=()):
        if i in now or i not in A or i in path or not m.file(i).is_file():
            return now.get(i)
        a, parents = A[i], []
        for p in a['parents']:
            up = look(p['id'], path + (i,))
            parents.append(dict(id=p['id'], fp=up['fingerprint'] if up else 'gone', version=up['version'] if up else 'gone'))
        h = sha(m.file(i))
        now[i] = dict(version=a['version'], sha256=h, fingerprint=fingerprint(a['kind'], h, parents, a.get('shot'), a.get('frames'), a.get('draft')))
        return now[i]
    for i in A:
        look(i)
    return now


def pack_from_run(m, project, root):
    """the evidence pack of a run: m is the runner's Manifest, project the project file as a dict, root the tools folder.
    project['coverage'], if given, is a JSON file with the parts no artifact holds: assets, layers, exposures, sound, export, waivers.
    Picture records are taken only from registered files, never from that JSON."""
    from manifest import sha
    pack = dict(name=project.get('name'), artifacts={}, files=files_now(m), assets=[], parts=[])
    parts = {}
    for i in pack['files']:
        kind = m.d['artifacts'][i]['kind']
        if i.startswith('src:'):
            continue
        pack['assets'].append(dict(id=i))
        if kind in PART_OF:
            parts.setdefault(PART_OF[kind], []).append(i)
        elif m.file(i).suffix == '.json':
            held = json.loads(m.file(i).read_text())
            pack['parts'] += [r for r in (held if isinstance(held, list) else [held]) if isinstance(r, dict) and r.get('format') == 'parts-2']
    for part, found in parts.items():
        if len(found) > 1:
            pack['more than one ' + part] = found           # generate() reports it: which one is the film is not known
            continue
        pack[part] = json.loads(m.file(found[0]).read_text())
        pack['artifacts'][part] = found[0]
    if project.get('plan'):
        path = (Path(root) / project['plan']).resolve()
        pack['plan'] = read_plan(path)
        on_record = next((i for i in pack['files'] if m.file(i).resolve() == path), None)
        pack['artifacts']['plan'] = on_record or 'plan'
        if not on_record:                                   # a plan the runner does not register has no version of its own
            pack['files']['plan'] = dict(version=0, fingerprint=sha(path), sha256=sha(path))
    if project.get('coverage'):
        for k, v in json.loads((Path(root) / project['coverage']).read_text()).items():
            if k == 'assets':
                pack['assets'] += rows_of(v)
            else:
                pack[k if k in EXTRA else 'coverage file: ' + k] = v
    return pack


def findings_from_run(m, policy):
    """every line of evidence of the verdicts that stand now, with the gate that said it"""
    out = []
    for i, a in m.d['artifacts'].items():
        for gate, version in (policy['gates'].get(a['kind']) or {}).items():
            v = m.verdict(i, gate, version)
            out += [dict(line, gate=gate) for line in v['evidence']] if v else []
    return out


_REGISTRY = []


def run_problems(m, project, root, policy, inputs=None, registry=None):
    """for studio/run.py: (what is still owed, in the form Manifest.problems uses, and the whole result).
    With `inputs` (the artifacts a stage is about to use) only what is owed on those files is returned: the film as a whole cannot be complete
    while it is being made. Without it, everything. One line for each rule and state. Anything that stops the check is itself a problem"""
    row = lambda code, about, detail, gate='coverage': dict(code=('COVERAGE ' + code).strip(), artifact=str(about), gate=gate, detail=str(detail)[:300])
    try:
        if registry is None:
            _REGISTRY[:] = _REGISTRY or [REG.Registry()]
            registry = _REGISTRY[0]
        pack = pack_from_run(m, project, root)
        movement = pack['artifacts'].get('movement')
        if inputs is not None and movement not in inputs and not set(pack.get('more than one movement', [])) & set(inputs):
            return [], None
        result = check(pack, findings_from_run(m, policy), registry, m.trust)
    except (Exception, SystemExit) as x:
        return [row('', 'project', f'what is owed could not be worked out ({type(x).__name__}: {x})')], None
    owing = [o for o in result['obligations'] if o['state'] not in (MET, EXCUSED) and (inputs is None or o['artifact'] in inputs)]
    about = [p for p in result['problems'] if inputs is None or p['code'] in OF_THE_MOVEMENT]
    out = [row(p['code'], p['about'], p['detail']) for p in about]
    groups = {}
    for o in owing:
        groups.setdefault((o['state'], o['rule'] or 'no rule for ' + o['kind'], o['artifact'] or 'project'), []).append(o)
    out += [row(state, where, f"{len(os)} owed: {', '.join(o['entity'] for o in os[:6])}{' and more' if len(os) > 6 else ''}. {'; '.join(os[0]['why'])}", rule) for (state, rule, where), os in groups.items()]
    if result['verdict'] != 'PASS' and not out and inputs is None:
        out.append(row('', 'project', f"verdict {result['verdict']}"))
    return out, result


def printable(result):
    """a result with its sets as ranges, for JSON"""
    return dict(result, obligations=[dict(o, units=packed(o['units'], o['unit'])) for o in result['obligations']])
