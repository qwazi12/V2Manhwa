"""Typed source state obligations; no physical meaning invented from language.

Plan-2 already binds events and replay timing. This module preserves what its
reader agreed but the plan state machine/physical model cannot yet execute.
A source quote is an anchor, not proof of a metric force or a material state.
"""
import re,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from plan import schema as P,story
from world import actor_state as ACT,motion3_air as AIR,background_gate as G,background_plan as B
from grey3d.motion3_clock import MotionClock,rational,exact_index
from manifest import Manifest
RULES='source-state-effects-5';KIND='source-state-effects';FORMAT=KIND+'-1'
REGISTRY=[dict(id='SSE-0'+str(i),family='world',department='world',purpose=p,applies_to=a,checker='world/source_state_effects.py:gate',
        inputs=['story-source-1','plan-2','reading-1','motion','actor-state-tracks','air-tracks'],unit='source-obligation',
        tolerance='exact source spans, identities and native ticks; no inferred physical facts',tolerance_source='source reading and current registered native replay',severity='blocking',controls=[c],faults=[f])
    for i,p,a,c,f in [
        (1,'complete exact source event/relation inventory',['studio'],'source_state_effects:test_two_stories','source_state_effects:test_missing_event'),
        (2,'state identity, onset and continuing effects are distinct',['narrative-state','prop'],'source_state_effects:test_two_stories','source_state_effects:test_wrong_holding'),
        (3,'native ownership/contact and AIR cannot substitute unrelated state',['attachment','wind','prop'],'source_state_effects:test_native_grip','source_state_effects:test_wrong_native_owner'),
        (4,'missing physics, source ambiguity or causal evidence remains explicit HOLD',['reaction','environment','material'],'source_state_effects:test_weather','source_state_effects:test_weather')]]
REGISTRY.append(dict(id='SSE-05',family='world',department='world',purpose='current finite numeric source weather onset, cessation and outlet event evidence; preserves source physical hold',applies_to=['studio'],checker='world/source_state_effects.py:gate',inputs=['source-state-effects','precipitation-tracks','precipitation-exposure','story-source','story-reading','plan-2'],unit='source-obligation',tolerance='exact source event/clock, finite collector mass and actual exposure evidence; no empirical wetness proof',tolerance_source='registered source and current precipitation numeric replay',severity='blocking',controls=['source_weather_evidence:test_actual_source_candidate_binding'],faults=['source_weather_evidence:test_foreign_event_or_exposure']))
need=G.need
HOLD='HOLD'; PASS='MEASURED'; FAIL='FAIL'
# Lexical gap sentinels only: no semantic event or trajectory is inferred by them.
WATER=re.compile(r'\b(?:runoff|run-off|drips?|dripped|dripping|drain(?:s|ed|ing)?|puddles?|trickl(?:e|es|ed|ing)|water\s+(?:flow|flows|flowed|flowing|runs?|ran|running|drains?|drained|draining))\b',re.I)
PRECIP=re.compile(r'\b(?:rain(?:s|ed|ing)?|downpour|snow(?:s|ed|ing)?|precipitation)\b',re.I)
CESS=re.compile(r'\b(?:stop(?:s|ped|ping)?|ceas(?:e|es|ed|ing)|end(?:s|ed|ing)?|fad(?:e|es|ed|ing)|eas(?:e|es|ed|ing)|diminish(?:es|ed|ing)?|abate(?:s|d)?|clear(?:s|ed|ing)?|die(?:s|d)?\s+away|let(?:s)?\s+up|passed)\b',re.I)
FORCED=re.compile(r'\b(?:forc(?:e|ed|es|ing)|knock(?:s|ed|ing)?|rip(?:s|ped|ping)?|torn|tear(?:s|ing)?|wrench(?:es|ed|ing)?|dislodge(?:s|d)?|slip(?:s|ped|ping)?)\b',re.I)
GRIP=re.compile(r'\b(?:grip|grasp|hold|hand|fingers?|clutch|drop|let\s+go|release)\w*\b',re.I)

