"""Source-bound loose-material gust response diagnostic, never physical adoption.
Uses canonical AIR and independently pinned wind input. A counterfactual removes
only a single isolated gust; it is a model contrast, not evidence of real force.
No contact impulse without a separate source-cause and measured contact law.
"""
from copy import deepcopy
from world import source_state_effects as SSE, motion3_air as AIR, wind_adapter as W
from grey3d.motion3_clock import MotionClock, exact_index, rational

FORMAT='source-ambient-response-1'
need=AIR.require

def obligations(source, plan, reading):
    units,events,actions,independent=SSE.event_map(source,plan,reading)
    need(independent,'independently replayed source reading required')
    props={p['id']:p for p in plan['props']}
    out=[]
    for eid,e in events.items():
        if e['actor']!='world' or e['verb']!='gust': continue
        a=actions[eid]; t=plan['timing']['actions'][a['id']]
        anchor=SSE.source_anchor(units,a['prov']['unit'],a['prov']['quote'],a['prov']['span'])
        for subject in e.get('affects',[]):
            p=props.get(subject)
            if p is None or p['kind']!='loose': continue
            # An exact semantic subject, not an observed parcel count.
            kind={'dust':'dust','leaf':'leaf'}.get(p['name'])
            out.append(dict(event=eid,action=a['id'],subject=subject,kind=kind,
                source=anchor,subject_source=p['prov'],source_window=t['f'],
                effect_frame=t['effect'],continuing=bool(e['already'])))
    return out

