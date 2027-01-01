"""Current source-to-native directed reaction obligation work record.

Exact PP.owes, source recipient/causal relation, actual native request/state,
actor-world response links and independent ACT-03 motion measurements. AP's
actor-relative geometry is retained without equating a centre ray, camera
visibility or a source utterance with actual perception/comprehension.
No new physical/art/audio authority and no invented answer for an offscreen
actor. An unresolved or inferred causal disposition stays declared HOLD.
"""
import copy,re
from pathlib import Path
from world import actor_perception as AP,actor_state as ACT,plan_world as PW,reaction_head_scope as HEAD
from motion import source_performance as SP,stage as ST,worker as W
from plan import schema as X,planner as PP
from finish import production_cels as PC,production_cel_worker as CW
from studio import role_output as RO
from grey3d.motion3_clock import MotionClock

KIND=MODE='source-reaction-scope';RULES=KIND+'-5';WORKER='world/source_reaction_scope.py'
ROLES=SP.BASE|{SP.KIND,'stage','motion','actor-state-plan','actor-state-tracks','actor-visibility'}
need=PC.need;wait=PC.wait

def declaration(i):
    need(PC.AD.ident(i),'exact source reaction output identity');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def sha(d):return W.sha(W.canon(d))
def keyed(rows,label):
    need(type(rows) is list and all(isinstance(x,dict) and isinstance(x.get('id'),str) and x['id'] for x in rows),'missing exact '+label+' roster')
    q={x['id']:x for x in rows};need(len(q)==len(rows),'duplicate '+label+' id');return q

def obligations(P,reading,req):
    """Exact source causal obligation universe; no native approval."""
    V=X.View(P);actual=keyed(P['reactions'],'source reaction');by={}
    for q in actual.values():
        k=(q['to'],q['actor'],q['role']);need(k not in by,'duplicated source response actor/action/role');by[k]=q
    owed={}
    for a,who,role,verbs,can in PP.owes(V):
        k=(a['id'],who,role);need(k not in owed,'duplicate independently owed source reaction')
        owed[k]=(a,verbs,can)
    need(set(by)==set(owed),'missing or foreign independently owed source reaction')
    known=keyed(reading['events'],'read source event')
    result=[]
    for k,(a,verbs,can) in sorted(owed.items()):
        q=by[k];lo,hi=V.T[a['id']]['f'];window=[lo+X.REACTION,min(V.N,hi+X.ANSWER)]
        r=V.A.get(q['by']);cause=[];body=None
        if q['by'] is None:
            need(isinstance(q.get('none_because'),str) and q['none_because'].strip(),'explicit source no-response reason absent')
        else:
            need(r and r['actor']==k[1] and r['verb'] in verbs and r['id']!=a['id'],'foreign source response actor/action/verb')
            f=V.T[r['id']]['f'];need(window[0]<=f[0]<=window[1] and q['none_because'] is None,'source response outside exact causal window')
            if r['role']=='told':
                need(r['event'] in known and r['prov']==known[r['event']]['prov']==q['prov'],'foreign told source response words')
                cause=[copy.deepcopy(z) for z in reading.get('relations',[]) if z.get('type')=='cause' and z.get('cause')==a.get('event') and z.get('effect')==r['event']]
            else:
                need(r.get('because_of')==a['id'] or any(x.get('type')=='answers' and x.get('to')==a['id'] for x in r.get('relations',[])),'inferred source response lost causal link')
            body=dict(action=r['id'],event=r.get('event'),actor=r['actor'],verb=r['verb'],f=f,role=r['role'],source=copy.deepcopy(r['prov']))
        result.append(dict(id=q['id'],action=a['id'],event=a.get('event'),origin=a['actor'],actor=k[1],role=k[2],source=copy.deepcopy(a['prov']),source_action_role=a['role'],source_event_verb=a['verb'],event_f=[lo,hi],allowed_response_f=window,able_before_event=can,
            response=body,source_cause_relations=cause,none_because=q.get('none_because'),perception_approved=False))
    # AP independently extends the performance roster to all reactions.
    # Its source-directed pairs include no-answer rows as well as event
    # addressees; a solitary gesture is NOT invented into a recipient.
    AP.source_roster(P,req)
    return result

