"""Source-bound loose-material gust response diagnostic, never physical adoption.
Uses canonical AIR and independently pinned wind input. A counterfactual removes
only a single isolated gust; it is a model contrast, not evidence of real force.
No contact impulse without a separate source-cause and measured contact law.
"""
from copy import deepcopy
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from world import source_state_effects as SSE, motion3_air as AIR, wind_adapter as W
from grey3d.motion3_clock import MotionClock, exact_index, rational

FORMAT='source-ambient-response-1'
need=AIR.require

def obligations(source, plan, reading):
    units,events,actions,independent=SSE.event_map(source,plan,reading)
    need(independent,'independently replayed source reading required')
    props={p['id']:p for p in plan['props']}
    compiled=SSE.compile_obligations(source,plan,reading)
    out=[]
    for eid,e in events.items():
        if e['actor']!='world' or e['verb']!='gust': continue
        a=actions[eid]; t=plan['timing']['actions'][a['id']]
        anchor=SSE.source_anchor(units,a['prov']['unit'],a['prov']['quote'],a['prov']['span'])
        parent=[r['id'] for r in compiled['obligations'] if r['field']=='wind_state' and r['event']==eid]
        need(len(parent)==1,'missing exact independent SSE wind obligation')
        for subject in e.get('affects',[]):
            p=props.get(subject)
            if p is None or p['kind']!='loose': continue
            # An exact semantic subject, not an observed parcel count.
            kind={'dust':'dust','leaf':'leaf'}.get(p['name'])
            out.append(dict(event=eid,action=a['id'],subject=subject,kind=kind,sse_obligation=parent[0],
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
    # Canonical wind source reconstruction may attach provenance to the same
    # numerical spec field. Compare native values, never silently replace spec.
    original=AIR.field(clock,spec['field']);adapted=AIR.field(clock,field)
    need(all(AIR.norm(AIR.sub(x,y))<=W.RAMP_TOL*max(1.,AIR.norm(y)) for x,y in zip(original,adapted)), 'AIR field differs from pinned native wind values')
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
    V=[list(x) for x in original]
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

# Existing runner snapshot + independent live manifest replay. No stage can
# treat these diagnostic groups as replacing rigid/native production identity.
KIND='source-ambient-response'
REQUEST='source-ambient-request-1'
RULES='source-ambient-response-2'
REGISTRY=[
 dict(id='SAR-01',family='world',department='world',purpose='exact source/SSE obligation, selected semantic group and native AIR/field replay',applies_to=['studio'],checker='world/source_ambient_response.py:gate',inputs=['story-source','story-reading','plan-2','motion','air-spec','air-tracks','wind-source','wind-pin','wind-contract','data'],unit='source-obligation',tolerance='exact source/clock/model replay',tolerance_source='registered exact bytes and canonical numerical AIR',severity='blocking',controls=['source_ambient_response:test_registered_worker'],faults=['source_ambient_response:test_registered_faults']),
 dict(id='SAR-02',family='world',department='world',purpose='isolated gust numeric causal contrast; unresolved empirical material, world and visual authority remain held',applies_to=['reaction','material'],checker='world/source_ambient_response.py:gate',inputs=['source-ambient-response'],unit='source-obligation',tolerance='AIR numeric resolution only; no physical/art authority',tolerance_source='same-model isolated perturbation replay',severity='blocking',controls=['source_ambient_response:test_actual_two_original_sources'],faults=['source_ambient_response:test_frozen_and_early'])
]

def build(entries,*,diagnostic=False):
    from world import record_worker as REC
    from motion import worker as MW
    need(diagnostic is True,'ambient response is diagnostic only')
    roles=(('source',('story-source','data'),('story-source-1',)),
      ('reading',('story-reading','data','reading'),('reading-1','readings-compared-1')),
      ('plan',('plan-2',),('plan-2',)),('motion',('motion',),('motion-3',)),
      ('spec',('air-spec',),(AIR.INPUT,)),('tracks',('air-tracks',),(AIR.OUTPUT,)),
      ('wind',('wind-source',),('wind-1',)),('contract',('wind-contract',),(W.CONTRACT,)),
      ('request',('data',),(REQUEST,)))
    ids={};d={}
    for role,kinds,fmts in roles:
        ids[role],d[role]=REC.pick(entries,kinds,fmts)
    p=[i for i,r in entries.items() if r['kind']=='wind-pin']
    need(len(p)==1,'exact one selected wind pin');ids['pin']=p[0];d['pin'],_=MW.read_json(entries,p[0],{'wind-pin'})
    need(len(set(ids.values()))==len(ids),'duplicate selected role')
    need(all(i in ids.values() or r['kind']=='code' for i,r in entries.items()),'extra selected semantic role')
    for child,parents in (('reading',['source']),('plan',['source','reading']),('motion',['plan']),
        ('spec',['plan']),('tracks',['motion','spec']),('wind',['motion','spec']),
        ('contract',['motion','wind']),('pin',['motion','wind','contract'])):
        REC.require_ancestors(entries,ids[child],[ids[x] for x in parents])
    _,raw=MW.read_json(entries,ids['wind'],{'wind-source'})
    wp=d['pin'];need(set(wp)=={'format','pin'} and wp['format']=='wind-adapter-pin-1','exact canonical registered wind pin wrapper required')
    wr=wp['pin']['source'];w=entries[ids['wind']]
    need(wr['id']==ids['wind'] and wr['version']==str(w['version']) and wr['sha256']==w['sha256'],'wind pin source identity differs from registered wind bytes/version')
    # Independent live register pins request bytes, even if author uses
    # canonical-content digest inside its proposal. The registered role and
    # all direct source records are separate immutable evidence.
    req=d['request'];need(set(req)=={'format','selected','proposal'} and req['selected']=={role:REC.pin(i,entries) for role,i in ids.items() if role!='request'},'stale exact selected request role refs')
    args=[d[x] for x in ('source','plan','reading','motion','spec','tracks')]
    out=derive(*args,raw,wp['pin'],d['contract'],req['proposal'],AIR.digest(req['proposal']))
    out['parents']={role:REC.pin(i,entries) for role,i in ids.items()}
    return out

def gate(c):
    from world import background_gate as G,background_plan as B
    from manifest import Manifest
    def row(rule,verdict,why,units):
        a=c.m.d['artifacts'].get(c.id,{})
        return dict(rule=rule,verdict=verdict,entity=c.id,unit='source-obligation',
          shot=a.get('shot') or 'all',frames=a.get('frames'),units=units if verdict=='PASS' else [],
          missing=units if verdict!='PASS' else [],observed=why,expected='exact independent source-bound numeric diagnostic; no physical or artistic authority',
          evidence=dict(kind='declared' if verdict=='NEEDS REVIEW' else 'measured',source='registered source, exact field and AIR replay',
              checker='world/source_ambient_response.py',checker_version=RULES,artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')))
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);declared=G.declared_paths(c);records=G.closure(m,c.id,declared)
        a=records[c.id][1]
        need(a['kind']==KIND and a['draft'] is True and records[c.id][0]==Path(c.file).resolve(),'wrong live ambient artifact')
        need(all(c.m.d['artifacts'].get(i)==q for i,(_,q) in records.items()),'stale manifest snapshot')
        entries={}
        for r in a['parents']:
            i=r['id'];path,q=records[i]
            entries[i]=dict(path=str(path),kind=q['kind'],version=q['version'],fingerprint=q['fp'],sha256=q['sha256'],draws=q.get('draws'),draft=q['draft'],parents=q['parents'])
        d=build(entries,diagnostic=True)
        need(AIR.digest(d)==AIR.digest(B.read(c.file)),'ambient registered receipt replay differs')
        need(a.get('shot') in (None,'all') and a.get('frames')==d['scope'],'wrong registered inclusive scope')
        need(G.closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,declared)==records,'registered source changed during replay')
        rows=[row('SAR-01','PASS','exact registered source, semantic group, SSE link and native replay',[c.id])]
        for x in d['rows']:
            verdict='FAIL' if x['numeric'].startswith('FAIL') else 'PASS' if x['numeric']=='MEASURED_MODEL_GUST_RESPONSE' else 'NEEDS REVIEW'
            rows.append(row('SAR-02',verdict,x['numeric'],[x['obligation']['event']+':'+x['obligation']['subject']]))
        rows.append(row('SAR-02','NEEDS REVIEW','source/native identity, material, force and visual authority remain held; no approved response or impulse',[c.id]))
        return rows
    except (Exception,SystemExit) as e: return [row('SAR-01','FAIL',str(e)[:250],[c.id])]

def main():
    import argparse
    from pathlib import Path
    from motion import worker as MW
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,e=MW.snapshot(a.inputs);d=build(e,diagnostic=a.diagnostic);MW.fresh(path,h,e)
        MW.atomic_output(Path(a.output),{'source-ambient-response.json':MW.canon(d)+b'\n'})
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0

if __name__=='__main__':
    import sys
    from pathlib import Path
    raise SystemExit(main())
