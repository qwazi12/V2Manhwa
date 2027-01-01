"""Exact source gust / finite loose-material model receiver activity desk.
No acoustic assignment. Sampled arrival is a bracket, not impact timestamp,
and model parcels never equal observed particle count or individual cues.
"""
from copy import deepcopy
from world import source_ambient_response as SAR, motion3_air as AIR, wind_adapter as W
from grey3d.motion3_clock import MotionClock
from finish.sound_world_events import sample, protect_candidate_window, need

FORMAT='sound-loose-material-1'

def derive(source,plan,reading,motion,spec,tracks,wind_raw,wind_pin,wind_contract,
           request,expected_pin,ambient,*,slots=()):
    args=(source,plan,reading,motion,spec,tracks,wind_raw,wind_pin,wind_contract,request,expected_pin)
    exact=SAR.derive(*args)
    need(AIR.digest(exact)==AIR.digest(ambient),'changed exact ambient result')
    C=MotionClock.from_motion(motion); N=sample(C,C.terminal_i)
    field=W.adapt(motion,wind_raw,wind_pin,wind_contract)
    events=field['provenance']['transitions']['events']
    by={x['id']:x for x in tracks['tracks']}
    entities={x['id']:x for x in spec['entities']}
    surfaces={x['id']:x for x in motion.get('surfaces',[])}
    claimed=set(); groups=[]
    for row in exact['rows']:
        o=row['obligation']
        base=dict(event=o['event'],subject=o['subject'],source=o['source'],
                  source_window=o['source_window'],numeric=row['numeric'],
                  acoustic_onset=None,acoustic_force=None,timbre=None,
                  gain=None,audibility=None,cues=[],production_eligible=False)
        if row['numeric']!='MEASURED_MODEL_GUST_RESPONSE':
            groups.append(dict(base,status='HOLD_NO_BOUND_MODEL_RESPONSE',parcels=[]));continue
        a,z=row['native_scope']
        baseline=deepcopy(spec)
        V=spec['field']['samples'][a]['velocity_mps']
        for i in range(a,z+1):baseline['field']['samples'][i]['velocity_mps']=V
        cf={x['id']:x for x in AIR.simulate(motion,baseline)['tracks']}
        measures=[]
        for p in row['parcels']:
            pid=p['parcel']; t=by[pid]; e=entities[pid]; r=t['samples']; q=cf[pid]['samples']
            sid=e['settle_surface']
            material=dict(parcel_kind=t['kind'], model_material_source=e['material_source'],
                          model_mass_kg=e['mass_kg'],model_drag_kg_s=e['drag_kg_s'],
                          receiver_surface=sid,receiver_material=surfaces[sid].get('material') if sid else None,
                          receiver_object=surfaces[sid]['object'] if sid else None,
                          model_settle_contact=e.get('settle_contact'))
            base_p=dict(parcel=pid,material=material,arrival_brackets=[],initial_state=r[a]['state'])
            if sid is None or r[a]['state']!='settled' or q[a]['state']!='settled':
                measures.append(dict(base_p,status='HOLD_NO_PRIOR_FINITE_SUPPORT'));continue
            floor=AIR.finite_floor(motion,sid)
            # Stop attribution at first later independent field event.
            limit=min([x['i'][0] for x in events if x['i'][0]>z]+[C.terminal_i+1])
            depart=next((i for i in range(a+1,z+1) if r[i]['state']=='airborne'),None)
            if depart is None:
                measures.append(dict(base_p,status='HOLD_NO_SAMPLED_DEPARTURE'));continue
            arrive=next((i for i in range(depart+1,limit) if r[i]['state']=='settled'),None)
            if arrive is None:
                measures.append(dict(base_p,status='HOLD_NO_SAMPLED_ARRIVAL_BEFORE_OTHER_FIELD_OR_END',departure_i=depart));continue
            # Counterfactual must stay supported through the observed flight;
            # no claim that unrelated airborne falling material is gust-caused.
            if any(x['state']!='settled' for x in q[a:arrive+1]):
                measures.append(dict(base_p,status='HOLD_COUNTERFACTUAL_ALSO_DEPARTS'));continue
            pos=r[arrive]['points_m'][0]
            need(abs(pos[1]-floor[0])<=AIR.EPS and AIR.inside(pos,floor) and AIR.norm(r[arrive]['velocities_mps'][0])<=AIR.EPS,'receiver settle replay invalid')
            key=(pid,arrive-1,arrive)
            need(key not in claimed,'duplicate model arrival attribution');claimed.add(key)
            bracket=[sample(C,arrive-1),sample(C,arrive)]
            timing=protect_candidate_window(bracket,slots,N)
            measures.append(dict(base_p,status='HOLD_MODEL_ARRIVAL_NOT_ACOUSTIC',departure_i=depart,
                arrival_brackets=[dict(native_ticks=[arrive-1,arrive],samples=bracket,
                    position_m=pos,previous_sample_velocity_mps=r[arrive-1]['velocities_mps'][0],
                    contact_time_unknown=True,voice_protection=timing)],
                later_sampled_arrivals_unattributed=[i for i in range(arrive+1,C.samples_n)
                  if r[i-1]['state']=='airborne' and r[i]['state']=='settled']))
        groups.append(dict(base,status='HOLD_MODEL_GROUP_NOT_ACOUSTIC',parcels=measures))
    # Preserve all sampled settling transitions, including unbound particles.
    # No claim that substep contacts produce identifiable sampled transitions.
    unmatched=[]
    for pid,t in by.items():
        if t['mode']!='free':continue
        r=t['samples']
        for i in range(1,C.samples_n):
            if r[i-1]['state']=='airborne' and r[i]['state']=='settled' and (pid,i-1,i) not in claimed:
                unmatched.append(dict(parcel=pid,native_ticks=[i-1,i],status='HOLD_UNATTRIBUTED_MODEL_ARRIVAL'))
    return dict(format=FORMAT,ambient_sha256=AIR.digest(exact),scope_samples=[0,N],
                voice_slots_sha256=AIR.digest(list(slots)),groups=groups,unattributed=unmatched,
                authority='MODEL_SAMPLE_BRACKETS_ONLY',production_eligible=False,
                acoustic_model=None,actual_audio=None)

def check(*args,receipt,**kwargs):
    try:
        got=derive(*args,**kwargs)
        need(AIR.digest(got)==AIR.digest(receipt),'changed loose-material receipt')
        return dict(verdict='FAIL' if any(g['numeric'].startswith('FAIL') for g in got['groups']) else 'NEEDS REVIEW')
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError) as e:
        return dict(verdict='FAIL',why=str(e))