def native_body(P,S,M,row,scale):
    r=row['response'];want=ST.VERB.get(r['verb']);a=r['action'];span=[x*scale for x in r['f']]
    requests=[q for q in S['requests'] if q['id']==a]
    if want is None:
        if r['verb'] in SP.SPEECH and len(requests)==1 and requests[0]['verb']=='narrator_recount':
            q=requests[0];need(q['actor']==r['actor'] and q['i']==span and S.get('source',{}).get('narrator_disposition_sha256'),'foreign narrator response request')
            return dict(status='HOLD',reason='narrator response requires exact independently reviewed source body disposition; no inferred diegetic action',i=span)
        need(not requests,'unsupported source response silently substituted in native stage')
        return dict(status='HOLD',reason='source response verb has no implemented native body request',i=span)
    if not requests:return dict(status='HOLD',reason='exact owed source response native request missing',i=span)
    need(len(requests)==1,'duplicate native source response request')
    q=requests[0];need(q['actor']==r['actor'] and q['verb']==want and q['i']==span,'native response actor, action, or exact clock changed')
    original=next(a for a in P['actions'] if a['id']==r['action'])
    if original.get('target') is not None:need(original['target'] in (q.get('target') or {}).values(),'native response target differs from exact source')
    need(q.get('recipient')==original.get('recipient'),'native response recipient changed')
    actual=[v for v in M.get('state',{}).get(r['actor'],[]) if v.get('request')==r['action']]
    if not actual:return dict(status='HOLD',reason='exact source response actual native state absent',i=span)
    need(len(actual)==1 and actual[0]['i']==span and actual[0]['action']==want,'actual native source response state/clock differs')
    need(all(r['actor'] in M['samples'][i]['actors'] for i in range(*span)),'actual response actor disappears during native action')
    return dict(status='NATIVE_REQUEST_AND_ACTUAL_STATE',i=span,request_sha256=sha(q),state_sha256=sha(actual[0]))

def inability(P,V,row,M,tracks,scale):
    """A planner explanation is NOT source proof of no response.
    Require a continuous exact SOURCE-told inability transition and native
    lifecycle/consciousness/condition readback throughout response window.
    This establishes a source disposition, not subjective inability.
    """
    who=row['actor'];lo,hi=row['allowed_response_f'];event=row['action']
    if row['able_before_event'] or lo>=hi:return None
    # The start condition must already be unable when the event reaches
    # this actor. No late fall/exit justifies omission before its onset.
    if X.able(V.before[event]['people'][who]):return None
    anchors=[];last=None
    for f in range(row['event_f'][0],min(V.N,hi)+1):
        state=V.state_at(f)['people'][who]
        if X.able(state):return None
        changed=[]
        for aid in V.order:
            if V.T[aid]['effect']>f or aid not in V.after:continue
            before=V.before[aid]['people'][who];after=V.after[aid]['people'][who]
            if any(before[k]!=after[k] for k in ('present','conscious','balance')):changed.append(aid)
        if not changed:return None  # no inferred initial inability
        cause=V.A[changed[-1]];a=V.before[cause['id']]['people'][who];b=V.after[cause['id']]['people'][who]
        if cause['role']!='told' or cause['prov']['kind']!='source' or not X.able(a) or X.able(b):return None
        for i in ([f*scale] if f==V.N else range(f*scale,min((f+1)*scale,len(tracks[who]['samples'])))):
            v=tracks[who]['samples'][i];need(v['i']==i and v['present']==state['present'] and (who in M['samples'][i]['actors'])==state['present'],'actual source no-response lifecycle contradicts source')
            if state['present']:
                x=v.get('state');need(isinstance(x,dict) and x['conscious']==state['conscious'],'native source inability consciousness differs')
                if not state['conscious'] and x['condition'] not in ('unconscious','dead'):return None
                if state['conscious'] and state['balance']=='falling' and x['posture'] not in ('thrown','floating'):return None
                if state['conscious'] and state['balance']=='held' and x['posture']!='carried':return None
        if cause['id']!=last:anchors.append(dict(action=cause['id'],event=cause['event'],source=cause['prov'],effect_f=V.T[cause['id']]['effect']));last=cause['id']
    return anchors or None

