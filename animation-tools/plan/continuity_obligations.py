"""Source-only persistent living world and off-camera continuity obligations.
No motion is invented or assumed from a held shot. Native world compiler,
actor states and physical/visual witnesses must resolve these obligations.
"""
import copy,hashlib,json
try:from . import schema as X,planner as PP,passive_placement as PS, reaction_source as RS, source_population as POP
except ImportError:import schema as X,planner as PP,passive_placement as PS, reaction_source as RS, source_population as POP
FORMAT='source-continuity-1'
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def merged(rows):
    out=[]
    for r in rows:
        if out and out[-1]['f'][1]==r['f'][0] and {k:v for k,v in out[-1].items() if k!='f'}=={k:v for k,v in r.items() if k!='f'}:out[-1]['f'][1]=r['f'][1]
        else:out.append(r)
    return out
def _partition(v,sh):
    B={0,v.N}
    for t in v.T.values():B.update((*t['f'],t['effect']))
    for s in sh:B.update(s['f'])
    need(all(type(k) is int and 0<=k<=v.N for k in B),'invalid source continuity interval')
    q=sorted(B);return list(zip(q,q[1:]))
def derive(plan):
    """Canonical ledger for every named actor and prop for the entire plan.

    'in_shot_intent' means selected by the shot plan, not visible pixels.
    Symbolic prop locations are not surfaces, loads or positions.
    """
    need(plan.get('format')=='plan-2' and plan['plan_sha256']==X.sha({k:v for k,v in plan.items() if k!='plan_sha256'}),'plan seal invalid')
    bad=[r for r in X.check(plan) if r['verdict']=='FAIL'];need(not bad,'failed source plan cannot be treated as world continuity')
    V=X.View(plan);need(V.N>0,'empty film')
    C={a['id']:a for a in plan['characters']};Q={a['id']:a for a in plan['props']}
    need(set(C)==set(plan['presence'])==V.people and set(Q)==V.props,'foreign/missing world identity')
    A=plan['actions'];E={r['id']:r for r in plan['reader']['events']};shots=plan['shots'];cursor=0
    for sh in shots:
        need(sh['f'][0]==cursor and sh['f'][1]>cursor,'invalid shot interval');cursor=sh['f'][1]
    need(cursor==V.N,'shot interval does not fill film')
    actors={a:[] for a in C};props={q:[] for q in Q};owed=[]
    passive,_=PS.collect(plan['source'],plan['reader'].get('relations',[]),plan['props'],plan['reader']['events'])
    opening_context={k for r in passive for k in (r['target'],r['support'])}
    # State replay partitioned only at exact effect/phase/cut boundaries;
    # camera cuts never reset world identity, state or owner.
    for lo,hi in _partition(V,shots):
        st=V.state_at(lo);shot=next(s for s in shots if s['f'][0]<=lo<s['f'][1])
        for who,person in C.items():
            p=st['people'][who];life=[r for r in plan['presence'][who] if r['f'][0]<=lo<r['f'][1]]
            need(len(life)==1 and (life[0]['state']=='present')==p['present'],'presence differs from source replay '+who)
            active=[a for a in A if a['actor']==who and V.T[a['id']]['f'][0]<=lo<V.T[a['id']]['f'][1]]
            camera=who==shot['focus'] or who in shot['extra'];att=p['attention']
            # Last valid attention is not evidence of continued gaze,
            # especially once the target leaves the world.
            attention='UNSPECIFIED' if att is None else 'DEPARTED_TARGET_REQUIRES_RETARGET_OR_LAST_KNOWN_LOCATION' if att in C and not st['people'][att]['present'] else 'LAST_SOURCE_STATE_NOT_MEASURED_GAZE'
            actions=[dict(id=a['id'],verb=a['verb'],event=a['event'],role=a['role'],source=copy.deepcopy(a['prov']),status='SOURCE_ACTION_REQUIREMENT' if a['role']=='told' else 'INFERRED_ACTION_REVIEW') for a in active]
            kinetic=[a for a in active if X.ACTIONS[a['verb']]['purpose']!='rest']
            waiting=[a for a in active if a['verb']=='wait' and a['role']=='told']
            # Only full active told wait counts as source-authored rest;
            # a conscious actor can wait while blinking/breathing but those
            # quantities still need a native individual performance.
            behavior='ABSENT_LIFECYCLE' if not p['present'] else 'CONTACT_OR_ACTION' if kinetic else 'SOURCE_WAIT_WITH_LIVING_IDLE' if waiting else 'UNSPECIFIED_LIVING_IDLE'
            hold=[]
            if p['present']:
                if not kinetic and p['conscious']:hold.append('individual breathing/eye/body idle variation or justified measured stillness')
                if behavior=='UNSPECIFIED_LIVING_IDLE':hold.append('source does not state idle activity; distinct authoring and review required')
                if attention=='UNSPECIFIED' and p['conscious']:hold.append('attention/gaze unknown; do not copy camera focus or another actor')
                if attention.startswith('DEPARTED'):hold.append('target left scene; exact last-known point or source-grounded retarget needed')
                if not camera:hold.append('continue independent world state/native motion even outside planned shot')
                if camera:hold.append('actual visible/occluded parts checked from native projection and pixels')
            row=dict(f=[lo,hi],shot=shot['id'],present=p['present'],in_shot_intent=camera,
                      state=copy.deepcopy(p),identity=copy.deepcopy(person['prov']),behavior=behavior,
                      activity=actions,attention_authority=attention,obligations=hold)
            actors[who].append(row)
        for q,prop in Q.items():
            state=st['things'][q];owner=state['held_by'];holders=[dict(actor=a,hand=h) for a,row in st['people'].items() for h,v in row['hands'].items() if v==q]
            need((owner is None and not holders) or (owner in C and holders and all(r['actor']==owner for r in holders)),'prop ownership contradictory')
            # Fixed and held props persist even when unseen; absence needs
            # explicit destruction/consumption or lifecycle, not a cut.
            props[q].append(dict(f=[lo,hi],shot=shot['id'],identity=copy.deepcopy(prop['prov']),kind=prop['kind'],state=copy.deepcopy(state),holders=holders,
                relevant_in_shot=(shot is shots[0] and q in opening_context) or q==shot['focus'] or q in shot.get('extra',[]) or any(a['target']==q and V.T[a['id']]['f'][0]<=lo<V.T[a['id']]['f'][1] for a in A),
                obligations=['persistent exact registered prop identity and finite world transform through all cuts','verify actual support/attachment/contact, symbolic location is not metric evidence']))
    # Independent source rules identify candidate reaction needs; do not
    # invent a response for unknown exposure/witness, or call proximity proven.
    causes=RS.cause_rows(plan['source'],plan['reader'].get('relations',[]),A)
    explicit=[]
    for c in causes:
        if c['origin'] not in C or c['actor'] not in C or c['origin']==c['actor']:continue
        a,b=V.A[c['cause_action']],V.A[c['effect_action']]
        cf=V.T[a['id']]['f'];ef=V.T[b['id']]['f'];origin=c['origin'];who=c['actor']
        def coverage(w,f):
            return [dict(f=[max(f[0],r['f'][0]),min(f[1],r['f'][1])],shot=r['shot'],present=r['present'],in_shot_intent=r['in_shot_intent']) for r in actors[w] if r['f'][0]<f[1] and f[0]<r['f'][1]]
        explicit.append(dict(**c,cause_f=cf,effect_f=ef,cause_shots=[s['id'] for s in shots if s['f'][0]<cf[1] and cf[0]<s['f'][1]],effect_shots=[s['id'] for s in shots if s['f'][0]<ef[1] and ef[0]<s['f'][1]],origin_cue_coverage=coverage(origin,cf),recipient_cue_coverage=coverage(who,cf),recipient_response_coverage=coverage(who,ef),response_timing=dict(start_after_cue_start=ef[0]>=cf[0],start_after_cue_effect=ef[0]>=V.T[a['id']]['effect'],cause_effect=V.T[a['id']]['effect'],authority='TIMING_CANDIDATE_ONLY'),native_response_hold='source causal assertion does not establish perception, compatible source action schedule, or physical/visual response'))
    for a,who,role,verbs,can in PP.owes(V):
        existing=[r for r in plan['reactions'] if r['to']==a['id'] and r['actor']==who and r['role']==role]
        need(len(existing)==1,'missing/duplicated source reaction obligation')
        r=existing[0];response=V.A.get(r.get('by'))
        if response:need(response['actor']==who and response['verb'] in verbs,'wrong reaction identity')
        owed.append(dict(action=a['id'],entity=who,role=role,source=copy.deepcopy(a['prov']),eligible_by_symbolic_state=can,
              allowed=verbs,response=r['by'],response_authority=RS.disposition(a,response,causes),
              obligation='actual perception/radius/time/condition and distinct native response must be independently established'))
    population,_=POP.roster(plan['source'],plan['characters'],X.stem,known_people=X.LEX['people']+X.LEX['relations'])
    for group in population:
        if group['kind']!='SINGLE_ACTOR_MENTION':
            group['member_obligations']=[dict(actor=w,identity=copy.deepcopy(C[w]['prov']),individual_lifecycle_required=True,individual_geometry_motion_visibility_required=True,individual_voice_and_pose_not_derived=True,physical_approved=False) for w in group['members']]
    group_actions,_=POP.group_actions(plan['source'],population,A,X.VERB_FORMS)
    return dict(format=FORMAT,authority='SOURCE_WORLD_OBLIGATIONS_ONLY',plan_sha256=plan['plan_sha256'],source_sha256=plan['source']['sha256'],fps=plan['fps'],frames=V.N,
                actors={k:merged(v) for k,v in actors.items()},props={k:merged(v) for k,v in props.items()},reactions=owed,explicit_causal_reactions=explicit,population=population,group_actions=group_actions,source_holds=copy.deepcopy(plan['unresolved']),
                production_eligible=False,world_verified=False,requires_native_review=True)
