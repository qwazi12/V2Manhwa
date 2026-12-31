"""F5 PLANNER SUITE (plan/story.py, plan/planner.py, plan/schema.py, plan/actions.json).
  python3 regress/f5_planner.py
Three unrelated stories are DATA here and nowhere else: A and B typed, C a made-up chapter that goes through series intake and the shot seed.
Controls must plan completely. Each fault is planted in a finished plan, the plan is sealed again so its hash is honest, and the rule named
must be the one that objects. No picture, no movement, no model, no network. Exit 0 only when every line is ok.
RECORDED FIXTURES: the language-model replies used here were written by hand for this test. They show that a reply is checked, stored and
replayed. They are not proof that any model, or this studio, understood a story by itself."""
import copy, json, re, runpy, subprocess, sys, tempfile, types
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.dont_write_bytecode = True
sys.path[:0] = [str(R), str(R / 'plan'), str(R / 'gates'), str(R / 'grey3d')]
import numpy as np
import planner, schema as X, story
import coverage, planfile, timeline, world_actors, camera_gate
from series import intake, shotseed

A = 'Two young cultivators cross a stone bridge at dusk. A sudden gust sends leaves flying and their robes whipping in the wind. One slips on a wet stone. His companion notices, stops running and plants his feet. The companion lunges forward, catches his wrist and braces himself. The falling cultivator grabs back with his free hand as the two absorb the force. He pulls his friend back onto the bridge. They regain their balance and exchange a relieved look as the wind settles.'
B = 'In a crowded workshop at noon, an old clockmaker polishes a brass clock. Her apprentice carries a heavy crate through the door, and a customer waits by the window. The apprentice stumbles and drops the crate. The clockmaker puts down the clock and turns. The customer flinches. The clockmaker walks to the apprentice and lifts the crate. "Slow down," the clockmaker tells the apprentice. The apprentice nods and smiles.'
T = Path(tempfile.mkdtemp(prefix='f5-')); LINES = []; SEEN = set()
def report(id, name, ok, detail=''):
    LINES.append(bool(ok)); SEEN.add(id); print(f"{'ok  ' if ok else 'FAIL'} {id:8}{name}  |  {str(detail)[:260]}", flush=True)
def attempt(id, name, f):
    """a test that crashes is a failed test, not a missing one"""
    try: ok, detail = f()
    except Exception as x: ok, detail = False, f'crashed: {type(x).__name__}: {x}'
    report(id, name, ok, detail)


# ------------------------------------------------------------------ C: a made-up chapter, laid out as the original project stores one
def person(who, box, now): return dict(who=who, how_identified='made up', confidence='certain', box=box, action_now=now, pose=now)
PANELS = [('page001_panel_001', 'credits', None, []), ('page002_panel_001', 'art', [person('PELL (Pell Arden)', [10, 5, 80, 95], 'Runs along the street')], []),
          ('page002_panel_002', 'art', [person('PELL (Pell Arden)', [10, 5, 50, 95], 'Stops'), person('ODA (Oda Wren)', [55, 5, 95, 95], 'Lifts a bucket')], [('prop', 'Bucket')]),
          ('page003_panel_001', 'art', [person('ODA (Oda Wren)', [10, 5, 80, 95], 'Turns')], []),
          ('page003_panel_002', 'art', [], [('fire', 'Red sparks')])]
def chapter():
    D = T / 'the-salt-canal_1'
    for d in ('crops', 'pages', 'records'): (D / d).mkdir(parents=True)
    desc, script, segs = [], [], []
    for n, (i, role, people, elements) in enumerate(PANELS):
        desc.append(dict(panel_id=i, file=f'{i}.png', width=60, height=90, bbox=[0, 0, 60, 90], ocr_text='', visual_description='made up', lines=[], source='made up', role=role, is_credits=role == 'credits'))
        if people is None: continue
        r = dict(panel=i[4:7] + '_' + i[14:17], summary='made up', setting='a stone street at dawn', characters=people, elements=[dict(kind=k, name=e) for k, e in elements], text=[], what_must_move=[], forces_and_direction='', change_since_previous_panel='', unsure_about=[], size_px=[60, 90])
        (D / 'records' / (r['panel'] + '.json')).write_text(json.dumps(r)); script.append(dict(scene_id=n, panel_ids=[i], text='made up', silent=False)); segs.append(dict(seg_index=len(segs), panel_id=i, start=4. * n, end=4. * n + 4, beats=[dict(index=0)]))
    project = dict(id='the-salt-canal_1', url='https://example.test/comics/the-salt-canal-1a2b3c4d/chapter/1', series='The Salt Canal', chapter='1', duration=16., n_segments=4)
    for f, o in (('descriptions', desc), ('script', script), ('segments', segs), ('source_review', dict(version=1, transfers={})), ('project', project)): (D / f'{f}.json').write_text(json.dumps(o))
    M = intake.manifest(D, records=D / 'records'); return M, shotseed.seed(M, dict(pell=dict(level=1, name='Pell Arden', match=['pell']), oda=dict(level=2, name='Oda Wren', match=['oda'])))


# ------------------------------------------------------------------ helpers
def fired(P): return {(f['rule'], f['verdict']) for f in X.check(P) if f['verdict'] in ('FAIL', 'NEEDS REVIEW')}
def show(F): return ' '.join(sorted(f'{r}:{v}' for r, v in F)) or 'nothing'
def fault(id, name, rule, plan, plant, verdict='FAIL', seal=True):
    def f():
        P = copy.deepcopy(plan); before = fired(P); plant(P)
        if seal: X.seal(P)
        got = fired(P) - before; return (rule, verdict) in got, f'{rule} must object; new findings: {show(got)}'
    attempt(id, name, f)
def told(P, verb, n=0): return [a for a in P['actions'] if a['role'] == 'told' and a['verb'] == verb][n]
def act(P, i): return next(a for a in P['actions'] if a['id'] == i)
def when(P, a): return P['timing']['actions'][a['id']]
def read(text): return story.OfflineReader().read(story.text_source(text))
def plan(text, seconds=None): return planner.make(story.text_source(text), seconds=seconds)
def event(r, verb, n=0): return [e for e in r['events'] if e['verb'] == verb][n]

PA, PB = plan(A, 10), plan(B); MC, SC = chapter(); PC = planner.make(story.chapter_source(MC, SC))


# ------------------------------------------------------------------ controls
def control(id, name, P, seconds, units, allowed=()):
    def f():
        F = [x for x in X.check(P) if x['verdict'] in ('FAIL', 'NEEDS REVIEW') and x['rule'] not in allowed]; n = {a['unit'] for a in P['actions'] if a['role'] == 'told'} | {x['unit'] for x in P['excluded']}
        ok = not F and P['status'] == 'COMPLETE' and len(n) == units and (seconds is None or P['seconds'] == seconds)
        return ok, f"{P['status']}, {P['seconds']:.2f} s, {len(n)} of {units} units, {len(P['actions'])} actions, {len(P['shots'])} shots; " + '; '.join(f"{x['rule']} {x['entity']} {x['observed']}" for x in F)[:300]
    attempt(id, name, f)
control('F5-A01', 'story A, 10 seconds: a complete plan, every rule passes', PA, 10, 8)
control('F5-B01', 'story B, natural length: a complete plan, every rule passes', PB, None, 8)
control('F5-C01', 'chapter C, through intake and seed: a complete plan; only the gaps the seed found stay open for a person', PC, None, 5, allowed=('PLN-02',))

