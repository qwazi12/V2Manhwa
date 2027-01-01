"""Bounded source-linked rain and retained-water transport candidate.

A mass-flux model, not guessed individual rain drops. Each explicit rectangular
emitter cell emits weighted parcels at a declared native cadence; individual
representative drop dynamics use existing AIR analytic gravity/linear drag
and finite plane crossing. A finite single horizontal collector stores caught
mass and drains via an explicitly authored first-order outlet at a known
surface coordinate. No guessed rain from wind, no finite roof/wall/actor
interception, wetness shaders, snow, down-slope sheet flow or downstream drain
geometry. Those remain HOLD, as does source/native production authority.
"""
import hashlib,json,math
from world import motion3_air as AIR, wind_adapter as WA
from grey3d.motion3_clock import MotionClock,rational,exact_index
from plan import planner as P

VERSION='precipitation-transport-1'
KINDS={'source':'data','reading':'data','plan':'plan-2','motion':'motion','wind-source':'wind-source','wind-contract':'wind-contract','wind-pin':'wind-pin','wind-field':'wind-field','spec':'precipitation-spec'}
KIND_OPTIONS={k:{v} for k,v in KINDS.items()}
KIND_OPTIONS['source'].add('story-source');KIND_OPTIONS['reading'].add('story-reading')
MAX_TICKS=20000;MAX_PARCELS=20000;MAX_ACTIVE_ROWS=250000
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(a,b):return AIR.digest(a)==AIR.digest(b)
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def number(v,label,lo,hi):
    need(finite(v) and lo<=v<=hi,label+' outside supported explicit numeric range');return float(v)
def pinread(raw,pins):
    need(set(raw)==set(pins) and set(raw) in (set(KINDS),set(KINDS)|{'chapter-source'}),'exact selected source/reader/plan/native/wind/spec roles required')
    out={};ids=set();options=dict(KIND_OPTIONS,**({'chapter-source':{'data'}} if 'chapter-source' in raw else {}))
    for k in options:
        p=pins[k]
        need(set(p)=={'id','kind','version','fp','sha256'} and p['kind'] in options[k] and type(p['id']) is str and p['id'] and p['id'] not in ids and type(p['version']) is int and p['version']>0,'invalid/duplicate selected role '+k)
        need(all(type(p[t]) is str and len(p[t])==64 and all(c in '0123456789abcdef' for c in p[t]) for t in ('fp','sha256')),'malformed exact source pin')
        need(type(raw[k]) is bytes and sha(raw[k])==p['sha256'],'stale exact '+k+' bytes')
        out[k]=WA.raw_json(raw[k]);ids.add(p['id'])
    return out

def source_schedule(plan,spec,hz):
    """Exact normalized source effect clock for one finite author-model collector.
    Caller independently checks plan/source/reading. No actual weather timing,
    spatial transfer, wetness, acoustic silence or physical approval is inferred.
    """
    need(len(plan['places'])==1,'finite single collector requires exact one scene-local world; no cross-place water transfer')
    per=exact_index(rational(hz,positive=True)/rational(plan['timing']['hz'],positive=True),'native samples per source plan frame')
    terminal=plan['timing']['frames']*per
    effects=[x for x in plan['reader']['source_effects'] if x.get('field') in ('precipitation','residual_water')]
    need(bool(effects),'no explicit source precipitation/residual-water event')
    need(all(x['verb'] in ('rain','rain_stop','runoff') and x['actor']=='world' and x['target'] is None for x in effects),'snow/unknown weather or spatial target requires a different transport contract')
    want={x['event']:x for x in effects};need(len(want)==len(effects),'duplicate source weather event')
    by_event={x['event']:x for x in plan['actions'] if x['role']=='told'}
    schedule=spec['schedule'];need(isinstance(schedule,list) and all(type(q) is dict for q in schedule) and len(schedule)==len(want),'missing or extra weather event schedule')
    need([q.get('event') for q in schedule]==[e['event'] for e in effects],'scheduled order differs from exact source event sequence')
    rows={};previous=-1;active=False;draining=False
    for q in schedule:
        need(set(q)=={'event','i','source','rate_kg_m2_s'} and q['event'] in want and q['event'] not in {r['event'] for r in rows.values()},'foreign/duplicate scheduled weather event')
        e=want[q['event']];need(exact(q['source'],e['source']),'scheduled event source span differs')
        a=by_event[q['event']];T=plan['timing']['actions'][a['id']];lo,hi=[v*per for v in T['f']];i=q['i']
        need(type(T['effect']) is int and type(i) is int and i==T['effect']*per and i>previous and 0<=lo<=i<hi<=terminal,'event timing differs from exact authored source action effect tick or reversed')
        previous=i
        rate=number(q['rate_kg_m2_s'],'rain flux',0,1.)
        if e['verb']=='rain':
            need(not active and rate>0 and e['phase']!='initial/continuing','initial/already raining requires prehistory and existing airborne state; overlapping rain unsupported')
            active=True
        elif e['verb']=='rain_stop':
            need(active and rate==0,'stop cannot generate rain or fabricate prehistory')
            active=False
        else:
            need(not draining and rate==0 and spec['drain'] is not None,'runoff must use explicit retained-water outlet, not added rain')
            draining=True
        rows[i]=dict(q,verb=e['verb'],action=a['id'],source_frame_window=T['f'])
    need({x['event'] for x in rows.values()}==set(want),'weather source coverage differs')
    source_surfaces={s['id'] for p0 in plan['places'] for s in p0['surfaces']}
    sid=spec['receiver_surface'];need(sid in source_surfaces,'receiver not an exact source-plan surface identity')
    return rows,sid,draining

