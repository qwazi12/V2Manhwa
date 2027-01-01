"""Native body capsule directional shadow *geometry*, not costume or lighting art.

All inputs are independently replayable numeric guides and finite receiver
surfaces. No alpha/paint change, media writer, codec or renderer. A body
capsule is a proxy, even where the projection is geometrically unambiguous.
"""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import native_guides as NG,planar_shadow as S,background_observation as V,production_cels as PC,production_cel_worker as CW
from render import environment_frame_plan as E,environment_recipe as ER,depth_rank_consumer as D,environment_rank_layers as EL,raster_provenance as RPV
from world import background_plan as B,background_gate as G
RULES='actor-shadow-geometry-2'
KIND='actor-shadow-geometry'
need=PC.need
EPS=1e-7

def distances(points,directions,a,b,max_t):
    """Exact minimum distance of finite capsule axis to positive light/camera
    segment. Supports parallel and degenerate axes; evaluate all clamped
    boundary solutions plus the unconstrained interior stationary solution."""
    p=np.asarray(points,float);d=np.asarray(directions,float);a=np.asarray(a,float);b=np.asarray(b,float)
    tmax=np.broadcast_to(np.asarray(max_t,float),(len(p),));d=np.broadcast_to(d,p.shape)
    need(p.ndim==2 and p.shape[1]==3 and np.isfinite(p).all() and np.isfinite(d).all() and np.allclose(np.linalg.norm(d,axis=1),1.,atol=1e-8,rtol=0) and np.isfinite(tmax).all() and np.all(tmax>=0),'invalid finite shadow ray')
    need(a.shape==b.shape==(3,) and np.isfinite(a).all() and np.isfinite(b).all(),'invalid capsule axis')
    v=b-a;vv=float(v@v);w=p-a;best=np.full(len(p),np.inf)
    def trial(t,u):
        nonlocal best
        q=w+t[:,None]*d-u[:,None]*v;best=np.minimum(best,np.einsum('ij,ij->i',q,q))
    for u in (0.,1.):
        t=np.clip(np.sum((a+u*v-p)*d,axis=1),0,tmax);trial(t,np.full(len(p),u))
    if vv>EPS**2:
        for t in (np.zeros(len(p)),tmax):
            u=np.clip((w+t[:,None]*d)@v/vv,0,1);trial(t,u)
        dv=d@v;wd=np.sum(w*d,axis=1);wv=w@v;den=vv-dv**2
        good=den>EPS**2;safe=np.where(good,den,1)
        u=(wv-dv*wd)/safe;t=dv*u-wd;ok=good&(u>=0)&(u<=1)&(t>=0)&(t<=tmax)
        q=w+t[:,None]*d-u[:,None]*v;best=np.minimum(best,np.where(ok,np.sum(q*q,axis=1),np.inf))
    return np.sqrt(np.maximum(best,0))

def capsule_hits(points,d,a,b,r,tmax):
    need(type(r) in (int,float) and np.isfinite(r) and r>EPS,'invalid native capsule radius')
    dist=distances(points,d,a,b,tmax)
    w=points-a;v=b-a;vv=float(v@v)
    u=np.clip(w@v/vv,0,1) if vv>EPS**2 else np.zeros(len(points))
    start=np.linalg.norm(w-u[:,None]*v,axis=1)
    # The receiver itself must not be inside/touching the body proxy.
    # At a planted foot the contact point remains uncertain, not a painted dot.
    edge=(abs(dist-r)<=EPS)|(start<=r+EPS)
    return (dist<r-EPS)&~edge,edge

def capsules(frame,motion,i):
    need(frame['i']==i and frame['shot'] and set(frame['physical_actors'])==set(frame['drawing_actors'])==set(motion['skeletons']),'native shadow guide scope/roster mismatch')
    roster={};held={}
    for actor,a in sorted(frame['physical_actors'].items()):
        absent=any(r['state']=='absent' and r['i'][0]<=i<=r['i'][1] for r in motion.get('presence',{}).get(actor,[]))
        need(a['present']==(not absent),'native shadow actor lifecycle differs')
        if absent:
            need(not a['parts'] and a['joints'] is None,'absent actor has shadow geometry');continue
        J=motion['samples'][i]['actors'][actor]['joints']
        need(set(a['joints'])==set(J) and all(x['world_m']==J[j] for j,x in a['joints'].items()),'physical capsule pose differs from exact movement sample')
        need(a['parts'],'present actor missing native capsule geometry')
        for r in a['parts']:
            pid=r['id'];need(pid not in roster and all(any(np.array_equal(r[k],q) for q in J.values()) for k in ('a_m','b_m')),'duplicate or non-native capsule endpoint')
            x,y=np.asarray(r['a_m'],float),np.asarray(r['b_m'],float);rad=r['radius_m'];need(x.shape==y.shape==(3,) and np.isfinite(x).all() and np.isfinite(y).all() and type(rad) in (int,float) and np.isfinite(rad) and rad>EPS,'invalid capsule')
            roster[pid]=(actor,x,y,rad)
        dr=frame['drawing_actors'][actor];held[actor]=dr['drawn_i']
    return roster,held

