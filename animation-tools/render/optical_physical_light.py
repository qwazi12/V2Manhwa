"""Independent physical-light sample qualification, not RGB-derived relighting.

Limited to spatially uniform, single hard directional illuminant and opaque
Lambertian source materials. A calibrated physical instrument must supply
actual measured irradiance, material response and receiver shadows, against
current independently calibrated source geometry. No renderer pixels are
accepted as measurements. No enrolled instrument currently exists and no
sample-level qualification licenses a full-frame shadow matte or render.
"""
from pathlib import Path
from types import MappingProxyType
import numpy as np
from finish import production_cels as PC, production_cel_worker as CW
from render import optical_metric_proof as MP, optical_metric_worker as M, optical_calibrated_acquisition as CA, optical_production as OP, optical_qualification as Q, environment_recipe as ER, environment_visual as EV, environment_frame_plan as E, native_occlusion_record as N, raster_provenance as RPV, proof_on_record as P, native_raster_worker as W
from world import background_plan as B, background_gate as G
from motion import worker as MW
from studio import media_authority as MA, signer as SG
KIND='optical-physical-light-proof';INTENT='optical-physical-light-intent';RULES='optical-physical-light-2';WORKER='render/optical_physical_light.py'
# Real independently validated instrument adapter only; unavailable today.
CAPABILITIES=MappingProxyType({})
REQUEST='optical-physical-light-request'
BASE=['renderrequest',ER.KIND,EV.KIND,N.KIND,'camera',E.LIGHT]
need=PC.need
EPS=1e-8

def vector(x):
    a=np.asarray(x,float);need(a.shape==(3,) and np.isfinite(a).all(),'finite three-vector required');return a

def unit(x):
    a=vector(x);need(abs(np.linalg.norm(a)-1)<EPS,'unit world direction required');return a

def scalar(x,lo,hi):
    need(type(x) in (float,int) and np.isfinite(x) and lo<=x<=hi,'measurement outside calibrated bounds');return float(x)

def interval(mid,error,lo=0.,hi=1e7):
    a=scalar(mid,lo,hi);e=scalar(error,0.,hi-lo);need(a-e>=lo and a+e<=hi,'measurement interval outside calibrated bounds');return a-e,a+e

def overlaps(a,b):
    return max(a[0],b[0])<=min(a[1],b[1])+EPS

def illumination(d,toward):
    """Independent radiometric probes facing opposite world axes. Opposed
    axes make the ambient/directional separation identifiable, unlike
    fitting a direction to shaded RGB. Direction error is an explicit
    upper bound in Euclidean chord length, not a fitted confidence score."""
    PC.keys(d,'basis model irradiance_unit direction direction_error ambient ambient_error direct direct_error probes','calibrated incident light')
    need(d['basis']=='rh-yup-m' and d['model']=='uniform-single-directional-hard-lambertian' and d['irradiance_unit']=='W/m2','unsupported physical illumination model or units')
    u=unit(d['direction']);du=scalar(d['direction_error'],0.,.02)
    need(np.linalg.norm(u-unit(toward))<=du+EPS,'physical direction contradicts authored light state')
    ambient=interval(d['ambient'],d['ambient_error']);direct=interval(d['direct'],d['direct_error'])
    PC.wait(direct[0]>0 and direct[1]-direct[0]<=.1*direct[0] and ambient[1]-ambient[0]<=.1*direct[0],'unbounded physical irradiance uncertainty')
    rows=d['probes'];need(isinstance(rows,list) and len(rows)==6,'six independent opposed orientation probes required')
    axes={tuple(np.eye(3)[i]*s) for i in range(3) for s in (-1,1)}
    seen=set()
    for r in rows:
        PC.keys(r,'normal irradiance error','calibrated incident probe');n=unit(r['normal']);k=tuple(n);need(k in axes and k not in seen,'missing/duplicate opposed physical orientation');seen.add(k)
        measured=interval(r['irradiance'],r['error'])
        c=float(n@u);lo=max(0.,c-du);hi=min(1.,max(0.,c+du))
        expected=(ambient[0]+direct[0]*lo,ambient[1]+direct[1]*hi)
        need(overlaps(measured,expected),'independent incident probe contradicts light')
        PC.wait(measured[1]-measured[0]<=.1*direct[0],'incident probe too uncertain')
    return u,du,ambient,direct

