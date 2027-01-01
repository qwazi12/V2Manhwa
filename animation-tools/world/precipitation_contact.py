"""Source-bound collector contact incident-budget candidate, not splash solver.

Replay exact precipitation transport and the very same analytic impact crossing.
The weighted water parcel has a model incident momentum and kinetic energy.
These are not a measured force, duration, acoustic event, splash count, impulse
transfer to an actual body, or wetness model. Existing collector retains all
caught mass; emitting secondary drops would double-count mass without a new
transport solver. Never authorize splash/audio or replace physical holds.
"""
import math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from world import precipitation as P, motion3_air as AIR
from world import precipitation_exposure as PPE

FORMAT='precipitation-contact-budget-1'
need=P.need
EPS=1e-9

def derive(raw,pins,transport,*,stage=None,rigs=None,exposure=None,source_projection=None):
    need(P.verify(raw,pins,transport,source_projection=source_projection)=='NEEDS REVIEW','exact numeric collector transport replay required')
    clock,dt,wind,events,spec,f,g,cells,area,stride,vel,dropmass,drag,initial,k,outlet=P.prepare(raw,pins,source_projection=source_projection)
    need((stage is None and rigs is None and exposure is None) or (stage is not None and rigs is not None and exposure is not None),'partial exposure evidence')
    if exposure is not None:
        replay=PPE.derive(raw,pins,transport,stage,rigs,source_projection=source_projection)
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

KIND='precipitation-contact-budget'
RULES='precipitation-contact-budget-1'
REGISTRY=[
    dict(id='PCB-01',family='world',department='world',purpose='exact registered source, transport, finite receiver and independently rederived geometry/contact budget',applies_to=['studio'],inputs=['precipitation-tracks','precipitation-exposure','motion','stage','skeleton','story-source','story-reading','plan-2'],unit='source-obligation',tolerance='exact source/clock/selected role replay, analytic substep receiver crossing',tolerance_source='registered current source and finite authored collector model',severity='blocking',checker='world/precipitation_contact.py:gate',controls=['precipitation_contact:test_registered_worker'],faults=['precipitation_contact:test_registered_faults']),
    dict(id='PCB-02',family='world',department='world',purpose='model-only incident energy/momentum; uncertain interception, force, wetness, splash, audio and physical approval withheld',applies_to=['reaction','material'],inputs=[KIND],unit='source-obligation',tolerance='exact weighted mass budget; no secondary emission or force claims',tolerance_source='same authored transport numerical replay',severity='blocking',checker='world/precipitation_contact.py:gate',controls=['precipitation_contact:test_two_source_incident_contacts'],faults=['precipitation_contact:test_forged_arrival_or_force_fails'])
]

def build(entries,*,diagnostic=False):
    from world import record_worker as REC,precipitation_record as PR
    from motion import worker as MW
    need(diagnostic is True,'contact budget is an explicitly model-only diagnostic')
    ti,track=REC.pick(entries,(PR.TRACK,),(P.VERSION,))
    ei,exposure=REC.pick(entries,(PPE.KIND,),(PPE.FORMAT,))
    si,stage=REC.pick(entries,('stage',),('stage-1',))
    raw,pins,ids=PR.selected({i:r for i,r in entries.items() if r['kind'] not in (PR.TRACK,PPE.KIND,'stage','skeleton')})
    ri=[];rigs={}
    for i,r in entries.items():
        if r['kind']=='skeleton':
            _,blob=MW.read_json(entries,i,{'skeleton'});sha=MW.sha(blob)
            need(sha not in rigs,'duplicate selected skeleton bytes');rigs[sha]=blob;ri.append(i)
    need(bool(ri),'missing actual selected skeleton role')
    selected={*ids.values(),si,ti,*ri}
    need(len(selected)==len(ids)+2+len(ri),'duplicate selected contact role')
    need(all(i in selected or i==ei or r['kind']=='code' for i,r in entries.items()),'extra selected contact semantic role')
    need({r['id'] for r in entries[ei]['parents'] if r['id'] not in entries or entries[r['id']]['kind']!='code'}==selected,
        'exposure lacks exact selected direct source/transport/stage/rig role set')
    need({r['id'] for r in entries[ti]['parents'] if r['id'] not in entries or entries[r['id']]['kind']!='code'}==set(ids.values()),'transport lacks exact selected direct source role set')
    need(si in {r['id'] for r in entries[ids['motion']]['parents']},'motion lacks exact selected stage')
    need(ids['plan'] in {r['id'] for r in entries[si]['parents']},'stage lacks exact selected source plan')
    need(exposure.get('selected')=={i:REC.pin(i,entries) for i in sorted(selected)},'stale/foreign geometry exposure selected pins')
    result=derive(raw,pins,track,stage=stage,rigs=rigs,exposure={k:v for k,v in exposure.items() if k!='selected'})
    result['parents']={i:REC.pin(i,entries) for i in sorted(selected|{ei})}
    result['registered_exposure_sha256']=entries[ei]['sha256']
    return result

def gate(c):
    from world import state_gate as WG,precipitation_record as PR
    def row(rule,verdict,why,units):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=verdict,entity=c.id,shot='all',unit='source-obligation',frames=a.get('frames'),units=units if verdict=='PASS' else [],missing_units=units if verdict!='PASS' else [],observed=why,expected='exact source-bound retained collector incident budget only; no actual physical or visual approval',
            evidence=dict(kind='declared' if verdict=='NEEDS REVIEW' else 'measured',source='current independent registered source and authored numerical receiver/geometry replay',checker='world/precipitation_contact.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'exact diagnostic contact budget kind required')
        E={i:dict(path=p,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws')) for q in a['parents'] for i in [q['id']] for b,p in [S[i]]}
        from gateset import Ctx
        spec_id=next(i for i,x in E.items() if x['kind']==PR.SPEC)
        sv=PR.spec_gate(Ctx(c.root,c.project,m.file(spec_id),m=m,id=spec_id))
        need(any(x['rule']=='PPT-01' and x['verdict']=='PASS' for x in sv) and not any(x['verdict']=='FAIL' for x in sv),'current registered source specification failed replay')
        d=build(E,diagnostic=True)
        need(P.exact(d,WG.read(c.file)) and WG.snapshot(c)[1]==S,'stale or changed contact-budget result')
        need(a.get('shot') in (None,'all') and a.get('frames')==d['scope'],'wrong registered inclusive native contact scope')
        ids=[x['id'] for x in d['contacts']] or [c.id]
        return [row('PCB-01','PASS','exact source, transport, PPE geometry and finite collector incident replay',ids),
                row('PCB-02','NEEDS REVIEW','; '.join(d['holds']),ids)]
    except (Exception,SystemExit) as e:return [row('PCB-01','FAIL',str(e)[:250],[c.id])]

def main():
    import argparse
    from motion import worker as MW
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,e=MW.snapshot(a.inputs);d=build(e,diagnostic=a.diagnostic);MW.fresh(path,h,e)
        MW.atomic_output(Path(a.output),{'precipitation-contact-budget.json':MW.canon(d)+b'\n'})
    except (Exception,SystemExit) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
