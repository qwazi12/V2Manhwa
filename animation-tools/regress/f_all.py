"""END TO END, through studio/run.py exactly as it is shipped: started as a program, with the trust file as it is (empty), nothing replaced in memory.

Three made-up projects that share nothing but the tools: harbour (24 a second), orchard (24 and 48 from one movement), station (60). Each control has to show that no
check fails, and what still keeps it from release is listed by kind. Then one thing is planted at a time, and the rule meant for it has to fail where the control did
not. A fault the tools do not catch is reported as NOT CAUGHT and fails this suite; no case is ever expected to be missed.

  python3 regress/f_all.py [WORDS] [--jobs N] [--keep DIR]      WORDS: only cases whose name has them. Exit 0 only when all is ok and nothing is OPEN"""
import argparse, ast, copy, hashlib, json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent
for d in ('studio', 'character', 'gates', 'regress'): sys.path.append(str(R / d))
import fixture as X, made_up as U
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p: json.loads(Path(p).read_text())
MU = '{root}/regress/made_up.py'
SPECS = dict(harbour=dict(hz=240, seconds=.5, fps=[24], people=[dict(id='ada', body='mannequin-tall', x=-.8, does='raise'), dict(id='bo', body='mannequin-small', x=.8, does='nod')]),
             orchard=dict(hz=240, seconds=.5, fps=[24, 48], tint=1, people=[dict(id='picker', body='mannequin-small', x=-.5, does='raise'), dict(id='child', body='mannequin-small', x=.6, does='raise')]),
             station=dict(hz=240, seconds=.5, fps=[60], tint=2, people=[dict(id='guard', body='mannequin-tall', x=0, does='nod')]))
SHEETS = None


def write(p, d): Path(p).parent.mkdir(parents=True, exist_ok=True); Path(p).write_text(json.dumps(d, indent=1))
def naming(files, what): return {str(f): dict(sha256=sha(f), **{'is': what}) for f in files}


def project(home, name, faults=None, upto='sound', edit=None, movement=None, plan=None, spec=None):
    """writes one whole project and its given files. edit(project, home) may change the project file. movement: data to use instead of the made-up one"""
    home.mkdir(parents=True); spec = dict(copy.deepcopy(spec or SPECS[name]), faults=faults or {}); write(home / 'spec.json', spec); L = spec['seconds']
    bodies = sorted({p['body'] for p in spec['people']}); sheets = [SHEETS / b / 'sheet.json' for b in bodies]
    for b in bodies: shutil.copytree(SHEETS / b, home / 'cast' / b); (home / 'cast' / b / 'sheet.json').rename(home / 'cast' / b / f'{b}.json')
    sheets = [home / 'cast' / b / f'{b}.json' for b in bodies]; cels = []
    for p in spec['people']:
        for n, s, _, _ in U.parts(): i = U.ident(p['id'], n, s); f = home / 'layers' / f'{i}.json'; U.cel(home / 'spec.json', i, f); cels.append((f, dict(actor=p['id'], side=s, part=n)))
    write(home / 'plan.json', dict(dict(shots=[dict(id='S1', t=[0, L])], cast=[dict(id=p['id']) for p in spec['people']]), **(plan or {}))); write(home / 'coverage.json', dict(export=dict(id=name + '-cut', fps=spec['fps'][0], frames=round(L * spec['fps'][0])), sound=[dict(id='tap', kind='sfx', t=[.25 * L, .25 * L + .05])] + [dict(id='footstep', kind='sfx', t=[.8 * L, .8 * L + .05])] * bool(spec.get('footstep')), waivers=[]))
    data = [home / 'spec.json', home / 'plan.json', R / 'grey3d/run_table.json']; diag = dict(diagnostic=True)
    S = [dict(id='plans', kind='data', files=[str(f) for f in data], assets=naming(data, 'the made-up plan'), department='planning'),
         dict(id='owed', kind='coverage', files=[str(home / 'coverage.json')], assets=naming([home / 'coverage.json'], 'what else the film owes'), department='planning'),
         dict(id='sheets', kind='character-sheet', files=[str(f) for f in sheets], assets=naming(sheets, 'a made-up character'), department='character')]
    for b, f in zip(bodies, sheets): S.append(dict(id='sk-' + b, needs=['plans', 'sheets'], run=['{py}', MU, 'skeleton', str(f), '{stage}/sk-' + b + '.json'], makes=[dict(id=b, kind='skeleton', path='sk-' + b + '.json')], department='character', **diag))
    sks = ['sk-' + b for b in bodies]; spec_, mo = str(home / 'spec.json'), '{out}/motion.json'
    if movement is not None: write(home / 'given.json', movement); S[0]['files'].append(str(home / 'given.json')); S[0]['assets'].update(naming([home / 'given.json'], 'a movement made elsewhere'))
    S.append(dict(id='move', needs=['plans', 'sheets'] + sks, run=['{py}', MU, 'move', spec_, '{stage}/motion.json', *[f'{{out}}/sk-{b}.json' for b in bodies]] if movement is None else ['{py}', '-c', 'import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])', str(home / 'given.json'), '{stage}/motion.json'],
                  makes=[dict(id='motion', kind='motion', path='motion.json')], department='animation', **diag))
    if upto == 'sound':
        S.append(dict(id='view', needs=['plans', 'move'], run=['{py}', MU, 'view', spec_, mo, '{stage}/camera.json', '{stage}/picture-plan.json'], makes=[dict(id='camera', kind='camera', path='camera.json'), dict(id='picture-plan', kind='picture-plan', path='picture-plan.json')], department='camera', **diag))
        S.append(dict(id='layers', kind='cel', files=[str(f) for f, _ in cels], assets={str(f): dict(sha256=sha(f), draws=w, **{'is': f"the drawn {w['part']} of {w['actor']}"}) for f, w in cels}, department='drawing'))
        S.append(dict(id='film', needs=['plans', 'move', 'view', 'layers'], run=['{py}', MU, 'paint', spec_, mo, '{out}/camera.json', '{out}/picture-plan.json', '{stage}/film', '{inputs}', *[str(f) for f, _ in cels]],
                      makes=[dict(id='pictures', kind='rendered', path='film/rendered.json')] + [dict(id=f'video-{f}', kind='video', path=f'film/film-{f}.mov', fps=f) for f in spec['fps']], department='compositing', **diag))
    if upto in ('sound', 'heard'):
        S.append(dict(id='cues', needs=['plans', 'move'], run=['{py}', MU, 'cues', spec_, mo, '{stage}/sound-plan.json'], makes=[dict(id='sound-plan', kind='sound-plan', path='sound-plan.json')], department='sound', **diag))
        S.append(dict(id='sound', needs=['plans', 'move', 'cues'], run=['{py}', MU, 'sound', spec_, '{out}/sound-plan.json', '{stage}/sound'], makes=[dict(id='soundtrack', kind='soundtrack', path='sound/soundtrack.json')], department='sound', **diag))
    if upto == 'sound':
        S.append(dict(id='copy', needs=['film'], run=['{py}', '-c', 'import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])', '{out}/film/rendered.json', '{stage}/copy.json'], makes=[dict(id='copy', kind='data', path='copy.json')], department='compositing', **diag))
        S.append(dict(id='far', needs=['copy'], run=['{py}', '-c', 'import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])', '{out}/copy.json', '{stage}/far.json'], makes=[dict(id='far', kind='data', path='far.json')], department='editing'))      # not a draft, and three stages after the movement
    P = dict(name=name, source=dict(origin='made up for a test'), fps=spec['fps'], plan=str(home / 'plan.json'), coverage=str(home / 'coverage.json'), stages=S)
    if edit: edit(P, home)
    write(home / 'project.json', P); return home / 'project.json'


