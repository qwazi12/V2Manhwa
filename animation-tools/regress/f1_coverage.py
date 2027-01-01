"""F1 suite: everything a project holds must be shown to have been checked.   python3 regress/f1_coverage.py [REPORT.json]
Two made-up projects that share nothing: three people in a boathouse, and one baker with a cat (another species). Nothing is drawn.
The rules used for passing controls are a stand-in registry (one rule for each kind, two for some): most real rules are not wired yet, so no
honest project can pass with the real one. The last section runs studio/run.py exactly as it is shipped, several stages deep."""
import copy, hashlib, json, subprocess, sys, tempfile, types
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(R / d) for d in ('studio', 'gates', 'grey3d', 'world', 'plan', 'regress')]
import keys, obligations as OB, registry as REG, signer as SG
KEYS = tempfile.TemporaryDirectory()                    # throwaway keys, gone when the suite ends. No real person is enrolled anywhere
TRUST, PEOPLE = keys.make(Path(KEYS.name) / 'k', {'test-director': 'reviewer', 'passer-by': None})
SG.TRUST = TRUST
DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else None
OUT = []


def report(id, name, ok, detail=''):
    OUT.append(dict(id=id, name=name, state='ok' if ok else 'FAIL', detail=str(detail)[:400]))
    print(f"{'ok  ' if ok else 'FAIL'} {id:8} {name}  |  {str(detail)[:230]}")


# ---- the stand-in registry

WIRES = {('studio/obligations.py', 'check'): ['test']}


def stand_in(id, kind, inputs=('movement',), **over):
    return dict(dict(id=id, family='made-up', purpose='made up for this suite', applies_to=[kind], inputs=list(inputs), unit='m', tolerance='1', tolerance_source='made up', department='tests', severity='block',
                     controls=['m0:PHY-00'], faults=['m0:PHY-01'], checker='studio/obligations.py:check', version='t-1', token='', emits=id), **over)


RULES = [stand_in('T-' + k, k) for k in sorted(REG.ALL_KINDS)] + [stand_in('P-' + k, k, ('parts-2',)) for k in ('character', 'finger', 'costume')]
RAN = [REG.receipt('regress/m0.py', [dict(test='PHY-00  made up', state='ok'), dict(test='PHY-01  made up', state='ok')], ['studio/obligations.py'])]      # a receipt as run_suites writes it


def registry(rules, receipts=RAN, **k):
    return REG.Registry(rules, WIRES, receipts, **k)


TEST = registry(RULES)
assert not TEST.findings, TEST.findings


# ---- the two projects

def sha(word):
    return hashlib.sha256(word.encode()).hexdigest()


def movement(hz, n, people, contacts=(), events=()):
    """people: {name: [(first, last, state, reason)]}"""
    here = lambda w, i: any(a <= i <= b and s != 'absent' for a, b, s, _ in people[w])
    return dict(format='motion-3', hz=hz, samples_n=n, basis='rh-yup-m', skeletons={w: dict(path=w + '.json', sha256=sha(w), species='cat' if w == 'cat' else 'human') for w in people},
                surfaces=[dict(id='boards', object='floor', material='oak', local=[[0, 0, 0], [1, 0, 0], [0, 0, 1]])], objects=[],
                presence={w: [dict(i=[a, b], state=s, reason=why) for a, b, s, why in rows] for w, rows in people.items()},
                samples=[dict(i=i, actors={w: dict(joints={}) for w in people if here(w, i)}) for i in range(n)], contacts=list(contacts), events=list(events))


def file(word, kind, made_from=(), version=1):
    return dict(kind=kind, version=version, fingerprint=sha('print of ' + word), sha256=sha(word), made_from={i: 1 for i in made_from}, stale='')


ROLES = dict(story='data', plan='plan', movement='bake', camera='data', pictures='rendered', film='film')


def seal(p):
    """puts every file of the project on record, each made from the ones before it, with picture records in which every finger can be seen"""
    p['files'], p['artifacts'] = {}, {}
    for role, kind in ROLES.items():
        if p.get(role) or role not in ('story', 'plan', 'movement'):
            p['files'][role] = file(json.dumps(p.get(role) or f"{role} of {p['name']}", sort_keys=True), kind, p['files'])
            p['artifacts'][role] = role
    p['parts'] = in_view(p)
    return p


def in_view(p):
    now = {k: p['files'][r]['sha256'] for k, r in (('motion', 'movement'), ('camera', 'camera'), ('plan', 'plan')) if r in p['files']}
    people = [c['id'] for c in p['plan'].get('cast', []) if c.get('species', 'human') == 'human']
    return [dict(format='parts-2', fps=24, shot='s', frame=n, held_in='pictures', bound_to=dict(now), expected=dict(source='plan+projection', parts=[
        dict(id=f'{who}-{side}{f}', actor=who, name=f, side=side, state='visible', occluded_by=[]) for who in people for side in 'LR' for f in OB.FINGERS])) for n in range((p.get('export') or {}).get('frames', 0))]


