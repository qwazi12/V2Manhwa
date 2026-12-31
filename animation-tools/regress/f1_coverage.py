"""F1 suite: everything a project holds must be shown to have been checked.   python3 regress/f1_coverage.py [REPORT.json]
Two made-up projects that share nothing: three people in a boathouse, and one baker with a cat (another species). Nothing is drawn.
The rules used for passing controls are a stand-in registry (one rule for each kind, two for some): most real rules are not wired yet, so no
honest project can pass with the real one. The last section uses the real registry and the real runner."""
import copy, hashlib, json, sys, tempfile, types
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
TEST = REG.Registry(RULES, WIRES)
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


def file(word, version=1):
    return dict(version=version, fingerprint=sha('print of ' + word), sha256=sha(word))


def seal(p):
    p['files'] = {k: file(json.dumps(p[k], sort_keys=True)) for k in ('plan', 'movement') if k in p}
    p['artifacts'] = {k: k for k in p['files']}
    p['files']['pictures'] = file('pictures of ' + p['name'])
    return p


def signed_waiver(p, who='test-director', **w):
    return OB.sign(dict(w, **dict(p['files'][w['artifact']], **{k: w[k] for k in ('version', 'fingerprint', 'sha256') if k in w})), 'excuse', p['name'], PEOPLE[who])


def say_what_is_absent(p, reg=TEST):
    """a signed NOT APPLICABLE for every kind the project does not have, each with its own reason"""
    plan = OB.generate(p, reg)
    p['waivers'] = p.get('waivers', []) + [signed_waiver(p, id='no-' + o['kind'], type='not-applicable', entity=o['entity'], rule='NO-RULE', unit=o['unit'], units=OB.packed(o['units'], o['unit']), artifact='plan',
                                                         reason=f"this small story shows no {o['kind']} anywhere") for o in plan['obligations'] if o['entity'].startswith('none:')]
    return p


def boathouse():
    ada = old = [(0, 48, 'present', '')]
    kit = [(0, 23, 'present', ''), (24, 48, 'present', '')]
    hold = dict(id='rope', a=dict(actor='ada', part='Lhand'), b=dict(actor='kit', part='Rhand'), mode='grip', i=dict(approach=2, acquire=6, hold=[7, 18], release=20))
    return seal(dict(name='boathouse', movement=movement(48, 49, dict(ada=ada, kit=kit, netmender=old), [hold]), export=dict(id='cut-1', fps=24, frames=24),
                     plan=dict(shots=[dict(id='b1', t=[0, .5]), dict(id='b2', t=[.5, 1.0])], cast=[dict(id='ada'), dict(id='kit'), dict(id='netmender', role='background')],
                               beats=[dict(id='the rope is passed')], events=[dict(id='a gull screams', t=[.25, .4])])))


def bakery():
    return seal(dict(name='bakery', movement=movement(60, 61, dict(baker=[(0, 60, 'present', '')], cat=[(0, 19, 'absent', 'the cat is still asleep upstairs'), (20, 60, 'present', '')])), export=dict(id='loaf', fps=30, frames=30),
                     plan=dict(shots=[dict(id='k1', t=[0, 1.0])], cast=[dict(id='baker', props=['peel']), dict(id='cat', species='cat', joints=['pelvis', 'tail3'], parts=['tail', 'Lforepaw'])],
                               dialogue=[dict(id='line 1', t=[.1, .6])]), sound=[dict(id='oven door', kind='sfx', t=[.2, .3])]))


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
            art = o['artifact'] or 'pictures'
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
evidence('COV-N5', 'as many units as are owed, but not the ones owed (another clock)', change(FA, 'T-reaction', 'ada|a gull screams', lambda f: cut(f, [[20, 27]])), 'T-reaction', 'ada|a gull screams', 'NEEDS REVIEW', 'extra samples, not owed: [[20, 27]]')
evidence('COV-N5b', 'everything owed and some that is not', change(FA, 'T-reaction', 'ada|a gull screams', lambda f: cut(f, [[12, 21]])), 'T-reaction', 'ada|a gull screams', 'NEEDS REVIEW', 'extra samples')
evidence('COV-N6', 'the movement changed after it was judged', change(FB, 'T-character', 'baker', lambda f: [variant(f, 'all', B, evidence=dict(sha256=sha('an earlier version')))]), 'T-character', 'baker', 'MISSING', 'STALE: movement has changed', B)
evidence('COV-N7', 'a stand-in offered as a pass', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(kind='proxy'))]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'evidence is proxy')
evidence('COV-N7b', 'the plan\'s own word offered as a pass', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(kind='declared'))]), 'T-joint', 'kit/Lknee', 'NEEDS REVIEW', 'evidence is declared')
evidence('COV-N8', 'judged by an earlier version of the checker', change(FA, 'T-joint', 'kit/Lknee', lambda f: [variant(f, 'all', evidence=dict(checker_version='t-0'))]), 'T-joint', 'kit/Lknee', 'MISSING', "STALE: made by checker version 't-0'")
KNEE = next(f for f in FA if (f['rule'], f['entity']) == ('T-joint', 'kit/Lknee'))


