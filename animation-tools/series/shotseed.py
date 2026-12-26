"""SHOT-PLAN SEED: chapter manifest + panel analysis records -> a draft shot list a planner refines. Nothing is drawn or timed here.

  seed(M, cast=None, registry=None) -> dict(format, shots, excluded, gaps, unknowns, counts)
  recovery(seed, plan_file) -> dict          how much of a hand-written plan's structure the seed recovers (plan_file: a SHOTS=[...] python file)

One candidate shot per analysed art panel, in reading order, except that neighbouring panels with no people in them (pure effect or
scenery) are one shot. A panel with no analysis record (speech bubble, fragment) is carried on the shot the original project's review
transferred it to, else the art panel before it. Credits are excluded with the reason.
Each shot: id, order, source_panels, actors [{actor, entity, level, confidence, box, basis}], unresolved (figures the cast does not name),
location, action_tags, effects, props, lines, carried, size, recap_ref, and explicit nulls for what only a planner can decide.
  known from the source     source_panels, actors found by the cast's own words in the record, effects/props kinds, lines
  inferred (marked)         size (from how much of the panel the largest figure fills), action_tags (words of the record's action text)
  unknown (None)            camera, move, duration, angle, beat, why. The recap's seconds are carried as recap_ref for reference only:
                            they are narration timing, not shot duration.
gaps: places between two shots where the named people present change; a planner may need a new drawing there. A weak hint: the seed
does not invent those shots, and a gap is not a shot."""
import json, re, runpy
from pathlib import Path
from .core import sha_obj, long
from .adapters import match_actor

FORMAT = 'shot-seed-1'
FX = ('energy_magic', 'fire', 'smoke_dust', 'speed_lines', 'blood', 'debris', 'light_source', 'sky_weather'); PROPS = ('weapon', 'prop')
TAGS = dict(run=r'\brun|sprint|dash|charg', fall=r'\bfall|collaps|topple|drop(s|ped|ping)?\b|slump', catch=r'\bcatch|caught|support(s|ing)?\b|carr(y|ies|ying)|prop(s|ping)? up', hold=r'\bhold|grip|grasp|clutch|grab',
            reach=r'\breach|stretch|extend(s|ing)? (an? |his |her |the )?(arm|hand)', shout=r'\bshout|yell|scream|cry(ing)? out|roar', speak=r'\bspeak|talk|say(s|ing)?\b|address', look=r'\blook|stare|gaze|glanc|watch|turn(s|ing)? (his|her|the) head',
            strike=r'\bstrik|slash|punch|kick|stab|swing|attack|hit(s|ting)?\b', explode=r'\bexplo|blast|burst|erupt|detonat', bleed=r'\bbleed|cough(s|ing)? (up )?blood|vomit|spit', cough=r'\bcough', brace=r'\bbrac|strain|resist|dig(s|ging)? in|crouch',
            thrown=r'\bthrown|hurl|flung|blown|knocked', stagger=r'\bstagger|stumbl|sway|limp', kneel=r'\bkneel|on (his|her|one|both) knees?', lie=r'\blying|lies\b|prone|sprawl', stand=r'\bstand', walk=r'\bwalk|step(s|ping)?\b|approach', fly=r'\bfl(y|ies|ying)|hover|float|soar', pull=r'\bpull|drag|suck|drawn in')
