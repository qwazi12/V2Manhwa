"""Pre-render supplied source-view projection; distinct from original artwork.

Conditional opaque, view-invariant texel mapping only. Actual target source
art remains held until independently observed and adopted. No inpaint, alpha
guess, optical-depth, physical light, renderer layer or release authority.
All actual source reads and image generation are future signed media stages.
"""
from pathlib import Path
from finish import production_cels as PC,background_projection_preflight as BP,background_raster as BR,background_observation as V
from world import supplied_background_adoption as SBA,environment_art_returns as EAR,environment_art_jobs as J,background_plan as B
from render import environment_recipe as ER,raster_provenance as RPV,proof_on_record as P
from motion import worker as W
from studio import media_authority as MA,role_output as RO,signer as SG
from studio.art_terminal_verifier import signed
from studio.manifest import Manifest
import numpy as np
REQUEST='supplied-background-projection-request'
CANDIDATE='supplied-background-projection-candidate'
OBS='supplied-background-projection-observation'
WORKER='world/supplied_background_projection.py'
RULES='supplied-background-projection-1'
MODEL_REVIEW='supplied-projection-model-review'
MODEL_OWNER='supplied-projection-model-owner'
TARGET_REVIEW='supplied-projection-target-review'
TARGET_OWNER='supplied-projection-target-owner'
need=PC.need;wait=PC.wait
MODES=(REQUEST,CANDIDATE,OBS)
ROLES={REQUEST:['plate',J.KIND],CANDIDATE:[REQUEST,'plate',J.KIND],OBS:[CANDIDATE,REQUEST,'plate',J.KIND]}

def declaration(mode,id,job=None,use=None):
    need(mode in MODES and PC.AD.ident(id),'invalid exact supplied projection declaration')
    if mode==REQUEST:
        need(W.ishex(job) and type(use) is dict,'exact target job/use required')
        EAR.declaration(EAR.PLATE,id,job,use) # strict exact native use shape
        return dict(id=id,kind=mode,path=RO.scoped(id,mode+'.json'),job=job,use=use)
    need(job is None and use is None,'projection target scope comes only from request')
    return dict(id=id,kind=mode,path=RO.scoped(id,mode+('.png' if mode==CANDIDATE else '.json')))

def job(work,id):
    hits=[q for q in work['jobs'] if q['id']==id]
    need(len(hits)==1,'exact independently derived environment job required')
    j=hits[0]
    need(j['id']==W.sha(W.canon({k:v for k,v in j.items() if k!='id'})) and j['scope_sha256']==W.sha(W.canon(j['scope'])) and j['scope']['role']=='background' and j['scope']['prop'] is None and j['scope']['actor_placeholders'] is False,'wrong current source background job')
    return j

def compatible(source,target):
    """Source camera may differ; no source surface/illumination change.
    Same state label alone cannot establish equivalence."""
    need(source['role']==target['role']=='background','not background source')
    for key in ('scene','location','state','canvas','surfaces','sky','palette','prop','actor_placeholders','transparent_outside_prop'):
        wait(PC.same(source[key],target[key]),'cross-view '+key+' changed; new independently reviewed source art required')
    wait(not PC.same(source['camera'],target['camera']),'not a distinct camera view; use exact original supplied view')
    return True

