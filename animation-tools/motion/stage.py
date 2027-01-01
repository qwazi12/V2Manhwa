"""STAGE-1: the small typed input of the movement solver, and the adapter that makes one from a plan-2 plan.

{format: "stage-1", hz: [240, 1], samples_n,                         samples_n counts both ends; the last index divides by 10, 5 and 4
 people:   [{id, skeleton, at: [x, z], surface, facing, posture}]     skeleton: a key given on the command line; facing: degrees from +z, + to own left
 things:   [{id, shape: {kind: "prism", sides, radius, height} | {kind: "box", size: [x, y, z]}, mass: {value|null, source},
             at: {surface, p: [x, z]} | {held_by, hand: "L"|"R"}}]
 objects:  [{id, static: true, p: [x, y, z], q: [w, x, y, z]}]
 surfaces: [{id, object, material, friction: {value|null, source}, local: [[x, y, z], ...]}]      finite, convex, planar; there is no endless floor
 wind, tracks: null | records of other tools (the air and the actor-state modules): carried into the movement file unchanged, never read here
 requests: [{id, actor, verb, i: [a, b], phases: {name: [a, b]}, target, recipient, part, params}]  native sample indexes, both ends included
 shots:    [{id, i: [a, b], size, angle, move, lens, subject: [ids], axis: {left, right} | null}]
 declared: [{field, value, reason}]      a value nobody measured: the solver uses it and says so; the gates answer NEEDS REVIEW
 unresolved: [{field, why}]}             a value nobody gave: a stage with one that the solver needs is refused

target: {point: [x, y, z]} | {place: [x, z]} | {person, part, patch} | {thing} | {facing: degrees} | {distance: metres} | null
Right-handed, y up, metres. Time is a whole sample index; rates are fractions. All clock arithmetic is grey3d/motion3_clock.py (one clock)."""
import hashlib, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:sys.path.insert(0,str(HERE.parent))
for _f in ('grey3d',):
    if str(HERE.parent / _f) not in sys.path: sys.path.insert(0, str(HERE.parent / _f))
from motion3_clock import ClockError, MotionClock, exact_index, rational, integer          # noqa: E402

FORMAT = 'stage-1'; HZ = [240, 1]; EXPORTS = (24, 48, 60)
POSTURES = ('standing', 'crouching','sitting')
SIZES = ('extreme close-up', 'insert', 'close-up', 'medium', 'over-shoulder', 'full', 'wide', 'extreme wide'); ANGLES = ('eye', 'high', 'low')
MOVES = ('static', 'dolly in', 'dolly out', 'boom', 'truck', 'tilt', 'pan', 'zoom', 'tracking')
# plan-2 verb -> the action of this engine. General body verbs only; a verb with no entry is listed as unresolved, never guessed.
VERB = dict(point='point',bow='bow',wave='wave',jump='grounded_jump',walk='walk', run='run', stop='stop', step='plant', brace='brace', crouch='crouch', sit='sit_down', slip='slip', fall='fall', rise='stand_up', recover='recover', reach='reach', grip='grab', hold='support',
            pull='pull', release='release', carry='carry', look='look', notice='look', nod='nod', turn='turn', wait='idle', breathe='idle', give='give', offer='give', take='grab', drop='release')


def clock(stage):
    """the one clock of a stage; it refuses a length that 24, 48 and 60 frames a second do not all divide"""
    c = MotionClock(stage.get('hz'), stage.get('samples_n'))
    for fps in EXPORTS: c.export_step(fps)
    return c