def last_look():
    s = PA['shots'][-1]; E = {(e['from'], e['to']): e for e in s['eyelines']}; (a, b), = {tuple(sorted(k)) for k in E}
    st = PA['beats'][-1]['state']['people']; return len(E) == 2 and {e['eyes'] for e in E.values()} == {'open'} and E[a, b]['screen'] != E[b, a]['screen'] and all(st[i]['eyes'] == 'open' and st[i]['balance'] == 'steady' for i in (a, b)), s['eyelines']
attempt('F5-A02', 'A ends on a shared look, eyes open, both ways', last_look)
def told_a():
    want = ['walk', 'run', 'gust', 'slip', 'notice', 'stop', 'brace', 'lunge', 'grip', 'brace', 'reinforce', 'absorb', 'absorb', 'pull', 'recover', 'recover', 'look', 'look', 'calm']; got = [e['verb'] for e in PA['reader']['events']]
    g1, g2 = told(PA, 'grip'), told(PA, 'reinforce'); return sorted(want) == sorted(v for v in got if v not in ('fly', 'flap', 'sway')) and g1['actor'] == g2['target'] and g1['target_part'] == 'wrist' and told(PA, 'pull')['actor'] == g1['actor'], got
attempt('F5-A03', 'A: the events, compared with a list written by hand', told_a)
attempt('F5-C02', 'C: nothing but the gaps of the seed is unresolved, and the bucket drawn is the bucket lifted', lambda: (len(PC['unresolved']) == len(SC['gaps']) and {x['kind'] for x in PC['unresolved']} == {'unknown'} and [p['id'] for p in PC['props']] == ['bucket'] and ('PLN-02', 'FAIL') not in fired(PC), [(x['why'], x['words'][:60]) for x in PC['unresolved']]))
attempt('F5-B02', 'B: the background person is in every beat, with a state and a reason', lambda: (next(c for c in PB['characters'] if c['id'] == 'customer') is not None and all('customer' in b['state']['people'] for b in PB['beats']) and PB['presence']['customer'][0]['f'] == [0, PB['timing']['frames']], PB['presence']['customer']))


# ------------------------------------------------------------------ faults, one or more for each rule
def setk(o, **k): o.update(k)
def rm(L, x): L.remove(x)
fault('F5-F01', 'a blank field', 'PLN-01', PA, lambda P: setk(P['shots'][0], feel='TBD'))
fault('F5-F02', 'a field the schema does not know', 'PLN-01', PA, lambda P: setk(P['actions'][0], at_seconds=2.5))
def uncover(P):
    for s in P['shots']: s['units'] = [u for u in s['units'] if u != '000_003']
fault('F5-F03', 'a sentence no shot names', 'PLN-02', PA, uncover)
def unclaim(P): a = told(P, 'stop'); t = P['source']['units'][3]['text']; i = t.index('feet'); a['prov'].update(span=[i, i + 4], quote='feet')
fault('F5-F04', 'an action word nothing claims', 'PLN-02', PA, unclaim)
fault('F5-F05', 'a sentence left out though it is told', 'PLN-02', PA, lambda P: P['excluded'].append(dict(unit='000_002', reason='not needed')))
fault('F5-F06', 'a quote that is not in the source', 'PLN-03', PA, lambda P: told(P, 'slip')['prov'].update(quote='slides'))
fault('F5-F07', 'a person of our own invention', 'PLN-03', PB, lambda P: P['characters'][0].update(prov=planner.designed('a nicer face for the story')))
fault('F5-F08', 'a fact with no source', 'PLN-03', PB, lambda P: P['world']['facts'].append(dict(id='fact_x', what='weather', value='snow', prov=dict(kind='source', unit='000_001', span=[0, 4], quote='snow'))))
fault('F5-F09', 'a verb the library does not have', 'PLN-04', PA, lambda P: setk(told(P, 'pull'), verb='teleport'))
fault('F5-F10', 'a target that does not exist', 'PLN-05', PB, lambda P: setk(told(P, 'lift'), target='anvil'))
fault('F5-F11', 'a missing actor: no state in one beat', 'PLN-06', PB, lambda P: P['beats'][3]['state']['people'].pop('customer'))
def forget(P): s = next(s for s in P['shots'] if s['off_camera']); s['off_camera'].pop()
fault('F5-F12', 'someone present that a shot does not account for', 'PLN-06', PB, forget)
fault('F5-F13', 'a state that contradicts the actions', 'PLN-07', PB, lambda P: setk(P['beats'][-1]['state']['things']['crate'], held_by='customer'))
fault('F5-F14', 'an opening that cannot exist: steady on nothing', 'PLN-07', PA, lambda P: setk(P['opening']['people'][P['characters'][0]['id']], support=None))
fault('F5-F15', 'pulls without ever having gripped', 'PLN-08', PA, lambda P: setk(told(P, 'grip'), verb='touch'))
def early(P): g, p = when(P, told(P, 'grip')), when(P, told(P, 'pull')); p['effect'] = g['effect'] - 1
fault('F5-F16', 'pulls before the grip has closed', 'PLN-08', PA, early)
def shift(P, a, d): t = when(P, a); t['f'] = [x + d for x in t['f']]; t['effect'] += d
fault('F5-F17', 'an action before the one it follows', 'PLN-09', PA, lambda P: shift(P, told(P, 'pull'), -40))
def overlap(P):
    a, b = told(P, 'lunge'), told(P, 'stop'); when(P, b)['f'][1] = when(P, a)['f'][0] + 8
fault('F5-F18', 'one pair of legs doing two things', 'PLN-09', PA, overlap)
fault('F5-F19', 'a pull in two frames', 'PLN-10', PA, lambda P: when(P, told(P, 'pull')).update(f=[when(P, told(P, 'pull'))['effect'] - 1, when(P, told(P, 'pull'))['effect'] + 1]))
def too_little():
    try: plan(A, 3)
    except planner.PlanError as x: return x.finding['rule'] == 'PLN-10' and 3 < x.seconds_needed < 10, x
    return False, 'a plan was made'