def material(row,source):
    PC.keys(row,'material source reflectance reflectance_error transmission transmission_error model','calibrated source material')
    need(row['source']==source and row['material']==source['material'] and row['model']=='opaque-lambertian','foreign source material or unsupported BRDF')
    rho=interval(row['reflectance'],row['reflectance_error'],0.,1.)
    tr=interval(row['transmission'],row['transmission_error'],0.,1.)
    PC.wait(tr[1]<=.001 and rho[1]-rho[0]<=.04,'material opacity/reflectance not calibrated')
    need(rho[1]+tr[1]<=1.+EPS,'material energy conservation violated')
    return rho,tr

def ray_face(origin,u,du,vertices):
    """Conservative cone-plane intersection. A central hit only qualifies
    when all directions within the measured chord bound hit the strict
    polygon interior. A central miss cannot qualify near a boundary.
    Geometry on the receiver plane, near-parallel rays and tangent edges
    remain unknown unless the entire forward cone misses a bounding sphere."""
    p=np.asarray(vertices,float);n=np.cross(p[1]-p[0],p[2]-p[0]);norm=np.linalg.norm(n);need(norm>EPS,'degenerate finite caster face');n/=norm
    centre=p.mean(axis=0);rad=np.max(np.linalg.norm(p-centre,axis=1));v=centre-origin;along=float(v@u)
    # All points lie in sphere; the cone cannot reach it if perpendicular
    # separation exceeds its radius plus a conservative angular margin.
    if along+rad+(np.linalg.norm(v)+rad)*du<0 or np.linalg.norm(v-along*u)>rad+(np.linalg.norm(v)+rad)*du+EPS:return 'CLEAR'
    den=float(n@u);num=float(n@(p[0]-origin))
    if abs(den)<=du+EPS:return 'UNKNOWN'
    t=num/den
    if t<-EPS:return 'CLEAR'
    if t<=EPS:return 'UNKNOWN'
    dt=abs(num)*du/(abs(den)*(abs(den)-du))
    radius=dt+(t+dt)*du+EPS;hit=origin+t*u
    signed=[]
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        edge=b-a;need(np.linalg.norm(edge)>EPS,'degenerate caster edge')
        signed.append(float(np.cross(edge,hit-a)@n/np.linalg.norm(edge)))
    if min(signed)>radius:return 'BLOCKED'
    if min(signed)<-radius:return 'CLEAR'
    return 'UNKNOWN'

def shadow(origin,u,du,faces):
    out=[ray_face(origin,u,du,p) for p in faces]
    # A fully blocking opaque face wins even if another face is uncertain.
    if 'BLOCKED' in out:return 'BLOCKED'
    return 'UNKNOWN' if 'UNKNOWN' in out else 'CLEAR'

def receiver_samples(geometry,actors,receivers):
    """Exactly one interior area-centroid witness per known finite planar
    receiver; these are expressly NOT a complete pixel/light observation."""
    need(len(geometry)<=10000 and len(actors)<=10000 and len(receivers)==len(set(receivers)) and set(receivers)<=set(geometry),'invalid finite receiver/caster roster')
    from finish import planar_shadow as S
    for k,g in geometry.items():
        p,n=B.polygon(np.asarray(g['world']).tolist(),k)
        need(np.allclose(n,g['normal'],atol=EPS,rtol=0),'finite receiver/source normal differs from actual polygon')
    casters={k:[np.asarray(g['world'],float)] for k,g in geometry.items()}
    for k,ref in actors.items():
        need(k not in casters,'actor/world caster identity collision')
        v,t=MP.mesh(ref);casters[k]=[v[f] for f in t]
    need(sum(len(v) for v in casters.values())*len(receivers)<=4_000_000,'physical sample ray resource cap')
    out={}
    for k in receivers:
        g=geometry[k];p=np.asarray(g['world'],float);origin=p.mean(axis=0);n=unit(g['normal']);out[k]=(origin,n,[f for j,fs in casters.items() if j!=k for f in fs])
    return out

