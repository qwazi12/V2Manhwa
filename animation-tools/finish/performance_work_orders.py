"""Native performance work-order attachments; no painter/provider or pixels.

One unique destination per native export-union sample / actor / physical
part. Face and eyes share the head destination, and each palm/digit part
belongs to its exact side. Different render rates share that same unit.
An attachment replaces/enriches existing part work, never paints a duplicate
head/hand/body. When the held body pose differs, replacement needs a fresh
occlusion/seam plan; never quietly write an extra overlay or alter CEL jobs.
"""
import copy, re, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
from finish import performance_exposure as PE,native_guides as NG,cel_on_record as CEL,production_cels as PC
from studio.manifest import Manifest,dependency_refs
from assets import design_jobs as DJ,pack_gate as PG
from motion import worker as W
FORMAT='performance-native-work-orders-1'
RULES='performance-native-work-orders-2'
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def same(a,b):return PE.canon(a)==PE.canon(b)
def digest(x):return PE.digest(PE.canon(x))
def part_role(p):
    """Only exact native skeleton anatomy; no mirrored or nearest-side alias."""
    name=p['part'];side=p['side']
    if name=='head' and side=='C':return 'head'
    if side in ('L','R') and re.fullmatch(side+r'(?:hand|(?:thumb|index|middle|ring|little)[123])',name):return side+'hand'
    return None
def parent_pin(a):return CEL.pin(a)
def _pose_geometry(frame,part,joints,canvas):
    # Native guide's part endpoints are from the old body exposure. Read the
    # corresponding *physical* part endpoints via its exact native name, using
    # the skeleton-bound bone map rather than trying to infer from a raster.
    g=part['bone'];need(len(g)==2 and all(j in joints for j in g),'missing native part joint')
    P=np.asarray(frame['camera']['projection_matrix'],float)
    need(P.shape==(3,4) and np.isfinite(P).all(),'invalid native camera')
    cam={'M':P}
    return dict(bone=g,world_m=[joints[j] for j in g],pixels=[NG.point(cam,np.asarray(joints[j],float),*canvas) for j in g],radius_m=part['width']/2)

