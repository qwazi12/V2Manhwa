"""Exact canonical chapter visual evidence, never extra physical events.

Multiple descriptions of one panel can corroborate a single source event.
Separate setting/cast/prop source units can be carried by that panel's shot
without fake actions. The independently sealed chapter request stays the
authority for all source-panel and actor identities.
"""
import copy,re
try:from . import schema as X,story
except ImportError:import schema as X,story
RULES='chapter-intent-1';FORMAT='chapter-shot-intent-1'
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
VIS_ORIGINS={'panel-analysis-claim','source-description-claim'}
# Temporal/repetition language is not a same-instant duplicate visual claim.
DISTINCT=re.compile(r'\b(?:again|twice|thrice|repeat(?:s|ed|ing)?|then|after|before|another|previously|later|times|next)\b',re.I)
def context(req,text):
    try:from . import readings as RD
    except ImportError:import readings as RD
    return RD.chapter_contract(req,text)
def _maps(ctx,text):
    U={u['id']:u for u in story.text_source(text)['units']}
    M={r['unit']:r for r in ctx['reader_unit_map']};P={r['panel']:r for r in ctx['panels']}
    need(set(U)==set(M),'chapter reader unit map incomplete')
    return U,M,P
def _claims(r,U,M,P):
    u=U[r['unit']];a,b=r['span'];pos=[u['at'][0]+a,u['at'][0]+b]
    return [s for s in P[M[r['unit']]['panel']]['spans'] if s['at'][0]<=pos[0]<pos[1]<=s['at'][1] and s['source_kind'] in VIS_ORIGINS]
def _mentions(records,unit,ident):
    return [r for r in records if r['unit']==unit and ((r['type']=='entity' and r['id']==ident) or (r['type']=='reference' and r['means']==[ident]))]
def verify_corroborations(records,req,text):
    ctx=context(req,text);U,M,P=_maps(ctx,text);A={r['id']:r for r in records};seen=set()
    for r in records:
        if r['type']!='corroboration':continue
        e=A.get(r['event'])
        need(e and e['type']=='event' and (r['actor'],r['verb'],r['target'])==(e['actor'],e['verb'],e['target']),'corroboration changed source actor, verb, target or event')
        need(r['unit']!=e['unit'] and M[r['unit']]['panel']==M[e['unit']]['panel'],'corroboration must describe another source span of SAME canonical panel')
        c=_claims(r,U,M,P);q=_claims(e,U,M,P)
        need(c and q and any((a['field'],a['source_kind'])!=(b['field'],b['source_kind']) for a in c for b in q),'corroboration requires distinct canonical visual claim fields (not another line of dialogue)')
        need(not DISTINCT.search(U[r['unit']]['text']) and not DISTINCT.search(U[e['unit']]['text']),'explicit temporal/repeated action requires separate resolved reading, not corroboration')
        need(not any(w in X.LEX['negations'] for w in re.findall(r'\w+',U[r['unit']]['text'].lower())),'negative source action cannot corroborate positive event')
        ts=[t for t in story.tokens(r['quote']) if t.k=='w' and t.l in X.VERB_FORMS]
        need(len(ts)==1 and r['verb'] in X.VERB_FORMS[ts[0].l],'corroboration must quote one exact source verb, not extra or different actions')
        need(_mentions(records,r['unit'],r['actor']) and _mentions(records,e['unit'],e['actor']),'corroboration lacks exact actor mention in each source claim')
        if e['target']:need(_mentions(records,r['unit'],e['target']),'corroboration lacks exact target mention in its source claim')
        # The canonical panel package independently resolves the actor label;
        # a reader cannot assign a different same-panel actor to this evidence.
        ent=A[e['actor']];labels={x.casefold() for f in P[M[r['unit']]['panel']]['figures'] if f.get('entity') in ctx['registry_context'] for x in [ctx['registry_context'][f['entity']]['name'],*(ctx['registry_context'][f['entity']].get('aliases') or [])]}
        need(ent['name'].casefold() in labels,'corroboration actor differs from canonical panel cast')
        key=r['unit'],tuple(r['span']);need(key not in seen,'duplicate corroboration span');seen.add(key)
    return True