def geometry(g,known,light,body):
    S.geometry_check(g['geometry']);shape=g['labels'].shape
    need(known.shape==shape and known.dtype==bool and known.size<=S.MAX_PIXELS,'invalid receiver source mask/cap')
    v=np.asarray(light['toward_world'],float);need(v.shape==(3,) and np.isfinite(v).all() and abs(np.linalg.norm(v)-1)<1e-8,'invalid light direction')
    receivers=light['receivers'];casters={sid:r['opacity'] for sid,r in light['casters'].items()}
    need(receivers and len(receivers)==len(set(receivers)) and set(receivers)<=set(g['geometry']) and set(casters)==set(g['geometry']) and all(x in ('opaque','nonblocking','unknown') for x in casters.values()),'foreign receiver/caster')
    labels=['receiver','body_hit','new_actor_only','static_blocked','geometry_unknown','source_unknown','camera_hidden_proxy','camera_visible_world','camera_unknown','camera_material_unknown','no_proxy_hit']
    out={k:np.zeros(shape,bool) for k in labels};parts={k:np.zeros(shape,bool) for k in body}
    # Finite light ray length sufficient to cover every actual capsule, not a
    # physical far plane: maximum projected endpoint plus radius per receiver.
    for sid in receivers:
        s=g['geometry'][sid];need(s['role']!='prop','background receiver not prop')
        j=g['ids'].index(sid);sel=g['labels']==j;out['receiver']|=sel
        valid=sel&known&~g['tie']&np.isfinite(g['depth']);out['source_unknown']|=sel&~(known&~g['tie']&np.isfinite(g['depth']))
        if casters[sid]!='opaque' or float(s['normal']@v)<=EPS:out['geometry_unknown']|=valid;continue
        idx=np.flatnonzero(valid.ravel());n=len(idx)
        if not n:continue
        points=g['cam'][1]+g['dirs'].reshape(-1,3)[idx]*g['depth'].ravel()[idx,None]
        static=np.zeros(n,bool);uncertain=np.zeros(n,bool);hit=np.zeros(n,bool);edge=np.zeros(n,bool)
        for k,p in g['geometry'].items():
            if k==sid or casters[k]=='nonblocking':continue
            h,e=S.hard_hits(points,v,p['world'],p['normal'])
            if casters[k]=='opaque':static|=h;uncertain|=e
            else:uncertain|=h|e
        eye=g['cam'][1];look=points-eye;length=np.linalg.norm(look,axis=1);need(np.all(length>EPS),'invalid receiver camera ray')
        cd=look/length[:,None];camera_hidden=np.zeros(n,bool);camera_edge=np.zeros(n,bool)
        # Bounded camera-to-receiver test; a capsule behind finite receiver
        # cannot block it. The camera ray starts at eye, not the receiver.
        for pid,(actor,a,b,r) in body.items():
            far=np.maximum(0,np.maximum((a-points)@v,(b-points)@v)+r+EPS)
            h,e=capsule_hits(points,v,a,b,r,far);h &= far>EPS; e &= far>EPS
            parts[pid].ravel()[idx]=h;hit|=h;edge|=e
            dist=distances(np.broadcast_to(eye,points.shape),cd,a,b,np.maximum(0,length-EPS))
            camera_hidden|=dist<r-EPS;camera_edge|=abs(dist-r)<=EPS
        world_front=g['front'].ravel()[idx]
        world_visible=world_front==j
        # Nearest finite polygon is only a geometric ordering, not proof
        # of opaque camera interception. Directional nonblocking or unknown
        # material provides no calibrated camera transmittance/reflectance.
        # Keep a separate abstention on the affected receiver pixels; do not
        # turn it into either visibility or definite hidden shadow credit.
        material_unknown=np.zeros(n,bool)
        for k,opacity in casters.items():
            if k!=sid and opacity!='opaque':
                material_unknown|=world_front==g['ids'].index(k)
        out['body_hit'].ravel()[idx]=hit
        out['static_blocked'].ravel()[idx]=static
        out['geometry_unknown'].ravel()[idx]=edge|uncertain
        out['new_actor_only'].ravel()[idx]=hit&~static&~(edge|uncertain)
        out['camera_hidden_proxy'].ravel()[idx]=camera_hidden
        out['camera_material_unknown'].ravel()[idx]=material_unknown
        out['camera_unknown'].ravel()[idx]=camera_edge|material_unknown
        out['camera_visible_world'].ravel()[idx]=world_visible
        out['no_proxy_hit'].ravel()[idx]=~hit&~edge
    # Capsule-only result is never an artwork matte: source costume,
    # foreground original alpha, unknown hidden paint, material light and
    # receiver shadow responsibility are not resolved by numeric geometry.
    out['visible_proxy_candidate']=out['new_actor_only']&out['camera_visible_world']&~(out['camera_hidden_proxy']|out['camera_unknown']|out['source_unknown'])
    return out,parts