def request(m,project,plate,work,job_id,use):
    """Metadata-only; never opens the actual plate or original source PNG."""
    current=Manifest(m.path,project=m.project,trust=m.trust);need(current.d==m.d,'stale projection request manifest');A=m.d['artifacts']
    a=SBA.record(A,plate,'plate');wa=SBA.record(A,work,J.KIND)
    need(SBA.supplied_plate(a,A),'projection starting source must be original independently adopted supplied plate, not a prior projection')
    ancestry=SBA.metadata_closure(A,plate);SBA.metadata_closure(A,work)
    need(work in ancestry,'foreign target geometry work set')
    hits=[z for z in project['stages'] if z.get('run')==['{py}',SBA.WORKER,SBA.PLATE] and len(z.get('makes',[]))==1 and z['makes'][0]['id']==plate]
    need(len(hits)==1,'exact original supplied plate declaration required')
    o=hits[0]['makes'][0];need(o==SBA.plate_declaration(plate,o['job'],o['use']) and a.get('shot')==o['shot'] and a.get('frames')==o['frames'],'foreign supplied source plate scope')
    need([A[i]['kind'] for i in PC.selected(a) if A[i]['kind']!='code']==SBA.PLATE_ROLES and hits[0]['inputs']==PC.selected(a),'source plate selected roles differ')
    ar=next(A[i] for i in PC.selected(a) if A[i]['kind']==SBA.ADOPT)
    raw=m.file(work).read_bytes();need(W.sha(raw)==wa['sha256'],'changed exact work metadata');d=W.exact_json(raw,'environment work')
    need(d['format']==J.FORMAT and d['version']==J.RULES and d['authority']=='SOURCE_GEOMETRY_ART_WORK_ONLY_NO_ART_OR_PROVIDER_APPROVAL' and d['jobs_sha256']==W.sha(W.canon({k:v for k,v in d.items() if k!='jobs_sha256'})),'foreign work authority')
    need({'background-layout','motion','camera','picture-plan'}<=set(d['inputs']) and all(q['id'] in ancestry and q==PC.pin(A[q['id']]) for q in d['inputs'].values()),'stale exact work geometry pins')
    source=job(d,o['job']);target=job(d,job_id)
    need(o['use'] in source['uses'] and use in target['uses'] and source['id']!=target['id'],'source/target native use or job differs')
    compatible(source['scope'],target['scope'])
    need(Manifest(m.path,project=m.project,trust=m.trust).d==current.d,'source request changed')
    return dict(format=REQUEST+'-1',project=m.project,scope_id=m.d['scope_id'],source_plate=PC.pin(a),source_adoption=PC.pin(ar),work=PC.pin(wa),geometry=d['inputs'],source_job=source['id'],source_use=o['use'],source_guide=source['scope'],target_job=target['id'],target_use=use,target_guide=target['scope'],target_uses=target['uses'],authority='CONDITIONAL_SOURCE_PROJECTION_WORK_ONLY',actual_pixels_verified=False,production_release=False)

def model_packet_shape(p,d,ref):
    """Human authored source model, not inferred optics or approval.
    Any unknown/transmissive/reflective surface fails this narrow mapping."""
    PC.keys(p,'format request source_plate surfaces','independent conditional projection material review')
    need(p['format']==MODEL_REVIEW+'-1' and p['request']==ref and p['source_plate']==d['source_plate'],'foreign model request')
    g=d['source_guide'];wait(bool(g['source_refs']),'independent source material evidence missing');expected={q['id']:q['material'] for q in g['surfaces']}
    if g['sky'] is not None:expected[g['sky']['id']]=g['sky']['material']
    rows=p['surfaces'];need(type(rows) is list and len(rows)==len(expected),'incomplete exact projection material coverage')
    by={x['surface']:x for x in rows};need(set(by)==set(expected) and len(by)==len(rows),'duplicate/foreign projection material')
    for sid,x in by.items():
        PC.keys(x,'surface material model source_refs','reviewed optical model')
        need(x['material']==expected[sid] and x['source_refs']==g['source_refs'],'foreign material or source evidence')
        wait(x['model']=='OPAQUE_VIEW_INVARIANT_SOURCE_CANDIDATE','unknown, transparent, reflective or view-dependent source material '+sid)
    return p

def model_evidence(p):
    return [dict(rule=MODEL_REVIEW,verdict='PASS',observed='Independent reviewer assessed conditional source appearance model only; actual target artwork review remains separate',packet=p)]
def model_owner_evidence(p,ref):
    return [dict(rule=MODEL_OWNER,verdict='PASS',observed='Owner chose exact conditional mapping candidate scope; no actual target art or release permission',scope=dict(request=ref,packet_sha256=W.sha(W.canon(p))))]