def told(*lines):
    """a story as it is read in, and what was read out of it. lines: (sentence, actor, verb, target)"""
    units = [dict(id=f'000_{n + 1:03d}', kind='sentence', text=x[0]) for n, x in enumerate(lines)]
    number = hashlib.sha256(json.dumps(units, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    events = [dict(id=f'e{n + 1}', unit=u['id'], actor=x[1], verb=x[2], target=x[3]) for n, (u, x) in enumerate(zip(units, lines))]
    return [dict(format='story-source-1', kind='text', units=units, excluded=[], sha256=number), dict(format='reading-1', source_sha256=number, entities=[], events=events, facts=[], noted=[], unresolved=[])]


def signed_waiver(p, who='test-director', reg=None, plan=None, **w):
    return OB.sign(OB.filled(w, plan or OB.generate(p, reg or TEST)), 'excuse', p['name'], PEOPLE[who])


def say_what_is_absent(p, reg=TEST):
    """a signed NOT APPLICABLE for every kind the project does not have, each with its own reason"""
    plan = OB.generate(p, reg)
    p['waivers'] = p.get('waivers', []) + [signed_waiver(p, plan=plan, id='no-' + o['kind'], type='not-applicable', entity=o['entity'], rule='NO-RULE', unit=o['unit'], units=OB.packed(o['units'], o['unit']), artifact='plan',
                                                         reason=f"this small story shows no {o['kind']} anywhere") for o in plan['obligations'] if o['entity'].startswith('none:')]
    return p


def boathouse():
    ada = old = [(0, 48, 'present', '')]
    kit = [(0, 23, 'present', ''), (24, 48, 'present', '')]
    hold = dict(id='rope', a=dict(actor='ada', part='Lhand'), b=dict(actor='kit', part='Rhand'), mode='grip', i=dict(approach=2, acquire=6, hold=[7, 18], release=20))
    return seal(dict(name='boathouse', story=told(('Ada passes the rope to Kit.', 'ada', 'give', 'kit'), ('A gull screams.', 'world', 'sound', None)), movement=movement(48, 49, dict(ada=ada, kit=kit, netmender=old), [hold]), export=dict(id='cut-1', fps=24, frames=24),
                     plan=dict(shots=[dict(id='b1', t=[0, .5]), dict(id='b2', t=[.5, 1.0])], cast=[dict(id='ada'), dict(id='kit'), dict(id='netmender', role='background')],
                               beats=[dict(id='the rope is passed', unit='000_001')], actions=[dict(id='a1', event='e1', unit='000_001', actor='ada', verb='give', target='kit'), dict(id='a2', event='e2', unit='000_002', actor='world', verb='sound')], events=[dict(id='a gull screams', t=[.25, .4])])))


def bakery():
    return seal(dict(name='bakery', story=told(('The baker opens the oven.', 'baker', 'open', 'oven')), movement=movement(60, 61, dict(baker=[(0, 60, 'present', '')], cat=[(0, 19, 'absent', 'the cat is still asleep upstairs'), (20, 60, 'present', '')])), export=dict(id='loaf', fps=30, frames=30),
                     plan=dict(shots=[dict(id='k1', t=[0, 1.0])], cast=[dict(id='baker', props=['peel']), dict(id='cat', species='cat', joints=['pelvis', 'tail3'], parts=['tail', 'Lforepaw'])],
                               beats=[dict(id='opening', unit='000_001')], actions=[dict(id='a1', event='e1', unit='000_001', actor='baker', verb='open', target='oven')], dialogue=[dict(id='line 1', t=[.1, .6])]), sound=[dict(id='oven door', kind='sfx', t=[.2, .3])]))


def mark(f, p, unit_id='all'):
    """gives a finding the key its own evidence calls for"""
    e = f['evidence']
    now = p['files'].get(e['artifact']) or dict(version=1, fingerprint='none')
    e.setdefault('version', now['version'])
    e.setdefault('fingerprint', now['fingerprint'])
    f['key'] = OB.finding_key(f['rule'], f['entity'], unit_id, e['artifact'], e['version'], e['fingerprint'], e['sha256'], 't-1', e.get('checker_version') or 't-1')
    return f


def answers(p, reg=TEST):
    """a perfect set of findings: what well-behaved gates would report for this project"""
    out = []
    for o in OB.generate(p, reg)['obligations']:
        if o['rule'] and o['units']:
            art = o['artifact']
            if not art:
                continue
            out.append(mark(dict(rule=o['rule'], entity=o['entity'], verdict='PASS', shot='all', frames=None, expected='x', observed='x', unit=o['unit'], units=OB.packed(o['units'], o['unit']),
                                 evidence=dict(kind='measured', artifact=art, sha256=p['files'][art]['sha256'], checker='studio/obligations.py', checker_version='t-1', source='made-up design record')), p))
    return out


A, B = say_what_is_absent(boathouse()), say_what_is_absent(bakery())
FA, FB = answers(A), answers(B)
run = lambda p, f, reg=TEST: OB.check(p, f, reg)
row = lambda r, rule, entity: next(o for o in r['obligations'] if o['rule'] == rule and o['entity'] == entity)
codes = lambda r: {q['code'] for q in r['problems']}


def change(findings, rule, entity, edit):
    """a copy of the findings with one of them edited; edit may return a list to put in its place"""
    out = []
    for f in copy.deepcopy(findings):
        if (f['rule'], f['entity']) == (rule, entity):
            new = edit(f)
            out += new if isinstance(new, list) else [f]
        else:
            out.append(f)
    return out


# ---- what is owed

g = OB.generate(A, TEST)
owed = {(o['rule'], o['entity']): o for o in g['obligations']}
want = {('T-character', 'netmender'), ('T-finger', 'ada/Lindex3'), ('T-joint', 'kit/Rheel'), ('T-facial-feature', 'netmender/Lbrow'), ('T-contact', 'ada/Lhand|kit/Rhand'), ('T-collision', 'ada|netmender'), ('T-lens', 'b2/lens'),
        ('T-cut', 'b1|b2'), ('T-reaction', 'netmender|a gull screams'), ('T-support', 'kit|support'), ('T-frame', 'film/frames'), ('T-terrain', 'boards'), ('T-material', 'boards/oak'), ('T-beat', 'the rope is passed')}
report('GEN-P1', 'boathouse: every person with joints, fingers and face, background included, contact, collision, support, reaction, camera, cut and frames is owed, each on its own time',
       want <= set(owed) and not g['problems'] and owed['T-contact', 'ada/Lhand|kit/Rhand']['units'] == set(range(2, 21)) and owed['T-reaction', 'ada|a gull screams']['units'] == set(range(12, 20))
       and owed['T-character', 'kit']['units'] == set(range(49)) and owed['P-character', 'kit']['units'] == set(range(24)) and owed['P-character', 'ada']['units'] == set(range(24)),
       f"{len(g['obligations'])} obligations; missing {sorted(want - set(owed))}; problems {g['problems'][:2]}")
g = OB.generate(B, TEST)
owed = {(o['rule'], o['entity']): o for o in g['obligations']}
report('GEN-P2', 'bakery: a cat owes its own joints and no fingers, and nothing while it is absent; a prop, a line and a sound are owed',
       {('T-joint', 'cat/tail3'), ('T-prop', 'baker/peel'), ('T-dialogue', 'line 1'), ('T-sound-cue', 'oven door')} <= set(owed) and ('T-finger', 'cat/Lindex1') not in owed and not g['problems']
       and owed['T-character', 'cat']['units'] == set(range(20, 61)) and owed['T-collision', 'baker|cat']['units'] == set(range(20, 61)), f"{len(g['obligations'])} obligations; problems {g['problems'][:2]}")


def planted(id, name, code, edit, base=boathouse, state='NEEDS REVIEW'):
    """a fault in the project itself: every obligation is still answered perfectly, and it does not pass"""
    p = base()
    edit(p)
    p = say_what_is_absent(seal(p))
    r = run(p, answers(p))
    report(id, name, code in codes(r) and r['verdict'] == state, f"{r['verdict']}: {[q for q in r['problems'] if q['code'] == code][:1] or r['problems'][:2]}")


planted('GEN-N1', 'something of a kind the studio does not know', 'UNKNOWN KIND', lambda p: p['plan'].update(entities=[dict(id='the hum', kind='telepathy')]))
planted('GEN-N2', 'someone in the cast is missing from the movement for a stretch in the middle', 'NOT IN THE MOVEMENT', lambda p: [p['movement']['samples'][i]['actors'].pop('ada') for i in range(20, 25)])
planted('GEN-N3', 'samples are missing in the middle of the movement', 'MISSING SAMPLES', lambda p: p['movement']['samples'].__delitem__(slice(20, 25)))
planted('GEN-N4', 'nothing says whether someone is there for part of the time', 'BAD PRESENCE', lambda p: p['movement']['presence']['kit'].pop(1))
planted('GEN-N5', 'someone is called absent without a real reason', 'BAD PRESENCE', lambda p: p['movement']['presence']['cat'][0].update(reason='n/a'), bakery)
planted('GEN-N6', 'someone is called absent while the movement has them there', 'BAD PRESENCE', lambda p: p['movement']['presence']['kit'][1].update(state='absent', reason='has walked out of the boathouse'))
planted('GEN-N7', 'the plan has a part nothing reads', 'UNREAD PART', lambda p: p['plan'].update(stunts=[dict(id='a fall')]))
planted('GEN-N8', 'an export at 25 frames a second from 60 samples a second: frames fall between samples', 'NOT A NATIVE SAMPLE', lambda p: p.update(export=dict(id='loaf', fps=25, frames=25)), bakery)
planted('GEN-N9', 'no shot covers part of the film', 'UNPLANNED TIME', lambda p: p['plan']['shots'][0].update(t=[0, .3]))
planted('GEN-N10', 'an animal with no list of its own joints and parts', 'UNKNOWN BODY', lambda p: p['plan']['cast'][1].pop('joints'), bakery)
planted('GEN-N11', 'a contact with somebody the project does not have', 'UNREGISTERED ENTITY', lambda p: p['movement']['contacts'][0]['b'].update(actor='a stranger'))
planted('GEN-N15', 'being off camera is given as a state of being there: it is not one', 'BAD PRESENCE', lambda p: p['movement']['presence']['kit'][1].update(state='off-camera', reason='is behind the open boat door'))
planted('GEN-N16', 'two shots are on screen at the same time', 'OVERLAPPING SHOTS', lambda p: p['plan']['shots'][0].update(t=[0, .6]))
planted('GEN-N17', 'the film has a frame too few', 'FRAMES DO NOT FIT', lambda p: p['export'].update(frames=23))
planted('GEN-N18', 'native sample index True is not sample one', 'MISSING SAMPLES', lambda p: p['movement']['samples'][1].update(i=True))
planted('GEN-N19', 'duplicate cast rows cannot merge or replace a character', 'DUPLICATE ID', lambda p: p['plan']['cast'].append(copy.deepcopy(p['plan']['cast'][0])))
planted('GEN-N20', 'two actions claim the same event instead of proving separate obligations', 'DUPLICATE ID', lambda p: p['plan']['actions'].append(copy.deepcopy(p['plan']['actions'][0])))

planted('STO-N1', 'the plan drops a sentence of the story', 'STORY NOT SHOWN', lambda p: (p['plan']['beats'].clear(), p['plan']['actions'].pop(0)))
planted('STO-N2', 'the plan drops an action and keeps its sentence', 'STORY NOT SHOWN', lambda p: p['plan']['actions'].pop(0))
planted('STO-N3', 'the plan gives an action to somebody else', 'STORY CHANGED', lambda p: p['plan']['actions'][0].update(actor='netmender'))
planted('STO-N4', 'the plan has a panel the story does not have', 'NOT IN THE STORY', lambda p: p['plan'].update(panels=[dict(id='009_001')]))
planted('STO-N5', 'no story on record: the plan would be the only one to say what has to be shown', 'NO STORY', lambda p: p.pop('story'))
planted('STO-N6', 'the story was read, and then changed', 'STORY NOT READ', lambda p: p['story'][1].update(source_sha256=sha('older')))
planted('STO-N7', 'a sentence was added to the story file and its hash was not', 'STORY NOT READ', lambda p: p['story'][0]['units'].append(dict(id='000_003', kind='sentence', text='She lets go.')))
planted('STO-N8', 'the story is there and nobody read what happens in it', 'STORY NOT READ', lambda p: p['story'].pop(1))
chapter = dict(format='series-chapter-manifest-1', panels=[dict(short='001_001', role='art'), dict(short='001_002', role='art'), dict(short='001_003', role='credits')])
shows = lambda p, *out: (p['story'].append(chapter), p['plan'].update(panels=[dict(id='001_001')], excluded=list(out)))
planted('STO-N9', 'a chapter of three panels and a plan that shows one', 'STORY NOT SHOWN', lambda p: shows(p))
p = boathouse()
shows(p, dict(panel='001_002', reason='same moment as the panel before'), dict(panel='001_003', reason='credits of the publisher only, no story'))
p['story'][1]['noted'] = [dict(unit=u) for u in ('001_001', '001_002', '001_003')]
g = OB.generate(seal(p), TEST)
report('STO-P1', 'control: panels left out for a stated reason are no fault of the plan, and each is still owed until somebody signs for it', not g['problems'] and {'001_001', '001_002', '001_003'} <= {o['entity'] for o in g['obligations'] if o['kind'] == 'panel'}, g['problems'][:2])
p = boathouse()
p['movement'].update(hz=[48000, 1001])
p['plan']['shots'] = [dict(id='b1', start_i=0), dict(id='b2', start_i=24)]
p['export'] = dict(id='cut-1', fps=[24000, 1001], frames=24)
g = OB.generate(seal(p), TEST)
report('GEN-P3', 'control: rates are fractions (48000/1001 samples, 24000/1001 frames) and shots may start on a sample', not g['problems'] and [e['on'] for e in g['entities'] if e['id'] == 'b1'] == [set(range(24))] and [len(o['units']) for o in g['obligations'] if o['entity'] == 'film/frames'] == [24], (g['problems'][:2], [e['on'] for e in g['entities'] if e['id'] == 'b1'], [len(o['units']) for o in g['obligations'] if o['entity'] == 'film/frames']))
planted('GEN-N18', 'a contact with a thing nobody registered', 'UNREGISTERED ENTITY', lambda p: p['movement']['contacts'][0].update(b=dict(object='a cup', surface='rim')))
planted('GEN-N19', 'a shot shows somebody the movement calls absent', 'BAD PRESENCE', lambda p: (p['plan']['shots'][1].update(focus='kit'), p['movement']['presence']['kit'][1].update(state='absent', reason='has walked out of the boathouse'),
                                                                                          [q['actors'].pop('kit') for q in p['movement']['samples'][24:]]))
g = OB.generate(B, TEST)
states = {(o['entity'], o['kind']): o['units'] for o in g['obligations'] if o['kind'].endswith('-state')}
report('GEN-P4', 'everybody owes a physical and a narrative state at every moment they exist, seen or not; nothing while absent',
       states == {('baker/physical-state', 'physical-state'): set(range(61)), ('baker/narrative-state', 'narrative-state'): set(range(61)), ('cat/physical-state', 'physical-state'): set(range(20, 61)), ('cat/narrative-state', 'narrative-state'): set(range(20, 61))}, {k[0]: len(v) for k, v in states.items()})
old = dict(fps=24, frames=[dict(t=i / 24, J=dict(ada={})) for i in range(24)])
r = run(seal(dict(name='old', movement=old, plan=dict(shots=[dict(id='s', t=[0, 1])]))), [])
report('GEN-N12', 'the older bake is read, and never passes: it does not say who is present', 'OLD FORMAT' in codes(r) and r['verdict'] != 'PASS' and len(row(r, 'T-character', 'ada')['units']) == 24, f"{r['verdict']}, {r['total']} obligations")
empty = [run(p, []) for p in ({}, None, dict(name='nothing'), dict(name='nothing', plan={}, movement={}))]
report('GEN-N13', 'an empty project is not a pass', all(e['verdict'] != 'PASS' and 'EMPTY PROJECT' in codes(e) for e in empty), [e['verdict'] for e in empty])
p = boathouse()
r = run(p, answers(p))
none = [o['entity'] for o in r['obligations'] if o['entity'].startswith('none:') and o['state'] != 'MET']
report('GEN-N14', 'kinds the project never mentions (weather, light, sound) are not passed over: each blocks until somebody says there is none', r['verdict'] == 'NEEDS REVIEW' and {'none:weather', 'none:light', 'none:sound-cue'} <= set(none), f'{len(none)} kinds unaccounted for')

# ---- evidence

for id, p, f in (('COV-P1', A, FA), ('COV-P2', B, FB)):
    r = run(p, f)
    report(id, f"control: {p['name']} with every obligation measured passes", r['verdict'] == 'PASS' and not r['problems'] and r['counts']['MET'] == len(f), f"{r['verdict']} {r['counts']} {r['problems'][:2]} {[o['why'] for o in r['obligations'] if o['state'] not in ('MET', 'EXCUSED')][:2]}")


def evidence(id, name, findings, rule, entity, state, says, p=A, verdict='NEEDS REVIEW'):
    r = run(p, findings)
    o = row(r, rule, entity)
    text = '; '.join(o['why'])
    others = [x['id'] for x in r['obligations'] if x['state'] not in ('MET', 'EXCUSED') and x is not o]
    report(id, name, r['verdict'] == verdict and o['state'] == state and says in text and not others, f"{r['verdict']}; {o['id']}: {o['state']}, {o['judged']} of {o['required']}; {text}; others touched: {others[:3]}")


def cut(f, units):
    f['units'] = units
    return f


def variant(f, unit_id, p=None, **over):
    g = copy.deepcopy(f)
    e = over.pop('evidence', {})
    g.update(over)
    for k in ('version', 'fingerprint'):
        g['evidence'].pop(k, None)
    g['evidence'].update(e)
    return mark(g, p or A, unit_id)


r = run(A, [f for f in FA if not f['entity'].startswith(('kit', 'ada/Lhand|kit')) and '|kit' not in f['entity']])
left = [o for o in r['obligations'] if o['state'] == 'MISSING']
report('COV-N1', 'nobody checked one of the actors: every one of their obligations is missing, by name', r['verdict'] == 'NEEDS REVIEW' and all('kit' in o['entity'] for o in left) and {'kit', 'kit/Lknee', 'kit/Rlittle4', 'kit|support'} <= {o['entity'] for o in left}, f"{r['verdict']}; {len(left)} missing, e.g. {[o['id'] for o in left[:3]]}")
evidence('COV-N2', 'a background actor nobody checked', [f for f in FA if (f['rule'], f['entity']) != ('T-character', 'netmender')], 'T-character', 'netmender', 'MISSING', 'nothing judged it')
gap = change(FA, 'T-character', 'ada', lambda f: [variant(f, 'first', units=[[0, 19]]), variant(f, 'second', units=[[25, 48]])])
evidence('COV-N2b', 'a background actor whose state of mind nobody checked for a while', change(FA, 'T-narrative-state', 'netmender/narrative-state', lambda f: cut(f, [[0, 30]])), 'T-narrative-state', 'netmender/narrative-state', 'NEEDS REVIEW', 'missing samples: [[31, 48]]')
owes = lambda f: [(o['id'], o['unit'], o['units'], o['required']) for o in run(A, f)['obligations']]
report('COV-N26', 'what is owed is the same whatever the findings say: none, all, only a few units, more units', owes([]) == owes(FA) == owes(FA[:3]) == owes([dict(f, units=[[0, 2]]) for f in FA]) == owes([dict(f, units=[[0, 900]], covered=[1, 1]) for f in FA]))
evidence('COV-N3', 'one stretch in the middle was not judged', gap, 'T-character', 'ada', 'NEEDS REVIEW', 'missing samples: [[20, 24]]')
same = change(FA, 'T-character', 'ada', lambda f: [variant(f, 'a', units=[[0, 24]]), variant(f, 'b', units=[[0, 24]])])
evidence('COV-N4', 'the first half judged twice (25 + 25 is more than the 49 owed) does not stand in for the second half', same, 'T-character', 'ada', 'NEEDS REVIEW', 'missing samples: [[25, 48]]')
r = row(run(A, same), 'T-character', 'ada')
report('COV-N4b', 'the units judged twice are reported on their own', r['duplicate'] == [[0, 24]] and r['missing'] == [[25, 48]] and r['extra'] == [], f"duplicate {r['duplicate']}, missing {r['missing']}, extra {r['extra']}")
r = run(A, FA + [copy.deepcopy(next(f for f in FA if f['entity'] == 'ada'))])
report('COV-N4c', 'the same finding given twice under one key blocks', r['verdict'] == 'NEEDS REVIEW' and 'DUPLICATE KEY' in codes(r), f"{r['verdict']} {r['problems'][:1]}")
evidence('COV-N4d', 'everything judged, and then a stretch of it again under another unit id: valid findings that overlap block', change(FA, 'T-character', 'ada', lambda f: [f, variant(f, 'again', units=[[10, 12]])]), 'T-character', 'ada', 'NEEDS REVIEW', 'judged more than once, so which finding is true is not known: samples [[10, 12]]')
evidence('COV-N4e', 'the same, all of it, with every field in order and only the unit id different', change(FA, 'P-character', 'ada', lambda f: [f, variant(f, 'second')]), 'P-character', 'ada', 'NEEDS REVIEW', 'judged more than once')
r = run(A, change(FA, 'T-character', 'ada', lambda f: [variant(f, 'one', units=[[0, 24]]), variant(f, 'two', units=[[25, 48]])]))
report('COV-P6', 'control: two findings that share the samples between them without overlapping', r['verdict'] == 'PASS', r['verdict'])
for n, (rule, who, wrong) in enumerate([('P-character', 'ada', 'plan'), ('P-finger', 'kit/Lindex3', 'movement'), ('T-export', 'cut-1', 'plan'), ('T-beat', 'the rope is passed', 'film'), ('T-frame', 'film/frames', 'camera')]):
    evidence(f'COV-N27{"abcde"[n]}', f'{rule}: a perfect finding made on the {wrong}, a file on record with its true hash, version and key', change(FA, rule, who, lambda f: [variant(f, 'all', evidence=dict(artifact=wrong, sha256=A['files'][wrong]['sha256']))]), rule, who, 'MISSING', f'it was judged on {wrong}, not on')
r = run(dict(A, artifacts=dict(A['artifacts'], pictures='plan')), FA)
report('COV-N28', 'the project itself calls the plan its pictures: wrong kind of file, and nothing about pictures can be met', r['verdict'] == 'NEEDS REVIEW' and 'WRONG KIND' in codes(r) and 'NO FILE' in row(r, 'P-character', 'ada')['why'][0], [q for q in r['problems']][:1])
r = run(dict(A, files=dict(A['files'], pictures=dict(A['files']['pictures'], made_from=dict(A['files']['pictures']['made_from'], movement=0)))), FA)
report('COV-N29', 'the pictures were made from an earlier version of the movement', r['verdict'] == 'NEEDS REVIEW' and 'NOT MADE FROM' in codes(r), r['problems'][:1])
r = run(A, change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', verdict='NOT APPLICABLE', reason='hidden')]))
report('COV-N30', 'a gate says NOT APPLICABLE by itself, unsigned: it is still owed', r['verdict'] == 'NEEDS REVIEW' and row(r, 'T-joint', 'kit/Lknee')['state'] == 'NEEDS REVIEW', row(r, 'T-joint', 'kit/Lknee')['why'])
evidence('COV-N5', 'as many units as are owed, but not the ones owed (another clock)', change(FA, 'T-reaction', 'ada|a gull screams', lambda f: cut(f, [[20, 27]])), 'T-reaction', 'ada|a gull screams', 'NEEDS REVIEW', 'extra, not owed: samples [[20, 27]]')
evidence('COV-N5b', 'everything owed and some that is not', change(FA, 'T-reaction', 'ada|a gull screams', lambda f: cut(f, [[12, 21]])), 'T-reaction', 'ada|a gull screams', 'NEEDS REVIEW', 'extra, not owed')
evidence('COV-N6', 'the movement changed after it was judged', change(FB, 'T-character', 'baker', lambda f: [variant(f, 'all', B, evidence=dict(sha256=sha('an earlier version')))]), 'T-character', 'baker', 'MISSING', 'STALE: movement has changed', B)
evidence('COV-N7', 'a stand-in offered as a pass', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(kind='proxy'))]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'evidence is proxy')
evidence('COV-N7b', 'the plan\'s own word offered as a pass', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(kind='declared'))]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'evidence is declared')
evidence('COV-N8', 'judged by an earlier version of the checker', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(checker_version='t-0'))]), 'T-joint', 'kit/Lknee', 'MISSING', "STALE: made by checker version 't-0'")
KNEE = next(f for f in FA if (f['rule'], f['entity']) == ('T-joint', 'kit/Lknee'))
OPEN = [[20, 24]]


