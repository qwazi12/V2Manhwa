"""STORY TO PLAN: a reading of a story in, a complete plan-2 out.

  python3 plan/planner.py text STORY.txt SECONDS OUT.json          SECONDS: a number, or 'natural'
  python3 plan/planner.py chapter MANIFEST.json SEED.json SECONDS OUT.json
  python3 plan/planner.py request STORY.txt OUT.json               what another reader (a person, a model) is given; how to answer is in it and in plan/readings.py
  python3 plan/planner.py offline STORY.txt OUT.json               the offline reader's own reading in that format
  python3 plan/planner.py register STORY.txt REGISTER.json READING.json    fingerprint a reading before anyone opens the other one (makes the register if new)
  python3 plan/planner.py opened REGISTER.json READING.json NAME           write down that NAME was shown a reading
  python3 plan/planner.py compare STORY.txt REGISTER.json READING1.json READING2.json ... SECONDS OUT.json    a plan from what the readings agree on;
                                                                   a signed review file may stand among them. The register is told that they are open now
  python3 plan/planner.py review PLAN.json KEY NAME REASON OUT.json        sign the reading in a compared plan with your own key
  python3 plan/planner.py export PLAN.json OUT.py                  the SHOTS / STATES / ANCHORS file the older gates load
  python3 plan/planner.py declarative PLAN.json OUT.json           what this plan can fill of screenplay.json and scene.json

compare also writes OUT.json.compared.json, and keeps the story, the register and every reading byte for byte in OUT.json.raw/ under their SHA-256.
text, chapter and compare write OUT.json and, beside it, OUT.json.reading.txt: the people, things and events as they were read, and the exact words
that stayed unresolved. Exit 0 only if nothing is unresolved and every rule passes; 3 when something is unresolved or for a person; 1 on FAIL.

STAGES. entities -> opening state -> told events as actions, with what must happen between them put in -> times -> answers owed ->
beats -> contacts, sounds, holds -> shots and camera -> presence -> seal. Then plan/schema.py judges the result.

WHAT THE PLANNER ADDS, AND ONLY THIS. Connecting actions a body cannot do without (come near before gripping, find balance before
walking), the consequence of a lost footing, an answer from whoever an action reaches, and the camera. Each says why. It never adds a
person, a thing or a told event, and it never drops one: PLN-20 compares.
Everything here is rules and whole-number arithmetic; the same input gives the same bytes. No story word, name or time is in this file."""
import copy, json, math, re, sys
from fractions import Fraction
from pathlib import Path
try: from . import schema as X, story, readings, approach, prop_semantics, passive_placement as PS, reaction_source as RS, source_population as POP
except ImportError: import schema as X, story, readings, approach, prop_semantics, passive_placement as PS, reaction_source as RS, source_population as POP
ACTIONS, LIB, LEX, CAM, FPS = X.ACTIONS, X.LIB, X.LEX, X.CAM, X.FPS
KEEP = ('target', 'recipient', 'target_part', 'arrives', 'mutual', 'manner', 'words', 'expression', 'affects')
CLOSE = ('close-up', 'extreme close-up', 'insert')
SHOT_MIN, SHOT_MAX = round(X.LIMIT['shot_min_s'] * FPS), round(X.LIMIT['shot_max_s'] * FPS)


class PlanError(ValueError):
    """no plan can be made; finding says by which rule"""
    def __init__(self, rule, expected, observed, seconds_needed=None):
        super().__init__(f'{rule}: {observed} (needs: {expected})'); self.seconds_needed = seconds_needed
        self.finding = X.rec(rule, 'FAIL', 'plan', expected, observed)

def inferred(why, *of): return {'kind': 'inferred', 'from': list(of), 'why': why}
def designed(why): return dict(kind='designed', why=why)
def action(id, unit, actor, verb, role, prov, relations, **k):
    """an action record with every field"""
    a = dict(id=id, beat='', unit=unit, actor=actor, verb=verb, read_as=verb, role=role, target=None, recipient=None, target_part=None, hand=None, arrives=False, mutual=False, manner=[], words=None,
             expression=None, affects=[], because_of=None, event=None, relations=relations, prov=prov)
    a.update(k); return a


# ------------------------------------------------------------------ entities and the opening state
def cast(reading):
    """the reading's people, things and places as plan sections"""
    def of(k): return [e for e in reading['entities'] if e['kind'] == k]
    people = [dict(id=e['id'], name=e['name'], level=e['level'] or 'background', count=e['count'], traits=e['traits'], pronoun=e['pronoun'], prov=e['prov']) for e in of('character')]
    props = [dict(id=e['id'], name=e['name'], kind=e['sub'] or 'held', owner=e['owner'], traits=e['traits'], prov=e['prov']) for e in of('prop')]
    places = []
    for e in of('place') or [dict(id='place', name='place not stated', sub='outdoors', traits=[], prov=dict(kind='unknown', why='the source names no place'))]:
        ground = dict(id=e['id'] + '_ground', name=f"the ground of {e['name']}", edge='open' if e['sub'] == 'raised' else 'none known', wet=False, material=next((t for t in e['traits'] if t in LEX['materials']), 'not stated'), prov=inferred('people stand on something', e['id']))
        places.append(dict(id=e['id'], name=e['name'], kind=e['sub'] or 'outdoors', surfaces=[ground], prov=e['prov']))
        if e['sub'] == 'raised': places[-1]['surfaces'].append(dict(id=e['id'] + '_below', name=f"what lies below {e['name']}", edge='none known', wet=False, material='not stated', prov=inferred('a raised place has something under it; the source does not say what or how far', e['id'])))
    for s in of('surface'):
        main = places[0]['surfaces']; main.append(dict(id=s['id'], name=s['name'], edge=main[0]['edge'], wet=s['wet'], material=s['sub'] or 'not stated', prov=s['prov']))
    return people, props, places

def source_effects(reading,source=None):
    """A typed account of source state assertions, not a physics simulation.
    Every unsupported source effect stays a blocking unresolved obligation.
    The world/source-state checker can independently derive these from the
    frozen event/relations ledger and native evidence.
    """
    rows=[];holds=[]
    exact_passive,_=PS.collect(source,reading.get('relations',[]),cast(reading)[1],reading['events']) if source is not None else ([],[])
    source_events={e['id']:e for e in reading['events']}
    causes={}
    for r in reading.get('relations',[]):
        if r['type']=='cause':causes.setdefault(r['effect'],[]).append(r)
    def hold(p,why):
        u=dict(unit=p['unit'],words=p['quote'],why=why,kind='unread',reason='unsupported')
        if u not in holds:holds.append(u)
    for e in reading['events']:
        spec=ACTIONS[e['read_as']].get('source_effect')
        if not spec:continue
        row=dict(event=e['id'],actor=e['actor'],target=e['target'],verb=e['read_as'],
                 field=spec['field'],value=e['recipient'] if e['read_as']=='give' else spec['value'],phase='initial/continuing' if e['already'] else 'transition',
                 source=copy.deepcopy(e['prov']),causes=copy.deepcopy(causes.get(e['id'],[])),physical_status='HOLD',why=spec['why'])
        rows.append(row);hold(e['prov'],spec['why'])
    for r in reading.get('relations',[]):
        if r['type'] not in ('state','cause','order','negation','offscreen'):continue
        # Preserve the exact relation separately from its physical realization.
        # A source quote may be repeated; the comparison retains exact spans.
        unsupported=(r['type'] in ('cause','negation','offscreen') or r['type']=='state' and r.get('about') not in ('holding','posture'))
        if PS.candidate(r) and any(c['unit']==r['unit'] and c['span']==r['span'] and c['target']==r['of'] for c in exact_passive):unsupported=False
        rows.append(dict(relation=copy.deepcopy(r),physical_status='HOLD' if unsupported else 'SOURCE_ASSERTION'))
        if r['type']=='state' and unsupported:hold(r,'source condition/feeling/place state needs independent native physical or visual implementation')
        if r['type']=='cause':
            hold(r,'source causality must be independently established as force/action evidence, not chronology')
            if r['cause'] not in source_events or r['effect'] not in source_events:hold(r,'causal event identity is unresolved')
        if r['type']=='order':
            first,second=r['first'],r['second'];ids=list(source_events)
            if first not in source_events or second not in source_events or first==second:
                hold(r,'explicit temporal relation names missing or identical events')
            elif r['relation']=='before' and ids.index(first)>=ids.index(second):
                hold(r,'explicit before relation contradicts stated event order')
            elif r['relation'] in ('during','together'):
                want='during' if r['relation']=='during' else 'with'
                if source_events[second]['join']!=dict(type=want,to=first):
                    hold(r,'explicit temporal relation is not executable in the current event schedule')
    return rows,holds

def initial_holding(reading,people,props,source=None):
    """Explicit initial held-object assertions, distinct from later transitions.
    No nearest-noun guess, no inference that all hands are empty. Conflicts
    are held and their target is not silently inferred from a later action.
    """
    persons={p['id'] for p in people};objects={p['id']:p for p in props};claims={};holds=[]
    def hold(r,why):
        row=dict(unit=r['unit'],words=r['quote'],why=why,kind='unread',reason='ambiguous')
        if row not in holds:holds.append(row)
    def add(who,target,hand,source,event=None,hand_source=None):
        claims.setdefault(target,[]).append(dict(actor=who,target=target,hand=hand,source=source,event=event,authority='SOURCE_EXPLICIT',hand_source=hand_source))
    for n,e in enumerate(reading['events']):
        # An initial ongoing hold/carry is not a new grip acquisition.
        if e['read_as'] not in ('hold','carry') or not (e.get('already') or e['read_as']=='carry' and source and e['unit']==source['units'][0]['id'] and not e.get('enters') and not any(x['actor']==e['actor'] for x in reading['events'][:n])):continue
        target=e.get('target');who=e['actor'];prov=e['prov']
        if target not in objects or who not in persons:
            hold(prov,'initial holding has no exact registered holder and prop');continue
        if any(x.get('target')==target and not x.get('already') and x['read_as'] in ('grip','take','give','release','drop','put_down','forced_release') for x in reading['events'][:n]):
            hold(prov,'initial holding conflicts with an earlier told ownership transition');continue
        hand_source=prop_semantics.hand_evidence(source,reading,e)
        if e.get('own_hand') in ('left','right','both') and hand_source is None:hold(prov,'declared physical hand lacks event-bound exact source evidence')
        add(who,target,e.get('own_hand') if hand_source else None,copy.deepcopy(prov),e['id'],hand_source)
    for r in reading.get('relations',[]):
        if r['type']!='state' or r.get('about')!='holding' or r.get('when')!='start':continue
        who=r['of'];value=r['value'];targets=[i for i,p in objects.items() if i==value or p['name'].casefold()==value.casefold()]
        # A specific prop must be named in the exact source state; an empty
        # hands assertion is not a prop identity.
        if len(targets)!=1 or who not in persons:
            hold(r,'initial holding state has no uniquely identified prop and holder');continue
        target=targets[0]
        if not re.search(r'\b(?:holds?|holding|held|carr(?:y|ies|ied|ying)|grips?|gripping)\b',r['quote'],re.I):
            hold(r,'initial holding relation lacks a lexical holding state in its exact span');continue
        add(who,target,None,dict(kind='source',unit=r['unit'],quote=r['quote'],span=r.get('span')))
    valid={}
    for target,L in claims.items():
        actors={x['actor'] for x in L};hands={x['hand'] for x in L if x['hand'] in ('left','right','both')}
        if len(actors)!=1 or len(hands)>1:
            for c in L:hold(c['source'],'conflicting initial owner or claimed hand for the same prop')
            continue
        valid[target]=dict(L[0],hand=next(iter(hands),None),hand_source=next((x['hand_source'] for x in L if x.get('hand_source')),None),evidence=[c['source'] for c in L])
    return claims,valid,holds