def signed_pair(m,a,d):
    wait(m.verdict(a['id'],MODEL_REVIEW,RULES) and m.verdict(a['id'],MODEL_OWNER,RULES),'current independent conditional model review and separate owner decision missing')
    r=signed(m,a,MODEL_REVIEW,RULES,'reviewer');o=signed(m,a,MODEL_OWNER,RULES,'owner')
    e=r['evidence'];need(type(e) is list and len(e)==1 and 'packet' in e[0] and e==model_evidence(e[0]['packet']),'exact conditional model packet missing')
    p=model_packet_shape(e[0]['packet'],d,PC.pin(a));need(o['evidence']==model_owner_evidence(p,PC.pin(a)) and o['by']==m.d['source']['by'] and o['key_id']==m.d['source']['key_id'] and o['key_id']!=r['key_id'] and SBA.principal(o['by'])!=SBA.principal(r['by']),'conditional projection owner/reviewer scope differs')
    return p

def projected_pixels(Lsource,Ltarget,d,rgba,observation):
    """Pure deterministic mapping. No unknown fill and no actual approval."""
    su,tu=d['source_use'],d['target_use'];sf=ER.frame_record(Lsource,su['shot'],su['i']);tf=ER.frame_record(Ltarget,tu['shot'],tu['i'])
    need(Lsource.w==Ltarget.w and Lsource.h==Ltarget.h and sf['location']==tf['location'],'source/target canvas/location differs')
    wait({k:v for k,v in sf['state'].items() if k!='i'}=={k:v for k,v in tf['state'].items() if k!='i'} and sf['palette']==tf['palette'] and sf['surface_materials']==tf['surface_materials'],'semantic weather/light or material state differs')
    wait(B.same_dynamic_set(Ltarget.geometry(tf['location'],tf['i']),Lsource.geometry(sf['location'],sf['i'])),'changed set pose')
    wait(not sf['no_surface_objects'] and not tf['no_surface_objects'],'unmodeled finite source/target geometry')
    # The approved plate is actor/prop-free; only isolated background rays
    # participate. Props remain separate downstream obligations.
    from types import SimpleNamespace
    def isolated(L):
        return SimpleNamespace(w=L.w,h=L.h,shotloc=L.shotloc,cams=L.cams,locations=L.locations,
            geometry=lambda loc,i:{k:v for k,v in L.geometry(loc,i).items() if v['role']!='prop'})
    src,tgt=isolated(Lsource),isolated(Ltarget)
    g=V.rays(src,su['shot'],su['i'])
    labels=V.unpack(observation['surface_runs'],Lsource.w*Lsource.h,g['ids']).reshape(Lsource.h,Lsource.w)
    wait(np.all(labels>=0) and not np.any(g['tie']) and np.array_equal(labels,g['labels']),'unobserved/ambiguous source background ownership')
    rgba=np.asarray(rgba);need(rgba.dtype==np.uint8 and rgba.shape==(Lsource.h,Lsource.w,4) and V.digest(rgba)==observation['rgba_sha256'] and np.all(rgba[:,:,3]==255),'observed current source RGBA differs')
    id=d['source_plate']['id'];p={id:dict(location=sf['location'],state=sf['state']['id'],surfaces=sorted(observation['surface_rgba']))}
    obs={id:(g,labels,True)};q=BP.registration(tgt,tf,p,obs);summary=BP.summary(tgt,tf,p,obs)
    wait(not summary['unknown'] and not summary['ambiguous'],'target disocclusion/unknown/ambiguous source; new independently reviewed artwork required')
    result=BR.compose_pixels(q,summary,{id:rgba},{id:V.digest(rgba[:,:,:3])})
    wait(not result['unknown_foreground'].any(),'target disocclusion/unknown/ambiguous source; new independently reviewed artwork required')
    out=result['rgba'];return out,dict(mapping=summary,rgba_sha256=V.digest(out),authority='CONDITIONAL_DETERMINISTIC_SOURCE_MAPPING_ONLY',actual_target_observer_verified=False,production_release=False)