def assess(light,materials,measurements,geometry,actors,receivers,source_materials,toward):
    u,du,a,d=illumination(light,toward)
    need(set(materials)==set(source_materials)==set(geometry)|set(actors),'missing/foreign physical caster material')
    mat={k:material(r,source_materials[k]) for k,r in materials.items()}
    need(set(measurements)==set(receivers) and bool(receivers),'incomplete physical receiver sampling')
    result={}
    for k,(p,n,faces) in receiver_samples(geometry,actors,receivers).items():
        row=measurements[k];PC.keys(row,'world_m irradiance irradiance_error radiance radiance_error shadow','independent receiver measurement')
        need(np.linalg.norm(vector(row['world_m'])-p)<=1e-5,'foreign receiver probe position')
        c=float(n@u);PC.wait(c>du+EPS,'grazing/unlit receiver unsupported')
        state=shadow(p,u,du,faces);PC.wait(state!='UNKNOWN','finite physical shadow uncertain at receiver')
        need(row['shadow']==state,'independent receiver shadow contradicts finite source geometry')
        lo=max(0.,c-du);hi=min(1.,c+du)
        if state=='BLOCKED':
            # Any opaque blocking material has at most 0.1% direct transmission.
            exp=(a[0],a[1]+d[1]*hi*.001)
        else:exp=(a[0]+d[0]*lo,a[1]+d[1]*hi)
        m=interval(row['irradiance'],row['irradiance_error']);need(overlaps(m,exp),'receiver irradiance contradicts geometry/light')
        rho,_=mat[k];rad=(exp[0]*rho[0]/np.pi,exp[1]*rho[1]/np.pi)
        rr=interval(row['radiance'],row['radiance_error']);need(overlaps(rr,rad),'receiver radiance contradicts measured material/light')
        PC.wait(m[1]-m[0]<=.1*d[0] and rr[1]-rr[0]<=.1*d[0]/np.pi,'receiver measurement uncertainty too broad')
        result[k]=dict(world_m=p.tolist(),shadow=state,irradiance_interval=list(exp),radiance_interval=list(rad))
    return result

def declaration(o):
    PC.keys(o,'id kind path fps shot frames logical','physical light output')
    f=o['frames'];need(o['kind']==KIND and PC.AD.ident(o['id']) and o['path']==f'optical-light/{o["id"]}.json' and o['logical']=='all' and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(f,list) and len(f)==2 and type(f[0]) is int and f[0]>=0 and f[0]==f[1] and isinstance(o['shot'],str) and o['shot'],'exact physical-light frame output')
    return o

def roles(kinds):
    need(kinds[:6]==BASE and kinds[-1:] in ([INTENT],[REQUEST]) and all(k==CA.REF for k in kinds[6:-1]),'exact independent receiver, depth, camera, light and calibrated posed surfaces')

