"""STORY INPUT: typed text, or a chapter's manifest + panel records + shot seed, brought into one source form; and the readers that turn
a source into a reading. A reading says who, what and where, in the plan's own terms. It has no shot, camera, time or length in it.

  text_source(text, title)                       units are sentences, ids 000_001, 000_002 ... (page 000: no page)
  chapter_source(manifest, seed, lines=None)     units are panels, ids as in the manifest (page_panel)
                                                 lines: {panel: [{text, speaker, kind}]} when the caller has the balloon words
  OfflineReader().read(source) -> reading        rules and word lists only: no model, no network
  ModelReader(name, ask).read(source)            a language-model worker. ask(request) is supplied by the caller; this file calls nothing
  ReplayReader(envelope).read(source)            a stored reply of such a worker, checked by its hash and against the source

WHAT THE OFFLINE READER IS. A clause reader for plain present or past tense English: subject, one of the verbs in actions.json, object,
prepositional phrases, 'and' chains, and as / while / when / before clauses. It works out who 'he' is from what bodies can do at that point
of the story (someone hanging cannot pull). It knows nothing about meaning beyond that. What it cannot place it returns in `unresolved`, with
the exact words; it does not guess an action for a verb it does not know. A plan made from such a reading is BLOCKED.

READING (reading-1)
  entities  {id, name, kind: character|prop|place|surface, sub, traits, owner, pronoun, level, count, wet, edge, present, posture, prov}
  events    {id, unit, actor, verb, read_as, target, recipient, target_part, own_hand, arrives, mutual, manner, words, expression, affects,
             already, enters, over_edge, back_onto, join: {type: next|during|with, to}, prov}          actor 'world': weather, light, effects
  facts     {id, what, value, prov}              time of day, qualities of the place
  noted     {unit, span, why}                    words that could be an action and are not one here
  choices   {id, unit, span, quote, words, candidates, chosen, by, sure, events}     a word that picks one of several, and whom it picked
  account   {unit, span, how, event, entity, of}     for every word, the field that holds it
  unresolved {unit, words, why, kind, reason}    kind: unread (blocks) | ambiguous (read one way, a person confirms) | unknown
             reason: ambiguous (the text allows more than one meaning, or leaves it open: a person decides) | unsupported (the reader lacks the word or the grammar)"""
import json, re
from pathlib import Path
try: from . import schema as X
except ImportError: import schema as X
LEX, ACTIONS, LIB = X.LEX, X.ACTIONS, X.LIB
READING = 'reading-1'; ENVELOPE = 'reader-reply-1'


# ------------------------------------------------------------------ sources
def sentences(text):
    """[(start, end)] of each sentence. A stop inside quotation marks does not end the sentence when a speech verb follows"""
    def speech_follows(i):
        rest = re.match(r"\s*((?:[A-Za-z']+\s+){0,3}[A-Za-z']+)", text[i:])
        return bool(rest) and any(v in ('speak', 'shout') for w in rest[1].lower().split() for v in X.VERB_FORMS.get(w, ()))
    out = []; a = 0; quoted = False
    for i, ch in enumerate(text):
        if ch in '"\u201c\u201d':
            quoted = ch == '\u201c' or ch == '"' and not quoted
            if not quoted and text[i - 1] in '.!?' and not speech_follows(i + 1): out.append((a, i + 1)); a = i + 1
        elif not quoted:
            stop = ch in '.!?' and (i + 1 == len(text) or text[i + 1].isspace()); gap = text[i:i + 2] == '\n\n'
            if stop or gap: out.append((a, i + 1)); a = i + 1
    out.append((a, len(text))); trimmed = []
    for a, b in out:
        while a < b and text[a].isspace(): a += 1
        while b > a and text[b - 1].isspace(): b -= 1
        if re.search(r'\w', text[a:b]): trimmed.append((a, b))
    return trimmed

def _source(kind, title, units, excluded=(), gaps=()):
    return dict(format='story-source-1', kind=kind, title=title, units=units, excluded=list(excluded), gaps=list(gaps), sha256=X.sha(units))

def text_source(text, title='untitled'):
    return _source('text', title, [dict(id=f'000_{n + 1:03d}', kind='sentence', text=text[a:b], at=[a, b]) for n, (a, b) in enumerate(sentences(text))])

def chapter_source(manifest, seed, lines=None):
    """One unit for each panel of the manifest. Its text is put together from the panel's analysis record, so every quote can be checked;
    a panel nobody analysed has only what is known of it, and says so."""
    if seed['manifest_sha256'] != manifest['manifest_sha256']: raise ValueError('the seed was made from another version of the chapter')
    shot = {p: s for s in seed['shots'] for p in s['source_panels']}; carried = {c['panel']: (s['id'], c) for s in seed['shots'] for c in s['carried']}
    left_out = {x['panel']: x for x in seed['excluded']}; units = []; excluded = []
    for p in manifest['panels']:
        i = p['short']; words = (lines or {}).get(i) or []; parts = []
        U = dict(id=i, kind='panel', role=p['role'], figures=[], elements=[], lines=[], unread_lines=0, record_sha256=(p.get('analysis') or {}).get('sha256'))
        def say(s): at = len('\n'.join(parts)) + (1 if parts else 0); parts.append(s); return at
        if i in shot:
            raw = Path(p['analysis']['path']).read_bytes(); r = json.loads(raw)
            if X.hashlib.sha256(raw).hexdigest() != p['analysis']['sha256']: raise ValueError(f'the record of {i} is not the one the manifest lists')
            U['setting_at'] = say(r.get('setting') or 'no setting given'); boxes = {tuple(a['box'] or ()): a for a in shot[i]['actors']}
            for c in r.get('characters') or []:
                who = boxes.get(tuple(float(x) for x in c.get('box') or ())); name = str(c.get('who')); now = c.get('action_now') or ''; at = say(f'{name}: {now}')
                U['figures'].append(dict(actor=who and who['actor'], level=who and who['level'], who=name, at=at, text_at=at + len(name) + 2, text=now, confidence=c.get('confidence')))
            for e in r.get('elements') or []: U['elements'].append(dict(kind=e.get('kind'), name=str(e.get('name')), at=say(str(e.get('name')))))
            words = words or [dict(text=t['text'], speaker=t.get('speaker'), kind=t.get('kind')) for t in r.get('text') or [] if t.get('text')]
            if not words: U['unread_lines'] = sum(1 for t in r.get('text') or [] if t.get('kind') in ('speech', 'thought', 'narration'))
        elif i in left_out: excluded.append(dict(unit=i, reason=left_out[i]['reason'])); say(f"left out: {left_out[i]['reason']}")
        else:
            U.update(kind='carried', onto=carried[i][0], unread_lines=0 if words else max(1, carried[i][1]['lines']))
            if not words: say(f"{U['unread_lines']} line(s) whose words are not in the manifest")
        for w in words: at = say(f"\u201c{w['text']}\u201d"); U['lines'].append(dict(at=at, text=w['text'], speaker=w.get('speaker'), kind=w.get('kind') or 'speech'))
        U['text'] = '\n'.join(parts); units.append(U)
    return _source('chapter', f"{manifest['series_id']} {manifest['chapter']}", units, excluded, seed['gaps'])


def ledger(reading):
    """every event of a reading in short: what a plan has to show. The gate reads the source again and compares this"""
    return [dict(id=e['id'], unit=e['unit'], quote=e['prov'].get('quote'), join=e['join']['type'], **{k: e[k] for k in ('actor', 'verb', 'target', 'recipient', 'target_part', 'own_hand', 'mutual', 'manner', 'expression', 'words', 'already', 'affects', 'back_onto')}) for e in reading['events']]


# ------------------------------------------------------------------ words
class Tok:
    __slots__ = ('w', 'l', 's', 'e', 'k')
    def __init__(self, w, s, k): self.w, self.l, self.s, self.e, self.k = w, w.lower().replace('\u2019', "'"), s, s + len(w), k
def tokens(text, at=0):
    """k is 'w' a word, 'q' words in quotation marks, 'p' a mark"""
    found = re.finditer(r'"[^"]*"|\u201c[^\u201d]*\u201d|[^\W\d_]+(?:[\'\u2019-][^\W\d_]+)*|\d+|_|[^\w\s]', text)
    return [Tok(m[0], m.start() + at, 'q' if m[0][0] in '"\u201c' and len(m[0]) > 1 else 'w' if m[0][0].isalnum() else 'p') for m in found]
FORM = LEX['pronouns']['form']; POSS = set(LEX['pronouns']['possessive']); SELF = set(LEX['pronouns']['reflexive']); PRON = set(LEX['pronouns']['subject'] + LEX['pronouns']['object'])
DET = set(LEX['determiners']) | {'whose'}; PREP = set(LEX['prepositions']); ADV = set(LEX['adverbs']); AUX = set(LEX['auxiliaries']); START = set(LEX['start_words']); LINKS = set(LEX['unread_links'])
TOGETHER = set(LEX['together_words']); BEFORE = set(LEX['before_words']); THEN = set(LEX['then_words']); CLAUSE = TOGETHER | BEFORE | {'after'}
MANNER = {w: k for k, W in LEX['manner'].items() for w in W}; NEG = set(LEX['negations']) | set(LEX['not_done'])
ADJ = set(LEX['adjectives']) | set(LEX['telling']) | set(LEX['expressions']) | {w for W in LEX['qualities'].values() for w in W} | set(LEX['materials']) | {w for w in MANNER if not w.endswith('ly')}
BARE = {w for a in ACTIONS.values() for w in a['words']} - {w for W in LIB['irregular'].values() for w in W} - {w for w in LIB['irregular'] if w in LIB['irregular'][w]}
LIGHT_ = {f for w in LIB['light_verbs'] for f in X.forms(w)}
PLACES = {w: k for k, W in LEX['places'].items() for w in W}; SURFACES = set(LEX['surfaces']); FIXTURES = set(LEX['fixtures']); COLOURS = {w for W in LEX['sides']['colour'] for w in W}; WORLD = {w: k for k, W in LEX['world'].items() for w in W}
PARTS = set(LEX['parts_of_place']); PEOPLE = set(LEX['relations']) | set(LEX['people']); BODY = LEX['body']; NUM = LEX['numbers']; TIMES = LEX['times']; MOVING = set(LEX['moving_words'])
KNOWN = set(X.VERB_FORMS) | DET | POSS | PRON | SELF | PREP | ADV | AUX | START | LINKS | CLAUSE | THEN | NEG | ADJ | set(MANNER) | set(NUM) | set(TIMES) | MOVING | set(LEX['stop'])
THINGS = SURFACES | FIXTURES | set(LEX['worn']) | set(LEX['loose']) | set(LEX['objects']); NOUNS = PEOPLE | set(PLACES) | THINGS | set(BODY) | set(WORLD) | set(LEX['weak_nouns'])
GENDER = {w: p for p, W in LEX['gendered'].items() for w in W}
LIGHT = LIGHT_; MUTUAL = {f for w in LEX['mutual_verbs'] for f in X.forms(w)}; CALM = {f for w in LEX['world_verbs']['calm'] for f in X.forms(w)}
TRAVEL = ('walk', 'run', 'step', 'carry', 'climb', 'enter', 'leave', 'jump'); STILL = ('sit', 'rise', 'kneel', 'crouch', 'lie', 'wait'); PLACED = ('put_down', 'throw', 'give', 'offer', 'drop')
FACING = ('look', 'listen', 'notice', 'turn', 'point', 'shout', 'speak', 'smile', 'nod', 'wave', 'laugh', 'shake_head', 'lunge', 'flinch', 'reach')
OTHERWARD = ('grip', 'touch', 'hit', 'pull', 'push', 'hold', 'take', 'reinforce', 'lift', 'hug')
POSTURE = dict(sit='sitting', rise='standing', kneel='kneeling', crouch='crouching', lie='lying', wait='standing')
SWEEP = {f for x in ('send', 'sweep', 'make', 'lift', 'scatter', 'tear') for f in X.forms(x)} | {'sent', 'swept', 'made', 'tore'}
PLAIN = set(X.PLAIN); SAID_ADV = set(LEX['kept_adverbs']); NEAREST = {f: w for w in LEX['nearest_only'] for f in X.forms(w)}; DIRECT = {f for w in LEX['direct_objects'] for f in X.forms(w)}; GOES = {v: set(W) for v, W in LEX['goes_with'].items()}
class Words(str):
    """words of the source that remember which characters they are"""
    span = None
NO_AIM = ('out of', 'with', 'from', 'of', 'out', 'for', 'about', 'after')
TOWARD = ('to', 'toward', 'towards', 'at', 'into', 'onto', 'on', 'in')

def noun(e):
    """the noun of an entity: its name without the number that tells it from another of the same kind"""
    w = [x for x in e['name'].lower().split() if not x.isdigit()]; return X.stem(w[-1]) if w else ''

