"""PLAN-2: the shape of a complete shot plan, the small state machine that says what a body can do next, and the gate that judges a plan.

  check(plan) -> findings          verdict(findings) -> PASS | NEEDS REVIEW | FAIL
  python3 plan/schema.py PLAN.json              exit 1 on FAIL, 3 on NEEDS REVIEW, 0 on PASS

Nothing about any story is in this file. What a verb needs, does, touches and takes is in actions.json; framing rules are in camera.json.
The gate judges the PLAN: it measures what the plan file says against the source and against itself. It says nothing about movement or
pictures, which do not exist yet. Contacts in a plan are claims for later gates to measure.

PROVENANCE (prov) is on every decision, one of
  {kind: 'source', unit, span: [a, b], quote}      the words, exactly as they stand in that unit of the source
  {kind: 'inferred', from: [unit or entity or action ids], why}
  {kind: 'designed', why}                          our own choice. A person, a prop or a place cannot be this
  {kind: 'unknown', why}                           said, not filled in
RELATIONS an action has to another (to), instead of a time. s start, e end, c the moment its effect lands
  after    s >= e(to)                  once     s >= c(to)         during   s(to) <= s < e(to)       with   both start together
  before   e == s(to), or e == c(to) when at='effect'              answers  s(to)+reaction <= s <= e(to)+answer
The plan's clock runs at 24 samples a second, so frame n is sample n; frame ranges [a, b] leave b out. A movement at another rate converts by fractions.
Who a shot is about and who it leaves out are framing wishes. Whether a body is seen is measured later from the camera, never taken from here.
Frames exist only in timing, shots, contacts, holds and sounds. The solver writes them and they are checked here against the relations."""
import copy, hashlib, json, math, re, sys
from pathlib import Path
try:from . import passive_placement as PS, reaction_source as RS, source_population as POP
except ImportError:import passive_placement as PS, reaction_source as RS, source_population as POP

HERE = Path(__file__).resolve().parent
FORMAT = 'plan-2'; RULES = VERSION = 'pln-3'; FPS = 24
LIB = json.loads((HERE / 'actions.json').read_text(encoding='utf-8'))
LEX = json.loads((HERE / 'lexicon.json').read_text(encoding='utf-8'))
CAM = json.loads((HERE / 'camera.json').read_text(encoding='utf-8'))
ACTIONS = LIB['actions']
LIMIT = {k: v['value'] for k, v in LIB['limits'].items()}
REACTION = round(LIMIT['reaction_s'] * FPS); ANSWER = round(LIMIT['answer_s'] * FPS)
SIZES = CAM['size_order']; ANGLES = tuple(CAM['angles'])
MOVES = ('static', 'dolly in', 'dolly out', 'boom', 'truck', 'tilt', 'pan', 'zoom', 'tracking')
RELATIONS = ('after', 'once', 'during', 'with', 'before', 'answers')
PLAIN = ('a', 'an', 'the', 'and', 'but', 'then')          # the only words of a source that may be left without a place in the reading: they carry no event, person, number, time or place
HOW = set('plain unresolved fact named trait owner count picked verb join manner actor target recipient back_onto affects target_part own_hand expression words record corroboration placement'.split())
WHY_UNREAD = ('unread', 'ambiguous', 'unknown'); REASON = dict(unread='unsupported', ambiguous='ambiguous', unknown='ambiguous')
PRESENCE = ('present', 'absent')          # existence only; what is seen is worked out from the camera, later
ROLES = ('told', 'connecting', 'consequence', 'reaction', 'closing')
MODES = ('plant', 'slide', 'grip', 'touch', 'rest')
PROV = ('source', 'inferred', 'designed', 'unknown')
LEVELS = ('lead', 'side', 'background')
POSTURES = ('standing', 'moving', 'sitting', 'crouching', 'kneeling', 'lying', 'thrown', 'carried')
BALANCE = ('steady', 'off', 'falling', 'held')
HANDS = ('Rhand', 'Lhand')
SIDED = ('clavicle', 'shoulder', 'elbow', 'wrist', 'hand', 'hip', 'knee', 'ankle', 'heel', 'ball', 'toe', 'index1', 'thumb1')
PART = dict(hands=HANDS, feet=('Lball', 'Rball'), knees=('Lknee', 'Rknee'), body=('pelvis',))


def canon(o): return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
def sha(o): return hashlib.sha256(canon(o).encode()).hexdigest()
def library_sha(): return dict(actions=sha(LIB), lexicon=sha(LEX), camera=sha(CAM))
def seal(plan):
    """the plan with its own hash; a plan changed afterwards no longer matches it"""
    plan['plan_sha256'] = sha({k: v for k, v in plan.items() if k != 'plan_sha256'})
    return plan


# ------------------------------------------------------------------ what bodies and things can do
def person(surface, present=True, posture='standing'):
    return dict(present=present, conscious=True, posture=posture, balance='steady', support=surface if present else None, moving=None,
                near=None, hands=dict.fromkeys(HANDS), held_by={}, eyes='open', attention=None, expression='at rest')
def thing(at): return dict(held_by=None, at=at, by=None, motion='still', condition='whole')          # by: whose feet it lies at


