"""Which finishing duties a production owes, read from its own plan, and
whether each has independent evidence on record before delivery.

Pure and read-only. Nothing here makes, renders, decodes, signs, schedules or
releases anything, and nothing here is a gate. It reads:

    the exact selected plan (plan-2, plan/schema.py)   what the story calls for
    studio/production_contract.py, studio/policy.py    which gates exist for it
    studio/gateset.py                                  which code answers a gate
    manifest records and verdict rows                  what is on record

    derive(plan)                    the duties, each OWED, NOT OWED or HELD
    declared(profile)               the existing gates that can answer each duty
    assess(plan, profile, ...)      duty by duty: evidence on record, or held

Three duties are always owed before delivery, in every render profile:
continuity, a shot or sequence check, and an independent audiovisual review.
A production with no sound still owes the review, of the picture and of the
silence the plan declares. Three more depend on the story: a lighting change,
weather and air effects, and occlusion. They are NOT OWED only when the plan
says so in fields this module names in its answer. A plan that is missing,
changed, incomplete, or uses a word this module does not know is HELD, never
NOT OWED.

Where no existing gate answers a duty in a profile the duty is HELD as
NO GATE DECLARED. No gate is invented here and nothing is passed without one.
One good row is not enough. A duty has EVIDENCE ON RECORD only when surviving
rows reach the last delivery record of every rate and, where records are
scoped to a shot, every plan shot the duty is owed for; anything less is
HELD as PARTIAL COVERAGE, with the rates and shots named. Records carry a
frame range without saying which clock it counts (film frames in older
records, native ticks in newer ones), so a frame-scoped record is never
counted as covering a shot.

Evidence is refused when it is a draft, diagnostic, stale, from another plan,
a fixture, made by the renderer, or made by the producer of the thing it
judges. A gate only the owner answers is never taken as a review, and a review
is never taken as the owner's signature: the owner's gates are listed
separately and stay outstanding whatever is on record. The best state a duty
can reach is EVIDENCE ON RECORD, which is not an approval; no signature is
verified here and production_ready is always false.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for _p in (str(ROOT/'gates'),str(ROOT/'studio'),str(ROOT)):
    if _p not in sys.path:sys.path.insert(0,_p)
from finish import department_chain as DC
from plan import schema as X
from manifest import dependency_refs,gates_for

FORMAT='finishing-duties-report-1'
RULES='finishing-duties-1'
AUTHORITY='DUTY_INVENTORY_ONLY_NOT_GATE_PASS_OR_RELEASE'
OWED,NOT_OWED,HELD,ON_RECORD='OWED','NOT OWED','HELD','EVIDENCE ON RECORD'
ALWAYS=('continuity','shot-sequence','audiovisual-review')
CONDITIONAL=('lighting-change','effects-weather','occlusion')
DUTIES=ALWAYS+CONDITIONAL
# The plan's own world state (plan/planner.py opening, plan/schema.py Sim).
# The channel of each world action is read from plan/actions.json.
CHANNEL_STATE=dict(light='light_level',wind='wind',sky='sky')
QUIET=dict(light_level='steady',wind='calm',sky='clear')
DUTY_CHANNELS={'lighting-change':('light',),'effects-weather':('wind','sky')}
def world_verbs():return {k:v['channel'] for k,v in X.ACTIONS.items() if 'world' in v.get('actor',()) and v.get('channel') in CHANNEL_STATE}
def active_values():
    """Every value a world action can leave a channel in, by running the plan's own simulator."""
    out={k:set() for k in QUIET}
    for verb,ch in world_verbs().items():
        sim=X.Sim(dict(people={},things={},world=dict(QUIET,ground='ground',surfaces={})))
        for e in X.ACTIONS[verb]['effects']:getattr(sim,'_do_'+e)(dict(verb=verb,actor='world'),None,None)
        out[CHANNEL_STATE[ch]].add(sim.world[CHANNEL_STATE[ch]])
    return {k:v-{QUIET[k]} for k,v in out.items()}
