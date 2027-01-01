"""Causal object and precipitation sound evidence. Numeric metadata only.
Controlled C2 placement does not establish a collision impulse or sound.
A diagnostic rain collector is not production acoustic evidence.
"""
import math,sys,re,json
from fractions import Fraction
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from grey3d.motion3_clock import MotionClock
from world import prop_transport as PT,precipitation as PR,source_state_effects as SSE,motion3_air as AIR
from plan import approach
from motion import actions as MotionActions
RATE=48000;RULES='sound-world-events-7'
def need(ok,why):
    if not ok:raise ValueError(why)
def sample(C,i):
    n=C.time(i)*RATE;need(n.denominator==1,'nonexact source sample clock');return n.numerator
def same(x,y,tol=1e-6):
    a,b=np.asarray(x,float),np.asarray(y,float);return a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all() and np.max(np.abs(a-b))<=tol
def by(rows,key='id'):
    D={r[key]:r for r in rows};need(len(D)==len(rows),'duplicate native identity');return D
# Lexical guard only, not automatic evidence that a source is silent.
AUDIO=re.compile(r'\b(?:sound|noise|bang|clatter|crash|thud|click|squeak|scrape|rattle|ring|loud|slam|smash|shatter|crack)\w*\b',re.I)
def controlled_placements(plan,stage,motion,events,actions):
    C=MotionClock.from_motion(motion);objects=by(motion.get('objects',[]));surfaces=by(motion.get('surfaces',[]));st_surf=by(stage.get('surfaces',[]));requests=by(stage.get('requests',[]));people=by(stage.get('people',[]));props=by(stage.get('things',[]));contacts=by(motion.get('contacts',[]))
    result=[];used=set()
    for gid,g in motion.get('supported_grips',{}).items():
        T=g.get('transport')
        if T is None:continue
        actor,obj=g['actor'],g['object'];need(obj not in used and obj in props and obj in objects and actor in people,'foreign or repeated prop transport');used.add(obj)
        need(T.get('format')==PT.FORMAT and gid in contacts and contacts[gid]['mode']=='grip' and contacts[gid]['a']['actor']==actor and contacts[gid]['b']['object']==obj,'native supported transport grip mismatch')
        # Source grounded supported-lift sequence, not inferred actor intent.
        matches=[]
        for eid,e in events.items():
            if e['verb']!='reach' or e['actor']!=actor or e.get('target')!=obj:continue
            q,_=approach.supported_lift(plan,actions[eid]['id'])
            if q and q['lift']==T['lift_request'] and q['put_down']==T['place_request']:matches.append(q)
        need(len(matches)==1,'native transport lacks exact source lift/place action sequence');q=matches[0]
        src_actions={q[k] for k in ('reach','grip','lift','carry','put_down','release') if q.get(k)}
        source=[eid for eid,a in actions.items() if a['id'] in src_actions]
        need(len(source)==len(src_actions) and all(events[e]['actor']==actor and events[e]['target']==obj for e in source),'source controlled prop actions incomplete')
        need(T['lift_request'] in requests and T['place_request'] in requests,'missing actual staged lift/place request')
        lr=requests[T['lift_request']];pr=requests[T['place_request']];lp=lr.get('params',{});pp=pr.get('params',{})
        exact_ph={**MotionActions.phases(lr),**MotionActions.phases(pr)}
        carry=None
        if q['carry']:
            from finish.xsheet import Motion
            from grey3d.motion3_clock import rational,exact_index
            cr=requests[q['carry']];route=cr['params']['carry_route']
            scale=exact_index(C.hz/rational(plan['timing']['hz'],positive=True),'source carry clock')
            a,b=cr['i'];source_e=next(e for e in source if actions[e]['id']==q['carry'])
            need(cr['verb']=='prop_carry' and cr['actor']==actor and cr['part']==g['side'] and T.get('carry_request')==cr['id'] and T.get('route')==dict(route,request=cr['id']) and [a,b]==[x*scale for x in plan['timing']['actions'][q['carry']]['f']],'wrong exact source carry route/clock/hand')
            exact_ph['carry']=[a,b]
            ground=route['ground_surface'];need(ground in surfaces and ground in st_surf,'missing exact loaded gait ground');sg=surfaces[ground];ss=st_surf[ground]
            need(sg['object']==ss['object'] and sg.get('material')==ss.get('material') and same(sg['local'],ss['local']),'wrong carry ground geometry/material')
            floor=objects[sg['object']];st_floor=next((x for x in stage['objects'] if x['id']==sg['object']),None)
            need(st_floor is not None and floor['static'] is True and st_floor['static'] is True and len(floor['transforms'])==1 and same(floor['transforms'][0]['p'],st_floor['p']) and same(floor['transforms'][0]['q'],st_floor['q']),'carry ground transform differs from stage')
            AIR.finite_floor(dict(surfaces=[sg],objects=[floor]),ground)
            states=[x for x in motion['state'][actor] if x.get('request')==cr['id']]
            need(len(states)==1 and states[0]['action']=='prop_carry' and states[0]['i']==[a,b] and states[0]['attention']=={'thing':obj},'missing native carry state')
            M=Motion(motion);coverage=np.zeros(b-a+1,dtype=bool);steps=[]
            for cid,c in contacts.items():
                side=c['a'];patch=side.get('patch')
                if side.get('actor')!=actor or patch not in ('Lsole','Rsole'):continue
                i,_,j=M.contact_span(c)
                if max(a,i)>min(b,j):continue
                need(side['part']==patch[0]+'foot' and c['mode']=='plant' and c['b']['surface']==ground and c['b']['object']==sg['object'],'unsupported loaded gait contact')
                coverage[max(a,i)-a:min(b,j)-a+1]=True
                if a<=i<b and i>0:steps.append(dict(contact=cid,native_i=i,sample=sample(C,i),side=patch[0]))
            steps.sort(key=lambda x:x['native_i'])
            travel=motion.get('solver',{}).get('measures',{}).get(actor,{}).get('travel')
            need(travel and (travel['a'],travel['b'])==(a,b) and travel['flights']==0 and travel['steps']==len(steps) and coverage.all() and steps and len({x['native_i'] for x in steps})==len(steps),'missing or duplicate actual loaded gait support/acquisition')
            need(steps[0]['side']==route['first_foot'] and all(x['side']!=y['side'] for x,y in zip(steps,steps[1:])),'loaded gait foot sequence differs from source route')
            carry=dict(source_event=source_e,request=cr['id'],route=route,scope=[a,b],sample_scope=[sample(C,a),sample(C,b)],ground_surface=ground,ground_object=sg['object'],ground_material=sg.get('material'),steps=steps,authority='NATIVE_CONTACT_CANDIDATES_ONLY')
        else:need(not any(k in T for k in ('route','carry_request')),'unexpected unbound native carry')
        need(T['phases']==exact_ph and T['calibration']==lp.get('load_calibration') and T['lift_height_m']==lp.get('lift_height_m') and T['destination_surface']==pp.get('destination_surface') and T['destination_m'][::2]==pp.get('destination_xz'),'native transport phases, source calibration or destination differ from exact staged action')
        dest=T['destination_surface'];orig=T['source_surface']
        need(dest in surfaces and dest in st_surf and orig in surfaces and orig in st_surf,'unknown source/destination support')
        need(surfaces[dest]['object']==st_surf[dest]['object'] and surfaces[dest].get('material')==st_surf[dest].get('material') and same(surfaces[dest]['local'],st_surf[dest]['local']),'destination material or geometry differs from current source stage')
        finite_data=json.loads(json.dumps(dict(surfaces=[surfaces[s] for s in {orig,dest}],objects=[objects[o] for o in {surfaces[s]['object'] for s in {orig,dest}}]),allow_nan=False));f0=AIR.finite_floor(finite_data,orig);f1=AIR.finite_floor(finite_data,dest);at=props[obj]['at'];need(at['surface']==orig and same(T['source_m'],[at['p'][0],f0[0],at['p'][1]]) and abs(T['destination_m'][1]-f1[0])<1e-6,'prop placement does not meet exact finite receiver plane')
        support=surfaces[dest];target=motion['things'][obj];mass=target['mass_kg'];need(type(mass) in (int,float) and mass>0,'unknown prop mass')
        obj_material=props[obj].get('material','not stated');measured_surfaces=[x for x in surfaces.values() if x.get('object')==obj];need(measured_surfaces and all(x.get('material','not stated')==obj_material for x in measured_surfaces),'object surface material differs from exact staged prop')
        tr=PT.trajectory(C,T['source_m'],T['destination_m'],T['lift_height_m'],T['phases'],mass,route=T.get('route'))
        trans=objects[obj]['transforms'];need(len(trans)==C.samples_n and same([x['p'] for x in trans],tr['pos']),'actual object positions differ from exact continuous transport')
        track=target.get('transport_load_track');need(isinstance(track,list) and [x['i'] for x in track]==list(range(C.samples_n)),'complete actual native load track missing')
        need(same([x['hand_on_prop_N'] for x in track],tr['hand'],1e-8) and same([x['prop_on_hand_N'] for x in track],-tr['hand'],1e-8) and same([x['support_normal_N'] for x in track],tr['base'],1e-8) and same([x['prop_accel_mps2'] for x in track],tr['acc'],1e-8),'native object load/acceleration differs from exact continuous solve')
        ph=T['phases'];i=ph['lower'][1];u=ph['unload'][1];need(requests[T['place_request']]['i'][0]<=i<=requests[T['place_request']]['i'][1],'place contact onset outside source action scope')
        states=target['grip_state'];state=lambda k:[x for x in states if x['i'][0]<=k<=x['i'][1]]
        now,prior=state(i),state(i-1);need(len(now)==len(prior)==1 and now[0]['holder']==actor and now[0]['support']==dest and prior[0]['holder']==actor and prior[0]['support'] is None,'wrong exact destination support acquisition')
        expected={'prop_load_taken':(ph['take_load'][1],orig),'prop_lifted':(ph['raise'][0]+1,None),'prop_placed':(i,dest),'prop_load_released':(u,dest)}
        if carry:
            a,b=carry['scope']
            need(all(len(state(k))==1 and state(k)[0]['holder']==actor and state(k)[0]['support'] is None for k in range(a,b+1)),'missing continuous held native carry state')
            expected.update(prop_carry_started=(a,None),prop_carry_ended=(b,None))
        ev=[]
        for kind,(tick,surf) in expected.items():
            hits=[j for j,x in enumerate(target['events']) if x['kind']==kind];need(len(hits)==1,'missing or repeated exact prop load event '+kind);j=hits[0];x=target['events'][j]
            need(x['i']==tick and x['actor']==actor and x['hand']==g['side'] and x['support']==surf,'prop event onset/actor/material support mismatch')
            ev.append(f'{obj}:event:{j}')
        for j,x in enumerate(target['events']):
            if x['kind'] not in ('grasp_acquired','grasp_released'):continue
            expected_i=g['hold'][0] if x['kind']=='grasp_acquired' else g['hold'][1]+1
            need(x['i']==expected_i and x['actor']==actor and x['hand']==g['side'] and x['support']==(orig if x['kind']=='grasp_acquired' else dest),'grasp event differs from exact transport')
            ev.append(f'{obj}:event:{j}')
        # Actual bounded solver has zero contact velocity and progressive
        # support transfer. No physical impulse or actual quiet audio claim.
        need(np.linalg.norm(tr['vel'][i])<1e-9 and abs(tr['base'][i])<1e-8 and abs(tr['base'][u]-mass*PT.G)<1e-8 and np.all(np.diff(tr['base'][i:u+1])>=-1e-9),'placement not smooth support uptake')
        text=' '.join(events[e]['quote'] for e in source)
        material=support.get('material')
        ids=[gid]
        for k,c in contacts.items():
            if k==gid or c['a'].get('actor')!=actor or c['b'].get('object')!=obj:continue
            side=g['side'];patch=c['a'].get('patch','');ticks=c['i'];s=surfaces.get(c['b'].get('surface'),{})
            pair=(patch in [side+'palm']+[side+x+'_pad' for x in ('thumb','index','middle','ring','little')] and s.get('object')==obj and c['mode']=='touch')
            bounded=type(ticks.get('acquire')) is int and g['hold'][0]<=ticks['acquire']<=g['hold'][1]
            if (c.get('contact_kind') in ('grasp_transition','edge_brush') and c.get('contact_parent') in (None,gid)) or (pair and bounded):ids.append(k)
        result.append(dict(id='controlled-placement:'+gid,actor=actor,prop=obj,grip=gid,source_events=source,source_action_ids=sorted(src_actions),native_object_events=ev,nonbearing_contact_ids=ids,contact_i=i,contact_sample=sample(C,i),unload_samples=[sample(C,i),sample(C,u)],support=dest,support_material=material,object_material=obj_material,contact_velocity_mps=0.0,mass_kg=mass,support_normal_N_start=0.0,support_normal_N_end=mass*PT.G,explicit_sound_lexical_guard=bool(AUDIO.search(text)),status='NO_IMPULSE_IN_SUPPORTED_NUMERIC_MODEL',authority='PROPOSED_NO_ADDED_IMPACT_REVIEW_ONLY',**({'carry':carry} if carry else {})))
    return result

