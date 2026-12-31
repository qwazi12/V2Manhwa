"""TWO READINGS OF ONE STORY, CHECKED AGAINST EACH OTHER. The offline reader refuses most free text; a person or a language model can read it, and
can be wrong. Here two or more readings, made by different readers, are laid side by side and only what all of them say is carried.

  request   story.request(source): everything a reader is given and must send back
  wrap      a reply with its reader's name, kind and hashes: the file this module reads
  compare   files -> the reading they agree on, and every disagreement with the exact words
  review    a person's signature on what was agreed

RULES
  - A file is refused if its hash, its source, its request, or any quote in it is wrong (story.check_reading).
  - Two files are not independent, and are refused, if they have one reader name or one content hash. A file that says it is the offline reader
    must be what that reader really gives; a file that is the offline reader's answer under another name is refused as a copy.
  - Events are matched by the words they come from, people and things by the words that introduce them. Which of 'two sisters' a reader calls
    number 1 means nothing, so the numbering that agrees best is taken; one that then still differs somewhere is a disagreement.
  - Every disagreement becomes an `unread` line, which blocks the plan. So does every line a reader left unresolved.
  - Agreement is not proof: readers can be wrong together. The result is NEEDS REVIEW (PLN-18, evidence `proxy`) until a person with the role
    of reviewer signs exactly this reading. A copied reading with a few words changed cannot be told from an independent one here.
No model and no network is called."""
import copy, datetime, itertools, sys, uuid
from pathlib import Path
try: from . import schema as X, story
except ImportError: import schema as X, story
KINDS = ('offline', 'person', 'model'); WORKER = 'compared-readings'
PARTS = {'actor': 'actor', 'verb': 'verb', 'target': 'target', 'recipient': 'recipient', 'target_part': 'part', 'own_hand': 'part', 'join': 'order'}          # how a field is named in a disagreement; any other field keeps its own name
EVENT_FIELDS = ('actor', 'verb', 'read_as', 'target', 'recipient', 'target_part', 'own_hand', 'mutual', 'manner', 'words', 'expression', 'affects', 'already', 'arrives', 'enters', 'over_edge', 'back_onto', 'join')
ENTITY_FIELDS = ('sub', 'traits', 'marks', 'owner', 'pronoun', 'count', 'wet', 'edge', 'present', 'posture')
class ReadingsError(ValueError): pass


# ------------------------------------------------------------------ the files
def wrap(source, name, kind, reply, recorded_as='live'):
    """a reply as a file: who read, how, and the hashes that tie it to the story and to the request"""
    return story.envelope(source, name, reply, recorded_as, kind)

def offline(source):
    """the offline reader's own answer, as a file"""
    r = story.OfflineReader().read(source); return wrap(source, story.OfflineReader.worker, 'offline', {k: r[k] for k in story.SECTIONS}, 'computed')

def check_file(source, E):
    """what is wrong with one file -> [text]"""
    if not isinstance(E, dict) or E.get('format') != story.ENVELOPE: return [f'not a {story.ENVELOPE} file']
    F = []; name = str(E.get('worker') or '')
    if not X.name_of(name): F.append('no reader name')
    if E.get('kind') not in KINDS: F.append(f"kind is one of {', '.join(KINDS)}, not {E.get('kind')!r}")
    if E.get('recorded_as') not in ('live', 'fixture', 'computed'): F.append('it does not say if it is live or a fixture')
    if E.get('reply_sha256') != X.sha(E.get('reply')): F.append('the reply was changed after it was recorded')
    if E.get('source_sha256') != source['sha256']: F.append('it is about another source')
    if E.get('request_sha256') != story.request(source)['request_sha256']: F.append('it answers another request: the libraries have changed since')
    if F: return F
    own = offline(source)['reply_sha256']; claims = E['kind'] == 'offline' or X.name_of(name) == X.name_of(story.OfflineReader.worker)
    if claims and E['reply_sha256'] != own: F.append('it says it is the offline reader, and that reader gives something else')
    if not claims and E['reply_sha256'] == own: F.append("it is the offline reader's answer under another name")
    try: return F + story.check_reading(E['reply'], source)
    except Exception as x: return F + [f'not a reading: {type(x).__name__}: {x}']

