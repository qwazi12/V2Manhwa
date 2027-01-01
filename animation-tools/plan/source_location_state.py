"""Exact source-only symbolic actor location and named entry/exit ledger.

No source actor disappears from the overall story by leaving a place. Named
entry identifies place membership, never support geometry, position, elapsed
travel, locomotion, scene cut or camera visibility. Other actor/world states
are deliberately separate.
"""
import copy
from plan import schema as X,story,readings as RD
from world import source_state_effects as SSE
from grey3d.motion3_clock import rational,exact_index

FORMAT='source-location-state-1'
def need(ok,why):
    if not ok:raise ValueError(why)
def keyed(rows,label):
    d={r['id']:r for r in rows};need(len(d)==len(rows),'duplicate '+label);return d
def state(kind,place=None,last=None,destination=None):
    return dict(kind=kind,place=place,last_known_place=last,destination=destination,authority='LAST_SOURCE_ASSERTION_NOT_CONTINUOUS_PHYSICAL_LOCATION',metric_position=None,metric_support=None,physical_presence=None)

def derive(S,R,P=None):
    need(S.get('sha256')==X.sha(S['units']) and not story.check_reading(R,S),'source location reading/words differ')
    U=keyed(S['units'],'source unit');E=keyed(R['entities'],'source entity');events=keyed(R['events'],'source event')
    actors={i for i,e in E.items() if e['kind']=='character'};places={i for i,e in E.items() if e['kind']=='place'}
    independent=R.get('worker')==RD.WORKER and len(R.get('readers',[]))>=2 and not R.get('unresolved')
    if P is not None:
        _,_,told,bound=SSE.event_map(S,P,R)
        need(bound,'exact independent source plan binding required')
    else:told={}
    order={i:n for n,i in enumerate(U)};need(all(order[a['unit']]<=order[b['unit']] for a,b in zip(R['events'],R['events'][1:])),'source event order unresolved')
    current={i:state('UNKNOWN') for i in actors};out={i:[] for i in actors};holds=[];prior={}
    def evidence(e,kind,entity=None,word=None):
        hits=[]
        for r in R['account']:
            if r.get('unit')!=e['unit'] or r.get('event')!=e['id'] or r.get('how')!=kind or r.get('entity')!=entity:continue
            a,b=r['span'];need(type(a) is int and type(b) is int and 0<=a<b<=len(U[e['unit']]['text']),'invalid source location word span')
            q=U[e['unit']]['text'][a:b]
            if word is None or q.casefold()==word.casefold():hits.append(dict(unit=e['unit'],span=[a,b],quote=q,role=kind,entity=entity))
        need(hits,'location source '+kind+' word account absent for '+e['id'])
        return hits
    for e in R['events']:
        who=e['actor']
        if who not in actors:continue
        v=e['read_as'];target=e.get('target');cues=[];why=[];place_marks=[]
        for phrase in e['manner']:
            parts=phrase.split();p=parts[-1] if parts else None;prep=' '.join(parts[:-1])
            if p not in places:continue
            # Only locative membership, not named visual direction or route.
            if prep=='in' or prep=='at' and v in ('wait','sit','lie','kneel','crouch','rise','breathe'):
                cue=evidence(e,'manner',p,prep);cues.append(p)
                # A locative noun can be independently accounted as manner
                # when the grammatical target is a different prop/person.
                # Require exact event-bound name tokens, not the preposition
                # alone, and preserve the real account role.
                if target==p:
                    marks=evidence(e,'target',p)
                else:
                    candidates=evidence(e,'manner',p)
                    names=RD.introduced_name(E[p]['name'],story.tokens(U[e['unit']]['text']))
                    hits=[g for g in names if all(any(x['span']==[t.s,t.e] for x in candidates) for t in g)]
                    need(len(hits)==1,'location source exact named manner word account absent/ambiguous for '+e['id'])
                    marks=[x for x in candidates if x['span'] in [[t.s,t.e] for t in hits[0]]]
                place_marks+=cue+marks
        before=copy.deepcopy(current[who]);after=before;kind='NO_NEW_SOURCE_LOCATION'
        if len(set(cues))>1:
            kind='CONTRADICTORY_SOURCE_LOCATION';after=state('UNKNOWN',last=before['last_known_place']);why.append('conflicting source locative membership; explicit independent split required')
        elif v in ('enter','leave') and target in places:
            place_marks+=evidence(e,'target',target)
            if e.get('already'):
                kind='UNRESOLVED_ONGOING_ENTRY_EXIT';after=state('UNKNOWN',last=before['last_known_place']);why.append('ongoing entry/exit does not establish completed source transition')
            elif v=='enter':
                if cues and cues[0]!=target:
                    kind='CONTRADICTORY_SOURCE_LOCATION';after=state('UNKNOWN',last=before['last_known_place']);why.append('entry target differs from simultaneous named locative')
                else:
                    after=state('IN_NAMED_PLACE',target,last=target)
                    kind='EXPLICIT_SOURCE_ENTRY'
                    why.append('exact named entry membership only; independently resolve origin/route/elapsed time/support and visual action')
                    if before['place']==target:why.append('re-entry or current membership source chronology requires review')
            else:
                if before['kind']=='IN_NAMED_PLACE' and before['place']!=target:
                    kind='CONTRADICTORY_SOURCE_LOCATION';after=state('UNKNOWN',last=before['place']);why.append('source exit target contradicts prior known location')
                elif cues and cues[0]!=target:
                    kind='CONTRADICTORY_SOURCE_LOCATION';after=state('UNKNOWN',last=before['last_known_place']);why.append('source exit target differs from simultaneous named locative')
                else:
                    after=state('OUTSIDE_NAMED_PLACE',last=target)
                    kind='EXPLICIT_SOURCE_EXIT'
                    why.append('exact departure from named place only; destination, path and overall story presence unresolved')
        elif v in ('walk','run','step','travel','move','enter','leave') and target in places and target not in cues:
            place_marks+=evidence(e,'target',target)
            after=state('TRANSIT_TARGET_UNRESOLVED',last=before['place'] or before['last_known_place'],destination=target)
            kind='NAMED_TRAVEL_TARGET_NOT_ARRIVAL'
            why.append('source named route target does not establish arrival or metric path')
        elif len(set(cues))==1:
            p=cues[0];after=state('IN_NAMED_PLACE',p,last=p);kind='EXPLICIT_SOURCE_LOCATIVE'
            if before['place'] not in (None,p) or before['kind'] in ('OUTSIDE_NAMED_PLACE','TRANSIT_TARGET_UNRESOLVED'):
                why.append('new explicit place membership; intervening transition/elapsed time not established')
        elif v in ('enter','leave'):
            after=state('UNKNOWN',last=before['place'] or before['last_known_place'])
            kind='UNBOUND_SOURCE_ENTRY_EXIT'
            why.append('no exact named source entry/exit place; no inherited location or scene')
        elif v in ('walk','run','travel','move','crawl','climb') and before['kind']!='UNKNOWN':
            after=state('UNRESOLVED_TRAVEL_LOCATION',last=before['place'] or before['last_known_place'])
            kind='TRAVEL_WITHOUT_SOURCE_LOCATION'
            why.append('travel has no exact source location/destination; previous place is last known only')
        if kind!='NO_NEW_SOURCE_LOCATION':
            anchor=evidence(e,'verb',None)+evidence(e,'actor',who)
            if not independent:why.append('diagnostic reader only or unresolved source; no source location authority')
            # Simultaneous same-actor location changes cannot be serialized
            # by arbitrary event file order. Preserve source both, hold result.
            j=e.get('join') or {};previous=prior.get(who)
            if previous and j.get('type') not in ('next',None) and j.get('to')==previous['event']:
                after=state('UNKNOWN',last=before['last_known_place']);why.append('overlapping source location events require independent chronology')
        else:anchor=[]
        a=told.get(e['id']);clock=None
        if a is not None:
            t=P['timing']['actions'][a['id']];per=exact_index(rational(240)/rational(P['timing']['hz']),'source location native clock');clock=dict(action=a['id'],frames=t['f'],effect=t['effect'],native_i=[x*per for x in t['f']],native_effect=t['effect']*per)
        row=dict(event=e['id'],actor=who,source_unit=e['unit'],source_verb=v,before=before,after=after,kind=kind,explicit_source_words=anchor+place_marks,clock=clock,holds=why,physical_motion_verified=False)
        if kind!='NO_NEW_SOURCE_LOCATION':prior[who]=row
        current[who]=after;out[who].append(row)
        holds.extend(dict(event=e['id'],actor=who,why=x) for x in why)
    return dict(format=FORMAT,authority='SOURCE_SYMBOLIC_LOCATION_ONLY',source_sha256=S['sha256'],reading_sha256=X.sha(R),plan_semantic_sha256=P['plan_sha256'] if P is not None else None,independent_reading_shape=independent,
        actors={i:dict(events=out[i],final=current[i]) for i in sorted(actors)},holds=holds,physical_transport_verified=False,production_ready=False)