def record(g,known,light,frame,motion):
    body,held=capsules(frame,motion,frame['i']);m,parts=geometry(g,known,light,body)
    rows={k:dict(pixels=int(x.sum()),sha256=V.digest(x)) for k,x in m.items()}
    return dict(format=RULES,shot=frame['shot'],i=frame['i'],light_sha256=B.digest(light),geometry_sha256=S.geometry_sha(g['geometry']),
        physical_pose_sha256=B.digest(frame['physical_actors']),drawing_pose_ticks=held,
        parts={pid:dict(actor=body[pid][0],hit_pixels=int(x.sum()),hit_sha256=V.digest(x)) for pid,x in parts.items()},
        masks=rows,contact_sha256=B.digest(frame['recorded_contacts']),attachments_world_sha256=B.digest(frame['objects']),
        production_eligible=False,authority='BODY_CAPSULE_SHADOW_GEOMETRY_ONLY',holds=['body capsule does not establish costume/hair/cloth or alpha silhouette','native finite attached/prop surfaces only; nonopaque/unknown intervening camera material retained as uncertainty','held drawing pose may differ from physical tick; no physical shadow can be painted onto a held exposure automatically','source receiver may already have incident lighting or hidden clean underpaint','no physical light calibration, actual actor matte or production shadow consumer'])

def derive(m,root,project,selected,guards,rate,shot,i):
    """Exact current native guide + EFP + request. Reads existing source only
    during future authorized work; no media output or standalone invocation."""
    from gateset import Ctx
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[x][1]['kind']=='code' for x in guards),'implementation guards only')
    need([rec[x][1]['kind'] for x in selected]==['renderrequest',E.KIND,NG.KIND],'exact request, EFP and native guide required')
    qid,eid,gid=selected;q,F=D.verified_request(live,c,rec,qid)
    ea=rec[eid][1];ed=RPV.jd(rec,eid);need(ea.get('draft') is True and ed['request']==PC.pin(rec[qid][1]) and ed['light'] is not None,'exact source-bound EFP light unavailable')
    current=E.derive(live,root,project,PC.selected(ea),PC.guarded(ea),shot=ea.get('shot'),frames_scope=ea.get('frames'));need(PC.same(ed,current),'EFP stale')
    erows=[x for x in ed['frames'] if (x['rate'],x['shot'],x['i'])==(rate,shot,i)];need(len(erows)==1,'EFP missing exact native scope')
    gc=Ctx(root,project,rec[gid][0],m=live,id=gid);guide=NG.make(gc);need(PC.same(guide,RPV.jd(rec,gid)),'native guide stale')
    need(all(guide['inputs'][k]==PC.pin(rec[q['inputs'][r]['id']][1]) for k,r in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]) and guide['canvas']==q['size'],'native guide movement/camera/exposure differs')
    frames=[x for x in guide['frames'] if x['i']==i and x['shot']==shot and any(u['rate']==rate and u['frame']==erows[0]['n'] for u in x['uses'])];need(len(frames)==1,'native guide missing exact frame/rate')
    pid=ed['package']['id'];pc=Ctx(root,project,rec[pid][0],m=live,id=pid);loaded=ER.load(pc);L=loaded[4](rate);f=ER.frame_record(L,shot,i)
    lref=RPV.jd(rec,pid)['inputs']['background-layout'];li=ed['light']['id'];lights=E.checked_light(c,live,rec,lref['id'],li,L);light=lights.get((f['location'],f['state']['id']));PC.wait(light is not None,'declared light unavailable for current state')
    env,receipt=ER.expected_memory(pc,loaded,rate,shot,i);need(B.digest(receipt)==erows[0]['source_recipe_sha256'],'EFP source map changed')
    g=V.rays(L,shot,i)
    # World objects include finite attached props already transformed native
    # at this tick. Never invent extra handheld geometry or assume opacity.
    seen=set()
    for oid,x in frames[0]['objects'].items():
        for s in x['surfaces']:
            if s['id'] in g['geometry']:
                need(s['id'] not in seen and g['geometry'][s['id']]['object']==oid and np.allclose(s['world_m'],g['geometry'][s['id']]['world'],atol=EPS,rtol=0),'guide world/attachment pose differs');seen.add(s['id'])
    need(seen==set(g['geometry']),'missing finite attachment/receiver geometry from guide')
    d=record(g,env['background_known'],light,frames[0],F['movement'])
    again,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'actor shadow source changed')
    return dict(d,request=PC.pin(rec[qid][1]),environment=PC.pin(ea),guide=PC.pin(rec[gid][1]),rate=rate,frame=erows[0]['n'],source_recipe_sha256=B.digest(receipt),receiver_source_sha256=V.digest(env['background_known']))