def context_carries(source,reading,req):
    """Canonical source units that are context only, anchored to actual panel
    source event. No invented show/idle action, no arbitrary cross-panel carry."""
    text=req['text'];ctx=context(req,text);U,M,P=_maps(ctx,text);events=reading['events'];E={r['id']:r for r in events};by={}
    for e in events:by.setdefault(M[e['unit']]['panel'],[]).append(e)
    out=[];un=[];unread={r['unit'] for r in reading['unresolved']}
    for u in source['units']:
        i=u['id'];pid=M[i]['panel']
        if P[pid]['credit_only'] and any(e['unit']==i for e in events):
            un.append(dict(unit=i,words=u['text'],why='credit-only panel wrongly claims a story event',kind='unread',reason='unsupported'));continue
        if any(e['unit']==i for e in events) or i in unread:continue
        if P[pid]['credit_only']:
            out.append(dict(type='chapter-credit',unit=i,quote=u['text'],span=[0,len(u['text'])],panel=pid,context_sha256=ctx['context_sha256']))
            continue
        # Some panel source context has no named action because it is a
        # setting/identity/asset or corroborating description of another
        # source event from *that same panel*.
        es=by.get(pid,[])
        if not es:
            un.append(dict(unit=i,words=u['text'],why='canonical art panel has no exact source event or independently authored visual carry',kind='unread',reason='unsupported'));continue
        e=min(es,key=lambda x:(U[x['unit']]['at'][0],x['prov']['span'][0],x['id']))
        out.append(dict(type='chapter-context',unit=i,quote=u['text'],span=[0,len(u['text'])],panel=pid,event=e['id'],context_sha256=ctx['context_sha256']))
    return out,un

def verify_plan_context(P,req):
    ctx=context(req,req['text']);exact=story.text_source(req['text'],'typed story');need(all(P['source'][k]==exact[k] for k in ('kind','units','sha256')),'plan not bound to exact chapter source text')
    A={a['event']:a for a in P['actions'] if a['role']=='told'}
    need(set(A)=={e['id'] for e in P['reader']['events']},'exact told event provenance missing')
    reading=dict(events=[dict(e,prov=A[e['id']]['prov']) for e in P['reader']['events']],unresolved=P['unresolved'])
    want,_=context_carries(P['source'],reading,req)
    got=[r for r in P['reader'].get('relations',[]) if r['type'] in ('chapter-context','chapter-credit')]
    need(want==got,'chapter source-context carry ledger differs from exact independent panel scope')
    M={r['unit']:r['panel'] for r in ctx['reader_unit_map']};E={e['id']:e for e in P['reader']['events']}
    for r in P['reader'].get('relations',[]):
        if r['type']=='corroboration':
            need(r['event'] in E and M[r['unit']]==M[E[r['event']]['unit']],'corroboration changed canonical panel/event')
    # Different source descriptions of the same panel cannot manufacture a
    # second repeated visual event. Do not collapse them without independent
    # corroboration: exact same semantic event across source claims -> HOLD.
    groups={}
    for e in E.values():
        key=(M[e['unit']],e['actor'],e['verb'],e.get('target'),e.get('recipient'),e.get('words'))
        groups.setdefault(key,[]).append(e)
    for key,evs in groups.items():
        if len(evs)>1 and len({e['unit'] for e in evs})>1:
            order={u['id']:u['at'][0] for u in P['source']['units']}
            evs=sorted(evs,key=lambda e:order[e['unit']])
            rel=P['reader'].get('relations',[])
            causal=all(any(q.get('type')=='order' and q.get('relation')=='before' and q.get('first')==a['id'] and q.get('second')==b['id'] and M.get(q['unit'])==key[0] and DISTINCT.search(q.get('quote','')) for q in rel) for a,b in zip(evs,evs[1:]))
            if not causal:raise Refused('ambiguous repeated source event in one canonical panel; independent corroboration/separate-time review required: '+str(key[:4]))
    return ctx

def _label(x):
    return ' '.join(str(x or '').strip().casefold().split())