def actor_response(P,row,actor_events,actor_rows,tracks,scale):
    """Bind actual ACT-03 measured named event and response, not a nearby
    unrelated action or a camera-visible person."""
    eid='event-'+row['action'];a=next(x for x in P['actions'] if x['id']==row['action']);e=actor_events.get(eid)
    v=row['response'];which=row['actor'];window=[x*scale for x in row['allowed_response_f']]
    if e is None:return dict(status='HOLD',reason='exact source reaction event absent from actor-state plan')
    need(e['i']==[x*scale for x in row['event_f']] and e['source']=='plan action '+a['id']+' '+X.sha(a) and e['reason']==a['verb'] and which in e['subjects'],'actual actor world event source/time/subjects changed')
    expected=PW.VERB.get(v['verb'])
    r=[x for x in e['responses'] if x['actor']==which]
    if not r or expected is None:return dict(status='HOLD',reason='exact named source response not independently in actor-state plan')
    need(len(r)==1 and r[0]['window']==window and r[0]['action']==expected,'actual actor-state source response action/window changed')
    span=[x*scale for x in v['f']];first=tracks[which]['samples'][span[0]];st=first.get('state')
    if not st or eid not in st['responds_to'] or st['action']!=expected:return dict(status='HOLD',reason='exact native source reaction link absent at response onset')
    # Independently run ACT.check, then bind its measured evidence to this
    # exact actor/event and expected response start. No neighboring finding.
    hits=[q for q in actor_rows if q['rule']=='ACT-03' and q['entity']==which and q['observed'].startswith(eid+' ')]
    need(not any(q['verdict']=='FAIL' for q in hits),'actual native response geometry failed '+eid)
    good=[q for q in hits if q['verdict']=='PASS' and q['observed'].startswith(eid+' required ') and q.get('i') and q['i'][0]==span[0] and window[0]<=q['i'][0]<=q['i'][1]<=window[1]]
    if len(good)!=1 or any(q['verdict']!='PASS' for q in hits):return dict(status='HOLD',reason='independent current ACT-03 source response behavior not completely measured',findings=hits)
    return dict(status='ACTUAL_RESPONSE_BEHAVIOR_MEASURED',event=eid,window=window,measurement=good[0])

# Source words are a conservative missing-sensory sentinel, never
# a modality inference or substitute for independently checked reading.
SENSORY_WORDS=re.compile(r'\b(?:saw|seen|sees?|seeing|heard|hears?|hearing|notic(?:e|es|ed|ing)|listen(?:s|ed|ing)?|felt|feels?|feeling|smell(?:s|ed|ing)?|tast(?:e|es|ed|ing))\b',re.I)

