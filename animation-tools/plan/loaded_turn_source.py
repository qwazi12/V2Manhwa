"""Narrow explicit source-ordered loaded turning witness; no native approval.

The original supported_lift witness deliberately refuses intervening turns.
This separate draft authoring contract needs independently compared exact
before/after cues and an actual nonoverlapping source plan; no inferred turn,
hand, carry, destination, route or retiming is authorized here.
"""
import re
from plan import approach as A,schema as X
FORMAT='supported-loaded-turn-source-1'

def need(ok,why):
    if not ok:raise ValueError(why)
def witness(plan,reach_id):
    try:return _witness(plan,reach_id),None
    except (ValueError,TypeError,KeyError,StopIteration,IndexError) as e:return None,str(e)
def _witness(plan,reach_id):
    need(plan.get('status')=='COMPLETE' and not plan.get('unresolved'),'source reading is incomplete')
    b,why=A._supported_start(plan,reach_id);need(b is not None,why)
    acts,a,q,support,span,quote,events,ev,E,units,acc=[b[k] for k in ('A','a','q','support','span','quote','events','ev','E','units','account')]
    who,obj,hand=a['actor'],a['target'],a['hand'];reader=plan['reader'];R=reader.get('readers') or []
    need(len({r.get('name') for r in R})>=2 and len({r.get('file_sha256') for r in R})>=2 and (reader.get('recorded_as')=='fixture' or (reader.get('recorded_as')=='live' and bool(reader.get('review')))),'exact independently compared source order required')
    chain=[];dest=None;dest_source=None;turn_target=None
    for x in acts[acts.index(a)+1:]:
        if x['actor']==who and x['verb']=='turn':
            e=events.get(x.get('event'));target=x.get('target')
            need(x['role']=='told' and x.get('hand') is None and e and e['verb']=='turn' and e['actor']==who and e['target']==target and target in E and E[target]['kind']=='fixed' and target not in (obj,support),'turn must be told toward a named distinct fixed destination')
            need(x.get('manner')==e.get('manner') and x['manner'] in (['towards '+target],['toward '+target]),'unknown turn direction or target')
            t=units[x['unit']];matches=[r['span'] for r in acc if r.get('event')==e['id'] and r['unit']==x['unit'] and r.get('entity')==target and r['how']=='target']
            matches={tuple(z) for z in matches};need(len(matches)==1,'turn target source mention missing/ambiguous')
            lo,hi=next(iter(matches));v=x['prov']['span'];need(v[1]<lo and re.fullmatch(r'\s+towards?\s+(?:(?:a|an|the)\s+)?',t[v[1]:lo],re.I) is not None,'turn target not attached to source verb')
            need(turn_target is None,'multiple turns require additional source/physical capability');turn_target=target;chain.append(x);continue
        need(x['actor'] not in {obj,support,dest}-{None} and x['target'] not in {support,dest}-{None} and not (x['actor']==who and x['verb'] in A.TRAVEL|{'leave','fall','slip','enter','rise'}),'intervening actor/support motion unsupported')
        if x['target']!=obj:continue
        e=events.get(x.get('event'))
        need(x['actor']==who and x['verb'] in ('grip','lift','carry','put_down','release') and x['role']=='told' and x.get('hand')==hand and e and e['actor']==who and e['target']==obj and e['verb']==x['verb'],'foreign/unsupported source prop action or changed hand')
        if x['verb'] in ('grip','lift'):need(e['own_hand']==ev['own_hand'],'explicit source hand changed')
        need(e.get('own_hand') in (None,ev['own_hand']),'explicit hand switched')
        if x['verb']=='put_down':
            dest=x['recipient'];need(dest==turn_target and dest in E and E[dest]['kind']=='fixed' and e['recipient']==dest and 'on '+dest in e['manner'],'turn target and actual named destination differ')
            t=units[x['unit']];ta=[r['span'] for r in acc if r.get('event')==e['id'] and r['unit']==x['unit'] and r.get('entity')==obj and r['how']=='target']
            da=[r['span'] for r in acc if r.get('event')==e['id'] and r['unit']==x['unit'] and r.get('entity')==dest and r['how'] in ('recipient','manner')]
            matches={(u[0],v[1]) for u in ta for v in da if u[1]<v[0] and re.fullmatch(r'\s+(?:down\s+)?on\s+(?:(?:a|an|the)\s+)?',t[u[1]:v[0]],re.I)}
            need(len(matches)==1 and not A.words(t)&{'not','never','without','unless','perhaps','maybe','toward','towards'},'ambiguous exact destination mention')
            lo,hi=matches.pop();dest_source=dict(unit=x['unit'],span=[lo,hi],quote=t[lo:hi],event=x['event'])
        chain.append(x)
        if x['verb']=='release':break
    seq=[x['verb'] for x in chain]
    need(seq in (['grip','lift','carry','turn','carry','put_down','release'],['grip','lift','turn','carry','put_down','release']),'exact told grip/lift/ordered turn-carry/place/release required')
    need(dest_source is not None and A.placement_release_pairs(list(events.values())).get(chain[-2]['event'])==chain[-1]['event'],'separate named placement/release not linked')
    # Any hidden motion of the destination or object (before or after) is
    # outside this stationary-support handoff contract.
    need(not any(x['actor']==dest or x['target']==dest and x['verb'] not in ('wait','look','nod','turn') for x in acts[:acts.index(chain[-2])]),'destination moved before placement')
    need(not any(x['actor']==obj and x['verb'] in ('fall','drop','slip') for x in acts[acts.index(chain[-1])+1:]),'terminal prop support changed')
    T=plan['timing']['actions'];V=X.View(plan);pieces=chain[2:-2]
    for prev,nxt in zip([q,a,*chain],[a,*chain]):
        need(T[prev['id']]['f'][1]<=T[nxt['id']]['f'][0],'source loaded sequence overlaps or reverses')
    # Every channel switch involving turn needs the exact independently
    # compared before/after cue, and an actual native-contiguous window.
    orders=[]
    for prev,nxt in zip([chain[1],*pieces],pieces+[chain[-2]]):
        if prev['verb']!='turn' and nxt['verb']!='turn':continue
        z=[r for r in reader.get('relations',[]) if r['type']=='order' and r['first']==prev['event'] and r['second']==nxt['event']]
        need(len(z)==1 and z[0]['relation']=='before' and z[0]['quote'].strip().lower() in ('before','after'),'no explicit independently compared sequential turn order')
        r=z[0];u=r['unit'];lo,hi=r['span'];need(u in units and units[u][lo:hi]==r['quote'] and prev['unit']==nxt['unit']==u,'turn order cue not in exact paired source clause')
        cue=r['quote'].strip().lower()
        need((cue=='after' and hi<=prev['prov']['span'][0]<nxt['prov']['span'][0]) or (cue=='before' and prev['prov']['span'][1]<=lo<hi<=nxt['prov']['span'][0]),'turn source order cue does not order these actions')
        need(any(t.get('to')==prev['id'] and t.get('type')=='after' for t in nxt['relations']),'explicit order not allocated as separate plan actions')
        orders.append(dict(r,from_action=prev['id'],to_action=nxt['id']))
    for x,y in zip(pieces,pieces[1:]):need(T[x['id']]['f'][1]==T[y['id']]['f'][0],'loaded route has unallocated interval; no invented hold/turn')
    def owner(state,at,holder):
        return state['things'][obj]['at']==at and state['things'][obj]['held_by']==holder and (holder is None or state['people'][who]['hands'][hand]==obj and len([t for t in state['people'][who]['hands'].values() if t is not None])==1)
    need(owner(V.before[chain[0]['id']],support,None),'source acquisition does not start on fixed support')
    for x in pieces:
        need(owner(V.before[x['id']],who,who) and owner(V.after[x['id']],who,who),'exact single-hand ownership not continuous through turn/travel')
        st=V.before[x['id']]['people'][who]
        need(st['present'] and st['conscious'] and st['support'] is not None and st['posture'] in ('standing','moving') and st['balance']=='steady','source upright grounded actor not established')
    need(owner(V.after[chain[-2]['id']],dest,who) and owner(V.after[chain[-1]['id']],dest,None),'put-down or release symbolic ownership differs')
    return dict(format=FORMAT,authority='COMPARED_SOURCE_ORDER_ONLY_DRAFT',plan_sha256=plan['plan_sha256'],actor=who,target=obj,hand=hand,source_support=support,destination_support=dest,ground_surface=V.before[pieces[0]['id']]['people'][who]['support'],placement_action=q['id'],reach=a['id'],grip=chain[0]['id'],lift=chain[1]['id'],put_down=chain[-2]['id'],release=chain[-1]['id'],source=dict(unit=q['unit'],span=span,quote=quote,event=q['event']),destination_source=dest_source,sublegs=[dict(action=x['id'],event=x['event'],unit=x['unit'],source=x['prov'],kind='turn' if x['verb']=='turn' else 'translate',f=T[x['id']]['f'],target=x['target']) for x in pieces],order_evidence=orders,physical_status='HOLD_NATIVE_LOADED_TURN_UNPROVED')
