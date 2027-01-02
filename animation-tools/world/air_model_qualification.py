"""Independent documented calibration for the *bounded native AIR model*.

The request contains exact source identities and actual numerical model
expectations. A distinct reviewer must verify independent documentary
reference calibration, not sign generated model values alone. Native tracks
may consume the result only after exact independent re-simulation and
invariants. No instrument, empirical force, material topology, actual
contact load, perception or final pixel approval follows.
"""
import math
from pathlib import Path
from world import motion3_air as AIR,air_invariants as INV,wind_adapter as WIND,source_proof as SP
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO,source_review_identity as SRI,signer as SG
WORKER='world/air_model_qualification.py';REQUEST='air-model-calibration-request';KIND='air-model-calibration';MODES=(REQUEST,KIND)
RULES='air-model-qualification-1';PACKET='air-model-calibration-review-1';REFERENCE='air-model-material-reference-1';FIELD='air-model-field-reference-1'
METHOD='DOCUMENTED_INDEPENDENT_MODEL_CALIBRATION'
ROLES={'motion':'motion','stage':'stage','spec':'air-spec','roster':'air-roster','wind':'wind-source','contract':'wind-contract','pin':'wind-pin'}
UNITS={'mass_kg':'kg','drag_kg_s':'kg/s','length_m':'m','stiffness_N_m':'N/m','damping_kg_s':'kg/s'}
PARAMS={'tether':tuple(UNITS),'free':('mass_kg','drag_kg_s'),'rigid':()}
FORCES={'drag_kg_s':'m/s','stiffness_N_m':'m','damping_kg_s':'m/s'}
need=PC.need;wait=PC.wait
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def digest(x):return W.sha(W.canon(x))
def doc(rec,i):return SP.CEL.read(rec[i][0])
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact AIR model qualification output')
    return dict(id=i,kind=mode,path=mode+'.json')
def roles(rec,selected,want):
    s=[i for i in selected if rec[i][1]['kind']!='code']
    r={k:next((i for i in s if rec[i][1]['kind']==v),None) for k,v in want.items()}
    need(None not in r.values() and len(s)==len(set(s))==len(want) and set(r.values())==set(s),'exact selected AIR model roles')
    return r

