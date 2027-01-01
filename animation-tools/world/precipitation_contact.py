"""Source-bound collector contact incident-budget candidate, not splash solver.

Replay exact precipitation transport and the very same analytic impact crossing.
The weighted water parcel has a model incident momentum and kinetic energy.
These are not a measured force, duration, acoustic event, splash count, impulse
transfer to an actual body, or wetness model. Existing collector retains all
caught mass; emitting secondary drops would double-count mass without a new
transport solver. Never authorize splash/audio or replace physical holds.
"""
from world import precipitation as P, motion3_air as AIR
from world import precipitation_exposure as PPE
import math

FORMAT='precipitation-contact-budget-1'
need=P.need
EPS=1e-9

def derive(raw,pins,transport,*,stage=None,rigs=None,exposure=None):
    need(P.verify(raw,pins,transport)=='NEEDS REVIEW','exact numeric collector transport replay required')
    clock,dt,wind,events,spec,f,g,cells,area,stride,vel,dropmass,drag,initial,k,outlet=P.prepare(raw,pins)
    need((stage is None and rigs is None and exposure is None) or (stage is not None and rigs is not None and exposure is not None),'partial exposure evidence')
    if exposure is not None:
        replay=PPE.derive(raw,pins,transport,stage,rigs)
        need(P.exact(replay,exposure),'foreign or stale native exposure replay')
        blocked={x['parcel'] for x in replay['possible_interceptions']}
        geometry_unknown=any('unknown unmodelled object geometry' in h for h in replay['holds'])
    else:
        blocked=set();geometry_unknown=True
    births={r['id']:r for r in transport['births']}
    need(len(births)==len(transport['births']),'duplicate source water parcel')
    source_events={r['event']:r for r in events.values() if r['verb']=='rain'}
    arrivals=transport['collector_arrivals'];count=len(arrivals)
    need(count==len({e['id'] for e in arrivals}),'duplicate contact resets')
    n=max(1,math.ceil(dt*480));h=dt/n;out=[]
    for e in arrivals:
        b=births[e['id']];i=e['step_i'];src=source_events[b['source_event']]
        need(b['born_i']>=src['i'] and b['born_i']<=i<clock.terminal_i,'arrival before exact source rain birth or outside clock')
        need(e['surface']==spec['receiver_surface'] and e['mass_kg']==b['mass_kg'],'changed collector or mass identity')
        start=[p for p in transport['rows'][i]['particles'] if p['id']==e['id']]
        need(len(start)==1,'missing exact pre-contact weighted parcel state')
        r=start[0];p=tuple(r['position_m']);v=tuple(r['velocity_mps']);mass=r['mass_kg']
        hit=None
        for j in range(n):
            u=AIR.blend(wind[i],wind[i+1],(j+.5)/n)
            crossing=AIR.descending_crossing(p,v,g,u,dropmass,drag,h,f[0])
            if crossing:
                t,q,unc,uncertain=crossing
                need(not uncertain and AIR.edge_contact(q,f,unc),'unresolved finite receiver crossing')
                _,incident=AIR.free_step(p,v,g,u,dropmass,drag,t)
                hit=(j*h+t,q,incident);break
            p,v=AIR.free_step(p,v,g,u,dropmass,drag,h)
        need(hit is not None,'claimed arrival lacks analytic intersection')
        elapsed,q,incident=hit
        need(abs(elapsed-e['offset_s'])<1e-12 and AIR.norm(AIR.sub(q,e['position_m']))<EPS,'event differs from actual substep geometry/clock')
        need(incident[1]<0 and all(math.isfinite(x) for x in incident),'no finite descending pre-contact velocity')
        mom=AIR.mul(incident,mass);energy=.5*mass*AIR.dot(incident,incident)
        status=('HOLD_POSSIBLE_INTERCEPTION' if e['id'] in blocked else 'HOLD_UNKNOWN_GEOMETRY' if geometry_unknown else 'NUMERIC_FINITE_COLLECTOR_INCIDENT_ONLY')
        out.append(dict(id='collector-contact:'+e['id'],parcel=e['id'],source_event=b['source_event'],source=src['source'],surface=e['surface'],
             birth_i=b['born_i'],step_i=i,offset_s=elapsed,position_m=list(q),mass_kg=mass,incident_velocity_mps=list(incident),
             incident_momentum_kg_mps=list(mom),incident_normal_momentum_magnitude_Ns=-mom[1],incident_kinetic_energy_J=energy,
             modeled_retained_mass_kg=mass,secondary_emitted_mass_kg=0.,status=status,force_N=None,splash_authorized=False,audio_authorized=False))
    need(abs(sum(x['modeled_retained_mass_kg'] for x in out)-transport['rows'][-1]['collected_kg'])<=EPS,'collector arrival mass budget differs')
    return dict(format=FORMAT,source_pins=pins,transport_sha256=AIR.digest(transport),exposure_sha256=AIR.digest(exposure) if exposure is not None else None,
        scope=[0,clock.terminal_i],hz=transport['hz'],contacts=out,weighted_contact_count=count,
        collected_mass_kg=transport['rows'][-1]['collected_kg'],release=False,production_eligible=False,status='NEEDS REVIEW',
        holds=['author-inferred contact receiver, material and rainfall not empirical source proof','incident weighted parcel energy/momentum only; no contact time, force, wetness, splash, audio, or actor response approved','retained model has no secondary splash emission; changing that requires conservative mass/energy and native collision solver successor'])
def verify(raw,pins,transport,receipt,**kwargs):
    need(P.exact(derive(raw,pins,transport,**kwargs),receipt),'collector contact budget differs from exact independent replay')
    return 'NEEDS REVIEW'