def _load(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def _box(b):
    if isinstance(b, str):
        try: b = json.loads(b)
        except ValueError: return None
    return [float(x) for x in b] if isinstance(b, (list, tuple)) and len(b) == 4 else None
def _size(box):
    """Shot size guessed from the share of the panel's height the figure's box fills. Marked inferred; a cropped figure reads closer than it is."""
    if not box: return None
    h = box[3] - box[1]; w = box[2] - box[0]
    return 'close' if h >= 85 and w >= 55 else 'medium' if h >= 60 else 'full' if h >= 30 else 'wide'
def _tags(text): t = (text or '').lower(); return sorted(k for k, rx in TAGS.items() if re.search(rx, t))

def seed(M, cast=None, registry=None):
    cast = cast or {}; P = M['panels']; shots = []; excluded = []; pending = []; by = {}
    ent = {}
    if registry:
        for a in cast: e = registry.find(a); ent[a] = e and e['id']
    for p in P:
        if p['role'] == 'credits': excluded.append(dict(panel=p['short'], reason='credits page: no story')); continue
        if not p.get('analysis'):
            if p['role'] in ('art', None): excluded.append(dict(panel=p['short'], reason='art panel with no analysis record: it cannot be seeded until it is analysed', verdict='NEEDS REVIEW'))
            else: pending.append(p)
            continue
        r = _load(p['analysis']['path']); A = []; un = []
        for c in r.get('characters') or []:
            a = match_actor(c.get('who'), cast); b = _box(c.get('box')); lv = (cast.get(a) or {}).get('level')
            if a and lv != 3:
                if a not in [x['actor'] for x in A]: A.append(dict(actor=a, entity=ent.get(a), level=lv, confidence=c.get('confidence'), box=b, basis="the cast's word for them is in the record"))
            else: un.append(dict(who=c.get('who'), group=a, confidence=c.get('confidence'), box=b))
        kinds = {}
        for e in r.get('elements') or []: kinds[e.get('kind')] = kinds.get(e.get('kind'), 0) + 1
        lines = {}
        for t in r.get('text') or []: lines[t.get('kind') or 'unknown'] = lines.get(t.get('kind') or 'unknown', 0) + 1
        big = max((x['box'] for x in A if x['box']), key=lambda b: (b[3] - b[1]) * (b[2] - b[0]), default=None)
        act = ' '.join(str(c.get(k) or '') for c in r.get('characters') or [] for k in ('action_now', 'pose')) + ' ' + ' '.join(r.get('what_must_move') or []) + ' ' + str(r.get('forces_and_direction') or '')
        one = dict(panel=p, actors=A, unresolved=un, people=bool(r.get('characters')), effects={k: v for k, v in sorted(kinds.items()) if k in FX}, props=sorted({e.get('name') for e in r.get('elements') or [] if e.get('kind') in PROPS and e.get('name')}),
                   lines=lines, tags=_tags(act), size=_size(big), agrees=p['analysis'].get('agrees', True), setting=r.get('setting'), changed=bool((r.get('change_since_previous_panel') or '').strip()), unsure=len(r.get('unsure_about') or []))
        if shots and not one['people'] and not shots[-1]['parts'][-1]['people'] and shots[-1]['parts'][-1]['panel']['page'] == p['page'] and shots[-1]['parts'][-1]['panel']['order'] == p['order'] - 1:
            shots[-1]['parts'].append(one)
        else: shots.append(dict(parts=[one], carried=[]))
        by[p['id']] = shots[-1]
    for p in pending:                                             # bubbles and fragments ride on a shot
        to = by.get(p.get('transfer_to')); how = "the original project's review transferred it"
        if to is None:
            prev = [s for s in shots if s['parts'][0]['panel']['order'] < p['order']]; to = prev[-1] if prev else (shots[0] if shots else None); how = 'the art panel before it'
        if to is None: excluded.append(dict(panel=p['short'], reason='no art panel to carry it', verdict='NEEDS REVIEW')); continue
        to['carried'].append(dict(panel=p['short'], role=p['role'], lines=p['record']['lines'], onto_by=how))
    out = []; gaps = []
    for n, s in enumerate(shots):
        A = []; U = []; eff = {}; props = set(); lines = {}; tags = set()
        for o in s['parts']:
            for a in o['actors']:
                if a['actor'] not in [x['actor'] for x in A]: A.append(a)
            U += o['unresolved']; props |= set(o['props']); tags |= set(o['tags'])
            for k, v in o['effects'].items(): eff[k] = eff.get(k, 0) + v
            for k, v in o['lines'].items(): lines[k] = lines.get(k, 0) + v
        first = s['parts'][0]; segs = [g for o in s['parts'] for g in o['panel']['narration']['segments']]
        sh = dict(id=f'S{n + 1:03d}', order=n, source_panels=[o['panel']['short'] for o in s['parts']], source=[dict(panel=o['panel']['short'], crop_sha256=(o['panel'].get('crop') or {}).get('sha256'), record_sha256=o['panel']['analysis']['sha256']) for o in s['parts']],
                  actors=A, unresolved=U, people=any(o['people'] for o in s['parts']),
                  location=dict(entity=None, status='unknown', hint=first['setting']), action_tags=dict(value=sorted(tags), status='inferred', basis="words of the record's action text"),
                  effects=eff, props=sorted(props), lines=lines, carried=sorted(s['carried'], key=lambda c: c['panel']),
                  size=dict(value=first['size'], status='inferred' if first['size'] else 'unknown', basis='share of the panel the largest named figure fills' if first['size'] else None),
                  recap_ref=dict(segments=[g['id'] for g in segs], seconds=round(sum((g['end'] or 0) - (g['start'] or 0) for g in segs), 2) if segs else None, note='narration timing of the recap: reference only, not the shot duration'),
                  record_agrees=all(o['agrees'] for o in s['parts']),
                  camera=None, move=None, angle=None, duration=None, beat=None, why=None, unknowns=['camera', 'move', 'angle', 'duration', 'beat', 'why', 'location.entity'] + ([] if first['size'] else ['size']), status='draft-seed')
        if not sh['record_agrees']: sh['verdict'] = 'NEEDS REVIEW'; sh['unknowns'].append('everything read from the record: it was made from a different cut of the page than this panel id now holds (INT-05)')
        out.append(sh)
    for a, b in zip(out, out[1:]):
        na = {x['actor'] for x in a['actors']}; nb = {x['actor'] for x in b['actors']}; ch = next(s for s in shots if s['parts'][0]['panel']['short'] == b['source_panels'][0])['parts'][0]['changed']
        if na != nb: gaps.append(dict(after=a['id'], before=b['id'], between=[a['source_panels'][-1], b['source_panels'][0]], enter=sorted(nb - na), leave=sorted(na - nb), record_says_change=ch))
    S = dict(format=FORMAT, series_id=M['series_id'], chapter=M['chapter'], manifest_sha256=M['manifest_sha256'], shots=out, excluded=excluded, gaps=gaps,
             unknowns=['every shot: camera, move, angle, duration, beat, why', 'shots the source does not draw (gap fills) are not proposed; see gaps'],
             counts=dict(shots=len(out), panels_in_shots=sum(len(s['source_panels']) for s in out), carried=sum(len(s['carried']) for s in out), excluded=len(excluded), gaps=len(gaps),
                         with_named_actors=sum(1 for s in out if s['actors']), with_unresolved_figures=sum(1 for s in out if s['unresolved']), no_people=sum(1 for s in out if not s['people']), record_disagrees=sum(1 for s in out if not s['record_agrees'])))
    S['seed_sha256'] = sha_obj(S); return S

def _plan_actors(s):
    A = {s.get('focus')} | set(s.get('extra') or [])
    for k in ('contact', 'meet'): A |= {x[0] for x in s.get(k) or []}
    for k in ('enter', 'exit'): A |= {(x['who'] if isinstance(x, dict) else x) for x in s.get(k) or []}
    return {a for a in A if a}
def recovery(S, plan_file):
    """Compare a seed with a hand-written shot plan (a python file defining SHOTS, each with id, panel ('new' or ids), focus, extra...).
    Honest by construction: a plan shot staged from no panel ('new') cannot be recovered from panels and is counted as not recovered."""
    plan = runpy.run_path(str(plan_file)); SH = plan['SHOTS']; ids = lambda s: [x.strip() for x in str(s.get('panel') or '').split(',') if re.fullmatch(r'\d{3}_\d{3}', x.strip())]
    staged = [s for s in SH if ids(s)]; new = [s for s in SH if not ids(s)]; used = [p for s in staged for p in ids(s)]
    lo, hi = min(used), max(used); inr = [s for s in S['shots'] if any(lo <= p <= hi for p in s['source_panels'])]; rows = []; tp = fp = fn = 0; exact = part = 0; pos = []
    for s in staged:
        want = set(ids(s)); hit = [x for x in inr if want & set(x['source_panels'])]; m = 'exact' if any(set(x['source_panels']) == want for x in hit) else 'partial' if hit else 'none'
        exact += m == 'exact'; part += m == 'partial'; pa = _plan_actors(s); sa = {a['actor'] for x in hit for a in x['actors']}
        if hit: tp += len(pa & sa); fp += len(sa - pa); fn += len(pa - sa); pos.append(min(x['order'] for x in hit))
        rows.append(dict(shot=s['id'], panels=sorted(want), match=m, seed=[x['id'] for x in hit], plan_actors=sorted(pa), seed_actors=sorted(sa), missing=sorted(pa - sa), extra=sorted(sa - pa)))
    seeded = {p for x in S['shots'] for p in x['source_panels']} | {c['panel'] for x in S['shots'] for c in x['carried']}
    unused = [x['id'] for x in inr if not set(x['source_panels']) & set(used)]
    gapped = 0                                                   # a 'new' shot counts as hinted when the seed flags a gap between the staged panels on either side of it
    for s in new:
        k = SH.index(s); before = next((ids(x)[-1] for x in reversed(SH[:k]) if ids(x)), None); after = next((ids(x)[0] for x in SH[k + 1:] if ids(x)), None)
        gapped += any((before is None or g['between'][0] >= before) and (after is None or g['between'][1] <= after) for g in S['gaps'])
    n = len(SH)
    return dict(plan=str(plan_file), plan_shots=n, staged_from_panels=len(staged), new_drawings=len(new), panel_range=[lo, hi], seed_shots_in_range=len(inr),
                shots_exact=exact, shots_partial=part, shots_missed=len(staged) - exact - part, shot_recovery_of_staged=round((exact + part) / len(staged), 3) if staged else None,
                shot_recovery_of_all=round((exact + part) / n, 3), exact_of_all=round(exact / n, 3), new_shots_recovered=0, new_shots_in_a_flagged_gap=gapped,
                source_panels_in_plan=len(set(used)), source_panels_seeded=len(set(used) & seeded), actors=dict(right=tp, missing=fn, extra=fp, recall=round(tp / (tp + fn), 3) if tp + fn else None, precision=round(tp / (tp + fp), 3) if tp + fp else None,
                note='over the plan shots the seed matched; plan actors = focus, extra and the people in contact, meet, enter, exit'),
                order_kept=pos == sorted(pos), seed_shots_the_plan_does_not_use=unused, rows=rows)
