"""Native actor-world coverage, independent source/state and half-open units.
Preserve the current actor gate's clock representation for other consumers.
No state aesthetics, force, subconscious perception or final pixel authority.
"""
from pathlib import Path
from fractions import Fraction
from grey3d.motion3_clock import MotionClock
from world import actor_state as ACT,state_gate as WG,plan_world as PW
from plan import schema as X,planner as PP
from motion import worker as W

def need(ok,msg):
    if not ok:raise ValueError(msg)
def half_open(rows,n):
    """Unlike legacy sample units, ACT native ranges exclude stop. Keep
    terminal tick N-1 only, never an extra N. Refuse overlap and malformed."""
    need(type(n) is int and n>0 and isinstance(rows,list) and rows,'missing half-open native unit scope')
    got=set()
    for q in rows:
        need(isinstance(q,list) and len(q)==2 and all(type(x) is int for x in q) and 0<=q[0]<q[1]<=n,'foreign half-open native range')
        v=set(range(*q));need(not got&v,'duplicate half-open native tick');got|=v
    return got

def measured(f,want,n):
    try:return bool(f['verdict']=='PASS' and f.get('unit')=='sample' and f.get('native_range_encoding')=='half-open' and f.get('evidence',{}).get('kind')=='measured' and not f.get('missing_units') and not f.get('missing') and isinstance(f.get('key'),str) and half_open(f.get('units'),n)==want)
    except (ValueError,TypeError,KeyError):return False

def exact_response(P,B,model,n):
    """Expected response intervals from independent source event/actor
    identity and actual native event link, never `observed` prose. Only
    source-told responses with exact supported action can be projected.
    """
    V=X.View(P);scale=Fraction(n-1,V.N);need(scale.denominator==1,'source/native event clock mismatch');scale=int(scale)
    events={e['id']:e for e in B['events']};out={}
    for a,who,role,verbs,can in PP.owes(V):
        hit=[r for r in P['reactions'] if (r['to'],r['actor'],r['role'])==(a['id'],who,role)];need(len(hit)==1,'source response omitted or duplicated')
        r=V.A.get(hit[0]['by']);eid='event-'+a['id'];e=events.get(eid)
        if not e or r is None or a.get('role')!='told' or r.get('role')!='told' or r['actor']!=who or r['verb'] not in verbs:continue
        lo,hi=V.T[a['id']]['f'];window=[(lo+X.REACTION)*scale,min(V.N,hi+X.ANSWER)*scale]
        if e.get('i')!=[lo*scale,hi*scale] or e.get('source')!='plan action '+a['id']+' '+X.sha(a):continue
        rr=[q for q in e['responses'] if q['actor']==who]
        if len(rr)!=1 or rr[0]['window']!=window or rr[0]['action']!=PW.VERB.get(r['verb']) or rr[0]['behavior']!=PW.BEHAVIOR.get(r['verb']):continue
        # ACT kernel measures a contiguous valid response span. Never infer
        # that gaps between valid samples were actually responding.
        valid=[k for k in range(window[0],window[1]+1) if model['life'][who][k] and eid in model['states'][who][k]['responds_to'] and model['states'][who][k]['action']==rr[0]['action']]
        span=V.T[r['id']]['f'];want_onset=span[0]*scale
        if not valid or valid[0]!=want_onset or valid!=list(range(valid[0],valid[-1]+1)):continue
        key=(eid,who);need(key not in out,'duplicate source response identity');out[key]=dict(scope=dict(event_id=eid,event_i=e['i'],actor=who,response=rr[0]),units=set(valid),source_action=r['id'],source_event=a['event'])
    return out