def looked(f, open_=OPEN, rest=[[0, 19], [25, 48]]):
    """what a check says that could judge most of it and left some units for a person"""
    return [variant(f, 'clear', units=rest), variant(f, 'unclear', verdict='NEEDS REVIEW', observed='a sleeve is in the way', units=open_)]


def attest(f, who='test-director', edit=None, project=None, units=OPEN, **e):
    """a person's signed review of exactly these units; edit is done after it was signed"""
    f = OB.sign(variant(f, 'a look', units=units, evidence=dict(dict(kind='reviewed', checker=None, checker_version=None, reviewer=who), **e)), 'review', project or A['name'], PEOPLE[who])
    if edit:
        edit(f)
    return f


def review(*a, **k):
    return change(FA, 'T-joint', 'kit/Lknee', lambda f: looked(f) + [attest(f, *a, **k)])


r = run(A, review())
o = row(r, 'T-joint', 'kit/Lknee')
report('COV-P3', 'control: a check left five samples open, and a signed review of exactly those five settles them', r['verdict'] == 'PASS' and (o['judged'], o['reviewed']) == (49, 5), f"{r['verdict']} {o['reviewed']} by review; {o['why']}")
evidence('COV-R0', 'the same five samples without the review stay open', change(FA, 'T-joint', 'kit/Lknee', looked), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'still open')
evidence('COV-R1', 'a signed review over a measured failure of those very samples: the failure stands', change(FA, 'T-joint', 'kit/Lknee', lambda f: looked(f) + [variant(f, 'bad', verdict='FAIL', observed='bent backwards', units=OPEN), attest(f)]), 'T-joint', 'kit/Lknee', 'FAILED', 'bent backwards', verdict='FAIL')
evidence('COV-R2', 'a signed review that names fewer samples than are open', review(units=[[20, 22]]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'still open: samples [[23, 24]]')
evidence('COV-R3', 'a signed review of everything where no check ran at all', change(FA, 'T-joint', 'kit/Lknee', lambda f: [attest(f, units=[[0, 48]])]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'the signature settles nothing there')
evidence('COV-R4', 'a signed review of samples the check never looked at, beside the ones it left open', change(FA, 'T-joint', 'kit/Lknee', lambda f: looked(f, rest=[[0, 19], [30, 48]]) + [attest(f, units=[[20, 29]])]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'missing samples: [[25, 29]]')
evidence('COV-R5', 'the check says something is open and not where: no signature can close that', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'unclear', verdict='NEEDS REVIEW', observed='something is odd', units=[]), attest(f, units=[[0, 48]])]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'settles nothing')
for id, name, f, says in [('COV-N9', 'a signed review of another version of the file', review(sha256=sha('an earlier version')), 'STALE'),
                          ('COV-N10', 'a review with a typed name and no signature', review(edit=lambda f: f.pop('signed')), 'a typed name is not a decision'),
                          ('COV-N10b', 'a review signed by somebody who holds no role', review('passer-by'), 'does not count'),
                          ('COV-N10c', 'a review whose units were widened after it was signed', review(units=[[20, 22]], edit=lambda f: f.update(units=OPEN)), 'does not count'),
                          ('COV-N10d', 'a review signed for another project', review(project='bakery'), 'does not count')]:
    evidence(id, name, f, 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', says)
VERSION_OF = lambda p, i: {k: p['files'][i][k] for k in ('version', 'fingerprint', 'sha256')}
moved = copy.deepcopy(next(f for f in review() if f['entity'] == 'kit/Lknee' and 'signed' in f))
moved['entity'] = 'kit/Rknee'
mark(moved, A, 'a look')
evidence('COV-N10e', 'a signed review of one knee copied to the other', change(FA, 'T-joint', 'kit/Rknee', lambda _: [moved]), 'T-joint', 'kit/Rknee', 'MISSING', 'does not count')
_, OTHER = keys.make(Path(KEYS.name) / 'other', {'test-director': 'reviewer'})         # somebody else's key under the same name
PEOPLE['impostor'] = OTHER['test-director']
evidence('COV-N10f', "a review signed under an enrolled name with a key that is not that person's", review('impostor'), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'does not count')
evidence('COV-N10g', 'a signed review of the movement, turned into one of another file', review(edit=lambda f: (f['evidence'].update(artifact='pictures', **VERSION_OF(A, 'pictures')), mark(f, A, 'a look'))), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'not on movement')
seen_by = lambda f: looked(f, [[4, 6]], [[0, 4], [6, 24]])
drawn = attest(next(f for f in FA if (f['rule'], f['entity']) == ('P-character', 'ada')), units=[[4, 6]])
other = copy.deepcopy(drawn)
other['evidence'].update(artifact='plan', **VERSION_OF(A, 'plan'))
mark(other, A, 'a look')
r = run(A, change(FA, 'P-character', 'ada', lambda f: seen_by(f) + [drawn]))
report('COV-P5', 'control: a signed review of two frames of the pictures', r['verdict'] == 'PASS', r['verdict'])
evidence('COV-N10i', 'the same review moved to another file of the project, key and all', change(FA, 'P-character', 'ada', lambda f: seen_by(f) + [other]), 'P-character', 'ada', 'NEEDS REVIEW', 'not on pictures')
evidence('COV-N10h', 'a signed review whose words were changed afterwards', review(edit=lambda f: f.update(observed='a very fine knee')), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'does not count')
evidence('COV-N8b', 'judged under an earlier version of the rule', change(FA, 'T-joint', 'kit/Lknee', lambda f: f.update(key=f['key'].replace('|t-1|t-1', '|t-0|t-1'))), 'T-joint', 'kit/Lknee', 'MISSING', 'STALE: judged under rule version')
back = dict(A, files=dict(A['files'], movement=dict(A['files']['movement'], version=3)))
r = run(back, FA)
o = row(r, 'T-character', 'ada')
report('COV-N22', 'the movement is changed and then the same bytes are put back: nothing said of version 1 holds for version 3', r['verdict'] == 'NEEDS REVIEW' and o['state'] == 'MISSING' and '(version)' in o['why'][0], o['why'])
o = row(run(back, review()), 'T-joint', 'kit/Lknee')
report('COV-N22b', 'nor does a signed review of it', o['state'] == 'MISSING' and '(version)' in o['why'][0], o['why'])
o = row(run(dict(A, files=dict(A['files'], movement=dict(A['files']['movement'], fingerprint=sha('other parents')))), FA), 'T-character', 'ada')
report('COV-N23', 'the same bytes made from other inputs: the fingerprint tells them apart', o['state'] == 'MISSING' and '(fingerprint)' in o['why'][0], o['why'])
evidence('COV-N24', 'it does not say where what it expected came from', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(source=''))]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'where what it expected')
last = change(FA, 'P-character', 'ada', lambda f: cut(f, [[0, 23]]))
evidence('COV-N25', 'film frames [0, 23] leave out frame 23, as an export range does', last, 'P-character', 'ada', 'NEEDS REVIEW', 'missing frames: [[23, 24]]')
evidence('COV-N11', 'a finding from some other checker', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(checker='gates/movement.py'))]), 'T-joint', 'kit/Lknee', 'MISSING', 'is answered by')
evidence('COV-N12', 'a rule about the movement answered on the pictures', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(artifact='pictures', sha256=A['files']['pictures']['sha256']))]), 'T-joint', 'kit/Lknee', 'MISSING', 'not on movement')
evidence('COV-N13', 'only a count of what was judged, no units', change(FA, 'T-character', 'ada', lambda f: f.update(covered=[49, 49], units=None)), 'T-character', 'ada', 'NEEDS REVIEW', 'does not name the units')
evidence('COV-N14', 'film frames offered for samples', change(FA, 'T-character', 'ada', lambda f: f.update(unit='frame')), 'T-character', 'ada', 'NEEDS REVIEW', 'owed by the sample')
evidence('COV-N15', 'a pass over everything and a failure on a few samples: the failure stands', FA + [dict(rule='T-character', entity='ada', verdict='FAIL', observed='her foot leaves the floor')], 'T-character', 'ada', 'FAILED', 'her foot', verdict='FAIL')
evidence('COV-N16', 'an open question for a person', change(FA, 'T-character', 'ada', lambda f: [f, variant(f, 'open', verdict='NEEDS REVIEW', observed='is this meant?')]), 'T-character', 'ada', 'NEEDS REVIEW', 'a person has to decide')
evidence('COV-N17', 'a key that names another entity', change(FA, 'T-character', 'ada', lambda f: f.update(key=f['key'].replace('ada', 'somebody'))), 'T-character', 'ada', 'MISSING', 'its key')
r = run(A, FA + [dict(rule='T-character', entity='a ghost', verdict='PASS', observed='fine')])
report('COV-N18', 'a finding about somebody the project does not have', r['verdict'] == 'NEEDS REVIEW' and 'UNREGISTERED ENTITY' in codes(r), r['problems'][:1])
# A complete good set cannot sanitize unrelated or malformed additional evidence.
original = next(f for f in FA if (f['rule'], f['entity']) == ('T-character', 'ada'))
alien = mark(dict(original, rule='T-finger'), A, 'unrelated')
r = run(A, FA + [alien])
report('COV-N31', 'a named rule on another registered entity that does not owe it cannot be ignored as a pass', r['verdict'] == 'NEEDS REVIEW' and 'UNRELATED FINDING' in codes(r), r['problems'][:1])
bad_key = dict(original, key='not the key of this evidence')
r = run(A, FA + [bad_key])
report('COV-N32', 'a malformed duplicate alongside a complete valid answer does not pass', r['verdict'] == 'NEEDS REVIEW' and row(r, 'T-character', 'ada')['state'] == 'NEEDS REVIEW', row(r, 'T-character', 'ada')['why'])
bad_digest = variant(original, 'wrong-code-digest', evidence=dict(checker_digest=sha('foreign checker')))
r = run(A, FA + [bad_digest])
report('COV-N33', 'a supplied stale checker dependency digest cannot be hidden by a current valid answer', r['verdict'] == 'NEEDS REVIEW' and 'digest differs' in '; '.join(row(r, 'T-character', 'ada')['why']), row(r, 'T-character', 'ada')['why'])
reaction = next(f for f in FA if (f['rule'], f['entity']) == ('T-reaction', 'ada|a gull screams'))
r = run(A, FA + [mark(dict(reaction, entity=OB.swapped(reaction['entity'])), A, 'reversed')])
report('COV-N34', 'a directed reaction cannot be credited in reverse merely because collision pairs are symmetric', r['verdict'] == 'NEEDS REVIEW' and 'UNRELATED FINDING' in codes(r), r['problems'][:1])
r = run(A, change(FA, 'T-joint', 'kit/Lknee', lambda f: looked(f) + [variant(f, 'open-again', verdict='NEEDS REVIEW', observed='the same sleeve', units=OPEN), attest(f)]))
report('COV-N35', 'duplicate open questions on the same units stay blocked even with one signed review', r['verdict'] == 'NEEDS REVIEW' and row(r, 'T-joint', 'kit/Lknee')['duplicate'] == OPEN, row(r, 'T-joint', 'kit/Lknee')['why'])

