"""TWO BLIND READINGS OF ONE STORY, CHECKED AGAINST THE STORY AND AGAINST EACH OTHER.
The offline reader refuses most free text. A person or a language model can read it, and can be wrong. Two readers who have not seen each
other's work each write down what the story says; this file checks each reading on its own, compares what they mean, and carries only what both
say. It calls no model and no network, and it never chooses between two readings.

HOW TO WRITE A READING (nothing of our code is needed)
  You get a request file: the sentences with their numbers, the text's SHA-256, and the verbs you may use. You send back one JSON file:
    format "story-reading-1"; reader: your name; kind: "person" or "model"; recorded_as: "live"; made_at: UTC time, 2027-01-31T14:05:00Z;
    source_sha256: copied from the request; records: a list.
  Every record has id (your own), type, unit (the sentence number) and quote: the exact words it comes from. If those words stand more than once
  in the sentence add nth: 2 for the second. Leave out any other field that does not apply. Types:
    entity     what: person | thing | place | surface; name: its noun; traits: [words said of it]; owner: id; pronoun: he | she | they
               One record for each one, at its first mention. 'Two sisters' is two records with the same quote.
    reference  means: [ids]; among: [every id it could mean]. For EVERY later mention: a pronoun, 'the older one', 'the boy', 'they'.
    event      verb: from the list; actor: id or "world"; target: id; giver, receiver: ids, for whatever changes hands; part: the part of the
               other's body; hand: left | right | free | any; how: [words]; places: [[word, id]], as [["over", "root"]]; says: spoken words;
               face: a word for the look on it; both: true if done to each other; already: true if going on when the story starts;
               moves: [ids] the weather moves. The events stand in the order in which they HAPPEN, not the order in which they are told.
    order      first, second: event ids; relation: during (second happens during first) | together | before; the quote is the word that says so
    cause      cause, effect: event ids
    negation   verb, actor: what is said NOT to happen. There is then no event for it.
    state      of: id; about: posture | holding | condition | feeling | place; value: a word; when: "start" or the event after which it is so
    offscreen  of: id; value: where they are or what they do out of the picture; when: as above
    fact       about: "time of day" | "weather" | "place"; value: a word
    unresolved reason: ambiguous (the text allows more than one meaning) | unsupported (you have no word or verb for it); why
  Describe the story only. A camera, a shot, a time in seconds, a pose or a move that the text does not state is refused.

EXAMPLE, for the made-up text "Two cooks sit in a kitchen. The older one hands the younger one a cup."
  {"format": "story-reading-1", "reader": "reader one", "kind": "person", "recorded_as": "live", "made_at": "2027-01-31T14:05:00Z",
   "source_sha256": "...", "records": [
    {"id": "old", "type": "entity", "unit": "000_001", "quote": "Two cooks", "what": "person", "name": "cook", "traits": ["older"]},
    {"id": "young", "type": "entity", "unit": "000_001", "quote": "Two cooks", "what": "person", "name": "cook", "traits": ["younger"]},
    {"id": "room", "type": "entity", "unit": "000_001", "quote": "a kitchen", "what": "place", "name": "kitchen"},
    {"id": "e1", "type": "event", "unit": "000_001", "quote": "sit", "verb": "sit", "actor": "old", "places": [["in", "room"]], "already": true},
    {"id": "e2", "type": "event", "unit": "000_001", "quote": "sit", "verb": "sit", "actor": "young", "places": [["in", "room"]], "already": true},
    {"id": "o1", "type": "order", "unit": "000_001", "quote": "Two cooks", "first": "e1", "second": "e2", "relation": "together"},
    {"id": "r1", "type": "reference", "unit": "000_002", "quote": "The older one", "means": ["old"], "among": ["old", "young"]},
    {"id": "r2", "type": "reference", "unit": "000_002", "quote": "the younger one", "means": ["young"], "among": ["old", "young"]},
    {"id": "cup", "type": "entity", "unit": "000_002", "quote": "a cup", "what": "thing", "name": "cup"},
    {"id": "e3", "type": "event", "unit": "000_002", "quote": "hands", "verb": "give", "actor": "old", "giver": "old", "receiver": "young", "target": "cup"}]}

THE STEPS
  1 request    the frozen text goes to both readers. source_sha256 is of the text's own bytes.
  2 register   each file is fingerprinted (SHA-256 of its bytes) in a register before anyone opens the other's. Entries are chained by hash.
  3 open       whoever is shown a reading is written down. A reading made or registered after another reading was opened is refused with it.
  4 compare    refuses other sources, unregistered or changed files, one reader twice, and copies. Then, for each reading alone, `ground` asks
               the text; then the two are compared on who, whom each word refers to, events, giver and receiver, owner, cause, state, time order,
               negation and off-screen states. What differs is reported with its place, its words and the relation that is missing or in conflict,
               is not carried, and blocks. So does whatever a reader or `ground` could not settle.
  5 review     agreement is needed and is not enough. The plan stays NEEDS REVIEW (PLN-18, evidence `proxy`) until someone with the role of
               reviewer, who is not one of the readers, signs exactly this comparison.
WHAT THIS CANNOT ENFORCE. Two readers on two machines can talk, look at each other's files outside this tool, set a clock back, give two names
to one person or one model, or reword a copy. The register shows only what was entered in it, and a register written again from the start looks
like a new one unless its last hash was kept elsewhere. Two honest readers can make the same mistake. That is why a person still signs."""
import datetime, hashlib, itertools, json, re, sys, uuid
from pathlib import Path
try: from . import schema as X, story, grounding_guard as GG, passive_placement as PS, source_population as POP, source_elapsed as EL, source_causal_order as CL, weather_subject as WS
except ImportError: import schema as X, story, grounding_guard as GG, passive_placement as PS, source_population as POP, source_elapsed as EL, source_causal_order as CL, weather_subject as WS
FORMAT = 'story-reading-1'; REGISTER = 'reading-register-1'; WORKER = 'compared-readings'; KINDS = ('person', 'model', 'offline')
ID, IDS, WORDS, TEXT, FLAG, PLACES = 'id', 'ids', 'words', 'text', 'flag', 'places'
FIELDS = dict(
    entity=dict(what=('person', 'thing', 'place', 'surface'), name=TEXT, traits=WORDS, owner=ID, pronoun=('he', 'she', 'they')),
    reference=dict(means=IDS, among=IDS),
    event=dict(verb=tuple(X.ACTIONS), actor=ID, target=ID, giver=ID, receiver=ID, part=TEXT, hand=('left', 'right', 'free', 'any', 'both'), how=WORDS, places=PLACES, says=TEXT, face=TEXT, both=FLAG, already=FLAG, moves=IDS),
    corroboration=dict(event=ID,actor=ID,verb=tuple(X.ACTIONS),target=ID),
    order=dict(first=ID, second=ID, relation=('before', 'during', 'together')),
    cause=dict(cause=ID, effect=ID),
    negation=dict(verb=tuple(X.ACTIONS), actor=ID),
    state=dict(of=ID, about=('posture', 'holding', 'condition', 'feeling', 'place'), value=TEXT, when=TEXT),
    offscreen=dict(of=ID, value=TEXT, when=TEXT),
    fact=dict(about=('time of day', 'weather', 'place'), value=TEXT),
    unresolved=dict(reason=('ambiguous', 'unsupported'), why=TEXT))
NEEDED = dict(entity=['what', 'name'], reference=['means'], event=['verb', 'actor'], corroboration=['event','actor','verb'], order=['first', 'second', 'relation'], cause=['cause', 'effect'], negation=['verb'], state=['of', 'about', 'value', 'when'], offscreen=['of', 'value', 'when'], fact=['about', 'value'], unresolved=['reason', 'why'])
EMPTY = {IDS: [], WORDS: [], PLACES: [], FLAG: False}
KIND = dict(person='character', thing='prop', place='place', surface='surface')
NEGATIVE = set(X.LEX['negations']) | set(X.LEX['not_done']); LINK = {'while', 'as', 'when', 'whilst', 'before', 'after', 'until', 'because', 'since'}
POINTING = story.PRON | story.POSS | story.SELF | {'both', 'one', 'other', 'another', 'others'}
class ReadingsError(ValueError): pass
def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def moment(s):
    """a UTC time as one that can be compared, or None"""
    try: t = datetime.datetime.fromisoformat(str(s).replace('Z', '+00:00')); return t if t.tzinfo else None
    except ValueError: return None


# ------------------------------------------------------------------ what a reader is given, and what comes back
def request(text):
    """the frozen text and the rules, for any reader. Both readers get these same bytes"""
    source = story.text_source(text, 'typed story')
    R = dict(format='story-reading-request-1', source_sha256=sha_bytes(text.encode()), text=text, units=[dict(id=u['id'], text=u['text']) for u in source['units']], how_to_answer=__doc__.split('\n\n')[1],
             example=__doc__.split('\n\n')[2], verbs={k: a['words'] for k, a in X.ACTIONS.items() if 'world' not in a['actor']}, weather_verbs=[k for k, a in X.ACTIONS.items() if 'world' in a['actor']])
    return dict(R, request_sha256=X.sha(R))