class Sim:
    """People, things and the weather, changed only by actions. The planner builds with it and the gate replays with it."""
    def __init__(self, opening, placement_events=()):
        self.placement_events = set(placement_events)
        s = copy.deepcopy(opening)
        self.people, self.things, self.world = s['people'], s['things'], s['world']

    def snapshot(self): return copy.deepcopy(dict(people=self.people, things=self.things, world=self.world))
    def holds(self, who, what): return what is not None and what in self.people[who]['hands'].values()
    @property
    def ground(self): return self.world['ground']

    def free_hand(self, who):
        """a hand that holds nothing; one that nobody else is gripping comes first"""
        c = self.people[who]; free = [h for h in HANDS if c['hands'][h] is None]
        gripped = {p[0] for p in c['held_by'].values() if p and p[0] in 'LR'}
        return sorted(free, key=lambda h: (h[0] in gripped, HANDS.index(h)))[0] if free else None

    def lacks(self, a):
        """the preconditions of action a that do not hold now"""
        if a['actor'] not in self.people or a['verb'] not in ACTIONS: return []
        return [p for p in ACTIONS[a['verb']]['pre'] if not self._ok(p, a)]

    def _ok(self, p, a):
        who, t = a['actor'], a.get('target'); c = self.people[who]; other = self.people.get(t); obj = self.things.get(t)
        if p == 'conscious': return c['conscious'] and c['present']
        if p == 'steady': return c['balance'] == 'steady'
        if p == 'off_balance': return c['balance'] == 'off'
        if p == 'upright': return c['posture'] in ('standing', 'moving')
        if p == 'ground_under': return c['support'] is not None and c['support'] not in self.people
        if p == 'hand_free': return self.free_hand(who) is not None or self.holds(who, t)
        if p == 'held_by_target': return t in c['held_by']
        if p == 'holds_target':
            h=a.get('hand') or {'left':'Lhand','right':'Rhand','both':'both'}.get(a.get('own_hand'))
            if h in HANDS:return c['hands'][h]==t
            if h=='both':return all(c['hands'][side]==t for side in HANDS)
            return self.holds(who,t)
        if p == 'near_target':
            if other is not None: return c['near'] == t or other['near'] == who or self.holds(who, t) or t in c['held_by']
            if obj is not None: return c['near'] == t or self.holds(who, t) or who in (obj['at'], obj['by']) or c['near'] is not None and c['near'] in (obj['at'], obj['held_by'], obj['by'])
            return True
        raise KeyError(p)

    def _let_go(self, who, what):
        hands = self.people[who]['hands']
        for h in HANDS:
            if hands[h] == what: hands[h] = None
        if what in self.people:
            o = self.people[what]; o['held_by'].pop(who, None)
            if o['support'] == who: o.update(support=None, balance='falling', posture='thrown')
        elif what in self.things and self.things[what]['held_by'] == who: self.things[what]['held_by'] = None

    def _hold(self, who, what, a):
        c = self.people[who]
        named=a.get('hand') or {'left':'Lhand','right':'Rhand','both':'both'}.get(a.get('own_hand'))
        if what in self.things:
            required=list(HANDS) if named=='both' else [named] if named in HANDS else []
            if any(c['hands'][h] not in (None,what) for h in required) or not required and not self.holds(who,what) and self.free_hand(who) is None:return
            # No invisible switch from an established hand to another one.
            existing=[h for h in HANDS if c['hands'][h]==what]
            if existing and required and not set(required)<=set(existing):return
            if self.things[what]['held_by'] not in (None,who):self._let_go(self.things[what]['held_by'],what)
        if not self.holds(who, what):
            both=named=='both' or what not in self.things and any(k['part']=='hands' for k in ACTIONS[a['verb']]['contacts'])
            first=named if named in HANDS else self.free_hand(who)
            for h in HANDS:
                if c['hands'][h] is None and (h==first or both):c['hands'][h]=what
        c['near'] = what
        if what in self.things:
            prior=self.things[what]['at']
            # Grip a supported named prop without claiming it was lifted.
            # Lift/take explicitly move it into hand ownership.
            keep_support=a['verb']=='grip' and prior in self.things and prior!=what
            self.things[what].update(held_by=who,at=prior if keep_support else who,motion='still')
        elif what in self.people:
            o = self.people[what]; part = a.get('target_part') or ACTIONS[a['verb']].get('default_part', 'chest'); o['near'] = who
            o['held_by'].setdefault(who, 'R' + part if part in SIDED else part)          # which side the words do not say: the right, and the movement stage may mirror it
            if o['balance'] == 'falling': o.update(balance='held', support=who, posture='carried')

    def apply(self, a):
        for e in ACTIONS[a['verb']]['effects']: getattr(self, '_do_' + e)(a, self.people.get(a['actor']), a.get('target'))
        c = self.people.get(a['actor'])
        if c is not None and a.get('expression'): c['expression'] = a['expression']

    # ---- one method for each effect named in actions.json: a the action, c its actor's state (None for a thing or the weather), t its target
    def _travel(self, a, c, t, how):
        for o in self.people.values():
            if o['near'] == a['actor']: o['near'] = None
        if a.get('arrives'): c.update(moving=None, posture='standing', near=t)
        else: c.update(moving=how, posture='moving', near=None)
    def _do_go(self, a, c, t): self._travel(a, c, t, 'walk')
    def _do_go_fast(self, a, c, t): self._travel(a, c, t, 'run')
    def _do_stop_travel(self, a, c, t): c.update(moving=None, posture='standing' if c['posture'] == 'moving' else c['posture'])
    def _do_appear(self, a, c, t): c.update(present=True, support=self.ground, posture='standing')
    def _do_vanish(self, a, c, t): c.update(present=False, support=None, moving=None, near=None, posture='standing')
    def _do_lose_balance(self, a, c, t): c.update(balance='off', moving=None, posture='moving')
    def _do_go_down(self, a, c, t):
        if c is not None: c.update(balance='falling', support=None, posture='thrown', moving=None)
        else:
            x = self.things[a['actor']]
            if x['held_by']: self._let_go(x['held_by'], a['actor'])
            x.update(motion='falling', at=None)
    def _do_hit_ground(self, a, c, t):
        if c is not None: c.update(balance='steady', support=t if t in self.world['surfaces'] else self.ground, posture='lying')
        else: self.things[a['actor']].update(motion='still', at=self.ground)
    def _do_regain_balance(self, a, c, t): c.update(balance='steady', posture='standing', moving=None)
    def _do_near_target(self, a, c, t): c['near'] = t if t in self.people or t in self.things else c['near']
    def _do_near_attention(self, a, c, t): c.update(near=t or c['attention'], moving=None, posture='standing')
    def _do_hold_target(self, a, c, t): self._hold(a['actor'], t, a)
    _do_take_target = _do_hold_target
    def _do_give_target(self, a, c, t):
        self._let_go(a['actor'], t)
        if a.get('recipient') in self.people: self._hold(a['recipient'], t, dict(a,hand=None,own_hand=None))
        else: self.things[t]['at'] = self.ground
    def _do_bring_up_target(self, a, c, t):
        o = self.people.get(t)
        if o is not None and o['balance'] in ('held', 'falling'): o.update(balance='off', support=c['support'], posture='moving')
    def _do_unbalance_target(self, a, c, t):
        if t in self.things: self.things[t]['motion'] = 'moved'
    def _do_let_go(self, a, c, t):
        # A supported prop can retain its hand contact after placement.
        # Release must preserve that known support; never teleport it to the
        # ground because the hand opens.
        at=self.things[t]['at'] if t in self.things else None
        self._let_go(a['actor'], t)
        if t in self.things:self.things[t]['at']=at if at in self.things or at in self.world['surfaces'] else self.ground
    def _do_set_down(self, a, c, t):
        # Retain contact only for an exact distinct source placement→release
        # pair. Physical support is not proven by this symbolic state.
        retain=(a['verb']=='put_down' and a.get('event') in self.placement_events and t in self.things and self.holds(a['actor'],t) and
                (a.get('recipient') in self.things or a.get('recipient') in self.world['surfaces']))
        if not retain:self._let_go(a['actor'], t)
        if t in self.things: self.things[t].update(at=a.get('recipient') or self.ground, by=a['actor'], motion='still')
    _do_drop_target = _do_throw_target = _do_set_down
    def _do_listen_to(self,a,c,t):
        if t:c['attention']=t
    def _do_attend(self, a, c, t):
        c['eyes'] = 'open'
        if t: c['attention'] = t
    def _do_shut_eyes(self, a, c, t): c['eyes'] = 'closed'
    def _do_face_smile(self, a, c, t): c['expression'] = 'a smile'
    def _do_sit_down(self, a, c, t): c.update(moving=None, posture='sitting')
    def _do_crouch_down(self, a, c, t): c.update(moving=None, posture='crouching')
    def _do_kneel_down(self, a, c, t): c.update(moving=None, posture='kneeling')
    def _do_lie_down(self, a, c, t): c.update(moving=None, posture='lying')
    def _do_stand_up(self, a, c, t): c.update(moving=None, posture='standing')
    def _do_broken(self, a, c, t):
        x = self.things[a['actor']]
        if x['held_by']: self._let_go(x['held_by'], a['actor'])
        x.update(condition='broken', motion='still', at=x['at'] if x['at'] not in self.people and x['at'] else self.ground)
    def _do_work_target(self, a, c, t): c['attention'] = t
    def _do_wind_up(self, a, c, t): self.world['wind'] = 'strong'
    def _do_wind_down(self, a, c, t): self.world['wind'] = 'calm'
    def _do_rain_on(self, a, c, t): self.world['sky'] = 'rain'
    def _do_snow_on(self, a, c, t): self.world['sky'] = 'snow'
    def _do_light_down(self, a, c, t): self.world['light_level'] = 'falling'

    def faults(self):
        """ways this state contradicts itself"""
        F = []
        for i, c in self.people.items():
            if c['posture'] not in POSTURES or c['balance'] not in BALANCE: F.append(f'{i}: unknown posture or balance'); continue
            if not c['present']: continue
            if c['balance'] == 'steady' and c['support'] is None: F.append(f'{i} is steady with nothing under them')
            if c['balance'] == 'falling' and c['support'] is not None: F.append(f'{i} is falling and resting on {c["support"]}')
            if c['balance'] == 'held' and (c['support'] not in self.people or not self.holds(c['support'], i)): F.append(f'{i} is held up by {c["support"]}, who does not hold them')
            if c['moving'] and c['posture'] != 'moving': F.append(f'{i} travels while {c["posture"]}')
            for x in c['hands'].values():
                if x in self.things and self.things[x]['held_by'] != i: F.append(f'{i} holds {x}, but {x} is with {self.things[x]["held_by"] or self.things[x]["at"]}')
                if x in self.people and i not in self.people[x]['held_by']: F.append(f'{i} holds {x}, who is not held')
                if x is not None and x not in self.things and x not in self.people: F.append(f'{i} holds {x}, which does not exist')
        for i, x in self.things.items():
            if x['held_by'] and (x['held_by'] not in self.people or not self.holds(x['held_by'], i)): F.append(f'{i} is held by {x["held_by"]}, whose hands do not hold it')
        return F


# ------------------------------------------------------------------ lengths
def frames(sec): return max(1, math.ceil(sec * FPS - 1e-9))
def count_words(t): return len(re.findall(r"[A-Za-z0-9']+", t or ''))
def least(a):
    """the fewest frames action a can take"""
    L = ACTIONS[a['verb']]; s = sum(L['phases'].values())
    if L.get('words_timed') and a.get('words'): s = max(s, count_words(a['words']) / LIMIT['words_per_second'] + .3)
    return frames(s)
def most(a):
    m = ACTIONS[a['verb']].get('max_free'); return math.floor(m * FPS) if m else None
def natural(a, scale=1.0):
    n = max(least(a), round(max(ACTIONS[a['verb']]['natural'] * FPS, least(a)) * scale)); m = most(a)
    return min(n, m) if m else n
def effect_offset(a, length):
    """frames from the start to the moment the effect lands"""
    L = ACTIONS[a['verb']]
    if L.get('effect_at') == 'start': return 0
    if is_elastic(a): length = least(a)          # what goes on has its effect as soon as it has begun
    p = L['phases']; return max(1, round(length * (p['anticipation'] + p['action']) / sum(p.values())))
def phase_frames(a, start, length):
    """the action's parts in frames, none lost: the solved length shared in the library's proportions"""
    p = dict(ACTIONS[a['verb']]['phases']); out = {}; run = 0.0; at = start
    if is_elastic(a): p['action'] += max(0, length / FPS - sum(p.values()))          # the repeated part takes the extra time
    total = sum(p.values())
    for k in LIB['phases']:
        run += p[k]; end = start + round(length * run / total)
        if p[k]: out[k] = [at, end]
        at = end
    return out
def is_elastic(a):
    """goes on until the same body does something else. A walk TO someone ends there; a walk across a place goes on"""
    if a['verb']=='sit' and a.get('role')=='told' and a.get('prov',{}).get('kind')=='source' and 'down' in (a.get('manner') or []) and a.get('target') is not None:return False # explicit named seat acquisition, not ongoing seated stillness
    return ACTIONS[a['verb']]['elastic'] and not a.get('arrives')


# ------------------------------------------------------------------ what an action owes
def hides(size, busy):
    """does a framing leave out the part of the body that acts"""
    return size in ('close-up', 'extreme close-up') and bool({'legs', 'hands', 'body'} & set(busy)) or size == 'insert' and bool({'legs', 'body', 'face', 'eyes'} & set(busy))
def able(p): return p['present'] and p['conscious'] and p['balance'] not in ('falling', 'held')
def owed(a, sim):
    """who has to answer action a, in what role, given the state at that moment -> [(actor, role, allowed verbs)]"""
    R = ACTIONS[a['verb']]['reactions']; out = []
    def add(i, role):
        if i in sim.people and i != a['actor'] and sim.people[i]['present'] and i not in [x[0] for x in out]: out.append((i, role, R[role]))
    if 'target' in R: add(a.get('target'), 'target')
    if 'recipient' in R: add(a.get('recipient'), 'recipient')
    if 'witnesses' in R and not a.get('because_of'):
        for i in sorted(sim.people): add(i, 'witnesses')
    return out
def owed_contacts(a, sim):
    """the contacts an action claims, sim being the state once its effect has landed -> [dict(a, b, mode)]"""
    who, t = a['actor'], a.get('target'); out = []
    if who not in sim.people:
        return [_contact(who, 'body', 'surface', sim.ground, None, 'touch', sim)] if a['verb'] == 'land' else []
    under = sim.people[who]['support']; under = under if under in sim.world['surfaces'] else sim.ground
    for k in ACTIONS[a['verb']]['contacts']:
        if k['on'] == 'target':
            if t is None: continue
            to = ('actor', t) if t in sim.people else ('prop', t) if t in sim.things else ('surface', t if t in sim.world['surfaces'] else sim.ground)
            hands = [h for h in HANDS if sim.people[who]['hands'][h] == t and t is not None] or (list(HANDS) if a.get('hand')=='both' else [a.get('hand') or 'Rhand'])
            parts = hands if k['part'] == 'hands' or a.get('hand')=='both' else [a['hand'] if a.get('hand') in hands else hands[0]]
        else:
            to = ('surface', t if k['on'] == 'surface' and t in sim.world['surfaces'] else under); parts = PART[k['part']]
        held = sim.people[to[1]]['held_by'].get(who) if to[0] == 'actor' else None
        out += [_contact(who, p, *to, held or a.get('target_part'), k['mode'], sim) for p in parts]
    return out
