"""Compile independently authored unknown world facts + source continuity to
the existing native world-directives-1 compiler. No model or new physics.

Source told action/attention/lifecycle are not replaceable by author hints.
Condition, idle intent outside told waits, measured attention fallback and
breathing expectation need explicit independent authoring. That authoring
does not authorize a provider or prove living motion; ACT checks native
samples across all cuts (including unframed actors) and may block the result.
"""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from plan import continuity_obligations as CO,schema as X
from world import plan_world as PW,actor_state as ACT,continuity_channels as CHANNELS
from motion import stage as ST,source_transition as TRANSITION
from grey3d.motion3_clock import MotionClock,exact_index,rational
FORMAT='continuity-authoring-1';OUTPUT='continuity-world-compile-1'
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def pin(raw,h,label):return PW.pin(raw,h,label)
def digest(b):return PW.raw_sha(b)
def assert_pose(M,who,k,present):
    life=[r for r in M['presence'].get(who,[]) if r['i'][0]<=k<=r['i'][1]]
    need(len(life)==1 and (life[0]['state']=='present')==present and (who in M['samples'][k]['actors'])==present,'native lifecycle differs from source ledger '+who)
def fallback(d,who,cast,props,source_states,k):
    att=d.get('fallback_attention')
    if not isinstance(att,dict):return None
    kind=att.get('kind')
    if kind=='actor':
        target=att.get('actor');need(set(att)=={'kind','actor'} and target in cast and target!=who,'invalid authored fallback attention actor')
        if not source_states['people'][target]['present']:return None
    elif kind=='prop':need(set(att)=={'kind','prop'} and att.get('prop') in props,'invalid authored fallback attention prop')
    elif kind=='point':need(set(att)=={'kind','point_m'} and ST.vec(att.get('point_m'),3),'invalid authored fallback attention point')
    elif kind=='none':need(set(att)=={'kind','reason'} and PW.text(att.get('reason')),'invalid authored no-attention reason')
    else:raise Refused('unsupported fallback attention kind')
    return copy.deepcopy(att)