def media_source(m,c,ids,o):
    """Future exact source projection; permission precedes every source read."""
    need(o['kind'] in (CANDIDATE,OBS),'actual source projection media mode required')
    MA.active(o['kind']);MA.require(m,c.project,o['kind'],o)
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'actual projection requires current enrolled trust')
    rp,pi,wi=ids;rec=PC.exact(m,c,rp);a=rec[rp][1];need(a['kind']==REQUEST and PC.noncode(a,rec)==[pi,wi],'exact current projection request source')
    PC.approved(c,m,[rp,pi,wi]);old=W.exact_json(rec[rp][0].read_bytes(),'projection request')
    d=request(m,c.project,pi,wi,old['target_job'],old['target_use']);need(PC.same(old,d),'stale exact projection request')
    signed_pair(m,a,d)
    base,op,D,u=EAR.plate_evidence(rec,pi,c,m);need(D['source_kind']==SBA.SOURCE and D['adoption']==d['source_adoption'] and D['guide']==d['source_guide'] and D['work_orders']==d['work'] and u==d['source_use'],'wrong independently observed original source plate')
    M,C,Q,L=(W.exact_json(rec[d['geometry'][k]['id']][0].read_bytes(),'projection geometry') for k in ('motion','camera','picture-plan','background-layout'))
    def layout(u):return B.Layout(M,L,Q,C,B.MotionClock.from_motion(M),B.export_rate(int(u['rate'])),*Q['size'])
    MA.active(o['kind']);raw=RPV.stable(rec,pi,P.MAX_PNG);rgba=RPV.decode_image(raw,Q['size'],'plate')[:,:,[2,1,0,3]].copy()
    out,receipt=projected_pixels(layout(d['source_use']),layout(d['target_use']),d,rgba,D['observation'])
    MA.active(o['kind']);need(rec==PC.exact(m,c,rp),'projection source changed')
    return out,receipt,d,layout(d['target_use'])

def target_packet_shape(p,d,request_ref,candidate_ref):
    PC.keys(p,'format request candidate source_plate job use surface_runs rgba_sha256 surface_rgba source_refs review landmarks','independently reviewed projected target')
    need(p['format']==TARGET_REVIEW+'-1' and p['request']==request_ref and p['candidate']==candidate_ref and p['source_plate']==d['source_plate'] and p['job']==d['target_job'] and p['use']==d['target_use'],'foreign independent target observation scope')
    # Reuse full source-ownership and landmark packet checks, but bind
    # distinct projected target candidate; never relabel it original art.
    old={k:v for k,v in p.items() if k not in ('candidate','source_plate','format')}
    old.update(format=SBA.REVIEW+'-1',source=candidate_ref)
    guide=dict(source=candidate_ref,job=d['target_job'],uses=[d['target_use']],guide=d['target_guide'])
    SBA.packet_shape(old,guide,request_ref)
    return p

def target_evidence(p):
    return [dict(rule=TARGET_REVIEW,verdict='PASS',observed='Independent reviewer submitted target-view source/appearance observation, not renderer or physical depth proof',packet=p)]
def target_owner_evidence(p,ref):
    return [dict(rule=TARGET_OWNER,verdict='PASS',observed='Owner approved exact independently reviewed projected target source only; no render or delivery permission',scope=dict(candidate=ref,packet_sha256=W.sha(W.canon(p))))]

def target_decisions(m,a,d,r):
    wait(m.verdict(a['id'],TARGET_REVIEW,RULES) and m.verdict(a['id'],TARGET_OWNER,RULES),'independent target-view review and exact owner decision required')
    v=signed(m,a,TARGET_REVIEW,RULES,'reviewer');o=signed(m,a,TARGET_OWNER,RULES,'owner')
    e=v['evidence'];need(type(e) is list and len(e)==1 and 'packet' in e[0] and e==target_evidence(e[0]['packet']),'target reviewer actual source observation missing')
    p=target_packet_shape(e[0]['packet'],d,r,PC.pin(a));need(o['evidence']==target_owner_evidence(p,PC.pin(a)) and o['by']==m.d['source']['by'] and o['key_id']==m.d['source']['key_id'] and v['key_id']!=o['key_id'] and SBA.principal(v['by'])!=SBA.principal(o['by']),'target source owner/reviewer identity differs')
    return p,v,o

def verify_producer(m,project,ids,o):
    need(o['kind'] in MODES and o==declaration(o['kind'],o['id'],o.get('job'),o.get('use')),'foreign supplied projection declaration')
    need([m.d['artifacts'][i]['kind'] for i in ids]==ROLES[o['kind']] and len(set(ids))==len(ids),'exact projection selected role order')
    hits=[s for s in project['stages'] if s.get('run')==['{py}',WORKER,o['kind']] and s.get('makes')==[o]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and not hits[0].get('guard_inputs') and hits[0].get('inputs')==list(ids),'exact supplied projection producer')