def causal_depiction_holds(row,geometry):
    """Only source-explicit non-sensory causal DEPICTION can be ready at
    the planning stage. This is not a subjective perception claim. Actual
    sensory semantics/unknown causal origin or obstruction remain held;
    later final pixels/audio are separately required, not a pre-render loop.
    """
    holds=[];r=row['response']
    if (row.get('native_body') or {}).get('status')!='NATIVE_REQUEST_AND_ACTUAL_STATE' or (row.get('actor_response') or {}).get('status')!='ACTUAL_RESPONSE_BEHAVIOR_MEASURED':
        holds.append('exact current native request/state and independent source-response measurement required')
    if row['source_action_role']!='told' or r['role']!='told' or not row['source_cause_relations']:
        holds.append('reaction causal meaning not explicit independently read source; exact independent treatment review owed')
    quotes=[row['source'].get('quote',''),r['source'].get('quote',''),*[q.get('quote','') for q in row['source_cause_relations']]]
    if row['source_event_verb'] in ('speak','shout','listen','notice','thunder') or r['verb'] in ('listen','notice','speak','shout') or any(SENSORY_WORDS.search(q) for q in quotes):
        holds.append('explicit source sensory/voice prerequisite not independently measured; no inferred modality')
    # AP pre-response geometry is exact native half-open prerequisite
    # coverage. Non-sensory source causation does not assert gaze direction
    # (e.g. a touch or movement can be depicted without eye tracking), but
    # a foreign/absent origin or unresolved obstruction cannot be waived.
    pre=geometry.get('pre_response',{}).get(row['id'],{});runs=pre.get('pre_response_runs',[])
    if not pre.get('pre_response_event_i') or not runs or any(
        not q['state']['observer_present'] or q['state']['observer_conscious'] is not True or q['state']['target_present'] is not True or q['state']['centre_ray']!='NO_INTERSECTION_IN_REGISTERED_GEOMETRY_ONLY'
        for q in runs):
        holds.append('exact source causal actor-relative pre-response geometry or origin unresolved')
    return holds

def prop_directed(P,S,M,req,scale):
    """The exact nonhuman source target is not an actor/addressee. Bind
    its stage object and actual native transforms independently; the
    actor-only AP ray checker cannot establish object-directed visibility,
    exact pointing geometry or subjective perception. Keep those held.
    """
    props=keyed(P['props'],'source prop');things=keyed(S['things'],'stage thing');objects=keyed(M['objects'],'native object');out=[]
    V=X.View(P)
    for r in req['events']:
        target=r['target']
        if target not in props or r['verb'] not in ('look','point','notice','listen','nod'):continue
        a=V.A[r['action']];need(a['target']==target and a['actor']==r['actor'],'foreign exact source prop target')
        span=[x*scale for x in r['frame_window']];body=native_body(P,S,M,dict(response=dict(action=r['action'],actor=r['actor'],verb=r['verb'],f=r['frame_window'])),scale)
        holds=[]
        if body['status']=='HOLD':holds.append(body['reason'])
        st=things.get(target);obj=objects.get(target);geometry=dict(status='NONACTOR_TARGET_GEOMETRY_UNRESOLVED',target_kind='prop',target=target,i=span,stage_thing_sha256=None,native_object_sha256=None,source_prop_sha256=sha(props[target]))
        if st is not None and obj is not None and target in M.get('things',{}):
            geometry.update(status='EXACT_NATIVE_PROP_TRANSFORM_ONLY',stage_thing_sha256=sha(st),native_object_sha256=sha(obj))
        else:holds.append('exact source target missing current finite stage/native object geometry')
        holds.append('independent object-directed head/pointing/finite occlusion geometry not implemented; no actor/addressee or perception inferred')
        out.append(dict(id='directed/'+r['action']+'/prop/'+target,event=r['event'],action=r['action'],actor=r['actor'],source=r['source'],geometry=geometry,native_body=body,holds=holds,perception_approved=False,visual_review_owed=True))
    return out