def derive(perf,guide,motion,skels,*,numeric=None,scope_pins=None):
    """Only call with independently replayed PE/NG and optional CEL recipe.
    This structural serializer is not an approval/gate or trust entrypoint.
    """
    need(perf.get('format')==PE.FORMAT and perf['production_blocking'] and not perf['provider_authorized'] and not perf['art_approved'],'not current performance requirements')
    need(guide['format']==NG.FORMAT and guide['version']==NG.RULES and guide['authority']=='NUMERICAL_GUIDE_ONLY' and guide['production_eligible'] is False,'not exact native guide requirements')
    need(guide['clock']==dict(hz=perf['hz'],samples_n=perf['samples_n']),'guide and performance clock differs')
    need(set(skels)==set(perf['tracks'])==set(motion['skeletons']),'foreign/missing actor skeleton')
    for k in ('stage','motion','camera','xsheet'):
        need(guide['inputs'][k]['sha256']==perf['pins'][k],'guide/performance input differs '+k)
    identity=perf.get('actor_identity') or {};need(not identity or set(identity)==set(skels),'incomplete adopted performance actor mapping')
    parts={}
    for a,sk in skels.items():
        need(sk['character']==CEL.asset_actor(a,identity) and guide['skeletons'][a]['sha256']==motion['skeletons'][a]['sha256'],'wrong actor skeleton')
        if identity:need(identity[a]['rig']==guide['skeletons'][a] and perf['reference_packs'][a]['actor_binding']==identity[a],'foreign adopted performance rig / source binding')
        pp=NG.LP.parts_of(a,sk)
        parts[a]={p['name']:p for p in pp}
        need({part_role(dict(part=p['name'],side=p['side'])) for p in pp}>={'head','Lhand','Rhand'},'missing exact native head/hand part roster')
    D={d['id']:d for rows in perf['drawings'].values() for d in rows}
    need(len(D)==sum(len(rows) for rows in perf['drawings'].values()),'duplicate performance drawing')
    F={str(r):{(x['shot'],x['i']):x for x in rows} for r,rows in perf['rates'].items()}
    # Optional exact existing CEL replay (not a caller-supplied job-set).
    N={}
    if numeric is not None:
        need(numeric['format']==CEL.JOBS and numeric['version']==CEL.RULES and numeric['provider_authorized'] is False,'wrong base part recipe')
        need(all(numeric['inputs'][k]==guide['inputs'][k] for k in ('motion','camera','xsheet','plan')),'base part recipe input mismatch')
        need(numeric['packs']==guide['packs'] and set(numeric['packs'])==set(skels),'base pack roster differs')
        for j in numeric['jobs']:
            need(j['id']==CEL.digest({k:v for k,v in j.items() if k not in ('id','uses')}),'base job pin invalid')
            k=(j['shot'],j['i'],j['actor'],j['part']);need(k not in N,'duplicate base paint destination');N[k]=j
    # Reject one reference claimed by different actors, even if source role
    # names coincide. Pixel/role identity still needs independent observation.
    auth={}
    for actor,rows in perf['drawings'].items():
        for d in rows:
            for k,r in list(d['face_refs'].items())+list(d['hand_refs'].items()):
                if r is None:continue
                for key in (('id',r['id']),('sha',r['sha256'])):
                    own=(actor,k);need(key not in auth or auth[key]==own,'asset reference shared by distinct actor/role');auth[key]=own
    seen=set();jobs=[];holds=[]
    for frame in guide['frames']:
        sid,k=frame['shot'],frame['i']
        need(type(k) is int and 0<=k<perf['samples_n']-1,'guide frame out of native clock')
        use=frame['uses'];need(use,'guide row has no export use')
        shows=[]
        for u in use:
            r=F[str(u['rate'])].get((sid,k))
            need(r is not None and r['n']==u['frame'],'foreign native guide export frame')
            shows.append(r['show'])
        show=shows[0];need(all(same(q,show) for q in shows),'output rates disagree on performance exposure')
        need(set(show)==set(frame['show'])==set(skels),'guide actor roster differs')
        for actor,did in sorted(show.items()):
            if did is None:
                need(frame['show'][actor] is None and not frame['physical_actors'][actor]['present'],'absent actor has body paint')
                continue
            d=D[did];need(d['actor']==actor and d['shot']==sid and d['i']<=k<d['until'] and d['body_drawing']==frame['show'][actor],'performance/body identity or exposure range differs')
            sample=motion['samples'][d['actual_pose_i']];need(sample['i']==d['i'] and d['actual_pose_i']==d['i'],'performance drawing not exact native tick')
            pose=sample['actors'][actor];need(d['actual_pose_sha256']==digest(pose) and d['skeleton_sha256']==guide['skeletons'][actor]['sha256'],'performance pose/skeleton pin differs')
            hold_i=frame['drawing_actors'][actor]['drawn_i'];need(type(hold_i) is int and hold_i<=k,'invalid base drawing sample')
            base_pose=motion['samples'][hold_i]['actors'][actor];need(frame['drawing_actors'][actor]['joints'] is not None,'missing base drawing geometry')
            for name,p in parts[actor].items():
                role=part_role(dict(part=name,side=p['side']))
                if role is None:continue # no duplicate torso / limb work
                key=(sid,k,actor,name);need(key not in seen,'duplicate performance paint destination');seen.add(key)
                pose_diff=not same(pose['joints'],base_pose['joints']) or not same(pose['local'],base_pose['local'])
                refs=copy.deepcopy(d['face_refs'] if role=='head' else {r:x for r,x in d['hand_refs'].items() if r.startswith(role[0]+':')})
                need(refs,'missing required expression/hand roster')
                bound=perf['reference_packs'][actor]['registered']
                if bound is not None:
                    need(actor in guide['packs'] and bound['id']==guide['packs'][actor]['id'] and bound['sha256']==guide['packs'][actor]['sha256'],'guide and performance approved pack differ')
                j=N.get(key)
                if numeric is not None:
                    need(j is not None and j['drawn_i']==hold_i and j['drawing']==d['body_drawing'] and j['side']==p['side'] and j['layer']==p['id'],'base job identity/native pose differs')
                    need(sorted((str(x['rate']),x['frame'],x['i'],x['shot']) for x in j['uses'])==sorted((str(x['rate']),x['frame'],k,sid) for x in use),'base job export scope differs')
                missing=[r for r,x in refs.items() if x is None]
                limitations=[]
                if pose_diff:limitations.append('held body and performance pose differ; recompute full part seams, occlusion and composition for replacement')
                if hold_i!=d['i'] and not pose_diff:limitations.append('same measured pose, distinct semantic exposure; head/hand artwork must follow performance state, not a stale held raster')
                if missing:limitations.append('missing exact source expression/hand pose references')
                if bound is None:limitations.append('reference pack unverified/missing')
                if j is None:limitations.append('base production part work order unavailable; no dispatch')
                else:limitations.append('base work order needs re-derivation with exact performance attachment; never dispatch old order unchanged')
                row=dict(shot=sid,i=k,actor=actor,side=p['side'],part=name,layer=p['id'],destination=list(key),role=role,
                    roles=sorted(refs),reference_assets=refs,source_performance=d['id'],performance_pose_i=d['i'],performance_pose_sha256=d['actual_pose_sha256'],
                    base_drawing=d['body_drawing'],base_pose_i=hold_i,base_pose_sha256=digest(base_pose),skeleton=guide['skeletons'][actor],
                    expression=dict(role=d['role'],eyes=d['eyes'],attention=d['attention'],transition=d['transition']) if role=='head' else None,
                    **({'mouth_policy':perf['tracks'][actor][k]['mouth_policy']} if role=='head' and 'mouth_policy' in perf['tracks'][actor][k] else {}),
                    hand_state=d['hands'].get(role[0]+'hand') if role!='head' else None,
                    geometry=_pose_geometry(frame,p,pose['joints'],guide['canvas']),camera_sha256=digest(frame['camera']),pack=bound,
                    base_job=j['id'] if j else None,missing_refs=missing,action='REPLACE_OR_ENRICH_EXACT_EXISTING_PART_NEVER_OVERLAY',production_blocking=True,
                    uses=copy.deepcopy(use),limitations=limitations)
                if identity:row['asset_actor']=identity[actor]['asset_actor'];row['actor_binding']=copy.deepcopy(identity[actor])
                row['id']=digest(row);jobs.append(row)
                holds.append(row['id']) # Every attachment needs a new exact delivery/QA route.
    need(jobs,'scope has no performance destinations')
    need(len(jobs)<=CEL.MAX_JOBS,'performance work-order budget exceeded; scope smaller ranges')
    return dict(format=FORMAT,version=RULES,authority='DIAGNOSTIC_PART_WORK_ATTACHMENTS_ONLY',production_eligible=False,art_approved=False,provider_authorized=False,
                scope=guide['scope'],inputs=scope_pins or {},performance_sha256=digest(perf),guide_sha256=digest(guide),numeric_recipe_sha256=CEL.digest(numeric) if numeric else None,
                jobs=jobs,holds=holds,body_jobs_duplicated=0,limitations=['no face pixels, hand art, drawing evaluation or provider invocation','actual renderer/matte/cel delivery must replay performance changes; legacy body work orders cannot certify this'])

