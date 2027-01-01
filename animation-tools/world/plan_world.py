"""Compile a sealed plan-2 + metric stage-1 into native world obligations.

No semantic reader or new simulator. An independently pinned world-directives-1
record supplies facts not in plan-2: actor condition/intent/attention/breathing,
prop speed/attachment geometry, complete air inventory/material/exposure,
gravity and sampled field. Unknowns are named, never defaulted. Each directive
span uses inclusive native ticks and cannot override the semantic replay.
Only independently verified material records can emit a production air spec;
explicit mock fixture input may emit a diagnostic spec, never approval.

Use compile_world(plan_bytes, stage_bytes, directives_bytes, pins, ...) with
independently trusted raw SHA-256 pins. An approval verifier must check actual
registered signed source/artifact identity externally; this code cannot grant
approval. Optional exact pinned motion-3 runs existing actor_state and
motion3_air (not new physics) and verifies their own findings. Without a
complete compiler output no valid native ledger is returned for that lane.
All results production_blocking=True. No provider, media or spending.
"""
import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from plan import schema as X
from world import actor_state as ACT,motion3_air as AIR
from motion import stage as ST
from grey3d.motion3_clock import MotionClock,exact_index,rational

FORMAT='world-directives-1'
PROP_POINT_EPS=1e-6  # motion position serialization is rounded to micrometres
class WorldPlanError(ValueError):pass

def need(ok,why):
    if not ok:raise WorldPlanError(why)
def raw_sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False).encode()
def digest(o):return raw_sha(canon(o))
def strict_json(b):
    def pairs(rows):
        o={}
        for k,v in rows:
            need(k not in o,'duplicate JSON field '+k);o[k]=v
        return o
    def bad(c):raise WorldPlanError('nonfinite JSON '+c)
    return json.loads(b.decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad)
def pin(b,sha,label):
    need(type(b) is bytes and type(sha) is str and raw_sha(b)==sha,label+' exact independently pinned bytes differ')
    return strict_json(b)
def roster(rows,label):
    need(type(rows) is list,label+' list required');O={}
    for r in rows:
        need(type(r) is dict and ACT.visible_text(r.get('id')) and r['id'] not in O,label+' duplicate/missing id');O[r['id']]=r
    return O
def text(x):return ACT.visible_text(x)
def intervals(rows,clock,label):
    out=[None]*clock.samples_n
    need(type(rows) is list,label+' span list required')
    for r in rows:
        a,b=ACT.span(clock,r.get('i'),label)
        need(all(x is None for x in out[a:b+1]),label+' overlapping spans')
        out[a:b+1]=[r]*(b-a+1)
    return out
def piecewise(vals):
    if not vals:return []
    out=[];start=0
    for i in range(1,len(vals)+1):
        if i==len(vals) or vals[i]!=vals[start]:
            if vals[start] is not None:out.append(dict(copy.deepcopy(vals[start]),i=[start,i-1]))
            start=i
    return out

# Exact action mapping to actor-state vocabulary; never map unknown to idle.
VERB={k:k for k in ACT.ACTIONS}
VERB.update(jump='grounded_jump',sit='sit_down',nod='gesture',wave='gesture',bow='gesture',point='gesture',wait='idle',breathe='rest',step='walk',rise='recover',notice='look',take='grip',give='release',drop='release',hold='grip')
EVENT={'gust':'wind','calm':'wind','thunder':'sound','rain':'environment','snow':'environment','darken':'environment',
       'speak':'dialogue','say':'dialogue','shout':'dialogue','fall':'fall','jump':'jump','land':'impact','turn':'turn',
       'enter':'enter','leave':'leave'}
BEHAVIOR={'jump':'move','walk':'move','run':'move','step':'move','recover':'move','reach':'move','fall':'fall','turn':'turn','look':'turn','notice':'turn','stop':'stop'}

def static_prop_point(stage,motion,clock,target,native_states):
    """Use the exact same base/support and height interpretation as the
    motion solver's thing gaze target. Dynamic targets require a new native
    target-track contract; they cannot be covertly represented by one point."""
    if any((x['things'][target].get('held_by') is not None or x['things'][target].get('motion')!='still') for x in native_states):
        return None
    from motion import solve
    try:
        W=solve.World(stage);T=W.things[target]
        if T.start is None or T.holder0 is not None:return None
        base=T.start.tolist()
        if motion is not None:
            objects=roster(motion['objects'],'motion object')
            o=objects.get(target)
            if o is None or o.get('static') is not True:return None
            rows=ACT.object_transforms(clock,o,target)
            # Validate actual native base against the independently declared
            # finite stage surface. Never take the producer's label as truth.
            if any(abs(a-b)>PROP_POINT_EPS for r in rows for a,b in zip(r['location_m'],base)):return None
        return (T.start+solve.UP*T.h/2).tolist()
    except (solve.Refused,ValueError,TypeError,KeyError,IndexError,AttributeError):
        return None

def prop_attention(att,target,point):
    if not ST.vec(point,3):return None
    if att.get('kind')=='prop':
        need(set(att)=={'kind','prop'} and att.get('prop')==target,'authored prop attention identity contradicts plan target')
    elif att.get('kind')=='point' and ST.vec(att.get('point_m'),3):
        need(all(abs(a-b)<=PROP_POINT_EPS for a,b in zip(att['point_m'],point)),'attention point differs from metric look target')
    else:return None
    return dict(kind='point',point_m=point)