def derive_numeric(source,reading,intent,P,requirements,S,M,A,T,V,rigs):
    req=SP.obligations(P,source,reading,intent);need(PC.same(requirements,req),'foreign source performance obligation bytes')
    cl,scale,*_=AP.validate_motion(P,S,M,rigs)
    expected=ACT.compile_state(M,A,V);need(PC.same(expected,T),'actual actor-state track differs from independent current source/native replay')
    actor_rows=ACT.check(M,A,T,V);need(any(q['rule']=='ACT-00' and q['verdict']=='PASS' for q in actor_rows),'actual full actor-state track coverage absent')
    cast=keyed(T['tracks'],'actual actor track');events=keyed(A['events'],'world event')
    need(set(cast)==set(P['presence']),'actual actor reaction scope missing cast')
    for v in cast.values():cl.require_ticks(v['samples'])
    envelope=AP.derive(P,req,S,M,rigs);geometry={(q['action'],q['observer'],q['target']):q for q in envelope['rows'] if q.get('observer') is not None}
    scope=obligations(P,reading,req);Vplan=X.View(P);out=[]
    # Every exact source head action represented by a response or directed
    # actor obligation needs independently measured source-timed rotations.
    # Do not confuse a serialized nod label / front hemisphere with action.
    source_by={q['action']:q for q in req['events']}
    required={q['response']['action'] for q in scope if q['response'] and q['response']['verb'] in ('look','notice','nod') and q['response']['role']=='told'}
    for k,g in geometry.items():
        r=source_by.get(g['action'])
        if r is not None and r['verb'] in ('look','notice','nod') and r['target'] in P['presence']:required.add(r['action'])
    head=HEAD.measure(P,S,M,rigs,required)

    for row in scope:
        holds=[];g=geometry.get((row['action'],row['actor'],row['origin']))
        need(g is not None and g['i']==[x*scale for x in row['event_f']],'exact source recipient reaction geometry scope omitted')
        row=dict(row,relative_geometry=g,native_event_i=g['i'],native_response_window=[x*scale for x in row['allowed_response_f']],native_body=None,actor_response=None,no_answer_source=None)
        if row['response'] is None:
            evidence=inability(P,Vplan,row,M,cast,scale)
            if evidence is None:holds.append('no source-grounded continuous inability and native no-response evidence; do not infer silence')
            else:row['no_answer_source']=dict(status='EXACT_SOURCE_INABILITY_DISPOSITION_ONLY',evidence=evidence)
        else:
            row['native_body']=native_body(P,S,M,row,scale)
            if row['native_body']['status']=='HOLD':holds.append(row['native_body']['reason'])
            row['actor_response']=actor_response(P,row,events,actor_rows,cast,scale)
            if row['actor_response']['status']=='HOLD':holds.append(row['actor_response']['reason'])
            evidence=head.get(row['response']['action'])
            if evidence is not None:
                row['native_head_motion']=evidence
                if evidence['status']=='HOLD':holds.append(evidence['reason'])
            holds.extend(causal_depiction_holds(row,g))
        row['holds']=list(dict.fromkeys(holds));row['perception_approved']=False
        row['planning_scope']='HELD' if holds else 'EXACT_SOURCE_CAUSAL_BODY_DEPICTION_ONLY' if row['response'] is not None else 'EXACT_SOURCE_INABILITY_DISPOSITION_ONLY'
        out.append(row)
    directed=prop_directed(P,S,M,req,scale);owed={(r['action'],r['actor'],r['origin']) for r in scope}
    source_by={q['action']:q for q in req['events']}
    for k,g in sorted(geometry.items(),key=lambda x:str(x[0])):
        if k in owed:continue
        r=source_by.get(g['action']);need(r is not None,'foreign extra directed source perception row')
        holds=[];body=None
        # This is a source actor's own directed action, not a required
        # answer from the recipient. Preserve the actual nonverbal native
        # action; source narrator/voice treatment remains its own gate.
        if r['actor_role']!='speaker':
            body=native_body(P,S,M,dict(response=dict(action=r['action'],actor=r['actor'],verb=r['verb'],f=r['frame_window'])),scale)
            if body['status']=='HOLD':holds.append(body['reason'])
        # A directed look has an independently measurable head-facing
        # prerequisite; never infer eye gaze or a recipient's awareness.
        if r['verb'] in ('look','notice','listen'):
            if any(q['state']['centre_ray']!='NO_INTERSECTION_IN_REGISTERED_GEOMETRY_ONLY' or q['state']['head_hemisphere']!='FRONT' for q in g['runs']):holds.append('source-directed actor-relative head/finite occlusion prerequisite unresolved')
        if r['verb'] in ('notice','listen'):holds.append('actual source visual/auditory perception not independently measured')
        evidence=head.get(r['action'])
        if evidence is not None and evidence['status']=='HOLD':holds.append(evidence['reason'])
        directed.append(dict(id='directed/'+g['action']+'/'+str(g['observer'])+'/'+str(g['target']),event=g['event'],action=g['action'],actor=r['actor'],source=r['source'],geometry=g,native_body=body,native_head_motion=evidence,holds=holds,perception_approved=False,visual_review_owed=True))
    for g in envelope['rows']:
        if g.get('observer') is not None:continue
        r=source_by.get(g['action'])
        if r is not None and (r['verb'] in ('listen','notice') or r['actor_role']=='speaker') and not r['source_addressees'] and not any(q['action']==r['action'] and q['geometry'].get('target_kind')=='prop' for q in directed):
            directed.append(dict(id='directed/'+g['action']+'/unbound-recipient',event=g['event'],action=g['action'],actor=r['actor'],source=r['source'],geometry=g,native_body=None,holds=['exact source perceptual stimulus/recipient unresolved; no invented target'],perception_approved=False,visual_review_owed=True))
    need(len({r['id'] for r in [*out,*directed]})==len(out)+len(directed),'duplicate exact reaction/directed work unit')
    return dict(format=RULES,plan_semantic_sha256=P['plan_sha256'],source_performance_sha256=sha(req),motion_sha256=sha(M),stage_sha256=sha(S),native_samples=cl.samples_n,
        actor_tracks_sha256=sha(T),actor_plan_sha256=sha(A),visibility_sha256=sha(V),reactions=out,directed=directed,holds=[dict(id=q['id'],reasons=q['holds']) for q in [*out,*directed] if q['holds']],
        no_reaction_owed=not out,actual_perception_approved=False,actual_visual_audio_approved=False,production_release=False)