def numeric_scope(M,S,R,D,material_pins,field_pin,field):
    """Exact native model observations only. Magnitude sum is a conservative
    bound of *unconstrained model terms at native sample times*, not peak
    substep/impact/constraint/contact force or empirical material measurement.
    """
    C,g,wind,entities=AIR.canonical(M,S);T=AIR.simulate(M,S);res=AIR.check(M,S,T)
    need(res and all(f['verdict']=='PASS' for f in res),'native numeric AIR replay incomplete or contradicted')
    inv=INV.check_invariants(M,S,T);need(inv,'independent finite AIR invariants missing')
    rows={r['id']:r for r in R['entities']};E={r['id']:r for r in S['entities']};tracks={t['id']:t for t in T['tracks']}
    need(len(rows)==len(R['entities']) and set(rows)==set(E)==set(tracks)==set(material_pins),'foreign material or native AIR entity scope')
    owners={}
    for r in D['air']['coverage']:
        for e in r['effects']:need(e not in owners,'duplicate effect ownership');owners[e]=r['id']
    need(set(owners)==set(E),'foreign/missing exact source effect subject')
    objects={o['id']:o for o in M['objects']};surfaces={s['id']:s for s in M['surfaces']}
    need(len(objects)==len(M['objects']) and len(surfaces)==len(M['surfaces']),'duplicate native object/surface')
    actual=AIR.field(C,field);need(all(AIR.norm(AIR.sub(x,y))<=WIND.RAMP_TOL*max(1.,AIR.norm(y)) for x,y in zip(actual,wind)),'wind field differs from exact native AIR spec')
    out=[]
    for e in entities:
        eid=e['id'];r=rows[eid];s=E[eid];owner=owners[eid];mode=e['mode'];p=material_pins[eid]
        need(p['sha256']==r['source_sha256'] and r['source']==s['material_source'] and all(r.get(k)==s.get(k) for k in ('id','kind','mode','anchor')),'foreign source material identity')
        if mode=='tether':
            a=s['anchor'];need(a['actor']==owner and owner in M['skeletons'],'tether owner/approved rig absent')
            geometry=dict(kind='native-actor-joint-anchor',actor=owner,joint=a['joint'],rig_sha256=M['skeletons'][owner]['sha256'],anchor_samples_sha256=digest(e['anchor']),length_m=s['length_m'])
        elif mode=='free':
            sid=s['settle_surface']
            if sid is None:geometry=dict(kind='explicit-no-finite-receiver',reason=s['no_surface_reason'])
            else:
                need(sid in surfaces and surfaces[sid]['object'] in objects,'foreign finite receiver surface')
                o=objects[surfaces[sid]['object']];need(o['static'] is True,'unsupported moving receiver')
                geometry=dict(kind='finite-static-receiver',surface=sid,object=o['id'],receiver_sha256=digest([surfaces[sid],o]))
            geometry.update(initial_position_m=s['initial_position_m'])
        else:
            wait(owner in objects,'rigid effect has no exact registered native set/prop object')
            o=objects[owner];wait(o['static'] is True and len(o['transforms'])==1 and AIR.norm(AIR.sub(tuple(o['transforms'][0]['p']),tuple(s['position_m'])))<=AIR.EPS,'rigid effect is not bound to fixed native object origin')
            geometry=dict(kind='fixed-native-object',object=owner,object_sha256=digest(o),position_m=s['position_m'])
        envelope=dict(max_incident_mps=0.,max_relative_mps=0.,max_sampled_unconstrained_force_N=0.,exposure_min=None,exposure_max=None)
        if mode!='rigid':
            exposure=e['exposure'];envelope.update(exposure_min=min(exposure),exposure_max=max(exposure))
            for k,row in enumerate(tracks[eid]['samples']):
                p0=row['points_m'][-1];v=row['velocities_mps'][-1];u=AIR.mul(wind[k],exposure[k]);rel=AIR.norm(AIR.sub(u,tuple(v)))
                # The tether formula's drag/damping/spring/grav terms; no
                # estimate of constraint reactions or actual force peaks.
                force=e['drag']*rel+e['m']*AIR.norm(g)
                if mode=='tether':
                    av=tuple(row['velocities_mps'][0]);root=tuple(row['points_m'][0])
                    force+=e['k']*AIR.norm(AIR.sub(AIR.add(root,e['rest']),tuple(p0)))+e['damp']*AIR.norm(AIR.sub(tuple(v),av))
                need(all(finite(x) for x in (force,rel,AIR.norm(u))),'nonfinite modeled calibration envelope')
                envelope['max_incident_mps']=max(envelope['max_incident_mps'],AIR.norm(u));envelope['max_relative_mps']=max(envelope['max_relative_mps'],rel);envelope['max_sampled_unconstrained_force_N']=max(envelope['max_sampled_unconstrained_force_N'],force)
        out.append(dict(id=eid,kind=r['kind'],mode=mode,owner=owner,material=p,material_source=r['source'],geometry=geometry,geometry_sha256=digest(geometry),coefficient_values={k:dict(unit=UNITS[k],value=s[k]) for k in PARAMS[mode]},exposure_sha256=digest(s['exposure']) if mode!='rigid' else None,model_envelope=envelope,track_sha256=digest(tracks[eid])))
    return dict(clock=dict(hz=M['hz'],samples_n=C.samples_n),field=dict(source=field_pin,samples=[dict(i=i,velocity_mps=list(v)) for i,v in enumerate(wind)],gravity_mps2=list(g),native_field_sha256=digest(S['field']),adapted_field_sha256=digest(field)),entities=out,
                expected_track_sha256=W.sha(W.canon(T)+b'\n'),model_invariants=inv,authority='NUMERIC_MODEL_EXPECTATION_NOT_INSTRUMENT_OR_VISUAL_PROOF')