def opening(reading, people, props, places,ownership=None,issues=None,source=None):
    """who is there, how, and with what, on the first frame"""
    ground = places[0]['surfaces'][0]['id']; E = {e['id']: e for e in reading['entities']}; ev = reading['events']; P = {}
    for p in people:
        e = E[p['id']]; first = next((x for x in ev if x['actor'] == p['id']), None); P[p['id']] = X.person(ground, e['present'], e['posture'] or 'standing')
        if first and first['target'] in E and (first['already'] or first['verb'] == 'wait') and (approach.proximity(first) or first['verb'] in ('hold','grip','carry')):
            P[p['id']]['near'] = first['target']
    T = {t['id']: X.thing(t['owner'][0] if t['owner'] and t['kind'] == 'worn' else ground) for t in props}
    observed_supports=approach.source_supports(reading,source,props)
    for prop,support in observed_supports.items():T[prop]['at']=support
    passive,passive_holds=PS.collect(source,reading.get('relations',[]),props,reading['events']) if source is not None else ([],[])
    def hold_passive(c,why):
        if issues is not None:issues.append(dict(unit=c['unit'],words=c['quote'],why=why,kind='unread',reason='ambiguous'))
    if issues is not None:issues.extend(passive_holds)
    for c in passive:
        if c['target'] in observed_supports and observed_supports[c['target']]!=c['support']:hold_passive(c,'conflicting independently stated opening support')
        else:T[c['target']]['at']=c['support']
    passive_by={c['target']:c for c in passive}
    claims,explicit,hold=initial_holding(reading,people,props,source)
    if issues is not None:issues.extend(hold)
    ownership=ownership if ownership is not None else []
    # Explicit props claim authored side when given; otherwise a bookkeeping
    # slot is chosen, never represented as an authored physical hand.
    for t,cl in sorted(explicit.items(),key=lambda x:(x[1]['hand'] is None,x[0])):
        if t in passive_by:
            hold_passive(passive_by[t],'opening supported prop also claimed already held; no ownership substitution');continue
        who=cl['actor'];hands=P[who]['hands'];named={'left':'Lhand','right':'Rhand'}.get(cl['hand'])
        free=[h for h in X.HANDS if hands[h] is None and (named is None or h==named)]
        if not free or cl['hand']=='both' and len(free)!=2:
            if issues is not None:issues.append(dict(unit=cl['source']['unit'],words=cl['source']['quote'],why='initial explicit holding cannot fit the declared/free hand',kind='unread',reason='ambiguous'))
            continue
        chosen=free if cl['hand']=='both' else free[:1]
        for h in chosen:hands[h]=t
        T[t].update(held_by=who,at=who)
        ownership.append(dict(cl,bookkeeping_hand=chosen[0] if len(chosen)==1 else None,bookkeeping_hands=chosen,hand_authority='SOURCE_EXPLICIT_BOTH' if len(chosen)==2 else 'SOURCE_EXPLICIT' if named else 'INFERRED_SLOT_ONLY',physical_status='SOURCE_SIDE_ONLY' if named else 'HOLD',why='exact two-hand source requires coupled physical grip' if len(chosen)==2 else 'source side still needs rig and contact proof' if named else 'abstract bookkeeping slot only; approved single-hand prop/rig/mass evidence required'))
    for t in T:          # legacy first-use preparation, NOT a source claim
        if t in claims or t in passive_by:continue
        handling = {'holds_target', 'hold_target', 'take_target'}; first = next((x for x in ev if x['target'] == t and handling & set(ACTIONS[x['verb']]['pre'] + ACTIONS[x['verb']]['effects'])), None)
        if first is None or first['actor'] not in P or 'holds_target' not in ACTIONS[first['verb']]['pre'] + ACTIONS[first['read_as']]['pre']: continue
        who = first['actor']; hands = P[who]['hands']; free = [h for h in X.HANDS if hands[h] is None]
        if not free: continue
        # A semantic precondition is not a measured opening grip. One slot
        # only, never a guessed two-hand carry; native stage must hold it.
        h=free[0];hands[h]=t
        T[t].update(held_by=who, at=who)
        ownership.append(dict(actor=who,target=t,event=first['id'],authority='INFERRED_PRECONDITION',source=first['prov'],bookkeeping_hand=h,bookkeeping_hands=[h],hand_authority='INFERRED_SLOT_ONLY',physical_status='HOLD',why='initial holding and exact physical hand are unproved'))
    return dict(people=P, things=T, world=dict(ground=ground, surfaces={s['id']: p['id'] for p in places for s in p['surfaces']}, wind='calm', sky='clear', light_level='steady'))