def chapter_projected_source(D,pins,q):
    """Recompute the canonical chapter-local semantic/event/window scope
    from the exact registered chapter package, global normalized source and
    independent global reader. Pure candidate verification; actual enrolled
    source and documentary material authority are replayed by PMQ."""
    from plan import chapter_scene_native as CN,chapter_scene_metric_scope as CLMS,story,readings as RD
    from series import chapter_scene_asset_source as CA
    keys={'origin','runtime','source','reading','chapter_source','chapter_record','work','metric_return','source_event','scene','global_frames','global_native_range','source_units','source_panels','source_panel_roles','source_action_map','environment_binding','environment_material_scope_sha256'}
    need(set(q)==keys and q['origin']=='canonical-chapter-panels' and q['source']==pins['source'] and q['reading']==pins['reading'] and q['chapter_source']==pins.get('chapter-source'),'foreign or missing canonical chapter projection input')
    expected={'runtime':'approved-chapter-scene-runtime-plan','source':'story-source','reading':'story-reading','chapter_source':'data','chapter_record':'chapter-source-record','work':'chapter-scene-local-metric-work-orders','metric_return':'approved-chapter-scene-local-metric-return','environment_binding':'approved-chapter-environment-documentary-binding'}
    # The actual work kind is the canonical non-draft intrinsic procurement,
    # not the older diagnostic chapter local metric scope.
    from plan import chapter_scene_intrinsic_metric_work as MW
    expected['work']=MW.KIND
    for k,kind in expected.items():
        z=q[k];need(type(z) is dict and set(z)=={'id','kind','version','fp','sha256'} and z['kind']==kind and isinstance(z['id'],str) and z['id'] and type(z['version']) is int and z['version']>0 and all(isinstance(z[x],str) and len(z[x])==64 and all(c in '0123456789abcdef' for c in z[x]) for x in ('fp','sha256')),'invalid exact chapter source role '+k)
    need(len({q[k]['id'] for k in expected})==len(expected) and isinstance(q['source_event'],str) and q['source_event'] and isinstance(q['environment_material_scope_sha256'],str) and len(q['environment_material_scope_sha256'])==64 and all(c in '0123456789abcdef' for c in q['environment_material_scope_sha256']),'invalid canonical chapter source/material scope')
    package=D['chapter-source'];req=package['request']
    need(package['format']=='chapter-reader-package-1' and package['request_sha256']==req['request_sha256'] and package['source_sha256']==req['source_sha256'],'wrong exact canonical chapter package seal')
    RD.chapter_contract(req,req['text'])
    src,reading,plan,m=(D[k] for k in ('source','reading','plan','motion'))
    need(src==story.text_source(req['text'],'typed story'),'chapter package differs from canonical normalized source')
    globalplan=P.make(src,reading=reading,delivery_rates=(24,48,60))
    scope=CA.source_scope(req,src,reading);schedule=CN.propose_schedule(globalplan,reading,req)
    compiled=CLMS.compile_scope(req,src,reading,scope,CA.jobs(scope),schedule)
    locals=[z for z in schedule['scenes'] if z['scene']==q['scene']];rows=[z for z in compiled['scenes'] if z['scene']==q['scene']]
    need(len(locals)==len(rows)==1,'canonical chapter precipitation scene missing or held')
    z=locals[0];r=rows[0]
    need(z['plan']==plan and r['source_units']==q['source_units'] and r['panels']==q['source_panels'] and r['source_panel_roles']==q['source_panel_roles'] and r['source_action_map']==q['source_action_map'] and r['new_global_frames']==q['global_frames'] and r['local_native_range']==q['global_native_range'],'foreign chapter local plan/panel/event/clock')
    lo,hi=q['global_native_range'];need(lo==0 and hi==MotionClock.from_motion(m).terminal_i,'wrong exact local native chapter clock')
    need(len(plan['places'])==1,'canonical chapter precipitation requires one finite source-local location')
    # Each explicit weather event must be from the actual ordered local panel
    # and its canonical locative role. Effect labels alone never create rain.
    for e in plan['reader']['source_effects']:
        if e.get('field') not in ('precipitation','residual_water'):continue
        unit=e['source']['unit'];matches=[x for x in r['source_panel_roles'] if unit in x['source_units']]
        need(len(matches)==1 and any(x['kind']=='location' and x['entity']==r['canonical_location'] for x in matches[0]['roles']),'weather event lacks explicit current canonical panel location')
        action=[x for x in r['source_action_map'] if x['event']==e['event']]
        need(len(action)==1 and action[0]['global_action'] in matches[0]['source_action_ids'],'weather event lacks exact canonical panel action identity')
    return z['source'],z['reading']