def chapter_requirements(ctx):
    """Exact independent scope inventory. Acknowledgement is not proof of interpretation."""
    rows=[]
    def add(kind, ident, obj, allowed):
        rows.append(dict(kind=kind,id=ident,sha256=X.sha(obj),allowed=allowed))
    for panel in ctx['panels']:
        ident=panel['panel']; allowed=['credit-only','unresolved'] if panel['credit_only'] else ['read','unresolved']
        add('panel',ident,panel,allowed)
        for k in ('description','analysis','figures','elements','location'):
            val=panel[k]
            add('panel-'+k,ident,val,['context-only','unresolved'])
            if isinstance(val,list):
                for n,r in enumerate(val):add('panel-'+k,ident+':'+str(n),r,['context-only','unresolved'])
            if isinstance(val,dict):
                for field,r in sorted(val.items()):add('panel-'+k+'-field',ident+':'+field,r,['context-only','unresolved'])
        for n,span in enumerate(panel['spans']):add('span',ident+':'+str(n),span,allowed)
    for ident,e in sorted(ctx['registry_context'].items()):
        add('registry',ident,e,['context-only','unresolved'])
        for k in ('descriptor','unknowns','evidence','assets'):
            val=e[k]
            if isinstance(val,list):
                for n,r in enumerate(val):add('registry-'+k,ident+':'+str(n),r,['context-only','unresolved'])
            else:
                add('registry-'+k,ident,val,['context-only','unresolved'])
                if isinstance(val,dict):
                    for name,r in sorted(val.items()):add('registry-'+k+'-field',ident+':'+name,r,['context-only','unresolved'])
    add('world','reference',ctx['world_reference'],['context-only','unresolved'])
    for k in ('script','segments'):
        for n,r in enumerate(ctx['narration'][k]):add('narration-'+k,str(n),r,['context-only','unresolved'])
    for n,r in enumerate(ctx['unresolved']):add('upstream-unresolved',str(n),r,['unresolved'])
    return rows

def chapter_contract(req,text):
    """Validate caller-pinned enriched request before use; no authority from an editable self-hash."""
    def need(ok,why):
        if not ok:raise ReadingsError('chapter request: '+why)
    try:
        base=request(text);need(type(req) is dict and set(req)==set(base)|{'chapter_context'},'exact request fields')
        need(all(req[k]==v for k,v in base.items() if k!='request_sha256'),'base source/reader protocol differs')
        need(req['request_sha256']==X.sha({k:v for k,v in req.items() if k!='request_sha256'}),'request seal differs')
        ctx=req['chapter_context'];need(ctx['format']=='chapter-reading-context-1' and ctx['source_sha256']==base['source_sha256'],'context type/source differs')
        need(ctx['context_sha256']==X.sha({k:v for k,v in ctx.items() if k!='context_sha256'}),'context seal differs')
        ids=[p['panel'] for p in ctx['panels']]
        need(ids==ctx['ordered_panels'] and len(ids)==len(set(ids)) and ids,'panel inventory differs')
        need(all(type(p['credit_only']) is bool for p in ctx['panels']),'malformed panel role')
        flat=[]
        for p in ctx['panels']:
            for x in p['spans']:
                a,b=x['at'];need(type(a) is int and type(b) is int and 0<=a<b<=len(text) and text[a:b]==x['text'] and x['panel']==p['panel'],'stale/foreign source span')
                flat.append(x)
        mapping=[]
        for u in story.text_source(text)['units']:
            a,b=u['at'];hits=[x for x in flat if x['at'][0]<b and a<x['at'][1]]
            need(hits and len({x['panel'] for x in hits})==1,'unbound or multi-panel reader unit')
            mapping.append(dict(unit=u['id'],at=[a,b],panel=hits[0]['panel'],spans=[x['at'] for x in hits]))
        need(mapping==ctx['reader_unit_map'],'reader units do not match source spans')
        need(all(e['id']==k for k,e in ctx['registry_context'].items()),'registry identity differs')
        rows=chapter_requirements(ctx)
        need(ctx['response_contract']==dict(format='chapter-reading-coverage-1',required=rows,
             instruction='Echo request_sha256 and chapter_context_sha256. Return chapter_coverage with exact kind/id/sha256 and status for every required row. Read spans need substantive exact records; unresolved source/context stays blocked. Context-only acknowledges evidence, not verified visual facts.'),'scope contract differs')
        return ctx
    except (KeyError,TypeError,ValueError,AttributeError,IndexError) as x:
        if isinstance(x,ReadingsError):raise
        raise ReadingsError('malformed chapter request') from x

def chapter_response(E,records,req,text):
    ctx=chapter_contract(req,text);expected={(r['kind'],r['id']):r for r in chapter_requirements(ctx)}
    if E.get('request_sha256')!=req['request_sha256'] or E.get('chapter_context_sha256')!=ctx['context_sha256']:
        raise ReadingsError('response context/request seal differs')
    rows=E.get('chapter_coverage');seen={}
    if type(rows) is not list:raise ReadingsError('missing chapter coverage')
    for r in rows:
        if type(r) is not dict or set(r)!={'kind','id','sha256','status'}:raise ReadingsError('malformed coverage row')
        if not all(isinstance(r[k],str) for k in r):raise ReadingsError('malformed coverage field')
        k=(r['kind'],r['id'])
        if k in seen or k not in expected or r['sha256']!=expected[k]['sha256'] or r['status'] not in expected[k]['allowed']:
            raise ReadingsError('duplicate, foreign, stale or invalid coverage row')
        seen[k]=r['status']
    if set(seen)!=set(expected):raise ReadingsError('omitted chapter evidence coverage')
    try:
        try:from . import chapter_intent as CI
        except ImportError:import chapter_intent as CI
        CI.verify_corroborations(records,req,text)
    except (CI.Refused,KeyError,TypeError,AttributeError) as exc:
        raise ReadingsError('canonical panel corroboration: '+str(exc)) from exc
    units=story.text_source(text)['units']
    for p in ctx['panels']:
        pid=p['panel'];states=[]
        for n,sp in enumerate(p['spans']):
            state=seen['span',pid+':'+str(n)];states.append(state)
            if state!='read':continue
            a,b=sp['at'];hits=[u for u in units if u['at'][0]<b and a<u['at'][1]]
            if not hits:raise ReadingsError('read span has no semantic unit')
            for u in hits:
                relevant=[r for r in records if r['unit']==u['id'] and u['at'][0]+r['span'][0]<b and a<u['at'][0]+r['span'][1]]
                if not relevant or any(r['type']=='unresolved' for r in relevant):
                    raise ReadingsError('read span lacks substantive or resolved semantic records')
        if seen['panel',pid]=='read' and (not states or any(x!='read' for x in states) or any(x.get('panel')==pid for x in ctx['unresolved'])):
            raise ReadingsError('panel read claim conceals missing/unresolved evidence')
    return [r for r in rows if r['status']=='unresolved']

def load(raw, text, chapter_request=None):
    """a file's bytes -> its records, each with every field and its place in the text. ReadingsError says everything that is wrong with it"""
    def pairs(rows):
        o={}
        for k,v in rows:
            if k in o:raise ReadingsError('duplicate reading JSON field')
            o[k]=v
        return o
    def bad(v):raise ReadingsError('nonfinite reading JSON value')
    try: E = json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
    except ValueError as x: raise ReadingsError(f'not JSON: {x}')
    if not isinstance(E, dict) or E.get('format') != FORMAT: raise ReadingsError(f'not a {FORMAT} file')
    allowed={'format', 'reader', 'kind', 'recorded_as', 'made_at', 'source_sha256', 'records'}
    if chapter_request is not None:allowed.update(('request_sha256','chapter_context_sha256','chapter_coverage'))
    F = [f'{k} is not a field of a reading' for k in sorted(set(E) - allowed)]
    if not X.name_of(E.get('reader') or ''): F.append('no reader name')
    if E.get('kind') not in KINDS: F.append(f"kind is one of {', '.join(KINDS)}")
    if E.get('recorded_as') not in ('live', 'fixture', 'computed'): F.append('recorded_as is live or fixture')
    if moment(E.get('made_at')) is None: F.append('made_at is not a UTC time')
    if E.get('source_sha256') != sha_bytes(text.encode()): F.append('it is about another source: the SHA-256 of the text differs')
    units = {u['id']: u['text'] for u in story.text_source(text)['units']}; records = E.get('records') if isinstance(E.get('records'), list) else []
    if not records: F.append('no records')
    out = [r for r in (one_record(r, units, F) for r in records) if r]; ids = [r['id'] for r in out]; F += [f'the id {i} is used twice' for i in sorted({i for i in ids if ids.count(i) > 1})]
    kinds = {r['id']: r['type'] for r in out}
    if chapter_request is None and any(r['type']=='corroboration' for r in out):F.append('corroboration requires exact canonical chapter context, not a typed-story shortcut')
    for r in out:
        for k, t in FIELDS[r['type']].items():
            named = [r[k]] if t == ID and r[k] else r[k] if t == IDS else [i for w, i in r[k]] if t == PLACES else [r[k]] if k == 'when' and r[k] != 'start' else []
            want = 'event' if r['type'] in ('order', 'cause') or k == 'when' or (r['type']=='corroboration' and k=='event') else 'entity'
            F += [f"{r['id']}: {k} {i!r} is no {want} of this reading" for i in named if kinds.get(i) != want and not (k == 'actor' and i == 'world')]
    if F: raise ReadingsError('; '.join(F[:10]))
    if chapter_request is not None:chapter_response(E,out,chapter_request,text)
    if E['kind'] == 'offline' or X.name_of(E['reader']) == X.name_of(story.OfflineReader.worker):
        if json.loads(offline(text))['records'] != E['records']: raise ReadingsError('it says it is the offline reader, and that reader gives something else')
    return dict(E, records=out, file_sha256=sha_bytes(raw))