def shipped(file):
    """the runner as a person starts it"""
    out = file.parent / 'out'; p = subprocess.run([sys.executable, str(R / 'studio/run.py'), str(file), '--out', str(out)], capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    return p.returncode, (load(out / 'gate-report.json') if (out / 'gate-report.json').is_file() else dict(stages=[], release=dict(blocked=True, problems=[]), text=p.stdout[-600:] + p.stderr[-600:])), out
class Result:
    def __init__(s, file):
        s.code, s.rep, s.out = shipped(file); s.P = s.rep['release'].get('problems', []); s.stages = {r['stage']: r for r in s.rep['stages']}; A = load(s.out / 'manifest.json') if (s.out / 'manifest.json').is_file() else dict(artifacts={}, verdicts=[]); s.artifacts = A['artifacts']; s.F = []
        for v in A['verdicts']:
            a = s.artifacts.get(v['artifact'])
            if a and v.get('fingerprint', v.get('fp', a['fp'])) == a['fp'] and not v.get('superseded'): s.F += [dict(e, of=v['artifact'], gate=v['gate']) for e in v['evidence']]
        s.fails = {(f['rule'], f.get('entity')) for f in s.F if f['verdict'] == 'FAIL'}; s.codes = {(p['code'], p['artifact']) for p in s.P}
        s.orders = load(s.out / 'repair-orders.json')['orders'] if (s.out / 'repair-orders.json').is_file() else []


OUT = []
def report(name, ok, said, word=None): OUT.append((name, bool(ok))); print(f"{word or ('ok  ' if ok else 'FAIL')} {name}  |  {str(said)[:560]}", flush=True)


# ---------------------------------------------------------------- the faults
def f3(what, **k):
    """a movement of the grip fixtures of f3: its functions, taken from its text, because the file runs its suite when it is imported"""
    t = ast.parse(next((R / 'regress').glob('f3_*.py')).read_text()); keep = [n for n in t.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)) or isinstance(n, ast.Assign) or (isinstance(n, ast.Expr) and 'path' in ast.unparse(n)) or (isinstance(n, ast.For) and any(w in ast.unparse(n) for w in ('path', 'SKELETONS')))]
    space = dict(__file__=str(R / 'regress/f3_x.py'), __name__='f3_parts')
    for n in keep:
        try: exec(compile(ast.Module([n], []), 'f3', 'exec'), space)
        except Exception: continue                     # an assignment that belongs to its command line
    return space[what](240, **k).data(), space['FOLDER']
def swap(home):
    """another valid layer in the place of the named one, with its own true hash on record"""
    def edit(P, h): f = h / 'layers' / 'ada.R.hand.json'; f.write_text((h / 'layers' / 'bo.R.hand.json').read_text())
    return edit