def review(who='test-director', edit=None, project=None, **e):
    """a person's review of the knee in place of the measurement; edit is done after it was signed"""
    f = variant(KNEE, 'a look', evidence=dict(dict(kind='reviewed', checker=None, checker_version=None, reviewer=who), **e))
    f = OB.sign(f, 'review', project or A['name'], PEOPLE[who])
    if edit:
        edit(f)
    return change(FA, 'T-joint', 'kit/Lknee', lambda _: [f])


r = run(A, review())
report('COV-P3', 'control: a signed review of this very file and these very units counts', r['verdict'] == 'PASS', f"{r['verdict']} {row(r, 'T-joint', 'kit/Lknee')['why']}")
for id, name, f, says in [('COV-N9', 'a signed review of another version of the file', review(sha256=sha('an earlier version')), 'STALE'),
                          ('COV-N10', 'a review with a typed name and no signature', review(edit=lambda f: f.pop('signed')), 'a typed name is not a decision'),
                          ('COV-N10b', 'a review signed by somebody who holds no role', review('passer-by'), 'does not count'),
                          ('COV-N10c', 'a review whose units were widened after it was signed', review(edit=lambda f: f.update(units=[[0, 48], 48])), 'does not count'),
                          ('COV-N10d', 'a review signed for another project', review(project='bakery'), 'does not count')]:
    evidence(id, name, f, 'T-joint', 'kit/Lknee', 'MISSING', says)