def request(m,c,rec,selected,guards):
    from gateset import Ctx
    from world import approved_world_compile as AWC,approved_wind as AW
    r=roles(rec,selected,ROLES)
    need(not [i for i in guards if rec[i][1]['kind']!='code'] and all(rec[i][1].get('draft') is False for i in selected),'draft or guard-only AIR model input')
    wait(m.source_ok(),'current source grant required');PC.approved(c,m,[*selected,*guards])
    si=r['spec'];p,a=rec[si];sc=Ctx(c.root,c.project,p,m=m,id=si);src=AWC.approved_replay(sc,m,PC.exact(m,sc,si),a,p)
    need(src['ledger'].get('format')==SP.NATIVE_FORMAT,'native source material evidence required')
    need({r['stage'],r['motion'],r['roster']}<=set(PC.selected(a)),'foreign exact native AIR source geometry')
    for key,kind in [('wind','wind-source'),('contract','wind-contract'),('pin','wind-pin')]:
        i=r[key];f,b=rec[i];cc=Ctx(c.root,c.project,f,m=m,id=i)
        AW.approved_replay(cc,m,PC.exact(m,cc,i),b,f)
        need({r['motion'],r['spec']}<=set(PC.selected(b)),'wind predecessor from foreign native AIR source')
        if key in ('contract','pin'):need(r['wind'] in PC.selected(b),'foreign wind source')
        if key=='pin':need(r['contract'] in PC.selected(b),'foreign wind contract')
    M,S,R=[doc(rec,r[k]) for k in ('motion','spec','roster')]
    raw=Path(rec[r['wind']][0]).read_bytes();P=doc(rec,r['pin']);C=doc(rec,r['contract']);F=WIND.adapt(M,raw,P['pin'],C)
    D=doc(rec,src['raw']['id']);claims=src['claims'];mp={}
    for j,row in enumerate(D['air']['scope']):
        claim=claims[f'/air/scope/{j}/source_sha256'];need(claim['relation']=='artifact-hash','material lacks exact independent source artifact')
        ref=claim['evidence']['artifact'];need(ref==PC.pin(rec[ref['id']][1]),'stale exact material artifact');mp[row['id']]=ref
    fp=claims['/air/field/samples']['evidence']['artifact'];need(fp==PC.pin(rec[fp['id']][1]),'stale wind field evidence')
    result=numeric_scope(M,S,R,D,mp,fp,F)
    return dict(format=REQUEST+'-1',project_identity=m.source_scope()['identity'],roles={k:PC.pin(rec[i][1]) for k,i in r.items()},scope=result,independent_calibration_required=True,physical_verified=False,visual_verified=False,production_release=False)