def undeclared(P, h): write(h / 'secret.json', dict(x=1)); next(s for s in P['stages'] if s['id'] == 'move')['run'].append(str(h / 'secret.json')) if False else next(s for s in P['stages'] if s['id'] == 'far').update(run=['{py}', '-c', "import sys,shutil,json; json.load(open(sys.argv[3])); shutil.copy(sys.argv[1],sys.argv[2])", '{out}/copy.json', '{stage}/far.json', str(h / 'secret.json')], diagnostic=True)
def no_checker(P, h): P['stages'].append(dict(id='backdrop', needs=['plans'], run=['{py}', '-c', "import sys; open(sys.argv[1],'w').write('x')", '{stage}/plate.txt'], makes=[dict(id='backdrop', kind='plate', path='plate.txt')], department='drawing'))
def other_hands(P, h):
    P['stages'] += [dict(id='old', needs=['plans'], run=['{py}', '-c', "import sys; open(sys.argv[1],'w').write('{}')", '{stage}/bake.json'], makes=[dict(id='old', kind='bake', path='bake.json')], department='animation', diagnostic=True),
                    dict(id='both', needs=['old', 'move'], run=['{py}', '-c', "import sys; open(sys.argv[1],'w').write('x')", '{stage}/both.txt'], makes=[dict(id='both', kind='data', path='both.txt')], department='animation')]
def with_bodies(P, h, folder):
    """the skeletons of f3's two people, each on record as one, for the movement that names them"""
    S = P['stages']; at = next(i for i, s in enumerate(S) if s['id'] == 'move')
    for w in ('p', 'q'):
        f = h / f'body-{w}.json'; shutil.copy(folder / f'{w}.json', f); S[0]['files'].append(str(f)); S[0]['assets'].update(naming([f], 'a made-up body')); S[at]['needs'].append('body-' + w); S.insert(at, dict(id='body-' + w, needs=['plans'], run=['{py}', '-c', 'import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])', str(f), '{stage}/' + f.name], makes=[dict(id='body-' + w, kind='skeleton', path=f.name)], department='character', diagnostic=True)); at += 1
def ready_wanted(P, h): next(s for s in P['stages'] if s['id'] == 'move').pop('diagnostic')

# name: (rules one of which has to fail anew, made-up fault, how far the project goes, other settings)
FAULTS = {
    'missing sample': (['TMP-01'], {'missing sample': True}, 'move', {}),
    'boolean clock in the movement': (['TMP-01'], {'boolean clock': True}, 'move', {}),
    'off-grid head flip': (['TMP-09'], {'off-grid head flip': 'ada'}, 'move', {}),
    'slow slide': (['SUP-05'], {'slow slide': 'ada'}, 'move', {}),
    'bad grip': (['GRP-01', 'GRP-02', 'GRP-03', 'GRP-04'], {'bad grip': True}, 'move', {}),
    'platform moves under a false load': (['SUP-'], {'carried platform': True}, 'move', {}),
    'reversed thumb': (['TMP-08'], {'reversed thumb': 'ada'}, 'move', {}),
    'left-handed movement': (['BND-04', 'TMP-01'], {'basis': 'lh-yup-m'}, 'move', {}),
    'detached boot': (['RND-04', 'RND-05', 'RND-01'], {'detached boot': 'ada.L.boot'}, 'sound', {}),
    'extra limb': (['RND-03'], {'extra limb': 'ada.L.fore'}, 'sound', {}),
    'omitted actor': (['RND-02', 'RND-01', 'RND-14', 'RND-03'], {'omitted actor': 'bo'}, 'sound', {}),
    'background actor unchecked': (['RND-13', 'RND-02', 'RND-01'], {'unchecked background actor': 'bo'}, 'sound', {}),
    'hand cut off in the finished picture only': (['RND-'], {'cut hand in the picture only': 'ada.R.hand'}, 'sound', {}),
    'missing hand called hidden, with the mask of another part': (['RND-'], {'missing hand called hidden': 'ada.R.hand'}, 'sound', {}),
    'boolean frame numbers': (['RND-'], {'boolean frames': True}, 'sound', {}),
    'video starts at +1.000 s': (['TL-'], {'video starts late': True}, 'sound', {}),
    'missing cue': (['SND-'], {'missing cue': 'knock'}, 'sound', {}),
}