def derive(source,plan,reading,motion,spec,tracks,wind_raw,wind_pin,wind_contract,request,expected_pin):
    """Caller must supply independently acquired request digest, actual source
    role bytes and wind pin; no authority follows from self-rehashed data."""
    obs=obligations(source,plan,reading)
    need(AIR.digest(request)==expected_pin,'changed proposal/request pin')
    pins=dict(source=AIR.digest(source),plan=AIR.digest(plan),reading=AIR.digest(reading),
        motion=AIR.digest(motion),spec=AIR.digest(spec),tracks=AIR.digest(tracks),
        wind_contract=AIR.digest(wind_contract),wind_pin=AIR.digest(wind_pin))
    need(set(request)=={'format','pins','bindings'} and request['format']==FORMAT and request['pins']==pins,
         'foreign exact source/native/AIR proposal')
    clock=MotionClock.from_motion(motion)
    per=exact_index(clock.hz/rational(plan['timing']['hz'],positive=True),'source/native clock')
    need(clock.terminal_i==plan['timing']['frames']*per,'native duration differs from source')
    field=W.adapt(motion,wind_raw,wind_pin,wind_contract)
    need(AIR.digest(field)==AIR.digest(spec['field']),'AIR field is not exact wind replay')
    need(all(r['verdict']=='PASS' for r in AIR.check(motion,spec,tracks)), 'AIR track replay failed')
    by_id={t['id']:t for t in tracks['tracks']}
    need(isinstance(request['bindings'],list),'bindings must be an exact list')
    bindings={}
    for b in request['bindings']:
        need(set(b)=={'event','subject','wind_event','parcels','assumption'},'invalid ambient group binding')
        k=(b['event'],b['subject'])
        need(k not in bindings,'duplicate source group')
        need(b['assumption']=='AUTHOR_INFERRED_REPRESENTATIVE_PARCELS','no source-measured count/force')
        bindings[k]=b
    wanted={(o['event'],o['subject']) for o in obs}
    need(set(bindings)<=wanted,'unobserved source event/group')
    seen=set();out=[];mapped_events=set();mapped_parcels=set()
    transitions=field['provenance']['transitions']
    events={e['id']:e for e in transitions['events']}
    V=[r['velocity_mps'] for r in field['samples']]
    for o in obs:
        base=dict(obligation=o,status='HOLD_SOURCE_MATERIAL_FORCE_AND_VISUAL')
        b=bindings.get((o['event'],o['subject']))
        if b is None or o['kind'] is None or o['continuing']:
            out.append(dict(base,numeric='UNBOUND_OR_UNSUPPORTED'));continue
        ids=b['parcels'];need(isinstance(ids,list) and ids and len(ids)==len(set(ids)),'missing/duplicate parcels')
        need(all(p in by_id and by_id[p]['kind']==o['kind'] and by_id[p]['mode']=='free' for p in ids),'wrong material or native parcel')
        need(not seen.intersection((o['event'],p) for p in ids),'same parcel double-bound in source event')
        seen.update((o['event'],p) for p in ids)
        # Stage rigid semantic entity is not silently replaced by a free group.
        if o['subject'] in motion.get('things',{}) or o['subject'] in {r['id'] for r in motion.get('objects',[])}:
            out.append(dict(base,numeric='HOLD_COMPETING_RIGID_IDENTITY'));continue
        need(not set(ids).intersection(motion.get('things',{})) and not set(ids).intersection(r['id'] for r in motion.get('objects',[])),'AIR parcel also rigid native entity')
        mapped_parcels.update(ids)
        ev=events.get(b['wind_event'])
        need(ev is not None and ev['kind']=='gust' and ev['source']==o['source']['quote'],'foreign wind event/source')
        mapped_events.add(ev['id'])
        a,z=ev['i'];on=o['effect_frame']*per
        need(a==on and a<z<=o['source_window'][1]*per,'gust onset/extent differs from exact source effect clock')
        # Narrow isolated perturbation. Other or ongoing wind events need a
        # separately calibrated counterfactual, not guessed zero background.
        if any(x['id']!=ev['id'] and max(a,x['i'][0])<=min(z,x['i'][1]) for x in events.values()) or V[a]!=V[z]:
            out.append(dict(base,numeric='HOLD_OVERLAPPING_OR_UNSETTLED_FIELD'));continue
        need(any(v!=V[a] for v in V[a+1:z]),'gust has no actual velocity perturbation')
        baseline=deepcopy(spec)
        for i in range(a,z+1): baseline['field']['samples'][i]['velocity_mps']=V[a]
        # No new force is scheduled. Counterfactual uses exact same material,
        # floor, gravity, exposure and initial state, removing only the gust.
        cf={t['id']:t for t in AIR.simulate(motion,baseline)['tracks']}
        measures=[]
        for pid in ids:
            r=by_id[pid]['samples'];q=cf[pid]['samples']
            delta=[AIR.norm(AIR.sub(x['points_m'][0],y['points_m'][0])) for x,y in zip(r,q)]
            need(max(delta[:a+1])<=AIR.EPS,'response precedes gust')
            # Solver resolution only; no claim of visible size or required speed.
            magn=max(delta[a:z+1]); first=next((i for i in range(a+1,z+1) if delta[i]>AIR.EPS),None)
            measures.append(dict(parcel=pid,first_difference_i=first,max_model_position_difference_m=magn,
                state_at_onset=r[a]['state'],state_at_end=r[z]['state']))
        numeric='MEASURED_MODEL_GUST_RESPONSE' if all(m['first_difference_i'] is not None for m in measures) else 'FAIL_FROZEN_OR_UNRESPONSIVE_PARCEL'
        out.append(dict(base,numeric=numeric,native_scope=[a,z],parcels=measures))
    return dict(format=FORMAT,pins=pins,request_sha256=expected_pin,scope=[0,clock.terminal_i],
        rows=out,unbound_native_wind_events=sorted(set(events)-mapped_events),
        unbound_free_parcels=sorted(p for p,t in by_id.items() if t['mode']=='free' and p not in mapped_parcels),
        unadjudicated_source_reader_gaps=deepcopy(plan['unresolved']),diagnostic_only=True,production_eligible=False,release=False,
        contact_policy='Unmapped contact/impact cannot authorize impulse or dust response.')

def check(*args,receipt,**kwargs):
    try:
        result=derive(*args,**kwargs)
        need(AIR.digest(result)==AIR.digest(receipt),'ambient response replay mismatch')
        return dict(verdict='FAIL' if any(r['numeric'].startswith('FAIL') for r in result['rows']) else 'NEEDS REVIEW',rows=result['rows'])
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError) as e:
        return dict(verdict='FAIL',why=str(e))
