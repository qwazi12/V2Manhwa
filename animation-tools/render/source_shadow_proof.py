"""Full finite source-shadow geometry and independent visibility obligation.

Unlike actor-shadow-geometry (capsules) and optical physical-light samples,
this contract requires all independently calibrated actual posed surfaces,
all finite receiver ownership/depth, independent per-pixel visible shadow
measurements, and real calibrated incident/material light. No painting,
pixel synthesis, renderer, or fixture enrollment. Unknown support, seams,
intersections, overlapping casters, and material/light uncertainty HOLD.
"""
from pathlib import Path
from types import MappingProxyType
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,planar_shadow as PS
from render import optical_physical_light as L,optical_metric_proof as MP,optical_metric_worker as M,optical_production as OP,optical_qualification as Q,environment_visual as EV,native_occlusion_record as N,raster_provenance as RPV
from world import background_plan as B,background_gate as G
from studio import media_authority as MA, signer as SG
KIND='source-shadow-visibility-proof';INTENT='source-shadow-visibility-intent';RULES='source-shadow-visibility-1';WORKER='render/source_shadow_proof.py'
REQUEST='source-shadow-visibility-request'
ROLES=['renderrequest',N.KIND,L.KIND,INTENT]
NATIVE_ROLES=[*ROLES[:-1],REQUEST]
# A real independent calibrated full-shadow instrument/visibility observer
# must be verified and enrolled by implementation, never by a supplied packet.
CAPABILITIES=MappingProxyType({})
EPS=L.EPS;MAX_PIXELS=MP.MAX_PIXELS;MAX_TESTS=250_000_000;CHUNK=65536
need=PC.need
CLEAR,BLOCKED,UNKNOWN=0,1,2

def face_hits(points,u,du,vertices):
    """Vectorized conservative OPL cone-face test. Each point is an exact
    metric receiver intersection, not a painted proxy. Boundary,
    near-parallel, or contact ambiguity is UNKNOWN, never silently lit."""
    p=np.asarray(vertices,float);points=np.asarray(points,float)
    need(points.ndim==2 and points.shape[1]==3 and np.isfinite(points).all(),'invalid finite shadow points')
    poly,n=B.polygon(p.tolist(),'caster');u=L.unit(u);du=L.scalar(du,0.,.02)
    centre=poly.mean(axis=0);rad=np.max(np.linalg.norm(poly-centre,axis=1));v=centre-points;vl=np.linalg.norm(v,axis=1);along=v@u
    miss=(along+rad+(vl+rad)*du<0)|(np.linalg.norm(v-along[:,None]*u,axis=1)>rad+(vl+rad)*du+EPS)
    out=np.full(len(points),UNKNOWN,np.uint8);out[miss]=CLEAR
    den=float(n@u);num=(poly[0]-points)@n
    if abs(den)<=du+EPS:return out
    t=num/den;out[(t<-EPS)&~miss]=CLEAR
    dt=abs(num)*du/(abs(den)*(abs(den)-du));radius=dt+(t+dt)*du+EPS;hit=points+t[:,None]*u
    signed=np.full(len(points),np.inf)
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        edge=b-a;signed=np.minimum(signed,np.cross(edge,hit-a)@n/np.linalg.norm(edge))
    ok=(t>EPS)&~miss
    out[ok&(signed>radius)]=BLOCKED;out[ok&(signed<-radius)]=CLEAR
    return out

def union_hits(points,u,du,faces):
    out=np.zeros(len(points),np.uint8)
    for f in faces:
        t=face_hits(points,u,du,f);out=np.where((out==BLOCKED)|(t==BLOCKED),BLOCKED,np.where((out==UNKNOWN)|(t==UNKNOWN),UNKNOWN,CLEAR)).astype(np.uint8)
    return out

def strict_mask(x,n):
    need(isinstance(x,np.ndarray) and x.shape==(n,) and x.dtype==bool,'invalid exact source mask shape');return x

def visibility(receiver,depth,occluders):
    """Visibility only from independent opaque support and ordered metric
    depth intervals; interval overlap/contact and unknown coverage HOLD."""
    n=len(receiver);strict_mask(receiver,n);need(depth.shape==(n,),'invalid receiver depth')
    hidden=np.zeros(n,bool);unknown=np.zeros(n,bool)
    need(np.all(np.isfinite(depth[receiver])) and np.all(depth[receiver]>EPS),'unknown receiver finite depth')
    for support,near,far in occluders:
        strict_mask(support,n);need(near.shape==far.shape==(n,),'foreign occluder depth scope')
        overlap=receiver&support;valid=np.isfinite(near)&np.isfinite(far)&(near>EPS)&(near<=far)
        unknown|=overlap&~valid
        hidden|=overlap&valid&(far<depth-EPS)
        unknown|=overlap&valid&~((far<depth-EPS)|(near>depth+EPS))
    return hidden,unknown