def independent(files):
    """[text] for every two files that cannot count as two readers"""
    F = []
    for a, b in itertools.combinations(files, 2):
        if X.name_of(a['worker']) == X.name_of(b['worker']): F.append(f"two files by one reader: {a['worker']}")
        elif a['reply_sha256'] == b['reply_sha256']: F.append(f"{b['worker']} is a copy of {a['worker']}: the same content hash")
    return F


# ------------------------------------------------------------------ who is who, and which event is which
def overlap(a, b):
    """how far two quotes are the same words: 0 apart, 1 the same"""
    if a['unit'] != b['unit']: return 0
    (p, q), (r, s) = a['span'], b['span']; both = min(q, s) - max(p, r); return both / (max(q, s) - min(p, r)) if both > 0 else 0

def pair_events(A, B, ids):
    """events of two readings matched by their words; among equal words by who does it, then the verb, then their place in the story"""
    order = {e['id']: n for n, e in enumerate(A)}, {e['id']: n for n, e in enumerate(B)}; found = []
    for a in A:
        for b in B:
            near = overlap(a['prov'], b['prov'])
            if near: found.append(((a['verb'] == b['verb']) + (a['actor'] == ids.get(b['actor'], b['actor'])), near, -abs(order[0][a['id']] - order[1][b['id']]), a['id'], b['id']))
    pairs = {}
    for *_, a, b in sorted(found, key=lambda x: (-x[0], -x[1], -x[2], x[3], x[4])):
        if a not in pairs and b not in pairs.values(): pairs[a] = b
    return pairs

def translate(value, ids):
    """a field of the other reading with its names changed to ours, in a form in which equal means equal"""
    if isinstance(value, list): return sorted(' '.join(ids.get(w, w) for w in v.split()) for v in value)
    return ids.get(value, value) if isinstance(value, str) else value

def when(events):
    """{id: (how it begins, after or during which event, everyone it happens together with)}. Which of several done together is named first means nothing"""
    E = {e['id']: e for e in events}; lead = {}
    for e in events: j = e['join']; lead[e['id']] = lead.get(j.get('to'), e['id']) if j['type'] == 'with' else e['id']
    return {i: (E[lead[i]]['join']['type'], E[lead[i]]['join'].get('to'), sorted(k for k in E if lead[k] == lead[i])) for i in E}

def event_faults(a, b, ids, pairs, times):
    """the fields in which two matched events differ -> {field: (ours, theirs)}"""
    back = {v: k for k, v in pairs.items()}; out = {}
    for k in EVENT_FIELDS:
        if k == 'join':
            x, (kind, to, group) = times[0][a['id']], times[1][b['id']]; y = (kind, back.get(to, to), sorted(back.get(i, i) for i in group))
            if x[1] in x[2] or x[1] is None or y[1] is None: x, y = (x[0], None, x[2]), (y[0], None, y[2])          # 'next' with no event named is next all the same
        elif k == 'words': x, y = a[k], b[k]
        else: x, y = translate(a[k], {}), translate(b[k], ids)
        if x != y: out[k] = (x, y)
    return out

def match_people(A, B):
    """{their id: our id}. Entities introduced by the same words are the same; several introduced by one phrase are tried in every order"""
    groups = []
    for b in B['entities']:
        ours = [a['id'] for a in A['entities'] if a['kind'] == b['kind'] and overlap(a['prov'], b['prov'])]; g = next((g for g in groups if set(ours) & set(g[1])), None)
        if g: g[0].append(b['id']); g[1].extend(i for i in ours if i not in g[1])
        elif ours: groups.append(([b['id']], ours))
    prov = {('a', e['id']): e['prov'] for e in A['entities']} | {('b', e['id']): e['prov'] for e in B['entities']}; ids = {}
    def cost(trial):
        pairs = pair_events(A['events'], B['events'], trial); E, G = {e['id']: e for e in A['events']}, {e['id']: e for e in B['events']}
        times = when(A['events']), when(B['events']); picks = sum(1 for p in A['choices'] for q in B['choices'] if overlap(p, q) == 1 and p['chosen'] != trial.get(q['chosen']))
        return picks + sum(len(event_faults(E[i], G[j], trial, pairs, times)) for i, j in pairs.items()) + abs(len(A['events']) - len(pairs))
    for theirs, ours in groups:
        n = min(len(theirs), len(ours))
        if len(theirs) == len(ours) == 1 or max(len(theirs), len(ours)) > 5: ids.update(zip(theirs, ours)); continue
        trials = [dict(zip(t, o)) for t in ([theirs[:n]] if len(theirs) == n else itertools.combinations(theirs, n)) for o in itertools.permutations(ours, n)]
        ids.update(min(trials, key=lambda t: (-round(sum(overlap(prov['a', o], prov['b', b]) for b, o in t.items()), 6), cost({**ids, **t}))))
    return ids