attempt('F5-F20', 'too little time: refused, and the least time is said', too_little)
fault('F5-F21', 'an answer owed and not there', 'PLN-11', PA, lambda P: P['reactions'].pop())
def wrong_answer(P): r = next(r for r in P['reactions'] if r['by']); r['by'] = next(a['id'] for a in P['actions'] if a['actor'] != r['actor'])
fault('F5-F22', 'an answer by someone else', 'PLN-11', PA, wrong_answer)
fault('F5-F23', 'a grip with no contact claimed', 'PLN-12', PA, lambda P: rm(P['contacts'], next(c for c in P['contacts'] if c['mode'] == 'grip' and c['action'] == told(P, 'grip')['id'])))
fault('F5-F24', 'a hanging person nobody bears', 'PLN-12', PA, lambda P: [setk(c, load=None) for c in P['contacts']])
fault('F5-F25', 'a gap between two shots', 'PLN-13', PA, lambda P: P['shots'][2].update(f=[P['shots'][2]['f'][0] + 2, P['shots'][2]['f'][1]]))
def hide(P): s = next(s for s in P['shots'] if told(P, 'pull')['id'] in s['actions']); s['size'] = 'close-up'
fault('F5-F26', 'a pull told in a close-up that cannot show it', 'PLN-13', PA, hide)
def same_again(P): a, b = P['shots'][3], P['shots'][4]; b.update(focus=a['focus'], part=a['part'], size=a['size'])
fault('F5-F27', 'a jump cut', 'PLN-14', PA, same_again)
fault('F5-F28', 'an eyeline to the wrong side', 'PLN-14', PA, lambda P: [e.update(screen='left') for e in P['shots'][-1]['eyelines']])
fault('F5-F29', 'the camera crosses the line', 'PLN-14', PB, lambda P: setk(P['shots'][2], axis=dict(P['shots'][2]['axis'], direction=[-1, 0, 0])))
fault('F5-F30', 'a third shot of the same kind', 'PLN-14', PB, lambda P: [setk(s, size='full', angle='eye', move='static') for s in P['shots'][3:6]])
fault('F5-F31', 'an action with no sound and no reason', 'PLN-15', PB, lambda P: P['sounds'].pop(3))
fault('F5-F32', 'stands idle for no reason', 'PLN-16', PB, lambda P: P['holds'].clear())
attempt('F5-F33', 'a hold over 8 s goes to a person', lambda: ((lambda F: (('PLN-16', 'NEEDS REVIEW') in F, show(F)))(fired(plan('An old woman sits on a bench in a park. A boy waits by the gate.', 20)))))
fault('F5-F34', 'the last look with eyes shut', 'PLN-17', PA, lambda P: setk(P['shots'][-1]['eyelines'][0], eyes='closed'))
fault('F5-F35', 'a shared look that is not returned', 'PLN-17', PA, lambda P: setk([a for a in P['actions'] if a['mutual'] and a['verb'] == 'look'][1], target=None))
fault('F5-F36', 'changed after it was sealed', 'PLN-18', PA, lambda P: setk(P['shots'][0], feel='something else'), seal=False)
fault('F5-F37', 'made with another library', 'PLN-18', PA, lambda P: setk(P['library'], actions='0' * 64))
fault('F5-F38', 'frames in which nobody says where someone is', 'PLN-19', PB, lambda P: P['presence']['customer'][0].update(f=[0, 50]))
fault('F5-F39', 'someone present called absent', 'PLN-19', PB, lambda P: P['presence']['customer'][0].update(state='absent'))

# meaning: the plan is made honestly and fills every field, but from a reading that lost or changed something
def forged(change):
    r = read(A); change(r); return planner.make(story.text_source(A), seconds=10, reading=r)
def drop(r, e):
    r['events'].remove(e)
    for x in r['events']:
        if x['join']['to'] == e['id']: x['join'] = dict(type='next', to=None)
def meaning(id, name, change):
    def f(): P = forged(change); F = fired(P); return ('PLN-20', 'FAIL') in F and not any(r == 'PLN-01' for r, _ in F), f"every field filled ({len(P['shots'])} shots); findings: {show(F)}"
    attempt(id, name, f)
meaning('F5-F40', 'complete in form, one event dropped', lambda r: drop(r, event(r, 'brace')))
def swap(r): e = event(r, 'pull'); e['verb'] = e['read_as'] = 'push'
meaning('F5-F41', 'complete in form, a pull became a push', swap)
meaning('F5-F42', 'the free hand never grabs back', lambda r: drop(r, event(r, 'reinforce')))
def held_hand(P): a = told(P, 'reinforce'); a['hand'] = 'Rhand' if a['hand'] == 'Lhand' else 'Lhand'
fault('F5-M01', 'grabs back with the hand that is held', 'PLN-20', PA, held_hand)
def other_actor(P): e = P['reader']['events'][2]; a = next(a for a in P['actions'] if a['event'] == e['id']); a['actor'] = e['actor'] = next(c['id'] for c in P['characters'] if c['id'] != a['actor'])
fault('F5-M02', 'the wrong one slips, and the stored reading agrees', 'PLN-20', PA, other_actor)
def circle():
    r = read(B); acts = planner.Builder(r, planner.opening(r, *planner.cast(r))).build(); acts[1]['relations'] = [dict(type='before', to=acts[0]['id'])]; acts[0]['relations'] = [dict(type='before', to=acts[1]['id'])]
    try: planner.solve(acts, 1.)
    except planner.PlanError as x: return x.finding['rule'] == 'PLN-09', x
    return False, 'solved'
attempt('F5-M03', 'an order that goes round in a circle is refused', circle)
attempt('F5-M04', 'a rule with nothing to judge says NOT APPLICABLE, with a typed reason', lambda: (lambda F: (len(F) > 0 and all(f['reason']['type'] and f['reason']['why'] for f in F), [(f['rule'], f['reason']['type']) for f in F]))([f for f in X.check(plan('Two boys run across the rooftop.')) if f['verdict'] == 'NOT APPLICABLE']))


# ------------------------------------------------------------------ what cannot be read is said, in the exact words, and blocks
for n, (text, words) in enumerate([('A boy walks into a garden. The boy photosynthesizes.', 'photosynthesizes'), ('A girl walks to the gate. The gate was opened by her.', 'opened'), ('A girl stands in a field. If the bell rings, she runs.', 'If the bell rings'),
                                   ('A man walks along a road. The dog barks at the man.', 'barks'), ('A man sits in a kitchen. The man does not speak.', 'does not speak')]):
    def f(text=text, words=words):
        P = plan(text); un = [x for x in P['unresolved'] if x['kind'] == 'unread']; return P['status'] == 'BLOCKED' and any(words in x['words'] for x in un) and X.verdict(X.check(P)) != 'PASS', [(x['words'], x['why']) for x in un]
    attempt(f'F5-U{n + 1:02d}', f'unread: "{words}"', f)


def heads(text): return [e['id'] for e in read(text)['entities'] if e['kind'] == 'character']
attempt('F5-U06', 'nobody is met twice when a side clause comes first', lambda: (heads('As the wind blows, a boy and a girl run through a field.') == ['boy', 'girl'], heads('As the wind blows, a boy and a girl run through a field.')))
def not_hers(): r = read('A girl holds a cup. The cup falls and hits the floor.'); return not any(e['actor'] == 'girl' and e['verb'] == 'hit' for e in r['events']) and any('hits' in x['words'] for x in r['unresolved']), [(e['actor'], e['verb']) for e in r['events']]
attempt('F5-U07', 'what a thing does next is not given to a person', not_hers)
attempt('F5-U09', "'her' is never a crowd", lambda: (lambda r: (event(r, 'lift')['target'] == 'dancer', event(r, 'lift')['target']))(read('A dancer falls. The crowd gasps. Her partner runs to her and lifts her.')))
attempt('F5-B03', 'someone with full hands puts something down before being handed a thing', lambda: (lambda F: (not [f for f in F if f[1] == 'FAIL'], show(F)))(fired(plan('A cook lifts a crate in a kitchen. A waiter gives the cook a towel.'))))
def two_objects(): r = read('A boy sits on a bench. A woman brings him a cup.'); return not any(e['verb'] == 'carry' for e in r['events']) and any('brings him a cup' in x['words'] for x in r['unresolved']), r['unresolved']
attempt('F5-U10', 'of two objects neither is guessed to be the one acted on', two_objects)
def unlisted(): r = read('A man holds a zorb in a garden.'); return any('zorb' in x['words'] and x['kind'] == 'ambiguous' for x in r['unresolved']), r['unresolved']
attempt('F5-U08', 'a noun outside the word list is said to be a guess', unlisted)