RULE='ASG-01';HOLD='ASG-02'
PATH='actor-shadow-plans/'

def path_for(id,rate,i):
    import re
    need(isinstance(id,str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',id) is not None and rate in ('24','48','60') and type(i) is int and i>=0,'invalid actor shadow identity/rate/tick')
    return f'{PATH}{id}-{rate}-{i}.json'

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames','fps'} and o['kind']==KIND and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]==o['frames'][1] and isinstance(o['shot'],str) and o['shot'] and o['shot']!='all','exact actor shadow one-native-tick/rate required')
    need(o['path']==path_for(o['id'],str(o['fps']),o['frames'][0]),'wrong actor shadow path')
    return o

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    from render import native_raster_worker as W,proof_on_record as P
    from motion import worker as MW
    need(code_only is False,'code-only preview cannot write actor shadow metadata')
    o=declaration(declared);p=CW.attempt_folder(m,output)
    d=derive(m,root,project,selected,guards,str(o['fps']),o['shot'],o['frames'][0])
    raw=MW.canon(d)+b'\n';f=W.atomic_stage(m,p,o['path'],raw)
    try:
        again=derive(m,root,project,selected,guards,str(o['fps']),o['shot'],o['frames'][0])
        need(PC.same(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'actor shadow metadata changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output=dict(id=o['id'],kind=KIND,path=o['path'],sha256=P.sha(raw)),scope=dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']),selected=[PC.pin(m.d['artifacts'][i]) for i in selected],guards=[PC.pin(m.d['artifacts'][i]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_ACTOR_SHADOW_GEOMETRY_METADATA_ONLY')

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact native body capsule, signed directional light and finite receiver source only; no painted shadow',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='independently registered native guide, EFP and numeric body projection',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/actor_shadow.py',checker_version=RULES))

def gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==KIND and a.get('draft') is True and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==z for i,(_,z) in rec.items()),'stale/non-diagnostic actor shadow source')
        # fps is an original exact stage declaration, not caller JSON metadata.
        hits=[o for s in c.project['stages'] if s.get('diagnostic') is True for o in s.get('makes',[]) if o['id']==c.id]
        need(len(hits)==1,'exact original actor shadow stage missing');o=declaration(hits[0])
        need(a.get('shot')==o['shot'] and a.get('frames')==o['frames'],'registered actor shadow scope differs')
        d=derive(m,c.root,c.project,PC.selected(a),PC.guarded(a),str(o['fps']),o['shot'],o['frames'][0])
        need(PC.same(d,RPV.jd(rec,c.id)) and G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'actor shadow differs from current independent replay')
        return [finding(c,RULE,'PASS','exact finite native capsule/receiver and directional proxy occlusion geometry'),finding(c,HOLD,'NEEDS REVIEW','; '.join(d['holds'])[:500])]
    except PC.Hold as e:return [finding(c,HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,RULE,'FAIL',str(e)[:300])]

REGISTRY=[
 dict(id=RULE,token='RULE',family='world',department='lighting',purpose='exact native body capsule finite receiver directional shadow geometry',applies_to=['environment','frame','character'],checker='render/actor_shadow.py:gate',inputs=[KIND,'renderrequest',E.KIND,NG.KIND],unit='environment-frame',tolerance='exact native movement, camera, receiver and ray-segment intersection',tolerance_source='verified native guide and declared directional source light',severity='blocking',controls=['actor_shadow:test_two_layouts','actor_shadow:test_independent_scalar_capsule_rays'],faults=['actor_shadow:test_pose_and_presence','actor_shadow:test_foreign_material','actor_shadow:test_two_registered_intervening_materials_remain_camera_unknown','actor_shadow:test_registered_missing_source']),
 dict(id=HOLD,token='HOLD',family='world',department='lighting',purpose='costume/alpha, actual incident light and hidden source remain unknown',applies_to=['environment','frame'],checker='render/actor_shadow.py:gate',inputs=[KIND],unit='environment-frame',tolerance='no inferred physical or painted shadow approval',tolerance_source='independent actor costume/receiver and source light evidence missing',severity='blocking',controls=['actor_shadow:test_two_layouts'],faults=['actor_shadow:test_contact_uncertainty','actor_shadow:test_two_registered_intervening_materials_remain_camera_unknown','actor_shadow:test_registered_missing_source'])]