# ------------------------------------------------------------------ the comparison
NEGATIVE = set(X.LEX['negations']) | set(X.LEX['not_done'])
def compare(source, files, review=None):
    """-> {readers, reading, disagreements}. reading has only what every reader says; ReadingsError if a file cannot be used"""
    if len(files) < 2: raise ReadingsError('two readings or more are compared')
    for n, E in enumerate(files):
        F = check_file(source, E)
        if F: raise ReadingsError(f"reading {n + 1} ({E.get('worker') if isinstance(E, dict) else 'unreadable'}): " + '; '.join(F[:8]))
    F = independent(files)
    if F: raise ReadingsError('not independent: ' + '; '.join(F))
    files = sorted(files, key=lambda E: (X.name_of(E['worker']), E['reply_sha256'])); base, name = copy.deepcopy(files[0]['reply']), files[0]['worker']; D = Differences(name)
    for E in files[1:]: one_against(source, base, E, D)
    reading = agreed(source, base, files, D)
    reading.update(readers=[dict(name=E['worker'], kind=E['kind'], recorded_as=E['recorded_as'], reply_sha256=E['reply_sha256']) for E in files], review=review)
    return dict(format='readings-compared-1', source_sha256=source['sha256'], readers=reading['readers'], disagreements=D.rows, reading=reading)

class Differences:
    """every disagreement, and which of the first reader's items it takes away"""
    def __init__(self, first): self.first, self.rows, self.events, self.entities, self.choices, self.facts, self.noted = first, [], set(), set(), set(), set(), set()
    def add(self, unit, words, item, field, ours, theirs, reader):
        row = dict(unit=unit, words=words, item=item, field=field, said={self.first: ours, reader: theirs})
        same = next((r for r in self.rows if (r['unit'], r['words'], r['item'], r['field']) == (unit, words, item, field)), None)
        if same: same['said'][reader] = theirs
        else: self.rows.append(row)

