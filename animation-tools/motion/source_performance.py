"""Independent pre-motion source dialogue and nonverbal performance obligations.

A source speech mode is a choice, never evidence that words, addressee, source
body or reaction can be removed. Source-approved symbolic requirements can be
used for authoring; a separate exact current narrator body witness may allow
ONLY no-diegetic-lip treatment for the source event. Actual native motion,
visible mouth/eye art, perception, audio and release remain independent.
No audio decoding, generated voice, renderer or provider calls.
"""
import copy
from fractions import Fraction
from plan import schema as X,planner as PP,story,reaction_source as RS,source_population as POP
from motion import narrator_disposition as ND,worker as W,stage as ST
from finish import production_cels as PC,production_cel_worker as CW
from studio import role_output as RO,source_normalization as SN
from world import state_gate as WG
from grey3d.motion3_clock import MotionClock
WORKER='motion/source_performance.py';KIND='source-performance-requirements';RULES=KIND+'-2';TREAT='source-performance-treatment';T_RULES=TREAT+'-2'
MODES=(KIND,TREAT)
SPEECH={'speak','shout'}
NONVERBAL={'listen','look','notice','nod','shake_head','bow','point','smile','laugh','cry','close_eyes','breathe','hug','refuse'}
SOURCE_FIELDS=('unit','actor','verb','target','recipient','words','expression','target_part','mutual','manner','affects')
need=PC.need
def sha(x):return W.sha(W.canon(x))
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid source performance output role')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def intent_mode(intent,has_speech):
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('spoken','wordless') and intent.get('effects') is True and isinstance(intent.get('reason'),str) and intent['reason'].strip(),'exact explicit source audio intent required')
    mode=intent.get('source_speech');need(mode in (None,'narrator_only','diegetic_dialogue','silent_source'),'unknown source speech mode')
    if mode=='narrator_only':need(intent['narration']=='spoken','narrator recount requires explicit spoken narrator intent')
    if mode=='silent_source':need(intent['narration']=='wordless','silent source conflicts with narrator intent')
    return mode or ('UNSPECIFIED_SPEECH_TREATMENT' if has_speech else 'NO_SOURCE_SPEECH')
def window(f,N):
    need(type(f) is list and len(f)==2 and all(type(x) is int for x in f) and 0<=f[0]<f[1]<=N,'source performance requires exact half-open authored frame scope');return list(f)
def intersect(a,b):
    return [max(a[0],b[0]),min(a[1],b[1])] if max(a[0],b[0])<min(a[1],b[1]) else None
def state_rows(P,V,participants,f):
    lo,hi=f;cut={lo,hi}
    for t in V.T.values():
        for k in [*t['f'],t['effect']]:
            if lo<k<hi:cut.add(k)
    for sh in P['shots']:
        cut.update(k for k in sh['f'] if lo<k<hi)
    for actor in participants:
        cut.update(k for rr in P['presence'][actor] for k in rr['f'] if lo<k<hi)
    rows=[]
    for a,b in zip(sorted(cut),sorted(cut)[1:]):
        scene=V.state_at(a)['people'];shot=[s for s in P['shots'] if s['f'][0]<=a<b<=s['f'][1]];need(len(shot)==1,'source performance interval missing exact shot')
        states={}
        for k in participants:
            p=scene[k];life=[r for r in P['presence'][k] if r['f'][0]<=a<b<=r['f'][1]];need(len(life)==1 and (life[0]['state']=='present')==p['present'],'source actor presence/condition split differs from plan')
            states[k]=dict(present=p['present'],conscious=p['conscious'],condition=p.get('condition'),attention=p.get('attention'),expression=p.get('expression'),in_shot_intent=k in {shot[0]['focus'],*shot[0]['extra']},pixel_visibility='UNMEASURED')
        rows.append(dict(f=[a,b],shot=shot[0]['id'],people=states))
    return rows