# ------------------------------------------------------------------ told events to actions, and what has to come between
class Builder:
    """walks the told events in order, with the state machine beside it"""
    def __init__(self, reading, start):
        self.reading=reading;self.ev = reading['events']; self.explicit_causes={};self.current=None;self.held_units=set()
        for r in reading.get('relations',[]):
            if r['type']=='cause':self.explicit_causes.setdefault(r['effect'],[]).append(r['cause'])
        self.names = {e['id']: e['name'] for e in reading['entities']}; self.sim = X.Sim(start,approach.placement_release_pairs(self.ev))
        self.A = []                # the actions
        self.joins = []            # [action, id of the one before it, why]: connecting moments
        self.own = {}              # event id -> its action
        self.prev = None           # the action the next one follows
        self.unit = None
        self.fallen = {}           # who lost their footing -> the action in which they did
        self.catches = {}          # event that catches a falling person -> the told fall, or None when only the footing was lost
    def add(self, verb, actor, role, prov, relations, **k):
        a = action(f'a{len(self.A) + 1:02d}', self.unit, actor, verb, role, prov, relations, **k); self.A.append(a); self.sim.apply(a); return a
    def follow(self, actor, verb):
        """how an action follows the one before it: after it when the same part of the same body is busy or a line is being said, else as soon as its effect lands"""
        p = self.prev
        if p is None: return []
        busy = p['actor'] == actor != 'world' and ACTIONS[p['verb']]['channel'] == ACTIONS[verb]['channel'] and not X.is_elastic(p); listening = p['words'] and p['actor'] != actor
        return [dict(type='after' if busy or listening else 'once', to=p['id'])]
    def between(self, verb, actor, why, role='connecting', depth=0, source_refs=(), **k):
        """an action the source does not tell, put in because what it tells cannot happen without it"""
        if self.ready(dict(k, verb=verb, actor=actor), depth + 1) is False:return None
        before = self.prev and self.prev['id']
        a = self.add(verb, actor, role, inferred(why, *dict.fromkeys(x for x in (before, actor, *source_refs) if x)), self.follow(actor, verb), **k); self.joins.append([a, before, why]); self.prev = a; return a
    def hold_path(self,why):
        e=self.current
        if e is not None:
            row=dict(unit=e['unit'],words=e['prov']['quote'],why='Connecting approach held: '+why,kind='unread',reason='unsupported')
            if row not in self.reading['unresolved']:self.reading['unresolved'].append(row)
            self.held_units.add(e['unit'])
    def ready(self, a, depth=0):
        """make the preconditions of a true, by the remedies in actions.json. What no remedy can mend is left for PLN-08 to report"""
        if a['actor'] not in self.sim.people or depth > 3: return
        who, t, verb = a['actor'], a.get('target'), a['verb']; c = self.sim.people[who]; n = self.names.get(t, t)
        # Decide whether the actual source supplies an approach before any
        # invented recovery, rise, release or lead-in for this action.
        proof=None
        if 'near_target' in self.sim.lacks(a) and t in self.names:
            proof,why=approach.evidence(self.reading,self.A,who,t,self.unit)
            if proof is None:
                self.hold_path(why);return False
        for p in ('conscious', 'ground_under', 'steady', 'upright', 'hand_free', 'near_target', 'holds_target'):
            if p not in self.sim.lacks(a): continue
            fix = LIB['remedies'][p]
            if fix == 'recover' and c['balance'] == 'off': self.between('recover', who, f'nobody can {verb} before they have their balance', depth=depth)
            elif fix == 'rise' and c['balance'] == 'steady': self.between('rise', who, f'nobody can {verb} before standing up', depth=depth)
            elif fix == 'come_near' and t in self.names and c['balance'] in ('steady', 'off'):
                if proof is None:
                    self.hold_path('no established source approach');return False
                if c['balance'] == 'off': self.between('recover', who, f'nobody can go to {n} before they have their balance', depth=depth)
                self.between('walk', who, f"continues the source approach {proof['source_action']} toward {n} on source support {proof['support']}; metric route and reach remain unproven", depth=depth, source_refs=(proof['source_action'],proof['support']), target=t, arrives=True)
            elif fix == 'grip_or_lift' and t:
                if t in self.sim.things and self.sim.holds(who,t):
                    self.hold_path('source specifies a different hand from the established grip; no invisible hand switch');return False
                if verb=='release' and t in self.sim.things:
                    self.hold_path('source release has no established current grip; never invent a pickup merely to release the prop');return False
                self.between('lift' if t in self.sim.things else 'grip', who, f'nobody can {verb} {n} before holding it', depth=depth, target=t)
            elif fix == 'release':
                held = next((x for x in c['hands'].values() if x and x != t), None)
                if held: self.between('put_down' if held in self.sim.things else 'release', who, f'a hand has to be free to {verb}', depth=depth, target=held)
    def land(self, who, over=False):
        below = next((s for s in self.sim.world['surfaces'] if s.endswith('_below')), None) if over else None
        return self.between('land', who, 'what falls and is not caught meets the ground', role='consequence', target=below or self.sim.ground)
    def catcher(self, n, who):
        """the later event in which someone else takes hold of a person who lost their footing, if it comes before they help themselves"""
        for e in self.ev[n + 1:]:
            if e['target'] == who and e['actor'] != who and e['verb'] == 'grip': return e          # to lift or carry someone is to come to them after the fall
            if e['actor'] == who and (ACTIONS[e['verb']]['channel'] == 'legs' or 'steady' in ACTIONS[e['verb']]['pre']) and e['verb'] != 'fall': return None
        return None

    def build(self):
        for n, e in enumerate(self.ev): self.current=e;self.unit = e['unit']; self.told(n, e)
        if self.held_units:return self.A
        for who, c in self.sim.people.items():
            if c['balance'] == 'off': self.between('recover', who, 'nobody is left off balance when the story ends', role='consequence')
        self.let_go()
        return self.A
    def told(self, n, e):
        verb, who = e['verb'], e['actor']; k = {x: copy.deepcopy(e[x]) for x in KEEP}; c = self.sim.people.get(who)
        if e.get('own_hand') in ('left','right','both'):k['hand']={'left':'Lhand','right':'Rhand','both':'both'}[e['own_hand']]
        if verb == 'lunge' and k['target'] is None: k['target'] = c['attention'] if c['attention'] in self.names else None
        if c and not k.get('hand') and e.get('target') in self.sim.things:
            held=[h for h,v in c['hands'].items() if v==e['target']]
            if held:k['hand']='both' if len(held)==2 else held[0]
        if c and not e['already']:
            if not c['present'] and verb != 'enter': self.between('enter', who, 'they were not in the scene before: they come in')
            ready=self.ready(dict(k, verb=verb, actor=who)) is not False; to = self.sim.people.get(k['recipient'])
            if ready and verb == 'give' and to and self.sim.free_hand(k['recipient']) is None:          # nobody can be handed a thing with both hands full
                full = to['hands'][X.HANDS[0]]; self.between('put_down' if full in self.sim.things else 'release', k['recipient'], 'a hand has to be free to be given something', target=full)
            if ready:self.lead_in(verb, who, k['target'],k.get('hand'))
        fall = (self.catches[e['id']] or self.tip_over(e)) if e['id'] in self.catches else None
        r = self.add(verb, who, 'told', e['prov'], self.join(e), event=e['id'], read_as=e['read_as'], **k); self.own[e['id']] = r
        parents=self.explicit_causes.get(e['id'],[])
        if len(parents)==1 and parents[0] in self.own and parents[0]!=e['id']:
            r['because_of']=self.own[parents[0]]['id']
        if c and not r.get('hand') and e['target'] and self.sim.holds(who, e['target']): r['hand'] = next(h for h in X.HANDS if c['hands'][h] == e['target'])
        if fall: fall['relations'].append(dict(type='before', to=r['id'], at='effect'))
        caught = verb == 'fall' and c and self.catcher(n, who)          # the help is already on its way while they fall
        if not caught and (not e['already'] or self.prev is None): self.prev = r
        if c and self.unit not in self.held_units: self.after(n, e, r)
        elif not c and verb == 'fall': self.land(who)
    def join(self, e):
        """the told relation to an earlier event, or simply after it"""
        # Loaded travel/turn use overlapping physical channels despite
        # different semantic verbs. Only an exact independently compared
        # explicit before/after relation on consecutive told actions may
        # allocate separate windows; never change ordinary/ambiguous turns.
        prev=self.prev
        if prev and prev['role']=='told' and prev['actor']==e['actor'] and not e['already'] and e['join']['type']=='next' and ((prev['verb'] in ('lift','carry') and e['verb']=='turn') or (prev['verb']=='turn' and e['verb']=='carry')):
            person=self.sim.people.get(e['actor'])
            held=[(h,v) for h,v in (person or {}).get('hands',{}).items() if v in self.sim.things and self.sim.things[v].get('held_by')==e['actor']]
            readers=self.reading.get('readers') or []
            independently_compared=len({r.get('name') for r in readers})>=2 and len({r.get('file_sha256') for r in readers})>=2 and (self.reading.get('recorded_as')=='fixture' or (self.reading.get('recorded_as')=='live' and bool(self.reading.get('review'))))
            rel=[r for r in self.reading.get('relations',[]) if r.get('type')=='order' and r.get('first')==prev['event'] and r.get('second')==e['id']]
            exact_order=False
            if len(rel)==1 and rel[0].get('relation')=='before' and rel[0].get('unit')==prev['unit']==e['unit']:
                z=rel[0];span=z.get('span',[]);cue=z.get('quote','').strip().lower()
                if len(span)==2 and all(type(i) is int for i in span):
                    lo,hi=span;exact_order=(cue=='after' and hi<=prev['prov']['span'][0]<e['prov']['span'][0]) or (cue=='before' and prev['prov']['span'][1]<=lo<hi<=e['prov']['span'][0])
            if len(held)==1 and independently_compared and exact_order and (prev['verb']=='turn' or prev['target']==held[0][1]) and (e['verb']=='turn' or e['target']==held[0][1]):
                return [dict(type='after',to=prev['id'])]
        to = self.own.get(e['join']['to'])
        if not e['already'] and to is None and self.prev and self.prev['actor']==e['actor'] and self.prev['target']==e['target'] and (self.prev['verb'],e['verb']) in (('lift','carry'),('carry','put_down')):
            return [dict(type='after',to=self.prev['id'])]
        return [] if e['already'] else self.follow(e['actor'], e['verb']) if to is None else [dict(type=e['join']['type'], to=to['id'])]
    def lead_in(self, verb, who, t, hand=None):
        """a hand travels before it closes"""
        lead = ACTIONS[verb].get('lead_in'); last = self.A[-1] if self.A else None
        if lead and t and not self.sim.holds(who, t) and not (last and (last['verb'], last['actor'],last['target']) == (lead, who,t) and (hand is None or last.get('hand')==hand)): self.between(lead, who, f'the hand has to get to {self.names.get(t, t)} before it can {verb}', target=t,hand=hand)
    def tip_over(self, e):
        """the last part of a lost footing: the drop, which ends in the hand that catches it"""
        who = e['target']; slip = self.fallen[who]; why = 'a caught fall has a drop before the catch; it ends when the hand closes'
        f = self.add('fall', who, 'consequence', inferred(why, slip['id'], who), [], because_of=slip['id'], manner=['over the open edge'] if any(x['target'] == who and x['back_onto'] for x in self.ev) else []); self.joins.append([f, slip['id'], why]); return f
    def after(self, n, e, r):
        """what follows of itself: a slip slides on until it is caught, a fall lands, a stumble is recovered, a rescue grip lets go"""
        who, verb = e['actor'], e['verb']; c = self.sim.people[who]; catch = self.catcher(n, who); nxt = self.ev[n + 1] if n + 1 < len(self.ev) else None
        if verb == 'fall':
            if catch: self.catches[catch['id']] = r
            else: self.land(who, e['over_edge'])
        elif ACTIONS[verb].get('leads_to') == 'loss_of_balance' and catch:
            why = 'a lost footing goes on until something stops it, and the catch comes later in the source'; self.fallen[who] = r; self.catches[catch['id']] = None
            s = self.add('slide', who, 'consequence', inferred(why, r['id'], who), [dict(type='after', to=r['id'])]); self.joins.append([s, r['id'], why])
        elif c['balance'] == 'off' and not catch and not (nxt and nxt['actor'] == who) and not any(x['actor'] == who and x['verb'] in ('recover', 'fall') for x in self.ev[n + 1:]):
            self.between('recover', who, 'nobody stays off balance: they catch themselves', role='consequence')
        if verb == 'recover' and not (nxt and nxt['join']['type'] == 'with'): self.let_go()
    def let_go(self):
        """a rescue grip ends once both stand, unless the source has more for those hands to do"""
        P = self.sim.people; keep = self.prev; still = {(x['actor'], x['target']) for x in self.ev if x['id'] not in self.own and ACTIONS[x['verb']]['channel'] == 'hands'}
        for who in sorted(P):
            for t in sorted({x for x in P[who]['hands'].values() if x in P}):
                if P[t]['balance'] == P[who]['balance'] == 'steady' and (who, t) not in still: self.prev = keep; self.between('release', who, 'both stand by themselves, so the grip has done its work', target=t)
        self.prev = keep


# ------------------------------------------------------------------ times
def ends(p, a):
    """does action a, later in the list, put an end to the same body's p"""
    if p['actor']==a['actor'] and p['target']==a['target'] and p['verb']=='carry' and a['verb'] in ('put_down','release'):return True
    if p['actor']==a['actor'] and p['verb']=='carry' and a['verb']=='turn' and p['role']==a['role']=='told' and any(r.get('type')=='after' and r.get('to')==p['id'] for r in a['relations']):return True
    P = ACTIONS[p['verb']]; stops = P['ends_with'] if X.is_elastic(p) else []
    return p['actor'] == a['actor'] != 'world' and ACTIONS[a['verb']]['channel'] in {P['channel'], *stops}