def scopes(P,S,M,B,T,V):
    """Independently model exact native source/track geometry and expected
    calm/reaction scope. Do not infer any positive from an absent finding."""
    from studio.native_motion_coverage import scope as motion_scope
    native=motion_scope(P,S,M);clock=MotionClock.from_motion(M);need(T['samples_n']==clock.samples_n and ACT.digest(T)==ACT.digest(ACT.compile_state(M,B,V)),'actor tracks differ from exact native model')
    K=ACT.model(M,B,V);_,speeds,_=ACT.speed_evidence(M,K);n=clock.samples_n;calm={}
    for w in K['cast']:
        q=K['states'][w];speed=speeds[w];still=[bool(k and q[k] and q[k-1] and q[k]['conscious'] and q[k-1]['conscious'] and speed[k] is not None and speed[k]<ACT.CALM) for k in range(n)]
        calm[w]=[(a-1,b+1) for a,b in ACT.runs(still) if Fraction(b-(a-1))/clock.hz>=ACT.CALM_SECONDS]
    actors=set(native['actors']);props={x['id'] for x in P['props']};world={x['id'] for x in S['objects']};need(actors=={x['id'] for x in B['cast']}=={x['id'] for x in T['tracks']} and props=={x['id'] for x in B['props']}=={x['id'] for x in T['props']} and world==set(B['world_object_ids'])=={x['id'] for x in T['world_objects']},'actor-world exact source roster differs')
    need(not (actors&props or actors&world or props&world),'ambiguous native world role IDs')
    return dict(n=n,actors=actors,props=props,world=world,calm=calm,reactions=exact_response(P,B,K,n))

def projection(plan,registry,expected,tid,rows):
    import obligations as O
    plan=dict(plan,entities=list(plan['entities']),obligations=list(plan['obligations']));answers={};consume={};n=expected['n'];ticks=set(range(n))
    keys=[f.get('key') for f in rows]
    if any(not isinstance(k,str) for k in keys) or len(keys)!=len(set(keys)):return plan,answers,consume
    def exact(rule,who):return [f for f in rows if f['rule']==rule and f['entity']==who]
    def remove(rule,who,kind=None):plan['obligations'][:]=[q for q in plan['obligations'] if not(q['rule']==rule and q['entity']==who and (kind is None or q['kind']==kind))]
    def add(rule,who,kind,units,why,details):
        if not any(q['id']==who and q['kind']==kind for q in plan['entities']):plan['entities'].append(dict(id=who,kind=kind,on=set(units),why=why,source='exact-native-actor-world'))
        remove(rule,who,kind);gaps=list(registry.gaps.get(rule,[]))
        if rule not in registry.by_id:gaps.append('NO CHECKER: exact native actor rule absent')
        plan['obligations'].append(dict(id=f'{rule} @ {kind}:{who}',rule=rule,entity=who,kind=kind,unit='sample',units=set(units),required=len(units),applies='exact native half-open actor-state measurement',reason=why,picture=False,gaps=gaps,role='movement',artifact=tid,stamp=registry.stamp(rule),native_actor_scope=details))
    def accept(rule,who,fs):answers[rule,who]=dict(original_keys=[f['key'] for f in fs]);consume.update({f['key']:f for f in fs})
    f=exact('ACT-00',tid)
    full=len(f)==1 and measured(f[0],ticks,n)
    for kind,roster in (('character',expected['actors']),('prop',expected['props']),('environment',expected['world'])):
        for who in roster:
            w=exact('WREC-ACT',who)
            if kind in ('character','prop'):
                add('ACT-00',who,kind,ticks,'exact current independently source-bound native track roster',dict(range=[0,n],kind=kind))
                if full and len(w)==1 and measured(w[0],ticks,n):accept('ACT-00',who,[*f,*w])
            add('WREC-ACT',who,kind,ticks,'exact current actor/world track including terminal',dict(range=[0,n],kind=kind))
            if full and len(w)==1 and measured(w[0],ticks,n):accept('WREC-ACT',who,[*f,*w])
    # Full ACT00 artifact lineage is also explicit, never silently discarded
    # if the roster is empty or failed. Its half-open range excludes N.
    add('ACT-00',tid,'asset',ticks,'exact current actor-state artifact replay',dict(range=[0,n],kind='artifact'))
    if full:accept('ACT-00',tid,f)
    for who,ranges in expected['calm'].items():
        raw=exact('ACT-02',who);complete=bool(ranges)
        for a,b in ranges:
            w=f'native-calm/{who}/{a}-{b}';want=set(range(a,b));add('ACT-02',w,'physical-state',want,'measured calm attention and breathing proxy only, not subjective awareness or actual physiology',dict(actor=who,range=[a,b]))
            hits=[f for f in raw if measured(f,want,n)]
            if len(hits)==1:accept('ACT-02',w,hits)
            else:complete=False
        if complete and len(raw)==len(ranges) and all(f['verdict']=='PASS' for f in raw):
            # Whole-actor (also the physical-state alias) was not the ACT02
            # actual measured calm interval. Keep other state/performance rules.
            remove('ACT-02',who,'character');remove('ACT-02',who+'/physical-state','physical-state')
    for (eid,who),q in expected['reactions'].items():
        w=f'native-response/{eid}/{who}';want=q['units'];add('ACT-03',w,'reaction',want,'exact named source event/actor and observed body response only',q['scope'])
        hits=[f for f in exact('ACT-03',who) if f.get('reaction_scope')==q['scope']]
        if len(hits)==1 and measured(hits[0],want,n):accept('ACT-03',w,hits)
    # Do not infer ACT04/05/06 or perception/visual proof from absence of
    # a fault. Actual open global state/visibility records still owed.
    for rule in ('WREC-ACTV','ACT-VIS'):
        if exact(rule,tid):add(rule,tid,'asset',ticks,'independent actor performance or visibility remains owed; no pixel or perception inference',dict(kind='artifact',range=[0,n]))
    return plan,answers,consume