def same(a,b):return P.sha(a)==P.sha(b)
def ref(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def source_anchor(units,unit,quote,span=None):
    need(unit in units and isinstance(quote,str) and quote.strip(),'unknown source unit or empty quote')
    text=units[unit]['text']
    if span is not None:
        need(isinstance(span,list) and len(span)==2 and all(type(x) is int for x in span) and 0<=span[0]<span[1]<=len(text) and text[slice(*span)]==quote,'stale exact source span')
        return dict(unit=unit,quote=quote,span=span,ambiguous=False)
    matches=[m.span() for m in re.finditer(re.escape(quote),text)]
    need(bool(matches),'quote absent from exact source')
    return dict(unit=unit,quote=quote,span=list(matches[0]) if len(matches)==1 else None,ambiguous=len(matches)!=1,
                **({'candidates':[list(x) for x in matches]} if len(matches)!=1 else {}))

def event_map(src,plan,reading):
    need(src.get('format')=='story-source-1' and src['sha256']==P.sha(src['units']) and same(src,plan['source']),'registered source differs from plan')
    need(plan['format']=='plan-2' and plan['plan_sha256']==P.sha({k:v for k,v in plan.items() if k!='plan_sha256'}),'stale plan seal')
    only=plan['reader'];units=ACT.ids(src['units'],'source units')
    independent=False
    if reading is None and only['worker']=='offline-rules':reading=story.OfflineReader().read(src)
    if reading is not None:
        if reading.get('format')=='readings-compared-1':
            # Comparison file alone is not independently trusted; verify exact
            # reading content while withholding comparison authority.
            reading=reading.get('reading')
        need(isinstance(reading,dict) and reading.get('format')==story.READING,'wrong independent reading schema')
        issues=story.check_reading(reading,src);need(not issues,'independent reading source failure: '+str(issues)[:200])
        need(same(story.ledger(reading),only['events']) and same(reading.get('relations',[]),only.get('relations',[])),'plan reader events or state/cause relations differ from independent reading')
        independent=True
    events=ACT.ids(only['events'],'source events')
    action=ACT.ids(plan['actions'],'plan actions')
    told={}
    for a in action.values():
        if a['role']!='told':continue
        e=a['event'];need(e in events and e not in told,'told source event missing/duplicated')
        r=events[e]
        need(a['unit']==r['unit'] and a['actor']==r['actor'] and a['verb']==r['verb'] and a.get('target')==r.get('target') and a.get('recipient')==r.get('recipient'),'told action identity/target differs from source event')
        prov=a['prov'];need(prov['kind']=='source' and prov['unit']==r['unit'] and prov['quote']==r['quote'],'told action lost exact source quote')
        source_anchor(units,prov['unit'],prov['quote'],prov['span']);told[e]=a
    need(set(events)==set(told),'independent source event missing a told action')
    if independent:
        from plan import planner
        problems=planner.validate_source_effects(plan,reading)
        need(not problems,'independent typed source state/ownership/effects differ: '+str(problems)[:300])
    return units,events,told,independent

def compile_obligations(src,plan,reading=None):
    units,events,actions,independent=event_map(src,plan,reading)
    actors=ACT.ids(plan['characters'],'characters');props=ACT.ids(plan['props'],'props');places=ACT.ids(plan['places'],'places')
    surfaces={s['id']:s for p in places.values() for s in p['surfaces']};all_ids=set(actors)|set(props)|set(places)|set(surfaces)|{'world'}
    need(all(x['actor'] in all_ids and x.get('target') in all_ids|{None} for x in events.values()),'unknown source actor or target')
    clock=MotionClock(plan['timing']['hz'],plan['timing']['samples_n'])
    rows=[];lex=[]
    def add(field,entity,value,anchor,event=None,phase='transition',target=None,cause=None,why=None):
        need(entity in all_ids and target in all_ids|{None},'foreign state entity/target')
        a=actions.get(event);tim=plan['timing']['actions'][a['id']] if a else None
        start=0 if phase=='initial' else tim['effect'] if tim else None
        if phase=='continuing' and event and events[event]['already']:start=0
        r=dict(field=field,entity=entity,target=target,value=value,source=anchor,event=event,action=a['id'] if a else None,
            phase=phase,plan_window=tim['f'] if tim else None,effect_frame=tim['effect'] if tim else None,starts_at=start,
            until=None,cause=cause,compiler_hold=why)
        r['id']=P.sha(r);rows.append(r)
    # Exact source action identity retained even if plan verb effects=[].
    for eid,e in events.items():
        a=actions[eid];prov=a['prov'];anchor=source_anchor(units,prov['unit'],prov['quote'],prov['span'])
        verb=e['verb'];actor=e['actor'];target=e.get('target')
        phase='continuing' if e.get('already') else 'transition'
        if verb in ('open','close'):
            add('aperture',target if target else 'world','open' if verb=='open' else 'closed',anchor,eid,phase,target=target,why='native articulated aperture/hinge state and geometry not built')
        if verb in ('grip','hold','take','give','release','drop','put_down') and target in props:
            want=e.get('recipient') if verb=='give' else None if verb in ('release','drop','put_down') else actor
            add('prop_owner',target,want,anchor,eid,phase,target=target,
                why=('give recipient missing' if want is None else 'completed source handoff requires real recipient acquisition/load transfer/giver release; native offer is not proof') if verb=='give' else None)
        if verb=='give' and target in props:
            add('prop_transfer',target,e.get('recipient'),anchor,eid,phase,target=target,why='source completed handoff requires independent coupled two-person acquisition, load and release; no native offer substitution')
        if verb in ('offer','refuse') and target in props:
            prior=[x for x in events.values() if x['id']!=eid and x.get('target')==target and x['verb'] in ('give','take','release','drop','put_down','forced_release') and plan['timing']['actions'][actions[x['id']]['id']]['effect']<=plan['timing']['actions'][a['id']]['f'][0]]
            owners=[x for x in plan['reader'].get('initial_ownership',[]) if x.get('target')==target and x.get('authority')=='SOURCE_EXPLICIT']
            retained=owners[0]['actor'] if independent and len(owners)==1 and not prior else None
            if retained is not None:add('prop_owner',target,retained,anchor,eid,phase,target=target)
            else:add('prop_retention',target,'unresolved retained owner',anchor,eid,phase,target=target,why='offer/refusal is not transfer; prior owner requires independently grounded state')
            if verb=='refuse':add('prop_refusal',actor,'no_transfer',anchor,eid,phase,target=target,why='source refusal retains prior owner; native refusal gesture and intent not built')

        if verb in ('fall','land','slip') and actor in actors:
            # Support can be checked only for an explicitly named surface; a
            # slip does not necessarily mean both feet left the floor.
            add('support',actor,'absent' if verb=='fall' else 'contact',anchor,eid,phase,target=target,
                why='slip does not identify support loss' if verb=='slip' else 'landing surface unconfirmed' if verb=='land' and target not in surfaces else None)
        if verb in ('rain','snow') and actor=='world':
            add('precipitation','world',verb,anchor,eid,phase,why='native precipitation state/flux model absent')
        if verb=='rain_stop' and actor=='world':
            add('precipitation','world','off',anchor,eid,phase,target=target,
                why='exact source rain cessation, but native precipitation state/flux and onset proof not built; no wind-calm substitute')
        if verb=='runoff' and actor=='world':
            add('residual_water','world','continuing',anchor,eid,phase,target=target,
                why='exact source water movement, but residual fluid/material/support/flow model not built; no precipitation or wind substitute')
        if verb=='forced_release' and actor in actors:
            need(target in props,'typed forced-release source lacks exact registered prop target')
            add('forced_grip_loss',actor,'detachment',anchor,eid,phase,target=target,
                why='source forced grip loss requires independent holder/object/force/cause and native release response; not voluntary release')
        if verb=='calm' and actor=='world':
            # “Rain stopped” may have been classified as wind easing. Do not
            # accept the calm label as a source statement of wind.
            text=units[e['unit']]['text']
            if PRECIP.search(text):
                add('precipitation','world','cessation-unresolved',anchor,eid,phase,why='precipitation cessation is not wind calm; exact precipitation transition needs a source-grounded typed event')
            else:add('wind_state','world','calm',anchor,eid,phase,why='source calm lacks measured velocity threshold; exact authored wind contract required')
        if verb=='gust' and actor=='world':
            add('wind_state','world','gust',anchor,eid,phase,why='source gust alone does not specify velocity/onset magnitude')
        if verb=='break' and actor in props:add('condition',actor,'broken',anchor,eid,phase,why='native fractured geometry/lifecycle not built')
    # Independent source-agreement state/cause relations, not planner metadata.
    for r in plan['reader'].get('relations',[]):
        typ=r.get('type')
        if typ not in ('state','cause','order','negation','offscreen'):continue
        an=source_anchor(units,r['unit'],r['quote'],r.get('span'))
        ambiguous='source quote repeats; exact relation span unresolved' if an['ambiguous'] else None
        if typ=='cause':
            c,e=r['cause'],r['effect'];need(c in events and e in events and c!=e,'foreign/cyclic source cause')
            add('explicit_cause',events[e]['actor'],'caused',an,e,target=events[e].get('target'),cause={'event':c,'action':actions[c]['id'],'authority':'SOURCE_EXPLICIT'},why=ambiguous or 'physical cause/force witness required; chronology alone is not causation')
            continue
        if typ=='order':
            first,second=r['first'],r['second'];need(first in events and second in events and first!=second,'source order names foreign/identical event')
            add('explicit_order',events[second]['actor'],r['relation'],an,second,target=events[second].get('target'),cause={'first':first,'second':second,'authority':'SOURCE_EXPLICIT'},why=ambiguous or 'exact source order retained; independent native ordering and action coverage required')
            continue
        if typ=='negation':
            who=r.get('actor') or 'world';need(who in all_ids,'foreign negation subject')
            add('negation',who,r['verb'],an,phase='continuing',why=ambiguous or 'native absence event not proved from a held frame');continue
        who=r['of'];need(who in all_ids,'foreign state entity')
        at=r['when'];need(at=='start' or at in events,'state onset event missing')
        eid=None if at=='start' else at;phase='initial' if at=='start' else 'transition'
        if typ=='offscreen':
            add('offscreen_state',who,r['value'],an,eid,phase,why=ambiguous or 'offscreen assertion needs separate world presence and visibility proof');continue
        about=r['about'];value=r['value'];field='state_'+about;target=None;why=ambiguous
        if about=='holding':
            # State value must name exactly one already registered object; no
            # nearest-noun/last mentioned guess. Holding nothing is separate.
            candidates=[p for p,x in props.items() if value==p or value.casefold()==x['name'].casefold()]
            if len(candidates)==1 and who in actors:
                target=candidates[0];field='prop_owner';value=who
            else:why=why or 'holding state has no uniquely identified object'
        elif about=='posture' and who in actors:
            field='posture';value='seated' if value=='sitting' else value;why=why or (None if value in ACT.POSTURES else 'unsupported source posture word')
        elif about=='place':
            candidates=[i for i,x in (places|surfaces).items() if value==i or value.casefold()==x.get('name','').casefold()]
            if len(candidates)==1:target=candidates[0]
            why=why or 'place state is not a metric support/contact claim'
        else:why=why or 'source state not represented in native world'
        add(field,target if field=='prop_owner' else who,value,an,eid,phase,target,why=why)
    # Source-backed initial/ongoing weather facts do not declare a transition.
    for fact in plan['world'].get('facts',[]):
        if fact.get('what')!='weather' or fact.get('prov',{}).get('kind')!='source':continue
        pr=fact['prov'];an=source_anchor(units,pr['unit'],pr['quote'],pr['span'])
        add('weather_fact','world',fact['value'],an,phase='initial',why='source weather description, not a measured precipitation/wind field or onset')
    # Explicit inferred cause edges stay distinguishable; not marked source.
    explicit={(x['cause']['action'],x['action']) for x in rows if x['field']=='explicit_cause'}
    for a in plan['actions']:
        if a.get('because_of') and (a['because_of'],a['id']) not in explicit:
            need(a['because_of'] in {x['id'] for x in plan['actions']},'inferred cause points to foreign action')
            parent=next(x for x in plan['actions'] if x['id']==a['because_of'])
            pr=a['prov'] if a['event'] in events else parent['prov']
            if pr.get('kind')=='source':
                an=source_anchor(units,pr['unit'],pr['quote'],pr['span'])
                add('inferred_cause',a['actor'],'candidate',an,a['event'] if a['event'] in events else None,target=a.get('target'),cause={'action':a['because_of'],'effect_action':a['id'],'authority':'INFERRED'},why='inferred cause is not independent source fact or force proof')
    # Source lexical sentinels prevent unsupported semantics disappearing from
    # the reader's vocabulary. They never assert what happened or who caused it.
    excluded={r['unit'] for r in src['excluded']}
    for uid,u in units.items():
        if uid in excluded:continue
        t=u['text']
        for match in WATER.finditer(t):lex.append(('residual_water',uid,match,'source water/runoff motion needs a separately sourced material/state obligation; no precipitation or wind proxy'))
        if PRECIP.search(t):
            for match in CESS.finditer(t):lex.append(('precipitation_cessation',uid,match,'co-occurring stop/precipitation words require relation review; no weather substitution'))
        if GRIP.search(t):
            for match in FORCED.finditer(t):lex.append(('forced_grip_loss',uid,match,'co-occurring force/grip words require exact holder/object and physical causal evidence'))
    for field,uid,m,why in lex:
        # Exact typed source obligation takes precedence only if its own
        # source quote span covers this exact lexical hit. Related words
        # elsewhere remain unresolved, not silently treated as one assertion.
        covered=any((q['field']==field or field=='precipitation_cessation' and q['field']=='precipitation' and q['value']=='off') and q['event'] is not None and q['source']['unit']==uid and not q['source']['ambiguous'] and
                    q['source']['span'][0]<=m.start() and m.end()<=q['source']['span'][1] for q in rows)
        if not covered:add(field,'world','unclassified',source_anchor(units,uid,m.group(),list(m.span())),phase='unresolved',why=why)
    # A state is carried only to next known same property, not proof of the
    # entire physical duration. Initial assertions are judged at the first tick.
    view=P.View(plan)
    for r in rows:
        r['plan_conflict']=None
        if r['starts_at'] is not None and r['field']=='prop_owner':
            at=r['starts_at'];st=plan['opening'] if at==0 else view.state_at(at)
            got=st['things'][r['entity']].get('held_by')
            if got!=r['value']:r['plan_conflict']='semantic plan state contradicts source owner at frame '+str(at)
        if r['field']=='explicit_cause':
            cause=plan['timing']['actions'][r['cause']['action']]['effect']
            if cause>r['effect_frame']:r['plan_conflict']='source cause is scheduled after its effect'
        if r['starts_at'] is not None and r['phase']!='initial':
            following=[x['starts_at'] for x in rows if x['field']==r['field'] and x['entity']==r['entity'] and x['starts_at'] is not None and x['starts_at']>r['starts_at']]
            r['until']=min(following) if following else clock.terminal_i+1
        elif r['phase']=='initial':r['until']=1
        r['id']=P.sha({k:v for k,v in r.items() if k!='id'})
    need(len({r['id'] for r in rows})==len(rows),'duplicate source obligation')
    return dict(format='source-state-obligations-1',version=RULES,source_sha256=src['sha256'],plan_sha256=plan['plan_sha256'],
        source_reading_bound=independent,plan_samples_n=clock.samples_n,obligations=rows,
        status='NEEDS REVIEW',production_eligible=False)

def native_check(src,plan,compiled,S=None,M=None,AP=None,AT=None,AR=None,AS=None,AA=None,V=None):
    complete=all(x is not None for x in (S,M,AP,AT,AR,AS,AA))
    need(complete or all(x is None for x in (S,M,AP,AT,AR,AS,AA)),'partial native world binding; no partial credit')
    prop={};actors={};surfaces={};contacts=[]
    if complete:
        cl=MotionClock.from_motion(M);per=exact_index(cl.hz/rational(plan['timing']['hz'],positive=True),'native per plan frame')
        need(S.get('format')=='stage-1' and S.get('samples_n')==cl.samples_n and rational(S.get('hz'),positive=True)==cl.hz,'incomplete native metric stage clock')
        need((cl.samples_n-1)==(compiled['plan_samples_n']-1)*per and M.get('parents',{}).get('stage')==ACT.digest(S) and S.get('source',{}).get('plan_sha256')==plan['plan_sha256'],'native stage/story/clock mismatch')
        need(set(ACT.ids(S['things'],'stage props'))==set(ACT.ids(plan['props'],'story props'))==set(ACT.ids(AP['props'],'state props')),'native prop roster differs')
        need(set(ACT.ids(S['people'],'stage actors'))==set(ACT.ids(plan['characters'],'story actors'))==set(ACT.ids(AP['cast'],'state cast')),'native cast differs')
        af=ACT.check(M,AP,AT,V);need(not any(f['verdict']=='FAIL' for f in af) and any(f['rule']=='ACT-00' and f['verdict']=='PASS' for f in af),'native actor track replay failed')
        air=ACT.ids(AR['entities'],'air roster');spec=ACT.ids(AS['entities'],'air spec')
        need(set(air)==set(spec) and all(all(air[k].get(x)==spec[k].get(x) for x in ('kind','mode','anchor')) for k in air),'independent AIR identities differ')
        aq=AIR.check(M,AS,AA);need(not any(f['verdict']=='FAIL' for f in aq) and {f['entity'] for f in aq if f['rule']=='AIR3-03' and f['verdict']=='PASS'}==set(air),'native AIR track replay failed')
        prop=ACT.ids(AT['props'],'native prop state');actors=ACT.ids(AT['tracks'],'native actor state');surfaces=ACT.ids(M['surfaces'],'native surfaces');contacts=list(ACT.ids(M['contacts'],'native contacts').values())
        objects=ACT.ids(M['objects'],'native objects')
        for c in contacts:
            need(isinstance(c.get('i'),dict),'native contact clock missing')
            ACT.span(cl,c['i']['hold'],'native contact hold')
            for e in (c['a'],c['b']):
                need(isinstance(e,dict) and ('actor' in e)!=('object' in e),'native contact endpoint invalid')
                if 'object' in e:need(e['object'] in objects and e.get('surface') in surfaces and surfaces[e['surface']]['object']==e['object'],'native contact has stale object/surface')
                else:need(e['actor'] in actors,'native contact has foreign actor')
    findings=[]
    for r in compiled['obligations']:
        why=r['compiler_hold'];k=r['starts_at'];state=HOLD;scope=None
        if r.get('plan_conflict') and not r['source']['ambiguous']:
            findings.append(dict(id=r['id'],status=FAIL,detail=r['plan_conflict'],native_scope=None));continue
        if not why and not compiled['source_reading_bound']:why='independent current reader relation evidence unavailable'
        if not why and not complete:why='native motion/actor/air evidence not supplied'
        if not why and k is None:why='source state timing unresolved'
        if not why and r['source']['ambiguous']:why='source relation exact occurrence unresolved'
        if not why:
            i=k*per
            # Initial state is just frame0. Event effects checked at the actual
            # native effect tick; sustained post-state separately follows until
            # the next known same property, excluding terminal phantom frames.
            end=min(cl.samples_n,(r['until'] or (k+1))*per) if r['phase']!='initial' else 1
            if r['until']==compiled['plan_samples_n']:end=cl.samples_n
            scope=[i,max(i+1,end)]
            if r['field']=='prop_owner':
                p=prop[r['entity']];expected=r['value']
                # Native state AND actual simultaneous grip owner. Do not infer
                # an unmeasured hand contact from semantic ownership.
                bad=[];unknown=[]
                for j in range(*scope):
                    s=p['samples'][j]['state'];holder=s['owner']
                    active=[]
                    for c in contacts:
                        if c['mode']!='grip' or not c['i']['hold'][0]<=j<=c['i']['hold'][1]:continue
                        for a,b in ((c['a'],c['b']),(c['b'],c['a'])):
                            if b.get('object')==r['entity'] and a.get('actor'):active.append(a)
                    if holder!=expected or (expected is None and active):bad.append(j)
                    elif expected is not None:
                        side=(s.get('attachment') or {}).get('joint','')[:1]
                        if not any(a['actor']==expected and a.get('part')==side+'hand' and a.get('patch')==side+'palm' for a in active):bad.append(j)
                        elif len(active)>1:unknown.append(j)
                state=FAIL if bad else HOLD if unknown else PASS
                why=('native prop owner/actual grip contradicts source at '+str(bad[:10])) if bad else 'shared-grip load/role unproved' if unknown else 'exact native owner and named palm grip ledger'
            elif r['field']=='posture':
                tr=actors[r['entity']]
                row=tr['samples'][i];got=(row.get('state') or {}).get('posture')
                state=HOLD if got is None else FAIL if got!=r['value'] else HOLD
                why='actor posture state contradicts source' if state==FAIL else 'native state is metadata; geometric source posture observation required'
                if r['value']=='seated':
                    spec=(S.get('supported_posture') or {}).get('spec',{})
                    actual=[c for c in contacts if c['mode']=='rest' and c['i']['hold'][0]<=i<=c['i']['hold'][1] and any(a.get('actor')==r['entity'] and a.get('patch')=='seat_bottom' and b.get('surface')==spec.get('seat_surface') for a,b in ((c['a'],c['b']),(c['b'],c['a'])))]
                    if spec.get('actor')==r['entity'] and not actual:state=FAIL;why='source seated state lacks exact native chair bearing contact'
                    elif actual and got=='seated':why='source seated posture matches declared native seat contact roster; independent geometry/source calibration still required'

            elif r['field']=='support':
                # Source landing state is causal support, not just a planted
                # proxy. Direct native contact roster contradictions are measurable.
                active=[c for c in contacts if c['mode'] in ('plant','rest') and c['i']['hold'][0]<=i<=c['i']['hold'][1] and any(x.get('actor')==r['entity'] for x in (c['a'],c['b']))]
                if r['value']=='absent' and active:state=FAIL;why='source fall effect still has a claimed load-bearing support'
                elif r['value']=='contact' and not any(x.get('surface')==r['target'] for c in active for x in (c['a'],c['b'])):state=FAIL;why='source named landing has no corresponding native support contact'
                else:why='actual force/load and surface contact not independently proved';state=HOLD
            else:why='no native state evaluator for this source obligation'
        findings.append(dict(id=r['id'],status=state,detail=why,native_scope=scope))
    return findings

def derive(c):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);records=G.closure(m,c.id,G.declared_paths(c));a=records[c.id][1]
    need(a['kind']==KIND and a.get('draft') is True and records[c.id][0]==Path(c.file).resolve(),'wrong diagnostic source effect artifact')
    need(all(c.m.d['artifacts'].get(j)==b for j,(_,b) in records.items()),'stale manifest snapshot')
    # Source/reading are often registered as raw data, but exact format,
    # direct identity and ancestry are mandatory.
    def one(fmt,kinds,optional=False):
        ll=[]
        for k in kinds:
            for j in G.direct(a,records,k):
                p=records[j][0]
                if p.suffix!='.json':continue
                x=B.read(p)
                if isinstance(x,dict) and x.get('format') in fmt:ll.append((j,x))
        if optional and not ll:return None,None
        need(len(ll)==1,'exact one '+str(fmt));return ll[0]
    si,src=one(('story-source-1',),('data','story-source'))
    pi,p=one(('plan-2',),('plan-2','story-plan','plan'))
    ri,r=one(('reading-1','readings-compared-1'),('data','reading','story-reading'),True)
    need(si in m._upstream(pi) and (not ri or ri in m._upstream(pi)),'plan lacks exact source/reading ancestry')
    specs=[(('stage-1',),('stage','motion-stage')),(('motion-3',),('motion',)),((ACT.INPUT,),('actor-state-plan',)),((ACT.OUTPUT,),('actor-state-tracks',)),(('air-roster-1',),('air-roster',)),((AIR.INPUT,),('air-spec',)),((AIR.OUTPUT,),('air-tracks',))]
    pairs=[one(f,k,True) for f,k in specs];vi,v=one((ACT.VIS,),('actor-visibility',),True)
    ids=[j for j,x in pairs]
    if any(ids):
        need(all(ids),'partial native contract')
        st,mo,ap,at,ar,asp,aa=ids
        for j,parents in [(st,[pi]),(mo,[st]),(ap,[pi,st]),(at,[pi,st,mo,ap]+([vi] if vi else [])),(ar,[st]),(asp,[ar]),(aa,[mo,st,ar,asp])]:
            need(set(parents)<=set(m._upstream(j)),'native world ancestry differs '+j)
    need(not vi or all(ids),'visibility without native contract')
    compiled=compile_obligations(src,p,r)
    f=native_check(src,p,compiled,*[x for j,x in pairs],V=v)
    from world import precipitation_record as PR,precipitation_exposure as PPE,source_weather_evidence as WEV
    ti,T=one(('precipitation-transport-1',),(PR.TRACK,),True)
    ei,E=one((PPE.FORMAT,),(PPE.KIND,),True)
    need(bool(ti)==bool(ei),'partial selected weather transport/exposure proof')
    preview=None
    if ti:
        from gateset import Ctx
        need(ri is not None and all(x in {r['id'] for r in records[ei][1]['parents']} for x in (si,ri,pi,ti)),'foreign selected weather source/transport evidence')
        for j,gatefn,rule in ((ti,PR.tracks_gate,'PPT-02'),(ei,PPE.gate,'PPE-01')):
            rows=gatefn(Ctx(c.root,c.project,records[j][0],m=m,id=j))
            need(any(x['rule']==rule and x['verdict']=='PASS' for x in rows) and not any(x['verdict']=='FAIL' for x in rows),'actual current weather evidence failed independent replay')
        preview=WEV.derive(p,compiled,T,E,source_pin=ref(records[si][1]),reading_pin=ref(records[ri][1]),plan_pin=ref(records[pi][1]),track_pin=ref(records[ti][1]),exposure_pin=ref(records[ei][1]))

    n=pairs[1][1]['samples_n'] if all(ids) else compiled['plan_samples_n']
    need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,n-1]),'source-state scope differs')
    need(G.closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==records,'current native/source record changed')
    return dict(format=FORMAT,version=RULES,compiled=compiled,findings=f,parents={j:ref(records[j][1]) for j in [si,pi,ri,vi,ti,ei]+ids if j},production_eligible=False,status='NEEDS REVIEW',**({'weather_evidence':preview} if preview is not None else {}))