def one_record(r, units, F):
    """one record with every field filled and its span found, or None"""
    if not isinstance(r, dict) or r.get('type') not in FIELDS or not re.fullmatch(r'[A-Za-z]\w*', str(r.get('id'))) or r.get('id') == 'world': F.append(f'not a record: {str(r)[:80]}'); return None
    i, kind = r['id'], r['type']; S = FIELDS[kind]; extra = set(r) - set(S) - {'id', 'type', 'unit', 'quote', 'nth'}
    if extra: F.append(f"{i}: a reading has no {', '.join(sorted(extra))} (it describes the story only)"); return None
    if any(r.get(k) in (None, '', []) for k in NEEDED[kind]): F.append(f"{i}: {kind} needs {', '.join(NEEDED[kind])}"); return None
    if r.get('unit') not in units or not isinstance(r.get('quote'), str) or not r['quote'].strip(): F.append(f'{i}: no unit or no quote'); return None
    at = [m.start() for m in re.finditer(r'(?<!\w)' + re.escape(r['quote']) + r'(?!\w)', units[r['unit']])]; n = r.get('nth')
    if not at: F.append(f"{i}: its quote does not stand in {r['unit']}: \"{r['quote']}\""); return None
    if n is None and len(at) > 1: F.append(f"{i}: \"{r['quote']}\" stands {len(at)} times in {r['unit']}: say which with nth"); return None
    if n is not None and not (isinstance(n, int) and 1 <= n <= len(at)): F.append(f'{i}: nth is {n!r}, of {len(at)}'); return None
    a = at[(n or 1) - 1]; out = dict(id=i, type=kind, unit=r['unit'], quote=r['quote'], span=[a, a + len(r['quote'])])
    for k, t in S.items():
        v = r.get(k, EMPTY.get(t)); v = EMPTY.get(t) if v is None else v; strings = lambda L: isinstance(L, list) and all(isinstance(x, str) and x.strip() for x in L)
        ok = v in t or v is None if isinstance(t, tuple) else strings(v) if t in (IDS, WORDS) else isinstance(v, bool) if t == FLAG else isinstance(v, list) and all(strings(p) and len(p) == 2 for p in v) if t == PLACES else v is None or isinstance(v, str)
        if not ok: F.append(f'{i}: {k} cannot be {v!r}'); return None
        out[k] = sorted(v) if t in (IDS, WORDS) else v
    if kind == 'reference': out['among'] = sorted(set(out['among']) | set(out['means']))
    return out

def of(records, *types): return [r for r in records if r['type'] in types]

def offline(text):
    """the offline reader's own reading in this format, as the bytes of a file. It has no causes, states or negations: it cannot read them"""
    r = story.OfflineReader().read(story.text_source(text)); units = {u['id']: u['text'] for u in story.text_source(text)['units']}; back = {v: k for k, v in KIND.items()}; L = []; named = {e['id'] for e in r['entities']}
    def add(type, unit, span, **k):
        q = units[unit][span[0]:span[1]]; at = [m.start() for m in re.finditer(r'(?<!\w)' + re.escape(q) + r'(?!\w)', units[unit])]
        L.append({**dict(id=f'{type[0]}{len(L) + 1}', type=type, unit=unit, quote=q), **({'nth': at.index(span[0]) + 1} if len(at) > 1 else {}), **{a: v for a, v in k.items() if v not in (None, [], False)}})
    for e in r['entities']: add('entity', e['prov']['unit'], e['prov']['span'], id=e['id'], what=back[e['kind']], name=story.noun(e), traits=e['traits'], owner=(e['owner'] or [None])[0], pronoun=e['pronoun'])
    for c in r['choices']: add('reference', c['unit'], c['span'], means=[c['chosen']], among=c['candidates'])
    said = {}
    for a in r['account']:
        w = units[a['unit']][slice(*a['span'])].lower()
        if a['entity'] in named and w in story.PRON | story.POSS | {'both'}: said.setdefault((a['unit'], *a['span']), set()).add(a['entity'])
    for (u, a, b), who in sorted(said.items()): add('reference', u, [a, b], means=sorted(who))
    for e in r['events']:
        way = [m.rsplit(' ', 1) for m in e['manner'] if m.split()[-1] in named and ' ' in m]; give = e['verb'] in ('give', 'offer', 'throw')
        add('event', e['unit'], e['prov']['span'], id=e['id'], verb=e['read_as'] if e['already'] and e['verb'] == 'wait' else e['verb'], actor=e['actor'], target=e['target'], giver=e['actor'] if give else None, receiver=e['recipient'], part=e['target_part'], hand=e['own_hand'],
            how=[m for m in e['manner'] if m.split()[-1] not in named and m not in X.LEX['manner']], places=way, says=e['words'], both=e['mutual'], already=e['already'], moves=e['affects'])
        if e['join']['type'] != 'next': add('order', e['unit'], e['prov']['span'], first=e['join']['to'], second=e['id'], relation='together' if e['join']['type'] == 'with' else 'during')
    for rel in r.get('relations',[]):
        if rel.get('type')=='state':add('state',rel['unit'],rel['span'],**{k:rel[k] for k in FIELDS['state']})
    for f in r['facts']: add('fact', f['prov']['unit'], f['prov']['span'], about=f['what'], value=f['value'])
    for x in r['unresolved']:
        m = re.search(r'(?<!\w)' + re.escape(x['words']) + r'(?!\w)', units[x['unit']]); add('unresolved', x['unit'], [m.start(), m.end()] if m else [0, len(units[x['unit']])], reason=x['reason'], why=f"{x['words']}: {x['why']}")
    return (json.dumps(dict(format=FORMAT, reader=story.OfflineReader.worker, kind='offline', recorded_as='computed', made_at='1970-01-01T00:00:00Z', source_sha256=sha_bytes(text.encode()), records=L), indent=1, ensure_ascii=False) + '\n').encode()


# ------------------------------------------------------------------ the register: who handed in what, and who saw what, in order
def chapter_seals(req,text):
    if req is None:return {}
    ctx=chapter_contract(req,text)
    return dict(request_sha256=req['request_sha256'],chapter_context_sha256=ctx['context_sha256'])
def new_register(text,chapter_request=None): return dict(format=REGISTER, source_sha256=sha_bytes(text.encode()), entries=[], **chapter_seals(chapter_request,text))
def entry(reg, **k):
    reg['entries'].append(dict(k, **{x:reg[x] for x in ('request_sha256','chapter_context_sha256') if x in reg}, prev=X.sha(reg['entries'][-1]) if reg['entries'] else None)); return reg
def register(reg, raw, text, at=None,chapter_request=None):
    """enter a reading's fingerprint. Its file is not changed"""
    E = load(raw, text,chapter_request); at = at or now()
    if {k:reg[k] for k in ('request_sha256','chapter_context_sha256') if k in reg}!=chapter_seals(chapter_request,text):raise ReadingsError('register context differs')
    if reg['source_sha256'] != E['source_sha256']: raise ReadingsError('the register is for another source')
    if moment(E['made_at']) > moment(at): raise ReadingsError('made_at is later than now')
    if any(x['did'] == 'registered' and X.name_of(x['reader']) == X.name_of(E['reader']) for x in reg['entries']): raise ReadingsError(f"{E['reader']} has a reading here already: a first reading is not replaced")
    return entry(reg, did='registered', reader=E['reader'], kind=E['kind'], file_sha256=E['file_sha256'], made_at=E['made_at'], at=at)
def opened(reg, file_sha256, by, at=None):
    """enter that someone was shown a reading"""
    if not any(x['did'] == 'registered' and x['file_sha256'] == file_sha256 for x in reg['entries']): raise ReadingsError('that reading is not registered')
    return entry(reg, did='opened', file_sha256=file_sha256, by=str(by), at=at or now())
def blind(reg, files):
    """what in the register speaks against these readings having been made without sight of each other -> [text]"""
    F = []; rows = reg.get('entries') if isinstance(reg, dict) and reg.get('format') == REGISTER else None
    if rows is None: return ['there is no register: a reading that was not registered cannot be shown to be blind']
    if reg['source_sha256'] != files[0]['source_sha256']: F.append('the register is for another source')
    if any(x['prev'] != (X.sha(rows[n - 1]) if n else None) for n, x in enumerate(rows)): F.append('the register was changed: its chain of hashes is broken')
    seals={k:files[0][k] for k in ('request_sha256','chapter_context_sha256') if k in files[0]}
    if any({k:a[k] for k in ('request_sha256','chapter_context_sha256') if k in a}!=seals for a in files+[reg]+rows):F.append('register or reading context seal differs')
    place = {x['file_sha256']: n for n, x in enumerate(rows) if x['did'] == 'registered'}
    for a in files:
        if a['file_sha256'] not in place: F.append(f"{a['reader']}: these bytes are not registered"); continue
        if a['kind'] == 'offline': continue          # a computation on the text: load() has already made it again and found it the same
        mine = rows[place[a['file_sha256']]]
        for n, x in enumerate(rows):
            if x['did'] != 'opened' or x['file_sha256'] == a['file_sha256'] or x['file_sha256'] not in {b['file_sha256'] for b in files}: continue
            if n < place[a['file_sha256']] or moment(mine['made_at']) >= moment(x['at']): F.append(f"{a['reader']}: made or registered after another reading was opened (by {x['by']}, {x['at']})")
    return F