def reviewed_projection(m,plan,registry,tid,actor_rows,findings,answers,consume):
    """Only after actual independently signed exact actor-art judgments.
    Duplicate delegated rows are not MET; original successor judgments are
    represented by their exact reviewed scope IDs, final pixels never inferred.
    """
    import gateset as GS
    from world import actor_review_handoff as AH,actor_performance as AP
    try:
        delegated=[f for f in actor_rows if f['rule'] in ('ACT-VIS','WREC-ACTV') and f['verdict']=='NOT APPLICABLE']
        if len(delegated)!=2:return
        review=AH.reviewed(m,tid);a=m.d['artifacts'][tid];live=GS.witness_rows(m,tid,a['version'],a['fp'],'actor-art',AP.RULES)
        raw=[{k:v for k,v in f.items() if k not in ('gate','not_run')} for f in findings if f.get('gate')=='actor-art' and not f.get('not_run') and f.get('evidence',{}).get('artifact')==tid]
        if not live or live!=raw:return
        measured=[f for f in live if f['rule']=='ACT-ART01' and f['verdict']=='PASS']
        if len(measured)!=1:return
        # Do not settle the duplicate's semantic scope. The actual separately
        # signed reviewer scope replaces only duplicate artifact/actor intent;
        # final frame visibility and actual visual appearance remain owed.
        actors={f['entity'] for f in review}
        revised=dict(plan,entities=list(plan['entities']),obligations=list(plan['obligations']));new_answers={};new_consume={}
        revised['obligations'][:]=[o for o in plan['obligations'] if not (o.get('native_actor_scope') and o['entity']==tid and o['rule'] in ('ACT-VIS','WREC-ACTV') or o['rule']=='WREC-ACTV' and (o['entity'] in actors and o['kind']=='character' or o['kind']=='narrative-state' and o['entity'] in {w+'/narrative-state' for w in actors}))]
        new_consume.update({f['key']:f for f in delegated})
        for f in [*measured,*review]:
            k=f['rule'];sc=f.get('acting_scope');who='native-acting-review/'+sc['id'] if sc else tid;unit=sc['id'] if sc else tid
            kind='asset';details={'scope':sc,'authority':'pre-art independent actor performance only'} if sc else {'scope':'complete current actor-art inventory'}
            if not any(e['id']==who and e['kind']==kind for e in revised['entities']):revised['entities'].append(dict(id=who,kind=kind,on=set(),why='exact independent pre-art actor-art scope',source='native-actor-world'))
            revised['obligations'].append(dict(id=f'{k} @ {kind}:{who}',rule=k,entity=who,kind=kind,unit='acting-scope',units={unit},required=1,applies='exact independent pre-art actor-art review',reason='actual current signed review only, final rendered appearance separately owed',picture=False,gaps=list(registry.gaps.get(k,[])),role='movement',artifact=tid,stamp=registry.stamp(k),native_actor_scope=details))
            new_answers[k,who]=dict(original_keys=[f['key']],reviewed=bool(sc));new_consume[f['key']]=f
        plan.update(revised);answers.update(new_answers);consume.update(new_consume)
    except (ValueError,TypeError,AttributeError,KeyError,OSError):return