def reference_fit(ref,e):
    need(type(ref) is dict and set(ref)=={'format','method','entity','kind','mode','source_material','geometry_sha256','reference_locator','coefficients','force_fit','domain','exposure_sha256'} and ref['format']==REFERENCE and ref['method']==METHOD,'unknown/unmeasured material calibration reference')
    need(ref['entity']==e['id'] and ref['kind']==e['kind'] and ref['mode']==e['mode'] and ref['source_material']==e['material'] and ref['geometry_sha256']==e['geometry_sha256'] and ref['exposure_sha256']==e['exposure_sha256'],'foreign material role/geometry/exposure calibration')
    wait(isinstance(ref['reference_locator'],str) and len(ref['reference_locator'].strip())>=12,'actual independent calibration reference locator required')
    want=e['coefficient_values'];coeff=ref['coefficients'];fit=ref['force_fit']
    need(type(coeff) is dict and set(coeff)==set(want) and type(fit) is dict and set(fit)==set(want)&set(FORCES),'missing/foreign calibrated coefficient or force-reference fit')
    for k,w in want.items():
        z=coeff[k];need(type(z) is dict and set(z)=={'unit','nominal','lower','upper'} and z['unit']==w['unit'] and all(finite(z[j]) for j in ('nominal','lower','upper')) and 0<=z['lower']<=z['nominal']<=z['upper'],'invalid calibrated SI coefficient interval')
        need(z['nominal']==w['value'] and z['lower']<=w['value']<=z['upper'] and (k not in ('mass_kg','length_m') or z['lower']>0),'actual model coefficient outside independent calibrated reference')
        if k in fit:
            obs=fit[k];need(type(obs) is list and len(obs)>=2 and len(obs)<=1000,'independent reference force-fit points missing')
            xs=[]
            for q in obs:
                need(type(q) is dict and set(q)=={'input','input_unit','force_N','uncertainty_N'} and q['input_unit']==FORCES[k] and all(finite(q[j]) for j in ('input','force_N','uncertainty_N')) and q['input']>0 and q['force_N']>=0 and q['uncertainty_N']>=0,'invalid reference force/units')
                xs.append(q['input']);need(abs(q['force_N']-w['value']*q['input'])<=q['uncertainty_N']+1e-12,'actual model force coefficient contradicts independent reference fit')
                lo=max(0.,(q['force_N']-q['uncertainty_N'])/q['input']);hi=(q['force_N']+q['uncertainty_N'])/q['input']
                need(lo>=z['lower']-1e-12 and hi<=z['upper']+1e-12,'reference force uncertainty exceeds the independent coefficient calibration interval')
            need(len(set(xs))>=2,'reference fit needs distinct positive input points')
    dom=ref['domain'];env=e['model_envelope'];need(type(dom) is dict and set(dom)==set(env),'exact independent model validity domain required')
    for k in ('max_incident_mps','max_relative_mps','max_sampled_unconstrained_force_N'):
        need(finite(dom[k]) and dom[k]>=env[k]>=0,'actual sampled model envelope exceeds independent calibration domain '+k)
    if e['mode']=='rigid':need(dom['exposure_min'] is None and dom['exposure_max'] is None,'rigid exposure cannot imply force evidence')
    else:need(all(finite(dom[k]) for k in ('exposure_min','exposure_max')) and 0<=dom['exposure_min']<=env['exposure_min']<=env['exposure_max']<=dom['exposure_max']<=1,'actual exposure outside calibrated model validity domain')

def field_fit(ref,field):
    need(type(ref) is dict and set(ref)=={'format','method','source_field','reference_locator','samples','gravity_mps2','velocity_uncertainty_mps'} and ref['format']==FIELD and ref['method']==METHOD,'unknown/unmeasured wind calibration reference')
    need(ref['source_field']==field['source'] and ref['gravity_mps2']==field['gravity_mps2'] and isinstance(ref['reference_locator'],str) and len(ref['reference_locator'].strip())>=12,'foreign calibrated field/gravity reference')
    need(finite(ref['velocity_uncertainty_mps']) and ref['velocity_uncertainty_mps']>=0,'missing independent field model uncertainty')
    # Do not use uncertainty to excuse mismatched nominal source samples.
    actual=ref['samples'];want=field['samples'];need(type(actual) is list and len(actual)==len(want),'incomplete independently calibrated field samples')
    for r,q in zip(actual,want):
        need(type(r) is dict and set(r)=={'i','velocity_mps'} and r['i']==q['i'] and type(r['velocity_mps']) is list and len(r['velocity_mps'])==3 and all(finite(v) for v in r['velocity_mps']),'invalid independent native field sample')
        need(AIR.norm(AIR.sub(tuple(r['velocity_mps']),tuple(q['velocity_mps'])))<=WIND.RAMP_TOL*max(1.,AIR.norm(q['velocity_mps'])),'calibrated field nominal velocity differs from native source')