def row(c,rule,verdict,why,units):
    a=c.m.d['artifacts'].get(c.id,{})
    return dict(rule=rule,verdict=verdict,entity=c.id,unit='source-obligation',shot=a.get('shot') or 'all',frames=a.get('frames'),
        units=units if verdict=='PASS' else [],missing=units if verdict!='PASS' else [],observed=why,expected='exact source obligation and independently checked native state, no unsupported physical substitute',
        evidence=dict(kind='declared' if verdict=='NEEDS REVIEW' else 'measured',source='source spans and exact registered native replay',checker='world/source_state_effects.py',checker_version=RULES,artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')))
def gate(c):
    try:
        d=derive(c);need(same(d,B.read(c.file)),'source effect ledger differs from exact replay')
    except (Exception,SystemExit) as e:return [row(c,'SSE-01','FAIL',str(e)[:250],[c.id])]
    ids=[r['id'] for r in d['compiled']['obligations']]
    rows=[row(c,'SSE-01','PASS' if d['compiled']['source_reading_bound'] else 'NEEDS REVIEW','exact current source event/state/cause relation replay; source authority separate' if d['compiled']['source_reading_bound'] else 'missing independently replayed source reader; exact meaning remains withheld',ids or [c.id])]
    conflicts={q['id'] for q in d['compiled']['obligations'] if q.get('plan_conflict') and not q['source']['ambiguous']}
    if ids and not conflicts:
        rows.append(row(c,'SSE-02','PASS','typed source state identity/onset and plan metadata comparison complete; physical proof separate',ids))
    for f in d['findings']:
        v='FAIL' if f['status']==FAIL else 'PASS' if f['status']==PASS else 'NEEDS REVIEW'
        rows.append(row(c,'SSE-02' if f['id'] in conflicts else 'SSE-03' if v!='NEEDS REVIEW' else 'SSE-04',v,f['detail'],[f['id']]))
    if 'weather_evidence' in d:
        W=d['weather_evidence']['source_obligations'];known=[x['obligation'] for x in W if x['numeric_status'].startswith('FINITE_MODEL_')]
        if known:rows.append(row(c,'SSE-05','PASS','exact current finite numeric weather onset/cessation/outlet event evidence independently replayed; not physical source/actual wetness proof',known))
        rows.append(row(c,'SSE-04','NEEDS REVIEW','finite numeric precipitation and receiver exposure only; actual material, actor/prop response, visual/weather physics and source authority remain held',[x['obligation'] for x in W] or [c.id]))
    rows.append(row(c,'SSE-04','NEEDS REVIEW','production physical execution and independent source/art authority remain held',ids or [c.id]))
    return rows
