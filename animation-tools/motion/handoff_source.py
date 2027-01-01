"""Independent source handoff obligation, never coupled grip/force authority.

Bookkeeping hand slots are not physical contacts. Only independently replayed
source events establish ownership and a recipient. An offer is not transfer,
and a take only transfers from a distinct source-established current owner.
"""
from plan import schema as PS
from world import source_state_effects as SSE
from grey3d.motion3_clock import rational,exact_index
from motion import stage as ST

def need(ok,why):
    if not ok:raise ValueError(why)

def derive(P,reading,a,S=None):
    _,events,told,independent=SSE.event_map(P['source'],P,reading)
    need(independent,'independent source reading absent')
    e=events[a['event']];need(told[e['id']]==a,'foreign told action')
    prop=e['target'];actor=e['actor'];verb=e['verb'];cast={x['id'] for x in P['characters']}
    need(prop in {x['id'] for x in P['props']} and actor in cast and verb in ('give','take','offer','refuse'),'foreign source handoff role')
    tim=P['timing']['actions'];t=tim[a['id']];per=exact_index(rational(ST.HZ)/rational(P['timing']['hz']),'native clock ratio')
    holder=None;side=None;origin=None;offer=None
    initial=[r for r in P['reader']['initial_ownership'] if r['target']==prop and r['authority']=='SOURCE_EXPLICIT']
    need(len(initial)<=1,'duplicate initial source holder')
    if initial:
        r=initial[0];holder=r['actor'];origin=r['event'];side=r['hand'] if r['hand_authority']=='SOURCE_EXPLICIT' else None
    prior=[x for x in events.values() if x['id']!=e['id'] and x.get('target')==prop and not x.get('already')]
    prior.sort(key=lambda x:tim[told[x['id']]['id']]['effect'])
    for x in prior:
        xt=tim[told[x['id']]['id']]
        if xt['f'][0]>=t['effect']:continue
        if xt['effect']>t['f'][0]:
            need(x['verb'] not in ('grip','hold','give','take','release','drop','put_down','forced_release','offer','refuse'),'overlapping source handoff/ownership event')
            continue
        v=x['verb'];who=x['actor']
        if v in ('grip','hold','take'):
            need(v=='take' or holder in (None,who),'prior grip/hold is not an explicit ownership transfer')
            holder=who;side=x.get('own_hand');origin=x['id'];offer=None
        elif v=='give':
            need(holder==who and x['recipient'] in cast and x['recipient']!=who,'prior give lacks exact source holder/recipient')
            holder=x['recipient'];side=None;origin=x['id'];offer=None
        elif v in ('release','drop','put_down','forced_release'):
            need(holder==who,'prior release lacks exact source holder');holder=side=origin=offer=None
        elif v=='offer':
            need(holder==who and x['recipient'] in cast and x['recipient']!=who,'prior offer lacks exact source holder/recipient')
            offer=x
        elif v=='refuse':
            need(offer is not None and offer['recipient']==who and holder==offer['actor'],'prior refusal lacks exact offered recipient')
            offer=None
    need(holder in cast and origin in events,'current source holder not independently established')
    giver=holder;recipient=e['recipient'] if verb in ('give','offer') else actor
    need(recipient in cast and recipient!=giver,'distinct exact source recipient absent')
    need(verb not in ('give','offer') or actor==giver,'source giver does not own prop')
    if verb=='refuse':need(offer is not None and offer['recipient']==recipient,'refusal lacks exact prior addressed offer')
    if verb=='take' and offer is not None:need(offer['recipient']==recipient and offer['actor']==giver,'take does not match prior addressed offer')
    complete=verb in ('give','take');final=recipient if complete else giver
    V=PS.View(P)
    need(V.before[a['id']]['things'][prop]['held_by']==giver and V.after[a['id']]['things'][prop]['held_by']==final,'planned semantic owner transition differs from independent source event replay')
    if S is not None:
        need(S['source']['plan_sha256']==P['plan_sha256'] and ST.clock(S).terminal_i==P['timing']['frames']*per,'foreign stage source/clock')
        people={x['id']:x for x in S['people']};need(len(people)==len(S['people']) and giver in people and recipient in people,'both exact staged actors required')
        things={x['id']:x for x in S['things']};need(len(things)==len(S['things']) and prop in things,'exact staged prop required')
        if initial and origin==initial[0]['event'] and initial[0]['hand'] in ('left','right') and side==initial[0]['hand']:
            need(things[prop]['at']==dict(held_by=giver,hand=side[0].upper()),'stage opening holder or source side differs')
        requests=[r for r in S['requests'] if r['id']==a['id']]
        need(len(requests)<=1,'duplicate native transfer action')
        if requests:
            q=requests[0]
            need(verb=='offer','unsupported completed transfer/refusal may not masquerade as a native request')
            need((q['actor'],q['verb'],q['target'],q.get('recipient'),q['i'],q.get('source_phases'))==(giver,'give',{'thing':prop},recipient,[x*per for x in t['f']],{k:[x*per for x in v] for k,v in t['phases'].items()}),'foreign native offer target/recipient/clock')
            if side in ('left','right'):need(q.get('part')==side[0].upper(),'native offer changes exact source hand')
        stage=dict(actors={who:people[who]['skeleton'] for who in (giver,recipient)},prop_shape=things[prop]['shape'],request=requests[0] if requests else None)
    else:stage=None
    return dict(source_event=e['id'],source_action=a['id'],source_unit=e['unit'],source_quote=e['quote'],source_span=a['prov']['span'],prop=prop,giver=giver,recipient=recipient,holder_origin_event=origin,prior_offer_event=offer['id'] if offer else None,
        source_holder_side=side if side in ('left','right','both') else None,source_recipient_side=e.get('own_hand') if verb=='take' and e.get('own_hand') in ('left','right','both') else None,
        native_source_i=[x*per for x in t['f']],native_effect_i=t['effect']*per,native_source_phases={k:[x*per for x in v] for k,v in t['phases'].items()},
        semantic_holder_before=giver,semantic_holder_after=final,completed_source_transfer=complete,
        stage=stage,contact_overlap='REQUIRED_UNMEASURED' if complete else 'NOT_SOURCE_TRANSFER',
        load_transfer='REQUIRED_UNMEASURED' if complete else 'NO_TRANSFER_AUTHORIZED',
        recipient_acquisition='REQUIRED_UNMEASURED' if complete else 'NO_ACQUISITION_AUTHORIZED',
        giver_release='REQUIRED_UNMEASURED' if complete else 'NO_RELEASE_AUTHORIZED',
        physical_contact_verified=False,source_material_verified=False,physical_force_verified=False,production_ready=False)