def _contact(who, part, kind, to, to_part, mode, sim):
    """both sides of a contact: whose, which part, which patch of it. A patch is a name asked of the skeleton or object file"""
    own, other = LIB['patches']['own'], LIB['patches']['other']; a = dict(actor=who, part=part, patch=own[part])
    if kind == 'actor': b = dict(actor=to, part=to_part or 'chest', patch=other['actor'])
    elif kind == 'prop': b = dict(object=to, surface=to, patch=other['prop'])
    else: b = dict(object=sim.world['surfaces'].get(to, to), surface=to, patch=other['surface'])
    return dict(a=a, b=b, mode=mode)


# ------------------------------------------------------------------ words
def forms(w):
    """a verb with its regular and its listed forms"""
    irr = LIB['irregular'].get(w, []); e = w.endswith('e'); y = w.endswith('y') and w[-2:-1] not in 'aeiou'
    double = len(w) < 6 and re.fullmatch(r'[^aeiou]*[aeiou][bdgmnprt]', w) is not None
    base = w[:-1] if e or y else w + (w[-1] if double else '')
    s = w[:-1] + 'ies' if y else w + 'es' if re.search(r'(s|sh|ch|x|z|o)$', w) else w + 's'
    ing = w + 'ing' if y or w.endswith('ee') else w[:-1] + 'ing' if e else base + 'ing'
    past = [] if any(not x.endswith('ing') for x in irr) else [base + ('ied' if y else 'ed')]
    return {w, s, ing, *irr, *past}
def stem(w):
    """a noun in the singular"""
    w = w.lower()
    if w in LEX['irregular_plurals']: return LEX['irregular_plurals'][w]
    if w.endswith('men') and len(w) > 4: return w[:-3] + 'man'
    if w.endswith('ies') and len(w) > 4: return w[:-3] + 'y'
    if re.search(r'(s|sh|ch|x)es$', w): return w[:-2]
    return w[:-1] if w.endswith('s') and not w.endswith('ss') and len(w) > 3 else w
VERB_FORMS = {}          # word form -> the verbs it can be
PHRASE_FORMS = {}        # word form -> [(second word, verb)]
for _v, _a in ACTIONS.items():
    for _w in _a['words']:
        for _f in forms(_w): VERB_FORMS.setdefault(_f, []).append(_v)
    for _p in _a['phrases']:
        for _f in forms(_p[0]): PHRASE_FORMS.setdefault(_f, []).append((_p[1], _v))
def reads_as(quote, verb):
    """does the quote hold a word, or a phrase, the library gives this verb"""
    W = re.findall(r"[a-z']+", quote.lower())
    if verb == 'grip' and any('take' in VERB_FORMS.get(w, ()) for w in W): return True          # 'takes her hand'
    return any(verb in VERB_FORMS.get(w, ()) or LEX['verb_nouns'].get(w) == verb or any(v == verb and s in W for s, v in PHRASE_FORMS.get(w, ())) for w in W) or verb in ('gust', 'calm', 'rain', 'snow', 'thunder', 'darken', 'show', 'effect')


# ------------------------------------------------------------------ shape
S, I, O = str, int, type(None)
SHAPE = dict(
    characters=dict(id=S, name=S, level=S, count=I, traits=list, pronoun=(S, O), prov=dict),
    props=dict(id=S, name=S, kind=S, owner=list, traits=list, prov=dict),
    places=dict(id=S, name=S, kind=S, surfaces=list, prov=dict),
    beats=dict(id=S, units=list, purpose=S, summary=S, state=dict, prov=dict),
    actions=dict(id=S, beat=S, unit=S, actor=S, verb=S, read_as=S, role=S, target=(S, O), recipient=(S, O), target_part=(S, O), hand=(S, O), arrives=bool, mutual=bool, manner=list, words=(S, O),
                 expression=(S, O), affects=list, because_of=(S, O), event=(S, O), relations=list, prov=dict),
    contacts=dict(id=S, a=dict, b=dict, mode=S, action=S, f=dict, load=(dict, O), reason=S, prov=dict),
    reactions=dict(id=S, to=S, actor=S, role=S, by=(S, O), none_because=(S, O), prov=dict),
    sounds=dict(id=S, action=S, cue=(S, O), silent_because=(S, O), f=I, prov=dict),
    holds=dict(id=S, who=S, f=list, reason=S, prov=dict),
    connecting=dict(action=S, joins=list, why=S),
    shots=dict(id=S, beats=list, units=list, f=list, start_i=I, purpose=S, size=S, angle=S, move=S, lens=I, axis=dict, focus=S, part=S, extra=list, actions=list, eyelines=list, off_camera=list, compose=S, light=S, beat=S,
               feel=S, why=S, entry=list, exit=list, transition=S, prov=dict),
    excluded=dict(unit=S, reason=S), unresolved=dict(unit=S, words=S, why=S, kind=S, reason=S))
TOP = set(SHAPE) | set('format rules status presence source reader library fps seconds seconds_prov world stage opening timing plan_sha256'.split())
MAY_BE_EMPTY = set('traits relations owner manner affects extra eyelines off_camera entry exit holds connecting excluded unresolved props reactions contacts surfaces actions units characters joins'.split())
BLANK = re.compile(r'\s*(tbd|todo|\?+|n/?a|none|null|unknown|placeholder|\.\.\.)?\s*', re.I)

# ------------------------------------------------------------------ the gate
RULE = {}
def rule(id, purpose, unit, applies_to, tolerance, source, faults, severity='blocking'):
    def wrap(f):
        RULE[id] = dict(fn=f, reg=dict(id=id, family='plan', purpose=purpose, applies_to=applies_to, inputs=['plan-2'], unit=unit, tolerance=tolerance, tolerance_source=source, department='planning',
                                       severity=severity, checker='plan/schema.py:'+f.__name__, gate='plan', controls=['F5-A01', 'F5-B01', 'F5-C01'], faults=faults)); return f
    return wrap
class Judge:
    """collects what one rule found, and counts what was judged"""
    def __init__(self, id, unit): self.id, self.unit, self.n, self.F, self.units, self.na, self.evidence = id, unit, 0, [], [], None, {}
    def none(self, reason, why): self.na = dict(type=reason, why=why)          # the rule has nothing to judge here, and says what kind of nothing
    def one(self, ok, entity, expected, observed, shot='plan', fr=None, review=False):
        self.n += 1; self.units.append(str(entity))
        if not ok: self.F.append(rec(self.id, 'NEEDS REVIEW' if review else 'FAIL', entity, expected, observed, shot, fr))
def rec(rule, verdict, entity, expected, observed, shot='plan', fr=None):
    return dict(rule=rule, verdict=verdict, shot=shot, frames=fr, entity=str(entity), expected=str(expected), observed=str(observed))
def verdict(F):
    V = [f['verdict'] for f in F]; V = V if 'PASS' in V else V + ['NEEDS REVIEW']
    return 'FAIL' if 'FAIL' in V or not V else 'NEEDS REVIEW' if 'NEEDS REVIEW' in V else 'PASS'


class View:
    """the plan with its indexes, and the replay every state rule uses"""
    def __init__(self, P):
        self.P = P; self.A = {a['id']: a for a in P['actions']}; self.T = P['timing']['actions']; self.N = P['timing']['frames']
        self.units = {u['id']: u for u in P['source']['units']}
        self.people = {c['id'] for c in P['characters']}; self.props = {p['id'] for p in P['props']}
        self.surfaces = {s['id'] for p in P['places'] for s in p['surfaces']}; self.places = {p['id'] for p in P['places']}
        self.kinds = {**{i: 'character' for i in self.people}, **{i: 'prop' for i in self.props}, **{i: 'surface' for i in self.surfaces}, **{i: 'place' for i in self.places}, 'world': 'world'}
        self.replay()
    def replay(self):
        """the state before and after each action, in the order effects land. What an action needs must be true when it starts and still true when its effect lands"""
        n = {a['id']: k for k, a in enumerate(self.P['actions'])}; self.order = sorted(self.A, key=lambda i: (self.T[i]['effect'], n[i]))
        try:from .approach import placement_release_pairs
        except ImportError:from approach import placement_release_pairs
        sim = Sim(self.P['opening'],placement_release_pairs(self.P['reader']['events'])); self.before, self.after, self.lacks = {}, {}, {}; self.contradictions = [('opening', f) for f in sim.faults()]
        ends = [(b['id'], self.P['timing']['beats'][b['id']][1]) for b in self.P['beats']]; self.beat_state = {}
        for i in self.order:
            while ends and self.T[i]['effect'] >= ends[0][1]: self.beat_state[ends.pop(0)[0]] = sim.snapshot()
            a = self.A[i]; self.before[i] = sim.snapshot(); lacks = sim.lacks(a)
            if a['verb'] in ACTIONS: sim.apply(a)
            self.after[i] = sim.snapshot(); self.contradictions += [(i, f) for f in sim.faults()]
            self.lacks[i] = sorted({*lacks, *Sim(self.state_at(self.T[i]['f'][0], upto=i)).lacks(a)})
        for b, _ in ends: self.beat_state[b] = sim.snapshot()
        self.end = sim.snapshot()
    def state_at(self, f, upto=None):
        """the state once every effect up to frame f has landed (upto: that action's own effect left out)"""
        got = self.P['opening']
        for i in self.order:
            if i == upto or i not in self.after: break
            if self.T[i]['effect'] <= f: got = self.after[i]
        return got
    def shot_at(self, f): return next((s['id'] for s in self.P['shots'] if s['f'][0] <= f < s['f'][1]), 'plan')
    def known(self): return [(i, a) for i, a in self.A.items() if a['verb'] in ACTIONS]