def prepare(m,performance_id,guide_id,root,project,*,roles,numeric_id=None):
    """Exact registered source replay; no registration or external invocation."""
    from gateset import Ctx
    from finish import adopted_performance as AP
    AP.require_native_read(m,[performance_id,guide_id]+([numeric_id] if numeric_id else []),'performance-work-orders','speech-mouth-work')
    live=Manifest(m.path,project=m.project,trust=m.trust)
    need(live.d==m.d,'manifest changed before performance work planning')
    ids=[performance_id,guide_id]+([numeric_id] if numeric_id else [])
    need(len(ids)==len(set(ids)),'duplicate work-order dependencies')
    pins={};docs={}
    for i in ids:
        ref,b=DJ.pin(live,i);pins[i]=ref;docs[i]=W.exact_json(b,'work-order input')
        PG._closure(live,i,PG._declared(Ctx(root,project,live.file(i),m=live,id=i)))
    p=live.d['artifacts'][performance_id];g=live.d['artifacts'][guide_id]
    need(p['kind']=='performance-exposure' and g['kind']==NG.KIND,'wrong performance or native guide artifact kind')
    perf=PE.compile_registered(live,root=root,project=project,**roles)
    need(same(perf,docs[performance_id]),'registered performance differs from independent source replay')
    input_ids=[roles[k] for k in ('source','plan','stage','motion','camera','shots','xsheet')]+list(roles['packs'].values())+list(roles.get('reader_ids',()))+([roles['reading_id']] if roles.get('reading_id') else [])
    need(set(input_ids)<={x['id'] for x in dependency_refs(p)},'performance artifact omits exact registered dependency')
    guide=NG.prepare(live,[x['id'] for x in g['parents']],root,project)
    need(same(guide,docs[guide_id]),'registered native guide differs from independent replay')
    need(all(perf['registered'][k]['id']==guide['inputs'][k]['id'] for k in ('stage','motion','camera','xsheet')),'guide/performer registered source role differs')
    skels={}
    for a,ref in guide['skeletons'].items():
        rp,b=DJ.pin(live,ref['id']);need(rp['sha256']==ref['sha256'],'stale registered skeleton');skels[a]=W.exact_json(b,'skeleton')
    _,b=DJ.pin(live,roles['motion']);motion=W.exact_json(b,'motion')
    numeric=None
    if numeric_id:
        n=live.d['artifacts'][numeric_id]
        ctx=Ctx(root,project,live.file(numeric_id),m=live,id=numeric_id)
        if n['kind']=='cel-job-set':
            numeric=CEL.make_jobs(ctx);need(same(numeric,docs[numeric_id]),'base numeric job recipe differs from exact replay')
        elif n['kind']==PC.JOB_KIND:
            production=PC.make_jobs(ctx);need(same(production,docs[numeric_id]),'base production job recipe differs from exact replay');numeric=PC.numeric_view(production)
        else:raise Refused('unsupported registered base work-order kind')
    out=derive(perf,guide,motion,skels,numeric=numeric,scope_pins=pins)
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'manifest changed during performance work planning')
    return out
def verify(m,output,*args,**kwargs):
    need(PE.canon(prepare(m,*args,**kwargs))==output,'registered performance part work differs from independent replay')
    return True