# Which existing gate names answer which duty. Words looked for in the names
# the policy already uses; a profile with no such gate is held, not passed.
GATE_WORDS={'continuity':lambda g:'continuity' in g,'shot-sequence':lambda g:g=='shot' or 'sequence' in g,'audiovisual-review':lambda g:'audiovisual' in g,
            'lighting-change':lambda g:'light' in g,'effects-weather':lambda g:any(w in g for w in ('effect','precipitation','auxiliary')),
            'occlusion':lambda g:any(w in g for w in ('occlusion','amodal'))}
FIXTURE_WORDS=('fixture','synthetic','sample','placeholder','mock')

def _row(duty,state,because,records=(),shots=None):
    """shots: the plan shots the duty is owed for when it can be narrowed; None means every shot."""
    return dict(duty=duty,owed=state,because=list(because),plan_records=list(records),shots=shots)
def plan_problems(plan):
    """Why this plan cannot be read as the exact selected plan, if it cannot."""
    if not isinstance(plan,dict) or plan.get('format')!=X.FORMAT:return ['not a '+X.FORMAT+' plan']
    try:seal=X.sha({k:v for k,v in plan.items() if k!='plan_sha256'})
    except (TypeError,ValueError):return ['the plan cannot be hashed']
    P=[]
    if plan.get('plan_sha256')!=seal:P.append('the plan does not match its own plan_sha256')
    for k,t in (('opening',dict),('beats',list),('actions',list),('shots',list),('sounds',list),('presence',dict),('unresolved',list),('characters',list),('props',list)):
        if not isinstance(plan.get(k),t):P.append(f'plan field {k} is missing or of the wrong type')
    if not P and (not isinstance(plan['opening'].get('world'),dict) or not plan['shots']):P.append('the plan has no opening world state or no shots')
    return P
def unknown_source(plan):
    """What the source holds that the plan did not read. Any of it could be a duty."""
    out=[]
    if plan.get('status')!='COMPLETE':out.append(f"plan status is {plan.get('status')!r}, not COMPLETE")
    for u in plan['unresolved']:
        out.append('unread source unit '+str(u.get('unit') if isinstance(u,dict) else u))
    return out

def _channel(plan,duty,active,verbs):
    chans=DUTY_CHANNELS[duty];keys=[CHANNEL_STATE[c] for c in chans];owed=[];held=[];seen=[]
    states=[('opening.world',plan['opening']['world'])]
    for b in plan['beats']:
        st=b.get('state') if isinstance(b,dict) else None
        if not isinstance(st,dict) or not isinstance(st.get('world'),dict):held.append('a beat has no recorded world state');continue
        states.append((f"beats[{b.get('id')}].state.world",st['world']))
    for where,w in states:
        for k in keys:
            v=w.get(k)
            if v==QUIET[k]:seen.append(f'{where}.{k}={v}')
            elif isinstance(v,str) and v in active[k]:owed.append(f'{where}.{k}={v}')
            else:held.append(f'{where}.{k}={v!r} is not a value this plan format defines')
    for a in plan['actions']:
        if not isinstance(a,dict) or not isinstance(a.get('verb'),str):held.append('an action has no verb');continue
        if a.get('actor')=='world':
            if a['verb'] not in verbs:held.append(f"world action {a.get('id')} uses the unknown verb {a['verb']!r}")
            elif verbs[a['verb']] in chans:owed.append(f"actions[{a.get('id')}] world {a['verb']}")
    if duty=='lighting-change':
        lights=[s.get('light') if isinstance(s,dict) else None for s in plan['shots']]
        if any(not isinstance(x,str) or not x.strip() for x in lights):held.append('a shot has no light stated')
        elif len(set(lights))>1:owed.append('shots[].light differs between shots: '+' | '.join(sorted(set(lights))))
        else:seen.append('shots[].light is one value in every shot')
    return owed,held,seen+[f'no world action on channel {c}' for c in chans]