def projected_source(D,pins,projection):
    """Independent canonical source-local numerical rederive, not a live
    authorization. Raw bytes/pins remain global; no projected aliases.
    Registered callers separately replay actual current OP source authority."""
    src,reading,plan,m=(D[k] for k in ('source','reading','plan','motion'))
    if projection is None:
        need('chapter-source' not in D,'unbound chapter package role')
        return src,reading
    need(type(projection) is dict,'wrong exact source projection')
    if projection.get('origin')=='canonical-chapter-panels':return chapter_projected_source(D,pins,projection)
    need('chapter-source' not in D,'chapter package cannot enter original typed source projection')
    need(type(projection) is dict and set(projection)=={'runtime','source','reading','source_event','scene','global_frames','global_native_range','source_units'},'wrong exact local precipitation source projection')
    need(projection['source']==pins['source'] and projection['reading']==pins['reading'],'foreign exact original source/reader pins in precipitation projection')
    need(pins['source']['kind']=='story-source' and pins['reading']['kind']=='story-reading' and isinstance(projection['source_event'],str) and projection['source_event'],'exact typed original source and source grant identity required')
    rp=projection['runtime'];need(type(rp) is dict and set(rp)=={'id','kind','version','fp','sha256'} and rp['kind']=='approved-typed-scene-runtime-plan' and type(rp['id']) is str and bool(rp['id']) and type(rp['version']) is int and rp['version']>0 and all(type(rp[k]) is str and len(rp[k])==64 and all(c in '0123456789abcdef' for c in rp[k]) for k in ('fp','sha256')),'exact runtime plan pin required')
    from plan import story_scene_assembly as SA
    a=SA.compile(src,reading);z=[s for s in a['scenes'] if s['id']==projection['scene']]
    need(len(z)==1,'foreign or missing canonical precipitation source scene')
    z=z[0]
    need(z['plan']==plan and z['source_units']==projection['source_units'] and z['global_frames']==projection['global_frames'] and z['window']['native_range']==projection['global_native_range'],'foreign local weather plan/source units or global clock')
    lo,hi=projection['global_native_range'];need(hi-lo==MotionClock.from_motion(m).terminal_i,'local model native interval differs from source scene')
    return z['source'],z['reading']

