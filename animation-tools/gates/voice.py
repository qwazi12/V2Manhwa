"""NARRATION, BY WHAT THE FILM IS MEANT TO BE. Whether there is a voice is said by the intent on record, never worked out from which files happen to be there.

  audio-intent-1   {format, narration: "spoken" | "wordless", reason, effects: true}      given by a stage of kind audio-intent
  narration-set-1  {format, text, audio, words, scope, plan: sha256 of five inputs on record}      the set narration/align.py is asked about

  NAR-01 intent    the intent is one of the two, with a reason, and nothing on record says the opposite. Wordless answers for narration only: sound effects, cues,
                   mix and silences stay owed in full, so an intent that gives up the effects as well fails
  NAR-02 timing    spoken: text, voice, word times, source list and shot plan on record fit together, exactly, at the native rate (narration/align.py)
  NAR-03 witness   spoken: a person confirms that the voice says those words at those times. No program here has listened
  CUT-01 cuts      every cut falls between two words on a frame of every delivered rate. If none does, the shots are PLANNED AGAIN: the voice is not wrong, and nothing
                   is padded, stretched, moved or delivered at another rate to make it fit"""
import json, sys
from fractions import Fraction
from pathlib import Path
R = Path(__file__).resolve().parent.parent
for d in ('.','studio', 'gates', 'narration'):
    if str(R / d) not in sys.path: sys.path.append(str(R / d))
import align as AL
from bodies import finding, rates
VERSION = RULES = 'nar-3'
WANT = {'NAR-01': 'spoken or wordless, with a reason, and nothing on record against it', 'NAR-02': 'words, voice, source and shots fit together exactly', 'NAR-03': 'a person has listened: these words, at these times',
        'CUT-01': 'a frame of every delivered rate between the two words where the shot changes'}
SETS = ('text', 'audio', 'words', 'scope', 'plan')
VOICE = ('voice', 'speech', 'narration', 'dialogue')


def say(rule, verdict, entity, observed, unit='film', **more):
    done = verdict in ('PASS', 'NOT APPLICABLE')
    return finding(rule, verdict, entity, observed, [entity] if done else [], [] if done else [entity], unit, expected=WANT[rule], evidence=dict(kind='measured', source='the audio intent and the narration files on record', checker='gates/voice.py', checker_version=VERSION), **more)
def read(p):
    try: return json.loads(Path(p).read_text())
    except (OSError, UnicodeDecodeError, ValueError): return None
def meant(m):
    """'spoken', 'wordless' or None (nothing usable on record)"""
    D = [read(m.file(i)) for i, a in m.d['artifacts'].items() if a['kind'] == 'audio-intent']
    return D[0].get('narration') if len(D) == 1 and isinstance(D[0], dict) and D[0].get('narration') in ('spoken', 'wordless') else None


def intent(c):
    d = read(c.file) or {}; A = c.m.d['artifacts']; bad = []
    if d.get('format') != 'audio-intent-1' or d.get('narration') not in ('spoken', 'wordless'): bad.append('it does not say spoken or wordless')
    if not str(d.get('reason') or '').strip(): bad.append('it gives no reason')
    if d.get('source_speech') not in (None,'narrator_only','diegetic_dialogue','silent_source'):bad.append('unknown explicit source speech treatment')
    if d.get('source_speech')=='narrator_only' and d.get('narration')!='spoken':bad.append('narrator-only recap requires spoken original source')
    if d.get('source_speech')=='silent_source' and d.get('narration')!='wordless':bad.append('silent source treatment conflicts with narration')
    if 'mix_requirements' in d:
        try:
            from finish import mix_requirements as MIX
            if MIX.declared(d['mix_requirements']) is None:raise ValueError('explicit mix requirements cannot be null')
        except (ValueError,TypeError,KeyError,ArithmeticError) as e:bad.append(str(e))
    if d.get('effects') is not True: bad.append('it gives up the sound effects: an intent answers for narration only')
    plan = read(R / c.project['plan']) if str(c.project.get('plan', '')).endswith('.json') else {}
    voiced = [f'{len(plan[k])} {k} in the plan' for k in ('narration', 'dialogue') if (plan or {}).get(k)] + [f'{i} on record' for i, a in A.items() if a['kind'] == 'narration'] + [f"the cue {q.get('id')} in {i}" for i, a in A.items() if a['kind'] == 'sound-plan' for q in (read(c.m.file(i)) or {}).get('cues', []) if q.get('kind') in VOICE]
    if d.get('narration') == 'wordless' and voiced: bad.append('it says wordless, and there is ' + ', '.join(voiced[:3]))
    F = [say('NAR-01', 'FAIL' if bad else 'PASS', c.id, '; '.join(bad) or f"{d['narration']}: {d['reason']}")]
    if d.get('narration') == 'wordless' and not bad: F += [say(r, 'NOT APPLICABLE', c.id, f"the film has no narration: {d['reason']}", reason=dict(type='wordless', text=d['reason'])) for r in ('NAR-02', 'NAR-03', 'CUT-01')]
    return F