def _occlusion(plan):
    owed=[];held=[];seen=[];only=[];props=[p.get('id') for p in plan['props'] if isinstance(p,dict)];people={c.get('id') for c in plan['characters'] if isinstance(c,dict)}
    if len(props)!=len(plan['props']) or len(people)!=len(plan['characters']) or set(plan['presence'])!=people:return [],['the cast, props and presence rows do not agree'],[],None
    w=plan['opening']['world'];surf=w.get('surfaces');ground=w.get('ground')
    if not isinstance(surf,dict) or not isinstance(ground,str):return [],['the opening world names no ground or surfaces'],[],None
    solid=sorted(set(surf)-{ground})
    if solid:owed.append('set surfaces other than the ground can stand in front of a body: '+', '.join(solid))
    if props:owed.append('props share the frame with the cast: '+', '.join(map(str,props)))
    everywhere=bool(owed)
    for s in plan['shots']:
        f=s.get('f') if isinstance(s,dict) else None
        if not (isinstance(f,list) and len(f)==2 and all(type(x) is int for x in f)) or not isinstance(s.get('off_camera'),list):held.append('a shot has no frame range or off-camera list');continue
        here=set()
        for who,rows in plan['presence'].items():
            if not isinstance(rows,list) or any(not isinstance(r,dict) or r.get('state') not in X.PRESENCE or not isinstance(r.get('f'),list) or len(r['f'])!=2 for r in rows):held.append(f'presence of {who} cannot be read');continue
            if any(r['state']=='present' and r['f'][0]<f[1] and f[0]<r['f'][1] for r in rows) and who not in s['off_camera']:here.add(who)
        if len(here)>1:only.append(s.get('id'));owed.append(f"shots[{s.get('id')}] has more than one body in the scene: "+', '.join(sorted(here)))
        else:seen.append(f"shots[{s.get('id')}] bodies in the scene: "+(', '.join(sorted(here)) or 'none'))
    return owed,held,seen+['no props','no set surface but the ground'],None if everywhere or held or any(not isinstance(x,str) for x in only) else only

def derive(plan):
    """The duties this plan owes. Always a row for each of the six."""
    out=[_row('continuity',OWED,['owed by every production before delivery']),_row('shot-sequence',OWED,['owed by every production before delivery'])]
    bad=plan_problems(plan)
    if bad:
        out.append(_row('audiovisual-review',OWED,['owed by every production before delivery; what is heard or declared silent cannot be read from this plan']))
        return out+[_row(d,HELD,bad) for d in CONDITIONAL]
    S=[s for s in plan['sounds'] if isinstance(s,dict)];cues=[s for s in S if s.get('cue')];silent=[s for s in S if s.get('silent_because') and not s.get('cue')]
    why=['owed by every production before delivery',f'{len(cues)} sound cues and {len(silent)} declared silences in the plan to be reviewed against the picture']
    if len(S)!=len(plan['sounds']) or len(cues)+len(silent)!=len(S):why.append('a sound row has neither a cue nor a reason for silence; the review owes that too')
    if not cues:why.append('no cue at all: the review is of the picture and of the declared silence')
    out.append(_row('audiovisual-review',OWED,why,[f"sounds[{s.get('id')}]" for s in S]))
    unknown=unknown_source(plan);active=active_values();verbs=world_verbs()
    for duty in CONDITIONAL:
        owed,held,seen,only=_occlusion(plan) if duty=='occlusion' else (*_channel(plan,duty,active,verbs),None)
        if owed:out.append(_row(duty,OWED,owed+held,owed,only))
        elif held:out.append(_row(duty,HELD,held))
        elif unknown:out.append(_row(duty,HELD,['the plan does not say the source is fully read, so this cannot be ruled out']+unknown))
        else:out.append(_row(duty,NOT_OWED,['the plan records its absence'],seen))
    return out

def declared(profile,policy=None):
    """For each duty, the existing gates of this profile that can answer it,
    on a required role of a finishing department on the way to delivery (the
    shot or sequence check and the audiovisual review: of the quality-control
    or delivery departments). A gate on planning, design or world records is
    about the source, not the finished picture, and does not count.
    Owner-only gates are listed apart: they are the owner's, never a review."""
    return _declared(profile,DC._policy(policy))[0]