class NP:
    """a noun phrase: the tokens a..b, its determiner, adjectives, head noun and number, where the noun ends, and what stands behind it: 'of ...', or a mark such as 'in red'"""
    def __init__(self, a, b, det=None, adjs=(), head='', num=None, name=False): self.a, self.b, self.end, self.det, self.adjs, self.head, self.num, self.name, self.of, self.also, self.ids, self.part, self.fresh, self.mods, self.pick = a, b, b, det, list(adjs), head, num, name, None, None, [], None, False, [], None


# ------------------------------------------------------------------ the offline reader
class OfflineReader:
    worker = 'offline-rules'

    def read(self, source):
        self.E = {}; self.ev = []; self.facts = []; self.noted = []; self.un = []; self.passive_states=[]
        self.rows = []             # the account: for every word of the source, what in the reading holds it
        self.choices = []          # every word that picked out one of several, and whom or what it picked
        self.marks = {}            # the words each person or thing has been told apart by
        self.sets = []; self.apart = set(); self.other = None          # people introduced as a number; those of them who have done something alone; who 'the other' was
        self.group = []            # people introduced together: 'one', 'the other', 'both'
        self.last = []             # who the last action was about
        self.recent = []           # people in the order they were spoken of
        self.things = []           # things in the order they were acted on, for 'it'
        self.named = []            # (unit, thing) for every thing named
        self.u = None
        self.met = {}; self.text = ' '.join(u['text'] for u in source['units']); self.fresh_sentence = False
        self.place = None
        self.sim = X.Sim(dict(people={}, things={}, world=dict(ground='ground', surfaces={}, wind='calm', sky='clear', light_level='steady')))
        for u in source['units']:
            self.near_units = {u['id']} | ({self.u['id']} if self.u else set()); self.u = u; self.used = set(); self.said = []; self.held = set(); self.pending = []
            if any(x['unit'] == u['id'] for x in source['excluded']): continue
            if u['kind'] == 'sentence': self.sentence(tokens(u['text']))
            else: self.panel(u); self.account_panel(u)
        self.levels(source)
        return dict(format=READING, source_sha256=source['sha256'], worker=self.worker, recorded_as='computed', entities=list(self.E.values()), events=self.ev, facts=self.facts, noted=self.noted, unresolved=self.un, account=self.rows, choices=self.choices, **(dict(relations=self.passive_states) if self.passive_states else {}))
    def levels(self, source):
        """how much a person does decides how near the story they stand; a chapter's cast list decides first"""
        def does(c): return sum(1 for e in self.ev if e['actor'] == c['id'] and not e['already'] and ACTIONS[e['verb']]['purpose'] != 'rest')
        rest = [c for c in self.E.values() if c['kind'] == 'character' and c['level'] is None]
        for c in rest: c['level'] = 'side' if does(c) > 1 else 'background'
        if source['kind'] == 'text':
            for c in sorted((c for c in rest if c['level'] == 'side'), key=lambda c: -does(c))[:2]: c['level'] = 'lead'

    # ---- small helpers
    def quote(self, a, b, T): q = Words(self.u['text'][T[a].s:T[b - 1].e]); q.span = (T[a].s, T[b - 1].e); return q
    def claim(self, T, at, how, event=None, entity=None, of=None):
        """enter the words at these positions in the account: which field of which event, person, thing or fact holds them"""
        for i in [at] if isinstance(at, int) else at:
            r = dict(unit=self.u['id'], span=[T[i].s, T[i].e], how=how, event=event, entity=entity, of=of)
            if r not in self.rows: self.rows.append(r)
            self.held.add(T[i].s)
    def src(self, a, b, T): return dict(kind='source', unit=self.u['id'], span=[T[a].s, T[b - 1].e], quote=self.quote(a, b, T))
    def use(self, a, b): self.used.update(range(a, b))
    def fail(self, words, why, kind='unread', reason=None):
        if kind == 'unread' and getattr(words, 'span', None): self.said.append(words.span)          # only words that are said to be unread count as said
        x = dict(unit=self.u['id'], words=str(words), why=why, kind=kind, reason=reason or X.REASON[kind])
        if x not in self.un: self.un.append(x)
    def people(self): return [i for i, e in self.E.items() if e['kind'] == 'character']
    def add(self, kind, name, prov, **k):
        base = i = re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_') or kind; n = 2
        while i in self.E or i == 'world': i = f'{base}_{n}'; n += 1
        self.E[i] = dict(id=i, name=name, kind=kind, sub=None, traits=[], owner=[], pronoun=None, level=None, count=1, wet=False, edge=None, present=True, posture=None, marks=[], prov=prov); self.E[i].update(k); self.marks[i] = list(self.E[i]['marks'])
        if kind == 'character': self.sim.people[i] = X.person('ground')
        elif kind == 'prop': self.sim.things[i] = X.thing('ground')
        return i
    def fact(self, what, value, prov):
        if what == 'time of day' and any(f['what'] == what and f['value'] != value for f in self.facts): self.fail(prov['quote'], 'a second time of day: time has passed, and one plan is one scene', 'ambiguous', reason='unsupported')
        if not any(f['what'] == what and f['value'] == value for f in self.facts): self.facts.append(dict(id=f'fact{len(self.facts) + 1}', what=what, value=value, prov=prov))

    # ---- what a word is here
    def verbish(self, T, i):
        """can the word be a verb the library knows, here with the words after it"""
        if T[i].k != 'w': return False
        l = T[i].l; near = [T[j].l for j in range(i + 1, min(len(T), i + 5))]
        return l in X.VERB_FORMS or l in LIGHT and any(w in LEX['verb_nouns'] for w in near) or any(X.stem(s) in map(X.stem, near) for s, _ in X.PHRASE_FORMS.get(l, ()))
    def noun_here(self, T, i, lo=0):
        """is a word that could be a verb a noun or an adjective here: what stands before it decides"""
        l = T[i].l; j = i - 1
        if j < lo or T[j].k != 'w': return False
        while j >= lo and T[j].k == 'w' and T[j].l not in PREP and (T[j].l in ADJ or T[j].l not in NOUNS and T[j].l.endswith(('ed', 'ing'))): j -= 1
        if j < lo or T[j].k != 'w': return False
        p = T[j].l; described = j < i - 1
        if described and i - j == 2 and l.endswith(('s', 'ed')) and self.stands_alone(T, j, i): return False
        if p in NUM: return described or NUM[p] > 1 and l.endswith('s') or NUM[p] == 1 and j > lo and T[j - 1].l in PREP          # 'with one hand'
        return p in DET or p in POSS or p in PREP - ADV and p != 'to'
    def stands_alone(self, T, j, i):
        """'the boy in red falls', 'the one on the left stops', 'the first leaves': one describing word with no noun after it, so what follows is a verb"""
        w = T[j + 1].l; after = T[i + 1] if i + 1 < len(T) else None
        if T[j].l == 'in': return w in COLOURS
        if T[j].l != 'the' or after is not None and after.k == 'w' and (after.l in AUX or after.l in X.VERB_FORMS and after.l.endswith(('s', 'ed'))): return False
        return w in ('left', 'right') and j > 0 and T[j - 1].l == 'on' or bool(self.group) and w in LEX['telling'] + ['other'] and w not in ('left', 'right', 'same')
    def strange(self, T, i):
        """a word the lists do not have, standing where a verb stands: said to be unread, never taken for a thing"""
        t = T[i]; p = T[i - 1] if i else None; n = T[i + 1] if i + 1 < len(T) else None
        if t.k != 'w' or p is None or t.w[0].isupper() or t.l in KNOWN or self.verbish(T, i) or X.stem(t.l) in NOUNS or any(X.stem(t.l) == noun(e) for e in self.E.values()): return False
        person = p.k == 'w' and (X.stem(p.l) in NOUNS and p.l not in ADJ or p.l in PRON - POSS or p.w[0].isupper() and p.l not in DET | POSS or any(X.stem(p.l) == noun(e) for e in self.E.values()))
        chained = (p.l == ',' or p.l in THEN | ADV) and t.l.endswith(('s', 'ed')); open_ = n is None or n.k != 'w' or n.l in DET | POSS | PRON | PREP | ADV | THEN | CLAUSE | set(MANNER)
        return (person or chained) and open_
    def participle(self, T, i):
        """'carrying a tray' after a clause: the same person goes on doing it"""
        p = T[i - 1] if i else None; n = T[i + 1] if i + 1 < len(T) else None
        return T[i].k == 'w' and T[i].l.endswith('ing') and T[i].l in X.VERB_FORMS and p is not None and n is not None and n.l in DET | POSS | PRON and p.l not in DET | POSS | PREP | ADJ | AUX | THEN | START and 'stop' not in X.VERB_FORMS.get(p.l, ())
    def compound(self, T, i):
        """'the bus stop': the plain form of a verb cannot follow one single noun, so it is part of the noun"""
        if T[i].l not in BARE or i == 0 or T[i - 1].k != 'w' or X.stem(T[i - 1].l) != T[i - 1].l or T[i - 1].l not in NOUNS or T[i - 1].l in ADJ: return False
        j = i - 1
        while j >= 0 and T[j].k == 'w' and T[j].l not in DET | POSS | PREP | THEN: j -= 1
        return j >= 0 and T[j].l in (DET | POSS) - {'these', 'those', 'some'} and not (j and T[j - 1].l == 'and')
    def is_verb(self, T, i, gerund=False):
        if self.strange(T, i) or self.participle(T, i): return True
        if i>=2 and T[i].l=='hands' and T[i-1].l=='both' and T[i-2].l in ('with','in'):return False
        if not self.verbish(T, i) or self.noun_here(T, i) or self.compound(T, i): return False
        l = T[i].l; p = T[i - 1] if i else None
        if l.endswith('ing') and l not in ('spring', 'fling', 'bring', 'swing'): return gerund or p is None or p.k != 'w' or p.l in AUX | {'and', 'then'} | START
        return True

    # ---- noun phrases
    def np(self, T, i, end):
        """the noun phrase starting at token i, or None"""
        a = i; det = num = None
        if i >= end or T[i].k != 'w': return None
        l = T[i].l
        if l=='both' and i+1<end and T[i+1].l=='hands':return NP(a,i+2,det='both',head='hands')
        if l in SELF: return NP(a, i + 1, head=l)
        if l in PRON:
            owns = l in POSS and i + 1 < end and T[i + 1].k == 'w' and T[i + 1].l not in PREP | ADV | THEN | CLAUSE | DET | POSS | PRON | SELF | NEG and not (self.verbish(T, i + 1) and X.stem(T[i + 1].l) not in NOUNS)
            if not owns: return NP(a, i + 1, head=l)
        if l == 'each' and i + 1 < end and T[i + 1].l == 'other': return NP(a, i + 2, head='each other')
        if l == 'both': j = i + 1 + (i + 1 < end and T[i + 1].l in DET); return NP(a, j + 1 if j < end and X.stem(T[j].l) in PEOPLE else i + 1, head='both')
        if l in DET or l in POSS: det = l; i += 1
        if i < end and T[i].l == 'other' and det == 'the' and (i + 1 == end or T[i + 1].k != 'w' or self.verbish(T, i + 1)): return NP(a, i + 1, det, head='other')
        if i < end and T[i].l in NUM: num = NUM[T[i].l]; i += 1
        words = []
        while i < end and T[i].k == 'w' and T[i].l not in PREP | DET | POSS | PRON | THEN | CLAUSE | AUX | NEG | LINKS:
            w = T[i].l
            if w in ADV and w not in ADJ or w in MANNER and w.endswith('ly') or words and w in MOVING: break
            if words and self.verbish(T, i) and not self.noun_here(T, i, a) and not self.compound(T, i) or words and self.strange(T, i): break
            words.append(i); i += 1
        if not words:
            n = NP(a, i, det, head='one' if num == 1 else 'two', num=num) if num else None
            if num == 1: self.behind(n, T, end)
            return n
        if any("'" in T[w].l for w in words): self.fail(self.quote(a, i, T), "whose this is: a name or noun with 's is not read")
        h = T[words[-1]]; name = h.w[0].isupper() and h.l not in NOUNS and (words[-1] > 0 or det is None)
        n = NP(a, i, det, [T[w].l for w in words[:-1]], h.l, num, name)
        odd = [w for w in n.adjs if w not in ADJ and w not in NOUNS and X.stem(w) not in NOUNS and not w.endswith(('ed', 'ing')) and w not in NUM]
        if odd and not name: self.fail(self.quote(a, i, T), f"'{odd[0]}' is not a word the reader knows: it may be the noun, and '{h.l}' its verb", 'unread' if h.l.endswith(('s', 'ed')) else 'ambiguous', reason='unsupported')
        if i + 1 < end and T[i].l == 'of':
            n.of = self.np(T, i + 1, end); n.b = n.of.b if n.of else n.b
        elif h.l == 'one' or X.stem(h.l) in PEOPLE or any(e['kind'] == 'character' and noun(e) == X.stem(h.l) for e in self.E.values()): self.behind(n, T, end)
        return n
    def behind(self, n, T, end):
        """'in red', 'in the red hat', 'with the scarf', 'on the left' behind a person: marks that tell who is meant"""
        i = n.b
        if i + 1 >= end or T[i].l not in ('in', 'with', 'on'): return
        j = i + 1 + (T[i + 1].l in DET | POSS); k = j
        while k < end and T[k].k == 'w' and T[k].l in ADJ: k += 1
        worn = k < end and T[k].k == 'w' and X.stem(T[k].l) in LEX['worn'] and T[i].l != 'on'; colour = T[i].l == 'in' and k == j + 1 and T[j].l in COLOURS; hand = T[i].l == 'on' and k == j + 1 and T[j].l in ('left', 'right')
        if worn: k += 1
        if worn or colour or hand: n.mods.append((' '.join(t.l for t in T[i:k]), i, k)); n.b = k

    # ---- who and what a phrase means
    def doubt(self, word):
        """a pronoun beside words that were not read: they may name who or what it means"""
        if any(x['kind'] == 'unread' and x['unit'] in self.near_units for x in self.un): self.fail(word, f"'{word}': something close by was not read, and this may mean that", 'ambiguous', reason='unsupported')
    def someone(self, form, act=None, not_=(), pool=None, words=None):
        """the one person a pronoun can mean: agreeing pronoun, then what their body can do now, then who was spoken of last"""
        pool = [i for i in (self.people() if pool is None else pool) if i not in not_ and self.E[i]['pronoun'] in (None, form)]
        if act:
            can = [i for i in pool if not set(self.sim.lacks(dict(act, actor=i))) & {'steady', 'off_balance', 'conscious'}]; pool = can if can and all(self.sim.people[i]['held_by'] for i in pool if i not in can) else pool          # one who hangs in another's grip cannot be the one who pulls
        if not pool: return None
        best = [i for i in pool if self.E[i]['pronoun'] == form] or pool; i = next((x for x in self.last + self.recent[::-1] if x in best), best[-1])
        if len(pool) == 1: self.doubt(words or form)
        if len(pool) > 1: self.fail(words or form, f"'{form}' could be {' or '.join(self.E[x]['name'] for x in pool)}; read as {self.E[i]['name']}", 'ambiguous')
        if form in ('he', 'she'): self.E[i]['pronoun'] = form
        return i
    def both(self, owns=False):
        near = {i for u, i in self.named if u in self.near_units}; many = [i for i in near if any(t == 'more than one' or t.endswith(' of them') for t in self.E[i]['traits'])]
        if many and not owns: self.fail('they / them / their', f"could be the {self.E[many[0]]['name']}; read as people", 'ambiguous')
        self.doubt('they / them / their')
        if len(self.group) == 2: return list(self.group)
        one = [i for i in dict.fromkeys(reversed(self.recent)) if self.E[i]['pronoun'] != 'they']; who = sorted((one if len(one) > 1 else list(dict.fromkeys(reversed(self.recent))))[:2], key=self.people().index)
        if len(self.people()) > 2: self.fail('they / both', f"could be any of {len(self.people())} people; read as {' and '.join(self.E[i]['name'] for i in who)}", 'ambiguous')
        return who
    def resolve(self, n, T, role, act=None, subject=()):
        """a noun phrase -> (ids, body part or None). role: subject, object, or the preposition it stands after"""
        if role == 'subject' and (self.u['id'], n.a, n.b) in self.met:
            ids, first = self.met[self.u['id'], n.a, n.b]; n.ids, n.part, n.also, n.pick, n.head = first.ids, first.part, first.also, first.pick, first.head; return ids, None
        first = self.resolve(n.also, T, role, act)[0] if n.also else []; ids, part = self.meaning(n, T, role, act, subject); n.ids, n.part = ids, part; self.inside(n, T)
        ids = list(dict.fromkeys(first + ids)); self.group = ids if first else self.group; things = [i for i in ids if i in self.E and self.E[i]['kind'] == 'prop']
        self.named += [(self.u['id'], i) for i in things]
        if n.head != 'it' and role in ('object', 'subject'): self.things += things
        return ids, part
    def inside(self, n, T):
        """the words of a noun phrase before its noun, and the 'of' after it: each is entered where the thing or person it describes holds it"""
        head = n.end - 1; e = self.E.get(n.ids[0]) if n.ids else None
        if n.pick and 'at' in n.pick: self.claim(T, n.pick.pop('at'), 'picked', entity=n.pick['chosen'], of=n.pick['id'])
        if e is None or n.head in PRON | SELF | {'each other', 'one', 'other', 'both', 'two'}: return
        for words, a, b in n.mods:
            if words in e['traits'] and not n.pick: self.claim(T, range(a, b), 'trait', entity=e['id'])
        for j in range(n.a, head):
            w = T[j].l
            if n.pick and w in n.pick['words']: continue          # held by the choice it made
            if w in POSS and n.part is None:
                for o in e['owner']: self.claim(T, j, 'owner', entity=o, of=e['id'])
            elif n.part is not None: continue          # 'his left hand': only what the event holds is entered, by whoever makes it
            elif w in NUM: self.claim(T, j, 'count', entity=e['id'])
            elif w in ('another', 'other', 'this', 'that', 'these', 'those') or w.endswith('ing') and w in X.VERB_FORMS and w not in e['traits'] or w in e.get('alias', ()): self.claim(T, j, 'named', entity=e['id'])
            elif w not in DET | POSS or w == 'some':
                if w not in e['traits']:
                    if w not in ADJ and w not in NOUNS and not w.endswith(('ed', 'ing')): continue
                    e['traits'].append(w)
                    if not n.fresh: self.fail(self.quote(n.a, n.b, T), f"'{w}' is said of {e['name']} only here; read as true all along", 'ambiguous')
                self.claim(T, j, 'trait', entity=e['id'])
        if n.of and 'of ' + n.of.head in e['traits']: self.claim(T, (n.of.a - 1, n.of.b - 1), 'trait', entity=e['id'])
    def settle(self, T, events, fields):
        """enter the nouns of an event under the field that holds them; a noun no field holds stays out of the account, and is then said to be unread"""
        for n, field in fields:
            for m in (n, n.also) if n.also else (n,):
                end = m.end
                for e in events:
                    if m.pick and any(i == e[field] or isinstance(e[field], list) and i in e[field] for i in m.ids) and dict(event=e['id'], field=field) not in m.pick['events']: m.pick['events'].append(dict(event=e['id'], field=field))
                    if field != 'actor' and len(m.ids) > 1 and not e['mutual'] and not (isinstance(e[field], list) and set(m.ids) <= set(e[field])): continue          # 'toward them': one target does not hold two people
                    v = e[field]; hit = [i for i in m.ids if i == v or isinstance(v, list) and i in v]
                    if not hit or m.part is not None and not e['target_part']: continue
                    for i in hit: self.claim(T, [j for j in range(m.a, end) if not (m.pick and T[j].l in m.pick['words'])] if m.head in PRON | SELF | {'each other', 'one', 'other', 'both', 'two'} else end - 1, field if m.part is None else 'target_part', event=e['id'], entity=i)
                    if m.part is not None and m.det in POSS: self.claim(T, m.a, field, event=e['id'], entity=hit[0])
    def meaning(self, n, T, role, act, subject):
        n.fresh = False
        self.use(n.a, n.b); h = n.head; s = X.stem(h); subject = list(subject); n.pick = None
        if h in LEX['telling'] and n.det == 'the' and self.group and role in ('subject', 'object') and h not in ('left', 'right') + (() if role == 'subject' else tuple(LEX['ordinals'])): n.head = h = s = 'one'          # 'the first stands'
        if h in SELF: return subject, None
        if h == 'each other': return [i for i in self.both() if i not in subject] or subject, None
        if h in ('both', 'two', 'they', 'them'):
            who = self.both()
            if len(who) < 2: self.fail(h, 'two or more people are meant and the story has not named them')
            return who, None
        if h == 'it':
            if not self.things: self.fail(h, 'nothing has been named that it can mean'); return [], None
            near = list(dict.fromkeys(i for u, i in self.named if u in self.near_units)); it = self.things[-1]
            self.doubt(h)
            if len(set(near) | {it}) > 1: self.fail(h, f"'it' could be {' or '.join(self.E[i]['name'] for i in near)}; read as {self.E[it]['name']}", 'ambiguous')
            return [it], None
        if h in PRON: i = self.someone(FORM[h], act if role == 'subject' else None, () if role == 'subject' else subject, words=h); return ([i] if i else []), None
        if h in ('one', 'other'):
            words = self.telling(n, T)[0]
            if h == 'one' and words == ['one'] and role != 'subject' or not self.group: self.fail(self.quote(n.a, n.b, T), 'one of what is not read'); return [], None
            i = self.pick(self.group, n, T, subject, self.heaps() if act is None or 'prop' in ACTIONS[act['verb']]['actor' if role == 'subject' else 'target'] else []); return ([i] if i else []), None
        owner = self.owner(n, h, role, act, subject)
        if h in BODY and role == 'subject': self.fail(self.quote(n.a, n.b, T), 'a part of the body acts: whose act that is, is not read'); return [], None
        if h in BODY and owner: return owner, BODY[h]
        if h in BODY and role == 'object': self.fail(self.quote(n.a, n.b, T), 'whose this is, is not said'); return [], None
        if h in PARTS and n.of and X.stem(n.of.head) in PLACES: return self.resolve(n.of, T, 'in')[0], None
        if h in PARTS and self.place and not n.of: return [self.place], None
        if s in LEX['weak_nouns']: self.fail(self.quote(n.a, n.b, T), 'not a thing that can be held or placed; what it means here is not read'); return [], None
        known = [i for i, e in self.E.items() if s == noun(e) or s in e.get('alias', ())]
        doing = next((w for w in n.adjs if w.endswith('ing') and w in X.VERB_FORMS), None)
        drawn = any(X.stem(e['name'].split()[-1].lower()) == s for e in self.u.get('elements', ()) if e['name'].split())          # a panel's record lists what is drawn: 'a cup' in it is that cup
        plural = h != s and not n.name and s not in LEX['groups']; heap = lambda i: self.E[i]['count'] > 1 or any(t == 'more than one' or t.endswith(' of them') for t in self.E[i]['traits'])
        if known and not drawn and n.det not in ('a', 'an', 'another') and not n.num:
            if 'other' in n.adjs and (plural or len(known) < 2): self.fail(self.quote(n.a, n.b, T), 'others than those already met: who or what they are is not read'); return [], None
            if plural and self.E[known[0]]['kind'] == 'character' and len(known) > 1 and not set(n.adjs) & set(LEX['telling']): return known, None
            if plural and not any(heap(i) for i in known): self.fail(self.quote(n.a, n.b, T), 'more than one is meant, and the story has named one'); return [], None
            if not plural and all(heap(i) for i in known) and s not in LEX['groups']: self.fail(self.quote(n.a, n.b, T), 'one is meant, and the story has named several', 'ambiguous')
        if owner and n.det in POSS and known and not drawn:          # 'her bag' is not the bag that is his
            known = [i for i in known if not self.E[i]['owner'] or set(owner) <= set(self.E[i]['owner'])]
            if s in LEX['relations']: known = [i for i in known if i not in owner] or known          # nobody is their own brother
            for i in known[:1]: self.E[i]['owner'] = self.E[i]['owner'] or list(owner)
        some = [i for i in known if any(i in x for x in self.sets)] if n.det in ('a', 'an', 'another') and not drawn else []
        if some and n.det == 'another' and not plural: i = self.pick(some, n, T, subject); return ([i] if i else []), None
        if some: self.fail(self.quote(n.a, n.b, T), 'read as someone new, but it may be one of those already here', 'ambiguous')
        if known and (drawn or n.det not in ('a', 'an', 'another')) and not (n.num and n.num > 1):
            if (n.adjs or n.mods or n.num == 1 and n.det is None) and self.E[known[0]]['kind'] in ('character', 'prop'):
                i = self.pick(known, n, T, subject)
                if i: return [i], None
                n.fresh = True; ids = self.new(n, T, role, act, owner); n.pick['chosen'] = ids[0] if ids else None; self.choices += [n.pick] if ids else []; return ids, None
            if n.adjs and len(known) > 1: known = [i for i in known if set(n.adjs) & set(self.E[i]['traits'])] or known
            if len(known) > 1: self.fail(self.quote(n.a, n.b, T), f"{len(known)} in the story fit these words; read as {self.E[known[0]]['name']}", 'ambiguous')
            return known[:1], None
        if s in LEX['relations'] and set(owner) & set(self.group):
            mates = [i for i in self.group if i not in owner]
            if len(mates) == 1: self.E[mates[0]].setdefault('alias', []).append(s); self.E[mates[0]]['owner'] = self.E[mates[0]]['owner'] or [o for o in owner if o not in mates]; return mates, None
        n.fresh = True; return self.new(n, T, role, act, owner), None
    def telling(self, n, T):
        """the words of a phrase that pick out who or what is meant -> (words, the tokens they are)"""
        head = n.end if n.head in ('one', 'other') else n.end - 1; at = [j for j in range(n.a, head) if T[j].l not in (DET | POSS | set(NUM)) - {'another'}]; words = [T[j].l for j in at]
        for m, a, b in n.mods: words.append(m); at += range(a, b)
        return (words, at) if words else (['one'], [next((j for j in range(n.a, n.end) if T[j].l == 'one'), n.end - 1)])
    def pick(self, pool, n, T, subject=(), heaps=()):
        """which of the pool these words mean. The choice is entered with its reason, and with whether the words settle it. None: someone or something new"""
        words, at = self.telling(n, T); names = lambda L: ' or '.join(self.E[i]['name'] for i in L); marks = [w for w in words if w not in ('one', 'other', 'another', 'same') and not X.state_word(w)]
        holds = lambda i, w: any(X.agrees(w, m) for m in self.marks[i]); against = lambda i: any(X.opposes(w, m) for w in marks for m in self.marks[i])
        alike = lambda L: any(set(L) <= set(s) for s in self.sets) and not set(L) & self.apart          # nothing yet tells these from each other, so either name will do
        said = [i for i in self.last if i in pool]; e = self.ev[-1] if self.ev else None; both = e is not None and not subject and {e['actor'], e['target']} <= set(pool) and e['actor'] != e['target']; got, sure, by = list(pool), True, 'held'; full = pool
        if 'same' in words: got = said or got; by = 'last_named'; sure = len(got) == 1
        if 'other' in words: got = [i for i in pool if i not in said and i not in subject]; by = 'other_than'; sure = len(said) == 1 and not both and (len(got) == 1 or bool(marks)) and (self.other is None or self.other in got)
        elif 'another' in words: got = [i for i in pool if i not in self.apart and not self.marks[i]]; by = 'other_than'; sure = 0 < len(got) < len(pool) > 2 and alike(got)
        elif words == ['one']: sure = alike(pool) and n.det is None; got = [i for i in pool if i not in self.apart] or got; by = 'first_named'
        doing = [w for w in words if X.state_word(w)]
        if doing: fit = [i for i in got if self.is_doing(i, X.VERB_FORMS[doing[0]]) or doing[0] in self.E[i]['traits']]; sure = sure and len(fit) == 1; got = fit or got; by = 'state'
        if marks:
            pool = got; hold = [i for i in pool if all(holds(i, w) for w in marks)]; free = [i for i in pool if not self.marks[i]]; order = LEX['ordinals'].get(marks[0]) if len(marks) == 1 and not any(len(set(s) & set(pool)) > 1 for s in self.sets) else None
            shared = len(pool) > 1 and any(all(any(X.agrees(w, t) for t in self.E[i]['traits']) for i in pool) for w in marks)
            if hold: got = hold; by = 'held'; sure = sure and len(hold) == 1 and (len(pool) < 3 or all(w in self.marks[hold[0]] for w in marks))
            elif order is not None and len(pool) > 1: got = pool[order:][:1]; by = 'order'; sure = sure and len(got) == 1; got = got or pool
            elif len(pool) == 1 and against(pool[0]) or free == [] and all(against(i) for i in pool):
                if n.head in ('one', 'other'): self.fail(self.quote(n.a, n.b, T), f"nobody here can be meant: {names(full)} are called otherwise"); return None
                n.pick = dict(id=f'p{len(self.choices) + 1:02d}', unit=self.u['id'], span=[T[n.a].s, T[n.b - 1].e], quote=str(self.quote(n.a, n.b, T)), words=words, candidates=list(full), chosen=None, by='new', sure=True, events=[], at=at); return None
            elif len(pool) == 1: got = pool; sure = sure and len(full) > 1; by = 'left_over' if sure else 'said_here'
            elif len(free) == 1: got = free; by = 'left_over'; sure = sure and not shared and all(against(i) for i in pool if i not in free)
            else: got = [i for i in free if i not in said] or [i for i in pool if not against(i)] or pool; by = 'first_named'; sure = sure and not shared and alike(free) and all(against(i) for i in pool if i not in free)
        if heaps and not (marks and by == 'held'): sure = False          # 'one' may be one of the cups
        if n.head in ('one', 'other'):          # with no noun, someone outside the group may be meant
            out = [i for i in self.people() if i not in full]; sure = sure and not any(i in s for i in out for s in self.sets) and not any(X.agrees(w, m) for i in out for m in self.marks[i] for w in marks)
        if any(LEX['ordinals'].get(w, 0) >= len(full) for w in marks): sure = False          # the third of two
        if not got: self.fail(self.quote(n.a, n.b, T), 'nobody is left whom this can mean'); return None
        i = got[0]
        n.pick = dict(id=f'p{len(self.choices) + 1:02d}', unit=self.u['id'], span=[T[n.a].s, T[n.b - 1].e], quote=str(self.quote(n.a, n.b, T)), words=words, candidates=list(full), chosen=i, by=by, sure=bool(sure), events=[], at=at); self.choices.append(n.pick)
        if not sure: self.fail(self.quote(n.a, n.b, T), f"'{marks[0]}' is said of {self.E[i]['name']} only here; read as true all along" if by == 'said_here' else f"the words do not settle which of {names(full)} is meant; read as {self.E[i]['name']}", 'ambiguous')
        if by == 'other_than': self.other = i
        self.apart.add(i); self.marks[i] += [w for w in marks if w not in self.marks[i]]; self.E[i]['traits'] += [w for w in marks if w not in self.E[i]['traits'] + ['last']]
        return i
    def heaps(self):
        """several things of one kind named close by: 'one' may be one of them"""
        near = {i for u, i in self.named if u in self.near_units}; return [i for i in near if any(t == 'more than one' or t.endswith(' of them') for t in self.E[i]['traits'])]
    def owner(self, n, h, role, act, subject):
        """who 'his' is"""
        if n.det not in POSS or n.det == 'its': return []
        form = FORM[n.det]
        if form == 'they': return self.both(owns=True)
        others = role == 'object' and act and act['verb'] in OTHERWARD and h in BODY          # one grips another's wrist, not one's own
        pool = [p for p in self.people() if p not in subject] if others else subject or [i for i in self.last if self.E[i]['pronoun'] != 'they'] or self.people()          # a crowd is not a 'he' or a 'she'
        i = self.someone(form, pool=pool, words=f'{n.det} {h}'); s = X.stem(h)
        others = [p for p in self.people() if p != i and self.E[p]['pronoun'] in (None, form)]; known = [e for e in self.E.values() if s == noun(e)]
        if i and others and h not in BODY and not any(i in e['owner'] for e in known) and not (s in LEX['relations'] and len(self.group) == 2 and i in self.group): self.fail(f'{n.det} {h}', f"'{n.det}' could be {self.E[i]['name']} or {self.E[others[0]]['name']}; read as {self.E[i]['name']}", 'ambiguous')
        return [i] if i else []
    def is_doing(self, i, verbs):
        c = self.sim.people.get(i)
        if c is None: return False
        if {'fall', 'slip', 'stumble'} & set(verbs): return c['balance'] != 'steady'
        return next((e['verb'] for e in reversed(self.ev) if e['actor'] == i), None) in verbs
    def new(self, n, T, role, act, owner):
        """someone or something not met before. Its kind comes from the word lists, or from the part it plays in the sentence"""
        h = n.head; s = X.stem(h); prov = self.src(n.a, n.b, T); traits = n.adjs + [m[0] for m in n.mods] + (['of ' + n.of.head] if n.of else []) + (['some'] if n.det == 'some' else [])
        if h in TIMES: self.fact('time of day', h, prov); self.claim(T, n.b - 1, 'fact', of='time of day', entity=h); return []
        if s in WORLD: return ['world']
        handled = role == 'object' and act and act['verb'] in ('grip', 'lift', 'hold', 'take')
        if s in PLACES and not handled: return [self.new_place(s, prov, traits)]
        if s in SURFACES and role not in ('object', 'subject'):
            return [self.add('surface', s, prov, traits=traits, wet=any(t in LEX['qualities']['wet'] for t in traits), sub=next((t for t in [s] + traits if t in LEX['materials']), None))]
        does = ACTIONS[act['verb']] if act and act['verb'] else None; acts = does is None or 'character' in does['actor']; helpless = does is not None and ('prop' in does['actor'] or does['purpose'] == 'fall' or act['verb'] in ('sway', 'rise', 'shiver')); suffix = re.search(r'(er|or|ist|ian|man|ant)$', s) is not None
        agent = role == 'subject' and acts and not (helpless and 'prop' in does['actor']) and s not in THINGS and s not in BODY
        if s in PEOPLE or n.name or agent:
            many = n.num or 1
            if n.name and n.a == 0 and not re.search(r'[^.!?\s"\u201c]\s+' + re.escape(T[n.end - 1].w), self.text): self.fail(self.quote(n.a, n.b, T), 'taken for a name because of its capital letter, which any first word has', 'ambiguous', reason='unsupported')
            if n.name and role not in ('subject', 'object'): self.fail(self.quote(n.a, n.b, T), 'taken for a person: it could be the name of a place', 'ambiguous', reason='unsupported')
            if n.det == 'the' and self.people(): self.fail(self.quote(n.a, n.b, T), 'nobody was called this before: read as someone new, but it may be one of those already here', 'ambiguous')
            population_unknown=not n.name and (s in LEX['groups'] and (s!='people' or n.num is None) or n.num is None and (h!=s or n.det in ('some','these','those')))
            if population_unknown:self.fail(self.quote(n.a,n.b,T),'population count and distinct identities unresolved; diagnostic marker only, no default crowd size','unread',reason='ambiguous');many=1
            if s not in PEOPLE and not n.name and not suffix: self.used -= set(range(n.a, n.b)); self.fail(self.quote(n.a, n.b, T), f"'{h}' acts, and the reader does not know what it is"); self.use(n.a, n.b); return []
            if s not in PEOPLE and not n.name and helpless: self.fail(self.quote(n.a, n.b, T), 'read as a person by the end of the word only: it could be a thing', 'ambiguous', reason='unsupported')
            whole = [T[k].w for k in range(n.a, n.end) if T[k].w[0].isupper()] if n.name else []; name = ' '.join(whole) if n.name else s; traits = [t for t in traits if t not in {w.lower() for w in whole}]; ids = [self.add('character', name + (f' {k + 1}' if many > 1 else ''), prov, traits=list(traits), pronoun='they' if population_unknown else GENDER.get(s), count=0 if population_unknown else 1, owner=list(owner), marks=[t for t in traits if t != 'some'] if many == 1 else [], **(dict(alias=[w.lower() for w in whole[:-1]]) if len(whole) > 1 else {})) for k in range(many)]
            if many > 1: self.group = ids; self.sets.append(ids)
            elif s in LEX['relations'] and len(owner) == 1: self.group = list(dict.fromkeys(owner + ids))
            return ids
        if role not in ('object', 'subject') and s not in NOUNS and n.det is None: self.used -= set(range(n.a, n.b)); return []          # 'in silence': no thing
        if s in X.VERB_FORMS and s not in NOUNS and role == 'object': self.fail(self.quote(n.a, n.b, T), f"'{h}' may be an action and not a thing"); return []
        if s not in NOUNS: self.fail(self.quote(n.a, n.b, T), f"'{h}' is not in the word list; read as a thing" + (', and it could be a place' if role in ('in', 'at', 'through', 'across', 'inside') else ''), 'ambiguous', reason='unsupported')
        if n.num and n.num > 1: traits = traits + [f'{n.num} of them']
        elif h != s and h in (s + 's', s + 'es') or h in LEX['irregular_plurals']: traits = traits + ['more than one']
        sub = 'worn' if s in LEX['worn'] else 'loose' if s in LEX['loose'] else 'fixed' if s in FIXTURES else 'held'
        return [self.add('prop', s, prov, sub=sub, traits=traits, owner=owner, marks=[t for t in n.adjs if h == s])]
    def new_place(self, s, prov, traits):
        if self.place: self.fail(prov['quote'], f"a second place; read as part of the same scene as {self.E[self.place]['name']}", 'ambiguous', reason='unsupported')
        kind = PLACES.get(s, 'outdoors'); i = self.add('place', s, prov, sub=kind, traits=traits, edge='open' if kind == 'raised' else None); self.place = self.place or i
        for t in traits: self.fact('place', t, prov)
        return i

    # ---- a sentence
    def sentence(self, T):
        mark = len(self.ev); start = self.last[:]; self.fresh_sentence = True
        if re.search(r"(^|[^\w])['\u2018]\w", self.u['text']) or self.u['text'].count('"') % 2 or any(t.l in ('?', ';', ':', '(', ')', '[', ']') for t in T): self.fail(self.quote(0, len(T), T), 'a question, a bracket, a colon or single quotation marks: how much of this is told or said is not read'); self.leftovers(T, mark); return
        for i, t in enumerate(T):
            had = t.l in ('will', 'had', 'has', 'have') and i + 1 < len(T) and T[i + 1].l in X.VERB_FORMS and not self.noun_here(T, i + 1)
            if t.k == 'w' and (t.l in LINKS or had): self.used.add(i); self.fail(self.quote(i, len(T), T), f"'{t.w}' changes when or whether this happens, or who it is about; no rule reads that")
        if self.passive_placement(T):self.leftovers(T,mark);return
        main, first, later = self.parts(T)
        # who the main clause is about is settled before a side clause, which may say 'he' or 'her' of them
        lead = self.peek_subject(T, main) if first else None
        if lead: self.last = lead
        made = [e for p in first for e in self.clauses(T, p[1], p[2])]
        if first and not lead: self.last = start
        own = self.clauses(T, main[1], main[2])
        if made and own and any(p[0] in TOGETHER for p in first): own[0]['join'] = dict(type='during', to=made[-1]['id'])
        if made and own and len(first) == 1: self.claim(T, first[0][1] - 1, 'join', event=own[0]['id'])
        for p in later: self.use(p[1], p[2]); self.fail(self.quote(p[1] - 1, p[2], T), 'whether this really happens is not said')
        self.leftovers(T, mark)
    def passive_placement(self,T):
        """Only exact opening two-noun copula support; never an action."""
        try:from . import passive_placement as PP
        except ImportError:import passive_placement as PP
        m=PP.match(self.u['text'])
        if not m or self.ev or m['target'] not in THINGS or m['target'] in LEX['worn'] or m['support'] not in FIXTURES or m['target']==m['support']:return False
        def idx(span):return next(i for i,t in enumerate(T) if [t.s,t.e]==span)
        try:ta,sa,ti,si,ci,pi=(idx(m[k+'_span']) for k in ('ta','sa','target','support','copula','prep'))
        except StopIteration:return False
        for name,art in ((m['target'],m['ta']),(m['support'],m['sa'])):
            known=[e for e in self.E.values() if e['kind']=='prop' and noun(e)==X.stem(name)]
            if art=='the' and len(known)!=1 or art!='the' and known:return False
        self.setting(T,0,ta)
        nt=self.np(T,ta,ti+1);ns=self.np(T,sa,si+1)
        if nt is None or ns is None:return False
        target=self.resolve(nt,T,'object')[0];support=self.resolve(ns,T,'object')[0]
        if len(target)!=1 or len(support)!=1:return False
        r=PP.relation(self.u['id'],self.u['text'],m,target[0]);self.passive_states.append(r)
        self.claim(T,ti,'named',entity=target[0]);self.claim(T,si,'named',entity=support[0])
        self.claim(T,[ci,pi],'placement',entity=target[0],of=support[0]);self.use(ta,si+1)
        return True
    def parts(self, T):
        """the main clause; the clauses that come first in time; the ones that come later -> each (link word, from, to)"""
        cuts = sorted({0} | {i for i, t in enumerate(T) if t.k == 'w' and t.l in CLAUSE and any(self.is_verb(T, j) for j in range(i + 1, len(T)))}); parts = []
        for a, b in zip(cuts, cuts[1:] + [len(T)]):
            link = T[a].l if T[a].k == 'w' and T[a].l in CLAUSE else None
            if link: self.used.add(a)
            comma = next((i for i in range(a, b) if T[i].l == ','), None) if link and a == 0 else None
            if comma: parts += [(link, a + 1, comma), (None, comma + 1, b)]
            else: parts.append((link, a + (1 if link else 0), b))
        main = next((p for p in parts if p[0] is None), parts[0]); side = [p for p in parts if p is not main]
        return main, [p for p in side if p[0] in TOGETHER | {'after'}], [p for p in side if p[0] in BEFORE]
    def peek_subject(self, T, part):
        i = next((i for i in range(part[1], part[2]) if self.is_verb(T, i)), None)
        n = self.subject(T, i, part[1])[0] if i is not None else None
        if n is None or n.head in PRON | {'one', 'both', 'two', 'other', 'it'} or X.stem(n.head) in WORLD: return None
        ids = self.resolve(n, T, 'subject')[0]; self.met = {(self.u['id'], n.a, n.b): (ids, n)}; return ids          # the same words, read again in the clause itself, are the same people
    def leftovers(self, T, mark):
        """what no rule used is said with its exact words, never dropped"""
        run = []; free = lambda t: t.s in self.held or any(a <= t.s and t.e <= b for a, b in self.said)
        for t in T + [Tok('.', 0, 'p')]:
            if t.k == 'q' and not free(t): self.fail(t.w, 'spoken words with nobody named as the speaker'); self.said.append((t.s, t.e))
            elif t.k == 'w' and not free(t) and t.l not in PLAIN: run.append(t)
            elif run and (t.k == 'p' or free(t)):
                q = Words(self.u['text'][run[0].s:run[-1].e]); q.span = (run[0].s, run[-1].e); self.fail(q, 'nothing in the reading holds these words'); run = []
        for t in T:
            if t.k == 'p': continue
            if t.s in self.held: continue
            self.rows.append(dict(unit=self.u['id'], span=[t.s, t.e], how='plain' if t.l in PLAIN and not any(a <= t.s and t.e <= b for a, b in self.said) else 'unresolved', event=None, entity=None, of=None))
        spans = [e['prov']['span'] for e in self.ev[mark:]]
        for i, t in enumerate(T):
            if t.k == 'w' and t.l in X.VERB_FORMS and i in self.used and not any(a <= t.s and t.e <= b for a, b in spans): self.noted.append(dict(unit=self.u['id'], span=[t.s, t.e], why='a name or a description here, not an action'))
        if len(self.ev) == mark and not any(x['unit'] == self.u['id'] for x in self.un) and not any(x['unit']==self.u['id'] for x in self.passive_states):
            here = [f for f in self.facts + list(self.E.values()) if f['prov'].get('unit') == self.u['id']]
            if here: self.event('world', 'show', self.src(0, len(T), T))
            else: self.fail(self.u['text'], 'no action or fact was found')
    def subject(self, T, v, lo):
        """the noun phrase before verb v -> (phrase or None, first token of the clause)"""
        j = v - 1
        while j >= lo and T[j].k == 'w' and (T[j].l in ADV | AUX | NEG | {'to'} | START or T[j].l in MANNER): j -= 1
        end = j + 1
        def back(j):
            while j >= lo and T[j].k == 'w' and T[j].l not in PREP | THEN | CLAUSE | LINKS and T[j].l not in TIMES and not self.is_verb(T, j):
                j -= 1
                if T[j + 1].l in DET | POSS | PRON: break
            return j
        j = back(j)
        while j - 1 >= lo and T[j].k == T[j - 1].k == 'w' and T[j].l in PREP and T[j - 1].l not in THEN and T[j - 1].l not in TIMES:          # 'the man with the hat': go on to the man
            k = back(j - 1); m = self.np(T, k + 1, end) if k < j - 1 else None
            if m and m.mods and m.b == end: j = k; continue          # 'the man in red': the words behind him belong to him
            if k == j - 1 or self.np(T, k + 1, j) is None: break
            self.setting(T, j, end); end = j; j = k
        if j >= lo and T[j].k == 'w' and T[j].l in PREP: return None, end
        n = self.np(T, j + 1, end) if j + 1 < end else None
        if n and j > lo and T[j].l == 'and' and n.head not in PRON:          # 'a man and his son run': both of them
            k = back(j - 1); m = self.np(T, k + 1, j) if k + 1 < j else None
            if m and m.b == j and (k < lo or T[k].k != 'w') and (m.name or X.stem(m.head) in PEOPLE) and (n.name or X.stem(n.head) in PEOPLE): self.used.add(j); n.also = m; return n, k + 1
        return n, (j + 1 if n else end)
    def clauses(self, T, lo, hi, given=None, gerund=False):
        """every event of the tokens lo..hi, in order"""
        T = T[:hi]; V = [i for i in range(lo, hi) if self.is_verb(T, i, gerund)]; self.lost = False
        w = next((i for i in range(lo, hi - 1) if T[i].k == 'w' and X.stem(T[i].l) in WORLD and T[i + 1].k == 'w' and T[i + 1].l not in PREP | THEN and all(T[k].k == 'w' and T[k].l in DET | ADJ for k in range(lo, i))), None)
        if w is not None: return self.weather(T, lo, w, hi)
        if not V: self.setting(T, lo, hi); return []
        made = []; at = lo
        for k, v in enumerate(V):
            n, start = self.subject(T, v, at)
            if k == 0:
                if n is None and given is None and self.fresh_sentence and not self.participle(T, v) and T[v].k == 'w': self.lost = True          # a sentence that names nobody
                self.setting(T, lo, start); small = set(LEX['stop']) | ADV | DET | AUX | THEN | CLAUSE | PREP | NEG | START | set(MANNER)
                if n is None and given is None and any(T[i].k == 'w' and i not in self.used and T[i].l not in small for i in range(lo, v)): self.lost = True          # someone stands before the verb and was not understood
            nxt = hi
            if k + 1 < len(V):
                m, s2 = self.subject(T, V[k + 1], v + 1); clean = m is not None and s2 > v + 1 and (T[s2 - 1].k != 'w' or T[s2 - 1].l in THEN); nxt = s2 if clean else V[k + 1]
            no = next((T[i].l for i in range(start, v) if T[i].l in NEG), None); j = v - 1
            while j > at and T[j].k == 'w' and (T[j].l in ADV | AUX | START or T[j].l in MANNER): j -= 1
            loose = k > 0 and n is None and T[j].k == 'w' and T[j].l not in THEN and not self.participle(T, v)          # 'turns left', 'pulls open': two verbs side by side
            if no: self.use(start, nxt); self.fail(self.quote(start, nxt, T), f"'{no}': not said to happen, so no action is planned")
            elif loose: self.use(start, nxt); self.fail(self.quote(V[k - 1], nxt, T), 'two verbs side by side: how the second belongs to the first is not read')
            elif self.strange(T, v):
                if n is not None: who = [x for x in self.resolve(n, T, 'subject')[0] if x in self.sim.people]; self.lost = not who; self.last = who or self.last
                self.use(start, nxt); self.fail(self.quote(start, nxt, T), f"'{T[v].l}' is not in the library")
            elif self.participle(T, v):
                e = self.event_at(T, v, None, nxt, None); made += e; before = T[v - 1].l; way = next((x for x in self.ev[::-1] if e and x['actor'] == e[0]['actor'] and x is not e[0]), None)
                if e and e[0]['verb'] == 'carry' and way and ACTIONS[way['verb']]['purpose'] == 'travel': e[0]['verb'] = 'hold'          # they are walking already: what this adds is the thing in their hands
                if e and self.ev[-2:-1]: e[0]['join'] = dict(type='during', to=self.ev[-len(e) - 1]['id']) if len(self.ev) > len(e) else e[0]['join']
                if X.stem(before) in PEOPLE: self.fail(self.quote(v - 1, nxt, T), 'who does this is not certain: read as the one the sentence is about', 'ambiguous', reason='unsupported')
            else: made += self.event_at(T, v, n, nxt, given)
            at = nxt
        return made
    def setting(self, T, a, b):
        """phrases outside any action: when, where, and 'the kitchen is warm'"""
        i = a
        while i < b:
            prep = T[i].k == 'w' and T[i].l in PREP; n = self.np(T, i + 1, b) if prep else self.np(T, i, b) if i not in self.used else None
            if n is None: i += 1; continue
            if prep:
                self.used.add(i); ids = self.resolve(n, T, T[i].l)[0]; self.where(T, i, n, ids)
            elif X.stem(n.head) in PLACES:
                got = self.resolve(n, T, 'in')[0]; self.claim(T, n.b - 1, 'named', entity=got[0]) if got else None; rest = [k for k in range(n.b, b) if T[k].k == 'w' and T[k].l not in THEN | AUX]
                if n.b < b and T[n.b].l in AUX and rest and all(T[k].l in ADJ for k in rest):
                    self.use(n.b, b); [(self.fact('place', T[k].l, self.src(k, k + 1, T)), self.claim(T, k, 'fact', of='place', entity=T[k].l)) for k in rest]; self.claim(T, n.b, 'fact', of='place', entity=T[rest[0]].l); return
            i = n.b
    def where(self, T, i, n, ids):
        """'in the kitchen', 'at noon', 'in the rain': the scene, its hour, its weather. True if that is all the phrase says"""
        p = T[i].l
        if n.head in TIMES and not ids: self.claim(T, i, 'fact', of='time of day', entity=n.head); return True
        if ids == ['world'] and p in ('in', 'under') and not n.adjs: h = X.stem(n.head); self.fact('weather', h, self.src(n.a, n.b, T)); self.claim(T, (i, n.b - 1), 'fact', of='weather', entity=h); return True
        if ids and ids == [self.place] and p in ('in', 'at', 'on', 'inside') and n.head not in PARTS: self.claim(T, (i, n.end - 1), 'named', entity=ids[0]); return True
        return False
    def weather(self, T, lo, w, hi):
        """'a gust sends leaves flying', 'the wind settles': the weather acts, and moves loose and worn things"""
        kind = WORLD[X.stem(T[w].l)]; told = [k for k in range(lo, hi) if T[k].l in MANNER]; manner = [x for k in told for x in dict.fromkeys((MANNER[T[k].l], T[k].l))]; first = v = w + 1; fields = []; ways = []
        while v < hi and (T[v].l in AUX | ADV | START | {'to'} or T[v].l in MANNER): v += 1
        if v >= hi: return []
        no = next((T[k].l for k in range(w, hi) if T[k].l in NEG), None)
        if no: self.use(lo, hi); self.fail(self.quote(lo, hi, T), f"'{no}': not said to happen, so no action is planned"); return []
        verb = 'calm' if kind == 'wind' and T[v].l in CALM else LEX['world_verbs'][kind]
        if not (verb == 'calm' or kind == 'wind' and T[v].l in SWEEP or verb in X.VERB_FORMS.get(T[v].l, ())): self.fail(self.quote(lo, v + 1, T), 'the library has no such change of weather or light'); self.use(lo, hi); return []
        self.use(lo, v + 1); moved = []; i = v + 1; doing = [w, v] + [k for k in range(first, v) if T[k].l in AUX - {'do', 'does', 'did'} and T[v].l.endswith('ing')]
        while i < hi:
            n = self.np(T, i, hi) if T[i].k == 'w' and T[i].l not in PREP | THEN else None
            if n is None:
                if T[i].l in PREP | THEN | set(MANNER): self.used.add(i)
                i += 1; continue
            ids = self.resolve(n, T, 'object')[0]; p = T[n.a - 1].l if T[n.a - 1].l in PREP else None
            if ids == ['world'] or p and self.where(T, n.a - 1, n, ids):
                if ids == ['world'] and p in ('in', 'by') and not n.adjs: doing += [n.a - 1, n.b - 1]          # 'whipping in the wind'
                i = n.b; continue
            if p and ids: manner.append(f'{p} {ids[0]}'); ways.append(n.a - 1)
            moved += ids; fields.append((n, 'affects')); i = n.b
            if any(self.E[x]['kind'] in ('prop', 'character') for x in ids) and not (i < hi and T[i].l in MOVING) and (T[v].l not in SWEEP or any(x in self.sim.people or self.sim.things.get(x, {}).get('held_by') for x in ids)): self.fail(self.quote(v, n.b, T), 'what the weather does to this is not read')
            if i < hi and T[i].l in MOVING: self.used.add(i); [(self.E[x]['traits'].append(T[i].l), self.claim(T, i, 'trait', entity=x)) for x in ids]; i += 1
        e = self.event('world', verb, self.src(lo, max(self.used & set(range(lo, hi))) + 1, T), affects=list(dict.fromkeys(moved)), manner=manner); self.claim(T, doing, 'verb', event=e['id']); self.claim(T, told + ways, 'manner', event=e['id']); self.settle(T, [e], fields); return [e]

    # ---- one verb
    def verb_of(self, T, v, hi, kind, has_object):
        """which library verb this is: a phrase first ('puts down'), then a light verb and its noun ('gives a nod'), then the word itself -> (verb, tokens it uses, noun phrase inside it)"""
        l = T[v].l; near = range(v + 1, min(hi, v + 5))
        for second, verb in X.PHRASE_FORMS.get(l, ()):
            hit = next((j for j in near if T[j].k == 'w' and X.stem(T[j].l) == X.stem(second)), None)
            if hit is None or any(T[j].k != 'w' or T[j].l in PREP - ADV - {'to'} for j in range(v + 1, hit)): continue
            return (verb, {v, hit}, None) if second in ADV | {'go'} else (verb, set(range(v, hit + 1)), self.np(T, v + 1, hi))
        if l in LIGHT:
            j = next((j for j in near if T[j].l in LEX['verb_nouns'] and self.noun_here(T, j, v + 1)), None)
            if j is not None: return LEX['verb_nouns'][T[j].l], set(range(v, j + 1)), self.np(T, v + 1, hi)
        c = [x for x in X.VERB_FORMS.get(l, ()) if kind in ACTIONS[x]['actor']]; c = [x for x in c if has_object or not ACTIONS[x]['needs_target']] or c
        return (c[0] if c else None), {v}, None
    def after_verb(self, T, v, hi, skip=()):
        """what stands after the verb -> objects, [(preposition, phrase, 'back' before it)], manner words"""
        objs, pps, manner = [], [], []; back = False; i = v + 1
        while i < hi:
            t = T[i]
            if t.l in ('and', 'then', 'but', 'or') and next((T[j].l in PREP - {'back'} for j in range(i + 1, hi) if T[j].l not in THEN | ADV - PREP), False): break          # 'at the woman and then at the door': a second aim, left unread
            if t.k != 'w' or t.l in THEN | AUX or i in skip: i += 1; continue
            if t.l in MANNER and (t.l.endswith('ly') or t.l in ('fast', 'hard', 'slow')): manner += dict.fromkeys((MANNER[t.l], t.l)); self.pending.append(i); self.used.add(i); i += 1; continue
            if t.l in PREP:
                o = self.np(T, i + 1, hi)
                if o: pps.append(('out of' if t.l == 'of' and T[i - 1].l == 'out' else t.l, o, back)); self.pending += [i - 1, i] if pps[-1][0] == 'out of' else [i]; self.used.add(i); i = o.b; back = False; continue
            if t.l in ADV:
                back = back or t.l == 'back'; self.used.add(i); i += 1
                if t.l in SAID_ADV: manner.append(t.l); self.pending.append(i - 1)
                continue
            o = self.np(T, i, hi)
            if o: objs.append(o)
            i = o.b if o else i + 1
        return objs, pps, manner
    def event_at(self, T, v, n, hi, given):
        l = T[v].l; spoken = [i for i in range(len(T)) if T[i].k == 'q' and i not in self.used]; self.used.add(v)
        begin = [i for i in range(max(0, v - 3), v) if T[i].l in START or T[i].l == 'to']; self.used.update(begin); self.pending = []; self.fresh_sentence = False; aux = [j for j in range(max(0, v - 2), v) if T[j].l in ('is', 'are', 'was', 'were')]
        # 'stops running' is one action, and says how they were moving
        gerund = v + 1 < len(T) and 'stop' in X.VERB_FORMS.get(l, ()) and T[v + 1].l.endswith('ing')
        if gerund:
            self.used.add(v + 1)
            if T[v + 1].l not in X.VERB_FORMS: self.fail(self.quote(v, v + 2, T), 'what stops is not in the library')
        _, phrase, inside = self.verb_of(T, v, hi, 'character', True)          # the 'down' of 'puts down' belongs to the verb
        objs, pps, manner = self.after_verb(T, v + (1 if gerund else 0), hi, () if inside else phrase)
        for j in range(max(next((x + 1 for x in range(v - 1, -1, -1) if T[x].k != 'w' or T[x].l in THEN), 0), v - 3), v):
            if T[j].l in MANNER and j not in self.used: manner += dict.fromkeys((MANNER[T[j].l], T[j].l)); self.pending.append(j); self.used.add(j)
            elif T[j].l in SAID_ADV: manner.append(T[j].l); self.pending.append(j)
        for j in begin:
            if T[j].l in START: manner.append(T[j].l); self.pending.append(j); aux += [j + 1] if T[j + 1].l == 'to' else []
        speech = bool({'speak', 'shout'} & set(X.VERB_FORMS.get(l, ())))
        if n is None and objs and speech and any(q < v for q in spoken): n = objs.pop(0)          # '"..." says someone'
        a = n.a if n else v; h = X.stem(n.head) if n else None
        thing = n is not None and not n.name and n.head not in PRON and (h in THINGS or any(e['kind'] == 'prop' and noun(e) == h for e in self.E.values()))
        verb, uses, inner = self.verb_of(T, v, hi, 'prop' if thing else 'character', bool(objs))
        if verb is None and h and h not in PEOPLE and not n.name and not any(e['kind'] == 'character' and noun(e) == h for e in self.E.values()): thing = True; verb, uses, inner = self.verb_of(T, v, hi, 'prop', bool(objs))
        if verb is None: self.lost = n is not None and (thing or not self.resolve(n, T, 'subject')[0]) or self.lost and n is None; self.use(a, v + 1); self.fail(self.quote(a, v + 1, T), 'the library has no such action for a thing' if thing else 'the library has no such action'); return []
        self.used |= uses; uses = uses | ({v + 1} if gerund else set()); act = dict(verb=verb)
        if inner: self.use(inner.a, inner.b); objs = [o for o in objs if o.a != inner.a]
        subj = self.resolve(n, T, 'subject', act)[0] if n is not None else given if given is not None else [] if self.lost else list(self.last)
        subj = [s for s in subj if s != 'world']
        if any(T[j].l in ('is', 'are', 'was', 'were', 'been', 'gets', 'got') for j in range(max(0, v - 2), v)) and not l.endswith('ing'):          # a passive
            by = next((p for p in pps if p[0] == 'by'), None)
            if by is None: self.fail(self.quote(a, v + 1, T), 'a passive with nobody named as doing it'); return []
            return self.make(T, uses, verb, self.resolve(by[1], T, 'subject', act)[0], subj[0] if subj else None, manner=manner, fields=[(by[1], 'actor'), (n, 'target')] if n else [(by[1], 'actor')], also=aux + [by[1].a - 1])
        self.lost = not any(s in self.sim.people for s in subj)          # 'the cup falls and hits him': whose act the second one is, is not known
        if not subj: self.use(a, hi); self.fail(self.quote(a, hi, T), 'who does this is not known'); return []
        self.last = [s for s in subj if s in self.sim.people] or self.last
        if gerund and T[v + 1].l in X.VERB_FORMS and not all([self.was(s, X.VERB_FORMS[T[v + 1].l][0], T, v) for s in subj]): self.fail(self.quote(v, v + 2, T), 'what stops was not told before')
        word = NEAREST.get(l); alone = uses - ({v + 1} if gerund else set()) == {v}; bad = next((p for p in [q[0] for q in pps] + [T[i].l for i in self.pending if i > v and T[i].l in SAID_ADV] if p not in GOES['any'] | GOES.get(verb, set())), None)
        if bad: self.use(v, hi); self.fail(self.quote(v, hi, T), f"'{T[v].l} ... {bad}' may be an expression with a meaning of its own"); return []
        if objs and objs[0].head in SELF and verb in ('brace', 'recover'): fields0 = [(objs.pop(0), 'actor')]; fields0[0][0].ids = list(subj)
        else: fields0 = []
        if objs and alone and not ACTIONS[verb]['needs_target'] and l not in DIRECT: self.use(v, hi); self.fail(self.quote(v, hi, T), f"'{T[v].l}' done straight to something is not read"); return []
        if verb == 'reinforce' and objs and not alone: self.use(v, hi); self.fail(self.quote(v, hi, T), 'an expression with a meaning of its own'); return []
        if word and alone: self.fail(self.quote(v, v + 1, T), f"read as the nearest action the library has, '{verb}'; what makes it a '{word}' is not planned", 'ambiguous', reason='unsupported')
        if objs and X.stem(objs[0].head) in BODY and verb in OTHERWARD and verb == 'lift' and objs[0].det in POSS:
            self.use(objs[0].a, objs[0].b); self.fail(self.quote(v, objs[0].b, T), 'a gesture with a part of their own body: not in the library'); return []
        k = dict(mutual=l in MUTUAL and verb in ('look', 'nod', 'smile', 'hug'), manner=manner, expression=next((x for x in inner.adjs if x in LEX['expressions']), None) if inner else None)
        target = None; fields = fields0 + ([(n, 'actor')] if n else [])
        if objs and verb in ('give', 'offer', 'throw') and len(objs) > 1:
            o = objs.pop(0); k['recipient'] = (self.resolve(o, T, 'object', None, subj)[0] or [None])[0]; fields.append((o, 'recipient'))
            if o.part or self.E.get(k['recipient'], {}).get('kind') != 'character': self.use(v, hi); self.fail(self.quote(v, hi, T), 'who receives this is not read'); return []
        if len(objs) > 1:          # 'brings him a cup': the first noun is not what is brought, so no action is planned from half of it
            for o in objs: self.use(o.a, o.b)
            self.fail(self.quote(v, objs[-1].b, T), 'two objects: which one the action is done to is not read'); return []
        if objs:
            o = objs[0]; ids, k['part'] = self.resolve(o, T, 'object', act, subj); fields.append((o, 'target')); manner += [f'by the {o.head}'] if k['part'] and k['part'] != X.stem(o.head) else []; target = ids[0] if ids else None; k['mutual'] = k['mutual'] or o.head == 'each other'
            if target in subj and k['part']:
                self.fail(self.quote(v, o.b, T), 'an action on their own body: not in the library'); return []
            if target in subj and not k['mutual']: target = None
            if verb == 'take' and k['part']: verb = 'grip'          # 'takes her hand'
            if target and self.E.get(target, {}).get('kind') not in ACTIONS[verb]['target']: self.fail(self.quote(v, o.b, T), f"'{T[v].l}' done to a {self.E[target]['kind']} is not in the library"); return []
        for pp in pps: target = self.place_phrase(T, pp, verb, act, subj, target, k, fields)
        if speech and spoken: self.used |= set(spoken); uses = uses | set(spoken); k['words'] = ' '.join(T[i].w.strip('"\u201c\u201d').strip(' ,') for i in spoken) or None
        if verb == 'leave' and target and self.E[target]['kind'] == 'prop' and objs: self.fail(self.quote(v, hi, T), 'to leave a thing behind is not in the library'); return []
        party = LEX['second_party'].get(verb) if verb != 'put_down' or 'down' not in {T[i].l for i in uses} else None
        if party and not k.get('recipient') and not (verb in ('speak', 'shout') and target): self.fail(self.quote(a, hi, T), party, 'unread' if verb == 'give' else 'unknown', reason='ambiguous')
        return self.make(T, uses, verb, subj, target, fields=fields, also=aux if l.endswith('ing') or begin else (), inner=inner, **k)
    def place_phrase(self, T, pp, verb, act, subj, target, k, fields):
        """one prepositional phrase: it may give the target, who receives, which hand, or over which edge -> the target"""
        prep, o, back = pp; s = X.stem(o.head); before = (target, dict(k))
        # A prop in the actor's own hand is not a body-part target. Bind the
        # source side (or explicitly both hands) rather than infer a default.
        if s in BODY and BODY[s]=='hand' and prep in ('in','with') and target in self.sim.things and verb in ('hold','carry','take','lift','grip','give','offer','put_down','drop','release','reach'):
            if o.det in POSS and any(self.E[x]['pronoun'] not in (None,FORM[o.det]) for x in subj):return target
            sides={x for x in o.adjs if x in ('left','right')}
            both=o.det=='both' or 'both' in o.adjs or X.stem(o.head)!=o.head
            if len(sides)>1 or both and sides:return target
            k['own_hand']='both' if both else next(iter(sides)) if sides else 'free' if 'free' in o.adjs else 'any'
            self.use(o.a,o.b)
            k.setdefault('parts',[]).extend((j,'own_hand') for j in range(o.a-1,o.b))
            return target
        if s in BODY and prep in ('by', 'with', 'in', 'on', 'across') and (prep in ('by', 'with') or target in self.sim.people and verb in ('hit', 'touch')):
            self.use(o.a, o.b); whose = subj if prep == 'with' else [target]; h = (o.of.a - 1 if o.of else o.b) - 1; both = o.det == 'both' or s != X.stem(o.head)
            if o.det in POSS and any(self.E[x]['pronoun'] not in (None, FORM[o.det]) for x in whose if x): return target          # someone else's hand: left unread
            if prep != 'with' and target: k['part'] = BODY[s]; how = 'target_part'
            elif prep == 'with' and BODY[s] == 'hand': k['own_hand'] = next((x for x in o.adjs if x in ('left','right')), 'free' if 'free' in o.adjs else 'any'); how = 'own_hand'
            else: return target
            k.setdefault('parts', []).extend((j, how) for j in range(o.a - 1, h + 1) if T[j].l not in DET - {'both'} and (T[j].l not in ADJ or T[j].l in ('free','left','right','both'))); return target
        if s in ('edge', 'side') and verb in ('fall', 'slip', 'stumble'):
            self.use(o.a, o.b); k['over_edge'] = prep in ('over', 'off'); k['manner'] = k['manner'] + [f'{prep} the {o.head}']; self.where(T, o.of.a - 1, o.of, self.resolve(o.of, T, 'on')[0]) if o.of else None
            if o.of and o.of.ids == [self.place]: self.claim(T, (o.of.a - 1, o.of.b - 1), 'named', entity=self.place)
            self.pending.append((o.of.a - 1 if o.of else o.b) - 1); return target
        x = (self.resolve(o, T, prep, act, subj)[0] or [None])[0]
        if self.where(T, o.a - 1, o, o.ids) or x is None or x == 'world' or x in subj: return target
        kind = self.E[x]['kind']
        if prep == 'with' and kind == 'character': self.fail(self.quote(o.a - 1, o.b, T), 'together with them, or with them in hand: which is not said', 'ambiguous')
        where = f'{prep} {o.head} of {x}' if o.head in PARTS else f'{prep} {x}'; door = noun(self.E[x]) in ('door', 'gate')
        if verb in TRAVEL:
            if (prep == 'into' and kind == 'place' or prep in ('through', 'into') and door) and not any(e['actor'] in subj for e in self.ev): k['enters'] = True
            if verb == 'carry' and prep in ('to', 'toward', 'towards'): k['recipient'] = x
            elif verb != 'carry' and target is None and prep not in NO_AIM:
                target = x
                if prep not in TOWARD and prep not in ('near', 'beside', 'behind', 'by'): k['passes'] = True          # across, past, along, from: not an arrival
        elif verb in PLACED and prep in TOWARD: k['recipient'] = k.get('recipient') or x
        elif verb == 'pull' and prep in ('onto', 'on', 'over') and kind in ('place', 'surface'): k['back_onto'] = x
        elif verb == 'fall' and prep in ('off', 'from', 'over'): k['over_edge'] = True
        elif target is None and (prep not in NO_AIM or (verb, prep) == ('reach', 'for')) and kind in ACTIONS[verb]['target'] and (verb in FACING or verb in STILL or prep in TOWARD + ('against', 'over', 'by', 'near')): target = x
        if prep in ('toward', 'towards'): k['passes'] = True          # on the way there, not there
        fields += [(o, f) for f in ('target', 'recipient', 'back_onto', 'where')]; plain = prep == 'to' and (target == x or k.get('recipient') == x) or prep == 'at' and target == x and verb in FACING
        k['manner'] = k['manner'] + ([] if plain else [where])          # how it lies to the thing is kept in words, even when a field holds the thing
        if plain: k.setdefault('parts', []).append((o.a - 1, 'recipient' if k.get('recipient') == x else 'target'))
        if o.head in PARTS: self.pending.append((o.of.a - 1 if o.of else o.b) - 1); self.claim(T, (o.of.a - 1, o.of.b - 1), 'named', entity=x) if o.of else None
        return target
    def make(self, T, uses, verb, actors, target, part=None, recipient=None, manner=(), words=None, expression=None, mutual=False, own_hand=None, enters=False, over_edge=False, back_onto=None, passes=False, fields=(), also=(), parts=(), inner=None):
        """the events of one verb, one for each actor, and what they do to the reader's picture of who is where"""
        out = []; prov = self.src(min(uses), max(uses) + 1, T)
        if len(actors) == 1: self.apart |= {actors[0], target} - {None}          # done alone, so these two are no longer alike
        for i in actors:
            if self.E[i]['kind'] not in ACTIONS[verb]['actor']: self.fail(prov['quote'], f"a {self.E[i]['kind']} does not {verb}"); continue
            t = target; c = self.sim.people.get(i); first = not any(e['actor'] == i for e in self.ev); use = verb; already = False
            if mutual: t = next((x for x in (actors if len(actors) > 1 else self.both()) if x != i), None)
            if t is None and verb == 'notice': t = next((e['actor'] for e in reversed(self.ev) if ACTIONS[e['verb']]['salient'] and e['actor'] not in (i, 'world')), None)
            if t is None and verb == 'reinforce' and c: t = next(iter(c['held_by']), None)
            if ACTIONS[verb]['needs_target'] and t is None: self.fail(prov['quote'], f'{verb} is done to something, and the words do not say what'); continue
            if c and verb in STILL and not {'up', 'down', 'gets'} & (set(manner) | {T[j].l for j in uses}) and (first or c['posture'] == POSTURE[verb]):          # 'sits by the window' at first sight: already sitting
                use = 'wait'; already = first
                if first: self.E[i]['posture'] = c['posture'] = POSTURE[verb]
                elif verb == 'rise' and any(x['kind'] == 'unread' for x in self.un): self.fail(prov['quote'], 'read as standing there; something before this was not read, so it may be standing up', 'ambiguous', reason='unsupported')
            elif first and ACTIONS[verb]['elastic'] and ACTIONS[verb]['purpose'] == 'work': already = True
            elif verb == 'rise' and first: self.E[i]['posture'] = 'sitting'
            if enters or verb == 'enter': self.E[i]['present'] = not first
            arrives = verb in ('walk', 'run', 'step', 'enter') and t in self.E and self.E[t]['kind'] in ('character', 'prop') and not enters and not passes
            e = self.event(i, use, prov, read_as=verb, target=t, target_part=part if t in self.sim.people else None, recipient=recipient, manner=list(dict.fromkeys(manner)), words=words, own_hand=own_hand,
                           expression=LEX['expressions'].get(expression), mutual=bool(mutual and t), already=already, arrives=arrives, enters=enters, over_edge=over_edge, back_onto=back_onto)
            if out: e['join'] = dict(type='with', to=out[0]['id'])
            out.append(e); self.enter(T, e, uses, fields, also, parts, inner)
            self.recent += [x for x in (t, i) if x in self.sim.people]
        self.last = [i for i in actors if self.E[i]['kind'] == 'character'] or self.last
        return out
    def enter(self, T, e, uses, fields, also, parts, inner):
        """the words of one event in the account"""
        said = inner.adjs if inner else (); took = [i for i in uses if T[i].k == 'w' and T[i].l not in said]; self.claim(T, took + [i for i in also if i < len(T)], 'verb', event=e['id'])
        for i in uses:
            if T[i].k == 'q': self.claim(T, i, 'words', event=e['id'])
            elif T[i].l in said and T[i].l in LEX['expressions'] and e['expression']: self.claim(T, i, 'expression', event=e['id'])
            elif T[i].l in said and T[i].l in MANNER: e['manner'] += [x for x in dict.fromkeys((MANNER[T[i].l], T[i].l)) if x not in e['manner']]; self.claim(T, i, 'manner', event=e['id'])
        held = {w for m in e['manner'] for w in m.split()}
        for i in self.pending:
            if T[i].l in held: self.claim(T, i, 'manner', event=e['id'])
        for i, how in parts:
            if e.get(how): self.claim(T, i, how, event=e['id'], entity=e[how] if how in ('target', 'recipient') else None)
        self.settle(T, [e], [f for f in fields if f[1] != 'where'])
        for n, f in fields:
            if f == 'where' and len(n.ids) == 1 and any(m.split()[-1] == n.ids[0] for m in e['manner']):
                if n.pick: n.pick['events'].append(dict(event=e['id'], field='manner'))
                self.claim(T, n.end - 1, 'manner', event=e['id'], entity=n.ids[0])
    def was(self, i, verb, T, v):
        """'stops running' corrects an earlier 'crosses', or adds a movement already going on"""
        e = next((e for e in reversed(self.ev) if e['actor'] == i and ACTIONS[e['verb']]['purpose'] == 'travel'), None)
        if e: e['verb'] = verb
        elif not any(x['actor'] == i for x in self.ev): self.event(i, verb, self.src(v, v + 2, T), already=True)
        else: return False
        return True
    def event(self, actor, verb, prov, **k):
        e = dict(id=f'e{len(self.ev) + 1:02d}', unit=self.u['id'], actor=actor, verb=verb, read_as=verb, target=None, recipient=None, target_part=None, own_hand=None, arrives=False, mutual=False, manner=[], words=None,
                 expression=None, affects=[], already=False, enters=False, over_edge=False, back_onto=None, join=dict(type='next', to=None), prov=prov)
        e.update(k); self.ev.append(e); c = self.sim.people.get(actor)
        if c and c['balance'] == 'falling' and ACTIONS[verb]['channel'] == 'legs': c.update(balance='steady', support='ground', posture='standing')          # they walk on: they had found their feet
        self.sim.apply(e)
        if c and verb in ('slip', 'stumble', 'fall'): c.update(balance='falling', support=None, posture='thrown')
        return e

    # ---- a panel
    def panel(self, u):
        mark = len(self.ev); before = len(self.un); line = u['text'].split('\n')[0]
        if 'setting_at' in u and self.place is None:
            hit = [X.stem(t.l) for t in tokens(line) if X.stem(t.l) in PLACES]
            if hit: self.new_place(hit[-1], dict(kind='source', unit=u['id'], span=[0, len(line)], quote=line), [])
        for f in u['figures']:
            name = f['who']; key = f['actor'] or name; i = next((e['id'] for e in self.E.values() if e.get('cast') == key), None)
            f_prov = dict(kind='source', unit=u['id'], span=[f['at'], f['at'] + len(name)], quote=name)
            f_id = i or self.add('character', key, f_prov, level={1: 'lead', 2: 'side'}.get(f['level'], 'background'), cast=key); self.figure_ids = getattr(self, 'figure_ids', {}); self.figure_ids[(u['id'], f['at'])] = f_id
            if f['confidence'] not in ('certain', 'likely', 'high'): self.fail(name, f"the record is {f['confidence']} who this is", 'ambiguous')
        for e in u['elements']:
            if e['kind'] in ('prop', 'weapon') and not any(x['kind'] == 'prop' and x['name'] == e['name'].lower() for x in self.E.values()): self.add('prop', e['name'].lower(), self.element(u, e), sub='held')
        self.group = [self.figure_ids[(u['id'], f['at'])] for f in u['figures']]
        for f in u['figures']:
            T = tokens(f['text'], f['text_at']); self.used = set(); self.fresh_sentence = False; n = len(self.ev); m = len(self.un)
            if T: self.figure(T, self.figure_ids[(u['id'], f['at'])])
            if len(self.ev) == n and len(self.un) == m: self.fail(f"{f['who']}: {f['text']}", 'what this figure does is not read')
        for e in u['elements']:
            if e['kind'] in ('fire', 'smoke_dust', 'energy_magic', 'light_source', 'debris'): self.event('world', 'effect', self.element(u, e), manner=[e['kind']])
        for w in u['lines']: self.line(u, w)
        if u.get('unread_lines'): self.fail(f"{u['unread_lines']} line(s)", 'the words of these lines are not in the manifest or the record', 'unknown', reason='unsupported')
        if len(self.ev) == mark and len(self.un) == before: self.event('world', 'show', dict(kind='source', unit=u['id'], span=[0, len(u['text'])], quote=u['text']))
        spans = [e['prov']['span'] for e in self.ev[mark:]]
        for m in re.finditer(r"[A-Za-z']+", u['text']):
            if m[0].lower() in X.VERB_FORMS and not any(a <= m.start() and m.end() <= b for a, b in spans) and not any(m[0].lower() in x['words'].lower() for x in self.un[before:]):
                self.noted.append(dict(unit=u['id'], span=[m.start(), m.end()], why='in a name or a description, not in an action'))
    def account_panel(self, u):
        """the parts of a panel its record gives as fields (place, names, drawn things, lines) are held as the record; what a figure does is read word by word"""
        figures = [(f['text_at'], f['text_at'] + len(f['text'])) for f in u['figures']]
        for m in re.finditer(r'\w+', u['text']):
            if not any(a <= m.start() < b for a, b in figures): self.rows.append(dict(unit=u['id'], span=list(m.span()), how='record', event=None, entity=None, of=None))
    def element(self, u, e): return dict(kind='source', unit=u['id'], span=[e['at'], e['at'] + len(e['name'])], quote=e['name'])
    def line(self, u, w):
        said = (w['speaker'] or '').lower(); who = next((e['id'] for e in self.E.values() if e['kind'] == 'character' and said and (noun(e) in said or said in e['name'].lower())), None); end = w['at'] + len(w['text']) + 2
        if who and w['kind'] == 'speech': self.event(who, 'speak', dict(kind='source', unit=u['id'], span=[w['at'], end], quote=u['text'][w['at']:end]), words=w['text'])
        else: self.fail(w['text'], f"{w['kind']}, speaker {w['speaker'] or 'not named'}: not turned into an action")
    def figure(self, T, who):
        mark = len(self.ev); self.last = [who]; cut = next((i for i, t in enumerate(T) if i and t.l in TOGETHER), len(T)); made = []
        if cut < len(T): self.used.add(cut); made = self.clauses(T, cut + 1, len(T))
        self.last = [who]; own = self.clauses(T, 0, cut, given=[who], gerund=True)
        if made and own: own[0]['join'] = dict(type='during', to=made[-1]['id'])
        self.leftovers(T, mark)