# every word has a place: faults planted in a finished plan, then in the source
GIVE = plan('An old man and a girl stand in a garden. The man slowly hands the girl his umbrella. The girl smiles.')
control('F5-W01', 'a gift, its receiver, its owner and its manner are all held', GIVE, None, 3)
def row(P, word, how=None): return next(r for r in P['reader']['account'] if next(u for u in P['source']['units'] if u['id'] == r['unit'])['text'][slice(*r['span'])] == word and how in (None, r['how']))
fault('F5-F43', 'a word dropped from the account', 'PLN-21', GIVE, lambda P: rm(P['reader']['account'], row(P, 'umbrella')))
fault('F5-F44', 'a possessor passed off as a plain word', 'PLN-21', GIVE, lambda P: row(P, 'his').update(how='plain'))
def no_receiver(P): told(P, 'give').update(recipient=None); next(e for e in P['reader']['events'] if e['verb'] == 'give').update(recipient=None)
fault('F5-F45', 'a dropped recipient', 'PLN-21', GIVE, no_receiver)
fault('F5-F46', 'a dropped possessor', 'PLN-21', GIVE, lambda P: next(c for c in P['reader']['cast'] if c['id'] == 'umbrella').update(owner=[]))
def no_manner(P): told(P, 'give').update(manner=[]); next(e for e in P['reader']['events'] if e['verb'] == 'give').update(manner=[])
fault('F5-F47', 'a dropped adverb', 'PLN-21', GIVE, no_manner)
SAYS = plan('A boy sits on a bench. The boy says, "Hello."')
def hush(P): P['unresolved'] = [x for x in P['unresolved'] if 'spoken to' not in x['why']]
fault('F5-F48', 'a line said to nobody, and nobody told', 'PLN-21', SAYS, hush)
def holds(id, name, text, verb, **want): attempt(id, name, lambda: (lambda e: (all(e[k] == v or isinstance(e[k], list) and v in e[k] for k, v in want.items()), {k: e[k] for k in want}))(event(read(text), verb)))
def left(id, name, text, words): attempt(id, name, lambda: (lambda U: (any(words in x['words'] for x in U if x['kind'] == 'unread'), [x['words'] for x in U]))(read(text)['unresolved']))
holds('F5-W02', 'two objects, both pronoun led: who receives and what', 'An old man and a girl stand in a garden. The man sees her sleeve and hands her his umbrella.', 'give', target='umbrella', recipient='girl')
holds('F5-W03', 'an adverb is kept in its own word', 'A boy quietly opens a door.', 'open', manner='quietly')
left('F5-W04', 'an adverb the reading has no place for', 'A boy still opens a door.', 'still')
left('F5-W05', 'a gift with no receiver', 'A boy gives a cup.', 'gives a cup')
left('F5-W06', 'a possessor by name', "A boy opens the king's door.", "king's")
left('F5-W07', 'a preposition with no place', 'A boy opens a door despite a guard.', 'despite')
left('F5-W08', 'an expression whose small word changes the verb', 'A boy turns off a lamp.', 'turns off a lamp')
left('F5-W10', 'two people as one target', 'A boy and a girl stand in a garden. A man walks to them.', 'them')
left('F5-W11', 'a second aim after "and"', 'A boy and a girl stand in a garden. The girl looks at the boy and then at a door.', 'at a door')
left('F5-W12', 'two verbs side by side', 'A boy turns left.', 'left')
left('F5-W13', 'the other students, when one is known', 'A student sits in a room. The other students laugh.', 'other students')
attempt('F5-W14', 'a pronoun beside words that were not read is never sure', lambda: (lambda U: (any(x['kind'] == 'ambiguous' and x['words'] == 'she' for x in U), U))(read('A thief grabs a key. The old woman frowns. She throws the key into a river.')['unresolved']))
left('F5-W09', 'a word with letters outside English', 'A boy opens a door na\u00efvely.', 'na\u00efvely')


# ------------------------------------------------------------------ who 'the older one' is: words that pick one of several must be held by the choice they made
def who(text):
    """[(actor, verb, target)] of what is told after the first sentence, the sentences that carry a question, and the verdict"""
    r = read(text); first = r['events'][0]['unit']; P = plan(text); return [(e['actor'], e['verb'], e['target']) for e in r['events'] if e['unit'] != first], {x['unit'] for x in r['unresolved']}, X.verdict(X.check(P)), P
def picks(id, name, text, want, settled=True):
    def f(): got, open_, v, P = who(text); return got == want and (not open_ and v == 'PASS' if settled else bool(open_) and v == 'NEEDS REVIEW'), f'{v}; {got}; {len(open_)} sentence(s) in question'
    attempt(id, name, f)
HELP = 'Two sisters walk through a forest. The older one stumbles over a root. The younger one grabs her sleeve and pulls her up. They laugh.'
picks('F5-I01', 'the older one stumbles, the younger one helps her: two people', HELP, [('sister_1', 'stumble', 'root'), ('sister_2', 'grip', 'sister_1'), ('sister_2', 'pull', 'sister_1'), ('sister_1', 'laugh', None), ('sister_2', 'laugh', None)])
picks('F5-I02', 'the first one, the second one', 'Two men sit in a hall. The first one stands. The second one leaves.', [('man_1', 'rise', None), ('man_2', 'leave', None)])
picks('F5-I03', 'the tall one, the short one', 'Two girls run across a field. The tall one falls. The short one stops.', [('girl_1', 'fall', None), ('girl_2', 'stop', None)])
PAIRS = [('The older one', 'The younger one'), ('The older boy', 'The younger boy'), ('The younger', 'The older'), ('The first one', 'The second one'), ('The first', 'The second'), ('The bigger one', 'The smaller one'), ('The left boy', 'The right boy'), ('The one on the left', 'The one on the right'),
         ('The one in red', 'The one in blue'), ('The boy in the red coat', 'The boy in the green coat'), ('The boy with the white scarf', 'The boy with the black scarf'), ('One', 'The other'), ('One', 'The other one'), ('One boy', 'The other boy'), ('The tall one', 'The other one'), ('The strong one', 'The weak one')]
def pairs():
    bad = []
    for a, b in PAIRS:
        for text, want in ((f'Two boys run in a park. {a} falls. {b} stops.', [('boy_1', 'fall', None), ('boy_2', 'stop', None)]), (f"Two boys run in a park. {a} falls. {b} grabs his arm and pulls him up.", [('boy_1', 'fall', None), ('boy_2', 'grip', 'boy_1'), ('boy_2', 'pull', 'boy_1')])):
            got, open_, v, P = who(text)
            if got != want or open_ or v != 'PASS': bad.append((text, got, v))
    return not bad, bad[:2] or f'{len(PAIRS)} pairs of words, two stories each: two people every time, nothing in question'
attempt('F5-I04', 'age, order, size, side, clothing, colour, one and other', pairs)
ONE = [('The older one falls. The older one stands up.', 'same word'), ('The older one falls. The same one stands up.', 'the same one'), ('The older one falls. The elder one stands up.', 'another word for it'), ('The one in red falls. The boy in red stands up.', 'same clothes'), ('The older one falls and stands up.', 'one sentence')]
def one_person():
    bad = [(t, g) for t, w in ONE for g, o, v, P in [who('Two boys run in a park. ' + t)] if g != [('boy_1', 'fall', None), ('boy_1', 'rise', None)] or o or v != 'PASS']; return not bad, bad or f'{len(ONE)} controls: one person does both, and it passes'
attempt('F5-I05', 'one person who really does both', one_person)
OPEN = ['One falls. The younger one stops.', 'One falls. One stops.', 'One boy falls. Another boy stops.', 'The tall one falls. The younger one stops.', 'The one with the scarf falls. The one with the hat stops.', 'The third one falls.', 'A boy falls.', 'The boy falls.', 'This one falls.', 'One falls. The other one laughs. The other one stops.']
def in_question():
    bad = [(t, g, v) for t in OPEN for g, o, v, P in [who('Two boys run in a park. ' + t)] if not o or v != 'NEEDS REVIEW']; return not bad, bad or f'{len(OPEN)} texts whose words do not settle who is meant: each says so and none passes'