def obligations(P,source,reading,intent):
    need(P.get('format')=='plan-2' and P['plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}) and P['source']==source,'foreign/resealed source plan')
    need(not story.check_reading(reading,source),'exact current independent source reading invalid')
    faults=PP.validate_source_effects(P,reading);need(not faults,'independent source action/identity/provenance replay differs: '+str(faults[:3]))
    need(not [x for x in X.check(P) if x['verdict']=='FAIL'],'source plan has failed semantic/timing/coverage evidence')
    V=X.View(P);units={u['id']:u for u in source['units']};actors=set(V.people);events={e['id']:e for e in reading['events']}
    need(len(events)==len(reading['events']),'duplicate original source performance event')
    speech=[e for e in reading['events'] if e.get('words') or e['verb'] in SPEECH];mode=intent_mode(intent,bool(speech))
    A={a['id']:a for a in P['actions']};need(len(A)==len(P['actions']),'duplicate source action ID')
    told={}
    for e in reading['events']:
        found=[a for a in P['actions'] if a['role']=='told' and a['event']==e['id']]
        need(len(found)==1,'source event silently omitted or duplicated')
        a=found[0];need(all(a[k]==e[k] for k in SOURCE_FIELDS) and a['prov']==e['prov'],'source speaker/recipient/words/expression/part changed')
        z=a['prov'];l,h=z['span'];need(z['kind']=='source' and z['unit']==e['unit'] in units and type(l)==type(h)==int and 0<=l<h<=len(units[z['unit']]['text']) and units[z['unit']]['text'][l:h]==z['quote'],'exact source event quote/span changed')
        told[e['id']]=a
    causes=RS.cause_rows(P['source'],P['reader'].get('relations',[]),P['actions'])
    population,_=POP.roster(P['source'],P['characters'],X.stem,known_people=story.PEOPLE)
    group_actions,_=POP.group_actions(P['source'],population,P['actions'],X.VERB_FORMS)
    rows=[];covered=set();holds=[]
    for e in reading['events']:
        a=told[e['id']];spoken=e['verb'] in SPEECH
        need(not e.get('words') or spoken,'source speech words attached to a foreign non-speech action')
        if not spoken and e['verb'] not in NONVERBAL and not e.get('expression'):continue
        need(a['actor'] in actors,'human source performance must retain exact actor')
        f=window(V.T[a['id']]['f'],V.N);addressees=list(dict.fromkeys(k for k in (e['recipient'],e['target']) if k in actors and k!=e['actor']))
        participants=list(dict.fromkeys([e['actor'],*addressees]));states=state_rows(P,V,participants,f);body=[]
        for st in states:
            who=st['people'][a['actor']]
            if who['present'] is not True or who['conscious'] is not True:body.append('source performer presence/conscious state not established throughout interval')
        expected=[]
        for a0,who,role,verbs,can in PP.owes(V):
            if a0['id']!=a['id']:continue
            q=[r for r in P['reactions'] if r['to']==a['id'] and r['actor']==who and r['role']==role];need(len(q)==1,'source performance reaction disappeared/duplicated')
            q=q[0];response=A.get(q['by']);covered.add(q['id']);rf=None
            if response is not None:
                need(response['actor']==who and response['verb'] in verbs and response['id']!=a['id'],'unrelated actor/verb substituted as source response')
                rf=window(V.T[response['id']]['f'],V.N)
                need(f[0]+X.REACTION<=rf[0]<=f[1]+X.ANSWER,'source reaction removed from allowed causal timing')
                if response['role']=='told':need(response['event'] in told and told[response['event']]==response and q['prov']==response['prov'],'source response provenance changed')
                else:need(response.get('because_of')==a['id'] or a['id'] in response['prov'].get('from',[]) or any(r.get('type')=='answers' and r.get('to')==a['id'] for r in response['relations']),'inferred source response lost exact causal linkage')
            else:need(isinstance(q.get('none_because'),str) and q['none_because'].strip(),'unresolved response needs explicit source hold, not silence')
            expected.append(dict(id=q['id'],actor=who,role=role,source_event=e['id'],allowed_verbs=list(verbs),symbolic_eligible=can,response=response['id'] if response else None,response_f=rf,response_verb=response['verb'] if response else None,response_source=copy.deepcopy(response['prov']) if response else None,response_authority=('EXACT_SOURCE' if response['role']=='told' else 'INFERRED_REVIEW_REQUIRED') if response else 'UNRESOLVED',none_because=q.get('none_because'),causal_authority=RS.disposition(a,response,causes),physical_perception='UNMEASURED'))
        if spoken:
            if mode=='narrator_only':speech_policy='NARRATOR_RECOUNT_PENDING_INDEPENDENT_WORD_AND_BODY_OR_CUTAWAY_REVIEW'
            elif mode=='diegetic_dialogue':speech_policy='DIEGETIC_SOURCE_ACTOR_VOICE_BODY_AND_VISIBLE_MOUTH_REQUIRED'
            elif mode=='silent_source':speech_policy='SILENT_SOURCE_MEANING_CARRY_REVIEW_REQUIRED_NO_AUTOMATIC_OMISSION'
            else:speech_policy='EXPLICIT_SOURCE_SPEECH_TREATMENT_REQUIRED'
            if e['words'] is None:speech_policy='SOURCE_SPEECH_MEANING_UNSPECIFIED_REVIEW_REQUIRED'
            if not addressees:body.append('source addressee unspecified; do not infer listener from camera or nearest actor')
            body.append('preserve exact source speaker/recipient and independent response; shot framing is not physical perception')
        elif e['verb']=='listen':speech_policy='NONVERBAL_LISTENING_REQUIRES_ACTUAL_TIMED_PERCEPTION_AND_BODY_NO_FAKE_GAZE'
        else:speech_policy='NONVERBAL_SOURCE_BODY_EXPRESSION_REQUIRED_NO_DIEGETIC_LIP_INFERRED'
        if any(r['causal_authority']!='SOURCE_EXPLICIT_CAUSE' for r in expected):body.append('source causal attachment unresolved or inferred; a told action in a response window is not a told reaction; independent causal treatment and native perception/response required')
        rows.append(dict(event=e['id'],action=a['id'],unit=e['unit'],actor=e['actor'],verb=e['verb'],actor_role='speaker' if spoken else 'listener' if e['verb']=='listen' else 'nonverbal_performer',target=e['target'],recipient=e['recipient'],source_addressees=addressees,words=e.get('words'),expression=e.get('expression'),manner=copy.deepcopy(e['manner']),source=copy.deepcopy(e['prov']),frame_window=f,effect=V.T[a['id']]['effect'],states=states,reactions=expected,source_treatment=speech_policy,body_requirements=sorted(set(body)),no_diegetic_lip_authorized=False,actual_motion_approved=False,actual_perception_approved=False))
    relevant={r['action'] for r in rows};need({r['id'] for r in P['reactions'] if r['to'] in relevant}==covered,'foreign extra performance response row')
    need({e['id'] for e in speech}=={r['event'] for r in rows if r['actor_role']=='speaker'},'speech source event omitted from exact requirements')
    if mode=='UNSPECIFIED_SPEECH_TREATMENT':holds.append('source contains speech but explicit narrator/diegetic/visual-carry choice absent')
    if speech and mode=='silent_source':holds.append('wordless intent does not remove original source spoken meaning')
    if speech and mode=='diegetic_dialogue' and intent['narration']=='wordless':holds.append('current wordless/narration scope cannot independently establish actual separate diegetic actor voice; separate approved role required')
    return dict(format=RULES,source_sha256=sha(source),reading_sha256=sha(reading),plan_semantic_sha256=P['plan_sha256'],intent_sha256=sha(intent),frame_clock=P['fps'],frames=V.N,mode=mode,events=rows,explicit_causal_reactions=[q for q in causes if q['origin'] in actors and q['actor'] in actors and q['origin']!=q['actor']],source_population=[q for q in population if q['kind']!='SINGLE_ACTOR_MENTION'],source_population_group_actions=group_actions,source_holds=copy.deepcopy(P['unresolved']),treatment_holds=holds,source_obligations_only=True,physical_motion_approved=False,art_approved=False,audio_approved=False,production_release=False)

def apply_treatment(req,P,nd=None):
    """Pure source treatment compiler. Candidate metadata alone cannot clear
    source no-lip authority; the registered caller independently verifies
    exact current narration/body witness and signs before using its result.
    """
    out=[]
    replay=ND.validate(P,ND.canon(nd)) if nd is not None else {}
    need(nd is None or req['mode']=='narrator_only','foreign narrator body proof used for diegetic/silent intent')
    speaker={r['action'] for r in req['events'] if r['actor_role']=='speaker'}
    need(nd is None or set(replay)==speaker,'incomplete/foreign source narration body roster')
    for r in req['events']:
        v=copy.deepcopy(r)
        if r['action'] in replay:
            x=replay[r['action']];e=x['source_speech'];b=x['body_treatment']
            need(all(e[k]==r[k] for k in ('event','actor','action','words','source','frame_window')),'independent source speech treatment changed exact speaker/window/words')
            for a in b['body_actions']:
                action=next(z for z in P['actions'] if z['id']==a);need(action['actor']==r['actor'] or action['actor'] in r['source_addressees'],'narrator body treatment used non-source addressee')
            v.update(source_treatment='NARRATOR_CANDIDATE_NO_DIEGETIC_LIP_KEEP_SOURCE_BODY_AND_REACTION',narrator_body_mode=b['mode'],body_actions=b['body_actions'],narration_review_source='EXACT_CANDIDATE_METADATA_ONLY')
        out.append(v)
    return out

def native_proof(req,P,stage,motion,rows,nd=None):
    need(stage.get('format')=='stage-1' and stage.get('source',{}).get('plan_sha256')==P['plan_sha256'] and motion.get('format')=='motion-3' and motion.get('parents',{}).get('stage')==sha(stage),'native performance source/clock lineage differs')
    clock=MotionClock.from_motion(motion);clock.require_ticks(motion['samples']);k=clock.hz/Fraction(*P['fps']);need(k.denominator==1 and P['timing']['frames']*k.numerator==clock.terminal_i,'source/native exact performance clock differs')
    scale=k.numerator;requests={r['id']:r for r in stage['requests']};need(len(requests)==len(stage['requests']),'duplicate native source performance request')
    need(set(motion['presence'])==set(P['presence']),'native cast presence roster differs')
    if nd is not None:need(ND.native_stage_scope(stage) and stage['source']['narrator_disposition_sha256']==ND.sha(ND.canon(nd)),'native stage does not retain exact narrator body disposition')
    elif any(v['verb']=='narrator_recount' for v in requests.values()):raise ValueError('native narrator recount without exact source disposition')
    out=[]
    for r in rows:
        a=r['action'];it=[v*scale for v in r['frame_window']];q=requests.get(a);holds=[]
        wanted='narrator_recount' if r.get('narrator_body_mode') else ST.VERB.get(r['verb'])
        if r['actor_role']=='speaker' and wanted is None:holds.append('actual diegetic/wordless/unspecified source speech request not implemented; no silent actor/lip/body substitution')
        elif r['verb']=='listen':holds.append('actual source listening/perception request remains unsupported; no synthetic gaze')
        elif q is None:holds.append('exact source nonverbal/body request missing')
        else:
            need(q['actor']==r['actor'] and q['i']==it and q['verb']==wanted,'native source performance actor/time/action changed')
            target=q.get('target') or {};recipient=q.get('recipient')
            need(recipient==r['recipient'] and (r['target'] is None or r['target'] in target.values()),'native source performance recipient/target changed')
            actual=[v for v in motion.get('state',{}).get(r['actor'],[]) if v.get('request')==a];need(len(actual)==1 and actual[0]['i']==it and actual[0]['action']==wanted,'native actual body/performance state witness absent or changed')
        if q is not None and (r['actor_role']=='speaker' and wanted is None or r['verb']=='listen'):raise ValueError('unsupported source speech/listen request was silently substituted')
        for response in r['reactions']:
            if response['response'] is None:holds.append('source recipient/witness response unresolved');continue
            z=requests.get(response['response']);rf=[v*scale for v in response['response_f']]
            if not z:holds.append('source response native request missing');continue
            need(z['actor']==response['actor'] and z['i']==rf and z['verb']==ST.VERB.get(response['response_verb']),'native source response identity/time/verb changed')
            states=[x for x in motion.get('state',{}).get(z['actor'],[]) if x.get('request')==z['id']];need(len(states)==1 and states[0]['i']==rf and states[0]['action']==z['verb'],'source response actual native state absent')
        for st in r['states']:
            lo,hi=[v*scale for v in st['f']]
            for actor,expected in st['people'].items():
                for n in range(lo,hi):
                    life=[x for x in motion['presence'][actor] if x['i'][0]<=n<=x['i'][1]];need(len(life)==1,'native source presence ambiguous')
                    need((life[0]['state']=='present')==expected['present'] and (actor in motion['samples'][n]['actors'])==expected['present'],'actual native speaker/addressee lifecycle omitted, even off-camera')
        v=dict(r,native_i=it,native_holds=holds,native_state_recorded=q is not None,no_diegetic_lip_authorized=False,actual_motion_approved=False,actual_perception_approved=False)
        out.append(v)
    return out

def data(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact source performance '+i)
def roles(rec,ids,allowed):
    by={}
    for i in ids:
        a=rec[i][1];k=a['kind']
        if k=='code':continue
        need(k in allowed and k not in by,'foreign/duplicate exact source performance role '+k);by[k]=i
    return by
BASE={'plan-2',SN.SOURCE,SN.READING,'audio-intent'}
def projection_identity(P,d,rp,source_pin,reading_pin,source_event):
    """Compare the exact source-local runtime projection, not an independent
    raw local reader. Caller independently replays the original source gate
    and signed runtime/source-local plan before using these projected bytes."""
    from motion import scene_runtime as RT,chapter_scene_runtime as CT
    r=d['scope'];chapter=rp['kind']==CT.PLAN
    mod=CT if chapter else RT
    need(rp['kind']==mod.PLAN and rp['sha256']==W.sha(W.canon(d)+b'\n') and d['format']==mod.rules(mod.PLAN) and d['authority']==('CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY' if chapter else 'CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY') and d['production_release'] is d['physical_state_verified'] is False,'foreign exact approved source-local runtime plan')
    need(r['source_event']==source_event and r['reading']==reading_pin and r['normalized' if chapter else 'source']==source_pin and r['plan']==P and P['source']==r['projection_source'] and P['reader']['recorded_as']=='fixture' and P['reader']['review'] is None and r['projected_reader']['recorded_as']=='fixture' and r['projected_reader']['review'] is None and P['reader']['source_sha256']==r['projected_reader']['source_sha256'],'foreign exact global source or local derived read/plan')
    sr,rr=r['projection_source'],r['projected_reader']
    need({u['id'] for u in sr['units']}==set(r['source_units']) and {e['id'] for e in rr['events']}==set(r['source_events']) and len(rr['events'])==len(set(r['source_events'])) and not story.check_reading(rr,sr),'local source event/actor projection missing or foreign')
    lo,hi=r['global_frames'];need(type(lo) is type(hi) is int and 0<=lo<hi and hi-lo==P['timing']['frames'],'foreign local source frame scope')
    scope=dict(origin='canonical-chapter-panels' if chapter else 'original-typed-story-local-projection',runtime=rp,source=source_pin,reading=reading_pin,source_event=source_event,scene=r['scene'],global_frames=r['global_frames'],local_frames=[0,hi-lo],source_units=r['source_units'],source_events=r['source_events'],projected_reader_sha256=sha(rr),projected_source_sha256=sha(sr),reader_authority='EXACT_INDEPENDENTLY_APPROVED_SOURCE_RUNTIME_PROJECTION_NOT_NEW_BLIND_READ',production_release=False)
    if chapter:
        need(r['origin']=='canonical-chapter-panels' and r['source_panels'] and r['chapter_record']['kind']=='chapter-source-record','missing exact canonical chapter source panel scope')
        scope.update(raw_source=r['source'],chapter_record=r['chapter_record'],source_panels=r['source_panels'],source_panel_roles=r['source_panel_roles'],source_action_map=r['source_action_map'])
    return sr,rr,scope

def source_inputs(m,c,rec,R):
    from motion import scene_runtime as RT,chapter_scene_runtime as CT
    from studio import scene_ordinary_plan as OP,chapter_scene_ordinary as COP,media_authority as MA
    pi,si,ri=(R[k] for k in ('plan-2',SN.SOURCE,SN.READING));pids=PC.noncode(rec[pi][1],rec);local=[i for i in pids if rec[i][1]['kind'] in (RT.PLAN,CT.PLAN)]
    P=data(rec,pi)
    if not local:
        need({si,ri}<=set(PC.selected(rec[pi][1])) and si in PC.selected(rec[ri][1]),'source/reading is foreign or guard-only on selected current plan')
        return P,data(rec,si),data(rec,ri),None
    need(len(local)==len(pids)==1 and si in PC.selected(rec[ri][1]),'ordinary local performance requires exact selected approved runtime and original independent source reader')
    i=local[0];chapter=rec[i][1]['kind']==CT.PLAN;mod=CT if chapter else RT;worker=COP.WORKER if chapter else OP.WORKER;mode=COP.PLAN if chapter else OP.MODE
    hs=[st for st in c.project['stages'] if st.get('run')==['{py}',worker,mode] and len(st.get('makes',[]))==1 and st['makes'][0]['id']==pi and not st.get('diagnostic')]
    need(len(hs)==1 and set(hs[0]['inputs'])=={i} and not hs[0].get('guard_inputs') and {si,ri}<=set(m._upstream(i)),'foreign or guard-only actual ordinary local source/plan producer')
    # The exact registered runtime gate is independently replayed inside its
    # separately signed stage read scope before private chapter source reads.
    mod.prior_gate(c,m,rec,i,mod,mod.PLAN)
    d=data(rec,i);sp,rp=PC.pin(rec[si][1]),PC.pin(rec[ri][1]);sr,rr,scope=projection_identity(P,d,PC.pin(rec[i][1]),sp,rp,m.d['source']['event'])
    if chapter:COP.prior(c,m,rec,pi,COP.PLAN)
    else:need(OP.scope(d,PC.pin(rec[i][1]),data(rec,si),data(rec,ri),m.d['source']['event'])==P,'foreign independently rederived original local ordinary source plan')
    return P,sr,rr,scope


def selected_requirements(m,c,rec,ids,guards):
    R=roles(rec,ids,BASE);need(set(R)==BASE and not [i for i in guards if rec[i][1]['kind']!='code'],'exact selected source, reading, plan, audio intent only')
    need(all(rec[i][1]['draft'] is False for i in R.values()),'draft cannot establish approved source performance obligations')
    PC.wait(m.source_ok(),'current signed original source permission required')
    PC.approved(c,m,[*ids,*guards])
    P,source,reading,local=source_inputs(m,c,rec,R);intent=data(rec,R['audio-intent'])
    d=obligations(P,source,reading,intent)
    return dict(**({'local_source_scope':local} if local is not None else {}),format=RULES,inputs={k:PC.pin(rec[i][1]) for k,i in R.items()},obligations=d,authority='EXACT_SOURCE_PERFORMANCE_REQUIREMENTS_ONLY',production_release=False)
def current_narrator(m,rec,nd_id,R):
    """Reuse exact current independent source/body machine witness. No PCM
    decoding or provider; both independent signed facts are rechecked from
    the current manifest, no generic PASS or caller-supplied boolean.
    """
    import gateset as GS
    from narration import source_review as SR
    a=rec[nd_id][1];need(a['kind']==ND.KIND and a['draft'] is True,'exact private reviewed narrator disposition required')
    rows=GS.witness_rows(m,nd_id,a['version'],a['fp'],'narrator-disposition',ND.RULES)
    PC.wait(rows and any(r['rule']=='NBD-02' and r['verdict']=='PASS' for r in rows) and any(r['rule']=='NBD-03' and r['verdict']=='NEEDS REVIEW' and r.get('missing_units') for r in rows) and not any(r['verdict']=='FAIL' for r in rows),'current independent narrator body/source machine witness missing')
    d=data(rec,nd_id);inp=d['inputs'];need(inp['plan']['id']==R['plan-2'] and inp['intent']['id']==R['audio-intent'],'narrator disposition is bound to foreign selected source plan/intent')
    need({p['id'] for p in inp.values()}=={i for i in PC.selected(a) if rec[i][1]['kind']!='code'},'narrator body or source roles missing or guard-only')
    for role,p in inp.items():
        x=rec[p['id']][1];need((p['version'],p['fingerprint'],p['sha256'])==(x['version'],x['fp'],x['sha256']),'stale exact narrator disposition '+role)
    body=inp['body_review']['id'];nset=inp['narration']['id'];ti=inp['reviewed_timing']['id'];bodyrow=m.verdict(body,ND.GATE,ND.RULES);voice=m.verdict(nset,SR.GATE,SR.RULES)
    for i,gate,version,v in ((body,ND.GATE,ND.RULES,bodyrow),(nset,SR.GATE,SR.RULES,voice)):
        PC.wait(v and v['verdict']=='PASS' and len(v['evidence'])==1 and m._signed(v,'reviewer',action='verdict',i=i,gate=gate,rule_version=version,finding='',decision='PASS',evidence=v['evidence'])=='','current independent signed source reviewer absent or stale')
    need(ND.sha(ND.canon(bodyrow))==d['body_review_sha256'] and sha(voice['evidence'][0])==d['source_speech']['review_sha256'],'source narrator body/word review changed after technical witness')
    need(bodyrow['evidence'][0]['rule']=='NBD-01' and bodyrow['evidence'][0]['verdict']=='PASS' and voice['evidence'][0]['rule']=='NRW-01' and voice['evidence'][0]['verdict']=='PASS','foreign source body/narrator reviewer evidence')
    w=voice['evidence'][0]['witness'];scope=w['scope']['inputs'];need(scope['source']['id']==R[SN.SOURCE] and scope['reader']['id']==R[SN.READING] and not w['review'].get('diegetic'),'narrator source proof belongs to different source/reader or actor dialogue')
    t=rec[ti][1]
    # Gate route versions may be independently named; check actual current
    # policy route, never infer machine approval from a file or signature.
    from policy import POLICY
    values=POLICY['gates'].get(t['kind'],{});matches=[g for g,v in values.items() if v==SR.RULES]
    need(len(matches)==1,'missing exact current reviewed narration timing route')
    tw=GS.witness_rows(m,ti,t['version'],t['fp'],matches[0],SR.RULES)
    PC.wait(tw and any(v['rule']=='NRW-02' and v['verdict']=='PASS' for v in tw) and all(v['verdict']=='PASS' for v in tw),'current independent exact reviewed timing machine witness missing')
    dt=data(rec,ti);need(dt['source_review_sha256']==d['source_speech']['review_sha256'] and dt['plan']==data(rec,R['plan-2']),'reviewed timing belongs to another source review/plan')
    return d
def selected_treatment(m,c,rec,ids,guards):
    R=roles(rec,ids,BASE|{KIND,ND.KIND,'stage','motion'})
    need(BASE|{KIND}<=set(R) and ('stage' in R)==('motion' in R) and not [i for i in guards if rec[i][1]['kind']!='code'],'source treatment needs exact base + source requirements, optional exact narrator and paired native stage/motion roles')
    base=[R[k] for k in BASE];want=selected_requirements(m,c,rec,base,[])
    req=R[KIND];a=rec[req][1];need(a['kind']==KIND and a['draft'] is False and set(PC.noncode(a,rec))==set(base) and data(rec,req)==want,'source performance requirements changed or detached')
    import gateset as GS
    witness=GS.witness_rows(m,req,a['version'],a['fp'],'source-performance',RULES)
    PC.wait(witness and any(x['rule']=='SPREQ-01' and x['verdict']=='PASS' for x in witness) and all(x['verdict']=='PASS' for x in witness),'current source performance requirements gate witness missing')
    P=data(rec,R['plan-2']);d=want['obligations'];PC.wait(not (want.get('local_source_scope') and ND.KIND in R),'local source narrator/body disposition needs exact independently reviewed local timing and performance authority; do not substitute whole-source narrator');nd=current_narrator(m,rec,R[ND.KIND],R) if ND.KIND in R else None
    rows=apply_treatment(d,P,nd)
    if 'stage' in R:
        s,mo=R['stage'],R['motion'];need(R['plan-2'] in PC.selected(rec[s][1]) and s in PC.selected(rec[mo][1]),'native performance stage/motion lacks selected actual source lineage')
        if nd is not None:need(R[ND.KIND] in PC.selected(rec[s][1]),'native source narrator disposition guard-only or absent')
        rows=native_proof(d,P,data(rec,s),data(rec,mo),rows,nd)
    for row in rows:
        # Authorized source treatment only. No automatic physical/lip art,
        # audio mix, source meaning omission or native rendering permission.
        if nd is not None and row.get('narrator_body_mode'):
            row.update(source_treatment='REVIEWED_NARRATOR_RECOUNT_NO_DIEGETIC_LIP_KEEP_SOURCE_BODY_AND_REACTION',narration_review_source='CURRENT_EXACT_INDEPENDENT_WORD_AND_BODY_WITNESSES',no_diegetic_lip_authorized=True)
    return dict(**({'local_source_scope':want['local_source_scope']} if 'local_source_scope' in want else {}),format=T_RULES,inputs={k:PC.pin(rec[i][1]) for k,i in R.items()},source_requirements=PC.pin(a),events=rows,native_scope_replayed='stage' in R,source_only_no_lip_policy=bool(nd),physical_motion_approved=False,art_approved=False,audio_approved=False,production_release=False)
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'exact source performance mode')
    if code_only:need(output is None,'code-only metadata declaration has no output');return dict(authority='CODE_ONLY_NO_OUTPUT',production_release=False)
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact source performance metadata declaration')
    hits=[s for s in project['stages'] if s.get('run')==['{py}',WORKER,mode] and s.get('makes')==[declared]]
    need(len(hits)==1 and bool(hits[0].get('diagnostic'))==(mode==TREAT) and set(hits[0]['inputs'])==set(selected),'exact source performance stage scope')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);fn=selected_requirements if mode==KIND else selected_treatment
    d=fn(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        fm,fc,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec and fm.source_ok() and fn(fm,fc,now,selected,guards)==d,'source performance current source/signature/role scope changed')
    fresh();W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:fresh();need(f.read_bytes()==raw,'source performance staged bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    from manifest import Manifest
    from gates import rendered as RD
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='SPREQ-01' if mode==KIND else 'SPT-01';version=RULES if mode==KIND else T_RULES
    def row(r,v,why,units,need_units,kind='measured'):
        return RD.finding(r,v,why,'exact independent source speaker/addressee/nonverbal and reaction scope; no physical/audio/art approval',entity=c.id,unit='item',units=units,required=need_units,kind=kind,source='current independently checked source and plan; narrator-only source policy requires exact current independent word/body review',checker=(WORKER,version),artifact=RD.on_record(c.m,c.id,c.file))
    try:
        need(mode in MODES and a['draft']==(mode==TREAT),'wrong exact source performance metadata kind/draft')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1],'stale source performance')
        fn=selected_requirements if mode==KIND else selected_treatment
        d=fn(m,c,{i:v for i,v in rec.items() if i!=c.id},PC.selected(a),PC.guarded(a));need(c.file.read_bytes()==W.canon(d)+b'\n','independent exact source performance replay differs')
        fm=Manifest(m.path,project=m.project,trust=m.trust);now=PC.exact(fm,c,c.id);need(now==rec and fm.source_ok() and fn(fm,c,{i:v for i,v in now.items() if i!=c.id},PC.selected(a),PC.guarded(a))==d,'current source performance changed before verdict')
        units=[v['event'] for v in (d['obligations']['events'] if mode==KIND else d['events'])] or [c.id]
        out=[row(rule,'PASS','exact source performer, addressee, words/gesture, frame and reaction obligations independently rederived',units,units)]
        if mode==TREAT:out.append(row('SPT-02','NEEDS REVIEW','actual native motion/physical perception, visible mouth/eye/body art and independently approved audio remain required; no source omission',[],['physical-native-performance','visible-perception-and-art','audio-treatment'],kind='declared'))
        return out
    except PC.Hold as exc:return [row(rule,'NEEDS REVIEW',str(exc),[],[c.id],kind='declared')]
    except (Exception,SystemExit) as exc:return [row(rule,'FAIL',str(exc),[],[c.id])]
REGISTRY=[dict(id=r,family='source-performance',purpose=p,applies_to=['studio'],inputs=[KIND,TREAT,'plan-2','story-source','story-reading','audio-intent','narrator-disposition','stage','motion'],unit='item',tolerance='exact current independently read source events, recipients, body/response native timing and source narrator reviewer scope',tolerance_source='actual independent normalized source/reader replay, current exact narration/body witnesses when present, physical/audio/visual proof separate',department='planning',severity='blocking',checker=WORKER+':gate',controls=['source_performance:test_two_unrelated_source_roles_and_modes','source_performance:test_actual_native_narrator_scope_and_faults','source_performance:test_current_signed_narrator_source_witness_not_owner_or_stale','source_performance:test_actual_signed_source_requirement_stage'],faults=['source_performance:test_source_recipient_and_reaction_reseal_refused','source_performance:test_actual_native_narrator_scope_and_faults','source_performance_local_origin:test_actual_chapter_projected_performer_and_source_scope']) for r,p in [('SPREQ-01','exact source speech, recipient and nonverbal reaction obligations'),('SPT-01','exact current source and optional independent narrator-only native treatment'),('SPT-02','nonwaivable actual physical/perception/audio/visual performance still owed')]]