def drawn(home, does='spread', yaw=0):
    """one person drawn part by part (drawings-1) and, beside it, the same fault in a drawing the older check reads (art-records-1). Returns run(faults), which
    changes only the made-up plan and runs the same project again: what is drawn then is a new version with new hashes"""
    import articulation as AR, skeleton as SK
    sheet = SHEETS / 'mannequin-tall' / 'sheet.json'; spec = dict(hz=240, seconds=.05, fps=[24], canvas=[480, 600], people=[dict(id='guard', body='mannequin-tall', x=0, does=does, yaw=yaw)]); S = load(sheet)
    names = sorted({f"guard.{p['side']}.{p['name']}" for p in _parts(S)}); home.mkdir(parents=True); ledger = home / 'expected.json'; write(ledger, dict(expected=[dict(shot='S1', exposure=[i, i + 1], members=['guard']) for i in (0, 2)]))
    layers = [home / 'layers' / f'{n}.json' for n in names]
    for f in layers: write(f, dict(shows=f.stem))
    def edit(P, h):
        S = P['stages']; S[0]['files'].append(str(ledger)); S[0]['assets'].update(naming([ledger], 'who is drawn when')); mo, spec_ = '{out}/motion.json', str(h / 'spec.json')
        S.append(dict(id='view', needs=['plans', 'move'], run=['{py}', MU, 'view', spec_, mo, '{stage}/camera.json', '{stage}/picture-plan.json'], makes=[dict(id='camera', kind='camera', path='camera.json'), dict(id='picture-plan', kind='picture-plan', path='picture-plan.json')], department='camera', diagnostic=True))
        S.append(dict(id='layers', kind='cel', files=[str(f) for f in layers], assets={str(f): dict(sha256=sha(f), draws=dict(zip(('actor', 'side', 'part'), f.stem.split('.'))), **{'is': f.stem}) for f in layers}, department='drawing'))
        S.append(dict(id='drawn', needs=['plans', 'sheets', 'sk-mannequin-tall', 'move', 'view', 'layers'], run=['{py}', MU, 'drawings', spec_, mo, '{out}/camera.json', '{out}/picture-plan.json', '{out}/sk-mannequin-tall.json', str(h / 'cast/mannequin-tall/mannequin-tall.json'), '{stage}/drawn', '{inputs}', *map(str, layers)], makes=[dict(id='drawn', kind='drawings', path='drawn/drawings.json')], department='drawing', diagnostic=True))
        S.append(dict(id='older', needs=['plans'], run=['{py}', MU, 'legacy', spec_, '{stage}/older'], makes=[dict(id='older', kind='art-records', path='older/records.json')], department='drawing', diagnostic=True))
    def run(faults=None):
        if (home / 'project.json').exists():
            write(home / 'spec.json', dict(spec, faults=faults or {})); P = load(home / 'project.json'); P['stages'][0]['assets'][str(home / 'spec.json')]['sha256'] = sha(home / 'spec.json'); write(home / 'project.json', P)
        else:
            keep = home.with_name(home.name + '-parts'); home.rename(keep); project(home, 'station', faults, 'move', edit=None, spec=spec); shutil.copytree(keep, home, dirs_exist_ok=True); P = load(home / 'project.json'); edit(P, home); write(home / 'project.json', P)
        return Result(home / 'project.json')
    return run
def _parts(sheet):
    import parts as PT
    return [dict(side=s, name=n) for s, n in PT.keys()] if hasattr(PT, 'keys') else [dict(side=k[0], name=k[1]) for k in X.paint(*_posed(sheet))]
def _posed(sheet):
    import skeleton as SK
    s = SK.Skeleton(SK.build(sheet, '0' * 64)); P, M = s.fk(s.grounded({'root': dict(yaw=0)}), frames=True); return s, sheet, P, M, X.camera(size=(240, 300))
def of(r, what, **k): return [f for f in r.F if f['of'] == what and all(str(f.get(a)) == str(b) for a, b in k.items())]
def about(F, *words): return [f for f in F if any(w in str(f.get('entity')) for w in words)]


def older_drawings():
    """the older drawing check and the parts check side by side, through the runner"""
    run = drawn(TMP / 'drawn'); good = run(); D, O = of(good, 'drawn'), of(good, 'older'); seams = ('hand', 'wrist', 'foot', 'boot', 'ankle')
    report('drawn: good control', D and O and not [f for f in D + O if f['verdict'] == 'FAIL'], f"{len(D)} lines of the parts check: {sum(f['verdict'] == 'PASS' for f in D)} pass, {sum(f['verdict'] == 'NEEDS REVIEW' for f in D)} wait for a person because no observer is trusted; failing: {[(f['rule'], f['entity'], f['observed'][:120]) for f in D + O if f['verdict'] == 'FAIL'][:3] or 'none'}")
    weak = [f for f in O if f['rule'] not in ('ART-00', 'ART-07')]; report('drawn: the older check covers nobody', weak and {'ART-02', 'ART-03', 'ART-05'} <= {f['rule'] for f in weak} and all(f['evidence']['kind'] == 'proxy' and f['verdict'] != 'PASS' and not f['units'] for f in weak), f"{len(weak)} lines about a person, all proxy, none a pass")
    for name, fault, words in (('wrist', {'detached hand': 'R'}, ('hand', 'wrist')), ('ankle', {'detached boot': 'L'}, ('foot', 'ankle'))):
        r = run(fault); D2, O2 = of(r, 'drawn'), of(r, 'older'); new = {(f['rule'], f['entity']) for f in D2 if f['verdict'] == 'FAIL'} - {(f['rule'], f['entity']) for f in D if f['verdict'] == 'FAIL'}; mine = sorted(x for x in new if any(w in str(x[1]) for w in words)); v = r.artifacts['drawn']['version'], r.artifacts['older']['version']; side = list(fault.values())[0]
        seam = [f for f in D2 if f['rule'] == 'ASM-05' and side in str(f['entity']) and any(w in str(f['entity']) for w in words)]
        report(f'drawn: {name} seam detached', mine and min(v) > 1 and not [f for f in O2 if f['verdict'] == 'FAIL'] and seam and all(f['verdict'] != 'PASS' for f in seam) and not [f for f in O2 if f['rule'] == 'ART-05' and f['verdict'] == 'PASS'], f"version {v[0]}, not stale; the older check still finds nothing wrong; the parts check fails {mine[:4]}; its seam lines: {[(f['entity'].split('|', 1)[-1], f['verdict']) for f in seam][:3]}")
    r = run({'hole under the neck': True}); D3 = of(r, 'drawn'); new = sorted({(f['rule'], f['entity']) for f in D3 if f['verdict'] == 'FAIL'} - {(f['rule'], f['entity']) for f in D if f['verdict'] == 'FAIL'}); worse = sorted({(f['rule'], f['entity']) for f in D3 if f['verdict'] == 'NEEDS REVIEW'} - {(f['rule'], f['entity']) for f in D if f['verdict'] == 'NEEDS REVIEW'})
    report('drawn: a hole another layer hides', new or worse, f"the trunk by itself: {new[:3] or worse[:3] or 'NOT CAUGHT: paint missing in the trunk behind the neck is not noticed'}; the finished picture shows no hole, and is not said to", None if new or worse else 'MISS')
    side = drawn(TMP / 'side', 'hang', 90)(); D4 = of(side, 'drawn'); hidden = [f for f in D4 if f['verdict'] == 'NOT APPLICABLE']; ev = next(iter((TMP / 'side/out').rglob('drawings.json')), None); marks = {p['id']: p['landmarks'] for p in load(ev)['frames'][0]['observed']['parts']} if ev else {}
    report('drawn: an arm that is really hidden', D4 and hidden and not [f for f in D4 if f['verdict'] == 'FAIL'] and all('reason' in f for f in hidden), f"{len(hidden)} seams of hidden parts are NOT APPLICABLE with a reason ({(hidden[0].get('reason') if hidden else None)}); {sum(not m for m in marks.values())} drawn parts give no landmark; failing: {[(f['rule'], f['entity'], f['observed'][:100]) for f in D4 if f['verdict'] == 'FAIL'][:3] or 'none'}")