def facts(m,d,role):
    p=d['inputs'][0]
    return SG.facts(action='review-calibrated-physical-light',project=m.project,artifact=p['id'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'],gate='physical-light-'+role,rule='OPL-INTENT',rule_version=RULES,entity=d['output']['id'],unit='physical-light-sample',units=[d['output']['id']],decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def intent_shape(d,o,pins):
    PC.keys(d,'format output inputs capability measurement owner reviewer','independent physical light input')
    need(d['format']==INTENT+'-1' and d['output']==o and d['inputs']==pins and isinstance(d['capability'],str) and isinstance(d['measurement'],dict),'foreign physical light measurement scope')
    for p in pins:MP.exact_pin(p)

def exact_frame_sources(m,c,rec,ids,o):
    """No renderer pixel source is eligible as a light measurement. Native
    actor roster includes off-camera present parts: missing physical
    geometry is a real blocker even if the NOC visible image is complete."""
    qi,pi,ei,ni,ci,li=ids[:6];pin=lambda x:PC.pin(rec[x][1]);read=lambda x:RPV.jd(rec,x)
    q,F=Q.D.verified_request(m,c,rec,qi)
    need(q['inputs']['camera']['id']==ci,'physical light camera differs from native request')
    e,n=read(ei),read(ni)
    for z in (e,n):
        M.check_scope(z,o);need(z['request']==pin(qi) and z['package']==pin(pi),'foreign physical light receiver/depth')
    need(n['environment_observation']==pin(ei),'native depth receiver observation differs')
    entries=M.frame_entries(q,F,o);parts={k:r for k,r in entries.items() if r['layer']['kind']=='part' and r['part'] is not None and r['part'].get('state')!='absent'}
    refs={};actor_material={}
    for i in ids[6:-1]:
        a=read(i);MP.actor_reference_shape(a);k=a['layer']
        need(k in parts and k not in refs and a['clock']==CA.clock(o,parts[k]['entry']['n']) and a['request']==pin(qi) and a['package']==pin(pi) and a['camera']==pin(ci),'foreign/duplicate calibrated caster pose')
        need(a['capability']==CA.RULES,'unsupported actor physical surface authority')
        vo=[v['source']['id'] for v in a['views']]
        need(vo and all(v in PC.selected(rec[i][1]) for v in vo),'unbound calibrated caster views')
        jobids=[M.one(rec,PC.selected(rec[v][1]),CA.JOB) for v in vo];jobs=[read(j) for j in jobids]
        need(all(j['layer']==k and j['clock']==a['clock'] and j['base']['cel']==a['cel'] and j['material']==jobs[0]['material'] and j['part_art']==jobs[0]['part_art'] and j['design']==jobs[0]['design'] for j in jobs),'foreign calibrated caster material/source')
        refs[k]=a;actor_material[k]=dict(material=jobs[0]['material'],art=jobs[0]['part_art'],design=jobs[0]['design'],reference=pin(i))
    PC.wait(set(refs)==set(parts),'unmeasured present/off-camera actor caster geometry')
    # Exact independently approved environment package/layout and EV source
    # are required before reading finite world surfaces.
    from gateset import Ctx
    ctx=Ctx(c.root,c.project,rec[pi][0],m=m,id=pi);loaded=ER.load(ctx);L=loaded[4](str(o['fps']))
    loc=L.shotloc[o['shot']]['location'];i=o['frames'][0];g=L.geometry(loc,i)
    lid=read(pi)['inputs']['background-layout']['id']
    light=E.checked_light(c,m,rec,lid,li,L)
    state=light.get((loc,L.state(loc,i)['id']));PC.wait(state is not None,'current measured light role has no authored state')
    need(set(state['casters'])==set(g),'incomplete finite light caster layout')
    PC.wait(not any(r['location']==loc and not any(a['object']==k for a in g.values()) for k,r in L.roles.items()),'world objects lack independently measured finite caster surfaces')
    PC.wait(all(x['opacity']=='opaque' for x in state['casters'].values()),'nonopaque/unknown caster unsupported')
    env_material={k:dict(material=L.mat[k],package=pin(pi),layout=pin(lid)) for k in g}
    return g,refs,state,{**env_material,**actor_material}

def assess_shared_field(p,g,actors,state,src):
    """Independent per-frame physical field feasibility, not approval."""
    samples=assess(p['light'],p['materials'],p['receivers'],g,actors,state['receivers'],src,state['toward_world'])
    # Same source-stage shared ambient/direct field, imported late because
    # calibration imports this module. Never grants actual instrument proof.
    from render import environment_light_calibration as ELC
    joint=ELC.joint_irradiance(dict(light=p['light'],materials=p['materials'],receivers=p['receivers']),state,g,samples)
    return samples,joint

def response_for(m,c,rec,ids,o):
    """Replay the selected response for both light and shadow consumers.

    A native request stores the frame scope only. Its response is bound by
    current signatures on that request. Neither route certifies the instrument.
    """
    roles([rec[i][1]['kind'] for i in ids])
    j=ids[-1];pin=lambda x:PC.pin(rec[x][1]);read=lambda x:RPV.jd(rec,x)
    if rec[j][1]['kind']==REQUEST:
        from render import optical_light_request as R
        d=R.response(m,c,rec,ids,o)
    else:
        # Legacy detached inputs cannot be used after native layout adoption.
        from render import native_light_authoring as NL
        light=read(ids[5]);need(light.get('format') not in (NL.FORMAT,NL.LOCAL_FORMAT),'late native physical-light request required')
        d=read(j);intent_shape(d,o,[pin(x) for x in ids[:-1]]);OP.signatures(m,d,facts)
    # Enrollment is intentionally empty: no provided numbers, signed prose,
    # image observer or renderer may masquerade as radiometric instrument.
    cap=CAPABILITIES.get(d['capability']);PC.wait(cap is not None,'actual independent calibrated radiometric/material instrument not enrolled')
    PC.keys(d['measurement'],'light materials receivers instrument_receipt','calibrated independent physical sample measurement')
    return d

def qualify(m,c,rec,ids,o):
    p=response_for(m,c,rec,ids,o)['measurement']
    g,actors,state,src=exact_frame_sources(m,c,rec,ids,o)
    assess_shared_field(p,g,actors,state,src)
    # Independent instrument readback/enrollment is a separate unavailable
    # real capability. A numerical match never confers physical approval.
    raise PC.Hold('actual independently verified calibrated instrument readback not implemented')

def frame_scope(m,c,rec,aid,qpin,npin,clock):
    """Metadata-only exact current physical-light producer and source scope."""
    a=rec[aid][1];need(a['kind']==KIND and not a['draft'] and a.get('shot')==clock['shot'] and a.get('frames')==[clock['i'],clock['i']],'foreign physical-light proof frame')
    rows=[(s,o) for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==aid]
    need(len(rows)==1 and rows[0][0].get('run')==['{py}',WORKER,KIND] and not rows[0][0].get('diagnostic'),'foreign physical-light proof producer')
    o=declaration(rows[0][1]);need(o['fps']==int(clock['rate']) and o['shot']==clock['shot'] and o['frames']==[clock['i'],clock['i']],'physical-light rate/tick mismatch')
    ids=PC.selected(a);roles([rec[i][1]['kind'] for i in ids]);need(PC.pin(rec[ids[0]][1])==qpin and PC.pin(rec[ids[3]][1])==npin,'physical-light request/independent depth lineage differs')
    PC.approved(c,m,[aid])

    return PC.pin(a)

def require_frame(m,c,rec,aid,qpin,npin,clock):
    frame_scope(m,c,rec,aid,qpin,npin,clock)
    PC.wait(bool(CAPABILITIES),'calibrated physical light instrument unavailable')
    raise PC.Hold('actual independent radiometric proof unavailable')

def prepare(m,root,project,ids,guards,o):
    MA.active(KIND);MA.require(m,project,KIND,o);declaration(o)
    st=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}',WORKER,KIND] and not s.get('diagnostic')]
    need(len(st)==1 and st[0]['inputs']==list(ids),'foreign exact physical-light stage')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec);roles([rec[x][1]['kind'] for x in ids]);need(all(rec[x][1]['kind']=='code' for x in guards),'physical-light code guards only')
    PC.approved(c,live,[*ids,*guards]);return qualify(live,c,rec,ids,o)