def compile(plan_bytes,stage_bytes,motion_bytes,ledger_bytes,author_bytes,pins,*,material_verifier=None,diagnostic=False):
    need(set(pins)=={'plan','stage','motion','ledger','author'},'exact independently pinned input universe required')
    P,S,M,L,U=[pin(b,pins[k],k) for b,k in zip((plan_bytes,stage_bytes,motion_bytes,ledger_bytes,author_bytes),('plan','stage','motion','ledger','author'))]
    need(CO.verify(P,ledger_bytes),'source ledger independent replay failed')
    need(S.get('format')==ST.FORMAT and S['source']['plan_sha256']==P['plan_sha256'],'stage source differs')
    need(M.get('format')=='motion-3' and M['parents']['stage']==digest(json.dumps(S,sort_keys=True,separators=(',',':'),allow_nan=False).encode()),'motion/stage binding differs')
    clock=MotionClock.from_motion(M);sc=ST.clock(S);need((clock.hz,clock.samples_n)==(sc.hz,sc.samples_n),'native clock differs')
    per=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'source-to-native clock')
    end=clock.terminal_i;need(P['timing']['frames']*per==end,'source/native duration differs')
    clock.require_ticks(M['samples'])
    transition_scope=TRANSITION.scope(P,S,M)
    need(U.get('format')==FORMAT and set(U)=={'format','plan_sha256','stage_sha256','ledger_sha256','actors','props','air'},'invalid exact authoring envelope')
    need((U['plan_sha256'],U['stage_sha256'],U['ledger_sha256'])==(pins['plan'],pins['stage'],pins['ledger']),'stale authoring for plan/stage/ledger')
    C=set(L['actors']);Q=set(L['props']);need(C==set(M['skeletons'])==set(M['presence'])=={r['id'] for r in S['people']},'foreign/missing native actor')
    need(Q=={r['id'] for r in S['things']}==set(P['opening']['things']),'foreign/missing native prop')
    need(type(U['actors']) is dict and set(U['actors'])<=C and type(U['props']) is dict and set(U['props'])<=Q,'foreign authoring actor or prop')
    V=X.View(P);tim=V.T;states=[];current=P['opening'];j=0
    for k in range(end+1):
        while j<len(V.order) and tim[V.order[j]]['effect']*per<=k:current=V.after[V.order[j]];j+=1
        states.append(current)
    active={a:[[] for _ in range(end+1)] for a in C}
    for a in P['actions']:
        if a['actor'] in active:
            lo,hi=[f*per for f in tim[a['id']]['f']]
            for k in range(lo,hi+(hi==end)):active[a['actor']][k].append(a)
    unresolved=[];provenance={};actor_rows={};channel_cache={}
    def hold(w,k,why):unresolved.append(dict(actor=w,i=k,why=why))
    for who in sorted(C):
        authors=PW.intervals(U['actors'].get(who,[]),clock,'author '+who)
        # Each interval remains an explicit author's assertion, not source.
        for d in U['actors'].get(who,[]):
            need(set(d)<={'i','condition','breathing','source','fallback_attention','idle_intent','still_reason','action_choice'},'unknown actor author field')
            need(d.get('condition') in ACT.CONDITIONS and type(d.get('breathing')) is bool and PW.text(d.get('source')),'invalid independent actor authoring')
        rows=L['actors'][who];li=0;vals=[];prov=[]
        for k in range(end+1):
            f=min(k//per,V.N-1)
            while rows[li]['f'][1]<=f:li+=1
            l=rows[li];p=states[k]['people'][who];d=authors[k];present=p['present'];assert_pose(M,who,k,present)
            if k<end:need(l['present']==present and l['state']==p,'source continuity ledger state mismatch')
            if not present:
                need(d is None,'author directive for absent actor');vals.append(None);prov.append(None);continue
            if d is None:hold(who,k,'missing authored condition/breathing/unknown intent evidence');vals.append(None);prov.append(None);continue
            need(p['conscious']==(d['condition'] not in ('dead','unconscious')),'authored condition contradicts source consciousness')
            if p['conscious'] and d['breathing'] is not True:
                hold(who,k,'conscious actor requires breathing/physical stillness evidence');vals.append(None);prov.append(None);continue
            aa=active[who][k];choose=[a for a in aa if a['verb'] not in ('wait','breathe')] or aa
            composition=None
            if len(choose)>1:
                key=tuple(sorted(a['id'] for a in choose))
                if key not in channel_cache:channel_cache[key]=CHANNELS.compatible(choose,S,M,clock=clock)
                composition=channel_cache[key]
                if not composition:
                    hold(who,k,'overlapping source actions lack compatible native channel proof; authored priority alone cannot establish both actions');vals.append(None);prov.append(None);continue
                # A compatible pair is inferred from exact independent native
                # measurements, not from a producer preference. An authored
                # conflicting priority cannot override the measured pair.
                if composition and (d.get('action_choice') not in (None,composition['primary']) or p.get('attention')!=composition['channels'][0]['target']):
                    hold(who,k,'source attention/priority contradicts independently measured compatible channels');vals.append(None);prov.append(None);continue
                primary=composition['primary'] if composition else d.get('action_choice')
                chosen=[a for a in choose if a['id']==primary]
                if len(chosen)!=1:hold(who,k,'overlapping source actions require exact authored priority');vals.append(None);prov.append(None);continue
                a=chosen[0]
            else:a=choose[0] if choose else None
            target=p.get('attention')
            if target in C:
                if not states[k]['people'][target]['present']:
                    hold(who,k,'source attention target departed; explicit retarget/last-known location needed');vals.append(None);prov.append(None);continue
                attention=dict(kind='actor',actor=target);att_prov='SOURCE_ATTENTION_NOT_MEASURED_GAZE'
            elif target in Q:
                attention=dict(kind='prop',prop=target);att_prov='SOURCE_ATTENTION_REQUIRES_NATIVE_PROP_TARGET'
            elif target is not None:
                hold(who,k,'source attention target lacks supported actor/prop metric binding');vals.append(None);prov.append(None);continue
            else:
                attention=fallback(d,who,C,Q,states[k],k);att_prov='INDEPENDENT_AUTHOR_FALLBACK_NOT_SOURCE'
                if attention is None or p['conscious'] and attention['kind']=='none':
                    hold(who,k,'no explicit spatial attention for conscious/unknown state');vals.append(None);prov.append(None);continue
            if a:
                if a['role']!='told':
                    # A designed response/connection can be staged, but the
                    # source did not establish this act. Preserve provenance.
                    intent=f"{a['role']} action {a['verb']} ({a['id']}); physical review required"
                else:intent=f"source action {a['verb']} ({a['id']})"+(f" toward {a['target']}" if a['target'] else '')
                reason='explicit source wait; individual native living idle required' if a['role']=='told' and a['verb']=='wait' else 'action may include still interval; actual native physiology/action must be checked'
                intent_prov='SOURCE_ACTION' if a['role']=='told' else 'DESIGNED_ACTION_REVIEW'
            else:
                if not PW.text(d.get('idle_intent')) or not PW.text(d.get('still_reason')):
                    hold(who,k,'no source activity in interval; independently authored individual idle intent and still reason required');vals.append(None);prov.append(None);continue
                intent=d['idle_intent'];reason=d['still_reason'];intent_prov='INDEPENDENT_AUTHOR_NOT_SOURCE'
            src=f"source-ledger {pins['ledger']}; author {pins['author']}; {d['source']}"
            row=dict(condition=d['condition'],intent=intent,attention=attention,breathing=d['breathing'],still_reason=reason,source=src)
            if len(choose)>1:row['action_choice']=a['id']
            vals.append(row)
            proof=dict(intent_authority=intent_prov,attention_authority=att_prov,source_action=a['id'] if a else None,source_quote=a['prov'] if a else None,author_source=d['source'])
            if composition:
                proof['source_channels']=composition['channels'];proof['native_composition']=composition['measurement']
            prov.append(proof)
        actor_rows[who]=PW.piecewise(vals);provenance[who]=PW.piecewise(prov)
    # Compress adjacent identical holds without deleting any native tick.
    groups={}
    for r in unresolved:groups.setdefault((r['actor'],r['why']),[]).append(r['i'])
    holds=[]
    for (a,why),ks in groups.items():
        start=last=ks[0]
        for k in ks[1:]:
            if k!=last+1:holds.append(dict(actor=a,i=[start,last],why=why));start=k
            last=k
        holds.append(dict(actor=a,i=[start,last],why=why))
    D=dict(format=PW.FORMAT,plan_sha256=pins['plan'],stage_sha256=pins['stage'],actors=actor_rows,props=copy.deepcopy(U['props']),air=copy.deepcopy(U['air']))
    dr=PW.canon(D);world=PW.compile_world(plan_bytes,stage_bytes,dr,dict(plan=pins['plan'],stage=pins['stage'],directives=digest(dr),motion=pins['motion']),motion_bytes=motion_bytes,material_verifier=material_verifier,diagnostic=diagnostic)
    return dict(format=OUTPUT,authority='DERIVED_NATIVE_DIRECTIVE_REQUIREMENTS_ONLY',production_eligible=False,production_blocking=True,inputs=copy.deepcopy(pins),directives=D,directives_sha256=digest(dr),actor_provenance=provenance,source_transition_scope=transition_scope,source_continuity=copy.deepcopy(L['reactions']),explicit_causal_reactions=copy.deepcopy(L['explicit_causal_reactions']),source_population=copy.deepcopy(L['population']),source_population_group_actions=copy.deepcopy(L['group_actions']),holds=holds,world=world,
        status='BLOCKED' if holds or world['status']=='BLOCKED' else 'NEEDS REVIEW',limitations=['authoring assertions not automatically source facts or verified measurements','native state review does not certify facial or actual breathing pixels','no actor removed because of framing; unsupported source/authoring/physical state remains blocked'])
def verify(plan_bytes,stage_bytes,motion_bytes,ledger_bytes,author_bytes,pins,output,**kw):
    need(PW.canon(compile(plan_bytes,stage_bytes,motion_bytes,ledger_bytes,author_bytes,pins,**kw))==output,'native continuity output differs from independent replay')
    return True

def prepare_registered(m,root,project,*,plan,stage,motion,ledger,author,diagnostic=False,material_verifier=None):
    """Exact registered input adapter; deliberately no artifact registration,
    media execution or automatic source/proof signature.
    """
    from assets import design_jobs as DJ,pack_gate as PG
    from studio.manifest import Manifest
    from gateset import Ctx
    live=Manifest(m.path,project=m.project,trust=m.trust)
    need(live.d==m.d,'manifest changed before continuity compilation')
    ids=dict(plan=plan,stage=stage,motion=motion,ledger=ledger,author=author)
    need(len(ids)==len(set(ids.values())),'duplicate registered continuity role')
    kinds=dict(plan='plan-2',stage='stage',motion='motion',ledger='source-continuity',author='continuity-authoring')
    refs={};raw={};closure={};ctx=Ctx(root,project,live.path,m=live,id=None)
    for k,i in ids.items():
        ref,b=DJ.pin(live,i);need(ref['kind']==kinds[k],'wrong registered '+k+' kind')
        refs[k]=ref;raw[k]=b;closure.update(PG._closure(live,i,PG._declared(ctx)))
    def direct(id,want):need(set(want)<={r['id'] for r in live.d['artifacts'][id]['parents']},'missing exact selected dependency '+id)
    direct(stage,[plan]);direct(motion,[stage]);direct(ledger,[plan]);direct(author,[plan,stage,ledger])
    pins={k:r['sha256'] for k,r in refs.items()}
    d=compile(*(raw[k] for k in ('plan','stage','motion','ledger','author')),pins,material_verifier=material_verifier,diagnostic=diagnostic)
    again=Manifest(m.path,project=m.project,trust=m.trust);new={}
    for i in ids.values():new.update(PG._closure(again,i,PG._declared(ctx)))
    need(again.d==live.d and new==closure,'manifest/input changed during continuity compilation')
    d['registered']=refs
    return d
def verify_registered(m,root,project,output,**roles):
    need(PW.canon(prepare_registered(m,root,project,**roles))==output,'registered continuity differs from independent replay')
    return True