@rule('PLN-01', 'the plan has every field, of the right type, none blank and none unknown to the schema', 'fields', 'the whole plan', 0, 'exact', ['F5-F01', 'F5-F02'])
def shape(P, J):
    J.one(P.get('format') == FORMAT and P.get('rules') == RULES, 'plan', f'{FORMAT}, rules {RULES}', f"{P.get('format')}, {P.get('rules')}")
    n = (P.get('timing') or {}).get('frames'); J.one(P.get('fps') == [FPS, 1] and (P.get('timing') or {}).get('hz') == [FPS, 1] and (P.get('timing') or {}).get('samples_n') == (n or 0) + 1, 'plan', 'the clock: fps and hz [24, 1], samples_n one more than the frames', f"{P.get('fps')}, {P.get('timing', {}).get('hz')}, {P.get('timing', {}).get('samples_n')}")
    J.one(set(P) == TOP, 'plan', 'exactly the known sections', f'missing {sorted(TOP - set(P))}, unknown {sorted(set(P) - TOP)}')
    def blank(k, v): return v is None or isinstance(v, str) and BLANK.fullmatch(v) is not None or v in ([], {}) and k not in MAY_BE_EMPTY
    for sec, sh in SHAPE.items():
        rows = P.get(sec)
        if not isinstance(rows, list): J.one(False, sec, 'a list', type(rows).__name__); continue
        J.one(bool(rows) or sec in MAY_BE_EMPTY, sec, 'not empty', 'empty')
        ids = [r.get('id') for r in rows if isinstance(r, dict) and 'id' in sh]; J.one(len(ids) == len(set(ids)), sec, 'ids used once', 'an id is repeated')
        for r in rows:
            if not isinstance(r, dict) or set(r) != set(sh): J.one(False, sec, 'exactly the known fields', f'{sorted(set(r) ^ set(sh)) if isinstance(r, dict) else r!r} in {r.get("id") if isinstance(r, dict) else sec}'); continue
            for k, t in sh.items():
                v = r[k]; nullable = isinstance(t, tuple)
                ok = isinstance(v, t) and not (t is int and isinstance(v, bool)) and (v is None and nullable or not (blank(k, v) and (sec, k, v) != ('unresolved', 'kind', 'unknown')))
                J.one(ok, f"{sec}:{r.get('id', '')}.{k}", 'filled, of the right type', repr(v))


@rule('PLN-02', 'every sentence or panel is carried by an action in a shot, or left out with a reason; every word in it that can be an action is claimed', 'source units and action words', 'source units', 0, 'exact', ['F5-F03', 'F5-F04', 'F5-F05'])
def coverage(V, J):
    P = V.P; out = {x['unit'] for x in P['excluded']}; unread = {}
    for x in P['unresolved']: unread.setdefault(x['unit'], []).append(x)
    shown = {u for s in P['shots'] for u in s['units']}; told = {a['unit'] for a in P['actions'] if a['role'] == 'told'}
    carries={}
    for r in P['reader'].get('relations',[]):
        if r.get('type')!='chapter-context':continue
        acts=[a for a in P['actions'] if a['role']=='told' and a['event']==r.get('event')]
        U=V.units.get(r.get('unit'))
        ok=(len(acts)==1 and U is not None and r.get('quote')==U['text'] and r.get('span')==[0,len(U['text'])]
            and any(b['id']==acts[0]['beat'] and r['unit'] in b['units'] for b in P['beats'])
            and any(acts[0]['id'] in s['actions'] and r['unit'] in s['units'] for s in P['shots']))
        J.one(ok and r.get('unit') not in carries,r.get('unit','chapter context'),'exact source context carried in its canonical panel event shot without new action',r)
        if ok:carries[r['unit']]=acts[0]['id']
    passive,_=PS.collect(P['source'],P['reader'].get('relations',[]),P['props'],P['reader']['events'])
    for c in passive:
        st=P['opening']['things'].get(c['target'],{});u=c['unit'];ok=st.get('at')==c['support'] and st.get('held_by') is None and bool(P['beats']) and bool(P['shots']) and u in P['beats'][0]['units'] and u in P['shots'][0]['units'] and all(u not in s['units'] for s in P['shots'][1:])
        J.one(ok and u not in carries,u,'exact passive source opening support carried in opening shot without new action',c)
        if ok:carries[u]='opening-placement'
    for x in P['excluded']: J.one(x['unit'] in V.units and len(x['reason']) >= 8 and x['unit'] not in told, x['unit'], 'an exclusion names a unit no action comes from, and gives its reason', x['reason'])
    for u, U in V.units.items():
        if u in out: continue
        if u not in told and u in unread: J.one(False, u, 'the unit is understood', 'not read: ' + '; '.join(f"{x['words']} ({x['why']})" for x in unread[u]), review=True); continue
        J.one((u in told or u in carries) and u in shown, u, 'a told action or exact canonical chapter context carried in its event shot', f"{'an action' if u in told else 'no action'}, {'a shot' if u in shown else 'no shot'}: {U['text'][:70]}")
        claimed = [a['prov']['span'] for a in P['actions'] if a['unit'] == u and a['prov']['kind'] == 'source'] + [x['span'] for x in P['reader']['noted'] if x['unit'] == u]
        for m in re.finditer(r"[A-Za-z']+", U['text']):
            w = m[0].lower()
            if w not in VERB_FORMS: continue
            ok = any(a <= m.start() and m.end() <= b for a, b in claimed) or any(w in x['words'].lower() for x in unread.get(u, []))
            J.one(ok, u, 'every word that can be an action is claimed by one, or noted as something else', f'nothing in the plan comes from the word "{m[0]}"')
    for x in P['unresolved']: J.one(False, x['unit'], 'everything in the source is understood', f'"{x["words"]}": {x["why"]}', review=True)
    for x in P['unresolved']: J.one(x['kind'] in WHY_UNREAD and x['reason'] in ('ambiguous', 'unsupported'), x['unit'], 'says whether the text is open or the reader cannot read it', f"{x['kind']}, {x['reason']}")
    blocked = any(x['kind'] == 'unread' for x in P['unresolved']); J.one(P['status'] == ('BLOCKED' if blocked else 'COMPLETE'), 'status', 'BLOCKED while any words of the source are unread, else COMPLETE', P['status'])


@rule('PLN-03', 'every decision says where it comes from, and what it quotes is really there; people, props and places are never our own invention', 'decisions', 'every record with prov', 0, 'exact', ['F5-F06', 'F5-F07', 'F5-F08'])
def provenance(V, J):
    P = V.P; known = set(V.kinds) | set(V.units) | set(V.A) | {b['id'] for b in P['beats']} | {c['id'] for c in P['contacts']}
    rows = [(sec, r) for sec in SHAPE for r in P[sec] if 'prov' in r] + [('surfaces', s) for p in P['places'] for s in p['surfaces']] + [('world', w) for w in P['world']['facts']] + [('seconds', dict(id='seconds', prov=P['seconds_prov']))]
    population,pop_holds=POP.roster(P['source'],P['characters'],stem,known_people=LEX['people']+LEX['relations'])
    for c in population:
        if c['status']=='HOLD':
            J.one(any(x in P['unresolved'] for x in pop_holds if x['unit']==c['unit'] and x['words']==c['quote'] and x['why']==c['why']) and P['status']=='BLOCKED',c['unit'],'exact source population cardinality or explicit blocking hold',c)
        else:J.one(True,c['unit'],'exact source population cardinality',c)
    group_actions,action_holds=POP.group_actions(P['source'],population,P['actions'],VERB_FORMS)
    for c in group_actions:
        if c['status']=='HOLD':J.one(any(x in P['unresolved'] for x in action_holds if x['unit']==c['unit'] and x['why']==c['why']) and P['status']=='BLOCKED',c['unit'],'distinct source group action roster or explicit blocking hold',c)
        else:J.one(True,c['unit'],'distinct source group action roster',c)
    signed = reviewed(P)[0] is not None          # someone who signed the reading has judged its words too
    for sec, r in rows:
        p = r['prov']; k = p.get('kind'); i = f"{sec}:{r['id']}"
        if k == 'source':
            u = V.units.get(p.get('unit')); q = p.get('quote'); sp = p.get('span') or [0, 0]; ok = bool(u and q) and u['text'][sp[0]:sp[1]] == q
            J.one(ok, i, 'the quoted words stand at that place in that unit', f"{q!r} at {sp} of {p.get('unit')}")
            if ok and sec in ('characters', 'props', 'places'):
                have, want = ({stem(w) for w in re.findall(r"[a-z']+", x.lower())} for x in (q, r['name'])); J.one(bool(have & want), i, 'the quote names it', f"{r['name']!r} is not in {q!r}")
            if ok and sec == 'actions' and r['read_as'] in ACTIONS: J.one(reads_as(q, r['read_as']) or signed, i, 'the quote holds a word the library gives this verb', f"{q!r} read as {r['read_as']}: a reader's judgement, not a known word", review=True)
        elif k == 'inferred':
            J.one(bool(p.get('from')) and set(p['from']) <= known and len(p.get('why', '')) >= 8, i, 'says from what, and why', f"from {p.get('from')}, why {p.get('why')!r}")
            J.one(sec not in ('characters', 'props'), i, 'a person or thing the source names', f"{r.get('name')} is inferred: {p.get('why')}", review=True)
        elif k == 'designed':
            J.one(len(p.get('why', '')) >= 8, i, 'a design choice gives its reason', repr(p.get('why')))
            J.one(sec not in ('characters', 'props', 'places'), i, 'people, props and places come from the source', f"{r.get('name')} is our own invention")
        elif k == 'unknown': J.one(False, i, 'known', f"unknown: {p.get('why')}", review=True)
        else: J.one(False, i, f'one of {PROV}', repr(k))


@rule('PLN-04', 'verbs, roles, modes, sizes, angles and moves are ones the libraries know', 'terms', 'actions, contacts, shots, characters', 0, 'exact', ['F5-F09'])
def vocabulary(V, J):
    for a in V.P['actions']:
        J.one(a['verb'] in ACTIONS, a['id'], 'a verb of plan/actions.json', repr(a['verb'])); J.one(a['role'] in ROLES, a['id'], f'role in {ROLES}', repr(a['role']))
        for r in a['relations']: J.one(r.get('type') in RELATIONS, a['id'], f'relation in {RELATIONS}', repr(r.get('type')))
    for c in V.P['contacts']: J.one(c['mode'] in MODES, c['id'], f'mode in {MODES}', repr(c['mode']))
    for c in V.P['characters']: J.one(c['level'] in LEVELS, c['id'], f'level in {LEVELS}', repr(c['level']))
    for s in V.P['shots']: J.one(s['size'] in SIZES and s['angle'] in ANGLES and s['move'] in MOVES and s['purpose'] in CAM['purposes'], s['id'], 'size, angle, move and purpose of plan/camera.json', f"{s['size']}, {s['angle']}, {s['move']}, {s['purpose']}", s['id'], s['f'])