def visual_rows(P,req):
    ctx=verify_plan_context(P,req);M={x['unit']:x['panel'] for x in ctx['reader_unit_map']}
    E=ctx['registry_context'];N=P['timing']['frames'];T=P['timing']['actions']
    actors=P['characters'];props=P['props'];out=[];holds=[]
    def bind(ent,rows,kind,panel):
        if ent is None or ent not in E or E[ent]['kind']!=kind:
            holds.append(dict(panel=panel,code='UNRESOLVED_CANONICAL_VISUAL_IDENTITY',entity=ent));return None
        labels={_label(E[ent].get('name')),*(_label(x) for x in (E[ent].get('aliases') or []))}-{''}
        matches=[r['id'] for r in rows if _label(r.get('name')) in labels]
        if len(matches)!=1:
            holds.append(dict(panel=panel,code='CANONICAL_VISUAL_IDENTITY_NOT_UNIQUE_IN_PLAN',entity=ent,candidates=matches));return None
        return matches[0]
    for panel in ctx['panels']:
        pid=panel['panel'];units=[k for k,v in M.items() if v==pid]
        told=[a for a in P['actions'] if a['role']=='told' and a['unit'] in units]
        if panel['credit_only']:
            need(not told,'credit-only record has a claimed story event');out.append(dict(panel=pid,role='credits',units=units,excluded=True));continue
        if not told:
            holds.append(dict(panel=pid,code='NO_EXACT_PANEL_EVENT_OR_REVIEWED_VISUAL_CARRY'));continue
        visible=[bind(f['entity'],actors,'character',pid) for f in panel['figures']]
        assets=[bind(e['entity'],props,'prop',pid) for e in panel['elements'] if e['kind']=='prop']
        loc=(panel.get('location') or {}).get('entity')
        if loc is None or loc not in E or E[loc]['kind']!='location':holds.append(dict(panel=pid,code='UNBOUND_CANONICAL_LOCATION'))
        else:bind(loc,P['places'],'location',pid)
        # Source boxes are observations in a panel, NOT metric geometry.
        # Retain unknown/missing values rather than assign an invented camera.
        boxes=[]
        for f,c in zip(panel['figures'],(panel.get('analysis') or {}).get('characters') or []):
            b=c.get('box')
            valid=isinstance(b,list) and len(b)==4 and all(type(v) in (int,float) and 0<=v<=1 for v in b) and b[0]<b[2] and b[1]<b[3]
            boxes.append(dict(entity=f['entity'],box=b if valid else None,authority='SOURCE_PANEL_OBSERVATION_NOT_METRIC_POSITION'))
        start=min(T[a['id']]['f'][0] for a in told);end=max(T[a['id']]['f'][1] for a in told)
        out.append(dict(panel=pid,role=panel['role'],units=units,excluded=False,location=loc,actors=list(dict.fromkeys(x for x in visible if x)),props=list(dict.fromkeys(x for x in assets if x)),boxes=boxes,
                        effects=[dict(index=e['index'],label=e['label'],entity=e.get('entity'),authority='SOURCE_OBSERVATION_REQUIRES_NATIVE_EFFECT_PROOF') for e in panel['elements'] if e['kind']=='effect'],
                        source_spans=[{k:s[k] for k in ('source_kind','field','record_sha256','at')} for s in panel['spans']],
                        source_action_ids=[a['id'] for a in told],action_envelope=[start,end],analysis_sha256=panel['analysis_sha256'],crop_sha256=panel['crop_sha256']))
    active=[r for r in out if not r['excluded']]
    for i,row in enumerate(active):
        start=row['action_envelope'][0];end=active[i+1]['action_envelope'][0] if i+1<len(active) else N
        if end<=start:holds.append(dict(panel=row['panel'],code='PANEL_ORDER_OR_TIMING_AMBIGUOUS',i=[start,end]))
        row['intent_window']=[start,end]
    # Separate source scenes by actual canonical place. Never claim continuous
    # metric world across differently identified sources; existing native
    # multi-scene factory must explicitly take these scene boundaries.
    scenes=[]
    for row in active:
        loc=row['location']
        if not scenes or scenes[-1]['location']!=loc:
            scenes.append(dict(location=loc,panels=[],units=[],i=row['intent_window'].copy()))
        s=scenes[-1];s['panels'].append(row['panel']);s['units']+=row['units'];s['i'][1]=row['intent_window'][1]
    if len(scenes)>1:holds.append(dict(code='SEPARATE_CANONICAL_LOCATION_SCENES_REQUIRE_NATIVE_SCENE_ASSEMBLY',locations=[r['location'] for r in scenes]))
    return ctx,out,scenes,holds