def terminal(Q,C,ends):
    """The delivery roles nothing else in delivery is made from: the last record of each rate."""
    return sorted(t for t in ends if not any(t in C[u] for u in ends if u!=t))
def _declared(profile,policy):
    Q=DC.roles(profile);C=DC.closure(Q);H=policy.get('human',{})
    ends=[i for i,v in Q.items() if v.department in DC.DELIVERY_DEPARTMENTS and DC.required(v)]
    scope=set(ends)|{j for i in ends for j in C[i]}|{i for i,v in Q.items() if v.department in DC.QC_DEPARTMENTS|DC.DELIVERY_DEPARTMENTS and set(ends)&C[i]}
    late=DC.QC_DEPARTMENTS|DC.DELIVERY_DEPARTMENTS;out={d:[] for d in DUTIES};owner=[]
    for i in sorted(scope):
        if not DC.required(Q[i]):continue
        for k,_ in Q[i].kinds:
            for g,rv in gates_for(policy,k)[0].items():
                if H.get(g)=='owner':owner.append(dict(role=i,kind=k,gate=g,rule_version=rv));continue
                if str(rv).startswith('not-'):continue
                for d in DUTIES:
                    # film/finished_review.py derives the duties only some stories owe from the plan, inside the film's continuity gate;
                    # the mixed-master playback review (film/ordinary_prop_playback.py) owes the same units and continuity
                    if d in CONDITIONAL and k=='film' and g=='continuity' or d in (*CONDITIONAL,'continuity') and k=='ordinary-prop-playback-jobs' and g=='ordinary-prop-audiovisual-review':out[d].append(dict(role=i,kind=k,gate=g,rule_version=rv,signer=H.get(g)));continue
                    if GATE_WORDS[d](g) and Q[i].department in (late if d in ('shot-sequence','audiovisual-review') else DC.FINISHING):out[d].append(dict(role=i,kind=k,gate=g,rule_version=rv,signer=H.get(g)))
    return dict(delivery_roles=sorted(ends),gates=out,owner_gates=owner,no_gate_declared=[d for d in DUTIES if not out[d]]),Q,C

