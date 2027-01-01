"""Reviewed documentary qualification of a finite rain collector MODEL only.

Never promotes the diagnostic precipitation records. Rebuilds bounded model
from current approved source, AIR/wind, native geometry and explicit author
input; independent documentary reference and reviewer required separately.
Snow, prehistory, wetting/interception, contact force and visual art unproved.
"""
from pathlib import Path
import math
from world import precipitation as P, precipitation_exposure as PPE, precipitation_contact as PCB, air_model_qualification as A, approved_wind as AW, source_proof as SP
from finish import production_cels as PC, production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO, source_review_identity as SRI, signer as SG
WORKER='world/precipitation_model_qualification.py'
RULES='precipitation-model-qualification-3'
REQUEST='precipitation-model-request'; KIND='precipitation-model-qualification'; MODES=(REQUEST,KIND)
REFERENCE='precipitation-model-reference-1'; PACKET='precipitation-model-review-1'
BASE={**{x:next(iter(P.KIND_OPTIONS[x])) for x in P.KINDS if x!='spec'},'source':'story-source','reading':'story-reading','stage':'stage','air':'air-tracks','calibration':A.KIND,'intent':'data'}
need=PC.need;wait=PC.wait
digest=A.digest;doc=A.doc
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact precipitation model output')
    return dict(id=i,kind=mode,path=mode+'.json')
def numeric(raw,pins,stage,rigs,*,source_projection=None):
    # A prospective inline model pin is only an internal solver key, never
    # a registered artifact or independently accepted transport record.
    C,dt,wind,events,spec,f,g,cells,area,stride,vel,mass,drag,initial,k,outlet=P.prepare(raw,pins,source_projection=source_projection)
    t=P.simulate(raw,pins,source_projection=source_projection); e=PPE.derive(raw,pins,t,stage,rigs,source_projection=source_projection); b=PCB.derive(raw,pins,t,stage=stage,rigs=rigs,exposure=e,source_projection=source_projection)
    need(len(t['rows'])==C.samples_n and t['scope']==b['scope']==[0,C.terminal_i],'incomplete numerical native clock')
    # Independently sum the full authored flux integral, weighted cell births,
    # receiver arrival, exits, and retained/discharged/live terminal mass.
    flux=sum(x['flux_kg_m2_s']*len(cells)*area*dt for x in t['rows'][:-1])
    births=sum(x['mass_kg'] for x in t['births']); arrived=sum(x['mass_kg'] for x in t['collector_arrivals'])
    exits=sum(x['mass_kg'] for x in t['open_boundary_exits']); drained=sum(x['mass_kg'] for x in t['outlet_discharge']); end=t['rows'][-1]
    tol=1e-9*max(1.,flux)
    need(all(abs(x)<=tol for x in (flux-births,arrived-end['collected_kg'],exits-end['escaped_kg'],drained-end['drained_kg'],initial+births-exits-drained-end['airborne_kg']-end['retained_kg'])),'independent weighted mass budget differs')
    need(all(q['force_N'] is None and not q['splash_authorized'] and not q['audio_authorized'] and q['secondary_emitted_mass_kg']==0 for q in b['contacts']),'unsupported actual impact effect')
    for x in t['event_schedule']:
        i=x['i']
        if x['verb']=='rain':wait(any(q['source_event']==x['event'] for q in t['births']),'rain event has no weighted emissions')
        if x['verb']=='runoff':wait(any(q['source_event']==x['event'] for q in t['outlet_discharge']),'runoff event has no positive numeric discharge')
    plan=W.exact_json(raw['plan'],'plan')
    wait(len(plan['places'])==1,'finite single collector cannot span multiple scene-local worlds')
    per=P.exact_index(C.hz/P.rational(plan['timing']['hz'],positive=True),'exact source/native model clock')
    for event in t['event_schedule']:
        authored=plan['timing']['actions'][event['action']]['effect']
        wait(type(authored) is int and event['i']==authored*per,'candidate onset differs from exact native source action effect tick')
    surface=next(q for q in W.exact_json(raw['motion'],'motion')['surfaces'] if q['id']==spec['receiver_surface'])
    material=spec['receiver_material']
    wait(surface.get('material')==material['name'],'native receiver material not explicitly established')
    params=dict(representative_mass_kg=dict(unit='kg',value=mass),drag_kg_s=dict(unit='kg/s',value=drag),max_flux_kg_m2_s=dict(unit='kg/m2/s',value=max(x['flux_kg_m2_s'] for x in t['rows'])),outlet_rate_s_inv=dict(unit='1/s',value=k))
    env=dict(max_wind_mps=max(P.AIR.norm(v) for v in wind),max_incident_mps=max([P.AIR.norm(q['incident_velocity_mps']) for q in b['contacts']]+[0.]),max_weighted_incident_energy_J=max([q['incident_kinetic_energy_J'] for q in b['contacts']]+[0.]))
    return dict(native_scope=t['scope'],**({'source_projection':source_projection} if source_projection is not None else {}),hz=t['hz'],events=t['event_schedule'],receiver=surface['id'],receiver_geometry_sha256=digest(surface),receiver_material=material['name'],drop_material=spec['drop']['material'],emitter=spec['emitter'],drain=spec['drain'],gravity_mps2=list(g),params=params,envelope=env,flux_integral_kg=flux,birth_mass_kg=births,arrived_mass_kg=arrived,escaped_mass_kg=exits,drained_mass_kg=drained,terminal_airborne_kg=end['airborne_kg'],terminal_retained_kg=end['retained_kg'],weighted_contacts=len(b['contacts']),possible_interception_samples=e['possible_interception_samples'],model_transport_sha256=digest(t),model_exposure_sha256=digest(e),model_contact_sha256=digest(b),geometry_holds=e['holds'],actual_wetness_verified=False,actual_collision_verified=False,actual_force_verified=False,visual_verified=False)