attempt('F5-I06', 'words that do not settle who is meant', in_question)
def three(): g, o, v, P = who('Three men run in a park. The first one falls. The second one stops. The third one laughs.'); h = who('Three men run in a park. The first one falls. The other one stops.'); return g == [('man_1', 'fall', None), ('man_2', 'stop', None), ('man_3', 'laugh', None)] and not o and bool(h[1]), (g, 'the other of three: ' + h[2])
attempt('F5-I07', 'three people: counted off they are three; "the other one" of three is a question', three)
def outside(): g = [who(t)[1] for t in ('An old man walks in a park. Two boys run. The old one falls.', 'Two boys run in a park. Two girls walk. The tall one falls.', 'A man and a woman run in a park. The older one falls.')]; return all(g), g
attempt('F5-I08', 'someone outside the group, or people who are not of a kind, may be meant', outside)
picks('F5-I09', 'things too: the red box and the blue box', 'A man opens a red box in a kitchen. He opens a blue box. He closes the red box.', [('man', 'open', 'box_2'), ('man', 'close', 'box')])
picks('F5-I10', 'nobody is their own brother', 'Two brothers walk in a forest. The older brother falls. His brother grabs his arm and pulls him up.', [('brother_1', 'fall', None), ('brother_2', 'grip', 'brother_1'), ('brother_2', 'pull', 'brother_1')])
PH = plan(HELP); SWAP = {'sister_1': 'sister_2', 'sister_2': 'sister_1'}
def swapped(P, unit, choice):
    for x in P['reader']['events'] + P['actions']:
        if x['unit'] == unit: x.update(actor=SWAP.get(x['actor'], x['actor']), target=SWAP.get(x['target'], x['target']))
    for c in P['reader']['choices']:
        if choice and c['unit'] == unit: c['chosen'] = SWAP[c['chosen']]
    for r in P['reader']['account']:
        if r['unit'] == unit: r['entity'] = SWAP.get(r['entity'], r['entity'])
def not_offline(P): P['reader'].update(worker='another-reader', recorded_as='fixture')          # so that reading the source again does not give it away
fault('F5-F49', 'two of a group swapped in what is told', 'PLN-22', PH, lambda P: (not_offline(P), swapped(P, '000_003', False)))
fault('F5-F50', 'swapped in what is told and in the choice as well', 'PLN-22', PH, lambda P: (not_offline(P), swapped(P, '000_003', True)))
fault('F5-F51', 'a choice taken out', 'PLN-22', PH, lambda P: P['reader']['choices'].pop())
fault('F5-F52', 'a doubtful choice with its question taken away', 'PLN-22', plan('Two boys run in a park. One falls. The younger one stops.'), lambda P: (not_offline(P), P['unresolved'].clear()))
def wrong_way(P): not_offline(P); swapped(P, '000_003', True); P['reader']['choices'].clear()
fault('F5-F53', 'the one who fell does the helping', 'PLN-23', PH, wrong_way, 'NEEDS REVIEW')
def falls_and_grabs(): F = fired(plan('Two sisters walk in a park. The older one falls and grabs the younger one.')); G = fired(plan('Two sisters walk in a park. The older one falls and stands up. The younger one falls. The older one grabs her arm.')); return ('PLN-23', 'NEEDS REVIEW') in F and not any(r == 'PLN-23' for r, v in G), f'falls and grabs: {show(F)}; back on her feet and helps: {show(G)}'
attempt('F5-I11', 'falls and grabs someone steady: a person looks; back on her feet and helps: fine', falls_and_grabs)


# ------------------------------------------------------------------ the language-model seat: fixtures written by hand, no model behind them
SA = story.text_source(A); REPLY = {k: v for k, v in read(A).items() if k in story.SECTIONS}; KEPT = []
def stored(change=lambda r: None): r = copy.deepcopy(REPLY); change(r); return story.envelope(SA, 'fixture-worker', r, 'fixture')
def refused(env, source=SA):
    try: story.ReplayReader(env).read(source)
    except story.ReaderError as x: return True, x
    return False, 'accepted'
def replay():
    P = planner.make(SA, reader=story.ReplayReader(stored()), seconds=10); Q = planner.make(SA, reader=story.ReplayReader(json.loads(json.dumps(stored()))), seconds=10); F = fired(P); return X.canon(P) == X.canon(Q) and F == {('PLN-18', 'NEEDS REVIEW')}, f'same bytes twice; {show(F)}: a person has to review it'
attempt('F5-L01', 'a recorded fixture replays to the same plan, and never passes unreviewed', replay)
def seat(): r = story.ModelReader('fixture-worker', lambda q: copy.deepcopy(REPLY), KEPT.append).read(SA); return r['recorded_as'] == 'live' and KEPT[0]['reply_sha256'] == X.sha(REPLY), 'the reply is stored with its hash'
attempt('F5-L02', 'the adapter stores what it was told', seat)
attempt('F5-L03', 'a stored reply that was changed', lambda: refused((lambda e: (e['reply']['events'].pop(), e)[1])(stored())))
attempt('F5-L04', 'a stored reply about another story', lambda: refused(stored(), story.text_source(B)))
attempt('F5-L05', 'a reply with a verb outside the library', lambda: refused(stored(lambda r: r['events'][0].update(verb='levitate'))))
attempt('F5-L06', 'a reply that quotes words the source does not have', lambda: refused(stored(lambda r: r['events'][0]['prov'].update(quote='marches'))))


# ------------------------------------------------------------------ same in, same out; a change stays local; no story in the engine
def fresh():
    code = f"import sys; sys.path.insert(0, {str(R / 'plan')!r}); import planner, story, schema; print(schema.sha(planner.make(story.text_source(sys.argv[1]))))"
    out = [subprocess.run([sys.executable, '-c', code, B], capture_output=True, text=True, env=dict(PYTHONHASHSEED=s, PATH='')).stdout.strip() for s in ('1', '2')]; return out == [X.sha(PB)] * 2, out
attempt('F5-D01', 'the same bytes, in other processes with other hash seeds', fresh)
def reword():
    Q = plan(B.replace('The customer flinches.', 'The customer laughs.')); key = lambda P: {(a['event'], a['actor'], a['verb'], a['target']) for a in P['actions'] if a['role'] == 'told'}; d = {(x[1], x[2]) for x in key(PB) ^ key(Q)}
    same = [b['id'] for b, c in zip(PB['beats'], Q['beats']) if b['summary'] == c['summary']]; early = all(PB['timing']['actions'][a['id']]['f'][0] == Q['timing']['actions'][a['id']]['f'][0] for a in PB['actions'] if a['beat'] in ('b01', 'b02', 'b03', 'b04'))
    return d == {('customer', 'flinch'), ('customer', 'laugh')} and len(same) == 7 and early and PB['characters'] == Q['characters'], f'changed: {sorted(d)}; {len(same)} of 8 beats unchanged; every start before it unchanged'
attempt('F5-D02', 'another word in B changes that event and nothing told before it', reword)
def scan():
    names = {'cultivator', 'clockmaker', 'apprentice', 'crate', 'workshop', 'pell', 'arden', 'oda', 'wren'}; hits = []
    for f in ('planner.py', 'schema.py', 'story.py'):
        W = set(re.findall(r'[a-z]+', (R / 'plan' / f).read_text().lower())); hits += [(f, w) for w in names | {'bridge', 'robe', 'robes', 'leaves', 'wrist_', 'clock_', 'customer', 'gust_'} if w in W and w != 'leaves']
    words = (R / 'plan' / 'lexicon.json').read_text().lower() + (R / 'plan' / 'actions.json').read_text().lower() + (R / 'plan' / 'camera.json').read_text().lower(); hits += [('data', w) for w in ('cultivator', 'clockmaker', 'pell', 'arden', 'oda wren') if re.search(rf'\b{w}\b', words)]
    return not hits, hits or 'no story word, name or place in the engine; the two rare trades are in no word list'
