"""Conservative semantic eligibility for a connecting ground approach.

The semantic reader may support a continuation of a told approach, never metric
path feasibility. Actual finite support, distance, reach, collision and timing
remain independent later layout/motion obligations. An empty Sim ground or
a missing 'near' field is not evidence that walking is appropriate.
"""
import re
try:from . import schema as X
except ImportError:import schema as X

# Medium and support classes, not scene or character names.
AQUATIC={'water','lake','sea','ocean','canal','pond','stream','river','swamp','harbour','harbor','pool','marsh','deep','underwater','surf'}
VEHICLE={'ship','train','boat','canoe','kayak','raft','ferry','car','bus','truck','airplane','aircraft','helicopter','vehicle','submarine','wagon','sled'}
UNCERTAIN={'ice','mud','snow','sand','wet','slippery','moving','floating','flooded','flood','broken'}
TRAVEL={'walk','run','step'}
STATIC_PLACES=set(X.LEX['places']['indoors'])|set(X.LEX['places']['raised'])|set(X.LEX['places']['outdoors'])
STATIC_PLACES-=AQUATIC|VEHICLE|{'cave','tent','cliff','cliffside','ledge','roof','rooftop','wall','tower','scaffold','mountain','hill','beach','shore','riverbank','jungle','forest','desert','valley','island'}
SOLID_SURFACES={'floor','ground','stone','tile','plank','pavement','cobble','cobblestone','paving','grass','deck','rock'}
def words(x):
    return set(re.findall(r"[a-z]+",str(x or '').lower()))
def identity(e):
    return words(e.get('name'))|words(e.get('prov',{}).get('quote'))|{w for t in e.get('traits',[]) for w in words(t)}

def evidence(reading,actions,actor,target,unit):
    if any(x.get('kind')=='unread' for x in reading.get('unresolved',[])):
        return None,'source understanding is incomplete; no inferred locomotion'
    entities={e['id']:e for e in reading['entities']}
    # Never borrow an inferred/default support or a dry location elsewhere.
    contexts=[e for e in entities.values() if e.get('kind') in ('place','surface') and e.get('prov',{}).get('kind')=='source']
    # Water, unstable support, or vehicle contexts need explicit different
    # movement primitives and source-to-metric support bindings.
    hazard=AQUATIC|VEHICLE|UNCERTAIN
    if any(identity(e)&hazard for e in contexts):
        return None,'aquatic, vehicle, unstable or uncertain support medium needs an explicit route and appropriate movement capability'
    if any(identity(e)&(AQUATIC|VEHICLE) for e in entities.values() if e.get('kind')=='prop'):
        return None,'vehicle or aquatic object context makes inferred ground route ambiguous'
    venues=[e for e in contexts if e['kind']=='place' and identity(e)&STATIC_PLACES]
    if len(venues)>1:return None,'multiple source locations; shared support and route are not established'
    direct=[a for a in actions if a.get('actor')==actor and a.get('role')=='told' and a.get('verb') in TRAVEL and a.get('target')==target and a.get('prov',{}).get('kind')=='source']
    if not direct:return None,'source does not establish a distinct approach toward this exact target; being outside reach is not proof of a walk'
    prior=direct[-1]
    # The target or approach may have changed since that evidence. No automatic
    # continuation after intervening movement, transfers, drops or exit.
    for a in actions[actions.index(prior)+1:]:
        if a.get('actor')==actor and a.get('verb') in TRAVEL|{'stop','turn','leave','fall','slip','enter'} or a.get('actor')==target and a.get('verb') in TRAVEL|{'leave','fall','enter'} or a.get('target')==target and a.get('verb') in {'carry','give','drop','throw','put_down','pull','lift','release','take','grip'}:
            return None,'source approach or target location changed; no current distinct route'
    # The prior told approach itself must be grounded in one stable source
    # location, or on an explicitly named solid surface under this actor.
    solid=[e for e in contexts if e['kind']=='surface' and identity(e)&SOLID_SURFACES]
    on=[e for e in solid if any(a.get('actor')==actor and a.get('role')=='told' and 'on '+e['id'] in a.get('manner',[]) for a in actions)]
    if len(venues)!=1 and len(on)!=1:return None,'no single source-confirmed dry common support; explicit route needed'
    medium=(venues or on)[0]
    # Target is the exact independently named entity. A moving or offscreen
    # destination cannot be silently substituted with a convenient floor.
    if target not in entities or entities[target].get('prov',{}).get('kind')!='source':
        return None,'approach target not independently grounded'
    return dict(source_action=prior['id'],support=medium['id']),None

# Semantic witness for a stationary prop, rather than a locomotion remedy.
# Phrase must identify two distinct event-bound entities adjacent in source:
# [near/by/beside] <prop> [on] <named support>. Other wording/negation and
# ambiguous multiple placements remain unresolved, never silently grounded.
PROXIMITY={'by','beside','near','at','on'}
def proximity(event):
    t=event.get('target')
    return bool(t and any(m==prep+' '+t for m in event.get('manner',[]) for prep in PROXIMITY))