def request(m,c,rec,selected,guards):
    from gateset import Ctx
    s=[i for i in selected if rec[i][1]['kind']!='code']
    rigs=[i for i in s if rec[i][1]['kind']=='skeleton']
    r=A.roles(rec,[i for i in s if i not in rigs],BASE)
    need(rigs and not [i for i in guards if rec[i][1]['kind']!='code'] and all(rec[i][1].get('draft') is False for i in selected),'draft, missing rig or guard-only source')
    wait(m.source_ok(),'current source grant required');PC.approved(c,m,[*selected,*guards])
    ai=r['air'];ap,aa=rec[ai];ac=Ctx(c.root,c.project,ap,m=m,id=ai)
    q=A.qualified_track(ac,m,PC.exact(m,ac,ai),aa,ap)
    need(q['roles']['motion']==PC.pin(rec[r['motion']][1]) and q['roles']['stage']==PC.pin(rec[r['stage']][1]) and all(q['roles'][k]==PC.pin(rec[r[v]][1]) for k,v in [('wind','wind-source'),('contract','wind-contract'),('pin','wind-pin')]) and q['request'] and r['calibration'] in PC.selected(aa),'foreign qualified AIR geometry/calibration')
    wi=r['wind-field'];wp,wa=rec[wi];wc=Ctx(c.root,c.project,wp,m=m,id=wi)
    AW.approved_replay(wc,m,PC.exact(m,wc,wi),wa,wp)
    need({r[x] for x in ('motion','wind-source','wind-contract','wind-pin','air')}<=set(PC.selected(wa)),'foreign approved wind field source/AIR scope')
    def selected_up(i):
        seen=set();stack=[i]
        while stack:
            for j in PC.selected(rec[stack.pop()][1]):
                if j not in seen:seen.add(j);stack.append(j)
        return seen
    projection=None
    if SP.local_plan_record(rec,r['plan']):
        _,_,projection=SP.continuity_projection(c,m,rec,r['plan'],r['source'],r['reading'])
    else:
        need({r['source'],r['reading']}<=set(PC.selected(rec[r['plan']][1])),'foreign/guard-only normalized source lineage')
    need(r['plan'] in PC.selected(rec[r['stage']][1]) and {r['stage'],*rigs}<=selected_up(r['motion']),'foreign or guard-only stage/rig lineage')
    from studio import source_normalization as SN
    for i,fn,rule in ((r['source'],SN.source_gate,'SN-01'),(r['reading'],SN.reading_gate,'SN-02')):
        rows=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
        wait(any(x['rule']==rule and x['verdict']=='PASS' for x in rows) and not any(x['verdict']=='FAIL' for x in rows),'current independently normalized source/reading unavailable')
    raw={k:Path(rec[r[k]][0]).read_bytes() for k in P.KINDS if k!='spec'}
    pins={k:dict(PC.pin(rec[r[k]][1]),kind=rec[r[k]][1]['kind']) for k in raw}
    author=doc(rec,r['intent']);need(type(author) is dict and set(author)=={'format','spec'} and author['format']=='precipitation-authoring-1' and 'parents' not in author['spec'],'exact independently authored precipitation candidate required')
    effects=doc(rec,r['plan'])['reader']['source_effects']
    wait(any(x['field']=='precipitation' for x in effects) and all(x['verb'] in ('rain','rain_stop','runoff') for x in effects if x['field'] in ('precipitation','residual_water')),'snow/unknown phase requires distinct model; not liquid rain')
    if projection and projection.get('origin')=='canonical-chapter-panels':
        from studio import chapter_scene_ordinary as CRO
        from motion import chapter_scene_runtime as CRT
        from world import chapter_environment_native_material as EM
        # Exact current private stage and canonical documentary finite set
        # adoption are replayed; only the named set receiver can collect.
        CRO.prior(c,m,rec,r['stage'],CRO.STAGE)
        z=projection['chapter_source'];i=z['id']
        need(i in selected_up(r['plan']) and rec[i][1]['kind']=='data' and PC.pin(rec[i][1])==z,'foreign/guard-only canonical chapter package')
        raw['chapter-source']=Path(rec[i][0]).read_bytes();pins['chapter-source']=z
        metric=CRT.read(rec,projection['metric_return']['id']);adoption=metric['proof']['environment_scope']
        need(SP.digest(adoption)==projection['environment_material_scope_sha256'],'stale canonical chapter documentary material scope')
        proof=EM.motion_material_scope(doc(rec,r['stage']),doc(rec,r['motion']),adoption)
        wait(author['spec'].get('receiver_surface') in {v['surface'] for v in proof['named_set_surfaces']},'chapter collector lacks independent exact named finite set material source')
    raw['spec']=W.canon(dict(author['spec'],parents=pins))+b'\n';pins['spec']=dict(id='INLINE_MODEL_SPEC_NOT_REGISTERED',kind=P.KINDS['spec'],version=1,fp=W.sha(raw['spec']),sha256=W.sha(raw['spec']))
    result=numeric(raw,pins,doc(rec,r['stage']),{rec[i][1]['sha256']:Path(rec[i][0]).read_bytes() for i in rigs},source_projection=projection)
    need(len(set(rec[i][1]['sha256'] for i in rigs))==len(rigs),'duplicate rig bytes')
    need(result['gravity_mps2']==q['scope']['field']['gravity_mps2'] and P.rational(result['hz'])==P.rational(q['scope']['clock']['hz']),'precipitation model gravity/clock differs from qualified AIR world')
    return dict(format=REQUEST+'-1',project_identity=m.source_scope()['identity'],roles={k:PC.pin(rec[i][1]) for k,i in r.items()},rigs=sorted([PC.pin(rec[i][1]) for i in rigs],key=lambda x:x['id']),scope=result,inline_spec_sha256=pins['spec']['sha256'],independent_calibration_required=True,physical_verified=False,visual_verified=False,production_release=False)