def independent(files):
    F = []; bare = lambda E: X.sha([{k: v for k, v in r.items() if k != 'id'} for r in E['records'] if r['type'] in ('negation', 'fact', 'unresolved')] + sorted(X.canon(r) for r in E['records']))
    for a, b in itertools.combinations(files, 2):
        if X.name_of(a['reader']) == X.name_of(b['reader']): F.append(f"two readings by one reader: {a['reader']}")
        elif a['file_sha256'] == b['file_sha256'] or bare(a) == bare(b): F.append(f"{b['reader']} is a copy of {a['reader']}: the same records")
    return F


# ------------------------------------------------------------------ does the text bear the reading out: each reading alone
def inside(token, unit, records): return any(r['unit'] == unit and r['span'][0] <= token.s and token.e <= r['span'][1] for r in records)
def introduced_name(name, tokens):
    """Exact contiguous name words within the introducing quote. Match
    singular/plural on the final noun only; do not allow a forged first
    name merely because the last token happens to be present."""
    N=story.tokens(name);n=len(N)
    if not n or any(t.k!='w' for t in N):return []
    return [tokens[j:j+n] for j in range(len(tokens)-n+1) if all(t.k=='w' for t in tokens[j:j+n]) and
            all(a.l.casefold()==b.l.casefold() for a,b in zip(N[:-1],tokens[j:j+n-1])) and
            X.stem(N[-1].l)==X.stem(tokens[j+n-1].l)]

def ground(records, text,chapter_request=None):
    """what a reading says that the text does not bear out, or what it passes over -> [{unit, span, words, relation, why, reason}]. A second reader who agrees does not settle these"""
    out = []; E = {r['id']: r for r in of(records, 'entity')}; events, refs = of(records, 'event'), of(records, 'reference'); units = {u['id']: u['text'] for u in story.text_source(text)['units']}
    def bad(r, relation, why, reason='unsupported', bind=False): out.append(dict(unit=r['unit'], span=r['span'], words=r['quote'], relation=relation, why=why, reason=reason, **(dict(record_id=r['id']) if bind else {})))
    def word(u, t, relation, why): out.append(dict(unit=u, span=[t.s, t.e], words=t.w, relation=relation, why=why, reason='unsupported'))
    mentions = {}
    for r in list(E.values()) + refs:
        for i in ([r['id']] if r['type'] == 'entity' else r['means']): mentions.setdefault((r['unit'], i), []).append(r)
    # people and things
    for r in E.values():
        seen = ' '.join(units[u].lower() for u, i in mentions if i == r['id'])
        if not introduced_name(r['name'],story.tokens(r['quote'])): bad(r, 'entity', f"\"{r['name']}\" is not in the words that introduce it")
        for t in r['traits']:
            if not re.search(rf'\b{re.escape(t.lower())}\b', seen): bad(r, 'state', f'"{t}" is not said where {r["id"]} is mentioned')
        said = [m['quote'].lower() for (u, i), M in mentions.items() if i == r['id'] for m in M]
        if r['owner'] and not any(set(re.findall(r"[\w']+", q)) & (story.POSS | {'of'}) or "'s" in q.replace('\u2019', "'") for q in said): bad(r, 'owner', f"no word says that it is {r['owner']}'s")
    # Exact source population cardinality is independent of agreement.
    population,_=POP.roster(story.text_source(text),[r for r in E.values() if r['what']=='person'],X.stem,raw=True,known_people=story.PEOPLE)
    for c in population:
        if c['status']=='HOLD':out.append(dict(unit=c['unit'],span=c['span'],words=c['quote'],relation='population',why=c['why'],reason='ambiguous' if c['expected'] is None else 'unsupported'))
    for q in POP.group_actions(story.text_source(text),population,events,X.VERB_FORMS,raw=True)[0]:
        if q['status']=='HOLD':out.append(dict(unit=q['unit'],span=[q['population_span'][0],q['verb_span'][1]],words=units[q['unit']][q['population_span'][0]:q['verb_span'][1]],relation='population action',why=q['why'],reason='unsupported'))
    # whom each word refers to
    marks = {i: [t for t in r['traits']] for i, r in E.items()}
    for r in sorted(refs, key=lambda r: (r['unit'], r['span'])):
        words = re.findall(r"[\w']+", r['quote'].lower()); forms = {X.LEX['pronouns']['form'].get(w) for w in words[:1]} & {'he', 'she', 'they'} if len(words) == 1 or words[0] not in story.POSS else set(); telling = [w for w in words if w in X.LEX['telling'] and w != 'same']
        if forms & {'he', 'she'} and any(E[i]['pronoun'] not in (None, *forms) for i in r['means']) and words[0] not in story.POSS: bad(r, 'reference', f"\"{r['quote']}\" is said of {', '.join(r['means'])}, who is called {E[r['means'][0]]['pronoun']}")
        if words[0] in ('they', 'them', 'both') and len(r['means']) < 2 and E[r['means'][0]]['pronoun'] != 'they': bad(r, 'reference', 'more than one is meant')
        same = [i for i in E if X.stem(words[-1]) == X.stem(E[i]['name'].lower().split()[-1])]
        if len(r['means']) == 1 and len(same) > 1 and words[-1] not in POINTING and not telling and not {'other', 'same', 'another', 'first'} & set(words) and words[0] not in story.POSS:
            if not any(t.lower() in words for t in E[r['means'][0]]['traits']): bad(r, 'reference', f"{', '.join(same)} are all called that, and no word tells which", 'ambiguous')
        for w in telling:
            for i in r['means']:
                if len(r['means']) == 1 and any(X.opposes(w, m) for m in marks[i]): bad(r, 'reference', f"{i} is already {', '.join(marks[i])}")
                rival = [o for o in r['among'] if o != i and len(r['means']) == 1 and any(X.agrees(w, m) for m in marks[o]) and not any(X.agrees(w, m) for m in marks[i])]
                if rival: bad(r, 'reference', f"\"{w}\" was said of {', '.join(rival)}")
                marks[i].append(w)
    # events
    for e in events:
        T = [t for t in story.tokens(units[e['unit']]) if e['span'][0] <= t.s < e['span'][1]]; v = next((t.s for t in T if e['verb'] in X.VERB_FORMS.get(t.l, ())), e['span'][0]); u = e['unit']
        can = {k for t in T for k in X.VERB_FORMS.get(t.l, ())}; still = e['verb'] == 'wait' and can & {'rise', 'sit', 'lie', 'kneel', 'crouch', 'lean'}          # 'stands' may be a state
        if can and e['verb'] not in can and not still: bad(e, 'event', f"these words mean {' or '.join(sorted(can))} in the library, not {e['verb']}")
        for k, i in [('actor', e['actor']), ('target', e['target']), ('giver', e['giver']), ('receiver', e['receiver']), *(('place', i) for w, i in e['places']), *(('moved', i) for i in e['moves'])]:
            if i and i != 'world' and (u, i) not in mentions and not (k in ('actor', 'giver') and i in {x['actor'] for x in events if x is not e and x['unit'] == u}): bad(e, k, f'{i} is not mentioned in this sentence: no entity and no reference record says so')
        line=units[u].lower()
        if e.get('hand') in ('left','right','both') and e.get('target') in E and E[e['target']]['what']=='thing':
            try:from .prop_semantics import HAND
            except ImportError:from prop_semantics import HAND
            end=min([len(line)]+[r['span'][0] for r in events if r['unit']==u and r['id']!=e['id'] and r['span'][0]>v])
            stop=re.search(r'[.!?;]|(?:and|but|then)',line[v:end])
            if stop:end=v+stop.start()
            if not any(m[1].lower()==e['hand'] and (m[2].lower()=='hands')==(e['hand']=='both') for m in HAND.finditer(line,v,end)):
                bad(e,'hand','explicit prop hand is not stated in the exact event clause',bind=True)
        if e['actor']=='world' and e['verb']=='calm':
            # Only local explicit precipitation subject, not arbitrary co-occurrence
            # with a genuine wind event elsewhere in the sentence.
            prefix=line[max(0,v-64):v]
            if re.search(r'\b(?:rain|snow|precipitation)\s+(?:has\s+|had\s+|is\s+|was\s+)?$',prefix):
                bad(e,'event','precipitation cessation is not wind calm; use a source-grounded rain_stop or leave unresolved',bind=True)
        if e['verb']=='rain_stop' and WS.exact(units[u],e) is None:
            bad(e,'event','precipitation cessation lacks exact independently quoted precipitation subject and predicate',bind=True)
        if e['verb']=='runoff' and WS.exact(units[u],e) is None:
            bad(e,'event','residual water motion lacks exact independently quoted water subject and predicate',bind=True)
        if e['verb']=='forced_release':
            if not re.search(r'\b(?:grip|grasp|hold|hand|fingers|clutch|release)\w*\b',line):
                bad(e,'event','forced grip loss lacks a source gripping/release relation',bind=True)
            if not e['target'] or E[e['target']]['what']!='thing':
                bad(e,'target','forced grip loss requires the exact held object',bind=True)
            if not any(r['effect']==e['id'] for r in of(records,'cause')):
                bad(e,'cause','external force is not tied to this exact holder/object event','ambiguous')
        after = units[u][v:].lower(); by = re.search(r'\bby\b', after) or e['says']
        first = lambda i: min((m['span'][0] for m in mentions.get((u, i), ())), default=None)
        if e['actor'] != 'world' and not e['both'] and not by and first(e['actor']) is not None and first(e['actor']) > v: bad(e, 'actor', f"{e['actor']} is named only after the verb: the one before it acts")
        clause = re.split(r'[,.;!?]|\band\b|\bbut\b', units[u][:v].lower().replace('\u2019', "'"))[-1]
        if NEGATIVE & set(re.findall(r"[\w']+", clause)): bad(e, 'negation', 'the text says that this does not happen, or not for certain')
        if e['verb'] in ('give', 'offer', 'throw') and e['giver'] != e['actor']: bad(e, 'giver', 'whoever gives is the actor')
        if e['verb'] in ('give', 'offer', 'throw') and e['receiver'] is None and not inside(T[0], u, of(records, 'unresolved')): bad(e, 'receiver', 'who receives it is not said, and the reading does not say that', 'ambiguous')
        for w in e['how']:
            if not re.search(rf'\b{re.escape(w.lower())}\b', units[u].lower()): bad(e, 'how', f'"{w}" is not in the sentence')
        if e['says'] and re.sub(r'\W+', ' ', e['says']).strip().lower() not in re.sub(r'\W+', ' ', units[u]).lower(): bad(e, 'words', 'these words are not spoken in the sentence')
        away = {r['of'] for r in of(records, 'offscreen') if r['unit'] == u}; pair = {e['actor'], e['target']}
        if away & pair and e['verb'] in ('grip', 'pull', 'push', 'hit', 'lift', 'hug', 'touch', 'hold', 'give', 'take') and len(pair - {None}) == 2: bad(e, 'off-screen', f"{', '.join(sorted(away & pair))} is out of the picture and cannot be touched")
    passive_props=[dict(id=x['id'],name=x['name'],kind='fixed' if X.stem(x['name'].lower().split()[-1]) in story.FIXTURES else 'worn' if X.stem(x['name'].lower().split()[-1]) in X.LEX['worn'] else 'held',prov=dict(unit=x['unit'])) for x in E.values() if x['what']=='thing']
    for r in of(records, 'state'):
        if PS.candidate(r):
            claim,why=PS.resolve(story.text_source(text),r,passive_props,events)
            if claim and not all(any(m['span'][0]<=claim[k+'_span'][0] and claim[k+'_span'][1]<=m['span'][1] for m in mentions.get((r['unit'],claim[k]),[])) for k in ('target','support')):claim=None;why='passive support requires exact local source entity mentions for both nouns'
            if not claim:bad(r,'state',why,bind=True)
        if not {X.stem(w) for w in re.findall(r"[\w']+", r['value'].lower())} & {X.stem(w) for w in re.findall(r"[\w']+", units[r['unit']].lower())} and r['about'] != 'posture' and not GG.linked_inflection(r, events): bad(r, 'state', f"\"{r['value']}\" is not in the sentence")
    # words a reading may not pass over in silence
    held = lambda *types: of(records, *types, 'unresolved')
    for u, line in units.items():
        for t in story.tokens(line):
            if t.k != 'w': continue
            if t.l in POINTING and not inside(t, u, held('reference', 'entity')): word(u, t, 'reference', 'the reading does not say whom or what this means')
            if t.l in NEGATIVE and not inside(t, u, held('negation')): word(u, t, 'negation', 'the reading passes over a word that says something does not happen')
            if t.l in LINK and not inside(t, u, held('order', 'cause')): word(u, t, 'time order', 'the reading passes over a word that sets a time or a cause')
            if t.l in X.VERB_FORMS and not inside(t, u, held(*(k for k in FIELDS))): word(u, t, 'event', 'the reading passes over a word that can be an action')
    corroborations=set()
    if chapter_request is not None:
        for r in records:
            if EL.chapter_hold(r,chapter_request):bad(r,'elapsed source order','chapter panel/scene elapsed timing needs exact canonical chapter scope; typed-story elapsed is not chapter approval')
            if CL.chapter_hold(r,chapter_request):bad(r,'explicit source cause','chapter causal event/cut needs exact canonical chapter context; typed-story causal relation is not chapter approval')
        try:from . import chapter_intent as CI
        except ImportError:import chapter_intent as CI
        CI.verify_corroborations(records,chapter_request,text);corroborations={r['id'] for r in records if r['type']=='corroboration'}
    out.extend(GG.evaluate(records, text,verified_corroborations=corroborations))
    return [x for n, x in enumerate(out) if x not in out[:n]]