def current(m,project,pack,plan,registry,policy,findings):
    import gateset as GS
    from manifest import Manifest
    from finish import production_cels as PC
    try:
        need(m.source_ok(),'current source grant absent');A=m.d['artifacts'];F=pack['files'];held=pack['artifacts'];mid=held['movement'];pid=held['plan']
        hits=[]
        for st in project.get('stages',[]):
            outputs=st.get('makes',[])
            if len(outputs)!=1 or outputs[0].get('kind')!='actor-state-tracks' or st.get('diagnostic'):continue
            o=outputs[0];out=Path(o['path']);cmd=['{py}','world/track_worker.py','--inputs','{inputs}','--mode','actors','--output','{stage}/'+out.parent.as_posix()]
            if st.get('run')==cmd and out.name=='actor-state-tracks.json' and o['id'] in A:hits.append((st,o))
        need(len(hits)==1,'exact closed actor-state worker required');st,o=hits[0];tid=o['id'];a=A[tid];need(a['kind']=='actor-state-tracks' and not a['draft'] and not F[tid]['stale'],'current non-draft native actor track required')
        refs={p['id'] for p in a['parents']};need(set(st['inputs'])=={i for i in refs if A[i]['kind']!='code'} and {mid,pid}<=refs and set(st.get('guard_inputs',[]))=={r['id'] for r in a.get('guard_parents',[]) if A[r['id']]['kind']!='code'},'exact actor track selected or guard roles differ')
        relative=Path(a['path']);want=Path(o['path'])
        if relative.parts[:2]==('.store',st['id']) and relative.parts[3:]==want.parts:
            from studio import lineage
            need(lineage.proven(m,tid,st),'immutable actor track receipt absent')
        else:need(relative.parts==want.parts and m.file(tid).resolve()==(m.root/want).resolve(),'wrong actor track output path')
        c=GS.Ctx(Path(__file__).resolve().parents[1],project,m.file(tid),m=m,id=tid);live,R=WG.snapshot(c);a=R[tid][0]
        mi,M=WG.one(live,R,a,('motion',),'motion-3');si,S=WG.one(live,R,a,('stage',),'stage-1');pi,P=WG.one(live,R,a,('plan-2',),'plan-2');bi,B=WG.one(live,R,a,('actor-state-plan',),ACT.INPUT);vi=WG.one(live,R,a,('actor-visibility',),ACT.VIS,True)
        need(mi==mid and pi==pid and PC.same(M,pack['movement']) and PC.same(P,pack['plan']) and all(not R[i][0]['draft'] for i in [mi,si,pi,bi,*([vi[0]] if vi else [])]),'foreign current source/native actor state')
        need(WG.source_actor_presence(live,R,tid,pi,P,S,M,B,MotionClock.from_motion(M)),'actor source lifecycle not independently rederived')
        rv=policy['gates'].get(WG.ACT_KIND,{}).get('actors');route=GS.routed(WG.ACT_KIND,'actors');need(rv==WG.RULES and route and route[0] is WG.actors,'actual actor checker route absent')
        rows=GS.witness_rows(live,tid,a['version'],a['fp'],'actors',rv);need(rows and rows==[{k:v for k,v in q.items() if k not in ('gate','not_run')} for q in findings if q.get('gate')=='actors' and not q.get('not_run') and q.get('evidence',{}).get('artifact')==tid],'fresh complete actor witness absent')
        T=WG.read(m.file(tid));ans=projection(plan,registry,scopes(P,S,M,B,T,vi[1] if vi else None),tid,rows);reviewed_projection(live,ans[0],registry,tid,rows,findings,ans[1],ans[2]);fresh=Manifest(m.path,project=m.project,trust=m.trust);need(fresh.d==m.d and fresh.source_ok(),'actor track source changed during coverage replay');return ans
    except (Exception,SystemExit):return plan,{},{}