def _stem(path):return Path(str(path)).stem
def assess(plan,profile,evidence,artifacts,verdicts,producer,plan_artifact,*,policy=None,routes=None):
    """Duty by duty: independent evidence on record, or held and why.

    evidence       rows {duty, artifact, gate, judged}: the verdict of `gate` on
                   record `artifact` is offered for `duty`; `judged` is the record
                   of the picture or sound it is about (may be the same record)
    artifacts      manifest records by id;  verdicts  manifest verdict rows
    producer       record id -> the contract role whose stage made it
    plan_artifact  the record id of the exact selected plan
    """
    policy=DC._policy(policy);routes=DC._routes(routes);H=policy.get('human',{});D,Q,C=_declared(profile,policy);duties=derive(plan)
    DC.need(isinstance(evidence,list) and isinstance(artifacts,dict) and isinstance(verdicts,list) and isinstance(producer,dict),'evidence rows, records, verdict rows and a producer map required')
    renderers={_stem(w) for v in Q.values() if v.department=='render' for w in v.workers}
    up={}
    def upstream(i):
        if i in up:return up[i]
        seen=set();todo=[i]
        while todo:
            a=artifacts.get(todo.pop())
            try:refs=dependency_refs(a) if a else []
            except (ValueError,TypeError,KeyError,AttributeError):refs=[]
            for p in refs:
                if p['id'] not in seen:seen.add(p['id']);todo.append(p['id'])
        up[i]=seen;return seen
    def refuse(e,duty):
        """Every reason this row is not independent evidence for this duty."""
        R=[];i=e.get('artifact');g=e.get('gate');j=e.get('judged');a=artifacts.get(i)
        if a is None or j not in artifacts:return ['UNREGISTERED: the evidence or the thing judged is not on record']
        if not any(x['kind']==a.get('kind') and x['gate']==g for x in D['gates'][duty]):
            R.append('OWNER GATE: a gate only the owner answers is not an independent review' if H.get(g)=='owner' else 'WRONG GATE: this gate is not one this profile declares for this duty')
        if e.get('as_owner_signature'):R.append('NOT AN OWNER SIGNATURE: a review is never taken as the owner signing')
        F,V=DC.record_state(a,artifacts,verdicts,policy,routes)
        R+=[f"{x['code']}: {x['detail']}" for x in F if x['gate'] in (None,g)]+[f"{x['code']}: {x['detail']}" for x in V if x['gate']==g and x['code']!='SIGNATURE UNVERIFIED']
        if j!=i:
            FJ,_=DC.record_state(artifacts[j],artifacts,verdicts,policy,routes)
            R+=[f"{x['code']}: the thing judged: {x['detail']}" for x in FJ if x['gate'] is None]
            if j not in upstream(i):R.append('FOREIGN SCOPE: the evidence was not made from the record it is offered for')
        if plan_artifact not in artifacts or plan_artifact not in upstream(j)|{j}:R.append('FOREIGN SCOPE: the thing judged was not made from the exact selected plan')
        pi,pj=producer.get(i),producer.get(j)
        if pi not in Q or pj not in Q:R.append('FOREIGN SCOPE: no role of this profile made the evidence or the thing judged');return R
        if Q[pi].mode=='diagnostic' or Q[pj].mode=='diagnostic':R.append('DIAGNOSTIC: a diagnostic branch is not production evidence')
        row=DC._verdict(verdicts,a,g,dict(gates_for(policy,a['kind'])[0]).get(g)) if isinstance(a.get('version'),int) else None
        words=' '.join(str(x) for x in ((row or {}).get('tool'),a.get('note'),a.get('path'))).lower()
        if row is None or any(w in words for w in FIXTURE_WORDS) or e.get('fixture') is not False:R.append('FIXTURE: fixture, sample or unmarked evidence is not evidence of a production')
        if j!=i:
            if Q[pi].department=='render':R.append('RENDERER: evidence made by the renderer does not judge its own picture')
            if pi==pj or {_stem(w) for w in Q[pi].workers}&{_stem(w) for w in Q[pj].workers}:R.append('SAME PRODUCER: made by the producer of the thing it judges')
        if g not in H:
            route=routes.get(a.get('kind'),{}).get(g);code={_stem(f) for f in route[1]}|{route[0].__module__.split('.')[-1]} if route else set()
            if code&renderers:R.append('RENDERER: the checker that answers this gate shares code with the renderer')
            if code&{_stem(w) for w in Q[pj].workers}:R.append('SAME PRODUCER: the checker that answers this gate shares code with the producer of the thing it judges')
        return R
    ids=[x.get('id') for x in plan['shots']] if not plan_problems(plan) else None
    plan_shots=ids if ids and all(isinstance(x,str) and x for x in ids) and len(set(ids))==len(ids) else None
    def scope(e):
        """(the plan shot this row is about, or None for the whole film; why it cannot be placed)"""
        a,b=artifacts.get(e.get('artifact')),artifacts.get(e.get('judged'))
        if a is None or b is None:return None,[]
        if a.get('frames') is not None or b.get('frames') is not None:return None,['FRAME SCOPE: the record covers a frame range; records do not say which clock their frames count, so how much of a shot it covers cannot be established']
        sh={x.get('shot') for x in (a,b)}-{None}
        if not sh:return None,[]
        if len(sh)>1:return None,['SHOT SCOPE: the evidence and the thing judged name different shots']
        sh=sh.pop()
        if plan_shots is None or sh not in plan_shots:return None,[f'UNKNOWN SHOT: {sh!r} is not a shot of the selected plan']
        return sh,[]
    ends=terminal(Q,C,D['delivery_roles']);made={}
    for i,r in producer.items():
        if i in artifacts:made.setdefault(r,[]).append(i)
    reach={};delivered={}
    for t in ends:
        ok=[i for i in sorted(made.get(t,[])) if not [x for x in DC.record_state(artifacts[i],artifacts,verdicts,policy,routes)[0] if x['gate'] is None]]
        delivered[t]=ok;reach[t]=set(ok)|{j for i in ok for j in upstream(i)}
    def cover(good,owed_shots):
        """Every last delivery record, at every rate, and every owed shot needs a surviving row."""
        gaps=[];rate=lambda t:Q[t].rate
        if owed_shots is None:return dict(rates_covered=[],rates_uncovered=sorted({rate(t) for t in ends},key=str),shots_covered=[],shots_uncovered=[],uncovered=[]),['PARTIAL COVERAGE: the shots of the selected plan cannot be read, so no evidence can be shown to cover them']
        for t in ends:
            if not delivered[t]:gaps.append(dict(role=t,rate=rate(t),shots=list(owed_shots),why='no delivered record of this role is on record and current'));continue
            rows=[sh for e,sh in good if e['judged'] in reach[t]];miss=[] if None in rows else [x for x in owed_shots if x not in rows]
            if miss:gaps.append(dict(role=t,rate=rate(t),shots=miss,why='no independent evidence reaches this delivered record for these shots'))
        bad={g['rate'] for g in gaps};lost={x for g in gaps for x in g['shots']}
        return (dict(rates_covered=sorted({rate(t) for t in ends}-bad,key=str),rates_uncovered=sorted(bad,key=str),shots_covered=[x for x in owed_shots if x not in lost],shots_uncovered=[x for x in owed_shots if x in lost],uncovered=gaps),
                [f"PARTIAL COVERAGE: {g['role']} (rate {g['rate']}): {g['why']}: {', '.join(g['shots'])}" for g in gaps])
    rows=[]
    for d in duties:
        duty=d['duty'];offered=[e for e in evidence if isinstance(e,dict) and e.get('duty')==duty];r=dict(d,gates=D['gates'][duty],evidence=[])
        if d['owed']==NOT_OWED:r['state']=NOT_OWED;r['held_because']=[]
        elif d['owed']==HELD:r['state']=HELD;r['held_because']=['UNKNOWN OBLIGATION: '+x for x in d['because']]
        elif not D['gates'][duty]:r['state']=HELD;r['held_because']=['NO GATE DECLARED: this profile has no existing gate that answers this duty; none is invented here']
        else:
            good=[]
            for e in offered:
                sh,out=scope(e);why=refuse(e,duty)+out;r['evidence'].append(dict(artifact=e.get('artifact'),gate=e.get('gate'),judged=e.get('judged'),shot=sh,refused=why));good+=[] if why else [(e,sh)]
            r['coverage'],gaps=cover(good,plan_shots if d['shots'] is None or plan_shots is None else [x for x in plan_shots if x in d['shots']])
            r['state']=ON_RECORD if good and not gaps else HELD
            r['held_because']=([] if good else ['NO EVIDENCE: nothing independent is on record for this duty'] if not offered else ['every offered row was refused'])+gaps
        if d['owed']!=OWED and offered:r['unused_evidence']=len(offered)
        rows.append(r)
    held=[r['duty'] for r in rows if r['state']==HELD]
    owner=[dict(x,why='the owner answers this gate for the exact delivered version; no review or record here stands in for it') for x in D['owner_gates']]
    return dict(format=FORMAT,version=RULES,authority=AUTHORITY,profile=profile,plan_sha256=plan.get('plan_sha256') if isinstance(plan,dict) else None,
                duties=rows,held_duties=held,delivery='HELD' ,delivery_held_because=[f'duty {x} is held' for x in held]+['owner approval of the actual scene and video is outstanding','no verdict was witnessed and no signature was verified here'],
                duties_have_evidence_on_record=not held,owner_approval_after_build=owner+[dict(role=None,kind=None,gate=None,rule_version=None,why='the owner looks at and listens to the real delivered scene; nothing made before the build can answer this')],
                no_gate_declared=D['no_gate_declared'],signatures_verified=False,witnessed=False,production_ready=False)