# ------------------------------------------------------------------ two readings against each other
def overlap(a, b):
    """how far two quotes are the same words: 0 apart, 1 the same"""
    if a['unit'] != b['unit']: return 0
    (p, q), (r, s) = a['span'], b['span']; both = min(q, s) - max(p, r); return both / (max(q, s) - min(p, r)) if both > 0 else 0

def pair_up(A, B, alike):
    """records matched by their words; among those that share words, by alike(a, b), then by the size of the overlap -> {a id: b id}"""
    found = sorted(((-alike(a, b), -overlap(a, b), abs(n - m), n, m) for n, a in enumerate(A) for m, b in enumerate(B) if overlap(a, b)))
    pairs = {}; taken = set()
    for *_, n, m in found:
        if A[n]['id'] not in pairs and m not in taken: pairs[A[n]['id']] = B[m]['id']; taken.add(m)
    return pairs

def said(record, ids):
    """the meaning of a record: its fields with our names for people, things and events in place of the reader's own"""
    put = lambda i: ids.get(i, i); out = {}
    for k, t in FIELDS[record['type']].items():
        v = record[k]; out[k] = put(v) if t == ID or k == 'when' else sorted(map(put, v)) if t == IDS else sorted([w.lower(), put(i)] for w, i in v) if t == PLACES else sorted(w.lower() for w in v) if t == WORDS else v.lower() if isinstance(v, str) and k != 'says' else v
    return out

def timing(records):
    """{(event, event): before | during | after | holds | together} for every two events: the order of the list, and what the order records change"""
    E = [r['id'] for r in of(records, 'event')]; R = {}
    for n, a in enumerate(E):
        for b in E[n + 1:]: R[a, b], R[b, a] = 'before', 'after'
    joined = {i: {i} for i in E}
    for r in of(records, 'order'):
        a, b = r['first'], r['second']
        if r['relation'] == 'together':
            g = joined[a] | joined[b]
            for i in g: joined[i] = g
        elif r['relation'] == 'during': R[a, b], R[b, a] = 'holds', 'during'
        else: R[a, b], R[b, a] = 'before', 'after'
    for g in joined.values():
        for a, b in itertools.permutations(g, 2): R[a, b] = 'together'
    return R

def who_is_who(A, B):
    """{their entity: our entity}. One introduced by the same words is the same; several introduced by one phrase have no order of their own, so the numbering that agrees best is taken"""
    P, Q = of(A, 'entity'), of(B, 'entity'); groups = []; ids = {'world': 'world'}
    for q in Q:
        ours = [p['id'] for p in P if p['what'] == q['what'] and overlap(p, q)]; g = next((g for g in groups if set(ours) & set(g[1])), None)
        if g: g[0].append(q['id']); g[1].extend(i for i in ours if i not in g[1])
        elif ours: groups.append(([q['id']], ours))
    R = {('a', p['id']): p for p in P} | {('b', q['id']): q for q in Q}
    def cost(trial):
        n = 0
        for t in ('reference', 'event'):
            a, b = of(A, t), of(B, t); pairs = pair_up(a, b, lambda x, y: likeness(x, y, trial)); by = {x['id']: x for x in b}; n += sum(1 for x in a if x['id'] in pairs for k, v in said(x, {}).items() if v != said(by[pairs[x['id']]], trial)[k])
        return n
    for theirs, ours in groups:
        n = min(len(theirs), len(ours))
        if len(theirs) == len(ours) == 1 or max(len(theirs), len(ours)) > 5: ids.update(zip(theirs, ours)); continue
        trials = [dict(zip(t, o)) for t in itertools.combinations(theirs, n) for o in itertools.permutations(ours, n)]
        ids.update(min(trials, key=lambda t: (-round(sum(overlap(R['a', o], R['b', b]) for b, o in t.items()), 6), cost({**ids, **t}), sum(said(R['a', o], {})['traits'] != said(R['b', b], {})['traits'] for b, o in t.items()))))
    # A unique identical mention can denote the same object even when readers
    # disagree about its physical role. Identity mapping is not role approval.
    p_left=[p for p in P if p['id'] not in ids.values()]
    q_left=[q for q in Q if q['id'] not in ids]
    def same_mention(p,q):
        return (p['unit'],p['span'],p['name'].casefold())==(q['unit'],q['span'],q['name'].casefold())
    for q in q_left:
        ps=[p for p in P if same_mention(p,q)]
        if len(ps)==1 and ps[0] in p_left and sum(same_mention(ps[0],z) for z in Q)==1:
            ids[q['id']]=ps[0]['id']
    return ids