moved = copy.deepcopy(next(f for f in review() if f['entity'] == 'kit/Lknee'))
moved['entity'] = 'kit/Rknee'
mark(moved, A, 'a look')
evidence('COV-N10e', 'a signed review of one knee copied to the other', change(FA, 'T-joint', 'kit/Rknee', lambda _: [moved]), 'T-joint', 'kit/Rknee', 'MISSING', 'does not count')
_, OTHER = keys.make(Path(KEYS.name) / 'other', {'test-director': 'reviewer'})         # somebody else's key under the same name
PEOPLE['impostor'] = OTHER['test-director']
evidence('COV-N10f', "a review signed under an enrolled name with a key that is not that person's", review('impostor'), 'T-joint', 'kit/Lknee', 'MISSING', 'does not count')
evidence('COV-N10g', 'a signed review of the movement, turned into one of another file', review(edit=lambda f: (f['evidence'].update(artifact='pictures', **A['files']['pictures']), mark(f, A, 'a look'))), 'T-joint', 'kit/Lknee', 'MISSING', 'not on movement')
drawn = next(f for f in FA if (f['rule'], f['entity']) == ('P-character', 'ada'))
drawn = OB.sign(variant(drawn, 'a look', evidence=dict(kind='reviewed', checker=None, checker_version=None, reviewer='test-director')), 'review', A['name'], PEOPLE['test-director'])
other = copy.deepcopy(drawn)
other['evidence'].update(artifact='plan', **A['files']['plan'])
mark(other, A, 'a look')
r = run(A, change(FA, 'P-character', 'ada', lambda _: [drawn]))
report('COV-P5', 'control: a signed review of the pictures', r['verdict'] == 'PASS', r['verdict'])
evidence('COV-N10i', 'the same review moved to another file of the project, key and all: only the signature can tell', change(FA, 'P-character', 'ada', lambda _: [other]), 'P-character', 'ada', 'MISSING', 'does not count')
evidence('COV-N10h', 'a signed review whose words were changed afterwards', review(edit=lambda f: f.update(observed='a very fine knee')), 'T-joint', 'kit/Lknee', 'MISSING', 'does not count')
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
less = REG.Registry([x for x in RULES if x['id'] != 'T-lens'], WIRES)
r = run(A, [f for f in FA if f['rule'] != 'T-lens'], less)
report('COV-N21', 'nothing in the registry can judge a lens: it is owed all the same, and blocks', r['verdict'] == 'NEEDS REVIEW' and all('NO CHECKER' in o['why'][0] for o in r['obligations'] if o['kind'] == 'lens') and any(o['kind'] == 'lens' for o in r['obligations']), [o['id'] for o in r['obligations'] if o['state'] == 'MISSING'])

# ---- waivers

FULL = {(o['rule'], o['entity']): o for o in OB.generate(A, TEST)['obligations']}


def waiver(who='test-director', **over):
    return signed_waiver(A, who, **dict(dict(id='w', type='hold', entity='ada', rule='T-character', unit='sample', units=[[20, 24]], reason='she freezes when the gull screams outside', artifact='movement'), **over))


def picture(frame, state, front=(), p=A, motion=None):
    """what plan and camera say of one finger on one frame, as a parts-2 record"""
    return dict(format='parts-2', fps=24, shot='b1', frame=frame, i=frame * 2, bound_to=dict(motion=motion or p['files']['movement']['sha256']),
                expected=dict(source='plan+projection', parts=[dict(id='q1', actor='kit', name='index3', side='L', state=state, occluded_by=list(front))]))


def with_waiver(findings, *w, parts=()):
    return run(dict(A, waivers=A['waivers'] + list(w), parts=list(parts)), findings)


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
no_props = signed_waiver(B, id='w', type='not-applicable', entity='none:prop', rule='NO-RULE', unit='sample', units=[[0, 60]], artifact='plan', reason='there are no props in this story')
r = run(dict(B, waivers=B['waivers'] + [no_props]), FB)
report('WVR-N13c', 'signed: "there are no props", while the plan gives the baker one', r['verdict'] != 'PASS' and any('is not an entity' in q['detail'] for q in r['problems']), r['problems'][:1])
p = boathouse()
p['plan']['beats'].append(dict(id='it starts', about='rain begins to fall on the roof'))
p = say_what_is_absent(seal(p))
r = run(p, answers(p))
report('WVR-N13d', 'signed: "there is no weather", while a beat has rain', r['verdict'] != 'PASS' and any('rain begins' in q['detail'] for q in r['problems']) and row(r, None, 'none:weather')['state'] == 'MISSING', r['problems'][:1])
out = dict(occ, type='off-camera', reason='his hand leaves the picture on the left')
refused('WVR-N14', 'said to be off screen while the camera sees it', hidden, 'do not say it is out', waiver(**out), parts=[picture(n, 'visible') for n in range(6, 18)])
refused('WVR-N14b', 'the camera should not see it, and an observer did', hidden, 'do not say it is out', waiver(**out), parts=[dict(picture(n, 'out'), observed=dict(source='observer', parts=[dict(id='q1', visible=dict(path='m.png', sha256='0'))])) for n in range(6, 18)])
refused('WVR-N15', 'off screen offered as an excuse for a state', FA, 'cannot excuse', waiver(type='off-camera', entity='kit/physical-state', rule='T-physical-state'))
refused('WVR-N15b', 'style offered as an excuse for a state', FA, 'cannot excuse', waiver(type='stylization', entity='kit/narrative-state', rule='T-narrative-state'))
bare = change(FA, 'T-costume', 'ada/costume', lambda f: [])
r0, r = run(A, bare), with_waiver(bare, waiver(type='not-applicable', entity='ada/costume', rule='T-costume', units=[[0, 48]], reason='she is a bare wooden figure without any clothes'), waiver(id='w2', type='not-applicable', entity='ada/costume', rule='P-costume', unit='frame', units=[[0, 24]], reason='she is a bare wooden figure without any clothes'))
report('WVR-P4', 'control: NOT APPLICABLE for something only assumed, that the plan does not list', r0['verdict'] == 'NEEDS REVIEW' and row(r, 'T-costume', 'ada/costume')['state'] == 'EXCUSED' and r['verdict'] == 'PASS', f"{r['verdict']} {r['problems'][:1]}")
r = with_waiver(FA + [dict(rule='T-character', entity='ada', verdict='FAIL', observed='her foot leaves the floor')], waiver())
report('WVR-N11', 'a waiver never excuses a failure', r['verdict'] == 'FAIL', r['verdict'])

