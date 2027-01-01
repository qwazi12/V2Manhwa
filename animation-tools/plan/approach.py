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

def _supported_start(plan,reach_id):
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
    return dict(A=A,a=a,q=q,support=support,span=span,quote=quote,events=events,ev=ev,E=E,units=units,account=acc),None

def supported_reach(plan,reach_id):
    # Exact stationary acquisition/release witness; physical proof separate.
    b,why=_supported_start(plan,reach_id)
    if b is None:return None,why
    A,a,q,support,span,quote,events,ev=[b[k] for k in ('A','a','q','support','span','quote','events','ev')]
    actor,target=a['actor'],a['target']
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
    V=X.View(plan)
    start=V.before[chain[0]['id']]['things'][target];held=V.after[chain[0]['id']]['things'][target];end=V.after[chain[1]['id']]['things'][target]
    if start['at']!=support or start['held_by'] is not None or held['at']!=support or held['held_by']!=actor or end['at']!=support or end['held_by'] is not None:
        return None,'stationary source grip/release did not preserve the named support'
    return dict(format='supported-reach-source-1',authority='SOURCE_RELATION_ONLY',
       actor=actor,target=target,support=support,hand=a['hand'],placement_action=q['id'],reach=a['id'],grip=chain[0]['id'],release=chain[1]['id'],
       source=dict(unit=q['unit'],span=span,quote=quote,event=q['event']),physical_status='NEEDS_EXACT_METRIC_SUPPORT_AND_NATIVE_CONTACT_PROOF'),None

def placement_release_pairs(events):
    """Told named support placement followed by distinct told release.
    No implicit regrip or release from merely setting an object down. The
    semantic replay can retain a grip on its support only for this exact
    ordered source event pair. Metric support/ownership proof is separate.
    """
    result={}
    for n,e in enumerate(events):
        if e.get('verb')!='put_down' or not e.get('recipient') or e.get('recipient')==e.get('target') or 'on '+e['recipient'] not in e.get('manner',[]):continue
        actor,target=e.get('actor'),e.get('target')
        for q in events[n+1:]:
            if q.get('actor')!=actor and q.get('target')!=target and q.get('actor') not in (target,e['recipient']) and q.get('target')!=e['recipient']:continue
            if q.get('verb')=='release' and q.get('actor')==actor and q.get('target')==target:
                a,b=e.get('own_hand'),q.get('own_hand')
                if a in ('left','right','both') and b in ('left','right','both') and a!=b:break
                join=q.get('join','next')
                if join=='next' or isinstance(join,dict) and join.get('type') in ('after','next'):result[e['id']]=q['id']
            break
    return result

def source_supports(reading,source,props):
    """Exact prior source relation: actor by a prop on a named fixed prop.
    Opening symbolic support identity only. No dimensions, gravity, contact
    or actual supported pose inferred from this relation.
    """
    if source is None:return {}
    E={r['id']:r for r in props};units={r['id']:r['text'] for r in source['units']};events=reading['events'];acc=reading['account'];result={}
    for n,e in enumerate(events):
        t=e.get('target');u=e.get('unit')
        if e.get('verb') not in ('wait','stand','sit') or not proximity(e) or t not in E or u not in units:continue
        x=e['prov'];text=units[u];cand=[]
        if any(q.get('actor')==t or q.get('target')==t or q.get('recipient')==t for q in events[:n]):continue
        ta=[r['span'] for r in acc if r.get('event')==e['id'] and r['unit']==u and r.get('entity')==t and r['how']=='target']
        for support in E:
            if support==t or E[support]['kind']!='fixed' or 'on '+support not in e['manner']:continue
            sa=[r['span'] for r in acc if r.get('event')==e['id'] and r['unit']==u and r.get('entity')==support and r['how']=='manner']
            for a in ta:
                for b in sa:
                    if not x['span'][1]<a[0]<a[1]<b[0]<b[1]:continue
                    if not re.fullmatch(r'\s+(?:by|beside|near)\s+(?:(?:a|an|the)\s+)?',text[x['span'][1]:a[0]],re.I):continue
                    if not re.fullmatch(r'\s+on\s+(?:(?:a|an|the)\s+)?',text[a[1]:b[0]],re.I):continue
                    if words(text)&{'not','never','without','unless','perhaps','maybe','toward','towards'}:continue
                    if any(q.get('actor')==support or q.get('target')==support and q.get('verb') not in ('look','wait') for q in events[:n]):continue
                    cand.append(support)
        if len(cand)==1:result[t]=cand[0]
    return result