def review_evidence(packet,private_scope_sha256=None):
    # An original source packet predates its own grant. A private reply must
    # also cover the current grant and ordered request/reference subject.
    unsigned={k:v for k,v in packet.items() if k!='signature'}
    if private_scope_sha256 is None:return digest(unsigned)
    need(packet.get('format')==PACKET and W.ishex(private_scope_sha256),
         'exact current private AIR review subject required')
    return digest(dict(private_scope_sha256=private_scope_sha256,packet=unsigned))

def review_facts(packet,stamp,*,private_scope_sha256=None):
    q=packet['request']
    return SG.facts(action='review-air-model-calibration',project=packet['project_identity']['project'],artifact=q['id'],version=q['version'],fingerprint=q['fp'],sha256=q['sha256'],gate='air-model-calibration',rule_version=RULES,decision='independent-documented-model-calibration',evidence=review_evidence(packet,private_scope_sha256),signer=stamp['signer'],key_id=stamp['key_id'],event=stamp['event'],time=stamp['time'])

def calibration_scope(req,reqpin,packet,references,*,private_scope_sha256=None):
    """Exact current packet scope and numerical independent reference fit.
    Does not confer signature authority; actual registered wrapper verifies
    independently enrolled role and current source grant.
    """
    need(type(packet) is dict and set(packet)=={'format','request','project_identity','references','signature'} and packet['format']==PACKET and packet['request']==reqpin and packet['project_identity']==req['project_identity'],'wrong exact AIR calibration review request/project')
    pins=[x[0] for x in references.values()]
    need(packet['references']==sorted(pins,key=lambda p:p['id']) and len(pins)==len(references),'foreign or missing independent calibration reference pins')
    expect={e['id']:e for e in req['scope']['entities']};seen={};field=[]
    for i,(pin,d) in references.items():
        need(i==pin['id'],'foreign independent reference identity')
        if d.get('format')==FIELD:field.append((pin,d));continue
        need(d.get('format')==REFERENCE and d.get('entity') in expect and d['entity'] not in seen,'foreign or duplicate independent material reference')
        reference_fit(d,expect[d['entity']]);seen[d['entity']]=pin
    wait(set(seen)==set(expect) and len(field)==1,'missing actual independent field/material calibration references')
    field_fit(field[0][1],req['scope']['field'])
    return dict(field=field[0][0],materials=seen,review_scope_sha256=review_evidence(packet,private_scope_sha256),calibrated_model_only=True,physical_instrument_verified=False,actual_force_verified=False,visual_verified=False,production_release=False)

def verify_review(m,packet,*,private_scope_sha256=None):
    sig=packet['signature'];wait(isinstance(sig,dict) and sig.get('sig'),'missing current independently enrolled calibrated-model reviewer')
    f=review_facts(packet,sig,private_scope_sha256=private_scope_sha256);need(all(sig.get(k)==v for k,v in f.items()),'stale or foreign exact calibration reviewer signature facts')
    key=SRI.role(m,sig,'reviewer');SRI.apart(key,m.d['source'].get('key_id'))
    return key,sig['event']

def stage_declared(c,a,mode):
    hits=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('diagnostic',False) is False and hits[0].get('run')==['{py}',WORKER,mode] and len(hits[0].get('makes',[]))==1 and RO.matches(hits[0]['makes'][0],declaration(mode,a['id'])),'exact trusted AIR model metadata stage required')
    return hits[0]