# ---------------------------------------------------------------- narration: by what the film is meant to be
def intends(narration, reason='the story asks for it', **more):
    def edit(P, h): f = h / 'intent.json'; write(f, dict(format='audio-intent-1', narration=narration, reason=reason, effects=True, **more)); P['stages'].insert(1, dict(id='intent', kind='audio-intent', files=[str(f)], assets=naming([f], 'whether the film has a voice'), department='planning'))
    return edit
def narration_set(home, times, ends, common=True):
    """a project that is only its narration: made-up words with their times (in ticks of 240), a silent file of that length and a shot for every word"""
    import wave
    home.mkdir(parents=True); text = b'A boy'; (home / 'text.txt').write_bytes(text); w = wave.open(str(home / 'voice.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(bytes(2 * 100 * ends)); w.close(); q = lambda n: [n, 240]
    write(home / 'words.json', dict(format='narration-words-1', version=1, text_sha256=sha(home / 'text.txt'), audio_sha256=sha(home / 'voice.wav'), audio_duration=q(ends), words=[dict(i=i, chars=c, text=t, time=[q(a), q(b)]) for i, (c, t, (a, b)) in enumerate(zip(([0, 1], [2, 5]), ('A', 'boy'), times))])); write(home / 'scope.json', dict(format='narration-source-scope-1', version=1, source_ids=['one', 'two']))
    gaps = [(a, b) for a, b in zip([0] + [t[1] for t in times], [t[0] for t in times] + [ends]) if a < b]
    write(home / 'shots.json', dict(format='narration-semantic-plan-1', version=1, text_sha256=sha(home / 'text.txt'), audio_sha256=sha(home / 'voice.wav'), words_sha256=sha(home / 'words.json'), scope_sha256=sha(home / 'scope.json'), beats=[dict(id=f'beat-{s}', source_ids=[s], word_range=[i, i + 1], shots=[dict(id=f'shot-{s}', source_ids=[s], word_range=[i, i + 1], fixed_silence=None)]) for i, s in enumerate(('one', 'two'))],
                                    silences=[dict(id=f'gap-{i}', time=[q(a), q(b)], kind='hold', intent='wait', source_ids=['one' if i < 2 else 'two']) for i, (a, b) in enumerate(gaps)]))
    F = dict(text='text.txt', audio='voice.wav', words='words.json', scope='scope.json', plan='shots.json'); write(home / 'set.json', dict(format='narration-set-1', **{k: sha(home / v) for k, v in F.items()})); files = [home / v for v in (*F.values(), 'set.json')]
    P = dict(name='voice', source=dict(origin='made up'), fps=[24, 48, 60], stages=[dict(id='words', kind='data', files=[str(f) for f in files], assets=naming(files, 'made-up narration'), department='sound'),
             dict(id='voice', needs=['words'], run=['{py}', '-c', 'import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])', str(home / 'set.json'), '{stage}/voice.json'], makes=[dict(id='voice', kind='narration', path='voice.json')], department='sound')])
    intends('spoken')(P, home); write(home / 'project.json', P); return home / 'project.json'


def narration():
    spec = dict(SPECS['station'], footstep=True); heard = lambda r: {(f['rule'], f['entity'], f['verdict']) for f in r.F if f['of'] == 'soundtrack'}; owes = lambda r: any('footstep' in str(p) for p in r.P if p['code'].startswith('COVERAGE')); no_voice = lambda r: [p for p in r.P if p['code'] == 'NARRATION MISSING']
    make = lambda name, edit, faults=None, plan=None: Result(project(TMP / name, 'station', faults, 'heard', edit=edit, spec=spec, plan=plan)); lost = {'missing cue': 'footstep'}; failed = lambda r: ('SND-04', 'footstep', 'FAIL') in heard(r) and r.code == 1
    a = make('wordless', intends('wordless')); n = [f for f in a.F if f['of'].startswith('audio-intent')]; na = [f for f in n if f['verdict'] == 'NOT APPLICABLE']
    report('narration: wordless', {f['rule'] for f in na} == {'NAR-02', 'NAR-03', 'CUT-01'} and all(f['reason']['type'] == 'wordless' for f in na) and not no_voice(a) and ('SND-04', 'footstep', 'PASS') in heard(a) and owes(a) and not [f for f in a.F if f['verdict'] == 'NOT APPLICABLE' and f['rule'].startswith('SND')], f"narration alone is NOT APPLICABLE, with the reason {na[0]['reason'] if na else None}; the footstep is judged ({sorted(v for r, e, v in heard(a) if e == 'footstep')}) and still owed: {owes(a)}")
    b = make('wordless-lost', intends('wordless'), lost); report('narration: wordless, footstep missing', failed(b), 'SND-04 fails on the footstep: wordless gives up no effect')
    c = make('spoken-nothing', intends('spoken')); report('narration: spoken without a voice', no_voice(c) and c.code != 0 and c.rep['release']['blocked'] and not [f for f in c.F if f['verdict'] == 'NOT APPLICABLE' and f['rule'].startswith('NAR')], f"exit {c.code}: {[p['detail'][:90] for p in no_voice(c)]}")
    d = make('spoken-lost', intends('spoken'), lost); report('narration: spoken without a voice, footstep missing', failed(d) and no_voice(d), 'both are reported: the voice and the footstep')
    e = make('wordless-voiced', intends('wordless'), None, dict(narration=[dict(id='line', t=[.1, .3], text='made up')])); report('narration: wordless with a voice', ('NAR-01', 'audio-intent:intent') in e.fails, next((f['observed'] for f in e.F if f['rule'] == 'NAR-01'), ''))
    g = Result(project(TMP / 'no-intent', 'station', None, 'heard', spec=spec)); report('narration: nobody said', any(p['code'] == 'AUDIO INTENT MISSING' for p in g.P), 'a film with sound and no intent on record is held back, not taken for wordless')
    v = Result(narration_set(TMP / 'voice', [(2, 30), (50, 100)], 120)); V = {f['rule']: f['verdict'] for f in v.F if f['of'] == 'voice'}; report('narration: spoken', V == {'NAR-02': 'PASS', 'NAR-03': 'NEEDS REVIEW', 'CUT-01': 'PASS'}, f'{V}: a person still has to listen')
    t = Result(narration_set(TMP / 'tight', [(2, 9), (11, 100)], 120)); f = next((f for f in t.F if f['rule'] == 'CUT-01' and f['verdict'] == 'FAIL'), {}); o = f.get('observed', ''); order = [q for q in t.orders if q['rule'].endswith('CUT-01')]
    report('narration: no common cut', all(w in o for w in ('replan required', '24: tick 10', '48: tick 10', '60: none', 'all together: none', '24, 48, 60')) and not [x for x in t.fails if x[0].startswith(('NAR', 'SND'))] and t.code != 0 and order and order[0]['department'] == 'planning', f"{o}; order for {order[0]['department'] if order else 'nobody'}")


# ---------------------------------------------------------------- older geometry, converted once
def conversion():
    old = lambda z=3.: dict(format='legacy-explicit-metric-geometry-1', version=1, basis='legacy-grey3d-lh-yup-m', records=[dict(id='marker', kind='position_m', value=[1., 2., z]), dict(id='wind', kind='velocity_mps', value=[0., 0., 1.])])
    def make(name, edit=None, sources=None, conversions=(('turned', 'old.json', ''),), extra=(), seal=None):
        h = TMP / ('turn-' + name); h.mkdir(); sources = sources or {'old.json': old()}
        for f, d in sources.items(): write(h / f, d)
        files = [h / f for f in sources]; S = [dict(id='given', kind='data', files=[str(f) for f in files], assets=naming(files, 'older geometry'), department='animation')] + [dict(id=i, needs=['given'], run=['{py}', MU, 'convert', str(h / f), '{stage}/' + i + '.json', *([how] if how else [])], makes=[dict(id=i, kind='conversion', path=i + '.json')], department='animation') for i, f, how in conversions] + list(extra)
        if len(sources) > 1:
            S = [dict(id='given-' + f.stem, kind='data', files=[str(f)], assets=naming([f], 'older geometry'), department='animation') for f in files] + S[1:]
            for s, (_, f, _) in zip(S[len(files):], conversions): s['needs'] = ['given-' + Path(f).stem]
        write(h / 'p.json', dict(name='turn', source=dict(origin='made up'), stages=S))
        if seal: seal(h)
        return Result(h / 'p.json')
    a = make('ok'); V = {f['rule']: f['verdict'] for f in a.F if f['of'] == 'turned'}; report('conversion: converted', V == {'CNV-01': 'PASS', 'CNV-02': 'PASS', 'CNV-03': 'PASS'} and a.code == 3, V)
    said = lambda r, rule: next((f"{f['of']}: {f['observed']}" for f in r.F if f['rule'] == rule and f['verdict'] == 'FAIL'), '')
    b = make('changed', conversions=(('turned', 'old.json', 'changed'),)); report('conversion: receipt changed', said(b, 'CNV-01') and b.code != 0, said(b, 'CNV-01'))
    c = make('twice', conversions=(('turned', 'old.json', ''), ('again', 'old.json', ''))); report('conversion: converted twice', said(c, 'CNV-03') and c.code != 0, said(c, 'CNV-03'))
    new = old(-3.); new['records'][1]['value'] = [0., 0., -1.]; d = make('relabelled', sources={'old.json': old(), 'as-old.json': new}, conversions=(('turned', 'old.json', ''), ('back', 'as-old.json', ''))); report('conversion: converted passed off as old', 'already converted' in said(d, 'CNV-02') and d.code != 0, said(d, 'CNV-02'))
    e = make('swapped', seal=lambda h: write(h / 'old.json', old(4.))); report('conversion: source swapped', said(e, 'CNV-02') and e.code != 0, said(e, 'CNV-02'))
    g = make('straight', conversions=(), extra=[dict(id='move', needs=['given'], run=['{py}', '-c', "import sys; open(sys.argv[1],'w').write('{}')", '{stage}/m.json'], makes=[dict(id='move', kind='motion', path='m.json')], department='animation')]); report('conversion: older geometry straight into a movement', g.stages['move']['state'] == 'BLOCKED' and any('MIXED HANDS' in w for w in g.stages['move']['why']), g.stages['move']['why'][:2])


def one_fault(name, base):
    want, faults, upto, more = FAULTS[name]; r = Result(project(TMP / name.replace(' ', '-').replace(',', ''), 'harbour', faults, upto, **more)); new = r.fails - base.fails; hit = sorted({f for f in new if any(f[0].rsplit('/', 1)[-1].startswith(w) for w in want)}, key=str)
    blocked = r.code != 0 and r.rep['release']['blocked']; order = [o for o in r.orders if any(o['rule'].rsplit('/', 1)[-1] == h[0].rsplit('/', 1)[-1] for h in hit)]
    why = next((f['observed'] for f in r.F if f['verdict'] == 'FAIL' and (f['rule'], f.get('entity')) in hit), ''); died = [f"{s}: {x['why'][0][:120]}" for s, x in r.stages.items() if x['state'] == 'FAILED']
    report(name, hit and blocked and order, f"{', '.join(f'{a} on {b}' for a, b in hit[:3]) or 'NOT CAUGHT by the rule meant for it'}: {why[:170]}; repair order for {order[0]['department'] if order else 'nobody'}" + (f"; other new failures: {sorted({a for a, _ in new})}" if not hit else '') + (f'; a stage stopped: {died}' if died else ''), None if hit and blocked and order else 'MISS')


def control(name):
    r = Result(project(TMP / name, name)); bad = sorted(r.fails, key=str); states = {s: x['state'] for s, x in r.stages.items()}; groups = {}
    for p in r.P: groups.setdefault(p['code'], set()).add(p.get('gate') or p['artifact'])
    ran = all(v in ('RAN', 'REGISTERED') for s, v in states.items() if s != 'far'); fails = [p for p in r.P if 'FAIL' in p['code']]
    report(f'control {name}', ran and not bad and not fails, f"{len(r.F)} findings, {sum(f['verdict'] == 'PASS' for f in r.F)} pass; failing: {bad[:4] or 'none'}{[(p['code'], p['artifact'], p['detail'][:90]) for p in fails[:3]] or ''}; stages: {[s for s, v in states.items() if v not in ('RAN', 'REGISTERED')] or 'all ran'}")
    report(f'control {name}: only the owner is missing', set(groups) <= {'NO VERDICT', 'NOT PERMITTED'} and ran and not bad, 'what else keeps it back: ' + '; '.join(f'{k} ({len(v)}: {", ".join(sorted(map(str, v))[:5])})' for k, v in sorted(groups.items())), None if set(groups) <= {'NO VERDICT', 'NOT PERMITTED'} else 'OPEN')
    return r


def rest(base, want):
    if want('three stages after the movement'):
        why = base.stages.get('far', {}).get('why', []); report('three stages after the movement', base.stages.get('far', {}).get('state') == 'BLOCKED' and any(w.startswith('COVERAGE') and 'motion' in w for w in why), f"a stage that only copies a copy is held back by what is owed on the movement: {[w for w in why if w.startswith('COVERAGE')][:4]}")
    if want('renderer says observer'):
        r = Result(project(TMP / 'observer', 'harbour', {'renderer says observer': True})); strip = lambda q: {(f['rule'], f.get('entity'), f['verdict']) for f in q.F if f['of'] == 'pictures'}; waits = sum(f['verdict'] == 'NEEDS REVIEW' for f in r.F if f['of'] == 'pictures'); report('renderer says observer', strip(r) == strip(base) and waits, f'the pictures are judged exactly as with labels from the renderer; {waits} lines wait for a person')
    def like(name, words, edit, says, upto='sound', **k):
        if not want(name): return
        r = Result(project(TMP / name.replace(' ', '-'), 'harbour', None, upto, edit=edit, **k)); hits = [p for p in r.P if says(p) and (p['code'], p['artifact'], p['detail']) not in {(q['code'], q['artifact'], q['detail']) for q in base.P}] or [w for s, x in r.stages.items() for w in x['why'] if says(dict(code=w, artifact='', detail=w, gate=''))]
        new = [f for f in r.F if f['verdict'] == 'FAIL' and says(dict(code=f['rule'], artifact=f.get('entity'), detail=f['observed'], gate=''))]; report(name, (hits or new) and r.code != 0, f"{words}: {[(h['code'], h['artifact'], h['detail'][:150]) if isinstance(h, dict) else h for h in (hits or [])[:2]] or [n['observed'][:150] for n in new[:2]] or 'NOT CAUGHT; exit %d' % r.code}", None if hits or new else 'MISS')
    like('swapped asset with a new valid hash', 'LIN-05', swap(None), lambda p: 'not the asset the plan names' in p['detail'])
    like('undeclared input', 'LIN-01', undeclared, lambda p: 'secret' in p['detail'])
    like('missing checker', 'a kind no gate is built for', no_checker, lambda p: p['code'].startswith('NOT BUILT') and p['artifact'] == 'backdrop', 'move')
    like('old left-handed data beside motion-3', 'refused before it runs', other_hands, lambda p: 'MIXED HANDS' in p['code'], 'move')
    like('not ready to be animated', 'BND-03, before the stage runs', ready_wanted, lambda p: 'NOT READY' in p['code'], 'move')
    like('untrue NOT APPLICABLE', 'the plan has a hand holding something and the movement says no rule about hands applies', None, lambda p: p['code'] == 'UNTRUE NOT APPLICABLE' and 'GRP' in p['detail'], 'move', plan=dict(contacts=[dict(id='holds the rail', a=dict(actor='ada', part='Lhand'), b=dict(actor='bo', part='Lforearm'), t=[0, .5], mode='grip')]))
    if want('fist opened late'):
        a, b = (Result(project(TMP / f'fist{n}', 'harbour', None, 'move', movement=(q := f3('pull', **k))[0], edit=lambda P, h, q=q: with_bodies(P, h, q[1]), spec=dict(SPECS['harbour'], seconds=2.1), plan=dict(cast=[dict(id='p'), dict(id='q')]))) for n, k in ((0, {}), (1, dict(stays=.3)))); new = sorted(x for x in b.fails - a.fails if x[0].startswith('GRP')); report('fist opened late', new, f"{new or 'NOT CAUGHT: the hand stays closed .3 s after the hold is said to end'}; the same grip let go in time fails: {sorted({x[0] for x in a.fails if x[0].startswith('GRP')}) or 'nothing about hands'}", None if new else 'MISS')
    if want('stale approval'):
        stale_approval()


def stale_approval():
    """the one case that needs a signature: in this process, with a throwaway key made now in a throwaway folder. The shipped trust file is not touched"""
    import run as RUN, signer as SG, keys, policy as PL
    from manifest import Manifest
    trust, people = keys.make(TMP / 'people', dict(owner='owner')); was = SG.TRUST; SG.TRUST = trust
    try:
        h = TMP / 'stale'; h.mkdir(); (h / 'a.json').write_text('{"a": 1}'); file = h / 'p.json'
        def put(): write(file, dict(name='stale', source=dict(origin='made up'), stages=[dict(id='src', kind='data', files=[str(h / 'a.json')], assets=naming([h / 'a.json'], 'made up')), dict(id='see', needs=['src'], run=['{py}', '-c', 'import sys,shutil; shutil.copy(sys.argv[1],sys.argv[2])', str(h / 'a.json'), '{stage}/see.json'], makes=[dict(id='see', kind='preview', path='see.json')])]))
        gate, version = next(iter(PL.POLICY['gates']['preview'].items())); put(); RUN.run(str(file), str(h / 'out'), quiet=True); m = Manifest(h / 'out/manifest.json', project='stale'); m.record('see', gate, 'PASS', [dict(rule='LOOK', verdict='PASS', observed='seen by the test owner')], rule_version=version, by=people['owner'])
        ok = not [p for p in m.problems(['see'], PL.POLICY) if p.get('gate') == gate]; (h / 'a.json').write_text('{"a": 2}'); put(); rep, code = RUN.run(str(file), str(h / 'out'), quiet=True); left = [(p['code'], p['artifact']) for p in rep['release']['problems'] if p['artifact'] == 'see']
        report('stale approval', ok and left and code != 0, f'approved: nothing open; its source changes and it is made again: {left}')
    finally: SG.TRUST = was


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('words', nargs='*'); a.add_argument('--jobs', type=int, default=2); a.add_argument('--keep'); a = a.parse_args(); want = lambda n: not a.words or any(w in n for w in a.words)
    t0 = time.time(); TMP = Path(a.keep or tempfile.mkdtemp(prefix='f-all-')); TMP.mkdir(exist_ok=True, parents=True); SHEETS = TMP / 'sheets'
    for b in ('tall', 'small'): X.write_sheet(SHEETS / f'mannequin-{b}', b)
    with ThreadPoolExecutor(a.jobs) as pool:
        others = [pool.submit(control, n) for n in ('orchard', 'station') if want('control ' + n)]; base = pool.submit(control, 'harbour').result() if any(w not in 'drawn stale approval narration conversion' for w in (a.words or ['any'])) else None; jobs = [pool.submit(one_fault, n, base) for n in FAULTS if want(n)]
        for j in others + jobs: j.result()
    if base: rest(base, want)
    elif want('stale approval'): stale_approval()
    if want('narration'): narration()
    if want('conversion'): conversion()
    if want('drawn'): older_drawings()
    if not a.keep: subprocess.run(['chmod', '-R', 'u+w', str(TMP)]); shutil.rmtree(TMP, ignore_errors=True)
    bad = [n for n, ok in OUT if not ok]; print(f"\nF-ALL: {len(OUT) - len(bad)} of {len(OUT)} ok in {time.time() - t0:.0f} s" + (f"; not ok: {', '.join(bad)}" if bad else '')); sys.exit(1 if bad or not OUT else 0)