def weather_candidate(raw,pins,tracks):
    """Rederive actual authored numeric collector tracks, then causal proposed
    rain/cessation/runoff windows. No weather approval or exact acoustics."""
    need(PR.verify(raw,pins,tracks)=='NEEDS REVIEW','wrong actual precipitation candidate')
    D=PR.pinread(raw,pins);M=D['motion'];spec=D['spec'];C=MotionClock.from_motion(M);N=sample(C,C.terminal_i);rows=tracks['rows'];out=[]
    schedule=tracks['event_schedule'];births=by(tracks['births']);hits=tracks['collector_arrivals'];drain=tracks['outlet_discharge']
    # The diagnostic transport intentionally admits independently authored
    # event times within the source action window. They are not the exact
    # source plan effect. Preserve both clocks; never retime either.
    from grey3d.motion3_clock import exact_index,rational
    plan=D['plan'];scale=exact_index(C.hz/rational(plan['timing']['hz'],positive=True),'source weather effect clock')
    actions={a['event']:a for a in plan['actions'] if a['role']=='told'}
    need(C.terminal_i==plan['timing']['frames']*scale,'source weather/native duration differs')

    # Existing solver owns analytic crossing times. Ceil to first PCM sample
    # not before the potential physical crossing; no acoustic propagation assumed.
    def arrival_time(x):
        a=Fraction(x['step_i'],1)/C.hz+Fraction(str(x['offset_s']))
        need(0<=a<=C.duration,'arrival outside exact motion scope')
        return a
    def arrival(x):return min(N,math.ceil(arrival_time(x)*RATE))
    # Receiver arrivals have two independent identities: which original
    # emission gave birth to the parcel, and which current precipitation
    # phase received it. A later rain onset does not destroy an older parcel,
    # nor can an earlier rain_stop own all later off/on phases.
    from bisect import bisect_right
    transitions=[e for e in schedule if e['verb'] in ('rain','rain_stop')]
    ticks=[e['i'] for e in transitions];times=[C.time(i) for i in ticks]
    phase_receipts={e['event']:[] for e in transitions};seen=set()
    for hit in hits:
        h=arrival_time(hit);birth=births[hit['id']]
        k=bisect_right(times,h)-1
        need(k>=0 and C.time(birth['born_i'])<=h and hit['id'] not in seen,'receiver arrival outside emitted parcel/phase lifecycle')
        seen.add(hit['id'])
        phase_receipts[transitions[k]['event']].append(dict(parcel=hit['id'],source_rain_event=birth['source_event'],sample=arrival(hit),terminal_only=h==C.duration))
    need(sum(len(v) for v in phase_receipts.values())==len(hits),'incomplete receiver arrival phase partition')
    phase_end={e['event']:ticks[j+1] if j+1<len(ticks) else C.terminal_i for j,e in enumerate(transitions)}
    proposed_shots=[];cursor=0
    for shot in plan['shots']:
        lo,hi=[x*scale for x in shot['f']]
        need(lo==cursor<hi<=C.terminal_i,'wrong exact proposed source shot partition for weather phase')
        proposed_shots.append((shot['id'],lo,hi));cursor=hi
    need(cursor==C.terminal_i,'incomplete proposed source shot partition for weather phase')
    for idx,e in enumerate(schedule):
        i=e['i'];kind=e['verb'];material=spec['receiver_material']['name']
        a=actions[e['event']];T=plan['timing']['actions'][a['id']]
        lo,hi=[x*scale for x in T['f']];effect=T['effect']*scale
        need(0<=lo<=effect<=hi<=C.terminal_i and lo<=i<hi,'source weather action/effect outside exact native clock')
        aligned=i==effect
        base=dict(event=e['event'],kind=kind,source=e['source'],native_i=i,
                  source_effect_i=effect,source_sample=sample(C,effect),
                  source_window_samples=[sample(C,lo),sample(C,hi)],
                  model_event_i=i,model_event_sample=sample(C,i),
                  model_minus_source_samples=sample(C,i)-sample(C,effect),
                  source_effect_aligned=aligned,
                  status='HOLD_DIAGNOSTIC_WEATHER_ACOUSTICS' if aligned else 'HOLD_WEATHER_MODEL_CLOCK_DIFFERS_FROM_SOURCE')
        suffix='' if aligned else '; authored model event differs from exact source-plan effect; no source timing adoption'
        if e['event'] in phase_receipts:
            receipts=phase_receipts[e['event']]
            prior=sorted({x['source_rain_event'] for x in receipts})
            z=phase_end[e['event']]
            cuts=[dict(shot=sid,native_range=[max(i,lo),min(z,hi)],
                samples=[sample(C,max(i,lo)),sample(C,min(z,hi))],
                no_new_cue=True) for sid,lo,hi in proposed_shots if max(i,lo)<min(z,hi)]
            need(sum(f['native_range'][1]-f['native_range'][0] for f in cuts)==z-i,'weather phase missing exact proposed cut coverage')
            base.update(model_precipitation_phase_i=[i,z],
              model_precipitation_phase_samples=[sample(C,i),sample(C,z)],
              proposed_source_shot_fragments=cuts,actual_camera_or_scene_receiver_verified=False,
              phase_receiver_arrivals=receipts,
              phase_arrival_source_counts={key:sum(x['source_rain_event']==key for x in receipts) for key in prior},
              phase_scope='HALF_OPEN_MODEL_TRANSITION_INTERVAL_WITH_TERMINAL_ARRIVAL_METADATA_ONLY')
        if kind=='rain':
            hit=[arrival(x) for x in hits if births[x['id']]['source_event']==e['event']]
            windows=[min(hit),min(N,max(hit)+1)] if hit and min(hit)<N else None
            out.append(dict(base,possible_receiver_activity=windows,material=material,receiver=tracks['receiver_surface'],reason='weighted liquid parcel arrivals, candidate bed only; no individual drops, true source field or acoustic onset measured'+suffix))
        elif kind=='rain_stop':
            previous=next((z for z in reversed(schedule[:idx]) if z['verb']=='rain'),None);need(previous is not None,'rain stop lacks exact previous source rain')
            end=phase_end[e['event']]
            need(not any(i<=x['born_i']<end for x in tracks['births']),'rain emission persists inside exact stopped phase')
            post=[x['sample'] for x in receipts]
            # PCM windows cannot extend past the next rain onset merely
            # because rounding a crossing up lands on its boundary.
            audible_end=sample(C,end);inside=[x for x in post if x<audible_end]
            out.append(dict(base,poststop_receiver_arrival_count=len(post),last_possible_receiver_sample=max(post) if post else None,
                possible_receiver_activity=[min(inside),min(audible_end,max(inside)+1)] if inside else None,
                boundary_or_terminal_arrivals_without_in_phase_sample=len(post)-len(inside),material=material,receiver=tracks['receiver_surface'],
                reason='emission off phase retains all earlier surviving parcels until next rain onset; no restarted bed, instantaneous sound cutoff or actual acoustics inferred'+suffix))
        elif kind=='runoff':
            spans=[x['i'] for x in drain if x['source_event']==e['event'] and x['mass_kg']>0];window=[sample(C,min(x[0] for x in spans)),sample(C,max(x[1] for x in spans))] if spans else None
            out.append(dict(base,possible_receiver_activity=window,material=material,receiver=tracks['receiver_surface'],reason='positive candidate outlet discharge only; no actual downstream material/acoustic proof'+suffix))
        else:raise ValueError('unsupported precipitation event')
    return out