r = run(A, FA + [dict(rule='T-character', verdict='FAIL', observed='something is wrong somewhere')])
report('COV-N19', 'a failure that names nobody still fails the project', r['verdict'] == 'FAIL', r['problems'][:1])
r = run(A, [mark(dict(f, entity=OB.swapped(f['entity'])), A) if f['rule'] == 'T-collision' else f for f in FA])
report('COV-P4', 'control: a pair may be named either way round', r['verdict'] == 'PASS', r['verdict'])
junk = [None, 7, 'PASS', dict(), dict(verdict='OK'), dict(verdict='PASS', rule=['x'], entity=['y']), dict(verdict='PASS', rule='T-character', entity='ada', evidence='measured', units='all'),
        dict(verdict='PASS', rule='T-character', entity='ada', key=['x'], evidence=dict(kind=['measured'], artifact='movement'), units=[None, -1, 2.5])]
try:
    r = run(A, FA + junk)
    ok, said = r['verdict'] == 'NEEDS REVIEW', r['verdict']
except Exception as x:
    ok, said = False, f'{type(x).__name__}: {x}'
report('COV-N20', 'findings that are not findings are reported, not believed and not fatal', ok, said)
less = registry([x for x in RULES if x['id'] != 'T-lens'])
r = run(A, [f for f in FA if f['rule'] != 'T-lens'], less)
report('COV-N21', 'nothing in the registry can judge a lens: it is owed all the same, and blocks', r['verdict'] == 'NEEDS REVIEW' and all('NO CHECKER' in o['why'][0] for o in r['obligations'] if o['kind'] == 'lens') and any(o['kind'] == 'lens' for o in r['obligations']), [o['id'] for o in r['obligations'] if o['state'] == 'MISSING'])