def one_against(source, A, file, D):
    """the first reading against one other"""
    B, who = file['reply'], file['worker']; text = {u['id']: u['text'] for u in source['units']}; ids = {'world': 'world', **match_people(A, B)}; pairs = pair_events(A['events'], B['events'], ids)
    name = {e['id']: f"{e['id']} (\"{e['prov']['quote']}\")" for e in B['entities']}; ids = {**{i: f'{n}, only in {who}' for i, n in name.items()}, **ids}; back = {o: t for t, o in ids.items()}
    say = lambda v: ', '.join(map(str, v)) if isinstance(v, (list, tuple)) else v
    # people, places and things
    theirs = {e['id']: e for e in B['entities']}
    for a in A['entities']:
        b = theirs.get(back.get(a['id'])); p = a['prov']
        if b is None: D.add(p['unit'], p['quote'], a['id'], 'entity', a['kind'], 'nobody and nothing', who); D.entities.add(a['id']); continue
        for k in ENTITY_FIELDS:
            x, y = translate(a[k], {}), translate(b[k], ids)
            if x != y: D.add(p['unit'], p['quote'], a['id'], k, say(x), say(y), who); a[k] = [v for v in a[k] if v in y] if isinstance(a[k], list) else None if k != 'count' else 1
    for b in B['entities']:
        if ids[b['id']] not in {a['id'] for a in A['entities']}: D.add(b['prov']['unit'], b['prov']['quote'], b['id'], 'entity', 'nobody and nothing', b['kind'], who)
    # events
    ours, other = {e['id']: e for e in A['events']}, {e['id']: e for e in B['events']}; times = when(A['events']), when(B['events'])
    short = lambda e, m: f"{m.get(e['actor'], e['actor'])} {e['verb']}" + (f" {m.get(e['target'], e['target'])}" if e['target'] else '')
    def alone(e, m, mine):
        """an event one reader has and the other has not: a negation if the sentence denies something just before it"""
        before = text[e['unit']][:e['prov']['span'][1]].lower().replace('\u2019', "'"); clause = X.re.split(r'[,.;!?]| and | but ', before)[-1]; field = 'negation' if NEGATIVE & set(X.re.findall(r"[\w']+", clause)) else 'event'
        D.add(e['unit'], e['prov']['quote'], e['id'], field, short(e, m) if mine else 'no such event', 'no such event' if mine else short(e, m), who)
    for i, e in ours.items():
        if i not in pairs: alone(e, {}, True); D.events.add(i); continue
        for k, (x, y) in event_faults(e, other[pairs[i]], ids, pairs, times).items():
            if k == 'read_as' and e['verb'] != other[pairs[i]]['verb']: continue          # said once, as the verb
            D.add(e['unit'], e['prov']['quote'], i, PARTS.get(k, k), say(x), say(y), who); D.events.add(i)
    for i, e in other.items():
        if i not in pairs.values(): alone(e, ids, False)
    place = {e['id']: n for n, e in enumerate(B['events'])}; told = [i for i in ours if i in pairs]
    for i, j in zip(told, told[1:]):
        if place[pairs[i]] > place[pairs[j]] and j not in times[0][i][2]: D.add(ours[j]['unit'], ours[j]['prov']['quote'], j, 'order', f'after {i}', f'before {i}', who); D.events |= {i, j}
    # who a telling word means
    taken = set()
    for n, a in enumerate(A['choices']):
        b = max((b for b in B['choices'] if overlap(a, b)), key=lambda b: overlap(a, b), default=None); taken.add(b and b['id'])
        x, y = (a['chosen'], sorted(a['candidates'])), (ids.get(b['chosen'], b['chosen']), sorted(ids.get(c, c) for c in b['candidates'])) if b else None
        if x != y: D.add(a['unit'], a['quote'], a['id'], 'identity', f"{x[0]} of {', '.join(x[1])}", f"{y[0]} of {', '.join(y[1])}" if y else 'no choice was made here', who); D.choices.add(a['id'])
    for b in B['choices']:
        if b['id'] not in taken: D.add(b['unit'], b['quote'], b['id'], 'identity', 'no choice was made here', ids.get(b['chosen'], b['chosen']), who)
    # facts, and words that are no action
    key = lambda f: (f['what'], f['value'])
    for f in A['facts']:
        if key(f) not in map(key, B['facts']): D.add(f['prov']['unit'], f['prov']['quote'], f['id'], 'fact', say(key(f)), 'not said', who); D.facts.add(f['id'])
    for f in B['facts']:
        if key(f) not in map(key, A['facts']): D.add(f['prov']['unit'], f['prov']['quote'], f['id'], 'fact', 'not said', say(key(f)), who)
    for n, x in enumerate(A['noted']):
        if not any(overlap(x, y) for y in B['noted']): D.noted.add(n)
    # what the other reader could not read stays open
    for x in B['unresolved']: A['unresolved'].append(dict(x, why=f"{who}: {x['why']}"))