# ---- the registry

real = REG.Registry()
s = real.summary()['legacy']
one = lambda **over: REG.Registry([stand_in('T-x', 'prop', **over)], WIRES).findings
report('REG-P1', 'control: a rule with a checker, a control, a fault and a route has no finding', not one(), one())
for id, name, code, over in [('REG-N1', 'no control', 'NO CONTROL', dict(controls=[])), ('REG-N2', 'no fault case', 'NO FAULT', dict(faults=[])), ('REG-N3', 'a test that does not exist', 'NO FAULT', dict(faults=['m0:PHY-9999'])),
                             ('REG-N4', 'no checker', 'NO CHECKER', dict(checker='')), ('REG-N5', 'a checker that does not exist', 'NO CHECKER', dict(checker='gates/movement.py:levitate')),
                             ('REG-N6', 'a checker nothing calls', 'NOT WIRED', dict(checker='studio/obligations.py:reconcile')), ('REG-N7', 'a kind nobody knows', 'UNKNOWN KIND', dict(applies_to=['telepathy'])),
                             ('REG-N8', 'no version', 'NO VERSION', dict(version=None))]:
    got = {f['code'] for f in one(**over)}
    report(id, f'a rule with {name} is a blocking finding', code in got and got <= {code, 'NOT WIRED'}, sorted(got))      # what does not exist cannot be called either
two = REG.Registry([stand_in('T-x', 'prop'), stand_in('T-x', 'prop', purpose='something else')], WIRES)
report('REG-N9', 'one id for two rules', 'DUPLICATE ID' in {f['code'] for f in two.findings}, two.findings[0]['observed'])
report('REG-N10', 'an empty registry is a finding', bool(REG.Registry([], WIRES).findings))
report('REG-01', 'INT-01 of the contact gate and INT-01 of source intake are two rules; a bare INT-01 is settled by the gate that said it, or not at all',
       {'contact/INT-01', 'intake/INT-01'} <= set(real.by_id) and real.qualify('INT-01', 'contact') == 'contact/INT-01' and real.qualify('INT-01') is None)
gone = lambda i: ' '.join(real.gaps.get(i, []))
report('REG-02', 'wiring is read from the code: delivered-file and panel-coverage rules are built and called by nothing; the movement, camera (imported inside a function), joint (a script) and world gates are called',
       all('NOT WIRED' in gone(i) for i in ('timeline/TL-04', 'coverage/COV-01', 'sequence/SEQ-01', 'kernels/CONTACT-WRENCH')) and not any('NOT WIRED' in gone(i) for i in ('timeline/TL-01', 'movement/MOV-02', 'movement/MOV-09', 'camera/CAM-smooth', 'joints/JNT', 'world/WORLD-scale')), f'{s}')