# ---- waivers

FULL = {(o['rule'], o['entity']): o for o in OB.generate(A, TEST)['obligations']}


def waiver(who='test-director', **over):
    return signed_waiver(A, who, **dict(dict(id='w', type='hold', entity='ada', rule='T-character', unit='sample', units=[[20, 24]], reason='she freezes when the gull screams outside', artifact='movement'), **over))


def picture(frame, state, front=(), **bound):
    """what plan and camera say of one finger on one frame: the record of that frame with this one finger changed"""
    r = copy.deepcopy(next(r for r in A['parts'] if r['frame'] == frame))
    next(q for q in r['expected']['parts'] if q['id'] == 'kit-Lindex3').update(state=state, occluded_by=list(front))
    r['bound_to'].update(bound)
    return r


def with_records(parts, p=None):
    p = p or A
    return dict(p, parts=[r for r in p['parts'] if r['frame'] not in {q['frame'] for q in parts}] + list(parts))


def with_waiver(findings, *w, parts=(), p=None, reg=TEST):
    p = with_records(parts, p)
    return run(dict(p, waivers=p['waivers'] + list(w)), findings, reg)


r = with_waiver(gap, waiver())
o = row(r, 'T-character', 'ada')
report('WVR-P1', 'control: an intentional hold on exactly the samples nobody measured is accepted, and shown as excused, not as measured', r['verdict'] == 'PASS' and (o['judged'], o['excused']) == (44, 5), f"{r['verdict']}; {o['judged']} judged, {o['excused']} excused")
hidden = change(FA, 'P-finger', 'kit/Lindex3', lambda f: cut(f, [[0, 6], [18, 24]]))
occ = dict(type='occlusion', entity='kit/Lindex3', rule='P-finger', unit='frame', units=[[6, 18]], occluded_by='ada', reason='his left hand is behind her coat here')
behind = [picture(n, 'occluded', ['ada']) for n in range(6, 18)]
r0, r = with_waiver(hidden, parts=behind), with_waiver(hidden, waiver(**occ), parts=behind)
report('WVR-P2', 'control: a finger hidden behind somebody named, as the picture records of those frames say too, is accepted; without the waiver it is missing', r0['verdict'] == 'NEEDS REVIEW' and r['verdict'] == 'PASS', f"without: {r0['verdict']}; with: {r['verdict']} {r['problems'][:1]}")
r = with_waiver(hidden, waiver(**dict(occ, type='off-camera', reason='his hand leaves the picture on the left')), parts=[picture(n, 'out') for n in range(6, 18)])
report('WVR-P3', 'control: a finger outside the picture, as the camera says', r['verdict'] == 'PASS', f"{r['verdict']} {r['problems'][:1]}")


def refused(id, name, findings, says, *w, parts=()):
    r = with_waiver(findings, *w, parts=parts)
    why = [q['detail'] for q in r['problems'] if q['code'] == 'WAIVER REFUSED']
    report(id, name, r['verdict'] != 'PASS' and any(says in d for d in why), f"{r['verdict']}: {why[:1]}")


refused('WVR-N1', 'a waiver for everybody (*)', gap, 'blanket', waiver(entity='*'))
refused('WVR-N1b', 'a waiver for every rule', gap, 'blanket', waiver(rule='T-*'))
refused('WVR-N1c', 'a waiver for the whole project', gap, 'blanket', waiver(entity='project'))
refused('WVR-N2', 'a waiver with no range', gap, 'no exact range', waiver(units=None))
refused('WVR-N3', 'a waiver that gives no real reason', gap, 'specific', waiver(reason='intentional'))
refused('WVR-N4', 'an occlusion excusing a rule about movement: what is hidden still moves', gap, 'still moves', waiver(type='occlusion', occluded_by='kit'))
refused('WVR-N5', 'an occlusion that names nothing in front', hidden, 'in front', waiver(**dict(occ, occluded_by=None)), parts=behind)
refused('WVR-N5b', 'said to be hidden, and no picture record says so', hidden, 'do not say it is occluded', waiver(**occ))
refused('WVR-N5c', 'said to be hidden, and the camera sees it on one of the frames', hidden, 'do not say it is occluded', waiver(**occ), parts=behind[:-1] + [picture(17, 'visible')])
refused('WVR-N5d', 'hidden behind somebody other than the one named', hidden, 'do not say it is occluded', waiver(**occ), parts=[picture(n, 'occluded', ['netmender']) for n in range(6, 18)])
refused('WVR-N5e', 'the picture records belong to another version of the movement', hidden, 'do not say it is occluded', waiver(**occ), parts=[picture(n, 'occluded', ['ada'], motion=sha('an earlier version')) for n in range(6, 18)])
refused('WVR-N6', 'a type nobody defined', gap, 'type is one of', waiver(type='artistic licence'))
refused('WVR-N7', 'decided on an earlier version of the movement', gap, 'as it is now', waiver(sha256=sha('an earlier version')))
refused('WVR-N7b', 'decided on version 1 of a file whose same bytes are now version 2', gap, 'as it is now', waiver(version=2))
refused('WVR-N12', 'an excuse with a typed name and no signature', gap, 'typed name', {k: v for k, v in dict(waiver(), by='the director').items() if k != 'signed'})
refused('WVR-N12b', 'an excuse signed by somebody who holds no role', gap, 'does not count', waiver('passer-by'))
refused('WVR-N12c', 'an excuse stretched after it was signed', gap, 'does not count', dict(waiver(), units=[[20, 30]]))
refused('WVR-N8', 'a range that runs past what is owed', gap, 'outside', waiver(units=[[20, 400]]))
refused('WVR-N9', 'a hold offered for a joint out of range', gap, 'cannot excuse', waiver(entity='ada/Lknee', rule='T-joint'))
none_ = [f for f in FA if f['entity'] != 'netmender']
refused('WVR-N10', 'one waiver for each rule of one person, together excusing them from everything', none_, 'in pieces', *[waiver(id=f'w{n}', type='hold', entity='netmender', rule=k, unit=FULL[k, 'netmender']['unit'], units=OB.packed(FULL[k, 'netmender']['units'], FULL[k, 'netmender']['unit'])) for n, k in enumerate(('T-character', 'P-character'))])
refused('WVR-N13', 'NOT APPLICABLE for something the project has: a rule for people, and here is one', gap, 'it is not true', waiver(type='not-applicable'))
refused('WVR-N13b', 'NOT APPLICABLE for a contact the movement has', FA, 'it is not true', waiver(type='not-applicable', rule='T-contact', entity='ada/Lhand|kit/Rhand', units=[[2, 5]]))
no_props = signed_waiver(B, plan=dict(OB.generate(B, TEST)), id='w', type='not-applicable', entity='none:prop', rule='NO-RULE', unit='sample', units=[[0, 60]], artifact='plan', reason='there are no props in this story')
r = run(dict(B, waivers=B['waivers'] + [no_props]), FB)
report('WVR-N13c', 'signed: "there are no props", while the plan gives the baker one', r['verdict'] != 'PASS' and any('is not an entity' in q['detail'] for q in r['problems']), r['problems'][:1])
p = boathouse()
p['plan']['beats'].append(dict(id='it starts', about='rain begins to fall on the roof'))
p = say_what_is_absent(seal(p))
r = run(p, answers(p))
report('WVR-N13d', 'signed: "there is no weather", while a beat has rain', r['verdict'] != 'PASS' and any('rain begins' in q['detail'] for q in r['problems']) and row(r, None, 'none:weather')['state'] == 'MISSING', r['problems'][:1])
out = dict(occ, type='off-camera', reason='his hand leaves the picture on the left')
refused('WVR-N14', 'said to be off screen while the camera sees it', hidden, 'do not say it is out', waiver(**out), parts=[picture(n, 'visible') for n in range(6, 18)])
refused('WVR-N14b', 'the camera should not see it, and an observer did', hidden, 'do not say it is out', waiver(**out), parts=[dict(picture(n, 'out'), observed=dict(source='observer', parts=[dict(id='kit-Lindex3', visible=dict(path='m.png', sha256='0'))])) for n in range(6, 18)])
def dies(id, name, p=None, reg=TEST, says='as it is now', w=None, findings=hidden, parts=behind):
    r = with_waiver(findings, w or waiver(**occ), parts=parts, p=p, reg=reg)
    why = [q['detail'] for q in r['problems'] if q['code'] == 'WAIVER REFUSED' and q['about'] == 'w']
    report(id, name, r['verdict'] != 'PASS' and any(says in d for d in why), f"{r['verdict']}: {why[:1]}")


