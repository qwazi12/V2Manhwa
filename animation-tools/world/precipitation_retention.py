"""Separate finite, lumped receiver absorption/retention model candidate.

Uses exact qualified liquid-water incident budgets, not observed wetting.
Replaces prior impermeable collector accounting, never adds to its retained
or discharge amounts. No redistribution, body splash, spatial wetness,
friction, forces, sound, renderer or media. Uncertain intercepted mass is
held outside the modeled reservoir, not silently delivered to the floor.
"""
import math
from pathlib import Path
from world import precipitation_model_qualification as Q,precipitation as P,motion3_air as AIR,source_proof as SP
from finish import qualified_precipitation_work as QW,production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO,source_review_identity as SRI,signer as SG
KIND='precipitation-retention-model';RULES=KIND+'-2';WORKER='world/precipitation_retention.py';PATH=KIND+'.json'
REFERENCE='precipitation-receiver-material-reference-1';PACKET='precipitation-retention-review-1'
need=PC.need;wait=PC.wait
MAX_ROWS=20001
def declaration(i):
    need(PC.AD.ident(i),'exact precipitation retention model output')
    return dict(id=i,kind=KIND,path=PATH)
def receiver_geometry(m,scope):
    sid=scope['receiver'];s=[q for q in m['surfaces'] if q['id']==sid]
    need(len(s)==1 and Q.digest(s[0])==scope['receiver_geometry_sha256'] and s[0].get('material')==scope['receiver_material'],'foreign exact receiver material/geometry')
    floor=AIR.finite_floor(m,sid);poly=floor[1]
    area=abs(sum(a[0]*b[2]-b[0]*a[2] for a,b in zip(poly,poly[1:]+poly[:1])))/2.
    need(math.isfinite(area) and area>0,'invalid finite collector area')
    return dict(surface=sid,material=s[0]['material'],area_m2=area,world_vertices_m=[list(x) for x in poly],geometry_sha256=scope['receiver_geometry_sha256'])
def parameters(ref,qualified,m):
    s=qualified['scope'];geom=receiver_geometry(m,s)
    keys={'format','method','model','qualification_scope_sha256','receiver','source_events','reference_locator','coefficients','rate_fit','domain'}
    need(type(ref) is dict and set(ref)==keys and ref['format']==REFERENCE and ref['method']==Q.A.METHOD and ref['model']=='FINITE_WELL_MIXED_ALTERNATIVE_RESERVOIR_NO_SPATIAL_WETTING','missing independently authored finite receiver material model')
    need(ref['qualification_scope_sha256']==Q.digest(s) and ref['receiver']==geom and ref['source_events']==s['events'],'foreign current exact receiver or source event calibration')
    wait(isinstance(ref['reference_locator'],str) and len(ref['reference_locator'].strip())>=12,'missing independent documentary material reference')
    coeff=ref['coefficients'];units=dict(absorption_capacity_kg_m2='kg/m2',surface_storage_capacity_kg_m2='kg/m2',absorption_rate_s_inv='1/s',drain_rate_s_inv='1/s')
    need(type(coeff) is dict and set(coeff)==set(units),'missing finite material capacity/retention coefficients')
    vals={}
    for k,u in units.items():
        z=coeff[k];need(type(z) is dict and set(z)=={'unit','nominal','lower','upper'} and z['unit']==u and all(Q.A.finite(z[v]) for v in ('nominal','lower','upper')) and 0<=z['lower']<=z['nominal']<=z['upper'],'invalid independent coefficient/units '+k)
        vals[k]=z['nominal']
    need(vals['surface_storage_capacity_kg_m2']>0 and vals['absorption_rate_s_inv']<=100 and vals['drain_rate_s_inv']==s['params']['outlet_rate_s_inv']['value'],'missing finite storage or changed exact documented outlet coefficient')
    need((vals['absorption_rate_s_inv']>0)==(vals['absorption_capacity_kg_m2']>0),'absorption capacity/rate inconsistent')
    fits=ref['rate_fit'];need(type(fits) is dict and set(fits)=={'absorption_rate_s_inv','drain_rate_s_inv'},'missing independent material absorption/outlet fit')
    for k,rows in fits.items():
        need(type(rows) is list and 2<=len(rows)<=1000,'independent distinct material rate reference required')
        seen=set();z=coeff[k]
        for r in rows:
            need(type(r) is dict and set(r)=={'mobile_mass_kg','rate_kg_s','uncertainty_kg_s'} and all(Q.A.finite(r[x]) for x in r) and r['mobile_mass_kg']>0 and r['rate_kg_s']>=0 and r['uncertainty_kg_s']>=0,'invalid SI independent material rate fit')
            x,y,u=r['mobile_mass_kg'],r['rate_kg_s'],r['uncertainty_kg_s'];seen.add(x)
            need(abs(y-vals[k]*x)<=u+1e-12 and max(0.,(y-u)/x)>=z['lower']-1e-12 and (y+u)/x<=z['upper']+1e-12,'independent rate reference contradicts exact coefficients')
        need(len(seen)>=2,'identical independent test inputs')
    dom=ref['domain'];want=dict(max_incident_speed_mps=s['envelope']['max_incident_mps'],max_weighted_incident_energy_J=s['envelope']['max_weighted_incident_energy_J'],max_flux_kg_m2_s=s['params']['max_flux_kg_m2_s']['value'],max_total_incident_kg=s['arrived_mass_kg'])
    need(type(dom) is dict and set(dom)==set(want) and all(Q.A.finite(dom[k]) and dom[k]>=v>=0 for k,v in want.items()),'receiver model outside independently calibrated incidence domain')
    area=geom['area_m2'];cap=area*vals['absorption_capacity_kg_m2'];store=area*vals['surface_storage_capacity_kg_m2']
    need(all(math.isfinite(x) and 0<=x<=1e6 for x in (cap,store)) and store>0,'unsupported finite receiver storage magnitude')
    return dict(geom=geom,absorb_cap=cap,storage_cap=store,absorb_rate=vals['absorption_rate_s_inv'],drain_rate=vals['drain_rate_s_inv'])