# ------------------------------------------------------------------ language-model workers
ENTITY_KEYS = set('id name kind sub traits marks owner pronoun level count wet edge present posture prov'.split())
EVENT_KEYS = set('id unit actor verb read_as target recipient target_part own_hand arrives mutual manner words expression affects already enters over_edge back_onto join prov'.split())
CHOICE_KEYS = set('id unit span quote words candidates chosen by sure events'.split())
SECTIONS = ('entities', 'events', 'facts', 'noted', 'unresolved', 'account', 'choices')
def request(source):
    """what a language-model worker is given. Everything it may answer with is named; it cannot add a verb, a camera or a time"""
    R = dict(format='reader-request-1', source=dict(sha256=source['sha256'], kind=source['kind'], units=[dict(id=u['id'], text=u['text']) for u in source['units']]),
             verbs={k: dict(actor=a['actor'], target=a['target'], needs_target=a['needs_target'], words=a['words']) for k, a in ACTIONS.items()},
             entity_fields=sorted(ENTITY_KEYS), event_fields=sorted(EVENT_KEYS), kinds=['character', 'prop', 'place', 'surface'], joins=['next', 'during', 'with'], account_how=sorted(X.HOW), reply_sections=list(SECTIONS), choice_fields=sorted(CHOICE_KEYS),
             instructions=['Return one JSON object: entities, events, facts, noted, unresolved, account. Use only the verbs listed.',
                           'account: for every word of the source one row (unit, span, how, event, entity, of) that names the field holding it; how is one of the names listed. A word nothing holds goes to unresolved.',
                           'Every entity and event quotes the exact words it comes from: unit, span [start, end) in that unit, quote.',
                           'choices: for every word or phrase that picks one of several people or things (older, first, other, in red, one) a row with the words, the candidates, the one chosen, and the event and field that use it. sure is false when the words do not settle it, and then the phrase is in unresolved too.',
                           'Work out who every pronoun means. If the text does not settle it, put the words in unresolved and say why.',
                           'Do not add a person, a thing or an event the text does not have. Do not give times, lengths, shots or cameras.'])
    R['request_sha256'] = X.sha(R); return R