def verify(plan,raw):
    need(type(raw) is bytes and canon(derive(plan))==raw,'source continuity differs from independent replay')
    return True

def hold_issues(V):
    """Independent source provenance check used on the actual PLN-16 gate."""
    errors=[];keys=set()
    for h in V.P['holds']:
        a,b=h['f'];who=h['who'];key=(who,a,b)
        if key in keys:errors.append((who,h['f'],'duplicate hold span'))
        keys.add(key)
        if who not in V.people or not all(type(k) is int for k in (a,b)) or not 0<=a<b<=V.N:
            errors.append((who,h['f'],'invalid hold identity or span'));continue
        if h['prov'].get('kind')=='source':
            valid=[r for r in V.A.values() if r['actor']==who and r['verb']=='wait' and r['role']=='told' and r['prov']==h['prov'] and V.T[r['id']]['f'][0]<=a and V.T[r['id']]['f'][1]>=b]
            if not valid:errors.append((who,h['f'],'source hold provenance does not cover this actor and whole interval'))
        # The old planner used other actors' camera focus to claim gaze.
        # A source hold cannot smuggle this claim back as a reason.
        if h['reason'].startswith('attention is on '):
            target=h['reason'].split(',')[0].removeprefix('attention is on ')
            B={a,b-1,*[t['effect'] for t in V.T.values() if a<t['effect']<b]}
            if any(V.state_at(k)['people'][who]['attention']!=target for k in B):errors.append((who,h['f'],'hold reason invents attention from another actor/camera focus'))
    return errors