def selected(m,c,rec,ids,guards):
    chosen=[i for i in ids if rec[i][1]['kind']!='code' and rec[i][1]['kind']!='skeleton'];R=SP.roles(rec,chosen,ROLES)
    rigs=[i for i in ids if rec[i][1]['kind']=='skeleton']
    need(set(R)==ROLES and len(ids)==len(set(ids)) and rigs and all(rec[i][1]['kind']=='code' for i in guards) and all(a.get('draft') is False for _,a in rec.values()),'exact non-draft source reaction selected inputs and code guards')
    wait(m.source_ok(),'current exact original source permission absent');PC.approved(c,m,[*ids,*guards])
    base=[R[k] for k in SP.BASE];want=SP.selected_requirements(m,c,rec,base,[])
    j=R[SP.KIND];need(set(PC.noncode(rec[j][1],rec))==set(base) and SP.data(rec,j)==want,'exact current source performance requirements changed')
    import gateset as GS
    a=rec[j][1];rows=GS.witness_rows(m,j,a['version'],a['fp'],'source-performance',SP.RULES)
    wait(rows and all(q['verdict']=='PASS' for q in rows) and any(q['rule']=='SPREQ-01' for q in rows),'current independent source performance scope witness missing')
    s,mo=R['stage'],R['motion'];need(R['plan-2'] in PC.selected(rec[s][1]) and {R['plan-2'],s}<=set(PC.selected(rec[mo][1])),'native reaction stage/motion selected source mismatched')
    ap,at,vis=(R[k] for k in ('actor-state-plan','actor-state-tracks','actor-visibility'))
    need({R['plan-2'],s,mo,ap,vis}<=set(PC.selected(rec[at][1])) and {R['plan-2'],s,mo}<=set(PC.selected(rec[ap][1])) and mo in PC.selected(rec[vis][1]),'current actor reaction world state/visibility lineage changed')
    need(set(rigs)=={i for i in PC.selected(rec[mo][1]) if rec[i][1]['kind']=='skeleton'}=={i for i in PC.selected(rec[vis][1]) if rec[i][1]['kind']=='skeleton'},'actor reaction exact current rig roles differ')
    raw={rec[i][1]['sha256']:rec[i][0].read_bytes() for i in rigs};need(len(raw)==len(rigs),'ambiguous exact reaction rig bytes')
    def d(k):return SP.data(rec,R[k])
    P=d('plan-2');local=want.get('local_source_scope')
    if local is None:source,reading=d('story-source'),d('story-reading')
    else:
        # selected_requirements above has just independently replayed the
        # exact signed runtime source, and the live SP witness is current.
        # Revalidate its immutable projection bytes, not the expensive
        # upstream gate a second time.
        rp=local['runtime'];need(rp==PC.pin(rec[rp['id']][1]),'foreign exact current reaction runtime source pin')
        source,reading,scope=SP.projection_identity(P,SP.data(rec,rp['id']),rp,PC.pin(rec[R['story-source']][1]),PC.pin(rec[R['story-reading']][1]),m.d['source']['event'])
        need(scope==local,'foreign exact current reaction source-local projection')
    z=derive_numeric(source,reading,d('audio-intent'),P,want['obligations'],d('stage'),d('motion'),d('actor-state-plan'),d('actor-state-tracks'),d('actor-visibility'),raw)
    return dict(z,**({'local_source_scope':local} if local is not None else {}),roles={k:PC.pin(rec[i][1]) for k,i in R.items()},rigs=sorted([PC.pin(rec[i][1]) for i in rigs],key=lambda q:q['id']),source_event=m.d['source']['event'])