def solve(A, k, starts=None, *, panel_events=(), grid=1):
    """the earliest whole-frame times that keep every relation, with lengths k times natural -> (starts, lengths, last frame of content)"""
    low = {a['id']: (starts or {}).get(a['id'], 0) for a in A}; size = {a['id']: X.natural(a, k) for a in A}; by = {a['id']: a for a in A}; prior = {a['id']: [p for p in A[:n] if ends(p, a)] for n, a in enumerate(A)}; s = {}
    def least_end(a): return s[a['id']] + (X.least(a) if X.is_elastic(a) and a['verb']!='carry' else size[a['id']])
    def effect(a): return s[a['id']] + X.effect_offset(a, size[a['id']])
    panel_starts={a['event']:a['id'] for a in A if a.get('event') in panel_events}
    for _ in range(40 + 8 * len(A)):
        s.clear(); again = False
        for a in A:          # forwards: no earlier than everything it follows
            at = max([low[a['id']]] + [least_end(p) for p in prior[a['id']]])
            for r in a['relations']:
                if r['type'] == 'before' or r['to'] not in s: continue
                b = by[r['to']]; start = s[r['to']]; at = max(at, dict(after=least_end(b), once=max(effect(b), start + 1), during=start + 1, answers=start + X.REACTION).get(r['type'], start))
            if a.get('event') in panel_events:
                previous=panel_events[a['event']]
                if previous is not None:
                    prior_id=panel_starts.get(previous)
                    if prior_id not in s:raise PlanError('PLN-09','chronologically ordered scene openings','unresolved source scene boundary')
                    at=max(at,s[prior_id]+SHOT_MIN)
                at=-(-at//grid)*grid
            s[a['id']] = at
        for a in A:          # then what has to move because something later cannot come sooner
            i = a['id']
            for r in a['relations']:
                j = r['to']; b = by[j]
                if r['type'] == 'with' and s[i] - s[j] > 6 and low[j] < s[i] - 6: low[j] = s[i] - 6; again = True
                if r['type'] == 'during' and not X.is_elastic(b) and s[i] >= s[j] + size[j]: size[j] = s[i] - s[j] + 1; again = True
                if r['type'] == 'before':
                    meet = effect(b) if r.get('at') == 'effect' else s[j]; end = s[i] + size[i]
                    if end < meet: low[i] = meet - size[i]; again = True
                    if end > meet: low[j] = s[j] + end - meet; again = True
        if not again: return s, size, max(s[a['id']] + size[a['id']] for a in A)
    raise PlanError('PLN-09', 'relations that can all be true', 'the told order goes round in a circle')
def close(A, s, size, N):
    """times with what goes on carried to whatever ends it, or to the last frame"""
    T = {}
    for n, a in enumerate(A):
        i = a['id']; e = min([s[b['id']] for b in A[n + 1:] if ends(a, b)] + [N]) if X.is_elastic(a) else s[i] + size[i]
        T[i] = dict(f=[s[i], e], effect=s[i] + X.effect_offset(a, e - s[i]), phases=X.phase_frames(a, s[i], e - s[i]))
    return T
def delivery_grid(delivery_rates):
    """Smallest integer plan-frame step shared by all requested export rates."""
    if not isinstance(delivery_rates,(tuple,list)) or not delivery_rates or any(type(x) is not int or x not in (24,48,60) for x in delivery_rates) or len(set(delivery_rates))!=len(delivery_rates) or FPS not in delivery_rates:
        raise PlanError('PLN-10','unique supported delivery rates including the authoring rate 24',repr(delivery_rates))
    return math.lcm(*(Fraction(x,FPS).denominator for x in delivery_rates))

def fit(A, seconds, grid=1, exact_length=False, panel_events=()):
    """times for the length asked for, or natural ones -> (times, frames)"""
    tail = round(X.LIMIT['closing_hold_s'] * FPS)
    if seconds is None:
        s, size, end = solve(A, 1.0,panel_events=panel_events,grid=grid); N = -(-(end + tail) // grid) * grid
        return close(A, s, size, N), N
    if exact_length:
        frame_count=Fraction(str(seconds))*FPS
        if frame_count.denominator != 1 or frame_count.numerator % grid:
            raise PlanError('PLN-10',f'exact duration on shared delivery grid of {grid} authoring frames',f'{seconds} seconds is not a common terminal; choose an exact duration')
        N=frame_count.numerator
    else: N=round(seconds*FPS)
    lo, hi = 0, round(64 * X.LIMIT['stretch']); end = solve(A, 0,panel_events=panel_events,grid=grid)[2]
    if end > N: raise PlanError('PLN-10', f'at least {end / FPS:.2f} seconds for the actions told and what must come between them', f'{seconds} seconds asked for', end / FPS)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if solve(A, mid / 64,panel_events=panel_events,grid=grid)[2] + tail <= N: lo = mid
        else: hi = mid - 1
    s, size, end = solve(A, lo / 64,panel_events=panel_events,grid=grid); return close(A, s, size, N), N


# ------------------------------------------------------------------ answers owed
REFLEX = ('look', 'notice', 'turn', 'flinch', 'sway', 'nod', 'smile')          # answers the planner may give someone; anything more is for the source to tell
def view(base, A, T, N): return X.View(dict(base, actions=A, timing=dict(frames=N, actions=T, beats={}), beats=[], shots=[]))
def owes(V):
    """every answer owed -> (action, who, role, verbs, able)"""
    for i, a in V.known():
        sim = X.Sim(V.before[i])
        for who, role, verbs in X.owed(a, sim): yield a, who, role, verbs, X.able(sim.people[who])
def answer(V, a, who, verbs):
    """A possible timed answer. Source causality is only an explicit source link."""
    s, e = V.T[a['id']]['f']; causes=RS.cause_rows(V.P['source'],V.P['reader'].get('relations',[]),list(V.A.values()))
    hit = [b for b in V.A.values() if b['actor'] == who and b['verb'] in verbs and s + X.REACTION <= V.T[b['id']]['f'][0] <= e + X.ANSWER and RS.disposition(a,b,causes)!='UNRELATED']
    return min(hit, key=lambda b: (RS.disposition(a,b,causes)!='SOURCE_EXPLICIT_CAUSE',b['role'] != 'told', V.T[b['id']]['f'][0], b['id'])) if hit else None
def react(base, A, seconds, grid=1, exact_length=False, panel_events=()):
    """put in the answers the source leaves out, one at a time, solving again after each"""
    tried = set(); ids = len(A)
    while True:
        T, N = fit(A, seconds, grid, exact_length, panel_events); V = view(base, A, T, N)
        if base.get('unresolved'):return A,T,N
        gap = next(((a, who, verbs) for a, who, _, verbs, can in owes(V) if can and (a['id'], who) not in tried and not answer(V, a, who, verbs)), None)
        if gap is None: return A, T, N
        a, who, verbs = gap; tried.add((a['id'], who)); at = A.index(a) + 1; kind = V.kinds.get(a['actor'])
        for verb in [v for v in verbs if v in REFLEX]:
            ids += 1; prov = designed(f"candidate response to {a['actor']}'s {a['verb']} by {who}; actual reach/perception and response are unproved; independent review required")
            b = action(f'a{ids:02d}', a['unit'], who, verb, 'reaction', prov, [dict(type='answers', to=a['id'])], target=a['actor'] if kind in ACTIONS[verb]['target'] and kind != 'world' else None, because_of=a['id'])
            try: B = A[:at] + [b] + A[at:]; T2, N2 = fit(B, seconds, grid, exact_length, panel_events)
            except PlanError: continue
            V2 = view(base, B, T2, N2)
            if answer(V2, a, who, verbs) and not V2.lacks[b['id']]: A = B; break


# ------------------------------------------------------------------ beats, contacts, sounds, holds
def describe(a): return ' '.join(x for x in (a['actor'], a['verb'], a['target'], a['recipient'] and 'to ' + a['recipient']) if x)
def beats(source, A, T, N):
    """one beat for each unit that something is told from; it runs to the start of the next"""
    order = [u['id'] for u in source['units'] if any(a['unit'] == u['id'] and a['role'] == 'told' for a in A)]; out = []; cuts = []
    for u in order:
        mine = [T[a['id']]['f'][0] for a in A if a['unit'] == u and a['relations']]; cuts.append(max(min(mine), cuts[-1] + 1) if cuts else 0)
    for n, u in enumerate(order):
        mine = [a for a in A if a['unit'] == u]; told = [a for a in mine if a['role'] == 'told']; main = max(told, key=lambda a: ACTIONS[a['verb']]['weight'])
        for a in mine: a['beat'] = f'b{n + 1:02d}'
        out.append(dict(id=f'b{n + 1:02d}', units=[u], purpose=ACTIONS[main['verb']]['purpose'], summary='; '.join(dict.fromkeys(describe(a) for a in told)), state={}, prov=inferred('one beat for each sentence or panel something is told from', u)))
    return out, {b['id']: [a, z] for b, a, z in zip(out, cuts, cuts[1:] + [N])}

def contacts(V):
    """what touches what, from when to when. A grip lasts until the hand lets go"""
    out = []; steps = [(0, V.P['opening'])] + [(V.T[i]['effect'], V.after[i]) for i in V.order]; stops = [f for f, _ in steps[1:]] + [V.N]
    def runs(test):
        """[[from, to]] of the frames where the state passes the test"""
        R = []
        for (a, st), b in zip(steps, stops):
            if b <= a or not test(st): continue
            if R and R[-1][1] == a: R[-1][1] = b
            else: R.append([a, b])
        return R
    def add(c, a, f, load=None): out.append(dict(id=f'c{len(out) + 1:02d}', **c, action=a['id'], f=dict(zip(('approach', 'acquire', 'hold', 'release'), f)), load=load, reason=f"{a['verb']} by {a['actor']}", prov=inferred('what the action needs, by plan/actions.json', a['id'])))
    def load(a, x, start, stop):
        """a gripped person who is off their feet hangs on the one who grips them"""
        if x not in V.people or not any(st['people'][x]['balance'] == 'held' and st['people'][x]['support'] == a['actor'] and start <= f < stop for f, st in steps): return None
        return dict(claim=None, unit='N', bears=x, through=V.after[a['id']]['people'][a['actor']]['support'], frames=next(r for r in runs(lambda st: st['people'][x]['balance'] == 'held') if r[0] < stop and r[1] > start), why='the weight is not known until the rig has a mass')
    for i, a in V.known():
        (s, e), at = V.T[i]['f'], V.T[i]['effect']
        for c in X.owed_contacts(a, X.Sim(V.after[i])):
            x = c['b'].get('actor') or c['b'].get('object'); hand = c['a']['part']; start = at if c['mode'] in ('grip', 'touch') else s; stop = max(e, start + 1)
            if c['mode'] == 'grip' and hand in X.HANDS:
                r = next((r for r in runs(lambda st: st['people'][a['actor']]['hands'][hand] == x) if r[0] <= at < r[1]), None)
                if r: start, stop = at if r[0] == at else r[0], r[1]
            add(c, a, (min(s, start), start, [start, stop], stop), load(a, x, start, stop) if c['mode'] == 'grip' else None)
    held = lambda st, who, h: st['people'][who]['hands'][h]          # then every other time something is in a hand: from the first frame, or handed over by someone else
    for who in V.P['opening']['people']:
        for h in X.HANDS:
            for x in sorted({held(st, who, h) for _, st in steps} - {None}):
                for a, b in runs(lambda st: held(st, who, h) == x):
                    if any(c['mode'] == 'grip' and (c['a']['actor'], c['a']['part']) == (who, h) and x in c['b'].values() and c['f']['acquire'] <= a and c['f']['release'] >= b for c in out): continue
                    by = next((V.A[i] for i in V.order if V.T[i]['effect'] == a and x in (V.A[i]['target'], V.A[i]['actor'])), None) or next((y for y in V.P['actions'] if y['actor'] == who and x == y['target']), V.P['actions'][0])
                    add(X._contact(who, h, *(('actor', x, V.P['opening']['people'].get(x, {}).get('held_by', {}).get(who)) if x in V.people else ('prop', x, None)), 'grip', X.Sim(V.P['opening'])), by, (a, a, [a, b], b))
    return out
def sounds(V):
    out = []
    for i, a in V.known():
        L = ACTIONS[a['verb']]; cue = L['sound'] and L['sound'] + (f": {a['target']}" if a['target'] and L['channel'] == 'hands' else '')
        out.append(dict(id=f's{len(out) + 1:02d}', action=i, cue=cue, silent_because=None if cue else L['silent'], f=V.T[i]['effect'], prov=inferred('the sound the library gives this action', i)))
    return out
def holds(V):
    """a reason for every stretch in which someone does nothing"""
    out = []
    for who, runs in X.idle_runs(V).items():
        for a, b in runs:
            waits = [x for x in V.A.values() if x['actor'] == who and x['verb'] == 'wait' and x['role'] == 'told' and V.T[x['id']]['f'][0] <= a and V.T[x['id']]['f'][1] >= b]
            wait = max(waits,key=lambda x:V.T[x['id']]['f'][0]) if waits else None
            st = V.state_at(a)['people'][who];last=V.state_at(b-1)['people'][who]
            # A prior wait is not an everlasting source instruction. Camera
            # focus on someone else does not establish the idle actor's gaze.
            if wait:why='the source explicitly has them waiting throughout this interval'
            else:why='no activity specified here; author individual idle behavior or an explicit justified stillness/absence state'
            if st['attention'] is None or st['attention']!=last['attention']:why+='; attention unspecified or changes; do not infer gaze from camera focus'
            elif st['attention'] in V.people and not V.state_at(b-1)['people'][st['attention']]['present']:why+='; the last named attention target departs; reorientation or last-known target needs review'
            else:why+=f"; last stated attention: {st['attention']}; verify ongoing attention"
            out.append(dict(id=f'h{len(out) + 1:02d}', who=who, f=[a, b], reason=f"{why}; {st['posture']}; breathing/weight shifts are animation obligations, not measured movement", prov=wait['prov'] if wait else designed('unwritten idle activity requires individual authoring and review')))
    return out


# ------------------------------------------------------------------ shots and camera
def subject(a):
    """what a shot of this action is about: (focus, part, purpose)"""
    purpose = ACTIONS[a['verb']]['purpose']
    if a['actor'] == 'world': return 'world', 'the place', 'establish'
    return a['actor'], 'hands' if purpose == 'detail' else 'face' if purpose in ('look', 'reaction', 'talk') else 'body', purpose
def cuts(A, T, N):
    """[[from, to, main action]]: a new shot where the story turns to another person or another kind of action"""
    weight = lambda a: ACTIONS[a['verb']]['weight'] + 2 * a['mutual']; at = lambda a: T[a['id']]['f'][0]
    lead = sorted((a for a in A if a['role'] == 'told' or a['role'] != 'reaction' and weight(a) > 1), key=lambda a: (at(a), a['id'])); marks = [[0, lead[0]]]
    for a in lead[1:]:
        f = at(a); last, main = marks[-1]
        if f - last < SHOT_MIN or N - f < SHOT_MIN: marks[-1][1] = a if last and weight(a) > weight(main) else main          # the heavier of two things in one shot leads it
        elif subject(a) != subject(main) or f - last > SHOT_MAX: marks.append([f, a])
    out = []
    for (f, a), z in zip(marks, [m[0] for m in marks[1:]] + [N]):
        n = -(-(z - f) // SHOT_MAX); step = [f + (z - f) * k // n for k in range(n + 1)]; out += [[x, y, a] for x, y in zip(step, step[1:])]
    return out
def shared_cuts(A,T,N,grid):
    """Bounded grid alignment of an existing adaptive cut partition.

    Each internal mark may move by less than one shared-grid step, and each
    shot retains its semantic lead. Dynamic programming chooses a feasible
    minimum-displacement partition; ties prefer earlier cuts (the source
    action remains in the next shot when possible). The canonical plan rules
    subsequently check actual begins, visibility, and camera continuity.
    """
    original=cuts(A,T,N)
    if N%grid: raise PlanError('PLN-13','shared terminal alignment',f'{N} frames is off grid {grid}')
    if len(original)==1: return original
    marks=[x[0] for x in original]+[N]
    states={0:(0,[0])}
    for i,mark in enumerate(marks[1:],1):
        opts=[N] if i==len(marks)-1 else sorted({mark//grid*grid,-(-mark//grid)*grid})
        nxt={}
        for dest in opts:
            for prev,(cost,path) in states.items():
                if not SHOT_MIN<=dest-prev<=SHOT_MAX:continue
                candidate=(cost+abs(dest-mark),path+[dest])
                if dest not in nxt or candidate<nxt[dest]:nxt[dest]=candidate
        if not nxt:raise PlanError('PLN-13',f'shared-grid cuts preserving {SHOT_MIN}–{SHOT_MAX} frames per shot',f'no bounded alignment around cut {mark}; replan')
        states=nxt
    path=states[N][1]
    return [[a,b,old[2]] for old,a,b in zip(original,path,path[1:])]

def detail_hand_policy(V,focus,part,lo,hi,extra):
    """Choose source-grounded moving detail before metric stage, not a
    renderer fallback. Exact single-side owned-hand phrase required.
    Release can inherit exact prior told grip only while still held.
    """
    if focus not in V.people or part!='hands':return None
    if extra:return dict(eligible=False,moving=False,actions=[],why='interaction includes other actor; wider body/contact context')
    acts={a['event']:a for a in V.P['actions'] if a['role']=='told'}
    E={e['id']:dict(e,prov=acts[e['id']]['prov']) for e in V.P['reader']['events'] if e['id'] in acts}
    reading=dict(events=list(E.values()),account=V.P['reader']['account'])
    def side(a):
        e=E.get(a['event']);return prop_semantics.hand_evidence(V.P['source'],reading,e) if e else None
    exact=[];moving=[];bad=False
    for i,a in V.A.items():
        if a['actor']!=focus or a['role']!='told' or ACTIONS[a['verb']]['channel']!='hands':continue
        u,v=V.T[i]['f']
        if u>=hi or v<=lo:continue
        proof=side(a)
        if proof is None and a['verb']=='release' and a.get('hand') in X.HANDS:
            h=a['hand'];t=a['target']
            # The independently read source grip establishes which hand
            # withdraws; a producer-assigned hand alone cannot prove it.
            if V.before[i]['people'][focus]['hands'][h]==t:
                prior=[b for b in V.A.values() if b['actor']==focus and b['role']=='told' and b['target']==t and b['verb']=='grip' and b['hand']==h and V.T[b['id']]['effect']<=u and side(b)]
                if len(prior)==1:proof=side(prior[0])
        if proof is None or proof['hand'] not in ('left','right') or a.get('hand')!={'left':'Lhand','right':'Rhand'}[proof['hand']]:bad=True;continue
        exact.append((i,proof['hand']))
        if a['verb'] in ('reach','grip','release','take','lift','pull','put_down','give','offer','drop','hit','touch'):moving.append(i)
    if bad or not exact or len({h for _,h in exact})!=1:
        return dict(eligible=False,moving=False,actions=[],why='no exact single source hand for this shot interval; show broader context')
    return dict(eligible=True,moving=bool(moving),actions=moving,why='source moving hand action '+','.join(moving) if moving else 'source hand detail remains still')

def framing(purpose, focus, part, crowd, busy, moving, past,detail=None):
    """the first framing for this purpose that breaks no cut rule and still shows what the body does. busy: the parts of the body that act in what is told"""
    share = CAM['head_share']; prev = past[-1] if past else None; O = CAM['purposes'][purpose]
    def fault(o):
        same = prev and (prev['focus'], prev['part']) == (focus, part) and o['size'] in share and prev['size'] in share
        jump = bool(same) and max(share[o['size']] / share[prev['size']], share[prev['size']] / share[o['size']]) < 1.5
        third = len(past) > 1 and all((p['size'], p['angle'], p['move']) == (o['size'], o['angle'], o['move']) for p in past[-2:])
        # Exact moving-hand inserts outrank a static union envelope. For an
        # unknown/finished hand, a medium body shot is more honest than an
        # unsupported insert or face crop. Normal camera rules still apply.
        detail_penalty=0
        if detail is not None:
            if o['size']=='insert':
                if not detail['eligible']:detail_penalty=100
                elif detail['moving'] and o['move']!='tracking':detail_penalty=10
                elif not detail['moving'] and o['move']=='tracking':detail_penalty=10
            elif o['size'] in ('close-up','extreme close-up'):detail_penalty=20
        return 4 * jump + 4 * third + 2 * (crowd and o['size'] in CLOSE and purpose != 'detail') + 3 * X.hides(o['size'], busy) + ('legs' in busy and o['size'] == 'medium') + (o['move'] == 'tracking' and not (moving or detail and detail['moving']))+detail_penalty
    return min(O, key=lambda o: (fault(o), O.index(o)))
def shots(V, order, axis, light, partition=None, chapter_guidance=None):
    P = V.P; T = V.T; span = P['timing']['beats']; out = []
    for n, (a, b, main) in enumerate(partition if partition is not None else cuts(P['actions'], T, V.N)):
        begins = [x for x in P['actions'] if a <= T[x['id']]['f'][0] < b]; first, last = V.state_at(a)['people'], V.state_at(b - 1)['people']; there = [i for i in order if first[i]['present'] or last[i]['present']]
        focus, part, purpose = subject(main); purpose = 'establish' if n == 0 else 'detail' if focus in V.props and purpose not in ('impact', 'work') else purpose
        seen = {main['target']} | {x for y in begins if y['role'] == 'told' for x in (y['actor'], y['target'], y['recipient'])}
        if focus in first: seen |= {*first[focus]['held_by'], *first[focus]['hands'].values()}          # who holds or is held is in the same picture
        guidance=(chapter_guidance or {}).get((a,b))
        if guidance:seen.update(guidance['actors'])  # exact canonical observed actors, still subject to actual presence and framing
        extra = [i for i in there if i != focus and (i in seen or purpose == 'establish')]; on = [i for i in order if i in [focus] + extra]
        detail=detail_hand_policy(V,focus,part,a,b,extra) if purpose=='detail' else None
        o = framing(purpose, focus, part, bool(extra), {ACTIONS[y['verb']]['channel'] for y in begins if y['role'] == 'told' and y['actor'] in on}, bool(first.get(focus, {}).get('moving')), out,detail=detail); eyes = []
        for y in begins:
            if y['target'] not in V.people or y['actor'] not in on or 'attend' not in ACTIONS[y['verb']]['effects']: continue
            e = {'from': y['actor'], 'to': y['target'], 'screen': 'right' if order.index(y['target']) > order.index(y['actor']) else 'left', 'eyes': V.after[y['id']]['people'][y['actor']]['eyes']}
            if e not in eyes: eyes.append(e)
        mine = [B for B in P['beats'] if span[B['id']][0] < b and span[B['id']][1] > a]; units = list(dict.fromkeys([u for B in mine for u in B['units']] + [y['unit'] for y in begins]))
        passive,_=PS.collect(P['source'],P['reader'].get('relations',[]),P['props'],P['reader']['events'])
        if n:units=[u for u in units if u not in {c['unit'] for c in passive}]
        source_events={y['event'] for y in begins if y['role']=='told'}
        # Exact sealed chapter source contexts carry into their existing
        # canonical panel event shot. No fake show/idle/repeated action.
        units=list(dict.fromkeys(units+[r['unit'] for r in P['reader'].get('relations',[]) if r.get('type')=='chapter-context' and r.get('event') in source_events]))
        doing = lambda i: next((V.A[j]['verb'] for j in V.order[::-1] if V.A[j]['actor'] == i and T[j]['f'][0] < b), 'wait')
        place = 'from left to right: ' + ', '.join(on) if len(on) > 1 else f'{on[0]} off centre, with room on the side they face or move to' if on else 'the place, with room for what moves in it'
        out.append(dict(id=f'{n + 1:02d}', beats=[B['id'] for B in mine], units=units, f=[a, b], start_i=a, purpose=purpose, size=o['size'], angle=o['angle'], move=o['move'], lens=CAM['lens'][o['size']], axis=axis, focus=focus, part=part, extra=extra,
                        actions=[y['id'] for y in begins], eyelines=eyes, off_camera=[dict(who=i, doing=doing(i)) for i in there if i not in on], compose=place, light=light, beat='; '.join(B['summary'] for B in mine), feel=CAM['feel'][ACTIONS[main['verb']]['purpose']],
                        why=f"{describe(main)}: {o['why']}"+(f"; {detail['why']}" if detail else '')+(f"; canonical panel visible actor intent {', '.join(guidance['panels'])}" if guidance else ''), entry=[y['actor'] for y in begins if y['verb'] == 'enter'], exit=[y['actor'] for y in begins if y['verb'] == 'leave'], transition='cut' if n else 'opening image', prov=designed(f'framing for {purpose}, by plan/camera.json'+(f"; exact chapter context {guidance['context_sha256']}" if guidance else ''))))
    return out
def presence(V):
    """who exists in the scene, for every frame. What the camera sees of them is another matter, measured later"""
    out = {}
    for who in sorted(V.people):
        rows = []
        for f in sorted({0, *(V.T[i]['effect'] for i in V.order if V.A[i]['actor'] == who and V.A[i]['verb'] in ('enter', 'leave'))} - {V.N}):
            state = 'present' if V.state_at(f)['people'][who]['present'] else 'absent'
            if rows and rows[-1]['state'] == state: continue
            if rows: rows[-1]['f'][1] = f
            rows.append(dict(f=[f, V.N], state=state, reason='in the scene, seen or not' if state == 'present' else 'has not come in yet' if f == 0 else 'has left the scene'))
        out[who] = rows
    return out


# ------------------------------------------------------------------ the whole plan
def world_facts(reading):
    facts = [dict(f) for f in reading['facts']]; when = next((f for f in facts if f['what'] == 'time of day'), None); known = when and when['value'] in LEX['times']
    light = LEX['times'][when['value']] if known else 'even light; the source gives no time of day the reader knows'
    facts.append(dict(id='light', what='light', value=light, prov=inferred(f"what {when['value']} looks like", when['prov']['unit']) if known else designed('no known time of day is given, so the light stays neutral')))
    return facts + [dict(id='fact_' + e['id'], what='weather or light changes', value=e['verb'], prov=e['prov']) for e in reading['events'] if e['actor'] == 'world' and e['verb'] in ('gust', 'calm', 'rain', 'snow', 'rain_stop', 'runoff', 'thunder', 'darken')], light
def give_time(A, reading):
    """a sentence whose every action was already going on still gets its own time on the screen"""
    for u in dict.fromkeys(e['unit'] for e in reading['events']):
        mine = [a for a in A if a['unit'] == u]; n = A.index(mine[-1])
        if any(a['relations'] for a in mine) or A.index(mine[0]) == 0: continue
        before = next((a for a in A[:n][::-1] if a['relations'] and a['unit'] != u), A[0])
        A.insert(n + 1, action(f'a{len(A) + 1:02d}', u, 'world', 'show', 'connecting', inferred('what already goes on is given time to be seen', mine[0]['id']), [dict(type='once', to=before['id'])]))
def renumber(A, joins, T):
    """ids in the order the actions stand, everywhere they are named"""
    R = {a['id']: f'a{n + 1:02d}' for n, a in enumerate(A)}
    links = [dict(action=R[a['id']], joins=[R[before]] if before else [], why=why) for a, before, why in joins]
    for a in A:
        a['id'] = R[a['id']]; a['because_of'] = R.get(a['because_of']); a['relations'] = [dict(r, to=R[r['to']]) for r in a['relations']]
        if a['prov']['kind'] == 'inferred': a['prov'] = dict(a['prov'], **{'from': [R.get(x, x) for x in a['prov']['from']]})
    return links, {R[i]: t for i, t in T.items()}
def chapter_grid_events(reading):
    """Natural scene openings supported by exact independent panel context.

    Match a panel's context event to one explicitly read place identity.
    Unresolved location requires independent chapter assembly to fail closed.
    Constrain chronological location transitions in the timing solve itself,
    including a readable minimum opening shot. Never retime measured audio.
    """
    rows=[r for r in reading.get('relations',[]) if r.get('type')=='chapter-context']
    places={x['id'] for x in reading['entities'] if x['kind']=='place'}
    order={e['id']:n for n,e in enumerate(reading['events'])}
    by={}
    for r in rows:
        if r['event'] not in order:return {}
        z=by.setdefault(r['panel'],{'events':set(),'places':set()});z['events'].add(r['event'])
        z['places'].update(a['entity'] for a in reading.get('account',[]) if a['unit']==r['unit'] and a.get('entity') in places and a.get('how') in ('named','place','reference'))
    # Only exact, complete and unique declared panel-location associations.
    if len(by)<2 or any(len(x['events'])!=1 or len(x['places'])!=1 for x in by.values()):return {}
    panels=sorted(((next(iter(x['events'])),next(iter(x['places']))) for x in by.values()),key=lambda x:order[x[0]])
    if len({e for e,p in panels})!=len(panels):return {}
    out={};last_place=None;previous=None
    for event,location in panels:
        if location!=last_place:out[event]=previous;previous=event;last_place=location
    return out if len(out)>1 else {}

def make(source, reader=None, seconds=None, reading=None, delivery_rates=(24,)):
    """the plan. PlanError when none can be made; it carries the finding"""
    grid=delivery_grid(delivery_rates); exact_length=tuple(delivery_rates)!=(FPS,)
    if seconds is not None and not 0 < seconds < 36000: raise PlanError('PLN-10', 'a length above 0 s', f'{seconds} s asked for')
    reading = copy.deepcopy(reading or (reader or story.OfflineReader()).read(source))
    if not reading['events']: raise PlanError('PLN-02', 'at least one action read from the source', 'nothing was read: ' + '; '.join(f'"{x["words"]}" ({x["why"]})' for x in reading['unresolved'])[:600])
    effect_rows,physical_holds=source_effects(reading,source);ownership=[];initial_issues=[]
    people, props, places = cast(reading); start = opening(reading,people,props,places,ownership,initial_issues,source)
    population,pop_holds=POP.roster(source,people,X.stem,known_people=story.PEOPLE)
    _,action_holds=POP.group_actions(source,population,reading['events'],X.VERB_FORMS);pop_holds+=action_holds
    reading['unresolved'] += [x for x in physical_holds+initial_issues+pop_holds if x not in reading['unresolved']]
    B = Builder(reading, start); A = B.build(); give_time(A, reading)
    facts, light = world_facts(reading); order = [p['id'] for p in people]; axis = dict(left=order[0] if order else 'world', right=order[-1] if order else 'world', direction=[1, 0, 0], rule='the camera stays on one side of the line from left to right')
    gaps = [dict(unit=g['between'][0], words=' to '.join(g['between']), why=f"the shot seed finds a gap here: comes in {', '.join(g['enter']) or 'nobody'}, goes {', '.join(g['leave']) or 'nobody'}; a person says whether a drawing is missing", kind='unknown', reason='ambiguous') for g in source['gaps']]
    base = dict(format=X.FORMAT, rules=X.RULES, status='BLOCKED' if any(x['kind'] == 'unread' for x in reading['unresolved']) else 'COMPLETE', source=source, library=X.library_sha(), fps=[FPS, 1],
                reader=dict(worker=reading['worker'], recorded_as=reading['recorded_as'], source_sha256=source['sha256'], cast=[dict(id=e['id'], kind=e['kind'], traits=e['traits'], owner=e['owner'], marks=e['marks']) for e in reading['entities']], account=reading['account'], choices=reading['choices'], noted=reading['noted'], readers=reading.get('readers', []), relations=reading.get('relations', []), text_sha256=reading.get('text_sha256'), review=reading.get('review'), events=story.ledger(reading), source_effects=effect_rows, initial_ownership=ownership),
                world=dict(facts=facts), stage=dict(order=order, axis=axis), characters=people, props=props, places=places, opening=start, excluded=source['excluded'], unresolved=reading['unresolved'] + gaps)
    chapter_credits=[dict(unit=r['unit'],reason='exact canonical chapter credit-only record; not a story event') for r in base['reader'].get('relations',[]) if r.get('type')=='chapter-credit']
    if chapter_credits:base['excluded']=base['excluded']+chapter_credits
    panel_events=chapter_grid_events(reading) if exact_length else {}
    A, T, N = react(base, A, seconds, grid, exact_length,panel_events); links, T = renumber(A, B.joins, T); links += [dict(action=a['id'], joins=[a['relations'][0]['to']], why=a['prov']['why']) for a in A if a['verb'] == 'show' and a['role'] == 'connecting']
    bs, span = beats(source, A, T, N)
    # Canonical panel context is in the same exact source event's beat and
    # shot, preserving the whole chapter downstream inventory. It never
    # becomes a second told action just to satisfy coverage.
    for r in base['reader'].get('relations',[]):
        if r.get('type')!='chapter-context':continue
        a=next((a for a in A if a['role']=='told' and a['event']==r['event']),None)
        if a:
            b=next(b for b in bs if b['id']==a['beat'])
            if r['unit'] not in b['units']:b['units'].append(r['unit'])
    # Exact passive opening context is carried by the opening shot, not invented as an action.
    context,_=PS.collect(source,base['reader']['relations'],props,reading['events'])
    units=[c['unit'] for c in context if start['things'][c['target']]['at']==c['support'] and start['things'][c['target']]['held_by'] is None]
    if units:bs[0]['units']=list(dict.fromkeys([*units,*bs[0]['units']]))
    why = 'the length the caller asked for' if seconds is not None else 'the natural lengths in plan/actions.json, added up'
    if exact_length:
        rates=', '.join(map(str,sorted(delivery_rates)))
        if seconds is None:
            natural=solve(A,1.0,panel_events=panel_events,grid=grid)[2]+round(X.LIMIT['closing_hold_s']*FPS)
            why=f'natural {natural} authoring frames, explicit terminal extension {N-natural} frame(s) for shared {rates} fps grid {grid}; finite actions are not rescaled, any ongoing elastic action may persist to the common end'
        else:why=f'exact requested duration, {N} authoring frames on shared {rates} fps grid {grid}; no duration rounding'
        if panel_events:why+='; exact independently read canonical location opening events scheduled on common grid with minimum readable shot duration before action timing; source order and finite phase durations retained; no measured narration retiming'
    P = dict(base, seconds=N / FPS, seconds_prov=designed(why), actions=A, beats=bs, shots=[], connecting=links, timing=dict(hz=[FPS, 1], samples_n=N + 1, frames=N, actions=T, beats=span)); V = X.View(P)
    for b in bs: b['state'] = V.beat_state[b['id']]
    P['reactions'] = []
    for a, who, role, verbs, can in owes(V):
        b = answer(V, a, who, verbs); none = None if b else ('source understanding incomplete; reaction not invented' if P.get('unresolved') else 'no answer fits in the time left') if can else 'off their feet at that moment and unable to answer'
        P['reactions'].append(dict(id=f"r{len(P['reactions']) + 1:02d}", to=a['id'], actor=who, role=role, by=b and b['id'], none_because=none, prov=b['prov'] if b else inferred('their state at that moment', a['id'], who)))
    partition=shared_cuts(A,T,N,grid) if exact_length else None
    P.update(contacts=contacts(V), sounds=sounds(V), holds=holds(V), shots=shots(V, order, axis, light, partition=partition), presence=presence(V))
    if exact_length:
        for shot,raw in zip(P['shots'],cuts(A,T,N)):
            shot['prov']['why']+=f"; shared {rates} fps grid {grid}: adaptive cut {raw[:2]} gives {shot['f']}, action roster rederived"
        P=X.seal(json.loads(X.canon(P)))
        # Hold actual temporal/visibility/camera flaws rather than returning a
        # native-looking grid that lost source content or sped up movement.
        rules={'PLN-02','PLN-06','PLN-07','PLN-08','PLN-09','PLN-10','PLN-11','PLN-12','PLN-13','PLN-14'}
        faults=[f for f in X.check(P) if f['rule'] in rules and f['verdict']=='FAIL']
        if faults and P['status']!='BLOCKED': raise PlanError(faults[0]['rule'],'normal source, temporal and camera gates after shared-clock planning',str(faults[0]['observed']))
        return P
    return X.seal(json.loads(X.canon(P)))


def validate_source_effects(plan,reading):
    """Independent replay of exact semantic ledger against a supplied current
    reading. Returns faults; no signer or native measurement is asserted.
    Gate callers must independently pin the reading and source first.
    """
    issues=[];source=plan['source'];errors=story.check_reading(reading,source)
    if errors:return ['independent reading invalid: '+str(errors)[:300]]
    if plan['reader']['events']!=story.ledger(reading):issues.append('source event ledger differs')
    if plan['reader'].get('relations',[])!=reading.get('relations',[]):issues.append('source state/cause/order relation ledger differs')
    rows,holds=source_effects(reading,source);ownership=[];initial_issues=[]
    people,props,places=cast(reading);start=opening(reading,people,props,places,ownership,initial_issues,plan['source'])
    if plan['reader'].get('source_effects')!=rows:issues.append('typed source effects missing or changed')
    if plan['reader'].get('initial_ownership')!=ownership:issues.append('initial ownership source/assumption inventory differs')
    if plan['opening']!=start:issues.append('initial replay state differs from exact source assertions and declared assumptions')
    if plan['characters']!=people:issues.append('source individual actor roster/count differs')
    population,pop_holds=POP.roster(source,people,X.stem,known_people=story.PEOPLE)
    _,action_holds=POP.group_actions(source,population,reading['events'],X.VERB_FORMS);pop_holds+=action_holds
    if any(x not in plan['unresolved'] for x in pop_holds):issues.append('source population cardinality hold removed')
    if pop_holds and plan['status']!='BLOCKED':issues.append('unresolved source population falsely executable')
    if any(x not in plan['unresolved'] for x in holds+initial_issues):issues.append('unsupported physical or conflicting source hold removed')
    if (holds or initial_issues) and plan['status']!='BLOCKED':issues.append('unsupported source effects falsely executable')
    told=[a for a in plan['actions'] if a['role']=='told']
    for e in reading['events']:
        matches=[a for a in told if a['event']==e['id']]
        if len(matches)!=1:issues.append('source event missing or duplicated: '+e['id']);continue
        a=matches[0]
        if any(a[k]!=e[k] for k in ('unit','actor','verb','target','recipient')) or a['prov']!=e['prov']:
            issues.append('source event actor/target/provenance changed: '+e['id'])
    return issues


# ------------------------------------------------------------------ for the gates that came before
FOCUS = dict(hands='Rhand', face='head', body='chest')
OLD_POSTURE = dict(sitting='kneeling')          # gates/world_actors.py has no sitting; kneeling is its nearest band of heights
def rows(P):
    """SHOTS, STATES, EVENTS, ANCHORS, ROWS, EXCLUDED, CARRIED: plain values, as plan/coverage.py, grey3d/camera_gate.py, gates/timeline.py and gates/world_actors.py read them"""
    V = X.View(P); src = {a['id']: a['unit'] for a in P['actions'] if a['role'] == 'told'}; S = []; lines = []; carried = {}; first = {}; states = {}
    told_in = {u:b['summary'] for b in P['beats'] for u in b['units']}
    passive_context={r['unit']:r for r in PS.collect(P['source'],P['reader'].get('relations',[]),P['props'],P['reader']['events'])[0]}
    def sec(f): return f / FPS
    for s in P['shots']:
        fresh = [u for u in s['units'] if u not in first]; fresh=[u for u in fresh if u not in passive_context]+[u for u in fresh if u in passive_context]; first.update({u: s['id'] for u in fresh}); focus = s['focus'] if s['focus'] in V.people else None
        S.append(dict(id=s['id'], t=(sec(s['f'][0]), sec(s['f'][1])), panel=fresh[0] if fresh else None, size=s['size'], angle=s['angle'], move=s['move'], focus=focus, part=FOCUS.get(s['part'], 'chest'), extra=s['extra'], contact=[(c['a']['actor'], c['a']['part']) for c in P['contacts'] if c['mode'] == 'grip' and c['action'] in s['actions'] and c['a']['actor'] in [s['focus']] + s['extra']],
                      beat=s['beat'], feel=s['feel'], why=s['why'], compose=s['compose'], light=s['light'], cam=None, on=[x for x in [focus] + s['extra'] if x]))
        lines.append(dict(id=s['id'], panel=fresh[0] if fresh else None, sec=sec(s['f'][1] - s['f'][0]), what=s['why'], sec_authored=False))
        for u in fresh[1:]:
            context=next((r for r in P['reader'].get('relations',[]) if r.get('type')=='chapter-context' and r['unit']==u),None)
            if u in passive_context:carried[u]=dict(shot=s['id'],as_='context',line=passive_context[u]['quote'],why='exact opening passive support context, no second action');continue
            carried[u]=dict(shot=s['id'],as_='context',line=context['quote'],why=f"canonical panel source context carried by exact event {context['event']}, no second action") if context else dict(shot=s['id'],as_='action',line=told_in[u],why=f"its action is seen inside shot {s['id']}, which begins with {fresh[0]}")
    changes = sorted({0, *(V.T[i]['effect'] for i in V.order), *(f for h in P['holds'] for f in h['f'])} - {V.N})
    for who in sorted(V.people):
        spans = []
        for f in changes:
            c = V.state_at(f)['people'][who]; act = next((V.A[i] for i in V.order[::-1] if V.A[i]['actor'] == who and V.T[i]['effect'] <= f), None); still = next((h['reason'] for h in P['holds'] if h['who'] == who and h['f'][0] <= f < h['f'][1]), None)
            row = dict(state=describe(act) if act else c['posture'], conscious=c['conscious'], posture=OLD_POSTURE.get(c['posture'], c['posture']), condition=c['balance'], support=c['support'] or 'nothing: in the air', attention=c['attention'] if c['attention'] in V.people else None,
                       goal=act['verb'] if act else 'wait', source=src.get(act['id'], 'own choice') if act else 'own choice', **({'still': still} if still else {})) if c['present'] else None
            if spans and spans[-1][1] == row: continue
            spans.append([f, row])
        out = [(sec(f), sec(z), row) for (f, row), z in zip(spans, [x[0] for x in spans[1:]] + [V.N])]; states[who] = [dict(t=(a, b), **row) for a, b, row in out if row]
        if states[who] and out[0][2] is None: states[who][0]['appears'] = 'comes into the scene'
        if states[who] and out[-1][2] is None: states[who][-1]['leaves'] = 'goes out of the scene'
    events = [dict(id=i, t=(sec(V.T[i]['f'][0]), sec(V.T[i]['f'][1])), at=V.A[i]['actor'], by=[V.A[i]['actor']], reach=ACTIONS[V.A[i]['verb']]['reach'], what=describe(V.A[i]), source=src.get(i, 'own choice')) for i in V.order if ACTIONS[V.A[i]['verb']]['salient'] and V.A[i]['actor'] in V.people]
    return dict(SHOTS=S, STATES=states, EVENTS=events, ANCHORS=dict(axis=(100.0, 1.0, 0.0)), ROWS=lines, EXCLUDED={x['unit']: x['reason'] for x in P['excluded']}, CARRIED=carried)
def export(P):
    """the same as a python file of plain values"""
    head = f'"""Written by plan/planner.py from a {X.FORMAT} plan. Do not edit: change the plan and export again.\nplan_sha256 {P["plan_sha256"]}\nstatus {P["status"]}. ANCHORS axis is a direction along +x, not a place: positions are the movement stage\'s work. cam is None: no lens position exists yet."""\n'
    return head + ''.join(f'{k} = {v!r}\n' for k, v in rows(P).items())


# ------------------------------------------------------------------ for the declarative chain (story-screenplay-1, story-scene-1)
SIZE_OUT = {'extreme wide': 'extreme-wide', 'close-up': 'close', 'extreme close-up': 'extreme-close'}
PURPOSE_OUT = dict(establish='establish', reaction='reaction', detail='contact', talk='dialogue', look='reaction', rest='hold')
def declarative(P):
    """the parts of screenplay.json and scene.json this plan can fill. Everything else is named in unresolved, never given a value"""
    first = {}; shots_ = []; again = []; did = lambda i, *v: any(a['actor'] == i and a['verb'] in v for a in P['actions'])
    for s in P['shots']:
        fresh = [u for u in s['units'] if u not in first]; again += [dict(shot=s['id'], panel=u, first=first[u]) for u in s['units'] if u in first]; first.update({u: s['id'] for u in fresh})
        shots_.append(dict(id=s['id'], scene='scene-1', panels=fresh, duration_frames=s['f'][1] - s['f'][0], camera=dict(size=SIZE_OUT.get(s['size'], s['size']), angle=s['angle'], move=s['move'].replace(' ', '-')), carried=[],
                           intent=dict(purpose=PURPOSE_OUT.get(s['purpose'], 'action'), focus_refs=[s['focus']] + s['extra'], framing_reason=s['why'])))
    links = [dict(actor='actor:' + c['a']['actor'], hand=c['a']['part'][0] + 'H', target='actor:' + c['b']['actor'] if 'actor' in c['b'] else 'object:' + c['b']['object'], joint=c['b'].get('part'), frames=[c['f']['acquire'], c['f']['release']]) for c in P['contacts'] if c['mode'] == 'grip']
    phases = [dict(action=a['id'], actor=a['actor'], phase=LIB['aligned']['transition'][a['verb']], frames=P['timing']['actions'][a['id']]['f']) for a in P['actions'] if a['verb'] in LIB['aligned']['transition']]
    actors = [dict(id='actor:' + c['id'], gait='run' if did(c['id'], 'run') else 'walk' if did(c['id'], 'walk', 'carry', 'enter') else 'none') for c in P['characters']]
    missing = {'screenplay.scenes[].location_claim': 'needs a claim id of the evidence ledger', 'screenplay.author, adapter': 'the plan is made by rules, not by a named person', 'screenplay.excluded[].reviews': 'needs a person',
               'scene.assets, scene.bindings, scene.actors[].rig_asset, scene.objects[].asset': 'no designs are chosen in a plan', 'scene.actors[].root_path, pose_keys': 'places and poses are the movement stage',
               'scene.places[].foot, height; scene.objects[].position': 'no size or position is in the source', 'scene.wind.direction, strength': 'the source says that it blows, not how hard or from where', 'scene.cameras': 'eye, look and roll need the solved movement'}
    return dict(screenplay=dict(format='story-screenplay-1', fps=FPS, scenes=[dict(id='scene-1', transition='start')], shots=shots_, excluded=[dict(panel=x['unit'], reason=x['reason']) for x in P['excluded']]),
                scene=dict(actors=actors, places=[dict(id=p['id'], material=p['surfaces'][0]['material']) for p in P['places']], objects=[dict(id='object:' + p['id']) for p in P['props']], contact_links=links), transition_phases=phases,
                unresolved=[dict(field=k, why=v) for k, v in missing.items()] + [dict(field='screenplay.shots[].panels', why='that format stages a panel once; these are its later uses', again=again)])


# ------------------------------------------------------------------ the command line
def readable(source, reading, P=None, F=(), error=None):
    """what was read, in words a person can compare with their own list, and the exact words that were not"""
    E = {k: [e for e in reading['entities'] if e['kind'] == k] for k in ('character', 'prop', 'place', 'surface')}; un = P['unresolved'] if P else reading['unresolved']; L = [f"RESULT: {error or P['status'] + ', ' + X.verdict(F)}", '']
    for title, k in (('PEOPLE', 'character'), ('THINGS', 'prop'), ('PLACES', 'place'), ('SURFACES', 'surface')): L += [title] + [f"  {e['id']}  \"{e['prov'].get('quote')}\"" + (f"  {e['level']}" if e['level'] else '') + (f"  of {', '.join(e['owner'])}" if e['owner'] else '') + (f"  described: {', '.join(e['traits'])}" if e['traits'] else '') for e in E[k]] + ([] if E[k] else ['  none']) + ['']
    L.append('EVENTS, IN TOLD ORDER')
    for u in source['units']:
        L.append(f"  {u['id']}  {u['text']}")
        for e in reading['events']:
            if e['unit'] == u['id']: L.append(f"      {e['id']}  {describe(e)}" + (f" by the {e['target_part']}" if e['target_part'] else '') + (f"  how: {', '.join(e['manner'])}" if e['manner'] else '') + (f"  with the {e['own_hand']} hand" if e['own_hand'] else '') + (f"  moves: {', '.join(e['affects'])}" if e['affects'] else '') + (f'  says "{e["words"]}"' if e['words'] else '') + ('  (already going on)' if e['already'] else '') + f"   <- \"{e['prov'].get('quote')}\"")
    L += ['', f'UNRESOLVED: {len(un)}'] + [f"  {x['unit']}  {x['kind'].upper()}, {x['reason']}  \"{x['words']}\"  {x['why']}" for x in un] + ['', 'RULES NOT PASSED'] + [f"  {f['rule']} {f['verdict']}  {f['entity']}: {f['observed']}" for f in F if f['verdict'] not in ('PASS', 'NOT APPLICABLE')]
    return '\n'.join(L) + '\n'
def story_text(path): return Path(path).read_bytes().decode('utf-8')          # the bytes as they are: line ends count in the hash
def readers_files(argv, load, dump):
    """the commands for other readers: what they are given, their answer as a file, a person's signature"""
    if len(argv) == 3 and argv[0] == 'request': dump(argv[2], readings.request(story_text(argv[1]))); return 0
    if len(argv) == 3 and argv[0] == 'offline': Path(argv[2]).write_bytes(readings.offline(story_text(argv[1]))); return 0
    if len(argv) == 4 and argv[0] in ('register', 'opened'):
        try:
            if argv[0] == 'opened': reg = readings.opened(load(argv[1]), readings.sha_bytes(Path(argv[2]).read_bytes()), argv[3]); dump(argv[1], reg); return 0
            text = story_text(argv[1]); reg = load(argv[2]) if Path(argv[2]).exists() else readings.new_register(text)
            dump(argv[2], readings.register(reg, Path(argv[3]).read_bytes(), text)); return 0
        except readings.ReadingsError as x: print(f'NOT ENTERED. {x}'); return 1
    if len(argv) == 6 and argv[0] == 'review':
        sys.path.append(str(Path(__file__).resolve().parent.parent / 'studio')); import signer
        dump(argv[5], readings.review(load(argv[1]), signer.Signer(argv[2], argv[3]), argv[4])); return 0
    print(__doc__.split('\n\n')[1]); return 2
def compared(argv, out, load, dump):
    """the comparison the command line asks for: it keeps every raw file, and tells the register that the readings are open now"""
    text = story_text(argv[1]); raw = {p: Path(p).read_bytes() for p in argv[2:-2]}; kinds = {p: load(p) for p in raw}; form = lambda p: kinds[p].get('format') if isinstance(kinds[p], dict) else None
    signed = [kinds[p] for p in raw if form(p) == 'reading-review-1']; regs = [p for p in raw if form(p) == readings.REGISTER]; files = [raw[p] for p in argv[2:-2] if form(p) not in ('reading-review-1', readings.REGISTER)]
    C = readings.compare(text, files, kinds[regs[0]] if len(regs) == 1 else None, signed[0] if signed else None)
    keep = out.with_name(out.name + '.raw'); keep.mkdir(exist_ok=True)
    for b, end in [(Path(argv[1]).read_bytes(), 'txt')] + [(b, 'json') for b in raw.values()]: (keep / f'{readings.sha_bytes(b)}.{end}').write_bytes(b)
    reg = kinds[regs[0]]; known = {x['file_sha256'] for x in reg['entries'] if x['did'] == 'opened' and x['by'] == 'compare'}
    for b in files:
        if readings.sha_bytes(b) not in known: readings.opened(reg, readings.sha_bytes(b), 'compare')
    dump(regs[0], reg); dump(out.with_name(out.name + '.compared.json'), {k: v for k, v in C.items() if k != 'reading'}); return C
def main(argv):
    # Optional exact shared-delivery planning; existing command forms remain.
    rates=(24,)
    if argv and argv[0]=='--delivery-rates':
        try:
            rates=tuple(int(x) for x in argv[1].split(','));delivery_grid(rates)
        except (ValueError,IndexError):
            print('delivery rates must be a comma-separated unique subset of 24,48,60 including 24');return 2
        argv=argv[2:]
    load = lambda p: json.loads(Path(p).read_text(encoding='utf-8')); dump = lambda p, o: Path(p).write_text(json.dumps(o, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    if argv and argv[0] in ('request', 'offline', 'register', 'opened', 'review'): return readers_files(argv, load, dump)
    if len(argv) >= 4 and argv[-2] != 'natural' and not re.fullmatch(r'\d+(\.\d+)?', argv[-2]): print('SECONDS is a number or natural'); return 2
    if len(argv) == 3 and argv[0] == 'export': Path(argv[2]).write_text(export(load(argv[1])), encoding='utf-8'); return 0
    if len(argv) == 3 and argv[0] == 'declarative': dump(argv[2], declarative(load(argv[1]))); return 0
    if len(argv) == 4 and argv[0] == 'text': source = story.text_source(Path(argv[1]).read_text(encoding='utf-8'), 'typed story')
    elif len(argv) == 5 and argv[0] == 'chapter': source = story.chapter_source(load(argv[1]), load(argv[2]))
    elif len(argv) >= 6 and argv[0] == 'compare': source = story.text_source(story_text(argv[1]), 'typed story')
    else: print(__doc__.split('\n\n')[1]); return 2
    out = Path(argv[-1]); out.unlink(missing_ok=True); note = out.with_name(out.name + '.reading.txt'); C = None          # an old plan never stands in for a failed run
    if argv[0] == 'compare':
        try: C = compared(argv, out, load, dump)
        except readings.ReadingsError as x: text = f'RESULT: NO PLAN. The readings cannot be used. {x}\n'; note.write_text(text, encoding='utf-8'); print(text); return 1
        reading = C['reading']
    else: reading = story.OfflineReader().read(source)
    more = readings.readable(C) if C else ''
    try: P = make(source, seconds=None if argv[-2] == 'natural' else Fraction(argv[-2]) if rates!=(24,) else float(argv[-2]), reading=reading, delivery_rates=rates)
    except Exception as x: text = readable(source, reading, error=f'NO PLAN. {x}' if isinstance(x, PlanError) else f'NO PLAN. The planner itself failed: {type(x).__name__}: {x}') + more; note.write_text(text, encoding='utf-8'); print(text); return 1
    dump(out, P); F = X.check(P); text = readable(source, reading, P, F) + more; note.write_text(text, encoding='utf-8'); print(text); print(f"{len(P['shots'])} shots, {P['seconds']:g} s: {out} and {note}")
    return 3 if P['status']=='BLOCKED' else dict(PASS=0, FAIL=1).get(X.verdict(F), 3)
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