@rule('PLN-05', 'actions name an actor and a target that exist and are of a kind the verb can take', 'names', 'actions, shots', 0, 'exact', ['F5-F10'])
def references(V, J):
    K = V.kinds
    for i, a in V.known():
        L = ACTIONS[a['verb']]; t = a['target']
        J.one(K.get(a['actor']) in L['actor'], i, f"{a['verb']} is done by {', '.join(L['actor'])}", f"{a['actor']} is {K.get(a['actor'], 'nobody in the plan')}")
        if t is None: J.one(not L['needs_target'], i, f"{a['verb']} is done to something", 'no target')
        else: J.one(t in K and (K[t] in L['target'] or not L['target'] or a['actor'] == 'world'), i, f"a target of kind {', '.join(L['target'])}", f"{t} is {K.get(t, 'nothing in the plan')}")
        J.one(a['recipient'] is None or a['recipient'] in K, i, 'the recipient exists', a['recipient']); J.one(set(a['affects']) <= set(K), i, 'what it affects exists', a['affects'])
        J.one(a['beat'] in V.P['timing']['beats'] and a['unit'] in V.units, i, 'its beat and unit exist', f"{a['beat']}, {a['unit']}")
    for s in V.P['shots']: J.one(s['focus'] in K and set(s['extra']) <= V.people, s['id'], 'a shot is about someone or something in the plan', f"{s['focus']}, {s['extra']}")


@rule('PLN-06', 'every person and thing of the story has a state in every beat, on camera or off; every shot accounts for everyone present', 'entity states', 'characters and props, by beat and by shot', 0, 'exact', ['F5-F11', 'F5-F12'])
def presence(V, J):
    P = V.P; found = {x['id']: x for x in P['reader']['cast']}
    for x in found: J.one(x in V.kinds, x, 'everyone and everything the reader found is in the plan', f'{x} is in the reading and not in the plan')
    J.one(set(P['opening']['people']) == V.people and set(P['opening']['things']) == V.props, 'opening', 'the opening state holds everyone and everything', f"differs by {sorted((set(P['opening']['people']) ^ V.people) | (set(P['opening']['things']) ^ V.props))}")
    for b in P['beats']:
        for i in sorted(V.people): J.one(i in b['state'].get('people', {}), i, f"a state in {b['id']}", 'none')
        for i in sorted(V.props): J.one(i in b['state'].get('things', {}), i, f"a state in {b['id']}", 'none')
    for s in P['shots']:
        st = V.state_at(s['f'][1] - 1)['people']; here = {i for i in V.people if st.get(i, {}).get('present')}; said = {s['focus']} | set(s['extra']) | {x['who'] for x in s['off_camera']}
        J.one(here <= said, s['id'], 'everyone present is in the picture, or listed as off camera with what they do there', f'not accounted for: {sorted(here - said)}', s['id'], s['f'])


@rule('PLN-19', 'every actor is accounted for on every frame: present or absent, with a reason, as the states have it', 'actor frames', 'characters', 0, 'exact', ['F5-F38', 'F5-F39'])
def presence_all_the_time(V, J):
    P = V.P; J.one(set(P['presence']) == V.people, 'presence', 'a row for everyone', sorted(set(P['presence']) ^ V.people))
    for who in sorted(V.people):
        rows = P['presence'].get(who, []); at = 0
        for r in rows:
            a, b = r['f']; J.one(a == at and b > a and r['state'] in PRESENCE and len(r['reason']) >= 8, who, f'unbroken from frame {at}, a known state and a reason', r); at = b
            for x in sorted({a, *(V.T[i]['effect'] for i in V.order if a < V.T[i]['effect'] < b)}):
                want = 'present' if V.state_at(x)['people'][who]['present'] else 'absent'; J.one(r['state'] == want, who, f'{want} at frame {x}', r['state'], V.shot_at(x), [x, b])
        J.one(at == V.N, who, f'accounted for to frame {V.N}', f'to {at}')


@rule('PLN-20', 'the plan keeps the meaning: every event of every sentence is one action, by the same person, to the same target, in a shot that lists it; nothing is told that no event says', 'events', 'events of the reading', 0, 'exact', ['F5-F40', 'F5-F41', 'F5-F42'])
def meaning(V, J):
    P = V.P; E = P['reader']['events']; by = {}
    for a in P['actions']:
        if a['role'] == 'told': by.setdefault(a['event'], []).append(a)
    if P['reader']['worker'] == 'offline-rules':          # read the source again: what is expected does not come from the plan
        try: from . import story
        except ImportError: import story
        again = story.ledger(story.OfflineReader().read(P['source'])); J.one(again == E, 'reading', 'the events the source gives when it is read again', f"{len(again)} events when read again, {len(E)} in the plan; first difference: {next((x or y for x, y in zip(again + [None] * len(E), E + [None] * len(again)) if x != y), None)}")
        E = again
    for e in E:
        got = by.pop(e['id'], []); J.one(len(got) == 1, e['id'], f"one action for \"{e['quote']}\" ({e['unit']})", f'{len(got)}')
        if len(got) != 1: continue
        a = got[0]; d = [f'{k}: {a[k]!r}, told {e[k]!r}' for k in ('unit', 'actor', 'verb', 'target', 'recipient', 'target_part', 'mutual', 'words', 'manner', 'expression') if a[k] != e[k]]
        if e['target'] is None and a['target'] is not None and a['target'] == V.before[a['id']]['people'].get(a['actor'], {}).get('attention'): d = [x for x in d if not x.startswith('target:')]          # aimed at what they were looking at
        if e['own_hand'] in ('left','right','both') and a['hand']!={'left':'Lhand','right':'Rhand','both':'both'}[e['own_hand']]:d.append('explicit source hand differs')
        if e['own_hand'] == 'free' and a['hand'] and any(p and p[0] == a['hand'][0] for p in V.before[a['id']]['people'][a['actor']]['held_by'].values()): d.append(f"{a['hand']} is the hand being held, the source says the free one")
        J.one(not d, e['id'], f"what \"{e['quote']}\" says", '; '.join(d))
        J.one(any(a['id'] in s['actions'] and e['unit'] in s['units'] for s in P['shots']), e['id'], 'a named shot that lists the action and its sentence', 'none')
    for k, extra in sorted(by.items(), key=str): J.one(False, extra[0]['id'], 'a told action has an event behind it', f'{k!r} is no event of the reading')
    for a in P['actions']: J.one(a['role'] == 'told' or a['event'] is None, a['id'], 'only told actions claim an event', a['event'])
    P_ = [by_id for by_id in E]; T = V.T; own = {a['event']: a['id'] for a in P['actions'] if a['role'] == 'told'}
    for x, y in zip(P_, P_[1:]):
        if x['id'] in own and y['id'] in own and y['join'] == 'next' and not y['already'] and not x['already']: J.one(T[own[x['id']]]['f'][0] <= T[own[y['id']]]['f'][0], f"{x['id']}|{y['id']}", 'events begin in the order the source tells them', f"{own[y['id']]} starts before {own[x['id']]}")


def side(phrase):
    """what a describing word or phrase says of someone -> (what it is about, which of its sides, the thing it is said of). 'the older' and 'the elder' are one side of age"""
    w = [x for x in re.findall(r"[\w'-]+", phrase.lower()) if x not in LEX['determiners'] and x not in ('in', 'on', 'at', 'with', 'his', 'her', 'their')]; thing = w[-1] if len(w) > 1 else ''
    for k, sides in LEX['sides'].items():
        for n, words in enumerate(sides):
            if w and w[0] in words and len(w) < 3: return (k, n, thing)
    return ('other', ' '.join(w), '')
def agrees(a, b): return side(a) == side(b)
def opposes(a, b):
    """both cannot be said of one person: older and younger, first and second, a red hat and a blue hat"""
    (k, m, t), (l, n, u) = side(a), side(b); words = {*a.split(), *b.split()}
    return k == l != 'other' and m != n and t == u and not ('last' in words and 'first' not in words)          # the second of two is also the last
def state_word(w): return w.endswith('ing') and w in VERB_FORMS          # 'the falling man': known by what he does now, not a mark he keeps


def _entry(r, word, E, C, facts, unread, picks=()):
    """does the field that a row of the account names really hold the word -> what is wrong, or None"""
    how = r['how']; e = E.get(r['event']); c = C.get(r['entity']); words = re.findall(r"[\w']+", word.lower().replace('\u2019', "'"))
    if how == 'plain': return None if word.lower() in PLAIN else f'"{word}" is not one of the words that may be passed over: {", ".join(PLAIN)}'
    if how == 'unresolved': return None if any(word.lower() in x.lower() for x in unread) else 'no unresolved item has this word'
    if how == 'picked':
        p = next((p for p in picks if p['id'] == r['of']), None)
        if p is None: return f"no choice {r['of']!r}"
        if p['unit'] != r['unit'] or not (p['span'][0] <= r['span'][0] and r['span'][1] <= p['span'][1]) or not any(word.lower() in w.split() for w in p['words']): return f"{p['id']} was not made by this word"
        return None if p['chosen'] == r['entity'] and c else f"{p['id']} chose {p['chosen']}, not {r['entity']}"
    if how == 'fact': return None if any(f['what'] == r['of'] and f['value'] == r['entity'] for f in facts) else f"no fact {r['of']}: {r['entity']}"
    if how in ('named', 'trait', 'owner', 'count'):
        if c is None: return f"no person, thing or place {r['entity']!r}"
        if how == 'trait': return None if any(word.lower() in t.lower().split() for t in c['traits']) else f"{c['id']} is not described as {word}"
        if how == 'owner': return None if r['of'] in C and c['id'] in C[r['of']]['owner'] else f"{r['of']} does not belong to {c['id']}"
        return None
    if e is None: return f"no event {r['event']!r}"
    if how == 'verb': return None
    if how == 'join': return None if e['join'] in ('during', 'with', 'next') else 'no relation'
    v = e.get(how)
    if how == 'manner': return None if any(set(words) & set(m.split()) or r['entity'] and m.split()[-1] == r['entity'] for m in v) else f"the manner of {e['id']} has no \"{word}\""
    if v in (None, [], False): return f"{e['id']} has no {how}"
    if how in ('actor', 'target', 'recipient', 'back_onto', 'affects'): return None if r['entity'] and (v == r['entity'] or isinstance(v, list) and r['entity'] in v) else f"the {how} of {e['id']} is {v}, not {r['entity']}"
    return None if how != 'words' or re.sub(r'\W+', ' ', word).strip().lower() in re.sub(r'\W+', ' ', v).strip().lower() else f"{e['id']} says other words"