def moved_on(role):
    return dict(A, files=dict(A['files'], **{role: dict(A['files'][role], version=2, fingerprint=sha('another'), sha256=sha('another'))}))


for n, role in enumerate(('camera', 'plan', 'pictures')):
    dies(f'WVR-N16{"abc"[n]}', f'signed, and then the {role} changed', moved_on(role), says=role)
dies('WVR-N16d', 'a hold about the movement, signed, and then the camera changed', moved_on('camera'), says='camera', w=waiver(), findings=gap, parts=())
later = registry([dict(x, version='t-2') if x['id'] == 'P-finger' else x for x in RULES])
dies('WVR-N17', 'signed, and then the rule got a new version', reg=later, says='not the one it was decided under')
edited = registry(RULES)
edited.now['studio/obligations.py'] = sha('the same version number, other code')
dies('WVR-N17b', 'signed, and then the code of the checker changed while its version number did not', reg=edited, says='not the one it was decided under')
dies('WVR-N17c', 'bound to another camera after it was signed', w=(lambda w: dict(w, bound_to=dict(w['bound_to'], camera=dict(w['bound_to']['camera'], id='film'))))(waiver(**occ)), says='camera')
dies('WVR-N17d', 'signed without saying on which camera, plan and movement', w=waiver(**occ, bound_to=None), says='camera')
for n, (name, said) in enumerate([('camera', dict(camera=sha('another camera'))), ('plan', dict(plan=sha('another plan'))), ('camera version', dict(camera=dict(VERSION_OF(A, 'camera'), version=7)))]):
    r = with_waiver(hidden, waiver(**occ), parts=[dict(picture(n_, 'occluded', ['ada'], **said)) for n_ in range(6, 18)])
    report(f'VIS-N1{"abc"[n]}', f'picture records worked out with another {name}: what they say is not known, the excuse does not hold', r['verdict'] == 'NEEDS REVIEW' and {'STALE PICTURE RECORD', 'WAIVER REFUSED'} <= codes(r), r['problems'][:1])
r = with_waiver(hidden, waiver(**occ), parts=[dict(b, held_in='plan') for b in behind])
report('VIS-N2', 'picture records from a file that is not the pictures on record', r['verdict'] == 'NEEDS REVIEW' and 'BAD PICTURE RECORD' in codes(r), r['problems'][:1])
for id, name, pair in (('VIS-N3', 'one frame described twice, seen first and hidden after', [picture(9, 'visible')] + behind), ('VIS-N3b', 'the other way round', behind + [picture(9, 'visible')]), ('VIS-N3c', 'twice the same', behind + [picture(9, 'occluded', ['ada'])])):
    r = with_waiver(hidden, waiver(**occ), parts=pair)
    report(id, name + ': neither replaces the other', r['verdict'] == 'NEEDS REVIEW' and {'DUPLICATE PICTURE RECORD', 'WAIVER REFUSED'} <= codes(r), [q['detail'] for q in r['problems']][:1])
r = run(dict(A, parts=[q for q in A['parts'] if q['frame'] != 5]), FA)
report('VIS-N4', 'every finger measured on every frame, and for one frame nobody knows whether they can be seen', r['verdict'] == 'NEEDS REVIEW' and row(r, 'P-finger', 'kit/Lindex3')['state'] == 'NEEDS REVIEW' and 'whether it can be seen is not known: frames [[5, 6]]' in row(r, 'P-finger', 'kit/Lindex3')['why'], row(r, 'P-finger', 'kit/Lindex3')['why'])
r = run(with_records([picture(5, 'hard to say')]), FA)
report('VIS-N4b', 'a state that is not one of the four is not known either', r['verdict'] == 'NEEDS REVIEW' and row(r, 'P-finger', 'kit/Lindex3')['state'] == 'NEEDS REVIEW', row(r, 'P-finger', 'kit/Lindex3')['why'])
r = run(with_records(behind), FA)
report('VIS-N5', 'a finger called measured on frames where it is hidden', r['verdict'] == 'NEEDS REVIEW' and 'called measured while it cannot be seen: frames [[6, 18]]' in row(r, 'P-finger', 'kit/Lindex3')['why'], row(r, 'P-finger', 'kit/Lindex3')['why'])
less_of_him = change(FA, 'P-character', 'kit', lambda f: cut(f, [[0, 6], [18, 24]]))
r = with_waiver(less_of_him, waiver(**dict(occ, entity='kit', rule='P-character')), parts=behind)
report('VIS-N6', 'one hidden finger does not hide the whole person', r['verdict'] == 'NEEDS REVIEW' and 'WAIVER REFUSED' in codes(r), [q['detail'] for q in r['problems']][:1])
refused('WVR-N15', 'off screen offered as an excuse for a state', FA, 'cannot excuse', waiver(type='off-camera', entity='kit/physical-state', rule='T-physical-state'))
refused('WVR-N15b', 'style offered as an excuse for a state', FA, 'cannot excuse', waiver(type='stylization', entity='kit/narrative-state', rule='T-narrative-state'))
bare = change(FA, 'T-costume', 'ada/costume', lambda f: [])
r0, r = run(A, bare), with_waiver(bare, waiver(type='not-applicable', entity='ada/costume', rule='T-costume', units=[[0, 48]], reason='she is a bare wooden figure without any clothes'), waiver(id='w2', type='not-applicable', entity='ada/costume', rule='P-costume', unit='frame', units=[[0, 24]], reason='she is a bare wooden figure without any clothes'))
report('WVR-P4', 'control: NOT APPLICABLE for something only assumed, that the plan does not list', r0['verdict'] == 'NEEDS REVIEW' and row(r, 'T-costume', 'ada/costume')['state'] == 'EXCUSED' and r['verdict'] == 'PASS', f"{r['verdict']} {r['problems'][:1]}")
r = with_waiver(FA + [dict(rule='T-character', entity='ada', verdict='FAIL', observed='her foot leaves the floor')], waiver())
report('WVR-N11', 'a waiver never excuses a failure', r['verdict'] == 'FAIL', r['verdict'])

# ---- the registry

real = REG.Registry(receipts=[])                      # no receipts: what the code alone shows
s = real.summary()['legacy']
one = lambda **over: registry([stand_in('T-x', 'prop', **over)]).findings
report('REG-P1', 'control: a rule with a checker, a control, a fault and a route has no finding', not one(), one())
for id, name, code, over in [('REG-N1', 'no control', 'NO CONTROL', dict(controls=[])), ('REG-N2', 'no fault case', 'NO FAULT', dict(faults=[])), ('REG-N3', 'a test that does not exist', 'NO FAULT', dict(faults=['m0:PHY-9999'])),
                             ('REG-N4', 'no checker', 'NO CHECKER', dict(checker='')), ('REG-N5', 'a checker that does not exist', 'NO CHECKER', dict(checker='gates/movement.py:levitate')),
                             ('REG-N6', 'a checker nothing calls', 'NOT WIRED', dict(checker='studio/obligations.py:reconcile')), ('REG-N7', 'a kind nobody knows', 'UNKNOWN KIND', dict(applies_to=['telepathy'])),
                             ('REG-N8', 'no version', 'NO VERSION', dict(version=None))]:
    got = {f['code'] for f in one(**over)}
    report(id, f'a rule with {name} is a blocking finding', code in got and got <= {code, 'NOT WIRED'}, sorted(got))      # what does not exist cannot be called either
two = registry([stand_in('T-x', 'prop'), stand_in('T-x', 'prop', purpose='something else')])
report('REG-N9', 'one id for two rules', 'DUPLICATE ID' in {f['code'] for f in two.findings}, two.findings[0]['observed'])
report('REG-N10', 'an empty registry is a finding', bool(registry([]).findings))
report('REG-01', 'INT-01 of the contact gate and INT-01 of source intake are two rules; a bare INT-01 is settled by the gate that said it, or not at all',
       {'contact/INT-01', 'intake/INT-01'} <= set(real.by_id) and real.qualify('INT-01', 'contact') == 'contact/INT-01' and real.qualify('INT-01') is None)
gone = lambda i: ' '.join(real.gaps.get(i, []))
report('REG-02', 'wiring is read from actual code: legacy air and sequence routes remain unwired; panel coverage and contact wrench are now reached by their exact current routes, as are the delivered-file, movement, camera, joint and world gates',
       all('NOT WIRED' in gone(i) for i in ('air/AIR-01','sequence/SEQ-01')) and 'plan/coverage' in REG.wired(real.by_id['coverage/COV-01'],real.wires) and 'motion/support' in REG.wired(real.by_id['kernels/CONTACT-WRENCH'],real.wires) and not any('NOT WIRED' in gone(i) for i in ('coverage/COV-01','kernels/CONTACT-WRENCH','timeline/TL-01','timeline/TL-04','movement/MOV-02','movement/MOV-09','camera/CAM-smooth','joints/JNT','world/WORLD-scale')), f'{s}')
wrong_gate = {(n, g): real.qualify(n, g) for n, g in [('INT-01', 'camera'), ('contact/INT-01', 'intake'), ('intake/INT-01', 'contact'), ('MOV-02', 'camera'), ('RND-01', 'soundtrack'), ('RND-01','camera'),('RND-16','soundtrack'),('RND-01','narration')]}
right_gate = {(n, g): real.qualify(n, g) for n, g in [('INT-01', 'intake'), ('contact/INT-01', 'contact'), ('MOV-02', 'movement'), ('RND-01', 'rendered'),('RND-01','optical-rnd'),('RND-16','rendered')]}
report('REG-01b', 'a rule reported by a gate it does not belong to is not that rule: neither under its bare name nor spelled out in full, nor when only one rule has the name', not any(wrong_gate.values()) and all(right_gate.values()), {**wrong_gate, **right_gate})
r = run(A, change(FA, 'T-character', 'ada', lambda f: f.update(gate='camera')))
report('REG-01c', 'a perfect finding handed in by the wrong gate: not counted, and reported', r['verdict'] == 'NEEDS REVIEW' and 'UNKNOWN RULE' in codes(r) and row(r, 'T-character', 'ada')['state'] == 'MISSING', r['problems'][:1])
r = run(A, FA, registry(RULES, extra=[REG.finding('UNREADABLE', 'gates/broken.py', 'can be read', 'ImportError: no module')]))
report('REG-07', 'a gate module that cannot be imported: nobody knows which rules are missing, so nothing passes, however good the rest is', r['verdict'] == 'NEEDS REVIEW' and codes(r) == {'REGISTRY FAULT'} and r['counts']['MISSING'] == 0, r['problems'][:1])
r = run(A, FA, registry(RULES + [stand_in('T-prop', 'telepathy')]))
report('REG-07b', 'one id for two rules is a fault of the whole registry too', r['verdict'] == 'NEEDS REVIEW' and 'REGISTRY FAULT' in codes(r), r['problems'][:1])