def observation(m,c,ids,o):
    """Future actual target source observation, not renderer/depth proof."""
    MA.active(OBS);MA.require(m,c.project,OBS,o);verify_producer(m,c.project,ids,o)
    ci,rp,pi,wi=ids;rec=PC.exact(m,c,ci);a=rec[ci][1]
    need(a['kind']==CANDIDATE and PC.noncode(a,rec)==[rp,pi,wi],'wrong projected candidate current source scope')
    PC.approved(c,m,[ci,rp,pi,wi])
    out,proof,d,L=media_source(m,c,[rp,pi,wi],o)
    p,v,owner=target_decisions(m,a,d,PC.pin(rec[rp][1]))
    MA.active(OBS);raw=RPV.stable(rec,ci,P.MAX_PNG);actual=RPV.decode_image(raw,d['target_guide']['canvas'],'plate')[:,:,[2,1,0,3]].copy()
    need(np.array_equal(actual,out),'actual projected target bytes differ from current source replay')
    surfaces=EAR.visual_readback({'guide':d['target_guide']},p,actual,L)
    MA.active(OBS);need(rec==PC.exact(m,c,ci),'target evidence changed')
    return dict(format=OBS+'-1',candidate=PC.pin(a),request=PC.pin(rec[rp][1]),source_plate=d['source_plate'],work=d['work'],target_job=d['target_job'],target_use=d['target_use'],target_uses=d['target_uses'],guide=d['target_guide'],source_mapping=proof,observation=p,surface_ids=surfaces,source_event=m.d['source']['event'],review_event=v['event'],owner_event=owner['event'],actual_target_pixels_verified=True,ordered_renderer_layer_verified=False,production_release=False,authority='INDEPENDENT_PROJECTED_TARGET_SOURCE_OBSERVATION_ONLY')

def stage(m,root,project,selected,guards,output,o,*,approved_media=False):
    """Future stage entry. Metadata request only without signed media scope."""
    mode=o['kind']
    if mode!=REQUEST:
        need(approved_media is True,'signed projection source/media stage required')
        MA.active(mode);MA.require(m,project,mode,o)
    verify_producer(m,project,selected,o)
    need(all(m.d['artifacts'][i]['kind']=='code' for i in guards),'projection code-only guards')
    from finish import production_cel_worker as CW
    from gateset import Ctx
    p=CW.attempt_folder(m,output);c=Ctx(root,project,m.file(selected[0]),m=m,id=selected[0])
    if mode==REQUEST:
        d=request(m,project,*selected,o['job'],o['use']);raw=W.canon(d)+b'\n'
    elif mode==CANDIDATE:
        out,d,_,_=media_source(m,c,selected,o)
        # No actual execution in code-only tests; future lossless PNG exact
        # byte-to-pixel readback, not permission to emit without active scope.
        import cv2
        MA.active(mode);ok,buf=cv2.imencode('.png',out[:,:,[2,1,0,3]].copy(),[cv2.IMWRITE_PNG_COMPRESSION,3]);need(ok,'projection PNG encode refused')
        raw=buf.tobytes();need(len(raw)<=P.MAX_PNG and np.array_equal(RPV.decode_image(raw,[out.shape[1],out.shape[0]],'plate')[:,:,[2,1,0,3]],out),'actual projection encoded readback differs')
    else:d=observation(m,c,selected,o);raw=W.canon(d)+b'\n'
    if mode!=REQUEST:MA.active(mode)
    W.atomic_output(p,{o['path']:raw});f=p/o['path']
    try:
        if mode!=REQUEST:MA.active(mode)
        need(W.sha(f.read_bytes())==W.sha(raw),'staged projection output changed')
        if mode==REQUEST:need(d==request(m,project,*selected,o['job'],o['use']),'projection request changed')
        elif mode==OBS:need(d==observation(m,c,selected,o),'target observation changed')
        else:need(d==media_source(m,c,selected,o)[1],'source mapping changed')
    except Exception:
        if mode==REQUEST and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(o,sha256=W.sha(raw)),selected=[PC.pin(m.d['artifacts'][i]) for i in selected],guards=[PC.pin(m.d['artifacts'][i]) for i in guards],authority=d['authority'],ordered_renderer_layer_verified=False,production_release=False)