def supported_lift(plan,reach_id):
    """Exact source sequence from named support to named destination.
    Optional told carry is semantic only: native stationary transfer/lift
    cannot satisfy locomotion, so carry gets its own blocking requirement.
    """
    b,why=_supported_start(plan,reach_id)
    if b is None:return None,why
    A,a,q,support,span,quote,events,ev,E,units,acc=[b[k] for k in ('A','a','q','support','span','quote','events','ev','E','units','account')]
    actor,target=a['actor'],a['target'];chain=[];dest=None;dest_source=None
    for x in A[A.index(a)+1:]:
        if x['actor'] in {target,support,dest}-{None} or x['target'] in {support,dest}-{None} or x['actor']==actor and x['verb'] in TRAVEL|{'leave','fall','slip','enter','rise','turn'}:
            return None,'intervening actor/support movement requires explicit route, not stationary lift/place'
        if x['target']!=target:continue
        if x['actor']!=actor or x['verb'] not in ('grip','lift','carry','put_down','release') or x['role']!='told' or x.get('hand')!=a['hand']:
            return None,'unsupported or different-hand action on named prop'
        ee=events.get(x.get('event'))
        if not ee or ee['actor']!=actor or ee['target']!=target or ee['verb']!=x['verb']:return None,'source contact event mismatch'
        if x['verb'] in ('grip','lift') and ee['own_hand']!=ev['own_hand']:return None,'grip/lift source hand not explicit or differs'
        if ee.get('own_hand') in ('left','right','both') and ee['own_hand']!=ev['own_hand']:return None,'explicit source hand switches'
        if x['verb']=='put_down':
            dest=x['recipient']
            if dest==target or dest not in E or E[dest]['kind']!='fixed' or ee['recipient']!=dest or 'on '+dest not in ee['manner']:return None,'no exact named fixed destination support'
            text=units[x['unit']]
            ta=[r['span'] for r in acc if r.get('event')==ee['id'] and r['unit']==x['unit'] and r.get('entity')==target and r['how']=='target']
            da=[r['span'] for r in acc if r.get('event')==ee['id'] and r['unit']==x['unit'] and r.get('entity')==dest and r['how'] in ('recipient','manner')]
            matches=set()
            for t in ta:
                for d in da:
                    if t[1]<d[0] and re.fullmatch(r'\s+(?:down\s+)?on\s+(?:(?:a|an|the)\s+)?',text[t[1]:d[0]],re.I):
                        matches.add((t[0],d[1]))
            if len(matches)!=1 or words(text)&{'not','never','without','unless','perhaps','maybe','toward','towards'}:return None,'ambiguous destination support preposition or source span'
            aa,bb=matches.pop();dest_source=dict(unit=x['unit'],span=[aa,bb],quote=text[aa:bb],event=x['event'])
        chain.append(x)
        if x['verb']=='release':break
    seq=[r['verb'] for r in chain]
    if seq not in (['grip','lift','put_down','release'],['grip','lift','carry','put_down','release']):return None,'exact ordered grip/lift/(optional carry)/place/release sequence required'
    parts={r['verb']:r['id'] for r in chain}
    T=plan['timing']['actions'];items=[q,a,*chain]
    if any(T[x['id']]['f'][1]>T[y['id']]['f'][0] for x,y in zip(items[1:],items[2:])) or T[q['id']]['effect']>T[a['id']]['f'][0]:return None,'source action windows overlap or are out of order'
    if any(x['actor']==target and x['verb'] in ('fall','drop','slip') for x in A[A.index(chain[-1])+1:]):return None,'source declares later fall/drop; stationary terminal placement cannot be asserted'
    if dest_source is None:return None,'missing destination source'
    if any(x['actor']==dest or x['target']==dest and x['verb'] not in ('wait','look','nod') for x in A[:A.index(chain[-2])]):return None,'destination support has an unresolved intervening physical change'
    if placement_release_pairs(list(events.values())).get(chain[-2]['event'])!=chain[-1]['event']:return None,'placement/release source pair not independently linked'
    V=X.View(plan)
    before=V.before[parts['grip']]['things'][target];after=V.after[parts['put_down']]['things'][target];end=V.after[parts['release']]['things'][target]
    if before['at']!=support or before['held_by'] is not None:return None,'opening named support state differs'
    if after['at']!=dest or after['held_by']!=actor or V.after[parts['put_down']]['people'][actor]['hands'][a['hand']]!=target:return None,'placement does not preserve continuous grip'
    if end['at']!=dest or end['held_by'] is not None:return None,'release loses named support or retains ownership'
    return dict(format='supported-lift-source-1',authority='SOURCE_RELATION_ONLY',actor=actor,target=target,hand=a['hand'],source_support=support,destination_support=dest,
        placement_action=q['id'],reach=a['id'],grip=parts['grip'],lift=parts['lift'],carry=parts.get('carry'),put_down=parts['put_down'],release=parts['release'],
        source=dict(unit=q['unit'],span=span,quote=quote,event=q['event']),destination_source=dest_source,
        physical_status='NEEDS_COUPLED_CARRY_ROUTE_LOAD_AND_NATIVE_CONTACT_PROOF' if 'carry' in parts else 'NEEDS_EXACT_METRIC_SUPPORT_LOAD_AND_NATIVE_CONTACT_PROOF'),None