@rule('PLN-21', 'every word of the source is held by a field of an event, person, thing, place or fact, is one of the few plain words, or is listed as unresolved; and an action that needs a second party has one, or says that it is missing', 'words', 'source words', 0, 'exact', ['F5-F43', 'F5-F44', 'F5-F45', 'F5-F46', 'F5-F47', 'F5-F48'])
def every_word(V, J):
    P = V.P; R = P['reader']; out = {x['unit'] for x in P['excluded']}; E = {e['id']: e for e in R['events']}; C = {c['id']: c for c in R['cast']}; un = {}; rows = {}
    for x in P['unresolved']: un.setdefault(x['unit'], []).append(x['words'])
    for r in R['account']: rows.setdefault(r['unit'], []).append(r)
    placements,_=PS.collect(P['source'],R.get('relations',[]),P['props'],R['events'])
    for u, U in V.units.items():
        if u in out: continue
        for r in rows.get(u, []):
            a, b = r['span']; word = U['text'][a:b]
            if r['how'] == 'record': bad = None if U['kind'] != 'sentence' and not any(f['text_at'] <= a < f['text_at'] + len(f['text']) for f in U.get('figures', ())) else 'only the fields of a panel record are held as the record'
            elif r['how']=='placement':
                good=[c for c in placements if c['unit']==u and r['span'] in c['word_spans'] and r['entity']==c['target'] and r['of']==c['support'] and r['event'] is None]
                bad=None if len(good)==1 else 'no exact independently grounded opening passive support source word'
            elif r['how']=='corroboration':
                e=E.get(r['event']);matches=[q for q in R.get('relations',[]) if q.get('type')=='corroboration' and q.get('unit')==u and q.get('event')==r['event'] and q.get('actor')==r['entity'] and q['span'][0]<=a<b<=q['span'][1]]
                told=next((a for a in P['actions'] if a['role']=='told' and a['event']==r['event']),None)
                bad=None if e and told and len(matches)==1 and e['actor']==r['entity'] and matches[0]['verb'] in VERB_FORMS.get(word.lower(),()) and matches[0]['verb'] in (e['verb'],told.get('read_as')) else 'no exact reviewed source corroboration event/span'
            else: bad = _entry(r, word, E, C, P['world']['facts'], un.get(u, []), R['choices']) if r['how'] in HOW else f"unknown kind {r['how']!r}"
            J.one(bad is None, u, f'"{word}" is held where the account says', bad)
        for m in re.finditer(r'\w+', U['text']): J.one(any(r['span'][0] <= m.start() and m.end() <= r['span'][1] for r in rows.get(u, [])), u, 'every word has a place in the reading or is said to be unread', f'"{m[0]}" at {m.start()} is in neither')
    for e in E.values():
        if e['verb'] in LEX['second_party'] and not (e['verb'] == 'put_down' and 'down' in e['quote'].lower().split()) and not e['recipient'] and not (e['verb'] in ('speak', 'shout') and e['target']): J.one(any(LEX['second_party'][e['verb']] == x['why'] for x in P['unresolved'] if x['unit'] == e['unit']), e['id'], f"{e['verb']}: to whom, or a line that says it is missing", 'neither')


@rule('PLN-22', 'a word that picks out who or what (older, first, other, in red ...) is held by the choice it made: the one chosen fits it, nobody else in question does, and that one is who the event is about', 'choices', 'words that tell people and things apart', 0, 'exact', ['F5-F49', 'F5-F50', 'F5-F51', 'F5-F52'])
def identity(V, J):
    """the choices are made again here in told order, from the marks each person was given so far; nothing of the reader's reasons is used"""
    P = V.P; R = P['reader']; C = {c['id']: c for c in R['cast']}; marks = {i: list(c['marks']) for i, c in C.items()}; E = {e['id']: e for e in R['events']}; un = {}
    for x in P['unresolved']: un.setdefault(x['unit'], []).append(x['words'])
    J.none('no-choices', 'no word of the source tells one from another')
    if R['worker'] == 'offline-rules':          # read the source again: a choice taken out or turned round shows
        try: from . import story
        except ImportError: import story
        again = story.OfflineReader().read(P['source'])['choices']; J.one(canon(again) == canon(R['choices']), 'choices', 'the choices the source gives when it is read again', f"{len(again)} when read again, {len(R['choices'])} in the plan, or not the same ones")
    for p in R['choices']:
        i, pool, words, u = p['chosen'], p['candidates'], p['words'], V.units.get(p['unit'], {'text': ''}); told = any(p['quote'] in w or w in p['quote'] for w in un.get(p['unit'], []))
        J.one(u['text'][p['span'][0]:p['span'][1]] == p['quote'], p['id'], 'its words stand in the source', p['quote'])
        J.one(i in C and (i in pool or p['by'] == 'new'), p['id'], 'one of those in question, or someone new', f'{i} of {pool}')
        if i not in C: continue
        telling = [w for w in words if w not in ('one', 'other', 'another', 'same') and not state_word(w)]; others = [o for o in pool if o != i]
        wrong = [w for w in telling if any(opposes(w, m) for m in marks[i])]; J.one(not wrong or told, p['id'], f"\"{p['quote']}\" is not said of someone called the opposite", f"{i} is already {', '.join(marks[i])}")
        rival = [o for o in others if telling and all(any(agrees(w, m) for m in marks.get(o, ())) for w in telling)]; J.one(not rival or told, p['id'], f"\"{p['quote']}\" is said of the one who holds those words", f'{i} was chosen, and they were said of {rival}')
        open_ = [o for o in others if p['by'] == 'left_over' and not any(opposes(w, m) for w in telling for m in marks.get(o, ()))]; J.one(p['sure'] and not open_ or told, p['id'], 'the words settle it, or an unresolved line says they do not', f"by {p['by']}; {', '.join(open_) or 'nobody else'} not ruled out")
        lost = []
        for x in p['events']:
            v = E.get(x['event'], {}).get(x['field']); v = [m.split()[-1] for m in v] if x['field'] == 'manner' else v if isinstance(v, list) else [v]
            if i not in v or E[x['event']]['unit'] != p['unit']: lost.append(f"the {x['field']} of {x['event']} is {', '.join(map(str, v))}")
        J.one(not lost and bool(p['events'] or un.get(p['unit'])), p['id'], f"\"{p['quote']}\" is {i} in what the sentence tells", '; '.join(lost) or 'nothing the sentence tells uses this choice')
        marks[i] += [w for w in telling if w not in marks[i]]


HELPS = ('grip', 'pull', 'lift', 'hold', 'reinforce', 'carry', 'hug')          # what one does for someone in trouble
@rule('PLN-23', 'someone who catches, pulls or lifts another is not the one last seen falling, unless the other is holding on to them', 'helping acts', 'actions that hold, pull or lift a person', 0, 'exact', ['F5-F53'])
def helper(V, J):
    P = V.P; trouble = set(); holding = set(); J.none('no-help', 'nobody holds, pulls or lifts a person')
    for e in P['reader']['events']:
        a, t, v = e['actor'], e['target'], e['verb']
        if v in HELPS and t in V.people and a != t:
            J.one(a not in trouble or t in trouble or (t, a) in holding, e['id'], f'{a} is on their feet, or {t} is in trouble too', f"{a} was last seen falling and {t} was not: \"{e['quote']}\" may have the two the wrong way round", review=True)
            holding.add((a, t))
            if v in ('pull', 'lift'): trouble.discard(t)
        if ACTIONS[v]['purpose'] == 'fall' and a in V.people: trouble.add(a)
        elif v == 'recover' or ACTIONS[v]['channel'] == 'legs' and v != 'brace': trouble.discard(a)
        if v == 'release': holding.discard((a, t))


@rule('PLN-07', 'the state of each beat is what the actions before it lead to, and no state contradicts itself', 'states', 'beats', 0, 'exact', ['F5-F13', 'F5-F14'])
def continuity(V, J):
    for b in V.P['beats']:
        want, got = V.beat_state[b['id']], b['state']
        for part in ('people', 'things', 'world'):
            for i, w in want[part].items():
                g = got.get(part, {}).get(i)
                if isinstance(w, dict): d = [f'{k}: stated {(g or {}).get(k)!r}, the actions give {w[k]!r}' for k in w if (g or {}).get(k, 'nothing') != w[k]]
                else: d = [] if w == g else [f'stated {g!r}, the actions give {w!r}']
                J.one(not d, i, f"the state the actions lead to at the end of {b['id']}", '; '.join(d))
    for i in V.A: J.one(i not in dict(V.contradictions), i, 'a state that can exist', dict(V.contradictions).get(i))
    J.one('opening' not in dict(V.contradictions), 'opening', 'a state that can exist', dict(V.contradictions).get('opening'))


@rule('PLN-08', 'nobody does what they cannot do yet: each action finds its preconditions met when it starts and when its effect lands', 'actions', 'actions', 0, 'exact', ['F5-F15', 'F5-F16'])
def preconditions(V, J):
    for i, a in V.known(): f = V.T[i]['f']; J.one(not V.lacks[i], i, f"{a['actor']} can {a['verb']}: {', '.join(ACTIONS[a['verb']]['pre'])}", f"not true on frames {f[0]} to {V.T[i]['effect']}: {', '.join(V.lacks[i])}", V.shot_at(f[0]), f)
    for i, c in V.end['people'].items(): J.one(not c['present'] or c['balance'] == 'steady', i, 'nobody is left falling when the story ends', f"{i} ends {c['balance']}", review=True)


@rule('PLN-09', 'solved times keep every stated relation, and one part of a body does one thing at a time', 'relations', 'actions', '6 frames for "with"', 'engineering choice: a quarter second still reads as together', ['F5-F17', 'F5-F18'])
def relations(V, J):
    T = V.T; J.none('single-action', 'one action has nothing to be related to')
    for i, a in V.A.items():
        s, e = T[i]['f']
        for r in a['relations']:
            if r['to'] not in T: J.one(False, i, 'a relation to an action of the plan', r['to']); continue
            (s2, e2), c2 = T[r['to']]['f'], T[r['to']]['effect']
            ok = {'after': s >= e2, 'once': s >= c2, 'during': s2 <= s < e2, 'with': abs(s - s2) <= 6, 'before': e == (c2 if r.get('at') == 'effect' else s2), 'answers': s2 + REACTION <= s <= e2 + ANSWER}.get(r['type'], False)
            J.one(ok, i, f"{r['type']} {r['to']}", f"{i} is on frames {s} to {e}, {r['to']} on {s2} to {e2} with its effect at {c2}", V.shot_at(s), [s, e])
    by = {}
    for i, a in V.known():
        if a['actor'] != 'world': by.setdefault((a['actor'], ACTIONS[a['verb']]['channel']), []).append(i)
    for (who, ch), ids in sorted(by.items()):
        ids.sort(key=lambda i: T[i]['f'])
        for x, y in zip(ids, ids[1:]): J.one(T[x]['f'][1] <= T[y]['f'][0], who, f'{ch}: one action at a time', f"{x} ({V.A[x]['verb']}) runs to {T[x]['f'][1]}, {y} ({V.A[y]['verb']}) starts at {T[y]['f'][0]}")