def protect_candidate_window(window,slots,film_samples):
    """Exact sample-domain planned voice protection, never measured silence."""
    if window is None:return dict(candidate_sample_window=None,voice_intersections=[],outside_declared_voice_slots=[],quiet_verified=False)
    a,b=window;need(type(a) is int and type(b) is int and 0<=a<b<=film_samples,'invalid candidate sample window')
    out=[];gaps=[];cursor=a;seen=set();prev=0
    for s in sorted(slots,key=lambda x:x['samples']):
        lo,hi=s['samples'];need(s['id'] not in seen and type(lo) is int and type(hi) is int and prev<=lo<hi<=film_samples,'invalid/overlapping protected voice slots')
        seen.add(s['id']);prev=hi
        x,y=max(a,lo),min(b,hi)
        if x>=y:continue
        if cursor<x:gaps.append([cursor,x])
        out.append(dict(slot=s['id'],kind=s['kind'],samples=[x,y]));cursor=y
    if cursor<b:gaps.append([cursor,b])
    return dict(candidate_sample_window=[a,b],voice_intersections=out,outside_declared_voice_slots=gaps,quiet_verified=False)

def wind_source_links(plan,motion,events,actions,field,cues,slots):
    """Source gust and persistent bed are distinct; overlap is not causation.
    Wind-1 only carries an authored source quote (not source unit ID), so
    duplicate source quotes fail closed. A source gust must uniquely bind
    exact event onset + attached native transition, not mere nonzero wind.
    """
    from grey3d.motion3_clock import rational,exact_index
    C=MotionClock.from_motion(motion);N=sample(C,C.terminal_i)
    scale=exact_index(C.hz/rational(plan['timing']['hz'],positive=True),'source wind action clock')
    need(C.terminal_i==plan['timing']['frames']*scale,'source wind/native duration differs')
    F=field['provenance']['transitions'] if field is not None else dict(events=[],gusts=[],ramps=[])
    rows=[]
    for eid,e in events.items():
        if e['actor']!='world' or e['verb'] not in ('gust','calm'):continue
        a=actions[eid];T=plan['timing']['actions'][a['id']];effect=T['effect']*scale;lo,hi=[x*scale for x in T['f']]
        need(0<=lo<=effect<=hi<=C.terminal_i,'source wind effect outside exact action')
        base=dict(source_event=eid,action=a['id'],source=a['prov'],source_effect_i=effect,source_effect_sample=sample(C,effect),source_window=[lo,hi],
          field_event=None,cue_links=[],status='HOLD_UNBOUND_SOURCE_WIND',quiet_verified=False)
        # No source-specific exact onset for pre-existing or continuing wind.
        if e.get('already'):
            rows.append(dict(base,reason='continuing source wind has no independently measured onset'));continue
        if sum(x['quote']==e['quote'] for x in events.values())!=1:
            rows.append(dict(base,reason='wind native contract quote does not uniquely identify source event'));continue
        kind='gust' if e['verb']=='gust' else 'settle'
        candidates=[x for x in F['events'] if x['kind']==kind and x['source']==e['quote']]
        if len(candidates)!=1:
            rows.append(dict(base,reason='no unique source-quote-bound canonical wind event'));continue
        ev=candidates[0];start,end=ev['i']
        tr=[x for x in F['gusts'] if x['event_id']==ev['id']]
        ramps=[x for x in F['ramps'] if x['event_id']==ev['id']]
        onset=min([x['at_i']-1 for x in tr]+[x['i'][0] for x in ramps]+[C.terminal_i+1])
        if not (start==effect==onset<end<=hi):
            rows.append(dict(base,reason='candidate field transition/window differs from exact source effect clock'));continue
        # Canonical wind contracts assign every changed tick to exactly
        # one transition. An overlapping event envelope is not ownership:
        # another event's speed rise/settle cannot satisfy this source gust.
        ramp_owner={x['id']:x['event_id'] for x in F['ramps']}
        ownership={x['i']:x['id'] if x['kind']=='gust' else ramp_owner[x['id']] for x in F['changes']}
        need(len(ownership)==len(F['changes']),'duplicate canonical native wind transition ownership')
        foreign=sorted(i for i,owner in ownership.items() if start<i<=end and owner!=ev['id'])
        if foreign:
            rows.append(dict(base,reason='overlapping foreign native wind transition cannot satisfy exact source event',foreign_transition_ticks=foreign));continue
        V=field['samples'];velocity=[x['velocity_mps'] for x in V[start:end+1]]
        if e['verb']=='calm':
            # A calm transition is field evidence, not proof of quiet audio.
            if math.hypot(*velocity[-1])!=0 or not any(math.hypot(*v)>0 for v in velocity[:-1]):
                rows.append(dict(base,reason='settle event has no positive-to-calm transition'));continue
        elif not any(math.hypot(*v)>math.hypot(*velocity[0]) for v in velocity[1:]):
            rows.append(dict(base,reason='gust event has no positive speed increase from its initial state'));continue
        selected=[]
        if e['verb']=='gust':
            for q in cues:
                if q['kind']!='wind' or q['cause']['type']!='wind':continue
                x,y=max(sample(C,start),q['samples'][0]),min(sample(C,end),q['samples'][1])
                if x<y:
                    selected.append(dict(cue=q['id'],scope=protect_candidate_window([x,y],slots,N)))
        rows.append(dict(base,field_event=ev['id'],field_scope=[start,end],cue_links=selected,
            status='HOLD_EXACT_MODEL_TRANSITION_NOT_ACOUSTIC',reason='exact authored field transition only; continuous bed not exact audible onset, no silence/rights/listening approval'))
    # Whole cue ID overlap is not whole continuous-bed source ownership.
    # Partition the existing single bed in sample space. Do not schedule any
    # new sound, restart the bed at a cut, or invent attribution for the
    # pre/post gust tail. Shared claims remain ambiguous rather than additive.
    bed_coverage=[]
    for q in cues:
        if q['kind']!='wind':continue
        a,b=q['samples'];need(type(a) is int and type(b) is int and 0<=a<b<=N,'invalid exact wind bed sample scope')
        claims=[(r['source_event'],h['scope']['candidate_sample_window']) for r in rows for h in r['cue_links'] if h['cue']==q['id']]
        need(all(a<=w[0]<w[1]<=b for _,w in claims),'wind source fragment outside existing bed')
        boundaries=sorted({a,b,*[v for _,w in claims for v in w]})
        fragments=[]
        for x,y in zip(boundaries,boundaries[1:]):
            owners=sorted({event for event,w in claims if w[0]<=x<y<=w[1]})
            fragments.append(dict(samples=[x,y],source_event_ids=owners,
              status='EXACT_MODEL_SOURCE_FRAGMENT_NOT_ACOUSTIC' if len(owners)==1 else 'HOLD_SHARED_SOURCE_WIND_FRAGMENT' if owners else 'HOLD_UNBOUND_SOURCE_WIND_FRAGMENT',
              voice_protection=protect_candidate_window([x,y],slots,N),continuous_bed_no_restart=True,scheduled=False))
        need(sum(z['samples'][1]-z['samples'][0] for z in fragments)==b-a,'incomplete exact continuous wind bed source partition')
        bed_coverage.append(dict(cue=q['id'],samples=[a,b],fragments=fragments,
             fully_source_bound=all(len(z['source_event_ids'])==1 for z in fragments),
             quiet_verified=False,production_eligible=False))
    return dict(source_links=rows,bed_coverage=bed_coverage,
         unbound_bed_cues=[x['cue'] for x in bed_coverage if any(not z['source_event_ids'] for z in x['fragments'])],
         wholly_unbound_bed_cues=[x['cue'] for x in bed_coverage if all(not z['source_event_ids'] for z in x['fragments'])],
         ambiguous_bed_cues=[x['cue'] for x in bed_coverage if any(len(z['source_event_ids'])>1 for z in x['fragments'])],
         quiet_verified=False,production_eligible=False)