def geometry(g,actors,receivers,owner,depth,camera,size,toward,direction_error,occluders,*,sky=None):
    """Pure numeric complete frame source-ray obligations. Owner labels are
    independent source measurement (not candidate RGBA). Each actual actor
    is an explicit union of independently calibrated closed material parts.
    Returns disjoint per-actor cast/visible/hidden masks; overlapping actor
    shadows are unassigned, rather than painted twice or arbitrarily split."""
    w,h=size;n=w*h;need(type(w) is int and type(h) is int and 0<n<=MAX_PIXELS,'bounded exact native camera canvas')
    need(isinstance(owner,list) and len(owner)==n and all(isinstance(k,str) and k for k in owner),'incomplete receiver ownership')
    depth=np.asarray(depth,float);need(depth.shape==(n,),'wrong metric receiver depth canvas')
    need(set(owner)<=set(g)|({sky} if sky else set()),'foreign source receiver/sky label')
    finite=np.isin(np.asarray(owner,dtype=object),list(g));need(np.all(np.isfinite(depth[finite])) and np.all(depth[finite]>EPS) and not np.any(np.isfinite(depth[~finite])),'source finite surface/sky depth differs')
    geo={};cas={};receivers=list(receivers)
    need(len(receivers)==len(set(receivers)) and receivers and set(receivers)<=set(g),'foreign/duplicate receiver set')
    for k,row in g.items():
        p,norm=B.polygon(np.asarray(row['world']).tolist(),k);need(np.allclose(norm,row['normal'],atol=EPS,rtol=0),'source surface normal differs')
        geo[k]=(p,norm)
    for k,refs in actors.items():
        need(isinstance(k,str) and k and isinstance(refs,list) and refs,'missing actual calibrated actor part')
        cas[k]=[]
        for ref in refs:
            v,t=MP.mesh(ref);cas[k].extend(v[f] for f in t)
    need(sum(len(v) for v in cas.values())+len(g)<=10000,'finite caster face cap')
    receiver=np.isin(np.asarray(owner,dtype=object),receivers);need(np.count_nonzero(receiver)*(sum(len(v) for v in cas.values())+len(g))<=MAX_TESTS,'full source-shadow geometry workload requires scoped tiling')
    mx=MP.metric_camera(camera);eye=np.linalg.solve(mx[:,:3],-mx[:,3]);indices=np.flatnonzero(receiver)
    rays=np.linalg.solve(mx[:,:3],np.stack((indices%w+.5,indices//w+.5,np.ones(len(indices))),axis=0)).T
    hidden,unknown_vis=visibility(receiver,depth,occluders);unknown=np.zeros(n,bool)
    cast={k:np.zeros(n,bool) for k in cas};static=np.zeros(n,bool);overlap=np.zeros(n,bool)
    u=L.unit(toward);du=L.scalar(direction_error,0.,.02)
    for sid in receivers:
        surface_idx=indices[np.asarray(owner,dtype=object)[indices]==sid]
        for start in range(0,len(surface_idx),CHUNK):
            idx=surface_idx[start:start+CHUNK]
            # Exact z parameter from calibrated pinhole rows (not ray length).
            xy=np.searchsorted(indices,idx);points=eye+rays[xy]*depth[idx,None];p,norm=geo[sid]
            need(np.all(abs((points-p[0])@norm)<1e-5),'receiver depth disagrees with finite source plane')
            for a,b in zip(p,np.roll(p,-1,axis=0)):need(np.all(np.cross(b-a,points-a)@norm>=-EPS),'source receiver ownership outside finite plane')
            if norm@u<=du+EPS:unknown[idx]=True;continue
            st=union_hits(points,u,du,[v[0] for k,v in geo.items() if k!=sid]);static[idx]=st==BLOCKED
            states=np.stack([union_hits(points,u,du,faces) for faces in cas.values()]) if cas else np.empty((0,len(idx)),np.uint8)
            h=(states==BLOCKED).sum(axis=0);maybe=(states==UNKNOWN).any(axis=0)
            # Static blocked means no incremental actor shadow. For any other
            # receiver, edge uncertainty or multiple distinct casters remains
            # held; no fixed painter-order double attenuation.
            unresolved=(st==UNKNOWN)|((st!=BLOCKED)&(maybe|(h>1)))
            unknown[idx]|=unresolved;overlap[idx]=(st!=BLOCKED)&(h>1)
            for a,row in zip(cas,states):cast[a][idx]=(st==CLEAR)&(h==1)&~maybe&(row==BLOCKED)
    # Full cast geometry and camera visibility are distinct, with unknowns
    # never treated as empty or assigned to a source actor.
    for a in cast:cast[a]&=~unknown
    geom_unknown=unknown.copy();unknown|=unknown_vis
    return dict(receiver=receiver,static_blocked=static,overlap=overlap,unknown=unknown,geometry_unknown=geom_unknown,visibility_unknown=unknown_vis,cast=cast,
        visible={a:x&~hidden&~unknown for a,x in cast.items()},hidden={a:x&hidden&~unknown for a,x in cast.items()})

def runs(x):
    if len(x)==0:return []
    out=[];v=bool(x[0]);n=1
    for q in x[1:]:
        if bool(q)==v:n+=1
        else:out.append([n,v]);v=bool(q);n=1
    out.append([n,v]);return out

def compare(geom,observation):
    """Anonymous measured visible masks only; hidden cast geometry is not
    credited as an observed image. Exact actor association is independent
    current review metadata supplied outside renderer."""
    PC.keys(observation,'receiver_runs visible unknown_runs','independently measured source visibility')
    n=len(geom['receiver']);need(np.array_equal(N.binary(observation['receiver_runs'],(n,)),geom['receiver']),'independent receiver scope differs')
    unresolved=N.binary(observation['unknown_runs'],(n,))
    PC.wait(not unresolved.any() and not geom['unknown'].any(),'unresolved full source shadow or camera visibility')
    need(isinstance(observation['visible'],dict) and set(observation['visible'])==set(geom['visible']),'missing/foreign independently measured caster identity')
    for k,x in geom['visible'].items():need(np.array_equal(N.binary(observation['visible'][k],(n,)),x),'independently measured visible actor shadow differs')
    return dict(receiver_runs=runs(geom['receiver']),unknown_runs=runs(geom['unknown']),static_blocked_runs=runs(geom['static_blocked']),geometry_unknown_runs=runs(geom['geometry_unknown']),visibility_unknown_runs=runs(geom['visibility_unknown']),overlap_runs=runs(geom['overlap']),cast={k:runs(v) for k,v in geom['cast'].items()},visible={k:runs(v) for k,v in geom['visible'].items()},hidden={k:runs(v) for k,v in geom['hidden'].items()})

def declaration(o):
    PC.keys(o,'id kind path fps shot frames logical','source shadow scope')
    f=o['frames'];need(o['kind']==KIND and PC.AD.ident(o['id']) and o['path']==f'source-shadow/{o["id"]}.json' and o['logical']=='all' and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(f,list) and len(f)==2 and type(f[0]) is int and f[0]>=0 and f[0]==f[1] and isinstance(o['shot'],str) and o['shot'],'exact per-rate native source shadow scope')
    return o

def roles(kinds):
    need(kinds in (ROLES,NATIVE_ROLES),'exact request, independent depth, calibrated light and full visibility intent or scoped response request')


def response_for(m,c,rec,ids,o):
    kinds=[rec[i][1]['kind'] for i in ids]
    roles(kinds)
    if kinds==NATIVE_ROLES:
        from render import source_shadow_request as SSR
        return SSR.response(m,c,rec,ids,o)
    d=RPV.jd(rec,ids[-1])
    intent_shape(d,o,[PC.pin(rec[i][1]) for i in ids[:-1]])
    OP.signatures(m,d,facts)
    return d

def facts(m,d,role):
    a=d['inputs'][0];return SG.facts(action='review-full-source-shadow-visibility',project=m.project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='source-shadow-'+role,rule='SSV-INTENT',rule_version=RULES,entity=d['output']['id'],unit='native-shadow-frame',units=[d['output']['id']],decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def intent_shape(d,o,pins):
    PC.keys(d,'format output inputs capability observation observer owner reviewer','independent full-shadow visibility input')
    need(d['format']==INTENT+'-1' and d['output']==o and d['inputs']==pins and isinstance(d['capability'],str) and isinstance(d['observation'],dict) and isinstance(d['observer'],dict),'foreign exact independent shadow intent')
    for p in pins:MP.exact_pin(p)

def declared(c,aid):
    rows=[(s,o) for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==aid];need(len(rows)==1 and rows[0][0].get('run')==['{py}',WORKER,KIND] and not rows[0][0].get('diagnostic'),'foreign exact shadow proof producer')
    return declaration(rows[0][1])

def ownership_labels(rows,n,*,complete=True):
    out=[]
    for row in rows:
        need(isinstance(row,list) and len(row)==2 and type(row[0]) is int and row[0]>0 and len(out)+row[0]<=n and (isinstance(row[1],str) and row[1] or row[1] is None and not complete),'invalid/unknown source receiver ownership')
        out.extend([row[1]]*row[0])
    need(len(out)==n,'incomplete source receiver observation');return out

def registered_geometry(m,c,rec,ids,o):
    """Actual source metadata bridge, reachable only after independently
    qualified light/actor/source proof and signed current scope. All caster
    refs, source receiver and actual actor observation are from current
    OPL/NOC ancestry, not caller-submitted geometry."""
    from render import ordinary_auxiliary as OA
    qi,ni,li,ii=ids;pa=rec[li][1];pids=PC.selected(pa);L.roles([rec[x][1]['kind'] for x in pids])
    need(pids[0]==qi and pids[3]==ni,'physical light uses another native receiver/actor source')
    light_o=L.declaration(next(x for s in c.project['stages'] for x in s.get('makes',[]) if x['id']==li))
    need((light_o['fps'],light_o['shot'],light_o['frames'])==(o['fps'],o['shot'],o['frames']),'physical light proof not same native rate/tick')
    payload=L.response_for(m,c,rec,pids,light_o)['measurement']
    g,refs,state,sources=L.exact_frame_sources(m,c,rec,pids,light_o)
    u,du,_,_=L.illumination(payload['light'],state['toward_world'])
    need(set(payload['materials'])==set(sources),'unmeasured source actor costume/world material')
    for k,src in sources.items():L.material(payload['materials'][k],src)
    q,F=Q.D.verified_request(m,c,rec,qi);rate=str(o['fps']);i=o['frames'][0];shot=o['shot'];entries=M.frame_entries(q,F,o)
    actors={}
    for k,ref in refs.items():actors.setdefault(entries[k]['layer']['actor'],[]).append(ref)
    # Reuse the exact default ordinary actor/receiver metadata join. All
    # present actors must have independent calibrated opaque source support.
    frames={x['entry']['n'] for x in entries.values()};need(len(frames)==1,'missing exact native frame')
    use=dict(rate=rate,shot=shot,i=i,n=next(iter(frames)))
    proof=OA.source_measurements(c,m,rec,{'renderrequest':qi,N.KIND:[ni]},q,F,[use],'shadow')
    need(len(proof)==1,'missing independent actor visibility roster')
    d=RPV.jd(rec,ni);eid=d['environment_observation']['id'];ed=RPV.jd(rec,eid);ep=PC.selected(rec[eid][1])
    n=q['size'][0]*q['size'][1];need(0<n<=MAX_PIXELS,'shadow native frame resource cap')
    owner=None;depth=None;occluders=list(proof[0]['actors'])
    for row in ed['layers']:
        mid=OA.exact_ref(rec,row['measurement'],EV.OBS_KIND,ep);v=RPV.jd(rec,mid)
        need(v['request']==PC.pin(rec[qi][1]) and v['package']==d['package'] and (v['rate'],v['shot'],v['i'],v['surface'])==(rate,shot,i,row['surface']),'foreign source receiver layer visibility')
        z=EV.unpack_depth(v['geometry']['depth_runs'],n)
        labels=ownership_labels(v['geometry']['surface_runs'],n,complete=row['surface']==EV.BACKGROUND)
        if row['surface']==EV.BACKGROUND:
            need(owner is None,'duplicate physical background receiver');owner=labels;depth=z
        else:
            need(all(k is None or k==row['surface'] for k in labels),'foreign observed prop surface ownership')
            support=np.array([k is not None for k in labels],bool);occluders.append((support,z,z))
    need(owner is not None,'complete independently observed receiver pixels missing')
    cam=[x['matrix'] for x in F['camera']['samples'][shot] if x['i']==i];need(len(cam)==1,'exact native camera frame missing')
    package=RPV.jd(rec,pids[1]);layout=RPV.jd(rec,package['inputs']['background-layout']['id']);loc=[x for x in layout['locations'] if x['id']==state['location']];need(len(loc)==1,'foreign source light location')
    sky=loc[0]['sky']['id'] if loc[0]['sky'] else None
    return geometry(g,actors,state['receivers'],owner,depth,cam[0],q['size'],u,du,occluders,sky=sky)

def require_frame(m,c,rec,aid,request,noc,clock):
    """Production consumer admits no unattested candidate mask/fixture.
    A complete current instrument/observer path is not enrolled."""
    a=rec[aid][1];need(a['kind']==KIND and not a['draft'] and a.get('shot')==clock['shot'] and a.get('frames')==[clock['i'],clock['i']],'foreign native shadow proof clock')
    o=declared(c,aid);need(o['fps']==int(clock['rate']) and o['shot']==clock['shot'] and o['frames']==[clock['i'],clock['i']],'foreign native shadow proof rate')
    ids=PC.selected(a);roles([rec[i][1]['kind'] for i in ids]);need(PC.pin(rec[ids[0]][1])==request and PC.pin(rec[ids[1]][1])==noc,'shadow proof uses another request/receiver or actor depth')
    PC.approved(c,m,[aid])
    if rec[ids[-1]][1]['kind']==REQUEST:
        response_for(m,c,rec,ids,o)
    PC.wait(bool(CAPABILITIES),'actual independent full-shadow visibility observer not enrolled')
    L.require_frame(m,c,rec,ids[2],request,noc,clock)
    raise PC.Hold('actual independent full-shadow measurement and current witness unavailable')

def prepare(m,root,project,ids,guards,o):
    MA.active(KIND);MA.require(m,project,KIND,o);declaration(o)
    st=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}',WORKER,KIND] and not s.get('diagnostic')]
    need(len(st)==1 and st[0]['inputs']==list(ids),'foreign selected source shadow stage')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec);roles([rec[i][1]['kind'] for i in ids]);need(all(rec[i][1]['kind']=='code' for i in guards),'source shadow implementation guards only')
    PC.approved(c,live,[*ids,*guards])
    from render import qualified_shadow_inputs as QSI
    QSI.qualify(live,c,rec,ids,o)
    # Numerical equality alone never establishes an actual independent
    # instrument/observer. Future actual verification is required.
    raise PC.Hold('full source-shadow instrument readback/visibility observation unavailable')

def stage(m,root,project,ids,guards,output,o,*,mode,approved_media=False):
    need(approved_media is True and mode==KIND,'future explicitly scoped shadow source authorization required');return prepare(m,root,project,ids,guards,o)

def finding(c,r,v,msg):
    a=c.m.d['artifacts'][c.id]
    return [dict(rule=r,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='full independently measured physical source shadow geometry and visibility, no paint or physical claims from capsule',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]

def gate(c):
    try:
        MA.active(KIND);a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'foreign shadow proof role')
        prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),declared(c,c.id));raise PC.Hold('full source shadow qualification unavailable')
    except (PC.Hold,MA.Refused,RPV.Hold) as e:return finding(c,'SSV-PROOF','NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return finding(c,'SSV-PROOF','FAIL',str(e)[:250])

def input_gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));a=rec[c.id][1]
        need(a['kind']==INTENT and not a['draft'] and rec[c.id][0]==Path(c.file).resolve() and not PC.selected(a) and not PC.guarded(a),'foreign given shadow observation')
        d=RPV.jd(rec,c.id);o=declaration(d['output']);intent_shape(d,o,d['inputs']);roles([p['kind'] for p in d['inputs']]+[INTENT])
        return finding(c,'SSV-INTENT','PASS','typed independent declared observation only; actual measurement/current source separately held')
    except (Exception,SystemExit) as e:return finding(c,'SSV-INTENT','FAIL',str(e)[:250])

REGISTRY=[dict(id=r,family='render',department='lighting',purpose='complete independently measured source shadow geometry and visibility',applies_to=['studio'],checker=WORKER+':'+fn,inputs=ROLES if fn=='input_gate' else [*ROLES,REQUEST],unit='item',tolerance='exact finite calibrated receiver/caster and independent visibility masks; uncertainty withheld',tolerance_source='actual calibrated posed material sources, light and independent shadow visibility',severity='blocking',controls=[],note='No actual independently calibrated light or full-shadow instrument enrolled',faults=['source_shadow_proof:test_wrong_visibility','source_shadow_proof:test_missing_scope']) for r,fn in [('SSV-PROOF','gate'),('SSV-INTENT','input_gate')]]