def prepare(raw,pins,*,source_projection=None):
    D=pinread(raw,pins);src,reading=projected_source(D,pins,source_projection);plan,m=D['plan'],D['motion']
    need(src.get('format')=='story-source-1' and exact(src,plan['source']) and src['sha256']==P.X.sha(src['units']),'exact current original source not bound')
    seal=sha(json.dumps({k:v for k,v in plan.items() if k!='plan_sha256'},sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
    need(plan['format']=='plan-2' and plan['plan_sha256']==seal,'stale source plan seal')
    faults=P.validate_source_effects(plan,reading);need(not faults,'source effect replay failed '+str(faults)[:400])
    clock=MotionClock.from_motion(m);need(m.get('basis')=='rh-yup-m' and clock.samples_n<=MAX_TICKS,'unsupported native clock/basis/budget')
    per=exact_index(clock.hz/rational(plan['timing']['hz'],positive=True),'native samples per plan frame')
    need(plan['timing']['frames']*per==clock.terminal_i,'native duration does not match source plan')
    pin=D['wind-pin'];need(pin.get('format')=='wind-adapter-pin-1','wrong exact wind pin format')
    wp=pin['pin'];r=wp['source'];need(r['id']==pins['wind-source']['id'] and r['version']==str(pins['wind-source']['version']) and r['sha256']==pins['wind-source']['sha256'],'wind source identity differs from selected raw record')
    wf=WA.adapt(m,raw['wind-source'],wp,D['wind-contract']);need(exact(wf,D['wind-field']),'wind field differs from exact canonical adapter replay')
    wind=AIR.field(clock,wf);dt=float(1/clock.hz);need(finite(dt) and 0<dt<=.05,'native precipitation step outside supported range')
    spec=D['spec'];keys={'format','authority','parents','source_assumption','receiver_surface','receiver_model','receiver_material','emitter','drop','gravity_mps2','initial_receiver_kg','schedule','drain'}
    need(set(spec)==keys and spec['format']=='precipitation-spec-1' and spec['authority']=='AUTHOR_INFERRED_CANDIDATE' and spec['receiver_model']=='finite-horizontal-open-column-collector','unsupported spec/model or authority')
    need(isinstance(spec['source_assumption'],str) and spec['source_assumption'].strip() and exact(spec['parents'],{k:v for k,v in pins.items() if k!='spec'}),'missing explicit author inference or stale source binding')
    rows,sid,draining=source_schedule(plan,spec,clock.hz)
    material=spec['receiver_material'];need(set(material)=={'name','source','model'} and isinstance(material['name'],str) and material['name'].strip() and isinstance(material['source'],str) and material['source'].strip() and material['model']=='impermeable-retained-water-candidate','explicit authored receiver material/retention absent')
    native=[s for s in m['surfaces'] if s['id']==sid];need(len(native)==1,'receiver native surface missing/duplicated')
    known=native[0].get('material')
    if source_projection and source_projection.get('origin')=='canonical-chapter-panels':
        r=native[0].get('material_source')
        need(known==material['name'] and type(r) is dict and set(r)=={'id','source','sha256'} and r['id']==known and isinstance(r['source'],str) and r['source'] and isinstance(r['sha256'],str) and len(r['sha256'])==64 and all(c in '0123456789abcdef' for c in r['sha256']),'chapter collector lacks exact named documentary native material source')
    need(known in (None,'not stated',material['name']),'authored receiver contradicts actual native material')
    f=AIR.finite_floor(m,sid)
    g=AIR.vector(spec['gravity_mps2'],'gravity');need(g[0]==0 and g[2]==0 and -20<=g[1]<0,'explicit vertical gravity only')
    em=spec['emitter'];need(set(em)=={'bounds_xz_m','height_above_receiver_m','cells_xz','emit_every_ticks','initial_velocity_mps','source'},'invalid finite emitter')
    need(isinstance(em['source'],str) and em['source'].strip(),'emitter authoring provenance missing')
    bounds=em['bounds_xz_m'];need(isinstance(bounds,list) and len(bounds)==4,'finite emitter rectangle missing')
    x0,z0,x1,z1=[number(x,'emitter coordinate',-10000,10000) for x in bounds];need(x1>x0 and z1>z0,'invalid emitter rectangle')
    for x in (x0,x1):
        for z in (z0,z1):need(AIR.boundary_distance((x,f[0],z),f)>1e-6,'emitter footprint extends outside finite receiver')
    nx,nz=em['cells_xz'];stride=em['emit_every_ticks'];need(type(nx) is int and type(nz) is int and 1<=nx*nz<=64 and nx>0 and nz>0 and type(stride) is int and 1<=stride<=clock.terminal_i,'invalid cell/cadence')
    height=number(em['height_above_receiver_m'],'emitter height',.01,30.);vel=AIR.vector(em['initial_velocity_mps'],'emission velocity');need(vel[1]<=0 and AIR.norm(vel)<=30,'unsupported emission velocity')
    cells=[(x0+(x1-x0)*(x+.5)/nx,f[0]+height,z0+(z1-z0)*(z+.5)/nz) for x in range(nx) for z in range(nz)]
    area=(x1-x0)*(z1-z0)/len(cells)
    drop=spec['drop'];need(set(drop)=={'material','material_source','representative_mass_kg','drag_kg_s'} and drop['material']=='liquid-water' and isinstance(drop['material_source'],str) and drop['material_source'].strip(),'explicit water/drop material missing')
    mass=number(drop['representative_mass_kg'],'representative drop mass',1e-10,.01);drag=number(drop['drag_kg_s'],'linear drag',0,1.)
    AIR.checked_scale(mass,drag)
    initial=number(spec['initial_receiver_kg'],'initial receiver mass',0,1000);need(initial==0.,'initial retained water requires separate source-bound prehistory not built')
    drain=spec['drain'];k=0.;outlet=None
    if drain is not None:
        need(draining and set(drain)=={'model','surface','outlet_m','rate_s_inv','source'} and drain['model']=='first-order-retained-water-outlet' and drain['surface']==spec['receiver_surface'] and isinstance(drain['source'],str) and drain['source'].strip(),'unknown, invented or unbound runoff outlet')
        outlet=AIR.vector(drain['outlet_m'],'outlet');need(abs(outlet[1]-f[0])<=1e-9 and AIR.boundary_distance(outlet,f)>1e-6,'outlet not on exact finite receiver')
        k=number(drain['rate_s_inv'],'outlet rate',1e-5,10)
    return clock,dt,wind,rows,spec,f,g,cells,area,stride,vel,mass,drag,initial,k,outlet

def simulate(raw,pins,*,source_projection=None):
    clock,dt,wind,events,spec,f,g,cells,area,stride,vel,dropmass,drag,initial,k,outlet=prepare(raw,pins,source_projection=source_projection)
    # Lumped mass packets: exact authored flux over each emission interval,
    # born at its left endpoint. No claim of individual real droplet counts.
    # Resident mass is integrated analytically between actual arrivals.
    live={}; births=[];settled=[];escaped=[];discharge=[];rows=[];stored=initial;released=0.;emitted=0.;collected=0.;lost=0.;flux=0.;rain_event=None;runoff_event=None;next_emit=None;active_rows=0
    transition_ticks=sorted(events)
    substeps=max(1,math.ceil(dt*480));h=dt/substeps;need(substeps<=AIR.MAX_SUBSTEPS,'unsupported substep count')
    for i in range(clock.samples_n):
        if i in events:
            e=events[i]
            if e['verb']=='rain':flux=e['rate_kg_m2_s'];rain_event=e['event'];next_emit=i
            elif e['verb']=='rain_stop':flux=0.;next_emit=None
            else:runoff_event=e['event']
        if flux>0 and i==next_emit and i<clock.terminal_i:
            stop=next((n for n in transition_ticks if n>i and events[n]['verb']=='rain_stop'),clock.terminal_i)
            end=min(i+stride,stop,clock.terminal_i);need(end>i,'invalid rain emission interval');next_emit=end
            parcel_kg=flux*area*(end-i)*dt
            for j,pos in enumerate(cells):
                eid=f'{rain_event}:{i}:{j}';need(len(births)<MAX_PARCELS,'parcel budget exceeded')
                q=dict(id=eid,source_event=rain_event,born_i=i,flux_interval=[i,end],cell=j,mass_kg=parcel_kg,position_m=list(pos),velocity_mps=list(vel));births.append(q);live[eid]=(pos,vel,parcel_kg)
                emitted+=parcel_kg
        active_rows+=len(live);need(active_rows<=MAX_ACTIVE_ROWS,'active parcel sample budget exceeded')
        airborne=sum(q[2] for q in live.values());balance=initial+emitted-airborne-stored-released-lost
        need(abs(balance)<=1e-9*max(1.,initial+emitted),'water mass conservation error')
        rows.append(dict(i=i,precipitation='rain' if flux>0 else 'off',flux_kg_m2_s=flux,airborne_kg=airborne,retained_kg=stored,drained_kg=released,collected_kg=collected,escaped_kg=lost,emitted_kg=emitted,balance_error_kg=balance,runoff_event=runoff_event,particles=[dict(id=eid,position_m=list(q[0]),velocity_mps=list(q[1]),mass_kg=q[2]) for eid,q in sorted(live.items())]))
        if i==clock.terminal_i:break
        arrivals=[];before_release=released
        for j in range(substeps):
            air=AIR.blend(wind[i],wind[i+1],(j+.5)/substeps)
            for eid,(pos,v,qmass) in list(live.items()):
                crossing=AIR.descending_crossing(pos,v,g,air,dropmass,drag,h,f[0])
                if crossing:
                    t,hit,uncertainty,height_uncertain=crossing
                    caught=AIR.edge_contact(hit,f,uncertainty)
                    if height_uncertain:raise Refused('ambiguous plane crossing')
                    del live[eid];ev=dict(id=eid,step_i=i,offset_s=j*h+t,position_m=list(hit),mass_kg=qmass,surface=spec['receiver_surface'] if caught else None)
                    if caught:arrivals.append(ev);settled.append(ev);collected+=qmass
                    else:escaped.append(ev);lost+=qmass
                else:
                    p2,v2=AIR.free_step(pos,v,g,air,dropmass,drag,h)
                    need(all(finite(x) for x in (*p2,*v2)),'nonfinite parcel integration')
                    live[eid]=(p2,v2,qmass)
        prev=0.
        for ev in sorted(arrivals,key=lambda x:(x['offset_s'],x['id']))+[dict(offset_s=dt,mass_kg=0.)]:
            step=ev['offset_s']-prev;need(step>=-1e-13,'arrival outside step')
            drain_mass=stored*(-math.expm1(-k*max(0.,step))) if runoff_event is not None else 0.
            stored-=drain_mass;released+=drain_mass;stored+=ev['mass_kg'];prev=ev['offset_s']
        if released>before_release:
            discharge.append(dict(source_event=runoff_event,i=[i,i+1],receiver_surface=spec['receiver_surface'],outlet_m=list(outlet),mass_kg=released-before_release))
    holds=['author-inferred flux, cell footprint, drop mass/drag, outlet and event clock; not source-measured physics','single collector only; roof/wall/actor impacts, wetting, splash, runoff paths, actual precipitation art and acoustic events unproved','original source physical HOLD unchanged; no production approval']
    for i,e in events.items():
        if e['verb']=='runoff' and rows[-1]['drained_kg']<=rows[i]['drained_kg']:holds.append('source runoff event has no positive simulated discharge: '+e['event'])
    return dict(format=VERSION,authority='NUMERIC_AUTHOR_CANDIDATE',diagnostic_only=True,release=False,parents=pins,**({'source_projection':source_projection} if source_projection is not None else {}),hz=[clock.hz.numerator,clock.hz.denominator],scope=[0,clock.terminal_i],clock='native-inclusive-state; half-open-emission-intervals',event_schedule=list(events.values()),receiver_surface=spec['receiver_surface'],outlet_m=list(outlet) if outlet else None,parcel_model='weighted linear-drag water parcels; not individual drop counts',births=births,collector_arrivals=settled,open_boundary_exits=escaped,outlet_discharge=discharge,rows=rows,holds=holds,verdict='NEEDS REVIEW')

def verify(raw,pins,candidate,*,source_projection=None):
    need(exact(simulate(raw,pins,source_projection=source_projection),candidate),'precipitation receipt differs from exact source/clock/material/geometry replay')
    return 'NEEDS REVIEW'