def exact_stage(m,project,declared,ids,guards):
    hits=[q for q in project['stages'] if q.get('run')==['{py}',WORKER,MODE] and q.get('makes')==[declared]]
    need(len(hits)==1 and not hits[0].get('diagnostic'),'closed exact source reaction work declaration')
    # The trusted ordinary runner appends automatic pinned implementation
    # dependencies as code guards. They are verified through selected_tree
    # and PC.exact, not mistaken for a semantic guard the project omitted.
    A=m.d['artifacts'];want=hits[0]['inputs'];declared_guards=hits[0].get('guard_inputs',[])
    need(all(i in A for i in [*ids,*guards,*want,*declared_guards]),'unknown exact reaction declared artifact role')
    semantic=lambda L:{i for i in L if A[i]['kind']!='code'}
    need(semantic(want)==semantic(ids) and not semantic(guards) and not semantic(declared_guards) and {i for i in [*want,*declared_guards] if A[i]['kind']=='code'}<=set(ids)|set(guards),'closed exact semantic reaction parent/guard declaration')
    return hits[0]

def stage_metadata(m,root,project,ids,guards,output,declared,*,code_only=True):
    need(type(code_only) is bool,'exact code-only reaction scope')
    if code_only:need(output is None,'code-only no output');return dict(format=RULES,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact reaction work declaration');exact_stage(m,project,declared,ids,guards)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,ids,guards);d=selected(live,c,rec,ids,guards);raw=W.canon(d)+b'\n';f=p/declared['path']
    def fresh():
        latest=CW.snapshot_same(live,c,rec,ids,guards);need(latest.d['source']==live.d['source'] and selected(latest,c,rec,ids,guards)==d,'source reaction scope changed')
    fresh();W.atomic_output(p,{declared['path']:raw})
    try:fresh();need(f.read_bytes()==raw,'reaction work publication bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    from gates import rendered as RD
    from manifest import Manifest
    def row(rule,v,observed,units,need_units,kind='measured'):
        return RD.finding(rule,v,observed,'exact source/native causal and directed-reaction obligation work; no perception/art/audio authority',entity=c.id,unit='item',units=units,required=need_units,kind=kind,source='current source and actual native response/state/geometry replay',checker=(WORKER,RULES),artifact=RD.on_record(c.m,c.id,c.file))
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'distinct current non-draft source reaction work')
        ids,guards=PC.selected(a),PC.guarded(a);declared=declaration(c.id);st=exact_stage(c.m,c.project,declared,ids,guards)
        rel=Path(a['path']);want=Path(declared['path']);root=c.m.root.resolve();actual=c.m.file(c.id)
        scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and actual.resolve()==root/rel and c.file.resolve()==actual.resolve() and actual.is_file() and not actual.is_symlink(),'wrong exact registered reaction output path')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1],'changed reaction scope artifact');d=selected(m,c,{i:q for i,q in rec.items() if i!=c.id},ids,guards)
        need(c.file.read_bytes()==W.canon(d)+b'\n','exact reaction work record differs from source/native replay')
        fm=Manifest(m.path,project=m.project,trust=m.trust);now=PC.exact(fm,c,c.id)
        need(rec==now and fm.source_ok() and fm.d['source']==m.d['source'] and selected(fm,c,{i:q for i,q in now.items() if i!=c.id},ids,guards)==d,'source reaction scope changed during gate')
        units=[q['id'] for q in d['reactions']+d['directed']] or ['exact-source-no-owed-reaction']
        pending=[q['id'] for q in d['holds']]
        return [row('REACT-SCOPE-01','PASS','complete exact current source/native recipient, reaction and directed work roster',units,units),
            row('REACT-SCOPE-02','NEEDS REVIEW' if pending else 'PASS','unresolved source reaction/perception scope: '+str(d['holds'])[:240] if pending else 'exact current source work has no unresolved reaction prerequisite; actual sensory or visual approval is NOT inferred',[] if pending else units,pending or units,kind='declared' if pending else 'measured')]
    except PC.Hold as e:return [row('REACT-SCOPE-01','NEEDS REVIEW',str(e),[],[c.id],kind='declared')]
    except (Exception,SystemExit) as e:return [row('REACT-SCOPE-01','FAIL',str(e),[],[c.id])]