def stage(m,root,project,ids,guards,output,o,*,mode,approved_media=False):
    need(approved_media is True and mode==KIND,'explicit future physical-light source authorization required');MA.active(KIND)
    # No real proof writer until calibrated independent instrument is enrolled.
    return prepare(m,root,project,ids,guards,o)

def finding(c,r,v,msg):
    a=c.m.d['artifacts'][c.id]
    return [dict(rule=r,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact current independent physical light and material sample evidence; no full-frame shadow/visual approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]

def gate(c):
    try:
        MA.active(KIND);a=c.m.d['artifacts'][c.id]
        rows=[(s,o) for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id]
        need(len(rows)==1 and not a['draft'] and rows[0][0].get('run')==['{py}',WORKER,KIND],'foreign physical-light producer')
        prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),rows[0][1])
        raise PC.Hold('physical light qualification not built')
    except (PC.Hold,MA.Refused,RPV.Hold) as e:return finding(c,'OPL-PROOF','NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return finding(c,'OPL-PROOF','FAIL',str(e)[:250])

def input_gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));a=rec[c.id][1]
        need(a['kind']==INTENT and not a['draft'] and rec[c.id][0]==Path(c.file).resolve() and not PC.selected(a) and not PC.guarded(a),'foreign supplied independent physical measurement')
        d=RPV.jd(rec,c.id);o=declaration(d['output']);intent_shape(d,o,d['inputs']);roles([p['kind'] for p in d['inputs']]+[INTENT])
        return finding(c,'OPL-INTENT','PASS','exact supplied measurement metadata only; independent instrument and current source proof separate')
    except (Exception,SystemExit) as e:return finding(c,'OPL-INTENT','FAIL',str(e)[:250])

REGISTRY=[dict(id=r,family='render',department='lighting',purpose='independent physical light/material sample proof',applies_to=['studio'],checker=WORKER+':'+fn,inputs=[*BASE,CA.REF,INTENT],unit='item',tolerance='finite directional incident light, measured opaque material and receiver shadow source scope',tolerance_source='independent calibrated irradiance and material instruments, exact source geometry',severity='blocking',controls=[],note='No actual independent radiometric instrument enrolled, no live proof or sample approval',faults=['optical_physical_light:test_missing_scope','optical_physical_light:test_wrong_measurements','optical_review_identity:test_optical_physical_and_pose_roles']) for r,fn in [('OPL-PROOF','gate'),('OPL-INTENT','input_gate')]]