def grounded_landings(plan,stage,motion,events,actions,skeletons):
    """Exact bounded stationary two-foot model; no actual acoustic event.
    One landing occurrence owns both proximal foot contacts. Do not assign
    two independent gait sounds or infer a body collision/impulse.
    """
    from motion import grounded_jump as GJ
    from grey3d.motion3_clock import rational,exact_index
    from character import skeleton as SK
    from finish.xsheet import Motion
    C=MotionClock.from_motion(motion);M=Motion(motion)
    scale=exact_index(C.hz/rational(plan['timing']['hz'],positive=True),'source jump clock')
    contacts=by(motion.get('contacts',[]));surfaces=by(motion.get('surfaces',[]));st_surf=by(stage['surfaces']);objects=by(motion['objects'])
    out=[];used=set()
    for rq in stage['requests']:
        if rq['verb']!='grounded_jump':continue
        r=rq['params']['grounded_jump'];a_id=rq['id'];actor=rq['actor'];matched=[eid for eid,a in actions.items() if a['id']==a_id]
        need(len(matched)==1 and events[matched[0]]['actor']==actor and events[matched[0]]['verb']=='jump','missing exact source jump')
        eid=matched[0];source=actions[eid];P=GJ.source(plan,source,r)
        exact={k:[i*scale for i in v] for k,v in P.items()}
        need(rq['phases']==exact and rq['i']==[i*scale for i in plan['timing']['actions'][a_id]['f']],'stale exact source jump phase clock')
        take,land=exact['flight'];need(0<take<land<C.terminal_i and land==plan['timing']['actions'][a_id]['effect']*scale,'wrong exact source landing effect')
        sid=r['surface'];need(sid in surfaces and sid in st_surf,'unknown exact landing receiver');sf=surfaces[sid];ss=st_surf[sid]
        need(sf['object']==ss['object'] and sf.get('material')==ss.get('material') and same(sf['local'],ss['local']),'landing surface differs from exact stage')
        obj=objects[sf['object']];st_obj=next((q for q in stage['objects'] if q['id']==obj['id']),None)
        need(st_obj and obj['static'] is True and st_obj['static'] is True and len(obj['transforms'])==1 and same(obj['transforms'][0]['p'],st_obj['p']) and same(obj['transforms'][0]['q'],st_obj['q']),'foreign landing receiver transform')
        floor=AIR.finite_floor(dict(surfaces=[sf],objects=[obj]),sid)
        need(actor in skeletons and motion['skeletons'][actor]['sha256']==r['rig_sha256'],'missing native landing rig identity')
        sk=SK.Skeleton(skeletons[actor]);support={s:[] for s in 'LR'};related=[]
        for cid,c in contacts.items():
            if c['a'].get('actor')!=actor:continue
            lo,_,hi=M.contact_span(c)
            if max(lo,take)>min(hi,land):continue
            p=c['a'].get('patch')
            if p in ('Lsole','Rsole') and c['mode']=='plant':
                need(c['a']['part']==p[0]+'foot' and c['b'].get('surface')==sid and c['b'].get('object')==sf['object'],'foreign native landing sole/receiver')
                need(not (lo<land and hi>take),'planted sole crosses airborne interval')
                support[p[0]].append((cid,lo,hi))
            elif c['mode'] in ('plant','grip','slide'):
                need(not(max(take+1,lo)<=min(land-1,hi)),'unexpected bearing/contact through flight')
            if lo==land:
                need(c['b'].get('surface')==sid and c['b'].get('object')==sf['object'] and p in ('Lsole','Rsole','Lheel','Rheel','Lball','Rball','Ltoe','Rtoe'),'unbound same-tick landing contact')
                related.append(cid)
        feet=[]
        for side,rr in support.items():
            before=[x for x in rr if x[1]<=take==x[2]];after=[x for x in rr if x[1]==land]
            need(len(before)==len(after)==1 and after[0][0] not in used,'missing/repeated actual same-tick sole landing')
            used.add(after[0][0]);feet.append(dict(side=side,release_contact=before[0][0],landing_contact=after[0][0]))
        # Independently read actual posed material patch vertices. The
        # recorded solver wrench is provisional, not calibrated acoustic force.
        tracks={s:[] for s in 'LR'}
        for i in range(take,land+1):
            row=motion['samples'][i]['actors'][actor];P,F=sk.fk_local(row['root'],row['local'],frames=True)
            need(set(P)==set(row['joints']) and max(np.linalg.norm(P[j]-np.asarray(row['joints'][j])) for j in P)<1e-5,'actual landing FK differs from native joints')
            for s in 'LR':
                patch=sk.patch(s+'sole',P,F);tracks[s].append(np.asarray(patch['points'],float))
        for f in feet:
            pts=np.asarray(tracks[f['side']]);need(np.isfinite(pts).all(),'nonfinite material sole trajectory')
            for k in (0,-1):
                need(np.max(np.abs(pts[k,:,1]-floor[0]))<=.001 and all(AIR.inside(v.tolist(),floor) for v in pts[k]),'actual sole vertices do not meet finite receiver plane')
            need(np.max(np.linalg.norm(pts[-1]-pts[0],axis=1))<=.003,'stationary landing moved material sole')
            clear=np.min(pts[:,:,1]-floor[0],axis=1);need(np.max(clear[1:-1])>.005,'no actual raised sole clearance')
            need(np.min(clear)>=-.001,'native landing sole penetrates receiver')
            f.update(prelanding_normal_closing_mps=float((pts[-2,:,1].mean()-pts[-1,:,1].mean())*C.hz),maximum_clearance_m=float(np.max(clear)))
        witness=motion.get('solver',{}).get('grounded_jump_witness',{}).get(a_id)
        need(witness and witness['takeoff_i']==take and witness['landing_i']==land and witness['status']=='PROVISIONAL_NUMERIC_JUMP' and witness['production_eligible'] is False,'missing current native model landing witness')
        rows=[q for q in witness['support_wrench'] if land<=q['i']<=exact['absorb'][1]]
        need([q['i'] for q in rows]==list(range(land,exact['absorb'][1]+1)) and all(type(q['normal_N']) in (float,int) and math.isfinite(q['normal_N']) and q['normal_N']>=0 for q in rows),'missing bounded landing model load history')
        state=[q for q in motion['state'][actor] if q.get('request')==a_id]
        need(len(state)==1 and state[0]['action']=='grounded_jump' and state[0]['i']==rq['i'],'wrong actual grounded jump action')
        out.append(dict(id='grounded-landing:'+a_id,source_event=eid,action=a_id,actor=actor,source_window=rq['i'],takeoff_i=take,landing_i=land,landing_sample=sample(C,land),absorb_samples=list(map(lambda i:sample(C,i),exact['absorb'])),receiver=dict(surface=sid,object=sf['object'],material=sf.get('material')),feet=feet,related_contact_ids=related,native_provisional_normal_N_range=[min(x['normal_N'] for x in rows),max(x['normal_N'] for x in rows)],native_model_load_provenance='SOLVER_PROVISIONAL_WRENCH_NOT_RECALIBRATED_BY_SOUND_CHECKER',measured_acoustic_force=None,actual_audibility=None,status='HOLD_SIMULTANEOUS_LANDING_REQUIRES_ONE_INDEPENDENT_ACOUSTIC_EVENT_REVIEW',production_eligible=False))
    return out