def check_reading(r, source):
    """structural faults of a reading, whoever made it -> [text]"""
    F = []; units = {u['id']: u for u in source['units']}; sections = SECTIONS
    if not isinstance(r, dict) or any(not isinstance(r.get(k), list) for k in sections): return ['not a reading: a section is missing or not a list']
    ids = [e.get('id') for e in r['entities']]; kinds = {e.get('id'): e.get('kind') for e in r['entities']}; kinds['world'] = 'world'
    if len(set(ids)) != len(ids): F.append('an entity id is used twice')
    def quoted(i, p):
        u = units.get(p.get('unit')) if isinstance(p, dict) and p.get('kind') == 'source' else None; s = p.get('span') if u else None
        if not isinstance(s, list) or len(s) != 2 or not p.get('quote') or u['text'][s[0]:s[1]] != p['quote']: F.append(f'{i}: its quote does not stand in the source: {p}')
    for e in r['entities']:
        if not ENTITY_KEYS <= set(e): F.append(f"entity {e.get('id')}: lacks {sorted(ENTITY_KEYS - set(e))}"); continue
        if e['kind'] not in ('character', 'prop', 'place', 'surface'): F.append(f"entity {e['id']}: kind {e['kind']!r}")
        quoted(e['id'], e['prov'])
    seen = set()
    for e in r['events']:
        if not EVENT_KEYS <= set(e): F.append(f"event {e.get('id')}: lacks {sorted(EVENT_KEYS - set(e))}"); continue
        i = f"event {e['id']}"
        if e['id'] in seen: F.append(f'{i}: id used twice')
        if e['verb'] not in ACTIONS or e['read_as'] not in ACTIONS: F.append(f"{i}: verb {e['verb']!r} is not in the library")
        for k in ('actor', 'target', 'recipient'):
            if e[k] is not None and e[k] not in kinds or k == 'actor' and e[k] is None: F.append(f'{i}: {k} {e[k]!r} is not an entity')
        j = e['join'] if isinstance(e['join'], dict) else {}
        if j.get('type') not in ('next', 'during', 'with') or j.get('to') is not None and j['to'] not in seen: F.append(f'{i}: join {j} is not to an earlier event')
        quoted(i, e['prov']); seen.add(e['id'])
        if e['unit'] not in units: F.append(f"{i}: unit {e['unit']!r}")
        if any(not isinstance(e[k], list) or not all(isinstance(x, str) for x in e[k]) for k in ('manner', 'affects')) or any(x not in kinds for x in e['affects']): F.append(f'{i}: manner and affects are lists, and affects names entities')
        if isinstance(e['prov'], dict) and e['prov'].get('unit') != e['unit']: F.append(f"{i}: its quote is from another unit")
    for x in r['account']:
        if not isinstance(x, dict) or set(x) != {'unit', 'span', 'how', 'event', 'entity', 'of'} or x['unit'] not in units or x['how'] not in X.HOW: F.append(f'account row {x}')
    for x in r['choices']:
        if not isinstance(x, dict) or set(x) != CHOICE_KEYS or x['unit'] not in units or x['chosen'] not in kinds or not set(x['candidates']) <= set(kinds): F.append(f'choice {x}'); continue
        quoted(f"choice {x['id']}", dict(kind='source', unit=x['unit'], span=x['span'], quote=x['quote']))
        if any(set(y) != {'event', 'field'} or y['event'] not in seen or y['field'] not in EVENT_KEYS for y in x['events']): F.append(f"choice {x['id']}: names an event or field that does not exist")
    for x in r['unresolved']:
        if set(x) != {'unit', 'words', 'why', 'kind', 'reason'} or x['reason'] not in ('ambiguous', 'unsupported') or x['unit'] not in units or x['kind'] not in X.WHY_UNREAD: F.append(f'unresolved item {x}')
    return F