def likeness(a, b, ids): return sum(a.get(k) is not None and a.get(k) == ids.get(b.get(k), b.get(k)) for k in ('verb', 'actor', 'target'))

NAME = dict(verb='event', target='target', actor='actor', means='reference', among='reference candidates', giver='giver', receiver='receiver', part='part', hand='part', owner='owner', what='entity', name='entity', traits='state', pronoun='reference')
def against(A, B, a_name, b_name):
    """every relation in which two sets of records differ -> [{unit, span, words, relation, conflict, said, record}]. conflict: missing (one reader is silent) or conflicting"""
    rows = []; ids = who_is_who(A, B); show = lambda v: ', '.join(' '.join(x) if isinstance(x, list) else str(x) for x in v) if isinstance(v, list) else v
    def row(r, relation, ours, theirs, mine=True, other=None, field=None):
        rows.append(dict(unit=r['unit'], span=r['span'], words=r['quote'], relation=relation, conflict='missing' if ours is None or theirs is None else 'conflicting',
                         said={a_name: show(ours), b_name: show(theirs)}, evidence=dict(field=field,records={a_name:r['id'] if mine else None,b_name:other['id'] if other else r['id'] if not mine else None},values={a_name:ours,b_name:theirs}),
                         record=r['id'] if mine else None))
    known = {r['id'] for r in of(A, 'entity')}
    for q in of(B, 'entity'):
        if q['id'] not in ids: ids[q['id']] = f"{q['id']} (only {b_name})"; row(q, 'entity', None, f"{q['what']} {q['name']}", False)
    for p in of(A, 'entity'):
        if p['id'] not in ids.values(): row(p, 'entity', f"{p['what']} {p['name']}", None)
    short = lambda r, m: ' '.join(str(v) for k, v in said(r, m).items() if v not in (None, [], False) and k != 'how' and not isinstance(v, list)) or show([v for v in said(r, m).values() if v][0])
    events = pair_up(of(A, 'event'), of(B, 'event'), lambda a, b: likeness(a, b, ids)); ids.update({b: a for a, b in events.items()})
    for r in of(B, 'event'):
        if r['id'] not in events.values(): ids[r['id']] = f"{r['id']} (only {b_name})"
    for kind in ('entity', 'reference', 'event', 'corroboration', 'negation', 'fact', 'cause', 'state', 'offscreen'):
        a, b = of(A, kind), of(B, kind); by = {x['id']: x for x in b}; label = {'offscreen': 'off-screen', 'negation': 'negation', 'fact': 'fact'}.get(kind, kind)
        if kind == 'entity': pairs = {v: k for k, v in ids.items() if v in known and k in by}
        elif kind == 'event': pairs = events
        elif kind in ('reference', 'negation','corroboration'): pairs = pair_up(a, b, lambda x, y: sum(said(x, {})[k] == said(y, ids)[k] for k in FIELDS[kind]))
        else:          # a relation has no fixed words of its own: it is matched by what it relates
            key = dict(fact=('about', 'value'), cause=('cause', 'effect'), state=('of', 'about', 'when'), offscreen=('of', 'when'))[kind]; pairs = {}
            for x in a:
                y = next((y for y in b if y['id'] not in pairs.values() and all(said(x, {})[k] == said(y, ids)[k] for k in key)), None)
                if y: pairs[x['id']] = y['id']
        for x in a:
            if x['id'] not in pairs:
                if kind != 'entity': row(x, label, short(x, {}), None)
                continue
            m, n = said(x, {}), said(by[pairs[x['id']]], ids)
            for k in FIELDS[kind]:
                if m[k] != n[k] and not (k == 'pronoun' and None in (m[k], n[k])): row(x, NAME.get(k, k) if kind in ('entity', 'reference', 'event') else label, m[k], n[k], other=by[pairs[x['id']]], field=k)
        for y in b:
            if y['id'] not in pairs.values() and kind != 'entity': row(y, label, None, short(y, ids), False)
    P, Q = timing(A), timing(B); E = {r['id']: r for r in of(A, 'event')}; L = [i for i in E if i in events]
    for i, j in itertools.combinations(L, 2):
        x, y = P[i, j], Q[events[i], events[j]]
        if x != y: row(E[j], 'time order', f'{i} {x} {j}', f'{i} {y} {j}')
    return rows


# ------------------------------------------------------------------ the comparison
def compare(text, files, reg, review=None,chapter_request=None):
    """text: the story. files: the bytes of each reading. reg: the register. -> {readers, disagreements, ungrounded, reading}; ReadingsError if they may not be compared"""
    if len(files) < 2: raise ReadingsError('two readings or more are compared')
    R = []
    for n, raw in enumerate(files):
        try: R.append(load(raw, text,chapter_request))
        except ReadingsError as x: raise ReadingsError(f'reading {n + 1}: {x}')
    F = independent(R)
    if F: raise ReadingsError('not independent: ' + '; '.join(F))
    F = blind(reg, R)
    if F: raise ReadingsError('not blind: ' + '; '.join(F))
    R.sort(key=lambda E: (X.name_of(E['reader']), E['file_sha256'])); first = R[0]; rows = [r for E in R[1:] for r in against(first['records'], E['records'], first['reader'], E['reader'])]
    loose = [dict(x, reader=E['reader']) for E in R for x in ground(E['records'], text,chapter_request)]
    source = story.text_source(text, 'typed story'); un = []
    def open_(unit, words, why, reason): x = dict(unit=unit, words=words, why=why, kind='unread', reason=reason); un.append(x) if x not in un else None
    candidate_differences=[r for r in rows if r['relation']=='reference candidates']
    # The candidate set is a reader's search inventory, not its chosen referent.
    # Only suppress candidate-only disputes on lexically grounded unique explicit
    # nouns, not pronouns/ambiguous subjects or disagreeing means.
    candidate_advisory=[]
    for r in candidate_differences:
        ref=next((x for x in first['records'] if x['id']==r['record']),None)
        if ref and GG.explicit_unique_reference(ref, first['records']) and not any(x['record']==r['record'] and x['relation']=='reference' for x in rows):
            candidate_advisory.append(r)
    rows=[r for r in rows if r not in candidate_advisory]
    for r in rows: open_(r['unit'], r['words'], f"{r['relation']}, {r['conflict']}: " + '; '.join(f"{k}: {'nothing' if v in (None, '') else v}" for k, v in r['said'].items()), 'ambiguous' if r['conflict'] == 'conflicting' else 'unsupported')
    for x in loose: open_(x['unit'], x['words'], f"{x['reader']}, not borne out by the text ({x['relation']}): {x['why']}", x['reason'])
    for E in R:
        for r in of(E['records'], 'unresolved'): open_(r['unit'], r['quote'], f"{E['reader']}: {r['why']}", r['reason'])
    out = {r['record'] for r in rows if r['record']} | {r['record_id'] for r in loose if r['reader']==first['reader'] and 'record_id' in r}; keep = [r for r in first['records'] if r['id'] not in out and r['type'] != 'unresolved']
    advisory_ids={r['record'] for r in candidate_advisory}
    keep=[dict(r,among=list(r['means'])) if r['id'] in advisory_ids and r['type']=='reference' else r for r in keep]
    while True:          # what rests on something that is not agreed is not agreed
        ids = {r['id'] for r in keep} | {'world', 'start', None}
        def rests(r): return [x for k, t in FIELDS[r['type']].items() for x in ([r[k]] if t == ID or k == 'when' else r[k] if t == IDS else [i for w, i in r[k]] if t == PLACES else [])]
        left = [r for r in keep if set(rests(r)) <= ids]
        if len(left) == len(keep): break
        keep = left
    chapter_findings=[]
    if chapter_request is not None:
        ctx=chapter_contract(chapter_request,text)
        for E in R:
            for r in chapter_response(E,E['records'],chapter_request,text):
                chapter_findings.append(dict(reader=E['reader'],kind=r['kind'],id=r['id'],sha256=r['sha256'],reason='unresolved chapter evidence'))
        for r in chapter_findings:
            # Attach a real text unit as a pointer, not invented evidence. This
            # ensures even older planner consumers see a blocking unread entry.
            matches=[x for x in ctx['reader_unit_map'] if r['id']==x['panel'] or r['id'].startswith(x['panel']+':')]
            u=next((u for u in source['units'] if matches and u['id']==matches[0]['unit']),source['units'][0])
            open_(u['id'],u['text'],f"Chapter context obligation {r['kind']} {r['id']} unresolved by {r['reader']}; quote is a navigation anchor only",'unsupported')
    reading = to_reading(source, keep, un,chapter_context=chapter_contract(chapter_request,text) if chapter_request is not None else None)
    readers = [dict(name=E['reader'], kind=E['kind'], recorded_as=E['recorded_as'], made_at=E['made_at'], file_sha256=E['file_sha256']) for E in R]
    relations=[dict(type=r['type'], unit=r['unit'], quote=r['quote'], span=r['span'], **{k: r[k] for k in FIELDS[r['type']]}) for r in keep if r['type'] in ('reference', 'order', 'cause', 'state', 'negation', 'offscreen','corroboration')]
    if chapter_request is not None:
        try:from . import chapter_intent as CI
        except ImportError:import chapter_intent as CI
        carries,holds=CI.context_carries(source,reading,chapter_request);relations+=carries;reading['unresolved']+=holds
    reading.update(worker=WORKER, recorded_as='fixture' if any(E['recorded_as'] == 'fixture' for E in R) else 'live', readers=readers, review=review, text_sha256=first['source_sha256'],relations=relations)
    return dict(format='readings-compared-1', source_sha256=first['source_sha256'], readers=readers, **(dict(**chapter_seals(chapter_request,text),chapter_context_findings=chapter_findings) if chapter_request is not None else {}), disagreements=[{k: v for k, v in r.items() if k != 'record'} for r in rows], candidate_differences=[{k:v for k,v in r.items() if k!='record'} for r in candidate_advisory], ungrounded=loose, reading=reading)