def relative_slide(motion,contact,skeleton):
    """Reproject exact material patch in moving receiver-local coordinates.
    No acoustic force, timbre or gain inferred; current known native geometry
    only. Conservative full planar patch support is required for this model.
    """
    from character import skeleton as SK
    from finish.xsheet import Motion
    from world.visibility_worker import rotation
    C=MotionClock.from_motion(motion);M=Motion(motion);a,b=contact['a'],contact['b']
    need(contact['mode']=='slide','not a native sliding contact')
    actor=a['actor'];p=a['patch'];sk=SK.Skeleton(skeleton)
    need(p in sk.patches and sk.patches[p]['part']==a['part'],'foreign exact material patch')
    surfaces=by(motion['surfaces']);objects=by(motion['objects']);sf=surfaces[b['surface']]
    need(sf['object']==b['object'],'foreign slide receiver object')
    obj=objects[sf['object']];tr=obj['transforms'];need(len(tr)==(1 if obj['static'] else C.samples_n),'incomplete receiver transform clock')
    lo,_,hi=M.contact_span(contact);need(hi>lo,'zero duration sliding contact')
    # Native local receiver may move or rotate. The current bounded model
    # only handles a finite convex planar polygon, not inferred texture/cloth.
    Q=np.asarray(sf['local'],float);need(Q.ndim==2 and Q.shape[1]==3 and 3<=len(Q)<=128 and np.isfinite(Q).all(),'invalid finite receiver polygon')
    n=np.cross(Q[1]-Q[0],Q[2]-Q[0]);norm=np.linalg.norm(n);need(norm>1e-8,'degenerate receiver geometry');n/=norm
    need(np.max(np.abs((Q-Q[0])@n))<=1e-6,'nonplanar receiver geometry')
    edges=np.roll(Q,-1,axis=0)-Q;need(np.min(np.linalg.norm(edges,axis=1))>1e-8,'degenerate receiver edge')
    v=Q[None,:,:]-Q[:,None,:];cross=np.cross(edges[:,None,:],v)@n
    need(np.all(cross>=-1e-8),'nonconvex or invalid receiver polygon')
    trace=[];max_plane_error=0.;max_edge_overrun=0.;min_normal_alignment=1.
    for i in range(lo,hi+1):
        row=motion['samples'][i]['actors'][actor];P,F=sk.fk_local(row['root'],row['local'],frames=True)
        need(set(P)==set(row['joints']) and max(np.linalg.norm(P[j]-np.asarray(row['joints'][j])) for j in P)<1e-5,'actual native slide FK differs')
        patch=sk.patch(p,P,F);t=tr[0 if obj['static'] else i];R=rotation(t['q']);pos=np.asarray(t['p'],float)
        need(pos.shape==(3,) and np.isfinite(pos).all(),'invalid receiver motion')
        V=(np.asarray(patch['points'])-pos)@R;center=(np.asarray(patch['center'])-pos)@R
        err=float(np.max(np.abs((V-Q[0])@n)));max_plane_error=max(max_plane_error,err)
        inward=(np.cross(edges[None,:,:],V[:,None,:]-Q[None,:,:])@n)/np.linalg.norm(edges,axis=1)
        overrun=max(0.,float(-np.min(inward)));max_edge_overrun=max(max_edge_overrun,overrun)
        align=float(-np.dot(np.asarray(patch['normal'])@R,n));min_normal_alignment=min(min_normal_alignment,align)
        trace.append(center-n*float((center-Q[0])@n))
    z=np.asarray(trace);delta=np.diff(z,axis=0);steps=np.linalg.norm(delta,axis=1);net=float(np.linalg.norm(z[-1]-z[0]));extent=float(np.max(np.linalg.norm(z-z[0],axis=1)))
    # Existing SUP-06 planted drift bound (3 cm), not acoustic threshold.
    from gates import support as SUP
    need(extent>SUP.DRIFT[0],'no independently measurable slide beyond planted drift; receiver motion alone is not scrape')
    need(max_plane_error<=.001 and max_edge_overrun<=.001 and min_normal_alignment>=.99,'actual relative sliding patch lacks complete finite planar contact')
    speed=steps*float(C.hz);load=contact.get('load')
    return dict(contact=contact['id'],actor=actor,part=a['part'],patch=p,receiver=dict(surface=sf['id'],object=obj['id'],material=sf.get('material'),friction=sf.get('friction')),native_scope=[lo,hi],sample_scope=[sample(C,lo),sample(C,hi)],duration_s=float(C.time(hi)-C.time(lo)),receiver_relative_path_m=float(steps.sum()),receiver_relative_net_m=net,receiver_relative_displacement_local_m=(z[-1]-z[0]).tolist(),receiver_relative_extent_m=extent,relative_tangential_velocity_mps_range=[float(speed.min()),float(speed.max())],maximum_plane_error_m=max_plane_error,maximum_edge_overrun_m=max_edge_overrun,minimum_normal_alignment=min_normal_alignment,native_load_claim=load,pressure_provenance='NATIVE_CONTACT_LOAD_CLAIM_NOT_MEASURED_PRESSURE',actual_contact_pressure_Pa=None,actual_acoustic_force=None,actual_timbre=None,actual_audibility=None,authority='NATIVE_RELATIVE_GEOMETRY_ONLY_NOT_ACOUSTIC_EVIDENCE')