def selected_declared(c,a,rec):
    st=stage_declared(c,a,a['kind']);s=PC.selected(a);g=PC.guarded(a)
    need(set(st['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not [i for i in g if rec[i][1]['kind']!='code'],'AIR model stage selected source/guard scope differs')
    return s,g

def _current_request(m,c,rec,selected,guards):
    from gateset import Ctx
    s=[i for i in selected if rec[i][1]['kind']!='code']
    rr=[i for i in s if rec[i][1]['kind']==REQUEST];need(len(rr)==1,'exact selected AIR calibration request')
    ri=rr[0];rc,ra=rec[ri];need(not [i for i in guards if rec[i][1]['kind']!='code'] and all(rec[i][1].get('draft') is False for i in selected),'draft or guard-only AIR calibration reference')
    wait(m.source_ok(),'current source grant required');PC.approved(c,m,[*selected,*guards])
    # Rebuild request from exact current approved inputs, never a detached
    # expected hash supplied by the calibration producer.
    cc=Ctx(c.root,c.project,rc,m=m,id=ri);rrec=PC.exact(m,cc,ri);need(all(rec.get(i)==v for i,v in rrec.items()),'AIR request exact ancestry changed')
    rs,rg=selected_declared(cc,ra,rrec);req=request(m,cc,rrec,rs,rg);need(doc(rec,ri)==req,'current AIR calibration request differs')
    need(ra['id']==ri,'foreign AIR calibration request identity')
    return req,ra,s

def _review(m,rec,req,ra,packet,docs,*,private):
    ri=ra['id']
    need(all(rec[i][1]['kind']=='data' for i in docs),'exact independent raw AIR references')
    # Raw independent reference cannot derive from model request, simulated
    # tracks, spec or anything that would merely echo the target coefficients.
    target={ri,*[r['id'] for r in req['roles'].values()]}
    for i,d in docs.items():
        need(d.get('format') in (REFERENCE,FIELD) and not (target&m._all_upstream(i)) and not any(m.d['artifacts'][j]['kind']=='air-tracks' for j in m._all_upstream(i)),'calibration reference derives from target model, track or request instead of independent input')
    need(type(private) is bool,'exact AIR review route required')
    subject=None
    if private:
        from studio import typed_air_intake as TAI
        subject=digest(TAI._subject(m,rec,[ri,*docs]))
    scope=calibration_scope(req,PC.pin(ra),packet,{i:(PC.pin(rec[i][1]),d) for i,d in docs.items()},private_scope_sha256=subject)
    key,event=verify_review(m,packet,private_scope_sha256=subject)
    return scope,key,event

def qualify(m,c,rec,selected,guards):
    req,ra,s=_current_request(m,c,rec,selected,guards)
    ri=ra['id']
    extras=set(s)-{ri}
    private=[i for i in extras if rec[i][1]['kind']!='data']
    if private:
        from studio import typed_air_intake as TAI
        need(len(private)==1 and len(s)>=4 and s[:2]==[ri,private[0]]
             and rec[private[0]][1]['kind']==TAI.KIND,'foreign private AIR calibration evidence')
        pi=private[0]
        packet=TAI.require_packet(m,c,rec,s)
        docs={i:doc(rec,i) for i in s[2:]}
    else:
        need(extras and all(rec[i][1]['kind']=='data' for i in extras),'exact independent raw AIR calibration documents')
        docs={i:doc(rec,i) for i in extras};pack=[i for i,d in docs.items() if d.get('format')==PACKET]
        need(len(pack)==1,'exact one signed independent calibration reviewer packet')
        pi=pack[0];packet=docs.pop(pi)
    scope,key,event=_review(m,rec,req,ra,packet,docs,private=bool(private))
    return dict(format=RULES,request=PC.pin(ra),packet=PC.pin(rec[pi][1]),roles=req['roles'],scope=req['scope'],calibration=scope,reviewer_key_id=key,reviewer_event=event,authority='CURRENT_INDEPENDENT_DOCUMENTED_NUMERIC_MODEL_CALIBRATION_ONLY',physical_instrument_verified=False,actual_force_verified=False,visual_verified=False,production_release=False)
def derive(m,c,rec,selected,guards,mode):
    return request(m,c,rec,selected,guards) if mode==REQUEST else qualify(m,c,rec,selected,guards)
def replay(c,m,rec,a,p):
    need(a['kind'] in MODES and a['draft'] is False,'draft or foreign AIR model qualification')
    s,g=selected_declared(c,a,rec);d=derive(m,c,rec,s,g,a['kind']);need(doc(rec,a['id'])==d,'AIR model result differs from exact independent replay')
    return d
def gate(c):
    def row(v,msg):
        a=c.m.d['artifacts'][c.id];return [dict(rule='AIR-MODEL-REQUEST' if a['kind']==REQUEST else 'AIR-MODEL-QUALIFICATION',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg[:300],expected='exact independent source/material documented model calibration; no empirical force, visual or release approval',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current source-approved AIR field/geometry and independent calibrated model references',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        SP.require_local_scope(c.m,c.project,[c.id]);m,rec,a,p=SP.assert_live(c);replay(c,m,rec,a,p);SP.unchanged(c,m,rec)
        from studio import source_normalization as SN
        SN._merge_ledger(c,m)
        return row('PASS','exact native numerical model scope'+(' and independently signed documentary reference calibration' if a['kind']==KIND else '; independent calibration required'))
    except (PC.Hold,SP.Hold) as e:return row('NEEDS REVIEW',str(e))
    except (Exception,SystemExit) as e:return row('FAIL',str(e))
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'exact AIR model metadata mode')
    if code_only:
        need(output is None,'code-only cannot write AIR model qualification');return dict(format=RULES,mode=mode,production_release=False)
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong AIR model output declaration')
    SP.require_local_scope(m,project,[*selected,*guards]);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    st=stage_declared(c,declared,mode);need(set(st['inputs'])=={i for i in selected if rec[i][1]['kind']!='code'},'wrong exact AIR model selected declaration')
    d=derive(live,c,rec,selected,guards,mode);raw=W.canon(d)+b'\n'
    CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now=CW.snapshot_same(live,c,rec,selected,guards);need(now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'AIR source grant or staged calibration changed')
        if mode==KIND:live.keep_events()
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},physical_verified=False,visual_verified=False,production_release=False)

def qualified_track(c,m,rec,a,p):
    """Actual track consumes exact currently independently reviewed calibration
    selected before track generation. Never accepts draft or an expected hash
    without independent numeric and signed reviewer replay.
    """
    from gateset import Ctx
    need(a['kind']=='air-tracks' and a.get('draft') is False,'draft AIR track cannot use model qualification')
    s=PC.selected(a);g=PC.guarded(a)
    r=roles(rec,s,{'motion':'motion','stage':'stage','spec':'air-spec','roster':'air-roster','calibration':KIND})
    need(not [i for i in g if rec[i][1]['kind']!='code'],'guard-only AIR model calibration refused')
    PC.approved(c,m,[*s,*g]);i=r['calibration'];cp,ca=rec[i];cc=Ctx(c.root,c.project,cp,m=m,id=i)
    d=replay(cc,m,PC.exact(m,cc,i),ca,cp)
    need(all(d['roles'][k]==PC.pin(rec[r[k]][1]) for k in ('motion','stage','spec','roster')),'AIR calibration belongs to another native motion/spec/stage/roster')
    M,S=doc(rec,r['motion']),doc(rec,r['spec']);T=SP.CEL.read(p)
    need(W.sha(Path(p).read_bytes())==d['scope']['expected_track_sha256'] and all(f['verdict']=='PASS' for f in AIR.check(M,S,T)) and INV.check_invariants(M,S,T),'actual AIR track differs from independent calibrated model replay')
    return d

REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[REQUEST,KIND,'air-spec','air-roster','wind-source','motion'],unit='artifact',tolerance='exact model input/source geometry, independently documented reference fit and reviewer scope',tolerance_source='current source/material identity, SI model fit and declared validity limits',department='world',severity='blocking',checker=WORKER+':gate',controls=['air_model_qualification:test_two_independent_numeric_models'],faults=['air_model_qualification:test_missing_foreign_or_bad_reference','air_model_qualification:test_wrong_field_force_or_geometry','air_model_qualification:test_wrong_review_scope']) for i,p in [('AIR-MODEL-REQUEST','exact complete native model request only'),('AIR-MODEL-QUALIFICATION','current independent documentary calibrated model review, no empirical or visual proof')]]