import gateset
routes = copy.copy(gateset.ROUTES)
routes['bake'] = {k: v for k, v in gateset.ROUTES['bake'].items() if k != 'movement'}
w = REG.wiring(routes=routes)
report('REG-03', 'take the movement gate out of the routes and its rules are no longer wired', not REG.wired(real.by_id['movement/MOV-02'], w) and REG.wired(real.by_id['blocking/BLK-02'], w))
pol = copy.deepcopy(gateset.CK.POLICY)
pol['gates']['bake']['movement'] = 'not-built'
report('REG-04', 'the policy says a gate is not built: a route alone does not make it wired', not REG.wired(real.by_id['movement/MOV-02'], REG.wiring(policy=pol)))
unwired = REG.Registry([dict(real.by_id['timeline/TL-04'], applies_to=['export'])] + [x for x in RULES if x['id'] != 'T-export'], WIRES)
legacy = copy.deepcopy(next(x for x in FA if x['rule'] == 'T-export'))
legacy.update(rule='TL-04')
NOW = REG.stated_version('gates/timeline.py')          # as the module says it today, so that this tests the wiring and not the age of the finding
legacy['evidence'].update(checker='gates/timeline.py', checker_version=NOW)
legacy['key'] = OB.finding_key('TL-04', 'cut-1', 'all', 'pictures', *[A['files']['pictures'][k] for k in ('version', 'fingerprint', 'sha256')], NOW, NOW)
f = [x for x in FA if x['rule'] != 'T-export'] + [legacy]
r = run(A, f, unwired)
o = row(r, 'timeline/TL-04', 'cut-1')
report('REG-05', 'a legacy rule nothing calls: even with a perfect finding for it, what it covers is not passed', r['verdict'] == 'NEEDS REVIEW' and o['state'] == 'NEEDS REVIEW' and 'NOT WIRED' in '; '.join(o['why']), o['why'])
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    (t / 'gates').mkdir()
    (t / 'gates/good.py').write_text("VERSION='g-1'\nREGISTRY=[dict(id='NEW-01',applies_to=['prop'])]\ndef look(x):\n    return dict(rule='NEW-01')\n")
    (t / 'gates/broken.py').write_text("REGISTRY=[1/0]\n")
    rows, bad = REG.collect(t)
    new = [x for x in rows if not x['legacy']]
    report('REG-06', 'a gate module that exports REGISTRY is found; one that cannot be read is a finding, not skipped', [x['id'] for x in new] == ['NEW-01'] and [b['code'] for b in bad] == ['UNREADABLE'] and bad[0]['entity'] == 'gates/broken.py', bad[0]['observed'] if bad else 'nothing')

# ---- the real runner

RUN_FILE = R / 'studio/run.py'
STAGE_LINE = "probs=m.problems(ins,POL);"
FINAL_LINE = "probs=m.problems(outs,POL) if outs else [];"
WIRED_STAGE = "probs=m.problems(ins,POL)+obligations.run_problems(m,P,R,POL,inputs=ins)[0];"
WIRED_FINAL = "probs=(m.problems(outs,POL) if outs else [])+obligations.run_problems(m,P,R,POL)[0];"


def runner(name, wired):
    """studio/run.py as it is, or with the lines the lead is asked to add"""
    text = RUN_FILE.read_text()
    if WIRED_STAGE in text and WIRED_FINAL in text and not wired:
        text = text.replace(WIRED_STAGE, STAGE_LINE).replace(WIRED_FINAL, FINAL_LINE)
    elif wired and WIRED_STAGE not in text:
        assert text.count(STAGE_LINE) == 1 and text.count(FINAL_LINE) == 1, 'studio/run.py has changed: the wiring lines no longer fit'
        text = 'import obligations\n' + text.replace(STAGE_LINE, WIRED_STAGE).replace(FINAL_LINE, WIRED_FINAL) if '"""' not in text[:5] else text.replace(STAGE_LINE, WIRED_STAGE).replace(FINAL_LINE, WIRED_FINAL)
    module = types.ModuleType(name)
    module.__file__ = str(RUN_FILE)
    module.obligations = OB
    sys.modules[name] = module
    exec(compile(text, str(RUN_FILE), 'exec'), module.__dict__)
    return module