def gate(c):
    """Independent current typed replay, no pixel operations without scope."""
    a=c.m.d['artifacts'][c.id];mode=a['kind']
    rule={REQUEST:'SBP-REQUEST-01',CANDIDATE:'SBP-CANDIDATE-01',OBS:'SBP-OBS-01'}.get(mode,'SBP-UNKNOWN')
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg),expected='exact conditional source projection and separate independent target source review; no ordered renderer or final approval',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact current supplied source, native target and independent observation',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        if mode!=REQUEST:MA.active(mode)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);SBA.record(m.d['artifacts'],c.id,mode);SBA.metadata_closure(m.d['artifacts'],c.id)
        ids=[i for i in PC.selected(a) if m.d['artifacts'][i]['kind']!='code'];need(all(m.d['artifacts'][i]['kind']=='code' for i in PC.guarded(a)),'wrong projection guards')
        hits=[s for s in c.project['stages'] if s.get('run')==['{py}',WORKER,mode] and len(s.get('makes',[]))==1 and s['makes'][0]['id']==c.id]
        need(len(hits)==1,'exact projection producer missing');o=hits[0]['makes'][0];verify_producer(m,c.project,ids,o)
        if mode!=REQUEST:MA.require(m,c.project,mode,o)
        need(c.file.resolve()==m.file(c.id).resolve(),'foreign projection result')
        if mode==REQUEST:
            raw=c.file.read_bytes();need(W.sha(raw)==a['sha256'] and PC.same(W.exact_json(raw,'projection request'),request(m,c.project,*ids,o['job'],o['use'])),'current projection request differs')
        elif mode==CANDIDATE:
            out,_,d,_=media_source(m,c,ids,o);rec=PC.exact(m,c,c.id);raw=RPV.stable(rec,c.id,P.MAX_PNG)
            need(np.array_equal(RPV.decode_image(raw,d['target_guide']['canvas'],'plate')[:,:,[2,1,0,3]],out),'actual candidate differs from independent current source mapping')
        else:
            d=observation(m,c,ids,o);need(PC.same(d,W.exact_json(c.file.read_bytes(),'current actual projected observation')),'actual projected target observation differs')
        return row('PASS','exact scoped evidence only; ordered renderer and all-rate projection coverage not approved')
    except (PC.Hold,MA.Refused,SBA.HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)

REGISTRY=[
 dict(id='SBP-REQUEST-01',family='world',department='background',purpose='exact supplied source plate and distinct current background target view request',applies_to=['studio'],checker=WORKER+':gate',inputs=[REQUEST,'plate',J.KIND],unit='artifact',tolerance='exact state/material/geometry and distinct camera, no view-dependent assumption',tolerance_source='registered original source/work guides',severity='blocking',controls=['supplied_background_projection:test_two_registered_metadata_cross_view_requests'],faults=['supplied_background_projection:test_two_registered_metadata_cross_view_requests']),
 dict(id='SBP-CANDIDATE-01',family='world',department='background',purpose='conditionally mapped actual original source candidate with no unknown/disocclusion fill',applies_to=['studio'],checker=WORKER+':gate',inputs=[REQUEST,CANDIDATE,'plate',J.KIND],unit='artifact',tolerance='exact source pixel map and conditional material scope; no missing target pixels',tolerance_source='current independently reviewed original source and native camera/geometry',severity='blocking',controls=[],no_control_reason='no actual authorized cross-view source mapping executed',faults=['supplied_background_projection:test_future_source_and_observation_refuse_before_access']),
 dict(id='SBP-OBS-01',family='world',department='background',purpose='actual independent projected target source appearance observation; no ordered renderer proof',applies_to=['studio'],checker=WORKER+':gate',inputs=[REQUEST,CANDIDATE,OBS,'plate',J.KIND],unit='artifact',tolerance='exact actual independently reviewed target source pixels and finite native ownership',tolerance_source='current original source, deterministic mapping and independently signed target observer',severity='blocking',controls=[],no_control_reason='no actual authorized target observation or signed independent approval',faults=['supplied_background_projection:test_future_source_and_observation_refuse_before_access'])]