REGISTRY=[dict(id=i,family=KIND,department='world',purpose=p,applies_to=['studio'],inputs=sorted(ROLES|{'skeleton'}),unit='item',tolerance='exact independently read source reaction roster and source-native clock, ACT-03 behavior and AP actor-relative geometry plus independent exact source-timed head proxy',tolerance_source='source event/recipient/provenance, native body and independently replayed actor state',severity='blocking',checker=WORKER+':gate',controls=['source_reaction_scope:test_two_actual_native_directed_work_rosters','source_reaction_scope:test_measured_source_head_nod_and_look_not_serialized_claim','source_reaction_scope:test_explicit_no_reaction_and_unknown_source_response','source_reaction_scope:test_actual_registered_source_work_and_guard_only_refused','source_reaction_scope:test_exact_causal_body_planning_predicate_not_perception','source_reaction_scope:test_named_nonactor_targets_not_silently_omitted'],faults=['source_reaction_scope:test_missing_and_foreign_response_scope','source_reaction_scope:test_measured_source_head_nod_and_look_not_serialized_claim','source_reaction_scope:test_explicit_no_reaction_and_unknown_source_response','source_reaction_scope:test_actual_registered_source_work_and_guard_only_refused','source_reaction_scope:test_exact_causal_body_planning_predicate_not_perception','source_reaction_scope:test_named_nonactor_targets_not_silently_omitted']) for i,p in [('REACT-SCOPE-01','exact source and native reaction work obligation inventory'),('REACT-SCOPE-02','unresolved causal/perceptual/native response evidence remains held')]]