attempt('F5-D03', 'no story in the engine', scan)


# ------------------------------------------------------------------ the gates that came before
class Stand:
    """stands in for the baked camera so camera_gate.run can be called: every body and lens at one place. Only rules that read the PLAN are looked at"""
    fps = 24
    def h(self, i): return 1.7
    def shot(self, s):
        n = round((s['t'][1] - s['t'][0]) * 24); a = np.array; body = {k: a((0., 1., 0.)) for k in ('head', 'chest', 'Rhand', 'Lhand')}
        return n, [(a((0., 1.5, -5.)), a((0., 1.5, 0.)), 40., 0.)] * n, [{i: body for i in s['on']} for _ in range(n)], [a((0., 0., 0.))] * n
def old_gates(P):
    p = T / f"plan_{P['plan_sha256'][:8]}.py"; p.write_text(planner.export(P)); M = planfile.load(p); ids = [u['id'] for u in P['source']['units']]
    C = coverage.coverage(ids, ids, M.ROWS, M.EXCLUDED, M.CARRIED); L = timeline.check_plan(M.SHOTS); K = [x for x in camera_gate.run(M.SHOTS, Stand(), M.ANCHORS['axis'])[0] if x[2] in ('plan', 'time', 'pacing', 'repeat')]
    N = P['timing']['frames']; J = {j: [0., .9, 0.] for j in world_actors.PTS}; J['nose'] = [0, 0, 1.]; FR = [dict(n=str(n), t=n / 24, J={w: J for w in M.STATES if world_actors.state_at(M.STATES[w], n / 24)}, eye=[0, 1.5, -5], look=[0, 1.5, 0], fov=40) for n in range(N)]
    W = [f for f in world_actors.w01(world_actors.Scene(dict(frames=FR, fps=24, h={}), M.SHOTS), M.STATES)]
    bad = [f for f in C + L + W if f['verdict'] == 'FAIL'] + [x for x in K if x[1] == 'FAIL']; return not bad, bad or f'{len(C)} coverage, {len(L)} timeline, {len(W)} state findings, none failing; no plan-level camera finding'
attempt('F5-E01', 'A exported: coverage, timeline, camera (plan part), world actors (states)', lambda: old_gates(PA))
attempt('F5-E02', 'B exported: the same gates', lambda: old_gates(PB))
attempt('F5-E03', 'C exported: the same gates', lambda: old_gates(PC))
def dropped():
    p = T / 'broken.py'; p.write_text(planner.export(PA)); M = planfile.load(p); ids = [u['id'] for u in PA['source']['units']]; rows = [dict(r, panel=None if r['panel'] == ids[2] else r['panel']) for r in M.ROWS]; M.CARRIED.pop(ids[2], None)
    return any(f['verdict'] == 'FAIL' for f in coverage.coverage(ids, ids, rows, M.EXCLUDED, M.CARRIED)), 'the old coverage gate still objects when a sentence is taken out of the export'
attempt('F5-E04', 'the export does not hide a lost sentence from the old gate', dropped)
def chain(): D = planner.declarative(PA); return len(D['unresolved']) >= 8 and sum(s['duration_frames'] for s in D['screenplay']['shots']) == PA['timing']['frames'] and all(x['why'] for x in D['unresolved']) and D['scene']['contact_links'], [x['field'] for x in D['unresolved']]
attempt('F5-E05', 'the declarative export fills what it can and names the rest', chain)


# ------------------------------------------------------------------ two readings of one story, by other readers. Written by hand for this test: they are nobody's understanding of anything
import readings
sys.path[:0] = [str(R / 'studio')]; import signer as SG, keys
H = 'Two sisters sit in a kitchen. The older one hands the younger one a cup. The younger one guzzles the milk.'; SH = story.text_source(H)
def at(unit, words, nth=0):
    """where these words stand: the quote every item needs"""
    text = next(u['text'] for u in SH['units'] if u['id'] == unit); i = -1
    for _ in range(nth + 1): i = text.index(words, i + 1)
    return dict(kind='source', unit=unit, span=[i, i + len(words)], quote=words)
def by_hand(old, young, longer=False):
    """a whole reading of H. old, young: what this reader calls the two sisters; longer: this reader quotes more words for an action"""
    U1, U2, U3 = '000_001', '000_002', '000_003'
    def thing(id, kind, prov, **k): return dict(dict(id=id, name=id.replace('_', ' '), kind=kind, sub=None, traits=[], marks=[], owner=[], pronoun=None, level=None, count=1, wet=False, edge=None, present=True, posture=None, prov=prov), **k)
    def does(id, unit, actor, verb, prov, **k): return dict(dict(id=id, unit=unit, actor=actor, verb=verb, read_as=verb, target=None, recipient=None, target_part=None, own_hand=None, arrives=False, mutual=False, manner=[], words=None, expression=None, affects=[], already=False, enters=False, over_edge=False, back_onto=None, join=dict(type='next', to=None), prov=prov), **k)
    def word(unit, w, how, nth=0, event=None, entity=None, of=None): return dict(unit=unit, span=at(unit, w, nth)['span'], how=how, event=event, entity=entity, of=of)
    def choice(id, unit, words, w, who, uses, nth=0): q = at(unit, words, nth); return dict(id=id, unit=unit, span=q['span'], quote=words, words=[w], candidates=sorted([old, young]), chosen=who, by='held', sure=True, events=[dict(event=e, field=f) for e, f in uses])
    sisters = [thing(i, 'character', at(U1, 'Two sisters'), traits=[t], pronoun='she', posture='sitting') for i, t in sorted([(old, 'older'), (young, 'younger')])]; one, two = sisters[0]['id'], sisters[1]['id']
    return dict(entities=[*sisters, thing('kitchen', 'place', at(U1, 'a kitchen'), sub='indoors'), thing('cup', 'prop', at(U2, 'a cup'), sub='held'), thing('milk', 'prop', at(U3, 'the milk'), sub='held')],
                events=[does('x1', U1, one, 'wait', at(U1, 'sit'), read_as='sit', already=True), does('x2', U1, two, 'wait', at(U1, 'sit'), read_as='sit', already=True, join=dict(type='with', to='x1')),
                        does('x3', U2, old, 'give', at(U2, 'hands the younger one a cup' if longer else 'hands'), target='cup', recipient=young), does('x4', U3, young, 'drink', at(U3, 'guzzles the milk' if longer else 'guzzles'), target='milk')],
                facts=[], noted=[], unresolved=[], choices=[choice('c1', U2, 'The older one', 'older', old, [('x3', 'actor')]), choice('c2', U2, 'the younger one', 'younger', young, [('x3', 'recipient')]), choice('c3', U3, 'The younger one', 'younger', young, [('x4', 'actor')])],
                account=[word(U1, 'Two', 'count', entity=one), word(U1, 'sisters', 'actor', event='x1', entity=one), word(U1, 'sisters', 'actor', event='x2', entity=two), word(U1, 'sit', 'verb', event='x1'), word(U1, 'in', 'named', entity='kitchen'), word(U1, 'a', 'plain'), word(U1, 'kitchen', 'named', entity='kitchen'),
                         word(U2, 'The', 'plain'), word(U2, 'older', 'picked', entity=old, of='c1'), word(U2, 'one', 'actor', event='x3', entity=old), word(U2, 'hands', 'verb', event='x3'), word(U2, 'the', 'plain'), word(U2, 'younger', 'picked', entity=young, of='c2'), word(U2, 'one', 'recipient', 1, event='x3', entity=young), word(U2, 'a cup', 'target', event='x3', entity='cup'),
                         word(U3, 'The', 'plain'), word(U3, 'younger', 'picked', entity=young, of='c3'), word(U3, 'one', 'actor', event='x4', entity=young), word(U3, 'guzzles', 'verb', event='x4'), word(U3, 'the', 'plain'), word(U3, 'milk', 'target', event='x4', entity='milk')])