with tempfile.TemporaryDirectory() as t:
    t = Path(t).resolve()
    src = boathouse()
    (t / 'motion.json').write_text(json.dumps(src['movement']))
    (t / 'plan.py').write_text('\n'.join(f'{k.upper()} = {v!r}' for k, v in src['plan'].items()))
    copy_it = ['{py}', '-c', 'import sys,shutil; shutil.copyfile(sys.argv[1],sys.argv[2])']
    project = dict(name='boathouse', source=dict(origin='made up'), plan=str(t / 'plan.py'), coverage=str(t / 'coverage.json'), stages=[
        dict(id='given', files=[str(t / 'motion.json')], kind='data'),
        dict(id='move', needs=['given'], run=copy_it + [str(t / 'motion.json'), '{stage}/bake.json'], makes=[dict(id='bake', kind='bake', path='bake.json')]),
        dict(id='next', needs=['move'], run=copy_it + ['{out}/bake.json', '{stage}/next.json'], makes=[dict(id='next', kind='data', path='next.json')])])
    (t / 'coverage.json').write_text(json.dumps(dict(export=src['export'])))
    (t / 'p.json').write_text(json.dumps(project))
    keep, kept_routes = gateset.CK.POLICY['gates']['bake'], gateset.ROUTES['bake']

    def easy_gate(ctx):
        """passes. One line says nothing about whom it looked at, the other says exactly what it judged"""
        a = ctx.m.d['artifacts']['bake']
        return [gateset.rec('MOV-02', 'PASS', 'all fine'),
                dict(gateset.rec('T-character', 'PASS', 'on the floor'), entity='ada', key=OB.finding_key('T-character', 'ada', 'all', 'bake', a['version'], a['fp'], a['sha256'], 't-1', 't-1'), unit='sample', units=[[0, 48]],
                     evidence=dict(kind='measured', artifact='bake', sha256=a['sha256'], checker='studio/obligations.py', checker_version='t-1', source='made up'))]

    gateset.CK.POLICY['gates']['bake'] = {'movement': 'easy-1'}     # for this test only: one gate that always passes
    gateset.ROUTES['bake'] = {'movement': (easy_gate, [])}
    try:
        plain, _ = runner('run_plain', False).run(t / 'p.json', t / 'out1', quiet=True)
        strict, code = runner('run_wired', True).run(t / 'p.json', t / 'out2', quiet=True)
        from manifest import Manifest
        m = Manifest(t / 'out1/manifest.json', project='boathouse')
        recorded = OB.findings_from_run(m, gateset.CK.POLICY)
        text, plain_run = (t / 'motion.json').read_text(), sys.modules['run_plain'].run
        lives = []
        for now in (text, text.replace('gull', 'crow') + ' ', text):          # made, changed, and put back as it was
            (t / 'motion.json').write_text(now)
            plain_run(t / 'p.json', t / 'out3', quiet=True)
            again = Manifest(t / 'out3/manifest.json', project='boathouse')
            lives.append((OB.pack_from_run(again, project, R), OB.findings_from_run(again, gateset.CK.POLICY)))
    finally:
        gateset.CK.POLICY['gates']['bake'], gateset.ROUTES['bake'] = keep, kept_routes
    state = lambda rep, i: next(x for x in rep['stages'] if x['stage'] == i)
    st0, st1 = state(plain, 'next'), state(strict, 'next')
    report('RUN-N1', 'the real runner, a movement whose gate passes without saying whom it looked at: today the next stage runs on it; with the wiring lines it is blocked, and only because of what is still owed',
           st0['state'] == 'RAN' and st1['state'] == 'BLOCKED' and st1['why'] and all(w.startswith('COVERAGE') for w in st1['why']) and code == 1, f"without: {st0['state']}; with: {st1['state']}, {st1['why'][:2]}")
    owing = [q for q in strict['release']['problems'] if q['code'].startswith('COVERAGE')]
    report('RUN-N2', 'and the release is blocked by what is owed, on the report', strict['release']['blocked'] and len(owing) > 20 and not [q for q in plain['release']['problems'] if q['code'].startswith('COVERAGE')], f'{len(owing)} lines, e.g. {owing[0]}')
    # the record the real runner made, held against stand-in findings: it can pass, and it blocks when one thing is left out
    pack = OB.pack_from_run(m, project, R)
    pack['files']['pictures'] = file('pictures of boathouse')
    say_what_is_absent(pack)
    r = run(pack, recorded)
    report('RUN-P2', "what a gate reported through the runner's own record meets exactly the one thing it judged, and nothing else", r['counts']['MET'] == 1 and row(r, 'T-character', 'ada')['state'] == 'MET' and r['verdict'] == 'NEEDS REVIEW', f"{r['verdict']} {r['counts']}")
    (first, said), (last_pack, _) = lives[0], lives[2]
    a, b = (row(run(q, said), 'T-character', 'ada') for q in (first, last_pack))
    report('RUN-N6', 'through the real runner: the movement is changed, then put back byte for byte. What was found the first time held then and does not hold now',
           a['state'] == 'MET' and b['state'] == 'MISSING' and first['files']['bake']['sha256'] == last_pack['files']['bake']['sha256'], b['why'])
    good = answers(pack)
    r1 = run(pack, good)
    r2 = run(pack, [f for f in good if (f['rule'], f['entity']) != ('T-support', 'netmender|support')])
    report('RUN-P1', "control: the runner's own record with every obligation measured passes; leave out one person's support and it does not", r1['verdict'] == 'PASS' and r2['verdict'] == 'NEEDS REVIEW' and r2['counts']['MISSING'] == 1, f"{r1['verdict']} {r1['counts']} {r1['problems'][:1]}; then {r2['verdict']}")
    f = m.file('bake')
    f.chmod(0o644)
    f.write_text(f.read_text() + ' ')
    changed = OB.pack_from_run(m, project, R)
    changed['files']['pictures'] = pack['files']['pictures']
    r3 = run(dict(changed, waivers=pack['waivers']), good)
    report('RUN-N3', 'the movement file is touched after it was judged: hashes are taken from the disk, so every finding about it is stale', r3['verdict'] == 'NEEDS REVIEW' and row(r3, 'T-character', 'ada')['state'] == 'MISSING' and 'STALE' in row(r3, 'T-character', 'ada')['why'][0], row(r3, 'T-character', 'ada')['why'])
    twin = types.SimpleNamespace(d=dict(artifacts={i: m.d['artifacts']['bake'] for i in ('bake', 'bake2')}), file=lambda i: m.file('bake'))
    two = OB.generate(OB.pack_from_run(twin, project, R), TEST)
    report('RUN-N5', 'two movements in one project: which one is the film is not known', 'UNREAD PART' in {q['code'] for q in two['problems']}, two['problems'][:1])
    broken, _ = OB.run_problems(m, dict(project, plan=str(t / 'gone.py')), R, gateset.CK.POLICY)
    report('RUN-N4', 'if what is owed cannot be worked out, that blocks too', len(broken) == 1 and broken[0]['code'] == 'COVERAGE', broken)

bad = [o for o in OUT if o['state'] == 'FAIL']
if DEST:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    json.dump(dict(total=len(OUT), passed=len(OUT) - len(bad), tests=OUT), open(DEST, 'w'), indent=1)
print(f"\nF1 suite: {len(OUT) - len(bad)} of {len(OUT)} passed" + ('; FAILED: ' + ', '.join(o['id'] for o in bad) if bad else ''))
sys.exit(1 if bad else 0)