def agreed(source, A, files, D):
    """the first reading without what was not agreed; every word that then has no place is unresolved"""
    lost = set(D.entities); gone = set(D.events); uses = lambda e: {e['actor'], e['target'], e['recipient'], e['back_onto'], *e['affects'], *(m.split()[-1] for m in e['manner'])}
    gone |= {e['id'] for e in A['events'] if uses(e) & lost}
    events = [e for e in A['events'] if e['id'] not in gone]
    for e in events:
        if e['join'].get('to') in gone: e['join'] = dict(type='next', to=None)
    entities = [e for e in A['entities'] if e['id'] not in lost]
    for e in entities: e['owner'] = [o for o in e['owner'] if o not in lost]
    choices = [dict(p, events=[x for x in p['events'] if x['event'] not in gone], candidates=[c for c in p['candidates'] if c not in lost]) for p in A['choices'] if p['id'] not in D.choices and p['chosen'] not in lost]
    choices = [p for p in choices if p['events']]; facts = [f for f in A['facts'] if f['id'] not in D.facts]; kept = {p['id'] for p in choices}; values = {(f['what'], f['value']) for f in facts}; people = {e['id']: e for e in entities}
    un = [x for x in A['unresolved']]
    for r in D.rows: un.append(dict(unit=r['unit'], words=r['words'], why=f"the readers do not agree on the {r['field']}: " + '; '.join(f'{k}: {v}' for k, v in r['said'].items()), kind='unread'))
    text = {u['id']: u['text'] for u in source['units']}; account = []
    def holds(r):
        """does the item a row points to still stand"""
        if r['event'] in gone or r['how'] == 'picked' and r['of'] not in kept: return False
        if r['how'] == 'fact': return (r['of'], r['entity']) in values
        if r['how'] == 'trait': return r['entity'] in people and any(text[r['unit']][r['span'][0]:r['span'][1]].lower() in t.lower().split() for t in people[r['entity']]['traits'])
        if r['how'] == 'owner': return r['of'] in people and r['entity'] in people[r['of']]['owner']
        return r['entity'] not in lost
    for r in A['account']:
        if holds(r): account.append(r); continue
        word = text[r['unit']][r['span'][0]:r['span'][1]]; row = dict(unit=r['unit'], span=r['span'], how='unresolved', event=None, entity=None, of=None)
        if row not in account: account.append(row)
        if not any(x['unit'] == r['unit'] and word.lower() in x['words'].lower() for x in un): un.append(dict(unit=r['unit'], words=word, why='only something the readers do not agree on holds this word', kind='unread'))
    un = [x for n, x in enumerate(un) if x not in un[:n]]
    ranks = story.OfflineReader(); ranks.E = {e['id']: e for e in entities}; ranks.ev = events          # how near the story someone stands follows from what they do; no reader decides it
    if source['kind'] == 'text':
        for e in entities: e['level'] = None
    ranks.levels(source)
    return dict(format=story.READING, source_sha256=source['sha256'], worker=WORKER, recorded_as='fixture' if any(E['recorded_as'] == 'fixture' for E in files) else 'live', entities=entities, events=events, facts=facts,
                noted=[x for n, x in enumerate(A['noted']) if n not in D.noted], unresolved=un, account=account, choices=choices)

def readable(C):
    """the comparison in words"""
    L = ['READERS'] + [f"  {r['name']}  {r['kind']}, {r['recorded_as']}  {r['reply_sha256'][:12]}" for r in C['readers']] + ['', f"DISAGREEMENTS: {len(C['disagreements'])}"]
    for r in C['disagreements']: L += [f"  {r['unit']}  {r['field'].upper()}  \"{r['words']}\"  " + '  |  '.join(f'{k}: {v}' for k, v in r['said'].items())]
    return '\n'.join(L) + '\n\n'


# ------------------------------------------------------------------ a person's review
def review(plan, signer, reason):
    """a signed 'accept' of the reading in this plan. signer: studio/signer.py Signer, made from that person's own key. It covers this reading only, and settles nothing that is unresolved"""
    if str(Path(__file__).resolve().parent.parent / 'studio') not in sys.path: sys.path.append(str(Path(__file__).resolve().parent.parent / 'studio'))
    import signer as SG
    record = dict(format='reading-review-1', decision='accept', reason=reason); stamp = dict(by=signer.principal, key_id=signer.id, event=uuid.uuid4().hex, time=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
    return dict(record, signed=dict(stamp, sig=signer.sign(SG.canon(X.review_facts(X.review_subject(plan), record, stamp, SG.NS)))))