def evolve(mobile,absorbed,capacity,a,d,dt):
    """Analytic simultaneous first-order absorption/outlet on well mixed
    mobile mass; stop absorption exactly at finite capacity. No desorption."""
    need(all(Q.A.finite(x) and x>=0 for x in (mobile,absorbed,capacity,a,d,dt)) and absorbed<=capacity+1e-10,'invalid finite reservoir state')
    rem=max(0.,capacity-absorbed);a=a if rem>0 else 0.;k=a+d
    if not mobile or not k or not dt:return mobile,absorbed,0.
    loss=mobile*(-math.expm1(-k*dt));take=loss*a/k
    if take<=rem:
        return mobile-loss,absorbed+take,loss*d/k
    # Capacity reached before step ends. Exact analytical switch time.
    f=rem*k/(mobile*a);need(0<=f<1,'invalid absorption saturation')
    switch=-math.log1p(-f)/k;need(switch<=dt+1e-10,'absorption saturation outside step')
    preloss=mobile*f;rest=mobile-preloss;drained=preloss*d/k
    extra=rest*(-math.expm1(-d*max(0.,dt-switch)))
    return rest-extra,capacity,drained+extra
def simulate(qualified,m,t,e,b,ref):
    p=parameters(ref,qualified,m);s=qualified['scope'];C=P.MotionClock.from_motion(m);dt=float(1/C.hz)
    need(C.samples_n<=MAX_ROWS and t['scope']==b['scope']==s['native_scope']==[0,C.terminal_i] and e['scope']==[0,C.samples_n] and all(Q.digest(x)==s[k] for x,k in [(t,'model_transport_sha256'),(e,'model_exposure_sha256'),(b,'model_contact_sha256')]),'stale source transport/exposure/contact proof')
    contacts={q['parcel']:q for q in b['contacts']};need(len(contacts)==len(b['contacts']) and set(contacts)=={q['id'] for q in t['collector_arrivals']},'missing/duplicate incident identities')
    unknown=any('unknown unmodelled object geometry' in h for h in e['holds'])
    hits={}
    for q in e['possible_interceptions']:hits[q['parcel']]=min(q['i'],hits.get(q['parcel'],q['i']))
    by={};nominal=0.
    for r in t['collector_arrivals']:
        q=contacts[r['id']];need(q['surface']==r['surface']==s['receiver'] and q['step_i']==r['step_i'] and q['offset_s']==r['offset_s'] and q['mass_kg']==r['mass_kg'] and q['force_N'] is None and not q['splash_authorized'],'foreign exact incident or invented effect')
        blocked=unknown or hits.get(r['id'],C.samples_n)<=r['step_i'] or q['status']!='NUMERIC_FINITE_COLLECTOR_INCIDENT_ONLY'
        by.setdefault(r['step_i'],[]).append((q,blocked));nominal+=q['mass_kg']
    need(abs(nominal-s['arrived_mass_kg'])<=1e-9*max(1.,nominal),'qualified collected mass differs')
    drainage=[x for x in t['event_schedule'] if x['verb']=='runoff'];need(len(drainage)<=1,'unsupported multiple runoff onset')
    start=drainage[0]['i'] if drainage else None
    need((start is not None)==(p['drain_rate']>0) and (start is not None)==(t['outlet_m'] is not None),'missing exact source outlet scope')
    mobile=absorbed=discharged=overflow=unresolved=incident=0.;rows=[];rejected=[];receiver_events=[]
    for i in range(C.samples_n):
        balance=incident-mobile-absorbed-discharged-overflow-unresolved
        need(abs(balance)<=1e-10*max(1.,incident) and min(mobile,absorbed,discharged,overflow,unresolved)>=-1e-12 and mobile<=p['storage_cap']+1e-10 and absorbed<=p['absorb_cap']+1e-10,'finite alternative reservoir mass conservation/capacity failed')
        rows.append(dict(i=i,mobile_model_kg=mobile,absorbed_model_kg=absorbed,discharged_model_kg=discharged,unmodeled_excess_kg=overflow,unresolved_interception_kg=unresolved,nominal_incident_kg=incident,balance_error_kg=balance,runoff_source_event=drainage[0]['event'] if start is not None and i>=start else None))
        if i==C.terminal_i:break
        d=p['drain_rate'] if start is not None and i>=start else 0.;prev=0.;old=discharged
        for q,blocked in sorted(by.get(i,[]),key=lambda x:(x[0]['offset_s'],x[0]['parcel'])):
            at=q['offset_s'];need(Q.A.finite(at) and prev<=at<=dt+1e-12,'incident outside exact native step')
            mobile,absorbed,r=evolve(mobile,absorbed,p['absorb_cap'],p['absorb_rate'],d,max(0.,at-prev));discharged+=r;prev=at
            mass=q['mass_kg'];need(Q.A.finite(mass) and mass>0,'invalid weighted incident mass');incident+=mass
            if blocked:
                unresolved+=mass;rejected.append(dict(parcel=q['parcel'],step_i=i,mass_kg=mass,status='HOLD_POSSIBLE_INTERCEPTION_OR_UNKNOWN_GEOMETRY'));continue
            mobile+=mass;excess=max(0.,mobile-p['storage_cap']);mobile-=excess;overflow+=excess
            receiver_events.append(dict(parcel=q['parcel'],step_i=i,offset_s=at,model_incident_kg=mass,model_unassigned_excess_kg=excess,status='CONDITIONAL_RESERVOIR_INPUT_NOT_OBSERVED_CONTACT'))
        mobile,absorbed,r=evolve(mobile,absorbed,p['absorb_cap'],p['absorb_rate'],d,max(0.,dt-prev));discharged+=r
        need(discharged==old or start is not None and i>=start,'invented runoff before exact source onset')
    end=rows[-1];need(abs(end['nominal_incident_kg']-nominal)<=1e-10*max(1.,nominal),'missing incident events')
    holds=['alternate well-mixed lumped finite model only; does not add to original impermeable collector retained/discharge accounting','all numerically unobstructed eligible model incidents remain unobserved actual contacts','unresolved interception/excess mass not re-routed or shown as splash','absorption/storage/drain model does not establish spatial wetness, actual material response, friction/body force, visual or acoustic events']
    if start is not None and discharged<=0:holds.append('source runoff event has no positive alternative model discharge')
    return dict(format=RULES,scope=s['native_scope'],receiver=p['geom'],model_parameters=p,source_events=s['events'],model_incidents=receiver_events,unresolved_incidents=rejected,rows=rows,original_qualified_contact_sha256=s['model_contact_sha256'],holds=holds,physical_verified=False,visual_verified=False,production_eligible=False,production_release=False)