# ------------------------------------------------------------------ what was agreed, in the planner's own terms
def to_reading(source, records, un,*,chapter_context=None):
    """agreed records -> the reading the planner takes, with the account of every word. un: what is open already; what the planner has no field for is added to it"""
    E = {}; units = {u['id']: u['text'] for u in source['units']}; start = {r['of']: r['value'] for r in of(records, 'state') if r['about'] == 'posture' and r['when'] == 'start'}; un = list(un)
    prov = lambda r: dict(kind='source', unit=r['unit'], span=r['span'], quote=r['quote'])
    def open_(r, why, reason='unsupported'): un.append(dict(unit=r['unit'], words=r['quote'], why=why, kind='unread', reason=reason))
    everyone = of(records, 'entity'); alike = lambda r: [x for x in everyone if x['name'].lower() == r['name'].lower()]
    for r in everyone:
        kind, noun = KIND[r['what']], X.stem(r['name'].lower().split()[-1]); same = alike(r); L = X.LEX; shared = [x for x in same if (x['unit'], x['span']) == (r['unit'], r['span'])]
        if kind == 'place': sub = story.PLACES.get(noun, 'not stated')
        elif kind == 'prop': sub = 'worn' if noun in L['worn'] else 'loose' if noun in L['loose'] else 'fixed' if noun in story.FIXTURES else 'held' if noun in story.THINGS else 'not stated'
        else: sub = next((t for t in [noun] + r['traits'] if t in L['materials']), None) if kind == 'surface' else None
        posture = {'sit': 'sitting', 'lie': 'lying', 'kneel': 'kneeling', 'crouch': 'crouching', 'rise': 'standing'}; first = next((e for e in of(records, 'event') if e['actor'] == r['id']), None)
        E[r['id']] = dict(id=r['id'], name=r['name'].lower() + (f' {same.index(r) + 1}' if len(same) > 1 else ''), kind=kind, sub=sub, traits=list(r['traits']), marks=[t for t in r['traits'] if t.lower() in r['quote'].lower().split()] if len(shared) == 1 else [], owner=[r['owner']] if r['owner'] else [], pronoun=r['pronoun'], level=None, count=1,
                          wet=any(t in L['qualities']['wet'] for t in r['traits']), edge='open' if sub == 'raised' else None, present=True, posture=start.get(r['id']) or (posture.get(first['verb']) if first and first['already'] else None), prov=prov(r))
    for e in E.values():
        if e['kind']!='character':continue
        p=e['prov'];c=POP.classify(units[p['unit']],p['span'],e['name'],X.stem,story.PEOPLE)
        if c and c['kind'] in ('UNRESOLVED_POPULATION','UNSUPPORTED_POPULATION_COUNT'):e['count']=0;e['pronoun']='they'
    joins = {}
    for r in of(records, 'order'):
        if r['relation'] != 'before': joins[r['second']] = dict(type='with' if r['relation'] == 'together' else 'during', to=r['first'])
    events = []; told = set()
    for e in of(records, 'event'):
        verb = 'wait' if e['already'] and e['verb'] in ('sit', 'lie', 'kneel', 'crouch', 'rise') else e['verb']; target = e['target']; back = next((i for w, i in e['places'] if w.lower() in ('back onto', 'back on')), None); words = {w.lower() for w, i in e['places']}
        target = target or next((i for w, i in e['places'] if E[i]['kind'] in X.ACTIONS[verb]['target'] and w.lower() not in story.NO_AIM and i != back and i != e['receiver']), None); near = target in E and E[target]['kind'] in ('character', 'prop')
        manner = [x for w in e['how'] for x in dict.fromkeys((story.MANNER.get(w.lower(), w.lower()), w.lower()))] + [f'{w.lower()} {i}' for w, i in e['places']]; j = joins.get(e['id'], dict(type='next', to=None)); j = j if j['to'] in told else dict(type='next', to=None); told.add(e['id'])
        events.append(dict(id=e['id'], unit=e['unit'], actor=e['actor'], verb=verb, read_as=e['verb'], target=target, recipient=e['receiver'] if e['verb'] in ('give', 'offer', 'throw', 'put_down', 'carry') else None, target_part=X.LEX['body'].get(e['part'], e['part']) if e['part'] else None, own_hand=e['hand'],
                           arrives=verb in ('walk', 'run', 'step', 'enter') and near and not words & {'past', 'around', 'across', 'along', 'toward', 'towards'}, mutual=e['both'], manner=manner, words=e['says'], expression=X.LEX['expressions'].get(e['face']), affects=e['moves'], already=e['already'], enters=False,
                           over_edge=verb in ('fall', 'slip', 'stumble') and bool(words & {'over', 'off'}) and any(E[i]['edge'] for w, i in e['places']), back_onto=back, join=j, prov=prov(e)))
        if e['face'] and e['face'] not in X.LEX['expressions']: open_(e, f"the planner has no expression \"{e['face']}\"")
        if verb in X.LEX['second_party'] and not events[-1]['recipient'] and not (verb in ('speak', 'shout') and target): open_(e, X.LEX['second_party'][verb], 'ambiguous')
        if e['giver'] and e['giver'] != e['actor']: open_(e, f"taken from {e['giver']}: the planner has no field for whom a thing is taken from")
    for r in of(records, 'negation'): open_(r, 'agreed not to happen; the planner has no field that keeps it from happening')
    for r in of(records, 'offscreen'): open_(r, f"agreed: {r['of']} is out of the picture ({r['value']}); the planner cannot be told that yet")
    facts = [dict(id=f'fact{n + 1}', what=r['about'], value=r['value'], prov=prov(r)) for n, r in enumerate(of(records, 'fact'))]
    A = Account(source, records, E, events, un,chapter_context=chapter_context); A.fill(facts); un = A.un; ranks = story.OfflineReader(); ranks.E = E; ranks.ev = events; ranks.levels(source)
    return dict(format=story.READING, source_sha256=source['sha256'], entities=list(E.values()), events=events, facts=facts, noted=A.noted, unresolved=[x for n, x in enumerate(un) if x not in un[:n]], account=A.rows, choices=A.choices)

