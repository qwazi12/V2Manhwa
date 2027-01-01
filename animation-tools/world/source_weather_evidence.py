"""Per-source-obligation finite numeric weather evidence, not actual wetness.
Transport and exposure records must first be independently replayed by caller's
ordinary gates; this pure mapper binds their exact native scope to source
event identities and preserves every unresolved source/physical obligation.
"""
from world import actor_state as ACT,precipitation as P,precipitation_exposure as PPE
from grey3d.motion3_clock import rational,exact_index
RULES='source-weather-evidence-1'
need=P.need

def derive(plan,compiled,transport,exposure,*,source_pin,reading_pin,plan_pin,track_pin,exposure_pin):
    need(compiled['source_reading_bound'] is True and compiled['plan_sha256']==plan['plan_sha256'],'weather requires exact independent source/plan')
    need(transport['format']==P.VERSION and transport['diagnostic_only'] is True and transport['release'] is False and exposure['format']==PPE.FORMAT and exposure['production_eligible'] is False,'exact distinct diagnostic weather transport/exposure')
    pins=transport['parents'];need(all(pins[k]==q for k,q in [('source',source_pin),('reading',reading_pin),('plan',plan_pin)]),'foreign exact source/reader/plan precipitation ancestry')
    need(exposure['parents']==pins and exposure['transport_sha256']==ACT.digest(transport) and exposure['selected'].get(track_pin['id'])==track_pin,'foreign actual weather exposure/source transport digest')
    rows=transport['rows'];N=len(rows);need(exposure['scope']==[0,N] and transport['scope']==[0,N-1] and all(r['i']==i for i,r in enumerate(rows)),'weather native clock scope differs')
    per=exact_index(rational(transport['hz'],positive=True)/rational(plan['timing']['hz'],positive=True),'source/weather native clock')
    need(N==plan['timing']['frames']*per+1,'source/weather native duration differs')
    source={e['event']:e for e in plan['reader'].get('source_effects',[]) if e.get('field') in ('precipitation','residual_water')}
    schedule={q['event']:q for q in transport['event_schedule']};need(set(schedule)==set(source) and len(schedule)==len(transport['event_schedule']),'exact weather source event inventory differs')
    obligations=[o for o in compiled['obligations'] if o['field'] in ('precipitation','residual_water','precipitation_cessation','weather_fact')]
    out=[]
    for o in obligations:
        eid=o['event'];q=schedule.get(eid)
        base=dict(obligation=o['id'],field=o['field'],event=eid,source=o['source'],status='HOLD_SOURCE_PHYSICAL_AND_VISUAL',native_scope=None)
        if q is None:
            out.append(dict(base,numeric_status='UNRESOLVED_SOURCE_EVENT',why='no exact source event in finite collector transport'))
            continue
        e=source[eid];need(q['verb']==e['verb'] and q['source']==e['source'] and o['action']==q['action'] and o['plan_window']==q['source_frame_window'],'foreign exact source obligation/event timing or identity')
        i=q['i'];need(type(i) is int and 0<=i<N-1 and o['plan_window'][0]*per<=i<o['plan_window'][1]*per,'candidate weather onset outside source action window')
        next_i=min([x['i'] for x in schedule.values() if x['i']>i and x['verb'] in ('rain','rain_stop')]+[N]);r=rows[i]
        if q['verb']=='rain':
            births=[x for x in transport['births'] if x['source_event']==eid];need(r['precipitation']=='rain' and r['flux_kg_m2_s']>0 and all(i<=x['born_i']<next_i for x in births),'numeric rain onset/birth mismatch')
            measured=dict(flux_kg_m2_s=r['flux_kg_m2_s'],weighted_births=len(births),emitted_kg=sum(x['mass_kg'] for x in births))
            numeric='FINITE_MODEL_RAIN_ONSET' if births else 'HOLD_NO_WEIGHTED_EMISSION'
        elif q['verb']=='rain_stop':
            need(r['precipitation']=='off' and r['flux_kg_m2_s']==0 and all(x['precipitation']=='off' and x['flux_kg_m2_s']==0 for x in rows[i:next_i]) and not any(i<=x['born_i']<next_i for x in transport['births']),'numeric rain cessation/phantom emission mismatch')
            measured=dict(flux_kg_m2_s=0,remaining_airborne_kg=r['airborne_kg'],later_collector_arrivals_kg=sum(x['mass_kg'] for x in transport['collector_arrivals'] if i<=x['step_i']<next_i))
            numeric='FINITE_MODEL_RAIN_CESSATION'
        else:
            need(q['verb']=='runoff' and r['runoff_event']==eid,'foreign residual drainage onset')
            drains=[x for x in transport['outlet_discharge'] if x['source_event']==eid];need(all(i<=x['i'][0] and x['mass_kg']>0 for x in drains),'source runoff discharged before exact authored onset')
            measured=dict(outlet_discharge_kg=sum(x['mass_kg'] for x in drains),retained_kg_at_onset=r['retained_kg'],outlet_m=transport['outlet_m'])
            numeric='FINITE_MODEL_OUTLET_DISCHARGE' if drains else 'HOLD_NO_POSITIVE_OUTLET_DISCHARGE'
        # The exact candidate dose/clock is not the actual source effect tick
        # and global collector mass is not a spatial or visual wetness fact.
        # Keep actual potential interactions, including active contacts on
        # actual source geometry, scoped only to this event interval.
        end=(N if q['verb']=='runoff' else next_i)
        hit=[x for x in exposure['possible_interceptions'] if i<=x['i']<end];wet=[x for x in exposure['receiver_contacts'] if i<=x['i']<end]
        out.append(dict(base,numeric_status=numeric,native_scope=[i,end],source_effect_i=o['effect_frame']*per if o['effect_frame'] is not None else None,candidate_effect_i=i,receiver=transport['receiver_surface'],numeric_model=measured,possible_interceptor_samples=len(hit),possible_interceptor_ids=sorted({z for x in hit for z in x['possible_interceptors']}),receiver_contact_samples=len(wet),receiver_contact_ids=sorted({z for x in wet for z in x['contacts']}),possible_receiver_prop_ids=sorted({z for x in wet for z in x['possible_prop_support']}),why='finite authored collector model only: actual source authority, interception, spatial wetness, material/friction, source timing/visual and acoustic proof held'))
    return dict(format=RULES,source_obligations=out,transport=track_pin,exposure=exposure_pin,production_eligible=False,status='NEEDS REVIEW')