@rule('PLN-10', 'every action has the time its parts need, no fall is longer than an arm can answer, and the story fits the length asked for', 'actions', 'actions', 'least seconds per part', 'plan/actions.json basis, per verb', ['F5-F19', 'F5-F20'])
def durations(V, J):
    N = V.N; J.one(N == round(V.P['seconds'] * FPS), 'plan', f"{V.P['seconds']} s at {FPS} frames a second", f'{N} frames')
    for i, a in V.known():
        s, e = V.T[i]['f']; m = most(a)
        J.one(e - s >= least(a) and 0 <= s and e <= N, i, f"{a['verb']} needs {least(a)} frames, inside {N}", f'has {e - s}, on {s} to {e}', V.shot_at(s), [s, e])
        J.one(s <= V.T[i]['effect'] <= e, i, 'its effect lands inside it', f"effect at {V.T[i]['effect']}, action {s} to {e}")
        if m: J.one(e - s <= m, i, f'no more than {m} frames in free fall', e - s, V.shot_at(s), [s, e])
    limit = max(most(dict(verb=v)) or 0 for v in ACTIONS)
    for who in sorted(V.people):          # in the air: from the effect that takes the ground away to the one that gives it back
        since = None
        for f, st in [(V.T[i]['effect'], V.after[i]) for i in V.order] + [(N, V.end)]:
            air = st['people'][who]['balance'] == 'falling'
            if since is not None and (not air or f == N): J.one(f - since <= limit, who, f'no more than {limit} frames in the air before a hand or the ground', f'{f - since} frames, from {since} to {f}', V.shot_at(since), [since, f])
            since = (since if since is not None else f) if air else None
    last = max(t['f'][0] for t in V.T.values()); J.one(N - last <= 2 * LIMIT['shot_max_s'] * FPS, 'plan', 'the story fills the length asked for', f'nothing new starts in the last {(N - last) / FPS:.1f} s', review=True)


@rule('PLN-11', 'everyone an action reaches answers it in time, or is shown to be unable to', 'answers owed', 'actions with reactions in plan/actions.json', '0.2 s to start, 1.2 s after the end', 'plan/actions.json reaction_s; gates/world_actors.py REACT', ['F5-F21', 'F5-F22'])
def reactions(V, J):
    R = {(r['to'], r['actor']): r for r in V.P['reactions']}; J.none('none-owed', 'no action in the plan reaches another person')
    try:causes=RS.cause_rows(V.P['source'],V.P['reader'].get('relations',[]),list(V.A.values()))
    except RS.Refused as e:J.one(False,'plan','exact source cause roster',str(e));return
    for i, a in V.known():
        sim = Sim(V.before[i]); f = V.T[i]['f']; sh = V.shot_at(f[0])
        for who, role, verbs in owed(a, sim):
            r = R.get((i, who)); e = f"{who} answers {a['actor']}'s {a['verb']} ({role})"; pair = f"{who}|{a['actor']}"
            if r is None: J.one(False, pair, e, f'no answer to {i} in the plan', sh, f); continue
            if r['by'] is None: can = able(sim.people[who]); J.one(not can, pair, e, f"no answer to {i}, though they are able to: {r['none_because']}", sh, f, review=True); continue
            b = V.A.get(r['by']); s = V.T[r['by']]['f'][0] if b else -1
            J.one(b is not None and b['actor'] == who and b['verb'] in verbs and RS.disposition(a,b,causes)!='UNRELATED' and f[0] + REACTION <= s <= f[1] + ANSWER, pair, e + f', by one of {verbs}, from {f[0] + REACTION} to {f[1] + ANSWER}', f"{r['by']}: {b and b['verb']} by {b and b['actor']} at frame {s}", sh, f)


@rule('PLN-12', 'every contact an action needs is claimed for as long as it lasts, and whoever is off their feet has a named load path to the ground', 'contacts', 'actions, grips', 0, 'exact', ['F5-F23', 'F5-F24'])
def contacts(V, J):
    C = V.P['contacts']; key = lambda c: canon([c['a'], c['b'], c['mode']]); have = {}; J.none('none-owed', 'no action in this story needs a contact')
    for c in C:
        f = c['f']; h = f.get('hold') or [0, -1]
        J.one(set(f) == {'approach', 'acquire', 'hold', 'release'} and 0 <= f['approach'] <= f['acquire'] <= h[0] < h[1] <= f['release'] <= V.N, c['id'], 'approach, acquire, hold and release, in that order, inside the film', f)
    for c in C: have.setdefault(c['action'], set()).add(key(c))
    for i, a in V.known():
        for w in owed_contacts(a, Sim(V.after[i])): J.one(key(w) in have.get(i, ()), i, f"{w['a']['part']} of {w['a']['actor']}: {w['mode']} on {' '.join(w['b'].values())}", 'not claimed', V.shot_at(V.T[i]['f'][0]), V.T[i]['f'])
    grips = [c for c in C if c['mode'] == 'grip']; span = lambda c, a, b: c['f']['acquire'] <= a and c['f']['release'] >= b
    steps = [(0, V.P['opening'])] + [(V.T[i]['effect'], V.after[i]) for i in V.order]
    for (a, st), nxt in zip(steps, steps[1:] + [(V.N, None)]):
        b = nxt[0]
        if b <= a: continue
        for who, p in st['people'].items():
            for h, x in p['hands'].items():
                if x is not None: J.one(any(c['a']['actor'] == who and c['a']['part'] == h and x in (c['b'].get('actor'), c['b'].get('object')) and span(c, a, b) for c in grips), f'{who}|{x}', f'the grip of {who} on {x} is claimed on frames {a} to {b}', 'no contact covers it', V.shot_at(a), [a, b])
            if p['balance'] == 'held':
                by = p['support']; ok = any(c['a']['actor'] == by and c['b'].get('actor') == who and c['load'] and c['load'].get('bears') == who and c['load'].get('through') in V.surfaces and span(c, a, b) for c in grips)
                J.one(ok, f'{by}|{who}', f'{by} bears {who} through feet on a surface, frames {a} to {b}', 'no such load is claimed', V.shot_at(a), [a, b])


@rule('PLN-13', 'shots fill the film with whole frames, none too long or too short to read, and list every action that starts in them', 'shots', 'shots', '18 to 96 frames', 'plan/actions.json shot_min_s; grey3d/camera_gate.py LIM', ['F5-F25', 'F5-F26'])
def shots(V, J):
    S = V.P['shots']; lo, hi = round(LIMIT['shot_min_s'] * FPS), round(LIMIT['shot_max_s'] * FPS); at = 0
    for s in S:
        a, b = s['f']; J.one(a == at == s['start_i'], s['id'], f'starts on frame and sample {at}', f"{a}, {s['start_i']}", s['id'], s['f']); at = b
        J.one(lo <= b - a <= hi or V.N < lo, s['id'], f'{lo} to {hi} frames', b - a, s['id'], s['f'])
        want = {i for i in V.A if a <= V.T[i]['f'][0] < b}; J.one(want == set(s['actions']), s['id'], 'lists the actions that start in it', f"differs by {sorted(want ^ set(s['actions']))}", s['id'], s['f'])
        lost = {V.A[i]['unit'] for i in want if V.A[i]['role'] == 'told'} - set(s['units']); J.one(not lost, s['id'], 'names the source units its actions come from', f'missing {sorted(lost)}', s['id'], s['f'])
        for i in sorted(want & set(V.A)):
            a = V.A[i]
            if a['role'] == 'told' and a['verb'] in ACTIONS and a['actor'] in V.people: J.one(not hides(s['size'], [ACTIONS[a['verb']]['channel']]), i, f"a framing in which the {ACTIONS[a['verb']]['channel']} of {a['actor']} are seen: the source tells of it", s['size'], s['id'], s['f'])
    J.one(at == V.N, 'plan', f'the shots end on frame {V.N}', at)
    for i, a in V.A.items():
        if a['role'] == 'told' and a['actor'] in V.people:
            f = V.T[i]['f']; J.one(any(s['f'][0] < f[1] and s['f'][1] > f[0] and a['actor'] in [s['focus']] + s['extra'] for s in S), i, f"{a['actor']} is in the picture for some of what the source tells", 'off camera for all of it', V.shot_at(f[0]), f)


@rule('PLN-14', 'camera grammar: a size that serves the purpose, one side of the line, matched eyelines, no jump cut, no third repeat', 'cuts and framings', 'shots', 'size change of 1.5 times', 'grey3d/camera_gate.py jump cut', ['F5-F27', 'F5-F28', 'F5-F29', 'F5-F30'])
def camera(V, J):
    S = V.P['shots']; order = V.P['stage']['order']; share = CAM['head_share']
    for n, s in enumerate(S):
        ok = [o['size'] for o in CAM['purposes'].get(s['purpose'], [])]; J.one(s['size'] in ok, s['id'], f"a size for {s['purpose']}: {', '.join(ok)}", s['size'], s['id'], s['f'])
        # Camera motion is a deliberate source-plan choice, not a solve-time
        # fallback. A moving exact hand insert must be tracked or replaced by
        # a broader framing in the source plan.
        opts=CAM['purposes'].get(s['purpose'],[])
        J.one(any(all(s[k]==o[k] for k in ('size','angle','move')) for o in opts),s['id'],'exact grammar size/angle/move for shot purpose',f"{s['size']}, {s['angle']}, {s['move']}",s['id'],s['f'])
        if s['purpose']=='detail' and s['size']=='insert' and s['part']=='hands' and s['focus'] in V.people:
            try:from .planner import detail_hand_policy
            except ImportError:from planner import detail_hand_policy
            d=detail_hand_policy(V,s['focus'],s['part'],*s['f'],s['extra'])
            J.one(bool(d and d['eligible']),s['id'],'exact source-named single hand for this detail interval',str(d),s['id'],s['f'])
            if d and d['moving']:J.one(s['move']=='tracking',s['id'],'track source moving hand or use honest broader framing',s['move'],s['id'],s['f'])
        J.one(s['axis'] == V.P['stage']['axis'], s['id'], 'the camera stays on the side of the line the stage names', s['axis'], s['id'], s['f'])
        for e in s['eyelines']:
            if e['to'] in order: J.one(e['screen'] == ('right' if order.index(e['to']) > order.index(e['from']) else 'left'), f"{e['from']}|{e['to']}", 'looks to the side of the screen the other is on', e['screen'], s['id'], s['f'])
        p = S[n - 1] if n else None
        if p and (p['focus'], p['part']) == (s['focus'], s['part']) and s['size'] in share and p['size'] in share:
            q = share[s['size']] / share[p['size']]; J.one(max(q, 1 / q) >= 1.5, s['id'], f"no jump cut from {p['id']}: the same subject changes size by 1.5 times or more", f"{p['size']} to {s['size']}", s['id'], s['f'])
        if n > 1: J.one(len({(x['size'], x['angle'], x['move']) for x in S[n - 2:n + 1]}) > 1, s['id'], 'not the third shot in a row with one size, angle and move', f"{s['size']}, {s['angle']}, {s['move']}", s['id'], s['f'])