def number(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def vec(v, n): return isinstance(v, (list, tuple)) and len(v) == n and all(number(x) for x in v)
def span(v, last): return isinstance(v, (list, tuple)) and len(v) == 2 and all(type(x) is int for x in v) and 0 <= v[0] <= v[1] <= last
def known(m): return isinstance(m, dict) and number(m.get('value')) and str(m.get('source') or '').strip() != ''


def prop_material(v):
    """Explicit metric material identity and exact independent source pin.
    No inferred material. Source authority remains a downstream gate."""
    if not (isinstance(v,dict) and set(v)=={'id','source','sha256'} and isinstance(v['id'],str) and v['id'].strip() and v['id'] not in ('unknown','not stated') and isinstance(v['source'],str) and v['source'].strip() and isinstance(v['sha256'],str) and len(v['sha256'])==64 and all(x in '0123456789abcdef' for x in v['sha256'])):
        raise ValueError('prop material requires exact id, source and SHA256')
    return dict(v)


def problems(stage, verbs=()):
    """why this stage cannot be solved; empty when it can. Unknown mass and friction are allowed: they stay unknown."""
    if not isinstance(stage, dict) or stage.get('format') != FORMAT: return [f'it is not {FORMAT} data']
    try: last = clock(stage).terminal_i
    except ClockError as x: return [f'clock: {x}']
    if rational(stage['hz']) != rational(HZ): return [f'native rate is {stage["hz"]}; the solver works at {HZ}']
    P = [f"unresolved: {u.get('field')} ({u.get('why')})" for u in stage.get('unresolved') or []]
    ids = lambda k: [r.get('id') for r in stage.get(k) or [] if isinstance(r, dict)]
    for k in ('people', 'things', 'objects', 'surfaces', 'requests', 'shots'):
        if not isinstance(stage.get(k), list) or not all(isinstance(r, dict) and isinstance(r.get('id'), str) and r['id'] for r in stage[k]): P.append(f'{k}: a list of records with ids is needed')
        elif len(set(ids(k))) != len(ids(k)): P.append(f'{k}: an id is used twice')
    if P: return P
    if set(ids('people'))&set(ids('things')) or set(ids('objects'))&set(ids('things')) or set(ids('people'))&set(ids('objects')): P.append('person, prop and world object IDs collide')
    if not stage['people']: P.append('nobody is on the stage')
    objects = {o['id']: o for o in stage['objects']}; surfaces = {s['id']: s for s in stage['surfaces']}; people = set(ids('people')); things = set(ids('things'))
    for o in stage['objects']:
        if o.get('static') is not True or not vec(o.get('p'), 3) or not vec(o.get('q'), 4) or abs(sum(v*v for v in o['q'])-1)>1e-6: P.append(f"object {o['id']}: a static object with p and q is needed (moving ground is not built)")
    for s in stage['surfaces']:
        if s.get('object') not in objects: P.append(f"surface {s['id']}: its object is not on the stage")
        if not (isinstance(s.get('local'), list) and len(s['local']) >= 3 and all(vec(p, 3) for p in s['local'])): P.append(f"surface {s['id']}: a finite polygon of three points or more is needed")
        if not isinstance(s.get('friction'), dict) or s['friction'].get('value') is not None and (not known(s['friction']) or s['friction']['value']<0): P.append(f"surface {s['id']}: friction must be stated as a value with its source, or as null")
        if 'material_source' in s:
            try:
                if prop_material(s['material_source'])['id']!=s.get('material'):raise ValueError('surface material identity differs from source')
            except (ValueError,TypeError,KeyError) as e:P.append(f"surface {s['id']}: {e}")
    for p in stage['people']:
        if not isinstance(p.get('skeleton'), str): P.append(f"{p['id']}: no skeleton is named")
        if not vec(p.get('at'), 2) or p.get('surface') not in surfaces or not number(p.get('facing')): P.append(f"{p['id']}: a place [x, z] on a surface of the stage and a facing are needed")
        if 'source_living' in p:
            from motion import living_continuity as LC
            try:
                if not LC.valid(p,stage,last):P.append(f"{p['id']}: malformed source living continuity scope")
            except (ValueError,TypeError,KeyError,AttributeError):P.append(f"{p['id']}: malformed source living continuity scope")
        if p.get('posture') not in POSTURES: P.append(f"{p['id']}: posture {p.get('posture')!r} is not built")
    if any(p.get('posture')=='sitting' for p in stage['people']) or 'supported_posture' in stage:
        try:
            from motion import posture_stage as PS
            PS.validate(stage)
        except (ValueError,TypeError,KeyError,StopIteration,ArithmeticError) as e:P.append('supported posture: '+str(e))
    initial_hands={}
    for t in stage['things']:
        sh, at = t.get('shape') or {}, t.get('at') or {}
        if not (sh.get('kind') == 'prism' and type(sh.get('sides')) is int and 4 <= sh['sides'] <= 12 and number(sh.get('radius')) and sh['radius']>0 and number(sh.get('height')) and sh['height']>0 or sh.get('kind') == 'box' and vec(sh.get('size'), 3) and all(x>0 for x in sh['size'])): P.append(f"thing {t['id']}: its shape is not a prism or a box with sizes")
        if not isinstance(t.get('mass'), dict) or t['mass'].get('value') is not None and (not known(t['mass']) or t['mass']['value']<=0): P.append(f"thing {t['id']}: mass must be stated as a value with its source, or as null")
        if 'material_source' in t:
            try:
                if prop_material(t['material_source'])['id']!=t.get('material'):raise ValueError('prop material identity differs from source')
            except ValueError as exc:P.append(f"thing {t['id']}: {exc}")

        if not (at.get('surface') in surfaces and vec(at.get('p'), 2) or at.get('held_by') in people and at.get('hand') in ('L', 'R')): P.append(f"thing {t['id']}: it lies on no surface and is in no hand")
        if at.get('held_by') in people and at.get('hand') in ('L','R'):
            key=(at['held_by'],at['hand'])
            if key in initial_hands:P.append(f"thing {t['id']}: initial hand {key} already holds {initial_hands[key]}; no multiple-object grip solver")
            initial_hands[key]=t['id']
    if 'passive_supports' in stage:
        from motion import passive_support as PP
        try:PP.stage_record(stage)
        except (ValueError,KeyError,TypeError,StopIteration) as e:P.append('passive support: '+str(e))
    for k in ('wind', 'tracks'):
        if stage.get(k) is not None and not isinstance(stage[k], (dict, list)): P.append(f'{k}: a record of another tool, or nothing')
    for r in stage['requests']:
        if r.get('actor') not in people: P.append(f"request {r['id']}: actor {r.get('actor')!r} is not on the stage")
        if verbs and r.get('verb') not in verbs: P.append(f"request {r['id']}: no action called {r.get('verb')!r}")
        if not span(r.get('i'), last) or r['i'][0] == r['i'][1]: P.append(f"request {r['id']}: i {r.get('i')!r} is not a stretch of samples of this stage")
        elif not all(span(v, last) and r['i'][0] <= v[0] and v[1] <= r['i'][1] for v in (r.get('phases') or {}).values()): P.append(f"request {r['id']}: a phase lies outside the request")
        t = r.get('target')
        if t is not None and not (isinstance(t, dict) and (vec(t.get('point'), 3) or vec(t.get('place'), 2) or t.get('person') in people or t.get('thing') in things or number(t.get('facing')) or number(t.get('distance')))): P.append(f"request {r['id']}: target {t!r} names nothing on the stage")
        if r.get('recipient') is not None and r['recipient'] not in people: P.append(f"request {r['id']}: recipient {r['recipient']!r} is not on the stage")
        if r.get('verb')=='elevated_step':
            from motion import elevated_step as ES
            try:
                q=r['params']['elevated_step'];ES.validate(q);ES.prism(stage,q)
                if q['plan_sha256']!=stage['source']['plan_sha256'] or q['action']!=r['id'] or q['actor']!=r['actor']:P.append(f"request {r['id']}: stale/foreign elevated step source")
            except (ValueError,KeyError,TypeError,StopIteration,ArithmeticError):P.append(f"request {r['id']}: missing exact calibrated elevated step geometry")
        if r.get('verb')=='grounded_jump':
            from motion import grounded_jump as GJ
            try:
                q=r['params']['grounded_jump'];GJ.validate(q)
                if q['plan_sha256']!=stage['source']['plan_sha256'] or q['action']!=r['id'] or q['actor']!=r['actor'] or q['surface'] not in surfaces:P.append(f"request {r['id']}: stale/foreign stationary jump")
            except (ValueError,KeyError,TypeError):P.append(f"request {r['id']}: missing exact stationary jump calibration")
        if r.get('verb')=='turn' and (r.get('params') or {}).get('grounded_target_turn') is not None:
            from motion import grounded_turn as GT
            try:GT.stage_record(stage,r)
            except (ValueError,KeyError,TypeError,StopIteration):P.append(f"request {r['id']}: missing exact source-bound grounded target turn")
        if r.get('verb')=='point':
            from motion import hand_point as HP
            try:HP.stage_record(stage,r)
            except (ValueError,KeyError,TypeError,StopIteration,ArithmeticError):P.append(f"request {r['id']}: missing exact independently authored source indicative point")
        if r.get('verb')=='bow':
            from motion import standing_bow as SB
            try:SB.stage_record(stage,r)
            except (ValueError,KeyError,TypeError,StopIteration,ArithmeticError):P.append(f"request {r['id']}: missing exact independently calibrated standing bow")
        if r.get('verb')=='wave':
            from motion import hand_wave as HW
            try:HW.stage_record(stage,r)
            except (ValueError,KeyError,TypeError,StopIteration,ArithmeticError):P.append(f"request {r['id']}: missing exact independently calibrated source wave")
        if r.get('verb')=='crouch':
            from motion import grounded_crouch as GC
            try:
                q=r['params']['grounded_crouch']
                if q['format']!=GC.FORMAT or q['plan_sha256']!=stage['source']['plan_sha256'] or q['action']!=r['id'] or q['actor']!=r['actor'] or q['surface'] not in surfaces:
                    P.append(f"request {r['id']}: stale/foreign source-bound grounded crouch contract")
            except (KeyError,TypeError):P.append(f"request {r['id']}: missing exact source-bound grounded crouch contract")
    try:
        from motion import locomotion_chain as LC
        claimed=set()
        for q in stage['requests']:
            record=(q.get('params') or {}).get(LC.PARAM)
            if record is None:continue
            rows,_,_=LC.chain(stage,record);ids={v['id'] for v in rows}
            if q['id']!=rows[0]['id'] or claimed&ids:raise ValueError('overlapping/foreign locomotion-chain author')
            claimed|=ids
    except (ValueError,TypeError,KeyError,StopIteration,ArithmeticError):P.append('locomotion chain: missing exact calibrated source/native route')
    try:
        from motion import elevated_step as ES
        ES.sequence(stage)
    except (ValueError,KeyError,TypeError,IndexError) as e:P.append('elevated source sequence: '+str(e))
    from motion import narrator_disposition as ND
    if any(r.get('verb')=='narrator_recount' for r in stage['requests']) or 'source_performance' in stage:
        try:
            if not ND.native_stage_scope(stage):P.append('narrator source performance request does not match explicit reviewed source/body scope')
        except (ValueError,TypeError,KeyError,AttributeError):P.append('malformed narrator source performance scope')
    next_i=0
    for s in stage['shots']:
        if not span(s.get('i'), last) or s['i'][0]!=next_i or s['i'][1]<=next_i or any(s['i'][0]%clock(stage).export_step(fps) or s['i'][1]%clock(stage).export_step(fps) for fps in EXPORTS) or s.get('size') not in SIZES or s.get('angle') not in ANGLES or s.get('move') not in MOVES or not number(s.get('lens')): P.append(f"shot {s['id']}: i, size, angle, move and lens are needed")
        if span(s.get('i'),last): next_i=s['i'][1]
        held_weather=any(q.get('field')==f"shots.{s['id']}.weather_obligation" and q.get('value',{}).get('i')==s.get('i') and q.get('value',{}).get('physical_status')=='HOLD' for q in stage.get('declared',[]))
        subjects=people|things|({'world'} if held_weather else set())
        if not (isinstance(s.get('subject'), list) and s['subject'] and len(s['subject'])==len(set(s['subject'])) and all(x in subjects for x in s['subject'])): P.append(f"shot {s['id']}: its subject is not on the stage")
    if next_i!=last: P.append('shot ranges must partition the native timeline ending at its terminal')
    return P


def load(path): return json.loads(Path(path).read_text(encoding='utf-8'))


# ---- plan-2 -> stage-1 -----------------------------------------------------------------------------------------------------------
def visual_only(plan,a):
    """One exact no-effect connective is time to see the source, not motion.

    The source action(s) and effect-free visual hold must be on the actual
    shot ledger. Unknown or physical world actions are never classified here.
    """
    if not (a.get('verb')==a.get('read_as')=='show' and a.get('actor')=='world' and a.get('role')=='connecting' and a.get('event') is None and a.get('prov',{}).get('kind')=='inferred' and a['prov'].get('from') and not any(a.get(k) for k in ('target','recipient','target_part','affects','words','expression','hand','because_of','manner','mutual','arrives'))):return False
    by={b['id']:b for b in plan.get('actions',[])}
    if not all(r in by and by[r]['unit']==a['unit'] and by[r]['role']=='told' for r in a['prov']['from']):return False
    if not a.get('relations') or not all(r.get('type')=='once' and r.get('to') in by for r in a['relations']):return False
    T=plan.get('timing',{}).get('actions',{}).get(a['id'],{}).get('f')
    return bool(T and any(a['id'] in s.get('actions',[]) and a['unit'] in s.get('units',[]) and s['f'][0]<=T[0]<s['f'][1] for s in plan.get('shots',[])))

def event_side(plan,a):
    """Exact source action's physical hand phrase; not a material proof."""
    sys.path.insert(0,str(HERE.parent)) if str(HERE.parent) not in sys.path else None
    from plan.prop_semantics import hand_evidence
    try:
        actions={b.get('event'):b for b in plan.get('actions',[]) if b.get('role')=='told'}
        records=[dict(e,prov=actions[e['id']]['prov']) for e in plan['reader']['events']]
        evt=next(e for e in records if e['id']==a.get('event'))
        return hand_evidence(plan['source'],dict(events=records,account=plan['reader']['account']),evt)
    except (KeyError,StopIteration,TypeError):return None

def hand_insert_contract(plan,shot):
    """Explicit source hands for a planned actor detail insert; never whole body."""
    if shot.get('size')!='insert' or shot.get('part')!='hands':return None
    who=shot.get('focus')
    if who not in {x['id'] for x in plan['characters']}:return None
    if any(x!=who and x in {y['id'] for y in plan['characters']} for x in shot.get('extra',[])):return None
    a,b=shot['f'];T=plan['timing']['actions'];rows=[]
    for x in plan['actions']:
        if x['actor']!=who or x['role']!='told':continue
        l,r=T[x['id']]['f']
        if l>=b or r<=a:continue
        h=event_side(plan,x)
        if h and h.get('hand') in ('left','right'):
            rows.append(dict(action=x['id'],side='L' if h['hand']=='left' else 'R'))
        elif x.get('verb')=='release':
            from plan import approach
            witnesses=[]
            for a0 in plan['actions']:
                if a0.get('verb')!='reach' or a0.get('actor')!=who:continue
                q,_=approach.supported_reach(plan,a0['id'])
                if q and q.get('release')==x['id'] and q.get('hand') in ('Lhand','Rhand'):witnesses.append(q)
            if len(witnesses)==1:
                q=witnesses[0];rows.append(dict(action=x['id'],side=q['hand'][0],continued_from=q['grip'],exact_source=q['source']))
    if not rows:
        # A long source-derived detail beat can be split into adjacent shots.
        # Carry its exact framing subject/hand, never fabricate a new action.
        shots=plan.get('shots',[]);at=next((i for i,v in enumerate(shots) if v.get('id')==shot.get('id')),None)
        if at is None or at==0:return None
        prev=shots[at-1]
        if not (prev.get('f',[None,None])[1]==a and all(prev.get(k)==shot.get(k) for k in ('focus','part','size','why')) and set(prev.get('units',[]))&set(shot.get('units',[]))):return None
        # A different source hand event in the intervening shot cannot be
        # silently erased by the inherited framing.
        if any(x.get('actor')==who and x.get('role')=='told' and a<=T[x['id']]['f'][0]<b for x in plan['actions']):return None
        q=hand_insert_contract(plan,prev)
        if q is None:return None
        return dict(format='hand-insert-1',actor=who,sides=q['sides'],actions=q['actions'],continued_from_shot=prev['id'])
    return dict(format='hand-insert-1',actor=who,sides=sorted({x['side'] for x in rows}),actions=rows)

def straight_prop_phases(verb, timing, at, supplied):
    """Source effect selects the native transition, not generic phase shares.
    The last full grip tick precedes release, and the opening transition (residual shallow contact may be measured)
    and withdrawal must fit inside the existing source action window.
    Explicit incompatible layout phases are refused, never silently retimed.
    """
    a,b=map(at,timing['f']);e=at(timing['effect'])
    if not isinstance(supplied,dict):raise ValueError('explicit native material phases must be an object')
    if verb=='grab':
        if supplied:
            result=supplied
        else:
            midpoint=a+(e-a)//3
            result=dict(approach=[a,midpoint],close=[midpoint,e],hold=[e,b])
        valid=result.get('close',[None,None])[1]==e
    elif verb=='prop_lift':
        result=supplied or {'take_load':[a,e-1],'raise':[e-1,b]}
        valid=result.get('raise',[None,None])[0]==e-1
    elif verb=='prop_place':
        result=supplied or dict(lower=[a,e],unload=[e,b])
        valid=result.get('lower',[None,None])[1]==e
    elif verb=='release':
        midpoint=e-1+(b-e+1)//2
        result=supplied or dict(open=[e-1,midpoint],withdraw=[midpoint,b])
        valid=result.get('open',[None,None])[0]==e-1
        # Opening phase cannot start at the request's beginning: prior ticks
        # are an explicit stationary, unloaded, still-closed hold.
        result=dict(result)
        if a<e-1:
            result.setdefault('hold_before_open',[a,e-1])
    else:raise ValueError('unsupported source transport transition')
    from motion.actions import PHASES
    names=('hold_before_open','open','withdraw') if 'hold_before_open' in result else PHASES[verb]
    cursor=a
    if not valid or set(result)!=set(names):raise ValueError('native '+verb+' phases contradict exact source effect '+str(e))
    for name in names:
        v=result[name]
        if not isinstance(v,list) or len(v)!=2 or any(type(x)is not int for x in v) or v[0]!=cursor or v[1]<=cursor:raise ValueError('native '+verb+' phases must be ordered, contiguous and nonempty')
        if name in ('take_load','raise','lower','unload','open','close') and v[1]-v[0]<24:raise ValueError('source effect leaves insufficient 0.1s native material transition')
        cursor=v[1]
    if cursor!=b:raise ValueError('native '+verb+' phases do not cover exact source window')
    return result


def initial_source_side(plan,prop,who,hand):
    """Single exact source side, not independent grip approval."""
    rows=[r for r in plan.get('reader',{}).get('initial_ownership',[]) if r.get('target')==prop]
    if len(rows)!=1:return False
    r=rows[0];h=r.get('hand_source') or {};want={'L':'left','R':'right'}.get(hand)
    if not (r.get('actor')==who and r.get('authority')=='SOURCE_EXPLICIT' and r.get('hand_authority')=='SOURCE_EXPLICIT' and r.get('physical_status')=='SOURCE_SIDE_ONLY' and r.get('hand')==h.get('hand')==want and r.get('bookkeeping_hands')==[hand+'hand'] and r.get('event')==h.get('event')):return False
    unit=next((u for u in plan.get('source',{}).get('units',[]) if u['id']==h.get('unit')),None)
    span=h.get('span');events=[e for e in plan['reader'].get('events',[]) if e['id']==r.get('event') and e['actor']==who and e['target']==prop and e.get('own_hand')==want and e['unit']==h.get('unit')]
    if not (unit and len(events)==1 and isinstance(span,list) and len(span)==2 and all(type(i) is int for i in span) and 0<=span[0]<span[1]<=len(unit['text']) and unit['text'][slice(*span)]==h.get('quote')):return False
    sys.path.insert(0,str(HERE.parent)) if str(HERE.parent) not in sys.path else None
    from plan.prop_semantics import HAND,hand_evidence
    m=HAND.fullmatch(h['quote'])
    actions={a.get('event'):a for a in plan.get('actions',[]) if a.get('role')=='told'}
    try:
        records=[dict(e,prov=actions[e['id']]['prov']) for e in plan['reader']['events']]
        evt=next(e for e in records if e['id']==r['event'])
        exact=hand_evidence(plan['source'],dict(events=records,account=plan['reader']['account']),evt)
    except (KeyError,StopIteration,TypeError):return False
    return bool(m and m[1].lower()==want and m[2].lower()=='hand' and exact==h)

def weather_obligation(plan,a):
    """Separate exact source weather from the body solver, never make it idle.
    Native stage can model cast geometry while source world physics stays held.
    """
    if a.get('actor')!='world' or a.get('verb') not in ('rain','rain_stop','runoff','snow'):
        return None
    if a.get('role')!='told' or a.get('target') is not None:return None
    e=[x for x in plan['reader']['events'] if x['id']==a.get('event')]
    x=[x for x in plan['reader'].get('source_effects',[]) if x.get('event')==a.get('event') and x.get('field') in ('precipitation','residual_water')]
    if len(e)!=1 or len(x)!=1 or (e[0].get('actor'),e[0].get('verb'))!=('world',a['verb']) or x[0].get('physical_status')!='HOLD':return None
    if plan.get('status')!='BLOCKED':return None
    return dict(event=a['event'],verb=a['verb'],source=x[0]['source'],physical_status='HOLD')

def from_plan(plan, layout=None, *, narrator_disposition=None, environment_surface_materials=None):
    """A plan says who does what and when. It gives no metres, kilograms or polygons, so everything of that kind comes from `layout`
    (the same sections as a stage, each record found by its id; requests: {action id: {target, part, params}}) or is listed as unresolved.
    Nothing is filled in silently: a layout value that carries {"declared": reason} is copied to `declared`."""
    L = layout or {}; un, dec = [], []
    digest = hashlib.sha256(json.dumps({k:v for k,v in plan.items() if k!='plan_sha256'},sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    if plan.get('plan_sha256') != digest:
        un.append(dict(field='plan_sha256',why='plan changed after its semantic seal'))
    # The structural COMPLETE label says only that words were read. Any
    # unresolved source semantics (including ambiguity) remain blockers for
    # the motion engine; a diagnostic may expose the exact missing decision,
    # but must never manufacture an action or silently hide that decision.
    for issue in plan.get('unresolved', []):
        un.append(dict(field='plan.unresolved.'+str(issue.get('unit','unknown')),why='unresolved source '+str(issue.get('kind','unknown'))+': '+str(issue.get('words',''))+'; '+str(issue.get('why','independent reading required'))))
    from motion import population_preflight as POP
    try:POP.verify(plan)
    except (ValueError,KeyError,TypeError,AttributeError) as e:un.append(dict(field='plan.source_population',why=str(e)))
    from motion import passive_support as PP
    try:passive=PP.scope(plan,L.get(PP.PARAM,{}))
    except (ValueError,KeyError,TypeError,StopIteration) as e:
        passive={};un.append(dict(field='plan.passive_support',why=str(e).replace('invalid or missing passive source support assertion','exact passive placement source relation missing; no floor fallback')))
    if passive and L.get('supported_surfaces'):un.append(dict(field='passive_supports',why='mixed passive/dynamic supported placement needs independent coupled geometry'))
    hz = rational(HZ); plan_hz = rational((plan.get('timing') or {}).get('hz')); per = exact_index(hz / plan_hz, 'native samples per plan frame')
    def at(f): return integer(f,'plan frame index') * per
    def take(section, id, field, why):
        v = ((L.get(section) or {}).get(id) or {}).get(field)
        if v is None: un.append(dict(field=f'{section}.{id}.{field}', why=why)); return None
        if isinstance(v, dict) and 'declared' in v: dec.append(dict(field=f'{section}.{id}.{field}', value=v.get('value'), reason=v['declared'])); return v.get('value')
        return v
    def amount(section, id, field, why):
        v = ((L.get(section) or {}).get(id) or {}).get(field)
        if isinstance(v, dict) and 'source' in v: return dict(value=v.get('value'), source=v['source'])
        un.append(dict(field=f'{section}.{id}.{field}', why=why + '; left unknown')); return dict(value=None, source='')
    n = at(plan['timing']['frames']) + 1
    speech={}
    from motion import narrator_disposition as ND
    if narrator_disposition is not None or 'narrator_disposition_sha256' in L:
        try:
            if narrator_disposition is None or L.get('narrator_disposition_sha256')!=ND.sha(narrator_disposition):
                raise ValueError('missing or stale separate exact selected narrator disposition')
            speech=ND.validate(plan,narrator_disposition)
        except (ValueError,TypeError,KeyError,AttributeError) as e:un.append(dict(field='source_speech',why=str(e)))
    people = [dict(id=c['id'], skeleton=take('people', c['id'], 'skeleton', 'a plan names no skeleton file'), at=take('people', c['id'], 'at', 'a plan gives no positions'),
                   surface=take('people', c['id'], 'surface', 'a plan names a surface but no polygon'), facing=take('people', c['id'], 'facing', 'a plan gives no facing in degrees'),
                   posture=((plan.get('opening') or {}).get('people') or {}).get(c['id'], {}).get('posture')) for c in plan['characters']]
    from motion import living_continuity as LC
    try:living=LC.derive(plan,per)
    except (ValueError,TypeError,KeyError,AttributeError) as e:
        living={};un.append(dict(field='source_living',why='source continuity proof refused: '+str(e)))
    for p in people:
        if p['id'] in living:p['source_living']=living[p['id']]
        authored=((L.get('people') or {}).get(p['id']) or {}).get('posture')
        if authored is not None and authored!=p['posture']:un.append(dict(field=f"people.{p['id']}.posture",why='layout posture contradicts exact source-plan opening; cannot substitute a supported pose'))
        if p['posture'] not in POSTURES: un.append(dict(field=f"people.{p['id']}.posture",why='no supported initial standing/crouching/seated posture is stated'))
        presence=(plan.get('presence') or {}).get(p['id'])
        cursor=0; valid=isinstance(presence,list) and bool(presence)
        if valid:
            for q in presence:
                f=q.get('f') if isinstance(q,dict) else None
                if not (span(f,plan['timing']['frames']) and f[0]==cursor and f[1]>cursor and q.get('state')=='present' and isinstance(q.get('reason'),str) and q['reason'].strip()):
                    valid=False; break
                cursor=f[1]
        if not valid or cursor!=plan['timing']['frames']:
            un.append(dict(field=f"people.{p['id']}.presence",why='entry/exit or missing presence is unsupported by this movement solver; exact contiguous present ranges required'))
    claims={}
    for who,p in ((plan.get('opening') or {}).get('people') or {}).items():
        for h,v in (p.get('hands') or {}).items():
            if v:claims.setdefault(v,[]).append((who,h[0]))
    held={}
    for v,owners in claims.items():
        if v not in {q['id'] for q in plan['props']}:continue
        if len(owners)!=1:
            un.append(dict(field=f'things.{v}.at',why=f'initial source has {len(owners)} holding hands/owners; native prop model permits one exact hand, coupled multi-hand grip is not built'))
            dec.append(dict(field=f'things.{v}.source_holds',value=[list(o) for o in owners],reason='all plan holding claims preserved; none selected arbitrarily'))
        else:
            who,hand=owners[0]
            if not initial_source_side(plan,v,who,hand):
                un.append(dict(field=f'things.{v}.at',why='initial held prop has no exact source-bound physical hand; semantic slot only, approved prop/rig/mass grip evidence required'))
                dec.append(dict(field=f'things.{v}.source_holds',value=[list(owners[0])],reason='semantic slot is not a physical grip'))
            else:held[v]=owners[0]
    # Exact supported reach source relation from the planner plus separately
    # authored metric support polygon. A fixed support is an object, not a
    # movable prop that the renderer may later attach to a hand.
    supported={};transport_actions={};fixed=set(passive);surface_records=[dict(id=q['top']['id'],object=pid,local=q['top']['local'],friction=q['top']['friction'],material=q['material']['id']) for pid,q in passive.items()]
    supplied=L.get('supported_surfaces') or {}
    if not isinstance(supplied,dict):
        un.append(dict(field='supported_surfaces',why='exact source support mapping must be an object'));supplied={}
    if supplied:
        try:
            from plan.approach import supported_reach,supported_lift
        except ImportError:
            sys.path.insert(0,str(HERE.parent/'plan'));from approach import supported_reach,supported_lift
        objects=list((L.get('objects') or {}).values()) if isinstance(L.get('objects'),dict) else L.get('objects') or []
        by={o['id']:o for o in objects}
        for a in plan['actions']:
            if a.get('verb')!='reach':continue
            witness,why=supported_lift(plan,a['id'])
            angular=False;turn_contract=L.get('native_loaded_turn')
            if witness is None and turn_contract is not None:
                from motion import native_loaded_turn as NLT
                witness=NLT.stage_witness(plan,L,a['id'])
                angular=witness is not None
            if witness is None:witness,why=supported_reach(plan,a['id'])
            if witness is None:continue
            lifting=witness['format']=='supported-lift-source-1' or angular
            support=witness.get('source_support',witness.get('support'));obj=witness['target'];metric=supplied.get(support)
            try:
                if not isinstance(metric,dict) or set(metric)!={'id','object','local','friction','source'} or metric['object']!=support or support not in by or by[support].get('static') is not True or not isinstance(metric['source'],str) or not metric['source'].strip():
                    raise ValueError('exact independently authored fixed support object and finite polygon required')
                target=(L.get('things') or {}).get(obj) or {};place=target.get('at') or {}
                g=(L.get('requests') or {}).get(witness['grip']) or {};mc=(g.get('params') or {}).get('supported_contact')
                if place.get('surface')!=metric['id'] or not isinstance(mc,dict) or set(mc)!={'surface','face','source','reason'} or mc['surface']!=metric['id'] or type(mc['face'])is not int:
                    raise ValueError('grip/prop layout is not bound to exact named support face')
                if support in fixed or any(q['id']==metric['id'] for q in surface_records):raise ValueError('ambiguous repeated supported material acquisition or support polygon')
                if lifting:
                    if angular:
                        for leg in witness['sublegs']:transport_actions[leg['action']]=('prop_route_leg',witness)
                    if witness.get('carry') is not None:
                        cp=((L.get('requests') or {}).get(witness['carry']) or {}).get('params') or {}
                        if set(cp)!={'carry_route'} or not isinstance(cp['carry_route'],dict):raise ValueError('source carry needs exact independently authored metric route')
                        transport_actions[witness['carry']]=('prop_carry',witness)
                    lp=((L.get('requests') or {}).get(witness['lift']) or {}).get('params') or {}
                    pp=((L.get('requests') or {}).get(witness['put_down']) or {}).get('params') or {}
                    target_support=witness['destination_support'];dm=supplied.get(target_support)
                    if set(lp)!=({'lift_height_m','load_calibration','angular_calibration_sha256'} if angular else {'lift_height_m','load_calibration'}) or not isinstance(lp['load_calibration'],dict) or set(pp)!={'destination_surface','destination_xz'} or not isinstance(dm,dict) or set(dm)!={'id','object','local','friction','source'} or dm['object']!=target_support or target_support not in by or by[target_support].get('static') is not True or pp['destination_surface']!=dm['id']:
                        raise ValueError('pickup/place needs exact calibrated lift and named finite destination geometry')
                    if target_support!=support:
                        if target_support in fixed or any(q['id']==dm['id'] for q in surface_records):raise ValueError('duplicate destination support')
                        fixed.add(target_support);surface_records.append(dict(id=dm['id'],object=target_support,local=dm['local'],friction=dm['friction'],material='not stated'))
                    transport_actions[witness['lift']]=('prop_lift',witness);transport_actions[witness['put_down']]=('prop_place',witness)
                supported[witness['grip']]=dict(mc,source_relation=witness)
                fixed.add(support);surface_records.append(dict(id=metric['id'],object=support,local=metric['local'],friction=metric['friction'],material='not stated'))
                dec.append(dict(field=f"requests.{witness['grip']}.supported_contact",value=dict(witness=witness,metric_source=metric['source'],surface=metric['id']),reason='exact source placement relation plus authored finite support; mechanical feasibility remains independent'))
            except (ValueError,KeyError,TypeError) as exc:un.append(dict(field=f"requests.{a['id']}.supported_contact",why=str(exc)))
        if set(supplied)!=fixed-set(passive):un.append(dict(field='supported_surfaces',why='metric support has no exact source-bound fixed support relation'))
    things = []
    for p in plan['props']:
        if p['id'] in fixed:continue
        place = dict(held_by=held[p['id']][0], hand=held[p['id']][1]) if p['id'] in held else take('things', p['id'], 'at', 'a plan gives no position for a prop')
        things.append(dict(id=p['id'], shape=take('things', p['id'], 'shape', 'a plan gives no size or shape'), mass=amount('things', p['id'], 'mass', 'a plan gives no mass'), at=place))
        authored_material=((L.get('things') or {}).get(p['id']) or {}).get('material')
        if authored_material is not None:
            try:
                mat=prop_material(authored_material);things[-1].update(material=mat['id'],material_source=mat)
            except ValueError as exc:un.append(dict(field=f"things.{p['id']}.material",why=str(exc)))

    surfaces = []
    # Optional explicitly typed documentary source map from the independently
    # reviewed environment caller. Never read a material override from raw
    # layout, and never assign environment material to separate prop supports.
    named=[s for pl in plan['places'] for s in pl['surfaces']]
    material_sources=None
    if environment_surface_materials is not None:
        ids=[s['id'] for s in named]
        if type(environment_surface_materials) is not dict or len(ids)!=len(set(ids)) or set(environment_surface_materials)!=set(ids):
            raise ValueError('exact independently source-reviewed plan-named surface material roster required')
        material_sources={i:prop_material(v) for i,v in environment_surface_materials.items()}
        for s in named:
            if s.get('material') not in (None,'','unknown','not stated','unresolved') and s['material']!=material_sources[s['id']]['id']:
                raise ValueError('documentary surface material contradicts literal source '+s['id'])
    for s in named:
        face=dict(id=s['id'], object=take('surfaces', s['id'], 'object', 'a plan names no object'), material=s.get('material'), friction=amount('surfaces', s['id'], 'friction', 'a plan gives no friction'),
                                 local=take('surfaces', s['id'], 'local', 'a plan gives no polygon: there is no endless floor'))
        if material_sources is not None:
            m=material_sources[s['id']];face.update(material=m['id'],material_source=m)
        surfaces.append(face)
    surfaces+=surface_records
    requests = []
    for a in plan['actions']:
        T = plan['timing']['actions'].get(a['id']); extra = (L.get('requests') or {}).get(a['id']) or {}
        if visual_only(plan,a):
            dec.append(dict(field=f'requests.{a["id"]}.visual_hold',value=dict(i=[at(T['f'][0]),at(T['f'][1])],unit=a['unit'],source_actions=a['prov']['from']),reason='source-plan connecting show is visual time only, not a physical world action; shot coverage remains mandatory'))
            continue
        weather=weather_obligation(plan,a)
        if weather is not None:
            if extra:un.append(dict(field=f'requests.{a["id"]}.weather',why='weather has separate explicit source physics; body metric override refused'))
            else:dec.append(dict(field=f'requests.{a["id"]}.weather_obligation',value=dict(**weather,i=[at(T['f'][0]),at(T['f'][1])]),reason='source weather physical transport/material/visual proof remains mandatory; this is cast geometry only'))
            continue
        if a['verb'] in ('speak','shout','listen'):
            try:
                try:from . import performance as PERF
                except ImportError:import performance as PERF
                obligation=PERF.speech_obligation(plan,a,at)
                dec.append(dict(field=f'requests.{a["id"]}.dialogue',value=obligation,reason='source performance state only, not actual spoken sound or mouth articulation'))
                if a['id'] in speech and a['verb'] in ('speak','shout'):
                    r=speech[a['id']]
                    if extra:raise ValueError('reviewed narrator speech event cannot carry hidden metric/body overrides')
                    target=a.get('target');native_target=dict(person=target) if target in {q['id'] for q in people} else None
                    if target is not None and native_target is None:raise ValueError('narrator source speech target has no exact actor identity')
                    requests.append(dict(id=a['id'],actor=a['actor'],verb='narrator_recount',i=[at(T['f'][0]),at(T['f'][1])],phases={},
                        source_phases={k:[at(v[0]),at(v[1])] for k,v in T['phases'].items()},target=native_target,recipient=a.get('recipient'),part=None,
                        params=dict(disposition_sha256=ND.sha(narrator_disposition),source_event=r['source_speech']['event'],mouth_policy=ND.MOUTH,audio_policy=ND.AUDIO)))
                    dec.append(dict(field=f'requests.{a["id"]}.narrator_recount',value=r,reason='reviewed original source speech state; separate actual body/reaction action or cutaway; no actor lip/voice or movement substitution'))
                else:un.append(dict(field=f'requests.{a["id"]}.verb',why='speech/listening needs exact audio/phoneme or authorized narrator-recount treatment and independent performance witness'))
            except ValueError as exc:un.append(dict(field=f'requests.{a["id"]}.verb',why=str(exc)))
            continue
        prop=a.get('target') in {q['id'] for q in plan['props']}
        engine=VERB.get(a['verb'])
        if a['verb']=='step' and ('up' in a['manner'] or 'down' in a['manner']) and a.get('target') is not None and 'onto '+a['target'] in a['manner']:
            engine='elevated_step'

        if a['id'] in transport_actions and transport_actions[a['id']][0]=='prop_route_leg':engine='prop_route_leg'
        elif a['verb'] in ('lift','put_down','carry') and prop:
            tr=transport_actions.get(a['id'])
            if tr is None:un.append(dict(field=f"requests.{a['id']}.verb",why='source pickup/place lacks exact stationary material/load transfer binding'));continue
            engine=tr[0]
        if a['verb']=='give':
            un.append(dict(field=f'requests.{a["id"]}.verb',why='completed source give needs actual recipient acquisition, coupled ownership/load transfer and giver release; native offer alone cannot satisfy it'))
            continue
        if a['verb']=='carry' and prop and a['id'] not in transport_actions:
            un.append(dict(field=f'requests.{a["id"]}.verb',why='source carry includes locomotion; native carry pose alone is not loaded travel; route and coupled locomotion required'))
            continue
        if a['verb']=='hold' and prop:
            h=held.get(a['target'])
            source_event=next((e for e in plan.get('reader',{}).get('events',[]) if e['id']==a.get('event')),None)
            if not (h and h[0]==a['actor'] and source_event and source_event.get('already') is True and a.get('hand')==h[1]+'hand'):
                un.append(dict(field=f'requests.{a["id"]}.verb',why='prop holding needs exact active source-bound grip; a new hold is not person load support'))
                continue
            engine='hold_prop'
        if a['verb']=='offer' and prop:
            h=held.get(a['target'])
            if not (h and h[0]==a['actor'] and a.get('recipient') in {c['id'] for c in plan['characters']}):
                un.append(dict(field=f'requests.{a["id"]}.verb',why='offer requires exact existing holder, physical hand and recipient; offer is not a transfer'))
                continue
        if a['verb']=='take' and prop:
            prev=[b for b in plan['actions'] if b['id']!=a['id'] and b.get('target')==a['target'] and b.get('actor')!=a['actor'] and b['verb'] in ('hold','carry','offer','give','take','grip','lift') and plan['timing']['actions'][b['id']]['f'][0]<=T['f'][0]]
            if prev or a['target'] in claims and any(w!=a['actor'] for w,_ in claims[a['target']]):
                un.append(dict(field=f'requests.{a["id"]}.verb',why='taking an already held prop needs measured handoff overlap and giver release; unsupported transfer'))
                continue
        if a['verb'] not in VERB and a['id'] not in transport_actions: un.append(dict(field=f"requests.{a['id']}.verb", why=f"no movement is built for the plan verb {a['verb']!r}")); continue
        if a['actor'] not in {c['id'] for c in plan['characters']}: continue          # weather and the like: not a body
        target = extra.get('target')
        if engine=='prop_route_leg':target=dict(thing=transport_actions[a['id']][1]['target'])
        if engine=='elevated_step':target=None
        source_place_idle=False
        if engine=='idle' and a.get('target') in {p['id'] for p in plan['places']}:
            try:
                from motion import place_scope as PS
                pp=next(p for p in people if p['id']==a['actor'])
                if target is not None:raise ValueError('locative wait cannot carry an invented gaze/movement target')
                source_place_idle=PS.idle_in_place(plan,a,pp['surface'])
                if not source_place_idle:raise ValueError('no exact source named-place wait scope')
            except (ValueError,KeyError,StopIteration,TypeError) as why:
                un.append(dict(field=f"requests.{a['id']}.target",why=str(why)));continue
        if target is None and a.get('target') and engine!='elevated_step' and not source_place_idle:
            kind = 'person' if a['target'] in {c['id'] for c in plan['characters']} else 'thing' if a['target'] in {p['id'] for p in plan['props']} else None
            if kind == 'person': target = dict(person=a['target'], part=extra.get('part'), patch=extra.get('patch'))
            elif kind == 'thing': target = dict(thing=a['target'])
            if engine=='idle' and a['target'] in {s['id'] for p in plan['places'] for s in p['surfaces']}:kind='surface'
            if kind is None or kind == 'person' and engine in ('reach', 'grab') and not (target['part'] and target['patch']): un.append(dict(field=f"requests.{a['id']}.target", why=f"the plan says {a['target']!r} ({a.get('target_part')!r}) but no part and patch of a skeleton"))
        if engine in ('walk','run') and not (isinstance(target,dict) and (vec(target.get('place'),2) or vec(target.get('point'),3) or number(target.get('distance')))):
            un.append(dict(field=f"requests.{a['id']}.target",why='locomotion needs an exact metric route goal or distance; a named prop/person is not a walk destination'))
        if engine=='turn' and target is None:
            un.append(dict(field=f"requests.{a['id']}.target",why='the plan gives no angle, place or person'))
        stated={'Rhand':'R','Lhand':'L'}.get(a.get('hand'))
        if prop and extra.get('part') and stated and extra['part']!=stated:
            un.append(dict(field=f'requests.{a["id"]}.part',why='layout changes source-bound action hand'))
        part = extra.get('part') or stated
        if a['id'] in transport_actions:
            exact=transport_actions[a['id']][1]['hand'][0]
            if part not in (None,exact):un.append(dict(field=f'requests.{a["id"]}.part',why='layout changed exact pickup/place hand'))
            part=exact
        if prop and a['verb'] in ('take','grip') and not ((event_side(plan,a) or {}).get('hand')=={'L':'left','R':'right'}.get(part) and part in ('L','R')):
            un.append(dict(field=f'requests.{a["id"]}.part',why='prop acquisition lacks exact source hand or approved physical binding'))
        if a['verb'] in ('look','notice','nod'):
            if a.get('target_part') not in (None,'head','face'):un.append(dict(field=f'requests.{a["id"]}.target',why='specific source body-part gaze is not solved by head-centre direction proxy'))
            dec.append(dict(field=f'requests.{a["id"]}.eye_target',value=target,reason='head orientation is a gaze proxy; independent eye articulation is not present in this skeleton'))
        authored={k:[at(v[0]),at(v[1])] for k,v in (T.get('phases') or {}).items()}
        engine_phases=extra.get('motion_phases') or {}
        if authored and not engine_phases and not any(w['source_relation'].get('format')=='supported-lift-source-1' and a['id'] in (w['source_relation']['grip'],w['source_relation']['lift'],w['source_relation']['put_down'],w['source_relation']['release']) for w in supported.values()):dec.append(dict(field=f"requests.{a['id']}.phases",value=authored,reason='generic plan phases are retained; solver chooses its own action phases within the exact authored action window; requires phase review'))
        params=dict(extra.get('params') or {})
        if 'locomotion_chain' in params:
            try:
                from motion import locomotion_chain as LC
                if set(params)!={LC.PARAM}:raise ValueError('continuous gait cannot combine an unrelated action override')
                LC.source(plan,a,params[LC.PARAM])
            except (ValueError,TypeError,KeyError,StopIteration,ArithmeticError) as e:un.append(dict(field=f"requests.{a['id']}.locomotion_chain",why=str(e)))
        straight=[w for w in supported.values() if w['source_relation'].get('format')=='supported-lift-source-1' and a['id'] in (w['source_relation']['grip'],w['source_relation']['lift'],w['source_relation']['put_down'],w['source_relation']['release'])]
        if straight:
            try:
                if len(straight)!=1:raise ValueError('ambiguous exact source transport transition')
                engine_phases=straight_prop_phases(engine,T,at,engine_phases)
                dec.append(dict(field=f"requests.{a['id']}.source_transport_effect",value=at(T['effect']),reason='exact sealed source effect; no material or source approval'))
            except (ValueError,TypeError,KeyError,IndexError) as exc:un.append(dict(field=f"requests.{a['id']}.source_transport_effect",why=str(exc)))
        if 'native_turn_source_effect' in params:un.append(dict(field=f"requests.{a['id']}.native_turn_source_effect",why='reserved independently derived exact source effect; raw override forbidden'))
        turn=(L.get('native_loaded_turn') or {})
        effect_row=(turn.get('source_effects') or {}).get('actions',{}).get(a['id'])
        if effect_row is not None:
            engine_phases=effect_row['phases']
            dec.append(dict(field=f"requests.{a['id']}.native_turn_source_effect",value=effect_row['effect'],reason='exact source effect bound to native turn intent-2, no source approval'))
            if engine=='release':params['native_turn_source_effect']=effect_row['effect']
        if engine=='elevated_step':
            try:
                from motion import elevated_step as ES
                if set(params)!={'elevated_step'} or extra.get('target') is not None or part is not None or engine_phases:raise ValueError('elevated step permits only calibrated source-bound foot and target support geometry')
                f=ES.source(plan,a,params['elevated_step']);engine_phases={k:[at(v[0]),at(v[1])] for k,v in f.items()}
            except (ValueError,KeyError,TypeError,StopIteration) as e:un.append(dict(field=f"requests.{a['id']}.elevated_step",why=str(e)))
        if engine=='grounded_jump':
            try:
                from motion import grounded_jump as GJ
                if set(params)!={'grounded_jump'} or extra.get('target') is not None or part is not None or engine_phases:raise ValueError('jump permits exact stationary calibration only')
                f=GJ.source(plan,a,params['grounded_jump']);engine_phases={k:[at(v[0]),at(v[1])] for k,v in f.items()}
            except (ValueError,KeyError,TypeError,StopIteration) as exc:un.append(dict(field=f"requests.{a['id']}.grounded_jump",why=str(exc)))
        if engine=='turn' and (a.get('target') in {p['id'] for p in plan['props']} or 'grounded_target_turn' in params):
            try:
                from motion import grounded_turn as GT
                if set(params)!={GT.PARAM} or extra.get('target') is not None or part is not None or engine_phases:raise ValueError('source prop target turn requires independent metric/rig binding, no overridden angle/target/phase')
                bounds=GT.source(plan,a,params[GT.PARAM],target,L);params['grounded_turn_i']=[at(v) for v in bounds]
            except (ValueError,KeyError,TypeError,StopIteration) as e:un.append(dict(field=f"requests.{a['id']}.grounded_target_turn",why=str(e)))
        if engine=='point':
            try:
                from motion import hand_point as HP
                if set(params)!={HP.PARAM} or extra.get('target') is not None or target!={'thing':a['target']} or part!=stated or engine_phases:raise ValueError('exact source fixture/hand/point pose only; no target/phase override')
                f=HP.source(plan,a,params[HP.PARAM]);engine_phases={k:[at(v[0]),at(v[1])] for k,v in f.items()}
            except (ValueError,KeyError,TypeError,StopIteration,ArithmeticError) as e:un.append(dict(field=f"requests.{a['id']}.hand_point",why=str(e)))
        if engine=='bow':
            try:
                from motion import standing_bow as SB
                if set(params)!={SB.PARAM} or extra.get('target') is not None or target is not None or part is not None or engine_phases:raise ValueError('exact standing bow metric source only; no target/phase override')
                f=SB.source(plan,a,params[SB.PARAM]);engine_phases={k:[at(v[0]),at(v[1])] for k,v in f.items()}
            except (ValueError,KeyError,TypeError,StopIteration,ArithmeticError) as e:un.append(dict(field=f"requests.{a['id']}.standing_bow",why=str(e)))
        if engine=='wave':
            try:
                from motion import hand_wave as HW
                if set(params)!={HW.PARAM} or extra.get('target') is not None or target is not None or part!=stated or engine_phases:raise ValueError('wave permits exact independently authored source hand/joint pose only; no target/part/phase override')
                f=HW.source(plan,a,params[HW.PARAM]);engine_phases={k:[at(v[0]),at(v[1])] for k,v in f.items()}
            except (ValueError,KeyError,TypeError,StopIteration,ArithmeticError) as e:un.append(dict(field=f"requests.{a['id']}.hand_wave",why=str(e)))
        if engine=='crouch':
            try:
                from motion import grounded_crouch as GC
                if set(params)!={'grounded_crouch'} or extra.get('target') is not None or part is not None or engine_phases:raise ValueError('crouch permits only the exact source-bound metric depth, no hidden target/phase overrides')
                f=GC.source(plan,a,params['grounded_crouch']);engine_phases={k:[at(v[0]),at(v[1])] for k,v in f.items()}
            except (ValueError,KeyError,TypeError,StopIteration) as e:un.append(dict(field=f"requests.{a['id']}.grounded_crouch",why=str(e)))
        if engine=='sit_down':
            if params or engine_phases or part is not None or L.get('seat_support',{}).get('format') not in ('seat-support-binding-2','seat-support-binding-3'):
                un.append(dict(field=f"requests.{a['id']}.sit_down",why='exact named seat acquisition requires source-calibrated finite seat support; no hidden pose or phase overrides'))
            else:params=dict(seat_contact_i=at(T['effect']))
        if engine=='stand_up' and L.get('seat_support',{}).get('format')=='seat-support-binding-3':
            if params or engine_phases or part is not None or target is not None:un.append(dict(field=f"requests.{a['id']}.seat_cycle_rise",why='exact seat rise cannot carry hidden target/phase/pose override'))
            else:params=dict(seat_rise_effect_i=at(T['effect']))
        if engine=='stand_up' and any(q['actor']==a['actor'] and q['verb']=='crouch' and plan['timing']['actions'][q['id']]['f'][1]<=T['f'][0] for q in plan['actions']):
            if engine_phases or params or target is not None or part is not None or not T['f'][0]<T['effect']<T['f'][1]:
                un.append(dict(field=f"requests.{a['id']}.rise",why='grounded crouch rise requires exact source effect and no hidden posture/target overrides'))
            else:engine_phases=dict(rise=[at(T['f'][0]),at(T['effect'])],settle=[at(T['effect']),at(T['f'][1])])
        if engine=='prop_route_leg':
            from motion import native_loaded_turn as NLT
            params=NLT.leg_params(L['native_loaded_turn'],a['id'])
        elif engine=='prop_lift' and 'angular_calibration_sha256' in params and L.get('native_loaded_turn') is not None:params.pop('angular_calibration_sha256')
        if a['id'] in supported:params['supported_contact']=supported[a['id']]
        elif 'supported_contact' in params:un.append(dict(field=f"requests.{a['id']}.supported_contact",why='supported prop contact lacks exact source placement/hand witness and fixed metric support'))
        recipient=a.get('recipient')
        if engine=='prop_place':
            if recipient!=transport_actions[a['id']][1]['destination_support']:un.append(dict(field=f"requests.{a['id']}.recipient",why='source placement destination differs from bound support'))
            recipient=None # physical support is in exact placement params, not a person
        requests.append(dict(id=a['id'], actor=a['actor'], verb=engine, i=[at(T['f'][0]), at(T['f'][1])], phases=engine_phases, source_phases=authored,
                             target=target, recipient=recipient, part=part, params=params))
    shots = [dict(id=s['id'], i=[at(s['f'][0]), at(s['f'][1])], size=s['size'], angle=s['angle'], move=s['move'], lens=s['lens'], subject=[s['focus']] + [x for x in s.get('extra') or [] if x != s['focus']],
                  axis=dict(left=s['axis'].get('left'), right=s['axis'].get('right')) if isinstance(s.get('axis'), dict) and s['axis'].get('left') and s['axis'].get('left')!=s['axis'].get('right') else None) for s in plan['shots']]
    for native,authored in zip(shots,plan['shots']):
        if 'world' in native['subject']:
            weather=[weather_obligation(plan,a) for a in plan['actions'] if a['id'] in authored['actions'] and a.get('actor')=='world']
            if weather and all(x is not None for x in weather):
                dec.append(dict(field=f"shots.{native['id']}.weather_obligation",value=dict(i=native['i'],physical_status='HOLD',events=weather),reason='preserve source world framing; actual environment camera/geometry not solved by this cast-only stage'))
        if native['size']=='insert' and authored['focus'] in {x['id'] for x in plan['characters']}:
            scope=hand_insert_contract(plan,authored)
            if scope is not None:native['insert']=scope
    wind = L.get('wind')
    if wind is None and any(a['verb'] == 'gust' for a in plan['actions']): un.append(dict(field='wind', why='the plan has wind but no speed or direction'))
    result=dict(format=FORMAT, hz=HZ, samples_n=n, people=people, things=things, objects=list((L.get('objects') or {}).values()) if isinstance(L.get('objects'), dict) else L.get('objects') or [], surfaces=surfaces, wind=wind, requests=requests, shots=shots,
                declared=dec + list(L.get('declared') or []), unresolved=un, source=dict(format=plan.get('format'), plan_sha256=plan.get('plan_sha256')))
    if passive:
        result[PP.PARAM]=passive
        try:PP.stage_record(result)
        except (ValueError,KeyError,TypeError,StopIteration) as e:un.append(dict(field='passive_supports',why=str(e)))
        result['declared'].append(dict(field='passive_supports',value=sorted(passive),reason='exact source opening passive placement and independent draft closed support geometry; structural capacity/material and visual occlusion authority remain held'))
    if L.get('native_loaded_turn') is not None:
        result['native_loaded_turn']=dict(plan=plan,layout={k:v for k,v in L.items() if k!='native_loaded_turn'},contract=L['native_loaded_turn'])
    if speech:
        result['source']['narrator_disposition_sha256']=ND.sha(narrator_disposition)
        result['source_performance']=[dict(**speech[a['id']],native_i=[at(f) for f in plan['timing']['actions'][a['id']]['f']]) for a in plan['actions'] if a['id'] in speech]
    if any(p.get('posture')=='sitting' for p in people) or 'seat_support' in L:
        try:
            from motion import posture_stage as PS
            result['supported_posture']=PS.from_plan(plan,result,L.get('seat_support'))
            result['declared'].append(dict(field='supported_posture',value=PS.RULE,reason='finite explicit seat-bearing mechanics; independent source calibration, chair volume/visual and human force certification still owed'))
        except (ValueError,TypeError,KeyError,StopIteration,ArithmeticError) as e:un.append(dict(field='supported_posture',why=str(e)))
    return result