def reference_scope(req,ref):
    s=req['scope']
    keys={'format','method','source_roles','receiver','receiver_geometry_sha256','receiver_material','drop_material','events','emitter','drain','gravity_mps2','reference_locator','coefficients','fit','domain'}
    if 'source_projection' in s:keys.add('source_projection')
    need(type(ref) is dict and set(ref)==keys and ref['format']==REFERENCE and ref['method']==A.METHOD,'missing independent documentary precipitation calibration')
    need(ref.get('source_projection')==s.get('source_projection'),'foreign exact local source/clock in documentary reference')
    need(ref['source_roles']==req['roles'] and all(ref[k]==s[k] for k in ('receiver','receiver_geometry_sha256','receiver_material','drop_material','events','emitter','drain','gravity_mps2')),'foreign current material, source timing or collector geometry')
    wait(isinstance(ref['reference_locator'],str) and len(ref['reference_locator'].strip())>=12,'independent documentary reference locator absent')
    coeff=ref['coefficients'];need(set(coeff)==set(s['params']),'incomplete model coefficient references')
    fits=ref['fit'];need(set(fits)=={'drag_kg_s','outlet_rate_s_inv'},'exact drag/outlet independent reference fit required')
    for k,w in s['params'].items():
        z=coeff[k];need(set(z)=={'unit','nominal','lower','upper'} and z['unit']==w['unit'] and all(A.finite(z[j]) for j in ('nominal','lower','upper')) and 0<=z['lower']<=z['nominal']==w['value']<=z['upper'],'invalid independent SI model coefficient range '+k)
        if k in fits:
            rows=fits[k];need(type(rows) is list and 2<=len(rows)<=1000,'missing independent distinct reference fit')
            units=('m/s','N') if k=='drag_kg_s' else ('kg','kg/s');seen=set()
            for q in rows:
                need(set(q)=={'input','input_unit','output','output_unit','uncertainty'} and (q['input_unit'],q['output_unit'])==units and all(A.finite(q[j]) for j in ('input','output','uncertainty')) and q['input']>0 and q['output']>=0 and q['uncertainty']>=0,'invalid reference fit/units')
                seen.add(q['input']);need(abs(q['output']-w['value']*q['input'])<=q['uncertainty']+1e-12 and max(0.,(q['output']-q['uncertainty'])/q['input'])>=z['lower']-1e-12 and (q['output']+q['uncertainty'])/q['input']<=z['upper']+1e-12,'independent fit contradicts coefficient/uncertainty')
            need(len(seen)>=2,'identical reference input points')
    dom=ref['domain'];need(set(dom)==set(s['envelope']) and all(A.finite(dom[k]) and dom[k]>=v>=0 for k,v in s['envelope'].items()),'model exceeds independent calibrated validity domain')
    return dict(documented_model_calibrated=True,physical_instrument_verified=False,actual_wetness_verified=False,actual_force_verified=False,visual_verified=False,production_release=False)