def two(change=None):
    """the two files: the second reader numbers the sisters the other way round and quotes more words. change(reply) plants a difference in the second"""
    a, b = by_hand('sister_1', 'sister_2'), by_hand('girl_b', 'girl_a', longer=True)
    if change: change(b)
    return [readings.wrap(SH, 'reader one', 'person', a, 'fixture'), readings.wrap(SH, 'reader two', 'model', b, 'fixture')]
def ev(r, i): return next(e for e in r['events'] if e['id'] == i)
def rec_of(P): return next(f for f in X.check(P) if f['rule'] == 'PLN-18')
def agreeing():
    C = readings.compare(SH, two()); D = readings.compare(SH, two()[::-1]); P = planner.make(SH, reading=C['reading']); F = fired(P); f = rec_of(P)
    return not C['disagreements'] and X.sha(C) == X.sha(D) and [(e['actor'], e['verb'], e['recipient']) for e in C['reading']['events'][2:]] == [('sister_1', 'give', 'sister_2'), ('sister_2', 'drink', None)] and F == {('PLN-18', 'NEEDS REVIEW'), ('PLN-03', 'NEEDS REVIEW')} and f['evidence']['kind'] == 'proxy', f"{show(F)}; evidence {f['evidence']['kind']}; the order of the files does not matter"
attempt('F5-T01', 'two readings agree, with other ids and other quotes: carried, NEEDS REVIEW, evidence proxy', agreeing)
def differs(id, name, change, field, words, gone=()):
    """a planted difference is reported with its field and exact words, is not carried, and blocks"""
    def f():
        C = readings.compare(SH, two(change)); hit = [r for r in C['disagreements'] if r['field'] == field and r['words'] == words]; un = [x for x in C['reading']['unresolved'] if x['kind'] == 'unread' and x['words'] == words]
        carried = {e['verb'] for e in C['reading']['events'] if e['unit'] != '000_001'}; P = planner.make(SH, reading=C['reading']); v = X.verdict(X.check(P))
        return bool(hit and un) and all(r['unit'] != '000_001' for r in C['disagreements']) and not carried & set(gone) and P['status'] == 'BLOCKED' and v != 'PASS', f"{[(r['field'], r['words'], r['said']) for r in C['disagreements']]}"[:170] + f"; {P['status']} {v}; carried: {sorted(carried)}"
    attempt(id, name, f)
differs('F5-T02', 'another actor', lambda r: ev(r, 'x4').update(actor='girl_b'), 'actor', 'guzzles', ['drink'])
differs('F5-T03', 'a dropped recipient', lambda r: ev(r, 'x3').update(recipient=None), 'recipient', 'hands', ['give'])
differs('F5-T04', 'another verb', lambda r: ev(r, 'x4').update(verb='take', read_as='take'), 'verb', 'guzzles', ['drink'])
differs('F5-T05', 'another target', lambda r: ev(r, 'x4').update(target='cup'), 'target', 'guzzles', ['drink'])
differs('F5-T06', 'a part of the body only one has', lambda r: ev(r, 'x3').update(own_hand='left'), 'part', 'hands', ['give'])
def invented(r): e = copy.deepcopy(ev(r, 'x4')); e.update(id='x5', verb='smile', read_as='smile', target=None, prov=at('000_003', 'milk')); r['events'].append(e)
differs('F5-T07', 'an event only one reader has', invented, 'event', 'milk', ['smile'])
differs('F5-T08', 'the events in another order', lambda r: r['events'].insert(2, r['events'].pop()), 'order', 'guzzles', ['drink'])
def other_choice(r): next(c for c in r['choices'] if c['id'] == 'c3').update(chosen='girl_b')
differs('F5-T09', 'who "the younger one" is', other_choice, 'identity', 'The younger one')
def one_more(r): e = copy.deepcopy(r['entities'][-1]); e.update(id='spoon', name='spoon', prov=at('000_003', 'guzzles')); r['entities'].append(e)
differs('F5-T10', 'a thing only one reader has', one_more, 'entity', 'guzzles')
def half_read(): C = readings.compare(SH, two(lambda r: r['unresolved'].append(dict(unit='000_003', words='guzzles', why='what kind of drinking', kind='unread')))); return not C['disagreements'] and [(x['words'], x['why']) for x in C['reading']['unresolved']] == [('guzzles', 'reader two: what kind of drinking')] and planner.make(SH, reading=C['reading'])['status'] == 'BLOCKED', C['reading']['unresolved']
attempt('F5-T11', 'a word only one reader could not read: it blocks though nothing else differs', half_read)
def denied():
    s = story.text_source('A boy sits in a kitchen. The boy does not stand.'); a = {k: v for k, v in story.OfflineReader().read(s).items() if k in story.SECTIONS}; b = copy.deepcopy(a); e = copy.deepcopy(b['events'][0]); u = s['units'][1]; i = u['text'].index('stand')
    e.update(id='e09', unit=u['id'], verb='rise', read_as='rise', already=False, prov=dict(kind='source', unit=u['id'], span=[i, i + 5], quote='stand')); b['events'].append(e); a['facts'].append(dict(id='f9', what='place', value='quiet', prov=dict(e['prov'])))          # a differs from the offline reader's own answer
    C = readings.compare(s, [readings.wrap(s, 'one', 'person', a, 'fixture'), readings.wrap(s, 'two', 'person', b, 'fixture')]); return ('negation', 'stand') in {(r['field'], r['words']) for r in C['disagreements']} and len(C['reading']['events']) == 1, C['disagreements']
attempt('F5-T12', 'one reader missed a "not"', denied)
def turned_round(r):
    s = {'girl_a': 'girl_b', 'girl_b': 'girl_a'}
    for e in r['events'][2:]: e.update(actor=s[e['actor']], recipient=s.get(e['recipient']))
    for c in r['choices']: c['chosen'] = s[c['chosen']]
def all_round(): C = readings.compare(SH, two(turned_round)); return {(r['field'], r['words']) for r in C['disagreements']} >= {('traits', 'Two sisters')}, [(r['field'], r['words'], r['said']) for r in C['disagreements']]
attempt('F5-T23', 'the older and the younger taken for each other all through one reading', all_round)
OTHER = dict(actor='girl_b', verb='take', read_as='take', target='cup', recipient='girl_b', target_part='wrist', own_hand='left', arrives=True, mutual=True, manner=['slow'], words='yes', expression='happy', affects=['cup'], already=True, enters=True, over_edge=True, back_onto='kitchen', join=dict(type='during', to='x3'))
OTHER_E = dict(kind='place', sub='worn', traits=['old'], marks=['old'], owner=['girl_b'], pronoun='he', count=2, wet=True, edge='open', present=False, posture='lying')
def every_field():
    """one field at a time is changed in the second reading: every one must be refused or reported"""
    silent = []
    for part, item, values in (('events', 'x4', OTHER), ('entities', 'milk', OTHER_E)):
        for k, v in values.items():
            try: C = readings.compare(SH, two(lambda r: next(x for x in r[part] if x['id'] == item).update({k: v})))
            except readings.ReadingsError: continue
            if not C['disagreements'] or not any(x['kind'] == 'unread' for x in C['reading']['unresolved']): silent.append((item, k))
    missing = (story.EVENT_KEYS - set(OTHER) - {'id', 'unit', 'prov'}) | (story.ENTITY_KEYS - set(OTHER_E) - {'id', 'name', 'prov', 'level'}); return not silent and not missing, silent or missing or f'{len(OTHER) + len(OTHER_E)} fields, each reported or refused; ids, names and level are not compared'