class ReaderError(ValueError): pass
def envelope(source, worker, reply, recorded_as):
    """a worker's reply as it is stored, to be replayed. recorded_as: 'live', or 'fixture' for one written by hand for a test."""
    return dict(format=ENVELOPE, source_sha256=source['sha256'], request_sha256=request(source)['request_sha256'], worker=worker, recorded_as=recorded_as, reply=reply, reply_sha256=X.sha(reply))
class ReplayReader:
    """reads from a stored reply. Refuses one that was changed, or that answers another source or an older library"""
    def __init__(self, stored): self.stored = stored
    def read(self, source):
        E = self.stored
        if E.get('format') != ENVELOPE or E.get('reply_sha256') != X.sha(E.get('reply')): raise ReaderError('the stored reply was changed after it was recorded')
        if E['source_sha256'] != source['sha256']: raise ReaderError('the stored reply is about another source')
        if E['request_sha256'] != request(source)['request_sha256']: raise ReaderError('the stored reply answers another request: the verb library has changed since')
        if E.get('recorded_as') not in ('live', 'fixture') or E['worker'] == OfflineReader.worker: raise ReaderError('the stored reply does not say what it is: live or a fixture, and by which worker')
        F = check_reading(E['reply'], source)
        if F: raise ReaderError('; '.join(F[:8]))
        return dict(format=READING, source_sha256=source['sha256'], worker=E['worker'], recorded_as=E['recorded_as'], **{k: E['reply'][k] for k in SECTIONS})
class ModelReader:
    """a language-model worker behind one function: ask(request dict) -> reply dict. store(envelope), if given, keeps every reply for replay"""
    def __init__(self, name, ask, store=None): self.name, self.ask, self.store = name, ask, store
    def read(self, source):
        E = envelope(source, self.name, self.ask(request(source)), 'live')
        if self.store: self.store(E)
        return ReplayReader(E).read(source)