def sliding_occurrences(plan,stage,motion,events,actions,skeletons):
    """Group primary same-foot slide and exact auxiliary patch intersections.
    Source actions may not fabricate missing prop/clothing contact tracks.
    Unsupported moving/surface/pressure/source roles remain explicit holds.
    """
    from finish.xsheet import Motion
    from grey3d.motion3_clock import rational,exact_index
    C=MotionClock.from_motion(motion);M=Motion(motion);scale=exact_index(C.hz/rational(plan['timing']['hz'],positive=True),'source slide clock')
    primary=[x for x in motion.get('contacts',[]) if x['mode']=='slide' and x['a'].get('patch') in ('Lsole','Rsole')]
    all_slides=[x for x in motion.get('contacts',[]) if x['mode']=='slide'];surfaces=by(motion['surfaces']);stage_surfaces=by(stage['surfaces']);requests=by(stage['requests']);used=set();out=[]
    for c in primary:
        actor=c['a']['actor'];sid=c['b']['surface'];lo,_,hi=M.contact_span(c);side=c['a']['patch'][0]
        need(actor in skeletons and sid in surfaces,'missing slide rig/receiver')
        ss=stage_surfaces.get(sid)
        if ss is not None:
            sf=surfaces[sid];need(ss['object']==sf['object'] and same(ss['local'],sf['local']) and ss.get('material')==sf.get('material') and ss.get('friction')==sf.get('friction'),'wrong exact staged slide receiver/material/friction')
            so=next((z for z in stage['objects'] if z['id']==sf['object']),None);no=next((z for z in motion['objects'] if z['id']==sf['object']),None)
            if so and so.get('static') is True:
                need(no and no['static'] is True and len(no['transforms'])==1 and same(no['transforms'][0]['p'],so['p']) and same(no['transforms'][0]['q'],so['q']),'wrong exact static slide receiver transform')
        matching=[(eid,r) for eid,r in actions.items() if events[eid]['actor']==actor and events[eid]['verb']=='slip' and r['id'] in requests and requests[r['id']]['verb']=='slip']
        exact=[]
        for eid,r in matching:
            q=requests[r['id']];clock=plan['timing']['actions'][r['id']]
            try:ph=MotionActions.phases(q)
            except MotionActions.Refused as e:raise ValueError('invalid exact staged source slip phases') from e
            if max(lo,ph['slide'][0])>=min(hi,ph['slide'][1]):continue
            need(q['actor']==actor and q['part']==side and q['i']==[x*scale for x in clock['f']] and ph['slide']==[lo,hi],'native slide scope/side differs from exact staged source action')
            need(lo==clock['effect']*scale,'native slide acquisition differs from exact source effect')
            state=[x for x in motion['state'][actor] if x.get('request')==q['id']]
            need(len(state)==1 and state[0]['action']=='slip' and state[0]['i']==q['i'],'foreign native slip state')
            exact.append(eid)
        need(len(exact)<=1,'ambiguous exact slide source action')
        geometry=relative_slide(motion,c,skeletons[actor])
        if exact:
            q=requests[actions[exact[0]]['id']];params=q.get('params') or {};mu=geometry['receiver']['friction'];T=geometry['duration_s']
            need(isinstance(mu,dict) and type(mu.get('value')) in (int,float) and math.isfinite(mu['value']) and mu['value']>0,'source slip lacks explicit receiver friction')
            distance=params.get('distance',mu['value']*9.81*T*T/2)
            need(type(distance) in (int,float) and math.isfinite(distance) and distance>0 and abs(distance-geometry['receiver_relative_net_m'])<=.001 and abs(distance-geometry['receiver_relative_path_m'])<=.001,'actual native slide distance differs from exact staged source metric')
            need(2*distance/(T*T)<=mu['value']*9.81+1e-8,'staged slide deceleration exceeds explicit receiver friction')
            if 'direction' in params:
                from world.visibility_worker import rotation
                o=next(x for x in motion['objects'] if x['id']==geometry['receiver']['object'])
                need(o['static'] is True,'source slip direction requires static receiver frame; moving receiver source calibration remains held')
                direction=np.asarray(MotionActions.heading(float(params['direction'])))@rotation(o['transforms'][0]['q'])
                need(same(np.asarray(geometry['receiver_relative_displacement_local_m'])/distance,direction,1e-2),'actual receiver-relative slide direction differs from exact authored metric')
        ids=[]
        for x in all_slides:
            if x['a'].get('actor')!=actor or x['a'].get('patch') not in (side+'sole',side+'heel',side+'ball',side+'toe') or x['b'].get('surface')!=sid or x['b'].get('object')!=c['b']['object']:continue
            i,_,j=M.contact_span(x)
            if max(i,lo)>min(j,hi):continue
            need(lo<=i<=j<=hi and x['id'] not in used,'overlapping or foreign slide patch episode')
            if x['a']['patch']==side+'sole':need(x['id']==c['id'],'duplicate primary slide')
            used.add(x['id']);ids.append(x['id'])
        out.append(dict(id='relative-slide:'+c['id'],source_event=exact[0] if exact else None,source_action=actions[exact[0]]['id'] if exact else None,native_geometry=geometry,related_contact_ids=ids,source_material_known=geometry['receiver']['material'] not in (None,'unknown','not stated'),status='HOLD_EXACT_NATIVE_SLIDE_ACOUSTIC_REVIEW_REQUIRED' if exact and ss is not None else 'HOLD_NO_EXACT_SOURCE_SLIDE_OR_STAGE_RECEIVER',actual_sound_scheduled=False))
    for c in all_slides:
        if c['id'] in used:continue
        out.append(dict(id='relative-slide:'+c['id'],source_event=None,source_action=None,native_geometry=None,related_contact_ids=[c['id']],source_material_known=False,status='HOLD_UNSUPPORTED_PROP_BODY_OR_AUXILIARY_SLIDE_WITHOUT_PRIMARY_CONTACT',actual_sound_scheduled=False))
    return out