@rule('PLN-15', 'every action has its sound cue, or the reason it is silent', 'actions', 'actions', 0, 'exact', ['F5-F31'])
def sounds(V, J):
    have = {s['action']: s for s in V.P['sounds']}
    for i in V.A: s = have.get(i); J.one(s is not None and bool(s['cue']) != bool(s['silent_because']) and s['f'] == V.T[i]['effect'], i, 'a cue on the frame its effect lands, or the reason for silence', s and f"cue {s['cue']!r}, silent {s['silent_because']!r}, frame {s['f']}")


@rule('PLN-16', 'nobody stands idle without a written reason, and a long hold goes to a person', 'idle stretches', 'characters', '1.0 s; 8 s', 'plan/actions.json hold_s; gates/world_actors.py REVIEW_AFTER', ['F5-F32', 'F5-F33'])
def holds(V, J):
    J.none('no-people', 'nobody is in this story')
    try:from .continuity_obligations import hold_issues
    except ImportError:from continuity_obligations import hold_issues
    for who,span,why in hold_issues(V):J.one(False,who,'source-bound hold intent and unique exact interval',why,V.shot_at(span[0]),span)
    for who, runs in idle_runs(V).items():
        J.n += 1; J.units.append(who)
        for a, b in runs:
            J.one(any(x['who'] == who and x['f'][0] <= a and x['f'][1] >= b for x in V.P['holds']), who, 'a reason for doing nothing', f'nothing to do on frames {a} to {b}, and no reason given', V.shot_at(a), [a, b])
            J.one(b - a <= LIMIT['hold_review_s'] * FPS, who, f"no hold over {LIMIT['hold_review_s']:g} s", f'{(b - a) / FPS:.1f} s of holding: a person judges whether it reads as meant', V.shot_at(a), [a, b], review=True)


@rule('PLN-17', 'a look lands: eyes open on what is looked at, and a shared look goes both ways in one shot', 'looks', 'look, notice', 0, 'exact', ['F5-F34', 'F5-F35'])
def looks(V, J):
    J.none('none-in-plan', 'nobody looks at anybody or anything in this story')
    for i, a in V.A.items():
        if a['verb'] not in ('look', 'notice') or a['target'] is None: continue
        st = V.after[i]['people'][a['actor']]; f = V.T[i]['f']; sh = V.shot_at(V.T[i]['effect'])
        J.one(st['eyes'] == 'open' and st['attention'] == a['target'], i, f"{a['actor']} looks at {a['target']} with open eyes", f"eyes {st['eyes']}, on {st['attention']}", sh, f)
        if not a['mutual']: continue
        pair = f"{a['actor']}|{a['target']}"; J.one(any(b['actor'] == a['target'] and b['target'] == a['actor'] and b['verb'] == a['verb'] and b['mutual'] for b in V.A.values()), pair, 'the look is returned', 'it is not', sh, f)
        E = {(e['from'], e['to']): e for s in V.P['shots'] if s['id'] == sh for e in s['eyelines']}; x, y = E.get((a['actor'], a['target'])), E.get((a['target'], a['actor']))
        J.one(bool(x and y) and x['screen'] != y['screen'] and x['eyes'] == y['eyes'] == 'open', pair, 'both eyelines in one shot, eyes open, facing each other', f'{x}; {y}', sh, f)


def review_subject(P):
    """what a signed review of a reading covers: the story, who read it, everything that was read, and what stayed open. The plan made from it is not in it"""
    return sha(dict(source=P['source']['sha256'], reader={k: v for k, v in P['reader'].items() if k != 'review'}, unresolved=P['unresolved']))
def review_facts(subject, record, stamp, ns):
    return dict(ns=ns, action='reading-review', artifact='reading', sha256=subject, gate='PLN-18', rule_version=RULES, decision=record.get('decision'), reason=record.get('reason'), signer=stamp.get('by'), key_id=stamp.get('key_id'), event=stamp.get('event'), time=stamp.get('time'))
def reviewed(P):
    """(the reviewer, '') if an enrolled person signed exactly this reading, else (None, why not). Anything that cannot be checked does not count"""
    r = P['reader'].get('review'); stamp = r.get('signed') if isinstance(r, dict) else None
    if r is None: return None, 'no review'
    if not isinstance(stamp, dict) or r.get('decision') != 'accept' or len(str(r.get('reason') or '')) < 8: return None, 'the review is not a signed "accept" with a reason'
    if name_of(stamp.get('by')) in {name_of(x['name']) for x in P['reader']['readers']}: return None, 'the reviewer is one of the readers'
    try:
        if str(HERE.parent / 'studio') not in sys.path: sys.path.append(str(HERE.parent / 'studio'))
        import signer
        signer.verify(review_facts(review_subject(P), r, stamp, signer.NS), stamp.get('sig'), signer.TRUST, 'reviewer'); return stamp['by'], ''
    except Exception as x: return None, f'the review does not count: {x}'
def name_of(s): return re.sub(r'\W+', '', str(s).casefold())


@rule('PLN-18', 'the plan is the one that was made: its hash, its source, the libraries and the reading all still match', 'hashes', 'plan', 0, 'exact', ['F5-F36', 'F5-F37'])
def lineage(V, J):
    P = V.P; J.one(P['plan_sha256'] == sha({k: v for k, v in P.items() if k != 'plan_sha256'}), 'plan', 'its own SHA-256', 'changed after it was sealed')
    J.one(P['source']['sha256'] == sha(P['source']['units']), 'source', "the source's SHA-256", 'the units do not match it')
    J.one(P['library'] == library_sha(), 'library', 'made with the libraries now on disk', 'a library has changed: plan again')
    J.one(P['reader']['source_sha256'] == P['source']['sha256'], 'reader', 'the reading is of this source', 'it is of another')
    R = P['reader']
    if R['worker'] == 'offline-rules': return          # every step of it is a rule, and PLN-20 reads the source again
    who, why = reviewed(P); J.evidence = dict(kind='reviewed', reviewer=who) if who else dict(kind='proxy')          # that readers agree is a sign, not a measurement
    J.one(who is not None, 'reader', 'a reading that a person with that role has reviewed and signed', f"read by {R['worker']} ({R['recorded_as']}): no rule here checks that it understood the story; {why}", review=True)


def idle_runs(V):
    """stretches of hold_s or more in which a present person has no action, or only a waiting one -> {who: [[a, b]]}"""
    out = {}; steps = [(0, V.P['opening'])] + [(V.T[i]['effect'], V.after[i]) for i in V.order]
    for who in sorted(V.people):
        idle = [True] * V.N
        for i, a in V.known():
            if a['actor'] == who and ACTIONS[a['verb']]['purpose'] != 'rest':
                for f in range(V.T[i]['f'][0], min(V.N, V.T[i]['f'][1])): idle[f] = False
        for (a, st), nxt in zip(steps, steps[1:] + [(V.N, None)]):
            if not st['people'][who]['present']:
                for f in range(a, min(V.N, nxt[0])): idle[f] = False
        runs = []; a = None
        for f, x in enumerate(idle + [False]):
            if x and a is None: a = f
            if not x and a is not None:
                if f - a >= LIMIT['hold_s'] * FPS: runs.append([a, f])
                a = None
        out[who] = runs
    return out


def check(plan):
    """every rule over the plan. A rule that cannot run is a FAIL of that rule, never a silence"""
    F = []; V = None; broken = None; art = sha(plan); parents = sha([(plan.get('source') or {}).get('sha256'), plan.get('library')] if isinstance(plan, dict) else None)
    for id, r in RULE.items():
        J = Judge(id, r['reg']['unit']); need = None
        try:
            if id == 'PLN-01': r['fn'](plan, J)
            else:
                if V is None and broken is None:
                    try: V = View(plan)
                    except Exception as x: broken = f'{type(x).__name__}: {x}'
                if V is None: raise ValueError(f'the plan cannot be replayed ({broken})')
                r['fn'](V, J)
        except Exception as x: J.F.append(rec(id, 'FAIL', 'plan', 'the rule can be judged', f'could not be judged: {type(x).__name__}: {x}')); need = J.n + 1
        if not J.F: J.F.append(rec(id, 'PASS' if J.n else 'NOT APPLICABLE' if J.na else 'NEEDS REVIEW', 'plan', r['reg']['purpose'], f'{J.n} {J.unit} judged' if J.n else f'no {J.unit} to judge'))
        if J.na and not J.n: J.F[-1]['reason'] = J.na
        every = sorted(set(J.units))
        for f in J.F:
            f['units'] = every if f['entity'] == 'plan' and f['verdict'] == 'PASS' else [f['entity']]
            f.update(key='|'.join((id, f['entity'], str(f['frames'] or 'plan'), 'plan', FORMAT, parents, art, RULES, 'schema-' + VERSION)), unit=J.unit, covered=[J.n, need or J.n],
                     evidence=dict({'kind': 'measured'}, artifact='plan', sha256=art, checker='plan/schema.py', checker_version=VERSION, source=(plan.get('source') or {}).get('sha256') if isinstance(plan, dict) else None, **J.evidence))
        F += J.F
    seen = {}
    for f in F: seen[f['key']] = n = seen.get(f['key'], 0) + 1; f['key'] += f' #{n}' if n > 1 else ''
    return F
REGISTRY = [r['reg'] for r in RULE.values()]


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit('usage: python3 plan/schema.py PLAN.json')
    F = check(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))); v = verdict(F)
    for f in F: print(f['rule'], f['verdict'], f['entity'], '|', f['observed'], '| expected:', f['expected'])
    print(f'plan ({RULES}): {v}'); sys.exit(dict(PASS=0, FAIL=1).get(v, 3))