attempt('F5-T24', 'any single field changed in one reading is reported', every_field)
def refused(id, name, files, why):
    def f():
        try: readings.compare(SH, files())
        except readings.ReadingsError as x: return why in str(x), x
        return False, 'it was compared'
    attempt(id, name, f)
refused('F5-T13', 'a quote that does not stand in the story', lambda: two(lambda r: ev(r, 'x4')['prov'].update(quote='gulps')), 'its quote does not stand in the source')
refused('F5-T14', 'one reading under two names', lambda: [two()[0], dict(two()[0], worker='reader two')], 'a copy of')
refused('F5-T15', 'two readings by one reader', lambda: [two()[0], dict(two()[1], worker='Reader  ONE')], 'by one reader')
refused('F5-T16', "the offline reader's answer under another name", lambda: [two()[0], dict(readings.offline(SH), worker='reader two', kind='person')], 'under another name')
refused('F5-T17', 'another answer under the offline name', lambda: [two()[0], dict(two()[1], worker='offline-rules', kind='offline')], 'that reader gives something else')
refused('F5-T18', 'one reading only', lambda: two()[:1], 'two readings or more')
refused('F5-T19', 'a reply changed after its hash was taken', lambda: [two()[0], (lambda E: (E['reply']['events'].pop(), E)[1])(two()[1])], 'changed after it was recorded')
def with_offline(): C = readings.compare(SH, two() + [readings.offline(SH)]); return len(C['readers']) == 3 and any('offline-rules' in r['said'] and r['words'] == 'guzzles' for r in C['disagreements']), [(r['field'], r['words']) for r in C['disagreements']]
attempt('F5-T20', 'the offline reader as a third: what it could not read blocks, whoever else agrees', with_offline)
def signed_review():
    PIN = SG.TRUST; trust, people = keys.make(T / 'people', dict(examiner='reviewer', stranger=None, readerone='reviewer'))
    P = planner.make(SH, reading=readings.compare(SH, two())['reading']); good = readings.review(P, people['examiner'], 'compared word by word with the story'); made = lambda review, change=None: planner.make(SH, reading=readings.compare(SH, two(change), review)['reading'])
    try:
        pinned = X.verdict(X.check(made(good))); SG.TRUST = trust; Q = made(good); f = rec_of(Q); out = dict(good=X.verdict(X.check(Q)), kind=f['evidence']['kind'], by=f['evidence'].get('reviewer'), pinned=pinned,
            stranger=X.verdict(X.check(made(readings.review(P, people['stranger'], 'compared word by word with the story')))), reader=X.verdict(X.check(made(readings.review(P, people['readerone'], 'compared word by word with the story')))),
            edited=X.verdict(X.check(made(dict(good, reason='something else entirely')))), typed=X.verdict(X.check(made(dict(format='reading-review-1', decision='accept', reason='looks right to me', signed=dict(by='examiner'))))), other=X.verdict(X.check(made(good, lambda r: ev(r, 'x4').update(target='cup')))))
    finally: SG.TRUST = PIN
    return out == dict(good='PASS', kind='reviewed', by='examiner', pinned='NEEDS REVIEW', stranger='NEEDS REVIEW', reader='NEEDS REVIEW', edited='NEEDS REVIEW', typed='NEEDS REVIEW', other='NEEDS REVIEW'), out
attempt('F5-T21', 'a signed review (throwaway key): PASS for that reading only; not by a stranger, a reader, an edited or typed review, nor for another reading', signed_review)
def by_command():
    D = T / 'two'; D.mkdir(); s = D / 's.txt'; s.write_text(H); run = lambda *a: subprocess.run([sys.executable, str(R / 'plan' / 'planner.py'), *map(str, a)], capture_output=True, text=True).returncode; codes = [run('request', s, D / 'q.json')]
    for n, (name, kind, r) in enumerate((('reader one', 'person', by_hand('sister_1', 'sister_2')), ('reader two', 'model', by_hand('girl_b', 'girl_a', True)), ('reader three', 'person', two(lambda r: ev(r, 'x4').update(actor='girl_b'))[1]['reply']))): (D / f'r{n}.json').write_text(json.dumps(r)); codes.append(run('wrap', s, D / f'r{n}.json', name, kind, D / f'e{n}.json'))
    codes += [run('compare', s, D / 'e0.json', D / 'e1.json', 'natural', D / 'p.json'), run('compare', s, D / 'e0.json', D / 'e2.json', 'natural', D / 'x.json'), run('compare', s, D / 'e0.json', D / 'e0.json', 'natural', D / 'y.json')]; q = json.loads((D / 'q.json').read_text()); note = (D / 'x.json.reading.txt').read_text()
    return codes == [0, 0, 0, 0, 3, 3, 1] and q['request_sha256'] == story.request(SH)['request_sha256'] and set(q['reply_sections']) == set(story.SECTIONS) and set(q['fields']) >= story.EVENT_KEYS - {'id', 'unit'} and 'DISAGREEMENTS: 1' in note and not (D / 'y.json').exists(), codes
attempt('F5-T22', 'the commands: request, wrap, compare (agreeing 3, differing 3, a copy 1)', by_command)


# ------------------------------------------------------------------ the command a reviewer runs
def command(id, name, text, seconds, code, needle):
    def f():
        s, o = T / f'{id}.txt', T / f'{id}.json'; s.write_text(text); r = subprocess.run([sys.executable, str(R / 'plan' / 'planner.py'), 'text', str(s), seconds, str(o)], capture_output=True, text=True); note = Path(str(o) + '.reading.txt').read_text()
        return r.returncode == code and needle in note and o.exists() == (code != 1), f'exit {r.returncode}; {needle!r} in the reading file; plan written: {o.exists()}'
    attempt(id, name, f)
command('F5-R01', 'command line: a story read in full exits 0', A, '10', 0, 'UNRESOLVED: 0')
command('F5-R02', 'command line: a word not read exits 3 and names it', 'A boy walks into a garden. The boy photosynthesizes.', 'natural', 3, 'photosynthesizes')
command('F5-R03', 'command line: too short exits 1 and leaves no plan', A, '3', 1, 'NO PLAN. PLN-10')

def registry():
    keys = set('id family purpose applies_to inputs unit tolerance tolerance_source department severity controls faults'.split()); gone = [(r['id'], c) for r in X.REGISTRY for c in r['controls'] + r['faults'] if c not in SEEN]
    return len(X.REGISTRY) == 23 and all(keys <= set(r) and r['faults'] for r in X.REGISTRY) and not gone, gone or f'{len(X.REGISTRY)} rules, every control and fault they name was run here'
attempt('F5-G01', 'the registry names only tests that exist', registry)
print(f"\n{sum(LINES)} of {len(LINES)} ok"); sys.exit(0 if all(LINES) else 1)