def owed(m, project, final):
    """for studio/run.py: what the intent asks for and is not on record, in the form of Manifest.problems"""
    A = m.d['artifacts']; kinds = {a['kind'] for a in A.values()}; row = lambda code, text: dict(code=code, artifact='narration', gate='narration', detail=text)
    if not kinds & {'audio-intent', 'narration'} and not (final and kinds & {'soundtrack', 'rendered', 'video'}): return []
    said = meant(m)
    if said is None: return [row('AUDIO INTENT MISSING', 'nothing usable on record says whether this film is spoken or wordless (one file of kind audio-intent). Missing voice files are not an answer')]
    return [row('NARRATION MISSING', 'the film is meant to be spoken, and no narration set is on record: the voice, its text, the word times, the source list and the shot plan')] if said == 'spoken' and 'narration' not in kinds else []


def windows(words, plan, hz, rates):
    """for every change of shot: (from, to, first and last native tick between the two words, {rate: ticks it could cut on})"""
    W = words['words']; S = [s for b in plan['beats'] for s in b['shots']]; out = []; q = lambda x: Fraction(*x) if isinstance(x, list) else Fraction(x)
    for a, b in zip(S, S[1:]):
        n = a['word_range'][1]
        if not 0 < n < len(W): continue
        lo, hi = q(W[n - 1]['time'][1]) * hz, q(W[n]['time'][0]) * hz; lo, hi = -(-lo.numerator // lo.denominator), hi.numerator // hi.denominator
        out.append((a['id'], b['id'], lo, hi, {r: [t for t in range(lo, hi + 1) if t * r % hz == 0] for r in rates}))
    return out


def timing(c):
    d = json.loads(c.file.read_text()); have = {a['sha256']: i for i, a in ((p['id'], c.m.d['artifacts'][p['id']]) for p in c.m.d['artifacts'][c.id]['parents'])}
    lost = [k for k in SETS if d.get(k) not in have]
    if d.get('format') != 'narration-set-1' or lost: return [say('NAR-02', 'FAIL', c.id, f"not among its inputs on record: {', '.join(lost) or 'the set itself'}")]
    data = {k: c.m.file(have[d[k]]).read_bytes() for k in SETS}; hz = 240
    for i, a in c.m.d['artifacts'].items():
        if a['kind'] == 'motion': hz = (read(c.m.file(i)) or {}).get('hz', hz)
    try: out = AL.align(*(data[k] for k in SETS), {k: d[k] for k in SETS}, hz)
    except AL.AlignmentError as x:
        if not str(x).startswith('CUT-01'): return [say('NAR-02', 'FAIL', c.id, str(x))]
        W = [w for w in windows(json.loads(data['words']), json.loads(data['plan']), hz, AL.RATES)]; tight = [w for w in W if not set.intersection(*(set(v) for v in w[4].values()))]
        text = '; '.join(f"{a} to {b}: between the words lie ticks {lo} to {hi} of {hz} a second; " + ', '.join(f"{r}: {'tick ' + str(t[0]) if t else 'none'}" for r, t in by.items()) + ', all together: none' for a, b, lo, hi, by in tight)
        return [say('NAR-02', 'PASS', c.id, 'the voice and its word times fit the text'), dict(say('NAR-03', 'NEEDS REVIEW', c.id, 'nobody has listened yet'),evidence=dict(kind='declared',source='missing independent full narration witness')), say('CUT-01', 'FAIL', c.id, f"replan required ({text or str(x)}). The voice is not at fault; the delivered rates stay {', '.join(map(str, rates(c.project)))}", fault='replan')]
    slow = out['findings']
    from narration import source_review as SR
    try:
        witness=SR.verify(c.m,c.id)
        w=say('NAR-03','PASS' if witness else 'NEEDS REVIEW',c.id,
              'exact independently signed original PCM, words, timings and source meanings' if witness else 'missing complete independently signed source/word/timing witness')
        if not witness:w['evidence']['kind']='declared'
    except (Exception,SystemExit) as e:
        w=say('NAR-03','FAIL',c.id,'invalid current independent narration witness: '+str(e)[:300])
    return [say('NAR-02', 'NEEDS REVIEW' if slow else 'PASS', c.id, f"{len(out['words'])} words in {len(out['shots'])} shots" + (f"; {len(slow)} shots are spoken faster than the guideline" if slow else '')), w, say('CUT-01', 'PASS', c.id, f"cuts on ticks {[s['native_range'][0] for s in out['shots']][1:]}, a frame at every rate")]


def _r(id, department, inputs, control, fault): return dict(id=id, family='narration', purpose=WANT[id], applies_to=['studio'], inputs=inputs, unit='film', tolerance='exact', tolerance_source='exact comparison', department=department, severity='blocking', controls=['fall:' + control], faults=['fall:' + fault], checker='gates/voice.py')
REGISTRY = [_r('NAR-01', 'planning', ['audio-intent-1'], 'wordless', 'wordless with a voice'), _r('NAR-02', 'sound', ['narration-set-1'], 'spoken', 'spoken without a voice'), dict(_r('NAR-03', 'sound', ['narration-set-1'], 'spoken', ''), controls=['narration_source_review:test_signed_control'],faults=['narration_source_review:test_owner_not_reviewer','narration_source_review:test_changed_original_bytes']),
            _r('CUT-01', 'planning', ['narration-set-1'], 'spoken', 'no common cut')]

# Pure metadata regression exercising the optional exact authored mix fields.
next(r for r in REGISTRY if r['id']=='NAR-01')['controls'].append('sound_editorial:test_source_authored_mix_targets_two_native_scopes')
next(r for r in REGISTRY if r['id']=='NAR-01')['faults'].append('sound_editorial:test_source_authored_mix_targets_two_native_scopes')