def facts(packet,stamp):
    q=packet['request']
    return SG.facts(action='review-precipitation-model',project=packet['project_identity']['project'],artifact=q['id'],version=q['version'],fingerprint=q['fp'],sha256=q['sha256'],gate=KIND,rule_version=RULES,decision='independent-documented-model-calibration',evidence=digest({k:v for k,v in packet.items() if k!='signature'}),signer=stamp['signer'],key_id=stamp['key_id'],event=stamp['event'],time=stamp['time'])
def verify_review(m,packet):
    sig=packet['signature'];wait(isinstance(sig,dict) and sig.get('sig'),'missing independent enrolled precipitation reviewer')
    f=facts(packet,sig);need(all(sig.get(k)==v for k,v in f.items()),'stale exact precipitation review signature')
    key=SRI.role(m,sig,'reviewer');SRI.apart(key,m.d['source'].get('key_id'))
    return key,sig['event']
def declared(c,a,mode):
    h=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(h)==1 and h[0].get('diagnostic',False) is False and h[0].get('run')==['{py}',WORKER,mode] and len(h[0].get('makes',[]))==1 and RO.matches(h[0]['makes'][0],declaration(mode,a['id'])),'exact trusted precipitation model stage')
    return h[0]
def selected(c,a,rec):
    st=declared(c,a,a['kind']);s=PC.selected(a);g=PC.guarded(a)
    need(set(st['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not [i for i in g if rec[i][1]['kind']!='code'],'wrong precipitation selected/guard scope')
    return s,g
def qualify(m,c,rec,s,g):
    from gateset import Ctx
    sem=[i for i in s if rec[i][1]['kind']!='code'];rr=[i for i in sem if rec[i][1]['kind']==REQUEST]
    need(len(rr)==1 and len(sem)==3 and all(rec[i][1].get('draft') is False for i in s) and not [i for i in g if rec[i][1]['kind']!='code'],'exact selected independent request/packet/reference')
    wait(m.source_ok(),'current source grant required');PC.approved(c,m,[*s,*g])
    ri=rr[0];rp,ra=rec[ri];cc=Ctx(c.root,c.project,rp,m=m,id=ri);req=replay(cc,m,PC.exact(m,cc,ri),ra,rp)
    extra={i:doc(rec,i) for i in sem if i!=ri};need(all(rec[i][1]['kind']=='data' for i in extra),'independent raw documentary records required')
    ids={d.get('format'):i for i,d in extra.items()};need(set(ids)=={REFERENCE,PACKET},'exact one independent reference and review packet')
    fi,pi=ids[REFERENCE],ids[PACKET];ref=extra[fi];packet=extra[pi]
    need(not ({ri,*[p['id'] for p in req['roles'].values()]} & m._all_upstream(fi)),'reference derived from target model')
    need(set(packet)=={'format','request','project_identity','reference','signature'} and packet['request']==PC.pin(ra) and packet['project_identity']==req['project_identity'] and packet['reference']==PC.pin(rec[fi][1]),'foreign exact signed scope')
    result=reference_scope(req,ref);key,event=verify_review(m,packet)
    return dict(format=RULES,request=PC.pin(ra),reference=PC.pin(rec[fi][1]),packet=PC.pin(rec[pi][1]),scope=req['scope'],roles=req['roles'],calibration=result,reviewer_key_id=key,reviewer_event=event,authority='INDEPENDENT_DOCUMENTED_FINITE_RAIN_MODEL_ONLY',production_release=False)
def derive(m,c,rec,s,g,mode):
    need(mode in MODES,'wrong precipitation model mode')
    return request(m,c,rec,s,g) if mode==REQUEST else qualify(m,c,rec,s,g)
def replay(c,m,rec,a,p):
    need(a['kind'] in MODES and a.get('draft') is False,'draft/foreign precipitation model role')
    s,g=selected(c,a,rec);d=derive(m,c,rec,s,g,a['kind']);need(doc(rec,a['id'])==d,'precipitation model output differs from independent replay')
    return d
def gate(c):
    def line(v,msg):
        a=c.m.d['artifacts'][c.id];rule='PRECIP-MODEL-REQUEST' if a['kind']==REQUEST else 'PRECIP-MODEL-QUALIFICATION'
        return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='documentary model only; actual materials, collision, wetting, snow and visual proof separate',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='independent native precipitation model and exact documentary reference',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        SP.require_local_scope(c.m,c.project,[c.id]);m,rec,a,p=SP.assert_live(c);replay(c,m,rec,a,p);SP.unchanged(c,m,rec)
        from studio import source_normalization as SN
        SN._merge_ledger(c,m)
        return line('PASS','exact finite numeric model scope; no empirical/physical or visual approval')
    except (PC.Hold,SP.Hold) as e:return line('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return line('FAIL',e)
def stage_metadata(m,root,project,s,g,output,declared_output,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'exact precipitation model mode')
    if code_only:
        need(output is None,'code-only cannot write precipitation model');return dict(format=RULES,mode=mode,production_release=False)
    need(RO.matches(declared_output,declaration(mode,declared_output['id'])),'wrong precipitation output declaration')
    SP.require_local_scope(m,project,[*s,*g]);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g)
    st=declared(c,declared_output,mode);need(set(st['inputs'])=={i for i in s if rec[i][1]['kind']!='code'},'wrong exact selected declaration')
    d=derive(live,c,rec,s,g,mode);raw=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(p,{declared_output['path']:raw});f=p/declared_output['path']
    try:
        now=CW.snapshot_same(live,c,rec,s,g);need(now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'source grant or staged model changed')
        if mode==KIND:live.keep_events()
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared_output,'sha256':W.sha(raw)},physical_verified=False,visual_verified=False,production_release=False)
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[REQUEST,KIND,'wind-field','air-tracks','motion','stage'],unit='artifact',tolerance='exact source timing, receiver, weighted mass and independently documented model reference',tolerance_source='native model and independent SI documentary reference',department='world',severity='blocking',checker=WORKER+':gate',controls=['precipitation_model_qualification:test_two_native_models'],faults=['precipitation_model_qualification:test_foreign_reference_and_domain','precipitation_model_qualification:test_missing_geometry_and_bad_mode','precipitation_model_qualification:test_unlocated_source_weather_cannot_be_promoted_to_local_scene','chapter_precipitation_projection:test_two_current_canonical_panel_projections','chapter_precipitation_projection:test_absent_chapter_package_never_falls_back_to_prose','chapter_precipitation_projection:test_panel_weather_observation_is_not_onset']) for i,p in [('PRECIP-MODEL-REQUEST','exact finite numeric precipitation model request only'),('PRECIP-MODEL-QUALIFICATION','current independently reviewed documentary finite rain model only')]]