def adapt(P,req,*,grid=2):
    """Same generic semantic plan, source-informed shot choices, no copied
    panels or guessed metric positions/timing. Recheck normal plan gates."""
    try:from . import planner as PP
    except ImportError:import planner as PP
    ctx,rows,scenes,holds=visual_rows(P,req);base=dict(format=FORMAT,rules=RULES,chapter_context_sha256=ctx['context_sha256'],request_sha256=req['request_sha256'],source_plan_sha256=P['plan_sha256'],panels=rows,scenes=scenes,holds=holds,production_blocking=True)
    if holds:return None,dict(**base,status='BLOCKED',cuts=[],plan_sha256=None)
    V=X.View(P);A=V.A;T=V.T;N=V.N
    need(type(grid) is int and grid>0 and N%grid==0,'chapter shot timing must use common exact grid')
    partition=PP.shared_cuts(P['actions'],T,N,grid);marks={a:main for a,b,main in partition};decisions=[]
    active=[r for r in rows if not r['excluded']]
    for before,row in zip(active,active[1:]):
        if set(before['actors'])==set(row['actors']) and set(before['props'])==set(row['props']):continue
        point=row['intent_window'][0]
        if point in marks:
            decisions.append(dict(panel=row['panel'],i=point,decision='EXISTING_ADAPTIVE_CUT_FOR_SOURCE_COMPOSITION_CHANGE'));continue
        candidates=sorted({point//grid*grid,-(-point//grid)*grid},key=lambda x:(abs(point-x),x))
        chosen=None
        for x in candidates:
            prev=max((f for f in marks if f<x),default=0);nxt=min((f for f in marks if f>x),default=N)
            if x not in marks and PP.SHOT_MIN<=x-prev<=PP.SHOT_MAX and PP.SHOT_MIN<=nxt-x<=PP.SHOT_MAX:
                chosen=x;break
        if chosen is None:
            decisions.append(dict(panel=row['panel'],i=point,decision='CARRY_SOURCE_COMPOSITION_WITHIN_SHOT_MINIMUM_NO_TIME_ROUNDING'));continue
        lead=min((A[i] for i in row['source_action_ids']),key=lambda a:(T[a['id']]['f'][0],a['id']))
        marks[chosen]=lead;decisions.append(dict(panel=row['panel'],i=chosen,source_i=point,decision='CANONICAL_VISIBLE_ROSTER_CHANGE_ADAPTIVE_CUT'))
    part=[[a,b,marks[a]] for a,b in zip(sorted(marks),sorted(marks)[1:]+[N])]
    guidance={}
    for a,b,_ in part:
        hits=[r for r in active if max(a,r['intent_window'][0])<min(b,r['intent_window'][1])]
        guidance[(a,b)]=dict(panels=[r['panel'] for r in hits],actors=list(dict.fromkeys(w for r in hits for w in r['actors'])),context_sha256=ctx['context_sha256'])
    q=copy.deepcopy(P);light=next(f['value'] for f in P['world']['facts'] if f['id']=='light');q['shots']=PP.shots(V,P['stage']['order'],P['stage']['axis'],light,partition=part,chapter_guidance=guidance)
    for s in q['shots']:s['prov']['why']+=f'; exact shared chapter cut grid {grid}, action/timing unchanged'
    q=X.seal(q)
    faults=[r for r in X.check(q) if r['verdict']=='FAIL']
    if faults:
        holds.append(dict(code='SOURCE_INFORMED_CAMERA_PLAN_GATE_FAILED',findings=faults[:12]))
        return None,dict(**base,status='BLOCKED',cuts=decisions,plan_sha256=None)
    for row in active:
        lo,hi=row['intent_window'];shots=[s for s in q['shots'] if max(lo,s['f'][0])<min(hi,s['f'][1])]
        if not shots or not set(row['actors'])<={w for s in shots for w in [s['focus'],*s['extra']]}:
            holds.append(dict(panel=row['panel'],code='CANONICAL_VISIBLE_ACTOR_SCOPE_NOT_COVERED'))
        row['shots']=[s['id'] for s in shots]
        row['visual_proof']='ACTUAL_PROJECTION_BACKGROUND_PROP_AND_PIXEL_SOURCE_FIDELITY_REVIEW_REQUIRED'
    return (None,dict(**base,status='BLOCKED',cuts=decisions,plan_sha256=None)) if holds else (q,dict(**base,status='NEEDS REVIEW',cuts=decisions,plan_sha256=q['plan_sha256']))

def context_name(ctx,unit,name,kind,token):
    """Exact named entity mention in a canonical panel's contextual fields,
    never an ungrounded pronoun or inferred identity."""
    M={x['unit']:x['panel'] for x in ctx['reader_unit_map']};panels={x['panel']:x for x in ctx['panels']}
    if unit not in M:return False
    p=panels[M[unit]];keys=[]
    if kind=='character':keys=[f.get('entity') for f in p['figures']]
    elif kind=='prop':keys=[f.get('entity') for f in p['elements'] if f['kind']=='prop']
    elif kind=='place':keys=[(p.get('location') or {}).get('entity')]
    names=[]
    for k in keys:
        if k not in ctx['registry_context']:continue
        r=ctx['registry_context'][k];labels={_label(r.get('name')),*(_label(a) for a in (r.get('aliases') or []))}
        if _label(name) in labels:names.append(k)
    return len(set(names))==1 and X.stem(token.lower()) in {X.stem(w) for w in name.lower().split()}

def verify_adapted(P,req,*,grid=2):
    q,intent=adapt(P,req,grid=grid)
    need(q is not None and q==P,'chapter plan differs from exact canonical source-adaptive shot replay or remains held')
    return intent