PLATE='supplied-background-projected-plate-materialize'
PLATE_OWNER='environment-projected-owner-plate-1'
PLATE_ROLES=[OBS,CANDIDATE,REQUEST,'plate',J.KIND,'background-layout','motion','camera','picture-plan']
def plate_declaration(id,job,use):
    x=EAR.declaration(EAR.PLATE,id,job,use)
    return dict(x,path=RO.scoped(id,'projected-plate-'+job+'-'+W.sha(W.canon(use))+'.png'))
def projected_plate(a,A):
    return a['kind']=='plate' and any(A[p['id']]['kind']==OBS for p in a['parents'])

def plate_inputs(m,c,rec,ids,o):
    MA.require(m,c.project,PLATE,o)
    need(o==plate_declaration(o['id'],o['job'],o['use']) and [rec[i][1]['kind'] for i in ids]==PLATE_ROLES,'exact projected target plate selected roles')
    hits=[s for s in c.project['stages'] if s.get('run')==['{py}',WORKER,PLATE] and s.get('makes')==[o]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and not hits[0].get('guard_inputs') and hits[0]['inputs']==list(ids),'exact projected plate producer')
    ob,ci,rp,pi,wi,*geo=ids;a=rec[ob][1]
    need(PC.noncode(a,rec)==[ci,rp,pi,wi] and PC.noncode(rec[ci][1],rec)==[rp,pi,wi] and PC.noncode(rec[rp][1],rec)==[pi,wi],'foreign target observation/source ancestry')
    PC.approved(c,m,ids)
    from gateset import witness_rows
    v=witness_rows(m,ob,a['version'],a['fp'],'supplied-projection-observation',RULES)
    wait(v and len(v)==1 and v[0]['rule']=='SBP-OBS-01' and v[0]['verdict']=='PASS','actual current independently verified target projection observation absent')
    d=W.exact_json(rec[ob][0].read_bytes(),'actual target projection observation')
    req=W.exact_json(rec[rp][0].read_bytes(),'exact projection request')
    need(req==request(m,c.project,pi,wi,req['target_job'],req['target_use']),'current target request differs')
    signed_pair(m,rec[rp][1],req);p,rv,ov=target_decisions(m,rec[ci][1],req,PC.pin(rec[rp][1]))
    need(d['format']==OBS+'-1' and d['candidate']==PC.pin(rec[ci][1]) and d['request']==PC.pin(rec[rp][1]) and d['source_plate']==PC.pin(rec[pi][1]) and d['work']==PC.pin(rec[wi][1]) and d['observation']==p and d['review_event']==rv['event'] and d['owner_event']==ov['event'] and d['source_event']==m.d['source']['event'] and d['actual_target_pixels_verified'] is True and d['ordered_renderer_layer_verified'] is False and d['production_release'] is False and d['authority']=='INDEPENDENT_PROJECTED_TARGET_SOURCE_OBSERVATION_ONLY','foreign/unverified target source observation')
    need(o['job']==d['target_job']==req['target_job'] and d['target_uses']==req['target_uses'] and o['use'] in d['target_uses'] and d['guide']==req['target_guide'] and all(req['geometry'][k]==PC.pin(rec[i][1]) for k,i in zip(('background-layout','motion','camera','picture-plan'),geo)),'wrong exact projected target use or native geometry')
    return d,dict(event=rv['event'],reviewer_key_id=rv['key_id'],reviewer=rv['by'])

def plate_stage(m,root,project,selected,guards,output,o,*,approved_media=False):
    need(approved_media is True,'signed projected target plate materialization required')
    MA.active(PLATE);MA.require(m,project,PLATE,o)
    from finish import production_cel_worker as CW
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);need(all(rec[i][1]['kind']=='code' for i in guards),'code-only projection guards')
    d,_=plate_inputs(live,c,rec,selected,o)
    raw=RPV.stable(rec,d['candidate']['id'],P.MAX_PNG);need(W.sha(raw)==d['candidate']['sha256'],'target candidate changed')
    MA.active(PLATE);W.atomic_output(p,{o['path']:raw});f=p/o['path']
    MA.active(PLATE);CW.snapshot_same(live,c,rec,selected,guards);need(plate_inputs(live,c,rec,selected,o)[0]==d and W.sha(f.read_bytes())==W.sha(raw),'target source materialization changed')
    return dict(format=RULES,mode=PLATE,output=dict(o,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],authority='EXACT_INDEPENDENT_PROJECTED_TARGET_SOURCE_BYTES_ONLY',ordered_renderer_layer_verified=False,production_release=False)