def review_facts(packet,stamp):
    p=packet['qualification']
    return SG.facts(action='review-precipitation-retention-model',project=packet['project_identity']['project'],artifact=p['id'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'],gate=KIND,rule_version=RULES,decision='independent-documented-alternative-reservoir-model',evidence=Q.digest({k:v for k,v in packet.items() if k!='signature'}),signer=stamp['signer'],key_id=stamp['key_id'],event=stamp['event'],time=stamp['time'])
def verify_review(m,p):
    sig=p['signature'];wait(isinstance(sig,dict) and sig.get('sig'),'missing independently enrolled receiver-material reviewer')
    f=review_facts(p,sig);need(all(sig.get(k)==v for k,v in f.items()),'stale exact material review signature')
    key=SRI.role(m,sig,'reviewer');SRI.apart(key,m.d['source'].get('key_id'))
    return key,sig['event']
def derive(m,root,project,s,g):
    from gateset import Ctx
    SP.require_local_scope(m,project,[*s,*g]);live,c,rec=CW.selected_tree(m,root,project,s,g)
    need([rec[i][1]['kind'] for i in s]==[Q.KIND,'data','data'] and all(rec[i][1].get('draft') is False for i in s) and all(rec[i][1]['kind']=='code' for i in g),'exact qualified model and raw independent reference/review selected scope')
    wait(live.source_ok(),'current exact source grant required');PC.approved(c,live,[*s,*g])
    qi,fi,pi=s;cc=Ctx(root,project,rec[qi][0],m=live,id=qi);q=Q.replay(cc,live,PC.exact(live,cc,qi),rec[qi][1],rec[qi][0]);req=Q.doc(rec,q['request']['id'])
    need(q['request']==PC.pin(rec[q['request']['id']][1]) and req['scope']==q['scope'] and req['roles']==q['roles'],'foreign exact qualified receiver model')
    ref=Q.doc(rec,fi);packet=Q.doc(rec,pi)
    need(type(packet) is dict and set(packet)=={'format','qualification','reference','project_identity','signature'} and packet['format']==PACKET and packet['qualification']==PC.pin(rec[qi][1]) and packet['reference']==PC.pin(rec[fi][1]) and packet['project_identity']==live.source_scope()['identity'],'foreign signed receiver material reference scope')
    need(not ({qi,q['request']['id'],*[x['id'] for x in q['roles'].values()]}&live._all_upstream(fi)),'receiver material reference derived from target numeric model')
    key,event=verify_review(live,packet)
    raw,pins,stage,rigs=QW.model_input(rec,req);t,e,b=QW.rebuild(raw,pins,stage,rigs,q['scope']);m0=W.exact_json(raw['motion'],'motion')
    d=simulate(q,m0,t,e,b,ref);CW.snapshot_same(live,c,rec,s,g)
    return dict(d,selected=[PC.pin(rec[i][1]) for i in s],reviewer_key_id=key,reviewer_event=event)
def stage_declared(c,a):
    h=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(h)==1 and h[0].get('diagnostic') is True and h[0].get('run')==['{py}',WORKER,KIND] and len(h[0].get('makes',[]))==1 and RO.matches(h[0]['makes'][0],declaration(a['id'])),'exact diagnostic retention model declaration')
    return h[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong retention model mode')
    if code_only:
        need(output is None,'code-only cannot write model');return dict(format=RULES,mode=KIND,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong model declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g)
    st=stage_declared(c,declared);need(st['inputs']==s,'wrong exact selected model source')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now=CW.snapshot_same(live,c,rec,s,g);need(now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'receiver model source changed');live.keep_events()
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_eligible=False,production_release=False)
def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='independent documentary finite material model; not actual contact/wetness/physics or visual',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact qualified receiver incidence and independent material review',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        SP.require_local_scope(c.m,c.project,[c.id]);m,rec,a,p=SP.assert_live(c);need(a['kind']==KIND and a.get('draft') is True,'only diagnostic alternative receiver model')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong selected source')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,Q.doc(rec,c.id)),'alternative model differs from exact independent replay');SP.unchanged(c,m,rec)
        from studio import source_normalization as SN
        SN._merge_ledger(c,m)
        return [line('PRECIP-RETENTION-01','PASS','exact finite alternative numerical reservoir budget and documentary calibration'),line('PRECIP-RETENTION-02','NEEDS REVIEW','actual interception, spatial wetting, material response, force, optics and sound unverified')]
    except (PC.Hold,SP.Hold) as e:return [line('PRECIP-RETENTION-02','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('PRECIP-RETENTION-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,Q.KIND,'data'],unit='artifact',tolerance='exact source geometry/contact budget, independent SI reference and finite mass conservation',tolerance_source='qualified finite model and independent documentary material reference',department='effects',severity='blocking',checker=WORKER+':gate',controls=['precipitation_retention:test_two_source_models','precipitation_retention:test_compartment_analytic'],faults=['precipitation_retention:test_foreign_material_scope','precipitation_retention:test_proof_and_mode']) for i,p in [('PRECIP-RETENTION-01','exact finite conditional reservoir model'),('PRECIP-RETENTION-02','actual material/body/wetness/force/visual separate HOLD')]]