def supported_reach(plan,reach_id):
    """Exact semantic support/hand evidence; independent metric proof required.
    Does not change plan timing or symbolic states, does not certify that the
    support is physical, within arm reach, or did not move. Caller must bind
    the named support to the exact registered stage surface and native proof.
    Returns (witness,None) or (None,reason), never invents approach.
    """
    if plan.get('plan_sha256')!=X.sha({k:v for k,v in plan.items() if k!='plan_sha256'}):return None,'plan seal invalid'
    A=plan['actions'];by={a['id']:a for a in A};a=by.get(reach_id)
    if a is None or a['verb']!='reach' or a.get('role')!='told' or a.get('hand') not in X.HANDS:return None,'exact told reach and source hand required'
    if plan.get('unresolved'):return None,'source reading incomplete'
    actor,target=a['actor'],a['target'];reader=plan['reader'];events={e['id']:e for e in reader['events']};units={u['id']:u['text'] for u in plan['source']['units']}
    E={p['id']:p for p in plan['props']};ev=events.get(a.get('event'))
    if target not in E or not ev or ev['actor']!=actor or ev['target']!=target or ev['own_hand']!={'Lhand':'left','Rhand':'right'}[a['hand']]:return None,'reach event/source hand mismatch'
    acc=reader['account'];earlier=A[:A.index(a)]
    candidates=[]
    for q in earlier:
        e=events.get(q.get('event'))
        if q['role']!='told' or q['actor']!=actor or q['target']!=target or not e or e['actor']!=actor or e['target']!=target or not proximity(q) or not proximity(e):continue
        if q['verb'] not in ('wait','stand','sit'):continue
        if q['prov']['kind']!='source' or q['unit'] not in units:continue
        if q['manner']!=e['manner']:continue
        text=units[q['unit']]
        # Account-bound target and support mention; exact adjacency through
        # only a preposition and optional articles. No global keyword proof.
        ta=[r['span'] for r in acc if r.get('event')==e['id'] and r['unit']==q['unit'] and r.get('entity')==target and r['how']=='target']
        for support in E:
            if support==target or E[support]['kind']!='fixed' or 'on '+support not in e['manner']:continue
            sa=[r['span'] for r in acc if r.get('event')==e['id'] and r['unit']==q['unit'] and r.get('entity')==support and r['how']=='manner']
            for t in ta:
                for s in sa:
                    if t[1]>=s[0] or not re.fullmatch(r'\s+on\s+(?:(?:a|an|the)\s+)?',text[t[1]:s[0]],re.I):continue
                    # Tie the proximity phrase to this exact target and source
                    # clause, not another entity earlier in the sentence.
                    left=text[q['prov']['span'][1]:t[0]]
                    if not re.fullmatch(r'\s+(?:by|beside|near)\s+(?:(?:a|an|the)\s+)?',left,re.I):continue
                    if any(x in words(text) for x in ('not','never','without','unless','perhaps','maybe','toward','towards')):continue
                    candidates.append((q,support,[t[0],s[1]],text[t[0]:s[1]]))
    if len(candidates)!=1:return None,'no unambiguous source-bound stationary prop placement'
    q,support,span,quote=candidates[0]
    # No intervening movement/action on the prop, its support, or the actor
    # that could invalidate the opening semantic placement.
    for x in earlier[earlier.index(q)+1:]:
        if x['actor']==actor and x['verb'] in TRAVEL|{'turn','leave','fall','slip','enter','rise'} or x['actor'] in (target,support) or x['target'] in (target,support) and x['verb'] not in ('wait','look','nod'):
            return None,'intervening action may change actor, prop or support position'
    subsequent=A[A.index(a)+1:];chain=[]
    for x in subsequent:
        if x['actor'] in (target,support) or x['target']==support or x['actor']==actor and x['verb'] in TRAVEL|{'leave','fall','slip','enter','rise'}:return None,'source changes support or actor before grip/release'
        if x['target']!=target:continue
        if x['actor']!=actor:return None,'different actor acts on supported prop'
        if x['verb'] not in ('grip','release') or x['role']!='told' or x['hand']!=a['hand']:return None,'unsupported or different-hand action on supported prop'
        ee=events.get(x['event'])
        if not ee or ee['actor']!=actor or ee['target']!=target or ee['verb']!=x['verb']:return None,'source contact event mismatch'
        if x['verb']=='grip' and ee['own_hand']!=ev['own_hand']:return None,'grip source hand not explicit or differs'
        chain.append(x)
        if x['verb']=='release':break
    if [x['verb'] for x in chain]!=['grip','release']:return None,'exact ordered grip and release sequence required'
    # At least the explicit ordered semantic action sequence must be true
    # at the solved timing boundaries. Actual physical phase ticks are a
    # downstream independently validated metric obligation.
    T=plan['timing']['actions'];seq=[q,a,*chain]
    if any(T[x['id']]['effect']>T[y['id']]['f'][0] for x,y in zip(seq,seq[1:])):return None,'support/reach/grip/release temporal order differs'
    if any(x['actor']==target and x['verb'] in ('fall','drop','slip') for x in A[A.index(chain[-1])+1:]):return None,'source explicitly moves/falls prop after release; stationary terminal support cannot be asserted'
    return dict(format='supported-reach-source-1',authority='SOURCE_RELATION_ONLY',
       actor=actor,target=target,support=support,hand=a['hand'],placement_action=q['id'],reach=a['id'],grip=chain[0]['id'],release=chain[1]['id'],
       source=dict(unit=q['unit'],span=span,quote=quote,event=q['event']),physical_status='NEEDS_EXACT_METRIC_SUPPORT_AND_NATIVE_CONTACT_PROOF'),None