# receipts: that a test ran, on this code


def receipts(id, name, says, **over):
    r = dict(RAN[0], **over)
    got = registry(RULES, [r] if r['format'] else []).gaps.get('T-character', [])
    report(id, name, bool(got) and all(g.startswith('NOT RUN') for g in got) and says in ' '.join(got), got)


receipts('REG-11', 'the tests are written in the suite, and nothing shows that they ever ran', 'has no receipt', format=None)
receipts('REG-11b', 'the suite, or something it uses, changed after it ran', 'has changed since it ran', suite_digest=sha('older'))
receipts('REG-11c', 'the checker, or something it uses, changed after the suite ran, and its version number did not', 'studio/obligations.py, or something it uses', checkers={'studio/obligations.py': sha('older')})
receipts('REG-11d', 'the suite ran and stopped before that test', 'has no such test', ran=[dict(test='PHY-00', state='ok')])
receipts('REG-11e', 'the test ran and failed', 'it ended FAIL', ran=[dict(test='PHY-00', state='ok'), dict(test='PHY-01', state='FAIL')])
receipts('REG-11f', 'the test was skipped', 'it ended SKIP', ran=[dict(test='PHY-00', state='SKIP'), dict(test='PHY-01', state='ok')])
r = run(A, FA, registry(RULES, []))
report('REG-12', 'every checker reached, every finding perfect, and no receipt for any test: nothing is met', r['verdict'] == 'NEEDS REVIEW' and r['counts']['MET'] == 0, r['counts'])
with tempfile.TemporaryDirectory() as t:
    t = Path(t).resolve()
    [(t / d).mkdir() for d in ('gates', 'regress')]
    (t / 'gates/limit.py').write_text('MOST = 3\n')
    (t / 'gates/tall.py').write_text("import json\nimport limit\nRULES = 'data.json'\ndef look(x): return x <= limit.MOST\n")
    (t / 'gates/data.json').write_text('{}')
    (t / 'regress/s.py').write_text("import sys; sys.path.insert(0, 'gates')\nimport tall\nprint('ok   A-1  short is fine' if tall.look(2) else 'FAIL A-1  short is fine')\nprint('ok   A-2  tall is caught' if not tall.look(4) else 'FAIL A-2  tall is caught')\nNEVER = 'A-3'\n")
    asked, tall = dict(root=t, suites=dict(s='regress/s.py')), dict(checker='gates/tall.py:look')
    went = REG.run_suites(folder=t / 'receipts', checkers=['gates/tall.py'], **asked)
    shown = lambda ref: REG.not_run(ref, tall, REG.read_receipts(t / 'receipts'), REG.Digests(t), asked['suites'])
    first = [shown('s:A-1'), shown('s:A-2')]
    never = shown('s:A-3')
    (t / 'gates/data.json').write_text('{"most": 9}')
    data = shown('s:A-1')
    (t / 'gates/data.json').write_text('{}')
    (t / 'gates/limit.py').write_text('MOST = 9\n')
    changed = shown('s:A-1')
    REG.run_suites(folder=t / 'receipts', checkers=['gates/tall.py'], **asked)
    report('REG-13', 'a suite is really run and leaves a receipt; a test that is only in its source is not run; a change two imports away, or in a data file, ends the receipt; run again, the fault shows',
           first == ['', ''] and 'no such test' in never and 'changed' in data and 'changed' in changed and shown('s:A-1') == '' and 'FAIL' in shown('s:A-2'), [went, never, changed, shown('s:A-2')])
import gateset
routes = copy.copy(gateset.ROUTES)
routes['bake'] = {k: v for k, v in gateset.ROUTES['bake'].items() if k != 'movement'}
w = REG.wiring(routes=routes)
report('REG-03', 'take the movement gate out of the routes and its rules are no longer wired', not REG.wired(real.by_id['movement/MOV-02'], w) and REG.wired(real.by_id['blocking/BLK-02'], w))
pol = copy.deepcopy(gateset.CK.POLICY)
pol['gates']['bake']['movement'] = 'not-built'
report('REG-04', 'the policy says a gate is not built: a route alone does not make it wired', not REG.wired(real.by_id['movement/MOV-02'], REG.wiring(policy=pol)))
# A route moving or being repaired elsewhere must not turn this into an
# accidental test of an unrelated production code path. Its wiring universe
# consists only of the stand-in rules; the legacy timeline checker is omitted.
legacy_rule = dict(real.by_id['timeline/TL-04'], applies_to=['export'])
unwired = REG.Registry([legacy_rule] + [x for x in RULES if x['id'] != 'T-export'], dict(WIRES), RAN)
NOW = REG.stated_version('gates/timeline.py')
legacy = next(x for x in answers(A, unwired) if x['rule'] == legacy_rule['id'])
legacy.update(rule=legacy_rule['emits'])
legacy['evidence'].update(checker='gates/timeline.py', checker_version=NOW)
artifact=legacy['evidence']['artifact']
legacy['key'] = OB.finding_key(legacy['rule'], legacy['entity'], 'all', artifact,
                                *[A['files'][artifact][k] for k in ('version', 'fingerprint', 'sha256')], NOW, NOW)
f = [x for x in FA if x['rule'] != 'T-export'] + [legacy]
r = run(A, f, unwired)
o = row(r, 'timeline/TL-04', legacy['entity'])
report('REG-05', 'a legacy rule nothing calls: even with a perfect finding for it, what it covers is not passed', r['verdict'] == 'NEEDS REVIEW' and o['state'] == 'NEEDS REVIEW' and 'NOT WIRED' in '; '.join(o['why']), o['why'])
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    (t / 'gates').mkdir()
    (t / 'gates/good.py').write_text("VERSION='g-1'\nREGISTRY=[dict(id='NEW-01',applies_to=['prop'])]\ndef look(x):\n    return dict(rule='NEW-01')\n")
    (t / 'gates/broken.py').write_text("REGISTRY=[1/0]\n")
    rows, bad = REG.collect(t)
    new = [x for x in rows if not x['legacy']]
    report('REG-06', 'a gate module that exports REGISTRY is found; one that cannot be read is a finding, not skipped', [x['id'] for x in new] == ['NEW-01'] and [b['code'] for b in bad] == ['UNREADABLE'] and bad[0]['entity'] == 'gates/broken.py', bad[0]['observed'] if bad else 'nothing')

# Absolute package imports work even when registry is launched as a script
# from a different working directory; malformed actual declarations still fail.
with tempfile.TemporaryDirectory() as t:
    t=Path(t);(t/'gates').mkdir();(t/'bridge_fixture_pkg').mkdir()
    (t/'bridge_fixture_pkg'/'__init__.py').write_text("ROW={'id':'REG-PACKAGE','applies_to':['asset']}\n")
    (t/'gates'/'package_gate.py').write_text("from bridge_fixture_pkg import ROW\nREGISTRY=[ROW]\n")
    (t/'gates'/'invalid_gate.py').write_text("REGISTRY='not a rule table'\n")
    rows,bad=REG.collect(t)
    report('REG-07','package-root imports register real rules; a malformed declaration remains a fault',
           any(r['id']=='REG-PACKAGE' for r in rows) and [(b['entity'],b['code']) for b in bad]==[('gates/invalid_gate.py','UNREADABLE')],
           [(b['entity'],b['code']) for b in bad])

# ---- the runner, exactly as it is shipped

import run as RUNNER
from manifest import Manifest
POL = gateset.CK.POLICY
COPY = ['{py}', '-c', 'import sys,shutil; shutil.copyfile(sys.argv[1],sys.argv[2])']


MARK = "import sys, json; json.dump(dict(json.load(open(sys.argv[1])), format='camera-1'), open(sys.argv[2], 'w'))"      # the camera is made from what is given and says what it is


def write_project(t, plan_on_record=True, coverage_on_record=True):
    """a film six stages deep. Everything after the plan is a diagnostic draft, except the last: the grey movement goes through two more hands before `last` uses it"""
    src = boathouse()
    for name, data in dict(story=src['story'][0], reading=src['story'][1], motion=src['movement'], camera=dict(samples={}), coverage=dict(export=src['export'])).items():
        (t / f'{name}.json').write_text(json.dumps(data))
    (t / 'plan.py').write_text('\n'.join(f'{k.upper()} = {v!r}' for k, v in src['plan'].items()))
    copied = lambda id, needs, source, path, kind, **k: dict(id=id, needs=needs, run=COPY + [source, '{stage}/' + path], makes=[dict(id=id, kind=kind, path=path)], **k)
    stages = [dict(id='told', files=[str(t / f'{n}.json') for n in ('story', 'reading')], kind='data'), dict(id='written', files=[str(t / 'plan.py')]), dict(id='given', files=[str(t / f'{n}.json') for n in ('motion', 'camera')], kind='data')]
    if coverage_on_record:
        stages.append(dict(id='owed', files=[str(t / 'coverage.json')], kind='coverage' if 'coverage' in POL.get('given', []) else 'data'))
    if plan_on_record:
        stages.append(copied('plan', ['told', 'written'], str(t / 'plan.py'), 'plan.py', 'plan'))
    stages += [dict(copied('camera', ['plan' if plan_on_record else 'told', 'given'], str(t / 'camera.json'), 'camera.json', 'data', diagnostic=True), run=['{py}', '-c', MARK, str(t / 'camera.json'), '{stage}/camera.json']), copied('bake', ['plan' if plan_on_record else 'told', 'given'], str(t / 'motion.json'), 'bake.json', 'bake', diagnostic=True), copied('one', ['bake'], '{out}/bake.json', 'one.json', 'data', diagnostic=True),
               copied('two', ['one'], '{out}/one.json', 'two.json', 'data', diagnostic=True), copied('last', ['two'], '{out}/two.json', 'last.json', 'data')]
    project = dict(name='boathouse', source=dict(origin='made up'), plan=str(t / 'plan.py'), coverage=str(t / 'coverage.json'), stages=stages)
    (t / 'p.json').write_text(json.dumps(project))
    return project