def plate_unsigned(rec,i,c,m):
    a=rec[i][1];need(projected_plate(a,m.d['artifacts']),'wrong projected target plate')
    o=SBA.HA.require_read_scope(m,c.project,i,WORKER,PLATE);s=PC.noncode(a,rec)
    d,review=plate_inputs(m,c,rec,s,o);u=o['use'];g=d['guide']
    need(a['sha256']==d['candidate']['sha256'] and a.get('shot')==u['shot'] and a.get('frames')==[u['i'],u['i']],'target plate bytes or native scope differ')
    from world import background_gate as BG
    row=dict(id=i,version=a['version'],asset=BG.pin(a),parents={k:BG.pin(rec[j][1]) for k,j in zip(('layout','motion','camera','plan'),s[-4:])},scene=g['scene'],location=g['location'],state=g['state']['id'],guide_shot=u['shot'],guide_i=u['i'],size=g['canvas'],surfaces=d['surface_ids'],role='background-only',actor_placeholders=False)
    D=dict(guide=g,uses=d['target_uses'],work_orders=d['work'],observation=d['observation'],surface_ids=d['surface_ids'],review=review,source_kind=CANDIDATE,source=d['source_plate'],projection_observation=PC.pin(rec[s[0]][1]))
    return row,PC.pin(rec[s[0]][1]),D,u

def plate_row(rec,i,c,m):
    row,op,D,u=plate_unsigned(rec,i,c,m);a=rec[i][1];v=signed(m,a,EAR.OWNER,EAR.OWNER_RULE,'owner')
    need(v['evidence']==EAR.owner_evidence(row,op) and v['by']==m.d['source']['by'] and v['key_id']==m.d['source']['key_id'] and v['key_id']!=D['review']['reviewer_key_id'] and SBA.principal(v['by'])!=SBA.principal(D['review']['reviewer']),'projected source plate owner/reviewer scope differs')
    return dict(row,approval=dict(format=PLATE_OWNER,artifact=PC.pin(a),owner_event=v['event'],reviewer_observation=op,original_source_plate=D['source'],projection_observation=D['projection_observation'],evidence_sha256=W.sha(W.canon(v['evidence']))))

def plate_gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='SBP-PLATE-01',verdict=v,entity=c.id,shot=a.get('shot') or 'all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg),expected='exact independently projected target source bytes at one native view; ordered renderer and all-rate coverage separately required',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='independently observed current target projection and exact materialization',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        MA.active(PLATE);SBA.HA.require_read_scope(c.m,c.project,c.id,WORKER,PLATE)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id)
        base,op,D,u=plate_unsigned(rec,c.id,c,m);s=PC.noncode(a,rec)
        need(rec[c.id][0]==Path(c.file).resolve() and RPV.stable(rec,c.id,P.MAX_PNG)==RPV.stable(rec,s[1],P.MAX_PNG),'actual target plate not exact independently observed projected candidate bytes')
        MA.active(PLATE);need(rec==PC.exact(m,c,c.id),'target materialized source changed')
        return row('PASS','exact target source bytes only; all-rate coverage and ordered layer observation separately required')
    except (PC.Hold,MA.Refused,SBA.HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY.append(dict(id='SBP-PLATE-01',family='world',department='background',purpose='exact current independently reviewed projected target plate bytes, no ordered-renderer credit',applies_to=['studio'],checker=WORKER+':plate_gate',inputs=[OBS,CANDIDATE,REQUEST,'plate'],unit='artifact',tolerance='exact current target observation, source and one native job/use',tolerance_source='independently reviewed deterministic projected target source',severity='blocking',controls=[],no_control_reason='no actual authorized target plate materialization or signed independent observation',faults=['supplied_background_projection:test_future_source_and_observation_refuse_before_access']))