class Account:
    """for every word of the story, the field of the agreed reading that holds it. A word no field holds is unresolved: agreement on the rest does not cover it"""
    def __init__(self, source, records, E, events, un,*,chapter_context=None): self.chapter_context=chapter_context; self.units, self.records, self.E, self.events, self.un = source['units'], records, E, events, un; self.rows, self.choices, self.noted, self.held = [], [], [], set()
    def put(self, u, t, how, event=None, entity=None, of=None): self.held.add((u, t.s)); r = dict(unit=u, span=[t.s, t.e], how=how, event=event, entity=entity, of=of); self.rows.append(r) if r not in self.rows else None
    def uses(self, u, i):
        """[(event, field)] in which an entity takes part in what this sentence tells"""
        return [(e['id'], k) for e in self.events if e['unit'] == u for k in ('actor', 'target', 'recipient', 'back_onto', 'affects') if e[k] == i or isinstance(e[k], list) and i in e[k]]
    def ways(self, u, i): return [e['id'] for e in self.events if e['unit'] == u and any(m.split()[-1] == i for m in e['manner'])]
    def mention(self, u, tokens, i):
        """the noun or pronoun that names an entity goes to the fields that hold the entity"""
        for t in tokens:
            for e, k in self.uses(u, i): self.put(u, t, k, e, i)
            if not self.uses(u, i):
                for e in self.ways(u, i): self.put(u, t, 'manner', e, i)
                if self.chapter_context is not None and (u,t.s) not in self.held:
                    try:from . import chapter_intent as CI
                    except ImportError:import chapter_intent as CI
                    if CI.context_name(self.chapter_context,u,self.E[i]['name'],self.E[i]['kind'],t.l):
                        self.put(u,t,'named',entity=i)
    def fill(self, facts):
        T = {u['id']: story.tokens(u['text']) for u in self.units}; within = lambda r: [t for t in T[r['unit']] if r['span'][0] <= t.s and t.e <= r['span'][1]]; E = self.E
        lines={u['id']:u['text'] for u in self.units}
        for e in of(self.records, 'event'):
            weather=WS.exact(lines[e['unit']],e)
            for t in within(e):
                if t.k == 'q': continue
                if weather is not None and [t.s,t.e]==weather['subject']:
                    self.put(e['unit'],t,'actor',e['id'],'world');continue
                if (weather is not None and [t.s,t.e] in weather['predicate']) or e['verb'] in X.VERB_FORMS.get(t.l, ()) or len([x for x in within(e) if x.k == 'w']) == 1: self.put(e['unit'], t, 'verb', e['id'])
            if not any((e['unit'], t.s) in self.held for t in within(e)) and within(e): self.put(e['unit'], within(e)[0], 'verb', e['id'])          # a word the library does not have: the first of the quote
            for t in T[e['unit']]:
                if t.l in [w.lower() for w in e['how']]: self.put(e['unit'], t, 'manner', e['id'])
                if t.l == e['face'] and e['face'] in X.LEX['expressions']: self.put(e['unit'], t, 'expression', e['id'])
                if t.k == 'q' and e['says'] and re.sub(r'\W+', ' ', t.w).strip().lower() in re.sub(r'\W+', ' ', e['says']).lower(): self.put(e['unit'], t, 'words', e['id'])
                if e['part'] and t.l in (e['part'], *[w for w, p in X.LEX['body'].items() if p == e['part']]): self.put(e['unit'], t, 'target_part', e['id'])
                if e['hand'] and t.l in (e['hand'], 'hand','hands'): self.put(e['unit'], t, 'own_hand', e['id'])
            for w, i in e['places']:
                noun = min((r['span'][0] for r in of(self.records, 'entity', 'reference') if r['unit'] == e['unit'] and i in ([r['id']] if r['type'] == 'entity' else r['means'])), default=None); before = [t for t in T[e['unit']] if noun is not None and t.e <= noun and t.l in w.lower().split()]
                for t in before[-len(w.split()):]: self.put(e['unit'], t, 'manner', e['id'], i)
        for r in of(self.records,'corroboration'):
            for t in within(r):
                if t.k=='w' and r['verb'] in X.VERB_FORMS.get(t.l,()):self.put(r['unit'],t,'corroboration',r['event'],r['actor'])
            self.noted.append(dict(unit=r['unit'],span=r['span'],why='different exact visual description of same canonical panel/source event; no second action'))
        for r in of(self.records, 'entity'):
            atoms=within(r);W = [t for t in atoms if t.k == 'w']; i = r['id']
            exact_name={t.s for m in introduced_name(r['name'],atoms) for t in m}
            for t in W:
                if t.l in r['traits']: self.put(r['unit'], t, 'trait', entity=i)
                elif t.l in story.NUM: self.put(r['unit'], t, 'count', entity=i)
                elif t.l in story.POSS and r['owner']: self.put(r['unit'], t, 'owner', entity=r['owner'], of=i)
                elif t.s in exact_name:
                    self.mention(r['unit'], [t], i)
                    if (r['unit'], t.s) not in self.held: self.put(r['unit'], t, 'named', entity=i)
        marks = {i: list(e['marks']) for i, e in E.items()}
        for r in sorted(of(self.records, 'reference'), key=lambda r: (r['unit'], r['span'])):
            W = [t for t in within(r) if t.k == 'w' and t.l not in story.DET - {'another'}]; telling = [t for t in W if t.l in X.LEX['telling'] + ['other', 'another'] or t.l == 'one' and len(W) == 1 or len(r['means']) == 1 and t.l in E[r['means'][0]]['traits']]; owns = [t for t in W if t.l in story.POSS]
            if telling and len(r['means']) == 1:
                i = r['means'][0]; c = dict(id=f'p{len(self.choices) + 1:02d}', unit=r['unit'], span=r['span'], quote=r['quote'], words=[t.l for t in telling], candidates=r['among'], chosen=i, by='held', sure=True, events=[dict(event=e, field=k) for e, k in self.uses(r['unit'], i)] or [dict(event=e, field='manner') for e in self.ways(r['unit'], i)]); self.choices.append(c)
                for t in telling: self.put(r['unit'], t, 'picked', entity=i, of=c['id'])
            for t in W:
                if t in telling: continue
                if t in owns:
                    for x in E.values():
                        if set(r['means']) & set(x['owner']) and (r['unit'], x['id']) in {(m['unit'], i) for m in of(self.records, 'entity', 'reference') for i in ([m['id']] if m['type'] == 'entity' else m['means'])}: self.put(r['unit'], t, 'owner', entity=x['owner'][0], of=x['id'])
                if t not in owns or len(W) == 1:
                    for i in r['means']: self.mention(r['unit'], [t], i)
        for r in of(self.records, 'order'):
            e = next((e for e in self.events if e['id'] == r['second'] and e['join']['to'] == r['first']), None)
            for t in within(r):
                if e and t.l in story.TOGETHER | {'and', 'together'}: self.put(r['unit'], t, 'join', e['id'])
            # A compared explicit sequential relation does not use a
            # simultaneous event.join field. Account for its exact cue,
            # without substituting a temporal relation or false event.
            if EL.valid(r,{u['id']:u['text'] for u in self.units},self.events,self.records):
                for t in within(r):
                    if t.k!='p':self.put(r['unit'],t,'join',r['second'])
            if r['relation']=='before' and r['quote'].strip().lower() in ('before','after') and any(e['id']==r['first'] for e in self.events):
                e=next((e for e in self.events if e['id']==r['second']),None)
                for t in within(r):
                    if e and t.l in ('before','after'):self.put(r['unit'],t,'join',e['id'])
        for r in of(self.records,'cause'):
            if CL.valid(r,{u['id']:u['text'] for u in self.units},self.events,self.records):
                for t in within(r):
                    if t.k!='p':self.put(r['unit'],t,'join',r['effect'])
        props=[dict(id=q['id'],name=q['name'],kind=q['sub'],prov=q['prov']) for q in E.values() if q['kind']=='prop']
        for r in of(self.records,'state'):
            if not PS.candidate(r):continue
            claim,why=PS.resolve(dict(units=self.units),r,props,self.events)
            if claim:
                source_line=next(q['text'] for q in self.units if q['id']==r['unit']);m=PS.match(source_line)
                places=[q for q in E.values() if q['kind']=='place' and q['name'].casefold()==m.get('location') and q['prov']['unit']==r['unit'] and q['prov']['span'][0]<=m['location_span'][0] and m['location_span'][1]<=q['prov']['span'][1]] if m.get('location') else []
                for t in T[r['unit']]:
                    if [t.s,t.e] in claim['word_spans']:self.put(r['unit'],t,'placement',entity=claim['target'],of=claim['support'])
                    if len(places)==1 and [t.s,t.e]==m['locprep_span']:self.put(r['unit'],t,'named',entity=places[0]['id'])
        for r, f in zip(of(self.records, 'fact'), facts):
            for t in within(r):
                if t.k == 'w' and t.l not in X.PLAIN: self.put(r['unit'], t, 'fact', entity=f['value'], of=f['what'])
        for r in list(self.rows):          # a word that can be an action and is held as something else: said openly
            w = next(u['text'] for u in self.units if u['id'] == r['unit'])[slice(*r['span'])].lower(); n = dict(unit=r['unit'], span=r['span'], why='a name or a description here, not an action')
            if r['how'] not in ('verb','corroboration') and w in X.VERB_FORMS and n not in self.noted: self.noted.append(n)
        for u in self.units:
            run = []
            for t in T[u['id']] + [story.Tok('.', 0, 'p')]:
                free = t.k != 'p' and (u['id'], t.s) not in self.held; plain = free and t.l in X.PLAIN
                if free: self.rows.append(dict(unit=u['id'], span=[t.s, t.e], how='plain' if plain else 'unresolved', event=None, entity=None, of=None))
                if free and not plain: run.append(t)
                elif run and not plain:
                    words = u['text'][run[0].s:run[-1].e]; run = []
                    if not any(x['unit'] == u['id'] and words.lower() in x['words'].lower() for x in self.un): self.un.append(dict(unit=u['id'], words=words, why='nothing that both readings say holds these words', kind='unread', reason='unsupported'))


# ------------------------------------------------------------------ in words, and a person's review
def readable(C):
    """the comparison in words"""
    L = ['READERS'] + [f"  {r['name']}  {r['kind']}, {r['recorded_as']}, made {r['made_at']}  {r['file_sha256'][:16]}" for r in C['readers']] + ['', f"DISAGREEMENTS: {len(C['disagreements'])}"]
    L += [f"  {r['unit']} {r['span'][0]}-{r['span'][1]}  {r['relation'].upper()}, {r['conflict']}  \"{r['words']}\"  " + '  |  '.join(f"{k}: {'nothing' if v in (None, '') else v}" for k, v in r['said'].items()) for r in C['disagreements']] + ['', f"NOT BORNE OUT BY THE TEXT: {len(C['ungrounded'])}"]
    L += [f"  {x['unit']} {x['span'][0]}-{x['span'][1]}  {x['relation'].upper()}  \"{x['words']}\"  {x['reader']}: {x['why']}" for x in C['ungrounded']]
    return '\n' + '\n'.join(L) + '\n'

def review(plan, signer, reason):
    """a signed 'accept' of the reading in this plan. signer: studio/signer.py Signer, made from that person's own key. It covers this comparison only, and settles nothing that is unresolved"""
    if str(Path(__file__).resolve().parent.parent / 'studio') not in sys.path: sys.path.append(str(Path(__file__).resolve().parent.parent / 'studio'))
    import signer as SG
    record = dict(format='reading-review-1', decision='accept', reason=reason); stamp = dict(by=signer.principal, key_id=signer.id, event=uuid.uuid4().hex, time=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
    return dict(record, signed=dict(stamp, sig=signer.sign(SG.canon(X.review_facts(X.review_subject(plan), record, stamp, SG.NS)))))