def draw(pack):
    """pictures and film beside a record that stops at the movement, so that a complete project can be tried"""
    for role in ('pictures', 'film'):
        pack['files'][role] = dict(file(role, ROLES[role]), made_from={i: f['version'] for i, f in pack['files'].items()})
        pack['artifacts'][role] = role
    pack['parts'] = [dict(r, bound_to={k: pack['files'][pack['artifacts'][role]]['sha256'] for k, role in (('motion', 'movement'), ('camera', 'camera'), ('plan', 'plan'))}) for r in in_view(dict(boathouse(), files=pack['files']))]
    pack.pop('found', None)
    pack['assets'] = []
    return pack


with tempfile.TemporaryDirectory() as t:
    t = Path(t).resolve()
    project = write_project(t)
    went = subprocess.run([sys.executable, str(R / 'studio/run.py'), str(t / 'p.json'), '--out', str(t / 'shipped')], capture_output=True, text=True)
    said = json.loads((t / 'shipped/gate-report.json').read_text())
    last = next(x for x in said['stages'] if x['stage'] == 'last')
    owing = [q for q in said['release']['problems'] if q['code'].startswith('COVERAGE')]
    report('RUN-S1', 'python3 studio/run.py, untouched: four stages after the movement, the stage that is no draft is blocked by what is owed on the movement', last['state'] == 'BLOCKED' and any(w.startswith('COVERAGE') and '[movement/' in w for w in last['why']), f"exit {went.returncode}; {last['state']}: {last['why'][:3]}")
    report('RUN-S2', 'and so is the release', went.returncode == 1 and len(owing) > 20, f'{len(owing)} coverage lines on the report')

    rep, code = RUNNER.run(t / 'p.json', t / 'out', quiet=True)
    m = Manifest(t / 'out/manifest.json', project='boathouse')
    made = {i for i in m.d['artifacts'] if not i.startswith('src:')}
    lines = lambda inputs, reg=TEST, p=project: OB.run_problems(m, p, R, POL, inputs=inputs, registry=reg)[0]
    owe = {i: {(q['code'], q['gate'], q['artifact']) for q in lines([i])} for i in ('bake', 'one', 'two')}
    rules = {g for _, g, _ in owe['two']}
    report('RUN-A1', 'the boundary of a stage that takes the movement, and of one that takes a file made from a file made from it, hold back exactly the same: samples, and whole items such as a beat or a cut',
           {'bake', 'one', 'two'} <= made and owe['bake'] - {q for q in owe['bake'] if q[2] == 'bake'} <= owe['two'] and {'T-character', 'T-joint', 'T-beat', 'T-cut', 'T-support', 'T-action'} <= rules, f"{len(owe['bake'])}, {len(owe['one'])}, {len(owe['two'])} lines")
    report('RUN-A2', 'what can only be judged on pictures is not asked before there are any, and is asked at the end', not {'P-character', 'T-frame', 'T-export'} & rules and {'P-character', 'T-frame', 'T-export'} <= {q['gate'] for q in lines(None)}, sorted(rules)[:5])
    early = lines([i for i in m.d['artifacts'] if i.endswith(('story.json', 'reading.json'))])
    report('RUN-A3', 'control: with only the story in hand nothing later is asked, so a film can be begun', early == [], early[:3])
    fault = lines([i for i in m.d['artifacts'] if i.endswith('plan.py') and i.startswith('src:')], registry(RULES, extra=[REG.finding('UNREADABLE', 'gates/broken.py', 'can be read', 'ImportError')]))
    report('RUN-A4', 'a gate module that cannot be read stops every stage, the first one too', [q['code'] for q in fault] == ['COVERAGE REGISTRY FAULT'], fault)
    whole = OB.pack_from_run(m, project, R)
    report('RUN-B1', 'plan, movement, camera, story and coverage file all come from the record, with their versions', whole['found'] == [] and whole['artifacts']['plan'] == 'plan' and whole['files']['plan']['version'] == 1 and len(whole['story']) == 2 and whole['export']['id'] == 'cut-1' and not OB.check_files(whole, []) .get('film'), whole['artifacts'])
    pack = say_what_is_absent(draw(whole))
    good = answers(pack)
    r1 = run(pack, good)
    r2 = run(pack, [f for f in good if (f['rule'], f['entity']) != ('T-support', 'netmender|support')])
    report('RUN-P1', "control: the runner's own record, with pictures and every obligation measured, passes; leave out one person's support and it does not", r1['verdict'] == 'PASS' and r2['verdict'] == 'NEEDS REVIEW' and r2['counts']['MISSING'] == 1, f"{r1['verdict']} {r1['counts']} {r1['problems'][:1]}; then {r2['verdict']}")

    # a verdict typed into the record, and one this process found
    line = copy.deepcopy({k: v for k, v in next(f for f in good if (f['rule'], f['entity']) == ('T-character', 'ada')).items() if k != 'gate'})
    # This stand-in exercises the current witness contract, including the
    # exact checker dependency closure, without claiming a production gate ran.
    import observer
    line['evidence']['checker_sha256'] = observer.code_of(R / 'studio/obligations.py')
    m.record('bake', 'timeline', 'PASS', [line], rule_version=POL['gates']['bake']['timeline'])
    bare = registry([dict(x, gate='timeline') for x in RULES])
    typed = [f for f in OB.findings_from_run(m, POL) if f['rule'] == 'T-character']
    ran = [f for f in OB.findings_from_run(m, POL, lambda i, v, fp, gate, rv: 'PASS' if gate == 'timeline' else None) if f['rule'] == 'T-character']
    a, b = (row(run(pack, x, bare), 'T-character', 'ada') for x in (typed, ran))
    report('RUN-C1', 'a pass typed into the record counts for nothing: this process did not run that check. The same line counts when it did', a['state'] == 'MISSING' and 'did not run that check' in a['why'][0] and b['state'] == 'MET', a['why'])
    bad = copy.deepcopy(ran)
    bad[0]['evidence']['checker_sha256'] = sha('changed checker')
    o = row(run(pack,bad,bare),'T-character','ada')
    report('RUN-C2','even a witnessed record with a different checker closure cannot count',o['state']=='MISSING' and 'checker code/dependency digest' in '; '.join(o['why']),o['why'])

    lives, text = [], (t / 'motion.json').read_text()
    for now in (text, text.replace('gull', 'crow') + ' ', text):          # made, changed, and put back as it was
        (t / 'motion.json').write_text(now)
        RUNNER.run(t / 'p.json', t / 'out3', quiet=True)
        lives.append(draw(OB.pack_from_run(Manifest(t / 'out3/manifest.json', project='boathouse'), project, R)))
    first = answers(lives[0])
    a, b = (row(run(q, first), 'T-character', 'ada') for q in (lives[0], lives[2]))
    report('RUN-N6', 'the movement is changed, then put back byte for byte, each time through the runner. What was found the first time held then and does not hold now',
           a['state'] == 'MET' and b['state'] == 'MISSING' and lives[0]['files']['bake']['sha256'] == lives[2]['files']['bake']['sha256'] and lives[2]['files']['bake']['version'] == 3, b['why'])
    f = m.file('bake')
    f.chmod(0o644)
    f.write_text(f.read_text() + ' ')
    r3 = run(dict(draw(OB.pack_from_run(m, project, R)), waivers=pack['waivers']), good)
    report('RUN-N3', 'the movement file is touched after it was judged: the bytes on disk are read again', r3['verdict'] == 'NEEDS REVIEW' and 'NOT CURRENT' in codes(r3) and row(r3, 'T-character', 'ada')['state'] == 'MISSING' and 'STALE' in ' '.join(row(r3, 'T-character', 'ada')['why']), row(r3, 'T-character', 'ada')['why'])
    m.d['artifacts']['bake2'] = dict(m.d['artifacts']['bake'], id='bake2')
    two = OB.pack_from_run(m, project, R)
    report('RUN-N5', 'two movements in one project: which one is the film is not known', any(q['code'] == 'MORE THAN ONE' for q in two['found']) and 'movement' not in two, two['found'][:1])
    broken = OB.run_problems(m, dict(project, coverage=7), R, POL, inputs=['bake'], registry=TEST)[0]
    report('RUN-N4', 'if what is owed cannot be worked out, that blocks too', len(broken) == 1 and broken[0]['code'] == 'COVERAGE', broken)

with tempfile.TemporaryDirectory() as t:
    t = Path(t).resolve()
    project = write_project(t, plan_on_record=False, coverage_on_record=False)
    RUNNER.run(t / 'p.json', t / 'out', quiet=True)
    m = Manifest(t / 'out/manifest.json', project='boathouse')
    side = OB.pack_from_run(m, project, R)
    got = [(q['code'], q['artifact']) for q in OB.run_problems(m, project, R, POL, inputs=['two'], registry=TEST)[0]]
    report('RUN-B2', 'a plan and a coverage file that are only lying there: both are named as not on record, and neither is read', [('NOT ON RECORD', 'plan'), ('NOT ON RECORD', 'coverage')] == [(q['code'], q['about']) for q in side['found']] and not side.get('plan') and not side.get('export')
           and {('COVERAGE NOT ON RECORD', 'plan'), ('COVERAGE NOT ON RECORD', 'coverage')} <= set(got), got[:4])
    project = write_project(t)
    RUNNER.run(t / 'p.json', t / 'out2', quiet=True)
    (t / 'plan.py').write_text((t / 'plan.py').read_text() + '\n')
    side = OB.pack_from_run(Manifest(t / 'out2/manifest.json', project='boathouse'), project, R)
    report('RUN-B3', 'the plan the gates read is edited after it went on record', ('NOT ON RECORD', 'plan') in [(q['code'], q['about']) for q in side['found']], side['found'][:1])

bad = [o for o in OUT if o['state'] == 'FAIL']
if DEST:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    json.dump(dict(total=len(OUT), passed=len(OUT) - len(bad), tests=OUT), open(DEST, 'w'), indent=1)
print(f"\nF1 suite: {len(OUT) - len(bad)} of {len(OUT)} passed" + ('; FAILED: ' + ', '.join(o['id'] for o in bad) if bad else ''))
sys.exit(1 if bad else 0)