def compile_world(plan_bytes,stage_bytes,directives_bytes,pins,*,motion_bytes=None,material_verifier=None,diagnostic=False):
    need(type(pins) is dict and set(pins)==({'plan','stage','directives','motion'} if motion_bytes is not None else {'plan','stage','directives'}),'exact independent pin universe required')
    P=pin(plan_bytes,pins['plan'],'plan');S=pin(stage_bytes,pins['stage'],'stage');D=pin(directives_bytes,pins['directives'],'directives')
    M=pin(motion_bytes,pins['motion'],'motion') if motion_bytes is not None else None
    need(P.get('format')=='plan-2' and P.get('plan_sha256')==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}),'plan semantic seal differs')
    need(S.get('format')==ST.FORMAT and S.get('source',{}).get('plan_sha256')==P['plan_sha256'],'stage is not from this plan')
    need(D.get('format')==FORMAT and D.get('plan_sha256')==pins['plan'] and D.get('stage_sha256')==pins['stage'],'stale world directives')
    need(set(D)=={'format','plan_sha256','stage_sha256','actors','props','air'},'unknown/missing world directive fields')
    ST.clock(S);clock=MotionClock(S['hz'],S['samples_n']);per=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'native ticks per plan frame')
    N=P['timing']['frames'];end=clock.terminal_i;need(N*per==end,'plan/stage clock mismatch')
    def f(x):return clock.sample_i(x*per)
    C=roster(P['characters'],'plan cast');PC=roster(S['people'],'stage cast');Qall=roster(P['props'],'plan props');PQ=roster(S['things'],'stage things');O=roster(S['objects'],'stage objects')
    from world import source_fixed_support as SFS
    support_roles=SFS.derive(P,S);Q={i:Qall[i] for i in support_roles['movable']}
    need(set(C)==set(PC) and set(Q)==set(PQ) and not set(Q)&set(O) and set(support_roles['fixed'])<=set(O),'independent cast/prop/world roster differs')
    need(set(P['presence'])==set(C),'plan presence roster differs')
    acts=roster(P['actions'],'plan action');tim=P['timing']['actions'];need(set(acts)==set(tim),'action timing universe differs')
    shots=roster(P['shots'],'plan shot');cuts=[f(r['f'][0]) for r in P['shots']]
    need([(x['id'],x['i']) for x in S['shots']]==[(x['id'],[f(v) for v in x['f']]) for x in P['shots']],'stage shot native clock differs')
    need(cuts and cuts[0]==0 and cuts==sorted(set(cuts)),'invalid cuts')
    rq=roster(S['requests'],'stage request')
    # The exact rederived supported source relation alone permits native
    # transport request aliases; no generic lift/place or locomotion guess.
    want_requests={aid for aid,a in acts.items() if a['actor'] in C and (a['verb'] in ST.VERB or aid in support_roles['transport'])}
    need(set(rq)==want_requests,'stage motion request inventory differs from supported plan actions')
    elevated={};jumps={}
    for k,r in rq.items():
        wanted=support_roles['transport'].get(k,ST.VERB.get(acts[k]['verb']))
        if r['verb']=='elevated_step':
            from motion import elevated_step as ES
            phases=ES.source(P,acts[k],r['params']['elevated_step']);need(r['phases']=={n:[f(v) for v in span] for n,span in phases.items()},'elevated step source timing differs');wanted='elevated_step';elevated[k]=r
        if r['verb']=='grounded_jump':
            from motion import grounded_jump as GJ
            phases=GJ.source(P,acts[k],r['params']['grounded_jump']);need(r['phases']=={n:[f(v) for v in span] for n,span in phases.items()},'stationary jump exact source timing differs');jumps[k]=r
        need(k in acts and r['actor']==acts[k]['actor'] and r['verb']==wanted and r['i']==[f(v) for v in tim[k]['f']],'stage request not exact plan action window')
        if r['verb']=='point':
            from motion import hand_point as HP
            phases=HP.source(P,acts[k],r['params'][HP.PARAM]);need(r['phases']=={n:[f(v) for v in span] for n,span in phases.items()},'indicative point exact source hand/fixture timing differs')
            if M is not None:
                w=M.get('solver',{}).get('hand_point_witness',{}).get(k,{})
                need(w.get('status')=='PROVISIONAL_ACTUAL_INDICATIVE_POINT' and w.get('production_eligible') is False and w.get('source_effect_i')==r['phases']['extend'][1],'actual independent pointing witness absent')
        if r['verb']=='bow':
            from motion import standing_bow as SB
            phases=SB.source(P,acts[k],r['params'][SB.PARAM]);need(r['phases']=={n:[f(v) for v in span] for n,span in phases.items()},'standing bow exact source timing differs')
            if M is not None:
                w=M.get('solver',{}).get('standing_bow_witness',{}).get(k,{})
                need(w.get('status')=='PROVISIONAL_ACTUAL_STANDING_BOW' and w.get('production_eligible') is False and w.get('source_effect_i')==r['phases']['bend'][1],'actual independent bow witness absent')
        if r['verb']=='wave':
            from motion import hand_wave as HW
            phases=HW.source(P,acts[k],r['params'][HW.PARAM]);need(r['phases']=={n:[f(v) for v in span] for n,span in phases.items()},'source wave exact phase/effect differs')
            if M is not None:
                w=M.get('solver',{}).get('hand_wave_witness',{}).get(k,{})
                need(w.get('status')=='PROVISIONAL_ACTUAL_ARTICULATED_WAVE' and w.get('production_eligible') is False and w.get('source_effect_i')==r['phases']['swing_out'][1],'actual independent wave gesture witness absent')
    if M is not None:
        need(MotionClock.from_motion(M)==clock and M.get('basis')=='rh-yup-m','motion clock/basis differs')
        # Motion solver's exact existing stage digest convention.
        h=hashlib.sha256(json.dumps(S,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        need(M.get('parents',{}).get('stage')==h,'motion stage lineage differs')
    for k,r in elevated.items():
        need(M is not None,'actual native elevated support contact unavailable');q=r['params']['elevated_step'];who=q['actor'];side=q['foot'];other='L' if side=='R' else 'R';land=r['phases']['swing'][1]
        exact=[c for c in M.get('contacts',[]) if c.get('mode')=='plant' and c.get('a',{}).get('actor')==who and c['a'].get('patch')==side+'sole' and c.get('b',{}).get('surface')==q['destination_surface'] and c['i']['hold'][0]==land]
        held=[c for c in M.get('contacts',[]) if c.get('mode')=='plant' and c.get('a',{}).get('actor')==who and c['a'].get('patch')==other+'sole' and c.get('b',{}).get('surface')==q.get('other_surface',q['source_surface']) and c['i']['hold'][0]<=r['i'][0] and c['i']['hold'][1]>=r['i'][1]]
        if q.get('format')=='elevated-step-4':
            from motion import elevated_step as ES
            ES.descent_contacts(S,r,M);need(len(exact)==1,'actual exact descent landing lifecycle differs')
        else:need(len(exact)==len(held)==1,'actual one-foot elevation contact and opposite support lifecycle differ')
        if q.get('format') in ('elevated-step-2','elevated-step-3','elevated-step-4'):
            lift=r['phases']['swing'][0];heel=q.get('heel_roll');end0=heel['start_i'] if heel else lift;old=[c for c in M.get('contacts',[]) if c.get('mode')=='plant' and c.get('a',{}).get('actor')==who and c['a'].get('patch')==side+'sole' and c.get('b',{}).get('surface')==q['source_surface'] and c['i']['hold'][0]<=r['i'][0] and c['i']['hold'][1]==end0];need(len(old)==1,'actual pre-step source foot contact not continuous')
            if heel:
                toes=[c for c in M.get('contacts',[]) if c.get('mode')=='plant' and c.get('a',{}).get('actor')==who and c['a'].get('patch')==side+'toe' and c.get('b',{}).get('surface')==q['source_surface'] and c['i']['hold']==[end0+1,lift]];need(len(toes)==1,'actual toe-off source contact not continuous')
        w=M.get('solver',{}).get('elevated_step_witness',{}).get(k,{})
        need(w.get('status')=='PROVISIONAL_NUMERIC_WRENCH' and w.get('production_eligible') is False and w.get('landing_i')==land,'native elevated material/load witness absent')
    for k,r in jumps.items():
        need(M is not None,'actual native stationary jump unavailable');q=r['params']['grounded_jump'];take,land=r['phases']['flight'];w=M.get('solver',{}).get('grounded_jump_witness',{}).get(k,{})
        need(w.get('status')=='PROVISIONAL_NUMERIC_JUMP' and w.get('production_eligible') is False and w.get('takeoff_i')==take and w.get('landing_i')==land,'native grounded jump witness absent or differs')
        for side in 'LR':
            rows=[c for c in M.get('contacts',[]) if c.get('mode')=='plant' and c.get('a',{}).get('actor')==q['actor'] and c['a'].get('patch')==side+'sole' and c.get('b',{}).get('surface')==q['surface']]
            need(any(c['i']['hold'][1]==take for c in rows) and any(c['i']['hold'][0]==land for c in rows),'actual two-foot jump contact lifecycle differs')
    unresolved=[];events=[];obligations=[]
    def un(lane,who,why,i=None):
        r=dict(lane=lane,entity=who,why=why,i=i)
        if r not in unresolved:unresolved.append(r)
    # Exact source weather physical obligations stay BLOCKED, but may not
    # suppress separately verified diagnostic air/material geometry. Only the
    # actual staged world-weather event and its exact quoted source tokens
    # qualify; no arbitrary unread, ambiguous or foreign source claim is moved.
    weather=[]
    if diagnostic:
        for a in acts.values():
            q=ST.weather_obligation(P,a)
            if q is not None and any(d.get('field')==f'requests.{a["id"]}.weather_obligation' and d.get('value',{}).get('event')==q['event'] for d in S.get('declared',[])):
                weather.append(next(x for x in P['reader']['source_effects'] if x.get('event')==q['event']))
    def exact_weather_hold(r):
        if r.get('kind')!='unread' or r.get('reason')!='unsupported':return False
        for e in weather:
            src=e['source']
            if r.get('unit')!=src['unit']:continue
            if r.get('words')==src['quote'] and r.get('why')==e['why']:return True
            # A literal weather subject covered by the independently agreed
            # source event can remain semantic HOLD without blocking numeric
            # explicit AIR field; it is not silently declared read.
            w=r.get('words','').casefold()
            if r.get('why')=='nothing that both readings say holds these words' and w in ('rain','snow','water') and w in src['quote'].casefold().split():
                import re
                units=[u['text'] for u in P['source']['units'] if u['id']==src['unit']]
                if len(units)==1 and len(re.findall(r'\b'+re.escape(w)+r'\b',units[0].casefold()))==1 and units[0][slice(*src['span'])]==src['quote']:return True
        return False
    for r in P.get('unresolved') or []:
        un('actor' if exact_weather_hold(r) else 'all',r.get('unit','plan'),'unresolved upstream story: '+str(r.get('why')))

    for r in S.get('unresolved') or []:un('all',r.get('field','stage'),'unresolved metric stage: '+str(r.get('why')))
    for who,row in PC.items():
        if row.get('posture')!=P['opening']['people'][who]['posture']:un('actor',who,'metric starting posture differs from semantic opening')
    for prop,row in PQ.items():
        want=P['opening']['things'][prop].get('held_by');actual=(row.get('at') or {}).get('held_by')
        if want!=actual:un('actor',prop,'metric initial prop owner differs from semantic opening')
    # Actual plan schema replay is the same independent contract used in PLN.
    V=X.View(P)
    actors=D['actors'];props=D['props'];need(type(actors) is dict and set(actors)<=set(C),'foreign actor directive');need(type(props) is dict and set(props)<=set(Q),'foreign prop directive')
    # Linear sweep through existing replay effects instead of replaying every
    # action for every native tick of a nine-minute chapter.
    native_states=[];current=P['opening'];at=0
    for k in range(end+1):
        while at<len(V.order) and f(tim[V.order[at]]['effect'])<=k:
            current=V.after[V.order[at]];at+=1
        native_states.append(current)
    if M is not None:SFS.verify_native_supports(S,M,support_roles)
    owner_conflicts=SFS.owner_conflicts(P,M,support_roles,native_states,clock) if M is not None else []
    for conflict in owner_conflicts:
        un('actor',conflict['prop'],'native measured grip holder/side/support contradicts source ownership or fixed-support state; no inferred acquisition/release or offscreen transfer',conflict['i'])
    # Exact alias from plan vocabulary to world state, with finite seated
    # release determined by actual native contact roster (not planned label).
    seated={}
    if S.get('supported_posture'):
        from motion import posture_stage as PS
        spec=PS.validate(S);who=spec['actor']
        if M is None:un('actor',who,'actual native seat contact and release unavailable')
        else:
            spans=[]
            for c in M.get('contacts',[]):
                if c.get('mode')!='rest':continue
                for a,b in ((c['a'],c['b']),(c['b'],c['a'])):
                    if a.get('actor')==who and a.get('patch')=='seat_bottom' and b.get('surface')==spec['seat_surface']:spans.append(c['i']['hold'])
            need(len(spans)==1,'exact native seat contact absent')
            first,last=spans[0]
            if spec['mode']=='stand_to_sit':
                start=spec['phases']['stand_end_i'];stop=spec['phases']['seat_touch_i'];need(start<first<=stop and last==end,'native chair acquisition contradicts exact source seat-down phase')
                evidence=M.get('solver',{}).get('supported_posture_report',{});need(evidence.get('seat_bearing_start_i')==stop,'actual strict seat bearing at source effect not measured')
                seated[who]=('down',stop,last,start,stop)
            elif spec['mode']=='stand_sit_stand':
                ph=spec['phases'];start=ph['stand_end_i'];touch=ph['seat_touch_i'];le=ph['lean_end_i'];stop=ph['rise_end_i'];need(start<first<=touch and le<=last<stop,'actual seat cycle acquisition/release outside source windows')
                evidence=M.get('solver',{}).get('supported_posture_report',{});need(evidence.get('seat_bearing_start_i')==touch and evidence.get('seat_load_end_i')==le and evidence.get('stand_effect_i')==stop,'actual seat cycle bearing/release/standing witness differs')
                seated[who]=('cycle',touch,le,start,stop)
            else:
                need(first==0,'exact initial native seat contact absent');stop=spec['phases'].get('rise_end_i',end+1)
                need(last==end if spec['mode']=='seated_idle' else spec['phases']['lean_end_i']<=last<stop,'native chair release contradicts exact source rise phase')
                seated[who]=('up',first,last,0,stop)
    action_at={w:[[] for _ in range(end+1)] for w in C}
    for a in acts.values():
        lo,hi=[f(v) for v in tim[a['id']]['f']]
        need(lo<hi,'zero action window')
        if a['actor'] in C:
            for k in range(lo,hi+(hi==end)):action_at[a['actor']][k].append(a)
    # Independent reaction universe from action rules, plus explicitly declared
    # global weather. No inferred response actions; missing links remain open.
    declared={}
    for r in P['reactions']:
        key=(r['to'],r['actor']);need(key not in declared and key[0] in acts and key[1] in C,'duplicate/foreign reaction');declared[key]=r
    links={w:{} for w in C};used=set()
    for aid,a in acts.items():
        if a['verb'] not in X.ACTIONS:un('actor',aid,'unsupported semantic action');continue
        owed={w:(role,verbs) for w,role,verbs in X.owed(a,X.Sim(V.before[aid]))}
        weather=a['actor']=='world' and a['verb'] in ('gust','calm','thunder','rain','snow')
        if weather:
            for w in C:
                if V.before[aid]['people'][w]['present'] and V.before[aid]['people'][w]['conscious']:
                    owed.setdefault(w,('weather witness',None))
        kind=EVENT.get(a['verb'])
        if not owed and kind not in ('wind','sound','environment','dialogue','impact','fall','jump'):continue
        event=dict(id='event-'+aid,kind=kind if kind in ACT.OTHER_EVENTS else 'observation',i=[f(v) for v in tim[aid]['f']],subjects=sorted(owed),source='plan action '+aid+' '+X.sha(a),reason=a['verb'],responses=[])
        if weather:event['scope']=dict(kind='global')
        for w,(role,verbs) in sorted(owed.items()):
            key=(aid,w);r=declared.get(key);used.add(key)
            obligations.append(dict(event=event['id'],actor=w,role=role,source='PLN-11 / independently derived world obligation',declared_reaction=r))
            if r is None or r.get('by') is None:
                un('actor',w,'missing or unmeasurable reaction to '+aid,event['i']);continue
            b=acts.get(r['by'])
            if b is None or b['actor']!=w or (verbs is not None and b['verb'] not in verbs) or VERB.get(b['verb']) is None:
                un('actor',w,'unsupported response action to '+aid,event['i']);continue
            start=tim[b['id']]['f'][0];lo=tim[aid]['f'][0]+X.REACTION;hi=min(N,tim[aid]['f'][1]+X.ANSWER)
            if not lo<=start<=hi:
                un('actor',w,'response outside allowed causal window',event['i']);continue
            event['responses'].append(dict(actor=w,window=[f(lo),f(hi)],action=VERB[b['verb']],behavior=BEHAVIOR.get(b['verb'],'unmeasured')))
            links[w].setdefault(b['id'],[]).append(event['id'])
        events.append(event)
    for key in set(declared)-used:un('actor',key[1],'reaction is not independently owed: '+key[0])
    prop_points={}
    cast=[];transitions=[]
    for w,c in C.items():
        life=[];cursor=0;previous=None
        for r in P['presence'][w]:
            a,b=[f(v) for v in r['f']];need(a==cursor and a<b and r['state'] in ('present','absent') and text(r['reason']),'invalid lifecycle partition')
            present=r['state']=='present';span=[a,b if b==end else b-1];rec=dict(i=span,present=present,reason=r['reason'])
            need(all(native_states[k]['people'][w]['present']==present for k in range(span[0],span[1]+1)),'presence contradicts independent semantic replay')
            if previous is not None and previous!=present:
                candidates=[x for x in acts.values() if x['actor']==w and f(tim[x['id']]['effect'])==a and x['verb'] in (('enter','appear') if present else ('leave','vanish'))]
                if len(candidates)!=1:un('actor',w,'unwitnessed lifecycle change',span)
                else:
                    arow=candidates[0];eid='life-'+arow['id'];rec['event']=eid;events.append(dict(id=eid,kind='enter' if present else 'leave',i=[a,a],subjects=[w],source='plan action '+arow['id'],reason=r['reason'],responses=[]));transitions.append(dict(entity=w,event=eid,i=a))
            life.append(rec);cursor=b;previous=present
        need(cursor==end,'lifecycle lacks terminal coverage')
        ev=intervals(actors.get(w,[]),clock,w+' directive');states=[]
        for k in range(end+1):
            row=native_states[k]['people'][w];d=ev[k]
            if not row['present']:
                need(d is None,'state directive for absent actor');states.append(None);continue
            if d is None:
                un('actor',w,'condition/intent/attention/breathing source missing');states.append(None);continue
            need(set(d)-{'i','condition','intent','attention','breathing','still_reason','source','action_choice'}==set(),'unknown actor directive field')
            if not all(text(d.get(x)) for x in ('condition','intent','source')) or not isinstance(d.get('attention'),dict) or type(d.get('breathing')) is not bool:
                un('actor',w,'incomplete authored condition/intent/attention/breathing');states.append(None);continue
            if d['condition'] not in ACT.CONDITIONS:un('actor',w,'unsupported condition');states.append(None);continue
            need(row['conscious']==(d['condition'] not in ('dead','unconscious')),'condition contradicts plan consciousness')
            active=action_at[w][k];nonidle=[x for x in active if x['verb'] not in ('wait','breathe')]
            chosen=nonidle or active
            if len(chosen)>1:
                chosen=[x for x in chosen if x['id']==d.get('action_choice')]
                if len(chosen)!=1:un('actor',w,'overlapping actions need explicit priority');states.append(None);continue
            a=chosen[0] if chosen else None
            verb=VERB.get(a['verb']) if a else 'idle'
            if a and a['id'] in elevated:verb='elevated_step'
            if a and a['verb'] in ('lift','put_down') and a['id'] not in support_roles['transport']:verb=None
            posture='seated' if row['posture']=='sitting' else row['posture']
            if w in seated:
                mode,first,last,start,stop=seated[w]
                if mode=='down':posture='standing' if k<start else 'moving' if k<first else 'seated'
                elif mode=='cycle':posture='standing' if k<start else 'moving' if k<first else 'seated' if k<last else 'moving' if k<stop else 'standing'
                else:posture='seated' if k<=last else 'moving' if k<stop else 'standing'
            elif posture=='seated':un('actor',w,'seated source posture needs actual native calibrated seat support');states.append(None);continue
            if a and a['id'] in elevated:
                step=elevated[a['id']];lift,land=step['phases']['swing'];posture='moving' if lift<=k<land else 'standing'
            if a and a['id'] in jumps:
                j=jumps[a['id']];posture='moving' if j['i'][0]<=k<j['i'][1] else 'standing'
            if verb is None or posture not in ACT.POSTURES:un('actor',w,'unsupported action/posture');states.append(None);continue
            att=d['attention']
            target=row.get('attention')
            if target in C:need(att.get('kind')=='actor' and att.get('actor')==target,'attention contradicts plan actor target')
            if target in Qall:
                # The latest semantically landed look must identify exactly
                # this prop. The stage may use an explicit metric point OR a
                # typed thing, for which the existing solver gazes at its centre.
                relevant=[i for i in V.order if f(tim[i]['effect'])<=k and acts[i]['actor']==w and acts[i]['target']==target and acts[i]['verb'] in ('look','notice')]
                metric=(rq.get(relevant[-1],{}).get('target') or {}) if relevant else {}
                point=metric.get('point')
                if 'thing' in metric:
                    need(metric['thing']==target,'stage gaze names a different prop than plan')
                    if target not in prop_points:prop_points[target]=static_prop_point(S,M,clock,target,native_states)
                    point=prop_points[target]
                att=prop_attention(att,target,point)
                if att is None:
                    un('actor',w,'prop attention has no exact static metric target or authored point/identity; dynamic target track required');states.append(None);continue
            elif att.get('kind')=='prop':
                authored=att.get('prop')
                need(authored in Qall,'authored attention names unknown prop')
                if authored not in prop_points:prop_points[authored]=static_prop_point(S,M,clock,authored,native_states)
                att=prop_attention(att,authored,prop_points[authored])
                if att is None:
                    un('actor',w,'authored prop attention has no exact static metric target');states.append(None);continue
            related=list(links[w].get(a['id'],[])) if a is not None else []
            sr=dict(state='plan '+(a['id']+' '+a['verb'] if a else 'explicit idle state'),condition=d['condition'],conscious=row['conscious'],intent=d['intent'],attention=att,posture=posture,action=verb,source=d['source']+'; plan '+(a['id'] if a else 'state replay'),breathing=d['breathing'],responds_to=related)
            if d.get('still_reason'):
                need(text(d['still_reason']),'invalid still reason');sr['still_reason']=d['still_reason']
            elif verb=='idle':un('actor',w,'idle actor lacks authored reason')
            # Exact source action identity, not merely the same state verb:
            # a second look/watch after the response cannot inherit its event.
            states.append(sr)
        st=piecewise(states)
        for n,r in enumerate(st):r['id']=w+'-state-'+str(n)
        for old,r in zip(st,st[1:]):
            if old['i'][1]+1==r['i'][0] and old['condition']!=r['condition']:
                # plan-2 currently has no complete condition/event vocabulary;
                # never fabricate a medical transition.
                un('actor',w,'condition change requires independent supported event',r['i'])
        cast.append(dict(id=w,role='background' if c['level']=='background' else 'foreground',lifecycle=life,states=st))
    prop_rows=[]
    for pid,p in Q.items():
        d=props.get(pid)
        if not isinstance(d,dict) or not text(d.get('source')) or not ST.number(d.get('max_speed_mps')) or d['max_speed_mps']<=0:
            un('actor',pid,'missing prop speed/handling evidence');continue
        ev=intervals(d.get('attachments',[]),clock,pid+' attachments');vals=[]
        for k,st in enumerate(native_states):
            t=st['things'][pid];owner=t.get('held_by');mode='attached' if owner else 'rest' if t.get('motion')=='still' else 'free'
            attach=None
            if owner:
                if isinstance(owner,(list,tuple)):owner=owner[0]
                if owner not in C or ev[k] is None:un('actor',pid,'unknown owner or attachment evidence');vals.append(None);continue
                a=ev[k];attach={x:a.get(x) for x in ('actor','joint','offset_world_m')}
                need(attach['actor']==owner and text(attach['joint']) and ST.vec(attach['offset_world_m'],3),'attachment contradicts owner or lacks geometry')
                hands=[h for h,val in st['people'][owner]['hands'].items() if val==pid]
                if not any(attach['joint'] in (h[0]+'wrist',h[0]+'hand') for h in hands):
                    un('actor',pid,'declared attachment joint contradicts semantic holding side');vals.append(None);continue
                if M is not None:
                    ACT.actor_joint(M,k,owner,attach['joint'])
            else:need(ev[k] is None,'attachment without semantic owner')
            vals.append(dict(owner=owner,mode=mode,attachment=attach,source=d['source']))
        rows=piecewise(vals)
        for old,r in zip(rows,rows[1:]):
            if old['i'][1]+1!=r['i'][0]:continue
            i=r['i'][0];cands=[a for a in acts.values() if pid in (a.get('target'),a.get('recipient')) and f(tim[a['id']]['effect'])==i and a['verb'] in ('give','take','grip','release','drop')]
            if len(cands)!=1:un('actor',pid,'prop transition has no unique authored cause',r['i']);continue
            a=cands[0];eid='prop-'+pid+'-'+a['id'];kind={'give':'transfer','take':'acquire','grip':'attach','release':'release','drop':'drop'}[a['verb']]
            events.append(dict(id=eid,kind=kind,i=[i,i],subjects=sorted({x for x in (old['owner'],r['owner']) if x}),source='plan action '+a['id'],reason=a['verb'],responses=[],prop=pid,from_owner=old['owner'],to_owner=r['owner']))
            r['transition_event']=eid;transitions.append(dict(entity=pid,event=eid,i=i))
        prop_rows.append(dict(id=pid,max_speed_mps=d['max_speed_mps'],states=rows))
    actor_plan=dict(format=ACT.INPUT,cast=cast,events=events,props=prop_rows,world_object_ids=sorted(O),cuts=cuts)
    air_roster=None;air_spec=None;air=D['air']
    weather_actions=[a for a in acts.values() if a['actor']=='world' and a['verb'] in ('gust','calm')]
    if weather_actions and (not isinstance(air,dict) or not isinstance(S.get('wind'),dict) or S['wind']!=air.get('field')):
        un('air','world','authored gust/calm lacks identical source-bound native field in metric stage; use wind adapter before compilation')
    elif S.get('wind') is not None and (not isinstance(air,dict) or S['wind']!=air.get('field')):
        un('air','world','metric stage wind differs from authored native field')
    if not isinstance(air,dict):un('air','world','no independently authored air roster')
    else:
        need(set(air)=={'source','scope','entities','coverage','gravity_mps2','field'},'exact air directive fields required')
        need(text(air['source']) and type(air['scope']) is list,'air source/scope missing')
        scope=roster(air['scope'],'independent air scope');entities=roster(air['entities'],'air material entities')
        need(set(scope)==set(entities),'air roster omits or adds independent named assets')
        coverage=roster(air['coverage'],'independent effect coverage')
        need(set(coverage)==set(C)|set(Q)|set(O),'air coverage does not account for all cast, props and world objects')
        expected_ids=[]
        for who,r in coverage.items():
            need(text(r.get('source')) and type(r.get('effects')) is list and len(set(r['effects']))==len(r['effects']),'invalid effect scope declaration')
            need(r['effects'] or text(r.get('none_reason')),'no air effects requires explicit evidence/reason')
            expected_ids+=r['effects']
            if not diagnostic and (not callable(material_verifier) or material_verifier(copy.deepcopy(r),None) is not True):
                un('air',who,'complete approved effect inventory not independently verified')
            if diagnostic and r.get('fixture') is not True:un('air',who,'diagnostic coverage requires explicit fixture')
        need(len(expected_ids)==len(set(expected_ids)) and set(expected_ids)==set(scope),'effect scope inventory and declared subject coverage differ')
        if not scope:un('air','world','empty air roster requires independent review')
        try:
            AIR.vector(air['gravity_mps2'],'gravity',missing_review=True);AIR.field(clock,air['field'])
        except (ValueError,TypeError,KeyError) as exc:un('air','world','missing or invalid metric field/gravity: '+str(exc))
        rows=[];spec=[]
        for eid,r in scope.items():
            e=entities[eid];source=r.get('source')
            need(text(source) and type(r.get('source_sha256')) is str and re.fullmatch('[0-9a-f]{64}',r['source_sha256']),'missing asset source hash')
            need(all(r.get(k)==e.get(k) for k in ('kind','mode','anchor')),'material entity differs from independent asset scope')
            if r.get('anchor') is not None:need(r['anchor'].get('actor') in C,'foreign air actor')
            need(e.get('material_source')==source,'material source differs from roster')
            verified=False
            if callable(material_verifier) and not diagnostic:
                verified=material_verifier(copy.deepcopy(r),copy.deepcopy(e)) is True
            if not verified:
                if diagnostic and r.get('fixture') is True:un('air-review',eid,'synthetic material fixture only; no production authority')
                else:un('air',eid,'approved exact design/material source not verified');continue
            fields={'tether':('mass_kg','drag_kg_s','length_m','rest_world','stiffness_N_m','damping_kg_s','initial_tip_offset_m','initial_tip_velocity_mps','exposure'),
                    'free':('mass_kg','drag_kg_s','initial_position_m','initial_velocity_mps','settle_surface','exposure'),
                    'rigid':('position_m',)}
            if e.get('mode') not in fields or any(k not in e or (e[k] is None and k!='settle_surface') for k in fields.get(e.get('mode'),())):
                un('air',eid,'unknown or incomplete material geometry/physics');continue
            try:
                if e['mode']!='rigid':
                    AIR.number(e.get('mass_kg'),'mass',minimum=0,strict=True,missing_review=True);AIR.number(e.get('drag_kg_s'),'drag',minimum=0,missing_review=True);AIR.exposure(clock,e.get('exposure'),eid)
                for key in ('rest_world','initial_tip_offset_m','initial_tip_velocity_mps','initial_position_m','initial_velocity_mps','position_m'):
                    if key in e:AIR.vector(e[key],key,missing_review=True)
                for key in ('length_m','stiffness_N_m','damping_kg_s'):
                    if key in e:AIR.number(e[key],key,minimum=0,strict=(key=='length_m'),missing_review=True)
                if e['mode']=='free' and e['settle_surface'] is None:need(text(e.get('no_surface_reason')),'missing free particle support reason')
                if e['mode']=='free' and e['settle_surface'] is not None:need(e['settle_surface'] in {x['id'] for x in S['surfaces']} and e.get('settle_contact',{}).get('model')=='inelastic_stop' and text(e.get('settle_contact',{}).get('source')),'missing particle collision source')
            except (ValueError,TypeError,KeyError) as exc:un('air',eid,'invalid material/exposure: '+str(exc));continue
            rows.append(dict(id=eid,kind=r['kind'],mode=r['mode'],anchor=r.get('anchor'),source=source,source_sha256=r['source_sha256']))
            spec.append(copy.deepcopy(e))
        if len(rows)==len(scope) and rows:
            air_roster=dict(format='air-roster-1',entities=rows)
            air_spec=dict(format=AIR.INPUT,gravity_mps2=air['gravity_mps2'],field=air['field'],entities=spec)
    if any(r['lane'] in ('all','actor') for r in unresolved):actor_plan=None
    if any(r['lane'] in ('all','air') for r in unresolved):air_roster=air_spec=None
    tracks={}
    if M is not None:
        if actor_plan is not None:
            try:tracks['actor']=ACT.compile_state(M,actor_plan);tracks['actor_findings']=ACT.check(M,actor_plan,tracks['actor'])
            except (ValueError,TypeError,KeyError) as e:un('actor','world','native actor validation: '+str(e));actor_plan=None
        if air_spec is not None:
            try:tracks['air']=AIR.simulate(M,air_spec);tracks['air_findings']=AIR.check(M,air_spec,tracks['air'])
            except (ValueError,TypeError,KeyError) as e:un('air','world','native material validation: '+str(e));air_roster=air_spec=None
    for lane in ('actor','air'):
        for finding in tracks.get(lane+'_findings',[]):
            if finding.get('verdict')=='FAIL':un(lane,finding['entity'],finding['rule']+': '+finding['observed'],finding.get('i'))
    return dict(format='world-plan-compile-1',production_blocking=True,status='BLOCKED' if any(r['lane'] in ('all','actor','air') for r in unresolved) else 'NEEDS REVIEW',
                inputs=pins,diagnostic=diagnostic,actor_state_plan=actor_plan,air_roster=air_roster,air_spec=air_spec,tracks=tracks,
                reaction_obligations=obligations,reaction_link_scope={w:{i:sorted(eids) for i,eids in sorted(r.items())} for w,r in sorted(links.items())},transitions=transitions,fixed_source_supports=support_roles['fixed'],native_prop_owner_conflicts=owner_conflicts,unresolved=unresolved)

def compile_snapshot(snapshot,plan_id,stage_id,directives_id,motion_id=None,diagnostic=True,*,roster_id=None):
    """Registered snapshot replay of exact parent bytes. Caller must still run
    real policy gates; this worker does not issue approvals or signatures."""
    from motion import worker as W
    q,h,entries=W.snapshot(snapshot)
    selected={'plan':(plan_id,{'plan','plan-2','story-plan','data'}),
              'stage':(stage_id,{'stage','motion-stage','data'}),
              'directives':(directives_id,{'world-directives','data'})}
    if motion_id is not None:selected['motion']=(motion_id,{'motion'})
    if roster_id is not None:need(roster_id not in {v[0] for v in selected.values()},'air roster must be separate registered parent')
    need(len({v[0] for v in selected.values()})==len(selected),'registered inputs must be distinct')
    raw={};pins={}
    for k,(ident,kinds) in selected.items():
        _,raw[k]=W.read_json(entries,ident,kinds);pins[k]=entries[ident]['sha256']
    need(diagnostic is True,'registered compiler is diagnostic only until exact signed material authority is wired')
    out=compile_world(raw['plan'],raw['stage'],raw['directives'],pins,motion_bytes=raw.get('motion'),diagnostic=diagnostic)
    if roster_id is not None:
        _,roster_bytes=W.read_json(entries,roster_id,{'air-roster'})
        need(out.get('air_roster') is not None and roster_bytes==canon(out['air_roster'])+b'\n','registered air roster differs from independent compiler replay')
        rr=entries[roster_id];out['registered_roster']=dict(id=roster_id,sha256=rr['sha256'],version=rr['version'],fingerprint=rr['fingerprint'])
    need(W.snapshot(q)[1:]==(h,entries),'registered inputs changed while compiling')
    return out

def serialized_outputs(out,emit='bundle'):
    """Standalone bundle is diagnostic fixture only. Registered spec production
    MUST be split and consume a separately registered typed roster parent."""
    if emit=='actor-state-plan' and out.get('diagnostic') is True:
        # Separate diagnostic actor lane. Missing independent air/material
        # inventory cannot authorize film or erase actual actor/global holds.
        need(out.get('actor_state_plan') is not None and not any(r.get('lane') in ('all','actor') for r in out.get('unresolved',[])),'diagnostic actor/source compile blocked')
        need(not any(r.get('verdict')=='FAIL' for r in out.get('tracks',{}).get('actor_findings',[])),'native actor findings failed')
        return {emit+'.json':canon(out['actor_state_plan'])+b'\n'}
    # A separate diagnostic report may retain an actual measured
    # contradiction; never publish any blocked actor/air component.
    if emit=='world-compile' and out.get('diagnostic') is True and out.get('native_prop_owner_conflicts'):
        return {emit+'.json':canon(out)+b'\n'}
    if emit in ('air-roster','air-spec') and out.get('diagnostic') is True:
        # A source actor reaction HOLD is not permission to fabricate that
        # actor response, but cannot erase complete independent AIR model
        # inputs for numerical weather transport. Require native AIR replay in
        # this partial-lane case; global/material errors still block.
        if out['status']=='BLOCKED':
            need(not out.get('native_prop_owner_conflicts'),'actual measured native/source prop ownership conflict blocks AIR material replay')
            need(all(out.get(k) is not None for k in ('air_roster','air_spec')) and not any(r.get('lane') in ('all','air') for r in out.get('unresolved',[])),'diagnostic air/material compile blocked')
            f=out.get('tracks',{}).get('air_findings',[])
            need(bool(f) and all(x.get('verdict')=='PASS' for x in f),'actual independent native AIR numerical findings not clear')
            if emit=='air-spec':need(out.get('registered_roster') is not None,'air-spec emission needs exact registered typed roster parent')
            return {emit+'.json':canon(out['air_roster' if emit=='air-roster' else 'air_spec'])+b'\n'}
    need(out['status']!='BLOCKED','world compile blocked; see unresolved report')
    need(all(out.get(k) is not None for k in ('actor_state_plan','air_roster','air_spec')),'world compile incomplete')
    names={'actor-state-plan':'actor_state_plan','air-roster':'air_roster','air-spec':'air_spec','world-compile':None}
    need(emit in names or emit=='bundle','unknown world emission')
    if emit=='air-spec':need(out.get('registered_roster') is not None,'air-spec emission needs exact registered typed roster parent')
    if emit!='bundle':
        key=names[emit];return {emit+'.json':canon(out[key] if key else out)+b'\n'}
    return {name+'.json':canon(out[key] if key else out)+b'\n' for name,key in names.items()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--emit',choices=('actor-state-plan','air-roster','air-spec','world-compile'),help='registered single department output; spec requires --roster')
    p.add_argument('--roster',help='exact registered typed air-roster parent ID for spec emission')
    for k in ('plan','stage','directives','motion'):
        p.add_argument('--'+k,required=k!='motion');p.add_argument('--'+k+'-sha256')
    p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        if a.inputs:
            from motion import worker as W
            need(a.output is not None and a.emit is not None,'registered attempt output and explicit --emit required; sibling bundle forbidden')
            need((a.emit=='air-spec')==(a.roster is not None),'air-spec requires its exact registered roster parent, other emissions must omit it')
            out=compile_snapshot(a.inputs,a.plan,a.stage,a.directives,a.motion,a.diagnostic,roster_id=a.roster)
            if out['status']=='BLOCKED' and a.emit not in ('actor-state-plan','air-roster','air-spec'):
                sys.stdout.buffer.write(canon(out)+b'\n');return 2
            W.atomic_output(a.output,serialized_outputs(out,a.emit));return 0
        need(a.output is None and a.emit is None and a.roster is None,'raw CLI outputs report to stdout only')
        keys=['plan','stage','directives']+(['motion'] if a.motion else []);pins={k:getattr(a,k+'_sha256') for k in keys}
        out=compile_world(Path(a.plan).read_bytes(),Path(a.stage).read_bytes(),Path(a.directives).read_bytes(),pins,motion_bytes=Path(a.motion).read_bytes() if a.motion else None,diagnostic=a.diagnostic)
        sys.stdout.buffer.write(canon(out)+b'\n');return 1 if out['status']=='BLOCKED' else 3
    except (ValueError,TypeError,KeyError,OSError) as e:print('BLOCKED: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
